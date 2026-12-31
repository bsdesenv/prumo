#!/usr/bin/env python3
"""Prova o historia.ler e o historia.buscar: o que o git sabe de cada tarefa, nos três lugares em que os planos moram.

Com o projeto, só na máquina e num repositório à parte, a tarefa feita sai com hora, autor e commit, e a que outra
pessoa enviou aparece depois da busca, que não mexe na pasta, no índice nem no branch e que, com o servidor fora,
volta logo. A tarefa reaberta não volta a concluída pelo commit velho, e o commit de um plano fechado não vai para o
aberto. Uso: python3 tests/painel-historia.test.py
"""
import contextlib
import os
import sys
import threading
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador.painel import contrato, historia, plano  # noqa: E402
from instalador.painel.git import Repo  # noqa: E402
from instalador.painel.lugar import achar  # noqa: E402

FALHAS = []
TOTAL = 0
P, E = banca.PLANO, banca.EQUIPE
SPEC_OK = {"SPEC_OK": "teste da história, sem spec de verdade"}


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


@contextlib.contextmanager
def na(maquina):
    """O painel roda neste processo: com a casa e o git da máquina da bancada, nunca os de quem roda o teste."""
    antes = dict(os.environ)
    os.environ.clear()
    os.environ.update(maquina.env)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(antes)


def planos_de(lugar):
    pasta = os.path.join(lugar.principal, "docs", "plans")
    return [plano.ler(os.path.join(pasta, n), "docs/plans/" + n, lugar.validador)["plano"]
            for n in sorted(os.listdir(pasta)) if n.endswith(".md") and n != "README.md"]


def ler(p):
    lugar = achar(p.pasta)
    return historia.ler(lugar, planos_de(lugar))


def commit(p, mensagem, dia="", **mais):
    """Um commit do que há no código e, com os planos no projeto, neles; no dia dado. Devolve o sha."""
    env = dict(SPEC_OK, **mais)
    if dia:
        env.update(GIT_AUTHOR_DATE=dia + "T12:00:00-03:00", GIT_COMMITTER_DATE=dia + "T12:00:00-03:00")
    p.git("add", "-A", "src", *(["docs"] if p.lugar == "junto" else []))
    codigo, saida = p.rodar("git", "commit", "-q", "--allow-empty", "-m", mensagem, mais=env)
    assert codigo == 0, saida[-600:]
    return p.git("rev-parse", "HEAD")


def feita(h, chave, quem, fonte, sha):
    """(deu certo, a tarefa): concluída, com a hora de `fonte`, o autor e o commit."""
    t = h["tarefas"][chave]
    return (t["estado"] == "concluida" and t["fim"] == contrato.hora(t["fim"]) != "" and t["fimFonte"] == fonte
            and t["quem"] == quem and t["commits"] == [sha]), t


def do_git(p):
    """O que a busca não pode mudar, em cada repositório: o status, o índice byte a byte e os branches."""
    repos = [()]
    if p.lugar == "aparte":
        repos.append(("--git-dir=" + p.git("config", "prumo.ambiente"), "--work-tree=" + p.pasta))
    saida = []
    for repo in repos:
        status = p.git(*repo, "status", "--porcelain")
        pasta = os.path.join(p.pasta, p.git(*repo, "rev-parse", "--git-dir"))
        with open(os.path.join(pasta, "index"), "rb") as f:
            indice = f.read()
        saida.append((status, indice, p.git(*repo, "symbolic-ref", "HEAD"), p.git(*repo, "for-each-ref", "refs/heads")))
    return saida


# -- com o projeto: a T-001, mais de um commit, reabrir, outro branch, rebase, o segundo dev ------------------------

