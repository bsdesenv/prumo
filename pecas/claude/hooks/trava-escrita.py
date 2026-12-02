#!/usr/bin/env python3
"""Trava de escrita pelo Bash: hook PreToolUse do Bash no Claude Code, só dentro de subagente.

Por que existe: na medição de dois projetos (plano 011226-5 do prumo, P5), o pleno usou o Bash cerca de
cem vezes mais que o Edit e o Write, e de 14% a 25% desses comandos escreviam arquivo (`sed -i`,
heredoc, redireção). A escrita pelo Bash não passa pela conferência de trecho exato do Edit nem deixa
o registro de quem escreveu o quê.

Barra a autoria de conteúdo em arquivo do projeto: `sed -i`, `perl -i`, e redireção ou `tee` de texto
que vem de `cat`, `echo`, `printf` ou heredoc. Passa a sessão principal, a escrita fora do projeto
(scratchpad, /tmp), a saída de programa gravada em arquivo (`npm test > log`), o `cp` e o `mv`, e o
`python3 - <<` que escreve: o destino fica dentro do código, e adivinhar daria falso positivo.

Barrar é exit 2 com o motivo no stderr, o protocolo do safety-net. Entrada que não se lê, ou erro da
própria trava, também barra: trava que libera quando falha parece cobertura. Comando que o parser não
lê (aspas sem fim) passa: é comando que ele não entende, e barrar custaria um turno sem proteger nada.
"""

import json
import os
import re
import shlex
import sys

AUTORIA = {"cat", "echo", "printf"}  # o texto que eles gravam é escrito pelo agente
REDIRECAO = {">", ">>", ">|", "&>", "&>>"}
ENTRADA = {"<", "<<", "<<<", "<&", ">&"}  # a palavra seguinte não é arquivo de saída
# Início de heredoc, sem confundir com o here-string (<<<): o terminador é a palavra depois do <<
HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_]\w*)\1")
MOTIVO = ("trava-escrita: dentro de subagente, arquivo do projeto se escreve com Edit ou Write, não pelo"
          " Bash ({como} em {alvo}). O Edit confere o trecho exato e deixa o registro de quem escreveu."
          " Fora do projeto, como o scratchpad e o /tmp, o Bash escreve.")


def sem_corpo_de_heredoc(comando):
    """O comando sem o corpo dos heredocs: é texto, e um apóstrofo nele quebraria o parser."""
    saida, fim = [], []
    for linha in comando.split("\n"):
        if fim:
            if linha.strip() == fim[0]:
                fim.pop(0)
            continue
        saida.append(linha)
        fim.extend(m.group(2) for m in HEREDOC.finditer(linha))
    return "\n".join(saida)


def pipelines(texto):
    """Os pipelines do texto, cada um como a lista dos seus comandos simples em tokens."""
    lex = shlex.shlex(texto.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    saida, pipeline, atual = [], [], []
    for t in lex:
        if t in (";", "&&", "||", "&", ";;"):
            saida.append(pipeline + [atual])
            pipeline, atual = [], []
        elif t in ("|", "|&"):
            pipeline.append(atual)
            atual = []
        elif t not in ("(", ")"):
            atual.append(t)
    saida.append(pipeline + [atual])
    return [[c for c in p if c] for p in saida if any(p)]


def partes(tokens):
    """(nome, argumentos, destinos de redireção de saída, tem heredoc) de um comando simples."""
    args, destinos, heredoc, i = [], [], False, 0
    while i < len(tokens):
        t = tokens[i]
        if t in REDIRECAO and i + 1 < len(tokens):
            destinos.append(tokens[i + 1])
            i += 2
            continue
        if t in ENTRADA:
            heredoc = heredoc or t in ("<<", "<<<")
            i += 2
            continue
        args.append(t)
        i += 1
    while args and re.match(r"^[A-Za-z_]\w*=", args[0]):  # VAR=valor antes do comando
        args.pop(0)
    nome = os.path.basename(args[0]) if args else None
    return nome, args[1:], destinos, heredoc


def arquivos_in_place(nome, args):
    """Os arquivos que `sed -i` ou `perl -i` editam no lugar; vazio se não é edição no lugar."""
    if nome == "sed":
        no_lugar = any(re.match(r"^-[A-Za-z]*i", a) or a.startswith("--in-place") for a in args)
        roteiro = ("-e", "-f", "--expression", "--file")
    elif nome == "perl":
        no_lugar = any(re.match(r"^-\w*i", a) for a in args)
        roteiro = ("-e", "-E")
    else:
        return []
    if not no_lugar:
        return []
    livres, pula, tem_roteiro = [], False, False
    for a in args:
        if pula:
            pula = False
            continue
        if a.startswith("-"):
            # -e solto ou no fim de um bundle (perl -pe): a palavra seguinte é o roteiro
            if a in roteiro or (nome == "perl" and re.match(r"^-\w*[eE]$", a)):
                pula = tem_roteiro = True
            continue
        livres.append(a)
    return livres if tem_roteiro else livres[1:]


def no_projeto(alvo, cwd, raiz):
    """O destino cai dentro do projeto? Variável que não se resolve, e /dev, não contam."""
    alvo = os.path.expandvars(os.path.expanduser(alvo))
    if not alvo or "$" in alvo or alvo.startswith("/dev/"):
        return False
    caminho = os.path.realpath(os.path.join(cwd, alvo))
    return caminho == raiz or caminho.startswith(raiz + os.sep)


def escrita(comando, cwd, raiz):
    """(como, alvo) da primeira autoria de conteúdo em arquivo do projeto, ou None."""
    for pipeline in pipelines(sem_corpo_de_heredoc(comando)):
        fonte = False
        for i, tokens in enumerate(pipeline):
            nome, args, destinos, heredoc = partes(tokens)
            if nome == "cd" and args and len(pipeline) == 1:  # vale para os comandos seguintes
                cwd = os.path.realpath(os.path.join(cwd, os.path.expandvars(os.path.expanduser(args[0]))))
                continue
            autoria = nome in AUTORIA or heredoc
            if i == 0:
                fonte = autoria
            for alvo in arquivos_in_place(nome, args):
                if no_projeto(alvo, cwd, raiz):
                    return f"{nome} -i", alvo
            if autoria:
                for alvo in destinos:
                    if no_projeto(alvo, cwd, raiz):
                        return "redireção", alvo
            if nome == "tee" and (fonte or heredoc):
                for alvo in (a for a in args if not a.startswith("-")):
                    if no_projeto(alvo, cwd, raiz):
                        return "tee", alvo
    return None


def main():
    e = json.load(sys.stdin)
    if e.get("tool_name") != "Bash" or not e.get("agent_type"):
        return 0
    comando = (e.get("tool_input") or {}).get("command") or ""
    cwd = os.path.realpath(e.get("cwd") or os.getcwd())
    raiz = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    try:
        achado = escrita(comando, cwd, raiz)
    except ValueError:  # aspas sem fim e afins: o comando passa, e quem roda é o shell
        return 0
    if achado:
        sys.stderr.write(MOTIVO.format(como=achado[0], alvo=achado[1]) + "\n")
        return 2
    return 0


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-escrita: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correcao ao prumo.\n")
    codigo = 2
sys.exit(codigo)
