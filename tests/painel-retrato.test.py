#!/usr/bin/env python3
"""Prova o retrato.ler: o que os leitores acharam, junto num Retrato só.

Nos 16 cenários da banca o Retrato passa no contrato. A hora do registro desta máquina só entra onde o git não diz
nada, o que não se leu aparece com o motivo, e o que já se leu dos planos não se lê de novo. Aqui também se fecham
o recado respondido no arquivo de outro plano e a tarefa que um recado MONTAGEM parou.
Uso: python3 tests/painel-retrato.test.py
"""
import contextlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador.painel import contrato, fatos, frases, plano, retrato  # noqa: E402
from instalador.painel.lugar import achar  # noqa: E402

FALHAS = []
TOTAL = 0
P, E = banca.PLANO, banca.EQUIPE
RECADO = "\n## Comunicados\n\n- **%sC-291226-%s-%s%s:** @abc1234 %s\n"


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


@contextlib.contextmanager
def projeto(cenario="junto"):
    with banca.Maquina() as m:
        p = banca.montar(m, cenario)
        with na(m):
            yield p


def ler(p, validador=""):
    """O Retrato de um projeto, já conferido contra o contrato."""
    lugar = achar(p.pasta)
    lugar.validador = validador or lugar.validador
    lido = retrato.ler(lugar)
    erros = contrato.conferir(lido)
    if erros:
        conferir("o Retrato passa no contrato", False, erros[:3])
    return lido


def um(r, ident):
    return next(x for x in r["planos"] if x["id"] == ident)


def tarefa(r, ident, plano_id=P):
    return next(x for x in um(r, plano_id)["tarefas"] if x["id"] == ident)


def validador_que_conta(p, corpo=""):
    """Um validador que anota cada chamada, fora da pasta do projeto, e passa ao verdadeiro."""
    caminho, conta = p.pasta + "-validador.sh", p.pasta + "-chamadas"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(corpo or 'echo "$2" >> "%s"\nexec sh "%s" "$@"\n' % (conta, achar(p.pasta).validador))

    def chamadas():
        try:
            with open(conta, encoding="utf-8") as f:
                quantas = len(f.read().splitlines())
            os.remove(conta)
            return quantas
        except OSError:
            return 0
    return caminho, chamadas


def caso_cenarios():
    maquinas = {c: banca.Maquina() for c in banca.CENARIOS}
    try:
        for m in maquinas.values():
            m.__enter__()
        with ThreadPoolExecutor(8) as juntos:
            projetos = dict(zip(maquinas, juntos.map(lambda c: banca.montar(maquinas[c], c), maquinas)))
        for c, p in projetos.items():
            with na(maquinas[c]):
                if c.startswith("equipe"):
                    lugar = achar(p.pasta)
                    for repo in (lugar.projeto, lugar.aparte):
                        if repo:
                            repo.rodar("fetch", "-q", repo.remoto, rede=True)
                r = retrato.ler(achar(p.pasta))
                erros = contrato.conferir(r)
            conferir("o Retrato do cenário %s passa no contrato" % c, not erros, erros[:3])
            if c.startswith("equipe"):
                recados = [(x["de"], x["para"], x["texto"], x["estado"]) for x in r["mensagens"]]
                conferir("%s: a pergunta que só está no servidor aparece" % c,
                         recados == [("Beto", "Ana", banca.PERGUNTA, "sem resposta")], recados)
                espera = [(x["tipo"], x["de"], x["por"]) for x in r["espera"]]
                conferir("%s: e espera por quem a recebeu" % c, ("responder", "Beto", "Ana") in espera, espera)
                longe = [(x["quem"], bool(x["ultimo"])) for x in r["longe"]]
                conferir("%s: a faixa do outro computador aparece com o último envio" % c, longe == [("Beto", True)],
                         longe)
            if c == "outra-pasta":
                conferir("outra pasta: diz que os planos vieram da principal", r["projeto"]["outraPasta"])
    finally:
        for m in maquinas.values():
            m.__exit__()


