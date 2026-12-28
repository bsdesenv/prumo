#!/usr/bin/env python3
"""Harness do código morto do pacote da guarda (pecas/claude/hooks/guarda/): lê o pacote pelo ast, sem importá-lo.

Uso:  python3 tests/guarda-codigo-morto.test.py   (de qualquer diretório)

Confere, em todo .py do pacote (inclusive leitor/), que:
  1. toda função, classe, método e constante tem quem a use (um nome, um atributo, um import ou um item do `__all__`,
     fora do próprio corpo da definição: a recursão sozinha não conta);
  2. toda chave de dados/*.json que é do esquema (e não um nome de programa, que é dado) é lida pelo código, num
     índice ou num `.get` fora do dados.py, que só valida;
  3. nenhum comando vem depois de return, raise, continue ou break no mesmo bloco.

O ponto de entrada (guarda.py) não precisa de exceção: o `main` é chamado no `if __name__ == "__main__"`, e o resto dele
é chamado pelo `main` e pela tabela MODOS. Cada regra tem prova numa cópia temporária do pacote, com o defeito posto de
propósito (o kit nunca é editado); a cópia sem defeito passa.
"""
import ast
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")

# Os mapas do JSON cujas chaves são nomes de programa, isto é, dado e não esquema. Abaixo deles, o "*" é o nome.
MAPAS = {("so_texto", "opcoes"), ("carrega", "curtas"), ("busca",), ("lancadores",), ("escreve_com",),
         ("intocavel", "listagem")}
BLOCOS = ("body", "orelse", "finalbody")
ENCERRAM = (ast.Return, ast.Raise, ast.Continue, ast.Break)

resultados = []


def conferir(nome, condicao):
    resultados.append((nome, bool(condicao)))


def py_do_pacote(pacote):
    """Os .py do pacote, como caminho relativo com "/", em ordem."""
    achados = []
    for pasta, subs, arquivos in os.walk(pacote):
        subs[:] = sorted(s for s in subs if s != "__pycache__")
        for arq in sorted(arquivos):
            if arq.endswith(".py"):
                achados.append(os.path.relpath(os.path.join(pasta, arq), pacote).replace(os.sep, "/"))
    return achados


def ler_arvores(pacote):
    arvores = {}
    for caminho in py_do_pacote(pacote):
        with open(os.path.join(pacote, *caminho.split("/")), encoding="utf-8") as f:
            arvores[caminho] = ast.parse(f.read(), caminho)
    return arvores


def _alvos(alvo):
    """Os nomes que uma atribuição cria (desempacotando tupla e lista)."""
    if isinstance(alvo, ast.Name):
        return [alvo]
    if isinstance(alvo, (ast.Tuple, ast.List)):
        return [n for e in alvo.elts for n in _alvos(e)]
    return []


def _dunder(nome):
    return nome.startswith("__") and nome.endswith("__")


def definicoes(arvore):
    """(nome, linha, fim) de toda função e classe, e de toda constante de módulo ou de classe. `__nome__` fica de fora."""
    achadas = []
    for no in ast.walk(arvore):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            achadas.append((no.name, no.lineno, no.end_lineno))
        if isinstance(no, (ast.Module, ast.ClassDef)):
            for filho in no.body:
                if isinstance(filho, ast.Assign):
                    nomes = [n for t in filho.targets for n in _alvos(t)]
                elif isinstance(filho, ast.AnnAssign):
                    nomes = _alvos(filho.target)
                else:
                    continue
                achadas += [(n.id, filho.lineno, filho.end_lineno) for n in nomes]
    return [d for d in achadas if not _dunder(d[0])]


