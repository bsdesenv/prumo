#!/usr/bin/env python3
"""Harness do instalador/git.py: repositórios temporários, um por estado.

Prova que maquina, time e nao escrevem onde o plano manda, que linha que já cobre não se repete
(inclusive com o exclude casando antes do .gitignore e com as formas docs, docs/ e /docs/), que
rastreado e .gitignore sem commit viram pendência, que a trava respeita hook próprio e
core.hooksPath alheio, que sem git ou sem resposta só há pendência, e que planejar não escreve.
"""
import json
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
from instalador import acoes as exec_acoes  # noqa: E402
from instalador import git as igit  # noqa: E402

falhas = []
MAN = json.load(open(os.path.join(AQUI, "maquina.json"), encoding="utf-8"))["ignorar"]
HP = "spec/_fontes/hooks"


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


tmp = tempfile.mkdtemp()
os.environ["HOME"] = tmp
os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(tmp, "gitconfig")
os.environ["GIT_CONFIG_SYSTEM"] = os.devnull
for k, v in (("NAME", "Teste"), ("EMAIL", "teste@example.com")):
    os.environ["GIT_AUTHOR_" + k] = os.environ["GIT_COMMITTER_" + k] = v
n = [0]


def g(proj, *a):
    return subprocess.run(["git", "-C", proj, *a], capture_output=True, text=True).stdout.strip()


def repo(init=True):
    n[0] += 1
    p = os.path.join(tmp, f"p{n[0]}")
    os.makedirs(p)
    if init:
        g(p, "init", "-q")
    return p


def escrever(p, rel, texto):
    c = os.path.join(p, rel)
    os.makedirs(os.path.dirname(c), exist_ok=True)
    with open(c, "w", encoding="utf-8") as f:
        f.write(texto)


def ler(p, rel):
    try:
        return open(os.path.join(p, rel), encoding="utf-8").read()
    except OSError:
        return ""


def ctx(p, ignorar=None, trava=None, git="auto", versionar=None, destinos=None):
    valor = {"ignorar": ignorar, "trava": trava, "versionar": versionar}
    if destinos is not None:  # a resposta só traz destinos quando o dev os deu
        valor["destinos"] = destinos
    return {"kit": AQUI, "proj": p, "manifesto": {"ignorar": MAN}, "mem": "",
            "git": p if git == "auto" else git,
            "respostas": {"valor": valor, "origem": {}}}


def rodar(p, etapa, **kw):
    """planeja, executa, planeja de novo: devolve as duas rodadas e o relatório."""
    a1, p1 = igit.planejar(ctx(p, **kw), etapa)
    rel = exec_acoes.executar(a1, p)
    a2, p2 = igit.planejar(ctx(p, **kw), etapa)
    return a1, p1, a2, p2, rel


def linhas(p, rel):
    return ler(p, rel).splitlines()


escolha, time = MAN["escolha"], MAN["time"]

# maquina: sete no exclude, docs/ no .gitignore
p = repo()
a1, p1, a2, p2, _ = rodar(p, "ignorar", ignorar="maquina")
conferir("maquina: os sete caminhos no .git/info/exclude", linhas(p, ".git/info/exclude").count("spec/") == 1
         and all(c in linhas(p, ".git/info/exclude") for c in escolha) and len(escolha) == 7)
conferir("maquina: o docs/ no .gitignore e so ele", linhas(p, ".gitignore") == time)
conferir("maquina: de novo nao ha acao", a2 == [])
conferir("maquina: o .gitignore novo pede commit", any(x["onde"] == ".gitignore" and x["categoria"] == "git" for x in p2))

# time: oito no .gitignore
p = repo()
rodar(p, "ignorar", ignorar="time")
conferir("time: os oito no .gitignore", linhas(p, ".gitignore") == time + escolha and len(time + escolha) == 8)
conferir("time: o exclude fica sem nada", "spec/" not in ler(p, ".git/info/exclude"))

# nao: nada escrito, docs/ pendente
p = repo()
a1, p1, a2, p2, _ = rodar(p, "ignorar", ignorar="nao")
conferir("nao: nenhuma acao e nada escrito", a1 == [] and not os.path.exists(os.path.join(p, ".gitignore"))
         and "spec/" not in ler(p, ".git/info/exclude"))
conferir("nao: o docs/ fica como pendencia", any(x["onde"] == "docs/" and x["categoria"] == "git" for x in p2))

