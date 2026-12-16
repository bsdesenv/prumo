"""Tela da instalação: o texto que o instalar mostra, montado e impresso.

O resumo das escolhas, a lista de arquivos, a linha de cada etapa, as caixas do fim, as pendências e a
frase de passagem para o agente. O que depende do estado do instalar (o kit, o motor das etapas, as
respostas já resolvidas, o que o git do projeto diz) chega por parâmetro; quem executa a ação, pergunta
à pessoa ou decide continua no instalar.py. A pergunta do ambiente (onde ficam a spec, a configuração do
agente e o resto) é só tela e mora aqui: o fluxo das perguntas segue em perguntas.py, que a chama.
"""
import os
import re
import sys

from instalador import destinos as D
from instalador import item_destinos as ID
from instalador import modelos, perguntas, problemas, respostas, terminal, ui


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


NOMES_AGENTE = {"claude": "Claude Code", "opencode": "OpenCode"}


def resumo_escolhas(r):
    """A caixa do que foi respondido, antes de escrever: agentes, módulos, ignore e trava."""
    valor = r["valor"]

    def sim_nao(chave):
        v = valor.get("opcionais." + chave)
        return "sim" if v is True else "nao" if v is False else "pendente"

    def tri(chave):
        v = valor.get(chave)
        return "sim" if v is True else "nao" if v is False else (v or "pendente")

    def do_claude(chave):
        """Custo e rodapé só existem no Claude: sem ele nos runtimes, "—"; sem runtimes, pendente."""
        rts_ = valor.get("runtimes")
        if not rts_:
            return "pendente"
        return sim_nao(chave) if "claude" in rts_ else "—"

    linhas = [
        "agentes   " + (", ".join(valor.get("runtimes") or []) or "pendente"),
        "módulos   custo %s · rodapé %s · release %s"
        % (do_claude("custo"), do_claude("rodape"), sim_nao("release")),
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
        for papel in modelos.PAPEIS:
            v = valor.get(respostas.MODELO + runtime + "." + papel)
            por.append("%s=%s" % (papel, v) if isinstance(v, str) and v else papel + " pendente")
        partes_modelos.append(runtime + ": " + " ".join(por))
    linhas.append("modelos   " + (" · ".join(partes_modelos) if partes_modelos else "pendente"))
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
                                   "efeito": "%s vai a um repositório à parte, sem remoto até você escolher."
                                   % lista}]})

    def aviso(v):
        if v["spec"] == D.MAQUINA and v["planos"] == D.PROJETO:
            return D.RECUSADA
        if v["spec"] == D.APARTE and v["planos"] != D.APARTE:
            return D.RECUSADA_APARTE
        return ""

    def resumo(v):
        return "combinação recusada: escolha de novo" if aviso(v) else D.rotulo(v)

    while True:
        v = terminal.formulario("Ambiente de IA, grupo por grupo", linhas, entrada, saida, pode_voltar=True,
                                aviso=aviso, resumo=resumo, rotulo_feito="Ambiente")
        if not aviso(v):
            return v
        for linha in linhas:
            linha["indice"] = ordem.index(v[linha["chave"]])


