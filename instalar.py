"""prumo instalar: respostas, etapas e pendências da instalação do ambiente de IA.

O main lê as flags, resolve as respostas com o kit.json e o terminal, planeja as ações das
etapas pedidas (ignorar, maquina, modelos, trava), mostra o plano antes de escrever no terminal,
executa (ou só descreve, com --simular) e fecha com o resumo, as pendências e a frase de
passagem para o agente. O texto que ele mostra mora em instalador/tela/instalacao.py, e a apresentação
é do instalador/ui.py: cor só em TTY, fora dele a mesma árvore sem ANSI — a saída de máquina segue legível.
"""

import functools
import importlib.util
import json
import os
import subprocess
import sys
import time

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import acoes as acoes_mod, ajuda, destinos, modelos, passos, passos_ambiente, perguntas, problemas, respostas, terminal, ui, versao  # noqa: E402
from instalador import previsao as previsao_mod  # noqa: E402
from instalador.ambiente import do_codigo, sobreposto, varredura  # noqa: E402
from instalador.ambiente.local import por_enviar  # noqa: E402
from instalador.borda import heranca  # noqa: E402
from instalador.borda.fonte import ler_manifesto  # noqa: E402
from instalador.borda.projeto import aviso_opencode_2, opencode_2, sinais  # noqa: E402
from instalador.nucleo.caminhos import caminho_mem  # noqa: E402
# O texto que a instalação mostra mora na tela.
from instalador.tela import abrir, equipe  # noqa: E402
from instalador.tela.escolhas import devolver_do_ambiente  # noqa: E402
from instalador.tela.fim import aplicadas_do_kit, do_painel, frase, imprimir_fim  # noqa: E402
from instalador.tela.relatorio import imprimir_detalhe  # noqa: E402
from instalador.tela.instalacao import (  # noqa: E402
    NOMES_AGENTE, arquivos_agrupados, contador_copias, falha, imprimir_falha, imprimir_plano,
    linha_de_etapa, mostrar_pendencias, pendencias_do_atualizar, resumo_escolhas, resumo_tela, rotulo_destino,
    simular_tela, valor_fase)

SIM_NAO = {"sim": True, "nao": False}


def tem_terminal():
    """TTY é stdin e stderr num terminal: só então dá para perguntar."""
    try:
        return sys.stdin.isatty() and sys.stderr.isatty()
    except (AttributeError, ValueError):
        return False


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
        for papel in modelos.ESCADA[runtime]:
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
    dados = respostas.gravaveis(ctx["respostas"], ctx["manifesto"].get("grupos"))
    if dados:
        acoes.append({"tipo": "kitjson", "dados": dados})
    if "maquina" in etapas:
        acoes.extend(copias.planejar(ctx))
    if "maquina" in etapas or "modelos" in etapas:  # depois das cópias: os agentes têm de existir para receber o model
        escolhidos = modelos_resolvidos(ctx["respostas"]["valor"]) if "modelos" in etapas else {}
        copiados = {a["destino"] for a in acoes if a["tipo"] == "copia"}
        if "opencode" in (ctx["respostas"]["valor"].get("runtimes") or []) and "opencode" not in escolhidos \
                and modelos.lacunas_opencode(ctx["proj"], copiados)[0]:
            escolhidos["opencode"] = modelos.SEM_ESCOLHA  # com a lacuna o OpenCode não começa
        if escolhidos:
            acoes.append({"tipo": "modelos", "modelos": escolhidos,
                          "origens": origens_dos_modelos(ctx["respostas"]["origem"], escolhidos)})
    if "trava" in etapas:
        da_etapa, _ = igit.planejar(ctx, "trava")
        acoes.extend(da_etapa)
    return acoes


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


