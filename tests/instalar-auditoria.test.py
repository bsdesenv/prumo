#!/usr/bin/env python3
"""Prova a auditoria repetível do instalador: tests/instalar-auditoria/{driver,medir}.py e termos.txt.

Confere, em quatro partes: (1) o driver do terminal, com um seletor falso, manda a tecla pelo nome, espera
cada tela e fecha o filho; (2) a medida conta o termo solto e não o entre parênteses nem o do comando
copiável, conta a frase de 26 palavras e não a de 25, e acha as linhas em inglês, o "Falta você", as
pendências e a diferença entre dois fins; (3) o termos.txt traz a lista da decisão D8; (4) os cenários rodam
de ponta a ponta contra o kit desta pasta e contra a árvore do 86a1eac (a de ANTES das mudanças do plano
201226), com os números da auditoria.

PRUMO_AUDITORIA_COMPLETA=1 roda também os 16 cenários e os três pares contra a árvore de ANTES (cerca de 30
segundos); sem ela, só os cenários A1, B1, B2 (com o Claude Code e com o OpenCode) e C4. Sai 1 se alguma prova falhou.
"""
import ast
import contextlib
import io
import json
import os
import select
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import time

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PASTA = os.path.join(ORIGEM, "tests", "instalar-auditoria")
sys.path.insert(0, PASTA)
import driver  # noqa: E402
import medir  # noqa: E402

ANTES = "86a1eac"
falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


# ---------------------------------------------------------------- o seletor falso
SELETOR = textwrap.dedent('''
    import json, os, select, sys, termios, tty
    TELAS = [("Primeira", ["um", "dois", "tres"]), ("Segunda", ["alfa", "beta"]), ("Terceira", ["x", "y"])]
    NOMES = {b"\\r": "enter", b"\\n": "enter", b"\\x1b": "esc", b"\\x1b[A": "cima", b"\\x1b[B": "baixo", b"\\x1b[C": "direita",
             b"\\x1b[D": "esquerda", b" ": "espaco", b"\\x7f": "voltar", b"\\x03": "ctrl-c"}
    antigo = termios.tcgetattr(0)
    tty.setcbreak(0)

    def desenhar(titulo, opcoes, cursor, redesenho):
        if redesenho:
            sys.stdout.write("\\x1b[%dA\\x1b[J" % (len(opcoes) + 1))
        sys.stdout.write("\\u25c6  %s\\n" % titulo)
        for i, o in enumerate(opcoes):
            sys.stdout.write("\\u2502  %s %s\\n" % ("\\u276f" if i == cursor else " ", o))
        sys.stdout.flush()

    escolhas, teclas = [], []
    try:
        for titulo, opcoes in TELAS:
            termios.tcflush(0, termios.TCIFLUSH)  # como o seletor: o que chegou antes da tela se perde
            cursor = 0
            desenhar(titulo, opcoes, cursor, False)
            while True:
                bruto = os.read(0, 8)
                nome = NOMES.get(bruto, "?")
                if nome == "esc" and titulo == "Terceira":
                    print("\\u25c7  cancelado")
                    sys.exit(3)
                if nome == "enter":
                    break
                if nome == "baixo":
                    cursor = min(cursor + 1, len(opcoes) - 1)
                elif nome == "cima":
                    cursor = max(cursor - 1, 0)
                else:
                    teclas.append(nome)
                desenhar(titulo, opcoes, cursor, True)
            escolhas.append(opcoes[cursor])
            print("\\u25c7  %s  %s" % (titulo, opcoes[cursor]))
        print("RESULT:" + json.dumps({"escolhas": escolhas, "teclas": teclas}))
    except KeyboardInterrupt:
        print("interrompido")
        sys.exit(130)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, antigo)
''')


def rodar_seletor(pasta, respostas, **extra):
    caminho = os.path.join(pasta, "seletor.py")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(SELETOR)
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONUTF8": "1", "TERM": "xterm-256color"}
    return driver.rodar([sys.executable, caminho], env, pasta, respostas, **extra)