# o exclude casa antes do .gitignore: time ainda escreve no .gitignore
p = repo()
escrever(p, ".git/info/exclude", "\n".join(escolha) + "\n")
a1, *_ = rodar(p, "ignorar", ignorar="time")
conferir("armadilha 3: exclude cobre, o time ainda escreve no .gitignore",
         [a["texto"] for a in a1] == time + escolha)
# e maquina com exclude ja completo nao repete
p = repo()
escrever(p, ".git/info/exclude", "\n".join(escolha) + "\n")
a1, *_ = rodar(p, "ignorar", ignorar="maquina")
conferir("exclude ja cobre: maquina so escreve o docs/", [a["texto"] for a in a1] == time)
# .gitignore ja cobre o caminho: maquina nao duplica no exclude
p = repo()
escrever(p, ".gitignore", "docs/\nspec\n")
a1, *_ = rodar(p, "ignorar", ignorar="maquina")
conferir("gitignore ja cobre o spec/: nao vai ao exclude", "spec/" not in [a["texto"] for a in a1])

# formas do mesmo caminho
for forma in ("docs", "docs/", "/docs/", "**/docs/", "/docs"):
    p = repo()
    escrever(p, ".gitignore", forma + "\n")
    a1, p1, *_ = rodar(p, "ignorar", ignorar="nao")
    conferir(f"forma {forma}: cobre o docs/", not any(x["onde"] == "docs/" and "não está" in x["texto"] for x in p1))
p = repo()
escrever(p, ".gitignore", "# docs/\n!docs/\n")
_, p1, *_ = rodar(p, "ignorar", ignorar="nao")
conferir("comentario e negacao nao cobrem", any("não está" in x["texto"] for x in p1))

# docs/ versionado e versionar sem resposta: o kit é o hóspede, nada de ignore nem de git rm
p = repo()
escrever(p, "docs/uso/a.md", "x\n")
g(p, "add", "-A")
g(p, "commit", "-qm", "base")
a1, p1 = igit.planejar(ctx(p, ignorar="maquina"), "ignorar")
conferir("docs/ versionado sem resposta de versionar: o plano não põe docs/ no .gitignore",
         not any(x.get("arquivo") == ".gitignore" and x.get("texto") == "docs/" for x in a1))
conferir("docs/ versionado sem resposta de versionar: sem git rm, e a pendência pede --versionar",
         not any("git rm --cached" in x["texto"] for x in p1)
         and any(x["onde"] == "versionar" and "docs/ já tem arquivo versionado" in x["texto"]
                 and "--versionar docs" in x["texto"] for x in p1))
# com a escolha explícita de não versionar, o rastreado vira aviso com git rm --cached
_, p1, *_ = rodar(p, "ignorar", ignorar="time", versionar="nenhum")
conferir("rastreado com versionar nenhum: aviso com git rm --cached",
         any(x["onde"] == "docs/" and "git rm --cached -r docs/" in x["texto"] for x in p1))

# .gitignore commitado nao pede commit
g(p, "add", "-A")
g(p, "commit", "-qm", "ignore")
_, p2 = igit.planejar(ctx(p, ignorar="time"), "ignorar")
conferir(".gitignore commitado: sem pendencia de commit", not any(x["onde"] == ".gitignore" for x in p2))

# worktree: o .git e arquivo
p = repo()
escrever(p, "a", "x")
g(p, "add", "-A")
g(p, "commit", "-qm", "base")
wt = os.path.join(tmp, "wt")
g(p, "worktree", "add", "-q", wt, "-b", "ramo")
rodar(wt, "ignorar", ignorar="maquina")
conferir("worktree: o exclude vai ao caminho que o git da",
         "spec/" in ler(p, ".git/info/exclude").splitlines() and os.path.isfile(os.path.join(wt, ".git")))
# a pergunta da trava e a etapa trava olham o mesmo lugar: os hooks da pasta comum do git
from instalador import respostas as R  # noqa: E402
at, pt = igit.planejar(ctx(wt, trava=True), "trava")
conferir("worktree sem hook: a pergunta da trava sai, e a etapa grava o core.hooksPath",
         R.trava_livre(wt) and any(x["tipo"] == "git-config" for x in at))
escrever(p, ".git/hooks/pre-commit", "#!/bin/sh\n")
at, pt = igit.planejar(ctx(wt, trava=True), "trava")
conferir("worktree com hook do clone: a pergunta não sai, e a etapa diz o mesmo",
         not R.trava_livre(wt) and not at and any("Já há hook em uso" in x["texto"] for x in pt))
