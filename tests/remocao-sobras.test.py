#!/usr/bin/env python3
"""Prova as sobras do remover: o __pycache__ que o Python grava ao rodar o hook, o settings.json de
um projeto antigo que o atualizar deixou diferente de toda versão do kit só pela fiação, e o .gitignore vazio
e a docs/ vazia que o perfil recomendado deixava (T-1917).

O kit é um git de mentira com peça de pasta, peça solta e o modelo do settings.json em duas versões (a antiga,
que o projeto recebeu, e a atual). O que é do usuário continua ficando: chave dele no settings.json, .pyc fora
das pastas do kit, arquivo dele ao lado do __pycache__. A mutação (desligar cada reconhecimento) deixa o teste
vermelho.

O .gitignore só sai se o instalar o criou (as linhas do kit saíram dele e sobrou vazio) E o git não o rastreia; o
rastreado, o com texto do projeto e o vazio sem linha do kit ficam. A pasta pai que o kit esvaziou (docs/, de
docs/plans) sai; a que já existia vazia, sem pasta do kit dentro, fica.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, AQUI)

from instalador import acoes, remocao  # noqa: E402

RESULTADOS = []
FALHAS = []
SETTINGS = ".claude/settings.json"
PASTA = ".claude/hooks/prumo_frente"
PYC = PASTA + "/__pycache__"
COMANDO = '[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/trava-pleno.py" ] || exit 0; python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/trava-pleno.py"'
HOOK_AVISO = {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py"'}
HOOK_TRAVA = {"type": "command", "command": COMANDO, "onFailure": "block"}
NEGACOES = ["Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)", "Agent(claude)"]

# o que a 1.4.1 entregou: sem a trava-pleno ligada, com o texto antigo
ANTIGO = {"_comentario": "texto antigo", "enableAllProjectMcpServers": True, "effortLevel": "high",
          "permissions": {"deny": ["Read(**/vendor/**)"] + NEGACOES, "allow": ["Bash(git status:*)"]},
          "hooks": {"Stop": [{"hooks": [HOOK_AVISO]}]}}
# o que o kit entrega agora: texto novo e a trava-pleno ligada
ATUAL = copy.deepcopy(ANTIGO)
ATUAL["_comentario"] = "texto novo"
ATUAL["hooks"]["PreToolUse"] = [{"matcher": "Agent|Task", "hooks": [HOOK_TRAVA]}]
# o projeto antigo depois do `atualizar --aplicar`: o texto antigo mais a fiação que o atualizar ligou
DO_PROJETO = copy.deepcopy(ANTIGO)
DO_PROJETO["hooks"]["PreToolUse"] = [{"matcher": "Agent|Task", "hooks": [HOOK_TRAVA]}]

MANIFESTO = {
    "pecas": [
        {"origem": "pasta", "destino": PASTA, "sinal": "claude"},
        {"origem": "pecas/aviso.py", "destino": ".claude/hooks/aviso.py", "sinal": "claude"},
        {"origem": "pecas/trava-pleno.py", "destino": ".claude/hooks/trava-pleno.py", "sinal": "claude"},
    ],
    "instancias": [{"origem": "settings-kit.json", "destino": SETTINGS, "sinal": "claude",
                    "executavel": False, "lacunas": []}],
    "pastas": [], "ignorar": {"time": [], "escolha": []}, "opcionais": {},
}


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def git(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True)


def json_de(dados, indent):
    return json.dumps(dados, indent=indent, ensure_ascii=False) + "\n"


def montar_kit(base):
    kit = os.path.join(base, "kit")
    os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="user.name", GIT_CONFIG_VALUE_0="Teste",
                      GIT_CONFIG_KEY_1="user.email", GIT_CONFIG_VALUE_1="teste@example.com",
                      GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    os.makedirs(kit)
    git(kit, "init", "-q")
    escrever(os.path.join(kit, "pasta/regra.py"), "regra\n")
    escrever(os.path.join(kit, "pasta/descascar.py"), "descascar\n")
    escrever(os.path.join(kit, "pecas/aviso.py"), "aviso\n")
    escrever(os.path.join(kit, "pecas/trava-pleno.py"), "trava\n")
    shutil.copy(os.path.join(AQUI, "atualizar.py"), os.path.join(kit, "atualizar.py"))
    escrever(os.path.join(kit, "maquina.json"), json.dumps(MANIFESTO, indent=1))
    escrever(os.path.join(kit, "settings-kit.json"), json_de(ANTIGO, 2))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "1.4.1")
    escrever(os.path.join(kit, "settings-kit.json"), json_de(ATUAL, 2))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "atual")
    return kit


def projeto(base, nome, arquivos):
    pasta = os.path.join(base, nome)
    os.makedirs(pasta)
    for rel, texto in arquivos.items():
        escrever(os.path.join(pasta, rel), texto)
    return pasta


def plano(kit, pasta):
    ctx = {"kit": kit, "proj": pasta, "manifesto": MANIFESTO, "respostas": {"valor": {"runtimes": ["claude"]}},
           "git": None, "mem": os.path.join(pasta, "_sem_memoria")}
    acoes_p, pend, _ = remocao.planejar(ctx, {})
    return acoes_p, pend, {a["destino"] for a in acoes_p if a["tipo"] == "apaga"}


PECAS = {PASTA + "/regra.py": "regra\n", PASTA + "/descascar.py": "descascar\n",
         ".claude/hooks/aviso.py": "aviso\n", ".claude/hooks/trava-pleno.py": "trava\n"}
BYTECODE = {PYC + "/regra.cpython-312.pyc": "bytecode", PYC + "/descascar.cpython-312.pyc": "bytecode"}


def existe(pasta, rel):
    return os.path.lexists(os.path.join(pasta, rel))


def provar_pycache(base, kit):
    # o caso comum: o Claude Code rodou o hook e o Python gravou o bytecode dentro da pasta do kit
    p1 = projeto(base, "pyc-kit", dict(PECAS, **BYTECODE))
    acoes1, _, _ = plano(kit, p1)
    res = acoes.executar(acoes1, p1)
    conferir("pycache: o bytecode dentro de pasta do kit que o plano esvazia sai, e a pasta com ele",
             res["falhou"] == [] and not existe(p1, PYC) and not existe(p1, PASTA)
             and not existe(p1, ".claude/hooks") and not existe(p1, ".claude"))
    acoes1b, _, _ = plano(kit, p1)
    conferir("pycache: a segunda volta não tem nada a fazer", acoes1b == [])

    # o que é do usuário continua ficando
    p2 = projeto(base, "pyc-fora", dict(PECAS, **BYTECODE, **{".claude/hooks/meu/__pycache__/meu.cpython-312.pyc": "x"}))
    acoes.executar(plano(kit, p2)[0], p2)
    conferir("pycache: o .pyc fora das pastas do kit fica, com a pasta dele",
             existe(p2, ".claude/hooks/meu/__pycache__/meu.cpython-312.pyc") and not existe(p2, PYC))

    p3 = projeto(base, "pyc-com-arquivo", dict(PECAS, **BYTECODE, **{PYC + "/nota.txt": "do usuario\n"}))
    acoes.executar(plano(kit, p3)[0], p3)
    conferir("pycache: a pasta com arquivo que não é .pyc não é esvaziada: ela e o .pyc ficam",
             existe(p3, PYC + "/nota.txt") and existe(p3, PYC + "/regra.cpython-312.pyc"))

    p4 = projeto(base, "pyc-pasta-do-usuario", dict(PECAS, **BYTECODE, **{PASTA + "/meu.py": "do usuario\n"}))
    acoes.executar(plano(kit, p4)[0], p4)
    conferir("pycache: a pasta do kit com arquivo do usuário não é esvaziada: ela e o bytecode ficam",
             existe(p4, PASTA + "/meu.py") and existe(p4, PYC + "/regra.cpython-312.pyc")
             and not existe(p4, PASTA + "/regra.py"))

    p5 = projeto(base, "pyc-link", dict(PECAS))
    os.makedirs(os.path.join(p5, PYC))
    alvo = os.path.join(base, "alvo.pyc")
    escrever(alvo, "do usuario")
    os.symlink(alvo, os.path.join(p5, PYC, "regra.cpython-312.pyc"))
    acoes.executar(plano(kit, p5)[0], p5)
    conferir("pycache: link no lugar do .pyc não se apaga, e o alvo dele fica",
             os.path.lexists(os.path.join(p5, PYC, "regra.cpython-312.pyc")) and os.path.exists(alvo))


def provar_settings(base, kit):
    antigo_formatado = json_de(DO_PROJETO, 4)  # texto que nenhum blob do kit tem

    p1 = projeto(base, "set-antigo", dict(PECAS, **{SETTINGS: antigo_formatado}))
    acoes1, pend1, apaga1 = plano(kit, p1)
    conferir("settings: antigo + fiação do atualizar é só do kit: sai inteiro, sem reescrever nem pendência",
             SETTINGS in apaga1 and not any(a["tipo"] == "reescreve" for a in acoes1)
             and not any(p["onde"] == SETTINGS for p in pend1))
    res = acoes.executar(acoes1, p1)
    conferir("settings: a execução apaga e nada falha", res["falhou"] == [] and not existe(p1, SETTINGS))

    # nunca apagar o que o projeto escreveu: chave nova, hook dele, valor mudado, allow dele
    def com(mudanca):
        dados = copy.deepcopy(DO_PROJETO)
        mudanca(dados)
        return json_de(dados, 4)

    casos = {
        "chave do projeto": lambda d: d.update(env={"BASH_MAX_OUTPUT_LENGTH": "15000"}),
        "valor mudado": lambda d: d.update(effortLevel="max"),
        "hook do projeto": lambda d: d["hooks"].setdefault("Stop", [{"hooks": []}])[0]["hooks"].append(
            {"type": "command", "command": "make lint"}),
        "allow do projeto": lambda d: d["permissions"]["allow"].append("Bash(php artisan test:*)"),
        "negação do projeto": lambda d: d["permissions"]["deny"].append("Agent(meu)"),
    }
    for nome, mudanca in casos.items():
        p = projeto(base, "set-" + nome.replace(" ", "-"), dict(PECAS, **{SETTINGS: com(mudanca)}))
        acoes_p, pend_p, apaga_p = plano(kit, p)
        res_p = acoes.executar(acoes_p, p)
        texto = open(os.path.join(p, SETTINGS), encoding="utf-8").read() if existe(p, SETTINGS) else ""
        conferir("settings: %s fica (o arquivo sobrevive e a pendência avisa)" % nome,
                 SETTINGS not in apaga_p and res_p["falhou"] == [] and texto != ""
                 and any(q["onde"] == SETTINGS for q in pend_p))
    p6 = projeto(base, "set-chave-fica", dict(PECAS, **{SETTINGS: com(casos["chave do projeto"])}))
    acoes.executar(plano(kit, p6)[0], p6)
    sobra = json.load(open(os.path.join(p6, SETTINGS), encoding="utf-8"))
    conferir("settings: com chave do projeto, a reescrita tira só o do kit e a chave fica",
             sobra.get("env") == {"BASH_MAX_OUTPUT_LENGTH": "15000"} and "statusLine" not in sobra
             and not any("trava-pleno" in h["command"] for r in sobra.get("hooks", {}).get("PreToolUse", [])
                         for h in r["hooks"]))

    # o instalado direto pelo kit de agora: o caso do blob continua sai inteiro, byte a byte do que era
    p7 = projeto(base, "set-direto", dict(PECAS, **{SETTINGS: json_de(ATUAL, 2)}))
    acoes7, pend7, apaga7 = plano(kit, p7)
    conferir("settings: instalado direto pelo kit de agora sai inteiro, como antes",
             SETTINGS in apaga7 and not any(a["tipo"] == "reescreve" for a in acoes7)
             and not any(p["onde"] == SETTINGS for p in pend7))

    # a trava de peça editada: o settings que o plugin editado usa não é apagado, mesmo só com texto do kit
    p8 = projeto(base, "set-plugin", dict(PECAS, **{SETTINGS: antigo_formatado,
                                                       ".opencode/plugins/safety-net.js": "meu plugin\n"}))
    man = copy.deepcopy(MANIFESTO)
    man["pecas"].append({"origem": "pecas/plugin.js", "destino": ".opencode/plugins/safety-net.js", "sinal": "opencode"})
    man["pecas"].append({"origem": "pecas/safety-net.sh", "destino": ".claude/hooks/safety-net.sh", "sinal": "claude"})
    return p8, man


MANIFESTO_DOCS = dict(MANIFESTO, pastas=[{"destino": "docs/plans", "sinal": "spec"}],
                      ignorar={"time": ["docs/"], "escolha": []})


def repositorio(base, nome, arquivos, rastreados=()):
    """O projeto é um repositório git: a prova de rastreio precisa do git de verdade."""
    pasta = projeto(base, nome, arquivos)
    git(pasta, "init", "-q")
    if rastreados:
        git(pasta, "add", "--", *rastreados)
        git(pasta, "commit", "-q", "-m", "projeto")
    return pasta


def plano_docs(kit, pasta):
    ctx = {"kit": kit, "proj": pasta, "manifesto": MANIFESTO_DOCS,
           "respostas": {"valor": {"runtimes": ["claude"]}}, "git": pasta, "mem": os.path.join(pasta, "_sem_memoria")}
    return remocao.planejar(ctx, {})[0]


def rodar_docs(kit, pasta):
    res = acoes.executar(plano_docs(kit, pasta), pasta)
    return res["falhou"] == []


def provar_gitignore(base, kit):
    # o perfil recomendado: o instalar escreveu docs/ no .gitignore que criou, e criou docs/plans
    p1 = repositorio(base, "gi-kit", dict(PECAS, **{".gitignore": "docs/\n"}))
    os.makedirs(os.path.join(p1, "docs/plans"))
    ok = rodar_docs(kit, p1)
    conferir("gitignore: o que o kit criou e o git não rastreia sai (.gitignore vazio e docs/ vazia)",
             ok and not existe(p1, ".gitignore") and not existe(p1, "docs") and not existe(p1, ".claude"))
    conferir("gitignore: a segunda volta não tem nada a fazer", plano_docs(kit, p1) == [])

    # a pasta que o kit criou (docs/plans) arrasta a docs/ que só ela segurava
    p0 = repositorio(base, "docs-do-kit", dict(PECAS))
    os.makedirs(os.path.join(p0, "docs/plans"))
    rodar_docs(kit, p0)
    conferir("docs: a docs/plans vazia do kit sai, e a docs/ que só ela segurava", not existe(p0, "docs"))

    # o rastreado fica: é do projeto, mesmo vazio depois de tirar a linha do kit
    p2 = repositorio(base, "gi-rastreado", dict(PECAS, **{".gitignore": "docs/\n"}), [".gitignore"])
    rodar_docs(kit, p2)
    conferir("gitignore: o .gitignore rastreado fica (sem a linha do kit), e o git o continua vendo",
             existe(p2, ".gitignore") and open(os.path.join(p2, ".gitignore")).read() == ""
             and git(p2, "ls-files", "--error-unmatch", ".gitignore").returncode == 0)

    # o com texto do projeto fica, só sem a linha do kit
    p3 = repositorio(base, "gi-texto", dict(PECAS, **{".gitignore": "vendor/\ndocs/\n"}))
    rodar_docs(kit, p3)
    conferir("gitignore: o .gitignore com texto do projeto fica, sem a linha do kit",
             open(os.path.join(p3, ".gitignore")).read() == "vendor/\n")

    # o vazio que o kit não escreveu (sem a linha dele) é do projeto, mesmo sem o git rastrear
    p4 = repositorio(base, "gi-vazio-do-projeto", dict(PECAS, **{".gitignore": ""}))
    rodar_docs(kit, p4)
    conferir("gitignore: o .gitignore vazio sem linha do kit fica", existe(p4, ".gitignore"))

    # sem git, não há como saber se o projeto o rastreia: fica
    p5 = projeto(base, "gi-sem-git", dict(PECAS, **{".gitignore": "docs/\n"}))
    ctx5 = {"kit": kit, "proj": p5, "manifesto": MANIFESTO_DOCS, "respostas": {"valor": {"runtimes": ["claude"]}},
            "git": None, "mem": os.path.join(p5, "_sem_memoria")}
    acoes.executar(remocao.planejar(ctx5, {})[0], p5)
    conferir("gitignore: sem repositório o .gitignore fica (vazio, sem a linha do kit)",
             existe(p5, ".gitignore") and open(os.path.join(p5, ".gitignore")).read() == "")

    # a pasta
    p6 = repositorio(base, "docs-do-projeto", dict(PECAS))
    os.makedirs(os.path.join(p6, "docs"))
    rodar_docs(kit, p6)
    conferir("docs: a pasta do projeto que já existia vazia, sem pasta do kit dentro, fica",
             os.path.isdir(os.path.join(p6, "docs")))

    p7 = repositorio(base, "docs-com-arquivo", dict(PECAS, **{"docs/guia.md": "do projeto\n"}))
    os.makedirs(os.path.join(p7, "docs/plans"))
    rodar_docs(kit, p7)
    conferir("docs: a pasta com arquivo do projeto fica, e a docs/plans vazia do kit sai",
             existe(p7, "docs/guia.md") and not existe(p7, "docs/plans"))

    p8 = repositorio(base, "docs-plans-com-plano", dict(PECAS))
    escrever(os.path.join(p8, "docs/plans/meu.md"), "plano do projeto\n")
    rodar_docs(kit, p8)
    conferir("docs: a docs/plans com plano do projeto fica, e a docs/ com ela",
             existe(p8, "docs/plans/meu.md"))


def provar_hooks_sem_bytecode(base):
    """Os hooks que importam prumo_frente não gravam bytecode: sem o que o remover precisaria levar."""
    pasta = os.path.join(base, "hooks")
    shutil.copytree(os.path.join(AQUI, "pecas/claude/hooks"), pasta, ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    env["CLAUDE_PROJECT_DIR"] = base
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}, "cwd": base})
    for hook in ("trava-escrita.py", "trava-frente.py"):
        subprocess.run([sys.executable, os.path.join(pasta, hook)], input=entrada, text=True,
                       capture_output=True, env=env, cwd=base)
    gravou = [r for r, _, _ in os.walk(pasta) if os.path.basename(r) == "__pycache__"]
    conferir("hooks: trava-escrita e trava-frente rodam e não gravam __pycache__", gravou == [])


def mutar(caminho, de, para, nome, ctx_prova):
    """Troca um trecho da fonte, roda a prova (que deve ficar vermelha) e desfaz.

    A mutação só existe na memória deste processo: o texto mutado é executado no namespace do módulo (o que o
    importlib.reload faz), e o original volta do mesmo jeito. O arquivo do repositório nunca é escrito, então
    um harness em paralelo (o testar.sh roda vários) não lê a fonte mutada nem grava um .pyc dela, e uma
    execução morta no meio não deixa a mutação no disco.
    """
    with open(caminho, encoding="utf-8") as f:
        original = f.read()
    assert de in original, nome
    try:
        exec(compile(original.replace(de, para, 1), caminho, "exec"), remocao.__dict__)
        vermelho = ctx_prova()
    finally:
        exec(compile(original, caminho, "exec"), remocao.__dict__)
    conferir("mutação: " + nome + " (vermelho)", vermelho)


def main():
    base = tempfile.mkdtemp(prefix="remocao-sobras-")
    try:
        kit = montar_kit(base)
        provar_pycache(base, kit)
        p8, man = provar_settings(base, kit)
        provar_hooks_sem_bytecode(base)
        provar_gitignore(base, kit)

        ctx8 = {"kit": kit, "proj": p8, "manifesto": man, "respostas": {"valor": {"runtimes": ["claude"]}},
                "git": None, "mem": os.path.join(p8, "_sem_memoria")}
        for rel, texto in (("pecas/plugin.js", "plugin\n"), ("pecas/safety-net.sh", "rede\n")):
            escrever(os.path.join(kit, rel), texto)
        git(kit, "add", "-A")
        git(kit, "commit", "-q", "-m", "mais pecas")
        acoes8, _, _ = remocao.planejar(ctx8, {})
        conferir("settings: o plugin editado segura o settings.json, mesmo só com texto do kit",
                 SETTINGS not in {a["destino"] for a in acoes8 if a["tipo"] == "apaga"})

        # mutação: cada reconhecimento desligado deixa a prova vermelha
        alvo = os.path.join(AQUI, "instalador", "remocao.py")
        p_set = projeto(base, "mut-settings", dict(PECAS, **{SETTINGS: json_de(DO_PROJETO, 4)}))
        p_pyc = projeto(base, "mut-pyc", dict(PECAS, **BYTECODE))
        mutar(alvo, "if not plugin_fica and so_do_kit(cfg_s, ausentes):",
              "if False and so_do_kit(cfg_s, ausentes):", "sem o reconhecimento do settings, ele fica",
              lambda: SETTINGS not in plano(kit, p_set)[2])
        mutar(alvo, "if filho in planejados or _bytecode(os.path.join(caminho, nome)):",
              "if filho in planejados:", "sem o bytecode, a pasta do kit não esvazia",
              lambda: not any(a["tipo"] == "pasta-fora" and a["destino"] == PASTA for a in plano(kit, p_pyc)[0]))
        p_gi = repositorio(base, "mut-gitignore", dict(PECAS, **{".gitignore": "docs/\n"}), [".gitignore"])
        p_docs = repositorio(base, "mut-docs", dict(PECAS))
        os.makedirs(os.path.join(p_docs, "docs/plans"))

        def apaga_gitignore():
            return ".gitignore" in {a["destino"] for a in plano_docs(kit, p_gi) if a["tipo"] == "apaga"}

        def docs_sai():
            return any(a["tipo"] == "pasta-fora" and a["destino"] == "docs" for a in plano_docs(kit, p_docs))
        mutar(alvo, "if rastreado == 1:", "if True:", "sem a checagem do rastreio, o .gitignore rastreado sai",
              apaga_gitignore)
        mutar(alvo, "while os.path.isdir(alvo) and raiz_proj != atual", "while False and raiz_proj != atual",
              "sem a pasta pai da pasta do kit, a docs/ vazia fica", lambda: not docs_sai())
        conferir("mutação desfeita: os dois reconhecimentos voltam (verde)",
                 SETTINGS in plano(kit, p_set)[2]
                 and any(a["tipo"] == "pasta-fora" and a["destino"] == PASTA for a in plano(kit, p_pyc)[0]))
        conferir("mutação desfeita: o rastreado fica e a docs/ vazia sai (verde)",
                 not apaga_gitignore() and docs_sai())
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("remocao-sobras: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
