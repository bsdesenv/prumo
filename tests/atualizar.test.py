#!/usr/bin/env python3
"""Harness do atualizar.py: um kit falso com historico, um projeto em cada estado, e o manifesto real.

Prova que a copia sem edicao e trocada (achada no historico, renomeacao incluida), que a editada nunca
e sobrescrita e para o grupo dela, que o sinal decide o que entra, que o modo vem da origem, que a
pasta lista o que sobrou, e que o diagnostico nao escreve nada. E que a adaptacao registrada com
--portada nao e escudo: a mudanca do kit entra por merge, o conflito para o grupo, e a edicao
posterior reabre a editada.
"""
import atexit
import hashlib
import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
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
falhas = []
# O mesmo roteiro roda duas vezes: no kit com git (o clone) e, num processo filho, no kit sem .git e com
# historico/ (o pacote do npm). Os cenarios sao os mesmos, so o kit falso muda de forma.
PACOTE = os.environ.get("ATUALIZAR_TESTE_PACOTE") == "1"


def conferir(nome, ok):
    nome = "pacote: " + nome if PACOTE else nome
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)
    os.chmod(caminho, 0o755 if exe else 0o644)


def ler(caminho):
    try:
        with open(caminho) as f:
            return f.read()
    except OSError:
        return None


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                   capture_output=True)


def foto(raiz):
    """Conteudo e modo de toda a arvore: o diagnostico nao pode mudar nada."""
    r = {}
    for d, _, arqs in os.walk(raiz):
        for a in arqs:
            c = os.path.join(d, a)
            r[c] = (ler(c), os.stat(c).st_mode)
    return r


def pty_roteiro_atualizar(cmd, cwd, env, passos, prazo=30):
    """Roda o comando num pseudo-terminal seguindo o roteiro [(texto esperado, teclas)]. Devolve
    (codigo, saida, o texto que nao apareceu)."""
    import pty
    import select
    import time
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        os.execve(cmd[0], cmd, env)
    lido, visto, faltou = bytearray(), 0, None

    def ler(limite):
        prontos, _, _ = select.select([fd], [], [], max(0.05, limite))
        if not prontos:
            return True
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            return False
        lido.extend(bloco)
        return bool(bloco)

    try:
        for texto, teclas in passos:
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
            os.write(fd, teclas)
        while ler(2):
            pass
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        _, status = os.waitpid(pid, 0)
    return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), bytes(lido).decode("utf-8", "replace"), faltou


