#!/usr/bin/env python3
"""Miolo da trava-frente: a regra que o lançador trava-frente.py roda a cada escrita (D6a, D4, D8).

Entrada: o JSON do PreToolUse no stdin. Saída: 0 passa; 2 barra, com o motivo no stderr. Falha por
dentro (entrada que não se lê, script que não roda, erro nosso) também sai 2: trava que libera quando
falha parece cobertura. Nunca imprime no stdout.

Duas regras:

1. As ferramentas de arquivo (Edit, Write, MultiEdit, NotebookEdit no Claude Code; edit, write e
   apply_patch no OpenCode) não escrevem arquivo de outra frente aberta, com ou sem `agent_type`. O dono
   do arquivo vem de `verificar-plano.sh --donos` (uma chamada por pasta de planos, e não um
   `frentes.sh dono` por escrita), que já deixa de fora o plano inválido e o que espera; a frente da
   sessão vem de `frentes.sh frente`, a leitura única do registro (item 3 de ## Contratos). Arquivo
   compartilhado e arquivo sem dono passam. Sem frente gravada, só barra quando há duas ou mais frentes
   abertas. Com um dev só, nada barra.

2. O Bash só é lido quando há `agent_type` (subagente, só no Claude Code), e não para achar arquivo:
   barra a execução de `frentes.sh frente <plano>`, `frentes.sh assumir`, `assumir.sh` e `registro.sh`
   (a frente é da sessão do dev, D4), a escrita do registro pelo caminho de `prumo-frente` (AC-931) e,
   com duas ou mais frentes abertas, o que contorna o commit: `--no-verify`, `-n` em flag curta junta
   de `git commit`, `-c core.hooksPath=` (sem distinguir caixa), as variáveis GIT_CONFIG_*, `git config`
   de hookspath, `commit-tree` e `update-ref` (AC-924). É melhor esforço: a garantia é a faixa (D13).
   Só se barra a execução em posição de comando (também por `sh -c`, `eval` e heredoc de shell); o
   texto citado, como num `grep`, passa.

Todo git roda com `git -C <raiz>`; a raiz é CLAUDE_PROJECT_DIR, ou o `cwd` do evento.
"""

import json
import os
import re
import subprocess
import sys

FERRAMENTAS_DE_ARQUIVO = ("Edit", "Write", "MultiEdit", "NotebookEdit", "edit", "write", "apply_patch")
PASTAS_DE_PLANO = ("docs/plans", "spec/features")
LUGARES_DOS_SCRIPTS = ("spec/_fontes", "pecas/scripts")  # projeto instalado, e o kit
TEMPO = 60

MSG_DA_FRENTE = ("{arq} é da frente {x} (plano {p}, {t}). Não edite: registre em ## Comunicados → {x},"
                 " no seu arquivo vivo.")
MSG_SEM_FRENTE = ("{arq} tem dono (frente {x}, plano {p}, {t}) e não há frente gravada."
                  " Grave a sua: frentes.sh frente <plano> [<n>].")
MSG_SESSAO = ("trava-frente: a frente da sessão é gravada pela sessão do dev, e {o} veio de um subagente."
              " Rode na sessão principal ({o}); o subagente não grava nem troca a frente.")
MSG_REGISTRO = ("trava-frente: o registro da frente ({r}) é da sessão do dev: o subagente não o escreve."
                " Quem grava é a sessão principal, por frentes.sh frente ou frentes.sh assumir.")
MSG_CONTORNO = ("trava-frente: com duas ou mais frentes abertas o subagente não contorna o commit ({o}):"
                " os hooks e a faixa conferem arquivo de outra frente. Faça o commit sem esse desvio.")


class Falha(Exception):
    """Falha da própria trava: vira saída 2 com o motivo."""


# ---------------------------------------------------------------------------
# A raiz, os caminhos e os scripts
# ---------------------------------------------------------------------------

def git(raiz, *args):
    p = subprocess.run(["git", "-C", raiz, *args], capture_output=True, text=True, timeout=TEMPO)
    return p.returncode, p.stdout.strip()


def raiz_do(evento):
    base = os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or os.getcwd()
    base = os.path.realpath(base)
    codigo, topo = git(base, "rev-parse", "--show-toplevel")
    return os.path.realpath(topo) if codigo == 0 and topo else base


