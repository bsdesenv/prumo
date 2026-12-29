"""O painel visto pelo instalar, pelo atualizar e pelo remover: o único lugar do kit que o chama.

O painel só se importa dentro das funções, e nenhuma falha dele passa daqui: vira uma frase com o que fazer, e quem
chamou segue.
"""
import contextlib
import os

from instalador import problemas, ui


def _lugar(proj):
    """O Lugar do projeto quando a pasta é a raiz dele, e None senão: o painel é do repositório inteiro, e quem cuida
    de uma subpasta não mexe nele."""
    from instalador.painel import lugar
    achado = lugar.achar(proj)
    return achado if achado.raiz == os.path.realpath(proj) else None


def _nao_deu(o_que, erro_ou_motivo, opcao=""):
    motivo = erro_ou_motivo
    if isinstance(erro_ou_motivo, Exception):
        try:
            from instalador.painel import comando, gravar
            motivo = (comando.por_que(erro_ou_motivo) if isinstance(erro_ou_motivo, (gravar.Barrado, OSError))
                      else "um erro do próprio painel, %s" % gravar.onde(erro_ou_motivo))
        except Exception:  # o painel não veio inteiro
            motivo = "um erro do próprio painel, %s" % type(erro_ou_motivo).__name__
    return "Não deu para %s o painel: %s. Com isso resolvido, rode: %s" % (
        o_que, motivo, problemas.comando(problemas.NPX + " painel" + opcao))


def dica(proj):
    """As linhas que dizem como ver o painel; nenhuma para quem já o ligou, na subpasta de um repositório, que ele não
    mostra, nem quando ele não veio inteiro."""
    try:
        from instalador.painel import comando  # carrega o painel inteiro
        achado = _lugar(proj)
        if not achado or achado.ligado:
            return []
        return ["Para ver num lugar só o que está pronto, o que anda e o que falta:",
                "  " + ui.acento(problemas.comando(comando.frases.COMANDO))]
    except Exception:  # não se oferece o comando que não roda
        return []


@contextlib.contextmanager
def copia_nova(proj, aplicar):
    """Com o painel ligado, troca a cópia dos gatilhos pela deste pacote antes do que o bloco grava, e pede o
    redesenho depois. Entrega a frase da falha, "" quando não houve."""
    trocada, falha = None, ""
    if aplicar:
        try:
            achado = _lugar(proj)
            if achado and achado.ligado:
                from instalador.painel import comando, gravar
                with gravar.trava(achado, gravar.PRAZO_DE_REMOVER) as minha:
                    if not minha:
                        raise gravar.Ocupado("o painel está sendo desenhado agora")
                    gravar.codigo(achado, comando.versao())
                trocada = achado
        except Exception as erro:
            falha = _nao_deu("atualizar", erro)
    yield falha
    if trocada:
        from instalador.painel import gatilho
        with contextlib.suppress(OSError):  # sem o redesenho de agora, o próximo gancho o faz
            gatilho.soltar(trocada)


def ha(proj):
    """Há painel neste projeto para o remover tirar. Sem dar para saber, há: a remoção diz o que achou."""
    try:
        achado = _lugar(proj)
        if not achado:
            return False
        from instalador.painel import gravar
        return gravar.ha(achado)
    except Exception:
        return True


def tirar(proj):
    """Tira o painel. Devolve (se saiu, a frase do que ficou ou do que fazer; "" sem o que dizer)."""
    try:
        from instalador.painel import comando, gravar
        achado = _lugar(proj)
        ficaram = gravar.remover(achado)[1]
        if not ficaram:
            return True, comando.ficou_o_registro(achado, proj)
        return False, _nao_deu("tirar", "; ".join(ficaram), " --remover")
    except Exception as erro:
        return False, _nao_deu("tirar", erro, " --remover")
