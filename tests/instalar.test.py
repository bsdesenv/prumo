#!/usr/bin/env python3
"""Prova o instalar inteiro pela linha de comando, sobre o clone do HEAD com o motor do working tree.

O kit do teste é o clone do HEAD numa pasta temporária, com instalar.py, atualizar.py e a pasta
instalador/ por cima: o instalar chama o main do atualizar no mesmo processo, e os dois andam juntos. HOME e GIT_CONFIG_GLOBAL ficam na mesma pasta. Cada prova usa um projeto próprio; o teste
confere o que foi escrito, a segunda rodada sem escrita, o --simular, as etapas, o kit.json antes do
atualizar, as pendências e as saídas do atualizar, e o terminal num pseudo-terminal de verdade.
"""
import errno
import hashlib
import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FALHAS = []
TOTAL = 0
BASE = None
KIT = None
HOME = None
GITCONFIG = None
ENV = None
MANIFESTO = None
RUNTIMES = ["claude", "opencode"]
OPCIONAIS = {
    "custo": True,
    "rodape": True,
    "release": False,
    "verificar-comentarios": True,
    "verificar-documentacao": True,
    "verificar-template": True,
    "verificar-entrega": True,
    "navegador": True,
}
ARGS = ["--runtimes", ",".join(RUNTIMES)]
for _chave, _valor in OPCIONAIS.items():
    ARGS += ["--opcional", _chave + "=" + ("sim" if _valor else "nao")]
ARGS += ["--ignorar", "maquina", "--trava", "sim", "--sem-perguntas"]

# O instalar confere o kit sujo pelo atualizar.py (GIT e alteradas ou sujas) antes de instalar. O
# falso responde "kit limpo, sem git", que é o contrato; o que faltar quebra o instalar, de propósito.
LIMPO = '''GIT = False


def alteradas():
    return []


'''

FAKE_ORDEM = LIMPO + '''import json, os, sys


def main(argv=None, resultado=None):
    proj = argv[argv.index("--projeto") + 1]
    caminho = os.path.join(proj, "spec", "_fontes", "kit.json")
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    with open(os.path.join(proj, "spec", "_fontes", "visto-pelo-atualizar.json"), "w",
              encoding="utf-8") as f:
        json.dump(dados, f, indent=1, ensure_ascii=False)
    print("atualizar falso viu o kit.json")
    resultado.update(aplicadas=1)
    return 0
'''

FAKE_UM = LIMPO + '''def main(argv=None, resultado=None):
    print("atualizar: kit v0, projeto x em v0")  # o cabeçalho que a pendência não pode virar
    resultado.update(pendentes=[{"estado": "editada", "caminho": "spec/_fontes/editada.md"}])
    return 1
'''

FAKE_ERRO = LIMPO + '''def main(argv=None, resultado=None):
    raise RuntimeError("falha proposital do atualizar")
'''


def conferir(nome, ok, tela=None):
    """tela: o que o pseudo-terminal devolveu, impresso se a prova falha, para o CI mostrar a causa."""
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        if tela is not None:
            print("       tela capturada: " + repr(tela)[-3000:])
        FALHAS.append(nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def preparar():
    global BASE, KIT, HOME, GITCONFIG, ENV, MANIFESTO
    # Base curta e resolvida, como o produto resolve o projeto: as provas de layout contam colunas, e
    # o TMPDIR do macOS (/var/folders/..., que aponta para /private/var) alarga a caixa e quebra o
    # caminho. Sem escrita no /tmp, vale o TMPDIR, como antes.
    try:
        BASE = tempfile.mkdtemp(prefix="instalar-", dir=os.path.realpath("/tmp"))
    except OSError:
        BASE = os.path.realpath(tempfile.mkdtemp(prefix="instalar-"))
    HOME = os.path.join(BASE, "home")
    os.makedirs(HOME)
    GITCONFIG = os.path.join(BASE, "gitconfig")
    escrever(GITCONFIG, "[user]\n\tname = Teste\n\temail = teste@example.com\n"
                        "[init]\n\tdefaultBranch = main\n")
    ENV = os.environ.copy()
    ENV.update(HOME=HOME, GIT_CONFIG_GLOBAL=GITCONFIG, GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_SYSTEM=os.devnull, PYTHONDONTWRITEBYTECODE="1")
    # opencode falso: a lista de modelos é fixa, para a validação e as perguntas serem da prova
    FAKE_OPENCODE = os.path.join(BASE, "opencode-falso")
    escrever(FAKE_OPENCODE, "#!/bin/sh\n"
                            "if [ \"$1\" = models ]; then\n"
                            "  echo 'INFO carregando providers'\n"
                            "  echo 'google/gemini-x'\n"
                            "  echo 'google/gemini-mini'\n"
                            "  echo 'google/modelo-com-um-nome-bem-comprido-para-forcar-a-quebra-de-linha-no-plano'\n"
                            "  exit 0\n"
                            "fi\n"
                            "exit 2\n")
    os.chmod(FAKE_OPENCODE, 0o755)
    ENV["PRUMO_OPENCODE"] = FAKE_OPENCODE

    KIT = os.path.join(BASE, "kit")
    subprocess.run(["git", "clone", "-q", AQUI, KIT], check=True, env=ENV)
    shutil.copy2(os.path.join(AQUI, "instalar.py"), os.path.join(KIT, "instalar.py"))
    shutil.copy2(os.path.join(AQUI, "atualizar.py"), os.path.join(KIT, "atualizar.py"))
    shutil.rmtree(os.path.join(KIT, "instalador"))
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(KIT, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(AQUI, "pecas", "scripts", "segredos.py"),
                os.path.join(KIT, "pecas", "scripts", "segredos.py"))
    MANIFESTO = ler_json(os.path.join(KIT, "maquina.json"))


def limpar():
    if BASE:
        shutil.rmtree(BASE, ignore_errors=True)


def projeto(nome, git=True):
    p = os.path.join(BASE, "projetos", nome)
    os.makedirs(p)
    if git:
        subprocess.run(["git", "-C", p, "init", "-q"], check=True, capture_output=True, env=ENV)
    return p


def rodar(proj, *argumentos, **kw):
    kit = kw.get("kit") or KIT
    return subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj,
                           *argumentos],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)


def mem_de(proj):
    nome = "".join(c if c.isalnum() and c.isascii() else "-" for c in os.path.realpath(proj))
    return os.path.join(HOME, ".claude", "projects", nome, "memory")


def foto(raiz):
    """Conteúdo e mtime de cada arquivo da árvore, sem o .git: é o que a escrita mudaria."""
    saida = {}
    for base, dirs, arqs in os.walk(raiz):
        if ".git" in dirs:
            dirs.remove(".git")
        for a in arqs:
            caminho = os.path.join(base, a)
            with open(caminho, "rb") as f:
                dados = f.read()
            saida[os.path.relpath(caminho, raiz)] = (hashlib.sha256(dados).hexdigest(),
                                                     os.stat(caminho).st_mtime_ns)
    return saida


def secao(saida, titulo):
    """As linhas de conteúdo que vêm depois do título (com recuo), até a seção seguinte."""
    linhas, dentro = [], False
    for linha in saida.splitlines():
        if linha.strip() == titulo:
            dentro = True
            continue
        if dentro:
            if linha and not linha.startswith(" "):
                break
            if linha.strip():
                linhas.append(linha.rstrip())
    return linhas


def pendencias_de(saida):
    """As primeiras linhas das pendências, com ou sem a borda da caixa."""
    import re as _re
    achadas = []
    for linha in saida.splitlines():
        texto = linha.strip()
        if texto.startswith(("│", "|")):
            texto = texto[1:].strip()
        achado = _re.match(r"^(\d+\. passo \S+)", texto)
        if achado:
            achadas.append(achado.group(1))
    return achadas


def vale(item, runtimes, opcionais):
    if item["sinal"] not in ("spec", "hooks") and item["sinal"] not in runtimes:
        return False
    chave = item.get("opcional")
    return not (chave and opcionais.get(chave) is False)


