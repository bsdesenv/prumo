#!/usr/bin/env python3
"""Caracterizacao do atualizar.py: prende a saida de hoje antes de mover o codigo em modulos.

A base e o atualizar.py de 9c3af29, guardado como dado em tests/atualizar-caracterizacao/base.py. O teste
monta dois kits falsos com o mesmo instalador/ atual (um com a base, outro com a entrada atual), um projeto
igual de cada lado, roda os mesmos passos nos dois e compara o codigo de saida, a saida, o erro e a arvore
do projeto e do HOME depois de cada passo, com o conteudo de cada arquivo. Nao ha texto gravado: a frente que
muda pecas, manifesto ou modulos do instalador/ nao quebra o teste, porque os dois lados andam juntos.

So diferem os itens da MASCARA, uma lista fechada: o caminho do kit, do projeto e do HOME de cada lado, o
valor do `versao` e do `atualizado_em` no kit.json, a hora no nome do backup, o que a linha `escolhas` acrescenta
quando ha opcional desligado (a base nao o cita) e a frase para o assistente, que encurtou. Nada alem dela.

Cobre cada estado do ORDEM, cada sinal que o `sinais` le, kit clone e pacote, projeto Claude, so OpenCode e os
dois, peca opcional desligada, hook orfao, hook diferente do modelo, allow devido, settings do usuario, pre-commit
com lista do projeto, feature sem devs, kit.json invalido, --aceitar e --trocar, terminal (pty) e pipe, saida 0 e 1,
e os carregadores (o main com `resultado`; blob, historico, nome e texto_do_blob; sujas, GIT e alteradas).
Fecha com tres mutantes: uma letra trocada numa mensagem de uma copia do kit atual, o lado atual sem um allow e
sem um hook no settings.json escrito. Os tres reprovam.
"""
import concurrent.futures
import copy
import atexit
import difflib
import fcntl
import hashlib
import io
import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a maquina nao marca agentes: o teste e o mesmo em toda maquina
import re
import select
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import termios
import time

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A raiz temporaria tem de ser curta: no macOS o TMPDIR e /var/folders/..., e o terminal abrevia com "…" o
# caminho comprido demais, que a MASCARA nao acha (o lado vaza como v ou a). /tmp serve nos dois sistemas; o
# TMPDIR vai junto, para o que o kit cria por conta propria ficar curto tambem.
TEMP_CURTA = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
tempfile.tempdir = TEMP_CURTA
os.environ["TMPDIR"] = TEMP_CURTA
# O gerador do historico roda a trava de generico: a lista de termos vem so da chave prumo.termos, inventada,
# na configuracao isolada (D1). A config global da maquina, com a lista real, nao entra no teste.
CFG_TESTE = tempfile.mkdtemp(prefix="prumo-cfg-")
atexit.register(shutil.rmtree, CFG_TESTE, True)
with open(os.path.join(CFG_TESTE, "gitconfig"), "w"):
    pass
with open(os.path.join(CFG_TESTE, "termos-proibidos"), "w") as f:
    f.write("termo-de-teste\n")
os.environ.update(GIT_CONFIG_GLOBAL=os.path.join(CFG_TESTE, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                  GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="prumo.termos",
                  GIT_CONFIG_VALUE_0=os.path.join(CFG_TESTE, "termos-proibidos"))
for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME"):
    os.environ.pop(var, None)
BASE =os.path.join(AQUI, "tests", "atualizar-caracterizacao", "base.py")
ATUAL = os.path.join(AQUI, "atualizar.py")
BLOB_DA_BASE = "e4a93c60cf7456a5ae5ea69a7dbff8dfac9afac9"  # git rev-parse 9c3af29:atualizar.py
falhas = []
INICIO = time.time()


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    os.chmod(caminho, 0o755 if exe else 0o644)


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, check=True, capture_output=True)


# ---------------------------------------------------------------------------------------------------------
# O kit falso: o mesmo manifesto, os mesmos textos e a mesma historia nos dois lados
# ---------------------------------------------------------------------------------------------------------
B1 = "".join(f"linha {n} de b\n" for n in range(12))


def pre_commit(nao, apesar=(), corpo="v1"):
    def lista(xs):
        return "".join(f'  "{x}"\n' for x in xs)
    return (f"#!/usr/bin/env bash\nset -u\nNAO_VERSIONAR=(\n{lista(nao)})\nVERSIONAR_APESAR=(\n{lista(apesar)})\n"
            f"echo {corpo}\n")


PRE1 = pre_commit(["spec/", ".claude/"], corpo="v1")
PRE2 = pre_commit(["spec/", ".claude/", "AGENTS.md"], corpo="v2")
PRE3 = pre_commit(["spec/", ".claude/", "AGENTS.md", "docs/"], corpo="v3")
PRE_LISTAS = pre_commit(["spec/", ".claude/", "AGENTS.md", "minha-pasta/"], ["docs/ok.md"], corpo="v3")  # o resto igual a v3
PRE_LISTAS_V2 = pre_commit(["spec/", ".claude/", "AGENTS.md", "outra/"], corpo="v2")  # o resto igual a v2, do historico
PRE_EDITADA = PRE3 + "echo meu\n"
PRE_EDITADA_LISTAS = pre_commit(["spec/", ".claude/", "AGENTS.md", "minha-pasta/"], corpo="v3") + "echo meu\n"


def cmd_opt(d):
    return f'[ -f "$CLAUDE_PROJECT_DIR/{d}" ] || exit 0; python3 "$CLAUDE_PROJECT_DIR/{d}"'


def cmd_barra(d):
    return f'[ -f "$CLAUDE_PROJECT_DIR/{d}" ] || {{ echo ausente >&2; exit 2; }}; "$CLAUDE_PROJECT_DIR/{d}"'


OCULTA = {"commit": "", "pr": ""}
ALLOW_KIT = ["Bash(sh .claude/g.sh:*)", "Bash(node .opencode/c.js)", "Bash(ls:*)", "Bash(python3 .claude/b.py:*)",
             "Bash(sh .claude/ic.sh)"]
KIT_SETTINGS = {
    "attribution": OCULTA,
    "permissions": {"allow": ALLOW_KIT, "deny": ["Read(.env)"]},
    "hooks": {
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": cmd_barra(".claude/hooks/safety-net.sh"),
                                                      "onFailure": "block"}]}],
        "Stop": [{"hooks": [{"type": "command", "command": cmd_opt(".claude/g.sh")}]}],
        "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": cmd_opt(".claude/b.py")}]}],
    },
    "statusLine": {"type": "command", "command": cmd_opt(".claude/s.sh")},
}
VALIDADOR = "#!/bin/sh\ngrep -q '^devs:' \"$1\" || echo 'falta devs'\n"


def v(*textos):
    return list(textos)


# origem, destino, sinal, grupo, extras do manifesto, os textos em v1, v2 e v3 (None: ainda nao existe) e o bit +x
PECAS = [
    dict(origem="a.sh", destino="spec/_fontes/a.sh", sinal="spec", grupo="g1", textos=v("a v1\n", "a v2\n", "a v3\n")),
    dict(origem="a.test.sh", destino="spec/_fontes/a.test.sh", sinal="spec", grupo="g1",
         textos=v("teste de a\n", "teste de a\n", "teste de a v3\n")),
    dict(origem="b.py", antes="old_b.py", destino=".claude/b.py", sinal="claude", grupo="b", exe=True,
         textos=v(B1, B1 + "linha nova da v2\n")),
    dict(origem="c.js", destino=".opencode/c.js", sinal="opencode", grupo="c", textos=v("c\n")),
    dict(origem="fx", destino="spec/_fontes/fx", sinal="spec", grupo="fx", pasta=True),
    dict(origem="m.md", destino="$MEM/m.md", sinal="claude", grupo="m", textos=v("memoria\n")),
    dict(origem="h", destino="spec/_fontes/hooks/h", sinal="hooks", grupo="h", exe=True, textos=v("hook\n")),
    dict(origem="e.sh", destino="spec/_fontes/e.sh", sinal="spec", grupo="e", exe=True, textos=v("e\n")),
    dict(origem="o.txt", destino="spec/_fontes/o.txt", sinal="spec", grupo="o", textos=v("o\n")),
    dict(origem="g.sh", destino=".claude/g.sh", sinal="claude", grupo="g", opcional="custo", exe=True,
         textos=v("guarda\n")),
    dict(origem="n.sh", destino=".claude/n.sh", sinal="claude", grupo="nucleo", core=True, textos=v("nucleo\n")),
    dict(origem="l.md", destino="spec/_fontes/l.md", sinal="spec", grupo="l", lacunas=["<NOME DO PROJETO>"],
         textos=v("projeto <NOME DO PROJETO>\n")),
    dict(origem="r.sh", destino=".claude/r.sh", sinal="claude", grupo="r", opcional="rodape", exe=True,
         textos=v("rodape\n")),
    dict(origem="t.sh", destino=".claude/t.sh", sinal="claude", grupo="t", requer=["custo", "rodape"], exe=True,
         textos=v("tabela\n")),
    dict(origem="s.sh", destino=".claude/s.sh", sinal="claude", grupo="s", opcional="rodape", exe=True,
         textos=v("status\n")),
    dict(origem="pecas/hooks/pre-commit", destino="spec/_fontes/hooks/pre-commit", sinal="hooks", grupo="versionamento",
         core=True, exe=True, textos=v(PRE1, PRE2, PRE3)),
    dict(origem="pecas/claude/hooks/safety-net.sh", destino=".claude/hooks/safety-net.sh", sinal="runtime",
         grupo="safety-net", core=True, trava=True, exe=True, textos=v("trava\n")),
    dict(origem="pecas/claude/hooks/safety-net.test.sh", destino=".claude/hooks/safety-net.test.sh", sinal="runtime",
         grupo="safety-net", core=True, textos=v("teste da trava\n")),
]
# O atualizar passou a trazer toda instancia que falta, e a base de 9c3af29 so trazia a de
# sinal runtime, com outro texto: as de runtime sairam do kit falso (sao provadas em tests/atualizar.test.py e em
# tests/atualizar-instancias.test.py), e a de opcional fica, so para o allow que o settings.json lhe deve.
INSTANCIAS = [
    dict(origem="ic.sh", destino=".claude/ic.sh", sinal="claude", opcional="custo"),
]
FX = {"fx/1.txt": v("fx1 v1\n", "fx1 v2\n"), "fx/2.txt": v(None, "fx2\n")}
EXTRAS = {"pecas/claude/settings.json": json.dumps(KIT_SETTINGS, indent=2, ensure_ascii=False) + "\n",
          "pecas/claude/hooks/safety-net.fixtures.txt": "casos\n", "ic.sh": "instancia\n",
          "pecas/scripts/verificar-plano.sh": VALIDADOR}
