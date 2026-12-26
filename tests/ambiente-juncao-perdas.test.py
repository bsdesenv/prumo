#!/usr/bin/env python3
"""O que a junção dos dois devs não pode fazer: sumir com o que alguém escreveu, levar ao servidor o que não foi
varrido, parar em traceback ou deixar marca no que um programa lê.

A mesa é a de ambiente-dois-devs.test.py, e o processo morto na escrita é o de ambiente-juncao.test.py.
"""
import importlib.util
import json
import os
import re
import shutil
import sys


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, os.path.join(os.path.dirname(os.path.realpath(__file__)), arquivo))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


J = _carregar("juncao", "ambiente-juncao.test.py")
D, morrer = J.D, J.morrer
KIT, PRODUTO, ESTADO, PLANO, TEXTO, AWS = D.KIT, D.PRODUTO, D.ESTADO, D.PLANO, D.TEXTO, D.AWS
Mesa, conferir, rodar = D.Mesa, D.conferir, D.rodar
sys.path.insert(0, KIT)
from instalador import destinos  # noqa: E402
from instalador.ambiente import junta  # noqa: E402

JSON = '{\n "a": 1,\n "b": 2,\n "c": 3,\n "d": 4,\n "e": 5\n}\n'


def mover(dev, de, para, texto):
    dev.apagar(de)
    dev.escrever(para, texto)


def arvore(dev):
    """{caminho: (bytes, executável)} do que o ambiente tem no disco."""
    saida = {}
    for topo in ("spec", "docs"):
        for pasta, _, arquivos in os.walk(os.path.join(dev.projeto, topo)):
            for nome in arquivos:
                caminho = os.path.join(pasta, nome)
                with open(caminho, "rb") as f:
                    saida[os.path.relpath(caminho, dev.projeto)] = (f.read(), os.access(caminho, os.X_OK))
    return saida


def sem_traceback(rc, saida):
    return rc in (0, 1, 3, 4) and "Traceback" not in saida


def caso_renomeacao(tmp):
    """Renomear conta como apagar e criar: nenhum arquivo que um programa lê leva marca, e nada some."""
    mesa = Mesa(tmp, "nomes")
    ana, beto = mesa.devs
    ana.manda("spec/x.json", JSON)
    beto.amb("receber")
    mover(beto, "spec/x.json", "spec/beto.json", JSON.replace('"d": 4', '"d": 40'))
    beto.amb("salvar")
    beto.amb("enviar")
    mover(ana, "spec/x.json", "spec/ana.json", JSON.replace('"d": 4', '"d": 400'))
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("os dois renomeiam o mesmo arquivo: ficam os dois, em JSON válido, e o servidor não leva marca",
             rc == 0 and json.loads(ana.ler("spec/ana.json"))["d"] == 400
             and json.loads(ana.ler("spec/beto.json"))["d"] == 40 and ana.ler("spec/x.json") is None
             and "<<<<<<<" not in mesa.no_servidor("grep", "-h", "", "main", "--", "spec"), saida)

    beto.amb("receber")
    beto.escrever("spec/ana.json", JSON.replace('"d": 4', '"d": 1111'))
    beto.escrever("spec/beto.json", '{"novo": "do beto"}\n')
    beto.amb("salvar")
    beto.amb("enviar")
    ana.apagar("spec/beto.json")
    mover(ana, "spec/ana.json", "spec/c.json", JSON)
    ana.escrever("spec/ana.json", '{"outro": "da ana"}\n')
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("renomear para um nome que o outro mudou: a sua versão fica inteira, sem marca",
             rc == 3 and json.loads(ana.ler("spec/ana.json")) == {"outro": "da ana"}
             and json.loads(ana.ler("spec/beto.json")) == {"novo": "do beto"}, saida)


