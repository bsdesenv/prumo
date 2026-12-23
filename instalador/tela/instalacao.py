"""Tela da instalação: o texto que o instalar mostra, montado e impresso.

O resumo das escolhas, a lista de arquivos, a linha de cada etapa, a caixa da instalação que parou e as
pendências do --simular. O fim da instalação mora em fim.py. O que depende do estado do instalar (o kit, o motor das etapas, as
respostas já resolvidas, o que o git do projeto diz) chega por parâmetro; quem executa a ação, pergunta
à pessoa ou decide continua no instalar.py. A pergunta do ambiente (onde ficam a spec, a configuração do
agente e o resto) é só tela e mora aqui: o fluxo das perguntas segue em perguntas.py, que a chama.
"""
import os
import sys

from instalador import destinos as D
from instalador import item_destinos as ID
from instalador import modelos, passos, perguntas, problemas, respostas, terminal, ui
from instalador.tela.fim import aplicadas_do_kit, imprimir_passagem, linhas_do_opcional, passagem, sem_assistente


def falha(msg, codigo, problema=None):
    """O erro e o caso do catálogo. No terminal, o caso aparece no próprio erro (a causa e os passos);
    em pipe, a mensagem e a linha do roteiro, como sempre."""
    caso = problemas.por_id(problema) if problema else None
    if caso and ui.em_tty(sys.stderr):
        for linha in ui.bloco_erro(msg, caso.get("causa"), caso.get("resolver") or (), problemas.dica(problema),
                                   saida=sys.stderr):
            print(linha, file=sys.stderr)
        return codigo
    print(msg, file=sys.stderr)
    if problema:
        print("  roteiro: " + problemas.dica(problema), file=sys.stderr)
    return codigo


def uma_linha(texto):
    return " ".join(str(texto).split())


NOMES_AGENTE = modelos.NOMES
TROCAR_NA_TELA = "Quer trocar algo? Volte com ←."
TROCAR_NAS_FLAGS = ("Quer trocar algo? Rode de novo com a opção: --opcional, --modelo, --ambiente ou "
                    "--trava (instalar --help explica cada uma).")
SEM_MODELO = "o modelo que você já usa"


def usou_o_recomendado(r):
    """True quando o que o dev deu, no terminal ou por flag, é o recomendado: algum item dele foi respondido,
    e nenhum com outro valor. O que ficou no padrão, no kit.json ou sem resposta (o OpenCode, o git fora
    da raiz) não conta nem desfaz. r é o que o resolver devolve."""
    esperado = {respostas.MODELO + "claude." + papel: v
                for papel, v in respostas.RECOMENDADO_MODELO["claude"].items()}
    esperado.update(respostas.RECOMENDADO_GIT)
    dadas = [k for k in esperado if r["origem"].get(k) in ("tty", "flag") and r["valor"].get(k) is not None]
    return bool(dadas) and all(r["valor"][k] == esperado[k] for k in dadas)


def sem_modelo(valor, runtime):
    """True quando nenhum dos três papéis do assistente tem modelo."""
    return not any(valor.get(respostas.MODELO + runtime + "." + papel) for papel in modelos.PAPEIS)


def resumo_escolhas(r):
    """A caixa do que foi respondido, antes de escrever: agentes, módulos, ignore e trava."""
    valor = r["valor"]

    def sim_nao(chave):
        v = valor.get("opcionais." + chave)
        return "sim" if v is True else "nao" if v is False else "pendente"

    def tri(chave):
        v = valor.get(chave)
        return "sim" if v is True else "nao" if v is False else (v or "pendente")

    def do_assistente(chave, so_do_claude=False):
        """Extra que depende dos assistentes: sem eles, pendente; o que só o Claude tem, sem ele, "—"."""
        rts_ = valor.get("runtimes")
        if not rts_:
            return "pendente"
        return "—" if so_do_claude and "claude" not in rts_ else sim_nao(chave)

    linhas = [
        "agentes   " + (", ".join(valor.get("runtimes") or []) or "pendente"),
        "módulos   custo %s · rodapé %s · release %s"
        % (do_assistente("custo"), do_assistente("rodape", True), sim_nao("release")),
        # A escolha por grupo manda sobre o par legado: mostra o destino, não o ignorar e o versionar pendentes.
        ("git       %s · trava %s" % (D.rotulo(valor["destinos"]), tri("trava"))) if valor.get("destinos") else
        "git       ignorar %s · versionar %s · trava %s" % (
            valor.get("ignorar") or "pendente", valor.get("versionar") or "pendente", tri("trava")),
    ]
    rts = valor.get("runtimes") or []
    partes_modelos = []
    for runtime in respostas.RUNTIMES:
        if rts and runtime not in rts:
            continue
        por = []
        for papel in modelos.ESCADA[runtime]:
            v = valor.get(respostas.MODELO + runtime + "." + papel)
            sem = "=o que você já usa" if runtime == "opencode" else " pendente"
            por.append("%s=%s" % (papel, v) if isinstance(v, str) and v else papel + sem)
        partes_modelos.append(runtime + ": " + (SEM_MODELO if runtime == "opencode" and sem_modelo(valor, runtime)
                                                else " ".join(por)))
    linhas.append("modelos   " + (" · ".join(partes_modelos) if partes_modelos else "pendente"))
    if usou_o_recomendado(r):
        linhas.append(TROCAR_NAS_FLAGS)
    return ui.caixa("Resumo", linhas)


