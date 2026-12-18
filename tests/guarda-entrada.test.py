#!/usr/bin/env python3
"""Harness da entrada da guarda (guarda.py e adaptador.py): o JSON do hook, o --explicar, o --casos, o tempo e a sobra.

Roda a guarda como processo, do jeito que o hook e o dev rodam: `python3 -I -B guarda.py` com o JSON na entrada padrão, e
`--explicar` e `--casos` com e sem `-I`/`-B`. Confere que o JSON do Claude Code e o do plugin dão o mesmo veredito, que
o que não é Bash passa, que o JSON quebrado barra, que o "não li" que cita segredo barra, que o --explicar e o --casos
mostram o que a tarefa pede, que a mediana de 20 chamadas de cada comando de tempo fica abaixo de 60 ms, que o
`grep -r` pela entrada barra com .env e passa sem ele, e que rodar a guarda não deixa __pycache__. As pastas de prova
ficam em tempfile e saem no fim.

Uso:  python3 tests/guarda-entrada.test.py   (de qualquer diretório)
"""
import json
import glob
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
GUARDA = os.path.join(PACOTE, "guarda.py")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
TETO_MS = 60                                    # o teto de tempo do AC-2409; não se afrouxa
RAIZ = tempfile.mkdtemp(prefix="guarda-entrada-")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def pasta(nome, *arquivos):
    """Uma pasta de prova com os arquivos dados (nome relativo; termina em / é pasta)."""
    raiz = os.path.join(RAIZ, nome)
    os.makedirs(raiz, exist_ok=True)
    for a in arquivos:
        alvo = os.path.join(raiz, a)
        if a.endswith("/"):
            os.makedirs(alvo, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            open(alvo, "w").close()
    return raiz


def guarda(args, entrada=None, cwd=None, flags=("-I", "-B"), script=GUARDA):
    """Roda a guarda como processo: o `python3 <flags> guarda.py <args>`, com a entrada padrão dada."""
    return subprocess.run(["python3", *flags, script, *args], input=entrada, cwd=cwd, capture_output=True,
                          encoding="utf-8")


def hook_claude(comando, cwd):
    """O JSON que o Claude Code manda ao PreToolUse, com os campos que ele traz além dos da guarda."""
    return json.dumps({"session_id": "prova", "hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": comando}, "cwd": cwd})


def hook_plugin(comando, cwd):
    """O JSON que o plugin do OpenCode monta: a mesma forma, sem o resto do Claude Code."""
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": cwd})


def mediana_ms(entrada, cwd, n=20):
    """A mediana de n chamadas da guarda como processo, pela entrada padrão, em milissegundos; e os códigos de saída."""
    tempos, codigos = [], set()
    for _ in range(n):
        inicio = time.perf_counter()
        codigos.add(guarda([], entrada, cwd=cwd).returncode)
        tempos.append((time.perf_counter() - inicio) * 1000)
    return statistics.median(tempos), codigos


LIMPA = pasta("limpa", "README.md", ".env.example", "src/app.php", ".git/objects/ab/cd")
COM = pasta("com", ".env", "src/app.php")
ARQUIVO_CASOS = os.path.join(RAIZ, "casos.txt")

# ---- o JSON do hook: o do Claude Code e o do plugin dão o mesmo veredito
for comando, esperado in (("cat .env", 2), ("ls", 0)):
    claude = guarda([], hook_claude(comando, COM))
    plugin = guarda([], hook_plugin(comando, COM))
    conferir("o JSON do Claude Code e o do plugin dão o mesmo veredito (%d): %s" % (esperado, comando),
             claude.returncode == plugin.returncode == esperado)
barrado = guarda([], hook_claude("cat .env", COM))
conferir("o bloqueio sai na forma do safety-net.sh: cabeçalho, Motivo, Comando e a linha do usuário",
         barrado.stderr.startswith("safety-net: comando bloqueado\nMotivo: ") and "\nComando: cat .env\n" in barrado.stderr
         and "peca ao usuario para rodar manualmente" in barrado.stderr and barrado.stdout == "")
