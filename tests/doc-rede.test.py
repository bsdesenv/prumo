#!/usr/bin/env python3
"""Prova que a lista de rede do README bate com os comandos de rede dos scripts (AC-1802).

- Os scripts do kit (pecas/scripts/, em qualquer subpasta, sem *.test.sh nem fixtures/) usam
  `git fetch`, `git push` e `gh`. Cada comando que aparecer no código precisa estar no trecho do
  README que começa em "O prumo usa a internet" e vai até o fechamento do bloco.
- O README não atribui ao kit a conferência da tabela de preços: quem confere é o agente, na
  página do provedor. Régua: uma frase com "tabela de preços", um verbo de conferir e sem "não" nem
  "agente" é atribuição ao kit. Régua nova nasce com fixture nos dois sentidos (abaixo).
"""
import os
import re
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(KIT, "README.md")
SCRIPTS = os.path.join(KIT, "pecas", "scripts")

# comando de rede -> (padrão no código do script, padrão no texto do README)
REDE = {
    "git fetch": (r"\bgit\s+fetch\b", r"\bgit fetch\b"),
    "git push": (r"\bgit\s+push\b", r"\bgit push\b"),
    "gh": (r"\bgh\s+(run|pr|api|issue|release|auth|repo|workflow)\b", r"\bgh\b"),
}
INICIO_LISTA = "O prumo usa a internet"
FIM_LISTA = "</details>"
PRECO = re.compile(r"tabela de pre[cç]os", re.I)
CONFERE = re.compile(r"\b(confer|consult|busc|baix|verific|checa|acess)", re.I)
NEGA = re.compile(r"\b(não|agente)\b", re.I)

# fixtures da própria régua: uma frase que atribui ao kit e uma que põe o agente a conferir
FRASE_RUIM = ("O prumo usa a internet para três coisas: ver se há versão nova; e, com a medição de "
              "custo ligada, conferir a tabela de preços do provedor.")
FRASE_BOA = ("A medição de custo não busca nada: ela só compara a data da tabela de preços e, quando a "
             "data vence, é o agente que confere a tabela na página do provedor.")

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def normalizar(texto):
    return " ".join(texto.split())


def atribui_conferencia(texto):
    """A primeira frase que põe o kit a conferir a tabela de preços, ou None."""
    for frase in re.split(r"[.;!?]", normalizar(texto)):
        if PRECO.search(frase) and CONFERE.search(frase) and not NEGA.search(frase):
            return frase.strip()
    return None


def bloco_rede(texto):
    """O trecho do README que lista o que acessa a rede, ou None se ele não existe."""
    i = texto.find(INICIO_LISTA)
    if i < 0:
        return None
    j = texto.find(FIM_LISTA, i)
    return texto[i:j] if j >= 0 else texto[i:]


def comandos_dos_scripts():
    """Os comandos de rede que algum script do kit usa, lidos do código (sem os testes)."""
    achados = set()
    for raiz, pastas, arquivos in os.walk(SCRIPTS):
        pastas[:] = [p for p in pastas if p != "fixtures"]
        for nome in arquivos:
            if not nome.endswith(".sh") or nome.endswith(".test.sh"):
                continue
            with open(os.path.join(raiz, nome), encoding="utf-8") as f:
                codigo = f.read()
            for cmd, (padrao, _) in REDE.items():
                if re.search(padrao, codigo):
                    achados.add(cmd)
    return achados


def main():
    # a régua primeiro: ela tem de reprovar a frase ruim e aceitar a boa
    conferir("rede: a régua reprova a frase que atribui ao kit a conferência da tabela",
             atribui_conferencia(FRASE_RUIM) is not None)
    conferir("rede: a régua aceita a frase que põe o agente a conferir a tabela",
             atribui_conferencia(FRASE_BOA) is None)

    with open(README, encoding="utf-8") as f:
        texto = normalizar(f.read())

    achados = comandos_dos_scripts()
    conferir("rede: a varredura acha comandos de rede nos scripts (não passa de graça)", bool(achados))

    bloco = bloco_rede(texto)
    conferir("rede: o README tem a lista do que acessa a rede", bloco is not None)
    bloco = bloco or ""
    for cmd in sorted(achados):
        padrao_doc = REDE[cmd][1]
        conferir(f"rede: a lista do README traz {cmd}", re.search(padrao_doc, bloco) is not None)

    frase = atribui_conferencia(texto)
    conferir("rede: o README não atribui ao kit a conferência da tabela de preços", frase is None)
    if frase:
        print(f"       frase: {frase}")

    print("doc-rede: %d falha(s)   (%d ok)" % (len(FALHAS), TOTAL - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