def _veio_com_o_codigo(proj):
    """O kit.json está no git do código e não há aqui pasta de nenhum assistente: ninguém instalou nesta máquina."""
    if any(os.path.isdir(os.path.join(proj, p)) for p in (".claude", ".opencode")):
        return False
    return bool(do_codigo.no_git(proj, [":(literal)spec/_fontes/kit.json"]))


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
        de, para = respostas.ler_kit_json(proj).get("versao"), versao.do_kit(KIT)
        ditas = ["· prumo já instalado" + (", na %s" % de if de else "")]
        if para and de != para:  # pacote sem versão não tem o que dizer
            ditas.append("· esta é a " + para)
        ditas.append("· " + ("pergunto tudo de novo, com as suas respostas marcadas" if reconfigurar
                             else "suas respostas valem: só pergunto o que ficou em aberto"))
        largura = max(20, ui.largura() - ui.RECUO)
        for n, dita in enumerate(ditas):  # a última, a explicação, sai esmaecida
            pintar = ui.fraco if n == len(ditas) - 1 else str
            linhas.extend(ui.trilho(pintar(q)) for q in ui.envolver(dita, recuo=2, largura=largura))
        if _veio_com_o_codigo(proj):
            aviso = "O prumo daqui veio com o código. Recebeu um endereço da equipe? Rode antes:"
            linhas.extend(ui.trilho(q) for q in ui.envolver(aviso, largura=largura))
            linhas.append(ui.trilho("  " + problemas.comando(problemas.NPX + " remover")))
    else:
        anteriores = [p for p in respostas.SINAIS_ANTERIOR if os.path.exists(os.path.join(proj, p))]
        if anteriores:
            linhas.append(ui.trilho(ui.aviso("!") + " ambiente de IA anterior: " + ", ".join(anteriores)
                                    + ui.fraco(" · o agente redistribui, nada é apagado")))
    if simular:
        linhas.append(ui.trilho(ui.fraco("· simulação: nada é escrito")))
    linhas.append(ui.trilho())
    return linhas


def imprimir_execucao(acoes, motor, proj):
    """Executa ação por ação, com a linha saindo ao vivo; a do atualizar, sob spinner. A ação que
    falha sai com ✗ e o motivo, e a execução para nela; Ctrl-C também para, com "interrompido"."""
    resultado = {"feito": [], "pulado": [], "falhou": [], "atualizar": None, "modelos": None,
                 "interrompido": False, "ja": 0}
    copias, _ = contador_copias(acoes)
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
        for linha in (parte.get("modelos") or {}).get("feito", []):  # o que a falha de um não parou
            print("      " + linha)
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


def cancelada(atualizacao=False):
    """Esc ou Ctrl-C antes de escrever: a pessoa fica sabendo que nada foi escrito e como recomeçar. O
    seletor já deixa o cursor no começo da linha; no modo linha, a pergunta ficou aberta e precisa da
    quebra."""
    frase = ("atualização" if atualizacao else "instalação") + " cancelada: nada foi escrito"
    if terminal.disponivel():
        print(ui.MARGEM + ui.fraco("■", sys.stderr, sys.stderr) + "  " + frase, file=sys.stderr)
        print(" " * ui.RECUO + ui.fraco("Para recomeçar: " + problemas.comando(problemas.NPX + " instalar"),
                                        sys.stderr, sys.stderr), file=sys.stderr)
        return
    print("\n" + frase, file=sys.stderr)


def perguntar_seguir():
    """Seguir, voltar e corrigir, ou cancelar: "seguir", "voltar" ou "cancelar". Setas no TTY; fora
    dele, a linha."""
    if terminal.disponivel():
        return terminal.selecionar("Seguir com a instalação?", [
            {"valor": "seguir", "rotulo": "seguir", "dica": "instala o que está no plano acima"},
            {"valor": "voltar", "rotulo": "voltar e corrigir", "dica": "refaz as perguntas, com as suas respostas"},
            {"valor": "cancelar", "rotulo": "cancelar", "dica": "sai sem escrever nada"}], 0)
    return perguntar_na_linha("Seguir?")


def perguntar_na_linha(pergunta, ver=None):
    """A pergunta antes de gravar numa linha, onde não há seletor: s, n ou v para voltar. Com ver, o a
    mostra os arquivos e pergunta de novo."""
    extra, validas = (", a para ver os arquivos", "s, n, v ou a") if ver else ("", "s, n ou v")
    while True:
        print("%s [S/n, v para voltar e corrigir%s]: " % (pergunta, extra), end="", file=sys.stderr, flush=True)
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
        if ver and resposta == "a":
            ver()
            continue
        print("Responda %s." % validas, file=sys.stderr)


def _dizer_heranca(resultado):
    """O que o atualizar herdou para a lista de guarda: ele roda calado aqui dentro, e a tela tem de dizer."""
    for linha in (resultado.get("atualizar") or {}).get("heranca") or ():
        imprimir_detalhe("  guarda    ", linha, ui)


