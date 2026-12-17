#!/usr/bin/env python3
"""Teste de arquitetura: as camadas do instalador/ e o teto de linhas dos módulos.

Seis regras, lidas pelo AST e pela contagem de linhas, sem importar nada do kit:
  1. o nucleo/ só importa o nucleo/ e a biblioteca padrão;
  2. o nucleo/ não toca o disco nem a tela (open, print, input, subprocess, os além de os.sep e
     das funções de caminho que só calculam, sys.stdin/stdout/stderr);
  3. nenhum módulo do instalador/, da guarda (pecas/claude/hooks/guarda/, inclusive o leitor/) nem entrada da
     raiz passa de 600 linhas, salvo os da LISTA datada;
  4. a LISTA só encolhe: arquivo dela com 600 linhas ou menos reprova, e entrada com data depois de
     04/12/2026 também;
  5. módulo de camada (nucleo/, borda/, tela/) abre com docstring que não cita plano;
  6. a borda não importa a tela, e a tela importa da borda só o instalador.borda.fonte.

Cada regra tem mutantes numa cópia temporária da árvore, que a reprovam; trecho de mutante que não se
acha conta como falha. A biblioteca padrão se reconhece sem o sys.stdlib_module_names (só do 3.10 em
diante): ver da_stdlib().
"""
import ast
import importlib.machinery
import os
import re
import shutil
import sys
import sysconfig
import tempfile
from datetime import date, datetime

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTADOS = []
FALHAS = []

TETO = 600
DATA_LIMITE = date(2026, 12, 4)
CAMADAS = ("nucleo", "borda", "tela")
GUARDA = "pecas/claude/hooks/guarda"

# A lista datada: o que ainda passa de 600 linhas. Só encolhe: sai quando o arquivo chega a 600 linhas
# ou menos, e nada entra com data depois de DATA_LIMITE. Cada entrada: caminho (a partir da raiz do
# kit, com "/"), data (dd/mm/aaaa) e motivo.
LISTA = [
    ("instalar.py", "04/12/2026",
     "entrada do instalar, ainda inteira, a dividir depois"),
    ("instalador/problemas.py", "04/12/2026",
     "catálogo dos problemas, que é dado"),
]

# O que o núcleo não pode usar: disco, processo e tela.
NOMES_PROIBIDOS = ("open", "print", "input")
IMPORTS_PROIBIDOS = ("subprocess", "shutil", "pathlib", "tempfile", "glob", "io", "tarfile")
SYS_PROIBIDO = ("stdin", "stdout", "stderr", "__stdin__", "__stdout__", "__stderr__")
# Do os.path, só o que calcula sobre texto; do os, só o os.sep.
OS_PATH_PERMITIDO = ("join", "normpath", "relpath", "isabs", "expanduser", "basename", "dirname",
                     "split", "splitext")

# Docstring que cita plano: a palavra, o arquivo do plano, o número de tarefa ou de critério, a
# decisão (D7), a fase (F3), o nome do arquivo do plano (041226-5) ou a frente.
CITA_PLANO = re.compile(r"\bplanos?\b|docs/plans|\bT-\d+|\bAC-\d+|\bD\d+\b|\bF\d\b|\b\d{6}-\d"
                        r"|\bfrente [AB]\b", re.IGNORECASE)


def conferir(nome, ok, detalhe=None):
    RESULTADOS.append(nome)
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        for linha in (detalhe or [])[:8]:
            print("         " + linha)


# ---------------------------------------------------------------------------------------------
# A biblioteca padrão, sem o sys.stdlib_module_names
# ---------------------------------------------------------------------------------------------

