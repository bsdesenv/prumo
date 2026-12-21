#!/usr/bin/env python3
"""Coerência entre as listas de modelo do kit: cada alias que o seletor oferece vale em todo lugar que lista modelo.

O kit repete os nomes dos modelos em seis lugares: instalador/modelos.py (ALIAS_CLAUDE, DEGRAU,
AGENTES_POR_PAPEL), instalador/respostas.py (o padrão, o recomendado, a dica e o texto do seletor),
instalador/problemas.py e instalar.py (os exemplos da linha de comando) e o hook aviso-contexto.py (a
família do modelo da sessão). O hook é uma peça que o projeto recebe por cópia, e não importa o
instalador: só este teste o amarra às listas. Cada prova diz o que quebra quando a lista sai do passo.
"""
import importlib.util
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(AQUI)
sys.path.insert(0, KIT)
from instalador import modelos, problemas, respostas  # noqa: E402

falhas = []


def conferir(nome, ok, detalhe=None):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)
        if detalhe:
            print("         " + detalhe)


def carregar_hook(nome):
    """O hook como módulo, sem rodar a entrada dele: sem stdin e sem o exit do carregamento."""
    spec = importlib.util.spec_from_file_location("hook_" + nome.replace("-", "_"),
                                                  os.path.join(KIT, "pecas", "claude", "hooks", nome + ".py"))
    modulo = importlib.util.module_from_spec(spec)
    stdin = sys.stdin
    sys.stdin = open(os.devnull)
    try:
        spec.loader.exec_module(modulo)
    except SystemExit:
        pass
    finally:
        sys.stdin.close()
        sys.stdin = stdin
    return modulo


def ler(*caminho):
    with open(os.path.join(KIT, *caminho), encoding="utf-8") as f:
        return f.read()


ALIAS = modelos.ALIAS_CLAUDE
aviso = carregar_hook("aviso-contexto")

# 1. O degrau: o aviso de degrau invertido enxerga todo alias do seletor (o fable no degrau do opus)
sem_degrau = [a for a in ALIAS if a not in modelos.DEGRAU]
conferir("todo alias do seletor está em modelos.DEGRAU", not sem_degrau, "sem degrau: " + ", ".join(sem_degrau))
conferir("todo degrau de modelos.DEGRAU é alias do seletor", all(d in ALIAS for d in modelos.DEGRAU))
conferir("o fable está no mesmo degrau do opus", modelos.DEGRAU["fable"] == modelos.DEGRAU["opus"])
conferir("os degraus vão de 0 a n-1, sem buraco (o fable divide o do opus)",
         sorted(set(modelos.DEGRAU.values())) == list(range(len(set(modelos.DEGRAU.values())))))
conferir("não sobrou a opção sem degrau no instalador nem no hook",
         not hasattr(modelos, "SEM_DEGRAU") and not hasattr(aviso, "FAMILIAS_SEM_AVISO"))

# 2. A família do modelo da sessão, no hook: a mesma que o degrau do instalador
sem_familia = [a for a in ALIAS if aviso.familia("claude-%s-5" % a) is None]
conferir("o aviso-contexto reconhece a família de todo alias do seletor",
         not sem_familia, "sem família: " + ", ".join(sem_familia))
divergem = [a for a in ALIAS if aviso.familia("claude-%s-5" % a) is not None
            and modelos.DEGRAU[aviso.familia("claude-%s-5" % a)] != modelos.DEGRAU[a]]
conferir("a família que o aviso-contexto dá a cada alias tem o degrau do alias (o fable conta como opus)",
         not divergem, "divergem: " + ", ".join(divergem))

# 3. O seletor e os textos dele
item = respostas.item_modelo("claude", "leve", None)
conferir("as opções do seletor do Claude são o ALIAS_CLAUDE", item["opcoes"] == list(ALIAS))
conferir("a dica do seletor lista o ALIAS_CLAUDE", respostas.DICA_MODELO["claude"] == "/".join(ALIAS))
conferir("o texto das opções válidas cita todo alias", all(a in item["validas"] for a in ALIAS))
conferir("a legenda do seletor cobre todo alias, e só eles", sorted(item["dicas"]) == sorted(ALIAS))

# 4. Padrão, recomendado e agentes
valores = [v for tabela in (respostas.PADRAO_MODELO, respostas.RECOMENDADO_MODELO)
           for escolhas in tabela.values() for v in escolhas.values()]
conferir("o padrão e o recomendado só usam alias do seletor", all(v in ALIAS for v in valores))
papeis = [p for tabela in (respostas.PADRAO_MODELO, respostas.RECOMENDADO_MODELO)
          for escolhas in tabela.values() for p in escolhas]
conferir("o padrão e o recomendado só nomeiam papéis de modelos.PAPEIS", all(p in modelos.PAPEIS for p in papeis))
conferir("o recomendado do Claude cobre os três papéis",
         sorted(respostas.RECOMENDADO_MODELO["claude"]) == sorted(modelos.PAPEIS))
rec = respostas.RECOMENDADO_MODELO["claude"]
graus = [modelos.DEGRAU.get(rec[p]) for p in ("leve", "pleno", "principal")]
conferir("o recomendado sobe de degrau do leve ao pleno e ao principal", None not in graus and graus == sorted(set(graus)))
conferir("os agentes por papel usam só harness de modelos.RUNTIMES e papel de modelos.PAPEIS",
         all(h in modelos.RUNTIMES and p in modelos.PAPEIS
             for h, agentes in modelos.AGENTES_POR_PAPEL.items() for p in agentes.values()))
conferir("os agentes do Claude e do opencode são os mesmos nomes, salvo os do Claude que o opencode não tem",
         {os.path.basename(c) for c in modelos.AGENTES_POR_PAPEL["opencode"]}
         <= {os.path.basename(c) for c in modelos.AGENTES_POR_PAPEL["claude"]})

# 5. Os exemplos de linha de comando
fontes = {"instalador/problemas.py": ler("instalador", "problemas.py"), "instalar.py": ler("instalar.py")}
exemplos = [(arq, h, p, v) for arq, texto in fontes.items()
            for h, p, v in re.findall(r"--modelo ([a-z]+):([a-z]+)=([^\s\"'<]+)", texto)]
ruins = ["%s: --modelo %s:%s=%s" % (arq, h, p, v) for arq, h, p, v in exemplos
         if h not in modelos.RUNTIMES or p not in modelos.PAPEIS or (h == "claude" and v not in ALIAS)
         and v not in modelos.SO_AGENTE and not v.startswith("claude-")]
conferir("todo exemplo de --modelo usa harness, papel e (no Claude) alias que existem",
         exemplos and not ruins, "; ".join(ruins))
ajuda = re.search(r"os modelos do Claude \"\n\s+\"\(([^)]*)\)", ler("instalador", "ajuda.py"))
conferir("a ajuda do --recomendado lista os modelos do RECOMENDADO_MODELO",
         ajuda is not None and sorted(x.strip() for x in ajuda.group(1).split(",")) == sorted(rec.values()))

print("modelos-coerencia: %d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
