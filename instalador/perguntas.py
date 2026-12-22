"""Perguntas do terminal do instalar: título curto, ajuda em linhas e seleção, nunca digitação.

perguntar(itens, entrada=None, saida=None) devolve {chave: valor} só das chaves respondidas. A que
ficou sem resposta fica de fora, pendente. As formas dos itens estão na docstring de respostas.py.

Com TTY, todo item é seletor: setas movem, espaço marca (runtimes e módulos), Enter confirma,
Esc/Ctrl-C cancela. O modelo também é lista de opções válidas, com "deixar pendente" quando o
consentimento permite. Depois dos agentes, o lote que traz extras, modelos do Claude ou git corre no
fluxo do terminal (_tela): numa instalação nova, a entrada "Como você quer instalar?" (Recomendado ou
Personalizar); no personalizar, os extras, os modelos do Claude numa tela, os do OpenCode nas listas e
o git numa tela (com o ignorar e o versionar perguntados juntos, no lugar deles vem a pergunta do
ambiente, que devolve os destinos por grupo). Sem TTY (pipe/CI), a resposta vem da linha do prompt,
validada; inválida repete com as opções, e fim da entrada levanta KeyboardInterrupt. O modo linha não
mudou com o fluxo do terminal.
"""
import sys

from instalador import modelos, problemas, terminal, ui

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
        dicas = item.get("dicas") or {}  # neste projeto ou nesta máquina: quem chama sabe de onde veio
        return [{"valor": r, "rotulo": rotulos.get(r, r),
                 "dica": dicas[r] if r in dicas else ("encontrado neste projeto" if r in detectados else "")}
                for r in item["opcoes"]]
    if tipo == "modulos":
        rotulos = item.get("rotulos") or {}
        dicas = item.get("dicas") or {}
        return [{"valor": v, "rotulo": rotulos.get(v, v), "dica": dicas.get(v, "")}
                for v in item["opcoes"]]
    opcoes = []
    if item.get("consentimento") and tipo != "simnao":
        opcoes.append({"valor": "pendente", "rotulo": "decidir depois", "fixa": True})
        if tipo == "modelo" and item.get("runtime") == "opencode":
            opcoes[0]["dica"] = "segue com o modelo que você já usa"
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
    else:  # decidir depois fica por último: o cursor começa no sim
        dicas = item.get("dicas") or {}
        opcoes += [{"valor": v, "rotulo": r, "dica": dicas.get(v, "")} for v, r in (("sim", "sim"), ("nao", "não"))]
        if item.get("consentimento"):
            opcoes.append({"valor": "pendente", "rotulo": "decidir depois", "dica": dicas.get("pendente", "")})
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


# A linha de histórico da pergunta respondida, curta: "◇  Agentes  Claude Code".
CURTOS = {"runtimes": "Agentes", "modulos": "Extras", "versionar": "spec/ e docs/ no git",
          "ignorar": "Configuração da IA", "trava": "Trava de commit"}
CURTOS.update({"modelo.%s.%s" % (runtime, papel): "%s, %s" % (nome, modelos.nome_degrau(runtime, papel))
               for runtime, nome in (("opencode", "OpenCode"), ("claude", "Claude"))
               for papel in modelos.ESCADA[runtime]})


def _interativa(item, entrada, saida):
    """Uma pergunta com setas, quando há TTY; o valor e o contrato são os mesmos do modo linha. No
    fio do terminal não há "(2/8)": o trilho já mostra onde se está."""
    titulo = item["titulo"]
    opcoes = _opcoes_terminal(item)
    ajuda = item.get("ajuda") or []
    pode = bool(item.get("_pode_voltar"))
    curto = CURTOS.get(item["chave"])
    if item["tipo"] in ("runtimes", "modulos"):
        return terminal.multiselecionar(
            titulo, opcoes, marcados=item.get("padrao") or [],
            minimo=1 if item["tipo"] == "runtimes" else 0,
            entrada=entrada, saida=saida, ajuda=ajuda, pode_voltar=pode, rotulo_feito=curto)
    escolha = terminal.selecionar(titulo, opcoes, _indice_padrao(item, opcoes), entrada, saida, ajuda,
                                  pode_voltar=pode, filtro=len(opcoes) > LISTA_LONGA, rotulo_feito=curto)
    if escolha is None or escolha == "pendente":
        return None
    return escolha == "sim" if item["tipo"] == "simnao" else escolha