def caso_arquivo_e_pasta(tmp):
    mesa = Mesa(tmp, "choque")
    ana, beto = mesa.devs
    beto.manda("spec/d/x.md", "do beto\n")
    ana.escrever("spec/d", "da ana\n")
    ana.amb("salvar")
    meu = ana.head()
    rc, saida = ana.amb("enviar")
    conferir("arquivo num lado e pasta no outro: recusa com o nome, e nada muda",
             rc == 1 and "arquivo num lado e pasta no outro" in saida and "spec/d" in saida
             and ana.ler("spec/d") == "da ana\n" and ana.head() == meu, saida)


def caso_nao_pisa(tmp):
    """O que está no disco onde a chegada cria arquivo, e o git não lista, não é pisado."""
    mesa = Mesa(tmp, "pisa")
    ana, beto = mesa.devs
    ana.escrever("spec/sub/x.md", "só da ana\n")
    ana.git("init", "-q", "spec/sub")
    beto.manda("spec/sub/x.md", "do beto\n")
    rc, saida = ana.amb("receber")
    conferir("arquivo dentro de um repositório aninhado: recusa e não mexe",
             rc == 3 and ana.ler("spec/sub/x.md") == "só da ana\n" and "não mexi em nada" in saida
             and "spec/sub/x.md" in saida, saida)
    conferir("e manda tirar dali, sem mandar salvar o que o salvar não leva",
             "mova ou renomeie" in saida and " salvar`" not in saida, saida)
    os.rename(os.path.join(ana.projeto, "spec", "sub", "x.md"), os.path.join(ana.projeto, "meu-x.md"))
    rc, saida = ana.amb("receber")
    conferir("feito o que a mensagem manda, o receber passa",
             rc == 0 and ana.ler("spec/sub/x.md") == "do beto\n" and ana.ler("meu-x.md") == "só da ana\n", saida)

    pasta = os.path.join(mesa.raiz, "gravar")
    destino = os.path.join(pasta, "a.md")
    junta._gravar(destino, b"um\n", 0o666, True)
    ficou, ligar = [], os.link

    def sem_link(*a):
        raise OSError("disco sem link físico")

    for link in (ligar, sem_link):
        os.link = link
        try:
            junta._gravar(destino, b"dois\n", 0o666, True)
        except OSError:
            with open(destino, "rb") as f:
                ficou.append(f.read() == b"um\n" and os.listdir(pasta) == ["a.md"])
        finally:
            os.link = ligar
    conferir("o arquivo novo é criado sem pisar, com ou sem link físico no disco", ficou == [True, True], str(ficou))

    # o nome que só muda maiúscula, num disco que não distingue: os dois nomes são o mesmo arquivo (aqui, por link)
    cru = os.path.join(mesa.raiz, "caixa")
    velho, novo = os.path.join(cru, "d", "a.md"), os.path.join(cru, "d", "A.md")
    os.makedirs(os.path.dirname(velho))
    open(velho, "w").close()
    saiu = ("100644", "000000", "1" * 40, "0" * 40, "d/a.md")
    entra = ("000000", "100644", "0" * 40, "1" * 40, "d/A.md")
    if not os.path.exists(novo):  # o disco distingue
        open(novo, "w").close()
        conferir("outro arquivo com o nome que chega segura a chegada",
                 junta.no_caminho(cru, [saiu, entra]) == ["d/A.md"])
        os.remove(novo)
        os.link(velho, novo)
    conferir("o próprio arquivo que a chegada renomeia não segura", junta.no_caminho(cru, [saiu, entra]) == [])
    vira = ("000000", "100644", "0" * 40, "1" * 40, "d")
    conferir("pasta que vira arquivo, só com o que sai, não segura",
             junta.no_caminho(cru, [saiu, vira]) == [])
    open(os.path.join(cru, "d", "solto"), "w").close()
    conferir("e segura enquanto tem coisa que não sai", junta.no_caminho(cru, [saiu, vira]) == ["d"])

    shutil.rmtree(os.path.join(ana.projeto, "spec", "sub"))
    maiusculo = PLANO.replace("-x.md", "-X.md")
    beto.sob("mv", PLANO, maiusculo)
    beto.amb("salvar")
    beto.amb("enviar")
    rc, saida = ana.amb("receber")
    conferir("mudar só a maiúscula do nome chega, em qualquer disco", rc == 0 and ana.ler(maiusculo) == TEXTO, saida)