def resultado(corrida):
    texto = driver.limpar(corrida["bruto"])
    for linha in texto.splitlines():
        if linha.startswith("RESULT:"):
            return json.loads(linha[len("RESULT:"):])
    return None


# ---------------------------------------------------------------- a regra do macOS, sem Mac
@contextlib.contextmanager
def regra_do_macos(sessao, solta):
    """Troca o os.waitpid pela regra do macOS: o filho com saída pendente só é colhido depois do que está em
    `solta` ("lido": o mestre lido até o fim; "fechado": o mestre fechado). A chamada que bloquearia é contada
    e acusada na hora, em vez de prender o teste."""
    esperar, ler, fechar = os.waitpid, os.read, os.close
    visto = {"livre": False, "bloqueantes": 0}

    def livrar(como, fd):
        if fd == sessao.fd and como in solta:
            visto["livre"] = True

    def waitpid(pid, opcoes):
        if not opcoes & os.WNOHANG:
            visto["bloqueantes"] += 1
            raise AssertionError("waitpid sem WNOHANG: no macOS não voltaria")
        if pid == sessao.pid and not visto["livre"]:
            return 0, 0
        return esperar(pid, opcoes)

    def read(fd, quanto):
        try:
            dado = ler(fd, quanto)
        except OSError:
            livrar("lido", fd)
            raise
        if not dado:
            livrar("lido", fd)
        return dado

    def close(fd):
        fechar(fd)
        livrar("fechado", fd)

    os.waitpid, os.read, os.close = waitpid, read, close
    try:
        yield visto
    finally:
        os.waitpid, os.read, os.close = esperar, ler, fechar


def com_saida_pendente(pasta, depois):
    """Uma Sessao cujo filho já escreveu no terminal, sem ninguém ter lido, e segue por `depois`."""
    codigo = "import sys, time; print('pendente', flush=True); " + depois
    sessao = driver.Sessao([sys.executable, "-c", codigo], dict(os.environ), pasta)
    select.select([sessao.fd], [], [], 30)
    return sessao


def provar_o_fim(pasta):
    prazos = driver.PRAZO_DRENO, driver.PRAZO_MORTE
    driver.PRAZO_DRENO = driver.PRAZO_MORTE = 1
    try:
        for solta, nome in (("lido", "o que sobrou é lido enquanto se espera"),
                            ("fechado", "quando ler não basta, o mestre é fechado e a espera segue")):
            sessao = com_saida_pendente(pasta, "time.sleep(600)")
            with regra_do_macos(sessao, {solta}) as visto:
                try:
                    codigo = sessao.fechar()
                except (AssertionError, RuntimeError) as falha:
                    codigo = str(falha)
            conferir("fim no macOS: %s (código %s)" % (nome, codigo),
                     codigo == -signal.SIGKILL and visto["bloqueantes"] == 0 and b"pendente" in sessao.bruto)

        sessao = com_saida_pendente(pasta, "sys.exit(3)")
        with regra_do_macos(sessao, {"lido"}):
            status, morto, sobra = driver.encerrar(sessao.fd, sessao.pid, 30)
        conferir("fim no macOS: quem sai sozinho com saída pendente não é morto, e o código é o dele",
                 not morto and os.WIFEXITED(status) and os.WEXITSTATUS(status) == 3 and b"pendente" in sobra)

        sessao = com_saida_pendente(pasta, "time.sleep(600)")
        inicio, erro = time.time(), ""
        with regra_do_macos(sessao, set()):
            try:
                sessao.fechar()
            except (AssertionError, RuntimeError) as falha:
                erro = str(falha)
        conferir("fim no macOS: o filho que não termina vira erro com o pid, sem prender o teste",
                 "o processo %d não terminou" % sessao.pid in erro and time.time() - inicio < 15)
        os.waitpid(sessao.pid, 0)
    finally:
        driver.PRAZO_DRENO, driver.PRAZO_MORTE = prazos