with banca.Maquina() as m:
    p = banca.montar(m, "junto")
    feito = p.git("rev-parse", "HEAD")
    marcado = p.git("show", "-s", "--format=%aI", "HEAD")
    with na(m):
        h = ler(p)
        conferir("com o projeto: a T-001 sai com hora, autor e commit", *feita(h, (P, "T-001"), "Ana", "historia", feito))
        t = h["tarefas"][(P, "T-002")]
        conferir("tarefa sem nada feito não ganha hora nem autor",
                 t == {"estado": "pendente", "inicio": "", "inicioFonte": "", "fim": "", "fimFonte": "", "quem": "",
                       "commits": []}, t)
        c = h["commits"][0]
        conferir("o commit leva o plano e a tarefa",
                 (c["sha"], c["plano"], c["tarefa"], c["tarefas"], c["pessoa"]) == (feito, P, "T-001", ["T-001"], "Ana"), c)
        vistas = [(x["plano"], x["tarefa"], x["estado"]) for x in h["mudancas"]]
        conferir("a história diz quando o plano nasceu e a tarefa terminou",
                 vistas == [(P, "T-001", "concluida"), (P, "", "")], vistas)

        conserto = commit(p, "fix(loja): T-001, conserta o que o portão achou", "2027-03-01")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("com mais de um commit, a hora é a do que marcou a tarefa como concluída",
                 t["fim"] == contrato.hora(marcado) and t["fimFonte"] == "historia" and t["commits"] == [conserto, feito], t)

        p.git("branch", "velho")
        p.marcar(P, "T-001", "pendente")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("tarefa reaberta e ainda sem commit fica pendente, sem hora de fim",
                 (t["estado"], t["fim"], t["quem"]) == ("pendente", "", ""), t)
        commit(p, "docs(plans): T-001 volta", "2027-03-02")
        p.git("checkout", "-q", "velho")
        p.escrever("src/outra.py", "x = 2\n")
        commit(p, "feat(loja): outra coisa", "2027-03-03")
        p.git("checkout", "-q", "main")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("tarefa reaberta num commit mais novo não volta a concluída pelo commit velho",
                 (t["estado"], t["fim"]) == ("pendente", ""), t)

        p.marcar(P, "T-001", "em-andamento")
        commit(p, "docs(plans): T-001 de novo", "2027-03-04")
        p.marcar(P, "T-001")
        commit(p, "feat(loja): T-001, refeita", "2027-03-05")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("reaberta e concluída outra vez: o começo e o fim são os da última rodada",
                 (t["inicio"][:10], t["inicioFonte"], t["fim"][:10]) == ("2027-03-04", "historia", "2027-03-05"), t)

        p.git("checkout", "-q", "-b", "adiante")
        p.marcar(P, "T-001", "pendente")
        commit(p, "docs(plans): T-001 volta outra vez", "2027-03-05")
        p.git("checkout", "-q", "main")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("a reabertura que está à frente desta pasta, na mesma linha, vale",
                 (t["estado"], t["fim"]) == ("pendente", ""), t)
        p.git("branch", "-q", "-D", "adiante")

        p.git("checkout", "-q", "-b", "lado/1")
        p.marcar(P, "T-002")
        commit(p, "feat(loja): T-002, num branch daqui", "2027-03-06")
        p.git("checkout", "-q", "main")
        t = ler(p)["tarefas"][(P, "T-002")]
        conferir("o que outro branch daqui concluiu vale, com a hora e o autor",
                 (t["estado"], t["fim"][:10], t["quem"]) == ("concluida", "2027-03-06", "Ana"), t)

        p.git("checkout", "-q", "-b", "lado/2")
        p.marcar(P, "T-003")
        original = commit(p, "feat(loja): T-003, antes do rebase", "2027-03-07")
        p.git("checkout", "-q", "main")
        p.escrever("src/meio.py", "x = 3\n")
        commit(p, "feat(loja): o que entrou no meio", "2027-03-08")
        codigo, saida = p.rodar("git", "cherry-pick", original, mais=SPEC_OK)
        assert codigo == 0, saida[-600:]
        p.marcar(P, "T-003", "pendente")
        commit(p, "docs(plans): T-003 volta", "2027-03-09")
        t = ler(p)["tarefas"][(P, "T-003")]
        conferir("o commit refeito por rebase não desfaz a reabertura", t["estado"] == "pendente", t)

        um = ler(p)["tarefas"][(P, "T-001")]
        p.escrever("docs/plans/%s.md" % P, banca.texto_do_plano(
            "Catálogo de fotos", devs=2, tarefas=3, prontas=1, nomes=("Ana", "Beto")))
        p.assumir(P, 1)
        commit(p, "docs(plans): o plano passa a ter duas frentes", "2027-03-10")
        dois = ler(p)["tarefas"][(P, "T-001")]
        conferir("de um dev para dois, o que já foi feito guarda hora, autor e commit",
                 um == dois and um["fim"] != "" and um["quem"] == "Ana" and um["commits"] != [], (um, dois))

        lugar = achar(p.pasta)
        rodar = lugar.projeto.rodar

        def com_um_commit_no_meio(*args, **mais):
            if "-p" in args:
                p.marcar(P, "T-002", "em-andamento")
                commit(p, "docs(plans): chega enquanto se lê", "2027-03-11")
            return rodar(*args, **mais)

        lugar.projeto.rodar = com_um_commit_no_meio
        h = historia.ler(lugar, planos_de(lugar))
        conferir("o commit que chega no meio da leitura não a derruba",
                 h["tarefas"][(P, "T-001")] == dois and h["limites"] == [], h["limites"])

