#!/usr/bin/env python3
"""Um comando por vez, os mesmos bytes nos dois lados, o link entre dois arquivos do ambiente e o que a chegada faz
com o que mudou enquanto ela gravava.

A mesa é a de ambiente-dois-devs.test.py.
"""
import fcntl
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

_spec = importlib.util.spec_from_file_location(
    "dois_devs", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
KIT, PRODUTO, ESTADO, PLANO, TEXTO = D.KIT, D.PRODUTO, D.ESTADO, D.PLANO, D.TEXTO
Mesa, Dev, conferir, rodar = D.Mesa, D.Dev, D.conferir, D.rodar

KIT_JSON = "spec/_fontes/kit.json"
ESPERANDO = "Outro comando do ambiente está terminando nesta pasta. Esperando..."
OCUPADO = "Tente de novo daqui a pouco"


def remendado(dev, remendo, *args):
    """O ambiente.py com um remendo, para pôr o outro lado na hora certa."""
    codigo = ("import builtins, os, subprocess, sys; sys.path.insert(0, %r); import ambiente\n"
              "from instalador.ambiente import junta as J, vez as V\n"
              "%s\nsys.exit(ambiente.main(%r))\n") % (KIT, remendo, list(args))
    return rodar([sys.executable, "-c", codigo], dev.projeto, dev.env)


def bytes_de(dev, rel):
    with open(os.path.join(dev.projeto, rel), "rb") as f:
        return f.read()


def no_historico(dev, rel):
    """O blob do HEAD, sem conversão nenhuma."""
    destino = os.path.join(dev.mesa.raiz, "blob")
    rodar(["sh", "-c", 'git --git-dir "$0" cat-file blob "HEAD:$1" > "$2"', dev.gitdir(), rel, destino],
          dev.projeto, dev.env)
    with open(destino, "rb") as f:
        return f.read()


def cru(dev, *args):
    """O git direto no ambiente, sem os ganchos: o que não passa pelo comando."""
    return dev.sob("-c", "core.hooksPath=" + os.devnull, *args)


def caso_escrito_enquanto_grava(tmp):
    mesa = Mesa(tmp, "durante")
    ana, beto = mesa.devs
    beto.escrever(ESTADO, "estado do beto\n")
    beto.escrever(PLANO, "plano do beto\n")
    beto.escrever("spec/novo.md", "novo do beto\n")
    beto.apagar(PRODUTO)
    beto.amb("salvar")
    beto.amb("enviar")
    escritos = {ESTADO: "estado da ana\n", "spec/novo.md": "novo da ana\n", PRODUTO: "produto da ana\n"}
    remendo = ("anotar, feito = J._anotar, []\n"
               "def escreve(*a):\n"
               "    anotar(*a)\n"
               "    if not feito:\n"
               "        feito.append(1)\n"
               "        for rel, texto in %r.items():\n"
               "            open(rel, 'w').write(texto)\n"
               "J._anotar = escreve") % escritos
    antes = ana.head()
    rc, saida = remendado(ana, remendo, "receber")
    conferir("o que a pessoa escreve enquanto a chegada grava fica, e a junção espera",
             rc == 3 and all(ana.ler(r) == t for r, t in escritos.items()) and ana.ler(PLANO) == "plano do beto\n"
             and ana.head() == antes and all(r + ": mudou enquanto" in saida for r in escritos), saida)
    pasta = os.path.join(ana.gitdir(), "prumo", "do-servidor", mesa.topo()[:12])
    copias = {r: open(os.path.join(pasta, r)).read() for r in (ESTADO, "spec/novo.md")}
    conferir("e a versão que chegava fica ao lado; a apagada no servidor é dita",
             copias == {ESTADO: "estado do beto\n", "spec/novo.md": "novo do beto\n"}
             and PRODUTO + ": mudou enquanto o que chegava era gravado; ficou como você deixou; no servidor ele foi "
             "apagado" in saida, saida + str(copias))
    rc, saida = ana.amb("salvar")
    conferir("o salvar fecha a junção com o que a pessoa deixou",
             rc == 0 and all(no_historico(ana, r) == t.encode() for r, t in escritos.items()), saida)


def segurar(dev):
    """Toma a vez como outro comando tomaria; quem chamou fecha o arquivo para soltar."""
    return segurar_em(dev.gitdir())


def segurar_em(gitdir):
    caminho = os.path.join(gitdir, "prumo", "vez")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    arquivo = open(caminho, "a")
    fcntl.flock(arquivo, fcntl.LOCK_EX)
    return arquivo


def caso_ctrl_c(tmp):
    """Ctrl+C num comando do ambiente: uma frase e 130, também pelo `prumo`, em que o node espera o motor."""
    mesa = Mesa(tmp, "ctrl-c", ("ana",))
    ana = mesa.devs[0]
    arquivo = segurar(ana)  # com a vez tomada, o receber fica parado na espera
    for nome, comando in (("ambiente.py", [sys.executable, os.path.join(KIT, "ambiente.py")]),
                          ("prumo ambiente", [shutil.which("node"), os.path.join(KIT, "bin", "prumo.mjs"), "ambiente"])):
        p = subprocess.Popen([*comando, "receber"], cwd=ana.projeto, env=ana.env, start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        antes = p.stdout.readline()
        os.killpg(p.pid, signal.SIGINT)
        saida = antes + p.communicate(timeout=60)[0]
        conferir("%s: Ctrl+C sai 130 com uma frase, sem o erro do Python" % nome,
                 ESPERANDO in antes and p.returncode == 130 and "interrompido (Ctrl+C)" in saida
                 and "ambiente" in saida and "estado`" in saida and "Traceback" not in saida,
                 "%s %s" % (p.returncode, saida))
    arquivo.close()


def caso_clonar_segura_a_vez(tmp):
    """O clonar também pega a vez: o assistente roda o receber sozinho."""
    mesa = Mesa(tmp, "clonar-vez", ("ana",))
    caio = Dev(mesa, "caio")
    pressa = "V.AVISA_APOS, V.DESISTE_APOS = 0.2, 0.6"
    receber = ("import sys; sys.path.insert(0, %r); import ambiente\n"
               "from instalador.ambiente import vez as V\n%s\nsys.exit(ambiente.main(['receber']))") % (KIT, pressa)
    no_meio = ("from instalador.ambiente import clonar as K\n"
               "original = K.aplicar_no_projeto\n"
               "def com_um_receber(*a):\n"
               "    r = subprocess.run([sys.executable, '-c', %r], capture_output=True, text=True)\n"
               "    print('NO MEIO', r.returncode, r.stdout)\n"
               "    return original(*a)\n"
               "K.aplicar_no_projeto = com_um_receber") % receber
    rc, saida = remendado(caio, no_meio, "clonar", mesa.srv)
    conferir("um receber no meio do clonar espera a vez e não mexe em nada",
             rc == 0 and "NO MEIO 1" in saida and ESPERANDO in saida and OCUPADO in saida, saida)
    gitdir = caio.gitdir()
    pasta, nome = os.path.split(gitdir)
    caio.git("config", "--local", "--unset", "prumo.ambiente")  # o que sobra: o repositório desligado
    arquivo = segurar_em(gitdir)
    rc, saida = remendado(caio, pressa, "clonar", mesa.srv)
    conferir("o clonar não renomeia o repositório que outro comando está trazendo",
             rc == 1 and OCUPADO in saida and os.listdir(pasta) == [nome], saida)
    arquivo.close()
    ligou = ("import contextlib\n"
             "from instalador.ambiente import clonar as K\n"
             "original = K.vez\n"
             "@contextlib.contextmanager\n"
             "def o_outro_terminou(gitdir, projeto):\n"
             "    with original(gitdir, projeto) as esperou:\n"
             "        subprocess.run(['git', '-C', projeto, 'config', '--local', 'prumo.ambiente', gitdir])\n"
             "        yield esperou\n"
             "K.vez = o_outro_terminou")
    rc, saida = remendado(caio, ligou, "clonar", mesa.srv)
    conferir("o outro ligou enquanto se esperava: recusa, sem renomear o ambiente dele",
             rc == 1 and "já tem o repositório do ambiente ligado" in saida and os.listdir(pasta) == [nome], saida)


def caso_uma_vez(tmp):
    mesa = Mesa(tmp, "vez", ("ana",))
    ana = mesa.devs[0]
    ana.escrever(PRODUTO, "novo\n")
    antes, arquivo = ana.head(), segurar(ana)
    pressa = ("V.AVISA_APOS, V.DESISTE_APOS = 0.2, 0.6\n"
              "sys.stdin.isatty = lambda: True; builtins.input = lambda *a: 's'")
    for args in (("salvar",), ("receber",), ("enviar",), ("receber", "--desistir"), ("iniciar",),
                 ("remoto", "git@outro.example:org/a.git")):
        rc, saida = remendado(ana, pressa, *args)
        conferir("%s com a pasta ocupada: espera, avisa e recusa sem mexer" % " ".join(args),
                 rc == 1 and ESPERANDO in saida and OCUPADO in saida and ana.head() == antes
                 and ana.sob("remote", "get-url", "ambiente") == mesa.srv, saida)
    rc, saida = ana.amb("estado")
    conferir("o estado só lê, e não espera", rc == 0 and ESPERANDO not in saida, saida)
    solta = threading.Timer(3, arquivo.close)
    solta.start()
    rc, saida = ana.amb("salvar")
    solta.join()
    conferir("solta a vez, quem esperava segue", rc == 0 and ESPERANDO in saida and ana.head() != antes, saida)
    morto = ("import fcntl, os; f = open(%r, 'a'); fcntl.flock(f, fcntl.LOCK_EX); os._exit(9)"
             % os.path.join(ana.gitdir(), "prumo", "vez"))
    rodar([sys.executable, "-c", morto], ana.projeto, ana.env)
    rc, saida = ana.amb("salvar")
    conferir("processo morto com a vez não deixa trava", rc == 0 and ESPERANDO not in saida, saida)


def caso_salvar_na_fila(tmp):
    """O salvar pedido antes de a junção parar não a fecha: quem o pediu ainda não a viu."""
    mesa = Mesa(tmp, "na-fila")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, "do beto\n")
    remendo = ("anotar, feito = J._anotar, []\n"
               "def escreve(*a):\n"
               "    anotar(*a)\n"
               "    if not feito:\n"
               "        feito.append(1); open(%r, 'w').write('da ana\\n')\n"
               "J._anotar = escreve") % PRODUTO
    remendado(ana, remendo, "receber")
    antes, arquivo = ana.head(), segurar(ana)
    solta = threading.Timer(1, arquivo.close)
    solta.start()
    rc, saida = ana.amb("salvar")
    solta.join()
    conferir("o salvar que esperou na fila mostra a junção e não a fecha",
             rc == 3 and ana.head() == antes and PRODUTO + ": mudou enquanto" in saida, saida)
    rc, saida = ana.amb("salvar")
    conferir("o salvar seguinte fecha", rc == 0 and "junção terminada" in saida and ana.head() != antes, saida)


def caso_dois_comandos(tmp):
    """O enviar do assistente e o salvar da pessoa, ao mesmo tempo, sem remendo."""
    ruins = []
    for i in range(8):
        mesa = Mesa(tmp, "corrida%d" % i)
        ana, beto = mesa.devs
        beto.manda(PRODUTO, TEXTO.replace("primeiro", "do beto"))
        ana.escrever(ESTADO, TEXTO + "da ana\n")
        ana.amb("salvar")
        res = {}

        def pessoa():
            time.sleep(0.08 + 0.03 * i)
            ana.escrever(PRODUTO, ana.ler(PRODUTO).replace("ultimo", "NOVO DA ANA"))
            res["salvar"] = ana.amb("salvar")

        fios = [threading.Thread(target=lambda: res.update(enviar=ana.amb("enviar"))), threading.Thread(target=pessoa)]
        for fio in fios:
            fio.start()
        for fio in fios:
            fio.join()
        for comando in ("receber", "salvar", "enviar"):
            res[comando + "2"] = ana.amb(comando)
        no_disco, no_srv = ana.ler(PRODUTO), mesa.no_servidor("show", "main:" + PRODUTO)
        limpo = not any("Traceback" in s for _, s in res.values())
        inteiro = all(t in no_disco or t in no_srv or t in ana.sob("log", "--all", "-p")
                      for t in ("NOVO DA ANA", "do beto"))
        if not (limpo and inteiro and res["enviar"][0] in (0, 3) and res["salvar"][0] in (0, 3)):
            ruins.append("%d: %r" % (i, res))
    conferir("dois comandos ao mesmo tempo, oito vezes: nada se perde nem quebra", not ruins, "\n".join(ruins)[-900:])

    mesa = Mesa(tmp, "andou")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, "do beto\n")
    ana.escrever(ESTADO, "da ana\n")
    ana.amb("salvar")
    remendo = ("calcular = J.calcular\n"
               "def anda(gitdir, projeto, *a):\n"
               "    r = calcular(gitdir, projeto, *a)\n"
               "    subprocess.run(['git', '--git-dir', gitdir, '--work-tree', projeto, '-c', 'core.hooksPath=/dev/null',"
               " 'commit', '-q', '--allow-empty', '-m', 'por fora'], check=True)\n"
               "    return r\n"
               "J.calcular = anda")
    rc, saida = remendado(ana, remendo, "receber")
    conferir("o ambiente que andou durante o cálculo não recebe a junção velha",
             rc == 1 and "o ambiente mudou enquanto" in saida and ana.ler(PRODUTO) == TEXTO, saida)


