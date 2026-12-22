#!/usr/bin/env python3
"""Grava no site a saída real das peças que a página mostra: a trava de comando, o commit barrado
pela spec, o portão de entrega, o validador do plano, o medidor de consumo e o instalador.

Cada cenário monta um projeto descartável num diretório temporário, roda a peça do kit (pecas/) como
o projeto a rodaria e grava o que ela imprimiu no <pre data-demo="NOME"> do docs/site/index.html.
Nada vem de sessão ou projeto real: o plano é uma fixture do verificador e o consumo é uma sessão
sintética, com a tabela de preço do harness do medidor. Assim a página não mostra saída escrita à mão,
e a saída que mudar no kit muda no site.

O instalador roda num terminal (pty), numa cópia do kit como o npm a entrega. A página mostra a tela como
ela fica na pergunta do fim, sem abrir assistente nenhum, e essa saída passa pela lista
fechada de trocas (TROCAS, a D17 do plano do instalador): o que muda de máquina para máquina vira um
marcador (@V, Python X.Y, Node X, N s, <projeto>, <titular>), e o site mostra o marcador preenchido com o
valor de vitrine. O tests/doc-telas.test.py importa a mesma lista para conferir a documentação.

Uso: python3 manutencao/gerar-demonstracoes.py             # regrava o site
     python3 manutencao/gerar-demonstracoes.py --conferir  # sai 1 se o site divergir (tests/site.test.sh)
     python3 manutencao/gerar-demonstracoes.py --help      # imprime este uso e sai 0, sem gravar (também -h)
Argumento desconhecido sai 2, sem gravar.
"""
import datetime as dt
import fnmatch
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "docs", "site", "index.html")
PECAS = os.path.join(RAIZ, "pecas")
GIT_LIMPO = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}  # dentro de hook, GIT_DIR miraria o kit


def rodar(cmd, cwd, entrada=None, env=None):
    """Saída e erro juntos, como o terminal mostraria."""
    r = subprocess.run(cmd, cwd=cwd, input=entrada, capture_output=True, text=True, timeout=120,
                       env={**GIT_LIMPO, **(env or {})})
    return (r.stdout + r.stderr).rstrip("\n")


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=GIT_LIMPO)


def projeto(tmp, nome="loja"):
    raiz = os.path.join(tmp, nome)
    os.makedirs(raiz)
    git(raiz, "init", "-q")
    git(raiz, "config", "user.name", "Dev")
    git(raiz, "config", "user.email", "dev@exemplo.invalid")
    git(raiz, "config", "commit.gpgsign", "false")
    return raiz


def escrever(raiz, caminho, texto):
    arq = os.path.join(raiz, caminho)
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        f.write(texto)


def historico_do_pacote(kit):
    """O historico/pecas.json do pacote, no que o instalador lê dele: cada arquivo do manifesto com o blob
    atual e só ele no histórico. O do prepack (manutencao/gerar-historico.py) lê o git, o kit descartável
    não tem git, e o historico/ do clone é gerado e fica velho. Sem ele, o instalador recusa o kit por
    "sujo"."""
    with open(os.path.join(kit, "maquina.json"), encoding="utf-8") as f:
        dados = json.load(f)
    pecas = {}
    for origem in [p["origem"] for p in dados["pecas"] + dados.get("instancias", [])]:
        caminho = os.path.join(kit, origem)
        arquivos = [os.path.relpath(os.path.join(d, a), kit) for d, _, nomes in os.walk(caminho)
                    for a in nomes if "__pycache__" not in d] if os.path.isdir(caminho) else [origem]
        for arquivo in arquivos:
            with open(os.path.join(kit, arquivo), "rb") as f:
                miolo = f.read()
            atual = hashlib.sha1(b"blob %d\0" % len(miolo) + miolo).hexdigest()
            pecas[arquivo] = {"atual": atual, "historico": [atual]}
    escrever(kit, os.path.join("historico", "pecas.json"), json.dumps({"formato": 1, "pecas": pecas}))


