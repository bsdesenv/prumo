"""Numa cópia do prumo, barra o que pula ou troca a trava dos termos: o que vai ao GitHub passa pelos ganchos do kit.

A cópia é o repositório com manutencao/verificar-generico.sh na raiz, ou com o remote.origin.url de bsdesenv/prumo. Nela não
passam o commit, o push, o merge e o pull sem os ganchos, com --no-verify ou com a config trocada; a gravação da chave
prumo.termos; o PRUMO_SO_PADROES; o gh api que escreve conteúdo; e, nas ferramentas de escrita, a lista de termos e a config
global do git.

- do_comando(lidos, pasta): o Motivo, ou None. `lidos` vem do usos.visiveis, e `pasta` é a da sessão.
- da_escrita(ferramenta, entrada, pasta): (alvo, Motivo), ou None.

O git só roda quando o comando tem o que conferir.
"""
import os
import re
from functools import lru_cache

import disco
from destrutivo import Motivo

CHAVE = "prumo.termos"
LINHA = ("--config-env", "--git-dir", "--work-tree")          # opções do git que trocam a config ou o repositório
DO_COMMIT = ("-m -F -c -C -t --message --file --author --date --reuse-message --reedit-message --template --fixup "
             "--squash --cleanup --trailer --pathspec-from-file").split()
DO_PUSH = "-o --push-option --repo --receive-pack --exec".split()
DO_MERGE = DO_PUSH + ("-m -F -s -X -j --message --file --strategy --strategy-option --cleanup --into-name --gpg-sign "
                      "--depth --deepen --shallow-since --shallow-exclude --jobs --upload-pack --server-option "
                      "--negotiation-tip --refmap --verbosity").split()
# por subcomando que passa pelos ganchos: as opções que levam valor, e as letras que só o levam grudado
GANCHOS = {"commit": (DO_COMMIT, "Su"), "push": (DO_PUSH, ""), "merge": (DO_MERGE, "S"), "pull": (DO_MERGE, "S")}
GRAVA = {"--add", "--replace-all", "--unset", "--unset-all", "--rename-section", "--remove-section", "--edit", "-e"}
DO_GH = ("-X -F -f -H -q -t -p --method --field --raw-field --header --input --jq --template --hostname --preview "
         "--cache").split()
CAMPOS = {"-f", "-F", "--raw-field", "--field", "--input"}     # com um deles, e sem método dito, o gh api escreve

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


def caminho(base, p):
    """O caminho a partir da base, ou None quando não se sabe a base e ele depende dela."""
    p = os.path.expanduser(p)
    return os.path.normpath(os.path.join(base or os.sep, p)) if base or os.path.isabs(p) else None


@lru_cache(maxsize=None)
def copia_do_kit(pasta):
    topo = disco.git(pasta, "rev-parse", "--show-toplevel")
    if topo and os.path.isfile(os.path.join(topo, "manutencao", "verificar-generico.sh")):
        return True
    url = disco.git(pasta, "config", "--get", "remote.origin.url") or ""
    return re.search(r"[:/]bsdesenv/prumo(\.git)?/?$", url, re.I) is not None


def opcoes(args, com_valor, coladas=""):
    """(os pares (opção, valor) e as palavras soltas) até o `--`. O grupo curto dá um par por letra: a que está em
    `com_valor` leva o resto do grupo ou a palavra seguinte, e a que está em `coladas` leva só o resto do grupo."""
    pares, soltas, i = [], [], 0
    while i < len(args):
        a, i = args[i], i + 1
        if a == "--":
            return pares, soltas + args[i:]
        if a.startswith("--"):
            nome, igual, valor = a.partition("=")
            if not igual and nome in com_valor:
                valor, i = "".join(args[i:i + 1]), i + 1
            pares.append((nome, valor))
        elif a.startswith("-") and len(a) > 1:
            for k, letra in enumerate(a[1:], 2):
                opcao, valor = "-" + letra, ""
                if opcao in com_valor:
                    valor = a[k:]
                    if not valor:
                        valor, i = "".join(args[i:i + 1]), i + 1
                pares.append((opcao, valor))
                if opcao in com_valor or letra in coladas:
                    break
        else:
            soltas.append(a)
    return pares, soltas


def onde(uso):
    """A pasta em que o comando roda: a dos `cd` de antes e a do `env -C`. None: só o shell sabe."""
    pasta, frente = uso.pasta, uso.palavras[:uso.inicio]
    env = next((i for i, p in enumerate(frente) if os.path.basename(p) == "env"), len(frente))
    for opcao, valor in zip(frente[env:], frente[env + 1:]):
        if opcao == "-C":
            pasta = caminho(pasta, valor)
    return pasta


def _git_de(args, pasta):
    """(subcomando, pasta depois do -C, config trocada na linha, argumentos do subcomando)."""
    trocada, i = False, 0
    while i < len(args) and args[i].startswith("-"):
        a, i = args[i], i + 1
        nome, igual, _ = a.partition("=")
        if a[:2] in ("-C", "-c"):
            valor = a[2:]
            if not valor:
                valor, i = "".join(args[i:i + 1]), i + 1
            if a[1] == "C":
                pasta = caminho(pasta, valor)
            else:
                trocada = True
        elif nome in LINHA or nome in ("--namespace", "--super-prefix"):
            trocada = trocada or nome in LINHA
            i += not igual
    return "".join(args[i:i + 1]), pasta, trocada, args[i + 1:]


