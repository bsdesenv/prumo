#!/usr/bin/env python3
"""Nenhum nome de uma stack so no que o kit instala ou ensina (D19, AC-2519).

A varredura le o escopo (o que o instalador copia, o que da as telas e o --help, e a documentacao de quem
chega), tira as exclusoes da D19 e reprova a linha que cita um termo da lista fechada. Ela e uma funcao que
recebe a raiz, e roda na arvore real e em copias de teste. O teste tambem instala o kit num projeto com artisan
e composer.json, nos dois runtimes, e confere que nenhum servidor MCP alem dos gerais fica nos cinco lugares.
As mutacoes rodam numa copia do escopo em pasta temporaria, nunca na arvore.
"""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tempfile.tempdir = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
falhas = []

# A lista fechada da D19, sem diferenca de caixa. A linguagem (php, .php) e os manifestos (composer.json,
# package.json) ficam de fora: aparecem na trava, nos dados de teste e em listas de varios ecossistemas, e nao
# dizem qual e a stack.
TERMOS = ["laravel", "artisan", "quasar", "eloquent", "blade", "phpunit", "boost:mcp", "routes/api.php",
          "routes/web.php", "config/database.php", "app/Models", "app/Policies", "app/Http", "$fillable"]
RE_TERMOS = re.compile("|".join(re.escape(t) for t in TERMOS), re.IGNORECASE)

# O escopo alem das origens do maquina.json (pecas e instancias): o proprio maquina.json, os tres roteiros, o que
# da as telas e o --help, e a documentacao de quem chega.
ARQUIVOS = ["maquina.json", "COMO-REPLICAR.md", "ATUALIZAR.md", "PROBLEMAS.md", "instalar.py", "atualizar.py",
            "remover.py", "problemas.py", "ambiente.py", "bin/prumo.mjs", "README.md", "docs/DOCUMENTACAO.md",
            "docs/LEIA-ME.md", "docs/site/index.html"]
PASTAS = ["instalador"]

# As exclusoes da D19, cada uma com o motivo. Arquivo inteiro, por prefixo de caminho:
PREFIXOS_EXCLUIDOS = (
    # (6) a manutencao do kit esta fora do escopo (o escopo de hoje nao a alcanca; a lista fica como a D19 a diz).
    "manutencao/",
)
# Arquivo inteiro, por padrao de caminho:
PADROES_EXCLUIDOS = (
    # (2) dados de teste: usam arquivo PHP como amostra, e os *.test.* usam o termo para provar a guarda.
    "pecas/scripts/fixtures/comentarios/*.php", "*.test.*",
)
ARQUIVOS_EXCLUIDOS = (
    # (3) a tabela de cabecas de comando (:173) e uma lista de varios ecossistemas, e a docstring (:415) a explica.
    "pecas/claude/medir-consumo.py",
    # (8) o dado da heranca: as regras que sairam do kit, que o instalador poe na lista de quem ja as tinha.
    "instalador/guarda-herdada.json",
)
# (4) o exemplo de varios ecossistemas, pelo trecho exato (o numero da linha anda; o trecho nao).
EXEMPLO_DE_ECOSSISTEMAS = "ex.: *.vue, *.svelte, *.blade.php"
TRECHOS_EXCLUIDOS = {
    "maquina.json": [EXEMPLO_DE_ECOSSISTEMAS],
    "pecas/scripts/verificar-template.sh": [EXEMPLO_DE_ECOSSISTEMAS],
}
# (7) a chave lacunas_aposentadas do maquina.json, pela chave: guarda o nome da entrada e do marcador que uma
# versao velha instalou, para o atualizar os reconhecer (T-2515). O mesmo termo fora da chave reprova.
CHAVE_APOSENTADA = ("maquina.json", "lacunas_aposentadas")

# A trava: as pastas dela no kit, e o que da conf, da chave dela e do modo --conf nao pode voltar (os testes fora).
PASTAS_DA_TRAVA = ("pecas/claude/hooks/", "pecas/opencode/plugins/")
RE_CONF = re.compile(r"BANCO_NASCE_DE_MIGRATION|safety-net\.conf|--conf\b")

SERVIDORES_GERAIS = {"chrome-devtools-mcp", "context7"}
# Os cinco lugares do servidor MCP: instancias do maquina.json (AC-2517), nunca pecas.
CINCO_LUGARES = {".mcp.json", "opencode.json", ".claude/agents/pleno.md", ".claude/settings.json",
                 ".claude/settings.local.json"}


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome + ("" if ok else (" :: " + detalhe if detalhe else "")))
    if not ok:
        falhas.append(nome)


def ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def arquivos_da_origem(raiz, rel):
    """Um arquivo, ou os arquivos de uma pasta (sem __pycache__), em caminhos relativos com barra."""
    caminho = os.path.join(raiz, rel)
    if os.path.isfile(caminho):
        return [rel]
    achados = []
    for pasta, subs, nomes in os.walk(caminho):
        subs[:] = [s for s in subs if s != "__pycache__"]
        achados += [os.path.relpath(os.path.join(pasta, n), raiz).replace(os.sep, "/") for n in nomes]
    return achados


def candidatos(raiz):
    """O escopo antes das exclusoes: as origens do maquina.json, mais os arquivos e pastas fixos."""
    maquina = json.loads(ler(os.path.join(raiz, "maquina.json")).decode("utf-8"))
    origens = {e["origem"] for chave in ("pecas", "instancias") for e in maquina[chave]}
    achados = set()
    for rel in sorted(origens) + ARQUIVOS + PASTAS:
        achados.update(arquivos_da_origem(raiz, rel))
    return sorted(achados)


def excluido(rel):
    return (rel.startswith(PREFIXOS_EXCLUIDOS) or rel in ARQUIVOS_EXCLUIDOS
            or any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(os.path.basename(rel), p) for p in PADROES_EXCLUIDOS))


def sem_a_chave(texto, chave):
    """O texto com a chave de topo apagada (a chave e o valor viram espacos), para as linhas nao andarem."""
    achou = re.search(r'^[ \t]*"%s"[ \t]*:' % re.escape(chave), texto, re.M)
    if not achou:
        return texto
    inicio = achou.end()
    while texto[inicio] in " \t\r\n":
        inicio += 1
    _, fim = json.JSONDecoder().raw_decode(texto, inicio)
    return texto[:achou.start()] + re.sub(r"[^\n]", " ", texto[achou.start():fim]) + texto[fim:]


def varrer(raiz):
    """As linhas do escopo de `raiz` que citam um termo da lista, fora das exclusoes: [(arquivo, linha, trecho)]."""
    achados = []
    for rel in candidatos(raiz):
        if excluido(rel):
            continue
        dados = ler(os.path.join(raiz, rel))
        if b"\0" in dados:
            continue
        texto = dados.decode("utf-8", errors="replace")
        if rel == CHAVE_APOSENTADA[0]:
            texto = sem_a_chave(texto, CHAVE_APOSENTADA[1])
        for n, linha in enumerate(texto.split("\n"), 1):
            for trecho in TRECHOS_EXCLUIDOS.get(rel, ()):
                linha = linha.replace(trecho, "")
            achou = RE_TERMOS.search(linha)
            if achou:
                inicio = max(achou.start() - 40, 0)
                achados.append((rel, n, linha[inicio:achou.end() + 40].strip()))
    return achados


def sobras_da_conf(raiz):
    """Os arquivos da trava, fora os testes, que ainda citam a conf, a chave dela ou o modo --conf."""
    return [rel for rel in candidatos(raiz) if rel.startswith(PASTAS_DA_TRAVA) and not excluido(rel)
            and RE_CONF.search(ler(os.path.join(raiz, rel)).decode("utf-8", errors="replace"))]


def servidores_do_projeto(projeto):
    """Os servidores MCP dos cinco lugares que o agente mexe: {lugar: conjunto de nomes}. Lugar ausente nao entra."""
    lugares = {}
    caminho = os.path.join(projeto, ".mcp.json")
    if os.path.exists(caminho):
        lugares[".mcp.json"] = set(json.loads(ler(caminho).decode("utf-8")).get("mcpServers", {}))
    caminho = os.path.join(projeto, "opencode.json")
    if os.path.exists(caminho):
        lugares["opencode.json"] = set(json.loads(ler(caminho).decode("utf-8")).get("mcp", {}))
    caminho = os.path.join(projeto, ".claude/agents/pleno.md")
    if os.path.exists(caminho):
        linhas = [l for l in ler(caminho).decode("utf-8").splitlines() if l.startswith("tools:")]
        lugares["pleno.md (tools:)"] = {f.split("__")[1] for l in linhas for f in l[len("tools:"):].replace(",", " ").split()
                                         if f.startswith("mcp__")}
    caminho = os.path.join(projeto, ".claude/settings.json")
    if os.path.exists(caminho):
        lugares["settings.json"] = set(json.loads(ler(caminho).decode("utf-8")).get("enabledMcpjsonServers", []))
    caminho = os.path.join(projeto, ".claude/settings.local.json")
    if os.path.exists(caminho):
        local = json.loads(ler(caminho).decode("utf-8"))
        lugares["settings.local.json"] = {valor.split("__")[1] for valor in local.get("permissions", {}).get("allow", [])
                                          if valor.startswith("mcp__")}
    return lugares