# --- A pergunta do ambiente: onde ficam a spec, os planos, a configuração do agente e as instruções ---

# Os textos do AC-2104 (o título, a prévia de cada atalho) moram no item_destinos.py, com o item da pergunta.
PERSONALIZADO, DEPOIS = ID.PERSONALIZADO, "depois"


def _form_personalizado(inicio, entrada, saida):
    """O personalizado: um destino por grupo, numa tela. A combinação recusada mostra a mensagem do
    contrato e não passa: a tela volta, com o que a pessoa pôs."""
    ordem = (D.PROJETO, D.MAQUINA, D.APARTE)  # a posição de cada destino no seletor de cada grupo
    linhas = []
    for g, caminhos in D.GRUPOS_PADRAO.items():
        lista = ", ".join(caminhos)
        linhas.append({"chave": g, "rotulo": D.ROTULOS_GRUPOS[g], "indice": ordem.index(inicio[g]),
                       "opcoes": [{"valor": D.PROJETO, "rotulo": "vai com o projeto",
                                   "efeito": "%s vai ao repositório: a equipe recebe pelo git." % lista},
                                  {"valor": D.MAQUINA, "rotulo": "só nesta máquina",
                                   "efeito": "%s fica fora do git, só nesta máquina." % lista},
                                  {"valor": D.APARTE, "rotulo": "num repositório à parte",
                                   "efeito": "%s ganha um git próprio, fora do projeto; enviar é escolha sua." % lista}]})

    def aviso(v):
        if v["spec"] == D.MAQUINA and v["planos"] == D.PROJETO:
            return D.RECUSADA
        if v["spec"] == D.APARTE and v["planos"] != D.APARTE:
            return D.RECUSADA_APARTE
        return ""

    def resumo(v):
        return "combinação recusada: escolha de novo" if aviso(v) else D.rotulo(v)

    while True:
        v = terminal.formulario("Ambiente de IA, parte por parte", linhas, entrada, saida, pode_voltar=True,
                                aviso=aviso, resumo=resumo, rotulo_feito="Ambiente")
        if not aviso(v):
            return v
        for linha in linhas:
            linha["indice"] = ordem.index(v[linha["chave"]])


