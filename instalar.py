"""prumo instalar: respostas, etapas e pendências da instalação do ambiente de IA.

O main lê as flags, resolve as respostas com o kit.json e o terminal, planeja as ações das
etapas pedidas (ignorar, maquina, modelos, trava), mostra o plano antes de escrever no terminal,
executa (ou só descreve, com --simular) e fecha com o resumo, as pendências e a frase de
passagem para o agente. A apresentação é do instalador/ui.py: cor só em TTY, fora dele a mesma
árvore sem ANSI — a saída de máquina segue legível.
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import modelos, perguntas, problemas, respostas, terminal, ui, versao  # noqa: E402
from instalador.borda.fonte import ler_manifesto  # noqa: E402
from instalador.nucleo.caminhos import caminho_mem  # noqa: E402

SIM_NAO = {"sim": True, "nao": False}
EXEMPLOS = f"""exemplos:
  {problemas.NPX} instalar --projeto ../meu-projeto --runtimes claude
  {problemas.NPX} instalar --runtimes claude,opencode --opcional release=nao
  {problemas.NPX} instalar --etapa ignorar --ignorar maquina
  {problemas.NPX} instalar --etapa modelos --modelo claude:leve=haiku --modelo opencode:principal=google/gemini-x
  {problemas.NPX} instalar --recomendado
  {problemas.NPX} instalar --simular --sem-perguntas --runtimes claude