def da_stdlib_por_caminho(nome):
    """Diz se o módulo de topo é da biblioteca padrão, olhando onde o Python o guarda: embutido,
    congelado ou numa pasta da biblioteca padrão. Funciona no 3.8. Procura só nessas pastas, e não no
    sys.path, então o site-packages (que fica dentro delas) e uma pasta com o mesmo nome no caminho de
    quem roda não contam."""
    topo = nome.split(".")[0]
    if not topo:
        return False
    if topo in sys.builtin_module_names:
        return True
    if importlib.machinery.FrozenImporter.find_spec(topo) is not None:
        return True
    pastas = []
    for chave in ("stdlib", "platstdlib"):
        pasta = sysconfig.get_paths().get(chave)
        if pasta:
            pastas.append(pasta)
            pastas.append(os.path.join(pasta, "lib-dynload"))
    pastas = [p for i, p in enumerate(pastas) if os.path.isdir(p) and p not in pastas[:i]]
    return importlib.machinery.PathFinder.find_spec(topo, pastas) is not None


def da_stdlib(nome):
    """Usa o sys.stdlib_module_names quando o Python o tem (3.10 em diante), e o caminho abaixo disso."""
    topo = nome.split(".")[0]
    nomes = getattr(sys, "stdlib_module_names", None)
    if nomes is not None:
        return topo in nomes
    return da_stdlib_por_caminho(topo)


# ---------------------------------------------------------------------------------------------
# Leitura da árvore
# ---------------------------------------------------------------------------------------------

def py_sob(raiz, relativo):
    """Os .py de uma pasta e das de dentro, como caminho relativo à raiz, com "/", em ordem."""
    achados = []
    base = os.path.join(raiz, *relativo.split("/"))
    for pasta, subs, arquivos in os.walk(base):
        subs[:] = sorted(s for s in subs if s != "__pycache__")
        for arq in sorted(arquivos):
            if arq.endswith(".py"):
                caminho = os.path.relpath(os.path.join(pasta, arq), raiz)
                achados.append(caminho.replace(os.sep, "/"))
    return achados


def modulos_da_camada(raiz, camada):
    return py_sob(raiz, "instalador/" + camada)


def arquivos_do_teto(raiz):
    """As entradas da raiz (*.py), todos os módulos do instalador/ e todo .py do pacote da guarda."""
    achados = sorted(n for n in os.listdir(raiz)
                     if n.endswith(".py") and os.path.isfile(os.path.join(raiz, n)))
    return achados + py_sob(raiz, "instalador") + py_sob(raiz, GUARDA)


def ler(raiz, caminho):
    with open(os.path.join(raiz, *caminho.split("/")), encoding="utf-8", newline="") as f:
        return f.read()


def arvore(raiz, caminho):
    """(AST, None), ou (None, mensagem) quando o arquivo não lê ou não compila."""
    try:
        return ast.parse(ler(raiz, caminho), filename=caminho), None
    except (OSError, SyntaxError, UnicodeDecodeError, ValueError) as erro:
        return None, "%s: não leu (%s)" % (caminho, erro)


def linhas(raiz, caminho):
    """O mesmo número do wc -l, com a última linha sem quebra contando."""
    with open(os.path.join(raiz, *caminho.split("/")), "rb") as f:
        dados = f.read()
    n = dados.count(b"\n")
    return n + 1 if dados and not dados.endswith(b"\n") else n


def cadeia(no):
    """A cadeia pontuada de Nome.atributo.atributo, ou None se a base não é um nome simples."""
    partes = []
    while isinstance(no, ast.Attribute):
        partes.append(no.attr)
        no = no.value
    if not isinstance(no, ast.Name):
        return None
    partes.append(no.id)
    return ".".join(reversed(partes))


def absoluto(caminho, nivel, modulo):
    """O nome absoluto de um import (relativo ou não), ou None se sobe acima da raiz."""
    if nivel == 0:
        return modulo
    base = caminho.split("/")[:-1]  # o pacote onde mora o módulo, ['instalador', 'nucleo', ...]
    sobe = nivel - 1
    if sobe >= len(base):
        return None
    base = base[:len(base) - sobe]
    return ".".join(base + ([modulo] if modulo else []))


# ---------------------------------------------------------------------------------------------
# As regras: cada uma devolve a lista de violações (vazia, passa)
# ---------------------------------------------------------------------------------------------