def caminhos_da_escrita(entrada):
    """Os caminhos que a ferramenta de arquivo escreve, como vieram."""
    achados = []
    for chave in ("file_path", "notebook_path", "filePath"):
        valor = entrada.get(chave)
        if isinstance(valor, str) and valor:
            achados.append(valor)
    texto = entrada.get("patchText")
    if isinstance(texto, str):
        # O apply_patch traz cada arquivo que cria, edita, apaga ou renomeia (molde: safety-net.sh).
        achados += re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", texto, re.M)
    return achados


def relativo_a(raiz, caminho):
    """O caminho a partir da raiz, ou None quando está fora dela. Relativo resolve contra a raiz."""
    completo = caminho if os.path.isabs(caminho) else os.path.join(raiz, caminho)
    completo = os.path.realpath(completo)
    if completo == raiz or not completo.startswith(raiz + os.sep):
        return None
    return os.path.relpath(completo, raiz).replace(os.sep, "/")


def pasta_dos_scripts(raiz):
    for lugar in LUGARES_DOS_SCRIPTS:
        if os.path.isfile(os.path.join(raiz, lugar, "verificar-plano.sh")):
            return os.path.join(raiz, lugar)
    return None


def rodar_sh(raiz, *args):
    return subprocess.run(["sh", *args], cwd=raiz, capture_output=True, text=True, timeout=TEMPO)


# ---------------------------------------------------------------------------
# Os donos e a frente da sessão
# ---------------------------------------------------------------------------

def donos(raiz):
    """As linhas de `verificar-plano.sh --donos` das pastas de plano: (arquivo, plano, tarefa, frente)."""
    scripts = pasta_dos_scripts(raiz)
    if scripts is None:
        return []
    linhas = []
    for pasta in PASTAS_DE_PLANO:
        if not os.path.isdir(os.path.join(raiz, pasta)):
            continue
        p = rodar_sh(raiz, os.path.join(scripts, "verificar-plano.sh"), "--donos", os.path.join(raiz, pasta))
        if p.returncode != 0:
            raise Falha(f"o verificar-plano.sh --donos de {pasta} saiu com {p.returncode}")
        for linha in p.stdout.splitlines():
            c = linha.split("\t")
            if len(c) < 4:
                continue
            arquivo, plano, tarefa, frente = (x.strip() for x in c[:4])
            if plano != "compartilhado":
                # O validador já imprime a frente completa; só o número ou o "-" se completam.
                if re.fullmatch(r"[0-9]+", frente):
                    frente = f"{plano}.{frente}"
                elif frente in ("", "-"):
                    frente = plano
            linhas.append((arquivo[2:] if arquivo.startswith("./") else arquivo, plano, tarefa, frente))
    return linhas


def donos_do_arquivo(linhas, rel):
    """As linhas que são donas do arquivo: o arquivo exato, ou a pasta que o contém."""
    achadas = []
    for arquivo, plano, tarefa, frente in linhas:
        pasta = arquivo.rstrip("/")
        if rel == pasta or rel.startswith(pasta + "/"):
            achadas.append((plano, tarefa, frente))
    return achadas


def frente_da_sessao(raiz):
    """A frente que vale (frentes.sh frente, sem argumento), ou None quando não há frente gravada."""
    scripts = pasta_dos_scripts(raiz)
    if scripts is None or not os.path.isfile(os.path.join(scripts, "frentes.sh")):
        return None
    p = rodar_sh(raiz, os.path.join(scripts, "frentes.sh"), "frente")
    if p.returncode == 1:
        return None
    if p.returncode != 0:
        raise Falha(f"o frentes.sh frente saiu com {p.returncode}")
    for linha in p.stdout.splitlines():
        if linha.startswith("frente:"):
            return linha[len("frente:"):].strip() or None
    return None


def frentes_abertas(linhas):
    return {frente for _, plano, _, frente in linhas if plano != "compartilhado"}


