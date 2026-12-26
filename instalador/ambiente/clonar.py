"""O clonar do prumo ambiente (AC-2309, AC-2318): traz o ambiente de um servidor para o projeto, sem pisar em nada.

Roda na raiz do projeto do segundo dev ou da segunda máquina. Clona sem árvore para o git-dir do sobreposto,
lê a ponte do último commit e confere tudo antes de escrever no projeto: a origem do código, o que o servidor
traz (só o que o kit.json recebido deixa entrar) e os arquivos que o projeto já tem (o diferente recusa, o
igual passa). Só então põe a árvore (read-tree e checkout-index sem -f, só dos que faltam), liga os dois
lados, aplica o exclude e a trava do projeto pelo planejar do instalador (o mesmo que o instalar usa, com as
respostas lidas do kit.json recebido, sem perguntar) e grava o host de onde clonou. O kit.json fica como veio:
o clonar não deixa nada por salvar. O arquivo do ambiente que está no git do código, e a pasta dele que aqui é
um link, recusam antes de qualquer coisa sair do lugar.

Em toda recusa, o que o clonar criou sai: o git-dir, a ligação e os arquivos que ele pôs. O que já existia
não se apaga: o repositório desligado que sobrou de antes muda de nome, ao lado, e o arquivo do projeto que
difere só sai do lugar com o guardar de quem chama (vai para ~/.prumo/guardados); numa falha, os dois voltam.
O sha da ponte só entra em comando depois de casar com ^[0-9a-f]{7,40}$, e a URL nunca é impressa.
"""

import contextlib
import json
import os
import shutil
import subprocess
import sys
import time

from instalador import problemas as P
from instalador import acoes as acoes_mod
from instalador import destinos as D
from instalador import git as git_do_kit
from instalador import respostas
from instalador import ui
from instalador.ambiente import do_codigo as G
from instalador.ambiente.guardados import Guardados, imprimivel, livre
from instalador.ambiente import pasta as A
from instalador.ambiente import sobreposto as S
from instalador.ambiente import varredura as V
from instalador.ambiente.vez import vez
from instalador.ambiente.contrato import ContratoAmbiente, VARIAVEIS_DO_PROJETO
from instalador.ambiente.ponte import SHA_RE, Ponte
from instalador.ambiente.varredura import endereco_colado, host_da_url
from instalador.borda.fonte import ler_manifesto

C = ContratoAmbiente
KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARQ_KIT_GIT = "spec/_fontes/kit.json"  # a grafia do git, que não segue o separador do sistema
REF_LOCAL = "refs/heads/" + C.RAMO
REF_REMOTA = f"refs/remotes/{C.REMOTO}/{C.RAMO}"
LOTE = 200  # caminhos por checkout-index: a linha de comando não cresce com o ambiente
LISTADOS = 20
NAO_E_AMBIENTE = "não é um ambiente do prumo"  # o instalar reconhece a recusa do endereço errado por estes dois
OUTRO_PROJETO = "não é o mesmo projeto"
NO_GIT = "estão no git do código"  # a recusa que já diz o que fazer e como rodar de novo


class _Recusa(S.ErroSobreposto):
    """A recusa, com o código de saída e o motivo. Quem a levanta já sabe que nada fica pela metade. É uma recusa do
    sobreposto: quem usa as funções daqui fora do clonar a apanha como as outras."""

    def __init__(self, codigo, texto):
        super().__init__(texto)
        self.codigo = codigo
        self.texto = texto


def _limpo(texto):
    """O texto que veio do servidor, sem caracteres de controle e com limite, para imprimir."""
    return imprimivel(texto)[:200]


def _env_limpo():
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def _git_do_projeto(projeto, *args):
    return subprocess.run(["git", "-C", projeto, *args], env=_env_limpo(), capture_output=True, text=True,
                          check=False)


