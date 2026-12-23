#!/usr/bin/env bash
# safety-net.sh - Hook PreToolUse: bloqueia comandos destrutivos antes de chegar ao shell,
# e leitura de arquivo intocavel pelas ferramentas que nao obedecem ao permissions.deny.
# Equivalente simplificado do plugin opencode cc-safety-net.
set -u
# O código que o hook passa ao python3 -c tem acento: com LC_ALL=C e PYTHONUTF8=0 no ambiente, até o ls -la saía barrado.
export PYTHONUTF8=1

# A trava sai com 0 (passa) ou 2 (barra), e com nada mais: o Claude Code trata outra saida como
# erro e deixa a chamada passar. Qualquer falha dela mesma (variavel que falta sob `set -u`, comando
# que o shell nao tem, um bash que le o script de outro jeito) vira 2, com o motivo. O conf e dado e
# nada dele roda, entao nada rearma o trap.
falha_da_trava() {
    local saida=$?
    case $saida in 0|2) return ;; esac
    printf 'safety-net: a trava falhou (saída %s) e a chamada fica barrada; rodar o harness dela e levar a correção ao prumo.\n' "$saida" >&2
    exit 2
}
trap falha_da_trava EXIT

# ============================================
# CONFIGURACAO
# ============================================
# Override existe para o harness de teste apontar o log para um arquivo descartavel,
# em vez de sujar o log real com centenas de linhas de fixture.
LOG_FILE="${SAFETY_NET_LOG:-$(dirname "$0")/safety-net.log}"
LOG_MAX_LINHAS=5000      # acima disto, rotaciona
LOG_MANTER_LINHAS=2000   # quanto sobra depois da rotacao
ALLOWED_EXIT_CODE=0
BLOCKED_EXIT_CODE=2   # exit 2 = bloqueia a tool call no Claude Code (exit 1 so reporta erro e deixa passar)

# Calibracao por projeto: o conf e instancia, mora ao lado do hook e so liga o que esta listado
# aqui. BANCO_NASCE_DE_MIGRATION=1 libera `php artisan migrate` e `php artisan db:seed`, para o
# projeto greenfield cuja base nasce de migration e seed e nao tem dado real; a decisao se
# registra em spec/regras.md. O resto da politica nao e calibravel: mecanismo ou regra nova se
# muda no prumo, nunca nesta copia.
# O conf e DADO, nunca codigo: nada dele se expande nem se executa (nada de `. "$CONF"`). Ele vale
# inteiro ou nao vale: toda linha e vazia, comentario (#), BANCO_NASCE_DE_MIGRATION=0 ou =1 (com branco
# ou \r sobrando nas pontas), e a chave nao aparece com 0 e com 1. Conf que nao vale nao libera nada,
# nao barra o que e inofensivo, e deixa o aviso (AVISO_CONF) que o migrate e o db:seed levam na mensagem
# de bloqueio e que `safety-net.sh --conf` imprime para o aviso-travas. A variavel vinda do ambiente
# tambem nao vale: so a conf libera.
CONF="$(dirname "$0")/safety-net.conf"
BANCO_NASCE_DE_MIGRATION=0
AVISO_CONF=""

# Le a conf como texto, linha a linha, so com expansao de parametro (bash 3.2): a ultima linha sem \n
# entra, a linha so de \r vale como vazia, e cat que falha (existe e nao abre) e conf que nao vale,
# nunca conf vazia. A conf que existe e nao e arquivo comum (diretorio, fifo, dispositivo) nao e lida,
# porque o cat penduraria, e nao vale. A primeira linha que nao vale decide o aviso. O texto da linha
# sai cortado em 80 e so com imprimiveis (local LC_ALL=C: byte fora do ASCII imprimivel vira "?").
ler_conf() {
    local LC_ALL=C
    local conteudo resto linha l erro="" n=0 tem0=0 tem1=0 fim=0
    BANCO_NASCE_DE_MIGRATION=0
    AVISO_CONF=""
    [ -e "$CONF" ] || return 0
    [ -f "$CONF" ] || { AVISO_CONF="safety-net.conf não é um arquivo comum. Por isso ela não libera nada. Correção: troque $CONF por um arquivo de texto."; return 0; }
    if ! conteudo="$(cat -- "$CONF" 2>/dev/null)"; then
        AVISO_CONF="safety-net.conf não abre para leitura. Por isso ela não libera nada. Correção: chmod u+r $CONF."
        return 0
    fi
    resto="$conteudo"
    while [ "$fim" = 0 ]; do
        case $resto in
            *$'\n'*) linha="${resto%%$'\n'*}"; resto="${resto#*$'\n'}" ;;
            *) linha="$resto"; fim=1 ;;
        esac
        n=$((n + 1))
        l="${linha%"${linha##*[![:space:]]}"}"
        l="${l#"${l%%[![:space:]]*}"}"
        case $l in
            ''|'#'*) ;;
            BANCO_NASCE_DE_MIGRATION=0) tem0=1; [ "$tem1" = 0 ] || erro="a chave aparece com 0 e com 1" ;;
            BANCO_NASCE_DE_MIGRATION=1) tem1=1; [ "$tem0" = 0 ] || erro="a chave aparece com 0 e com 1" ;;
            *) erro="${l:0:80}"; erro="${erro//[![:print:]]/?}" ;;
        esac
        [ -z "$erro" ] || break
    done
    if [ -n "$erro" ]; then
        AVISO_CONF="safety-net.conf, linha $n: $erro. Por isso ela não libera nada. Correção: apague a linha, ou deixe só BANCO_NASCE_DE_MIGRATION=1 (libera migrate e db:seed) ou BANCO_NASCE_DE_MIGRATION=0."
    elif [ "$tem1" = 1 ]; then
        BANCO_NASCE_DE_MIGRATION=1
    fi
    return 0
}
ler_conf

# Modo --conf (o contrato modo-conf): so confere a conf, antes de ler a entrada, sem o block(), que
# ainda nao existe aqui. Sai 0, calado, quando ela vale ou nao existe; sai 2 com UMA linha quando nao
# vale. Nunca 1: o trap do comeco troca o 1 por 2.
if [ "${1:-}" = "--conf" ]; then
    [ -z "$AVISO_CONF" ] && exit 0
    printf '%s\n' "$AVISO_CONF"
    exit 2
fi

# ============================================
# EXTRAIR COMANDO DO JSON DE ENTRADA (parser real, nao regex/sed)
# ============================================
INPUT="$(cat)"
CMD="(não lido)"

# Rotaciona antes de escrever: sem isto o log so cresce (chegou a 720KB em 07/08/2026).
rotacionar_log() {
    local linhas
    # Sem log ainda, nada a rotacionar; e o "<" de arquivo que falta escreve o erro antes do motivo.
    [ -f "$LOG_FILE" ] || return 0
    linhas="$(wc -l < "$LOG_FILE" 2>/dev/null || echo 0)"
    [ "$linhas" -le "$LOG_MAX_LINHAS" ] && return 0
    tail -n "$LOG_MANTER_LINHAS" "$LOG_FILE" > "$LOG_FILE.tmp" 2>/dev/null \
        && mv "$LOG_FILE.tmp" "$LOG_FILE" 2>/dev/null
}

log_action() {
    local action="$1" reason="$2"
    rotacionar_log
    local agora
    agora="$(date '+%Y-%m-%dT%H:%M:%S%z' 2>/dev/null)"
    agora="${agora%??}:${agora#"${agora%??}"}"   # -0300 vira -03:00, como o date -Iseconds do GNU
    printf '[%s] %s: REASON=%s CMD=%s\n' "$agora" "$action" "$reason" "$CMD" >> "$LOG_FILE" 2>/dev/null
}

block() {
    local reason="$1"
    log_action "BLOQUEADO" "$reason"
    printf 'safety-net: comando bloqueado\nMotivo: %s\nComando: %s\nSe a ação é intencional, peça ao usuário para rodar manualmente.\n' "$reason" "$CMD" >&2
    case $CMD in *$'\n'*) printf '%s\n' 'Se o texto só cita o comando, grave-o com o Write (no commit, git commit -F <arquivo>).' >&2 ;; esac
    exit "$BLOCKED_EXIT_CODE"
}

# Trava que libera quando falha parece cobertura. Sem python3, ou com entrada que nao e um JSON com
# tool_name, a trava nao sabe o que conferir: barra, e o motivo diz o que fazer.
command -v python3 >/dev/null 2>&1 \
    || block "falta o python3 no PATH, e sem ele a trava não lê a chamada: instalar o python3 e repetir"
TOOL_NAME="$(printf '%s' "$INPUT" | python3 -c '
import json, sys
nome = json.load(sys.stdin).get("tool_name")
if not isinstance(nome, str) or not nome:
    sys.exit(1)
print(nome)
' 2>/dev/null)" || block "entrada do hook que não é um JSON com tool_name: a trava não sabe o que conferir"

# A guarda do segredo (T-2406) julga o Bash antes de qualquer checagem de hoje: sai 0 quando passa, e
# quando barra sai 2 com a mensagem dela na saida de erro, que segue direto. Saida que nao e 0 nem 2,
# e guarda ausente, barram: a trava que falha nao libera. As outras ferramentas nao a chamam. Os tres
# barramentos vao ao log no formato do block, com o motivo e o comando; o comando so se le do JSON
# depois, porque o caminho que passa nao paga um python3 a mais.
if [ "$TOOL_NAME" = "Bash" ]; then
    GUARDA="$(dirname "$0")/guarda/guarda.py"
    GUARDA_COD=0
    if [ -f "$GUARDA" ]; then
        GUARDA_MSG="$(printf '%s' "$INPUT" | python3 -I -B "$GUARDA" 2>&1 >/dev/null)"
        GUARDA_COD=$?
        case $GUARDA_COD in
            0|2) ;;
            *) GUARDA_MSG="safety-net: a guarda falhou (saída $GUARDA_COD) e a chamada fica barrada; rodar o harness dela e levar a correção ao prumo."; GUARDA_COD=3 ;;
        esac
    else
        GUARDA_MSG="safety-net: a guarda não está em $GUARDA e a chamada fica barrada: restaurar a pasta guarda/ do kit."
        GUARDA_COD=3
    fi
    if [ "$GUARDA_COD" -ne 0 ]; then
        printf '%s\n' "$GUARDA_MSG" >&2
        case $GUARDA_MSG in
            *$'\n'Motivo:\ *) GUARDA_MOTIVO="${GUARDA_MSG#*$'\n'Motivo: }"; GUARDA_MOTIVO="${GUARDA_MOTIVO%%$'\n'*}" ;;
            *) GUARDA_MOTIVO="${GUARDA_MSG#safety-net: }"; GUARDA_MOTIVO="${GUARDA_MOTIVO%%$'\n'*}" ;;
        esac
        CMD="$(printf '%s' "$INPUT" | python3 -c '
