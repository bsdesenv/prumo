"""A lista de guarda do projeto, `.claude/guarda.json`: onde mora, ler, conferir, somar e avisar.

O formato de uma regra é o do regras.py, o mesmo das do kit; o arquivo é um objeto com `leia`, `assuntos` (a resposta de cada
um) e `regras`. A lista é a que está ao lado da pasta `hooks` desta guarda, e nunca vem de variável de ambiente. A que não
existe não é falha: valem as do kit. A que não se lê barra todo comando, menos o `--conferir` sozinho na linha, e quem a
conserta é a pessoa. O assistente só soma: nada que já está nela muda por aqui.

- julga(comando, pasta): o destrutivo, com as regras do kit e as do projeto.
- conferir(), somar(), aviso(): os três modos do guarda.py; cada um devolve o código de saída.
"""
import json
import os
import re
import sys

import dados
import destrutivo
import regras as formato

GUARDA = os.path.join(os.path.dirname(os.path.realpath(__file__)), "guarda.py")
CLAUDE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJETO = os.path.dirname(CLAUDE)
NOME = os.path.basename(CLAUDE) + "/guarda.json"           # como a lista aparece nas mensagens e no git
LISTA = os.path.join(CLAUDE, "guarda.json")
RASCUNHO = os.path.join(CLAUDE, "guarda.novas.json")
NOME_RASCUNHO = os.path.basename(CLAUDE) + "/guarda.novas.json"
SEM_RESPOSTA = "__O_QUE_O_PROJETO_USA__"
ASSUNTOS = {
    "banco": "o banco, a fila, o cache, a busca, e os comandos do framework que mexem nos dados",
    "conteiner": "o que sobe, para ou apaga contêiner, imagem, volume e rede",
    "nuvem": "a linha de comando do provedor de nuvem, da orquestração e da infraestrutura",
    "publicacao": "o que publica pacote, sobe versão ou põe no ar",
    "atalhos": "os scripts e as tarefas do próprio projeto que fazem algum dos outros, como um `db:reset`",
}
MODO = "python3 .claude/hooks/guarda/guarda.py"
SO_CONFERIR = re.compile(r"python3(?:[ \t]+-[IB]+)*[ \t]+([\w./-]*guarda\.py)[ \t]+--conferir")
FORMATO = """Formato de .claude/guarda.novas.json (o `estoquectl` é inventado: troque pelo que o projeto usa):
{"assuntos": {"banco": "estoquectl, o banco deste projeto", "nuvem": "não usa"},
 "regras": [{"id": "estoquectl-zera", "programa": ["estoquectl"], "subcomando": ["zerar"],
             "motivo": "apaga todos os dados do banco", "em_vez": "estoquectl exportar, e peça à pessoa",
             "barra": ["estoquectl zerar", "sudo estoquectl zerar --tudo"], "passa": ["estoquectl listar"]}]}
Campos da regra: id, motivo, barra e passa (exemplos; o que passa usa o mesmo programa) e, quando precisa, em_vez,
programa, subcomando, opcoes (um grupo por lista), argumentos, texto (regex, para SQL e código), para_o_shell, exceto.
Maiúscula conta no subcomando: quem usa `flushall` e `FLUSHALL` lista os dois.
Programa que só apaga, como o `dropdb`: `"argumentos": ["[!-]*"]` barra com um nome, e o `dropdb --help` fica no passa.
Depois: 1. escreva .claude/guarda.novas.json  2. rode `%s --somar`""" % MODO


class ErroLista(Exception):
    """A lista, ou o rascunho, não se lê. A mensagem diz o arquivo, a linha e o porquê."""


def _linhas(texto):
    """A linha em que começa cada item de `regras`, pela posição que o json devolve: a regra sem `id` e a de `id` repetido
    também se acham. O texto já passou pelo json.loads e é um objeto."""
    dec, pula = json.JSONDecoder(), re.compile(r"[\s,:]*").match
    i, linhas = pula(texto, texto.index("{") + 1).end(), []
    while texto[i] != "}":
        chave, i = dec.raw_decode(texto, i)
        i = pula(texto, i).end()
        if chave == "regras" and texto[i] == "[":
            linhas, j = [], pula(texto, i + 1).end()
            while texto[j] != "]":
                linhas.append(texto.count("\n", 0, j) + 1)
                j = pula(texto, dec.raw_decode(texto, j)[1]).end()
        i = pula(texto, dec.raw_decode(texto, i)[1]).end()
    return linhas


def _abrir(arquivo, nome):
    """(o objeto, o texto) de um arquivo JSON no formato da lista. Levanta ErroLista."""
    try:
        with open(arquivo, encoding="utf-8") as f:
            texto = f.read().lstrip("\ufeff")
    except (OSError, ValueError) as e:
        raise ErroLista("%s: não lê (%s)" % (nome, e))
    marca = re.search(r"^(<{7}|>{7})", texto, re.M)
    if marca:
        raise ErroLista("%s, linha %d: marcas de junção do git" % (nome, texto.count("\n", 0, marca.start()) + 1))
    try:
        lido = json.loads(texto)
    except ValueError as e:
        raise ErroLista("%s, linha %d: JSON quebrado (%s)" % (nome, getattr(e, "lineno", 1), getattr(e, "msg", e)))
    if not isinstance(lido, dict) or not isinstance(lido.get("regras", []), list) \
            or not isinstance(lido.get("assuntos", {}), dict):
        raise ErroLista("%s, linha 1: deve ser um objeto com `assuntos` (objeto) e `regras` (lista)" % nome)
    return lido, texto


