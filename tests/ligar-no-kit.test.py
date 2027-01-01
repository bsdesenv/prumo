#!/usr/bin/env python3
"""Harness do manutencao/ligar-no-kit.py: roda o script numa raiz temporária e confere o que monta.

Confere: nenhum <MODELO_ sobra nos agentes; todo comando de hook aponta para um arquivo de pecas/;
a segunda rodada não muda nada; o --conferir sai com 0; nada é escrito fora do .claude/ da raiz dada;
o --conferir reprova sem a tabela de preço (pecas/claude/precos.json, que é do dono e fica fora do git);
o permissions do settings local ganha as quatro regras de agente sem apagar o resto, e um permissions de tipo
errado fica intacto, com aviso, e o --conferir acusa difere;
o refspec da main entra no origin uma vez só, o git fetch avança a main local, e sem origin o ligar pula;
o env do settings local ganha as três chaves da espera sem trocar o valor que a pessoa já pôs, e um env de tipo errado fica intacto.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(KIT, "manutencao", "ligar-no-kit.py")
casos = []

# O ambiente: o CI não tem o precos.json (fora do git), então os casos de --conferir leem uma tabela de
# teste pela PRUMO_PRECOS, a mesma variável que o medidor e os hooks respeitam.
_tabela = tempfile.NamedTemporaryFile("w", suffix="-precos.json", delete=False, encoding="utf-8")
json.dump({"conferido_em": dt.date.today().isoformat(), "gravacao": {"5m": 1.25, "1h": 2.0},
           "modelos": {"claude-teste": {"entrada": 1, "saida": 5, "leitura": 0.1}}}, _tabela)
_tabela.close()
os.environ["PRUMO_PRECOS"] = _tabela.name
# O git dos testes lê e grava a config global só num arquivo temporário: nunca a do dono.
_gitconfig = tempfile.NamedTemporaryFile("w", suffix="-gitconfig", delete=False, encoding="utf-8")
_gitconfig.close()
os.environ["GIT_CONFIG_GLOBAL"] = _gitconfig.name
# O HOME também é temporário: nenhum caso lê nem grava o ~ de quem roda.
_home = tempfile.mkdtemp(prefix="ligar-home-")
os.environ["HOME"] = _home


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def rodar(*args, env=None):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def git_init(pasta):
    """Repositório próprio da pasta de teste: o ligar-no-kit só grava core.hooksPath num topo de repositório."""
    subprocess.run(["git", "init", "-q", pasta], check=True)


def hooks_path(pasta):
    p = subprocess.run(["git", "-C", pasta, "config", "--local", "--get", "core.hooksPath"],
                       capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def listar(raiz):
    """Os arquivos da raiz, sem o .git: o do git init é do teste. O que o script grava no git é conferido à parte."""
    saida = []
    for d, ds, fs in os.walk(raiz):
        ds[:] = [x for x in ds if x != ".git"]
        saida += [os.path.relpath(os.path.join(d, f), raiz) for f in fs]
    return sorted(saida)


def conteudo(raiz):
    saida = {}
    for rel in listar(raiz):
        with open(os.path.join(raiz, rel), encoding="utf-8") as f:
            saida[rel] = f.read()
    return saida


with tempfile.TemporaryDirectory() as tmp:
    raiz = os.path.join(tmp, "kit")
    os.makedirs(raiz)
    git_init(raiz)
    p1 = rodar("--raiz", raiz)
    feito = conteudo(raiz)
    conferir("a primeira rodada sai com 0", p1.returncode == 0)
    conferir("o ligar grava core.hooksPath=.githooks quando a chave estava vazia", hooks_path(raiz) == ".githooks")
    conferir("só escreve dentro de .claude/", feito and all(r.startswith(".claude" + os.sep) for r in feito))
    conferir("monta os sete agentes e o settings",
             sorted(feito) == sorted([".claude/agents/mecanico.md", ".claude/agents/levantamento.md",
                                      ".claude/agents/pleno.md", ".claude/agents/etapa.md",
                                      ".claude/agents/condutor.md", ".claude/agents/juiz-forte.md",
                                      ".claude/agents/juiz-medio.md", ".claude/settings.json"]))
    conferir("monta os juízes",
             "model: opus" in feito[".claude/agents/juiz-forte.md"]
             and "model: sonnet" in feito[".claude/agents/juiz-medio.md"])
    conferir("nenhum <MODELO_ sobra", all("<MODELO_" not in t for t in feito.values()))
    conferir("o pleno no sonnet, o leve no haiku e a etapa no modelo principal do recomendado",
             "model: sonnet" in feito[".claude/agents/pleno.md"]
             and "model: haiku" in feito[".claude/agents/mecanico.md"]
             and "model: opus" in feito[".claude/agents/etapa.md"])
    conferir("o condutor no sonnet, o degrau pleno do recomendado",
             "model: sonnet" in feito[".claude/agents/condutor.md"])
    cfg = json.loads(feito[".claude/settings.json"])
    comandos = [cfg["statusLine"]["command"]] + [h["command"] for gs in cfg["hooks"].values()
                                                for g in gs for h in g["hooks"]]
    caminhos = [re.findall(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"', c) for c in comandos]
    conferir("todo comando aponta para um arquivo de pecas/, na conferência e na execução",
             all(len(cs) == 2 and cs[0] == cs[1] and cs[0].startswith("pecas/")
                 and os.path.isfile(os.path.join(KIT, cs[0])) for cs in caminhos))
    conferir("os hooks de projeto ficam fora",
             not any(x in c for c in comandos for x in ("aviso-kit", "aviso-travas", "aviso-plano", "aviso-delegacao")))
    conferir("as travas entram", all(any(t in c for c in comandos)
                                     for t in ("safety-net", "trava-escrita", "trava-pleno", "trava-aprovacao")))
    p2 = rodar("--raiz", raiz)
    conferir("a segunda rodada não muda nada", p2.returncode == 0 and "0 arquivo(s)" in p2.stdout
             and conteudo(raiz) == feito)
    p3 = rodar("--raiz", raiz, "--conferir")
    conferir("o --conferir sai com 0: " + p3.stdout[-200:], p3.returncode == 0)
    sem = rodar("--raiz", raiz, "--conferir", env={"PRUMO_PRECOS": os.path.join(tmp, "nao-existe.json")})
    conferir("o --conferir sai com 1 sem a tabela de preço, e diz qual: " + sem.stdout[-200:],
             sem.returncode == 1 and "FALHA  tabela de preço ausente" in sem.stdout and "nao-existe.json" in sem.stdout)
    vazia = os.path.join(tmp, "vazia.json")
    with open(vazia, "w", encoding="utf-8") as f:
        json.dump({"gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {}}, f)
    conferir("o --conferir sai com 1 com a tabela sem modelo",
             rodar("--raiz", raiz, "--conferir", env={"PRUMO_PRECOS": vazia}).returncode == 1)
    velha = os.path.join(tmp, "velha.json")
    with open(velha, "w", encoding="utf-8") as f:
        json.dump({"conferido_em": "2020-01-01", "gravacao": {"5m": 1.25, "1h": 2.0},
                   "modelos": {"claude-teste": {"entrada": 1, "saida": 5, "leitura": 0.1}}}, f)
    conferir("a tabela vencida não reprova: quem a renova é o aviso-consumo",
             rodar("--raiz", raiz, "--conferir", env={"PRUMO_PRECOS": velha}).returncode == 0)
    with open(os.path.join(raiz, ".claude", "agents", "pleno.md"), "a", encoding="utf-8") as f:
        f.write("sobra\n")
    conferir("o --conferir sai com 1 se o .claude/ difere", rodar("--raiz", raiz, "--conferir").returncode == 1)
    ja = os.path.join(raiz, ".claude", "outro.txt")
    with open(ja, "w", encoding="utf-8") as f:
        f.write("meu")
    rodar("--raiz", raiz)
    conferir("não apaga o que já existe", os.path.isfile(ja))
    subprocess.run(["git", "-C", raiz, "config", "--local", "core.hooksPath", "outra-pasta"], check=True)
    troca = rodar("--raiz", raiz)
    conferir("com outro valor já gravado, o ligar não o troca",
             troca.returncode == 0 and hooks_path(raiz) == "outra-pasta")
    diferente = rodar("--raiz", raiz, "--conferir")
    conferir("com outro valor, o --conferir sai 1 dizendo que a trava de genérico e o rodapé não rodam: "
             + diferente.stdout[-200:],
             diferente.returncode == 1 and "a trava de genérico e o rodapé não rodam" in diferente.stdout)

# O --help e o argumento desconhecido não gravam. A prova é por subprocesso numa cópia do kit com o .claude/
# desatualizado: se o script gravasse, a cópia mudaria. Antes de tudo, o controle: sem argumento ele grava.
def copia_do_kit(destino):
    """A cópia mínima para o script rodar: ele mesmo, o instalador e as peças (a raiz é a pasta acima dele)."""
    os.makedirs(os.path.join(destino, "manutencao"))
    shutil.copy(SCRIPT, os.path.join(destino, "manutencao"))
    ignora = shutil.ignore_patterns("__pycache__")
    for pasta in ("instalador", "pecas"):
        shutil.copytree(os.path.join(KIT, pasta), os.path.join(destino, pasta), ignore=ignora)


def foto(pasta):
    """{caminho relativo: bytes} de tudo na pasta, para provar que nada mudou."""
    saida = {}
    for rel in listar(pasta):
        with open(os.path.join(pasta, rel), "rb") as f:
            saida[rel] = f.read()
    return saida


def desatualizar(kit):
    with open(os.path.join(kit, ".claude", "agents", "pleno.md"), "a", encoding="utf-8") as f:
        f.write("desatualizado\n")


with tempfile.TemporaryDirectory() as tmp:
    kit = os.path.join(tmp, "kit")
    copia_do_kit(kit)
    copia = os.path.join(kit, "manutencao", "ligar-no-kit.py")
    subprocess.run([sys.executable, copia], capture_output=True, text=True, check=True)
    desatualizar(kit)
    pasta_vazia = os.path.join(tmp, "pasta-vazia")
    os.makedirs(pasta_vazia)
    antes = foto(kit)

    def na_copia(*args):
        return subprocess.run([sys.executable, copia, *args], capture_output=True, text=True,
                              cwd=tmp, env={**os.environ})

    def intacto():
        return foto(kit) == antes and os.listdir(pasta_vazia) == []

    controle = na_copia()
    conferir("controle: sem argumento o script grava na cópia desatualizada",
             controle.returncode == 0 and foto(kit) != antes)
    desatualizar(kit)
    antes = foto(kit)

    ajuda = [na_copia(*a) for a in (("--help",), ("-h",), ("--raiz", pasta_vazia, "--help"), ("--help", "--zzz"))]
    conferir("help-nao-grava: --help e -h saem 0, imprimem o uso e não gravam nada",
             all(p.returncode == 0 and "Uso, da raiz do kit:" in p.stdout and "--conferir" in p.stdout
                 and "--raiz <pasta>" in p.stdout and p.stderr == "" for p in ajuda) and intacto())

    invalidos = (("--zzz",), ("zzz",), ("--conferir", "--zzz"), ("--raiz", pasta_vazia, "--zzz"), ("--verificar",))
    recusas = [na_copia(*a) for a in invalidos]
    conferir("argumento-desconhecido-sai-2: sai 2, diz o argumento e o uso, sem traceback e sem gravar",
             all(p.returncode == 2 and "argumento desconhecido" in p.stderr and "Uso, da raiz do kit:" in p.stderr
                 and "Traceback" not in p.stderr and p.stdout == "" for p in recusas) and intacto())

    sem_valor = [na_copia(*a) for a in (("--raiz",), ("--raiz", "--conferir"), ("--conferir", "--raiz"))]
    conferir("opcao-sem-valor-sai-2: o --raiz sem a pasta sai 2, sem IndexError e sem gravar",
             all(p.returncode == 2 and "--raiz pede uma pasta" in p.stderr and "Traceback" not in p.stderr
                 and "IndexError" not in p.stderr for p in sem_valor) and intacto())

    git_init(pasta_vazia)
    conferir("as opções de hoje seguem: --raiz grava na pasta dada e --conferir confere",
             na_copia("--raiz", pasta_vazia).returncode == 0
             and os.path.isfile(os.path.join(pasta_vazia, ".claude", "settings.json"))
             and na_copia("--raiz", pasta_vazia, "--conferir").returncode == 0)

# O permissions do settings local (US-2001, AC-1922): as quatro regras de agente entram no deny sem apagar o resto.
REGRAS_AGENTE = ["Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)", "Agent(claude)"]


def raiz_com_local(pasta, nome, texto):
    """Uma raiz de teste, com git, e um .claude/settings.json local com o texto dado e nada mais."""
    raiz_teste = os.path.join(pasta, nome)
    os.makedirs(os.path.join(raiz_teste, ".claude"))
    git_init(raiz_teste)
    with open(os.path.join(raiz_teste, ".claude", "settings.json"), "w", encoding="utf-8") as f:
        f.write(texto)
    return raiz_teste


def lido(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


with tempfile.TemporaryDirectory() as tmp:
    # (a) fusão com permissions preexistente: as quatro sem repetir, o allow, o ask e a regra antiga do deny ficam
    local = {"permissions": {"allow": ["Bash(ls:*)"], "ask": ["Bash(rm:*)"], "deny": ["Bash(sudo:*)", "Agent(Plan)"]}}
    rz = raiz_com_local(tmp, "fusao", json.dumps(local, indent=2) + "\n")
    p = rodar("--raiz", rz)
    perm = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["permissions"]
    conferir("fusão: o deny traz as quatro sem repetir, a regra antiga na frente, e o allow e o ask ficam",
             p.returncode == 0 and perm["deny"] == ["Bash(sudo:*)", "Agent(Plan)", "Agent(Explore)",
                                                    "Agent(general-purpose)", "Agent(claude)"]
             and perm["allow"] == ["Bash(ls:*)"] and perm["ask"] == ["Bash(rm:*)"])
    depois = conteudo(rz)
    rodar("--raiz", rz)
    conferir("fusão: rodar de novo não repete as regras nem muda nenhum arquivo", conteudo(rz) == depois)

    # (b) --conferir com o local sem uma das quatro regras acusa difere
    rz = raiz_com_local(tmp, "sem-uma", "{}\n")
    rodar("--raiz", rz)
    limpo = rodar("--raiz", rz, "--conferir")
    conferir("--conferir: logo após montar, sai 0: " + limpo.stdout[-200:], limpo.returncode == 0)
    caminho = os.path.join(rz, ".claude", "settings.json")
    cfg = json.loads(lido(caminho))
    cfg.setdefault("permissions", {})["deny"] = REGRAS_AGENTE[:3]
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    falta = rodar("--raiz", rz, "--conferir")
    conferir("--conferir: sem Agent(claude) no deny, acusa difere: " + falta.stdout[-200:],
             falta.returncode == 1 and "difere do que o script escreve: .claude/settings.json" in falta.stdout)

    # (c) defaultMode, additionalDirectories e outras chaves de permissions preexistentes ficam como estavam
    local = {"permissions": {"defaultMode": "acceptEdits", "additionalDirectories": ["../outro"],
                             "outraChave": 1, "allow": ["Bash(ls:*)"]}}
    rz = raiz_com_local(tmp, "outras", json.dumps(local, indent=2) + "\n")
    rodar("--raiz", rz)
    perm = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["permissions"]
    conferir("defaultMode, additionalDirectories e outraChave ficam como estavam",
             perm.get("defaultMode") == "acceptEdits" and perm.get("additionalDirectories") == ["../outro"]
             and perm.get("outraChave") == 1)

    # (d) permissions não-dict ou deny não-lista: o local fica intacto byte a byte, avisa, e o --conferir acusa difere
    for nome, texto in (("perm-nao-dict", '{"permissions": ["x"]}'),
                        ("deny-nao-lista", '{"permissions": {"deny": "Agent(Plan)"}}')):
        rz = raiz_com_local(tmp, nome, texto)
        caminho = os.path.join(rz, ".claude", "settings.json")
        p = rodar("--raiz", rz)
        conferir(nome + ": o settings local fica intacto, byte a byte", lido(caminho) == texto)
        conferir(nome + ": a montagem avisa na saída",
                 p.returncode == 0 and "AVISO" in p.stdout and ".claude/settings.json" in p.stdout)
        c = rodar("--raiz", rz, "--conferir")
        conferir(nome + ": o --conferir acusa difere: " + c.stdout[-200:],
                 c.returncode == 1 and "difere do que o script escreve: .claude/settings.json" in c.stdout)

# O env do settings local (a espera do retry, CLAUDE_CODE_RETRY_WATCHDOG*, da fonte): as três chaves entram, o que a
# pessoa já pôs fica, e as outras do env da fonte não entram. Um env que não é objeto fica intacto, com aviso.
ESPERA = {k: v for k, v in json.loads(lido(os.path.join(KIT, "pecas", "claude", "settings.json")))["env"].items()
          if k.startswith("CLAUDE_CODE_RETRY_WATCHDOG")}

with tempfile.TemporaryDirectory() as tmp:
    # (a) env próprio: sai com o dele mais as três da espera
    rz = raiz_com_local(tmp, "env-proprio", json.dumps({"env": {"MEU": "1"}}, indent=2) + "\n")
    p = rodar("--raiz", rz)
    env = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["env"]
    conferir("env: as três chaves da espera entram",
             p.returncode == 0 and len(ESPERA) == 3 and env == {"MEU": "1", **ESPERA}
             and rodar("--raiz", rz, "--conferir").returncode == 0)

    # (b) valor que a pessoa já pôs (o "0" da espera) fica e não é acusado; só as da espera que faltam entram
    rz = raiz_com_local(tmp, "env-da-pessoa", json.dumps({"env": {"CLAUDE_CODE_RETRY_WATCHDOG": "0", "MEU": "x"}},
                                                         indent=2) + "\n")
    rodar("--raiz", rz)
    env = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["env"]
    outras = {k: v for k, v in ESPERA.items() if k != "CLAUDE_CODE_RETRY_WATCHDOG"}
    conferir("env: só as da espera, e o que já estava fica",
             env == {"CLAUDE_CODE_RETRY_WATCHDOG": "0", "MEU": "x", **outras}
             and rodar("--raiz", rz, "--conferir").returncode == 0)

    # (a2) settings local sem env nenhum: sai só a espera, as três
    rz = raiz_com_local(tmp, "sem-env", json.dumps({"outraChave": 1}, indent=2) + "\n")
    p = rodar("--raiz", rz)
    env = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["env"]
    conferir("sem env: as três chaves da espera entram, e nada mais",
             p.returncode == 0 and env == ESPERA and rodar("--raiz", rz, "--conferir").returncode == 0)

    # (b2) as três já presentes com valor da pessoa ficam como estão, e não são acusadas
    tres = {"CLAUDE_CODE_RETRY_WATCHDOG": "0", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "1",
            "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "2"}
    rz = raiz_com_local(tmp, "tres-da-pessoa", json.dumps({"env": tres}, indent=2) + "\n")
    rodar("--raiz", rz)
    env = json.loads(lido(os.path.join(rz, ".claude", "settings.json")))["env"]
    conferir("env: as três já presentes com valor da pessoa ficam",
             env == tres and rodar("--raiz", rz, "--conferir").returncode == 0)

    # (c) env que não é objeto: o settings local fica intacto byte a byte, avisa, e o --conferir acusa difere
    texto = '{"env": ["x"]}\n'
    rz = raiz_com_local(tmp, "env-nao-objeto", texto)
    caminho = os.path.join(rz, ".claude", "settings.json")
    p = rodar("--raiz", rz)
    conferir("env não-objeto: o settings local fica intacto, byte a byte", lido(caminho) == texto)
    conferir("env não-objeto: a montagem avisa na saída",
             p.returncode == 0 and "AVISO" in p.stdout and ".claude/settings.json" in p.stdout)
    c = rodar("--raiz", rz, "--conferir")
    conferir("env não-objeto: o --conferir acusa difere: " + c.stdout[-200:],
             c.returncode == 1 and "difere do que o script escreve: .claude/settings.json" in c.stdout)

# O refspec da main no origin (remote.origin.fetch): a main local acompanha o fetch, só por avanço rápido. O remoto é um
# bare da pasta temporária, sem rede, e o clone fica num branch próprio: ninguém faz checkout da main no processo.
def git_em(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True, check=True).stdout.strip()


def commit(pasta, texto):
    with open(os.path.join(pasta, "arq.txt"), "a", encoding="utf-8") as f:
        f.write(texto + "\n")
    git_em(pasta, "add", "arq.txt")
    git_em(pasta, "-c", "user.name=teste", "-c", "user.email=teste@exemplo.invalid", "commit", "-q", "-m", texto)


def remoto_de_prova(tmp):
    """Um remoto bare com um commit na main, e um clone dele com a main no mesmo commit e outro branch checado.
    Devolve (o autor, que empurra commits para o remoto, e o clone)."""
    subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", "--bare", os.path.join(tmp, "remoto.git")],
                   check=True)
    autor = os.path.join(tmp, "autor")
    subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", autor], check=True)
    commit(autor, "um")
    git_em(autor, "push", "-q", os.path.join(tmp, "remoto.git"), "main")
    clone = os.path.join(tmp, "clone")
    subprocess.run(["git", "clone", "-q", os.path.join(tmp, "remoto.git"), clone], check=True)
    git_em(clone, "checkout", "-q", "-b", "trabalho")
    return autor, clone


REFSPEC = "refs/heads/main:refs/heads/main"

with tempfile.TemporaryDirectory() as tmp:
    autor, clone = remoto_de_prova(tmp)
    p1 = rodar("--raiz", clone)
    depois_um = git_em(clone, "config", "--get-all", "remote.origin.fetch").splitlines()
    conferir("origin: o ligar põe o refspec da main uma vez só",
             p1.returncode == 0 and depois_um.count(REFSPEC) == 1)
    p2 = rodar("--raiz", clone)
    depois_dois = git_em(clone, "config", "--get-all", "remote.origin.fetch").splitlines()
    conferir("origin: a segunda rodada não soma o refspec de novo",
             p2.returncode == 0 and depois_dois.count(REFSPEC) == 1)
    certo = rodar("--raiz", clone, "--conferir")
    conferir("origin: com o refspec, o --conferir sai 0: " + certo.stdout[-200:], certo.returncode == 0)
    git_em(clone, "config", "--unset-all", "remote.origin.fetch", REFSPEC)
    sem = rodar("--raiz", clone, "--conferir")
    conferir("origin: sem o refspec, o --conferir sai 1 e manda rodar o ligar: " + sem.stdout[-200:],
             sem.returncode == 1 and "FALHA  remote.origin.fetch sem refs/heads/main" in sem.stdout
             and "python3 manutencao/ligar-no-kit.py" in sem.stdout)
    rodar("--raiz", clone)
    antes = git_em(clone, "rev-parse", "refs/heads/main")
    commit(autor, "dois")
    git_em(autor, "push", "-q", os.path.join(tmp, "remoto.git"), "main")
    novo = git_em(autor, "rev-parse", "HEAD")
    f = subprocess.run(["git", "-C", clone, "fetch", "-q", "origin"], capture_output=True, text=True)
    depois = git_em(clone, "rev-parse", "refs/heads/main")
    conferir("fetch: o git fetch origin avança a main local por avanço rápido",
             f.returncode == 0 and antes != novo and depois == novo)

    sem_origin = os.path.join(tmp, "sem-origin")
    os.makedirs(sem_origin)
    git_init(sem_origin)
    pulou = rodar("--raiz", sem_origin)
    conferir("sem origin: o ligar não falha e diz que pulou o refspec: " + pulou.stdout[-200:],
             pulou.returncode == 0 and "sem origin: refspec da main pulado" in pulou.stdout)
    conf = rodar("--raiz", sem_origin, "--conferir")
    conferir("sem origin: o --conferir não reprova por causa do refspec: " + conf.stdout[-200:],
             conf.returncode == 0 and "refs/heads/main" not in conf.stdout)

shutil.rmtree(_home, ignore_errors=True)
os.unlink(_tabela.name)
os.unlink(_gitconfig.name)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print(f"ligar-no-kit: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
