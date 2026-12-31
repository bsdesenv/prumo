"""O que o git sabe de cada tarefa: quando terminou, quem fez, os commits e o que os outros branches já mostram.

`ler(lugar, planos)` não vai à rede. `planos` são os "plano" que o plano.ler devolve, sem mudança. Devolve:

commits    os commits do código, deste branch, dos outros daqui e do servidor, sem os de junção, do mais novo ao
           mais antigo: [{"sha", "quando", "pessoa", "assunto", "plano", "tarefa", "tarefas", "frente"}]. `plano`
           é o id, ou "" quando não se sabe; `tarefas` são as que o commit cita, ligadas a um plano ou não, e
           `tarefa`, a primeira ligada a `plano`, ou ""; `frente` é o número do rodapé Frente, ou None.
tarefas    {(id do plano, id da tarefa): {"estado", "inicio", "inicioFonte", "fim", "fimFonte", "quem",
           "commits"}}, uma entrada por tarefa dos `planos`, com os campos e os formatos do Retrato. `estado` é o
           que vale, já juntando o arquivo e os branches: quem lê usa no lugar do estado do arquivo, quando não é "".
           `commits` são os sha, do mais novo ao mais antigo.
mudancas   o que a história dos planos mostra que mudou, do mais novo ao mais antigo: [{"quando", "pessoa",
           "plano", "tarefa", "estado", "ref"}]. Com `tarefa` e `estado` "", é o plano que nasceu.
autores    quem commitou cada linha de recado: {(tipo, id do recado): nome}, em que tipo é "recado", "mesmo caso"
           ou "fechado".
buscado    a hora da última busca no servidor que deu certo, ou "".
limites    [{"onde", "texto"}]

`buscar(lugar)` é a única ida à rede: `git fetch`, só nas referências remotas. Devolve `(deu certo, frase)`.

De onde sai cada coisa: a marca da tarefa vem da história do repositório em que os planos moram; o commit do
código, sempre do projeto. Vale o estado mais adiantado entre as mudanças que nenhuma outra, mais nova e na mesma
linha de commits, desfez. A hora do fim é a do commit que marcou a tarefa como concluída e, sem ele, a do último
commit dela.
"""
import os
import re
from concurrent.futures import ThreadPoolExecutor

from . import contrato, fatos
from .lugar import PASTAS_DE_PLANOS
from .plano import ESTADOS_DO_VALIDADOR, RE_COM, RE_TAREFA

# Menos que os 10 s que a pessoa espera, contando o que o resto do comando gasta
PRAZO_DA_BUSCA = 9
# O mapa que viaja com o projeto, publicado pelo ambiente. É o ContratoAmbiente.MAPA_TAREFAS do instalador, que o
# painel não importa: ele só usa o próprio contrato, e lugar.py repete os caminhos do mesmo jeito.
MAPA_DO_PROJETO = "docs/plans/mapa-tarefas.tsv"
CAMPOS = ("%H", "%P", "%at", "%aI", "%an", "%D", "%s", "%(trailers:key=Plano,valueonly,separator=%x2C)",
          "%(trailers:key=Frente,valueonly,separator=%x2C)", "%(trailers:key=Codigo-HEAD,valueonly,separator=%x2C)")
NOMES = ("sha", "pais", "ordem", "quando", "pessoa", "refs", "assunto", "plano", "frente", "codigo")
RE_MARCA = re.compile(r"\[([a-z-]+)\][ \t\r]*$")
RE_CITADA = re.compile(r"\b%s\b" % fatos.TAREFA.pattern)
RE_NUMERO = re.compile(r"\b\d{6}(?:-\d+)?\b")
# Do diff, só o que se lê: o arquivo, se nasceu, quantas colunas de sinal o trecho tem e as linhas de tarefa e recado.
# A história dos planos tem megabytes, e olhar linha por linha custa mais que o resto junto.
RE_DIFF = re.compile(r"(?m)^(?:diff --.*/([^/\n]+)\.md$|(new file mode)|(@@+)|([ +-]+?)((?:###[ \t]|-[ \t]+\*\*).*))")
# Só os planos em si: o que há nas subpastas deles não tem tarefa, e o diff custaria à toa
SO_PLANOS = [":(glob)%s/*.md" % pasta for pasta in PASTAS_DE_PLANOS]
SEM_HISTORIA = {"onde": "história do git", "texto": "Não deu para ler a história do git: a hora, o autor e o commit "
                                                   "das tarefas podem faltar."}
INCOMPLETA = {"onde": "história do git", "texto": "Este clone não trouxe a história inteira: a hora e o autor de "
                                                 "tarefas antigas podem faltar."}