with tempfile.TemporaryDirectory() as tmp:
    kit, proj, home = (os.path.join(tmp, n) for n in ("kit", "proj", "home"))
    fonte = kit  # onde o kit e escrito e commitado; no pacote, kit passa a ser a copia sem .git
    ROTULO = "kit alterado" if PACOTE else "kit sujo"
    if PACOTE:
        kit = os.path.join(tmp, "pacote")

    def sincronizar():
        """Faz do git do kit falso o pacote: copia sem .git, com o historico do manutencao/gerar-historico.py real
        e o package.json na versao da ultima tag. O historico sai do git antes da copia e nao fica nele."""
        r = subprocess.run([sys.executable, os.path.join(AQUI, "manutencao/gerar-historico.py"), fonte],
                           capture_output=True, text=True)
        conferir("gerar-historico grava o historico do kit falso", r.returncode == 0)
        shutil.rmtree(kit, ignore_errors=True)
        shutil.copytree(fonte, kit, ignore=shutil.ignore_patterns(".git"))
        shutil.rmtree(os.path.join(fonte, "historico"))
        tag = subprocess.run(["git", "-C", fonte, "describe", "--tags", "--abbrev=0"], capture_output=True,
                             text=True).stdout.strip()
        escrever(f"{kit}/package.json", json.dumps({"name": "kit-falso", "version": tag[1:]}))

    def commitar(msg, tag=None):
        git(fonte, "add", "-A")
        git(fonte, "commit", "-qm", msg)
        if tag:
            git(fonte, "tag", tag)
        if PACOTE:
            sincronizar()

    # Kit v1
    escrever(f"{fonte}/a.sh", "a v1\n")
    escrever(f"{fonte}/a.test.sh", "teste de a\n")
    B1 = "".join(f"linha {n} de b\n" for n in range(12))  # renomeacao real: quase todo o arquivo fica
    escrever(f"{fonte}/old_b.py", B1, exe=True)
    escrever(f"{fonte}/c.js", "c\n")
    escrever(f"{fonte}/fx/1.txt", "fx1 v1\n")
    escrever(f"{fonte}/m.md", "memoria\n")
    escrever(f"{fonte}/h", "hook\n", exe=True)
    escrever(f"{fonte}/e.sh", "e\n", exe=True)
    escrever(f"{fonte}/o.txt", "o\n")
    escrever(f"{fonte}/n.sh", "nucleo\n")
    git(tmp, "init", "-q", fonte)
    git(fonte, "add", "-A")
    git(fonte, "commit", "-qm", "v1")
    # Kit v2: a.sh e fx/1 mudam, old_b.py vira b.py com outro conteudo, fx/2 nasce
    escrever(f"{fonte}/a.sh", "a v2\n")
    escrever(f"{fonte}/fx/1.txt", "fx1 v2\n")
    escrever(f"{fonte}/fx/2.txt", "fx2\n")
    git(fonte, "mv", "old_b.py", "b.py")
    escrever(f"{fonte}/b.py", B1 + "linha nova da v2\n", exe=True)
    pecas = [
        {"origem": "a.sh", "destino": "spec/_fontes/a.sh", "sinal": "spec", "grupo": "g1"},
        {"origem": "a.test.sh", "destino": "spec/_fontes/a.test.sh", "sinal": "spec", "grupo": "g1"},
        {"origem": "b.py", "destino": ".claude/b.py", "sinal": "claude", "grupo": "b"},
        {"origem": "c.js", "destino": ".opencode/c.js", "sinal": "opencode", "grupo": "c"},
        {"origem": "fx", "destino": "spec/_fontes/fx", "sinal": "spec", "grupo": "fx"},
        {"origem": "m.md", "destino": "$MEM/m.md", "sinal": "claude", "grupo": "m"},
        {"origem": "h", "destino": "spec/_fontes/hooks/h", "sinal": "hooks", "grupo": "h"},
        {"origem": "e.sh", "destino": "spec/_fontes/e.sh", "sinal": "spec", "grupo": "e"},
        {"origem": "o.txt", "destino": "spec/_fontes/o.txt", "sinal": "spec", "grupo": "o"},
        {"origem": "g.sh", "destino": ".claude/g.sh", "sinal": "claude", "grupo": "g", "opcional": "custo"},
        {"origem": "n.sh", "destino": ".claude/n.sh", "sinal": "claude", "grupo": "nucleo", "core": True},
    ]
    escrever(f"{fonte}/g.sh", "guarda\n", exe=True)
    # peca com lacuna para a IA preencher: quando o --aplicar a escreve, o fim diz a frase do agente
    escrever(f"{fonte}/l.md", "projeto <NOME DO PROJETO>\n")
    pecas.append({"origem": "l.md", "destino": "spec/_fontes/l.md", "sinal": "spec", "grupo": "l",
                  "lacunas": ["<NOME DO PROJETO>"]})
    escrever(f"{fonte}/maquina.json", json.dumps({"pecas": pecas}))
    shutil.copy(os.path.join(AQUI, "atualizar.py"), fonte)
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(fonte, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(fonte, "pecas", "scripts"), exist_ok=True)  # o instalador/ lê o segredos.py
    shutil.copy(os.path.join(AQUI, "pecas", "scripts", "segredos.py"),
                os.path.join(fonte, "pecas", "scripts", "segredos.py"))
    commitar("v2", "v0.2.0")

    # Projeto: a.sh antigo num grupo com a.test.sh editado; b.py na versao do nome antigo; sem
    # opencode nem hooks; fx/1 antigo, fx/2 faltando e uma sobra; e.sh igual sem o +x; o.txt em dia
    escrever(f"{proj}/spec/_fontes/a.sh", "a v1\n")
    escrever(f"{proj}/spec/_fontes/a.test.sh", "teste de a, mudado no projeto\n")
    escrever(f"{proj}/.claude/b.py", B1)
    escrever(f"{proj}/spec/_fontes/fx/1.txt", "fx1 v1\n")
    escrever(f"{proj}/spec/_fontes/fx/velho.txt", "o kit apagou\n")
    escrever(f"{proj}/spec/_fontes/e.sh", "e\n")
    escrever(f"{proj}/spec/_fontes/o.txt", "o\n")
    escrever(f"{proj}/.claude/n.sh", "nucleo\n")
    env = {**os.environ, "HOME": home}
    mem = os.path.join(home, ".claude", "projects", proj.replace("/", "-").replace(".", "-").replace("_", "-"),
                       "memory", "m.md")

    def pty_atualizar(args, passos):
        return pty_roteiro_atualizar([sys.executable, os.path.join(kit, "atualizar.py"), *args], proj, env, passos)

    def rodar(*args, onde=None):
        r = subprocess.run([sys.executable, os.path.join(onde or kit, "atualizar.py"), *args], cwd=proj, env=env,
                           capture_output=True, text=True)
        estados = {}
        for linha in r.stdout.splitlines()[1:]:
            partes = linha.split()
            if len(partes) >= 2 and partes[0] in ("editada", "sobra", "defasada", "falta", "modo"):
                estados[partes[1]] = partes[0]
        return r, estados

    antes = foto(proj)
    r, est = rodar()
    conferir("diagnostico: sai 1 com pendencia e nao escreve nada", r.returncode == 1 and foto(proj) == antes
             and not os.path.exists(mem))
    conferir("versao antiga no historico e defasada", est.get("spec/_fontes/a.sh") == "defasada")
    conferir("versao antiga com o nome de antes da renomeacao e defasada", est.get(".claude/b.py") == "defasada")
    conferir("diferente de toda versao e editada", est.get("spec/_fontes/a.test.sh") == "editada")
    conferir("pasta vale por arquivo: antigo, faltando e sobra",
             est.get("spec/_fontes/fx/1.txt") == "defasada" and est.get("spec/_fontes/fx/2.txt") == "falta"
             and est.get("spec/_fontes/fx/velho.txt") == "sobra")
    conferir("memoria vai para a pasta do Claude Code do projeto", est.get(mem.replace(home, "~")) == "falta")
    conferir("sem o sinal a peca fica fora", ".opencode/c.js" not in est and "spec/_fontes/hooks/h" not in est
             and "fora 2 " in r.stdout)
    conferir("igual sem o bit de execucao da origem e modo", est.get("spec/_fontes/e.sh") == "modo")
    conferir("em dia nao aparece", "spec/_fontes/o.txt" not in est)
    conferir("a peca do grupo parado diz que espera", "espera o grupo g1" in r.stdout)
    if PACOTE:
        # Pacote sem o historico: sem defasada nem merge o diagnostico enganaria, entao nao roda
        os.rename(f"{kit}/historico/pecas.json", f"{kit}/historico/pecas.off")
        r0, _ = rodar()
        os.rename(f"{kit}/historico/pecas.off", f"{kit}/historico/pecas.json")
        conferir("pacote sem historico/pecas.json: sai 1, diz que esta incompleto e o que fazer",
                 r0.returncode == 1 and "pacote incompleto" in r0.stdout and "reinstalar" in r0.stdout
                 and foto(proj) == antes)
        # Kit dentro de outro repositorio: o git que responde e o de fora, e nao vale
        fora = os.path.join(tmp, "fora")
        git(tmp, "init", "-q", fora)
        shutil.copytree(kit, os.path.join(fora, "kit"))
        rf, estf = rodar(onde=os.path.join(fora, "kit"))
        conferir("pacote dentro de outro repositorio git: usa o historico do pacote, nao o git de fora",
                 estf == est and rf.stdout.splitlines()[0] == r.stdout.splitlines()[0])

    r, est = rodar("--aplicar")
    conferir("aplicar: sai 1 enquanto ha editada", r.returncode == 1)
    conferir("aplicar: a editada fica como estava",
             ler(f"{proj}/spec/_fontes/a.test.sh") == "teste de a, mudado no projeto\n")
    conferir("aplicar: o grupo da editada fica parado inteiro", ler(f"{proj}/spec/_fontes/a.sh") == "a v1\n")
    conferir("aplicar: a defasada vira a atual, com o modo da origem",
             ler(f"{proj}/.claude/b.py") == ler(f"{kit}/b.py") and os.access(f"{proj}/.claude/b.py", os.X_OK))
    conferir("aplicar: a pasta atualiza e cria, e a sobra fica para a mao",
             ler(f"{proj}/spec/_fontes/fx/1.txt") == "fx1 v2\n" and ler(f"{proj}/spec/_fontes/fx/2.txt") == "fx2\n"
             and os.path.exists(f"{proj}/spec/_fontes/fx/velho.txt"))
    conferir("aplicar: a memoria nasce na pasta do projeto", ler(mem) == "memoria\n")
    conferir("aplicar: o modo e corrigido sem mudar o conteudo",
             os.access(f"{proj}/spec/_fontes/e.sh", os.X_OK) and ler(f"{proj}/spec/_fontes/e.sh") == "e\n")
    conferir("aplicar: peca fora nao entra", not os.path.exists(f"{proj}/.opencode/c.js"))
    # este projeto não tem a skill do prumo: pelo pacote, no lugar da frase sai o pedido para instalar
    dito = ("\n  Antes de o assistente continuar, instale o prumo. Rode na pasta do projeto: npx @bsdesenv/prumo@"
            if PACOTE else "\n  continue a atualização do prumo")
    conferir("aplicar: a peca com lacuna escrita agora traz a passagem para o agente",
             "lacunas para a IA preencher" in r.stdout and dito in r.stdout)
    pendente_kj = json.loads(ler(f"{proj}/spec/_fontes/kit.json") or "{}")
    conferir("aplicar com pendencia nao grava versao, mas grava a porta", "versao" not in pendente_kj
             and pendente_kj.get("porta") == ("npm" if PACOTE else "clone") and "versao fica em nenhuma" in r.stdout)

    # Resolvida a editada e apagada a sobra, o grupo anda e tudo fica em dia
    escrever(f"{proj}/spec/_fontes/a.test.sh", "teste de a\n")
    os.remove(f"{proj}/spec/_fontes/fx/velho.txt")
    r, _ = rodar("--aplicar")
    r2, est2 = rodar()
    conferir("sem peca com lacuna escrita, a frase do agente nao sai", "lacunas para a IA" not in r.stdout)
    conferir("resolvida a mao, o grupo anda e o projeto fica em dia",
             ler(f"{proj}/spec/_fontes/a.sh") == "a v2\n" and r.returncode == 0 and r2.returncode == 0 and not est2)
    gravado = json.loads(ler(f"{proj}/spec/_fontes/kit.json") or "{}")
    conferir("em dia, grava a versao do kit, e nao o caminho dele", gravado.get("versao") == "v0.2.0"
             and gravado.get("porta") == ("npm" if PACOTE else "clone") and "kit" not in gravado and "em v0.2.0" in r2.stdout.splitlines()[0])
    gravado["kit"] = "/caminho/de/outra/maquina"
    escrever(f"{proj}/spec/_fontes/kit.json", json.dumps(gravado))
    rodar("--aplicar")
    conferir("o caminho que o kit.json antigo gravava sai na atualizacao",
             "kit" not in json.loads(ler(f"{proj}/spec/_fontes/kit.json") or "{}"))

    # O kit e soberano: a editada nao se sobrescreve sem a pessoa, e quem mantem fica desatualizado.
    # Nao ha porte a mao nem registro de adaptacao: o registro antigo e ignorado e sai.
    escrever(f"{fonte}/a.sh", "a v3\n")
    escrever(f"{fonte}/a.test.sh", "teste de a v3\n")
    commitar("v3", "v0.3.0")
    escrever(f"{proj}/spec/_fontes/a.sh", "a v2\nlocal\n")
    gravado = json.loads(ler(f"{proj}/spec/_fontes/kit.json") or "{}")
    gravado["adaptadas"] = {"spec/_fontes/a.sh": {"local": "0" * 40, "kit": "1" * 40}}  # do modelo antigo
    escrever(f"{proj}/spec/_fontes/kit.json", json.dumps(gravado))
    antes = foto(proj)
    r, est = rodar()
    conferir("editada: o diagnostico diz que o --aplicar pergunta e que o grupo espera, sem escrever nada",
             est.get("spec/_fontes/a.sh") == "editada" and est.get("spec/_fontes/a.test.sh") == "defasada"
             and "o --aplicar pergunta se troca pela do kit" in r.stdout and "o grupo g1 espera junto" in r.stdout
             and "portada" not in r.stdout and "diff" not in r.stdout and r.returncode == 1 and foto(proj) == antes)
    r, est = rodar("--aplicar")
    conferir("sem terminal, o --aplicar mantem a editada, o grupo espera e a versao nao avanca",
             ler(f"{proj}/spec/_fontes/a.sh") == "a v2\nlocal\n" and ler(f"{proj}/spec/_fontes/a.test.sh") == "teste de a\n"
             and "mantida: fica desatualizada" in r.stdout and "--trocar spec/_fontes/a.sh troca" in r.stdout
             and r.returncode == 1 and json.loads(ler(f"{proj}/spec/_fontes/kit.json")).get("versao") == "v0.2.0")
    conferir("o registro de adaptacao do modelo antigo e ignorado e sai no --aplicar",
             "adaptadas" not in json.loads(ler(f"{proj}/spec/_fontes/kit.json")))
    r, est = rodar("--trocar", "spec/_fontes/a.sh")
    backups = sorted(os.listdir(os.path.join(home, "backups-ia")))
    with tarfile.open(os.path.join(home, "backups-ia", backups[-1])) as tar:
        guardado = tar.extractfile("spec/_fontes/a.sh").read().decode()
    conferir("--trocar: o backup e 0600, numa pasta 0700",
             os.stat(os.path.join(home, "backups-ia", backups[-1])).st_mode & 0o777 == 0o600
             and os.stat(os.path.join(home, "backups-ia")).st_mode & 0o777 == 0o700)
    conferir("--trocar: a copia do kit entra, o grupo anda e a versao avanca, sem precisar de --aplicar",
             ler(f"{proj}/spec/_fontes/a.sh") == "a v3\n" and ler(f"{proj}/spec/_fontes/a.test.sh") == "teste de a v3\n"
             and r.returncode == 0 and not est
             and json.loads(ler(f"{proj}/spec/_fontes/kit.json")).get("versao") == "v0.3.0")
    conferir("--trocar: a copia do projeto vai antes ao backup, com o caminho na tela",
             guardado == "a v2\nlocal\n" and backups[-1] in r.stdout
             and r.stdout.index(backups[-1]) < r.stdout.index("aplicado:"))
    escrever(f"{proj}/.claude/n.sh", "nucleo\nlocal\n")  # peca core: a mesma regra
    escrever(f"{proj}/spec/_fontes/fx/velho.txt", "o kit apagou\n")
    r, est = rodar("--aceitar")
    conferir("--aceitar troca a core editada e apaga a sobra, sem perguntar",
             ler(f"{proj}/.claude/n.sh") == "nucleo\n" and not os.path.exists(f"{proj}/spec/_fontes/fx/velho.txt")
             and r.returncode == 0 and not est)
    r, _ = rodar("--trocar", "spec/_fontes/nao-existe.sh")
    conferir("--trocar do que nao e editada nem sobra: erro", r.returncode == 1 and "não é peça editada nem sobra" in r.stdout)

    # No terminal, a pergunta sai peca por peca: troca uma (Enter) e mantem a outra (seta e Enter)
    escrever(f"{proj}/spec/_fontes/e.sh", "e\nlocal\n")
    escrever(f"{proj}/spec/_fontes/o.txt", "o\nlocal\n")
    codigo, saida, faltou = pty_atualizar(["--aplicar"], [
        ("Mudar alguma escolha anterior", b"\n"),
        ("Trocar spec/_fontes/e.sh", b"\r"),
        ("Trocar spec/_fontes/o.txt", b"\x1b[B\r"),
    ])
    conferir("no terminal, a pergunta e por peca: a trocada entra, a mantida fica",
             faltou is None and ler(f"{proj}/spec/_fontes/e.sh") == "e\n" and ler(f"{proj}/spec/_fontes/o.txt") == "o\nlocal\n"
             and "manter a minha" in saida and codigo == 1)
    limpa_fio = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida)
    conferir("no terminal, o fio começa no topo: o projeto conferido vem antes da primeira pergunta",
             "Projeto conferido" in limpa_fio and "Mudar alguma escolha anterior" in limpa_fio
             and limpa_fio.index("Projeto conferido") < limpa_fio.index("Mudar alguma escolha anterior"))
    escrever(f"{proj}/spec/_fontes/o.txt", "o\n")

    # Kit sujo em peca do manifesto: nao aplica nem troca; sujeira fora do manifesto nao bloqueia, e o
    # diagnostico roda sempre
    escrever(f"{kit}/nota.txt", "rascunho fora do manifesto\n")
    r, _ = rodar("--aplicar")
    conferir("sujeira fora do manifesto nao bloqueia", ROTULO not in r.stdout)
    escrever(f"{kit}/a.sh", "a v3\nmexida sem commit\n")
    r, _ = rodar("--aplicar")
    conferir("kit sujo: --aplicar recusa e nada muda", r.returncode == 1 and ROTULO in r.stdout
             and "a.sh" in r.stdout and ler(f"{proj}/spec/_fontes/a.sh") == "a v3\n")
    r, _ = rodar("--trocar", "spec/_fontes/a.test.sh")
    conferir("kit sujo: --trocar recusa", r.returncode == 1 and ROTULO in r.stdout)
    r, _ = rodar()
    conferir("kit sujo: o diagnostico continua rodando", ROTULO not in r.stdout)
    escrever(f"{fonte}/a.sh", "a v3\nmexida sem commit\n")  # no pacote a mexida so existia na copia
    commitar("v7")
    if not PACOTE:
        # Nome com espaco e acento numa pasta do manifesto: sem -z, o git poe o nome entre aspas e
        # escapa o acento, e a peca suja passava por limpa
        escrever(f"{kit}/fx/anotação do dia.txt", "rascunho\n")
        r, _ = rodar("--aplicar")
        conferir("kit sujo: nome com espaco e acento numa pasta do manifesto tambem recusa",
                 r.returncode == 1 and ROTULO in r.stdout and "anotação do dia.txt" in r.stdout)
        os.remove(f"{kit}/fx/anotação do dia.txt")
        # O git do kit que nao responde: sem saber se o kit esta limpo, nao aplica (falha fechada)
        indice = f"{kit}/.git/index"
        with open(indice, "rb") as f:
            guardado = f.read()
        with open(indice, "wb") as f:
            f.write(b"isto nao e um indice do git")
        r, _ = rodar("--aplicar")
        with open(indice, "wb") as f:
            f.write(guardado)
        conferir("git do kit que falha: --aplicar recusa e diz que nao deu para conferir",
                 r.returncode == 1 and "não deu para conferir" in r.stdout)
        r, _ = rodar("--aplicar")
        conferir("com o git de volta, o kit limpo aplica", "não deu para conferir" not in r.stdout
                 and ROTULO not in r.stdout)

    # Respostas do kit.json: runtimes vence a deteccao; atribuicao mexe so no "attribution" do settings
    p2 = os.path.join(tmp, "proj2")
    for d in ("spec/_fontes", ".claude", ".opencode"):
        os.makedirs(os.path.join(p2, d))
    cfg = {"a": 1, "hooks": {"x": ["ç"]}}
    escrever(f"{p2}/.claude/settings.json", json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))

    def rodar2(*args):
        return subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), *args], cwd=p2, env=env,
                              capture_output=True, text=True)
    r = rodar2()
    conferir("resposta runtimes vence a pasta: .opencode existe, e a peca do opencode fica fora",
             ".opencode/c.js" not in r.stdout and not os.path.exists(f"{p2}/.opencode/c.js"))
    conferir("atribuicao sem resposta nenhuma: pendente no diagnostico, sem escrever",
             "atribuicao pendente" in r.stdout and json.loads(ler(f"{p2}/.claude/settings.json")) == cfg)
    rodar2("--aplicar")
    conferir("atribuicao: settings ganha attribution vazio e guarda o resto",
             json.loads(ler(f"{p2}/.claude/settings.json")) == dict(cfg, attribution={"commit": "", "pr": ""}))
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"], "atribuicao": True}))
    rodar2("--aplicar")
    conferir("resposta antiga atribuicao true nao traz a marca de volta",
             json.loads(ler(f"{p2}/.claude/settings.json")) == dict(cfg, attribution={"commit": "", "pr": ""}))
    # Opcional respondido false: a peca fica fora, e o hook que ainda a chama vira pendencia
    hook = {"hooks": {"PreToolUse": [{"hooks": [{"command": "\"$CLAUDE_PROJECT_DIR/.claude/g.sh\""}]}]}}
    escrever(f"{p2}/.claude/settings.json", json.dumps(hook, indent=2) + "\n")
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"], "opcionais": {"custo": False}}))
    os.remove(f"{p2}/.claude/g.sh")  # projeto sem o modulo: a peca nao pode voltar
    r = rodar2("--aplicar")
    conferir("opcional false: a peca fica fora e o hook que a chama vira pendencia",
             not os.path.exists(f"{p2}/.claude/g.sh") and "hook aponta para peca fora" in r.stdout and r.returncode == 1)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    r = rodar2("--aplicar")
    conferir("opcional sem resposta: a peca entra, e o hook deixa de ser orfao",
             os.path.exists(f"{p2}/.claude/g.sh") and "hook aponta" not in r.stdout)
    proprio = json.dumps(cfg, indent=4) + "\n"
    escrever(f"{p2}/.claude/settings.json", proprio)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    r = rodar2("--aplicar")
    conferir("settings com formato proprio: nao regrava, fica para a mao e pendente",
             ler(f"{p2}/.claude/settings.json") == proprio and "atribuicao a mao" in r.stdout and r.returncode == 1)

    # Hook que o kit liga e o projeto nao: a peca desce pela copia, a fiacao do settings.json nao
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"hooks": {
        "Stop": [{"hooks": [{"command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/g.sh\""}]}],
        "PreToolUse": [{"hooks": [{"command": "\"$CLAUDE_PROJECT_DIR/.claude/g.sh\""},
                                  {"command": "\"$CLAUDE_PROJECT_DIR/.claude/x.sh\""}]}]}}))
    sem_stop = dict(hook, attribution={"commit": "", "pr": ""})  # g.sh so no PreToolUse
    escrever(f"{p2}/.claude/settings.json", json.dumps(sem_stop, indent=2) + "\n")
    r = rodar2()
    conferir("hook do kit sem fiacao no projeto: pendencia com a peca e o evento",
             "sem fiacao, ligar .claude/g.sh em Stop" in r.stdout and r.returncode == 1)
    conferir("so o evento que falta: o PreToolUse ligado nao aparece", "em PreToolUse" not in r.stdout)
    conferir("comando do kit que nao chama peca do manifesto nao vira pendencia", "x.sh" not in r.stdout)
    ligado = dict(sem_stop, hooks=dict(hook["hooks"], Stop=[{"hooks": [{"command": "python3 .claude/g.sh"}]}]))
    escrever(f"{p2}/.claude/settings.json", json.dumps(ligado, indent=2) + "\n")
    r = rodar2()
    conferir("fiacao em outro formato de comando conta como ligada", "sem fiacao" not in r.stdout and r.returncode == 0)
    escrever(f"{p2}/.claude/settings.json", json.dumps(sem_stop, indent=2) + "\n")
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"], "opcionais": {"custo": False}}))
    conferir("peca fora nao pede fiacao", "sem fiacao" not in rodar2().stdout)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    # O --aplicar liga a fiacao quando o resto fica byte a byte; no formato proprio, o trecho a colar
    escrever(f"{p2}/.claude/settings.json", json.dumps(sem_stop, indent=2) + "\n")
    r = rodar2("--aplicar")
    stop = [{"hooks": [{"command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/g.sh\""}]}]
    conferir("aplicar: a fiacao entra com o comando do kit, e o resto fica",
             "fiacao ligada, .claude/g.sh em Stop" in r.stdout and "sem fiacao" not in r.stdout
             and json.loads(ler(f"{p2}/.claude/settings.json")) == dict(sem_stop, hooks=dict(sem_stop["hooks"], Stop=stop)))
    conferir("aplicar: com a fiacao ligada, nada fica pendente", rodar2().returncode == 0)
    proprio = json.dumps(sem_stop, indent=4) + "\n"
    escrever(f"{p2}/.claude/settings.json", proprio)
    r = rodar2("--aplicar")
    conferir("formato proprio: a fiacao fica para a mao, com o trecho exato a colar",
             ler(f"{p2}/.claude/settings.json") == proprio and r.returncode == 1
             and 'colar em hooks.Stop: {"command": "python3 \\"$CLAUDE_PROJECT_DIR/.claude/g.sh\\""}' in r.stdout)
    conferir("formato proprio: a pendencia da fiacao nao segura a versao", "versao gravada" in r.stdout)
    # Trava: o kit poe o onFailure block, e sem ele a trava que falha libera a chamada
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"command": "\"$CLAUDE_PROJECT_DIR/.claude/g.sh\"", "onFailure": "block"}]}]}}))
    escrever(f"{p2}/.claude/settings.json", json.dumps(sem_stop, indent=2) + "\n")
    r = rodar2()
    conferir("trava sem onFailure block: pendencia no diagnostico, sem escrever",
             "trava sem a forma que barra, .claude/g.sh em PreToolUse" in r.stdout and r.returncode == 1
             and json.loads(ler(f"{p2}/.claude/settings.json")) == sem_stop)
    r = rodar2("--aplicar")
    barra = json.loads(json.dumps(sem_stop))
    barra["hooks"]["PreToolUse"][0]["hooks"][0]["onFailure"] = "block"
    conferir("aplicar: a trava ganha o onFailure block, e o resto fica",
             "trava com a forma que barra, .claude/g.sh em PreToolUse" in r.stdout
             and json.loads(ler(f"{p2}/.claude/settings.json")) == barra and rodar2().returncode == 0)
    escrever(f"{p2}/.claude/settings.json", json.dumps(sem_stop, indent=4) + "\n")
    conferir("formato proprio: a trava fica para a mao, com o campo a colar",
             'no hook de .claude/g.sh em hooks.PreToolUse: "onFailure": "block"' in rodar2("--aplicar").stdout)
    # Allow: o settings.json e instancia, e o allow da peca que o projeto tem nao chegava a ele
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"permissions": {"allow": [
        "Bash(sh .claude/g.sh:*)", "Bash(node .opencode/c.js)", "Bash(ls:*)"]}}))
    atr = {"attribution": {"commit": "", "pr": ""}}

    def com_allow(allow, **perm):
        cfg = dict(atr, permissions=dict(perm, allow=allow))
        escrever(f"{p2}/.claude/settings.json", json.dumps(cfg, indent=2) + "\n")
        return cfg
    antes = com_allow(["Bash(node .opencode/c.js)", "Bash(meu:*)"])
    r = rodar2()
    conferir("allow do kit sem entrada, com a peca no projeto: pendencia no diagnostico, sem escrever",
             'falta o allow do kit para .claude/g.sh; o --aplicar poe "Bash(sh .claude/g.sh:*)"' in r.stdout
             and r.returncode == 1 and json.loads(ler(f"{p2}/.claude/settings.json")) == antes)
    conferir("allow do kit que nao cita peca do manifesto nao vira pendencia", "Bash(ls:*)" not in r.stdout)
    r = rodar2("--aplicar")
    conferir("aplicar: o allow devido entra no fim, e o resto fica, inclusive o do kit cuja peca ficou fora",
             'allow do kit posto, "Bash(sh .claude/g.sh:*)"' in r.stdout and "c.js" not in r.stdout
             and json.loads(ler(f"{p2}/.claude/settings.json"))
             == dict(atr, permissions={"allow": ["Bash(node .opencode/c.js)", "Bash(meu:*)", "Bash(sh .claude/g.sh:*)"]}))
    conferir("aplicar: com o allow em dia, nada fica pendente", rodar2().returncode == 0)

    def limpo():  # sem linha de allow e saida 0: um atualizar que quebra tambem nao imprime allow
        r = rodar2()
        return "allow" not in r.stdout and r.returncode == 0
    for forma in ("Bash(sh .claude/g.sh)", "Bash(sh ./.claude/g.sh *)", 'Bash(sh "$CLAUDE_PROJECT_DIR/.claude/g.sh")',
                  f"Bash(sh {p2}/.claude/g.sh:*)", "Bash(sh .claude/g.sh*)"):
        com_allow([forma])
        conferir(f"allow em outra forma, que cita a mesma peca, conta como posto: {forma}",
                 limpo())
    for forma in ("Bash(sh:*)", "Bash(sh .claude/*)", "Bash", "Bash(*)"):
        com_allow([forma])
        conferir(f"allow mais amplo, que alcanca o script, conta como posto: {forma}", limpo())
    com_allow(["Bash(python3:*)", "Edit(.claude/g.sh)"])
    conferir("allow amplo de outro comando, ou de outra ferramenta, nao alcanca o script",
             "falta o allow do kit para .claude/g.sh" in rodar2().stdout)
    com_allow([], deny=["Bash(sh:*)"])
    conferir("deny amplo que alcanca o script e recusa, e o allow nao entra", limpo())
    com_allow([], ask=["Bash(sh ./.claude/g.sh)"])
    conferir("peca que o projeto pos em ask, com ./, nao volta ao allow", limpo())
    com_allow([], deny=["Bash(sh .claude/g.sh:*)"])
    conferir("peca que o projeto pos em deny nao volta ao allow", limpo())
    com_allow([], deny=["Edit(.claude/g.sh)"])
    conferir("deny de outra ferramenta nao recusa o allow do Bash",
             'falta o allow do kit para .claude/g.sh' in rodar2().stdout)
    escrever(f"{p2}/.claude/settings.json", json.dumps(atr, indent=2) + "\n")
    rodar2("--aplicar")
    conferir("settings sem permissions: o --aplicar cria o allow",
             json.loads(ler(f"{p2}/.claude/settings.json")) == dict(atr, permissions={"allow": ["Bash(sh .claude/g.sh:*)"]}))
    com_allow([])
    os.remove(f"{p2}/.claude/g.sh")
    r = rodar2()
    conferir("peca que falta: o allow espera a copia", "allow" not in r.stdout)
    r = rodar2("--aplicar")
    conferir("aplicar: a peca que faltava chega com o allow na mesma volta",
             os.path.exists(f"{p2}/.claude/g.sh") and 'allow do kit posto, "Bash(sh .claude/g.sh:*)"' in r.stdout)
    com_allow([])
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"], "opcionais": {"custo": False}}))
    conferir("opcional desligado, com a peca ainda no disco: nao deve allow", "allow" not in rodar2().stdout)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    # Pergunta do kit: o settings.json pede antes de gravar o .mcp.json, o opencode.json e o opencode.jsonc
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"permissions": {"ask": [
        "Edit(.mcp.json)", "Edit(opencode.json)", "Edit(opencode.jsonc)"]}}))
    antes_perg = dict(atr, permissions={"allow": ["Edit(.mcp.json)", "Edit", "Bash(meu:*)"], "deny": ["Read(**/vendor/**)"]})
    escrever(f"{p2}/.claude/settings.json", json.dumps(antes_perg, indent=2) + "\n")
    r = rodar2()
    conferir("pergunta do kit: o allow do projeto nao a dispensa, e cada uma das tres e pendencia",
             all(f'falta a pergunta do kit para {d}; o --aplicar poe "Edit({d})"' in r.stdout
                 for d in (".mcp.json", "opencode.json", "opencode.jsonc"))
             and r.returncode == 1 and json.loads(ler(f"{p2}/.claude/settings.json")) == antes_perg)
    rodar2("--aplicar")
    conferir("as três regras de pergunta entram no settings.json de quem já instalou, e o resto fica igual",
             json.loads(ler(f"{p2}/.claude/settings.json")) == dict(atr, permissions={
                 "allow": ["Edit(.mcp.json)", "Edit", "Bash(meu:*)"], "deny": ["Read(**/vendor/**)"],
                 "ask": ["Edit(.mcp.json)", "Edit(opencode.json)", "Edit(opencode.jsonc)"]}) and rodar2().returncode == 0)
    escrever(f"{p2}/.claude/settings.json", json.dumps(dict(atr, permissions={
        "ask": ["Edit(opencode.json)"], "deny": ["Edit(opencode.jsonc)"]}), indent=2) + "\n")
    r = rodar2()
    conferir("pergunta que o projeto põe em ask ou em deny nao volta: as outras, sim",
             "para .mcp.json; o --aplicar" in r.stdout and "para opencode.json; o --aplicar" not in r.stdout
             and "para opencode.jsonc; o --aplicar" not in r.stdout)
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"permissions": {"allow": [
        "Bash(sh .claude/g.sh:*)", "Bash(node .opencode/c.js)", "Bash(ls:*)"]}}))
    escrever(f"{p2}/.claude/settings.json", json.dumps(dict(atr, permissions={"allow": []}), indent=2) + "\n")
    proprio = json.dumps(dict(atr, permissions={"allow": []}), indent=4) + "\n"
    escrever(f"{p2}/.claude/settings.json", proprio)
    r = rodar2("--aplicar")
    conferir("formato proprio: o allow fica para a mao, com o trecho exato a colar",
             ler(f"{p2}/.claude/settings.json") == proprio and r.returncode == 1
             and 'colar em permissions.allow: "Bash(sh .claude/g.sh:*)"' in r.stdout)
    conferir("formato proprio: a pendencia do allow nao segura a versao", "versao gravada" in r.stdout)
    os.remove(f"{kit}/pecas/claude/settings.json")

    # O deny das peças da trava: o --aplicar põe a que o deny do projeto não cobre, e a que ele cobre fica como está
    escrever(f"{kit}/pecas/claude/settings.json", json.dumps({"permissions": {"deny": [
        "Edit(**/.claude/guarda.json)", "Edit(**/.opencode/plugins/safety-net.js)"]}}))
    escrever(f"{p2}/.claude/settings.json", json.dumps(dict(atr, permissions={"deny": ["Edit(**/.claude/**)"]}), indent=2) + "\n")
    r = rodar2()
    conferir("deny das peças: a que o deny do projeto não cobre falta, e a que ele cobre não aparece",
             'falta a proteção do kit para **/.opencode/plugins/safety-net.js; o --aplicar poe "Edit(**/.opencode/plugins/safety-net.js)"'
             in r.stdout and "guarda.json" not in r.stdout)
    rodar2("--aplicar")
    conferir("deny das peças: o --aplicar acrescenta a que falta, e o resto do deny fica igual",
             json.loads(ler(f"{p2}/.claude/settings.json"))["permissions"]["deny"]
             == ["Edit(**/.claude/**)", "Edit(**/.opencode/plugins/safety-net.js)"] and rodar2().returncode == 0)
    os.remove(f"{kit}/pecas/claude/settings.json")

    # opencode 2.x na maquina: o plugin do kit e da API da 1.x e sumiria sem erro
    fb = os.path.join(tmp, "bin")
    escrever(f"{fb}/opencode", "#!/bin/sh\necho 2.3.0\n", exe=True)
    env_bin = {**env, "PATH": fb + os.pathsep + env["PATH"]}
    env_bin.pop("PRUMO_SEM_DETECCAO", None)  # a versão do opencode é lida de verdade; o PRUMO_SEM_DETECCAO a zera
    rodar3 = lambda: subprocess.run([sys.executable, os.path.join(kit, "atualizar.py")], cwd=p2, env=env_bin,
                                    capture_output=True, text=True)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude", "opencode"]}))
    r = rodar3()
    conferir("opencode 2.x onde o opencode vale: pendencia", "ambiente  OpenCode 2.3.0" in r.stdout and r.returncode == 1)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    conferir("opencode 2.x onde o opencode nao vale: calado", "ambiente" not in rodar3().stdout)
    escrever(f"{fb}/opencode", "#!/bin/sh\necho 1.19.5\n", exe=True)
    escrever(f"{p2}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude", "opencode"]}))
    conferir("opencode 1.x: calado", "ambiente" not in rodar3().stdout)

    # Ajuste que nao e copia nao segura a versao: um settings de formato proprio avisava e prendia a
    # versao para sempre, com o aviso-kit dizendo "versao desconhecida" num projeto em dia
    p3 = os.path.join(tmp, "proj3")
    for d in ("spec/_fontes", ".claude"):
        os.makedirs(os.path.join(p3, d))
    escrever(f"{p3}/.claude/settings.json", json.dumps({"a": 1}, indent=4) + "\n")
    escrever(f"{p3}/.claude/n.sh", "nucleo\n")  # a marca do Claude: o settings.json, de sinal runtime, nao conta
    r3 = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--aplicar"], cwd=p3, env=env,
                        capture_output=True, text=True)
    conferir("ajuste de atribuicao nao segura a versao: copias em dia gravam, e ainda sai 1",
             r3.returncode == 1 and "atribuicao a mao" in r3.stdout and "versao gravada" in r3.stdout
             and json.loads(ler(f"{p3}/spec/_fontes/kit.json") or "{}").get("versao"))

    # A tabela de preco nao e da atualizacao: quem a escreve e o aviso-consumo, na primeira conversa
    pp = os.path.join(tmp, "proj-precos")
    escrever(f"{pp}/.claude/medir-consumo.py", "medidor\n")
    escrever(f"{pp}/spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}))
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py")], cwd=pp, env=env,
                       capture_output=True, text=True)
    conferir("medidor sem precos.json: o fim nao cobra a tabela",
             "Traceback" not in r.stderr and "kit" in r.stdout and "precos.json" not in r.stdout)

    # --- kit.json invalido: nao se regrava o que nao se conseguiu ler ---
    pbad = os.path.join(tmp, "kit-json-ruim")
    os.makedirs(os.path.join(pbad, "spec", "_fontes"))
    for nome, texto in (("json quebrado", "{quebrado\n"), ("lista", "[]\n"), ("nulo", "null\n"),
                        ("vazio", "\n")):
        escrever(f"{pbad}/spec/_fontes/kit.json", texto)
        for modo in ((), ("--aplicar",)):
            r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", pbad, *modo],
                               cwd=pbad, env=env, capture_output=True, text=True)
            conferir(f"kit.json {nome} ({'aplicar' if modo else 'diagnostico'}): sai 1, avisa e nao regrava",
                     r.returncode == 1 and "corrija ou apague" in r.stderr
                     and ler(f"{pbad}/spec/_fontes/kit.json") == texto)
    os.remove(f"{pbad}/spec/_fontes/kit.json")
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--projeto", pbad],
                       cwd=pbad, env=env, capture_output=True, text=True)
    conferir("kit.json ausente continua sendo projeto novo, sem erro de leitura",
             "corrija ou apague" not in r.stderr)

    # --- aposentadas: o arquivo que o kit entregou e deixou de ter, ou renomeou ---
    # O kit entrega ap/antigo.txt, ap/editado.txt (numa pasta) e solo.txt (peca solta), e um projeto novo os
    # recebe do proprio kit. Depois o kit os aposenta (antigo vira novo.txt) e declara os tres no maquina.json,
    # mais o o.txt, que e peca viva: a declaracao enganada nao pode apagar peca de hoje.
    def blob_de(texto):
        dados = texto.encode()
        return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()

    def manifesto_do_kit(**mudancas):
        dados = json.loads(ler(f"{fonte}/maquina.json"))
        dados.update(mudancas)
        escrever(f"{fonte}/maquina.json", json.dumps(dados))
        return dados

    escrever(f"{fonte}/ap/antigo.txt", "antigo v1\n")
    escrever(f"{fonte}/ap/editado.txt", "editado v1\n")
    escrever(f"{fonte}/solo.txt", "solo\n")
    entrega = [{"origem": "ap", "destino": "spec/_fontes/ap", "sinal": "spec", "grupo": "ap"},
               {"origem": "solo.txt", "destino": "spec/_fontes/solo.txt", "sinal": "spec", "grupo": "solo"}]
    pecas_v4 = manifesto_do_kit()["pecas"] + entrega
    manifesto_do_kit(pecas=pecas_v4)
    commitar("v4: entrega as que serao aposentadas")
    P_NOVO = os.path.join(tmp, "ap-base-ok")
    os.makedirs(f"{P_NOVO}/spec/_fontes")
    r = subprocess.run([sys.executable, os.path.join(kit, "atualizar.py"), "--aplicar"], cwd=P_NOVO, env=env,
                       capture_output=True, text=True)
    conferir("aposentadas: o projeto novo recebe do kit os tres arquivos e fica em dia",
             r.returncode == 0 and ler(f"{P_NOVO}/spec/_fontes/ap/antigo.txt") == "antigo v1\n"
             and ler(f"{P_NOVO}/spec/_fontes/solo.txt") == "solo\n")
    VERSAO_ANTES = json.loads(ler(f"{P_NOVO}/spec/_fontes/kit.json")).get("versao")  # no clone, o describe do v4
    P_EDITADO = os.path.join(tmp, "ap-base-editado")
    shutil.copytree(P_NOVO, P_EDITADO, symlinks=True)
    escrever(f"{P_EDITADO}/spec/_fontes/ap/editado.txt", "editado v1\nlocal\n")
    P_LINK = os.path.join(tmp, "ap-base-link")
    shutil.copytree(P_NOVO, P_LINK, symlinks=True)
    escrever(f"{P_LINK}/fora.txt", "solo\n")  # o mesmo conteudo que o kit entregou, mas por um link
    os.remove(f"{P_LINK}/spec/_fontes/solo.txt")
    os.symlink(f"{P_LINK}/fora.txt", f"{P_LINK}/spec/_fontes/solo.txt")

    git(fonte, "mv", "ap/antigo.txt", "ap/novo.txt")
    git(fonte, "rm", "-q", "ap/editado.txt", "solo.txt")
    manifesto_do_kit(pecas=pecas_v4[:-1], aposentadas=[
        {"destino": "spec/_fontes/ap/antigo.txt", "entregues": [blob_de("antigo v1\n")], "motivo": "virou novo.txt"},
        {"destino": "spec/_fontes/ap/editado.txt", "entregues": [blob_de("editado v1\n")], "motivo": "saiu"},
        {"destino": "spec/_fontes/solo.txt", "entregues": [blob_de("solo\n")], "motivo": "saiu"},
        {"destino": "spec/_fontes/o.txt", "entregues": [blob_de("o\n")], "motivo": "declaracao enganada"}])
    commitar("v5: aposenta", "v0.4.0")
    APOSENTADAS = ("spec/_fontes/ap/antigo.txt", "spec/_fontes/ap/editado.txt", "spec/_fontes/solo.txt")
    contador = []

    def projeto_de(base):
        alvo = os.path.join(tmp, "ap-%d" % len(contador))
        contador.append(alvo)
        shutil.copytree(base, alvo, symlinks=True)
        return alvo

    def casos_das_aposentadas(kit_a_rodar):
        """Os casos contra o kit dado: [(nome, ok)]. O mesmo roteiro roda no kit real e em cada mutante dele."""
        achados = []

        def caso(nome, ok):
            achados.append(("aposentadas: " + nome, bool(ok)))

        def atualizar_em(alvo, *args):
            return subprocess.run([sys.executable, os.path.join(kit_a_rodar, "atualizar.py"), *args], cwd=alvo,
                                  env=env, capture_output=True, text=True)

        def versao_de(alvo):
            return json.loads(ler(f"{alvo}/spec/_fontes/kit.json") or "{}").get("versao")

        intacto = projeto_de(P_NOVO)
        antes_do_diagnostico = foto(intacto)
        r = atualizar_em(intacto)
        caso("o diagnostico nomeia o que o kit tirou, sai 1 e nao escreve nada",
             r.returncode == 1 and foto(intacto) == antes_do_diagnostico
             and all(f"aposentada {c}" in r.stdout for c in APOSENTADAS) and "aposentada spec/_fontes/o.txt" not in r.stdout)
        r = atualizar_em(intacto, "--aplicar")
        caso("o --aplicar apaga o que esta como o kit entregou, e o relatorio o nomeia como retirada",
             not any(os.path.lexists(f"{intacto}/{c}") for c in APOSENTADAS)
             and all(f"retirada  {c}" in r.stdout for c in APOSENTADAS))
        caso("a que o kit renomeou chega com o nome novo", ler(f"{intacto}/spec/_fontes/ap/novo.txt") == "antigo v1\n")
        caso("a peca viva que a declaracao cita por engano nao e apagada", ler(f"{intacto}/spec/_fontes/o.txt") == "o\n")
        caso("sem arquivo aposentado pendente, o projeto fica em dia e a versao e gravada",
             r.returncode == 0 and versao_de(intacto) == "v0.4.0" and "versao gravada: v0.4.0" in r.stdout)
        em_dia = foto(intacto)
        r = atualizar_em(intacto, "--aplicar")
        caso("a segunda atualizacao nao muda nada", foto(intacto) == em_dia and r.returncode == 0
             and "retirada" not in r.stdout and "aposentada" not in r.stdout)

        editado = projeto_de(P_EDITADO)
        r = atualizar_em(editado, "--aplicar")
        caso("a editada pela pessoa fica, com o que ela escreveu, e o resto sai",
             ler(f"{editado}/spec/_fontes/ap/editado.txt") == "editado v1\nlocal\n"
             and not os.path.lexists(f"{editado}/spec/_fontes/ap/antigo.txt")
             and not os.path.lexists(f"{editado}/spec/_fontes/solo.txt"))
        caso("o relatorio nomeia a editada como sobra que o kit aposentou, e o --trocar a apaga",
             "sobra     spec/_fontes/ap/editado.txt" in r.stdout and "o kit aposentou este arquivo, mas" in r.stdout
             and "--trocar spec/_fontes/ap/editado.txt troca" in r.stdout)
        caso("com a editada pendente, sai 1 e a versao nao avanca", r.returncode == 1 and versao_de(editado) == VERSAO_ANTES != "v0.4.0")
        parado = foto(editado)
        atualizar_em(editado, "--aplicar")
        caso("repetir com a editada pendente nao muda nada", foto(editado) == parado)
        r = atualizar_em(editado, "--trocar", "spec/_fontes/ap/editado.txt")
        caso("o --trocar apaga a editada, com backup, e a versao avanca",
             not os.path.lexists(f"{editado}/spec/_fontes/ap/editado.txt") and "backup" in r.stdout
             and r.returncode == 0 and versao_de(editado) == "v0.4.0")

        com_link = projeto_de(P_LINK)
        r = atualizar_em(com_link, "--aplicar")
        caso("o link com o conteudo do kit nao e arquivo dele: fica, e e sobra",
             os.path.islink(f"{com_link}/spec/_fontes/solo.txt")
             and "sobra     spec/_fontes/solo.txt" in r.stdout and r.returncode == 1)

        def virar_link(trecho, para_dentro=False):
            """Um projeto novo em que `trecho` (uma pasta) vira link: para uma pasta fora do projeto, ou para
            uma dentro dele. Devolve (projeto, onde a pasta passou a morar)."""
            alvo = projeto_de(P_NOVO)
            mora = f"{alvo}/_interno" if para_dentro else f"{alvo}-fora"
            os.makedirs(mora)
            os.rename(f"{alvo}/{trecho}", f"{mora}/x")
            os.symlink(f"{mora}/x", f"{alvo}/{trecho}")
            return alvo, f"{mora}/x"

        for onde, trecho, de_fora in (("na pasta-mae", "spec/_fontes/ap", {"antigo.txt": "antigo v1\n", "editado.txt": "editado v1\n"}),
                                      ("no meio do caminho", "spec/_fontes", {"ap/antigo.txt": "antigo v1\n", "ap/editado.txt": "editado v1\n",
                                                                           "solo.txt": "solo\n"})):
            com_pasta_link, fora = virar_link(trecho)

            def fora_intacto():
                return all(ler(f"{fora}/{c}") == v for c, v in de_fora.items())

            r = atualizar_em(com_pasta_link)
            caso(f"o link {onde} que leva para fora do projeto: o diagnostico diz sobra, nao aposentada",
                 "sobra     spec/_fontes/ap/antigo.txt" in r.stdout and "aposentada spec/_fontes/ap/antigo.txt" not in r.stdout)
            r = atualizar_em(com_pasta_link, "--aplicar")
            caso(f"o link {onde} que leva para fora do projeto: o --aplicar nao apaga fora dele e sai 1",
                 fora_intacto() and "retirada  spec/_fontes/ap/antigo.txt" not in r.stdout and r.returncode == 1)
            atualizar_em(com_pasta_link, "--trocar", "spec/_fontes/ap/antigo.txt")
            caso(f"o link {onde} que leva para fora do projeto: nem o --trocar apaga fora dele",
                 fora_intacto())

        dentro, mora = virar_link("spec/_fontes/ap", para_dentro=True)
        atualizar_em(dentro, "--aplicar")
        caso("o link numa pasta do caminho que fica dentro do projeto continua apagando",
             not os.path.lexists(f"{mora}/antigo.txt") and not os.path.lexists(f"{mora}/editado.txt"))
        return achados

    for nome, ok in casos_das_aposentadas(kit):
        conferir(nome, ok)

    # Mutantes: cada defeito do mecanismo, numa copia do kit, reprova ao menos um caso
    def mutante(arquivo, de, para):
        copia = os.path.join(tmp, "kit-mutante-%d" % len(contador))
        contador.append(copia)
        shutil.copytree(kit, copia, symlinks=True)
        texto = ler(f"{copia}/{arquivo}")
        if de not in texto:
            return None
        escrever(f"{copia}/{arquivo}", texto.replace(de, para, 1))
        return copia

    for nome, arquivo, de, para in (
            ("mecanismo desligado", "instalador/borda/diagnostico.py",
             'aposentados = aposentadas_no_projeto(proj, {os.path.normpath(i["destino"]) for i in itens})',
             "aposentados = []"),
            ("apaga tambem a editada", "instalador/nucleo/aposentadas.py",
             'return "aposentada" if blob_do_arquivo in entregues else "sobra"', 'return "aposentada"'),
            ("apaga a peca viva", "instalador/borda/diagnostico.py",
             'os.path.normpath(destino) in vivos or not os.path.lexists(destino)', "not os.path.lexists(destino)"),
            ("apaga o link", "instalador/borda/diagnostico.py",
             "comum = os.path.isfile(destino) and not os.path.islink(destino) and dentro_do_projeto(proj, destino)",
             "comum = os.path.isfile(destino)")):
        copia = mutante(arquivo, de, para)
        conferir(f"aposentadas, mutante ({nome}): o trecho se acha, e algum caso reprova",
                 copia is not None and not all(ok for _, ok in casos_das_aposentadas(copia)))


