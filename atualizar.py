#!/usr/bin/env python3
"""Parte mecanica do ATUALIZAR.md: diagnostica e traz as copias diretas do kit, sem o modelo.

Uso (da raiz do projeto):
  python3 <kit>/atualizar.py            diagnostico, nao escreve nada
  python3 <kit>/atualizar.py --aplicar  copia o que pode ser copiado e diz o que ficou para a mao

As pecas vem do maquina.json do kit. Cada uma cai num estado:
  migrar    pre-commit com listas do projeto (ou feature sem devs): o --aplicar leva as listas ao kit.json
            e troca a copia; feature ganha devs: 1. Sem edicao fora das listas
  ok        igual a origem atual
  modo      igual, mas sem o bit de execucao que a origem tem
  defasada  igual a uma versao antiga da origem, no historico do git do kit: copia sem edicao
  falta     nao existe, e o sinal da peca vale neste projeto
  editada   diferente de toda versao da origem: alguem a mudou aqui
  fora      o sinal nao vale (outro runtime, sem hooks de commit): nao entra
  sobra     arquivo numa pasta de copia direta que a origem nao tem mais
  aposentada  arquivo que o kit entregou e declarou aposentado (maquina.json, "aposentadas"), ainda como ele
            o entregou: o --aplicar o apaga, sem perguntar, e o relatorio o nomeia como retirada. Editado
            pela pessoa, nao e aposentada: vira sobra, e a decisao e dela

O kit e soberano nas pecas dele. A copia intacta (defasada, falta, modo, migrar) se atualiza sozinha. A
editada e a sobra nao se sobrescrevem sem a pessoa: o --aplicar pergunta, peca por peca, se troca
pela do kit (ou apaga a sobra) ou mantem. --aceitar troca todas; --trocar CAMINHO, as que cita (os dois
ja aplicam); sem terminal, mantem e avisa. A copia que sai vai antes a um tgz em ~/backups-ia, e o
caminho sai na tela antes de escrever. No pre-commit trocado, as listas do projeto vao antes ao
kit.json (git.naoversionar, git.liberar, git.versionar_apesar), tambem com o resto editado: a troca
nao tira proteção que o projeto pos. A peca mantida fica desatualizada, e o grupo dela espera junto:
o harness e o que ele testa andam juntos. As travas que leem a guarda formam um grupo so (safety-net), e o
grupo de trava troca inteiro: a escolhida com outra editada mantida no grupo tambem fica, e a tela diz
quais citar juntas. Nao ha porte a mao, adaptacao registrada nem merge: o
registro antigo "adaptadas" do kit.json e ignorado e sai no --aplicar.

A copia intacta se reconhece pelo historico, nao por versao gravada: assim atualiza tambem o
projeto que nunca gravou versao. Com o kit sujo em peca do manifesto, o --aplicar recusa: copia suja
nao bate com commit nenhum e viraria editada no projeto. So o diagnostico roda.

Instancia (arquivo que o kit copia uma vez e nunca troca, porque o conteudo e do projeto) que falta: a que a
instalacao traria para as escolhas do projeto (o sinal vale, e o opcional dela, se tem, esta ligado) volta
sempre. Aparece como falta, o --aplicar a traz igual a origem e a saida diz o que voltou e por que; a de
lacunas volta e sai na lista da IA. A de sinal runtime so conta com a trava instalada. O opcional desligado,
ou ainda sem resposta, nao volta e nao e cobrado. O filtro e o da instalacao (copias.instancias_que_valem).

Peca com "lacunas" no manifesto (marcadores que a IA preenche com o que e do projeto) que o --aplicar
escreve e ainda tem marcador: o fim diz a frase para colar no agente.

Respostas do spec/_fontes/kit.json que este script aplica: runtimes (lista; vence a deteccao pelas
pastas) e opcionais ({"custo": false} deixa fora as pecas do modulo; sem resposta, entram, e o hook
do settings.json que ainda aponta para peca fora vira pendencia, porque falharia a cada chamada).

Atribuicao nao e resposta: nenhum projeto leva a marca do Claude Code no commit nem no PR. Onde ha
.claude/settings.json, o "attribution" vazio entra. O settings.json so e regravado se a regravacao
preserva o resto dele byte a byte; senao, fica pendente, para a mao.

O opencode fica na linha 1.x: o safety-net.js e da API de plugin da 1.x, e na 2.x a trava some sem
erro. Onde o opencode vale, o CLI na 2.x vira pendencia.

Versao: quando o --aplicar deixa toda copia direta em dia, grava a do kit em spec/_fontes/kit.json
(com a data; sem o caminho do kit, que e de cada maquina e se acha pela
convencao), e o aviso-kit.py avisa na sessao quando sai tag nova. Com copia
pendente, a versao gravada fica a anterior: ela diz o que o projeto tem, nao o que tentou ter.

O settings.json do projeto deve ao do kit os hooks das pecas que tem: a fiacao (a peca chega pela
copia, a fiacao nao, e o hook ficaria mudo sem ninguem saber) e, nas travas, o "onFailure": "block",
sem o qual a trava que falha libera a chamada. O --aplicar regrava os dois pela regra do attribution;
no formato proprio, a pendencia traz o trecho exato a colar. O mesmo vale para o allow: a regra do
kit que cita peca ou instancia presente entra se nenhuma regra do allow, do ask ou do deny do
projeto alcanca o script, citando-o em qualquer forma ou por curinga ou prefixo (sem ela, cada
chamada ao script pede permissao). Nenhuma regra sai: a do kit cuja peca nao existe fica. O env ganha as
chaves da espera do limite (CLAUDE_CODE_RETRY_WATCHDOG*) que o projeto nao tem; a que ele tem, com qualquer valor, fica.

Ajuste que nao e copia (atribuicao, hook orfao, sem fiacao ou sem a forma que barra, allow, CLI do
opencode, erro de --trocar) avisa
e sai 1, mas nao segura a versao: senao um settings.json de formato proprio prendia a versao para
sempre, e o aviso-kit dizia "versao desconhecida" em toda sessao de um projeto em dia.
Sai 0 quando nada ficou pendente; 1 quando ha o que aplicar (no diagnostico) ou resolver a mao.
"""
import datetime as dt
import json
import os
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import acoes as acoes_mod  # noqa: E402
from instalador.ajuda import AnalisadorPt  # noqa: E402
from instalador import com_painel  # noqa: E402
from instalador import copias as copias_mod  # noqa: E402
from instalador import git as git_do_kit  # noqa: E402
from instalador import pendencias as pendencias_mod  # noqa: E402
from instalador import problemas as problemas_mod  # noqa: E402
from instalador import versao as versao_mod  # noqa: E402
from instalador.borda.diagnostico import copiar, dentro_do_projeto, diagnosticar, fazer_backup  # noqa: E402,F401
from instalador.borda.instancias import faltantes  # noqa: E402
from instalador.borda import fonte  # noqa: E402
from instalador.borda import gravacao  # noqa: E402
from instalador.borda import heranca  # noqa: E402
from instalador.borda.fonte import alteradas, blob, executavel, historico, sujas, texto_do_blob  # noqa: E402,F401
from instalador.borda.migracao import VALIDADOR, base_do_hook, ler_texto, migravel_hook, migrar_features, migrar_hook, sem_devs  # noqa: E402,F401
from instalador.borda.projeto import OCULTA, atribuicao, aviso_opencode_2, opencode_2, sinais  # noqa: E402,F401
from instalador.borda.settings import acertar_allows, allows_devidos, env_devido, hooks_devidos, hooks_orfaos, ligar_env, ligar_hooks, trocar_orfaos  # noqa: E402
from instalador.nucleo.caminhos import citadas, nome  # noqa: E402,F401
from instalador.nucleo.estado import desligada, problema_de, segurar_a_trava  # noqa: E402,F401
from instalador.nucleo.features import inserir_devs  # noqa: E402,F401
from instalador.nucleo.pre_commit import HOOK_ORIGEM, LISTAS_HOOK, listas_do_hook, migracao_do_hook  # noqa: E402,F401
from instalador.ambiente import sobreposto as sobreposto_mod  # noqa: E402
from instalador.tela.escolhas import acertar_modelos_opencode, cancelado_nas_perguntas, decidir, devolver_do_ambiente, em_terminal, em_tty, escolhas_na_atualizacao, linha_escolhas, regravar_ambiente  # noqa: E402
from instalador.tela.relatorio import frase_de_atualizacao, imprimir_detalhe, imprimir_final_tty, imprimir_resumo_tty  # noqa: E402,F401

