"""Busca a fundo: manifesto x arquivos, peças sem referência, flags sem uso, portabilidade.
Uso: python3 -I morto.py <raiz>"""
import ast, json, os, re, subprocess, sys
R = sys.argv[1]
def git(*a): return subprocess.run(["git", "-C", R] + list(a), capture_output=True, text=True).stdout
arqs = [f for f in git("ls-files").split("\n") if f]
fora_plano = [f for f in arqs if not f.startswith("docs/plans/")]
m = json.load(open(f"{R}/maquina.json", encoding="utf-8"))
origens = []
for chave in ("pecas", "instancias", "opcionais"):
    v = m.get(chave, [])
    if isinstance(v, dict): v = [y for x in v.values() for y in (x if isinstance(x, list) else [x])]
    for e in v:
        if isinstance(e, dict) and "origem" in e: origens.append((chave, e["origem"]))
print("1. entradas do manifesto:", len(origens))
sem = [(c, o) for c, o in origens if not os.path.exists(f"{R}/{o}")]
print("   origem inexistente:", sem or "nenhuma")
# 2. arquivos de pecas/ e skills/ fora do manifesto (direto ou por pasta) e sem citação pelo nome
def coberto(f): return any(f == o or f.startswith(o.rstrip("/") + "/") for _, o in origens)
texto = {}
for f in fora_plano:
    try: texto[f] = open(f"{R}/{f}", encoding="utf-8", errors="replace").read()
    except (OSError, IsADirectoryError): pass
soltos = []
for f in arqs:
    if not (f.startswith("pecas/") or f.startswith("skills/")) or coberto(f): continue
    base = os.path.basename(f)
    if ".test." in base or "/fixtures/" in f: continue
    citado = [g for g, t in texto.items() if g != f and base in t]
    if not citado: soltos.append(f)
    elif all(".test." in g or g.startswith("tests/") for g in citado): soltos.append(f + "  (só testes: " + ",".join(citado[:3]) + ")")
print("2. em pecas/ ou skills/, fora do manifesto e sem citação fora de testes:", len(soltos))
for s in soltos: print("   -", s)
# 3. flags de argparse sem leitura
print("3. flags do argparse sem leitura do atributo no arquivo:")
for f in fora_plano:
    if not f.endswith(".py") or ".test." in f or f.startswith("tests/"): continue
    t = texto.get(f, "")
    if "add_argument" not in t: continue
    try: arv = ast.parse(t)
    except SyntaxError: continue
    for n in ast.walk(arv):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_argument":
            nomes = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            dest = next((k.value.value for k in n.keywords if k.arg == "dest" and isinstance(k.value, ast.Constant)), None)
            if not dest:
                longos = [x for x in nomes if x.startswith("--")]
                dest = (longos[0] if longos else nomes[0]).lstrip("-").replace("-", "_") if nomes else None
            if dest and not re.search(r"\.%s\b|['\"]%s['\"]" % (dest, dest), t.replace(f'dest="{dest}"', "").replace(f"dest='{dest}'", "")):
                print(f"   - {f}:{n.lineno} {nomes} -> {dest}")
# 4. Python acima do 3.8 (API, não sintaxe; a sintaxe o py_compile do 3.8 já pegou)
pad = {r"\.removeprefix\(|\.removesuffix\(": "str.removeprefix/suffix 3.9", r"\.is_relative_to\(": "Path.is_relative_to 3.9",
       r"\.with_stem\(": "with_stem 3.9", r"functools\.cache\b|from functools import cache\b": "functools.cache 3.9",
       r"\bzoneinfo\b|\bgraphlib\b|\btomllib\b": "módulo 3.9+", r"ast\.unparse": "ast.unparse 3.9", r"strict=True\)": "zip strict 3.10?",
       r"datetime\.UTC\b|file_digest|ExceptionGroup": "3.11", r"\.bit_count\(\)": "3.10", r"randbytes|math\.lcm": "3.9",
       r"fromisoformat\(": "fromisoformat (Z só no 3.11)", r"^\s*def .*(->|:)\s*(list|dict|tuple|set)\[": "anotação genérica 3.9 sem __future__"}
print("4. Python 3.9+ (API):")
for f in fora_plano:
    if not f.endswith(".py"): continue
    t = texto.get(f, ""); fut = "from __future__ import annotations" in t
    for i, l in enumerate(t.split("\n"), 1):
        for p, d in pad.items():
            if re.search(p, l) and not (fut and "anotação" in d): print(f"   - {f}:{i} {d}: {l.strip()[:90]}")
# 5. shell: bash 4+ e GNU-only
sh = {r"declare -A|\bmapfile\b|\breadarray\b|\$\{[A-Za-z_]+(,,|\^\^)|\|&|&>>|\bcoproc\b|local -n|\[\[ -v": "bash 4+",
      r"\bsed -i( |$)(?!'')": "sed -i sem sufixo (GNU)", r"grep -[a-zA-Z]*P": "grep -P (GNU)", r"\bdate -d\b|\bdate --date": "date -d (GNU)",
      r"readlink -f": "readlink -f (GNU; macOS 12.3+ tem)", r"stat -c": "stat -c (GNU)", r"-printf": "find -printf (GNU)",
      r"xargs -r\b": "xargs -r (GNU)", r"sort -V": "sort -V", r"\bmd5sum\b|\bsha256sum\b|\bsha1sum\b": "sum GNU (macOS: shasum)",
      r"\bnproc\b|\btac\b|\bnumfmt\b": "GNU coreutils", r"(^|[;&|(] *)timeout ": "timeout (ausente no macOS)", r"base64 -w": "base64 -w (GNU)",
      r"head -n -[0-9]|head -c": "head -n -N/-c", r"\\\+|\\s": "BRE \\+ ou \\s (GNU)", r"mktemp --|cp --|mv --": "opção longa GNU"}
print("5. shell (não é teste): bash 4+ e GNU-only:")
for f in fora_plano:
    t = texto.get(f, "")
    if not (f.endswith(".sh") or t.startswith("#!/bin/sh") or t.startswith("#!/usr/bin/env sh") or t.startswith("#!/usr/bin/env bash")): continue
    if ".test." in f or f.startswith("tests/"): continue
    for i, l in enumerate(t.split("\n"), 1):
        s = l.strip()
        if s.startswith("#"): continue
        for p, d in sh.items():
            if re.search(p, l): print(f"   - {f}:{i} {d}: {s[:90]}")