# O manifesto real: toda origem existe e esta no git do kit, destino nao se repete, sinal conhecido
if PACOTE:
    print(f"atualizar: {len(falhas)} falha(s) no modo pacote")
    sys.exit(1 if falhas else 0)
r = subprocess.run([sys.executable, os.path.abspath(__file__)], env={**os.environ, "ATUALIZAR_TESTE_PACOTE": "1"},
                   capture_output=True, text=True)
print(r.stdout, end="")
conferir("o roteiro inteiro, no modo pacote (kit sem .git, com historico/)", r.returncode == 0)

with open(os.path.join(AQUI, "maquina.json")) as f:
    reais = json.load(f)["pecas"]
versionados = set(subprocess.run(["git", "-C", AQUI, "ls-files"], capture_output=True, text=True).stdout.split())
sem_origem = [p["origem"] for p in reais
              if p["origem"] not in versionados and not any(v.startswith(p["origem"] + "/") for v in versionados)]
conferir("manifesto: toda origem versionada no kit" + (f" (faltam {sem_origem})" if sem_origem else ""), not sem_origem)
destinos = [p["destino"] for p in reais]
conferir("manifesto: destino unico", len(destinos) == len(set(destinos)))
sys.path.insert(0, AQUI)
from instalador.nucleo.aposentadas import declaradas as declaradas_do_kit  # noqa: E402
with open(os.path.join(AQUI, "maquina.json")) as f:
    aposentadas_reais = json.load(f).get("aposentadas", [])