conferir("worktree: a raiz dele é raiz de git para as perguntas", R.na_raiz_git(wt))

# sem resposta: so pendencia, nenhuma acao, nada escrito
p = repo()
c = ctx(p)
ai, pi = igit.planejar(c, "ignorar")
at, pt = igit.planejar(c, "trava")
conferir("sem resposta: nenhuma acao", ai == [] and at == [])
pi_ign = [x for x in pi if x["onde"] == "ignorar"][0]
conferir("sem resposta: pendencia com o comando",
         "--ignorar maquina" in pi_ign["texto"] and "spec/" in pi_ign["texto"] and "--trava sim" in pt[0]["texto"]
         and pi_ign["categoria"] == "git" and pt[0]["categoria"] == "trava")
conferir("sem versionar: pendencia de git com a flag",
         any(x["onde"] == "versionar" and x["categoria"] == "git" and "--versionar" in x["texto"] for x in pi))
conferir("sem resposta: nada escrito", not os.path.exists(os.path.join(p, ".gitignore"))
         and g(p, "config", "--get", "core.hooksPath") == "")

# trava
p = repo()
a1, p1, a2, p2, _ = rodar(p, "trava", trava=True)
conferir("trava sim: grava core.hooksPath", g(p, "config", "--get", "core.hooksPath") == HP and p1 == [])
conferir("trava sim: de novo nao ha acao nem pendencia", a2 == [] and p2 == [])

p = repo()
escrever(p, ".git/hooks/pre-commit", "#!/bin/sh\n")
escrever(p, ".git/hooks/pre-push.sample", "x\n")
a1, p1, *_ = rodar(p, "trava", trava=True)
conferir("hook proprio: nao muda nada e vira pendencia",
         a1 == [] and g(p, "config", "--get", "core.hooksPath") == "" and "pre-commit" in p1[0]["texto"])

p = repo()
g(p, "config", "core.hooksPath", "outro/hooks")
a1, p1, *_ = rodar(p, "trava", trava=True)
conferir("core.hooksPath alheio: nao muda e vira pendencia",
         a1 == [] and g(p, "config", "--get", "core.hooksPath") == "outro/hooks" and "outro/hooks" in p1[0]["texto"])

p = repo()
g(p, "config", "core.hooksPath", HP)
a1, p1, *_ = rodar(p, "trava", trava=False)
conferir("trava nao com o hooksPath do kit: sobra com --unset",
         a1 == [] and len(p1) == 1 and "git config --unset core.hooksPath" in p1[0]["texto"]
         and g(p, "config", "--get", "core.hooksPath") == HP)
p = repo()
a1, p1, *_ = rodar(p, "trava", trava=False)
conferir("trava nao sem hooksPath: nada", a1 == [] and p1 == [])

# versionar: o que vai ao repositório sai do ignore; o resto segue a resposta de ignorar
p = repo()
rodar(p, "ignorar", ignorar="maquina", versionar="spec")
ex = linhas(p, ".git/info/exclude")
conferir("versionar spec: o spec/ nao entra no exclude, os outros seis entram",
         "spec/" not in ex and all(c in ex for c in escolha if c != "spec/"))
conferir("versionar spec: o docs/ continua no .gitignore", linhas(p, ".gitignore") == time)

p = repo()
rodar(p, "ignorar", ignorar="time", versionar="docs")
conferir("versionar docs no time: o docs/ nao vai ao .gitignore, o resto vai",
         linhas(p, ".gitignore") == [c for c in escolha])

p = repo()
rodar(p, "ignorar", ignorar="maquina", versionar="ambos")
ex = linhas(p, ".git/info/exclude")
conferir("versionar ambos no maquina: nada de spec/ nem docs/ no ignore, seis no exclude",
         "spec/" not in ex and all(c in ex for c in escolha if c != "spec/")
         and linhas(p, ".gitignore") == [])

p = repo()
escrever(p, ".gitignore", "docs/\n")
a, pp = igit.planejar(ctx(p, ignorar="time", versionar="docs"), "ignorar")
conferir("versionar docs com docs/ ja no .gitignore: pendencia para tirar a linha",
         any(x["onde"] == "docs/" and x["categoria"] == "git" and "versionar" in x["texto"] for x in pp))
