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

from instalador import problemas as problemas_mod
from instalador import respostas as respostas_mod
from instalador.borda import fonte
from instalador.nucleo.caminhos import citadas, nome
from instalador.nucleo.pre_commit import HOOK_ORIGEM


def em_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def perguntar_sim_nao(texto, padrao):
    """Pergunta de terminal: Enter vale o padrão, e fim de entrada ou Ctrl-C vale não."""
    try:
        resposta = input(f"{texto} [{'S/n' if padrao else 's/N'}] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("")
        return False
    return padrao if resposta == "" else resposta.startswith("s")


def escolhas_na_atualizacao(proj, gravado):
    """Em terminal, a atualização oferece o que o kit trouxe de escolha nova e reabre as anteriores. O
    instalar grava o kit.json, por isso quem chama relê o arquivo depois. Fora da raiz de um
    repositório (o git decide, também num worktree, em que o .git é arquivo) não há escolha de git."""
    instalar = os.path.join(fonte.KIT, "instalar.py")
    git = gravado.get("git") if isinstance(gravado.get("git"), dict) else {}
    if respostas_mod.na_raiz_git(proj) and "versionar" not in git \
            and confirmar_no_fio("Escolha nova do kit: versionar spec/ e docs/ no git. Responder agora?", True):
        subprocess.run([sys.executable, instalar, "--projeto", proj, "--etapa", "ignorar", "--pelo-atualizar"])
    if confirmar_no_fio("Mudar alguma escolha anterior (agentes, módulos, ignore, versionar, trava)?", False):
        subprocess.run([sys.executable, instalar, "--projeto", proj, "--reconfigurar", "--pelo-atualizar"])


def confirmar_no_fio(texto, padrao):
    """Sim ou não no seletor do fio, quando há terminal para ele; senão, a linha [S/n]. Esc e Ctrl-C
    valem não, como na linha."""
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import terminal
        if terminal.disponivel():
            try:
                resposta = terminal.confirmar(texto, padrao)
            except KeyboardInterrupt:
                return False
            if resposta is not None:
                return resposta
    except ImportError:
        pass
    return perguntar_sim_nao(texto, padrao)


def linha_escolhas(proj, gravado):
    """Uma linha com o que está gravado e o comando que muda. Sem terminal, é tudo o que a atualização
    diz sobre escolhas: quem decide é quem roda o comando."""
    git = gravado.get("git") if isinstance(gravado.get("git"), dict) else {}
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


def em_tty():
    """A saída é um terminal para apresentar; a UI decide cor ou ASCII. Pipe segue como antes."""
    import sys
    try:
        sys.path.insert(0, fonte.KIT)
        from instalador import ui
        return ui.em_terminal(), ui
    except ImportError:
        return False, None