def morrer_em(dev, nome, *args):
    """Roda o ambiente.py matando o processo na entrada de J.<nome>."""
    codigo = ("import os, sys; sys.path.insert(0, %r); import ambiente\n"
              "from instalador.ambiente import junta as J\n"
              "J.%s = lambda *a, **k: os._exit(9)\n"
              "ambiente.main(%r)\n") % (KIT, nome, list(args))
    return rodar([sys.executable, "-c", codigo], dev.projeto, dev.env)


def morrer_no_passo(dev, passo, *args):
    """Mata o processo depois do passo de número `passo`, contando git, gravação e remoção."""
    codigo = ("import os, sys; sys.path.insert(0, %r); import ambiente\n"
              "from instalador.ambiente import junta as J\n"
              "n = [%d]\n"
              "def corta(f):\n"
              "    def g(*a, **k):\n"
              "        r = f(*a, **k); n[0] -= 1\n"
              "        if not n[0]: os._exit(9)\n"
              "        return r\n"
              "    return g\n"
              "for nome in ('_git', '_gravar', '_apagar'): setattr(J, nome, corta(getattr(J, nome)))\n"
              "sys.exit(ambiente.main(%r))\n") % (KIT, passo, list(args))
    return rodar([sys.executable, "-c", codigo], dev.projeto, dev.env)


def caso_parada_sem_explicar(tmp):
    """Terminar o que parou não fecha a junção no mesmo comando: a pessoa fica sabendo antes."""
    for onde in ("_levar", "explicar"):
        mesa = Mesa(tmp, "calado" + onde)
        ana, beto = mesa.devs
        ana.manda("spec/x.json", JSON)
        beto.amb("receber")
        beto.manda("spec/x.json", JSON.replace('"d": 4', '"d": 40'))
        ana.escrever("spec/x.json", JSON.replace('"d": 4', '"d": 400'))
        ana.amb("salvar")
        meu = ana.head()
        rc, _ = morrer_em(ana, onde, "enviar")
        rc2, saida = ana.amb("salvar")
        conferir("morta em %s: o salvar seguinte explica e para" % onde,
                 rc == 9 and rc2 == 3 and ana.head() == meu and "spec/x.json: mudou nos dois lados" in saida
                 and "a do servidor está em" in saida, saida)
        rc, saida = ana.amb("salvar")
        conferir("morta em %s: e o outro salvar conclui" % onde, rc == 0 and "junção terminada" in saida, saida)

    mesa = Mesa(tmp, "calado-avanco")
    ana, beto = mesa.devs
    beto.escrever(ESTADO, "estado do beto\n")
    beto.manda(PLANO, "plano do beto\n")
    morrer(ana, 1, "receber")
    ana.escrever(ESTADO, "mexi depois de morrer\n")
    rc, saida = ana.amb("salvar")
    conferir("avanço com arquivo mexido depois da parada: o salvar diz e não salva por cima",
             rc == 3 and "ficou como você deixou" in saida and "a versão que chegava está em" in saida
             and ana.head() != mesa.topo() and ana.ler(ESTADO) == "mexi depois de morrer\n", saida)
    rc, saida = ana.amb("salvar")
    conferir("e o salvar seguinte fecha com o que a pessoa deixou",
             rc == 0 and ana.sob("show", "HEAD:" + ESTADO) == "mexi depois de morrer", saida)