def caso_byte_a_byte(tmp):
    mesa = Mesa(tmp, "bytes")
    ana, beto = mesa.devs
    rastro = os.path.join(mesa.raiz, "rastro")
    for dev in mesa.devs:
        dev.configurar("[core]\n autocrlf = true\n[filter \"grita\"]\n clean = echo rodou >>%s && tr a-z A-Z\n"
                       " smudge = echo rodou >>%s && cat\n" % (rastro, rastro))
        dev.escrever(".gitattributes", "* text=auto eol=crlf\n*.md filter=grita\n")
    textos = {PRODUTO: "com crlf\r\nduas\r\n", ESTADO: "com lf\nduas\n", PLANO: "misto\r\nb\n"}
    for rel, texto in textos.items():
        ana.escrever(rel, texto)
    rc, saida = ana.amb("salvar")
    conferir("o ambiente guarda os bytes do disco, apesar do .gitattributes, do autocrlf e do filtro",
             rc == 0 and all(no_historico(ana, r) == t.encode() for r, t in textos.items()), saida)
    rc, saida = ana.amb("estado")
    ana.amb("enviar")
    rc, saida = beto.amb("receber")
    conferir("e o outro dev recebe os mesmos bytes, sem nada por salvar",
             rc == 0 and all(bytes_de(beto, r) == t.encode() for r, t in textos.items())
             and "nada novo" in beto.amb("salvar")[1], saida)
    conferir("o filtro da pessoa não roda, nem no que falta salvar", not os.path.exists(rastro), saida)

    mesa = Mesa(tmp, "antigo", ("ana",))
    ana = mesa.devs[0]
    ana.configurar("[core]\n autocrlf = true\n")
    os.remove(os.path.join(ana.gitdir(), "info", "attributes"))  # o ambiente de antes deste kit
    ana.escrever(PRODUTO, "um\r\ndois\r\n")
    os.utime(os.path.join(ana.projeto, PRODUTO), (1e9, 1e9))  # hora antiga: o índice não a relê por dúvida
    cru(ana, "add", "-u")
    cru(ana, "commit", "-qm", "de antes")
    assert no_historico(ana, PRODUTO) == b"um\ndois\n"
    rc, saida = ana.amb("salvar")
    conferir("o ambiente antigo, com LF guardado e CRLF no disco: um salvar acerta, e nada muda no disco",
             rc == 0 and "commit feito" in saida and no_historico(ana, PRODUTO) == b"um\r\ndois\r\n"
             and bytes_de(ana, PRODUTO) == b"um\r\ndois\r\n", saida)


