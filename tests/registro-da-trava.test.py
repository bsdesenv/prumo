#!/usr/bin/env python3
"""A trava não grava comando nenhum, e o registro antigo dela é avisado até ser apagado.

Cada caso da trava leva uma senha inventada, que não pode aparecer em arquivo nenhum do projeto de prova: o comando
que a trava não reconhece e deixa passar, o barrado por uma regra e o barrado pela guarda. O motivo do bloqueio sai
na tela, e a pasta dos hooks não ganha arquivo. Depois, o atualizar mostra o `.claude/hooks/safety-net.log`, e a
sua sobra `safety-net.log.tmp`, no formato antigo, com a frase, o caminho e o rótulo `trava`, até o arquivo ser apagado.

O que é desta máquina fica fora do git (AC-3004): no destino junto, o `git add -A` de quem instalou e o de quem só
clonou deixam de fora o `settings.local.json` e o registro antigo, e o `.gitignore` da raiz do projeto fica igual.
O atualizar avisa, com o comando ou a linha, quando o `settings.local.json` já está no git ou o `.claude/.gitignore`
próprio não o cobre (AC-3005), e o `--aplicar` não troca esse `.gitignore` próprio.
Uso: python3 tests/registro-da-trava.test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# O que é desta máquina (AC-3004): o settings.local.json, o registro antigo da trava e a sua sobra.
DA_MAQUINA_NO_GIT = (".claude/settings.local.json", ".claude/hooks/safety-net.log", ".claude/hooks/safety-net.log.tmp")
REGISTRO_ANTIGO = ("[2026-12-08T10:00:00-03:00] BLOQUEADO: REASON=git reset --hard - destrói alterações não commitadas "
                   "permanentemente CMD=git reset --hard\n")
GITIGNORE_DA_RAIZ = "node_modules/\n*.pyc\n# o .gitignore da raiz, com conteúdo conhecido\n"

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def conferir_partes(nome, partes):
    """Um nome para várias condições: sai igual quando todas passam; quando alguma falha, leva entre parênteses
    as partes que falharam."""
    ruins = [rotulo for rotulo, ok in partes if not ok]
    conferir(nome + (" (" + "; ".join(ruins) + ")" if ruins else ""), not ruins)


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


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def git(cwd, env, *args):
    """O git do projeto de prova: (código, saída)."""
    r = subprocess.run(["git", "-C", cwd, *args], env=env, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def commit(cwd, env, mensagem):
    git(cwd, env, "add", "-A")
    git(cwd, env, "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", mensagem)


def no_indice(cwd, env, caminhos):
    """Os caminhos da lista que o git tem no índice."""
    return git(cwd, env, "ls-files", "--", *caminhos)[1].split()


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
    # um comando que a guarda solta e a trava barra, para quem responde ser a trava
    saida, tela = pedir(regra, env, "mysql -u loja -p%s loja && sudo ls -rf x" % SENHA_DOIS)
    conferir("comando barrado por regra da trava sai 2, com o motivo na tela",
             saida == 2 and "sudo com -rf - escala privilégios" in tela)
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

    def linhas_do(rotulo):
        """As linhas que o atualizar imprime com o rótulo (trava, git): o rótulo vem logo depois do recuo."""
        saida = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj], env=env,
                               capture_output=True, text=True, encoding="utf-8", cwd=proj,
                               stdin=subprocess.DEVNULL).stdout
        return [ln for ln in saida.splitlines() if ln.lstrip().startswith(rotulo + " ")]

    antigo = os.path.join(proj, ".claude", "hooks", "safety-net.log")
    conferir("sem registro antigo, o atualizar não imprime nenhuma linha da trava", linhas_do("trava") == [])
    with open(antigo, "w", encoding="utf-8") as f:
        f.write(REGISTRO_ANTIGO)
    linhas = linhas_do("trava")
    aviso = (len(linhas) == 1 and ".claude/hooks/safety-net.log" in linhas[0]
             and "guarda comandos inteiros" in linhas[0] and "apague-o" in linhas[0])
    conferir("o aviso traz o caminho, a frase e o rótulo trava", aviso)
    os.remove(antigo)
    conferir("o registro antigo ganha um aviso, que some quando ele é apagado", aviso and linhas_do("trava") == [])

    # A sobra da rotação, o safety-net.log.tmp, sozinha no projeto: leva o mesmo aviso.
    sobra = os.path.join(proj, ".claude", "hooks", "safety-net.log.tmp")
    with open(sobra, "w", encoding="utf-8") as f:
        f.write(REGISTRO_ANTIGO)
    linhas = linhas_do("trava")
    aviso_sobra = (len(linhas) == 1 and ".claude/hooks/safety-net.log.tmp" in linhas[0]
                   and "guarda comandos inteiros" in linhas[0] and "apague-o" in linhas[0])
    os.remove(sobra)
    conferir("a sobra do registro antigo, o safety-net.log.tmp, ganha o mesmo aviso, que some quando ela é apagada",
             aviso_sobra and linhas_do("trava") == [])

    # AC-3004, destino junto: o ambiente no repositório do projeto. O que é da máquina fica fora do git de quem
    # instalou e de quem só clonou; o .gitignore da raiz não muda.
    jun = os.path.join(tmp, "junto")
    os.makedirs(jun)
    git(jun, env, "init", "-q")
    escrever(os.path.join(jun, ".gitignore"), GITIGNORE_DA_RAIZ)
    commit(jun, env, "prova: a raiz")
    r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", jun, "--runtimes", "claude",
                        "--ambiente", "junto", "--trava", "nao", "--sem-perguntas"],
                       env=env, capture_output=True, text=True, encoding="utf-8", cwd=jun, stdin=subprocess.DEVNULL)
    conferir("junto: o instalar com --ambiente junto sai 0", r.returncode == 0)
    escrever(os.path.join(jun, ".claude", "settings.local.json"), '{"local": "da pessoa"}\n')
    for rel in (".claude/hooks/safety-net.log", ".claude/hooks/safety-net.log.tmp"):
        escrever(os.path.join(jun, rel), REGISTRO_ANTIGO)
    git(jun, env, "add", "-A")
    instalou_ok = no_indice(jun, env, DA_MAQUINA_NO_GIT) == []
    conferir("junto: o .claude/.gitignore e o settings.json entram no git de quem instalou",
             no_indice(jun, env, [".claude/.gitignore", ".claude/settings.json"]) == [".claude/.gitignore", ".claude/settings.json"])
    raiz_instalou_ok = ler_bytes(os.path.join(jun, ".gitignore")) == GITIGNORE_DA_RAIZ.encode("utf-8")

    commit(jun, env, "chore: ambiente de IA")
    clone = os.path.join(tmp, "clone")
    os.makedirs(os.path.join(tmp, "home-clone"))
    env_clone = ambiente(os.path.join(tmp, "home-clone"))
    subprocess.run(["git", "clone", "-q", jun, clone], env=env_clone, check=True, capture_output=True)
    for rel in DA_MAQUINA_NO_GIT:
        escrever(os.path.join(clone, rel), "do outro dev\n")
    git(clone, env_clone, "add", "-A")
    clonou_ok = no_indice(clone, env_clone, DA_MAQUINA_NO_GIT) == []
    conferir("junto: o .claude/.gitignore chega ao clone e fica no git",
             no_indice(clone, env_clone, [".claude/.gitignore"]) == [".claude/.gitignore"])
    raiz_clone_ok = ler_bytes(os.path.join(clone, ".gitignore")) == GITIGNORE_DA_RAIZ.encode("utf-8")
    conferir_partes("junto: o git add -A de quem instalou e o de quem clonou deixam os dois de fora",
                    [("quem instalou", instalou_ok), ("quem clonou", clonou_ok)])
    conferir_partes("o .gitignore da raiz do projeto fica igual",
                    [("no de quem instalou", raiz_instalou_ok), ("no clone", raiz_clone_ok)])

    # AC-3005: o settings.local.json no git, e o .claude/.gitignore próprio sem a linha que falta.
    git(proj, env, "add", "-f", ".claude/settings.local.json")
    linhas = linhas_do("git")
    p1 = len(linhas) == 1 and "git rm --cached .claude/settings.local.json" in linhas[0]
    git(proj, env, "rm", "--cached", "-q", ".claude/settings.local.json")
    p2 = linhas_do("git") == []
    gi = os.path.join(proj, ".claude", ".gitignore")
    PROPRIO = "# o meu\nhooks/meu.log\n"
    escrever(gi, PROPRIO)
    linhas = linhas_do("git")
    p3 = len(linhas) == 1 and "`settings.local.json` no `.claude/.gitignore`" in linhas[0]
    # AC-3005, o caso sem o arquivo: sem settings.local.json no disco, o .gitignore próprio sem a linha não avisa.
    da_pessoa = os.path.join(proj, ".claude", "settings.local.json")
    guardado = ler_bytes(da_pessoa)
    os.remove(da_pessoa)
    conferir("o .gitignore próprio sem a linha não ganha aviso quando não há settings.local.json",
             linhas_do("git") == [])
    with open(da_pessoa, "wb") as f:
        f.write(guardado)
    escrever(gi, PROPRIO + "settings.local.json\n")
    p4 = linhas_do("git") == []
    conferir_partes("o settings.local.json no git ganha o git rm --cached, e o .gitignore próprio, a linha que falta",
                    [("aparece com o git rm --cached", p1), ("some depois do git rm --cached", p2),
                     ("aparece sem a linha no .gitignore próprio", p3), ("some com a linha posta", p4)])
    escrever(gi, PROPRIO)
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj, "--aplicar"], env=env,
                       capture_output=True, text=True, encoding="utf-8", cwd=proj, stdin=subprocess.DEVNULL)
    conferir("o atualizar --aplicar sai 0 neste projeto", r.returncode == 0)
    conferir("o atualizar --aplicar não troca o .claude/.gitignore próprio (bytes iguais)",
             ler_bytes(gi) == PROPRIO.encode("utf-8"))
    # Quem já instalou, sem o .claude/.gitignore: o atualizar sem --aplicar não avisa de git, e o --aplicar o devolve.
    os.remove(gi)
    sem_aplicar = linhas_do("git") == []
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", proj, "--aplicar"], env=env,
                       capture_output=True, text=True, encoding="utf-8", cwd=proj, stdin=subprocess.DEVNULL)
    kit_gi = ler_bytes(os.path.join(kit, "pecas", "claude", "gitignore"))
    conferir_partes("quem já instalou recebe o .claude/.gitignore no atualizar --aplicar",
                    [("o atualizar sem --aplicar não imprime linha git", sem_aplicar),
                     ("o --aplicar sai 0", r.returncode == 0),
                     ("o arquivo volta com os bytes do kit", os.path.exists(gi) and ler_bytes(gi) == kit_gi)])

    # O "Falta você" do instalar diz o que o atualizar diz: o git rm --cached, ou a linha que falta, nunca o contrário.
    # No destino junto: um projeto com o settings.local.json no git, e outro com um .claude/.gitignore próprio sem a linha.
    def falta_voce(raiz):
        """A tela do instalar a partir do "Falta você", com os espaços e as quebras de linha juntados."""
        r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", raiz, "--runtimes", "claude",
                            "--ambiente", "junto", "--trava", "nao", "--sem-perguntas"],
                           env=env, capture_output=True, text=True, encoding="utf-8", cwd=raiz, stdin=subprocess.DEVNULL)
        tela = " ".join(r.stdout.replace("\u2502", " ").split())
        i = tela.find("Falta você")
        return tela[i:] if i >= 0 else ""

    com_git = os.path.join(tmp, "junto-settings-no-git")
    os.makedirs(com_git)
    git(com_git, env, "init", "-q")
    escrever(os.path.join(com_git, ".gitignore"), GITIGNORE_DA_RAIZ)
    commit(com_git, env, "prova: a raiz")
    falta_voce(com_git)  # o instalar monta o .claude/, com o .claude/.gitignore do kit
    escrever(os.path.join(com_git, ".claude", "settings.local.json"), '{"local": "da pessoa"}\n')
    git(com_git, env, "add", "-f", ".claude/settings.local.json")
    tela_com_git = falta_voce(com_git)

    sem_linha = os.path.join(tmp, "junto-sem-a-linha")
    os.makedirs(sem_linha)
    git(sem_linha, env, "init", "-q")
    escrever(os.path.join(sem_linha, ".gitignore"), GITIGNORE_DA_RAIZ)
    commit(sem_linha, env, "prova: a raiz")
    escrever(os.path.join(sem_linha, ".claude", ".gitignore"), "# o meu\nhooks/meu.log\n")
    escrever(os.path.join(sem_linha, ".claude", "settings.local.json"), '{"local": "da pessoa"}\n')
    tela_sem_linha = falta_voce(sem_linha)
    conferir_partes("o instalar diz o mesmo que o atualizar: o git rm --cached, ou a linha que falta, e nunca o contrário",
                    [("sai o git rm --cached, com o settings.local.json no git", "git rm --cached .claude/settings.local.json" in tela_com_git),
                     ("sai a linha que falta, com o .claude/.gitignore próprio sem ela", "ponha a linha `settings.local.json`" in tela_sem_linha),
                     ("nenhum dos dois diz do .gitignore e de", "do .gitignore e de" not in tela_com_git + tela_sem_linha)])

    # Com a pasta .claude num link, para uma pasta de fora que tem o settings.local.json e um .gitignore próprio sem a linha:
    # o git não consegue ver o caminho (erro 128), e o aviso da linha se cala.
    fora = os.path.join(tmp, "fora-do-projeto")
    escrever(os.path.join(fora, "settings.local.json"), '{"local": "da pessoa"}\n')
    escrever(os.path.join(fora, ".gitignore"), "# o meu\nhooks/meu.log\n")
    num_link = os.path.join(tmp, "com-link")
    os.makedirs(num_link)
    git(num_link, env, "init", "-q")
    os.symlink(fora, os.path.join(num_link, ".claude"))
    sys.path.insert(0, AQUI)
    from instalador import pendencias  # noqa: E402
    conferir("com a pasta .claude num link, o aviso da linha se cala", pendencias.da_maquina_no_git(num_link) == [])

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\nregistro-da-trava: 0 falha(s)")