def ler_recebido(bruto):
    """(destinos, trava, grupos) do texto de um kit.json que veio do servidor; _Recusa quando não é um ambiente."""
    try:
        dados = json.loads(bruto)
    except ValueError:
        dados = None
    git = dados.get("git") if isinstance(dados, dict) else None
    destinos = acoes_mod.destinos_validos(git.get("destinos")) if isinstance(git, dict) else None
    if destinos is None:
        raise _Recusa(C.SAIDA_RECUSADO, "o kit.json recebido não tem git.destinos válidos: "
                      + NAO_E_AMBIENTE)
    if D.APARTE not in destinos.values():
        raise _Recusa(C.SAIDA_RECUSADO, "o kit.json recebido não tem nenhum grupo à parte: "
                      + NAO_E_AMBIENTE)
    trava = git.get("trava") if isinstance(git.get("trava"), bool) else None
    manifesto = ler_manifesto(KIT) or {}
    return destinos, trava, manifesto.get("grupos") or D.GRUPOS_PADRAO


def lista_que_cresceu(gitdir, projeto, commit):
    """(destinos, trava, grupos) quando o kit.json que chega põe no repositório à parte um caminho que aqui ainda não
    vai; senão, None. Um grupo daqui não sai da lista, e o que saiu dela aqui não volta por um kit.json que a equipe
    não mudou."""
    igual = C.git_sobreposto(gitdir, projeto, "diff", "--quiet", "HEAD..." + commit, "--", ARQ_KIT_GIT)
    r = C.git_sobreposto(gitdir, projeto, "cat-file", "-p", f"{commit}:{ARQ_KIT_GIT}")
    if r.returncode or igual.returncode == 0:
        return None
    try:
        destinos, trava, grupos = ler_recebido(r.stdout)
        daqui = S.kit_salvo(projeto, gitdir)  # o kit.json de um branch antigo não diz o que é daqui
        if daqui is None:
            with open(os.path.join(projeto, ARQ_KIT_GIT), "rb") as f:
                daqui = f.read()
        destinos = dict(destinos, **{g: D.APARTE for g, v in ler_recebido(daqui)[0].items() if v == D.APARTE})
        cresce = set(D.caminhos_aparte(destinos, grupos)) - set(_lista_daqui(gitdir))
    except (_Recusa, OSError, ValueError):
        return None  # sem uma lista que se leia, vale a daqui
    return (destinos, trava, grupos) if cresce else None


def _lista_daqui(gitdir):
    """As linhas de prumo/caminhos."""
    try:
        with open(os.path.join(gitdir, C.ARQ_CAMINHOS), encoding="utf-8") as f:
            return [x.strip() for x in f if x.strip()]
    except OSError:
        return []


def completar_lista(gitdir, projeto, commit):
    """A chegada que aumentou a lista e parou no meio: o que o kit.json daqui e o do commit já põem à parte, e ainda
    não está na lista, passa a valer. O que só um deles diz é decisão que ainda não foi salva, ou já foi desfeita.
    E o kit.json que vale e devolve a spec ao projeto a tira da lista. Com o salvo no lugar do de um branch antigo, a
    lista não muda; sem kit.json na pasta porque o código deixou de guardá-lo, o salvo a completa, e o que falta volta."""
    r = C.git_sobreposto(gitdir, projeto, "cat-file", "-p", f"{commit}:{ARQ_KIT_GIT}")
    salvo = S.kit_deixado(projeto, gitdir)
    try:
        if salvo is None:
            with open(os.path.join(projeto, ARQ_KIT_GIT), "rb") as f:
                na_pasta = f.read()
        destinos, trava, grupos = ler_recebido(salvo or na_pasta)
        do_commit = destinos if salvo else ler_recebido(r.stdout)[0]
    except (_Recusa, OSError, ValueError):
        return
    dos_dois = {g: D.APARTE if do_commit.get(g) == destinos.get(g) == D.APARTE else D.MAQUINA for g in grupos}
    cresce = set(D.caminhos_aparte(dos_dois, grupos)) - set(_lista_daqui(gitdir))
    devolvida = S.tira_a_spec(projeto, gitdir)
    if (cresce or devolvida) and (salvo is not None or S.kit_salvo(projeto, gitdir) is None):
        aplicar_lista(gitdir, projeto, (destinos, trava, grupos))
        if salvo is not None:
            A.devolver(gitdir, projeto)
        if devolvida:
            print("Pelo kit.json, a spec agora é do projeto: ela saiu do ambiente à parte nesta cópia.")