def caso_desistir_nao_grava_por_cima(tmp):
    mesa = Mesa(tmp, "guardado")
    ana, beto = mesa.devs
    beto.escrever(ESTADO, TEXTO + "do beto\n")
    beto.manda(PRODUTO, TEXTO.replace("primeiro", "beto"))
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "ana"))
    ana.amb("salvar")
    ana.amb("receber")
    ana.escrever(PRODUTO, "primeira resolução\n")
    ana.escrever(ESTADO, "meu estado\n")
    rc, _ = morrer(ana, 1, "receber", "--desistir")
    ana.escrever(PRODUTO, "segundo texto\n")
    rc2, saida = ana.amb("salvar")
    guardados = []
    for pasta, _, arquivos in os.walk(os.path.join(ana.gitdir(), "prumo", "desistido")):
        for nome in arquivos:
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                guardados.append((os.path.join(pasta, nome), f.read()))
    conferir("desistir interrompido e mais escrita: os três textos continuam guardados",
             rc == 9 and {t for _, t in guardados} == {"primeira resolução\n", "meu estado\n", "segundo texto\n"},
             str(guardados) + saida)
    conferir("e o comando que termina de desistir lista os três arquivos e para",
             rc2 == 3 and "Terminei de desistir" in saida and all(c in saida for c, _ in guardados), saida)


def caso_pasta_e_arquivo(tmp):
    """Pasta que vira arquivo, e o contrário: morta em cada passo, o desistir volta ao que era, sem traceback."""
    mesa = Mesa(tmp, "troca-tipo")
    ana, beto = mesa.devs
    ana.escrever("spec/dir/f.md", "1\n")
    ana.manda("spec/arq", "x\n")
    beto.amb("receber")
    # o conteúdo vai junto: é troca de nome, e o salvar a leva num passo só
    os.remove(os.path.join(beto.projeto, "spec", "dir", "f.md"))
    os.rmdir(os.path.join(beto.projeto, "spec", "dir"))
    beto.escrever("spec/dir", "1\n")
    os.remove(os.path.join(beto.projeto, "spec", "arq"))
    beto.escrever("spec/arq/n.md", "x\n")
    beto.escrever(PRODUTO, TEXTO.replace("primeiro", "beto"))
    rc, saida = beto.amb("salvar")
    conferir("salvar de pasta que virou arquivo, e o contrário, vai de primeira",
             rc == 0 and sorted(beto.sob("ls-files", "--", "spec/dir", "spec/arq").split())
             == ["spec/arq/n.md", "spec/dir"], saida)
    beto.amb("enviar")
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "ana"))
    ana.amb("salvar")
    antes, meu, gitdir = arvore(ana), ana.head(), ana.gitdir()
    copia = os.path.join(mesa.raiz, "copia")
    shutil.copytree(ana.projeto, copia + "-projeto", symlinks=True)
    shutil.copytree(gitdir, copia + "-git")
    passo, ruins = 0, []
    while True:
        passo += 1
        for origem, alvo in ((copia + "-projeto", ana.projeto), (copia + "-git", gitdir)):
            shutil.rmtree(alvo)
            shutil.copytree(origem, alvo, symlinks=True)
        if morrer_no_passo(ana, passo, "receber")[0] != 9:
            break
        rc, saida = ana.amb("receber", "--desistir")
        if not sem_traceback(rc, saida) or (ana.head() == meu and arvore(ana) != antes):
            ruins.append((passo, rc, saida[-300:]))
    conferir("morta em cada um dos %d passos: desistir volta, sem travar" % (passo - 1),
             passo > 10 and not ruins, str(ruins[:3]))

    ana.amb("receber", "--desistir")
    ana.amb("receber")
    ana.escrever("spec/arq/meu.md", "escrito depois\n")
    rc, saida = ana.amb("receber", "--desistir")
    rc2, outra = ana.amb("salvar")
    conferir("coisa da pessoa no lugar de um arquivo que volta: recusa com o nome, sem traceback",
             rc == rc2 == 1 and "tire de lá" in saida and "spec/arq" in saida and sem_traceback(rc2, outra)
             and ana.ler("spec/arq/meu.md") == "escrito depois\n", saida + outra)
    os.remove(os.path.join(ana.projeto, "spec", "arq", "meu.md"))
    rc, saida = ana.amb("receber", "--desistir")
    conferir("tirada a coisa, desiste", rc == 0 and arvore(ana) == antes, saida)