def perguntar_ambiente(ignorar, versionar, entrada, saida, pode, anterior=None):
    """"Onde fica o ambiente de IA deste projeto?": os quatro atalhos, o Personalizado e decidir depois.
    ignorar e versionar são o par legado (o gravado ao reabrir, ou o recomendado): ele escolhe onde o
    seletor começa, e um par que nenhum atalho cobre aparece como "Personalizado: ...". anterior são os
    destinos que a pessoa já deu nesta rodada (voltou até aqui): valem mais que o par. Devolve
    {grupo: destino}, ou None se a pessoa deixa para depois; ← levanta terminal.Voltar."""
    legado = (D.rotulo(anterior) if anterior else D.do_legado(ignorar, versionar, None, [])
              if ignorar in respostas.IGNORAR and versionar in respostas.VERSIONAR else None)
    atalho = next((n for n in D.ATALHOS if D.ROTULOS[n] == legado), None)
    previa = {n: list(ID.PREVIA[n]) for n in ID.PREVIA}
    previa[DEPOIS] = [perguntas.DEPOIS]
    for n in ("spec", "maquina"):
        previa[n].append("Para desfazer: o instalar com --ambiente junto.")
    opcoes = [{"valor": n, "rotulo": D.ROTULOS[n], "dica": ID.DICA[n]} for n in D.ATALHOS]
    opcoes += [{"valor": PERSONALIZADO, "rotulo": "Personalizado",
                "dica": legado if legado and not atalho else "um destino por grupo",
                "resposta": legado if legado and not atalho else "Personalizado"},
               {"valor": DEPOIS, "rotulo": "decidir depois"}]
    valores = [o["valor"] for o in opcoes]
    indice = valores.index(atalho or (PERSONALIZADO if legado else "spec"))
    while True:
        escolha = terminal.selecionar(ID.TITULO, opcoes, indice, entrada, saida, pode_voltar=pode, previa=previa,
                                      rotulo_feito="Ambiente")
        if escolha in D.ATALHOS:
            return dict(D.ATALHOS[escolha])
        if escolha != PERSONALIZADO:
            return None
        try:
            return _form_personalizado(anterior or D.ATALHOS[atalho or "spec"], entrada, saida)
        except terminal.Voltar:  # ← na tela do personalizado volta aos atalhos, no Personalizado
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


def aplicadas_do_kit(atualizar):
    """Quantos arquivos o atualizar aplicou, do resultado que o main dele preenche."""
    return (atualizar or {}).get("aplicadas") or 0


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


def texto_frase(kit):
    """A frase de passagem. Pelo clone, com o caminho do kit. Pelo npm, com o comando que acha o kit,
    que vale mesmo depois de o npm limpar o cache onde o npx o pôs."""
    base = "Continue a instalação do ambiente de IA. "
    if problemas.CLONE:
        return base + "O kit está em " + kit
    return base + "O kit: " + problemas.NPX + " caminho"


def frase(kit):
    """A passagem para o agente, em destaque."""
    print(ui.destaque("Próximo passo — cole no agente:"))
    print("  " + ui.acento(texto_frase(kit)))


def dica_pendencias(pendencias):
    """O roteiro do primeiro caso reconhecível; sem caso conhecido, a lista inteira."""
    mapa = [
        ("--etapa modelos", "modelo-pendente"),
        ("--modelo ", "modelo-pendente"),
        ("--opcional", "opcional-pendente"),
        ("npm install em .opencode", "opencode-npm"),
        ("preço de cada modelo", "precos-ausente"),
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


def imprimir_resumo(resultado, pendencias, kit, com_frase=True):
    """A caixa final: o que ficou pronto, o que falta, a frase e a assinatura do kit."""
    linhas = []
    feitas, puladas = len(resultado["feito"]), len(resultado["pulado"])
    atualizar = resultado.get("atualizar")
    do_kit = aplicadas_do_kit(atualizar)
    partes = []
    if feitas:
        partes.append("%d ação(ões) aplicadas" % feitas)
    if do_kit:
        partes.append("peças do kit: %d arquivo(s) aplicados" % do_kit)
    if partes:
        item = ", ".join(partes)
        if puladas:
            item += "; %d já estavam no lugar (nada sobrescrito)" % puladas
        linhas.append(ui.ok("✓ " + item))
    else:
        linhas.append(ui.ok("✓ tudo em dia: nada foi escrito"))
    if atualizar is not None and atualizar.get("codigo") not in (0, None):
        linhas.append(ui.aviso("! peças do kit: o atualizar deixou pendência (na lista abaixo)"))
    if pendencias:
        linhas.append(ui.aviso("! %d pendência(s) para o agente:" % len(pendencias)))
        largura_pend = max(20, ui.largura() - 4)
        linhas += [ui.aviso(l) for l in ui.pendencias(pendencias, largura=largura_pend)]
    else:
        linhas.append(ui.ok("✓ nada pendente"))
    linhas.append(ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(kit)))
    for linha in ui.caixa("Instalação concluída", linhas):
        print(linha)
    if pendencias:
        print(ui.fraco("  roteiro: " + dica_pendencias(pendencias)))
    if com_frase:
        frase(kit)  # fora da caixa: a frase precisa ser copiada inteira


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


