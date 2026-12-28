"""Carrega e valida as tabelas da guarda, que moram em dados/programas.json e dados/segredos.json.

Quem chama é a guarda: o leitor (os shells, os que só recebem texto e os que só procuram o nome), o usos (programas, o
que é só texto, o que é padrão de busca e o que roda texto) e o segredo (nomes, modelos, os objetos de código, o que só
olha e o que carrega, e a busca recursiva). A carga recusa, com ErroDados, o que não passa na validação: chave
desconhecida ou faltando, lista vazia e programa que está em duas listas que se excluem. Os caminhos saem deste
arquivo, então a guarda roda de qualquer pasta.
"""
import json
import os

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
CHAVES_PROGRAMAS = ("so_texto", "padrao", "da_o_padrao", "da_arquivo", "git_le_mensagem", "lancadores", "roda_texto",
                    "shells", "recebe_texto", "so_procura", "so_olha", "carrega", "busca",
                    "intocavel")
CHAVES_SEGREDOS = ("nomes", "modelos", "objetos_de_codigo")
# O que cada chave de um programa de busca quer dizer está no busca.py. Que nome é segredo não mora aqui: vem de segredos.json.
BUSCA_LISTAS = ("abre", "com_valor", "inclui", "exclui", "poda", "globs")
BUSCA_SINAIS = ("sempre", "pathspec")
BUSCA_TEXTO = "exclusao"
# Um programa não pode estar nos dois lados: o que só mostra não roda, o que roda não é só texto, e o shell, que executa o
# texto que recebe, não é só texto nem só olha. O `so_texto` é o do usos (o que o programa mostra) e o `recebe_texto`, o
# do leitor (o que não tem shell no argumento): são duas listas, de duas perguntas.
EXCLUEM = (("so_texto", "roda_texto"), ("so_texto", "lancadores"), ("so_olha", "roda_texto"), ("so_olha", "lancadores"),
           ("recebe_texto", "roda_texto"), ("recebe_texto", "lancadores"),
           ("shells", "so_texto"), ("shells", "recebe_texto"), ("shells", "so_olha"))


class ErroDados(Exception):
    """Um JSON da guarda não passa na validação. A mensagem diz onde."""


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise ErroDados("%s: não lê (%s)" % (caminho, e))


def _chaves(valor, esperadas, onde):
    if not isinstance(valor, dict):
        raise ErroDados("%s: deve ser um objeto" % onde)
    desconhecidas = sorted(set(valor) - set(esperadas))
    if desconhecidas:
        raise ErroDados("%s: chave desconhecida %s" % (onde, ", ".join(desconhecidas)))
    faltam = sorted(set(esperadas) - set(valor))
    if faltam:
        raise ErroDados("%s: falta a chave %s" % (onde, ", ".join(faltam)))
    return valor


def _textos(valor, onde):
    if not isinstance(valor, list) or not valor:
        raise ErroDados("%s: deve ser uma lista não vazia" % onde)
    if not all(isinstance(x, str) and x for x in valor):
        raise ErroDados("%s: só texto não vazio" % onde)
    return valor


def _mapa(valor, onde):
    if not isinstance(valor, dict) or not valor:
        raise ErroDados("%s: deve ser um objeto não vazio" % onde)
    for chave, lista in valor.items():
        _textos(lista, "%s.%s" % (onde, chave))
    return valor


def _lancadores(valor):
    if not isinstance(valor, dict) or not valor:
        raise ErroDados("lancadores: deve ser um objeto não vazio")
    for programa, v in valor.items():
        onde = "lancadores.%s" % programa
        _chaves(v, ("soltos", "com_valor"), onde)
        if isinstance(v["soltos"], bool) or not isinstance(v["soltos"], int) or v["soltos"] < 0:
            raise ErroDados("%s: soltos deve ser inteiro não negativo" % onde)
        if not isinstance(v["com_valor"], list) or not all(isinstance(x, str) and x for x in v["com_valor"]):
            raise ErroDados("%s: com_valor deve ser lista de texto (pode ser vazia)" % onde)