def gits(lidos):
    """Um _git_de por git dos comandos. No que não se leu como comando, cada palavra `git` pode ser um."""
    return [_git_de(u.palavras[i + 1:], onde(u)) for u in lidos
            for i, p in enumerate(u.palavras) if os.path.basename(p) == "git" and (i == u.inicio or not u.lido)]


def _sem_trava(sub, pasta, trocada, args):
    """Por que o commit, push, merge ou pull numa cópia escapa dos ganchos, ou None."""
    if disco.git(pasta, "config", "--get", "core.hooksPath") != ".githooks":
        return MSG_GANCHOS.format(sub)
    if trocada:
        return MSG_LINHA.format(sub)
    nomes = [nome for nome, _ in opcoes(args, *GANCHOS[sub])[0]]
    if any(len(n) >= 6 and "--no-verify".startswith(n) for n in nomes):
        return MSG_NO_VERIFY.format(sub)
    # no merge e no pull o -n é --no-stat
    return MSG_N if sub == "commit" and "-n" in nomes else None


def _grava_termos(args):
    """O git config que grava a chave da lista: com opção de escrita, ou com valor depois da chave."""
    soltas = [a.lower() for a in args if not a.startswith("-")]
    return CHAVE in soltas and bool(GRAVA.intersection(args) or soltas[soltas.index(CHAVE) + 1:])


def _do_gh(args):
    """O motivo do `gh api` que escreve conteúdo ou fala graphql, ou None."""
    if args[:1] != ["api"]:
        return None
    pares, soltas = opcoes(args[1:], DO_GH)
    destino = soltas[0] if soltas else ""
    if re.match(r"(https?://[^/]+)?/?graphql(\?.*)?$", destino):
        return MSG_GRAPHQL
    metodos = [valor.upper() for nome, valor in pares if nome in ("-X", "--method")]
    escreve = metodos[-1] in ("POST", "PUT", "PATCH", "DELETE") if metodos else any(nome in CAMPOS for nome, _ in pares)
    conteudo = re.match(r"(https?://[^/]+/)?(api/v3/)?/?repos/[^/]+/[^/]+/(contents|git)(/|\?|$)", destino)
    return MSG_GH if escreve and conteudo else None


def do_comando(lidos, pasta):
    """O Motivo do primeiro jeito de pular a trava numa cópia do kit, ou None."""
    chamadas = gits(lidos)
    lidos = [u for u in lidos if u.lido]

    def contexto():
        """A sessão, ou a pasta de algum comando, é uma cópia?"""
        return any(map(copia_do_kit, [pasta] + [onde(u) for u in lidos] + [c[1] for c in chamadas]))

    for sub, dela, trocada, args in chamadas:
        if sub == "config" and _grava_termos(args) and contexto():
            return Motivo(MSG_TERMOS)
        if sub in GANCHOS and copia_do_kit(dela):
            motivo = _sem_trava(sub, dela, trocada, args)
            if motivo:
                return Motivo(motivo)
    palavras = [p for u in lidos for p in (*u.atribuicoes, *u.palavras)]
    if any(p.startswith("PRUMO_SO_PADROES=") for p in palavras) and contexto():
        return Motivo(MSG_PRUMO)
    trocado = any(re.match(r"GIT_(CONFIG_[A-Z0-9_]*|DIR|WORK_TREE)=", p) for p in palavras)
    if trocado and any(c[0] in GANCHOS for c in chamadas) and contexto():
        return Motivo(MSG_AMBIENTE)
    for uso in lidos:
        motivo = _do_gh(uso.palavras[uso.inicio + 1:]) if uso.programa == "gh" else None
        if motivo and contexto():
            return Motivo(motivo)
    return None


def da_escrita(ferramenta, entrada, pasta):
    """(alvo, Motivo) quando Edit ou Write de uma cópia mira a lista de termos ou a config global do git."""
    if not copia_do_kit(pasta):
        return None
    alvos = [entrada[k] for k in ("file_path", "filePath", "path") if isinstance(entrada.get(k), str) and entrada[k]]
    remendo = entrada.get("patchText")
    if isinstance(remendo, str):
        alvos += re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", remendo, re.M)
    lista = disco.git(pasta, "config", "--type=path", "--get", CHAVE)
    lista = lista and os.path.realpath(caminho(pasta, lista))
    globais = [os.path.realpath(os.path.expanduser(p)) for p in ("~/.gitconfig", "~/.config/git/config")]
    for alvo in alvos:
        real = os.path.realpath(caminho(pasta, alvo))
        if real == lista:
            return "%s %s" % (ferramenta, CHAVE), Motivo(MSG_LISTA)
        if real in globais:
            return "%s %s" % (ferramenta, alvo), Motivo(MSG_GITCONFIG)
    return None
