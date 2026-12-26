#!/usr/bin/env python3
"""Mede o que acontece com o arquivo do ambiente à parte em cada comando comum do git, no kit apontado por PRUMO_KIT.

Usa a bancada de duas pessoas dos testes do kit (servidores bare locais, HOME e GIT_CONFIG_GLOBAL falsos).
"""
import concurrent.futures
import importlib.util
import os
import shutil
import sys
import tempfile

KIT = os.environ["PRUMO_KIT"]
spec = importlib.util.spec_from_file_location("bancada", os.path.join(KIT, "tests", "ambiente-dois-devs.test.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

TUDO = {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}
VELHO = "# Plano\n\nT-001 pendente\n"
NOVO = "# Plano\n\nT-001 concluida\nT-002 pendente\n"
P = B.PLANO


def mesa(tmp, nome):
    """A Ana tinha o ambiente no código. Um branch antigo ainda o guarda; o main já não. Os dois têm o ambiente."""
    m = B.Mesa.__new__(B.Mesa)
    raiz = m.raiz = os.path.join(tmp, nome)
    os.makedirs(raiz)
    m.origem, m.srv = os.path.join(raiz, "origem.git"), os.path.join(raiz, "ambiente.git")
    env = {"PATH": os.environ["PATH"], "HOME": raiz, "GIT_CONFIG_GLOBAL": os.devnull}
    for repo in (m.origem, m.srv):
        B.rodar(["git", "init", "-q", "--bare", repo], raiz, env)
        B.rodar(["git", "--git-dir", repo, "symbolic-ref", "HEAD", "refs/heads/main"], raiz, env)
    ana = B.Dev(m, "ana")
    kit = '{"git": {"destinos": {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}}}\n'
    for rel, texto in (("app.py", "x = 1\n"), (P, VELHO), ("CLAUDE.md", "regras velhas\n"),
                       ("spec/_fontes/kit.json", kit), ("spec/_fontes/hooks/pre-push", "#!/bin/sh\n"),
                       (".claude/settings.json", "{}\n")):
        ana.escrever(rel, texto)
    ana.git("add", "-A")
    ana.git("commit", "-qm", "tudo junto")
    ana.git("branch", "antigo")
    ana.git("push", "-q", "origin", "main", "antigo")
    m.ana = ana
    return m


def ignorar(dev):
    """O que o instalar grava no .git/info/exclude do código quando os grupos vão a um repositório à parte."""
    sys.path.insert(0, KIT)
    from instalador import destinos as D
    linhas = D.linhas_exclude(TUDO, D.GRUPOS_PADRAO)
    with open(os.path.join(dev.projeto, ".git", "info", "exclude"), "a", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


def ligar(m, tirar_do_codigo=True):
    ana = m.ana
    ignorar(ana)
    rc, s = ana.amb("iniciar")
    assert rc == 0, s
    ana.sob("remote", "add", "ambiente", m.srv)
    with open(os.path.join(ana.gitdir(), "prumo", "remoto-confirmado"), "w", encoding="utf-8") as f:
        f.write("local\n")
    if tirar_do_codigo:
        tira(ana)
    ana.escrever(P, NOVO)
    ana.escrever("CLAUDE.md", "regras novas\n")
    assert ana.amb("salvar")[0] == 0
    rc, s = ana.amb("enviar")
    assert rc == 0, s


def tira(dev):
    dev.git("rm", "-rq", "--cached", "docs/plans", "spec", ".claude", "CLAUDE.md")
    dev.git("commit", "-qm", "o ambiente sai do codigo")
    dev.git("push", "-q", "origin", "main")


def servidor(m, rel=P):
    s = m.no_servidor("show", "main:" + rel)
    return "novo" if "concluida" in s or "novas" in s else "velho" if "pendente" in s or "velhas" in s else "SUMIU"


def pasta(dev, rel=P):
    t = dev.ler(rel)
    return "SUMIU" if t is None else "novo" if "concluida" in t or "novas" in t else "velho"


def linha(s, n=3):
    return " / ".join(l.strip() for l in s.strip().splitlines()[:n])[:230]


def s1(tmp):
    """O colega tira a cópia do código; quem já tem o ambiente ligado faz git pull."""
    m = mesa(tmp, "s1")
    ligar(m, tirar_do_codigo=False)
    beto = B.Dev(m, "beto")
    ignorar(beto)
    rc, s = beto.amb("clonar", m.srv)
    yield "beto liga o ambiente com a cópia ainda no código: saída %d: %s" % (rc, linha(s, 2))
    tira(m.ana)
    if rc:
        return
    s = beto.git("pull", "-q")
    yield "depois do git pull do beto, na pasta: plano %s, CLAUDE.md %s, pre-push %s" % (
        pasta(beto), pasta(beto, "CLAUDE.md"), "ok" if beto.ler("spec/_fontes/hooks/pre-push") else "SUMIU")
    rc, s = beto.amb("salvar")
    yield "beto salvar: saída %d: %s" % (rc, linha(s))
    rc, s = beto.amb("enviar")
    yield "beto enviar: saída %d: %s" % (rc, linha(s))
    yield "no servidor: plano %s, CLAUDE.md %s" % (servidor(m), servidor(m, "CLAUDE.md"))


def s2(tmp):
    """A ida a um branch antigo e a volta."""
    m = mesa(tmp, "s2")
    ligar(m)
    a = m.ana
    a.git("checkout", "-q", "antigo")
    yield "no branch antigo, na pasta: plano %s, CLAUDE.md %s" % (pasta(a), pasta(a, "CLAUDE.md"))
    a.git("checkout", "-q", "main")
    yield "de volta ao main: plano %s, CLAUDE.md %s, kit.json %s" % (
        pasta(a), pasta(a, "CLAUDE.md"), "ok" if a.ler("spec/_fontes/kit.json") else "SUMIU")
    rc, s = a.amb("estado")
    yield "estado: " + linha("\n".join(l for l in s.splitlines() if "mudan" in l.lower() or "passo" in l.lower()))
    rc, s = a.amb("receber")
    yield "receber: saída %d: %s | plano %s" % (rc, linha(s), pasta(a))
    rc, s = a.amb("salvar")
    yield "salvar: saída %d: %s" % (rc, linha(s))
    rc, s = a.amb("enviar")
    yield "enviar: saída %d: %s" % (rc, linha(s))
    yield "no servidor: plano %s, CLAUDE.md %s" % (servidor(m), servidor(m, "CLAUDE.md"))


def s3(tmp):
    """O salvar dentro do branch antigo."""
    m = mesa(tmp, "s3")
    ligar(m)
    a = m.ana
    a.git("checkout", "-q", "antigo")
    rc, s = a.amb("salvar")
    yield "salvar no branch antigo: saída %d: %s" % (rc, linha(s))
    rc, s = a.amb("enviar")
    yield "enviar: saída %d: %s" % (rc, linha(s))
    yield "no servidor: plano %s, CLAUDE.md %s" % (servidor(m), servidor(m, "CLAUDE.md"))


def s4(tmp):
    """Só os planos sumiram (o kit.json ficou): a exclusão vai sem aviso?"""
    m = mesa(tmp, "s4")
    ligar(m)
    a = m.ana
    a.git("checkout", "-q", "-b", "meio")
    a.escrever(P, VELHO)
    a.git("add", "-f", P)
    a.git("commit", "-qm", "um branch com so o plano")
    a.git("checkout", "-q", "main")
    yield "de volta ao main: plano %s, kit.json %s" % (pasta(a), "ok" if a.ler("spec/_fontes/kit.json") else "SUMIU")
    rc, s = a.amb("salvar")
    yield "salvar: saída %d: %s" % (rc, linha(s))
    rc, s = a.amb("enviar")
    yield "enviar: saída %d: %s" % (rc, linha(s))
    yield "no servidor: plano %s" % servidor(m)


def s5(tmp):
    """Edição por salvar, ida ao branch antigo e volta."""
    m = mesa(tmp, "s5")
    ligar(m)
    a = m.ana
    a.escrever(P, NOVO + "T-003 pendente, ainda por salvar\n")
    s = a.git("checkout", "-q", "antigo")
    yield "o git avisou de algo ao trocar? %s" % (linha(s) or "não")
    a.git("checkout", "-q", "main")
    yield "de volta: plano %s; a linha por salvar está no disco? %s" % (
        pasta(a), "sim" if "T-003" in (a.ler(P) or "") else "não, e não há cópia dela")


def s6(tmp):
    """git clean -fdx, a limpeza comum da pasta."""
    m = mesa(tmp, "s6")
    ligar(m)
    a = m.ana
    a.git("clean", "-qfdx")
    yield "depois do git clean -fdx: plano %s, CLAUDE.md %s, kit.json %s" % (
        pasta(a), pasta(a, "CLAUDE.md"), "ok" if a.ler("spec/_fontes/kit.json") else "SUMIU")
    rc, s = a.amb("salvar")
    yield "salvar: saída %d: %s" % (rc, linha(s))
    rc, s = a.amb("receber")
    yield "receber: saída %d: %s | plano %s" % (rc, linha(s), pasta(a))


def s7(tmp):
    """git clean -fdx só dentro da pasta de planos; o kit.json ficou."""
    m = mesa(tmp, "s7")
    ligar(m)
    a = m.ana
    a.git("clean", "-qfdx", "docs")
    rc, s = a.amb("salvar")
    yield "salvar: saída %d: %s" % (rc, linha(s))
    rc, s = a.amb("enviar")
    yield "enviar: saída %d: %s" % (rc, linha(s))
    yield "no servidor: plano %s" % servidor(m)


def s8(tmp):
    """git stash -a e git worktree: outros comandos comuns."""
    m = mesa(tmp, "s8")
    ligar(m)
    a = m.ana
    a.git("stash", "push", "-qa")
    yield "depois do git stash -a: plano %s" % pasta(a)
    a.git("stash", "pop", "-q")
    yield "depois do git stash pop: plano %s" % pasta(a)
    a.git("reset", "-q", "--hard", "origin/antigo")
    yield "depois do git reset --hard num commit antigo: plano %s" % pasta(a)
    a.git("reset", "-q", "--hard", "origin/main")
    yield "e de volta com git reset --hard: plano %s" % pasta(a)


def s9(tmp):
    """O salvar, o enviar e o iniciar rodados numa git worktree, com só os planos à parte."""
    so_planos = {"spec": "projeto", "planos": "aparte", "agente": "projeto", "instrucoes": "projeto"}
    m = B.Mesa(tmp, "s9", devs=("ana",), destinos=so_planos)
    ana = m.devs[0]
    with open(os.path.join(ana.projeto, ".git", "info", "exclude"), "a", encoding="utf-8") as f:
        f.write("docs/plans/\nspec/estado.md\n")
    ana.git("add", "-A")
    ana.git("commit", "-qm", "spec no codigo")
    outra = os.path.join(m.raiz, "outra")
    ana.git("worktree", "add", "-q", outra, "-b", "outra")
    comando = [sys.executable, os.path.join(KIT, "ambiente.py")]
    for cmd in ("salvar", "enviar"):
        rc, s = B.rodar(comando + [cmd], outra, ana.env)
        yield "%s na worktree: saída %d: %s" % (cmd, rc, linha(s))
    yield "no servidor: %s" % (m.no_servidor("ls-tree", "-r", "--name-only", "main").replace("\n", " ") or "NADA")
    antes = ana.gitdir()
    rc, s = B.rodar(comando + ["iniciar"], outra, ana.env)
    yield "iniciar na worktree: saída %d; a pasta original segue ligada ao ambiente dela? %s" % (
        rc, "sim" if ana.gitdir() == antes else "NÃO")


def s10(tmp):
    """O branch antigo de quem migrou: o kit.json de lá deixa todos os grupos no projeto."""
    m = mesa(tmp, "s10")
    ligar(m)
    a = m.ana
    a.git("checkout", "-q", "antigo")
    no_projeto = ", ".join('"%s": "projeto"' % grupo for grupo in TUDO)
    a.escrever("spec/_fontes/kit.json", '{"git": {"destinos": {%s}}}\n' % no_projeto)
    a.git("add", "-f", "spec/_fontes/kit.json")
    a.git("commit", "-qm", "o kit.json de antes de migrar")
    a.escrever("docs/plans/novo.md", NOVO)
    for cmd in ("salvar", "receber", "enviar"):
        rc, s = a.amb(cmd)
        yield "%s no branch antigo: saída %d: %s" % (cmd, rc, linha(s))
    a.git("checkout", "-q", "main")
    rc, s = a.amb("salvar")
    yield "de volta ao main, salvar: saída %d: %s | CLAUDE.md %s" % (rc, linha(s), pasta(a, "CLAUDE.md"))
    yield "no servidor: plano %s, CLAUDE.md %s" % (servidor(m), servidor(m, "CLAUDE.md"))


def rodar_um(caso):
    with tempfile.TemporaryDirectory(prefix="medir-") as tmp:
        try:
            return caso, list(caso(tmp))
        except Exception as erro:  # a sonda mostra o erro e segue nos outros casos
            return caso, ["ERRO DA SONDA: %r" % erro]


CASOS = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10]
if __name__ == "__main__":
    pedidos = sys.argv[1:]
    casos = [c for c in CASOS if not pedidos or c.__name__ in pedidos]
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for caso, linhas in ex.map(rodar_um, casos):
            print("== %s: %s" % (caso.__name__, caso.__doc__))
            for l in linhas:
                print("   " + l)