def perguntar_ambiente(ignorar, versionar, entrada, saida, pode, anterior=None, item=None):
    """"Onde fica o ambiente de IA deste projeto?": os quatro atalhos, o Personalizado e decidir depois.
    ignorar e versionar são o par legado (o gravado ao reabrir, ou o recomendado): ele escolhe onde o
    seletor começa, e um par que nenhum atalho cobre aparece como "Personalizado: ...". anterior são os
    destinos que a pessoa já deu nesta rodada (voltou até aqui): valem mais que o par. item é o da
    pergunta: diz se ela ficou para depois e se há destino gravado. Devolve
    {grupo: destino}, ou None se a pessoa deixa para depois; ← levanta terminal.Voltar."""
    legado = (D.rotulo(anterior) if anterior else D.do_legado(ignorar, versionar, None, [])
              if ignorar in respostas.IGNORAR and versionar in respostas.VERSIONAR else None)
    atalho = next((n for n in D.ATALHOS if D.ROTULOS[n] == legado), None)
    previa = {n: list(ID.PREVIA[n]) for n in ID.PREVIA}
    item = item or {}
    if item.get("equipe") and not item.get("_sem_entrada"):
        previa["aparte"].append(ID.JA_CRIADO)
    previa[DEPOIS] = [perguntas.FICA if item.get("gravado") else perguntas.DEPOIS]
    opcoes = [{"valor": n, "rotulo": D.ROTULOS[n], "dica": ID.DICA[n]} for n in D.ATALHOS]
    opcoes += [{"valor": PERSONALIZADO, "rotulo": "Personalizado",
                "dica": legado if legado and not atalho else "você escolhe parte por parte",
                "resposta": legado if legado and not atalho else "Personalizado"},
               {"valor": DEPOIS, "rotulo": "decidir depois"}]
    valores = [o["valor"] for o in opcoes]
    adiado = item.get("chave") in item.get("depois", ())
    indice = valores.index(DEPOIS if adiado else atalho or (PERSONALIZADO if legado else "spec"))
    ajuda = ID.AJUDA + ["Dá para mudar depois: o instalar com --reconfigurar."]
    while True:
        antes = terminal.marca()
        escolha = terminal.selecionar(ID.TITULO, opcoes, indice, entrada, saida, ajuda, pode_voltar=pode,
                                      previa=previa, rotulo_feito="Ambiente")
        if escolha in D.ATALHOS:
            return dict(D.ATALHOS[escolha])
        if escolha != PERSONALIZADO:
            return None
        try:
            return _form_personalizado(anterior or D.ATALHOS[atalho or "spec"], entrada, saida)
        except terminal.Voltar:  # ← na tela do personalizado volta aos atalhos, no Personalizado
            terminal.apagar_desde(antes)
            indice = valores.index(PERSONALIZADO)


def contador_copias(acoes):
    """(índice, total) de cada ação copia, pela ordem em que aparecem."""
    total = sum(1 for a in acoes if a["tipo"] == "copia")
    indices, n = {}, 0
    for a in acoes:
        if a["tipo"] == "copia":
            n += 1
            indices[id(a)] = (n, total)
    return indices, total


# O estado de uma ação na tela: o glifo diz o que aconteceu, e só a pendência de verdade leva "!".
ESTADOS = {"feito": "ok", "ja": "ja", "pendente": "aviso", "plano": "plano", "erro": "erro"}


LIMITE_PECAS = 8  # peças pendentes do atualizar listadas uma a uma; o resto vira uma linha


def pendencias_do_atualizar(atualizar):
    """O que o atualizar deixou pendente, pelo resultado dele: uma pendência por peça, com o caminho
    e o estado (que é o id do roteiro, quando o catálogo o tem), e os avisos. Sem nada disso, o
    motivo que ele deu; nunca a primeira linha do texto, que é o cabeçalho."""
    comando = problemas.comando("o %s atualizar diz o que fazer" % problemas.NPX)
    pecas = atualizar.get("pendentes") or []
    itens = []
    escolha = problemas.comando("a peça do kit foi editada neste projeto e ficou como está; o %s "
                                "atualizar --aplicar, num terminal, pergunta se troca pela do kit" % problemas.NPX)
    for p in pecas[:LIMITE_PECAS]:
        texto = escolha if p["estado"] in ("editada", "sobra") else "%s: %s" % (p["estado"], comando)
        item = {"categoria": "atualização", "onde": p["caminho"], "texto": texto}
        if problemas.por_id(p["estado"]):
            item["problema"] = problemas.por_id(p["estado"])["id"]
        itens.append(item)
    if len(pecas) > LIMITE_PECAS:
        itens.append({"categoria": "atualização", "onde": "atualizar",
                      "texto": "mais %d peça(s) pendentes: %s" % (len(pecas) - LIMITE_PECAS, comando)})
    for aviso in atualizar.get("avisos") or []:
        itens.append({"categoria": "atualização", "onde": "atualizar", "texto": "%s (%s)" % (uma_linha(aviso), comando)})
    if not itens:
        motivo = atualizar.get("motivo") or "saiu %s" % atualizar.get("codigo")
        itens.append({"categoria": "atualização", "onde": "atualizar", "texto": "%s: %s" % (uma_linha(motivo), comando)})
    return itens