validas = declaradas_do_kit({"aposentadas": aposentadas_reais})
conferir("manifesto: toda aposentada tem destino relativo, blobs validos e nao se repete",
         len(validas) == len(aposentadas_reais))
sem_blob = [h for blobs in validas.values() for h in blobs
            if subprocess.run(["git", "-C", AQUI, "cat-file", "-t", h], capture_output=True,
                              text=True).stdout.strip() != "blob"]
conferir("manifesto: todo blob entregue de aposentada e conteudo que o git do kit conhece"
         + (f" (desconhecidos: {sem_blob})" if sem_blob else ""), not sem_blob)
vivas = [d for d in validas
         if any(d == p["destino"] or (d.startswith(p["destino"] + "/")
                                      and os.path.exists(os.path.join(AQUI, p["origem"], d[len(p["destino"]) + 1:])))
                for p in reais)]
conferir("manifesto: nenhuma aposentada e caminho de peca de hoje" + (f" ({vivas})" if vivas else ""), not vivas)
_B = "a" * 40
_ruins = [None, "texto", {"entregues": [_B]}, {"destino": "x"}, {"destino": "x", "entregues": []},
          {"destino": "/abs/x", "entregues": [_B]}, {"destino": "../x", "entregues": [_B]},
          {"destino": "a/../../x", "entregues": [_B]}, {"destino": "x", "entregues": ["curto"]},
          {"destino": "x", "entregues": [_B.upper()]}, {"destino": "x", "entregues": [_B, 7]}]
