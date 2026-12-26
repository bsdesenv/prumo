"""O que chega do servidor ao projeto: o avanço simples e a junção, quando os dois lados andaram.

A junção é calculada numa pasta temporária, com o merge-recursive do próprio git, e só depois chega ao projeto,
arquivo por arquivo e por troca. Antes do primeiro arquivo, prumo/juncao grava de onde se sai e aonde se chega:
o que era da pessoa já está num commit, e o que parou no meio o comando seguinte termina ou desfaz.
"""

import hashlib
import json
import os
import subprocess
import tempfile

from instalador import destinos as D
from instalador import problemas as P
from instalador.ambiente import sobreposto as S
from instalador.ambiente import varredura as V
from instalador.ambiente.contrato import ContratoAmbiente as C, VARIAVEIS_DO_PROJETO
from instalador.ambiente.ponte import Ponte

ARQ_JUNCAO = "prumo/juncao"
PASTA_DESISTIDO = "prumo/desistido"
PASTA_DO_SERVIDOR = "prumo/do-servidor"
REF_JUNCAO = "refs/prumo/juncao"  # segura o resultado contra a limpeza do git enquanto a junção não termina
REF_MAIN = f"refs/heads/{C.RAMO}"
SUA, DO_SERVIDOR = "a sua versão", "a versão do servidor"
MARCA_INICIO, MARCA_MEIO, MARCA_FIM = "<<<<<<< " + SUA, "=======", ">>>>>>> " + DO_SERVIDOR
NENHUM = "0" * 40
REGULARES = ("100644", "100755")
LINK = "120000"
NOMES_PROIBIDOS = ("", ".", "..", ".git", "git~1")
SUFIXO_TMP = ".prumo-tmp"
# As pastas do que um programa lê: ali nem o .md e o .txt levam marca, que o estragaria.
PASTAS_DE_PROGRAMA = {"agents", "agent", "commands", "command", "skills", "skill", "hooks", "fixtures"}


class ErroJuncao(S.ErroSobreposto):
    """A junção recusada, com o motivo. Nenhum arquivo do projeto mudou."""


