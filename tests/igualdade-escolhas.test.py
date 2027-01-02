#!/usr/bin/env python3
"""Igualdade das escolhas com o código de hoje (T-2101, AC-2101).

Cada combinação de ignorar (maquina, time, nao) × versionar (nenhum, spec, docs, ambos) × trava (sim, nao),
mais o caso das listas migradas do pre-commit (liberar e naoversionar no kit.json), é instalada de verdade
numa pasta temporária com `instalar.py --etapa ignorar`. O teste copia o pre-commit para spec/_fontes/hooks,
reinstala, roda o atualizar.py --aplicar e mede o que ficou: o .git/info/exclude, o .gitignore, o
core.hooksPath, os caminhos que o pre-commit recusa (um arquivo de cada caminho candidato, commitado com o
hook ligado) e o kit.json.

Sem --gravar, compara cada medida byte a byte com o gabarito em tests/fixtures/igualdade/<caso>/. Com
--gravar, grava os gabaritos. Os gabaritos são do código de hoje: a F1 tem de sair destes mesmos bytes.
Nada é normalizado: as medidas não carregam o caminho temporário, a data nem a versão.
"""
import json
import os
import re
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
GABARITOS = os.path.join(AQUI, "tests", "fixtures", "igualdade")
GRAVAR = "--gravar" in sys.argv
FALHAS = []
TOTAL = 0
BASE = None
KIT = None
ENV = None

IGNORAR = ["maquina", "time", "nao"]
VERSIONAR = ["nenhum", "spec", "docs", "ambos"]
TRAVA = ["sim", "nao"]
# Um arquivo de cada caminho que o pre-commit pode recusar (a lista fixa e as listas do kit.json), mais controles.
CANDIDATOS = [
    "spec/rascunho.md", ".claude/teste.json", ".opencode/teste.json", "CLAUDE.md", "AGENTS.md",
    ".mcp.json", "opencode.json", "docs/nota.md", "notas/rascunho.md", "src/app.py",
]
ARQUIVOS = ["exclude", "gitignore", "hooksPath", "recusados", "kit.json"]
ETAPAS = ["--etapa", "ignorar", "--etapa", "trava"]
AUSENTE = b"<ausente>\n"
SEM_HOOKSPATH = b"<sem valor>\n"
# A lista migrada: liberar tira o CLAUDE.md da lista do kit e naoversionar soma notas/ a ela.
LISTAS_MIGRADAS = {"git": {"ignorar": "maquina", "trava": True, "versionar": "nenhum",
                           "liberar": ["CLAUDE.md"], "naoversionar": ["notas/"]}}


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def ler_bytes(caminho):
    if not os.path.exists(caminho):
        return AUSENTE
    with open(caminho, "rb") as f:
        return f.read()


def ler_gabarito(pasta, arquivo):
    caminho = os.path.join(pasta, arquivo)
    if not os.path.isfile(caminho):
        return None
    with open(caminho, "rb") as f:
        return f.read()


def normalizar(bruto):
    """Só o kit.json tem o que muda sem mudar a escolha: a versão (git describe do kit, que anda a cada commit)
    e a data de hoje. Troca essas duas linhas por marcas; o resto segue byte a byte."""
    if bruto == AUSENTE:
        return bruto
    bruto = re.sub(rb'"versao": "[^"]*"', b'"versao": "<versao>"', bruto)
    return re.sub(rb'"atualizado_em": "[^"]*"', b'"atualizado_em": "<data>"', bruto)


def diferencas(medida, gabarito):
    """Os nomes das medidas que não são iguais, byte a byte, ao gabarito (None = gabarito ausente)."""
    return [a for a in ARQUIVOS if medida.get(a) != gabarito.get(a)]


