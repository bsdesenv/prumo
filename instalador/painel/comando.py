"""`prumo painel`: acha o projeto, busca no servidor, lê, mostra no terminal e grava o README local.

Saídas: 0 feito, também onde não há o que gravar (sem git ou sem o prumo); 1 o painel não foi gravado, apagado ou
montado, com o motivo; 2 uso inválido; 130 interrompido com Ctrl+C.
"""
import contextlib
import difflib
import errno
import json
import os
import shlex
import signal
import sys

from . import consumo, contrato, frases, gatilho, gravar, historia, retrato, terminal
from .desenho import telas, texto
from .lugar import achar

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEDIDOR = os.path.join(KIT, "pecas", "claude", "medir-consumo.py")
PRAZO_DA_TRAVA = 5
OPCOES = ("--plano", "--sem-rede", "--json", "--remover", "--help")
USO = "uso: %s [tela] [--plano ID] [--sem-rede] [--json] [--remover]" % frases.COMANDO
AJUDA = """Uso: %s [tela] [opções]

Mostra o estado do projeto no terminal e grava um README local, dentro da
pasta do git: nada vai para o projeto.
Rode o comando numa pasta do projeto.

Telas
  agora               quem está em qual tarefa e o que espera por alguém.
                      É a que sai sem dizer a tela.
  planos              os planos, com o que está pronto em cada um.
  plano               um plano por dentro; escolha com --plano.
  frentes             o que é de cada pessoa.
  mensagens           os recados entre as frentes.
  tempo               o que aconteceu, por dia.
  produto             a direção, as perguntas em aberto e as regras.
  ambiente            o que o assistente tem ligado neste projeto.
  consumo             mede o gasto dos últimos 7 dias; leva alguns segundos.

Opções
  --plano ID          o plano que a tela plano mostra.
  --sem-rede          não busca no servidor antes de ler.
  --json              imprime os dados em JSON, sem gravar o README.
  --remover           tira o painel deste computador; fica só o registro de
                      quando cada tarefa andou.
  -h, --help          esta ajuda.""" % frases.COMANDO
OCUPADO = "outro desenho do painel está em andamento; rode de novo em instantes"


class _Uso(Exception):
    pass


class _SoLeitura(contrato.Lugar):
    """O Lugar quando nada se grava: sem a pasta do painel e sem o registro."""
    guarda = fatos = property(lambda self: "")


def _parecido(dito, opcoes):
    """" Você quis dizer X?", quando há um nome perto do que foi digitado."""
    perto = [o for o in opcoes if o.startswith(dito)] if len(dito) >= 3 else []
    perto = perto or difflib.get_close_matches(dito, opcoes, 1)
    return " Você quis dizer %s?" % perto[0] if perto else ""


def _argumentos(argv):
    pedido = {"tela": "", "plano": "", "sem-rede": False, "json": False, "remover": False, "ajuda": False}
    resto = list(argv)
    while resto:
        dito = resto.pop(0)
        limpo = texto.limpo(dito)
        if dito in ("-h", "--help"):
            pedido["ajuda"] = True
        elif dito in ("--sem-rede", "--json", "--remover"):
            pedido[dito[2:]] = True
        elif dito == "--plano" or dito.startswith("--plano="):
            valor = dito[8:] or (resto.pop(0) if resto and not resto[0].startswith("-") else "")
            pedido["plano"] = texto.limpo(valor)
            if not pedido["plano"]:
                raise _Uso("Falta dizer qual plano, depois de --plano. Para ver os que há: %s planos" % frases.COMANDO)
        elif dito.startswith("-"):
            raise _Uso("Não há a opção “%s”.%s" % (limpo, _parecido(limpo, OPCOES)))
        elif pedido["tela"]:
            raise _Uso("É uma tela por vez: vieram “%s” e “%s”." % (pedido["tela"], limpo))
        elif dito in terminal.TELAS:
            pedido["tela"] = dito
        else:
            raise _Uso("Não há a tela “%s”. As telas são: %s.%s"
                       % (limpo, frases.lista(terminal.TELAS), _parecido(limpo, terminal.TELAS)))
    if pedido["remover"] and any(pedido[x] for x in ("tela", "plano", "sem-rede", "json")):
        raise _Uso("O --remover vai sozinho.")
    if pedido["plano"] and pedido["tela"] not in ("", "plano"):
        raise _Uso("O --plano vale só para a tela plano.")
    pedido["tela"] = pedido["tela"] or ("plano" if pedido["plano"] else "agora")
    return pedido


