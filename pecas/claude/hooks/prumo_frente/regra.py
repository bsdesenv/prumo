#!/usr/bin/env python3
"""Miolo da trava-frente: a regra que o lançador trava-frente.py roda a cada escrita (D6a, D4, D8).

Entrada: o JSON do PreToolUse no stdin. Saída: 0 passa; 2 barra, com o motivo no stderr. Falha por
dentro (entrada que não se lê, script que não roda, erro nosso) também sai 2: trava que libera quando
falha parece cobertura. Nunca imprime no stdout.

Duas regras:

1. As ferramentas de arquivo (Edit, Write, MultiEdit, NotebookEdit no Claude Code; edit, write e
   apply_patch no OpenCode) não escrevem arquivo de outra frente aberta, com ou sem `agent_type`. O dono
   do arquivo vem de `verificar-plano.sh --donos` (uma chamada por pasta de planos, e não um
   `frentes.sh dono` por escrita), que já deixa de fora o plano inválido e o que espera. O plano
   repartido com erro fica, com uma quinta coluna, `erro`, e a leitura só usa as quatro primeiras. A
   frente da sessão vem de `frentes.sh frente`, a leitura única do registro (item 3 de
   ## Contratos): a frente, ou a frente perdida e com quem ela está. A decisão de cada arquivo com dono é
   `decisao_do_arquivo`, na ordem do C5 do plano 311226-nenhuma-frente-solta. Com frente gravada, barra
   "de outra frente" se ela não é dona, e "duas frentes" se outra frente do mesmo plano também tem o
   arquivo. Sem frente gravada, barra "frente perdida" (com qualquer número de frentes abertas) e, com duas
   ou mais frentes abertas, "sem frente gravada". Arquivo compartilhado e arquivo sem dono passam. Com um
   dev só, nada barra.

2. O Bash só é lido quando há `agent_type` (subagente, só no Claude Code), e não para achar arquivo:
   barra a execução de `frentes.sh frente <plano>`, `frentes.sh assumir`, `assumir.sh` e `registro.sh`,
   e o atalho `./prumo frentes ...` como o `frentes.sh ...` (a frente é da sessão do dev, D4), a
   escrita do registro pelo caminho de `prumo-frente` (AC-931) e, com duas ou mais frentes
   abertas, o que contorna o commit: `--no-verify` (e as abreviações que o
   git aceita, `--no-veri`, `--no-verif`, também no valor de `-c alias.*`), `-n` em flag curta junta
   de `git commit`, `-c core.hooksPath=` (sem distinguir caixa), as variáveis GIT_CONFIG_*, `git config`
   de hookspath, `commit-tree` e `update-ref` (AC-924). É melhor esforço: a garantia é a faixa (D13).
   Só se barra a execução em posição de comando; o texto que o programa só mostra ou procura, como
   num `grep`, passa. O comando é lido pelo leitor da guarda (guarda/usos.py), que já abre o `sh -c`,
   o `eval`, o `$(...)` e o heredoc de shell; a palavra com espaço entregue a programa que não é de
   texto é relida como comando, e o comando que ele não lê passa.

Todo git roda com `git -C <raiz>`; a raiz é CLAUDE_PROJECT_DIR, ou o `cwd` do evento.
"""

import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # a trava não deixa guarda/__pycache__ no projeto do usuário


FERRAMENTAS_DE_ARQUIVO = ("Edit", "Write", "MultiEdit", "NotebookEdit", "edit", "write", "apply_patch")
PASTAS_DE_PLANO = ("docs/plans", "spec/features")
LUGARES_DOS_SCRIPTS = ("spec/_fontes", "pecas/scripts")  # projeto instalado, e o kit
TEMPO = 60

MSG_DA_FRENTE = ("{arq} é da frente {x} (plano {p}, {t}). Não edite: registre em ## Comunicados → {x},"
                 " no seu arquivo vivo.")
MSG_SEM_FRENTE = ("{arq} tem dono (frente {x}, plano {p}, {t}) e não há frente gravada."
                  " Grave a sua: frentes.sh frente <plano> [<n>].")
MSG_DUAS_FRENTES = ("{arq} está em duas frentes do plano {p}: {minha} ({t}) e {outra} ({u})."
                    " Não edite: acerte o plano, que cada arquivo é de uma frente só.")
MSG_FRENTE_PERDIDA = ("{arq} é da frente {x} (plano {p}, {t}), que agora está com {nome}."
                      " Não edite: confirme com quem conduz esta sessão.")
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
    return subprocess.run(["sh", *args], cwd=raiz, capture_output=True, encoding="utf-8", errors="replace",
                          timeout=TEMPO)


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
        for linha in p.stdout.split("\n"):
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
    """(frente, perdida, com) de `frentes.sh frente`, sem argumento. Saída 0: a frente que vale (`frente:`),
    e perdida e com vazios. Saída 1: sem frente gravada; com o registro de ex-dono, `perdida:` e `com:` dizem
    a frente que ele perdeu e com quem ela está. Os três são None quando não há o que dizer."""
    scripts = pasta_dos_scripts(raiz)
    if scripts is None or not os.path.isfile(os.path.join(scripts, "frentes.sh")):
        return None, None, None
    p = rodar_sh(raiz, os.path.join(scripts, "frentes.sh"), "frente")
    if p.returncode not in (0, 1):
        raise Falha(f"o frentes.sh frente saiu com {p.returncode}")
    lidas = {}
    for linha in p.stdout.split("\n"):
        for chave in ("frente", "perdida", "com"):
            if linha.startswith(chave + ":"):
                lidas[chave] = linha[len(chave) + 1:].strip() or None
    if p.returncode == 0:
        return lidas.get("frente"), None, None
    perdida, com = lidas.get("perdida"), lidas.get("com")
    if not (perdida and com):
        return None, None, None
    return None, perdida, com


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