def instrucoes_a_parte(ana, agents=None):
    """A Ana põe as instruções no repositório à parte: CLAUDE.md, e o AGENTS.md como link ou arquivo."""
    kit = json.loads(ana.ler(KIT_JSON))
    kit["git"]["destinos"]["instrucoes"] = "aparte"
    ana.escrever(KIT_JSON, json.dumps(kit, indent=1) + "\n")
    ana.escrever("CLAUDE.md", "# regras\n")
    if agents is None:
        os.symlink("CLAUDE.md", os.path.join(ana.projeto, "AGENTS.md"))
    else:
        ana.escrever("AGENTS.md", agents)
    return ana.amb("iniciar")


def caso_lista_cresceu(tmp):
    mesa = Mesa(tmp, "cresceu")
    ana, beto = mesa.devs
    instrucoes_a_parte(ana, "agentes\n")
    ana.amb("enviar")
    exclude = os.path.join(beto.projeto, ".git", "info", "exclude")
    with open(exclude, "w") as f:
        f.write("")  # como numa cópia em que as instruções ainda iam com o código
    rc, saida = beto.amb("receber")
    with open(exclude) as f:
        excluidos = f.read().splitlines()
    conferir("a lista que cresceu do lado de lá chega junto, com o exclude do código",
             rc == 0 and beto.ler("AGENTS.md") == "agentes\n" and "CLAUDE.md" in excluidos, saida)
    beto.escrever("AGENTS.md", "do beto\n")
    rc, saida = beto.amb("salvar")
    conferir("e o que era do grupo novo passa a ser salvo", rc == 0 and "commit feito" in saida, saida)

    mesa = Mesa(tmp, "no-codigo")
    ana, beto = mesa.devs
    beto.escrever("CLAUDE.md", "# antigo, no código\n")
    sem_trava = ("-c", "core.hooksPath=" + os.devnull)  # versionado antes de a trava existir
    beto.git("add", "-f", "CLAUDE.md")
    beto.git(*sem_trava, "commit", "-qm", "instrucoes no codigo")
    assert beto.git("ls-files", "CLAUDE.md") == "CLAUDE.md"
    instrucoes_a_parte(ana, "agentes\n")
    ana.amb("enviar")
    antes = beto.head()
    rc, saida = beto.amb("receber")
    conferir("com o arquivo ainda no git do código, a frase diz para atualizar o código",
             rc == 1 and "  CLAUDE.md" in saida and "git pull" in saida and beto.head() == antes
             and beto.ler("CLAUDE.md") == "# antigo, no código\n", saida)
    beto.git("rm", "-q", "CLAUDE.md")
    beto.git(*sem_trava, "commit", "-qm", "saiu do codigo")
    rc, saida = beto.amb("receber")
    conferir("atualizado o código, recebe", rc == 0 and beto.ler("CLAUDE.md") == "# regras\n", saida)


