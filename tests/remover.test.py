#!/usr/bin/env python3
"""Prova o remover.py: o que é do kit sai com backup, o que é do usuário fica, --simular não
escreve, a confirmação tem Enter valendo não, o --spec e o --memoria só entram com a flag, o
backup que falha aborta tudo e a segunda execução não tem nada a fazer.

O kit é um git de mentira (peças, instância, memória) e o projeto tem cópia igual, editada,
registrada em adaptadas, preenchida, pastas, ignore e a trava. A mutação (pular o backup) deixa o
teste vermelho.
"""
import hashlib
import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import re
import pty
import select
import shutil
import subprocess
import sys
import tarfile
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, AQUI)

from instalador import destinos as D  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

RESULTADOS = []
FALHAS = []
MANIFESTO = {
    "pecas": [
        {"origem": "pecas/um.txt", "destino": "spec/_fontes/um.txt", "sinal": "spec"},
        {"origem": "adapt.txt", "destino": "spec/_fontes/adapt.txt", "sinal": "spec"},
        {"origem": "mem.txt", "destino": "$MEM/mem.txt", "sinal": "claude"},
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
    ],
    "pastas": [{"destino": "spec/vazia", "sinal": "spec"}],
    "ignorar": {"time": ["docs/"], "escolha": ["spec/", ".claude"]},
    "opcionais": {},
}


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


def settings_preenchido():
    """O settings.json de quem usa o kit e pôs o dele: o do kit nos dois formatos de comando, e o do projeto."""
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
    achados = [h.get("command", "") for regras in cfg.get("hooks", {}).values() for r in regras
               for h in r.get("hooks", [])]
    return [c for c in achados + [cfg.get("statusLine", {}).get("command", "")] if c]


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


def git(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True)


def montar(base):
    """O kit de mentira e o projeto com o kit instalado e um pouco de edição do usuário."""
    home = os.path.join(base, "home")
    os.makedirs(home)
    os.environ["HOME"] = home
    escrever(os.path.join(base, "gitconfig"),
             "[user]\n\tname = Teste\n\temail = teste@example.com\n")
    os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(base, "gitconfig")
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"

    kit = os.path.join(base, "kit")
    os.makedirs(kit)
    git(kit, "init", "-q")
    shutil.copy(os.path.join(AQUI, "remover.py"), os.path.join(kit, "remover.py"))
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(kit, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(kit, "pecas", "scripts"), exist_ok=True)  # o instalador/ lê o segredos.py
    shutil.copy(os.path.join(AQUI, "pecas", "scripts", "segredos.py"),
                os.path.join(kit, "pecas", "scripts", "segredos.py"))
    escrever(os.path.join(kit, "pecas/um.txt"), "conteudo um\n")
    escrever(os.path.join(kit, "adapt.txt"), "original\n")
    escrever(os.path.join(kit, "mem.txt"), "conteudo mem\n")
    escrever(os.path.join(kit, "inst.txt"), "template\n")
    escrever(os.path.join(kit, "cheio.txt"), "template2\n")
    for nome, texto in PECAS_DO_SETTINGS.items():
        escrever(os.path.join(kit, "pecas", nome), texto)
    escrever(os.path.join(kit, "settings-kit.json"), json.dumps(SETTINGS_DO_KIT, indent=2) + "\n")
    shutil.copy(os.path.join(AQUI, "atualizar.py"), os.path.join(kit, "atualizar.py"))
    escrever(os.path.join(kit, "maquina.json"),
             __import__("json").dumps(MANIFESTO, indent=1, ensure_ascii=False))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "kit")

    proj = os.path.join(base, "proj")
    os.makedirs(proj)
    git(proj, "init", "-q")
    escrever(os.path.join(proj, "spec/_fontes/um.txt"), "conteudo um\n")
    escrever(os.path.join(proj, "spec/_fontes/adapt.txt"), "meu port\n")
    escrever(os.path.join(proj, "inst.txt"), "template\n")
    escrever(os.path.join(proj, "cheio.txt"), "preenchido\n")
    escrever(os.path.join(proj, "spec/produto.md"), "do usuario\n")
    os.makedirs(os.path.join(proj, "spec/vazia"))
    escrever(os.path.join(proj, ".gitignore"), "docs/\nspec/\nlinha-alheia\n")
    escrever(os.path.join(proj, ".git/info/exclude"), "spec/\n.claude\n")
    git(proj, "add", "-A")
    git(proj, "commit", "-q", "-m", "projeto")
    escrever(os.path.join(proj, "spec/_fontes/kit.json"),
             __import__("json").dumps({"adaptadas": {"spec/_fontes/adapt.txt":
                                        {"local": blob(os.path.join(proj, "spec/_fontes/adapt.txt")),
                                         "kit": blob(os.path.join(kit, "adapt.txt"))}}}, indent=1))
    git(proj, "config", "core.hooksPath", "spec/_fontes/hooks")

    mem = os.path.join(home, ".claude", "projects",
                      __import__("re").sub(r"[^A-Za-z0-9]", "-", proj), "memory")
    escrever(os.path.join(mem, "mem.txt"), "conteudo mem\n")
    return kit, proj, home


