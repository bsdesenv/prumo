"""O que chega do servidor ao projeto: o avanço simples e a junção, quando os dois lados andaram.

A junção é calculada numa pasta temporária, com o merge-recursive do próprio git, e só depois chega ao projeto,
arquivo por arquivo e por troca. Antes do primeiro arquivo, prumo/juncao grava de onde se sai e aonde se chega:
o que era da pessoa já está num commit, e o que parou no meio o comando seguinte termina ou desfaz.
"""

import json
import os
import subprocess
import tempfile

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
NOMES_PROIBIDOS = ("", ".", "..", ".git", "git~1")
SUFIXO_TMP = ".prumo-tmp"
# As pastas do que um programa lê: ali nem o .md e o .txt levam marca, que o estragaria.
PASTAS_DE_PROGRAMA = {"agents", "agent", "commands", "command", "skills", "skill", "hooks", "fixtures"}
# O que o git do usuário mudaria no resultado. O cálculo roda numa pasta só dele, e ali valem estes.
FIXOS = ("-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", f"core.attributesFile={os.devnull}",
         "-c", "merge.conflictStyle=merge", "-c", "merge.renames=true", "-c", "merge.renormalize=false",
         "-c", "merge.directoryRenames=false")


class ErroJuncao(S.ErroSobreposto):
    """A junção recusada, com o motivo. Nenhum arquivo do projeto mudou."""


def _git(gitdir, arvore, *args, entrada=None, extra=None, aceita=(0,)):
    """O git do sobreposto, sem gancho do usuário nem do projeto. Devolve os bytes da saída."""
    env = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
    env.update(extra or {})
    cmd = ["git", "--git-dir", gitdir, "--work-tree", arvore, "-c", "core.bare=false",
           "-c", f"core.hooksPath={os.path.join(gitdir, 'hooks')}", "-c", "core.fsmonitor=false", *args]
    r = subprocess.run(cmd, cwd=arvore, env=env, input=entrada, capture_output=True, check=False)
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


def conferir_chegada(gitdir, projeto, antes, depois):
    """Do servidor só entra arquivo comum, dentro do que o ambiente pode ter: ele não põe código no projeto."""
    chegam = [(modo, c) for _, modo, _, _, c in diferencas(gitdir, projeto, antes, depois) if modo != "000000"]
    ruins = {c for modo, c in chegam if modo not in REGULARES or _passa_por_link(projeto, c)
             or any(parte.lower() in NOMES_PROIBIDOS for parte in c.split("/"))}
    ruins.update(V.caminhos_fora(gitdir, [c for _, c in chegam]))
    if ruins:
        raise ErroJuncao("o servidor traz arquivo que o ambiente não pode ter (fora da lista dele, ou um link):\n"
                         + "\n".join("  " + "".join(x for x in c if x.isprintable()) for c in sorted(ruins)))


def _commit(gitdir, projeto, arvore, pais):
    """O commit de dois pais, com a ponte. O commit-tree não assina nem roda gancho."""
    linhas = ["ambiente: juntar", "", *(f"{chave}: {valor}" for chave, valor in Ponte.trailers(projeto).items())]
    return _sha(_git(gitdir, projeto, "commit-tree", arvore, "-p", pais[0], "-p", pais[1],
                     entrada=("\n".join(linhas) + "\n").encode("utf-8")))


def _nomes(gitdir, projeto, commit):
    return set(_git(gitdir, projeto, "ls-tree", "-r", "-z", "--name-only", commit).split(b"\0"))


def _linhas(dados):
    return dados.decode("utf-8", "replace").splitlines()


def _para_gente(caminho):
    """Texto que uma pessoa lê, e onde marca de junção não quebra programa nenhum."""
    partes = caminho.lower().split("/")
    return (partes[-1].endswith((".md", ".txt")) and partes[-1] != "skill.md"
            and not PASTAS_DE_PROGRAMA & set(partes[:-1]))


def _copia(gitdir, deles, caminho):
    """Onde fica a versão do servidor de um arquivo que manteve a daqui."""
    return os.path.join(gitdir, PASTA_DO_SERVIDOR, deles[:12], caminho)


