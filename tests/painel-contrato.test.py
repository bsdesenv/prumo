#!/usr/bin/env python3
"""Prova as formas que as partes do painel trocam: o Retrato, o Lugar, o git, as frases e a bancada de cenários.

O Retrato: o vazio, o exemplo e os de um e de sete devs passam no conferir(); cada defeito plantado reprova. O pacote
só importa a biblioteca padrão e a si mesmo, na gramática do Python 3.8. O git: não herda o repositório de um gancho,
não mexe no índice, não pergunta senha e volta no prazo. A bancada: os 16 cenários montam com o
kit instalado de verdade, e o validador aceita o plano de cada um. Uso: python3 tests/painel-contrato.test.py
"""
import ast
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador.painel import contrato, frases  # noqa: E402
from instalador.painel.git import DO_REPOSITORIO, Repo  # noqa: E402

FALHAS = []
TOTAL = 0


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def com(retrato, muda):
    """Uma cópia do Retrato com um defeito plantado."""
    novo = copy.deepcopy(retrato)
    muda(novo)
    return novo


def de_devs(exemplo, n):
    """O exemplo com o primeiro plano refeito para `n` devs."""
    novo = copy.deepcopy(exemplo)
    plano = novo["planos"][0]
    plano["devs"] = n
    plano["frentes"] = [{"n": None if n == 1 else i, "pessoa": "Pessoa %d" % i, "titulo": "", "orientacao": ""}
                        for i in range(1, n + 1)]
    for i, tarefa in enumerate(plano["tarefas"]):
        tarefa["frente"] = plano["frentes"][i % n]["n"]
    return novo


# O Retrato
with open(os.path.join(RAIZ, "tests", "painel", "exemplo.json"), encoding="utf-8") as f:
    EXEMPLO = json.load(f)
conferir("o Retrato vazio passa", contrato.conferir(contrato.vazio()) == [], contrato.conferir(contrato.vazio())[:2])
conferir("o exemplo passa", contrato.conferir(EXEMPLO) == [], contrato.conferir(EXEMPLO)[:3])
for devs in (1, 2, 7):
    erros = contrato.conferir(de_devs(EXEMPLO, devs))
    conferir("um plano com devs: %d passa" % devs, erros == [], erros[:3])

DEFEITOS = (
    ("campo a mais", lambda r: r["projeto"].update(caminho="/home/ana"), "campo fora do contrato"),
    ("campo a menos", lambda r: r["planos"][0].pop("titulo"), "falta titulo"),
    ("tipo trocado", lambda r: r["planos"][0].update(devs="2"), "esperado int"),
    ("sim ou não no lugar de número", lambda r: r["planos"][0].update(devs=True), "esperado int"),
    ("estado fora da lista", lambda r: r["planos"][0]["tarefas"][0].update(estado="feita"), "não está em"),
    ("plano sem faixa", lambda r: r["planos"][0].update(frentes=[], tarefas=[], etapas=[]), "devs"),
    ("tarefa de faixa que não existe", lambda r: r["planos"][0]["tarefas"][0].update(frente=9), "não existe no plano"),
    ("número na faixa de um dev só", lambda r: r["planos"][0].update(
        devs=1, frentes=[{"n": 1, "pessoa": "Ana", "titulo": "", "orientacao": ""}]), "sem número"),
    ("hora sem a fonte", lambda r: r["planos"][0]["tarefas"][0].update(
        fim="2026-12-28T10:00:00-03:00", fimFonte=""), "andam juntos"),
    ("hora fora do formato", lambda r: r.update(lidoEm="2026-12-9T10:00:00-03:00"), "não é hora"),
    ("hora sem fuso", lambda r: r["agora"][0].update(desde="2026-12-18T09:15:00"), "não é hora"),
    ("dia que não existe", lambda r: r["planos"][0].update(data="2026-02-30"), "não é hora"),
    ("acontecimentos do mais antigo ao mais novo", lambda r: r["acontecimentos"].reverse(), "fora de ordem"),
    ("alguém sem nome no agora", lambda r: r["agora"][0].update(quem=""), "falta dizer quem"),
    ("tarefa parada sem dizer qual", lambda r: r["espera"][0].update(tipo="parada", tarefa=""), "falta dizer qual"),
    ("acontecimento de um plano que não veio", lambda r: r["acontecimentos"][0].update(plano="nenhum"), "não está no retrato"),
)
for nome, muda, esperado in DEFEITOS:
    erros = contrato.conferir(com(EXEMPLO, muda))
    conferir("o conferir reprova: " + nome, any(esperado in e for e in erros), erros[:2])

# Os nomes das faixas: só eles sabem se há um dev ou mais
solo = {"n": None, "pessoa": "Ana", "titulo": "", "orientacao": ""}
conferir("com um dev, a faixa é a pessoa, sem número",
         (contrato.nome_da_faixa(solo), contrato.rotulo_da_faixa(solo)) == ("Ana", ""))
