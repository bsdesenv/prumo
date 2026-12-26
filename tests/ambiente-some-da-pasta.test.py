#!/usr/bin/env python3
"""O arquivo do ambiente que some da pasta volta, e apagar é um pedido (`salvar --apagar`).

A bancada é a do ambiente-dois-devs: servidores bare locais, HOME e GIT_CONFIG_GLOBAL próprios, num tempdir.
"""
import importlib.util
import os
import shutil
import sys


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, os.path.join(os.path.dirname(os.path.realpath(__file__)), arquivo))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


D = _carregar("bancada", "ambiente-dois-devs.test.py")
Dev, Mesa, conferir, rodar, KIT = D.Dev, D.Mesa, D.conferir, D.rodar, D.KIT
sys.path.insert(0, KIT)
from instalador import destinos  # noqa: E402

PLANO, PRODUTO, TEXTO = D.PLANO, D.PRODUTO, D.TEXTO
OUTRO = "docs/plans/151226-y.md"
REGRAS = "CLAUDE.md"
KITJ = "spec/_fontes/kit.json"
GANCHO = "spec/_fontes/hooks/pre-push"
AJUSTES = ".claude/settings.json"
TUDO = {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}
SALVOS = (AJUSTES, REGRAS, PLANO, OUTRO, PRODUTO, GANCHO, KITJ)


def caminho(dev, rel):
    return os.path.join(dev.projeto, rel)


def bancada(tmp, nome):
    """A Ana tinha o ambiente no código. O branch antigo ainda o guarda, com a versão velha; o main já não."""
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
                       (REGRAS, "regras velhas\n"), (KITJ, kit), (GANCHO, "#!/bin/sh\n"), (AJUSTES, "{}\n")):
        ana.escrever(rel, texto)
    ana.git("add", "-A")
    ana.git("commit", "-qm", "tudo junto")
    ana.git("branch", "antigo")
    with open(caminho(ana, ".git/info/exclude"), "a", encoding="utf-8") as f:
        f.write("\n".join(destinos.linhas_exclude(TUDO, destinos.GRUPOS_PADRAO)) + "\n")
    rc, saida = ana.amb("iniciar")
    assert rc == 0, saida
    ana.sob("remote", "add", "ambiente", mesa.srv)
    with open(os.path.join(ana.gitdir(), "prumo", "remoto-confirmado"), "w", encoding="utf-8") as f:
        f.write("local\n")
    ana.git("rm", "-rq", "--cached", "docs/plans", "spec", ".claude", REGRAS)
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
    novo, movido = "docs/plans/151226-renomeado.md", "spec/antes-era-plano.md"
    os.rename(caminho(ana, PLANO), caminho(ana, novo))
    os.rename(caminho(ana, OUTRO), caminho(ana, movido))
    rc, saida = ana.amb("receber")
    conferir("o que mudou de nome ou de pasta não volta no receber",
             rc == 0 and ana.ler(PLANO) is None and ana.ler(OUTRO) is None, saida)
    rc, saida = ana.amb("salvar")
    conferir("trocar o nome continua sendo um salvar",
             rc == 0 and {novo, movido} <= set(no_ambiente(ana)) and not {PLANO, OUTRO} & set(no_ambiente(ana))
             and ana.ler(PLANO) is None and "voltou" not in saida, saida)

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
    conferir("com a junção por terminar, o marcado apagado não volta, e o resto volta",
             rc == 3 and ana.ler(PRODUTO) is None and ana.ler(PLANO) == TEXTO, saida)
    head = ana.head()
    rc, saida = ana.amb("salvar", "--apagar", PLANO)
    conferir("o --apagar recusa com uma junção por terminar",
             rc == 1 and "junção" in saida and ana.head() == head and ana.ler(PLANO) == TEXTO, saida)
    rc, saida = ana.amb("salvar")
    conferir("apagar o marcado e salvar fecha a junção sem ele",
             rc == 0 and "junção terminada" in saida and PRODUTO not in no_ambiente(ana) and ana.ler(PRODUTO) is None,
             saida)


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

if __name__ == "__main__":
    sys.exit(D.provar("ambiente-some-da-pasta", (
        caso_volta, caso_outras_limpezas, caso_edicao, caso_bloqueado, caso_apagar, caso_renomeado, caso_juncao,
        caso_enviar_esvaziado)))
