#!/usr/bin/env python3
"""Prova do receber e do enviar do prumo ambiente (instalador/ambiente/troca.py, AC-2308, AC-2312, AC-2313).

O servidor é um repositório bare local: nada vai à rede. O HOME e o GIT_CONFIG_GLOBAL ficam num tempdir, e o
ambiente do processo é restaurado no fim. Os segredos de prova são montados em tempo de execução, por
concatenação, para o repositório público não guardar um literal que a proteção de push barraria.
"""
import contextlib
import io
import os
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

from instalador import problemas as PB
from instalador import destinos as D  # noqa: E402
from instalador.ambiente import local as L  # noqa: E402
from instalador.ambiente import publicar as P  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente import troca as T  # noqa: E402
from instalador.ambiente import portao  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

FALHAS = []
VARS = ("HOME", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
        "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")
IDENTIDADE = {"GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@exemplo.test",
              "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@exemplo.test"}
# Spec junto com o código, os planos à parte: o que sai ao sobreposto é docs/plans/ (o "Personalizado").
SPEC_PROJETO = {"spec": D.PROJETO, "planos": D.APARTE, "agente": D.MAQUINA, "instrucoes": D.MAQUINA}
PLANO = "docs/plans/151226-x.md"
AWS = "AK" + "IA" + "IOSFODNN7" + "EXAMPLE"  # chave AWS de exemplo, montada em tempo de execução
MASCARA_AWS = "AKIA***"
CODIGO = r"""
import sys
sys.path.insert(0, {kit!r})
from instalador.ambiente.troca import AmbienteTroca
rc = AmbienteTroca.enviar(sys.argv[1], aceitar=True)
print("RESULT:%d" % rc, flush=True)
"""


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def sob(gitdir, projeto, *args):
    """O git do sobreposto, rodado na pasta do projeto (o caminho relativo vale a partir dela)."""
    return C.git_sobreposto(gitdir, os.path.realpath(projeto), "-C", os.path.realpath(projeto), *args)


def head(gitdir, projeto):
    return sob(gitdir, projeto, "rev-parse", "HEAD").stdout.strip()


def refs(srv):
    """As refs do servidor: se não mudam, o receber e a recusa não mandaram nada."""
    return git("--git-dir", srv, "for-each-ref", "--format=%(refname) %(objectname)").stdout


def ref_do(srv, nome):
    return git("--git-dir", srv, "rev-parse", "--verify", "-q", nome).stdout.strip()