def linha_de_etapa(acao, texto, estado, copias, proj=None):
    """As linhas de uma ação: ✓ escrita agora, · já estava, ! pendente, ○ no plano, ✗ falhou. A
    cópia leva a barra só na execução, com a contagem uma vez. Valor longo continua alinhado."""
    if acao["tipo"] == "copia":
        rotulo = "copia"
        valor = acao["destino"]
        if estado != "plano" and copias and id(acao) in copias:
            n, total = copias[id(acao)]
            valor = "%s  %s" % (valor, ui.barra(n, total, 10))
    elif acao["tipo"] == "atualizar":
        rotulo = "peças do kit"
        valor = "%d arquivo(s)" % acao.get("arquivos", len(acao.get("previstas", [])))
    else:
        rotulo = texto.split(" ", 1)[0]
        valor = texto.split(" ", 1)[1] if " " in texto else ""
        if proj and valor.startswith(proj + os.sep):  # o caminho do projeto sai relativo
            valor = valor[len(proj) + 1:]
    return ui.etapas([{"tipo": ESTADOS[estado], "rotulo": rotulo, "valor": valor}])


def imprimir_plano(acoes, motor, proj):
    """O plano, com o mesmo texto do --simular e do resumo do TTY: o que se simula é o que se faz."""
    if not acoes:
        print("nada a fazer")
        return
    print(ui.destaque("Plano"))
    copias, _ = contador_copias(acoes)
    for acao, texto in zip(acoes, motor[0].descrever(acoes)):
        for linha in linha_de_etapa(acao, texto, "plano", copias, proj):
            print("  " + linha)
        if acao["tipo"] == "atualizar":
            for destino in acao.get("previstas", []):
                print("      " + destino)


def dica_pendencias(pendencias):
    """O roteiro do primeiro caso reconhecível; sem caso conhecido, a lista inteira."""
    mapa = [
        ("--etapa modelos", "modelo-pendente"),
        ("--modelo ", "modelo-pendente"),
        ("--opcional", "opcional-pendente"),
        ("--anterior", "anterior"),
        ("git init", "git-init"),
        ("core.hooksPath", "hooks-path"),
        ("apague o arquivo", "sobra"),
        ("fora de --runtimes", "sobra"),
    ]
    ids = []
    for p in pendencias:
        if p.get("problema") and p["problema"] not in ids:  # o id que a pendência já traz
            ids.append(p["problema"])
            continue
        texto = p.get("texto") or ""
        for marca, pid in mapa:
            if marca in texto and pid not in ids:
                ids.append(pid)
    if not ids:
        return problemas.dica()
    if len(ids) == 1:
        return problemas.dica(ids[0])
    return problemas.dica() + "\n           ids: " + ", ".join(ids)  # como no remover: duas linhas curtas


def imprimir_falha(resultado, kit):
    """A caixa da instalação que parou numa ação: o que já foi aplicado, a ação e o motivo."""
    falha_acao = resultado["falhou"][0]
    feitas = len(resultado["feito"])
    linhas = [ui.ok("✓ %d ação(ões) aplicadas antes da falha" % feitas) if feitas
              else ui.aviso("nada foi aplicado antes da falha"),
              ui.erro("✗ %s: %s" % (falha_acao["texto"], falha_acao["motivo"])),
              "O que foi aplicado fica. Resolva o motivo e rode de novo: o instalador refaz só o que falta.",
              ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(kit))]
    for linha in ui.caixa("Instalação interrompida", linhas):
        print(linha)
    print(ui.fraco("  roteiro: " + problemas.dica(problemas.da_falha(falha_acao))))


def grupos_de_pendencias(pendencias, dev):
    """(de quem, pendências) dos grupos que têm item: o do agente e o do dev, chamado como `dev`."""
    do_agente, do_dev = passos.repartir(pendencias)
    return [(quem, lista) for quem, lista in (("o agente", do_agente), (dev, do_dev)) if lista]


def mostrar_pendencias(pendencias, opcional=None):
    """As pendências e, depois delas, o opcional, para o --simular. Em pipe quem lê é o agente: o outro
    grupo é "o dev"."""
    if pendencias:
        for quem, lista in grupos_de_pendencias(pendencias, "o dev"):
            print("  " + ui.aviso("! %d pendência(s) para %s:" % (len(lista), quem)))
            for linha in ui.pendencias(lista, largura=max(20, ui.largura() - 2)):
                print("  " + ui.aviso(linha))
        print(ui.fraco("  roteiro: " + dica_pendencias(pendencias)))
    else:
        print("  " + ui.ok("✓ nada pendente"))
    if opcional:
        for linha in linhas_do_opcional(opcional, 2, ui.largura()):
            print(linha)