import json, sys
print(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
' 2>/dev/null)" || CMD="(não lido)"
        log_action "BLOQUEADO" "$GUARDA_MOTIVO"
        exit 2
    fi
fi

# ============================================
# 0. ARQUIVO INTOCAVEL NAO SE LE
# ============================================
# A lista e uma so: os padroes de permissions.deny no settings.json, Read(...) para quem le
# e Edit(...)/Write(...) para quem escreve. As ferramentas nativas do Claude Code ja a
# obedecem; este juiz a leva ao que nao obedece: o Bash e as ferramentas que o plugin do
# opencode entrega (Read, Grep, Glob, LS, e Edit e Write, que cobrem o edit, o write e o
# apply_patch dele). Padrao novo na lista vale aqui sem mexer no hook nem no plugin.
#
# Sintaxe do Claude Code: "//x" absoluto, "~/x" na home, "/x" e "x" relativos a raiz do
# projeto, "**/" em qualquer profundidade (inclusive nenhuma), "*" e "?" dentro de um
# segmento. Sem lista legivel o juiz barra o que confere: trava que falha calada parece
# cobertura.
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
# O settings.json e o vizinho da pasta do hook: .claude/ no projeto, pecas/claude/ no kit.
SETTINGS="$(dirname "$0")/../settings.json"
JUIZ_INTOCAVEL='
import fnmatch, json, os, re, shlex, subprocess, sys

raiz = os.path.realpath(os.environ["RAIZ"])

# Quem imprime conteudo de arquivo, e as opcoes curtas de cada um que consomem o
# argumento seguinte ("-A 3", "-n 5"): esse argumento nao e caminho.
LEITORES = {
    "cat": "", "tac": "", "nl": "bdfhilnsvw", "less": "", "more": "", "head": "nc",
    "tail": "ncs", "cut": "bcdf", "sort": "kotST", "uniq": "fs", "diff": "", "comm": "",
    "strings": "nt", "xxd": "cglos", "od": "AjNtw", "hexdump": "enfs", "base64": "w",
    "jq": "", "bat": "lrH", "source": "", ".": "",
    "grep": "efABCmdD", "egrep": "efABCmdD", "fgrep": "efABCmdD", "zgrep": "efABCmdD",
    "rg": "efABCmgtTjMEr", "ag": "ABCGmg", "awk": "fvF", "gawk": "fvF", "sed": "efl",
}
# Nestes o primeiro posicional e o padrao ou o programa, a menos que venha por -e ou -f.
# E o que deixa "grep -rn \.env src" rodar: o \.env ali e padrao de busca.
PADRAO_PRIMEIRO = {"grep", "egrep", "fgrep", "zgrep", "rg", "ag", "awk", "gawk", "sed", "jq"}
LONGAS_COM_ARG = {
    "--regexp", "--expression", "--file", "--include", "--exclude", "--exclude-dir",
    "--max-count", "--context", "--after-context", "--before-context", "--glob", "--type",
    "--type-not", "--replace", "--lines", "--bytes", "--field-separator", "--assign",
    "--delimiter", "--fields", "--key", "--output", "--directories", "--iglob",
}
# Palavra de controle do shell que antecede o comando ("do git grep", "then cat", "{ cat"):
# sem tira-la, o comando de dentro de um loop, de um if ou de um grupo nao seria visto.
PREFIXOS = {"sudo", "command", "builtin", "exec", "nice", "nohup", "time", "env", "setsid", "busybox",
            "do", "then", "else", "elif", "if", "while", "until", "{", "!"}
# Os que levam opcao ou argumento antes do comando (a mesma tabela do juiz do git, mais abaixo): sem
# consumi-los, "timeout 5 cat .env" e "nice -n 5 cat .env" liam o .env sem o juiz ver o cat.
ENVOLTORIOS = {
    "timeout": ({"-s", "-k"}, {"--signal", "--kill-after"}, 1),
    "stdbuf": ({"-i", "-o", "-e"}, {"--input", "--output", "--error"}, 0),
    "ionice": ({"-c", "-n", "-p", "-P", "-u", "-t"}, {"--class", "--classdata", "--pid", "--pgid", "--uid"}, 0),
    "nice": ({"-n"}, {"--adjustment"}, 0),
    "time": ({"-f", "-o"}, {"--format", "--output"}, 0),
    "doas": ({"-u", "-C"}, set(), 0),
    "sudo": ({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-r", "-T", "-t", "-U"},
             {"--user", "--group", "--host", "--prompt", "--close-from", "--chdir", "--chroot", "--role",
              "--type", "--command-timeout", "--other-user"}, 0),
}

def sem_prefixos(palavras):
    while palavras:
        p = palavras[0]
        if p in ENVOLTORIOS:
            curtas, longas, soltos = ENVOLTORIOS[p]
            i = 1
            while i < len(palavras):
                a = palavras[i]
                if a == "--":
                    i += 1
                    break
                if a.startswith("--"):
                    i += 1 if "=" in a or a not in longas else 2
                elif a.startswith("-") and len(a) > 1:
                    i += 2 if a in curtas else 1
                else:
                    break
            palavras = palavras[min(i + soltos, len(palavras)):]
        elif p == "env":
            i = 1
            while i < len(palavras) and (palavras[i].startswith("-") or re.fullmatch(r"\w+=.*", palavras[i])):
                i += 2 if palavras[i] in ("-u", "-C", "-S") else 1
            palavras = palavras[i:]
        elif p in PREFIXOS or re.fullmatch(r"\w+=.*", p):
            palavras = palavras[1:]
        else:
            break
    return palavras

GREPS = {"grep", "egrep", "fgrep"}
# O git grep le pelo pathspec, sem operando de caminho. Do git, as opcoes globais que
# consomem o argumento seguinte (o -C e diretorio e tem tratamento a parte) e as que mudam
# o pathspec, que o ls-files precisa repetir para listar o mesmo que o grep varreria. Do
# grep, as opcoes que consomem argumento (-e, -f, -A 3, --max-depth 2; o -O so aceita o
# valor colado) e o que separa curinga de nome no pathspec.
GIT_GLOBAIS_COM_ARG = {"-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
GIT_GLOBAIS_PATHSPEC = {"--literal-pathspecs", "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs"}
GG_CURTAS_COM_ARG = "ABCmfe"
GG_LONGAS_COM_ARG = {"--max-depth", "--max-count", "--context", "--after-context",
                     "--before-context", "--threads", "--parent-basename"}
CURINGA = re.compile(r"[*?\[\\]")

def operandos(nome, args):
    """Os caminhos que o leitor recebe e, em quem busca, o que decide a recursao."""
    com_arg = LEITORES[nome]
    padrao_pendente = nome in PADRAO_PRIMEIRO
    # O grep -r le arquivo oculto. O rg e sempre recursivo, mas pula oculto (e o .env com
    # ele) sem --hidden, -. ou -uu: so entao a arvore dele interessa.
    busca = {"recursiva": nome == "rg", "oculto": nome in GREPS, "u": 0,
             "include": [], "exclude": [], "exclude_dir": []}
    def glob_rg(valor):
        if valor.startswith("!"):
            busca["exclude"].append(valor[1:])
            busca["exclude_dir"].append(valor[1:])
        else:
            busca["include"].append(valor)
    caminhos, fim_das_opcoes, i = [], False, 0
    while i < len(args):
        a, i = args[i], i + 1
        if fim_das_opcoes or a == "-" or not a.startswith("-"):
            if padrao_pendente:
                padrao_pendente = False
            else:
                caminhos.append(a)
        elif a == "--":
            fim_das_opcoes = True
        elif a.startswith("--"):
            opcao, igual, valor = a.partition("=")
            if not igual and opcao in LONGAS_COM_ARG:
                valor, i = (args[i] if i < len(args) else ""), i + 1
            if opcao in ("--regexp", "--expression", "--file"):
                padrao_pendente = False
                if opcao == "--file":
                    caminhos.append(valor)
            elif opcao in ("--recursive", "--dereference-recursive") or (
                    opcao == "--directories" and valor == "recurse"):
                busca["recursiva"] = True
            elif opcao == "--hidden":
                busca["oculto"] = True
            elif opcao in ("--include", "--exclude", "--exclude-dir"):
                busca[opcao[2:].replace("-", "_")].append(valor)
            elif opcao in ("--glob", "--iglob"):
                glob_rg(valor)
        else:
            # Curtas agrupadas: -rn, -A3, -A 3, -e padrao, -f arquivo.
            for j, letra in enumerate(a[1:], 1):
                if letra in com_arg:
                    valor = a[j + 1:]
                    if not valor:
                        valor, i = (args[i] if i < len(args) else ""), i + 1
                    if letra in "ef" and nome in PADRAO_PRIMEIRO:
                        padrao_pendente = False
                        if letra == "f":
                            caminhos.append(valor)
                    elif letra == "g" and nome == "rg":
                        glob_rg(valor)
                    elif letra == "d" and nome in GREPS and valor == "recurse":
                        busca["recursiva"] = True
                    break
                if letra in "rR" and nome in GREPS:
                    busca["recursiva"] = True
                elif letra == "." and nome == "rg":
                    busca["oculto"] = True
                elif letra == "u" and nome == "rg":
                    busca["u"] += 1
    busca["oculto"] = busca["oculto"] or busca["u"] >= 2
    return caminhos, busca

def listados(nome, args):
    """Diretorios que uma listagem recursiva percorre. ls sem -R lista um nivel so e nao
    percorre nada: ls backend/vendor/bin e fluxo diario. find e tree sao sempre recursivos."""
    if nome == "find":
        inicio = []
        for a in args:
            if a in ("-H", "-L", "-P"):
                continue
            if a.startswith(("-", "(", "!")):
                break
            inicio.append(a)
        return inicio or ["."]
    com_arg = {"ls": "ITw", "tree": "LIPoHT"}[nome]
    recursiva = nome == "tree"
    diretorios, fim_das_opcoes, i = [], False, 0
    while i < len(args):
        a, i = args[i], i + 1
        if fim_das_opcoes or a == "-" or not a.startswith("-"):
            diretorios.append(a)
        elif a == "--":
            fim_das_opcoes = True
        elif a.startswith("--"):
            recursiva = recursiva or a == "--recursive"
        else:
            for j, letra in enumerate(a[1:], 1):
                if letra in com_arg:
                    if not a[j + 1:]:
                        i += 1
                    break
                if letra == "R" and nome == "ls":
                    recursiva = True
    return (diretorios or ["."]) if recursiva else []

def lidos_pelo_bash(comando, cwd):
    """(caminho, cwd) de cada arquivo que um leitor recebe como operando ou por "<", as buscas
    recursivas e os git grep."""
    # Crase, $( e quebra de linha abrem comando novo; viram separador antes do shlex.
    texto = comando.replace("`", " ; ").replace("$(", " ; ").replace("\n", " ; ")
    # O descritor colado ao redirecionamento (2>/dev/null, 2>&1) o shlex entrega como palavra
    # solta, que viraria operando: o git grep x 2>/dev/null ganharia o pathspec "2", que nao
    # casa arquivo nenhum, e passaria.
    texto = re.sub(r"(^|[\s;|&(])\d+(?=[<>])", r"\1", texto)
    try:
        lex = shlex.shlex(texto, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        tokens = texto.split()
    segmentos, palavras, entradas = [], [], []
    it = iter(tokens)
    for tok in it:
        if tok in ("<(", ">(") or (tok and set(tok) <= set("();|&")):
            segmentos.append((palavras, entradas))
            palavras, entradas = [], []
        elif tok == "<":
            entradas.append(next(it, ""))
        elif tok and (tok[0] in "<>" or tok.startswith("&>")):
            next(it, None)
        else:
            palavras.append(tok)
    segmentos.append((palavras, entradas))
    lidos, buscas, greps = [], [], []
    for palavras, entradas in segmentos:
        lidos += [(e, cwd) for e in entradas if e]
        palavras = sem_prefixos(palavras)
        if not palavras:
            continue
        nome, args = os.path.basename(palavras[0]), palavras[1:]
        if nome == "cd":
            destino = [a for a in args if a == "-" or not a.startswith("-")] or ["~"]
            if destino[0] != "-":
                cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(destino[0])))
        elif nome in ("ls", "find", "tree"):
            lidos += [(c, cwd) for c in listados(nome, args) if c]
        elif nome == "git":
            gg = git_grep(args, cwd)
            if gg:
                lidos += gg["operandos"]
                greps.append(gg)
        elif nome in LEITORES:
            caminhos, busca = operandos(nome, args)
            lidos += [(c, cwd) for c in caminhos if c]
            # Busca recursiva sem caminho desce do diretorio corrente.
            if busca["recursiva"] and busca["oculto"]:
                buscas += [(nome, os.path.normpath(os.path.join(cwd, os.path.expanduser(c))), busca)
                           for c in (caminhos or ["."])]
    return lidos, buscas, greps

def lida_pela_busca(busca, nome, caminho=""):
    if any(fnmatch.fnmatchcase(nome, g) for g in busca["exclude"]):
        return False
    # O git grep --no-index escolhe pelo pathspec, nao por --include.
    if "casa" in busca and not busca["casa"](caminho):
        return False
    return not busca["include"] or any(fnmatch.fnmatchcase(nome, g) for g in busca["include"])

def no_projeto(caminho):
    """O caminho como fica dentro do projeto, ou None se nao passa por ele. O trecho mais curto
    que chega ao projeto por um link (o projeto aberto por um, ou um atalho de fora para uma
    pasta dele) vira o caminho resolvido, e o resto fica como foi escrito, como escreve quem
    abre o projeto direto: o link de dentro que aponta para fora (um .env guardado fora do
    repositorio) conta pelo nome que tem no projeto. O caminho que ja esta sob a raiz volta
    como veio, sem custo."""
    if caminho == raiz or caminho.startswith(raiz + "/"):
        return caminho
    if not os.path.isabs(caminho):
        return None
    partes = caminho.split("/")
    for i in range(2, len(partes) + 1):
        destino = os.path.realpath("/".join(partes[:i]))
        if destino == raiz or destino.startswith(raiz + "/"):
            resto = "/".join(partes[i:])
            return os.path.join(destino, resto) if resto else destino
    return None

def formas_da_base(base):
    """As outras formas da base de uma varredura, sem repetir a propria: (achar, podar). Achar
    soma a resolvida e a de dentro do projeto. Podar so usa a de dentro do projeto, que para
    quem abre o projeto direto e a propria base: a poda fica a de sempre, porque podar mais e
    achar menos. Sem link, nenhuma."""
    dentro = no_projeto(base)
    achar = []
    for forma in (os.path.realpath(base), dentro):
        if forma and forma != base and forma not in achar:
            achar.append(forma)
    return achar, ([dentro] if dentro and dentro != base else [])

def negado_varrido(caminho, cwd, base, outras):
    """negado() de um caminho achado numa varredura que parte de base. A lista se ancora na
    raiz resolvida: se a base passa por um link (projeto aberto por um link, o /var do macOS,
    que aponta para /private/var, ou um link de dentro que aponta para fora), o caminho tambem
    se confere a partir das outras formas da base. So soma: a conferencia de sempre vem antes,
    e sem link e a unica."""
    regra = negado(caminho, cwd, resolver=False)
    if regra is None and outras:
        rel = os.path.relpath(os.path.normpath(os.path.join(cwd, caminho)), base)
        for outra in outras:
            regra = negado(os.path.join(outra, rel), outra, resolver=False)
            if regra:
                break
    return regra

def atravessados(diretorio, busca):
    """Arquivos da lista que a busca recursiva le dentro do diretorio."""
    achados, (achar, podar) = [], formas_da_base(diretorio)
    for atual, dirs, arqs in os.walk(diretorio):
        # Diretorio da lista (vendor, node_modules, storage, .git) nao e descido: o que ha
        # la dentro e ruido, nao segredo, e varre-lo custaria segundos a cada grep.
        dirs[:] = [d for d in dirs
                   if not any(fnmatch.fnmatchcase(d, g) for g in busca["exclude_dir"])
                   and not negado_varrido(os.path.join(atual, d), atual, diretorio, podar)]
        achados += [os.path.join(atual, a) for a in arqs
                    if lida_pela_busca(busca, a, os.path.join(atual, a))
                    and negado_varrido(os.path.join(atual, a), atual, diretorio, achar)]
    return achados

def rodar_git(diretorio, args):
    """Saida do git, ou None se ele falhar. Fora de repositorio, sem git ou com pathspec
    invalido o git grep tambem falharia e nao leria nada: nao barra. O -c do comando nao e
    repassado (e config de quem escreveu, e core.fsmonitor executa programa), o lock opcional
    do indice fica desligado e o git nao espera por terminal nem por mais de 10 s."""
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false"] + args, cwd=diretorio,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=10,
                           env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None

def e_revisao(diretorio, arg):
    """Sem o --, o git trata como revisao o que o rev-parse resolve, e o resto e pathspec. A
    revisao e conferida contra o indice atual, e nao contra a arvore dela: aproximacao, porque
    um ls-tree por revisao custaria mais do que o que a trava pega a mais."""
    if arg.startswith("-"):
        return False
    return rodar_git(diretorio, ["rev-parse", "--verify", "-q", arg]) is not None

def item_pathspec(bruto):
    """Um item do pathspec: se exclui, se parte da raiz do repositorio (top), se o disco nao
    sabe interpretar (top, glob, attr, prefix) e o padrao sem a magia."""
    item = {"exclui": False, "top": False, "incerto": False, "literal": False,
            "icase": False, "padrao": bruto}
    if not bruto.startswith(":"):
        return item
    if bruto.startswith(":("):
        fim = bruto.find(")")
        if fim < 0:
            return item
        item["padrao"] = bruto[fim + 1:]
        for palavra in bruto[2:fim].split(","):
            if palavra == "exclude":
                item["exclui"] = True
            elif palavra == "top":
                item["top"] = item["incerto"] = True
            elif palavra == "literal":
                item["literal"] = True
            elif palavra == "icase":
                item["icase"] = True
            elif palavra == "glob" or palavra.startswith(("attr", "prefix")):
                item["incerto"] = True
        return item
    # Forma curta: ":!x" e ":^x" excluem, ":/x" parte da raiz, e um ":" fecha a magia.
    pos = 1
    while pos < len(bruto) and bruto[pos] in "!^/":
        if bruto[pos] == "/":
            item["top"] = item["incerto"] = True
        else:
            item["exclui"] = True
        pos += 1
    if pos < len(bruto) and bruto[pos] == ":":
        pos += 1
    item["padrao"] = bruto[pos:]
    return item

def prefixo_literal(padrao):
    """O trecho do pathspec antes do primeiro curinga, cortado no ultimo diretorio inteiro: o
    que o git grep le por nome, conferido como o operando de um cat."""
    m = CURINGA.search(padrao)
    if not m:
        return padrao
    antes = padrao[:m.start()]
    return antes.rpartition("/")[0] + "/" if "/" in antes else ""

def casa_item(rel, item):
    """O item casa o caminho relativo ao diretorio do grep? Sem curinga o git compara por
    diretorio inteiro; com curinga, por fnmatch sem FNM_PATHNAME, em que o * atravessa a
    barra: por isso a exclusao de *.lock tira tambem o lock file de um subdiretorio."""
    if item["incerto"]:
        # O que o disco nao sabe interpretar: o positivo vale por tudo e a exclusao nao
        # exclui, para a trava errar barrando a mais, nunca a menos.
        return not item["exclui"]
    padrao = os.path.normpath(item["padrao"]) if item["padrao"] else "."
    if item["icase"]:
        rel, padrao = rel.lower(), padrao.lower()
    if padrao == "." or rel == padrao or rel.startswith(padrao + "/"):
        return True
    return not item["literal"] and bool(CURINGA.search(padrao)) and fnmatch.fnmatchcase(rel, padrao)

def casa_pathspec(rel, itens):
    """O pathspec inteiro casa o caminho: algum item positivo (ou nenhum, e vale tudo) e
    nenhuma exclusao."""
    positivos = [i for i in itens if not i["exclui"]]
    if positivos and not any(casa_item(rel, i) for i in positivos):
        return False
    return not any(casa_item(rel, i) for i in itens if i["exclui"])

def git_grep(args, cwd):
    """O git grep que o segmento roda, ou None. O git nao le por operando de caminho e sim
    por pathspec: o que ele varre e o que o git ls-files lista para o mesmo pathspec, no
    diretorio em que roda, e e isso que se confere. --no-index varre o disco como o grep -r."""
    i, globais = 0, []
    # Opcoes globais antes do subcomando: git -C dir -c k=v --no-pager -P grep ...
    while i < len(args) and args[i].startswith("-"):
        a, i = args[i], i + 1
        if a == "-C":
            if i < len(args):
                cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(args[i])))
            i += 1
        elif a in GIT_GLOBAIS_COM_ARG:
            i += 1
        elif a in GIT_GLOBAIS_PATHSPEC:
            globais.append(a)
    if i >= len(args) or args[i] != "grep":
        return None
    resto = args[i + 1:]
    # O git para de ler opcao no primeiro posicional, e esse primeiro posicional e o padrao,
    # a menos que ele venha por -e ou -f (que tambem sao arquivo lido).
    pendente, no_index, untracked, exclude_standard, arquivos, j = True, False, False, None, [], 0
    while j < len(resto) and resto[j] != "--" and resto[j] != "-" and resto[j].startswith("-"):
        a, j = resto[j], j + 1
        if a.startswith("--"):
            opcao, igual, _ = a.partition("=")
            if opcao in GG_LONGAS_COM_ARG and not igual:
                j += 1
            elif opcao == "--no-index":
                no_index = True
            elif opcao == "--untracked":
                untracked = True
            elif opcao in ("--exclude-standard", "--no-exclude-standard"):
                exclude_standard = opcao == "--exclude-standard"
        else:
            for k, letra in enumerate(a[1:], 1):
                if letra in GG_CURTAS_COM_ARG:
                    valor = a[k + 1:]
                    if not valor:
                        valor, j = (resto[j] if j < len(resto) else ""), j + 1
                    if letra in "ef":
                        pendente = False
                        if letra == "f":
                            arquivos.append(valor)
                    break
                if letra == "O":
                    break
    if pendente:
        # Sem padrao ainda, um -- na frente nao separa nada: o padrao vem logo depois.
        if j < len(resto) and resto[j] == "--":
            j += 1
        j += 1
    resto = resto[j:]
    if "--" in resto:
        n = resto.index("--")
        ps, dashdash = resto[n + 1:], True
    else:
        # Sem o --, a corrida inicial do que e revisao fica de fora do pathspec. Com
        # --no-index ou --untracked o git nao aceita revisao: tudo e pathspec.
        n = 0
        while not (no_index or untracked) and n < len(resto) and e_revisao(cwd, resto[n]):
            n += 1
        ps, dashdash = resto[n:], False
    itens = [item_pathspec(p) for p in ps]
    # O que o git le por nome vale como operando de cat: -f arquivo, o prefixo literal de cada
    # pathspec positivo, e o proprio diretorio quando nao ha pathspec positivo.
    operandos_git = [(f, cwd) for f in arquivos if f]
    positivos = [it for it in itens if not it["exclui"]]
    for it in positivos:
        fixo = "" if it["top"] else prefixo_literal(it["padrao"])
        if fixo:
            operandos_git.append((fixo, cwd))
    if not positivos:
        operandos_git.append((cwd, cwd))
    busca = None
    if no_index:
        busca = {"recursiva": True, "oculto": True, "u": 0, "include": [], "exclude": [],
                 "exclude_dir": [],
                 "casa": lambda c: casa_pathspec(os.path.relpath(c, cwd), itens)}
    return {"dir": cwd, "ps": ps, "dashdash": dashdash, "globais": globais,
            "untracked": untracked, "exclude_standard": exclude_standard, "busca": busca,
            "operandos": operandos_git}