def escrever(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(dados if isinstance(dados, bytes) else dados.encode("utf-8"))


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def chamar(fn, *args, **kw):
    """A função com a saída capturada: (código, texto)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(*args, **kw)
    return rc, buf.getvalue()


def ambiente(tmp, nome, remoto=True):
    """Um projeto com o sobreposto ligado e, se remoto, o servidor bare local confirmado como 'local'."""
    raiz = os.path.join(tmp, nome)
    projeto = os.path.join(raiz, "app")
    os.makedirs(projeto)
    git("init", "-q", cwd=projeto)
    for rel, texto in {"app.py": "x = 1\n", "CLAUDE.md": "instruções\n", "spec/estado.md": "estado\n"}.items():
        escrever(os.path.join(projeto, rel), texto)
    gitdir = S.criar(projeto, SPEC_PROJETO)
    srv = os.path.join(raiz, "srv", "ambiente.git")
    git("init", "-q", "--bare", srv)
    git("--git-dir", srv, "symbolic-ref", "HEAD", "refs/heads/main")
    if remoto:
        sob(gitdir, projeto, "remote", "add", C.REMOTO, srv)
        escrever(os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO), "local\n")
    return {"projeto": projeto, "gitdir": gitdir, "srv": srv, "raiz": raiz}


def salvar(a, arquivo, conteudo, msg="commit de prova"):
    """Escreve o arquivo do ambiente, põe no índice e commita pelo sobreposto. Devolve o sha."""
    escrever(os.path.join(a["projeto"], arquivo), conteudo)
    sob(a["gitdir"], a["projeto"], "add", "-f", arquivo)
    sob(a["gitdir"], a["projeto"], "commit", "-q", "-m", msg)
    return head(a["gitdir"], a["projeto"])


def publicar(a, arquivo, conteudo, msg="commit de prova"):
    """Commita e envia pelo enviar: o servidor passa a ter o main deste sobreposto."""
    sha = salvar(a, arquivo, conteudo, msg)
    rc, _ = chamar(T.AmbienteTroca.enviar, a["projeto"])
    assert rc == 0, rc
    return sha


def outro_clone(a, nome="outro"):
    """Um segundo dono do servidor: o clone do main, que empurra commits que o sobreposto ainda não tem."""
    pasta = os.path.join(a["raiz"], nome)
    git("clone", "-q", "-b", C.RAMO, a["srv"], pasta)
    return pasta


def empurrar_do_outro(outro, arquivo, conteudo, msg="commit do outro"):
    escrever(os.path.join(outro, arquivo), conteudo)
    git("add", arquivo, cwd=outro)
    git("commit", "-q", "-m", msg, cwd=outro)
    git("push", "-q", "origin", C.RAMO, cwd=outro)


def ler_ate(fd, alvo, prazo=15):
    lido = bytearray()
    fim = time.time() + prazo
    while alvo not in lido and time.time() < fim:
        pronto, _, _ = select.select([fd], [], [], 0.2)
        if not pronto:
            continue
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        lido.extend(bloco)
    return bytes(lido)


def enviar_no_pty(projeto):
    """O enviar --aceitar num terminal de verdade: responde 's' à pergunta e um motivo. Devolve (código, texto)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, "-c", CODIGO.format(kit=AQUI), projeto], dict(os.environ))
    saida = ler_ate(fd, b"(s/N)")
    os.write(fd, b"s\n")
    saida += ler_ate(fd, b"Motivo")
    os.write(fd, b"prova do aceite\n")
    saida += ler_ate(fd, b"RESULT:")
    status, _, _ = driver.encerrar(fd, pid, 15 if b"RESULT:" in saida else 0)
    texto = saida.decode("utf-8", "replace")
    codigo = None
    for linha in texto.splitlines():
        if "RESULT:" in linha:
            codigo = int(linha.split("RESULT:", 1)[1].strip())
    return codigo, texto, (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1)


def recusa_no_terminal(projeto):
    """O enviar sem servidor, num terminal de 80 colunas: o que a tela mostra, sem o retorno de carro."""
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(projeto)
        os.execve(sys.executable, [sys.executable, os.path.join(AQUI, "ambiente.py"), "enviar"],
                  dict(os.environ, COLUMNS="80"))
    _, _, saida = driver.encerrar(fd, pid, 30)  # lê tudo até o filho sair, com prazo
    return saida.decode("utf-8", "replace").replace("\r", "")


def enviar_sem_terminal(projeto):
    """O enviar --aceitar com a entrada fechada, como um pipe: tem de recusar (1)."""
    r = subprocess.run([sys.executable, "-c", CODIGO.format(kit=AQUI), projeto], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, check=False, env=dict(os.environ))
    return r.stdout


