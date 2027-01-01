#!/usr/bin/env python3
"""Prova o plano de remoção: o que é do kit sai, o que é do usuário fica e sai listado.

O kit é um git de mentira com peça de arquivo e de pasta, instância e peça de memória; o projeto
tem cópia igual, cópia editada, peça registrada em adaptadas, instância preenchida, kit.json,
pastas, ignore e a trava. A prova cobre o planejamento, a aplicação pelo executor e a segunda
chamada. A mutação (desligar a checagem de blob) deixa o teste vermelho.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, AQUI)

from instalador import acoes, modelos, remocao  # noqa: E402
from instalador import destinos as D  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

RESULTADOS = []
FALHAS = []


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def blob(caminho):
    with open(caminho, "rb") as f:
        dados = f.read()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def carregar_mutado(caminho, texto):
    """Executa o texto (mutado, ou o original para desfazer) no namespace do módulo, só na memória: é o que o
    importlib.reload faz, sem escrever em instalador/remocao.py. O testar.sh roda os harnesses em paralelo, e
    uma mutação no disco seria lida por outro como a fonte, ou ficaria lá se este processo morresse no meio."""
    exec(compile(texto, caminho, "exec"), remocao.__dict__)


def git(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True)


MANIFESTO = {
    "pecas": [
        {"origem": "pecas/um.txt", "destino": "spec/_fontes/um.txt", "sinal": "spec"},
        {"origem": "pasta", "destino": "spec/_fontes/pasta", "sinal": "spec"},
        {"origem": "mem.txt", "destino": "$MEM/mem.txt", "sinal": "claude"},
        {"origem": "adapt.txt", "destino": "spec/_fontes/adapt.txt", "sinal": "spec"},
        {"origem": "pecas/aviso.py", "destino": ".claude/hooks/aviso.py", "sinal": "claude"},
        {"origem": "pecas/safety-net.sh", "destino": ".claude/hooks/safety-net.sh", "sinal": "claude"},
        {"origem": "pecas/trava-pleno.py", "destino": ".claude/hooks/trava-pleno.py", "sinal": "claude"},
        {"origem": "pecas/statusline.py", "destino": ".claude/statusline.py", "sinal": "claude"},
        {"origem": "pecas/plugin.js", "destino": ".opencode/plugins/safety-net.js", "sinal": "opencode"},
    ],
    "instancias": [
        {"origem": "settings-kit.json", "destino": ".claude/settings.json", "sinal": "claude",
         "executavel": False, "lacunas": []},
        {"origem": "inst.txt", "destino": "inst.txt", "sinal": "spec", "executavel": False, "lacunas": []},
        {"origem": "cheio.txt", "destino": "cheio.txt", "sinal": "spec", "executavel": False, "lacunas": []},
        {"origem": "pleno-kit.md", "destino": ".claude/agents/pleno.md", "sinal": "claude",
         "executavel": False, "lacunas": ["<NOME DO PROJETO>", "<MODELO_PLENO>"]},
        {"origem": "oc-kit.json", "destino": "opencode.json", "sinal": "opencode",
         "executavel": False, "lacunas": ["<MODELO_PRINCIPAL>", "<MODEO_LEVE>"]},
    ],
    "pastas": [{"destino": "spec/vazia", "sinal": "spec"},
               {"destino": "spec/comconteudo", "sinal": "spec"}],
    "ignorar": {"time": ["docs/"], "escolha": ["spec/", ".claude"]},
    "opcionais": {},
}


# As peças que o settings.json do projeto chama, e o modelo do kit: tudo cita a peça sob $CLAUDE_PROJECT_DIR.
PECAS_DO_SETTINGS = {"aviso.py": "aviso\n", "safety-net.sh": "rede\n", "trava-pleno.py": "trava\n",
                     "statusline.py": "linha\n", "plugin.js": "plugin\n"}
HOOK_ANTIGO = 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/%s"'
HOOK_NOVO = '[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/%s" ] && python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/%s" || exit 0'
SETTINGS_DO_KIT = {
    "effortLevel": "high",
    "permissions": {"deny": ["Read(**/vendor/**)", "Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)",
                             "Agent(claude)"],
                    "allow": ["Bash(git status:*)", "Bash(python3 .claude/statusline.py:*)"]},
    "statusLine": {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/statusline.py"'},
    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": '"$CLAUDE_PROJECT_DIR/.claude/hooks/safety-net.sh"', "onFailure": "block"},
        {"type": "command", "command": HOOK_NOVO % ("trava-pleno.py", "trava-pleno.py"), "onFailure": "block"}]}],
        "Stop": [{"hooks": [{"type": "command", "command": HOOK_ANTIGO % "aviso.py"}]}]},
}
AUSENTES = {".claude/hooks/aviso.py", ".claude/hooks/safety-net.sh", ".claude/hooks/trava-pleno.py",
            ".claude/statusline.py"}


def settings_preenchido():
    """O settings.json de um projeto que usa o kit e pôs o dele: o que é do kit, nos dois formatos de
    comando, e o que é do projeto, que fica."""
    cfg = json.loads(json.dumps(SETTINGS_DO_KIT))
    cfg["env"] = {"BASH_MAX_OUTPUT_LENGTH": "15000"}
    cfg["permissions"]["deny"].append("Agent(meu)")
    cfg["permissions"]["allow"] += ["Bash(php artisan test:*)", "Bash(python3 .claude/hooks/aviso.py)"]
    cfg["hooks"]["PreToolUse"].append({"matcher": "Edit", "hooks": [{"type": "command", "command": "make lint"}]})
    cfg["hooks"]["PostToolUse"] = [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": HOOK_NOVO % ("aviso.py", "aviso.py")},
        {"type": "command", "command": "echo meu"}]}]
    return cfg


def comandos(cfg):
    """Todo comando de hook e de statusLine do settings.json."""
    achados = [h.get("command", "") for regras in cfg.get("hooks", {}).values() for r in regras
               for h in r.get("hooks", [])]
    return [c for c in achados + [cfg.get("statusLine", {}).get("command", "")] if c]


def montar(base):
    home = os.path.join(base, "home")
    os.makedirs(home)
    escrever(os.path.join(base, "gitconfig"),
             "[user]\n\tname = Teste\n\temail = teste@example.com\n[init]\n\tdefaultBranch = main\n")
    env = dict(os.environ, HOME=home, GIT_CONFIG_GLOBAL=os.path.join(base, "gitconfig"),
               GIT_CONFIG_NOSYSTEM="1")
    os.environ.update(HOME=home, GIT_CONFIG_GLOBAL=os.path.join(base, "gitconfig"),
                      GIT_CONFIG_NOSYSTEM="1")

    kit = os.path.join(base, "kit")
    os.makedirs(kit)
    git(kit, "init", "-q")
    escrever(os.path.join(kit, "pecas/um.txt"), "conteudo um\n")
    escrever(os.path.join(kit, "pasta/a.txt"), "conteudo a\n")
    escrever(os.path.join(kit, "pasta/b.txt"), "conteudo b\n")
    escrever(os.path.join(kit, "mem.txt"), "conteudo mem\n")
    escrever(os.path.join(kit, "adapt.txt"), "original\n")
    for nome, texto in PECAS_DO_SETTINGS.items():
        escrever(os.path.join(kit, "pecas", nome), texto)
    escrever(os.path.join(kit, "settings-kit.json"), json.dumps(SETTINGS_DO_KIT, indent=2) + "\n")
    escrever(os.path.join(kit, "inst.txt"), "template\n")
    escrever(os.path.join(kit, "cheio.txt"), "template2\n")
    escrever(os.path.join(kit, "pleno-kit.md"),
             "---\nname: pleno\nmodel: <MODELO_PLENO>\n---\ncorpo\n")
    escrever(os.path.join(kit, "oc-kit.json"),
             json.dumps({"model": "<MODELO_PRINCIPAL>", "small_model": "<MODEO_LEVE>"}))
    shutil.copy(os.path.join(AQUI, "atualizar.py"), os.path.join(kit, "atualizar.py"))
    escrever(os.path.join(kit, "maquina.json"), json.dumps(MANIFESTO, indent=1, ensure_ascii=False))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "kit")

    proj = os.path.join(base, "proj")
    os.makedirs(proj)
    git(proj, "init", "-q")
    escrever(os.path.join(proj, "spec/_fontes/um.txt"), "conteudo um\n")
    escrever(os.path.join(proj, "spec/_fontes/pasta/a.txt"), "conteudo a\n")
    escrever(os.path.join(proj, "spec/_fontes/pasta/b.txt"), "EDITADO\n")
    escrever(os.path.join(proj, "spec/_fontes/adapt.txt"), "meu port\n")
    escrever(os.path.join(proj, "inst.txt"), "template\n")
    escrever(os.path.join(proj, "cheio.txt"), "preenchido\n")
    os.makedirs(os.path.join(proj, "spec/vazia"))
    escrever(os.path.join(proj, "spec/comconteudo/do-usuario.txt"), "fica\n")
    escrever(os.path.join(proj, ".gitignore"), "docs/\nspec/\nlinha-alheia\ndocs/plans/\n")
    escrever(os.path.join(proj, ".git/info/exclude"), "spec/\n.claude\ndocs/plans/\nspec/estado.md\ndocs/plans/meu/\n")
    git(proj, "add", "-A")
    git(proj, "commit", "-q", "-m", "projeto")
    escrever(os.path.join(proj, "spec/_fontes/kit.json"),
             json.dumps({"adaptadas": {"spec/_fontes/adapt.txt":
                                       {"local": blob(os.path.join(proj, "spec/_fontes/adapt.txt")),
                                        "kit": blob(os.path.join(kit, "adapt.txt"))}}}, indent=1))
    git(proj, "config", "core.hooksPath", "spec/_fontes/hooks")

    mem = os.path.join(base, "mem")
    escrever(os.path.join(mem, "mem.txt"), "conteudo mem\n")
    return kit, proj, mem


def ctx_de(kit, proj, mem):
    return {"kit": kit, "proj": proj, "manifesto": MANIFESTO,
            "respostas": {"valor": {"runtimes": ["claude"]}}, "git": proj, "mem": mem}


def main():
    base = tempfile.mkdtemp(prefix="remocao-")
    try:
        kit, proj, mem = montar(base)
        ctx = ctx_de(kit, proj, mem)

        # --- planejar sem as flags ---
        planejadas, pend, contagem = remocao.planejar(ctx, {})
        destinos = {a["destino"] for a in planejadas if a["tipo"] == "apaga"}
        conferir("peça igual ao kit entra em apaga", "spec/_fontes/um.txt" in destinos)
        conferir("peça de pasta abre em arquivos e a igual entra", "spec/_fontes/pasta/a.txt" in destinos)
        conferir("peça registrada em adaptadas entra", "spec/_fontes/adapt.txt" in destinos)
        conferir("instância do template entra", "inst.txt" in destinos)
        conferir("o kit.json entra", "spec/_fontes/kit.json" in destinos)
        conferir("contagem: 5 arquivos e 1 pasta", contagem == (5, 1))

        textos = [p["texto"] for p in pend]
        ondes = [p["onde"] for p in pend]
        conferir("peça editada vira pendência e não entra em apaga",
                 "spec/_fontes/pasta/b.txt" in ondes and "spec/_fontes/pasta/b.txt" not in destinos
                 and any("apague à mão" in t for t in textos))
        conferir("instância preenchida vira pendência", "cheio.txt" in ondes)
        conferir("memória sem a flag vira pendência",
                 any(p["categoria"] == "memória" for p in pend)
                 and not any(a["tipo"] == "apaga" and a["destino"].startswith(mem)
                             for a in planejadas))
        conferir("spec/ sem a flag vira pendência",
                 any(p["categoria"] == "spec" and p["onde"] == "spec/" for p in pend))

        pastas = [a["destino"] for a in planejadas if a["tipo"] == "pasta-fora"]
        conferir("pasta vazia entra em pasta-fora", "spec/vazia" in pastas)
        conferir("pasta com conteúdo do usuário fica", "spec/comconteudo" not in pastas)

        desconfig = [a for a in planejadas if a["tipo"] == "desconfig"]
        conferir("core.hooksPath do kit entra em desconfig",
                 len(desconfig) == 1 and desconfig[0]["valor"] == "spec/_fontes/hooks")
        gitignore = [a for a in planejadas if a["tipo"] == "linha-fora" and a["arquivo"] == ".gitignore"]
        conferir("linha-fora do .gitignore: as duas que estão lá, e a docs/plans/ não é tirada",
                 len(gitignore) == 2 and "docs/plans/" not in [a["texto"] for a in gitignore])
        exclude = [a for a in planejadas if a["tipo"] == "linha-fora" and a["arquivo"] != ".gitignore"]
        conferir("linha-fora do exclude: spec/, .claude, docs/plans/ e spec/estado.md; a docs/plans/meu/ fica",
                 sorted(a["texto"] for a in exclude) == sorted([".claude", "docs/plans/", "spec/", "spec/estado.md"]))

        # --- aplicar e conferir o chão ---
        resultado = acoes.executar(planejadas, proj)
        conferir("aplicar remove o que era do kit",
                 not os.path.exists(os.path.join(proj, "spec/_fontes/um.txt"))
                 and not os.path.exists(os.path.join(proj, "inst.txt"))
                 and not os.path.exists(os.path.join(proj, "spec/_fontes/kit.json")))
        conferir("aplicar não mexe no que é do usuário",
                 os.path.exists(os.path.join(proj, "spec/_fontes/pasta/b.txt"))
                 and os.path.exists(os.path.join(proj, "cheio.txt"))
                 and os.path.exists(os.path.join(proj, "spec/comconteudo/do-usuario.txt")))
        conferir("linha alheia fica no .gitignore",
                 "linha-alheia" in open(os.path.join(proj, ".gitignore"), encoding="utf-8").read()
                 and "spec/" not in open(os.path.join(proj, ".gitignore"), encoding="utf-8").read())
        conferir("o exclude perde as linhas do kit, e a parecida do dev fica",
                 open(os.path.join(proj, ".git/info/exclude"), encoding="utf-8").read() == "docs/plans/meu/\n")
        conferir("o .gitignore mantém docs/plans/: as linhas do destinos não entram nele",
                 "docs/plans/\n" in open(os.path.join(proj, ".gitignore"), encoding="utf-8").read())
        conferir("pasta vazia sai", not os.path.exists(os.path.join(proj, "spec/vazia")))
        _, hooks = remocao._git(proj, "config", "--get", "core.hooksPath")
        conferir("core.hooksPath volta vazio", hooks == "")

        # --- segunda chamada: nada a fazer ---
        planejadas2, pend2, contagem2 = remocao.planejar(ctx, {})
        conferir("segunda chamada: nada para apagar", contagem2 == (0, 0))
        conferir("segunda chamada: as pendências do usuário seguem",
                 "spec/_fontes/pasta/b.txt" in [p["onde"] for p in pend2])

        # --- a gravação de modelos do instalar é do kit: o remover a reconhece ---
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: sonnet\n---\ncorpo\n")
        escrever(os.path.join(proj, "opencode.json"),
                 json.dumps({"model": "google/gemini-x", "small_model": "google/gemini-mini",
                             "agent": {"explore": {"model": "google/gemini-x"}}}, indent=2) + "\n")
        escrever(os.path.join(proj, "spec/_fontes/kit.json"),
                 json.dumps({"modelos": {"claude": {"pleno": "sonnet"},
                                         "opencode": {"principal": "google/gemini-x",
                                                      "leve": "google/gemini-mini"}}}, indent=1))
        planejadas_m, _, _ = remocao.planejar(ctx, {})
        destinos_m = {a["destino"] for a in planejadas_m if a["tipo"] == "apaga"}
        conferir("a instância com só os modelos do kit.json gravados entra em apaga",
                 ".claude/agents/pleno.md" in destinos_m and "opencode.json" in destinos_m)
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: sonnet\nnome: o projeto\n---\ncorpo\n")
        _, pend_nome, _ = remocao.planejar(ctx, {})
        conferir("a instância que o projeto editou além do modelo fica",
                 any(p["onde"] == ".claude/agents/pleno.md" and "apague à mão" in p["texto"]
                     for p in pend_nome))
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: claude-sonnet-5-5\n---\ncorpo\n")
        escrever(os.path.join(proj, "spec/_fontes/kit.json"), json.dumps({"adaptadas": {}}, indent=1))
        _, pend_sj, _ = remocao.planejar(ctx, {})
        conferir("sem os modelos no kit.json, o model fora do padrão fica de fora",
                 any(p["onde"] == ".claude/agents/pleno.md" and "apague à mão" in p["texto"]
                     for p in pend_sj))

        # --- o histórico das instâncias: o modelo muda depois da cópia, e a cópia intacta segue sendo do kit ---
        hist = os.path.join(base, "hist")
        os.makedirs(hist)
        kit_h = os.path.join(hist, "kit")
        os.makedirs(kit_h)
        git(kit_h, "init", "-q")
        manifesto_h = {"pecas": [], "pastas": [], "ignorar": {}, "opcionais": {}, "instancias": [
            {"origem": "settings-kit.json", "destino": ".claude/settings.json", "sinal": "claude",
             "executavel": False, "lacunas": ["__FRONT_BUILD_DIRS__"]},
            {"origem": "analise-kit.md", "destino": ".claude/skills/analise/SKILL.md", "sinal": "claude",
             "executavel": False, "lacunas": ["<EXTENSAO>"]},
            {"origem": "pleno-kit.md", "destino": ".claude/agents/pleno.md", "sinal": "claude",
             "executavel": False, "lacunas": ["<MODELO_PLENO>"]},
            {"origem": "oc-kit.json", "destino": "opencode.json", "sinal": "opencode",
             "executavel": False, "lacunas": ["<MODELO_PRINCIPAL>"]}]}
        v1 = {"settings-kit.json": json.dumps({"hooks": {"Stop": []}, "x": "__FRONT_BUILD_DIRS__", "rev": "v1"}) + "\n",
              "analise-kit.md": "analise v1 <EXTENSAO>\n",
              "pleno-kit.md": "---\nname: pleno\nmodel: <MODELO_PLENO>\n---\ncorpo v1\n",
              "oc-kit.json": json.dumps({"model": "<MODELO_PRINCIPAL>", "small_model": "<MODELO_LEVE>",
                                         "campo": "v1"})}
        for nome, texto in v1.items():
            escrever(os.path.join(kit_h, nome), texto)
        shutil.copy(os.path.join(AQUI, "atualizar.py"), os.path.join(kit_h, "atualizar.py"))
        escrever(os.path.join(kit_h, "maquina.json"), json.dumps(manifesto_h))
        git(kit_h, "add", "-A")
        git(kit_h, "commit", "-q", "-m", "v1")
        proj_h = os.path.join(hist, "proj")
        escrever(os.path.join(proj_h, ".claude/settings.json"), v1["settings-kit.json"])
        escrever(os.path.join(proj_h, ".claude/skills/analise/SKILL.md"), v1["analise-kit.md"])
        escrever(os.path.join(proj_h, ".claude/agents/pleno.md"),
                 v1["pleno-kit.md"].replace("<MODELO_PLENO>", "sonnet"))
        escrever(os.path.join(proj_h, "opencode.json"), json.dumps(
            {"model": "google/gemini-x", "small_model": "google/gemini-mini", "campo": "v1",
             "agent": {"explore": {"model": "google/gemini-x"}}}, indent=2) + "\n")
        escrever(os.path.join(proj_h, "spec/_fontes/kit.json"),
                 json.dumps({"modelos": {"opencode": {"principal": "google/gemini-x",
                                                      "leve": "google/gemini-mini"}}}))
        # O modelo muda depois da cópia: o atual do kit já não é o que o projeto recebeu.
        for nome in v1:
            escrever(os.path.join(kit_h, nome), v1[nome].replace("v1", "v2"))
        git(kit_h, "add", "-A")
        git(kit_h, "commit", "-q", "-m", "v2")
        # O mesmo kit sem o git, como o pacote do npm: historico/ com os textos de cada versão.
        kit_p = os.path.join(hist, "pacote")
        shutil.copytree(kit_h, kit_p, ignore=shutil.ignore_patterns(".git"))
        escrever(os.path.join(kit_p, "package.json"), json.dumps({"version": "1.0.0"}))
        pecas_p = {}
        for nome in v1:
            hashes = [h for h in git(kit_h, "log", "--format=%H", "--", nome).stdout.split()]
            blobs = [git(kit_h, "rev-parse", c + ":" + nome).stdout.strip() for c in hashes]
            pecas_p[nome] = {"atual": blobs[0], "historico": sorted(blobs)}
            for b in blobs:
                escrever(os.path.join(kit_p, "historico/objetos", b), git(kit_h, "cat-file", "blob", b).stdout)
        escrever(os.path.join(kit_p, "historico/pecas.json"), json.dumps({"formato": 1, "pecas": pecas_p}))

        def apaga_h(kit_do_plano, proj_do_plano=proj_h):
            ctx_h = {"kit": kit_do_plano, "proj": proj_do_plano, "manifesto": manifesto_h,
                     "respostas": {"valor": {"runtimes": ["claude"]}}, "git": None, "mem": os.path.join(hist, "mem")}
            acoes_h, pend_h, _ = remocao.planejar(ctx_h, {})
            return ({a["destino"] for a in acoes_h if a["tipo"] == "apaga"},
                    {p["onde"] for p in pend_h})
        DE_V1 = {".claude/settings.json", ".claude/skills/analise/SKILL.md", ".claude/agents/pleno.md",
                 "opencode.json"}
        sai_h, fica_h = apaga_h(kit_h)
        conferir("histórico: a cópia da v1 (settings, análise, agente com modelo, opencode.json) é do kit "
                 "depois que o modelo muda", DE_V1 <= sai_h and not (DE_V1 & fica_h))
        sai_p, fica_p = apaga_h(kit_p)
        conferir("histórico, no pacote sem git: o mesmo, pelo historico/objetos",
                 DE_V1 <= sai_p and not (DE_V1 & fica_p))
        escrever(os.path.join(proj_h, ".claude/skills/analise/SKILL.md"), "analise do projeto <EXTENSAO>\n")
        escrever(os.path.join(proj_h, ".claude/agents/pleno.md"),
                 v1["pleno-kit.md"].replace("<MODELO_PLENO>", "sonnet").replace("corpo", "meu corpo"))
        sai_e, fica_e = apaga_h(kit_h)
        conferir("histórico: a cópia que o projeto editou continua fora, com ou sem o modelo preenchido",
                 not ({".claude/skills/analise/SKILL.md", ".claude/agents/pleno.md"} & sai_e)
                 and {".claude/skills/analise/SKILL.md", ".claude/agents/pleno.md"} <= fica_e)
        escrever(os.path.join(proj_h, ".claude/skills/analise/SKILL.md"), v1["analise-kit.md"])
        escrever(os.path.join(proj_h, ".claude/agents/pleno.md"),
                 v1["pleno-kit.md"].replace("<MODELO_PLENO>", "sonnet"))

        # mutação: o remover que compara só com o modelo atual deixa de reconhecer a cópia da v1
        caminho_h = os.path.join(AQUI, "instalador", "remocao.py")
        original_h = open(caminho_h, encoding="utf-8").read()
        mutado_h = (original_h.replace('or b in atualizar.historico(inst["origem"])', 'or False')
                    .replace("[f.read()] + versoes_da_instancia(inst)", "[f.read()]"))
        try:
            conferir("mutação: o texto do histórico existe para ser tirado", mutado_h.count("or False") == 1
                     and "versoes_da_instancia(inst)]" not in mutado_h and mutado_h != original_h)
            carregar_mutado(caminho_h, mutado_h)
            sai_m, fica_m = apaga_h(kit_h)
            conferir("mutação: comparando só com o modelo atual, a cópia da v1 vira pendência (vermelho)",
                     not (DE_V1 & sai_m) and DE_V1 <= fica_m)
        finally:
            carregar_mutado(caminho_h, original_h)
            sai_v, fica_v = apaga_h(kit_h)
            conferir("mutação desfeita: a cópia da v1 volta a ser do kit (verde)",
                     DE_V1 <= sai_v and not (DE_V1 & fica_v))

        # --- com as flags ---
        escrever(os.path.join(proj, "spec/produto.md"), "do usuario\n")
        _, _, _ = remocao.planejar(ctx, {"spec": True})
        conferir("com --spec não há pendência de spec/",
                 not any(p["categoria"] == "spec" for p in remocao.planejar(ctx, {"spec": True})[1]))
        com_mem, pend_mem, cont_mem = remocao.planejar(ctx, {"memoria": True})
        conferir("com --memoria a peça de memória entra",
                 any(a["destino"] == os.path.join(mem, "mem.txt") for a in com_mem)
                 and not any(p["categoria"] == "memória" for p in pend_mem))

        # --- hooksPath alheio ---
        git(proj, "config", "core.hooksPath", "outra/pasta")
        _, pend3, _ = remocao.planejar(ctx, {})
        conferir("hooksPath alheio vira pendência e não mexe",
                 any(p["categoria"] == "git" and "valor alheio" in p["texto"] for p in pend3)
                 and not any(a["tipo"] == "desconfig" for a in remocao.planejar(ctx, {})[0]))

        # --- o settings.json preenchido: o remover o reescreve antes de apagar (V1) ---
        def proj_de(nome, arquivos):
            pasta = os.path.join(base, nome)
            os.makedirs(pasta)
            for rel, texto in arquivos.items():
                escrever(os.path.join(pasta, rel), texto)
            return pasta

        def ctx_sem_git(pasta):
            return dict(ctx_de(kit, pasta, mem), git=None)

        def plano(pasta):
            acoes_p, pend_p, _ = remocao.planejar(ctx_sem_git(pasta), {})
            return acoes_p, pend_p, {a["destino"] for a in acoes_p if a["tipo"] == "apaga"}

        pecas_iguais = {".claude/hooks/aviso.py": "aviso\n", ".claude/hooks/trava-pleno.py": "trava\n"}
        preenchido = json.dumps(settings_preenchido(), indent=4) + "\n"
        p1 = proj_de("settings-preenchido", dict(pecas_iguais, **{".claude/settings.json": preenchido}))
        acoes1, pend1, apaga1 = plano(p1)
        tipos = [a["tipo"] for a in acoes1]
        reescreve = [a for a in acoes1 if a["tipo"] == "reescreve"]
        conferir("settings preenchido: o plano reescreve, e a reescrita vem antes de todo apaga",
                 len(reescreve) == 1 and reescreve[0]["destino"] == ".claude/settings.json"
                 and tipos[0] == "reescreve" and "apaga" in tipos)
        conferir("settings preenchido: ausentes são as peças do manifesto que não estarão lá, as que já faltavam inclusive",
                 set(reescreve[0]["ausentes"]) >= AUSENTES
                 and ".claude/settings.json" not in reescreve[0]["ausentes"]
                 and ".claude/settings.json" not in apaga1)
        conferir("settings preenchido: o arquivo que fica é pendência que diz o que o remover tirou",
                 any(p["onde"] == ".claude/settings.json" and "tirou dele o que era do kit" in p["texto"]
                     for p in pend1))
        original_p1 = open(os.path.join(p1, ".claude/settings.json"), encoding="utf-8").read()
        conferir("settings preenchido: planejar não escreve", original_p1 == preenchido)
        res1 = acoes.executar(acoes1, p1)
        conferir("settings preenchido: a execução reescreve primeiro e nada falha",
                 res1["falhou"] == [] and res1["feito"][0] == "reescreve .claude/settings.json")
        novo1 = json.load(open(os.path.join(p1, ".claude/settings.json"), encoding="utf-8"))
        conferir("settings preenchido: nenhum comando para peça ausente, nos dois formatos, e sem o statusLine",
                 comandos(novo1) == ["make lint", "echo meu"] and "statusLine" not in novo1)
        conferir("settings preenchido: sem os allows das peças e sem as quatro negações Agent(...)",
                 novo1["permissions"]["allow"] == ["Bash(git status:*)", "Bash(php artisan test:*)"]
                 and novo1["permissions"]["deny"] == ["Read(**/vendor/**)", "Agent(meu)"])
        pergunta = {"permissions": {"ask": ["Edit(.mcp.json)", "Edit(opencode.json)", "Edit(opencode.jsonc)", "Edit(meu.json)"]}}
        conferir("as regras de pergunta do kit saem do settings.json, e a que a pessoa pôs fica",
                 acoes.settings_sem_kit(pergunta, set()) == {"permissions": {"ask": ["Edit(meu.json)"]}})
        with open(os.path.join(AQUI, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
            do_kit = json.load(f)["permissions"]
        da_trava = {l: [r for r in do_kit[l] if "/.claude/" in r or "/.opencode/" in r] for l in ("ask", "deny")}
        conferir("o remover tira as oito regras da trava que o settings.json do kit traz, e a regra de deny da pessoa fica",
                 [len(da_trava["ask"]), len(da_trava["deny"])] == [2, 6]
                 and acoes.settings_sem_kit({"permissions": {"ask": da_trava["ask"],
                                             "deny": ["Read(**/vendor/**)", *da_trava["deny"]]}}, set())
                 == {"permissions": {"deny": ["Read(**/vendor/**)"]}})
        conferir("settings preenchido: sem regra nem evento vazio, e o que é do projeto fica",
                 all(r.get("hooks") for regras in novo1["hooks"].values() for r in regras)
                 and sorted(novo1["hooks"]) == ["PostToolUse", "PreToolUse"]
                 and [r["matcher"] for r in novo1["hooks"]["PreToolUse"]] == ["Edit"]
                 and novo1["effortLevel"] == "high" and novo1["env"] == {"BASH_MAX_OUTPUT_LENGTH": "15000"})
        conferir("settings preenchido: as peças iguais ao kit saíram e o arquivo ficou",
                 not os.path.exists(os.path.join(p1, ".claude/hooks/aviso.py"))
                 and os.path.exists(os.path.join(p1, ".claude/settings.json")))
        depois_p1 = open(os.path.join(p1, ".claude/settings.json"), encoding="utf-8").read()
        acoes1b, _, _ = plano(p1)
        res1b = acoes.executar([{"tipo": "reescreve", "destino": ".claude/settings.json",
                                 "ausentes": sorted(AUSENTES)}], p1)
        conferir("settings preenchido: a segunda volta não tem o que reescrever e o arquivo não muda",
                 not any(a["tipo"] == "reescreve" for a in acoes1b) and res1b["pulado"]
                 and open(os.path.join(p1, ".claude/settings.json"), encoding="utf-8").read() == depois_p1)

        so_projeto = json.dumps({"effortLevel": "high", "hooks": {"Stop": [
            {"hooks": [{"type": "command", "command": "make lint"}]}]}}, indent=2) + "\n"
        p2 = proj_de("settings-so-do-projeto", {".claude/settings.json": so_projeto})
        acoes2, pend2_s, _ = plano(p2)
        conferir("settings sem nada do kit: não há o que reescrever, e fica como pendência de arquivo preenchido",
                 not any(a["tipo"] == "reescreve" for a in acoes2)
                 and any(p["onde"] == ".claude/settings.json" and "apague à mão" in p["texto"] for p in pend2_s))

        p3 = proj_de("settings-igual-ao-kit", {".claude/settings.json": json.dumps(SETTINGS_DO_KIT, indent=2) + "\n"})
        acoes3, _, apaga3 = plano(p3)
        conferir("settings igual ao modelo do kit: sai inteiro, sem reescrever",
                 ".claude/settings.json" in apaga3 and not any(a["tipo"] == "reescreve" for a in acoes3))

        # --- env: a espera do limite que o kit põe sai; a chave que a pessoa mudou fica ---
        do_kit_env = {"CLAUDE_CODE_RETRY_WATCHDOG": "1", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "19800000",
                      "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "600000"}
        with open(os.path.join(AQUI, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
            env_do_kit = json.load(f)["env"]
        conferir("env: a lista da remoção é a do settings do kit",
                 acoes.ENV_DO_KIT == {k: v for k, v in env_do_kit.items() if k.startswith("CLAUDE_CODE_RETRY_WATCHDOG")})
        mudada = {**do_kit_env, "CLAUDE_CODE_RETRY_WATCHDOG": "0", "BASH_MAX_OUTPUT_LENGTH": "15000"}
        conferir("env: a remoção tira as do kit e deixa a mudada",
                 acoes.settings_sem_kit({"env": mudada}, set())
                 == {"env": {"CLAUDE_CODE_RETRY_WATCHDOG": "0", "BASH_MAX_OUTPUT_LENGTH": "15000"}}
                 and acoes.settings_sem_kit({"env": dict(do_kit_env)}, set()) == {}
                 and acoes.settings_sem_kit({"env": {}}, set()) == {"env": {}}
                 and acoes.settings_sem_kit({"env": "texto"}, set()) == {"env": "texto"})
        # a chave que a pessoa mudou fica, qualquer que seja das três
        for chave in do_kit_env:
            conferir(f"env: a chave mudada fica sozinha, {chave}",
                     acoes.settings_sem_kit({"env": {**do_kit_env, chave: "9"}}, set()) == {"env": {chave: "9"}})

        # --- o que o kit entregou e aposentou: o remover o reconhece, e a regra que sai do settings.json é só a da peça ---
        def blob_de_texto(texto):
            dados = texto.encode("utf-8")
            return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()

        # o kit com as regras do *.env no meio do deny; o projeto as tem no fim, como o atualizar as soma
        kit_env = os.path.join(base, "kit-env")
        shutil.copytree(kit, kit_env)
        deny_kit = ["Read(**/vendor/**)", "Read(**/*.env)", "Edit(**/*.env)", "Read(**/node_modules/**)",
                    *SETTINGS_DO_KIT["permissions"]["deny"][1:]]
        com_env = json.loads(json.dumps(SETTINGS_DO_KIT))
        com_env["permissions"]["deny"] = deny_kit
        escrever(os.path.join(kit_env, "settings-kit.json"), json.dumps(com_env, indent=2) + "\n")
        fim = json.loads(json.dumps(com_env))
        fim["permissions"]["deny"] = [r for r in deny_kit if "*.env" not in r] + ["Read(**/*.env)", "Edit(**/*.env)"]
        p_fim = proj_de("deny-somado-no-fim", {".claude/settings.json": json.dumps(fim, indent=2) + "\n"})
        acoes_fim, _, _ = remocao.planejar(dict(ctx_de(kit_env, p_fim, mem), git=None), {})
        conferir("a regra do deny que o atualizar somou no fim não faz do settings.json um arquivo da pessoa",
                 any(a["tipo"] == "apaga" and a["destino"] == ".claude/settings.json" for a in acoes_fim)
                 and not any(a["tipo"] == "reescreve" for a in acoes_fim))

        # o que o kit entregou sai; o que a pessoa editou fica, como pendência
        man_ap = dict(MANIFESTO, aposentadas=[
            {"destino": "velha/igual.txt", "entregues": [blob_de_texto("versao que o kit entregou\n")],
             "motivo": "saiu do kit"},
            {"destino": "velha/mudada.txt", "entregues": [blob_de_texto("versao antiga do kit\n")],
             "motivo": "saiu do kit"}])
        p_ap = proj_de("aposentadas", {"velha/igual.txt": "versao que o kit entregou\n",
                                       "velha/mudada.txt": "versao que a pessoa editou\n"})
        acoes_ap, pend_ap, _ = remocao.planejar(dict(ctx_de(kit, p_ap, mem), git=None, manifesto=man_ap), {})
        apaga_ap = {a["destino"] for a in acoes_ap if a["tipo"] == "apaga"}
        conferir("a aposentada como o kit entregou sai, e a editada fica como pendência",
                 "velha/igual.txt" in apaga_ap and "velha/mudada.txt" not in apaga_ap
                 and any(p["onde"] == "velha/mudada.txt" and "apague à mão" in p["texto"] for p in pend_ap))

        # a permissão da peça aposentada sai do settings.json, e o que é da pessoa fica
        velha = "velha\n"
        p_perm = proj_de("permissao-da-aposentada", {
            ".claude/hooks/velha.test.sh": velha,
            ".claude/settings.json": json.dumps({"effortLevel": "high", "permissions": {
                "deny": ["Read(**/vendor/**)", "Agent(meu)"],
                "allow": ["Bash(git status:*)", "Bash(bash .claude/hooks/velha.test.sh)"]}}, indent=2) + "\n"})
        man_perm = dict(MANIFESTO, aposentadas=[{"destino": ".claude/hooks/velha.test.sh",
                                                 "entregues": [blob_de_texto(velha)], "motivo": "saiu do kit"}])
        acoes_perm, _, _ = remocao.planejar(dict(ctx_de(kit, p_perm, mem), git=None, manifesto=man_perm), {})
        res_perm = acoes.executar(acoes_perm, p_perm)
        novo_perm = json.load(open(os.path.join(p_perm, ".claude/settings.json"), encoding="utf-8"))
        conferir("a permissão da peça aposentada sai do settings.json",
                 res_perm["falhou"] == [] and novo_perm == {"effortLevel": "high", "permissions": {
                     "deny": ["Read(**/vendor/**)", "Agent(meu)"], "allow": ["Bash(git status:*)"]}})

        # o plugin core editado segura o que ele usa
        p4 = proj_de("plugin-editado", {
            ".opencode/plugins/safety-net.js": "plugin editado por mim\n",
            ".claude/hooks/safety-net.sh": "rede\n", ".claude/hooks/trava-pleno.py": "trava\n",
            ".claude/hooks/aviso.py": "aviso\n",
            ".claude/settings.json": json.dumps(SETTINGS_DO_KIT, indent=2) + "\n"})
        acoes4, pend4, apaga4 = plano(p4)
        conferir("plugin core editado: o safety-net.sh, o trava-pleno.py e o settings.json ficam, com a pendência",
                 not ({".claude/hooks/safety-net.sh", ".claude/hooks/trava-pleno.py", ".claude/settings.json"}
                      & apaga4)
                 and ".claude/hooks/aviso.py" in apaga4
                 and all(any(p["onde"] == d and ".opencode/plugins/safety-net.js" in p["texto"] for p in pend4)
                         for d in (".claude/hooks/safety-net.sh", ".claude/hooks/trava-pleno.py"))
                 and any(p["onde"] == ".claude/settings.json" and "plugin" in p["texto"] for p in pend4))
        res4 = acoes.executar(acoes4, p4)
        novo4 = json.load(open(os.path.join(p4, ".claude/settings.json"), encoding="utf-8"))
        conferir("plugin core editado: o settings.json que fica perde o que citava peça ausente e as negações, e guarda o deny",
                 res4["falhou"] == [] and "Read(**/vendor/**)" in novo4["permissions"]["deny"]
                 and not [d for d in novo4["permissions"]["deny"] if d.startswith("Agent(")]
                 and "statusLine" not in novo4 and "Stop" not in novo4["hooks"]
                 and len(comandos(novo4)) == 2
                 and os.path.exists(os.path.join(p4, ".claude/hooks/safety-net.sh"))
                 and os.path.exists(os.path.join(p4, ".claude/hooks/trava-pleno.py")))
        p4b = proj_de("plugin-intacto", {".opencode/plugins/safety-net.js": "plugin\n",
                                         ".claude/hooks/safety-net.sh": "rede\n"})
        _, _, apaga4b = plano(p4b)
        conferir("plugin igual ao kit: sai junto com o que ele usa",
                 {".opencode/plugins/safety-net.js", ".claude/hooks/safety-net.sh"} <= apaga4b)

        # sem JSON legível o remover não tira o hook: a peça que ele cita fica, e diz por quê
        ilegivel = ('{ "hooks": { "Stop": [ { "hooks": [ { "type": "command", "command":\n'
                    ' "python3 \\"$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py\\"" } ] } ] },\n'
                    ' "effortLevel": "high", }\n')
        p5 = proj_de("settings-ilegivel", dict(pecas_iguais, **{".claude/settings.json": ilegivel}))
        acoes5, pend5, apaga5 = plano(p5)
        conferir("settings ilegível: a peça que o hook cita fica, a que ele não cita sai, e não há reescrita",
                 ".claude/hooks/aviso.py" not in apaga5 and ".claude/hooks/trava-pleno.py" in apaga5
                 and not any(a["tipo"] == "reescreve" for a in acoes5))
        conferir("settings ilegível: a pendência diz por quê, na peça e no arquivo",
                 any(p["onde"] == ".claude/hooks/aviso.py" and "não é JSON legível" in p["texto"]
                     and "hook" in p["texto"] for p in pend5)
                 and any(p["onde"] == ".claude/settings.json" and "não é JSON legível" in p["texto"]
                         for p in pend5))
        res5 = acoes.executar(acoes5, p5)
        conferir("settings ilegível: a execução não toca no arquivo",
                 res5["falhou"] == [] and open(os.path.join(p5, ".claude/settings.json"), encoding="utf-8").read() == ilegivel
                 and os.path.exists(os.path.join(p5, ".claude/hooks/aviso.py")))

        # --- mutação: sem a reescrita do settings.json ---
        caminho_r = os.path.join(AQUI, "instalador", "remocao.py")
        original_r = open(caminho_r, encoding="utf-8").read()
        mutado_r = original_r.replace("if acoes_mod.settings_sem_kit(cfg_s, ausentes) != cfg_s:", "if False:")
        try:
            conferir("mutação: o texto da reescrita existe para ser tirado", mutado_r != original_r)
            carregar_mutado(caminho_r, mutado_r)
            acoes_v, _, _ = remocao.planejar(ctx_sem_git(p1), {})
            p1m = proj_de("settings-mutante", dict(pecas_iguais, **{".claude/settings.json": preenchido}))
            acoes_m, _, _ = remocao.planejar(ctx_sem_git(p1m), {})
            conferir("mutação: sem a reescrita, o plano não reescreve nada (vermelho)",
                     not any(a["tipo"] == "reescreve" for a in acoes_m))
        finally:
            carregar_mutado(caminho_r, original_r)
            p1v = proj_de("settings-verde", dict(pecas_iguais, **{".claude/settings.json": preenchido}))
            acoes_verde, _, _ = remocao.planejar(ctx_sem_git(p1v), {})
            conferir("mutação desfeita: o plano volta a reescrever o settings.json (verde)",
                     any(a["tipo"] == "reescreve" for a in acoes_verde))

        # --- mutação: sem a checagem de blob ---
        caminho = os.path.join(AQUI, "instalador", "remocao.py")
        original = open(caminho, encoding="utf-8").read()
        mutado = original.replace('if b in atualizar.historico(origem_rel):\n            return True',
                                  'if True:\n            return True')
        try:
            carregar_mutado(caminho, mutado)
            vermelho, pend_vermelho, _ = remocao.planejar(ctx, {})
            conferir("mutação: sem a checagem, o editado entra em apaga (vermelho)",
                     any(a["tipo"] == "apaga" and a["destino"] == "spec/_fontes/pasta/b.txt"
                         for a in vermelho)
                     and not any(p["onde"] == "spec/_fontes/pasta/b.txt" for p in pend_vermelho))
        finally:
            carregar_mutado(caminho, original)
            _, pend_verde, _ = remocao.planejar(ctx, {})
            conferir("mutação desfeita: o editado volta a ficar de fora (verde)",
                     any(p["onde"] == "spec/_fontes/pasta/b.txt"
                         and "apague à mão" in p["texto"] for p in pend_verde))

        # --- o sobreposto do atalho 4: a ligação sai no plano, e o relatório diz o commit e o comando ---
        gitdir = S.criar(proj, D.ATALHOS["aparte"])
        C.git_sobreposto(gitdir, proj, "-c", "user.name=prova", "-c", "user.email=prova@exemplo.test",
                         "commit", "--allow-empty", "-q", "-m", "um")
        a_s, p_s, _ = remocao.planejar(ctx, {})
        conferir("o atalho 4 entra no plano: a ligação sai, com o git-dir como valor",
                 {"tipo": "desconfig", "chave": C.CHAVE_AMBIENTE, "valor": gitdir} in a_s
                 and not any(a["tipo"] == "apaga" and gitdir in a["destino"] for a in a_s))
        conferir("sem remoto, o relatório diz sem remoto e o comando para apagar",
                 any(p["onde"] == gitdir and "sem remoto" in p["texto"] and "rm -rf " + gitdir in p["texto"]
                     for p in p_s))
        C.git_sobreposto(gitdir, proj, "remote", "add", C.REMOTO, os.path.join(base, "remoto.git"))
        _, p_s, _ = remocao.planejar(ctx, {})
        conferir("com remoto e um commit por enviar, o relatório diz 1 commit não enviado",
                 any(p["onde"] == gitdir and "1 commit não enviado" in p["texto"] for p in p_s))
        git(proj, "config", "--local", "--unset", C.CHAVE_AMBIENTE)
        a_s, p_s, _ = remocao.planejar(ctx, {})
        conferir("sem o atalho 4, o plano não tem a ligação nem o sobreposto no relatório",
                 not any(a.get("chave") == C.CHAVE_AMBIENTE for a in a_s)
                 and not any("rm -rf" in p["texto"] for p in p_s))
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("remocao: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