def caso_aberto(raiz, rel, dono):
    """O id do caso aberto, endereçado ao dono (ou a `todas`), que já fala do arquivo; ou None."""
    entradas, mesmos, fechados = [], {}, set()
    for pasta in PASTAS_DE_PLANO:
        base = os.path.join(raiz, pasta)
        if not os.path.isdir(base):
            continue
        for nome in sorted(os.listdir(base)):
            if not nome.endswith(".md"):
                continue
            with open(os.path.join(base, nome), encoding="utf-8", errors="replace") as f:
                linhas = f.read().splitlines()
            cerca, secao = False, False
            for linha in linhas:
                if linha.startswith("```"):
                    cerca = not cerca
                    continue
                if cerca:
                    continue
                if re.match(r"^##? ", linha):
                    secao = bool(re.match(r"^## Comunicados\s*$", linha))
                    continue
                m = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", linha) if secao else None
                if not m:
                    continue
                cab, texto = m.group(1), m.group(2)
                if cab.startswith("C-") and " → " in cab:
                    id_, destino = cab.split(" → ", 1)
                    entradas.append((id_.strip(), destino.strip(), texto))
                elif cab.startswith("mesmo caso: "):
                    mesmos.setdefault(cab[len("mesmo caso: "):].split(" · ")[0].strip(), []).append(texto)
                elif cab.startswith("fechado: "):
                    fechados.add(cab[len("fechado: "):].split(" · ")[0].strip())
    for id_, destino, texto in entradas:
        if id_ in fechados or destino not in (dono, "todas"):
            continue
        if rel in texto or any(rel in t for t in mesmos.get(id_, [])):
            return id_
    return None


# ---------------------------------------------------------------------------
# Regra 1: a escrita por ferramenta de arquivo
# ---------------------------------------------------------------------------

def barrar_arquivos(raiz, evento, entrada):
    caminhos = caminhos_da_escrita(entrada)
    if evento.get("agent_type"):
        registro = caminho_do_registro(raiz)
        for c in caminhos:
            completo = c if os.path.isabs(c) else os.path.join(raiz, c)
            if registro and os.path.realpath(completo) == os.path.realpath(registro):
                return [MSG_REGISTRO.format(r="prumo-frente")]
    rels = []
    for c in caminhos:
        r = relativo_a(raiz, c)
        if r and r not in rels:
            rels.append(r)
    if not rels:
        return []
    linhas = donos(raiz)
    if not linhas:
        return []
    atual = None
    lida = False
    motivos = []
    for rel in rels:
        achadas = donos_do_arquivo(linhas, rel)
        if not achadas or any(plano == "compartilhado" for plano, _, _ in achadas):
            continue
        if not lida:
            atual, lida = frente_da_sessao(raiz), True
        if atual is not None:
            if any(frente == atual for _, _, frente in achadas):
                continue
            plano, tarefa, frente = achadas[0]
            texto = MSG_DA_FRENTE.format(arq=rel, x=frente, p=plano, t=tarefa)
        else:
            if len(frentes_abertas(linhas)) < 2:
                continue
            plano, tarefa, frente = achadas[0]
            texto = MSG_SEM_FRENTE.format(arq=rel, x=frente, p=plano, t=tarefa)
        caso = caso_aberto(raiz, rel, frente)
        motivos.append(texto + (f" mesmo caso: {caso}" if caso else ""))
    return motivos


def caminho_do_registro(raiz):
    codigo, saida = git(raiz, "rev-parse", "--git-path", "prumo-frente")
    if codigo != 0 or not saida:
        return None
    return saida if os.path.isabs(saida) else os.path.join(raiz, saida)


# ---------------------------------------------------------------------------
# Regra 2: o Bash do subagente. Um leitor de shell pequeno, só o que a regra precisa.
# ---------------------------------------------------------------------------

