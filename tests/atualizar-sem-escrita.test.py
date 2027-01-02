#!/usr/bin/env python3
"""Harness do diagnóstico do atualizar: sem --aplicar ele não muda nenhum byte do projeto.

Cada projeto é fotografado antes e depois do `atualizar.py` sem flag: caminho e sha256 de toda a árvore,
o .git inteiro (config e índice) incluso; o mtime não conta. Os projetos são os da 1.4.1, da 1.5.1 e da
1.6.0, instalados pelo instalador da própria tag, mais um novo, instalado pelo kit de agora. Sobre os da
1.6.0 e da 1.5.1 vêm duas variações que acendem a detecção de cada ajuste do settings.json: o formato
canônico (o diagnóstico diz o que o --aplicar faria) e o formato próprio (o diagnóstico manda a mão).

O atualizar roda de um clone do kit com os módulos de agora por cima, porque recusa kit sujo. Sem rede.
Sem a tag, o caso não some calado: o checkout do CI precisa de fetch-depth 0.
"""
import atexit
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())  # o macOS passa pelo link /var
TMP = tempfile.mkdtemp(prefix="atualizar-sem-escrita-")
atexit.register(shutil.rmtree, TMP, True)
HOME = os.path.join(TMP, "home")
os.makedirs(HOME)
# A lista de termos é inventada e vem só da chave prumo.termos, na configuração isolada (D1).
with open(os.path.join(TMP, "gitconfig"), "w"):
    pass
with open(os.path.join(TMP, "termos-proibidos"), "w") as f:
    f.write("termo-de-teste\n")
ENV = {k: v for k, v in os.environ.items() if k not in ("PRUMO", "PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME")}
ENV.update(HOME=HOME, GIT_CONFIG_GLOBAL=os.path.join(TMP, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
           GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="prumo.termos",
           GIT_CONFIG_VALUE_0=os.path.join(TMP, "termos-proibidos"), PYTHONDONTWRITEBYTECODE="1")
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd,
                          capture_output=True, text=True, env=ENV)


def foto(raiz):
    """Caminho e sha256 de todo arquivo da árvore, o .git incluso; o link vale pelo alvo."""
    r = {}
    for d, _, arqs in os.walk(raiz):
        for a in arqs:
            c = os.path.join(d, a)
            if os.path.islink(c):
                r[os.path.relpath(c, raiz)] = "link " + os.readlink(c)
            else:
                with open(c, "rb") as f:
                    r[os.path.relpath(c, raiz)] = hashlib.sha256(f.read()).hexdigest()
    return r


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def gravar_json(caminho, cfg, recuo):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg, indent=recuo, ensure_ascii=False) + "\n")


def atualizar(proj, *args):
    return subprocess.run([sys.executable, os.path.join(KIT, "atualizar.py"), *args], cwd=proj, env=ENV,
                          capture_output=True, text=True)


# O kit de agora: um clone do HEAD com os módulos da working tree por cima (nenhum é peça do manifesto,
# então o clone segue limpo). O atualizar.py recusa kit sujo, e o harness não depende da árvore de quem roda.
KIT = os.path.join(TMP, "kit")
ANTIGO = os.path.join(TMP, "antigo")
for destino in (KIT, ANTIGO):
    r = subprocess.run(["git", "clone", "-q", AQUI, destino], capture_output=True, text=True, env=ENV)
    conferir(f"clone do kit em {os.path.basename(destino)}", r.returncode == 0)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
sobrepor = ["atualizar.py", "maquina.json", os.path.join("pecas", "claude", "settings.json"),
            os.path.join("pecas", "scripts", "segredos.py")]
for raiz, dirs, arqs in os.walk(os.path.join(AQUI, "instalador")):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    sobrepor += [os.path.relpath(os.path.join(raiz, a), AQUI) for a in arqs if a.endswith((".py", ".json"))]  # o .json é o dado que os módulos leem
for rel in sobrepor:
    os.makedirs(os.path.dirname(os.path.join(KIT, rel)) or KIT, exist_ok=True)
    shutil.copy(os.path.join(AQUI, rel), os.path.join(KIT, rel))


