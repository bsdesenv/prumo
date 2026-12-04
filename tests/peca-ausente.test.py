#!/usr/bin/env python3
"""Prova do ComandoConfere: o comando de hook do modelo (pecas/claude/settings.json) confere a peca antes de rodar.

Com a peca presente, cada comando devolve o codigo dela (a trava passa o 2 e o 1, e a saida passa junto).
Com a peca ausente, o aviso e o statusLine saem com 0, e a trava sai com 2 e diz o que instalar.
O conferidor roda tambem sobre comandos mutados (sem a conferencia, com `&&` e `|| exit 0`): tem de falhar.
O modelo real e lido; SETTINGS_JSON aponta para outra copia, e assim a mutacao roda sem tocar no real.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMINHO = os.environ.get("SETTINGS_JSON", os.path.join(AQUI, "pecas", "claude", "settings.json"))
CITA = re.compile(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"')
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def comandos_do(modelo):
    """[(rotulo, comando, trava)]: o statusLine e cada hook; trava e o onFailure block do modelo."""
    saida = [("statusLine", modelo["statusLine"]["command"], False)]
    for evento, grupos in modelo["hooks"].items():
        for g in grupos:
            for h in g["hooks"]:
                saida.append((evento, h["command"], h.get("onFailure") == "block"))
    return saida


def rodar(shell, comando, projeto):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": projeto}
    return subprocess.run([shell, "-c", comando], input="{}", capture_output=True, text=True, env=env,
                          cwd=projeto, timeout=60)


def projeto_com(tmp, rel, codigo):
    """Um projeto (com espaco no nome) cuja peca rel sai com o codigo e escreve 'ola' na saida."""
    raiz = tempfile.mkdtemp(prefix="com espaco ", dir=tmp)
    destino = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(destino))
    corpo = ("import sys\nprint('ola')\nsys.exit(%d)\n" if rel.endswith(".py") else "#!/bin/sh\necho ola\nexit %d\n") % codigo
    with open(destino, "w", encoding="utf-8") as f:
        f.write(corpo)
    os.chmod(destino, os.stat(destino).st_mode | stat.S_IXUSR)
    return raiz


def provar(comandos, shells, tmp):
    """As falhas de cada comando contra o contrato: lista de textos, vazia se tudo cumpre."""
    ruins = []
    vazio = tempfile.mkdtemp(prefix="sem peca ", dir=tmp)
    for rotulo, cmd, trava in comandos:
        citadas = CITA.findall(cmd)
        if not citadas or len(set(citadas)) != 1 or not cmd.startswith("[ -f "):
            ruins.append(f"{rotulo}: nao confere a peca antes de rodar: {cmd[:80]}")
            continue
        rel = citadas[0]
        for sh in shells:
            p = rodar(sh, cmd, vazio)
            esperado = 2 if trava else 0
            if p.returncode != esperado:
                ruins.append(f"{rotulo} {rel} ({sh}), peca ausente: saiu com {p.returncode}, esperado {esperado}")
            if trava and not ("instalar" in p.stderr and rel in p.stderr):
                ruins.append(f"{rotulo} {rel} ({sh}), peca ausente: a trava nao diz o que instalar: {p.stderr[:80]!r}")
            if trava and "settings.json" in p.stderr:
                ruins.append(f"{rotulo} {rel} ({sh}), peca ausente: a trava manda mexer no settings.json: {p.stderr[:80]!r}")
            if not trava and (p.stdout or p.stderr):
                ruins.append(f"{rotulo} {rel} ({sh}), peca ausente: o aviso falou: {(p.stdout + p.stderr)[:80]!r}")
            for codigo in (0, 1, 2):
                p = rodar(sh, cmd, projeto_com(tmp, rel, codigo))
                if p.returncode != codigo:
                    ruins.append(f"{rotulo} {rel} ({sh}), peca presente: saiu com {p.returncode}, esperado {codigo}")
                if p.stdout.strip() != "ola":
                    ruins.append(f"{rotulo} {rel} ({sh}), peca presente: a saida da peca nao passou: {p.stdout!r}")
    return ruins


def sem_conferencia(cmd):
    return cmd.rpartition("; ")[2]


def com_e_e_ou(cmd):
    """A forma que abre a trava: [ -f p ] && peca || exit 0 (o 2 da peca vira 0)."""
    return "[ -f %s ] && %s || exit 0" % (CITA.search(cmd).group(0), cmd.rpartition("; ")[2])


with open(CAMINHO, encoding="utf-8") as f:
    modelo = json.load(f)
comandos = comandos_do(modelo)
shells = [s for s in ("sh", "bash", "zsh") if shutil.which(s)]

conferir("o modelo tem o statusLine, travas e avisos para provar",
         len(comandos) >= 10 and any(t for _, _, t in comandos) and any(not t for _, _, t in comandos))

with tempfile.TemporaryDirectory() as tmp:
    ruins = provar(comandos, shells, tmp)
    conferir("cada comando confere a peca: presente devolve o codigo dela, ausente sai 0 (aviso) ou 2 (trava)"
             + (f" ({ruins[:3]})" if ruins else ""), not ruins)

    for nome, mutar in (("tira a conferencia", sem_conferencia), ("troca por && e || exit 0", com_e_e_ou)):
        mutados = [(r, mutar(c), t) for r, c, t in comandos]
        conferir(f"o mutante que {nome} faz o teste falhar", bool(provar(mutados, shells, tmp)))
    so_trava = [(r, com_e_e_ou(c) if t else c, t) for r, c, t in comandos]
    conferir("o mutante que troca so a trava por && e || exit 0 faz o teste falhar (o 2 vira 0)",
             any("peca ausente: saiu com 0, esperado 2" in x for x in provar(so_trava, ["sh"], tmp)))

print(f"peca-ausente: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
