"""Tela das escolhas da atualização: a pergunta de sim ou não, a escolha nova do kit, a linha com o que
está gravado e a decisão peça por peça (editada e sobra).

A pergunta vai ao seletor do fio quando há terminal, e à linha [S/n] quando não há. O kit vem de
`fonte.KIT` na hora da chamada, nunca por import de nome. Aqui se pergunta e se devolve o que a pessoa
escolheu; o que a escolha muda no projeto fica na borda e no comando.
"""
import json
import os
import subprocess
import sys

from instalador import acoes as acoes_mod
from instalador import destinos as D
from instalador import modelos as modelos_mod
from instalador import problemas as problemas_mod
from instalador import respostas as respostas_mod
from instalador import ui
from instalador.ambiente import pasta as pasta_mod
from instalador.ambiente import sobreposto as sobreposto_mod
from instalador.ambiente.contrato import ContratoAmbiente
from instalador.ambiente.vez import vez
from instalador.borda import fonte
from instalador.nucleo.caminhos import citadas, nome
from instalador.nucleo.pre_commit import HOOK_ORIGEM
from instalador.tela.relatorio import imprimir_detalhe

# A dica de cada ambiente no seletor; a ordem é a do destinos.ATALHOS.
DICAS_AMBIENTE = {
    "junto": "tudo vai ao git do projeto",
    "spec": "só a spec vai ao git; o resto fica nesta máquina",
    "maquina": "nada do ambiente vai ao git",
    "aparte": "o plano e a spec ganham um git próprio; enviar é escolha sua",
}


def em_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def cancelado_nas_perguntas(enfeita, ui_mod, resultado):
    """Ctrl-C ou Esc numa pergunta, daqui ou do instalar chamado daqui. Diz, e devolve 130. Não promete que nada
    mudou: o instalar chamado antes da pergunta pode ter aplicado uma escolha."""
    frase = "atualizar: cancelado; rodar de novo faz só o que falta"
    if enfeita and ui_mod is not None:
        print(ui_mod.MARGEM + ui_mod.fraco("■", sys.stderr, sys.stderr) + "  " + frase, file=sys.stderr)
    else:
        print("\n" + frase, file=sys.stderr)
    resultado.update(codigo=130, motivo="cancelado nas perguntas")
    return 130


def perguntar_sim_nao(texto, padrao):
    """Pergunta de terminal: Enter vale o padrão, e fim de entrada vale não. Ctrl-C sobe, e cancela."""
    try:
        resposta = input(f"{texto} [{'S/n' if padrao else 's/N'}] ").strip().lower()
    except EOFError:
        print("")
        return False
    return padrao if resposta == "" else resposta.startswith("s")


def chamar_instalar(proj, *args):
    """Roda o instalar para aplicar uma escolha. O 130 dele (Ctrl-C ou Esc lá dentro) cancela a atualização;
    outra falha vira uma linha, e a atualização segue. Devolve True quando ele saiu 0."""
    feito = subprocess.run([sys.executable, os.path.join(fonte.KIT, "instalar.py"), "--projeto", proj, *args,
                            "--pelo-atualizar"])
    codigo = getattr(feito, "returncode", 1)
    if codigo == 130:
        raise KeyboardInterrupt
    if codigo:
        print("atualizar: o instalar saiu %d e a escolha pode não ter sido aplicada; a atualização segue" % codigo,
              file=sys.stderr)
    return codigo == 0


def escolhas_na_atualizacao(proj, gravado):
    """Em terminal, a atualização oferece o que o kit trouxe de escolha nova e reabre as anteriores. Na raiz de um
    repositório, a primeira pergunta é o ambiente: se a pessoa troca, a prévia sai antes e só o sim chama o instalar
    com --ambiente. O instalar grava o kit.json, por isso quem chama relê o arquivo depois. Fora da raiz de um
    repositório (o git decide, também num worktree, em que o .git é arquivo) não há escolha de git."""
    gravado = _com_o_que_vale(proj, gravado)
    git = _git(gravado)
    if respostas_mod.na_raiz_git(proj):
        if trocar_ambiente(proj, gravado):
            return
        # com git.destinos válido, a escolha por grupo manda: a pergunta legada do versionar não sai
        if _destinos_gravados(gravado) is None and "versionar" not in git \
                and confirmar_no_fio("Escolha nova do kit: versionar spec/ e docs/ no git. Responder agora?", True):
            chamar_instalar(proj, "--etapa", "ignorar")
    if confirmar_no_fio("Mudar alguma escolha anterior (agentes, módulos, ignore, versionar, trava)?", False):
        chamar_instalar(proj, "--reconfigurar")