def preparar():
    global BASE, KIT, ENV
    BASE = tempfile.mkdtemp(prefix="igualdade-")
    home = os.path.join(BASE, "home")
    os.makedirs(home)
    gitconfig = os.path.join(BASE, "gitconfig")
    with open(gitconfig, "w", encoding="utf-8") as f:
        f.write("[user]\n\tname = Teste\n\temail = teste@example.com\n[init]\n\tdefaultBranch = main\n")
    ENV = os.environ.copy()
    ENV.update(HOME=home, GIT_CONFIG_GLOBAL=gitconfig, GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_SYSTEM=os.devnull, PYTHONDONTWRITEBYTECODE="1")
    # O kit é o clone do HEAD com o instalar, o atualizar e o instalador do working tree por cima.
    KIT = os.path.join(BASE, "kit")
    subprocess.run(["git", "clone", "-q", AQUI, KIT], check=True, env=ENV)
    shutil.copy2(os.path.join(AQUI, "instalar.py"), os.path.join(KIT, "instalar.py"))
    shutil.copy2(os.path.join(AQUI, "atualizar.py"), os.path.join(KIT, "atualizar.py"))
    shutil.rmtree(os.path.join(KIT, "instalador"))
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(KIT, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(AQUI, "pecas", "scripts", "segredos.py"),
                os.path.join(KIT, "pecas", "scripts", "segredos.py"))


def projeto(nome):
    p = os.path.join(BASE, "projetos", nome)
    os.makedirs(p)
    subprocess.run(["git", "-C", p, "init", "-q"], check=True, capture_output=True, env=ENV)
    return p


def rodar(proj, *argumentos):
    return subprocess.run([sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", proj,
                           *argumentos],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)


def sonda(proj):
    """Um arquivo de cada candidato, commitado com o hook ligado: devolve os que o pre-commit recusa."""
    recusados = []
    for candidato in CANDIDATOS:
        destino = os.path.join(proj, candidato)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8") as f:
            f.write("prova\n")
        subprocess.run(["git", "-C", proj, "add", "-f", "--", candidato], check=True,
                       capture_output=True, env=ENV)
        r = subprocess.run(["git", "-C", proj, "commit", "-q", "-m", "prova " + candidato],
                           capture_output=True, text=True, env=ENV)
        subprocess.run(["git", "-C", proj, "reset", "-q", "--", candidato], capture_output=True, env=ENV)
        if r.returncode != 0:
            if "pre-commit:" not in r.stderr:
                raise RuntimeError("commit de " + candidato + " falhou fora do pre-commit: " + r.stderr)
            recusados.append(candidato)
    return sorted(recusados)


def medir(proj):
    hooks = subprocess.run(["git", "-C", proj, "config", "--get", "core.hooksPath"],
                           capture_output=True, text=True, env=ENV).stdout.strip()
    return {
        "exclude": ler_bytes(os.path.join(proj, ".git", "info", "exclude")),
        "gitignore": ler_bytes(os.path.join(proj, ".gitignore")),
        "hooksPath": (hooks + "\n").encode("utf-8") if hooks else SEM_HOOKSPATH,
        "recusados": "".join(c + "\n" for c in sonda(proj)).encode("utf-8"),
        "kit.json": normalizar(ler_bytes(os.path.join(proj, "spec", "_fontes", "kit.json"))),
    }


def casos():
    for i in IGNORAR:
        for v in VERSIONAR:
            for t in TRAVA:
                yield f"{i}-{v}-{t}", ["--ignorar", i, "--versionar", v, "--trava", t], None
    yield ("listas-migradas", ["--ignorar", "maquina", "--versionar", "nenhum", "--trava", "sim"],
           LISTAS_MIGRADAS)


