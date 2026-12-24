#!/usr/bin/env python3
"""O atualizar avisa da `etapa` antiga, e só dela: a entrada da etapa em `lacunas_aposentadas` acha o arquivo que
traz a frase velha (a árvore suja fora do `escreve` que devolve `STATUS: bloqueado`), com o rótulo da própria
entrada, e não acha a `etapa` nova. A entrada do servidor segue com o rótulo "servidor". A frase da `etapa` cita o
`condutor`, e a `spec-acompanha` da 1.6.2, com o `GATILHOS` preenchido ou não, ganha o aviso "gancho"; a da versão, não.
A tabela de casos da trava (`.claude/hooks/safety-net.fixtures.txt`) segue a mesma regra, com o rótulo "trava": a da 1.7.0 ganha o aviso, a de hoje não, e todo comando que muda de veredito entre as tags e hoje cita um marcador declarado.
Uso: python3 tests/atualizar-etapa-antiga.test.py
"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
from instalador import pendencias  # noqa: E402

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(rel):
    with open(os.path.join(AQUI, rel), encoding="utf-8") as f:
        return f.read()


def fonte(arq):
    """O caminho da `etapa` do kit que vira `arq` no projeto."""
    return "pecas/" + ("claude" if arq.startswith(".claude") else "opencode") + "/agents/etapa.md"


MANIFESTO = json.loads(ler("maquina.json"))
ENTRADA = next(d for d in MANIFESTO["lacunas_aposentadas"] if d.get("entrada") == "etapa")
VELHA = ENTRADA["marcador"]
conferir("a entrada da etapa tem rótulo e os dois arquivos da etapa",
         ENTRADA.get("rotulo") == "etapa" and ENTRADA["arquivos"] == [".claude/agents/etapa.md", ".opencode/agents/etapa.md"])
conferir("a frase da entrada cita o Passo 4 e cabe em 25 palavras",
         "Passo 4" in ENTRADA["frase"] and len(ENTRADA["frase"].replace("`", "").split()) <= 25)
conferir("a frase da etapa cita o condutor junto", "o `condutor` junto" in ENTRADA["frase"])
for arq in ENTRADA["arquivos"]:
    conferir(f"a etapa nova ({fonte(arq)}) não traz a frase velha", VELHA not in ler(fonte(arq)))
    # a frase velha é a da 1.6.2, quando a tag existe na cópia
    r = subprocess.run(["git", "-C", AQUI, "show", "v1.6.2:" + fonte(arq)], capture_output=True, text=True)
    if r.returncode == 0:
        conferir(f"a etapa da 1.6.2 ({fonte(arq)}) traz a frase velha", VELHA in r.stdout)

with tempfile.TemporaryDirectory() as proj:
    cfg = os.path.join(proj, "gitconfig")
    open(cfg, "w").close()
    env = {**os.environ, "HOME": proj, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
    r = subprocess.run([sys.executable, os.path.join(AQUI, "instalar.py"), "--projeto", proj, "--runtimes", "claude,opencode",
                        "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas"],
                       env=env, capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL)
    conferir("o preparo instalou", r.returncode == 0)
    velha = os.path.join(proj, ENTRADA["arquivos"][0])
    conferir("com a etapa nova instalada, a entrada não acha nada", pendencias.lacunas_aposentadas(MANIFESTO, proj) == [])
    with open(velha, "w", encoding="utf-8") as f:
        f.write("# etapa\n3. Retomar. Arquivo sujo fora de todo `escreve`: " + VELHA + ".\n")
    r = pendencias.lacunas_aposentadas(MANIFESTO, proj)
    conferir("a etapa velha dá um passo, com o rótulo da entrada; a nova (o outro runtime) não dá nenhum",
             len(r) == 1 and r[0]["onde"] == ENTRADA["arquivos"][0] and r[0]["rotulo"] == "etapa"
             and "Passo 4" in r[0]["texto"])
    sem_rotulo = {"lacunas_aposentadas": [{k: v for k, v in ENTRADA.items() if k != "rotulo"}]}
    conferir("a entrada sem rótulo usa o padrão servidor",
             pendencias.lacunas_aposentadas(sem_rotulo, proj)[0]["rotulo"] == "servidor")
    conferir("sem a chave no manifesto, nada", pendencias.lacunas_aposentadas({}, proj) == [])
    saida = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj], env=env,
                           capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL).stdout
    linhas = [ln for ln in saida.splitlines() if "é a `etapa` antiga" in ln]
    conferir("o atualizar imprime a linha com o rótulo etapa, só do arquivo velho",
             len(linhas) == 1 and linhas[0].lstrip().startswith("etapa") and ENTRADA["arquivos"][0] in linhas[0])

    # A spec-acompanha é do projeto, e o atualizar não a troca: a cópia antiga só se descobre pelo aviso.
    gancho = os.path.join("spec", "_fontes", "hooks", "spec-acompanha")
    destino = os.path.join(proj, gancho)

    def avisos_do_gancho():
        return [p for p in pendencias.lacunas_aposentadas(MANIFESTO, proj) if p["onde"] == gancho]

    def linhas_do_atualizar():
        saida = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj], env=env,
                               capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL).stdout
        return [ln for ln in saida.splitlines() if ln.lstrip().startswith("gancho")]

    conferir("com a spec-acompanha da versão instalada, nenhum aviso do gancho",
             os.path.isfile(destino) and avisos_do_gancho() == [] and linhas_do_atualizar() == [])
    r = subprocess.run(["git", "-C", AQUI, "show", "v1.6.2:pecas/hooks/spec-acompanha"], capture_output=True, text=True)
    # sem a tag na cópia (clone raso), o trecho que a 1.6.2 imprime
    antiga = r.stdout if r.returncode == 0 else (
        'GATILHOS=(\n)\naviso "  2. se a spec ja esta correta, acrescentar uma linha de trailer a mensagem"\n')
    preenchida = antiga.replace("GATILHOS=(\n", 'GATILHOS=(\n  "src/modelos/|spec/produto.md|entidades|A"\n', 1)
    for nome, texto in (("intacta", antiga), ("com o GATILHOS preenchido", preenchida)):
        with open(destino, "w", encoding="utf-8") as f:
            f.write(texto)
        r = avisos_do_gancho()
        linhas = linhas_do_atualizar()
        conferir(f"a spec-acompanha da 1.6.2 {nome} ganha um aviso, com o rótulo gancho e o que fazer",
                 len(r) == 1 and r[0]["rotulo"] == "gancho" and "GATILHOS" in r[0]["texto"]
                 and "Passo 4" in r[0]["texto"])
        conferir(f"o atualizar imprime a linha do gancho ({nome})", len(linhas) == 1 and gancho in linhas[0])
    conferir("o preenchimento do teste entrou na cópia", preenchida != antiga)

    # A tabela de casos da trava é do projeto, e o atualizar não a troca: a cópia antiga só se descobre pelo aviso.
    tabela = os.path.join(".claude", "hooks", "safety-net.fixtures.txt")
    destino_tabela = os.path.join(proj, tabela)
    os.makedirs(os.path.dirname(destino_tabela), exist_ok=True)
    ENTRADA_TABELA = next((d for d in MANIFESTO.get("lacunas_aposentadas", []) if d.get("entrada") == "safety-net"), {})
    conferir("a entrada safety-net de lacunas_aposentadas aponta a tabela da trava, com o rótulo trava",
             ENTRADA_TABELA.get("rotulo") == "trava" and ENTRADA_TABELA.get("arquivos") == [tabela])
    MARCADOR_TABELA = ENTRADA_TABELA.get("marcador", "<sem marcador>")

    def avisos_da_tabela():
        return [p for p in pendencias.lacunas_aposentadas(MANIFESTO, proj) if p["onde"] == tabela]

    def linhas_da_trava():
        saida = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj], env=env,
                               capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL).stdout
        return [ln for ln in saida.splitlines() if ln.lstrip().startswith("trava")]

    with open(destino_tabela, "w", encoding="utf-8") as f:
        f.write(ler(os.path.join("pecas", "claude", "hooks", "safety-net.fixtures.txt")))
    conferir("com a tabela de hoje do kit, nenhum aviso da trava", avisos_da_tabela() == [] and linhas_da_trava() == [])
    r = subprocess.run(["git", "-C", AQUI, "show", "v1.7.0:pecas/claude/hooks/safety-net.fixtures.txt"],
                       capture_output=True, text=True)
    # sem a tag na cópia (clone raso), as linhas que a 1.7.0 traz com o caso que mudou de lado
    antiga = r.stdout if r.returncode == 0 else (
        "BLOQUEIA cd {REPO} && git grep --no-index -n X -- ':!.env'\n"
        "PASSA cd {REPO} && git grep --no-index -n X -- ':!.env' ':!*.lock'\n"
        "PASSA grep -rn minha_tabela src\n")
    trocada = antiga.replace("minha_tabela", "clientes")
    for nome, texto in (("intacta", antiga), ("com minha_tabela trocado por clientes", trocada)):
        with open(destino_tabela, "w", encoding="utf-8") as f:
            f.write(texto)
        r = avisos_da_tabela()
        linhas = linhas_da_trava()
        conferir(f"a tabela da 1.7.0 {nome} ganha um aviso, com o rótulo trava e os dois vereditos",
                 len(r) == 1 and r[0]["rotulo"] == "trava" and "PASSA" in r[0]["texto"] and "BLOQUEIA" in r[0]["texto"])
        conferir(f"o atualizar imprime uma linha só com o rótulo trava ({nome})", len(linhas) == 1)
    conferir("o nome trocado entrou na cópia", trocada != antiga)
    # trocar PASSA por BLOQUEIA na linha que começa com o marcador tira o aviso
    virada = "\n".join(ln.replace("PASSA ", "BLOQUEIA ", 1) if ln.startswith(MARCADOR_TABELA) else ln
                       for ln in trocada.split("\n"))
    with open(destino_tabela, "w", encoding="utf-8") as f:
        f.write(virada)
    conferir("trocado PASSA por BLOQUEIA na linha do marcador, o aviso da trava some",
             avisos_da_tabela() == [] and linhas_da_trava() == [])


def vereditos(texto):
    """Comando -> (veredito, linha), das linhas PASSA e BLOQUEIA de uma tabela de casos da trava."""
    out = {}
    for ln in texto.splitlines():
        v, _, cmd = ln.strip().partition(" ")
        if v in ("PASSA", "BLOQUEIA"):
            out[cmd] = (v, ln.strip())
    return out


# Em cada tag que tem a tabela, todo comando que muda de veredito até hoje tem de conter um marcador que
# lacunas_aposentadas declara para ela; sem o marcador, o atualizar não avisa a quem trocou a linha.
tabela_de_hoje = vereditos(ler(os.path.join("pecas", "claude", "hooks", "safety-net.fixtures.txt")))
marcadores = [d["marcador"] for d in MANIFESTO["lacunas_aposentadas"] if tabela in d.get("arquivos", [])]
tags = subprocess.run(["git", "-C", AQUI, "tag", "--list", "v*"], capture_output=True, text=True).stdout.split()
if not tags:
    print("ok     a classe da tabela da trava: não havia tag na cópia")
achadas = []
for tag in tags:
    r = subprocess.run(["git", "-C", AQUI, "show", tag + ":pecas/claude/hooks/safety-net.fixtures.txt"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        continue
    for cmd, (v_tag, linha) in vereditos(r.stdout).items():
        if cmd in tabela_de_hoje and tabela_de_hoje[cmd][0] != v_tag and not any(m in linha for m in marcadores):
            achadas.append((tag, linha))
for tag, linha in achadas:
    conferir(f"{tag}: o comando muda de veredito sem marcador declarado em lacunas_aposentadas: {linha}", False)
if tags and not achadas:
    conferir(f"a classe da tabela da trava: em {len(tags)} tags, cada veredito que mudou tem marcador declarado", True)

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\natualizar-etapa-antiga: 0 falha(s)")