# --- O fluxo do terminal: a entrada, os modelos do Claude numa tela e o git numa tela --------------

GIT = ("ignorar", "versionar", "trava")
EXPLICA_PAPEL = {  # os três papéis do Claude Code, na tela de três linhas
    "principal": "As conversas com você: o modelo que você escolhe no /model. O prumo só anota.",
    "pleno": "Para quando ainda há o que decidir no código.",
    "leve": "Para as tarefas simples: editar, ler e navegar. Um mais barato basta.",
}
FRASE_ESCADA = ("A tarefa sobe do leve para o médio, e do médio para o forte: três modelos diferentes mantêm os "
                "três degraus.")
DEPOIS = "Fica para depois: o instalar pergunta de novo na próxima vez."
ROTULO_EXTRA = {"custo": "custo", "rodape": "rodapé", "release": "commits"}


def _usa_tela(itens):
    """O lote vai ao fluxo do terminal quando traz perguntas que se decidem juntas: os extras e mais
    alguma coisa, ou duas ou mais do git, ou dois ou mais papéis do Claude. Pergunta solta (só a trava,
    numa reexecução) continua seletor simples: formulário de uma linha só atrapalha."""
    git = sum(1 for it in itens if it["chave"] in GIT)
    claude = sum(1 for it in itens if it["tipo"] == "modelo" and it.get("runtime") == "claude")
    mods = any(it["chave"] == "modulos" for it in itens)
    return (mods and len(itens) > 1) or git >= 2 or claude >= 2


def _lista(nomes):
    """"custo", "custo e rodapé", "custo, rodapé e commits"; nada, "nenhum"."""
    if not nomes:
        return "nenhum"
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _efeitos_git():
    """O que cada valor da tela do git faz, com o comando que desfaz: o consentimento é sobre o fato."""
    desfaz = problemas.comando(problemas.NPX + " instalar --ignorar nao")
    return {
        "maquina": ".claude/, .opencode/, CLAUDE.md, AGENTS.md, .mcp.json e opencode.json entram no "
                   ".git/info/exclude: só esta máquina é afetada. Para desfazer: " + desfaz,
        "time": "Os mesmos arquivos entram no .gitignore, que vale para o time e pede um commit seu.",
        "nao": "Nada é ignorado: a configuração da IA pode ir ao repositório.",
        "spec:git": "A spec/ vai ao repositório: o time recebe as especificações pelo git pull.",
        "spec:fora": "A spec/ fica só nesta máquina.",
        "docs:git": "Os planos e documentos da docs/ vão ao repositório.",
        "docs:fora": "A docs/ fica fora do repositório; com a configuração da IA fora do git, ela entra "
                     "no .gitignore, que pede um commit seu.",
        "trava:sim": "A cada commit, ela barra dois enganos: arquivo da IA que devia ficar fora do git, e "
                     "código sem a spec/ que o descreve. Vale só nesta máquina.",
        "trava:nao": "Nenhum commit é conferido.",
    }


def _recomendado(mods, claude, git):
    """{chave: valor} do recomendado, só para o que o lote pergunta: os extras ligados por padrão, os
    três papéis do Claude e o git que o dono escolheu."""
    from instalador import respostas
    rec = {}
    if mods is not None:
        rec["modulos"] = list(mods.get("padrao") or [])
    for it in claude:
        v = respostas.RECOMENDADO_MODELO["claude"].get(it.get("papel"))
        if v in it.get("opcoes", []):
            rec[it["chave"]] = v
    for it in git:
        rec[it["chave"]] = respostas.RECOMENDADO_GIT[it["chave"]]
    return rec


