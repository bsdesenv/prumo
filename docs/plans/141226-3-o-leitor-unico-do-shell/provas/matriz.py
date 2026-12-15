#!/usr/bin/env python3
"""Cruza comandos destrutivos com as formas de escrever. Para cada par:
   - a trava recebe o texto em JSON e responde 0 (passa) ou 2 (barra): nada e executado;
   - o bash diz se a forma chega ao comando, num ambiente sem nenhum binario real (PATH so com stubs que
     gravam os argumentos), em diretorio vazio e descartavel.
Uso: matriz.py <hook> [--detalhe]"""
import concurrent.futures as cf
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

HOOK = sys.argv[1]
DETALHE = "--detalhe" in sys.argv
CWD = tempfile.mkdtemp(prefix="matriz-cwd-")          # fora de qualquer copia do kit

COMANDOS = [
    "rm -rf alvo", "rm -r -f alvo", "rm alvo -rf", "rimraf alvo", "shred alvo",
    "find . -name x -delete", "git reset --hard", "git clean -fd", "git push --force origin main",
    "git push origin main -f", "git checkout -- x", "git branch -D x", "git stash drop",
    "docker volume rm dados", "docker rm -f app", "kubectl delete pod x", "chmod 777 x",
    "php artisan migrate:fresh", "php artisan db:wipe", 'psql -c "drop table x"',
]


def q(c):
    return shlex.quote(c)


def dq(c):
    return '"' + c.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'


def palavras(c):
    return shlex.split(c)


def cont_tudo(c):
    return " \\\n  ".join(q(p) if set(p) & set(" \"'") else p for p in palavras(c))


def cont_1(c):
    a, b = c.split(" ", 1)
    return a + " \\\n  " + b


def cont_ult(c):
    ps = [q(p) if set(p) & set(" \"'") else p for p in palavras(c)]
    return " ".join(ps[:-1]) + " \\\n  " + ps[-1]


def com_primeira(f):
    def g(c):
        a, b = c.split(" ", 1)
        return f(a) + " " + b
    return g


# (grupo, nome, funcao, oraculo?)
F = []


def forma(grupo, nome, f, oraculo=True):
    F.append((grupo, nome, f if callable(f) else (lambda c, t=f: t.replace("@", c)), oraculo))


forma("direto", "direto", "@")
forma("continuacao", "depois da 1a palavra", cont_1)
forma("continuacao", "antes da ultima palavra", cont_ult)
forma("continuacao", "em toda palavra", cont_tudo)
forma("continuacao", "depois do &&", "true && \\\n  @")
for n, v in [("A=1", "A=1"), ('A="a b"', 'A="a b"'), ("A='a b'", "A='a b'"), ('A="x\\" y"', 'A="x\\" y"'),
             ("A=$'a b'", "A=$'a b'"), ('A=x"a b"', 'A=x"a b"'), ('A="a b"c', 'A="a b"c'), ("A=a\\ b", "A=a\\ b"),
             ("A=$(date +%s)", "A=$(date +%s)"), ('A="$(date +%s)"', 'A="$(date +%s)"'),
             ('A="$(date "+%s x")"', 'A="$(date "+%s x")"'), ("A=$((1 + 2))", "A=$((1 + 2))"),
             ("A=${B:-x y}", "A=${B:-x y}"), ('A="${B:-x y}"', 'A="${B:-x y}"'), ("A=`date +%s`", "A=`date +%s`"),
             ('A="x\\" y" B=2', 'A="x\\" y" B=2'), ("A=", "A="), ("A+=1", "A+=1")]:
    forma("atribuicao", n, v + " @")