def provas_do_receber(tmp):
    # o avanço: o servidor à frente, o local recebe e o servidor fica como estava
    a = ambiente(tmp, "avanco")
    publicar(a, PLANO, b"um\n", "primeiro")
    outro = outro_clone(a)
    empurrar_do_outro(outro, "docs/plans/151226-y.md", b"dois\n", "segundo do outro")
    antes = refs(a["srv"])
    rc, _ = chamar(T.AmbienteTroca.receber, a["projeto"])
    conferir("receber avança por avanço rápido e sai 0", rc == 0)
    conferir("receber põe o local no main do servidor", head(a["gitdir"], a["projeto"]) == ref_do(a["srv"], "refs/heads/main"))
    conferir("receber não mexe nas refs do servidor", refs(a["srv"]) == antes)

    # os dois lados andaram: o receber junta, sem enviar
    salvar(a, "docs/plans/151226-local.md", b"local\n", "commit so local")
    empurrar_do_outro(outro, "docs/plans/151226-outro.md", b"outro\n", "commit so do servidor")
    local_antes, antes = head(a["gitdir"], a["projeto"]), refs(a["srv"])
    rc, texto = chamar(T.AmbienteTroca.receber, a["projeto"])
    pais = sob(a["gitdir"], a["projeto"], "log", "-1", "--format=%P").stdout.split()
    conferir("receber com commits dos dois lados junta e sai 0",
             rc == 0 and pais == [local_antes, ref_do(a["srv"], "refs/heads/main")] and "Juntei" in texto)
    conferir("a junção do receber traz o arquivo do servidor e mantém o daqui",
             ler(os.path.join(a["projeto"], "docs/plans/151226-outro.md")) == "outro\n"
             and ler(os.path.join(a["projeto"], "docs/plans/151226-local.md")) == "local\n")
    conferir("a junção do receber não manda nada", refs(a["srv"]) == antes)

    # a árvore suja: o avanço toca o arquivo que o dev mudou
    b = ambiente(tmp, "suja")
    publicar(b, PLANO, b"um\n", "primeiro")
    outro_b = outro_clone(b)
    empurrar_do_outro(outro_b, PLANO, b"do servidor\n", "mudou o plano")
    escrever(os.path.join(b["projeto"], PLANO), b"mudei aqui, sem salvar\n")
    local_b = head(b["gitdir"], b["projeto"])
    rc, texto = chamar(T.AmbienteTroca.receber, b["projeto"])
    conferir("receber com o arquivo sujo que o avanço tocaria sai 3, com os commits de cada lado",
             rc == 3 and "mudou o plano" in texto)
    conferir("receber com arquivo sujo deixa o local e o arquivo intactos",
             head(b["gitdir"], b["projeto"]) == local_b and ler(os.path.join(b["projeto"], PLANO)) == "mudei aqui, sem salvar\n")

    # o sobreposto ainda sem commit: o avanço vai para o vazio e recebe o main do servidor
    origem = ambiente(tmp, "origem_vazia")
    publicar(origem, PLANO, b"do servidor\n", "inicial do servidor")
    v = ambiente(tmp, "vazio", remoto=False)
    sob(v["gitdir"], v["projeto"], "remote", "add", C.REMOTO, origem["srv"])
    escrever(os.path.join(v["gitdir"], C.ARQ_REMOTO_CONFIRMADO), "local\n")
    rc, _ = chamar(T.AmbienteTroca.receber, v["projeto"])
    conferir("receber num sobreposto sem commit recebe o main e sai 0",
             rc == 0 and head(v["gitdir"], v["projeto"]) == ref_do(origem["srv"], "refs/heads/main"))

    # sem remoto: avisa e sai 0
    c = ambiente(tmp, "sem_remoto", remoto=False)
    rc, texto = chamar(T.AmbienteTroca.receber, c["projeto"])
    conferir("receber sem remoto sai 0 com aviso", rc == 0 and "sem remoto" in texto)
    rc, texto = chamar(T.AmbienteTroca.enviar, c["projeto"])
    conferir("enviar sem servidor sai 1 e traz o passo a passo do GitHub e do GitLab, o remoto, o enviar e o instalar",
             rc == 1 and "o ambiente ainda não tem servidor" in texto and "GitHub" in texto and "GitLab" in texto
             and f"{PB.AMBIENTE} remoto <URL>" in texto and f"{PB.AMBIENTE} enviar" in texto
             and "Usar o ambiente da equipe" in texto and PB.comando(PB.NPX + " instalar") in texto and "não tem remoto" not in texto)

    # No terminal de 80 colunas, a recusa quebra entre palavras: nenhuma linha passa de 80 e a frase fica inteira.
    d = ambiente(tmp, "sem-servidor-tela", remoto=False)
    # O comando fica inteiro na linha dele, e pelo clone o caminho do kit pode passar de 80.
    tela = recusa_no_terminal(d["projeto"])
    frases = [l for l in tela.split("\n") if not l.startswith("   ")]
    conferir("enviar sem servidor num terminal de 80 colunas: nenhuma frase passa de 80 e nenhuma palavra corta",
             all(len(l) <= 80 for l in frases)
             and "o ambiente ainda não tem servidor, e quem escolhe o servidor é você. Para ligar um:"
             in " ".join(l.strip() for l in frases))
    conferir("e o comando de ligar o servidor sai inteiro, numa linha só",
             any(l.startswith("   ") and l.endswith(("ambiente remoto <URL>", "ambiente.py remoto <URL>"))
                 for l in tela.split("\n")))

    # servidor fora: o remoto aponta para um caminho que não existe
    d = ambiente(tmp, "fora")
    sob(d["gitdir"], d["projeto"], "config", f"remote.{C.REMOTO}.url", os.path.join(d["raiz"], "nao-existe.git"))
    rc, _ = chamar(T.AmbienteTroca.receber, d["projeto"])
    conferir("receber com o servidor fora sai 4", rc == 4)