GIT = fonte.usar(KIT)  # o kit desta carga: o fonte guarda o KIT e o GIT, e o instalar lê o GIT daqui

ORDEM = ("migrar", "editada", "sobra", "aposentada", "defasada", "falta", "modo")


def aplicar(proj, itens, gravado, ui_mod=None):
    """O backup do que sai, a troca do que a pessoa aceitou (o pre-commit leva as listas ao kit.json
    antes), a migracao das listas e a copia do que esta defasado, falta ou perdeu o bit. Grupo com peca
    mantida fica parado inteiro. Devolve (feitas, grupos parados, backup, arquivos escritos)."""
    trocar = [i for i in itens if i.get("decisao") == "trocar"]
    backup = ""
    if trocar:
        backup = fazer_backup(proj, [i["destino"] for i in trocar])
        if backup is None:  # sem backup nao se troca nada: a copia do projeto fica
            imprimir_detalhe("  backup    ", "nao pôde ser gravado em ~/backups-ia: nada foi trocado", ui_mod)
            for i in trocar:
                i["decisao"] = "manter"
            trocar = []
        else:
            imprimir_detalhe("  backup    ", backup, ui_mod)  # antes de escrever: o caminho ja esta na tela
    parados = {i["grupo"] for i in itens if i["estado"] == "editada" and i.get("decisao") != "trocar"}
    feitos, escritos = 0, []
    for i in trocar:
        if i["estado"] == "sobra":
            if i.get("aposentada") and not dentro_do_projeto(proj, i["destino"]):
                continue  # o caminho sai do projeto por um link: o kit não apaga fora dele, nem a pedido
            os.remove(i["destino"])
            i["estado"] = "apagada"
        elif i.get("origem") == HOOK_ORIGEM:
            migrar_hook(proj, i, gravado, so_listas=True)
            escritos.append(i)
        else:
            copiar(i)
            i["estado"] = "ok"
            escritos.append(i)
        feitos += 1
    for i in itens:
        if i["estado"] == "aposentada" and i["grupo"] not in parados:  # intacta: sem backup, sem pergunta
            if not dentro_do_projeto(proj, i["destino"]):  # defesa: o diagnóstico já manda o de fora para sobra
                i["estado"] = "sobra"
                continue
            os.remove(i["destino"])
            i["estado"] = "retirada"
            feitos += 1
    for i in itens:
        if i["estado"] == "migrar" and i["grupo"] not in parados:
            migrar_hook(proj, i, gravado)
            escritos.append(i)
            feitos += 1
    for i in itens:
        if i["estado"] not in ("defasada", "falta", "modo") or i["grupo"] in parados:
            continue
        if i.get("instancia"):  # a instancia volta pela acao de copia do instalar, que nao toca no que existe
            if acoes_mod.executar([copias_mod.acao_de_copia(KIT, i)], proj)["falhou"]:
                continue
            escritos.append(i)
        elif i["estado"] != "modo":
            copiar(i)
            escritos.append(i)
        else:
            origem = os.path.join(KIT, i["origem"])
            os.chmod(i["destino"], os.stat(i["destino"]).st_mode | (0o111 if executavel(origem) else 0))
        i["estado"] = "ok"
        feitos += 1
    gravado.pop("adaptadas", None)  # o registro de adaptacao do modelo antigo nao vale mais
    return feitos, parados, backup, escritos