# --- O terminal: o fio do resumo ao peso ----------------------------------------------------------
# O texto de cada passo mora em instalador/tela/instalacao.py; aqui ficam as perguntas e a execução.

def perguntar_instalar(acoes, proj, embutido=False, atualizacao=False, nada=False, previsao=None):
    """"Instalar agora?": instalar, ver os arquivos (e perguntar de novo), voltar e corrigir, ou cancelar.
    Chamado pelo atualizar, a pergunta é aplicar as escolhas. Com nada a gravar, é concluir, sem a lista."""
    titulo, rotulo = (("Aplicar as escolhas?", "Aplicar") if embutido else
                      ("Atualizar agora?", "Atualizar") if atualizacao else ("Instalar agora?", "Instalar"))
    faz, feito = "escreve o que está no resumo", titulo.rstrip("?")
    if nada:
        titulo, rotulo, faz, feito = "Nada mudou. Concluir?", "Concluir", "termina e mostra o que falta", "Nada mudou"

    def ver():
        terminal.mostrar(arquivos_agrupados(acoes, proj, completo=True, previsao=previsao) + [ui.trilho()])

    if not terminal.disponivel():  # o seletor devolveria None, e a instalação seguiria sem pergunta
        return perguntar_na_linha(titulo, None if nada else ver)
    opcoes = [{"valor": "seguir", "rotulo": rotulo, "dica": faz},
              {"valor": "ver", "rotulo": "Ver os arquivos", "dica": "a lista, agrupada por pasta"},
              {"valor": "voltar", "rotulo": "Voltar e corrigir", "dica": "refaz as perguntas, com as suas respostas"},
              {"valor": "cancelar", "rotulo": "Cancelar", "dica": "sai sem escrever nada"}]
    while True:
        try:  # ← vale como "Voltar e corrigir": o resumo do recomendado manda voltar por ele
            escolha = terminal.selecionar(titulo, [o for o in opcoes if not (nada and o["valor"] == "ver")], 0,
                                          pode_voltar=True, rotulo_feito=feito)
        except terminal.Voltar:
            return "voltar"
        if escolha != "ver":
            return escolha
        ver()


# As fases da instalação, na ordem das etapas: o que o git ignora primeiro, a trava por último.
FASES = (("o que o git ignora", ("linha", "linha-fora")),
         ("arquivos do projeto", ("kitjson", "pasta", "copia")),
         ("arquivos do kit", ("atualizar",)),
         ("modelos dos agentes", ("modelos",)),
         ("trava de commit", ("git-config",)))
LARGURA_FASE = 22


def executar_tela(acoes, motor, proj, atualizacao=False):
    """Uma linha por fase, reescrita no lugar com a contagem, e ✓ com o que ficou pronto no fim dela.
    A fase que falha para tudo com ✗; o que já estava no lugar sai como · e "em dia"."""
    resultado = {"feito": [], "pulado": [], "falhou": [], "atualizar": None, "modelos": None,
                 "interrompido": False, "ja": 0}
    if not acoes:
        return resultado
    print(ui.passo_ativo("Atualizando" if atualizacao else "Instalando"))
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
                    viva.fim(ui.trilho(ui.erro("✗") + " " + rotulo + ui.fraco("parou em " + rotulo_destino(alvo, proj))))
                    return resultado
                if parte["feito"]:
                    feitos.append(acao)
        except KeyboardInterrupt:
            resultado["interrompido"] = True
            viva.fim(ui.trilho(ui.aviso("■") + " " + rotulo + ui.fraco("interrompido")))
            return resultado
        atualizar = resultado.get("atualizar") or {}
        if nome == "arquivos do kit" and atualizar.get("codigo") not in (0, None):
            viva.fim(ui.trilho(ui.aviso("!") + " " + rotulo + ui.fraco("o atualizar deixou pendência")))
            continue
        valor = valor_fase(nome, grupo, feitos, proj, resultado)
        if valor or feitos:
            viva.fim(ui.trilho(ui.ok("✓") + " " + rotulo + ui.fraco(valor)))
        else:
            resultado["ja"] += 1
            viva.fim(ui.trilho(ui.fraco("· " + rotulo + "em dia")))
    return resultado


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
                         + ", ".join(modelos.ESCADA[harness]), 2, "uso-invalido")
        if harness == "claude" and modelos.recusa_claude(valor, papel):
            return falha(f"--modelo claude:{papel}: {valor!r} não vale: {modelos.recusa_claude(valor, papel)}",
                         2, "uso-invalido")
        if harness == "opencode":
            lista = modelos.listar_opencode(os.path.realpath(a.projeto))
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