def caso_sem_sinal():
    with projeto() as p:
        r = ler(p)
        conferir("sem sinal nenhum, mostra a próxima tarefa e não inventa",
                 r["agora"] == [] and r["longe"] == [] and "A próxima é a T-002" in frases.agora(r)
                 and not tarefa(r, "T-002")["inicio"], (r["agora"], frases.agora(r)))


def caso_ordem():
    with projeto("equipe") as p:
        p.git("pull", "-q", "origin", "main")
        fatos.anotar(achar(p.pasta), "comeca", "T-002", E, "mecanico")
        r = ler(p)
        eventos = r["acontecimentos"]
        tipos = {x["tipo"] for x in eventos}
        horas = [datetime.fromisoformat(x["quando"]) for x in eventos]
        conferir("tarefas, commits, mensagens e planos saem numa ordem só",
                 tipos == set(contrato.TIPOS_ACONTECIMENTO) and horas == sorted(horas, reverse=True)
                 and all(x["pessoa"] for x in eventos)
                 and all(x["tarefa"] for x in eventos if x["tipo"] in ("tarefa", "comeco")),
                 [(x["tipo"], x["pessoa"], x["tarefa"]) for x in eventos])
        comeco = tarefa(r, "T-002", E)
        conferir("o começo que só esta máquina viu leva a marca dela",
                 comeco["inicioFonte"] == "maquina" and [x["tarefa"] for x in r["agora"]] == ["T-002"],
                 (comeco["inicio"], comeco["inicioFonte"], r["agora"]))


def caso_hora_das_fontes():
    with projeto() as p:
        antes = tarefa(ler(p), "T-001")
        lugar = achar(p.pasta)
        for estado in ("pendente", "concluida"):
            fatos.anotar(lugar, "muda", "T-001", P, estado=estado, quando="2020-01-01T10:00:00+00:00")
        depois = tarefa(ler(p), "T-001")
        conferir("o registro desta máquina não passa por cima da história do git",
                 antes["fimFonte"] == "historia" and (depois["fim"], depois["fimFonte"]) == (antes["fim"], "historia"),
                 (antes["fim"], depois["fim"], depois["fimFonte"]))
    with projeto("maquina") as p:
        ler(p)
        p.marcar(P, "T-002")
        feita = tarefa(ler(p), "T-002")
        conferir("sem história nem commit, a hora é a do registro, sem autor nem commit",
                 feita["fim"] and feita["fimFonte"] == "maquina" and feita["quem"] == "" and feita["commits"] == [],
                 feita)


def caso_de_um_para_dois():
    with projeto() as p:
        def feito(r):
            t = tarefa(r, "T-001")
            return t["fim"], t["quem"], t["commits"]

        antes = feito(ler(p))
        p.plano(P, titulo="Catálogo de fotos", devs=2, tarefas=3, prontas=1, nomes=("Ana", "Beto"))
        p.plano("281228-outro", titulo="Outro", tarefas=2, primeira=11, de_antes=True)
        r = ler(p)
        conferir("o plano que passa a dois devs guarda hora, autor e commit do que já foi feito",
                 all(antes) and feito(r) == antes, (antes, feito(r)))
        faixas = {x["id"]: [f["pessoa"] for f in x["frentes"] if f["n"] != 0] for x in r["planos"]}
        conferir("e cada plano mostra as faixas do jeito dele",
                 faixas == {P: ["Ana", "Beto"], "281228-outro": ["Ana"]}, faixas)