def _sem_config():
    """O ambiente sem a configuração de git da pessoa e do sistema: driver, filtro e monitor dela não rodam."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k == "GIT_EXEC_PATH"}
    return dict(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def _git(gitdir, arvore, *args, entrada=None, env=None, aceita=(0,)):
    """O git sem gancho, monitor nem configuração da pessoa e do projeto: até gravar o índice rodaria o filtro dela.
    Devolve os bytes da saída."""
    cmd = ["git", "--git-dir", gitdir, "--work-tree", arvore, "-c", "core.bare=false",
           "-c", f"core.hooksPath={os.path.join(gitdir, 'hooks')}", "-c", "core.fsmonitor=false", *args]
    r = subprocess.run(cmd, cwd=arvore, env=env or _sem_config(), input=entrada, capture_output=True, check=False)
    if r.returncode not in aceita:
        raise ErroJuncao(f"o git não fez a junção: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return r.stdout


def _sha(saida):
    return saida.decode("ascii").strip()


def diferencas(gitdir, projeto, antes, depois):
    """[(modo_antes, modo_depois, sha_antes, sha_depois, caminho)] entre dois commits. Sem `antes`, contra o vazio."""
    antes = antes or _sha(_git(gitdir, projeto, "hash-object", "-t", "tree", "--stdin", entrada=b""))
    partes = _git(gitdir, projeto, "diff-tree", "-r", "-z", "--no-renames", antes, depois).split(b"\0")
    saida = []
    for meta, nome in zip(partes[::2], partes[1::2]):
        modo_a, modo_d, sha_a, sha_d, _ = meta[1:].decode("ascii").split()
        saida.append((modo_a, modo_d, sha_a, sha_d, os.fsdecode(nome)))
    return saida


def _passa_por_link(projeto, caminho):
    partes = caminho.split("/")[:-1]
    return any(os.path.islink(os.path.join(projeto, *partes[:n])) for n in range(1, len(partes) + 1))


def conferir_chegada(gitdir, projeto, antes, depois, tambem=()):
    """Do servidor só entra arquivo comum, ou link para um deles, dentro do que o ambiente pode ter: ele não põe código
    no projeto. `tambem` são as linhas de prumo/caminhos da lista que está chegando. Devolve os avisos: o link cujo
    alvo não existe mais entra, e é dito."""
    chegam = [(modo, sha, c) for _, modo, _, sha, c in diferencas(gitdir, projeto, antes, depois) if modo != "000000"]
    todos = _arvore(gitdir, projeto, depois)
    arquivos = {c for c, (modo, _) in todos.items() if modo in REGULARES}
    permitidos = [n for n in tambem if not n.startswith("!")]
    negados = [n[1:] for n in tambem if n.startswith("!")]
    avisos = []

    def fora(caminhos):
        return [c for c in V.caminhos_fora(gitdir, caminhos) if not V.permitido(c, permitidos, negados)]

    def ruim(modo, sha, c):
        if modo != LINK:
            return modo not in REGULARES
        destino = S.destino_do_link(c, os.fsdecode(_git(gitdir, projeto, "cat-file", "blob", sha)))
        if destino is None or fora([destino]):
            return True
        if destino in arquivos:
            return False
        if destino in todos or any(n.startswith(destino + "/") for n in todos):  # outro link, ou uma pasta
            return True
        avisos.append(S.aviso_de_link(c, destino, projeto, gitdir, chega=True))
        return False

    duros = {c for modo, sha, c in chegam if ruim(modo, sha, c) or _passa_por_link(projeto, c)
             or any(parte.lower() in NOMES_PROIBIDOS for parte in c.split("/"))}
    ruins = duros | set(fora([c for _, _, c in chegam]))
    tortos = [c for _, _, c in chegam if any("\udc80" <= x <= "\udcff" for x in c)]  # o byte que não é UTF-8
    if tortos:
        raise ErroJuncao("o servidor traz arquivo com nome que não é UTF-8, e não mexi em nada. Quem o enviou dá "
                         "outro nome:\n" + "\n".join("  " + S.legivel(c) for c in sorted(tortos)))
    if ruins:
        saida = None if duros else _saida_do_grupo(gitdir, projeto, ruins)
        raise ErroJuncao(saida or
                         "o servidor traz arquivo que o ambiente não pode ter (fora da lista dele, ou um link para fora dele):\n"
                         + "\n".join("  " + S.legivel(c) for c in sorted(ruins)))
    return avisos


def _saida_do_grupo(gitdir, projeto, caminhos):
    """A recusa com a saída, quando tudo o que se recusa está fora da lista só por ser de um grupo do kit que nesta
    cópia não vai à parte; senão, None."""
    destinos = S.git_que_vale(projeto, gitdir).get(S.CHAVE_DESTINOS)
    grupos = {}
    for caminho in caminhos:
        grupo = next((g for g, dele in D.GRUPOS_PADRAO.items() if V.permitido(caminho, dele, D.SEMPRE_NA_MAQUINA)), None)
        if not isinstance(destinos, dict) or destinos.get(grupo) not in (D.PROJETO, D.MAQUINA):
            return None
        grupos[grupo] = destinos[grupo]
    instalar = P.comando(P.NPX + " instalar")
    passos = [instalar + "".join(f" --destino {g}={D.APARTE}" for g in grupos), f"{P.AMBIENTE} receber",
              f"{P.AMBIENTE} enviar",  # antes de sair da lista: o que foi salvo dele já não sairia depois
              instalar + "".join(f" --destino {g}={d}" for g, d in grupos.items())]
    onde = " e ".join(f"o grupo {g} é " + ("do projeto" if d == D.PROJETO else "só desta máquina")
                      for g, d in grupos.items())
    do_projeto = [c for g, d in grupos.items() if d == D.PROJETO for c in D.GRUPOS_PADRAO[g]]
    depois = f"Depois, faça o commit de {' '.join(do_projeto)} no git do projeto." if do_projeto else ""
    return "\n".join(["o servidor traz arquivo que nesta cópia não vai ao ambiente, e não mexi em nada:",
                      *("  " + S.legivel(c) for c in sorted(caminhos)),
                      f"Nesta cópia {onde}, e o ambiente ainda traz arquivo dele. Para recebê-lo, rode, nesta ordem:",
                      *("  " + p for p in passos), "Se o receber marcar algum arquivo, resolva antes de seguir.",
                      depois]).rstrip()


def _commit(gitdir, projeto, arvore, pais):
    """O commit dos pais dados, com a ponte, no nome da pessoa: o único passo que lê a configuração dela. O commit-tree
    não assina nem roda gancho."""
    linhas = ["ambiente: juntar", "", *(f"{chave}: {valor}" for chave, valor in Ponte.trailers(projeto).items())]
    return _sha(_git(gitdir, projeto, "commit-tree", arvore, *(x for p in pais if p for x in ("-p", p)),
                     entrada=("\n".join(linhas) + "\n").encode("utf-8"),
                     env={k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}))


def _arvore(gitdir, projeto, commit):
    """{caminho: (modo, sha)} de um commit."""
    saida = {}
    for registro in filter(None, _git(gitdir, projeto, "ls-tree", "-r", "-z", commit).split(b"\0")):
        meta, nome = registro.split(b"\t", 1)
        modo, _, sha = meta.decode("ascii").split()
        saida[os.fsdecode(nome)] = (modo, sha)
    return saida


def _linhas(dados):
    return dados.decode("utf-8", "replace").splitlines()


def _para_gente(caminho):
    """Texto que uma pessoa lê, e onde marca de junção não quebra programa nenhum."""
    partes = caminho.lower().split("/")
    return (partes[-1].endswith((".md", ".txt")) and partes[-1] != "skill.md"
            and not PASTAS_DE_PROGRAMA & set(partes[:-1]))


def _marcado(arquivo):
    """O git deixou as duas versões marcadas no arquivo (no que ele chama de binário, não deixa)."""
    if not os.path.isfile(arquivo):
        return False
    with open(arquivo, "rb") as f:
        return MARCA_INICIO in _linhas(f.read())


def _copia(gitdir, deles, caminho):
    """Onde fica a versão do servidor de um arquivo que manteve a daqui."""
    return os.path.join(gitdir, PASTA_DO_SERVIDOR, deles[:12], caminho)


def calcular(gitdir, projeto, nosso, deles):
    """(commit da junção, os marcados, os inteiros, os avisos), dizendo o que faz quando demora."""
    with V.dizendo("Juntando o que os dois mudaram..."):
        return _calcular(gitdir, projeto, nosso, deles)


def _calcular(gitdir, projeto, nosso, deles):
    """(commit da junção, os arquivos marcados, os que ficaram inteiros na versão daqui, os avisos). Não toca no
    projeto. O cálculo roda num repositório vazio, só dele, que grava os objetos no do ambiente: ali não há config,
    atributo nem gancho de ninguém. Renomear conta como apagar um arquivo e criar outro."""
    meus, dele = _arvore(gitdir, projeto, nosso), _arvore(gitdir, projeto, deles)
    with tempfile.TemporaryDirectory(prefix="prumo-junta-") as tmp:
        arvore, repo = os.path.join(tmp, "arvore"), os.path.join(tmp, "repo")
        os.mkdir(arvore)
        env = _sem_config()
        subprocess.run(["git", "init", "-q", "--bare", repo], env=env, capture_output=True, check=True)
        os.makedirs(os.path.join(repo, "info"), exist_ok=True)
        with open(os.path.join(repo, "info", "attributes"), "w", encoding="ascii") as f:
            f.write(S.ATRIBUTOS)
        env.update({"GIT_OBJECT_DIRECTORY": os.path.join(gitdir, "objects"), "GITHEAD_" + nosso: SUA,
                    "GITHEAD_" + deles: DO_SERVIDOR})

        def git(*args, entrada=None, aceita=(0,)):
            return _git(repo, arvore, *args, entrada=entrada, env=env, aceita=aceita)

        bases = git("merge-base", "--all", nosso, deles, aceita=(0, 1)).decode("ascii").split()
        git("read-tree", nosso)
        git("checkout-index", "-a", "-u")
        git("merge-recursive", "--no-renames", *bases, "--", nosso, deles, aceita=(0, 1))
        nomes, conflitos = set(), set()
        for registro in filter(None, git("ls-files", "-s", "-z").split(b"\0")):
            meta, nome = registro.split(b"\t", 1)
            nomes.add(os.fsdecode(nome))
            if not meta.endswith(b" 0"):
                conflitos.add(os.fsdecode(nome))
        # o git guarda o arquivo que virou pasta no próprio nome, ou o renomeia para nome~lado
        chocam = (nomes - set(meus) - set(dele)) | {c for c in conflitos if any(n.startswith(c + "/") for n in nomes)}
        if chocam:
            raise ErroJuncao("o mesmo nome é arquivo num lado e pasta no outro: "
                             + ", ".join(S.legivel(n) for n in sorted(chocam))
                             + f". Nada mudou no projeto. Dê outro nome ao seu, rode `{P.AMBIENTE} salvar` e depois "
                             f"`{P.AMBIENTE} receber`.")
        marcados, inteiros, avisos, escolhas = [], [], [], []
        for caminho in sorted(conflitos):
            # a versão que fica sai do commit, nunca do disco: ali o nome que só muda maiúscula pode ser outro
            modo, sha = meus.get(caminho) or dele[caminho]
            if caminho not in meus or caminho not in dele:
                avisos.append(f"{S.legivel(caminho)}: um lado apagou e o outro mudou; ficou a versão mudada. Para apagar "
                              "de vez, com a junção terminada: "
                              f"`{P.AMBIENTE} salvar --apagar {S.argumentos([caminho])}`.")
            elif modo != LINK and _para_gente(caminho) and _marcado(os.path.join(arvore, caminho)):
                sha = _sha(git("hash-object", "-w", "--no-filters", "--", caminho))
                marcados.append(caminho)
            else:
                _gravar(_copia(gitdir, deles, caminho), git("cat-file", "blob", dele[caminho][1]))
                inteiros.append(caminho)
            escolhas.append(f"{modo} {sha}\t".encode("ascii") + os.fsencode(caminho) + b"\0")
        git("update-index", "-z", "--index-info", entrada=b"".join(escolhas))
        resultado = _sha(git("write-tree"))
    return _commit(gitdir, projeto, resultado, (nosso, deles)), marcados, inteiros, avisos


def no_caminho(projeto, difs):
    """O que há no disco onde a chegada vai criar um arquivo, e que não sai com ela. Olhado no disco, e não na lista
    do git, que não mostra o que está num repositório dentro do projeto, nem o nome que só muda maiúscula num disco
    que não as distingue."""
    saem = set()
    for _, modo, _, _, caminho in difs:
        destino = os.path.join(projeto, caminho)
        if modo == "000000" and os.path.lexists(destino):
            saem.add((os.lstat(destino).st_dev, os.lstat(destino).st_ino))

    def some(destino):
        if os.path.isdir(destino) and not os.path.islink(destino):
            return all(some(os.path.join(destino, n)) for n in os.listdir(destino))  # a vazia não segura
        return (os.lstat(destino).st_dev, os.lstat(destino).st_ino) in saem

    achados = set()
    for modo_antes, modo, _, sha, caminho in difs:
        if modo_antes != "000000":
            continue
        partes = caminho.split("/")
        for n in range(1, len(partes) + 1):
            parte = "/".join(partes[:n])
            destino = os.path.join(projeto, parte)
            if n < len(partes) and os.path.isdir(destino):
                continue
            if os.path.lexists(destino) and not some(destino) and not (parte == caminho
                                                                     and _tem(projeto, caminho, sha, modo)):
                achados.add(parte)
            break
    return sorted(achados)


def _tem(projeto, caminho, sha, modo):
    """O que há no projeto é o desta versão, byte a byte (NENHUM: não há arquivo ali; pasta não conta)."""
    destino = os.path.join(projeto, caminho)
    if sha == NENHUM:
        return not os.path.lexists(destino) or (os.path.isdir(destino) and not os.path.islink(destino))
    if os.path.islink(destino) != (modo == LINK) or not (modo == LINK or os.path.isfile(destino)):
        return False
    if modo == LINK:
        dados = os.fsencode(os.readlink(destino))
    else:
        with open(destino, "rb") as f:
            dados = f.read()
    resumo = hashlib.sha1 if len(sha) == len(NENHUM) else hashlib.sha256
    return resumo(b"blob %d\0" % len(dados) + dados).hexdigest() == sha


def _cabe(projeto, caminho):
    """Dá para criar o arquivo: não há pasta no lugar dele nem arquivo no lugar de uma pasta dele."""
    partes = caminho.split("/")
    pais = (os.path.join(projeto, *partes[:n]) for n in range(1, len(partes)))
    return (not os.path.isdir(os.path.join(projeto, caminho))
            and all(os.path.isdir(p) or not os.path.lexists(p) for p in pais))


def _tirar_vazias(pasta):
    """Pasta sem arquivo nenhum não guarda nada de ninguém: não segura o arquivo que vai no lugar dela."""
    for raiz, _, _ in os.walk(pasta, topdown=False):
        if not os.path.islink(raiz) and not os.listdir(raiz):
            os.rmdir(raiz)


def _gravar(destino, dados, modo=0o666, novo=False, link=False):
    """Por troca: o arquivo fica inteiro numa versão ou na outra, mesmo com o processo morto no meio. Com `novo`,
    nada que já esteja no destino é pisado."""
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    tmp = destino + SUFIXO_TMP
    if os.path.lexists(tmp):
        os.remove(tmp)
    if link and novo:
        os.symlink(os.fsdecode(dados), destino)  # falha se o destino existe
        return
    if link:
        os.symlink(os.fsdecode(dados), tmp)
    else:
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, modo), "wb") as f:
            f.write(dados)
    if novo:
        try:
            os.link(tmp, destino)  # falha se o destino existe
            os.remove(tmp)
            return
        except OSError:  # ou o disco não tem link físico, e então a troca vale se o destino não existe
            if os.path.lexists(destino):
                os.remove(tmp)
                raise
    os.replace(tmp, destino)


def _apagar(projeto, destino):
    os.remove(destino)
    pai = os.path.dirname(destino)
    while pai != projeto:
        try:
            os.rmdir(pai)
        except OSError:
            return
        pai = os.path.dirname(pai)


def _levar(gitdir, projeto, antes, depois, guardar=None):
    """Leva o projeto e o índice de um commit ao outro, e o que já está como deve ficar não é tocado. Antes de cada
    troca o arquivo ainda tem de ser o de `antes`: o que já não é, alguém escreveu, fica como está e é devolvido, com
    a versão que chegava. Com `guardar`, na volta, ele é copiado e então trocado."""
    indice, mexidos = [], []
    # apagar antes de escrever: a pasta de um lado pode ser o arquivo do outro
    for modo_antes, modo, sha_antes, sha, caminho in sorted(diferencas(gitdir, projeto, antes, depois),
                                                            key=lambda d: d[1] != "000000"):
        destino = os.path.join(projeto, caminho)
        indice.append(f"{modo if modo != '000000' else '0'} {sha}\t".encode("ascii") + os.fsencode(caminho) + b"\0")
        if sha != sha_antes and _tem(projeto, caminho, sha, modo):
            continue
        if modo != "000000":
            _tirar_vazias(destino)
        dados = _git(gitdir, projeto, "cat-file", "blob", sha) if modo != "000000" else None
        cabe = modo == "000000" or _cabe(projeto, caminho)
        if not (cabe and _tem(projeto, caminho, sha_antes, modo_antes)):
            if not guardar:
                mexidos.append((caminho, dados))
                continue
            if os.path.isfile(destino):
                guardar(caminho)
        if not cabe:
            raise ErroJuncao(f"há coisa sua no lugar de {S.legivel(caminho)}: tire de lá e rode de novo")
        if modo == "000000":
            _apagar(projeto, destino)
        else:
            _gravar(destino, dados, 0o777 if modo == "100755" else 0o666, modo_antes == "000000" and not guardar,
                    modo == LINK)
    _git(gitdir, projeto, "update-index", "-z", "--index-info", entrada=b"".join(indice))
    _git(gitdir, projeto, "update-index", "-q", "--refresh", aceita=(0, 1))
    return mexidos


def ler(gitdir):
    """A junção não terminada, ou None."""
    try:
        with open(os.path.join(gitdir, ARQ_JUNCAO), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def _anotar(gitdir, estado):
    _gravar(os.path.join(gitdir, ARQ_JUNCAO), json.dumps(estado).encode("ascii"))


def _esquecer(gitdir, projeto):
    os.remove(os.path.join(gitdir, ARQ_JUNCAO))
    _git(gitdir, projeto, "update-ref", "-d", REF_JUNCAO)


def _aplicar(gitdir, projeto, estado):
    """Leva os arquivos. Sem arquivo para a pessoa olhar, o ramo anda; com algum, a anotação fica. Devolve o estado."""
    with V.dizendo("Gravando no projeto o que chegou do servidor..."):
        mexidos = _levar(gitdir, projeto, estado["nosso"], estado["junta"])
    for caminho, dados in mexidos:
        copia = "" if dados is None else _copia(gitdir, estado["deles"], caminho)
        if copia:
            _gravar(copia, dados)
        estado["mexidos"][caminho] = copia
    if estado["marcados"] or estado["inteiros"] or estado["mexidos"]:
        _anotar(gitdir, estado)
    else:
        _git(gitdir, projeto, "update-ref", REF_MAIN, estado["junta"], estado["nosso"] or "")
        _esquecer(gitdir, projeto)
    return estado


def _head(gitdir, projeto):
    return _git(gitdir, projeto, "rev-parse", "--verify", "-q", "HEAD", aceita=(0, 1)).decode("ascii").strip()


def comecar(gitdir, projeto, nosso, deles, junta, marcados=(), inteiros=(), avisos=()):
    """Anota a chegada e a leva ao projeto. No avanço simples, `junta` é o próprio commit do servidor. Sem arquivo
    para a pessoa olhar, o ramo já anda; com algum, devolve True, e quem chamou a explica."""
    if _head(gitdir, projeto) != (nosso or ""):
        raise ErroJuncao("o ambiente mudou enquanto eu calculava o que chegava, e não mexi em nada. Rode de novo.")
    estado = {"nosso": nosso, "deles": deles, "junta": junta, "marcados": list(marcados),
              "inteiros": list(inteiros), "avisos": list(avisos), "mexidos": {}, "aplicada": False}
    _git(gitdir, projeto, "update-ref", REF_JUNCAO, junta)
    _anotar(gitdir, estado)
    estado = _aplicar(gitdir, projeto, estado)
    return bool(estado["marcados"] or estado["inteiros"] or estado["mexidos"])


def pendente(gitdir, projeto):
    """(a junção que espera a pessoa, ou None; se este comando terminou algo que ela precisa ver antes de seguir)."""
    estado = ler(gitdir)
    if not estado:
        return None, False
    if _head(gitdir, projeto) != (estado["nosso"] or ""):  # o ramo já andou: terminou antes de a anotação sair
        _esquecer(gitdir, projeto)
        return None, False
    if estado.get("desistindo"):
        guardados = desistir(gitdir, projeto, estado)
        print("Terminei de desistir da junção, que tinha parado no meio.")
        contar_guardados(guardados)
        return None, bool(guardados)
    if estado["aplicada"]:
        return estado, False
    estado = _aplicar(gitdir, projeto, estado)
    print("Terminei o que tinha parado no meio.")
    for aviso in estado["avisos"]:
        print(aviso)
    if estado["marcados"] or estado["inteiros"] or estado["mexidos"]:
        explicar(gitdir, estado)
        return ler(gitdir), True
    return None, False


def marcas(gitdir, projeto, estado):
    """["caminho, linha N"] das marcas que ainda estão nos arquivos."""
    sobras = []
    for caminho in estado["marcados"]:
        arquivo = os.path.join(projeto, caminho)
        if not os.path.isfile(arquivo):
            continue
        # ======= sozinho é título em Markdown: só conta se nenhum dos dois lados já o tinha
        meio_e_texto = any(MARCA_MEIO in _linhas(_git(gitdir, projeto, "cat-file", "blob", f"{lado}:{caminho}",
                                                      aceita=(0, 128)))
                           for lado in (estado["nosso"], estado["deles"]))
        with open(arquivo, "rb") as f:
            for n, linha in enumerate(_linhas(f.read()), 1):
                if linha in (MARCA_INICIO, MARCA_FIM) or (linha == MARCA_MEIO and not meio_e_texto):
                    sobras.append(f"{S.legivel(caminho)}, linha {n}")
                    break
    return sobras


def ausentes(projeto, estado):
    """Os marcados que não estão na pasta: a falta não resolve a junção."""
    return [c for c in estado["marcados"]
            if _passa_por_link(projeto, c) or not os.path.isfile(os.path.join(projeto, c))]


def resolver_apagando(gitdir, estado, caminhos):
    """O que a pessoa pediu para apagar sai dos marcados. O índice, já sem ele, é o que o commit da junção leva."""
    estado["marcados"] = [c for c in estado["marcados"] if c not in caminhos]
    _anotar(gitdir, estado)


def _ficaram_inteiros(gitdir, estado):
    linhas = [f"{S.legivel(c)}: mudou nos dois lados; ficou a sua versão; a do servidor está em "
              f"{S.legivel(_copia(gitdir, estado['deles'], c))}" for c in estado["inteiros"]]
    linhas += [f"{S.legivel(c)}: mudou enquanto o que chegava era gravado; ficou como você deixou; "
               + (f"a versão que chegava está em {S.legivel(copia)}" if copia else "no servidor ele foi apagado")
               for c, copia in estado["mexidos"].items()]
    return linhas + ["Se quiser algo de lá, traga para o arquivo."] if linhas else []


def explicar(gitdir, estado):
    """O que a pessoa faz quando os dois lados mudaram a mesma coisa. Só depois de dito a junção fica `aplicada`:
    o processo morto antes, o comando seguinte explica."""
    if estado["marcados"]:
        print(f'O mesmo trecho mudou nos dois lados. Ficaram as duas versões, marcadas como "{SUA}" e '
              f'"{DO_SERVIDOR}", em:')
        for caminho in estado["marcados"]:
            print("  " + S.legivel(caminho))
        print("Deixe o que vale e apague as marcas; se você pedir, o assistente faz isso.")
    for linha in _ficaram_inteiros(gitdir, estado):
        print(linha)
    print("Depois:")
    print(f"  {P.AMBIENTE} salvar")
    print(f"  {P.AMBIENTE} enviar")
    print(f"Para voltar ao que era antes: {P.AMBIENTE} receber --desistir")
    _anotar(gitdir, dict(estado, aplicada=True))


def o_que_falta(gitdir, projeto, estado):
    """As linhas que dizem o que falta para terminar a junção."""
    if not estado["aplicada"]:
        return [f"Ela parou no meio: rode `{P.AMBIENTE} receber` para terminar."]
    sobras = marcas(gitdir, projeto, estado)
    linhas = list(estado["avisos"])
    linhas += ["Ainda há marca da junção em:", *("  " + s for s in sobras)] if sobras else []
    linhas += _ficaram_inteiros(gitdir, estado)
    faltam = ausentes(projeto, estado)
    if faltam:
        linhas += ["A junção marcou e não está na pasta, e a falta não a resolve:",
                   *("  " + S.legivel(c) for c in faltam),
                   f"O `{P.AMBIENTE} receber` traz de volta; num branch antigo do código, volte antes ao seu. Para "
                   f"apagar de vez: `{P.AMBIENTE} salvar --apagar <arquivo>`."]
    if sobras:
        linhas.append(f"Deixe o que vale, apague as marcas e rode `{P.AMBIENTE} salvar`.")
    elif not faltam and (estado["inteiros"] or estado["mexidos"]):
        linhas.append(f"Para terminar a junção, rode `{P.AMBIENTE} salvar`.")
    elif not faltam:
        linhas.append(f"As marcas já saíram: rode `{P.AMBIENTE} salvar` para terminar a junção.")
    return linhas + [f"Para voltar ao que era antes: {P.AMBIENTE} receber --desistir"]


def concluir(gitdir, projeto, estado):
    """Fecha a junção com o que está no índice, já com as resoluções."""
    arvore = _sha(_git(gitdir, projeto, "write-tree"))
    commit = _commit(gitdir, projeto, arvore, (estado["nosso"], estado["deles"]))
    _git(gitdir, projeto, "update-ref", REF_MAIN, commit, estado["nosso"])
    _esquecer(gitdir, projeto)


def desistir(gitdir, projeto, estado):
    """Volta ao commit de antes o que a chegada mudaria. O que a pessoa escreveu depois é copiado antes para uma pasta
    nova em prumo/desistido, e nada ali é gravado por cima. Devolve as cópias, também as de uma tentativa parada."""
    guardados, pasta, feitos = list(estado.get("guardados", [])), [""], {}
    # parado no meio, o comando seguinte termina de desistir, e ainda diz o que foi copiado
    anotado = dict(estado, desistindo=True, guardados=guardados)

    def guardar(caminho):
        with open(os.path.join(projeto, caminho), "rb") as f:
            dados = f.read()
        if feitos.get(caminho) == dados:
            return
        if not pasta[0] or os.path.lexists(os.path.join(pasta[0], caminho)):
            raiz = os.path.join(gitdir, PASTA_DESISTIDO)
            os.makedirs(raiz, exist_ok=True)
            pasta[0] = tempfile.mkdtemp(prefix=estado["junta"][:12] + "-", dir=raiz)
        _gravar(os.path.join(pasta[0], caminho), dados)
        feitos[caminho] = dados
        guardados.append(os.path.join(pasta[0], caminho))
        _anotar(gitdir, anotado)

    # tudo o que já mudou é copiado antes do primeiro arquivo, e o que mudar depois, antes da troca dele
    for modo_a, modo_d, antes, depois, c in diferencas(gitdir, projeto, estado["nosso"], estado["junta"]):
        if os.path.isfile(os.path.join(projeto, c)) and not (_tem(projeto, c, antes, modo_a)
                                                            or _tem(projeto, c, depois, modo_d)):
            guardar(c)
    _anotar(gitdir, anotado)
    _levar(gitdir, projeto, estado["junta"], estado["nosso"], guardar)
    _esquecer(gitdir, projeto)
    return guardados


def contar_guardados(guardados):
    if guardados:
        print("O que você tinha escrito depois da junção ficou em:")
        for arquivo in guardados:
            print("  " + S.legivel(arquivo))