# -- o mapa que viaja: o commit do outro dev, sem a tarefa no texto, liga pelo docs/plans/mapa-tarefas.tsv ------------

with banca.Maquina() as m:
    p = banca.montar(m, "junto")
    with na(m):
        p.escrever("src/cor.py", "x = 5\n")
        sha = commit(p, "style(loja): troca a cor do botão", "2027-03-12", GIT_AUTHOR_NAME="Beto", GIT_COMMITTER_NAME="Beto")
        p.escrever("docs/plans/mapa-tarefas.tsv", "T-002\t%s\n" % sha)
        h = ler(p)
        c = next((c for c in h["commits"] if c["sha"] == sha), {})
        conferir("os commits do outro dev entram pelo mapa que viaja",
                 (c.get("pessoa"), c.get("plano"), c.get("tarefa")) == ("Beto", P, "T-002")
                 and h["tarefas"][(P, "T-002")]["commits"] == [sha], (c, h["tarefas"][(P, "T-002")]))

# -- o mapa que viaja como FIFO: a leitura não fica presa, e o painel sai como sem o mapa --------------------------

def ler_com_prazo(p, prazo=15):
    """Lê numa thread: (história, preso). Preso, abre o FIFO para escrita e fecha logo, para soltar a leitura parada."""
    lugar = achar(p.pasta)
    saida = {}

    def corre():
        saida["h"] = historia.ler(lugar, planos_de(lugar))

    t = threading.Thread(target=corre, daemon=True)
    t.start()
    t.join(prazo)
    preso = t.is_alive()
    for _ in range(50):
        if not t.is_alive():
            break
        try:
            os.close(os.open(os.path.join(lugar.principal, historia.MAPA_DO_PROJETO), os.O_WRONLY | os.O_NONBLOCK))
        except OSError:
            pass
        t.join(0.1)
    return saida.get("h"), preso


with banca.Maquina() as m:
    p = banca.montar(m, "junto")
    with na(m):
        sem = ler(p)
        os.mkfifo(os.path.join(p.pasta, historia.MAPA_DO_PROJETO))
        com, preso = ler_com_prazo(p)
        conferir("o mapa que viaja como FIFO não prende a leitura do painel", not preso, "preso")
        conferir("com o FIFO no lugar do mapa, a história sai como sem o mapa",
                 com is not None and com["tarefas"] == sem["tarefas"]
                 and [c["sha"] for c in com["commits"]] == [c["sha"] for c in sem["commits"]] and sem["commits"],
                 (com or {}).get("commits"))

# -- só na máquina: sem história dos planos, e o plano fechado com o mesmo número de tarefa -------------------------

with banca.Maquina() as m:
    p = banca.montar(m, "maquina")
    feito = p.git("rev-parse", "HEAD")
    with na(m):
        conferir("só na máquina: a T-001 sai com hora, autor e commit",
                 *feita(ler(p), (P, "T-001"), "Ana", "commit", feito))
        outro = commit(p, "fix(loja): conserta", "2027-03-01", PRUMO_TAREFA="T-001")
        t = ler(p)["tarefas"][(P, "T-001")]
        conferir("sem commit que marcou, a hora é a do último commit",
                 (t["fim"][:10], t["fimFonte"], t["commits"]) == ("2027-03-01", "commit", [outro, feito]), t)

        texto = banca.texto_do_plano("Antigo", tarefas=2, prontas=2, status="concluido")
        p.escrever("docs/plans/011226-antigo.md", texto.replace("28/12/2026", "01/12/2026"))
        p.escrever("src/antigo.py", "x = 4\n")
        antigo = commit(p, "feat(loja): o que se fez antes", "2026-12-10", PRUMO_TAREFA="T-001")
        h = ler(p)
        novo, velho = h["tarefas"][(P, "T-001")], h["tarefas"][("011226-antigo", "T-001")]
        conferir("o commit de um plano fechado não vai para o aberto",
                 antigo not in novo["commits"] and antigo in velho["commits"], (novo, velho))
        sem_dono = commit(p, "feat(loja): no dia em que o plano novo nasceu", "2026-12-28", PRUMO_TAREFA="T-001")
        c = next(c for c in ler(p)["commits"] if c["sha"] == sem_dono)
        conferir("na dúvida entre dois planos, o commit fica sem ligação",
                 (c["plano"], c["tarefa"], c["tarefas"]) == ("", "", ["T-001"]), c)

# -- à parte: a marca num repositório, o commit do código no outro --------------------------------------------------