def destinos_esperados(proj, runtimes, opcionais):
    mem = mem_de(proj)
    saida = [os.path.join(proj, p["destino"]) for p in MANIFESTO["pastas"]
             if p["sinal"] in ("spec", "hooks") or p["sinal"] in runtimes]
    for item in MANIFESTO["instancias"]:
        if item.get("opcional") and opcionais.get(item["opcional"]) is not True:
            continue
        if vale(item, runtimes, opcionais):
            saida.append(os.path.join(proj, item["destino"]))
    for item in MANIFESTO["pecas"]:
        if not vale(item, runtimes, opcionais):
            continue
        destino = item["destino"]
        base = os.path.join(mem, destino[5:]) if destino.startswith("$MEM/") \
            else os.path.join(proj, destino)
        origem = os.path.join(KIT, item["origem"])
        if os.path.isdir(origem):  # peça que é pasta: o atualizar abre em arquivos
            for raiz, dirs, arqs in os.walk(origem):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for a in sorted(arqs):
                    saida.append(os.path.join(base, os.path.relpath(os.path.join(raiz, a), origem)))
        else:
            saida.append(base)
    return saida


def destinos_mem(proj, runtimes, opcionais):
    mem = mem_de(proj)
    return [os.path.join(mem, p["destino"][5:]) for p in MANIFESTO["pecas"]
            if p["destino"].startswith("$MEM/") and vale(p, runtimes, opcionais)]


def fake_kit(nome, atualizar):
    kit = os.path.join(BASE, "kits", nome)
    os.makedirs(os.path.dirname(kit), exist_ok=True)
    shutil.copytree(KIT, kit, ignore=shutil.ignore_patterns("__pycache__"))
    escrever(os.path.join(kit, "atualizar.py"), atualizar)
    return kit


def tarefas_do_agente(saida):
    """Quantas tarefas "do restante" o fim conta para o agente (as pendências que não são do dev)."""
    achou = re.search(r"cuida do restante\s+(\d+) tarefa", saida)
    return int(achou.group(1)) if achou else 0


def pendencias_do_atualizar_de(proj, kit):
    """As pendências que o instalar monta do resultado do atualizar do kit neste projeto (o fim só as conta;
    a lista inteira não sai em pipe). Roda o atualizar do próprio kit, num processo à parte."""
    codigo = ("import json, sys\n"
              "import atualizar\n"
              "from instalador.tela.instalacao import pendencias_do_atualizar\n"
              "resultado = {}\n"
              "resultado['codigo'] = atualizar.main(['--aplicar', '--projeto', sys.argv[1]], resultado=resultado)\n"
              "print(json.dumps(pendencias_do_atualizar(resultado), ensure_ascii=False))\n")
    r = subprocess.run([sys.executable, "-c", codigo, proj], cwd=kit, capture_output=True, text=True, env=ENV)
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else []


def pty_rodar(proj, ctrl_c=False, prazo=30):
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(KIT, "instalar.py"),
                                   "--projeto", proj], ENV)
    lido = bytearray()

    def ler_ate(texto, limite=None):
        alvo = texto.encode("utf-8")
        fim = time.time() + (limite or prazo)
        while alvo not in lido:
            restante = fim - time.time()
            if restante <= 0:
                raise RuntimeError(f"prazo esperando {texto!r}: {bytes(lido[-800:])!r}")
            prontos, _, _ = select.select([fd], [], [], restante)
            if not prontos:
                continue
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    break
                raise
            if not bloco:
                break
            lido.extend(bloco)
        if alvo not in lido:
            raise RuntimeError(f"fim da saída sem {texto!r}: {bytes(lido[-800:])!r}")

    try:
        ler_ate("Quais assistentes")
        if ctrl_c:
            os.write(fd, b"\x03")
        else:
            # runtimes: marca claude e opencode com espaço e seta
            os.write(fd, b" \x1b[B \r")
            ler_ate("Como você quer instalar?")
            os.write(fd, b"\x1b[B\r")  # personalizar
            ler_ate("Quais extras")
            os.write(fd, b"\r")  # custo e rodapé no padrão
            ler_ate("Modelos do Claude Code")
            os.write(fd, b"\r")  # forte, médio e leve no recomendado
            for titulo in ("modelo forte no OpenCode", "modelo médio no OpenCode", "modelo leve no OpenCode"):
                ler_ate(titulo)
                os.write(fd, b"\r")  # opencode: pendente
            ler_ate("Onde fica o ambiente de IA deste projeto?")
            os.write(fd, b"\x1b[B\x1b[B\x1b[B\x1b[B\r")  # decidir depois: a última, depois do Personalizado
            ler_ate("Ligar a trava de commit")
            os.write(fd, b"\x1b[B\x1b[B\r")  # decidir depois: a última
            ler_ate("Instalar agora?")
            os.write(fd, b"\x1b[B\x1b[B\x1b[B\r")  # instalar, ver, voltar e corrigir, cancelar: três setas
        while True:
            prontos, _, _ = select.select([fd], [], [], prazo)
            if not prontos:
                break
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    break
                raise
            if not bloco:
                break
            lido.extend(bloco)
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        _, status = os.waitpid(pid, 0)
    codigo = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    return codigo, bytes(lido).decode("utf-8", "replace")


def pty_roteiro(proj, passos, prazo=30, argumentos=(), kit=None, env=None):
    """Roda o instalar num pseudo-terminal seguindo o roteiro [(texto esperado, teclas)]: espera cada
    texto aparecer depois do anterior e manda as teclas. Devolve (código, saída, o que faltou)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(kit or KIT, "instalar.py"), "--projeto", proj,
                                   *argumentos], env or ENV)
    lido, visto, faltou = bytearray(), 0, None

    def ler(limite):
        fim = time.time() + limite
        while time.time() < fim:
            prontos, _, _ = select.select([fd], [], [], max(0.05, fim - time.time()))
            if not prontos:
                return True
            try:
                bloco = os.read(fd, 4096)
            except OSError:
                return False
            if not bloco:
                return False
            lido.extend(bloco)
            return True
        return True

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
            time.sleep(0.15)  # o seletor liga o modo raw depois de desenhar
            os.write(fd, teclas)
        # Até o processo acabar: numa máquina lenta a instalação passa segundos calada, e fechar o terminal antes a
        # mata no meio. Com um texto que faltou, ela espera uma tecla que não vem, e fechar o terminal a encerra.
        fim = time.time() + 120
        while faltou is None and time.time() < fim and ler(fim - time.time()):
            pass
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        _, status = os.waitpid(pid, 0)
    return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), bytes(lido).decode("utf-8", "replace"), faltou


def pty_ate_o_fim(proj, *argumentos, prazo=30):
    """Roda o instalar num pseudo-terminal sem responder nada, até ele sair. Devolve (código, saída)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", proj,
                                   *argumentos], ENV)
    lido = bytearray()
    try:
        while True:
            prontos, _, _ = select.select([fd], [], [], prazo)
            if not prontos:
                break
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    break
                raise
            if not bloco:
                break
            lido.extend(bloco)
    finally:
        os.close(fd)
        _, status = os.waitpid(pid, 0)
    return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), bytes(lido).decode("utf-8", "replace")