conferir("versionar docs: nenhuma acao escreve docs/", all(x["texto"] != "docs/" for x in a))

# mudar a escolha gravada no kit.json tira as linhas exatas do ignore antigo
def gravar_kit(p, ignorar, versionar):
    escrever(p, "spec/_fontes/kit.json", json.dumps({"git": {"ignorar": ignorar,
                                                             "versionar": versionar}}) + "\n")


p = repo()
escrever(p, ".git/info/exclude", "\n".join(escolha) + "\n")
escrever(p, ".gitignore", "docs/\nbackend/.env\n")
gravar_kit(p, "maquina", "nenhum")
a1, p1, a2, p2, rel = rodar(p, "ignorar", ignorar="maquina", versionar="ambos")
conferir("maquina, nenhum -> ambos: spec/ e docs/ saem do ignore e o git deixa de casar",
         "spec/" not in linhas(p, ".git/info/exclude")
         and "docs/" not in linhas(p, ".gitignore")
         and subprocess.run(["git", "-C", p, "check-ignore", "-q", "spec/x"],
                            capture_output=True).returncode != 0
         and subprocess.run(["git", "-C", p, "check-ignore", "-q", "docs/x"],
                            capture_output=True).returncode != 0
         and "backend/.env" in linhas(p, ".gitignore"))
conferir("maquina, nenhum -> ambos: a segunda rodada não escreve nada",
         a2 == [] and p2 == [] or not [x for x in a2 if x["tipo"] in ("linha", "linha-fora")])

p = repo()
gravar_kit(p, "maquina", "ambos")
a1, *_ = rodar(p, "ignorar", ignorar="maquina", versionar="nenhum")
conferir("ambos -> nenhum: as linhas do kit voltam ao .gitignore e ao exclude",
         "spec/" in linhas(p, ".git/info/exclude") and "docs/" in linhas(p, ".gitignore"))

p = repo()
escrever(p, ".gitignore", "\n".join(time + escolha) + "\n")
gravar_kit(p, "time", "nenhum")
a1, *_ = rodar(p, "ignorar", ignorar="maquina", versionar="nenhum")
conferir("time -> maquina: a escolha sai do .gitignore e entra no exclude",
         "spec/" not in linhas(p, ".gitignore")
         and all(c in linhas(p, ".git/info/exclude") for c in escolha)
         and linhas(p, ".gitignore") == time)

p = repo()
gravar_kit(p, "time", "nenhum")
escrever(p, ".gitignore", "\n".join(time + escolha) + "\n")
a1, *_ = rodar(p, "ignorar", ignorar="nao", versionar="nenhum")
conferir("time -> nao: as linhas do kit saem e o exclude não as recebe",
         [l for l in linhas(p, ".gitignore") if l] == []
         and "spec/" not in linhas(p, ".git/info/exclude"))

# sem registro anterior, não se remove linha de terceiros: fica a pendência manual
p = repo()
escrever(p, ".gitignore", "spec/\n")
a, pp = igit.planejar(ctx(p, ignorar="maquina", versionar="ambos"), "ignorar")
conferir("sem kit.json: não remove linha antiga e mantém a pendência",
         all(x["tipo"] != "linha-fora" for x in a)
         and any(x["onde"] == "spec/" and "versionar" in x["texto"] for x in pp))

# AC-2102: com git.destinos no kit.json, o info/exclude recebe as linhas do destinos.py e o .gitignore nao ganha linha
GRUPOS = json.load(open(os.path.join(AQUI, "maquina.json"), encoding="utf-8"))["grupos"]
DEST_AGENTE = {"spec": "projeto", "planos": "projeto", "agente": "maquina", "instrucoes": "maquina"}
LINHAS_AGENTE = [".claude", ".opencode", ".mcp.json", "opencode.json", "CLAUDE.md", "AGENTS.md"]


def gravar_destinos(p, destinos, legado=None):
    git_kit = dict(legado or {})
    git_kit["destinos"] = destinos
    escrever(p, "spec/_fontes/kit.json", json.dumps({"git": git_kit}) + "\n")


def ctx_grupos(p, **kw):
    c = ctx(p, **kw)
    c["manifesto"]["grupos"] = GRUPOS
    return c


def sem_comentario(p, rel):
    return [l for l in linhas(p, rel) if l and not l.startswith("#")]