def kit_do_npm(destino):
    """O kit como o npm o entrega: o package.json, o LICENSE e o que o campo "files" lista, sem o que ele
    nega e sem .git, com o historico/ de um pacote sem git. É a forma do pacote: no clone o instalador
    mostra o caminho do kit na frase de passagem, e pelo npm mostra o comando que o acha."""
    with open(os.path.join(RAIZ, "package.json"), encoding="utf-8") as f:
        itens = json.load(f)["files"]
    negados = [i[1:].replace("**/", "").rstrip("/") for i in itens if i.startswith("!")]

    def fora(rel):
        return any(fnmatch.fnmatch(rel, n if "/" in n else "*/" + n) or fnmatch.fnmatch(os.path.basename(rel), n)
                   for n in negados)

    def ignorar(pasta, nomes):
        rel = os.path.relpath(pasta, RAIZ)
        return [n for n in nomes if fora(os.path.normpath(os.path.join(rel, n)))]

    os.makedirs(destino)
    for item in ["package.json", "LICENSE"] + [i.rstrip("/") for i in itens if not i.startswith("!")]:
        if item == "historico":
            continue  # o historico do pacote sai de historico_do_pacote, abaixo
        origem = os.path.join(RAIZ, item)
        alvo = os.path.join(destino, item)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        if os.path.isdir(origem):
            shutil.copytree(origem, alvo, ignore=ignorar)
        else:
            shutil.copy(origem, alvo)
    historico_do_pacote(destino)
    return destino


def titular():
    """O titular do copyright, lido do LICENSE como o instalador o lê (a abertura e o rodapé o citam)."""
    with open(os.path.join(RAIZ, "LICENSE"), encoding="utf-8") as f:
        achado = re.search(r"Copyright \(c\) \d{4} (.+)", f.read())
    return achado.group(1).strip() if achado else "prumo"