SEM_SERVIDOR = "Este projeto não tem servidor: não há o que buscar."
BUSCOU = "Busca no servidor feita."
NAO_BUSCOU = "Não deu para buscar no servidor. O painel mostra o que já estava neste computador."


def _revisoes(repo):
    remotas = ["--remotes=" + repo.remoto] if repo.remoto else []
    return ["--ignore-missing", "HEAD", "--branches"] + remotas


def _grafo(repo, limites):
    """Os commits, cada filho antes dos pais."""
    saida = repo.rodar("log", "--topo-order", "--format=%x1e" + "%x1f".join(CAMPOS), *_revisoes(repo), "--")
    if saida is None:
        if SEM_HISTORIA not in limites:
            limites.append(dict(SEM_HISTORIA))
        return []
    commits = []
    for bloco in saida.split("\x1e"):
        valores = bloco.strip("\n").split("\x1f")
        if len(valores) != len(NOMES):
            continue
        c = dict(zip(NOMES, valores))
        c["pais"], c["ordem"], c["quando"] = c["pais"].split(), int(c["ordem"] or 0), contrato.hora(c["quando"])
        commits.append(c)
    return commits


def _marcas(repo, grafo, limites):
    """Das pastas de planos: {(plano, tarefa): [(sha, estado, nasceu)]}, em que `nasceu` diz que o commit criou o
    arquivo; {plano: [sha que o criou]}; e quem pôs cada linha de recado, como (sha, tipo, id). Só dos commits do
    `grafo`: o que entra enquanto se lê fica para a próxima leitura."""
    no_grafo = {c["sha"] for c in grafo}
    pontos, nascimentos, recados = {}, {}, []
    saida = repo.rodar("log", "--topo-order", "--full-history", "-p", "-c", "-U0", "--no-renames", "--no-ext-diff",
                       "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "--format=%x1e%H", *_revisoes(repo), "--",
                       *SO_PLANOS)
    if saida is None:
        if SEM_HISTORIA not in limites:
            limites.append(dict(SEM_HISTORIA))
        return pontos, nascimentos, recados
    for bloco in saida.split("\x1e"):
        sha, plano, colunas = bloco.split("\n", 1)[0], "", 1
        if sha not in no_grafo:
            continue
        novas, velhas, criados = set(), set(), set()
        for arquivo, nasceu, trecho, prefixo, texto in RE_DIFF.findall(bloco):
            if arquivo:
                plano, colunas = arquivo, 1
            elif nasceu:
                criados.add(plano)
            elif trecho:
                colunas = len(trecho) - 1
            elif len(prefixo) == colunas and ("+" in prefixo or "-" in prefixo):
                tarefa = RE_TAREFA.match(texto)
                marca = tarefa and RE_MARCA.search(texto)
                if marca and marca.group(1) in ESTADOS_DO_VALIDADOR:
                    lado = velhas if "-" in prefixo else novas
                    lado.add((plano, tarefa.group(1), ESTADOS_DO_VALIDADOR[marca.group(1)]))
                elif "-" not in prefixo:
                    recado = RE_COM.match(texto)
                    if recado:
                        recados.append((sha, recado.group(1) or "recado", recado.group(2)))
        for plano in criados:
            nascimentos.setdefault(plano, []).append(sha)
        # a linha que saiu e voltou com o mesmo estado (título mudado, bloco movido) não é mudança
        for plano, tarefa, estado in novas - velhas:
            pontos.setdefault((plano, tarefa), []).append((sha, estado, plano in criados))
    return pontos, nascimentos, recados