def _texto_git(ignorar, versionar, trava):
    """O git em palavras: o que vai à linha de histórico, à prévia e ao resumo."""
    partes = []
    if ignorar is not None:
        partes.append({"maquina": "configuração da IA só nesta máquina", "time": "configuração da IA no "
                       ".gitignore do time", "nao": "configuração da IA no git"}.get(ignorar, "configuração "
                       "da IA: decidir depois"))
    if versionar is not None:
        partes.append({"spec": "spec/ no git · docs/ fora", "docs": "docs/ no git · spec/ fora",
                       "ambos": "spec/ e docs/ no git", "nenhum": "spec/ e docs/ fora"}.get(
                           versionar, "spec/ e docs/: decidir depois"))
    if trava is not None:
        partes.append({True: "trava ligada", False: "trava desligada"}.get(trava, "trava: decidir depois"))
    return " · ".join(partes)


def _previa_recomendado(mods, claude, opencode, git, rec, saida):
    """As linhas de "O recomendado faz isto:", uma por assunto, só do que o lote pergunta."""
    linhas = [ui.fraco("O recomendado faz isto:", saida, saida)]
    if mods is not None:
        extras = rec.get("modulos", [])
        gasto = [ROTULO_EXTRA[k] for k in ("custo", "rodape") if k in extras]
        extras_txt = []
        if gasto:
            extras_txt.append(_lista(gasto) + (": mostram" if len(gasto) > 1 else ": mostra")
                              + " quanto cada conversa gasta")
        if "release" in extras:
            extras_txt.append("commits: confere a mensagem do commit e a versão")
        for n, txt in enumerate(extras_txt or ["nenhum"]):
            linhas.append(("extras    " if n == 0 else "          ") + txt)
    modelos_txt = []
    if claude:
        por = {it.get("papel"): rec.get(it["chave"]) for it in claude}
        modelos_txt.append(" · ".join("%s %s" % (modelos.nome_degrau("claude", p), por[p])
                                      for p in modelos.ESCADA["claude"] if por.get(p)))
    if opencode:
        modelos_txt.append("OpenCode: o modelo que você já usa")
    for n, txt in enumerate(modelos_txt):
        linhas.append(("modelos   " if n == 0 else "          ") + txt)
    git_txt = []
    chaves = {it["chave"] for it in git}
    if "versionar" in chaves:
        git_txt.append("a spec/, com as regras do projeto, vai ao git")
    if "ignorar" in chaves:
        resto = "o resto do" if "versionar" in chaves else "o"
        git_txt.append(resto + " ambiente de IA fica só nesta máquina")
    if "trava" in chaves:
        git_txt.append("a trava de commit barra arquivo da IA e código sem a spec/")
    for n, txt in enumerate(git_txt):
        linhas.append(("git       " if n == 0 else "          ") + txt)
    return linhas


def _entrada(mods, claude, opencode, git, rec, entrada, saida, pode, atual):
    """"Como você quer instalar?": Recomendado, que usa os padrões, ou Personalizar. A prévia diz linha por linha
    o que o recomendado faz, git incluído: escolher Recomendado vale como resposta a cada linha."""
    assuntos = [nome for nome, tem in (("extras", mods is not None), ("modelos", bool(claude or opencode)),
                                       ("git", bool(git))) if tem]
    opcoes = [{"valor": "recomendado", "rotulo": "Recomendado", "dica": "usa os padrões, sem mais perguntas"},
              {"valor": "personalizar", "rotulo": "Personalizar", "dica": "escolher " + _lista(assuntos)}]
    previa = {"recomendado": _previa_recomendado(mods, claude, opencode, git, rec, saida),
              "personalizar": [ui.fraco("Cada tela já vem com o recomendado marcado: troque o que quiser.",
                                        saida, saida)]}
    return terminal.selecionar("Como você quer instalar?", opcoes, 1 if atual == "personalizar" else 0,
                               entrada, saida, pode_voltar=pode, previa=previa, rotulo_feito="Instalação")