def decisao_do_arquivo(rel, achadas, atual, perdida, com, abertas):
    """A decisão do C5 para um arquivo que tem dono: (frase, frente dona), ou None, que passa.

    `achadas`: as linhas donas do arquivo, (plano, tarefa, frente). `atual`: a frente da sessão. `perdida`
    e `com`: a frente que o registro de ex-dono perdeu e com quem está (None fora dele). `abertas`: quantas
    frentes estão abertas. Na ordem: 1, a frente da sessão é dona e outra linha é de outra frente do mesmo
    plano: barra "duas frentes", com a outra como dona; 2, a sessão tem frente e não é dona: barra "de outra
    frente"; 3, sem frente gravada e a frente perdida é dona: barra "frente perdida"; 4, sem frente gravada
    e duas ou mais frentes abertas: barra "sem frente gravada"; 5, o resto passa. Compartilhado e sem dono
    passam.
    """
    if not achadas or any(plano == "compartilhado" for plano, _, _ in achadas):
        return None
    if atual is not None:
        minha = next((a for a in achadas if a[2] == atual), None)
        if minha is None:
            plano, tarefa, frente = achadas[0]
            return MSG_DA_FRENTE.format(arq=rel, x=frente, p=plano, t=tarefa), frente
        outra = next((a for a in achadas if a[2] != atual and a[0] == minha[0]), None)
        if outra is None:
            return None
        texto = MSG_DUAS_FRENTES.format(arq=rel, p=minha[0], minha=atual, t=minha[1], outra=outra[2], u=outra[1])
        return texto, outra[2]
    dela = next((a for a in achadas if perdida and a[2] == perdida), None)
    if dela is not None:
        plano, tarefa, frente = dela
        return MSG_FRENTE_PERDIDA.format(arq=rel, x=frente, p=plano, t=tarefa, nome=com), frente
    if abertas >= 2:
        plano, tarefa, frente = achadas[0]
        return MSG_SEM_FRENTE.format(arq=rel, x=frente, p=plano, t=tarefa), frente
    return None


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
    abertas = len(frentes_abertas(linhas))
    atual = perdida = com = None
    lida = False
    motivos = []
    for rel in rels:
        achadas = donos_do_arquivo(linhas, rel)
        if not lida and achadas and not any(plano == "compartilhado" for plano, _, _ in achadas):
            atual, perdida, com = frente_da_sessao(raiz)
            lida = True
        decidido = decisao_do_arquivo(rel, achadas, atual, perdida, com, abertas)
        if decidido is None:
            continue
        texto, dona = decidido
        caso = caso_aberto(raiz, rel, dona)
        motivos.append(texto + (f" mesmo caso: {caso}" if caso else ""))
    return motivos


def caminho_do_registro(raiz):
    codigo, saida = git(raiz, "rev-parse", "--git-path", "prumo-frente")
    if codigo != 0 or not saida:
        return None
    return saida if os.path.isabs(saida) else os.path.join(raiz, saida)


# ---------------------------------------------------------------------------
# Regra 2: o Bash do subagente, lido pelo leitor da guarda
# ---------------------------------------------------------------------------

CONCHAS = {"sh", "bash", "dash", "zsh", "ksh"}
INTERPRETES = {"python", "python3", "node", "perl", "ruby"}
ESCRITORES = {"tee", "cp", "mv", "dd", "install", "ln", "truncate", "touch", "rm"} | INTERPRETES
SCRIPTS_DA_FRENTE = {"assumir.sh", "registro.sh", "frentes.sh"}
# O git aceita a abreviação única da opção longa: --no-veri e --no-verif valem --no-verify (--no-ver é
# ambígua com --no-verbose, e o git recusa)
NO_VERIFY = re.compile(r"^--no-veri(?:fy?)?$")
ENV_DO_GIT = re.compile(r"^GIT_CONFIG_(COUNT|KEY_\w*|VALUE_\w*|PARAMETERS)=")
MENCAO_AO_REGISTRO = re.compile(r"prumo-frente(?![\w-]|\.md)")


def leitor_da_guarda():
    """O `visiveis` da guarda, importado só quando há comando a ler. Sem a pasta, a chamada barra."""
    hooks = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(hooks, "guarda"))
    try:
        import dados
        from usos import visiveis
    except ImportError as erro:
        sys.stderr.write(f"trava-frente: a pasta guarda não está instalada em .claude/hooks ({erro})"
                         " e a chamada fica barrada; rode npx @bsdesenv/prumo instalar.\n")
        sys.exit(2)
    programas = dados.carregar()[0]
    return lambda texto, pasta: visiveis(texto, pasta, programas)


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


