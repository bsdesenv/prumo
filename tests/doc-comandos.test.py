#!/usr/bin/env python3
"""Prova que todo `problemas <nome>` citado no CLI e na documentação existe no catálogo.

O nome vale quando o próprio CLI o aceita (problemas.por_id: id ou alias de estado). Cada citação
que não existe sai como FALHA, com o arquivo e a linha. O nome antigo `editada-core` não pode
aparecer em texto versionado do kit: fora de docs/plans (histórico) e dos dois testes que o citam para
provar a ausência (este e o do catálogo).

Prova também que a documentação da lista de guarda diz o que o código tem: os campos de uma regra (regras.py) e os modos do
guarda.py na seção 10.1, nenhum a mais nem a menos, o exemplo dela aceito pelas conferências do --somar, e nenhum texto
mandando criar a conf antiga. Uso: python3 tests/doc-comandos.test.py [RAIZ]; sem RAIZ, testa o kit em que o
teste está.
"""
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "pecas", "claude", "hooks", "guarda"))
sys.dont_write_bytecode = True

import dados  # noqa: E402
import destrutivo  # noqa: E402
import guarda  # noqa: E402
import lista  # noqa: E402
import regras  # noqa: E402
from instalador import problemas  # noqa: E402

ARQUIVOS = ["bin/prumo.mjs", "PROBLEMAS.md", "README.md", "ATUALIZAR.md", "COMO-REPLICAR.md",
            "docs/DOCUMENTACAO.md"]
# A forma do pacote (npx @bsdesenv/prumo[@versão] problemas X), a do comando local (prumo problemas X)
# e a do motor (problemas.py X).
CITACOES = [
    re.compile(r"@bsdesenv/prumo(?:@[\d.]+)?[ \t]+problemas[ \t]+([a-z][a-z0-9-]*)"),
    re.compile(r"(?<![\w@/-])prumo[ \t]+problemas[ \t]+([a-z][a-z0-9-]*)"),
    re.compile(r"problemas\.py[ \t]+([a-z][a-z0-9-]*)"),
]
ANTIGO = "editada-core"
ESTE = os.path.realpath(__file__)
# o teste do catálogo cita o nome antigo para provar que ele saiu (por_id(...) is None)
PROVAS_DA_AUSENCIA = {"tests/problemas.test.py"}

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  " + nome)


def arquivos_do_kit():
    """Os arquivos versionados do kit (fora do histórico em docs/plans e das provas da ausência)."""
    try:
        saida = subprocess.run(["git", "-C", RAIZ, "ls-files"], capture_output=True, text=True, check=True)
        caminhos = saida.stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        caminhos = [os.path.relpath(os.path.join(a, n), RAIZ)
                    for a, _, ns in os.walk(RAIZ) for n in ns if ".git" not in a.split(os.sep)]
    for rel in caminhos:
        if rel.startswith("docs/plans/") or rel in PROVAS_DA_AUSENCIA:
            continue
        if os.path.realpath(os.path.join(RAIZ, rel)) != ESTE:
            yield rel


def textos_do_kit():
    """Os textos do kit, como (caminho relativo, conteúdo); o que não é texto fica de fora."""
    for rel in arquivos_do_kit():
        try:
            with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
                yield rel, f.read()
        except (UnicodeDecodeError, OSError):
            continue


achados = set()
lidos = {}
for rel in ARQUIVOS:
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        conferir(f"{rel} existe", False)
        continue
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    lidos[rel] = texto
    for n, linha in enumerate(texto.splitlines(), 1):
        for padrao in CITACOES:
            for m in padrao.finditer(linha):
                achados.add((rel, n, m.group(1)))

conferir(f"há citações de `problemas <nome>` (o teste não é vazio): {len(achados)}", len(achados) >= 3)
for rel, n, nome in sorted(achados):
    conferir(f"{rel}:{n} `problemas {nome}` existe no catálogo", problemas.por_id(nome) is not None)

for rel in ("PROBLEMAS.md", "bin/prumo.mjs"):
    conferir(f"{rel} manda rodar `problemas editada`", bool(re.search(
        r"@bsdesenv/prumo(?:@[\d.]+)? problemas editada\b", lidos.get(rel, ""))))

citam_antigo = [rel for rel, texto in textos_do_kit() if ANTIGO in texto]
conferir(f"`{ANTIGO}` não aparece em texto do kit: {', '.join(citam_antigo) or 'nenhum'}",
         not citam_antigo)