multilinha = guarda([], hook_claude("cat .env\necho oi", COM))
conferir("o bloqueio de comando com quebra de linha traz a linha do Write e do git commit -F",
         "git commit -F <arquivo>" in multilinha.stderr and multilinha.returncode == 2)
conferir("sem cwd no JSON, a pasta é a atual do processo: `cat .env` barra",
         guarda([], json.dumps({"tool_name": "Bash", "tool_input": {"command": "cat .env"}}), cwd=COM).returncode == 2)
for ferramenta, entrada in (("Write", {"file_path": ".env", "content": "A=1"}), ("Read", {"file_path": ".env"}),
                            ("Agent", {"prompt": "leia o .env"})):
    passa = guarda([], json.dumps({"tool_name": ferramenta, "tool_input": entrada, "cwd": COM}))
    conferir("ferramenta que não é Bash passa direto (%s)" % ferramenta, passa.returncode == 0 and passa.stderr == "")
conferir("Bash sem comando passa direto",
         guarda([], json.dumps({"tool_name": "Bash", "tool_input": {}, "cwd": COM})).returncode == 0)
quebrado = guarda([], "{isto nao e json")
conferir("JSON quebrado sai 2 com a linha de falha da guarda (JSONDecodeError)",
         quebrado.returncode == 2 and "safety-net: a guarda falhou (JSONDecodeError) e a chamada fica barrada" in quebrado.stderr)

# ---- o grep -r pela entrada, numa pasta pequena: barra com o .env e passa sem ele (não mede tempo)
r = guarda([], hook_claude("grep -r SENHA .", COM))
conferir("grep -r SENHA . pela entrada, com .env na pasta, barra: sai 2 e a mensagem sai na saída de erro",
         r.returncode == 2 and r.stderr.startswith("safety-net: comando bloqueado\n") and r.stdout == "")
r = guarda([], hook_claude("grep -r SENHA .", LIMPA))
conferir("grep -r SENHA . pela entrada, sem .env na pasta, passa: sai 0 e não diz nada", r.returncode == 0 and r.stderr == "")

# ---- AC-2403: o que a guarda não lê e cita segredo barra com "não li"; o que não cita, passa
for comando in ("cat .env $((", 'cat .en""v $((', "cat .e* $((", "cat '.env' $((", "grep '\\.env' x $(("):
    r = guarda([], hook_claude(comando, LIMPA))
    conferir("não li e cita segredo barra com o motivo `não li`: %s" % comando,
             r.returncode == 2 and "não li" in r.stderr)
for comando in ("echo oi $((", "cat README.md $((", "cat .env.example $(("):
    r = guarda([], hook_claude(comando, LIMPA))
    conferir("não li e não cita segredo passa, e a trava de hoje decide: %s" % comando, r.returncode == 0)

# ---- AC-2406: o --explicar
r = guarda(["--explicar", "cat .env"], cwd=COM)
conferir("--explicar de um comando que barra diz `barra:` com o motivo exato e `em vez disso:`",
         r.returncode == 0 and r.stdout.startswith("barra: cat abre o arquivo de segredo .env\n")
         and "\nem vez disso: " in r.stdout)
r = guarda(["--explicar", "ls"], cwd=COM)
conferir("--explicar de um comando que passa diz `passa` e sai 0", r.returncode == 0 and r.stdout == "passa\n")
conferir("--explicar com --pasta julga na pasta dada: a busca barra na pasta com .env e passa na limpa",
         "barra:" in guarda(["--explicar", "grep -r SENHA .", "--pasta", COM], cwd=LIMPA).stdout
         and guarda(["--explicar", "grep -r SENHA .", "--pasta", LIMPA], cwd=COM).stdout == "passa\n")
marca_pasta = pasta("explicar-sem-rodar")
r = guarda(["--explicar", "touch marca"], cwd=marca_pasta)
conferir("--explicar não roda o comando: `touch marca` passa e não cria a marca",
         r.stdout == "passa\n" and not os.path.exists(os.path.join(marca_pasta, "marca")))