def caso_segredo_com_pai_binario(tmp):
    mesa = Mesa(tmp, "utf16")
    ana, beto = mesa.devs
    nota = "spec/n.txt"
    beto.manda(nota, "texto do beto\n")
    with open(os.path.join(ana.projeto, nota), "w", encoding="utf-16") as f:
        f.write("texto da ana\n")
    ana.amb("salvar")
    ana.amb("receber")
    ana.escrever(nota, "texto da ana\ntexto do beto\nchave " + AWS + "\n")
    ana.amb("salvar")
    antes = mesa.topo()
    rc, saida = ana.amb("enviar")
    conferir("segredo na resolução com um pai em UTF-16: barrado no commit de junção",
             rc == 1 and ana.head()[:12] + " " + nota + ":3" in saida and mesa.topo() == antes, saida)


def caso_config_nao_muda_a_juncao(tmp):
    """Nem a config da máquina nem o atributo que vem do servidor entram no cálculo."""
    mesa = Mesa(tmp, "atributos")
    ana, beto = mesa.devs
    rastro = os.path.join(mesa.raiz, "rodou")
    beto.escrever("spec/.gitattributes", "*.md filter=meu eol=crlf\nproduto.md merge=xyz\nestado.md merge=union\n")
    beto.amb("salvar")
    beto.amb("enviar")
    ana.amb("receber")  # o atributo já está aqui quando os dois mudam o mesmo arquivo
    beto.escrever(ESTADO, TEXTO.replace("primeiro", "do beto"))
    beto.manda(PRODUTO, TEXTO.replace("primeiro", "BETO MUDOU"))
    ana.escrever(PRODUTO, TEXTO.replace("ultimo", "ana mudou"))
    ana.escrever(ESTADO, TEXTO.replace("primeiro", "da ana"))
    ana.amb("salvar")
    toca = 'driver = "echo %s >> ' + rastro + '; exit 0"'
    ana.configurar('[merge]\n default = meu\n[merge "meu"]\n %s\n[merge "xyz"]\n %s\n' % (toca % "a", toca % "b")
                   + '[filter "meu"]\n clean = "ps -o args= -p $PPID >> %s; cat"\n smudge = "echo smudge >> %s; cat"\n'
                   ' required = true\n[core]\n fsmonitor = "echo monitor >> %s; false"\n' % (rastro, rastro, rastro))
    rc, saida = ana.amb("receber")
    rodou = []
    if os.path.exists(rastro):
        with open(rastro) as f:
            # o ls-files que procura o que falta salvar é o git de sempre, com o filtro da pessoa
            rodou = [linha for linha in f.read().splitlines() if " ls-files " not in linha]
    conferir("driver, filtro e monitor da pessoa não rodam na junção nem na chegada", not rodou, "\n".join(rodou))
    conferir("a mudança do outro dev entra, sem CRLF",
             "BETO MUDOU" in ana.ler(PRODUTO) and "ana mudou" in ana.ler(PRODUTO) and "\r" not in ana.ler(PRODUTO),
             saida + ana.ler(PRODUTO))
    conferir("e o merge=union do servidor não junta calado o mesmo trecho",
             rc == 3 and "<<<<<<< a sua versão" in ana.ler(ESTADO) and "\r" not in ana.ler(ESTADO), saida + ana.ler(ESTADO))


def caso_nome_do_servidor(tmp):
    """Cada máquina chama o servidor como quiser: nem alerta, nem o kit.json de todos regravado."""
    mesa = Mesa(tmp, "apelido", ("ana",))
    ana = mesa.devs[0]

    def remoto(url):
        codigo = ("import builtins, sys; sys.path.insert(0, %r); import ambiente\n"
                  "sys.stdin.isatty = lambda: True; builtins.input = lambda *a: 's'\n"
                  "sys.exit(ambiente.main(['remoto', %r]))\n") % (KIT, url)
        return rodar([sys.executable, "-c", codigo], ana.projeto, ana.env)

    remoto("git@servidor.example:org/ambiente.git")
    kit, head = ana.ler("spec/_fontes/kit.json"), ana.head()
    rc, saida = remoto("git@apelido:org/ambiente.git")
    conferir("o remoto é um ato da pessoa: o kit.json passa a dizer o nome novo, num commit",
             rc == 0 and "enviado a servidor.example" in kit and "enviado a apelido" in ana.ler("spec/_fontes/kit.json")
             and ana.head() != head, saida)
    rc, saida = ana.amb("estado")
    conferir("e o estado não alerta o resumo", "git.resumo" not in saida, saida)
    dados = json.loads(kit)
    dados["git"]["resumo"] = destinos.resumo(dados["git"]["destinos"], destinos.GRUPOS_PADRAO, None)
    ana.escrever("spec/_fontes/kit.json", json.dumps(dados))
    rc, saida = ana.amb("estado")
    conferir("resumo sem remoto com servidor ligado continua em alerta", "ALERTA: o git.resumo" in saida, saida)


