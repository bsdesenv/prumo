import os, sys, subprocess, tempfile, shutil
S = __import__("os").environ["PROVA_S"]  # pasta de trabalho: o pacote.py das provas em provas-final/, os tarballs em pub/ e o clone
sys.path.insert(0, S + "/provas-final")
import pacote


def preparar():
    t = tempfile.mkdtemp(prefix="uso.", dir=S)
    env = pacote.ambiente(t)
    rc, out = pacote.run(["npm", "pack", "--ignore-scripts=false", "--pack-destination", t], S + "/k-inst3", env)
    assert rc == 0, out[-500:]
    novo = os.path.join(t, out.strip().splitlines()[-1].strip())
    os.makedirs(t + "/lixeira")
    return t, env, novo


def apagar(t, p, rel):
    """tira o arquivo do projeto (a trava do ambiente barra o apagar direto: o arquivo vai para a lixeira, fora do projeto)"""
    os.rename(os.path.join(p, rel), os.path.join(t, "lixeira", rel.replace("/", "_") + "." + str(len(os.listdir(t + "/lixeira")))))


def projeto(t, env, nome, tar, extra=("--recomendado", "--sem-perguntas"), rt="claude,opencode"):
    p = os.path.join(t, nome)
    os.makedirs(p)
    pacote.run(["git", "init", "-q"], p, env)
    open(p + "/README.md", "w", encoding="utf-8").write("# projeto simulado\n")
    pacote.run(["git", "add", "-A"], p, env)
    pacote.run(["git", "commit", "-qm", "inicio"], p, env)
    rc, o = pacote.run(["npm", "exec", "--offline", "--yes", "--package=" + tar, "--", "prumo", "instalar", "--projeto", p, "--runtimes", rt] + list(extra), t, env)
    assert rc == 0, o[-800:]
    return p


def prumo(t, env, tar, cmd, p, extra=(), entrada=None, timeout=120):
    return pacote.run(["npm", "exec", "--offline", "--yes", "--package=" + tar, "--", "prumo", cmd, "--projeto", p] + list(extra), t, env, entrada=entrada, timeout=timeout)


def prumo_pipe_aberto(t, env, tar, cmd, p, extra=(), timeout=60):
    """stdin num pipe que nunca fecha (o pai guarda a ponta de escrita): devolve (rc ou TRAVOU, saida)"""
    c = ["npm", "exec", "--offline", "--yes", "--package=" + tar, "--", "prumo", cmd, "--projeto", p] + list(extra)
    r, w = os.pipe()
    with tempfile.TemporaryFile("w+") as saida:
        pr = subprocess.Popen(c, cwd=t, env=env, stdin=r, stdout=saida, stderr=subprocess.STDOUT, text=True)
        try:
            rc = pr.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pr.kill()
            pr.wait()
            rc = "TRAVOU(timeout %ds)" % timeout
        saida.seek(0)
        out = saida.read()
    os.close(r)
    os.close(w)
    return rc, out


def corta(o, n=3000):
    return "\n".join(l for l in o.splitlines() if l.strip())[-n:]


class Saida:
    def __init__(self, nome):
        self.f = open(S + "/inst3/%s.txt" % nome.lower(), "w", encoding="utf-8")

    def __call__(self, *a):
        print(*a, file=self.f)
        self.f.flush()
        print(*a)
