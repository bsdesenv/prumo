"""O estado do projeto e o produto, lidos da spec/ do projeto: a direção, as perguntas abertas, as regras, o glossário,
as suposições em aberto e as funcionalidades. O que o modelo deixou por preencher não conta: o `<...>` do modelo não
vira conteúdo.
"""
import os
import re

from . import contrato
from .plano import separar

LIMITE_ARQUIVO = 4 * 1024 * 1024
ESPERADOS = ("produto.md", "regras.md", "estado.md", "glossario.md")
# O marcador do modelo: `<...>`; uma frase entre `<>` ("<A pergunta, como pergunta>"); ou uma palavra só com maiúscula, se
# é tudo o que há depois do travessão ("R-002 — <Título>"). O que a pessoa escreveu fica: o que vem entre crases, o tipo
# (List<Pedido>), o componente no meio da frase (Usar <Button>) e a tag de HTML.
MARCADOR = re.compile(r"`?<\.\.\.>`?|(?<![\w`])<(?:[A-ZÀ-Ý][^<>\n`=]*|[a-zà-ÿ][^<>\n`=\"'/]*) [^<>\n`=]*>(?!`)"
                      r"|(?:^|[—:|])\s*<[A-ZÀ-Ý][^<>\s`]*>\s*$")
PERGUNTA = re.compile(r"(?ms)^### (Q-\d+)\s*[—:-]?\s*(.*?)\n(.*?)(?=^##|\Z)")
ABERTA = re.compile(r"\*\*Status:\*\*\s*aberta\s*\.?\s*$", re.M)
REGRA = re.compile(r"(?ms)^## (R-\d+)\s*[—:-]?\s*(.*?)\n(.*?)(?=^## |\Z)")
POR_QUE = re.compile(r"\*\*Por quê:?\*\*:?\s*(.*?)(?=\n\n|\Z)", re.S)
# O `> status:` de cada feature, nas palavras do modelo, e o estado que o painel mostra, nas palavras do contrato.
ESTADO_FEATURE = {"rascunho": "rascunho", "pronta": "aprovado", "em-implementacao": "em execução",
                  "implementada": "concluído"}


def ler(lugar):
    """O pedaço `produto` do Retrato e a lista de limites. Não lança: o que não deu para ler vai a limites."""
    limites = []
    produto = contrato.vazio()["produto"]
    pasta = os.path.join(lugar.principal, "spec")
    if not os.path.isdir(pasta):
        limites.append({"onde": "spec", "texto": "não há pasta spec neste projeto"})
        return produto, limites
    for nome in ESPERADOS:
        if not os.path.isfile(os.path.join(pasta, nome)):
            limites.append({"onde": "spec/" + nome, "texto": "o arquivo não existe"})
    try:
        nomes = sorted(n for n in os.listdir(pasta) if n.endswith(".md"))
    except OSError:
        limites.append({"onde": "spec", "texto": "não deu para listar os arquivos"})
        nomes = []
    textos = {}
    for nome in nomes:
        md = _arquivo(lugar, "spec/" + nome, limites)
        if md is not None:
            textos[nome] = md
            produto["documentos"].append(_documento(nome, md))
    if "estado.md" in textos:
        md = textos["estado.md"]
        produto["estado"].update(
            arquivo="spec/estado.md", direcao=_texto(_secao(md, "Direção atual")), perguntas=_perguntas(md),
            restricoes=_texto(_secao(md, "Restrições de processo")),
            suposicoes=_suposicoes(_secao(md, "Suposições em aberto")))
    if "regras.md" in textos:
        produto["regras"] = _regras(textos["regras.md"])
    if "glossario.md" in textos:
        produto["glossario"] = _glossario(textos["glossario.md"])
    mudancas = _mudancas(lugar, [d["arquivo"] for d in produto["documentos"]])
    for d in produto["documentos"]:
        d["mudouEm"], d["mudouPor"] = mudancas.get(d["arquivo"], ("", ""))
    produto["funcionalidades"] = _funcionalidades(lugar, limites)
    return produto, limites


def _arquivo(lugar, rel, limites):
    """O texto de um arquivo da spec, ou None; o motivo de não ler vai a limites, sem o caminho desta máquina."""
    caminho = os.path.join(lugar.principal, rel)
    if not os.path.isfile(caminho):
        return None
    try:
        real = os.path.realpath(caminho)
        if not real.startswith(os.path.realpath(lugar.principal) + os.sep):
            limites.append({"onde": rel, "texto": "o arquivo fica fora da pasta do projeto, e não é lido"})
            return None
        if os.path.getsize(real) > LIMITE_ARQUIVO:
            limites.append({"onde": rel, "texto": "o arquivo é grande demais para ler"})
            return None
        with open(real, "rb") as f:
            dado = f.read()
    except OSError:
        limites.append({"onde": rel, "texto": "não deu para abrir o arquivo"})
        return None
    if b"\0" in dado:
        limites.append({"onde": rel, "texto": "o arquivo não é texto"})
        return None
    return dado.decode("utf-8", "replace")


def _documento(nome, md):
    achado = re.search(r"(?m)^# (.+)$", md)
    titulo = achado.group(1).strip() if achado else ""
    if not titulo or MARCADOR.search(titulo):
        titulo = nome[:-3]
    return {"id": nome[:-3], "titulo": titulo, "arquivo": "spec/" + nome, "md": md}