conferir("aposentadas: so a declaracao inteira entra, e a malformada nunca apaga nada",
         declaradas_do_kit({"aposentadas": _ruins + [{"destino": "d/./x", "entregues": [_B, "b" * 40]}]})
         == {"d/x": frozenset({_B, "b" * 40})}
         and declaradas_do_kit({}) == {} and declaradas_do_kit({"aposentadas": "x"}) == {} and declaradas_do_kit(None) == {})
from instalador.nucleo.aposentadas import estado_de as estado_da_aposentada  # noqa: E402
conferir("aposentadas: so o blob que o kit entregou e aposentada; outro conteudo, ou o que nao e arquivo comum, e sobra",
         estado_da_aposentada(_B, frozenset({_B})) == "aposentada"
         and estado_da_aposentada("b" * 40, frozenset({_B})) == "sobra" and estado_da_aposentada(None, frozenset({_B})) == "sobra")
conferir("manifesto: sinal conhecido", all(p["sinal"] in ("claude", "opencode", "spec", "hooks", "runtime") for p in reais))
conferir("manifesto: opcional conhecido, e a trava de comando destrutivo nunca e opcional",
         all(p.get("opcional") in (None, "custo", "rodape", "release") for p in reais)
         and all(not p.get("opcional") for p in reais if p["grupo"] == "safety-net"))
conferir("manifesto: trava, validador e receita sao core",
         all(p.get("core") for p in reais
             if p["grupo"] in ("safety-net", "frentes", "trava-pleno", "trava-aprovacao", "pecas/hooks/commit-msg")
             or p["origem"] in ("pecas/spec/SKILL.md", "pecas/spec/consumo/SKILL.md")))
pin = json.load(open(os.path.join(AQUI, "pecas", "opencode", "package.json")))["dependencies"]["@opencode-ai/plugin"]
conferir("opencode: o plugin fica numa versao exata da linha 1.x", re.fullmatch(r"1\.\d+\.\d+", pin) is not None)
roteiros = "".join(open(os.path.join(AQUI, d)).read() for d in ("ATUALIZAR.md", "COMO-REPLICAR.md"))
duplicadas = [p["origem"] for p in reais if f'cp "$K/{p["origem"]}"' in roteiros or f'"$K/{p["origem"]}|' in roteiros]
conferir("lista unica: nenhum roteiro copia a mao uma peca do manifesto" + (f" ({duplicadas})" if duplicadas else ""),
         not duplicadas)

# A busca do kit: a mesma linha em todo bloco dos roteiros e das skills, e ela funciona. O kit se acha
# por PRUMO ou subindo a partir do projeto ate a pasta com prumo/ (ou .prumo/) dentro.
BUSCA = ('K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do '
         '[ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}')
blocos_k = {d: [l.strip() for l in open(os.path.join(AQUI, d), encoding="utf-8") if l.strip().startswith("K=")]
            for d in ("ATUALIZAR.md", "COMO-REPLICAR.md", "skills/ambiente-ia/SKILL.md", "pecas/spec/consumo/SKILL.md")}
conferir("busca do kit: todo bloco K= dos roteiros e das skills e a mesma linha",
         all(blocos_k.values()) and all(l == BUSCA for ls in blocos_k.values() for l in ls))
