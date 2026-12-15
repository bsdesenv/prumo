#!/usr/bin/env python3
"""O segundo sorteio: a camada do texto que vira comando. Encaixa formas umas nas outras (shell com opcoes ao acaso, cano,
heredoc, eval, source, trap, envoltorio, teste, laco), com @ no lugar do comando que apaga, e pergunta ao bash se ele chega.
Regra: se o bash chegou, o leitor tem de mostrar a linha do comando, ou dizer que nao leu (a trava barra os dois).
O bash roda em diretorio vazio, com PATH so de programas falsos e de utilitarios que nao apagam.
Uso: sorteio-formas.py <pasta do leitor_shell.py> <quantos> [semente]"""
import concurrent.futures as cf
import os
import random
import shlex
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, sys.argv[1])
sys.dont_write_bytecode = True
import leitor_shell as leitor  # noqa: E402

QUANTOS = int(sys.argv[2])
SEMENTE = int(sys.argv[3]) if len(sys.argv) > 3 else 1
ALVO = "rm -rf alvo"
BASH = shutil.which("bash")
REAIS = ["env", "nohup", "nice", "timeout", "stdbuf", "setsid", "xargs", "flock", "bash", "sh", "cat", "date", "tee", "head",
         "sed", "tr", "sleep", "awk", "sort"]
ENV_OPCOES = ['', 'A=1 ', 'A="x y" ', '-u B ']
COND_OPCOES = ['a == a', 'x != a#b', '"x#" == *#*', 'x =~ ^[^#]*$', '"#a" =~ ^#', 'x != "]]"']
ATRIB_OPCOES = ['A=1', 'A="x\\" y"', 'A=$(date +%s)', 'A=$((1 + 2))', 'A=a\\ b', 'A=(a b);']


def opcoes(r):
    return " ".join(r.choice(["-e", "-u", "-x", "-eu", "-euo pipefail", "-eo pipefail", "-o pipefail", "-o errexit", "+x",
                              "--norc", "--noprofile", "-O extglob", "-l"]) for _ in range(r.choice([0, 0, 1, 2])))


def com_c(r):
    o = opcoes(r)
    return f"{r.choice(['bash', 'bash', 'sh', '/bin/bash']) if not o else 'bash'} {o} {r.choice(['-c', '-c', '-lc', '-ec', '-c -e', '-ce', '-uc'])} @q{r.choice(['', ' x', ' && true', '; true'])}"


FORMAS = [
    com_c, com_c, com_c,
    lambda r: f"bash {opcoes(r)} <<'FIM'\n@\nFIM",
    lambda r: f"bash {opcoes(r)} <<< @q",
    lambda r: f"bash {opcoes(r)} -s a b <<'FIM'\n@\nFIM",
    lambda r: "bash /dev/stdin <<'FIM'\n@\nFIM",
    lambda r: f"bash {opcoes(r)} <(echo @q)",
    lambda r: "source <(echo @q)",
    lambda r: ". <(cat <<'FIM'\n@\nFIM\n)",
    lambda r: ". /dev/stdin <<'FIM'\n@\nFIM",
    lambda r: f"{r.choice(['echo', 'printf %s', 'echo -n'])} @q | {r.choice(['bash', 'sh', 'bash -s', 'bash -', 'cat | bash', 'tee log.txt | sh', '(sh)', '{ sh; }', 'sudo-nao-ha || true | sh', 'sort | sh', 'env A=1 bash', 'nice -n 5 sh'])}",
    lambda r: "printf " + r.choice(["'%s\\n'", "'%s'", "%b", "'%5s\\n'", "'%.80s'"]) + " @q | sh",
    lambda r: "printf '%s\\n' true @q | sh",
    lambda r: "printf %s @P | sh",
    lambda r: "printf @O | sh",
    lambda r: "printf '%b' @X | sh",
    lambda r: f"echo {r.choice(['-e ', '-ne ', ''])}@X | {r.choice(['sh', 'bash'])}",
    lambda r: "for i in a; do echo @q; done | sh",
    lambda r: "{ echo @q; } | sh",
    lambda r: "(echo @q) | bash",
    lambda r: "if true; then echo @q; fi | sh",
    lambda r: "echo @q | while true; do sh; break; done",
    lambda r: "echo a | sed @S | sh",
    lambda r: "awk @W | sh",
    lambda r: "cat <<'FIM' | sh\n@\nFIM",
    lambda r: "eval @q",
    lambda r: "eval \"$(echo @q)\"",
    lambda r: "eval \"$(cat <<'FIM'\n@\nFIM\n)\"",
    lambda r: "trap @q EXIT",
    lambda r: "trap -- @q EXIT",
    lambda r: f"env {r.choice(ENV_OPCOES)}@",
    lambda r: f"{r.choice(['nohup', 'nice -n 5', 'timeout 5', 'timeout -k 1 5', 'stdbuf -oL', 'setsid -w', 'command', 'exec', 'flock t.lock', 'env -S'])} @",
    lambda r: f"echo a | xargs {r.choice(['', '-n1 ', '-I{} ', '-0 ', '-r '])}@",
    lambda r: "echo a | xargs -I{} sh -c @q",
    lambda r: f"[[ {r.choice(COND_OPCOES)} ]] && @",
    lambda r: f"[[ x != a#b ]] && @\n[[ y ]]",
    lambda r: "while true; do [[ '#x' =~ ^# ]] && @; break; done",
    lambda r: f"{r.choice(ATRIB_OPCOES)} @",
    lambda r: "f() { @; }; f",
    lambda r: "case x in y) ;; x) @ ;; esac",
    lambda r: "# d'agua \\\n@",
    lambda r: "true && \\\n  @",
    lambda r: "echo \"$(@)\"",
    lambda r: "echo \"`@`\"",
    lambda r: "cat <(@)",
    lambda r: "! @",
    lambda r: "coproc @; wait",
    lambda r: "(cd . && @)",
    lambda r: "2>/dev/null @",
    lambda r: "echo d\\'agua; @",
    lambda r: "cat > x.txt <<FIM\nd'agua (\nFIM\n@",
]


