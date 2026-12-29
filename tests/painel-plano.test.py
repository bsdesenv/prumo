#!/usr/bin/env python3
"""Prova a leitura de um plano: o que sai do validador e do texto, as faixas pelo número de devs e os recados.

Em todos os planos de docs/plans, as tarefas, as etapas, as faixas e o estado são os que o verificar-plano.sh diz, e
cada pedaço passa no contrato.conferir. Um, dois, três e sete devs saem com essa quantidade de faixas (a fundação não
conta). O recado da banca vai de "sem resposta" a "respondida" e a "fechada". Reprovam a versão que perde o plano sem
bloco e a que põe número na faixa de um dev só. Uso: python3 tests/painel-plano.test.py
"""
import glob
import os
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador.painel import contrato, git, plano  # noqa: E402

VALIDADOR = os.path.join(RAIZ, "pecas", "scripts", "verificar-plano.sh")
ESTADO = {"pendente": "pendente", "em-andamento": "andamento", "concluida": "concluida"}
FALHAS = []
TOTAL = 0


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def do_validador(caminho):
    """O que o validador diz de um plano: devs, tarefas (id, etapa, frente, estado). None quando ele recusa."""
    p = subprocess.run(["sh", VALIDADOR, "--dados", caminho], timeout=60, env=git.ambiente(),
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if p.returncode:
        return None
    devs, tarefas = 1, []
    for linha in p.stdout.decode("utf-8", "replace").split("\n"):
        c = linha.split("\t")
        if c[0] == "devs":
            devs = int(c[1])
        elif c[0] == "tarefa":
            tarefas.append((c[1], int(c[3]), c[4], ESTADO.get(c[8], "")))
    return {"devs": devs, "tarefas": tarefas}


def esperadas_as_faixas(v):
    """Os números de faixa que o plano deve trazer: nenhum com um dev, 1 a N com mais, e 0 com tarefa da fundação."""
    if v["devs"] == 1:
        return [None]
    numeros = [0] if any(t[2] == "0" for t in v["tarefas"]) else []
    return numeros + list(range(1, v["devs"] + 1))


def conferir_pedaco(nome, pedaco):
    retrato = contrato.vazio()
    retrato["planos"] = [pedaco["plano"]]
    retrato["mensagens"] = pedaco["mensagens"]
    erros = contrato.conferir(retrato)
    conferir("%s passa no conferir" % nome, erros == [], "; ".join(erros[:3]))


def conferir_plano(caminho, arquivo):
    """Um plano de docs/plans: as tarefas, as etapas, as faixas e os estados são os do validador."""
    pedaco = plano.ler(caminho, arquivo, VALIDADOR)
    p, nome = pedaco["plano"], arquivo
    conferir_pedaco(nome, pedaco)
    with open(caminho, encoding="utf-8") as f:
        tem_bloco = "```plano" in f.read()
    v = do_validador(caminho) if tem_bloco else None
    if v is None:
        conferir("%s sem bloco ou recusado: sai só o texto, com o motivo" % nome,
                 p["tarefas"] == [] and any(x["texto"] for x in pedaco["limites"]), str(pedaco["limites"]))
        return "texto"
    saida = [(t["id"], t["estado"]) for t in p["tarefas"]]
    conferir("%s: as tarefas são as do validador" % nome,
             saida == [(i, e) for i, _, _, e in v["tarefas"]], str(saida)[:200])
    etapas = {}
    for ident, etapa, _, _ in v["tarefas"]:
        etapas.setdefault(etapa, []).append(ident)
    conferir("%s: as etapas são as do validador" % nome,
             p["etapas"] == [etapas[k] for k in sorted(etapas)])
    conferir("%s: as faixas são as do devs" % nome,
             [f["n"] for f in p["frentes"]] == esperadas_as_faixas(v) and p["devs"] == v["devs"],
             str([f["n"] for f in p["frentes"]]))
    return "validado"


def caso_planos():
    """Todos os planos de docs/plans, com o que cada um sai."""
    contagem = {"validado": 0, "texto": 0}
    for caminho in sorted(glob.glob(os.path.join(RAIZ, "docs", "plans", "*.md"))):
        arquivo = os.path.relpath(caminho, RAIZ).replace(os.sep, "/")
        contagem[conferir_plano(caminho, arquivo)] += 1
    conferir("há planos validados em docs/plans", contagem["validado"] > 0, str(contagem))
    print("planos: %d validados, %d só texto" % (contagem["validado"], contagem["texto"]))


def caso_devs():
    """Um, dois, três e sete devs saem com essa quantidade de faixas, sem contar a fundação."""
    with tempfile.TemporaryDirectory() as tmp:
        for devs in (1, 2, 3, 7):
            ident = "281226-devs-%d" % devs
            caminho = os.path.join(tmp, ident + ".md")
            nomes = tuple("Pessoa %d" % i for i in range(1, devs + 1))
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(banca.texto_do_plano("Plano com %d devs" % devs, devs=devs, tarefas=2 * devs + 2,
                                             nomes=nomes))
            pedaco = plano.ler(caminho, "docs/plans/%s.md" % ident, VALIDADOR)
            p = pedaco["plano"]
            sem_fundacao = [f for f in p["frentes"] if f["n"] != 0]
            conferir("%d dev(s): %d faixas" % (devs, devs), len(sem_fundacao) == devs,
                     str([f["n"] for f in p["frentes"]]))
            conferir("%d dev(s): a faixa de um dev não tem número" % devs,
                     devs != 1 or p["frentes"][0]["n"] is None, str(p["frentes"]))
            conferir("%d dev(s): cada faixa tem o nome da pessoa" % devs,
                     devs == 1 or all(f["pessoa"] for f in sem_fundacao if f["n"]))
            conferir_pedaco("%d dev(s)" % devs, pedaco)


def caso_resultado():
    """O que o plano registrou ao concluir sai nas formas que os planos usam, com as linhas que continuam o item."""
    with tempfile.TemporaryDirectory() as tmp:
        caminho = os.path.join(tmp, "281226-feito.md")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(banca.texto_do_plano("Feito", tarefas=4, prontas=3).split("\n## Execução")[0] +
                    "\n## Execução\n\n- T-001: a tabela existe\n  e tem índice.\n- **T-002**, pelo `mecanico`.\n"
                    "- **T-003** · concluída.\n- Sem tarefa: T-004 fica para depois.\n")
        pedaco = plano.ler(caminho, "docs/plans/281226-feito.md", VALIDADOR)
    saida = {t["id"]: t["resultado"] for t in pedaco["plano"]["tarefas"]}
    conferir("o resultado de cada tarefa sai da Execução", saida == {
        "T-001": "a tabela existe e tem índice.", "T-002": "pelo `mecanico`.", "T-003": "concluída.", "T-004": ""},
        str(saida))
    conferir_pedaco("plano com resultado", pedaco)


def caso_status_fora_do_vocabulario():
    """Reprova a versão que deixa o plano sem estado sem dizer por quê."""
    motivo = "o status não é um dos que o kit conhece: o plano fica sem estado"
    with tempfile.TemporaryDirectory() as tmp:
        caminho = os.path.join(tmp, "011225-status.md")
        for status, avisa in (("em-andamentoo", True), ("aprovado", False), ("", False)):
            with open(caminho, "w", encoding="utf-8") as f:
                f.write("# Plano\n\n> 01/12/2026%s\n\nTexto.\n" % (" · status: " + status if status else ""))
            pedaco = plano.ler(caminho, "docs/plans/011225-status.md", VALIDADOR)
            conferir("status “%s” %s a limites" % (status, "vai" if avisa else "não vai"),
                     ({"onde": "docs/plans/011225-status.md", "texto": motivo} in pedaco["limites"]) == avisa,
                     str(pedaco["limites"]))


def caso_sem_bloco():
    """O plano antigo, sem o bloco `plano`, não some: sai com o texto e o motivo em limites."""
    with tempfile.TemporaryDirectory() as tmp:
        caminho = os.path.join(tmp, "011225-antigo.md")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("# Plano antigo\n\n> 01/12/2026 · status: concluído\n\n## Contexto\n\nO que se fez antes.\n")
        pedaco = plano.ler(caminho, "docs/plans/011225-antigo.md", VALIDADOR)
    p = pedaco["plano"]
    conferir("o plano antigo não some: sai com o id e o título", p is not None and p["id"] == "011225-antigo"
             and p["titulo"] == "Plano antigo", str(p))
    conferir("o plano antigo diz o motivo em limites",
             any("sem bloco" in x["texto"] for x in pedaco["limites"]), str(pedaco["limites"]))
    conferir("o plano antigo tem uma faixa sem número", [f["n"] for f in p["frentes"]] == [None])
    conferir_pedaco("plano antigo", pedaco)


def caso_arquivo_ruim():
    """Arquivo ausente e binário não lançam: viram limites, sem o caminho desta máquina."""
    with tempfile.TemporaryDirectory() as tmp:
        ausente = plano.ler(os.path.join(tmp, "nao-existe.md"), "docs/plans/nao-existe.md", VALIDADOR)
        binario = os.path.join(tmp, "x.md")
        with open(binario, "wb") as f:
            f.write(b"\xff\xfe\x00\x81 plano")
        ruim = plano.ler(binario, "docs/plans/x.md", VALIDADOR)
    conferir("arquivo ausente vira limite", any("abrir" in x["texto"] for x in ausente["limites"]), str(ausente))
    conferir("arquivo ausente não traz o caminho desta máquina",
             all(tmp not in x["texto"] for x in ausente["limites"]))
    conferir("binário vira limite", any("texto" in x["texto"] for x in ruim["limites"]), str(ruim["limites"]))
    conferir_pedaco("arquivo ausente", ausente)
    conferir_pedaco("binário", ruim)


def _do_recado(mensagens, texto):
    return next((m for m in mensagens if m["texto"] == texto), None)


def caso_recado():
    """O recado da banca sai "sem resposta", e passa a "respondida" e a "fechada" quando as respostas chegam."""
    with banca.Maquina() as m:
        p = m.projeto("loja", lugar="junto")
        p.plano(banca.EQUIPE, titulo="Catálogo da equipe", devs=2, tarefas=5, nomes=("Ana", "Beto"))
        p.integracao()
        p.trabalhar(banca.EQUIPE, "T-001", enviar=True, frente=0)
        p.assumir(banca.EQUIPE, 1)
        beto = m.outra("Beto").clonar(p)
        beto.trabalhar(banca.EQUIPE, "T-003", frente=2)
        ident = beto.comunicar(banca.EQUIPE + ".1", banca.PERGUNTA).strip()
        caminho = os.path.join(beto.pasta, "docs", "plans", banca.EQUIPE + ".md")
        arquivo = "docs/plans/%s.md" % banca.EQUIPE
        pedaco = plano.ler(caminho, arquivo, VALIDADOR)
        recado = _do_recado(pedaco["mensagens"], banca.PERGUNTA)
        conferir("o recado da banca aparece", recado is not None, str(pedaco["mensagens"])[:200])
        conferir("o recado sai sem resposta", recado is not None and recado["estado"] == "sem resposta")
        conferir("o recado vem de quem escreveu, na faixa 2", recado is not None and recado["frente"] == 2
                 and recado["de"] == "Beto", str(recado))
        conferir("o recado vai para a frente 1, com o nome da Ana", recado is not None
                 and recado["para"] == "Ana", str(recado))
        conferir_pedaco("recado sem resposta", pedaco)
        beto.comunicar("--mesmo", ident, "a foto sai em 1200 px")
        pedaco = plano.ler(caminho, arquivo, VALIDADOR)
        recado = _do_recado(pedaco["mensagens"], banca.PERGUNTA)
        conferir("o recado com resposta sai respondido", recado is not None and recado["estado"] == "respondida",
                 str(recado and recado["estado"]))
        beto.comunicar("--fechado", ident, "fechado: 1200 px")
        pedaco = plano.ler(caminho, arquivo, VALIDADOR)
        recado = _do_recado(pedaco["mensagens"], banca.PERGUNTA)
        conferir("o recado fechado sai fechado", recado is not None and recado["estado"] == "fechada",
                 str(recado and recado["estado"]))
        conferir("o recado guarda as duas respostas", recado is not None and len(recado["respostas"]) == 2,
                 str(recado and recado["respostas"]))
        conferir_pedaco("recado fechado", pedaco)


caso_planos()
caso_devs()
caso_resultado()
caso_status_fora_do_vocabulario()
caso_sem_bloco()
caso_arquivo_ruim()
caso_recado()

print("painel-plano: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