def com_lacunas(escritos):
    """As pecas escritas agora que ainda tem marcador de lacuna para a IA preencher."""
    saida = []
    for i in escritos:
        lacunas = i.get("lacunas") or []
        texto = ler_texto(i["destino"]) or ""
        if any(m in texto for m in lacunas):
            saida.append(i)
    return saida


def kit_json_invalido(caminho):
    """None se o kit.json falta ou e um objeto lido; senao o motivo, para nao regravar o que nao
    se conseguiu ler. O arquivo ausente e projeto novo, e vale."""
    if not os.path.exists(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return "nao e um JSON legivel"
    if not isinstance(dados, dict):
        return "nao e um objeto JSON"
    return None


def ler_argumentos(argv):
    """Os argumentos da linha de comando; --trocar e --aceitar ligam o --aplicar."""
    comando = problemas_mod.NPX + " atualizar"
    ap = AnalisadorPt(
        "prumo atualizar",
        "Compara os arquivos do prumo no projeto com os da versão nova. Um arquivo que você editou "
        "só é trocado se você aceitar.",
        comando=comando,
        exemplos=(comando, comando + " --aplicar", comando + " --aceitar"))
    ap.add_argument("--aplicar", action="store_true",
                    help="Traz os arquivos novos. Num terminal, pergunta arquivo por arquivo o que você editou.")
    ap.add_argument("--projeto", default=".", metavar="DIR",
                    help="A pasta do projeto. Sem esta opção, usa a pasta atual.")
    ap.add_argument("--trocar", action="append", default=[], metavar="CAMINHO",
                    help="Troca este arquivo editado pela versão do prumo, sem perguntar. "
                         "Se ele sobrou, apaga. Já aplica.")
    ap.add_argument("--aceitar", action="store_true",
                    help="Troca todo arquivo editado pela versão do prumo e apaga os que sobraram, "
                         "sem perguntar. Já aplica.")
    ap.add_argument("--escolhas", action="store_true",
                    help="Num terminal, pergunta de novo as escolhas da instalação e aplica o que mudou. "
                         "As cópias dos agentes e dos módulos vêm junto.")
    a = ap.parse_args(argv)
    if a.trocar or a.aceitar:  # escolher trocar ja e escolher escrever
        a.aplicar = True
    return a


def kit_json_lido(arq_versao):
    """O kit.json do projeto como dict; vazio se falta ou nao se le."""
    try:
        with open(arq_versao, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        dados = {}
    return dados


def validar_entrada(arq_versao, resultado):
    """(codigo, versao): 1 e o motivo no resultado se o kit.json ou o pacote barra; senao (None, versao)."""
    invalido = kit_json_invalido(arq_versao)
    if invalido:  # antes de carregar e de qualquer acao: o arquivo ilegivel nao se regrava
        resultado["motivo"] = "o kit.json " + invalido
        print(f"atualizar: o {arq_versao} {invalido}: corrija ou apague o arquivo e rode de novo",
              file=sys.stderr)
        print("  roteiro: " + problemas_mod.dica("kit-json-invalido"), file=sys.stderr)
        return 1, None
    versao = versao_mod.do_kit(KIT)  # a mesma regra do instalar e do remover
    if not GIT and not fonte.pacote():  # sem o historico nao ha defasada: diagnosticar assim enganaria
        resultado["motivo"] = "pacote incompleto: falta historico/pecas.json ou o version do package.json"
        print("atualizar: pacote incompleto: falta historico/pecas.json ou o version do package.json em " + KIT)
        print("           reinstalar pela versao fixada (npx @bsdesenv/prumo@X.Y.Z, como na doc), ou rodar o "
              "atualizar.py de um clone do prumo")
        print("  roteiro: " + problemas_mod.dica("pacote-incompleto"))
        return 1, None
    return None, versao


def abrir_fio(a, proj, arq_versao, versao, gravado, enfeita, ui_mod):
    """O topo do fio e a pergunta das escolhas; devolve o kit.json relido, que o instalar pode ter gravado."""
    if enfeita and ui_mod is not None:  # o topo do fio e o projeto conferido, antes de qualquer pergunta
        print(ui_mod.linha_de_abertura(versao, "atualização"))
        print(ui_mod.trilho())
        print(ui_mod.passo_feito("Projeto conferido", ui_mod.abreviar(proj)))
        instalado = gravado.get("versao") or ""
        if instalado and instalado == versao:
            print(ui_mod.trilho(ui_mod.ok("✓") + " instalado " + instalado + ", a mesma versão do kit"))
        else:
            print(ui_mod.trilho(ui_mod.aviso("!") + " instalado " + (instalado or "sem versão gravada")
                                + " · o kit tem " + versao))
        sys.stdout.flush()
    if (a.aplicar or a.escolhas) and em_terminal() and os.path.isdir(os.path.dirname(arq_versao)):
        escolhas_na_atualizacao(proj, gravado)  # o instalar grava o kit.json: relê-se abaixo
        gravado = kit_json_lido(arq_versao)
    return gravado


def diagnosticar_projeto(a, proj, arq_versao, versao, gravado, enfeita, ui_mod):
    """(antes, itens, parados): o kit.json como estava, o diagnostico das pecas e a linha do projeto e das escolhas."""
    antes = json.dumps(gravado, sort_keys=True)
    itens, parados = diagnosticar(proj, gravado)
    itens += faltantes(proj, itens, parados, gravado, a.aplicar)  # a instancia que falta e falta como outra peca
    if not (enfeita and ui_mod is not None):
        print(f"atualizar: kit {versao}, projeto {proj} em {gravado.get('versao') or 'versao nao gravada'}")
    if os.path.isdir(os.path.dirname(arq_versao)):
        rotulo = "escolhas  "
        texto = linha_escolhas(proj, gravado)
        imprimir_detalhe("  " + rotulo, texto[len(rotulo):], ui_mod)
    return antes, itens, parados


def barrar_kit_sujo(a, resultado, ui_mod):
    """1 se o --aplicar nao pode correr (kit sujo ou nao conferido), dizendo o motivo; senao None."""
    try:
        suja = (sujas() if GIT else alteradas()) if a.aplicar else []
    except (OSError, ValueError, KeyError) as e:  # sem saber se o kit esta limpo, nao aplica
        imprimir_detalhe("  kit  ", "não deu para conferir se o kit tem mudança não commitada: %s" % e, ui_mod)
        imprimir_detalhe("  ", "nada foi aplicado; confira o git do kit e rode de novo", ui_mod)
        resultado["motivo"] = "kit não conferido: %s" % e
        return 1
    if suja and GIT:
        imprimir_detalhe("  kit sujo  ",
                         "mudanca nao commitada em peca do manifesto: " + ", ".join(suja),
                         ui_mod)
        imprimir_detalhe("            ",
                         "copia suja nao bate com commit nenhum e viraria editada no projeto:",
                         ui_mod)
        imprimir_detalhe("            ",
                         "commitar (ou descartar) no kit antes de aplicar ou trocar",
                         ui_mod)
        imprimir_detalhe("            ", "roteiro: " + problemas_mod.dica("kit-sujo"), ui_mod)
        resultado["motivo"] = "kit sujo: " + ", ".join(suja)
        return 1
    if suja:
        imprimir_detalhe("  kit alterado  ",
                         "arquivo do pacote difere do registrado no historico: " + ", ".join(suja),
                         ui_mod)
        imprimir_detalhe("                ",
                         "copia alterada nao bate com versao nenhuma do kit e viraria editada no projeto:",
                         ui_mod)
        imprimir_detalhe("                ",
                         "reinstalar o pacote (ou desfazer a mudanca) antes de aplicar ou trocar",
                         ui_mod)
        imprimir_detalhe("                ", "roteiro: " + problemas_mod.dica("kit-sujo"), ui_mod)
        resultado["motivo"] = "kit alterado: " + ", ".join(suja)
        return 1
    return None


def decidir_e_aplicar(a, proj, itens, parados, gravado, avisos, enfeita, ui_mod, resultado):
    """(codigo, feitos, parados, escritos): a escolha de cada editada e sobra, a herança da lista de guarda
    e, com --aplicar, a troca; 130 se cancelado."""
    escolhiveis = {nome(proj, i["destino"]) for i in itens if i["estado"] in ("editada", "sobra")}
    for dado in a.trocar:
        if nome(proj, os.path.normpath(os.path.join(proj, os.path.expanduser(dado)))) not in escolhiveis \
                and next(iter(citadas(proj, [dado]))) not in escolhiveis:
            avisos.append(f"--trocar {dado}: não é peça editada nem sobra do kit neste projeto")
            imprimir_detalhe("  erro      ", avisos[-1], ui_mod)
    escritos = []
    feitos = 0
    if a.aplicar:
        try:
            decidir(proj, itens, a.aceitar, a.trocar)
        except KeyboardInterrupt:
            return cancelado_nas_perguntas(enfeita, ui_mod, resultado), feitos, parados, escritos
        segurar_a_trava(itens)
    # a trava que a pessoa mantém segue a velha, que lê a conf: sem herança agora, e a lista vazia não entra
    mantida = a.aplicar and any(i["grupo"] == "safety-net" and i["estado"] == "editada" and i.get("decisao") != "trocar"
                                for i in itens)
    if mantida:
        itens[:] = [i for i in itens if not i.get("herdada")]
    try:  # antes das cópias: depois delas a lista do modelo, vazia, já existe
        linhas, sairam = ([], []) if mantida else heranca.herdar(proj, a.aplicar)
    except (OSError, ValueError) as e:
        resultado["motivo"] = "a lista de guarda não foi criada: %s" % e
        imprimir_detalhe("  erro      ", resultado["motivo"], ui_mod)
        return 1, feitos, parados, escritos
    if linhas:
        resultado.update(heranca=linhas, sairam=sairam)
    for linha in linhas:
        imprimir_detalhe("  guarda    ", linha, ui_mod)
    if a.aplicar:
        resultado["trocadas"] = sum(1 for i in itens if i["estado"] in ("migrar", "defasada", "modo", "aposentada"))
        feitos, parados, _, escritos = aplicar(proj, itens, gravado, ui_mod)
        resultado["aplicadas"] = feitos
        if not (enfeita and ui_mod is not None):  # no fio, o diagnóstico já conta as aplicadas
            imprimir_detalhe("  aplicado: ", f"{feitos} peca(s)", ui_mod)
    return None, feitos, parados, escritos


def relatar_estados(a, proj, itens, parados, feitos, enfeita, ui_mod):
    """O resumo do fio e uma linha por peca fora de dia, as retiradas, a contagem e o roteiro."""
    if enfeita and ui_mod is not None:
        imprimir_resumo_tty(ui_mod, itens, feitos if a.aplicar else 0, a.aplicar)
    for estado in ORDEM:
        for i in itens:
            if i["estado"] == estado and not i.get("herdada"):
                nota, n = "", nome(proj, i["destino"])
                if estado in ("editada", "sobra"):
                    grupo = "" if i.get("sozinha", True) or estado == "sobra" else f"; o grupo {i['grupo']} espera junto"
                    if not a.aplicar:
                        verbo = "apaga" if estado == "sobra" else "troca pela do kit"
                        nota = f"  (o --aplicar pergunta se {verbo}{grupo})"
                    else:
                        nota = f"  (mantida: fica desatualizada{grupo}; --trocar {n} troca)"
                    if i.get("segura"):
                        juntas = " ".join(f"--trocar {nome(proj, x['destino'])}" for x in itens
                                          if x["grupo"] == i["grupo"] and (x.get("segura") or x["estado"] == "editada"))
                        nota = f"  (não trocada: o grupo {i['grupo']} é de trava e troca inteiro; cite juntas: {juntas})"
                    if i.get("aposentada") and not dentro_do_projeto(proj, i["destino"]):
                        nota = "  (o kit aposentou este arquivo, mas o caminho passa por um link que sai do projeto: " \
                               "o kit não apaga fora dele)"
                    elif i.get("aposentada"):
                        nota += "  (o kit aposentou este arquivo, mas o conteúdo daqui não é o que ele entregou)"
                elif estado == "aposentada" and i["grupo"] not in parados:
                    nota = "  (o kit aposentou este arquivo, que está como ele entregou; o --aplicar apaga)"
                elif estado == "migrar":
                    nota = "  (as listas do projeto viram git.naoversionar, git.liberar e git.versionar_apesar " \
                           "no kit.json; a cópia do kit entra)"
                elif i.get("instancia"):
                    nota = f"  ({i['porque']}; o --aplicar o põe)"
                elif i["grupo"] in parados:
                    nota = f"  (espera o grupo {i['grupo']})"
                if enfeita and ui_mod is not None:
                    tinta = (ui_mod.ok if estado == "ok"
                             else ui_mod.aviso if estado in ("editada", "sobra", "aposentada", "defasada", "migrar")
                             else ui_mod.erro if estado in ("falta", "modo")
                             else None)
                    palavra = tinta("%-9s" % estado) if tinta else "%-9s" % estado
                else:
                    palavra = "%-9s" % estado
                imprimir_detalhe(f"  {palavra} ", f"{n}{nota}", ui_mod)
    for i in itens:  # a instância que voltou: o relatório diz o que e por quê
        if i.get("instancia") and i["estado"] == "ok" and not i.get("herdada"):
            imprimir_detalhe("  voltou    ", f"{nome(proj, i['destino'])}  ({i['porque']})", ui_mod)
    for i in itens:  # ninguém escolheu apagar a aposentada: o relatório diz o que o kit tirou
        if i["estado"] == "retirada":
            imprimir_detalhe("  retirada  ", f"{nome(proj, i['destino'])}  (o kit a aposentou, e estava como ele "
                                             "entregou)", ui_mod)
    conta =lambda e: sum(1 for i in itens if i["estado"] == e)
    if not (enfeita and ui_mod is not None):  # no fio, o diagnóstico acima já contou; a linha é da pipe
        imprimir_detalhe("  ", f"ok {conta('ok')} | fora {conta('fora')} (sinal ausente)", ui_mod)
    ids = []
    for i in itens:
        pid = problema_de(i, parados)
        if pid and pid not in ids:
            ids.append(pid)
    if ids:
        imprimir_detalhe("  roteiro   ", problemas_mod.dica(ids[0] if len(ids) == 1 else None), ui_mod)
        if len(ids) > 1:
            imprimir_detalhe("            ", "ids: " + ", ".join(ids), ui_mod)


def ajustar_pecas(a, proj, itens, gravado, pendente, avisos, ui_mod):
    """Features, instancias, hooks e allows; acrescenta em pendente e avisos, no lugar (+= de lista)."""
    for rel, feito in migrar_features(proj, a.aplicar):
        if feito:
            imprimir_detalhe("  migrar    ", f"{rel}: devs: 1 (grafo sem a pergunta de devs: um dev, "
                                             "sem frentes)", ui_mod)
        else:
            imprimir_detalhe("  migrar    ", f"{rel}: falta devs: 1 (o --aplicar põe; um dev, sem frentes)",
                             ui_mod)
            avisos.append(f"{rel}: falta devs")
    pendente += [i for i in itens if i["estado"] in ORDEM]
    orfaos = hooks_orfaos(proj, itens)
    if orfaos:
        linhas, pendentes = trocar_orfaos(proj, orfaos, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes
    devidos = hooks_devidos(proj, itens)
    if devidos:
        linhas, pendentes = ligar_hooks(proj, devidos, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes
    allows = allows_devidos(proj, itens, gravado)
    if allows:
        linhas, pendentes = acertar_allows(proj, allows, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes
    esperas = env_devido(proj)
    if esperas:
        linhas, pendentes = ligar_env(proj, esperas, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes


def conferir_ambiente(a, proj, gravado, avisos, ui_mod):
    """OpenCode 2.x, atribuicao e as lacunas aposentadas. Devolve quantas linhas destas saíram: não seguram
    a saída, e o fim as conta."""
    v2 = opencode_2(sinais(proj, gravado))
    if v2:
        imprimir_detalhe("  ambiente  ", aviso_opencode_2(v2), ui_mod)
        avisos.append(v2)
    atr = atribuicao(proj, a.aplicar) if sinais(proj, gravado)["claude"] else None
    if atr and atr != "ok":
        imprimir_detalhe("  ajuste    ", f".claude/settings.json: atribuicao {atr}", ui_mod)
        if atr != "aplicada":
            avisos.append(atr)
    velhas = pendencias_mod.lacunas_aposentadas(fonte.ler_manifesto(fonte.KIT), proj) + pendencias_mod.da_maquina_no_git(proj)
    for p in velhas:
        imprimir_detalhe(f"  {p['rotulo']:<8}  ", p["texto"], ui_mod)  # o arquivo é do dev: o kit não o mexe
    return len(velhas)


def gravar_kit_json(a, arq_versao, versao, gravado, antes, pendente, enfeita, ui_mod):
    """A porta e a versao gravadas, e o kit.json regravado so se algo mudou."""
    if a.aplicar and os.path.isdir(os.path.dirname(arq_versao)):
        # A porta diz onde o aviso de versao nova procura: vale com pendencia ou sem, senao o projeto
        # com uma editada nunca teria o aviso.
        gravado["porta"] = "clone" if GIT else "npm"
        no_fio = enfeita and ui_mod is not None
        if pendente:  # so copia fora de dia segura a versao: ela diz o que o projeto tem
            if no_fio:
                print(ui_mod.trilho(ui_mod.aviso("!") + " a versão fica em %s até resolver o que está acima"
                                    % (gravado.get('versao') or 'nenhuma')))
            else:
                imprimir_detalhe("  ", f"versao fica em {gravado.get('versao') or 'nenhuma'} ate resolver o "
                                       "que esta acima", ui_mod)
        else:
            gravado.update(versao=versao, atualizado_em=dt.date.today().isoformat())
            gravado.pop("kit", None)  # o caminho e de cada maquina, e o kit.json pode ir ao git
            if no_fio:
                print(ui_mod.trilho(ui_mod.ok("✓") + " versão gravada no projeto: " + versao))
            else:
                imprimir_detalhe("  ", f"versao gravada: {versao}", ui_mod)
    if json.dumps(gravado, sort_keys=True) != antes and os.path.isdir(os.path.dirname(arq_versao)):
        # so quando algo mudou: listas, versao ou porta
        gravacao.gravar_texto(arq_versao, json.dumps(gravado, indent=1, ensure_ascii=False) + "\n")


def fechar_relatorio(a, proj, itens, pendente, avisos, escritos, feitos, notas, enfeita, ui_mod, resultado):
    """O que so a IA faz, o fim do fio e o resultado para quem chama no mesmo processo; devolve o codigo."""
    # O que so a IA faz (a lacuna da peca trocada ou que voltou): o fim diz o que colar. Lidas so agora, depois
    # do modelo do opencode: a lacuna que o atualizar acertou nao e trabalho de ninguem
    lacunas = com_lacunas(escritos)
    de_peca = [i for i in lacunas if not i.get("instancia")]
    de_volta = [i for i in lacunas if i.get("instancia")]
    trabalho = (["%d peça(s) trocada(s) têm lacunas para a IA preencher" % len(de_peca)] if de_peca else []) + (
        ["%d arquivo(s) que voltaram têm lacunas para a IA preencher" % len(de_volta)] if de_volta else [])
    tty = enfeita and ui_mod is not None
    frase = frase_de_atualizacao(proj, "Abra o agente nesta pasta e cole:" if tty else "cole no agente:", tty)
    if tty:
        trabalho_tty = ([ui_mod.plural(len(de_peca), "peça trocada tem", "peças trocadas têm")
                         + " lacunas para a IA preencher"] if de_peca else []) + (
            [ui_mod.plural(len(de_volta), "arquivo que voltou tem", "arquivos que voltaram têm")
             + " lacunas para a IA preencher"] if de_volta else [])
        imprimir_final_tty(ui_mod, itens, pendente, avisos, feitos if a.aplicar else 0, a.aplicar,
                           trabalho=trabalho_tty, frase=frase, notas=notas)
    elif trabalho:
        chamada, texto = frase
        print("Próximo passo — %s%s" % (" e ".join(trabalho), "; " + chamada if chamada else "."))
        print("  " + texto)
    resultado["lacunas"] = [nome(proj, i["destino"]) for i in lacunas]
    resultado.update(codigo=1 if pendente or avisos else 0, avisos=[str(x) for x in avisos],
                     pendentes=[{"estado": i["estado"], "caminho": nome(proj, i["destino"])} for i in pendente])
    return resultado["codigo"]


def main(argv=None, resultado=None):
    """argv como o da linha de comando (None: sys.argv). Quem chama no mesmo processo, como o
    instalar, passa um dict em resultado, e o main o preenche com o que a saida diz em texto:
    {"codigo", "aplicadas", "trocadas" (as que já estavam no projeto, em versão antiga), "pendentes":
    [{"estado", "caminho"}], "esperam": [caminho], "avisos": [str], "motivo"}; com a lista de guarda herdada,
    também "heranca" (as linhas da tela) e "sairam" (caminhos); se a cópia do painel não trocou, "painel" (a
    frase). Um "kit_json" no dict vale no lugar do gravado no projeto.
    Com "modelos_com_quem_chama" no dict, o modelo do opencode fica para a etapa modelos de quem chama."""
    if resultado is None:
        resultado = {}
    modelos_depois = resultado.pop("modelos_com_quem_chama", False)
    resultado.update(codigo=1, aplicadas=0, pendentes=[], avisos=[], motivo=None)
    a = ler_argumentos(argv)
    proj = os.path.realpath(a.projeto)
    try:  # antes do kit.json: o que falta na pasta volta, ou só se diz o que falta (sem --aplicar)
        devolver_do_ambiente(proj, a.aplicar or a.escolhas)
    except sobreposto_mod.ErroSobreposto as erro:
        resultado["motivo"] = str(erro)
        print(f"atualizar: {erro}", file=sys.stderr)
        return 1
    arq_versao = os.path.join(proj, "spec", "_fontes", "kit.json")
    codigo, versao = validar_entrada(arq_versao, resultado)
    if codigo:
        return codigo
    gravado = resultado.pop("kit_json", None) or kit_json_lido(arq_versao)  # o instalar manda o que vai gravar
    enfeita, ui_mod = em_tty()
    try:
        gravado = abrir_fio(a, proj, arq_versao, versao, gravado, enfeita, ui_mod)
    except KeyboardInterrupt:
        return cancelado_nas_perguntas(enfeita, ui_mod, resultado)
    antes, itens, parados = diagnosticar_projeto(a, proj, arq_versao, versao, gravado, enfeita, ui_mod)
    codigo = barrar_kit_sujo(a, resultado, ui_mod)
    if codigo:
        return codigo
    pendente, avisos = [], []
    codigo, feitos, parados, escritos = decidir_e_aplicar(a, proj, itens, parados, gravado, avisos,
                                                          enfeita, ui_mod, resultado)
    if codigo:
        return codigo
    relatar_estados(a, proj, itens, parados, feitos, enfeita, ui_mod)
    ajustar_pecas(a, proj, itens, gravado, pendente, avisos, ui_mod)
    saidas = itens + [{"destino": os.path.join(proj, c), "estado": "retirada"} for c in resultado.get("sairam", ())]
    git_do_kit.acertar_atalho(proj, a.aplicar or a.escolhas, lambda s: imprimir_detalhe("  ", s, ui_mod))
    regravar_ambiente(proj, gravado, a.aplicar, avisos, ui_mod, saidas)  # o sobreposto ligado, só com --aplicar
    notas = conferir_ambiente(a, proj, gravado, avisos, ui_mod)
    resultado["esperam"] = [nome(proj, i["destino"]) for i in pendente  # paradas pela editada do mesmo grupo
                            if i["estado"] in ("migrar", "defasada", "falta", "modo", "aposentada")
                            and i["grupo"] in parados]
    if not modelos_depois and sinais(proj, gravado)["opencode"]:
        notas += acertar_modelos_opencode(a, proj, gravado, avisos, ui_mod)
    # a cópia do painel troca antes da versão: a velha, ao ver o kit mais novo, para de desenhar
    with com_painel.copia_nova(proj, a.aplicar) as falha_do_painel:
        gravar_kit_json(a, arq_versao, versao, gravado, antes, pendente, enfeita, ui_mod)
    codigo = fechar_relatorio(a, proj, itens, pendente, avisos, escritos, feitos, notas, enfeita, ui_mod, resultado)
    if falha_do_painel:
        print((" " * ui_mod.RECUO if enfeita and ui_mod is not None else "") + falha_do_painel)
        resultado["painel"] = falha_do_painel
    return codigo


if __name__ == "__main__":
    sys.exit(main())