# --- O terminal: o fio do resumo ao peso ----------------------------------------------------------
# Em pipe e no --simular sem terminal, a saída de cima continua igual: é dela que o roteiro do agente lê
# as pendências e a frase. No terminal, a pessoa vê o resumo em português, os arquivos por pasta, uma
# linha por fase e o fechamento com só o que é dela.

def rotulo_destino(destino, proj):
    """O destino como a pessoa lê: relativo ao projeto, com ~ fora dele."""
    if destino.startswith(proj + os.sep):
        return destino[len(proj) + 1:]
    return ui.curto(destino) if os.path.isabs(destino) else destino


def destinos(acoes, proj):
    """(projeto, memoria): o que o plano cria no projeto e fora dele (a memória do agente), como pares
    (destino, arquivos). Só conta o que ainda não existe; a peça que é pasta conta os arquivos dela."""
    no_projeto, fora = [], []
    for a in acoes:
        if a["tipo"] == "copia":
            if not os.path.lexists(os.path.join(proj, a["destino"])):
                no_projeto.append((rotulo_destino(a["destino"], proj), 1))
        elif a["tipo"] == "kitjson":
            caminho = respostas.kit_json_path(proj)
            if not os.path.lexists(caminho):
                no_projeto.append((os.path.relpath(caminho, proj), 1))
        elif a["tipo"] == "atualizar":
            faltam = a.get("faltam") or {}
            for d in a.get("previstas", []):
                par = (rotulo_destino(d, proj), faltam.get(d, 1))
                if par[1]:
                    (fora if os.path.isabs(d) and not d.startswith(proj + os.sep) else no_projeto).append(par)
    return no_projeto, fora


def _soma(pares):
    return sum(n for _, n in pares)


def _da_previsao(previsao, proj):
    """"Ver os arquivos" num projeto que já tem o prumo: o que o resumo conta, pelas mesmas listas."""
    linhas = []
    registro = [os.path.relpath(respostas.kit_json_path(proj), proj).replace(os.sep, "/")] if previsao["anota"] else []
    secoes = [(verbo, previsao["arquivos"][chave]) for chave, verbo in
              (("mudam", "atualizar"), ("novos", "criar"), ("saem", "apagar"))] + [("anotar a versão", registro)]
    for verbo, caminhos in secoes:
        if caminhos:
            linhas.append(ui.trilho("%s  %s" % (verbo, ui.fraco(ui.plural(len(caminhos), "arquivo")))))
            linhas += [ui.trilho("  " + ui.fraco(rotulo_destino(c, proj))) for c in caminhos]
    return linhas or [ui.trilho("nenhum arquivo do kit muda")]


def arquivos_agrupados(acoes, proj, completo=False, previsao=None):
    """Os arquivos do plano por pasta de cima, com a contagem; completo, com cada um embaixo (a peça
    que é pasta aparece uma vez, com quantos arquivos leva). Com a previsao de um projeto já instalado, a lista
    completa é a dela."""
    if completo and previsao:
        return _da_previsao(previsao, proj)
    no_projeto, fora = destinos(acoes, proj)
    grupos = {}
    for d, n in no_projeto:
        cabeca = d.split("/", 1)[0] + ("/" if "/" in d else "")
        grupos.setdefault(cabeca, []).append((d, n))
    if fora:
        grupos["memória do agente"] = fora
    largura_nome = max([len(g) for g in grupos] or [0])
    linhas = []
    for nome in sorted(grupos, key=lambda g: (g == "memória do agente", g)):
        linhas.append(ui.trilho("%-*s  %s" % (largura_nome, nome, ui.fraco(ui.plural(_soma(grupos[nome]), "arquivo")))))
        if completo:
            linhas += [ui.trilho("  " + ui.fraco(d + (" (%s)" % ui.plural(n, "arquivo") if n > 1 else "")))
                       for d, n in sorted(grupos[nome])]
    return linhas


