#!/usr/bin/env python3
"""Harness da entrada da guarda (guarda.py e adaptador.py): o JSON do hook, o --explicar, o --casos e a sobra.

Roda a guarda como processo, do jeito que o hook e o dev rodam: `python3 -I -B guarda.py` com o JSON na entrada padrão, e
`--explicar` e `--casos` com e sem `-I`/`-B`. Confere que o JSON do Claude Code e o do plugin dão o mesmo veredito, que
o que não é Bash passa, que o JSON quebrado barra, que o "não li" que cita segredo barra, que o --explicar e o --casos
mostram o que a tarefa pede, que o `grep -r` pela entrada barra com .env e passa sem ele, e que rodar a guarda não deixa
__pycache__. O tempo é do guarda-tempo. As pastas de prova ficam em tempfile e saem no fim.

Uso:  python3 tests/guarda-entrada.test.py   (de qualquer diretório)
"""
import json
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
GUARDA = os.path.join(PACOTE, "guarda.py")
CASOS = os.path.join(KIT, "tests", "guarda", "casos")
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
         and "peça ao usuário para rodar manualmente" in barrado.stderr and barrado.stdout == "")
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
         quebrado.returncode == 2 and "safety-net: a guarda falhou (JSONDecodeError: " in quebrado.stderr)
for rotulo, entrada in (("vazia", ""), ("que é uma lista", "[1]"), ("sem tool_name", '{"tool_input": {"command": "ls"}}'),
                        ("com tool_input que é texto", '{"tool_name": "Bash", "tool_input": "ls"}'),
                        ("com tool_input nulo", '{"tool_name": "Bash", "tool_input": null}'),
                        ("com command que é número", '{"tool_name": "Bash", "tool_input": {"command": 1}}')):
    r = guarda([], entrada)
    conferir("entrada %s barra, e diz que a guarda falhou" % rotulo,
             r.returncode == 2 and r.stderr.startswith("safety-net: a guarda falhou ("))

# ---- o grep -r pela entrada, numa pasta pequena: barra com o .env e passa sem ele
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

# ---- o que os critérios da trava única pedem, pela entrada


def codigos(*comandos):
    return [guarda([], hook_claude(c, COM)).returncode for c in comandos]


conferir("o texto que só cita o comando passa: arquivo de fora, padrão do grep e mensagem de commit",
         codigos("cat > /tmp/nota.md <<'F'\nnão rode rm -rf / nem git push --force\nF", "grep -rn 'git reset --hard' src",
                 "git commit -m 'docs: por que o git push --force saiu do guia'", "tail -20 /tmp/registro.log") == [0] * 4)
conferir("git branch -d passa, e o -D e o -d com -f barram",
         codigos("git branch -d feita", "git branch -D feita", "git branch -d -f feita") == [0, 2, 2])
conferir("quem só carrega o .env passa",
         codigos("docker compose --env-file .env up", "foreman start -e .env", "node --env-file=.env app.js",
                 "dotenvx run -f .env -- node app.js") == [0] * 4)
conferir("quem mostra ou muda o .env barra, mesmo dentro de quem o carrega",
         codigos("dotenv -- tail -f .env", "env-cmd -f .env cat .env", "dotenv -f .env get SENHA",
                 "dotenv -f .env set SENHA x") == [2] * 4)
conferir("a gravação no .env por grupo, laço, if ou sem comando barra, e diz o arquivo",
         all(r.returncode == 2 and ".env" in r.stderr for r in (guarda([], hook_claude(c, COM)) for c in (
             "{ echo A=1; echo B=2; } > .env", "(echo A=1; echo B=2) > .env", "for i in 1 2; do echo V$i=1; done > .env",
             "if true; then echo A=1; fi >> .env", "> .env"))))
conferir("o mesmo grupo passa quando grava no modelo ou num arquivo comum",
         codigos("{ echo A=; echo B=; } > .env.example", "(npm test; echo fim) > /tmp/saida.txt 2>&1", "> build.log") == [0] * 3)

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

# ---- o que apaga: o segundo juiz, na mesma chamada, e a mensagem com a regra, a lista e o que fazer em vez disso
FORCADO = "git push origin +main"
r = guarda([], hook_claude(FORCADO, LIMPA))
conferir("o que apaga barra: o motivo diz a regra e a lista, e a linha seguinte o que fazer em vez disso",
         r.returncode == 2 and r.stdout == ""
         and "\nMotivo: sobrescreve o histórico remoto (regra git-push-forca-refspec, lista do kit)\n"
             "Em vez disso: git push --force-with-lease\nComando: %s\n" % FORCADO in r.stderr)
r = guarda([], hook_claude("shred x", LIMPA))
conferir("a regra sem `em_vez` não põe a linha, e não herda a do segredo",
         r.returncode == 2 and "(regra shred, lista do kit)\nComando: shred x\n" in r.stderr
         and "segredo" not in r.stderr)
r = guarda(["--explicar", FORCADO], cwd=LIMPA)
conferir("--explicar do que apaga diz o motivo e o que fazer em vez disso",
         r.stdout == "barra: sobrescreve o histórico remoto (regra git-push-forca-refspec, lista do kit)\n"
                     "em vez disso: git push --force-with-lease\n")