def do_nucleo_ou_stdlib(absol, nomes):
    if absol is None:
        return False
    if absol == "instalador.nucleo" or absol.startswith("instalador.nucleo."):
        return True
    if absol == "instalador" and nomes and all(n == "nucleo" for n in nomes):
        return True
    return da_stdlib(absol)


def regra_import(raiz):
    """1. O nucleo/ só importa o nucleo/ e a biblioteca padrão."""
    violacoes = []
    for caminho in modulos_da_camada(raiz, "nucleo"):
        no_arq, erro = arvore(raiz, caminho)
        if erro:
            violacoes.append(erro)
            continue
        for no in ast.walk(no_arq):
            if isinstance(no, ast.Import):
                for alias in no.names:
                    if not do_nucleo_ou_stdlib(alias.name, []):
                        violacoes.append("%s:%d: importa `%s`, que não é do nucleo nem da biblioteca "
                                         "padrão" % (caminho, no.lineno, alias.name))
            elif isinstance(no, ast.ImportFrom):
                absol = absoluto(caminho, no.level, no.module or "")
                nomes = [a.name for a in no.names]
                if not do_nucleo_ou_stdlib(absol, nomes):
                    alvo = "." * no.level + (no.module or "")
                    violacoes.append("%s:%d: importa de `%s`, que não é do nucleo nem da biblioteca "
                                     "padrão" % (caminho, no.lineno, alvo))
    return violacoes


def regra_es(raiz):
    """2. O nucleo/ não toca o disco nem a tela."""
    violacoes = []
    for caminho in modulos_da_camada(raiz, "nucleo"):
        no_arq, erro = arvore(raiz, caminho)
        if erro:
            violacoes.append(erro)
            continue

        def achar(no, texto):
            violacoes.append("%s:%d: usa %s" % (caminho, no.lineno, texto))

        atributos = [n for n in ast.walk(no_arq) if isinstance(n, ast.Attribute)]
        internos = set(id(n.value) for n in atributos)
        bases = set(id(n.value) for n in atributos if isinstance(n.value, ast.Name))
        for no in ast.walk(no_arq):
            if isinstance(no, ast.Name):
                if no.id in NOMES_PROIBIDOS:
                    achar(no, "`%s`" % no.id)
                elif no.id == "os" and id(no) not in bases:
                    achar(no, "`os` solto, sem o atributo que se usa")
            elif isinstance(no, ast.Attribute) and id(no) not in internos:
                c = cadeia(no)
                if c is None:
                    continue
                partes = c.split(".")
                if partes[0] == "os":
                    ok = partes[1] == "sep" or (partes[1] == "path" and len(partes) > 2
                                                 and partes[2] in OS_PATH_PERMITIDO)
                    if not ok:
                        achar(no, "`%s`" % c)
                elif partes[0] == "sys" and partes[1] in SYS_PROIBIDO:
                    achar(no, "`%s`" % c)
            elif isinstance(no, ast.Import):
                for alias in no.names:
                    topo = alias.name.split(".")[0]
                    if topo in IMPORTS_PROIBIDOS:
                        achar(no, "`import %s`" % alias.name)
                    elif topo == "os" and alias.asname:
                        achar(no, "`import %s as %s`, que esconde o uso do os"
                              % (alias.name, alias.asname))
            elif isinstance(no, ast.ImportFrom) and no.level == 0:
                modulo = no.module or ""
                nomes = [a.name for a in no.names]
                if modulo.split(".")[0] in IMPORTS_PROIBIDOS:
                    achar(no, "`from %s import ...`" % modulo)
                elif modulo == "os":
                    for n in nomes:
                        if n != "sep":
                            achar(no, "`from os import %s`" % n)
                elif modulo == "os.path":
                    for n in nomes:
                        if n not in OS_PATH_PERMITIDO:
                            achar(no, "`from os.path import %s`" % n)
                elif modulo == "sys":
                    for n in nomes:
                        if n in SYS_PROIBIDO:
                            achar(no, "`from sys import %s`" % n)
    return violacoes


