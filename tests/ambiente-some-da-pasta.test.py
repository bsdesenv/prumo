#!/usr/bin/env python3
"""O arquivo do ambiente que some da pasta volta, e apagar é um pedido (`salvar --apagar`).

A bancada é a do ambiente-dois-devs: servidores bare locais, HOME e GIT_CONFIG_GLOBAL próprios, num tempdir.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, os.path.join(os.path.dirname(os.path.realpath(__file__)), arquivo))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


D = _carregar("bancada", "ambiente-dois-devs.test.py")
Dev, Mesa, conferir, rodar, KIT = D.Dev, D.Mesa, D.conferir, D.rodar, D.KIT
morrer = _carregar("juncao", "ambiente-juncao.test.py").morrer  # o ambiente.py morto no meio de uma escrita
sys.path.insert(0, KIT)
from instalador import destinos  # noqa: E402
from instalador import problemas as P  # noqa: E402
from instalador.ambiente import pasta, sobreposto  # noqa: E402

PLANO, PRODUTO, TEXTO = D.PLANO, D.PRODUTO, D.TEXTO
OUTRO = "docs/plans/151226-y.md"
OUTRO_SERVIDOR = "https://outro.exemplo.test/org/ambiente.git"
REGRAS = "CLAUDE.md"
KITJ = "spec/_fontes/kit.json"
GANCHO = "spec/_fontes/hooks/pre-push"
AJUSTES = ".claude/settings.json"
TUDO = {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}
SALVOS = (AJUSTES, REGRAS, PLANO, OUTRO, PRODUTO, GANCHO, KITJ)
TIRAR = ("rm", "-rq", "--cached", "docs/plans", "spec", ".claude", REGRAS)
VELHO, COPIA = "velho\n", "é igual a uma versão que o git do código guarda"
EDITADA = "foi editado em cima de outra cópia do git do código"
# Os caminhos em blocos de 2: nenhum comando leva mais, e a resposta é a mesma de um comando só.
EM_BLOCOS = """import os, sys
sys.path.insert(0, {kit!r})
from instalador.ambiente import do_codigo as G
caminhos = [os.fsencode(c) for c in {salvos!r}]
def tudo():
    return G.rastreados(".", caminhos), G.na_pasta(".", caminhos), G.historia(".", caminhos, "--all", "HEAD")
inteiro, ler, maior = tudo(), G._ler, [0]
def contar(projeto, *args, **mais):
    maior[0] = max(maior[0], len(args) - args.index("--") - 1)
    return ler(projeto, *args, **mais)
G.POR_VEZ, G._ler = 2, contar
print(tudo() == inteiro, maior[0], len(inteiro[2]))
"""
SEM_HORA = """import re, sys
sys.path.insert(0, {kit!r})
import ambiente
from instalador.ambiente import do_codigo as G
G.BLOCO = re.compile(rb"outro formato")
sys.exit(ambiente.main(["salvar"]))
"""
HORAS = """import os, sys
sys.path.insert(0, {kit!r})
from instalador.ambiente import do_codigo as G
codigo = G.no_indice(".", [])
vistas = G.vistas(".", codigo)
certas = 0
for nome, (_, hora) in vistas.items():
    seg, nano = divmod(os.lstat(nome).st_mtime_ns, 10 ** 9)
    certas += hora in (b"%d:%d" % (seg, nano), b"%d:0" % seg)
print(len(codigo), len(vistas), certas)
"""
REGRAVAR = """import json, os, sys
sys.path.insert(0, {kit!r})
from instalador.tela import escolhas
avisos = []
with open("spec/_fontes/kit.json") as f:
    escolhas.regravar_ambiente(os.getcwd(), json.load(f), True, avisos, None)