# com git.destinos no kit.json e sem resposta legada, o .gitignore nao ganha linha (o legado escreveria docs/)
p = repo()
gravar_destinos(p, DEST_AGENTE)
a1, p1 = igit.planejar(ctx_grupos(p), "ignorar")
exec_acoes.executar(a1, p)
conferir("destinos: o .gitignore nao ganha linha (nem o docs/ da escolha legada)",
         not os.path.exists(os.path.join(p, ".gitignore")) and all(x.get("arquivo") != ".gitignore" for x in a1))
conferir("destinos: o info/exclude recebe as linhas do destinos.py, e so elas",
         sorted(sem_comentario(p, ".git/info/exclude")) == sorted(LINHAS_AGENTE))

p = repo()
gravar_destinos(p, DEST_AGENTE)
c = ctx_grupos(p)
a1, p1 = igit.planejar(c, "ignorar")
exec_acoes.executar(a1, p)
a2, p2 = igit.planejar(ctx_grupos(p), "ignorar")
conferir("destinos: de novo nao ha acao nem pendencia de ignore",
         a2 == [] and not any(x["onde"] in (".gitignore", "destinos") for x in p2))

# troca de legado (maquina, nenhum) para destinos na resposta: as linhas que o kit escreveu saem, o docs/ do .gitignore tambem
p = repo()
escrever(p, ".git/info/exclude", "\n".join(escolha) + "\n")
escrever(p, ".gitignore", "docs/\nbackend/.env\n")
gravar_kit(p, "maquina", "nenhum")
a1, p1 = igit.planejar(ctx_grupos(p, destinos=DEST_AGENTE), "ignorar")
exec_acoes.executar(a1, p)
a2, p2 = igit.planejar(ctx_grupos(p, destinos=DEST_AGENTE), "ignorar")
conferir("legado -> destinos: o spec/ sai do exclude e o docs/ sai do .gitignore",
         sorted(sem_comentario(p, ".git/info/exclude")) == sorted(LINHAS_AGENTE)
         and [l for l in linhas(p, ".gitignore") if l] == ["backend/.env"])
conferir("legado -> destinos: a segunda rodada nao escreve nada", a2 == [])

# destinos -> destinos: as linhas do destino anterior que o novo nao tem saem do exclude
DEST_TUDO_MAQUINA = {"spec": "maquina", "planos": "maquina", "agente": "maquina", "instrucoes": "maquina"}
p = repo()
escrever(p, ".git/info/exclude", "\n".join(LINHAS_AGENTE + ["spec/", "docs/plans/"]) + "\n")
gravar_destinos(p, DEST_TUDO_MAQUINA)
a1, p1 = igit.planejar(ctx_grupos(p, destinos=DEST_AGENTE), "ignorar")
exec_acoes.executar(a1, p)
conferir("destinos -> destinos: as linhas que so o destino anterior tinha saem do exclude",
         sorted(sem_comentario(p, ".git/info/exclude")) == sorted(LINHAS_AGENTE))

# destinos -> legado (resposta maquina, spec): as linhas que so o destino escrevia saem; o legado manda docs/ ao .gitignore
p = repo()
escrever(p, ".git/info/exclude", "\n".join(LINHAS_AGENTE + ["spec/", "docs/plans/"]) + "\n")
gravar_destinos(p, DEST_TUDO_MAQUINA)
a1, p1 = igit.planejar(ctx_grupos(p, ignorar="maquina", versionar="spec"), "ignorar")
exec_acoes.executar(a1, p)
conferir("destinos -> legado: spec/ e docs/plans/ saem do exclude, e o docs/ entra no .gitignore",
         sorted(sem_comentario(p, ".git/info/exclude")) == sorted(LINHAS_AGENTE)
         and [l for l in linhas(p, ".gitignore") if l] == ["docs/"])

# caminho rastreado que passa a ficar fora: pendencia git rm --cached, e o exclude recebe a linha
p = repo()
escrever(p, "spec/a.md", "x\n")
g(p, "add", "-A")
g(p, "commit", "-qm", "base")
gravar_destinos(p, {"spec": "maquina", "planos": "maquina", "agente": "projeto", "instrucoes": "projeto"})
a1, p1 = igit.planejar(ctx_grupos(p), "ignorar")
exec_acoes.executar(a1, p)
_, p2 = igit.planejar(ctx_grupos(p), "ignorar")
conferir("destinos: rastreado que fica fora vira pendencia git rm --cached -r spec/",
         any(x["onde"] == "spec/" and "git rm --cached -r spec/" in x["texto"] for x in p2))