def trocar_ambiente(proj, gravado):
    """Pergunta o ambiente. Sem troca (ou sem seletor, ou com Esc), devolve False e nada é chamado. Com troca, a
    prévia sai antes, e só o sim chama o instalar com --ambiente. Devolve True quando a troca foi aplicada. Um
    projeto sem git.destinos gravado (só ignorar e versionar, a escolha legada) não é perguntado: a troca parte de
    um atalho gravado, e a escolha legada segue pelo --reconfigurar de sempre."""
    gravado = _com_o_que_vale(proj, gravado)
    if acoes_mod.destinos_validos(_git(gravado).get("destinos")) is None:
        return False
    atual = atalho_atual(gravado)
    escolhido = pergunta_ambiente(atual)
    if escolhido is None or escolhido == atual:
        return False
    antes = _destinos_gravados(gravado) or {}
    previa_da_troca(_rotulo_gravado(gravado) or "sem escolha gravada", antes, escolhido, proj)
    if not perguntar_sim_nao(f"Trocar o ambiente para {D.ROTULOS[escolhido]}?", False):
        return False
    if chamar_instalar(proj, "--ambiente", escolhido):  # o instalar cria ou religa o sobreposto; o que sai é daqui
        sair_do_sobreposto(proj, antes, D.ATALHOS[escolhido])
    return True


def pergunta_ambiente(atual):
    """O ambiente no seletor do fio (junto, spec ou maquina), com o atual marcado. Sem seletor, devolve None:
    nada muda. Esc e Ctrl-C sobem, e cancelam. Com um Personalizado, o primeiro (junto) vem marcado."""
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import terminal
        if not terminal.disponivel():
            return None
        opcoes = [{"valor": n, "rotulo": D.ROTULOS[n], "dica": DICAS_AMBIENTE[n]} for n in D.ATALHOS]
        indice = list(D.ATALHOS).index(atual) if atual else 0
        return terminal.selecionar("Onde fica o ambiente de IA?", opcoes, indice)
    except ImportError:
        return None


def previa_da_troca(rotulo_hoje, antes, escolhido, proj=None):
    """O que a troca faz, impresso antes do sim. Os grupos que saem do projeto (de no projeto para só nesta
    máquina ou para o repositório à parte) saem do índice, e o commit que os tira aparece no histórico do projeto.
    Com o projeto, diz também o que acontece ao sobreposto: o que nasce ou é religado, o que fica e o que sai dele."""
    novo = D.ATALHOS[escolhido]
    saem = [D.ROTULOS_GRUPOS[g] for g in D.GRUPOS_PADRAO if antes.get(g) == D.PROJETO and novo[g] != D.PROJETO]
    print("  hoje    " + rotulo_hoje)
    print("  depois  " + D.ROTULOS[escolhido])
    if saem:
        print("  Saem do projeto: " + ", ".join(saem) + ".")
        print("  Os arquivos do ambiente saem do índice do git, e esse commit aparece no histórico do projeto.")
    else:
        print("  Nenhum arquivo sai do projeto.")
    if proj is not None:
        for linha in _previa_do_sobreposto(proj, antes, novo):
            print("  " + linha)