with tempfile.TemporaryDirectory() as tb:
    fundo = os.path.join(tb, "projetos", "cliente", "app")
    os.makedirs(fundo)

    def achar(**env):
        e = {k: v for k, v in os.environ.items() if k not in ("PRUMO", "PWD")}
        e.update(env)
        return subprocess.run(["sh", "-c", BUSCA + '; printf %s "$K"'], cwd=fundo, env=e, capture_output=True,
                              text=True).stdout
    conferir("busca do kit: sem kit, K fica vazio", achar() == "")
    for nome in ("prumo", ".prumo"):
        kit_b = os.path.join(tb, "projetos", nome)
        os.makedirs(kit_b)
        open(os.path.join(kit_b, "COMO-REPLICAR.md"), "w").close()
        conferir(f"busca do kit: acha {nome}/ subindo de um projeto em subpasta",
                 os.path.realpath(achar() or "/nada") == os.path.realpath(kit_b))
        shutil.rmtree(kit_b)
    conferir("busca do kit: PRUMO vence a convencao", achar(PRUMO="/outro/kit") == "/outro/kit")

# O kit em dia antes do roteiro: a mesma linha nos dois roteiros; clone limpo e atras avanca, e mudanca
# local no kit segura o pull, porque copia suja nao bate com versao nenhuma.
INICIO_PULL = 'if [ -z "$(git -C "$K" status'
pulls = [l.strip() for d in ("ATUALIZAR.md", "COMO-REPLICAR.md")
         for l in open(os.path.join(AQUI, d), encoding="utf-8") if l.strip().startswith(INICIO_PULL)]