conferir("destinos: o spec/ entra no info/exclude", "spec/" in sem_comentario(p, ".git/info/exclude"))

# combinacao recusada pelo destinos.py: nenhuma acao, a pendencia diz o motivo
p = repo()
gravar_destinos(p, {"spec": "maquina", "planos": "projeto", "agente": "projeto", "instrucoes": "projeto"})
a, pp = igit.planejar(ctx_grupos(p), "ignorar")
conferir("destinos recusado: nenhuma acao e pendencia com o motivo",
         a == [] and not os.path.exists(os.path.join(p, ".gitignore"))
         and any(x["onde"] == "destinos" and "não existe" in x["texto"] for x in pp))

# sem git e fora da raiz
p = repo(init=False)
for etapa, categoria in (("ignorar", "git"), ("trava", "trava")):
    a, pp = igit.planejar(ctx(p, ignorar="time", trava=True, git=None), etapa)
    conferir(f"sem git: {etapa} so pendencia", a == [] and len(pp) == 1 and pp[0]["categoria"] == categoria)
p = repo()
sub = os.path.join(p, "sub")
os.makedirs(sub)
for etapa, categoria in (("ignorar", "git"), ("trava", "trava")):
    a, pp = igit.planejar(ctx(sub, ignorar="time", trava=True, git=p), etapa)
    conferir(f"fora da raiz: {etapa} so pendencia", a == [] and len(pp) == 1 and pp[0]["categoria"] == categoria)
conferir("fora da raiz: nada escrito", not os.path.exists(os.path.join(sub, ".gitignore")))

# A instalação terminada (spec/produto.md): o que foi escolhido para o git e ainda não está nele pede um
# comando só, e o comando colado num terminal passa pelas travas do kit.
ANTIGO = 'git add .gitignore && git commit -m "chore: ignora material de IA"'


def novo(alvos):
    """O comando de guardar sem nada separado no índice: o curto, que cabe na tela."""
    return 'git add %s && git commit -m "chore: ambiente de IA"' % alvos


def terminado(escolha, produto=True, inicio=True):
    """Um projeto com o material do kit escrito, a escolha no kit.json e as travas de commit ligadas."""
    p = repo()
    for rel in ("app.py", "spec/convencoes.md", "docs/LEIA.md", "CLAUDE.md", ".claude/settings.json",
                ".claude/settings.local.json", ".claude/hooks/safety-net.log"):
        escrever(p, rel, "x\n")
    if produto:
        escrever(p, "spec/produto.md", "# Produto\n")
    escrever(p, "spec/_fontes/kit.json", json.dumps({"git": escolha}))
    for nome in ("pre-commit", "commit-msg", "spec-acompanha"):
        escrever(p, HP + "/" + nome, open(os.path.join(AQUI, "pecas", "hooks", nome), encoding="utf-8").read())
        os.chmod(os.path.join(p, HP, nome), 0o755)
    g(p, "config", "core.hooksPath", HP)
    g(p, "add", "app.py")
    if inicio:
        g(p, "commit", "-qm", "chore: inicio")
    return p


def commits(p, **kw):
    """Os comandos de git que a etapa pede, depois de escrever o que ela escreve."""
    pendentes = rodar(p, "ignorar", **kw)[3]
    return [x.get("comando") or x["texto"].split("`")[1] for x in pendentes if "git commit" in x["texto"]]


def colar(p, comando):
    r = subprocess.run(["sh", "-c", comando], cwd=p, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout + r.stderr)
    return r.returncode == 0, g(p, "ls-files").splitlines()


RECOMENDADO = {"ignorar": "maquina", "versionar": "spec"}
p = terminado(RECOMENDADO, produto=False)
conferir("guardar: antes de a instalação terminar, só o .gitignore, como sempre",
         commits(p, **RECOMENDADO) == [ANTIGO])
escrever(p, "spec/produto.md", "# Produto\n")
pedidos = commits(p, **RECOMENDADO)
conferir("guardar: terminada, um comando só leva o .gitignore e a spec/",
         pedidos == [novo(".gitignore spec")])
ok, no_git = colar(p, pedidos[0])
conferir("guardar: o comando passa pelas travas, e a spec/ entra no git sem o resto",
         ok and "spec/produto.md" in no_git and ".gitignore" in no_git
         and not any(n.startswith((".claude", "CLAUDE", "docs/")) for n in no_git))
