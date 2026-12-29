#!/usr/bin/env python3
"""Prova o consumo do painel: medir a pedido, somar por dia e nível de modelo, guardar e reler.

As conversas são de mentira, de três dias, nos dois assistentes, com HOME e preços numa pasta temporária: as de quem
roda o teste não se leem. Uso: python3 tests/painel-consumo.test.py
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, RAIZ)
sys.dont_write_bytecode = True
from instalador.painel import consumo, contrato  # noqa: E402

MEDIDOR = os.path.join(RAIZ, "pecas", "claude", "medir-consumo.py")
FALHAS = []
TOTAL = 0
TEXTO = "SEGREDO-DA-CONVERSA"


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


BASE = tempfile.TemporaryDirectory()
CAIXA = os.path.realpath(BASE.name)
# Um fuso fixo, a oeste de Greenwich: a madrugada de lá é o dia anterior aqui.
os.environ.update(TZ="<-03>3", HOME=os.path.join(CAIXA, "casa"), GIT_CONFIG_GLOBAL=os.path.join(CAIXA, "gitconfig"))
time.tzset()
HOJE = date.today()

PRECOS = {"gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {
    "claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2},
    "claude-sonnet-5-5": {"entrada": 2, "saida": 10, "leitura": 0.1},
    "claude-haiku-4-5": {"entrada": 1, "saida": 5, "leitura": 0.1}}}
KIT = {"opcionais": {"custo": True}, "modelos": {
    "opencode": {"pleno": "casa/deepseek-pro", "principal": "casa/deepseek-chat", "leve": "casa/deepseek-mini"}}}


def dia(atras):
    return (HOJE - timedelta(days=atras)).isoformat()


def fala(mid, modelo, saida, atras, hora="15:00:00"):
    o = {"type": "assistant", "timestamp": "%sT%sZ" % (dia(atras), hora), "message": {
        # um token de contexto: chamada sem contexto o medidor não conta
        "id": mid, "model": modelo, "usage": {"input_tokens": 1, "output_tokens": saida, "cache_read_input_tokens": 0,
                                               "cache_creation_input_tokens": 0},
        "content": [{"type": "text", "text": TEXTO}]}}
    return o


def sem_data(mid, modelo, saida):
    o = fala(mid, modelo, saida, 0)
    del o["timestamp"]
    return o


# (modelo, custo, dias atrás) das respostas do OpenCode
NO_OPENCODE = [("deepseek-chat", 0.25, 2), ("deepseek-pro", 0.5, 1), ("deepseek-chat", 0.05, 0)]
# US$ 1,00 de opus, 0,30 de sonnet e 0,10 de haiku. A primeira é da madrugada em Greenwich: aqui, o dia anterior. A de
# hoje vem em três linhas, como o Claude Code grava uma resposta: conta uma vez.
PRINCIPAL = [fala("a", "claude-opus-5-5", 50000, 1, "01:00:00"), fala("b", "claude-sonnet-5-5", 30000, 1),
             fala("c", "claude-opus-5-5", 50000, 0), fala("c", "claude-opus-5-5", 50000, 0),
             fala("c", "claude-opus-5-5", 50000, 0)]
SUBAGENTE = [fala("d", "claude-haiku-4-5-20251001", 20000, 2)]
ESPERADO = [{"dia": dia(2), "leve": 0.1, "medio": 0.25, "forte": 1.0},
            {"dia": dia(1), "leve": 0.0, "medio": 0.3, "forte": 0.5},
            {"dia": dia(0), "leve": 0.0, "medio": 0.05, "forte": 1.0}]


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


class Projeto:
    """Um projeto com as conversas dele na casa de mentira."""

    def __init__(self, nome, principal=PRINCIPAL, subagente=SUBAGENTE, opencode=NO_OPENCODE, kit=KIT, precos=PRECOS,
                 git=True):
        self.raiz = os.path.join(CAIXA, nome)
        os.makedirs(self.raiz)
        if kit is not None:
            escrever(os.path.join(self.raiz, "spec", "_fontes", "kit.json"), json.dumps(kit))
        if precos is not None:
            escrever(os.path.join(self.raiz, ".claude", "precos.json"), json.dumps(precos))
        if git:
            subprocess.run(["git", "init", "-q", self.raiz], check=True)
        comum = os.path.join(self.raiz, ".git") if git else ""
        self.lugar = contrato.Lugar(self.raiz, gitdir=comum, comum=comum)
        conversas = os.path.join(os.environ["HOME"], ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", self.raiz))
        for arquivo, linhas in (("s1.jsonl", principal), (os.path.join("s1", "subagents", "agent-1.jsonl"), subagente)):
            if linhas:
                escrever(os.path.join(conversas, arquivo), "".join(json.dumps(o) + "\n" for o in linhas))
        if opencode:
            self.banco(opencode)

    def banco(self, respostas):
        caminho = os.path.join(os.environ["HOME"], ".local", "share", "opencode", "opencode.db")
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        con = sqlite3.connect(caminho)
        con.executescript("""CREATE TABLE IF NOT EXISTS session (id TEXT, parent_id TEXT, directory TEXT);
            CREATE TABLE IF NOT EXISTS message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
            CREATE TABLE IF NOT EXISTS part (id TEXT, message_id TEXT, session_id TEXT, time_created INTEGER, data TEXT);
            """)
        con.execute("INSERT INTO session VALUES (?, NULL, ?)", (self.raiz, self.raiz))
        for i, (modelo, custo, atras) in enumerate(respostas):
            quando = datetime.fromisoformat(dia(atras) + "T12:00:00").timestamp()
            dados = {"role": "assistant", "agent": TEXTO, "modelID": modelo, "cost": custo,
                     "tokens": {"input": 100, "output": 10, "cache": {"read": 0, "write": 0}}}
            con.execute("INSERT INTO message VALUES (?, ?, ?, ?)",
                        ("%s-%d" % (self.raiz, i), self.raiz, int(quando * 1000), json.dumps(dados)))
        con.commit()
        con.close()

    def medir(self, medidor=MEDIDOR):
        return consumo.medir(self.lugar, medidor)

    @property
    def guardada(self):
        return os.path.join(self.lugar.guarda, "consumo.json")


def no_formato(medida):
    retrato = contrato.vazio()
    retrato["ambiente"]["consumo"], retrato["limites"] = medida
    return contrato.conferir(retrato)


def textos(medida):
    return " ".join(x["texto"] for x in medida[1])


def vazia(medida, *frases):
    c = medida[0]
    return (not c["dias"] and not c["medidoEm"] and all(f in c["comoMedir"] for f in frases)
            and not no_formato(medida))


# O ambiente de quem chama aponta outra tabela de preço: a que vale é a do projeto.
escrever(os.path.join(CAIXA, "outra.json"), json.dumps({"gravacao": {"5m": 9, "1h": 9}, "modelos": {
    m: {"entrada": 999, "saida": 999, "leitura": 999} for m in PRECOS["modelos"]}}))
os.environ["PRUMO_PRECOS"] = os.path.join(CAIXA, "outra.json")

p = Projeto("tres-dias")
antes = consumo.guardado(p.lugar)
conferir("sem medida guardada, diz como medir", vazia(antes, "painel consumo") and not antes[1], antes)
medida = p.medir()
conferir("três dias, somados por dia e nível de modelo", medida[0]["dias"] == ESPERADO, medida)
conferir("a medida tem a hora, a unidade, nada a fazer e nenhum limite",
         medida[0]["medidoEm"].startswith(dia(0) + "T") and medida[0]["unidade"] == "US$"
         and medida[0]["comoMedir"] == "" and medida[1] == [], medida)
conferir("a medida passa no contrato", not no_formato(medida), no_formato(medida))
relatorio = subprocess.run([sys.executable, MEDIDOR, "--dias", "7"], cwd=p.raiz, capture_output=True, text=True,
                           env=dict(os.environ, PRUMO_PRECOS=os.path.join(p.raiz, ".claude", "precos.json"))).stdout
totais = [float(v) for v in re.findall(r"custo equivalente: US\$ ([\d.]+)", relatorio)]
soma = sum(d[n] for d in medida[0]["dias"] for n in consumo.NIVEIS)
conferir("os dias somam o total do relatório dos dois assistentes",
         len(totais) == 2 and abs(sum(totais) - soma) < 0.001, (totais, soma))
conferir("o guardado é o que se mediu", consumo.guardado(p.lugar) == medida, consumo.guardado(p.lugar))
with open(p.guardada, encoding="utf-8") as f:
    arquivo = f.read()
conferir("no arquivo vão só a hora, a unidade, os dias e o que faltou: nada das conversas",
         set(json.loads(arquivo)) == {"medidoEm", "unidade", "dias", "faltas"} and TEXTO not in arquivo
         and "claude" not in arquivo and "deepseek" not in arquivo and CAIXA not in arquivo, arquivo)
conferir("não sobra arquivo temporário", os.listdir(p.lugar.guarda) == ["consumo.json"], os.listdir(p.lugar.guarda))

# Sem o extra, sem preço, sem conversa, fora do prazo: vazio, com o que fazer, e nunca zero
escrever(os.path.join(p.raiz, "spec", "_fontes", "kit.json"), json.dumps(dict(KIT, opcionais={"custo": False})))
desligado = p.medir()
conferir("sem o extra custo, não mede e diz como ligar", vazia(desligado, "desligado", "painel consumo"), desligado)
with open(p.guardada, encoding="utf-8") as f:
    conferir("a medida que não sai não troca a guardada", f.read() == arquivo)
q = Projeto("desligado", kit=dict(KIT, opcionais={"custo": False}))
conferir("sem o extra e sem medida, o guardado diz como ligar", vazia(consumo.guardado(q.lugar), "desligado"))

q = Projeto("sem-preco", opencode=[], precos=None)
sem = q.medir()
conferir("sem preço nenhum, vazio com o que fazer",
         vazia(sem, "preço", "painel consumo") and "preço" in textos(sem) and not os.path.exists(q.guardada), sem)

q = Projeto("preco-parcial", opencode=[],
            precos=dict(PRECOS, modelos={m: v for m, v in PRECOS["modelos"].items() if "sonnet" not in m}))
parcial = q.medir()
conferir("modelo sem preço fica fora, com o limite, e o dia só dele não vira zero",
         [d["dia"] for d in parcial[0]["dias"]] == [dia(2), dia(0)] and "sem preço" in textos(parcial)
         and len(parcial[1]) == 1, parcial)
conferir("o guardado traz o mesmo limite", consumo.guardado(q.lugar) == parcial, consumo.guardado(q.lugar))

q = Projeto("sem-conversa", principal=[], subagente=[], opencode=[])
nada = q.medir()
conferir("sem conversa, vazio com o que fazer",
         vazia(nada, "Não há conversa", "painel consumo") and not nada[1] and not os.path.exists(q.guardada), nada)

velhas = [fala("v", "claude-opus-5-5", 50000, 7), fala("w", "claude-opus-5-5", 50000, 30)]
q = Projeto("velhas", principal=velhas, subagente=[], opencode=[])
velha = q.medir()
conferir("o que tem mais de 7 dias não entra", vazia(velha, "Não há conversa"), velha)

q = Projeto("sem-custo", principal=[], subagente=[], opencode=[("deepseek-pro", 0, 0)])
zero = q.medir()
conferir("conversa sem custo registrado não vira zero", vazia(zero, "sem custo registrado"), zero)

q = Projeto("sem-nivel", principal=[], subagente=[], opencode=[("misterio", 0.4, 0), ("deepseek-pro", 0.1, 0)])
meio = q.medir()
conferir("modelo sem nível fica fora, com o limite",
         meio[0]["dias"] == [{"dia": dia(0), "leve": 0, "medio": 0, "forte": 0.1}] and "leve, médio ou forte" in textos(meio)
         and "misterio" not in textos(meio), meio)
q = Projeto("nenhum-nivel", principal=[], subagente=[], opencode=[("misterio", 0.4, 0)])
nenhum = q.medir()
conferir("só modelo sem nível, vazio com o que fazer", vazia(nenhum, "nível", "painel consumo"), nenhum)

q = Projeto("sem-data", principal=PRINCIPAL + [sem_data("z", "claude-opus-5-5", 50000)], subagente=[], opencode=[])
solta = q.medir()
conferir("conversa sem data vira limite, e não entra em dia nenhum",
         "sem data" in textos(solta) and sum(d["forte"] for d in solta[0]["dias"]) == 2, solta)


def falso(nome, codigo):
    caminho = os.path.join(CAIXA, "medidores", nome)
    escrever(caminho, codigo)
    return caminho


# o projeto está com o extra desligado desde o caso acima: religa
escrever(os.path.join(p.raiz, "spec", "_fontes", "kit.json"), json.dumps(KIT))
consumo.PRAZO = 1
inicio = time.time()
demora = p.medir(falso("demora.py", "import time\ntime.sleep(20)\n"))
conferir("passado o prazo, vazio com o que fazer",
         vazia(demora, "não terminou", "medir-consumo.py") and "prazo" in textos(demora) and time.time() - inicio < 10,
         demora)
consumo.PRAZO = 60
for nome, codigo in (("sai-1.py", "import sys\nsys.exit(1)\n"), ("lixo.py", "print('não é JSON')\n"),
                     ("outro.py", "print('{\"custos\": [1], \"semPreco\": []}')\n")):
    ruim = p.medir(falso(nome, codigo))
    conferir("medidor que falha (%s) vira limite e o que fazer" % nome,
             vazia(ruim, "falhou") and len(ruim[1]) == 1, ruim)
ausente = p.medir(os.path.join(CAIXA, "nao-existe.py"))
conferir("medidor que não existe vira limite", vazia(ausente, "falhou"), ausente)
p.medir(falso("nada.py", "print('{\"custos\": [], \"semPreco\": []}')\n"))
with open(p.guardada, encoding="utf-8") as f:
    depois = json.load(f)
conferir("medida sem gasto ou que falhou não troca a guardada", depois.get("dias") == ESPERADO, depois)

# D11: nem o que está na pasta do projeto, nem o PYTHONPATH de quem chama entram no processo
marca = os.path.join(CAIXA, "rodou")
for nome in ("json.py", "tabela_precos.py", "sqlite3.py"):
    escrever(os.path.join(p.raiz, nome), "open(%r, 'w').close()\n" % marca)
os.environ["PYTHONPATH"] = p.raiz
isolado = p.medir()
del os.environ["PYTHONPATH"]
conferir("nada da pasta do projeto é executado", not os.path.exists(marca) and isolado[0]["dias"], isolado)

q = Projeto("sem-git", opencode=[], git=False)
solto = q.medir()
conferir("sem git, mede e diz que não guardou",
         len(solto[0]["dias"]) == 3 and "não fica guardada" in textos(solto) and not no_formato(solto), solto)
conferir("sem git, o guardado diz como medir", vazia(consumo.guardado(q.lugar), "painel consumo"))

q = Projeto("sem-escrita", opencode=[])
escrever(os.path.join(q.raiz, ".git", "prumo"), "um arquivo onde iria a pasta")
preso = q.medir()
conferir("sem conseguir guardar, mede e diz", preso[0]["dias"] and "guardar" in textos(preso), preso)

# O guardado quebrado ou fora do formato é limite, não erro
boa = json.loads(arquivo)
primeiro = boa["dias"][0]
quebrados = {
    "não é JSON": "{",
    "não é objeto": "[1]",
    "vazio": "",
    "binário": "\udcff",
    "fundo demais": '{"dias": ' + "[" * 100000,
    "falta campo": json.dumps({k: v for k, v in boa.items() if k != "medidoEm"}),
    "hora trocada": json.dumps(dict(boa, medidoEm="ontem")),
    "sem hora": json.dumps(dict(boa, medidoEm="")),
    "outra unidade": json.dumps(dict(boa, unidade=CAIXA)),
    "dias não é lista": json.dumps(dict(boa, dias={})),
    "sem dia nenhum": json.dumps(dict(boa, dias=[])),
    "dia não é objeto": json.dumps(dict(boa, dias=[3])),
    "campo a mais": json.dumps(dict(boa, dias=[dict(primeiro, texto=TEXTO)])),
    "número trocado": json.dumps(dict(boa, dias=[dict(primeiro, leve="1")])),
    "não é número": json.dumps(dict(boa, dias=[dict(primeiro, leve=float("nan"))])),
    "número grande demais": json.dumps(dict(boa, dias=[dict(primeiro, leve=10 ** 400)])),
    "negativo": json.dumps(dict(boa, dias=[dict(primeiro, leve=-1)])),
    "dia com hora": json.dumps(dict(boa, dias=[dict(primeiro, dia=boa["medidoEm"])])),
    "falta desconhecida": json.dumps(dict(boa, faltas=["outra"])),
    "falta trocada": json.dumps(dict(boa, faltas=[[1]])),
}
for nome, texto in quebrados.items():
    with open(p.guardada, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(texto)
    try:
        lido = consumo.guardado(p.lugar)
    except Exception as erro:  # o caso é este: não pode lançar
        conferir("guardado quebrado: %s" % nome, False, repr(erro))
        continue
    conferir("guardado quebrado: %s" % nome,
             vazia(lido, "painel consumo") and "quebrada" in textos(lido) and CAIXA not in textos(lido), lido)
os.remove(p.guardada)
os.mkdir(p.guardada)
pasta = consumo.guardado(p.lugar)
conferir("uma pasta no lugar do guardado vira limite", vazia(pasta) and "quebrada" in textos(pasta), pasta)

BASE.cleanup()
print("%d de %d passaram" % (TOTAL - len(FALHAS), TOTAL))
sys.exit(1 if FALHAS else 0)