"""


def montar_parser(catalogo):
    chaves = "\n".join(f"  {chave:<24}{info.get('descricao', '')}" for chave, info in catalogo.items())
    p = argparse.ArgumentParser(
        prog="prumo instalar",
        description="Instala o ambiente de IA no projeto. Pergunta só o que a flag e o kit.json não responderam.",
        epilog=f"{EXEMPLOS}\nchaves de --opcional, com o que liga:\n{chaves}",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--projeto", default=".", metavar="DIR", help="pasta do projeto; padrão: a atual")
    p.add_argument("--etapa", action="append", choices=respostas.ETAPAS,
                   help="ignorar, maquina, modelos ou trava; repetível; padrão: as quatro")
    p.add_argument("--runtimes", metavar="LISTA", help="claude, OpenCode (opencode) ou os dois, separados por vírgula")
    p.add_argument("--modelo", action="append", metavar="HARNESS:PAPEL=ID",
                   help="o modelo de um papel num harness (principal, leve ou pleno); repetível")
    p.add_argument("--opcional", action="append", metavar="CHAVE=sim|nao",
                   help="liga ou desliga uma chave do catálogo; repetível")
    p.add_argument("--ignorar", choices=respostas.IGNORAR, help="como ignorar o material de IA no git")
    p.add_argument("--versionar", choices=respostas.VERSIONAR,
                   help="o que vai ao repositório: nenhum, spec (spec/), docs (docs/) ou ambos")
    p.add_argument("--trava", choices=("sim", "nao"), help="ativa ou não a trava do commit")
    p.add_argument("--reconfigurar", action="store_true",
                   help="reabre as escolhas gravadas: pergunta de novo, com a resposta atual como padrão")
    p.add_argument("--anterior", choices=("resolvido",), help="o ambiente anterior já foi redistribuído")
    p.add_argument("--simular", action="store_true", help="não escreve nada e nunca pergunta")
    p.add_argument("--sem-perguntas", action="store_true", help="nunca pergunta no terminal")
    p.add_argument("--recomendado", action="store_true",
                   help="instala o recomendado sem perguntar: os extras padrão, os modelos do Claude "
                        "(opus, sonnet, haiku) e o git (configuração da IA só nesta máquina, spec/ no git, "
                        "trava ligada); o resumo imprime os valores")
    # O atualizar reabre as escolhas por aqui: a frase de passagem para o agente não cabe no meio dele.
    p.add_argument("--pelo-atualizar", action="store_true", help=argparse.SUPPRESS)
    return p


def tem_terminal():
    """TTY é stdin e stderr num terminal: só então dá para perguntar."""
    try:
        return sys.stdin.isatty() and sys.stderr.isatty()
    except (AttributeError, ValueError):
        return False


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


def modulos_do_motor():
    """Os módulos das etapas importados só depois das validações da linha de comando."""
    from instalador import acoes, copias, git, pendencias, perguntas
    return acoes, copias, git, pendencias, perguntas


def kit_modificado():
    """As peças do manifesto e os templates das instâncias alterados no kit, como o atualizar.py
    recusa antes de aplicar. O instalar copia instâncias antes; sem esta checagem, a cópia suja
    viraria editada no projeto. Falha fechada: quando não dá para conferir, levanta OSError ou
    ValueError, e o instalar recusa."""
    spec = importlib.util.spec_from_file_location("atualizar_kit_check",
                                                  os.path.join(KIT, "atualizar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.sujas(com_instancias=True) if modulo.GIT else modulo.alteradas()


def kit_json_ilegivel(proj):
    """O kit.json existe, mas não é um objeto JSON que o atualizar.py saiba preservar."""
    caminho = respostas.kit_json_path(proj)
    if not os.path.exists(caminho):
        return False
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return True
    return not isinstance(dados, dict)


def montar_ctx(kit, proj, manifesto, respostas_resolvidas):
    return {"kit": kit, "proj": proj, "manifesto": manifesto,
            "respostas": respostas_resolvidas, "git": respostas.raiz_git(proj), "mem": caminho_mem(proj)}


def modelos_resolvidos(valor):
    """Os modelos resolvidos para os runtimes da lista, na forma que a ação modelos leva.
    Papel sem resposta (ou runtime fora da lista) não entra: pendente não se grava."""
    rts = valor.get("runtimes") or []
    out = {}
    for runtime in respostas.RUNTIMES:
        if runtime not in rts:
            continue
        por = {}
        for papel in modelos.PAPEIS:
            v = valor.get(respostas.MODELO + runtime + "." + papel)
            if isinstance(v, str) and v:
                por[papel] = v
        if por:
            out[runtime] = por
    return out


def origens_dos_modelos(origem, escolhidos):
    """A origem de cada modelo resolvido, para a ação saber se pode trocar o que já existe.
    Só flag e tty são resposta explícita; kit.json e padrão respeitam o model do projeto."""
    out = {}
    for runtime, por in escolhidos.items():
        da_origem = {}
        for papel in por:
            da_origem[papel] = origem.get(respostas.MODELO + runtime + "." + papel)
        out[runtime] = da_origem
    return out


def planejar(ctx, etapas, motor):
    copias, igit = motor[1], motor[2]
    acoes = []
    if "ignorar" in etapas:
        da_etapa, _ = igit.planejar(ctx, "ignorar")
        acoes.extend(da_etapa)
    dados = respostas.gravaveis(ctx["respostas"])
    if dados:
        acoes.append({"tipo": "kitjson", "dados": dados})
    if "maquina" in etapas:
        acoes.extend(copias.planejar(ctx))
    if "modelos" in etapas:  # depois das cópias: os agentes têm de existir para receber o model
        escolhidos = modelos_resolvidos(ctx["respostas"]["valor"])
        if escolhidos:
            acoes.append({"tipo": "modelos", "modelos": escolhidos,
                          "origens": origens_dos_modelos(ctx["respostas"]["origem"], escolhidos)})
    if "trava" in etapas:
        da_etapa, _ = igit.planejar(ctx, "trava")
        acoes.extend(da_etapa)
    return acoes


def uma_linha(texto):
    return " ".join(str(texto).split())


def cabecalho(proj, simular, tela, reconfigurar=False, embutido=False):
    """No terminal, o topo do fio e a verificação do projeto, antes de qualquer pergunta; chamado pelo
    atualizar (embutido), nada: o fio já começou nele. Em pipe, a linha com a versão e a operação, e o
    projeto."""
    if tela and embutido:
        return
    if tela:
        print(ui.linha_de_abertura(versao.do_kit(KIT), "instalação do ambiente de IA"))
        print(ui.trilho())
        for linha in verificar_projeto(proj, simular, reconfigurar):
            print(linha)
        sys.stdout.flush()
        return
    print(ui.linha_de_abertura(versao.do_kit(KIT), "instalação"))
    sufixo = "  (simulação: nada é escrito)" if simular else ""
    print(ui.fraco("  projeto   " + proj + sufixo))


def _sujos(proj):
    """Quantos arquivos o git do projeto mostra como mudados; sem git, zero."""
    try:
        r = subprocess.run(["git", "-C", proj, "--no-optional-locks", "status", "--porcelain"],
                           capture_output=True, text=True)
    except OSError:
        return 0
    return len([l for l in r.stdout.splitlines() if l.strip()]) if r.returncode == 0 else 0


NOMES_AGENTE = {"claude": "Claude Code", "opencode": "OpenCode"}


def verificar_projeto(proj, simular, reconfigurar=False):
    """A verificação do terminal, antes de perguntar: o git, as versões, os agentes desta máquina, a
    árvore suja e o ambiente anterior. O que pede atenção aparece aqui, quando ainda ajuda a decidir."""
    linhas = [ui.passo_feito("Projeto conferido", ui.abreviar(proj))]
    versoes = []
    node = os.environ.get("PRUMO_NODE", "").lstrip("v")
    if node:
        versoes.append("Node " + node.split(".")[0])
    versoes.append("Python %d.%d" % sys.version_info[:2])
    raiz = respostas.raiz_git(proj)
    if raiz == proj:
        linhas.append(ui.trilho(ui.ok("✓") + " git na raiz, " + ", ".join(versoes)))
    else:
        linhas.append(ui.trilho(ui.ok("✓") + " " + ", ".join(versoes)))
        motivo = "sem git" if raiz is None else "o projeto não é a raiz do git"
        linhas.append(ui.trilho(ui.aviso("!") + " %s: o ignore e a trava ficam para depois" % motivo))
    achados = [NOMES_AGENTE[r] for r in respostas.na_maquina()]
    if achados:
        linhas.append(ui.trilho(ui.ok("✓") + " " + " e ".join(achados)
                                + (" encontrados" if len(achados) > 1 else " encontrado") + " nesta máquina"))
    sujos = _sujos(proj)
    if sujos:
        linhas.append(ui.trilho(ui.aviso("!") + " " + ui.plural(sujos, "arquivo") + " não commitado"
                                + ("s" if sujos > 1 else "") + ui.fraco(" · o prumo não mexe neles" if sujos > 1
                                                                       else " · o prumo não mexe nele")))
    if os.path.exists(respostas.kit_json_path(proj)):
        linhas.append(ui.trilho(ui.fraco("· já instalado: " + ("reabre as escolhas" if reconfigurar
                                                              else "pergunta só o que ficou em aberto"))))
    else:
        anteriores = [p for p in respostas.SINAIS_ANTERIOR if os.path.exists(os.path.join(proj, p))]
        if anteriores:
            linhas.append(ui.trilho(ui.aviso("!") + " ambiente de IA anterior: " + ", ".join(anteriores)
                                    + ui.fraco(" · o agente redistribui, nada é apagado")))
    if simular:
        linhas.append(ui.trilho(ui.fraco("· simulação: nada é escrito")))
    linhas.append(ui.trilho())
    return linhas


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


def _contador_copias(acoes):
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
    copias, _ = _contador_copias(acoes)
    for acao, texto in zip(acoes, motor[0].descrever(acoes)):
        for linha in linha_de_etapa(acao, texto, "plano", copias, proj):
            print("  " + linha)
        if acao["tipo"] == "atualizar":
            for destino in acao.get("previstas", []):
                print("      " + destino)


def imprimir_execucao(acoes, motor, proj):
    """Executa ação por ação, com a linha saindo ao vivo; a do atualizar, sob spinner. A ação que
    falha sai com ✗ e o motivo, e a execução para nela; Ctrl-C também para, com "interrompido"."""
    resultado = {"feito": [], "pulado": [], "falhou": [], "atualizar": None, "modelos": None,
                 "interrompido": False, "ja": 0}
    copias, _ = _contador_copias(acoes)
    if not acoes:
        print("nada a fazer")
        return resultado
    print(ui.destaque("Instalando"))
    try:
        for acao in acoes:
            if not _executar_uma(acao, motor, proj, copias, resultado):
                break
    except KeyboardInterrupt:
        resultado["interrompido"] = True
    if resultado["ja"]:  # o que já estava no lugar vira uma linha: o projeto em dia não parece pendente
        print("  " + ui.etapas([{"tipo": "ja", "rotulo": "%d ação(ões) já estavam no lugar" % resultado["ja"]}])[0])
    return resultado


def _executar_uma(acao, motor, proj, copias, resultado):
    """Uma ação, com a linha dela; False quando a execução tem de parar (falha ou Ctrl-C)."""
    texto = motor[0].descrever([acao])[0]
    giro = ui.Spinner() if acao["tipo"] == "atualizar" else None
    try:
        if giro is not None:
            giro.start("peças do kit")
        parte = motor[0].executar([acao], proj)
    finally:  # o spinner nunca fica girando por cima do que vem depois, nem no Ctrl-C
        if giro is not None:
            giro.stop()
    resultado["feito"].extend(parte["feito"])
    resultado["pulado"].extend(parte["pulado"])
    resultado["atualizar"] = parte["atualizar"] or resultado["atualizar"]
    resultado["modelos"] = parte.get("modelos") or resultado["modelos"]
    if parte.get("interrompido"):
        resultado["interrompido"] = True
        return False
    if parte.get("falhou"):
        falha = parte["falhou"][0]
        resultado["falhou"].append(falha)
        for linha in linha_de_etapa(acao, texto, "erro", copias, proj):
            print("  " + linha)
        for n, linha in enumerate(ui.envolver(falha["motivo"], recuo=6, largura=ui.largura())):
            print(ui.erro(linha if n else " " * 6 + linha))  # o envolver já recua as continuações
        return False
    estado = "feito" if parte["feito"] else "ja"
    if acao["tipo"] == "atualizar":
        atualizar = parte.get("atualizar") or {}
        if atualizar.get("codigo") not in (0, None):
            estado = "pendente"
        else:
            estado = "feito" if aplicadas_do_kit(atualizar) else "ja"
    if estado == "ja":
        resultado["ja"] += 1
        return True
    for linha in linha_de_etapa(acao, texto, estado, copias, proj):
        print("  " + linha)
    if acao["tipo"] == "modelos" and parte.get("modelos"):
        for linha in parte["modelos"]["feito"] + parte["modelos"]["pulado"]:
            print("      " + linha)
    return True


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
    linhas.append(ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(KIT)))
    for linha in ui.caixa("Instalação concluída", linhas):
        print(linha)
    if pendencias:
        print(ui.fraco("  roteiro: " + dica_pendencias(pendencias)))
    if com_frase:
        frase(kit)  # fora da caixa: a frase precisa ser copiada inteira


def imprimir_falha(resultado):
    """A caixa da instalação que parou numa ação: o que já foi aplicado, a ação e o motivo."""
    falha = resultado["falhou"][0]
    feitas = len(resultado["feito"])
    linhas = [ui.ok("✓ %d ação(ões) aplicadas antes da falha" % feitas) if feitas
              else ui.aviso("nada foi aplicado antes da falha"),
              ui.erro("✗ %s: %s" % (falha["texto"], falha["motivo"])),
              "O que foi aplicado fica. Resolva o motivo e rode de novo: o instalador refaz só o que falta.",
              ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(KIT))]
    for linha in ui.caixa("Instalação interrompida", linhas):
        print(linha)
    print(ui.fraco("  roteiro: " + problemas.dica(problemas.da_falha(falha))))


def mostrar_pendencias(pendencias):
    """Só as pendências, para o --simular."""
    if pendencias:
        print("  " + ui.aviso("! %d pendência(s) para o agente:" % len(pendencias)))
        for linha in ui.pendencias(pendencias, largura=max(20, ui.largura() - 2)):
            print("  " + ui.aviso(linha))
        print(ui.fraco("  roteiro: " + dica_pendencias(pendencias)))
    else:
        print("  " + ui.ok("✓ nada pendente"))


def pendencias_do_estado(ctx, acoes, motor):
    igit, pendencias_mod = motor[2], motor[3]
    _, do_ignorar = igit.planejar(ctx, "ignorar")
    _, da_trava = igit.planejar(ctx, "trava")
    return list(do_ignorar) + pendencias_mod.deduzir(ctx, acoes) + list(da_trava)


def avisar_arvore_suja(proj):
    try:
        r = subprocess.run(["git", "-C", proj, "--no-optional-locks", "status", "--porcelain"],
                           capture_output=True, text=True)
    except OSError:
        return
    if r.returncode == 0 and r.stdout.strip():
        print("aviso: a árvore do projeto tem mudanças não commitadas; o instalar segue sem mexer nelas.",
              file=sys.stderr)
        print("  roteiro: " + problemas.dica("arvore-suja"), file=sys.stderr)


def cancelada():
    """Esc ou Ctrl-C antes de escrever: a pessoa fica sabendo que nada foi escrito e como recomeçar. O
    seletor já deixa o cursor no começo da linha; no modo linha, a pergunta ficou aberta e precisa da
    quebra."""
    if terminal.disponivel():
        print(ui.MARGEM + ui.fraco("■", sys.stderr, sys.stderr) + "  instalação cancelada: nada foi escrito",
              file=sys.stderr)
        print(" " * ui.RECUO + ui.fraco("Para recomeçar: " + problemas.comando(problemas.NPX + " instalar"),
                                        sys.stderr, sys.stderr), file=sys.stderr)
        return
    print("\ninstalação cancelada: nada foi escrito", file=sys.stderr)


def perguntar_seguir():
    """Seguir, voltar e corrigir, ou cancelar: "seguir", "voltar" ou "cancelar". Setas no TTY; fora
    dele, a linha, com v para voltar."""
    if terminal.disponivel():
        return terminal.selecionar("Seguir com a instalação?", [
            {"valor": "seguir", "rotulo": "seguir", "dica": "instala o que está no plano acima"},
            {"valor": "voltar", "rotulo": "voltar e corrigir", "dica": "refaz as perguntas, com as suas respostas"},
            {"valor": "cancelar", "rotulo": "cancelar", "dica": "sai sem escrever nada"}], 0)
    while True:
        print("Seguir? [S/n, v para voltar e corrigir]: ", end="", file=sys.stderr, flush=True)
        linha = sys.stdin.readline()
        if linha == "":  # fim da entrada: vale como cancelar, e o cancelada() quebra a linha
            raise KeyboardInterrupt
        resposta = linha.strip().lower()
        if resposta in ("", "s", "sim"):
            return "seguir"
        if resposta in ("n", "nao", "não"):
            return "cancelar"
        if resposta in ("v", "voltar"):
            return "voltar"
        print("Responda s, n ou v.", file=sys.stderr)


# --- O terminal: o fio do resumo ao peso ----------------------------------------------------------
# Em pipe e no --simular sem terminal, a saída de cima continua igual: é dela que o roteiro do agente lê
# as pendências e a frase. No terminal, a pessoa vê o resumo em português, os arquivos por pasta, uma
# linha por fase e o fechamento com só o que é dela.

def _rotulo_destino(destino, proj):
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
            no_projeto.append((_rotulo_destino(a["destino"], proj), 1))
        elif a["tipo"] == "kitjson":
            no_projeto.append((os.path.relpath(respostas.kit_json_path(proj), proj), 1))
        elif a["tipo"] == "atualizar":
            contagens = a.get("contagens") or {}
            for d in a.get("previstas", []):
                par = (_rotulo_destino(d, proj), contagens.get(d, 1))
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


def resumo_tela(r, acoes, proj):
    """O que vai acontecer, em português: agentes, extras, modelos e git, com os nomes das perguntas,
    e quantos arquivos vão ser escritos. O que ficou para depois diz "decidir depois"."""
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
        campo("git", perguntas._texto_git(valor.get("ignorar") or "pendente", valor.get("versionar") or "pendente",
                                          valor.get("trava") if valor.get("trava") is not None else "pendente"))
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
    for aviso_modelo in modelos.avisos(modelos_resolvidos(valor)):
        linhas.append(ui.trilho(ui.aviso("! " + aviso_modelo)))
    return linhas


def perguntar_instalar(acoes, proj, embutido=False):
    """"Instalar agora?": instalar, ver os arquivos (e perguntar de novo), voltar e corrigir, ou cancelar.
    Chamado pelo atualizar, a pergunta é aplicar as escolhas."""
    titulo, rotulo = ("Aplicar as escolhas?", "Aplicar") if embutido else ("Instalar agora?", "Instalar")
    while True:
        escolha = terminal.selecionar(titulo, [
            {"valor": "seguir", "rotulo": rotulo, "dica": "escreve o que está no resumo"},
            {"valor": "ver", "rotulo": "Ver os arquivos", "dica": "a lista, agrupada por pasta"},
            {"valor": "voltar", "rotulo": "Voltar e corrigir", "dica": "refaz as perguntas, com as suas respostas"},
            {"valor": "cancelar", "rotulo": "Cancelar", "dica": "sai sem escrever nada"}], 0,
            rotulo_feito=titulo.rstrip("?"))
        if escolha != "ver":
            return escolha
        for linha in arquivos_agrupados(acoes, proj, completo=True):
            print(linha)
        print(ui.trilho())
        sys.stdout.flush()


# As fases da instalação, na ordem das etapas: o ignore do git primeiro, a trava por último.
FASES = (("ignore do git", ("linha", "linha-fora")),
         ("arquivos do projeto", ("kitjson", "pasta", "copia")),
         ("peças do kit", ("atualizar",)),
         ("modelos dos agentes", ("modelos",)),
         ("trava de commit", ("git-config",)))
LARGURA_FASE = 22


def _valor_fase(nome, grupo, feitos, proj, resultado):
    """O que a fase deixou pronto, em poucas palavras; vazio quando nada foi escrito."""
    if nome == "ignore do git":
        arquivos = sorted({".git/info/exclude" if a.get("arquivo", "").endswith(os.sep + "exclude")
                           else _rotulo_destino(a.get("arquivo", ""), proj) for a in feitos})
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


def executar_tela(acoes, motor, proj):
    """Uma linha por fase, reescrita no lugar com a contagem, e ✓ com o que ficou pronto no fim dela.
    A fase que falha para tudo com ✗; o que já estava no lugar sai como · e "em dia"."""
    resultado = {"feito": [], "pulado": [], "falhou": [], "atualizar": None, "modelos": None,
                 "interrompido": False, "ja": 0}
    if not acoes:
        return resultado
    print(ui.passo_ativo("Instalando"))
    sys.stdout.flush()
    for nome, tipos in FASES:
        grupo = [a for a in acoes if a["tipo"] in tipos]
        if not grupo:
            continue
        viva, feitos = ui.LinhaViva(), []
        rotulo = nome.ljust(LARGURA_FASE)
        try:
            for n, acao in enumerate(grupo):
                giro = None
                if acao["tipo"] == "atualizar":
                    giro = ui.Spinner()
                    giro.start(ui.trilho(rotulo, sys.stderr, sys.stderr))
                elif len(grupo) > 1:
                    viva.mostrar(ui.trilho(ui.acento("◒") + " " + rotulo + ui.barra(n, len(grupo), 10)))
                try:
                    parte = motor[0].executar([acao], proj)
                finally:
                    if giro is not None:
                        giro.stop()
                resultado["feito"].extend(parte["feito"])
                resultado["pulado"].extend(parte["pulado"])
                resultado["atualizar"] = parte["atualizar"] or resultado["atualizar"]
                resultado["modelos"] = parte.get("modelos") or resultado["modelos"]
                if parte.get("interrompido"):
                    resultado["interrompido"] = True
                    viva.fim(ui.trilho(ui.aviso("■") + " " + rotulo + ui.fraco("interrompido")))
                    return resultado
                if parte.get("falhou"):
                    falha_acao = parte["falhou"][0]
                    resultado["falhou"].append(falha_acao)
                    alvo = acao.get("destino") or acao.get("arquivo") or falha_acao["texto"]
                    viva.fim(ui.trilho(ui.erro("✗") + " " + rotulo + ui.fraco("parou em " + _rotulo_destino(alvo, proj))))
                    return resultado
                if parte["feito"]:
                    feitos.append(acao)
        except KeyboardInterrupt:
            resultado["interrompido"] = True
            viva.fim(ui.trilho(ui.aviso("■") + " " + rotulo + ui.fraco("interrompido")))
            return resultado
        atualizar = resultado.get("atualizar") or {}
        if nome == "peças do kit" and atualizar.get("codigo") not in (0, None):
            viva.fim(ui.trilho(ui.aviso("!") + " " + rotulo + ui.fraco("o atualizar deixou pendência")))
            continue
        valor = _valor_fase(nome, grupo, feitos, proj, resultado)
        if valor or feitos:
            viva.fim(ui.trilho(ui.ok("✓") + " " + rotulo + ui.fraco(valor)))
        else:
            resultado["ja"] += 1
            viva.fim(ui.trilho(ui.fraco("· " + rotulo + "em dia")))
    return resultado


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


def simular_tela(acoes, motor, ctx, proj, kit):
    """O --simular no terminal: os arquivos por pasta, as pendências inteiras (é o diagnóstico) e a
    frase no peso."""
    for linha in arquivos_agrupados(acoes, proj):
        print(linha)
    pend = pendencias_do_estado(ctx, acoes, motor)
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


def _ler_runtimes(a):
    """A lista do --runtimes, sem repetidos; None quando a flag não veio. Devolve o código de saída
    quando ela veio vazia ou com um nome que não é runtime."""
    if a.runtimes is None:
        return None
    runtimes = list(dict.fromkeys(r.strip() for r in a.runtimes.split(",") if r.strip()))
    if not runtimes:
        return falha("--runtimes veio vazio: informe claude, opencode ou os dois", 2, "uso-invalido")
    for r in runtimes:
        if r not in respostas.RUNTIMES:
            return falha(f"--runtimes: {r!r} não é runtime; use claude, opencode ou os dois", 2, "uso-invalido")
    return runtimes


def _ler_opcionais(a, catalogo):
    """Os pares CHAVE=sim|nao do --opcional, contra o catálogo do kit. Devolve o código de saída
    quando uma chave não existe ou o valor não é sim nem nao."""
    opcionais = {}
    for par in a.opcional or []:
        chave, _, valor = par.partition("=")
        if chave not in catalogo:
            return falha(f"--opcional: {chave!r} não está no catálogo; as chaves válidas são: "
                         f"{', '.join(catalogo)}", 2, "uso-invalido")
        if valor not in SIM_NAO:
            return falha(f"--opcional {chave}: o valor tem de ser sim ou nao, e veio {valor!r}", 2, "uso-invalido")
        opcionais[chave] = SIM_NAO[valor]
    return opcionais


def _ler_modelos(a):
    """Os pares HARNESS:PAPEL=ID do --modelo, por harness. Devolve o código de saída quando um par
    está mal formado, o papel não existe ou o modelo não vale naquele harness."""
    modelos_flag = {}
    for par in a.modelo or []:
        chave, sep, valor = par.partition("=")
        if not sep or not chave or not valor:
            return falha(f"--modelo {par!r}: use HARNESS:PAPEL=ID, como --modelo claude:leve=haiku", 2, "uso-invalido")
        harness, sep2, papel = chave.partition(":")
        if harness not in respostas.RUNTIMES:
            return falha(f"--modelo {par!r}: {harness!r} não é harness; use claude ou opencode", 2, "uso-invalido")
        if papel not in modelos.PAPEIS:
            return falha(f"--modelo {par!r}: {papel!r} não é papel; os papéis são: "
                         + ", ".join(modelos.PAPEIS), 2, "uso-invalido")
        if harness == "claude" and modelos.recusa_claude(valor, papel):
            return falha(f"--modelo claude:{papel}: {valor!r} não vale: {modelos.recusa_claude(valor, papel)}",
                         2, "uso-invalido")
        if harness == "opencode":
            lista = modelos.listar_opencode()
            if lista is None:
                return falha("--modelo opencode: o opencode desta máquina não lista modelos "
                             "(PRUMO_OPENCODE troca o binário): configure o opencode e rode de novo",
                             2, "opencode-modelos")
            if valor not in lista:
                return falha(f"--modelo opencode:{papel}: {valor!r} não está em opencode models "
                             f"({len(lista)} nesta máquina): " + ", ".join(lista), 2, "uso-invalido")
        modelos_flag.setdefault(harness, {})[papel] = valor
    return modelos_flag


def _ler_flags(a, catalogo):
    """As flags de valor, conferidas, na ordem de sempre: runtimes, opcionais e modelos. Devolve o
    dicionário delas, ou o código de saída da primeira que não vale."""
    runtimes = _ler_runtimes(a)
    if isinstance(runtimes, int):
        return runtimes
    opcionais = _ler_opcionais(a, catalogo)
    if isinstance(opcionais, int):
        return opcionais
    modelos_flag = _ler_modelos(a)
    if isinstance(modelos_flag, int):
        return modelos_flag
    return {"runtimes": runtimes, "opcionais": opcionais, "modelos": modelos_flag}


def _conferir_projeto(a, proj, kit):
    """O --projeto: pasta que existe, fora do kit, com o kit.json (se houver) legível. Devolve o
    código de saída do que não vale, ou None."""
    if not os.path.isdir(proj):
        return falha(f"--projeto: a pasta {a.projeto} não existe; crie-a ou aponte para o projeto", 1, "projeto-invalido")
    if os.path.commonpath([proj, kit]) == kit:
        return falha("--projeto não pode ser o kit nem uma pasta dentro dele; aponte para o projeto", 1, "projeto-invalido")
    if kit_json_ilegivel(proj):
        return falha(f"instalar: o {respostas.kit_json_path(proj)} não é um JSON legível: "
                     "corrija ou apague o arquivo e rode de novo", 1, "kit-json-invalido")
    return None


def _conferir_kit_limpo(a, etapas):
    """Com a etapa maquina e sem --simular, o kit não pode ter peça do manifesto mudada sem commit.
    Devolve o código de saída quando tem, ou quando não deu para conferir; senão, None."""
    if "maquina" not in etapas or a.simular:
        return None
    try:
        sujas = kit_modificado()
    except (OSError, ValueError, KeyError, TypeError) as e:
        return falha("instalar: não deu para conferir se o kit tem mudança não commitada (%s); "
                     "nada foi escrito: confira o git do kit e rode de novo" % e, 1, "kit-sujo")
    if sujas:
        return falha("instalar: o kit tem mudança não commitada em peça do manifesto: "
                     + ", ".join(sujas) + "; commite ou descarte no kit antes de instalar",
                     1, "kit-sujo")
    return None


def _abrir_a_saida(a, proj):
    """O topo da saída e o modo do terminal. Devolve (tela, tty, interativo): tela é o fio de quem olha o
    terminal, também dentro do atualizar; interativo é o que liga as perguntas."""
    tela = ui.em_terminal(sys.stdout)
    cabecalho(proj, a.simular, tela, a.reconfigurar, embutido=a.pelo_atualizar)
    tty = tem_terminal()
    interativo = tty and not a.sem_perguntas and not a.simular and not a.recomendado
    return tela, tty, interativo


def _montar_args(a, etapas, flags, tela_interativa):
    """O que o resolver recebe: as flags já conferidas e as de escolha, como vieram."""
    return {"etapas": etapas, "runtimes": flags["runtimes"], "opcionais": flags["opcionais"],
            "ignorar": a.ignorar, "versionar": a.versionar,
            "trava": None if a.trava is None else a.trava == "sim",
            "anterior": a.anterior, "reconfigurar": a.reconfigurar, "modelos": flags["modelos"],
            "recomendado": a.recomendado, "tela": tela_interativa}


def _perguntar_e_planejar(a, args, etapas, manifesto, proj, kit, tty, interativo, tela):
    """Resolve as respostas, planeja e, no terminal, mostra o plano e pede o de acordo. Devolve
    (ctx, acoes, motor), ou o código de saída: Esc ou Ctrl-C (130), cancelar (0) ou o que falta."""
    perguntar = perguntas.perguntar if interativo else None
    padroes, avisou = {}, False
    while True:  # "voltar e corrigir" na confirmação refaz as perguntas com as respostas dadas
        try:
            r = respostas.resolver(proj, manifesto, dict(args, padroes=padroes), perguntar=perguntar)
        except KeyboardInterrupt:  # Esc ou Ctrl-C nas perguntas: nada foi escrito, e a pessoa fica sabendo
            cancelada()
            return 130
        r_plano = _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou, tela)
        if isinstance(r_plano, int):
            return r_plano
        ctx, acoes, motor = r_plano
        avisou = True
        if not interativo:
            return ctx, acoes, motor
        if not tela:
            imprimir_plano(acoes, motor, proj)
        sys.stdout.flush()
        try:
            escolha = perguntar_instalar(acoes, proj, a.pelo_atualizar) if tela else perguntar_seguir()
        except KeyboardInterrupt:
            cancelada()
            return 130
        if escolha == "voltar":
            padroes = {k: v for k, v in r["valor"].items() if r["origem"].get(k) == "tty"}
            continue
        if escolha == "cancelar":
            if tela:
                cancelada()
            else:
                print("instalação cancelada: nada foi escrito", file=sys.stderr)
            return 0
        return ctx, acoes, motor


def _simular(acoes, motor, ctx, proj, kit, tela):
    """O --simular: descreve o plano e as pendências, sem escrever nada."""
    if tela:
        simular_tela(acoes, motor, ctx, proj, kit)
        return 0
    imprimir_plano(acoes, motor, proj)
    mostrar_pendencias(pendencias_do_estado(ctx, acoes, motor))
    frase(kit)
    return 0


def main(argv=None):
    manifesto = ler_manifesto(KIT)
    catalogo = (manifesto or {}).get("opcionais") or {}
    a = montar_parser(catalogo).parse_args(argv)
    if manifesto is None:
        return falha(f"maquina.json do kit não lido em {KIT}: confira se o kit está inteiro", 1, "kit-incompleto")

    etapas = [e for e in respostas.ETAPAS if e in (a.etapa or respostas.ETAPAS)]
    flags = _ler_flags(a, catalogo)
    if isinstance(flags, int):
        return flags

    proj = os.path.realpath(a.projeto)
    kit = os.path.realpath(KIT)
    codigo = _conferir_projeto(a, proj, kit)
    if codigo is None:
        codigo = _conferir_kit_limpo(a, etapas)
    if codigo is not None:
        return codigo

    tela, tty, interativo = _abrir_a_saida(a, proj)
    args = _montar_args(a, etapas, flags, tela and interativo)
    plano = _perguntar_e_planejar(a, args, etapas, manifesto, proj, kit, tty, interativo, tela)
    if isinstance(plano, int):
        return plano
    ctx, acoes, motor = plano

    if a.simular:
        return _simular(acoes, motor, ctx, proj, kit, tela)
    return _executar(a, acoes, motor, ctx, proj, kit, tela)


def _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou, tela=False):
    """Do resolvido ao plano: o resumo das escolhas e as ações. Devolve (ctx, acoes, motor), ou o
    código de saída quando falta o que a etapa precisa."""
    if r["valor"]["runtimes"] and not tela:
        print(ui.fraco("  runtime   " + ", ".join(r["valor"]["runtimes"])))

    if "maquina" in etapas and r["valor"]["runtimes"] is None and not interativo:
        motivo = ("o --recomendado não achou agente no projeto nem nesta máquina" if a.recomendado
                  else "o --simular não pergunta" if a.simular and tty
                  else "sem terminal para perguntar")
        return falha(motivo + ", e a etapa maquina precisa dos runtimes: "
                     "passe --runtimes claude, opencode ou os dois", 2, "sem-terminal")

    try:
        motor = modulos_do_motor()
    except ImportError as e:
        return falha(f"instalar: o kit está incompleto, falta o motor das etapas: {e}", 1, "kit-incompleto")
    ctx = montar_ctx(kit, proj, manifesto, r)
    acoes = planejar(ctx, etapas, motor)
    if tela:  # a árvore suja já saiu na verificação; os avisos de modelo, no resumo
        for linha in resumo_tela(r, acoes, proj):
            print(linha)
        print(ui.trilho())
        return ctx, acoes, motor
    if not avisou:
        avisar_arvore_suja(proj)
    for linha in resumo_escolhas(r):
        print(linha)
    for linha in modelos.avisos(modelos_resolvidos(r["valor"])):
        print(ui.aviso(linha))
    return ctx, acoes, motor


def _executar_tela(a, acoes, motor, ctx, proj, kit):
    """A execução no terminal: as fases, o erro com o caso do catálogo e o fechamento com o peso."""
    inicio = time.monotonic()
    resultado = executar_tela(acoes, motor, proj)
    if resultado["interrompido"]:
        return falha("instalar: interrompido com %s; o que foi aplicado fica, e rodar de novo refaz só "
                     "o que falta" % ui.plural(len(resultado["feito"]), "ação aplicada", "ações aplicadas"), 130)
    if resultado["falhou"]:
        falha_acao = resultado["falhou"][0]
        pid = problemas.da_falha(falha_acao)
        caso = problemas.por_id(pid) or {}
        print(ui.trilho())
        for linha in ui.bloco_erro(falha_acao["motivo"], caso.get("causa"), caso.get("resolver") or (),
                                   problemas.dica(pid)):
            print(linha)
        return 1
    if a.pelo_atualizar:  # o atualizar continua o fio e fecha no peso dele
        print(ui.passo_feito("Escolhas aplicadas", "a atualização segue"))
        return 0
    pendencias = pendencias_do_estado(ctx, acoes, motor)
    atualizar = resultado.get("atualizar")
    if atualizar is not None and atualizar.get("codigo") not in (0, None):
        pendencias.extend(pendencias_do_atualizar(atualizar))
    print(ui.trilho())
    fechamento_tela(resultado, pendencias, kit, ctx["respostas"]["valor"].get("runtimes"),
                    time.monotonic() - inicio)
    return 0


def _executar(a, acoes, motor, ctx, proj, kit, tela=False):
    """Escreve o plano, relata e devolve o código de saída."""
    if tela:
        return _executar_tela(a, acoes, motor, ctx, proj, kit)
    resultado = imprimir_execucao(acoes, motor, proj)
    if resultado["interrompido"]:
        return falha("instalar: interrompido com %d ação(ões) aplicadas; o que foi aplicado fica, e "
                     "rodar de novo refaz só o que falta" % len(resultado["feito"]), 130)
    if resultado["falhou"]:
        imprimir_falha(resultado)
        return 1

    pendencias = pendencias_do_estado(ctx, acoes, motor)
    atualizar = resultado.get("atualizar")
    if atualizar is not None and atualizar.get("codigo") not in (0, None):
        codigo = atualizar.get("codigo")
        print(f"aviso: o atualizar.py --aplicar saiu {codigo}; a instalação segue com a pendência.",
              file=sys.stderr)
        pendencias.extend(pendencias_do_atualizar(atualizar))
    imprimir_resumo(resultado, pendencias, kit, com_frase=not a.pelo_atualizar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