escrever(p, "spec/convencoes.md", "mudou\n")
escrever(p, "spec/nova.md", "nova\n")
conferir("guardar: a spec/ já versionada não ganha passo por arquivo novo nem modificado",
         commits(p, **RECOMENDADO) == [])

p = terminado(RECOMENDADO)
escrever(p, ".gitignore", "docs/\n")
g(p, "add", ".gitignore")
g(p, "commit", "-qm", "chore: ignore")
pedidos = commits(p, **RECOMENDADO)
conferir("guardar: com o .gitignore já no git, o comando leva só a spec/", pedidos == [novo("spec")])
ok, no_git = colar(p, pedidos[0])
conferir("guardar: e passa", ok and "spec/produto.md" in no_git and commits(p, **RECOMENDADO) == [])

JUNTO = {"destinos": dict(exec_acoes.D.ATALHOS["junto"]),
         **{k: v for k, v in exec_acoes.git_dos_destinos(exec_acoes.D.ATALHOS["junto"]).items() if k != "_somar"},
         **exec_acoes.git_dos_destinos(exec_acoes.D.ATALHOS["junto"])["_somar"]}
p = terminado(JUNTO)
escrever(p, "spec/pasta d'agua  dois/.DS_Store", "x\n")
escrever(p, "spec/pasta d'agua  dois/nota.md", "x\n")
pedidos = commits(p, destinos=JUNTO["destinos"])
conferir("guardar: todo grupo que vai com o projeto entra no comando",
         len(pedidos) == 1 and pedidos[0].startswith("git add spec .claude CLAUDE.md ")
         and pedidos[0].endswith(' && git commit -m "chore: ambiente de IA"'))
ok, no_git = colar(p, pedidos[0])
conferir("guardar: nome com espaço e aspas não quebra o comando, e o que é desta máquina fica fora",
         ok and "spec/pasta d'agua  dois/nota.md" in no_git and ".claude/settings.json" in no_git
         and "CLAUDE.md" in no_git
         and not any(n.endswith(("settings.local.json", "safety-net.log", ".DS_Store")) for n in no_git))

SO_SPEC = dict(exec_acoes.D.ATALHOS["spec"])
p = terminado({"destinos": SO_SPEC, **exec_acoes.git_dos_destinos(SO_SPEC)["_somar"],
               "fora": exec_acoes.git_dos_destinos(SO_SPEC)["fora"]})
pedidos = commits(p, destinos=SO_SPEC)
conferir("guardar: a spec junto e o resto na máquina pede só a spec/", pedidos == [novo("spec")])
ok, no_git = colar(p, pedidos[0])
conferir("guardar: e passa, sem o resto", ok and "spec/produto.md" in no_git and "CLAUDE.md" not in no_git)

NA_MAQUINA = dict(exec_acoes.D.ATALHOS["maquina"])
p = terminado({"destinos": NA_MAQUINA})
conferir("guardar: tudo só nesta máquina não pede nada", commits(p, destinos=NA_MAQUINA) == [])

p = terminado({"ignorar": "maquina", "versionar": "docs"})
conferir("guardar: versionar docs pede o .gitignore só quando ele muda, e a docs/",
         commits(p, ignorar="maquina", versionar="docs") == [novo("docs")])


def no_commit(p):
    return set(g(p, "show", "--name-only", "--format=", "HEAD").splitlines())


def no_indice(p):
    return set(g(p, "diff", "--cached", "--name-only").splitlines())


MODOS = (("recomendado", RECOMENDADO, RECOMENDADO), ("junto", JUNTO, {"destinos": JUNTO["destinos"]}))

# o que a pessoa já tinha no índice fica lá, e fora do commit
for modo, escolha, kw, produto in [m + (True,) for m in MODOS] + [MODOS[0] + (False,)]:
    p = terminado(escolha, produto=produto)
    escrever(p, "meio-pronto.py", "x\n")
    g(p, "add", "meio-pronto.py")
    ok, _ = colar(p, commits(p, **kw)[0])
    conferir(f"guardar ({modo}, terminada={produto}): o arquivo em stage continua em stage e fora do commit",
             ok and "meio-pronto.py" not in no_commit(p) and no_indice(p) == {"meio-pronto.py"})