def _o_que_muda(previsao):
    """(o que vai acontecer com o prumo que já está no projeto, o que fica como está)."""
    para = previsao["para"]
    if not previsao["escreve"]:
        if previsao["ficam"] or previsao["esperam"]:
            return ("o prumo não tem o que atualizar: o que difere da %s você editou, e fica como está" % para), []
        return "o prumo já está em dia, na %s" % para, []
    partes = []
    for chave, verbo in (("mudam", "atualizar"), ("novos", "criar"), ("saem", "apagar")):
        n = previsao[chave]
        if n:  # só a primeira parte diz o que se conta
            quantos = ui.plural(n, "arquivo") + " do kit" if not partes else str(n)
            if chave == "saem":
                quantos += " que saiu" if n == 1 else " que saíram"
            partes.append(verbo + " " + quantos)
    de = previsao["de"]
    versoes = "" if de == para else (", da %s para a %s" % (de, para) if de else ", para a %s" % para)
    if partes:
        texto = "vai " + perguntas._lista(partes) + versoes
    elif previsao["atualiza"]:
        texto = "nenhum arquivo do kit muda; vai anotar a %s no projeto" % para
    else:
        texto = "nenhum arquivo do kit muda; vai gravar o que falta das escolhas e da configuração"
    mexe = previsao["mudam"] or previsao["saem"] or previsao["ficam"]
    fica = ["o que você editou fica como está" if mexe else "nada do que já existe é sobrescrito"]
    if previsao["esperam"]:
        n = previsao["esperam"]
        fica.append("%s junto, por %s a um que você editou"
                    % (ui.plural(n, "arquivo espera", "arquivos esperam"), "estar ligado" if n == 1 else "estarem ligados"))
    return texto, fica


def resumo_tela(r, acoes, proj, resolvidos, aviso_opencode, pergunta=False, previsao=None):
    """O que vai acontecer, em português: agentes, extras, modelos e git, com os nomes das perguntas,
    e quantos arquivos novos vão ser escritos. No projeto já instalado, previsao (de previsao.prever) traz
    os números: o que muda no kit que está lá, ou que ele já está em dia. O que ficou para depois diz
    "decidir depois". Os modelos
    resolvidos (a forma que a ação modelos leva) e o aviso do OpenCode 2.x, pronto ou None, vêm do
    instalar, que os calcula. Com o recomendado, fecha com a linha de como trocar: pergunta diz se quem
    lê ainda pode voltar às perguntas."""
    valor = r["valor"]
    rts = valor.get("runtimes") or []
    col = max(20, ui.largura() - ui.RECUO - 10)
    linhas = [ui.passo_feito("Resumo")]

    def campo(nome, texto):
        quebras = ui.envolver(texto, largura=col)
        linhas.append(ui.trilho("%-10s%s" % (nome, quebras[0])))
        linhas.extend(ui.trilho(" " * 10 + q) for q in quebras[1:])

    campo("agentes", ", ".join(NOMES_AGENTE.get(x, x) for x in rts) or "decidir depois")
    extras = [perguntas.ROTULO_EXTRA[k] for k in ("custo", "rodape", "release")
              if valor.get("opcionais." + k) is True and (k != "rodape" or "claude" in rts)]
    campo("extras", perguntas._lista(extras))
    for n, runtime in enumerate(x for x in respostas.RUNTIMES if x in rts):
        partes = []
        for papel in modelos.ESCADA[runtime]:
            v = valor.get(respostas.MODELO + runtime + "." + papel)
            degrau = modelos.nome_degrau(runtime, papel)
            partes.append("%s %s" % (degrau, v) if v else
                          "%s: %s" % (degrau, "o que você já usa" if runtime == "opencode" else "decidir depois"))
        texto = SEM_MODELO if runtime == "opencode" and sem_modelo(valor, runtime) else " · ".join(partes)
        campo("modelos" if n == 0 else "", NOMES_AGENTE[runtime] + ": " + texto)
    if respostas.raiz_git(proj) == proj:
        trava = valor.get("trava") if valor.get("trava") is not None else "pendente"
        if valor.get("destinos"):  # a escolha por grupo manda: o destino de cada grupo, e a trava à parte
            campo("git", D.rotulo(valor["destinos"]) + " · " + perguntas._texto_git(None, None, trava))
        else:
            campo("git", perguntas._texto_git(valor.get("ignorar") or "pendente", valor.get("versionar") or "pendente",
                                              trava))
    else:
        campo("git", "sem repositório na raiz: fica para depois")
    linhas.append(ui.trilho())
    largura_fim = max(20, ui.largura() - ui.RECUO)
    if previsao:
        texto, fica = _o_que_muda(previsao)
        linhas.extend(ui.trilho(q) for q in ui.envolver(texto, largura=largura_fim))
        linhas.extend(ui.trilho(ui.fraco(q)) for f in fica for q in ui.envolver(f, largura=largura_fim))
    else:
        no_projeto, fora = destinos(acoes, proj)
        if no_projeto or fora:
            texto = ui.plural(_soma(no_projeto), "arquivo") + " no projeto" if no_projeto else "nada novo no projeto"
            if fora:
                texto += ", " + ui.plural(_soma(fora), "arquivo").split(" ", 1)[0] + " na memória do agente"
            resto = "nada do que já existe é sobrescrito"
        else:
            texto, resto = "nada novo no projeto", ""
        linhas.append(ui.trilho(ui.fraco("vai escrever  ") + texto))
        if resto:
            linhas.extend(ui.trilho(" " * 14 + ui.fraco(q))
                          for q in ui.envolver(resto, largura=max(20, ui.largura() - ui.RECUO - 14)))
    # "Voltar e corrigir" só troca o que se pergunta: com algum modelo vindo de flag, o aviso traz o comando
    volta = pergunta and not any(r["origem"].get(respostas.MODELO + runtime + "." + papel) == "flag"
                                 for runtime, por in resolvidos.items() for papel in por)
    for aviso_modelo in modelos.avisos(resolvidos, volta):
        linhas.extend(ui.trilho(ui.aviso(q))
                      for q in ui.envolver("! " + aviso_modelo, recuo=2, largura=col + 10))
    if aviso_opencode:
        linhas.extend(ui.trilho(ui.aviso(q)) for q in ui.envolver("! " + aviso_opencode, recuo=2, largura=col + 10))
    if usou_o_recomendado(r):
        linhas.extend(ui.trilho(ui.fraco(q)) for q in ui.envolver(TROCAR_NA_TELA if pergunta else TROCAR_NAS_FLAGS,
                                                                  largura=col + 10))
    return linhas


