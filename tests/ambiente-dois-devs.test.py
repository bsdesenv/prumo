#!/usr/bin/env python3
"""Dois devs com o ambiente num repositório à parte, pelo ambiente.py do kit: o que os dois mudam se junta.

O servidor é um repositório bare local. Cada dev tem HOME e GIT_CONFIG_GLOBAL próprios, num tempdir.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FALHAS = []
PRODUTO = "spec/produto.md"
ESTADO = "spec/estado.md"
PLANO = "docs/plans/151226-x.md"
MAPA = "docs/plans/mapa-tarefas.tsv"
TEXTO = "# Produto\n\nprimeiro\n\nb\n\nc\n\nd\n\nultimo\n"
AWS = "AK" + "IA" + "IOSFODNN7" + "EXAMPLE"
# O ambiente.py com o servidor andando depois da busca: o que a corrida faz, na hora certa.
CORRIDA = r"""
import subprocess, sys
sys.path.insert(0, {kit!r})
import ambiente
from instalador.ambiente import troca
busca, vezes = troca._busca_main, [{vezes}]
def busca_e_anda(*a):
    sha = busca(*a)
    if vezes[0]:
        vezes[0] -= 1
        subprocess.run(["sh", "-c", {empurra!r}], check=True)
    return sha
troca._busca_main = busca_e_anda
sys.exit(ambiente.main(["enviar"]))
"""


def conferir(nome, ok, saida=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("".join("         " + l + "\n" for l in saida.splitlines()[-12:]), end="")


def rodar(cmd, cwd, env):
    r = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
    return r.returncode, r.stdout


class Dev:
    def __init__(self, mesa, nome):
        casa = os.path.join(mesa.raiz, "casa-" + nome)
        os.makedirs(casa)
        self.gitconfig = os.path.join(casa, "gitconfig")
        self.base = "[user]\n name = %s\n email = %s@example.com\n[init]\n defaultBranch = main\n" % (nome, nome)
        self.env = {"PATH": os.environ["PATH"], "HOME": casa, "GIT_CONFIG_GLOBAL": self.gitconfig, "LANG": "C.UTF-8"}
        self.configurar("")
        self.nome, self.mesa = nome, mesa
        self.projeto = os.path.join(mesa.raiz, nome)
        rodar(["git", "clone", "-q", mesa.origem, self.projeto], mesa.raiz, self.env)

    def configurar(self, mais):
        with open(self.gitconfig, "w") as f:
            f.write(self.base + mais)

    def git(self, *args):
        return rodar(["git", *args], self.projeto, self.env)[1].strip()

    def sob(self, *args):
        return self.git("--git-dir", self.gitdir(), "--work-tree", self.projeto, *args)

    def gitdir(self):
        return self.git("config", "--local", "prumo.ambiente")

    def amb(self, *args):
        return rodar([sys.executable, os.path.join(KIT, "ambiente.py"), *args], self.projeto, self.env)

    def corrida(self, vezes, empurra):
        codigo = CORRIDA.format(kit=KIT, vezes=vezes, empurra=empurra)
        return rodar([sys.executable, "-c", codigo], self.projeto, self.env)

    def escrever(self, rel, texto):
        caminho = os.path.join(self.projeto, rel)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8", newline="") as f:
            f.write(texto)

    def ler(self, rel):
        caminho = os.path.join(self.projeto, rel)
        if not os.path.exists(caminho):
            return None
        with open(caminho, encoding="utf-8", newline="") as f:
            return f.read()

    def apagar(self, rel):
        rc, saida = self.amb("salvar", "--apagar", rel)
        assert rc == 0, saida

    def manda(self, rel, texto):
        """Escreve (None apaga), salva e envia."""
        self.apagar(rel) if texto is None else self.escrever(rel, texto)
        self.amb("salvar")
        rc, saida = self.amb("enviar")
        assert rc == 0, saida

    def head(self):
        return self.sob("rev-parse", "HEAD")

    def conteudo(self):
        """Os arquivos do ambiente como estão no disco."""
        return {c: self.ler(c) for c in self.sob("ls-files").splitlines()}


class Mesa:
    """O servidor do código, o do ambiente e os devs: a Ana cria o ambiente, os outros clonam."""

    def __init__(self, tmp, nome, devs=("ana", "beto"), destinos=None):
        self.raiz = os.path.join(tmp, nome)
        os.makedirs(self.raiz)
        self.origem = os.path.join(self.raiz, "origem.git")
        self.srv = os.path.join(self.raiz, "ambiente.git")
        env = {"PATH": os.environ["PATH"], "HOME": self.raiz, "GIT_CONFIG_GLOBAL": os.devnull}
        for repo in (self.origem, self.srv):
            rodar(["git", "init", "-q", "--bare", repo], self.raiz, env)
            rodar(["git", "--git-dir", repo, "symbolic-ref", "HEAD", "refs/heads/main"], self.raiz, env)
        ana = Dev(self, devs[0])
        ana.escrever("app.py", "x = 1\n")
        ana.git("add", "-A")
        ana.git("commit", "-qm", "inicio")
        ana.git("push", "-q", "origin", "HEAD")
        destinos = destinos or {"spec": "aparte", "planos": "aparte", "agente": "maquina", "instrucoes": "maquina"}
        ana.escrever("spec/_fontes/kit.json", json.dumps({"git": {"destinos": destinos}}, indent=1) + "\n")
        for rel in (PRODUTO, ESTADO, PLANO):
            ana.escrever(rel, TEXTO)
        rc, saida = ana.amb("iniciar")
        assert rc == 0, saida
        ana.sob("remote", "add", "ambiente", self.srv)
        with open(os.path.join(ana.gitdir(), "prumo", "remoto-confirmado"), "w") as f:
            f.write("local\n")
        rc, saida = ana.amb("enviar")
        assert rc == 0, saida
        self.devs = [ana]
        for nome_dev in devs[1:]:
            d = Dev(self, nome_dev)
            rc, saida = d.amb("clonar", self.srv)
            assert rc == 0, saida
            self.devs.append(d)

    def no_servidor(self, *args):
        return rodar(["git", "--git-dir", self.srv, *args], self.raiz, {"PATH": os.environ["PATH"],
                     "HOME": self.raiz, "GIT_CONFIG_GLOBAL": os.devnull})[1].strip()

    def topo(self):
        return self.no_servidor("rev-parse", "main")


def em_dia(mesa, caso, commits=()):
    """Todos recebem, e ao fim os lados têm o mesmo conteúdo e o servidor tem os commits de todos."""
    saidas = [d.amb("receber") for d in mesa.devs]
    conferir(caso + ": todos recebem", all(rc == 0 for rc, _ in saidas), "".join(s for _, s in saidas))
    primeiro = mesa.devs[0].conteudo()
    conferir(caso + ": os lados ficam com o mesmo conteúdo e o mesmo commit",
             all(d.conteudo() == primeiro and d.head() == mesa.topo() for d in mesa.devs))
    log = mesa.no_servidor("log", "--format=%H", "main").split()
    conferir(caso + ": o servidor não perdeu commit", all(c in log for c in commits))


def conflito(mesa):
    """O Beto envia o trecho dele; a Ana salva o dela. Devolve os dois commits."""
    ana, beto = mesa.devs
    beto.escrever(ESTADO, TEXTO + "do beto\n")
    beto.manda(PRODUTO, TEXTO.replace("primeiro", "ideia do beto"))
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "ideia da ana"))
    ana.amb("salvar")
    return ana.head(), beto.head()


def caso_sem_conflito(tmp):
    mesa = Mesa(tmp, "arquivos")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, TEXTO + "do beto\n")
    ana.escrever(PLANO, "# Login\n\nda ana\n")
    ana.amb("salvar")
    meu = ana.head()
    rc, saida = ana.amb("enviar")
    conferir("arquivos diferentes: um enviar só busca, junta e envia",
             rc == 0 and "Juntei o que o servidor tinha (1 commit, " in saida and "com o que você mudou." in saida
             and "Enviado:" in saida, saida)
    conferir("o commit de junção tem os dois pais e a ponte",
             len(mesa.no_servidor("log", "-1", "--format=%P").split()) == 2
             and "Codigo-HEAD: " in mesa.no_servidor("log", "-1", "--format=%B"))
    em_dia(mesa, "arquivos diferentes", (meu, beto.head()))

    beto.manda(PRODUTO, beto.ler(PRODUTO).replace("primeiro", "no alto, do beto"))
    ana.escrever(PRODUTO, ana.ler(PRODUTO).replace("ultimo", "no fim, da ana"))
    ana.amb("salvar")
    meu = ana.head()
    rc, saida = ana.amb("receber")
    conferir("o mesmo arquivo em trechos diferentes se junta sozinho no receber",
             rc == 0 and "no alto, do beto" in ana.ler(PRODUTO) and "no fim, da ana" in ana.ler(PRODUTO), saida)
    conferir("o receber não envia", mesa.topo() == beto.head())
    ana.amb("enviar")
    em_dia(mesa, "trechos diferentes", (meu,))

    beto.sob("mv", PLANO, "docs/plans/151226-renomeado.md")
    beto.amb("salvar")
    beto.amb("enviar")
    ana.manda(PLANO, ana.ler(PLANO) + "mais da ana\n")
    conferir("renomear conta como apagar e criar: o que um mudou e o que o outro renomeou ficam os dois",
             "mais da ana" in (ana.ler(PLANO) or "") and ana.ler("docs/plans/151226-renomeado.md") is not None)
    em_dia(mesa, "renomeado")


def caso_mesmo_trecho(tmp):
    mesa = Mesa(tmp, "trecho")
    ana, beto = mesa.devs
    meu, dele = conflito(mesa)
    antes = mesa.topo()
    rc, saida = ana.amb("enviar")
    texto = ana.ler(PRODUTO)
    conferir("o mesmo trecho: o enviar para, sai 3 e não manda nada", rc == 3 and mesa.topo() == antes, saida)
    conferir("as duas versões ficam marcadas, com rótulos de gente",
             "<<<<<<< a sua versão\nideia da ana\n=======\nideia do beto\n>>>>>>> a versão do servidor\n" in texto, texto)
    conferir("o que não conflita já entrou", "do beto" in ana.ler(ESTADO))
    conferir("a mensagem diz o arquivo, o que fazer e os comandos",
             all(p in saida for p in (PRODUTO, "apague as marcas", "o assistente faz isso", " salvar", " enviar",
                                      "receber --desistir")) and "HEAD" not in saida and "diverg" not in saida, saida)
    rc, saida = ana.amb("salvar")
    conferir("salvar com marca sobrando recusa e diz onde", rc == 1 and PRODUTO + ", linha 3" in saida
             and ana.head() == meu, saida)
    for comando in ("enviar", "receber"):
        rc, saida = ana.amb(comando)
        conferir(comando + " com a junção aberta diz o que falta", rc == 3 and PRODUTO + ", linha 3" in saida, saida)
    rc, saida = ana.amb("estado")
    conferir("o estado mostra a junção em alerta e o próximo passo",
             "ALERTA: junção com o servidor não terminada" in saida and "Próximo passo: termine a junção" in saida, saida)
    ana.escrever(PRODUTO, texto.replace("<<<<<<< a sua versão\n", "").replace(">>>>>>> a versão do servidor\n", ""))
    rc, saida = ana.amb("salvar")
    conferir("o ======= que sobrou também segura o salvar", rc == 1 and PRODUTO in saida, saida)
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "as duas ideias"))
    rc, saida = ana.amb("enviar")
    conferir("sem marca e sem salvar, o enviar pede o salvar", rc == 3 and "As marcas já saíram" in saida, saida)
    rc, saida = ana.amb("salvar")
    conferir("salvar sem marca conclui a junção, com os dois pais",
             rc == 0 and ana.sob("log", "-1", "--format=%P").split() == [meu, dele], saida)
    rc, saida = ana.amb("enviar")
    conferir("o enviar leva a junção", rc == 0 and mesa.topo() == ana.head(), saida)
    em_dia(mesa, "mesmo trecho", (meu, dele))
    conferir("o outro dev recebe a resolução", "as duas ideias" in beto.ler(PRODUTO))


def caso_desistir(tmp):
    mesa = Mesa(tmp, "desistir")
    ana, _ = mesa.devs
    meu, dele = conflito(mesa)
    antes, servidor = ana.conteudo(), mesa.topo()
    rc, saida = ana.amb("receber")
    conferir("o receber com o mesmo trecho sai 3 e marca", rc == 3 and "<<<<<<< a sua versão" in ana.ler(PRODUTO), saida)
    ana.escrever(PRODUTO, "resolução pela metade\n")
    rc, saida = ana.amb("receber", "--desistir")
    conferir("desistir volta ao que era, sem mexer no servidor",
             rc == 0 and ana.conteudo() == antes and ana.head() == meu and mesa.topo() == servidor, saida)
    pastas = os.listdir(os.path.join(ana.gitdir(), "prumo", "desistido"))
    guardado = os.path.join(ana.gitdir(), "prumo", "desistido", pastas[0], PRODUTO)
    conferir("o escrito depois da junção fica guardado", os.path.isfile(guardado)
             and open(guardado, encoding="utf-8").read() == "resolução pela metade\n" and "desistido" in saida, saida)
    rc, saida = ana.amb("estado")
    conferir("depois de desistir o estado não alerta junção", "junção" not in saida, saida)
    rc, saida = ana.amb("receber", "--desistir")
    conferir("desistir sem junção não faz nada", rc == 0 and "não há junção" in saida, saida)
    rc, saida = ana.amb("enviar")
    conferir("e a junção volta a ser oferecida", rc == 3 and "<<<<<<< a sua versão" in ana.ler(PRODUTO), saida)


def caso_apaga_e_muda(tmp):
    mesa = Mesa(tmp, "apaga")
    ana, beto = mesa.devs
    beto.escrever(PLANO, TEXTO + "o beto mudou\n")
    beto.manda(PRODUTO, None)
    ana.apagar(PLANO)
    ana.escrever(PRODUTO, TEXTO + "a ana mudou\n")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("um apaga e o outro muda: fica a versão mudada, dos dois jeitos",
             rc == 0 and "o beto mudou" in ana.ler(PLANO) and "a ana mudou" in ana.ler(PRODUTO), saida)
    conferir("e a mensagem diz", saida.count("um lado apagou e o outro mudou; ficou a versão mudada") == 2, saida)
    em_dia(mesa, "apaga e muda")


def caso_sujo(tmp):
    mesa = Mesa(tmp, "sujo")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, TEXTO + "do beto\n")
    ana.escrever(PLANO, "da ana\n")
    ana.amb("salvar")
    ana.escrever(PRODUTO, "mudei sem salvar\n")
    antes, meu = ana.conteudo(), ana.head()
    for comando in ("enviar", "receber"):
        rc, saida = ana.amb(comando)
        conferir(comando + " com arquivo sujo no caminho não mexe em nada e diz o salvar",
                 rc == 3 and ana.conteudo() == antes and ana.head() == meu and PRODUTO in saida
                 and "ainda não salvou" in saida and ("ambiente salvar" in saida or "ambiente.py salvar" in saida),
                 saida)
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("salvo, a junção segue", rc == 3 and "<<<<<<< a sua versão\nmudei sem salvar" in ana.ler(PRODUTO), saida)


def caso_solto(tmp):
    mesa = Mesa(tmp, "solto")
    ana, beto = mesa.devs
    novo, dentro = "docs/plans/151226-novo.md", "docs/plans/pasta.md"
    beto.escrever(dentro + "/a.md", "do beto\n")
    beto.manda(novo, "plano do beto\n")
    ana.escrever(novo, "plano solto da ana\n")
    ana.escrever(dentro, "arquivo solto onde chega uma pasta\n")
    for preparar in ("sem commit meu", "com commit meu"):
        if preparar == "com commit meu":
            ana.escrever(PRODUTO, "da ana\n")
            ana.sob("commit", "-qm", "so o produto", "--", PRODUTO)
        antes = ana.head()
        rc, saida = ana.amb("receber")
        conferir("arquivo solto no caminho, %s: nada é mexido" % preparar,
                 rc == 3 and ana.head() == antes and ana.ler(novo) == "plano solto da ana\n"
                 and ana.ler(dentro) == "arquivo solto onde chega uma pasta\n" and novo in saida
                 and dentro in saida, saida)


def caso_logo_depois_de_clonar(tmp):
    """Pelo caminho de verdade: o remoto num terminal grava o servidor no kit.json, e o outro dev clona."""
    mesa = Mesa(tmp, "clonado", ("ana",))
    ana = mesa.devs[0]
    codigo = ("import builtins, sys; sys.path.insert(0, %r); import ambiente\n"
              "sys.stdin.isatty = lambda: True; builtins.input = lambda *a: 's'\n"
              "sys.exit(ambiente.main(['remoto', %r]))\n") % (KIT, mesa.srv)
    rc, saida = rodar([sys.executable, "-c", codigo], ana.projeto, ana.env)
    conferir("o remoto grava o servidor no kit.json", rc == 0 and "local" in ana.ler("spec/_fontes/kit.json"), saida)
    ana.amb("enviar")
    beto = Dev(mesa, "beto")
    beto.amb("clonar", mesa.srv)
    rc, saida = beto.amb("estado")
    conferir("logo depois de clonar, o estado não mostra nada por salvar",
             "ainda não foram salvas: 0" in saida and "não bate" not in saida, saida)
    ana.manda("spec/_fontes/kit.json", json.dumps(dict(json.loads(ana.ler("spec/_fontes/kit.json")), dono="ana")))
    rc, saida = beto.amb("receber")
    conferir("e o primeiro receber não esbarra em arquivo que a pessoa não tocou", rc == 0 and "recebido" in saida, saida)


def caso_corrida(tmp):
    mesa = Mesa(tmp, "corrida", ("ana", "beto", "caio"))
    ana, beto, caio = mesa.devs
    ana.escrever(PRODUTO, "da ana\n")
    ana.amb("salvar")
    beto.escrever(PLANO, "do beto\n")
    beto.amb("salvar")
    empurra = "cd %s && GIT_CONFIG_GLOBAL=%s HOME=%s %s %s enviar >/dev/null" % (
        beto.projeto, beto.gitconfig, beto.env["HOME"], sys.executable, os.path.join(KIT, "ambiente.py"))
    meu = ana.head()
    rc, saida = ana.corrida(1, empurra)
    conferir("dois envios em corrida: o segundo busca e junta de novo", rc == 0 and "Juntei" in saida
             and mesa.topo() == ana.head(), saida)
    em_dia(mesa, "corrida", (meu, beto.head()))

    ana.escrever(PRODUTO, "outra da ana\n")
    ana.amb("salvar")
    anda = ("export GIT_CONFIG_GLOBAL=%s HOME=%s GIT_DIR=%s && git update-ref refs/heads/main "
            "$(git commit-tree -p main -m anda main^{tree}) && git push -q ambiente main"
            % (beto.gitconfig, beto.env["HOME"], beto.gitdir()))
    rc, saida = ana.corrida(9, anda)
    conferir("três recusas seguidas: sai 3 e manda tentar de novo",
             rc == 3 and "o servidor mudou a cada tentativa" in saida, saida)


def caso_tres(tmp):
    mesa = Mesa(tmp, "tres", ("ana", "beto", "caio"))
    commits = []
    for d, rel in zip(mesa.devs, (PRODUTO, ESTADO, PLANO)):
        d.escrever(rel, "de " + d.nome + "\n")
        d.amb("salvar")
        commits.append(d.head())
    for d in mesa.devs:
        rc, saida = d.amb("enviar")
        conferir("três devs em sequência: envia " + d.nome, rc == 0, saida)
    em_dia(mesa, "três devs", commits)
    conferir("com o que cada um escreveu", [mesa.devs[0].ler(r) for r in (PRODUTO, ESTADO, PLANO)]
             == ["de ana\n", "de beto\n", "de caio\n"])


def caso_mapa_de_tarefas(tmp):
    """Os dois terminam tarefa no mesmo período: o mapa, em que cada um só acrescenta linha, fica com as dos dois."""
    mesa = Mesa(tmp, "mapa")
    ana, beto = mesa.devs
    ana.manda(MAPA, "T-001\t%s\n" % ("a" * 40))
    beto.amb("receber")
    # o ambiente ligado antes da regra também junta: a junção leva os próprios atributos
    with open(os.path.join(beto.gitdir(), "info", "attributes"), "w", encoding="utf-8") as f:
        f.write("* -text -ident !eol !filter !merge !working-tree-encoding !conflict-marker-size\n")
    for dev, tarefa, letra in ((ana, "T-002", "b"), (beto, "T-003", "c")):
        dev.escrever(MAPA, "%s%s\t%s\n" % (dev.ler(MAPA), tarefa, letra * 40))
        dev.amb("salvar")
    envios = [d.amb("enviar") for d in mesa.devs]
    conferir("os dois terminam tarefa no mesmo período: os dois envios saem 0", all(rc == 0 for rc, _ in envios),
             "".join(s for _, s in envios))
    em_dia(mesa, "mapa de tarefas")
    linhas = ana.ler(MAPA).splitlines()
    conferir("o mapa fica com as linhas dos dois, sem marca de conflito",
             sorted(x.split("\t")[0] for x in linhas) == ["T-001", "T-002", "T-003"], str(linhas))


def provar(nome, casos):
    """Cada caso numa mesa nova, e o código de saída da prova."""
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="dois-devs-"))
    try:
        for caso in casos:
            caso(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%s: %d falha(s)" % (nome, len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(provar("ambiente-dois-devs", (caso_sem_conflito, caso_mesmo_trecho, caso_desistir, caso_apaga_e_muda, caso_sujo, caso_solto,
                 caso_logo_depois_de_clonar, caso_corrida, caso_tres,
                 caso_mapa_de_tarefas)))
