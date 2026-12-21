"""Prova instalador/passos.py: a separação das pendências entre o que é do agente (contado) e o que é do dev.

Cobre cada passo, a ordem, a lista vazia, os runtimes, a pureza (sem disco e sem print) e o texto (frases
de até 25 palavras, termos internos só entre parênteses). Uma parte roda as pendências reais do git.py num
repositório de teste, para o texto delas não se afastar do que o passos.py reconhece. Sai 1 se algo falhou.
"""
import ast
import builtins
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import destinos as D  # noqa: E402
from instalador import git as G  # noqa: E402
from instalador import passos as P  # noqa: E402
from instalador import passos_ambiente as PA  # noqa: E402

falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


NPX = "npx @bsdesenv/prumo@9.9.9"
HOST = "servidor.exemplo"
SEM_APARTE = D.ATALHOS["junto"]
APARTE = D.ATALHOS["aparte"]

TERMOS_ARQ = os.path.join(ORIGEM, "tests", "instalar-auditoria", "termos.txt")
with open(TERMOS_ARQ, encoding="utf-8") as f:
    TERMOS = [linha.strip() for linha in f if linha.strip() and not linha.lstrip().startswith("#")]
REGEX_TERMOS = {t: re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", 0 if t.isupper() else re.IGNORECASE)
                for t in TERMOS}
CITA_PLANO = re.compile(r"\bplanos?\b|docs/plans|\bT-\d+|\bAC-\d+|\bD\d+\b|\bF\d\b|\b\d{6}-\d"
                        r"|\bfrente [AB]\b", re.IGNORECASE)


def sem_parenteses(texto):
    return re.sub(r"\([^()]*\)", "", texto)


def frases(texto):
    return [f.strip() for f in re.split(r"[.!?]+(?:\s+|$)|\n", texto) if f.strip()]


def pend(categoria, onde, texto):
    return {"categoria": categoria, "onde": onde, "texto": texto}


# As pendências, com o texto que o git.py, o pendencias.py e o instalar.py geram.
GIT_ADD = ('O .gitignore mudou e só vale para o time depois do commit: '
           '`git add .gitignore && git commit -m "chore: ignora material de IA"`.')
P_COMMIT = pend("git", ".gitignore", GIT_ADD)
P_RM = pend("git", "docs/", "docs/ está no ignore, mas o git ainda rastreia arquivos dele. "
            "`git rm --cached -r docs/` tira do índice, e o commit remove para todo mundo que atualizar.")
P_ECHO = pend("git", "docs/", "docs/ não está no .gitignore, e a cobertura de time dele não é escolha: "
              "`echo 'docs/' >> .gitignore` e commite.")
P_TIRAR = pend("git", "spec/", "spec/ está no ignore, e a escolha de versionar manda versionar. Tire a "
               "linha de .gitignore e de .git/info/exclude, e commite a mudança.")
P_VERSIONAR = pend("git", "versionar", "Sem resposta sobre versionar spec/ e docs/. Com `--versionar nenhum`, "
                   "`spec`, `docs` ou `ambos`, o instalar grava a escolha; sem ela, os dois ficam fora.")
P_VERSIONADO = pend("git", "versionar", "spec/ já tem arquivo versionado, e a escolha de versionar está sem "
                    "resposta: o instalar não põe no ignore nem tira do índice o que o time versiona.")
P_IGNORAR = pend("git", "ignorar", "Sem resposta sobre o ignore. Com `--ignorar maquina` o instalar "
                 "escreveria:\n  .git/info/exclude: .claude\nResponda com `--ignorar maquina`.")
P_DESTINOS = pend("git", "destinos", "destino inválido para o grupo spec")
P_TRAVA = pend("trava", "trava", "Sem resposta sobre a trava. Com `--trava sim` o instalar roda "
               "`git config core.hooksPath spec/_fontes/hooks` (só neste clone).")
P_TRAVA_OFF = pend("trava", "core.hooksPath", "A trava está ativa e a resposta foi nao: "
                   "`git config --unset core.hooksPath`.")
P_TRAVA_OUTRA = pend("trava", "core.hooksPath", "core.hooksPath já vale .husky: o instalar não troca. "
                     "Para usar a trava: `git config core.hooksPath spec/_fontes/hooks`.")
