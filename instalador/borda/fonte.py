"""Fonte: o kit e o git dele, lidos do disco.

O kit vale por carga: o `usar` põe o caminho do kit, recalcula se o git dele vale e zera o cache do
pacote. Quem lê o kit lê `fonte.KIT` e `fonte.GIT` na hora da chamada, nunca por import de nome.
"""
import hashlib
import json
import os
import re
import stat
import subprocess

from instalador import versao as versao_mod

KIT = ""
GIT = False
_PACOTE = []


def usar(kit):
    """Põe o kit desta carga, recalcula o GIT, zera o cache do pacote e devolve o GIT."""
    global KIT, GIT
    KIT = kit
    GIT = modo_git()
    del _PACOTE[:]
    return GIT


def ler_manifesto(kit):
    """O maquina.json do kit, como dict. None se não dá para ler."""
    try:
        with open(os.path.join(kit, "maquina.json"), encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def blob(caminho):
    """Hash de blob do git, sem chamar o git: compara o arquivo do projeto com o historico do kit."""
    with open(caminho, "rb") as f:
        dados = f.read()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def modo_git():
    """O git do kit so vale quando o toplevel e o proprio KIT: a regra e a do instalador/versao.py."""
    return versao_mod.em_clone(KIT)


def pacote():
    """(pecas, versao) do pacote: o historico/pecas.json e o version do package.json, ou None se falta
    ou nao le. So existe sem git: o manutencao/gerar-historico.py grava isso no prepack. Le uma vez por execucao."""
    if not _PACOTE:
        _PACOTE.append(_ler_pacote())
    return _PACOTE[0]


def _ler_pacote():
    try:
        with open(os.path.join(KIT, "historico", "pecas.json"), encoding="utf-8") as f:
            hist = json.load(f)["pecas"]
        with open(os.path.join(KIT, "package.json"), encoding="utf-8") as f:
            versao = "v" + json.load(f)["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (hist, versao) if isinstance(hist, dict) else None


def historico(origem):
    """Todo blob que a origem ja teve no git do kit, renomeacoes e resolucoes de merge incluidas. O -m
    mostra o diff do merge contra cada pai: sem ele o blob que so existe no merge (resolvido ou unido a
    mao) nao aparece, e a copia intacta dele no projeto passaria por editada."""
    if not GIT:
        return set((pacote()[0].get(origem) or {}).get("historico") or [])
    r = subprocess.run(["git", "-C", KIT, "log", "--follow", "-m", "--format=", "--raw", "--no-abbrev", "--", origem],
                       capture_output=True, text=True)
    hashes = set()
    for linha in r.stdout.splitlines():
        if linha.startswith(":"):
            hashes.update(linha.split()[2:4])
    hashes.discard("0" * 40)
    return hashes


def executavel(caminho):
    return bool(os.stat(caminho).st_mode & stat.S_IXUSR)


def alteradas():
    """O sujas() do pacote: arquivo do manifesto que nao bate com o atual registrado no historico.
    Sem git nao ha status; o blob registrado no prepack e o que o pacote tinha ao sair."""
    hist = pacote()[0]
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        origens = [p["origem"] for p in json.load(f)["pecas"]]
    achadas = set()
    for o in origens:
        c = os.path.join(KIT, o)
        arquivos = []
        if os.path.isdir(c):
            for raiz, dirs, arqs in os.walk(c):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                arquivos += [os.path.relpath(os.path.join(raiz, a), KIT) for a in sorted(arqs)]
        elif os.path.isfile(c):
            arquivos = [o]
        achadas.update(a for a in arquivos if (hist.get(a) or {}).get("atual") != blob(os.path.join(KIT, a)))
    return sorted(achadas)


def sujas(com_instancias=False):
    """Origens do manifesto com mudanca nao commitada no kit. Copia suja nao bate com commit
    nenhum: no projeto ela viraria editada inexplicavel. Aconteceu: o safety-net.sh de
    um projeto nao casava com blob nenhum do historico, porque veio de um kit sujo.

    O status sai com -z: sem ele, o git poe entre aspas e escapa o nome com espaco ou acento, e a
    peca suja passaria por limpa. O instalar pede tambem os templates das instancias. Falha fechada:
    se o git nao responde, levanta OSError, e quem chama recusa em vez de seguir com kit sujo."""
    r = subprocess.run(["git", "-C", KIT, "status", "--porcelain", "-z", "-uall", "--no-renames"],
                       capture_output=True)
    if r.returncode != 0:
        raise OSError("o git status do kit falhou: "
                      + (r.stderr.decode("utf-8", "replace").strip() or "saida %d" % r.returncode))
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    origens = [p["origem"] for p in manifesto["pecas"]]
    if com_instancias:
        origens += [i["origem"] for i in manifesto.get("instancias", [])]
    caminhos = [os.fsdecode(e[3:]) for e in r.stdout.split(b"\0") if len(e) > 3]
    return sorted({c for c in caminhos if any(c == o or c.startswith(o + "/") for o in origens)})


def texto_do_blob(h):
    """Conteúdo de uma versão que o kit já teve: do git do kit, ou do historico/ do pacote. O pacote só leva o
    texto antigo das instâncias e do pre-commit (com_texto, no gerar-historico.py): leitor novo entra lá."""
    if not re.fullmatch(r"[0-9a-f]{40}", h):
        return None
    if GIT:
        r = subprocess.run(["git", "-C", KIT, "cat-file", "blob", h], capture_output=True)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    try:
        with open(os.path.join(KIT, "historico", "objetos", h), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None