def instalar(raiz_do_kit, nome, tag=None):
    """Um projeto novo instalado pelo instalador do kit (o da tag, ou o de agora): git init, os dois runtimes."""
    if tag:
        r = git(ANTIGO, "checkout", "-q", tag)
        conferir(f"{nome}: a tag {tag} existe (no CI, o checkout precisa de fetch-depth 0)", r.returncode == 0)
        if r.returncode != 0:
            return None
    proj = os.path.join(TMP, nome)
    os.makedirs(proj)
    git(proj, "init", "-q")
    r = subprocess.run([sys.executable, os.path.join(raiz_do_kit, "instalar.py"), "--projeto", proj,
                        "--runtimes", "claude,opencode", "--sem-perguntas"], cwd=proj, env=ENV,
                       capture_output=True, text=True)
    conferir(f"{nome}: instalado pelo instalador do kit", r.returncode == 0 and os.path.isdir(os.path.join(proj, ".claude")))
    return proj if r.returncode == 0 else None


def diagnosticar(nome, proj, esperado=(), codigo=1):
    """O diagnóstico sem flag: a árvore sai igual, e o que a detecção devia dizer foi dito."""
    antes = foto(proj)
    r = atualizar(proj)
    depois = foto(proj)
    mudou = sorted(c for c in set(antes) | set(depois) if antes.get(c) != depois.get(c))
    conferir(f"{nome}: o diagnóstico não muda nenhum byte do projeto" + (f" (mudou: {mudou[:5]})" if mudou else ""),
             not mudou)
    conferir(f"{nome}: o diagnóstico rodou (código {r.returncode}, esperado {codigo})",
             r.returncode == codigo and "atualizar: kit" in r.stdout)
    for trecho in esperado:
        conferir(f"{nome}: a detecção diz «{trecho}»", trecho in r.stdout)
    return r


# O que o diagnóstico diz, para a detecção de cada ajuste ficar acesa e o teste não passar no vazio.
CANONICO = ("falta o allow do kit para", "o --aplicar poe", "o --aplicar troca o comando por",
            "sem fiacao, ligar", "trava sem a forma que barra", "o --aplicar regrava",
            "atribuicao pendente", "falta devs: 1 (o --aplicar põe")
PROPRIO = ("a mao, porque o settings.json tem formato proprio: colar em permissions.allow",
           "a mao, porque o settings.json tem formato proprio: trocar o comando",
           "a mao, porque o settings.json tem formato proprio: colar",
           "atribuicao a mao: o settings.json tem formato proprio", "falta devs: 1 (o --aplicar põe")

GRAFO = ("# Feature: x\n\n#### AC-001 — A\n\n## Grafo de execução\n\n```plano\nlimite: 2\n"
         "justificativa: tarefas independentes\nparada: x\n### T-001 — Um [pendente]\n- refs: AC-001\n"
         "- depende: -\n- escreve: src/a.ts\n- possui: -\n- le: -\n- contexto: -\n"
         "- prova: aparece\n- verifica: npm test -- um\n- executor: mecanico\n```\n")


def provocar(origem, nome, recuo):
    """Uma cópia do projeto com o que acende a detecção do settings.json, do kit.json e das features:
    o allow do medidor, o attribution, uma fiação, o onFailure de uma trava, um comando do formato antigo
    de peça fora (opcionais desligados) e uma feature de grafo pendente sem `devs:`."""
    proj = os.path.join(TMP, nome)
    shutil.copytree(origem, proj, symlinks=True)
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        pecas = json.load(f)["pecas"]
    fora = {p["destino"] for p in pecas if p.get("opcional") in ("custo", "rodape")}
    cfg_path = os.path.join(proj, ".claude", "settings.json")
    cfg = ler_json(cfg_path)
    cfg.pop("attribution", None)
    perm = cfg.setdefault("permissions", {})
    perm["allow"] = [r for r in perm.get("allow", []) if "verificar-" not in r]
    ligou = tirou = False
    for ev, regras in cfg.get("hooks", {}).items():
        for rg in regras:
            for h in list(rg["hooks"]):
                cmd = h.get("command", "")
                if any(f in cmd for f in fora):
                    peca = next(f for f in fora if f in cmd)  # o formato antigo: so a execucao, sem conferir a peca
                    h["command"] = f'python3 "$CLAUDE_PROJECT_DIR/{peca}"'
                elif h.get("onFailure") == "block" and not tirou:
                    h.pop("onFailure")
                    tirou = True
                elif h.get("onFailure") != "block" and ".claude/hooks/" in cmd and not ligou:
                    rg["hooks"].remove(h)
                    ligou = True
    gravar_json(cfg_path, cfg, recuo)
    kit_json = os.path.join(proj, "spec", "_fontes", "kit.json")
    gravado = ler_json(kit_json)
    gravado["opcionais"] = {"custo": False, "rodape": False}
    gravar_json(kit_json, gravado, 1)
    os.makedirs(os.path.join(proj, "spec", "features"), exist_ok=True)
    with open(os.path.join(proj, "spec", "features", "pendente.md"), "w", encoding="utf-8") as f:
        f.write(GRAFO)
    return proj