def ler():
    """(a lista como está no arquivo, as regras prontas para julgar), ou (None, []) se ela não existe. Levanta ErroLista."""
    if not os.path.lexists(LISTA):
        return None, []
    lida, texto = _abrir(LISTA, NOME)
    if "regras" not in lida:
        raise ErroLista("%s, linha 1: falta a chave `regras`" % NOME)
    try:
        prontas = [dict(formato.validar(regra, "%s, linha %d" % (NOME, linha)), lista="projeto")
                   for regra, linha in zip(lida["regras"], _linhas(texto))]
    except formato.ErroRegra as e:
        raise ErroLista(str(e))
    return lida, prontas


def julga(comando, pasta, programas=None):
    """O destrutivo.julga com as duas listas. Com a do projeto ilegível, barra tudo menos o --conferir sozinho na linha."""
    try:
        do_projeto = ler()[1]
    except ErroLista as erro:
        confere = SO_CONFERIR.fullmatch(comando.strip())
        if confere and os.path.realpath(os.path.join(pasta, confere.group(1))) == GUARDA:
            return None
        motivo = destrutivo.Motivo("a lista de guarda do projeto não se lê, e todo comando fica barrado: %s" % erro)
        motivo.em_vez = "a pessoa conserta o arquivo no editor; `%s --conferir` diz o que há" % MODO
        return motivo
    return destrutivo.julga(comando, pasta, destrutivo.carregar() + do_projeto, programas)


def _barra(comando, tabela, programas):
    """O Motivo da tabela para o exemplo de uma regra: ele só é lido, nunca roda."""
    return destrutivo.julga(comando, PROJETO, tabela, programas)


def _erros_das_regras(novas, antigas, programas):
    """Os erros das regras `novas` (prontas para julgar) ao lado das `antigas`, todos de uma vez: o exemplo que devia barrar
    e não barra pela própria regra, e o que devia passar e é barrado, por ela ou por outra."""
    erros, tabela = [], antigas + novas
    for r in novas:
        erros += ["regra %s: o exemplo devia barrar e não barra por ela: %s" % (r["id"], c)
                  for c in r["barra"] if not _barra(c, [r], programas)]
    for r in tabela:
        for c in r["passa"]:
            motivo = _barra(c, tabela if r in novas else novas, programas)
            if motivo:
                erros.append("o exemplo que a regra %s deixa passar é barrado: %s: %s" % (r["id"], c, motivo))
    return erros


def _respondido(lida, assunto):
    valor = ((lida or {}).get("assuntos") or {}).get(assunto)
    return isinstance(valor, str) and bool(valor.strip()) and SEM_RESPOSTA not in valor


def conferir():
    """Um assunto por linha, os problemas, os exemplos rodados e, faltando resposta, como responder. Sai 1 se falta algo."""
    try:
        lida, do_projeto = ler()
    except ErroLista as erro:
        print("problema: %s\nTodo comando do terminal fica barrado até a pessoa consertar o arquivo no editor." % erro)
        return 1
    print("lista de guarda do projeto: %s" % (NOME if lida else NOME + " não existe: valem só as regras do kit"))
    for assunto in ASSUNTOS:
        print("  %s: %s" % (assunto, lida["assuntos"][assunto] if _respondido(lida, assunto) else "falta responder"))
    do_kit, programas = destrutivo.carregar(), dados.carregar()[0]
    ids = {r["id"] for r in do_kit}
    erros = ["regra %s: o id é de uma regra do kit" % r["id"] for r in do_projeto if r["id"] in ids]
    erros += _erros_das_regras(do_projeto, do_kit, programas)
    for erro in erros:
        print("problema: %s" % erro)
    print("exemplos rodados: %d das %d regra(s) do projeto e %d do kit, %d problema(s)" % (
        sum(len(r["barra"]) + len(r["passa"]) for r in do_projeto), len(do_projeto),
        sum(len(r["passa"]) for r in do_kit), len(erros)))
    faltam = [a for a in ASSUNTOS if not _respondido(lida, a)]
    if faltam:
        print("\nO que procurar no projeto, e responder com o que ele usa, ou \"não usa\":")
        for assunto in faltam:
            print("  %s: %s" % (assunto, ASSUNTOS[assunto]))
        print("Cada comando que apaga ou desfaz sem volta vira uma regra.\n\n" + FORMATO)
    return 1 if faltam or erros else 0