def calcular(gitdir, projeto, nosso, deles):
    """(commit da junção, os arquivos marcados, os que ficaram inteiros na versão daqui, os avisos). Não toca no
    projeto."""
    with tempfile.TemporaryDirectory(prefix="prumo-junta-") as tmp:
        arvore = os.path.join(tmp, "arvore")
        os.mkdir(arvore)
        extra = {"GIT_INDEX_FILE": os.path.join(tmp, "indice"), "GITHEAD_" + nosso: SUA,
                 "GITHEAD_" + deles: DO_SERVIDOR}

        def git(*args, aceita=(0,)):
            return _git(gitdir, arvore, *FIXOS, *args, extra=extra, aceita=aceita)

        bases = git("merge-base", "--all", nosso, deles, aceita=(0, 1)).decode("ascii").split()
        git("read-tree", nosso)
        git("checkout-index", "-a", "-u")
        git("merge-recursive", *bases, "--", nosso, deles, aceita=(0, 1))
        lados = {}
        for registro in filter(None, git("ls-files", "-u", "-z").split(b"\0")):
            meta, nome = registro.split(b"\t", 1)
            modo, sha, estagio = meta.decode("ascii").split()
            lados.setdefault(os.fsdecode(nome), {})[estagio] = (modo, sha)
        marcados, inteiros, avisos = [], [], []
        for caminho, estagios in sorted(lados.items()):
            arquivo = os.path.join(arvore, caminho)
            if not os.path.isfile(arquivo):
                continue
            if _para_gente(caminho):
                with open(arquivo, "rb") as f:
                    if MARCA_INICIO in _linhas(f.read()):
                        marcados.append(caminho)
                        continue
            if {"2", "3"} <= set(estagios):
                (modo, meu), (_, dele) = estagios["2"], estagios["3"]
                _gravar(_copia(gitdir, deles, caminho), git("cat-file", "blob", dele))
                _gravar(arquivo, git("cat-file", "blob", meu), 0o777 if modo == "100755" else 0o666)
                inteiros.append(caminho)
            else:
                avisos.append(f"{caminho}: um lado apagou e o outro mudou; ficou a versão mudada.")
        git("add", "-A", "-f")
        resultado = _sha(git("write-tree"))
    novos = _nomes(gitdir, projeto, resultado) - _nomes(gitdir, projeto, nosso) - _nomes(gitdir, projeto, deles)
    if novos:
        raise ErroJuncao("o mesmo nome é arquivo num lado e pasta no outro: "
                         + ", ".join(sorted(os.fsdecode(n) for n in novos)))
    return _commit(gitdir, projeto, resultado, (nosso, deles)), marcados, inteiros, avisos


def mudariam(gitdir, projeto, difs, sujos):
    """Os arquivos sem salvar que a chegada mudaria. O que já está igual ao que chega não perde nada, e o arquivo
    solto onde o que chega quer uma pasta, ou o contrário, também está no caminho."""
    chegam = {d[-1]: d[3] for d in difs}
    return [s for s in sujos
            if (s in chegam and not _tem(gitdir, projeto, s, chegam[s]))
            or any(s.startswith(c + "/") or c.startswith(s + "/") for c in chegam)]


def _tem(gitdir, projeto, caminho, sha):
    """O arquivo do projeto é o desta versão (NENHUM: não existe)."""
    destino = os.path.join(projeto, caminho)
    if sha == NENHUM:
        return not os.path.lexists(destino)
    return os.path.isfile(destino) and _sha(_git(gitdir, projeto, "hash-object", "--", caminho)) == sha


def _gravar(destino, dados, modo=0o666):
    """Por troca: o arquivo fica inteiro numa versão ou na outra, mesmo com o processo morto no meio."""
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    tmp = destino + SUFIXO_TMP
    if os.path.lexists(tmp):
        os.remove(tmp)
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, modo), "wb") as f:
        f.write(dados)
    os.replace(tmp, destino)


def _apagar(projeto, destino):
    if os.path.lexists(destino):
        os.remove(destino)
    pai = os.path.dirname(destino)
    while pai != projeto:
        try:
            os.rmdir(pai)
        except OSError:
            return
        pai = os.path.dirname(pai)


def _levar(gitdir, projeto, antes, depois, retomando=False):
    """Leva o projeto e o índice de um commit ao outro. Retomando, o arquivo que já não é o de `antes` fica como
    está: ou já chegou, ou a pessoa mexeu nele depois da interrupção, e esses são devolvidos."""
    indice, mexidos = [], []
    # apagar antes de escrever: a pasta de um lado pode ser o arquivo do outro
    for _, modo, sha_antes, sha, caminho in sorted(diferencas(gitdir, projeto, antes, depois),
                                                   key=lambda d: d[1] != "000000"):
        destino = os.path.join(projeto, caminho)
        indice.append(f"{modo if modo != '000000' else '0'} {sha}\t".encode("ascii") + os.fsencode(caminho) + b"\0")
        if retomando and not _tem(gitdir, projeto, caminho, sha_antes):
            if not _tem(gitdir, projeto, caminho, sha):
                mexidos.append(caminho)
            continue
        if modo == "000000":
            _apagar(projeto, destino)
        else:
            _gravar(destino, _git(gitdir, projeto, "cat-file", "blob", sha), 0o777 if modo == "100755" else 0o666)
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


def _aplicar(gitdir, projeto, estado, retomando=False):
    mexidos = _levar(gitdir, projeto, estado["nosso"], estado["junta"], retomando)
    if estado["marcados"] or estado["inteiros"]:
        _anotar(gitdir, dict(estado, aplicada=True))
    else:
        _git(gitdir, projeto, "update-ref", REF_MAIN, estado["junta"], estado["nosso"] or "")
        _esquecer(gitdir, projeto)
    return mexidos