def _da_equipe(a, proj, kit, manifesto, oferece):
    """A entrada "Usar o ambiente da equipe": None quando não se oferece (sem pergunta no terminal, ou o projeto já
    tem o prumo); senão, o que a roda, com o que o fim lê do projeto depois de o ambiente chegar."""
    if not oferece or a.pelo_atualizar or os.path.exists(respostas.kit_json_path(proj)):
        return None

    return functools.partial(equipe.entrar, kit, proj, functools.partial(_ler_o_projeto, kit, proj, manifesto))


def _ler_o_projeto(kit, proj, manifesto):
    """(pendências, destinos, envio) de um projeto que acabou de receber o ambiente, lidos do disco."""
    ctx = montar_ctx(kit, proj, manifesto, respostas.resolver(proj, manifesto, {}))
    return _conferir_de_novo(ctx, [], modulos_do_motor(), [])


def por_terminar(proj):
    """O assistente ainda tem o que fazer neste projeto; é o que segura a mensagem da equipe no enviar. A conta que
    não sai não segura nada."""
    try:
        pendencias, destinos_dados, envio = _ler_o_projeto(KIT, proj, ler_manifesto(KIT))
    except Exception:
        return False
    return passos.por_terminar(passos.separar(pendencias, destinos_dados, problemas.NPX, envio)[0])


def _so_o_comando_da_equipe():
    """Onde não há a entrada da equipe no menu (sem terminal de setas), o comando que faz o mesmo."""
    return ("Para usar o ambiente que a equipe já guardou num repositório à parte, rode "
            + problemas.comando(problemas.NPX + " ambiente clonar <url>"))


def _ler_destinos(a, proj):
    """O --ambiente e o --destino como destinos por grupo, sobre o git.destinos gravado quando só veio
    --destino; None quando nenhum veio. Devolve o código de saída quando a flag não vale: par mal formado,
    grupo ou destino desconhecido, junto com --ignorar ou --versionar, ou a combinação que o destinos.py recusa."""
    if a.ambiente is None and not a.destino:
        return None
    if a.ignorar is not None or a.versionar is not None:
        return falha("--ambiente e --destino não valem junto com --ignorar nem --versionar: a escolha por grupo "
                     "e o par legado não ficam juntos; use um dos dois", 2, "uso-invalido")
    trocas = {}
    for par in a.destino or []:
        grupo, sep, destino = par.partition("=")
        if not sep or grupo not in destinos.GRUPOS_PADRAO or destino not in (destinos.PROJETO, destinos.MAQUINA, destinos.APARTE):
            return falha(f"--destino {par!r}: use GRUPO=projeto, GRUPO=maquina ou GRUPO=aparte, com o grupo entre "
                         + ", ".join(destinos.GRUPOS_PADRAO), 2, "uso-invalido")
        trocas[grupo] = destino
    try:
        return acoes_mod.destinos_das_flags(sobreposto.git_que_vale(proj).get("destinos"), a.ambiente, trocas)
    except destinos.ErroDestinos as erro:
        return falha(f"instalar: {erro}", 2, "uso-invalido")


def _conferir_projeto(a, proj, kit):
    """O --projeto: pasta que existe, fora do kit, com o kit.json (se houver) legível. Antes de ler o kit.json,
    devolve à pasta o que falta do ambiente (com --simular, só diz o que falta). Devolve o código de saída do
    que não vale, ou None."""
    if not os.path.isdir(proj):
        return falha(f"--projeto: a pasta {a.projeto} não existe; crie-a ou aponte para o projeto", 1, "projeto-invalido")
    if os.path.commonpath([proj, kit]) == kit:
        return falha("--projeto não pode ser o kit nem uma pasta dentro dele; aponte para o projeto", 1, "projeto-invalido")
    try:  # antes do kit.json: o que falta na pasta volta, ou, com --simular, só se diz o que falta
        devolver_do_ambiente(proj, not a.simular)
    except sobreposto.ErroSobreposto as erro:
        return falha(f"instalar: {erro}", 1)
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