def caso_historico_refeito(tmp):
    mesa = Mesa(tmp, "refeito")
    ana, beto = mesa.devs
    base = beto.head()
    beto.manda("spec/cli.md", "cliente\n")
    ana.amb("receber")
    beto.apagar("spec/cli.md")
    beto.sob("reset", "-q", base)
    beto.sob("push", "-q", "-f", "ambiente", "main")
    ana.escrever(PRODUTO, "da ana\n")
    ana.amb("salvar")
    antes, meu, servidor = ana.conteudo(), ana.head(), mesa.topo()
    for comando in ("receber", "enviar", "receber"):
        rc, saida = ana.amb(comando)
        conferir("servidor refeito por fora: o %s recusa, e nada muda" % comando,
                 rc == 1 and "refeito por fora" in saida and ana.conteudo() == antes and ana.head() == meu
                 and mesa.topo() == servidor, saida)
    saida_do_passo_a_passo(mesa, ana, saida)


def ler_texto(caminho):
    if not os.path.isfile(caminho):
        return None
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def saida_do_passo_a_passo(mesa, ana, recusa):
    """Os comandos da documentação, como estão lá, tiram a pessoa da recusa sem perder o que ela tem."""
    parte = ler_texto(os.path.join(KIT, "docs", "DOCUMENTACAO.md")).split("**Servidor com o histórico refeito.**")[1]
    passos = parte.split("```sh\n")[1].split("```")[0]
    conferir("a recusa aponta para a parte da documentação",
             "Servidor com o histórico refeito" in recusa and "DOCUMENTACAO.md" in recusa, recusa)
    ana.escrever(ESTADO, "da ana, sem salvar\n")
    ana.escrever("spec/novo.md", "novo da ana\n")
    with open(os.path.join(ana.gitdir(), "prumo", "termos"), "w", encoding="utf-8") as f:
        f.write("ZEBRA\n")
    npx = 'npx() { shift 2; "%s" "%s" "$@"; }\n' % (sys.executable, os.path.join(KIT, "ambiente.py"))
    guarda = os.path.join(ana.env["HOME"], "ambiente-guardado")
    presa = os.path.join(ana.projeto, "docs", "plans")
    if os.geteuid():  # o root move mesmo assim
        os.chmod(presa, 0o555)
        rc, saida = rodar(["bash", "-c", npx + passos.replace("ambiente-guardado", "ambiente-parado")], ana.projeto,
                          ana.env)
        os.chmod(presa, 0o755)
        conferir("um arquivo que não move para os comandos: o ambiente segue ligado, sem clonar por cima",
                 rc != 0 and os.path.isfile(os.path.join(ana.gitdir(), "HEAD")) and ana.ler(PLANO) == TEXTO, saida)
        ana.sob("checkout", "-q", "HEAD", "--", ".")  # o que chegou a mover volta, para o passo a passo inteiro
    rc, saida = rodar(["bash", "-c", npx + passos], ana.projeto, ana.env)

    def guardado(rel):
        return ler_texto(os.path.join(guarda, rel))

    conferir("o passo a passo roda inteiro, e o projeto fica com o que está no servidor",
             rc == 0 and ana.head() == mesa.topo() and ana.ler("spec/cli.md") is None
             and ana.ler("spec/novo.md") is None and ana.ler(PRODUTO) == TEXTO, saida)
    conferir("nada se perde: o salvo, o que não estava salvo, o novo, o histórico e os termos",
             guardado(PRODUTO) == "da ana\n" and guardado(ESTADO) == "da ana, sem salvar\n"
             and guardado("spec/novo.md") == "novo da ana\n" and guardado("spec/cli.md") == "cliente\n"
             and os.path.isfile(os.path.join(guarda, "repositorio.git", "HEAD"))
             and ler_texto(os.path.join(ana.gitdir(), "prumo", "termos")) == "ZEBRA\n", saida)
    ana.escrever(PRODUTO, guardado(PRODUTO) or "")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("e depois o que ela traz de volta é enviado, sem o que foi tirado",
             rc == 0 and mesa.no_servidor("show", "main:" + PRODUTO) == "da ana"
             and "cli.md" not in mesa.no_servidor("ls-tree", "-r", "--name-only", "main"), saida)
    rc, saida = rodar(["bash", "-c", npx + passos], ana.projeto, ana.env)
    conferir("com a pasta guardada já ali, os comandos não mexem em nada",
             rc != 0 and ana.ler(PRODUTO) == "da ana\n", saida)


