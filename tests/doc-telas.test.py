#!/usr/bin/env python3
"""A documentação cita a tela do instalador só com o que o instalador diz hoje (D17, T-2511).

Duas conferências, nos cinco arquivos que citam tela (README.md, docs/DOCUMENTACAO.md, docs/LEIA-ME.md,
COMO-REPLICAR.md e ATUALIZAR.md):
1. cada bloco cercado com a etiqueta `tela` sai na saída real de um cenário da auditoria
   (tests/instalar-auditoria/medir.py), linha por linha e na ordem, depois das mesmas trocas que o site usa
   (a lista fechada TROCAS de manutencao/gerar-demonstracoes.py: versão do pacote, versões da máquina,
   duração, pasta do projeto, titular). O bloco pode ser um trecho da saída, como o que para antes do rodapé;
   o que não pode é ter uma linha que nenhum cenário imprime.
2. nenhuma frase de tests/fixtures/frases-aposentadas.txt aparece nesses arquivos nem no site.

A saída real vem do kit como o npm o entrega (kit_do_npm: sem .git, e a frase de passagem traz o comando do
npx e não o caminho do clone), em cada cenário e em cada conjunto de assistentes (só o Claude Code, só o
OpenCode, os dois), no terminal e, quando o cenário não pergunta nada, também em pipe e sem cor, que é como o
bloco da documentação o mostra. A busca para quando todos os blocos acharam a sua saída.

Cada conferência tem a sua mutação neste arquivo: a linha trocada, a ordem trocada, a saída de dois cenários
misturada e a frase aposentada reprovam; o trecho, o valor da máquina trocado e o texto limpo passam.

Uso: python3 tests/doc-telas.test.py
"""
import importlib.util
import os
import re
import shlex
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(AQUI, "instalar-auditoria"))

import driver  # noqa: E402
import medir  # noqa: E402