sys.exit("\\n".join(avisos) or 0)
"""


def caminho(dev, rel):
    return os.path.join(dev.projeto, rel)


def bancada(tmp, nome, tirar=True, kit_antigo=None):
    """A Ana tinha o ambiente no código. O branch antigo ainda o guarda, com a versão velha; o main já não, ou, sem
    `tirar`, também guarda. Com `kit_antigo`, o kit.json que o branch antigo guarda é esse, de antes de o ambiente ir
    à parte."""
    mesa = Mesa.__new__(Mesa)
    mesa.raiz = os.path.join(tmp, nome)
    os.makedirs(mesa.raiz)
    mesa.origem, mesa.srv = os.path.join(mesa.raiz, "origem.git"), os.path.join(mesa.raiz, "ambiente.git")
    env = {"PATH": os.environ["PATH"], "HOME": mesa.raiz, "GIT_CONFIG_GLOBAL": os.devnull}
    for repo in (mesa.origem, mesa.srv):
        rodar(["git", "init", "-q", "--bare", repo], mesa.raiz, env)
        rodar(["git", "--git-dir", repo, "symbolic-ref", "HEAD", "refs/heads/main"], mesa.raiz, env)
    ana = Dev(mesa, "ana")
    kit = '{"git": {"destinos": {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}}}\n'
    for rel, texto in (("app.py", "x = 1\n"), (PLANO, "velho\n"), (OUTRO, "velho y\n"), (PRODUTO, "velho p\n"),
                       (REGRAS, "regras velhas\n"), (KITJ, kit_antigo or kit), (GANCHO, "#!/bin/sh\n"),
                       (AJUSTES, "{}\n")):
        ana.escrever(rel, texto)
    ana.git("add", "-A")
    ana.git("commit", "-qm", "tudo junto")
    ana.git("branch", "antigo")
    ana.escrever(KITJ, kit)
    with open(caminho(ana, ".git/info/exclude"), "a", encoding="utf-8") as f:
        f.write("\n".join(destinos.linhas_exclude(TUDO, destinos.GRUPOS_PADRAO)) + "\n")
    rc, saida = ana.amb("iniciar")
    assert rc == 0, saida
    ana.sob("remote", "add", "ambiente", mesa.srv)
    with open(os.path.join(ana.gitdir(), "prumo", "remoto-confirmado"), "w", encoding="utf-8") as f:
        f.write("local\n")
    if tirar:
        ana.git(*TIRAR)
        ana.git("commit", "-qm", "o ambiente sai do codigo")
    for rel, texto in ((PLANO, TEXTO), (OUTRO, "plano y\n"), (PRODUTO, "produto novo\n"), (REGRAS, "regras novas\n")):
        ana.escrever(rel, texto)
    os.chmod(caminho(ana, GANCHO), 0o755)
    for args in (("salvar",), ("enviar",)):
        rc, saida = ana.amb(*args)
        assert rc == 0, saida
    mesa.ana = ana
    return mesa


def foto(dev):
    return {rel: dev.ler(rel) for rel in SALVOS}


def no_ambiente(dev):
    return sorted(dev.sob("ls-tree", "-r", "--name-only", "HEAD").splitlines())


def no_servidor(mesa):
    return sorted(mesa.no_servidor("ls-tree", "-r", "--name-only", "main").splitlines())


def n_commits(dev):
    return int(dev.sob("rev-list", "--count", "HEAD"))


def ida_ao_antigo(dev):
    dev.git("checkout", "-q", "antigo")
    dev.git("checkout", "-q", "main")


def caso_volta(tmp):
    mesa = bancada(tmp, "volta")
    ana = mesa.ana
    antes, head, servidor = foto(ana), ana.head(), mesa.topo()
    ida_ao_antigo(ana)
    conferir("a ida ao branch antigo e a volta esvaziam a pasta, com o kit.json junto",
             all(ana.ler(rel) is None for rel in SALVOS))

    rc, saida = ana.amb("estado")
    conferir("o estado diz quantos faltam, sem contar como mudança por salvar, e manda receber",
             rc == 0 and "não foram salvas: 0" in saida and "não estão na pasta: 7" in saida
             and "Próximo passo: rode `" in saida and "receber" in saida.split("Próximo passo:")[1], saida)
    conferir("o estado não traz nada de volta", ana.ler(PLANO) is None)

    rc, saida = ana.amb("receber")
    conferir("sem o gancho, o receber traz tudo, com o conteúdo salvo, e sai 0", rc == 0 and foto(ana) == antes, saida)
    conferir("a tela diz quantos voltaram, quais, e como apagar de vez",
             "7 arquivos do ambiente não estavam na pasta e voltaram" in saida and "  " + PLANO in saida
             and "salvar --apagar" in saida, saida)
    conferir("o bit de execução volta", os.access(caminho(ana, GANCHO), os.X_OK)
             and not os.access(caminho(ana, PLANO), os.X_OK))
    conferir("nada é gravado, nem no ambiente nem no servidor", ana.head() == head and mesa.topo() == servidor)
    rc, saida = ana.amb("estado")
    conferir("depois da volta o estado não acusa mudança nem falta",
             "não foram salvas: 0" in saida and "não estão na pasta" not in saida, saida)

    ida_ao_antigo(ana)
    rc, saida = ana.amb("salvar")
    conferir("o salvar também traz, sai 0 e não grava apagado",
             rc == 0 and foto(ana) == antes and ana.head() == head and "voltaram" in saida, saida)
    ida_ao_antigo(ana)
    rc, saida = ana.amb("iniciar")
    conferir("o iniciar de quem já tem ambiente traz antes de ler o kit.json",
             rc == 0 and foto(ana) == antes and ana.head() == head and "voltaram" in saida, saida)


def caso_outras_limpezas(tmp):
    mesa = bancada(tmp, "limpezas")
    ana = mesa.ana
    antes, head = foto(ana), ana.head()

    ana.git("clean", "-qfdx")
    rc, saida = ana.amb("salvar")
    conferir("depois do git clean -fdx, o salvar traz tudo e não grava apagado",
             rc == 0 and foto(ana) == antes and ana.head() == head, saida)

    ana.git("clean", "-qfdx", "docs")
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("só os planos limpos: o salvar os traz e o servidor não perde o plano",
             rc == rc2 == 0 and foto(ana) == antes and PLANO in no_servidor(mesa), saida + outra)

    ana.git("checkout", "-q", "-b", "meio")
    ana.escrever(PLANO, "velho\n")
    ana.git("add", "-f", PLANO)
    ana.git("commit", "-qm", "um branch com so o plano")
    ana.git("checkout", "-q", "main")
    faltava = ana.ler(PLANO) is None
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("só o plano tirado pela troca de branch: volta, e o servidor continua com ele",
             faltava and rc == rc2 == 0 and foto(ana) == antes and PLANO in no_servidor(mesa), saida + outra)

    ana.git("reset", "-q", "--hard", "antigo")
    ana.git("reset", "-q", "--hard", "main@{1}")
    faltava = ana.ler(PLANO) is None
    rc, saida = ana.amb("receber")
    conferir("depois do git reset --hard, o receber traz tudo",
             faltava and rc == 0 and foto(ana) == antes and ana.head() == head, saida)


def caso_edicao(tmp):
    mesa = bancada(tmp, "edicao")
    ana = mesa.ana
    ana.escrever(PLANO, "edição que ainda não salvei\n")
    os.remove(caminho(ana, REGRAS))
    rc, saida = ana.amb("receber")
    conferir("a edição por salvar fica como está",
             rc == 0 and ana.ler(PLANO) == "edição que ainda não salvei\n" and ana.ler(REGRAS) == "regras novas\n",
             saida)


def caso_bloqueado(tmp):
    mesa = bancada(tmp, "bloqueado")
    ana = mesa.ana
    antes, head, salvos = foto(ana), ana.head(), no_ambiente(ana)
    fora = os.path.join(mesa.raiz, "fora")
    os.makedirs(fora)
    shutil.rmtree(caminho(ana, ".claude"))
    ana.escrever(".claude", "um arquivo no lugar da pasta\n")  # o primeiro da lista do git
    os.remove(caminho(ana, REGRAS))
    ana.escrever(REGRAS + "/dentro.md", "uma pasta no lugar do arquivo\n")
    shutil.rmtree(caminho(ana, "docs/plans"))
    os.symlink(fora, caminho(ana, "docs/plans"))
    os.remove(caminho(ana, PRODUTO))
    os.remove(caminho(ana, GANCHO))
    rc, saida = ana.amb("receber")
    conferir("o caminho bloqueado não impede os outros de voltar",
             rc == 0 and ana.ler(PRODUTO) == antes[PRODUTO] and ana.ler(GANCHO) == antes[GANCHO], saida)
    conferir("a tela diz o que ficou e o que está no lugar",
             "Não trouxe de volta" in saida and AJUSTES + ": há um arquivo em .claude" in saida
             and REGRAS + ": há uma pasta em " + REGRAS in saida and PLANO + ": há um link em docs/plans" in saida,
             saida)
    conferir("nada é escrito no que está no caminho, nem através do link",
             os.listdir(fora) == [] and os.path.isfile(caminho(ana, ".claude"))
             and ana.ler(".claude") == "um arquivo no lugar da pasta\n"
             and os.path.isfile(caminho(ana, REGRAS + "/dentro.md")) and os.path.islink(caminho(ana, "docs/plans")))
    rc, saida = ana.amb("salvar")
    conferir("o salvar sai 0 e não grava o bloqueado como apagado",
             rc == 0 and ana.head() == head and no_ambiente(ana) == salvos and "Ficou de fora" in saida, saida)

    # o link para fora que tem os mesmos arquivos do outro lado
    os.makedirs(os.path.join(fora, "a"))
    for rel in (PLANO, OUTRO):
        with open(os.path.join(fora, os.path.basename(rel)), "w", encoding="utf-8") as f:
            f.write("de fora\n")
    rc, saida = ana.amb("salvar")
    conferir("e o que há do outro lado do link não entra nem conta como o plano",
             rc == 0 and ana.head() == head and PLANO + ": há um link" in saida, saida)

    # o link para fora no lugar do próprio arquivo
    os.symlink(os.path.join(fora, "alvo"), caminho(ana, KITJ) + ".link")
    os.replace(caminho(ana, KITJ) + ".link", caminho(ana, KITJ))
    rc, saida = ana.amb("receber")
    conferir("o link para fora no lugar do arquivo é dito, e nada é escrito por ele",
             rc == 0 and KITJ + ": há um link em " + KITJ in saida and not os.path.exists(os.path.join(fora, "alvo")),
             saida)

    rc, saida = ana.amb("salvar", "--apagar", REGRAS)
    conferir("apagar o que está bloqueado tira do ambiente e deixa o que está no lugar",
             rc == 0 and REGRAS not in no_ambiente(ana) and ana.ler(REGRAS + "/dentro.md") is not None, saida)


def caso_apagar(tmp):
    mesa = bancada(tmp, "apagar")
    ana = mesa.ana
    # outra coisa pendente: uma mudança já no índice e um arquivo novo
    ana.escrever(PRODUTO, "pendente\n")
    ana.sob("add", PRODUTO)
    ana.escrever("docs/plans/151226-novo.md", "novo\n")
    n = n_commits(ana)
    rc, saida = ana.amb("salvar", "--apagar", PLANO)
    conferir("apagar de vez num commit só",
             rc == 0 and n_commits(ana) == n + 1 and ana.ler(PLANO) is None
             and ana.sob("diff-tree", "-r", "--name-status", "--no-commit-id", "HEAD").split() == ["D", PLANO], saida)
    conferir("e não leva junto o que mais está pendente",
             ana.sob("show", "HEAD:" + PRODUTO) == "produto novo"
             and ana.sob("diff", "--cached", "--name-only").split() == [PRODUTO]
             and ana.ler(PRODUTO) == "pendente\n" and ana.ler("docs/plans/151226-novo.md") == "novo\n", saida)

    estado = (ana.head(), foto(ana))
    for nome, pedido, motivo in (
            ("o que não está no ambiente", "app.py", "não está no ambiente"),
            ("o arquivo novo, que nunca foi salvo", "docs/plans/151226-novo.md", "não está no ambiente"),
            ("o arquivo com mudança por salvar", PRODUTO, "tem mudança por salvar"),
            ("a pasta com arquivo novo dentro", "docs/plans", "tem mudança por salvar"),
            ("a raiz do projeto", ".", "não está no ambiente")):
        rc, saida = ana.amb("salvar", "--apagar", OUTRO, pedido) if pedido != "docs/plans" else \
            ana.amb("salvar", "--apagar", pedido)
        conferir("recusa com saída 1 e nada muda: " + nome,
                 rc == 1 and motivo in saida and (ana.head(), foto(ana)) == estado, saida)
    rc, saida = ana.amb("salvar", "--apagar")
    conferir("sem caminho é uso errado", rc == 2, saida)

    ana.amb("salvar")
    os.remove(caminho(ana, PRODUTO))
    rc, saida = ana.amb("salvar", "--apagar", PRODUTO)
    conferir("apagar o arquivo que já está fora da pasta", rc == 0 and PRODUTO not in no_ambiente(ana), saida)
    rc, saida = ana.amb("salvar", "--apagar", "docs/plans/")
    conferir("uma pasta vale por tudo o que há nela, e a pasta vazia sai",
             rc == 0 and not any(c.startswith("docs/") for c in no_ambiente(ana))
             and not os.path.exists(caminho(ana, "docs")), saida)
    rc, saida = ana.amb("enviar")
    conferir("e o enviar tira do servidor",
             rc == 0 and not {PLANO, OUTRO, PRODUTO} & set(no_servidor(mesa)) and REGRAS in no_servidor(mesa), saida)
    rc, saida = ana.amb("receber")
    conferir("o apagado a pedido não volta", rc == 0 and ana.ler(PLANO) is None and "voltou" not in saida, saida)


def caso_renomeado(tmp):
    mesa = bancada(tmp, "nome")
    ana = mesa.ana
    antes, outro = "docs/plans/151226-so-do-ambiente.md", "docs/plans/151226-outro-do-ambiente.md"
    ana.escrever(antes, "um plano que o código nunca guardou\n")
    ana.escrever(outro, "outro que ele nunca guardou\n")
    ana.amb("salvar")
    novo, movido = "docs/plans/151226-renomeado.md", "spec/antes-era-plano.md"
    os.rename(caminho(ana, antes), caminho(ana, novo))
    os.rename(caminho(ana, outro), caminho(ana, movido))
    rc, saida = ana.amb("receber")
    conferir("o que mudou de nome ou de pasta não volta no receber",
             rc == 0 and ana.ler(antes) is None and ana.ler(outro) is None, saida)
    rc, saida, enviou = salvar_e_enviar(ana)
    conferir("trocar o nome do que o código nunca guardou continua sendo um salvar",
             rc == 0 and {novo, movido} <= set(no_servidor(mesa)) and not {antes, outro} & set(no_servidor(mesa))
             and ana.ler(antes) is None and "voltou" not in saida, saida + enviou)

    ana.escrever("spec/vazio.md", "")
    ana.escrever("spec/igual-a.md", "o mesmo\n")
    ana.escrever("spec/igual-b.md", "o mesmo\n")
    ana.amb("salvar")
    os.remove(caminho(ana, "spec/vazio.md"))
    ana.escrever("spec/outro-vazio.md", "")
    os.remove(caminho(ana, "spec/igual-a.md"))
    os.rename(caminho(ana, "spec/igual-b.md"), caminho(ana, "spec/igual-c.md"))
    rc, saida = ana.amb("salvar")
    conferir("arquivo vazio não é troca de nome: o antigo volta",
             rc == 0 and ana.ler("spec/vazio.md") == "" and "spec/vazio.md" in no_ambiente(ana), saida)
    conferir("um arquivo novo vale por um só: o outro, de mesmo conteúdo, volta",
             len([c for c in no_ambiente(ana) if c.startswith("spec/igual-")]) == 2
             and [ana.ler("spec/igual-a.md"), ana.ler("spec/igual-b.md")].count("o mesmo\n") == 1, saida)


def caso_modelo(tmp):
    """Um plano copiado para servir de modelo, sem mudar nada, e a ida ao branch antigo."""
    for mesa, ana, _, como in com_e_sem_gancho(tmp, "modelo", bancada):
        novo = "docs/plans/151226-modelo.md"
        ana.escrever(novo, TEXTO)
        ida_ao_antigo(ana)
        rc, saida, outra = salvar_e_enviar(ana)
        conferir("o plano copiado de modelo não tira o original do servidor, " + como,
                 rc == 0 and ana.ler(PLANO) == TEXTO and {PLANO, novo} <= set(no_servidor(mesa)), saida + outra)


def caso_juncao(tmp):
    mesa = Mesa(tmp, "juncao")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, TEXTO.replace("primeiro", "do beto"))
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "da ana"))
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    assert rc == 3 and "<<<<<<<" in ana.ler(PRODUTO), saida
    os.remove(caminho(ana, PRODUTO))
    os.remove(caminho(ana, PLANO))
    rc, saida = ana.amb("receber")
    conferir("com a junção por terminar, o que sumiu volta, o marcado com as marcas",
             rc == 3 and "<<<<<<<" in (ana.ler(PRODUTO) or "") and ana.ler(PLANO) == TEXTO, saida)
    marcado, head, servidor = ana.ler(PRODUTO), ana.head(), mesa.topo()
    for pedidos in ((PLANO,), (PRODUTO, PLANO)):
        rc, saida = ana.amb("salvar", "--apagar", *pedidos)
        conferir("com a junção por terminar, o --apagar do que ela não marcou recusa e nada muda: %d pedido(s)"
                 % len(pedidos),
                 rc == 1 and "só dá para apagar um arquivo que ela marcou" in saida and ana.head() == head
                 and ana.ler(PLANO) == TEXTO and ana.ler(PRODUTO) == marcado, saida)
    def sumir(novo_nome=None):
        if ana.ler(PRODUTO) is None:  # sem a volta anterior, o caso reprova em vez de parar
            return
        if novo_nome:
            os.rename(caminho(ana, PRODUTO), caminho(ana, novo_nome))
        else:
            os.remove(caminho(ana, PRODUTO))

    sumir()
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("o marcado apagado da pasta volta no salvar: a junção continua, e o servidor não muda",
             rc == 1 and rc2 == 3 and ana.ler(PRODUTO) == marcado and ana.head() == head and mesa.topo() == servidor,
             saida + outra)
    sumir("spec/outro-nome.md")
    rc, saida = ana.amb("salvar")
    conferir("o marcado que mudou de nome também volta, e não resolve a junção",
             rc == 1 and ana.ler(PRODUTO) == marcado and ana.head() == head, saida)


def trava(dev):
    """A trava do git ligada, com os dois ganchos fora do projeto: o branch antigo não os leva embora."""
    pasta = os.path.join(dev.mesa.raiz, "ganchos")
    os.makedirs(pasta)
    for nome in ("post-checkout", "post-merge"):
        shutil.copy(os.path.join(KIT, "pecas", "hooks", nome), pasta)
        os.chmod(os.path.join(pasta, nome), 0o755)
    dev.git("config", "core.hooksPath", pasta)


def com_e_sem_gancho(tmp, nome, montar):
    for gancho in (False, True):
        mesa = montar(tmp, nome + ("-com" if gancho else "-sem"))
        if gancho:
            trava(mesa.ana)
        yield mesa, mesa.ana, gancho, "com o gancho" if gancho else "sem o gancho"


def caso_juncao_some(tmp):
    """A pasta perde o marcado, pelo git, com a junção por terminar: ele volta, e nada se resolve sozinho."""
    for mesa, ana, gancho, como in com_e_sem_gancho(tmp, "juncao-some", juncao_pendente):
        antes, head, servidor = foto(ana), ana.head(), mesa.topo()
        ana.git("checkout", "-q", "antigo")
        rc, saida = ana.amb("salvar")
        ana.git("checkout", "-q", "main")
        na_volta = ana.ler(PLANO)
        rc2, outra = ana.amb("salvar")
        rc3, enviou = ana.amb("enviar")
        conferir("a ida ao branch antigo e a volta não resolvem a junção, " + como,
                 rc == rc2 == 1 and rc3 == 3 and na_volta == (antes[PLANO] if gancho else None) and foto(ana) == antes
                 and ana.head() == head and mesa.topo() == servidor, saida + outra + enviou)

        ana.git("clean", "-qfdx")
        esvaziada = ana.ler(PLANO) is None and ana.ler(KITJ) is None
        rc, saida = ana.amb("salvar")
        rc2, outra = ana.amb("enviar")
        voltou = (esvaziada and rc == 1 and rc2 == 3 and foto(ana) == antes and ana.head() == head
                  and mesa.topo() == servidor)
        ana.escrever(PLANO, "as duas\n")
        rc, enviou, mais = salvar_e_enviar(ana)
        conferir("git clean -fdx com a junção por terminar: tudo volta, o marcado com as marcas, e resolvida ela chega "
                 "inteira ao servidor, " + como,
                 voltou and rc == 0 and do_servidor(mesa, PLANO) == "as duas" and no_servidor(mesa) == no_ambiente(ana),
                 saida + outra + enviou + mais)


def caso_juncao_falta(tmp):
    """O marcado fora da pasta sem poder voltar: num branch que o rastreia, ou com outra coisa no lugar."""
    mesa = juncao_pendente(tmp, "juncao-falta")
    ana = mesa.ana
    head, servidor = ana.head(), mesa.topo()
    ana.git("checkout", "-q", "antigo")
    os.remove(caminho(ana, PLANO))
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("o marcado que falta num branch que o rastreia não volta nem fecha a junção",
             rc == 1 and rc2 == 3 and ana.ler(PLANO) is None and "não está na pasta, e a falta não a resolve" in saida
             and ana.head() == head and mesa.topo() == servidor, saida + outra)
    ana.escrever(PLANO, VELHO)
    rc, saida = ana.amb("salvar", "--apagar", PLANO)
    conferir("o --apagar do marcado não tira do branch antigo a cópia do código",
             rc == 1 and "Volte ao seu branch" in saida and ana.ler(PLANO) == VELHO, saida)
    ana.git("checkout", "-q", "main")
    ana.escrever(PLANO + "/dentro.md", "uma pasta no lugar\n")
    rc, saida = ana.amb("salvar")
    conferir("a pasta no lugar do marcado também não fecha a junção",
             rc == 1 and PLANO + ": há uma pasta" in saida and ana.head() == head and mesa.topo() == servidor, saida)


def dois_marcados(tmp, nome):
    """A Ana e o Beto mudaram a mesma linha de dois arquivos, e o receber dela parou nas marcas dos dois."""
    mesa = bancada(tmp, nome)
    ana = mesa.ana
    beto = beto_de(mesa)
    beto.escrever(PRODUTO, "produto do beto\n")
    beto.manda(PLANO, "do beto\n")
    ana.escrever(PRODUTO, "produto da ana\n")
    ana.escrever(PLANO, "da ana\n")
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    assert rc == 3 and "<<<<<<<" in ana.ler(PLANO) and "<<<<<<<" in ana.ler(PRODUTO), saida
    return mesa


def caso_apagar_marcado(tmp):
    for mesa, ana, _, como in com_e_sem_gancho(tmp, "apagar-um", juncao_pendente):
        servidor = no_servidor(mesa)
        rc, saida = ana.amb("salvar", "--apagar", PLANO)
        rc2, outra = ana.amb("enviar")
        conferir("apagar o único marcado termina a junção, e o enviar tira do servidor só ele, " + como,
                 rc == rc2 == 0 and "junção terminada" in saida and ana.ler(PLANO) is None
                 and no_servidor(mesa) == [c for c in servidor if c != PLANO], saida + outra)

    for mesa, ana, _, como in com_e_sem_gancho(tmp, "apagar-dois", dois_marcados):
        marcado, head, servidor = ana.ler(PRODUTO), ana.head(), no_servidor(mesa)
        rc, saida = ana.amb("salvar", "--apagar", PLANO)
        conferir("com dois marcados, apagar um deixa o outro por resolver, e a tela diz qual, " + como,
                 rc == 0 and "A junção continua por terminar" in saida and PRODUTO + ", linha" in saida
                 and ana.ler(PLANO) is None and ana.ler(PRODUTO) == marcado and ana.head() == head, saida)
        ida_ao_antigo(ana)
        ana.git("clean", "-qfdx")
        rc, saida = ana.amb("salvar")
        ficou = rc == 1 and ana.ler(PLANO) is None and ana.ler(PRODUTO) == marcado and ana.head() == head
        ana.escrever(PRODUTO, "as duas\n")
        rc, enviou, mais = salvar_e_enviar(ana)
        conferir("o apagado a pedido não volta, nem com o branch antigo e a limpeza, e o servidor perde só ele, " + como,
                 ficou and rc == 0 and no_servidor(mesa) == [c for c in servidor if c != PLANO]
                 and do_servidor(mesa, PRODUTO) == "as duas", saida + enviou + mais)

    mesa = dois_marcados(tmp, "apagar-desistir")
    ana = mesa.ana
    head, servidor = ana.head(), mesa.topo()
    rc, saida = ana.amb("salvar", "--apagar", PLANO)
    rc2, outra = ana.amb("receber", "--desistir")
    conferir("desistir depois de apagar um marcado o traz de volta como estava salvo",
             rc == rc2 == 0 and ana.ler(PLANO) == "da ana\n" and ana.ler(PRODUTO) == "produto da ana\n"
             and ana.head() == head and mesa.topo() == servidor, saida + outra)


def caso_enviar_esvaziado(tmp):
    mesa = Mesa(tmp, "enviar")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, "do beto\n")
    ana.escrever(PLANO, "da ana\n")
    ana.amb("salvar")
    os.remove(caminho(ana, PRODUTO))
    head, servidor = ana.head(), mesa.topo()
    rc, saida = ana.amb("enviar")
    conferir("o enviar não junta com o arquivo fora da pasta, e diz o que fazer",
             rc == 3 and "não está na pasta" in saida and PRODUTO in saida and "salvar" in saida
             and ana.head() == head and mesa.topo() == servidor, saida)
    ana.amb("salvar")
    os.remove(caminho(ana, ESTADO))
    rc, saida = ana.amb("enviar")
    conferir("o aviso do envio não conta o que sumiu como mudança por salvar",
             rc == 0 and "depois do último salvar" not in saida, saida)


ESTADO = D.ESTADO


def ignorar(dev):
    with open(caminho(dev, ".git/info/exclude"), "a", encoding="utf-8") as f:
        f.write("\n".join(destinos.linhas_exclude(TUDO, destinos.GRUPOS_PADRAO)) + "\n")


def beto_de(mesa):
    mesa.ana.git("push", "-q", "origin", "main")
    beto = Dev(mesa, "beto")
    ignorar(beto)
    if beto.git("ls-files", "--", REGRAS):  # o código ainda guarda a cópia: o Beto a tira antes de clonar
        beto.git("rm", "-rq", *TIRAR[3:])
        beto.git("commit", "-qm", "sai no clone do beto")
    rc, saida = beto.amb("clonar", mesa.srv)
    assert rc == 0, saida
    return beto


def salvo(dev, rel):
    return dev.sob("show", "HEAD:" + rel)


def do_servidor(mesa, rel):
    return mesa.no_servidor("show", "main:" + rel)


def salvar_e_enviar(dev):
    rc, saida = dev.amb("salvar")
    rc2, outra = dev.amb("enviar")
    return rc or rc2, saida, outra


def caso_branch_antigo(tmp):
    mesa = bancada(tmp, "antigo")
    ana = mesa.ana
    head, servidor = ana.head(), mesa.topo()
    ana.git("checkout", "-q", "antigo")
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("no branch antigo, o salvar e o enviar deixam o servidor com a versão nova e dizem o que ficou de fora",
             rc == 0 and ana.head() == head and mesa.topo() == servidor and ana.ler(PLANO) == VELHO
             and PLANO + ": " + COPIA in saida and REGRAS + ": " + COPIA in saida
             and "volte ao seu branch" in saida and "salvar --da-pasta " in saida, saida + outra)
    conferir("o modo velho que o branch antigo traz também fica de fora: o gancho segue executável no servidor",
             not os.access(caminho(ana, GANCHO), os.X_OK) and GANCHO + ": " + COPIA in saida
             and mesa.no_servidor("ls-tree", "main", GANCHO).startswith("100755"), saida)

    anotacao = os.path.join(ana.gitdir(), "prumo", "no-codigo")
    if os.path.exists(anotacao):
        os.remove(anotacao)
    rc, saida = ana.amb("estado")
    conferir("o estado mostra o que fica de fora sem contar como mudança por salvar, e não grava a anotação",
             rc == 0 and "não foram salvas: 0" in saida and PLANO + ": " + COPIA in saida
             and not os.path.exists(anotacao), saida)

    ana.escrever(PLANO, VELHO + "mais uma linha\n")
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("a cópia antiga editada também fica de fora",
             rc == 0 and ana.head() == head and mesa.topo() == servidor and PLANO + ": " + EDITADA in saida,
             saida + outra)

    ana.escrever("docs/plans/151226-z.md", "z\n")
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("o arquivo que o branch antigo não guarda é salvo como sempre, e o enviar não conta os de fora",
             rc == 0 and do_servidor(mesa, "docs/plans/151226-z.md") == "z"
             and do_servidor(mesa, PLANO) == TEXTO.strip() and "depois do último salvar" not in outra
             and PLANO + ": " + EDITADA in outra, saida + outra)

    rc, saida = ana.amb("salvar", "--apagar", PLANO)
    conferir("o --apagar recusa o que o salvar deixa de fora, com o comando pronto",
             rc == 1 and "salvar --da-pasta " + PLANO in saida and ana.ler(PLANO) is not None, saida)
    servidor = mesa.topo()
    rc, saida = ana.amb("salvar", "--da-pasta", "app.py")
    rc2, _ = ana.amb("salvar", "--da-pasta")
    conferir("o --da-pasta recusa o que não é do ambiente, e sem caminho é uso errado", rc == 1 and rc2 == 2, saida)
    rc, saida = ana.amb("salvar", "--da-pasta", PLANO)
    conferir("o salvar --da-pasta leva o que ficou de fora",
             rc == 0 and salvo(ana, PLANO) == "velho\nmais uma linha" and salvo(ana, OUTRO) == "plano y"
             and mesa.topo() == servidor and OUTRO + ": " + COPIA in saida and PLANO + ":" not in saida, saida)
    rc, saida = ana.amb("salvar", "--da-pasta", "docs/plans")
    conferir("e uma pasta vale por tudo o que há nela", rc == 0 and salvo(ana, OUTRO) == "velho y", saida)


def caso_nomes_demais(tmp):
    mesa = bancada(tmp, "nomes")
    ana = mesa.ana
    nomes = [f"docs/plans/151226-m{i:02d}.md" for i in range(21)]
    for rel in nomes:  # o ambiente salva a versão nova antes de o código ter estes planos
        ana.escrever(rel, "novo\n")
    rc, saida = ana.amb("salvar")
    assert rc == 0 and all(salvo(ana, rel) == "novo" for rel in nomes), saida
    for rel in nomes:  # o código guarda a versão velha, e a pasta fica igual a ele
        ana.escrever(rel, VELHO)
    ana.git("add", "-f", *nomes)
    ana.git("commit", "-qm", "planos velhos no codigo")
    rc, saida = ana.amb("salvar")
    cita_dois = [linha for linha in saida.splitlines() if sum(rel in linha for rel in nomes) > 1]
    conferir("com nomes demais, o comando do --da-pasta sai curto",
             rc == 0 and all(salvo(ana, rel) == "novo" and ana.ler(rel) == VELHO for rel in nomes)
             and "salvar --da-pasta <arquivo ou pasta>" in saida and "  mais 1\n" in saida and not cita_dois, saida)


def caso_mudou_de_nome(tmp):
    mesa = bancada(tmp, "nome-antigo")
    ana = mesa.ana
    novo = "docs/plans/151226-novo-nome.md"
    os.rename(caminho(ana, PLANO), caminho(ana, novo))
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("trocar o nome do que o código guarda: o antigo volta, e a tela dá o --apagar",
             rc == 0 and ana.ler(PLANO) == TEXTO and PLANO + ": igual a " + novo in saida
             and "salvar --apagar " + PLANO in saida and {PLANO, novo} <= set(no_servidor(mesa)), saida + outra)
    ana.amb("salvar", "--apagar", PLANO)  # sem a volta, o caso reprova em vez de parar
    ana.git("checkout", "-q", "antigo")
    voltou = ana.ler(PLANO)
    rc, saida, outra = salvar_e_enviar(ana)
    sem = PLANO not in no_servidor(mesa) and novo in no_servidor(mesa)
    ana.escrever(PLANO, "editado no branch antigo\n")
    rc2, mais, _ = salvar_e_enviar(ana)
    conferir("o plano que mudou de nome não volta com o nome antigo",
             voltou == VELHO and rc == rc2 == 0 and sem and PLANO not in no_servidor(mesa)
             and PLANO not in no_ambiente(ana) and PLANO + ": " + EDITADA in mais, saida + mais)


def caso_receber_no_antigo(tmp):
    mesa = bancada(tmp, "receber")
    ana = mesa.ana
    beto = beto_de(mesa)
    beto.manda(PLANO, "do beto\n")
    ana.git("checkout", "-q", "antigo")
    antes, head = foto(ana), ana.head()
    rc, saida = ana.amb("receber")
    conferir("no branch antigo o receber não muda nada, sai 3 e diz o que fazer",
             rc == 3 and foto(ana) == antes and ana.head() == head and PLANO + ": " + COPIA in saida
             and "volte ao seu branch" in saida and "salvar --da-pasta " in saida, saida)

    ana.git(*TIRAR)
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("tirar a cópia no branch antigo não leva a versão velha",
             rc != 1 and ana.head() == head and do_servidor(mesa, PLANO) == "do beto"
             and do_servidor(mesa, REGRAS) == "regras novas" and PLANO + ": " + COPIA in saida, saida + outra)
    rc, saida = ana.amb("receber")
    conferir("com a versão velha na pasta e o código sem guardá-la, o receber manda apagar e receber",
             rc == 3 and ana.ler(PLANO) == VELHO and "apague da pasta e rode" in saida, saida)
    for rel in SALVOS:
        os.remove(caminho(ana, rel))
    rc, saida = ana.amb("receber")
    conferir("apagado, o receber traz a versão do servidor", rc == 0 and ana.ler(PLANO) == "do beto\n", saida)


def caso_falta_no_antigo(tmp):
    mesa = bancada(tmp, "falta")
    ana = mesa.ana
    head = ana.head()
    ana.git("checkout", "-q", "antigo")
    os.remove(caminho(ana, PLANO))
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("receber")
    conferir("o que falta e o código rastreia não volta nem sai",
             rc == rc2 == 0 and ana.ler(PLANO) is None and ana.head() == head and salvo(ana, PLANO) == TEXTO.strip()
             and PLANO + ": não está na pasta" in saida, saida + outra)


def caso_copia_no_codigo(tmp):
    mesa = bancada(tmp, "ainda", tirar=False)
    ana = mesa.ana
    foram = []
    for n in ("uma", "duas", "três"):
        ana.escrever(PRODUTO, "a mesma linha, " + n + "\n")
        rc, saida = ana.amb("salvar")
        foram.append(rc == 0 and salvo(ana, PRODUTO) == "a mesma linha, " + n)
    conferir("três edições da mesma linha, com a cópia ainda no código, vão as três", all(foram), saida)

    ana.escrever("docs/plans/151226-copia.md", VELHO)
    rc, saida = ana.amb("salvar")
    conferir("o arquivo novo igual a outro do código entra",
             rc == 0 and salvo(ana, "docs/plans/151226-copia.md") == VELHO.strip(), saida)

    def commitar(texto):
        ana.escrever(PLANO, texto)
        ana.git("add", "-f", PLANO)
        ana.git("commit", "-qm", "plano no codigo")

    commitar(TEXTO)
    commitar("o plano, no código\n")
    rc, saida = ana.amb("salvar")
    conferir("o plano commitado no código antes de salvar entra",
             rc == 0 and salvo(ana, PLANO) == "o plano, no código", saida)
    ana.escrever(PLANO, "só no ambiente\n")
    ana.amb("salvar")
    commitar("outra no código\n")
    rc, saida = ana.amb("salvar")
    conferir("com versão no ambiente que o código não tem, o commitado fica de fora, com o motivo",
             rc == 0 and salvo(ana, PLANO) == "só no ambiente" and PLANO + ": " + COPIA in saida, saida)
    rc, saida = ana.amb("salvar", "--da-pasta", PLANO)
    conferir("e o --da-pasta o leva", rc == 0 and salvo(ana, PLANO) == "outra no código", saida)

    rc, saida = rodar([sys.executable, "-c", EM_BLOCOS.format(kit=KIT, salvos=SALVOS)], ana.projeto, ana.env)
    conferir("muitos arquivos vão ao git do código em blocos, com a mesma resposta",
             rc == 0 and saida.split() == ["True", "2", str(len(SALVOS))], saida)


def caso_link(tmp):
    mesa = bancada(tmp, "link", tirar=False)
    ana = mesa.ana
    atalho = "docs/plans/atalho.md"

    def apontar(alvo):
        if os.path.lexists(caminho(ana, atalho)):
            os.remove(caminho(ana, atalho))
        os.symlink(alvo, caminho(ana, atalho))

    apontar(os.path.basename(PLANO))
    ana.amb("salvar")
    ana.git("add", "-f", atalho)
    ana.git("commit", "-qm", "o atalho")
    ana.git("branch", "com-atalho")
    ana.git("rm", "-q", "--cached", atalho)
    ana.git("commit", "-qm", "sem o atalho")
    apontar(os.path.basename(OUTRO))
    ana.amb("salvar")
    head = ana.head()
    os.remove(caminho(ana, atalho))
    ana.git("checkout", "-q", "com-atalho")
    rc, saida = ana.amb("salvar")
    conferir("o link antigo que o branch traz de volta vale pelo texto, e fica de fora",
             rc == 0 and ana.head() == head and atalho + ": " + COPIA in saida, saida)


def caso_grupo_que_entra(tmp):
    so_planos = {"spec": "projeto", "planos": "aparte", "agente": "maquina", "instrucoes": "maquina"}
    spec_tambem = dict(so_planos, spec="aparte")
    for nome, comando in (("pelo atualizar", [sys.executable, "-c", REGRAVAR.format(kit=KIT)]),
                          ("pelo iniciar", [sys.executable, os.path.join(KIT, "ambiente.py"), "iniciar"])):
        mesa = Mesa(tmp, "grupo" + nome[-3:], devs=("ana",), destinos=so_planos)
        ana = mesa.devs[0]
        ana.git("add", "-f", "spec")
        ana.git("commit", "-qm", "a spec no codigo")
        ana.escrever(KITJ, '{"git": {"destinos": %s}}\n' % str(spec_tambem).replace("'", '"'))
        rc, saida = rodar(comando, ana.projeto, ana.env)
        ana.escrever(PRODUTO, "editado depois da escolha\n")
        rc2, outra = ana.amb("salvar")
        conferir("o grupo que passa a ir à parte entra com a cópia ainda no código, " + nome,
                 rc == rc2 == 0 and salvo(ana, PRODUTO) == "editado depois da escolha"
                 and {ESTADO, KITJ} <= set(no_ambiente(ana)) and "Ficou de fora" not in outra, saida + outra)


def juncao_pendente(tmp, nome):
    """A Ana e o Beto mudaram a mesma linha do plano, e o receber dela parou nas marcas."""
    mesa = bancada(tmp, nome)
    ana = mesa.ana
    beto = beto_de(mesa)
    beto.manda(PLANO, "do beto\n")
    ana.escrever(PLANO, "da ana\n")
    ana.amb("salvar")
    rc, saida = ana.amb("receber")
    assert rc == 3 and "<<<<<<<" in ana.ler(PLANO), saida
    return mesa


def caso_juncao_e_codigo(tmp):
    mesa = juncao_pendente(tmp, "resolvida")
    ana = mesa.ana
    ana.escrever(PLANO, VELHO)
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("salvar", "--da-pasta", PLANO)
    conferir("a junção resolvida com um texto que o código já teve pede o --da-pasta",
             rc == 1 and "salvar --da-pasta " + PLANO in saida and rc2 == 0 and "junção terminada" in outra
             and salvo(ana, PLANO) == VELHO.strip(), saida + outra)

    mesa = juncao_pendente(tmp, "dentro")
    ana = mesa.ana
    head, servidor = ana.head(), mesa.topo()
    ana.git("checkout", "-q", "antigo")
    rc, saida = ana.amb("salvar")
    rc2, outra = ana.amb("enviar")
    conferir("a junção pendente não se fecha dentro do branch antigo",
             ana.ler(PLANO) == VELHO and rc == 1 and rc2 == 3 and ana.head() == head and mesa.topo() == servidor
             and "Volte ao seu branch" in saida and "salvar --da-pasta " + PLANO in saida, saida + outra)
    ana.git("checkout", "-q", "main")
    rc, saida = ana.amb("receber", "--desistir")
    rc2, outra = ana.amb("receber")
    conferir("de volta ao branch, desistir e receber refazem a junção, sem perder o plano",
             rc == 0 and rc2 == 3 and "<<<<<<<" in (ana.ler(PLANO) or ""), saida + outra)
    ana.git("checkout", "-q", "antigo")
    rc, saida = ana.amb("salvar", "--da-pasta", PLANO)
    conferir("e o --da-pasta fecha a junção com o que está na pasta",
             rc == 0 and "junção terminada" in saida and salvo(ana, PLANO) == VELHO.strip(), saida)


def commitar(dev, rel, texto=None):
    """Põe no git do código o que está na pasta, ou o texto dado."""
    if texto is not None:
        dev.escrever(rel, texto)
    dev.git("add", "-f", rel)
    dev.git("commit", "-qm", "no codigo")


def caso_anotacao(tmp):
    """A cópia sai do git do código, e o branch antigo a devolve velha: o blob é o anotado, a hora não."""
    for manda in (False, True):
        montar = (lambda t, n: bancada(t, n, tirar=False))
        for mesa, ana, _, como in com_e_sem_gancho(tmp, "anotada-%d" % manda, montar):
            ana.git(*TIRAR)
            ana.git("commit", "-qm", "o ambiente sai do codigo")
            if manda:
                ana.amb("enviar")
            servidor = mesa.topo()
            ana.git("checkout", "-q", "antigo")
            ana.escrever(PLANO, ana.ler(PLANO) + "minha linha\n")
            rc, saida, outra = salvar_e_enviar(ana)
            conferir("a cópia antiga editada depois de a cópia sair do código não entra, %s%s"
                     % (como, ", com um enviar no meio" if manda else ""),
                     rc == 0 and mesa.topo() == servidor and do_servidor(mesa, PLANO) == TEXTO.strip()
                     and PLANO + ": " + EDITADA in saida, saida + outra)


def caso_copia_regravada(tmp):
    """Com a cópia ainda no código: o que o git regrava fica de fora, e o que a pessoa edita entra."""
    mesa = bancada(tmp, "regravada", tirar=False)
    ana = mesa.ana

    def edita(texto):
        ana.escrever(PLANO, texto)
        rc, saida, outra = salvar_e_enviar(ana)
        return rc == 0 and do_servidor(mesa, PLANO) == texto.strip(), saida + outra

    ana.git("checkout", "-q", "-b", "mesma-copia")
    ana.git("checkout", "-q", "main")
    conferir("trocar de branch onde a cópia é a mesma, e editar, entra", *edita("depois da troca\n"))

    commitar(ana, PLANO)  # a cópia passa a ser igual ao salvo, sem comando do ambiente no meio
    ida_ao_antigo(ana)
    conferir("a cópia igual ao salvo, regravada pelo git, e depois editada, entra", *edita("depois de regravar\n"))

    ana.git("reset", "-q", "--hard")
    servidor = mesa.topo()
    ana.escrever(PLANO, ana.ler(PLANO) + "minha linha\n")
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("depois do git reset --hard, a edição em cima da cópia fica de fora",
             rc == 0 and mesa.topo() == servidor and PLANO + ": " + EDITADA in saida, saida + outra)

    mesa = bancada(tmp, "stash", tirar=False)
    ana = mesa.ana
    ana.git("stash", "-q")
    ana.git("stash", "pop", "-q")
    servidor = mesa.topo()
    ana.escrever(PLANO, "depois do stash\n")
    rc, saida, outra = salvar_e_enviar(ana)
    fora = rc == 0 and mesa.topo() == servidor and PLANO + ": " + EDITADA in saida
    rc, mais = ana.amb("salvar", "--da-pasta", PLANO)
    ok, depois = edita("e a seguinte também pede\n")
    conferir("depois do git stash e do pop, com a cópia no código, cada edição pede o --da-pasta",
             fora and rc == 0 and not ok and PLANO + ": " + EDITADA in depois, saida + outra + mais + depois)
    ana.git("rm", "-q", "--cached", PLANO)
    ana.git("commit", "-qm", "o plano sai do codigo")
    ok, fica = edita("sem a cópia, o recusado continua\n")
    rc, mais = ana.amb("salvar", "--da-pasta", PLANO)
    ok2, depois = edita("decidido, entra\n")
    conferir("tirar a cópia do código não solta o que foi recusado; o --da-pasta solta, e dali em diante entra",
             not ok and rc == 0 and ok2, fica + mais + depois)


def caso_hora(tmp):
    mesa = bancada(tmp, "sem-hora", tirar=False)
    ana = mesa.ana
    servidor = mesa.topo()
    ana.escrever(PLANO, "com a hora ilegível\n")
    rc, saida = rodar([sys.executable, "-c", SEM_HORA.format(kit=KIT)], ana.projeto, ana.env)
    conferir("sem a hora lida, a anotação não vale, e a edição fica de fora",
             rc == 0 and salvo(ana, PLANO) == TEXTO.strip() and mesa.topo() == servidor
             and PLANO + ": " + EDITADA in saida, saida)

    repo = os.path.join(mesa.raiz, "horas")
    rodar(["git", "init", "-q", repo], mesa.raiz, ana.env)
    nomes = ["com espaço.md", "pasta/com\n\"quebra\".md", "  mtime: 1:2", "vazio.md"]
    for nome in nomes:
        os.makedirs(os.path.dirname(os.path.join(repo, nome)), exist_ok=True)
        with open(os.path.join(repo, nome), "w", encoding="utf-8") as f:
            f.write("" if nome == "vazio.md" else "x\n")
    try:
        with open(os.path.join(os.fsencode(repo), b"n\xff.md"), "w") as f:
            f.write("x\n")
        nomes.append("n")
    except OSError:  # o disco do macOS não guarda nome que não é UTF-8
        pass
    rodar(["git", "add", "-A"], repo, ana.env)
    rc, saida = rodar([sys.executable, "-c", HORAS.format(kit=KIT)], repo, ana.env)
    cru = subprocess.run(["git", "ls-files", "-z", "--debug"], cwd=repo, env=ana.env, capture_output=True, check=False)
    conferir("a hora de cada arquivo sai do `git ls-files --debug`, com nome de qualquer byte (reprovando, o formato "
             "do git mudou: ver o BLOCO do do_codigo.py)",
             rc == 0 and saida.split()[:2] == [str(len(nomes))] * 2 and saida.split()[2] == str(len(nomes)),
             saida + cru.stdout.decode("utf-8", "replace").replace("\0", "\\0"))


def caso_juncao_editada(tmp):
    """Com a junção por terminar, o marcado que o git trocou pela cópia velha, e que a pessoa editou."""
    for mesa, ana, _, como in com_e_sem_gancho(tmp, "marcado-editado", juncao_pendente):
        head, servidor = ana.head(), mesa.topo()
        ana.git("checkout", "-q", "antigo")
        ana.escrever(PLANO, ana.ler(PLANO) + "minha linha\n")
        rc, saida = ana.amb("salvar")
        rc2, outra = ana.amb("enviar")
        rc3, apagou = ana.amb("salvar", "--apagar", PLANO)
        conferir("a cópia antiga editada não termina a junção, nem sai pelo --apagar, " + como,
                 rc == 1 and rc2 == 3 and rc3 == 1 and ana.head() == head and mesa.topo() == servidor
                 and ana.ler(PLANO) == VELHO + "minha linha\n" and "salvar --da-pasta " + PLANO in saida
                 and "Volte ao seu branch" in apagou, saida + outra + apagou)


def juncao_com_copia(tmp, nome, antes_de_juntar=None):
    """A junção com a cópia ainda no git do código, parada no receber, ou no enviar."""
    mesa = bancada(tmp, nome, tirar=False)
    ana = mesa.ana
    beto = beto_de(mesa)
    beto.manda(PLANO, "do beto\n")
    ana.escrever(PLANO, "da ana\n")
    ana.amb("salvar")
    if antes_de_juntar:
        antes_de_juntar(ana)
    rc, saida = ana.amb("enviar" if antes_de_juntar else "receber")
    assert rc == 3 and "<<<<<<<" in ana.ler(PLANO), saida
    return mesa


def caso_juncao_com_copia(tmp):
    for nome, antes, como in (("receber", None, "parada no receber"),
                              ("enviar", lambda ana: commitar(ana, PLANO), "parada no enviar")):
        mesa = juncao_com_copia(tmp, "copia-" + nome, antes)
        ana = mesa.ana
        ana.escrever(PLANO, "as duas\n")
        rc, saida, outra = salvar_e_enviar(ana)
        conferir("com a cópia ainda no código, resolver as marcas no branch termina a junção, " + como,
                 rc == 0 and "junção terminada" in saida and do_servidor(mesa, PLANO) == "as duas", saida + outra)

    mesa = juncao_com_copia(tmp, "copia-reset")
    ana = mesa.ana
    head, servidor = ana.head(), mesa.topo()
    ana.git("reset", "-q", "--hard")
    ana.escrever(PLANO, ana.ler(PLANO) + "minha linha\n")
    rc, saida = ana.amb("salvar")
    conferir("o git reset --hard com a junção por terminar não deixa a cópia editada fechá-la",
             rc == 1 and ana.head() == head and mesa.topo() == servidor and "salvar --da-pasta " + PLANO in saida,
             saida)


def caso_nunca_teve(tmp):
    """Um arquivo que só o branch antigo guarda, e que a pessoa recria: apagar e receber não traria nada."""
    mesa = bancada(tmp, "nunca-teve")
    ana = mesa.ana
    so_do_codigo, texto = "docs/plans/010101-so-do-codigo.md", "um plano que o ambiente nunca teve\n"
    ana.git("checkout", "-q", "antigo")
    commitar(ana, so_do_codigo, texto)
    for onde in ("antigo", "main"):
        ana.git("checkout", "-q", onde)
        ana.escrever(so_do_codigo, texto)
        rc, saida, outra = salvar_e_enviar(ana)
        dele = saida.split(so_do_codigo + ": " + COPIA)[-1].split("salvar --da-pasta")[0]
        conferir("do que o ambiente não tem, a tela diz isso e oferece só o --da-pasta, no branch " + onde,
                 rc == 0 and so_do_codigo not in no_servidor(mesa) and so_do_codigo + ": " + COPIA in saida
                 and "O ambiente não tem estes arquivos" in dele and "apague da pasta" not in dele
                 and "salvar --da-pasta " in saida and so_do_codigo in saida.split("salvar --da-pasta")[-1],
                 saida + outra)


def atributos(ana):
    commitar(ana, ".gitattributes", "* text=auto\n")


def caso_fim_de_linha(tmp):
    """O ambiente guarda os bytes da pasta; o git do código, o fim de linha convertido."""
    for nome, preparar, como in (("autocrlf", lambda ana: ana.git("config", "core.autocrlf", "true"),
                                  "com core.autocrlf=true"), ("atributos", atributos, "com * text=auto")):
        mesa = bancada(tmp, "crlf-" + nome, tirar=False)
        ana = mesa.ana
        preparar(ana)

        def foi(texto):
            rc, saida, outra = salvar_e_enviar(ana)
            tamanho = mesa.no_servidor("cat-file", "-s", "main:" + PLANO).strip()
            return rc == 0 and tamanho == str(len(texto.encode("utf-8"))) and "Ficou de fora" not in saida, saida + outra

        ana.escrever(PLANO, "um\r\n")
        ana.amb("salvar")
        commitar(ana, PLANO)  # o salvo passa à história do código, já convertido
        commitar(ana, PLANO, "dois dois\r\n")
        conferir("fim de linha do Windows, editar, commitar no código e salvar entra, " + como, *foi("dois dois\r\n"))
        ana.escrever(PLANO, "três três três\r\n")
        conferir("fim de linha do Windows, editar com a cópia igual ao salvo entra, " + como,
                 *foi("três três três\r\n"))
        commitar(ana, PLANO)
        os.chmod(caminho(ana, PLANO), 0o755)
        ok, saida = foi("três três três\r\n")
        conferir("fim de linha do Windows, só o modo mudado entra, " + como,
                 ok and mesa.no_servidor("ls-tree", "main", PLANO).startswith("100755"), saida)
        rc, saida = ana.amb("estado")
        conferir("o que é igual ao salvo não aparece como mudança, " + como,
                 rc == 0 and "não foram salvas: 0" in saida and "Ficou de fora" not in saida, saida)


def worktree(mesa, nome):
    """Uma worktree do projeto da Ana, noutra pasta, com um branch dela."""
    outra = os.path.join(mesa.raiz, nome)
    mesa.ana.git("worktree", "add", "-q", outra, "-b", nome)
    return outra


def copia_do_projeto(mesa):
    """Uma cópia do projeto da Ana feita com cp -R: o mesmo .git/config, e o ambiente segue sendo o dela."""
    copia = os.path.join(mesa.raiz, "copia")
    shutil.copytree(mesa.ana.projeto, copia, symlinks=True)
    return copia


def amb_em(dev, pasta, *args):
    """O ambiente.py do kit rodado na pasta dada, com o ambiente da pessoa."""
    return rodar([sys.executable, os.path.join(KIT, "ambiente.py"), *args], pasta, dev.env)


def escrever_em(pasta, rel, texto):
    arquivo = os.path.join(pasta, rel)
    os.makedirs(os.path.dirname(arquivo), exist_ok=True)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(texto)


def arvore(pasta):
    """Os bytes de todos os arquivos da pasta, por caminho: o que uma recusa não pode mudar."""
    saida = {}
    for raiz, _, arquivos in os.walk(pasta):
        for nome in arquivos:
            arquivo = os.path.join(raiz, nome)
            with open(arquivo, "rb") as f:
                saida[os.path.relpath(arquivo, pasta)] = f.read()
    return saida


def foto_inteira(dev, mesa, *pastas):
    """O que uma recusa não pode mudar: o git-dir do ambiente, as pastas dadas, o servidor e a ligação do projeto."""
    return {"gitdir": arvore(dev.gitdir()), "pastas": [arvore(p) for p in pastas], "servidor": mesa.topo(),
            "ligacao": dev.git("config", "--local", "prumo.ambiente")}


def recusou(saida, dev):
    """A recusa diz a pasta do ambiente, e como se faz uma segunda cópia."""
    return os.path.realpath(dev.projeto) in saida and "git clone" in saida and P.AMBIENTE + " clonar" in saida


def caso_worktree_salvar(tmp):
    mesa = bancada(tmp, "worktree-salvar")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    ana.escrever(PRODUTO, "editado na pasta da ana\n")
    antes = foto_inteira(ana, mesa, ana.projeto, outra)
    rc, saida = amb_em(ana, outra, "salvar")
    conferir("na worktree o salvar recusa e nada muda",
             rc == 1 and recusou(saida, ana) and foto_inteira(ana, mesa, ana.projeto, outra) == antes, saida)


def caso_worktree_os_outros(tmp):
    mesa = bancada(tmp, "worktree-outros")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    ana.escrever(PRODUTO, "editado para o da pasta\n")
    for args in (("salvar", "--apagar", OUTRO), ("salvar", "--da-pasta", PRODUTO), ("receber",), ("enviar",),
                 ("iniciar",), ("remoto", OUTRO_SERVIDOR)):
        antes = foto_inteira(ana, mesa, ana.projeto, outra)
        rc, saida = amb_em(ana, outra, *args)
        conferir("na worktree, " + " ".join(args) + " recusa e nada muda",
                 rc == 1 and recusou(saida, ana) and foto_inteira(ana, mesa, ana.projeto, outra) == antes, saida)


def caso_worktree_desistir(tmp):
    mesa = juncao_pendente(tmp, "worktree-desistir")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    antes = foto_inteira(ana, mesa, ana.projeto, outra)
    rc, saida = amb_em(ana, outra, "receber", "--desistir")
    conferir("na worktree, receber --desistir recusa, e a junção segue como estava",
             rc == 1 and recusou(saida, ana) and foto_inteira(ana, mesa, ana.projeto, outra) == antes
             and "<<<<<<<" in (ana.ler(PLANO) or ""), saida)


def caso_copia_recusa(tmp):
    mesa = bancada(tmp, "copia-recusa")
    ana = mesa.ana
    gitdir = ana.gitdir()
    copia = copia_do_projeto(mesa)
    ana.escrever(PRODUTO, "editado na pasta original\n")
    for args in (("salvar",), ("receber",), ("enviar",), ("remoto", OUTRO_SERVIDOR)):
        antes = foto_inteira(ana, mesa, ana.projeto, copia)
        rc, saida = amb_em(ana, copia, *args)
        conferir("na cópia com cp -R, " + args[0] + " recusa e nada muda",
                 rc == 1 and recusou(saida, ana) and foto_inteira(ana, mesa, ana.projeto, copia) == antes, saida)
    rc, saida = amb_em(ana, copia, "iniciar")
    ligacao_copia = rodar(["git", "config", "--local", "prumo.ambiente"], copia, ana.env)[1].strip()
    rc2, outra = ana.amb("salvar")
    conferir("o iniciar da cópia sai 0 e cria o ambiente dela; a pasta original segue ligada e salvando",
             rc == 0 and ligacao_copia != gitdir and ana.gitdir() == gitdir and rc2 == 0
             and "commit feito" in outra and salvo(ana, PRODUTO) == "editado na pasta original", saida + outra)


def caso_worktree_juncao_parada(tmp):
    mesa = bancada(tmp, "worktree-parada")
    ana = mesa.ana
    beto_de(mesa).manda(PLANO, "do beto\n")
    rc, saida = morrer(ana, 1, "receber")  # morre antes do primeiro arquivo: a junção fica por aplicar
    assert rc == 9 and os.path.isfile(os.path.join(ana.gitdir(), "prumo", "juncao")), saida
    outra = worktree(mesa, "outra")
    de = os.path.join(mesa.raiz, "de")
    escrever_em(de, OUTRO, "plano y novo\n")
    escrever_em(mesa.raiz, "msg", "recado\n")

    def intacto():
        return (arvore(ana.projeto), arvore(outra), mesa.topo(), ana.head(),
                ana.ler(os.path.join(ana.gitdir(), "prumo", "juncao")))

    antes = intacto()
    rc, saida = rodar([sys.executable, os.path.join(KIT, "ambiente.py"), "enviar", "--so", OUTRO, "--de", de,
                       "--base", mesa.topo(), "--mensagem", os.path.join(mesa.raiz, "msg")], outra, ana.env)
    conferir("com a junção parada no meio, o enviar --so de outra pasta não a retoma: recusa e diz a pasta",
             rc == 1 and recusou(saida, ana) and intacto() == antes, saida)
    rc, saida = ana.amb("receber")
    conferir("e o receber da pasta dona termina o que parou", rc == 0 and ana.ler(PLANO) == "do beto\n", saida)


def caso_worktree_sem_repositorio(tmp):
    mesa = bancada(tmp, "worktree-sem-repo")
    ana = mesa.ana
    gitdir = ana.gitdir()
    outra = os.path.join(mesa.raiz, "outra")
    ana.git("worktree", "add", "-q", outra, "antigo")  # o branch que ainda tem o kit.json no código
    os.rename(gitdir, gitdir + ".fora")
    repositorios = sorted(os.listdir(os.path.dirname(gitdir)))
    antes = (arvore(ana.projeto), arvore(outra), ana.git("config", "--local", "prumo.ambiente"))
    rc, saida = amb_em(ana, outra, "iniciar")
    conferir("com o repositório do ambiente sumido, o iniciar da worktree não cria outro: recusa e diz a pasta",
             rc == 1 and recusou(saida, ana) and sorted(os.listdir(os.path.dirname(gitdir))) == repositorios
             and (arvore(ana.projeto), arvore(outra), ana.git("config", "--local", "prumo.ambiente")) == antes, saida)
    rc, saida = ana.amb("iniciar")
    conferir("e o da pasta dona cria de novo, no mesmo lugar", rc == 0 and ana.gitdir() == gitdir
             and os.path.isfile(os.path.join(gitdir, "HEAD")), saida)


def caso_nome_com_escape(tmp):
    """O nome com sequência de escape do terminal chega à tela escrito, e nunca cru."""
    mesa = bancada(tmp, "escape")
    ana = mesa.ana
    beto = beto_de(mesa)
    nome, limpo = "docs/plans/a\x1b[31m.md", "docs/plans/a\\x1b[31m.md"

    def limpa(o_que, args, rc_esperado, *trechos):
        rc, saida = ana.amb(*args)
        conferir(o_que, rc == rc_esperado and "\x1b" not in saida and all(t in saida for t in trechos), repr(saida))

    ana.escrever(nome, "um\n")
    limpa("o estado escreve o nome por salvar", ("estado",), 0, limpo)
    ana.escrever("docs/plans/d\x1b/x.md", "x\n")
    ana.git("init", "-q", caminho(ana, "docs/plans/d\x1b"))
    limpa("o salvar escreve o nome da pasta com git próprio", ("salvar",), 0, "docs/plans/d\\x1b")
    limpa("o enviar escreve o nome do que vai", ("enviar",), 0, limpo)
    limpa("o --apagar escreve o pedido que recusa", ("salvar", "--apagar", "x\x1b"), 1, "x\\x1b: não está no ambiente")

    rc, saida = beto.amb("receber")
    assert rc == 0, saida
    beto.manda(nome, "do beto\n")
    ana.escrever(nome, "da ana\n")
    limpa("o receber escreve o nome que você mudou e não salvou", ("receber",), 3, "ainda não salvou", limpo)

    os.symlink("/fora\x1b", caminho(ana, "docs/plans/l\x1b.md"))
    limpa("a recusa de link escreve o nome", ("salvar",), 1, "docs/plans/l\\x1b.md é um link")
    os.remove(caminho(ana, "docs/plans/l\x1b.md"))
    ana.escrever("docs/plans/alvo\x1b.md", "alvo\n")
    os.symlink("alvo\x1b.md", caminho(ana, "docs/plans/l\x1b.md"))
    rc, saida = ana.amb("salvar")
    assert rc == 0, saida
    rc, saida = ana.amb("salvar", "--apagar", "docs/plans/alvo\x1b.md")  # o remove só o traria de volta
    assert rc == 0, saida
    limpa("o aviso de link quebrado escreve o link, o alvo e o comando de apagar", ("salvar",), 0,
          "docs/plans/l\\x1b.md é um link para docs/plans/alvo\\x1b.md", "salvar --apagar <arquivo ou pasta>")

    escrever_em(ana.gitdir(), "prumo/aceitos", "0" * 40 + "\t" + nome + "\t1\ttermo\n")
    limpa("o estado escreve o nome dos envios aceitos", ("estado",), 0, "\t" + limpo + "\t1\ttermo")


def caso_estado_fora_da_pasta(tmp):
    mesa = bancada(tmp, "estado-pasta")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    copia = copia_do_projeto(mesa)
    for nome, pasta in (("na worktree", outra), ("na cópia", copia)):
        rc, saida = amb_em(ana, pasta, "estado")
        linhas = saida.splitlines()
        alerta = next((l for l in linhas if l.startswith("ALERTA: o ambiente deste projeto")), "")
        proximo = next((l for l in linhas if l.startswith("Próximo passo:")), "")
        conferir("o estado " + nome + " sai 0, com o alerta da pasta certa, e não manda receber nem iniciar",
                 rc == 0 and os.path.realpath(ana.projeto) in alerta and "git clone" in alerta
                 and P.AMBIENTE + " clonar" in alerta and "mudou de pasta" not in saida
                 and "receber" not in proximo and "iniciar" not in proximo
                 and "O receber os traz de volta" not in saida, saida)


def caso_so_na_pasta(tmp):
    mesa = bancada(tmp, "so-na-pasta")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    copia = copia_do_projeto(mesa)
    de = os.path.join(mesa.raiz, "de")
    escrever_em(de, PLANO, TEXTO + "recado novo\n")
    escrever_em(de, OUTRO, "plano y novo\n")
    msg = os.path.join(mesa.raiz, "msg")
    escrever_em(mesa.raiz, "msg", "recado\n")
    rc_b, saida_b = amb_em(ana, outra, "receber", "--so-busca")
    rc_c, saida_c = amb_em(ana, copia, "receber", "--so-busca")
    conferir("receber --so-busca sai 0 na worktree e na cópia", rc_b == rc_c == 0, saida_b + saida_c)
    rc_e, saida_e = rodar([sys.executable, os.path.join(KIT, "ambiente.py"), "enviar", "--so", OUTRO, "--de", de,
                           "--base", mesa.topo(), "--mensagem", msg], outra, ana.env)
    conferir("enviar --so sai 0 na worktree", rc_e == 0, saida_e)
    rc_s, saida_s = rodar([sys.executable, os.path.join(KIT, "ambiente.py"), "enviar", "--so", PLANO, "--de", de,
                           "--base", mesa.topo(), "--mensagem", msg], copia, ana.env)
    conferir("enviar --so sai 0 na cópia", rc_s == 0, saida_s)
    rc_salvar, saida_salvar = ana.amb("salvar")
    rc_receber, saida_receber = ana.amb("receber")
    conferir("o recado da cópia chega à pasta da Ana e ao servidor pelo salvar e o receber dela",
             rc_salvar == rc_receber == 0 and "recado novo" in (ana.ler(PLANO) or "")
             and "recado novo" in do_servidor(mesa, PLANO), saida_salvar + saida_receber)


def caso_mudou_de_lugar(tmp):
    mesa = bancada(tmp, "mudou-de-lugar")
    ana = mesa.ana
    outra = worktree(mesa, "outra")
    nova = os.path.join(mesa.raiz, "nova")
    os.rename(ana.projeto, nova)
    ana.projeto = nova
    ana.git("worktree", "repair")
    ana.escrever(PRODUTO, "editado depois de mudar de lugar\n")
    commits = n_commits(ana)
    rc, saida = ana.amb("salvar")
    conferir("a pasta que mudou de lugar continua salvando",
             rc == 0 and n_commits(ana) == commits + 1 and salvo(ana, PRODUTO) == "editado depois de mudar de lugar",
             saida)
    antes = foto_inteira(ana, mesa, ana.projeto, outra)
    rc, saida = amb_em(ana, outra, "salvar")
    conferir("a worktree do projeto que mudou de lugar recusa e aponta para a pasta nova, sem mudar nada",
             rc == 1 and recusou(saida, ana) and foto_inteira(ana, mesa, ana.projeto, outra) == antes, saida)


ARQS = ["docs/plans/arq%02d.md" % i for i in range(25)]


def caso_sai_primeiro(tmp):
    mesa = bancada(tmp, "sai-primeiro")
    ana = mesa.ana
    for rel in ARQS + ["docs/plans/extra/a.md", "docs/plans/extra/b.md", "docs/plans/mix/c.md", "docs/plans/mix/d.md"]:
        ana.escrever(rel, "x\n")
    rc, saida, outra = salvar_e_enviar(ana)
    conferir("sem apagado, o enviar não abre com lista do servidor", rc == 0 and "Sai do servidor" not in outra, outra)
    rc, saida = ana.amb("salvar", "--apagar", *ARQS, "docs/plans/extra/a.md", "docs/plans/extra/b.md")
    rc2, saida2 = ana.amb("enviar")
    linhas = saida2.splitlines()
    conferir("o enviar abre com o que sai do servidor",
             rc == 0 and rc2 == 0 and linhas[:1] == ["Sai do servidor: 27 arquivos"] and "  docs/plans/extra/" in linhas
             and all("  " + rel in linhas for rel in ARQS), saida2)
    rc, saida = ana.amb("salvar", "--apagar", "docs/plans/mix/c.md")
    rc2, saida2 = ana.amb("enviar")
    conferir("uma pasta com arquivo que fica não vira pasta/",
             rc == 0 and rc2 == 0
             and saida2.splitlines()[:2] == ["Sai do servidor: 1 arquivo", "  docs/plans/mix/c.md"]
             and "  docs/plans/mix/" not in saida2.splitlines(), saida2)
    try:
        pasta.apagados(ana.gitdir(), ana.projeto, "0" * 40, "HEAD", "Sai do servidor")
        disse = "calou"
    except sobreposto.ErroSobreposto as erro:
        disse = str(erro)
    conferir("o git que erra na conta do apagado é dito, e não vira silêncio",
             "não deu para ler o que foi apagado" in disse, disse)


def caso_receber_diz_apagado(tmp):
    mesa = bancada(tmp, "receber-apagado")
    ana = mesa.ana
    beto = beto_de(mesa)
    rc, saida = ana.amb("salvar", "--apagar", PRODUTO)
    rc2, saida2 = ana.amb("enviar")
    rc3, saida3 = beto.amb("receber")
    conferir("o receber diz o que o outro apagou",
             rc == 0 and rc2 == 0 and rc3 == 0 and "Quem enviou apagou: 1 arquivo" in saida3.splitlines()
             and "  " + PRODUTO in saida3.splitlines(), saida3)
    beto.escrever("docs/plans/151226-beto.md", "beto\n")
    rc, saida = beto.amb("salvar")
    rc2, saida2 = ana.amb("salvar", "--apagar", OUTRO)
    rc3, saida3 = ana.amb("enviar")
    rc4, saida4 = beto.amb("receber")
    conferir("o receber diz o que o outro apagou, também na junção",
             rc == 0 and rc4 in (0, 3) and "Quem enviou apagou: 1 arquivo" in saida4.splitlines()
             and "  " + OUTRO in saida4.splitlines(), saida4)


def seguir_receita(ana, qual, marca):
    """Roda, na ordem, os comandos lidos do problemas.py. Há um log para cada dano: `qual` diz o deste, e `marca` é a
    linha que mostra, na saída dele, o commit que estragou. Devolve (todos saíram 0, as saídas)."""
    comandos = [P.comando(c) for c in P.por_id("sumiu")["comandos"]]
    logs = [c for c in comandos if " log " in c]
    dono, codigos, saidas = "", [], []
    for cmd in comandos:
        if cmd in logs and cmd != logs[qual]:
            continue
        cmd = cmd.replace("<pasta>", "docs/plans").replace("<arquivo>", PLANO)
        if dono:
            cmd = cmd.replace("<commit>", dono)
        if "ambiente.py" in cmd:
            rc, saida = ana.amb(*cmd.split(" ", 2)[2].split())
        else:
            rc, saida = rodar(["sh", "-c", cmd], ana.projeto, ana.env)
        if " log " in cmd:
            blocos = re.split(r"(?m)^commit ", saida)[1:]
            dono = next((b[:40] for b in blocos if marca in b.splitlines()), "")
            conferir("o log da receita acha o commit que estragou o plano", bool(dono), saida)
        codigos.append(rc)
        saidas.append(saida)
    return all(rc == 0 for rc in codigos), "\n".join(saidas)


def caso_receita(tmp):
    """A receita do problemas.py, como está escrita, traz o plano de volta, nos dois danos da 1.9.0: o plano apagado e o
    texto velho por cima do novo. Nos dois, o Beto commita e envia o dano com git cru, e a Ana recebe."""
    mesa = bancada(tmp, "receita")
    ana = mesa.ana
    beto = beto_de(mesa)

    def estragar(*caminhos):
        beto.sob("-c", "core.hooksPath=/dev/null", "commit", "-qm", "o dano", *caminhos)
        beto.sob("-c", "core.hooksPath=/dev/null", "push", "-q", "ambiente", "HEAD:main")
        return ana.amb("receber")

    beto.sob("rm", "-q", PLANO)
    rc, saida = estragar()
    conferir("o receber da Ana sai 0 e tira da pasta o plano que o Beto apagou",
             rc == 0 and ana.ler(PLANO) is None, saida)
    conferir("antes da receita, o plano saiu também do servidor", PLANO not in no_servidor(mesa))
    rc, saida = ana.amb("receber")
    conferir("o receber sozinho não o traz", rc == 0 and ana.ler(PLANO) is None, saida)
    conferir("o texto do caso diz salvar antes de trocar de branch", any(
        "ambiente salvar" in linha and "antes de trocar de branch" in linha for linha in P.por_id("sumiu")["resolver"]))

    ok, saidas = seguir_receita(ana, 0, PLANO)
    conferir("cada passo da receita sai 0", ok, saidas)
    conferir("a receita do problemas.py, como está escrita, traz o plano de volta",
             ana.ler(PLANO) == TEXTO and do_servidor(mesa, PLANO) == TEXTO.strip(), saidas)

    beto.amb("receber")
    beto.escrever(PLANO, VELHO)
    rc, saida = estragar("--", PLANO)
    conferir("antes da receita, o texto velho está na pasta e no servidor",
             rc == 0 and ana.ler(PLANO) == VELHO and do_servidor(mesa, PLANO) == VELHO.strip(), saida)
    ok, saidas = seguir_receita(ana, 1, "+" + VELHO.strip())
    conferir("com o texto velho por cima, a receita sai 0 e o texto novo volta à pasta e ao servidor",
             ok and ana.ler(PLANO) == TEXTO and do_servidor(mesa, PLANO) == TEXTO.strip(), saidas)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-some-da-pasta", (
        caso_volta, caso_outras_limpezas, caso_edicao, caso_bloqueado, caso_apagar, caso_renomeado, caso_modelo,
        caso_juncao,
        caso_juncao_some, caso_juncao_falta, caso_apagar_marcado, caso_enviar_esvaziado, caso_branch_antigo, caso_mudou_de_nome, caso_receber_no_antigo, caso_falta_no_antigo,
        caso_copia_no_codigo, caso_link, caso_grupo_que_entra, caso_juncao_e_codigo, caso_nomes_demais,
        caso_worktree_salvar, caso_worktree_os_outros, caso_worktree_desistir, caso_copia_recusa,
        caso_worktree_juncao_parada, caso_worktree_sem_repositorio, caso_nome_com_escape,
        caso_estado_fora_da_pasta, caso_so_na_pasta, caso_mudou_de_lugar, caso_sai_primeiro,
        caso_receber_diz_apagado, caso_receita, caso_anotacao, caso_copia_regravada, caso_hora, caso_juncao_editada,
        caso_juncao_com_copia, caso_nunca_teve, caso_fim_de_linha)))