def caso_guardado():
    with projeto() as p:
        p.plano("281228-outro", titulo="Outro", tarefas=2, primeira=11, de_antes=True)
        validador, chamadas = validador_que_conta(p)
        primeira = ler(p, validador)
        conferir("a primeira leitura roda o validador em cada plano", chamadas() == 2)
        segunda = ler(p, validador)
        conferir("sem nada mudado, o validador não roda",
                 chamadas() == 0 and segunda["planos"] == primeira["planos"])
        p.marcar(P, "T-002")
        mudado = ler(p, validador)
        quantas = chamadas()
        conferir("com um plano mudado, o validador roda uma vez só",
                 quantas == 1 and tarefa(mudado, "T-002")["estado"] == "concluida", quantas)

        with open(validador, "a", encoding="utf-8") as f:
            f.write("# outra versão\n")
        ler(p, validador)
        conferir("o validador que muda de versão descarta o guardado", chamadas() == 2)

        guarda = achar(p.pasta).guarda
        arquivo = os.path.join(guarda, "lidos.json")
        with open(arquivo, encoding="ascii") as f:
            bom = json.load(f)
        torto = dict(bom, planos={c: dict(v, lido={"nada": 1}) for c, v in bom["planos"].items()})
        for nome, texto in (("cortado", '{"marca": '), ("de outra forma", "[1, 2]"), ("torto", json.dumps(torto))):
            with open(arquivo, "w", encoding="ascii") as f:
                f.write(texto)
            r = ler(p, validador)
            conferir("o lidos.json %s faz ler tudo de novo" % nome,
                     chamadas() == 2 and len(r["planos"]) == 2 and tarefa(r, "T-002")["estado"] == "concluida")
        sobras = [n for n in os.listdir(guarda) if n.startswith("lidos")]
        conferir("a gravação não deixa arquivo temporário", sobras == ["lidos.json"], sobras)

        os.remove(arquivo)
        os.mkdir(arquivo)  # no lugar do arquivo: nem se lê nem se grava
        r = ler(p, validador)
        sobras = [n for n in os.listdir(guarda) if n.startswith("lidos")]
        conferir("sem poder ler nem gravar o lidos.json, o painel lê do mesmo jeito",
                 chamadas() == 2 and len(r["planos"]) == 2 and sobras == ["lidos.json"], sobras)


def caso_nao_leu():
    with projeto() as p:
        with open(p.escrever("docs/plans/281228-binario.md", ""), "wb") as f:
            f.write(b"\xff\xfe\x00")
        p.escrever("docs/plans/281228-ciclo.md",
                   banca.texto_do_plano("Ciclo", tarefas=2, primeira=21).replace("depende: -", "depende: T-022"))
        for vez in ("na primeira leitura", "na segunda"):
            limites = {x["onde"] for x in ler(p)["limites"]}
            conferir("o que não deu para ler aparece, %s" % vez,
                     {"docs/plans/281228-binario.md", "docs/plans/281228-ciclo.md"} <= limites, limites)


def caso_validador_lento():
    with projeto() as p:
        lento, _ = validador_que_conta(p, "exec sleep 20\n")
        prazo, plano.PRAZO = plano.PRAZO, 1
        try:
            r = ler(p, lento)
        finally:
            plano.PRAZO = prazo
        do_plano = [x["texto"] for x in r["limites"] if x["onde"] == "docs/plans/%s.md" % P]
        conferir("o validador que não responde a tempo deixa o plano sem tarefas, com o aviso",
                 um(r, P)["tarefas"] == [] and um(r, P)["secoes"] and do_plano == [retrato.DEMOROU], do_plano)
        guardado = os.path.join(achar(p.pasta).guarda, "lidos.json")
        conferir("e o que ficou sem resposta não se guarda", not os.path.exists(guardado))