def regra_teto(raiz, lista):
    """3. Nenhum módulo do instalador/, da guarda nem entrada da raiz passa de 600 linhas, salvo os da lista."""
    na_lista = set(e[0] for e in lista)
    violacoes = []
    for caminho in arquivos_do_teto(raiz):
        n = linhas(raiz, caminho)
        if n > TETO and caminho not in na_lista:
            violacoes.append("%s: %d linhas, acima de %d, e fora da lista datada" % (caminho, n, TETO))
    return violacoes


def regra_lista(raiz, lista):
    """4. A lista só encolhe: arquivo com 600 linhas ou menos, ou data depois do limite, reprova."""
    violacoes = []
    vistos = set()
    for entrada in lista:
        if len(entrada) != 3 or not all(isinstance(c, str) and c for c in entrada):
            violacoes.append("entrada fora do formato (caminho, data, motivo): %r" % (entrada,))
            continue
        caminho, texto_data, _motivo = entrada
        if caminho in vistos:
            violacoes.append("%s: aparece duas vezes na lista" % caminho)
        vistos.add(caminho)
        try:
            data = datetime.strptime(texto_data, "%d/%m/%Y").date()
        except ValueError:
            violacoes.append("%s: data `%s` fora do formato dd/mm/aaaa" % (caminho, texto_data))
            data = None
        if data is not None and data > DATA_LIMITE:
            violacoes.append("%s: entrada datada de %s, depois de %s" %
                             (caminho, texto_data, DATA_LIMITE.strftime("%d/%m/%Y")))
        if not os.path.isfile(os.path.join(raiz, *caminho.split("/"))):
            violacoes.append("%s: está na lista e o arquivo não existe, tire a entrada" % caminho)
        elif linhas(raiz, caminho) <= TETO:
            violacoes.append("%s: tem %d linhas, no teto de %d ou abaixo, tire da lista" %
                             (caminho, linhas(raiz, caminho), TETO))
    return violacoes


def regra_docstring(raiz):
    """5. Módulo de camada abre com docstring que não cita plano."""
    violacoes = []
    for camada in CAMADAS:
        for caminho in modulos_da_camada(raiz, camada):
            no_arq, erro = arvore(raiz, caminho)
            if erro:
                violacoes.append(erro)
                continue
            doc = ast.get_docstring(no_arq)
            if not doc or not doc.strip():
                violacoes.append("%s: não abre com docstring" % caminho)
            else:
                achado = CITA_PLANO.search(doc)
                if achado:
                    violacoes.append("%s: a docstring cita plano (`%s`)" % (caminho, achado.group(0)))
    return violacoes


def sob(nome, pacote):
    """Diz se o nome é o pacote ou está dentro dele."""
    return nome == pacote or nome.startswith(pacote + ".")


def importados(no_arq, caminho):
    """Cada import do módulo como (linha, nome absoluto, nomes do from): `import a.b` dá ("a.b", []),
    `from a import b, c` dá ("a", ["b", "c"]). O relativo sai absoluto; o que sobe acima da raiz, não sai."""
    for no in ast.walk(no_arq):
        if isinstance(no, ast.Import):
            for alias in no.names:
                yield no.lineno, alias.name, []
        elif isinstance(no, ast.ImportFrom):
            absol = absoluto(caminho, no.level, no.module or "")
            if absol is not None:
                yield no.lineno, absol, [a.name for a in no.names]