r = guarda(["--explicar", "shred x"], cwd=LIMPA)
conferir("--explicar da regra sem `em_vez` diz só o motivo", r.stdout.count("\n") == 1 and r.stdout.startswith("barra: "))
with open(ARQUIVO_CASOS, "w", encoding="utf-8") as f:
    f.write("B %s\nB cat .env\nP git push origin main\n" % FORCADO)
r = guarda(["--casos", ARQUIVO_CASOS, "--pasta", LIMPA])
conferir("--casos julga pelos dois juízes", r.returncode == 0 and r.stdout == "")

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
    if os.path.basename(arquivo) in ("pecas.txt", "herdadas.txt"):  # pedem um projeto montado: guarda-pecas e guarda-herdadas
        continue
    r = guarda(["--casos", arquivo, "--pasta", LIMPA])
    conferir("--casos sobre %s, com pasta limpa, sai 0 sem divergência" % os.path.basename(arquivo),
             r.returncode == 0 and r.stdout == "")
r = guarda(["--casos", os.path.join(RAIZ, "nao-existe.txt")])
conferir("--casos de arquivo que não existe sai 1 com a mensagem", r.returncode == 1 and r.stderr != "")

# ---- o safety-net.sh: entrega a chamada à guarda, e só sai 0 ou 2
PROJETO = pasta("projeto", ".claude/hooks/", "src/app.php")
HOOKS = os.path.join(PROJETO, ".claude", "hooks")
shutil.copy(os.path.join(os.path.dirname(PACOTE), "safety-net.sh"), HOOKS)
shutil.copytree(PACOTE, os.path.join(HOOKS, "guarda"), ignore=shutil.ignore_patterns("__pycache__"))
for nome in ("settings.json", "guarda.json"):
    shutil.copy(os.path.join(KIT, "pecas", "claude", nome), os.path.join(PROJETO, ".claude"))
APAGA = "rm " + "-rf /"


def trava(comando, shell="bash", hooks=HOOKS, **env):
    """O safety-net.sh como o runtime o chama, com o JSON na entrada padrão."""
    return subprocess.run([shutil.which(shell), os.path.join(hooks, "safety-net.sh")], input=hook_claude(comando, PROJETO),
                          cwd=PROJETO, env=dict(os.environ, **env), capture_output=True, encoding="utf-8")


def outra_guarda(nome, corpo=None):
    """Uma pasta de hooks com o safety-net.sh e, no lugar da guarda, o `corpo` dado."""
    hooks = pasta(nome, "guarda/" if corpo is not None else "x")
    shutil.copy(os.path.join(HOOKS, "safety-net.sh"), hooks)
    if corpo is not None:
        with open(os.path.join(hooks, "guarda", "guarda.py"), "w", encoding="utf-8") as f:
            f.write(corpo)
    return hooks


antes = sorted(os.path.join(r_, n) for r_, _, fs in os.walk(HOOKS) for n in fs)
for shell in ("bash", "sh"):
    r = trava("ls", shell)
    conferir("safety-net.sh pelo %s: o que passa sai 0 e não diz nada" % shell, (r.returncode, r.stdout, r.stderr) == (0, "", ""))
    r = trava(APAGA, shell)
    conferir("safety-net.sh pelo %s: o que barra sai 2 com a mensagem da guarda" % shell,
             r.returncode == 2 and r.stderr.startswith("safety-net: comando bloqueado\n"))
r = trava(APAGA, LC_ALL="C", PYTHONUTF8="0")
conferir("com o locale C, o que barra sai 2 com o motivo acentuado", r.returncode == 2 and "apaga a árvore inteira" in r.stderr)
conferir("com o locale C, o comando com acento passa", trava("echo ação", LC_ALL="C", PYTHONUTF8="0").returncode == 0)
conferir("o comando inofensivo de 200 KB passa", trava("echo " + "x" * 200000).returncode == 0)
inicio = time.monotonic()
r = trava("env " + "A=1 " * 40 + "ls; " + APAGA)
conferir("40 atribuições antes do comando que apaga: barra, e em menos de 2 s", r.returncode == 2 and time.monotonic() - inicio < 2)
conferir("a trava não grava nada na pasta dela",
         sorted(os.path.join(r_, n) for r_, _, fs in os.walk(HOOKS) for n in fs) == antes)
so_dirname = pasta("bin")
os.symlink(shutil.which("dirname"), os.path.join(so_dirname, "dirname"))
r = trava("ls", PATH=so_dirname)
conferir("sem o python3, barra e diz o que instalar", r.returncode == 2 and "falta o python3" in r.stderr)
r = trava("ls", hooks=outra_guarda("sem-guarda"))
conferir("sem a pasta guarda/, barra e diz o que restaurar", r.returncode == 2 and "restaurar a pasta guarda/" in r.stderr)
for rotulo, corpo in (("sai 1", "raise SystemExit(1)"), ("não compila", "def ("), ("morre por sinal", "import os; os.kill(os.getpid(), 9)")):
    r = trava("ls", hooks=outra_guarda("guarda que " + rotulo, corpo))
    conferir("a guarda que %s barra a chamada, com a saída na mensagem" % rotulo,
             r.returncode == 2 and "a guarda falhou (saída " in r.stderr)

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
