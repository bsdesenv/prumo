#!/usr/bin/env python3
"""A trava não grava comando nenhum, e o registro antigo dela é avisado até ser apagado.

Cada caso da trava leva uma senha inventada, que não pode aparecer em arquivo nenhum do projeto de prova: o comando
que a trava não reconhece e deixa passar, o barrado por uma regra e o barrado pela guarda. O motivo do bloqueio sai
na tela, e a pasta dos hooks não ganha arquivo. Depois, o atualizar mostra o `.claude/hooks/safety-net.log`, e a
sua sobra `safety-net.log.tmp`, no formato antigo, com a frase, o caminho e o rótulo `trava`, até o arquivo ser apagado.
Uso: python3 tests/registro-da-trava.test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ambiente(home):
    cfg = os.path.join(home, "gitconfig")
    open(cfg, "w", encoding="utf-8").close()
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    return env


def projeto_com_trava(raiz):
    """Um projeto de prova com a trava no lugar que ela tem no projeto instalado: .claude/hooks/, e o settings.json ao lado."""
    hooks = os.path.join(raiz, ".claude", "hooks")
    os.makedirs(hooks)
    shutil.copy(os.path.join(AQUI, "pecas", "claude", "hooks", "safety-net.sh"), hooks)
    shutil.copytree(os.path.join(AQUI, "pecas", "claude", "hooks", "guarda"), os.path.join(hooks, "guarda"))
    shutil.copy(os.path.join(AQUI, "pecas", "claude", "settings.json"), os.path.join(raiz, ".claude"))


def pedir(raiz, env, comando):
    """O pedido de Bash que o Claude Code manda ao PreToolUse: devolve a saída do hook e o que ele mostra na tela."""
    pedido = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}})
    r = subprocess.run(["bash", os.path.join(raiz, ".claude", "hooks", "safety-net.sh")], input=pedido,
                       capture_output=True, text=True, encoding="utf-8", cwd=raiz, env=env)
    return r.returncode, r.stderr


def senha_em_arquivo(raiz, senha):
    """Os arquivos do projeto que trazem a senha, lidos em bytes."""
    achados = []
    for atual, _, nomes in os.walk(raiz):
        for nome in nomes:
            caminho = os.path.join(atual, nome)
            with open(caminho, "rb") as f:
                if senha.encode("utf-8") in f.read():
                    achados.append(caminho)
    return achados


def copiar_kit(destino, env):
    """Uma cópia commitada do kit, para o instalar: ele recusa kit com mudança não commitada em peça do manifesto.
    Fora ficam o .git, a .claude (o registro do dono mora lá) e o registro de bloqueios, que não é do kit."""
    def fora(pasta, nomes):
        return [n for n in nomes if n in (".git", ".claude", "__pycache__", "safety-net.log")]
    shutil.copytree(AQUI, destino, ignore=fora)
    subprocess.run(["git", "init", "-q", destino], env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", destino, "add", "-A"], env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", destino, "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "prova"], env=env, check=True, capture_output=True)


with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "home"))
    env = ambiente(os.path.join(tmp, "home"))

    SENHA_UM = "senha-inventada-um"
    passa = os.path.join(tmp, "passa")
    os.makedirs(passa)
    projeto_com_trava(passa)
    saida, _ = pedir(passa, env, "mysql -u loja -p%s loja" % SENHA_UM)
    conferir("comando que a trava não reconhece passa, com saída 0", saida == 0)
    conferir("a senha do comando que passa não está em arquivo nenhum do projeto", senha_em_arquivo(passa, SENHA_UM) == [])

    SENHA_DOIS = "senha-inventada-dois"
    regra = os.path.join(tmp, "regra")
    os.makedirs(regra)
    projeto_com_trava(regra)
    saida, tela = pedir(regra, env, "mysql -u loja -p%s loja && git reset --hard" % SENHA_DOIS)
    conferir("comando barrado por regra da trava sai 2, com o motivo na tela",
             saida == 2 and "git reset --hard - destrói alterações" in tela)
    conferir("a senha do comando barrado por regra não está em arquivo nenhum do projeto", senha_em_arquivo(regra, SENHA_DOIS) == [])

    SENHA_TRES = "senha-inventada-tres"
    guarda = os.path.join(tmp, "guarda")
    os.makedirs(guarda)
    projeto_com_trava(guarda)
    saida, tela = pedir(guarda, env, "cat .env; echo %s" % SENHA_TRES)
    conferir("comando barrado pela guarda sai 2, com o motivo na tela",
             saida == 2 and "cat abre o arquivo de segredo .env" in tela)
    conferir("a senha do comando barrado pela guarda não está em arquivo nenhum do projeto", senha_em_arquivo(guarda, SENHA_TRES) == [])

    # O atualizar de verdade, num projeto instalado a partir de uma cópia commitada do kit.
    kit = os.path.join(tmp, "kit")
    copiar_kit(kit, env)
    proj = os.path.join(tmp, "proj")
    os.makedirs(proj)
    subprocess.run(["git", "init", "-q", proj], env=env, check=True, capture_output=True)
    r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, "--runtimes", "claude",
                        "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas"],
                       env=env, capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL)
    conferir("o preparo instalou", r.returncode == 0)

    def linhas_da_trava():
        saida = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj], env=env,
                               capture_output=True, text=True, cwd=proj, stdin=subprocess.DEVNULL).stdout
        return [ln for ln in saida.splitlines() if ln.lstrip().startswith("trava")]

    antigo = os.path.join(proj, ".claude", "hooks", "safety-net.log")
    conferir("sem registro antigo, o atualizar não imprime nenhuma linha da trava", linhas_da_trava() == [])
    REGISTRO_ANTIGO = ("[2026-12-08T10:00:00-03:00] BLOQUEADO: REASON=git reset --hard - destrói alterações não commitadas "
                       "permanentemente CMD=git reset --hard\n")
    with open(antigo, "w", encoding="utf-8") as f:
        f.write(REGISTRO_ANTIGO)
    linhas = linhas_da_trava()
    aviso = (len(linhas) == 1 and ".claude/hooks/safety-net.log" in linhas[0]
             and "guarda comandos inteiros" in linhas[0] and "apague-o" in linhas[0])
    conferir("o aviso traz o caminho, a frase e o rótulo trava", aviso)
    os.remove(antigo)
    conferir("o registro antigo ganha um aviso, que some quando ele é apagado", aviso and linhas_da_trava() == [])

    # A sobra da rotação, o safety-net.log.tmp, sozinha no projeto: leva o mesmo aviso.
    sobra = os.path.join(proj, ".claude", "hooks", "safety-net.log.tmp")
    with open(sobra, "w", encoding="utf-8") as f:
        f.write(REGISTRO_ANTIGO)
    linhas = linhas_da_trava()
    aviso_sobra = (len(linhas) == 1 and ".claude/hooks/safety-net.log.tmp" in linhas[0]
                   and "guarda comandos inteiros" in linhas[0] and "apague-o" in linhas[0])
    os.remove(sobra)
    conferir("a sobra do registro antigo, o safety-net.log.tmp, ganha o mesmo aviso, que some quando ela é apagada",
             aviso_sobra and linhas_da_trava() == [])

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\nregistro-da-trava: 0 falha(s)")