def executar(nome, args, kit_json):
    proj = projeto(nome)
    if kit_json is not None:
        os.makedirs(os.path.join(proj, "spec", "_fontes"))
        with open(os.path.join(proj, "spec", "_fontes", "kit.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(kit_json, indent=1, ensure_ascii=False) + "\n")
    # O core.hooksPath é da etapa trava, não da ignorar: sem --etapa trava, a trava sim não grava nada.
    r1 = rodar(proj, *ETAPAS, *args, "--sem-perguntas")
    hook = os.path.join(proj, "spec", "_fontes", "hooks", "pre-commit")
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    shutil.copyfile(os.path.join(AQUI, "pecas", "hooks", "pre-commit"), hook)
    os.chmod(hook, 0o755)
    r2 = rodar(proj, *ETAPAS, *args, "--sem-perguntas")
    ra = subprocess.run([sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", proj, "--aplicar"],
                        stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)
    return proj, (r1, r2, ra)


def gravar(nome, medida):
    pasta = os.path.join(GABARITOS, nome)
    os.makedirs(pasta, exist_ok=True)
    for arquivo in ARQUIVOS:
        with open(os.path.join(pasta, arquivo), "wb") as f:
            f.write(medida[arquivo])


def sem_ambiente(proj):
    """Os casos do par legado e sem grupo à parte não criam o sobreposto (HOME/.prumo) nem a ligação no .git/config."""
    ligacao = subprocess.run(["git", "-C", proj, "config", "--local", "--get", "prumo.ambiente"],
                             capture_output=True, text=True, env=ENV)
    return not os.path.exists(os.path.join(ENV["HOME"], ".prumo")) and ligacao.returncode != 0


def resumo_dos_destinos():
    """O kit.json com git.destinos ganha o git.resumo (T-2315, AC-2318), e o sem git.destinos não: o gabarito do
    par legado segue byte a byte, e o resumo só se confere à parte, no caso que tem destinos."""
    proj = projeto("destinos-junto")
    r = rodar(proj, "--etapa", "ignorar", "--ambiente", "junto", "--sem-perguntas")
    git = json.loads(ler_bytes(os.path.join(proj, "spec", "_fontes", "kit.json")) or b"{}").get("git", {})
    conferir("o caso com git.destinos grava o git.resumo, e sem aparte não cria o sobreposto",
             r.returncode == 0 and isinstance(git.get("resumo"), str) and git["resumo"] and sem_ambiente(proj))


def mutacao():
    """Um byte trocado num gabarito tem de aparecer como diferença: o comparador não pode deixar passar."""
    pasta = os.path.join(GABARITOS, "maquina-nenhum-sim")
    original = ler_gabarito(pasta, "kit.json")
    trocado = bytearray(original)
    trocado[len(trocado) // 2] ^= 0x01
    conferir("um byte trocado no gabarito é apontado como diferença",
             diferencas({"kit.json": bytes(trocado)}, {"kit.json": original}) == ["kit.json"])


def main():
    preparar()
    try:
        for nome, args, kit_json in casos():
            proj, (r1, r2, ra) = executar(nome, args, kit_json)
            conferir(nome + ": instalar, reinstalar e atualizar sem erro",
                     r1.returncode == 0 and r2.returncode == 0 and "Traceback" not in ra.stderr)
            medida = medir(proj)
            if GRAVAR:
                gravar(nome, medida)
                continue
            conferir(nome + ": o par legado não ganha git.resumo nem cria o sobreposto",
                     b'"resumo"' not in medida["kit.json"] and sem_ambiente(proj))
            gabarito = {a: ler_gabarito(os.path.join(GABARITOS, nome), a) for a in ARQUIVOS}
            difere = diferencas(medida, gabarito)
            conferir(nome + ": as 5 medidas iguais ao gabarito" if not difere
                     else nome + ": difere do gabarito em " + ", ".join(difere), not difere)
        if not GRAVAR:
            resumo_dos_destinos()
        mutacao()
    finally:
        shutil.rmtree(BASE, ignore_errors=True)
    print("\n%d de %d conferências ok" % (TOTAL - len(FALHAS), TOTAL))
    sys.exit(1 if FALHAS else 0)


if __name__ == "__main__":
    main()