def corda_so_conferida(argv):
    """O texto do `-c` de um `sh -n`, que só confere a sintaxe e não roda nada; senão, None."""
    curtas, i = "", 1
    while i < len(argv) and argv[i].startswith(("-", "+")):
        if argv[i] in ("-o", "+o"):
            i += 1
        elif not argv[i].startswith("--"):
            curtas += argv[i][1:]
        i += 1
    return argv[i] if "n" in curtas and "c" in curtas and i < len(argv) else None


def comandos_do_bash(comando, raiz):
    """Os Uso que rodam: sem o que não se leu como comando e sem o que um `sh -n -c` só confere."""
    visiveis = leitor_da_guarda()
    saida, conferidos = [], []
    for uso in visiveis(comando, raiz):
        if conferidos and uso.palavras == conferidos[0]:  # o leitor abre o `-c` logo depois do shell que o leva
            del conferidos[0]
        elif uso.lido:
            saida.append(uso)
            corda = corda_so_conferida(uso.palavras[uso.inicio:]) if uso.programa in CONCHAS else None
            if corda is not None:
                conferidos = [u.palavras for u in visiveis(corda, raiz)]
    return saida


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
        if NO_VERIFY.match(a):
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
        if k.lower().startswith("alias.") and any(NO_VERIFY.match(p) for p in k.split("=", 1)[-1].split()):
            return "--no-verify"  # git -c alias.ci="commit --no-verify" ci
    sub = argv[i] if i < n else ""
    resto = argv[i + 1:]
    if sub in ("commit-tree", "update-ref"):
        return "git " + sub
    if any(NO_VERIFY.match(a) for a in resto):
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


def pelo_atalho(script, resto):
    """`./prumo frentes ...`, o atalho do kit, vale como `frentes.sh ...` com o resto dos argumentos."""
    if os.path.basename(script) == "prumo" and resto[:1] == ["frentes"]:
        return "frentes.sh", resto[1:]
    return script, resto


def achado_do_comando(nome, argv):
    """(tipo, motivo) do comando que grava a frente ou contorna o commit, ou None. O tipo `sessao` vale
    sempre; o `duas`, só com duas ou mais frentes abertas."""
    if nome == "git":
        desvio = desvio_do_git(argv)
        return ("duas", MSG_CONTORNO.format(o=desvio)) if desvio else None
    if nome in CONCHAS:
        script, resto = script_do_sh(argv)
    elif nome in ("source", "."):
        script, resto = (argv[1] if len(argv) > 1 else None), argv[2:]
    else:
        script, resto = nome, argv[1:]
    if script is None:
        return None
    script, resto = pelo_atalho(script, resto)
    if os.path.basename(script) not in SCRIPTS_DA_FRENTE:
        return None
    motivo = execucao_de_script(os.path.basename(script), resto)
    return ("sessao", MSG_SESSAO.format(o=motivo)) if motivo else None


def muda_a_config_do_git(uso):
    """O comando põe GIT_CONFIG_* no ambiente, na frente dele ou por `export` e afins?"""
    postas = list(uso.atribuicoes)
    if uso.programa in ("export", "declare", "typeset", "readonly"):
        postas += uso.palavras[uso.inicio + 1:]
    return any(ENV_DO_GIT.match(a) for a in postas)


def cita_o_registro(uso):
    """O caminho do registro aparece no comando, ou no código que um interpretador recebe?"""
    textos = uso.palavras + uso.escreve + uso.le + list(uso.atribuicoes)
    if uso.programa in INTERPRETES:
        textos += uso.escritos  # o que um shell recebe o leitor já abriu como comando
    return any(MENCAO_AO_REGISTRO.search(t) for t in textos)


def pode_escrever(uso):
    """O comando escreve arquivo: por redireção, ou por ser um dos programas que gravam?"""
    if uso.programa in ESCRITORES or any(a != "/dev/null" for a in uso.escreve):
        return True
    return uso.programa == "sed" and any(a.startswith("-i") for a in uso.palavras[uso.inicio + 1:])


def achados_do_bash(usos):
    """Os achados dos comandos: lista de (tipo, motivo), como em achado_do_comando."""
    achados = []
    for uso in usos:
        if muda_a_config_do_git(uso):
            achados.append(("duas", MSG_CONTORNO.format(o="GIT_CONFIG_*")))
        argv = uso.palavras[uso.inicio:]
        achado = achado_do_comando(uso.programa, argv) if argv else None
        if achado:
            achados.append(achado)
    if any(cita_o_registro(u) for u in usos) and any(pode_escrever(u) for u in usos):
        achados.append(("sessao", MSG_REGISTRO.format(r="prumo-frente")))
    return achados


def barrar_bash(raiz, entrada):
    comando = entrada.get("command")
    if not isinstance(comando, str):
        return []
    achados = achados_do_bash(comandos_do_bash(comando, raiz))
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
