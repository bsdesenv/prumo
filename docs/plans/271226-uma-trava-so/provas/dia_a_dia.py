#!/usr/bin/env python3
"""Compara duas travas nos comandos que o assistente já rodou de verdade neste computador.

    dia_a_dia.py montar <kit> <projeto>                                      cria um projeto com a trava desse kit
    dia_a_dia.py julgar <projeto> <kit> <transcrições> <saída> [n] [trava]   julga n comandos (12000) das transcrições
    dia_a_dia.py comparar <saída antiga> <saída nova>                        conta as diferenças e lista o que só a nova barra
    dia_a_dia.py tempo <projeto antigo> <projeto novo>                       20 pares por tipo de chamada

`<transcrições>` é a pasta das conversas do Claude Code sobre o kit (~/.claude/projects/<slug>). Os comandos entram como
texto, e nenhum é executado. A saída tem comandos do seu computador: ela fica fora do repositório. `[trava]` é a safety-net.sh,
se nada for dito; com trava-escrita.py ou trava-frente.py, cada comando vai como se um executor o rodasse.
"""
import glob
import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

CHAMADAS = {"ls": ("Bash", {"command": "ls -la"}), "grep -rn": ("Bash", {"command": "grep -rn TODO pecas/spec"}),
            "git status": ("Bash", {"command": "git status --short && git log --oneline -5"}),
            "git commit": ("Bash", {"command": "git add a.md && git commit -m 'docs: ajuste'"}),
            "Read": ("Read", {"file_path": "README.md"}),
            "Edit": ("Edit", {"file_path": "README.md", "old_string": "a", "new_string": "b"})}


def montar(kit, projeto):
    """Um clone do kit com a trava dele instalada em .claude/. As peças saem do clone: o que sobrou na pasta do kit não entra.
    O registro que a trava gravava até a 1.8.0 ainda está em projeto antigo, e a busca que passa por ele barra nas duas."""
    subprocess.run(["git", "clone", "-q", kit, projeto], check=True)
    subprocess.run(["git", "-C", projeto, "config", "core.hooksPath", ".githooks"], check=True)
    pecas = os.path.join(projeto, "pecas/claude")
    shutil.copytree(os.path.join(pecas, "hooks"), os.path.join(projeto, ".claude/hooks"))
    for nome in ("settings.json", "guarda.json"):
        shutil.copy(os.path.join(pecas, nome), os.path.join(projeto, ".claude"))
    with open(os.path.join(projeto, ".claude/hooks/safety-net.log"), "w", encoding="utf-8") as f:
        f.write("registro\n")


def ambiente(casa, projeto):
    """O ambiente de uma chamada, sem a pasta nem a configuração do git de quem mede."""
    return {"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "HOME": casa, "GIT_CONFIG_GLOBAL": os.devnull,
            "CLAUDE_PROJECT_DIR": projeto}


def chamar(projeto, casa, ferramenta, entrada, pasta, trava="safety-net.sh"):
    pedido, programa = {"tool_name": ferramenta, "tool_input": entrada, "cwd": pasta}, "bash"
    if trava.endswith(".py"):
        pedido, programa = dict(pedido, agent_id="a1", agent_type="pleno"), sys.executable
    inicio = time.perf_counter()
    r = subprocess.run([programa, os.path.join(projeto, ".claude/hooks", trava)], input=json.dumps(pedido), capture_output=True,
                       encoding="utf-8", errors="replace", cwd=projeto, env=ambiente(casa, projeto))
    motivo = next((x[7:].strip() for x in r.stderr.splitlines() if x.startswith("Motivo:")), r.stderr[:120])
    return r.returncode, motivo, (time.perf_counter() - inicio) * 1000


def comandos(transcricoes, kit):
    """(comando, pasta) de cada Bash do assistente dentro do kit, sem repetir."""
    vistos = {}
    for arquivo in sorted(glob.glob(os.path.join(transcricoes, "**", "*.jsonl"), recursive=True)):
        with open(arquivo, encoding="utf-8", errors="replace") as f:
            for linha in f:
                try:
                    fala = json.loads(linha)
                    pasta = fala.get("cwd") or kit
                    blocos = fala["message"]["content"] if fala.get("type") == "assistant" else []
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                if not (pasta + "/").startswith(kit + "/") or not isinstance(blocos, list):
                    continue
                for b in blocos:
                    if isinstance(b, dict) and b.get("name") == "Bash" and isinstance(b.get("input", {}).get("command"), str):
                        vistos[b["input"]["command"], pasta] = True
    return list(vistos)


def julgar(projeto, kit, transcricoes, saida, n="12000", trava="safety-net.sh"):
    projeto, kit = os.path.abspath(projeto), os.path.abspath(kit)
    todos = comandos(transcricoes, kit)
    amostra = random.Random(271226).sample(todos, min(int(n), len(todos)))
    casa = tempfile.mkdtemp()

    def um(item):
        comando, pasta = (x.replace(kit, projeto) for x in item)
        return chamar(projeto, casa, "Bash", {"command": comando}, pasta if os.path.isdir(pasta) else projeto, trava)[:2]

    with ThreadPoolExecutor(max(2, (os.cpu_count() or 2) // 2)) as fila:
        vereditos = list(fila.map(um, amostra))
    with open(saida, "w", encoding="utf-8") as f:
        for (comando, pasta), (codigo, motivo) in zip(amostra, vereditos):
            f.write(json.dumps([comando, pasta, codigo, motivo.replace(projeto, "<projeto>")]) + "\n")
    shutil.rmtree(casa)
    print("%d comandos de %d, %d barrados" % (len(amostra), len(todos), sum(c == 2 for c, _ in vereditos)))


def comparar(antiga, nova):
    lidas = []
    for caminho in (antiga, nova):
        with open(caminho, encoding="utf-8") as f:
            lidas.append({tuple(x[:2]): x[2:] for x in map(json.loads, f)})
    a, b = lidas
    iguais = [k for k in a if k in b]
    so_a = [k for k in iguais if a[k][0] == 2 and b[k][0] != 2]
    so_b = [k for k in iguais if b[k][0] == 2 and a[k][0] != 2]
    print("em comum %d; as duas barram %d; só a antiga %d; só a nova %d" % (
        len(iguais), sum(a[k][0] == b[k][0] == 2 for k in iguais), len(so_a), len(so_b)))
    for k in so_b:
        print("  só a nova: %s\n      %s" % (k[0][:150].replace("\n", "\\n"), b[k][1][:150]))


def tempo(antigo, novo):
    casa = tempfile.mkdtemp()
    projetos = [os.path.abspath(p) for p in (antigo, novo)]
    for nome, (ferramenta, entrada) in CHAMADAS.items():
        medidas = [[], []]
        for _ in range(20):
            for lado, projeto in enumerate(projetos):
                medidas[lado].append(chamar(projeto, casa, ferramenta, entrada, projeto)[2])
        print("%-12s antiga %4.0f ms   nova %4.0f ms" % (nome, *map(statistics.median, medidas)))
    shutil.rmtree(casa)


if __name__ == "__main__":
    modos = {"montar": montar, "julgar": julgar, "comparar": comparar, "tempo": tempo}
    if len(sys.argv) < 4 or sys.argv[1] not in modos:
        sys.exit(__doc__)
    modos[sys.argv[1]](*sys.argv[2:])