CHAVES_DO_MANIFESTO = ("origem", "destino", "sinal", "grupo", "core", "trava", "opcional", "requer", "lacunas")
HEAD = {}  # destino -> (texto no HEAD do kit, executavel), para o projeto que tem a peca em dia
for _p in PECAS:
    if "textos" in _p:
        HEAD[_p["destino"]] = (_p["textos"][-1], bool(_p.get("exe")))
HEAD["spec/_fontes/fx/1.txt"] = ("fx1 v2\n", False)
HEAD["spec/_fontes/fx/2.txt"] = ("fx2\n", False)
HEAD[".claude/settings.json"] = (EXTRAS["pecas/claude/settings.json"], False)
HEAD[".claude/hooks/safety-net.fixtures.txt"] = ("casos\n", False)
HEAD[".claude/ic.sh"] = ("instancia\n", False)


def texto_em(p, n):
    t = p["textos"]
    return t[n] if n < len(t) else t[-1]


def escrever_versao(fonte, n):
    for p in PECAS:
        if "textos" not in p:
            continue
        origem = p["antes"] if n == 0 and p.get("antes") else p["origem"]
        if n == 1 and p.get("antes"):
            os.rename(os.path.join(fonte, p["antes"]), os.path.join(fonte, p["origem"]))
        if texto_em(p, n) is not None:
            escrever(os.path.join(fonte, origem), texto_em(p, n), bool(p.get("exe")))
    for caminho, t in FX.items():
        texto = t[n] if n < len(t) else t[-1]
        if texto is not None:
            escrever(os.path.join(fonte, caminho), texto)
    if n == 0:
        for caminho, texto in EXTRAS.items():
            escrever(os.path.join(fonte, caminho), texto, exe=caminho.endswith(".sh"))


def montar_modelo(raiz):
    """O kit falso em git, com tres versoes e tres tags, e a sua forma de pacote (sem .git, com historico/)."""
    os.makedirs(raiz)
    fonte = os.path.join(raiz, "fonte")
    git(raiz, "init", "-q", fonte)
    for n in range(3):
        escrever_versao(fonte, n)
        if n == 2:
            manifesto = {"pecas": [{k: p[k] for k in CHAVES_DO_MANIFESTO if k in p} for p in PECAS],
                         "instancias": INSTANCIAS}
            escrever(os.path.join(fonte, "maquina.json"), json.dumps(manifesto))
            shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(fonte, "instalador"),
                            ignore=shutil.ignore_patterns("__pycache__"))
        git(fonte, "add", "-A")
        git(fonte, "commit", "-qm", f"v{n + 1}")
        git(fonte, "tag", f"v0.{n + 1}.0")
    clone = os.path.join(raiz, "modelo-clone")
    shutil.copytree(fonte, clone, symlinks=True)
    r = subprocess.run([sys.executable, os.path.join(AQUI, "manutencao/gerar-historico.py"), fonte],
                       capture_output=True, text=True)
    conferir("o gerar-historico grava o historico do kit falso", r.returncode == 0)
    pacote = os.path.join(raiz, "modelo-pacote")
    shutil.copytree(fonte, pacote, ignore=shutil.ignore_patterns(".git"))
    escrever(os.path.join(pacote, "package.json"), json.dumps({"name": "kit-falso", "version": "0.3.0"}))
    return {"clone": clone, "pacote": pacote}


def copiar_kit(modelo, destino, atualizar):
    shutil.copytree(modelo, destino, symlinks=True)
    shutil.copy(atualizar, os.path.join(destino, "atualizar.py"))  # fora do git do kit: nao e peca do manifesto
    return destino


# ---------------------------------------------------------------------------------------------------------
# Rodar, mascarar e comparar
# ---------------------------------------------------------------------------------------------------------
# A lista fechada do que pode diferir entre a base e o atual. O resto da saida e da arvore tem de ser igual.
MASCARA = ("o caminho do kit, do projeto e do HOME de cada lado", "o valor de versao no kit.json",
           "o valor de atualizado_em no kit.json", "a hora no nome do backup",
           "o que a linha escolhas acrescenta quando ha opcional desligado", "a frase para o assistente")
DESLIGADOS = re.compile(r" · desligados [a-z-]+(?:, [a-z-]+)*|\. Para ligar um dos desligados: .*")
# A frase nova (curta, pelo clone ou completa) e a da base; o texto de cada uma se prova em atualizar.test.py.
FRASE = re.compile(r'[Cc]ontinue a atualização(?:(?: do ambiente de IA|\. O kit está em )[^\r\n\x1b\\"]*)?')
HORA_DO_BACKUP = re.compile(r"(prumo-atualizacao-[A-Za-z0-9-]+-)\d{8}-\d{6}(\.tgz)")
CAMPO_DO_KIT_JSON = re.compile(r'("(?:versao|atualizado_em)":\s*)"[^"]*"')


