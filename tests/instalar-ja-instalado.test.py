#!/usr/bin/env python3
"""O instalar num projeto que já tem o prumo: a tela diz a versão, quantos arquivos mudam e faz a
pergunta certa; em dia, não pergunta nada.

Monta um kit próprio (os arquivos deste, num git novo) com três versões: a v9.0.0, instalada nos
projetos; a v9.1.0, que muda três peças; e a v9.2.0, que só muda o número. Roda num terminal de 73
colunas e confere os números contra o diagnóstico do atualizar.

Mutações que o deixam vermelho: a previsão conta as peças paradas como se mudassem; o em dia volta a
perguntar; o voltar não reabre o que o kit.json guarda.
"""
import fcntl
import hashlib
import json
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(AQUI)
TECLAS = {"enter": b"\r", "baixo": b"\x1b[B", "ctrl-c": b"\x03"}
FALHAS, TOTAL = [], []
BASE = os.path.realpath(tempfile.mkdtemp(prefix="ja-instalado-"))
# sem claude nem opencode no PATH: o fim não oferece abrir assistente nenhum
ENV = dict(os.environ, HOME=os.path.join(BASE, "home"), GIT_CONFIG_GLOBAL=os.path.join(BASE, "gitconfig"),
           PATH=os.pathsep.join([os.path.dirname(sys.executable), "/usr/bin", "/bin"]),
           TERM="xterm", NO_COLOR="1")
ENV.pop("COLUMNS", None)
ENV.pop("LINES", None)


def conferir(nome, ok, detalhe=""):
    TOTAL.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)
    if not ok:
        FALHAS.append(nome)
        print("       | " + detalhe[-1500:])


def git(pasta, *argumentos):
    return subprocess.run(["git", "-C", pasta] + list(argumentos), env=ENV, check=True, capture_output=True,
                          text=True).stdout


def escrever(caminho, texto, modo="w"):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, modo, encoding="utf-8") as f:
        f.write(texto)


def foto(pasta):
    """O conteúdo de cada arquivo do projeto, com o .git/config e o exclude, que o instalar escreve."""
    achado = {}
    for raiz, pastas, arquivos in os.walk(pasta):
        pastas[:] = [d for d in pastas if d not in ("objects", "__pycache__")]
        for a in arquivos:
            if a == "index":
                continue
            with open(os.path.join(raiz, a), "rb") as f:
                achado[os.path.relpath(os.path.join(raiz, a), pasta)] = hashlib.sha1(f.read()).hexdigest()
    return achado


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def montar_kit():
    """O kit deste clone, sem os testes e a documentação, num git próprio; devolve a pasta."""
    kit = os.path.join(BASE, "kit")
    lista = subprocess.run(["git", "-C", KIT, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True,
                           check=True).stdout.decode("utf-8").split("\0")
    for rel in lista:
        origem = os.path.join(KIT, rel)
        if rel and rel.split("/")[0] not in ("tests", "docs") and os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(kit, rel)), exist_ok=True)
            shutil.copy2(origem, os.path.join(kit, rel))
    git(kit, "init", "-q")
    marcar(kit, "v9.0.0")
    return kit


def marcar(kit, tag):
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "--allow-empty", "-m", tag)
    git(kit, "tag", tag)


