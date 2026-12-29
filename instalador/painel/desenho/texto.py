"""O texto que sai do painel: limpo, escapado para XML e HTML, e Markdown inerte para o texto dos outros.

Todo texto de fora passa por limpo() antes de sair. Só a biblioteca padrão.
"""
import html
import re
from urllib.parse import quote

# Controle, o que inverte a leitura e o que o XML 1.0 não aceita: nada disso sai.
CONTROLE = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff\ufffe\uffff]")
ESQUEMA = re.compile(r"([a-z][a-z0-9+.\-]*):")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)$")
PARTE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\(https?://[^)\s]+\))")


def limpo(valor):
    """Texto de uma linha, sem controle, sem o que inverte a leitura e sem o que o XML proíbe."""
    t = "" if valor is None else str(valor).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", CONTROLE.sub("", t)).strip()


def escapa(valor):
    """Texto para dentro de XML ou HTML, em conteúdo ou em valor de atributo, com aspas simples e duplas."""
    return limpo(valor).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def endereco(valor):
    """O endereço de um link ou de uma imagem, pronto para o atributo: relativo, ou http e https. Qualquer outro,
    mesmo que se disfarce com maiúscula, espaço, controle ou entidade, vira "", e o texto fica texto. O espaço no
    nome de um arquivo continua lá, como %20."""
    cru = CONTROLE.sub("", html.unescape(str(valor or ""))).strip()
    junto = re.sub(r"\s+", "", cru)
    esquema = ESQUEMA.match(junto.lower())
    if esquema and esquema.group(1) not in ("http", "https"):
        return ""
    if not junto or junto.startswith("//"):
        return ""
    return escapa(quote(cru, safe=":/?=&%#.-_~"))


def m(t):
    """Texto alheio em Markdown inofensivo: sem menção, referência, link, HTML nem fórmula."""
    t = limpo(t)
    t = re.sub(r"([@#])(?=\w)", "\\1\u2060", t)
    t = re.sub(r"(?i)(www)\.", "\\1\u2060.", t).replace("://", ":\u2060//")
    t = re.sub(r":(?=[A-Za-z0-9_+-]+:)", ":\u2060", t)
    t = re.sub(r"[&<>\"'`*_\[\]|~\\]", lambda c: "&#%d;" % ord(c.group()), t)
    return t.replace("$", "<span>&#36;</span>")


def codigo(t):
    return "<code>%s</code>" % m(t)


def cerca(t):
    """Bloco de código com cerca maior que a maior sequência de crases do texto."""
    t = limpo(t)
    n = max([len(c) for c in re.findall(r"`+", t)] + [2]) + 1
    return "%stext\n%s\n%s" % ("`" * n, t, "`" * n)


def em_linha(t):
    sai = []
    for parte in PARTE.split(t):
        link = LINK.match(parte)
        ligado = endereco(link.group(2)) if link else ""
        if ligado:
            sai.append('<a href="%s">%s</a>' % (ligado, m(link.group(1))))
        elif len(parte) > 2 and parte[0] == parte[-1] == "`":
            sai.append(codigo(parte[1:-1]))
        elif parte.startswith("**") and parte.endswith("**") and len(parte) > 4:
            sai.append("<strong>%s</strong>" % m(parte[2:-2]))
        else:
            antes = " " if parte[:1].isspace() else ""
            depois = " " if parte[-1:].isspace() and parte.strip() else ""
            sai.append(antes + m(parte) + depois)
    return "".join(sai)


def markdown_seguro(texto):
    sai, linhas, i = [], str(texto or "").replace("\r", "").split("\n"), 0
    while i < len(linhas):
        l = linhas[i].strip()
        partes = l.split(None, 1) + [""]
        if l.startswith("```"):
            bloco = []
            i += 1
            while i < len(linhas) and not linhas[i].strip().startswith("```"):
                bloco.append(CONTROLE.sub("", linhas[i].expandtabs(4)))
                i += 1
            n = max([len(c) for b in bloco for c in re.findall(r"`+", b)] + [2]) + 1
            sai += ["`" * n] + bloco + ["`" * n]
        elif re.match(r"#{1,6}\s", l):
            sai += ["", "#" * min(6, len(partes[0]) + 1) + " " + em_linha(partes[1]), ""]
        elif re.match(r"([-*]|\d+\.)\s", l):
            sai.append(("- " if partes[0] in "-*" else partes[0] + " ") + em_linha(partes[1]))
        elif l.startswith("|"):
            celulas = l.strip("|").split("|")
            if all(re.match(r"^\s*:?-+:?\s*$", c) for c in celulas):
                sai.append("|" + "---|" * len(celulas))
            else:
                sai.append("| " + " | ".join(em_linha(c.strip()) for c in celulas) + " |")
        elif l.startswith(">"):
            sai.append("> " + em_linha(l[1:].strip()))
        else:
            sai.append(em_linha(l) if l else "")
        i += 1
    return "\n".join(sai)


def celula(valor):
    """Uma célula de tabela: sem quebra de linha e sem barra que a fecha. O texto já vem em Markdown seguro (m ou codigo)."""
    return limpo(valor).replace("|", "&#124;")


def tabela(cabecalho, linhas, vazio="Nada aqui ainda."):
    if not linhas:
        return vazio + "\n"
    return "\n".join(["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
                     + ["| " + " | ".join(celula(c) for c in l) + " |" for l in linhas]) + "\n"


def dobra(resumo, corpo):
    return "<details>\n<summary>%s</summary>\n\n%s\n</details>\n" % (m(resumo), corpo)


def centro(partes):
    return '<p>\n' + "\n".join(partes) + "\n</p>\n" if partes else ""


def img(d, href="", base=""):
    """A imagem de um Desenho (nome, alt e largura), com link só se o endereço for seguro."""
    t = '<img src="%simg/%s" width="%d" alt="%s">' % (escapa(base), escapa(d.nome), d.largura, escapa(d.alt))
    ligado = endereco(href) if href else ""
    return '<a href="%s">%s</a>' % (ligado, t) if ligado else t