def caso_outro_plano():
    with projeto() as p:
        outro = "281228-outro"
        parada = RECADO % ("", "1000", "loja.1", " → todas", "MONTAGEM nova: a T-002 pede um arquivo que não há")
        p.plano(P, titulo="Catálogo de fotos", tarefas=3, prontas=1, comunicados=parada)
        p.plano(outro, titulo="Outro", tarefas=2, primeira=11, de_antes=True)
        r = ler(p)
        parou = tarefa(r, "T-002")
        conferir("o recado MONTAGEM para a tarefa que ele cita, com o motivo",
                 parou["estado"] == "parada" and parou["motivoParada"].startswith("MONTAGEM"), parou)
        espera = [(x["tipo"], x["tarefa"], x["por"]) for x in r["espera"]]
        conferir("e ela espera por alguém, numa linha só", espera == [("parada", "T-002", "Ana")], espera)

        caso = RECADO % ("mesmo caso: ", "1000", "loja.1", " · 29/12/2026", "aqui também")
        p.plano(outro, titulo="Outro", tarefas=2, primeira=11, comunicados=caso)
        r = ler(p)
        recado = r["mensagens"][0]
        conferir("a resposta escrita no arquivo de outro plano conta",
                 recado["estado"] == "respondida" and [x["texto"] for x in recado["respostas"]] == ["aqui também"]
                 and not any("recado" in x["texto"] for x in r["limites"]), (recado, r["limites"]))

        fecho = RECADO % ("fechado: ", "1000", "loja.1", " · 29/12/2026", "corrigido")
        p.plano(outro, titulo="Outro", tarefas=2, primeira=11, comunicados=fecho)
        r = ler(p)
        conferir("fechado no arquivo de outro plano, a tarefa volta a andar",
                 r["mensagens"][0]["estado"] == "fechada" and tarefa(r, "T-002")["estado"] == "pendente")

        p.plano(outro, titulo="Outro", tarefas=2, primeira=11, comunicados=fecho.replace("1000", "2359"), de_antes=True)
        limites = [x["texto"] for x in ler(p)["limites"] if "recado" in x["texto"]]
        conferir("a resposta a um recado que não existe aparece nos limites",
                 limites == ["1 resposta a um recado que não está em plano nenhum"], limites)


def caso_quem_espera():
    with projeto() as p:
        falta = "\n## NÃO CONFERIDO\n\n| Item | Prova |\n|---|---|\n| A foto no celular | abrir no aparelho |\n"
        pergunta = ("\n## Perguntas em aberto\n\n| Id | Pergunta | Estado |\n|---|---|---|\n"
                    "| Q-1 | Quantas fotos por item? | aberta |\n")
        p.plano(P, titulo="Catálogo de fotos", tarefas=2, prontas=2, comunicados=falta)
        p.plano("281228-novo", titulo="Novo", tarefas=2, primeira=11, status="proposto", comunicados=pergunta)
        espera = {x["tipo"]: (x["titulo"], x["texto"], x["por"], bool(x["dizer"])) for x in ler(p)["espera"]}
        conferir("o plano proposto, a pergunta e o que falta conferir esperam por quem conduz", espera == {
            "aprovar": ("Novo", "Plano proposto: nada começa sem o sim.", "Ana", True),
            "responder": ("Quantas fotos por item?", "Novo", "Ana", True),
            "conferir": ("Catálogo de fotos", "A foto no celular", "Ana", True)}, espera)


def caso_montagem():
    """Do recado MONTAGEM, para a tarefa afetada: a primeira que ele cita e não está pronta."""
    with projeto() as p:
        def paradas(texto, prontas=0):
            p.plano(P, titulo="Catálogo de fotos", tarefas=5, prontas=prontas,
                    comunicados=RECADO % ("", "1000", "loja.1", " → todas", texto))
            return [x["id"] for x in um(ler(p), P)["tarefas"] if x["estado"] == "parada"]
        for texto, prontas in (("MONTAGEM nova: a T-003 pede o arquivo da T-005", 0),
                               ("MONTAGEM nova: a T-001 não entrega o que a T-003 pede · docs/x.md:1 · T-005", 1)):
            achadas = paradas(texto, prontas)
            conferir("o recado “%s” para só a T-003" % texto, achadas == ["T-003"], achadas)


ORIENTACAO = "\n## Orientação por frente\n\n" + "".join(
    "### Frente %d\n\nobjetivo: fazer a parte\nda fundação: a T-001\ncuidado: -\n\n" % n for n in (1, 2))