def comecar(gitdir, projeto, nosso, deles, junta, marcados=(), inteiros=()):
    """Anota a chegada e a leva ao projeto. No avanço simples, `junta` é o próprio commit do servidor. Sem arquivo
    para a pessoa olhar, o ramo já anda; com algum, espera o salvar."""
    estado = {"nosso": nosso, "deles": deles, "junta": junta, "marcados": list(marcados),
              "inteiros": list(inteiros), "aplicada": False}
    _git(gitdir, projeto, "update-ref", REF_JUNCAO, junta)
    _anotar(gitdir, estado)
    _aplicar(gitdir, projeto, estado)


def pendente(gitdir, projeto):
    """A junção que espera a pessoa, ou None. O que parou no meio é terminado aqui."""
    estado = ler(gitdir)
    if not estado:
        return None
    head = _git(gitdir, projeto, "rev-parse", "--verify", "-q", "HEAD", aceita=(0, 1)).decode("ascii").strip()
    if head != (estado["nosso"] or ""):  # o ramo já andou: terminou antes de a anotação sair
        _esquecer(gitdir, projeto)
    elif estado.get("desistindo"):
        desistir(gitdir, projeto, estado)
        print("Terminei de desistir da junção, que tinha parado no meio.")
    elif not estado["aplicada"]:
        mexidos = _aplicar(gitdir, projeto, estado, retomando=True)
        print("Terminei o que tinha parado no meio.")
        for caminho in mexidos:
            print(f"{caminho}: ficou como você deixou depois da parada, e a versão que chegava está no histórico.")
    return ler(gitdir)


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
                    sobras.append(f"{caminho}, linha {n}")
                    break
    return sobras


def _ficaram_inteiros(gitdir, estado):
    linhas = [f"{c}: mudou nos dois lados; ficou a sua versão; a do servidor está em "
              f"{_copia(gitdir, estado['deles'], c)}" for c in estado["inteiros"]]
    return linhas + ["Se quiser algo de lá, traga para o arquivo."] if linhas else []


def explicar(gitdir, estado):
    """O que a pessoa faz quando os dois lados mudaram a mesma coisa."""
    if estado["marcados"]:
        print(f'O mesmo trecho mudou nos dois lados. Ficaram as duas versões, marcadas como "{SUA}" e '
              f'"{DO_SERVIDOR}", em:')
        for caminho in estado["marcados"]:
            print("  " + caminho)
        print("Deixe o que vale e apague as marcas; se você pedir, o assistente faz isso.")
    for linha in _ficaram_inteiros(gitdir, estado):
        print(linha)
    print("Depois:")
    print(f"  {P.AMBIENTE} salvar")
    print(f"  {P.AMBIENTE} enviar")
    print(f"Para voltar ao que era antes: {P.AMBIENTE} receber --desistir")


def o_que_falta(gitdir, projeto, estado):
    """As linhas que dizem o que falta para terminar a junção."""
    if not estado["aplicada"]:
        return [f"Ela parou no meio: rode `{P.AMBIENTE} receber` para terminar."]
    sobras = marcas(gitdir, projeto, estado)
    linhas = ["Ainda há marca da junção em:", *("  " + s for s in sobras)] if sobras else []
    linhas += _ficaram_inteiros(gitdir, estado)
    if sobras:
        linhas.append(f"Deixe o que vale, apague as marcas e rode `{P.AMBIENTE} salvar`.")
    elif estado["inteiros"]:
        linhas.append(f"Para terminar a junção, rode `{P.AMBIENTE} salvar`.")
    else:
        linhas.append(f"As marcas já saíram: rode `{P.AMBIENTE} salvar` para terminar a junção.")
    return linhas + [f"Para voltar ao que era antes: {P.AMBIENTE} receber --desistir"]


def concluir(gitdir, projeto, estado):
    """Fecha a junção com o que está no índice, já com as resoluções."""
    arvore = _sha(_git(gitdir, projeto, "write-tree"))
    commit = _commit(gitdir, projeto, arvore, (estado["nosso"], estado["deles"]))
    _git(gitdir, projeto, "update-ref", REF_MAIN, commit, estado["nosso"])
    _esquecer(gitdir, projeto)


def desistir(gitdir, projeto, estado):
    """Volta o projeto ao commit de antes. O que a pessoa escreveu depois da junção vai para uma pasta dela em
    prumo/desistido; devolve a pasta e os caminhos."""
    _anotar(gitdir, dict(estado, desistindo=True))  # parado no meio, o comando seguinte termina de desistir
    pasta = os.path.join(gitdir, PASTA_DESISTIDO, estado["junta"][:12])
    guardados = []
    for _, _, sha_antes, sha, caminho in diferencas(gitdir, projeto, estado["nosso"], estado["junta"]):
        arquivo = os.path.join(projeto, caminho)
        if os.path.isfile(arquivo) and not any(_tem(gitdir, projeto, caminho, x) for x in (sha_antes, sha)):
            with open(arquivo, "rb") as f:
                _gravar(os.path.join(pasta, caminho), f.read())
            guardados.append(caminho)
    _levar(gitdir, projeto, estado["junta"], estado["nosso"])
    _esquecer(gitdir, projeto)
    return pasta, guardados