def _somado():
    """(a lista nova, os erros) do rascunho sobre a lista. Levanta ErroLista se um dos dois não se lê."""
    lida, do_projeto = ler()
    if not os.path.lexists(RASCUNHO):
        raise ErroLista("não há %s: o `%s --conferir` mostra o formato" % (NOME_RASCUNHO, MODO))
    rascunho, texto = _abrir(RASCUNHO, NOME_RASCUNHO)
    nova = dict(lida or {"assuntos": dict.fromkeys(ASSUNTOS, SEM_RESPOSTA), "regras": []})
    assuntos, regras = dict(nova.get("assuntos", {})), list(nova["regras"])
    erros = ["o rascunho tem a chave %s, que não existe" % c for c in sorted(set(rascunho) - {"assuntos", "regras"})]
    if not rascunho.get("assuntos") and not rascunho.get("regras"):
        erros.append("o rascunho não traz resposta nem regra")
    for assunto, valor in rascunho.get("assuntos", {}).items():
        if assunto not in ASSUNTOS:
            erros.append("o assunto %s não existe: são %s" % (assunto, ", ".join(ASSUNTOS)))
        elif not _respondido({"assuntos": {assunto: valor}}, assunto):
            erros.append("o assunto %s pede um texto: o que o projeto usa, ou \"não usa\"" % assunto)
        elif _respondido(lida, assunto) and assuntos[assunto] != valor:
            erros.append("o assunto %s já tem outra resposta: quem muda é a pessoa" % assunto)
        else:
            assuntos[assunto] = valor
    do_kit, prontas = destrutivo.carregar(), []
    ids_do_kit = {r["id"] for r in do_kit}
    for crua, linha in zip(rascunho.get("regras", []), _linhas(texto)):
        try:
            pronta = dict(formato.validar(crua, "%s, linha %d" % (NOME_RASCUNHO, linha)), lista="projeto")
        except formato.ErroRegra as e:
            erros.append(str(e))
            continue
        iguais = [r for r in regras if r["id"] == crua["id"]]
        if crua["id"] in ids_do_kit:
            erros.append("regra %s: o id é de uma regra do kit" % crua["id"])
        elif iguais and crua not in iguais:
            erros.append("regra %s: já existe com outro conteúdo, e quem muda regra é a pessoa" % crua["id"])
        elif not iguais:
            regras.append(crua)
            prontas.append(pronta)
    erros += _erros_das_regras(prontas, do_kit + do_projeto, dados.carregar()[0])
    nova.update(assuntos=assuntos, regras=sorted(regras, key=lambda r: r["id"]))
    return nova, erros


def _gravar(lista):
    """Grava de uma vez, por arquivo temporário e troca: o link no lugar da lista é trocado, e o alvo dele não muda."""
    temporario = "%s.%d.tmp" % (LISTA, os.getpid())
    try:
        with open(temporario, "x", encoding="utf-8") as f:
            f.write(json.dumps(lista, indent=1, ensure_ascii=False) + "\n")
        os.replace(temporario, LISTA)
    finally:
        if os.path.lexists(temporario):
            os.remove(temporario)


def somar():
    """Põe na lista o que o rascunho traz, tudo ou nada, e tira o rascunho. Recusado, diz todos os erros e sai 1."""
    try:
        nova, erros = _somado()
    except ErroLista as erro:
        erros = [str(erro)]
    if erros:
        sys.stderr.write("".join("problema: %s\n" % e for e in erros) + "nada entrou na lista\n")
        return 1
    _gravar(nova)
    os.remove(RASCUNHO)
    print("somado em %s: a lista tem %d regra(s). Confira com `%s --conferir`." % (NOME, len(nova["regras"]), MODO))
    return 0


def _git(*args):
    """A saída do git na pasta do projeto, ou "" quando ele não responde."""
    import subprocess                   # só o --aviso chama o git, e importá-lo pesa em todo julgamento
    try:
        r = subprocess.run(["git", *args], cwd=PROJETO, capture_output=True, encoding="utf-8", timeout=5)
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _ids_do_commit():
    """Os `id` da lista no último commit: o do ambiente à parte, se o projeto tem um e a lista está nele, ou o do código."""
    ambiente = _git("config", "--local", "--get", "prumo.ambiente")
    for onde in ([["--git-dir", ambiente, "--work-tree", PROJETO]] if ambiente else []) + [[]]:
        texto = _git(*onde, "show", "HEAD:./" + NOME)
        if texto:
            try:
                return {str(r["id"]) for r in json.loads(texto.lstrip("\ufeff"))["regras"]}
            except (ValueError, KeyError, TypeError):
                return set()
    return set()


def aviso():
    """Uma linha por problema, e nada quando está tudo certo. Sai 0: quem avisa a pessoa é o gancho do fim da resposta."""
    try:
        lida, do_projeto = ler()
    except ErroLista as erro:
        print("a lista de guarda não se lê, e o terminal fica barrado até a pessoa consertar: %s" % erro)
        return 0
    if lida is None:
        print("a lista de guarda não existe (%s): valem só as regras do kit" % NOME)
    perdidas = sorted(_ids_do_commit() - {r["id"] for r in do_projeto})
    if perdidas:
        print("a lista de guarda perdeu regra em relação ao último commit: %s" % ", ".join(perdidas))
    return 0
