"""O consumo dos últimos 7 dias, por dia e nível de modelo, medido só quando a pessoa pede.

Quem mede é o medidor do pacote (pecas/claude/medir-consumo.py --por-dia), num processo à parte e com a pasta
principal do projeto como pasta. Guarda-se só número, dia e nível: nenhum texto das conversas sai dali.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta

from . import contrato
from .git import ambiente

CATALOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalogo.json")
PRAZO = 60
DIAS = 7
TAMANHO = 1 << 20
NIVEIS = ("leve", "medio", "forte")
PELO_NOME = (("haiku", "leve"), ("sonnet", "medio"), ("opus", "forte"), ("fable", "forte"))

MEDIR = "rode npx @bsdesenv/prumo painel consumo"
RELATORIO = "python3 .claude/medir-consumo.py --dias %d" % DIAS
LIGAR = ("O extra custo está desligado neste projeto: rode npx @bsdesenv/prumo instalar, ligue o custo e %s."
         % MEDIR)

# O que ficou de fora de uma medida. No arquivo vai só o código.
FALTAS = {
    "preco": "parte do gasto ficou de fora: há modelo sem preço em .claude/precos.json. O comando %s diz qual."
             % RELATORIO,
    "nivel": "parte do gasto ficou de fora: há modelo que não se sabe se é leve, médio ou forte",
    "data": "parte do gasto ficou de fora: há conversa gravada sem data",
}
# Há conversa e não há um gasto para mostrar: o que fazer, pelo que faltou.
SEM_GASTO = {
    "preco": "Falta o preço dos modelos: peça ao assistente para conferir o .claude/precos.json e %s." % MEDIR,
    "nivel": "Não se sabe o nível dos modelos usados: rode npx @bsdesenv/prumo instalar, escolha os modelos e %s."
             % MEDIR,
    "": "Há conversa, mas sem custo registrado. O comando %s mostra o que há." % RELATORIO,
}


def _dic(valor):
    return valor if isinstance(valor, dict) else {}


def _json(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return _dic(json.loads(f.read(TAMANHO)))
    except (OSError, ValueError, RecursionError):
        return {}


def _kit(lugar):
    return _json(os.path.join(lugar.principal, "spec", "_fontes", "kit.json"))


def _desligado(lugar):
    return _dic(_kit(lugar).get("opcionais")).get("custo") is False


def _limite(texto):
    return {"onde": "Consumo", "texto": texto}


def _vazio(como, *limites):
    return {"medidoEm": "", "unidade": "US$", "comoMedir": como, "dias": []}, [_limite(t) for t in limites]


def _niveis(lugar):
    """{(assistente, modelo): nível} do que o kit.json escolheu; o mesmo modelo em dois papéis fica no mais forte."""
    escolhidos = _dic(_kit(lugar).get("modelos"))
    achados = {}
    for assistente, papeis in _json(CATALOGO)["papeis"].items():
        for papel, nivel in sorted(papeis.items(), key=lambda p: NIVEIS.index(p[1])):
            modelo = _dic(escolhidos.get(assistente)).get(papel)
            if isinstance(modelo, str):
                # o OpenCode escreve provedor/modelo, e a conversa grava só o modelo
                achados[(assistente, modelo)] = achados[(assistente, modelo.split("/", 1)[-1])] = nivel
    return achados


def _nivel(assistente, modelo, niveis):
    if "claude" in modelo:
        for parte, nivel in PELO_NOME:
            if parte in modelo:
                return nivel
    return niveis.get((assistente, modelo))


def _somar(saida, niveis, hoje):
    """Do que o medidor devolveu: (os dias com gasto, o que ficou de fora, se houve conversa)."""
    desde, ate = (hoje - timedelta(days=DIAS - 1)).isoformat(), hoje.isoformat()
    sem_preco = set(saida["semPreco"])
    somas, faltas, conversa = {}, set(), False
    for linha in saida["custos"]:
        dia, modelo, custo = linha["dia"], linha["modelo"], linha["custo"]
        if dia and not desde <= dia <= ate:
            continue
        conversa = True
        nivel = _nivel(linha["assistente"], modelo, niveis)
        if not custo:
            if modelo in sem_preco:
                faltas.add("preco")
        elif not dia:
            faltas.add("data")
        elif not nivel:
            faltas.add("nivel")
        else:
            somas.setdefault(dia, dict.fromkeys(NIVEIS, 0.0))[nivel] += custo
    dias = [dict({n: round(v, 4) for n, v in soma.items()}, dia=dia) for dia, soma in sorted(somas.items())]
    return [d for d in dias if any(d[n] for n in NIVEIS)], sorted(faltas), conversa


def _guardar(lugar, medida):
    """Troca o consumo.json de uma vez; devolve os limites."""
    if not lugar.guarda:
        return [_limite("sem git no projeto, a medida não fica guardada")]
    try:
        os.makedirs(lugar.guarda, exist_ok=True)
        descritor, temporario = tempfile.mkstemp(dir=lugar.guarda, prefix="consumo.")
        try:
            with os.fdopen(descritor, "w", encoding="utf-8") as f:
                json.dump(medida, f)
            os.replace(temporario, os.path.join(lugar.guarda, "consumo.json"))
        finally:
            if os.path.exists(temporario):
                os.unlink(temporario)
    except OSError:
        return [_limite("não deu para guardar a medida")]
    return []


def medir(lugar, medidor):
    """Mede os últimos 7 dias, guarda e devolve (consumo, limites). Medida sem gasto não troca a guardada."""
    if _desligado(lugar):
        return _vazio(LIGAR)
    env = dict(ambiente(), PRUMO_PRECOS=os.path.join(lugar.principal, ".claude", "precos.json"))
    try:
        feito = subprocess.run(
            [sys.executable, "-I", os.path.abspath(medidor), "--por-dia", "--dias", str(DIAS)],
            cwd=lugar.principal, env=env, capture_output=True, timeout=PRAZO, check=True)
        dias, faltas, conversa = _somar(json.loads(feito.stdout), _niveis(lugar), date.today())
    except subprocess.TimeoutExpired:
        return _vazio("A medida não terminou em %d segundos. O comando %s faz a conta sem prazo." % (PRAZO, RELATORIO),
                      "a medida passou do prazo")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        return _vazio("A medida falhou. O comando %s mostra o motivo." % RELATORIO, "o medidor não terminou")
    if not dias:
        if not conversa:
            return _vazio("Não há conversa deste projeto nos últimos %d dias neste computador: use o assistente e %s."
                          % (DIAS, MEDIR))
        motivo = next((f for f in ("preco", "nivel") if f in faltas), "")
        return _vazio(SEM_GASTO[motivo], *[FALTAS[f] for f in faltas])
    medida = {"medidoEm": contrato.hora(time.time()), "unidade": "US$", "dias": dias}
    limites = [_limite(FALTAS[f]) for f in faltas] + _guardar(lugar, dict(medida, faltas=faltas))
    return dict(medida, comoMedir=""), limites


def guardado(lugar):
    """(consumo, limites) da última medida guardada; sem ela, vazio com o que fazer."""
    caminho = os.path.join(lugar.guarda, "consumo.json") if lugar.guarda else ""
    if not caminho or not os.path.lexists(caminho):
        return _vazio(LIGAR if _desligado(lugar) else "Ainda não há medida: %s." % MEDIR)
    lido = _json(caminho)
    retrato = contrato.vazio()
    try:
        consumo = {"medidoEm": lido["medidoEm"], "unidade": lido["unidade"], "comoMedir": "", "dias": lido["dias"]}
        limites = [_limite(FALTAS[f]) for f in lido["faltas"]]
        retrato["ambiente"]["consumo"] = consumo
        certo = (consumo["unidade"] == "US$" and consumo["medidoEm"] and consumo["dias"]
                 and not contrato.conferir(retrato)
                 and all(len(d["dia"]) == 10 and all(math.isfinite(d[n]) and d[n] >= 0 for n in NIVEIS)
                         for d in consumo["dias"]))
    except (KeyError, TypeError, ArithmeticError, RecursionError):
        certo = False
    if not certo:
        return _vazio("A medida guardada não se lê: %s de novo." % MEDIR, "a medida guardada está quebrada")
    return consumo, limites