with banca.Maquina() as m:
    p = banca.montar(m, "aparte")
    feito = p.git("rev-parse", "HEAD")
    with na(m):
        h = ler(p)
        conferir("à parte: a T-001 sai com hora, autor e commit", *feita(h, (P, "T-001"), "Ana", "historia", feito))
        conferir("à parte: o salvar do ambiente não entra nos commits do código",
                 not [c for c in h["commits"] if c["assunto"].startswith("ambiente:")], h["commits"])

# -- a equipe: o que o Beto enviou, a busca e o servidor fora -------------------------------------------------------

for cenario, onde, remoto in (("equipe", "com o projeto", "origin"), ("equipe-aparte", "à parte", "ambiente")):
    with banca.Maquina() as m:
        p = banca.montar(m, cenario)
        with na(m):
            lugar = achar(p.pasta)
            planos = planos_de(lugar)
            antes = historia.ler(lugar, planos)["tarefas"][(E, "T-003")]
            conferir("%s: antes da busca, a tarefa do Beto ainda não chegou" % onde, antes["estado"] == "pendente", antes)
            parado = do_git(p)
            certo, frase = historia.buscar(lugar)
            conferir("%s: a busca dá certo e diz uma frase" % onde, certo and frase == historia.BUSCOU, frase)
            conferir("%s: a busca não muda o git status, o índice nem o branch" % onde, do_git(p) == parado)
            h = historia.ler(lugar, planos)
            t = h["tarefas"][(E, "T-003")]
            do_beto = [c for c in h["commits"] if c["pessoa"] == "Beto" and c["tarefas"]]
            conferir("%s: a T-003 que o Beto enviou aparece, com o commit dele" % onde,
                     t["estado"] == "concluida" and t["quem"] == "Beto" and t["fim"] != "" and len(do_beto) == 1
                     and t["commits"] == [do_beto[0]["sha"]] and do_beto[0]["plano"] == E, (t, do_beto))
            conferir("%s: quem pôs o recado é o Beto" % onde,
                     [(tipo, nome) for (tipo, _), nome in h["autores"].items()] == [("recado", "Beto")], h["autores"])
            conferir("%s: a hora da busca sai no formato do Retrato" % onde,
                     h["buscado"] != "" and h["buscado"] == contrato.hora(h["buscado"]) and h["limites"] == [], h)

            time.sleep(1.1)  # a hora é em segundos: uma que mudasse apareceria
            repo = () if cenario == "equipe" else ("--git-dir=" + p.git("config", "prumo.ambiente"),)
            for fora, url, ssh in (("o endereço não existe", os.path.join(m.raiz, "nao-existe.git"), ""),
                                   ("o servidor não responde", "ssh://servidor.exemplo.test/loja.git", "sleep 40; true")):
                p.git(*repo, "remote", "set-url", remoto, url)
                if ssh:
                    os.environ["GIT_SSH_COMMAND"] = ssh
                comeco = time.time()
                certo, frase = historia.buscar(lugar)
                durou = time.time() - comeco
                depois = historia.ler(lugar, planos)["buscado"]
                conferir("%s: com o servidor fora (%s), a busca volta em até 10 s com a hora da última" % (onde, fora),
                         not certo and frase == historia.NAO_BUSCOU and durou <= 10 and depois == h["buscado"],
                         (certo, durou, h["buscado"], depois))

# -- o que não dá para ler ------------------------------------------------------------------------------------------

with banca.Maquina() as m, na(m):
    vazio = os.path.join(m.raiz, "vazio")
    os.makedirs(vazio)
    planos = [{"id": P, "data": "", "estado": "em execução", "tarefas": [{"id": "T-001", "estado": "concluida"}]}]
    h = historia.ler(contrato.Lugar(vazio, comum=vazio, onde={"planos": "projeto"}, projeto=Repo(vazio)), planos)
    conferir("história que o git não lê vira limite, sem lançar nem dizer o caminho",
             h["limites"] == [historia.SEM_HISTORIA] and h["tarefas"][(P, "T-001")]["estado"] == "concluida"
             and vazio not in str(h["limites"]), h)
    open(os.path.join(vazio, "shallow"), "w").close()  # como o git marca o clone sem a história inteira
    h = historia.ler(contrato.Lugar(vazio, comum=vazio, projeto=Repo(vazio)), planos)
    conferir("clone sem a história inteira vira limite", historia.INCOMPLETA in h["limites"], h["limites"])
    h = historia.ler(contrato.Lugar(vazio), planos)
    conferir("sem git, a tarefa sai como o arquivo diz",
             h["commits"] == [] and h["tarefas"][(P, "T-001")]["estado"] == "concluida" and h["buscado"] == "", h)
    conferir("sem servidor, não há o que buscar", historia.buscar(contrato.Lugar(vazio)) == (True, historia.SEM_SERVIDOR))

print("painel-historia: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
