#!/usr/bin/env python3
"""O atualizar tira do OpenCode a lacuna de modelo que o projeto antigo traz.

A 1.6.2 deixava `<MODELO_PRINCIPAL>`, `<MODELO_LEVE>` e `<MODELO_PLENO>` no opencode.json e nos agentes, e com o
marcador o OpenCode não começa. O `--aplicar` faz o mesmo que a etapa `modelos` do instalar, pela mesma função: tira
a linha, ou grava o modelo que o kit.json guarda, e não mexe no que a pessoa escreveu. Sem `--aplicar`, ele diz o
que vai fazer e sai 1. Só vale para o OpenCode.

O projeto é instalado de verdade, com HOME e git isolados, e volta ao estado da 1.6.2 com as peças do kit, que
trazem os marcadores. Uso: MODELOS_KIT=<raiz de um kit> python3 tests/atualizar-modelos.test.py (o padrão é este
kit; a prova de mutação aponta para uma cópia mutada).

Só as linhas do marcador mudam, byte a byte, em LF e CRLF; a gravação nunca esvazia o arquivo; o arquivo que
falha não para os outros; o marcador entre aspas, com comentário ou em arquivo com BOM também é visto; e Ctrl+C
numa pergunta, do atualizar ou do instalar que ele chama, cancela
com 130. Fecha com o fim do terminal: com aviso na tela, ele não diz "nada pendente", e
conta os avisos.
"""
import builtins
import contextlib
import fcntl
import io
import json
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("MODELOS_KIT") or AQUI
tempfile.tempdir = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, KIT)
from instalador import modelos, ui  # noqa: E402
from instalador.borda import fonte  # noqa: E402
from instalador.tela import escolhas as tela_escolhas  # noqa: E402
from instalador.tela.relatorio import imprimir_final_tty  # noqa: E402

AGENTES = sorted(modelos.AGENTES_POR_PAPEL["opencode"])
falhas = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome + ("" if ok else (" :: " + detalhe if detalhe else "")))
    if not ok:
        falhas.append(nome)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def escrever(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ambiente(base):
    home = os.path.join(base, "home")
    os.makedirs(home)
    cfg = os.path.join(base, "gitconfig")
    escrever(cfg, "")
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1",
           "PRUMO_OPENCODE": "/bin/false"}  # o opencode de verdade nunca é chamado
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    return env