def caso_desta_maquina():
    """A frente assumida neste computador é dele, também quando o nome no plano não é o do git."""
    segundo, rel = "281228-segundo", "docs/plans/%s.md" % E
    with banca.Maquina() as m:
        p = m.projeto("loja")
        p.plano(E, titulo="Catálogo da equipe", devs=2, tarefas=5, comunicados=ORIENTACAO)
        p.integracao("desenv")  # o assumir não envia para a main
        p.trabalhar(E, "T-001", enviar=True, frente=0)
        p.git("push", "-q", "origin", "HEAD:desenv")
        beto = m.outra("Beto").clonar(p)
        codigo, saida = beto.rodar("sh", "spec/_fontes/frentes.sh", "assumir", E + ".2")
        assert codigo == 0, saida[-600:]
        p.git("fetch", "-q", "origin")
        p.git("merge", "-q", "--ff-only", "origin/desenv")
        p.git("config", "user.name", "Ana Souza")
        codigo, saida = p.rodar("sh", "spec/_fontes/frentes.sh", "assumir", E + ".1", "--nome", "Ana")
        assert codigo == 0, saida[-600:]
        registro = os.path.join(p.pasta, p.git("rev-parse", "--git-path", "prumo-frente"))
        # depois dos assumir: com dois planos em execução, o validador recusa o envio do nome
        p.plano(segundo, titulo="Segundo", devs=2, tarefas=5, nomes=("Ana", "Beto"), primeira=11, de_antes=True)

        def longe():
            return sorted((x["plano"], x["frente"], x["quem"]) for x in ler(p)["longe"])

        de_beto = [(E, 2, "Beto"), (segundo, 2, "Beto")]
        with na(m):
            conferir("a frente assumida com --nome não está em outro computador, nem as do mesmo nome",
                     longe() == de_beto, longe())

            p.git("worktree", "add", "-q", "-b", "outra", p.pasta + "-outra")
            outra = banca.Projeto(m, p.pasta + "-outra", "junto", p.servidor)
            codigo, saida = outra.rodar("sh", "spec/_fontes/frentes.sh", "frente", E, "1", "--nome", "Ana")
            assert codigo == 0, saida[-600:]
            os.remove(registro)
            conferir("o registro de outra pasta de trabalho deste computador também vale", longe() == de_beto, longe())

            texto = p.ler(rel)
            p.escrever(rel, texto.replace("dev_1: Ana", "dev_1: Carla"))
            conferir("a frente que passou a outra pessoa não é desta máquina",
                     (E, 1, "Carla") in longe() and (segundo, 1, "Ana") in longe(), longe())
            p.escrever(rel, texto)

            p.git("worktree", "remove", "--force", outra.pasta)
            conferir("sem registro, o nome que não é o do git continua de fora",
                     longe() == sorted(de_beto + [(E, 1, "Ana"), (segundo, 1, "Ana")]), longe())
            fatos.anotar(achar(p.pasta), "comeca", "T-002", E, "mecanico")
            r = ler(p)
            conferir("a faixa com tarefa andando aqui não está em outro computador",
                     "Ana está na T-002" in frases.agora(r)
                     and longe() == sorted(de_beto + [(segundo, 1, "Ana")]), (frases.agora(r), longe()))


def caso_servidor_sem_endereco():
    """O servidor que é uma pasta ou um file:// não mostra endereço, e o painel não diz que não há servidor."""
    with projeto() as p:
        for url in (p.servidor, "file://" + p.servidor):
            p.git("remote", "set-url", "origin", url)
            r = ler(p)
            linhas = frases.rodape(r)
            conferir("com o servidor em %s, o rodapé não diz que não há" % url.partition(p.servidor)[0],
                     any("busca no servidor" in x for x in linhas) and not any("Sem servidor" in x for x in linhas)
                     and p.servidor not in json.dumps(r["projeto"]), (linhas, r["projeto"]["servidor"]))


if __name__ == "__main__":
    for caso in (caso_cenarios, caso_sem_sinal, caso_ordem, caso_hora_das_fontes, caso_de_um_para_dois, caso_guardado,
                 caso_nao_leu, caso_validador_lento, caso_outro_plano, caso_quem_espera, caso_montagem,
                 caso_desta_maquina, caso_servidor_sem_endereco):
        caso()
    print("%d caso(s), %d falha(s)" % (TOTAL, len(FALHAS)))
    sys.exit(1 if FALHAS else 0)
