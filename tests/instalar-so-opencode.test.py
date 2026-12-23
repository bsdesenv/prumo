#!/usr/bin/env python3
"""Quem instala só para o OpenCode recebe o processo (skills spec e spec-analyze) e o medidor de gasto.

O kit é clonado num temporário com a árvore de trabalho por cima. O primeiro commit do clone devolve as
peças ao sinal claude: é o kit de antes, que serve de mutação e de ponto de partida do atualizar. O
segundo é o kit de hoje. HOME e configuração do git são do temporário.
"""
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHEGAM = [".claude/skills/spec/SKILL.md", ".claude/skills/spec-analyze/SKILL.md", ".claude/skills/consumo/SKILL.md",
          ".claude/medir-consumo.py", ".claude/medir-consumo.test.py", ".claude/tabela_precos.py"]
SO_DO_CLAUDE = [".claude/statusline.py", ".claude/medir-mcp.py", ".claude/hooks/aviso-consumo.py",
                ".claude/agents", ".claude/settings.local.json", ".mcp.json"]
TEXTO = "mede o gasto quando você pedir e avisa o que encarece a conversa"

passou = falhou = 0


def conferir(nome, ok, detalhe=""):
    global passou, falhou
    if ok:
        passou += 1
        print("ok     " + nome)
    else:
        falhou += 1
        print("FALHA  " + nome + ("\n       " + str(detalhe)[-800:] if detalhe else ""))