r = guarda(["--explicar"])
conferir("argumento que falta sai 1 com o uso", r.returncode == 1 and "uso:" in r.stderr)

# ---- AC-2406: o --casos
with open(ARQUIVO_CASOS, "w", encoding="utf-8") as f:
    f.write("B cat .env\nP ls\n# comentário\n\nP grep -r SENHA .\n")
r = guarda(["--casos", ARQUIVO_CASOS, "--pasta", LIMPA])
conferir("--casos sem divergência sai 0 e não mostra nada", r.returncode == 0 and r.stdout == "")
with open(ARQUIVO_CASOS, "w", encoding="utf-8") as f:
    f.write("B cat .env\nP ls\nB ls\n")
r = guarda(["--casos", ARQUIVO_CASOS, "--pasta", LIMPA])
linhas = r.stdout.splitlines()
conferir("--casos com uma divergência mostra só ela e sai 1",
         r.returncode == 1 and len(linhas) == 1 and linhas[0] == "%s:3 esperado B, deu passa: ls" % ARQUIVO_CASOS)
with open(ARQUIVO_CASOS, "w", encoding="utf-8") as f:
    f.write("P cat .env\n")
r = guarda(["--casos", ARQUIVO_CASOS, "--pasta", LIMPA])
linhas = r.stdout.splitlines()
conferir("--casos de um P que barra mostra a divergência e sai 1",
         r.returncode == 1 and len(linhas) == 1
         and linhas[0] == "%s:1 esperado P, deu cat abre o arquivo de segredo .env: cat .env" % ARQUIVO_CASOS)
for arquivo in sorted(glob.glob(os.path.join(CASOS, "*.txt"))):
    r = guarda(["--casos", arquivo, "--pasta", LIMPA])
    conferir("--casos sobre %s, com pasta limpa, sai 0 sem divergência" % os.path.basename(arquivo),
             r.returncode == 0 and r.stdout == "")
r = guarda(["--casos", os.path.join(RAIZ, "nao-existe.txt")])
conferir("--casos de arquivo que não existe sai 1 com a mensagem", r.returncode == 1 and r.stderr != "")

# ---- AC-2409: o tempo, como processo pela entrada padrão, 20 vezes
TEMPOS = {}
for comando in ("npm test", "git status && git log -3", "docker compose exec app test -f .env"):
    mediana, codigos = mediana_ms(hook_claude(comando, LIMPA), LIMPA)
    TEMPOS[comando] = mediana
    conferir("mediana de 20 chamadas abaixo de %d ms, passa (%s): %.1f ms" % (TETO_MS, comando, mediana),
             mediana < TETO_MS and codigos == {0})

for nome, valor in TEMPOS.items():
    print("  mediana %-40s %.1f ms" % (nome, valor))

# ---- AC-2413: rodar a guarda não deixa sobra
COPIA = os.path.join(RAIZ, "copia", "guarda")
shutil.copytree(PACOTE, COPIA, ignore=shutil.ignore_patterns("__pycache__"))
r = guarda([], hook_claude("ls", LIMPA), flags=("-I", "-B"), script=os.path.join(COPIA, "guarda.py"))
conferir("a cópia da guarda roda pela trava (-I -B) e acha os módulos: `ls` passa", r.returncode == 0)
r = subprocess.run(["python3", os.path.join(COPIA, "guarda.py"), "--explicar", "ls"], capture_output=True,
                   encoding="utf-8")
conferir("a cópia roda à mão, sem -B nem -I: `--explicar 'ls'` diz passa", r.returncode == 0 and r.stdout == "passa\n")
sobra = [os.path.join(r_, n) for r_, ds, fs in os.walk(os.path.join(RAIZ, "copia"))
         for n in ds + fs if n == "__pycache__" or n.endswith(".pyc")]
conferir("nenhuma __pycache__ nem .pyc aparece na pasta da guarda, pela trava nem à mão (%s)" % sobra, not sobra)

shutil.rmtree(RAIZ, ignore_errors=True)
falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-entrada: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