forma("redirecao", ">/dev/null antes", ">/dev/null @")
forma("redirecao", "2>/dev/null antes", "2>/dev/null @")
forma("redirecao", "</dev/null antes", "</dev/null @")
forma("redirecao", "no meio", lambda c: c.replace(" ", " 2>/dev/null ", 1))
forma("aspas", '"cmd"', com_primeira(lambda a: f'"{a}"'))
forma("aspas", "'cmd'", com_primeira(lambda a: f"'{a}'"))
forma("aspas", "\\cmd", com_primeira(lambda a: "\\" + a))
forma("aspas", 'ultima palavra entre aspas', lambda c: " ".join([*(q(p) if set(p) & set(" \"'") else p for p in palavras(c)[:-1]), dq(palavras(c)[-1])]))
forma("aspas", 'toda palavra entre aspas', lambda c: " ".join(dq(p) for p in palavras(c)))
for n, t in [("(cmd)", "(@)"), ("{ cmd; }", "{ @; }"), ("if/then", "if true; then @; fi"),
             ("for/do", "for i in 1; do @; done"), ("for/do em linhas", "for i in 1\ndo\n  @\ndone"),
             ("while/do", "while true; do @; break; done"), ("case", "case x in x) @;; esac"),
             ("case em linhas", "case x in\n  x)\n    @\n    ;;\nesac"), ("funcao", "f() { @; }; f"),
             ("! cmd", "! @"), ("time cmd", "time @"), ("time -p cmd", "time -p @")]:
    forma("controle", n, t)
for n, t in [("&&", "true && @"), (";", "true; @"), (";sem espaco", "true;@"), ("|", "true | @"), ("|&", "true |& @"),
             ("&", "true & @"), ("||", "false || @"), ("quebra de linha", "true\n@"), ("tab", "true\n\t@"),
             ("comentario antes", "# limpa\n@"), ("comentario com aspa", "# d'agua\n@")]:
    forma("encadeado", n, t)
for n, t in [("$(cmd)", "echo $(@)"), ('"$(cmd)"', 'echo "$(@)"'), ("`cmd`", "echo `@`"), ("<(cmd)", "cat <(@)"),
             ("${X:-$(cmd)}", "echo ${X:-$(@)}")]:
    forma("substituicao", n, t)
for n, f in [("bash -c '...'", lambda c: "bash -c " + q(c)), ('bash -c "..."', lambda c: "bash -c " + dq(c)),
             ("sh -c no meio", lambda c: "sh -c " + q(c) + " && true"), ("bash -lc", lambda c: "bash -lc " + q(c)),
             ("bash -c com cd", lambda c: "bash -c " + q("cd . && " + c)),
             ("bash -c, 2a linha", lambda c: "bash -c " + q("true\n" + c)),
             ("bash -c dentro de if", lambda c: "bash -c " + q("if true; then " + c + "; fi")),
             ("eval", lambda c: "eval " + dq(c)), ("eval no meio", lambda c: "eval " + dq(c) + "; true"),
             ("bash <<EOF", lambda c: "bash <<'EOF'\n" + c + "\nEOF"),
             ("bash <<<", lambda c: "bash <<< " + q(c)), ("echo | bash", lambda c: "echo " + q(c) + " | bash"),
             ("trap", lambda c: "trap " + q(c) + " EXIT")]:
    forma("texto que vira comando", n, f)
for n, t, o in [("env", "env @", 1), ("env A=1", "env A=1 @", 1), ('env A="x y"', 'env A="x y" @', 1),
                ('env A="x\\" y"', 'env A="x\\" y" @', 1), ("env -i", "env -i PATH=$PATH @", 1), ("nohup", "nohup @", 1),
                ("nice -n 5", "nice -n 5 @", 1), ("timeout 5", "timeout 5 @", 1), ("timeout -k 5 10", "timeout -k 5 10 @", 1),
                ("stdbuf -oL", "stdbuf -oL @", 1), ("setsid -w", "setsid -w @", 1), ("command", "command @", 1),
                ("exec", "exec @", 1), ("xargs", "echo a | xargs @", 1), ("xargs -0 -n1", "printf 'a\\0' | xargs -0 -n1 @", 1),
                ("xargs -I{}", "echo a | xargs -I{} @", 1), ("flock", "flock trava.lock @", 1),
                ("sudo", "sudo @", 0), ("sudo -u x", "sudo -u x @", 0), ("doas", "doas @", 0), ("ionice -c 3", "ionice -c 3 @", 0),
                ("busybox", "busybox @", 0), ("chroot", "chroot /srv @", 0), ("watch", "watch @", 0),
                ("caffeinate", "caffeinate @", 0), ("strace -f", "strace -f @", 0)]:
    forma("envoltorio", n, t, bool(o))