def diretorio_podado(pai, base, cache, outras):
    """O diretorio esta na lista, ou dentro de um que esta, abaixo da base da busca?"""
    if pai == "/" or pai == base or base.startswith(pai + "/"):
        return False
    if pai not in cache:
        cache[pai] = bool(negado_varrido(pai, "/", base, outras)) or diretorio_podado(
            os.path.dirname(pai), base, cache, outras)
    return cache[pai]

def varridos_pelo_git(g):
    """Arquivos da lista que o git grep varre: os que o git ls-files lista para o mesmo
    pathspec, no mesmo diretorio, mais os nao rastreados com --untracked. Dentro de diretorio
    da lista (vendor, .github) so conta o que o pathspec nomeia, e isso ja foi conferido como
    operando: o resto e ruido, e e podado como na busca recursiva."""
    base = g["dir"]
    achar, podar = formas_da_base(base)
    comandos = [g["globais"] + ["ls-files", "-z", "--"] + g["ps"]]
    if g["untracked"]:
        padrao_do_git = ["--exclude-standard"] if g["exclude_standard"] is not False else []
        comandos.append(g["globais"] + ["ls-files", "-z", "--others"] + padrao_do_git
                        + ["--"] + g["ps"])
    podados, achados = {}, []
    for comando in comandos:
        saida = rodar_git(base, comando) or b""
        for rel in saida.decode("utf-8", "surrogateescape").split("\0"):
            if not rel:
                continue
            absoluto = os.path.normpath(os.path.join(base, rel))
            if (not diretorio_podado(os.path.dirname(absoluto), base, podados, podar)
                    and negado_varrido(absoluto, base, base, achar)):
                achados.append(absoluto)
    return achados

def para_regex(padrao):
    if padrao.startswith("//"):
        base, corpo = "/", padrao[2:]
    elif padrao.startswith("~/"):
        base, corpo = os.path.expanduser("~") + "/", padrao[2:]
    else:
        base, corpo = raiz + "/", re.sub(r"^\.?/", "", padrao)
    r, i = "", 0
    while i < len(corpo):
        if corpo.startswith("**/", i):
            r, i = r + "(?:.*/)?", i + 3
        elif corpo.startswith("**", i):
            r, i = r + ".*", i + 2
        elif corpo[i] == "*":
            r, i = r + "[^/]*", i + 1
        elif corpo[i] == "?":
            r, i = r + "[^/]", i + 1
        else:
            r, i = r + re.escape(corpo[i]), i + 1
    return re.compile(re.escape(base) + r)

