#!/usr/bin/env python3
"""Prova o lugar.achar: de onde o painel lê cada coisa.

O Lugar de cada um dos 16 cenários da bancada confere campo a campo. O servidor sai como host e caminho, sem usuário,
senha nem consulta, e o que é caminho desta máquina não sai. Sem o kit.json, o lugar de cada parte vem do git e do
disco. A segunda pasta de trabalho sem os planos lê os da principal. Uso: python3 tests/painel-lugar.test.py
"""
import contextlib
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador import destinos  # noqa: E402
from instalador.painel import contrato  # noqa: E402
from instalador.painel.lugar import CAMINHOS, achar, endereco  # noqa: E402

FALHAS = []
TOTAL = 0
SEGREDOS = ("fulana", "s3nha", "t0ken")
CONTA = "fulana:s3nha"
VALIDADOR = os.path.join(RAIZ, "pecas", "scripts", "verificar-plano.sh")


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


@contextlib.contextmanager
def na(maquina):
    """O achar() roda neste processo: com a casa e o git da máquina da bancada, nunca os de quem roda o teste."""
    antes = dict(os.environ)
    os.environ.clear()
    os.environ.update(maquina.env)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(antes)


def campos(lugar):
    """O Lugar inteiro, para comparar de uma vez."""
    def repo(r):
        return r and {"pasta": r.pasta, "gitdir": r.gitdir, "remoto": r.remoto, "ramo": r.ramo, "servidor": r.servidor}
    return dict({c: getattr(lugar, c) for c in ("raiz", "principal", "nome", "gitdir", "comum", "onde", "kit",
                                               "validador", "limites")},
                projeto=repo(lugar.projeto), aparte=repo(lugar.aparte))


def diferencas(veio, devia):
    return {c: (veio.get(c), devia.get(c)) for c in set(veio) | set(devia) if veio.get(c) != devia.get(c)}


def no_retrato(lugar):
    """O que do Lugar vai ao Retrato."""
    retrato = contrato.vazio()
    planos = lugar.repo_de("planos")
    retrato["projeto"].update(nome=lugar.nome, kit=lugar.kit, lugar=lugar.onde,
                              servidor=planos.servidor if planos else "", outraPasta=lugar.principal != lugar.raiz)
    retrato["limites"] = lugar.limites
    return retrato


