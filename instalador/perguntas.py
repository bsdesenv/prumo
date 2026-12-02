"""Perguntas do terminal do instalar: título curto, ajuda em linhas e seleção, nunca digitação.

perguntar(itens, entrada=None, saida=None) devolve {chave: valor} só das chaves respondidas. A que
ficou sem resposta fica de fora, pendente. As formas dos itens estão na docstring de respostas.py.

Com TTY, todo item é seletor: setas movem, espaço marca (runtimes e módulos), Enter confirma,
Esc/Ctrl-C cancela. O modelo também é lista de opções válidas, com "deixar pendente" quando o
consentimento permite. Sem TTY (pipe/CI), a resposta vem da linha do prompt, validada; inválida
repete com as opções, e fim da entrada levanta KeyboardInterrupt.
"""
import sys

from instalador import modelos, terminal, ui

SIM = ("s", "sim")
NAO = ("n", "nao", "não")


def _tem_padrao(item):
    p = item["padrao"]
    if item["tipo"] == "runtimes":
        return bool(p)  # sem deteccao a lista vem vazia: nao ha padrao a aceitar
    return p is not None


def _valor_padrao(item):
    p = item["padrao"]
    return list(p) if item["tipo"] == "runtimes" else p


def _dica(item):
    """O que vai entre colchetes no prompt: as opções e o que o Enter faz."""
    if item["tipo"] == "simnao":
        p = item["padrao"]
        if p is not None:
            base = "S/n" if p else "s/N"  # a maiuscula mostra o padrao
        else:
            base = "s/n"
    elif item["tipo"] == "modelo":
        base = item.get("dica") or "texto"
    elif item["tipo"] == "modulos":
        base = "/".join(item["opcoes"])
    else:
        base = "/".join(item["opcoes"])
    if _tem_padrao(item):
        v = _valor_padrao(item)
        if isinstance(v, bool):
            v = "sim" if v else "nao"
        elif isinstance(v, list):
            v = ", ".join(v)
        return "%s, Enter aceita: %s" % (base, v)
    if item["consentimento"]:
        return "%s, Enter decide depois" % base
    return "%s, resposta obrigatória" % base


def _validas(item):
    if item["tipo"] == "simnao":
        return "s, sim, n, nao, não"
    if item["tipo"] == "modelo":
        return item.get("validas") or "um id de modelo válido"
    txt = ", ".join(item["opcoes"])
    return txt + " (separadas por vírgula, sem repetir)" if item["tipo"] in ("runtimes", "modulos") else txt


def _le(item, linha):
    """O valor da linha, ou None se nao vale. A linha chega sem espaco em volta e nao vazia."""
    tipo = item["tipo"]
    if tipo == "simnao":
        t = linha.lower()  # S, Sim e NÃO valem como s, sim e não
        if t in SIM:
            return True
        if t in NAO:
            return False
        return None
    if tipo == "modelo":  # a validação é do runtime: aceita() com a lista desta máquina
        return linha if modelos.aceita(item.get("runtime"), linha, item.get("lista"), papel=item.get("papel")) else None
    if tipo == "escolha":  # Maquina vale como maquina, como no sim e nao
        t = linha.lower()
        return t if t in item["opcoes"] else None
    if tipo == "modulos":
        nomes = [n.strip().lower() for n in linha.split(",") if n.strip()]
        ok = all(n in item["opcoes"] for n in nomes) and len(set(nomes)) == len(nomes)
        return nomes if ok else None
    nomes = [n.strip().lower() for n in linha.split(",")]
    ok = all(n in item["opcoes"] for n in nomes) and len(set(nomes)) == len(nomes)
    return nomes if ok else None


def _escrever_bloco(item, saida):
    """O bloco da pergunta: passo, título, ajuda envolta e o prompt com a dica."""
    passo = ui.passo(*item["passo"]) if item.get("passo") else ""
    saida.write("\n")
    saida.write(ui.destaque(passo + item["titulo"], saida, saida) + "\n")
    colunas = ui.largura(saida)
    for linha in item.get("ajuda", []):
        for continua in ui.envolver(linha, largura=colunas - 6):
            saida.write(ui.fraco("      " + continua, saida, saida) + "\n")
    if item["tipo"] in ("escolha", "modulos") and item.get("dicas"):  # sem seletor, o efeito de cada opção vira ajuda
        rotulos, largura_valor = item.get("rotulos") or {}, max(len(v) for v in item["opcoes"])
        for v in item["opcoes"]:
            rotulo = rotulos.get(v, v)
            texto = item["dicas"].get(v, "") if rotulo == v else "%s: %s" % (rotulo, item["dicas"].get(v, ""))
            frente = "%-*s  " % (largura_valor, v)  # o valor que se digita, alinhado
            for n, continua in enumerate(ui.envolver(texto, largura=ui.largura(saida) - 6 - len(frente))):
                saida.write(ui.fraco("      " + (frente if n == 0 else " " * len(frente)) + continua,
                                     saida, saida) + "\n")
    volta = ", < volta" if item.get("_pode_voltar") else ""
    saida.write("      " + ui.destaque("›", saida, saida) + " [" + _dica(item) + volta + "]: ")
    saida.flush()