novo = instalar(KIT, "novo")
projetos = {"novo": novo}
for tag in ("v1.4.1", "v1.5.1", "v1.6.0"):
    projetos[tag] = instalar(ANTIGO, "proj-" + tag.replace(".", "-"), tag)

for nome, proj in projetos.items():
    if proj:  # o novo já está em dia (sai 0); os das tags têm peça defasada ou faltando (sai 1)
        diagnosticar(nome, proj, codigo=0 if nome == "novo" else 1)

for nome, recuo, esperado in (("canonico", 2, CANONICO), ("proprio", 4, PROPRIO)):
    origem = projetos["v1.6.0"] or projetos["v1.5.1"]
    if origem:
        proj = provocar(origem, "provocado-" + nome, recuo)
        diagnosticar("v1.6.0 com ajustes no settings.json, formato " + nome, proj, esperado)
        if nome == "canonico":
            # O mesmo projeto com --aplicar muda a árvore: sem isso a fotografia não provaria nada.
            antes = foto(proj)
            r = atualizar(proj, "--aplicar")
            conferir("o --aplicar do mesmo projeto muda a árvore (a fotografia enxerga a gravação)",
                     foto(proj) != antes and "allow do kit posto" in r.stdout)

# O sobreposto do atalho 4 também não muda sem --aplicar: a fotografia pega o git-dir dele, que mora no HOME.
proj_ap = os.path.join(TMP, "aparte")
os.makedirs(proj_ap)
git(proj_ap, "init", "-q")
r = subprocess.run([sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", proj_ap, "--runtimes", "claude,opencode",
                    "--sem-perguntas", "--ambiente", "aparte"], cwd=proj_ap, capture_output=True, text=True,
                   env=dict(ENV, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
                            GIT_COMMITTER_EMAIL="t@example.com"))
ambientes = os.path.join(HOME, ".prumo", "ambientes")
sobre = [os.path.join(ambientes, n) for n in os.listdir(ambientes)] if os.path.isdir(ambientes) else []
conferir("aparte: instalado no atalho 4, com o sobreposto no HOME", r.returncode == 0 and len(sobre) == 1)
if r.returncode == 0 and len(sobre) == 1:
    gitdir = sobre[0]
    gancho = os.path.join(gitdir, "hooks", "pre-commit")
    with open(gancho, "w") as f:  # o sobreposto de uma versão antiga: o --aplicar regravaria o gancho e o exclude
        f.write("velho\n")
    with open(os.path.join(gitdir, "info", "exclude"), "w") as f:
        f.write("velho\n")
    antes_proj, antes_sobre = foto(proj_ap), foto(gitdir)
    r = atualizar(proj_ap)
    conferir("aparte: o diagnóstico não muda nenhum byte do projeto nem do sobreposto",
             foto(proj_ap) == antes_proj and foto(gitdir) == antes_sobre and "atualizar: kit" in r.stdout)
    r = atualizar(proj_ap, "--aplicar")
    conferir("aparte: o --aplicar do mesmo projeto muda o sobreposto (a fotografia enxerga a regravação)",
             foto(gitdir) != antes_sobre and "velho" not in open(gancho).read() and "repositório do ambiente regravados" in r.stdout)

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\natualizar-sem-escrita: tudo ok")