def caso_nome_que_nao_e_utf8(tmp):
    mesa = Mesa(tmp, "latin")
    ana, beto = mesa.devs
    nome = os.fsdecode(b"spec/a\xe7ao.md")
    try:
        beto.escrever(nome, "do beto\n")
    except OSError:  # o disco só aceita nome em UTF-8 (macOS)
        return
    ana.escrever(os.fsdecode(b"spec/solto-\xe7.txt"), "solto da ana\n")
    beto.manda(PRODUTO, "do beto\n" + TEXTO)
    rc, saida = ana.amb("receber")
    conferir("servidor com nome que não é UTF-8: recusa clara, com o nome escapado",
             rc == 1 and "não é UTF-8" in saida and "spec/a\\xe7ao.md" in saida and sem_traceback(rc, saida), saida)
    beto.apagar(nome)
    beto.amb("salvar")
    beto.amb("enviar")
    rc, saida = ana.amb("receber")
    conferir("e um arquivo solto daqui com nome assim não atrapalha o receber",
             rc == 0 and "do beto" in ana.ler(PRODUTO), saida)


def apagou_e_mudou(tmp, nome, quem_apaga, marcado=False):
    """Um apaga o plano e o outro o muda; com `marcado`, o produto também mudou nos dois lados. Devolve a mesa, o que
    o receber da Ana disse e o comando de apagar que a tela deu, já em argumentos."""
    mesa = Mesa(tmp, nome)
    ana, beto = mesa.devs
    muda = TEXTO + "mudado\n"
    if marcado:
        beto.escrever(PRODUTO, TEXTO.replace("primeiro", "do beto"))
    if quem_apaga == "beto":
        beto.manda(PLANO, None)
        ana.escrever(PLANO, muda)
    else:
        ana.apagar(PLANO)
        beto.manda(PLANO, muda)
    if marcado:
        ana.escrever(PRODUTO, TEXTO.replace("primeiro", "da ana"))
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    assert rc == (3 if marcado else 0) and ana.ler(PLANO) == muda, saida
    achado = re.search(r"salvar --apagar (\S+?)`\.", saida)
    return mesa, saida, ["salvar", "--apagar", achado.group(1)] if achado else []