def _previa_do_sobreposto(proj, antes, novo):
    """As linhas da prévia sobre o sobreposto: o que nasce ou é religado, o que fica desligado e o que sai do índice."""
    tinha = any(antes.get(g) == D.APARTE for g in D.GRUPOS_PADRAO)
    tera = any(novo[g] == D.APARTE for g in D.GRUPOS_PADRAO)
    linhas = []
    if tera:
        gitdir = _sobreposto_do_projeto(proj)
        if gitdir:
            linhas.append(f"O repositório do ambiente já existe em {gitdir}: é religado, e o salvar leva a ele o que entra.")
        else:
            caminho = os.path.join(ContratoAmbiente.BASE, ContratoAmbiente.nome_do_sobreposto(proj))
            linhas.append(f"O repositório do ambiente nasce em {caminho}, fora da pasta do projeto, "
                          "e o primeiro salvar leva o ambiente a ele, sem remoto.")
    elif tinha:
        linhas.append("O repositório do ambiente fica como está, com o que foi salvo nele, e nada dele é apagado. "
                      "Ele sai da ligação do projeto: trocar de volta para o repositório à parte o religa.")
    voltam = _grupos_que_voltam(antes, novo)
    if voltam and _sobreposto_vivo(proj):
        linhas.append("Saem do índice do repositório do ambiente, porque voltam ao projeto: "
                      + ", ".join(D.ROTULOS_GRUPOS[g] for g in voltam) + ". Os commits dele ficam.")
    return linhas


def _sobreposto_vivo(proj):
    """O git-dir do sobreposto ligado ao projeto, se ele existe de verdade; senão, None."""
    gitdir = sobreposto_mod.ligado(proj)
    return gitdir if gitdir and os.path.isfile(os.path.join(gitdir, "HEAD")) else None


def _sobreposto_do_projeto(proj):
    """O sobreposto que o instalar religa para este projeto: o ligado, ou o do nome padrão que ficou desligado."""
    padrao = os.path.join(ContratoAmbiente.BASE, ContratoAmbiente.nome_do_sobreposto(proj))
    return _sobreposto_vivo(proj) or (padrao if os.path.isfile(os.path.join(padrao, "HEAD")) else None)


def _grupos_que_voltam(antes, novo):
    """Os grupos que iam ao repositório à parte e passam a ir ao projeto."""
    return [g for g in D.GRUPOS_PADRAO if antes.get(g) == D.APARTE and novo[g] == D.PROJETO]


def _cobre(pasta_ou_arquivo, caminho):
    return caminho == pasta_ou_arquivo or (pasta_ou_arquivo.endswith("/") and caminho.startswith(pasta_ou_arquivo))


def sair_do_sobreposto(proj, antes, novo):
    """Depois da troca aplicada: o grupo que vai de à parte ao projeto sai do índice do sobreposto (o git rm
    --cached, que deixa os arquivos no lugar; o commit é do próximo salvar), e, sem grupo à parte, a ligação do
    projeto sai. O git-dir e os commits ficam intactos. Falha de git vira uma linha, e a troca já feita não volta."""
    gitdir = _sobreposto_vivo(proj)
    if not gitdir:
        return
    try:
        ficam = [c for g in D.GRUPOS_PADRAO if novo[g] == D.APARTE for c in D.GRUPOS_PADRAO[g]]
        voltam = [c for g in _grupos_que_voltam(antes, novo) for c in D.GRUPOS_PADRAO[g]
                  if not any(_cobre(f, c) for f in ficam)]
        if voltam:
            r = ContratoAmbiente.git_sobreposto(gitdir, proj, "rm", "-r", "-q", "--cached", "--ignore-unmatch",
                                                "--", *voltam)
            if r.returncode:
                raise sobreposto_mod.ErroSobreposto(r.stderr.strip())
        if not ficam:
            sobreposto_mod.desligar(proj)
    except (sobreposto_mod.ErroSobreposto, OSError) as erro:
        print(f"  ambiente  o repositório do ambiente não foi acertado: {erro}")


def regravar_ambiente(proj, gravado, aplicar, avisos, ui_mod, itens=()):
    """O sobreposto ligado de um projeto com grupo à parte: o atualizar --aplicar regrava os ganchos, a varredura e
    o info/exclude dele, como regrava os hooks do projeto. Sem --aplicar não toca em nada. O que não regravou vira aviso.
    Antes, o que a atualização retirou da pasta sai do índice do ambiente (_tirar_do_ambiente), com os itens dela."""
    destinos = _destinos_gravados(_com_o_que_vale(proj, gravado))
    gitdir = _sobreposto_vivo(proj)
    if not aplicar or not gitdir:
        return
    _tirar_do_ambiente(gitdir, proj, itens, avisos, ui_mod)
    if destinos is None or not any(destinos[g] == D.APARTE for g in D.GRUPOS_PADRAO):
        return
    try:
        sobreposto_mod.regravar_com_o_novo(gitdir, proj, destinos)
    except (sobreposto_mod.ErroSobreposto, D.ErroDestinos, OSError) as erro:
        avisos.append(f"o repositório do ambiente {gitdir} não foi regravado: {erro}")
        imprimir_detalhe("  erro      ", avisos[-1], ui_mod)
        return
    imprimir_detalhe("  ajuste    ", "ambiente: ganchos, varredura e info/exclude do repositório do ambiente regravados", ui_mod)