# Escrita confere os Edit(...), que no Claude Code valem para toda ferramenta que edita, e a
# base so tem eles. O Write(...) do projeto, que o Claude Code ignora, conta aqui tambem.
padroes = {"Read": [], "Edit": []}
try:
    with open(os.environ["SETTINGS"]) as f:
        for regra in json.load(f)["permissions"]["deny"]:
            m = re.fullmatch(r"(Read|Edit|Write)\((.+)\)", regra)
            if m:
                lista = "Read" if m.group(1) == "Read" else "Edit"
                padroes[lista].append((regra, para_regex(m.group(2))))
except Exception:
    padroes = {"Read": [], "Edit": []}

def negado(caminho, cwd, resolver=True, lista="Read"):
    """A regra da lista que o caminho casa, ou None."""
    absoluto = os.path.normpath(os.path.join(cwd, os.path.expanduser(caminho)))
    # realpath pega o symlink que aponta para dentro da lista, e no_projeto o caminho que
    # chega ao projeto por um link, com o resto pelo nome; as duas vem depois da forma escrita
    # e, na varredura da arvore, ficam de fora, porque custam um lstat por componente em cada
    # arquivo. O c + "/" pega o diretorio: "**/vendor/**" casa o conteudo, e listar ou buscar
    # nele le o conteudo.
    formas = [absoluto]
    if resolver:
        for forma in (os.path.realpath(absoluto), no_projeto(absoluto)):
            if forma and forma not in formas:
                formas.append(forma)
    for c in formas:
        for alvo in (c, c + "/"):
            for regra, rx in padroes[lista]:
                if rx.fullmatch(alvo):
                    return regra
    return None

def caminhos_da_ferramenta(ferramenta, entrada, cwd):
    caminhos = [entrada[k] for k in ("file_path", "filePath", "path")
                if isinstance(entrada.get(k), str) and entrada[k]]
    # No Glob o diretorio pode vir dentro do padrao ("backend/vendor/**/*.php"): a parte
    # fixa, ate o primeiro curinga, e caminho. No Grep o pattern e regex, nao caminho.
    padrao = entrada.get("pattern")
    if ferramenta == "Glob" and isinstance(padrao, str):
        fixo = []
        for segmento in padrao.split("/"):
            if re.search(r"[*?\[{]", segmento):
                break
            fixo.append(segmento)
        if fixo:
            caminhos.append(os.path.join(caminhos[0] if caminhos else cwd, "/".join(fixo)))
    # O apply_patch do opencode traz no texto cada arquivo que cria, edita, apaga ou renomeia.
    texto = entrada.get("patchText")
    if isinstance(texto, str):
        caminhos += re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", texto, re.M)
    # Sem caminho, Grep, Glob e LS trabalham no diretorio corrente.
    return caminhos or ([] if ferramenta in ("Read", "Edit", "Write") else [cwd])

texto = sys.stdin.read().lstrip()
dados, fim = json.JSONDecoder().raw_decode(texto)
analisado = texto[fim + 1:]
ferramenta = dados.get("tool_name", "")
entrada = dados.get("tool_input") or {}
cwd = dados.get("cwd") or raiz
if ferramenta == "Bash":
    alvos, buscas, greps = lidos_pelo_bash(analisado, cwd)
else:
    alvos = [(c, cwd) for c in caminhos_da_ferramenta(ferramenta, entrada, cwd)]
    buscas, greps = [], []
lista = "Edit" if ferramenta in ("Edit", "Write") else "Read"
if (alvos or buscas or greps) and not padroes[lista]:
    print(ferramenta)
    print("arquivo intocável - lista " + lista + "(...) ilegível em .claude/settings.json: sem ela o juiz não sabe o que liberar. "
          + "Para usar a trava neste projeto, rode npx @bsdesenv/prumo instalar.")
    sys.exit()
for caminho, base in alvos:
    regra = negado(caminho, base, lista=lista)
    if regra:
        print(ferramenta + " " + caminho)
        print("arquivo intocável - " + caminho + " casa com " + regra + " do .claude/settings.json")
        sys.exit()
# A mensagem traz o --exclude pronto: quem foi barrado refaz a busca sem pedir a ninguem.
for nome, diretorio, busca in buscas:
    achados = atravessados(diretorio, busca)
    if achados:
        nomes = sorted({os.path.basename(a) for a in achados})
        if nome == "rg":
            saida = " ".join("-g \x27!" + n + "\x27" for n in nomes)
        else:
            saida = " ".join("--exclude=" + n for n in nomes)
        relativos = [os.path.relpath(a, raiz) for a in achados]
        resto = " e mais " + str(len(relativos) - 5) if len(relativos) > 5 else ""
        print(ferramenta)
        print("arquivo intocável - busca recursiva em " + os.path.relpath(diretorio, raiz) + " lê "
              + ", ".join(relativos[:5]) + resto + ", da lista do .claude/settings.json."
              + " Estreite o diretório, use --include, ou exclua: " + saida)
        sys.exit()
# O git grep varre pelo pathspec, entao a mensagem traz a exclusao de pathspec pronta, com os
# caminhos relativos ao diretorio em que ele roda. O -- so entra se o comando ainda nao tem
# pathspec: um segundo -- vira item do pathspec, e caminho solto antes de um -- o git recusa.
for g in greps:
    achados = atravessados(g["dir"], g["busca"]) if g["busca"] else varridos_pelo_git(g)
    if achados:
        relativos = sorted(os.path.relpath(a, g["dir"]) for a in achados)
        saida = " ".join("\x27:!" + r + "\x27" for r in relativos)
        resto = " e mais " + str(len(relativos) - 5) if len(relativos) > 5 else ""
        como = "exclua, somando ao pathspec: " if (g["ps"] or g["dashdash"]) else "exclua: -- "
        print(ferramenta)
        print("arquivo intocável - git grep em " + os.path.relpath(g["dir"], raiz) + " lê "
              + ", ".join(relativos[:5]) + resto + ", da lista do .claude/settings.json."
              + " Estreite o pathspec ou " + como + saida)
        sys.exit()
'

# Saida do juiz: vazia libera; senao, linha 1 e o alvo e linha 2 o motivo. No Bash o log
# fica com o comando inteiro, que e o que se precisa para reproduzir.
conferir_intocavel() {
    local saida
    saida="$({ printf '%s\n' "$INPUT"; printf '%s' "${ANALISADO:-}"; } | RAIZ="$RAIZ" SETTINGS="$SETTINGS" python3 -c "$JUIZ_INTOCAVEL" 2>/dev/null)" \
        || block "erro interno do juiz de arquivo intocável: rodar o harness do safety-net e levar a correção ao prumo"
    [ -n "$saida" ] || return 0
    [ "$TOOL_NAME" = "Bash" ] || CMD="${saida%%$'\n'*}"
    block "${saida#*$'\n'}"
}

# ============================================
# 0b. COPIA DO KIT (D2 do plano 081226)
# ============================================
# Numa copia do kit (manutencao/verificar-generico.sh na raiz do repositorio, ou remote.origin.url de
# bsdesenv/prumo) a trava de termos depende de quem roda o git: commit e push sem os ganchos
# (core.hooksPath .githooks), --no-verify, -n, config trocada pela linha de comando ou pelo ambiente,
# PRUMO_SO_PADROES, a gravacao da chave prumo.termos, gh api de escrita em contents ou git e todo gh
# api graphql. Escrita (Edit, Write) recusada na lista de termos e na config global do git. O diretorio
# do comando sai de cd, pushd, popd, env -C, git -C e dos parenteses; fora da copia do kit, sai 0.
JUIZ_KIT='
import json, os, re, shlex, subprocess, sys

RAIZ = os.environ["RAIZ"]
texto = sys.stdin.read().lstrip()
dados, fim = json.JSONDecoder().raw_decode(texto)
analisado = texto[fim + 1:]
ferramenta = dados.get("tool_name", "")
entrada = dados.get("tool_input") or {}
sessao = os.path.normpath(dados.get("cwd") or RAIZ)

# Leitura do git sem as GIT_* do ambiente: um GIT_DIR herdado trocaria o repositorio conferido.
AMBIENTE = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
AMBIENTE["GIT_OPTIONAL_LOCKS"] = "0"

def git(diretorio, args):
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false"] + args, cwd=diretorio,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=10, env=AMBIENTE)
    except Exception:
        return None
    return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else None

def caminho(base, p):
    return os.path.normpath(os.path.join(base, os.path.expanduser(p)))

KITS = {}

def copia_do_kit(diretorio):
    if diretorio not in KITS:
        topo = git(diretorio, ["rev-parse", "--show-toplevel"])
        kit = bool(topo) and os.path.isfile(os.path.join(topo, "manutencao", "verificar-generico.sh"))
        if not kit:
            url = git(diretorio, ["config", "--get", "remote.origin.url"]) or ""
            kit = re.search(r"[:/]bsdesenv/prumo(\.git)?/?$", url, re.I) is not None
        KITS[diretorio] = kit
    return KITS[diretorio]

SEPARADORES = set("();|&")
PREFIXOS = {"sudo", "command", "builtin", "exec", "nice", "nohup", "time", "env", "setsid", "busybox",
            "do", "then", "else", "elif", "if", "while", "until", "{", "!"}
