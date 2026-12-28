"""A tradução entre o hook e a guarda: a entrada que o Claude Code e o plugin do OpenCode mandam, e a saída que lêem.

Os dois runtimes mandam o mesmo JSON (`tool_name`, `tool_input`, `cwd`); o plugin já resolve o workdir no `cwd`. Aqui só se
traduz. Quem decide é o guarda.julgar.
"""
import json
import os

BARRA = 2                       # saída do hook que bloqueia a chamada (Claude Code e plugin)
# o do motivo do segredo; o das outras regras vem no próprio motivo (destrutivo.Motivo)
EM_VEZ_DO_SEGREDO = ("tire do comando o arquivo de segredo (ver se existe, listar e mudar permissão passam); "
                     "se a ação é intencional, peça ao usuário para rodar manualmente")


def ler(texto):
    """Ferramenta, entrada dela e pasta do JSON do hook. A pasta é a `cwd`, ou a atual se o JSON não a traz. Sem o nome da
    ferramenta, ou com um Bash de entrada ilegível, não há o que conferir: levanta ValueError."""
    chamada = json.loads(texto)
    ferramenta, entrada = chamada.get("tool_name"), chamada.get("tool_input", {})
    if not isinstance(ferramenta, str) or not ferramenta:
        raise ValueError("a entrada do hook não traz o tool_name")
    if ferramenta == "Bash" and not isinstance(entrada, dict):
        raise ValueError("a entrada do Bash não é um objeto")
    return ferramenta, entrada or {}, chamada.get("cwd") or os.getcwd()


def codigo(motivo):
    """0 quando passa, BARRA quando há motivo."""
    return 0 if motivo is None else BARRA


def bloqueio(motivo, alvo):
    """A mensagem de bloqueio, na saída de erro. `alvo` é o comando, ou a ferramenta e o arquivo."""
    em_vez = getattr(motivo, "em_vez", None)
    linhas = ["safety-net: comando bloqueado", "Motivo: %s" % motivo] + (["Em vez disso: %s" % em_vez] if em_vez else [])
    linhas += ["Comando: %s" % alvo, "Se a ação é intencional, peça ao usuário para rodar manualmente."]
    if "\n" in alvo:
        linhas.append("Se o texto só cita o comando, grave-o com o Write (no commit, git commit -F <arquivo>).")
    return "\n".join(linhas) + "\n"


def explicacao(motivo):
    """O --explicar de um comando que barra: o motivo e o que fazer em vez disso."""
    em_vez = getattr(motivo, "em_vez", EM_VEZ_DO_SEGREDO)
    return "barra: %s" % motivo + ("\nem vez disso: %s" % em_vez if em_vez else "")


def falha(erro):
    """A linha que o hook dá quando a guarda não conseguiu julgar: a chamada fica barrada."""
    return ("safety-net: a guarda falhou (%s: %s) e a chamada fica barrada; levar a correção ao prumo.\n"
            % (type(erro).__name__, str(erro)[:200]))
