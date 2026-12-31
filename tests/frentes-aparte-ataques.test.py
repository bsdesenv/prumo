#!/usr/bin/env python3
"""Os ataques ao assumir do plano à parte: o servidor refeito ou adulterado, link para fora, segredo, servidor não
confirmado, variáveis do git herdadas, servidor fora, servidor que anda e sinal no meio. Em toda recusa, a pasta da
pessoa e o servidor ficam como estavam. E o que vem depois do aceite, o recado e a mistura de grupos.

A cena é a de frentes-aparte/apoio.py, montada uma vez; cada caso parte de uma cópia limpa dela. O servidor é
adulterado trocando a pasta dele por outra. Com nomes de casos no comando, só eles rodam.
"""
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "frentes-aparte"))
import apoio as A  # noqa: E402

README = A.PASTA + "/README.md"
SCRIPT = "spec/_fontes/frentes/prompts.sh"
INTOCADO = "intocado\n"


def fora(cena):
    """O arquivo fora do projeto que nada pode mudar."""
    return os.path.join(cena.raiz, "fora.txt")


def novo_caso(cena, titulo):
    cena.restaurar()
    A.gravar(cena.raiz, "fora.txt", INTOCADO)
    print("-- " + titulo)


def foto(q):
    """Tudo o que o assumir poderia mudar na pasta de uma pessoa."""
    arquivos = {}
    for topo in ("docs", "spec"):
        for base, pastas, nomes in os.walk(os.path.join(q.raiz, topo)):
            for nome in pastas + nomes:
                p = os.path.join(base, nome)
                modo = os.lstat(p).st_mode
                if stat.S_ISLNK(modo):
                    arquivos[p] = os.readlink(p)
                elif stat.S_ISREG(modo):
                    with open(p, "rb") as f:
                        arquivos[p] = f.read()
                else:
                    arquivos[p] = "pasta"
    registro = os.path.join(q.raiz, q.git("rev-parse", "--git-path", "prumo-frente"))
    return (arquivos, q.sobreposto("rev-parse", "HEAD"),
            q.sobreposto("status", "--porcelain", "--untracked-files=all", "--", "docs"), q.git("rev-parse", "HEAD"),
            q.git("branch", "--show-current"), q.git("ls-files", "-s"), os.path.exists(registro))


def dif(a, b):
    mudou = [p for p in set(a[0]) | set(b[0]) if a[0].get(p) != b[0].get(p)]
    return "arquivos %s; outros %s" % (sorted(mudou)[:8], [i for i in range(1, 7) if a[i] != b[i]])


def ponta(cena):
    return cena.no_ambiente("rev-parse", "main")


def recusa(cena, nome, q, n, trecho, env=None):
    antes, servidor = foto(q), ponta(cena) if os.path.isdir(cena.ambiente) else ""
    c, o, e = q.assumir(n, env=env)
    depois = foto(q)
    A.conferir("%s: recusa (saída %s) com '%s'" % (nome, c, trecho), c == 1 and trecho in o + e, o + e)
    A.conferir(nome + ": a pasta fica como estava", antes == depois and not os.listdir(q.env["TMPDIR"]),
               dif(antes, depois))
    if servidor and os.path.isdir(cena.ambiente):
        A.conferir(nome + ": o servidor não muda", ponta(cena) == servidor)


def adulterar(cena, mudar):
    """Um commit feito direto no servidor, por quem tem acesso a ele: a pasta é trocada por uma cópia com o commit."""
    oficina, ana = os.path.join(cena.raiz, "oficina"), cena.ana
    A.exigir(ana.rodar("git", "clone", "-q", cena.ambiente, oficina, pasta=cena.raiz), "oficina")
    mudar(oficina)
    for a in (("add", "-A", "-f"), ("commit", "-q", "-m", "de fora")):
        A.exigir(ana.rodar("git", *a, pasta=oficina), "oficina " + a[0])
    A.exigir(ana.rodar("git", "clone", "-q", "--bare", oficina, cena.ambiente + ".novo", pasta=cena.raiz), "cópia")
    os.rename(cena.ambiente, cena.ambiente + ".velho")
    os.rename(cena.ambiente + ".novo", cena.ambiente)


def no_codigo(cena, ramo, mudar):
    """A Ana, noutro clone do código, muda os arquivos e envia o branch a origin."""
    ana, outro = cena.ana, os.path.join(cena.raiz, "codigo-da-ana")
    if not os.path.isdir(outro):
        A.exigir(ana.rodar("git", "clone", "-q", cena.codigo, outro, pasta=cena.raiz), "clonar o código")
        A.exigir(ana.rodar("git", "checkout", "-q", "-B", ramo, pasta=outro), "ramo")
    mudar(outro)
    for passo in (("add", "-A", "-f"), ("commit", "-qm", "muda o código"), ("push", "-q", "origin", ramo)):
        A.exigir(ana.rodar("git", *passo, pasta=outro), passo[0])


def guardar_copia(cena, ramo, arquivos, texto="cópia velha do código\n"):
    no_codigo(cena, ramo, lambda outro: [A.gravar(outro, rel, texto) for rel in arquivos])


def tirar_copia(cena, ramo, arquivos):
    no_codigo(cena, ramo, lambda outro: [os.remove(os.path.join(outro, rel)) for rel in arquivos])


def link_no_servidor(cena, alvo):
    def mudar(oficina):
        p = os.path.join(oficina, README)
        os.remove(p)
        os.symlink(alvo(p), p)
    adulterar(cena, mudar)


def nada_fora_muda(cena):
    A.conferir("b: nada fora muda", A.ler(fora(cena)) == INTOCADO)