def _form_claude(claude, atual, entrada, saida, pode):
    """Os três papéis do Claude numa tela, do forte ao leve; ←→ troca o modelo de cada um."""
    def degrau(chave):
        return modelos.nome_degrau("claude", chave.rsplit(".", 1)[1])

    linhas = []
    for papel in modelos.ESCADA["claude"]:
        it = next((i for i in claude if i.get("papel") == papel), None)
        if it is None:
            continue
        opcoes = [{"valor": v, "rotulo": v} for v in it.get("opcoes", [])]
        if it.get("consentimento"):
            opcoes.append({"valor": "pendente", "rotulo": "decidir depois", "efeito": DEPOIS})
        valores = [o["valor"] for o in opcoes]
        linhas.append({"chave": it["chave"], "rotulo": modelos.nome_degrau("claude", papel), "opcoes": opcoes,
                       "efeito": EXPLICA_PAPEL[papel],
                       "indice": valores.index(atual(it["chave"])) if atual(it["chave"]) in valores else 0})

    def aviso(v):
        escolhidos = [(degrau(k), m) for k, m in v.items() if m != "pendente"]
        repetidos = [(a, b) for n, (a, ma) in enumerate(escolhidos) for b, mb in escolhidos[n + 1:] if ma == mb]
        if not repetidos:
            return ""
        a, b = repetidos[0]
        return "%s e %s com o mesmo modelo: subir de degrau entre eles não muda nada." % (a.capitalize(), b)

    def resumo(v):
        return " · ".join("%s %s" % (degrau(k), m if m != "pendente" else "depois")
                          for k, m in v.items())

    v = terminal.formulario("Modelos do Claude Code", linhas, entrada, saida, ajuda=[FRASE_ESCADA],
                            pode_voltar=pode, aviso=aviso, resumo=resumo, rotulo_feito="Modelos do Claude")
    return {k: m for k, m in v.items() if m != "pendente"}


def _form_git(git, atual, entrada, saida, pode):
    """O git numa tela: a configuração da IA, a spec/, a docs/ e a trava, cada uma com o que faz."""
    efeitos = _efeitos_git()
    chaves = {it["chave"] for it in git}
    linhas = []

    def indice(opcoes, valor):
        valores = [o["valor"] for o in opcoes]
        return valores.index(valor) if valor in valores else 0

    if "ignorar" in chaves:
        opcoes = [{"valor": "maquina", "rotulo": "só nesta máquina", "efeito": efeitos["maquina"]},
                  {"valor": "time", "rotulo": "para todo o time", "efeito": efeitos["time"]},
                  {"valor": "nao", "rotulo": "vai ao git", "efeito": efeitos["nao"]},
                  {"valor": "pendente", "rotulo": "decidir depois", "efeito": DEPOIS}]
        linhas.append({"chave": "ignorar", "rotulo": "configuração da IA", "opcoes": opcoes,
                       "indice": indice(opcoes, atual("ignorar"))})
    if "versionar" in chaves:
        v = atual("versionar")
        spec, docs = {"spec": ("git", "fora"), "docs": ("fora", "git"), "ambos": ("git", "git"),
                      "nenhum": ("fora", "fora")}.get(v, ("pendente", "pendente"))
        for chave, valor in (("spec", spec), ("docs", docs)):
            opcoes = [{"valor": "git", "rotulo": "vai ao git", "efeito": efeitos[chave + ":git"]},
                      {"valor": "fora", "rotulo": "fica fora", "efeito": efeitos[chave + ":fora"]},
                      {"valor": "pendente", "rotulo": "decidir depois", "efeito": DEPOIS}]
            linhas.append({"chave": "_" + chave, "rotulo": chave + "/", "opcoes": opcoes,
                           "indice": indice(opcoes, valor)})
    if "trava" in chaves:
        t = atual("trava")
        opcoes = [{"valor": "sim", "rotulo": "ligada", "efeito": efeitos["trava:sim"]},
                  {"valor": "nao", "rotulo": "desligada", "efeito": efeitos["trava:nao"]},
                  {"valor": "pendente", "rotulo": "decidir depois", "efeito": DEPOIS}]
        linhas.append({"chave": "trava", "rotulo": "trava de commit", "opcoes": opcoes,
                       "indice": indice(opcoes, "sim" if t is True else "nao" if t is False else "pendente")})

    def converter(v):
        """Da tela às chaves: as linhas spec/ e docs/ viram o versionar; decidir depois fica de fora."""
        saida_v = {}
        if "ignorar" in v and v["ignorar"] != "pendente":
            saida_v["ignorar"] = v["ignorar"]
        if "_spec" in v and "pendente" not in (v["_spec"], v["_docs"]):
            saida_v["versionar"] = {("git", "fora"): "spec", ("fora", "git"): "docs", ("git", "git"): "ambos",
                                    ("fora", "fora"): "nenhum"}[(v["_spec"], v["_docs"])]
        if "trava" in v and v["trava"] != "pendente":
            saida_v["trava"] = v["trava"] == "sim"
        return saida_v

    def resumo(v):
        c = converter(v)
        return _texto_git(c.get("ignorar", "pendente" if "ignorar" in chaves else None),
                          c.get("versionar", "pendente" if "versionar" in chaves else None),
                          c.get("trava", "pendente" if "trava" in chaves else None)) or "nada"

    v = terminal.formulario("O que vai ao git?", linhas, entrada, saida, pode_voltar=pode, resumo=resumo,
                            rotulo_feito="Git")
    return converter(v)


