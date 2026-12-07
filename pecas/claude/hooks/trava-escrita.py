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

Também barra (plano 051226-2, D8): interpretador com código na linha (`python3 -c`, `node -e`, `perl -e`,
`ruby -e`) que abre arquivo do projeto para escrita, a saída desse interpretador redirecionada para arquivo
do projeto, e `bash -c`, `sh -c` e `eval`, em que o achador roda de novo na string de dentro. No python o
arquivo vem do `ast`; nas outras linguagens, de expressão regular sobre o texto do código. Caminho que não é
literal no código (variável, f-string) não se resolve e não barra. `cd $VAR` com variável que não se resolve
deixa o cwd desconhecido: caminho relativo depois dele não barra (AC-932).

Barrar é exit 2 com o motivo no stderr, o protocolo do safety-net. Entrada que não se lê, ou erro da
própria trava, também barra: trava que libera quando falha parece cobertura. Comando que o parser não
lê (aspas sem fim) passa: é comando que ele não entende, e barrar custaria um turno sem proteger nada.
"""

import ast
import json
import os
import re
import shlex
import sys

# O descascador de envoltórios é o da trava-frente (prumo_frente/descascar.py, instalado junto): um só.
# Sem ele a trava não segue: erro nosso barra, como no fim do arquivo.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from prumo_frente.descascar import nucleo
except ImportError as erro:
    sys.stderr.write(f"trava-escrita: o descascar.py não está instalado em .claude/hooks/prumo_frente ({erro})"
                     " e a chamada fica barrada; rode npx @bsdesenv/prumo instalar.\n")
    sys.exit(2)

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
    args = nucleo(args)[1]  # sem VAR=valor nem envoltório (env, timeout, nice, nohup...) antes do comando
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

SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# interpretador -> (como o nome casa, a flag que traz o código)
CODIGO_NA_LINHA = (
    (re.compile(r"^python[\d.]*$"), re.compile(r"^-[A-Za-z]*c$")),
    (re.compile(r"^(node|nodejs)$"), re.compile(r"^(-e|-p|-pe|--eval|--print)$")),
    (re.compile(r"^perl$"), re.compile(r"^-\w*[eE]$")),
    (re.compile(r"^ruby$"), re.compile(r"^-\w*e$")),
)
# A flag longa do node que traz o código no mesmo argumento (`--eval=código`): o código é o grupo 2
FLAG_COM_IGUAL = re.compile(r"^(--eval|--print)=(.*)$", re.S)
# O último grupo de cada expressão é o caminho aberto para escrita
ABRE_NODE = (
    re.compile(r"\b(?:writeFileSync|writeFile|appendFileSync|appendFile|createWriteStream)\s*\(\s*(['\"`])(.+?)\1"),
    re.compile(r"\bopenSync?\s*\(\s*(['\"`])(.+?)\1\s*,\s*['\"`][wa]"),
)
ABRE_RUBY = (
    re.compile(r"\b(?:File|IO)\.(?:write|binwrite)\s*\(?\s*(['\"])(.+?)\1"),
    re.compile(r"(?:\bFile\.(?:open|new)|\bopen)\s*\(?\s*(['\"])(.+?)\1\s*,\s*['\"][wa+]"),
)
ABRE_PERL = (
    re.compile(r"\bopen\s*\(?\s*[^,]+,\s*(['\"])\s*\+?>>?\s*\1\s*,\s*(['\"])(.+?)\2"),  # open(F, '>', 'a')
    re.compile(r"\bopen\s*\(?\s*[^,]+,\s*(['\"])\s*\+?>>?\s*([^'\"]+?)\s*\1"),  # open(F, '>a')
)


def literal(no):
    """O caminho que o nó do ast escreve por extenso (str, Path('a'), Path('a') / 'b'), ou None."""
    if isinstance(no, ast.Constant) and isinstance(no.value, str):
        return no.value
    if isinstance(no, ast.Call) and getattr(no.func, "id", getattr(no.func, "attr", "")) in ("Path", "PurePath"):
        partes_ = [literal(a) for a in no.args]
        return os.path.join(*partes_) if partes_ and None not in partes_ else None
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Div):
        esq, dir_ = literal(no.left), literal(no.right)
        return os.path.join(esq, dir_) if esq is not None and dir_ is not None else None
    return None


def abre_python(codigo):
    """Os caminhos literais que o código python abre para escrita (pelo ast)."""
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError):
        return []
    alvos = []
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call):
            continue
        f = no.func
        nome = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
        dono = f.value if isinstance(f, ast.Attribute) else None
        modo = None
        if nome == "open" and isinstance(dono, ast.Call):  # Path('a').open('w')
            caminho, pos = literal(dono), 0
        elif nome == "open" and isinstance(dono, ast.Name) and dono.id == "os":
            caminho = literal(no.args[0]) if no.args else None
            sinais = {x.attr for a in no.args[1:] for x in ast.walk(a) if isinstance(x, ast.Attribute)}
            if caminho is not None and sinais & {"O_WRONLY", "O_RDWR", "O_CREAT", "O_APPEND", "O_TRUNC"}:
                alvos.append(caminho)
            continue
        elif nome == "open":  # open(...), io.open(...), codecs.open(...); o caminho vem como 1º argumento ou file=
            achado = no.args[0] if no.args else next((k.value for k in no.keywords if k.arg in ("file", "filename")), None)
            caminho, pos = (literal(achado) if achado is not None else None), 1
        elif nome in ("write_text", "write_bytes") and dono is not None:
            caminho, pos, modo = literal(dono), 0, "w"
        else:
            continue
        if modo is None:
            nos = [no.args[pos]] if len(no.args) > pos else []
            nos += [k.value for k in no.keywords if k.arg == "mode"]
            modo = next((n.value for n in nos if isinstance(n, ast.Constant) and isinstance(n.value, str)), "")
        if caminho is not None and set("wax+") & set(modo):
            alvos.append(caminho)
    return alvos


def abre_por_regex(nome, codigo):
    """Os caminhos que o código node, perl ou ruby abre para escrita (expressão regular sobre o texto)."""
    if re.match(r"^(node|nodejs)$", nome):
        regras = ABRE_NODE
    elif nome == "perl":
        regras = ABRE_PERL
    else:
        regras = ABRE_RUBY
    return [m.groups()[-1] for r in regras for m in r.finditer(codigo)]


def codigo_na_linha(nome, args):
    """(flag, código) do interpretador com código na linha (`python3 -c`, `node -e`...), ou None."""
    for quem, flag in CODIGO_NA_LINHA:
        if nome and quem.match(nome):
            for i, a in enumerate(args):
                if flag.match(a) and i + 1 < len(args):
                    return a, args[i + 1]
                igual = FLAG_COM_IGUAL.match(a) if re.match(r"^(node|nodejs)$", nome) else None
                if igual:
                    return igual.group(1), igual.group(2)
    return None


def comandos_internos(nome, args):
    """As strings de comando que `bash -c`, `sh -c` e `eval` rodam de novo."""
    if nome == "eval":
        return [" ".join(args)] if args else []
    if nome in SHELLS:
        for i, a in enumerate(args[:-1]):
            if re.match(r"^-[A-Za-z]*c$", a):
                return [args[i + 1]]
    return []


def cwd_depois_do_cd(cwd, destino):
    """O cwd depois de `cd destino`; None quando a variável não se resolve (cwd desconhecido)."""
    destino = os.path.expandvars(os.path.expanduser(destino))
    if "$" in destino:
        return None
    if cwd is None and not os.path.isabs(destino):
        return None
    return os.path.realpath(os.path.join(cwd or "/", destino))


def no_projeto(alvo, cwd, raiz):
    """O destino cai dentro do projeto? Variável que não se resolve, e /dev, não contam."""
    alvo = os.path.expandvars(os.path.expanduser(alvo))
    if not alvo or "$" in alvo or alvo.startswith("/dev/"):
        return False
    if cwd is None and not os.path.isabs(alvo):  # cwd desconhecido (cd com variável): nada a afirmar
        return False
    caminho = os.path.realpath(os.path.join(cwd or "/", alvo))
    return caminho == raiz or caminho.startswith(raiz + os.sep)


def escrita(comando, cwd, raiz):
    """(como, alvo) da primeira autoria de conteúdo em arquivo do projeto, ou None."""
    for pipeline in pipelines(sem_corpo_de_heredoc(comando)):
        fonte = False
        for i, tokens in enumerate(pipeline):
            nome, args, destinos, heredoc = partes(tokens)
            if nome == "cd" and args and len(pipeline) == 1:  # vale para os comandos seguintes
                cwd = cwd_depois_do_cd(cwd, args[0])
                continue
            autoria = nome in AUTORIA or heredoc
            if i == 0:
                fonte = autoria
            for alvo in arquivos_in_place(nome, args):
                if no_projeto(alvo, cwd, raiz):
                    return f"{nome} -i", alvo
            na_linha = codigo_na_linha(nome, args)
            if na_linha:
                flag, codigo = na_linha
                abertos = abre_python(codigo) if nome.startswith("python") else abre_por_regex(nome, codigo)
                for alvo in abertos:
                    if no_projeto(alvo, cwd, raiz):
                        return f"{nome} {flag}", alvo
                for alvo in destinos:
                    if no_projeto(alvo, cwd, raiz):
                        return f"redireção da saída de {nome}", alvo
            for interno in comandos_internos(nome, args):
                try:
                    achado = escrita(interno, cwd, raiz)
                except ValueError:  # a string de dentro com aspas sem fim: passa, como o comando de fora
                    continue
                if achado:
                    return achado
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
