#!/usr/bin/env python3
"""A junção dos dois devs no que não pode dar errado: o que um programa lê, a parada no meio, o que o servidor
não pode trazer, o segredo na resolução e a config hostil do git.

A mesa (o servidor e os devs) é a de ambiente-dois-devs.test.py.
"""
import importlib.util
import json
import os
import sys
import tempfile

_spec = importlib.util.spec_from_file_location(
    "dois_devs", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
KIT, PRODUTO, ESTADO, PLANO, TEXTO, AWS = D.KIT, D.PRODUTO, D.ESTADO, D.PLANO, D.TEXTO, D.AWS
Mesa, conferir, conflito, rodar = D.Mesa, D.conferir, D.conflito, D.rodar


def caso_o_que_um_programa_le(tmp):
    """Sem marca: fica a versão daqui, inteira, a do servidor é guardada, e a junção espera o salvar."""
    mesa = Mesa(tmp, "programa")
    ana, beto = mesa.devs
    ajustes, kit, figura = ".claude/settings.json", "spec/_fontes/kit.json", "docs/plans/figura.bin"
    agente, lista = "spec/agents/revisor.md", "docs/plans/hooks/lista.txt"
    arquivos = (ajustes, kit, figura, agente, lista)
    base = json.loads(ana.ler(kit))

    def versao(quem):
        return {ajustes: '{"permissions": {"allow": ["Read", "%s"]}}\n' % quem,
                kit: json.dumps(dict(base, dono=quem), indent=1) + "\n", figura: "\x00\x01" + quem,
                agente: "---\nname: " + quem + "\n---\n", lista: quem + "\n"}

    # o settings.json é do grupo do agente, que aqui fica na máquina: entra na lista do ambiente dos dois
    for d in mesa.devs:
        with open(os.path.join(d.gitdir(), "prumo", "caminhos"), "a") as f:
            f.write(ajustes + "\n" + "spec/agents/\n")
    for quem, d in (("base", ana), ("beto", beto), ("ana", ana)):
        if quem == "beto":
            beto.amb("receber")
        for rel, texto in versao(quem).items():
            d.escrever(rel, texto)
        d.sob("add", "-f", *arquivos)
        d.sob("commit", "-qm", quem)
        if quem != "ana":
            d.sob("-c", "core.hooksPath=" + os.devnull, "push", "-q", "ambiente", "main")
    meu, dele, meus = ana.head(), beto.head(), versao("ana")
    rc, saida = ana.amb("receber")
    copias = {l.split(":")[0]: l.split("a do servidor está em ")[1]
              for l in saida.splitlines() if "a do servidor está em " in l}
    conferir("o que um programa lê não leva marca: fica a sua versão inteira",
             rc == 3 and all(ana.ler(r) == meus[r] for r in arquivos), saida + str(ana.ler(ajustes)))
    conferir("o settings.json e o kit.json continuam JSON válido",
             all(isinstance(json.loads(ana.ler(r)), dict) for r in (ajustes, kit)))
    conferir("a mensagem diz, por arquivo, onde está a do servidor, e o que fazer",
             sorted(copias) == sorted(arquivos) and "Se quiser algo de lá, traga para o arquivo." in saida
             and "marcadas" not in saida and " salvar" in saida and " enviar" in saida, saida)
    conferir("a cópia é a do servidor",
             all(open(copias.get(r, os.devnull), "rb").read() == versao("beto")[r].encode() for r in arquivos))
    conferir("a junção espera o salvar, sem andar o ramo", ana.head() == meu)
    rc, saida = ana.amb("estado")
    conferir("o estado lista esses arquivos", all(r + ": mudou nos dois lados" in saida for r in arquivos), saida)
    rc, saida = ana.amb("enviar")
    conferir("o enviar espera", rc == 3 and "falta terminar" in saida and mesa.topo() == dele, saida)
    rc, saida = ana.amb("receber", "--desistir")
    conferir("desistir vale igual", rc == 0 and ana.head() == meu and all(ana.ler(r) == meus[r] for r in arquivos), saida)
    ana.amb("receber")
    rc, saida = ana.amb("salvar")
    conferir("o salvar conclui, sem marca para apagar",
             rc == 0 and ana.sob("log", "-1", "--format=%P").split() == [meu, dele], saida)
    rc, saida = ana.amb("enviar")
    # o binário é da própria Ana: a varredura o cita no commit dela, e não de novo no de junção
    conferir("a varredura só cita o binário no commit de quem o escreveu",
             rc == 1 and meu[:12] + " " + figura in saida and ana.head()[:12] not in saida, saida)


def morrer(dev, escrita, *args):
    """Roda o ambiente.py matando o processo na escrita de número `escrita` de um arquivo do projeto."""
    codigo = ("import os, sys; sys.path.insert(0, %r); import ambiente\n"
              "from instalador.ambiente import junta as J\n"
              "gravar, n = J._gravar, [0]\n"
              "def morre(destino, *a):\n"
              "    if '/prumo/' not in destino:\n"
              "        n[0] += 1\n"
              "        if n[0] == %d: os._exit(9)\n"
              "    gravar(destino, *a)\n"
              "J._gravar = morre; ambiente.main(%r)\n") % (KIT, escrita, list(args))
    return rodar([sys.executable, "-c", codigo], dev.projeto, dev.env)


def caso_interrompida(tmp):
    """O processo morto no meio: o primeiro arquivo chegou, o resto não."""
    for nome, meu_commit in (("junta", True), ("avanco", False)):
        mesa = Mesa(tmp, "morto-" + nome)
        ana, beto = mesa.devs
        beto.escrever(ESTADO, "estado do beto\n")
        beto.manda(PLANO, "plano do beto\n")
        if meu_commit:
            ana.escrever(PRODUTO, "da ana\n")
            ana.amb("salvar")
        meu = ana.head()
        anotacao = os.path.join(ana.gitdir(), "prumo", "juncao")
        rc, saida = morrer(ana, 2, "receber")
        conferir("%s morta no meio: o commit da pessoa continua, e a chegada fica anotada" % nome,
                 rc == 9 and ana.head() == meu and os.path.isfile(anotacao), saida)
        rc, saida = ana.amb("receber")
        conferir("%s: o comando seguinte termina, e a pasta não fica pela metade" % nome,
                 rc == 0 and "parado no meio" in saida and ana.ler(PLANO) == "plano do beto\n"
                 and ana.ler(ESTADO) == "estado do beto\n" and ana.head() != meu
                 and ana.sob("status", "--porcelain", "-uno") == "" and not os.path.exists(anotacao), saida)

    mesa = Mesa(tmp, "morto-mexido")
    ana, beto = mesa.devs
    beto.escrever(ESTADO, "estado do beto\n")
    beto.manda(PLANO, "plano do beto\n")
    morrer(ana, 1, "receber")
    ana.escrever(ESTADO, "mexi depois de morrer\n")
    rc, saida = ana.amb("receber")
    conferir("o que a pessoa mexeu depois da parada fica, e a mensagem diz",
             ana.ler(ESTADO) == "mexi depois de morrer\n" and ana.ler(PLANO) == "plano do beto\n"
             and rc == 3 and ESTADO + ": mudou enquanto" in saida and "ficou como você deixou" in saida, saida)

    mesa = Mesa(tmp, "morto-desistindo")
    ana, beto = mesa.devs
    conflito(mesa)
    antes = ana.conteudo()
    ana.amb("receber")
    rc, saida = morrer(ana, 2, "receber", "--desistir")
    conferir("morto desistindo", rc == 9, saida)
    rc, saida = ana.amb("salvar")
    conferir("o salvar não fecha a junção pela metade: termina de desistir",
             "Terminei de desistir" in saida and ana.conteudo() == antes
             and len(ana.sob("log", "-1", "--format=%P").split()) == 1, saida)


def caso_proibido(tmp):
    mesa = Mesa(tmp, "proibido")
    ana, beto = mesa.devs
    ana.escrever(PRODUTO, "da ana\n")
    ana.amb("salvar")
    antes, meu = ana.conteudo(), ana.head()
    env = beto.env

    def empurra_cru(preparar):
        cru = tempfile.mkdtemp(dir=mesa.raiz)
        rodar(["git", "clone", "-q", mesa.srv, cru], mesa.raiz, env)
        preparar(cru)
        rodar(["git", "add", "-A", "-f"], cru, env)
        rodar(["git", "commit", "-qm", "hostil"], cru, env)
        rodar(["git", "push", "-q", "origin", "main"], cru, env)

    def codigo(cru):
        os.makedirs(os.path.join(cru, "src"))
        open(os.path.join(cru, "src", "mal.py"), "w").write("mal\n")

    def link(cru):
        os.symlink("../app.py", os.path.join(cru, "docs", "plans", "atalho.md"))

    for nome, preparar, alvo in (("código", codigo, "src/mal.py"), ("link simbólico", link, "docs/plans/atalho.md")):
        bom = mesa.topo()
        empurra_cru(preparar)
        for comando in ("receber", "enviar"):
            rc, saida = ana.amb(comando)
            conferir("%s do servidor no meio de uma junção: o %s recusa e nada muda" % (nome, comando),
                     rc == 1 and alvo in saida and ana.conteudo() == antes and ana.head() == meu
                     and not os.path.lexists(os.path.join(ana.projeto, alvo)), saida)
        rc, saida = beto.amb("receber")
        conferir("%s do servidor: o avanço simples também recusa" % nome,
                 rc == 1 and not os.path.lexists(os.path.join(beto.projeto, alvo)), saida)
        mesa.no_servidor("update-ref", "refs/heads/main", bom)


def caso_segredo(tmp):
    mesa = Mesa(tmp, "segredo")
    ana, _ = mesa.devs
    conflito(mesa)
    ana.amb("receber")
    ana.escrever(PRODUTO, TEXTO.replace("primeiro", "chave = " + AWS))
    ana.amb("salvar")
    antes = mesa.topo()
    rc, saida = ana.amb("enviar")
    conferir("segredo escrito na resolução é barrado no enviar, no commit de junção",
             rc == 1 and ana.head()[:12] + " " + PRODUTO + ":3" in saida and AWS not in saida
             and mesa.topo() == antes, saida)

    # o que já está no servidor não volta a ser achado por causa da junção
    mesa = Mesa(tmp, "segredo_de_la")
    ana, beto = mesa.devs
    beto.escrever(PLANO, "chave = " + AWS + "\n")
    beto.sob("commit", "-qam", "com o aceite do beto")
    beto.sob("-c", "core.hooksPath=" + os.devnull, "push", "-q", "ambiente", "main")
    ana.escrever(PRODUTO, "da ana\n")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("o que veio do servidor não barra o envio da junção", rc == 0, saida)
    conferir("o ambiente ligado antes ganha a varredura nova no enviar",
             open(os.path.join(ana.gitdir(), "hooks", "varredura.py"), "rb").read()
             == open(os.path.join(KIT, "instalador", "ambiente", "varredura.py"), "rb").read())


def caso_config_hostil(tmp):
    mesa = Mesa(tmp, "hostil")
    ana, beto = mesa.devs
    meu, dele = conflito(mesa)
    hooks = os.path.join(mesa.raiz, "hooks-do-usuario")
    os.makedirs(hooks)
    rastro = os.path.join(mesa.raiz, "gancho-rodou")
    for nome in ("pre-commit", "post-commit", "commit-msg", "post-merge", "post-checkout", "post-index-change",
                 "reference-transaction", "pre-push", "pre-merge-commit"):
        with open(os.path.join(hooks, nome), "w") as f:
            # o servidor é uma pasta local e lê a mesma config: o gancho dele não conta
            f.write('#!/bin/sh\ncase "$(pwd -P)" in %s*) exit 0;; esac\necho %s "$(pwd)" >> %s\n'
                    % (mesa.srv, nome, rastro))
        os.chmod(os.path.join(hooks, nome), 0o755)
    hostil = ("[commit]\n gpgsign = true\n[gpg]\n program = false\n[merge]\n ff = false\n conflictStyle = diff3\n"
              " renames = false\n tool = nenhuma\n[core]\n autocrlf = true\n hooksPath = %s\n"
              "[rerere]\n enabled = true\n autoupdate = true\n" % hooks)
    ana.configurar(hostil)
    rc, saida = ana.amb("receber")
    texto = ana.ler(PRODUTO)
    conferir("config hostil: a junção marca igual, sem diff3 e sem CRLF",
             rc == 3 and "ideia da ana\n=======\nideia do beto\n>>>>>>>" in texto and "|||" not in texto
             and "\r" not in texto, saida + texto)
    ana.escrever(PRODUTO, "resolvido\n")
    rc, saida = ana.amb("salvar")
    conferir("config hostil: o salvar conclui sem assinar", rc == 0 and "gpgsig" not in ana.sob("cat-file", "-p", "HEAD"), saida)
    rc, saida = ana.amb("enviar")
    conferir("config hostil: envia", rc == 0, saida)
    beto.configurar(hostil)
    rc, saida = beto.amb("receber")
    conferir("config hostil: o avanço do outro dev segue", rc == 0 and beto.ler(PRODUTO) == "resolvido\n", saida)
    conferir("nenhum gancho do usuário rodou", not os.path.exists(rastro),
             open(rastro).read() if os.path.exists(rastro) else "")


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-juncao", (caso_o_que_um_programa_le, caso_interrompida, caso_proibido, caso_segredo,
                                          caso_config_hostil)))