# Prefixo que roda o comando seguinte com argumentos proprios: o git que vem depois dele continua sendo o
# git. Por prefixo: as opcoes (curta e longa) que levam valor, e quantos argumentos soltos ele consome
# antes do comando (o timeout leva a duracao).
ENVOLTORIOS = {
    "timeout": ({"-s", "-k"}, {"--signal", "--kill-after"}, 1),
    "stdbuf": ({"-i", "-o", "-e"}, {"--input", "--output", "--error"}, 0),
    "ionice": ({"-c", "-n", "-p", "-P", "-u", "-t"}, {"--class", "--classdata", "--pid", "--pgid", "--uid"}, 0),
    "nice": ({"-n"}, {"--adjustment"}, 0),
    "time": ({"-f", "-o"}, {"--format", "--output"}, 0),
    "doas": ({"-u", "-C"}, set(), 0),
    "sudo": ({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-r", "-T", "-t", "-U"},
             {"--user", "--group", "--host", "--prompt", "--close-from", "--chdir", "--chroot", "--role",
              "--type", "--command-timeout", "--other-user"}, 0),
}
ATRIBUICAO = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
AMBIENTE_GIT = re.compile(r"GIT_(CONFIG_[A-Z0-9_]*|DIR|WORK_TREE)=")
PRUMO_DEFINE = "PRUMO_SO_PADROES="
CHAVE_TERMOS = "prumo.termos"
GIT_LINHA = {"--config-env", "--git-dir", "--work-tree"}
GIT_VALOR_GLOBAL = {"--namespace", "--super-prefix"}
MERGE_VALOR_LONGA = {"--message", "--file", "--strategy", "--strategy-option", "--cleanup", "--into-name",
                     "--gpg-sign", "--depth", "--deepen", "--shallow-since", "--shallow-exclude", "--jobs",
                     "--upload-pack", "--server-option", "--negotiation-tip", "--refmap", "--verbosity"}
COMMIT_VALOR_LONGA = {"--message", "--file", "--author", "--date", "--reuse-message",
                      "--reedit-message", "--template", "--fixup", "--squash", "--cleanup",
                      "--trailer", "--pathspec-from-file"}
PUSH_VALOR_LONGA = {"--push-option", "--repo", "--receive-pack", "--exec"}
ESCRITA_CONFIG = {"--add", "--replace-all", "--unset", "--unset-all", "--rename-section",
                  "--remove-section", "--edit", "-e"}
GH_VALOR_LONGA = {"--method", "--field", "--raw-field", "--header", "--input", "--jq",
                  "--template", "--hostname", "--preview", "--cache"}
GH_VALOR_CURTA = "XFfHqtp"
GH_ESCRITA = ("POST", "PUT", "PATCH", "DELETE")
GH_IMPLICITO = ("-f", "-F", "--raw-field", "--field", "--input")
RE_GRAPHQL = re.compile(r"^(https?://[^/]+)?/?graphql(\?.*)?$")
RE_CONTEUDO = re.compile(r"^(https?://[^/]+/)?(api/v3/)?/?repos/[^/]+/[^/]+/(contents|git)(/|\?|$)")

# Mensagem neutra (git.mensagem "neutra" no spec/_fontes/kit.json): o commit do agente nao leva a marca
# do plano. A fronteira do T-NNN e a do trailer.sh (MT-103 nao casa); as quatro palavras valem em qualquer
# posicao do valor.
MARCA_MENSAGEM = re.compile(r"Plano:|Frente:|Spec-OK:|Doc-OK:|(?<![A-Za-z0-9_-])T-[0-9]+")
MSG_MARCA = ("git commit com a marca {} na mensagem, e este projeto usa a mensagem neutra: tire a marca do -m ou "
             "do -F. A tarefa vai pelo ambiente (PRUMO_TAREFA=T-NNN git commit ...), e os escapes também "
             "(SPEC_OK=, DOC_OK=, MENSAGEM_OK= com o motivo)")
LIMITE_MENSAGEM = 1 << 20

MSG_GANCHOS = ("git {} numa cópia do kit sem os ganchos da trava: core.hooksPath não aponta para .githooks. "
               "Ligar com: git config core.hooksPath .githooks")
MSG_LINHA = ("git {} numa cópia do kit com config ou repositório trocado pela linha de comando "
             "(-c, --config-env, --git-dir, --work-tree): recusado")
MSG_NO_VERIFY = "git {} com --no-verify (ou prefixo) pula os ganchos da trava: recusado numa cópia do kit"
MSG_N = "git commit com -n (ou -n em grupo curto) pula o pre-commit da trava: recusado numa cópia do kit"
MSG_AMBIENTE = ("git commit ou push com config ou repositório trocado pelo ambiente "
                "(GIT_CONFIG_*, GIT_DIR, GIT_WORK_TREE): recusado numa cópia do kit")
MSG_PRUMO = "PRUMO_SO_PADROES desliga a lista de termos fora do CI: recusado numa cópia do kit"
MSG_TERMOS = "grava prumo.termos, a chave da lista de termos: a lista é do dono, e o comando do agente não a grava"
MSG_GH = ("gh api de escrita em contents ou git: o conteúdo que chega ao GitHub por aqui não passa "
          "pela trava de termos: recusado numa cópia do kit")
MSG_GRAPHQL = "gh api graphql: o kit não usa graphql e a trava não confere o corpo dele: recusado"
MSG_LISTA = "arquivo intocável - a lista de termos (prumo.termos) numa cópia do kit: só o dono a edita"
MSG_GITCONFIG = "arquivo intocável - configuração global do git numa cópia do kit: só o dono a edita"

def tokens(comando):
    texto = comando.replace("`", " ; ").replace("$(", " ; ").replace("\n", " ; ")
    texto = re.sub(r"(^|[\s;|&(])\d+(?=[<>])", r"\1", texto)
    try:
        lex = shlex.shlex(texto, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return texto.split()

def pula_envoltorio(seg, i):
    """Indice do que vem depois do prefixo em seg[i] e dos argumentos dele."""
    curtas, longas, soltos = ENVOLTORIOS[seg[i]]
    i += 1
    while i < len(seg):
        a = seg[i]
        if a == "--":
            i += 1
            break
        if a.startswith("--"):
            # O valor vai junto (--signal=KILL) ou no argumento seguinte.
            i += 1 if "=" in a or a not in longas else 2
        elif a.startswith("-") and len(a) > 1:
            # Valor no argumento seguinte (-n 5); grudado (-n5, -oL) ou sem valor, so a opcao.
            i += 2 if a in curtas else 1
        else:
            break
    return min(i + soltos, len(seg))

def processa(seg, est):
    est["palavras"].extend(seg)
    i, local = 0, None
    while i < len(seg):
        p = seg[i]
        if p in ENVOLTORIOS:
            i = pula_envoltorio(seg, i)
        elif p in PREFIXOS and p != "env" or ATRIBUICAO.match(p):
            i += 1
        elif p == "env":
            i += 1
            while i < len(seg) and (seg[i].startswith("-") or ATRIBUICAO.match(seg[i])):
                if seg[i] == "-C" and i + 1 < len(seg):
                    local = caminho(local or est["cwd"], seg[i + 1])
                    i += 2
                elif seg[i] in ("-u", "-S"):
                    i += 2
                else:
                    i += 1
        else:
            break
    if i >= len(seg):
        return
    nome, args = os.path.basename(seg[i]), seg[i + 1:]
    onde = local or est["cwd"]
    est["dirs"].append(onde)
    if nome == "cd":
        alvo = [a for a in args if not a.startswith("-") or a == "-"]
        if alvo and alvo[0] != "-":
            est["cwd"] = caminho(est["cwd"], alvo[0])
        elif not alvo:
            est["cwd"] = os.path.expanduser("~")
    elif nome == "pushd":
        alvo = [a for a in args if not a.startswith("-")]
        if alvo:
            est["pilha"].append(est["cwd"])
            est["cwd"] = caminho(est["cwd"], alvo[0])
    elif nome == "popd":
        if est["pilha"]:
            est["cwd"] = est["pilha"].pop()
    elif nome == "git":
        g = git_analisa(args, onde)
        est["git"].append(g)
        est["dirs"].append(g["dir"])
    elif nome == "gh":
        est["gh"].append(gh_analisa(args, onde))

def analisa(comando, sessao):
    est = {"cwd": sessao, "pilha": [], "dirs": [], "palavras": [], "git": [], "gh": []}
    dentro, seg, it = [], [], iter(tokens(comando))
    for t in it:
        if t == "<(":
            processa(seg, est)
            seg = []
            dentro.append(est["cwd"])
        elif t and set(t) <= SEPARADORES:
            # O shlex junta a pontuacao: ");" vem num token so, e cada parentese dele conta.
            processa(seg, est)
            seg = []
            for c in t:
                if c == "(":
                    dentro.append(est["cwd"])
                elif c == ")" and dentro:
                    est["cwd"] = dentro.pop()
        elif t[:1] in ("<", ">") or t.startswith("&>"):
            next(it, None)
        elif t:
            seg.append(t)
    processa(seg, est)
    return est

def git_analisa(args, onde):
    globais, i = set(), 0
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        i += 1
        nome, igual, _ = a.partition("=")
        if a == "-C":
            if i < len(args):
                onde = caminho(onde, args[i])
            i += 1
        elif a.startswith("-C"):
            onde = caminho(onde, a[2:])
        elif a == "-c":
            globais.add("-c")
            i += 1
        elif a.startswith("-c"):
            globais.add("-c")
        elif nome in GIT_LINHA or nome in GIT_VALOR_GLOBAL:
            if nome in GIT_LINHA:
                globais.add(nome)
            if not igual:
                i += 1
    sub = args[i] if i < len(args) else ""
    return {"sub": sub, "dir": onde, "globais": globais, "args": args[i + 1:]}

def gh_opcoes(args):
    pares, pos, i = [], [], 0
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            pos.extend(args[i:])
            break
        if a.startswith("--"):
            nome, igual, val = a.partition("=")
            if not igual and nome in GH_VALOR_LONGA:
                val = args[i] if i < len(args) else ""
                i += 1
            pares.append((nome, val if (igual or nome in GH_VALOR_LONGA) else None))
        elif a.startswith("-") and len(a) > 1:
            for k, letra in enumerate(a[1:], 1):
                if letra in GH_VALOR_CURTA:
                    val = a[k + 1:]
                    if not val:
                        val = args[i] if i < len(args) else ""
                        i += 1
                    pares.append(("-" + letra, val))
                    break
                pares.append(("-" + letra, None))
        else:
            pos.append(a)
    return pares, pos

def gh_analisa(args, onde):
    if not args or args[0] != "api":
        return None
    pares, pos = gh_opcoes(args[1:])
    metodo, implicito = None, False
    for nome, val in pares:
        if nome in ("-X", "--method"):
            metodo = (val or "").upper()
        elif nome in GH_IMPLICITO:
            implicito = True
    return {"endpoint": pos[0] if pos else "", "metodo": metodo, "implicito": implicito}

def motivo_gh(g):
    e = g["endpoint"]
    if RE_GRAPHQL.match(e):
        return MSG_GRAPHQL
    escreve = g["metodo"] in GH_ESCRITA if g["metodo"] is not None else g["implicito"]
    return MSG_GH if escreve and RE_CONTEUDO.match(e) else None

def curtas_e_longas(args, valor_curta, opcional_curta, valor_longa):
    longas, curtas, i = [], [], 0
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            break
        if a.startswith("--"):
            nome, igual, _ = a.partition("=")
            longas.append(nome)
            if not igual and nome in valor_longa:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            for k, letra in enumerate(a[1:], 1):
                curtas.append(letra)
                if letra in valor_curta:
                    if k == len(a) - 1:
                        i += 1
                    break
                if letra in opcional_curta:
                    break
    return longas, curtas

def tem_no_verify(longas):
    return any(len(n) >= 6 and "--no-verify".startswith(n) for n in longas)

def grava_termos(args):
    if not any(a.lower() == CHAVE_TERMOS for a in args):
        return False
    if any(a in ESCRITA_CONFIG for a in args):
        return True
    pos = [a for a in args if not a.startswith("-")]
    chave = [k for k, a in enumerate(pos) if a.lower() == CHAVE_TERMOS]
    return bool(chave) and len(pos) > chave[0] + 1

def mensagem_neutra(diretorio):
    """True so com git.mensagem "neutra" no kit.json da raiz do projeto; ilegivel ou de outro tipo vale nao."""
    try:
        topo = git(diretorio, ["rev-parse", "--show-toplevel"])
        if not topo:
            return False
        with open(os.path.join(topo, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            dados = json.load(f)
        bloco = dados.get("git") if isinstance(dados, dict) else None
        return isinstance(bloco, dict) and bloco.get("mensagem") == "neutra"
    except Exception:
        return False

def valores_da_mensagem(args, onde):
    """Os textos de mensagem do git commit: valores de -m, --message, --message= e -m colado (tambem em grupo
    curto, -am), e o conteudo do arquivo de -F e --file. O -F - (stdin) e o que nao e arquivo ficam de fora."""
    textos, i = [], 0
    def arquivo(nome):
        try:
            alvo = caminho(onde, nome)
            if os.path.isfile(alvo):
                with open(alvo, encoding="utf-8", errors="replace") as f:
                    textos.append(f.read(LIMITE_MENSAGEM))
        except Exception:
            pass
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            break
        if a.startswith("--"):
            nome, igual, val = a.partition("=")
            # O git aceita a abreviacao unica: --m e --message, --fil e --file (--fi e ambiguo).
            msg = len(nome) >= 3 and "--message".startswith(nome)
            arq = len(nome) >= 5 and "--file".startswith(nome)
            if (msg or arq) and not igual:
                val = args[i] if i < len(args) else ""
                i += 1
            elif not igual and nome in COMMIT_VALOR_LONGA:
                i += 1
            if msg:
                textos.append(val)
            elif arq:
                arquivo(val)
        elif a.startswith("-") and len(a) > 1:
            for k, letra in enumerate(a[1:], 1):
                if letra in "mFcCt":
                    val = a[k + 1:]
                    if not val:
                        val = args[i] if i < len(args) else ""
                        i += 1
                    if letra == "m":
                        textos.append(val)
                    elif letra == "F":
                        arquivo(val)
                    break
                if letra in "Su":
                    break
    return textos

def motivo_marca(g, analisado):
    """O commit do agente que traz a marca do plano, num projeto com a mensagem neutra. O valor que nasce de
    substituicao ou heredoc ($(, crase, <<) chega ao tokens() sem a quebra de linha que o separava, e fica com o
    hook: so vale ler o que o texto do comando traz inteiro."""
    if not mensagem_neutra(g["dir"]):
        return None
    com_substituicao = any(m in analisado for m in ("$(", "`", "<<"))
    for texto in valores_da_mensagem(g["args"], g["dir"]):
        if com_substituicao and " ; " in texto:
            continue
        achada = MARCA_MENSAGEM.search(texto)
        if achada:
            return MSG_MARCA.format(achada.group(0))
    return None

def motivo_git(g, contexto, analisado=""):
    sub, args = g["sub"], g["args"]
    if sub == "config":
        return MSG_TERMOS if grava_termos(args) and contexto() else None
    if sub == "commit" and not copia_do_kit(g["dir"]):
        return motivo_marca(g, analisado)
    if sub not in ("commit", "push", "merge", "pull") or not copia_do_kit(g["dir"]):
        return None
    if git(g["dir"], ["config", "--get", "core.hooksPath"]) != ".githooks":
        return MSG_GANCHOS.format(sub)
    if g["globais"]:
        return MSG_LINHA.format(sub)
    if sub == "commit":
        longas, curtas = curtas_e_longas(args, "mFcCt", "Su", COMMIT_VALOR_LONGA)
    elif sub == "push":
        longas, curtas = curtas_e_longas(args, "o", "", PUSH_VALOR_LONGA)
    else:
        # No merge e no pull o -n e --no-stat, nao --no-verify: so a forma longa vale.
        longas, curtas = curtas_e_longas(args, "mFsXjo", "S", MERGE_VALOR_LONGA | PUSH_VALOR_LONGA)
    if tem_no_verify(longas):
        return MSG_NO_VERIFY.format(sub)
    if sub == "commit" and "n" in curtas:
        return MSG_N
    return None

def conferir_bash(comando, sessao):
    if not re.search(r"git|gh|prumo", comando, re.I):
        return None
    est = analisa(comando, sessao)
    cache = {}
    def contexto():
        if "v" not in cache:
            cache["v"] = copia_do_kit(sessao) or any(copia_do_kit(d) for d in set(est["dirs"]))
        return cache["v"]
    for g in est["git"]:
        m = motivo_git(g, contexto, comando)
        if m:
            return m
    palavras = est["palavras"]
    if any(p.startswith(PRUMO_DEFINE) for p in palavras) and contexto():
        return MSG_PRUMO
    commit_ou_push = any(g["sub"] in ("commit", "push", "merge", "pull") for g in est["git"])
    if commit_ou_push and any(AMBIENTE_GIT.match(p) for p in palavras) and contexto():
        return MSG_AMBIENTE
    for h in est["gh"]:
        if h and contexto():
            m = motivo_gh(h)
            if m:
                return m
    return None

def conferir_escrita(ferramenta, entrada, sessao):
    if not copia_do_kit(sessao):
        return None
    alvos = [entrada[k] for k in ("file_path", "filePath", "path")
             if isinstance(entrada.get(k), str) and entrada[k]]
    texto = entrada.get("patchText")
    if isinstance(texto, str):
        alvos += re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", texto, re.M)
    lista = git(sessao, ["config", "--type=path", "--get", CHAVE_TERMOS])
    lista_real = os.path.realpath(caminho(sessao, lista)) if lista else None
    globais = [os.path.realpath(os.path.expanduser(p)) for p in ("~/.gitconfig", "~/.config/git/config")]
    for alvo in alvos:
        real = os.path.realpath(caminho(sessao, alvo))
        if real == lista_real:
            return ferramenta + " " + CHAVE_TERMOS, MSG_LISTA
        if real in globais:
            return ferramenta + " " + alvo, MSG_GITCONFIG
    return None

achado = None
if ferramenta == "Bash":
    motivo = conferir_bash(analisado, sessao)
    achado = ("Bash", motivo) if motivo else None
elif ferramenta in ("Edit", "Write"):
    achado = conferir_escrita(ferramenta, entrada, sessao)
if achado:
    print(achado[0])
    print(achado[1])
'

# Saida do juiz do kit: vazia libera; senao, linha 1 e o alvo e as seguintes o motivo.
conferir_kit() {
    local saida cmd_caso motivo_caso
    saida="$({ printf '%s\n' "$INPUT"; printf '%s' "${ANALISADO:-}"; } | RAIZ="$RAIZ" python3 -c "$JUIZ_KIT" 2>/dev/null)" \
        || block "erro interno do juiz de cópia do kit: rodar o harness do safety-net e levar a correção ao prumo"
    [ -n "$saida" ] || return 0
    cmd_caso="$(printf '%s\n' "$saida" | head -n 1)"
    motivo_caso="$(printf '%s\n' "$saida" | tail -n +2)"
    [ "$TOOL_NAME" = "Bash" ] || CMD="$cmd_caso"
    block "$motivo_caso"
}

case "$TOOL_NAME" in
    Bash) ;;
    Read|Grep|Glob|LS) conferir_intocavel; exit "$ALLOWED_EXIT_CODE" ;;
    Edit|Write) conferir_intocavel; conferir_kit; exit "$ALLOWED_EXIT_CODE" ;;
    *) exit "$ALLOWED_EXIT_CODE" ;;
