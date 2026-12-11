#!/usr/bin/env python3
"""Trava de escrita pelo Bash: hook PreToolUse do Bash no Claude Code, só dentro de subagente.

Por que existe: na medição de dois projetos (plano 011226-5 do prumo, P5), o pleno usou o Bash cerca de
cem vezes mais que o Edit e o Write, e de 14% a 25% desses comandos escreviam arquivo (`sed -i`,
heredoc, redireção). A escrita pelo Bash não passa pela conferência de trecho exato do Edit nem deixa
o registro de quem escreveu o quê.

Barra a autoria de conteúdo em arquivo do projeto: `sed -i`, `perl -i`, e redireção ou `tee` de texto
que vem de `cat`, `echo`, `printf` ou heredoc. Barra também o `python3 - <<` e o `python3 -c` que
escrevem (`open(..., 'w')`, `write_text`, `write_bytes`) texto do agente num caminho do projeto que o
código traz por escrito: o código é lido como árvore, sem rodar, e só conta o destino que se resolve
por literais (`Path('a') / 'b'`, `os.path.join`, variável de atribuição única). O conteúdo é o do
próprio handle (`open(...).write(x)`, `with open(...) as f` e `f.write(x)`, `json.dump(x, open(...))`),
e só conta se traz texto do agente: literais que passam como texto (método de str, `json.dumps`,
`dedent`, f-string, variável), de mais de 2 caracteres somados no handle. O argumento de outra chamada
(`open(a).read()`, `subprocess`, `time.strftime`, `os.environ.get`) é entrada, não texto: copiar,
serializar dado carregado e gravar saída de programa passam. O handle que escapa (outro nome,
argumento de função) volta a valer pelo conteúdo gravado em qualquer ponto do código. Destino
calculado (`mkdtemp`, argumento, laço), `chdir` antes de caminho relativo e conteúdo que é saída de
programa passam: adivinhar daria falso positivo. Código que não se lê (NUL, enorme) pula só o python;
o resto do comando segue conferido. Limites que restam: here-string `<<<`, `subprocess` e `os.system`,
`exec` e `getattr`, modo em variável, wrapper que o descascar não conhece, caminho por f-string, `%` ou
`+`, alias (`Path as P`) e conteúdo gerado por repetição ou `chr()` (`'x' * 5000`). `pushd` para pasta
calculada não muda o cwd do parser, e o relativo depois dele barra; `cd $VAR` e `cd "$(mktemp -d)"`
deixam o cwd desconhecido, e o relativo depois deles passa (AC-932, abaixo). Passa a sessão principal, a escrita fora do projeto
(scratchpad, /tmp), a saída de programa gravada em arquivo (`npm test > log`), o `cp` e o `mv`.
Limites que restam (falsos negativos): `python3 /dev/stdin <<EOF`; texto montado com `.append` e `join` ou com `+=`; `Path.cwd()` e `.joinpath()`; `print()` depois de `sys.stdout = open(...)`; a palavra chdir num comentário; o terminador `<<\\EOF`; `-c"..."` colado; heredoc dentro de `bash -c`; script escrito em /tmp e rodado depois com `python3 /tmp/g.py`.
Falsos positivos: o handle que escapa soma as escritas de outros handles; `open(...).close()` sem nome cai nesse recurso.
Custo: quadrático com milhares de handles.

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
sys.dont_write_bytecode = True  # a trava não deixa prumo_frente/__pycache__ no projeto do usuário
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
PYTHON = re.compile(r"^python[\d.]*$")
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
# os.open com um destes flags abre para escrita
FLAGS_DE_ESCRITA = {"O_WRONLY", "O_RDWR", "O_CREAT", "O_APPEND", "O_TRUNC"}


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
            if caminho is not None and sinais & FLAGS_DE_ESCRITA:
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


def corpos_de_heredoc(comando):
    """Os corpos de todos os heredocs do comando, na ordem em que eles abrem."""
    corpos, fim, corpo = [], [], []
    for linha in comando.split("\n"):
        if fim:
            if linha.strip() == fim[0]:
                fim.pop(0)
                corpos.append("\n".join(corpo))
                corpo = []
            else:
                corpo.append(linha)
            continue
        fim.extend(m.group(2) for m in HEREDOC.finditer(linha))
    return corpos


def codigo_python(args, proprios, anterior):
    """O código que um `python` roda: o do `-c`, ou o heredoc que ele lê no stdin; senão, None.

    `proprios` são os heredocs do próprio comando; `anterior`, os do comando que o alimenta pelo pipe.
    Só vale o `-c` antes do primeiro argumento posicional: depois dele é argumento do script."""
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-W", "-X"):  # opção com valor em palavra separada
            i += 2
            continue
        if a == "-m":
            return None
        if re.match(r"^-[A-Za-z]*c$", a):
            return args[i + 1].replace(" ; ", "\n") if i + 1 < len(args) else None  # pipelines() trocou a quebra
        if not a.startswith("-") or a == "-":
            break
        i += 1
    if i < len(args) and args[i] != "-":
        return None  # script posicional
    corpos = proprios or anterior
    return corpos[-1] if corpos else None


def pos(n):
    return (n.lineno, n.col_offset)


METODOS_DE_STR = {"replace", "format", "join", "encode", "decode", "strip", "lstrip", "rstrip", "upper", "lower",
                  "title", "capitalize", "center", "ljust", "rjust", "zfill", "expandtabs", "translate",
                  "swapcase", "casefold", "removeprefix", "removesuffix", "format_map"}
ARGUMENTO_VIRA_TEXTO = {"replace", "format", "format_map", "join"}
SERIALIZADORES = {"dumps", "dump", "safe_dump", "dedent", "indent", "str", "repr"}


def destinos_python(codigo):
    """Os caminhos que o código python grava com texto do agente, quando o próprio código os dá por literais."""
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    pais, atribuicoes, ligacoes = {}, {}, {}  # ligacoes: nome -> posições onde ele recebe um valor
    trocadas = set()  # sys.stdout e sys.stderr atribuídos: deixam de ser só a tela
    for n in ast.walk(arvore):
        for filho in ast.iter_child_nodes(n):
            pais[filho] = n
        if isinstance(n, ast.Assign):
            for alvo in n.targets:
                if isinstance(alvo, ast.Name):
                    ligacoes.setdefault(alvo.id, []).append(pos(n))
                elif isinstance(alvo, ast.Attribute) and alvo.attr in ("stdout", "stderr"):
                    trocadas.add(alvo.attr)
            if len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                atribuicoes.setdefault(n.targets[0].id, []).append(n.value)
        elif isinstance(n, ast.withitem) and isinstance(n.optional_vars, ast.Name):
            ligacoes.setdefault(n.optional_vars.id, []).append(pos(n.context_expr))
    nomes = {k: v[0] for k, v in atribuicoes.items() if len(v) == 1}  # reatribuída não se resolve

    def literal(n, fundo=0):
        if fundo > 5:
            return None
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.Name) and n.id in nomes:
            return literal(nomes[n.id], fundo + 1)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            a, b = literal(n.left, fundo + 1), literal(n.right, fundo + 1)
            return None if a is None or b is None else os.path.join(a, b)
        if isinstance(n, ast.Call) and n.args and not n.keywords:
            f = n.func
            if (f.id if isinstance(f, ast.Name) else getattr(f, "attr", None)) in ("Path", "PurePath", "join"):
                partes_ = [literal(a, fundo + 1) for a in n.args]
                return None if None in partes_ else os.path.join(*partes_)
        return None

    def textos(n, fundo=0):
        """Os textos que o agente escreveu na expressão: literais, direto ou por variável, e só por onde o
        valor passa como texto (método de str, serializador). O argumento de outra chamada é entrada, não texto."""
        if fundo > 200:
            return []
        d = fundo + 1
        if isinstance(n, ast.Constant):
            return [n.value.strip()] if isinstance(n.value, (str, bytes)) else []
        if isinstance(n, ast.JoinedStr):
            return [t for v in n.values for t in textos(v, d)]
        if isinstance(n, ast.FormattedValue):
            return textos(n.value, d)
        if isinstance(n, ast.BinOp):
            return textos(n.left, d) + textos(n.right, d)
        if isinstance(n, ast.IfExp):
            return textos(n.body, d) + textos(n.orelse, d)
        if isinstance(n, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
            return [t for e in (n.keys + n.values if isinstance(n, ast.Dict) else n.elts) if e is not None
                    for t in textos(e, d)]
        if isinstance(n, ast.Name):
            return textos(nomes[n.id], d) if n.id in nomes else []
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Attribute) and f.attr in ("sub", "subn") and isinstance(f.value, ast.Name) \
                    and f.value.id == "re" and len(n.args) > 2:
                # re.sub(padrão, troca, texto): o texto e a troca entram no resultado; o padrão é parâmetro
                return textos(n.args[2], d) + textos(n.args[1], d)
            if isinstance(f, ast.Attribute) and f.attr in METODOS_DE_STR:
                receptor = textos(f.value, d)
                if f.attr == "join":  # o separador feito só de pontuação e espaço não é texto (`'\n---\n'`)
                    receptor = [t for t in receptor if any(c.isalnum() for c in t)]
                # O receptor é o texto que o método transforma; o argumento só é texto onde ele entra no resultado
                # (`replace`, `format`, `join`): o de `decode('utf-8')`, `strip(' -')` e afins é parâmetro.
                entra = f.attr in ARGUMENTO_VIRA_TEXTO
                return receptor + [t for a in n.args if entra for t in textos(a, d)]
            if (f.id if isinstance(f, ast.Name) else getattr(f, "attr", None)) in SERIALIZADORES:
                return [t for a in n.args for t in textos(a, d)]
        return []

    def autoral(conteudos):
        """Os conteúdos juntos trazem texto do agente: mais de 2 caracteres, somando os pedaços."""
        return sum(len(t) for c in conteudos for t in textos(c)) > 2

    def modo_de_escrita(n):
        return isinstance(n, ast.Constant) and isinstance(n.value, str) and any(c in n.value for c in "wax+")

    def tela(n):  # sys.stdout e sys.stderr, enquanto o código não os troca por arquivo
        return isinstance(n, ast.Attribute) and n.attr in ("stdout", "stderr") and n.attr not in trocadas

    def gravacoes_globais():
        """Todo conteúdo gravado no código, sem saber em que handle: `.write(x)`, `.writelines(x)`,
        `.dump(x, f)` e `print(x, file=f)`."""
        saida = []
        for n in ast.walk(arvore):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)):
                continue
            if n.func.attr == "write" and isinstance(n.func.value, ast.Name) and n.func.value.id == "os":
                saida.extend(n.args[1:2])  # os.write(descritor, dados)
            elif n.args and n.func.attr in ("write", "writelines") and not tela(n.func.value):
                saida.append(n.args[0])
            elif n.args and n.func.attr == "dump" and len(n.args) > 1 and not tela(n.args[1]):
                saida.append(n.args[0])
        for n in ast.walk(arvore):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print":
                arq = {k.arg: k.value for k in n.keywords}.get("file")
                if arq is not None and not tela(arq):
                    saida.extend(n.args)
        return saida

    def conteudo_do_handle(nome, inicio, fim, escopo):
        """O conteúdo que o handle `nome` recebe entre a ligação e a próxima; se ele escapa (outro nome,
        argumento de função), todo conteúdo gravado no código e os argumentos da chamada que o recebeu."""
        conteudo, irmaos, escapa = [], [], False
        for x in ast.walk(escopo):
            if not (isinstance(x, ast.Name) and x.id == nome and isinstance(x.ctx, ast.Load)):
                continue
            if pos(x) < inicio or (fim is not None and pos(x) >= fim):
                continue
            p = pais.get(x)
            if isinstance(p, ast.Attribute) and p.value is x and p.attr in ("write", "writelines"):
                c = pais.get(p)
                if isinstance(c, ast.Call) and c.func is p and c.args:
                    conteudo.append(c.args[0])
                    continue
            elif isinstance(p, ast.Attribute) and p.value is x and p.attr in ("close", "flush"):
                continue
            elif isinstance(p, ast.Call) and isinstance(p.func, ast.Attribute) and p.func.attr == "dump" \
                    and len(p.args) > 1 and p.args[1] is x:
                conteudo.append(p.args[0])
                continue
            elif isinstance(p, ast.Call) and p.args and p.args[0] is x and isinstance(p.func, ast.Attribute) \
                    and p.func.attr == "write" and isinstance(p.func.value, ast.Name) and p.func.value.id == "os":
                conteudo.extend(p.args[1:2])  # os.write(descritor, dados)
                continue
            elif isinstance(p, ast.keyword) and p.arg == "file":
                c = pais.get(p)
                if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "print":
                    conteudo.extend(c.args)
                    continue
            escapa = True
            if isinstance(p, ast.Call) and x in p.args:
                irmaos.extend(a for a in p.args if a is not x)
        return gravacoes_globais() + irmaos + conteudo if escapa else conteudo

    def conteudo_do_open(n):
        """O conteúdo gravado pelo handle que este open() cria."""
        pai = pais.get(n)
        if isinstance(pai, ast.Attribute) and pai.value is n and pai.attr in ("write", "writelines"):
            avo = pais.get(pai)
            if isinstance(avo, ast.Call) and avo.args:
                return [avo.args[0]]  # open(...).write(x)
        if isinstance(pai, ast.Call) and isinstance(pai.func, ast.Attribute) and pai.func.attr == "dump" \
                and len(pai.args) > 1 and pai.args[1] is n:
            return [pai.args[0]]  # json.dump(x, open(...))
        if isinstance(pai, ast.withitem) and isinstance(pai.optional_vars, ast.Name):  # with open(...) as f
            nome, corpo = pai.optional_vars.id, pais[pai]
            return conteudo_do_handle(nome, pos(pai.context_expr), None, corpo)
        if isinstance(pai, ast.Assign) and len(pai.targets) == 1 and isinstance(pai.targets[0], ast.Name):
            nome = pai.targets[0].id  # f = open(...): vale até a próxima ligação de f
            depois = [p for p in ligacoes.get(nome, []) if p > pos(pai)]
            return conteudo_do_handle(nome, pos(pai), min(depois) if depois else None, arvore)
        irmaos = [a for a in pai.args if a is not n] if isinstance(pai, ast.Call) and n in pai.args else []
        return gravacoes_globais() + irmaos

    achados = []
    for n in ast.walk(arvore):
        if not isinstance(n, ast.Call):
            continue
        f, kw = n.func, {k.arg: k.value for k in n.keywords}
        alvo = conteudo = None
        if isinstance(f, ast.Attribute) and f.attr in ("write_text", "write_bytes") and n.args:
            alvo, conteudo = f.value, [n.args[0]]
        else:
            io = isinstance(f, ast.Name) and f.id == "open" or (
                isinstance(f, ast.Attribute) and f.attr == "open" and isinstance(f.value, ast.Name)
                and f.value.id in ("io", "codecs"))
            modo = None
            if io and (n.args or "file" in kw or "filename" in kw):  # open(file=...) e codecs.open(filename=...)
                modo = n.args[1] if len(n.args) > 1 else kw.get("mode")
                alvo = n.args[0] if n.args else kw.get("file", kw.get("filename"))
            elif isinstance(f, ast.Attribute) and f.attr == "open" and isinstance(f.value, ast.Name) \
                    and f.value.id == "os":  # os.open(caminho, O_WRONLY | ...): o texto vem do os.write no descritor
                if n.args and any(isinstance(x, ast.Attribute) and x.attr in FLAGS_DE_ESCRITA
                                  for a in n.args[1:] for x in ast.walk(a)):
                    modo, alvo = ast.Constant(value="w"), n.args[0]
            elif isinstance(f, ast.Attribute) and f.attr == "open":  # Path(...).open('w')
                modo = n.args[0] if n.args else kw.get("mode")
                alvo = f.value
            if alvo is not None and modo is not None and modo_de_escrita(modo):
                conteudo = conteudo_do_open(n)
            else:
                alvo = None
        caminho = literal(alvo) if alvo is not None else None
        if caminho is None or "\0" in caminho or not autoral(conteudo):
            continue
        if "chdir" in codigo and not os.path.isabs(os.path.expanduser(caminho)):
            continue  # o diretório mudou antes: o relativo não é do projeto
        achados.append(caminho)
    return achados



def no_projeto(alvo, cwd, raiz):
    """O destino cai dentro do projeto? Variável que não se resolve, e /dev, não contam."""
    alvo = os.path.expandvars(os.path.expanduser(alvo))
    if not alvo or "$" in alvo or alvo.startswith("/dev/"):
        return False
    if cwd is None and not os.path.isabs(alvo):  # cwd desconhecido (cd com variável): nada a afirmar
        return False
    try:
        caminho = os.path.realpath(os.path.join(cwd or "/", alvo))
    except ValueError:  # NUL ou surrogate no caminho: só este destino fica de fora; os outros seguem conferidos
        return False
    return caminho == raiz or caminho.startswith(raiz + os.sep)


def escrita(comando, cwd, raiz):
    """(como, alvo) da primeira autoria de conteúdo em arquivo do projeto, ou None."""
    corpos, lidos = corpos_de_heredoc(comando), 0  # os heredocs abrem na ordem dos `<<` dos comandos
    for pipeline in pipelines(sem_corpo_de_heredoc(comando)):
        fonte, anterior = False, []
        for i, tokens in enumerate(pipeline):
            nome, args, destinos, heredoc = partes(tokens)
            proprios = corpos[lidos:lidos + tokens.count("<<")]
            lidos += tokens.count("<<")
            fds = [tokens[j - 1] if j and tokens[j - 1].isdigit() else "0" for j, t in enumerate(tokens) if t == "<<"]
            if nome == "cd" and args and len(pipeline) == 1:  # vale para os comandos seguintes
                cwd = cwd_depois_do_cd(cwd, args[0])
                continue
            if nome and PYTHON.match(nome):
                try:  # o que o python traz que não se lê (NUL, código enorme) só pula o python
                    for fd in fds:  # `3<<'B'`: o número do fd é do heredoc, não argumento do python
                        if fd != "0" and fd in args:
                            args.remove(fd)
                    codigo = codigo_python(args, [c for c, fd in zip(proprios, fds) if fd == "0"], anterior)
                    for alvo in destinos_python(codigo) if codigo else []:
                        if no_projeto(alvo, cwd, raiz):
                            return "python", alvo
                except (ValueError, RecursionError, MemoryError):
                    pass
            anterior = proprios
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