def _pergunta(item, entrada, saida):
    """Pergunta ate ter resposta. Devolve o valor, ou None se o consentimento ficou pendente."""
    while True:
        _escrever_bloco(item, saida)
        bruto = entrada.readline()
        if bruto == "":
            # readline vazio e o fim da entrada; a linha em branco vem como "\n", nao se confunde
            saida.write("\n")
            raise KeyboardInterrupt
        linha = bruto.strip()  # espaco em volta nao muda a resposta, como a caixa
        if linha == "<" and item.get("_pode_voltar"):
            raise terminal.Voltar()
        if linha == "":
            if _tem_padrao(item):
                return _valor_padrao(item)
            if item["consentimento"]:
                # consentimento nao grava sem resposta explicita: Enter deixa pendente
                return None
        else:
            valor = _le(item, linha)
            if valor is not None:
                return valor
        saida.write(ui.aviso("Opções válidas: %s.\n" % _validas(item), saida, saida))


def _opcoes_terminal(item):
    """As opções do seletor: valor, rótulo e dica. Consentimento ganha "deixar pendente"."""
    tipo = item["tipo"]
    if tipo == "runtimes":
        detectados = item.get("padrao") or []
        rotulos = {"claude": "Claude Code", "opencode": "OpenCode"}
        return [{"valor": r, "rotulo": rotulos.get(r, r), "dica": "encontrado neste projeto" if r in detectados else ""}
                for r in item["opcoes"]]
    if tipo == "modulos":
        rotulos = item.get("rotulos") or {}
        dicas = item.get("dicas") or {}
        return [{"valor": v, "rotulo": rotulos.get(v, v), "dica": dicas.get(v, "")}
                for v in item["opcoes"]]
    opcoes = []
    if item.get("consentimento"):
        opcoes.append({"valor": "pendente", "rotulo": "decidir depois", "fixa": True})
    if tipo == "modelo":
        dicas = item.get("dicas") or {}
        if item.get("runtime") == "opencode":  # provedor/modelo: o provedor vira o cabeçalho do grupo
            ids = sorted(item.get("opcoes", []), key=lambda v: v.split("/", 1)[0] if "/" in v else "")
            opcoes += [{"valor": v, "rotulo": v.split("/", 1)[1] if "/" in v else v, "resposta": v,
                        "grupo": v.split("/", 1)[0] if "/" in v else "", "dica": dicas.get(v, "")}
                       for v in ids]
        else:
            opcoes += [{"valor": v, "rotulo": v, "dica": dicas.get(v, "")} for v in item.get("opcoes", [])]
        return opcoes
    if tipo == "escolha":
        rotulos, dicas = item.get("rotulos") or {}, item.get("dicas") or {}
        opcoes += [{"valor": v, "rotulo": rotulos.get(v, v), "dica": dicas.get(v, "")} for v in item["opcoes"]]
    else:
        opcoes += [{"valor": "sim", "rotulo": "sim"}, {"valor": "nao", "rotulo": "não"}]
    return opcoes


LISTA_LONGA = 10  # mais opções que isto: digitar filtra, em vez de rolar


def _indice_padrao(item, opcoes):
    """Onde o seletor começa: na resposta anterior, quando o item tem padrão. Sem padrão, na primeira
    opção, que no consentimento é "deixar pendente", como sempre."""
    p = item.get("padrao")
    if p is None:
        return 0
    if item["tipo"] == "simnao":
        alvo = "sim" if p else "nao"
    elif item["tipo"] in ("escolha", "modelo"):
        alvo = p
    else:
        return 0
    valores = [o["valor"] for o in opcoes]
    return valores.index(alvo) if alvo in valores else 0


def _interativa(item, entrada, saida):
    """Uma pergunta com setas, quando há TTY; o valor e o contrato são os mesmos do modo linha."""
    titulo = (ui.passo(*item["passo"]) if item.get("passo") else "") + item["titulo"]
    opcoes = _opcoes_terminal(item)
    ajuda = item.get("ajuda") or []
    pode = bool(item.get("_pode_voltar"))
    if item["tipo"] in ("runtimes", "modulos"):
        return terminal.multiselecionar(
            titulo, opcoes, marcados=item.get("padrao") or [],
            minimo=1 if item["tipo"] == "runtimes" else 0,
            entrada=entrada, saida=saida, ajuda=ajuda, pode_voltar=pode)
    escolha = terminal.selecionar(titulo, opcoes, _indice_padrao(item, opcoes), entrada, saida, ajuda,
                                  pode_voltar=pode, filtro=len(opcoes) > LISTA_LONGA)
    if escolha is None or escolha == "pendente":
        return None
    return escolha == "sim" if item["tipo"] == "simnao" else escolha


def perguntar(itens, entrada=None, saida=None):
    """As perguntas em ordem, com volta: ← (ou < no modo linha) refaz a anterior, com a resposta já
    dada como padrão. Na primeira, a volta só existe se o primeiro item traz "voltar_antes", e então
    sobe como terminal.Voltar para quem chamou refazer o lote de antes."""
    # stdin e stderr entram aqui, na chamada: no def pegariam o que existia na importacao
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    com_setas = terminal.disponivel(entrada, saida)
    voltar_antes = bool(itens and itens[0].get("voltar_antes"))
    respostas, n = {}, 0
    while n < len(itens):
        item = dict(itens[n], _pode_voltar=n > 0 or voltar_antes)
        if item["chave"] in respostas:  # voltou até aqui: a resposta dada vira o padrão
            item["padrao"] = respostas[item["chave"]]
        try:
            valor = _interativa(item, entrada, saida) if com_setas else _pergunta(item, entrada, saida)
        except terminal.Voltar:
            if n == 0:
                raise
            n -= 1
            continue
        respostas.pop(item["chave"], None)
        if valor is not None:
            respostas[item["chave"]] = valor
        n += 1
    return respostas