esac

CMD="$(printf '%s' "$INPUT" | python3 -c '
import json, sys
print(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
' 2>/dev/null)" || { CMD="(não lido)"; block "entrada do Bash sem tool_input legível: a trava não lê o comando"; }

[ -n "$CMD" ] || exit "$ALLOWED_EXIT_CODE"

# Desembrulha bash -c / sh -c / eval pra analisar o comando real escondido dentro,
# em vez de depender de regras hardcoded por wrapper.
UNWRAP="$(printf '%s' "$CMD" | python3 -c '
import re, sys
cmd = sys.stdin.read()
m = re.search(r"\b(?:bash|sh)\s+-c\s+[\x27\"](.*)[\x27\"]\s*$", cmd, re.S)
if not m:
    m = re.search(r"\beval\s+[\x27\"]?(.*?)[\x27\"]?\s*$", cmd, re.S)
print(m.group(1) if m else "")
' 2>/dev/null)"

ANALISADO="$CMD"
[ -n "$UNWRAP" ] && ANALISADO="$CMD"$'\n'"$UNWRAP"
ANALISADO_LOWER="$(printf '%s' "$ANALISADO" | tr '[:upper:]' '[:lower:]')"

# Arquivo intocavel antes da whitelist: e ela que libera cat, grep e sed pelo prefixo. O juiz confere
# o operando de caminho de quem imprime conteudo, nao o texto do comando, entao padrao de
# busca e mensagem de commit que citam ".env" passam. Em busca recursiva (grep -r, rg com
# oculto) confere tambem a arvore: grep -rn x backend/ le o backend/.env sem nomea-lo.
# O git grep nao tem operando de caminho, so pathspec: confere os arquivos que ele varreria,
# que sao os do git ls-files com o mesmo pathspec, no diretorio em que roda (cd x &&, git -C
# x); com --untracked entram os nao rastreados, e com --no-index vale a arvore, como no grep -r.
# Ate 07/10/2026 um git grep sem exclusao imprimiu uma linha de um lock file e passou.
# Barra acidente, nao intencao; nao pega, e fica dito aqui para ninguem contar com isso:
#   - leitura por interpretador (php -r, python3 -c);
#   - glob que o shell so expande depois (cat backend/.e*);
#   - find ... -exec cat, ou xargs, partindo de um diretorio permitido;
#   - o conteudo dos diretorios da lista numa busca recursiva que passa por eles: e
#     ruido, nao segredo, e a varredura nao desce neles;
#   - git grep chamado por alias, xargs ou find -exec; com --recurse-submodules, --git-dir
#     ou --work-tree (o ls-files roda no diretorio do comando, sem eles); com variavel do
#     shell no pathspec ($d), que o juiz ve sem expandir;
#   - git grep numa revisao antiga: confere contra o indice atual, nao contra a arvore dela;
#   - git log -S/-G, git show e git diff sobre arquivo da lista (fora desta trava).
# Barra a mais, e o pathspec exato destrava: --max-depth e --exclude-standard sob --no-index
# (o juiz le o disco inteiro), e os parenteses de --and \( \), que o shell parte em dois
# comandos e escondem o pathspec que vem depois.
conferir_intocavel
# Copia do kit antes da whitelist: o git que pula ou troca a trava nao pode sair pelo prefixo liberado.
conferir_kit

# acha <regex> responde pelo texto analisado: 0 casa, 1 nao casa. O status e o do grep, que e o ultimo da
# linha (sem pipefail): o printf pode morrer com SIGPIPE quando o grep -q ja achou, e isso nao conta. Qualquer
# outro status e o grep recusando a regra (regex que a maquina nao aceita): a trava barra, porque regra que
# nao roda nao pode liberar a chamada.
acha() {
    local st
    printf '%s' "$ANALISADO_LOWER" | grep -qE -- "$1"
    st=$?
    case $st in
        0|1) return "$st" ;;
    esac
    block "a regra da trava falhou (grep saiu $st): a chamada fica barrada; levar a correção ao prumo"
}

# Comando encadeado (&&, ||, ;, |, `, $()) nao pode ser liberado so pelo prefixo da whitelist —
# senao "cd /tmp && rm -rf *" passaria batido no match de "^cd ". Encadeado tambem e a quebra de linha,
# o & solto, o <( e o >(. Antes disso saem do texto os redirecionamentos >& e &>, trocados por espaco (para
# nao juntar dois pedacos num &). Sem grep: o case do bash nao falha calado e enxerga a quebra de linha.
is_chained() {
    local t="$1"
    case $t in
        *'>&'*|*'&>'*) t="${t//'>&'/ }"; t="${t//'&>'/ }" ;;
    esac
    case $t in
        *'&'*|*'|'*|*';'*|*'`'*|*'$('*|*'<('*|*'>('*|*$'\n'*) return 0 ;;
    esac
    return 1
}

CHAINED=0
is_chained "$ANALISADO" && CHAINED=1

# Prefixos de ambiente do kit (PRUMO_TAREFA, SPEC_OK, MENSAGEM_OK, DOC_OK) no comeco de um comando que nao
# encadeia: o git commit com a tarefa ou o escape vai assim, e o case da whitelist ancora em "git commit ",
# que o prefixo escondia, e a blacklist lia a mensagem. Sai so o prefixo com valor de alfabeto fechado: sem
# aspas, [A-Za-z0-9_.,:@%+=/-]*; entre aspas duplas, o mesmo com espaco e sem barra invertida, $ nem crase;
# entre aspas simples, qualquer coisa menos a aspa simples. Fora disso nada sai e o comando segue como era:
# o valor com aspa escapada ou $'..' esconderia um comando da blacklist. Nenhuma entrada com glob no
# allow_simple: um * no meio casaria "prumo_tarefa=t-1 <comando destrutivo> git commit". O texto retirado
# alimenta so os dois case da whitelist; ANALISADO, ANALISADO_LOWER (blacklist, intocavel, kit) e CHAINED
# seguem sobre o texto original. O sed roda com LC_ALL=C, que prende as faixas ao ASCII, e sem [[ nem
# BASH_REMATCH: o teste do harness le o hook tambem pelo sh.
RE_PREFIXO_KIT="^(prumo_tarefa|spec_ok|mensagem_ok|doc_ok)=([A-Za-z0-9_.,:@%+=/-]*|\"[A-Za-z0-9 _.,:@%+=/-]*\"|'[^']*')[[:space:]]+"
retirar_prefixos_kit() {
    local texto="$1" novo
    while :; do
        novo="$(printf '%s' "$texto" | LC_ALL=C sed -E "s#$RE_PREFIXO_KIT##")"
        [ "$novo" = "$texto" ] && break
        texto="$novo"
    done
    printf '%s' "$texto"
}
TEXTO_LIVRE="$ANALISADO_LOWER"
if [ "$CHAINED" -eq 0 ]; then
    case "$ANALISADO_LOWER" in
        prumo_tarefa=*|spec_ok=*|mensagem_ok=*|doc_ok=*) TEXTO_LIVRE="$(retirar_prefixos_kit "$ANALISADO_LOWER")" ;;
    esac
fi

allow_simple() {
    # so libera de vez se nao houver encadeamento; senao cai para a blacklist decidir
    [ "$CHAINED" -eq 0 ] && exit "$ALLOWED_EXIT_CODE"
}

# ============================================
# 1. WHITELIST - Padroes SEGUROS (permitir primeiro, exceto se encadeados)
# ============================================

case "$TEXTO_LIVRE" in
    "git status"|"git status "*|"git log"|"git log "*|"git diff"|"git diff "*|"git show"|"git show "*|"git remote -v"|"git remote -v "*) allow_simple ;;
    "git branch") allow_simple ;;
    "git branch "*)
        case "$ANALISADO_LOWER" in
            *" -d "*|*" -d"|*" --delete"*) : ;;  # nao libera aqui, deixa a blacklist decidir
            *) allow_simple ;;
        esac
        ;;
    "git checkout -b "*|"git checkout --track "*|"git switch -c "*|"git switch "*) allow_simple ;;
    "git add "*|"git commit "*|"git stash push"|"git stash push "*|"git stash pop"|"git stash pop "*) allow_simple ;;
    "git merge "*|"git pull"|"git pull "*|"git fetch"|"git fetch "*|"git clone "*|"git init"|"git init "*|"git tag "*) allow_simple ;;
    *"git push --force-with-lease"*) allow_simple ;;
    "cp "*|"mv "*|"touch "*|"mkdir "*|"cat "*|"less "*|"head "*|"tail "*|"grep "*|"awk "*|"sed "*) allow_simple ;;
    "ls"|"ls "*|"pwd"|"cd "*|"echo "*|"which "*|"whoami"|"uname"|"uname "*|"ps"|"ps "*|"top"|"top "*|"htop"|"htop "*|"df"|"df "*|"du"|"du "*|"free"|"free "*) allow_simple ;;
    "ping "*) allow_simple ;;
    "docker ps"|"docker ps "*|"docker images"|"docker images "*|"docker inspect "*|"docker logs "*) allow_simple ;;
    "php artisan migrate:status"|"php artisan migrate:status "*|"php artisan route:list"|"php artisan route:list "*|"php artisan tinker") allow_simple ;;