def _montar_args(a, etapas, flags, tela_interativa, da_equipe=None):
    """O que o resolver recebe: as flags já conferidas e as de escolha, como vieram."""
    return {"equipe": da_equipe, "etapas": etapas, "runtimes": flags["runtimes"], "opcionais": flags["opcionais"],
            "ignorar": a.ignorar, "versionar": a.versionar, "destinos": flags["destinos"],
            "trava": None if a.trava is None else a.trava == "sim",
            "anterior": a.anterior, "reconfigurar": a.reconfigurar, "modelos": flags["modelos"],
            "recomendado": a.recomendado, "tela": tela_interativa, "depois": set()}


@terminal.conversa()
def _perguntar_e_planejar(a, args, etapas, manifesto, proj, kit, tty, interativo, tela):
    """Resolve as respostas, planeja e, no terminal, mostra o plano e pede o de acordo. Devolve
    (ctx, acoes, motor), ou o código de saída: Esc ou Ctrl-C (130), cancelar (0) ou o que falta."""
    perguntar = perguntas.perguntar if interativo else None
    padroes, avisou = {}, False
    inicio = terminal.marca()
    while True:  # "voltar e corrigir" na confirmação refaz as perguntas com as respostas dadas
        try:
            r = respostas.resolver(proj, manifesto, dict(args, padroes=padroes), perguntar=perguntar)
        except KeyboardInterrupt:  # Esc ou Ctrl-C nas perguntas: nada foi escrito, e a pessoa fica sabendo
            cancelada()
            return 130
        except equipe.Encerrar as encerrada:  # o ambiente da equipe tem o próprio fim
            return encerrada.codigo
        r_plano = _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou, tela)
        if isinstance(r_plano, int):
            return r_plano
        ctx, acoes, motor = r_plano
        avisou = True
        previsao = ctx.get("previsao") or {}
        # nada a gravar num projeto que já tem o prumo: quem reabriu as escolhas só conclui ou volta
        nada = previsao.get("escreve") is False and not a.pelo_atualizar
        if not interativo or ctx.get("em_dia"):
            return ctx, acoes, motor  # em dia: não há o que confirmar
        if not tela:
            imprimir_plano(acoes, motor, proj)
        sys.stdout.flush()
        try:
            escolha = (perguntar_instalar(acoes, proj, a.pelo_atualizar, previsao.get("atualiza"), nada,
                                          previsao or None) if tela
                       else perguntar_seguir())
        except KeyboardInterrupt:
            cancelada(previsao.get("atualiza"))
            return 130
        if escolha == "voltar":
            padroes = {k: v for k, v in r["valor"].items() if r["origem"].get(k) == "tty"}
            terminal.apagar_desde(inicio)  # as perguntas e o resumo vão sair de novo
            if previsao:  # já instalado: o gravado também volta à pergunta, senão não haveria o que corrigir
                a.reconfigurar, args = True, dict(args, reconfigurar=True)
            continue
        if escolha == "cancelar":
            if tela:
                cancelada(previsao.get("atualiza"))
            else:
                print("instalação cancelada: nada foi escrito", file=sys.stderr)
            return 0
        ctx["em_dia"] = nada  # concluir termina como o em dia: nada se executa
        return ctx, acoes, motor


def _simular(acoes, motor, ctx, proj, kit, tela):
    """O --simular: descreve o plano e as pendências, sem escrever nada."""
    # fora das pendências, que ligar o servidor é opcional; no fim, o "Falta você" já traz os passos
    destinos_dados = ctx["respostas"]["valor"].get("destinos") or {}
    opcional = None  # antes de o ambiente existir, o comando da linha seria recusado
    if sobreposto.ligado(proj):
        opcional = passos_ambiente.opcional_do_ambiente(destinos_dados, problemas.NPX,
                                                        _envio_do_ambiente(proj, destinos_dados))
    if tela:
        simular_tela(acoes, proj, pendencias_do_estado(ctx, acoes, motor), kit,
                     ctx["respostas"]["valor"].get("runtimes"), opcional)
        return 0
    imprimir_plano(acoes, motor, proj)
    mostrar_pendencias(pendencias_do_estado(ctx, acoes, motor), opcional)
    frase(proj, kit)
    return 0


