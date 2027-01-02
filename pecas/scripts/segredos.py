"""O que é chave e como ela se mostra: uma lista só, para a varredura do envio e para a trava de commit.

Só a biblioteca padrão: este arquivo vai copiado ao lado de quem o usa.

  julgar(caminho, texto, novas=None, termos=()) -> [Achado(linha, tipo, mascarado, no_lugar)]
      texto é o arquivo inteiro; novas, os números das linhas que se cobram (None cobra todas).
  mascara(valor)  -> os 4 primeiros caracteres e ***

Linha de comando: segredos.py --commit lê o índice do git, só os arquivos do ambiente, e cobra as linhas que o HEAD
não tem (num merge, as que nenhum lado tem). Um achado por linha; saída 0 sem achado, 1 com achado, 2 quando não
conseguiu ler. segredos.py --motivo julga o SEGREDO_OK contra os achados: saída 0 quando ele serve, 1 com o porquê da
recusa, 2 quando não conseguiu ler.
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

# Cada expressão começa uma vez por corrida de caracteres, e não em cada posição dela: numa linha enorme sem quebra,
# tentar de cada posição custa o quadrado do tamanho.
_URL = re.compile(r"(?<![A-Za-z0-9+.\-])[A-Za-z0-9+.\-]+://[^\s/:@]+:([^\s/@]+)@")
_LETRA_DO_ESQUEMA = re.compile(r"\b[A-Za-z]")  # onde o esquema começa de fato, dentro da corrida

# Uma atribuição chave=valor (ou chave: valor), com a chave antes do separador e o valor depois.
_ATRIBUICAO = re.compile(r"(?<![A-Za-z0-9_.\-])[0-9.\-]*([A-Za-z_][A-Za-z0-9_.\-]*)"
                         r"[\"']?[ \t]*[:=]{1,2}[ \t]*[\"']?([^\s\"'`,;]+)")

# A chave cujo nome termina no sufixo, com o valor de pelo menos o mínimo, é achada (sem distinguir maiúsculas).
_REGRAS_ATRIBUICAO = (
    (("password", "passwd", "senha", "pwd"), 8, "senha em atribuição"),
    (("token", "secret", "api_key", "apikey", "chave"), 16, "segredo em atribuição"),
)

# O valor de um cabeçalho ou de uma opção de comando. A barra invertida é a da aspa escapada num JSON.
_VALOR = r"([^\s\"'`,;\]]+)"
_CABECALHO = re.compile(r"(?:\bauthorization\\?[\"']?[ \t]*[:=][ \t]*\\?[\"']?(?:bearer|basic)[ \t]+"
                        r"|\bx-api-key\\?[\"']?[ \t]*[:=][ \t]*\\?[\"']?)" + _VALOR, re.I)
# O api-key sem o x-. Depois de -, ? ou & é opção, x-api-key ou parâmetro de endereço, que já têm regra e tipo.
_API_KEY = re.compile(r"(?<![\w\-?&])api-key\\?[\"']?[ \t]*[:=][ \t]*\\?[\"']?" + _VALOR, re.I)
# A chave no parâmetro de um endereço, que a atribuição não vê: o https: consome o resto da linha.
# O nome casa pelo fim, como na atribuição: exaApiKey, client_secret e auth_token acham, e token_type não.
_EM_ENDERECO = re.compile(r"[?&][\w.\-]*(?:password|passwd|senha|pwd|token|secret|api[-_]?key|chave)="
                          r"([^&#\s\"'`]+)", re.I)
_OPCAO = r"(?<![\w\-])--(?:[A-Za-z0-9]+[-_])*(?:api[-_]?key|token|secret|password)\\?[\"']?"
# o valor não é consumido: em ["--token", "--api-key", "..."] a segunda opção não some como valor da primeira
_EM_OPCAO = re.compile(_OPCAO + r"(?:[ \t]*[=,][ \t]*|[ \t]+)\\?[\"']?(?=[^\s\"'`,;\]])", re.I)
_VALOR_AQUI = re.compile(_VALOR)
# o par em duas linhas: a opção fecha uma, e o valor abre a seguinte
_OPCAO_NO_FIM = re.compile(_OPCAO + r"\s*(?:[,\\]\s*)?$", re.I)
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


def _da_atribuicao(texto, m, prosa):
    """Os (tipo, valor) de uma atribuição casada em texto."""
    chave, valor = m.group(1).lower(), m.group(2)
    if valor[0] in "-=+?" and texto.endswith("${", 0, m.start(1)):
        # a chave é o nome dentro do próprio ${VAR:-valor}; depois do :? vem a mensagem de erro
        valor = "" if valor[0] == "?" else re.sub(r"\}[^}]*$", "", valor[1:])
    valor = _literal(valor)
    if not valor or prosa and valor.strip(".,:;!?()[]{}<>*_~|\\\"'`-…").isalpha():
        return []
    return [(tipo, valor) for sufixos, minimo, tipo in _REGRAS_ATRIBUICAO
            if chave.endswith(sufixos) and len(valor) >= minimo]


def achados_da_linha(texto, termos, prosa=False):
    """Os (tipo, valor) de uma linha: formatos conhecidos, atribuições, cabeçalhos, opções e os termos da lista.
    Na prosa, o valor só de letras de uma atribuição é palavra, e não senha."""
    baixo, achados = texto.lower(), []
    if _SINAL.search(baixo):
        achados = [(tipo, m.group(0)) for tipo, rx in _FORMATOS for m in rx.finditer(texto)]
        if "://" in texto:
            # a referência vira um marcador antes: o : de dentro dela partiria o usuário da senha no lugar errado
            marcado = _REFERENCIA.sub("\0", _expandir(texto))
            for m in _URL.finditer(marcado):
                depois = m.group(1)  # o que vem depois do : é a senha; só referência passa
                letra = _LETRA_DO_ESQUEMA.search(marcado, m.start(), marcado.index("://", m.start()))
                if letra and ("\0" not in depois or any(c.isalnum() for c in depois)):
                    achados.append(("URL com usuário e senha", marcado[letra.start():m.end()]))
        dentro = []  # a atribuição escrita no valor de outra (command: API_KEY=...), que a de fora consome
        for m in _ATRIBUICAO.finditer(texto):
            achados += _da_atribuicao(texto, m, prosa)
            # um nível só, e no próprio texto: a releitura não para onde o valor de fora parou (API_KEY='...')
            dentro.append(_ATRIBUICAO.match(texto, m.start(2)))
        for tipo, rx in _FORMATOS_COM_TAMANHO:
            for m in rx.finditer(texto):
                _somar(achados, tipo, m.group(0))
        for rx, tipo in ((_CABECALHO, "chave em cabeçalho"), (_EM_ENDERECO, "chave em endereço")):
            for m in rx.finditer(texto):
                _somar(achados, tipo, _de_cabecalho_ou_opcao(m.group(1)))
        julgado = 0  # onde acaba o último valor julgado: o que começa antes daí é o fim dele, e não se relê
        for m in _EM_OPCAO.finditer(texto):
            if m.end() < julgado or texto.startswith("--", m.end()):  # começado por --, é outra opção
                continue
            valor = _VALOR_AQUI.match(texto, m.end())
            if _literal(valor.group(0)) is not None:
                julgado = valor.end()
            _somar(achados, "chave em opção", _de_cabecalho_ou_opcao(valor.group(0)))
        # por último: só soma o valor que nenhuma regra acima achou, e o achado que já existia não muda de tipo
        for m in _API_KEY.finditer(texto):
            _somar(achados, "chave em cabeçalho", _de_cabecalho_ou_opcao(m.group(1)))
        for m in filter(None, dentro):
            for tipo, valor in _da_atribuicao(texto, m, prosa):
                _somar(achados, tipo, valor)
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
    return [achado for achado, _ in _com_valor(caminho, texto, novas, termos)]


def _com_valor(caminho, texto, novas, termos):
    """[(Achado, o valor inteiro)]: o valor não sai deste arquivo."""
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
        achados += [(Achado(n, tipo, mascara(valor), no_lugar), valor) for tipo, valor in da_linha]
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


def _outros_pais():
    """Os outros lados do merge em curso, que podem ser vários; sem merge, nenhum."""
    caminho = os.fsdecode(_git(["rev-parse", "--git-path", "MERGE_HEAD"]).rstrip(b"\n"))
    if not os.path.isfile(caminho):
        return []
    with open(caminho, encoding="ascii") as f:
        return f.read().split()


def _mudados(pai):
    """{caminho: (conteúdo, base ou None)} dos arquivos do ambiente em que o índice difere de um pai ([] é o HEAD, e
    antes do primeiro commit, o nada). A base do renomeado é o conteúdo do nome antigo, se ele também era do ambiente:
    o que vem de fora é novo inteiro."""
    partes = iter(_git(["-c", "diff.relative=false", "diff", "--cached", "--raw", "-z", "-M", "--no-abbrev"]
                       + pai).split(b"\0"))
    mudados = {}
    for meta in partes:
        if not meta:
            continue
        modo_velho, modo, velho, novo, estado = meta.decode("ascii").lstrip(":").split()
        antigo = nome = next(partes).decode("utf-8", "replace")
        if estado[0] in "RC":
            nome = next(partes).decode("utf-8", "replace")
        if modo.startswith("100") and do_ambiente(nome):
            mudados[nome] = (novo, velho if modo_velho.startswith("100") and do_ambiente(antigo) else None)
    return mudados


def do_indice():
    """[(caminho, Achado, valor)] das linhas que o índice tem e o HEAD não, nos arquivos do ambiente. Num merge, só o
    que difere de todos os lados: o que veio do outro não é de quem commita. Link, submódulo e binário não são lidos.
    O ambiente do processo fica: no commit -a, é o gancho que diz qual é o índice."""
    por_pai = [_mudados([])] + [_mudados([pai]) for pai in _outros_pais()]
    nomes = sorted(set(por_pai[0]).intersection(*por_pai[1:]))
    conteudos = _conteudos(sorted({sha for mudados in por_pai for nome in nomes for sha in mudados[nome] if sha}))
    achados = []
    for nome in nomes:
        texto = conteudos[por_pai[0][nome][0]]
        if "\0" in texto:
            continue
        antigas = set()
        for base in (mudados[nome][1] for mudados in por_pai):
            if base:
                antigas.update(conteudos[base].split("\n"))
        novas = {n for n, linha in enumerate(texto.split("\n"), 1) if linha not in antigas}
        achados += [(nome, achado, valor) for achado, valor in _com_valor(nome, texto, novas, ())]
    return achados


def _repete(motivo, tipo, valor):
    """O motivo traz o valor achado, ainda que ele não tenha formato conhecido; no endereço, basta a senha."""
    if tipo == "URL com usuário e senha":
        valor = valor.split("://", 1)[1][:-1].split(":", 1)[1].replace("\0", "")
    valor = valor.strip(".,:;!?()[]{}<>*_~|\\\"'`-…") or valor
    return len(valor) >= 4 and valor.casefold() in motivo.casefold()


def recusa_do_motivo(motivo, achados):
    """Por que o SEGREDO_OK não solta os achados, ou None quando solta. O motivo nunca é repetido na resposta."""
    if sum(c.isalpha() for c in motivo) < 10:
        return "SEGREDO_OK recusado: o motivo precisa de 10 letras ou mais, que digam por que não é chave."
    # como texto .md: a palavra depois de "senha:" é prosa, e o valor achado é conferido à parte
    if julgar("motivo.md", motivo) or any(_repete(motivo, a.tipo, valor) for _, a, valor in achados):
        return "SEGREDO_OK recusado: o motivo traz a chave, e nada foi gravado. Diga por que, sem repetir o valor."
    return None


def main(argv):
    if argv[1:] not in (["--commit"], ["--motivo"]):
        print("uso: segredos.py --commit | --motivo")
        return 2
    try:
        achados = do_indice()
        if argv[1] == "--motivo":
            recusa = recusa_do_motivo(os.environ.get("SEGREDO_OK", ""), achados)
            if recusa:
                print(recusa)
            return 1 if recusa else 0
        for caminho, a, _ in achados:
            print("%s:%d %s %s (no lugar: %s)" % (legivel(caminho), a.linha, a.tipo, a.mascarado, a.no_lugar))
    except Exception as erro:  # o 1 é só de achado: qualquer falha sai 2, e quem chama avisa e segue
        print("não deu para procurar segredo neste commit (%s)" % erro, file=sys.stderr)
        return 2
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
