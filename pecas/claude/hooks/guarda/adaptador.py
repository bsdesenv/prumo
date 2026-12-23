"""A tradução entre o hook e a guarda: a entrada que o Claude Code e o plugin do OpenCode mandam, e a saída que lêem.

Os dois runtimes mandam o mesmo JSON (`tool_name`, `tool_input.command`, `cwd`); o plugin já resolve o workdir no `cwd`.
Aqui só se traduz. Quem decide é o segredo.julga. A mensagem de bloqueio segue o formato do safety-net.sh, para o agente
ler a mesma coisa de hoje.
"""
import json
import os

BARRA = 2                       # saída do hook que bloqueia a chamada (Claude Code e plugin)
EM_VEZ_DISSO = ("em vez disso: tire do comando o arquivo de segredo (ver se existe, listar e mudar permissão passam); "
                "se a ação é intencional, peça ao usuário para rodar manualmente")


def ler(texto):
    """Ferramenta, comando e pasta do JSON do hook. A pasta é a `cwd`, ou a atual se o JSON não a traz."""
    entrada = json.loads(texto)
    comando = (entrada.get("tool_input") or {}).get("command")
    return entrada.get("tool_name"), comando, entrada.get("cwd") or os.getcwd()


def codigo(motivo):
    """0 quando passa, BARRA quando o segredo.julga deu motivo."""
    return 0 if motivo is None else BARRA


def bloqueio(motivo, comando):
    """A mensagem de bloqueio do safety-net.sh, na saída de erro."""
    linhas = ["safety-net: comando bloqueado", "Motivo: %s" % motivo, "Comando: %s" % comando,
              "Se a ação é intencional, peça ao usuário para rodar manualmente."]
    if "\n" in comando:
        linhas.append("Se o texto só cita o comando, grave-o com o Write (no commit, git commit -F <arquivo>).")
    return "\n".join(linhas) + "\n"


def explicacao(motivo):
    """O --explicar de um comando que barra: o motivo e o que fazer em vez disso."""
    return "barra: %s\n%s" % (motivo, EM_VEZ_DISSO)


def falha(erro):
    """A linha que o hook dá quando a guarda não conseguiu julgar: a chamada fica barrada."""
    return ("safety-net: a guarda falhou (%s) e a chamada fica barrada; rodar o harness dela e levar a correção ao prumo.\n"
            % type(erro).__name__)