conferir("com um dev sem nome, a faixa não vira frente", contrato.nome_da_faixa(dict(solo, pessoa="")) == "Quem conduz")
conferir("com mais de um, a faixa tem o número e o título",
         contrato.rotulo_da_faixa({"n": 2, "pessoa": "Beto", "titulo": "Tela", "orientacao": ""}) == "frente 2 · Tela")

# A hora: um formato só, no fuso de quem lê
conferir("a hora em UTC e a com fuso dão o mesmo instante",
         contrato.hora("2026-12-28T20:07:29Z") == contrato.hora("2026-12-28T17:07:29-03:00") != "")
conferir("o que não é hora vira vazio, e a sem fuso também: não se inventa",
         [contrato.hora(x) for x in ("", "ontem", None, "2026-12-28", "2026-12-28T10:00:00")] == [""] * 5)

# O Lugar: os caminhos saem todos dele
lugar = contrato.Lugar("/x/loja", gitdir="/x/loja/.git/worktrees/b", comum="/x/loja/.git")
conferir("o desenho fica na pasta de trabalho, e o resto, no que é de todas",
         (lugar.painel, lugar.codigo, lugar.fatos) == ("/x/loja/.git/worktrees/b/prumo/painel",
                                                       "/x/loja/.git/prumo/painel/codigo", "/x/loja/.git/prumo/fatos"))
conferir("sem git, não há onde guardar", contrato.Lugar("/x/loja").painel == contrato.Lugar("/x/loja").guarda == "")

# As frases
vazio = contrato.vazio()
conferir("sem plano, a frase diz isso", frases.agora(vazio) == "Ainda não há plano neste projeto.", frases.agora(vazio))
parado = com(EXEMPLO, lambda r: r.update(agora=[], espera=[]))
seguinte = frases.proxima(parado)
conferir("sem ninguém trabalhando, a frase mostra a próxima e não inventa",
         frases.agora(parado) == "Nenhuma tarefa em andamento." + (
             " A próxima é a %s, “%s”." % (seguinte[1]["id"], seguinte[1]["titulo"]) if seguinte else ""), frases.agora(parado))
item = {"plano": EXEMPLO["planos"][0]["id"], "tarefa": EXEMPLO["planos"][0]["tarefas"][0]["id"], "frente": None, "quem": "Ana",
        "agente": "pleno", "desde": "", "ultimo": "", "semNoticia": False, "fonte": "agente"}
cinco = com(parado, lambda r: r.update(agora=[dict(item, quem=q) for q in ("Ana", "Beto", "Caio", "Duda", "Eva")]))
conferir("a frase nomeia três pessoas e conta as outras",
         "Caio está na" in frases.agora(cinco) and frases.agora(cinco).endswith("Mais 2 pessoas estão trabalhando."), frases.agora(cinco))
esperas = com(parado, lambda r: r.update(espera=[dict(e, por="Beto") for e in EXEMPLO["espera"][:2]]))
conferir("a frase diz por quem se espera", frases.agora(esperas).endswith("por Beto."), frases.agora(esperas))
so_proposto = com(parado, lambda r: r.update(planos=[p for p in r["planos"] if p["estado"] == "proposto"]))
conferir("do plano que espera o sim, nenhuma tarefa é a próxima",
         so_proposto["planos"] and frases.agora(so_proposto) == "Nenhuma tarefa em andamento.", frases.agora(so_proposto))
conferir("cada espera diz quem espera, por quem e desde quando", [frases.espera(dict(EXEMPLO["espera"][0], **m)) for m in (
    {"tipo": "responder", "titulo": "Qual?", "de": "Beto", "por": "Ana"}, {"tipo": "responder", "titulo": "Qual?", "de": "", "por": "", "desde": ""},
    {"tipo": "aprovar", "titulo": "Cupom", "por": "Ana", "desde": "2026-12-28"},
    {"tipo": "parada", "tarefa": "T-9", "titulo": "Preço", "por": "Ana", "desde": ""})] == [
        "Beto espera a resposta de Ana: “Qual?”, desde 18 dez, 11:40.", "Uma pergunta espera a resposta de alguém: “Qual?”.",
        "O plano “Cupom” espera o sim de Ana, desde 28 dez.", "A T-9, “Preço”, parou e espera por Ana."])
conferir("todo tipo do contrato tem frase", all(frases.espera(dict(EXEMPLO["espera"][0], tipo=t)) for t in contrato.TIPOS_ESPERA)
         and all(frases.acontecimento(dict(EXEMPLO["acontecimentos"][0], tipo=t)) for t in contrato.TIPOS_ACONTECIMENTO))