def main(argv=None):
    manifesto = ler_manifesto(KIT)
    catalogo = (manifesto or {}).get("opcionais") or {}
    a = ajuda.montar(catalogo).parse_args(argv)
    if manifesto is None:
        return falha(f"maquina.json do kit não lido em {KIT}: confira se o kit está inteiro", 1, "kit-incompleto")

    etapas = [e for e in respostas.ETAPAS if e in (a.etapa or respostas.ETAPAS)]
    proj = os.path.realpath(a.projeto)
    kit = os.path.realpath(KIT)
    codigo = _conferir_projeto(a, proj, kit)  # antes das flags: a lista de modelos sai da pasta do projeto
    if codigo is not None:
        return codigo
    flags = _ler_flags(a, catalogo)
    if isinstance(flags, int):
        return flags
    codigo = _conferir_kit_limpo(a, etapas)
    if codigo is not None:
        return codigo

    flags["destinos"] = _ler_destinos(a, proj)
    if isinstance(flags["destinos"], int):
        return flags["destinos"]

    tela, tty, interativo = _abrir_a_saida(a, proj)
    args = _montar_args(a, etapas, flags, tela and interativo,
                        _da_equipe(a, proj, kit, manifesto, tela and interativo))
    if (interativo and not terminal.disponivel() and not a.pelo_atualizar
            and not os.path.exists(respostas.kit_json_path(proj))):
        print(_so_o_comando_da_equipe(), flush=True)
    plano = _perguntar_e_planejar(a, args, etapas, manifesto, proj, kit, tty, interativo, tela)
    if isinstance(plano, int):
        return plano
    ctx, acoes, motor = plano

    if a.simular:
        return _simular(acoes, motor, ctx, proj, kit, tela)
    return _executar(a, acoes, motor, ctx, proj, kit, tela, interativo)


def _resolver_e_planejar(r, a, etapas, kit, proj, manifesto, tty, interativo, avisou, tela=False):
    """Do resolvido ao plano: o resumo das escolhas e as ações. Devolve (ctx, acoes, motor), ou o
    código de saída quando falta o que a etapa precisa."""
    if r["valor"]["runtimes"] and not tela:
        print(ui.fraco("  runtime   " + ", ".join(r["valor"]["runtimes"])))

    if "maquina" in etapas and r["valor"]["runtimes"] is None and not interativo:
        motivo = ("o --recomendado não achou agente no projeto nem nesta máquina" if a.recomendado
                  else "o --simular não pergunta" if a.simular and tty
                  else "sem terminal para perguntar")
        da_equipe = "" if os.path.exists(respostas.kit_json_path(proj)) else ". " + _so_o_comando_da_equipe()
        return falha(motivo + ", e a etapa maquina precisa dos runtimes: "
                     "passe --runtimes claude, opencode ou os dois" + da_equipe, 2, "sem-terminal")

    try:
        motor = modulos_do_motor()
    except ImportError as e:
        return falha(f"instalar: o kit está incompleto, falta o motor das etapas: {e}", 1, "kit-incompleto")
    if acoes_mod.aparte_pedido(a.etapa, r["valor"].get("destinos")) and respostas.raiz_git(proj) != proj:
        return falha("instalar: " + acoes_mod.SEM_GIT_APARTE % proj, 2, "uso-invalido")
    ctx = montar_ctx(kit, proj, manifesto, r)
    acoes = planejar(ctx, etapas, motor)
    v2 = opencode_2(sinais(proj, r["valor"]))
    aviso_oc = aviso_opencode_2(v2) if v2 else None
    if tela:  # a árvore suja já saiu na verificação; os avisos de modelo e o do OpenCode, no resumo
        com_volta = interativo and terminal.disponivel()  # sem seletor não há ← a oferecer
        if os.path.exists(respostas.kit_json_path(proj)):
            ctx["previsao"] = previsao_mod.prever(kit, proj, acoes, r["valor"].get("destinos"))
        previsao = ctx.get("previsao")
        # quem reabriu as escolhas confirma mesmo sem nada a gravar: ainda pode voltar e trocar
        ctx["em_dia"] = bool(previsao) and not (previsao["escreve"] or a.reconfigurar or a.pelo_atualizar)
        resumo = resumo_tela(r, acoes, proj, modelos_resolvidos(r["valor"]), aviso_oc,
                             com_volta and not ctx["em_dia"], previsao)
        terminal.mostrar(resumo + [ui.trilho()])
        return ctx, acoes, motor
    if not avisou:
        avisar_arvore_suja(proj)
    for linha in resumo_escolhas(r):
        print(linha)
    for linha in modelos.avisos(modelos_resolvidos(r["valor"])):
        for pedaco in ui.envolver("aviso: " + linha, recuo=2, largura=ui.largura()):
            print(ui.aviso(pedaco))
    if aviso_oc:
        for pedaco in ui.envolver("aviso: " + aviso_oc, recuo=2, largura=ui.largura()):
            print(ui.aviso(pedaco))
    return ctx, acoes, motor


