#!/usr/bin/env python3
"""Prova os fatos desta máquina e quem está em qual tarefa agora.

Uma linha por fato, inteira mesmo com oito processos ao mesmo tempo; campo a mais e texto livre são recusados. A hora
de uma mudança é a do arquivo do plano, e a primeira leitura não inventa hora. No `agora` entra a tarefa entregue a um
agente até ela acabar e, sem agente, a única tarefa pronta que explica os arquivos mudados.
Uso: python3 tests/painel-fatos.test.py
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, RAIZ)
from instalador.painel import contrato, fatos  # noqa: E402

FALHAS = []
TOTAL = 0


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe != "" else ""))


with open(os.path.join(RAIZ, "tests", "painel", "exemplo.json"), encoding="utf-8") as f:
    MODELO = json.load(f)["planos"][0]


def tarefa(ident, estado="pendente", escreve=(), depende=(), frente=None):
    return dict(copy.deepcopy(MODELO["tarefas"][0]), id=ident, estado=estado, escreve=list(escreve),
                depende=list(depende), frente=frente, inicio="", inicioFonte="", fim="", fimFonte="")


def plano(ident, tarefas, estado="em execução", nomes=("Ana",)):
    frentes = [{"n": None if len(nomes) == 1 else n, "pessoa": nome, "titulo": "", "orientacao": ""}
               for n, nome in enumerate(nomes, 1)]
    return dict(copy.deepcopy(MODELO), id=ident, estado=estado, arquivo="docs/plans/%s.md" % ident, tarefas=tarefas,
                devs=len(nomes), frentes=frentes, etapas=[])


def lugar_em(pasta):
    return contrato.Lugar(pasta, gitdir=os.path.join(pasta, ".git"), comum=os.path.join(pasta, ".git"))


def salvar(lugar, p, hora):
    """O arquivo do plano, salvo na hora dita."""
    caminho = os.path.join(lugar.principal, p["arquivo"])
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("x\n")
    segundos = datetime.fromisoformat(hora).timestamp()
    os.utime(caminho, (segundos, segundos))


def linhas(lugar):
    if not os.path.isfile(lugar.fatos):
        return []
    with open(lugar.fatos, encoding="utf-8") as f:
        return f.read().splitlines()


def no_retrato(planos, itens):
    retrato = contrato.vazio()
    retrato.update(planos=planos, agora=itens)
    return contrato.conferir(retrato)


def quais(itens):
    return [(i["plano"], i["tarefa"], i["fonte"]) for i in itens]


SALVO = contrato.hora("2026-12-20T08:00:00-03:00")
DEPOIS = contrato.hora("2026-12-21T09:30:00-03:00")
MEIO_DIA = "2026-12-28T12:00:00-03:00"
CHAVE = "sk4Qz9Lm2Xc7Vb1Nn8Pp3Rr6Tt0Yy5Uu4Ii2Oo9"

with tempfile.TemporaryDirectory(prefix="painel-fatos-") as raiz:
    def novo(nome):
        return lugar_em(os.path.join(raiz, nome))

    # Ao mesmo tempo
    lugar = novo("juntos")
    escritor = ("import sys; sys.path.insert(0, %r)\n"
                "from instalador.painel import contrato, fatos\n"
                "lugar = contrato.Lugar(%r, comum=%r)\n"
                "sys.stdin.read()\n"
                "for i in range(200):\n"
                "    assert fatos.anotar(lugar, 'comeca', 'T-%%s' %% i, agente=sys.argv[1])\n") % (RAIZ, lugar.raiz, lugar.comum)
    processos = [subprocess.Popen([sys.executable, "-c", escritor, "agente-%d" % n], stdin=subprocess.PIPE)
                 for n in range(8)]
    for p in processos:
        p.stdin.close()
    codigos = [p.wait() for p in processos]
    inteiras = linhas(lugar)
    conferir("8 processos com 200 fatos cada dão 1.600 linhas inteiras",
             codigos == [0] * 8 and len(inteiras) == 1600 and len(fatos.ler(lugar)) == 1600, (codigos, len(inteiras)))

    # O formato
    lugar = novo("formato")
    conferir("um fato certo é gravado", fatos.anotar(lugar, "comeca", "T-104", plano="281226-2-o-painel",
                                                     agente="voicemode:voice-only", quando="2026-12-28T15:00:00Z"))
    certo = fatos.ler(lugar)[0]
    conferir("o fato tem os seis campos, com a hora no formato do contrato",
             set(certo) == set(fatos.CAMPOS) and certo["quando"] == contrato.hora("2026-12-28T15:00:00Z"), certo)
    conferir("sem `quando`, o fato é de agora", fatos.anotar(lugar, "comeca", "T-105")
             and fatos.ler(lugar)[1]["quando"][:4] >= "2026")
    RECUSADOS = (
        ("tipo que não existe", {"tipo": "termina"}),
        ("id de tarefa com texto livre", {"tarefa": "T-104 arrumar o frete"}),
        ("id de tarefa com quebra de linha", {"tarefa": "T-104\n"}),
        ("agente com texto livre", {"agente": "o que arruma o frete"}),
        ("agente com quebra de linha", {"agente": "pleno\nx"}),
        ("chave no lugar do agente", {"agente": CHAVE}),
        ("chave no lugar da tarefa", {"tarefa": CHAVE}),
        ("chave no lugar do plano", {"plano": CHAVE}),
        ("plano com texto livre", {"plano": "o plano do frete"}),
        ("estado fora da lista", {"estado": "feita"}),
        ("hora que não é hora", {"quando": "ontem"}),
        ("mudança sem o plano", {"tipo": "muda", "plano": "", "estado": "concluida"}),
        ("mudança sem o estado", {"tipo": "muda", "plano": "p"}),
    )
    antes = linhas(lugar)
    for nome, troca in RECUSADOS:
        campos = dict({"tipo": "comeca", "tarefa": "T-104"}, **troca)
        conferir("anotar recusa " + nome, fatos.anotar(lugar, **campos) is False and linhas(lugar) == antes)
    mao = [dict(certo, texto="arrumar o frete"), {k: v for k, v in certo.items() if k != "agente"},
           dict(certo, agente=CHAVE), dict(certo, agente=None), dict(certo, quando=""), dict(certo, quando="2026-12-28")]
    with open(lugar.fatos, "a", encoding="utf-8") as f:
        f.write("".join(json.dumps(x) + "\n" for x in mao))
    conferir("um fato com campo a mais, a menos ou fora do formato é recusado na leitura", len(fatos.ler(lugar)) == 2,
             fatos.ler(lugar)[2:])
    with open(lugar.fatos, "ab") as f:
        f.write(b'\n\xff\x00 lixo\n[1]\n"x"\n{"tipo":\n' + b"[" * 100000 + b'\n{"tipo":"comeca","quan')
    fatos.anotar(lugar, "comeca", "T-106")
    conferir("linha quebrada se pula, e a escrita interrompida não leva o fato seguinte",
             [x["tarefa"] for x in fatos.ler(lugar)] == ["T-104", "T-105", "T-106"], fatos.ler(lugar))

    # As mudanças
    lugar = novo("mudancas")
    p = plano("frete", [tarefa("T-001", "concluida"), tarefa("T-002"), tarefa("T-003", "")])
    salvar(lugar, p, SALVO)
    fatos.notar_mudancas(lugar, [p])
    vistos = fatos.ler(lugar)
    conferir("plano visto pela primeira vez com tarefa concluída não ganha hora",
             [(x["tarefa"], x["estado"], x["quando"]) for x in vistos] == [("T-001", "concluida", ""),
                                                                           ("T-002", "pendente", "")], vistos)
    fatos.notar_mudancas(lugar, [p])
    conferir("sem mudança, nada se anota", fatos.ler(lugar) == vistos)
    p["tarefas"][1]["estado"] = "concluida"
    p["tarefas"].append(tarefa("T-004", "concluida"))
    salvar(lugar, p, DEPOIS)
    fatos.notar_mudancas(lugar, [p])
    novos = fatos.ler(lugar)[2:]
    conferir("tarefa que passa a concluída ganha a hora do arquivo do plano",
             [(x["tarefa"], x["estado"], x["quando"]) for x in novos[:1]] == [("T-002", "concluida", DEPOIS)], novos)
    conferir("tarefa que aparece já concluída num plano visto também não ganha hora",
             [(x["tarefa"], x["quando"]) for x in novos[1:]] == [("T-004", "")], novos)
    sumido = plano("sumido", [tarefa("T-009")])
    salvar(lugar, sumido, SALVO)
    fatos.notar_mudancas(lugar, [sumido])
    os.remove(os.path.join(lugar.principal, sumido["arquivo"]))
    sumido["tarefas"][0]["estado"] = "concluida"
    fatos.notar_mudancas(lugar, [sumido])
    ultimo = fatos.ler(lugar)[-1]
    conferir("sem o arquivo do plano, a mudança fica sem hora", (ultimo["tarefa"], ultimo["estado"], ultimo["quando"])
             == ("T-009", "concluida", ""), ultimo)

    # O que está andando: o agente
    lugar = novo("agente")
    p = plano("frete", [tarefa("T-001", escreve=["src/frete.py"]), tarefa("T-002", escreve=["src/tela/"])])
    salvar(lugar, p, SALVO)
    fatos.notar_mudancas(lugar, [p])
    fatos.anotar(lugar, "comeca", "T-001", agente="pleno", quando="2026-12-28T11:00:00-03:00")
    itens = fatos.agora([p], fatos.ler(lugar), [], MEIO_DIA)
    conferir("a tarefa entregue aparece no agora, com o agente, a hora e a pessoa", itens == [{
        "plano": "frete", "tarefa": "T-001", "frente": None, "quem": "Ana", "agente": "pleno",
        "desde": contrato.hora("2026-12-28T11:00:00-03:00"), "ultimo": contrato.hora("2026-12-28T11:00:00-03:00"),
        "semNoticia": False, "fonte": "agente"}], itens)
    conferir("o agora passa no contrato", no_retrato([p], itens) == [], no_retrato([p], itens)[:3])
    fatos.anotar(lugar, "comeca", "T-001", agente="mecanico", quando="2026-12-28T11:30:00-03:00")
    itens = fatos.agora([p], fatos.ler(lugar), [], MEIO_DIA)
    conferir("de dois começos sem fim, vale o último", [(i["agente"], i["desde"]) for i in itens] == [
        ("mecanico", contrato.hora("2026-12-28T11:30:00-03:00"))], itens)
    calados = [fatos.agora([p], fatos.ler(lugar), [], h)[0]["semNoticia"]
               for h in ("2026-12-28T13:30:00-03:00", "2026-12-28T13:31:00-03:00")]
    conferir("passadas 2 horas sem sinal, fica sem notícia", calados == [False, True], calados)
    p["tarefas"][0]["estado"] = "concluida"
    salvar(lugar, p, contrato.hora("2026-12-28T11:45:00-03:00"))
    conferir("a tarefa entregue some quando conclui", fatos.agora([p], fatos.ler(lugar), [], MEIO_DIA) == [])
    fatos.notar_mudancas(lugar, [p])
    p["tarefas"][0]["estado"] = "pendente"
    conferir("reaberta, o começo de antes não volta", fatos.agora([p], fatos.ler(lugar), [], MEIO_DIA) == [])
    p["tarefas"][1]["estado"] = "parada"
    fatos.anotar(lugar, "comeca", "T-002", quando="2026-12-28T11:50:00-03:00")
    conferir("a tarefa parada não está andando", fatos.agora([p], fatos.ler(lugar), [], MEIO_DIA) == [])
    p["tarefas"][1]["estado"] = "pendente"
    outro = plano("cupom", [tarefa("T-002")], estado="aprovado")
    velho = plano("busca", [tarefa("T-002")], estado="concluído")
    conferir("o começo sem o plano acha o único plano aberto com a tarefa",
             quais(fatos.agora([velho, p], fatos.ler(lugar), [], MEIO_DIA)) == [("frete", "T-002", "agente")])
    conferir("com a tarefa em dois planos abertos, não se adivinha",
             fatos.agora([p, outro], fatos.ler(lugar), [], MEIO_DIA) == [])
    fatos.anotar(lugar, "comeca", "T-002", plano="cupom", quando="2026-12-28T11:55:00-03:00")
    conferir("com o plano dito, é o dele",
             quais(fatos.agora([p, outro], fatos.ler(lugar), [], MEIO_DIA)) == [("cupom", "T-002", "agente")])

    # O que está andando: os arquivos
    time2 = plano("loja", [tarefa("T-010", "concluida", ["base.py"], frente=1),
                           tarefa("T-011", escreve=["src/a.py"], depende=["T-010"], frente=1),
                           tarefa("T-012", escreve=["src/tela", "src/a.py"], depende=["T-010"], frente=2),
                           tarefa("T-013", escreve=["src/b.py"], depende=["T-011"], frente=2)], nomes=("", "Beto"))
    itens = fatos.agora([time2], [], ["src/tela/lista.py", "src/b.py", "base.py"], MEIO_DIA)
    conferir("sem agente, a única tarefa pronta que tem o arquivo mudado aparece, pelos arquivos", itens == [{
        "plano": "loja", "tarefa": "T-012", "frente": 2, "quem": "Beto", "agente": "", "desde": "", "ultimo": "",
        "semNoticia": False, "fonte": "arquivos"}], itens)
    conferir("o que vem dos arquivos passa no contrato", no_retrato([time2], itens) == [],
             no_retrato([time2], itens)[:3])
    conferir("com duas candidatas pelos arquivos, não diz nenhuma",
             fatos.agora([time2], [], ["src/a.py"], MEIO_DIA) == [])
    conferir("arquivo de nome parecido não é o da tarefa",
             fatos.agora([time2], [], ["src/telas.py", "src/a.py.bak"], MEIO_DIA) == [])
    conferir("o plano que espera o sim não tem tarefa pelos arquivos",
             fatos.agora([dict(time2, estado="proposto")], [], ["src/tela/x.py"], MEIO_DIA) == [])
    comeco = [dict(zip(fatos.CAMPOS, ("comeca", MEIO_DIA, "", "T-011", "mecanico", "")))]
    itens = fatos.agora([time2], comeco, ["src/a.py"], MEIO_DIA)
    conferir("o arquivo da tarefa entregue não aponta outra", quais(itens) == [("loja", "T-011", "agente")], itens)
    conferir("sem o nome da pessoa, quem faz é a frente", [i["quem"] for i in itens] == ["Frente 1"], itens)
    itens = fatos.agora([time2], comeco, ["src/a.py", "src/tela/x.py"], MEIO_DIA)
    conferir("o entregue a um agente e o feito à mão aparecem juntos",
             quais(itens) == [("loja", "T-011", "agente"), ("loja", "T-012", "arquivos")], itens)

    # Duas pastas de trabalho, o mesmo registro e a tarefa em estados diferentes
    uma = novo("duas-pastas")
    outra = contrato.Lugar(os.path.join(raiz, "segunda"), gitdir=uma.gitdir, comum=uma.comum)
    feita, falta = plano("frete", [tarefa("T-001", "concluida")]), plano("frete", [tarefa("T-001")])
    salvar(uma, feita, "2026-12-28T10:00:00-03:00")
    salvar(outra, falta, "2026-12-28T09:00:00-03:00")
    contagem = []
    for _ in range(6):
        fatos.notar_mudancas(uma, [feita])
        fatos.notar_mudancas(outra, [falta])
        contagem.append(len(linhas(uma)))
    conferir("sem ninguém mexer, as duas pastas param de somar mudanças", contagem == [2, 3, 3, 3, 3, 3], contagem)
    salvar(outra, falta, "2026-12-28T11:00:00-03:00")
    fatos.notar_mudancas(uma, [feita])
    fatos.notar_mudancas(outra, [falta])
    conferir("a mudança de verdade continua a entrar", len(linhas(uma)) == 4 and datetime.fromisoformat(
             fatos.ler(uma)[-1]["quando"]) == datetime.fromisoformat("2026-12-28T11:00:00-03:00"), linhas(uma)[-2:])

    # Sem git, e com o registro que não se lê
    sem = contrato.Lugar(os.path.join(raiz, "sem-git"))
    fatos.notar_mudancas(sem, [p])
    conferir("sem git, nada se grava e nada lança", fatos.anotar(sem, "comeca", "T-001") is False
             and fatos.ler(sem) == [] and not os.path.exists(sem.raiz) and not os.path.exists("prumo"))
    ruim = novo("ilegivel")
    os.makedirs(ruim.fatos)
    fatos.notar_mudancas(ruim, [p])
    respostas = (fatos.ler(ruim), fatos.anotar(ruim, "comeca", "T-001"))
    retrato = contrato.vazio()
    retrato["limites"] = ruim.limites
    conferir("o registro que não se lê vira um limite, uma vez e sem caminho", respostas == ([], False)
             and len(ruim.limites) == 1 and raiz not in json.dumps(ruim.limites) and contrato.conferir(retrato) == [],
             ruim.limites)

print("painel-fatos: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
