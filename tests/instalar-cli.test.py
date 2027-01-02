"""Prova o contrato da linha de comando e das respostas do instalar, sobre um kit falso.

O kit falso tem cópia do instalar.py, instalador/ (só __init__ e respostas) e um maquina.json
com o catálogo. A linha de comando roda por subprocess, sem TTY; o resolver roda em processo,
com um perguntar falso que grava o que recebe. Sai 1 se alguma prova falhou.
"""

import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(ORIGEM, "tests", "instalar-auditoria"))
import driver  # noqa: E402

AMBIENTE_DO_KIT = "npx @bsdesenv/prumo@latest ambiente"  # o kit falso não é clone nem tem package.json
RESULTADOS = []
FALHAS = []

CATALOGO = {
    "custo": {"padrao": True, "decide": "usuario",
              "descricao": "medidor, avisos de consumo e skill consumo"},
    "rodape": {"padrao": True, "decide": "usuario",
               "descricao": "statusline com custo, contexto e cache"},
    "release": {"padrao": "sinal", "decide": "usuario",
                "descricao": "commitlint, pre-push e check de release no CI"},
    "verificar-comentarios": {"padrao": None, "decide": "agente",
                              "descricao": "verificador de comentários"},
    "verificar-documentacao": {"padrao": None, "decide": "agente",
                               "descricao": "verificador de documentação"},
    "verificar-template": {"padrao": None, "decide": "agente", "descricao": "verificador de template"},
    "verificar-entrega": {"padrao": None, "decide": "agente", "descricao": "verificador de entrega"},
    "navegador": {"padrao": None, "decide": "agente", "descricao": "agente navegador nos dois runtimes"},
}


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


class Pergunta:
    """Perguntar falso: responde só às chaves que recebe, como um terminal faria."""

    def __init__(self, resposta=None):
        self.resposta = resposta or {}
        self.chamadas = []

    def __call__(self, itens):
        self.chamadas.append(itens)
        pedidas = {i["chave"] for i in itens}
        modulos = next((i for i in itens if i["chave"] == "modulos"), None)
        if modulos is not None and any("opcionais." + k in self.resposta for k in modulos["opcoes"]):
            resto = {k: v for k, v in self.resposta.items() if k in pedidas and k != "modulos"}
            resto["modulos"] = [k for k in modulos["opcoes"]
                                if self.resposta.get("opcionais." + k) is True]
            return resto
        return {k: v for k, v in self.resposta.items() if k in pedidas}


def chaves_por_chamada(pergunta):
    return [[i["chave"] for i in c] for c in pergunta.chamadas]


def pares(r):
    return {k: (r["valor"][k], r["origem"][k]) for k in r["valor"]}


def confere_pares(r, esperado):
    p = pares(r)
    return all(p.get(k) == v for k, v in esperado.items())


def args(**kw):
    a = {"etapas": ["ignorar", "maquina", "trava"], "runtimes": None, "opcionais": {},
         "ignorar": None, "trava": None, "anterior": None, "modelos": None}
    a.update(kw)
    return a


def montar_kit(base):
    kit = os.path.join(base, "kit")
    shutil.copytree(os.path.join(ORIGEM, "instalador"), os.path.join(kit, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(kit, "pecas", "scripts"), exist_ok=True)  # o instalador/ lê o segredos.py
    shutil.copy(os.path.join(ORIGEM, "pecas", "scripts", "segredos.py"),
                os.path.join(kit, "pecas", "scripts", "segredos.py"))
    shutil.copy(os.path.join(ORIGEM, "instalar.py"), kit)
    # O motor de verdade, com um atualizar vazio: o contrato da linha de comando roda inteiro,
    # sem tocar nas peças do kit real. Ele responde "kit limpo, sem git" à conferência do kit sujo.
    with open(os.path.join(kit, "atualizar.py"), "w", encoding="utf-8") as f:
        f.write("GIT = False\n\n\ndef alteradas():\n    return []\n\n\n"
                "def main(argv=None, resultado=None):\n    return 0\n")
    with open(os.path.join(kit, "maquina.json"), "w", encoding="utf-8") as f:
        json.dump({"pecas": [], "instancias": [], "pastas": [],
                   "ignorar": {"time": [], "escolha": []}, "opcionais": CATALOGO},
                  f, indent=1, ensure_ascii=False)
    return kit


def projeto(base, nome, git=False, kit_json=None):
    p = os.path.join(base, "projetos", nome)
    os.makedirs(p)
    if git:
        sh_git(p, "init", "-q")
    if kit_json is not None:
        os.makedirs(os.path.join(p, "spec", "_fontes"))
        with open(os.path.join(p, "spec", "_fontes", "kit.json"), "w", encoding="utf-8") as f:
            json.dump(kit_json, f)
    return p


def toca(p, *rels):
    """Cria arquivos vazios (ou pastas, quando o caminho termina em /) dentro do projeto."""
    for rel in rels:
        caminho = os.path.join(p, rel)
        if rel.endswith("/"):
            os.makedirs(caminho, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            open(caminho, "w").close()


def sh_git(p, *args_git):
    return subprocess.run(["git", "-C", p, *args_git], capture_output=True, text=True)


def cli(kit, *args_cli, env=None):
    return subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), *args_cli],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)


def opencode_falso(base, versao):
    """Um opencode falso na frente do PATH, que diz a versão; o env para o instalar rodar com ele."""
    pasta = os.path.join(base, "bin-" + versao)
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, "opencode")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(f"#!/bin/sh\necho {versao}\n")
    os.chmod(caminho, 0o755)
    env = {**os.environ, "PATH": pasta + os.pathsep + os.environ["PATH"]}
    # a versão é lida de verdade: o PRUMO_SEM_DETECCAO a zera (o aviso da 2.x depende dela). O opencode é
    # este falso, mesmo que o PRUMO_OPENCODE herdado aponte para outro; o claude fica fora da primeira tela.
    env.pop("PRUMO_SEM_DETECCAO", None)
    env["PRUMO_OPENCODE"] = caminho
    env["PRUMO_CLAUDE"] = os.path.join(base, "sem-claude")
    return env


PERGUNTA = "\u25c6".encode("utf-8")  # o ◆ que abre cada pergunta do terminal


def cli_pty(kit, *args_cli, prazo=15, ate=PERGUNTA):
    """Roda o instalar com stdin e stderr num pseudo-terminal (o stdout segue um pipe): é o que liga as
    perguntas. Espera o processo sair, ou o texto `ate` aparecer no terminal (aí o mata: o instalar estava
    perguntando). Devolve (código, stdout, o que saiu no terminal, se foi morto)."""
    mestre, escravo = os.openpty()
    env = dict(os.environ, TERM="xterm")
    proc = subprocess.Popen([sys.executable, os.path.join(kit, "instalar.py"), *args_cli], stdin=escravo,
                            stderr=escravo, stdout=subprocess.PIPE, env=env, start_new_session=True)
    os.close(escravo)
    lido, fim = bytearray(), time.time() + prazo

    def ler():
        # terminal fechado é OSError no Linux e leitura vazia no macOS
        try:
            bloco = os.read(mestre, 4096)
        except OSError:
            bloco = b""
        lido.extend(bloco)
        return bool(bloco)

    aberto = True
    while aberto and proc.poll() is None and time.time() < fim and (ate is None or ate not in lido):
        prontos, _, _ = select.select([mestre], [], [], 0.1)
        if prontos:
            aberto = ler()
    # quem fechou o terminal está saindo: matar agora trocaria o código dele. O fim do processo vem antes de ler
    # o stdout, porque no macOS o filho com saída pendente no terminal não termina, nem solta o pipe
    _, morto, sobra = driver.encerrar(mestre, proc.pid, 0 if aberto else max(0.1, fim - time.time()), proc.poll)
    lido.extend(sobra)
    saida = proc.stdout.read().decode("utf-8", "replace")
    return proc.returncode, saida, lido.decode("utf-8", "replace"), morto


def cli_tela(kit, *args_cli, env):
    """Roda o instalar com stdin, stdout e stderr num pseudo-terminal, como o terminal de quem instala: é o
    ramo da tela. Devolve (código, o que saiu no terminal)."""
    mestre, escravo = os.openpty()
    proc = subprocess.Popen([sys.executable, os.path.join(kit, "instalar.py"), *args_cli], stdin=escravo,
                            stdout=escravo, stderr=escravo, env=env, start_new_session=True)
    os.close(escravo)
    lido, fim = bytearray(), time.time() + 15
    while time.time() < fim:
        prontos, _, _ = select.select([mestre], [], [], 0.1)
        if prontos:
            try:
                bloco = os.read(mestre, 4096)
            except OSError:  # terminal fechado: o filho saiu
                break
            if not bloco:
                break
            lido.extend(bloco)
        elif proc.poll() is not None:
            break
    _, _, sobra = driver.encerrar(mestre, proc.pid, max(0.1, fim - time.time()), proc.poll)
    lido.extend(sobra)
    return proc.returncode, lido.decode("utf-8", "replace")


def foto(pasta):
    """Cada arquivo sob a pasta e o que ele guarda: o antes e o depois de uma rodada."""
    visto = {}
    for raiz, pastas, nomes in os.walk(pasta):
        pastas[:] = [d for d in pastas if d != ".git"]
        for n in nomes:
            c = os.path.join(raiz, n)
            with open(c, "rb") as f:
                visto[os.path.relpath(c, pasta)] = f.read()
    return visto