def fim_do_parentese(t, i):
    """O índice do `)` que fecha o `(` em t[i], olhando aspas e escapes; len(t) se não fecha."""
    nivel = 0
    n = len(t)
    while i < n:
        c = t[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            j = t.find("'", i + 1)
            i = n if j < 0 else j + 1
            continue
        if c == '"':
            i += 1
            while i < n and t[i] != '"':
                i += 2 if t[i] == "\\" else 1
            i += 1
            continue
        if c == "(":
            nivel += 1
        elif c == ")":
            nivel -= 1
            if nivel == 0:
                return i
        i += 1
    return n


def novo_comando():
    return {"tokens": [], "redireciona": False, "heredocs": []}


def varrer(texto, saida, nivel=0):
    """Quebra o texto em comandos simples (tokens, se redireciona para arquivo, corpos de heredoc).
    Substituição de comando, subshell e crase viram comandos também."""
    if nivel > 8:
        return
    t = texto
    n = len(t)
    i = 0
    cmd = novo_comando()
    palavra = None
    pendentes = []

    def soma(s):
        nonlocal palavra
        palavra = (palavra or "") + s

    def fecha_palavra():
        nonlocal palavra
        if palavra is not None:
            cmd["tokens"].append(palavra)
            palavra = None

    def fecha_comando():
        nonlocal cmd
        fecha_palavra()
        if cmd["tokens"] or cmd["redireciona"]:
            saida.append(cmd)
        cmd = novo_comando()

    while i < n:
        c = t[i]
        if c == "\\":
            if i + 1 < n and t[i + 1] == "\n":
                i += 2
                continue
            soma(t[i + 1] if i + 1 < n else "")
            i += 2
        elif c == "'":
            j = t.find("'", i + 1)
            j = n if j < 0 else j
            soma(t[i + 1:j])
            i = j + 1
        elif c == '"':
            i += 1
            soma("")
            while i < n and t[i] != '"':
                if t[i] == "\\" and i + 1 < n:
                    soma(t[i + 1] if t[i + 1] in '"\\$`' else t[i:i + 2])
                    i += 2
                elif t[i] == "$" and t[i + 1:i + 2] == "(":
                    fim = fim_do_parentese(t, i + 1)
                    varrer(t[i + 2:fim], saida, nivel + 1)
                    soma(t[i:fim + 1])
                    i = fim + 1
                elif t[i] == "`":
                    fim = t.find("`", i + 1)
                    fim = n if fim < 0 else fim
                    varrer(t[i + 1:fim], saida, nivel + 1)
                    soma(t[i:fim + 1])
                    i = fim + 1
                else:
                    soma(t[i])
                    i += 1
            i += 1
        elif c == "$" and t[i + 1:i + 2] == "(":
            fim = fim_do_parentese(t, i + 1)
            varrer(t[i + 2:fim], saida, nivel + 1)
            soma(t[i:fim + 1])
            i = fim + 1
        elif c == "`":
            fim = t.find("`", i + 1)
            fim = n if fim < 0 else fim
            varrer(t[i + 1:fim], saida, nivel + 1)
            soma(t[i:fim + 1])
            i = fim + 1
        elif c == "#" and palavra is None:
            fim = t.find("\n", i)
            i = n if fim < 0 else fim
        elif c == "\n":
            fecha_comando()
            i += 1
            for delim, tabs, dono in pendentes:
                corpo = []
                while i < n:
                    fim = t.find("\n", i)
                    linha = t[i:] if fim < 0 else t[i:fim]
                    i = n if fim < 0 else fim + 1
                    if (linha.lstrip("\t") if tabs else linha) == delim:
                        break
                    corpo.append(linha)
                dono["heredocs"].append("\n".join(corpo))
            pendentes = []
        elif c in ";|()" or (c == "&" and t[i - 1:i] != ">" and t[i + 1:i + 2] != ">"):
            fecha_comando()
            i += 1
        elif c in " \t":
            fecha_palavra()
            i += 1
        elif c == "<" and t[i + 1:i + 2] == "<" and t[i + 2:i + 3] != "<":
            j = i + 2
            tabs = t[j:j + 1] == "-"
            j += 1 if tabs else 0
            while j < n and t[j] in " \t":
                j += 1
            if j < n and t[j] in "'\"":
                fim = t.find(t[j], j + 1)
                fim = n if fim < 0 else fim
                delim, j = t[j + 1:fim], fim + 1
            else:
                k = j
                while k < n and t[k] not in " \t\n;&|()<>":
                    k += 1
                delim, j = t[j:k], k
            fecha_palavra()
            cmd["tokens"].append("<<")
            pendentes.append((delim, tabs, cmd))
            i = j
        elif c == ">":
            j = i + 1
            while j < n and t[j] in ">|&":
                j += 1
            k = j
            while k < n and t[k] in " \t":
                k += 1
            alvo = t[k:k + 9]
            if not (alvo.startswith("/dev/null") or t[i + 1:i + 2] == "&"):
                cmd["redireciona"] = True
            soma(t[i:j])
            i = j
        else:
            soma(c)
            i += 1
    fecha_comando()


RESERVADAS = {"{", "}", "!", "if", "then", "else", "elif", "fi", "do", "done", "while", "until", "for",
              "case", "esac", "time", "coproc"}
ENVOLTORIOS = {"env", "sudo", "command", "exec", "nohup", "nice", "builtin", "stdbuf", "setsid", "ionice",
               "xargs", "timeout"}
CONCHAS = {"sh", "bash", "dash", "zsh", "ksh"}
INTERPRETES = {"python", "python3", "node", "perl", "ruby"}
ESCRITORES = {"tee", "cp", "mv", "dd", "install", "ln", "truncate", "touch", "rm"} | INTERPRETES
SCRIPTS_DA_FRENTE = {"assumir.sh", "registro.sh", "frentes.sh"}
ATRIBUICAO = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
REDIRECAO = re.compile(r"^[0-9&]*(>>?|>\||<<?|<)")
SO_OPERADOR = re.compile(r"^[0-9&]*(>>?|>\||<)$")
ENV_DO_GIT = re.compile(r"^GIT_CONFIG_(COUNT|KEY_\w*|VALUE_\w*|PARAMETERS)=")
MENCAO_AO_REGISTRO = re.compile(r"prumo-frente(?![\w-]|\.md)")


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
                i += 1
            if enviado == "timeout" and i < n:
                i += 1  # a duração
        else:
            break
    return atribuicoes, tokens[i:]


def sem_redirecoes(argv):
    saida = []
    pular = False
    for a in argv:
        if pular:
            pular = False
        elif SO_OPERADOR.match(a):
            pular = True
        elif REDIRECAO.match(a):
            continue
        else:
            saida.append(a)
    return saida


def execucao_de_script(nome, args):
    """O motivo, ou None, de executar assumir.sh, registro.sh ou frentes.sh com estes argumentos."""
    if nome in ("assumir.sh", "registro.sh"):
        return nome
    sub = args[0] if args else ""
    if sub == "assumir":
        return "frentes.sh assumir"
    if sub == "frente":
        posicionais, i = [], 1
        while i < len(args):
            if args[i] == "--nome":
                i += 2
                continue
            if not args[i].startswith("-"):
                posicionais.append(args[i])
            i += 1
        if posicionais:
            return "frentes.sh frente " + posicionais[0]
    return None


def corda_do_sh_c(argv):
    """A string que `sh -c` roda, ou None. Com `-n` (só confere a sintaxe) não roda nada."""
    i = 1
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "+o"):
            i += 2
            continue
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            if "n" in a[1:]:
                return None
            if "c" in a[1:]:
                return argv[i + 1] if i + 1 < len(argv) else None
        elif not a.startswith("-"):
            return None
        i += 1
    return None