T = tempfile.mkdtemp()
HOME = os.path.join(T, "home")
os.makedirs(HOME)
os.environ.update(HOME=HOME, GIT_CONFIG_GLOBAL=os.path.join(T, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                  XDG_CONFIG_HOME=os.path.join(HOME, ".config"), XDG_DATA_HOME=os.path.join(HOME, ".local", "share"),
                  XDG_CACHE_HOME=os.path.join(HOME, ".cache"), PYTHONDONTWRITEBYTECODE="1")
os.environ.pop("PRUMO", None)


def rodar(cwd, *args):
    p = subprocess.run(list(args), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True)
    return p.returncode, p.stdout


def git(cwd, *args):
    cod, saida = rodar(cwd, "git", *args)
    if cod:
        raise SystemExit("git %s: %s" % (" ".join(args), saida))
    return saida


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


for chave, valor in (("user.name", "Teste"), ("user.email", "teste@example.com"), ("init.defaultBranch", "main")):
    git(T, "config", "--global", chave, valor)

kit = os.path.join(T, "prumo")
git(T, "clone", "-q", KIT, kit)
for rel in git(KIT, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0"):
    origem, destino = os.path.join(KIT, rel), os.path.join(kit, rel)
    if rel and os.path.isfile(origem) and not os.path.islink(origem):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        shutil.copy2(origem, destino)
de_hoje = ler(os.path.join(kit, "maquina.json"))
antigo = de_hoje
for destino in CHEGAM:
    antigo, n = re.subn(r'("destino": "%s",\s+"sinal": )"runtime"' % re.escape(destino), r'\1"claude"', antigo)
    conferir("o manifesto entrega com qualquer assistente: " + destino, n == 1, n)
escrever(os.path.join(kit, "maquina.json"), antigo)
git(kit, "add", "-A")
git(kit, "commit", "-q", "--allow-empty", "-m", "kit de antes: as peças só no Claude Code")


def instalar(nome, *extra):
    proj = os.path.join(T, nome)
    escrever(os.path.join(proj, "a.txt"), "x\n")
    git(proj, "init", "-q")
    git(proj, "add", "-A")
    git(proj, "commit", "-q", "-m", "projeto")
    cod, saida = rodar(proj, sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj,
                       "--recomendado", "--runtimes", "opencode", "--sem-perguntas", *extra)
    conferir(nome + ": o instalar só para o OpenCode sai 0", cod == 0, saida)
    return proj, saida


def faltando(proj):
    return [c for c in CHEGAM if not os.path.isfile(os.path.join(proj, c))]


def skills_sem_arquivo(proj):
    """As skills que um agente do OpenCode manda seguir e que o projeto não tem."""
    pasta = os.path.join(proj, ".opencode", "agents")
    citadas = set()
    for nome in os.listdir(pasta):
        citadas.update(re.findall(r"skill `([a-z][a-z0-9-]*)`", ler(os.path.join(pasta, nome))))
    return citadas, sorted(s for s in citadas
                           if not os.path.isfile(os.path.join(proj, ".claude", "skills", s, "SKILL.md")))


# ---- a mutação: com o sinal de volta a claude, o defeito aparece
velho, _ = instalar("velho")
conferir("mutação: com o sinal claude, nenhuma das peças chega", faltando(velho) == CHEGAM, faltando(velho))
conferir("mutação: com o sinal claude, um agente do OpenCode cita skill ausente", "spec" in skills_sem_arquivo(velho)[1])

escrever(os.path.join(kit, "maquina.json"), de_hoje)
git(kit, "commit", "-q", "-am", "kit de hoje")
sys.path.insert(0, kit)
sys.dont_write_bytecode = True
from instalador import perguntas, respostas  # noqa: E402
from instalador.borda import instancias  # noqa: E402
from instalador.tela.instalacao import resumo_escolhas, resumo_tela  # noqa: E402

MANIFESTO = json.loads(de_hoje)

# ---- instalação nova
novo, saida = instalar("novo")
conferir("as peças chegam ao projeto só com OpenCode", not faltando(novo), faltando(novo))
sobra = [c for c in SO_DO_CLAUDE if os.path.exists(os.path.join(novo, c))]
conferir("o que é só do Claude Code continua fora", not sobra, sobra)
citadas, ausentes = skills_sem_arquivo(novo)
conferir("nenhum agente do OpenCode cita skill que não está no projeto", citadas and not ausentes, ausentes)
conferir("o resumo liga o custo e marca o rodapé como não se aplica", "custo sim · rodapé —" in saida, saida)


def vira_claude(proj):
    return respostas.tem_claude(proj, MANIFESTO)


conferir("as peças novas não fazem o projeto passar por Claude Code", not vira_claude(novo))
for nome in ("precos.json", "consumo-baseline.json", "consumo-kit", "consumo-correcoes.txt"):
    escrever(os.path.join(novo, ".claude", nome), "{}\n")
conferir("os arquivos que o consumo grava também não", not vira_claude(novo))


# ---- o medidor roda no projeto
def medir(casa, script="medir-consumo.py"):
    """O medidor lê o banco do OpenCode no HOME: cada caso com o seu, sem o que o instalar criou no do teste."""
    p = subprocess.run([sys.executable, os.path.join(".claude", script)], cwd=novo,
                       env=dict(os.environ, HOME=casa), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True)
    return p.returncode, p.stdout


SEM_BANCO = "== OPENCODE: nenhuma conversa do OpenCode gravada nesta máquina\n\n"
sem_banco = tempfile.mkdtemp(dir=T)
cod, saida = medir(sem_banco)
conferir("sem banco do OpenCode, o medidor sai 0 e a saída inteira é só a frase", cod == 0 and saida == SEM_BANCO,
         repr(saida))
com_banco = tempfile.mkdtemp(dir=T)
pasta = os.path.join(com_banco, ".local", "share", "opencode")
os.makedirs(pasta)
con = sqlite3.connect(os.path.join(pasta, "opencode.db"))
con.executescript("CREATE TABLE session (id TEXT, parent_id TEXT, directory TEXT);"
                  "CREATE TABLE message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT);"
                  "CREATE TABLE part (id TEXT, message_id TEXT, session_id TEXT, time_created INTEGER, data TEXT);")
con.execute("INSERT INTO session VALUES ('s1', NULL, ?)", (os.path.realpath(novo),))
con.execute("INSERT INTO message VALUES ('m1', 's1', ?, ?)", (int(time.time() * 1000), json.dumps(
    {"role": "assistant", "modelID": "m", "cost": 1.25, "agent": "build",
     "tokens": {"input": 1000, "output": 200, "cache": {"read": 5000, "write": 100}}})))
con.commit()
con.close()
cod, saida = medir(com_banco)
COM_BANCO = """== OPENCODE (historico inteiro)
chamadas de API: 1 | contexto lido: 6k | custo equivalente: US$ 1.25
"""
conferir("com o banco, o medidor sai 0 e mostra o gasto, só do OpenCode",
         cod == 0 and saida.startswith(COM_BANCO) and not re.search("(?i)precos|claude", saida), saida)
print(saida)

# o critério é o runtimes do kit.json: sem o arquivo, ilegível ou com o Claude Code, o relatório inteiro
kit_json = os.path.join(novo, "spec", "_fontes", "kit.json")
gravado = ler(kit_json)


def inteiro(saida):
    return all(x in saida for x in ("precos.json ausente ou invalido", "PRECOS tabela", "== CLAUDE CODE",
                                    SEM_BANCO.strip()))


for nome, texto in (("Claude Code", '{"runtimes": ["claude"]}'), ("os dois", '{"runtimes": ["claude", "opencode"]}'),
                    ("kit.json ilegível", "{"), ("sem kit.json", None)):
    if texto is None:
        os.rename(kit_json, kit_json + ".fora")
    else:
        escrever(kit_json, texto)
    cod, saida = medir(sem_banco)
    conferir(nome + ": o medidor traz o preço, o Claude Code e o OpenCode", cod == 0 and inteiro(saida), saida)
    if texto is None:
        os.rename(kit_json + ".fora", kit_json)
escrever(kit_json, gravado)
medidor = ler(os.path.join(novo, ".claude", "medir-consumo.py"))
criterio = '["runtimes"] == ["opencode"]'
escrever(os.path.join(novo, ".claude", "medir-mutante.py"), medidor.replace(criterio, '["runtimes"] == []'))
conferir("mutação: sem o critério, o projeto só com OpenCode volta a ver o preço e o Claude Code",
         medidor.count(criterio) == 1 and inteiro(medir(sem_banco, "medir-mutante.py")[1]))


# ---- a frase do custo fala em aviso porque o aviso-cache.js chega com o extra
ligado, _ = instalar("custo-ligado")
desligado, _ = instalar("custo-desligado", "--opcional", "custo=nao")
conferir("só OpenCode, custo ligado: o aviso-cache.js chega com o extra",
         os.path.isfile(os.path.join(ligado, ".opencode", "plugins", "aviso-cache.js")))
conferir("só OpenCode, custo=nao: o aviso-cache.js não chega",
         not os.path.exists(os.path.join(desligado, ".opencode", "plugins", "aviso-cache.js")))


# ---- o extra oferecido
def extras(runtimes, liga):
    """Os itens perguntados e o resultado, respondendo os extras com `liga`."""
    vistos = {}

    def perguntar(itens):
        vistos.update({i["chave"]: i for i in itens})
        return {"modulos": liga} if "modulos" in [i["chave"] for i in itens] else {}

    vazio = tempfile.mkdtemp(dir=T)
    r = respostas.resolver(vazio, MANIFESTO, {"runtimes": runtimes, "etapas": ("maquina",)}, perguntar)
    return vistos["modulos"], r, vazio


def cartao(mods):
    rec = {"modulos": list(mods["padrao"])}
    return "\n".join(perguntas._previa_recomendado(mods, [], [], [], rec, io.StringIO()))


mods, r, vazio = extras(["opencode"], ["custo"])
conferir("só OpenCode: o custo é oferecido e o rodapé não", mods["opcoes"] == ["custo", "release"], mods["opcoes"])
conferir("só OpenCode: a descrição do custo diz que é a pedido", mods["dicas"]["custo"] == TEXTO, mods["dicas"])
texto = cartao(mods)
conferir("só OpenCode: o cartão do recomendado diz o mesmo", "custo: " + TEXTO in " ".join(texto.split()) and "mostra" not in texto, texto)
tela = "\n".join(resumo_tela(r, [], vazio, {}, None))
conferir("só OpenCode: o Resumo traz o custo nos extras", re.search(r"extras +custo", tela), tela)
conferir("só OpenCode: o rodapé segue o custo ligado", r["valor"]["opcionais.rodape"] is True)
_, r, _ = extras(["opencode"], [])
conferir("só OpenCode: custo desligado desliga o rodapé", r["valor"]["opcionais.rodape"] is False)
conferir("só OpenCode: custo desligado aparece no resumo", "custo nao · rodapé —" in "\n".join(resumo_escolhas(r)),
         resumo_escolhas(r))
for runtimes in (["claude"], ["claude", "opencode"]):
    mods, _, _ = extras(runtimes, ["custo"])
    conferir("com o Claude Code (%s), o texto do custo é o de sempre" % ",".join(runtimes),
             mods["opcoes"][:2] == ["custo", "rodape"] and
             mods["dicas"]["custo"] == MANIFESTO["opcionais"]["custo"]["descricao"] and
             "mostram quanto cada conversa gasta" in cartao(mods), mods["dicas"])


# ---- a spec-analyze não depende da trava, como antes de passar a runtime
sem_trava = tempfile.mkdtemp(dir=T)
escrever(os.path.join(sem_trava, "CLAUDE.md"), "x\n")
voltam = [os.path.relpath(i["destino"], sem_trava) for i in
          instancias.faltantes(sem_trava, [], set(), {"opcionais": {}}, False)]
conferir("sem a trava, a spec-analyze volta e o settings.json não",
         ".claude/skills/spec-analyze/SKILL.md" in voltam and ".claude/settings.json" not in voltam, voltam)


# ---- o projeto que já existe: atualizar e remover
def atualizar(*args):
    return rodar(velho, sys.executable, os.path.join(kit, "atualizar.py"), *args)


cod, saida = atualizar()
nao_listadas = [c for c in CHEGAM if not re.search(r"falta +%s" % re.escape(c), saida)]
conferir("projeto antigo: o atualizar mostra as peças novas", not nao_listadas, saida)
cod, saida = atualizar("--aplicar")
conferir("projeto antigo: o --aplicar as traz", cod == 0 and not faltando(velho), saida)
cod, saida = atualizar()
conferir("projeto antigo: a segunda rodada fica em dia",
         cod == 0 and not re.search(r"(?m)^ *(falta|defasada|editada|modo|merge|fork) ", saida), saida)
conferir("projeto antigo: continua sem passar por Claude Code", not vira_claude(velho))
cod, saida = rodar(velho, sys.executable, os.path.join(kit, "remover.py"), "--sem-perguntas")
ficaram = [c for c in CHEGAM if os.path.exists(os.path.join(velho, c))]
conferir("o remover tira as peças novas", cod == 0 and not ficaram, ficaram or saida)

if falhou == 0:
    shutil.rmtree(T, ignore_errors=True)
else:
    print("pasta de trabalho mantida em " + T)
print("instalar-so-opencode: %d passaram, %d falharam" % (passou, falhou))
sys.exit(1 if falhou else 0)
