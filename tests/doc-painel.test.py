#!/usr/bin/env python3
"""A documentação do painel bate com o comando (T-3517, AC-3518).

A lista das telas e a das opções vêm do código (terminal.TELAS e comando.OPCOES), e a das situações, da tabela
"Os cenários" do desenho, quando ele viaja com o repositório. Confere:
1. a seção do painel, no docs/DOCUMENTACAO.md, traz toda tela (na coluna "Nome no comando"), toda opção e
   todo cenário, e não cita opção nem tela que o comando não tem;
2. nenhuma linha de `prumo painel` citada no README, na DOCUMENTACAO e no COMO-REPLICAR usa opção ou tela que
   deixou de existir;
3. os termos internos não aparecem soltos na seção: só em código ou entre parênteses.

Cada conferência tem a sua mutação, em memória. Uso: python3 tests/doc-painel.test.py [RAIZ].
"""
import os
import re
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI
sys.path.insert(0, RAIZ)
sys.dont_write_bytecode = True

from instalador.painel import comando, terminal  # noqa: E402

DOC = "docs/DOCUMENTACAO.md"
CITAM = ("README.md", DOC, "COMO-REPLICAR.md")
DESENHO = "docs/plans/251226-2-o-painel-no-readme.md"
INICIO, FIM = "\n## 8B. ", "\n## 9. "
TERMOS = re.compile(r"\b(retratos?|faixas?|fatos?|degraus?|gatilhos?)\b", re.I)
CHAMADA = re.compile(r"(?:@bsdesenv/prumo(?:@[\d.]+)?|(?<![\w@/.-])(?:\./)?prumo)[ \t]+painel\b(.*)")

FALHAS = []
TOTAL = 0


def conferir(nome, ok, detalhe=()):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  " + nome + "".join("\n         " + d for d in detalhe))


