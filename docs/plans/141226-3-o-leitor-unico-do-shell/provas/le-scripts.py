#!/usr/bin/env python3
"""O leitor contra scripts que ninguem escreveu para ele: os do kit e os do sistema. O `bash -n` diz se a sintaxe vale."""
import glob
import os
import subprocess
import sys
import time

AQUI = os.path.abspath(sys.argv[1])                         # a raiz do kit; o leitor e o desta pasta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import leitor  # noqa: E402

alvos = [os.path.join(AQUI, f) for f in subprocess.run(
    ["git", "-C", AQUI, "ls-files", "*.sh", ".githooks/*"], capture_output=True, text=True).stdout.split()]
for g in ("/usr/bin/*", "/usr/sbin/*", "/usr/lib/**/*.sh", "/usr/share/**/*.sh", "/etc/init.d/*", "/etc/profile.d/*"):
    alvos += glob.glob(g, recursive=True)
tot = recusa_bash = falhas = cmds = 0
tempo, pior = 0.0, (0, "")
exemplos = []
for f in alvos:
    try:
        if os.path.islink(f) or not os.path.isfile(f) or os.path.getsize(f) > 2_000_000:
            continue
        b = open(f, "rb").read()
    except OSError:
        continue
    if not (f.endswith(".sh") or (b[:2] == b"#!" and b"sh" in b.split(b"\n", 1)[0] and b"python" not in b[:60])):
        continue
    if b"csh" in b[:40] or b"fish" in b[:40] or b"zsh" in b[:40]:
        continue
    t = b.decode("utf-8", "surrogateescape")
    tot += 1
    vale = subprocess.run(["bash", "-n", f], capture_output=True).returncode == 0
    a = time.time()
    try:
        cmds += len(leitor.linhas(t))
        ok = True
    except leitor.NaoLi as e:
        ok, motivo = False, str(e)
    except RecursionError:
        ok, motivo = False, "RECURSAO"
    d = time.time() - a
    tempo += d
    if d > pior[0]:
        pior = (d, f, len(t))
    if not vale:
        recusa_bash += 1
    elif not ok:
        falhas += 1
        exemplos.append((f, motivo))
print("scripts:", tot, "| o bash recusa:", recusa_bash, "| o bash aceita e o leitor nao le:", falhas, "| comandos lidos:", cmds)
print("tempo total %.2fs, pior %.3fs em %s (%d bytes)" % ((tempo,) + pior))
for f, m in exemplos[:25]:
    print("  ", os.path.relpath(f, AQUI) if f.startswith(AQUI) else f, "->", m)
