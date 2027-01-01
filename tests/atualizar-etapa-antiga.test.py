#!/usr/bin/env python3
"""O atualizar avisa da `etapa` antiga, e só dela: a entrada da etapa em `lacunas_aposentadas` acha o arquivo que
traz a frase velha (a árvore suja fora do `escreve` que devolve `STATUS: bloqueado`), com o rótulo da própria
entrada, e não acha a `etapa` nova. A entrada do servidor segue com o rótulo "servidor". A frase da `etapa` cita o
`condutor`, e a `spec-acompanha` da 1.6.2, com o `GATILHOS` preenchido ou não, ganha o aviso "gancho"; a da versão, não.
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


def fonte(arq, peca="etapa"):
    """O caminho da peça (`etapa`, ou `condutor`) do kit que vira `arq` no projeto."""
    return "pecas/" + ("claude" if arq.startswith(".claude") else "opencode") + f"/agents/{peca}.md"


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

    # As peças de 20 minutos (T-4006): a etapa e o condutor de antes do --longo esperavam até somar 20 minutos.
    # O atualizar avisa das duas, nos dois runtimes, sem a instância nova conter a frase.
    for peca in ("etapa", "condutor"):
        nova = next(d for d in MANIFESTO["lacunas_aposentadas"] if d.get("entrada") == peca and d["marcador"] == "até somar 20 minutos")
        conferir(f"a entrada de 20 minutos da {peca} tem rótulo e os dois runtimes",
                 nova.get("rotulo") == peca and nova["arquivos"] == [f".claude/agents/{peca}.md", f".opencode/agents/{peca}.md"])
        for arq in nova["arquivos"]:
            conferir(f"a {peca} nova ({fonte(arq, peca)}) não traz a frase de 20 minutos",
                     nova["marcador"] not in ler(fonte(arq, peca)))
            with open(os.path.join(proj, arq), "w", encoding="utf-8") as f:
                f.write(f"# {peca}\n3. Espera. {nova['marcador']}.\n")
            achados = [p for p in pendencias.lacunas_aposentadas(MANIFESTO, proj) if p["onde"] == arq and "somar 20 minutos" in p["texto"]]
            conferir(f"a {peca} antiga em {arq} dá um passo, com o rótulo {peca}",
                     len(achados) == 1 and achados[0]["rotulo"] == peca and "Passo 4" in achados[0]["texto"])
    saida = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj], env=env,
                           capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL).stdout
    for peca, nome in (("etapa", "é a `etapa` antiga"), ("condutor", "é o `condutor` antigo")):
        for arq in (f".claude/agents/{peca}.md", f".opencode/agents/{peca}.md"):
            linhas = [ln for ln in saida.splitlines() if nome in ln and "somar 20 minutos" in ln and arq in ln]
            conferir(f"o atualizar imprime a linha de 20 minutos da {peca} em {arq}", len(linhas) == 1)

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\natualizar-etapa-antiga: 0 falha(s)")
