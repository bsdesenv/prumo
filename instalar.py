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

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import modelos, problemas, respostas, terminal, ui, versao  # noqa: E402

SIM_NAO = {"sim": True, "nao": False}
EXEMPLOS = f"""exemplos:
  {problemas.NPX} instalar --projeto ../meu-projeto --runtimes claude
  {problemas.NPX} instalar --runtimes claude,opencode --opcional release=nao
  {problemas.NPX} instalar --etapa ignorar --ignorar maquina
  {problemas.NPX} instalar --etapa modelos --modelo claude:leve=haiku --modelo opencode:principal=google/gemini-x
  {problemas.NPX} instalar --simular --sem-perguntas --runtimes claude
"""


def ler_manifesto():
    """O maquina.json do kit. None se não dá para ler."""
    try:
        with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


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
    print(msg, file=sys.stderr)
    if problema:
        print("  roteiro: " + problemas.dica(problema), file=sys.stderr)
    return codigo


def modulos_do_motor():
    """Os módulos das etapas importados só depois das validações da linha de comando."""
    from instalador import acoes, copias, git, pendencias, perguntas
    return acoes, copias, git, pendencias, perguntas


def raiz_git(proj):
    """A raiz do repositório do projeto, ou None. O git decide; não se supõe a pasta."""
    try:
        r = subprocess.run(["git", "-C", proj, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:
        return None
    topo = r.stdout.strip()
    return os.path.realpath(topo) if r.returncode == 0 and topo else None


def caminho_mem(proj):
    """A memória do Claude Code do projeto, como o atualizar.py a calcula."""
    nome = re.sub(r"[^A-Za-z0-9]", "-", proj)
    return os.path.expanduser("~/.claude/projects/" + nome + "/memory")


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
            "respostas": respostas_resolvidas, "git": raiz_git(proj), "mem": caminho_mem(proj)}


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


def cabecalho(proj, simular, painel):
    """O painel de apresentação só num terminal e quando a pessoa chamou o instalar; em pipe ou
    chamado pelo atualizar, uma linha com a versão e a operação."""
    if painel:
        for linha in ui.abertura(KIT, versao.do_kit(KIT), "instalação do ambiente de IA"):
            print(linha)
    else:
        print(ui.linha_de_abertura(versao.do_kit(KIT), "instalação"))
    sufixo = "  (simulação: nada é escrito)" if simular else ""
    print(ui.fraco("  projeto   " + proj + sufixo))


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


def frase(kit):
    """A passagem para o agente, em destaque."""
    print(ui.destaque("Próximo passo — cole no agente:"))
    print("  " + ui.acento("Continue a instalação do ambiente de IA. O kit está em " + kit))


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
    """Esc ou Ctrl-C antes de escrever: a pessoa fica sabendo que nada foi escrito. O seletor já deixa
    o cursor no começo da linha; no modo linha, a pergunta ficou aberta e precisa da quebra."""
    print(("" if terminal.disponivel() else "\n") + "instalação cancelada: nada foi escrito", file=sys.stderr)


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


def main(argv=None):
    manifesto = ler_manifesto()
    catalogo = (manifesto or {}).get("opcionais") or {}
    a = montar_parser(catalogo).parse_args(argv)
    if manifesto is None:
        return falha(f"maquina.json do kit não lido em {KIT}: confira se o kit está inteiro", 1, "kit-incompleto")

    etapas = [e for e in respostas.ETAPAS if e in (a.etapa or respostas.ETAPAS)]

    runtimes = None
    if a.runtimes is not None:
        runtimes = list(dict.fromkeys(r.strip() for r in a.runtimes.split(",") if r.strip()))
        if not runtimes:
            return falha("--runtimes veio vazio: informe claude, opencode ou os dois", 2, "uso-invalido")
        for r in runtimes:
            if r not in respostas.RUNTIMES:
                return falha(f"--runtimes: {r!r} não é runtime; use claude, opencode ou os dois", 2, "uso-invalido")

    opcionais = {}
    for par in a.opcional or []:
        chave, _, valor = par.partition("=")
        if chave not in catalogo:
            return falha(f"--opcional: {chave!r} não está no catálogo; as chaves válidas são: "
                         f"{', '.join(catalogo)}", 2, "uso-invalido")
        if valor not in SIM_NAO:
            return falha(f"--opcional {chave}: o valor tem de ser sim ou nao, e veio {valor!r}", 2, "uso-invalido")
        opcionais[chave] = SIM_NAO[valor]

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

    proj = os.path.realpath(a.projeto)
    kit = os.path.realpath(KIT)
    if not os.path.isdir(proj):
        return falha(f"--projeto: a pasta {a.projeto} não existe; crie-a ou aponte para o projeto", 1, "projeto-invalido")
    if os.path.commonpath([proj, kit]) == kit:
        return falha("--projeto não pode ser o kit nem uma pasta dentro dele; aponte para o projeto", 1, "projeto-invalido")

    if kit_json_ilegivel(proj):
        return falha(f"instalar: o {respostas.kit_json_path(proj)} não é um JSON legível: "
                     "corrija ou apague o arquivo e rode de novo", 1, "kit-json-invalido")

    if "maquina" in etapas and not a.simular:
        try:
            sujas = kit_modificado()
        except (OSError, ValueError, KeyError, TypeError) as e:
            return falha("instalar: não deu para conferir se o kit tem mudança não commitada (%s); "
                         "nada foi escrito: confira o git do kit e rode de novo" % e, 1, "kit-sujo")
        if sujas:
            return falha("instalar: o kit tem mudança não commitada em peça do manifesto: "
                         + ", ".join(sujas) + "; commite ou descarte no kit antes de instalar",
                         1, "kit-sujo")

    cabecalho(proj, a.simular, painel=ui.em_terminal(sys.stdout) and not a.pelo_atualizar)
    tty = tem_terminal()
    interativo = tty and not a.sem_perguntas and not a.simular
    perguntar = None
    if interativo:
        from instalador import perguntas
        perguntar = perguntas.perguntar
    args = {"etapas": etapas, "runtimes": runtimes, "opcionais": opcionais, "ignorar": a.ignorar,
            "versionar": a.versionar, "trava": None if a.trava is None else a.trava == "sim",
            "anterior": a.anterior, "reconfigurar": a.reconfigurar, "modelos": modelos_flag}
    padroes, avisou = {}, False
    while True:  # "voltar e corrigir" na confirmação refaz as perguntas com as respostas dadas
        try:
            r = respostas.resolver(proj, manifesto, dict(args, padroes=padroes), perguntar=perguntar)
        except KeyboardInterrupt:  # Esc ou Ctrl-C nas perguntas: nada foi escrito, e a pessoa fica sabendo
            cancelada()
            return 130
        r_plano = _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou)
        if isinstance(r_plano, int):
            return r_plano
        ctx, acoes, motor = r_plano
        avisou = True
        if not interativo:
            break
        imprimir_plano(acoes, motor, proj)
        sys.stdout.flush()
        try:
            escolha = perguntar_seguir()
        except KeyboardInterrupt:
            cancelada()
            return 130
        if escolha == "voltar":
            padroes = {k: v for k, v in r["valor"].items() if r["origem"].get(k) == "tty"}
            continue
        if escolha == "cancelar":
            print("instalação cancelada: nada foi escrito", file=sys.stderr)
            return 0
        break

    if a.simular:
        imprimir_plano(acoes, motor, proj)
        mostrar_pendencias(pendencias_do_estado(ctx, acoes, motor))
        frase(kit)
        return 0

    return _executar(a, acoes, motor, ctx, proj, kit)