def aplicar_lista(gitdir, projeto, nova):
    """A lista que cresceu passa a valer aqui: os caminhos do ambiente, o exclude e a trava do projeto. Diz o que
    entrou, porque pode ser o que o assistente roda."""
    if not nova:
        return
    destinos, trava, grupos = nova
    antes = [n for n in _lista_daqui(gitdir) if not n.startswith("!")]
    S.regravar(gitdir, destinos, grupos)
    aplicar_no_projeto(projeto, destinos, trava, grupos, lambda texto: print("aviso: " + texto))
    novos = [g for g in grupos if destinos.get(g) == D.APARTE
             and not all(V.permitido(c, antes, []) for c in grupos[g])]
    if novos:
        print("A equipe passou a guardar também " + " e ".join(D.ROTULOS_GRUPOS.get(g, g) for g in novos)
              + (", com ganchos e configurações que o assistente roda." if "agente" in novos else "."))


def no_git_do_codigo(projeto, caminhos):
    """Os caminhos que o git do código ainda versiona nesta cópia."""
    r = _git_do_projeto(projeto, "--literal-pathspecs", "ls-files", "-z", "--", *caminhos) if caminhos else None
    return sorted(filter(None, r.stdout.split("\0"))) if r and not r.returncode else []


def aplicar_no_projeto(real, destinos, trava, grupos, avisar):
    """O exclude e a trava do projeto, pelo planejar do instalador, com as respostas do kit.json recebido.
    Sem pergunta, e só estas duas etapas. O que o planejar deixa como pendência vira aviso."""
    manifesto = dict(ler_manifesto(KIT) or {})
    if not isinstance(manifesto.get("ignorar"), dict):
        manifesto["ignorar"] = {"time": [], "escolha": []}
    manifesto["grupos"] = grupos
    ctx = {"kit": KIT, "proj": real, "manifesto": manifesto, "git": respostas.raiz_git(real),
           "respostas": {"valor": {"destinos": destinos, "trava": trava}, "origem": {}}}
    acoes = git_do_kit.planejar(ctx, "ignorar")[0] + git_do_kit.planejar(ctx, "trava")[0]
    feito = acoes_mod.executar(acoes, real)
    if feito["falhou"]:
        raise _Recusa(C.SAIDA_RECUSADO, "não deu para aplicar o exclude e a trava no projeto: "
                      + "; ".join(f["texto"] for f in feito["falhou"]))
    for etapa in ("ignorar", "trava"):  # as pendências valem as da segunda chamada, como no instalar
        for pend in git_do_kit.planejar(ctx, etapa)[1]:
            avisar(pend["texto"])