def versao():
    """A versão que a cópia dos gatilhos leva: a do pacote que a grava."""
    try:
        with open(os.path.join(KIT, "package.json"), encoding="utf-8") as f:
            return str(json.load(f)["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def _sem_onde_gravar(lugar):
    """(o que falta para haver o que gravar, o comando que começa a resolver); os dois "" quando não falta nada."""
    limites = {x["onde"]: x["texto"] for x in lugar.limites}
    if not lugar.comum:
        if "git" in limites:
            return limites["git"].rstrip("."), ""
        return "este projeto não usa git, e é na pasta do git que o painel fica", "git init"
    if lugar.kit:
        return "", ""
    if "spec/_fontes/kit.json" in limites:
        return "o spec/_fontes/kit.json, que diz a versão do prumo neste projeto, não pôde ser lido", ""
    return "o prumo não está instalado neste projeto", frases.INSTALAR


def por_que(erro):
    """Por que não se gravou, sem o caminho desta máquina, que a mensagem do sistema traz."""
    if isinstance(erro, gravar.Barrado):
        return str(erro)
    if isinstance(erro, PermissionError) or erro.errno == errno.EROFS:
        return "sem permissão para escrever na pasta do git deste projeto"
    if erro.errno == errno.ENOSPC:
        return "o disco está cheio"
    return "não deu para escrever na pasta do git deste projeto (%s)" % type(erro).__name__


@contextlib.contextmanager
def _vez(lugar, motivo):
    """Segura a trava enquanto se lê e grava. Entrega por que não gravar: "" quando pode."""
    vez = None
    if not motivo:
        try:
            vez = gravar.trava(lugar, PRAZO_DA_TRAVA, criar=True)
            motivo = "" if vez.__enter__() else OCUPADO
        except (gravar.Barrado, OSError) as erro:
            vez, motivo = None, por_que(erro)
    try:
        yield motivo
    finally:
        if vez:
            vez.__exit__(None, None, None)
            if gatilho.pendente(lugar):  # um gancho pediu enquanto a vez era daqui
                gatilho.soltar(lugar)


def _sair_ja(*_):
    os.write(2, b"\ninterrompido (Ctrl+C).\n")
    os._exit(130)


def _buscar(lugar):
    """A frase da busca que falhou; "" quando deu certo. A espera pela rede fica em outras linhas de execução, que o
    Ctrl+C não alcança: ele encerra o processo na hora, antes de haver o que desfazer."""
    antes = signal.signal(signal.SIGINT, _sair_ja)
    try:
        certo, frase = historia.buscar(lugar)
    finally:
        signal.signal(signal.SIGINT, antes)
    return "" if certo else frase


def _como_abrir(readme):
    citado = shlex.quote(readme)
    return "\n".join((
        "", "O painel foi gravado neste computador, dentro da pasta do git: nada vai para o projeto.",
        "O README dele está em:", "  " + readme,
        "Para abrir no VS Code, cole no terminal dele:", "  code " + citado,
        "Depois aperte Ctrl+Shift+V (no Mac, Cmd+Shift+V) para ver a prévia.",
        "Para tirar o painel deste computador: %s --remover" % frases.COMANDO))


def _falha_anterior(lugar, resolvida):
    antiga = gravar.ler_erro(lugar)
    if not antiga:
        return ""
    dito, quando = antiga
    return "A última atualização do painel falhou (%s), em %s.%s" % (
        dito, frases.quando(quando), " Desta vez deu certo." if resolvida else "")


def _primeiro_passo(lugar, dados):
    """O que fazer quando há prumo e falta plano ou servidor."""
    passos = []
    if not dados["planos"]:
        passos.append("Para começar um plano, conte ao assistente o que você quer construir.")
    if lugar.projeto and not lugar.projeto.remoto:
        passos.append("Para ver o que os outros fazem, ligue o projeto a um servidor: git remote add origin ENDERECO")
    return passos


def _mostrar(lugar, pedido):
    falta, passo = _sem_onde_gravar(lugar)
    motivo = falta or gravar.barrado(lugar)
    if motivo:
        lugar = _SoLeitura(**vars(lugar))
    avisos, readme, falhou = [], "", ""
    if not pedido["sem-rede"]:
        avisos.append(_buscar(lugar))
    medida = consumo.medir(lugar, MEDIDOR) if pedido["tela"] == "consumo" else None
    saida, arquivos = "", None
    with _vez(lugar, motivo) as motivo:
        try:
            dados = retrato.ler(lugar)
            if medida:
                consumido, limites = medida
                # o que se mediu agora vale; sem gasto novo, a última medida continua, com o dia dela
                if consumido["dias"] or not dados["ambiente"]["consumo"]["dias"]:
                    dados["ambiente"]["consumo"] = consumido
                dados["limites"] += [x for x in limites if x not in dados["limites"]
                                     and not (lugar.comum and "não fica guardada" in x["texto"])]
            ids = [p["id"] for p in dados["planos"]]
            if pedido["plano"] and pedido["plano"] not in [texto.limpo(x) for x in ids]:
                raise _Uso("Não há o plano “%s” neste projeto.%s Para ver os que há: %s planos"
                           % (pedido["plano"], _parecido(pedido["plano"], ids), frases.COMANDO))
            if pedido["json"]:
                saida = json.dumps(dados, ensure_ascii=False, indent=2)
            else:
                saida = terminal.tela(pedido["tela"], dados, terminal.colunas(sys.stdout),
                                      terminal.com_cor(sys.stdout), pedido["plano"])
                if not falta:
                    avisos += _primeiro_passo(lugar, dados)
                if not motivo:
                    arquivos = telas.desenhar(dados, os.path.relpath(lugar.principal, lugar.painel))
            if arquivos:
                try:
                    readme = gravar.desenho(lugar, arquivos)
                    gravar.codigo(lugar, versao())
                except (gravar.Barrado, OSError) as erro:
                    readme, motivo = "", por_que(erro)
        except _Uso:
            raise
        except Exception as erro:
            falhou = gravar.erro(lugar, erro)
        antiga = _falha_anterior(lugar, bool(readme))
        if readme and not falhou:
            gravar.apagar_erro(lugar)

    if saida:
        print(saida)
    ao_lado = sys.stderr if pedido["json"] else sys.stdout
    for frase in filter(None, avisos):
        print(frase, file=ao_lado)
    if falhou:
        print("Não deu para montar o painel: um erro do próprio painel (%s). Se repetir, atualize o prumo." % falhou,
              file=sys.stderr)
        return 1
    if antiga:
        print(antiga, file=ao_lado)
    if pedido["json"]:  # ele não grava o painel: não há o que dizer de quando não se pode gravar
        return 0
    if readme:
        print(_como_abrir(readme))
    else:
        print("\nO painel apareceu acima, mas não foi gravado: %s." % motivo)
        if passo:
            print("O primeiro passo: %s" % passo)
    return 1 if motivo and not falta else 0


def ficou_o_registro(lugar, base=os.curdir):
    """O que fica depois de tirar o painel, com o caminho a partir de `base`; "" quando não há."""
    if not os.path.isfile(lugar.fatos):
        return ""
    return ("Do painel, ficou só o registro de quando cada tarefa andou, em %s. Apague o arquivo se não quiser guardá-lo."
            % os.path.relpath(lugar.fatos, base))


def _remover(lugar):
    if not lugar.comum:
        print("Este projeto não usa git: o painel não grava nada aqui, e não há o que tirar.")
        return 0
    try:
        saidas, ficaram = gravar.remover(lugar)
    except (gravar.Barrado, OSError) as erro:
        print("Nada foi tirado: %s." % (OCUPADO if isinstance(erro, gravar.Ocupado) else por_que(erro)),
              file=sys.stderr)
        return 1
    if saidas:
        print("O painel foi tirado deste computador.")
    elif not ficaram:
        print("O painel não está gravado neste projeto: não há o que tirar.")
    if ficou_o_registro(lugar):
        print(ficou_o_registro(lugar))
    for motivo in ficaram:
        print("Ficou uma parte: %s." % motivo, file=sys.stderr)
    return 1 if ficaram else 0


def principal(argv):
    """Roda o comando na pasta atual e devolve o código de saída."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        pedido = _argumentos(argv)
        if pedido["ajuda"]:
            print(AJUDA)
            return 0
        lugar = achar(os.getcwd())
        codigo = _remover(lugar) if pedido["remover"] else _mostrar(lugar, pedido)
        sys.stdout.flush()  # quem fechou a saída antes do fim aparece aqui, e não na saída do Python
        return codigo
    except _Uso as erro:
        print("%s\n%s" % (erro, USO), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\ninterrompido (Ctrl+C).", file=sys.stderr)
        return 130
    except BrokenPipeError:  # quem lia a saída fechou, como o head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    except Exception as erro:
        print("Não deu para rodar o painel: um erro do próprio painel (%s)." % gravar.onde(erro), file=sys.stderr)
        return 1