def pty_rodar_confirmar(proj, prazo=45):
    """Fluxo completo em pty: escolhe os modelos no seletor e confirma a instalação."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(KIT, "instalar.py"),
                                   "--projeto", proj], ENV)
    lido = bytearray()

    def ler_ate(texto, limite=None):
        alvo = texto.encode("utf-8")
        fim = time.time() + (limite or prazo)
        while alvo not in lido:
            restante = fim - time.time()
            if restante <= 0:
                raise RuntimeError(f"prazo esperando {texto!r}: {bytes(lido[-800:])!r}")
            prontos, _, _ = select.select([fd], [], [], restante)
            if not prontos:
                continue
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    break
                raise
            if not bloco:
                break
            lido.extend(bloco)
        if alvo not in lido:
            raise RuntimeError(f"fim da saída sem {texto!r}: {bytes(lido[-800:])!r}")

    try:
        ler_ate("Quais assistentes")
        os.write(fd, b" \x1b[B \r")  # claude e opencode
        ler_ate("Como você quer instalar?")
        os.write(fd, b"\x1b[B\r")  # personalizar
        ler_ate("Quais extras")
        os.write(fd, b"\r")
        ler_ate("Modelos do Claude Code")
        os.write(fd, b"\r")  # forte opus, médio sonnet, leve haiku
        ler_ate("modelo forte no OpenCode")
        os.write(fd, b"\x1b[B\x1b[B\r")  # pendente, gemini-mini, gemini-x
        ler_ate("já é o forte")  # a lista do médio marca o que o forte levou
        os.write(fd, b"\x1b[B\x1b[B\r")  # gemini-x
        ler_ate("já é o forte e o médio")
        os.write(fd, b"\x1b[B\r")  # gemini-mini
        ler_ate("Onde fica o ambiente de IA deste projeto?")
        os.write(fd, b"\x1b[B\x1b[B\x1b[B\x1b[B\r")  # o ambiente para depois, como o teste sempre fez
        ler_ate("Ligar a trava de commit")
        os.write(fd, b"\x1b[B\x1b[B\r")  # a trava para depois
        ler_ate("Instalar agora?")
        os.write(fd, b"\r")  # instalar (o padrão)
        while True:
            prontos, _, _ = select.select([fd], [], [], prazo)
            if not prontos:
                break
            try:
                bloco = os.read(fd, 4096)
            except OSError as e:
                if e.errno == errno.EIO:
                    break
                raise
            if not bloco:
                break
            lido.extend(bloco)
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        _, status = os.waitpid(pid, 0)
    codigo = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    return codigo, bytes(lido).decode("utf-8", "replace")


def provas():
    p = projeto("principal")
    r = rodar(p, *ARGS)
    conferir("projeto vazio com os runtimes e os opcionais em sim sai 0", r.returncode == 0)
    faltam = [d for d in destinos_esperados(p, RUNTIMES, OPCIONAIS) if not os.path.exists(d)]
    conferir("a árvore inteira do manifesto é criada", not faltam)
    conferir("stdout traz o resultado, uma ação e a frase com o kit absoluto",
             "Instalando" in r.stdout and "settings.json" in r.stdout
             and ("continue a instalação do prumo. O kit está em "
                  + os.path.realpath(KIT)) in r.stdout)
    conferir("fora de TTY a saída não tem ANSI", "\x1b" not in r.stdout)
    plano_saida = rodar(projeto("plano-glifos"), *ARGS, "--simular").stdout
    linhas_plano = plano_saida[plano_saida.index("Plano"):].splitlines()[1:]
    conferir("o plano sai com o glifo de futuro, sem ✓ e sem barra",
             linhas_plano and linhas_plano[0].strip().startswith("○")
             and not any(l.strip().startswith("✓") for l in linhas_plano) and "#---" not in plano_saida)
    conferir("o plano e o resumo contam as peças do kit na mesma unidade, arquivos",
             re.search(r"○ peças do kit\s+(\d+) arquivo", plano_saida) is not None
             and re.search(r"✓ peças do kit\s+(\d+) arquivo\(s\)", r.stdout) is not None
             and re.search(r"○ peças do kit\s+(\d+)", plano_saida).group(1)
             == re.search(r"✓ peças do kit\s+(\d+) arquivo", r.stdout).group(1))
    conferir("a cópia mostra a contagem uma vez só",
             not any(re.search(r"copia \d+/\d+", l) for l in r.stdout.splitlines()))
    # A frase do agente sai inteira, para ser copiada; o resto cabe nas 80 colunas do pipe, com a linha
    # da memória que o fim imprime (os caminhos da memória só saem no --simular).
    largas = [l for l in r.stdout.splitlines() if len(l) > 80 and "Continue a instalação" not in l]
    conferir("em pipe, nenhuma linha passa de 80 colunas, nem a linha da memória do agente",
             not largas and "anota a memória" in r.stdout)
    conferir("o cabeçalho traz versão, projeto e runtime",
             " · instalação" in r.stdout and "runtime   claude, opencode" in r.stdout)
    conferir("em pipe, o painel dá lugar a uma linha com a versão e a operação",
             r.stdout.splitlines()[0].startswith("prumo ")
             and r.stdout.splitlines()[0].endswith(" · instalação")
             and "travas de commit · custo e memória" not in r.stdout)

    arq_kit = os.path.join(p, "spec", "_fontes", "kit.json")
    kj = ler_json(arq_kit)
    conferir("kit.json tem as respostas explícitas de runtimes, opcionais e git",
             kj.get("runtimes") == RUNTIMES and kj.get("opcionais") == OPCIONAIS
             and kj.get("git") == {"ignorar": "maquina", "trava": True})
    conferir("kit.json não guarda $MEM cru", "$MEM" not in ler(arq_kit))

    escolha = MANIFESTO["ignorar"]["escolha"]
    exclude = ler(os.path.join(p, ".git", "info", "exclude")).splitlines()
    conferir("ignorar maquina: os caminhos no .git/info/exclude e o docs/ no .gitignore",
             all(c in exclude for c in escolha)
             and MANIFESTO["ignorar"]["time"][0] in ler(os.path.join(p, ".gitignore")).splitlines())
    hooks = subprocess.run(["git", "-C", p, "config", "--get", "core.hooksPath"],
                           capture_output=True, text=True, env=ENV).stdout.strip()
    conferir("trava sim: core.hooksPath gravado no clone", hooks == "spec/_fontes/hooks")

    mem = mem_de(p)
    esperados_mem = sorted(os.path.relpath(c, HOME) for c in destinos_mem(p, RUNTIMES, OPCIONAIS))
    conferir("fora do projeto só as peças de memória em $MEM", sorted(foto(HOME)) == esperados_mem)

    antes = foto(p)
    r2 = rodar(p, *ARGS)
    conferir("a segunda execução sai 0 e não escreve nada",
             r2.returncode == 0 and foto(p) == antes)
    execucao = r2.stdout[r2.stdout.index("Instalando"):r2.stdout.index("Tudo em dia")].splitlines()[1:]
    conferir("a segunda execução vira uma linha esmaecida, sem ! de pendência",
             len(execucao) == 1 and execucao[0].strip().startswith("· ")
             and "já estavam no lugar" in execucao[0] and "Tudo em dia  nada foi escrito" in r2.stdout)

    antes_sim = foto(p)
    rs = rodar(p, *ARGS, "--simular")
    conferir("--simular lista as mesmas ações da execução", rs.returncode == 0
             and secao(rs.stdout, "Plano") != [] and "\x1b" not in rs.stdout)
    conferir("--simular lista as mesmas pendências",
             pendencias_de(rs.stdout) == pendencias_de(r2.stdout))
    conferir("--simular mostra as peças de memória fora do projeto",
             any(l.strip().startswith(mem) for l in rs.stdout.splitlines()))
    conferir("--simular marca a simulação no cabeçalho", "simulação" in rs.stdout)
    conferir("--simular não escreve nada", foto(p) == antes_sim)

    ps = projeto("simular-vazio")
    antes_vazio = foto(ps)
    antes_home = foto(HOME)
    rv = rodar(ps, *ARGS, "--simular")
    conferir("--simular num projeto vazio não escreve no projeto nem fora dele",
             rv.returncode == 0 and foto(ps) == antes_vazio and foto(HOME) == antes_home)
    conferir("--simular num projeto vazio lista ações, pendências e a frase",
             "settings.json" in rv.stdout and "pendência" in rv.stdout
             and "continue a instalação do prumo. O kit está em " in rv.stdout)

    pi = projeto("ignorar")
    ri = rodar(pi, "--etapa", "ignorar", "--ignorar", "maquina", "--sem-perguntas")
    conferir("--etapa ignorar roda sem runtimes e escreve só o ignore",
             ri.returncode == 0 and not os.path.exists(os.path.join(pi, ".claude"))
             and "spec/" in ler(os.path.join(pi, ".git", "info", "exclude")).splitlines()
             and "docs/" in ler(os.path.join(pi, ".gitignore")).splitlines())
    pip = projeto("ignorar-sem-resposta")
    rip = rodar(pip, "--etapa", "ignorar", "--sem-perguntas")
    rip_lista = rodar(pip, "--etapa", "ignorar", "--sem-perguntas", "--simular")
    conferir("--etapa ignorar sem resposta sai 0 com a pendência",
             rip.returncode == 0 and "1. Escolher onde fica o ambiente de IA" in rip.stdout
             and rip_lista.returncode == 0 and "Sem resposta sobre o ignore" in rip_lista.stdout)

    pv = projeto("versionar")
    rv2 = rodar(pv, "--etapa", "ignorar", "--ignorar", "time", "--versionar", "ambos", "--sem-perguntas")
    kv = ler_json(os.path.join(pv, "spec", "_fontes", "kit.json"))
    linhas_gi = ler(os.path.join(pv, ".gitignore")).splitlines()
    conferir("--versionar ambos grava git.versionar no kit.json e tira spec/ e docs/ do ignore",
             rv2.returncode == 0 and kv.get("git", {}).get("versionar") == "ambos"
             and "spec/" not in linhas_gi and "docs/" not in linhas_gi and ".claude" in linhas_gi)

    # --- mudar a escolha gravada ajusta o ignore que o kit já tinha escrito ---
    pr3 = projeto("ignore-reconfigurado")
    rodar(pr3, "--etapa", "ignorar", "--ignorar", "time", "--versionar", "nenhum", "--sem-perguntas")
    r3 = rodar(pr3, "--etapa", "ignorar", "--ignorar", "time", "--versionar", "ambos", "--sem-perguntas")
    conferir("nenhum -> ambos: as linhas de spec/ e docs/ saem do .gitignore",
             r3.returncode == 0
             and "spec/" not in ler(os.path.join(pr3, ".gitignore")).splitlines()
             and "docs/" not in ler(os.path.join(pr3, ".gitignore")).splitlines()
             and subprocess.run(["git", "-C", pr3, "check-ignore", "-q", "spec/x"],
                                capture_output=True, env=ENV).returncode != 0)
    r3b = rodar(pr3, "--etapa", "ignorar", "--ignorar", "time", "--versionar", "ambos", "--sem-perguntas")
    conferir("a reconfiguração repetida não escreve de novo", r3b.returncode == 0)
    pr4 = projeto("ignore-time-maquina")
    rodar(pr4, "--etapa", "ignorar", "--ignorar", "time", "--versionar", "nenhum", "--sem-perguntas")
    r4 = rodar(pr4, "--etapa", "ignorar", "--ignorar", "maquina", "--versionar", "nenhum", "--sem-perguntas")
    excl = ler(os.path.join(pr4, ".git", "info", "exclude")).splitlines()
    conferir("time -> maquina: a escolha muda de arquivo, sem perder o docs/ do time",
             r4.returncode == 0
             and all(c in excl for c in MANIFESTO["ignorar"]["escolha"])
             and ler(os.path.join(pr4, ".gitignore")).splitlines() == MANIFESTO["ignorar"]["time"])

    # --- peça do kit editada no projeto: a pendência cita o caminho dela, pelo resultado do atualizar ---
    ped = projeto("peca-editada")
    antes_edicao = rodar(ped, *ARGS)
    editavel = next(pc["destino"] for pc in MANIFESTO["pecas"]
                    if pc["destino"].startswith("spec/_fontes/") and os.path.isfile(os.path.join(ped, pc["destino"])))
    with open(os.path.join(ped, editavel), "a", encoding="utf-8") as f:
        f.write("\n# edição local\n")
    red = rodar(ped, *ARGS)
    editada = pendencias_do_atualizar_de(ped, KIT)
    conferir("peça editada: o instalar sai 0 e a pendência cita o caminho dela, não o cabeçalho do atualizar",
             red.returncode == 0 and tarefas_do_agente(red.stdout) == tarefas_do_agente(antes_edicao.stdout) + 1
             and any(l.strip().startswith("! peças do kit") for l in red.stdout.splitlines())
             and [(i["onde"], i.get("problema")) for i in editada] == [(editavel, "editada")]
             and "pergunta se troca pela do kit" in " ".join(editada[0]["texto"].split())
             and "atualizar: kit" not in red.stdout)

    # --- falha no meio: ✗ com o motivo, o resumo do que foi aplicado, o roteiro do tipo e saída 1 ---
    if os.geteuid() != 0:  # root ignora a permissão da pasta
        pf = projeto("falha-no-meio")
        os.makedirs(os.path.join(pf, ".claude"))
        os.chmod(os.path.join(pf, ".claude"), 0o555)
        try:
            rf = rodar(pf, *ARGS)
        finally:
            os.chmod(os.path.join(pf, ".claude"), 0o755)
        conferir("falha no meio: sai 1, sem traceback, com ✗ e o motivo",
                 rf.returncode == 1 and "Traceback" not in rf.stderr
                 and "\n  ✗ " in rf.stdout and os.path.join(pf, ".claude") in rf.stdout)
        conferir("falha no meio: a caixa diz o que foi aplicado e o roteiro sai do tipo da ação",
                 "Instalação interrompida" in rf.stdout and "aplicadas antes da falha" in rf.stdout
                 and re.search(r"problemas(\.py)? acao-falhou", rf.stdout) is not None
                 and "cole no agente" not in rf.stdout)
        conferir("falha no meio: o que veio antes ficou gravado",
                 os.path.isfile(os.path.join(pf, "spec", "_fontes", "kit.json")))
        rf2 = rodar(pf, *ARGS)
        conferir("falha no meio: resolvido o motivo, rodar de novo termina a instalação",
                 rf2.returncode == 0 and "Instalado" in rf2.stdout)

    # --- os modelos respondidos por flag: o instalador grava exatamente o que foi respondido ---
    pm = projeto("modelos")
    rm = rodar(pm, *ARGS,
               "--modelo", "claude:principal=claude-sonnet-5-5",
               "--modelo", "opencode:principal=google/gemini-x",
               "--modelo", "opencode:leve=google/gemini-mini",
               "--modelo", "opencode:pleno=google/gemini-x")
    conferir("instalar com --modelo sai 0", rm.returncode == 0)
    ag_claude = ler(os.path.join(pm, ".claude", "agents", "pleno.md"))
    ag_mec = ler(os.path.join(pm, ".claude", "agents", "mecanico.md"))
    conferir("o pleno do Claude fica com o padrão e o mecanico com o do papel leve",
             "model: sonnet" in ag_claude and "model: haiku" in ag_mec
             and "MODELO_" not in ag_claude + ag_mec)
    et_claude = ler(os.path.join(pm, ".claude", "agents", "etapa.md"))
    et_op = ler(os.path.join(pm, ".opencode", "agents", "etapa.md"))
    conferir("a etapa é instalada nos dois runtimes, no papel principal",
             "model: claude-sonnet-5-5" in et_claude and "model: google/gemini-x" in et_op
             and "MODELO_" not in et_claude + et_op)
    oc = ler_json(os.path.join(pm, "opencode.json"))
    conferir("o opencode.json recebe principal, small_model e o explore segue o principal",
             oc.get("model") == "google/gemini-x" and oc.get("small_model") == "google/gemini-mini"
             and oc.get("agent", {}).get("explore", {}).get("model") == "google/gemini-x")
    ag_op = ler(os.path.join(pm, ".opencode", "agents", "pleno.md"))
    conferir("os agentes do opencode recebem os ids respondidos",
             "model: google/gemini-x" in ag_op
             and "model: google/gemini-mini" in ler(os.path.join(pm, ".opencode", "agents", "mecanico.md")))
    km = ler_json(os.path.join(pm, "spec", "_fontes", "kit.json")).get("modelos")
    conferir("o kit.json guarda os respondidos por flag; o padrão aplicado fica de fora",
             km == {"claude": {"principal": "claude-sonnet-5-5"},
                    "opencode": {"principal": "google/gemini-x", "leve": "google/gemini-mini",
                                 "pleno": "google/gemini-x"}})
    sobra = [os.path.join(raiz, a) for raiz, _, arqs in os.walk(pm) for a in arqs
             if "MODELO_" in (ler(os.path.join(raiz, a)) or "")]
    conferir("com todos os papéis respondidos, nenhum placeholder de modelo sobra", not sobra)
    antes_modelos = foto(pm)
    r2m = rodar(pm, *ARGS,
                "--modelo", "claude:principal=claude-sonnet-5-5",
                "--modelo", "opencode:principal=google/gemini-x",
                "--modelo", "opencode:leve=google/gemini-mini",
                "--modelo", "opencode:pleno=google/gemini-x")
    conferir("a segunda rodada com as mesmas respostas não escreve nada",
             r2m.returncode == 0 and foto(pm) == antes_modelos)
    # a flag de um papel só não apaga os outros papéis gravados, e o remover ainda reconhece o agente
    rp = rodar(pm, "--etapa", "modelos", "--sem-perguntas", "--modelo", "opencode:leve=google/gemini-x")
    conferir("a flag de um papel só preserva os outros papéis no kit.json",
             rp.returncode == 0
             and ler_json(os.path.join(pm, "spec", "_fontes", "kit.json")).get("modelos")
             == {"claude": {"principal": "claude-sonnet-5-5"},
                 "opencode": {"principal": "google/gemini-x", "leve": "google/gemini-x", "pleno": "google/gemini-x"}})
    rrem = subprocess.run([sys.executable, os.path.join(KIT, "remover.py"), "--projeto", pm, "--simular"],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)
    # do kit: entra no plano para apagar; editado: viraria pendência "editado", com o caminho
    pend_rem = rrem.stdout[rrem.stdout.find("pendência"):] if "pendência" in rrem.stdout else ""
    plano_rem = rrem.stdout[:len(rrem.stdout) - len(pend_rem)]
    conferir("depois da flag parcial, o remover reconhece o agente e o opencode.json gravados pelo kit",
             rrem.returncode == 0 and re.search(r"apagar\s+opencode\.json", plano_rem) is not None
             and re.search(r"apagar\s+\.opencode/ \(", plano_rem) is not None
             and "mecanico.md" not in pend_rem and "opencode.json" not in pend_rem)
    # o que o Claude Code aceita no agente (fable, inherit) entra; o que só vale na sessão, não
    rfi = rodar(projeto("fable-inherit"), "--etapa", "modelos", "--runtimes", "claude", "--sem-perguntas",
                "--modelo", "claude:leve=fable", "--modelo", "claude:pleno=inherit", "--simular")
    conferir("--modelo claude:leve=fable e claude:pleno=inherit valem", rfi.returncode == 0)
    rpi = rodar(projeto("principal-inherit"), "--etapa", "modelos", "--runtimes", "claude", "--sem-perguntas",
                "--modelo", "claude:principal=inherit", "--simular")
    conferir("--modelo claude:principal=inherit sai 2, dizendo onde inherit vale",
             rpi.returncode == 2 and "só vale no médio (pleno) e no leve" in rpi.stderr)
    rdg = rodar(projeto("digitacao"), "--etapa", "modelos", "--runtimes", "claude", "--sem-perguntas",
                "--modelo", "claude:pleno=sonet", "--simular")
    conferir("--modelo com erro de digitação sai 2 com a sugestão",
             rdg.returncode == 2 and "você quis dizer sonnet?" in rdg.stderr)
    arn = "arn:aws:bedrock:us-east-1:123456789012:application-inference-profile/abc123"
    rarn = rodar(projeto("provedor"), "--etapa", "modelos", "--runtimes", "claude", "--sem-perguntas",
                 "--modelo", "claude:pleno=" + arn, "--simular")
    conferir("--modelo com nome de provedor entra, com o aviso de conferir",
             rarn.returncode == 0 and "provedor ou gateway" in rarn.stdout)
    ri = rodar(projeto("degraus"), *ARGS, "--modelo", "claude:leve=sonnet", "--modelo", "claude:pleno=haiku")
    conferir("o degrau invertido no Claude vira aviso no stdout, com o comando de correção",
             ri.returncode == 0 and "aviso: No Claude Code, o modelo leve (sonnet) é mais forte que o médio (haiku)."
             in " ".join(ri.stdout.split()) and "--modelo claude:pleno=sonnet" in ri.stdout)
    rf = rodar(projeto("fundidos"), *ARGS, "--modelo", "opencode:leve=google/gemini-x",
               "--modelo", "opencode:pleno=google/gemini-x")
    conferir("o mesmo id no leve e no pleno vira aviso de degraus fundidos",
             rf.returncode == 0 and "os dois degraus viram um" in " ".join(rf.stdout.split())
             and "opencode:leve=ID" in rf.stdout)
    conferir("a escada correta não gera aviso de degrau", "degraus" not in rm.stdout and "mais forte que" not in rm.stdout)

    # --- o plano não trunca um valor comprido: a continuação aparece na linha seguinte ---
    pl = projeto("plano-longo")
    longo = "google/modelo-com-um-nome-bem-comprido-para-forcar-a-quebra-de-linha-no-plano"
    rl = rodar(pl, "--etapa", "modelos", "--runtimes", "opencode", "--sem-perguntas",
               "--modelo", "opencode:leve=" + longo, "--simular")
    conferir("o plano mostra o modelo comprido inteiro, sem cortar o fim (quebra só depois da /)",
             rl.returncode == 0 and longo in "".join(l.strip() for l in rl.stdout.splitlines()))

    # --- o padrão aplicado não troca o modelo que o projeto escreveu; flag e tty trocam ---
    pr = projeto("modelo-protegido")
    escrever(os.path.join(pr, ".claude/agents/mecanico.md"),
             "---\nname: mecanico\nmodel: meu-modelo-custom\n---\ncorpo\n")
    escrever(os.path.join(pr, ".claude/agents/pleno.md"),
             "---\nname: pleno\nmodel: <MODELO_PLENO>\n---\ncorpo\n")
    escrever(os.path.join(pr, "opencode.json"),
             json.dumps({"model": "projeto/meu-principal", "small_model": "<MODELO_LEVE>"}) + "\n")
    escrever(os.path.join(pr, "spec/_fontes/kit.json"),
             json.dumps({"modelos": {"opencode": {"principal": "google/gemini-x"}}}) + "\n")
    protege = ["--etapa", "modelos", "--runtimes", "claude,opencode", "--sem-perguntas"]
    rp = rodar(pr, *protege)
    conferir("padrão sem resposta preserva o model próprio do agente e do opencode.json",
             rp.returncode == 0
             and "model: meu-modelo-custom" in ler(os.path.join(pr, ".claude/agents/mecanico.md"))
             and "model: sonnet" in ler(os.path.join(pr, ".claude/agents/pleno.md"))
             and ler_json(os.path.join(pr, "opencode.json"))["model"] == "projeto/meu-principal"
             and "model próprio preservado" in rp.stdout)
    antes_protegido = foto(pr)
    rp2 = rodar(pr, *protege)
    conferir("a segunda rodada do modelo protegido não escreve nada",
             rp2.returncode == 0 and foto(pr) == antes_protegido)
    rpf = rodar(pr, "--etapa", "modelos", "--runtimes", "claude", "--sem-perguntas",
                "--modelo", "claude:leve=opus")
    conferir("flag explícita de modelo sobrescreve o valor do projeto",
             rpf.returncode == 0
             and "model: opus" in ler(os.path.join(pr, ".claude/agents/mecanico.md")))

    # --- kit sujo em peça ou template de instância não instala: nada de cópia sem commit ---
    kit_sujo = fake_kit("sujo", ler(os.path.join(KIT, "atualizar.py")))
    escrever(os.path.join(kit_sujo, "pecas/claude/agents/pleno.md"),
             ler(os.path.join(kit_sujo, "pecas/claude/agents/pleno.md")) + "\nmexido sem commit\n")
    escrever(os.path.join(kit_sujo, "pecas/spec/SKILL.md"),
             ler(os.path.join(kit_sujo, "pecas/spec/SKILL.md")) + "\nmexido sem commit\n")
    psujo = projeto("kit-sujo")
    rsujo = rodar(psujo, *ARGS, kit=kit_sujo)
    conferir("kit sujo em peça do manifesto ou template: sai 1 e não copia nada",
             rsujo.returncode == 1 and "mudança não commitada" in rsujo.stderr
             and "pecas/claude/agents/pleno.md" in rsujo.stderr
             and not os.path.exists(os.path.join(psujo, ".claude")))
    rsim = rodar(psujo, *ARGS, "--simular", kit=kit_sujo)
    conferir("--simular continua livre com o kit sujo",
             rsim.returncode == 0 and "mudança não commitada" not in rsim.stderr)
    # Nome com espaço e acento numa pasta do manifesto: sem -z, o git escapa o nome e ele passava
    kit_acento = fake_kit("acento", ler(os.path.join(KIT, "atualizar.py")))
    escrever(os.path.join(kit_acento, "pecas/scripts/fixtures/anotação do dia.txt"), "rascunho\n")
    pacento = projeto("kit-acento")
    racento = rodar(pacento, *ARGS, kit=kit_acento)
    conferir("kit sujo com nome de espaço e acento numa pasta do manifesto: sai 1 e não copia nada",
             racento.returncode == 1 and "anotação do dia.txt" in racento.stderr
             and not os.path.exists(os.path.join(pacento, ".claude")))
    # O git do kit que não responde: sem saber se o kit está limpo, não instala (falha fechada)
    kit_quebrado = fake_kit("git-quebrado", ler(os.path.join(KIT, "atualizar.py")))
    escrever(os.path.join(kit_quebrado, ".git", "index"), "isto não é um índice do git")
    pquebrado = projeto("kit-git-quebrado")
    rquebrado = rodar(pquebrado, *ARGS, kit=kit_quebrado)
    conferir("git do kit que falha: o instalar sai 1, diz que não deu para conferir e não copia nada",
             rquebrado.returncode == 1 and "não deu para conferir" in rquebrado.stderr
             and not os.path.exists(os.path.join(pquebrado, ".claude")))

    fake = fake_kit("ordem", FAKE_ORDEM)
    po = projeto("ordem")
    ro = rodar(po, "--etapa", "maquina", "--runtimes", "claude", "--opcional", "custo=nao",
               "--sem-perguntas", kit=fake)
    visto = ler_json(os.path.join(po, "spec", "_fontes", "visto-pelo-atualizar.json"))
    conferir("o kit.json com as respostas explícitas chega ao atualizar",
             ro.returncode == 0 and visto == {
                 "runtimes": ["claude"], "opcionais": {"custo": False, "rodape": False}})
    conferir("o atualizar bem-sucedido aparece com ✓ na execução",
             any(l.strip().startswith("✓ peças do kit") for l in ro.stdout.splitlines()))

    fake = fake_kit("um", FAKE_UM)
    pu = projeto("atualizar-um")
    ru = rodar(pu, "--etapa", "maquina", "--runtimes", "claude", "--sem-perguntas", kit=fake)
    pend_um = pendencias_do_atualizar_de(pu, fake)
    conferir("retorno 1 do atualizar vira pendência da atualização com o caminho da peça, e o instalar sai 0",
             ru.returncode == 0 and tarefas_do_agente(ru.stdout) == 1 and "atualizar: kit v0" not in ru.stdout
             and [(i["onde"], i.get("problema")) for i in pend_um] == [("spec/_fontes/editada.md", "editada")]
             and "pergunta se troca pela do kit" in " ".join(pend_um[0]["texto"].split())
             and "atualizar" in pend_um[0]["texto"])
    conferir("o retorno 1 do atualizar avisa no stderr", "aviso:" in ru.stderr and "saiu 1" in ru.stderr)
    conferir("o atualizar com retorno 1 aparece com ! na execução",
             any(l.strip().startswith("! peças do kit") for l in ru.stdout.splitlines()))

    fake = fake_kit("erro", FAKE_ERRO)
    pe = projeto("atualizar-erro")
    rerro = rodar(pe, "--etapa", "maquina", "--runtimes", "claude", "--sem-perguntas", kit=fake)
    conferir("exceção do atualizar é falha da ação: saída 1, ✗ com o motivo e o roteiro do atualizar",
             rerro.returncode == 1 and "Traceback" not in rerro.stderr
             and any(l.strip().startswith("✗ peças do kit") for l in rerro.stdout.splitlines())
             and "RuntimeError: falha proposital do atualizar" in rerro.stdout
             and re.search(r"problemas(\.py)? atualizar-falhou", rerro.stdout) is not None)

    pbad = projeto("kit-json-ruim")
    arq_bad = os.path.join(pbad, "spec", "_fontes", "kit.json")
    escrever(arq_bad, "{ruim")
    rbad = rodar(pbad, "--etapa", "maquina", "--runtimes", "claude", "--sem-perguntas")
    conferir("kit.json ilegível sai 1 pedindo para corrigir ou apagar, sem sobrescrever",
             rbad.returncode == 1 and "corrija ou apague" in rbad.stderr
             and ler(arq_bad) == "{ruim" and not os.path.exists(os.path.join(pbad, ".claude")))

    pv = projeto("validacao")
    rv2 = rodar(pv, "--etapa", "maquina", "--sem-perguntas")
    conferir("sem TTY, a etapa maquina sem runtimes sai 2 nomeando a flag",
             rv2.returncode == 2 and "--runtimes" in rv2.stderr)
    conferir("--projeto igual ao kit, dentro dele ou inexistente sai 1",
             rodar(KIT, "--runtimes", "claude").returncode == 1
             and rodar(os.path.join(KIT, "instalador"), "--runtimes", "claude").returncode == 1
             and rodar(os.path.join(BASE, "nao-existe"), "--runtimes", "claude").returncode == 1)
    conferir("chave, valor, runtime ou etapa desconhecidos saem 2",
             rodar(pv, "--opcional", "xyz=sim").returncode == 2
             and rodar(pv, "--opcional", "custo=talvez").returncode == 2
             and rodar(pv, "--runtimes", "claude,gemini").returncode == 2
             and rodar(pv, "--etapa", "deploy").returncode == 2)
    conferir("--modelo fora do formato, do harness, do papel ou do valor sai 2",
             rodar(pv, "--modelo", "sem-formato").returncode == 2
             and rodar(pv, "--modelo", "claude:leve").returncode == 2
             and rodar(pv, "--modelo", "foo:leve=haiku").returncode == 2
             and rodar(pv, "--modelo", "claude:x=haiku").returncode == 2
             and rodar(pv, "--modelo", "claude:leve=gemini-x").returncode == 2)
    ro = rodar(pv, "--modelo", "opencode:leve=google/outro")
    conferir("--modelo do opencode fora da lista sai 2 com a lista da máquina",
             ro.returncode == 2 and "google/gemini-x" in ro.stderr and "google/gemini-mini" in ro.stderr)
    ro = rodar(pv, "--etapa", "modelos", "--modelo", "opencode:leve=google/gemini-x", "--sem-perguntas")
    conferir("--modelo do opencode na lista aceita na linha de comando", ro.returncode == 0)

    ppt = projeto("pty")
    antes_pty = foto(ppt)
    antes_home_pty = foto(HOME)
    codigo, saida = pty_rodar(ppt)
    conferir("no pseudo-terminal as perguntas saem, o resumo aparece e n sai 0 sem escrever",
             codigo == 0 and "Quais assistentes" in saida and "Como você quer instalar?" in saida
             and "Quais extras ligar?" in saida and "Modelos do Claude Code" in saida
             and "modelo leve no OpenCode" in saida
             and "Onde fica o ambiente de IA deste projeto?" in saida
             and "Ligar a trava de commit" in saida and "Resumo" in saida and "arquivos no projeto" in saida
             and "Instalar agora?" in saida and "instalação cancelada: nada foi escrito" in saida
             and foto(ppt) == antes_pty
             and foto(HOME) == antes_home_pty)

    # --- voltar: ← refaz a pergunta anterior, e "voltar e corrigir" refaz tudo, sem escrever ---
    pvolta = projeto("pty-voltar")
    antes_volta, antes_home_volta = foto(pvolta), foto(HOME)
    codigo, saida, faltou = pty_roteiro(pvolta, [
        ("Quais assistentes", b" \r"),                 # marca o claude
        ("Como você quer instalar?", b"\x1b[D"),      # ← volta para os agentes
        ("Quais assistentes", b"\r"),                  # a resposta dada volta marcada: Enter segue
        ("Como você quer instalar?", b"\x1b[B\r"),   # personalizar
        ("Quais extras", b"\r"),
        ("Modelos do Claude Code", b"\r"),
        ("Onde fica o ambiente de IA deste projeto?", b"\r"),   # o atalho marcado
        ("Ligar a trava de commit", b"\r"),
        ("Instalar agora?", b"\x1b[B\x1b[B\r"),     # voltar e corrigir
        ("Quais assistentes", b"\x1b"),               # as perguntas recomeçam; Esc cancela
    ])
    conferir("voltar: ← refaz a pergunta anterior e a confirmação refaz as perguntas, sem escrever",
             faltou is None and codigo == 130 and "← voltar" in saida
             and "instalação cancelada: nada foi escrito" in saida
             and foto(pvolta) == antes_volta and foto(HOME) == antes_home_volta)

    # --- a pergunta do ambiente (AC-2104, AC-2302): quatro atalhos, o Personalizado e um destino por grupo ---
    def texto_da_tela(saida):
        """A saída sem cor nem movimento do cursor, sem o fio da tela e com os espaços juntos."""
        return " ".join(re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida).replace("│", " ").split())

    AMBIENTE = "Onde fica o ambiente de IA deste projeto?"
    ate_o_ambiente = [("Quais assistentes", b" \r"), ("Como você quer instalar?", b"\x1b[B\r"),
                      ("Quais extras", b"\r"), ("Modelos do Claude Code", b"\r")]
    cancelar = ("Instalar agora?", b"\x1b[B\x1b[B\x1b[B\r")

    pamb = projeto("pty-ambiente")
    antes_amb = foto(pamb)
    # ↓↓ e ↑↑↑: o cursor passa pelos quatro atalhos (o 4 mostra a prévia com o aviso) e termina no primeiro
    codigo, saida, faltou = pty_roteiro(pamb, ate_o_ambiente + [
        (AMBIENTE, b"\x1b[B\x1b[B\x1b[A\x1b[A\x1b[A\r"), ("Ligar a trava de commit", b"\r"), cancelar])
    tela = texto_da_tela(saida)
    conferir("a tela pergunta onde fica o ambiente, com os quatro atalhos e o Personalizado",
             faltou is None and codigo == 0 and AMBIENTE in tela
             and all(r in tela for r in ("Tudo junto com o projeto", "A spec junto, o resto só nesta máquina",
                                         "Tudo só nesta máquina", "Num repositório à parte", "Personalizado"))
             and "o ambiente tem o próprio git" in tela and "saída de dado" not in tela
             and "O que vai ao git?" not in tela and "Guardar a spec/ e a docs/" not in tela
             and "Deixar a configuração da IA fora do git?" not in tela)
    conferir("cada atalho diz o que vai nos commits do projeto e se serve para dois devs no mesmo plano",
             all(t in tela for t in (
                 "Tudo vai nos commits do projeto: a spec, os planos, a configuração e as instruções.",
                 "A equipe recebe junto com o código. Dois devs podem dividir um mesmo plano.",
                 "Só a spec/ vai nos commits do projeto, e a equipe a recebe junto com o código.",
                 "Os planos e a configuração do agente ficam só nesta máquina.",
                 "Nada vai nos commits do projeto. Tudo fica só nesta máquina, e a equipe não recebe nada.",
                 "Os commits do projeto não levam nada do ambiente: ele tem os próprios commits, num repositório só dele, que começa nesta máquina.",
                 "Para a equipe usar também, o assistente ajuda a ligá-lo ao GitHub, GitLab ou outro servidor.",
                 "Ligado, dois devs podem dividir um mesmo plano.",
                 "o ambiente tem o próprio git, separado do código")))
    conferir("o atalho escolhido chega ao resumo, junto da trava, e cancelar não escreve nada",
             "git Tudo junto com o projeto · trava ligada" in tela and "instalação cancelada: nada foi escrito" in tela
             and foto(pamb) == antes_amb)

    # --- o recomendado com os dois assistentes: três telas, sem modelo do OpenCode, nada escrito ---
    prec = projeto("pty-recomendado")
    antes_rec = foto(prec)
    codigo, saida, faltou = pty_roteiro(prec, [
        ("Quais assistentes", b" \x1b[B \r"),                  # claude e opencode
        ("Como você quer instalar?", b"\r"),                   # recomendado
        ("Instalar agora?", b"\x1b[B\x1b[B\x1b[B\r"),          # cancelar
    ])
    tela_rec = texto_da_tela(saida)
    telas = ("Quais assistentes", "Como você quer instalar?", "Instalar agora?")  # as respostas dadas: ◇ de cada uma
    conferir("o recomendado com o Claude Code e o OpenCode faz três perguntas, sem modelo do OpenCode",
             faltou is None and codigo == 0 and all(t in tela_rec for t in telas)
             and re.findall(r"◇ (\w+)", tela_rec) == ["Projeto", "Agentes", "Instalação", "Resumo", "Instalar"]
             and not any(t in tela_rec for t in ("modelo forte no OpenCode", "modelo médio no OpenCode",
                                                 "modelo leve no OpenCode", "Quais extras ligar?",
                                                 "Modelos do Claude Code", "Ligar a trava de commit"))
             and "instalação cancelada: nada foi escrito" in tela_rec and foto(prec) == antes_rec)
    conferir("quem veio do Recomendado é mandado voltar, sem citar tela que não reaparece",
             "Volte com ←." in tela_rec and "escolha Personalizar" not in tela_rec)

    pajuda = projeto("pty-ambiente-ajuda")
    codigo, saida, faltou = pty_roteiro(pajuda, ate_o_ambiente + [(AMBIENTE, b"\x1b")])
    visto = texto_da_tela(saida)
    conferir("a pergunta do ambiente explica o que é, diz como mudar depois e o que o Personalizado faz",
             faltou is None and "São as regras do projeto (spec/)" in visto
             and "Dá para mudar depois: o instalar com --reconfigurar." in visto
             and "você escolhe parte por parte" in visto and "Para desfazer" not in visto)
    with open(os.path.join(KIT, "instalador", "tela", "instalacao.py"), encoding="utf-8") as f:
        conferir("o ambiente à parte diz que ganha um git próprio e que enviar é escolha da pessoa",
                 "ganha um git próprio, fora do projeto; enviar é escolha sua." in f.read())

    ppers = projeto("pty-ambiente-personalizado")
    codigo, saida, faltou = pty_roteiro(ppers, ate_o_ambiente + [
        (AMBIENTE, b"\x1b[B\x1b[B\x1b[B\r"),                    # Personalizado
        ("Ambiente de IA, parte por parte", b"\x1b[C\x1b[B\x1b[D"),   # a spec só aqui, os planos no projeto
        ("com os planos no projeto não existe", b"\r"),        # a combinação recusada não passa
        ("combinação recusada: escolha de novo", b""),
        ("Ambiente de IA, parte por parte", b"\x1b[D\r"),     # a spec volta ao projeto
        ("Ligar a trava de commit", b"\r"), cancelar])
    tela = texto_da_tela(saida)
    conferir("o Personalizado abre um destino por grupo, e a combinação recusada mostra a mensagem e não passa",
             faltou is None and codigo == 0 and "Ambiente de IA, parte por parte" in tela
             and all(g in tela for g in ("a spec", "os planos e o estado", "a configuração do agente", "as instruções"))
             and "spec só nesta máquina com os planos no projeto não existe" in tela
             and "combinação recusada: escolha de novo" in tela)
    conferir("o Personalizado depois da correção chega ao resumo com o destino de cada grupo",
             "Personalizado: a spec no projeto, os planos e o estado no projeto, a configuração do agente só nesta "
             "máquina, as instruções só nesta máquina · trava ligada" in tela)

    # o Personalizado tem três destinos por grupo: → → leva a spec ao repositório à parte, ↓ → leva os planos também
    ptres = projeto("pty-ambiente-tres")
    antes_tres = foto(ptres)
    codigo, saida, faltou = pty_roteiro(ptres, ate_o_ambiente + [
        (AMBIENTE, b"\x1b[B\x1b[B\x1b[B\r"),                    # Personalizado
        ("Ambiente de IA, parte por parte", b"\x1b[C\x1b[C\x1b[B\x1b[C\r"),  # a spec e os planos à parte
        ("Ligar a trava de commit", b"\r"), cancelar])
    tela = texto_da_tela(saida)
    conferir("o Personalizado oferece o repositório à parte para cada grupo, e cancelar não grava nada",
             faltou is None and codigo == 0 and "num repositório à parte" in tela
             and "instalação cancelada: nada foi escrito" in tela and foto(ptres) == antes_tres)

    # um kit.json legado reaberto aparece como o atalho equivalente, ou como "Personalizado: ...", e não é regravado
    legado = {"runtimes": ["claude"], "git": {"ignorar": "maquina", "versionar": "nenhum", "trava": True}}
    plega = projeto("pty-ambiente-legado")
    escrever(os.path.join(plega, "spec", "_fontes", "kit.json"), json.dumps(legado))
    antes_lega = foto(plega)
    codigo, saida, faltou = pty_roteiro(plega, [(AMBIENTE, b"\x03")], argumentos=("--etapa", "ignorar", "--reconfigurar"))
    tela = texto_da_tela(saida)
    conferir("o kit.json legado ignorar maquina e versionar nenhum aparece como o atalho Tudo só nesta máquina",
             faltou is None and codigo == 130 and "Nada vai nos commits do projeto." in tela
             and "Só a spec/ vai nos commits do projeto" not in tela and foto(plega) == antes_lega
             and ler_json(os.path.join(plega, "spec", "_fontes", "kit.json")) == legado)
    legado = {"runtimes": ["claude"], "git": {"ignorar": "time", "versionar": "docs", "trava": True}}
    plega2 = projeto("pty-ambiente-legado-pers")
    escrever(os.path.join(plega2, "spec", "_fontes", "kit.json"), json.dumps(legado))
    antes_lega2 = foto(plega2)
    codigo, saida, faltou = pty_roteiro(plega2, [(AMBIENTE, b"\r"), ("Ambiente de IA, parte por parte", b"\x03")],
                                        argumentos=("--etapa", "ignorar", "--reconfigurar"))
    tela = texto_da_tela(saida)
    conferir("o kit.json legado que nenhum atalho cobre aparece como Personalizado: ..., sem regravar",
             faltou is None and codigo == 130
             and "Personalizado: a spec no .gitignore do time, os planos e o estado no projeto, a configuração do "
                 "agente no .gitignore do time, as instruções no .gitignore do time" in tela
             and foto(plega2) == antes_lega2, (codigo, faltou, saida))

    # o atalho vira git.destinos, git.fora e git.mensagem no kit.json, sem o par legado
    pgrava = projeto("pty-ambiente-grava")
    codigo, saida, faltou = pty_roteiro(pgrava, ate_o_ambiente + [
        (AMBIENTE, b"\x1b[B\r"),                              # Tudo só nesta máquina
        ("Ligar a trava de commit", b"\r"), ("Instalar agora?", b"\r")], prazo=45)
    git_gravado = ler_json(os.path.join(pgrava, "spec", "_fontes", "kit.json")).get("git", {})
    conferir("escolher o atalho na tela grava git.destinos, git.fora e git.mensagem, e nenhum ignorar nem versionar",
             faltou is None and codigo == 0
             and git_gravado.get("destinos") == {"spec": "maquina", "planos": "maquina", "agente": "maquina",
                                                  "instrucoes": "maquina"}
             and git_gravado.get("mensagem") == "neutra" and "spec/" in git_gravado.get("fora", [])
             and "ignorar" not in git_gravado and "versionar" not in git_gravado and git_gravado.get("trava") is True)

    psim = projeto("pty-simular")
    antes_sim_pty = foto(psim)
    codigo, saida = pty_ate_o_fim(psim, "--simular")
    conferir("--simular sem --runtimes no terminal sai 2 e diz que o --simular não pergunta",
             codigo == 2 and "o --simular não pergunta" in saida and "Plano" not in saida
             and foto(psim) == antes_sim_pty)

    pconf = projeto("pty-confirma")
    codigo, saida = pty_rodar_confirmar(pconf)
    conferir("o seletor de modelos grava as respostas e a instalação segue",
             codigo == 0
             and "model: haiku" in ler(os.path.join(pconf, ".claude/agents/mecanico.md"))
             and "model: sonnet" in ler(os.path.join(pconf, ".claude/agents/pleno.md"))
             and ler_json(os.path.join(pconf, "opencode.json")).get("model") == "google/gemini-x"
             and ler_json(os.path.join(pconf, "opencode.json")).get("small_model")
             == "google/gemini-mini"
             and "model: google/gemini-x" in ler(os.path.join(pconf, ".opencode/agents/pleno.md")))

    # sem cursor não há seletor: a confirmação é uma linha, e sem o sim nada é gravado
    simples = dict(ENV, TERM="dumb")
    so_arquivos = ("--runtimes", "claude", "--etapa", "maquina")
    extras, gravar = ("Enter aceita: custo, rodape]: ", b"\n"), "Instalar agora? [S/n"

    def no_simples(nome, passos, kit=None):
        proj = projeto("pty-dumb-" + nome)
        antes = foto(proj)
        codigo, saida, faltou = pty_roteiro(proj, passos, argumentos=so_arquivos, kit=kit, env=simples)
        return codigo, saida, faltou, foto(proj) != antes

    codigo, saida, faltou, gravou = no_simples("nao", [extras, (gravar, b"n\n")])
    conferir("TERM=dumb: o instalar pergunta numa linha antes de gravar, e o não sai sem escrever",
             faltou is None and codigo == 0 and not gravou and "\x1b[" not in saida, saida)
    codigo, saida, faltou, gravou = no_simples("eof", [extras, (gravar, b"\x04")])
    conferir("TERM=dumb: fim da entrada na confirmação cancela com 130 e não grava",
             faltou is None and codigo == 130 and not gravou and "nada foi escrito" in saida, saida)
    codigo, saida, faltou, gravou = no_simples("ver", [
        extras, (gravar, b"a\n"), (".claude/settings.json", b""), (gravar, b"v\n"), extras, (gravar, b"n\n")])
    conferir("TERM=dumb: a mostra os arquivos e v volta às perguntas, sem gravar",
             faltou is None and codigo == 0 and not gravou, saida)
    codigo, saida, faltou, gravou = no_simples("sim", [extras, (gravar, b"s\n")])
    conferir("TERM=dumb: o s na confirmação grava", faltou is None and codigo == 0 and gravou, saida)
    sem_linha = fake_kit("sem-a-linha", ler(os.path.join(KIT, "atualizar.py")))
    fonte = ler(os.path.join(sem_linha, "instalar.py"))
    mutado = fonte.replace("if not terminal.disponivel():  # o seletor", "if False:  # o seletor")
    escrever(os.path.join(sem_linha, "instalar.py"), mutado)
    codigo, saida, faltou, gravou = no_simples("mutado", [extras], kit=sem_linha)
    conferir("mutação: sem a forma de linha, o terminal simples grava sem perguntar",
             mutado != fonte and gravar not in saida and gravou, saida)

    pctrl = projeto("pty-ctrl")
    antes_ctrl = foto(pctrl)
    antes_home_ctrl = foto(HOME)
    codigo, saida = pty_rodar(pctrl, ctrl_c=True)
    conferir("Ctrl-C nas perguntas sai 130 sem escrever, e diz que nada foi escrito",
             codigo == 130 and "Quais assistentes" in saida and foto(pctrl) == antes_ctrl
             and "instalação cancelada: nada foi escrito" in saida
             and foto(HOME) == antes_home_ctrl)
    limpa = re.sub(r"\x1b\[[0-9;]*m", "", saida)
    conferir("num terminal, o instalar abre com o topo do fio e confere o projeto antes de perguntar",
             "•  prumo" in limpa and "Projeto conferido" in limpa
             and limpa.index("Projeto conferido") < limpa.index("Quais assistentes"))


def main():
    try:
        preparar()
        provas()
    finally:
        limpar()
    if FALHAS:
        print(f"instalar: {len(FALHAS)} falha(s) de {TOTAL} provas")
        return 1
    print(f"instalar: tudo verde, {TOTAL} provas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
