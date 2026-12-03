#!/usr/bin/env python3
"""Prova o remover.py: o que é do kit sai com backup, o que é do usuário fica, --simular não
escreve, a confirmação tem Enter valendo não, o --spec e o --memoria só entram com a flag, o
backup que falha aborta tudo e a segunda execução não tem nada a fazer.

O kit é um git de mentira (peças, instância, memória) e o projeto tem cópia igual, editada,
registrada em adaptadas, preenchida, pastas, ignore e a trava. A mutação (pular o backup) deixa o
teste vermelho.
"""
import hashlib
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

RESULTADOS = []
FALHAS = []
MANIFESTO = {
    "pecas": [
        {"origem": "pecas/um.txt", "destino": "spec/_fontes/um.txt", "sinal": "spec"},
        {"origem": "adapt.txt", "destino": "spec/_fontes/adapt.txt", "sinal": "spec"},
        {"origem": "mem.txt", "destino": "$MEM/mem.txt", "sinal": "claude"},
    ],
    "instancias": [
        {"origem": "inst.txt", "destino": "inst.txt", "sinal": "spec", "executavel": False, "lacunas": []},
        {"origem": "cheio.txt", "destino": "cheio.txt", "sinal": "spec", "executavel": False, "lacunas": []},
    ],
    "pastas": [{"destino": "spec/vazia", "sinal": "spec"}],
    "ignorar": {"time": ["docs/"], "escolha": ["spec/", ".claude"]},
    "opcionais": {},
}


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
    escrever(os.path.join(kit, "pecas/um.txt"), "conteudo um\n")
    escrever(os.path.join(kit, "adapt.txt"), "original\n")
    escrever(os.path.join(kit, "mem.txt"), "conteudo mem\n")
    escrever(os.path.join(kit, "inst.txt"), "template\n")
    escrever(os.path.join(kit, "cheio.txt"), "template2\n")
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

        # --- mutação: pular o backup ---
        caminho_fonte = os.path.join(AQUI, "remover.py")
        original = open(caminho_fonte, encoding="utf-8").read()
        mutado = original.replace("    backup = fazer_backup(proj, acoes_l, a.spec)",
                                  "    backup = ''")
        try:
            open(caminho_fonte, "w", encoding="utf-8").write(mutado)
            kit4, proj4, home4 = montar(os.path.join(base, "quarta"))
            r = rodar(kit4, proj4, "--sem-perguntas")
            conferir("mutação: sem o backup, a saída não aponta tar e nada segura a remoção",
                     "backups-ia" not in r.stdout and lista_de_backups(home4) == []
                     and not os.path.exists(os.path.join(proj4, "spec/_fontes/um.txt")))
        finally:
            open(caminho_fonte, "w", encoding="utf-8").write(original)
            kit5, proj5, home5 = montar(os.path.join(base, "quinta"))
            r = rodar(kit5, proj5, "--sem-perguntas")
            conferir("mutação desfeita: o backup volta a gravar antes",
                     r.returncode == 0 and len(lista_de_backups(home5)) == 1
                     and not os.path.exists(os.path.join(proj5, "spec/_fontes/um.txt")))
    finally:
        segunda = os.path.join(base, "segunda", "home", "backups-ia")
        if os.path.isdir(segunda):
            os.chmod(segunda, 0o700)
        shutil.rmtree(base, ignore_errors=True)

    print("remover: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
