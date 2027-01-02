"""O que é chave e como ela se mostra: uma lista só, para a varredura do envio e para a trava de commit.

Só a biblioteca padrão: este arquivo vai copiado ao lado de quem o usa.

  julgar(caminho, texto, novas=None, termos=()) -> [Achado(linha, tipo, mascarado, no_lugar)]
      texto é o arquivo inteiro; novas, os números das linhas que se cobram (None cobra todas).
  mascara(valor)  -> os 4 primeiros caracteres e ***

Linha de comando: segredos.py --commit lê o índice do git, só os arquivos do ambiente, e cobra as linhas que o HEAD
não tem. Um achado por linha; saída 0 sem achado, 1 com achado, 2 quando não conseguiu ler.
"""

import collections
import os
import re
import subprocess
import sys

Achado = collections.namedtuple("Achado", "linha tipo mascarado no_lugar")

# Os formatos conhecidos de segredo (AC-2312). O valor achado é o trecho que casa.
_FORMATOS = (
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("chave AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("token GitHub", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("token GitLab", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("chave Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}")),
)

# O começo é conhecido, e o tamanho é o que separa a chave de um nome parecido (npm_config_cache).
_FORMATOS_COM_TAMANHO = (
    ("chave Anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{16,}")),
    ("chave de API", re.compile(r"\bsk-(?!ant-)[A-Za-z0-9_\-]{20,}")),
    ("token npm", re.compile(r"\bnpm_[A-Za-z0-9]{36,}")),
)

_URL = re.compile(r"\b[A-Za-z][A-Za-z0-9+.\-]*://[^\s/:@]+:([^\s/@]+)@")

# Uma atribuição chave=valor (ou chave: valor), com a chave antes do separador e o valor depois.
_ATRIBUICAO = re.compile(r"([A-Za-z_][A-Za-z0-9_.\-]*)[\"']?[ \t]*[:=]{1,2}[ \t]*[\"']?([^\s\"'`,;]+)")

# A chave cujo nome termina no sufixo, com o valor de pelo menos o mínimo, é achada (sem distinguir maiúsculas).
_REGRAS_ATRIBUICAO = (
    (("password", "passwd", "senha", "pwd"), 8, "senha em atribuição"),
    (("token", "secret", "api_key", "apikey", "chave"), 16, "segredo em atribuição"),
)

# O valor de um cabeçalho ou de uma opção de comando. A barra invertida é a da aspa escapada num JSON.
_VALOR = r"([^\s\"'`,;\]]+)"
_CABECALHO = re.compile(r"(?:\bauthorization\\?[\"']?[ \t]*[:=][ \t]*\\?[\"']?(?:bearer|basic)[ \t]+"
                        r"|\bx-api-key\\?[\"']?[ \t]*[:=][ \t]*\\?[\"']?)" + _VALOR, re.I)
_OPCAO = r"(?<![\w\-])--(?:[A-Za-z0-9]+[-_])*(?:api[-_]?key|token|secret|password)\\?[\"']?"
# o valor fica num lookahead: em ["--token", "--api-key", "..."] a segunda opção não some como valor da primeira
_EM_OPCAO = re.compile(_OPCAO + r"(?:[ \t]*[=,][ \t]*|[ \t]+)\\?[\"']?(?=" + _VALOR + ")", re.I)
# o par em duas linhas: a opção fecha uma, e o valor abre a seguinte
_OPCAO_NO_FIM = re.compile(_OPCAO + r"\s*[,\\]?\s*$", re.I)
_VALOR_NA_LINHA = re.compile(r"\s*(?:-[ \t]+)?\\?[\"']?" + _VALOR + r"(?=\\?[\"']?\s*(?:$|[,\]\\}#]|--))")

# Referência aponta para a chave, e não é a chave. O ${VAR:-valor} sai antes, e o valor dele é julgado.
_COM_PADRAO = re.compile(r"\$\{[A-Za-z_]\w*:?[-=+]([^{}]*)\}")
_REFERENCIA = re.compile(r"\$\{(?:[A-Za-z_]\w*(?::?\?[^{}]*)?|(?:input|env|file):[^{}]*)\}"
                         r"|\{(?:env|file):[^{}]*\}"
                         r"|\$[A-Za-z_]\w*"
                         r"|process\.env\.[A-Za-z_]\w*"
                         r"|<[^<>:/@]*>")  # sem : / @, o endereço entre < > do markdown não some