def caso_apagou_e_mudou(tmp):
    """A tela diz o comando de apagar, e os dois desfechos chegam certos ao servidor."""
    for quem in ("beto", "ana"):
        for apaga, desfecho in ((False, "o arquivo"), (True, "a exclusão")):
            mesa, saida, comando = apagou_e_mudou(tmp, "um-%s-%d" % (quem, apaga), quem)
            ana = mesa.devs[0]
            antes = mesa.no_servidor("ls-tree", "-r", "--name-only", "main").split()
            rc, outra = ana.amb(*comando) if comando and apaga else (0, "")
            rc2, enviou = ana.amb("enviar")
            fica = sorted(set(antes) - {PLANO} if apaga else {*antes, PLANO})
            conferir("apagado por %s e mudado pelo outro: a tela diz o comando, e ficar com %s chega ao servidor"
                     % (quem, desfecho),
                     comando[2:] == [PLANO] and rc == rc2 == 0
                     and mesa.no_servidor("ls-tree", "-r", "--name-only", "main").split() == fica
                     and (apaga or mesa.no_servidor("show", "main:" + PLANO).endswith("mudado")),
                     saida + outra + enviou)

    mesa, saida, comando = apagou_e_mudou(tmp, "um-com-marcado", "beto", marcado=True)
    ana = mesa.devs[0]
    head = ana.head()
    rc, outra = ana.amb(*comando) if comando else (0, "")
    conferir("com outro arquivo marcado, o comando espera a junção terminar, como a tela diz",
             "com a junção terminada" in saida and rc == 1 and ana.head() == head and ana.ler(PLANO) is not None,
             saida + outra)
    ana.escrever(PRODUTO, "as duas\n")
    ana.amb("salvar")
    rc, outra = ana.amb(*comando) if comando else (1, "")
    rc2, enviou = ana.amb("enviar")
    conferir("terminada a junção, o comando da tela apaga e o servidor fica com o resolvido",
             rc == rc2 == 0 and PLANO not in mesa.no_servidor("ls-tree", "-r", "--name-only", "main")
             and mesa.no_servidor("show", "main:" + PRODUTO) == "as duas", saida + outra + enviou)


def caso_nome_com_escape(tmp):
    """O nome que o outro dev enviou com a sequência de escape do terminal sai escapado nas telas da junção."""
    mesa = Mesa(tmp, "escape")
    ana, beto = mesa.devs
    some, marca, dado = "spec/some\x1b[2J.md", "spec/marca\x1b[2J.md", "spec/dado\x1b[2J.json"
    for rel, texto in ((some, TEXTO), (marca, TEXTO), (dado, JSON)):
        ana.manda(rel, texto)
    beto.amb("receber")
    beto.apagar(some)
    beto.escrever(marca, TEXTO.replace("primeiro", "do beto"))
    beto.manda(dado, JSON.replace('"d": 4', '"d": 40'))
    ana.escrever(some, TEXTO + "mudado\n")
    ana.escrever(marca, TEXTO.replace("primeiro", "da ana"))
    ana.escrever(dado, JSON.replace('"d": 4', '"d": 400'))
    ana.amb("salvar")

    def limpa(tela, *nomes):
        return "\x1b" not in tela and all(n.replace("\x1b", "\\x1b") in tela for n in nomes)

    rc, saida = ana.amb("receber")
    conferir("nome com escape: o receber que junta não manda o escape ao terminal",
             rc == 3 and limpa(saida, marca, dado), saida)
    rc, saida = ana.amb("estado")
    conferir("nem o estado, com o aviso de apagado e mudado, as marcas e o que ficou inteiro",
             limpa(saida, some + ": um lado apagou", marca + ", linha ", dado + ": mudou nos dois lados",
                   dado + "\n"), saida)
    os.remove(os.path.join(ana.projeto, marca))
    rc, saida = ana.amb("estado")
    conferir("nem a lista do marcado que sumiu da pasta",
             "não está na pasta" in saida and limpa(saida, "  " + marca + "\n"), saida)
    linhas = "\n".join(junta._ficaram_inteiros(ana.gitdir(), {"inteiros": [], "deles": mesa.topo(),
                                                             "mexidos": {marca: "/copia/" + marca}}))
    conferir("nem a cópia do que foi mexido enquanto a junção gravava", limpa(linhas, "/copia/" + marca), linhas)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-juncao-perdas", (
        caso_renomeacao, caso_arquivo_e_pasta, caso_nao_pisa, caso_parada_sem_explicar,
        caso_desistir_nao_grava_por_cima, caso_pasta_e_arquivo, caso_segredo_com_pai_binario,
        caso_config_nao_muda_a_juncao, caso_nome_do_servidor, caso_historico_refeito, caso_nome_que_nao_e_utf8,
        caso_apagou_e_mudou, caso_nome_com_escape)))