class _Clonagem:
    """Uma execução do clonar. O estado é o que ela criou, para a recusa desfazer."""

    def __init__(self, projeto, url, saida, erro, guardar=None):
        self.projeto, self.url, self.saida, self.erro = projeto, url, saida, erro
        self.guardar = guardar  # pergunta se os arquivos diferentes podem ir para fora do projeto
        self.antigo, self.nao_enviadas = None, 0  # o repositório de antes, com o nome novo
        self.so_aqui = []  # o que só este projeto tem, quando não há quem pergunte
        self.real = os.path.realpath(projeto)
        self.meus = Guardados(self.real)  # o que sair do projeto
        self.gitdir = os.path.join(C.BASE, C.nome_do_sobreposto(projeto))
        self.criou_gitdir = False
        self.ligou = False
        self.escritos = []
        self.pastas_novas = []

    def dizer(self, texto):
        print(texto, file=self.saida)

    def avisar(self, texto):
        print("aviso: " + texto, file=self.saida)

    def sob(self, *args):
        """O git do sobreposto, na raiz do projeto (o caminho de um pathspec vale a partir dela)."""
        return C.git_sobreposto(self.gitdir, self.real, "-C", self.real, "-c", "core.bare=false", *args)

    def sem_url(self, texto):
        """O texto de uma saída do git sem a URL: ela pode levar credencial e nunca é impressa."""
        return (texto or "").replace(self.url, "<url>").strip()

    def exigir(self, r, motivo, codigo=C.SAIDA_RECUSADO):
        if r.returncode:
            raise _Recusa(codigo, f"{motivo}: {self.sem_url(r.stderr)}")

    # ---------------------------------------------------------------- o que se confere antes de escrever

    def preparar(self):
        r = _git_do_projeto(self.real, "rev-parse", "--show-toplevel")
        if r.returncode or os.path.realpath(r.stdout.strip()) != self.real:
            raise _Recusa(C.SAIDA_RECUSADO, f"{self.real} não é a raiz de um repositório git: rode o clonar na "
                          "raiz do projeto clonado da forja")
        if S.ligado(self.real):
            raise _Recusa(C.SAIDA_RECUSADO, f"este projeto já tem o repositório do ambiente ligado: rode `{P.AMBIENTE} "
                          "estado` para ver a situação; o prumo não troca um ambiente que já existe")

    def guardar_o_antigo(self):
        """O repositório que sobrou, desligado (como o remover deixa), muda de nome ao lado: nada se perde."""
        if not os.path.lexists(self.gitdir):
            return
        # quem o está trazendo agora ainda não o ligou: espera a vez dele, e olha a ligação de novo
        with vez(self.gitdir, self.real) if os.path.isdir(self.gitdir) else contextlib.nullcontext():
            self.preparar()
            destino = livre(f"{self.gitdir}-antigo-{time.strftime('%Y-%m-%d-%H%M%S')}")
            os.rename(self.gitdir, destino)
        self.antigo = destino
        r = C.git_sobreposto(destino, self.real, "rev-list", "--count", "HEAD", "--not", "--remotes")
        self.nao_enviadas = int(r.stdout.strip()) if r.returncode == 0 else 0

    def buscar(self, segurar):
        """init, remoto e fetch no git-dir novo, sem árvore. Servidor que não responde sai 4. segurar recebe a vez do
        git-dir, que o clonar mantém até o fim: o assistente roda o receber sozinho."""
        os.makedirs(C.BASE, exist_ok=True)
        self.guardar_o_antigo()
        self.criou_gitdir = True
        r = subprocess.run(["git", "init", "--bare", "-q", self.gitdir], env=_env_limpo(), capture_output=True,
                           text=True, check=False)
        self.exigir(r, "não deu para criar o repositório do ambiente")
        self.exigir(self.sob("symbolic-ref", "HEAD", REF_LOCAL), "não deu para pôr o ramo no repositório do ambiente")
        segurar(vez(self.gitdir, self.real))  # e grava, antes do checkout, que os bytes chegam como no servidor
        self.exigir(self.sob("remote", "add", C.REMOTO, self.url), "não deu para gravar o servidor")
        r = self.sob("fetch", "-q", "--no-tags", C.REMOTO)
        self.exigir(r, "o servidor não respondeu", C.SAIDA_SERVIDOR_FORA)
        topo = self.sob("rev-parse", "--verify", "-q", REF_REMOTA + "^{commit}")
        if topo.returncode or not topo.stdout.strip():
            raise _Recusa(C.SAIDA_RECUSADO, f"o servidor respondeu, mas não tem o ramo {C.RAMO}: "
                          + NAO_E_AMBIENTE)
        self.exigir(self.sob("update-ref", REF_LOCAL, topo.stdout.strip()), "não deu para criar o ramo local")
        self.exigir(self.sob("branch", "-q", f"--set-upstream-to={C.REMOTO}/{C.RAMO}", C.RAMO),
                    "não deu para ligar o ramo ao servidor")

    def no_codigo(self, caminho):
        """O git do projeto tem o caminho (ou algo dentro dele) nos commits ou no índice."""
        r = _git_do_projeto(self.real, "ls-files", "-z", "--", ":(literal)" + caminho)
        return r.returncode == 0 and bool(r.stdout)

    def conferir_prumo_proprio(self):
        """Quem instalou o prumo sozinho aqui tem um kit.json dele, fora do código: dizer isso logo vale mais que
        a lista de cada arquivo que difere."""
        meu = os.path.join(self.real, ARQ_KIT_GIT)
        if not os.path.isfile(meu) or self.no_codigo(ARQ_KIT_GIT):
            return
        r = self.sob("cat-file", "-p", f"{REF_LOCAL}:{ARQ_KIT_GIT}")
        with open(meu, encoding="utf-8", errors="replace") as f:
            igual = r.stdout == f.read()
        if r.returncode == 0 and not igual:
            raise _Recusa(C.SAIDA_RECUSADO, f"este projeto já tem o prumo instalado aqui. Rode `{P.NPX} remover`, "
                          f'depois `{P.NPX} instalar`, e escolha "Usar o ambiente da equipe"')

    def trailer(self, chave):
        r = self.sob("log", "-1", REF_LOCAL, f"--format=%(trailers:key={chave},valueonly)")
        linhas = [x.strip() for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []
        return linhas[0] if linhas else ""

    def conferir_ponte(self):
        """A origem do código: as duas existindo e diferindo recusa; faltando uma, só avisa. O sha da ponte só
        vale se casa o formato, e nunca entra em comando antes disso."""
        gravada, atual = self.trailer(C.TRAILER_ORIGEM), Ponte.codigo_origem(self.real)
        if gravada and atual and gravada != atual:
            raise _Recusa(C.SAIDA_RECUSADO, f"o ambiente é do código em {_limpo(gravada)}, e o origin deste "
                          f"projeto é {atual}: " + OUTRO_PROJETO)
        if not gravada or not atual:
            lado = "o ambiente não grava" if not gravada else "este projeto não tem"
            self.avisar(f"não deu para conferir que o ambiente é deste projeto: {lado} a origem do código; segue")
        head = self.trailer(C.TRAILER_HEAD)
        if not head:
            return
        if not SHA_RE.fullmatch(head):
            self.avisar("a ponte do último commit do ambiente (Codigo-HEAD) não é um sha: ignorada")
        elif _git_do_projeto(self.real, "cat-file", "-e", f"{head}^{{commit}}").returncode:
            self.avisar(f"o commit {head[:12]} do código, que o ambiente registra, não existe aqui: "
                        "baixe o código (`git fetch`) para conferir")

    def kit_recebido(self):
        """(destinos, trava, grupos) do kit.json que chega: o do ambiente, ou o do projeto quando a spec fica no
        projeto. Sem grupo à parte, não é um ambiente do prumo."""
        r = self.sob("cat-file", "-p", f"{REF_LOCAL}:{ARQ_KIT_GIT}")
        bruto = r.stdout if r.returncode == 0 else None
        caminho = os.path.join(self.real, ARQ_KIT_GIT)
        if bruto is None and os.path.isfile(caminho):
            with open(caminho, encoding="utf-8", errors="replace") as f:
                bruto = f.read()
        if bruto is None:
            raise _Recusa(C.SAIDA_RECUSADO, "sem spec/_fontes/kit.json no servidor nem no projeto: "
                          + NAO_E_AMBIENTE)
        return ler_recebido(bruto)

    def entradas(self, destinos, grupos):
        """As entradas (modo, sha, caminho) da árvore, já no índice. Arquivo fora do que o ambiente pode ter
        (a lista de prumo/caminhos do kit.json recebido) recusa: o servidor não põe código no projeto."""
        self.exigir(self.sob("read-tree", REF_LOCAL), "não deu para ler a árvore do ambiente")
        r = self.sob("ls-files", "-z", "--stage")
        self.exigir(r, "não deu para listar a árvore do ambiente")
        todas = []
        for registro in filter(None, r.stdout.split("\0")):
            meta, caminho = registro.split("\t", 1)
            modo, sha, _ = meta.split()
            todas.append((modo, sha, caminho))
        dentro = self.sob("ls-files", "-z", "--", *G.especificacao(D.caminhos_aparte(destinos, grupos)))
        self.exigir(dentro, "não deu para conferir os caminhos do ambiente")
        permitidos = set(dentro.stdout.split("\0"))
        arquivos = {c for modo, _, c in todas if modo in ("100644", "100755")}
        aparte = D.caminhos_aparte(destinos, grupos)
        todos = {c for _, _, c in todas}

        def ruim(modo, sha, c):
            if modo != "120000":
                return modo == "160000"
            destino = S.destino_do_link(c, self.sob("cat-file", "blob", sha).stdout)
            if destino is None or not V.permitido(destino, [n for n in aparte if not n.startswith("!")],
                                                  [n[1:] for n in aparte if n.startswith("!")]):
                return True
            if destino in arquivos:
                return False
            if destino in todos or any(n.startswith(destino + "/") for n in todos):  # outro link, ou uma pasta
                return True
            self.avisar(S.aviso_de_link(c, destino, self.real, self.gitdir))
            return False

        fora = [c for modo, sha, c in todas if c not in permitidos or ruim(modo, sha, c)]
        if fora:
            raise _Recusa(C.SAIDA_RECUSADO, "o servidor traz arquivo que o ambiente não pode ter (fora do que o "
                          "kit.json recebido manda ao repositório à parte):\n" + self.lista(fora))
        return todas

    def lista(self, caminhos):
        linhas = [f"  {_limpo(c)}" for c in caminhos[:LISTADOS]]
        if len(caminhos) > LISTADOS:
            linhas.append(f"  e mais {len(caminhos) - LISTADOS}")
        return "\n".join(linhas)

    def igual(self, modo, sha, destino):
        """O arquivo do projeto tem o conteúdo que o ambiente traz."""
        if modo == "160000":
            return os.path.isdir(destino)
        if modo == "120000":
            blob = self.sob("cat-file", "blob", sha)
            return os.path.islink(destino) and blob.returncode == 0 and os.readlink(destino) == blob.stdout
        if os.path.islink(destino) or not os.path.isfile(destino):
            return False
        r = self.sob("hash-object", "--no-filters", "--", destino)
        return r.returncode == 0 and r.stdout.strip() == sha

    def separar(self, todas):
        """(faltam, iguais, diferem): o que o checkout vai escrever, o que já está igual no projeto e o que existe
        com outro conteúdo."""
        faltam, iguais, diferem = [], [], []
        for modo, sha, caminho in todas:
            destino = os.path.join(self.real, caminho)
            pai = os.path.dirname(destino)
            while pai != self.real and not os.path.lexists(pai):
                pai = os.path.dirname(pai)
            if pai != self.real and not os.path.isdir(pai):
                diferem.append(caminho)  # um arquivo no lugar da pasta
            elif not os.path.lexists(destino):
                faltam.append(caminho)
            elif self.igual(modo, sha, destino):
                iguais.append(caminho)
            else:
                diferem.append(caminho)
        return faltam, iguais, diferem

    def conferir_links(self, todas, destinos, grupos):
        """A pasta do ambiente que aqui é um link: escrever por ela mexeria em outro lugar."""
        do_ambiente = {caminho for modo, _, caminho in todas if modo == "120000"}
        partes = [caminho.split("/") for _, _, caminho in todas]
        pais = {"/".join(p[:i]) for p in partes for i in range(1, len(p))}
        listados = [c.rstrip("/").split("/") for c in D.caminhos_aparte(destinos, grupos) if not c.startswith("!")]
        outros = {"/".join(p[:i]) for p in listados for i in range(1, len(p) + 1)}
        for pasta in sorted((pais | outros) - do_ambiente):
            caminho = os.path.join(self.real, pasta)
            if os.path.islink(caminho) and (pasta in pais or os.path.isdir(caminho)):
                raise _Recusa(C.SAIDA_RECUSADO, f"a pasta {_limpo(pasta)} daqui é um link para outro lugar, e o ambiente "
                              "da equipe guarda arquivos nela. Troque o link por uma pasta de verdade e rode de novo.")

    def conferir_git_do_codigo(self, destinos, grupos):
        """O que o git do código rastreia nas pastas do ambiente: sai dele antes, por quem usa."""
        achados = G.no_git(self.real, G.especificacao(D.caminhos_aparte(destinos, grupos)))
        if not achados:
            return
        lista = G.resumir(G.no_git(self.real), achados)
        raise _Recusa(C.SAIDA_RECUSADO, f"estes arquivos {NO_GIT}, e a equipe os guarda no ambiente à parte:\n"
                      + self.lista(lista) + "\n1. Atualize o código: git pull\n"
                      "2. Se eles continuarem no git, tire-os de lá (o arquivo fica no disco):\n"
                      f"     {G.comando(lista)}\n   e faça um commit.\n"
                      f"Depois, rode de novo:\n  {P.comando(P.NPX + ' instalar')}")

    def arquivos_so_daqui(self, destinos, grupos):
        """O que o próximo salvar levaria à equipe e ela não tem: a mesma conta do estado, antes do checkout."""
        self.exigir(self.sob("config", "--local", "core.bare", "false"), "não deu para ler o projeto")
        S.regravar(self.gitdir, destinos, grupos)  # só escreve no git-dir: o que entra e o que fica de fora
        return [os.fsdecode(n) for n in A.olhar(self.gitdir, self.real).novos]

    def no_lugar(self, caminho):
        """O que ocupa o caminho: o próprio arquivo, ou o arquivo solto onde o ambiente quer uma pasta."""
        parte = ""
        for nome in caminho.split("/"):
            parte = f"{parte}/{nome}" if parte else nome
            if not os.path.isdir(os.path.join(self.real, parte)):
                return parte
        return caminho

    def conferir_arquivos(self, todas, destinos, grupos):
        """(faltam, iguais). Sem o guardar de quem chama, o que difere recusa e o que só há aqui vira aviso; com
        ele, os dois saem do projeto depois do sim."""
        faltam, iguais, diferem = self.separar(todas)
        so_aqui = self.arquivos_so_daqui(destinos, grupos)
        if self.guardar is None:
            if diferem:
                raise _Recusa(C.SAIDA_RECUSADO, "o projeto tem arquivo do ambiente com conteúdo diferente, e o "
                              "prumo não passa por cima dele (mova-o, ou iguale-o ao do ambiente, e rode de novo):\n"
                              + self.lista(diferem))
            self.so_aqui = so_aqui
            return faltam, iguais
        ocupados = {self.no_lugar(c) for c in diferem} | set(so_aqui)
        if not ocupados:
            return faltam, iguais
        partes = {c: c.split("/") for c in ocupados}  # o que está dentro de outro da lista vai junto com ele
        ocupados = sorted(c for c, p in partes.items() if not ocupados & {"/".join(p[:i]) for i in range(1, len(p))})
        self.guardar([_limpo(c) for c in ocupados])  # quem não quer não volta daqui: a exceção desfaz tudo
        try:
            self.meus.levar(ocupados)
        except S.ErroSobreposto as e:  # o nome do arquivo sai inteiro
            raise _Recusa(C.SAIDA_RECUSADO, str(e)) from e
        return self.separar(todas)[:2]

    def devolver(self):
        """Os guardados voltam ao lugar, e o repositório de antes volta ao nome."""
        self.meus.devolver(self.erro)
        if self.antigo and not os.path.lexists(self.gitdir):
            os.rename(self.antigo, self.gitdir)

    # ---------------------------------------------------------------- o que se escreve

    def por_a_arvore(self, faltam):
        """checkout-index sem -f, só dos que faltam: o que existe fica como está, mesmo numa corrida."""
        for caminho in faltam:
            pai = os.path.dirname(os.path.join(self.real, caminho))
            novas = []
            while pai != self.real and not os.path.lexists(pai):
                novas.append(pai)
                pai = os.path.dirname(pai)
            self.pastas_novas.extend(novas)
        self.escritos.extend(os.path.join(self.real, c) for c in faltam)
        for i in range(0, len(faltam), LOTE):
            lote = faltam[i:i + LOTE]
            self.exigir(self.sob("checkout-index", "-u", "--", *lote), "não deu para pôr os arquivos do ambiente")
        self.sob("update-index", "-q", "--refresh")  # os iguais, que o checkout não tocou, saem do "mudado"

    def ligar(self, destinos, grupos):
        self.ligou = True
        try:
            gitdir = S.criar(self.real, destinos, grupos)
        except (S.ErroSobreposto, D.ErroDestinos) as e:
            raise _Recusa(C.SAIDA_RECUSADO, str(e)) from e
        if gitdir != self.gitdir:
            raise _Recusa(C.SAIDA_RECUSADO, "a ligação apontou para outro git-dir que o clonado")

    def gravar_host(self):
        """O host de onde clonou, numa linha só: o sobreposto e a varredura leem esse arquivo."""
        caminho = os.path.join(self.gitdir, C.ARQ_REMOTO_CONFIRMADO)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        host = host_da_url(self.url)
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(host + "\n")
        return host

    # ---------------------------------------------------------------- recusa e fim

    def desfazer(self):
        """Tira o que o clonar criou: os arquivos, as pastas novas, a ligação e o git-dir."""
        if self.ligou:
            try:
                S.desligar(self.real)
            except S.ErroSobreposto:
                pass
        for caminho in self.escritos:
            if os.path.isfile(caminho) or os.path.islink(caminho):
                os.remove(caminho)
        for pasta in sorted(set(self.pastas_novas), key=len, reverse=True):
            try:
                os.rmdir(pasta)
            except OSError:
                pass
        if self.criou_gitdir:
            shutil.rmtree(self.gitdir, ignore_errors=True)
        self.devolver()

    def executar(self):
        with contextlib.ExitStack() as pilha:  # a vez sai depois de tudo, também do que se desfaz
            return self._trazer(pilha.enter_context)

    def _trazer(self, segurar):
        try:
            self.preparar()
            self.buscar(segurar)
            self.conferir_ponte()
            self.conferir_prumo_proprio()
            destinos, trava, grupos = self.kit_recebido()
            todas = self.entradas(destinos, grupos)
            self.conferir_links(todas, destinos, grupos)
            self.conferir_git_do_codigo(destinos, grupos)
            faltam, iguais = self.conferir_arquivos(todas, destinos, grupos)
            self.por_a_arvore(faltam)
            self.ligar(destinos, grupos)
            host = self.gravar_host()
            aplicar_no_projeto(self.real, destinos, trava, grupos, self.avisar)  # por último: a trava num caminho que sumiu desligaria os hooks
        except _Recusa as r:
            self.desfazer()
            print("recusado: " + r.texto, file=self.erro)
            return r.codigo
        except (S.ErroSobreposto, D.ErroDestinos, OSError) as e:
            self.desfazer()
            print(f"recusado: {_limpo(e)}", file=self.erro)
            return C.SAIDA_RECUSADO
        except BaseException:  # Ctrl+C numa busca demorada: sem isto o git-dir fica e a próxima tentativa recusa
            self.desfazer()
            raise
        return self._contar(host, faltam, iguais)

    def _contar(self, host, faltam, iguais):
        self.dizer(f"Ambiente trazido de {host}: {ui.plural(len(faltam), 'arquivo novo', 'arquivos novos')}, "
                   f"{ui.plural(len(iguais), 'já igual', 'já iguais')}.")
        self.dizer(f"O histórico dele fica em {self.gitdir}, fora do projeto.")
        if self.antigo:
            resto = ""
            if self.nao_enviadas:
                resto = " (%s)" % ui.plural(self.nao_enviadas, "mudança dele não tinha sido enviada",
                                            "mudanças dele não tinham sido enviadas")
            self.dizer(f"O ambiente que este projeto tinha antes ficou guardado em {ui.curto(self.antigo)}{resto}")
        if self.meus.feitos:
            self.dizer(f"Os seus arquivos ficaram guardados em {ui.curto(self.meus.pasta)}")
            self.dizer("Para levar algum à equipe, copie-o de volta.")
        if self.so_aqui:
            self.avisar("estes arquivos só existem aqui, e o próximo salvar os leva à equipe:\n" + self.lista(self.so_aqui))
        return C.SAIDA_FEITO


class AmbienteClonar:
    """O subcomando clonar do prumo ambiente."""

    @staticmethod
    def clonar(projeto, url, saida=None, erro=None, guardar=None):
        """Clona o ambiente de url para o projeto e devolve o código de saída: 0 feito, 1 recusado, 2 uso
        inválido, 4 servidor fora. A saída e o erro padrão são os do processo no momento da chamada. guardar(caminhos)
        é quem pergunta, num terminal, se os arquivos diferentes podem sair do projeto; sem ele, recusa."""
        saida, erro = saida or sys.stdout, erro or sys.stderr
        url = endereco_colado(url)
        if not url or url.startswith("-"):
            print(f"uso: {P.AMBIENTE} clonar <url do servidor do ambiente>", file=erro)
            return C.SAIDA_USO
        if os.path.isdir(url):  # um servidor local dado por caminho relativo vale de qualquer pasta
            url = os.path.realpath(url)
        return _Clonagem(projeto, url, saida, erro, guardar).executar()


clonar = AmbienteClonar.clonar