def historico_refeito(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(a) histórico do servidor refeito")
    antes = cena.ambiente + ".antes"
    shutil.copytree(cena.ambiente, antes)
    A.gravar(ana.raiz, A.PLANO, "\nDADO-TIRADO\n", "a")
    for quem, cmd in ((ana, "salvar"), (ana, "enviar"), (beto, "receber")):
        A.exigir(quem.amb(cmd), cmd)
    os.rename(cena.ambiente, cena.ambiente + ".com-o-dado")
    os.rename(antes, cena.ambiente)
    for quem, n in ((beto, 2), (ana, 1)):
        recusa(cena, "a %s" % quem.nome, quem, n, "refeito por fora")
        quem.amb("salvar")
        c, s = quem.amb("enviar")
        A.conferir("a %s: salvar e enviar depois não levam o dado de volta (enviar saiu %s)" % (quem.nome, c),
                   c == 1 and "DADO-TIRADO" not in cena.plano_no_servidor(), s)


def link_para_fora(cena):
    beto = cena.beto
    novo_caso(cena, "(b) README vindo do servidor como link para fora")
    link_no_servidor(cena, lambda p: fora(cena))
    recusa(cena, "b absoluto", beto, 2, "link para fora")
    nada_fora_muda(cena)
    novo_caso(cena, "(b) o mesmo, com alvo relativo")
    link_no_servidor(cena, lambda p: os.path.relpath(fora(cena), os.path.join(beto.raiz, A.PASTA)))
    recusa(cena, "b relativo", beto, 2, "link para fora")
    nada_fora_muda(cena)
    novo_caso(cena, "(b) link já na pasta local")
    os.remove(os.path.join(beto.raiz, README))
    os.symlink(fora(cena), os.path.join(beto.raiz, README))
    recusa(cena, "b local", beto, 2, "não salvou")
    nada_fora_muda(cena)
    novo_caso(cena, "(b) plano salvo no ambiente como link para outro arquivo dele")
    alvo = A.PASTA + "/o-plano.md"
    os.rename(os.path.join(beto.raiz, A.PLANO), os.path.join(beto.raiz, alvo))
    os.symlink(os.path.relpath(alvo, os.path.dirname(A.PLANO)), os.path.join(beto.raiz, A.PLANO))
    beto.salvar_e_enviar_por_fora()  # o portão dos planos não deixa o plano em execução virar link
    recusa(cena, "b salvo", beto, 2, "é um link")
    novo_caso(cena, "(b) docs do código de origin como link para uma pasta de fora")
    alheio = os.path.join(cena.raiz, "de-fora/plans/alheio.md")
    A.gravar(cena.raiz, "de-fora/plans/alheio.md", INTOCADO)
    no_codigo(cena, "desenv", lambda outro: os.symlink(os.path.join(cena.raiz, "de-fora"), os.path.join(outro, "docs")))
    c, o, e = beto.assumir(2)
    A.conferir("b docs: a pasta de fora fica inteira, e o plano da pessoa também (saída %s)" % c,
               os.path.isfile(alheio) and A.ler(alheio) == INTOCADO and os.path.isfile(os.path.join(beto.raiz, A.PLANO)),
               o + e)


def script_alterado(cena):
    beto = cena.beto
    marca = os.path.join(cena.raiz, "rodou-c")

    def envenenar(oficina, tambem=None):
        texto = A.ler(os.path.join(oficina, SCRIPT))
        A.gravar(oficina, SCRIPT, texto.replace("\nset -u\n", "\nset -u\n: > \"%s\"\n" % marca, 1))
        if tambem:
            A.gravar(oficina, tambem, "x\n")

    novo_caso(cena, "(c) script alterado, e a chegada traz arquivo que o ambiente não pode ter")
    adulterar(cena, lambda o: envenenar(o, "src/invasor.txt"))
    recusa(cena, "c fora da lista", beto, 2, "arquivo que o ambiente não pode ter")
    A.conferir("c: o script do servidor não rodou", not os.path.exists(marca))
    novo_caso(cena, "(c) script alterado, e o daqui tem mudança sem salvar")
    adulterar(cena, envenenar)
    A.gravar(beto.raiz, SCRIPT, "\n# nota minha\n", "a")
    recusa(cena, "c sujo", beto, 2, "não salvou")
    A.conferir("c: o script do servidor não rodou", not os.path.exists(marca))
    novo_caso(cena, "(c) controle: sem impedimento, o receber aceita e o script passa a ser o do ambiente")
    adulterar(cena, envenenar)
    c, o, e = beto.assumir(2)
    A.conferir("c controle: aceito pelo receber, roda (saída %s)" % c, c == 0 and os.path.exists(marca), o + e)


def segredo_no_plano(cena):
    beto = cena.beto
    novo_caso(cena, "(d) segredo no plano, por salvar e depois salvo")
    A.gravar(beto.raiz, A.PLANO, "\ntoken: ghp_" + "a1B2" * 9 + "\n", "a")
    recusa(cena, "d por salvar", beto, 2, "tem mudança que você ainda não salvou")
    A.exigir(beto.amb("salvar"), "salvar")
    recusa(cena, "d", beto, 2, "ambiente enviar antes de assumir")
    c, s = beto.amb("enviar")
    A.conferir("d: e o enviar, que a mensagem manda rodar, recusa o segredo (saída %s)" % c,
               c == 1 and "token GitHub" in s and "ghp_" not in cena.plano_no_servidor(), s)
    A.conferir("d: nenhum commit ficou e o plano segue com o que o Beto escreveu, sem dev_2",
               "ghp_" in beto.ler() and "dev_2:" not in beto.ler()
               and beto.sobreposto("log", "--all", "--format=%s", "-1")
               != "docs(plans): Beto assume a frente %s.2" % A.P, beto.sobreposto("log", "-2", "--format=%s"))


def servidor_nao_confirmado(cena):
    beto = cena.beto
    novo_caso(cena, "(e) servidor não confirmado")
    confirmado = os.path.join(beto.gd(), "prumo/remoto-confirmado")
    A.gravar(beto.gd(), "prumo/remoto-confirmado", "outro.invalid\n")
    recusa(cena, "e outro host", beto, 2, "o confirmado é outro.invalid")
    os.remove(confirmado)
    recusa(cena, "e sem confirmação", beto, 2, "não está confirmado")
    novo_caso(cena, "(e) nenhum servidor ligado")
    beto.sobreposto("remote", "remove", "ambiente")
    recusa(cena, "e sem servidor", beto, 2, "ainda não tem servidor")


def variaveis_herdadas(cena):
    beto = cena.beto
    novo_caso(cena, "(f) GIT_INDEX_FILE, GIT_DIR e GIT_WORK_TREE herdados")
    indice = beto.git("ls-files", "-s")
    c, o, e = beto.assumir(2, env={"GIT_INDEX_FILE": os.path.join(beto.raiz, ".git/index"),
                                   "GIT_DIR": os.path.join(beto.raiz, ".git"), "GIT_WORK_TREE": beto.raiz})
    A.conferir("f: assume (saída %s) e o índice do código não ganha arquivo" % c,
               c == 0 and beto.git("ls-files", "-s") == indice and beto.git("status", "--porcelain") == "",
               o + e + beto.git("status", "--porcelain"))

    # as do próprio projeto não mudam nada aqui: o que o unset segura são as de um gancho de outro repositório
    novo_caso(cena, "(f) o mesmo, com as variáveis de outro repositório")
    outro = os.path.join(cena.raiz, "outro")
    A.exigir(beto.rodar("git", "init", "-q", outro, pasta=cena.raiz), "outro repositório")
    c, o, e = beto.assumir(2, env={"GIT_DIR": os.path.join(outro, ".git"), "GIT_WORK_TREE": outro,
                                   "GIT_INDEX_FILE": os.path.join(outro, ".git/index")})
    A.conferir("f de outro: assume aqui (saída %s), e o outro repositório não ganha nada" % c,
               c == 0 and beto.git("branch", "--show-current") == "frente/%s.2" % A.P
               and beto.rodar("git", "count-objects", pasta=outro)[1].startswith("0 ")
               and not os.path.exists(os.path.join(outro, ".git/index")), o + e)


def servidor_fora(cena):
    beto = cena.beto
    novo_caso(cena, "(g) servidor fora do ar")
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    recusa(cena, "g", beto, 2, "não consegui receber o plano")
    novo_caso(cena, "(g2) o servidor cai entre o receber e o enviar")
    recusa(cena, "g2", beto, 2, "não foi ao servidor",
           env={"PROVA_ANTES_DE_ENVIAR": 'mv "%s" "%s.fora"' % (cena.ambiente, cena.ambiente)})


def servidor_que_anda(cena):
    beto = cena.beto
    andar = ('c=$(git --git-dir="%s" commit-tree "main^{tree}" -p main -m andou) && '
             'git --git-dir="%s" update-ref refs/heads/main "$c"') % (cena.ambiente, cena.ambiente)

    novo_caso(cena, "(h) o servidor anda uma vez: a segunda volta envia")
    marca = os.path.join(cena.raiz, "andou")
    n = beto.envios()
    c, o, e = beto.assumir(2, env={"PROVA_ANTES_DE_ENVIAR": '[ -e "%s" ] || { : > "%s"; %s; }' % (marca, marca, andar)})
    A.conferir("h: saída %s com %d envios, o dono no servidor" % (c, beto.envios() - n),
               c == 0 and beto.envios() - n == 2 and "dev_2: Beto" in cena.plano_no_servidor(), o + e)
    A.conferir("h: sem sobra na pasta", beto.limpo() == ("", ""), beto.limpo())
    novo_caso(cena, "(h) o servidor anda sempre: três voltas e para")
    n, arquivos = beto.envios(), foto(beto)[0]
    c, o, e = beto.assumir(2, env={"PROVA_ANTES_DE_ENVIAR": andar})
    A.conferir("h: saída %s com %d envios e a mensagem" % (c, beto.envios() - n),
               c == 1 and beto.envios() - n == 3 and "mudou nas três tentativas" in e, o + e)
    A.conferir("h: a pasta fica como estava", foto(beto)[0] == arquivos and beto.limpo() == ("", ""), beto.limpo())


def sinal_no_envio(cena):
    beto = cena.beto
    novo_caso(cena, "(i) TERM no grupo inteiro, antes de o enviar falar com o servidor")
    antes, servidor = foto(beto), ponta(cena)
    p = subprocess.Popen(["/bin/sh", A.FR, "assumir", A.P + ".2", "--nome", "Beto"], cwd=beto.raiz,
                         start_new_session=True, env=dict(beto.env, PROVA_ANTES_DE_ENVIAR="kill -TERM 0"),
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         universal_newlines=True)
    o, e = p.communicate(timeout=110)
    depois = foto(beto)
    A.conferir("i: interrompido (saída %s), a pasta e o servidor ficam como estavam" % p.returncode,
               p.returncode != 0 and antes == depois and ponta(cena) == servidor, dif(antes, depois) + e)


def nota_solta(cena):
    """O que a pessoa tem na pasta do plano e não salvou não vai no envio do assumir."""
    beto = cena.beto
    novo_caso(cena, "(k) outro arquivo na pasta do plano")
    nota = A.PASTA + "/nota-minha.md"
    A.gravar(beto.raiz, nota, "rascunho\n")
    c, o, e = beto.assumir(2)
    A.conferir("k: assume (saída %s), e a nota fica aqui, fora do servidor" % c,
               c == 0 and beto.ler(nota) == "rascunho\n" and "dev_2: Beto" in cena.plano_no_servidor()
               and nota not in cena.no_ambiente("ls-tree", "-r", "--name-only", "main"), o + e)


def pessoa_no_meio(cena):
    """O que a pessoa escreve no plano enquanto o assumir trabalha fica, com o envio saindo ou não."""
    beto = cena.beto
    escreve = 'printf "linha da pessoa\\n" >> "%s"' % os.path.join(beto.raiz, A.PLANO)
    novo_caso(cena, "(l) a pessoa mexe no plano no meio, e o servidor cai")
    c, o, e = beto.assumir(2, env={"PROVA_ANTES_DE_ENVIAR": '%s; mv "%s" "%s.fora"'
                                   % (escreve, cena.ambiente, cena.ambiente)})
    A.conferir("l: não envia (saída %s), e a pasta fica como ela deixou, sem dev_2" % c,
               c == 1 and "linha da pessoa" in beto.ler() and "dev_2:" not in beto.ler()
               and beto.limpo()[0].split() == ["M", A.PLANO], o + e)
    novo_caso(cena, "(l) a pessoa mexe no plano no meio, e o envio sai")
    c, o, e = beto.assumir(2, env={"PROVA_ANTES_DE_ENVIAR": escreve})
    A.conferir("l: assume (saída %s), o dono está no servidor e a edição dela fica" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor() and "linha da pessoa" in beto.ler()
               and "linha da pessoa" not in cena.plano_no_servidor(), o + e)
    A.conferir("l: e a mensagem manda salvar e receber",
               "ainda não salvou" in e and "só falta chegar a esta pasta" in e and "salvar`" in e, e)


def antes_do_envio(cena):
    """No instante em que o envio vai falar com o servidor, a pasta está byte a byte como estava."""
    beto = cena.beto
    novo_caso(cena, "(m) a pasta no instante antes do envio")
    copia, antes = os.path.join(cena.raiz, "no-envio"), foto(beto)[0]
    c, o, e = beto.assumir(2, env={"PROVA_ANTES_DE_ENVIAR": 'cp -R "%s" "%s"' % (os.path.join(beto.raiz, "docs"),
                                                                                  copia)})
    A.conferir("m: assume (saída %s)" % c, c == 0, o + e)
    docs = os.path.join(beto.raiz, "docs") + os.sep
    no_envio = {p: A.ler(os.path.join(copia, p[len(docs):])) for p, v in antes.items()
                if p.startswith(docs) and isinstance(v, bytes)}
    A.conferir("m: nada tinha mudado na pasta", no_envio and all(v.encode() == antes[p] for p, v in no_envio.items())
               and sum(len(n) for _, _, n in os.walk(copia)) == len(no_envio), sorted(no_envio))


def nunca_salvo(cena):
    beto = cena.beto
    novo_caso(cena, "(n) plano que só existe na pasta")
    novo = "docs/plans/231224-novo.md"
    A.gravar(beto.raiz, novo, beto.ler().replace(A.P, "231224-novo") + "\nRASCUNHO\n")
    antes, servidor = foto(beto), ponta(cena)
    c, o, e = beto.frentes("assumir", "231224-novo.2", "--nome", "Beto")
    A.conferir("n: recusa (saída %s) com 'só existe nesta pasta' e os dois comandos" % c,
               c == 1 and "só existe nesta pasta" in e and "ambiente salvar" in e and "ambiente enviar" in e, o + e)
    A.conferir("n: nada muda, na pasta nem no servidor", antes == foto(beto) and ponta(cena) == servidor)


def servidor_vazio(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(o) servidor recriado vazio")
    A.gravar(ana.raiz, A.PLANO, "\nDADO-TIRADO\n", "a")
    ana.salvar_e_enviar()
    A.exigir(beto.amb("receber"), "receber")
    cena.no_ambiente("update-ref", "-d", "refs/heads/main")
    antes = foto(beto)
    c, o, e = beto.assumir(2)
    A.conferir("o: recusa (saída %s) e diz que o servidor não tem mais o que já tinha" % c,
               c == 1 and "não tem mais o que este computador já tinha recebido" in e, o + e)
    A.conferir("o: o servidor segue vazio e a pasta como estava",
               cena.no_ambiente("for-each-ref", "refs/heads") == "" and antes == foto(beto))


def emenda_nao_enviada(cena):
    beto = cena.beto
    novo_caso(cena, "(p2) emenda salva e não enviada no plano")
    A.gravar(beto.raiz, A.PLANO, beto.ler().replace("cuidado: -", "cuidado: EMENDA-DO-BETO"))
    A.exigir(beto.amb("salvar"), "salvar")
    recusa(cena, "p2 assumir com emenda salva e não enviada", beto, 2, "ambiente enviar antes de assumir")
    A.exigir(beto.amb("enviar"), "enviar")
    c, o, e = beto.assumir(2)
    A.conferir("p2: depois de enviar, assume, e o texto de partida tem a emenda (saída %s)" % c,
               c == 0 and "EMENDA-DO-BETO" in o, o + e)


def outro_salvo_nao_enviado(cena):
    beto = cena.beto
    novo_caso(cena, "(p3) outro arquivo salvo e não enviado")
    A.gravar(beto.raiz, "spec/convencoes.md", "\nSALVO-AQUI\n", "a")
    A.exigir(beto.amb("salvar"), "salvar")
    c, o, e = beto.assumir(2)
    A.conferir("p3: com outro arquivo salvo e não enviado, assume, e ele não vai junto (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor()
               and "SALVO-AQUI" not in cena.no_ambiente("show", "main:spec/convencoes.md")
               and "SALVO-AQUI" in beto.ler("spec/convencoes.md"), o + e)


def juncao_por_terminar(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(p) os dois mudaram a mesma linha: junção por terminar")
    for quem in (ana, beto):
        A.gravar(quem.raiz, A.PLANO, quem.ler().replace("a frente 1.", "versão de " + quem.nome))
        A.exigir(quem.amb("salvar"), "salvar")
    A.exigir(ana.amb("enviar"), "enviar")
    for volta in ("primeira", "segunda"):
        c, o, e = beto.assumir(2)
        A.conferir("p: a %s vez para (saída %s) e fala da junção, sem 'nada foi gravado'" % (volta, c),
                   c == 1 and "há uma junção para terminar" in e and "nada foi gravado" not in e, o + e)


def depois_do_aceite(cena):
    """Servidor que aceitou é enviado: o que der errado depois se termina rodando de novo."""
    beto = cena.beto
    gancho = os.path.join(cena.ambiente, "hooks", "post-receive")

    def no_servidor(comando):
        A.gravar(cena.ambiente, "hooks/post-receive", "#!/bin/sh\n" + comando + "\n")
        os.chmod(gancho, 0o755)

    novo_caso(cena, "(q) o índice daqui preso depois do aceite")
    no_servidor(': > "%s/index.lock"' % beto.gd())
    c, o, e = beto.assumir(2)
    os.remove(gancho)
    os.remove(os.path.join(beto.gd(), "index.lock"))
    A.conferir("q: saída %s, frente assumida, e manda receber" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor() and "receber`" in e
               and beto.git("branch", "--show-current") == "frente/%s.2" % A.P, o + e)
    c, o, e = beto.assumir(2)
    A.conferir("q: de novo termina (saída %s), sem sobra" % c,
               c == 0 and beto.limpo() == ("", "") and "dev_2: Beto" in beto.ler(), (o + e, beto.limpo()))
    novo_caso(cena, "(q) INT no grupo depois do aceite")
    no_servidor("kill -INT 0\nsleep 1")
    p = subprocess.Popen(["/bin/sh", A.FR, "assumir", A.P + ".2", "--nome", "Beto"], cwd=beto.raiz, env=beto.env,
                         start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, universal_newlines=True)
    o, e = p.communicate(timeout=110)
    os.remove(gancho)
    c, o2, e2 = beto.assumir(2)
    A.conferir("q: interrompido (saída %s), rodar de novo termina (saída %s)" % (p.returncode, c),
               p.returncode != 0 and c == 0 and beto.limpo() == ("", "") and "dev_2: Beto" in beto.ler()
               and beto.git("branch", "--show-current") == "frente/%s.2" % A.P, (e, o2 + e2, beto.limpo()))


def autor_e_versao(cena):
    beto = cena.beto
    novo_caso(cena, "(r) user.name=root com --nome")
    A.gravar(beto.base, "gitconfig", "[user]\n\tname = root\n\temail = beto@exemplo.test\n[init]\n\tdefaultBranch = desenv\n")
    c, o, e = beto.assumir(2)
    autor = cena.no_ambiente("log", "-1", "--format=%an <%ae>|%cn", "main")
    A.conferir("r: o commit sai no nome dado (saída %s)" % c, c == 0 and autor == "Beto <beto@exemplo.test>|Beto",
               o + e + autor)
    novo_caso(cena, "(r) atualização pela metade: o kit.json ficou na 1.8.1")
    kit = os.path.join(beto.raiz, "spec/_fontes/kit.json")
    A.gravar(beto.raiz, "spec/_fontes/kit.json", re.sub(r'"versao": "[^"]*"', '"versao": "v1.8.1"', A.ler(kit)))
    A.conferir("r: o kit.json diz v1.8.1", '"versao": "v1.8.1"' in A.ler(kit))
    c, o, e = beto.assumir(2)
    A.conferir("r: assume (saída %s), pedindo a 1.9.1" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor()
               and any("prumo@1.9.1 ambiente enviar --so" in x for x in beto.chamadas()), o + e)


def segunda_frente(cena):
    """Com o ambiente à parte, a outra frente pede outra cópia do projeto: o worktree não traz o ambiente."""
    beto = cena.beto
    novo_caso(cena, "(s) a mesma pessoa com a frente 1 aberta pede a 2")
    A.exigir(beto.assumir(1), "assume a 1")
    c, o, e = beto.assumir(2)
    A.conferir("s: recusa (saída %s) sem falar em worktree" % c,
               c == 1 and "está na frente %s.1" % A.P in e and "worktree" not in e
               and "Usar o ambiente da equipe" in e, o + e)
    outra = beto.outra_copia(cena, "Beto2")
    c, o, e = outra.assumir(2)
    A.conferir("s: numa segunda cópia do projeto, assume (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor(), o + e)


def servidor_tem(cena, *textos):
    return all(t in cena.plano_no_servidor() for t in textos)


def sem_marca_de_conflito(*textos):
    return not any("<<<<<<<" in t or ">>>>>>>" in t for t in textos)


def marcar(q):
    """A marca [concluida] da T-002 no plano dela, antes de o código ir."""
    A.gravar(q.raiz, A.PLANO, re.sub(r"(?m)^(### T-002 .*)\[pendente\]$", r"\1[concluida]", q.ler()))


def emendar(q, texto):
    """Uma linha a mais na orientação da frente 1, longe dos comunicados."""
    A.gravar(q.raiz, A.PLANO, q.ler().replace("objetivo: a frente 1.", "objetivo: a frente 1.\n" + texto))


def recado_nao_publica(cena):
    """O recado vai na hora, e só ele: o que está por salvar, ou salvo e por enviar, não vai junto."""
    beto = cena.beto

    def recado(texto, env=None):
        c, o, e = beto.frentes("comunicar", "todas", texto, env=env)
        A.conferir("t %s: saída 0 e só o id" % texto, c == 0 and re.fullmatch(r"C-\S+\n", o), o + e)
        return e

    def no_servidor(rel=A.PLANO):
        return cena.no_ambiente("show", "main:" + rel)

    novo_caso(cena, "(t) recado com a marca e um rascunho por salvar")
    A.exigir(beto.assumir(2), "assume")
    marcar(beto)
    emendar(beto, "RASCUNHO")
    A.gravar(beto.raiz, "spec/convencoes.md", "\nOUTRO-RASCUNHO\n", "a")
    e = recado("um")
    A.conferir("t: com a marca e um rascunho por salvar, o recado vai, e nem a marca nem o rascunho vão",
               servidor_tem(cena, "um") and no_servidor().count("[concluida]") == 1 and "RASCUNHO" not in no_servidor()
               and "OUTRO-RASCUNHO" not in no_servidor("spec/convencoes.md") and "não foi ao servidor" not in e, e)
    A.conferir("t: e o que estava por salvar fica na pasta",
               beto.ler().count("[concluida]") == 2 and "RASCUNHO" in beto.ler()
               and "OUTRO-RASCUNHO" in beto.ler("spec/convencoes.md"), beto.limpo())

    novo_caso(cena, "(t) recado com a marca salva e não enviada")
    A.exigir(beto.assumir(2), "assume")
    marcar(beto)
    A.exigir(beto.amb("salvar"), "salvar")
    recado("dois")
    A.conferir("t: com a marca salva e não enviada, o recado vai sem ela",
               servidor_tem(cena, "dois") and no_servidor().count("[concluida]") == 1)
    c, s = beto.amb("receber")
    A.conferir("t: e o receber seguinte junta os dois, sem marca de conflito",
               c == 0 and beto.ler().count("[concluida]") == 2 and "dois" in beto.ler()
               and sem_marca_de_conflito(beto.ler()), s)

    novo_caso(cena, "(t) recado com outro arquivo salvo e não enviado")
    A.exigir(beto.assumir(2), "assume")
    A.gravar(beto.raiz, "spec/convencoes.md", "\nSALVO-AQUI\n", "a")
    A.exigir(beto.amb("salvar"), "salvar")
    e = recado("tres")
    A.conferir("t: com outro arquivo salvo e não enviado, o recado vai sozinho",
               e == "" and servidor_tem(cena, "tres") and "SALVO-AQUI" not in no_servidor("spec/convencoes.md")
               and "SALVO-AQUI" in beto.ler("spec/convencoes.md") and "tres" in beto.ler(), e)

    andar = ('c=$(git --git-dir="%s" commit-tree "main^{tree}" -p main -m andou) && '
             'git --git-dir="%s" update-ref refs/heads/main "$c"') % (cena.ambiente, cena.ambiente)
    marca, n = os.path.join(cena.raiz, "andou"), beto.envios()
    e = recado("quatro", env={"PROVA_ANTES_DE_ENVIAR": '[ -e "%s" ] || { : > "%s"; %s; }' % (marca, marca, andar)})
    A.conferir("t: o servidor anda uma vez: a segunda volta leva",
               e == "" and beto.envios() - n == 2 and no_servidor().count("quatro") == 1, e)
    n = beto.envios()
    e = recado("cinco", env={"PROVA_ANTES_DE_ENVIAR": andar})
    A.conferir("t: o servidor anda sempre: três voltas, grava aqui e diz",
               beto.envios() - n == 3 and "está gravado aqui" in e and "o servidor andou" in e
               and "cinco" not in no_servidor() and beto.ler().count("cinco") == 1, e)

    novo_caso(cena, "(t) o comando recusa o recado")
    A.exigir(beto.assumir(2), "assume")
    e = recado("chave ghp_" + "a1B2" * 9)
    A.conferir("t: recado que o comando recusa fica aqui, e a mensagem manda resolver o motivo antes",
               "token GitHub" in e and "pelo motivo acima: resolva-o antes" in e and "fim da etapa" not in e
               and "ghp_" in beto.ler() and "ghp_" not in no_servidor(), e)

    novo_caso(cena, "(t) recado gravado aqui sem servidor, e depois um novo")
    A.exigir(beto.assumir(2), "assume")
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    e = recado("sem servidor")
    A.conferir("t: sem servidor, o aviso manda levar no fim da etapa, depois do push do código",
               "Vai no envio do fim da etapa, depois do git push do código: npx @bsdesenv/prumo ambiente salvar" in e, e)
    A.exigir(beto.amb("salvar"), "salvar")
    os.rename(cena.ambiente + ".fora", cena.ambiente)
    n = beto.envios()
    e = recado("com servidor")
    A.conferir("t: com recado que o servidor não tem, o novo também fica na pasta, e a mensagem diz que vão juntos",
               beto.envios() == n and "e vão juntos" in e and "com servidor" not in no_servidor()
               and all(t in beto.ler() for t in ("sem servidor", "com servidor"))
               and sem_marca_de_conflito(beto.ler()), e)
    beto.salvar_e_enviar()
    A.conferir("t: salvar e enviar leva os dois, sem marca de conflito",
               servidor_tem(cena, "sem servidor", "com servidor") and sem_marca_de_conflito(no_servidor(), beto.ler()),
               no_servidor())


def recados_com_o_plano_por_salvar(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(t2) dois recados seguidos com o plano por salvar, no mesmo minuto")
    A.exigir(beto.assumir(2), "assume a 2")
    A.exigir(ana.assumir(1), "assume a 1")
    A.exigir(beto.amb("receber"), "receber")
    emendar(beto, "RASCUNHO")
    hora = {"PRUMO_AGORA": "251226-1000"}
    saidas = [beto.frentes("comunicar", "todas", t, env=hora) for t in ("PRIMEIRO", "SEGUNDO")]
    ids = [o.strip() for _, o, _ in saidas]
    texto = cena.plano_no_servidor()
    A.conferir("t2: dois recados seguidos com o plano por salvar saem com ids diferentes, os dois no servidor",
               len(set(ids)) == 2 and all(texto.count("**%s →" % i) == 1 for i in ids)
               and "PRIMEIRO" in texto and "SEGUNDO" in texto and "RASCUNHO" not in texto, (saidas, texto))
    c, o, e = ana.frentes("comunicar", "%s.2" % A.P, "DA ANA", env={"PRUMO_AGORA": "251226-1001"})
    da_ana = o.strip()
    A.conferir("t2: o recado da Ana vai ao servidor", c == 0 and servidor_tem(cena, "DA ANA"), o + e)
    c, o, e = beto.frentes("comunicar", "--mesmo", da_ana, "TAMBEM AQUI")
    A.conferir("t2: resposta a recado que só o servidor tem funciona",
               c == 0 and o.strip() == da_ana and servidor_tem(cena, "mesmo caso: " + da_ana, "TAMBEM AQUI")
               and "TAMBEM AQUI" not in beto.sobreposto("show", "HEAD:" + A.PLANO), o + e)


def mistura(cena):
    """Um grupo no git do código e o outro no ambiente à parte: o lado vem do plano achado."""
    beto = cena.beto

    def tirar(arquivo, comeco):
        texto = A.ler(arquivo)
        A.gravar(os.path.dirname(arquivo), os.path.basename(arquivo),
                 "".join(x for x in texto.splitlines(True) if not x.lstrip("!/").startswith(comeco)))

    def no_projeto(grupo):
        """O grupo passa a "projeto" no kit.json que o ambiente guarda: o receber não devolve o caminho à lista."""
        kit = os.path.join(beto.raiz, "spec/_fontes/kit.json")
        A.gravar(beto.raiz, "spec/_fontes/kit.json", re.sub(r'"%s": "aparte"' % grupo, '"%s": "projeto"' % grupo,
                                                            A.ler(kit)))
        A.conferir("u: o kit.json diz %s no projeto" % grupo, '"%s": "projeto"' % grupo in A.ler(kit), A.ler(kit))
        beto.salvar_e_enviar()

    def plano_de_codigo(pasta):
        beto.git("config", "core.hooksPath", "/dev/null")  # o gancho daqui é o da instalação toda à parte
        texto = A.plano().replace(A.PLANO, "%s/241224-codigo.md" % pasta).replace(A.PASTA, pasta + "/241224-codigo")
        texto = texto.replace(A.P, "241224-codigo").replace("src/", "lib/").replace("T-00", "T-90")
        if pasta == "spec/features":
            texto = texto.replace("status: aprovado", "status: em-implementacao")
        rel = pasta + "/241224-codigo.md"
        A.gravar(beto.raiz, rel, texto)
        for passo in (("add", "-f", rel), ("commit", "-qm", "plano"), ("push", "-q", "origin", "desenv")):
            A.exigir(beto.rodar("git", *passo), "git " + passo[0])
        return rel

    def sem_servidor(alvo):
        os.rename(cena.ambiente, cena.ambiente + ".fora")
        chamadas = len(beto.chamadas())
        r = beto.frentes("assumir", alvo, "--nome", "Beto")
        os.rename(cena.ambiente + ".fora", cena.ambiente)
        return r, beto.chamadas()[chamadas:]

    novo_caso(cena, "(u) spec no projeto, planos à parte")
    no_projeto("spec")
    tirar(os.path.join(beto.gd(), "prumo/caminhos"), "spec/")
    tirar(os.path.join(beto.raiz, ".git/info/exclude"), "spec")
    rel = plano_de_codigo("spec/features")
    (c, o, e), chamadas = sem_servidor("241224-codigo.2")
    A.conferir("u: o plano do código sai sem o ambiente (saída %s)" % c,
               c == 0 and not chamadas and "dev_2: Beto" in cena.no_codigo("show", "desenv:" + rel), (o + e, chamadas))
    os.remove(os.path.join(beto.raiz, beto.git("rev-parse", "--git-path", "prumo-frente")))
    beto.git("checkout", "-q", "desenv")
    c, o, e = beto.frentes("assumir", "1", "--nome", "Beto")
    A.conferir("u: o alvo só <n> vê os dois lados (saída %s)" % c,
               c == 2 and A.P + ".1" in e and "241224-codigo.1" in e, o + e)
    c, o, e = beto.assumir(2)
    A.conferir("u: e o plano do ambiente vai ao ambiente (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor(), o + e)

    novo_caso(cena, "(u) planos no projeto, spec à parte")
    feature = "spec/features/241224-ambiente.md"
    A.gravar(beto.raiz, feature, A.plano().replace(A.PLANO, feature).replace(A.PASTA, feature[:-3])
             .replace(A.P, "241224-ambiente").replace("status: aprovado", "status: em-implementacao"))
    A.exigir(beto.sobreposto_commit(feature), "salvar a feature")
    beto.sobreposto("rm", "-q", "-r", "--cached", "docs/plans")
    beto.sobreposto("commit", "-q", "-m", "os planos saem do ambiente")
    A.exigir(beto.amb("enviar"), "enviar")
    shutil.rmtree(os.path.join(beto.raiz, "docs/plans"))
    no_projeto("planos")
    tirar(os.path.join(beto.gd(), "prumo/caminhos"), "docs/plans")
    tirar(os.path.join(beto.raiz, ".git/info/exclude"), "docs")
    rel = plano_de_codigo("docs/plans")
    (c, o, e), chamadas = sem_servidor("241224-codigo.2")
    A.conferir("u: o plano do código sai sem o ambiente (saída %s)" % c,
               c == 0 and not chamadas and "dev_2: Beto" in cena.no_codigo("show", "desenv:" + rel), (o + e, chamadas))
    os.remove(os.path.join(beto.raiz, beto.git("rev-parse", "--git-path", "prumo-frente")))
    beto.git("checkout", "-q", "desenv")
    c, o, e = beto.frentes("assumir", "241224-ambiente.2", "--nome", "Beto")
    A.conferir("u: a feature que está no ambiente é achada e vai a ele (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.no_ambiente("show", "main:" + feature), o + e)


def controles(cena):
    """O que os ataques não exercitam: o caminho que segue, ao lado de cada recusa."""
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(j) controles: commit da fundação que não foi enviado, user.name vazio, alvo só <n>, --de e --so fora da lista")
    A.gravar(beto.raiz, "src/nao-enviado.ts", "// local\n")
    beto.git("add", "src/nao-enviado.ts")
    beto.git("commit", "-q", "-m", "local")
    local = beto.git("rev-parse", "HEAD")
    A.gravar(beto.raiz, A.MAPA, "T-001\t%s\n" % local)
    A.exigir(ana.assumir(1), "Ana assume a 1")
    A.gravar(beto.base, "gitconfig", "[user]\n\temail = beto@exemplo.test\n[init]\n\tdefaultBranch = desenv\n")
    c, o, e = beto.frentes("assumir", "2", "--nome", "Beto")
    A.conferir("j: alvo só <n>, com user.name vazio e --nome (saída %s)" % c,
               c == 0 and cena.no_ambiente("log", "-1", "--format=%an", "main") == "Beto", o + e)
    A.conferir("j: avisa quando o commit do mapa não está em origin",
               "não achei em origin/desenv o commit de: T-001" in e, e)
    os.remove(os.path.join(beto.raiz, beto.git("rev-parse", "--git-path", "prumo-frente")))
    c, o, e = beto.assumir(1)
    A.conferir("j: frente com dono recusa sem --de", c == 1 and "está com Ana" in o + e, o + e)
    c, o, e = beto.frentes("assumir", A.P + ".1", "--nome", "Beto", "--de", "Ana")
    texto = cena.plano_no_servidor()
    A.conferir("j: com --de Ana troca o dono e grava o comunicado (saída %s)" % c,
               c == 0 and "dev_1: Beto" in texto and "passou de Ana para Beto" in texto
               and beto.limpo()[0] == "?? " + A.MAPA,  # o que o caso gravou à mão, e só ele
               (beto.limpo(), e))
    msg = os.path.join(cena.raiz, "msg")
    A.gravar(cena.raiz, "msg", "docs(plans): prova\n")
    antes = ponta(cena)
    c, s = beto.amb("enviar", "--so", "src/nao-enviado.ts", "--de", beto.raiz, "--base", ponta(cena),
                    "--mensagem", msg)
    A.conferir("j: --so recusa caminho que o ambiente não guarda (saída %s)" % c,
               c == 1 and "não guarda" in s and ponta(cena) == antes, s)


def linha(q, *comando):
    """A linha de shell que roda o comando como q, na pasta dele, para um gancho no meio do comando de outro."""
    env = " ".join(shlex.quote("%s=%s" % par) for par in q.env.items())
    return "(cd %s && env -i %s %s)" % (shlex.quote(q.raiz), env, " ".join(shlex.quote(c) for c in comando))


def no_git(cena, q, argumentos, *linhas):
    """Um git de mentira no PATH de q roda as linhas uma vez só, antes do primeiro comando com os `argumentos` (um
    padrão de case). Devolve a marca de que rodou."""
    marca = os.path.join(cena.raiz, "no-meio")
    git = shutil.which("git", path=os.defpath + os.pathsep + q.env["PATH"])
    A.gravar(q.base, "bin/git", '#!/bin/sh\ncase "$*" in %s)\n  [ -e %s ] || { : > %s; { %s; } >&2; } ;;\nesac\n'
             'exec %s "$@"\n' % (argumentos, shlex.quote(marca), shlex.quote(marca), " && ".join(linhas),
                                shlex.quote(git)))
    os.chmod(os.path.join(q.base, "bin/git"), 0o755)
    return marca


# entre a cópia e o envio: no assumir, ao escrever a mensagem; no comunicar, ao conferir o plano na cópia
NO_ASSUMIR = "*interpret-trailers\\ --in-place*"
NO_RECADO = "*cat-file\\ -e*"


def prumo(q, sub):
    return linha(q, sys.executable, os.path.join(q.kit, "ambiente.py"), sub)


def escrever(q, texto):
    return linha(q, "sh", "-c", 'printf "\\n%s\\n" "$1" >> "$2"', "sh", texto, A.PLANO)


def anotar_e_salvar(q):
    """A pessoa escreve no plano dela e salva."""
    return escrever(q, "SALVO NO MEIO"), prumo(q, "salvar")


def o_outro_no_meio(cena):
    """O ambiente desta pasta muda entre a cópia e o envio: o que entrou não é desfeito pelo envio."""
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(u) no meio do assumir, a Ana envia e esta pasta recebe")
    A.gravar(ana.raiz, A.PLANO, "\nTRABALHO DA ANA\n", "a")
    A.exigir(ana.amb("salvar"), "salvar")
    n = beto.envios()
    no_git(cena, beto, NO_ASSUMIR, prumo(ana, "enviar"), prumo(beto, "receber"))
    c, o, e = beto.assumir(2)
    A.conferir("u: o assumir refaz a cópia e termina (saída %s, %d envios)" % (c, beto.envios() - n),
               c == 0 and beto.envios() - n == 2, o + e)
    A.conferir("u: o trabalho da Ana fica no servidor e na pasta",
               all("TRABALHO DA ANA" in t and "dev_2: Beto" in t for t in (cena.plano_no_servidor(), beto.ler()))
               and beto.limpo() == ("", ""), (cena.plano_no_servidor(), beto.limpo()))

    novo_caso(cena, "(u) no meio do assumir, a pessoa edita o plano e salva")
    no_git(cena, beto, NO_ASSUMIR, *anotar_e_salvar(beto))
    c, o, e = beto.assumir(2)
    A.conferir("u: o que ela salvou no meio não vai junto, e fica na pasta com o dono (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor() and "SALVO NO MEIO" not in cena.plano_no_servidor()
               and "SALVO NO MEIO" in beto.ler() and "dev_2: Beto" in beto.ler() and beto.limpo() == ("", ""),
               (o + e, cena.plano_no_servidor()))


def recado_no_meio(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(v) no meio do comunicar, o recado da Ana chega a esta pasta")
    A.exigir(beto.assumir(2), "assume a 2")
    A.exigir(ana.assumir(1), "assume a 1")
    da_ana = linha(ana, "/bin/sh", A.FR, "comunicar", "todas", "DA ANA")
    no_git(cena, beto, NO_RECADO, da_ana, prumo(beto, "receber"))
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    A.conferir("v: sai 0, com os dois recados no servidor e na pasta",
               c == 0 and "não foi" not in e
               and all("DA ANA" in t and "DO BETO" in t for t in (cena.plano_no_servidor(), beto.ler()))
               and beto.limpo()[0] == "", (o + e, cena.plano_no_servidor()))

    novo_caso(cena, "(v) no meio do comunicar, a pessoa edita o plano e salva")
    A.exigir(beto.assumir(2), "assume")
    no_git(cena, beto, NO_RECADO, *anotar_e_salvar(beto))
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    A.conferir("v: o recado vai, e o que ela salvou no meio nem vai junto nem é desfeito",
               c == 0 and "DO BETO" in cena.plano_no_servidor() and "SALVO NO MEIO" not in cena.plano_no_servidor()
               and "SALVO NO MEIO" in beto.ler() and "DO BETO" in beto.ler() and sem_marca_de_conflito(beto.ler()),
               (o + e, beto.limpo()))
    beto.salvar_e_enviar()
    A.conferir("v: salvar e enviar leva os dois",
               all(x in cena.plano_no_servidor() for x in ("SALVO NO MEIO", "DO BETO")), cena.plano_no_servidor())


def recados_juntos(cena):
    beto = cena.beto
    novo_caso(cena, "(w) três recados ao mesmo tempo na mesma pasta")
    A.exigir(beto.assumir(2), "assume")
    textos = ["RECADO %d" % i for i in (1, 2, 3)]
    processos = [subprocess.Popen(["/bin/sh", A.FR, "comunicar", "todas", t], cwd=beto.raiz, env=beto.env,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for t in textos]
    saidas = [p.communicate(timeout=300) + (p.returncode,) for p in processos]
    ids = {o.strip() for o, _, _ in saidas}
    no_servidor = cena.plano_no_servidor()
    A.conferir("w: os três saem 0, com três ids", all(c == 0 for _, _, c in saidas) and len(ids) == 3, saidas)
    A.conferir("w: os três recados no servidor e na pasta, um id cada",
               all(t in no_servidor and t in beto.ler() for t in textos)
               and all(no_servidor.count("**%s →" % i) == 1 for i in ids) and beto.limpo()[0] == "",
               (saidas, no_servidor))


def rascunho_na_copia(cena):
    beto = cena.beto
    novo_caso(cena, "(x) o plano é editado no instante em que a cópia do recado nasce")
    A.exigir(beto.assumir(2), "assume")
    marca = no_git(cena, beto, NO_RECADO, escrever(beto, "RASCUNHO"))
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    A.conferir("x: o recado vai sem o rascunho, que fica na pasta",
               c == 0 and os.path.exists(marca) and "DO BETO" in cena.plano_no_servidor()
               and "RASCUNHO" not in cena.plano_no_servidor() and "RASCUNHO" in beto.ler(),
               (o + e, cena.plano_no_servidor()))


def recado_nao_trazido(cena):
    beto = cena.beto
    novo_caso(cena, "(y) o servidor aceita o recado, e a chegada a esta pasta falha")
    A.exigir(beto.assumir(2), "assume")
    gancho = os.path.join(cena.ambiente, "hooks", "post-receive")
    A.gravar(cena.ambiente, "hooks/post-receive", '#!/bin/sh\n: > "%s"\n' % os.path.join(beto.gd(), "index.lock"))
    os.chmod(gancho, 0o755)
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    os.remove(gancho)
    os.remove(os.path.join(beto.gd(), "index.lock"))
    A.conferir("y: a saída é só o id, e o aviso diz o que falta",
               c == 0 and re.fullmatch(r"C-\S+\n", o) and "só falta chegar a esta pasta" in e and "receber`" in e
               and "DO BETO" in cena.plano_no_servidor()
               and "DO BETO" not in beto.sobreposto("show", "HEAD:" + A.PLANO), (o, e))


def copia_velha_no_codigo(cena):
    """O git do código ainda guarda arquivo do ambiente, no destino da troca ou no branch da pasta: o assumir recusa
    antes de gravar, e termina depois de feito o que a mensagem manda."""
    beto, nota, rascunho, frente = cena.beto, "docs/plans/nota.md", "docs/plans/rascunho.md", "frente/%s.2" % A.P

    def recusado(nome, arquivos, *trechos, sem=()):
        antes, servidor = foto(beto), ponta(cena)
        c, o, e = beto.assumir(2)
        A.conferir("z %s: sai 1 (saída %s), diz os arquivos e o que fazer" % (nome, c),
                   c == 1 and "guarda cópia velha" in e and "nada foi gravado" in e
                   and all("  %s\n" % a in e for a in arquivos) and all(x in e for x in trechos)
                   and not any(x in e for x in sem), o + e)
        depois = foto(beto)
        A.conferir("z %s: a pasta e o servidor ficam como estavam" % nome,
                   antes == depois and ponta(cena) == servidor, dif(antes, depois))

    def termina(nome):
        antes = {rel: beto.ler(rel) if os.path.exists(os.path.join(beto.raiz, rel)) else None for rel in (nota, rascunho)}
        c, o, e = beto.assumir(2)
        depois = {rel: beto.ler(rel) if os.path.exists(os.path.join(beto.raiz, rel)) else None for rel in antes}
        A.conferir("z %s: tirada a cópia, o assumir termina (saída %s), sem mexer na nota nem no rascunho" % (nome, c),
                   c == 0 and beto.git("branch", "--show-current") == frente and antes == depois
                   and "dev_2: Beto" in beto.ler() and "dev_2: Beto" in cena.plano_no_servidor(), (o + e, antes, depois))

    aqui, la = "No branch desta pasta", "a cópia sai por outro clone"

    for nome, ramo in (("na integração", "desenv"), ("no branch da frente que já existe", frente)):
        novo_caso(cena, "(z) cópia velha de arquivo do ambiente " + nome)
        A.gravar(beto.raiz, nota, "salvo\n")
        beto.salvar_e_enviar()
        A.gravar(beto.raiz, nota, "salvo\nPOR SALVAR\n")
        A.gravar(beto.raiz, rascunho, "NUNCA SALVO\n")
        arquivos = (nota, rascunho, A.PLANO)
        guardar_copia(cena, ramo, arquivos)

        if ramo == "desenv":
            recusado(nome, arquivos, "Em origin/desenv, " + la, sem=(aqui, "worktree"))
            tirar_copia(cena, ramo, arquivos)
        else:
            A.exigir(beto.rodar("git", "fetch", "-q", "origin"), "fetch")
            A.exigir(beto.rodar("git", "branch", "-q", ramo, "origin/" + ramo), "branch local")
            nova = os.path.join(cena.raiz, "pasta nova")
            recusado(nome, arquivos, "Em %s, a cópia sai por um worktree: git worktree add <pasta" % ramo, sem=(aqui, la))
            for pasta, passo in ((beto.raiz, ("worktree", "add", "-q", nova, ramo)), (nova, ("rm", "-q") + arquivos),
                                 (nova, ("commit", "-qm", "tira a cópia")), (beto.raiz, ("worktree", "remove", nova))):
                A.exigir(beto.rodar("git", *passo, pasta=pasta), "a saída da mensagem: " + " ".join(passo[:2]))
        termina(nome)

    novo_caso(cena, "(z) a cópia velha é de arquivo que a equipe já apagou do ambiente")
    dez = (nota,) + tuple("docs/plans/nota%d.md" % i for i in range(1, 10))
    guardar_copia(cena, "desenv", dez)
    recusado("apagado no ambiente", dez[:8], "  e mais 2\n", la, sem=(aqui,))
    tirar_copia(cena, "desenv", dez)
    termina("apagado no ambiente")

    def no_branch_daqui(titulo):
        novo_caso(cena, "(z) o desenv daqui guarda cópia da nota e do plano, " + titulo)
        A.gravar(beto.raiz, nota, "a nota\n")
        beto.salvar_e_enviar()
        iguais = {rel: beto.ler(rel) for rel in (nota, A.PLANO)}
        no_codigo(cena, "desenv", lambda outro: [A.gravar(outro, rel, texto) for rel, texto in iguais.items()])
        A.exigir(beto.rodar("git", "pull", "-q", "--ff-only", "origin", "desenv"), "pull")

    def tira_aqui():
        for passo in (("rm", "-q", "--cached", nota, A.PLANO), ("commit", "-qm", "tira a cópia")):
            A.exigir(beto.rodar("git", *passo), "a saída da mensagem: " + passo[0])

    no_branch_daqui("e origin já as tirou")
    tirar_copia(cena, "desenv", (nota, A.PLANO))
    recusado("no branch daqui", (nota, A.PLANO), aqui, sem=(la,))
    tira_aqui()
    termina("no branch daqui")
    A.conferir("z no branch daqui: o ambiente não vê exclusão", beto.limpo() == ("", ""), beto.limpo())
    A.exigir(beto.rodar("git", "checkout", "-q", "desenv"), "voltar ao desenv")
    A.conferir("z no branch daqui: voltar ao desenv também não mexe na nota", beto.ler(nota) == "a nota\n")

    no_branch_daqui("a pessoa já mudou a nota, e origin já as tirou")
    A.gravar(beto.raiz, nota, "a nota, mudada\n")
    tirar_copia(cena, "desenv", (nota, A.PLANO))
    recusado("mudada aqui", (nota, A.PLANO), aqui, sem=(la,))
    tira_aqui()
    termina("mudada aqui")

    no_branch_daqui("e origin guarda outra")
    guardar_copia(cena, "desenv", (nota,))
    recusado("nos dois lados", (nota,), aqui, la)


def arquivo_da_maquina_nao_e_sobrescrito(cena):
    """O que é só desta máquina o git do código também ignora: a cópia que origin guarda não entra no lugar dele."""
    beto, rel = cena.beto, ".claude/settings.local.json"
    novo_caso(cena, "(z) origin guarda o arquivo local da pessoa")
    A.gravar(beto.raiz, rel, '{"meu": 1}\n')
    guardar_copia(cena, "desenv", (rel,), "{}\n")
    c, o, e = beto.assumir(2)
    A.conferir("z local: o assumir não troca (saída %s), diz o arquivo, e ele fica" % c,
               c == 1 and rel in e and "O seu nome já está no plano" in e and beto.ler(rel) == '{"meu": 1}\n'
               and beto.git("branch", "--show-current") == "desenv", o + e)


def arquivo_do_codigo_na_pasta_do_ambiente(cena):
    """O que a lista do ambiente nega é desta máquina ou do código: a troca de branch cuida dele como de outro qualquer."""
    beto = cena.beto
    negados = (".opencode/.gitignore", ".opencode/node_modules/p/i.js", ".claude/worktrees/w/a.txt")
    novo_caso(cena, "(z) arquivo do código em pasta do ambiente")
    guardar_copia(cena, "desenv", negados + (".opencode/bun.lock",), "um\n")
    A.exigir(beto.rodar("git", "pull", "-q", "--ff-only", "origin", "desenv"), "pull")
    guardar_copia(cena, "desenv", negados, "dois\n")
    tirar_copia(cena, "desenv", (".opencode/bun.lock",))
    c, o, e = beto.assumir(2)
    A.conferir("z negado: o assumir troca (saída %s), e a pasta fica com o que o código tem" % c,
               c == 0 and [beto.ler(rel) for rel in negados] == ["dois\n"] * 3
               and not os.path.exists(os.path.join(beto.raiz, ".opencode/bun.lock")) and "cópia velha" not in e, o + e)


def plano_velho_so_no_codigo(cena):
    """O código ainda guarda um plano que o ambiente não tem: ele não conta entre os planos abertos."""
    beto = cena.beto
    novo_caso(cena, "(z) plano velho que só o código guarda")
    no_codigo(cena, "desenv", lambda outro: A.gravar(outro, "docs/plans/200101-velho.md",
                                                     A.plano().replace(A.P, "200101-velho")))
    A.exigir(beto.rodar("git", "pull", "-q", "--ff-only", "origin", "desenv"), "pull")
    c, o, e = beto.frentes("assumir", "2", "--nome", "Beto")
    A.conferir("z velho: `assumir 2` acha um plano só, o do ambiente (saída %s)" % c,
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor(), o + e)


def nome_que_nao_vira_branch(cena):
    """O plano com espaço no nome é recusado antes de o servidor receber o nome da pessoa."""
    ana, beto, nome = cena.ana, cena.beto, A.P + " do cliente"
    novo_caso(cena, "(z) plano com espaço no nome")
    os.rename(os.path.join(ana.raiz, A.PLANO), os.path.join(ana.raiz, "docs/plans/%s.md" % nome))
    shutil.rmtree(os.path.join(ana.raiz, A.PASTA))
    ana.salvar_e_enviar()
    c, o, e = beto.frentes("assumir", nome + ".2", "--nome", "Beto")
    A.conferir("z espaço: sai 1 (saída %s), diz o porquê, e o servidor fica sem dono na 2" % c,
               c == 1 and "o git não aceita %s como nome de branch" % nome in e and "nada foi gravado" in e
               and "dev_2: Beto" not in cena.no_ambiente("show", "main:docs/plans/%s.md" % nome), o + e)


def nome_que_sai_da_pasta(cena):
    beto = cena.beto
    novo_caso(cena, "(a3) o servidor tem um arquivo com ../ no nome")
    A.exigir(beto.assumir(2), "assume a 2")

    env = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, GIT_CONFIG_GLOBAL=os.devnull)

    def g(*args, **mais):
        return subprocess.run(["git", "--git-dir", cena.ambiente, "-c", "user.name=x", "-c", "user.email=x@x.invalid"]
                              + list(args), stdout=subprocess.PIPE, check=True, env=env, **mais).stdout

    def sha(*args, **mais):
        return g(*args, **mais).decode().strip()

    blob = sha("hash-object", "-w", "--stdin", input=b"## Comunicados\n")
    arvore = g("cat-file", "tree", "main:docs/plans") + b"100644 ../../../../fora.md\0" + bytes.fromhex(blob)
    for dentro, acima in (("main:docs/plans", "main:docs"), ("main:docs", "main^{tree}")):
        nova = sha("hash-object", "-w", "-t", "tree", "--literally", "--stdin", input=arvore)
        arvore = g("cat-file", "tree", acima).replace(bytes.fromhex(sha("rev-parse", dentro)), bytes.fromhex(nova))
    raiz = sha("hash-object", "-w", "-t", "tree", "--literally", "--stdin", input=arvore)
    g("update-ref", "refs/heads/main", sha("commit-tree", raiz, "-p", "main", "-m", "fora"))
    pasta = os.path.join(cena.raiz, "temporaria")
    os.mkdir(pasta)
    A.gravar(pasta, "fora.md", INTOCADO)
    c, o, e = beto.frentes("comunicados", env={"TMPDIR": pasta})
    A.conferir("a3: o nome com ../ que veio do servidor não grava fora da pasta temporária",
               beto.sobreposto("rev-parse", "refs/remotes/ambiente/main").strip() == sha("rev-parse", "main")
               and os.listdir(pasta) == ["fora.md"] and A.ler(os.path.join(pasta, "fora.md")) == INTOCADO,
               (c, os.listdir(pasta), o + e))


def arquivo_que_o_git_nao_mostra_e_pulado(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(a4) o servidor tem um .md que o git não mostra")
    A.exigir(beto.assumir(2), "assume a 2")
    A.exigir(ana.assumir(1), "assume a 1")
    A.exigir(ana.frentes("comunicar", "%s.2" % A.P, "DA ANA"), "recado da Ana")

    def mudar(oficina):
        os.makedirs(os.path.join(oficina, "spec/features/sub.md"))
        A.exigir(ana.rodar("git", "update-index", "--add", "--cacheinfo", "160000,%s,spec/features/sub.md" % ("1" * 40),
                           pasta=oficina), "apontar para um commit que não existe")

    adulterar(cena, mudar)
    c, o, e = beto.frentes("comunicados")
    A.conferir("a4: o comunicados pula o arquivo e mostra o recado (saída %s)" % c, c == 0 and "DA ANA" in o, o + e)


def servidor_que_nao_se_le_nao_passa_por_vazio(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(a5) falta neste computador a lista dos planos do servidor")
    A.exigir(beto.assumir(2), "assume a 2")
    A.exigir(ana.assumir(1), "assume a 1")
    A.exigir(ana.frentes("comunicar", "%s.2" % A.P, "DA ANA"), "recado da Ana")
    A.exigir(beto.amb("receber", "--so-busca"), "buscar")
    lista = beto.sobreposto("rev-parse", "refs/remotes/ambiente/main:docs/plans").strip()
    objeto = os.path.join(beto.sobreposto("rev-parse", "--absolute-git-dir").strip(), "objects", lista[:2], lista[2:])
    os.rename(objeto, objeto + ".fora")
    c, o, e = beto.frentes("comunicados")
    A.conferir("a5: o comunicados recusa (saída %s), e não diz que não há recado" % c,
               c == 1 and "sem comunicados novos" not in o + e and lista in e, o + e)


def comunicados_do_servidor(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(a2) comunicados com o plano por salvar")
    A.exigir(beto.assumir(2), "assume a 2")
    A.exigir(ana.assumir(1), "assume a 1")
    A.exigir(beto.amb("receber"), "receber")
    emendar(beto, "RASCUNHO")
    A.exigir(ana.frentes("comunicar", "%s.2" % A.P, "DA ANA"), "recado da Ana")
    c, o, e = beto.frentes("comunicados")
    A.conferir("a2: com mudança por salvar no plano, o recado do outro aparece",
               c == 0 and o.count("DA ANA") == 1 and "DA ANA" not in beto.ler() and "RASCUNHO" in beto.ler(), o + e)
    c, o, e = beto.frentes("comunicados")
    A.conferir("a2: e entra no vistos:, sem aparecer de novo", c == 0 and o == "sem comunicados novos\n", o + e)
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    c, o, e = beto.frentes("comunicados")
    A.conferir("a2: com o servidor fora, não diz que não há comunicado novo",
               c == 0 and "não conferi o servidor do ambiente" in o and "sem comunicados novos" not in o, o + e)


def dono_do_servidor(cena):
    ana, beto = cena.ana, cena.beto
    for rotulo, sujar in (("sem mudança por salvar", False), ("com mudança por salvar no plano", True)):
        novo_caso(cena, "(d2) outra pessoa fica com a frente da Ana, " + rotulo)
        A.exigir(ana.assumir(1), "assume a 1")
        A.gravar(ana.raiz, "src/pedidos/criar.ts", "// da ex-dona\n", "a")
        ana.git("add", "src/pedidos/criar.ts")
        A.exigir(ana.rodar("git", "commit", "-q", "--no-verify", "-m", "feat: muda"), "commit")
        os.rename(cena.ambiente, cena.ambiente + ".fora")
        c, o, e = ana.frentes("faixa")
        os.rename(cena.ambiente + ".fora", cena.ambiente)
        A.conferir("d2 %s: com o servidor fora, a faixa de quem está na frente segue e avisa em uma linha" % rotulo,
                   c == 0 and e.count("\n") == 1 and "não conferi o servidor do ambiente" in e, (c, o + e))
        if sujar:
            emendar(ana, "RASCUNHO")
        A.exigir(beto.frentes("assumir", A.P + ".1", "--nome", "Beto", "--de", "Ana"), "Beto assume com --de")
        c, o, e = ana.frentes("faixa")
        A.conferir("d2 %s: no computador de quem perdeu a frente, a faixa sai 1" % rotulo,
                   c == 1 and "src/pedidos/criar.ts" in o + e, (c, o + e))
        c, o, e = ana.frentes("frente")
        A.conferir("d2 %s: e a frente deixa de responder" % rotulo, c == 1 and "sem frente gravada" in o + e,
                   (c, o + e))


def pode_sair_do_servidor(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(d3) o outro muda o pode sair no servidor")
    A.gravar(ana.raiz, A.PLANO, ana.ler().replace("\n", "\n\npode sair: sim — nada trava.\n", 1))
    ana.salvar_e_enviar()
    A.exigir(beto.amb("receber"), "receber")
    A.gravar(beto.raiz, A.PLANO, beto.ler().replace("pode sair: sim — nada trava.", "pode sair: não — quebra a fatura."))
    beto.salvar_e_enviar()
    c, o, e = ana.frentes("pode-sair")
    A.conferir("d3: o plano do outro diz não no servidor, e o daqui sai 1",
               c == 1 and "não — quebra a fatura." in o, o + e)
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    c, o, e = ana.frentes("pode-sair")
    A.conferir("d3: com o servidor fora, o pode-sair sai 1 e diz por quê",
               c == 1 and "a pasta não tem o que o servidor tem" in o and "ambiente receber" in o, o + e)


def commitar(q, rel):
    """Um commit de q no código, sem a trava."""
    A.gravar(q.raiz, rel, "// de %s\n" % q.nome, "a")
    q.git("add", rel)
    A.exigir(q.rodar("git", "commit", "-q", "--no-verify", "-m", "feat: muda"), "commit")


def faixa_le_o_servidor_sem_escrever_na_pasta(cena):
    ana, beto = cena.ana, cena.beto
    do_beto, da_ana = "src/relatorio/relatorio.ts", "src/pedidos/criar.ts"
    for rotulo, arquivo in (("o plano daqui em conflito com o do servidor", do_beto),
                            ("o dono do arquivo trocado no servidor", da_ana)):
        novo_caso(cena, "(d4) a faixa com " + rotulo)
        A.exigir(ana.assumir(1), "assume a 1")
        A.exigir(beto.assumir(2), "assume a 2")
        A.exigir(ana.amb("receber"), "receber")
        commitar(ana, arquivo)
        if arquivo == do_beto:
            emendar(beto, "DO BETO")
            emendar(ana, "DA ANA")
            A.exigir(ana.amb("salvar"), "salvar")
        else:
            trocado = beto.ler().replace(da_ana, "@@").replace(do_beto, da_ana).replace("@@", do_beto)
            A.gravar(beto.raiz, A.PLANO, trocado)
        beto.salvar_e_enviar()
        antes = foto(ana)
        c, o, e = ana.frentes("faixa")
        A.conferir("d4 %s: a faixa sai 1 no arquivo do outro (saída %s)" % (rotulo, c), c == 1 and arquivo in o + e, o + e)
        A.conferir("d4 %s: e não mexe na pasta nem põe marca nela" % rotulo,
                   foto(ana) == antes and sem_marca_de_conflito(ana.ler()), dif(antes, foto(ana)))


def faixa_nao_se_cala_com_o_plano_quebrado_no_servidor(cena):
    ana, beto = cena.ana, cena.beto
    arquivo = "- escreve: src/pedidos/criar.ts"
    # o erro de digitação o portão dos planos não deixa enviar; apagar o plano passa por ele
    for rotulo, mudar, enviar in (
            ("com um erro de digitação",
             lambda: A.gravar(beto.raiz, A.PLANO, beto.ler().replace(arquivo, arquivo.replace(":", ""))),
             beto.salvar_e_enviar_por_fora),
            ("tirado de lá", lambda: A.exigir(beto.amb("salvar", "--apagar", A.PLANO), "apagar"),
             beto.salvar_e_enviar)):
        novo_caso(cena, "(d6) a faixa com o plano do servidor " + rotulo)
        A.exigir(ana.assumir(1), "assume a 1")
        A.exigir(beto.assumir(2), "assume a 2")
        A.exigir(ana.amb("receber"), "receber")
        commitar(ana, "src/relatorio/relatorio.ts")
        mudar()
        enviar()
        c, o, e = ana.frentes("faixa")
        A.conferir("d6 %s: a faixa sai 1 (saída %s), e diz que não conferiu e o que fazer" % (rotulo, c),
                   c == 1 and "não conferi" in e and "ambiente receber" in e, o + e)


def faixa_nao_recusa_plano_bom(cena):
    ana, beto, outro, nome = cena.ana, cena.beto, "241226-outro", "241226-v1.9"
    novo_caso(cena, "(d7) dois planos abertos, e o que falta neste só escreve arquivo que os dois compartilham")
    A.exigir(ana.assumir(1), "assume a 1")
    A.exigir(beto.assumir(2), "assume a 2")
    plano = beto.ler()
    copia = plano.replace(A.P, outro).replace("T-00", "T-90").replace("ContratoPedido", "ContratoOutro")
    for pasta in ("pedidos", "relatorio", "types"):
        copia = copia.replace("src/" + pasta, "lib/" + pasta)
    A.gravar(beto.raiz, "docs/plans/%s.md" % outro, copia)
    A.gravar(beto.raiz, A.PLANO, plano.replace("Relatório [pendente]", "Relatório [concluida]")
             .replace("- escreve: src/pedidos/criar.ts, src/comum.ts", "- escreve: src/comum.ts"))
    beto.salvar_e_enviar_por_fora()
    donos = beto.rodar("sh", "spec/_fontes/verificar-plano.sh", "--donos", "docs/plans")[1]
    c, o, e = ana.frentes("faixa")
    A.conferir("d7 só arquivo compartilhado: a faixa confere (saída %s)" % c,
               c == 0 and "src/comum.ts\tcompartilhado\t" in donos and "\t%s\t" % A.P not in donos, donos + o + e)
    novo_caso(cena, "(d7) um dev só, num plano com ponto e número no fim do nome")
    A.gravar(ana.raiz, "docs/plans/%s.md" % nome, A.de_um_dev(ana.ler()).replace(A.P, nome))
    A.exigir(ana.amb("salvar", "--apagar", A.PLANO), "apagar")
    ana.salvar_e_enviar()
    A.exigir(ana.frentes("frente", nome, "--nome", "Ana"), "frente")
    c, o, e = ana.frentes("faixa")
    A.conferir("d7 um dev só: a faixa confere (saída %s)" % c, c == 0, o + e)


def anotacao_a_mao_segura_o_recado(cena):
    beto = cena.beto
    novo_caso(cena, "(t3) anotação à mão na seção, salva, e um recado novo")
    A.exigir(beto.assumir(2), "assume")
    A.exigir(beto.frentes("comunicar", "todas", "RECADO-UM"), "primeiro recado")
    A.gravar(beto.raiz, A.PLANO, re.sub(r"(?m)^(- \*\*C-.*RECADO-UM)$", "\\1\n- anotação minha, à mão", beto.ler()))
    A.exigir(beto.amb("salvar"), "salvar")
    n = beto.envios()
    c, o, e = beto.frentes("comunicar", "todas", "RECADO-DOIS")
    A.conferir("t3: o recado fica aqui (saída %s), e a mensagem diz que vão juntos" % c,
               c == 0 and beto.envios() == n and "e vão juntos" in e and "RECADO-DOIS" in beto.ler()
               and "RECADO-DOIS" not in cena.plano_no_servidor(), o + e)
    A.conferir("t3: sem marca de conflito", "anotação minha" in beto.ler() and sem_marca_de_conflito(beto.ler()),
               beto.ler())
    c, s = beto.amb("salvar")
    A.conferir("t3: com a anotação à mão em Comunicados, o salvar sai 0 (saída %s)" % c, c == 0, s)
    antes = ponta(cena)
    c, s = beto.amb("enviar")
    A.conferir("t3: o enviar recusa o comunicado fora do formato e o servidor não anda (saída %s)" % c,
               c == 1 and "recusado: " in s and "comunicado fora do formato" in s and ponta(cena) == antes, s)
    sem = re.sub(r"(?m)^- anotação minha, à mão\n", "", beto.ler())
    fim = sem.find("\n## ", sem.index("## Execução") + 1)  # a seção que vem depois de Execução, se houver
    fim = len(sem) if fim < 0 else fim  # Execução é a última: a anotação vai ao fim do arquivo
    A.gravar(beto.raiz, A.PLANO, sem[:fim].rstrip("\n") + "\n- anotação minha, à mão\n" + sem[fim:])
    beto.salvar_e_enviar()
    la = cena.plano_no_servidor()
    A.conferir("t3: salvar e enviar leva a anotação e o recado, sem marca de conflito",
               "anotação minha" in la and "RECADO-DOIS" in la and sem_marca_de_conflito(la, beto.ler()), la)


def recado_mudado_no_servidor_nao_segura_o_daqui(cena):
    ana, beto = cena.ana, cena.beto
    for rotulo, mudar in (("corrigiu o dele", lambda p: p.replace("DO BETO", "DO BETO, corrigido")),
                          ("tirou os resolvidos", lambda p: re.sub(r"(?m)^- \*\*C-.*(DA ANA|DO BETO)\n", "", p))):
        novo_caso(cena, "(t7) a pasta limpa e atrás do servidor, em que o outro " + rotulo)
        A.exigir(ana.assumir(1), "assume a 1")
        A.exigir(beto.assumir(2), "assume a 2")
        A.exigir(ana.frentes("comunicar", "todas", "DA ANA"), "recado da Ana")
        A.exigir(beto.frentes("comunicar", "todas", "DO BETO"), "recado do Beto")
        for quem in (ana, beto):
            A.exigir(quem.amb("receber"), "receber")
        mudado = mudar(beto.ler())
        assert mudado != beto.ler()
        A.gravar(beto.raiz, A.PLANO, mudado)
        beto.salvar_e_enviar()
        c, o, e = ana.frentes("comunicar", "todas", "NOVO")
        A.conferir("t7 %s: o recado daqui vai (saída %s)" % (rotulo, c),
                   c == 0 and "não foi ao servidor" not in e and "NOVO" in cena.plano_no_servidor(), o + e)
        c, o = ana.amb("receber")
        A.conferir("t7 %s: e a pasta recebe o que mudou, sem marca de conflito" % rotulo,
                   c == 0 and "NOVO" in ana.ler() and sem_marca_de_conflito(ana.ler()), o + ana.ler())


def conflito_em_outro_arquivo_nao_segura_o_recado(cena):
    ana, beto = cena.ana, cena.beto
    novo_caso(cena, "(t4) os dois mudaram o mesmo trecho de outro arquivo, e um recado")
    A.exigir(beto.assumir(2), "assume")
    for quem in (ana, beto):
        A.gravar(quem.raiz, "spec/convencoes.md", "nota de %s\n" % quem.nome, "a")
        A.exigir(quem.amb("salvar"), "salvar")
    A.exigir(ana.amb("enviar"), "enviar")
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    A.conferir("t4: o recado vai ao servidor (saída %s)" % c,
               c == 0 and "não foi ao servidor" not in e and "DO BETO" in cena.plano_no_servidor(), o + e)


def um_dev_sem_servidor_comunica_calado(cena):
    beto = cena.beto
    novo_caso(cena, "(t5) um dev só, plano à parte e sem servidor ligado")
    A.gravar(beto.raiz, A.PLANO, A.de_um_dev(beto.ler()))
    beto.sobreposto("remote", "remove", "ambiente")
    c, o, e = beto.frentes("comunicar", "todas", "SOZINHO")
    A.conferir("t5: grava aqui (saída %s) e sai sem aviso nenhum" % c,
               c == 0 and re.fullmatch(r"C-\S+\n", o) and e == "" and "SOZINHO" in beto.ler(), o + e)


def um_dev_conta_so_os_planos_da_pasta(cena):
    ana, outro = cena.ana, "docs/plans/241224-outro.md"
    novo_caso(cena, "(t6) um dev só, com um plano fechado aqui e não enviado")
    um = A.de_um_dev(ana.ler())
    A.gravar(ana.raiz, A.PLANO, um)
    A.gravar(ana.raiz, outro, um.replace(A.P, "241224-outro").replace("src/", "lib/").replace("T-00", "T-90"))
    ana.salvar_e_enviar_por_fora()
    A.gravar(ana.raiz, A.PLANO, um.replace("[pendente]", "[concluida]"))
    A.exigir(ana.amb("salvar"), "salvar")
    c, o, e = ana.frentes("comunicados")
    A.conferir("t6: o comunicados não pede frente (saída %s)" % c, c == 0 and "sem comunicados novos" in o, o + e)
    c, o, e = ana.frentes("comunicar", "todas", "NO OUTRO")
    A.conferir("t6: o comunicar acha o único plano aberto da pasta (saída %s)" % c,
               c == 0 and re.fullmatch(r"C-\S+-241224-outro\n", o) and "NO OUTRO" in ana.ler(outro), o + e)


def pode_sair_recusa_plano_que_o_servidor_nao_tem(cena):
    ana, novo = cena.ana, "docs/plans/241224-novo.md"
    novo_caso(cena, "(d5) o pode sair que só esta pasta tem")
    A.gravar(ana.raiz, "spec/convencoes.md", "ci: -\n", "a")
    nao = ana.ler().replace("> status: aprovado\n", "> status: aprovado\npode sair: não — quebra a fatura.\n")
    A.gravar(ana.raiz, A.PLANO, nao)
    ana.salvar_e_enviar()
    A.gravar(ana.raiz, A.PLANO, nao.replace("não — quebra a fatura.", "sim — só aqui."))

    def recusado(rotulo, rel):
        c, o, e = ana.frentes("pode-sair")
        A.conferir("d5 %s: sai 1 (saída %s), diz o arquivo e manda enviar" % (rotulo, c),
                   c == 1 and "ambiente salvar" in o and "ambiente enviar" in o and "  " + rel in o, o + e)

    recusado("por salvar", A.PLANO)
    A.exigir(ana.amb("salvar"), "salvar")
    recusado("salvo e não enviado", A.PLANO)
    A.exigir(ana.amb("enviar"), "enviar")
    c, o, e = ana.frentes("pode-sair")
    A.conferir("d5: depois de enviar, sai 0 (saída %s)" % c, c == 0, o + e)
    A.gravar(ana.raiz, novo, "# rascunho\n")
    recusado("plano nunca salvo", novo)


def ctrl_c_depois_do_aceite_diz_que_foi_enviado(cena):
    beto = cena.beto
    novo_caso(cena, "(q2) Ctrl+C no comunicar, depois de o servidor aceitar")
    A.exigir(beto.assumir(2), "assume")
    aceito = os.path.join(cena.raiz, "aceito")
    A.gravar(cena.ambiente, "hooks/post-receive", '#!/bin/sh\n: > "%s"\n' % aceito)
    os.chmod(os.path.join(cena.ambiente, "hooks/post-receive"), 0o755)
    # o Ctrl+C vem no primeiro git que a chegada roda, depois de o envio ser dito
    git = shutil.which("git", path=os.defpath + os.pathsep + beto.env["PATH"])
    A.gravar(beto.base, "bin/git", '#!/bin/sh\ncase "$*" in *update-ref*) ;; *)\n  [ ! -e %s ] || '
             '{ rm -f %s; kill -INT 0; sleep 1; } ;;\nesac\nexec %s "$@"\n'
             % (shlex.quote(aceito), shlex.quote(aceito), shlex.quote(git)))
    os.chmod(os.path.join(beto.base, "bin/git"), 0o755)
    p = subprocess.Popen(["/bin/sh", A.FR, "comunicar", "todas", "DO BETO"], cwd=beto.raiz, env=beto.env,
                         start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, universal_newlines=True)
    o, e = p.communicate(timeout=110)
    os.remove(os.path.join(cena.ambiente, "hooks/post-receive"))
    A.conferir("q2: interrompido (saída %s), e a saída diz que foi enviado" % p.returncode,
               p.returncode != 0 and "Foi enviado" in e and "DO BETO" in cena.plano_no_servidor(), o + e)


def limpeza_do_git_ao_fundo_nao_segura_a_saida(cena):
    beto = cena.beto
    novo_caso(cena, "(q3) o git deixa a limpeza rodando ao fundo depois do fetch")
    A.exigir(beto.assumir(2), "assume")
    fim = os.path.join(cena.raiz, "fim-da-limpeza")
    no_git(cena, beto, "*fetch\\ -q\\ origin*",
           "( (n=0; while [ ! -e %s ] && [ $n -lt 60 ]; do n=$((n + 1)); sleep 1; done; : > %s) "
           "< /dev/null > /dev/null 2>&1 &)" % (shlex.quote(fim + ".pode"), shlex.quote(fim)))
    c, o, e = beto.frentes("comunicar", "todas", "DO BETO")
    A.conferir("q3: o comunicar devolve o id (saída %s) sem esperar a limpeza" % c,
               c == 0 and re.fullmatch(r"C-\S+\n", o) and not os.path.exists(fim), o + e)
    A.gravar(cena.raiz, "fim-da-limpeza.pode", "")


CASOS = (historico_refeito, link_para_fora, script_alterado, segredo_no_plano, servidor_nao_confirmado,
         variaveis_herdadas, emenda_nao_enviada, outro_salvo_nao_enviado, comunicados_do_servidor,
         nome_que_sai_da_pasta, dono_do_servidor, pode_sair_do_servidor, recados_com_o_plano_por_salvar, servidor_fora,
         servidor_que_anda, sinal_no_envio, controles, nota_solta, pessoa_no_meio, antes_do_envio, nunca_salvo,
         servidor_vazio, juncao_por_terminar, depois_do_aceite, autor_e_versao, segunda_frente, recado_nao_publica,
         mistura, o_outro_no_meio, recado_no_meio, recados_juntos, rascunho_na_copia, recado_nao_trazido,
         copia_velha_no_codigo, arquivo_da_maquina_nao_e_sobrescrito, arquivo_do_codigo_na_pasta_do_ambiente,
         plano_velho_so_no_codigo, nome_que_nao_vira_branch,
         faixa_le_o_servidor_sem_escrever_na_pasta, anotacao_a_mao_segura_o_recado,
         conflito_em_outro_arquivo_nao_segura_o_recado, um_dev_sem_servidor_comunica_calado,
         um_dev_conta_so_os_planos_da_pasta, pode_sair_recusa_plano_que_o_servidor_nao_tem,
         ctrl_c_depois_do_aceite_diz_que_foi_enviado, arquivo_que_o_git_nao_mostra_e_pulado,
         servidor_que_nao_se_le_nao_passa_por_vazio, limpeza_do_git_ao_fundo_nao_segura_a_saida,
         faixa_nao_se_cala_com_o_plano_quebrado_no_servidor, faixa_nao_recusa_plano_bom,
         recado_mudado_no_servidor_nao_segura_o_daqui)


def ataques(tmp):
    cena = A.Cena(tmp)
    cena.publicar()
    A.exigir(cena.beto.amb("receber"), "receber")
    cena.guardar()
    for caso in CASOS:
        if not PEDIDOS or caso.__name__ in PEDIDOS:
            caso(cena)


if __name__ == "__main__":
    PEDIDOS = sys.argv[1:]  # os nomes dos casos a rodar; sem nenhum, todos
    if set(PEDIDOS) - {caso.__name__ for caso in CASOS}:
        sys.exit("caso que não existe: " + " ".join(PEDIDOS))
    sys.exit(A.provar("frentes-aparte-ataques", (ataques,)))