def instalar_num_projeto_laravel(base, runtimes):
    """Instala o kit sem perguntas num projeto com artisan e composer.json; devolve a pasta do projeto."""
    nome = runtimes.replace(",", "+")
    home = os.path.join(base, "home-" + nome)
    projeto = os.path.join(base, "proj-" + nome)
    os.makedirs(home)
    os.makedirs(projeto)
    config = os.path.join(base, "gitconfig-" + nome)
    with open(config, "w"):
        pass
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": config, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    subprocess.run(["git", "init", "-q", projeto], env=env, check=True, capture_output=True)
    with open(os.path.join(projeto, "artisan"), "w") as f:
        f.write("<?php\n")
    with open(os.path.join(projeto, "composer.json"), "w") as f:
        f.write('{"require": {"laravel/framework": "^11.0"}}\n')
    r = subprocess.run([sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", projeto, "--runtimes", runtimes,
                        "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas"],
                       env=env, capture_output=True, text=True, cwd=home, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("a instalacao de preparo falhou (%d):\n%s" % (r.returncode, (r.stdout + r.stderr)[-1500:]))
    return projeto


def copiar_escopo(raiz, destino):
    """Copia o escopo (com os arquivos excluidos que ele alcanca, e o medir-consumo.py) para a pasta de teste."""
    for rel in candidatos(raiz) + list(ARQUIVOS_EXCLUIDOS):
        alvo = os.path.join(destino, rel)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        shutil.copyfile(os.path.join(raiz, rel), alvo)


def main():
    # A arvore real: o escopo existe, as exclusoes por trecho e por chave tem o que excluir, e nada cita um termo.
    faltam = [r for r in ARQUIVOS + list(ARQUIVOS_EXCLUIDOS) + PASTAS if not os.path.exists(os.path.join(AQUI, r))]
    conferir("o escopo e as exclusoes por arquivo existem no kit", not faltam, str(faltam))
    sem_trecho = [f for f, trechos in TRECHOS_EXCLUIDOS.items() for t in trechos
                  if t not in ler(os.path.join(AQUI, f)).decode("utf-8")]
    conferir("cada trecho excluido (o exemplo de ecossistemas) existe no seu arquivo", not sem_trecho,
             str(sem_trecho))
    maquina = json.loads(ler(os.path.join(AQUI, "maquina.json")).decode("utf-8"))
    conferir("o maquina.json tem a chave lacunas_aposentadas, na raiz", CHAVE_APOSENTADA[1] in maquina)
    origens = {e["origem"] for chave in ("pecas", "instancias") for e in maquina[chave]}
    sumidas = sorted(o for o in origens if not os.path.exists(os.path.join(AQUI, o)))
    conferir("toda origem do maquina.json (pecas e instancias) existe, para o escopo nao encolher em silencio",
             not sumidas, str(sumidas))
    dest_pecas = {e["destino"] for e in maquina["pecas"]}
    dest_instancias = {e["destino"] for e in maquina["instancias"]}
    conferir("os cinco lugares do servidor sao instancias do maquina.json, nunca pecas",
             CINCO_LUGARES <= dest_instancias and not CINCO_LUGARES & dest_pecas)
    texto = ler(os.path.join(AQUI, "maquina.json")).decode("utf-8")
    conferir("a chave lacunas_aposentadas guarda termos da lista, e a varredura a tira do texto",
             bool(RE_TERMOS.search(json.dumps(maquina[CHAVE_APOSENTADA[1]]))) and sem_a_chave(texto, CHAVE_APOSENTADA[1]) != texto)
    binarios = [r for r in candidatos(AQUI) if not excluido(r) and b"\0" in ler(os.path.join(AQUI, r))]
    conferir("nenhum arquivo do escopo e binario (a varredura pula o que tem NUL, entao o escopo tem de ser texto)",
             not binarios, str(binarios))
    base_real = varrer(AQUI)
    conferir("nenhuma linha do escopo cita um termo da lista fora das exclusoes", not base_real,
             "; ".join("%s:%d: %s" % h for h in base_real[:20]) + (" ... (%d)" % len(base_real) if len(base_real) > 20 else ""))

    da_trava = [r for r in candidatos(AQUI) if r.startswith(PASTAS_DA_TRAVA) and not excluido(r)]
    sobras = sobras_da_conf(AQUI) + ["%s:%d: %s" % h for h in base_real if h[0].startswith(PASTAS_DA_TRAVA)]
    conferir("a trava nao cita stack, e a conf nao existe mais",
             "pecas/claude/hooks/safety-net.sh" in da_trava and "pecas/opencode/plugins/safety-net.js" in da_trava
             and not sobras, str(sobras))

    # A instalacao num projeto com artisan e composer.json, nos dois runtimes.
    esperado = {"claude": {".mcp.json", "pleno.md (tools:)", "settings.local.json", "settings.json"}, "opencode": {"opencode.json", "settings.json"},
                "claude,opencode": {".mcp.json", "pleno.md (tools:)", "settings.local.json", "settings.json", "opencode.json"}}
    with tempfile.TemporaryDirectory(prefix="sem-stack-") as base:
        for runtimes, lugares_esperados in esperado.items():
            lugares = servidores_do_projeto(instalar_num_projeto_laravel(base, runtimes))
            conferir("instalacao %s: os lugares do runtime existem (%s)" % (runtimes, sorted(lugares_esperados)),
                     set(lugares) == lugares_esperados, str(sorted(lugares)))
            for lugar, nomes in sorted(lugares.items()):
                conferir("instalacao %s: %s so tem servidor geral (%s)" % (runtimes, lugar, sorted(nomes) or "nenhum"),
                         nomes <= SERVIDORES_GERAIS, str(sorted(nomes - SERVIDORES_GERAIS)))

        # As mutacoes: numa copia do escopo, que volta ao que era depois de cada uma.
        copia = os.path.join(base, "copia")
        copiar_escopo(AQUI, copia)
        conferir("a copia do escopo varre igual a arvore real", varrer(copia) == base_real)

        def mutar(rel, trocar):
            caminho = os.path.join(copia, rel)
            original = ler(caminho)
            novo = trocar(original.decode("utf-8"))
            assert novo != original.decode("utf-8"), "a mutacao nao mudou " + rel
            with open(caminho, "wb") as f:
                f.write(novo.encode("utf-8"))
            try:
                return [h for h in varrer(copia) if h not in base_real]
            finally:
                with open(caminho, "wb") as f:
                    f.write(original)

        def primeira_linha(texto):
            return texto.replace("\n", " laravel\n", 1)

        def exemplo_com_termo_a_mais(texto):
            return texto.replace(EXEMPLO_DE_ECOSSISTEMAS, "ex.: *.vue, *.svelte, *.quasar, *.blade.php", 1)

        def resto_da_linha_com_termo(texto):
            return texto.replace(EXEMPLO_DE_ECOSSISTEMAS, EXEMPLO_DE_ECOSSISTEMAS + " Veja o artisan.", 1)

        def termo_na_chave(texto):
            return texto.replace('"entrada": "laravel-boost"', '"entrada": "laravel-boost", "extra": "eloquent blade"', 1)

        mutacoes = [
            ("o laravel-boost de volta em pecas/mcp/mcp.json", "pecas/mcp/mcp.json", False,
             lambda t: t.replace('"mcpServers": {', '"mcpServers": {\n    "laravel-boost": {"command": "php"},', 1)),
            ("um termo numa linha do COMO-REPLICAR.md", "COMO-REPLICAR.md", False, primeira_linha),
            ("um termo no maquina.json fora da chave lacunas_aposentadas", "maquina.json", False,
             lambda t: t.replace("{\n", '{\n "intruso": "artisan",\n', 1)),
            ("o exemplo de ecossistemas com um termo a mais, dentro dele", "maquina.json", False, exemplo_com_termo_a_mais),
            ("o exemplo de ecossistemas com um termo a mais, no resto da linha", "pecas/scripts/verificar-template.sh", False,
             resto_da_linha_com_termo),
            ("um termo numa linha do README.md", "README.md", False, primeira_linha),
            ("um termo numa linha da trava", "pecas/claude/hooks/safety-net.sh", False,
             lambda t: t + "\n# laravel artisan quasar\n"),
            ("um termo no arquivo excluido medir-consumo.py", ARQUIVOS_EXCLUIDOS[0], True,
             lambda t: t + "\n# laravel artisan quasar\n"),
            ("um termo dentro da chave lacunas_aposentadas", "maquina.json", True, termo_na_chave),
        ]
        for nome, rel, deve_passar, trocar in mutacoes:
            novos = mutar(rel, trocar)
            conferir("mutacao %s: %s" % ("passa" if deve_passar else "reprova", nome), (not novos) if deve_passar else bool(novos),
                     str(novos[:3]))
        aviso = os.path.join(copia, "pecas/claude/hooks/aviso-travas.py")
        with open(aviso, "ab") as f:
            f.write(b'\nRESTO = "safety-net.conf"\n')
        conferir("mutacao reprova: a conf citada de novo na trava", sobras_da_conf(copia) == ["pecas/claude/hooks/aviso-travas.py"])

    if falhas:
        print("sem-stack: %d falha(s)" % len(falhas))
        sys.exit(1)
    print("sem-stack: ok")


if __name__ == "__main__":
    main()
