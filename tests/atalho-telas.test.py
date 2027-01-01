#!/usr/bin/env python3
"""As telas que o ./prumo chama: o começo do comando é o atalho, e o npx segue onde o texto vai a outra pessoa ou a
um arquivo.

Monta o pacote com a kit_do_npm de manutencao/gerar-demonstracoes.py e instala nele dois projetos iguais, cada um com o
atalho do kit copiado para a raiz. Os mesmos comandos rodam nos dois, na mesma ordem: num pelo ./prumo, com um npx de
mentira no PATH que chama o bin/prumo.mjs do pacote; no outro, direto pelo bin/prumo.mjs. Para cada comando, o código de
saída e a tela são iguais depois de o npx com a versão virar ./prumo; a árvore de arquivos é igual depois de cada um.
As exceções são explícitas no teste: o remover e a dica da equipe ensinam o npx nos dois lados, e a mensagem para a
equipe sai com o npx, sem ./prumo, só com a instalação pronta e um servidor. HOME e a configuração do git são de cada
lado; nada de rede: o servidor é um repositório local.

Uso: python3 tests/atalho-telas.test.py
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

sys.dont_write_bytecode = True
ORIGEM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATALHO = os.path.join(ORIGEM, "pecas", "scripts", "prumo")
CONFIG = ("[user]\n name = prova\n email = prova@exemplo.test\n[init]\n defaultBranch = main\n"
          "[protocol \"file\"]\n allow = always\n")
# O que muda de uma rodada para outra e não é a tela: a hora, o hash, a data do backup, o contador e a pasta do projeto.
# No proj-<data>-<hora>.tgz do remover, a data casa com o hash da pasta do projeto: a hora sai junto.
VARIAVEL = (r"\b\d\d:\d\d(?::\d\d)?\b|\d{4}-\d\d-\d\d-\d{6}\S*|\d{8}-\d{6}\S*|\b[0-9a-f]{7,40}\b|\d{8,}(?:\.\d+)?"
            r"|proj-[0-9a-f]{8}(?:-\d{6}\.tgz)?")
VARIAVEL_TEXTO = re.compile(VARIAVEL)
VARIAVEL_BYTES = re.compile(VARIAVEL.encode())
TITULO_EQUIPE = "Para a equipe usar o mesmo ambiente:"
# Os comandos que ensinam o npx nos dois lados: o remover (sai com o atalho) e a dica da equipe no instalar de novo.
EXCECOES = ("remover", "instalar de novo")
# O fim da instalação ensina o atalho que ela acabou de pôr, por onde quer que tenha sido chamada.
LINHA_DO_FIM = "Os comandos do prumo aqui: ./prumo --help"
FALHAS = []
TOTAL = [0]


def conferir(nome, ok, saida=""):
    TOTAL[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome, flush=True)
    if not ok:
        FALHAS.append(nome)
        print("".join("         " + l + "\n" for l in saida.splitlines()[-25:]), end="")


def corrido(texto):
    """A saída com os espaços e as quebras como um só espaço: a frase inteira, qualquer que seja a largura."""
    return " ".join(texto.split())


def npx_re(versao):
    """O npx com a versão do pacote, na forma de npx e na de npx --yes: é o que o atalho troca por ./prumo."""
    return re.compile(r"npx\s+(?:--yes\s+)?@bsdesenv/prumo@" + re.escape(versao) + r"\b")


def escrever(lado, rel, texto):
    caminho = os.path.join(lado.proj, rel)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def linha_a_mais(lado):
    """Não é comando: uma linha a mais no fonte do kit, a mesma nos dois lados."""
    caminho = os.path.join(lado.proj, "spec", "_fontes", "frentes", "dono.sh")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        f.write("# minha linha\n")


def ligar_servidor(lado):
    """Não é comando: um servidor por arquivo e o remoto do ambiente, como o pares-c5 faz. É o que o `ambiente remoto`
    faria depois da confirmação do host; sem terminal, a pergunta não tem resposta."""
    lado.srv = os.path.join(lado.base, "srv.git")
    lado.git("init", "-q", "--bare", lado.srv)
    g = os.path.join(lado.proj, lado.git("config", "prumo.ambiente").strip())
    lado.git("--git-dir", g, "remote", "add", "ambiente", lado.srv)
    os.makedirs(os.path.join(g, "prumo"), exist_ok=True)
    with open(os.path.join(g, "prumo", "remoto-confirmado"), "w", encoding="utf-8") as f:
        f.write("local\n")


def assistente_termina(lado):
    """O que o assistente deixa ao terminar a instalação, como a mesa do instalar-equipe faz: os documentos, o CLAUDE.md,
    o instalar com os opcionais que o assistente decide, as lacunas do manifesto preenchidas e o salvar. Sem as lacunas,
    a instalação não está pronta e a mensagem para a equipe espera. Os dois lados recebem o mesmo."""
    with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    for rel in ("spec/produto.md", "spec/_fontes/review.md", "spec/_IAdoc/AMBIENTE-IA.md"):
        escrever(lado, rel, "# Do projeto\n")
    escrever(lado, "CLAUDE.md", "# Projeto\n\n## Ambiente à parte\n\n`npx @bsdesenv/prumo ambiente receber`\n")
    decide = []  # os opcionais que o assistente decide olhando o código, e o release, que a pendência conta como dele
    for chave, cfg in manifesto["opcionais"].items():
        if cfg.get("decide") == "agente" or chave == "release":
            decide += ["--opcional", chave + "=nao"]
    rc, saida = lado.roda(["instalar", "--sem-perguntas"] + decide, False)
    conferir("preparo da instalação, instalar (%d)" % rc, rc == 0, saida)
    for inst in manifesto["instancias"]:
        destino = inst["destino"]
        caminho = os.path.join(lado.proj, destino)
        if destino.startswith("$MEM") or not os.path.isfile(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        for marcador in inst.get("lacunas", []):  # a lacuna entre aspas é de JSON: o que entra continua entre aspas
            texto = texto.replace(marcador, '"x"' if marcador.startswith('"') else "x")
        escrever(lado, destino, texto)
    rc, saida = lado.roda(["ambiente", "salvar"], False)
    conferir("preparo da instalação, ambiente salvar (%d)" % rc, rc == 0, saida)


# Os passos, na ordem do pares-c5 (método tudo): um nome e os argumentos, ou uma função que não é comando.
APARTE = [
    ("--help", ["--help"]),
    ("instalar --help", ["instalar", "--help"]),
    ("instalar --simular", ["instalar", "--simular", "--sem-perguntas", "--runtimes", "claude", "--ambiente", "aparte"]),
    ("atualizar", ["atualizar"]),
    ("atualizar --aplicar", ["atualizar", "--aplicar"]),
    ("uma linha a mais em dono.sh", linha_a_mais),
    ("atualizar, de novo", ["atualizar"]),
    ("atualizar --help", ["atualizar", "--help"]),
    ("atualizar --escolhas", ["atualizar", "--escolhas"]),
    ("problemas", ["problemas"]),
    ("problemas editada", ["problemas", "editada"]),
    ("problemas nao-existe", ["problemas", "nao-existe"]),
    ("problemas --help", ["problemas", "--help"]),
    ("painel --help", ["painel", "--help"]),
    ("ambiente --help", ["ambiente", "--help"]),
    ("ambiente", ["ambiente"]),
    ("ambiente estado", ["ambiente", "estado"]),
    ("ambiente enviar sem servidor", ["ambiente", "enviar"]),
    ("servidor local", ligar_servidor),
    ("ambiente enviar, primeiro envio", ["ambiente", "enviar"]),
    ("ambiente clonar <srv>", ["ambiente", "clonar", "<srv>"]),
    ("remover --help", ["remover", "--help"]),
    ("remover --simular", ["remover", "--simular"]),
    ("remover", ["remover", "--sem-perguntas"]),
]
JUNTO = [
    ("instalar de novo", ["instalar", "--sem-perguntas", "--runtimes", "claude", "--ambiente", "junto"]),
    ("remover", ["remover", "--sem-perguntas"]),
]
PASSOS = (("aparte", APARTE), ("junto", JUNTO))


def trocas(lado):
    """O projeto e a pasta do lado, como caminho e como o nome que o Claude Code e o ambiente dão (/ e . viram -)."""
    slug = (lambda c: re.sub(r"[^A-Za-z0-9]", "-", c))
    return [(lado.proj, "<proj>"), (lado.base, "<lado>"), (slug(lado.proj), "<proj>"), (slug(lado.base), "<lado>")]


def quebrado(caminho):
    """O caminho, também quando a tela o parte em duas linhas: a quebra chega aqui como um espaço (corrido), com a
    moldura da caixa no meio. A pasta temporária do macOS é longa, e passa da largura."""
    return re.compile(r"(?: (?:[|│] )*)?".join(re.escape(c) for c in caminho))


def tela(texto, lado, npx, painel):
    """A tela para comparar: o npx com a versão vira ./prumo, o projeto e a pasta viram nome, e a hora e o hash saem.
    A tela do painel fica sem a troca das variáveis: as linhas dela são comparadas como estão."""
    t = texto
    for antes, depois in trocas(lado):
        t = quebrado(antes).sub(depois, t)
    t = npx.sub("./prumo", t)
    if not painel:
        t = VARIAVEL_TEXTO.sub("<t>", t)
    return corrido(t)


def trecho(a, b):
    """O primeiro trecho que difere entre as duas telas, com um pouco do que vem antes e depois."""
    pa, pb = a.split(" "), b.split(" ")
    i = next((i for i, (x, y) in enumerate(zip(pa, pb)) if x != y), min(len(pa), len(pb)))
    return "atalho: %s\ndireto: %s" % (" ".join(pa[max(0, i - 4):i + 8]), " ".join(pb[max(0, i - 4):i + 8]))


def excecao(nome):
    return nome.startswith(EXCECOES[0]) or nome == EXCECOES[1]


class Lado:
    """Um projeto com o pacote instalado, a casa dele (HOME e git) e, no lado do atalho, o npx de mentira."""

    def __init__(self, base, pelo_atalho, kit):
        self.base = base
        self.proj = os.path.join(base, "proj")
        self.casa = os.path.join(base, "casa")
        self.pelo_atalho = pelo_atalho
        self.kit = kit
        self.srv = None
        os.makedirs(self.casa)
        os.makedirs(self.proj)
        conf = os.path.join(self.casa, "gitconfig")
        with open(conf, "w", encoding="utf-8") as f:
            f.write(CONFIG)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("GIT_", "PRUMO", "CLAUDE", "OPENCODE", "npm_", "INIT_CWD"))}
        self.env.update(HOME=self.casa, GIT_CONFIG_GLOBAL=conf, GIT_CONFIG_NOSYSTEM="1",
                        PYTHONDONTWRITEBYTECODE="1", COLUMNS="100", NO_COLOR="1")
        if pelo_atalho:
            bin_ = os.path.join(base, "bin")
            os.makedirs(bin_)
            npx = os.path.join(bin_, "npx")
            # O npx de verdade recebe --yes e o pacote antes dos argumentos; o mentiroso só os tira.
            with open(npx, "w", encoding="utf-8") as f:
                f.write('#!/bin/sh\nshift 2\nexec node "%s" "$@"\n' % os.path.join(kit, "bin", "prumo.mjs"))
            os.chmod(npx, 0o755)
            self.env["PATH"] = bin_ + os.pathsep + self.env["PATH"]
        self.git("init", "-q")
        escrever(self, "app.py", "x = 1\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "inicial")

    def git(self, *args):
        r = subprocess.run(["git", *args], cwd=self.proj, env=self.env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        assert r.returncode == 0, (args, r.stdout)
        return r.stdout.decode("utf-8", "replace")

    def roda(self, args, pelo_atalho):
        """O comando como o pacote o roda: ./prumo (com o atalho) ou bin/prumo.mjs direto. Devolve (código, tela)."""
        cmd = ["./prumo"] if pelo_atalho else ["node", os.path.join(self.kit, "bin", "prumo.mjs")]
        r = subprocess.run(cmd + args, cwd=self.proj, env=self.env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def arvore(self):
        """O que há no projeto e na casa, com o projeto e a pasta trocados por nome; sem o miolo dos bancos do git."""
        achados = {}
        for raiz in (self.proj, self.casa):
            for pasta, pastas, nomes in os.walk(raiz):
                pastas[:] = [x for x in pastas if x not in ("objects", "logs", "refs")]
                for n in nomes:
                    c = os.path.join(pasta, n)
                    if n in ("index", "COMMIT_EDITMSG", "ORIG_HEAD", "FETCH_HEAD", "packed-refs") or os.path.islink(c):
                        continue
                    if c.endswith(".tgz"):  # o backup do remover: o que guarda, sem a data que o gzip e o tar gravam
                        with tarfile.open(c) as t:
                            miolo = repr(sorted((m.name, m.size) for m in t.getmembers())).encode()
                    else:
                        with open(c, "rb") as f:
                            miolo = f.read()
                    for antes, depois in trocas(self):
                        miolo = miolo.replace(antes.encode(), depois.encode())
                    miolo = VARIAVEL_BYTES.sub(b"<t>", miolo)
                    chave = os.path.relpath(c, self.base)
                    for antes, depois in trocas(self):  # a pasta de memória do Claude leva o nome do projeto
                        chave = chave.replace(antes, depois)
                    chave = re.sub(r"proj-[0-9a-f]{8}", "proj-<h>", chave)
                    chave = re.sub(r"-\d{6}\.tgz$", "-<hora>.tgz", chave)
                    if chave.endswith(os.path.join("prumo", "vez")):  # o contador do ambiente muda a cada rodada
                        miolo = b"<vez>\n"
                    achados[chave] = miolo
        return achados


def diferencas(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def kit_do_npm(destino):
    """O pacote como o npm o entrega, pela função que as demonstrações usam."""
    spec = importlib.util.spec_from_file_location(
        "gerar_demonstracoes", os.path.join(ORIGEM, "manutencao", "gerar-demonstracoes.py"))
    gd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gd)
    gd.kit_do_npm(destino)


def caso_assistente():
    """O assistente é aberto com o ambiente sem a variável: lido pelo mesmo _ambiente que o abre."""
    codigo = ("import os, sys\nsys.dont_write_bytecode = True\nsys.path.insert(0, %r)\n"
              "os.environ['PRUMO_ATALHO'] = '1'\nfrom instalador.tela import abrir\n"
              "e = abrir._ambiente('/caminho/do/projeto')\n"
              "print('no processo', 'PRUMO_ATALHO' in os.environ, 'no assistente', 'PRUMO_ATALHO' in e, e['PWD'])\n"
              % ORIGEM)
    r = subprocess.run([sys.executable, "-c", codigo], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=120)
    saida = r.stdout.decode("utf-8", "replace")
    conferir("o assistente aberto não herda a variável do atalho",
             r.returncode == 0 and "no processo True no assistente False /caminho/do/projeto" in saida, saida)


def main():
    inicio = time.monotonic()
    W = tempfile.mkdtemp(prefix="prumo-telas-")
    try:
        kit = os.path.join(W, "pacote")
        kit_do_npm(kit)
        with open(os.path.join(kit, "package.json"), encoding="utf-8") as f:
            versao = json.load(f)["version"]
        npx = npx_re(versao)
        npx_v = "npx @bsdesenv/prumo@" + versao
        R = {}  # (modo, passo) -> {"atalho": (código, tela), "direto": (código, tela)}
        LADOS = {}
        arvores_ok = True
        for modo, passos in PASSOS:
            lados = {"atalho": Lado(os.path.join(W, modo, "atalho"), True, kit),
                     "direto": Lado(os.path.join(W, modo, "direto"), False, kit)}
            LADOS[modo] = lados
            for lado in lados.values():
                rc, saida = lado.roda(["instalar", "--sem-perguntas", "--runtimes", "claude", "--ambiente", modo], False)
                conferir("instalação de prova, " + modo + " (" + str(rc) + ")", rc == 0, saida)
                shutil.copy(ATALHO, os.path.join(lado.proj, "prumo"))
                os.chmod(os.path.join(lado.proj, "prumo"), 0o755)
                if modo == "aparte":
                    assistente_termina(lado)
            for nome, passo in passos:
                if callable(passo):
                    for lado in lados.values():
                        passo(lado)
                else:
                    saidas = {}
                    for chave, lado in lados.items():
                        args = [lado.srv if a == "<srv>" else a for a in passo]
                        rc, texto = lado.roda(args, lado.pelo_atalho)
                        saidas[chave] = (rc, corrido(texto))
                    R[(modo, nome)] = saidas
                diff = diferencas(lados["atalho"].arvore(), lados["direto"].arvore())
                if diff:
                    arvores_ok = False
                    print("  árvores diferentes depois de %s (%s): %s" % (nome, modo, ", ".join(diff[:3])))

        def tela_de(modo, nome, lado):
            return R[(modo, nome)][lado][1]

        # Cada comando: o mesmo código e a mesma tela, depois de o npx com a versão virar ./prumo nos dois.
        for (modo, nome), s in R.items():
            la, ld = LADOS[modo]["atalho"], LADOS[modo]["direto"]
            pn = nome.startswith("painel")
            (ra, ta), (rd, td) = s["atalho"], s["direto"]
            na, nd = tela(ta, la, npx, pn), tela(td, ld, npx, pn)
            conferir("a mesma tela e o mesmo código, npx trocado: %s / %s" % (modo, nome), ra == rd and na == nd,
                     "código %s no atalho, %s no direto\n%s" % (ra, rd, trecho(na, nd)))
        # O que cada lado diz, por passo: o atalho sem npx com versão onde o direto tem; o direto sem ./prumo.
        falhas_c, falhas_d, falhas_r = [], [], []
        for (modo, nome), s in R.items():
            ta, td = s["atalho"][1], s["direto"][1]
            if not excecao(nome) and npx.search(td) and (npx.search(ta) or "./prumo" not in ta):
                falhas_c.append(modo + " / " + nome)
            if nome != "--help" and "./prumo" in td.replace(LINHA_DO_FIM, ""):
                falhas_d.append(modo + " / " + nome)
            if nome.startswith("remover") and (not npx.search(ta) or "./prumo" in ta):
                falhas_r.append(modo + " / " + nome)
        conferir("chamado pelo atalho, a tela diz ./prumo",
                 not falhas_c and "./prumo problemas <id>" in tela_de("aparte", "problemas", "atalho")
                 and "./prumo atualizar --aplicar" in tela_de("aparte", "problemas editada", "atalho")
                 and "Uso: ./prumo ambiente" in tela_de("aparte", "ambiente --help", "atalho")
                 and "./prumo ambiente remoto" in tela_de("aparte", "ambiente enviar sem servidor", "atalho"),
                 "; ".join(falhas_c))
        conferir("chamado pelo npx, o texto é o de sempre",
                 not falhas_d and npx_v + " problemas <id>" in tela_de("aparte", "problemas", "direto")
                 and npx_v + " atualizar --aplicar" in tela_de("aparte", "problemas editada", "direto"),
                 "; ".join(falhas_d))
        conferir("no remover e depois dele, a tela diz o npx", not falhas_r, "; ".join(falhas_r))
        equipe = tela_de("aparte", "ambiente enviar, primeiro envio", "atalho")
        bloco = equipe[equipe.find(TITULO_EQUIPE):] if TITULO_EQUIPE in equipe else ""
        titulo_ok = TITULO_EQUIPE in tela_de("aparte", "ambiente enviar, primeiro envio", "direto")
        bloco_ok = ("./prumo" not in bloco and bloco != ""
                    and "npx @bsdesenv/prumo remover Depois rode: npx @bsdesenv/prumo instalar" in bloco)
        partes = [p for p, ok in (("árvores", arvores_ok), ("título", titulo_ok), ("bloco", bloco_ok)) if not ok]
        conferir("nenhum arquivo muda, e a equipe recebe o npx", not partes,
                 "falhou: " + ", ".join(partes) + "\n" + (bloco or equipe))
        dica_a = tela_de("junto", "instalar de novo", "atalho")
        dica_d = tela_de("junto", "instalar de novo", "direto")
        conferir("a dica da equipe diz ./prumo remover e o npx depois",
                 "Rode ./prumo remover" in dica_a and "e depois " + npx_v + " instalar" in dica_a
                 and "Rode " + npx_v + " remover" in dica_d and "e depois " + npx_v + " instalar" in dica_d, dica_a)
        caso_assistente()
    finally:
        shutil.rmtree(W, ignore_errors=True)
    print("atalho-telas: %d conferências, %d falha(s), %.1f s" % (TOTAL[0], len(FALHAS), time.monotonic() - inicio))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
