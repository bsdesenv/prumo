#!/usr/bin/env python3
"""Harness do manutencao/ligar-no-kit.py: roda o script numa raiz temporária e confere o que monta.

Confere: nenhum <MODELO_ sobra nos agentes; todo comando de hook aponta para um arquivo de pecas/;
a segunda rodada não muda nada; o --conferir sai com 0; nada é escrito fora do .claude/ da raiz dada;
o --conferir reprova sem a tabela de preço (pecas/claude/precos.json, que é do dono e fica fora do git);
o permissions do settings local ganha as quatro regras de agente sem apagar o resto, e um permissions de tipo
errado fica intacto, com aviso, e o --conferir acusa difere.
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

os.unlink(_tabela.name)
os.unlink(_gitconfig.name)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print(f"ligar-no-kit: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