def ler(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
        return f.read()


def secao_do_painel(doc):
    inicio = doc.find(INICIO)
    fim = doc.find(FIM, inicio)
    return doc[inicio:fim] if inicio >= 0 and fim > inicio else ""


def tabela(texto, coluna):
    """As linhas, em células, da primeira tabela cujo cabeçalho tem `coluna`: (índice da coluna, linhas)."""
    indice, linhas = None, []
    for linha in texto.split("\n"):
        celulas = [c.strip() for c in linha.strip().strip("|").split("|")] if linha.startswith("|") else None
        if celulas is None:
            if indice is not None:
                break
        elif indice is None:
            if coluna in celulas:
                indice = celulas.index(coluna)
        elif not set(linha) <= set("|-: "):
            linhas.append(celulas)
    return indice, linhas


def coluna_da_tabela(texto, coluna):
    indice, linhas = tabela(texto, coluna)
    return [x[indice] for x in linhas if len(x) > indice] if indice is not None else []


def cenarios_do_desenho():
    """As situações da tabela "Os cenários"; [] quando o desenho não veio com o repositório."""
    if not os.path.isfile(os.path.join(RAIZ, DESENHO)):
        return []
    depois = ler(DESENHO).split("\n## Os cenários\n", 1)
    return coluna_da_tabela(depois[1], "Situação") if len(depois) == 2 else []


def em_codigo(texto):
    """Os trechos de código: cada linha dos blocos cercados e cada trecho entre crases fora deles."""
    trechos, cercado = [], False
    for linha in texto.split("\n"):
        if linha.lstrip().startswith("```"):
            cercado = not cercado
        elif cercado:
            trechos.append(linha)
        else:
            trechos += re.findall(r"`([^`]+)`", linha)
    return trechos


def chamadas_erradas(texto, telas, opcoes):
    """(quantas chamadas de `prumo painel` o texto traz, o que nelas o comando não aceita)."""
    quantas, erros = 0, []
    for trecho in em_codigo(texto):
        achado = CHAMADA.search(trecho)
        if not achado:
            continue
        quantas += 1
        palavras = iter(achado.group(1).split())
        for palavra in palavras:
            palavra = palavra.strip("[]")
            if palavra.startswith("-"):
                opcao = palavra.split("=")[0]
                if opcao not in opcoes and opcao != "-h":
                    erros.append("opção que não existe: " + opcao)
                if palavra == "--plano":
                    next(palavras, None)
            elif re.fullmatch(r"[a-z][a-z-]*", palavra):
                if palavra != "tela" and palavra not in telas:
                    erros.append("tela que não existe: " + palavra)
            else:
                break
    return quantas, erros


def soltos(secao):
    """Os termos internos fora de código, de endereço de link e de parênteses."""
    prosa = re.sub(r"`[^`\n]*`", "", secao)
    prosa = re.sub(r"\([^()]*\)", "", re.sub(r"\]\([^)]*\)", "]", prosa))
    return sorted({m.group(1).lower() for m in TERMOS.finditer(prosa)})


def problemas(textos, telas, opcoes, cenarios):
    """O que a documentação deixa de dizer ou diz a mais; [] quando bate."""
    secao = secao_do_painel(textos[DOC])
    if not secao:
        return ["a seção do painel não foi achada em " + DOC]
    saida = []
    na_tabela = [c.strip("`") for c in coluna_da_tabela(secao, "Nome no comando")]
    saida += ["tela sem linha na tabela das telas: " + t for t in telas if t not in na_tabela]
    saida += ["a tabela das telas cita tela que não existe: " + t for t in na_tabela if t not in telas]
    ditas = {t.split()[0].split("=")[0] for t in em_codigo(secao) if t.startswith("-")}
    saida += ["opção sem explicação na seção: " + o for o in opcoes if o not in ditas]
    saida += ["a seção cita opção que não existe: " + o for o in sorted(ditas) if o not in opcoes and o != "-h"]
    situacoes = coluna_da_tabela(secao, "Situação")
    saida += ["cenário sem linha na seção: " + c for c in cenarios if c not in situacoes]
    saida += ["termo interno solto na seção: " + t for t in soltos(secao)]
    for rel in CITAM:
        quantas, erros = chamadas_erradas(textos[rel], telas, opcoes)
        saida += ["%s: %s" % (rel, e) for e in erros]
        if not quantas:
            saida.append(rel + " não cita o comando do painel")
    return saida


textos = {rel: ler(rel) for rel in CITAM}
telas, opcoes = terminal.TELAS, comando.OPCOES
cenarios = cenarios_do_desenho()
if os.path.isfile(os.path.join(RAIZ, DESENHO)):
    conferir("a tabela de cenários do desenho foi lida", len(cenarios) > 0)
else:
    print("aviso  o desenho não veio com o repositório: os cenários não são conferidos")

achados = problemas(textos, telas, opcoes, cenarios)
conferir("a documentação cobre toda tela, toda opção e todo cenário", not achados, achados)


# ---- as mutações, em memória ----

def com(rel, texto):
    return dict(textos, **{rel: texto})


def reprova(mudados, telas_=telas, opcoes_=opcoes):
    return bool(problemas(mudados, telas_, opcoes_, cenarios))


secao = secao_do_painel(textos[DOC])


def na_secao(nova):
    return com(DOC, textos[DOC].replace(secao, nova))


def sem_linha(marca):
    return na_secao("\n".join(x for x in secao.split("\n") if not (x.startswith("|") and marca in x)))


for tela in telas:
    conferir("mutação: a seção sem a tela %s reprova" % tela, reprova(sem_linha("| `%s` |" % tela)))
for opcao in opcoes:
    conferir("mutação: a seção sem a opção %s reprova" % opcao,
             reprova(na_secao(re.sub(re.escape(opcao) + r"(?![\w-])", "opção", secao))))
for cenario in cenarios:
    conferir("mutação: a seção sem o cenário «%s» reprova" % cenario, reprova(sem_linha("| %s |" % cenario)))
conferir("mutação: uma tela nova no código, sem documentação, reprova", reprova(textos, telas_=telas + ("nova",)))
conferir("mutação: uma opção nova no código, sem documentação, reprova", reprova(textos, opcoes_=opcoes + ("--nova",)))
conferir("mutação: a seção com opção inventada reprova", reprova(na_secao(secao + "\n`--ao-vivo`\n")))
for rel in CITAM:
    conferir("mutação: %s com opção inventada reprova" % rel,
             reprova(com(rel, textos[rel] + "\n`npx @bsdesenv/prumo@9.9.9 painel --ao-vivo`\n")))
    conferir("mutação: %s com tela inventada, num bloco de código, reprova" % rel,
             reprova(com(rel, textos[rel] + "\n```bash\nprumo painel servidor\n```\n")))
    conferir("mutação: %s com opção inventada pelo ./prumo reprova" % rel,
             reprova(com(rel, textos[rel] + "\n`./prumo painel --ao-vivo`\n")))
conferir("mutação: a seção com um termo interno solto reprova", reprova(na_secao(secao + "\nO gatilho redesenha.\n")))
conferir("o termo interno entre parênteses, como explicação, passa",
         not reprova(na_secao(secao + "\nO aviso (o gatilho) redesenha.\n")))
conferir("o ID depois do --plano não é lido como tela",
         chamadas_erradas("`prumo painel --plano catalogo --sem-rede`", telas, opcoes) == (1, []))

print("doc-painel: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
