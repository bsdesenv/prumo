#!/usr/bin/env python3
"""Prova os ganchos do git que redesenham o painel, em projetos da banca e pelo git de verdade.

Com o painel ligado, commit, troca de branch, merge e amend mudam o README; quebrado, parado, sem python3 ou
desligado, o comando da pessoa sai igual; nenhum pedido se perde nem empilha processo; o teto encerra tudo; a
cópia mais velha que o kit para; e quem vem da 1.11.0 recebe os ganchos novos no atualizar. Os caminhos têm
espaço e acento. A cópia de um projeto é mudada para contar e segurar os desenhos.
Uso: python3 tests/painel-gatilhos.test.py
"""
import contextlib
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(RAIZ, "tests", "painel")]
sys.dont_write_bytecode = True
import banca  # noqa: E402

ANTES = "v1.11.0"  # a última versão em que os ganchos não chamavam o painel
FALHAS = []
TOTAL = 0
P = banca.PLANO
KIT = ""


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (str(detalhe)[-700:],) if detalhe != "" else ""))


def clonar_o_kit(caixa):
    """O kit como está na árvore, num clone commitado: o instalador recusa peça sem commit."""
    kit = os.path.join(caixa, "kit")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(pasta, *args):
        return subprocess.run(["git", "-C", pasta, "-c", "user.name=Teste", "-c", "user.email=teste@exemplo.test", *args],
                              env=env, check=True, capture_output=True, timeout=120).stdout.decode("utf-8")

    git(RAIZ, "clone", "-q", RAIZ, kit)
    for rel in filter(None, git(RAIZ, "ls-files", "-z", "--modified", "--others", "--exclude-standard").split("\0")):
        os.makedirs(os.path.dirname(os.path.join(kit, rel)), exist_ok=True)
        shutil.copy2(os.path.join(RAIZ, rel), os.path.join(kit, rel))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "--allow-empty", "--no-verify", "-m", "a árvore de agora")
    return kit


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def escrever(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def esperar(condicao, prazo=5):
    fim = time.time() + prazo
    while not condicao():
        if time.time() > fim:
            return False
        time.sleep(0.02)
    return True


class Painel:
    """O painel ligado num projeto da banca, e o que se vê dele de fora."""

    def __init__(self, p, ligar=True):
        self.p, self.m = p, p.maquina
        self.comum = os.path.join(p.pasta, ".git")
        self.guarda = os.path.join(self.comum, "prumo", "painel")
        self.codigo = os.path.join(self.guarda, "codigo")
        self.readme = os.path.join(self.guarda, "README.md")
        self.marca = os.path.basename(self.m.raiz) + "/"
        self.registro, self.segurar = (os.path.join(self.m.raiz, n) for n in ("desenhos", "segurar"))
        if ligar:
            self.ligar()

    def ligar(self, pasta=""):
        codigo, saida = self.m.rodar(pasta or self.p.pasta, "node", os.path.join(self.m.kit, "bin", "prumo.mjs"),
                                     "painel", "--sem-rede")
        assert codigo == 0, saida[-600:]

    def vivos(self):
        saida = subprocess.run(["ps", "-A", "-ww", "-o", "args="], capture_output=True, timeout=30).stdout
        return sum(self.marca in x and "/prumo/painel/codigo " in x
                   for x in saida.decode("utf-8", "replace").split("\n"))

    def quieto(self, prazo=20):
        """Nenhum processo do painel, três vezes seguidas."""
        seguidas = []

        def parado():
            seguidas.append(not self.vivos())
            return seguidas[-3:] == [True] * 3
        return esperar(parado, prazo)

    def mudar(self, rel, antes, depois):
        caminho = os.path.join(self.codigo, "painel", rel)
        texto = ler(caminho)
        assert antes in texto, (rel, antes)
        escrever(caminho, texto.replace(antes, depois))

    def contar(self):
        """Faz a cópia anotar cada desenho e parar nele enquanto houver o arquivo `segurar`."""
        with open(os.path.join(self.codigo, "painel", "gravar.py"), "a", encoding="utf-8") as f:
            f.write("\n\n_desenho = desenho\n\n\ndef desenho(lugar, arquivos):\n"
                    "    with open(%r, 'a') as f:\n        f.write(lugar.painel + '\\n')\n"
                    "    while os.path.exists(%r):\n        time.sleep(0.02)\n"
                    "    return _desenho(lugar, arquivos)\n" % (self.registro, self.segurar))

    def desenhos(self):
        return ler(self.registro).split("\n")[:-1]

    @contextlib.contextmanager
    def segurado(self):
        escrever(self.segurar, "")
        try:
            yield
        finally:
            os.remove(self.segurar)

    def commit(self, pasta="", *mais, **env):
        return self.m.rodar(pasta or self.p.pasta, "git", "commit", "-q", "--allow-empty", "--no-verify", "-m",
                            "chore: ajuste", *mais, mais=env)

    def titulo(self, novo):
        rel = os.path.join(self.p.pasta, "docs", "plans", P + ".md")
        escrever(rel, re.sub(r"\A# .*", "# " + novo, ler(rel)))

    def diz(self, texto):
        return esperar(lambda: texto in ler(self.readme))

    def redesenhou(self, faz, readme=""):
        """`faz()` e o README, escrito de novo em até 5 s."""
        readme = readme or self.readme
        antes = os.stat(readme).st_ino
        faz()
        return esperar(lambda: os.stat(readme).st_ino != antes)

    def segunda(self):
        """Outra pasta de trabalho, já com o painel: (a pasta, o README dela)."""
        pasta = os.path.join(self.m.raiz, "segunda pasta")
        self.p.git("worktree", "add", "-q", pasta, "-b", "segunda")
        self.quieto()
        self.ligar(pasta)
        return pasta, os.path.join(self.comum, "worktrees", "segunda-pasta", "prumo", "painel", "README.md")


@contextlib.contextmanager
def projeto(nome="loja"):
    with banca.Maquina(kit=KIT) as m:
        p = m.projeto(nome)
        p.plano(P, titulo="Catálogo de fotos", tarefas=3)
        yield p


def redesenho():
    """commit, troca de branch e merge redesenham o README"""
    nome = "commit, troca de branch e merge redesenham o README"
    with projeto() as p:
        painel = Painel(p)
        p.plano(P, titulo="Depois do commit", tarefas=3)
        conferir(nome + ": o commit", painel.diz("Depois do commit"), ler(os.path.join(painel.guarda, "erro.txt")))
        p.git("switch", "-q", "-c", "outro")
        p.plano(P, titulo="Só no outro branch", tarefas=3)
        conferir(nome + ": o commit no branch novo", painel.diz("Só no outro branch"))
        p.git("switch", "-q", "main")
        conferir(nome + ": a volta ao branch", painel.diz("Depois do commit"))
        p.git("merge", "-q", "--ff-only", "outro")
        conferir(nome + ": o merge", painel.diz("Só no outro branch"))
        painel.titulo("Emendado")
        p.git("commit", "-q", "-a", "--amend", "--no-edit")
        conferir(nome + ": o commit --amend", painel.diz("Emendado"))

        # o ambiente que o git dá ao gancho: índice temporário, e uma pasta plantada que não pode ser importada
        painel.quieto()
        painel.titulo("Só este arquivo")
        escrever(os.path.join(p.pasta, "app.py"), "x = 2\n")
        p.git("add", "app.py")
        for rel in ("json.py", "painel/__init__.py"):
            os.makedirs(os.path.dirname(os.path.join(p.pasta, rel)), exist_ok=True)
            escrever(os.path.join(p.pasta, rel), "raise SystemExit('plantado')\n")
        painel.contar()
        indice = os.path.join(painel.comum, "index")
        with painel.segurado():
            codigo, saida = painel.commit("", "docs", PYTHONPATH=p.pasta)
            chegou = esperar(painel.desenhos)
            with open(indice, "rb") as f:
                antes = f.read()
        painel.quieto()
        with open(indice, "rb") as f:
            depois = f.read()
        conferir(nome + ": commit de um arquivo, com código plantado na raiz",
                 codigo == 0 and chegou and painel.diz("Só este arquivo") and antes == depois
                 and not os.path.exists(indice + ".lock") and not os.path.exists(os.path.join(painel.guarda, "erro.txt")),
                 (saida, ler(os.path.join(painel.guarda, "erro.txt"))))


def pedidos():
    with projeto() as p:
        painel = Painel(p)
        pasta, readme = painel.segunda()
        da_segunda = os.path.dirname(readme)
        conferir("o commit na segunda pasta de trabalho muda o README da principal",
                 painel.redesenhou(lambda: painel.commit(pasta)))
        painel.quieto()
        painel.contar()

        with painel.segurado():
            painel.commit()
            comecou = esperar(painel.desenhos)
            painel.commit(pasta)
            painel.commit()
            sozinho = esperar(lambda: painel.vivos() == 1)
        painel.quieto()
        conferir("pedidos de duas pastas durante um desenho são atendidos os dois",
                 comecou and sozinho and sorted(painel.desenhos()) == sorted([painel.guarda] * 2 + [da_segunda]),
                 painel.desenhos())

        os.remove(painel.registro)
        aviso = "for i in 1 2 3 4 5 6 7 8 9 10; do sh spec/_fontes/hooks/aviso-painel $$; done"
        p.rodar("sh", "-c", aviso)
        painel.quieto()
        conferir("10 pedidos seguidos dão no máximo 3 desenhos", 1 <= len(painel.desenhos()) <= 3, painel.desenhos())

        descritor = os.open(os.path.join(painel.guarda, "trava"), os.O_RDWR)
        fcntl.flock(descritor, fcntl.LOCK_EX)
        try:
            painel.commit(pasta)
            painel.quieto()
            anotado = [json.loads(x) for x in ler(os.path.join(painel.guarda, "pedido")).split("\n") if x]
        finally:
            os.close(descritor)
        conferir("com a vez de outro, o pedido fica anotado com a pasta de onde veio", anotado == [pasta], anotado)
        conferir("o comando atende o que ficou pedido enquanto a vez era dele",
                 painel.redesenhou(painel.ligar, readme) and painel.quieto()
                 and ler(os.path.join(painel.guarda, "pedido")) == "")
        escrever(os.path.join(painel.guarda, "pedido"), json.dumps(pasta) + "\n")
        conferir("o --json, que não grava o painel, também atende o que ficou pedido",
                 painel.redesenhou(lambda: p.painel("--json", "--sem-rede"), readme) and painel.quieto())

        with projeto("outro") as q:
            alheio = Painel(q)
            antes = os.stat(alheio.readme).st_ino
            q.rodar(sys.executable, "-I", painel.codigo, "git", "0")
            conferir("a cópia de um projeto não faz nada em outro",
                     os.stat(alheio.readme).st_ino == antes and not ler(os.path.join(alheio.guarda, "pedido")))


def rebase():
    with projeto() as p:
        rel = "spec/_fontes/kit.json"
        kit = json.loads(p.ler(rel))
        kit.setdefault("git", {})["mensagem"] = "neutra"
        p.escrever(rel, json.dumps(kit))
        p.git("add", rel)
        p.rodar("git", "commit", "-q", "--no-verify", "-m", "chore: mensagem neutra")
        painel = Painel(p)
        p.git("switch", "-q", "-c", "longo")
        for i in range(6):
            p.escrever("src/%d.py" % i, "x = %d\n" % i)
            if i == 5:
                painel.titulo("Fim do rebase")
            p.git("add", "-A", "src", "docs")
            painel.commit(PRUMO_TAREFA="T-002")
        p.git("switch", "-q", "main")
        p.escrever("src/base.py", "x = 0\n")
        p.git("add", "src")
        painel.commit()
        p.git("switch", "-q", "longo")
        painel.quieto()
        painel.contar()
        with painel.segurado():
            codigo, saida = p.rodar("git", "rebase", "-q", "main")
            sozinho = esperar(lambda: painel.vivos() == 1, 10)
        acabou = painel.quieto()
        mapa = ler(os.path.join(painel.comum, "prumo", "mapa"))
        novos = p.git("rev-list", "main..HEAD").split()
        conferir("o post-rewrite ainda lê os pares do rebase, depois do aviso",
                 codigo == 0 and len(novos) == 6 and all("T-002\t%s\n" % x in mapa for x in novos), (saida, mapa))
        conferir("o rebase solta poucos desenhos, nenhum processo fica, e o README diz o fim",
                 sozinho and acabou and len(painel.desenhos()) == 2 and painel.diz("Fim do rebase"), painel.desenhos())


def sem_python(m):
    """Um PATH com tudo o que havia, menos o python."""
    caixa = os.path.join(m.raiz, "sem-python")
    os.makedirs(caixa)
    for pasta in m.env["PATH"].split(os.pathsep):
        for nome in os.listdir(pasta) if os.path.isdir(pasta) else ():
            destino = os.path.join(caixa, nome)
            if not nome.startswith("python") and not os.path.lexists(destino):
                os.symlink(os.path.join(pasta, nome), destino)
    return caixa


def igual():
    """painel quebrado ou desligado: o comando da pessoa sai igual"""
    nome = "painel quebrado ou desligado: o comando da pessoa sai igual"
    with projeto() as p:
        painel = Painel(p, ligar=False)

        def comandos(**env):
            # os descritores 3 e 9 repetem a saída: preso neles, o redesenho seguraria quem lê o comando
            antes = time.time()
            saidas = [p.rodar("sh", "-c", c + " 3>&1 9>&1", mais=env) for c in (
                "git commit --allow-empty --no-verify -m 'chore: ajuste'", "git switch -c passa", "git switch main",
                "git branch -d passa")]
            return [(c, re.sub(r"\b[0-9a-f]{7,40}\b|by \d+ commits?", "X", s)) for c, s in saidas], time.time() - antes

        def aviso(**env):
            return p.rodar("sh", "-c", "printf 'a b\\n' | { sh spec/_fontes/hooks/aviso-painel 0; echo $?; cat; }",
                           mais=env)

        base, levou = comandos()
        conferir(nome + ": desligado, o aviso sai 0, calado, sem ler a entrada", aviso() == (0, "0\na b\n"), aviso())
        painel.ligar()
        sem = {"PATH": sem_python(p.maquina)}
        assert p.maquina.rodar(p.pasta, "sh", "-c", "command -v python3", mais=sem)[0] != 0
        antes = os.stat(painel.readme).st_ino
        saidas, _ = comandos(**sem)
        conferir(nome + ": sem python3", saidas == base and os.stat(painel.readme).st_ino == antes
                 and aviso(**sem) == (0, "0\na b\n"), (saidas, base))
        ligado, _ = comandos()
        conferir(nome + ": ligado", ligado == base and aviso() == (0, "0\na b\n"), (ligado, base))
        painel.quieto()
        painel.contar()
        with painel.segurado():
            parado, durou = comandos()
            preso = painel.vivos()
        conferir(nome + ": com o redesenho parado, e sem esperar por ele",
                 parado == base and preso >= 1 and durou < levou + 8, (durou, levou, preso, parado))
        painel.quieto()
        escrever(os.path.join(painel.codigo, "__main__.py"), "isto não é python (\n")
        quebrado, _ = comandos()
        conferir(nome + ": quebrado", quebrado == base and aviso() == (0, "0\na b\n"), (quebrado, base))


def teto():
    with projeto() as p:
        painel = Painel(p)
        lidos, erro = (os.path.join(painel.guarda, n) for n in ("lidos.json", "erro.txt"))
        validador = os.path.join(painel.codigo, "verificar-plano.sh")
        original = ler(validador)
        painel.mudar("gatilho.py", "PRAZO = 20", "PRAZO = 2")
        falso = os.path.join(p.maquina.raiz, "git-falso")
        os.makedirs(falso)
        sono = "sleep 6153.%d" % os.getpid()  # só o desta corrida
        escrever(os.path.join(falso, "git"), '#!/bin/sh\ncase "$*" in *for-each-ref*) exec %s ;; esac\n'
                 'exec %s "$@"\n' % (sono, shutil.which("git")))
        os.chmod(os.path.join(falso, "git"), 0o755)

        def dormindo():
            return subprocess.run(["ps", "-A", "-ww", "-o", "args="], capture_output=True, timeout=30,
                                  universal_newlines=True, errors="replace").stdout.count(sono)

        temporarios = os.path.join(p.maquina.raiz, "temporarios")
        os.makedirs(temporarios)

        def rodar(env):
            for sobra in (lidos, erro):
                if os.path.exists(sobra):
                    os.remove(sobra)
            antes = time.time()
            codigo, _ = p.rodar(sys.executable, "-I", painel.codigo, "git", "0", mais=dict(env, TMPDIR=temporarios))
            return codigo, time.time() - antes

        for quem, texto, env in (("o validador", "%s &\n%s\n" % (sono, sono), {}),
                                 ("o git, que vai para outra sessão", original,
                                  {"PATH": falso + os.pathsep + p.maquina.env["PATH"]})):
            escrever(validador, texto)
            codigo, durou = rodar(env)
            conferir("passou do teto com %s parado: o processo termina, anota o erro e nada fica vivo" % quem,
                     codigo != 0 and 2 <= durou < 6 and "PassouDoPrazo" in ler(erro) and esperar(lambda: not dormindo()),
                     (codigo, durou, ler(erro), dormindo()))

        escrever(validador, "sleep 9\n")
        painel.mudar("gatilho.py", "PRAZO = 2", "PRAZO = 1")
        painel.mudar("gatilho.py", "relogio.start()", "pass")
        codigo, durou = rodar({})
        conferir("sem a outra linha de execução, o sistema encerra", codigo == -signal.SIGALRM and durou < 8.5,
                 (codigo, durou))
        conferir("o redesenho encerrado pelo teto não deixa pasta temporária", os.listdir(temporarios) == [],
                 os.listdir(temporarios))


def falha():
    with projeto() as p:
        painel = Painel(p)
        erro = os.path.join(painel.guarda, "erro.txt")
        telas = os.path.join(painel.codigo, "painel", "desenho", "telas.py")
        original = ler(telas)
        escrever(telas, original + "\n\ndef desenhar(*_):\n    raise KeyError('segredo')\n")
        painel.commit()
        anotou = esperar(lambda: ler(erro))
        acabou = painel.quieto()
        conferir("o desenho que falha anota o erro, sem a mensagem, e não repete",
                 anotou and acabou and ler(erro).startswith("KeyError em ") and "segredo" not in ler(erro), ler(erro))
        escrever(telas, original)
        conferir("o desenho seguinte sai, e o erro fica para o comando mostrar",
                 painel.redesenhou(painel.commit) and ler(erro).startswith("KeyError"))

        painel.quieto()
        carregou = os.path.join(p.maquina.raiz, "carregou")
        painel.mudar("gatilho.py", "        _esperar(int(argv[1]))", "        open(%r, 'w').close()\n"
                     "        _esperar(int(argv[1]))" % carregou)
        dorme = subprocess.Popen(["sleep", "30"])
        espera = subprocess.Popen([sys.executable, "-I", painel.codigo, "git", str(dorme.pid)], cwd=p.pasta,
                                  env=p.maquina.env)
        esperar(lambda: os.path.exists(carregou), 15)
        codigo, saida = p.painel("--remover")[:2]
        vivo = espera.poll() is None
        dorme.kill()
        dorme.wait()
        conferir("o painel tirado enquanto o redesenho esperava o gancho não volta",
                 codigo == 0 and vivo and espera.wait(20) == 0 and not os.path.exists(painel.guarda),
                 (saida, vivo, os.path.exists(painel.guarda)))


def versao():
    """a cópia mais velha que o kit para e pede o comando"""
    nome = "a cópia mais velha que o kit para e pede o comando"
    with projeto() as p:
        painel = Painel(p)
        pasta, readme = painel.segunda()
        rel = "spec/_fontes/kit.json"
        copia = os.path.join(painel.codigo, "versao.json")
        kit = json.loads(p.ler(rel))

        def com(da_copia, do_projeto):
            escrever(copia, da_copia)
            p.escrever(rel, json.dumps(dict(kit, versao=do_projeto)))
            painel.commit(pasta)
            painel.quieto()

        antes = ler(painel.readme)
        com('{"versao": "1.9.0"}', "v1.10.0")
        parado = ler(painel.readme)
        linhas = parado.split("\n")
        conferir(nome + ": a frase e o comando no topo, o resto como estava",
                 "parou de se atualizar" in linhas[0] and "`npx @bsdesenv/prumo@1.10.0 painel`" in linhas[0]
                 and "\n".join(linhas[2:]) == antes, linhas[:3])
        conferir(nome + ": nas duas pastas", "parou de se atualizar" in ler(readme).split("\n")[0])
        com('{"versao": "1.9.0"}', "1.10.0")
        conferir(nome + ": repetir não empilha avisos", ler(painel.readme) == parado, ler(painel.readme)[:400])
        com('{"versao": "1.10.0"}', "1.9.0")
        conferir(nome + ": a cópia mais nova segue, comparando por número",
                 "parou de se atualizar" not in ler(painel.readme), ler(painel.readme)[:300])
        com('{"versao": "1.9.0"}', "1.10.0")
        com('{"vers', "1.10.0")
        conferir(nome + ": versão que não se lê não para o painel",
                 "parou de se atualizar" not in ler(painel.readme)
                 and not os.path.exists(os.path.join(painel.guarda, "erro.txt")))


def atualizado():
    """quem vem da 1.11.0: o gancho intacto é trocado e redesenha; o editado fica"""
    nome = "o projeto da %s, atualizado" % ANTES
    ganchos = ("post-commit", "post-checkout", "post-rewrite")
    rels = {h: "spec/_fontes/hooks/" + h for h in ganchos}

    def da_versao(h):
        return subprocess.run(["git", "-C", RAIZ, "show", "%s:pecas/hooks/%s" % (ANTES, h)], check=True,
                              capture_output=True, timeout=60).stdout.decode("utf-8")

    for editado in ("", "post-commit"):
        with projeto() as p:
            de_antes = {h: da_versao(h) + ("# do projeto\n" if h == editado else "") for h in ganchos}
            for h in ganchos:
                p.escrever(rels[h], de_antes[h])
            aviso = os.path.join(p.pasta, "spec", "_fontes", "hooks", "aviso-painel")
            os.rename(aviso, os.path.join(p.maquina.raiz, "aviso-que-a-1.11.0-nao-tinha"))

            def atualizar(*args):
                return p.rodar(sys.executable, os.path.join(p.maquina.kit, "atualizar.py"), *args)

            codigo, saida = atualizar("--aplicar")
            agora = {h: p.ler(rels[h]) for h in ganchos}
            novo = {h: ler(os.path.join(KIT, "pecas", "hooks", h)) for h in ganchos}
            painel = Painel(p)

            def redesenha(faz):
                painel.quieto()
                return painel.redesenhou(faz)

            checkout = redesenha(lambda: p.git("switch", "-q", "-c", "outro"))
            if editado:
                frase = "--trocar %s troca" % rels[editado]
                conferir(nome + ": o gancho editado fica, e a saída diz qual e como trocar",
                         codigo == 1 and agora[editado] == de_antes[editado] and frase in saida, (codigo, saida))
                conferir(nome + ": o editado não prende os outros",
                         checkout and all(agora[h] == novo[h] for h in ganchos if h != editado), (saida, checkout))
                continue
            segunda = atualizar()
            conferir(nome + ": os três ganchos são os do kit, e a segunda rodada não acha o que fazer",
                     codigo == 0 and agora == novo and segunda[0] == 0, (codigo, saida, segunda))
            commit = redesenha(painel.commit)
            amend = redesenha(lambda: painel.commit("", "--amend"))
            conferir(nome + ": commit, checkout e amend redesenham o README", commit and checkout and amend,
                     (commit, checkout, amend))


def rodar_o_grupo(grupo):
    try:
        grupo()
    except Exception:  # um grupo que quebra não esconde os outros
        conferir("o grupo %s roda até o fim" % grupo.__name__, False, traceback.format_exc())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="painel ganchos é-") as caixa:
        tempfile.tempdir = os.path.realpath(caixa)
        KIT = clonar_o_kit(tempfile.tempdir)
        with ThreadPoolExecutor(4) as juntos:
            list(juntos.map(rodar_o_grupo, (redesenho, pedidos, rebase, igual, teto, falha, versao, atualizado)))
    print("painel-gatilhos: %d de %d" % (TOTAL - len(FALHAS), TOTAL))
    sys.exit(1 if FALHAS else 0)