class _Linhagem:
    """Quem vem depois de quem, para os commits que mudaram marcas: um bit por commit, somado de filho para pai."""

    def __init__(self, commits, pontos):
        self.commits = {c["sha"]: c for c in commits}
        self.bit = {}
        for lista in pontos.values():
            for sha, _, _ in lista:
                self.bit.setdefault(sha, 1 << len(self.bit))
        self.depois, do_head, self.head = {}, set(), 0
        for c in commits:
            sha = c["sha"]
            if c["refs"].startswith("HEAD") or sha in do_head:
                do_head.update(c["pais"])
                self.head |= self.bit.get(sha, 0)
            meu = self.depois.get(sha, 0) | self.bit.get(sha, 0)
            for pai in c["pais"]:
                self.depois[pai] = self.depois.get(pai, 0) | meu

    def vivos(self, pontos, universo):
        """Os pontos do `universo` que nenhum commit posterior, com outro estado, desfez. O commit refeito por um
        rebase ou um cherry-pick tem o mesmo autor e a mesma hora do original, e os dois valem como um só."""
        depois = {}
        for sha, estado, _ in pontos:
            chave = self._copia(sha, estado)
            depois[chave] = depois.get(chave, 0) | self.depois.get(sha, 0)
        vivos = []
        for sha, estado, nasceu in pontos:
            outros = 0
            for s, e, _ in pontos:
                if e != estado:
                    outros |= self.bit[s]
            if self.bit[sha] & universo and not depois[self._copia(sha, estado)] & outros & universo:
                vivos.append((sha, estado, nasceu))
        return vivos

    def _copia(self, sha, estado):
        c = self.commits[sha]
        return c["ordem"], c["pessoa"], estado

    def primeiro(self, pontos):
        """O commit mais antigo que de fato marcou: o que criou o arquivo não diz quando foi, e o de junção repete
        o que veio de um lado. None sem nenhum."""
        marcaram = [self.commits[sha] for sha, _, nasceu in pontos if not nasceu and len(self.commits[sha]["pais"]) < 2]
        return min(marcaram, key=lambda c: c["ordem"], default=None)


def _mais_adiantado(estados):
    return max((e for e in estados if e), key=contrato.ESTADOS_TAREFA.index, default="")


def _resolver(linhagem, pontos, no_arquivo):
    """(estado que vale, pontos que o sustentam). O arquivo diferente do que o HEAD guarda é a mudança mais nova
    desta linha, ainda sem commit."""
    vivos = linhagem.vivos(pontos, -1)
    no_head = _mais_adiantado(e for _, e, _ in linhagem.vivos(pontos, linhagem.head))
    estados = []
    if no_arquivo and no_arquivo != no_head:
        estados.append(no_arquivo)
        if no_head:
            vivos = [p for p in vivos if not linhagem.bit[p[0]] & linhagem.head]
    return _mais_adiantado(estados + [e for _, e, _ in vivos]) or no_arquivo, vivos


def nomeado(planos, *nomes):
    """O único dos `planos` que atende por um dos `nomes`, pelo id inteiro ou pelo número dele; None sem nenhum ou
    com mais de um."""
    achados = []
    for plano in planos:
        numero = RE_NUMERO.match(plano["id"])
        if plano["id"] in nomes or numero and numero.group() in nomes:
            achados.append(plano)
    return achados[0] if len(achados) == 1 else None


def _rodape(commit):
    """O que o rodapé Plano do commit diz, sem pasta nem .md."""
    return re.sub(r"\.md$", "", os.path.basename(commit["plano"].split(",")[0].strip()))


def _dono(commit, planos, marcados):
    """O plano de uma tarefa citada no commit, entre os `planos` que a têm; None na dúvida. Vale o rodapé Plano; sem
    ele, o plano que o próprio commit marcou, o número do plano no assunto e, por fim, o número da tarefa, com o
    plano aberto na frente."""
    if _rodape(commit):
        return nomeado(planos, _rodape(commit))
    dito = (nomeado([p for p in planos if p["id"] in marcados], *marcados)
            or nomeado(planos, *RE_NUMERO.findall(commit["assunto"])))
    if dito or len(planos) == 1:
        return dito or planos[0]
    # o commit anterior ao plano não é dele
    dia = commit["quando"][:10]
    nascidos = [p for p in planos if p["data"] <= dia]
    escolha = [p for p in nascidos if p["estado"] in contrato.ABERTOS] or nascidos
    if len(escolha) != 1 or len(nascidos) > 1 and escolha[0]["data"] == dia:
        return None
    return escolha[0]


def _mapa(lugar):
    """{sha: [tarefas]} dos dois mapas, do mesmo formato (`<T-NNN>`, tabulação, `<sha>`): o local, que o post-commit
    grava quando a mensagem não cita a tarefa, e o que viaja com o projeto, na pasta principal de onde saem os planos,
    com as tarefas que a equipe concluiu. O que não é arquivo comum (falta, pasta ou FIFO) é pulado sem abrir,
    e a mesma linha nos dois não repete a tarefa."""
    mapa = {}
    for caminho in (os.path.join(lugar.comum, "prumo", "mapa"), os.path.join(lugar.principal, MAPA_DO_PROJETO)):
        if not os.path.isfile(caminho):
            continue
        try:
            with open(caminho, encoding="utf-8", errors="replace") as f:
                for linha in f:
                    tarefa, _, sha = linha.strip().partition("\t")
                    if fatos.TAREFA.fullmatch(tarefa):
                        lista = mapa.setdefault(sha, [])
                        if tarefa not in lista:
                            lista.append(tarefa)
        except OSError:
            pass
    return mapa