def rodar(env, comando, proj, *args):
    r = subprocess.run([sys.executable, os.path.join(KIT, comando), "--projeto", proj, *args], env=env,
                       capture_output=True, text=True, cwd=env["HOME"], stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def instalar(env, proj, runtimes, *extra):
    os.makedirs(proj, exist_ok=True)
    subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
    codigo, saida = rodar(env, "instalar.py", proj, "--runtimes", runtimes, "--ignorar", "nao", "--versionar",
                          "nenhum", "--trava", "nao", "--sem-perguntas", *extra)
    if codigo:
        raise SystemExit("a instalação de preparo falhou (%d):\n%s" % (codigo, saida[-1500:]))


def arquivos(proj):
    """Os agentes do OpenCode e o opencode.json do projeto, por caminho."""
    return {rel: ler(os.path.join(proj, rel)) for rel in AGENTES + ["opencode.json"]
            if os.path.isfile(os.path.join(proj, rel))}


def com_marcador(proj):
    return sorted(rel for rel, texto in arquivos(proj).items() if "<MODELO_" in texto)


def dados_oc(proj):
    return json.loads(ler(os.path.join(proj, "opencode.json")))


def como_na_1_6_2(proj):
    """Os agentes e o opencode.json voltam às peças do kit, com os marcadores, como a 1.6.2 deixava."""
    for rel in AGENTES:
        if os.path.isfile(os.path.join(proj, rel)):
            shutil.copyfile(os.path.join(KIT, "pecas", "opencode", "agents", os.path.basename(rel)),
                            os.path.join(proj, rel))
    shutil.copyfile(os.path.join(KIT, "pecas", "mcp", "opencode.json"), os.path.join(proj, "opencode.json"))


def kit_json(proj, chave, valor):
    caminho = os.path.join(proj, "spec", "_fontes", "kit.json")
    dados = json.loads(ler(caminho))
    dados[chave] = valor
    escrever(caminho, json.dumps(dados, indent=1, ensure_ascii=False) + "\n")


def linhas_de_modelo(saida):
    return [l for l in saida.splitlines() if l.startswith("  modelo ")]


def sem_cor(texto):
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", texto).split())


def no_terminal(env, proj, *args, teclas=()):
    """O atualizar num pseudo-terminal, que sem --aplicar não pergunta nada. teclas são pares (texto esperado
    na tela, bytes a digitar), na ordem."""
    mestre, escravo = os.openpty()

    def controlar():  # o terminal do processo, para o Ctrl+C chegar como chega a uma pessoa
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    processo = subprocess.Popen([sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", proj, *args],
                                env=dict(env, TERM="xterm", COLUMNS="80"), cwd=env["HOME"], stdin=escravo,
                                stdout=escravo, stderr=escravo, close_fds=True, preexec_fn=controlar)
    os.close(escravo)
    lido, faltam = bytearray(), list(teclas)
    while True:
        if faltam and faltam[0][0] in sem_cor(lido.decode("utf-8", "replace")):
            time.sleep(0.3)  # a pergunta acabou de se desenhar: o modo cru já está ligado
            os.write(mestre, faltam.pop(0)[1])
        if not select.select([mestre], [], [], 30)[0]:
            processo.kill()
            break
        try:
            bloco = os.read(mestre, 4096)
        except OSError:
            break
        if not bloco:
            break
        lido.extend(bloco)
    os.close(mestre)
    processo.wait(timeout=60)
    return processo.returncode, sem_cor(lido.decode("utf-8", "replace"))


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def escrever_bytes(caminho, dados):
    with open(caminho, "wb") as f:
        f.write(dados)


def arvore(proj):
    """Os bytes de cada arquivo do projeto, fora o .git."""
    saida = {}
    for pasta, subpastas, nomes in os.walk(proj):
        subpastas[:] = [d for d in subpastas if d not in (".git", "__pycache__")]
        for nome in nomes:
            caminho = os.path.join(pasta, nome)
            saida[os.path.relpath(caminho, proj)] = ler_bytes(caminho)
    return saida


def so_opencode_json(base, texto, escolhas):
    """(bytes depois, resultado) do aplicar num projeto que só tem o opencode.json dado."""
    with tempfile.TemporaryDirectory(dir=base) as proj:
        caminho = os.path.join(proj, "opencode.json")
        escrever_bytes(caminho, texto)
        r = modelos.aplicar(proj, {"opencode": escolhas or modelos.SEM_ESCOLHA})
        return ler_bytes(caminho), r


def fim(notas, aplicadas, aplicar):
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        imprimir_final_tty(ui, [], [], [], aplicadas, aplicar, notas=notas)
    return sem_cor(saida.getvalue())


with tempfile.TemporaryDirectory() as t:
    env = ambiente(t)
    base = os.path.join(t, "base")
    instalar(env, base, "claude,opencode")
    rodar(env, "atualizar.py", base, "--aplicar")

    def projeto(nome, antigo=True):
        destino = os.path.join(t, nome)
        shutil.copytree(base, destino, symlinks=True)
        rodar(env, "atualizar.py", destino, "--aplicar")  # a memória do agente mora por pasta de projeto
        if antigo:
            como_na_1_6_2(destino)
        return destino

    # --- o projeto da 1.6.2, sem modelo escolhido --------------------------------------------------------------
    proj = projeto("antigo")
    antes = arquivos(proj)
    esperados = com_marcador(proj)
    conferir("o preparo deixa o marcador no opencode.json e nos agentes",
             "opencode.json" in esperados and len(esperados) == len(antes) >= 7, str(esperados))
    rc, saida = rodar(env, "atualizar.py", proj)
    linhas = linhas_de_modelo(saida)
    conferir("diagnóstico: uma linha por arquivo, com o que o --aplicar faz, e sai 1",
             rc == 1 and len(linhas) == len(esperados)
             and all(any(l.startswith("  modelo    %s: " % rel) and "(o --aplicar tira a linha)" in l
                         for l in linhas) for rel in esperados), "rc=%d\n%s" % (rc, saida))
    conferir("diagnóstico: nada é escrito", arquivos(proj) == antes)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("--aplicar: tira o marcador de todos, diz o que fez e sai 0",
             rc == 0 and com_marcador(proj) == []
             and sorted(l.split()[1].rstrip(":") for l in linhas_de_modelo(saida)) == esperados
             and all(l.endswith("linha do modelo tirada") for l in linhas_de_modelo(saida)),
             "rc=%d\n%s" % (rc, saida))
    conferir("--aplicar: o opencode.json fica sem model, small_model e explore, e o resto fica",
             not {"model", "small_model", "agent"} & set(dados_oc(proj)) and "compaction" in dados_oc(proj),
             str(dados_oc(proj)))
    depois = arquivos(proj)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("segunda rodada: em dia, sem linha de modelo e sem escrever",
             rc == 0 and linhas_de_modelo(saida) == [] and arquivos(proj) == depois, "rc=%d\n%s" % (rc, saida))
    rc, saida = rodar(env, "atualizar.py", proj)
    conferir("segunda rodada no diagnóstico: sai 0", rc == 0 and linhas_de_modelo(saida) == [], saida)

    # --- o modelo escolhido no kit.json, e o que a pessoa escreveu ----------------------------------------------
    proj = projeto("escolhido")
    kit_json(proj, "modelos", {"opencode": {"principal": "p/principal", "leve": "p/leve", "pleno": "p/pleno"}})
    pleno = os.path.join(proj, ".opencode/agents/pleno.md")
    escrever(pleno, ler(pleno).replace("<MODELO_PLENO>", "meu/modelo"))
    dados = dados_oc(proj)
    dados["agent"]["explore"]["model"] = "meu/explore"
    escrever(os.path.join(proj, "opencode.json"), json.dumps(dados))
    rc, saida = rodar(env, "atualizar.py", proj)
    conferir("diagnóstico com modelo no kit.json: diz que vai gravá-lo",
             rc == 1 and linhas_de_modelo(saida)
             and all("(o --aplicar grava o modelo do kit.json)" in l for l in linhas_de_modelo(saida))
             and not any("pleno.md" in l for l in linhas_de_modelo(saida)), saida)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    cabecalhos = {rel: modelos.modelo_do_cabecalho(texto) for rel, texto in arquivos(proj).items()
                  if rel != "opencode.json"}
    conferir("--aplicar grava o modelo do kit.json no lugar do marcador, papel a papel",
             rc == 0 and com_marcador(proj) == []
             and all(v == "p/" + modelos.AGENTES_POR_PAPEL["opencode"][rel] for rel, v in cabecalhos.items()
                     if not rel.endswith("/pleno.md"))
             and (dados_oc(proj)["model"], dados_oc(proj)["small_model"]) == ("p/principal", "p/leve"),
             "rc=%d %s\n%s" % (rc, cabecalhos, saida))
    conferir("o modelo que a pessoa escreveu fica, no agente e no explore",
             cabecalhos[".opencode/agents/pleno.md"] == "meu/modelo"
             and dados_oc(proj)["agent"]["explore"]["model"] == "meu/explore", str(dados_oc(proj)))

    proj = projeto("proprio", antigo=False)
    escrever(os.path.join(proj, ".opencode/agents/pleno.md"),
             ler(os.path.join(proj, ".opencode/agents/pleno.md")).replace("mode:", "model: meu/modelo\nmode:", 1))
    escrever(os.path.join(proj, "opencode.json"), json.dumps(dict(dados_oc(proj), model="meu/principal")))
    antes = arquivos(proj)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("sem marcador, o modelo da pessoa não é tocado",
             rc == 0 and linhas_de_modelo(saida) == [] and arquivos(proj) == antes, saida)

    # --- o arquivo que não se lê -------------------------------------------------------------------------------
    proj = projeto("quebrado")
    escrever(os.path.join(proj, "opencode.json"), '{"model": "<MODELO_PRINCIPAL>",\n')
    with open(os.path.join(proj, ".opencode/agents/pleno.md"), "wb") as f:
        f.write(b"---\nmodel: \xff\n---\n")
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("opencode.json que não é JSON e agente ilegível: avisa, não derruba e acerta os outros",
             rc == 0 and "Traceback" not in saida
             and any(l.startswith("  modelo    opencode.json: não é JSON válido") for l in linhas_de_modelo(saida))
             and any(l.startswith("  modelo    .opencode/agents/pleno.md: não é texto UTF-8")
                     for l in linhas_de_modelo(saida))
             and "<MODELO_" not in ler(os.path.join(proj, ".opencode/agents/etapa.md")), "rc=%d\n%s" % (rc, saida))

    if os.geteuid():  # o root escreve no arquivo só de leitura
        proj = projeto("so-leitura")
        os.chmod(os.path.join(proj, ".opencode/agents/mecanico.md"), 0o444)
        rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
        preso = ".opencode/agents/mecanico.md"
        outros = [rel for rel in arquivos(proj) if rel != preso]
        conferir("arquivo que não se grava: avisa o motivo e sai 1, sem derrubar",
                 rc == 1 and "Traceback" not in saida
                 and any(l.startswith("  modelo    modelo do opencode não gravado: %s: não foi acertado (" % preso)
                         for l in linhas_de_modelo(saida)), "rc=%d\n%s" % (rc, saida))
        conferir("os outros arquivos são acertados, cada um com a sua linha",
                 com_marcador(proj) == [preso]
                 and all("  modelo    %s: linha do modelo tirada" % rel in saida for rel in outros),
                 "%s\n%s" % (com_marcador(proj), saida))

        proj = projeto("so-leitura-instalar")
        os.chmod(os.path.join(proj, preso), 0o444)
        codigo, saida = rodar(env, "instalar.py", proj, "--runtimes", "claude,opencode", "--ignorar", "nao",
                              "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas")
        conferir("no instalar também: os outros são acertados, o que falhou é dito e a saída não é 0",
                 codigo != 0 and "Traceback" not in saida and com_marcador(proj) == [preso]
                 and "%s: não foi acertado (" % preso in " ".join(saida.split())
                 and ".opencode/agents/pleno.md: linha do modelo tirada" in saida, "rc=%d\n%s" % (codigo, saida))

    # --- só o Claude Code: nada muda ---------------------------------------------------------------------------
    so_claude = os.path.join(t, "so-claude")
    instalar(env, so_claude, "claude")
    rodar(env, "atualizar.py", so_claude, "--aplicar")
    escrever(os.path.join(so_claude, "opencode.json"), '{"model": "<MODELO_PRINCIPAL>"}\n')
    rc, saida = rodar(env, "atualizar.py", so_claude, "--aplicar")
    conferir("projeto só com Claude Code: o opencode.json da pessoa fica, sem linha de modelo",
             linhas_de_modelo(saida) == []
             and ler(os.path.join(so_claude, "opencode.json")) == '{"model": "<MODELO_PRINCIPAL>"}\n', saida)

    # --- a gravação nunca esvazia o arquivo --------------------------------------------------------------------
    proj = projeto("escape-solto")
    caminho = os.path.join(proj, "opencode.json")
    solto = b'{"model": "<MODELO_PRINCIPAL>", "username": "x\\ud83d"}\n'
    escrever_bytes(caminho, solto)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("escape solto no JSON: a linha do marcador sai e o resto fica como a pessoa escreveu",
             rc == 0 and ler_bytes(caminho) == b'{"username": "x\\ud83d"}\n', "rc=%d %r\n%s" % (
                 rc, ler_bytes(caminho), saida))
    escrever_bytes(caminho, solto)
    kit_json(proj, "modelos", {"opencode": {"principal": "p/principal"}})  # o explore é chave a criar
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("JSON que não se grava em UTF-8: o arquivo fica inteiro, com aviso e sem traceback",
             rc == 1 and "Traceback" not in saida and ler_bytes(caminho) == solto
             and "opencode.json: não foi acertado (tem um caractere que não se grava em UTF-8)" in saida
             and not [n for n in os.listdir(proj) if n.startswith(".prumo-")], "rc=%d %r\n%s" % (
                 rc, ler_bytes(caminho), saida))

    # --- só as linhas do marcador mudam, byte a byte -----------------------------------------------------------
    da_162 = ler_bytes(os.path.join(KIT, "pecas", "mcp", "opencode.json")).replace(b"\r\n", b"\n")
    sem_162 = da_162.replace(b'  "model": "<MODELO_PRINCIPAL>",\n  "small_model": "<MODELO_LEVE>",\n'
                             b'  "agent": {\n    "explore": {\n      "model": "<MODELO_PRINCIPAL>"\n    }\n'
                             b'  },\n', b"")
    com_162 = da_162.replace(b"<MODELO_PRINCIPAL>", b"p/principal").replace(b"<MODELO_LEVE>", b"p/leve")
    minha = ('{\n    "username": "Jo\u00e3o \\u00e9",\n    "model":   "<MODELO_PRINCIPAL>",\n'
             '    "instructions": ["a.md", "b.md"],\n    "agent": {"meu": {"tools": []},\n'
             '              "explore": {"prompt": "oi, {tudo}", "model": "<MODELO_PRINCIPAL>"}},\n'
             '    "small_model": "<MODELO_LEVE>"\n}').encode()
    sem_minha = ('{\n    "username": "Jo\u00e3o \\u00e9",\n    "instructions": ["a.md", "b.md"],\n'
                 '    "agent": {"meu": {"tools": []},\n              "explore": {"prompt": "oi, {tudo}"}}\n}').encode()
    com_minha = minha.replace(b"<MODELO_PRINCIPAL>", b"p/principal").replace(b"<MODELO_LEVE>", b"p/leve")
    escolhas = {"principal": "p/principal", "leve": "p/leve"}
    for nome, antes, escolha, esperado in (
            ("da 1.6.2, sem modelo", da_162, {}, sem_162), ("da 1.6.2, com modelo", da_162, escolhas, com_162),
            ("da pessoa, sem modelo", minha, {}, sem_minha), ("da pessoa, com modelo", minha, escolhas, com_minha),
            ("com o marcador como única chave", b'{\n  "model": "<MODELO_PRINCIPAL>"\n}\n', {}, b"{}\n"),
            ("com o agent só do marcador no meio", b'{"a": 1, "agent": {"explore": {"model": "<MODELO_LEVE>"}}, '
             b'"b": [2]}', {}, b'{"a": 1, "b": [2]}')):
        for quebra in (b"\n", b"\r\n"):
            entrada = antes.replace(b"\n", quebra)
            depois, r = so_opencode_json(t, entrada, escolha)
            conferir("opencode.json %s, %s: só as linhas do marcador mudam" % (nome, "LF" if quebra == b"\n" else "CRLF"),
                     depois == esperado.replace(b"\n", quebra) and not r.get("falhou"), "%r %s" % (depois, r))
    dupla = b'{"model": "<MODELO_PRINCIPAL>", "model": "<MODELO_PRINCIPAL>"}\n'
    depois, r = so_opencode_json(t, dupla, {})
    conferir("chave repetida, em que trocar a linha não dá o esperado: não grava e avisa",
             depois == dupla and r["feito"] == [] and r.get("falhou", [])[:1] != []
             and r["falhou"][0].startswith("opencode.json: não foi acertado"), "%r %s" % (depois, r))

    pleno_162 = ler_bytes(os.path.join(KIT, "pecas", "opencode", "agents", "pleno.md")).replace(b"\r\n", b"\n")
    linha = b"model: <MODELO_PLENO>\n"
    for nome, antes in (
            ("em CRLF", pleno_162.replace(b"\n", b"\r\n")),
            ("com o marcador entre aspas", pleno_162.replace(b"<MODELO_PLENO>", b'"<MODELO_PLENO>"')),
            ("com o marcador entre aspas simples", pleno_162.replace(b"<MODELO_PLENO>", b"'<MODELO_PLENO>'")),
            ("com comentário na linha", pleno_162.replace(b"<MODELO_PLENO>", b"<MODELO_PLENO> # troque")),
            ("com BOM, em CRLF", b"\xef\xbb\xbf" + pleno_162.replace(b"\n", b"\r\n"))):
        quebra = b"\r\n" if b"\r\n" in antes else b"\n"
        a_linha = [x for x in antes.splitlines(keepends=True) if x.startswith(b"model:")][0]
        for escolha, esperado in (({}, antes.replace(a_linha, b"")),
                                  ({"pleno": "p/pleno"}, antes.replace(a_linha, b"model: p/pleno" + quebra))):
            proj = projeto("agente", antigo=False)
            caminho = os.path.join(proj, ".opencode/agents/pleno.md")
            escrever_bytes(caminho, antes)
            kit_json(proj, "modelos", {"opencode": escolha})
            rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
            conferir("agente %s, %s: só a linha do modelo muda" % (nome, "com modelo" if escolha else "sem modelo"),
                     linha in pleno_162 and rc == 0 and ler_bytes(caminho) == esperado,
                     "rc=%d %r\n%s" % (rc, ler_bytes(caminho)[:250], saida))
            shutil.rmtree(proj)

    # --- o que é da pessoa e o marcador no kit.json ------------------------------------------------------------
    proj = projeto("explore-texto")
    caminho = os.path.join(proj, "opencode.json")
    for nome, antes in (("explore", b'{"model": "<MODELO_PRINCIPAL>", "agent": {"explore": "x"}}\n'),
                        ("agent", b'{"model": "<MODELO_PRINCIPAL>", "agent": "x"}\n')):
        escrever_bytes(caminho, antes)
        kit_json(proj, "modelos", {"opencode": {"principal": "p/principal"}})
        rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
        conferir("%s que não é objeto é da pessoa: fica, sem traceback, e o model entra" % nome,
                 rc == 0 and "Traceback" not in saida
                 and ler_bytes(caminho) == antes.replace(b"<MODELO_PRINCIPAL>", b"p/principal"),
                 "rc=%d %r\n%s" % (rc, ler_bytes(caminho), saida))

    proj = projeto("marcador-no-kit-json")
    kit_json(proj, "modelos", {"opencode": {"principal": "<MODELO_PRINCIPAL>", "leve": "<MODELO_LEVE>",
                                            "pleno": "<MODELO_PLENO>"}})
    rc, saida = rodar(env, "atualizar.py", proj)
    conferir("marcador no kit.json não é modelo: o diagnóstico diz que tira a linha",
             rc == 1 and linhas_de_modelo(saida)
             and all("(o --aplicar tira a linha)" in l for l in linhas_de_modelo(saida)), saida)
    rc, saida = rodar(env, "atualizar.py", proj, "--aplicar")
    conferir("marcador no kit.json: o --aplicar não o grava de volta", rc == 0 and com_marcador(proj) == [],
             "rc=%d %s\n%s" % (rc, com_marcador(proj), saida))
    como_na_1_6_2(proj)
    codigo, saida = rodar(env, "instalar.py", proj, "--runtimes", "claude,opencode", "--ignorar", "nao",
                          "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas")
    conferir("marcador no kit.json: o instalar também não o grava de volta",
             codigo == 0 and com_marcador(proj) == [], "rc=%d %s\n%s" % (codigo, com_marcador(proj), saida))

    # --- Ctrl+C numa pergunta cancela --------------------------------------------------------------------------
    for nome, destinos, pergunta in (
            ("na primeira pergunta", None, "Mudar alguma escolha anterior"),
            ("no seletor do ambiente", {"spec": "projeto", "planos": "projeto", "agente": "projeto",
                                        "instrucoes": "projeto"}, "Onde fica o ambiente de IA?")):
        proj = projeto("ctrl-c-" + nome.split()[-1])
        if destinos:
            kit_json(proj, "git", {"destinos": destinos, "fora": [], "mensagem": "kit"})
        antes = arquivos(proj)
        rc, saida = no_terminal(env, proj, "--aplicar", teclas=[(pergunta, b"\x03")])
        conferir("Ctrl+C %s: cancela com 130, diz e não muda nada" % nome,
                 rc == 130 and "cancelado; nenhuma peça do kit foi trocada" in saida and "Traceback" not in saida
                 and arquivos(proj) == antes, "rc=%s\n%s" % (rc, saida[-800:]))

    proj = projeto("ctrl-c-no-instalar")
    antes = arvore(proj)
    rc, saida = no_terminal(env, proj, "--aplicar", teclas=[
        ("Mudar alguma escolha anterior", b"\x1b[B\r"), ("Quais assistentes de IA você usa", b"\x03")])
    conferir("Ctrl+C no instalar que o atualizar chama: cancela com 130 e o projeto fica igual byte a byte",
             rc == 130 and "nada foi escrito" in saida and "atualizar: cancelado" in saida
             and "nenhuma peça do kit foi trocada" not in saida and "Traceback" not in saida
             and arvore(proj) == antes, "rc=%s mudou=%s\n%s" % (
                 rc, sorted(k for k in set(antes) | set(arvore(proj)) if antes.get(k) != arvore(proj).get(k))[:6],
                 saida[-900:]))

    falso = os.path.join(t, "kit-com-instalar-que-falha")
    os.makedirs(falso)
    escrever(os.path.join(falso, "instalar.py"), "import sys\nsys.exit(1)\n")
    kit_de_verdade, fonte.KIT = fonte.KIT, falso
    erros = io.StringIO()
    try:
        with contextlib.redirect_stderr(erros):
            saiu_bem = tela_escolhas.chamar_instalar(proj, "--reconfigurar")
    finally:
        fonte.KIT = kit_de_verdade
    conferir("instalar que falha: o atualizar avisa em uma linha e segue",
             saiu_bem is False and erros.getvalue().count("\n") == 1 and "o instalar saiu 1" in erros.getvalue(),
             erros.getvalue())

    def interrompe(*_):
        raise KeyboardInterrupt

    original, builtins.input = builtins.input, interrompe
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            tela_escolhas.perguntar_sim_nao("Trocar?", False)
        subiu = False
    except KeyboardInterrupt:
        subiu = True
    finally:
        builtins.input = original
    conferir("Ctrl+C na pergunta de linha, sem seletor, sobe para cancelar", subiu)

    # --- o fim do terminal, com aviso na tela ------------------------------------------------------------------
    proj = projeto("avisos", antigo=False)
    rc, saida = no_terminal(env, proj)
    conferir("sem aviso, o fim diz que nada está pendente",
             rc == 0 and "nada pendente para os agentes detectados" in saida, saida)
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        velha = json.load(f)["lacunas_aposentadas"][0]
    escrever(os.path.join(proj, velha["arquivos"][0]), velha["marcador"] + "\n")
    escrever(os.path.join(proj, "opencode.json"), "{")
    rc, saida = no_terminal(env, proj)
    conferir("com aviso na tela, o fim conta os avisos e não diz nada pendente",
             rc == 0 and "as peças estão em dia, com 2 avisos acima" in saida and "nada pendente" not in saida,
             "rc=%d\n%s" % (rc, saida))

    # --- o instalar continua dizendo o que a etapa modelos fez --------------------------------------------------
    proj = projeto("pelo-instalar")
    codigo, saida = rodar(env, "instalar.py", proj, "--runtimes", "claude,opencode", "--ignorar", "nao",
                          "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas")
    conferir("no instalar, quem tira a linha é a etapa modelos, que o diz na saída",
             codigo == 0 and com_marcador(proj) == []
             and ".opencode/agents/etapa.md: linha do modelo tirada" in saida
             and "opencode.json: linha do modelo tirada" in saida, "rc=%d\n%s" % (codigo, saida))

for notas, aplicadas, aplicar, frase in (
        (0, 57, True, "57 peças aplicadas, nada pendente"),
        (4, 57, True, "57 peças aplicadas, com 4 avisos acima"),
        (1, 1, True, "1 peça aplicada, com 1 aviso acima"),
        (1, 0, True, "as peças estão em dia, com 1 aviso acima"),
        (0, 0, False, "nada pendente para os agentes detectados"),
        (2, 0, False, "as peças estão em dia, com 2 avisos acima")):
    saida = fim(notas, aplicadas, aplicar)
    conferir("fim com %d aviso(s) e %d peça(s): %s" % (notas, aplicadas, frase), saida.endswith(frase), saida)

print("\n%d falha(s)" % len(falhas) if falhas else "\ntodas as provas ok")
sys.exit(1 if falhas else 0)