conferir("a lista de nomes", [frases.lista(x) for x in ([], ["Ana"], ["Ana", "Beto"], ["Ana", "", "Beto", "Caio"])]
         == ["", "Ana", "Ana e Beto", "Ana, Beto e Caio"])
conferir("a data sai sempre inteira", frases.quando("2026-12-28T17:40:00-03:00") == "28 dez, 17:40")
conferir("no terminal, a hora sai pelo tempo que passou",
         frases.ha("2026-12-28T17:40:00-03:00", "2026-12-28T17:52:10-03:00") == "há 12 min"
         and frases.ha("2026-12-28T17:52:00-03:00", "2026-12-28T17:52:10-03:00") == "há 1 min")

# O pacote: a cópia que os gatilhos rodam não tem o resto do kit do lado (D1)
DO_KIT = {os.path.splitext(n)[0] for n in os.listdir(RAIZ)}
PACOTE = os.path.join(RAIZ, "instalador", "painel")


def fora_da_regra(texto, funda):
    """O que um módulo do painel não pode ter; `funda` é quantas pastas ele está abaixo do pacote."""
    achados = re.findall(r"\.remove(?:prefix|suffix)\(|functools\.cache\b", texto)  # só do Python 3.9 em diante
    for no in ast.walk(ast.parse(texto, feature_version=(3, 8))):
        if isinstance(no, ast.ImportFrom) and no.level > funda + 1:
            achados.append("import que sai do pacote")
        nomes = [a.name for a in no.names] if isinstance(no, ast.Import) else (
            [no.module] if isinstance(no, ast.ImportFrom) and not no.level else [])
        achados += [n for n in nomes if n.split(".")[0] in DO_KIT]
    return achados


def privado_de_outro(texto):
    """O nome com "_" que um módulo do painel pega de outro."""
    arvore = ast.parse(texto)
    importados = [a for no in ast.walk(arvore) if isinstance(no, ast.ImportFrom) and no.level for a in no.names]
    nomes = {a.asname or a.name for a in importados}
    return [a.name for a in importados if a.name.startswith("_")] + sorted(
        "%s.%s" % (no.value.id, no.attr) for no in ast.walk(arvore) if isinstance(no, ast.Attribute)
        and isinstance(no.value, ast.Name) and no.value.id in nomes and re.match(r"_(?!_)", no.attr))


for pasta, _, nomes in os.walk(PACOTE):
    for nome in sorted(n for n in nomes if n.endswith(".py")):
        caminho = os.path.join(pasta, nome)
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
        achados = fora_da_regra(fonte, os.path.relpath(caminho, PACOTE).count(os.sep))
        conferir("o %s só depende do pacote e do Python 3.8" % os.path.relpath(caminho, PACOTE), achados == [], achados)
        privados = privado_de_outro(fonte)
        conferir("o %s não usa nome privado de outro módulo" % os.path.relpath(caminho, PACOTE), not privados, privados)
conferir("a regra do pacote reprova o que sai dele", all(fora_da_regra(t, 0) for t in (
    "from .. import ui", "import instalador.ui", "from instalador.nucleo import x", "x.removeprefix('a')")))

conferir("a regra do nome privado reprova quem pega o de outro", all(privado_de_outro(t) for t in (
    "from . import terminal\nterminal._sinal()", "from .frases import _data")))