# ---------------------------------------------------------------- a árvore de ANTES
def arvore_antes(destino):
    """Extrai o `git archive` do 86a1eac em `destino` e o faz repositório de um commit (o instalar confere que
    o kit está limpo pelo git). False se o commit não existe nesta cópia do repositório."""
    existe = subprocess.run(["git", "cat-file", "-e", ANTES + "^{commit}"], cwd=ORIGEM,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not existe:
        return False
    arquivo = subprocess.Popen(["git", "archive", ANTES], cwd=ORIGEM, stdout=subprocess.PIPE)
    with tarfile.open(fileobj=arquivo.stdout, mode="r|") as tar:
        tar.extractall(destino)
    arquivo.wait()
    for comando in (["init", "-q"], ["add", "-A"],
                    ["-c", "user.name=Teste", "-c", "user.email=teste@example.com",
                     "-c", "commit.gpgsign=false", "commit", "-q", "-m", "base"]):
        subprocess.run(["git"] + comando, cwd=destino, check=True, stdout=subprocess.DEVNULL)
    return True


tmp = tempfile.mkdtemp(prefix="auditoria-teste-")
try:
    # ------------------------------------------------------------ o código vale no Python 3.8
    for nome in ("driver.py", "medir.py"):
        caminho = os.path.join(PASTA, nome)
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
        try:
            ast.parse(fonte, caminho, feature_version=(3, 8))
            ok = True
        except SyntaxError:
            ok = False
        conferir("%s usa só a sintaxe do Python 3.8" % nome, ok)

    # ------------------------------------------------------------ 1. o driver do terminal
    corrida = rodar_seletor(tmp, [
        ("Primeira", [("ir", "tres"), "enter"]),
        ("Segunda", ["baixo", "cima", "baixo", "enter"]),
        ("Terceira", ["direita", "esquerda", "espaco", "voltar", "enter"]),
        ("Quarta", ["enter"])])
    dados = resultado(corrida)
    conferir("driver: as três telas respondidas, cada uma com a tecla pelo nome",
             dados == {"escolhas": ["tres", "beta", "x"], "teclas": ["direita", "esquerda", "espaco", "voltar"]})
    conferir("driver: o filho acaba com 0, sem travar e sem erro",
             corrida["codigo"] == 0 and not corrida["travou"] and corrida["erro"] is None)
    conferir("driver: telas() devolve os títulos na ordem, sem repetir o redesenho",
             driver.telas(corrida["bruto"]) == ["Primeira", "Segunda", "Terceira"])
    conferir("driver: a regra que nenhuma tela usou volta em sem_tela", corrida["sem_tela"] == ["Quarta"])

    corrida = rodar_seletor(tmp, [("Terceira", ["esc"])])
    conferir("driver: Esc chega ao programa (ele sai 3)", corrida["codigo"] == 3 and corrida["erro"] is None)
    corrida = rodar_seletor(tmp, [("Terceira", ["ctrl-c"])])
    conferir("driver: Ctrl-C chega ao programa (ele sai 130)", corrida["codigo"] == 130)
    corrida = rodar_seletor(tmp, [("Primeira", [("ir", "nao existe")])])
    conferir("driver: a opção que a tela não tem é erro, e o filho é fechado",
             (corrida["erro"] or "").startswith("a tela") and corrida["codigo"] < 0)
    corrida = rodar_seletor(tmp, [("Primeira", ["tecla-que-nao-existe"])])
    conferir("driver: a tecla sem nome é erro", (corrida["erro"] or "").startswith("tecla desconhecida"))

    corrida = driver.rodar(["sleep", "30"], dict(os.environ), tmp, None, prazo=0.4)
    conferir("driver: o comando que não acaba no prazo marca travou e é fechado",
             corrida["travou"] and corrida["codigo"] < 0)

    provar_o_fim(tmp)

    quadro = "\u25c6  Titulo\n\u2502    um\n\u2502  \u276f dois\n\u2502    tres\n"
    conferir("driver: opcoes() acha a opção do cursor", driver.opcoes(quadro) == [
        (False, "um"), (True, "dois"), (False, "tres")])

    # ------------------------------------------------------------ 2. a medida
    termos = medir.carregar_termos()

    def achados(texto):
        return [t["termos"] for t in medir.termos_soltos(texto, termos)]

    conferir("termo solto é contado", achados("Cada etapa leva um minuto.") == [["etapa"]])
    conferir("termo entre parênteses não é contado",
             achados("Escolha onde fica o ambiente (etapa maquina).") == [])
    conferir("termo no comando copiável não é contado",
             achados("Rode `npx @bsdesenv/prumo instalar --etapa trava` para ligar.") == [] and
             achados("  npx @bsdesenv/prumo instalar --etapa trava") == [] and
             achados("Para ligar: npx @bsdesenv/prumo instalar --etapa trava") == [])
    conferir("o parêntese que abre numa linha e fecha na outra vale para as duas",
             achados("O repositório do ambiente (o nome interno\nque o código usa é sobreposto).") == [])
    conferir("o ID só vale em maiúsculas", achados("Passe o ID do modelo.") == [["ID"]] and
             achados("Passe o id do modelo.") == [])
    conferir("a linha repetida conta uma vez", len(medir.termos_soltos(
        "Cada etapa dura pouco.\nCada etapa dura pouco.", termos)) == 1)
    conferir("a expressão de várias palavras é achada, com espaços de qualquer largura",
             achados("Enviar é saída  de dado.") == [["saída de dado"]])

    palavras = lambda n: " ".join("palavra" for _ in range(n))  # noqa: E731
    conferir("frase de 25 palavras não é contada", medir.frases_longas(palavras(25) + ".") == [])
    conferir("frase de 26 palavras é contada", medir.frases_longas(palavras(26) + ".") == [palavras(26) + "."])
    conferir("a frase que passa de uma linha para a outra é juntada",
             len(medir.frases_longas(palavras(13) + "\n" + palavras(13).replace("palavra", "outra", 1).lower() + ".")) == 1)
    conferir("duas frases curtas na mesma linha não somam",
             medir.frases_longas(palavras(15) + ". " + palavras(15) + ".") == [])
    conferir("linha de comando não é frase", medir.frases_longas("npx " + palavras(30)) == [])
    conferir("a ajuda fica fora das frases de mais de 25 palavras",
             medir.analisar((palavras(26) + ".").encode("utf-8"), ajuda=True, termos=termos)["frases_longas"] == [] and
             len(medir.analisar((palavras(26) + ".").encode("utf-8"), termos=termos)["frases_longas"]) == 1)

    ajuda_ingles = "usage: prumo instalar [-h]\noptions:\n  -h, --help  show this help message and exit\nuso: prumo"
    conferir("as linhas em inglês da ajuda são achadas", len(medir.linhas_em_ingles(ajuda_ingles)) == 3)

    fim = ("\u25c7  Instalado em 0,8 s  243 arquivos\n\u2502  O agente termina lendo o seu projeto:\n\u2502\n"
           "\u2502  Falta voc\u00ea\n\u2502  1. Guardar no git:\n\u2502       git add .gitignore\n\u2502\n"
           "o  Abra o Claude Code nesta pasta e cole:\n   Continue a instala\u00e7\u00e3o\n")
    conferir("o Falta você vai do título até o aviso de abrir o assistente",
             medir.falta_voce(fim) == ["Falta voc\u00ea", "1. Guardar no git:", "git add .gitignore"])
    conferir("sem o bloco, o Falta você é vazio", medir.falta_voce("nada aqui") == [])

    saida_pipe = ("! 3 pend\u00eancia(s) para o agente\n| 1. agente  .claude/precos.json |\n"
                  "| 2. m\u00f3dulo  decida o extra custo |\n| 3. agente  spec/produto.md |\n")
    pend = medir.pendencias(saida_pipe)
    conferir("as pendências: total, itens e categorias", pend["total"] == 3 and len(pend["itens"]) == 3 and
             pend["por_categoria"] == {"agente": 2, "m\u00f3dulo": 1})
    conferir("sem a contagem, o total é None e não há itens",
             medir.pendencias("1. agente  x") == {"total": None, "por_categoria": {}, "itens": []})
    conferir("as pendências em dois grupos: o total soma os dois",
             medir.pendencias("! 1 pendência(s) para o agente:\n1. agente  x\n! 2 pendência(s) para o dev:\n"
                              "1. git  y\n2. git  z")["total"] == 3)

    conferir("dois fins iguais: sem diferença", medir.comparar(["a", "b"], ["a", "b"]) == [])
    diferenca = medir.comparar(["a", "5 m\u00f3dulos"], ["a", "6 m\u00f3dulos"])
    conferir("dois fins diferentes: o diff traz a linha de cada lado",
             "-5 m\u00f3dulos" in diferenca and "+6 m\u00f3dulos" in diferenca)
    conferir("a normalização tira a pasta, o tempo e o código do ambiente", medir.normalizar(
        ["em /x/proj em 0,8 s no proj-0123abcd e em -x-proj"], ["/x/proj"]) == ["em <pasta> em <t> s no proj-<id> e em <pasta>"])

    ids_do_plano = ["A1", "A2", "A3", "A4", "B1", "B2", "B3", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]
    conferir("os cenários do plano existem, e C5 a C8 são ajuda",
             all(i in medir.CENARIOS for i in ids_do_plano) and
             all(medir.CENARIOS[i].get("ajuda") for i in ("C3", "C4", "C5", "C6", "C7", "C8")))
    conferir("os três pares do mesmo fim existem", medir.PARES == (("A1", "B1"), ("A3", "B4"), ("A5", "B5")))
    conferir("todo par aponta cenários que existem", all(a in medir.CENARIOS and b in medir.CENARIOS
                                                           for a, b in medir.PARES))

    for conjunto, tem_claude, tem_opencode in (("claude", True, False), ("opencode", False, True),
                                               ("ambos", True, True)):
        with medir.corrida_nova(conjunto) as (base, repo, env):
            existe = lambda chave: os.path.exists(env[chave])  # noqa: E731
            conferir("máquina de prova %s: binários falsos certos, HOME e repositório dentro da pasta nova" % conjunto,
                     existe("PRUMO_CLAUDE") == tem_claude and existe("PRUMO_OPENCODE") == tem_opencode and
                     env["HOME"].startswith(base) and repo.startswith(base))
            commits = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=repo, env=env,
                                     stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
            conferir("máquina de prova %s: o repositório tem um commit" % conjunto, commits == "1")
            pasta_usada = base
        conferir("máquina de prova %s: a pasta some no fim" % conjunto, not os.path.exists(pasta_usada))
    with medir.corrida_nova("ambos") as (um, _, _):
        with medir.corrida_nova("ambos") as (dois, _, _):
            conferir("cada corrida tem a sua pasta", um != dois)

    # ------------------------------------------------------------ 3. o termos.txt
    lista = [termo for termo, _ in termos]
    da_d8 = ["sobreposto", "kit.json", "etapa", "opcional", "harness", "hooksPath", "_fontes", "_IAdoc", "ponte",
             "mescla", "docblock", "precos.json", "modelo-pendente", "opcional-pendente",
             "hooks-path", "ID", "GRUPO", "HARNESS", "saída de dado", "consentimento",
             "varredura", "instância", "roteiro"]
    faltam = [t for t in da_d8 if t not in lista]
    conferir("o termos.txt traz a lista da D8%s" % (": faltam %s" % faltam if faltam else ""), not faltam)
    conferir("o termos.txt não repete termo", len(lista) == len(set(lista)))

    # ------------------------------------------------------------ 4. os cenários, de ponta a ponta
    kit = "node " + os.path.join(ORIGEM, "bin", "prumo.mjs")
    for ident in ("C3", "A1"):
        d = medir.medir_cenario(ident, kit, "ambos", termos)
        conferir("neste kit, %s roda até o fim, sem travar e com saída" % ident,
             d["codigo"] == 0 and not d["travou"] and d["erro"] is None and d["fim"])
    cli = subprocess.run([sys.executable, os.path.join(PASTA, "medir.py"), "--cenario", "C3"],
                         cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    conferir("o medir.py de linha de comando imprime o cenário e sai 0",
             cli.returncode == 0 and "== C3" in cli.stdout and "linhas em inglês na ajuda" in cli.stdout)
    cli = subprocess.run([sys.executable, os.path.join(PASTA, "medir.py"), "--cenario", "Z9"],
                         cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    conferir("cenário desconhecido sai 2 e lista os que existem", cli.returncode == 2 and "A1" in cli.stdout)

    pasta_antes = os.path.join(tmp, "antes")
    os.makedirs(pasta_antes)
    if not arvore_antes(pasta_antes):
        conferir("a árvore do %s existe nesta cópia do repositório (git fetch --unshallow)" % ANTES, False)
    else:
        antes = "node " + os.path.join(pasta_antes, "bin", "prumo.mjs")
        completa = os.environ.get("PRUMO_AUDITORIA_COMPLETA") == "1"
        ids = list(medir.CENARIOS) if completa else ["A1", "B1", "B2", "C4"]
        res = medir.medir(antes, "ambos", ids)
        c = res["cenarios"]
        conferir("ANTES: os cenários acabam sem travar nem erro",
                 all(not d["travou"] and d["erro"] is None for d in c.values()))
        conferir("ANTES: o A1 (Recomendado) tem 6 telas de pergunta", len(c["A1"]["telas"]) == 6)
        conferir("ANTES: o C4 (instalar --help) tem 3 linhas em inglês", len(c["C4"]["ingles"]) == 3)
        conferir("ANTES: o B1 lista as 36 pendências", c["B1"]["pendencias"]["total"] == 36 and
                 len(c["B1"]["pendencias"]["itens"]) == 36)
        conferir("ANTES: o B2 com o Claude Code só lista as 26, sem a categoria do OpenCode",
                 c["B2"]["pendencias"]["total"] == 26 and "opencode" not in c["B2"]["pendencias"]["por_categoria"])
        conferir("ANTES: o C4 tem linha com termo sem explicação (kit.json, etapa, opcional, harness)",
                 {"kit.json", "etapa", "opcional", "harness"} <= {t for x in c["C4"]["termos"] for t in x["termos"]})
        conferir("ANTES: o A1 tem o Falta você com o commit do .gitignore",
                 any("git add .gitignore" in linha for linha in c["A1"]["falta_voce"]))
        conferir("ANTES: o par A1 x B1 sai igual", res["pares"].get("A1 x B1") == [])
        d = medir.medir_cenario("B2", antes, "opencode", termos)
        conferir("ANTES: o B2 só com o OpenCode lista as 25, com a categoria do OpenCode",
                 d["comando"].endswith("--runtimes opencode") and d["pendencias"]["total"] == 25 and
                 "opencode" in d["pendencias"]["por_categoria"])
        impresso = io.StringIO()
        with contextlib.redirect_stdout(impresso):
            medir.imprimir(res)
        saida = impresso.getvalue()
        conferir("a saída traz as telas, o par igual e as pendências do B1",
                 "telas de pergunta (6)" in saida and "== par A1 x B1: igual" in saida and
                 "pendências: 36" in saida)
        if completa:
            conferir("ANTES: A2 a A5 têm 10 telas cada",
                     all(len(c[i]["telas"]) == 10 for i in ("A2", "A3", "A4", "A5")))
            conferir("ANTES: o B3 lista as 38 pendências", c["B3"]["pendencias"]["total"] == 38)
            conferir("ANTES: os pares A3 x B4 e A5 x B5 saem iguais",
                     res["pares"].get("A3 x B4") == [] and res["pares"].get("A5 x B5") == [])
            conferir("ANTES: C5 a C8 acabam e o C5 a C7 trazem linha em inglês",
                     all(len(c[i]["ingles"]) > 0 for i in ("C5", "C6", "C7")))
            conferir("ANTES: o C1 e o C2 rodam sobre um ambiente à parte já instalado",
                     c["C1"]["erro"] is None and c["C2"]["erro"] is None)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d prova(s), %d falha(s)" % (total[0], len(falhas)))
sys.exit(1 if falhas else 0)