def projeto(nome, *flags):
    proj = os.path.join(BASE, nome)
    os.makedirs(proj)
    git(proj, "init", "-q")
    r = subprocess.run([sys.executable, os.path.join(KITV, "instalar.py"), "--projeto", proj, "--runtimes", "claude",
                        "--recomendado"] + list(flags), env=ENV, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return proj


def atualizar(proj):
    r = subprocess.run([sys.executable, os.path.join(KITV, "atualizar.py"), "--projeto", proj], env=ENV,
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def estados(saida, estado):
    return len(re.findall(r"(?m)^  %s\s" % estado, saida))


def rodar(proj, passos, flags=(), colunas=73, prazo=60, cru=None):
    """instalar num terminal de `colunas` colunas; cru, uma lista, recebe o texto com as linhas. passos são (texto esperado, teclas). Devolve (código, o texto
    sem os trilhos e com os espaços juntos, o que não apareceu)."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, os.path.join(KITV, "instalar.py"), "--projeto", proj]
                  + list(flags), ENV)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 60, colunas, 0, 0))
    lido, visto, passos, limite = b"", 0, list(passos), time.time() + prazo
    while time.time() < limite:
        if select.select([fd], [], [], 0.3)[0]:
            try:
                bloco = os.read(fd, 65536)
            except OSError:
                break
            if not bloco:
                break
            lido += bloco
        elif passos and passos[0][0].encode("utf-8") in lido[visto:]:
            visto = len(lido)
            for tecla in passos.pop(0)[1].split(","):
                os.write(fd, TECLAS[tecla])
                time.sleep(0.05)
    else:
        os.kill(pid, signal.SIGKILL)
    _, status = os.waitpid(pid, 0)
    os.close(fd)
    texto = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", lido.decode("utf-8", "replace"))
    codigo = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    if cru is not None:
        cru.extend(texto.replace("\r", "").split("\n"))
    return codigo, " ".join(texto.replace("│", " ").split()), [p[0] for p in passos]


escrever(ENV["GIT_CONFIG_GLOBAL"], "[user]\n name = T\n email = t@example.invalid\n")
os.makedirs(ENV["HOME"])
KITV = montar_kit()

em_dia = projeto("em-dia")
antigo = projeto("antigo")
editado = projeto("editado")
fundido = projeto("fundido", "--modelo", "claude:principal=sonnet", "--modelo", "claude:pleno=sonnet")
sem_custo = projeto("sem-custo", "--opcional", "custo=nao", "--opcional", "rodape=nao")
herdeiro = projeto("herdeiro")

# --- a resposta desta rodada entra na conta antes de ser gravada ---
codigo, tela, faltou = rodar(sem_custo, [("Instalar agora?", "enter")], ["--opcional", "custo=sim"])
previsto = re.search(r"vai criar (\d+) arquivos do kit", tela)
feito = re.search(r"✓ arquivos do kit (\d+) arquivos", tela)
codigo_diag, diag = atualizar(sem_custo)
conferir("ligar um extra: a conta prevista já traz as peças dele, e é a mesma do fim",
         not faltou and codigo == 0 and previsto and feito and previsto.group(1) == feito.group(1)
         and codigo_diag == 0 and "Atualizar agora?" not in tela, tela + diag)

# --- a mesma versão: em dia, sem pergunta e sem escrever ---
antes = foto(em_dia)
codigo, tela, faltou = rodar(em_dia, [])
conferir("em dia: diz a versão instalada e que está em dia, sem pergunta nenhuma",
         codigo == 0 and "prumo já instalado, na v9.0.0" in tela and "esta é a" not in tela
         and "o prumo já está em dia, na v9.0.0" in tela and "Tudo em dia" in tela and "agora?" not in tela
         and "vai escrever" not in tela, tela)
conferir("em dia: o segundo passo ainda falta, e a frase para o assistente continua no fim",
         "continue a instalação do prumo" in tela.lower() or "Continue a instalação" in tela, tela)
conferir("em dia: nada foi escrito", foto(em_dia) == antes)

linhas = []
codigo, tela, faltou = rodar(em_dia, [], colunas=60, cru=linhas)
ditas = linhas[next(n for n, x in enumerate(linhas) if "Projeto conferido" in x) + 1:]
ditas = ditas[:next(n for n, x in enumerate(ditas) if "Tudo em dia" in x)]
conferir("em 60 colunas: o que a tela diz de quem já tem o prumo quebra entre palavras",
         "suas respostas valem: só pergunto o que ficou em aberto" in tela and ditas
         and all(len(x) <= 60 for x in ditas), "\n".join(x for x in ditas if len(x) > 60))

# quem reabre as escolhas e não muda nada: conclui, sem a pergunta de instalar. A primeira reabertura grava o
# ambiente por grupo, que a instalação por flags não grava; da segunda em diante não há o que gravar.
perguntas = [("Quais assistentes", "enter"), ("Quais extras", "enter"), ("Modelos do Claude Code", "enter"),
             ("Onde fica o ambiente", "enter"), ("trava de commit", "enter")]
codigo, tela, faltou = rodar(em_dia, perguntas + [("Instalar agora?", "enter")], ["--reconfigurar"])
assert not faltou and codigo == 0, tela
antes = foto(em_dia)
codigo, tela, faltou = rodar(em_dia, perguntas + [("Nada mudou. Concluir?", "enter")], ["--reconfigurar"])
fim = tela[tela.rfind("Nada mudou. Concluir?"):]
conferir("reaberto sem mudar nada: pergunta se conclui, com voltar e cancelar, e nunca se instala",
         not faltou and codigo == 0 and "Voltar e corrigir" in fim and "Cancelar" in fim
         and "Ver os arquivos" not in fim and "agora?" not in tela, tela)
conferir("concluir termina como o em dia: diz Tudo em dia e não escreve nada",
         "Tudo em dia nada foi escrito" in fim and "Instalando" not in tela and foto(em_dia) == antes, tela)

# outra máquina, mesmo projeto: a trava não está ligada aqui, e isso ainda se grava
git(em_dia, "config", "--unset", "core.hooksPath")
codigo, tela, faltou = rodar(em_dia, [("Instalar agora?", "enter")])
conferir("mesma versão com a trava desligada nesta máquina: pergunta, e liga",
         not faltou and codigo == 0 and "nenhum arquivo do kit muda; vai gravar o que falta" in tela
         and git(em_dia, "config", "--get", "core.hooksPath").strip() != "", tela)

# --- a trava já estava e a lista não: a conta diz a conf que sai, e o fim diz o que foi herdado ---
os.remove(os.path.join(herdeiro, ".claude", "guarda.json"))
conf = os.path.join(herdeiro, ".claude", "hooks", "safety-net.conf")
escrever(conf, "BANCO_NASCE_DE_MIGRATION=1\n")
antes = foto(herdeiro)
codigo, tela, faltou = rodar(herdeiro, [("Atualizar agora?", "baixo,enter"), ("Atualizar agora?", "ctrl-c")])
junta = " ".join(x.strip().lstrip("|│").strip() for x in tela.splitlines())
conferir("a lista que falta: a conta cria 1 arquivo e apaga a conf, e cancelar não escreve",
         not faltou and codigo == 130 and "criar 1" in junta and "apagar 1 arquivo" in junta
         and ".claude/hooks/safety-net.conf" in tela and foto(herdeiro) == antes, tela)
codigo, tela, faltou = rodar(herdeiro, [("Atualizar agora?", "enter")])
conferir("a lista que falta: o fim diz com quantas regras ela nasceu e que a conf saiu",
         not faltou and codigo == 0 and "com 10 regras que saíram do prumo" in tela and "safety-net.conf saiu" in tela
         and not os.path.exists(conf), tela)

# --- a v9.1.0 muda três peças soltas; a de um grupo fica para o projeto editado ---
manifesto = ler_json(os.path.join(KITV, "maquina.json"))["pecas"]
sozinhas = [p for p in manifesto if [q["grupo"] for q in manifesto].count(p["grupo"]) == 1]
soltas = [p for p in sozinhas if os.path.isfile(os.path.join(antigo, p["destino"]))]
assert len(soltas) >= 5, soltas
for p in soltas[:3]:
    escrever(os.path.join(KITV, p["origem"]), "\n# v9.1.0\n", "a")
marcar(KITV, "v9.1.0")
os.remove(os.path.join(antigo, soltas[3]["destino"]))  # uma peça que sumiu: o atualizar a traz de volta

codigo_diag, diag = atualizar(antigo)
conferir("o atalho de conferência: o atualizar conta 3 defasadas e 1 que falta",
         codigo_diag == 1 and estados(diag, "defasada") == 3 and estados(diag, "falta") == 1, diag)
antes = foto(antigo)
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "ctrl-c")])
conferir("versão antiga: diz de que versão para que versão e quantos arquivos, com os números do atualizar",
         not faltou and "prumo já instalado, na v9.0.0" in tela and "esta é a v9.1.0" in tela
         and "vai atualizar 3 arquivos do kit e criar 1, da v9.0.0 para a v9.1.0" in tela
         and "o que você editou fica como está" in tela and "Instalar agora?" not in tela
         and "vai escrever" not in tela and "peças antigas" not in tela, tela)
conferir("versão antiga: cancelar fala em atualização e não escreve nada",
         codigo == 130 and "atualização cancelada: nada foi escrito" in tela and foto(antigo) == antes, tela)
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "baixo,enter"), ("Atualizar agora?", "ctrl-c")])
junta = " ".join(x.strip().lstrip("|│").strip() for x in tela.splitlines())
conferir("Ver os arquivos numa atualização: as peças que mudam e as novas, com os números do resumo",
         not faltou and "atualizar 3 arquivos" in junta and "criar 1 arquivo" in junta
         and all(p["destino"] in tela for p in soltas[:4]) and soltas[4]["destino"] not in tela
         and foto(antigo) == antes, tela)
antes = foto(antigo)
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "enter")])
conferir("aplicar: o fim diz Atualizado, com os mesmos 4 arquivos e o registro da versão, à parte",
         not faltou and codigo == 0 and "Atualizando" in tela and "Atualizado em" in tela
         and "4 arquivos, mais o registro da versão" in tela and "Instalado" not in tela, tela)
codigo_diag, diag = atualizar(antigo)
conferir("depois do instalar, o atualizar sai em dia", codigo_diag == 0
         and ler_json(os.path.join(antigo, "spec", "_fontes", "kit.json"))["versao"] == "v9.1.0", diag)

# --- o arquivo que a pessoa editou não é tocado ---
meu = os.path.join(editado, soltas[4]["destino"])
escrever(meu, "\n# meu\n", "a")
antes = foto(editado)[soltas[4]["destino"]]
codigo, tela, faltou = rodar(editado, [("Atualizar agora?", "enter")])
codigo_diag, diag = atualizar(editado)
conferir("com um arquivo editado: ele fica como estava, e o atualizar só aponta ele",
         not faltou and foto(editado)[soltas[4]["destino"]] == antes and estados(diag, "editada") == 1
         and estados(diag, "defasada") == 0, tela + diag)
antes = foto(editado)
codigo, tela, faltou = rodar(editado, [])
conferir("só o editado difere: diz que não há o que atualizar e não pergunta",
         codigo == 0 and "o que difere da v9.1.0 você editou, e fica como está" in tela and "agora?" not in tela
         and foto(editado) == antes, tela)

# --- o editado segura o resto do grupo, e a conta não promete o que fica parado ---
grupos = {}
for p in manifesto:
    if p.get("grupo") and os.path.isfile(os.path.join(fundido, p["destino"])):
        grupos.setdefault(p["grupo"], []).append(p)
par = next(g for g in grupos.values() if len(g) >= 2)
escrever(os.path.join(KITV, par[0]["origem"]), "\n# v9.1.1\n", "a")
marcar(KITV, "v9.1.1")
escrever(os.path.join(fundido, par[1]["destino"]), "\n# meu\n", "a")
codigo, tela, faltou = rodar(fundido, [("Atualizar agora?", "baixo,baixo,enter"),
                                       ("Quais assistentes", "enter"), ("Quais extras", "enter"),
                                       ("Modelos do Claude Code", "ctrl-c")])
codigo_diag, diag = atualizar(fundido)
conferir("o arquivo parado pelo editado do mesmo grupo sai da conta e é dito à parte",
         "vai atualizar 3 arquivos do kit, da v9.0.0 para a v9.1.1" in tela
         and "1 arquivo espera junto, por estar ligado a um que você editou" in tela
         and estados(diag, "defasada") == 4, tela + diag)
conferir("modelo repetido com a pergunta na tela: manda escolher Voltar e corrigir, sem flag",
         "Para trocar, escolha Voltar e corrigir." in tela and "--modelo" not in tela, tela)
conferir("Voltar e corrigir chega à tela dos modelos num projeto já instalado", not faltou, tela)

# --- as versões seguintes: o que mudou desde a anterior, e só o número ---
marcar(KITV, "v9.2.0")
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "enter")])
conferir("uma peça só: o singular, da versão anterior para a nova",
         not faltou and "vai atualizar 1 arquivo do kit, da v9.1.0 para a v9.2.0" in tela, tela)
marcar(KITV, "v9.3.0")
antes = foto(antigo)
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "baixo,enter"), ("Atualizar agora?", "enter")])
mudaram = [a for a, conteudo in foto(antigo).items() if antes.get(a) != conteudo]
conferir("só a versão: Ver os arquivos mostra o kit.json, o fim conta 1 arquivo e é o único que o disco mudou",
         "spec/_fontes/kit.json" in tela and "a versão v9.3.0 foi anotada no projeto (1 arquivo)" in tela
         and "nada foi escrito" not in tela and mudaram == [os.path.join("spec", "_fontes", "kit.json")],
         tela + str(mudaram))
codigo_diag, diag = atualizar(antigo)
conferir("sem arquivo nenhum: a tela diz que só anota a versão nova",
         not faltou and "nenhum arquivo do kit muda; vai anotar a v9.3.0 no projeto" in tela and codigo_diag == 0
         and ler_json(os.path.join(antigo, "spec", "_fontes", "kit.json"))["versao"] == "v9.3.0", tela + diag)

# --- a peça que saiu do kit aparece em "Ver os arquivos" como apagada ---
aposentada = soltas[2]
novo_manifesto = ler_json(os.path.join(KITV, "maquina.json"))
novo_manifesto["pecas"] = [p for p in novo_manifesto["pecas"] if p["destino"] != aposentada["destino"]]
novo_manifesto["aposentadas"].append({"destino": aposentada["destino"], "motivo": "saiu do kit",
                                      "entregues": [git(antigo, "hash-object", "--", aposentada["destino"]).strip()]})
escrever(os.path.join(KITV, "maquina.json"), json.dumps(novo_manifesto, ensure_ascii=False, indent=1) + "\n")
marcar(KITV, "v9.4.0")
codigo, tela, faltou = rodar(antigo, [("Atualizar agora?", "baixo,enter"), ("Atualizar agora?", "ctrl-c")])
junta = " ".join(x.strip().lstrip("|│").strip() for x in tela.splitlines())
conferir("Ver os arquivos: a peça que sai do kit aparece em apagar, com o mesmo número do resumo",
         not faltou and "apagar 1 arquivo" in junta and aposentada["destino"] in tela and "apagar 1 arquivo do kit" in junta, tela)

shutil.rmtree(BASE, ignore_errors=True)
print("já instalado: %d falha(s)   (%d ok)" % (len(FALHAS), len(TOTAL) - len(FALHAS)))
sys.exit(1 if FALHAS else 0)