P_HOOKS = pend("trava", "hooks", "Já há hook em uso (pre-commit) e o core.hooksPath os desligaria. Mova-os "
               "para spec/_fontes/hooks/ e rode `git config core.hooksPath spec/_fontes/hooks`.")
P_SEM_GIT_G = pend("git", ".git", "O projeto não é a raiz de um repositório git: rode `git init` na raiz, "
                   "ou use --projeto com a raiz, e rode o instalar de novo.")
P_SEM_GIT_T = pend("trava", ".git", P_SEM_GIT_G["texto"])
P_MODELO_O = pend("modelo", "opencode.json:3", "modelo leve do opencode sem resposta: rode npx x instalar "
                  "--etapa modelos --modelo opencode:leve=ID")
P_MODELO_O2 = pend("modelo", "opencode.json:4", "modelo pleno do opencode sem resposta: rode npx x instalar")
P_MODELO_C = pend("modelo", ".claude/agents/pleno.md:2", "modelo pleno do claude sem resposta: rode npx x "
                  "instalar --etapa modelos --modelo claude:pleno=ID")
P_NPM = pend("opencode", ".opencode/node_modules", "rode npm install em .opencode (dependência do plugin "
             "do OpenCode)")
P_DOC = pend("agente", "spec/produto.md", "escreva spec/produto.md com o que é do projeto")
P_ARQ = pend("agente", "spec/estado.md:1", "preencha <PROJETO> com o que é do projeto")
P_MODULO = pend("módulo", None, "decida o opcional release (x): rode com --opcional release=sim ou release=nao")
P_MEMORIA = pend("memória", "mem/MEMORY.md", "escreva MEMORY.md na memória do projeto")
P_PRECOS = pend("agente", ".claude/precos.json", "ausente, com o custo ligado; escreva o preço de cada modelo")
P_QA = pend("agente", ".claude/skills/", "navegador ligado: escreva a skill de QA")
P_SOBRA = pend("sobra", "x", "x é do runtime opencode, fora de --runtimes: apague o arquivo")
P_KIT = pend("kit", "spec/_fontes/kit.json", "o projeto já tinha material de IA antes do kit")

DO_AGENTE = [P_DOC, P_ARQ, P_MODULO, P_MEMORIA, P_PRECOS, P_QA, P_SOBRA, P_KIT]
DO_DEV = [P_COMMIT, P_RM, P_ECHO, P_TIRAR, P_VERSIONAR, P_VERSIONADO, P_IGNORAR, P_DESTINOS, P_TRAVA, P_TRAVA_OFF,
          P_TRAVA_OUTRA, P_HOOKS, P_SEM_GIT_G, P_SEM_GIT_T, P_MODELO_O, P_MODELO_C, P_NPM]


def separar(pendencias, destinos=SEM_APARTE, runtimes=("claude", "opencode"), remoto=None):
    return P.separar(list(pendencias), destinos, list(runtimes), NPX, remoto)


def titulos(passos):
    return [p["titulo"] for p in passos]


def comandos(passos):
    return [p["comando"] for p in passos]


# --- a contagem do agente ---------------------------------------------------------------------------
contagem, passos = separar(DO_AGENTE)
conferir("a contagem do agente: documentos, arquivos, módulos, memória e resto",
         contagem == {"documentos": 1, "arquivos": 1, "modulos": 1, "memoria": 2, "resto": 3})
conferir("o precos.json é memória, e a skill de QA, a sobra e o kit são o resto",
         contagem["memoria"] == 2 and contagem["resto"] == 3)
conferir("só tarefas do agente: nenhum passo do dev", passos == [])

# --- a lista vazia ----------------------------------------------------------------------------------
contagem, passos = separar([])
conferir("sem pendência: contagem zerada e lista de passos vazia",
         passos == [] and set(contagem.values()) == {0} and len(contagem) == 5)
conferir("os passos são uma lista", isinstance(passos, list))

# --- cada passo ---------------------------------------------------------------------------------------
_, passos = separar([P_COMMIT])
conferir("commit: um passo, com o comando extraído da pendência",
         len(passos) == 1 and passos[0]["comando"] == 'git add .gitignore && git commit -m "chore: ignora '
         'material de IA"' and "Guardar no git a mudança do .gitignore" in passos[0]["titulo"])