def regra_camadas(raiz):
    """6. A borda não importa a tela, e a tela importa da borda só o instalador.borda.fonte."""
    violacoes = []
    for camada in ("borda", "tela"):
        for caminho in modulos_da_camada(raiz, camada):
            no_arq, erro = arvore(raiz, caminho)
            if erro:
                violacoes.append(erro)
                continue
            for linha, absol, nomes in importados(no_arq, caminho):
                ref = "%s:%d" % (caminho, linha)
                if camada == "borda":
                    if sob(absol, "instalador.tela") or (absol == "instalador" and "tela" in nomes):
                        violacoes.append("%s: a borda importa a tela (`%s`)" % (ref, absol))
                    continue
                # a tela: da borda, só o instalador.borda.fonte
                if not sob(absol, "instalador.borda") and not (absol == "instalador" and "borda" in nomes):
                    continue
                if absol == "instalador.borda.fonte" or (absol == "instalador.borda" and nomes == ["fonte"]):
                    continue
                violacoes.append("%s: a tela importa da borda o que não é o fonte (`%s`)" % (ref, absol))
    return violacoes


REGRAS = {
    1: lambda raiz, lista: regra_import(raiz),
    2: lambda raiz, lista: regra_es(raiz),
    3: regra_teto,
    4: regra_lista,
    5: lambda raiz, lista: regra_docstring(raiz),
    6: lambda raiz, lista: regra_camadas(raiz),
}
TITULOS = {
    1: "o nucleo só importa o nucleo e a biblioteca padrão",
    2: "o nucleo não toca o disco nem a tela",
    3: "nenhum módulo do instalador/ nem da guarda passa de %d linhas, salvo a lista datada" % TETO,
    4: "a lista datada só encolhe",
    5: "módulo de camada abre com docstring que não cita plano",
    6: "a borda não importa a tela, e a tela importa da borda só o instalador.borda.fonte",
}


# ---------------------------------------------------------------------------------------------
# Os mutantes: uma cópia da árvore, uma troca, e a regra tem de reprovar
# ---------------------------------------------------------------------------------------------

class Falta(Exception):
    """O trecho (ou o arquivo) que o mutante muda não está na cópia: conta como falha."""


SEMENTE = "instalador/nucleo/semente.py"
DOC_SEMENTE = '"""Semente do teste: decide sobre dado, sem tocar o disco nem a tela."""\n'
TEXTO_SEMENTE = DOC_SEMENTE + '''import os
import re
import sys
from instalador.nucleo import irmao
from . import outro


def juntar(a, b):
    partes = re.split("/", a)
    base = os.path.join(a, b)
    nome = os.path.basename(base) + os.sep + sys.platform + os.sep.join(partes)
    calculos = (os.path.relpath(a), os.path.isabs(a), os.path.expanduser(a), os.path.dirname(a),
                os.path.split(a), os.path.splitext(a), os.path.normpath(a))
    return base, nome, calculos, irmao, outro
'''
LINHA_BASE = "    base = os.path.join(a, b)\n"