def e_link(dev, rel="AGENTS.md", alvo="CLAUDE.md"):
    caminho = os.path.join(dev.projeto, rel)
    return os.path.islink(caminho) and os.readlink(caminho) == alvo


def caso_link(tmp):
    mesa = Mesa(tmp, "link")
    ana, beto = mesa.devs
    rc, saida = instrucoes_a_parte(ana)
    rc2, saida2 = ana.amb("enviar")
    conferir("o AGENTS.md como link para o CLAUDE.md é salvo e enviado", rc == 0 and rc2 == 0, saida + saida2)
    rc, saida = beto.amb("receber")
    conferir("o outro dev recebe o link", rc == 0 and e_link(beto) and beto.ler("AGENTS.md") == "# regras\n", saida)
    caio = Dev(mesa, "caio")
    rc, saida = caio.amb("clonar", mesa.srv)
    conferir("e um terceiro clona o link", rc == 0 and e_link(caio), saida)
    conferir("sem nada por salvar em nenhum dos dois",
             "nada novo" in beto.amb("salvar")[1] and "nada novo" in caio.amb("salvar")[1])

    link = os.path.join(ana.projeto, "spec", "atalho")
    os.makedirs(os.path.join(ana.projeto, "spec", "pasta"))
    antes = ana.head()
    for alvo in ("/etc/hostname", "../../fora.md", "../app.py", "pasta", "nao-existe.md", "pasta/../produto.md",
                 os.path.join(ana.projeto, PRODUTO)):
        os.symlink(alvo, link)
        rc, saida = ana.amb("salvar")
        conferir("link para %s: o salvar recusa e diz o que resolve" % alvo.replace(ana.projeto, "<proj>"),
                 rc == 1 and "spec/atalho é um link" in saida and "caminho relativo" in saida and ana.head() == antes,
                 saida)
        os.remove(link)

    os.symlink("../app.py", link)  # quem não passa pelo comando também não põe o link no outro
    cru(ana, "add", "-f", "spec/atalho")
    cru(ana, "commit", "-qm", "por fora")
    cru(ana, "push", "-q", "ambiente", "main")
    rc, saida = beto.amb("receber")
    conferir("o link para fora que veio do servidor não entra",
             rc == 1 and "  spec/atalho" in saida and not os.path.lexists(os.path.join(beto.projeto, "spec/atalho")),
             saida)
    dora = Dev(mesa, "dora")
    rc, saida = dora.amb("clonar", mesa.srv)
    conferir("nem pelo clonar", rc == 1 and "spec/atalho" in saida
             and not os.path.lexists(os.path.join(dora.projeto, "spec/atalho")), saida)