conferir("o passo tem titulo, comando e sub (lista vazia)",
         set(passos[0]) == {"titulo", "comando", "sub"} and passos[0]["sub"] == [])
_, passos = separar([P_RM])
conferir("git rm: o comando é o da pendência, e o título diz de qual pasta", passos[0]["comando"] ==
         "git rm --cached -r docs/" and "docs/" in passos[0]["titulo"] and "commit" in passos[0]["titulo"])
_, passos = separar([P_ECHO])
conferir("echo no .gitignore: o comando é o da pendência", passos[0]["comando"] == "echo 'docs/' >> .gitignore")
_, passos = separar([P_TIRAR])
conferir("tirar a linha do ignore: passo sem comando, que diz a pasta",
         len(passos) == 1 and passos[0]["comando"] is None and "spec/" in passos[0]["titulo"])
_, passos = separar([P_SEM_GIT_G, P_SEM_GIT_T])
conferir("sem repositório (git e trava): um passo só, com o git init",
         len(passos) == 1 and passos[0]["comando"] == "git init")

for nome, pendencia in (("sem resposta sobre versionar", P_VERSIONAR), ("arquivo versionado sem resposta",
                        P_VERSIONADO), ("sem resposta sobre o ignore", P_IGNORAR), ("destinos", P_DESTINOS)):
    _, passos = separar([pendencia])
    conferir("onde fica o ambiente (%s): o instalar, que pergunta só isso" % nome,
             len(passos) == 1 and passos[0]["comando"] == NPX + " instalar"
             and passos[0]["titulo"].startswith("Escolher onde fica o ambiente de IA"))
_, passos = separar([P_VERSIONAR, P_IGNORAR, P_VERSIONADO, P_DESTINOS])
conferir("onde fica o ambiente: vários sem resposta dão um passo só", len(passos) == 1)

_, passos = separar([P_TRAVA])
conferir("trava sem resposta: instalar --trava sim",
         len(passos) == 1 and passos[0]["comando"] == NPX + " instalar --trava sim"
         and passos[0]["titulo"].startswith("Ligar as travas de commit deste clone"))
_, passos = separar([P_TRAVA_OFF])
conferir("trava ligada e a resposta foi não: o comando é o da pendência (--unset)",
         passos[0]["comando"] == "git config --unset core.hooksPath" and "Desligar" in passos[0]["titulo"])
_, passos = separar([P_TRAVA_OUTRA])
conferir("trava de outro caminho: o comando é o da pendência", passos[0]["comando"] ==
         "git config core.hooksPath spec/_fontes/hooks" and "Usar as travas do kit" in passos[0]["titulo"])
_, passos = separar([P_HOOKS])
conferir("hooks em uso: o comando é o da pendência, e a pasta vem entre parênteses", passos[0]["comando"] ==
         "git config core.hooksPath spec/_fontes/hooks" and "(spec/_fontes/hooks)" in passos[0]["titulo"])

_, passos = separar([P_MODELO_O])
conferir("modelo só do OpenCode: o instalar, com o OpenCode no título e a explicação dele",
         len(passos) == 1 and passos[0]["comando"] == NPX + " instalar"
         and passos[0]["titulo"] == "Escolher os modelos que ficaram sem resposta (OpenCode): "
                                    "o OpenCode não tem modelo recomendado.")
_, passos = separar([P_MODELO_O, P_MODELO_O2])
conferir("modelo: vários papéis sem resposta dão um passo só", len(passos) == 1)
_, passos = separar([P_MODELO_O, P_MODELO_C])
conferir("modelo dos dois assistentes: um passo, com os dois no título e a explicação do OpenCode",
         len(passos) == 1 and passos[0]["titulo"] == "Escolher os modelos que ficaram sem resposta "
         "(Claude Code e OpenCode): o OpenCode não tem modelo recomendado.")
_, passos = separar([P_MODELO_C])
conferir("modelo só do Claude Code: o Claude Code no título, sem explicar o OpenCode",
         len(passos) == 1 and passos[0]["titulo"] == "Escolher os modelos que ficaram sem resposta (Claude Code)."
         and "OpenCode" not in passos[0]["titulo"])

_, passos = separar([P_NPM])
conferir("npm install do plugin: cd .opencode && npm install",
         len(passos) == 1 and passos[0]["comando"] == "cd .opencode && npm install")

