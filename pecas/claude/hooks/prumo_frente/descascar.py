"""O descascador de envoltórios, que as travas do Bash compartilham (trava-frente e trava-escrita).

Fica na pasta prumo_frente, instalada junto dos dois hooks (maquina.json: a pasta é entrega do núcleo).
Quem importa põe a pasta dos hooks no caminho e usa `from prumo_frente.descascar import nucleo`; este
módulo não roda nada ao ser importado, ao contrário do regra.py.
"""

import os
import re

RESERVADAS = {"{", "}", "!", "if", "then", "else", "elif", "fi", "do", "done", "while", "until", "for",
              "case", "esac", "time", "coproc"}
ENVOLTORIOS = {"env", "sudo", "command", "exec", "nohup", "nice", "builtin", "stdbuf", "setsid", "ionice",
               "xargs", "timeout"}
# A opção que come a palavra seguinte, por envoltório (`nice -n 5 perl`, `sudo -u dev git`)
OPCAO_COM_VALOR = {
    "nice": {"-n", "--adjustment"},
    "env": {"-u", "--unset", "-C", "--chdir"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "ionice": {"-c", "-n", "-p", "--class", "--classdata"},
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-r", "-t", "-U", "-D", "-R", "-T"},
    "stdbuf": {"-i", "-o", "-e"},
    "xargs": {"-n", "-I", "-L", "-P", "-s", "-d", "-E", "-a"},
}
ATRIBUICAO = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def base(palavra):
    return os.path.basename(palavra)


def nucleo(tokens):
    """(atribuições de ambiente, argv) do comando, sem as palavras reservadas nem os envoltórios."""
    atribuicoes = []
    i = 0
    n = len(tokens)
    while i < n:
        if tokens[i] in RESERVADAS:
            i += 1
        elif ATRIBUICAO.match(tokens[i]):
            atribuicoes.append(tokens[i])
            i += 1
        elif base(tokens[i]) in ENVOLTORIOS:
            enviado = base(tokens[i])
            i += 1
            while i < n and (tokens[i].startswith("-") or ATRIBUICAO.match(tokens[i])):
                if ATRIBUICAO.match(tokens[i]):
                    atribuicoes.append(tokens[i])
                elif tokens[i] in OPCAO_COM_VALOR.get(enviado, ()):
                    i += 1  # o valor da opção
                i += 1
            if enviado == "timeout" and i < n:
                i += 1  # a duração
        else:
            break
    return atribuicoes, tokens[i:]
