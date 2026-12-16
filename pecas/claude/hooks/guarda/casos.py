"""Lê os casos do portão (tests/guarda/casos/*.txt) no formato do CasosDoPortao.

Cada caso começa numa linha `B <comando>` (barra), `P <comando>` (passa) ou `L <comando>` (limite conhecido, só
informa). Um comando de várias linhas continua nas linhas seguintes, cada uma com dois espaços na frente; o resto da
linha entra como está, depois de uma quebra de linha. Não há escape: a barra invertida, o `\\n` escrito e a continuação
`\\` de fim de linha ficam como estão. Linha que começa com `#` é comentário, e linha vazia é ignorada; nenhuma das duas
encerra o caso. Qualquer outra linha é erro de formato, e a leitura para com o caminho e o número da linha.

Quem chama é o `--casos` da guarda e os testes. Este módulo não importa nenhum outro da guarda.
"""

CONTINUACAO = "  "
INICIOS = ("B ", "P ", "L ")


class ErroFormato(Exception):
    """Uma linha do arquivo de casos não segue o formato. A mensagem diz o arquivo e a linha."""


def ler(caminho):
    """Devolve a lista de (sentido, comando, linha), em que linha é o número onde o caso começa."""
    with open(caminho, encoding="utf-8", newline="") as f:
        texto = f.read()
    casos = []
    for numero, linha in enumerate(texto.split("\n"), 1):
        if linha.startswith(CONTINUACAO):
            if not casos:
                raise ErroFormato("%s:%d: continuação sem caso antes" % (caminho, numero))
            sentido, comando, inicio = casos[-1]
            casos[-1] = (sentido, comando + "\n" + linha[len(CONTINUACAO):], inicio)
        elif linha.startswith(INICIOS):
            casos.append((linha[0], linha[2:], numero))
        elif linha and not linha.startswith("#"):
            raise ErroFormato("%s:%d: linha fora do formato" % (caminho, numero))
    return casos