def _com_o_que_vale(proj, gravado):
    """O gravado com o bloco git do kit.json salvo no ambiente, quando o da pasta veio do git do código. Só para ler: não
    é o que vai ao disco."""
    salvo = sobreposto_mod.kit_salvo(proj)
    return gravado if salvo is None else dict(gravado, git=json.loads(salvo)["git"])


def atalho_atual(gravado):
    """O nome do atalho (junto, spec ou maquina) que o projeto tem gravado, ou None (Personalizado, ou sem escolha)."""
    dest = _destinos_gravados(gravado)
    for nome_atalho, atalho in D.ATALHOS.items():
        if dest == atalho:
            return nome_atalho
    return None


def _git(gravado):
    return gravado.get("git") if isinstance(gravado.get("git"), dict) else {}


def _destinos_gravados(gravado):
    """O git.destinos gravado como dicionário grupo -> destino, ou None. A escolha legada (ignorar e versionar) não
    entra aqui: a tela só fala de atalho para o projeto que já tem escolha por grupo."""
    return acoes_mod.destinos_validos(_git(gravado).get("destinos"))


def _rotulo_gravado(gravado):
    """O nome da tela do que está gravado: o atalho, ou Personalizado com o que vai aonde. None sem escolha por grupo."""
    dest = _destinos_gravados(gravado)
    return D.rotulo(dest) if dest is not None else None


def confirmar_no_fio(texto, padrao):
    """Sim ou não no seletor do fio, quando há terminal para ele; senão, a linha [S/n]. Esc e Ctrl-C
    sobem, e cancelam, como na linha."""
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import terminal
        if terminal.disponivel():
            resposta = terminal.confirmar(texto, padrao)
            if resposta is not None:
                return resposta
    except ImportError:
        pass
    return perguntar_sim_nao(texto, padrao)


def linha_escolhas(proj, gravado):
    """Uma linha com o que está gravado e o comando que muda. Sem terminal, é tudo o que a atualização
    diz sobre escolhas: quem decide é quem roda o comando."""
    gravado = _com_o_que_vale(proj, gravado)
    git = _git(gravado)
    opc = gravado.get("opcionais") if isinstance(gravado.get("opcionais"), dict) else {}
    partes = []
    if gravado.get("runtimes"):
        partes.append("agentes " + ", ".join(gravado["runtimes"]))
    modulos = [k for k, v in sorted(opc.items()) if v is True]
    if modulos:
        partes.append("módulos " + ", ".join(modulos))
    catalogo = _catalogo()
    sinal = respostas_mod.sinal_release(proj)
    # o que o projeto não tem o sinal para usar (o release sem commitlint nem tag) a instalação desligou, não a pessoa:
    # citá-lo em todo atualizar seria ruído, e ele volta à linha quando o sinal passa a valer
    desligados = [k for k, v in sorted(opc.items()) if v is False
                  and not (catalogo.get(k, {}).get("padrao") == "sinal" and not sinal)]
    if desligados:
        partes.append("desligados " + ", ".join(desligados))
    for chave in ("ignorar", "versionar", "trava"):
        if chave in git:
            valor = {True: "sim", False: "nao"}.get(git[chave], git[chave]) if isinstance(git[chave], bool) else git[chave]
            partes.append(f"{chave} {valor}")
    rotulo = _rotulo_gravado(gravado)  # o ambiente gravado: o atalho, ou o Personalizado com o que vai aonde
    if rotulo:
        partes.append(rotulo)
    resumo = " · ".join(partes) or "sem escolhas gravadas"
    base = f"{problemas_mod.NPX} instalar --projeto {proj} --reconfigurar"
    texto = f"escolhas  {resumo}. Para mudar: {base}"
    if desligados:  # o que a pessoa pode ter desligado e se arrepender
        texto += f". Para ligar um dos desligados: {base} --opcional NOME=sim"
        recomendados = _recomendados(catalogo, sinal, desligados)
        if recomendados:
            texto += (f". Para ligar só os que o kit recomenda ({', '.join(recomendados)}): {base} "
                      + " ".join(f"--opcional {k}=sim" for k in recomendados))
    return problemas_mod.comando(texto)