# O git
do_git = subprocess.run(["git", "rev-parse", "--local-env-vars"], stdout=subprocess.PIPE).stdout.decode().split()
sobra = set(do_git) - DO_REPOSITORIO - {"GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}
conferir("a lista do que limpar cobre a do git desta máquina", not sobra, sobra)


class PedeSenha(BaseHTTPRequestHandler):
    """Um servidor de git que só responde a quem tem senha."""
    def do_GET(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="x"')
        self.end_headers()

    def log_message(self, *_):
        pass


def programa(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n" + texto)
    os.chmod(caminho, 0o755)
    return caminho


with tempfile.TemporaryDirectory(prefix="painel-git-") as pasta:
    for nome in ("certo", "errado"):
        subprocess.run(["git", "init", "-q", os.path.join(pasta, nome)], check=True)
    certo = os.path.join(pasta, "certo")
    with open(os.path.join(certo, "ação.txt"), "w", encoding="utf-8") as f:
        f.write("x\n")
    subprocess.run(["git", "-C", certo, "add", "-A"], check=True)
    indice = os.path.join(certo, ".git", "index")
    os.utime(os.path.join(certo, "ação.txt"), (1, 1))  # o git status comum regravaria o índice por causa disto
    with open(indice, "rb") as f:
        antes = f.read()
    os.environ["GIT_DIR"] = os.path.join(pasta, "errado", ".git")
    try:
        topo = Repo(certo).rodar("rev-parse", "--show-toplevel")
        estado = Repo(certo).rodar("status", "--porcelain")
    finally:
        del os.environ["GIT_DIR"]
    with open(indice, "rb") as f:
        depois = f.read()
    conferir("o git não herda o repositório de quem o chamou", topo == os.path.realpath(certo), topo)
    conferir("o nome com acento sai como é", estado == "A  ação.txt", estado)
    conferir("olhar o estado não regrava o índice", antes == depois)
    conferir("o git que falha volta None", Repo(certo).rodar("show", "nada") is None)
    vivo = os.path.join(pasta, "vivo")
    lento = programa(os.path.join(pasta, "lento"), "sleep 3; touch '%s'\n" % vivo)
    inicio = time.time()
    resposta = Repo(certo).rodar("-c", "alias.lento=!" + lento, "lento", prazo=1)
    durou = time.time() - inicio
    time.sleep(3)
    conferir("no prazo, o git some com o que ele abriu", resposta is None and durou < 2.5 and not os.path.exists(vivo), durou)

    perguntou, ssh = os.path.join(pasta, "perguntou"), os.path.join(pasta, "ssh-da-pessoa")
    servidor = HTTPServer(("127.0.0.1", 0), PedeSenha)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    endereco = "http://127.0.0.1:%d/x.git" % servidor.server_port
    antes = dict(os.environ)
    os.environ.update(GIT_ASKPASS=programa(os.path.join(pasta, "janela"), "touch '%s'; echo x\n" % perguntou), NO_PROXY="*")
    try:
        conferir("a busca que pede senha falha sem perguntar", Repo(certo).rodar("fetch", "-q", endereco, rede=True) is None
                 and not os.path.exists(perguntou))
        subprocess.run(["git", "-C", certo, "fetch", "-q", endereco], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        conferir("o git comum perguntaria, e a prova de cima vale", os.path.exists(perguntou))
    finally:
        os.environ.clear()
        os.environ.update(antes)
        servidor.shutdown()
    subprocess.run(["git", "-C", certo, "config", "core.sshCommand", programa(ssh + ".sh", "touch '%s'; exit 1\n" % ssh)], check=True)
    Repo(certo).rodar("fetch", "-q", "ssh://git@exemplo.test/x.git", rede=True)
    conferir("a busca usa o comando de ssh que a pessoa configurou", os.path.exists(ssh))

    # Num clone parcial, o git vai ao servidor até para ler um arquivo antigo
    subprocess.run(["git", "-C", certo, "config", "uploadpack.allowFilter", "true"], check=True)
    subprocess.run(["git", "-C", certo, "-c", "user.name=Ana", "-c", "user.email=ana@exemplo.test", "commit", "-qm", "x"],
                   check=True)
    parcial = os.path.join(pasta, "parcial")
    subprocess.run(["git", "clone", "-q", "--no-checkout", "--filter=blob:none", "file://" + certo, parcial], check=True)
    ler = ("cat-file", "-p", "HEAD:ação.txt")
    conferir("num clone parcial, ler não vai ao servidor", Repo(parcial).rodar(*ler) is None)
    conferir("com a rede pedida ele iria, e a prova de cima vale", Repo(parcial).rodar(*ler, rede=True) is not None)


# A bancada
def caso(cenario):
    """Monta um cenário e devolve o que estiver errado nele."""
    erros = []
    with banca.Maquina() as m:
        p = banca.montar(m, cenario)
        pasta = os.path.join(p.pasta, "docs", "plans")
        planos = [x for x in (os.listdir(pasta) if os.path.isdir(pasta) else ()) if x.endswith(".md") and x != "README.md"]
        esperado = {"outra-pasta": 0, "sem-plano": 0, "sem-prumo": 0, "sem-git": 0}.get(cenario, 1)
        if cenario != "kit" and len(planos) != esperado:
            erros.append("%d planos" % len(planos))
        for nome in planos if cenario != "kit" else ():
            codigo, saida = p.rodar("sh", os.path.join(RAIZ, "pecas/scripts/verificar-plano.sh"), "docs/plans/" + nome)
            if codigo != 0:
                erros.append(saida[:200])
        if cenario != "sem-git" and p.git("status", "--porcelain"):
            erros.append("a pasta ficou suja: " + p.git("status", "--porcelain")[:100])
        if cenario in ("so-claude", "so-opencode"):
            respostas = p.entregar("T-002", "claude" if cenario == "so-claude" else "opencode")
            if not respostas or any(codigo for codigo, _ in respostas):
                erros.append("a entrega da tarefa: %r" % (respostas,))
        if cenario in ("so-opencode", "aparte") and len(set(p.plantar_chaves().values())) < 11:
            erros.append("faltou plantar chave")
    return erros


with ThreadPoolExecutor(8) as ex:
    for cenario, erros in zip(banca.CENARIOS, ex.map(caso, banca.CENARIOS)):
        conferir("o cenário %s monta" % cenario, erros == [], erros)

print("painel-contrato: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
