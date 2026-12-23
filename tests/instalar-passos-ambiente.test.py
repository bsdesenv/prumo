"""Prova instalador/passos_ambiente.py: o item do ambiente à parte, com as letras, os comandos e o texto.

Só chama as funções com destinos e npx falsos: não toca o disco. Sai 1 se alguma prova falhou.
"""
import ast
import os
import re
import sys

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import destinos as D  # noqa: E402
from instalador import passos_ambiente as P  # noqa: E402

falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


NPX = "npx @bsdesenv/prumo@9.9.9"
HOST = "servidor.exemplo"
TITULO_SEM_SERVIDOR = ("Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, "
                       "com histórico)")

# Os termos da lista da D8 vêm do próprio arquivo (a fonte): um por linha, # comenta. Termo todo em
# maiúsculas vale só em maiúsculas; os outros, sem diferença de caixa. Nenhum pode sair fora de parênteses.
TERMOS_ARQ = os.path.join(ORIGEM, "tests", "instalar-auditoria", "termos.txt")
with open(TERMOS_ARQ, encoding="utf-8") as f:
    TERMOS = [linha.strip() for linha in f if linha.strip() and not linha.lstrip().startswith("#")]
REGEX_TERMOS = {t: re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", 0 if t.isupper() else re.IGNORECASE)
                for t in TERMOS}
# O mesmo padrão de tests/arquitetura.test.py (CITA_PLANO): o código não cita plano, tarefa nem critério.
CITA_PLANO = re.compile(r"\bplanos?\b|docs/plans|\bT-\d+|\bAC-\d+|\bD\d+\b|\bF\d\b|\b\d{6}-\d"
                        r"|\bfrente [AB]\b", re.IGNORECASE)


def sem_parenteses(texto):
    return re.sub(r"\([^()]*\)", "", texto)


def titulos(passos):
    """Os títulos da lista de passos, incluindo as letras."""
    saida = []
    for p in passos:
        saida.append(p["titulo"])
        saida.extend(titulos(p["sub"]))
    return saida


def frases(texto):
    return [f.strip() for f in re.split(r"[.!?]+(?:\s+|$)|\n", texto) if f.strip()]


# --- sem grupo à parte: nenhum passo --------------------------------------------------------------
for nome, destinos in (("junto", D.ATALHOS["junto"]), ("spec", D.ATALHOS["spec"]),
                       ("maquina", D.ATALHOS["maquina"]), ("vazio", {})):
    conferir(f"sem grupo aparte ({nome}): devolve []", P.passos_do_ambiente(destinos, NPX, None) == [])

# --- com grupo à parte e sem servidor -----------------------------------------------------------
itens = P.passos_do_ambiente(D.ATALHOS["aparte"], NPX, None)
conferir("com grupo aparte e sem servidor: um item só", len(itens) == 1)
item = itens[0]
conferir("o título do item é o da D4, exato", item["titulo"] == TITULO_SEM_SERVIDOR)
conferir("o item não tem comando próprio", item["comando"] is None)
letras = item["sub"]
conferir("as letras a, b, c e d, na ordem", [x["titulo"][:3] for x in letras] == ["a) ", "b) ", "c) ", "d) "])
conferir("cada letra tem titulo, comando e sub (lista)",
         all(set(x) == {"titulo", "comando", "sub"} and isinstance(x["sub"], list) for x in letras))
conferir("a letra a não tem comando e não tem sub", letras[0]["comando"] is None and letras[0]["sub"] == [])
conferir("b, c e d trazem o comando com o NPX da versão",
         letras[1]["comando"] == NPX + " ambiente remoto <URL>"
         and letras[2]["comando"] == NPX + " ambiente enviar"
         and letras[3]["comando"] == NPX + " instalar")
conferir("d manda rodar o instalar e escolher o ambiente da equipe",
         'escolha "Usar o ambiente da equipe"' in letras[3]["titulo"] and "endereço" in letras[3]["titulo"])
a = letras[0]["titulo"]
conferir("a diz privado, vazio, sem README, sem .gitignore e sem licença",
         all(t in a for t in ("privado", "vazio", "sem README", "sem .gitignore", "sem licença")))
conferir("a traz o endereço que termina em .git, com o exemplo",
         ".git" in a and "https://servidor/equipe/ambiente.git" in a)
conferir("a traz as linhas do GitHub e do GitLab com os nomes dos botões",
         all(t in a for t in ("GitHub", "GitLab", '"+"', '"New repository"', '"Create repository"',
                              '"New project/repository"', '"Create blank project"', '"Create project"',
                              '"Code"', '"Clone with HTTPS"', '"Initialize repository with a README"')))
conferir("a diz que os nomes dos botões podem mudar", "podem mudar" in a)
conferir("a manda dar um nome ao repositório nos dois servidores", a.count("dê um nome") == 2)
conferir("a lista da D8 foi lida do termos.txt (com etapas, opcionais e instâncias)",
         len(TERMOS) > 20 and all(t in TERMOS for t in ("etapas", "opcionais", "instâncias", "ID", "GRUPO")))