def caso_link_dos_dois_lados(tmp):
    mesa = Mesa(tmp, "link-dois")
    ana, beto = mesa.devs

    def apontar(dev, alvo):
        caminho = os.path.join(dev.projeto, "spec", "atalho.md")
        if os.path.lexists(caminho):
            os.remove(caminho)
        os.symlink(alvo, caminho)
        dev.amb("salvar")

    apontar(ana, "produto.md")
    ana.amb("enviar")
    beto.amb("receber")
    beto.escrever(ESTADO, TEXTO.replace("primeiro", "do beto"))
    apontar(beto, "_fontes/kit.json")
    beto.amb("enviar")
    ana.escrever(ESTADO, TEXTO.replace("primeiro", "da ana"))
    apontar(ana, "estado.md")  # aponta para o arquivo que vai sair marcado
    rc, saida = ana.amb("receber")
    conferir("o link mudado dos dois lados fica o daqui, sem marca e sem ler o que ele aponta",
             rc == 3 and e_link(ana, "spec/atalho.md", "estado.md") and "spec/atalho.md: mudou" in saida
             and "<<<<<<< a sua versão" in ana.ler(ESTADO), saida)


def caso_refeito_no_estado(tmp):
    mesa = Mesa(tmp, "refeito")
    ana, beto = mesa.devs
    base = beto.head()
    beto.manda("spec/cli.md", "cliente\n")
    ana.amb("receber")
    beto.sob("push", "-q", "-f", "ambiente", base + ":main")
    ana.escrever(PRODUTO, "da ana\n")
    ana.amb("salvar")
    frase = ana.amb("receber")[1].split("recusado: ")[1].strip()
    rc, saida = ana.amb("estado")
    passo = saida.split("Próximo passo: ")[1]
    conferir("o estado diz o mesmo que a recusa, e não manda enviar",
             "ALERTA: " + frase in saida and "Servidor com o histórico refeito" in passo and "enviar`" not in passo,
             saida)
    beto.sob("push", "-q", "-f", "ambiente", "main")
    ana.amb("receber")
    rc, saida = ana.amb("estado")
    conferir("o servidor de volta, o alerta sai", "foi refeito" not in saida, saida)