def rodar(kit, proj, *args):
    return subprocess.run([sys.executable, os.path.join(kit, "remover.py"),
                            "--projeto", proj, *args], capture_output=True, text=True)


def pty_rodar(kit, proj, resposta, ambiente=None, marca=b"\xe2\x97\x86"):
    """Roda o remover num terminal de verdade e devolve (código, saída). A resposta vai depois da
    marca da pergunta: o ◆ do seletor, ou o [s/N] da confirmação em linha."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(kit, "remover.py"),
                                    "--projeto", proj], dict(os.environ, **(ambiente or {})))
    import errno
    lido = bytearray()

    def ler_ate(condicao):
        while not condicao(lido):
            prontos, _, _ = select.select([fd], [], [], 15)
            if not prontos:
                return
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    return
                raise
            if not bloco:
                return
            lido.extend(bloco)

    ler_ate(lambda l: marca in l)
    os.write(fd, resposta)
    ler_ate(lambda l: False)
    os.close(fd)
    _, st = os.waitpid(pid, 0)
    return (os.WEXITSTATUS(st) if os.WIFEXITED(st) else -1), lido.decode("utf-8", "replace")


def lista_de_backups(home):
    pasta = os.path.join(home, "backups-ia")
    return sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []


def provar_sobreposto():
    """O remover com o atalho 4: a ligação sai do .git/config, o git-dir fica com o commit, e o relatório diz o
    caminho, os commits que não saíram e o comando para apagar à mão. Tem HOME próprio (o montar põe o dele)."""
    base = tempfile.mkdtemp(prefix="remover-sob-")
    try:
        kit, proj, _ = montar(base)
        gitdir = S.criar(proj, D.ATALHOS["aparte"])
        C.git_sobreposto(gitdir, proj, "-c", "user.name=prova", "-c", "user.email=prova@exemplo.test",
                         "commit", "--allow-empty", "-q", "-m", "um")
        r = rodar(kit, proj, "--sem-perguntas")
        conferir("o remover com o atalho 4 sai 0", r.returncode == 0)
        conferir("a ligação prumo.ambiente sai do .git/config",
                 git(proj, "config", "--local", "--get", C.CHAVE_AMBIENTE).returncode != 0)
        conferir("o git-dir do sobreposto fica, com o commit",
                 C.git_sobreposto(gitdir, proj, "rev-parse", "--verify", "-q", "HEAD").returncode == 0)
        conferir("o relatório diz o caminho e o comando para apagar à mão",
                 os.path.basename(gitdir) in r.stdout and "rm -rf" in r.stdout)
        conferir("o relatório diz os commits que não saíram (sem remoto)", "sem remoto" in r.stdout)
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main():
    base = tempfile.mkdtemp(prefix="remover-")
    try:
        kit, proj, home = montar(base)

        # --- --simular: nada muda e nada é gravado ---
        antes = sorted(os.listdir(proj))
        r = rodar(kit, proj, "--simular")
        conferir("--simular sai 0 e marca a simulação",
                 r.returncode == 0 and "simulação" in r.stdout)
        conferir("--simular não muda o projeto", sorted(os.listdir(proj)) == antes)
        conferir("--simular lista o plano e as pendências",
                 "Plano" in r.stdout and "pendência" in r.stdout)
        plano = r.stdout[r.stdout.index("Plano"):r.stdout.index("pendência")]
        conferir("o plano sai por pasta, com verbo de quem usa e contagem, sem o nome interno da ação",
                 re.search(r"apagar\s+spec/ \(\d+ arquivos?", plano) is not None
                 and re.search(r"tirar do\s+\.gitignore \(\d+ linhas? do kit\)", plano) is not None
                 and not any(t in plano for t in ("pasta-fora", "linha-fora", "desconfig", "apaga ")))
        conferir("as pendências dizem a categoria em palavra, sem passo e sem $MEM",
                 "1. " in r.stdout and "passo " not in r.stdout and "$MEM" not in r.stdout
                 and ("memória  ~/" in r.stdout or "editado  " in r.stdout or "spec  spec/" in r.stdout))
        conferir("--simular não grava backup", lista_de_backups(home) == [])
        conferir("sem o atalho 4, o plano e as pendências não citam o sobreposto",
                 "prumo.ambiente" not in r.stdout and "rm -rf" not in r.stdout)

        # --- sem TTY sem --sem-perguntas: uso errado ---
        r = rodar(kit, proj)
        conferir("sem TTY e sem --sem-perguntas sai 2", r.returncode == 2)

        # --- a confirmação com Enter valendo não, em pty ---
        codigo, saida = pty_rodar(kit, proj, b"\n")
        conferir("Enter na confirmação não remove nada, e diz que a remoção foi cancelada",
                 codigo == 0 and os.path.exists(os.path.join(proj, "spec/_fontes/um.txt"))
                 and "remoção cancelada: nada foi removido" in saida)
        codigo, saida = pty_rodar(kit, proj, b"\x1b")
        conferir("num terminal, o remover abre com uma linha, sem o painel do instalar",
                 " · remoção" in saida and "PRUMO" not in saida and "O QUE O KIT ENTREGA" not in saida)
        conferir("Esc na confirmação sai 130, diz que nada foi removido e não remove",
                 codigo == 130 and "remoção cancelada: nada foi removido" in saida
                 and os.path.exists(os.path.join(proj, "spec/_fontes/um.txt")))

        # --- a remoção de verdade, sem perguntas ---
        r = rodar(kit, proj, "--sem-perguntas")
        conferir("a remoção sai 0", r.returncode == 0)
        conferir("o que era do kit saiu",
                 not os.path.exists(os.path.join(proj, "spec/_fontes/um.txt"))
                 and not os.path.exists(os.path.join(proj, "spec/_fontes/adapt.txt"))
                 and not os.path.exists(os.path.join(proj, "inst.txt"))
                 and not os.path.exists(os.path.join(proj, "spec/_fontes/kit.json")))
        conferir("o que é do usuário ficou",
                 os.path.exists(os.path.join(proj, "cheio.txt"))
                 and os.path.exists(os.path.join(proj, "spec/produto.md")))
        conferir("as pastas do kit que ficaram vazias saem, e spec/ com conteúdo fica",
                 not os.path.isdir(os.path.join(proj, "spec/_fontes"))
                 and os.path.isdir(os.path.join(proj, "spec")))
        conferir("o ignore perdeu só as linhas do kit",
                 open(os.path.join(proj, ".gitignore"), encoding="utf-8").read() == "linha-alheia\n")
        vazio = subprocess.run(["git", "-C", proj, "config", "--get", "core.hooksPath"],
                               capture_output=True, text=True)
        conferir("core.hooksPath voltou vazio", vazio.returncode != 0)
        conferir("a memória ficou sem a flag", os.path.exists(
            os.path.join(home, ".claude", "projects",
                         __import__("re").sub(r"[^A-Za-z0-9]", "-", proj), "memory", "mem.txt")))

        backups = lista_de_backups(home)
        conferir("o backup foi gravado antes de apagar", len(backups) == 1)
        caminho = os.path.join(home, "backups-ia", backups[0])
        with tarfile.open(caminho) as tar:
            nomes = tar.getnames()
            registro = (tar.extractfile("prumo-remocao-config.txt").read().decode()
                        if "prumo-remocao-config.txt" in nomes else "")
        conferir("o backup contém o que saiu",
                 "spec/_fontes/um.txt" in nomes and "inst.txt" in nomes
                 and ".gitignore" in nomes)
        conferir("o backup registra o core.hooksPath que sai, com o comando de restaurar",
                 "prumo-remocao-config.txt" in nomes
                 and "core.hooksPath = spec/_fontes/hooks" in registro
                 and "git config core.hooksPath spec/_fontes/hooks" in registro)
        conferir("a saída aponta o backup", "backups-ia" in r.stdout)
        # O backup pode levar a memória: a pasta nasce 0700, o tgz é 0600, e cada nome entra uma vez
        # (a pasta que sai não entra recursiva, com os arquivos que já vêm pelas próprias ações)
        conferir("o backup é 0600, numa pasta 0700",
                 os.stat(caminho).st_mode & 0o777 == 0o600
                 and os.stat(os.path.join(home, "backups-ia")).st_mode & 0o777 == 0o700)
        with tarfile.open(caminho) as tar:
            pastas_no_tar = [m.name for m in tar.getmembers() if m.isdir()]
        conferir("o backup leva cada nome uma vez, e a pasta que sai entra sem repetir os arquivos",
                 pastas_no_tar and len(nomes) == len(set(nomes)))

        # --- segunda execução: nada a fazer ---
        r = rodar(kit, proj, "--sem-perguntas")
        conferir("segunda execução sai 0 dizendo nada a fazer",
                 r.returncode == 0 and "nada a fazer" in r.stdout
                 and lista_de_backups(home) == backups)

        # --- a memória com a flag ---
        mem_arq = os.path.join(home, ".claude", "projects",
                               __import__("re").sub(r"[^A-Za-z0-9]", "-", proj), "memory", "mem.txt")
        r = rodar(kit, proj, "--memoria", "--sem-perguntas")
        conferir("--memoria leva a memória", not os.path.exists(mem_arq))

        # --- --spec apaga a pasta inteira ---
        escrever(os.path.join(proj, "spec/produto.md"), "do usuario\n")
        r = rodar(kit, proj, "--spec", "--sem-perguntas")
        conferir("--spec apaga a pasta spec/ inteira", not os.path.exists(os.path.join(proj, "spec")))

        # --- --projeto igual ao kit ---
        r = rodar(kit, kit, "--sem-perguntas")
        conferir("--projeto igual ao kit sai 1", r.returncode == 1)

        # --- o backup que falha aborta tudo ---
        kit2, proj2, home2 = montar(os.path.join(base, "segunda"))
        os.makedirs(os.path.join(home2, "backups-ia"))
        os.chmod(os.path.join(home2, "backups-ia"), 0o500)
        try:
            r = rodar(kit2, proj2, "--sem-perguntas")
            conferir("backup que falha: sai 1 e nada é apagado",
                     r.returncode == 1 and os.path.exists(os.path.join(proj2, "spec/_fontes/um.txt")))
        finally:
            os.chmod(os.path.join(home2, "backups-ia"), 0o700)

        # --- HOME sem escrita: sem traceback, sai 1 e nada é apagado (a pasta nasce dentro do try) ---
        if os.geteuid() != 0:  # root ignora a permissão da pasta
            kit3, proj3, home3 = montar(os.path.join(base, "home-sem-escrita"))
            os.chmod(home3, 0o500)
            try:
                r = rodar(kit3, proj3, "--sem-perguntas")
            finally:
                os.chmod(home3, 0o700)
            conferir("HOME sem escrita: sai 1, sem traceback, e nada é apagado",
                     r.returncode == 1 and "Traceback" not in r.stderr
                     and os.path.exists(os.path.join(proj3, "spec/_fontes/um.txt")))

        # --- falha no meio: backup na tela antes de apagar, ✗ com o motivo, roteiro e saída 1 ---
        if os.geteuid() != 0:  # root ignora a permissão da pasta
            kit6, proj6, home6 = montar(os.path.join(base, "sexta"))
            fontes = os.path.join(proj6, "spec", "_fontes")
            os.chmod(fontes, 0o555)
            try:
                r = rodar(kit6, proj6, "--sem-perguntas")
            finally:
                os.chmod(fontes, 0o755)
            saida = r.stdout
            conferir("falha no meio: sai 1, sem traceback, com o ✗ e o caminho que falhou",
                     r.returncode == 1 and "Traceback" not in r.stderr and "✗ apaga spec/_fontes/" in saida)
            conferir("falha no meio: o caminho do backup sai antes da caixa, e o backup existe",
                     "✓ backup em " in saida and "Remoção interrompida" in saida
                     and saida.index("✓ backup em ") < saida.index("Remoção interrompida")
                     and len(lista_de_backups(home6)) == 1)
            conferir("falha no meio: o roteiro é o de ação que falhou",
                     re.search(r"problemas(\.py)? acao-falhou", saida) is not None)

        # --- NO_COLOR e TERM=dumb são preferência de cor, não falta de terminal ---
        kit7, proj7, home7 = montar(os.path.join(base, "setima"))
        codigo, saida = pty_rodar(kit7, proj7, b"\n", {"NO_COLOR": "1"})
        conferir("NO_COLOR num terminal: a confirmação aparece, sem cor, e Enter não remove",
                 codigo == 0 and "\x1b[3" not in saida and "sem terminal" not in saida
                 and os.path.exists(os.path.join(proj7, "spec/_fontes/um.txt")))
        codigo, saida = pty_rodar(kit7, proj7, b"n\n", {"TERM": "dumb"}, marca=b"[s/N]")
        conferir("TERM=dumb num terminal: a confirmação sai em linha, e n não remove",
                 codigo == 0 and "[s/N]" in saida and "sem terminal" not in saida
                 and os.path.exists(os.path.join(proj7, "spec/_fontes/um.txt")))
        codigo, saida = pty_rodar(kit7, proj7, b"s\n", {"TERM": "dumb"}, marca=b"[s/N]")
        conferir("TERM=dumb num terminal: s na confirmação em linha remove",
                 codigo == 0 and not os.path.exists(os.path.join(proj7, "spec/_fontes/um.txt")))

        # --- a confirmação com s, em pty ---
        kit3, proj3, home3 = montar(os.path.join(base, "terceira"))
        codigo, saida = pty_rodar(kit3, proj3, b"\x1b[B\r")
        conferir("seta para sim na confirmação remove em pty",
                 codigo == 0 and not os.path.exists(os.path.join(proj3, "spec/_fontes/um.txt")))
        conferir("em pty a saída tem cor e cabeçalho", "\x1b[" in saida and "remoção" in saida)
        limpa = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida)
        conferir("em pty o plano corre no fio e o fim cai no peso, com o backup e como instalar de novo",
                 "◇  Plano" in limpa and "Remoção concluída" in limpa and "Backup em " in limpa
                 and "Para instalar de novo:" in limpa)

        # --- o settings.json preenchido: reescrito antes de apagar, com o original no backup (V1) ---
        preenchido = json.dumps(settings_preenchido(), indent=4) + "\n"
        iguais = {".claude/hooks/aviso.py": "aviso\n", ".claude/hooks/trava-pleno.py": "trava\n"}

        def montar_settings(nome, arquivos):
            k, pr, h = montar(os.path.join(base, nome))
            for rel, texto in arquivos.items():
                escrever(os.path.join(pr, rel), texto)
            return k, pr, h

        def ler_proj(pr, rel):
            return open(os.path.join(pr, rel), encoding="utf-8").read()

        kit8, proj8, home8 = montar_settings("oitava", dict(iguais, **{".claude/settings.json": preenchido}))
        r = rodar(kit8, proj8, "--simular")
        conferir("settings preenchido: o --simular diz que reescreve e não toca no arquivo",
                 r.returncode == 0 and "reescrever" in r.stdout and ler_proj(proj8, ".claude/settings.json") == preenchido
                 and lista_de_backups(home8) == [])
        r = rodar(kit8, proj8, "--sem-perguntas")
        novo8 = json.loads(ler_proj(proj8, ".claude/settings.json"))
        conferir("settings preenchido: o remover sai 0 e as peças que o arquivo chamava saíram",
                 r.returncode == 0 and not os.path.exists(os.path.join(proj8, ".claude/hooks/aviso.py"))
                 and not os.path.exists(os.path.join(proj8, ".claude/hooks/trava-pleno.py")))
        conferir("settings preenchido: sem comando para arquivo ausente, sem statusLine, sem allow do kit e sem as quatro negações",
                 comandos(novo8) == ["make lint", "echo meu"] and "statusLine" not in novo8
                 and novo8["permissions"]["allow"] == ["Bash(git status:*)", "Bash(php artisan test:*)"]
                 and novo8["permissions"]["deny"] == ["Read(**/vendor/**)", "Agent(meu)"])
        conferir("settings preenchido: sem regra nem evento vazio, e o que é do projeto fica",
                 all(r_["hooks"] for regras in novo8["hooks"].values() for r_ in regras)
                 and sorted(novo8["hooks"]) == ["PostToolUse", "PreToolUse"]
                 and novo8["effortLevel"] == "high" and novo8["env"] == {"BASH_MAX_OUTPUT_LENGTH": "15000"})
        backups8 = lista_de_backups(home8)
        with tarfile.open(os.path.join(home8, "backups-ia", backups8[0])) as tar:
            guardado = tar.extractfile(".claude/settings.json").read().decode() if ".claude/settings.json" in tar.getnames() else None
        conferir("settings preenchido: o backup guarda o original, no formato que era", guardado == preenchido)
        conferir("settings preenchido: o arquivo reescrito sai como pendência, e a saída diz o que o remover tirou",
                 "settings.json" in r.stdout and "tirou dele o que era do kit" in r.stdout)
        r = rodar(kit8, proj8, "--sem-perguntas")
        conferir("settings preenchido: a segunda execução não tem nada a fazer e o arquivo não muda",
                 r.returncode == 0 and "nada a fazer" in r.stdout and lista_de_backups(home8) == backups8
                 and json.loads(ler_proj(proj8, ".claude/settings.json")) == novo8)

        # plugin core editado: segura o safety-net.sh, o trava-pleno.py e o settings.json com o deny
        kit9, proj9, home9 = montar_settings("nona", dict(iguais, **{
            ".opencode/plugins/safety-net.js": "plugin editado por mim\n",
            ".claude/hooks/safety-net.sh": "rede\n",
            ".claude/settings.json": json.dumps(SETTINGS_DO_KIT, indent=2) + "\n"}))
        r = rodar(kit9, proj9, "--sem-perguntas")
        novo9 = json.loads(ler_proj(proj9, ".claude/settings.json")) \
            if os.path.exists(os.path.join(proj9, ".claude/settings.json")) else {}
        conferir("plugin editado: ficam o plugin, o safety-net.sh, o trava-pleno.py e o settings.json com o deny, e a saída diz por quê",
                 r.returncode == 0
                 and all(os.path.exists(os.path.join(proj9, rel)) for rel in (
                     ".opencode/plugins/safety-net.js", ".claude/hooks/safety-net.sh",
                     ".claude/hooks/trava-pleno.py", ".claude/settings.json"))
                 and "Read(**/vendor/**)" in novo9.get("permissions", {}).get("deny", [])
                 and ".opencode/plugins/safety-net.js, que você editou, o usa" in re.sub(r"\s+", " ", r.stdout))
        conferir("plugin editado: o que o plugin não usa sai, e o settings.json fica sem o que citava peça ausente",
                 not os.path.exists(os.path.join(proj9, ".claude/hooks/aviso.py"))
                 and "statusLine" not in novo9 and "Stop" not in novo9.get("hooks", {})
                 and not [d for d in novo9["permissions"]["deny"] if d.startswith("Agent(")])

        # arquivo ilegível: a peça citada por hook fica, e o remover diz por quê
        ilegivel = ('{ "hooks": { "Stop": [ { "hooks": [ { "type": "command", "command":\n'
                    ' "python3 \\"$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py\\"" } ] } ] },\n'
                    ' "effortLevel": "high", }\n')
        kit10, proj10, home10 = montar_settings("decima", dict(iguais, **{".claude/settings.json": ilegivel}))
        r = rodar(kit10, proj10, "--sem-perguntas")
        saida10 = re.sub(r"\s+", " ", r.stdout)
        conferir("settings ilegível: a peça que o hook cita fica, a que ele não cita sai, e o arquivo não é tocado",
                 r.returncode == 0 and os.path.exists(os.path.join(proj10, ".claude/hooks/aviso.py"))
                 and not os.path.exists(os.path.join(proj10, ".claude/hooks/trava-pleno.py"))
                 and ler_proj(proj10, ".claude/settings.json") == ilegivel)
        conferir("settings ilegível: a saída diz por quê",
                 "não é JSON legível" in saida10 and "o remover não consegue tirar o hook" in saida10)

        # um apaga que falha depois da reescrita: o arquivo já está reescrito, e a saída manda rodar de novo
        if os.geteuid() != 0:  # root ignora a permissão da pasta
            kit11, proj11, home11 = montar_settings("onze", dict(iguais, **{".claude/settings.json": preenchido}))
            hooks11 = os.path.join(proj11, ".claude", "hooks")
            os.chmod(hooks11, 0o555)
            try:
                r = rodar(kit11, proj11, "--sem-perguntas")
            finally:
                os.chmod(hooks11, 0o755)
            saida11 = re.sub(r"\s+", " ", r.stdout)
            backups11 = lista_de_backups(home11)
            conferir("apaga que falha depois da reescrita: sai 1, o settings.json já está reescrito e o original no backup",
                     r.returncode == 1 and "Traceback" not in r.stderr
                     and comandos(json.loads(ler_proj(proj11, ".claude/settings.json"))) == ["make lint", "echo meu"]
                     and len(backups11) == 1)
            conferir("apaga que falha depois da reescrita: a saída manda rodar o remover de novo",
                     "o settings.json já foi reescrito" in saida11 and "rode o remover de novo" in saida11)
            arq11 = os.path.join(proj11, ".claude/settings.json")
            ficou11 = [rel for rel in iguais if os.path.exists(os.path.join(proj11, rel))]
            foto11 = (ler_proj(proj11, ".claude/settings.json"), os.stat(arq11).st_mtime_ns)
            conferir("apaga que falha depois da reescrita: o que o apaga não tirou segue no disco, para a segunda volta",
                     sorted(ficou11) == sorted(iguais))
            r = rodar(kit11, proj11, "--sem-perguntas")
            conferir("apaga que falha depois da reescrita: rodar de novo apaga o que sobrou",
                     r.returncode == 0 and not any(os.path.exists(os.path.join(proj11, rel)) for rel in iguais)
                     and "nada a fazer" not in r.stdout)
            conferir("apaga que falha depois da reescrita: o settings.json não muda na segunda volta, nem de byte nem de data",
                     (ler_proj(proj11, ".claude/settings.json"), os.stat(arq11).st_mtime_ns) == foto11)

        # As mutações valem só na cópia do kit que o montar() faz em cada pasta temporária: a fonte real
        # nunca é escrita, então os harnesses em paralelo (o testar.sh roda vários) não se leem mutados.
        def mutar_no_kit(kit, rel, mutado):
            with open(os.path.join(kit, rel), "w", encoding="utf-8") as f:
                f.write(mutado)

        # --- mutação: pular o backup ---
        original = open(os.path.join(AQUI, "remover.py"), encoding="utf-8").read()
        mutado = original.replace("    backup = fazer_backup(proj, acoes_l, a.spec)",
                                  "    backup = ''")
        try:
            kit4, proj4, home4 = montar(os.path.join(base, "quarta"))
            mutar_no_kit(kit4, "remover.py", mutado)
            r = rodar(kit4, proj4, "--sem-perguntas")
            conferir("mutação: sem o backup, a saída não aponta tar e nada segura a remoção",
                     "backups-ia" not in r.stdout and lista_de_backups(home4) == []
                     and not os.path.exists(os.path.join(proj4, "spec/_fontes/um.txt")))
        finally:
            kit5, proj5, home5 = montar(os.path.join(base, "quinta"))
            r = rodar(kit5, proj5, "--sem-perguntas")
            conferir("mutação desfeita: o backup volta a gravar antes",
                     r.returncode == 0 and len(lista_de_backups(home5)) == 1
                     and not os.path.exists(os.path.join(proj5, "spec/_fontes/um.txt")))

        # --- mutação: a ação reescreve que não escreve ---
        original_a = open(os.path.join(AQUI, "instalador", "acoes.py"), encoding="utf-8").read()
        mutado_a = original_a.replace('"reescreve": _reescreve}', '"reescreve": lambda a, proj: False}')
        conferir("mutação: o texto da ação reescreve existe para ser tirado", mutado_a != original_a)
        try:
            kit12, proj12, home12 = montar_settings("duodecima", dict(iguais, **{".claude/settings.json": preenchido}))
            mutar_no_kit(kit12, "instalador/acoes.py", mutado_a)
            r = rodar(kit12, proj12, "--sem-perguntas")
            conferir("mutação: sem a reescrita, o settings.json segue chamando peça que saiu (vermelho)",
                     comandos(json.loads(ler_proj(proj12, ".claude/settings.json"))) != ["make lint", "echo meu"])
        finally:
            kit13, proj13, home13 = montar_settings("decima-terceira", dict(iguais, **{".claude/settings.json": preenchido}))
            r = rodar(kit13, proj13, "--sem-perguntas")
            conferir("mutação desfeita: o settings.json volta a ser reescrito (verde)",
                     comandos(json.loads(ler_proj(proj13, ".claude/settings.json"))) == ["make lint", "echo meu"])

        # --- mutação: a reescrita que regrava sempre, mesmo sem nada a tirar (a segunda volta mexeria no arquivo) ---
        original_a2 = original_a
        original_r2 = open(os.path.join(AQUI, "instalador", "remocao.py"), encoding="utf-8").read()
        mutado_a2 = original_a2.replace("    if novo == cfg:\n        return False\n", "    if False:\n        return False\n")
        mutado_r2 = original_r2.replace("if acoes_mod.settings_sem_kit(cfg_s, ausentes) != cfg_s:", "if True:")
        conferir("mutação: o texto da regravação existe para ser mudado", mutado_a2 != original_a2 and mutado_r2 != original_r2)
        if os.geteuid() != 0:
            kit14, proj14, home14 = montar_settings("decima-quarta", dict(iguais, **{".claude/settings.json": preenchido}))
            mutar_no_kit(kit14, "instalador/acoes.py", mutado_a2)
            mutar_no_kit(kit14, "instalador/remocao.py", mutado_r2)
            hooks14 = os.path.join(proj14, ".claude", "hooks")
            os.chmod(hooks14, 0o555)
            try:
                rodar(kit14, proj14, "--sem-perguntas")
            finally:
                os.chmod(hooks14, 0o755)
            arq14 = os.path.join(proj14, ".claude/settings.json")
            foto14 = (ler_proj(proj14, ".claude/settings.json"), os.stat(arq14).st_mtime_ns)
            rodar(kit14, proj14, "--sem-perguntas")
            conferir("mutação: regravando sempre, o settings.json muda na segunda volta (vermelho)",
                     (ler_proj(proj14, ".claude/settings.json"), os.stat(arq14).st_mtime_ns) != foto14)
    finally:
        segunda = os.path.join(base, "segunda", "home", "backups-ia")
        if os.path.isdir(segunda):
            os.chmod(segunda, 0o700)
        shutil.rmtree(base, ignore_errors=True)

    provar_ajuda()
    provar_sobreposto()
    print("remover: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


def provar_ajuda():
    """O --help do remover sai em português, sem o texto do argparse, e a flag desconhecida sai 2."""
    script = os.path.join(AQUI, "remover.py")
    r = subprocess.run([sys.executable, script, "--help"], capture_output=True, text=True)
    conferir("remover --help sai 0 em português, sem usage: nem options:",
             r.returncode == 0 and "Uso:" in r.stdout
             and not any(t in r.stdout for t in ("usage:", "options:", "show this help")))
    r = subprocess.run([sys.executable, script, "--nao-existe"], capture_output=True, text=True)
    conferir("remover: a flag desconhecida sai 2 em português",
             r.returncode == 2 and "não conheço" in r.stderr and "usage:" not in r.stderr)


if __name__ == "__main__":
    sys.exit(main())