# --- o ambiente à parte --------------------------------------------------------------------------------
_, passos = separar([], APARTE)
conferir("com o grupo aparte e sem servidor: o passo do passos_ambiente, com as letras a a d",
         passos == PA.passos_do_ambiente(APARTE, NPX, None) and len(passos[0]["sub"]) == 4)
_, passos = separar([], APARTE, remoto=HOST)
conferir("com o servidor: o remoto recebido vai ao passos_ambiente (só as letras c e d)",
         passos == PA.passos_do_ambiente(APARTE, NPX, HOST) and len(passos[0]["sub"]) == 2
         and HOST in passos[0]["titulo"])
_, passos = separar([], SEM_APARTE)
conferir("sem o grupo aparte: nenhum passo do ambiente", passos == [])

# --- os runtimes ----------------------------------------------------------------------------------------
for runtimes, tem_npm in (("claude", False), ("opencode", True), ("claude,opencode", True)):
    contagem, passos = separar([P_NPM], runtimes=runtimes.split(","))
    conferir("runtimes %s: o npm install %s" % (runtimes, "entra" if tem_npm else "não entra"),
             (comandos(passos) == ["cd .opencode && npm install"]) == tem_npm
             and (contagem["resto"] == 0) == tem_npm)
conferir("sem runtimes: a pendência do npm não vira passo, e conta no resto",
         separar([P_NPM], runtimes=[])[1] == [] and separar([P_NPM], runtimes=[])[0]["resto"] == 1)
conferir("runtimes None: não quebra", P.separar([P_NPM], SEM_APARTE, None, NPX, None)[1] == [])
conferir("modelo do Claude Code também é do dev",
         len(separar([P_MODELO_C], runtimes=["claude"])[1]) == 1)

# --- a ordem --------------------------------------------------------------------------------------------
todas = [P_NPM, P_MODELO_O, P_TRAVA, P_IGNORAR, P_COMMIT] + DO_AGENTE
contagem, passos = separar(todas, APARTE)
conferir("a ordem: commit, onde fica o ambiente, trava, modelos, npm install, ambiente à parte",
         [p["comando"] for p in passos[:5]] == [
             'git add .gitignore && git commit -m "chore: ignora material de IA"', NPX + " instalar",
             NPX + " instalar --trava sim", NPX + " instalar", "cd .opencode && npm install"]
         and passos[5]["titulo"].startswith("Levar o ambiente a um servidor") and len(passos) == 6)
conferir("a ordem não depende da ordem das pendências",
         separar(list(reversed(todas)), APARTE)[1] == passos)
conferir("a contagem do agente sai junto dos passos", contagem["documentos"] == 1 and contagem["resto"] == 3)
_, passos = separar([P_SEM_GIT_G, P_COMMIT, P_VERSIONAR, P_TRAVA_OFF, P_MODELO_C, P_NPM])
conferir("git init e commit na ordem de chegada, e a trava com resposta fica depois de onde fica o ambiente",
         comandos(passos)[0] == "git init" and passos[-3]["comando"] == "git config --unset core.hooksPath")
conferir("DO_DEV inteiro: nenhuma pendência do dev vira contagem do agente",
         set(separar(DO_DEV)[0].values()) == {0})

# --- as pendências reais do git.py ---------------------------------------------------------------------