def _catalogo():
    """O catálogo dos opcionais do kit (maquina.json)."""
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
        return json.load(f).get("opcionais", {})


def _recomendados(catalogo, sinal, desligados):
    """Dos opcionais desligados, os que o kit liga por padrão, pela regra da instalação: o catálogo diz sim (custo,
    rodape) ou diz sinal (release, só quando o projeto tem o sinal dele). O que o catálogo deixa sem padrão, como
    o navegador e os verificar-*, a regra do agente decide, e nunca entra aqui."""
    return [k for k in desligados if k in catalogo
            and respostas_mod.padrao_do_catalogo(catalogo[k], sinal)[0] is True]


def perguntar_peca(proj, i, itens):
    """A pergunta de uma peca editada ou sobra: "trocar" (apagar, na sobra) ou "manter"."""
    n = nome(proj, i["destino"])
    if i["estado"] == "sobra":
        titulo = "Apagar %s? O kit não tem mais este arquivo." % n
        sim, dica_sim = "apagar", "vai para o backup em ~/backups-ia"
    else:
        titulo = "Trocar %s pela versão do kit? Ela foi editada neste projeto." % n
        sim, dica_sim = "trocar pela do kit", "a sua cópia vai para o backup"
    nao = "fica desatualizada"
    ajuda = []
    vizinhos = [x for x in itens if x is not i and x.get("grupo") and x.get("grupo") == i.get("grupo")]
    if vizinhos:
        nao += ", com o grupo"
        ajuda.append("Mantida, ela e as peças do grupo %s ficam na versão de hoje." % i["grupo"])
    if i.get("origem") == HOOK_ORIGEM:
        ajuda.append("Trocada, as listas do projeto (o que não vai ao git) passam para o spec/_fontes/kit.json.")
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import terminal
        if terminal.disponivel():
            escolha = terminal.selecionar(titulo, [{"valor": "trocar", "rotulo": sim, "dica": dica_sim},
                                                   {"valor": "manter", "rotulo": "manter a minha", "dica": nao}],
                                          0, ajuda=ajuda)
            return escolha or "manter"
    except ImportError:
        pass
    for linha in ajuda:
        print("  " + linha)
    return "trocar" if perguntar_sim_nao(titulo + " (%s)" % nao, True) else "manter"


def decidir(proj, itens, aceitar, trocar):
    """A escolha de quem atualiza para cada editada e cada sobra: --aceitar troca todas, --trocar as
    que cita, o terminal pergunta peca por peca, e sem terminal fica como esta. Marca i["decisao"]."""
    pedidas = citadas(proj, trocar)
    pergunta = em_terminal() and not aceitar
    for i in itens:
        if i["estado"] not in ("editada", "sobra"):
            continue
        if aceitar or nome(proj, i["destino"]) in pedidas:
            i["decisao"] = "trocar"
        elif pergunta:
            i["decisao"] = perguntar_peca(proj, i, itens)
        else:
            i["decisao"] = "manter"


def devolver_do_ambiente(proj, escreve):
    """O começo do instalar e do atualizar num projeto ligado a um ambiente: o que falta na pasta volta antes de
    qualquer pergunta (com escreve), ou só se diz o que falta e se manda rodar o receber (sem escreve). Na worktree
    do ambiente, recusa nos dois modos. Sem ambiente ligado, não faz nada."""
    gitdir = _sobreposto_vivo(proj)
    if not gitdir:
        return
    sobreposto_mod.recusar_outra_pasta(gitdir, proj, so_worktree=True)
    if escreve:
        with vez(gitdir, proj):
            pasta_mod.devolver(gitdir, proj)
        return
    sumidos = pasta_mod.olhar(gitdir, proj).sumidos
    if sumidos:
        print(ui.plural(len(sumidos), "arquivo do ambiente não está na pasta",
                        "arquivos do ambiente não estão na pasta") + ":")
        pasta_mod.listar([pasta_mod.legivel(c) for c in sumidos])
        print(f"Para trazer de volta, rode `{problemas_mod.AMBIENTE} receber`.")