# A seção da guarda de segredo na documentação cita o que a guarda tem: os modos de conferir, os nomes e os
# modelos de dados/segredos.json (que a própria guarda lê) e os limites. Se a seção sumir, o teste reprova.
GUARDA_SEGREDOS = os.path.join(RAIZ, "pecas", "claude", "hooks", "guarda", "dados", "segredos.json")
DOC = lidos.get("docs/DOCUMENTACAO.md", "")
inicio = DOC.find("\n### 10.1. A trava de comandos\n")
fim = DOC.find("\n### 10.1C.", inicio) if inicio >= 0 else -1
secao = DOC[inicio:fim] if inicio >= 0 and fim > inicio else ""
conferir("docs/DOCUMENTACAO.md tem a seção 10.1 (a trava de comandos)", bool(secao))
conferir("a seção da guarda cita `--explicar`", "--explicar" in secao)
conferir("a seção da guarda cita `--casos`", "--casos" in secao)
conferir("a seção da guarda cita os limites", "Os limites" in secao)
try:
    with open(GUARDA_SEGREDOS, encoding="utf-8") as f:
        segredos = json.load(f)
except (OSError, ValueError):
    segredos = {"nomes": [], "modelos": []}
    conferir(f"{GUARDA_SEGREDOS} existe e é JSON", False)
conferir("a lista de segredos tem nomes e modelos", bool(segredos["nomes"]) and bool(segredos["modelos"]))
for nome in segredos["nomes"]:
    conferir(f"a seção da guarda cita o nome de segredo `{nome}`", nome.lstrip("*") in secao)
for modelo in segredos["modelos"]:
    conferir(f"a seção da guarda cita o modelo livre `.{modelo}`", f".{modelo}" in secao)



def primeira_coluna(cabecalho):
    """Os nomes entre crases da primeira coluna da tabela da seção que começa por `| <cabecalho> |`."""
    nomes, dentro = set(), False
    for linha in secao.splitlines():
        if linha.startswith(f"| {cabecalho} |"):
            dentro = True
        elif not linha.startswith("|"):
            dentro = False
        elif dentro:
            m = re.match(r"\| `([^`]+)` \|", linha)
            nomes |= {m.group(1)} if m else set()
    return nomes


# A lista de guarda: a tabela de campos e a de modos da 10.1 são o que o código tem, nem mais nem menos.
for cabecalho, do_codigo in (("Campo", set(regras.CHAVES)), ("Modo", set(guarda.DA_LISTA))):
    da_doc = primeira_coluna(cabecalho)
    conferir(f"10.1, tabela `{cabecalho}`: não falta {sorted(do_codigo - da_doc)} nem sobra {sorted(da_doc - do_codigo)}",
             da_doc == do_codigo)

# O exemplo da seção passa pelas mesmas conferências do --somar: o campo que não existe e o exemplo errado reprovam.
try:
    exemplo = json.loads(re.search(r"^```json\n(.*?)^```", secao, re.M | re.S).group(1))
    do_exemplo = [dict(regras.validar(r, "10.1"), lista="projeto") for r in exemplo["regras"]]
    erros = lista._erros_das_regras(do_exemplo, destrutivo.carregar(), dados.carregar()[0])
    erros += [f"o assunto {a} não existe" for a in exemplo["assuntos"] if a not in lista.ASSUNTOS]
    erros += [] if do_exemplo else ["sem regra"]
except (AttributeError, ValueError, KeyError, regras.ErroRegra) as e:
    erros = [str(e)]
conferir(f"o exemplo de regra da 10.1 vale no --somar: {erros}", not erros)

# Em todo texto de quem instala: o modo citado existe, e ninguém manda criar a conf que saiu.
GUIA = "pecas/spec/templates/ambiente-ia.md"
modos = set(guarda.MODOS) | set(guarda.DA_LISTA)
for rel, texto in textos_do_kit():
    if rel not in ARQUIVOS and rel != GUIA:
        continue
    for modo in re.findall(r"guarda\.py[ \t]+(--[a-z-]+)", texto):
        conferir(f"{rel}: o modo `{modo}` do guarda.py existe", modo in modos)
    if rel in ("COMO-REPLICAR.md", "docs/DOCUMENTACAO.md", GUIA):
        conferir(f"{rel} não manda criar a conf antiga", "safety-net.conf" not in texto)

print(f"doc-comandos: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