def script_do_sh(argv):
    """(script, argumentos dele) de `sh <script> ...`, ou (None, [])."""
    i = 1
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "+o"):
            i += 2
            continue
        if a.startswith("-") and len(a) > 1:
            if "n" in a[1:] and not a.startswith("--"):
                return None, []
            i += 1
            continue
        return a, argv[i + 1:]
    return None, []


def opcoes_do_commit(args):
    """Os desvios de hook do `git commit` e afins: --no-verify e -n dentro de flag curta junta."""
    com_valor = {"--message", "--file", "--reuse-message", "--reedit-message", "--fixup", "--squash",
                 "--author", "--date", "--template", "--cleanup", "--gpg-sign"}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            break
        if a == "--no-verify":
            return "--no-verify"
        if a.startswith("--"):
            if a in com_valor:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            for k, ch in enumerate(a[1:], 1):
                if ch == "n":
                    return "-n"
                if ch in "mFCct":
                    if k == len(a) - 1:
                        i += 1
                    break
        i += 1
    return None


def desvio_do_git(argv):
    """O desvio de hook que este `git ...` faz (melhor esforço), ou None."""
    i = 1
    n = len(argv)
    chaves = []
    while i < n and argv[i].startswith("-"):
        a = argv[i]
        if a == "-c" and i + 1 < n:
            chaves.append(argv[i + 1])
            i += 2
        elif a == "--config-env" and i + 1 < n:
            chaves.append(argv[i + 1])
            i += 2
        elif a.startswith("--config-env="):
            chaves.append(a[len("--config-env="):])
            i += 1
        elif a in ("-C", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix") and i + 1 < n:
            i += 2
        else:
            i += 1
    for k in chaves:
        if k.lower().startswith("core.hookspath"):
            return "-c core.hooksPath="
    sub = argv[i] if i < n else ""
    resto = argv[i + 1:]
    if sub in ("commit-tree", "update-ref"):
        return "git " + sub
    if "--no-verify" in resto:
        return "--no-verify"
    if sub == "commit":
        achado = opcoes_do_commit(resto)
        if achado:
            return achado
    if sub == "config":
        if any("hookspath" in a.lower() for a in resto):
            lendo = any(a in ("--get", "--get-all", "--get-regexp", "--list", "-l") for a in resto)
            posicionais, j = [], 0
            while j < len(resto):
                if resto[j] in ("-f", "--file", "--blob", "--type", "--default"):
                    j += 2
                    continue
                if not resto[j].startswith("-"):
                    posicionais.append(resto[j])
                j += 1
            escrevendo = len(posicionais) >= 2 or any(
                a in ("--unset", "--unset-all", "--add", "--replace-all") for a in resto)
            if escrevendo and not lendo:
                return "git config hookspath"
    return None


def achados_do_bash(texto, nivel=0):
    """Os achados do comando: lista de (tipo, motivo), tipo `sessao` (sempre) ou `duas` (só com duas
    ou mais frentes abertas)."""
    achados = []
    if nivel > 6 or not texto:
        return achados
    comandos = []
    varrer(texto, comandos)
    menciona_registro = False
    escreve = False
    for c in comandos:
        atribuicoes, argv = nucleo(c["tokens"])
        argv = sem_redirecoes(argv)
        if c["redireciona"]:
            escreve = True
        nome = base(argv[0]) if argv else ""
        # O corpo do heredoc de um interpretador é código, e de um shell são comandos.
        for corpo in c["heredocs"]:
            if nome in CONCHAS:
                achados += achados_do_bash(corpo, nivel + 1)
            elif nome in INTERPRETES and MENCAO_AO_REGISTRO.search(corpo):
                menciona_registro = True
        if any(MENCAO_AO_REGISTRO.search(tok) for tok in c["tokens"]):
            menciona_registro = True
        if nome in ESCRITORES or (nome == "sed" and any(a.startswith("-i") for a in argv[1:])):
            escreve = True
        if any(ENV_DO_GIT.match(a) for a in atribuicoes) or (
                nome in ("export", "declare", "typeset", "readonly") and any(ENV_DO_GIT.match(a) for a in argv[1:])):
            achados.append(("duas", MSG_CONTORNO.format(o="GIT_CONFIG_*")))
        if not argv:
            continue
        if nome in CONCHAS:
            corda = corda_do_sh_c(argv)
            if corda is not None:
                achados += achados_do_bash(corda, nivel + 1)
            script, resto = script_do_sh(argv)
            if script is not None and base(script) in SCRIPTS_DA_FRENTE:
                motivo = execucao_de_script(base(script), resto)
                if motivo:
                    achados.append(("sessao", MSG_SESSAO.format(o=motivo)))
        elif nome == "eval":
            achados += achados_do_bash(" ".join(argv[1:]), nivel + 1)
        elif nome in ("source", ".") and len(argv) > 1 and base(argv[1]) in SCRIPTS_DA_FRENTE:
            motivo = execucao_de_script(base(argv[1]), argv[2:])
            if motivo:
                achados.append(("sessao", MSG_SESSAO.format(o=motivo)))
        elif nome in SCRIPTS_DA_FRENTE:
            motivo = execucao_de_script(nome, argv[1:])
            if motivo:
                achados.append(("sessao", MSG_SESSAO.format(o=motivo)))
        elif nome == "git":
            desvio = desvio_do_git(argv)
            if desvio:
                achados.append(("duas", MSG_CONTORNO.format(o=desvio)))
    if menciona_registro and escreve:
        achados.append(("sessao", MSG_REGISTRO.format(r="prumo-frente")))
    return achados


def barrar_bash(raiz, entrada):
    comando = entrada.get("command")
    if not isinstance(comando, str):
        return []
    achados = achados_do_bash(comando)
    motivos = [m for tipo, m in achados if tipo == "sessao"]
    pendentes = [m for tipo, m in achados if tipo == "duas"]
    if pendentes and len(frentes_abertas(donos(raiz))) >= 2:
        motivos += pendentes
    return motivos


# ---------------------------------------------------------------------------

def main():
    evento = json.load(sys.stdin)
    if not isinstance(evento, dict):
        raise Falha("a entrada não é um objeto JSON")
    ferramenta = evento.get("tool_name")
    entrada = evento.get("tool_input") or {}
    if not isinstance(entrada, dict):
        raise Falha("tool_input não é um objeto JSON")
    motivos = []
    if ferramenta in FERRAMENTAS_DE_ARQUIVO:
        motivos = barrar_arquivos(raiz_do(evento), evento, entrada)
    elif ferramenta == "Bash" and evento.get("agent_type"):
        motivos = barrar_bash(raiz_do(evento), entrada)
    if motivos:
        sys.stderr.write("\n".join(dict.fromkeys(motivos)) + "\n")
        return 2
    return 0


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-frente: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correção ao prumo.\n")
    codigo = 2
sys.exit(codigo)