def _tirar_do_ambiente(gitdir, proj, itens, avisos, ui_mod):
    """Tira do índice do ambiente e da pasta o que a atualização retirou ou apagou e que o índice tem, mesmo
    editado. O que é só do código não entra na lista, e as outras seguem. O próximo salvar registra a saída."""
    caminhos = [os.fsencode(nome(proj, i["destino"])) for i in itens if i["estado"] in ("retirada", "apagada")]
    if not caminhos:
        return
    try:
        no_indice = set(pasta_mod.olhar(gitdir, proj).salvos)
        saem = [c for c in caminhos if c in no_indice]
        if saem:
            with vez(gitdir, proj):
                pasta_mod.apagar(gitdir, proj, saem)
            imprimir_detalhe("  ajuste    ", "ambiente: " + ui.plural(len(saem), "arquivo saiu", "arquivos saíram")
                             + " do repositório do ambiente", ui_mod)
    except (sobreposto_mod.ErroSobreposto, OSError) as erro:
        avisos.append(f"o repositório do ambiente não tirou o que a atualização retirou: {erro}")
        imprimir_detalhe("  erro      ", avisos[-1], ui_mod)


def modelos_do_kit_json(gravado):
    """Os modelos do opencode que o kit.json guarda, por papel; fica de fora o que não é texto e o marcador
    do kit, que não é modelo."""
    por = gravado.get("modelos")
    por = por.get("opencode") if isinstance(por, dict) else None
    if not isinstance(por, dict):
        return {}
    return {p: v for p, v in por.items() if isinstance(v, str) and v and v not in modelos_mod.MARCADORES_MODELO}


def acertar_modelos_opencode(a, proj, gravado, avisos, ui_mod):
    """Com o marcador do kit no lugar do modelo, o OpenCode não começa: a linha sai, ou ganha o modelo do
    kit.json, pela mesma função da etapa modelos do instalar. O que a pessoa escreveu fica. Devolve
    quantos avisos saíram que não seguram a saída."""
    com, ilegiveis = modelos_mod.lacunas_opencode(proj)
    for rel, motivo in ilegiveis:  # o arquivo é de quem usa: avisa, e não segura a saída
        imprimir_detalhe("  modelo    ", f"{rel}: {motivo}; o modelo dele não foi conferido", ui_mod)
    if not com:
        return len(ilegiveis)
    escolhas = modelos_do_kit_json(gravado)
    if not a.aplicar:
        papeis = modelos_mod.AGENTES_POR_PAPEL["opencode"]
        for rel in com:
            usados = [papeis[rel]] if rel in papeis else ["principal", "leve"]  # sem papel, é o opencode.json
            faz = "grava o modelo do kit.json" if any(p in escolhas for p in usados) else "tira a linha"
            imprimir_detalhe("  modelo    ", f"{rel}: modelo sem preencher, e o OpenCode não começa assim "
                                             f"(o --aplicar {faz})", ui_mod)
            avisos.append(f"{rel}: modelo sem preencher")
        return len(ilegiveis)
    parte = modelos_mod.aplicar(proj, {"opencode": escolhas or modelos_mod.SEM_ESCOLHA},
                                {"opencode": dict.fromkeys(escolhas, "kit.json")}, so=com)
    for linha in parte["feito"]:
        imprimir_detalhe("  modelo    ", linha, ui_mod)
    for linha in parte["falhou"]:
        avisos.append("modelo do opencode não gravado: " + linha)
        imprimir_detalhe("  modelo    ", avisos[-1], ui_mod)
    return len(ilegiveis)


def em_tty():
    """A saída é um terminal para apresentar; a UI decide cor ou ASCII. Pipe segue como antes."""
    import sys
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import ui
        return ui.em_terminal(), ui
    except ImportError:
        return False, None