def mostrar_pendencias(pendencias):
    """Só as pendências, para o --simular."""
    if pendencias:
        print("  " + ui.aviso("! %d pendência(s) para o agente:" % len(pendencias)))
        for linha in ui.pendencias(pendencias, largura=max(20, ui.largura() - 2)):
            print("  " + ui.aviso(linha))
        print(ui.fraco("  roteiro: " + dica_pendencias(pendencias)))
    else:
        print("  " + ui.ok("✓ nada pendente"))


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
    """(projeto, memoria): o que o plano escreve no projeto e fora dele (a memória do agente), como
    pares (destino, arquivos); a peça que é pasta conta os arquivos dela."""
    no_projeto, fora = [], []
    for a in acoes:
        if a["tipo"] == "copia":
            no_projeto.append((rotulo_destino(a["destino"], proj), 1))
        elif a["tipo"] == "kitjson":
            no_projeto.append((os.path.relpath(respostas.kit_json_path(proj), proj), 1))
        elif a["tipo"] == "atualizar":
            contagens = a.get("contagens") or {}
            for d in a.get("previstas", []):
                par = (rotulo_destino(d, proj), contagens.get(d, 1))
                (fora if os.path.isabs(d) and not d.startswith(proj + os.sep) else no_projeto).append(par)
    return no_projeto, fora


def _soma(pares):
    return sum(n for _, n in pares)


def arquivos_agrupados(acoes, proj, completo=False):
    """Os arquivos do plano por pasta de cima, com a contagem; completo, com cada um embaixo (a peça
    que é pasta aparece uma vez, com quantos arquivos leva)."""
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


def resumo_tela(r, acoes, proj, resolvidos, aviso_opencode):
    """O que vai acontecer, em português: agentes, extras, modelos e git, com os nomes das perguntas,
    e quantos arquivos vão ser escritos. O que ficou para depois diz "decidir depois". Os modelos
    resolvidos (a forma que a ação modelos leva) e o aviso do OpenCode 2.x, pronto ou None, vêm do
    instalar, que os calcula."""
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
              if valor.get("opcionais." + k) is True and (k == "release" or "claude" in rts)]
    campo("extras", perguntas._lista(extras))
    for n, runtime in enumerate(x for x in respostas.RUNTIMES if x in rts):
        partes = []
        for papel in perguntas.ESCADA_CLAUDE:
            v = valor.get(respostas.MODELO + runtime + "." + papel)
            partes.append("%s %s %s" % (v, perguntas.ARTIGO_PAPEL[papel], perguntas.NOME_PAPEL[papel]) if v
                          else "%s: decidir depois" % perguntas.NOME_PAPEL[papel])
        campo("modelos" if n == 0 else "", NOMES_AGENTE[runtime] + ": " + " · ".join(partes))
    if respostas.raiz_git(proj) == proj:
        trava = valor.get("trava") if valor.get("trava") is not None else "pendente"
        if valor.get("destinos"):  # a escolha por grupo manda: o destino de cada grupo, e a trava à parte
            campo("git", D.rotulo(valor["destinos"]) + " · " + perguntas._texto_git(None, None, trava))
        else:
            campo("git", perguntas._texto_git(valor.get("ignorar") or "pendente", valor.get("versionar") or "pendente",
                                              trava))
    else:
        campo("git", "sem repositório na raiz: fica para depois")
    no_projeto, fora = destinos(acoes, proj)
    linhas.append(ui.trilho())
    if no_projeto or fora:
        texto = ui.plural(_soma(no_projeto), "arquivo") + " no projeto"
        if fora:
            texto += ", " + ui.plural(_soma(fora), "arquivo").split(" ", 1)[0] + " na memória do agente"
        linhas.append(ui.trilho(ui.fraco("vai escrever  ") + texto))
        linhas.append(ui.trilho(" " * 14 + ui.fraco("nada do que já existe é sobrescrito")))
    else:
        linhas.append(ui.trilho(ui.fraco("nada a escrever: o projeto está em dia")))
    for aviso_modelo in modelos.avisos(resolvidos):
        linhas.append(ui.trilho(ui.aviso("! " + aviso_modelo)))
    if aviso_opencode:
        linhas.append(ui.trilho(ui.aviso("! " + aviso_opencode)))
    return linhas