def _ligar_ambiente(a, ctx, proj, tela):
    """O sobreposto do ambiente, depois dos arquivos e do git: None quando não se pede ou deu certo, ou o código de saída."""
    escolhidos = ctx["respostas"]["valor"].get("destinos")
    if not acoes_mod.aparte_pedido(a.etapa, escolhidos):
        return None
    codigo, valor = acoes_mod.ligar_ambiente(proj, escolhidos, ctx.get("kit_do_ambiente"))
    if codigo:
        return falha("instalar: o ambiente à parte não ficou pronto: " + valor, 1)
    rotulo = "ambiente à parte"
    print(ui.trilho(ui.ok("✓") + " " + rotulo.ljust(LARGURA_FASE) + ui.fraco(ui.curto(valor))) if tela
          else "  " + ui.etapas([{"tipo": "ok", "rotulo": rotulo, "valor": ui.curto(valor)}])[0])
    return None


def _envio_do_ambiente(proj, destinos_do_ambiente):
    """O estado do envio, para o "Falta você": None sem grupo à parte, sem ligação ou sem servidor confirmado;
    senão, o que há por salvar ou por enviar."""
    if not any(destinos_do_ambiente.get(g) == destinos.APARTE for g in destinos.GRUPOS_PADRAO):
        return None
    gitdir = sobreposto.ligado(proj)
    if not gitdir or not varredura.host_confirmado(gitdir):
        return None
    a_salvar, a_enviar = por_enviar(proj)
    if a_salvar:
        return passos_ambiente.A_SALVAR
    return passos_ambiente.A_ENVIAR if a_enviar else passos_ambiente.EM_DIA


def _ler_registro(proj):
    """O kit.json como está no disco, em bytes; None quando o projeto não tem um."""
    try:
        with open(respostas.kit_json_path(proj), "rb") as f:
            return f.read()
    except OSError:
        return None


def _marcar_registro(resultado, proj, antes):
    """O fim conta o que o disco sofreu: o kit.json que mudou entra, com a versão quando foi ela que mudou."""
    depois = _ler_registro(proj)
    if antes is None or depois is None or depois == antes:
        return

    def versao_de(bruto):
        try:
            return json.loads(bruto.decode("utf-8")).get("versao") or ""
        except (ValueError, AttributeError):
            return ""

    nova = versao_de(depois)
    resultado["registro"] = nova if nova != versao_de(antes) else ""


def _dica_da_equipe(ctx, proj, registro_antes, resultado):
    """Para quem já tinha o prumo, em dia e sem servidor: o caminho de quem foi convidado depois de instalar."""
    em_dia = not resultado["feito"] and not aplicadas_do_kit(resultado.get("atualizar")) and "registro" not in resultado
    if (registro_antes is None or not em_dia
            or _envio_do_ambiente(proj, ctx["respostas"]["valor"].get("destinos") or {}) is not None):
        return
    print()
    for linha in ("Recebeu da equipe o endereço do ambiente?",
                  "Rode " + problemas.comando(problemas.NPX + " remover") + " (ele guarda uma cópia)",
                  "e depois " + problemas.comando(problemas.PACOTE + " instalar")):
        print(" " * ui.RECUO + ui.fraco(linha))