def _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou):
    """Do resolvido ao plano: o resumo das escolhas e as ações. Devolve (ctx, acoes, motor), ou o
    código de saída quando falta o que a etapa precisa."""
    if r["valor"]["runtimes"]:
        print(ui.fraco("  runtime   " + ", ".join(r["valor"]["runtimes"])))

    if "maquina" in etapas and r["valor"]["runtimes"] is None and not interativo:
        motivo = ("o --simular não pergunta" if a.simular and tty
                  else "sem terminal para perguntar")
        return falha(motivo + ", e a etapa maquina precisa dos runtimes: "
                     "passe --runtimes claude, opencode ou os dois", 2, "sem-terminal")

    try:
        motor = modulos_do_motor()
    except ImportError as e:
        return falha(f"instalar: o kit está incompleto, falta o motor das etapas: {e}", 1, "kit-incompleto")
    ctx = montar_ctx(kit, proj, manifesto, r)
    acoes = planejar(ctx, etapas, motor)
    if not avisou:
        avisar_arvore_suja(proj)
    for linha in resumo_escolhas(r):
        print(linha)
    for linha in modelos.avisos(modelos_resolvidos(r["valor"])):
        print(ui.aviso(linha))
    return ctx, acoes, motor


def _executar(a, acoes, motor, ctx, proj, kit):
    """Escreve o plano, relata e devolve o código de saída."""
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