conferir("kit em dia: os dois roteiros trazem o kit com a mesma linha", len(pulls) == 2 and pulls[0] == pulls[1])
with tempfile.TemporaryDirectory() as tp:
    orig, clone_p = os.path.join(tp, "origem"), os.path.join(tp, "clone")

    def g(cwd, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                       capture_output=True)
    os.makedirs(orig)
    g(orig, "init", "-q")
    g(orig, "commit", "-q", "--allow-empty", "-m", "a")
    subprocess.run(["git", "clone", "-q", orig, clone_p], check=True, capture_output=True)
    g(orig, "commit", "-q", "--allow-empty", "-m", "b")

    def puxar():
        return subprocess.run(["sh", "-c", 'K="$1"; ' + pulls[0], "sh", clone_p], capture_output=True,
                              text=True).stdout

    def topo(r):
        return subprocess.run(["git", "-C", r, "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    puxar()
    conferir("kit em dia: clone limpo e atras avanca", topo(clone_p) == topo(orig))
    g(orig, "commit", "-q", "--allow-empty", "-m", "c")
    with open(os.path.join(clone_p, "x"), "w") as fx:
        fx.write("x")
    g(clone_p, "add", "x")
    saida = puxar()
    conferir("kit em dia: com mudanca local no kit, nao puxa e diz por que",
             topo(clone_p) != topo(orig) and "mudança local" in saida)

# Experimento de atualizacao (criterio de aceite da F2): um projeto com as copias diretas da ultima
# tag e conteudo calibrado, atualizado pelo kit atual, com a camada dentro e fora do git e com um e
# dois runtimes. Conteudo nunca muda, a editada fica e aparece, e o resto fica igual ao kit.
def versao(t):
    return tuple(int(x) for x in t[1:].split("."))


# O experimento roda contra um clone do kit em HEAD: o atualizar.py recusa kit sujo em peca do
# manifesto, e o harness nao pode depender de a working tree de quem desenvolve estar limpa. O
# atualizar.py, o maquina.json, o pecas/claude/settings.json (a fiacao que ele confere) e os modulos do
# instalador/ atuais entram no clone, porque sao o que se testa (os do topo e os das camadas, que
# podem nao estar no HEAD ainda); nenhum deles e peca do manifesto, entao o clone segue limpo.
exp_tmp = tempfile.mkdtemp()
KITEXP = os.path.join(exp_tmp, "kit")
subprocess.run(["git", "clone", "-q", AQUI, KITEXP], check=True, capture_output=True)
_modulos = [os.path.join("instalador", m) for m in os.listdir(os.path.join(AQUI, "instalador"))
            if m.endswith((".py", ".json"))]  # o .json é o dado que os módulos leem
for _camada in ("nucleo", "borda", "tela"):
    _pasta = os.path.join("instalador", _camada)
    if os.path.isdir(os.path.join(AQUI, _pasta)):
        _modulos += [os.path.join(_pasta, m) for m in os.listdir(os.path.join(AQUI, _pasta)) if m.endswith(".py")]
for atual in ["atualizar.py", "maquina.json", "pecas/claude/settings.json"] + _modulos:
    os.makedirs(os.path.dirname(os.path.join(KITEXP, atual)), exist_ok=True)
    shutil.copy(os.path.join(AQUI, atual), os.path.join(KITEXP, atual))

tags = sorted((t for t in subprocess.run(["git", "-C", KITEXP, "tag", "--merged", "HEAD", "v*.*.*"],
                                         capture_output=True, text=True).stdout.split()), key=versao)
na_head = subprocess.run(["git", "-C", KITEXP, "tag", "--points-at", "HEAD"], capture_output=True, text=True).stdout.split()
anterior = (tags[-2] if len(tags) > 1 else None) if tags and tags[-1] in na_head else (tags[-1] if tags else None)
# Sem tag anterior so pode ser a primeira versao, num repositorio inteiro: clone raso perde as tags, e ai
# o experimento nao pode sumir calado. Na primeira versao ele nao tem de onde partir, e diz isso.
raso = subprocess.run(["git", "-C", AQUI, "rev-parse", "--is-shallow-repository"], capture_output=True,
                      text=True).stdout.strip() == "true"
primeira = anterior is None and not raso and all(t in na_head for t in tags)
conferir("experimento: ha tag anterior (no CI, o checkout precisa de fetch-depth 0)", anterior is not None or primeira)
if primeira:
    print("pulado experimento da versao anterior: primeira versao, sem tag antes dela; vale a partir da segunda tag")


def da_tag(origem):
    """Os arquivos da origem na tag anterior: (caminho relativo a origem, conteudo, executavel)."""
    r = subprocess.run(["git", "-C", KITEXP, "ls-tree", "-r", anterior, "--", origem], capture_output=True, text=True)
    for linha in r.stdout.splitlines():
        meta, caminho = linha.split("\t", 1)
        modo, _, obj = meta.split()
        dados = subprocess.run(["git", "-C", KITEXP, "cat-file", "blob", obj], capture_output=True).stdout
        yield os.path.relpath(caminho, origem) if caminho != origem else "", dados, modo == "100755"


def peca_de(cmd):
    """A peca que o comando cita: o que vem depois do $CLAUDE_PROJECT_DIR/, ate a aspa."""
    return cmd.split("$CLAUDE_PROJECT_DIR/")[1].split(chr(34))[0]


def hooks_de(cfg):
    """(evento, peca, hook) de cada hook de um settings.json."""
    return [(ev, peca_de(h["command"]), h) for ev, regras in cfg.get("hooks", {}).items() for r in regras
            for h in r["hooks"]]


def fiacao(cfg):
    """Pares (evento, peca) dos hooks: a fiacao se compara pela peca, porque o comando do hook que o
    kit liga e o do modelo (que confere a peca), e o da peca que o projeto ja tinha fica como estava."""
    return {(ev, peca) for ev, peca, _ in hooks_de(cfg)}


def travas(cfg):
    """Os pares (evento, peca) com o onFailure block: a trava que barra quando falha."""
    return {(ev, peca) for ev, peca, h in hooks_de(cfg) if h.get("onFailure") == "block"}


def comandos(cfg):
    """Os comandos de cada (evento, peca)."""
    achados = {}
    for ev, peca, h in hooks_de(cfg):
        achados.setdefault((ev, peca), set()).add(h["command"])
    return achados


# O projeto traz a fiacao da versao anterior, como o settings.json portado na instalacao dela: o
# --aplicar liga o hook que o kit ligou depois, e so ele, e poe nas travas o onFailure block.
SET_ANT = json.loads(next((d for _, d, _ in da_tag("pecas/claude/settings.json")), b"{}")) if anterior else {}
HOOKS_ANT = SET_ANT.get("hooks", {})
HOOKS_KIT = json.loads(ler(os.path.join(KITEXP, "pecas/claude/settings.json"))).get("hooks", {})
# O hook que o kit ligou depois da versao anterior: o do aviso-plano some da fiacao do projeto, que e o que
# o --aplicar liga, alem dos que o kit ligou depois da versao anterior (a trava-frente), e so eles.
SEM_PLANO = {ev: [dict(r, hooks=[h for h in r["hooks"] if ".claude/hooks/aviso-plano.py" not in h["command"]])
                  for r in regras] for ev, regras in HOOKS_ANT.items()}
HOOKS_PROJ = {ev: [r for r in regras if r["hooks"]] for ev, regras in SEM_PLANO.items()}
HOOKS_PROJ = {ev: regras for ev, regras in HOOKS_PROJ.items() if regras}
NOVOS = fiacao({"hooks": HOOKS_KIT}) - fiacao({"hooks": HOOKS_PROJ})
# O allow da versao anterior sem os do modulo de custo, o caso relatado: as pecas estao, os allows nao
CUSTO = [r for r in SET_ANT.get("permissions", {}).get("allow", []) if ".claude/medir-" in r or "aviso-lote.test" in r]
ALLOW_ANT = [r for r in SET_ANT.get("permissions", {}).get("allow", []) if r not in CUSTO]
# O allow que o kit ganhou depois da versao anterior (o do teste de uma peca nova, por exemplo): a peca nova
# chega no --aplicar e o allow dela entra junto, no fim, so onde o runtime dela esta. Sem isso a lista fica
# presa a tag, e cada peca nova com allow quebra o caso.
ALLOW_KIT = json.loads(ler(os.path.join(KITEXP, "pecas/claude/settings.json"))).get("permissions", {}).get("allow", [])
ALLOW_DEPOIS = [r for r in ALLOW_KIT if r not in ALLOW_ANT + CUSTO]
SETTINGS = {"x": 1, "hooks": HOOKS_PROJ, "permissions": {"allow": ALLOW_ANT}}
CONTEUDO = {"spec/produto.md": "# Produto calibrado\n", "CLAUDE.md": "# Projeto\n",
            ".claude/settings.json": json.dumps(SETTINGS, indent=2, ensure_ascii=False) + "\n",
            "spec/_fontes/kit.json": '{"rastreador": "nenhum"}\n'}
EDITADA = ".claude/skills/spec/SKILL.md"
# As regras do ambiente à parte só entram em projeto com grupo à parte: o último cenário é o dele.
DO_AMBIENTE = "Bash(npx @bsdesenv/prumo ambiente "
KIT_APARTE = json.dumps({"rastreador": "nenhum", "git": {"destinos": {g: "aparte" for g in (
    "spec", "planos", "agente", "instrucoes")}}}) + "\n"
for no_git, aparte in ((True, False), (False, False), (False, True)):
    for dois in ((True,) if aparte else (False, True)):
        cenario = f"camada {'no git' if no_git else 'fora do git'}, {'dois runtimes' if dois else 'so Claude Code'}" \
            + (", ambiente à parte" if aparte else "")
        conteudo = dict(CONTEUDO, **{"spec/_fontes/kit.json": KIT_APARTE}) if aparte else CONTEUDO
        if anterior is None:
            break
        with tempfile.TemporaryDirectory() as tmp:
            proj, home = os.path.join(tmp, "proj"), os.path.join(tmp, "home")
            for d in ("spec/_fontes/hooks", ".claude") + ((".opencode",) if dois else ()):
                os.makedirs(os.path.join(proj, d))
            for p in reais:
                if p["destino"].startswith("$MEM/") or (p["sinal"] == "opencode" and not dois):
                    continue
                for rel, dados, exe in da_tag(p["origem"]):
                    destino = os.path.join(proj, p["destino"], rel) if rel else os.path.join(proj, p["destino"])
                    os.makedirs(os.path.dirname(destino), exist_ok=True)
                    with open(destino, "wb") as f:
                        f.write(dados)
                    os.chmod(destino, 0o755 if exe else 0o644)
            for c, texto in conteudo.items():
                escrever(os.path.join(proj, c), texto)
            escrever(os.path.join(proj, EDITADA), ler(os.path.join(KITEXP, "pecas/spec/SKILL.md")) + "convencao do projeto\n")
            editada = ler(os.path.join(proj, EDITADA))
            git(tmp, "init", "-q", proj)
            if not no_git:
                escrever(os.path.join(proj, ".gitignore"), ".claude/\n.opencode/\nspec/\nCLAUDE.md\n")
            git(proj, "add", "-A")
            git(proj, "commit", "-qm", "projeto na versao anterior")
            env_exp = {**os.environ, "HOME": home}
            cmd = [sys.executable, os.path.join(KITEXP, "atualizar.py"), "--aplicar"]
            r = subprocess.run(cmd, cwd=proj, env=env_exp, capture_output=True, text=True)
            em_dia = all(ler(os.path.join(proj, p["destino"])) == ler(os.path.join(KITEXP, p["origem"]))
                         for p in reais if os.path.isfile(os.path.join(KITEXP, p["origem"]))
                         and not p["destino"].startswith("$MEM/") and p["destino"] != EDITADA
                         and (dois or p["sinal"] != "opencode"))
            aplicadas = int((re.search(r"aplicado: (\d+)", r.stdout) or [0, 0])[1])
            conferir(f"{cenario}: o resto da maquina fica igual ao kit ({aplicadas} pecas trocadas)",
                     em_dia and aplicadas > 0)
            final = json.loads(ler(os.path.join(proj, ".claude/settings.json")))
            conferir(f"{cenario}: o conteudo calibrado nao muda, e o settings.json ganha so o attribution vazio, os hooks e os allows do kit",
                     all(ler(os.path.join(proj, c)) == t for c, t in conteudo.items()
                         if c not in ("spec/_fontes/kit.json", ".claude/settings.json"))
                     and {k: v for k, v in final.items() if k not in ("hooks", "permissions")}
                     == {"x": 1, "attribution": {"commit": "", "pr": ""}, "env": {
                         "CLAUDE_CODE_RETRY_WATCHDOG": "1", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "19800000",
                         "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "600000"}}
                     and fiacao(final) == fiacao({"hooks": HOOKS_KIT}) and travas(final) == travas({"hooks": HOOKS_KIT}))
            allow = final.get("permissions", {}).get("allow", [])
            # O projeto tem as pecas do medidor sem o allow delas: o --aplicar poe os tres, no fim, e
            # nenhuma regra sai, nem a da instancia que a simulacao nao copia
            # e os que o kit ganhou depois da tag entram atras deles, so com o runtime da peca presente
            depois = [r for r in ALLOW_DEPOIS
                      if (dois or not any(p["sinal"] == "opencode" and p["destino"] in r for p in reais))
                      and (aparte or not r.startswith(DO_AMBIENTE))]
            if aparte:
                conferir(f"{cenario}: os quatro comandos do ambiente entram no allow",
                         sorted(r for r in allow if r.startswith(DO_AMBIENTE))
                         == sorted(DO_AMBIENTE + c + ")" for c in ("receber", "salvar", "enviar", "estado")))
            conferir(f"{cenario}: os allows do medidor, que faltavam com as pecas no projeto, entram, e nada sai",
                     len(CUSTO) == 3 and allow == ALLOW_ANT + CUSTO + depois
                     and r.stdout.count("allow do kit posto") == len(CUSTO) + len(depois)
                     and all(r.stdout.count(f'allow do kit posto, "{x}"') == 1 for x in CUSTO + depois))
            conferir(f"{cenario}: hook que o kit ligou depois da versao anterior entra ligado, e so ele",
                     NOVOS and all(f"fiacao ligada, {peca} em {ev}" in r.stdout for ev, peca in NOVOS)
                     and r.stdout.count("fiacao ligada") == len(NOVOS) and "sem fiacao" not in r.stdout)
            # A peca que o projeto ja tinha nao migra: o comando da 1.4.0 segue como estava, que roda
            # porque a peca esta no disco. O hook que o kit liga entra no formato do modelo, que confere.
            ant, kit_cmds, fim_cmds = comandos({"hooks": HOOKS_PROJ}), comandos({"hooks": HOOKS_KIT}), comandos(final)
            conferir(f"{cenario}: o comando da peca que o projeto ja tinha fica como estava, e o da fiacao nova e o do modelo",
                     ant and all(fim_cmds[k] == ant[k] for k in ant)
                     and all(fim_cmds[k] == kit_cmds[k] for k in NOVOS) and "comando que barra trocado" not in r.stdout)
            conferir(f"{cenario}: a editada fica e aparece, e a versao nao e gravada",
                     ler(os.path.join(proj, EDITADA)) == editada and r.returncode == 1 and f"editada   {EDITADA}" in r.stdout
                     and {k: v for k, v in json.loads(ler(os.path.join(proj, "spec/_fontes/kit.json"))).items()
                          if k != "porta"} == json.loads(conteudo["spec/_fontes/kit.json"])
                     and json.loads(ler(os.path.join(proj, "spec/_fontes/kit.json"))).get("porta")
                     == ("npm" if PACOTE else "clone"))
            conferir(f"{cenario}: runtime ausente nao ganha peca", dois or not os.path.exists(os.path.join(proj, ".opencode")))
            escrever(os.path.join(proj, EDITADA), ler(os.path.join(KITEXP, "pecas/spec/SKILL.md")))
            r = subprocess.run(cmd, cwd=proj, env=env_exp, capture_output=True, text=True)
            gravado = json.loads(ler(os.path.join(proj, "spec/_fontes/kit.json")) or "{}")
            conferir(f"{cenario}: resolvida a editada, fica em dia sem portar o settings.json e grava a versao sem perder as respostas",
                     r.returncode == 0 and gravado.get("versao", "").startswith("v") and gravado.get("rastreador") == "nenhum")

# O comando que barra: o do formato antigo que cita peca fora (opcional desligado) troca para o do modelo, que
# confere a peca, e o resto do arquivo nao muda, nem os allows das pecas ausentes. Roda contra a copia do
# kit em HEAD, com a fiacao de antes da 1.4.1 (so a execucao) no settings.json do projeto. Essa fiacao sai do
# proprio modelo, sem o teste que confere a peca, e nunca da tag anterior: num commit sem tag depois de uma
# versao que ja corrigiu o comando, a tag anterior traz o comando novo, e o bloco fica sem o que acusar.
FORA_OPC = {p["destino"] for p in reais if p.get("opcional") in ("custo", "rodape")}
KIT_CFG = json.loads(ler(os.path.join(KITEXP, "pecas/claude/settings.json")))
DESLIGA = '{"runtimes": ["claude"], "opcionais": {"custo": false, "rodape": false}}\n'
ALLOW_FORA = [r for r in KIT_CFG.get("permissions", {}).get("allow", [])
              if any(f in r for f in FORA_OPC | {"aviso-lote.test", ".claude/medir-"})]
# O teste que confere a peca, na frente do comando do modelo: o da peca opcional sai calado (exit 0), e o da
# trava barra (exit 2). Sem ele sobra so a execucao, que e a fiacao da 1.4.0, hook por hook.
CONFERE = re.compile(r'^\[ -f "\$CLAUDE_PROJECT_DIR/[^"]+" \] \|\| (?:exit 0|\{ .*?; exit 2; \}); ')


def so_execucao(cfg):
    """O settings.json com a fiacao de antes da 1.4.1: cada comando do modelo sem o teste que confere a peca."""
    velho = json.loads(json.dumps(cfg))
    for regras in velho.get("hooks", {}).values():
        for rg in regras:
            for h in rg["hooks"]:
                h["command"] = CONFERE.sub("", h["command"])
    velho["statusLine"]["command"] = CONFERE.sub("", velho["statusLine"]["command"])
    return velho


def com_orfaos(settings, aplicar=True):
    """Roda o atualizar num projeto so com o settings.json: (processo, settings.json depois)."""
    with tempfile.TemporaryDirectory() as t:
        pr = os.path.join(t, "proj")
        os.makedirs(os.path.join(pr, "spec/_fontes"))
        escrever(os.path.join(pr, ".claude/settings.json"), settings)
        escrever(os.path.join(pr, "spec/_fontes/kit.json"), DESLIGA)
        rr = subprocess.run([sys.executable, os.path.join(KITEXP, "atualizar.py")] + (["--aplicar"] if aplicar else []),
                            cwd=pr, env={**os.environ, "HOME": os.path.join(t, "home")}, capture_output=True, text=True)
        return rr, ler(os.path.join(pr, ".claude/settings.json"))


def canon(cfg):
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def so_fora(cfg, f):
    """Aplica f ao hook de cada peca fora: f(evento, hook)."""
    for ev, regras in cfg["hooks"].items():
        for rg in regras:
            for h in rg["hooks"]:
                if peca_de(h["command"]) in FORA_OPC:
                    f(ev, h)


antigo = so_execucao(KIT_CFG)
antigo["attribution"] = {"commit": "", "pr": ""}
do_kit = {(ev, peca): h["command"] for ev, peca, h in hooks_de(KIT_CFG)}
esperado = json.loads(json.dumps(antigo))
so_fora(esperado, lambda ev, h: h.update(command=do_kit[(ev, peca_de(h["command"]))]))
esperado["statusLine"]["command"] = KIT_CFG["statusLine"]["command"]
n_fora = []
so_fora(antigo, lambda ev, h: n_fora.append(1))
trocados = len(n_fora) + 1  # os hooks e o statusLine
rr, depois = com_orfaos(canon(antigo), aplicar=False)
conferir("comando que barra: no diagnostico, acusa o que o --aplicar troca, sai 1 e nao escreve",
         rr.returncode == 1 and depois == canon(antigo) and len(n_fora) >= 3
         and rr.stdout.count("o --aplicar troca o comando") == trocados)
rr, depois = com_orfaos(canon(antigo))
conferir("comando que barra: o --aplicar troca o antigo que cita peca fora para o do modelo, e o resto do arquivo nao muda",
         depois == canon(esperado) and rr.stdout.count("comando que barra trocado") == trocados
         and "hook aponta" not in rr.stdout)
conferir("comando que barra: os allows das pecas ausentes ficam",
         len(ALLOW_FORA) >= 3 and all(r in json.loads(depois)["permissions"]["allow"] for r in ALLOW_FORA))
r2, d2 = com_orfaos(depois)
conferir("comando que barra: o comando novo, que confere a peca, nao acusa nada: sai 0 e nao muda o arquivo",
         r2.returncode == 0 and d2 == depois and "hook que barra" not in r2.stdout and "hook aponta" not in r2.stdout)
# Em formato proprio: o comando que nao e o antigo do modelo, e o settings.json que nao e o canonico
proprio = json.loads(json.dumps(antigo))
so_fora(proprio, lambda ev, h: h.update(command=h["command"] + " --meu") if ev == "PostToolBatch" else None)
rr, depois = com_orfaos(canon(proprio))
conferir("comando que barra: em formato proprio, a saida da a linha e sai 1; o resto troca",
         rr.returncode == 1 and "hook aponta para peca fora, tirar a entrada: python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py\" --meu"
         in rr.stdout and '.claude/hooks/aviso-lote.py\\" --meu' in depois
         and rr.stdout.count("comando que barra trocado") == trocados - 1)
texto_proprio = json.dumps(antigo, indent=4, ensure_ascii=False) + "\n"
rr, depois = com_orfaos(texto_proprio)
conferir("comando que barra: com o settings.json em formato proprio, nao regrava, diz o comando a colar e sai 1",
         depois == texto_proprio and rr.returncode == 1
         and "porque o settings.json tem formato proprio: trocar o comando" in rr.stdout)
# O arquivo que falta no disco nao conta: a copia o traz, e o comando antigo funciona ate la
so_dentro = json.loads(json.dumps(antigo))
for regras in so_dentro["hooks"].values():
    for rg in regras:
        rg["hooks"] = [h for h in rg["hooks"] if peca_de(h["command"]) not in FORA_OPC]
so_dentro["hooks"] = {ev: [rg for rg in regras if rg["hooks"]] for ev, regras in so_dentro["hooks"].items()}
so_dentro["hooks"] = {ev: regras for ev, regras in so_dentro["hooks"].items() if regras}
del so_dentro["statusLine"]
rr, depois = com_orfaos(canon(so_dentro), aplicar=False)
conferir("comando que barra: a peca que falta no disco, mas que a copia traz, nao acusa",
         "hook que barra" not in rr.stdout and "hook aponta" not in rr.stdout and depois == canon(so_dentro)
         and "falta" in rr.stdout)

# O projeto so com OpenCode (V2): o sinal runtime traz a trava, o settings.json e a lista do projeto; o resto do
# Claude Code fica fora, e nenhum comando do settings.json barra por peca ausente. Roda contra o kit em HEAD.
TRAVA_RT = [p["destino"] for p in reais if p["sinal"] == "runtime" and p.get("trava")]
INST_RT = [".claude/settings.json", ".claude/guarda.json"]
FORA_CLAUDE = [".claude/hooks/trava-escrita.py", ".claude/hooks/aviso-plano.py", ".claude/statusline.py"]


def so_opencode(t, extra=None, nome="proj"):
    pr = os.path.join(t, nome)
    escrever(os.path.join(pr, "spec/_fontes/kit.json"), '{"runtimes": ["opencode"]}\n')
    os.makedirs(os.path.join(pr, ".opencode"))
    for c, texto in (extra or {}).items():
        escrever(os.path.join(pr, c), texto)
    return pr


def roda_kit(pr, t, *args):
    return subprocess.run([sys.executable, os.path.join(KITEXP, "atualizar.py"), *args], cwd=pr,
                          env={**os.environ, "HOME": os.path.join(t, "home")}, capture_output=True, text=True)


with tempfile.TemporaryDirectory() as t:
    pr = so_opencode(t)
    r = roda_kit(pr, t, "--aplicar")
    conferir("so OpenCode: instala com saida 0 e a trava, o settings.json e a lista do projeto entram",
             r.returncode == 0 and len(TRAVA_RT) == 4 and all(os.path.isfile(os.path.join(pr, d)) for d in TRAVA_RT + INST_RT))
    conferir("so OpenCode: o processo e o medidor entram",
             all(os.path.isfile(os.path.join(pr, d)) for d in (".claude/skills/spec/SKILL.md", ".claude/medir-consumo.py")))
    conferir("so OpenCode: o resto do Claude Code fica fora",
             not any(os.path.exists(os.path.join(pr, d)) for d in FORA_CLAUDE))
    conferir("so OpenCode: sem hook que barra por peca ausente, e o settings.json do kit vem inteiro",
             "hook que barra" not in r.stdout and "hook aponta" not in r.stdout
             and ler(os.path.join(pr, ".claude/settings.json")) == ler(os.path.join(KITEXP, "pecas/claude/settings.json")))
    # o projeto da fixture nasce sem as instancias; a pasta de hooks delas liga o sinal das pecas dos hooks, que
    # chegam na volta seguinte (num projeto instalado a pasta ja existe, e uma volta basta)
    roda_kit(pr, t, "--aplicar")
    r2 = roda_kit(pr, t, "--aplicar")
    conferir("so OpenCode: atualizar de novo sai 0 sem copiar nada",
             r2.returncode == 0 and "voltou" not in r2.stdout and "aplicado: 0" in r2.stdout)
    conferir("so OpenCode: o diagnostico sem --aplicar tambem sai 0", roda_kit(pr, t).returncode == 0)

with tempfile.TemporaryDirectory() as t:
    custom = "regras do projeto\n"
    pr = so_opencode(t, {INST_RT[1]: custom})
    for d in TRAVA_RT:
        origem = [p["origem"] for p in reais if p["destino"] == d][0]
        os.makedirs(os.path.dirname(os.path.join(pr, d)), exist_ok=True)
        shutil.copy(os.path.join(KITEXP, origem), os.path.join(pr, d))
    r = roda_kit(pr, t)
    conferir("trava instalada, sem aplicar: diz o que falta, sai 1 e nao escreve",
             r.returncode == 1 and re.search(r"^  falta +\.claude/settings\.json  \(o kit instala este arquivo", r.stdout, re.M)
             and not os.path.exists(os.path.join(pr, INST_RT[0])) and "guarda.json" not in r.stdout)
    r = roda_kit(pr, t, "--aplicar")
    conferir("trava instalada: o --aplicar copia o settings.json que falta e nao sobrescreve a lista do projeto",
             re.search(r"^  voltou +\.claude/settings\.json  \(o kit instala este arquivo", r.stdout, re.M)
             and ler(os.path.join(pr, INST_RT[0])) == ler(os.path.join(KITEXP, "pecas/claude/settings.json"))
             and ler(os.path.join(pr, INST_RT[1])) == custom)
    escrever(os.path.join(pr, INST_RT[0]), '{"meu": 1}\n')
    r = roda_kit(pr, t, "--aplicar")
    conferir("trava instalada: o settings.json que existe nao e sobrescrito",
             ler(os.path.join(pr, INST_RT[0])) == '{"meu": 1}\n' and "voltou" not in r.stdout)

with tempfile.TemporaryDirectory() as t:
    pr = so_opencode(t)
    r = roda_kit(pr, t)
    conferir("sem a trava no disco, o atualizar nao copia instancia nenhuma: so a peca que falta pede",
             "settings.json" not in r.stdout and not os.path.exists(os.path.join(pr, INST_RT[0])))

shutil.rmtree(exp_tmp, ignore_errors=True)
# --- a apresentação: cor só em TTY; fora dele, a saída segue como sempre ---
tmp = tempfile.mkdtemp(prefix="atualizar-tty-")
try:
    proj = os.path.join(tmp, "p")
    os.makedirs(proj)
    r = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj],
                       capture_output=True, text=True)
    conferir("fora de TTY a saída não ganha ANSI e sai 0",
             "\x1b" not in r.stdout and r.returncode == 0)
    conferir("fora de TTY a primeira linha segue byte a byte como sempre",
             r.stdout.startswith("atualizar: kit "))
    r_sem_cor = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj],
                               capture_output=True, text=True,
                               env={**os.environ, "NO_COLOR": "1", "TERM": "dumb"})
    conferir("fora de TTY NO_COLOR e TERM=dumb mantêm a saída exatamente igual",
             r_sem_cor.stdout == r.stdout and r_sem_cor.stderr == r.stderr
             and r_sem_cor.returncode == r.returncode)
    os.makedirs(os.path.join(proj, "spec", "_fontes"), exist_ok=True)
    os.makedirs(os.path.join(proj, ".claude"), exist_ok=True)
    import pty
    import select
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(AQUI, "atualizar.py"),
                                    "--projeto", proj], dict(os.environ))
    pedaco = bytearray()
    while True:
        prontos, _, _ = select.select([fd], [], [], 15)
        if not prontos:
            break
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        pedaco.extend(bloco)
    st, _, sobra = driver.encerrar(fd, pid, 15)
    pedaco.extend(sobra)
    saida = pedaco.decode("utf-8", "replace")
    limpa = re.sub(r"\x1b\[[0-9;]*m", "", saida)
    conferir("em pty a abertura e o projeto conferido aparecem no fio, sem o painel do instalar",
             "•  prumo" in limpa and " · atualização" in limpa and "AGENTES SUPORTADOS" not in saida
             and "◇  Projeto conferido" in limpa
             and ("o kit tem" in limpa or "a mesma versão do kit" in limpa) and os.WIFEXITED(st))
    conferir("em pty o diagnóstico e o veredito no peso aparecem, com o que fazer",
             "◇  Diagnóstico" in limpa and "Revisão necessária" in limpa
             and "Rode de novo com --aplicar" in limpa)
    conferir("em pty a cor aparece", "\x1b[" in saida)
    visiveis = [re.sub(r"\x1b\[[0-9;]*m", "", l) for l in saida.splitlines()]
    # caminho sem separador para quebrar é a exceção que a caixa também deixa crescer
    conferir("em pty nenhuma linha passa da largura da caixa, salvo caminho que não quebra",
             all(len(l) <= 100 or " " not in l[12:].strip() for l in visiveis))
    conferir("em pty o código mantém 1 quando há peças faltando",
             os.WIFEXITED(st) and os.WEXITSTATUS(st) == 1)

    pid, fd = pty.fork()
    if pid == 0:
        env_sem_cor = {**os.environ, "NO_COLOR": "1", "TERM": "dumb"}
        os.execve(sys.executable, [sys.executable, os.path.join(AQUI, "atualizar.py"),
                                  "--projeto", proj], env_sem_cor)
    pedaco = bytearray()
    while True:
        prontos, _, _ = select.select([fd], [], [], 15)
        if not prontos:
            break
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        pedaco.extend(bloco)
    st, _, sobra = driver.encerrar(fd, pid, 15)
    pedaco.extend(sobra)
    saida_sem_cor = pedaco.decode("utf-8", "replace")
    conferir("em pty NO_COLOR/TERM=dumb mantém o fio, sem ANSI",
             "  │  " in saida_sem_cor and "Diagnóstico" in saida_sem_cor
             and "\x1b[" not in saida_sem_cor and os.WIFEXITED(st)
             and os.WEXITSTATUS(st) == 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.path.insert(0, AQUI)

# --- escolhas: o help do atualizar (as checagens das funções movidas estão no tests/escolhas.test.py) ---
_ajuda = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--help"],
                        capture_output=True, text=True).stdout