conferir("c diz que enviar leva o ambiente para fora e que o passo b pede o sim",
         "leva o ambiente para fora deste computador" in letras[2]["titulo"]
         and "passo b pede o seu" in letras[2]["titulo"] and '"sim"' in letras[2]["titulo"])

# --- com o servidor já ligado -------------------------------------------------------------------
com_host = P.passos_do_ambiente(D.ATALHOS["aparte"], NPX, P.A_ENVIAR)
conferir("com servidor e commit por enviar: um item, com o comando enviar, sem letras",
         [(x["titulo"], x["comando"], x["sub"]) for x in com_host]
         == [("Enviar ao servidor o que você mudou", NPX + " ambiente enviar", [])])
a_salvar = P.passos_do_ambiente(D.ATALHOS["aparte"], NPX, P.A_SALVAR)
conferir("com servidor e arquivo por salvar: o mesmo item, com salvar antes de enviar",
         [x["titulo"] for x in a_salvar] == ["Enviar ao servidor o que você mudou"]
         and [x["comando"] for x in a_salvar[0]["sub"]] == [NPX + " ambiente salvar", NPX + " ambiente enviar"])
conferir("com servidor e tudo enviado: nenhum item", P.passos_do_ambiente(D.ATALHOS["aparte"], NPX, P.EM_DIA) == [])
conferir("com servidor: nenhum comando remoto, e o opcional do --simular some",
         not any("ambiente remoto" in (x["comando"] or "") for x in com_host + a_salvar[0]["sub"])
         and P.opcional_do_ambiente(D.ATALHOS["aparte"], NPX, P.EM_DIA) is None
         and P.opcional_do_ambiente(D.ATALHOS["aparte"], NPX, P.A_ENVIAR) is None)

# --- como_criar_o_repositorio -------------------------------------------------------------------
linhas = P.como_criar_o_repositorio(NPX)
conferir("como_criar: começa pelas linhas da letra a",
         linhas[:len(a.split("\n"))] == a.split("\n"))
conferir("como_criar: as letras b, c e d na ordem, cada uma com o seu comando",
         [x[:3] for x in linhas if re.match(r"^[bcd]\) ", x)] == ["b) ", "c) ", "d) "]
         and [x.strip() for x in linhas if x.startswith("   ")] == [
             NPX + " ambiente remoto <URL>", NPX + " ambiente enviar", NPX + " instalar"])
conferir("como_criar: o NPX é o que foi passado, sem outra versão",
         "9.9.9" in linhas[-1] and not any("@bsdesenv/prumo@" in x and "9.9.9" not in x for x in linhas))

# --- texto: frases de até 25 palavras e termos só entre parênteses ------------------------------
textos = titulos(item["sub"]) + [item["titulo"]] + titulos(a_salvar[0]["sub"]) + [a_salvar[0]["titulo"]]
textos += [x for x in linhas if not x.startswith("   ")]
todas = [f for t in textos for f in frases(t)]
conferir(f"o texto tem frases para conferir ({len(todas)})", len(todas) > 10)
longas = [f for f in todas if len(f.split()) > 25]
conferir("nenhuma frase passa de 25 palavras", not longas)
achados = [t for t in TERMOS for txt in textos if REGEX_TERMOS[t].search(sem_parenteses(txt))]
conferir("nenhum termo da lista da D8 fora de parênteses", not achados)

# --- o módulo: função pura, sem plano no código, compatível com 3.8, sem caminho desta máquina -
with open(P.__file__, encoding="utf-8") as f:
    fonte = f.read()
arvore = ast.parse(fonte)
chamadas = {n.func.id for n in ast.walk(arvore) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
conferir("função pura: não chama open, print nem input", not chamadas & {"open", "print", "input"})
modulos = set()
for n in ast.walk(arvore):
    if isinstance(n, ast.Import):
        modulos.update(a.name for a in n.names)
    elif isinstance(n, ast.ImportFrom):
        modulos.add(n.module)
conferir("só importa o pacote instalador (o destinos)", modulos == {"instalador"})
conferir("docstring e comentários não citam plano, tarefa nem critério", not CITA_PLANO.search(fonte))
try:
    ast.parse(fonte, feature_version=(3, 8))
    compativel = True
except SyntaxError:
    compativel = False
conferir("compatível com Python 3.8 (a sintaxe)", compativel)
conferir("nenhum caminho absoluto desta máquina", not re.search(r"/home/|/var/|/Users/|/tmp/|[A-Za-z]:\\", fonte))

print(f"\n{total[0] - len(falhas)}/{total[0]} provas ok" + (f"; falharam: {', '.join(falhas)}" if falhas else ""))
sys.exit(1 if falhas else 0)