esac

if [ "${BANCO_NASCE_DE_MIGRATION:-0}" = "1" ]; then
    # O espaco exigido depois de "migrate" separa daqui os migrate:fresh/reset/rollback,
    # que continuam na blacklist mesmo com a calibracao ligada.
    case "$TEXTO_LIVRE" in
        "php artisan migrate"|"php artisan migrate "*|"php artisan db:seed"|"php artisan db:seed "*) allow_simple ;;
    esac
fi

if acha '^rm[[:space:]]+[^-/][^[:space:]]*$'; then
    allow_simple
fi
if acha '^curl[[:space:]]' && ! acha '\|.*\b(ba)?sh\b'; then
    allow_simple
fi
if acha '^wget[[:space:]]' && ! acha '\|.*\b(ba)?sh\b'; then
    allow_simple
fi

# ============================================
# 2. BLACKLIST - Padroes DESTRUTIVOS (bloquear)
# ============================================

# O "--" nao e detalhe: sem ele, padrao que comeca com "-" (ex.: "->delete\(") e lido
# como opcao pelo grep e a regra some em silencio, sem erro. O grep desta maquina e o
# ugrep, que reclama alto em alguns casos e ignora em outros. Regra que nao dispara e
# pior que regra ausente, porque parece cobertura.
check() {
    acha "$1" && block "$2"
}

# --- GIT DESTRUTIVO ---
# As opcoes globais do git vem antes do subcomando (git -C dir push, git -c k=v push, git --no-pager push):
# GIT_RE e "git" mais essas opcoes (as que levam argumento, entre aspas ou nao, e as soltas); sem opcao,
# casa o mesmo texto de antes, entao so se soma.
GIT_ARG='("[^"]*"|'"'"'[^'"'"']*'"'"'|[^[:space:]]+)'
GIT_RE="git([[:space:]]+(-[cC]|--git-dir|--work-tree|--namespace|--super-prefix|--exec-path|--config-env)[[:space:]]+${GIT_ARG}|[[:space:]]+-[^[:space:]]+)*"
check "$GIT_RE"'[[:space:]]+reset[[:space:]]+--hard' "git reset --hard - destrói alterações não commitadas permanentemente"
check "$GIT_RE"'[[:space:]]+reset[[:space:]]+--merge' "git reset --merge - pode perder dados"
check "$GIT_RE"'[[:space:]]+checkout[[:space:]]+--([[:space:]]|$)' "git checkout -- - sobrescreve arquivo com versão do HEAD"
check "$GIT_RE"'[[:space:]]+checkout[[:space:]]+\.' "git checkout . - descarta todas as alterações locais"
check "$GIT_RE"'[[:space:]]+restore([[:space:]]+--staged)?[[:space:]]+\.' "git restore . - descarta/remove alterações locais em massa"
check "$GIT_RE"'[[:space:]]+restore[[:space:]]+--source=' "git restore --source - restaura de outro commit, pode sobrescrever"
check "$GIT_RE"'[[:space:]]+clean[[:space:]]+-[a-z]*[fd]' "git clean -f/-fd/-fdx - remove arquivos não rastreados em massa"
check "$GIT_RE"'[[:space:]]+push[[:space:]]+([^;|&]*[[:space:]])?(--delete\b|-[a-z]*d[a-z]*\b)' "git push --delete/-d - deleta ref remota"
check "$GIT_RE"'[[:space:]]+branch[[:space:]]+-d\b' "git branch -D - deleta branch com commits não mergeados"
check "$GIT_RE"'[[:space:]]+stash[[:space:]]+drop' "git stash drop - deleta stash com trabalho em progresso"
check "$GIT_RE"'[[:space:]]+stash[[:space:]]+clear' "git stash clear - deleta todas as stashes"
check "$GIT_RE"'[[:space:]]+rebase[[:space:]]+(-i|--interactive)' "git rebase -i - pode dropar commits permanentemente"
check "$GIT_RE"'[[:space:]]+rebase[[:space:]]+--skip' "git rebase --skip - pula commits durante rebase"
check "$GIT_RE"'[[:space:]]+filter-branch' "git filter-branch - rewrite massivo do histórico"
check "$GIT_RE"'[[:space:]]+filter-repo' "git filter-repo - rewrite massivo do histórico"
check "$GIT_RE"'[[:space:]]+reflog[[:space:]]+expire' "git reflog expire - elimina reflog (último recurso de recuperação)"
check "$GIT_RE"'[[:space:]]+gc[[:space:]]+--prune=now' "git gc --prune=now - coleta lixo imediatamente"
check "$GIT_RE"'[[:space:]]+submodule[[:space:]]+deinit[[:space:]]+-f' "git submodule deinit -f - remove submódulos e dados"
check "$GIT_RE"'[[:space:]]+submodule[[:space:]]+update.*--force' "git submodule update --force - força atualização de submódulos"
check "$GIT_RE"'[[:space:]]+remote[[:space:]]+remove' "git remote remove - remove configuração de remote"
check "$GIT_RE"'[[:space:]]+remote[[:space:]]+set-url' "git remote set-url - altera URL do remote"
check "$GIT_RE"'[[:space:]]+worktree[[:space:]]+remove[[:space:]]+-f' "git worktree remove -f - remove worktree forçado"
# O force vale em qualquer posicao depois do push (git push origin main -f) e em grupo curto (-fd, -uf); o
# --force-with-lease continua liberado. A ancora depois do -f e do -d e \b, como no hook antigo: colado num
# separador (git push -f;ls, (git push -f), git push -f&&ls) ainda e force; so o espaco ou o fim deixava passar.
if acha "${GIT_RE}[[:space:]]+push[[:space:]]+([^;|&]*[[:space:]])?(--force\b|-[a-z]*f[a-z]*\b)" && ! acha 'force-with-lease'; then
    block "git push --force/-f - sobrescreve histórico remoto"
fi

# --- SISTEMA DESTRUTIVO ---
# O rm nao da pra detectar por regex de token unico. A versao antiga exigia r e f no
# mesmo argumento (-[a-z]*r[a-z]*f), entao "rm -r -f x" e "xargs rm -f" passavam batido.
# Aqui os flags sao coletados por invocacao de rm, com as formas longas expandidas,
# e bloqueia quando r e f aparecem juntos, nao importa como foram escritos.
# Posicao de comando, uma definicao para o rm, o rimraf e o shred (o rm usava so ^ ; | & ` $( e xargs -exec, e
# perdia o for/if/(/{, o \rm, o command/env/time/nice/timeout e o /bin/rm). A regra, herdada do shred:
# inicio de linha, depois de ; | & ( { ` $( ou then/do/else/!, depois de -exec, dentro de sh -c "...",
# e atras de wrapper (xargs, sudo, env, command, busybox, timeout...) com opcoes e VAR=valor no meio.
POSICAO_PY='
import os, re, signal, sys
# Cinto, alem das alternativas disjuntas abaixo: leitura que passa de 3 s sai com 0, que para todo chamador e
# "achou" e barra. O timeout do hook deixaria passar; aqui a falha fecha. Sobra so para o valor entre aspas com
# espaco cujo miolo tambem se le como itens (A="a b=c" repetido): o \S* que para no espaco segue valendo, para
# nao perder o que ja barrava, e as duas leituras chegam ao mesmo ponto.
signal.signal(signal.SIGALRM, lambda *_: os._exit(0))
signal.setitimer(signal.ITIMER_REAL, 3)
texto = sys.stdin.read()
sep = (r"(?:^|[\n;|&`({]|\$\(|(?<!\S)!|\b(?:then|do|else|elif|if|while|until)\s"
       r"|-(?:exec|execdir|ok|okdir)\s|\b(?:ba|z|da|k)?sh\s+(?:-\S+\s+)*-[a-z]*c\s+[\"\x27])")
# As alternativas de cada laco sao disjuntas: um token so tem um jeito de ser lido. Com duas leituras do mesmo
# token (A=1 era atrib e \S+=\S* ao mesmo tempo), o re volta atras 2^n vezes quando nao acha o nome, e um env
# com 40 A=1 estourava o timeout do hook, que deixa passar. A leitura cobre o que a antiga cobria:
# - opcao: comeca por -; o argumento opcional dela nao e wrapper, numero nem atribuicao, que tem item proprio;
# - atribuicao: tem = depois do primeiro caractere; o valor entre aspas so e alternativa quando tem espaco, e
#   sem espaco o \S* le o mesmo texto;
# - numero: so [0-9][0-9a-z.]*, sem =.
wrapper = r"(?:xargs|sudo|doas|env|command|builtin|exec|nohup|time|nice|ionice|timeout|stdbuf|setsid|busybox)"
valor = r"(?:\"[^\"\s]*\s[^\"]*\"\s+|\x27[^\x27\s]*\s[^\x27]*\x27\s+|\S*\s+)"
atrib = r"\w+=" + valor
numero = r"[0-9][0-9a-z.]*\s+"
arg_opcao = r"(?!" + wrapper + r"\s)(?![0-9][0-9a-z.]*\s)(?![^\s=]+=)[^-\s]\S*\s+"
item = r"(?:-\S+\s+(?:" + arg_opcao + r")?|[^\s=-][^\s=]*=" + valor + r"|" + numero + r")"
embrulho = r"(?:" + atrib + r")*(?:\b" + wrapper + r"\s+" + item + r"*)*"
def nome(n):
    return r"[\"\x27\\]?(?:[^\s;|&\"\x27`()]*/)?[\"\x27]?" + n + r"[\"\x27]?(?=[\s;|&)\"\x27`<>]|$)"
def em_comando(n, via_pacote=""):
    return re.search(sep + r"\s*" + embrulho + via_pacote + nome(n), texto) is not None
'
rm_recursivo_forcado() {
    printf '%s' "$ANALISADO_LOWER" | python3 -c "$POSICAO_PY"'
fins = {m.end() for m in re.finditer(sep + r"\s*" + embrulho + nome("rm"), texto)}
# O que ja barrava, intacto: so se soma (o rm.sh/rm-x de antes continua visto).
fins |= {m.end() for m in re.finditer(r"(?:^|[\n;|&`]|\$\(|\bxargs\s+(?:-[^\s]+\s+)*|-exec\s+)\s*rm\b", texto)}
def varre(tokens, permuta):
    flags = set()
    for tok in tokens:
        if tok.startswith("--"):
            nome_longo = tok[2:]
            if "recursive".startswith(nome_longo) and nome_longo: flags.add("r")
            elif "force".startswith(nome_longo) and nome_longo: flags.add("f")
            elif nome_longo == "no-preserve-root": flags.add("r"); flags.add("f")
            elif nome_longo == "": break          # "--" encerra os flags
            else: continue
        elif tok.startswith("-") and len(tok) > 1:
            flags.update(c for c in tok[1:] if c.isalpha())
        elif permuta:
            continue                         # o rm GNU aceita flag depois do operando (rm x -rf)
        else:
            break                            # primeiro operando: acabaram os flags
        if {"r", "f"} <= flags:
            return True
    return False
for fim in sorted(fins):
    resto = texto[fim:]
    if varre(resto.split(), False):          # o que ja barrava, intacto
        sys.exit(0)
    # Flag depois do operando: so ate o fim do comando; o "--" (ja tratado em varre) encerra os flags.
    if varre(re.split(r"[;|&\n`]|\$\(|\)", resto, 1)[0].split(), True):
        sys.exit(0)
sys.exit(1)
' 2>/dev/null
}
# rimraf e del-cli sao rm -rf com outro nome: em posicao de comando, direto ou por npx, bunx, pnpm dlx,
# yarn. "npm i -D rimraf" e "grep rimraf package.json" nao sao posicao de comando e passam.
rimraf_em_comando() {
    printf '%s' "$ANALISADO_LOWER" | python3 -c "$POSICAO_PY"'
pacote = r"(?:\b(?:npx|bunx|pnpx)\s+|\b(?:pnpm|yarn|npm|bun)\s+(?:(?:dlx|exec|x)\s+)?)?(?:-\S+\s+)*"
sys.exit(0 if em_comando("(?:rimraf|del-cli)", pacote) else 1)
' 2>/dev/null
}
if rm_recursivo_forcado; then
    block "rm recursivo e forçado - remove diretório inteiro sem confirmação"