def caso_repositorio_dentro(tmp):
    for nome, com_commit in (("sem-commit", False), ("com-commit", True)):
        mesa = Mesa(tmp, "aninhado-" + nome, ("ana",))
        ana = mesa.devs[0]
        ana.escrever("spec/sub/x.md", "dentro\n")
        ana.escrever(PRODUTO, "novo\n")
        ana.git("init", "-q", "spec/sub")
        if com_commit:
            ana.git("-C", "spec/sub", "add", "-A")
            ana.git("-C", "spec/sub", "commit", "-qm", "x")
        rc, saida = ana.amb("salvar")
        conferir("repositório dentro (%s): fica de fora, com a linha, e o resto é salvo" % nome,
                 rc == 0 and "spec/sub/ tem um git próprio" in saida and "160000" not in ana.sob("ls-files", "-s")
                 and "spec/sub" not in ana.sob("ls-files") and no_historico(ana, PRODUTO) == b"novo\n", saida)
        rc, saida = ana.amb("estado")
        conferir("repositório dentro (%s): o estado diz, sem contar como por salvar" % nome,
                 "spec/sub/ tem um git próprio" in saida and "não foram salvas: 0" in saida, saida)

    mesa = Mesa(tmp, "pasta-arquivo")
    ana, beto = mesa.devs
    beto.manda("spec/n/x.md", "do beto\n")
    ana.escrever("spec/n", "da ana\n")
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    conferir("arquivo num lado e pasta no outro: a recusa diz o que resolve",
             rc == 1 and "Dê outro nome ao seu" in saida and " salvar`" in saida, saida)


def caso_avisos_na_retomada(tmp):
    mesa = Mesa(tmp, "avisos")
    ana, beto = mesa.devs
    beto.escrever(PLANO, "plano do beto\n")
    beto.manda(PRODUTO, None)
    ana.escrever(PRODUTO, "mudado pela ana\n")
    ana.amb("salvar")
    aviso = PRODUTO + ": um lado apagou e o outro mudou"
    remendo = "J._aplicar = lambda *a: os._exit(9)"
    rc, saida = remendado(ana, remendo, "receber")
    rc2, saida = ana.amb("receber")
    conferir("quem retoma depois da parada também vê o aviso", rc == 9 and aviso in saida, saida)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-uma-vez", (
        caso_escrito_enquanto_grava, caso_uma_vez, caso_salvar_na_fila, caso_dois_comandos, caso_byte_a_byte, caso_lista_cresceu,
        caso_link, caso_clonar_segura_a_vez, caso_ctrl_c, caso_link_dos_dois_lados, caso_refeito_no_estado, caso_repositorio_dentro,
        caso_avisos_na_retomada)))