def esperado(cenario, m, p):
    """O Lugar que cada cenário tem de dar."""
    atalho = {"spec": "spec", "maquina": "maquina", "aparte": "aparte", "aparte-sem-servidor": "aparte",
              "equipe-aparte": "aparte", "outra-pasta": "maquina"}.get(cenario, "junto")
    onde = dict(destinos.ATALHOS[atalho])
    if cenario == "misto":
        onde.update(agente="maquina", instrucoes="maquina")
    if cenario in ("sem-prumo", "sem-git"):
        onde = dict.fromkeys(contrato.PARTES, "")
    if cenario == "kit":  # o próprio repositório do kit: sem o kit instalado, com os planos e o CLAUDE.md no git
        onde = {"spec": "", "planos": "projeto", "agente": "", "instrucoes": "projeto"}
    principal = os.path.join(m.raiz, "loja-ana") if cenario == "outra-pasta" else p.pasta
    comum = os.path.join(principal, ".git")
    gitdir = os.path.join(comum, "worktrees", "loja-ana-outra") if cenario == "outra-pasta" else comum
    ramo = "main" if cenario.startswith("equipe") else ""
    if cenario == "kit" and not p.rodar("git", "rev-parse", "--verify", "-q", "refs/remotes/origin/desenv")[0]:
        ramo = "desenv"
    projeto = {"pasta": p.pasta, "gitdir": "", "ramo": ramo, "servidor": "",
               "remoto": "" if cenario == "sem-servidor" else "origin"}
    aparte = None
    if atalho == "aparte":
        nomes = os.listdir(os.path.join(m.env["HOME"], ".prumo", "ambientes"))
        com_servidor = cenario != "aparte-sem-servidor"
        aparte = {"pasta": p.pasta, "gitdir": os.path.join(m.env["HOME"], ".prumo", "ambientes", nomes[0]),
                  "remoto": "ambiente" if com_servidor else "", "ramo": "main" if com_servidor else "", "servidor": ""}
    kit = ""
    if cenario not in ("sem-prumo", "sem-git", "kit"):
        with open(os.path.join(principal, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            kit = json.load(f)["versao"]
    sem_git = cenario == "sem-git"
    return {"raiz": p.pasta, "principal": principal, "nome": os.path.basename(principal),
            "gitdir": "" if sem_git else gitdir, "comum": "" if sem_git else comum, "onde": onde,
            "kit": kit, "validador": VALIDADOR, "limites": [],
            "projeto": None if sem_git else projeto, "aparte": aparte}


def montar(cenario):
    m = banca.Maquina().__enter__()
    try:
        return m, banca.montar(m, cenario)
    except BaseException:
        m.__exit__()
        raise


conferir("os caminhos de cada parte são os do instalador",
         {parte: [c.rstrip("/") for c in cs] for parte, cs in destinos.GRUPOS_PADRAO.items()}
         == {parte: list(cs) for parte, cs in CAMINHOS.items()} and tuple(CAMINHOS) == contrato.PARTES)

# Os 16 cenários
with ThreadPoolExecutor(8) as ex:
    montados = dict(zip(banca.CENARIOS, ex.map(montar, banca.CENARIOS)))
try:
    for cenario, (m, p) in montados.items():
        with na(m):
            lugar = achar(p.pasta)
            devia = esperado(cenario, m, p)
        conferir("o Lugar do cenário %s" % cenario, campos(lugar) == devia, diferencas(campos(lugar), devia))
        retrato = no_retrato(lugar)
        erros = contrato.conferir(retrato)
        conferir("o que o cenário %s põe no Retrato passa, sem caminho desta máquina" % cenario,
                 not erros and m.raiz not in json.dumps(retrato), erros)

    # A segunda pasta de trabalho
    m, p = montados["outra-pasta"]
    with na(m):
        lugar = achar(p.pasta)
    conferir("outra pasta de trabalho: os planos se leem da principal",
             os.path.isfile(os.path.join(lugar.principal, "docs", "plans", banca.PLANO + ".md"))
             and lugar.principal != lugar.raiz)
    conferir("os caminhos do painel: os fatos do projeto inteiro, o desenho desta pasta",
             lugar.fatos == os.path.join(lugar.comum, "prumo", "fatos")
             and lugar.painel == os.path.join(lugar.gitdir, "prumo", "painel") and lugar.gitdir != lugar.comum)
    principal = os.path.join(m.raiz, "loja-ana")
    shutil.rmtree(os.path.join(principal, "docs", "plans"))
    with na(m):
        lugar = achar(p.pasta)
    conferir("sem plano aqui nem na principal: fica nesta pasta e diz",
             lugar.principal == lugar.raiz == p.pasta and [x["onde"] for x in lugar.limites] == ["planos"]
             and "As outras pastas de trabalho não foram olhadas" in lugar.limites[0]["texto"], lugar.limites)
    os.makedirs(os.path.join(p.pasta, "spec", "features"))
    p.escrever("spec/features/busca.md", "# Busca\n")
    with na(m):
        lugar = achar(p.pasta)
    conferir("plano de spec/features nesta pasta conta: sem aviso",
             lugar.principal == p.pasta and not lugar.limites, lugar.limites)
    os.makedirs(os.path.join(principal, "docs", "plans"))
    with open(os.path.join(principal, "docs", "plans", "novo.md"), "w", encoding="utf-8") as f:
        f.write("# Novo\n")
    with na(m):
        lugar = achar(p.pasta)
    conferir("com planos em spec/features aqui e em docs/plans só na principal, lê a principal",
             lugar.principal == principal)

    m, p = montados["junto"]
    with na(m):
        p.git("worktree", "add", "-q", "-b", "junto-outra", p.pasta + "-outra")
        lugar = achar(p.pasta + "-outra")
    conferir("a pasta de trabalho que trouxe os planos lê os dela, e o nome é o do projeto",
             lugar.principal == lugar.raiz == p.pasta + "-outra" and lugar.nome == "loja-ana" and not lugar.limites,
             campos(lugar))
    with na(m):
        lugar = achar(os.path.join(p.pasta, "src"))
    conferir("de uma subpasta, sobe até a raiz do git", lugar.raiz == p.pasta, lugar.raiz)

    # O servidor, pela porta do achar, no projeto e no repositório à parte
    with na(m):
        p.git("remote", "set-url", "origin", "https://%s@git.exemplo.test/eq/loja.git?t=t0ken" % CONTA)
        lugar = achar(p.pasta)
    conferir("o servidor do projeto sai sem usuário, senha nem consulta",
             lugar.projeto.servidor == "git.exemplo.test/eq/loja.git"
             and not any(s in json.dumps(no_retrato(lugar)) for s in SEGREDOS), lugar.projeto.servidor)
    with na(m):
        p.git("remote", "rename", "origin", "empresa")
        unico = achar(p.pasta)
        p.git("remote", "add", "outro", "https://git.exemplo.test/outro.git")
        dois = achar(p.pasta)
    conferir("sem origin, vale o único remoto; com dois, nenhum",
             (unico.projeto.remoto, dois.projeto.remoto, dois.projeto.servidor) == ("empresa", "", ""),
             (unico.projeto.remoto, dois.projeto.remoto))
    with na(m):
        p.git("remote", "rename", "empresa", "origin")
        p.git("update-ref", "refs/remotes/origin/desenv", "HEAD")
        sem_dizer = achar(p.pasta)
        p.escrever("spec/convencoes.md", "integracao: -\n")
        traco = achar(p.pasta)
        p.escrever("spec/convencoes.md", "integracao: homolog\n")
        dito = achar(p.pasta)
    conferir("o ramo é o do convencoes.md e, sem ele, o desenv do servidor",
             (sem_dizer.projeto.ramo, traco.projeto.ramo, dito.projeto.ramo) == ("desenv", "desenv", "homolog"))

    m, p = montados["aparte"]
    with na(m):
        amb = achar(p.pasta).aparte.gitdir
        p.git("--git-dir=" + amb, "remote", "set-url", "ambiente", "ssh://fulana@git.exemplo.test:2222/eq/amb.git")
        lugar = achar(p.pasta)
    conferir("o repositório à parte usa o remoto ambiente, e o servidor dele é o dos planos",
             (lugar.aparte.remoto, lugar.aparte.servidor, no_retrato(lugar)["projeto"]["servidor"])
             == ("ambiente", "git.exemplo.test/eq/amb.git", "git.exemplo.test/eq/amb.git"), campos(lugar)["aparte"])
    os.rename(amb, amb + ".sumiu")
    with na(m):
        lugar = achar(p.pasta)
    conferir("o repositório à parte que sumiu vira limite, sem caminho",
             lugar.aparte is None and [x["onde"] for x in lugar.limites] == ["ambiente à parte"]
             and m.raiz not in json.dumps(lugar.limites), lugar.limites)

    # Sem o git.destinos no kit.json, o git e o disco dizem
    # o instalar não cria o CLAUDE.md: a parte que não existe fica vazia
    for cenario, partes in (("misto", ("projeto", "projeto", "maquina", "maquina")),
                            ("so-claude", ("projeto", "projeto", "projeto", "")),
                            ("maquina", ("maquina", "maquina", "maquina", ""))):
        devia = dict(zip(contrato.PARTES, partes))
        m, p = montados[cenario]
        if cenario == "misto":
            p.escrever("CLAUDE.md", "x\n")
        kit = json.loads(p.ler("spec/_fontes/kit.json"))
        del kit["git"]["destinos"]
        p.escrever("spec/_fontes/kit.json", json.dumps(kit))
        with na(m):
            lugar = achar(p.pasta)
        conferir("sem o git.destinos, o lugar de cada parte no cenário %s" % cenario, lugar.onde == devia, lugar.onde)

    m, p = montados["sem-git"]
    p.escrever("CLAUDE.md", "x\n")
    with na(m):
        lugar = achar(p.pasta)
    conferir("sem git, a parte que está no disco é desta máquina, e a que não está fica vazia",
             lugar.onde == {"spec": "", "planos": "", "agente": "", "instrucoes": "maquina"}, lugar.onde)

    # Entrada ruim: vira limite, sem lançar
    m, p = montados["sem-plano"]
    for nome, conteudo in (("quebrado", b"{"), ("binário", b"\xff\x00"), ("de outro tipo", b"[1]")):
        with open(os.path.join(p.pasta, "spec", "_fontes", "kit.json"), "wb") as f:
            f.write(conteudo)
        with na(m):
            lugar = achar(p.pasta)
        conferir("o kit.json %s vira limite" % nome,
                 lugar.kit == "" and [x["onde"] for x in lugar.limites] == ["spec/_fontes/kit.json"]
                 and not contrato.conferir(no_retrato(lugar)), lugar.limites)
    p.escrever("spec/_fontes/kit.json", json.dumps({"versao": 3, "git": {"destinos": {"spec": ["x"]}}}))
    with na(m):
        lugar = achar(p.pasta)
    conferir("tipo trocado no kit.json não vale, e o git diz o lugar",
             lugar.kit == "" and lugar.onde["spec"] == "projeto" and not contrato.conferir(no_retrato(lugar)),
             lugar.onde)
    with na(m):
        os.environ["PATH"] = ""
        lugar = achar(p.pasta)
    conferir("sem o git na máquina, diz isso",
             lugar.projeto is None and [x["onde"] for x in lugar.limites] == ["git"], lugar.limites)
    os.rename(os.path.join(p.pasta, ".git", "HEAD"), os.path.join(p.pasta, ".git", "HEAD.fora"))
    with na(m):
        lugar = achar(p.pasta)
        nada = achar(os.path.join(p.pasta, "não existe"))
    conferir("um repositório que o git não abre vira limite",
             lugar.projeto is None and [x["onde"] for x in lugar.limites] == ["git"]
             and m.raiz not in json.dumps(lugar.limites), lugar.limites)
    conferir("uma pasta que não existe não lança", nada.projeto is None and nada.kit == "")
finally:
    for m, _ in montados.values():
        m.__exit__()

# As formas de endereço
FORMAS = (
    ("https://%s@host.test/x.git?c=t0ken" % CONTA, "host.test/x.git"),
    ("https://t0ken@host.test/eq/x.git#t0ken", "host.test/eq/x.git"),
    ("ssh://git@host.test/eq/x.git", "host.test/eq/x.git"),
    ("ssh://%s@[::1]:2222/x.git" % CONTA, "[::1]/x.git"),
    ("git@host.test:eq/x.git", "host.test/eq/x.git"),
    ("host.test:/srv/x.git", "host.test/srv/x.git"),
    ("https://host.test", "host.test"),
    ("/srv/fulana/x.git", ""),
    ("../x.git", ""),
    ("~fulana/x.git", ""),
    ("x.git", ""),
    ("./a:b", ""),
    ("file:///srv/fulana/x.git", ""),
    ("ext::sh -c t0ken", ""),
    ("ext::t0ken", ""),
    ("https://fulana:s3/nha@host.test/x.git", ""),
    ("https://%s@host.test/x.git" % "fulana:s3?nha", ""),
    ("https://fulana:s3nha/x.git", ""),
    ("fulana:s3nha@host.test:x.git", ""),
    ("", ""),
)
for url, devia in FORMAS:
    conferir("o endereço %r" % url, endereco(url) == devia, repr(endereco(url)))

print("painel-lugar: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