def provas_do_enviar_recusas(tmp):
    # o segredo no arquivo: recusa, o servidor sem a ref, e a saída com o commit, o arquivo:linha e o valor mascarado
    a = ambiente(tmp, "segredo_arquivo")
    sha = salvar(a, PLANO, f"chave = {AWS}\n".encode())
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("enviar recusa o segredo no arquivo com saída 1", rc == 1)
    conferir("a recusa diz o commit, o arquivo:linha, o tipo e o valor mascarado",
             sha[:12] in texto and f"{PLANO}:1" in texto and "chave AWS" in texto and MASCARA_AWS in texto)
    conferir("a recusa não mostra o segredo inteiro", AWS not in texto)
    conferir("o servidor sem a ref continua sem ela", ref_do(a["srv"], "refs/heads/main") == "")

    # o segredo na mensagem e no trailer
    b = ambiente(tmp, "segredo_msg")
    salvar(b, PLANO, b"ok\n", msg=f"ajuste {AWS}")
    rc, texto = chamar(T.AmbienteTroca.enviar, b["projeto"])
    conferir("enviar recusa o segredo na mensagem", rc == 1 and "mensagem:1" in texto and AWS not in texto)
    c = ambiente(tmp, "segredo_trailer")
    salvar(c, PLANO, b"ok\n", msg=f"commit de prova\n\nRevisado-por: {AWS}")
    rc, texto = chamar(T.AmbienteTroca.enviar, c["projeto"])
    conferir("enviar recusa o segredo num trailer", rc == 1 and "mensagem:3" in texto)

    # o termo da lista do projeto, sem distinguir maiúsculas
    d = ambiente(tmp, "termo")
    escrever(os.path.join(d["gitdir"], C.ARQ_TERMOS), "Codinome Interno\n")
    salvar(d, PLANO, b"Este texto cita o CODINOME interno.\n")
    rc, texto = chamar(T.AmbienteTroca.enviar, d["projeto"])
    conferir("enviar recusa o termo da lista", rc == 1 and "termo da lista" in texto)

    # o binário: recusa, porque o texto dele a varredura não lê
    e = ambiente(tmp, "binario")
    salvar(e, "docs/plans/151226-bin.md", b"\x00\x01\x02\x03dados\n")
    rc, texto = chamar(T.AmbienteTroca.enviar, e["projeto"])
    conferir("enviar recusa o binário sem --aceitar", rc == 1 and "binario" in texto)

    # o caminho fora da lista: um commit feito pelo git cru, com o gancho desligado
    f = ambiente(tmp, "fora_da_lista")
    escrever(os.path.join(f["projeto"], "app.py"), b"y = 2\n")
    sob(f["gitdir"], f["projeto"], "-c", "core.hooksPath=/dev/null", "add", "-f", "app.py")
    sob(f["gitdir"], f["projeto"], "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "cru")
    rc, texto = chamar(T.AmbienteTroca.enviar, f["projeto"])
    conferir("enviar recusa o caminho fora da lista, antes do push (saída 1)", rc == 1 and "app.py" in texto
             and ref_do(f["srv"], "refs/heads/main") == "")

    # o core.hooksPath global apontando para uma pasta vazia: a recusa é a mesma
    g = ambiente(tmp, "hooks_global")
    vazia = os.path.join(tmp, "vazia")
    os.makedirs(vazia)
    gconf = os.environ["GIT_CONFIG_GLOBAL"]
    escrever(gconf, f"[core]\n\thooksPath = {vazia}\n")
    salvar(g, PLANO, f"chave = {AWS}\n".encode())
    rc, texto = chamar(T.AmbienteTroca.enviar, g["projeto"])
    conferir("com core.hooksPath global numa pasta vazia, a recusa é a mesma", rc == 1 and MASCARA_AWS in texto)
    escrever(gconf, CONF_BASE)


def provas_do_enviar_aceite(tmp):
    a = ambiente(tmp, "aceite")
    salvar(a, PLANO, f"chave = {AWS}\n".encode())
    _, texto_e = chamar(L.estado, a["projeto"])
    conferir("com commit salvo e não enviado, o estado manda enviar ou receber", f"Próximo passo: rode `{PB.AMBIENTE}" in texto_e)
    saida = enviar_sem_terminal(a["projeto"])
    conferir("aceitar sem terminal recusa (saída 1, nada enviado)", "só vale num terminal" in saida
             and "RESULT:1" in saida and ref_do(a["srv"], "refs/heads/main") == "")

    # o terminal de verdade: o aceite grava, e o push passa pelo pre-push (que respeita o aceito)
    codigo, texto, status = enviar_no_pty(a["projeto"])
    conferir("aceitar num terminal passa e sai 0", codigo == 0 and status == 0)
    aceitos = ler(os.path.join(a["gitdir"], C.ARQ_ACEITOS)).splitlines()
    conferir("o aceite grava a impressão do achado em prumo/aceitos",
             len(aceitos) == 2 and all(PLANO in linha for linha in aceitos))
    escapes = ler(os.path.join(a["gitdir"], C.ARQ_ESCAPES))
    conferir("o aceite grava o motivo em prumo/escapes", "prova do aceite" in escapes)
    conferir("o servidor recebe o main depois do aceite", ref_do(a["srv"], "refs/heads/main") == head(a["gitdir"], a["projeto"]))
    conferir("o aviso do envio lista os aceitos em vigor", "Achados que você já aceitou enviar:" in texto and PLANO in texto)

    _, texto_e = chamar(L.estado, a["projeto"])
    conferir("com a busca feita e tudo enviado, o estado diz 0 commits por enviar",
             "Commits salvos que não foram enviados: 0." in texto_e)
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("enviar sem commit novo sai 0", rc == 0 and "nada a enviar" in texto)


def provas_do_host(tmp):
    # o host não confirmado, o confirmado de outro host, e o pushurl para outro host: os três recusam (1)
    a = ambiente(tmp, "nao_confirmado")
    salvar(a, PLANO, b"ok\n")
    os.remove(os.path.join(a["gitdir"], C.ARQ_REMOTO_CONFIRMADO))
    rc, _ = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("host não confirmado recusa o envio (1)", rc == 1)

    escrever(os.path.join(a["gitdir"], C.ARQ_REMOTO_CONFIRMADO), "outro.exemplo\n")
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("o confirmado de outro host recusa (1), sem mostrar a URL", rc == 1 and "outro.exemplo" in texto)

    escrever(os.path.join(a["gitdir"], C.ARQ_REMOTO_CONFIRMADO), "local\n")
    sob(a["gitdir"], a["projeto"], "config", "remote.ambiente.pushurl", "https://outro.exemplo/x.git")
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("o pushurl para outro host recusa (1)", rc == 1 and "outro.exemplo" in texto
             and ref_do(a["srv"], "refs/heads/main") == "")


def provas_do_rastreio(tmp):
    # o rastreio local velho: a URL trocada pelo git cru, o rastreio dizendo que o servidor tem o commit com segredo
    a = ambiente(tmp, "rastreio")
    publicar(a, PLANO, b"um\n", "limpo")
    segredo = salvar(a, PLANO, f"chave = {AWS}\n".encode(), "com segredo")
    novo = os.path.join(a["raiz"], "srv2", "ambiente.git")
    git("init", "-q", "--bare", novo)
    git("--git-dir", novo, "symbolic-ref", "HEAD", "refs/heads/main")
    sob(a["gitdir"], a["projeto"], "config", "remote.ambiente.url", novo)
    sob(a["gitdir"], a["projeto"], "update-ref", f"refs/remotes/{C.REMOTO}/{C.RAMO}", segredo)
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("o enviar busca o main do remoto e varre o que o servidor não tem (saída 1)",
             rc == 1 and MASCARA_AWS in texto and ref_do(novo, "refs/heads/main") == "")

    # o pre-push, pelo git cru, varre a faixa de um ramo que não é o main
    b = ambiente(tmp, "outro_ramo")
    publicar(b, PLANO, b"um\n", "limpo")
    suja = salvar(b, PLANO, f"chave = {AWS}\n".encode(), "com segredo no rascunho")
    sob(b["gitdir"], b["projeto"], "update-ref", "refs/heads/rascunho", suja)
    r = sob(b["gitdir"], b["projeto"], "push", C.REMOTO, "refs/heads/rascunho:refs/heads/rascunho")
    conferir("o pre-push recusa a faixa de outro ramo com segredo (o servidor não recebe)",
             r.returncode != 0 and ref_do(b["srv"], "refs/heads/rascunho") == "" and "recusado:" in r.stdout + r.stderr)


def provas_do_enviar_avanco(tmp):
    # o servidor tem commit que não está aqui: o enviar junta e manda
    a = ambiente(tmp, "rejeitado")
    publicar(a, PLANO, b"um\n", "primeiro")
    outro = outro_clone(a)
    empurrar_do_outro(outro, "docs/plans/151226-y.md", b"do servidor\n", "do servidor")
    salvar(a, "docs/plans/151226-local.md", b"local\n", "local")
    antes = ref_do(a["srv"], "refs/heads/main")
    rc, _ = chamar(T.AmbienteTroca.enviar, a["projeto"])
    pais = sob(a["gitdir"], a["projeto"], "log", "-1", "--format=%P").stdout.split()
    conferir("enviar com o servidor à frente junta e manda",
             rc == 0 and antes in pais and ref_do(a["srv"], "refs/heads/main") == head(a["gitdir"], a["projeto"]))

    # o envio certo: sai 0, diz o host, os commits, os arquivos e a ponte, e atualiza o rastreio
    b = ambiente(tmp, "feliz")
    publicar(b, PLANO, b"um\n", "primeiro")
    salvar(b, "docs/plans/151226-novo.md", b"novo\n", "segundo")
    rc, texto = chamar(T.AmbienteTroca.enviar, b["projeto"])
    conferir("enviar com a faixa limpa sai 0", rc == 0)
    conferir("o aviso diz o host, os commits e os arquivos; sem aceito e sem origin, nenhuma linha deles",
             "Vai para local: 1 commit, com 1 arquivo\n" in texto and "Enviado: 1 commit a local." in texto
             and "Achados" not in texto and "acompanha" not in texto)
    conferir("o enviar atualiza o rastreio para o que foi enviado",
             ref_do(b["srv"], "refs/heads/main") == head(b["gitdir"], b["projeto"]))


def plano_em_execucao(*extra):
    """Um plano em execução que o validador aprova; cada linha de `extra` no cabeçalho do bloco é uma FALHA."""
    tarefa = ("### T-001 — Contrato [pendente]\n- refs: AC-001\n- depende: -\n- escreve: src/a.ts\n- possui: -\n- le: -\n"
              "- contexto: -\n- prova: o contrato existe\n- verifica: npm test\n- executor: mecanico\n")
    bloco = ["limite: 2", "devs: 1", "justificativa: prova do portão", "parada: etapa vermelha para a fila", *extra]
    return ("# Feature: Pedido\n\n> status: em-implementacao\n\n## Histórias\n\n#### AC-001 — Contrato\n\n"
            "## Grafo de execução\n\n```plano\n" + "\n".join(bloco) + "\n\n" + tarefa + "```\n").encode("utf-8")


def com_portao(tmp, nome):
    """O ambiente de prova com o frentes.sh, o portão e o validador instalados em spec/_fontes/."""
    a = ambiente(tmp, nome)
    fontes = os.path.join(a["projeto"], "spec", "_fontes")
    scripts = os.path.join(AQUI, "pecas", "scripts")
    shutil.copytree(os.path.join(scripts, "frentes"), os.path.join(fontes, "frentes"))
    for peca in ("frentes.sh", "verificar-plano.sh"):
        shutil.copy(os.path.join(scripts, peca), fontes)
    return a


def provas_do_portao(tmp):
    a = com_portao(tmp, "portao")
    publicar(a, PLANO, plano_em_execucao())
    salvar(a, PLANO, plano_em_execucao("erro_x: 1"))
    antes = ref_do(a["srv"], "refs/heads/main")
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    conferir("plano em execução com erro novo não é enviado",
             rc == 1 and ref_do(a["srv"], "refs/heads/main") == antes and "Vai para" not in texto
             and texto.startswith("recusado: o plano " + PLANO) and "\nFALHA" in texto and "erro_x" in texto)
    os.environ["GIT_DIR"] = os.path.join(a["raiz"], "de-um-gancho")
    rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
    del os.environ["GIT_DIR"]
    conferir("com o GIT_DIR de um gancho no ambiente, o portão ainda confere o projeto",
             rc == 1 and "erro_x" in texto and ref_do(a["srv"], "refs/heads/main") == antes)

    fora = os.path.join(a["raiz"], "fora")
    escrever(os.path.join(fora, PLANO), plano_em_execucao("erro_y: 1"))
    mensagem = os.path.join(a["raiz"], "mensagem")
    escrever(mensagem, "plano de prova\n")
    rc, texto = chamar(P.enviar_so, a["projeto"], fora, [PLANO], antes, mensagem)
    conferir("o enviar --so passa pelo mesmo portão",
             rc == 1 and "recusado: " in texto and "erro_y" in texto and ref_do(a["srv"], "refs/heads/main") == antes)

    # o portão que não responde: o código que não é 0 nem 1, e o prazo vencido
    planos_sh = os.path.join(a["projeto"], "spec", "_fontes", "frentes", "planos.sh")
    for nome, corpo, prazo in (("com o código 2", "exit 2\n", None), ("com o prazo vencido", "sleep 5\n", 1)):
        escrever(planos_sh, corpo)
        salvar(a, "docs/plans/151226-%s.md" % len(corpo), b"nota\n")
        guardado = portao.PRAZO
        if prazo:
            portao.PRAZO = prazo
        rc, texto = chamar(T.AmbienteTroca.enviar, a["projeto"])
        portao.PRAZO = guardado
        conferir("o portão que não responde, %s, não prende o envio e a tela diz" % nome,
                 rc == 0 and "os planos não foram conferidos" in texto
                 and ref_do(a["srv"], "refs/heads/main") == head(a["gitdir"], a["projeto"]))

    # o erro que já estava no servidor: o primeiro envio não tem com que comparar, e o segundo é um conserto parcial
    b = com_portao(tmp, "erro_velho")
    publicar(b, PLANO, plano_em_execucao("erro_x: 1", "erro_y: 1"))
    salvar(b, PLANO, plano_em_execucao("erro_x: 1"))
    rc, texto = chamar(T.AmbienteTroca.enviar, b["projeto"])
    conferir("o erro que o servidor já tinha não prende o envio",
             rc == 0 and "FALHA" not in texto and "conferidos" not in texto
             and ref_do(b["srv"], "refs/heads/main") == head(b["gitdir"], b["projeto"]))

    # as peças antigas: a casca do frentes.sh está lá, e o portão não
    c = com_portao(tmp, "sem_portao")
    os.remove(os.path.join(c["projeto"], "spec", "_fontes", "frentes", "planos.sh"))
    publicar(c, PLANO, plano_em_execucao())
    salvar(c, PLANO, plano_em_execucao("erro_x: 1"))
    rc, texto = chamar(T.AmbienteTroca.enviar, c["projeto"])
    conferir("projeto sem o portão envia como antes",
             rc == 0 and texto.startswith("Vai para local") and "conferidos" not in texto
             and ref_do(c["srv"], "refs/heads/main") == head(c["gitdir"], c["projeto"]))


def provas_da_credencial():
    conferir("a URL com usuário e senha sai sem credencial",
             T._sem_credencial("https://usuario:senha" + "@ambiente.exemplo/org/x.git") == "https://***@ambiente.exemplo/org/x.git")


def provas(tmp, home):
    provas_da_credencial()
    provas_do_receber(tmp)
    provas_do_enviar_recusas(tmp)
    provas_do_enviar_aceite(tmp)
    provas_do_host(tmp)
    provas_do_rastreio(tmp)
    provas_do_enviar_avanco(tmp)
    provas_do_portao(tmp)


CONF_BASE = "[url \"x\"]\n\tinsteadOf = nada\n"


def main():
    tmp = tempfile.mkdtemp(prefix="ambiente-troca-")
    antes = {k: os.environ.get(k) for k in VARS}
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        gconf = os.path.join(tmp, "gitconfig")
        escrever(gconf, CONF_BASE)
        os.environ["HOME"] = home
        os.environ["GIT_CONFIG_GLOBAL"] = gconf
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            os.environ.pop(k, None)
        os.environ.update(IDENTIDADE)
        provas(tmp, home)
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


main()
print(f"ambiente-troca: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