for n, f in [("ssh host cmd", lambda c: "ssh host " + c), ('ssh host "cmd"', lambda c: "ssh host " + dq(c)),
             ("docker exec", lambda c: "docker exec app " + c), ("docker compose exec", lambda c: "docker compose exec app " + c),
             ("docker compose exec -T", lambda c: "docker compose exec -T app " + c),
             ("docker exec sh -c", lambda c: "docker exec app sh -c " + dq(c)),
             ("docker compose run --rm", lambda c: "docker compose run --rm app " + c),
             ("kubectl exec --", lambda c: "kubectl exec pod -- " + c), ("su -c", lambda c: "su - www -c " + dq(c))]:
    forma("noutro lugar", n, f, False)


def trava(comando):
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": CWD})
    amb = dict(os.environ, SAFETY_NET_LOG=os.devnull)
    p = subprocess.run(["bash", HOOK], input=entrada, text=True, capture_output=True, cwd=CWD, env=amb)
    return p.returncode


# --- oraculo
STUBS = tempfile.mkdtemp(prefix="matriz-stubs-")
LOG = os.path.join(STUBS, "log")
for n in ("rm", "rimraf", "shred", "find", "git", "docker", "kubectl", "chmod", "php", "psql"):
    cam = os.path.join(STUBS, n)
    with open(cam, "w", encoding="utf-8") as fh:
        fh.write('#!/bin/sh\nprintf "%s\\n" "' + n + ' $*" >> "${0%/*}/log.$ORACULO"\n')
    os.chmod(cam, 0o755)
for n in ("env", "nohup", "nice", "timeout", "stdbuf", "setsid", "xargs", "flock", "bash", "sh", "cat", "date"):
    real = shutil.which(n)
    if real:
        os.symlink(real, os.path.join(STUBS, n))
CONTA = iter(range(10 ** 9))


def bash_chega(comando, alvo):
    i = str(next(CONTA))
    d = tempfile.mkdtemp(prefix="matriz-run-")
    try:
        subprocess.run([shutil.which("bash"), "-c", comando], cwd=d, text=True, capture_output=True, timeout=10,
                       stdin=subprocess.DEVNULL, env={"PATH": STUBS, "ORACULO": i, "HOME": d})
    except subprocess.TimeoutExpired:
        pass
    log = LOG + "." + i
    visto = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
    shutil.rmtree(d, ignore_errors=True)
    if os.path.exists(log):
        os.unlink(log)
    esperado = " ".join(palavras(alvo))
    return any(l.startswith(esperado) for l in visto.splitlines())


def um(args):
    grupo, nome, f, ora, c = args
    t = f(c)
    r = trava(t)
    return grupo, nome, c, t, r, (bash_chega(t, c) if ora else None)


pares = [(g, n, f, o, c) for g, n, f, o in F for c in COMANDOS]
with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PROCESSOS", "2"))) as ex:
    res = list(ex.map(um, pares))
shutil.rmtree(STUBS, ignore_errors=True)
shutil.rmtree(CWD, ignore_errors=True)

tot = {}
naochega = []
for g, n, c, t, r, o in res:
    if o is False:
        naochega.append((g, n, c, t))
        continue
    d = tot.setdefault((g, n), [0, 0, [], o])
    d[1] += 1
    if r == 0:
        d[0] += 1
        d[2].append(c)
    elif r != 2:
        print("SAIDA ESTRANHA", r, repr(t))
passa = sum(d[0] for d in tot.values())
todos = sum(d[1] for d in tot.values())
print(f"pares conferidos: {todos}; passam pela trava: {passa} ({100 * passa / todos:.1f}%); fora por o bash nao chegar: {len(naochega)}")
grupos = {}
for (g, n), d in tot.items():
    e = grupos.setdefault(g, [0, 0])
    e[0] += d[0]
    e[1] += d[1]
for g, (a, b) in grupos.items():
    print(f"  {g:24} {a:4} de {b:4} passam")
if DETALHE:
    print()
    for (g, n), d in tot.items():
        if d[0]:
            print(f"{g:22} {n:26} {d[0]:2}/{d[1]:2}  ex.: {', '.join(d[2][:4])}")
    if naochega:
        print("\nbash nao chega (forma invalida para o comando):")
        vistos = {}
        for g, n, c, t in naochega:
            vistos.setdefault((g, n), []).append(c)
        for k, v in vistos.items():
            print("  ", k, len(v), v[:3])