def _executar_tela(a, acoes, motor, ctx, proj, kit, interativo):
    """A execução no terminal: as fases, o erro com o caso do catálogo e o fechamento com o peso."""
    inicio = time.monotonic()
    previsao, em_dia = ctx.get("previsao") or {}, ctx.get("em_dia")
    registro = _ler_registro(proj)
    # em dia, nada se executa: o fim diz que está em dia e o que ainda falta fazer
    resultado = executar_tela([] if em_dia else acoes, motor, proj, previsao.get("atualiza"))
    resultado["atualizacao"] = previsao.get("atualiza")
    _marcar_registro(resultado, proj, registro)
    _dizer_heranca(resultado)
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
    codigo = None if em_dia else _ligar_ambiente(a, ctx, proj, True)
    if codigo:
        return codigo
    if a.pelo_atualizar:  # o atualizar continua o fio e fecha no peso dele
        print(ui.passo_feito("Escolhas aplicadas", "a atualização segue"))
        for linha in do_painel(resultado, proj, False):
            print(ui.trilho(linha))
        return 0
    atualizar = resultado.get("atualizar")
    do_atualizar = (pendencias_do_atualizar(atualizar)
                    if atualizar is not None and atualizar.get("codigo") not in (0, None) else [])
    valor = ctx["respostas"]["valor"]
    destinos_dados = valor.get("destinos") or {}
    fim_de = (resultado, pendencias_do_estado(ctx, acoes, motor) + do_atualizar, kit, valor.get("runtimes"),
              time.monotonic() - inicio, destinos_dados, _envio_do_ambiente(proj, destinos_dados))
    print(ui.trilho())
    if interativo:  # com pessoa para responder, o fim oferece abrir o assistente
        abrir.encerrar(*fim_de, proj, lambda: _conferir_de_novo(ctx, acoes, motor, do_atualizar))
    else:
        imprimir_fim(*fim_de, True, True, proj)
    _dica_da_equipe(ctx, proj, registro, resultado)
    return 0


def _conferir_de_novo(ctx, acoes, motor, do_atualizar):
    """Depois do assistente: (pendências, destinos, host) lidos do disco de agora. A resposta que o
    kit.json passou a ter vale sobre a de antes. ValueError quando o kit.json não se lê."""
    proj = ctx["proj"]
    if kit_json_ilegivel(proj):
        raise ValueError("kit.json ilegível")
    novo = respostas.resolver(proj, ctx["manifesto"], {})
    valor, origem = dict(ctx["respostas"]["valor"]), dict(ctx["respostas"]["origem"])
    for chave, de_onde in novo["origem"].items():
        if de_onde == "kit.json":
            valor[chave], origem[chave] = novo["valor"][chave], de_onde
    agora = montar_ctx(ctx["kit"], proj, ctx["manifesto"], dict(ctx["respostas"], valor=valor, origem=origem))
    destinos_dados = valor.get("destinos") or {}
    return (pendencias_do_estado(agora, acoes, motor) + do_atualizar, destinos_dados,
            _envio_do_ambiente(proj, destinos_dados))


def _executar(a, acoes, motor, ctx, proj, kit, tela=False, interativo=False):
    """Escreve o plano, relata e devolve o código de saída."""
    # antes de escrever, porque depois o da pasta já é outro: o salvo, quando o que está lá veio do git do código
    ctx["kit_do_ambiente"] = sobreposto.kit_salvo(proj) if os.path.exists(respostas.kit_json_path(proj)) else None
    if heranca.deve(proj):  # quem cria a lista é o atualizar, com o que saiu do kit: o modelo vazio não entra antes
        acoes = [x for x in acoes if x.get("destino") != heranca.LISTA]
    if tela:
        return _executar_tela(a, acoes, motor, ctx, proj, kit, interativo)
    registro = _ler_registro(proj)
    resultado = imprimir_execucao(acoes, motor, proj)
    _marcar_registro(resultado, proj, registro)
    _dizer_heranca(resultado)
    if resultado["interrompido"]:
        return falha("instalar: interrompido com %d ação(ões) aplicadas; o que foi aplicado fica, e "
                     "rodar de novo refaz só o que falta" % len(resultado["feito"]), 130)
    if resultado["falhou"]:
        imprimir_falha(resultado, kit)
        return 1
    codigo = _ligar_ambiente(a, ctx, proj, False)
    if codigo:
        return codigo

    pendencias = pendencias_do_estado(ctx, acoes, motor)
    atualizar = resultado.get("atualizar")
    if atualizar is not None and atualizar.get("codigo") not in (0, None):
        codigo = atualizar.get("codigo")
        print(f"aviso: o atualizar.py --aplicar saiu {codigo}; a instalação segue com a pendência.",
              file=sys.stderr)
        pendencias.extend(pendencias_do_atualizar(atualizar))
    valor = ctx["respostas"]["valor"]
    imprimir_fim(resultado, pendencias, kit, valor.get("runtimes"), 0.0, valor.get("destinos") or {},
                 _envio_do_ambiente(proj, valor.get("destinos") or {}), False, not a.pelo_atualizar, proj)
    if not a.pelo_atualizar:
        _dica_da_equipe(ctx, proj, registro, resultado)
    return 0


if __name__ == "__main__":
    sys.exit(main())
