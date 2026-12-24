#!/usr/bin/env python3
"""Prova o fim do instalador com pessoa no terminal (instalador/tela/abrir.py): a pergunta, o assistente
aberto, a volta, o Ctrl+C, o Ctrl+Z e os fins sem pergunta.

Tudo roda num pty, com o instalar.py de uma cópia do kit sem .git (como em quem veio pelo npm), HOME e
configuração do git temporários e assistentes falsos apontados por PRUMO_CLAUDE e PRUMO_OPENCODE. O falso
grava argumentos, pasta e ambiente, e faz o que FALSO_CLAUDE ou FALSO_OPENCODE mandam. O Ctrl+C e o Ctrl+Z
passam pela cadeia de quem veio pelo npm (node bin/prumo.mjs, python, assistente) dentro de um bash com
controle de tarefas. Com argumentos, roda só os casos cujo nome contém algum deles.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
sys.path.insert(0, os.path.join(ORIGEM, "tests", "instalar-auditoria"))
from driver import Sessao, limpar, opcoes  # noqa: E402
from instalador.borda.fonte import blob  # noqa: E402

tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
BASE = tempfile.mkdtemp(prefix="abrir-")
KIT = os.path.join(BASE, "kit")
PRAZO = 90  # folga para o CI lento e para o portão, que roda muita coisa junta
NODE = shutil.which("node")
BASH = shutil.which("bash")
FRASE = "continue a instalação do prumo"
PERGUNTA = "Falta o assistente"
falhas = []
CONTADOR = [0]

FALSO = r'''#!%(python)s
import json, os, signal, subprocess, sys, termios, time, tty

sys.path.insert(0, %(kit)r)
NOME = %(nome)r
modo = os.environ.get("FALSO_" + NOME.upper(), "ok")
versao = os.environ.get("VERSAO_" + NOME.upper(), "1.19.5")


def diz(texto):
    sys.stdout.write(texto + "\r\n")
    sys.stdout.flush()


if sys.argv[1:] == ["--version"]:
    with open(os.environ["FALSO_LOG"] + ".versao", "a") as f:
        f.write(NOME + "\n")
    if versao == "dorme":
        time.sleep(600)
    if versao == "erro":
        sys.exit(1)
    if versao == "some":
        os.remove(__file__)
    if versao == "estraga":
        with open(__file__, "w") as f:
            f.write("#!/nao/existe\n")
    print(versao if versao[0].isdigit() else "1.0.0")
    sys.exit(0)
if sys.argv[1:2] == ["models"]:  # a lista de modelos que as telas do começo pedem ao OpenCode
    sys.exit(0)

with open(os.environ["FALSO_LOG"], "a") as f:
    f.write(json.dumps({"nome": NOME, "args": sys.argv[1:], "cwd": os.getcwd(), "env": sorted(os.environ),
                        "pwd": os.environ.get("PWD"), "pid": os.getpid()}) + "\n")


def completar():
    from instalador.nucleo.caminhos import caminho_mem
    def escreve(rel, texto="feito\n"):
        os.makedirs(os.path.dirname(os.path.abspath(rel)), exist_ok=True)
        with open(rel, "w", encoding="utf-8") as f:
            f.write(texto)
    with open(os.path.join(%(kit)r, "maquina.json"), encoding="utf-8") as f:
        instancias = json.load(f)["instancias"]
    for item in instancias:
        rel = item["destino"]
        if os.path.isfile(rel) and item.get("lacunas"):
            with open(rel, encoding="utf-8") as f:
                texto = f.read()
            for marcador in item["lacunas"]:  # as aspas do lugar de preencher ficam
                aspas = marcador[0] if marcador[0] in "\"'" else ""
                texto = texto.replace(marcador, aspas + "x" + aspas)
            escreve(rel, texto)
    for rel in ("spec/produto.md", "spec/_fontes/review.md", "CLAUDE.md", "AGENTS.md",
                "spec/_IAdoc/AMBIENTE-IA.md", "spec/_fontes/hooks/pre-push", ".claude/skills/x-qa/SKILL.md"):
        if not os.path.exists(rel):
            escreve(rel)
    mem = caminho_mem(os.getcwd())
    escreve(os.path.join(mem, "MEMORY.md"))
    escreve(os.path.join(mem, "spec-e-a-fonte-de-verdade.md"))
    # os módulos sem resposta o assistente decide pelo próprio instalar, que grava no kit.json
    nao = []
    for chave in ("verificar-comentarios", "verificar-documentacao", "verificar-template", "verificar-entrega",
                  "navegador"):
        nao += ["--opcional", chave + "=nao"]
    subprocess.run([sys.executable, os.path.join(%(kit)r, "instalar.py"), "--projeto", ".", "--sem-perguntas",
                    "--etapa", "maquina", *nao], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   stdin=subprocess.DEVNULL)


if modo == "erro":
    sys.exit(3)
if modo == "completar":
    completar()
if modo == "json":
    with open("spec/_fontes/kit.json", "w") as f:
        f.write("{ quebrado")
if modo == "trava":
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    diz("TRAVADO")
    time.sleep(600)
if modo == "cru":
    tty.setraw(0)
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    diz("CRU")
    time.sleep(600)
if modo == "ctrlz-cru":  # como um programa de tela cheia: lê o Ctrl+Z como byte e se para sozinho
    cozido = termios.tcgetattr(0)
    tty.setraw(0)
    diz("ESPERANDO")
    while True:
        b = os.read(0, 1)
        if b == b"\x1a":
            termios.tcsetattr(0, termios.TCSADRAIN, cozido)
            os.kill(os.getpid(), signal.SIGSTOP)
            tty.setraw(0)
            diz("ACORDOU")
        elif b == b"q":
            break
    termios.tcsetattr(0, termios.TCSADRAIN, cozido)
if modo == "ctrlz-preso":  # para sem devolver o terminal, e conta com quem o abriu para repor o modo
    tty.setraw(0)
    diz("ESPERANDO")
    while os.read(0, 1) != b"\x1a":
        pass
    os.kill(os.getpid(), signal.SIGSTOP)
    diz("ACORDOU")
    while os.read(0, 1) != b"q":  # sem Enter: só chega com o terminal ainda em modo cru
        pass
if modo == "ctrlz-normal":
    diz("ESPERANDO " + str(os.getpid()))
    sys.stdin.readline()
'''


def conferir(nome, ok, extra=""):
    print(("ok     " if ok else "FALHA  ") + nome, flush=True)
    if not ok:
        falhas.append(nome)
        if extra:
            print("       " + extra[-1500:].replace("\n", "\n       "))


def nova(prefixo):
    CONTADOR[0] += 1
    caminho = os.path.join(BASE, "%s%d" % (prefixo, CONTADOR[0]))
    os.makedirs(caminho)
    return caminho


def montar_kit():
    """A cópia sem .git, na forma do pacote: o histórico, que o prepack gravaria, leva o arquivo de agora."""
    shutil.copytree(ORIGEM, KIT, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", ".claude", ".safety-net-*", "docs", "tests", "__pycache__",
                                                  "node_modules"))
    pecas = {}
    for raiz, _, arquivos in os.walk(KIT):
        for nome in arquivos:
            caminho = os.path.join(raiz, nome)
            if os.path.isfile(caminho):
                pecas[os.path.relpath(caminho, KIT)] = {"atual": blob(caminho)}
    os.makedirs(os.path.join(KIT, "historico"), exist_ok=True)
    with open(os.path.join(KIT, "historico", "pecas.json"), "w", encoding="utf-8") as f:
        json.dump({"formato": 1, "pecas": pecas}, f)


class Caso:
    """Um projeto, um HOME e dois assistentes falsos."""

    def __init__(self, **extra):
        pasta = nova("caso")
        self.proj = os.path.join(pasta, "projeto")
        self.home = os.path.join(pasta, "home")
        binarios = os.path.join(pasta, "bin")
        for p in (self.proj, self.home, binarios):
            os.makedirs(p)
        self.pasta = pasta
        self.log = os.path.join(pasta, "falso.log")
        gitcfg = os.path.join(pasta, "gitconfig")
        with open(gitcfg, "w") as f:
            f.write("[user]\n\tname = teste\n\temail = teste@example.com\n[commit]\n\tgpgsign = false\n")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("PRUMO_", "npm_", "FALSO_", "VERSAO_"))
                    and k not in ("TERM_PROGRAM", "NO_COLOR", "INIT_CWD", "COLUMNS", "LINES")}
        self.env.update(HOME=self.home, GIT_CONFIG_GLOBAL=gitcfg, GIT_CONFIG_NOSYSTEM="1", TERM="xterm",
                        FALSO_LOG=self.log, PYTHONDONTWRITEBYTECODE="1", PRUMO_CLAUDE=os.path.join(binarios, "claude"),
                        PRUMO_OPENCODE=os.path.join(binarios, "opencode"))
        for nome in ("claude", "opencode"):
            caminho = os.path.join(binarios, nome)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(FALSO % {"python": sys.executable, "kit": KIT, "nome": nome})
            os.chmod(caminho, 0o755)
        self.env.update(extra)
        subprocess.run(["git", "init", "-q", self.proj], check=True, env=self.env)

    def abertos(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [json.loads(linha) for linha in f]

    def versoes(self):
        """Quem foi perguntado pelo --version, uma entrada por chamada."""
        return sorted(self.lido("falso.log.versao").split())

    def extensao(self):
        os.makedirs(os.path.join(self.home, ".vscode", "extensions", "anthropic.claude-code-2.1.0"))

    def argv(self, runtimes, *mais):
        return [sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", self.proj, "--runtimes", runtimes,
                *mais]

    def lido(self, nome):
        try:
            with open(os.path.join(self.pasta, nome)) as f:
                return f.read().strip()
        except OSError:
            return ""

    def sessao(self, runtimes, *mais):
        """O instalador dentro de um sh que guarda o modo do terminal de antes e de depois e o código. O trap
        deixa o sh vivo no Ctrl+C, sem passar o sinal ignorado aos filhos."""
        guarda = 'trap : INT; stty -g >antes; "$@"; echo $? >codigo; stty -g >depois'
        roteiro = 'cd "$0" && ' + guarda
        return Sessao(["sh", "-c", roteiro, self.pasta, *self.argv(runtimes, *mais)], self.env, self.pasta)

    def rodar(self, runtimes, *mais):
        """Instala sem parar na pergunta do assistente: Enter em toda tela. Devolve o texto."""
        with self.sessao(runtimes, *mais) as s:
            ate_o_fim(s)
            return texto(s)


def texto(s):
    return limpar(bytes(s.bruto))


def esperar(s, marca, desde=0, prazo=PRAZO):
    """Lê até a marca aparecer na saída a partir de `desde` (em bytes). False se acabou ou o prazo passou."""
    limite = time.time() + prazo
    while time.time() < limite:
        if marca in limpar(bytes(s.bruto[desde:])):
            return True
        if s._ler(0.1) == "fim":
            break
    return marca in limpar(bytes(s.bruto[desde:]))


def esperar_estado(pid, parado, prazo=PRAZO):
    """Espera o processo parar (True) ou voltar a rodar (False), pelo que o sistema diz dele. False se o prazo passou.
    O prompt volta quando o primeiro do grupo para. O assistente que ainda não parou, porque a máquina está cheia,
    lê no lugar do shell o que se digita: a pessoa não é tão rápida, mas o teste é."""
    limite = time.time() + prazo
    while time.time() < limite:
        r = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
        if r.stdout.strip() and r.stdout.strip().startswith("T") == parado:
            return True
        time.sleep(0.05)
    return False


def ate_a_pergunta(s):
    """Responde com Enter as telas do começo. True quando a pergunta do assistente está na tela."""
    for _ in range(20):
        if not s.esperar_tela(PRAZO):
            return False
        if PERGUNTA in s.titulo():
            return True
        s.enviar("enter")
    return False


def ate_o_fim(s):
    """Enter em toda tela, até o comando acabar."""
    for _ in range(20):
        if not s.esperar_tela(PRAZO):
            break
        s.enviar("enter")
    s.ler_ate_o_fim(PRAZO)


def escolher(s, *teclas):
    s.enviar(*(teclas or ("enter",)))
    s.ler_ate_o_fim(PRAZO)


def modo_do_terminal(caso, quando):
    """O `stty -g` guardado, sem o PENDIN: o kernel do macOS o liga ao voltar ao modo canônico, até a próxima
    leitura (tests/terminal.test.py). O `lflag=` só existe na saída do BSD."""
    return re.sub(r"lflag=([0-9a-f]+)", lambda m: "lflag=%x" % (int(m.group(1), 16) & ~termios.PENDIN),
                  caso.lido(quando))


def terminal_igual(caso):
    antes, depois = modo_do_terminal(caso, "antes"), modo_do_terminal(caso, "depois")
    if antes != depois:
        print("       modo do terminal, antes e depois:\n         %s\n         %s" % (antes, depois))
    return antes != "" and antes == depois


def fim_limpo(caso, t):
    return caso.lido("codigo") == "0" and "Traceback" not in t


def sem_pergunta(caso, t):
    return PERGUNTA not in t and not caso.abertos() and fim_limpo(caso, t)


# --- os casos ------------------------------------------------------------------------------------------
def um_assistente():
    nome = "um assistente: argumento, pasta e ambiente"
    for runtime, args in (("claude", [FRASE]), ("opencode", ["--prompt", FRASE])):
        c = Caso(npm_config_cache="/x", NPM_TOKEN="y", npm_lifecycle_event="npx", INIT_CWD="/x", FICA="sim", PWD="/")
        with c.sessao(runtime) as s:
            ok = ate_a_pergunta(s)
            linhas = opcoes(s.quadro_atual())
            escolher(s)
            t = texto(s)
        abertos = c.abertos()
        env = abertos[0]["env"] if abertos else []
        conferir(nome + " (%s): a pergunta, com a primeira marcada" % runtime,
                 ok and len(linhas) == 2 and linhas[0][0] and linhas[-1][1] == "Eu abro depois", t)
        conferir(nome + " (%s): a frase num argumento só" % runtime,
                 len(abertos) == 1 and abertos[0]["args"] == args, str(abertos) + t)
        conferir(nome + " (%s): na pasta do projeto, sem o npm_* nem o INIT_CWD do npx, e com o que é da pessoa" % runtime,
                 bool(abertos) and abertos[0]["cwd"] == c.proj and {"FICA", "NPM_TOKEN"} <= set(env)
                 and "INIT_CWD" not in env and not [k for k in env if k.startswith("npm_")], str(env))
        conferir(nome + " (%s): o PWD é o do projeto, porque o OpenCode abre a pasta que ele diz" % runtime,
                 bool(abertos) and abertos[0]["pwd"] == c.proj, str(abertos))
        conferir(nome + " (%s): o aviso do Yes só com o Claude Code" % runtime,
                 ('se você confia na pasta, desça até "Yes" com a seta e dê Enter.'
                  in " ".join(p for p in t.split() if p != "│")) == (runtime == "claude"), t)
        conferir(nome + " (%s): o aviso da leitura da pasta do kit, nos dois" % runtime,
                 "Se ele pedir para ler a pasta do kit, fora do projeto, pode aceitar." in " ".join(t.split()), t)
        conferir(nome + " (%s): código 0 e terminal como antes" % runtime, fim_limpo(c, t) and terminal_igual(c), t)


def dois_assistentes():
    nome = "dois assistentes: três opções"
    c = Caso()
    with c.sessao("claude,opencode") as s:
        ok = ate_a_pergunta(s)
        linhas = opcoes(s.quadro_atual())
        escolher(s, "baixo", "enter")
        t = texto(s)
    conferir(nome, ok and [r for _, r in linhas] == ["Abrir o Claude Code", "Abrir o OpenCode", "Eu abro depois"]
             and linhas[0][0], str(linhas) + t)
    conferir(nome + ": abre o escolhido", [a["nome"] for a in c.abertos()] == ["opencode"], t)


def depois_e_esc():
    for rotulo, teclas in (("Eu abro depois", ("baixo", "enter")), ("Esc", ("esc",)), ("Ctrl+C", ("ctrl-c",))):
        c = Caso()
        with c.sessao("claude") as s:
            ok = ate_a_pergunta(s)
            marca = len(s.bruto)
            escolher(s, *teclas)
            resto = limpar(bytes(s.bruto[marca:]))
            t = texto(s)
        conferir("%s na pergunta: mostra a frase, não abre e sai 0" % rotulo,
                 ok and FRASE in resto and "escreva:" in resto and not c.abertos() and fim_limpo(c, t)
                 and terminal_igual(c), t)


def a_volta():
    nome = "a volta diz se terminou"
    for modo, esperado in (("completar", "Pronto: a instalação terminou."),
                           ("ok", "O Claude Code fechou antes de terminar a instalação."),
                           ("erro", "O Claude Code saiu com erro (código 3)."),
                           ("json", "Não deu para conferir se a instalação terminou.")):
        c = Caso(FALSO_CLAUDE=modo)
        with c.sessao("claude") as s:
            ate_a_pergunta(s)
            marca = len(s.bruto)
            escolher(s)
            resto = limpar(bytes(s.bruto[marca:]))
            t = texto(s)
        pronto = modo == "completar"
        depois = resto.split(esperado)[-1]
        conferir(nome + " (%s)" % modo,
                 esperado in resto and ("Pronto:" in resto) == pronto and len(c.abertos()) == 1
                 and ("escreva:" in depois) != pronto and (FRASE in depois) != pronto and fim_limpo(c, t), resto)
        if pronto:  # nada falta ao assistente: a segunda rodada não pergunta
            os.remove(c.log)
            t = c.rodar("claude")
            conferir("nada falta ao assistente: sem pergunta, Pronto",
                     sem_pergunta(c, t) and "Pronto: a instalação terminou." in t and "cole:" not in t, t)


def nao_abre():
    for versao, o_que in (("some", "o que some entre o --version e o abrir"),
                          ("estraga", "o que não executa")):
        c = Caso(VERSAO_CLAUDE=versao)
        with c.sessao("claude") as s:
            ok = ate_a_pergunta(s)
            marca = len(s.bruto)
            escolher(s)
            resto = limpar(bytes(s.bruto[marca:]))
            t = texto(s)
        conferir(o_que + ": diz que não abriu e mostra a frase",
                 ok and "Não consegui abrir o Claude Code:" in resto
                 and FRASE in resto.split("Não consegui abrir")[-1] and "Pronto:" not in resto and fim_limpo(c, t) and terminal_igual(c), t)


def abre_e_trava():
    nome = "o que abre e trava: a frase já estava na tela"
    c = Caso(FALSO_CLAUDE="trava")
    with c.sessao("claude") as s:
        ate_a_pergunta(s)
        s.enviar("enter")
        travou = esperar(s, "TRAVADO")
        antes = texto(s).split("TRAVADO")[0]
        os.write(s.fd, b"\x03")
        s.ler_ate_o_fim(PRAZO)
        t = texto(s)
    conferir(nome, travou and "Se ele não aparecer, aperte Ctrl+C" in " ".join(antes.replace("│", " ").split())
             and FRASE in antes.split("Se ele não aparecer")[-1], antes)
    conferir(nome + ": o Ctrl+C volta ao instalador, com a linha do que houve",
             "foi interrompido antes de terminar" in t and FRASE in t.split("foi interrompido")[-1]
             and fim_limpo(c, t) and terminal_igual(c), t)


def morto_em_modo_cru():
    nome = "morto por sinal em modo cru"
    c = Caso(FALSO_CLAUDE="cru")
    with c.sessao("claude") as s:
        ate_a_pergunta(s)
        s.enviar("enter")
        cru = esperar(s, "CRU")
        marca = len(s.bruto)
        os.kill(c.abertos()[0]["pid"], signal.SIGKILL)
        s.ler_ate_o_fim(PRAZO)
        resto = bytes(s.bruto[marca:])
        t = texto(s)
    conferir(nome + ": o terminal volta ao modo de antes", cru and terminal_igual(c), t)
    conferir(nome + ": desliga a tela alternativa e mostra o cursor",
             b"\x1b[?1047l" in resto and b"\x1b[?25h" in resto, repr(resto))
    conferir(nome + ": diz o sinal e a frase",
             "O Claude Code foi encerrado pelo sinal 9." in t and FRASE in t.split("sinal 9")[-1]
             and fim_limpo(c, t), t)


def nao_responde():
    nome = "o que não responde ao --version não é oferecido"
    c = Caso(VERSAO_OPENCODE="dorme")
    with c.sessao("claude,opencode") as s:
        inicio = time.time()
        ok = ate_a_pergunta(s)
        linhas = [r for _, r in opcoes(s.quadro_atual())]
        demorou = time.time() - inicio
        t = texto(s)
        escolher(s, "esc")
    conferir(nome, ok and linhas == ["Abrir o Claude Code", "Eu abro depois"] and demorou >= 9
             and "O OpenCode não respondeu ao --version." in t, str(linhas) + t)
    conferir(nome + ": a linha de que está conferindo sai antes",
             "Conferindo se o assistente responde" in t.split("não respondeu")[0], t)
    conferir(nome + ": o --version roda uma vez por assistente", c.versoes() == ["claude", "opencode"],
             str(c.versoes()))
    c = Caso(VERSAO_CLAUDE="dorme")
    with c.sessao("claude") as s:
        for _ in range(20):
            if not s.esperar_tela(PRAZO) or "Instalar agora?" in s.titulo():
                break
            s.enviar("enter")
        marca = len(s.bruto)
        s.enviar("enter")
        esperar(s, "Conferindo se o assistente responde", marca)
        inicio = time.time()
        esperar(s, "não respondeu ao --version", marca)
        demorou = time.time() - inicio
        s.ler_ate_o_fim(PRAZO)
        t = texto(s)
    print("       medido: o fim esperou %.1f s pelo que nunca responde" % demorou)
    # uma espera de 10 s; duas passariam de 20
    conferir(nome + ": uma espera só, o aviso e a frase",
             9 <= demorou < 19 and c.versoes() == ["claude"] and sem_pergunta(c, t)
             and FRASE in t.split("não respondeu ao --version")[-1], "%s %s\n%s" % (demorou, c.versoes(), t))
    c = Caso(VERSAO_CLAUDE="erro")
    t = c.rodar("claude")
    conferir(nome + " (só ele): sem pergunta, com a lista e a frase curta",
             sem_pergunta(c, t) and "O Claude Code não respondeu ao --version." in t and FRASE in t and "Continue a instalação" not in t and "O agente termina" in t, t)


def no_editor():
    nome = "no editor com a extensão não há pergunta"
    c = Caso(TERM_PROGRAM="vscode")
    c.extensao()
    t = c.rodar("claude")
    conferir(nome, sem_pergunta(c, t) and "pelo ícone do Claude Code" in t and FRASE in t.split("pelo ícone")[-1]
             and "O agente termina" not in t, t)
    c = Caso(TERM_PROGRAM="vscode")
    c.extensao()
    with c.sessao("opencode") as s:
        ok = ate_a_pergunta(s)
        escolher(s, "esc")
    conferir("no editor, só com o OpenCode escolhido, a extensão não conta", ok, texto(s))
    c = Caso()
    c.extensao()
    os.remove(c.env["PRUMO_CLAUDE"])
    t = c.rodar("claude")
    conferir("só a extensão, fora do editor: manda abrir pelo ícone, com a lista e a frase curta",
             sem_pergunta(c, t) and "pelo ícone do Claude Code" in t and "Não achei" not in t
             and "O agente termina" in t and FRASE in t and "Continue a instalação" not in t, t)


def sem_o_que_abrir():
    completa = "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga."
    for rotulo, runtimes, extra, dito in (
            ("só o Claude Code escolhido e ausente", "claude", {"PRUMO_CLAUDE": "/nao/existe"},
             "Não achei o Claude Code nesta máquina."),
            ("os dois ausentes", "claude,opencode", {"PRUMO_CLAUDE": "/nao/existe", "PRUMO_OPENCODE": "/nao/existe"},
             "Não achei o Claude Code nem o OpenCode nesta máquina."),
            ("sem detecção", "claude", {"PRUMO_SEM_DETECCAO": "1"}, "Não achei o Claude Code nesta máquina."),
            ("só o OpenCode 2.x", "opencode", {"VERSAO_OPENCODE": "2.0.1"},
             "O OpenCode desta máquina é o 2.x, e o kit não carrega nele.")):
        c = Caso(**extra)
        t = c.rodar(runtimes)
        conferir(rotulo + ": o motivo, a frase completa e a lista",
                 sem_pergunta(c, t) and dito in t and completa in t and "O agente termina" in t, t)
    c = Caso(PRUMO_CLAUDE="/nao/existe", PRUMO_OPENCODE="/nao/existe")
    t = " ".join(c.rodar("claude,opencode").split())
    conferir("sem nenhum dos dois: o fim fala do assistente que a pessoa usa, e não manda abrir o Claude Code",
             "Abra o seu assistente nesta pasta e cole:" in t and "Abra o Claude Code" not in t, t)
    c = Caso(VERSAO_OPENCODE="2.0.1")
    with c.sessao("claude,opencode") as s:
        ate_a_pergunta(s)
        linhas = [r for _, r in opcoes(s.quadro_atual())]
        escolher(s, "esc")
        t = texto(s)
    conferir("OpenCode 2.x ao lado do Claude Code: uma linha diz, e ele não é oferecido",
             linhas == ["Abrir o Claude Code", "Eu abro depois"] and "o kit não carrega nele" in t, t)


def terminal_simples():
    c = Caso(TERM="dumb")
    with c.sessao("claude") as s:
        limite = time.time() + PRAZO
        while time.time() < limite:
            estado = s._ler(1.0)
            if estado == "fim":
                break
            if estado == "ocioso":
                os.write(s.fd, b"\r")
        t = texto(s)
    conferir("terminal sem seletor: a lista de hoje com a frase curta, e nada abre",
             sem_pergunta(c, t) and "O agente termina" in t and FRASE in t, t)


def sem_pessoa():
    saidas = []
    c = Caso()
    for presente in (True, False):
        shutil.rmtree(c.proj)
        shutil.rmtree(c.home)
        os.makedirs(c.home)
        subprocess.run(["git", "init", "-q", c.proj], check=True, env=c.env)
        env = c.env if presente else dict(c.env, PRUMO_CLAUDE="/nao/existe", PRUMO_OPENCODE="/nao/existe")
        r = subprocess.run(c.argv("claude,opencode", "--sem-perguntas"), env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=PRAZO)
        saidas.append((r.returncode, r.stdout, r.stderr))
    conferir("em pipe: a saída é igual com e sem o assistente, com a frase curta",
             saidas[0] == saidas[1] and saidas[0][0] == 0 and "\n%s\n" % FRASE in saidas[0][1], str(saidas))
    conferir("em pipe: nada abre", not c.abertos())
    for flags in (["--recomendado"], ["--sem-perguntas"], ["--simular"]):
        c = Caso()
        t = c.rodar("claude", *flags)
        # o projeto novo do --simular ainda não tem a skill: no lugar da frase sai o pedido para instalar
        dito = "instale o prumo. Rode na pasta do projeto" if flags == ["--simular"] else FRASE
        conferir("%s no terminal: nada pergunta, nada abre, frase curta ou o pedido para instalar" % flags[0],
                 sem_pergunta(c, t) and dito in t and "Conferindo se" not in t, t)
    c = Caso()
    c.rodar("claude", "--sem-perguntas")
    with Sessao([sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", c.proj, "--aplicar"], c.env,
                c.proj) as s:
        ate_o_fim(s)
        t = texto(s)
    conferir("atualizar no terminal: nada pergunta e nada abre", PERGUNTA not in t and not c.abertos(), t)


def no_shell(c):
    """Um bash interativo, com controle de tarefas, e a linha de quem veio pelo npm já digitada."""
    env = dict(c.env, PS1="PRONTO> ", HISTFILE="/dev/null")
    s = Sessao([BASH, "--norc", "--noprofile", "-i"], env, c.proj)
    esperar(s, "PRONTO>")
    linha = "%s %s instalar --projeto %s --runtimes claude\r" % (NODE, os.path.join(KIT, "bin", "prumo.mjs"), c.proj)
    os.write(s.fd, linha.encode())
    return s


def cadeia_ctrl_c():
    nome = "o que abre e trava: a frase já estava na tela (pelo npm)"
    c = Caso(FALSO_CLAUDE="trava")
    with no_shell(c) as s:
        ate_a_pergunta(s)
        s.enviar("enter")
        travou = esperar(s, "TRAVADO")
        marca = len(s.bruto)
        os.write(s.fd, b"\x03")
        voltou = esperar(s, "foi interrompido antes de terminar", marca) and esperar(s, "PRONTO>", marca)
        time.sleep(1)
        s._aquietar(1.0)
        resto = limpar(bytes(s.bruto[marca:]))
    conferir(nome + ": o Ctrl+C volta com a mensagem antes do prompt",
             travou and voltou and resto.index("foi interrompido") < resto.index("PRONTO>")
             and FRASE in resto.split("PRONTO>")[0], resto)


def cadeia_ctrl_z():
    for modo, rotulo in (("ctrlz-cru", "Ctrl+Z em modo cru"), ("ctrlz-preso", "Ctrl+Z sem devolver o terminal"),
                         ("ctrlz-normal", "Ctrl+Z em modo normal")):
        c = Caso(FALSO_CLAUDE=modo)
        with no_shell(c) as s:
            ate_a_pergunta(s)
            s.enviar("enter")
            aberto = esperar(s, "ESPERANDO")
            marca = len(s.bruto)
            os.write(s.fd, b"\x1a")
            solto = esperar(s, "PRONTO>", marca, 30)
            parado = limpar(bytes(s.bruto[marca:]))
            if modo == "ctrlz-normal":  # nos outros modos o assistente para antes do instalador
                pid = int(re.findall(r"ESPERANDO (\d+)", limpar(bytes(s.bruto)))[-1])
                solto = esperar_estado(pid, True) and solto
            marca = len(s.bruto)
            os.write(s.fd, b"fg\r")
            if modo != "ctrlz-normal":
                voltou = esperar(s, "ACORDOU", marca, 30)
                time.sleep(1)  # o instalador ainda mexe no terminal depois de o fg acordar o assistente
                os.write(s.fd, b"q")
            else:
                voltou = esperar_estado(pid, False)
                time.sleep(1.5)
                s._aquietar(1.0)
                voltou = voltou and "PRONTO>" not in limpar(bytes(s.bruto[marca:]))  # um fg só: não parou de novo
                os.write(s.fd, b"q\r")
            fim = esperar(s, "fechou antes de terminar", marca) and esperar(s, "PRONTO>", marca)
            resto = limpar(bytes(s.bruto[marca:]))
        conferir(rotulo + ": o shell volta", aberto and solto, parado)
        conferir(rotulo + ": o fg volta ao assistente e, fechado ele, ao instalador", voltou and fim, resto)
        conferir(rotulo + ": o aviso do fg só quando o instalador parou o grupo",
                 ("escreva: fg" in parado) == (modo != "ctrlz-normal"), parado)


def sem_shell_o_ctrl_z_nao_prende():
    c = Caso(FALSO_CLAUDE="ctrlz-cru")
    with c.sessao("claude") as s:  # sh sem controle de tarefas, sozinho na sessão: a parada é ignorada
        ate_a_pergunta(s)
        s.enviar("enter")
        aberto = esperar(s, "ESPERANDO")
        marca = len(s.bruto)
        os.write(s.fd, b"\x1a")
        voltou = esperar(s, "ACORDOU", marca, 30)
        os.write(s.fd, b"q")
        s.ler_ate_o_fim(PRAZO)
        t = texto(s)
    conferir("Ctrl+Z sem controle de tarefas: o assistente é acordado, ninguém fica parado",
             aberto and voltou and fim_limpo(c, t), t)


CASOS = [um_assistente, dois_assistentes, depois_e_esc, a_volta, nao_abre, abre_e_trava, morto_em_modo_cru,
         nao_responde, no_editor, sem_o_que_abrir, terminal_simples, sem_pessoa, cadeia_ctrl_c, cadeia_ctrl_z,
         sem_shell_o_ctrl_z_nao_prende]


def main():
    pedidos = sys.argv[1:]
    try:
        montar_kit()
        for caso in CASOS:
            if pedidos and not any(p in caso.__name__ for p in pedidos):
                continue
            if caso.__name__.startswith("cadeia") and not (NODE and BASH):
                print("pulado %s: sem node ou sem bash" % caso.__name__)
                continue
            try:
                caso()
            except Exception as erro:  # um caso que quebra não esconde os outros
                conferir("%s quebrou: %r" % (caso.__name__, erro), False)
    finally:
        shutil.rmtree(BASE, ignore_errors=True)
    print("\n%d falha(s)" % len(falhas) + (": " + "; ".join(falhas) if falhas else ""))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