# O que toda linha com achado tem, em minúsculas. Só a linha que passa aqui vai às expressões: quase nenhuma passa,
# e a leitura de um arquivo grande cai a uma fração.
_SINAL = re.compile("-----begin|akia|gh[pousr]_|github_pat_|glpat-|xox|aiza|://|password|passwd|senha|pwd|token|"
                    "secret|api_key|apikey|chave|sk-|npm_|authorization|api-key")

# Os arquivos dos quatro grupos (spec, planos, agente e instruções). Repete os GRUPOS_PADRAO de instalador/destinos.py,
# que o teste confere: no projeto não há o instalador.
AMBIENTE = ("spec", "docs/plans", ".claude", ".opencode", ".mcp.json", "opencode.json", "CLAUDE.md", "AGENTS.md")


class ErroLeitura(Exception):
    """O git não leu o que o --commit precisava."""


def mascara(valor):
    """Só os 4 primeiros caracteres saem; o resto some, e o tamanho também."""
    return valor[:4] + "***"


def legivel(nome):
    """O nome para imprimir, com o caractere de controle escapado."""
    return "".join(x if x.isprintable() else repr(x)[1:-1] for x in nome)


def _expandir(texto):
    """O ${VAR:-valor} vira o valor, também um dentro do outro."""
    trocas = 1
    while trocas:
        texto, trocas = _COM_PADRAO.subn(r"\1", texto)
    return texto


def _literal(valor):
    """O que se julga do valor, ou None quando ele é só referência. Com uma parte escrita junto dela, vale inteiro."""
    valor = _expandir(valor)
    resto, trocas = _REFERENCIA.subn("", valor)
    return None if trocas and not any(c.isalnum() for c in resto) else valor


def _de_cabecalho_ou_opcao(valor):
    """O valor que é chave num cabeçalho ou numa opção: 16 caracteres ou mais, com letra e número."""
    valor = _literal(valor)
    if not valor or len(valor) < 16 or valor.startswith("--"):
        return None
    return valor if any(c.isalpha() for c in valor) and any(c.isdigit() for c in valor) else None


def _somar(achados, tipo, valor):
    """O valor que uma regra anterior já achou na linha não conta de novo: o que se aceitou continua aceito."""
    if valor and not any(valor in v or v in valor for t, v in achados if t != "termo da lista"):
        achados.append((tipo, valor))


def achados_da_linha(texto, termos, prosa=False):
    """Os (tipo, valor) de uma linha: formatos conhecidos, atribuições, cabeçalhos, opções e os termos da lista.
    Na prosa, o valor só de letras de uma atribuição é palavra, e não senha."""
    baixo, achados = texto.lower(), []
    if _SINAL.search(baixo):
        achados = [(tipo, m.group(0)) for tipo, rx in _FORMATOS for m in rx.finditer(texto)]
        if "://" in texto:
            # a referência vira um marcador antes: o : de dentro dela partiria o usuário da senha no lugar errado
            for m in _URL.finditer(_REFERENCIA.sub("\0", _expandir(texto))):
                depois = m.group(1)  # o que vem depois do : é a senha; só referência passa
                if "\0" not in depois or any(c.isalnum() for c in depois):
                    achados.append(("URL com usuário e senha", m.group(0)))
        for m in _ATRIBUICAO.finditer(texto):
            chave, valor = m.group(1).lower(), m.group(2)
            if valor[0] in "-=+?" and texto.endswith("${", 0, m.start()):
                # a chave é o nome dentro do próprio ${VAR:-valor}; depois do :? vem a mensagem de erro
                valor = "" if valor[0] == "?" else re.sub(r"\}[^}]*$", "", valor[1:])
            valor = _literal(valor)
            if not valor or prosa and valor.strip(".,:;!?()[]{}<>*_~|\\\"'`-…").isalpha():
                continue
            for sufixos, minimo, tipo in _REGRAS_ATRIBUICAO:
                if chave.endswith(sufixos) and len(valor) >= minimo:
                    achados.append((tipo, valor))
        for tipo, rx in _FORMATOS_COM_TAMANHO:
            for m in rx.finditer(texto):
                _somar(achados, tipo, m.group(0))
        for rx, tipo in ((_CABECALHO, "chave em cabeçalho"), (_EM_OPCAO, "chave em opção")):
            for m in rx.finditer(texto):
                _somar(achados, tipo, _de_cabecalho_ou_opcao(m.group(1)))
    achados += [("termo da lista", t) for t in termos if t.lower() in baixo]
    return achados