def _uma(item, atual, respostas, entrada, saida, pode):
    """Uma pergunta solta dentro do fluxo: o seletor de sempre, já no valor atual."""
    valor = _interativa(dict(item, padrao=atual(item["chave"]), _pode_voltar=pode), entrada, saida)
    if valor is None:
        respostas.pop(item["chave"], None)
    else:
        respostas[item["chave"]] = valor


def _com_ja_escolhidos(item, itens, respostas):
    """No OpenCode, o modelo já escolhido num degrau acima sai na lista com "já é o forte": continua podendo
    ser escolhido."""
    if item.get("runtime") != "opencode":
        return item
    escolhidos = dict(item.get("fixos") or {}, **{o["papel"]: respostas[o["chave"]] for o in itens
                                                  if o.get("runtime") == "opencode" and o["chave"] in respostas})
    return dict(item, dicas=modelos.dicas_ja_escolhidos("opencode", item["papel"], escolhidos))


def _tela(itens, entrada, saida):
    """O lote depois dos agentes, no terminal. Numa instalação nova, a entrada: o recomendado responde
    tudo o que tem recomendado e termina ali, com o OpenCode no modelo que a pessoa já usa; o
    personalizar abre os extras, os modelos do Claude, os do OpenCode e o git, já com o recomendado marcado. ← volta um
    passo; no primeiro, sobe como Voltar para quem chamou refazer os agentes."""
    por = {it["chave"]: it for it in itens}
    mods = por.get("modulos")
    claude = [it for it in itens if it["tipo"] == "modelo" and it.get("runtime") == "claude"]
    opencode = [it for it in itens if it["tipo"] == "modelo" and it.get("runtime") == "opencode"]
    git = [por[c] for c in GIT if c in por]
    # Ignorar e versionar perguntados juntos viram a pergunta do ambiente (os destinos por grupo); só a trava
    # e o que veio por flag seguem como eram. O item destinos (instalador/item_destinos.py) traz a chave e o
    # padrão; a resposta só entra quando a pessoa a deu, e o resolver a lê por ele.
    ambiente = "ignorar" in por and "versionar" in por and "destinos" in por
    git_resto = [it for it in git if not (ambiente and it["chave"] in ("ignorar", "versionar"))]
    voltar_antes = bool(itens[0].get("voltar_antes"))
    com_entrada = (mods is not None and len(itens) > 1
                   and not any(it.get("_sem_entrada") for it in itens))
    rec = _recomendado(mods, claude, git)
    respostas, escolha = {}, None

    def atual(chave):
        """O valor inicial de cada tela: o já respondido, senão o padrão do item, senão o recomendado."""
        if chave in respostas:
            return respostas[chave]
        padrao = por[chave].get("padrao") if chave in por else None
        return padrao if padrao is not None else rec.get(chave)

    def sequencia():
        passos = ["entrada"] if com_entrada else []
        if escolha != "recomendado":
            passos += (["modulos"] if mods is not None else []) + (["claude"] if claude else [])
            passos += ["opencode:%d" % n for n in range(len(opencode))]
            passos += ["ambiente"] if ambiente else []
            passos += ["git"] if git_resto else []
        return passos

    n = 0
    while n < len(sequencia()):
        passo = sequencia()[n]
        pode = n > 0 or voltar_antes
        try:
            if passo == "entrada":
                escolha = _entrada(mods, claude, opencode, git, rec, entrada, saida, pode, escolha)
                if escolha == "recomendado":
                    respostas.clear()  # o que o personalizar respondeu antes não sobra: o OpenCode fica em aberto
                    respostas.update(rec)
            elif passo == "modulos":
                item = dict(mods, padrao=atual("modulos"), _pode_voltar=pode)
                respostas["modulos"] = _interativa(item, entrada, saida) or []
            elif passo == "claude" and len(claude) == 1:
                _uma(claude[0], atual, respostas, entrada, saida, pode)
            elif passo == "claude":
                novas = _form_claude(claude, atual, entrada, saida, pode)
                for it in claude:  # o "decidir depois" da tela apaga o valor que estava antes
                    respostas.pop(it["chave"], None)
                respostas.update(novas)
            elif passo.startswith("opencode:"):
                it = opencode[int(passo.split(":")[1])]
                ajuda = list(it.get("ajuda") or []) + ([FRASE_ESCADA] if it is opencode[0] else [])
                valor = _interativa(dict(_com_ja_escolhidos(it, opencode, respostas), ajuda=ajuda,
                                         padrao=atual(it["chave"]), _pode_voltar=pode), entrada, saida)
                if valor is None:
                    respostas.pop(it["chave"], None)
                else:
                    respostas[it["chave"]] = valor
            elif passo == "ambiente":
                from instalador.tela import instalacao  # a tela importa as perguntas: o import fica aqui
                d = instalacao.perguntar_ambiente(atual("ignorar"), atual("versionar"), entrada, saida, pode,
                                                respostas.get("destinos") or por["destinos"]["padrao"])
                for chave in ("ignorar", "versionar", "destinos"):  # decidir depois não herda o recomendado
                    respostas.pop(chave, None)
                if d:
                    respostas["destinos"] = d
            elif passo == "git" and len(git_resto) == 1:
                _uma(git_resto[0], atual, respostas, entrada, saida, pode)
            elif passo == "git":
                novas = _form_git(git_resto, atual, entrada, saida, pode)
                for it in git_resto:  # idem: o que ficou para depois não herda o recomendado de antes
                    respostas.pop(it["chave"], None)
                respostas.update(novas)
        except terminal.Voltar:
            if n == 0:
                raise
            n -= 1
            continue
        n += 1
    if com_entrada:  # o resumo só manda escolher Personalizar a quem veio do Recomendado
        for it in itens:
            it["_recomendado"] = escolha == "recomendado"
    return respostas


def perguntar(itens, entrada=None, saida=None):
    """As perguntas em ordem, com volta: ← (ou < no modo linha) refaz a anterior, com a resposta já
    dada como padrão. Na primeira, a volta só existe se o primeiro item traz "voltar_antes", e então
    sobe como terminal.Voltar para quem chamou refazer o lote de antes."""
    # stdin e stderr entram aqui, na chamada: no def pegariam o que existia na importacao
    entrada = sys.stdin if entrada is None else entrada
    saida = sys.stderr if saida is None else saida
    com_setas = terminal.disponivel(entrada, saida)
    if com_setas and itens and _usa_tela(itens):
        return _tela(itens, entrada, saida)
    itens = [it for it in itens if it["tipo"] != "destinos"]  # sem a tela, quem responde é a linha legada ou a flag
    voltar_antes = bool(itens and itens[0].get("voltar_antes"))
    respostas, n = {}, 0
    while n < len(itens):
        item = dict(itens[n], _pode_voltar=n > 0 or voltar_antes)
        if item["chave"] in respostas:  # voltou até aqui: a resposta dada vira o padrão
            item["padrao"] = respostas[item["chave"]]
        item = _com_ja_escolhidos(item, itens, respostas)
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