def usos(arvore):
    """(nome, linha) de tudo que usa um nome: leitura de variável, atributo, import e item do `__all__`."""
    achados = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Name) and isinstance(no.ctx, ast.Load):
            achados.append((no.id, no.lineno))
        elif isinstance(no, ast.Attribute):
            achados.append((no.attr, no.lineno))
        elif isinstance(no, ast.ImportFrom):
            achados += [(a.name, no.lineno) for a in no.names]
        elif isinstance(no, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in no.targets):
            achados += [(e.value, no.lineno) for e in ast.walk(no.value)
                        if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return achados


def sem_uso(arvores):
    """As definições do pacote sem nenhum uso fora do próprio corpo, como "arquivo:linha nome"."""
    todos = {c: usos(a) for c, a in arvores.items()}
    achadas = []
    for caminho, arvore in arvores.items():
        for nome, linha, fim in definicoes(arvore):
            fora = [1 for c, lista in todos.items() for n, l in lista
                    if n == nome and not (c == caminho and linha <= l <= fim)]
            if not fora:
                achadas.append("%s:%d %s" % (caminho, linha, nome))
    return sorted(achadas)


def chaves_do_esquema(valor, caminho=()):
    """(caminho, chave) de cada chave do esquema do JSON; as chaves dos MAPAS são nomes de programa e não entram."""
    achadas = []
    if isinstance(valor, dict):
        for chave, filho in valor.items():
            if caminho in MAPAS:
                achadas += chaves_do_esquema(filho, caminho + ("*",))
            else:
                achadas.append((caminho + (chave,), chave))
                achadas += chaves_do_esquema(filho, caminho + (chave,))
    return achadas


def lidas(arvores):
    """Os textos usados como índice (`x["chave"]`) ou como argumento de `.get` em módulo que não é o dados.py."""
    textos = set()
    for caminho, arvore in arvores.items():
        if caminho == "dados.py":
            continue
        for no in ast.walk(arvore):
            indice = None
            if isinstance(no, ast.Subscript):
                indice = no.slice.value if isinstance(no.slice, ast.Index) else no.slice   # ast.Index só até o 3.8
            elif isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "get" and no.args:
                indice = no.args[0]
            if isinstance(indice, ast.Constant) and isinstance(indice.value, str):
                textos.add(indice.value)
    return textos


def chave_sem_leitor(pacote, arvores):
    """As chaves do esquema de dados/*.json que nenhum módulo lê, como "arquivo.json chave.caminho"."""
    lidos = lidas(arvores)
    achadas = []
    pasta = os.path.join(pacote, "dados")
    for arquivo in sorted(os.listdir(pasta)):
        if arquivo.endswith(".json"):
            with open(os.path.join(pasta, arquivo), encoding="utf-8") as f:
                conteudo = json.load(f)
            achadas += ["%s %s" % (arquivo, ".".join(c)) for c, chave in chaves_do_esquema(conteudo) if chave not in lidos]
    return achadas


def inalcancavel(arvores):
    """O primeiro comando que vem depois de return, raise, continue ou break no mesmo bloco, como "arquivo:linha"."""
    achados = []
    for caminho, arvore in arvores.items():
        for no in ast.walk(arvore):
            for campo in BLOCOS:
                bloco = getattr(no, campo, None)
                if isinstance(bloco, list) and bloco and isinstance(bloco[0], ast.stmt):
                    achados += ["%s:%d" % (caminho, seguinte.lineno)
                                for anterior, seguinte in zip(bloco, bloco[1:]) if isinstance(anterior, ENCERRAM)]
    return sorted(achados)


def examinar(pacote):
    """As três listas do pacote: nome sem uso, chave sem leitor e código inalcançável."""
    arvores = ler_arvores(pacote)
    return sem_uso(arvores), chave_sem_leitor(pacote, arvores), inalcancavel(arvores)


# ---- o pacote do kit
morto, sem_leitor, inalcancaveis = examinar(PACOTE)
conferir("o pacote lê (%d módulos), a busca e o disco entre eles" % len(py_do_pacote(PACOTE)),
         len(py_do_pacote(PACOTE)) >= 8 and {"busca.py", "disco.py"} <= set(py_do_pacote(PACOTE)))
conferir("toda função, classe e constante tem quem a use (%s)" % morto, not morto)
conferir("toda chave de dados/*.json é lida pelo código (%s)" % sem_leitor, not sem_leitor)
conferir("nenhum código vem depois de return ou raise no mesmo bloco (%s)" % inalcancaveis, not inalcancaveis)

# ---- o defeito posto de propósito, numa cópia do pacote
TEMPORARIA = tempfile.mkdtemp(prefix="guarda-morto-")


def copia(nome, acrescentar=None, json_chave=None):
    """O pacote copiado, com o texto no fim do módulo ({arquivo: texto}) e a chave no JSON ({arquivo: (pai, chave)})."""
    destino = os.path.join(TEMPORARIA, nome)
    shutil.copytree(PACOTE, destino, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for arquivo, texto in (acrescentar or {}).items():
        with open(os.path.join(destino, *arquivo.split("/")), "a", encoding="utf-8") as f:
            f.write("\n" + texto)
    for arquivo, (pai, chave) in (json_chave or {}).items():
        caminho = os.path.join(destino, "dados", arquivo)
        with open(caminho, encoding="utf-8") as f:
            conteudo = json.load(f)
        alvo = conteudo
        for p in pai:
            alvo = alvo[p]
        alvo[chave] = ["sem-leitor"]
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(conteudo, f, indent=2)
    return destino


try:
    limpa = examinar(copia("limpa"))
    conferir("a cópia sem defeito passa nas três regras", limpa == ([], [], []))

    # 1. o nome sem uso: função, classe, constante, método e função de dentro de outra, em módulos de níveis diferentes
    sobra = examinar(copia("nome", acrescentar={
        "segredo.py": "def sobrando(): return 1\n\n\nclass Sobra:\n    def metodo_sobrando(self): return 2\n\n\nSOBRA = 3\n",
        "leitor/lexico.py": "def sobra_do_leitor(): return 4\n",
        "busca.py": "def sobra_da_busca(): return 7\n",
        "disco.py": "SOBRA_DO_DISCO = 8\n",
        "adaptador.py": "def pai():\n    def filha(): return 5\n    return 6\n"}))[0]
    for nome in ("sobrando", "Sobra", "metodo_sobrando", "SOBRA", "sobra_do_leitor", "sobra_da_busca",
                 "SOBRA_DO_DISCO", "pai", "filha"):
        conferir("o nome sem uso `%s` faz o teste falhar" % nome, any(s.endswith(" " + nome) for s in sobra))
    conferir("o nome sem uso só acusa o que foi posto (%d)" % len(sobra), len(sobra) == 9)

    recursiva = examinar(copia("recursiva", acrescentar={"segredo.py": "def gira(n):\n    return gira(n - 1)\n"}))[0]
    conferir("a função que só chama a si mesma não conta como usada", any(s.endswith(" gira") for s in recursiva))
    usada = examinar(copia("usada", acrescentar={
        "segredo.py": "def usada(): return 1\n\n\nclass Dois:\n    def um(self): return self.dois()\n    def dois(self): return usada()\n",
        "usos.py": "import segredo\n\n\ndef chama(): return segredo.Dois().um()\n"}))[0]
    conferir("o nome usado por outro módulo, por atributo ou por self não é acusado",
             not [s for s in usada if s.split()[-1] in ("usada", "Dois", "um", "dois")])

    # 2. a chave sem leitor, no topo, dentro de um objeto de esquema e dentro de um mapa de programa
    chaves = examinar(copia("chave", json_chave={
        "programas.json": (("so_olha",), "sem_leitor_aninhada"),
        "segredos.json": ((), "sem_leitor_do_topo")}))[1]
    conferir("a chave do topo sem leitor faz o teste falhar", any("sem_leitor_do_topo" in c for c in chaves))
    conferir("a chave de dentro de um objeto sem leitor faz o teste falhar",
             any("so_olha.sem_leitor_aninhada" in c for c in chaves))
    conferir("a chave sem leitor só acusa o que foi posto (%d)" % len(chaves), len(chaves) == 2)
    programa = examinar(copia("programa", json_chave={"programas.json": (("busca",), "programa-novo")}))[1]
    conferir("o nome de programa novo num mapa é dado, não chave de esquema", programa == [])

    # 3. o código inalcançável
    morto_depois = examinar(copia("depois", acrescentar={
        "segredo.py": "def a(x):\n    return x\n    x += 1\n\n\ndef b(x):\n    raise ValueError(x)\n    print(x)\n\n\n"
                      "def c(xs):\n    for x in xs:\n        if x:\n            continue\n            print(x)\n"
                      "    try:\n        return 1\n    except OSError:\n        raise\n        print(2)\n    else:\n        pass\n",
        "usos.py": "import segredo\n\n\ndef chama(): return segredo.a(1), segredo.b(2), segredo.c([3])\n"}))[2]
    conferir("o código depois de return, raise, continue e do raise de um except é acusado (%s)" % morto_depois,
             len(morto_depois) == 4)
    # return no fim do bloco, e `return` dentro de um if seguido de código, não são inalcançáveis
    sem_defeito = examinar(copia("alcancavel", acrescentar={
        "segredo.py": "def d(x):\n    if x:\n        return 1\n    return 2\n",
        "usos.py": "import segredo\n\n\ndef chama2(): return segredo.d(1)\n"}))[2]
    conferir("return dentro de um if, com código depois do if, não é acusado", sem_defeito == [])
finally:
    shutil.rmtree(TEMPORARIA, ignore_errors=True)

conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])

falhas = [n for n, ok in resultados if not ok]
for n, ok in resultados:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-codigo-morto: %d caso(s), %d falha(s)" % (len(resultados), len(falhas)))
sys.exit(1 if falhas else 0)