ARQUIVOS = ("README.md", "docs/DOCUMENTACAO.md", "docs/LEIA-ME.md", "COMO-REPLICAR.md", "ATUALIZAR.md")
SITE = "docs/site/index.html"
FRASES = os.path.join(AQUI, "fixtures", "frases-aposentadas.txt")
CONJUNTOS_DE_ASSISTENTES = ("claude", "opencode", "ambos")
RE_BLOCO = re.compile(r"^```tela[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def carregar_gerador():
    caminho = os.path.join(RAIZ, "manutencao", "gerar-demonstracoes.py")
    spec = importlib.util.spec_from_file_location("gerar_demonstracoes", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


gerador = carregar_gerador()


def ler(caminho):
    with open(os.path.join(RAIZ, caminho), encoding="utf-8") as f:
        return f.read()


def blocos_tela(texto):
    """Os blocos ```tela do texto: [(linha onde o bloco começa, [as linhas dele, sem o fim em branco])]."""
    achados = []
    for m in RE_BLOCO.finditer(texto):
        linhas = [l.rstrip() for l in m.group(1).split("\n") if l.strip()]
        achados.append((texto.count("\n", 0, m.start()) + 1, linhas))
    return achados


def linhas_da_saida(texto, lista):
    """As linhas da saída depois das trocas, sem a cor e sem as em branco."""
    texto = gerador.normalizar(driver.limpar(texto), lista)
    return [l.rstrip() for l in texto.split("\n") if l.strip()]


def em_ordem(saida, linhas):
    """Todas as linhas saem na saída, na ordem (pode haver outras entre elas)."""
    resto = iter(saida)
    return all(linha in resto for linha in linhas)


def motivo_do_bloco(linhas, saidas):
    """None se o bloco sai inteiro, e na ordem, numa das saídas; senão, o motivo."""
    if any(em_ordem(s, linhas) for s in saidas):
        return None
    for linha in linhas:
        if not any(linha in s for s in saidas):
            return "nenhum cenário imprime a linha: " + linha
    return "as linhas do bloco existem, mas nenhum cenário as imprime juntas e na ordem"


def frases_aposentadas(caminho=FRASES):
    with open(caminho, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]


def frases_no_texto(texto, frases):
    """As frases aposentadas que o texto traz (sem diferenciar maiúscula)."""
    baixo = texto.lower()
    return [f for f in frases if f.lower() in baixo]


def uma_saida(ident, assistentes, prumo, terminal):
    """A saída de um cenário da auditoria, num ambiente novo: no terminal (com as respostas dele) ou em pipe."""
    cen = medir.CENARIOS[ident]
    args = list(cen["args"])
    if cen.get("rt"):
        escolhidos = medir.CONJUNTOS[assistentes][:1] if cen["rt"] == "primeiro" else medir.CONJUNTOS[assistentes]
        args += ["--runtimes", ",".join(escolhidos)]
    comando = shlex.split(prumo)
    with medir.corrida_nova(assistentes) as (base, repo, env):
        for passo in cen.get("preparo", []):
            subprocess.run(comando + passo + ["--runtimes", medir.CONJUNTOS[assistentes][0]], cwd=repo, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if terminal:
            texto = "\n".join(driver.quadros(driver.rodar(comando + args, env, repo, cen["respostas"])["bruto"]))
        else:
            feito = subprocess.run(comando + args, cwd=repo, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
            texto = driver.limpar(feito.stdout)
        lista = gerador.trocas([repo, base], gerador.titular())
        return linhas_da_saida(texto, lista)


def saidas_reais(prumo):
    """Cada saída real, uma a uma: primeiro os cenários que não perguntam (a ajuda e as flags, que são rápidos
    e vêm em pipe, que é como os blocos da documentação a mostram), depois os que respondem a telas."""
    ids = sorted(medir.CENARIOS, key=lambda i: (medir.CENARIOS[i]["respostas"] is not None, i))
    for ident in ids:
        for assistentes in CONJUNTOS_DE_ASSISTENTES:
            for terminal in ((False, True) if medir.CENARIOS[ident]["respostas"] is None else (True,)):
                yield uma_saida(ident, assistentes, prumo, terminal)


class Acumulado:
    """As saídas já lidas, e a próxima só quando alguém pede: a busca para quando os blocos acharam a sua."""

    def __init__(self, fonte):
        self.fonte, self.lidas = iter(fonte), []

    def motivo(self, linhas):
        achado = motivo_do_bloco(linhas, self.lidas)
        while achado is not None:
            proxima = next(self.fonte, None)
            if proxima is None:
                return achado
            self.lidas.append(proxima)
            achado = motivo_do_bloco(linhas, self.lidas)
        return None


def blocos_dos_arquivos():
    """[(arquivo, linha, linhas do bloco já com as trocas que não dependem da corrida)]."""
    lista = gerador.trocas((), gerador.titular())
    saida = []
    for arquivo in ARQUIVOS:
        for linha, linhas in blocos_tela(ler(arquivo)):
            saida.append((arquivo, linha, [gerador.normalizar(l, lista) for l in linhas]))
    return saida


# ---- as conferências sobre o repositório ----

frases = frases_aposentadas()
conferir("a lista de frases aposentadas traz as quatro do plano",
         all(f in frases for f in ("pronto num Enter", "decidir o que ficou para depois",
                                   "o sobreposto não tem remoto", "26 pendências")))
textos = {a: ler(a) for a in ARQUIVOS + (SITE,)}
achadas = {a: frases_no_texto(t, frases) for a, t in textos.items()}
conferir("nenhuma frase aposentada no README, na documentação, no COMO-REPLICAR, no ATUALIZAR nem no site"
         + "".join("\n         " + a + ": " + ", ".join(f) for a, f in achadas.items() if f),
         not any(achadas.values()))

blocos = blocos_dos_arquivos()
conferir("a documentação tem blocos tela para conferir (sem eles a conferência não prova nada)", len(blocos) >= 1)

with tempfile.TemporaryDirectory() as tmp:
    kit = gerador.kit_do_npm(os.path.join(tmp, "kit"))
    acumulado = Acumulado(saidas_reais("node " + shlex.quote(os.path.join(kit, "bin", "prumo.mjs"))))
    for arquivo, linha, linhas in blocos:
        motivo = acumulado.motivo(linhas)
        conferir("%s:%d: o bloco tela sai na saída real de um cenário%s"
                 % (arquivo, linha, "" if motivo is None else "\n         " + motivo), motivo is None)

    # ---- a mutação de cada conferência, sobre as saídas reais que a busca leu ----
    lidas = acumulado.lidas
    if blocos and lidas:
        _, _, real = max(blocos, key=lambda b: len(b[2]))
        trocada = list(real)
        i = max(range(len(trocada)), key=lambda k: len(trocada[k]))
        trocada[i] = trocada[i][:-1] + "#"
        conferir("mutação: o bloco real com uma linha trocada é reprovado", motivo_do_bloco(trocada, lidas) is not None)
        conferir("mutação: o bloco real com a ordem trocada é reprovado",
                 len(real) < 2 or motivo_do_bloco(list(reversed(real)), lidas) is not None)
        conferir("o bloco real, sem mutação, passa", motivo_do_bloco(real, lidas) is None)

# ---- a mutação de cada conferência, sobre saídas sintéticas ----

saida_a = ["Instalado  2 arquivos, nada sobrescrito", "Falta você", "1. Ligar a trava", "Continue a instalação"]
saida_b = ["Tudo em dia  nada foi escrito", "Falta você", "9. Outro passo", "Continue a instalação"]
conferir("o trecho que para antes do fim (como o que para antes do rodapé) passa",
         motivo_do_bloco(saida_a[:3], [saida_a]) is None)
conferir("o bloco com uma linha que nenhum cenário imprime é reprovado, e o motivo cita a linha",
         "linha que ninguem diz" in (motivo_do_bloco(saida_a[:1] + ["linha que ninguem diz"], [saida_a, saida_b]) or ""))
conferir("o bloco com as linhas de dois cenários misturadas é reprovado",
         motivo_do_bloco([saida_a[0], saida_b[2]], [saida_a, saida_b]) is not None)
conferir("o bloco com as linhas fora de ordem é reprovado", motivo_do_bloco([saida_a[2], saida_a[1]], [saida_a]) is not None)
conferir("o bloco que um cenário imprime inteiro passa, mesmo que outro não o imprima",
         motivo_do_bloco(saida_b[:3], [saida_a, saida_b]) is None)

lista = gerador.trocas(["/tmp/aud-9/proj"], gerador.titular())
conferir("o valor da máquina trocado passa: a versão, o Python e a pasta de outra corrida",
         motivo_do_bloco(["npx @bsdesenv/prumo@V caminho", "Python X.Y", "<projeto>"],
                         [linhas_da_saida("npx @bsdesenv/prumo@9.9.9 caminho\nPython 3.8\n/tmp/aud-9/proj", lista)]) is None)
conferir("o valor de verdade sem trocar é reprovado: a versão da documentação contra a de outro número",
         motivo_do_bloco(["npx @bsdesenv/prumo@1.6.2 caminho"],
                         [linhas_da_saida("npx @bsdesenv/prumo@9.9.9 caminho", lista)]) is not None)

blocos_de_texto = blocos_tela("antes\n\n```tela\nprimeira\n\nsegunda  \n```\n\ndepois\n```bash\nnao\n```\n```tela\nterceira\n```\n")
conferir("o bloco tela é achado com a linha de início, sem as linhas em branco e sem o fim da linha, e o bash não conta",
         blocos_de_texto == [(3, ["primeira", "segunda"]), (13, ["terceira"])])

conferir("mutação: cada arquivo real, com uma frase aposentada acrescentada, é reprovado",
         all(frases_no_texto(t + "\n" + frases[0], frases) == [frases[0]] for t in textos.values()))
for frase in frases:
    conferir("mutação: a frase aposentada «%s» num texto limpo é reprovada" % frase,
             frases_no_texto("texto limpo.\nNo meio: " + frase.upper() + ".\nfim", frases) != []
             and frases_no_texto("texto limpo, sem nenhuma delas.", frases) == [])

print("doc-telas: %d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