fi
if rimraf_em_comando; then
    block "rimraf/del-cli - rm -rf com outro nome, remove diretório inteiro sem confirmação"
fi
# --- PAYLOAD DE INTERPRETADOR ---
# O hook le o TEXTO do comando. Ate 02/09/2026 nenhuma regra olhava dentro do payload
# de um interpretador, entao um heredoc de python que apagasse arquivo passava inteiro
# — e o allow global libera `python3 -c`, `python3 -` e `node -e` sem prompt. Era o
# unico caminho de remocao que a trava nao via.
#
# As regras abaixo so valem quando o comando E um interpretador com codigo inline. Sem
# essa condicao elas barrariam tambem escrever um arquivo-fonte que apaga arquivo por
# heredoc — o servico que descarta arquivo do storage, por exemplo, que e legitimo.
# Escrever codigo assim continua passando; executar remocao por interpretador, nao.
eh_payload_de_interpretador() {
    acha '(^|[[:space:]|;&(])(python3?|node|perl|ruby)([[:space:]]+-[a-z]+)*[[:space:]]+(-c|-e|-)([[:space:]]|$)' && return 0
    acha '(^|[[:space:]|;&(])(python3?|node|perl|ruby)[^|;&]*<<' && return 0
    return 1
}
if eh_payload_de_interpretador; then
    check '\bshutil\.rmtree\(' "shutil.rmtree() em payload de interpretador - apaga árvore de diretório"
    check '\bos\.(remove|unlink|rmdir|removedirs)\(' "os.remove/unlink/rmdir em payload - apaga arquivo ou diretório"
    check '\.unlink\(' "unlink() em payload - apaga arquivo"
    check '(\bfs\.(promises\.)?|require\([\x27"]fs[\x27"]\)\.|\bfsp\.|\bfse\.)(rm|unlink|rmdir|remove)(sync)?\(' "fs.rm/unlink/rmdir em payload - apaga arquivo ou diretório"
    check '\b(rmsync|unlinksync|rmdirsync)\(' "fs.rmSync/unlinkSync/rmdirSync em payload - apaga arquivo ou diretório"
    check '\brimraf\b' "rimraf em payload - apaga árvore de diretório"
    check '\b(os\.system|os\.popen|subprocess\.[a-z_]+|execsync|spawnsync|exec)\([^)]*\brm[[:space:]]+-' "rm chamado de dentro do payload do interpretador"
fi

check 'find[[:space:]].*-delete\b' "find -delete - remove arquivos em lote sem confirmação"
check 'find[[:space:]].*-exec[[:space:]]+rm' "find -exec rm - remove arquivos em lote via exec"
check 'chmod[[:space:]]+(-r[[:space:]]+)?777\b' "chmod 777 - permissões totais, risco de segurança"
check 'chmod[[:space:]]+(-r[[:space:]]+)?a\+rwx' "chmod a+rwx - permissões totais, risco de segurança"
check '\bsudo[[:space:]]+rm\b' "sudo rm - escala privilégios para destruir dados"
if acha '\bsudo\b' && acha '\bsudo\b.*-[a-z]*r[a-z]*f'; then
    block "sudo com -rf - escala privilégios + destruição recursiva"
fi
check '\bmkfs(\.[a-z0-9]+)?\b' "mkfs - formata filesystem"
check '\bdd[[:space:]].*if=' "dd - escrita em baixo nível no disco"
# shred so vale em POSICAO DE COMANDO. A regra antiga (palavra solta) barrava a palavra
# citada em grep, heredoc ou mensagem de commit encadeada. Posicao de comando: inicio de
# linha, depois de ; | & ( { ` $( ou then/do/else/!, depois de -exec, dentro de sh -c "...",
# e atras de wrapper (xargs, sudo, env, command, builtin, exec, nohup, time, nice, timeout...)
# com opcoes e VAR=valor no meio. Aceita caminho (/usr/bin/shred) e aspas no comando.
# Sobra falso positivo se o separador estiver dentro de aspas ("a; shred"): o erro e para
# o lado seguro. O que apaga de verdade continua barrado.
shred_em_comando() {
    printf '%s' "$ANALISADO_LOWER" | python3 -c "$POSICAO_PY"'
sys.exit(0 if em_comando("shred") else 1)
' 2>/dev/null
}
if shred_em_comando; then
    block "shred - sobrescreve e apaga arquivos de forma irreversível"
fi
check 'history[[:space:]]+-c\b' "history -c - limpa histórico de comandos"

# --- DOCKER DESTRUTIVO ---
check 'docker[[:space:]]+system[[:space:]]+prune' "docker system prune - remove containers/imagens/volumes em massa"
check 'docker[[:space:]]+volume[[:space:]]+prune' "docker volume prune - remove volumes em massa"
check 'docker[[:space:]]+network[[:space:]]+prune' "docker network prune - remove networks em massa"
check 'docker[[:space:]]+container[[:space:]]+prune' "docker container prune - remove containers parados em massa"
check 'docker[[:space:]]+image[[:space:]]+prune' "docker image prune - remove imagens não utilizadas em massa"
check 'docker[[:space:]]+rm[[:space:]]+-f' "docker rm -f - força remoção de container"
check 'docker[[:space:]]+rmi[[:space:]]' "docker rmi - remove imagem"
check 'docker[[:space:]]+volume[[:space:]]+rm' "docker volume rm - remove volume com dados"
check 'docker[[:space:]]+network[[:space:]]+rm' "docker network rm - remove network"

# --- KUBERNETES DESTRUTIVO ---
check 'kubectl[[:space:]]+delete' "kubectl delete - deleta recursos de infraestrutura"
check 'kubectl[[:space:]]+.*--all\b' "kubectl --all - afeta todos os recursos"
check 'kubectl[[:space:]]+.*--force\b' "kubectl --force - força operação destrutiva"

# --- SQL E ORM DESTRUTIVO ---
# O banco de desenvolvimento pode ter dado real e ser compartilhado com o time, e o
# hook nao tem como saber se e o caso. Nenhuma
# remocao de dado ou de estrutura passa por aqui, com WHERE ou sem, em teste ou fora
# dele. Em Oracle, DDL ainda faz COMMIT implicito: um TRUNCATE dentro de uma
# transacao comita tudo que veio antes e o rollback vira no-op.
# Quando a acao for legitima, ela e do humano, rodando a mao. Nao ha escape aqui.
check '\bdrop[[:space:]]+(table|database|schema|view|index|sequence|trigger|synonym|procedure|function|package|materialized[[:space:]]+view)\b' "DROP - remove estrutura do banco"
check '\btruncate[[:space:]]+(table[[:space:]]+)?[a-z_]' "TRUNCATE - remove todos os dados da tabela"
check '\bdelete[[:space:]]+from\b' "DELETE FROM - remove registro. Com WHERE ou sem, não se roda por aqui"
check '\balter[[:space:]]+table\b.*\bdrop\b' "ALTER TABLE ... DROP - remove coluna ou constraint"
# Nome da tabela e qualquer token sem espaco: so letra e _ deixava passar tb_mod1_x,
# schema.tabela e "TABELA", que e o nome real nos bancos dos projetos.
check '\brename[[:space:]]+(table[[:space:]]+)?[^[:space:]]+[[:space:]]+to\b' "RENAME - altera estrutura do banco"
check '\balter[[:space:]]+(table|index|view|sequence)\b.*\brename\b' "ALTER ... RENAME - renomeia tabela, coluna ou constraint"

# Mesmas acoes pela camada do ORM, que o regex de SQL nao alcanca.
check '->[[:space:]]*(force)?delete\(' "->delete() / ->forceDelete() - remove registro pelo ORM"
check '->[[:space:]]*truncate\(' "->truncate() - esvazia a tabela pelo ORM"
check '\bschema::[[:space:]]*drop[a-z]*\b' "Schema::drop* - remove estrutura pelo ORM (drop, dropIfExists, dropColumns, dropAllTables...)"
check '\bdb::[[:space:]]*unprepared\(' "DB::unprepared - executa SQL cru sem bind, caminho comum de DDL"

# --- LARAVEL/PHP DESTRUTIVO ---
# make() de factory grava os pais declarados como X::factory(): em 29/09/2026 um tinker "sem
# persistir" deixou registros falsos na base. Factory so em teste. Duas condicoes em separado
# porque o tinker por heredoc poe o codigo em outra linha.
if acha 'artisan[[:space:]]+tinker' \
    && acha '::[[:space:]]*factory[[:space:]]*\('; then
    block "factory em tinker - make() e create() gravam na base de verdade; factory só em teste"
fi
# Mudar schema e semear dado sao acoes do humano, pelo mesmo motivo do bloco acima, salvo a
# calibracao BANCO_NASCE_DE_MIGRATION do conf (base greenfield, sem dado real). A regra de
# schema do projeto (quem altera e por qual caminho) mora em spec/regras.md.
# O regex nao casa migrate:status (whitelisted acima) por exigir fim de palavra apos "migrate".
if [ "${BANCO_NASCE_DE_MIGRATION:-0}" != "1" ]; then
    check 'php[[:space:]]+artisan[[:space:]]+migrate([[:space:]]|$)' "php artisan migrate - altera o schema do banco; quem roda é o humano, ver a regra de schema em spec/regras.md${AVISO_CONF:+ $AVISO_CONF}"
    check 'php[[:space:]]+artisan[[:space:]]+db:seed' "db:seed - grava dado no banco; quem roda é o humano, ver spec/regras.md${AVISO_CONF:+ $AVISO_CONF}"
fi
check 'php[[:space:]]+artisan[[:space:]]+migrate:rollback' "migrate:rollback - reverte migrations (pode perder dados)"
check 'php[[:space:]]+artisan[[:space:]]+migrate:reset' "migrate:reset - reverte todas as migrations"
check 'php[[:space:]]+artisan[[:space:]]+migrate:fresh' "migrate:fresh - recria banco (DROP ALL TABLES)"
check 'php[[:space:]]+artisan[[:space:]]+db:wipe' "db:wipe - limpa banco de dados"

# --- EXECUCAO DE CODIGO ARBITRARIO ---
check '\b(curl|wget)\b.*\|.*\b(ba)?sh\b' "pipe para shell - executa código arbitrário baixado"
# O mesmo codigo baixado entregue ao shell sem pipe: processo de substituicao (bash <(curl ...), source <(...),
# . <(...), bash < <(...)), here-string, e a saida do curl como argumento de sh -c / bash -c / eval, entre aspas
# ou nao, com $( ) ou crase, ou como o proprio comando ($(curl ...)). Posicao de comando, como o rm: guardar a
# saida numa variavel, imprimi-la, compara-la (diff <(curl a) <(curl b)) ou passa-la a quem nao e shell passa.
# A regra do pipe acima segue como esta (decisao do dono, QF-002): o grep de curl|wget num .sh segue barrado.
curl_entregue_ao_shell() {
    printf '%s' "$ANALISADO_LOWER" | python3 -c "$POSICAO_PY"'
baixa = nome("(?:curl|wget)")
shell = nome(r"(?:(?:ba|z|da|k)?sh|source|\.)")
subst = r"(?:\$\(|`)\s*" + embrulho + baixa
padroes = [
    # bash <(curl ...), . <(wget ...), bash -s < <(curl ...)
    sep + r"\s*" + embrulho + shell + r"\s+(?:-\S+\s+)*(?:<\s*)?<\(\s*" + embrulho + baixa,
    # bash <<< "$(curl ...)"
    sep + r"\s*" + embrulho + shell + r"\s+(?:-\S+\s+)*<<<\s*[\"\x27]?" + subst,
    # sh -c "$(curl ...)", eval "$(curl ...)", eval `curl ...`
    sep + r"\s*" + embrulho + r"(?:" + shell + r"\s+(?:-\S+\s+)*-[a-z]*c|" + nome("eval") + r")\s+[\"\x27]?" + subst,
    # $(curl ...) como comando
    r"(?:^|[\n;|&({]|(?<!\S)!|\b(?:then|do|else|elif|if|while|until)\s)\s*" + subst,
]
sys.exit(0 if any(re.search(p, texto) for p in padroes) else 1)
' 2>/dev/null
}
if curl_entregue_ao_shell; then
    block "curl/wget entregue ao shell por substituição - executa código arbitrário baixado"
fi

# ============================================
# 3. COMANDOS NAO RECONHECIDOS -> permitir com log
# ============================================
log_action "NAO_RECONHECIDO" "comando não classificado explicitamente"
exit "$ALLOWED_EXIT_CODE"