def _commits(lugar, grafo, planos, pontos):
    """Os commits do código, cada um com as tarefas que cita, e {(plano, tarefa): [commits]}."""
    mapa = _mapa(lugar)
    com_a_tarefa, marcados = {}, {}
    for plano in planos:
        for t in plano["tarefas"]:
            com_a_tarefa.setdefault(t["id"], []).append(plano)
    for (plano, tarefa), lista in pontos.items():
        for sha, _, _ in lista:
            marcados.setdefault((sha, tarefa), set()).add(plano)
    commits, ligados = [], {}
    for c in grafo:
        if len(c["pais"]) > 1:
            continue
        citadas = list(dict.fromkeys(RE_CITADA.findall(c["assunto"]) + mapa.get(c["sha"], [])))
        donos = {}
        for tarefa in citadas:
            dono = _dono(c, com_a_tarefa.get(tarefa, []), marcados.get((c["sha"], tarefa), ()))
            if dono:
                donos[tarefa] = dono["id"]
        principal = next(iter(donos.values()), "")
        if not principal and _rodape(c):
            principal = (nomeado(planos, _rodape(c)) or {}).get("id", "")
        frente = re.search(r"\.(\d+)$", c["frente"])
        novo = {"sha": c["sha"], "quando": c["quando"], "pessoa": c["pessoa"], "assunto": c["assunto"],
                "plano": principal, "tarefa": next((t for t, p in donos.items() if p == principal), ""),
                "tarefas": citadas, "frente": int(frente.group(1)) if frente else None, "ordem": c["ordem"]}
        commits.append(novo)
        for tarefa, plano in donos.items():
            ligados.setdefault((plano, tarefa), []).append(novo)
    return commits, ligados


def _ligar_pelo_salvar(commits, ligados, linhagem, pontos):
    """No ambiente à parte a mensagem do código é neutra, e o mapa não sai da máquina: o que liga o commit de outra
    pessoa é o `Codigo-HEAD` do salvar que marcou a tarefa. Só quando esse salvar concluiu uma tarefa só, o código
    andou desde o salvar anterior, e o commit é da mesma pessoa e não cita outra."""
    concluidas = {}
    for chave, lista in pontos.items():
        for sha, estado, nasceu in lista:
            if estado == "concluida" and not nasceu:
                concluidas.setdefault(sha, []).append(chave)
    codigo = {c["sha"]: c for c in commits}
    for sha, chaves in concluidas.items():
        salvar = linhagem.commits[sha]
        alvo = codigo.get(salvar["codigo"])
        antes = linhagem.commits.get((salvar["pais"] or [""])[0], {}).get("codigo")
        if (len(chaves) == 1 and alvo and not alvo["tarefas"] and alvo["pessoa"] == salvar["pessoa"]
                and antes != salvar["codigo"]):
            plano, tarefa = chaves[0]
            alvo.update(plano=plano, tarefa=tarefa, tarefas=[tarefa])
            ligados.setdefault(chaves[0], []).append(alvo)


def _tarefa(linhagem, pontos, no_arquivo, commits):
    estado, vivos = _resolver(linhagem, pontos, no_arquivo)
    commits = sorted(commits, key=lambda c: -c["ordem"])
    saida = {"estado": estado, "inicio": "", "inicioFonte": "", "fim": "", "fimFonte": "", "quem": "",
             "commits": [c["sha"] for c in commits]}
    if estado in ("andamento", "concluida"):
        # o começo vale até a tarefa voltar a pendente
        comecos = [p for p in linhagem.vivos([p for p in pontos if p[1] != "concluida"], -1) if p[1] == "andamento"]
        comeco = linhagem.primeiro(comecos)
        if comeco:
            saida.update(inicio=comeco["quando"], inicioFonte="historia")
    if estado == "concluida":
        marcou = linhagem.primeiro([p for p in vivos if p[1] == "concluida"])
        fim, fonte = (marcou, "historia") if marcou else (commits[0] if commits else None, "commit")
        if fim:
            saida.update(fim=fim["quando"], fimFonte=fonte, quem=fim["pessoa"])
    return saida