def valor_fase(nome, grupo, feitos, proj, resultado):
    """O que a fase deixou pronto, em poucas palavras; vazio quando nada foi escrito."""
    if nome == "ignore do git":
        arquivos = sorted({".git/info/exclude" if a.get("arquivo", "").endswith(os.sep + "exclude")
                           else rotulo_destino(a.get("arquivo", ""), proj) for a in feitos})
        return " · ".join(arquivos)
    if nome == "arquivos do projeto":
        partes = ["kit.json"] if any(a["tipo"] == "kitjson" for a in feitos) else []
        n = sum(1 for a in feitos if a["tipo"] == "copia")
        if n:
            partes.append(ui.plural(n, "instância", "instâncias"))
        return " e ".join(partes)
    if nome == "peças do kit":
        n = aplicadas_do_kit(resultado.get("atualizar"))
        return ui.plural(n, "arquivo") if n else ""
    if nome == "modelos dos agentes":
        linhas = (resultado.get("modelos") or {}).get("feito") or []
        nomes = sorted({l.rsplit(" ", 1)[-1] for l in linhas if ": model " in l})
        return " · ".join(nomes)
    return "core.hooksPath" if feitos else ""


def agrupar_pendencias(pendencias):
    """As pendências em dois grupos: as tarefas do agente, contadas por tipo, e as do usuário (git e
    trava), que aparecem uma a uma, com o comando."""
    tipos = {"documentos": 0, "arquivos": 0, "modulos": 0, "memoria": 0, "outras": 0}
    do_usuario = []
    for p in pendencias:
        categoria, texto, onde = p.get("categoria"), p.get("texto") or "", p.get("onde") or ""
        if categoria in ("git", "trava"):
            do_usuario.append(p)
        elif categoria == "módulo":
            tipos["modulos"] += 1
        elif categoria == "memória" or onde.endswith("precos.json"):
            tipos["memoria"] += 1
        elif categoria == "agente" and texto.startswith("escreva"):
            tipos["documentos"] += 1
        elif categoria == "agente" and texto.startswith("preencha"):
            tipos["arquivos"] += 1
        else:
            tipos["outras"] += 1
    return tipos, do_usuario