def valor_fase(nome, grupo, feitos, proj, resultado):
    """O que a fase deixou pronto, em poucas palavras; vazio quando nada foi escrito."""
    if nome == "o que o git ignora":
        arquivos = sorted({".git/info/exclude" if a.get("arquivo", "").endswith(os.sep + "exclude")
                           else rotulo_destino(a.get("arquivo", ""), proj) for a in feitos})
        return " · ".join(arquivos)
    if nome == "arquivos do projeto":
        partes = ["o registro das escolhas (kit.json)"] if any(a["tipo"] == "kitjson" for a in feitos) else []
        n = sum(1 for a in feitos if a["tipo"] == "copia")
        if n:
            partes.append(ui.plural(n, "arquivo"))
        return " e ".join(partes)
    if nome == "arquivos do kit":
        n = aplicadas_do_kit(resultado.get("atualizar"))
        return ui.plural(n, "arquivo") if n else ""
    if nome == "modelos dos agentes":
        linhas = (resultado.get("modelos") or {}).get("feito") or []
        nomes = sorted({l.rsplit(" ", 1)[-1] for l in linhas if ": model " in l})
        return " · ".join(nomes)
    return "ligada nesta máquina (core.hooksPath)" if feitos else ""


def simular_tela(acoes, proj, pend, kit, runtimes, opcional=None):
    """O --simular no terminal: os arquivos por pasta, as pendências inteiras (é o diagnóstico) e a
    frase no peso. As pendências (`pend`) vêm do instalar, que as deduz do estado do projeto."""
    for linha in arquivos_agrupados(acoes, proj):
        print(linha)
    print(ui.trilho())
    if pend:
        for quem, lista in grupos_de_pendencias(pend, "você"):
            print(ui.trilho(ui.aviso("! " + ui.plural(len(lista), "pendência") + " para %s:" % quem)))
            for linha in ui.pendencias(lista, largura=max(20, ui.largura() - ui.RECUO - 2)):
                print(ui.trilho("  " + linha))
        primeira, *resto = [p.strip() for p in dica_pendencias(pend).split("\n")]
        print(ui.trilho(ui.fraco("roteiro: " + primeira)))
        for parte in resto:  # os ids vão na corda também, cada linha pintada por inteiro
            print(ui.trilho(ui.fraco("         " + parte)))
    else:
        print(ui.trilho(ui.ok("✓") + " nada pendente"))
    if opcional:
        for linha in linhas_do_opcional(opcional, 0, ui.largura() - ui.RECUO):
            print(ui.trilho(linha))
    print(ui.trilho())
    imprimir_passagem(*passagem(proj, "Para o agente continuar, cole:", kit, True,
                                completa=sem_assistente(runtimes)))