def copiar_arvore(destino):
    """O instalador/, o pacote da guarda e os .py da raiz, sem o que o Python gera."""
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(destino, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(os.path.join(AQUI, *GUARDA.split("/")), os.path.join(destino, *GUARDA.split("/")),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for nome in os.listdir(AQUI):
        if nome.endswith(".py") and os.path.isfile(os.path.join(AQUI, nome)):
            shutil.copy2(os.path.join(AQUI, nome), os.path.join(destino, nome))


def escrever(raiz, caminho, texto):
    alvo = os.path.join(raiz, *caminho.split("/"))
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def aplicar(raiz, op):
    """Uma troca na cópia: ("criar", caminho, texto), ("substituir", caminho, antigo, novo),
    ("acrescentar", caminho, texto) ou ("cortar", caminho, n_linhas)."""
    tipo, caminho = op[0], op[1]
    if tipo == "criar":
        escrever(raiz, caminho, op[2])
        return
    if not os.path.isfile(os.path.join(raiz, *caminho.split("/"))):
        raise Falta("arquivo não achado na cópia: %s" % caminho)
    texto = ler(raiz, caminho)
    if tipo == "substituir":
        if op[2] not in texto:
            raise Falta("trecho não achado em %s: %r" % (caminho, op[2]))
        texto = texto.replace(op[2], op[3], 1)
    elif tipo == "acrescentar":
        texto += op[2]
    elif tipo == "cortar":
        texto = "\n".join(texto.split("\n")[:op[2]]) + "\n"
    else:
        raise Falta("troca desconhecida: %s" % tipo)
    escrever(raiz, caminho, texto)


def mudar_lista(lista, troca):
    """A lista do mutante: ("sem", caminho) ou ("data", caminho, nova_data). Caminho que não está nela
    conta como falha."""
    if troca[1] not in [e[0] for e in lista]:
        raise Falta("entrada não achada na lista: %s" % troca[1])
    if troca[0] == "sem":
        return [e for e in lista if e[0] != troca[1]]
    return [(e[0], troca[2], e[2]) if e[0] == troca[1] else e for e in lista]


def na_copia(ops, lista_troca=None):
    """Monta a cópia (árvore, semente e as trocas) e devolve (pasta, lista). Quem chama apaga a pasta."""
    pasta = tempfile.mkdtemp(prefix="arquitetura-")
    try:
        copiar_arvore(pasta)
        escrever(pasta, SEMENTE, TEXTO_SEMENTE)
        for op in ops:
            aplicar(pasta, op)
        return pasta, (mudar_lista(LISTA, lista_troca) if lista_troca else list(LISTA))
    except BaseException:
        shutil.rmtree(pasta, ignore_errors=True)
        raise


def rodar(regra, ops, lista_troca):
    """(violações, None) da regra na cópia, ou (None, mensagem) se o trecho não se acha."""
    try:
        pasta, lista = na_copia(ops, lista_troca)
    except Falta as erro:
        return None, str(erro)
    try:
        return REGRAS[regra](pasta, lista), None
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def mutante(regra, nome, ops, marca, lista_troca=None):
    """Aplica as trocas numa cópia e confere que a regra reprova, com uma violação que cita `marca`."""
    rotulo = "mutante da regra %d: %s" % (regra, nome)
    achados, falta = rodar(regra, ops, lista_troca)
    if falta:
        conferir(rotulo + " (o trecho não se acha)", False, [falta])
        return
    conferir(rotulo, any(marca in a for a in achados),
             ["a regra não reprovou, ou não citou `%s`: %r" % (marca, achados)])


def controle(regra, nome, ops, lista_troca=None):
    """Troca que NÃO deve reprovar a regra: o limite dela, para o mutante não valer por acaso."""
    rotulo = "controle da regra %d: %s" % (regra, nome)
    achados, falta = rodar(regra, ops, lista_troca)
    if falta:
        conferir(rotulo + " (o trecho não se acha)", False, [falta])
        return
    conferir(rotulo, achados == [], achados)


def em_linha_base(codigo):
    return ("substituir", SEMENTE, LINHA_BASE, "    " + codigo + "\n")


def mais_um_import(linha):
    return ("substituir", SEMENTE, "import re\n", "import re\n" + linha + "\n")


def semente_em(camada, *importes):
    """Um módulo novo numa camada da cópia, com a docstring da semente e os imports dados."""
    return ("criar", "instalador/%s/semente.py" % camada, DOC_SEMENTE + "".join(i + "\n" for i in importes))


def casos_da_stdlib():
    positivos = ["os", "re", "sys", "json", "hashlib", "subprocess", "shutil", "__future__",
                 "collections.abc", "fcntl", "_thread", "math", "typing", "importlib.machinery"]
    negativos = ["instalador", "instalador.nucleo", "pytest", "requests", "yaml", "semente"]
    fora = [n for n in positivos if not da_stdlib_por_caminho(n)]
    dentro = [n for n in negativos if da_stdlib_por_caminho(n)]
    conferir("portabilidade: sem o sys.stdlib_module_names, o caminho reconhece a biblioteca padrão "
             "(o que o 3.8 usa)", not fora and not dentro,
             ["biblioteca padrão não reconhecida: %r" % fora, "de fora reconhecido: %r" % dentro])
    if getattr(sys, "stdlib_module_names", None) is not None:
        conferir("portabilidade: com o sys.stdlib_module_names, os dois caminhos dão a mesma resposta",
                 all(da_stdlib(n) == da_stdlib_por_caminho(n) for n in positivos + negativos))


def main():
    casos_da_stdlib()

    # A árvore de hoje.
    faltam = [c for c in CAMADAS if not os.path.isfile(os.path.join(AQUI, "instalador", c, "__init__.py"))]
    conferir("camadas: nucleo, borda e tela existem em instalador/, cada uma com __init__.py",
             not faltam, ["sem __init__.py: %s" % ", ".join(faltam)])
    conferir("lista datada: tem instalar.py e instalador/problemas.py, datados de 04/12/2026; o atualizar.py saiu "
             "ao chegar a 600 linhas",
             [(e[0], e[1]) for e in LISTA] == [("instalar.py", "04/12/2026"),
                                              ("instalador/problemas.py", "04/12/2026")])
    for regra in sorted(REGRAS):
        achados = REGRAS[regra](AQUI, LISTA)
        conferir("regra %d: %s" % (regra, TITULOS[regra]), achados == [], achados)

    # A semente limpa passa nas seis regras: o controle de todos os mutantes.
    todos = []
    for regra in sorted(REGRAS):
        achados, falta = rodar(regra, [], None)
        todos += [falta] if falta else achados
    conferir("semente: o módulo limpo, na cópia, passa nas seis regras", todos == [], todos)

    # Regra 1: o import.
    mutante(1, "import de módulo da borda", [mais_um_import("from instalador.borda import fonte")], SEMENTE)
    mutante(1, "import de módulo da tela, por `import`",
            [mais_um_import("import instalador.tela.relatorio")], SEMENTE)
    mutante(1, "import de módulo do topo do instalador/",
            [mais_um_import("from instalador import copias")], SEMENTE)
    mutante(1, "import de terceiro", [mais_um_import("import requests")], SEMENTE)
    mutante(1, "import relativo que sobe do nucleo", [mais_um_import("from ..borda import fonte")], SEMENTE)

    # Regra 2: a E/S, um mutante por tipo.
    mutante(2, "open", [em_linha_base("base = open(a).read()")], SEMENTE)
    mutante(2, "os.path.exists", [em_linha_base("base = os.path.exists(a)")], SEMENTE)
    mutante(2, "os.path.isfile", [em_linha_base("base = os.path.isfile(a)")], SEMENTE)
    mutante(2, "os.listdir", [em_linha_base("base = os.listdir(a)")], SEMENTE)
    mutante(2, "subprocess", [mais_um_import("import subprocess")], SEMENTE)
    mutante(2, "import shutil", [mais_um_import("import shutil")], SEMENTE)
    mutante(2, "print", [em_linha_base("base = print(a)")], SEMENTE)
    mutante(2, "input", [em_linha_base("base = input(a)")], SEMENTE)
    mutante(2, "sys.stdout", [em_linha_base("base = sys.stdout")], SEMENTE)
    mutante(2, "sys.stdin", [em_linha_base("base = sys.stdin")], SEMENTE)
    mutante(2, "from os import listdir", [mais_um_import("from os import listdir")], SEMENTE)
    mutante(2, "os.environ", [em_linha_base("base = os.environ")], SEMENTE)
    mutante(2, "os solto", [em_linha_base("base = dir(os)")], SEMENTE)

    # Regra 3: o teto.
    mutante(3, "módulo do instalador/ que passa de 600 linhas",
            [("acrescentar", "instalador/copias.py", "#\n" * TETO)], "instalador/copias.py")
    mutante(3, "entrada da raiz nova que passa de 600 linhas",
            [("criar", "novo.py", "#\n" * (TETO + 1))], "novo.py")
    mutante(3, "módulo de camada que passa de 600 linhas",
            [("acrescentar", SEMENTE, "#\n" * TETO)], SEMENTE)
    mutante(3, "módulo da guarda que passa de 600 linhas",
            [("acrescentar", GUARDA + "/segredo.py", "#\n" * TETO)], GUARDA + "/segredo.py")
    mutante(3, "módulo do leitor/ da guarda que passa de 600 linhas",
            [("acrescentar", GUARDA + "/leitor/lexico.py", "#\n" * TETO)], GUARDA + "/leitor/lexico.py")
    controle(3, "módulo da guarda com exatamente 600 linhas passa",
             [("criar", GUARDA + "/seiscentas.py", "#\n" * TETO)])
    mutante(3, "arquivo da lista tirado dela", [], "instalar.py", lista_troca=("sem", "instalar.py"))
    controle(3, "módulo com exatamente 600 linhas passa",
             [("criar", "instalador/seiscentas.py", "#\n" * TETO)])

    # Regra 4: a lista.
    mutante(4, "arquivo da lista que encolheu a 600 linhas",
            [("cortar", "instalador/problemas.py", TETO)], "instalador/problemas.py")
    mutante(4, "entrada com data depois de 04/12/2026", [], "instalar.py",
            lista_troca=("data", "instalar.py", "05/12/2026"))
    controle(4, "arquivo da lista com 601 linhas segue na lista",
             [("cortar", "instalador/problemas.py", TETO + 1)])
    controle(4, "entrada datada de 04/12/2026 passa", [],
             lista_troca=("data", "instalar.py", "04/12/2026"))

    # Regra 5: a docstring.
    mutante(5, "módulo de camada sem docstring", [("substituir", SEMENTE, DOC_SEMENTE, "")], SEMENTE)
    mutante(5, "docstring que cita a tarefa",
            [("substituir", SEMENTE, "Semente do teste", "Semente da T-704")], SEMENTE)
    mutante(5, "docstring que cita o arquivo do plano",
            [("substituir", SEMENTE, "Semente do teste", "Semente de docs/plans/x.md")], SEMENTE)
    mutante(5, "docstring que cita o plano pela palavra",
            [("substituir", SEMENTE, "Semente do teste", "Semente do plano")], SEMENTE)
    mutante(5, "__init__.py de camada vazio",
            [("cortar", "instalador/borda/__init__.py", 0)], "instalador/borda/__init__.py")

    # Regra 6: a camada. A borda não importa a tela; a tela importa da borda só o fonte.
    MARCA_BORDA = "instalador/borda/semente.py"
    MARCA_TELA = "instalador/tela/semente.py"
    mutante(6, "borda importa a tela, por from", [semente_em("borda", "from instalador.tela import escolhas")],
            MARCA_BORDA)
    mutante(6, "borda importa a tela, por import", [semente_em("borda", "import instalador.tela.relatorio")],
            MARCA_BORDA)
    mutante(6, "borda importa a tela, relativa", [semente_em("borda", "from ..tela import relatorio")], MARCA_BORDA)
    mutante(6, "tela importa outro módulo da borda, por from",
            [semente_em("tela", "from instalador.borda import projeto")], MARCA_TELA)
    mutante(6, "tela importa outro módulo da borda, por from de submódulo",
            [semente_em("tela", "from instalador.borda.projeto import sinais")], MARCA_TELA)
    mutante(6, "tela importa outro módulo da borda, por import",
            [semente_em("tela", "import instalador.borda.projeto")], MARCA_TELA)
    mutante(6, "tela importa outro módulo da borda, relativa",
            [semente_em("tela", "from ..borda.projeto import sinais")], MARCA_TELA)
    mutante(6, "tela importa o pacote da borda", [semente_em("tela", "from instalador import borda")], MARCA_TELA)
    controle(6, "tela importa o fonte, em todas as formas",
             [semente_em("tela", "from instalador.borda import fonte", "import instalador.borda.fonte",
                         "from instalador.borda.fonte import KIT", "from ..borda import fonte")])

    print("arquitetura: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
