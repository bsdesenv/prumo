#!/usr/bin/env python3
"""Harness da leitura do precos.json: aviso-contexto, medir-consumo e statusline leem a tabela do mesmo jeito.

Cada consumidor roda num processo novo, no layout instalado (.claude/, .claude/hooks/), e diz o que leu do
precos.json: arquivo valido, ausente, JSON quebrado, tipos errados, PRUMO_PRECOS com e sem. A saida de
cada caso e (modelos, gravacao), mais o stderr: so o medir-consumo avisa. Prova as duas pontas: a tabela
boa e lida, a ruim cai na tabela vazia com a gravacao padrao.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


PADRAO = [{}, {"5m": 1.25, "1h": 2.0}]
BOA = {"fonte": "t", "gravacao": {"5m": 1.5, "1h": 2.5}, "modelos": {"m": {"entrada": 1, "saida": 5, "leitura": 0.1}}}
LIDA = [BOA["modelos"], {"5m": 1.5, "1h": 2.5}]

TMP = tempfile.TemporaryDirectory()
RAIZ = os.path.join(TMP.name, ".claude")
os.makedirs(os.path.join(RAIZ, "hooks"))
for nome in os.listdir(os.path.join(KIT, "pecas", "claude")):
    if nome.endswith(".py") and not nome.endswith(".test.py"):
        shutil.copy(os.path.join(KIT, "pecas", "claude", nome), RAIZ)
shutil.copy(os.path.join(KIT, "pecas", "claude", "hooks", "aviso-contexto.py"), os.path.join(RAIZ, "hooks"))
AO_LADO = os.path.join(RAIZ, "precos.json")
FORA = os.path.join(TMP.name, "fora.json")

# O que cada consumidor expoe de uma leitura: pelo ambiente (no import) e pelo caminho (so quem recebe).
CARGA = ("import importlib.util, json, sys\n"
         "s = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
         "m = importlib.util.module_from_spec(s)\n"
         "try:\n"
         "    try:\n"
         "        s.loader.exec_module(m)\n"
         "    except SystemExit:\n"
         "        pass\n"  # o hook roda o main() no import e sai com 0: sem stdin, o main cai calado
         "    r = %s\n"
         "    print(json.dumps([r[0], r[1]]))\n"
         "except BaseException as e:\n"
         "    print('EXC ' + type(e).__name__)\n")
CONSUMIDORES = {
    "aviso-contexto": (os.path.join(RAIZ, "hooks", "aviso-contexto.py"),
                       {"ambiente": "(m.MODELOS, m.GRAVACAO)", "ambiente-funcao": "m.carregar_precos()"}),
    "medir-consumo": (os.path.join(RAIZ, "medir-consumo.py"),
                      {"ambiente": "(m.MODELOS, m.GRAVACAO)", "caminho": "m.carregar_precos(sys.argv[2])"}),
    "statusline": (os.path.join(RAIZ, "statusline.py"),
                   {"ambiente": "m.carregar_precos()", "caminho": "m.carregar_precos(sys.argv[2])"}),
}


def ler(consumidor, modo, caminho=None, env_extra=None):
    """(resultado, stderr): resultado e [modelos, gravacao] ou 'EXC <Classe>'."""
    arquivo, modos = CONSUMIDORES[consumidor]
    env = {k: v for k, v in os.environ.items() if k != "PRUMO_PRECOS"}
    env.update(env_extra or {})
    args = [sys.executable, "-c", CARGA % modos[modo], arquivo] + ([caminho] if modo == "caminho" else [])
    p = subprocess.run(args, capture_output=True, text=True, env=env, timeout=60, stdin=subprocess.DEVNULL)
    saida = p.stdout.strip()
    return (json.loads(saida) if saida.startswith("[") else saida), p.stderr.strip()


def escrever(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto if isinstance(texto, str) else json.dumps(texto))
    return caminho


def todas(nome, texto, esperado, avisa=True):
    """O mesmo precos.json, por todos os caminhos de leitura de todos os consumidores."""
    escrever(FORA, texto)
    for c, (_, modos) in CONSUMIDORES.items():
        for modo in modos:
            r, err = ler(c, modo, FORA, {"PRUMO_PRECOS": FORA})
            conferir(f"{nome} | {c} ({modo})", r == esperado(c, modo))
        if "caminho" in modos:
            _, err = ler(c, "caminho", FORA, {"PRUMO_PRECOS": FORA})
            quer_aviso = avisa and c == "medir-consumo"
            conferir(f"{nome} | {c}: stderr " + ("avisa o caminho" if quer_aviso else "calado"),
                     (FORA in err and "precos.json" in err) if quer_aviso else err == "")


def igual(valor):
    return lambda c, modo: valor


# arquivo valido; valores que a conta aceita como estao
todas("arquivo valido", BOA, igual(LIDA), avisa=False)
todas("gravacao inteira vira float", {"gravacao": {"5m": 2, "1h": 3}, "modelos": {}}, igual([{}, {"5m": 2.0, "1h": 3.0}]), avisa=False)
todas("gravacao em texto numerico", {"gravacao": {"5m": "1.5", "1h": "2"}, "modelos": {}}, igual([{}, {"5m": 1.5, "1h": 2.0}]), avisa=False)
todas("modelos vazio e valido", {"gravacao": {"5m": 1.5, "1h": 2.5}, "modelos": {}}, igual([{}, {"5m": 1.5, "1h": 2.5}]), avisa=False)

# invalido: tabela vazia e gravacao padrao
for nome, texto in (
        ("JSON quebrado", "{nao e json"),
        ("arquivo vazio", ""),
        ("raiz lista", "[1, 2]"),
        ("raiz numero", "7"),
        ("raiz null", "null"),
        ("raiz texto", '"abc"'),
        ("sem modelos", {"gravacao": {"5m": 1.5, "1h": 2.5}}),
        ("modelos lista", {"gravacao": {"5m": 1.5, "1h": 2.5}, "modelos": []}),
        ("modelos texto", {"gravacao": {"5m": 1.5, "1h": 2.5}, "modelos": "x"}),
        ("modelos null", {"gravacao": {"5m": 1.5, "1h": 2.5}, "modelos": None}),
        ("sem gravacao", {"modelos": {}}),
        ("gravacao null", {"modelos": {}, "gravacao": None}),
        ("gravacao lista", {"modelos": {}, "gravacao": [1, 2]}),
        ("gravacao texto", {"modelos": {}, "gravacao": "x"}),
        ("gravacao sem 1h", {"modelos": {}, "gravacao": {"5m": 1.5}}),
        ("gravacao 5m texto", {"modelos": {}, "gravacao": {"5m": "x", "1h": 2}}),
        ("gravacao 5m null", {"modelos": {}, "gravacao": {"5m": None, "1h": 2}}),
        ("gravacao 5m lista", {"modelos": {}, "gravacao": {"5m": [1], "1h": 2}})):
    todas(nome, texto, igual(PADRAO))

# bytes que nao sao UTF-8
with open(FORA, "wb") as f:
    f.write(b"\xff\xfe{")
for c, (_, modos) in CONSUMIDORES.items():
    for modo in modos:
        conferir(f"bytes invalidos | {c} ({modo})", ler(c, modo, FORA, {"PRUMO_PRECOS": FORA})[0] == PADRAO)

# Patologicas: antes, so o statusline (except Exception) caia no padrao. O aviso-contexto e o medidor pegavam
# so (OSError, ValueError, KeyError, TypeError): o OverflowError e o RecursionError derrubavam com traceback.
PATOLOGICAS = (
    ("gravacao inteira fora do float", '{"modelos": {}, "gravacao": {"5m": ' + "9" * 400 + ', "1h": 2}}'),
    ("JSON fundo demais", "[" * 200000 + "]" * 200000),
)
for nome, texto in PATOLOGICAS:
    todas(nome, texto, igual(PADRAO))

# O medidor inteiro e o precos_vencidos (a conferencia da tabela, chamada no main) com a tabela patologica:
# sem traceback, o aviso no stderr, e a conferencia sai como ausente. Antes, o precos_vencidos pegava so
# (OSError, ValueError, KeyError, TypeError) e o OverflowError do 400 digitos derrubava o medidor.
CHAMA_VENCIDOS = ("import importlib.util, json, sys\n"
                  "s = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
                  "m = importlib.util.module_from_spec(s)\n"
                  "s.loader.exec_module(m)\n"
                  "try:\n"
                  "    print(json.dumps(m.precos_vencidos(sys.argv[2])))\n"
                  "except BaseException as e:\n"
                  "    print('EXC ' + type(e).__name__)\n")


def medidor_inteiro(caminho):
    """(codigo, stderr) do medir-consumo.py no layout instalado, com a tabela apontada por PRUMO_PRECOS."""
    env = {k: v for k, v in os.environ.items() if k != "PRUMO_PRECOS"}
    env["PRUMO_PRECOS"] = caminho
    p = subprocess.run([sys.executable, os.path.join(RAIZ, "medir-consumo.py")], capture_output=True, text=True,
                       cwd=TMP.name, env=env, timeout=120, stdin=subprocess.DEVNULL)
    return p.returncode, p.stderr


def vencidos_de(caminho):
    """O precos_vencidos sobre a tabela apontada: o que a funcao devolve, ou 'EXC <Classe>'."""
    p = subprocess.run([sys.executable, "-c", CHAMA_VENCIDOS, os.path.join(RAIZ, "medir-consumo.py"), caminho],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                       env={k: v for k, v in os.environ.items() if k != "PRUMO_PRECOS"})
    saida = p.stdout.strip()
    return json.loads(saida) if saida.startswith("{") else saida


for nome, texto in PATOLOGICAS:
    caminho = escrever(FORA, texto)
    codigo, err = medidor_inteiro(caminho)
    conferir(f"{nome} | medir-consumo inteiro: sai sem traceback", codigo in (0, 3) and "Traceback" not in err)
    conferir(f"{nome} | medir-consumo inteiro: avisa a tabela no stderr", caminho in err)
    conferir(f"{nome} | precos_vencidos: nao levanta, da ausente", vencidos_de(caminho) == {"motivo": "ausente"})

# arquivo ausente: padrao, e o medidor diz qual caminho faltou
inexistente = os.path.join(TMP.name, "nao-existe.json")
for c, (_, modos) in CONSUMIDORES.items():
    for modo in modos:
        conferir(f"arquivo ausente | {c} ({modo})", ler(c, modo, inexistente, {"PRUMO_PRECOS": inexistente})[0] == PADRAO)
    if "caminho" in modos:
        err = ler(c, "caminho", inexistente)[1]
        conferir(f"arquivo ausente | {c}: stderr " + ("avisa o caminho" if c == "medir-consumo" else "calado"),
                 (inexistente in err) if c == "medir-consumo" else err == "")

# PRUMO_PRECOS: sem a variavel, vale o precos.json ao lado; com ela, a tabela apontada; vazia, o ao lado
escrever(AO_LADO, BOA)
outra = {"gravacao": {"5m": 7.0, "1h": 8.0}, "modelos": {"outro": {"entrada": 9, "saida": 9, "leitura": 9}}}
escrever(FORA, outra)
LIDA_OUTRA = [outra["modelos"], {"5m": 7.0, "1h": 8.0}]
for c, (_, modos) in CONSUMIDORES.items():
    r, err = ler(c, "ambiente")
    conferir(f"sem PRUMO_PRECOS | {c}: le o precos.json ao lado", r == LIDA)
    conferir(f"com PRUMO_PRECOS | {c}: le a tabela apontada", ler(c, "ambiente", env_extra={"PRUMO_PRECOS": FORA})[0] == LIDA_OUTRA)
    conferir(f"PRUMO_PRECOS vazia | {c}: le o precos.json ao lado", ler(c, "ambiente", env_extra={"PRUMO_PRECOS": ""})[0] == LIDA)
    conferir(f"PRUMO_PRECOS ausente do disco | {c}: tabela vazia, nao a do lado",
             ler(c, "ambiente", env_extra={"PRUMO_PRECOS": os.path.join(TMP.name, "nao-existe.json")})[0] == PADRAO)
    if "ambiente-funcao" in modos:
        conferir(f"com PRUMO_PRECOS | {c}: carregar_precos() sem argumento le a apontada",
                 ler(c, "ambiente-funcao", env_extra={"PRUMO_PRECOS": FORA})[0] == LIDA_OUTRA)
os.remove(AO_LADO)
for c in CONSUMIDORES:
    conferir(f"sem PRUMO_PRECOS e sem precos.json ao lado | {c}: tabela vazia", ler(c, "ambiente")[0] == PADRAO)

# O aviso-consumo carrega o medir-consumo pelo caminho do hook (.claude/hooks/..): a leitura da tabela
# tem de funcionar nesse caminho tambem.
escrever(AO_LADO, BOA)
carga = ("import importlib.util, json, os, sys\n"
         "caminho = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), '..', 'medir-consumo.py')\n"
         "s = importlib.util.spec_from_file_location('medir_consumo', caminho)\n"
         "m = importlib.util.module_from_spec(s)\n"
         "s.loader.exec_module(m)\n"
         "print(json.dumps([m.MODELOS, m.GRAVACAO]))\n")
shutil.copy(os.path.join(KIT, "pecas", "claude", "hooks", "aviso-consumo.py"), os.path.join(RAIZ, "hooks"))
p = subprocess.run([sys.executable, "-c", carga, os.path.join(RAIZ, "hooks", "aviso-consumo.py")],
                   capture_output=True, text=True, cwd=TMP.name,
                   env={k: v for k, v in os.environ.items() if k != "PRUMO_PRECOS"})
conferir("medir-consumo carregado pela pasta dos hooks le a tabela", p.stdout.strip() != "" and json.loads(p.stdout) == LIDA)

print(f"precos: {len(falhas)} falha(s)")
TMP.cleanup()
sys.exit(1 if falhas else 0)
