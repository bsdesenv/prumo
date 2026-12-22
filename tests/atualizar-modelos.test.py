#!/usr/bin/env python3
"""O atualizar tira do OpenCode a lacuna de modelo que o projeto antigo traz.

A 1.6.2 deixava `<MODELO_PRINCIPAL>`, `<MODELO_LEVE>` e `<MODELO_PLENO>` no opencode.json e nos agentes, e com o
marcador o OpenCode não começa. O `--aplicar` faz o mesmo que a etapa `modelos` do instalar, pela mesma função: tira
a linha, ou grava o modelo que o kit.json guarda, e não mexe no que a pessoa escreveu. Sem `--aplicar`, ele diz o
que vai fazer e sai 1. Só vale para o OpenCode.

O projeto é instalado de verdade, com HOME e git isolados, e volta ao estado da 1.6.2 com as peças do kit, que
trazem os marcadores. Uso: MODELOS_KIT=<raiz de um kit> python3 tests/atualizar-modelos.test.py (o padrão é este
kit; a prova de mutação aponta para uma cópia mutada).

Fecha com o fim do terminal: com aviso na tela, ele não diz "nada pendente", e conta os avisos.
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("MODELOS_KIT") or AQUI
tempfile.tempdir = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, KIT)
from instalador import modelos, ui  # noqa: E402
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
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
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


def no_terminal(env, proj):
    """O diagnóstico do atualizar num pseudo-terminal, que sem --aplicar não pergunta nada."""
    mestre, escravo = os.openpty()
    processo = subprocess.Popen([sys.executable, os.path.join(KIT, "atualizar.py"), "--projeto", proj],
                                env=dict(env, TERM="xterm", COLUMNS="80"), cwd=env["HOME"], stdin=escravo,
                                stdout=escravo, stderr=escravo, close_fds=True)
    os.close(escravo)
    lido = bytearray()
    while True:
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
        conferir("arquivo que não se grava: avisa e sai 1, sem derrubar",
                 rc == 1 and "Traceback" not in saida
                 and any(l.startswith("  modelo    modelo do opencode não gravado: ") for l in linhas_de_modelo(saida)),
                 "rc=%d\n%s" % (rc, saida))

    # --- só o Claude Code: nada muda ---------------------------------------------------------------------------
    so_claude = os.path.join(t, "so-claude")
    instalar(env, so_claude, "claude")
    rodar(env, "atualizar.py", so_claude, "--aplicar")
    escrever(os.path.join(so_claude, "opencode.json"), '{"model": "<MODELO_PRINCIPAL>"}\n')
    rc, saida = rodar(env, "atualizar.py", so_claude, "--aplicar")
    conferir("projeto só com Claude Code: o opencode.json da pessoa fica, sem linha de modelo",
             linhas_de_modelo(saida) == []
             and ler(os.path.join(so_claude, "opencode.json")) == '{"model": "<MODELO_PRINCIPAL>"}\n', saida)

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