def provas(base):
    home = os.path.join(base, "home")
    os.makedirs(home)
    gitcfg = os.path.join(base, "gitconfig")
    with open(gitcfg, "w") as f:
        f.write("[user]\n\tname = teste\n\temail = teste@example.com\n[commit]\n\tgpgsign = false\n")
    os.environ["HOME"] = home
    os.environ["GIT_CONFIG_GLOBAL"] = gitcfg
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"

    kit = montar_kit(base)
    sys.path.insert(0, kit)
    from instalador import respostas as R  # o do kit falso, não o instalador do repositório
    from instalador import perguntas
    from instalador import destinos as D

    manifesto = {"pecas": [{"origem": "a", "destino": ".claude/skills/spec/SKILL.md", "sinal": "claude"},
                           {"origem": "b", "destino": ".claude/hooks/aviso-lote.py", "sinal": "claude",
                            "opcional": "custo"},
                           {"origem": "c", "destino": ".claude/hooks/safety-net.sh", "sinal": "runtime"}],
                 "instancias": [{"origem": "d", "destino": ".claude/settings.json", "sinal": "runtime"},
                                {"origem": "e", "destino": ".claude/agents/pleno.md", "sinal": "claude"}],
                 "opcionais": CATALOGO}

    def resolve(p, pergunta=None, **kw):
        return R.resolver(p, manifesto, args(**kw), pergunta)

    # --- linha de comando ---
    r = cli(kit, "--help")
    conferir("--help lista as chaves de --opcional do catálogo",
             r.returncode == 0 and all(c in r.stdout for c in CATALOGO))
    conferir("--help traz a descrição de cada chave e exemplos",
             all(v["descricao"] in r.stdout for v in CATALOGO.values()) and "Exemplos:" in r.stdout)
    conferir("--help sai em português, começa pelo uso e não imprime usage: nem options:",
             r.stdout.startswith("Uso: ") and "usage:" not in r.stdout and "options:" not in r.stdout
             and "show this help" not in r.stdout)

    proj_cli = projeto(base, "cli")
    r = cli(kit, "--projeto", proj_cli, "--opcional", "xyz=sim")
    conferir("chave fora do catálogo sai 2 listando as válidas",
             r.returncode == 2 and all(c in r.stderr for c in CATALOGO))
    r = cli(kit, "--projeto", proj_cli, "--opcional", "custo=talvez")
    conferir("valor fora de sim ou nao sai 2", r.returncode == 2)
    r = cli(kit, "--projeto", proj_cli, "--runtimes", "claude,gemini")
    conferir("runtime desconhecido sai 2", r.returncode == 2)
    r = cli(kit, "--projeto", proj_cli, "--etapa", "deploy")
    conferir("etapa desconhecida sai 2", r.returncode == 2)
    conferir("o erro de flag sai em português, com os valores aceitos e um exemplo, e sem usage:",
             "o valor 'deploy' não vale para --etapa." in r.stderr and "Valores aceitos:" in r.stderr
             and "Exemplo: " in r.stderr and "usage:" not in r.stderr and "error:" not in r.stderr)
    r = cli(kit, "--projeto", proj_cli, "--etapa", "maquina")
    conferir("sem TTY e sem runtimes, com a etapa maquina, sai 2 nomeando --runtimes",
             r.returncode == 2 and "--runtimes" in r.stderr)
    r = cli(kit, "--projeto", proj_cli, "--etapa", "ignorar")
    conferir("--etapa ignorar não pede runtimes", r.returncode == 0)

    sub = os.path.join(kit, "sub")
    os.makedirs(sub)
    r = cli(kit, "--projeto", kit, "--runtimes", "claude")
    conferir("--projeto igual ao kit sai 1", r.returncode == 1)
    r = cli(kit, "--projeto", sub, "--runtimes", "claude")
    conferir("--projeto dentro do kit sai 1", r.returncode == 1)
    r = cli(kit, "--projeto", os.path.join(base, "nao-existe"), "--runtimes", "claude")
    conferir("--projeto inexistente sai 1", r.returncode == 1)

    toca(proj_cli, ".claude/skills/prumo/SKILL.md")  # sem a skill, no lugar da frase sai o pedido para instalar
    r = cli(kit, "--projeto", proj_cli, "--runtimes", "claude", "--opcional", "custo=nao",
            "--ignorar", "maquina", "--etapa", "maquina", "--etapa", "ignorar")
    conferir("stdout traz as ações executadas e a frase de passagem; em pipe, a curta, sem o comando do kit",
             r.returncode == 0 and "Instalando" in r.stdout
             and "já estavam no lugar" in r.stdout  # o atualizar vazio não escreveu nada
             and "\ncontinue a instalação do prumo\n" in r.stdout
             and " caminho" not in r.stdout)

    # --- precedência, chave a chave ---
    p1 = projeto(base, "precedencia", git=True,
                 kit_json={"runtimes": ["claude"], "opcionais": {"release": False},
                           "git": {"ignorar": "time", "versionar": "nenhum"}})
    perg1 = Pergunta({"trava": True, "opcionais.custo": True, "ignorar": "maquina", "runtimes": ["claude"]})
    r1 = resolve(p1, perg1, runtimes=["opencode"], opcionais={"custo": False})
    conferir("precedência: flag, kit.json e terminal valem chave a chave", confere_pares(r1, {
        "runtimes": (["opencode"], "flag"),
        "opcionais.custo": (False, "flag"),
        "opcionais.release": (False, "kit.json"),
        "ignorar": ("time", "kit.json"),
        "versionar": ("nenhum", "kit.json"),
        "trava": (True, "tty"),
    }))
    conferir("o terminal só pergunta o que flag e kit.json não responderam",
             chaves_por_chamada(perg1) == [["trava"]])
    conferir("gravaveis leva só flag, tty e deteccao, na forma do kit.json",
             R.gravaveis(r1) == {"runtimes": ["opencode"],
                                 "opcionais": {"custo": False, "rodape": False},
                                 "git": {"trava": True}})

    # --- reabrir as escolhas: o gravado vira padrão, e quem não responde fica com ele ---
    p_re = projeto(base, "reabrir", git=True,
                   kit_json={"runtimes": ["claude"], "opcionais": {"custo": True, "rodape": False},
                             "git": {"ignorar": "time", "versionar": "docs", "trava": True}})
    perg_re = Pergunta({"versionar": "ambos"})
    r_re = resolve(p_re, perg_re, reconfigurar=True)
    conferir("reabrir: versionar é perguntado com o gravado como padrão",
             any(i["chave"] == "versionar" and i.get("padrao") == "docs" for c in perg_re.chamadas for i in c))
    conferir("reabrir: a resposta nova vale, com origem tty",
             confere_pares(r_re, {"versionar": ("ambos", "tty")}))
    conferir("reabrir: o que não foi respondido fica com o gravado",
             confere_pares(r_re, {"ignorar": ("time", "kit.json"), "trava": (True, "kit.json"),
                                  "runtimes": (["claude"], "kit.json")}))
    r_vazio = resolve(p_re, Pergunta({}), reconfigurar=True)
    conferir("reabrir sem resposta: tudo volta com o gravado, origem kit.json",
             confere_pares(r_vazio, {"versionar": ("docs", "kit.json"), "ignorar": ("time", "kit.json")}))
    perg_norm = Pergunta({})
    resolve(p_re, perg_norm)
    conferir("sem reabrir: escolha gravada não é perguntada de novo",
             all("versionar" not in chaves and "ignorar" not in chaves for chaves in chaves_por_chamada(perg_norm)))

    # --- terminal: runtimes primeiro, depois o resto ---
    p2 = projeto(base, "terminal", git=True)
    toca(p2, ".claude/skills/spec/SKILL.md")
    perg2 = Pergunta({"runtimes": ["claude", "opencode"], "opcionais.custo": False,
                      "opcionais.release": True, "ignorar": "maquina", "trava": True})
    r2 = resolve(p2, perg2)
    conferir("terminal responde runtimes, módulos, ignorar e trava", confere_pares(r2, {
        "runtimes": (["claude", "opencode"], "tty"),
        "opcionais.custo": (False, "tty"),
        "opcionais.rodape": (False, "tty"),
        "opcionais.release": (True, "tty"),
        "ignorar": ("maquina", "tty"),
        "trava": (True, "tty"),
    }))
    conferir("terminal pergunta em duas chamadas, runtimes primeiro",
             chaves_por_chamada(perg2) == [["runtimes"], ["modulos", "versionar", "ignorar", "destinos", "trava"]]
             and perg2.chamadas[0][0]["padrao"] == ["claude"])
    itens2 = {i["chave"]: i for i in perg2.chamadas[1]} if len(perg2.chamadas) > 1 else {}
    conferir("itens: módulos com custo e rodapé no padrão, release fora, ignorar e trava no consentimento",
             itens2.get("modulos", {}).get("padrao") == ["custo", "rodape"]
             and itens2.get("modulos", {}).get("opcoes") == ["custo", "rodape", "release"]
             and itens2.get("modulos", {}).get("rotulos", {}).get("rodape") == "rodapé"
             and itens2.get("modulos", {}).get("dicas", {}).get("custo")
             and itens2.get("ignorar", {}).get("consentimento") is True
             and itens2.get("ignorar", {}).get("tipo") == "escolha"
             and itens2.get("ignorar", {}).get("opcoes") == ["maquina", "time", "nao"]
             and itens2.get("trava", {}).get("consentimento") is True
             and itens2.get("trava", {}).get("padrao") is None)

    p3 = projeto(base, "custo-sem-resposta", git=True)
    toca(p3, ".claude/")
    r3 = resolve(p3, Pergunta({"runtimes": ["claude"]}))
    conferir("custo sem resposta fica ligado com origem padrao", confere_pares(r3, {
        "runtimes": (["claude"], "tty"),
        "opcionais.custo": (True, "padrao"),
        "opcionais.release": (None, "pendente"),
        "ignorar": (None, "pendente"),
        "trava": (None, "pendente"),
    }))

    perg4 = Pergunta({})
    resolve(projeto(base, "so-opencode"), perg4, runtimes=["opencode"], etapas=["maquina"])
    conferir("sem claude, a pergunta de módulos traz o custo e o release, sem o rodapé",
             chaves_por_chamada(perg4) == [["modulos"]]
             and perg4.chamadas[0][0]["opcoes"] == ["custo", "release"])

    # projeto vazio escolhendo claude: custo e rodapé entram na pergunta de módulos
    perg_claude = Pergunta({"runtimes": ["claude"]})
    resolve(projeto(base, "vazio-claude"), perg_claude, etapas=["maquina"])
    mods_claude = next((i for c in perg_claude.chamadas for i in c if i["chave"] == "modulos"), {})
    passos_claude = [i.get("passo") for c in perg_claude.chamadas for i in c]
    conferir("projeto vazio + claude: custo e rodapé são perguntados",
             mods_claude.get("opcoes") == ["custo", "rodape", "release"]
             and passos_claude == [(1, None), (2, 2)])

    # projeto vazio escolhendo opencode: só o release, e sem buraco na numeração
    perg_oc = Pergunta({"runtimes": ["opencode"]})
    resolve(projeto(base, "vazio-opencode"), perg_oc, etapas=["maquina"])
    mods_oc = next((i for c in perg_oc.chamadas for i in c if i["chave"] == "modulos"), {})
    passos_oc = [i.get("passo") for c in perg_oc.chamadas for i in c]
    conferir("projeto vazio + opencode: a pergunta de módulos traz o custo e o release",
             mods_oc.get("opcoes") == ["custo", "release"] and passos_oc == [(1, None), (2, 2)])

    # projeto com .claude que escolhe só opencode também não vê custo nem rodapé
    p_oc = projeto(base, "claude-vira-opencode")
    toca(p_oc, ".claude/")
    perg_oc2 = Pergunta({"runtimes": ["opencode"]})
    resolve(p_oc, perg_oc2, etapas=["maquina"])
    mods_oc2 = next((i for c in perg_oc2.chamadas for i in c if i["chave"] == "modulos"), {})
    conferir("projeto com .claude + opencode: o rodapé sai da pergunta",
             mods_oc2.get("opcoes") == ["custo", "release"])

    # o projeto so com OpenCode tem .claude/ (a trava e o settings.json, de sinal runtime) e nao usa o Claude;
    # o que usa o Claude Code continua detectado, com ou sem marca do kit
    p_so_oc = projeto(base, "so-opencode-instalado")
    toca(p_so_oc, ".claude/settings.json", ".claude/hooks/safety-net.sh", ".claude/hooks/safety-net.log",
         ".claude/hooks/__pycache__/trava-pleno.cpython-312.pyc", ".opencode/")
    conferir("so OpenCode: .claude/ de sinal runtime, com os artefatos dele, nao conta como Claude",
             R.detectados(p_so_oc, manifesto) == ["opencode"])
    perg_so = Pergunta({"runtimes": ["opencode"]})
    resolve(p_so_oc, perg_so, etapas=["maquina"])
    conferir("so OpenCode: a pergunta de runtimes traz so o opencode como padrao",
             bool(perg_so.chamadas) and perg_so.chamadas[0][0]["padrao"] == ["opencode"])
    p_time = projeto(base, "clone-do-time")
    toca(p_time, ".claude/settings.json", ".claude/commands/deploy.md")
    conferir("clone do time (settings.json e commands/ versionados, sem marca do kit): e Claude",
             R.detectados(p_time, manifesto) == ["claude"])
    p_cl_rt = projeto(base, "claude-com-runtime")
    toca(p_cl_rt, ".claude/settings.json", ".claude/hooks/safety-net.sh", ".claude/agents/pleno.md")
    conferir("projeto que ja usa o Claude Code: continua detectado, pela instancia de sinal claude",
             R.detectados(p_cl_rt, manifesto) == ["claude"])
    p_cl_pc = projeto(base, "claude-pela-peca")
    toca(p_cl_pc, ".claude/skills/spec/SKILL.md", ".opencode/")
    conferir("claude e opencode no projeto: os dois detectados", R.detectados(p_cl_pc, manifesto) == ["claude", "opencode"])
    p_md = projeto(base, "claude-md")
    toca(p_md, "CLAUDE.md", ".claude/settings.json", ".opencode/")
    conferir("o CLAUDE.md da raiz marca o Claude", R.detectados(p_md, manifesto) == ["claude", "opencode"])
    p_ag = projeto(base, "agents-md")
    toca(p_ag, "AGENTS.md", ".claude/settings.json", ".opencode/")
    conferir("o AGENTS.md nao marca o Claude", R.detectados(p_ag, manifesto) == ["opencode"])

    perg5 = Pergunta({})
    resolve(projeto(base, "sem-deteccao"), perg5, etapas=["maquina"])
    conferir("runtimes sem detecção não tem padrão", perg5.chamadas[0][0]["padrao"] is None)

    # --- modelos: flag, kit.json, terminal e padrão, pela mesma ordem das outras chaves ---
    os.environ["PRUMO_OPENCODE"] = os.path.join(base, "sem-opencode")  # não existe: sem lista
    pm = projeto(base, "modelos-flag",
                 kit_json={"modelos": {"claude": {"leve": "sonnet"},
                                       "opencode": {"pleno": "antigo/velho"}}})
    rm = resolve(pm, modelos={"claude": {"leve": "haiku"}})
    conferir("modelos: flag vence kit.json, e o resto do kit.json vale", confere_pares(rm, {
        "modelo.claude.leve": ("haiku", "flag"),
        "modelo.claude.principal": (None, "pendente"),
        "modelo.claude.pleno": (None, "pendente"),
        "modelo.opencode.pleno": ("antigo/velho", "kit.json"),
    }))
    conferir("modelos graváveis: só o que veio de flag, tty ou detecção",
             R.gravaveis(rm) == {"modelos": {"claude": {"leve": "haiku"}}})

    pp = projeto(base, "modelos-padrao")
    rp = resolve(pp, runtimes=["claude"], etapas=["maquina"])
    conferir("modelos: o padrão do Claude aplica com runtimes resolvidos; a sessão não tem padrão",
             confere_pares(rp, {"modelo.claude.leve": ("haiku", "padrao"),
                                "modelo.claude.pleno": ("sonnet", "padrao"),
                                "modelo.claude.principal": (None, "pendente")}))
    conferir("modelos: o padrão aplicado nunca vai ao kit.json", R.gravaveis(rp) == {"runtimes": ["claude"]})

    pt = projeto(base, "modelos-terminal")
    perg_t = Pergunta({"runtimes": ["claude"], "modelo.claude.leve": "haiku"})
    rt = resolve(pt, perg_t, etapas=["ignorar", "maquina", "modelos", "trava"])
    conferir("modelos: o terminal responde o que falta, e o resto fica com o padrão",
             confere_pares(rt, {"modelo.claude.leve": ("haiku", "tty"),
                                "modelo.claude.pleno": ("sonnet", "padrao"),
                                "modelo.claude.principal": (None, "pendente")}))
    conferir("modelos: os itens de modelo vão na segunda chamada, depois dos módulos",
             chaves_por_chamada(perg_t) == [["runtimes"],
                                            ["modulos", "modelo.claude.principal",
                                             "modelo.claude.pleno", "modelo.claude.leve"]])
    it = perg_t.chamadas[1][1]
    conferir("o item de modelo é do tipo modelo, com runtime, lista de opções e consentimento",
             it["tipo"] == "modelo" and it["runtime"] == "claude"
             and it["dica"] == "haiku/sonnet/opus/fable"
             and it["validas"] == "haiku, sonnet, opus, fable, um id claude-... ou o nome no seu provedor"
             and it["consentimento"] is True and it["papel"] == "principal"
             and it["opcoes"] == ["haiku", "sonnet", "opus", "fable"]
             and it["dicas"] == {"haiku": "leve", "sonnet": "médio", "opus": "forte", "fable": "depende do plano; sem ele, o kit usa o opus"})

    pi = projeto(base, "modelo-invalido")
    perg_i = Pergunta({"modelo.claude.leve": "opusplan"})  # só vale na sessão principal
    ri = resolve(pi, perg_i, etapas=["modelos"], runtimes=["claude"])
    conferir("valor de terminal que não valida para o papel vira pendente e recebe o padrão",
             confere_pares(ri, {"modelo.claude.leve": ("haiku", "padrao")}))

    falso = os.path.join(base, "opencode-falso")
    with open(falso, "w") as f:
        f.write("#!/bin/sh\nprintf 'google/gemini-x\\ngoogle/gemini-mini\\n'\n")
    os.chmod(falso, 0o755)
    os.environ["PRUMO_OPENCODE"] = falso
    po = projeto(base, "modelos-opencode")
    perg_o = Pergunta({"modelo.opencode.principal": "google/gemini-x"})
    ro = resolve(po, perg_o, etapas=["modelos"], runtimes=["opencode"])
    conferir("modelos do opencode: o id da lista vale, e sem padrão fica pendente",
             confere_pares(ro, {"modelo.opencode.principal": ("google/gemini-x", "tty"),
                                "modelo.opencode.leve": (None, "pendente"),
                                "modelo.opencode.pleno": (None, "pendente")}))
    itens_o = [i for c in perg_o.chamadas for i in c if i["tipo"] == "modelo"]
    conferir("o item do opencode carrega a lista desta máquina e diz quantos existem",
             itens_o and itens_o[0]["lista"] == ["google/gemini-mini", "google/gemini-x"]
             and "2 nesta máquina" in itens_o[0]["validas"])

    pe = projeto(base, "modelos-escada")
    perg_e = Pergunta({"modelo.%s.%s" % (r, p): v for r, v in (("claude", "opus"), ("opencode", "google/gemini-x"))
                       for p in ("principal", "leve", "pleno")})
    re_ = resolve(pe, perg_e, etapas=["modelos"], runtimes=["claude", "opencode"])
    itens_e = [i for c in perg_e.chamadas for i in c if i["tipo"] == "modelo"]
    conferir("escada: os dois assistentes perguntam do forte ao leve, cada tela diz o degrau e conta nessa ordem",
             [(i["runtime"], i["papel"], i["titulo"], perguntas.CURTOS[i["chave"]], i["passo"][0]) for i in itens_e]
             == [("claude", "principal", "Qual é o modelo forte no Claude Code?", "Claude, forte", 1),
                 ("claude", "pleno", "Qual é o modelo médio no Claude Code?", "Claude, médio", 2),
                 ("claude", "leve", "Qual é o modelo leve no Claude Code?", "Claude, leve", 3),
                 ("opencode", "pleno", "Qual é o modelo forte no OpenCode?", "OpenCode, forte", 4),
                 ("opencode", "principal", "Qual é o modelo médio no OpenCode?", "OpenCode, médio", 5),
                 ("opencode", "leve", "Qual é o modelo leve no OpenCode?", "OpenCode, leve", 6)])
    conferir("escada: o que vai ao kit.json segue a ordem dos papéis, como antes",
             [(r, list(por)) for r, por in R.gravaveis(re_)["modelos"].items()]
             == [("claude", ["principal", "leve", "pleno"]), ("opencode", ["principal", "leve", "pleno"])])

    os.environ["PRUMO_OPENCODE"] = os.path.join(base, "sem-opencode")
    pn = projeto(base, "modelos-sem-opencode")
    perg_n = Pergunta({})
    rn = resolve(pn, perg_n, etapas=["modelos"], runtimes=["opencode"])
    conferir("sem lista do opencode, as perguntas de opencode não saem e ficam pendentes",
             confere_pares(rn, {"modelo.opencode.principal": (None, "pendente"),
                                "modelo.opencode.leve": (None, "pendente")})
             and perg_n.chamadas == [])

    pr = projeto(base, "modelos-reabrir",
                 kit_json={"modelos": {"claude": {"leve": "sonnet"}}})
    perg_r = Pergunta({})
    rr = resolve(pr, perg_r, reconfigurar=True, etapas=["modelos"], runtimes=["claude"])
    conferir("reabrir modelos: o gravado é perguntado como padrão e fica com ele sem resposta",
             any(i["chave"] == "modelo.claude.leve" and i.get("padrao") == "sonnet"
                 for c in perg_r.chamadas for i in c)
             and confere_pares(rr, {"modelo.claude.leve": ("sonnet", "kit.json")}))

    # --- chamado pelo atualizar, o instalar não imprime a frase de passagem para o agente ---
    p_pa = projeto(base, "pelo-atualizar", git=True)
    toca(p_pa, ".claude/skills/prumo/SKILL.md")
    com = cli(kit, "--projeto", p_pa, "--runtimes", "claude", "--sem-perguntas", "--etapa", "ignorar")
    sem = cli(kit, "--projeto", p_pa, "--runtimes", "claude", "--sem-perguntas", "--etapa", "ignorar",
              "--pelo-atualizar")
    conferir("--pelo-atualizar cala a frase do agente, e o resto da saída fica",
             com.returncode == 0 and sem.returncode == 0 and "nesta pasta e cole:" in com.stdout
             and "cole no agente" not in sem.stdout and "nesta pasta e cole:" not in sem.stdout
             and "nesta pasta e cole:" in com.stdout and "O agente termina lendo o seu projeto" in sem.stdout)
    conferir("--pelo-atualizar não aparece no --help: é do atualizar, não de quem instala",
             "--pelo-atualizar" not in cli(kit, "--help").stdout)

    # --- OpenCode 2.x na máquina: o instalar avisa, como o atualizar, e o código de saída não muda ---
    com_v2 = cli(kit, "--projeto", projeto(base, "opencode-2", git=True), "--runtimes", "claude,opencode",
                 "--sem-perguntas", env=opencode_falso(base, "2.3.0"))
    com_v1 = cli(kit, "--projeto", projeto(base, "opencode-1", git=True), "--runtimes", "claude,opencode",
                 "--sem-perguntas", env=opencode_falso(base, "1.19.5"))
    sem_oc = cli(kit, "--projeto", projeto(base, "opencode-2-sem-runtime", git=True), "--runtimes", "claude",
                 "--sem-perguntas", env=opencode_falso(base, "2.3.0"))
    conferir("instalar com OpenCode 2.x na máquina avisa como o atualizar, e o código de saída é o de sem aviso",
             "OpenCode 2.3.0: o prumo é feito" in com_v2.stdout and com_v2.returncode == com_v1.returncode)
    conferir("instalar com OpenCode 1.x na máquina: calado", "OpenCode 1.19.5:" not in com_v1.stdout)
    conferir("instalar sem o OpenCode nos runtimes: calado, mesmo com a 2.x na máquina",
             "OpenCode 2.3.0:" not in sem_oc.stdout)

    # --- OpenCode 2.x no terminal: o aviso sai no resumo da tela, como os avisos de modelo ---
    tela_v2 = cli_tela(kit, "--projeto", projeto(base, "opencode-2-tela", git=True), "--runtimes", "claude,opencode",
                       "--sem-perguntas", env=opencode_falso(base, "2.3.0"))
    conferir("instalar no terminal com OpenCode 2.x: o aviso sai no resumo da tela",
             tela_v2[0] == 0 and "OpenCode 2.3.0: o prumo é feito" in tela_v2[1])

    # --- o resumo não promete custo e rodapé sem o Claude ---
    p_oc = projeto(base, "resumo-so-opencode", git=True)
    r = cli(kit, "--projeto", p_oc, "--runtimes", "opencode", "--simular")
    conferir("sem o Claude nos runtimes, o resumo mostra o custo e — no rodapé",
             r.returncode == 0 and "custo sim · rodapé —" in r.stdout)
    r = cli(kit, "--projeto", p_oc, "--etapa", "ignorar", "--simular")
    conferir("sem runtimes, custo e rodapé ficam pendentes no resumo",
             r.returncode == 0 and "custo pendente · rodapé pendente" in r.stdout)

    # --- --reconfigurar --etapa modelos, sem --runtimes: valem os runtimes gravados ---
    pmr = projeto(base, "reconf-modelos", git=True,
                  kit_json={"runtimes": ["claude"],
                            "modelos": {"claude": {"principal": "opus", "leve": "haiku", "pleno": "sonnet"}}})
    perg_mr = Pergunta({})
    resolve(pmr, perg_mr, reconfigurar=True, etapas=["modelos"])
    pedidas = [i for c in perg_mr.chamadas for i in c]
    conferir("reconfigurar só os modelos: as três perguntas saem, com o gravado como padrão",
             [i["chave"] for i in pedidas] == ["modelo.claude.principal", "modelo.claude.pleno", "modelo.claude.leve"]
             and [i.get("padrao") for i in pedidas] == ["opus", "sonnet", "haiku"])
    conferir("reconfigurar só os modelos: a numeração começa em 1 e não salta",
             [i.get("passo") for i in pedidas] == [(1, 3), (2, 3), (3, 3)])
    perg_mi = Pergunta({})
    resolve(pmr, perg_mi, reconfigurar=True, etapas=["modelos", "ignorar"])
    passos = [i.get("passo") for c in perg_mi.chamadas for i in c if i["tipo"] != "destinos"]  # o destinos não tem passo
    conferir("reconfigurar só os modelos: a pergunta do ambiente não sai",
             all(i["tipo"] != "destinos" for c in perg_mr.chamadas for i in c))
    conferir("modelos e ignorar: a pergunta do ambiente sai uma vez, depois do versionar e do ignorar, sem gravado",
             [i["chave"] for c in perg_mi.chamadas for i in c][-3:] == ["versionar", "ignorar", "destinos"]
             and [i["padrao"] for c in perg_mi.chamadas for i in c if i["tipo"] == "destinos"] == [None])
    pdg = projeto(base, "reconf-destinos", git=True,
                  kit_json={"git": {"destinos": D.ATALHOS["maquina"], "fora": [], "mensagem": "neutra"}})
    perg_dg = Pergunta({})
    resolve(pdg, perg_dg, reconfigurar=True, etapas=["ignorar"])
    conferir("reconfigurar com git.destinos gravado: o item do ambiente traz o gravado como padrão",
             [i["padrao"] for c in perg_dg.chamadas for i in c if i["tipo"] == "destinos"] == [D.ATALHOS["maquina"]])
    conferir("modelos e ignorar: a numeração vai de 1 ao total, sem buraco",
             len(passos) == 5 and [p[0] for p in passos] == [1, 2, 3, 4, 5] and {p[1] for p in passos} == {5})

    # --- sem resposta, sem sinal: padrão só no que tem padrão ---
    p6 = projeto(base, "padrao")
    r6 = resolve(p6)
    conferir("sem resposta e sem sinal: custo fica padrão, o resto pendente", confere_pares(r6, {
        "runtimes": (None, "pendente"),
        "opcionais.custo": (True, "padrao"),
        "opcionais.release": (None, "pendente"),
        "ignorar": (None, "pendente"),
        "trava": (None, "pendente"),
        "anterior": (None, "padrao"),
        "opcionais.navegador": (None, "pendente"),
    }))
    conferir("release sem sinal fica pendente", confere_pares(r6, {"opcionais.release": (None, "pendente")}))
    conferir("gravaveis só leva flag, tty e deteccao; o padrão fica de fora", R.gravaveis(r6) == {})

    # --- --recomendado: o caminho do Enter, sem perguntas, como flag ---
    tudo = ["ignorar", "maquina", "modelos", "trava"]
    prec = projeto(base, "recomendado", git=True)
    rr = resolve(prec, recomendado=True, etapas=tudo, runtimes=["claude"])
    conferir("--recomendado: extras padrão, os três papéis do Claude e o git do dono, como flag",
             confere_pares(rr, {"opcionais.custo": (True, "flag"), "opcionais.rodape": (True, "flag"),
                                "opcionais.release": (False, "flag"),
                                "modelo.claude.principal": ("opus", "flag"),
                                "modelo.claude.pleno": ("sonnet", "flag"), "modelo.claude.leve": ("haiku", "flag"),
                                "ignorar": ("maquina", "flag"), "versionar": ("spec", "flag"),
                                "trava": (True, "flag")}))
    psem = projeto(base, "recomendado-sem-git")
    rs = resolve(psem, recomendado=True, etapas=tudo, runtimes=["opencode"])
    conferir("--recomendado: sem git na raiz, o git fica pendente; sem o Claude, o custo sim e nem rodapé, nem modelo",
             confere_pares(rs, {"ignorar": (None, "pendente"), "versionar": (None, "pendente"),
                                "trava": (None, "pendente"), "modelo.opencode.principal": (None, "pendente"),
                                "opcionais.release": (False, "flag"), "opcionais.custo": (True, "flag")})
             and pares(rs)["opcionais.rodape"][1] != "flag")

    # --- no terminal, a pergunta de agentes marca o que está instalado nesta máquina ---
    bin_falso = os.path.join(base, "bin-falso")
    os.makedirs(bin_falso)
    claude_falso = os.path.join(bin_falso, "claude-falso")
    with open(claude_falso, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\nexit 0\n")
    os.chmod(claude_falso, 0o755)
    pdet = projeto(base, "deteccao")
    antigo = dict(os.environ)
    os.environ.pop("PRUMO_SEM_DETECCAO", None)
    os.environ["PRUMO_CLAUDE"] = claude_falso
    os.environ["PRUMO_OPENCODE"] = os.path.join(base, "sem-opencode")
    try:
        perg_tela, perg_linha = Pergunta(), Pergunta()
        resolve(pdet, perg_tela, etapas=["maquina"], tela=True)
        resolve(pdet, perg_linha, etapas=["maquina"])
    finally:
        os.environ.clear()
        os.environ.update(antigo)
    no_tela, na_linha = perg_tela.chamadas[0][0], perg_linha.chamadas[0][0]
    conferir("terminal: o agente instalado nesta máquina vem marcado, com a dica de onde veio",
             no_tela["chave"] == "runtimes" and no_tela["padrao"] == ["claude"]
             and no_tela["dicas"]["claude"] == "encontrado nesta máquina" and no_tela["dicas"]["opencode"] == "")
    conferir("modo linha: o padrão continua o das pastas do projeto, sem olhar a máquina",
             na_linha["chave"] == "runtimes" and na_linha["padrao"] is None)

    # --- release segue o sinal ---
    pc = projeto(base, "commitlint")
    toca(pc, "commitlint.config.js")
    conferir("release segue o sinal: config do commitlint",
             confere_pares(resolve(pc, etapas=["maquina"]), {"opcionais.release": (True, "sinal")}))
    pt = projeto(base, "tag", git=True)
    sh_git(pt, "commit", "-q", "--allow-empty", "-m", "inicio")
    sh_git(pt, "tag", "v1.0.0")
    conferir("release segue o sinal: tag v* no git",
             confere_pares(resolve(pt, etapas=["maquina"]), {"opcionais.release": (True, "sinal")}))

    # --- ignorar e trava só perguntam na raiz de um repositório, sem hook que atropele ---
    pn = projeto(base, "sem-git")
    pg = Pergunta({"ignorar": "time"})
    resolve(pn, pg, etapas=["ignorar"])
    conferir("ignorar fora de um repositório git não pergunta", pg.chamadas == [])

    pgit = projeto(base, "repo", git=True)
    psub = os.path.join(pgit, "sub")
    os.makedirs(psub)
    pgs = Pergunta({"ignorar": "time"})
    resolve(psub, pgs, etapas=["ignorar"])
    conferir("ignorar numa subpasta de repositório, fora da raiz, não pergunta", pgs.chamadas == [])

    ph = projeto(base, "hook", git=True)
    toca(ph, ".git/hooks/pre-commit")
    ph_p = Pergunta({"trava": True})
    resolve(ph, ph_p, etapas=["trava"])
    conferir("trava com hook próprio em .git/hooks não pergunta", ph_p.chamadas == [])

    pp = projeto(base, "hookspath", git=True)
    sh_git(pp, "config", "core.hooksPath", "outra/pasta")
    pp_p = Pergunta({"trava": True})
    resolve(pp, pp_p, etapas=["trava"])
    conferir("trava com core.hooksPath de outro valor não pergunta", pp_p.chamadas == [])

    # --- ambiente anterior ---
    pa = projeto(base, "ambiente-anterior")
    toca(pa, "CLAUDE.md", ".mcp.json")
    ra = resolve(pa)
    conferir("ambiente anterior sem kit.json vira anterior com a lista, origem deteccao",
             confere_pares(ra, {"anterior": (["CLAUDE.md", ".mcp.json"], "deteccao")})
             and R.gravaveis(ra) == {"anterior": ["CLAUDE.md", ".mcp.json"]})

    pk = projeto(base, "kit-sem-anterior", kit_json={"runtimes": ["claude"]})
    toca(pk, "CLAUDE.md")
    conferir("kit.json sem a chave anterior não detecta",
             confere_pares(resolve(pk), {"anterior": (None, "padrao")}))

    pka = projeto(base, "kit-anterior", kit_json={"anterior": ["AGENTS.md"]})
    toca(pka, "CLAUDE.md")
    conferir("anterior do kit.json vale", confere_pares(resolve(pka), {"anterior": (["AGENTS.md"], "kit.json")}))

    rr = resolve(pa, anterior="resolvido")
    conferir("--anterior resolvido dá resolvido pela flag e grava resolvido",
             confere_pares(rr, {"anterior": ("resolvido", "flag")})
             and R.gravaveis(rr) == {"anterior": "resolvido"})

    # --- cada flag do main chega ao que ele faz: a rodada com a flag e a sem ela diferem no que se vê ---
    ARV = os.path.join("spec", "_fontes", "kit.json")
    base_args = ("--runtimes", "claude", "--etapa", "ignorar")

    # --sem-perguntas: num terminal, sem a flag o instalar pergunta; com ela, instala sem uma pergunta
    p_sp0 = projeto(base, "flag-perguntas-sem", git=True)
    sem_flag = cli_pty(kit, "--projeto", p_sp0, *base_args)
    conferir("sem --sem-perguntas, num terminal, o instalar pergunta", sem_flag[3] and PERGUNTA.decode() in sem_flag[2])
    p_sp1 = projeto(base, "flag-perguntas-com", git=True)
    com_flag = cli_pty(kit, "--projeto", p_sp1, *base_args, "--sem-perguntas")
    conferir("--sem-perguntas, mesmo num terminal, instala sem pergunta e grava o kit.json",
             com_flag[0] == 0 and not com_flag[3] and PERGUNTA.decode() not in com_flag[2]
             and "Instalado" in com_flag[1] and os.path.isfile(os.path.join(p_sp1, ARV)))

    # --recomendado: num terminal, sem a flag o instalar pergunta; com ela, instala o recomendado
    p_rc0 = projeto(base, "flag-recomendado-sem", git=True)
    rc_sem = cli_pty(kit, "--projeto", p_rc0, "--runtimes", "claude")
    conferir("sem --recomendado, num terminal, o instalar pergunta", rc_sem[3] and PERGUNTA.decode() in rc_sem[2])
    p_rc1 = projeto(base, "flag-recomendado-com", git=True)
    rc_com = cli_pty(kit, "--projeto", p_rc1, "--runtimes", "claude", "--recomendado")
    conferir("--recomendado instala o recomendado, sem pergunta, e o resumo imprime os valores",
             rc_com[0] == 0 and not rc_com[3] and PERGUNTA.decode() not in rc_com[2]
             and "modelos   claude: principal=opus pleno=sonnet leve=haiku" in rc_com[1]
             and "ignorar maquina · versionar spec · trava sim" in rc_com[1])
    p_rc2 = projeto(base, "flag-recomendado-sem-agente")
    r = cli(kit, "--projeto", p_rc2, "--recomendado")
    conferir("--recomendado sem agente achado sai 2 e diz que foi o --recomendado que não achou",
             r.returncode == 2 and "o --recomendado não achou agente" in r.stderr)

    # --simular: não escreve nada, não pergunta, e a rodada sem a flag escreve
    p_si = projeto(base, "flag-simular", git=True)
    antes_si = foto(p_si)
    r = cli(kit, "--projeto", p_si, *base_args, "--ignorar", "maquina", "--simular")
    conferir("--simular sai 0, marca a simulação, lista o plano e não grava nada",
             r.returncode == 0 and "simulação: nada é escrito" in r.stdout and "Plano" in r.stdout
             and "Instalando" not in r.stdout and foto(p_si) == antes_si)
    r = cli(kit, "--projeto", p_si, *base_args, "--ignorar", "maquina")
    conferir("a mesma rodada sem --simular grava o kit.json",
             r.returncode == 0 and "Instalando" in r.stdout and foto(p_si) != antes_si)
    p_si2 = projeto(base, "flag-simular-terminal", git=True)
    sim_tty = cli_pty(kit, "--projeto", p_si2, "--simular")
    conferir("--simular num terminal não pergunta: sem runtimes, diz que o --simular não pergunta",
             sim_tty[0] == 2 and not sim_tty[3] and PERGUNTA.decode() not in sim_tty[2]
             and "o --simular não pergunta, e a etapa maquina precisa dos runtimes" in sim_tty[2])

    # --reconfigurar: num terminal, reabre a escolha gravada; sem a flag ela não volta a ser perguntada
    gravado = {"runtimes": ["claude"], "opcionais": {"custo": True, "rodape": False},
               "git": {"ignorar": "time", "versionar": "docs", "trava": True}}
    p_rf0 = projeto(base, "flag-reconfigurar-sem", git=True, kit_json=gravado)
    rf_sem = cli_pty(kit, "--projeto", p_rf0, "--etapa", "ignorar")
    conferir("sem --reconfigurar, a escolha gravada não é perguntada: a primeira pergunta é a de seguir",
             rf_sem[3] and "Seguir com a instalação?" in rf_sem[2] and "O que vai ao git?" not in rf_sem[2])
    p_rf1 = projeto(base, "flag-reconfigurar-com", git=True, kit_json=gravado)
    rf_com = cli_pty(kit, "--projeto", p_rf1, "--etapa", "ignorar", "--reconfigurar")
    conferir("--reconfigurar reabre a escolha gravada: a primeira pergunta é a do ambiente, com os três atalhos "
             "e o gravado legado como Personalizado",
             rf_com[3] and "Onde fica o ambiente de IA deste projeto?" in rf_com[2]
             and "O que vai ao git?" not in rf_com[2]
             and all(t in rf_com[2] for t in ("Tudo junto com o projeto", "A spec junto, o resto só nesta máquina",
                                              "Tudo só nesta máquina", "Personalizado: ")))

    # --- cli_pty com o terminal fechado ---
    kit_recusa = os.path.join(base, "kit-recusa")
    os.makedirs(kit_recusa)
    with open(os.path.join(kit_recusa, "instalar.py"), "w", encoding="utf-8") as f:
        f.write("import os, time\n"
                "os.write(2, b\"recusa\\n\"); os.close(0); os.close(2); time.sleep(0.3); os._exit(2)\n")
    rec = cli_pty(kit_recusa)
    conferir("cli_pty: quem fecha o terminal e demora a sair não é morto, e o código é o dele",
             rec[0] == 2 and not rec[3] and "recusa" in rec[2])

    lido_real = os.read

    def leitura_vazia(fd, n):
        try:
            return lido_real(fd, n)
        except OSError:
            return b""

    class Estouro(BaseException):  # não é OSError: o ler() do cli_pty engoliria um TimeoutError
        pass

    def estouro(*_):
        raise Estouro()

    antigo = signal.signal(signal.SIGALRM, estouro)
    os.read = leitura_vazia
    signal.alarm(8)
    try:
        vazio = cli_pty(kit_recusa)
        ok_vazio = vazio[0] == 2 and not vazio[3] and "recusa" in vazio[2]
    except Estouro:
        ok_vazio = False
    finally:
        signal.alarm(0)
        os.read = lido_real
        signal.signal(signal.SIGALRM, antigo)
    conferir("cli_pty: a leitura vazia do macOS, com o terminal fechado, não prende o teste", ok_vazio)

    # as flags de valor chegam ao kit.json: ignorar, versionar, trava, modelo e anterior
    p_fv = projeto(base, "flag-valores", git=True)
    toca(p_fv, "CLAUDE.md")
    r = cli(kit, "--projeto", p_fv, "--runtimes", "claude", "--etapa", "ignorar", "--etapa", "trava",
            "--etapa", "modelos", "--ignorar", "time", "--versionar", "docs", "--trava", "nao",
            "--modelo", "claude:leve=sonnet", "--anterior", "resolvido", "--sem-perguntas")
    with open(os.path.join(p_fv, ARV), encoding="utf-8") as f:
        kj = json.load(f)
    conferir("--ignorar, --versionar, --trava, --modelo e --anterior chegam ao kit.json",
             r.returncode == 0 and kj.get("git") == {"ignorar": "time", "versionar": "docs", "trava": False}
             and kj.get("modelos") == {"claude": {"leve": "sonnet"}} and kj.get("anterior") == "resolvido")

    # a pasta que não existe é dita antes das opções: a lista de modelos do OpenCode sai dela
    r = cli(kit, "--projeto", os.path.join(base, "nao-existe"), "--runtimes", "opencode",
            "--modelo", "opencode:leve=google/x", "--sem-perguntas")
    conferir("--projeto sem pasta diz a pasta, e não culpa o OpenCode",
             r.returncode == 1 and "nao-existe não existe" in r.stdout + r.stderr and "lista modelos" not in r.stdout + r.stderr)

    # --- o ambiente por grupo: --ambiente e --destino (T-2110, AC-2104) ---
    from instalador import destinos as DD  # o do kit falso

    def ler_kj(p):
        with open(os.path.join(p, ARV), encoding="utf-8") as f:
            return json.load(f)

    def ambiente(p, *flags):
        return cli(kit, "--projeto", p, "--etapa", "ignorar", "--sem-perguntas", *flags)

    grupos = DD.GRUPOS_PADRAO
    ajuda = cli(kit, "--help")
    conferir("o --help lista --ambiente e --destino",
             ajuda.returncode == 0 and "--ambiente {junto,spec,maquina,aparte}" in ajuda.stdout
             and "--destino ITEM=projeto|maquina|aparte" in ajuda.stdout)

    # --ambiente maquina grava destinos, fora e mensagem neutra, e apaga ignorar e versionar legados
    p_am = projeto(base, "ambiente-maquina", git=True,
                   kit_json={"git": {"ignorar": "time", "versionar": "docs", "trava": True}})
    r = ambiente(p_am, "--ambiente", "maquina")
    gm = ler_kj(p_am).get("git", {})
    conferir("--ambiente maquina grava git.destinos, git.fora e git.mensagem neutra e apaga ignorar e versionar",
             r.returncode == 0 and gm.get("destinos") == DD.ATALHOS["maquina"]
             and gm.get("fora") == DD.fora(DD.ATALHOS["maquina"], grupos) and gm.get("mensagem") == "neutra"
             and "ignorar" not in gm and "versionar" not in gm and gm.get("trava") is True
             and "liberar" not in gm and "versionar_apesar" not in gm and "somado" not in gm
             and "_somar" not in gm)
    with open(os.path.join(p_am, ".git", "info", "exclude"), encoding="utf-8") as f:
        exclude_am = f.read().splitlines()
    conferir("--ambiente maquina leva ao info/exclude as linhas do destinos.py (o git.py lê o valor.destinos)",
             all(c in exclude_am for c in DD.linhas_exclude(DD.ATALHOS["maquina"], grupos))
             and not os.path.exists(os.path.join(p_am, ".gitignore")))
    antes_bytes = open(os.path.join(p_am, ARV), "rb").read()
    ambiente(p_am, "--ambiente", "maquina")
    conferir("repetir o mesmo --ambiente não muda o kit.json",
             open(os.path.join(p_am, ARV), "rb").read() == antes_bytes)

    # --ambiente junto soma ao liberar e ao versionar_apesar, registra em git.somado e guarda a entrada do dev
    p_jt = projeto(base, "ambiente-junto", git=True,
                   kit_json={"git": {"liberar": ["CLAUDE.md"], "naoversionar": ["notas/"], "trava": True}})
    r = ambiente(p_jt, "--ambiente", "junto")
    gj = ler_kj(p_jt).get("git", {})
    lib, apesar = DD.liberar(DD.ATALHOS["junto"], grupos)
    conferir("--ambiente junto soma ao liberar os caminhos dos grupos e o docs/plans/ ao versionar_apesar",
             r.returncode == 0 and gj.get("liberar", [])[0] == "CLAUDE.md"
             and sorted(gj.get("liberar", [])) == sorted(set(lib) | {"CLAUDE.md"})
             and gj.get("liberar", []).count("CLAUDE.md") == 1
             and gj.get("versionar_apesar") == ["docs/plans/"] == apesar
             and "docs/" not in gj.get("liberar", []) and gj.get("naoversionar") == ["notas/"]
             and gj.get("fora") == [] and gj.get("mensagem") == "kit" and gj.get("destinos") == DD.ATALHOS["junto"])
    conferir("--ambiente junto registra em git.somado o que o kit pôs, e não a entrada que o dev já tinha",
             gj.get("somado") == {"liberar": [c for c in lib if c != "CLAUDE.md"], "versionar_apesar": ["docs/plans/"]})
    antes_bytes = open(os.path.join(p_jt, ARV), "rb").read()
    ambiente(p_jt, "--ambiente", "junto")
    conferir("repetir o --ambiente junto não muda o kit.json nem repete entrada",
             open(os.path.join(p_jt, ARV), "rb").read() == antes_bytes)

    # trocar tira só o que está em git.somado: a entrada igual do dev sobrevive
    r = ambiente(p_jt, "--ambiente", "maquina")
    gt = ler_kj(p_jt).get("git", {})
    conferir("trocar para outro ambiente tira só o git.somado: a entrada igual que o dev já tinha sobrevive",
             r.returncode == 0 and gt.get("liberar") == ["CLAUDE.md"] and "versionar_apesar" not in gt
             and "somado" not in gt and gt.get("naoversionar") == ["notas/"] and gt.get("mensagem") == "neutra"
             and gt.get("destinos") == DD.ATALHOS["maquina"] and gt.get("trava") is True)

    # --destino troca só aquele grupo sobre o atalho
    p_sp = projeto(base, "ambiente-spec", git=True)
    r = ambiente(p_sp, "--ambiente", "spec", "--destino", "planos=projeto")
    gs = ler_kj(p_sp).get("git", {})
    esperado = dict(DD.ATALHOS["spec"], planos="projeto")
    lib_s, apesar_s = DD.liberar(esperado, grupos)
    conferir("--destino planos=projeto com --ambiente spec troca só aquele grupo",
             r.returncode == 0 and gs.get("destinos") == esperado and gs.get("mensagem") == "kit"
             and gs.get("fora") == DD.fora(esperado, grupos) and "docs/plans/" not in gs.get("fora", [])
             and gs.get("liberar") == lib_s and gs.get("versionar_apesar") == apesar_s == ["docs/plans/"])
    r = ambiente(p_sp, "--destino", "agente=projeto")
    gs2 = ler_kj(p_sp).get("git", {})
    conferir("--destino sozinho troca o grupo sobre o git.destinos gravado e acerta o git.somado",
             r.returncode == 0 and gs2.get("destinos") == dict(esperado, agente="projeto")
             and ".claude/" in gs2.get("liberar", []) and ".claude/" in gs2["somado"]["liberar"]
             and ".claude/" not in gs2.get("fora", []))

    # --ignorar e --versionar depois de um --ambiente apagam destinos, fora e mensagem e o que o kit somou
    p_jl = projeto(base, "ambiente-depois-legado", git=True,
                   kit_json={"git": {"liberar": ["CLAUDE.md", "AGENTS.md"], "versionar_apesar": ["x/"]}})
    ambiente(p_jl, "--ambiente", "junto")
    r = ambiente(p_jl, "--ignorar", "maquina", "--versionar", "spec")
    gl = ler_kj(p_jl).get("git", {})
    conferir("--ignorar e --versionar depois de um --ambiente apagam destinos, fora, mensagem e o git.somado, "
             "e tiram só o que o kit somou",
             r.returncode == 0 and gl == {"liberar": ["CLAUDE.md", "AGENTS.md"], "versionar_apesar": ["x/"],
                                          "ignorar": "maquina", "versionar": "spec"})
    ambiente(p_jl, "--ambiente", "spec")
    r = ambiente(p_jl, "--ignorar", "time")
    conferir("só o --ignorar depois de um --ambiente também apaga destinos, fora, mensagem e o git.somado",
             r.returncode == 0 and ler_kj(p_jl).get("git") == {"liberar": ["CLAUDE.md", "AGENTS.md"],
                                                               "versionar_apesar": ["x/"], "ignorar": "time"})

    # --ignorar e --versionar sozinhos gravam o que gravam hoje, sem destinos, fora, mensagem nem somado
    p_lg = projeto(base, "ambiente-legado", git=True, kit_json={"git": {"liberar": ["CLAUDE.md"]}})
    r = ambiente(p_lg, "--ignorar", "maquina", "--versionar", "spec")
    conferir("--ignorar e --versionar sozinhos gravam só o par legado, e o liberar do dev não muda",
             r.returncode == 0 and ler_kj(p_lg).get("git") == {"liberar": ["CLAUDE.md"], "ignorar": "maquina",
                                                              "versionar": "spec"})

    # a flag recusada: a combinação do destinos.py, o grupo ou o destino desconhecido, o legado junto
    p_rc = projeto(base, "ambiente-recusado", git=True)
    r = ambiente(p_rc, "--ambiente", "maquina", "--destino", "planos=projeto")
    conferir("a combinação recusada sai 2 com a mensagem do destinos.py e não escreve nada",
             r.returncode == 2 and DD.RECUSADA in r.stderr + r.stdout
             and not os.path.exists(os.path.join(p_rc, ARV)))
    for nome, flags in (("grupo desconhecido", ("--ambiente", "spec", "--destino", "foo=projeto")),
                        ("destino desconhecido", ("--ambiente", "spec", "--destino", "planos=foo")),
                        ("par sem =", ("--ambiente", "spec", "--destino", "planos")),
                        ("--destino sem ambiente por grupo gravado", ("--destino", "planos=projeto")),
                        ("--ambiente com --ignorar", ("--ambiente", "spec", "--ignorar", "maquina")),
                        ("--destino com --versionar", ("--ambiente", "spec", "--destino", "agente=projeto",
                                                        "--versionar", "spec"))):
        r = ambiente(p_rc, *flags)
        conferir("%s: sai 2 e não escreve nada" % nome,
                 r.returncode == 2 and not os.path.exists(os.path.join(p_rc, ARV)))

    # --- o ambiente à parte: o instalar cria o sobreposto (T-2315, AC-2301, AC-2302, AC-2303, AC-2318) ---
    def com_home(nome, *flags):
        """Roda o instalar com um HOME só desta prova (o sobreposto mora no HOME): devolve (home, resultado)."""
        home = os.path.join(base, "homes", nome)
        os.makedirs(home, exist_ok=True)
        r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), *flags], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, env=dict(os.environ, HOME=home))
        return home, r

    def git_do(gitdir, *args_git):
        return subprocess.run(["git", "--git-dir", gitdir, *args_git], capture_output=True, text=True).stdout.strip()

    def pastas_git(p):
        return [r for r, ds, fs in os.walk(p) if ".git" in ds + fs and r != p]

    from instalador.ambiente.contrato import ContratoAmbiente as CA  # o do kit falso
    p_ap = projeto(base, "ambiente-aparte", git=True)
    home_ap, r = com_home("aparte", "--projeto", p_ap, "--etapa", "ignorar", "--sem-perguntas",
                          "--ambiente", "aparte")
    gitdir_ap = os.path.join(home_ap, ".prumo", "ambientes", CA.nome_do_sobreposto(p_ap))
    git_ap = ler_kj(p_ap).get("git", {})
    conferir("--ambiente aparte grava o git.destinos do atalho e cria o sobreposto em HOME/.prumo/ambientes",
             r.returncode == 0 and git_ap.get("destinos") == DD.ATALHOS["aparte"]
             and os.path.isfile(os.path.join(gitdir_ap, "HEAD"))
             and sh_git(p_ap, "config", "--local", "--get", "prumo.ambiente").stdout.strip() == gitdir_ap)
    conferir("o sobreposto nasce com um commit e sem remoto, e o projeto não tem .git novo nem arquivo por ele",
             git_do(gitdir_ap, "rev-list", "--count", "HEAD") == "1" and git_do(gitdir_ap, "remote") == ""
             and pastas_git(p_ap) == []
             and sh_git(p_ap, "status", "--short", "--untracked-files=all").stdout.strip() == "")
    conferir("o git.resumo do atalho 4 é o do D.resumo sem remoto, logo depois de git.destinos",
             git_ap.get("resumo") == DD.resumo(DD.ATALHOS["aparte"], grupos, None)
             and "sem remoto" in git_ap.get("resumo", "") and list(git_ap)[:2] == ["destinos", "resumo"])
    cabeca = git_do(gitdir_ap, "rev-parse", "HEAD")
    _, r = com_home("aparte", "--projeto", p_ap, "--etapa", "ignorar", "--sem-perguntas", "--ambiente", "aparte")
    conferir("reinstalar religa o sobreposto e não faz commit novo",
             r.returncode == 0 and git_do(gitdir_ap, "rev-parse", "HEAD") == cabeca
             and git_do(gitdir_ap, "rev-list", "--count", "HEAD") == "1")

    # o --simular, que o segundo passo lê, oferece levar o ambiente ao servidor enquanto não há um confirmado
    def simulado(nome, p):
        """(código, linhas do --simular em pipe, linhas do opcional)."""
        _, r = com_home(nome, "--projeto", p, "--runtimes", "claude", "--sem-perguntas", "--simular")
        linhas, opcional = r.stdout.splitlines(), []
        for n, linha in enumerate(linhas):
            if linha.startswith("  ○ opcional: "):
                opcional = [linha]
                for seguinte in linhas[n + 1:]:
                    if not seguinte.startswith("    "):
                        break
                    opcional.append(seguinte)
        return r.returncode, linhas, opcional

    p_nl = projeto(base, "ambiente-nao-ligado", git=True)
    _, r = com_home("nao-ligado", "--projeto", p_nl, "--runtimes", "claude", "--sem-perguntas", "--simular",
                    "--ambiente", "aparte")
    conferir("--simular antes de o ambiente existir não mostra o opcional, cujo comando seria recusado",
             r.returncode == 0 and "opcional:" not in r.stdout)

    codigo, sem_servidor, opcional = simulado("aparte", p_ap)
    conferir("--simular com o ambiente à parte sem servidor: a linha opcional, com o comando em linha própria",
             codigo == 0 and len(opcional) == 3
             and " ".join(x.strip() for x in opcional[:-1]) == (
                 "○ opcional: o ambiente de IA está só neste computador. Para ligá-lo ao GitHub, GitLab "
                 "ou outro servidor, veja os passos:")
             and opcional[-1].strip() == AMBIENTE_DO_KIT + " enviar")
    conferir("a linha opcional não passa de 80 colunas", opcional != [] and all(len(x) <= 80 for x in opcional))
    toca(gitdir_ap, CA.ARQ_REMOTO_CONFIRMADO)
    with open(os.path.join(gitdir_ap, CA.ARQ_REMOTO_CONFIRMADO), "w", encoding="utf-8") as f:
        f.write("servidor.exemplo\n")
    codigo, com_servidor, nada = simulado("aparte", p_ap)
    conferir("--simular com o servidor confirmado não traz a linha opcional", codigo == 0 and nada == [])
    conferir("o opcional não conta como pendência: fora dele, a saída é a mesma, até a última linha",
             any("pendência(s) para" in x for x in com_servidor)
             and [x for x in sem_servidor if x not in opcional] == com_servidor)
    os.remove(os.path.join(gitdir_ap, CA.ARQ_REMOTO_CONFIRMADO))

    # --destino planos=aparte vale: o grupo à parte chega ao git.destinos e ao sobreposto
    p_pa = projeto(base, "ambiente-planos-aparte", git=True)
    home_pa, r = com_home("planos-aparte", "--projeto", p_pa, "--etapa", "ignorar", "--sem-perguntas",
                          "--ambiente", "spec", "--destino", "planos=aparte")
    esperado_pa = dict(DD.ATALHOS["spec"], planos="aparte")
    gitdir_pa = os.path.join(home_pa, ".prumo", "ambientes", CA.nome_do_sobreposto(p_pa))
    git_pa = ler_kj(p_pa).get("git", {})
    conferir("--destino planos=aparte é aceito, grava o destino e cria o sobreposto, com o resumo sem remoto",
             r.returncode == 0 and git_pa.get("destinos") == esperado_pa and os.path.isfile(os.path.join(gitdir_pa, "HEAD"))
             and git_pa.get("resumo") == DD.resumo(esperado_pa, grupos, None))

    # fora de um repositório git o atalho 4 recusa com o motivo, e não escreve nada nem cria o sobreposto
    p_sg = projeto(base, "ambiente-aparte-sem-git")
    home_sg, r = com_home("sem-git", "--projeto", p_sg, "--etapa", "ignorar", "--sem-perguntas",
                          "--ambiente", "aparte")
    conferir("fora de um repositório git o atalho 4 recusa com o motivo e não escreve nada",
             r.returncode == 2 and "repositório git" in r.stderr and not os.path.exists(os.path.join(p_sg, ARV))
             and not os.path.exists(os.path.join(home_sg, ".prumo")))

    # os ambientes sem aparte não criam o sobreposto nem a ligação, e o legado não ganha resumo
    p_sa = projeto(base, "ambiente-sem-aparte", git=True)
    home_sa, r = com_home("sem-aparte", "--projeto", p_sa, "--etapa", "ignorar", "--sem-perguntas",
                          "--ambiente", "junto")
    git_sa = ler_kj(p_sa).get("git", {})
    codigo, _, nada = simulado("sem-aparte", p_sa)
    conferir("--simular sem grupo à parte não traz a linha opcional", codigo == 0 and nada == [])
    conferir("sem grupo à parte não há sobreposto nem prumo.ambiente, e o resumo é o rótulo do atalho",
             r.returncode == 0 and not os.path.exists(os.path.join(home_sa, ".prumo"))
             and sh_git(p_sa, "config", "--local", "--get", "prumo.ambiente").returncode != 0
             and git_sa.get("resumo") == DD.rotulo(DD.ATALHOS["junto"]) == DD.resumo(DD.ATALHOS["junto"], grupos, None))
    p_ls = projeto(base, "ambiente-legado-sem-resumo", git=True)
    home_ls, r = com_home("legado", "--projeto", p_ls, "--etapa", "ignorar", "--sem-perguntas",
                          "--ignorar", "maquina", "--versionar", "spec")
    conferir("o kit.json do par legado não ganha git.resumo e não cria o sobreposto",
             r.returncode == 0 and "resumo" not in ler_kj(p_ls).get("git", {})
             and not os.path.exists(os.path.join(home_ls, ".prumo")))

    # as respostas: o git.destinos gravado vira o padrão, e a flag legada o desfaz
    kj_dest = {"git": {"destinos": DD.ATALHOS["spec"], "fora": [], "mensagem": "neutra"}}
    p_rr = projeto(base, "resposta-destinos", git=True, kit_json=kj_dest)
    rr = resolve(p_rr)
    conferir("sem flag, o git.destinos do kit.json vira o valor, com origem kit.json, e não se regrava",
             confere_pares(rr, {"destinos": (DD.ATALHOS["spec"], "kit.json")}) and R.gravaveis(rr) == {})
    perg = Pergunta()
    resolve(p_rr, perg, etapas=["ignorar"])
    conferir("com git.destinos resolvido, as perguntas de ignorar e versionar não saem",
             not any(c in ("ignorar", "versionar") for ch in chaves_por_chamada(perg) for c in ch))
    rl = resolve(p_rr, ignorar="time")
    conferir("a flag legada não deixa o git.destinos do kit.json mandar: o valor sai sem destinos e grava o legado",
             "destinos" not in rl["valor"] and R.gravaveis(rl) == {"git": {"ignorar": "time"}})
    rf = resolve(p_rr, destinos=DD.ATALHOS["junto"])
    gf = R.gravaveis(rf)["git"]
    conferir("a flag de destinos vence o gravado, grava a escolha e não leva ignorar nem versionar",
             confere_pares(rf, {"destinos": (DD.ATALHOS["junto"], "flag")})
             and gf["destinos"] == DD.ATALHOS["junto"] and gf["mensagem"] == "kit"
             and "ignorar" not in gf and "versionar" not in gf)
    conferir("o git que a escolha por grupo grava leva o resumo de D.resumo sem remoto, junto de destinos",
             gf["resumo"] == DD.resumo(DD.ATALHOS["junto"], grupos, None)
             and list(gf)[:4] == ["destinos", "resumo", "fora", "mensagem"]
             and R.gravaveis(resolve(p_rr, destinos=DD.ATALHOS["aparte"]))["git"]["resumo"]
             == DD.resumo(DD.ATALHOS["aparte"], grupos, None))
    p_ri = projeto(base, "resposta-invalida", git=True,
                   kit_json={"git": {"destinos": {"spec": "maquina", "planos": "projeto", "agente": "maquina",
                                                  "instrucoes": "maquina"}}})
    conferir("o git.destinos gravado que o destinos.py recusa não vira valor",
             "destinos" not in resolve(p_ri)["valor"])


def main():
    base = tempfile.mkdtemp(prefix="instalar-cli-")
    try:
        provas(base)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    total = len(RESULTADOS)
    if FALHAS:
        print(f"FALHOU: {len(FALHAS)} de {total} provas")
        return 1
    print(f"tudo verde: {total} provas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