def _mudancas(linhagem, pontos, nascimentos, ids):
    mudancas = {}

    def somar(sha, plano, tarefa, estado):
        c = linhagem.commits[sha]
        mudancas[(c["ordem"], c["pessoa"], plano, tarefa, estado)] = {
            "quando": c["quando"], "pessoa": c["pessoa"], "plano": plano, "tarefa": tarefa, "estado": estado, "ref": sha}

    for (plano, tarefa), lista in pontos.items():
        if plano in ids:
            for sha, estado, nasceu in lista:
                if not nasceu and len(linhagem.commits[sha]["pais"]) < 2:
                    somar(sha, plano, tarefa, estado)
    for plano, shas in nascimentos.items():
        if plano in ids:
            somar(min(shas, key=lambda s: linhagem.commits[s]["ordem"]), plano, "", "")
    return [mudancas[k] for k in sorted(mudancas, reverse=True)]


def _fetch_head(lugar, repo):
    """Onde o git anota a última busca: na pasta dele e, numa segunda pasta de trabalho, também na de todas."""
    pastas = [repo.gitdir] if repo.gitdir else [lugar.gitdir, lugar.comum]
    return [os.path.join(p, "FETCH_HEAD") for p in dict.fromkeys(pastas)]


def _buscado(lugar, repo):
    """A hora do FETCH_HEAD. O vazio é o que sobra de uma busca que falhou, e não conta."""
    horas = []
    for arquivo in _fetch_head(lugar, repo):
        try:
            dados = os.stat(arquivo)
        except OSError:
            continue
        if dados.st_size:
            horas.append(dados.st_mtime)
    return contrato.hora(max(horas)) if horas else ""


def ler(lugar, planos):
    limites, commits, ligados, pontos, nascimentos, recados = [], [], {}, {}, {}, []
    dos_planos = lugar.repo_de("planos")
    codigo = _grafo(lugar.projeto, limites) if lugar.projeto else []
    grafo = codigo
    if dos_planos:
        if dos_planos is not lugar.projeto:
            grafo = _grafo(dos_planos, limites)
        pontos, nascimentos, recados = _marcas(dos_planos, grafo, limites) if grafo else ({}, {}, [])
    linhagem = _Linhagem(grafo if dos_planos else [], pontos)
    if lugar.projeto:
        commits, ligados = _commits(lugar, codigo, planos, pontos)
        if dos_planos and dos_planos is not lugar.projeto:
            _ligar_pelo_salvar(commits, ligados, linhagem, pontos)
        if os.path.isfile(os.path.join(lugar.comum, "shallow")):
            limites.append(dict(INCOMPLETA))
    tarefas = {}
    for plano in planos:
        for t in plano["tarefas"]:
            chave = (plano["id"], t["id"])
            tarefas[chave] = _tarefa(linhagem, pontos.get(chave, []), t["estado"], ligados.get(chave, []))
    autores = {}
    # do mais novo ao mais antigo: o que fica é quem pôs a linha primeiro
    for sha, tipo, recado in recados:
        if len(linhagem.commits[sha]["pais"]) < 2:
            autores[(tipo, recado)] = linhagem.commits[sha]["pessoa"]
    commits.sort(key=lambda c: -c["ordem"])
    for c in commits:
        del c["ordem"]
    repo = dos_planos or lugar.projeto
    return {"commits": commits, "tarefas": tarefas,
            "mudancas": _mudancas(linhagem, pontos, nascimentos, {p["id"] for p in planos}), "autores": autores,
            "buscado": _buscado(lugar, repo) if repo else "", "limites": limites}


def _trazer(lugar, repo):
    """Um `git fetch` que só escreve nas referências remotas. O que falha zera o FETCH_HEAD, e com ele a hora da
    última busca: o que havia volta para o lugar."""
    antes = []
    for arquivo in _fetch_head(lugar, repo):
        try:
            with open(arquivo, "rb") as f:
                antes.append((arquivo, f.read(), os.fstat(f.fileno())))
        except OSError:
            continue
    certo = repo.rodar("fetch", "--quiet", "--no-tags", "--no-recurse-submodules", "--refmap=", repo.remoto,
                       "+refs/heads/*:refs/remotes/%s/*" % repo.remoto, prazo=PRAZO_DA_BUSCA, rede=True) is not None
    if not certo:
        for arquivo, conteudo, dados in antes:
            try:
                with open(arquivo, "wb") as f:
                    f.write(conteudo)
                os.utime(arquivo, ns=(dados.st_atime_ns, dados.st_mtime_ns))
            except OSError:
                pass
    return certo


def buscar(lugar):
    repos = [r for r in (lugar.projeto, lugar.aparte) if r and r.remoto]
    if not repos:
        return True, SEM_SERVIDOR
    # ao mesmo tempo: com o servidor fora, a espera é uma só
    with ThreadPoolExecutor(len(repos)) as juntos:
        certo = all(list(juntos.map(lambda r: _trazer(lugar, r), repos)))
    return certo, BUSCOU if certo else NAO_BUSCOU