def fechamento_tela(resultado, pendencias, kit, runtimes, segundos):
    """O fim do fio: o que ficou pronto, o que o agente vai fazer (contado por tipo), o que é do usuário
    (com o comando) e, por último, o peso com a frase para colar no agente."""
    escritos = (sum(1 for t in resultado["feito"] if t.split(" ", 1)[0] in ("copia", "kit.json:"))
                + aplicadas_do_kit(resultado.get("atualizar")))
    tempo = ("%.1f s" % segundos).replace(".", ",")
    if resultado["feito"]:
        linhas = [ui.passo_feito("Instalado em " + tempo, ui.plural(escritos, "arquivo") + ", nada sobrescrito"
                                 if escritos else "nada sobrescrito")]
    else:
        linhas = [ui.passo_feito("Tudo em dia", "nada foi escrito")]
    tipos, do_usuario = agrupar_pendencias(pendencias)
    itens = [("escreve a spec/ e o " + ("CLAUDE.md" if "claude" in (runtimes or []) else "AGENTS.md"),
              tipos["documentos"], ("documento", "documentos")),
             ("preenche o que só o projeto sabe", tipos["arquivos"], ("arquivo", "arquivos")),
             ("decide os módulos do projeto", tipos["modulos"], ("módulo", "módulos")),
             ("anota a memória e os preços", tipos["memoria"], ("item", "itens")),
             ("cuida do resto do roteiro", tipos["outras"], ("tarefa", "tarefas"))]
    itens = [i for i in itens if i[1]]
    if itens:
        linhas += [ui.trilho(), ui.trilho("O agente termina lendo o seu projeto:")]
        largura_item = max(len(i[0]) for i in itens) + 3
        linhas += [ui.trilho("  %-*s%s" % (largura_item, rotulo, ui.fraco(ui.plural(n, *formas))))
                   for rotulo, n, formas in itens]
    if do_usuario:
        linhas += [ui.trilho(), ui.trilho("Falta você")]
        adiadas = [p for p in do_usuario if (p.get("texto") or "").startswith("Sem resposta")]
        if adiadas:
            linhas.append(ui.trilho(ui.aviso("!") + " decidir o que ficou para depois"))
            linhas.append(ui.trilho("  " + ui.acento(problemas.comando(problemas.NPX + " instalar"))
                                    + ui.fraco("  pergunta só isso")))
        col = max(20, ui.largura() - ui.RECUO - 2)
        for p in do_usuario:
            if p in adiadas:
                continue
            texto = " ".join((p.get("texto") or "").split())
            comando_git = re.search(r"`(git add [^`]+)`", texto)
            if comando_git:
                linhas.append(ui.trilho(ui.aviso("!") + " commitar o .gitignore, que ganhou as linhas do kit"))
                linhas.append(ui.trilho("  " + ui.acento(comando_git.group(1))))
                continue
            quebras = ui.envolver(texto, recuo=2, largura=col)
            linhas.append(ui.trilho(ui.aviso("!") + " " + ui._comandos_em_destaque(quebras[0])))
            linhas += [ui.trilho(ui._comandos_em_destaque(q)) for q in quebras[1:]]
    agente = ("o Claude Code ou o OpenCode" if {"claude", "opencode"} <= set(runtimes or [])
              else "o OpenCode" if "opencode" in (runtimes or []) else "o Claude Code")
    linhas += [ui.trilho(), ui.peso(ui.destaque("Abra %s nesta pasta e cole:" % agente)),
               " " * ui.RECUO + ui.acento(texto_frase(kit))]
    for linha in linhas:
        print(linha)


def simular_tela(acoes, proj, pend, kit):
    """O --simular no terminal: os arquivos por pasta, as pendências inteiras (é o diagnóstico) e a
    frase no peso. As pendências (`pend`) vêm do instalar, que as deduz do estado do projeto."""
    for linha in arquivos_agrupados(acoes, proj):
        print(linha)
    print(ui.trilho())
    if pend:
        print(ui.trilho(ui.aviso("! " + ui.plural(len(pend), "pendência") + " para o agente:")))
        for linha in ui.pendencias(pend, largura=max(20, ui.largura() - ui.RECUO - 2)):
            print(ui.trilho("  " + linha))
        primeira, *resto = [p.strip() for p in dica_pendencias(pend).split("\n")]
        print(ui.trilho(ui.fraco("roteiro: " + primeira)))
        for parte in resto:  # os ids vão na corda também, cada linha pintada por inteiro
            print(ui.trilho(ui.fraco("         " + parte)))
    else:
        print(ui.trilho(ui.ok("✓") + " nada pendente"))
    print(ui.trilho())
    print(ui.peso(ui.destaque("Para o agente continuar, cole:")))
    print(" " * ui.RECUO + ui.acento(texto_frase(kit)))