def versao():
    with open(os.path.join(RAIZ, "package.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


# A lista fechada de trocas (D17): o que a saída real traz e muda de máquina para máquina ou de versão
# para versão vira um marcador, para a comparação não depender de quem rodou nem de quando. Um lugar só:
# o gerador do site e o tests/doc-telas.test.py usam esta lista. Cada troca tem a sua mutação em
# tests/gerar-demonstracoes.test.py. Cada item: (nome, [(padrão, marcador)]).
VERSAO_DO_PACOTE = r"\d+\.\d+\.\d+(?:-\d+-g[0-9a-f]+)?(?:-dirty)?"
TROCAS = (
    ("versão do pacote", [(r"(?<=@)" + VERSAO_DO_PACOTE, "V"), (r"(?<=prumo v)" + VERSAO_DO_PACOTE, "@V")]),
    ("versões da máquina", [(r"Python \d+\.\d+", "Python X.Y"), (r"Node \d+", "Node X")]),
    ("duração", [(r"\d+,\d+ s\b", "N s")]),
)


def trocas(pastas=(), dono=""):
    """A lista de trocas com o que depende da corrida: as pastas do projeto (cada forma, a absoluta, a com
    ~ e a que o agente usa no nome da memória, com os "/" em "-") e o titular do LICENSE."""
    formas = []
    for p in pastas:
        formas += [p, p.replace(os.sep, "-")] if p.startswith(os.sep) else [p]
    formas = sorted(set(formas), key=len, reverse=True)  # a mais longa primeiro: a pasta antes da que a contém
    lista = list(TROCAS)
    lista.append(("pasta do projeto", [(re.escape(f), "<projeto>") for f in formas]))
    lista.append(("titular", [(re.escape(dono), "<titular>")] if dono else []))
    return lista


def normalizar(texto, lista):
    """O texto com cada troca da lista aplicada."""
    for _, pares in lista:
        for padrao, marcador in pares:
            texto = re.sub(padrao, lambda _m, marcador=marcador: marcador, texto)
    return texto


# O valor que o site mostra no lugar de cada marcador. A versão e o titular são os de verdade (o portão
# de versão confere a do site); o resto é o de uma máquina de exemplo, fixo, para a página não mudar a
# cada corrida.
PASTA_DA_VITRINE = "~/projetos/loja"


def vitrine(texto):
    """O texto normalizado com cada marcador no valor da página."""
    for marcador, valor in (("v@V", "v" + versao()), ("@V", "@" + versao()), ("Python X.Y", "Python 3.12"),
                            ("Node X", "Node 22"), ("N s", "2,3 s"), ("<projeto>", PASTA_DA_VITRINE),
                            ("<titular>", titular())):
        texto = texto.replace(marcador, valor)
    return texto


def trava(tmp):
    """O safety-net recebe o pedido de Bash da IA, como no PreToolUse, e barra antes do shell."""
    raiz = projeto(tmp)
    pedido = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf src/relatorios"}})
    saida = rodar(["sh", os.path.join(PECAS, "claude", "hooks", "safety-net.sh")], raiz, pedido,
                  {"SAFETY_NET_LOG": os.path.join(tmp, "safety-net.log")})
    return "# a IA pede: rm -rf src/relatorios", saida


def commit(tmp):
    """Rota nova sem a spec junto: o commit-msg chama o spec-acompanha, e o commit não sai."""
    raiz = projeto(tmp)
    hooks = os.path.join(raiz, "spec", "_fontes", "hooks")
    os.makedirs(hooks)
    for h in ("commit-msg", "spec-acompanha"):
        shutil.copy(os.path.join(PECAS, "hooks", h), hooks)
    acompanha = os.path.join(hooks, "spec-acompanha")
    with open(acompanha, encoding="utf-8") as f:
        texto = f.read()
    texto, n = re.subn(r"GATILHOS=\(\n.*?\n\)", 'GATILHOS=(\n  "src/router/|spec/produto.md|mapa de telas e perfis|*"\n)',
                       texto, count=1, flags=re.S)
    if n != 1:
        sys.exit("gerar-demonstracoes: o bloco GATILHOS do spec-acompanha mudou de forma")
    with open(acompanha, "w", encoding="utf-8") as f:
        f.write(texto)
    for h in os.listdir(hooks):
        os.chmod(os.path.join(hooks, h), 0o755)
    escrever(raiz, "spec/produto.md", "# Produto\n\n## Telas\n\n- /pedidos: lista de pedidos\n")
    escrever(raiz, "src/router/rotas.mjs", "export const rotas = [{ path: '/pedidos' }];\n")
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", "chore: base")
    git(raiz, "config", "core.hooksPath", "spec/_fontes/hooks")
    escrever(raiz, "src/router/rotas.mjs", "export const rotas = [{ path: '/pedidos' }, { path: '/relatorios' }];\n")
    git(raiz, "add", "src")
    mensagem = "feat(relatorio): tela de relatorios"
    return f'$ git commit -m "{mensagem}"', rodar(["git", "commit", "-q", "-m", mensagem], raiz)


def entrega(tmp):
    """O portão roda todas as etapas e mostra só a que falhou. O lint é uma regra da casa, em shell,
    para a saída não depender da versão de ferramenta nenhuma."""
    raiz = projeto(tmp)
    os.makedirs(os.path.join(raiz, "spec", "_fontes"))
    shutil.copy(os.path.join(PECAS, "scripts", "verificar-entrega.sh"), os.path.join(raiz, "spec", "_fontes"))
    escrever(raiz, "scripts/lint.sh", "#!/bin/sh\n# Regra da casa: console.log não entra no código.\n"
             "! grep -Hn 'console\\.log' \"$@\"\n")
    escrever(raiz, "src/pedido.mjs", "export const total = (itens) => itens.length;\n")
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", "chore: base")
    escrever(raiz, "src/relatorio.mjs", "export function filtrar(pedidos, de, ate) {\n"
             "  console.log(pedidos);\n  return pedidos.filter((p) => p.data >= de && p.data <= ate);\n}\n")
    env = {"ENTREGA_LINT": "sh scripts/lint.sh", "ENTREGA_LINT_PASTAS": "src", "ENTREGA_LINT_EXTENSOES": "mjs",
           "ENTREGA_FORMATADOR": "", "ENTREGA_FORMATADOR_PASTAS": "", "ENTREGA_FORMATADOR_EXTENSOES": "",
           "ENTREGA_INVENTARIO": "", "ENTREGA_DOCUMENTACAO": "", "ENTREGA_PREAMBULO": ""}
    return "$ sh spec/_fontes/verificar-entrega.sh", rodar(["sh", "spec/_fontes/verificar-entrega.sh"], raiz, env=env)


def plano(tmp):
    """Uma fixture que reprova: o mesmo arquivo em duas frentes."""
    raiz = projeto(tmp)
    destino = os.path.join(raiz, "spec", "features", "pedidos.md")
    os.makedirs(os.path.dirname(destino))
    shutil.copy(os.path.join(PECAS, "scripts", "fixtures", "plano", "reprova-arquivo-em-duas-frentes.md"), destino)
    cmd = ["sh", os.path.join(PECAS, "scripts", "verificar-plano.sh"), "spec/features/pedidos.md"]
    return "$ sh spec/_fontes/verificar-plano.sh spec/features/pedidos.md", rodar(cmd, raiz)


CONSUMO_LINHAS = ("== CLAUDE CODE", "chamadas de API", "COMPOSICAO DO CUSTO", "SAIDA por agente", "DELEGACAO")


def consumo(tmp):
    """Uma sessão sintética: doze chamadas da sessão principal e oito de um subagente leve."""
    raiz = projeto(tmp)
    casa = os.path.join(tmp, "casa")
    pasta = os.path.join(casa, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(raiz)))
    os.makedirs(os.path.join(pasta, "sessao-1", "subagents"))

    def linha(mid, modelo, lido, gravado, saida, hora, lateral, esforco):
        o = {"type": "assistant", "timestamp": f"2026-11-20T{hora}Z", "effort": esforco,
             "message": {"id": mid, "model": modelo, "content": [{"type": "text", "text": "ok"}],
                         "usage": {"cache_read_input_tokens": lido, "cache_creation_input_tokens": gravado,
                                   "input_tokens": 10, "output_tokens": saida}}}
        if lateral:
            o["isSidechain"] = True
        return json.dumps(o)

    principal = [linha(f"m{n}", "claude-opus-5-5", 40000 + n * 6000, 3000, 1500, f"12:{n:02d}:00", False, "high")
                 for n in range(12)]
    sub = [linha(f"s{n}", "claude-haiku-5-5", 9000 + n * 2000, 1500, 800, f"12:{n:02d}:30", True, "medium")
           for n in range(8)]
    escrever(pasta, "sessao-1.jsonl", "\n".join(principal) + "\n")
    escrever(pasta, "sessao-1/subagents/agent-a1.jsonl", "\n".join(sub) + "\n")
    precos = {"fonte": "https://platform.claude.com/docs/en/about-claude/pricing",
              "conferido_em": dt.date.today().isoformat(), "unidade": "US$ por milhão de tokens",
              "gravacao": {"5m": 1.25, "1h": 2.0},
              "modelos": {"claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2},
                          "claude-haiku-5-5": {"entrada": 0.1, "saida": 0.5, "leitura": 0.01}}}
    escrever(tmp, "precos.json", json.dumps(precos))
    saida = rodar(["python3", os.path.join(PECAS, "claude", "medir-consumo.py")], raiz,
                  env={"HOME": casa, "PRUMO_PRECOS": os.path.join(tmp, "precos.json")})
    linhas, anterior = [], -1
    for i, l in enumerate(saida.splitlines()):
        if l.startswith(CONSUMO_LINHAS):
            if linhas and i != anterior + 1:
                linhas.append("\x00…")  # trecho: as linhas puladas viram uma reticência
            linhas.append(l)
            anterior = i
    if len(linhas) < len(CONSUMO_LINHAS):
        sys.exit("gerar-demonstracoes: o medidor não imprimiu as linhas esperadas:\n" + saida)
    return "$ python3 .claude/medir-consumo.py", "\n".join(linhas)


def tela_do_terminal(bruto):
    """O que fica na tela depois que o terminal aplica os redesenhos: a pergunta respondida vira uma linha e
    a barra de progresso some no lugar. Só as cores ficam. Sabe os códigos que o instalador usa; outro
    código de controle para o gerador, para não sair na página uma tela que o terminal não mostraria."""
    linhas, atual = [""], 0
    for pedaco in re.split(r"(\x1b\[[0-9;?]*[A-Za-ln-z]|\r*\n|\r)", bruto):
        sobe = re.fullmatch(r"\x1b\[(\d*)A", pedaco)
        if sobe:
            atual = max(0, atual - int(sobe.group(1) or 1))
        elif pedaco == "\x1b[J":
            del linhas[atual:]
            linhas.append("")
        elif pedaco.endswith("\n"):
            atual += 1
            if atual == len(linhas):
                linhas.append("")
        elif pedaco == "\r":
            linhas[atual] = ""  # o instalador só volta ao começo para escrever a linha inteira de novo
        elif pedaco in ("\x1b[K", "\x1b[?25l", "\x1b[?25h"):
            continue
        elif re.fullmatch(r"\x1b\[[0-9;?]*[A-Za-ln-z]", pedaco):
            sys.exit("gerar-demonstracoes: o instalador mandou um código de terminal desconhecido: %r" % pedaco)
        else:
            linhas[atual] += pedaco
    return "\n".join(linhas).rstrip("\n")


def corrida_do_instalador(tmp, colunas=80):
    """O instalar num terminal (pty) de `colunas`, com Enter em cada pergunta, parado na última, a de abrir o
    assistente. O projeto tem nome fixo, sob uma casa descartável (o instalador abrevia a casa em "~"), e o
    Claude Code é falso (o PRUMO_CLAUDE, como no instalador/assistentes.py:na_maquina): a saída não depende
    do que a máquina tem, e nada é aberto. Devolve (a saída até a pergunta, com as cores, e as pastas que a
    normalização troca)."""
    sys.path.insert(0, os.path.join(RAIZ, "tests", "instalar-auditoria"))
    import driver
    tmp = os.path.realpath(tmp)
    kit = kit_do_npm(os.path.join(tmp, "kit"))
    casa = os.path.join(tmp, "casa")
    raiz = projeto(casa, os.path.join("projetos", "loja"))
    falso = os.path.join(tmp, "claude-falso")
    escrever(tmp, "claude-falso", '#!/bin/sh\n[ "$1" = --version ] && echo 2.1.295\nexit 0\n')
    os.chmod(falso, 0o755)
    env = {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}
    env.update(HOME=casa, TERM="xterm-256color", COLORTERM="truecolor", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_NOSYSTEM="1", PRUMO_NODE="v22.0.0", PRUMO_CLAUDE=falso,
               PRUMO_OPENCODE=os.path.join(tmp, "sem-opencode"))
    with driver.Sessao(["python3", os.path.join(kit, "instalar.py")], env, raiz, colunas=colunas) as sessao:
        for _ in range(20):
            if not sessao.esperar_tela(60) or sessao.titulo().startswith("Falta o assistente"):
                break
            sessao.enviar("enter")
        bruto = bytes(sessao.bruto)
        if not sessao.titulo().startswith("Falta o assistente"):
            sys.exit("gerar-demonstracoes: o instalar não chegou à pergunta do fim:\n" + driver.limpar(bruto))
        sessao.enviar(("ir", "Eu abro depois"), "enter")
        acabou = sessao.ler_ate_o_fim(60)
        codigo = sessao.fechar()
    if codigo != 0 or not acabou:
        sys.exit("gerar-demonstracoes: o instalar saiu com %s:\n%s" % (codigo, driver.limpar(bytes(sessao.bruto))))
    return bruto.decode("utf-8"), [raiz, "~" + raiz[len(casa):]]


def instalador(tmp):
    """O instalador, do começo até a pergunta do fim: a tela como o terminal a mostra, sem cortar nada."""
    bruto, pastas = corrida_do_instalador(tmp)
    saida = vitrine(normalizar(tela_do_terminal(bruto), trocas(pastas, titular())))
    return "$ npx @bsdesenv/prumo@%s instalar" % versao(), saida


CENARIOS = {"trava": trava, "commit": commit, "entrega": entrega, "plano": plano, "consumo": consumo,
            "instalador": instalador}


def paleta_do_instalador():
    """Do código de cor de cada papel do instalador (instalador/ui.py, no perfil truecolor) à classe do site."""
    sys.path.insert(0, RAIZ)
    from instalador import ui
    classes = {"marca": "k", "acento": "a", "destaque": "b", "ok": "g", "aviso": "w", "erro": "r", "fraco": "d"}
    return {ui._CORES[papel]["truecolor"]: classe for papel, classe in classes.items()}


PALETAS = {"instalador": paleta_do_instalador}  # as outras peças só pintam de vermelho (31)


def em_html(prompt, saida, paleta=None):
    """Escapa, troca a cor ANSI pela classe do site e tira o resto das cores. O vermelho (31) vale sempre; a
    `paleta` ({código: classe}) soma as cores de quem tem as suas."""
    cores = {"31": "r", **(paleta or {})}
    aberto = False

    def cor(m):
        nonlocal aberto
        codigo = m.group(1)
        fecha = "</span>" if aberto else ""
        aberto = codigo in cores
        return fecha + (f'<span class="{cores[codigo]}">' if aberto else "")

    corpo = html.escape(saida, quote=False)
    corpo = re.sub(r"\x1b\[([0-9;]*)m", cor, corpo) + ("</span>" if aberto else "")
    corpo = corpo.replace("\x00…", '<span class="d">…</span>')
    if prompt.startswith("#"):
        topo = f'<span class="d">{html.escape(prompt, quote=False)}</span>'
    else:
        topo = f'<span class="p"><b>$</b>{html.escape(prompt[1:], quote=False)}</span>'
    return topo + "\n" + corpo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    desconhecidos = [a for a in argv if a != "--conferir"]
    if desconhecidos:
        print("gerar-demonstracoes: argumento desconhecido: " + desconhecidos[0], file=sys.stderr)
        print(__doc__.strip(), file=sys.stderr)
        return 2
    conferir = "--conferir" in argv
    with open(SITE, encoding="utf-8") as f:
        pagina = f.read()
    nova = pagina
    for nome, cenario in CENARIOS.items():
        with tempfile.TemporaryDirectory() as tmp:
            prompt, saida = cenario(tmp)
        if not saida:
            sys.exit(f"gerar-demonstracoes: o cenário {nome} não imprimiu nada")
        paleta = PALETAS[nome]() if nome in PALETAS else None
        nova, n = re.subn(rf'(<pre data-demo="{nome}"[^>]*>)(.*?)(</pre>)',
                          lambda m: m.group(1) + em_html(prompt, saida, paleta) + m.group(3), nova, count=1, flags=re.S)
        if n != 1:
            sys.exit(f'gerar-demonstracoes: o site não tem <pre data-demo="{nome}">')
    if conferir:
        if nova != pagina:
            print("gerar-demonstracoes: o site mostra uma saída que as peças já não imprimem; "
                  "rode python3 manutencao/gerar-demonstracoes.py")
            sys.exit(1)
        print(f"gerar-demonstracoes: as {len(CENARIOS)} demonstrações do site batem com as peças")
        return 0
    if nova != pagina:
        with open(SITE, "w", encoding="utf-8") as f:
            f.write(nova)
    print(f"gerar-demonstracoes: {len(CENARIOS)} demonstrações gravadas em {os.path.relpath(SITE, RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