# o arquivo intocável, o backup e o repositório embutido ficam fora, pelo padrão e não pelo nome
SEGREDOS = ("spec/.env", "spec/x.log", "spec/kit.bak", "spec/nota~", "spec/a b/.env.local")
DO_CLAUDE = (".claude/.env", ".claude/x.log")
DEPOIS = ("spec/sub/outro.log", "spec/sub/outro.bak", "spec/sub/.env")  # nascem entre a tela e o colar


def embutido(p, rel):
    d = os.path.join(p, rel)
    os.makedirs(d)
    g(d, "init", "-q")
    escrever(d, "a.txt", "x\n")
    g(d, "add", "a.txt")
    g(d, "commit", "-qm", "chore: a")


def barrado(nome):
    base = os.path.basename(nome)
    return (nome.endswith((".log", ".bak", "~", "settings.local.json")) or base.startswith(".env")
            or base in ("tarefa", "rep"))


for modo, escolha, kw in MODOS:
    p = terminado(escolha)
    for rel in SEGREDOS + DO_CLAUDE:
        escrever(p, rel, "x\n")
    escrever(p, "spec/pasta d'agua  dois/nota.md", "x\n")
    embutido(p, ".claude/worktrees/tarefa")
    embutido(p, "spec/pasta d'agua  dois/rep")
    pedidos = commits(p, **kw)
    for rel in DEPOIS:
        escrever(p, rel, "x\n")
    ok, no_git = colar(p, pedidos[0])
    conferir(f"guardar ({modo}): segredo, log, backup e repositório embutido ficam fora, e o resto entra",
             ok and not [n for n in no_git if barrado(n)] and "spec/pasta d'agua  dois/nota.md" in no_git
             and "spec/convencoes.md" in no_git and (".claude/settings.json" in no_git) == (modo == "junto"))
    conferir(f"guardar ({modo}): o padrão sai uma vez, sem o nome de cada arquivo",
             pedidos[0].count(":(exclude,glob)**/*.log") == 1 and "x.log" not in pedidos[0])
    conferir(f"guardar ({modo}): e a rodada seguinte não pede mais nada", commits(p, **kw) == [])

# tirando o que fica fora, nada sobra
p = repo()
for rel in ("spec/produto.md", "spec/.env", "spec/x.log", "spec/y.bak"):
    escrever(p, rel, "x\n")
escrever(p, ".git/info/exclude", "spec/produto.md\n")
conferir("guardar: tirando o que fica fora, nada sobra, e só o .gitignore é pedido", commits(p, **RECOMENDADO) == [ANTIGO])

# o commit que falhou deixa tudo no índice: quem decide é o HEAD
for quando, com_commit in (("com commit", True), ("sem commit nenhum", False)):
    for modo, escolha, kw in MODOS:
        p = terminado(escolha, inicio=com_commit)
        escrever(p, "spec/x.log", "x\n")
        primeiro = commits(p, **kw)[0]
        sem_nome = dict(os.environ, GIT_AUTHOR_NAME="", GIT_COMMITTER_NAME="")
        falhou = subprocess.run(["sh", "-c", primeiro], cwd=p, capture_output=True, env=sem_nome).returncode != 0
        segundo = commits(p, **kw)  # agora há o que separar no índice, e o commit repete os caminhos
        conferir(f"guardar ({modo}, {quando}): o commit que falhou deixa o passo na rodada seguinte",
                 falhou and "spec/produto.md" in no_indice(p) and len(segundo) == 1 and " -- " in segundo[0]
                 and segundo[0].split(" -- ")[0] == primeiro.split(" -- ")[0])
        ok, no_git = colar(p, segundo[0])
        conferir(f"guardar ({modo}, {quando}): e o comando da rodada seguinte passa",
                 ok and "spec/produto.md" in no_git and "spec/x.log" not in no_git and commits(p, **kw) == [])

# a regra que o projeto somou ao deny dele vale junto com a do kit
p = terminado(RECOMENDADO)
escrever(p, ".claude/settings.json", json.dumps({"permissions": {"deny": ["Read(**/*.pfx)", "Read(~/x)"]}}))
escrever(p, "spec/cert.pfx", "x\n")
ok, no_git = colar(p, commits(p, **RECOMENDADO)[0])
conferir("guardar: a regra do deny do projeto também vale", ok and "spec/cert.pfx" not in no_git
         and "spec/produto.md" in no_git)

print()
print(f"{len(falhas)} falha(s)" if falhas else "tudo ok")
sys.exit(1 if falhas else 0)