def _busca(valor):
    if not isinstance(valor, dict) or not valor:
        raise ErroDados("busca: deve ser um objeto não vazio")
    for programa, regra in valor.items():
        onde = "busca.%s" % programa
        if isinstance(regra, str):
            if not isinstance(valor.get(regra), dict):
                raise ErroDados("%s: %s não é um programa com as próprias opções" % (onde, regra))
            continue
        if not isinstance(regra, dict) or not ("abre" in regra or "sempre" in regra):
            raise ErroDados("%s: deve ser um objeto com abre ou sempre" % onde)
        faltam = [c for c in ("com_valor", BUSCA_TEXTO) if c not in regra]
        if faltam:
            raise ErroDados("%s: falta %s" % (onde, ", ".join(faltam)))
        desconhecidas = sorted(set(regra) - set(BUSCA_LISTAS + BUSCA_SINAIS + (BUSCA_TEXTO,)))
        if desconhecidas:
            raise ErroDados("%s: chave desconhecida %s" % (onde, ", ".join(desconhecidas)))
        for chave, v in regra.items():
            if chave in BUSCA_LISTAS:
                _textos(v, "%s.%s" % (onde, chave))
            elif chave in BUSCA_SINAIS and v is not True:
                raise ErroDados("%s: %s só pode ser true" % (onde, chave))
            elif chave == BUSCA_TEXTO and not (isinstance(v, str) and v):
                raise ErroDados("%s: %s deve ser texto não vazio" % (onde, chave))


def _intocavel(valor):
    _chaves(valor, ("aqui", "imprime", "listagem", "git"), "programas.json intocavel")
    _textos(valor["aqui"], "intocavel.aqui")
    _textos(valor["imprime"], "intocavel.imprime")
    _mapa(_chaves(valor["git"], ("globais_com_valor", "com_valor"), "intocavel.git"), "intocavel.git")
    if not isinstance(valor["listagem"], dict) or not valor["listagem"]:
        raise ErroDados("intocavel.listagem: deve ser um objeto não vazio")
    for programa, regra in valor["listagem"].items():
        onde = "intocavel.listagem.%s" % programa
        if regra != {"antes_das_opcoes": True}:
            _chaves(regra, ("com_valor", "pede") if "pede" in regra else ("com_valor",), onde)
            _mapa(regra, onde)


def _quem(d):
    """Os programas de cada lista que a exclusão olha."""
    return {
        "so_texto": set(d["so_texto"]["tudo"]) | set(d["so_texto"]["opcoes"]) | set(d["so_texto"]["entrada"]),
        "so_olha": set(d["so_olha"]["programas"]),
        "roda_texto": set(d["roda_texto"]),
        "lancadores": set(d["lancadores"]),
        "recebe_texto": set(d["recebe_texto"]),
        "shells": set(d["shells"]),
    }


def _programas(d):
    _chaves(d, CHAVES_PROGRAMAS, "programas.json")
    so_texto = _chaves(d["so_texto"], ("tudo", "opcoes", "entrada"), "programas.json so_texto")
    _textos(so_texto["tudo"], "so_texto.tudo")
    _mapa(so_texto["opcoes"], "so_texto.opcoes")
    _textos(so_texto["entrada"], "so_texto.entrada")
    for chave in ("padrao", "da_o_padrao", "da_arquivo", "git_le_mensagem"):
        _textos(d[chave], chave)
    _lancadores(d["lancadores"])
    for chave in ("roda_texto", "shells", "recebe_texto", "so_procura"):
        _textos(d[chave], chave)
    so_olha = _chaves(d["so_olha"], ("programas", "git", "find"), "programas.json so_olha")
    for chave, lista in so_olha.items():
        _textos(lista, "so_olha.%s" % chave)
    carrega = _chaves(d["carrega"], ("longas", "curtas", "roda_outro", "subcomandos", "usam"), "programas.json carrega")
    for chave in ("longas", "roda_outro", "subcomandos", "usam"):
        _textos(carrega[chave], "carrega.%s" % chave)
    _mapa(carrega["curtas"], "carrega.curtas")
    _busca(d["busca"])
    _intocavel(d["intocavel"])
    quem = _quem(d)
    for a, b in EXCLUEM:
        dividem = sorted(quem[a] & quem[b])
        if dividem:
            raise ErroDados("%s e %s dividem o programa %s" % (a, b, ", ".join(dividem)))


def _segredos(d):
    _chaves(d, CHAVES_SEGREDOS, "segredos.json")
    for chave in CHAVES_SEGREDOS:
        _textos(d[chave], chave)


def carregar(pasta=PASTA):
    """Devolve (programas, segredos), os dois JSON já validados. Levanta ErroDados."""
    programas = _ler(os.path.join(pasta, "programas.json"))
    segredos = _ler(os.path.join(pasta, "segredos.json"))
    _programas(programas)
    _segredos(segredos)
    return programas, segredos