def _no_lugar(nome):
    """A forma certa de apontar para a chave naquele arquivo; nome já em minúsculas."""
    arquivo = nome.rsplit("/", 1)[-1]
    if arquivo.startswith("opencode.json") or ".opencode/" in nome and ".json" in arquivo:
        return "{env:VAR}"
    if nome == "mensagem" or nome.endswith((".md", ".txt")):
        return "o nome da variável"
    return "${VAR}"


def julgar(caminho, texto, novas=None, termos=()):
    """Os achados das linhas cobradas. As outras são só o contexto: a opção numa linha e o valor na seguinte."""
    nome = caminho.rstrip('"').lower()  # o git cita o nome que tem acento, e a aspa fica no fim
    prosa, no_lugar = nome.endswith(".md"), _no_lugar(nome)
    linhas, achados = texto.split("\n"), []
    for n, linha in enumerate(linhas, 1):
        if novas is not None and n not in novas:
            continue
        da_linha = achados_da_linha(linha, termos, prosa)
        if n > 1 and "--" in linhas[n - 2] and _OPCAO_NO_FIM.search(linhas[n - 2]):
            m = _VALOR_NA_LINHA.match(linha)
            if m:
                _somar(da_linha, "chave em opção", _de_cabecalho_ou_opcao(m.group(1)))
        achados += [Achado(n, tipo, mascara(valor), no_lugar) for tipo, valor in da_linha]
    return achados


def do_ambiente(caminho):
    return any(caminho == c or caminho.startswith(c + "/") for c in AMBIENTE)


def _git(args, entrada=None):
    r = subprocess.run(["git"] + args, input=entrada, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise ErroLeitura("git %s: %s" % (args[0], r.stderr.decode("utf-8", "replace").strip()[:200]))
    return r.stdout


def _conteudos(shas):
    """{sha: texto} dos conteúdos, numa chamada só ao git."""
    if not shas:
        return {}
    saida = _git(["cat-file", "--batch"], "".join(s + "\n" for s in shas).encode("ascii"))
    conteudos, pos = {}, 0
    for sha in shas:
        fim = saida.index(b"\n", pos)
        cabecalho = saida[pos:fim].split()
        if len(cabecalho) != 3:
            raise ErroLeitura("o git não leu o conteúdo %s" % sha)
        tamanho = int(cabecalho[2])
        conteudos[sha] = saida[fim + 1:fim + 1 + tamanho].decode("utf-8", "replace")
        pos = fim + tamanho + 2
    return conteudos


def do_indice():
    """[(caminho, Achado)] das linhas que o índice tem e o HEAD não, nos arquivos do ambiente. Link, submódulo e
    binário não são lidos. O ambiente do processo fica: no commit -a, é o gancho que diz qual é o índice."""
    partes = _git(["diff", "--cached", "--raw", "-z", "--no-renames", "--no-abbrev"]).split(b"\0")
    mudados = []
    for meta, nome in zip(partes[::2], partes[1::2]):
        modo_velho, modo, velho, novo = meta.decode("ascii").lstrip(":").split()[:4]
        caminho = nome.decode("utf-8", "replace")
        if modo.startswith("100") and do_ambiente(caminho):
            mudados.append((caminho, velho if modo_velho.startswith("100") else None, novo))
    conteudos = _conteudos([sha for _, velho, novo in mudados for sha in (velho, novo) if sha])
    achados = []
    for caminho, velho, novo in mudados:
        texto = conteudos[novo]
        if "\0" in texto:
            continue
        antigas = set(conteudos[velho].split("\n")) if velho else set()
        novas = {n for n, linha in enumerate(texto.split("\n"), 1) if linha not in antigas}
        achados += [(caminho, achado) for achado in julgar(caminho, texto, novas)]
    return achados


def main(argv):
    if argv[1:] != ["--commit"]:
        print("uso: segredos.py --commit")
        return 2
    try:
        achados = do_indice()
        for caminho, a in achados:
            print("%s:%d %s %s (no lugar: %s)" % (legivel(caminho), a.linha, a.tipo, a.mascarado, a.no_lugar))
    except Exception as erro:  # o 1 é só de achado: qualquer falha sai 2, e quem chama avisa e segue
        print("não deu para procurar segredo neste commit (%s)" % erro, file=sys.stderr)
        return 2
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