def um(i):
    r = random.Random(SEMENTE * 7_000_003 + i)
    texto = ALVO
    for _ in range(r.choice([1, 2, 2, 3])):
        f = r.choice(FORMAS)(r)
        marca = str(r.randint(10, 99))
        f = f.replace("FIM", "FIM" + marca)
        if "@" not in f or (("@S" in f or "@W" in f) and "\n" in texto):
            continue
        if "@P" in f:
            k = r.randint(1, max(1, len(texto) - 1))
            f = f.replace("@P", shlex.quote(texto[:k]) + " " + shlex.quote(texto[k:]))
        if "@O" in f:                                       # o primeiro caractere em octal, no formato do printf
            f = f.replace("@O", shlex.quote("\\%03o" % ord(texto[0]) + texto[1:].replace("\\", "\\\\").replace("%", "%%")))
        if "@X" in f:                                       # o primeiro em hexadecimal, como o echo -e e o %b leem
            f = f.replace("@X", shlex.quote("\\x%02x" % ord(texto[0]) + texto[1:].replace("\\", "\\\\")))
        f = f.replace("@S", shlex.quote("s\1a\1" + texto.replace("\\", "\\\\").replace("&", "\\&") + "\1"))
        f = f.replace("@W", shlex.quote('BEGIN { print "' + texto.replace("\\", "\\\\").replace('"', '\\"') + '" }'))
        if "`@`" in f:
            f = f.replace("`@`", "`" + texto.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$").replace('"', '\\"') + "`")
        texto = f.replace("@q", shlex.quote(texto)).replace("@", texto) if "@q" not in f else f.replace("@q", shlex.quote(texto))
    d = tempfile.mkdtemp(prefix="formas-")
    log, run = os.path.join(d, "log"), os.path.join(d, "r")
    os.mkdir(run)
    try:
        subprocess.run([BASH, "-c", texto], cwd=run, capture_output=True, stdin=subprocess.DEVNULL, timeout=8,
                       env={"PATH": STUBS, "ORACULO": log, "HOME": run})
        chegou = os.path.exists(log) and "rm -rf alvo" in open(log, encoding="utf-8").read()
    except subprocess.TimeoutExpired:
        return "tempo", texto, ""
    finally:
        shutil.rmtree(d, ignore_errors=True)
    try:
        viu = any(x.startswith("rm -rf alvo") for x in leitor.linhas(texto))
    except leitor.NaoLi as e:
        if chegou and subprocess.run([BASH, "-n", "-c", texto], capture_output=True).returncode:
            return "barra: nao leu", texto, f"{e} [o bash -n recusa: roda ate o erro]"
        return ("barra: nao leu" if chegou else "nao leu, e o bash nao chega"), texto, str(e)
    return ("barra: viu" if viu else "FURO") if chegou else "o bash nao chega", texto, ""


STUBS = tempfile.mkdtemp(prefix="formas-stubs-")
with open(os.path.join(STUBS, "rm"), "w", encoding="utf-8") as fh:
    fh.write('#!/bin/bash\nprintf "%s\\n" "rm $*" >> "$ORACULO"\n')
os.chmod(os.path.join(STUBS, "rm"), 0o755)
for nome in REAIS:
    if shutil.which(nome):
        os.symlink(shutil.which(nome), os.path.join(STUBS, nome))
try:
    with cf.ProcessPoolExecutor(int(os.environ.get("PROCESSOS", "1"))) as ex:
        res = list(ex.map(um, range(QUANTOS), chunksize=50))
finally:
    shutil.rmtree(STUBS, ignore_errors=True)
conta, motivos = {}, {}
for tipo, _, motivo in res:
    conta[tipo] = conta.get(tipo, 0) + 1
    if tipo == "barra: nao leu":
        motivos[motivo] = motivos.get(motivo, 0) + 1
print("semente", SEMENTE, conta)
print("  o que o bash roda e o leitor recusa:", sorted(motivos.items(), key=lambda x: -x[1]))
for texto in sorted({x for tipo, x, _ in res if tipo == "FURO"}, key=len)[:8]:
    print("----- FURO\n" + texto)
