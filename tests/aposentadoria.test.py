#!/usr/bin/env python3
"""Harness da aposentadoria: o destino que a última versão entregava e saiu do kit está em "aposentadas".

Sem a declaração, o projeto que atualiza fica com o arquivo antigo para sempre. Compara o maquina.json (e os
arquivos de cada origem) da maior tag de versão com os de agora, lendo a tag pelo git, sem checkout. A maior
versão, e não o `git describe`: ela não depende do histórico, que o clone raso não tem. Origem que é pasta vale
por arquivo, como na atualização. Sem tag no clone, diz que pulou a comparação e sai 0.

O teste e a tabela da trava, que a 1.10.0 ainda entregava, saem pelo atualizar de quem os tem como o kit entregou, e a
tabela editada fica: num projeto de verdade, instalado numa pasta temporária. Sem a tag v1.10.0 no clone, os dois casos
não rodam.
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from instalador.nucleo import aposentadas  # noqa: E402

VERSAO = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def git(*args):
    return subprocess.run(["git", "-C", KIT, *args], capture_output=True, text=True, check=True).stdout


def maior_versao(tags):
    versoes = [(tuple(map(int, m.groups())), t) for t in tags for m in [VERSAO.fullmatch(t)] if m]
    return max(versoes)[1] if versoes else None


def arquivos_na_tag(tag, origem):
    return git("ls-tree", "-r", "-z", "--name-only", tag, "--", origem).split("\0")[:-1]


def arquivos_agora(origem):
    caminho = os.path.join(KIT, origem)
    if os.path.isfile(caminho):
        return [origem]
    return [os.path.relpath(os.path.join(raiz, nome), KIT)
            for raiz, _, nomes in os.walk(caminho) for nome in nomes]


def destinos(manifesto, arquivos_de):
    """Os destinos de arquivo que o manifesto entrega. As "pastas" ficam fora: o projeto as cria vazias."""
    return {os.path.normpath(os.path.join(item["destino"], os.path.relpath(arquivo, item["origem"])))
            for chave in ("pecas", "instancias") for item in manifesto.get(chave, [])
            for arquivo in arquivos_de(item["origem"])}


def faltando(entregues, manifesto):
    """O que era entregue, saiu e não foi declarado."""
    return sorted(entregues - destinos(manifesto, arquivos_agora) - set(aposentadas.declaradas(manifesto)))


with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
    atual = json.load(f)

conferir("a ultima tag e a maior em ordem de versao, nao em ordem de texto",
         maior_versao(["v1.9.0", "v1.10.0", "v1.2.0"]) == "v1.10.0")
conferir("tag que nao e vX.Y.Z nao conta, e sem versao nao ha tag",
         maior_versao(["v2.0.0-rc1", "v1.0.0", "velha"]) == "v1.0.0" and maior_versao(["velha"]) is None)

# A mutação não depende de tag: o de agora faz o papel da versão anterior, e o CI raso também a roda.
hoje = destinos(atual, arquivos_agora)
mutante = copy.deepcopy(atual)
tirado = os.path.normpath(mutante["pecas"].pop(0)["destino"])
conferir("aposentadoria-faltando-reprova: o destino que sai sem declaracao e nomeado",
         faltando(hoje, mutante) == [tirado])
mutante.setdefault("aposentadas", []).append({"destino": tirado, "entregues": ["0" * 40], "motivo": "teste"})
conferir("o destino que sai e esta nas aposentadas passa", faltando(hoje, mutante) == [])

dentro = os.path.normpath("spec/_fontes/fixtures/arquivo-que-saiu-da-pasta.md")
conferir("arquivo que sai de dentro de uma origem que e pasta tambem e nomeado",
         faltando(hoje | {dentro}, atual) == [dentro])

tag = maior_versao(git("tag", "-l", "v*").split())
nota = ""
if tag is None:
    nota = "; pulou a comparacao: sem tag de versao no clone"
else:
    antes = destinos(json.loads(git("show", f"{tag}:maquina.json")), lambda o: arquivos_na_tag(tag, o))
    sem_declarar = faltando(antes, atual)
    conferir(f"todo destino da {tag} que saiu esta em aposentadas"
             + "".join(f"\n         falta: {d}" for d in sem_declarar), antes and not sem_declarar)

TESTE, TABELA = ".claude/hooks/safety-net.test.sh", ".claude/hooks/safety-net.fixtures.txt"
ULTIMA_COM_ELES = "v1.10.0"


def da_tag(t, destino):
    """O conteúdo que a tag entregava no destino, ou None."""
    r = subprocess.run(["git", "-C", KIT, "show", f"{t}:pecas/claude/hooks/{os.path.basename(destino)}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def copia_do_kit(pasta, env):
    """O kit como está na árvore, commitado numa cópia: o instalar recusa peça com mudança ainda sem commit."""
    copia = os.path.join(pasta, "kit")
    for rel in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")[:-1]:
        if os.path.isfile(os.path.join(KIT, rel)):
            os.makedirs(os.path.dirname(os.path.join(copia, rel)), exist_ok=True)
            shutil.copy2(os.path.join(KIT, rel), os.path.join(copia, rel))
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--no-gpg-sign", "-m", "x"]):
        subprocess.run(["git", "-C", copia, *args], env=env, check=True, capture_output=True)
    return copia


def projeto_instalado(pasta):
    """Um projeto com o kit de hoje, a cópia do kit de onde ele saiu e o ambiente que o atualizar também usa."""
    env = {**os.environ, "HOME": pasta, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    kit, proj = copia_do_kit(pasta, env), os.path.join(pasta, "projeto")
    subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
    subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, "--runtimes", "claude",
                    "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas"],
                   env=env, cwd=proj, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    return kit, proj, env


def atualizar(kit, proj, env, conteudos):
    """Põe os arquivos no projeto, aplica a atualização sem terminal e devolve a saída."""
    for destino, dados in conteudos.items():
        with open(os.path.join(proj, destino), "wb") as f:
            f.write(dados)
    return subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj, "--aplicar"], env=env,
                          cwd=proj, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout


if ULTIMA_COM_ELES in git("tag", "-l", "v*").split():
    declaradas = {a["destino"]: set(a["entregues"]) for a in atual["aposentadas"]}
    entregues = {d: {subprocess.run(["git", "-C", KIT, "hash-object", "--stdin"], input=c, capture_output=True,
                                    check=True).stdout.decode().strip()
                     for c in (da_tag(t, d) for t in git("tag", "-l", "v*").split()) if c is not None}
                 for d in (TESTE, TABELA)}
    with tempfile.TemporaryDirectory() as pasta:
        kit, proj, env = projeto_instalado(pasta)
        ha = lambda destino: os.path.isfile(os.path.join(proj, destino))
        antigos = {d: da_tag(ULTIMA_COM_ELES, d) for d in (TESTE, TABELA)}
        atualizar(kit, proj, env, antigos)
        conferir("o teste e a tabela da trava saem de quem os tem como o kit entregou",
                 not ha(TESTE) and not ha(TABELA)
                 and all(entregues[d] and entregues[d] <= declaradas.get(d, set()) for d in (TESTE, TABELA)))
        editada = antigos[TABELA] + b"PASSA ls caso-do-projeto\n"
        saida = atualizar(kit, proj, env, {TESTE: antigos[TESTE], TABELA: editada})
        with open(os.path.join(proj, TABELA), "rb") if ha(TABELA) else open(os.devnull, "rb") as f:
            ficou = f.read()
        conferir("a tabela da trava editada fica, como sobra",
                 ficou == editada and not ha(TESTE) and re.search(r"^ *sobra +" + re.escape(TABELA), saida, re.M))

falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print(f"aposentadoria: {len(falhas)} falha(s){nota}")
sys.exit(1 if falhas else 0)