def mascarar(texto, lado, arquivo=None):
    """O texto sem o que a MASCARA deixa diferir. lado: {"kit", "proj", "home"}, os caminhos deste lado."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", lado["proj"])  # a memoria do Claude Code e a pasta do projeto, em slug
    for marca, caminho in (("<PROJ-SLUG>", slug), ("<KIT>", lado["kit"]), ("<PROJ>", lado["proj"]),
                           ("<HOME>", lado["home"])):
        texto = texto.replace(caminho, marca)
    texto = FRASE.sub("<FRASE>", DESLIGADOS.sub("", HORA_DO_BACKUP.sub(r"\1<HORA>\2", texto)))
    if arquivo == "kit.json":
        texto = CAMPO_DO_KIT_JSON.sub(r'\1"<MASCARADO>"', texto)
    return texto


def conteudo(caminho, lado):
    with open(caminho, "rb") as f:
        dados = f.read()
    if caminho.endswith(".tgz"):  # o gzip grava a hora: compara-se o que o tar guarda
        itens = []
        with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as tar:
            for m in tar.getmembers():
                itens.append([m.name, m.mode, m.type.decode(),
                              tar.extractfile(m).read().decode("utf-8", "replace") if m.isfile() else None])
        return "tgz " + json.dumps(sorted(itens), ensure_ascii=False)
    return mascarar(dados.decode("utf-8", "replace"), lado, os.path.basename(caminho))


def foto(lado):
    """A arvore do projeto e do HOME: o conteudo e o modo de cada arquivo, o modo de cada pasta."""
    r = {}
    for rotulo in ("proj", "home"):
        raiz = lado[rotulo]
        for d, dirs, arqs in os.walk(raiz):
            dirs.sort()
            rel = os.path.relpath(d, raiz)
            if rel != ".":
                r[mascarar(f"{rotulo}/{rel}/", lado)] = "pasta %o" % (os.stat(d).st_mode & 0o777)
            for a in sorted(arqs):
                c = os.path.join(d, a)
                chave = mascarar(f"{rotulo}/{os.path.relpath(c, raiz)}", lado)
                r[chave] = "%o\n%s" % (os.stat(c).st_mode & 0o777, conteudo(c, lado))
    return r


def ambiente(home, opencode):
    env = {k: val for k, val in os.environ.items() if k not in ("PRUMO", "NO_COLOR", "COLUMNS", "LINES")}
    env.update(HOME=home, PRUMO_SEM_DETECCAO="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", TERM="xterm",
               PATH=SHIMS[opencode] + os.pathsep + os.environ.get("PATH", ""))
    if opencode.startswith("2."):  # o aviso da 2.x le a versao, que o PRUMO_SEM_DETECCAO zera: so o shim e achado
        del env["PRUMO_SEM_DETECCAO"]
        env.update(PRUMO_OPENCODE=os.path.join(SHIMS[opencode], "opencode"), PRUMO_CLAUDE=os.path.join(home, "sem-claude"))
    return env


def rodar_pty(cmd, cwd, env, roteiro, prazo=30):
    """O comando num pseudo-terminal 40x100, seguindo o roteiro [(texto esperado, teclas)]. Sem fork do
    processo do teste: serve a varias threads. Devolve (codigo, saida, o texto que nao apareceu)."""
    mestre, escravo = os.openpty()
    fcntl.ioctl(escravo, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 100, 0, 0))
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=escravo, stdout=escravo, stderr=escravo,
                            start_new_session=True, close_fds=True)
    os.close(escravo)
    lido, visto, faltou = bytearray(), 0, None
    limite_total = time.time() + 90

    def ler(espera):
        prontos, _, _ = select.select([mestre], [], [], max(0.05, espera))
        if not prontos:
            return True
        try:
            bloco = os.read(mestre, 4096)
        except OSError:
            return False
        lido.extend(bloco)
        return bool(bloco)

    try:
        for texto, teclas in roteiro:
            alvo, fim = texto.encode("utf-8"), time.time() + prazo
            while lido.find(alvo, visto) < 0 and time.time() < fim:
                if not ler(fim - time.time()):
                    break
            achado = lido.find(alvo, visto)
            if achado < 0:
                faltou = texto
                break
            visto = achado + len(alvo)
            time.sleep(0.15)
            os.write(mestre, teclas)
        while time.time() < limite_total and ler(1):
            pass
    finally:
        os.close(mestre)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    return proc.returncode, bytes(lido).decode("utf-8", "replace"), faltou


def rodar_lado(cen, kit, raiz, nome_do_lado):
    """Monta o projeto deste lado, roda os passos e devolve o que cada passo deixou: codigo, saida, erro, arvore."""
    proj, home = os.path.join(raiz, "proj"), os.path.join(raiz, "h")
    os.makedirs(proj, exist_ok=True)
    os.makedirs(home, exist_ok=True)
    lado = {"kit": kit, "proj": proj, "home": home}
    cen["projeto"](proj, home)
    if cen.get("pre_home"):
        cen["pre_home"](home)
    env = ambiente(home, cen.get("opencode", "1.19.5"))
    cwd = home if cen.get("cwd_fora") else proj
    passos = []
    for passo in cen["passos"]:
        if passo["pre"]:
            passo["pre"](proj, home)
        cmd = [sys.executable, os.path.join(kit, "atualizar.py"), *[a.replace("{proj}", proj) for a in passo["args"]]]
        if passo["roteiro"] is not None:
            codigo, saida, faltou = rodar_pty(cmd, cwd, env, passo["roteiro"])
            erro = ""
            if faltou is not None:
                saida += "\n[o roteiro esperou e nao viu: %s]" % faltou
        else:
            r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True)
            codigo, saida, erro = r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
        passos.append({"codigo": codigo, "saida": mascarar(saida, lado), "erro": mascarar(erro, lado),
                       "arvore": foto(lado)})
    return passos


def diferencas(a, b):
    """O que difere entre os passos dos dois lados, em frases curtas, e o detalhe do primeiro campo de texto."""
    achados, detalhe = [], []
    if len(a) != len(b):
        return ["numero de passos"], detalhe
    for i, (x, y) in enumerate(zip(a, b)):
        for campo in ("codigo", "saida", "erro"):
            if x[campo] != y[campo]:
                achados.append(f"passo {i}: {campo}")
                if not detalhe:
                    detalhe = list(difflib.unified_diff(str(x[campo]).splitlines(), str(y[campo]).splitlines(),
                                                        "base", "atual", lineterm="", n=0))[:14]
        for k in sorted(set(x["arvore"]) | set(y["arvore"])):
            if x["arvore"].get(k) != y["arvore"].get(k):
                achados.append(f"passo {i}: arvore {k}")
                if not detalhe:
                    detalhe = list(difflib.unified_diff(str(x["arvore"].get(k)).splitlines(),
                                                        str(y["arvore"].get(k)).splitlines(), "base", "atual",
                                                        lineterm="", n=0))[:14]
    return achados, detalhe


# ---------------------------------------------------------------------------------------------------------
# Os projetos dos cenarios
# ---------------------------------------------------------------------------------------------------------
def esc(proj, rel, texto, exe=False):
    escrever(os.path.join(proj, rel), texto, exe)


def kj(proj, dados):
    esc(proj, "spec/_fontes/kit.json", json.dumps(dados))


def cfg(proj, dados, indent=2, rel=".claude/settings.json"):
    esc(proj, rel, json.dumps(dados, indent=indent, ensure_ascii=False) + "\n")


def dia(proj, *rels):
    for r in rels:
        texto, exe = HEAD[r]
        esc(proj, r, texto, exe)


def claude(proj):
    esc(proj, "CLAUDE.md", "x\n")


def mem(home, proj):
    return os.path.join(home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj), "memory", "m.md")


def settings_com(**mudancas):
    c = copy.deepcopy(KIT_SETTINGS)
    c.update(mudancas)
    return c


TODAS_AS_PECAS = [d for d, _ in HEAD.items()]


def dia_completo(proj, home):
    """Projeto Claude com toda peca e instancia em dia: o diagnostico sai 0."""
    claude(proj)
    for d in TODAS_AS_PECAS:
        if d != ".claude/settings.json":
            dia(proj, d)
    cfg(proj, KIT_SETTINGS)
    escrever(mem(home, proj), "memoria\n")


def sem(proj, *rels):
    for r in rels:
        os.remove(os.path.join(proj, r))


def estados(proj, home):
    """Um projeto com cada estado: defasada (inclusive a que muda de nome), falta, editada em grupo, sobra, modo,
    migrar, uma feature sem devs e a peca com lacuna que o --aplicar escreve."""
    claude(proj)
    kj(proj, {"versao": "v0.2.0", "porta": "clone", "adaptadas": {"x": {"local": "0" * 40, "kit": "1" * 40}},
              "kit": "/caminho/de/outra/maquina"})
    esc(proj, "spec/_fontes/a.sh", "a v1\n")
    esc(proj, "spec/_fontes/a.test.sh", "teste de a, mudado no projeto\n")
    esc(proj, ".claude/b.py", B1)
    esc(proj, "spec/_fontes/fx/1.txt", "fx1 v1\n")
    esc(proj, "spec/_fontes/fx/velho.txt", "o kit apagou\n")
    esc(proj, "spec/_fontes/fx/__pycache__/z.pyc", "ignorado\n")
    esc(proj, "spec/_fontes/e.sh", "e\n")
    dia(proj, "spec/_fontes/o.txt", ".claude/n.sh")
    esc(proj, "spec/_fontes/hooks/pre-commit", PRE_LISTAS, exe=True)
    esc(proj, "spec/features/x.md", "# x\n```plano\nlimite: 3\n```\n")


def pre_commit_com(texto, kit_json=None):
    def monta(proj, home):
        claude(proj)
        kj(proj, kit_json or {"runtimes": ["claude"]})
        esc(proj, "spec/_fontes/hooks/pre-commit", texto, exe=True)
    return monta


def com_settings(dados, indent=2, extra=None):
    """Projeto em dia, com o settings.json do projeto trocado."""
    def monta(proj, home):
        dia_completo(proj, home)
        if isinstance(dados, str):
            esc(proj, ".claude/settings.json", dados)
        else:
            cfg(proj, dados, indent)
        if extra:
            extra(proj, home)
    return monta


def desligar(**opc):
    return lambda proj, home: kj(proj, {"runtimes": ["claude"], "opcionais": opc})


def tirar_hook(c, evento):
    c = copy.deepcopy(c)
    del c["hooks"][evento]
    return c


def hook_antigo(c, d, evento="Stop"):
    """O comando do formato de antes da 1.4.1: so a execucao, sem o teste que confere a peca."""
    c = copy.deepcopy(c)
    c["hooks"][evento][0]["hooks"][0]["command"] = f'python3 "$CLAUDE_PROJECT_DIR/{d}"'
    return c


ORFAO = hook_antigo(KIT_SETTINGS, ".claude/g.sh")
ORFAO["statusLine"] = {"type": "command", "command": '"$CLAUDE_PROJECT_DIR/.claude/s.sh"'}
SEM_ONFAILURE = copy.deepcopy(KIT_SETTINGS)
del SEM_ONFAILURE["hooks"]["PreToolUse"][0]["hooks"][0]["onFailure"]
FIACAO_OUTRO_FORMATO = copy.deepcopy(KIT_SETTINGS)
FIACAO_OUTRO_FORMATO["hooks"]["Stop"][0]["hooks"][0]["command"] = "python3 .claude/g.sh"
OUTRA_REGRA = copy.deepcopy(KIT_SETTINGS)
OUTRA_REGRA["hooks"]["PostToolUse"] = [{"matcher": "Read", "hooks": [{"type": "command", "command": "meu-leitor.sh"}]}]
DO_USUARIO = settings_com(permissions={"allow": ["Bash(meu:*)"] + ALLOW_KIT[:1], "deny": ["Bash(rm -rf:*)"]})
DO_USUARIO["hooks"] = copy.deepcopy(KIT_SETTINGS["hooks"])
DO_USUARIO["hooks"]["Notification"] = [{"hooks": [{"type": "command", "command": "meu-aviso.sh"}]}]
del DO_USUARIO["hooks"]["Stop"]
PRECOS_OK = {"gravacao": {"5m": 1.25, "1h": 2.0}, "modelos": {"claude-x": {"entrada": 1, "saida": 5, "leitura": 0.1}}}


def com_allow(allow, **perm):
    c = settings_com(permissions=dict(perm, allow=allow))
    return com_settings(c)


def so_opencode(extra=()):
    def monta(proj, home):
        os.makedirs(os.path.join(proj, ".opencode"))
        kj(proj, {"runtimes": ["opencode"]})
        for d in extra:
            if isinstance(d, tuple):
                esc(proj, d[0], d[1])
            else:
                dia(proj, d)
    return monta


def kit_json_com(texto):
    def monta(proj, home):
        esc(proj, "spec/_fontes/kit.json", texto)
        claude(proj)
        dia(proj, "spec/_fontes/o.txt")
    return monta


def feature(nome, texto):
    return lambda proj, home: esc(proj, f"spec/features/{nome}", texto)


def features(proj, home):
    claude(proj)
    kj(proj, {"runtimes": ["claude"]})
    esc(proj, "spec/features/f1.md", "# f1\n```plano\nT-1 tarefa\n```\n")
    esc(proj, "spec/features/f2.md", "# f2\n```plano\nlimite: 5\nT-1 tarefa\n```\n")
    esc(proj, "spec/features/f3.md", "# f3\n```plano\nlimite: 5\ndevs: 2\nT-1 tarefa\n```\n")
    esc(proj, "spec/features/f4.md", "# f4, concluida\nsem grafo\n")
    esc(proj, "spec/features/f5.txt", "```plano\nnao e .md\n```\n")
    esc(proj, "spec/features/sub/f6.md", "```plano\nem subpasta\n```\n")


# Os passos: o diagnostico e o --aplicar, ou o que o cenario pedir; `pre` mexe no projeto antes do passo;
# `roteiro` roda o passo num pseudo-terminal.
def p(*args, pre=None, roteiro=None):
    return {"args": list(args), "pre": pre, "roteiro": roteiro}


PADRAO = [p(), p("--aplicar")]
VOLTA = [p(), p("--aplicar"), p(), p("--aplicar")]
APLICA = "--aplicar"
FORMAS = ("clone", "pacote")
CENARIOS = []


def c(nome, projeto, passos=None, ve=(), formas=FORMAS, kit=None, sai=None, **opcoes):
    """ve: o que a saida da base tem de ter (o cenario que perde o que prova nao prende nada); sai: o codigo
    de saida da base em cada passo."""
    CENARIOS.append(dict(nome=nome, projeto=projeto, passos=passos or PADRAO, ve=ve, formas=formas, kit=kit, sai=sai,
                         **opcoes))


# --- diagnostico e --aplicar, cada estado do ORDEM ---
c("diagnostico e --aplicar: um projeto com todos os estados", estados, VOLTA,
  ve=("defasada", "falta", "editada", "sobra", "modo", "migrar", "versao fica em v0.2.0", "peca(s)", "roteiro",
      "lacunas para a IA preencher", "devs: 1", "<FRASE>"))
c("estado migrar: o pre-commit com a lista do projeto", pre_commit_com(PRE_LISTAS), ve=("migrar",))
c("estado migrar: a lista sai do historico do kit, de uma versao antiga", pre_commit_com(PRE_LISTAS_V2), ve=("migrar",))
c("estado editada: a peca core mudada, sozinha no grupo", com_settings(KIT_SETTINGS, extra=lambda pr, h:
  esc(pr, ".claude/n.sh", "nucleo\nlocal\n")), ve=("editada", "o --aplicar pergunta se troca pela do kit"))
c("estado editada: o grupo da editada espera junto", lambda pr, h: (dia_completo(pr, h), esc(pr, "spec/_fontes/a.sh", "a v1\n"),
  esc(pr, "spec/_fontes/a.test.sh", "mudada\n")), ve=("o grupo g1 espera junto", "espera o grupo g1"))
c("estado sobra: o arquivo que o kit nao tem mais", lambda pr, h: (dia_completo(pr, h),
  esc(pr, "spec/_fontes/fx/velho.txt", "velho\n")), ve=("sobra",))
c("estado defasada: a versao antiga da origem, a de antes da renomeacao inclusive", lambda pr, h: (dia_completo(pr, h),
  esc(pr, "spec/_fontes/a.sh", "a v1\n"), esc(pr, ".claude/b.py", B1)), ve=("defasada",))
c("estado falta: o sinal vale e a peca nao existe", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]})),
  ve=("falta",))
c("estado modo: igual, sem o bit de execucao", lambda pr, h: (dia_completo(pr, h), esc(pr, "spec/_fontes/e.sh", "e\n")),
  ve=("modo",))
c("em dia: saida 0 e a versao gravada", dia_completo, VOLTA, ve=("versao gravada: ", "ok "))
c("em dia, com o registro legado do kit.json", lambda pr, h: (dia_completo(pr, h), kj(pr, {
  "runtimes": ["claude"], "adaptadas": {"x": 1}, "kit": "/outra/maquina", "versao": "v0.1.0"})),
  ve=("versao gravada: ",))
c("kit.json so com a versao anterior e o projeto em dia", lambda pr, h: (dia_completo(pr, h), kj(pr, {"versao": "v0.1.0"})))
c("projeto vazio, sem spec/_fontes: so o sinal spec e o hooks ficam fora", lambda pr, h: None, ve=("fora",))
c("--projeto por flag, de outro diretorio", dia_completo, [p("--projeto", "{proj}"), p("--projeto", "{proj}", "--aplicar")],
  cwd_fora=True, ve=("projeto",))

# --- cada sinal que o sinais le, e o projeto Claude, so OpenCode e os dois ---
c("sinal claude: o CLAUDE.md na raiz", lambda pr, h: (esc(pr, "CLAUDE.md", "x\n"), esc(pr, "spec/_fontes/kit.json", "{}")),
  ve=("falta",))
c("sinal claude: um arquivo qualquer sob .claude/", lambda pr, h: (esc(pr, ".claude/commands/deploy.md", "x\n"),
  kj(pr, {})), ve=("falta",))
c("sinal claude: o .claude/ so com o que o runtime traz nao e Claude Code", lambda pr, h: (
  esc(pr, ".claude/settings.json", "{}\n"), esc(pr, ".claude/hooks/safety-net.sh", "trava\n", True),
  esc(pr, ".claude/hooks/safety-net.test.sh", "teste da trava\n"), esc(pr, ".claude/hooks/safety-net.log", "x\n"),
  esc(pr, ".claude/hooks/__pycache__/x.pyc", "x\n"), esc(pr, ".claude/.safety-net-1/x", "x\n"),
  esc(pr, ".claude/.DS_Store", "x\n"), kj(pr, {})), ve=("fora",))
c("sinal opencode: a pasta .opencode", lambda pr, h: (os.makedirs(os.path.join(pr, ".opencode")), kj(pr, {})), ve=("falta",))
c("sinal opencode: o opencode.json na raiz", lambda pr, h: (esc(pr, "opencode.json", "{}\n"), kj(pr, {})), ve=("falta",))
c("sinal spec e hooks: spec/_fontes sem a pasta hooks", lambda pr, h: (claude(pr), esc(pr, "spec/_fontes/o.txt", "o\n")),
  ve=("fora",))
c("sinal hooks: a pasta spec/_fontes/hooks no projeto", lambda pr, h: (claude(pr), esc(pr, "spec/_fontes/hooks/x", "x\n")),
  ve=("falta",))
c("runtimes na resposta: claude vence a pasta .opencode", lambda pr, h: (os.makedirs(os.path.join(pr, ".opencode")),
  claude(pr), kj(pr, {"runtimes": ["claude"]})), ve=("falta",))
c("runtimes na resposta: opencode vence o CLAUDE.md", lambda pr, h: (claude(pr), os.makedirs(os.path.join(pr, ".opencode")),
  kj(pr, {"runtimes": ["opencode"]})), ve=("falta",))
c("runtimes na resposta: os dois", lambda pr, h: kj(pr, {"runtimes": ["claude", "opencode"]}), ve=("falta",))
c("runtimes na resposta: lista vazia, o runtime nao vale", lambda pr, h: (claude(pr), kj(pr, {"runtimes": []})),
  ve=("fora",))
c("runtimes na resposta: o que nao e lista nao vale, e a deteccao fica", lambda pr, h: (claude(pr),
  kj(pr, {"runtimes": "claude"})), ve=("falta",))
c("projeto Claude e OpenCode, sem resposta: os dois pelas marcas", lambda pr, h: (claude(pr),
  os.makedirs(os.path.join(pr, ".opencode"))), ve=("falta",))
c("so OpenCode: a trava no disco traz o settings.json e a lista de casos", so_opencode([".claude/hooks/safety-net.sh"]),
  ve=("falta",))
c("so OpenCode: a instancia que existe nao se sobrescreve", so_opencode([".claude/hooks/safety-net.sh",
  (".claude/settings.json", '{"meu": 1}\n')]), ve=("falta",))
c("so OpenCode: sem a trava no disco, nenhuma instancia", so_opencode(), ve=("falta",))
c("opencode 2.x onde o opencode vale", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude", "opencode"]})),
  opencode="2.3.0", ve=("ambiente  OpenCode 2.3.0",))
c("opencode 2.x onde o opencode nao vale", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]})), opencode="2.3.0")
c("opencode 1.x onde o opencode vale", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude", "opencode"]})))

# --- peca opcional desligada ---
c("opcional desligado, com a peca no disco: fica", lambda pr, h: (dia_completo(pr, h), desligar(custo=False)(pr, h)),
  ve=("fora",))
c("opcional desligado, sem a peca no disco: nao volta", lambda pr, h: (claude(pr), desligar(custo=False, rodape=False)(pr, h)),
  ve=("fora",))
c("opcional ligado e sem resposta: a peca entra", lambda pr, h: (claude(pr), esc(pr, ".claude/ic.sh", "instancia\n"),
  kj(pr, {"opcionais": {"custo": True}})),
  ve=("falta",))
c("requer: um dos requisitos desligado, a peca entra", lambda pr, h: (claude(pr), desligar(custo=False)(pr, h)),
  ve=("falta",))
c("requer: todos desligados, a peca fica fora", lambda pr, h: (claude(pr), desligar(custo=False, rodape=False)(pr, h)),
  ve=("fora",))
c("medidor sem o precos.json: o fim cobra a tabela", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]}),
  esc(pr, ".claude/medir-consumo.py", "medidor\n")), ve=("agente    .claude/precos.json", "precos-ausente",
                                                           "o preço dos modelos falta em"))
c("medidor com o precos.json escrito: nada a cobrar", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]}),
  esc(pr, ".claude/medir-consumo.py", "medidor\n"), esc(pr, ".claude/precos.json", json.dumps(PRECOS_OK))))
c("medidor com o precos.json ilegivel, fora do formato e sem modelo", lambda pr, h: (claude(pr),
  kj(pr, {"runtimes": ["claude"]}), esc(pr, ".claude/medir-consumo.py", "medidor\n"),
  esc(pr, ".claude/precos.json", "{quebrado")), [p(), p("--aplicar"),
  p(pre=lambda pr, h: esc(pr, ".claude/precos.json", '{"gravacao": 1}')),
  p(pre=lambda pr, h: esc(pr, ".claude/precos.json", json.dumps(dict(PRECOS_OK, modelos={}))))], ve=("ilegível",))
c("medidor com o custo desligado: sem a cobranca", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"],
  "opcionais": {"custo": False}}), esc(pr, ".claude/medir-consumo.py", "medidor\n")))
c("medidor sem Claude: sem a cobranca", lambda pr, h: (kj(pr, {"runtimes": ["opencode"]}),
  esc(pr, ".claude/medir-consumo.py", "medidor\n")))

# --- hook orfao ---
c("hook orfao: o comando antigo que barra por peca fora, no hook e no statusLine",
  com_settings(ORFAO, extra=lambda pr, h: desligar(custo=False, rodape=False)(pr, h)), VOLTA,
  ve=("hook que barra, a peca .claude/g.sh esta fora", "comando que barra trocado"))
c("hook orfao: o settings.json em formato proprio fica para a mao",
  com_settings(ORFAO, 4, extra=lambda pr, h: desligar(custo=False, rodape=False)(pr, h)),
  ve=("porque o settings.json tem formato proprio: trocar o comando",))
COMANDO_PROPRIO = copy.deepcopy(ORFAO)
COMANDO_PROPRIO["hooks"]["Stop"][0]["hooks"][0]["command"] = 'python3 "$CLAUDE_PROJECT_DIR/.claude/g.sh" --meu'
c("hook orfao: o comando que nao e o antigo do modelo sai como linha para a mao",
  com_settings(COMANDO_PROPRIO, extra=desligar(custo=False)), ve=("hook aponta para peca fora",))
c("hook orfao: o comando que confere a peca nao acusa", com_settings(KIT_SETTINGS, extra=desligar(custo=False, rodape=False)),
  ve=("fora",), sai=(0, 0))
c("hook orfao: o settings.json ilegivel nao acusa e a atribuicao diz a mao", com_settings("{quebrado\n", extra=desligar(custo=False)),
  ve=("atribuicao a mao: sem .claude/settings.json legivel",))
c("hook orfao: o settings.json que nao e objeto", com_settings("[]\n", extra=desligar(custo=False)),
  ve=("atribuicao a mao: sem .claude/settings.json legivel",))

# --- hook do projeto diferente do modelo ---
c("hook do projeto: o evento sem a fiacao do kit", com_settings(tirar_hook(KIT_SETTINGS, "Stop")), VOLTA,
  ve=("sem fiacao, ligar .claude/g.sh em Stop", "fiacao ligada"))
c("hook do projeto: a fiacao em outro formato de comando conta como ligada", com_settings(FIACAO_OUTRO_FORMATO), sai=(0, 0))
c("hook do projeto: a trava sem o onFailure block", com_settings(SEM_ONFAILURE), VOLTA,
  ve=("trava sem a forma que barra", "trava com a forma que barra"))
c("hook do projeto: em formato proprio, a fiacao fica para a mao com o trecho a colar",
  com_settings(tirar_hook(KIT_SETTINGS, "Stop"), 4), ve=("colar em hooks.Stop",))
c("hook do projeto: a trava sem o onFailure, em formato proprio", com_settings(SEM_ONFAILURE, 4),
  ve=('"onFailure": "block"',))
c("hook do projeto: o evento tem regra de outro matcher, a fiacao entra em regra nova", com_settings(OUTRA_REGRA), VOLTA,
  ve=("sem fiacao, ligar .claude/b.py em PostToolUse",))
c("hook do projeto: a peca fora nao pede fiacao", com_settings(tirar_hook(KIT_SETTINGS, "Stop"),
  extra=desligar(custo=False)), ve=("fora",), sai=(0, 0))
c("hook do projeto: o settings.json do kit ausente", com_settings(tirar_hook(KIT_SETTINGS, "Stop")), kit=lambda k, f:
  os.remove(os.path.join(k, "pecas/claude/settings.json")))

# --- allow devido ---
c("allow devido: o settings.json sem o allow da peca presente", com_allow(["Bash(node .opencode/c.js)", "Bash(meu:*)"]),
  VOLTA, ve=('falta o allow do kit para .claude/g.sh; o --aplicar poe "Bash(sh .claude/g.sh:*)"',
             'allow do kit posto, "Bash(sh .claude/g.sh:*)"'))
for forma in ("Bash(sh .claude/g.sh)", "Bash(sh ./.claude/g.sh *)", 'Bash(sh "$CLAUDE_PROJECT_DIR/.claude/g.sh")',
              "Bash(sh .claude/g.sh*)", "Bash(sh:*)", "Bash(sh .claude/*)", "Bash", "Bash(*)"):
    c(f"allow devido: a regra {forma} do projeto alcanca o script", com_allow(
      [forma] + [r for r in ALLOW_KIT if ".claude/g.sh" not in r]), sai=(0, 0))
c("allow devido: o caminho absoluto do projeto", lambda pr, h: com_allow(["Bash(sh %s/.claude/g.sh:*)" % pr] + ALLOW_KIT[1:])(pr, h),
  sai=(0, 0))
c("allow devido: o allow de outro comando ou de outra ferramenta nao alcanca", com_allow(["Bash(python3:*)", "Edit(.claude/g.sh)"]),
  ve=("falta o allow do kit para .claude/g.sh",))
c("allow devido: o deny amplo que alcanca o script, e o allow nao entra", com_allow([], deny=["Bash(sh:*)", "Bash(python3:*)", "Bash(node:*)"]),
  sai=(0, 0))
c("allow devido: o ask que alcanca o script", com_allow([r for r in ALLOW_KIT if ".claude/g.sh" not in r],
  ask=["Bash(sh ./.claude/g.sh)"]), sai=(0, 0))
c("allow devido: o deny de outra ferramenta nao recusa", com_allow([], deny=["Edit(.claude/g.sh)"]),
  ve=("falta o allow do kit para .claude/g.sh",))
c("allow devido: o settings.json sem permissions", com_settings({"attribution": OCULTA, "hooks": KIT_SETTINGS["hooks"],
  "statusLine": KIT_SETTINGS["statusLine"]}), ve=("falta o allow do kit",))
c("allow devido: o allow que nao e lista fica para a mao", com_settings(dict(KIT_SETTINGS, permissions={"allow": "x"})))
c("allow devido: em formato proprio, o trecho a colar", com_settings(settings_com(permissions={"allow": []}), 4),
  ve=("colar em permissions.allow",))
c("allow devido: a peca que falta espera a copia", com_settings(settings_com(permissions={"allow": []}), extra=lambda pr, h:
  sem(pr, ".claude/g.sh")), VOLTA, ve=("falta",))
c("allow devido: o opcional desligado, com a peca no disco, nao deve o allow dela", com_settings(
  settings_com(permissions={"allow": []}), extra=desligar(custo=False)), ve=("falta o allow do kit para .claude/b.py",))
c("allow devido: a instancia de opcional desligado nao deve allow", com_settings(settings_com(permissions={"allow": []}),
  extra=lambda pr, h: desligar(custo=False)(pr, h)), ve=("fora",))
c("allow devido: a instancia presente de opcional ligado deve", com_settings(settings_com(permissions={"allow": []})),
  ve=('Bash(sh .claude/ic.sh)',))
c("allow devido: o kit sem o settings.json", com_allow([]), kit=lambda k, f: os.remove(os.path.join(k, "pecas/claude/settings.json")))

# --- o settings.json do usuario: o allow, a negacao e o hook proprios ficam ---
c("settings do usuario: o allow, a negacao e o hook proprios ficam", com_settings(DO_USUARIO), VOLTA,
  ve=("sem fiacao, ligar .claude/g.sh em Stop",))
c("settings do usuario: em formato proprio, nada se regrava", com_settings(DO_USUARIO, 4), ve=("a mao",))
c("settings do usuario: a atribuicao pendente se acerta, o resto fica", com_settings(
  {"meu": 1, "permissions": {"allow": ["Bash(meu:*)"], "deny": ["Read(.secreto)"]}, "hooks": DO_USUARIO["hooks"]}), VOLTA,
  ve=("atribuicao pendente", "atribuicao aplicada"))

# --- atribuicao ---
c("atribuicao: o settings.json sem o attribution", com_settings(dict(KIT_SETTINGS, attribution={"commit": "x", "pr": "y"})),
  VOLTA, ve=("atribuicao pendente",))
c("atribuicao: o settings.json em formato proprio", com_settings(dict(KIT_SETTINGS, attribution={}), 4),
  ve=("atribuicao a mao",))
c("atribuicao: o Claude Code sem settings.json", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]})), ve=("falta",))

# --- pre-commit com a lista do projeto ---
KJ_GIT = {"runtimes": ["claude"], "git": {"naoversionar": ["minha-pasta/"], "ignorar": True}}
c("pre-commit: as listas do projeto viram ajuste do kit.json, sem repetir o que ja esta la",
  pre_commit_com(PRE_LISTAS, KJ_GIT), VOLTA, ve=("migrar",))
c("pre-commit: edicao fora das listas e editada, e o --aplicar a mantem", pre_commit_com(PRE_EDITADA),
  ve=("editada", "mantida: fica desatualizada"))
c("pre-commit: editada com lista, o --aceitar leva a lista ao kit.json e troca", pre_commit_com(PRE_EDITADA_LISTAS),
  [p(), p("--aceitar")], ve=("backup",))
c("pre-commit: editada com lista, o --trocar", pre_commit_com(PRE_EDITADA_LISTAS),
  [p("--trocar", "spec/_fontes/hooks/pre-commit")], ve=("backup",))
c("pre-commit: o kit.json do projeto com o git de outra forma", pre_commit_com(PRE_LISTAS, {"git": "x"}), VOLTA)

# --- feature sem devs ---
c("feature sem devs: ganha devs: 1 no --aplicar; a com devs, a concluida e a que nao e .md ficam", features, VOLTA,
  ve=("falta devs: 1", "devs: 1 (grafo sem a pergunta de devs"))
c("feature sem devs: o kit sem o validador", features, kit=lambda k, f: os.remove(os.path.join(k, "pecas/scripts/verificar-plano.sh")),
  ve=("falta",))
c("feature sem devs: o projeto sem a pasta spec/features", lambda pr, h: (claude(pr), kj(pr, {"runtimes": ["claude"]})))

# --- kit.json invalido ---
for rotulo, texto in (("json quebrado", "{quebrado\n"), ("lista", "[]\n"), ("nulo", "null\n"), ("vazio", "\n")):
    c(f"kit.json invalido: {rotulo}", kit_json_com(texto), ve=("corrija ou apague", "kit-json-invalido"))
c("kit.json ausente e projeto novo", lambda pr, h: (claude(pr), os.makedirs(os.path.join(pr, "spec/_fontes"))))

# --- --aceitar e --trocar ---
c("--aceitar troca toda editada e apaga as sobras", estados, [p("--aceitar")], ve=("backup",))
c("--trocar com o caminho relativo", estados, [p("--trocar", "spec/_fontes/a.test.sh")], ve=("backup",))
c("--trocar com o caminho ./", estados, [p("--trocar", "./spec/_fontes/a.test.sh")], ve=("backup",))
c("--trocar com o caminho absoluto", estados, [p("--trocar", "{proj}/spec/_fontes/a.test.sh")], ve=("backup",))
c("--trocar na sobra", estados, [p("--trocar", "spec/_fontes/fx/velho.txt")], ve=("backup",))
c("--trocar de varias", estados, [p("--trocar", "spec/_fontes/a.test.sh", "--trocar", "spec/_fontes/fx/velho.txt")],
  ve=("backup",))
c("--trocar do que nao e editada nem sobra", estados, [p("--trocar", "spec/_fontes/nao-existe.sh"),
  p("--trocar", "spec/_fontes/o.txt", "--aplicar")], ve=("não é peça editada nem sobra",))
c("--trocar, com o backup que nao pode ser gravado: nada se troca", estados, [p("--trocar", "spec/_fontes/a.test.sh")],
  ve=("nao pôde ser gravado",), pre_home=lambda h: esc(h, "backups-ia", "um arquivo, nao uma pasta\n"))
c("--escolhas e --aplicar sem terminal", estados, [p("--escolhas"), p("--escolhas", "--aplicar")])
c("a ajuda e a flag invalida", lambda pr, h: None, [p("--ajuda"), p("-h"), p("--nao-existe")],
  ve=("Uso:", "não conheço: --nao-existe"), sai=(2, 0, 2), sem_texto=True)

# --- kit sujo, git que falha e as formas do pacote ---
c("kit sujo: mudanca nao commitada em peca do manifesto recusa o --aplicar", dia_completo,
  [p(), p("--aplicar"), p("--trocar", "spec/_fontes/a.test.sh")], kit=lambda k, f: escrever(
      os.path.join(k, "a.sh"), "a v3\nmexida sem commit\n"), ve=("nao bate com",))
c("kit sujo: a sujeira fora do manifesto nao bloqueia", dia_completo, kit=lambda k, f: escrever(
    os.path.join(k, "nota.txt"), "rascunho\n"), ve=("versao gravada",))
c("kit sujo: o nome com espaco e acento numa pasta do manifesto", dia_completo, kit=lambda k, f: escrever(
    os.path.join(k, "fx", "anotação do dia.txt"), "rascunho\n"), formas=("clone",), ve=("anotação do dia.txt",))
c("kit com o git que falha: --aplicar recusa e diz que nao deu para conferir", dia_completo,
  kit=lambda k, f: escrever(os.path.join(k, ".git", "index"), "isto nao e um indice do git"), formas=("clone",),
  ve=("não deu para conferir",))
c("pacote: sem o historico/pecas.json o pacote esta incompleto", dia_completo,
  kit=lambda k, f: os.remove(os.path.join(k, "historico", "pecas.json")), formas=("pacote",), ve=("pacote incompleto",))
c("pacote: sem o package.json o pacote esta incompleto", dia_completo,
  kit=lambda k, f: os.remove(os.path.join(k, "package.json")), formas=("pacote",), ve=("pacote incompleto",))
c("pacote: o historico/pecas.json ilegivel", dia_completo,
  kit=lambda k, f: escrever(os.path.join(k, "historico", "pecas.json"), "{quebrado"), formas=("pacote",),
  ve=("pacote incompleto",))
c("pacote: o historico/pecas.json com pecas que nao e objeto", dia_completo,
  kit=lambda k, f: escrever(os.path.join(k, "historico", "pecas.json"), '{"pecas": []}'), formas=("pacote",),
  ve=("pacote incompleto",))
c("pacote: o package.json sem version", dia_completo,
  kit=lambda k, f: escrever(os.path.join(k, "package.json"), "{}"), formas=("pacote",), ve=("pacote incompleto",))
c("pacote dentro de outro repositorio git: vale o historico do pacote", estados, VOLTA, kit=lambda k, f: None,
  formas=("pacote",), kit_em_repo=True, ve=("defasada",))
c("kit sem o bloco instancias no manifesto", estados, kit=lambda k, f: escrever(
    os.path.join(k, "maquina.json"), json.dumps({"pecas": [{kk: pp[kk] for kk in CHAVES_DO_MANIFESTO if kk in pp}
                                                           for pp in PECAS]})), ve=("defasada",))

# --- o terminal: a pergunta peca por peca, o cancelamento e o fim do fio ---
def para_o_terminal(proj, home):
    claude(proj)
    kj(proj, {"runtimes": ["claude"]})
    dia(proj, ".claude/n.sh")
    esc(proj, "spec/_fontes/o.txt", "o\nlocal\n")
    esc(proj, ".claude/n.sh", "nucleo\nlocal\n")
    esc(proj, "spec/_fontes/fx/1.txt", "fx1 v2\n")
    esc(proj, "spec/_fontes/fx/2.txt", "fx2\n")
    esc(proj, "spec/_fontes/fx/velho.txt", "velho\n")
    esc(proj, "spec/_fontes/a.sh", "a v1\n")


ESCOLHAS = ("Mudar alguma escolha anterior", b"\n")
c("terminal: o diagnostico no fio", estados, [p(roteiro=[])], ve=("Projeto conferido", "Diagnóstico"))
c("terminal: o --aplicar pergunta peca por peca, troca uma, mantem outra e apaga a sobra", para_o_terminal,
  [p("--aplicar", roteiro=[ESCOLHAS, ("Trocar spec/_fontes/o.txt", b"\x1b[B\r"), ("Trocar .claude/n.sh", b"\r"),
                           ("Apagar spec/_fontes/fx/velho.txt", b"\r")])], ve=("manter a minha", "peças aplicadas", "Revisão necessária"))
c("terminal: Ctrl-C na pergunta cancela, sai 130 e nada se troca", para_o_terminal,
  [p("--aplicar", roteiro=[ESCOLHAS, ("Trocar spec/_fontes/o.txt", b"\x03")])], ve=("cancelado nas perguntas",))
c("terminal: o --aceitar nao pergunta peca", para_o_terminal, [p("--aceitar", roteiro=[ESCOLHAS])])
c("terminal: o --trocar de uma peca, as outras perguntam", para_o_terminal,
  [p("--trocar", ".claude/n.sh", roteiro=[ESCOLHAS, ("Trocar spec/_fontes/o.txt", b"\r"),
                                           ("Apagar spec/_fontes/fx/velho.txt", b"\x1b[B\r")])])
c("terminal: o --escolhas, sem mudar nada, e o diagnostico depois", estados, [p("--escolhas", roteiro=[ESCOLHAS])],
  ve=("Mudar alguma escolha anterior",))
INSTALAR_FALSO = ("import json, os, sys\n"
                  "p = sys.argv[sys.argv.index('--projeto') + 1]\n"
                  "f = os.path.join(p, 'spec', '_fontes', 'kit.json')\n"
                  "d = json.load(open(f))\n"
                  "d['git'] = {'ignorar': True}\n"
                  "open(f, 'w').write(json.dumps(d))\n"
                  "print('instalar falso:', ' '.join(a for a in sys.argv[1:] if a.startswith('--')))\n")
c("terminal: o --escolhas respondido sim reabre pelo instalar, e a linha de escolhas le o kit.json novo",
  para_o_terminal, [p("--escolhas", roteiro=[("Mudar alguma escolha anterior", b"\x1b[B\r")])],
  kit=lambda k, f: escrever(os.path.join(k, "instalar.py"), INSTALAR_FALSO),
  ve=("instalar falso: --projeto --reconfigurar --pelo-atualizar", "ignorar sim"))
c("terminal: o projeto em dia e o fim do fio", dia_completo, [p("--aplicar", roteiro=[ESCOLHAS]), p(roteiro=[])],
  ve=("Projeto conferido",))
c("terminal: o kit sujo recusa no fio", dia_completo, [p("--aplicar", roteiro=[ESCOLHAS])],
  kit=lambda k, f: escrever(os.path.join(k, "a.sh"), "a v3\nmexida sem commit\n"), ve=("Projeto conferido",))
c("terminal: o kit.json invalido para antes do fio", kit_json_com("{quebrado\n"), [p(roteiro=[])], ve=("corrija ou apague",))
c("terminal: a fiacao que falta, ligada no fio", com_settings(tirar_hook(KIT_SETTINGS, "Stop")),
  [p("--aplicar", roteiro=[ESCOLHAS])], ve=("Projeto conferido",))

# Os mutantes que reprovam o teste: um mexe numa copia do kit atual; dois mexem no resultado do lado atual
c("mutantes: o --aplicar poe no settings.json o allow e a fiacao que o projeto nao tinha",
  com_settings(tirar_hook(settings_com(permissions={"allow": ["Bash(meu:*)"]}), "Stop")),
  ve=("allow do kit posto", "fiacao ligada"))


# ---------------------------------------------------------------------------------------------------------
# Os carregadores: o acoes, o remocao e o instalar carregam o atualizar.py por importlib, dentro do processo
# ---------------------------------------------------------------------------------------------------------
CARREGADOR = r'''
import importlib.util, io, json, os, sys
kit, proj = sys.argv[1], sys.argv[2]


def carregar(nome):
    spec = importlib.util.spec_from_file_location(nome, os.path.join(kit, "atualizar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def principal(modulo, argv):  # como o acoes: o main com `resultado`, a saida capturada
    antiga, captura, resultado = sys.stdout, io.StringIO(), {}
    try:
        sys.stdout = captura
        codigo = modulo.main(argv, resultado=resultado)
    finally:
        sys.stdout = antiga
    return dict(resultado, codigo=codigo, saida=captura.getvalue())


out = {"main_diagnostico": principal(carregar("atualizar_kit"), ["--projeto", proj]),
       "main_aplicar": principal(carregar("atualizar_kit"), ["--aplicar", "--projeto", proj]),
       "main_de_novo": principal(carregar("atualizar_kit"), ["--aplicar", "--projeto", proj])}
r = carregar("atualizar_kit")  # como o remocao: blob, historico, nome e texto_do_blob
hist = sorted(r.historico("a.sh"))
out["blob"] = r.blob(os.path.join(kit, "a.sh"))
out["historico"] = hist
out["historico_do_que_nao_existe"] = sorted(r.historico("nao-existe.sh"))
out["nome"] = [r.nome(proj, os.path.join(proj, "spec", "_fontes", "a.sh")),
               r.nome(proj, os.path.join(os.path.expanduser("~"), "x", "y")), r.nome(proj, "/fora/do/projeto")]
out["texto_do_blob"] = [r.texto_do_blob(h) for h in hist] + [r.texto_do_blob(x) for x in ("nao-e-hash", "0" * 40, "a" * 40)]
modulo = carregar("atualizar_kit_check")  # como o instalar: GIT e sujas ou alteradas
out["GIT"] = modulo.GIT
try:
    out["sujas"] = modulo.sujas(com_instancias=True) if modulo.GIT else modulo.alteradas()
except Exception as e:
    out["sujas"] = ["erro", type(e).__name__]
out["sujas_sem_instancias"] = modulo.sujas() if modulo.GIT else None
print(json.dumps(out, sort_keys=True, ensure_ascii=False))
'''


def carregador(forma, lado_nome, sujo, raiz, modelos):
    base = os.path.join(raiz, f"l{forma[0]}{int(sujo)}", lado_nome)
    kit = copiar_kit(modelos[forma], os.path.join(base, "kit"), BASE if lado_nome == "v" else ATUAL)
    if sujo:
        escrever(os.path.join(kit, "a.sh"), "a v3\nmexida sem commit\n")
    proj, home = os.path.join(base, "proj"), os.path.join(base, "h")
    os.makedirs(home)
    os.makedirs(proj)
    estados(proj, home)
    lado = {"kit": kit, "proj": proj, "home": home}
    r = subprocess.run([sys.executable, "-c", CARREGADOR, kit, proj], cwd=proj, env=ambiente(home, "1.19.5"),
                       capture_output=True)
    return [{"codigo": r.returncode, "saida": mascarar(r.stdout.decode("utf-8", "replace"), lado),
             "erro": mascarar(r.stderr.decode("utf-8", "replace"), lado), "arvore": foto(lado)}]


# ---------------------------------------------------------------------------------------------------------
# A execucao
# ---------------------------------------------------------------------------------------------------------
SHIMS = {}


def principal():
    raiz = tempfile.mkdtemp(prefix="c")  # curto: o caminho entra na saida, e o terminal envolve a linha
    try:
        executar(raiz)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def executar(raiz):
    with open(BASE, "rb") as f:
        dados = f.read()
    conferir("a base e o atualizar.py de 9c3af29, byte a byte", hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()
             == BLOB_DA_BASE)
    for versao in ("1.19.5", "2.3.0"):  # o opencode da maquina nao entra: um shim na frente do PATH
        SHIMS[versao] = os.path.join(raiz, "bin-" + versao)
        escrever(os.path.join(SHIMS[versao], "opencode"), f"#!/bin/sh\necho {versao}\n", exe=True)
    modelos = montar_modelo(os.path.join(raiz, "m"))
    kits = {}
    for forma in FORMAS:
        kits[(forma, "v")] = copiar_kit(modelos[forma], os.path.join(raiz, "k" + forma[0], "v"), BASE)
        kits[(forma, "a")] = copiar_kit(modelos[forma], os.path.join(raiz, "k" + forma[0], "a"), ATUAL)
    kits[("clone", "c")] = copiar_kit(modelos["clone"], os.path.join(raiz, "kc", "c"), BASE)  # o controle: base nos dois

    def tarefa(idx, cen, forma, lado_nome):
        base = os.path.join(raiz, f"{forma[0]}{idx:02d}", lado_nome)
        kit = kits[(forma, lado_nome)]
        if cen["kit"] or cen.get("kit_em_repo"):
            destino = os.path.join(base, "fora", "kit") if cen.get("kit_em_repo") else os.path.join(base, "kit")
            if cen.get("kit_em_repo"):
                os.makedirs(os.path.join(base, "fora"))
                git(os.path.join(base, "fora"), "init", "-q")
            kit = copiar_kit(modelos[forma], destino, ATUAL if lado_nome == "a" else BASE)
            if cen["kit"]:
                cen["kit"](kit, forma)
        return rodar_lado(cen, kit, base, lado_nome)

    pedidos = []  # (chave, funcao, args)
    por_nome = {}
    for idx, cen in enumerate(CENARIOS):
        por_nome[cen["nome"]] = idx
        for forma in cen["formas"]:
            for lado_nome in ("v", "a"):
                pedidos.append(((idx, forma, lado_nome), tarefa, (idx, cen, forma, lado_nome)))
    idx_estados = por_nome["diagnostico e --aplicar: um projeto com todos os estados"]
    pedidos.append((("controle", "clone", "c"), tarefa, (98, CENARIOS[idx_estados], "clone", "c")))
    for forma in FORMAS:
        for sujo in (False, True):
            for lado_nome in ("v", "a"):
                pedidos.append((("carregadores", forma, sujo, lado_nome), carregador, (forma, lado_nome, sujo, raiz, modelos)))
    resultados, erros = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
        futuros = {pool.submit(f, *a): k for k, f, a in pedidos}
        for fut in concurrent.futures.as_completed(futuros):
            try:
                resultados[futuros[fut]] = fut.result()
            except Exception as e:  # um cenario que quebra reprova so a si mesmo
                erros[futuros[fut]] = "%s: %s" % (type(e).__name__, str(e)[:300])

    def mostrar(achados, detalhe):
        for linha in achados[:6]:
            print("         " + linha)
        for linha in detalhe[:14]:
            print("         " + linha[:200])

    codigos = set()
    for idx, cen in enumerate(CENARIOS):
        for forma in cen["formas"]:
            nome = f"{forma}: {cen['nome']}"
            ks = [(idx, forma, "v"), (idx, forma, "a")]
            if any(k in erros for k in ks):
                conferir(nome + " (o cenario quebrou)", False)
                print("         " + "; ".join(erros[k] for k in ks if k in erros))
                continue
            velho, atual = resultados[ks[0]], resultados[ks[1]]
            codigos.update(passo["codigo"] for passo in velho)
            # sem_texto: a ajuda muda de proposito; compara o codigo e a arvore, e o texto que o cenario prova e o da atual
            if cen.get("sem_texto"):
                velho_cmp = [dict(x, saida="", erro="") for x in velho]
                atual_cmp = [dict(x, saida="", erro="") for x in atual]
            else:
                velho_cmp, atual_cmp = velho, atual
            achados, detalhe = diferencas(velho_cmp, atual_cmp)
            texto = "".join(passo["saida"] + passo["erro"] for passo in (atual if cen.get("sem_texto") else velho))
            faltou = [t for t in cen["ve"] if t not in texto]
            if cen["sai"] is not None and [passo["codigo"] for passo in velho] != list(cen["sai"]):
                faltou.append("saida %s" % (list(cen["sai"]),))
            if os.environ.get("DEPURAR") == "resumo":
                print("         saidas %s" % [passo["codigo"] for passo in velho])
            if os.environ.get("DEPURAR") and os.environ["DEPURAR"] in cen["nome"]:  # DEPURAR=<trecho do nome>: a saida da base
                for i, passo in enumerate(velho):
                    print(f"--- {nome}, passo {i}, saida {passo['codigo']}\n{passo['saida']}{passo['erro']}")
            for ruim in ("Traceback", "o roteiro esperou"):  # o cenario que quebra ou perde o roteiro nao prende nada
                if ruim in texto:
                    faltou.append("sem " + ruim)
            conferir(nome, not achados and not faltou)
            if achados or faltou:
                mostrar(achados, detalhe)
                for t in faltou:
                    print("         o cenario nao exercita: %r" % t)

    # O controle: a base nos dois lados nao difere, e entao o que o teste acusa e diferenca de codigo
    achados, detalhe = diferencas(resultados[(idx_estados, "clone", "v")], resultados[("controle", "clone", "c")])
    conferir("controle: a base contra a base, no mesmo cenario, nao difere em nada", not achados)
    mostrar(achados, detalhe)

    # Saida 0 e 1, e os codigos de erro de uso e de cancelamento
    conferir("os cenarios cobrem a saida 0, 1, 2 e 130", {0, 1, 2, 130} <= codigos)

    # O terminal e o pipe: cada um cobre o seu modo
    conferir("os cenarios cobrem o terminal e o pipe", any(p_["roteiro"] is not None for cen in CENARIOS for p_ in cen["passos"])
             and any(p_["roteiro"] is None for cen in CENARIOS for p_ in cen["passos"]))

    # O settings.json do usuario: o allow, a negacao e o hook proprios ficam depois do --aplicar
    for forma in FORMAS:
        res = resultados[(por_nome["settings do usuario: o allow, a negacao e o hook proprios ficam"], forma, "a")]
        depois = json.loads(res[-1]["arvore"]["proj/.claude/settings.json"].split("\n", 1)[1])
        conferir(f"{forma}: o allow, a negacao e o hook do usuario ficam no settings.json depois do --aplicar",
                 "Bash(meu:*)" in depois["permissions"]["allow"] and "Bash(rm -rf:*)" in depois["permissions"]["deny"]
                 and depois["hooks"]["Notification"][0]["hooks"][0]["command"] == "meu-aviso.sh"
                 and "Stop" in depois["hooks"])

    # Os carregadores: o mesmo nos dois lados, no kit limpo e no kit sujo
    for forma in FORMAS:
        for sujo in (False, True):
            nome = f"{forma}: os carregadores leem o mesmo nos dois lados, no kit {'sujo' if sujo else 'limpo'}"
            ks = [("carregadores", forma, sujo, "v"), ("carregadores", forma, sujo, "a")]
            if any(k in erros for k in ks):
                conferir(nome + " (quebrou)", False)
                print("         " + "; ".join(erros[k] for k in ks if k in erros))
                continue
            velho, atual = resultados[ks[0]], resultados[ks[1]]
            achados, detalhe = diferencas(velho, atual)
            try:
                lido = json.loads(velho[0]["saida"])
                completo = (all(k in lido for k in ("main_diagnostico", "main_aplicar", "main_de_novo", "blob", "historico",
                                                    "nome", "texto_do_blob", "GIT", "sujas"))
                            and lido["GIT"] is (forma == "clone") and bool(lido["historico"])
                            and "pendentes" in lido["main_aplicar"] and bool(lido["sujas"]) == sujo)
            except ValueError:
                completo = False
            conferir(nome, not achados and completo and velho[0]["codigo"] == 0 and not velho[0]["erro"])
            mostrar(achados, detalhe)
            if not completo:
                print("         o carregador nao devolveu o esperado: " + (velho[0]["saida"] + velho[0]["erro"])[:300])

    mascara()
    mutantes(raiz, modelos, resultados, por_nome)


# ---------------------------------------------------------------------------------------------------------
# A mascara e os mutantes
# ---------------------------------------------------------------------------------------------------------
def mascara():
    a = {"kit": "/x/v/kit", "proj": "/x/v/proj", "home": "/x/v/h"}
    b = {"kit": "/x/a/kit", "proj": "/x/a/proj", "home": "/x/a/h"}
    modelo = ("kit %s, projeto %s, backup %s/backups-ia/prumo-atualizacao-proj-%s.tgz, "
              "memoria ~/.claude/projects/%s/memory/m.md")
    texto_a = modelo % (a["kit"], a["proj"], a["home"], "20261204-101500", "-x-v-proj")
    texto_b = modelo % (b["kit"], b["proj"], b["home"], "20261204-102233", "-x-a-proj")
    kit_json = '{"versao": "%s", "atualizado_em": "%s", "porta": "clone"}'
    conferir("mascara: so tem os seis itens da lista fechada (o quinto entrou com a instancia, o sexto com a frase curta)", len(MASCARA) == 6)
    conferir("mascara: o caminho do kit, do projeto e do HOME, a memoria em slug e a hora do backup nao contam",
             mascarar(texto_a, a) == mascarar(texto_b, b))
    conferir("mascara: o versao e o atualizado_em do kit.json nao contam",
             mascarar(kit_json % ("v0.3.0", "2026-12-04"), a, "kit.json")
             == mascarar(kit_json % ("v0.3.1-2-gabc", "2026-12-05"), b, "kit.json"))
    conferir("mascara: o resto do kit.json conta (a porta, e a chave que falta)",
             mascarar(kit_json % ("v1", "d"), a, "kit.json")
             != mascarar((kit_json % ("v1", "d")).replace("clone", "npm"), b, "kit.json")
             and mascarar('{"versao": "v1"}', a, "kit.json") != mascarar('{"versao": "v1", "porta": "clone"}', b, "kit.json")
             and mascarar('{"versao": "v1"}', a, "kit.json") != mascarar('{"atualizado_em": "v1"}', b, "kit.json"))
    conferir("mascara: o versao fora do kit.json conta, na saida e noutro arquivo",
             mascarar("versao gravada: v0.3.0", a) != mascarar("versao gravada: v0.3.1", b)
             and mascarar(kit_json % ("v1", "d"), a, "outro.json") != mascarar(kit_json % ("v2", "d"), b, "outro.json"))
    conferir("mascara: uma letra trocada numa mensagem conta",
             mascarar("versao gravada: v1", a) != mascarar("versao gravadx: v1", b))
    conferir("mascara: um caminho que nao e de nenhum lado conta",
             mascarar("em /outro/lugar/proj", a) != mascarar("em /outro/sitio/proj", b))
    conferir("mascara: o nome do backup que nao e hora conta",
             mascarar("prumo-atualizacao-proj-20261204-101500.tgz", a)
             != mascarar("prumo-atualizacao-outro-20261204-101500.tgz", b))


MENSAGENS = [("versao gravada: ", "versao gravadx: ")]


def tirar_do_settings(passos, o_que):
    """O resultado do lado atual sem um allow ou sem um hook no settings.json que o --aplicar escreveu."""
    mutado = copy.deepcopy(passos)
    chave = "proj/.claude/settings.json"
    modo, texto = mutado[-1]["arvore"][chave].split("\n", 1)
    dados = json.loads(texto)
    if json.dumps(dados, indent=2, ensure_ascii=False) + "\n" != texto:
        return None
    if o_que == "allow":
        dados["permissions"]["allow"].pop()
    else:
        evento = next(e for e, regras in dados["hooks"].items() if regras)
        dados["hooks"][evento][-1]["hooks"].pop()
    mutado[-1]["arvore"][chave] = modo + "\n" + json.dumps(dados, indent=2, ensure_ascii=False) + "\n"
    return mutado


def mutantes(raiz, modelos, resultados, por_nome):
    # 1. Uma copia do kit atual, com uma letra trocada numa mensagem achada em qualquer .py dela
    idx = por_nome["em dia: saida 0 e a versao gravada"]
    kit = copiar_kit(modelos["clone"], os.path.join(raiz, "m01", "a", "kit"), ATUAL)
    achado = None
    for pasta, dirs, arquivos in os.walk(kit):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for arq in sorted(arquivos):
            if not arq.endswith(".py"):
                continue
            caminho = os.path.join(pasta, arq)
            with open(caminho, encoding="utf-8") as f:
                texto = f.read()
            for certo, errado in MENSAGENS:
                if certo in texto:
                    with open(caminho, "w", encoding="utf-8") as f:
                        f.write(texto.replace(certo, errado))
                    achado = (os.path.relpath(caminho, kit), certo, errado)
    conferir("mutante 1: o trecho da mensagem se acha em um .py da copia do kit atual"
             + (" (%s: %r)" % (achado[0], achado[1]) if achado else ""), achado is not None)
    if achado:
        mutado = rodar_lado(CENARIOS[idx], kit, os.path.join(raiz, "m01", "a"), "a")
        achados, _ = diferencas(resultados[(idx, "clone", "v")], mutado)
        conferir("mutante 1: a letra trocada numa mensagem reprova o teste (%s)" % (achados[0] if achados else "sem diferenca"),
                 any("saida" in x for x in achados))
    # 2 e 3. O lado atual sem um allow e sem um hook no settings.json escrito
    idx = por_nome["mutantes: o --aplicar poe no settings.json o allow e a fiacao que o projeto nao tinha"]
    velho, atual = resultados[(idx, "clone", "v")], resultados[(idx, "clone", "a")]
    conferir("mutantes 2 e 3: sem mutacao, os dois lados escrevem o mesmo settings.json", not diferencas(velho, atual)[0])
    for o_que, rotulo in (("allow", "sem um allow"), ("hook", "sem um hook")):
        mutado = tirar_do_settings(atual, o_que)
        if mutado is None:
            conferir(f"mutante: o lado atual {rotulo} no settings.json escrito (o arquivo nao esta no formato esperado)", False)
            continue
        achados, _ = diferencas(velho, mutado)
        conferir(f"mutante: o lado atual {rotulo} no settings.json escrito reprova o teste "
                 f"({achados[0] if achados else 'sem diferenca'})", any("settings.json" in x for x in achados))


principal()
print(f"atualizar-caracterizacao: {len(falhas)} falha(s) em {time.time() - INICIO:.0f}s")
sys.exit(1 if falhas else 0)
