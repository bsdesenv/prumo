#!/usr/bin/env python3
"""Ana e Beto dividem um plano com o ambiente à parte: o dia dos dois, os dois assumindo ao mesmo tempo, e o dia
inteiro numa história só, do texto gerado ao plano igual nos dois lados.

A cena é a de frentes-aparte/apoio.py, montada uma vez; cada história parte dela.
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "frentes-aparte"))
import apoio as A  # noqa: E402

PROMPT = A.PASTA + "/frente-%d/prompt.md"
CRIAR, RELATORIO = "src/pedidos/criar.ts", "src/relatorio/relatorio.ts"
TERCEIRA = """
### T-004 — Extrato [pendente]
- refs: AC-003
- depende: T-001
- escreve: src/relatorio/extrato.ts
- possui: -
- le: ContratoPedido
- contexto: -
- prova: o extrato lista o pedido
- verifica: npm test -- t-004
- executor: mecanico
- frente: 3
"""


def devs(texto):
    return re.findall(r"(?m)^dev_\d.*$", texto)


def concluir(quem, tarefa, frente, linha):
    """A tarefa marcada [concluida] e uma linha na `### Frente <n>` da `## Execução`."""
    texto = re.sub(r"(?m)^(### %s .*)\[pendente\]$" % tarefa, r"\1[concluida]", quem.ler())
    cab = "### Frente %d\n" % frente
    i = texto.index(cab, texto.index("## Execução")) + len(cab)
    A.gravar(quem.raiz, A.PLANO, texto[:i] + "\n- " + linha + "\n" + texto[i:])


def feita(quem, tarefa):
    """A tarefa tem commit no branch daqui, pelo mapa que o gancho grava. É o que a sessão que retoma olha."""
    mapa = [linha.split("\t") for linha in A.ler(os.path.join(quem.raiz, ".git", "prumo", "mapa")).splitlines()]
    return any(m[0] == tarefa and quem.rodar("git", "merge-base", "--is-ancestor", m[1], "HEAD")[0] == 0 for m in mapa)


def dia_dos_dois(cena):
    ana, beto = cena.ana, cena.beto
    cena.publicar()
    codigo_antes = cena.no_codigo("rev-parse", "desenv")
    print("== os dois assumem, sem rodar o receber à mão ==")
    c, o, e = ana.assumir(1)
    A.conferir("Ana assume a frente 1 (saída 0)", c == 0, o + e)
    A.conferir("a saída padrão é só o prompt", o.strip() == ana.ler(PROMPT % 1).strip(), o[:600])
    A.conferir("fundação concluída sem commit no mapa: assume e avisa", "não achei em origin/desenv o commit de: T-001" in e, e)
    c, o, e = beto.assumir(2)
    A.conferir("Beto assume a frente 2 sem receber à mão, e a saída é o prompt dele",
               c == 0 and o.strip() == beto.ler(PROMPT % 2).strip(), o + e)
    A.conferir("Beto vê os dois donos no plano", devs(beto.ler()) == ["dev_1: Ana", "dev_2: Beto"], devs(beto.ler()))
    quem = cena.no_ambiente("log", "-2", "--format=%an <%ae> %s", "main").splitlines()
    A.conferir("o servidor do ambiente tem os dois commits, cada um do seu autor",
               quem == ["%s <%s@exemplo.test> docs(plans): %s assume a frente %s.%d" % (n, n.lower(), n, A.P, f)
                        for n, f in (("Beto", 2), ("Ana", 1))], quem)
    nomes = cena.no_ambiente("show", "--name-only", "--format=", "main").split()
    A.conferir("o commit leva só o plano e a pasta dele", nomes and all(n.startswith(A.PASTA) for n in nomes), nomes)
    corpo = cena.no_ambiente("log", "-1", "--format=%B", "main")
    A.conferir("o commit leva os rodapés da ponte", all(k in corpo for k in ("Plano: ", "Frente: ", "Codigo-HEAD: ")),
               corpo)
    A.conferir("o servidor do código não ganhou commit", cena.no_codigo("rev-parse", "desenv") == codigo_antes)
    for quem, frente in ((ana, 1), (beto, 2)):
        A.conferir("%s: branch da frente, sem sobra na pasta" % quem.nome,
                   quem.git("branch", "--show-current") == "frente/%s.%d" % (A.P, frente) and quem.limpo() == ("", ""),
                   (quem.git("branch", "--show-current"), quem.limpo()))
        A.conferir("%s: um worktree só e TMPDIR vazio" % quem.nome,
                   len(quem.git("worktree", "list").splitlines()) == 1 and not os.listdir(quem.env["TMPDIR"]),
                   (quem.git("worktree", "list"), os.listdir(quem.env["TMPDIR"])))
    A.conferir("o shell chamou o ambiente pelo npx do prumo",
               any(re.fullmatch(r"--yes @bsdesenv/prumo(@[\d.]+)? ambiente receber", x) for x in ana.chamadas())
               and ana.envios(), ana.chamadas())

    # o dono que roda de novo só recebe o texto; com o commit da fundação no mapa, sem o aviso
    A.gravar(ana.raiz, A.MAPA, "T-001\t%s\n" % codigo_antes, "a")
    antes = cena.no_ambiente("rev-parse", "main")
    c, o, e = ana.assumir(1)
    A.conferir("Ana roda de novo: saída 0 e o texto", c == 0 and o.strip() == ana.ler(PROMPT % 1).strip(), o + e)
    A.conferir("com o commit da fundação em origin, sem aviso", "aviso: a fundação" not in e, e)
    A.conferir("e o servidor não mudou", cena.no_ambiente("rev-parse", "main") == antes)
    ana.salvar_e_enviar()

    print("== a versão do kit.json ==")
    falsa = os.path.join(beto.raiz, "kit-prova")
    comum = os.path.join(beto.raiz, "spec/_fontes/frentes/comum.sh")
    os.makedirs(falsa)
    for versao, esperada in ((None, "1.9.1"), ("v9.8.7", "9.8.7"), ("v9.8.7-3-gabc", "9.8.7"), ("v1.8.1", "1.9.1"),
                             ("v1.10.0", "1.10.0")):
        if versao:
            A.gravar(falsa, "spec/_fontes/kit.json", '{\n  "versao": "%s"\n}\n' % versao)
        beto.rodar("/bin/sh", "-c", '. "$1"; RAIZ=$2; amb estado', "sh", comum, falsa)
        A.conferir("versao %s chama a %s" % (versao, esperada),
                   beto.chamadas()[-1] == "--yes @bsdesenv/prumo@%s ambiente estado" % esperada, beto.chamadas()[-1])
    for dirpath, _, nomes in list(os.walk(falsa, topdown=False)):
        for nome in nomes:
            os.remove(os.path.join(dirpath, nome))
        os.rmdir(dirpath)

    print("== os recados ==")
    c, o, e = beto.frentes("comunicar", A.P + ".1", "mudei o contrato do pedido")
    A.conferir("Beto comunica: saída 0 e a saída padrão é só o id",
               c == 0 and re.fullmatch(r"C-\d{6}-\d{4}-\S+\n", o), o + e)
    A.conferir("o comunicado foi ao servidor, calado",
               "mudei o contrato" in cena.plano_no_servidor() and e == "" and beto.limpo()[0] == "", e)
    c, o, e = ana.frentes("comunicados")
    A.conferir("Ana lê sem receber à mão", c == 0 and "mudei o contrato" in o, o + e)
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    c, o, e = beto.frentes("comunicar", "todas", "com o servidor fora")
    A.conferir("sem servidor: saída 0, só o id, e diz que ficou aqui",
               c == 0 and re.fullmatch(r"C-\S+\n", o) and "está gravado aqui" in e and "com o servidor fora" in beto.ler(),
               o + e)
    c, o, e = ana.frentes("comunicados")
    A.conferir("sem servidor: comunicados avisa e mostra o que há",
               c == 0 and "mostro o que há aqui" in e and o.strip(), o + e)
    os.rename(cena.ambiente + ".fora", cena.ambiente)

    print("== as outras partes seguem: os dois no mesmo plano e no código ==")
    A.exigir(ana.amb("receber"), "receber")
    A.exigir(beto.amb("receber"), "receber")
    concluir(ana, "T-002", 1, "T-002: o pedido é criado, por Ana.")
    concluir(beto, "T-003", 2, "T-003: o relatório lista o pedido, por Beto.")
    for quem in (ana, beto):
        A.exigir(quem.amb("salvar"), "salvar")
        c, s = quem.amb("enviar")
        A.conferir("%s salva e envia" % quem.nome, c == 0, s)
    A.exigir(ana.amb("receber"), "receber")
    A.conferir("os dois ficam com o mesmo plano, sem marca de conflito",
               ana.ler() == beto.ler() and "<<<<<<<" not in ana.ler())
    A.conferir("as duas tarefas concluídas e as duas linhas de execução",
               ana.ler().count("[concluida]") == 3 and "por Ana" in ana.ler() and "por Beto" in ana.ler())
    for quem, arq, tarefa in ((ana, CRIAR, "T-002"), (beto, RELATORIO, "T-003")):
        A.gravar(quem.raiz, arq, "export const x = 1\n", "a")
        quem.git("add", arq)
        for a in (("commit", "-q", "-m", "feat: muda"), ("pull", "-q", "--rebase", "origin", "desenv"),
                  ("push", "-q", "origin", "HEAD:desenv")):
            c, o, e = quem.rodar("git", *a, env={"PRUMO_TAREFA": tarefa})
            A.conferir("%s: git %s" % (quem.nome, a[0]), c == 0, o + e)
            A.conferir("%s: depois do git %s, o mapa daqui diz que a %s está feita" % (quem.nome, a[0], tarefa),
                       feita(quem, tarefa))
    for quem in (ana, beto):
        A.exigir(quem.amb("salvar"), "salvar")
        c, s = quem.amb("enviar")
        A.conferir("%s leva o mapa de tarefas" % quem.nome, c == 0, s)
    mapa = cena.no_ambiente("show", "main:" + A.MAPA)
    A.conferir("o mapa do servidor tem as linhas dos dois",
               all(t in mapa for t in ("T-001\t", "T-002\t", "T-003\t")), mapa)
    A.conferir("o código dos dois está no servidor",
               len(cena.no_codigo("log", "--format=%h", "desenv").splitlines()) == 3)


def disputa(cena):
    """3 vezes a mesma frente, 3 vezes frentes diferentes, sem dono no começo de cada rodada."""
    ana, beto = cena.ana, cena.beto
    for rodada in ["mesma%d" % i for i in (1, 2, 3)] + ["outras%d" % i for i in (1, 2, 3)]:
        mesma = rodada.startswith("mesma")
        cena.restaurar()
        cena.publicar()
        A.exigir(beto.amb("receber"), "receber")
        alvos = (1, 1) if mesma else (1, 2)
        antes = [q.envios() for q in (ana, beto)]
        processos = [subprocess.Popen(["/bin/sh", A.FR, "assumir", "%s.%d" % (A.P, n), "--nome", q.nome], cwd=q.raiz,
                                      env=q.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, universal_newlines=True)
                     for q, n in zip((ana, beto), alvos)]
        saidas = [p.communicate(timeout=110) for p in processos]
        codigos = [p.returncode for p in processos]
        texto = cena.plano_no_servidor()
        donos = devs(texto)
        print("%s: saídas %s, envios tentados %s, donos no servidor %s"
              % (rodada, codigos, [q.envios() - a for q, a in zip((ana, beto), antes)], donos))
        A.conferir(rodada + ": o dono no servidor é quem saiu 0, um por frente",
                   sorted(donos) == sorted("dev_%d: %s" % (n, q.nome)
                                           for q, n, c in zip((ana, beto), alvos, codigos) if c == 0), saidas)
        if mesma:
            A.conferir(rodada + ": um 0 e um 1 com 'está com'",
                       sorted(codigos) == [0, 1] and any("está com" in o + e for (o, e), c in zip(saidas, codigos) if c),
                       saidas)
        else:
            A.conferir(rodada + ": os dois saem 0", codigos == [0, 0], saidas)
        A.conferir(rodada + ": sem marca de conflito", not any("<<<<<<<" in t for t in (texto, ana.ler(), beto.ler())))
        for q, c in zip((ana, beto), codigos):
            arvores = [q.git("worktree", "list"), q.git("--git-dir", q.gd(), "worktree", "list")]
            A.conferir("%s: %s sem sobra na pasta, no TMPDIR nem em worktree" % (rodada, q.nome),
                       q.limpo() == ("", "") and not os.listdir(q.env["TMPDIR"])
                       and all(len(a.splitlines()) == 1 for a in arvores),
                       (q.limpo(), os.listdir(q.env["TMPDIR"]), arvores))
            if c:
                cabeca = q.sobreposto("rev-parse", "HEAD")
                A.conferir(rodada + ": quem perdeu fica sem mudança própria e em desenv",
                           cabeca in cena.no_ambiente("rev-list", "main").split()
                           and q.git("branch", "--show-current") == "desenv", cabeca)


def vazamentos(cena):
    """O que o repositório do código mostra de plano, de frente, de tarefa ou do ambiente, em tudo o que recebeu."""
    ambiente = cena.no_ambiente("ls-tree", "-r", "--name-only", "main").splitlines()
    refs = cena.no_codigo("for-each-ref", "--format=%(refname)").splitlines()
    arvore, textos = [], []
    for commit in cena.no_codigo("rev-list", "--all").split():
        textos.append(cena.no_codigo("log", "-1", "--format=%an%n%B", commit))
        for caminho in cena.no_codigo("ls-tree", "-r", "--name-only", commit).splitlines():
            arvore.append(caminho)
            textos.append(cena.no_codigo("show", "%s:%s" % (commit, caminho)))
    marca = re.compile(r"(?i)%s|\bfrente\b|\bT-\d{3}\b" % re.escape(A.P))
    achados = [t for t in refs + arvore + textos if marca.search(t)]
    achados += [c for c in arvore if c in ambiente or c.startswith(("docs/", "spec/", ".claude", ".opencode"))]
    return refs, achados


def dia_inteiro(cena):
    ana, beto = cena.ana, cena.beto
    n = "o dia inteiro: "
    print("== o dia inteiro ==")
    cena.publicar()
    A.conferir(n + "a Ana gera os textos, salva e envia",
               all(cena.no_ambiente("show", "main:" + PROMPT % f) for f in (1, 2)) and ana.limpo() == ("", ""),
               ana.limpo())
    for quem, frente in ((ana, 1), (beto, 2)):
        c, o, e = quem.assumir(frente)
        A.conferir(n + "%s assume a frente %d" % (quem.nome, frente), c == 0, o + e)

    for quem, arq, tarefa in ((ana, CRIAR, "T-002"), (beto, RELATORIO, "T-003")):
        A.gravar(quem.raiz, arq, "export const %s = 1\n" % quem.nome.lower(), "a")
        quem.git("add", arq)
        passos = (("commit", "-q", "-m", "feat: muda o pedido de " + quem.nome), ("fetch", "-q"),
                  ("rebase", "--autostash", "origin/desenv"), ("push", "-q", "origin", "HEAD:desenv"))
        for a in passos:
            c, o, e = quem.rodar("git", *a, env={"PRUMO_TAREFA": tarefa})
            A.conferir(n + "%s: git %s" % (quem.nome, a[0]), c == 0, o + e)

    antes = beto.git("rev-parse", "HEAD")
    A.gravar(beto.raiz, CRIAR, "// do Beto, no arquivo da Ana\n", "a")
    beto.git("add", CRIAR)
    c, o, e = beto.rodar("git", "commit", "-q", "-m", "feat: invade", env={"PRUMO_TAREFA": "T-003"})
    A.conferir(n + "o pre-commit barra o Beto no arquivo da Ana",
               c != 0 and CRIAR in o + e and A.P + ".1" in o + e and beto.git("rev-parse", "HEAD") == antes, o + e)
    beto.git("restore", "--staged", "--worktree", CRIAR)

    recado = "o contrato do pedido ganhou o campo total"
    os.rename(cena.ambiente, cena.ambiente + ".fora")
    c, o, e = ana.frentes("comunicar", A.P + ".2", recado)
    A.conferir(n + "a Ana escreve o recado com o servidor do ambiente fora do ar",
               c == 0 and "está gravado aqui" in e and recado in ana.ler(), o + e)
    c, o, e = beto.frentes("comunicados")
    A.conferir(n + "o Beto olha e não vê", c == 0 and recado not in o and "mostro o que há aqui" in e, o + e)
    os.rename(cena.ambiente + ".fora", cena.ambiente)
    A.exigir(ana.amb("salvar"), "salvar")
    c, s = ana.amb("enviar")
    A.conferir(n + "o servidor volta e a Ana salva e envia, como o aviso disse",
               c == 0 and recado in cena.plano_no_servidor(), s)
    c, o, e = beto.frentes("comunicados")
    A.conferir(n + "o Beto olha e vê", c == 0 and o.count(recado) == 1, o + e)
    c, o, e = beto.frentes("comunicados")
    A.conferir(n + "e não vê de novo", c == 0 and recado not in o, o + e)

    concluir(ana, "T-002", 1, "T-002: o pedido é criado, por Ana.")
    concluir(beto, "T-003", 2, "T-003: o relatório lista o pedido, por Beto.")
    for quem in (ana, beto):
        c, s = quem.amb("salvar")
        A.conferir(n + "%s salva" % quem.nome, c == 0, s)
        c, s = quem.amb("enviar")
        A.conferir(n + "%s envia" % quem.nome, c == 0, s)
    c, s = ana.amb("receber")
    A.conferir(n + "a Ana recebe o do Beto", c == 0, s)
    A.conferir(n + "o plano é o mesmo nos dois lados e no servidor, sem marca de conflito",
               ana.ler() == beto.ler() == cena.plano_no_servidor() + "\n" and "<<<<<<<" not in ana.ler(), ana.ler()[-900:])
    A.conferir(n + "com o que cada um gravou", all(t in ana.ler() for t in (recado, "por Ana.", "por Beto."))
               and ana.ler().count("[concluida]") == 3, ana.ler()[-900:])
    A.conferir(n + "o mapa é o mesmo nos dois lados, com a tarefa de cada um, sem marca de conflito",
               ana.ler(A.MAPA) == beto.ler(A.MAPA) and "<<<<<<<" not in ana.ler(A.MAPA)
               and sorted(x.split("\t")[0] for x in ana.ler(A.MAPA).splitlines()) == ["T-002", "T-003"],
               (ana.ler(A.MAPA), beto.ler(A.MAPA)))
    refs, achados = vazamentos(cena)
    A.conferir(n + "o repositório do código não tem nome de plano, de frente, de tarefa nem arquivo do ambiente",
               refs == ["refs/heads/desenv"] and not achados, (refs, achados[:5]))


def tres_frentes(quem):
    """O plano daqui ganha uma terceira frente, e os três prompts são gerados. Devolve o texto de duas frentes."""
    duas = quem.ler()
    tres = duas.replace("devs: 2", "devs: 3").replace("- frente: 2\n```", "- frente: 2\n" + TERCEIRA + "```")
    orientacao = "### Frente 3\nobjetivo: a frente 3.\nda fundação: o contrato do pedido.\ncuidado: -\n\n"
    A.gravar(quem.raiz, A.PLANO, tres.replace("## Comunicados", orientacao + "## Comunicados"))
    A.exigir(quem.frentes("prompts", A.PLANO), "prompts de três frentes")
    return duas


def prompt_que_saiu(cena):
    """O plano perde a frente 3: o prompt dela sai da pasta e do ambiente, e o salvar não o traz de volta. O que o
    ambiente não tem igual fica na pasta, com o aviso, e a falha do ambiente não apaga por fora."""
    ana = cena.ana
    orfao = PROMPT % 3
    disco, restam = os.path.join(ana.raiz, orfao), "".join(PROMPT % f + "\n" for f in (1, 2))
    npx = os.path.join(ana.base, "bin", "npx")
    bom = A.ler(npx)

    def no_ambiente():
        return ana.sobreposto("ls-tree", "-r", "--name-only", "HEAD").splitlines()

    def perder_a_terceira():
        duas = tres_frentes(ana)
        A.exigir(ana.amb("salvar"), "salvar as três frentes")
        A.conferir("o prompt da terceira frente está no ambiente", orfao in no_ambiente(), no_ambiente())
        A.gravar(ana.raiz, A.PLANO, duas)

    def sem_ambiente():
        A.gravar(ana.base, "bin/npx", "#!/bin/sh\necho 'sem rede' >&2\nexit 1\n")
        c, o, e = ana.frentes("prompts", A.PLANO)
        A.gravar(ana.base, "bin/npx", bom)
        return c, o, e

    duas = tres_frentes(ana)
    A.gravar(ana.raiz, A.PLANO, duas)
    antes = ana.chamadas()
    c, o, e = ana.frentes("prompts", A.PLANO)
    aviso = "prompts: o %s fica: o git ainda não guarda o que está nele." % orfao
    A.conferir("o órfão que o ambiente não tem fica, com o aviso, sem chamar o ambiente",
               c == 0 and o == restam and aviso in e and os.path.isfile(disco) and ana.chamadas() == antes, (c, o, e))

    perder_a_terceira()
    c, o, e = sem_ambiente()
    A.conferir("com o ambiente falhando, o prompts sai 1, diz o que não saiu e não apaga por fora",
               c == 1 and o == restam and "o prompt órfão %s não saiu do ambiente: sem rede" % orfao in e
               and os.path.isfile(disco), (c, o, e))
    c, o, e = ana.frentes("prompts", A.PLANO)
    rc, saida = ana.amb("salvar")
    A.conferir("o prompt da frente que saiu continua fora depois do salvar",
               c == 0 and o == restam and rc == 0 and not os.path.exists(disco) and orfao not in no_ambiente()
               and ana.frentes("prompts", "--conferir", A.PLANO)[0] == 0, o + e + saida)

    perder_a_terceira()
    A.gravar(ana.raiz, orfao, "anotação da Ana\n", "a")
    antes = ana.chamadas()
    c, o, e = ana.frentes("prompts", A.PLANO)
    A.conferir("o órfão editado e não salvo fica como está, sem chamar o ambiente",
               c == 0 and o == restam and aviso in e and "anotação da Ana" in ana.ler(orfao)
               and ana.chamadas() == antes, (c, o, e))
    A.exigir(ana.amb("salvar"), "salvar a anotação")
    c, o, e = ana.frentes("prompts", A.PLANO)
    A.conferir("salva a edição, o órfão sai, e ela fica no histórico do ambiente",
               c == 0 and o == restam and not os.path.exists(disco) and orfao not in no_ambiente()
               and "+anotação da Ana" in ana.sobreposto("log", "-p", "--", orfao), (c, o, e))

    print("== mutação: o órfão sai só da pasta ==")
    perder_a_terceira()
    peca = "spec/_fontes/frentes/prompts.sh"
    certa, mutada = ana.ler(peca), 'if false; then'
    A.gravar(ana.raiz, peca, certa.replace('if plano_a_parte "$_o_rel"; then', mutada))
    c, o, e = ana.frentes("prompts", A.PLANO)
    fora = not os.path.exists(disco)
    rc, saida = ana.amb("salvar")
    A.conferir("com o rm no lugar do salvar --apagar, o salvar traz o órfão de volta e o --conferir reprova",
               mutada in ana.ler(peca) and c == 0 and fora and rc == 0 and os.path.isfile(disco)
               and ana.frentes("prompts", "--conferir", A.PLANO)[0] == 1, o + e + saida)


def um_dev_so(cena):
    """O plano cai para um dev: os dois prompts e o README saem da pasta, do ambiente e do servidor, também com as
    variáveis que o git do código deixa num gancho."""
    ana = cena.ana
    prompts, readme = [PROMPT % f for f in (1, 2)], A.PASTA + "/README.md"
    A.gravar(ana.raiz, A.PLANO, tres_frentes(ana).replace("devs: 2", "devs: 1"))
    A.exigir(ana.amb("salvar"), "salvar o plano de um dev")
    c, o, e = ana.frentes("prompts", "--conferir", A.PLANO)
    A.conferir("com um dev só, o --conferir reprova os prompts e o README que sobraram",
               c == 1 and all("prompt órfão: %s. Rode:" % p in o for p in prompts)
               and "README órfão: %s. Rode:" % readme in o, (c, o, e))
    do_gancho = {"GIT_INDEX_FILE": os.path.join(ana.raiz, ".git", "index"),
                 "GIT_OBJECT_DIRECTORY": os.path.join(ana.raiz, ".git", "objects")}
    c, o, e = ana.frentes("prompts", A.PLANO, env=do_gancho)
    rc, saida = ana.amb("salvar")
    ana.salvar_e_enviar()
    no_ambiente = ana.sobreposto("ls-tree", "-r", "--name-only", "HEAD").splitlines()
    no_servidor = A.git_no(cena.ambiente, "ls-tree", "-r", "--name-only", "main").splitlines()
    A.conferir("e o prompts os tira do ambiente e do servidor, e o salvar não os traz de volta",
               c == 0 and o == "um dev só: sem prompt\n" and rc == 0 and A.PLANO in no_servidor
               and not any(os.path.exists(os.path.join(ana.raiz, p)) or p in no_ambiente or p in no_servidor
                           for p in prompts + [readme])
               and ana.frentes("prompts", "--conferir", A.PLANO)[0] == 0, (c, o, e, saida))


def duas_para_um(cena):
    """Ana com os textos de duas frentes salvos no ambiente e o plano já de um dev."""
    ana = cena.ana
    A.exigir(ana.frentes("prompts", A.PLANO), "prompts de duas frentes")
    A.exigir(ana.amb("salvar"), "salvar as duas frentes")
    A.gravar(ana.raiz, A.PLANO, ana.ler().replace("devs: 2", "devs: 1"))
    return ana


def fica(ana, prompt, motivo):
    """O prompts e o --conferir depois dele: o arquivo fica, com o motivo, e nenhum dos dois reprova."""
    c, o, e = ana.frentes("prompts", A.PLANO)
    cc, co, ce = ana.frentes("prompts", "--conferir", A.PLANO)
    aviso = "prompts: o %s fica: %s" % (prompt, motivo)
    A.conferir("o prompts diz o arquivo que fica e o motivo: " + aviso,
               c == 0 and aviso in e and cc == 0 and aviso in ce and "órfão" not in co, (c, o, e, cc, co, ce))


def link_e_escrito_a_mao(cena):
    """O link para uma pasta de fora e o prompt escrito à mão, nunca salvo, ficam; o que o ambiente guarda sai."""
    ana = duas_para_um(cena)
    sete, nove, fora = PROMPT % 7, PROMPT % 9, os.path.join(ana.base, "fora")
    A.gravar(fora, "prompt.md", "de fora\n")
    os.symlink(fora, os.path.join(ana.raiz, os.path.dirname(sete)))
    A.gravar(ana.raiz, nove, "escrito à mão\n")
    fica(ana, sete, "é um link")
    fica(ana, nove, "o git ainda não guarda")
    A.conferir("o arquivo de fora do projeto e o escrito à mão continuam lá",
               os.path.isfile(os.path.join(fora, "prompt.md"))
               and os.path.isfile(os.path.join(ana.raiz, nove)) and ana.ler(nove) == "escrito à mão\n")
    A.conferir("o README que o ambiente guarda igual sai",
               not os.path.exists(os.path.join(ana.raiz, A.PASTA, "README.md")))


def nota_sem_salvar(cena):
    ana = duas_para_um(cena)
    um = PROMPT % 1
    A.gravar(ana.raiz, um, "minha nota\n", "a")
    fica(ana, um, "o git ainda não guarda")
    A.conferir("a nota sem salvar continua na pasta",
               os.path.isfile(os.path.join(ana.raiz, um)) and "minha nota" in ana.ler(um))


def pasta_salva_que_virou_link(cena):
    """A pasta da frente, salva e igual, vira link para fora: o ambiente a guarda, e mesmo assim fica."""
    ana = duas_para_um(cena)
    dois, fora = PROMPT % 2, os.path.join(ana.base, "fora")
    shutil.move(os.path.join(ana.raiz, os.path.dirname(dois)), fora)
    os.symlink(fora, os.path.join(ana.raiz, os.path.dirname(dois)))
    fica(ana, dois, "é um link")
    A.conferir("o prompt que o link alcança continua fora do projeto", os.path.isfile(os.path.join(fora, "prompt.md")))


def gravar_por_link(cena):
    """Com um link no arquivo, na pasta da frente ou na pasta do plano, o prompts diz qual é, não grava texto nenhum e
    o de fora fica como estava. O recado também não se grava num plano que é link."""
    ana, um = cena.ana, PROMPT % 1
    fora = os.path.join(ana.base, "fora")

    frente = os.path.dirname(PROMPT % 2)
    for rel, destino, arquivo in ((PROMPT % 2, "arquivo.md", "arquivo.md"), (frente, "dois", "dois/prompt.md"),
                                  (A.PASTA, "plano", "plano/frente-1/prompt.md")):
        cena.restaurar()
        A.gravar(fora, arquivo, "de fora\n")
        alvo = os.path.join(ana.raiz, rel)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        os.symlink(os.path.join(fora, destino), alvo)
        c, o, e = ana.frentes("prompts", A.PLANO)
        A.conferir("o prompts recusa o link, diz qual é e não grava: " + rel,
                   c == 1 and "prompts: %s é um link" % rel in e and A.ler(os.path.join(fora, arquivo)) == "de fora\n"
                   and (rel == A.PASTA or not os.path.exists(os.path.join(ana.raiz, um))), (c, o, e))

    cena.restaurar()
    A.exigir(ana.assumir(1), "a Ana assumir a frente 1")
    plano = os.path.join(ana.raiz, A.PLANO)
    de_fora = os.path.join(ana.base, "plano-de-fora.md")
    shutil.move(plano, de_fora)
    os.symlink(de_fora, plano)
    antes = A.ler(de_fora)
    c, o, e = ana.frentes("comunicar", "todas", "recado")
    A.conferir("o comunicar não grava no plano que é link",
               c == 1 and "comunicar: %s é um link" % A.PLANO in e and A.ler(de_fora) == antes, (c, o, e))


def assumir_num_gancho(cena):
    """O assumir com os objetos do git do código na variável, como num gancho: o ambiente segue o dele."""
    beto = cena.beto
    c, o, e = beto.assumir(2, env={"GIT_OBJECT_DIRECTORY": os.path.join(beto.raiz, ".git", "objects")})
    A.conferir("o assumir com GIT_OBJECT_DIRECTORY grava o dono no servidor do ambiente",
               c == 0 and "dev_2: Beto" in cena.plano_no_servidor(), (c, o, e))


def nao_troca_o_que_e_da_pessoa(cena):
    """À parte, como no projeto: gerar de novo sem salvar passa; a nota não salva e o README da pessoa não se trocam."""
    ana, um, readme = cena.ana, PROMPT % 1, A.PASTA + "/README.md"

    def orientar(de, para):
        A.gravar(ana.raiz, A.PLANO, ana.ler().replace("cuidado: %s\n" % de, "cuidado: %s\n" % para))

    def recusa(nome, arquivo, motivo):
        antes = ana.ler(arquivo)
        c, o, e = ana.frentes("prompts", A.PLANO)
        A.conferir(nome, c == 1 and "não gravei nada" in e and "  %s: %s" % (arquivo, motivo) in e
                   and ana.ler(arquivo) == antes, (c, o, e))

    A.exigir(ana.frentes("prompts", A.PLANO), "prompts")
    orientar("-", "outro.")
    c, o, e = ana.frentes("prompts", A.PLANO)
    A.conferir("gerar duas vezes sem salvar passa", c == 0 and "outro." in ana.ler(um), (c, o, e))
    A.gravar(ana.raiz, um, "minha nota\n", "a")
    orientar("outro.", "terceiro.")
    recusa("a nota não salva recusa a troca", um, "tem mudança")
    for devs in ((2, 1), (1, 2)):
        A.gravar(ana.raiz, A.PLANO, ana.ler().replace("devs: %d" % devs[0], "devs: %d" % devs[1]))
        if devs[1] == 1:
            A.exigir(ana.frentes("prompts", A.PLANO), "prompts de um dev")
    recusa("de duas para uma e de volta, a nota continua", um, "tem mudança")
    A.exigir(ana.amb("salvar"), "salvar a nota")
    c, o, e = ana.frentes("prompts", A.PLANO)
    A.conferir("editado e salvo, o prompt é trocado", c == 0 and "minha nota" not in ana.ler(um), (c, o, e))
    registro = os.path.join(ana.raiz, ".git", "prumo-textos")
    A.conferir("o registro dos textos gravados fica no git-dir do projeto", os.path.isfile(registro), registro)
    if os.path.isfile(registro):
        os.remove(registro)
    orientar("terceiro.", "quarto.")
    recusa("sem o registro, o gerado e não salvo não se troca", um, "tem mudança")

    cena.restaurar()
    A.gravar(ana.raiz, readme, "# minhas notas\n")
    recusa("o README da pessoa, nunca salvo, não se troca", readme, "é seu")
    A.exigir(ana.amb("salvar"), "salvar o README da pessoa")
    recusa("o README da pessoa, salvo, também não", readme, "é seu")
    c, o, e = ana.frentes("prompts", "--conferir", A.PLANO)
    A.conferir("o --conferir diz que o README é dela e não o chama de velho",
               "é seu (não tem a linha do gerador)" in e and "README velho" not in o, (c, o, e))


def assumir_de_novo_com_texto_velho_no_servidor(cena):
    """A emenda foi ao servidor sem os textos de novo, e os textos novos estão salvos e não enviados: o dono que repete
    o assumir recebe o prompt, porque a cópia temporária do assumir não tem nada da pessoa."""
    ana = cena.ana
    A.exigir(ana.assumir(1), "a Ana assumir")
    A.gravar(ana.raiz, A.PLANO, ana.ler().replace("cuidado: -\n", "cuidado: emenda.\n"))
    ana.salvar_e_enviar()
    A.exigir(ana.frentes("prompts", A.PLANO), "prompts da emenda")
    A.exigir(ana.amb("salvar"), "salvar os textos da emenda")
    c, o, e = ana.assumir(1)
    A.conferir("o dono que repete o assumir recebe o prompt", c == 0 and "emenda." in o, (c, o, e))


def assumir_um_plano_que_encolheu(cena):
    """Três frentes salvas e enviadas, e o plano volta a duas sem o prompts: o assumir não tenta tirar o órfão do
    ambiente pela cópia temporária."""
    ana = cena.ana
    duas = tres_frentes(ana)
    ana.salvar_e_enviar()
    A.gravar(ana.raiz, A.PLANO, duas)
    ana.salvar_e_enviar()
    c, o, e = ana.assumir(1)
    A.conferir("o assumir de um plano que encolheu entrega o prompt e grava o dono",
               c == 0 and "# Prompt da frente %s.1" % A.P in o and "dev_1: Ana" in cena.plano_no_servidor(), (c, o, e))


def historias(tmp):
    cena = A.Cena(tmp)
    cena.guardar()
    for historia in (dia_dos_dois, disputa, dia_inteiro, prompt_que_saiu, um_dev_so, link_e_escrito_a_mao,
                     nota_sem_salvar, pasta_salva_que_virou_link, gravar_por_link, assumir_num_gancho,
                     nao_troca_o_que_e_da_pessoa, assumir_de_novo_com_texto_velho_no_servidor,
                     assumir_um_plano_que_encolheu):
        cena.restaurar()
        historia(cena)


if __name__ == "__main__":
    sys.exit(A.provar("frentes-aparte", (historias,)))