def roda(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


with tempfile.TemporaryDirectory() as proj:
    roda("git", "init", "-q", cwd=proj)
    base = {"proj": proj, "git": proj, "manifesto": {"ignorar": {"time": ["docs/"], "escolha": [".claude"]}},
            "respostas": {"valor": {}, "origem": {}}}
    reais = G.planejar(base, "ignorar")[1] + G.planejar(base, "trava")[1]
    _, passos = separar(reais)
    conferir("git.py real: sem resposta sobre ignorar, versionar e trava dão dois passos, na ordem",
             comandos(passos) == [NPX + " instalar", NPX + " instalar --trava sim"])
    with open(os.path.join(proj, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("docs/\n")
    base["respostas"]["valor"] = {"ignorar": "time", "versionar": "nenhum", "trava": False}
    reais = G.planejar(base, "ignorar")[1]
    _, passos = separar(reais)
    conferir("git.py real: o .gitignore mudado vira o passo do commit, com o comando da pendência",
             len(passos) == 1 and passos[0]["comando"].startswith("git add .gitignore && git commit -m "))
with tempfile.TemporaryDirectory() as proj:
    base = {"proj": proj, "git": None, "manifesto": {"ignorar": {"time": [], "escolha": []}},
            "respostas": {"valor": {}, "origem": {}}}
    reais = G.planejar(base, "ignorar")[1] + G.planejar(base, "trava")[1]
    _, passos = separar(reais)
    conferir("git.py real: sem repositório, os dois lados dão um passo só (git init)",
             len(reais) == 2 and comandos(passos) == ["git init"])

# --- o texto: frases de até 25 palavras e termos internos só entre parênteses --------------------------
_, completos = separar(DO_DEV + DO_AGENTE, APARTE)
textos = []
for p in completos:
    textos.append(p["titulo"])
    textos += [s["titulo"] for s in p["sub"]]
todas_frases = [f for t in textos for f in frases(t)]
conferir("o texto tem frases para conferir (%d)" % len(todas_frases), len(todas_frases) > 15)
longas = [f for f in todas_frases if len(f.split()) > 25]
conferir("nenhuma frase passa de 25 palavras", not longas)
achados = [t for t in TERMOS for txt in textos if REGEX_TERMOS[t].search(sem_parenteses(txt))]
conferir("nenhum termo da lista fora de parênteses", not achados)
conferir("nenhum título vem do texto da pendência (o do agente não aparece na tela do dev)",
         not any(t in (p["texto"] for p in DO_DEV) for t in textos))
conferir("nenhum título cita a pendência de agente nem nome de stack",
         not any(re.search(r"escreva|preencha|laravel|artisan", t, re.IGNORECASE) for t in textos))

# --- a pureza: sem disco e sem print -----------------------------------------------------------------------


def proibido(*_a, **_k):
    raise AssertionError("a função tocou o disco ou imprimiu")


abrir, imprimir, listar = builtins.open, builtins.print, os.listdir
builtins.open, builtins.print, os.listdir = proibido, proibido, proibido
try:
    pura = separar(todas, APARTE) == separar(todas, APARTE)
    erro = None
except AssertionError as e:
    pura, erro = False, str(e)
finally:
    builtins.open, builtins.print, os.listdir = abrir, imprimir, listar
conferir("pura: roda com open, print e listdir proibidos" + (" (%s)" % erro if erro else ""), pura)
saida = io.StringIO()
with contextlib.redirect_stdout(saida):
    separar(todas, APARTE)
conferir("pura: nada em stdout", saida.getvalue() == "")
entrada = [dict(p) for p in todas]
separar(entrada, APARTE)
conferir("pura: a lista de pendências recebida não muda", entrada == [dict(p) for p in todas])

# --- o módulo -------------------------------------------------------------------------------------------
with open(P.__file__, encoding="utf-8") as f:
    fonte = f.read()
arvore = ast.parse(fonte)
chamadas = {n.func.id for n in ast.walk(arvore) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
conferir("o módulo não chama open, print nem input", not chamadas & {"open", "print", "input"})
modulos = set()
for n in ast.walk(arvore):
    if isinstance(n, ast.Import):
        modulos.update(a.name for a in n.names)
    elif isinstance(n, ast.ImportFrom):
        modulos.add(n.module)
conferir("só importa re e o passos_ambiente", modulos == {"re", "instalador"})
conferir("docstring e comentários não citam plano, tarefa nem critério", not CITA_PLANO.search(fonte))
try:
    ast.parse(fonte, feature_version=(3, 8))
    compativel = True
except SyntaxError:
    compativel = False
conferir("compatível com Python 3.8 (a sintaxe)", compativel)
conferir("nenhum nome de stack no módulo", not re.search(r"laravel|artisan|quasar", fonte, re.IGNORECASE))
conferir("nenhum caminho absoluto desta máquina", not re.search(r"/home/|/var/|/Users/|/tmp/|[A-Za-z]:\\", fonte))

print("\n%d/%d provas ok" % (total[0] - len(falhas), total[0]) + ("; falharam: " + ", ".join(falhas) if falhas else ""))
sys.exit(1 if falhas else 0)