conferir("escolhas: o help não promete deixar as cópias de fora",
         "Uso:" in _ajuda and "sem aplicar as copias" not in _ajuda and "aplica o que mudou" in " ".join(_ajuda.split())
         and "vêm junto" in " ".join(_ajuda.split()))

# --- onde mora: cada nome movido está em vars() do módulo da tabela, a função tem nele o seu
# __module__, e o atualizar.py não define o nome no topo (pelo AST), salvo o KIT e o GIT do kit da carga ---
import ast
import importlib

ONDE_MORA = {
    "instalador.borda.fonte": ("KIT", "GIT", "_PACOTE", "usar", "blob", "modo_git", "pacote", "_ler_pacote",
                               "historico", "executavel", "alteradas", "sujas", "texto_do_blob"),
    "instalador.nucleo.caminhos": ("nome", "citadas"),
    "instalador.borda.projeto": ("OCULTA", "sinais", "atribuicao", "opencode_2",
                                 "pecas", "aposentadas"),
    "instalador.nucleo.estado": ("desligada", "problema_de"),
    "instalador.nucleo.pre_commit": ("HOOK_ORIGEM", "LISTAS_HOOK", "listas_do_hook", "migracao_do_hook"),
    "instalador.nucleo.features": ("inserir_devs",),
    "instalador.borda.migracao": ("VALIDADOR", "ler_texto", "base_do_hook", "migravel_hook", "migrar_hook", "sem_devs",
                                  "migrar_features"),
    "instalador.borda.diagnostico": ("diagnosticar", "copiar", "fazer_backup", "aposentadas_no_projeto",
                                      "dentro_do_projeto"),
    "instalador.nucleo.aposentadas": ("declaradas", "estado_de"),
    "instalador.tela.escolhas": ("em_terminal", "perguntar_sim_nao", "escolhas_na_atualizacao", "confirmar_no_fio",
                                 "linha_escolhas", "perguntar_peca", "decidir", "em_tty"),
    "instalador.tela.relatorio": ("_conta", "imprimir_detalhe", "imprimir_resumo_tty", "imprimir_final_tty",
                                  "frase_de_atualizacao"),
    "instalador.nucleo.allows": ("citados", "partes", "padrao", "cobre"),
    "instalador.nucleo.hooks": ("entradas", "ganchos", "confere"),
    "instalador.borda.settings": ("ler_settings", "allows_devidos", "acertar_allows", "hooks_orfaos",
                                  "trocar_orfaos", "hooks_devidos",
                                  "ligar_hooks"),
}
COM_KIT_DA_CARGA = ("KIT", "GIT")
with open(os.path.join(AQUI, "atualizar.py"), encoding="utf-8") as _f:
    _no_topo = set()
    for _no in ast.parse(_f.read()).body:
        if isinstance(_no, (ast.FunctionDef, ast.ClassDef)):
            _no_topo.add(_no.name)
        elif isinstance(_no, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for _alvo in (_no.targets if isinstance(_no, ast.Assign) else [_no.target]):
                _no_topo.update(n.id for n in ast.walk(_alvo) if isinstance(n, ast.Name))
for _modulo, _nomes in ONDE_MORA.items():
    _m = importlib.import_module(_modulo)
    for _n in _nomes:
        _obj = vars(_m).get(_n)
        conferir("onde mora: " + _n,
                 _n in vars(_m)
                 and (not callable(_obj) or getattr(_obj, "__module__", None) == _modulo)
                 and (_n in COM_KIT_DA_CARGA or _n not in _no_topo))

print(f"atualizar: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