def _mudancas(lugar, arquivos):
    """{arquivo: (quando mudou, quem)}, do último commit de cada um, numa chamada só ao git. O que só existe neste
    computador leva a hora do arquivo, sem nome; se o git não responde, ou não se sabe onde a spec está, nada."""
    if not lugar.onde["spec"]:
        return {}
    repo = lugar.repo_de("spec")
    historico = repo.rodar("log", "--name-only", "--format=%x01%at%x09%an", "--", "spec") if repo else ""
    if historico is None:
        return {}
    mudancas = {}
    for commit in historico.split("\x01")[1:]:
        cabeca, *nomes = commit.split("\n")
        segundos, _, quem = cabeca.partition("\t")
        for nome in nomes:
            mudancas.setdefault(nome, (contrato.hora(int(segundos)), quem))
    for arquivo in arquivos:
        if arquivo not in mudancas:
            mudancas[arquivo] = (contrato.hora(os.path.getmtime(os.path.join(lugar.principal, arquivo))), "")
    return mudancas


def _funcionalidades(lugar, limites):
    """As funcionalidades de spec/features, lidas aqui do cabeçalho e do Contexto de cada arquivo. O modelo cru não é
    funcionalidade: o título dele é só marcador."""
    pasta = os.path.join(lugar.principal, "spec", "features")
    if not os.path.isdir(pasta):
        return []
    try:
        nomes = sorted(n for n in os.listdir(pasta) if n.endswith(".md") and n != "README.md")
    except OSError:
        limites.append({"onde": "spec/features", "texto": "não deu para listar os arquivos"})
        return []
    funcionalidades = []
    for nome in nomes:
        md = _arquivo(lugar, "spec/features/" + nome, limites)
        funcionalidade = _funcionalidade(nome, md) if md is not None else None
        if funcionalidade is None:
            continue
        if not funcionalidade["estado"]:
            limites.append({"onde": funcionalidade["arquivo"], "texto": "o status não está entre os quatro valores"})
        funcionalidades.append(funcionalidade)
    return funcionalidades


def _funcionalidade(nome, md):
    achado = re.search(r"(?m)^# (.+)$", md)
    titulo = re.sub(r"^Feature:\s*", "", achado.group(1).strip()) if achado else ""
    if MARCADOR.search(titulo):
        return None
    status = re.search(r"(?m)^> status:[ \t]*(\S+)", md)
    return {"id": nome[:-3], "titulo": titulo or nome[:-3],
            "estado": ESTADO_FEATURE.get(status.group(1) if status else "", ""),
            "resumo": _texto(_secao(md, "Contexto").strip().split("\n\n")[0]),
            "arquivo": "spec/features/" + nome}


def _perguntas(md):
    perguntas = []
    for m in PERGUNTA.finditer(md):
        titulo = m.group(2).strip()
        if not titulo or MARCADOR.search(titulo) or not ABERTA.search(m.group(3)):
            continue
        perguntas.append({"id": m.group(1), "texto": titulo, "desde": "", "aberta": True})
    return perguntas


def _regras(md):
    regras = []
    for m in REGRA.finditer(md):
        titulo = m.group(2).strip()
        if not titulo or MARCADOR.search(titulo):
            continue
        corpo = re.sub(r"\n---\s*$", "", m.group(3).strip())
        corpo = "\n".join(linha for linha in corpo.split("\n") if not MARCADOR.search(linha)).strip()
        por_que = POR_QUE.search(corpo)
        regras.append({"id": m.group(1), "titulo": titulo, "porque": por_que.group(1).strip() if por_que else "",
                       "md": corpo})
    return regras


def _glossario(md):
    return [{"termo": c[0], "significado": c[1]} for c in _linhas(md) if len(c) >= 2 and c[0] and c[1]]


def _suposicoes(md):
    return [{"id": c[0], "texto": c[1]} for c in _linhas(md) if len(c) >= 4 and c[0] and c[1] and c[2] == "aberta"]


def _texto(md):
    return " ".join(" · ".join(x for x in c if x) for c in _linhas(md))


def _secao(md, inicio):
    return next((s["md"] for s in separar(md) if s["titulo"].startswith(inicio)), "")


def _linhas(md):
    """Cada linha que conta, em células: o texto corrido sai numa célula só. Saem o cabeçalho e o separador de
    tabela, a citação (`>`, que o modelo usa para dar instrução) e a linha com marcador por preencher."""
    linhas, em_tabela = [], False
    for bruta in md.split("\n"):
        linha = bruta.strip()
        if linha.startswith("|"):
            if not em_tabela:
                em_tabela = True
                continue
            if re.fullmatch(r"\|?[\s:|-]*-[\s:|-]*\|?", linha):
                continue
            celulas = [_celula(c) for c in linha.strip("|").split("|")]
            if any(celulas):
                linhas.append(celulas)
            continue
        em_tabela = False
        if linha and linha != "---" and not linha.startswith(">") and not MARCADOR.search(linha):
            linhas.append([linha])
    return linhas


def _celula(texto):
    texto = texto.strip()
    return "" if MARCADOR.search(texto) else texto
