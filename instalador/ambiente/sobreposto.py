"""O sobreposto do prumo ambiente (AC-2303, AC-2311, AC-2318): o repositório à parte dos caminhos aparte.

O git-dir mora em ContratoAmbiente.BASE/<nome>, fora da árvore do projeto, e a árvore de trabalho é o próprio
projeto. A ligação fica dos dois lados, fora de qualquer árvore: prumo.ambiente no .git/config local do projeto,
e core.worktree, core.bare, status.showUntrackedFiles e prumo.projeto no git-dir. Nenhum .git novo entra na
pasta do projeto.

Só a biblioteca padrão, o contrato e os destinos. Todo git do sobreposto passa por
ContratoAmbiente.git_sobreposto; o git que lê a ligação do projeto roda sem as variáveis do git de um hook.
regravar copia os ganchos, a varredura e o segredos.py do pacote para o git-dir, com +x.
"""

import hashlib
import json
import os
import posixpath
import shlex
import shutil
import stat
import subprocess

from instalador import destinos as D
from instalador import problemas as P
from instalador.ambiente.contrato import ContratoAmbiente, VARIAVEIS_DO_PROJETO

C = ContratoAmbiente
AQUI = os.path.dirname(os.path.abspath(__file__))
GANCHOS = os.path.join(AQUI, "ganchos")
GANCHOS_COPIADOS = ("pre-commit", "pre-push")
VARREDURA = "varredura.py"
SEGREDOS = os.path.join(AQUI, os.pardir, os.pardir, "pecas", "scripts", "segredos.py")
ARQ_KIT = os.path.join("spec", "_fontes", "kit.json")
CHAVE_DESTINOS = "destinos"
CHAVE_RESUMO = "resumo"
MODO_EXECUTAVEL = 0o755
MODO_TEXTO = 0o644
SAIDA_SEM_CHAVE = 5  # git config --unset de uma chave que não existe
# Acima de todo .gitattributes (o da raiz do projeto também vale para o ambiente): disco e histórico têm os mesmos bytes.
ATRIBUTOS = ("* -text -ident !eol !filter !merge !working-tree-encoding !conflict-marker-size\n"
             "docs/plans/mapa-tarefas.tsv merge=union\n")
ARQ_REFEITO = "prumo/historico-refeito"
HISTORICO_REFEITO = (
    "o histórico do servidor foi refeito por fora. Não juntei, para não trazer de volta o que alguém tirou; fale com "
    "quem cuida do servidor. Nada mudou no projeto. Se o time combinou ficar com o que está no servidor, siga "
    "\"Servidor com o histórico refeito\" em https://github.com/bsdesenv/prumo/blob/main/docs/DOCUMENTACAO.md")


class ErroSobreposto(ValueError):
    """O sobreposto recusado, com o motivo. Nada é gravado depois do ponto de recusa."""


def _env_limpo():
    """O ambiente do processo sem as variáveis do git do projeto (um hook as traz). O os.environ não muda."""
    return {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}


def _git_do_projeto(projeto, *args):
    """Roda o git na pasta do projeto, com o ambiente limpo. Devolve o CompletedProcess."""
    return subprocess.run(["git", "-C", projeto, *args], env=_env_limpo(), capture_output=True, text=True,
                          check=False)


def _conferir(r, motivo):
    """Levanta ErroSobreposto com o motivo e a saída do git, quando o comando falhou."""
    if r.returncode:
        raise ErroSobreposto(f"{motivo}: {r.stderr.strip()}")


def _e_raiz_git(projeto):
    """True quando a pasta é a raiz do próprio repositório: a ligação mora no .git/config dela."""
    r = _git_do_projeto(projeto, "rev-parse", "--show-toplevel")
    return r.returncode == 0 and os.path.realpath(r.stdout.strip()) == os.path.realpath(projeto)


def _tem_head(gitdir):
    """True quando o git-dir já foi iniciado (há HEAD)."""
    return os.path.isfile(os.path.join(gitdir, "HEAD"))


def ligado(projeto):
    """O git-dir que o projeto aponta (prumo.ambiente no .git/config local), ou None. Sem o git na máquina, None: a
    primeira tela do instalar pergunta por ele antes de a pessoa saber que o git falta."""
    if not shutil.which("git") or not _e_raiz_git(projeto):
        return None
    r = _git_do_projeto(projeto, "config", "--local", "--get", C.CHAVE_AMBIENTE)
    valor = r.stdout.strip()
    return valor if r.returncode == 0 and valor else None


def _escrever(caminho, dados, modo=None):
    """Grava os bytes por troca de arquivo (tmp e os.replace), sem deixar o arquivo pela metade. Sem modo,
    mantém o do arquivo que já existe, ou 0644."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    if modo is None:
        modo = stat.S_IMODE(os.stat(caminho).st_mode) if os.path.exists(caminho) else MODO_TEXTO
    tmp = f"{caminho}.{os.getpid()}.tmp"  # um por processo: o estado grava sem a vez
    with open(tmp, "wb") as f:
        f.write(dados)
    os.chmod(tmp, modo)
    os.replace(tmp, caminho)


def _copiar(origem, destino):
    """Copia um gancho ou a varredura ao git-dir, executável."""
    with open(origem, "rb") as f:
        _escrever(destino, f.read(), MODO_EXECUTAVEL)


def _iniciar(gitdir, real):
    """Cria o git-dir vazio e aponta o HEAD para o ramo do sobreposto. Só roda quando não há HEAD."""
    os.makedirs(os.path.dirname(gitdir), exist_ok=True)
    r = subprocess.run(["git", "init", "--bare", "-q", gitdir], env=_env_limpo(), capture_output=True,
                       text=True, check=False)
    _conferir(r, "não deu para criar o repositório do ambiente")
    _conferir(C.git_sobreposto(gitdir, real, "symbolic-ref", "HEAD", "refs/heads/" + C.RAMO),
              "não deu para pôr o ramo no repositório do ambiente")


def _configurar(gitdir, real):
    """A ligação do lado do sobreposto. Chamado de novo, confere e conserta (o projeto que mudou de pasta)."""
    ajustes = (("core.bare", "false"), ("core.worktree", real), ("status.showUntrackedFiles", "no"),
               (C.CHAVE_PROJETO, real))
    for chave, valor in ajustes:
        _conferir(C.git_sobreposto(gitdir, real, "config", "--local", chave, valor), f"{chave} não gravou")


def _pasta_principal(real):
    """O caminho da primeira entrada `worktree` do git worktree list da pasta, pelo realpath; "" quando o git falha.
    Numa worktree é a pasta principal do projeto; num repositório bare, o próprio bare, que não tem ligação."""
    r = _git_do_projeto(real, "worktree", "list", "--porcelain")
    for linha in (r.stdout.splitlines() if r.returncode == 0 else []):
        if linha.startswith("worktree "):
            return os.path.realpath(linha[len("worktree "):])
    return ""


def _e_worktree_de(real, dona):
    """True quando as duas pastas leem o mesmo .git/config: uma é worktree da outra. Não usa --path-format, que pede
    um git novo: a saída é relativa à pasta, e por isso junta com ela."""
    def comum(pasta):
        r = _git_do_projeto(pasta, "rev-parse", "--git-common-dir")
        return os.path.realpath(os.path.join(pasta, r.stdout.strip())) if r.returncode == 0 else ""
    return bool(comum(real)) and comum(real) == comum(dona)


def outra_pasta(gitdir, real):
    """A pasta a que o ambiente obedece, quando não é `real`; senão, None. Vale a pasta gravada no git-dir enquanto
    ela existe. Se sumiu, ou se o próprio git-dir sumiu, vale a pasta principal do git do código: a worktree de um
    projeto que mudou de lugar obedece à pasta nova. Só conta a pasta que ainda aponta para este git-dir."""
    gravada = C.git_sobreposto(gitdir, real, "config", "--get", C.CHAVE_PROJETO).stdout.strip()
    dona = os.path.realpath(gravada) if gravada else ""
    if dona == real or (not dona and _tem_head(gitdir)):
        return None
    candidato = dona if os.path.isdir(dona) else _pasta_principal(real)
    if candidato and candidato != real and os.path.isdir(candidato) and ligado(candidato) == gitdir:
        return candidato
    return None


def uma_pasta_so(dona):
    """O texto único da recusa e do alerta: a pasta do ambiente, e como se faz uma segunda cópia."""
    return (f"o ambiente deste projeto obedece a uma pasta só, e ela é {dona}. Salve, receba e envie por lá. "
            "Para uma segunda cópia com o ambiente, faça um `git clone` do projeto noutra pasta e, nela, rode "
            f"`{P.AMBIENTE} clonar <endereço>`.")


def recusar_outra_pasta(gitdir, real, so_worktree=False):
    """Levanta ErroSobreposto quando o ambiente obedece a outra pasta. Com so_worktree, só recusa a worktree dela: a
    cópia feita com cp -R segue criando o ambiente dela."""
    dona = outra_pasta(gitdir, real)
    if dona and (not so_worktree or _e_worktree_de(real, dona)):
        raise ErroSobreposto(uma_pasta_so(dona) + " Nada foi mudado.")


def _gitdir_para(projeto, real):
    """O git-dir do projeto: o que a ligação aponta, se ainda existe e não é de outra pasta viva; senão, o do nome."""
    antigo = ligado(projeto)
    if antigo and _tem_head(antigo) and not outra_pasta(antigo, real):
        return antigo
    return os.path.join(C.BASE, C.nome_do_sobreposto(projeto))


def garantir_bytes(gitdir, projeto):
    """O ambiente guarda cada arquivo byte a byte: nem fim de linha, nem filtro, de ninguém."""
    caminho = os.path.join(gitdir, "info", "attributes")
    dados = ATRIBUTOS.encode("ascii")
    if os.path.isfile(caminho):
        with open(caminho, "rb") as f:
            if f.read() == dados:
                return
    # o índice diria "igual" pela hora e pelo tamanho: refeito do último commit, compara os bytes
    if C.git_sobreposto(gitdir, projeto, "diff-index", "--cached", "--quiet", "HEAD").returncode == 0:
        C.git_sobreposto(gitdir, projeto, "read-tree", "HEAD")
    _escrever(caminho, dados, MODO_TEXTO)


def legivel(caminho):
    """O nome para imprimir: o byte que não é UTF-8 e o caractere de controle saem escapados."""
    texto = os.fsencode(caminho).decode("utf-8", "backslashreplace")
    return "".join(x if x.isprintable() else repr(x)[1:-1] for x in texto)


FORMA = "<arquivo ou pasta>"  # o que um comando pronto leva no lugar dos nomes que ele não pode levar


def argumentos(nomes):
    """Os nomes como vão num comando pronto para copiar, o que tem espaço ou sinal entre aspas. Com um que a tela
    mostra diferente do que é, vai a FORMA: o copiado pegaria outro arquivo, ou nenhum."""
    if any(legivel(n) != n for n in nomes):
        return FORMA
    aspas = (lambda n: '"%s"' % n if " " in n else n) if os.name == "nt" else shlex.quote
    return " ".join(map(aspas, nomes))


def destino_do_link(caminho, alvo):
    """Onde o link cai dentro do projeto, ou None: alvo absoluto, que sai dele, ou com ".." depois de um nome, que o
    sistema resolveria por onde o nome levar."""
    partes = alvo.split("/")
    while partes and partes[0] in ("..", "."):
        partes = partes[1:]
    destino = posixpath.normpath(posixpath.join(posixpath.dirname(caminho), alvo))
    fora = not alvo or alvo.startswith("/") or ".." in partes or destino == ".." or destino.startswith("../")
    return None if fora else destino


def link_ruim(caminho, alvo, arquivos):
    """Link só entra no ambiente se o alvo é relativo e cai num arquivo dele (`arquivos`, os comuns)."""
    return destino_do_link(caminho, alvo) not in arquivos


def no_indice(gitdir, projeto, caminho):
    """O arquivo está no índice do ambiente: o `salvar --apagar` o leva."""
    return C.git_sobreposto(gitdir, projeto, "ls-files", "--error-unmatch", "--", ":(literal)" + caminho).returncode == 0


def dica_de_apagar(caminho, projeto, gitdir, chega=False):
    """Quando o arquivo está no índice do ambiente, a frase que manda apagá-lo com o `salvar --apagar`; senão ''.
    `chega`: ele vem do servidor, e ainda não está no índice, mas vai estar quando a pessoa ler."""
    if not chega and not no_indice(gitdir, projeto, caminho):
        return ""
    return f" Para tirar do ambiente, rode `{P.AMBIENTE} salvar --apagar {argumentos([caminho])}`."


def aviso_de_link(caminho, destino, projeto, gitdir, chega=False):
    return (f"{legivel(caminho)} é um link para {legivel(destino)}, que não existe mais. Aponte-o para o "
            f"arquivo certo, ou apague-o, e rode `{P.AMBIENTE} salvar`."
            f"{dica_de_apagar(caminho, projeto, gitdir, chega)}")


def copiar_ganchos(gitdir):
    """Os dois ganchos, a varredura e a lista de segredos que ela lê, do pacote para o git-dir."""
    for nome in GANCHOS_COPIADOS:
        _copiar(os.path.join(GANCHOS, nome), os.path.join(gitdir, "hooks", nome))
    # antes da varredura: interrompida no meio, a cópia não deixa uma varredura que importa o que não está lá
    _copiar(SEGREDOS, os.path.join(gitdir, "hooks", os.path.basename(SEGREDOS)))
    _copiar(os.path.join(AQUI, VARREDURA), os.path.join(gitdir, "hooks", VARREDURA))


def regravar(gitdir, destinos, grupos=None):
    """Põe de volta os ganchos, a varredura, o info/exclude e o prumo/caminhos do git-dir, a partir dos destinos."""
    grupos = grupos or D.GRUPOS_PADRAO
    negacoes = "\n".join(D.negacoes_sobreposto(destinos, grupos)) + "\n"
    caminhos = "\n".join(D.caminhos_aparte(destinos, grupos)) + "\n"
    copiar_ganchos(gitdir)
    _escrever(os.path.join(gitdir, "info", "exclude"), negacoes.encode("utf-8"), MODO_TEXTO)
    _escrever(os.path.join(gitdir, C.ARQ_CAMINHOS), caminhos.encode("utf-8"), MODO_TEXTO)
    _anotar(gitdir)


def _anotar(gitdir):
    """A cópia do código anotada, quando o git-dir já diz de que pasta é: o clonar regrava antes disso."""
    projeto = C.git_sobreposto(gitdir, gitdir, "config", "--get", C.CHAVE_PROJETO).stdout.strip()
    if projeto and os.path.isdir(projeto):
        from instalador.ambiente import pasta  # aqui dentro: a pasta carrega este módulo

        pasta.anotar(gitdir, projeto)


def regravar_com_o_novo(gitdir, projeto, destinos, grupos=None):
    """O regravar, e o que há sob as linhas que a lista ganhou entra no índice do ambiente: quem pôs o grupo à parte
    quer o que está na pasta, mesmo com a cópia ainda no código. Sem lista de antes, o primeiro salvar leva tudo."""
    grupos = grupos or D.GRUPOS_PADRAO
    lista = os.path.join(gitdir, C.ARQ_CAMINHOS)
    antes = None
    if os.path.isfile(lista):
        with open(lista, encoding="utf-8") as f:
            antes = f.read().splitlines()
    regravar(gitdir, destinos, grupos)
    garantir_bytes(gitdir, projeto)  # antes de pôr no índice: o ambiente guarda byte a byte
    agora = D.caminhos_aparte(destinos, grupos)
    ganhou = [c for c in agora if antes is not None and not c.startswith("!") and c not in antes]
    if ganhou:
        from instalador.ambiente import pasta  # aqui dentro: a pasta carrega este módulo

        pasta.incluir(gitdir, projeto, ganhou + [c for c in agora if c.startswith("!")])
        _anotar(gitdir)


def completar_regra(gitdir):
    """O ambiente criado com uma lista menor de D.SEMPRE_NA_MAQUINA ganha as linhas que faltam, no fim do
    info/exclude e do prumo/caminhos. Não lê o kit.json, que numa junção parada pode estar marcado."""
    for relativo, sinal in (("info/exclude", ""), (C.ARQ_CAMINHOS, "!")):
        caminho = os.path.join(gitdir, relativo)
        if not os.path.isfile(caminho):
            continue
        with open(caminho, "rb") as f:
            dados = f.read()
        tem = dados.splitlines()
        faltam = [linha for linha in ((sinal + s).encode("utf-8") for s in D.SEMPRE_NA_MAQUINA) if linha not in tem]
        if faltam:
            if dados and not dados.endswith(b"\n"):
                dados += b"\n"  # senão a primeira linha nova se cola na última da pessoa
            _escrever(caminho, dados + b"".join(linha + b"\n" for linha in faltam), MODO_TEXTO)


def criar(projeto, destinos, grupos=None):
    """Cria ou religa o sobreposto do projeto e devolve o git-dir. Idempotente: de novo, não recria o git-dir,
    confere e conserta a ligação (o projeto que mudou de pasta) e grava os ganchos de novo."""
    grupos = grupos or D.GRUPOS_PADRAO
    D.negacoes_sobreposto(destinos, grupos)  # valida antes de tocar em nada: levanta ErroDestinos
    real = os.path.realpath(projeto)
    if not _e_raiz_git(projeto):
        raise ErroSobreposto(f"{real} não é a raiz de um repositório git: a ligação do ambiente fica no "
                             ".git/config do projeto, então rode o git init nele antes")
    gitdir = _gitdir_para(projeto, real)
    if not _tem_head(gitdir):
        _iniciar(gitdir, real)
    _configurar(gitdir, real)
    regravar_com_o_novo(gitdir, real, destinos, grupos)
    _conferir(_git_do_projeto(projeto, "config", "--local", C.CHAVE_AMBIENTE, gitdir), "a ligação não gravou")
    return gitdir


def desligar(projeto):
    """Tira só a ligação do projeto (prumo.ambiente). O git-dir fica intacto."""
    if not _e_raiz_git(projeto):
        return
    r = _git_do_projeto(projeto, "config", "--local", "--unset", C.CHAVE_AMBIENTE)
    if r.returncode not in (0, SAIDA_SEM_CHAVE):
        raise ErroSobreposto(f"não deu para tirar a ligação: {r.stderr.strip()}")


def _host_confirmado(projeto):
    """O host do remoto confirmado (prumo/remoto-confirmado do git-dir ligado), ou None."""
    gitdir = ligado(projeto)
    if not gitdir:
        return None
    caminho = os.path.join(gitdir, C.ARQ_REMOTO_CONFIRMADO)
    if not os.path.isfile(caminho):
        return None
    with open(caminho, encoding="utf-8") as f:
        return f.read().strip() or None


def _ler_kit(bruto, caminho):
    """O kit.json como dicionário. Quem não lê não é sobrescrito: a recusa diz o caminho."""
    try:
        return json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise ErroSobreposto(f"{caminho} não lê como JSON: o resumo não foi gravado") from e


def _texto_do_kit(dados):
    return (json.dumps(dados, indent=1, ensure_ascii=False) + "\n").encode("utf-8")  # o formato do acoes.py


def _com_resumo(git, frase):
    """O bloco git com o resumo: no lugar, se já há; senão, logo depois de destinos. As outras chaves ficam."""
    if CHAVE_RESUMO in git:
        return {k: (frase if k == CHAVE_RESUMO else v) for k, v in git.items()}
    saida = {}
    for k, v in git.items():
        saida[k] = v
        if k == CHAVE_DESTINOS:
            saida[CHAVE_RESUMO] = frase
    return saida


def _bloco_git(bruto):
    """O bloco git do texto de um kit.json, ou {} quando não lê ou não tem o bloco."""
    try:
        dados = json.loads(bruto)
    except ValueError:
        return {}
    git = dados.get("git") if isinstance(dados, dict) else None
    return git if isinstance(git, dict) else {}


def coberto(gitdir, nome):
    """O caminho está na lista de agora (prumo/caminhos): é do ambiente. O índice ainda pode guardar o que saiu dela."""
    with open(os.path.join(gitdir, C.ARQ_CAMINHOS), encoding="utf-8") as f:
        return any(nome == c or nome.startswith(c.rstrip("/") + "/") for c in f.read().splitlines())


def gravar_escolha(projeto, destinos, do_ambiente=None):
    """A escolha que muda o destino de um grupo vai ao índice do ambiente na hora, com o kit.json que o instalar acabou
    de escrever: com a cópia dele ainda no código, o salvar o deixaria de fora, e o comando seguinte desfaria a escolha.
    A resposta que só repete a salva não grava nada. `do_ambiente` é o kit_salvo de antes de o instalar escrever: o da
    pasta tinha vindo do git do código, então a gravação parte do salvo, troca só os destinos e o resumo, e o da pasta
    fica de fora."""
    gitdir = ligado(projeto)
    real = os.path.realpath(projeto)
    nome = ARQ_KIT.replace(os.sep, "/")
    if not coberto(gitdir, nome) or not os.path.isfile(os.path.join(projeto, ARQ_KIT)):
        return
    from instalador.ambiente import pasta  # aqui dentro: a pasta carrega este módulo

    def git(*args, entrada=None):
        r = pasta.git(gitdir, real, *args, entrada=entrada)
        return pasta.ou_erro(r, "não deu para gravar a escolha no ambiente").stdout

    salvo = pasta.git(gitdir, real, "cat-file", "blob", ":" + nome)
    repete = salvo.returncode == 0 and _bloco_git(salvo.stdout).get(CHAVE_DESTINOS) == destinos
    if do_ambiente is not None:
        if not repete:
            dados = json.loads(do_ambiente)
            frase = D.resumo(destinos, D.GRUPOS_PADRAO, _host_confirmado(projeto))
            dados["git"] = _com_resumo(dict(dados["git"], **{CHAVE_DESTINOS: destinos}), frase)
            sha = git("hash-object", "-w", "--no-filters", "--stdin", entrada=_texto_do_kit(dados)).decode().strip()
            git("update-index", "--add", "--cacheinfo", f"100644,{sha},{nome}")
        pasta.recusar(gitdir, os.fsencode(nome))
    elif not repete:
        args = ("--literal-pathspecs", "add", "-f", "--", nome)
        git(*args)
        if gravar_resumo(projeto):  # o resumo acompanha os destinos, e vai junto
            git(*args)


def kit_salvo(projeto, gitdir=None):
    """O kit.json salvo no ambiente, em bytes, quando é ele que diz os grupos à parte: o da pasta falta, ou é cópia do
    git do código, pela conta do que o salvar deixa de fora. Senão, None, e vale o da pasta: sem ambiente, antes do
    primeiro salvar, com o salvo sem destinos, no dia a dia e quando a cópia é a que vale, porque a lista daqui já não
    tem o caminho dela (a escolha foi feita aqui) ou ela diz que a spec é do projeto e o código, depois de deixar de
    guardá-la, voltou a guardar (a equipe devolveu a spec). O salvo que o branch de agora já tinha antes da versão da
    pasta nem conta como cópia."""
    gitdir = gitdir or ligado(projeto)
    if not gitdir or not _tem_head(gitdir):
        return None
    from instalador.ambiente import do_codigo as G, pasta  # aqui dentro: os dois carregam este módulo

    real = os.path.realpath(projeto)
    nome = ARQ_KIT.replace(os.sep, "/")
    campos = pasta.git(gitdir, real, "ls-files", "-s", "--", ":(literal)" + nome).stdout.split()
    if len(campos) < 3 or campos[2] != b"0":
        return None
    modo, sha = campos[0].decode("ascii"), campos[1]
    try:
        with open(os.path.join(real, ARQ_KIT), "rb") as f:
            na_pasta = f.read()
    except OSError:
        na_pasta = None
    if na_pasta is not None and hashlib.sha1(b"blob %d\0" % len(na_pasta) + na_pasta).hexdigest().encode() == sha:
        return None  # o dia a dia: a pasta é o salvo, e basta uma pergunta ao git
    if outra_pasta(gitdir, real):
        return None  # a cópia da pasta começa o ambiente dela, e lê o dela
    salvo = pasta.git(gitdir, real, "cat-file", "blob", sha.decode("ascii")).stdout
    if not isinstance(_bloco_git(salvo).get(CHAVE_DESTINOS), dict):
        return None
    if na_pasta is None:
        return salvo
    chave = os.fsencode(nome)
    if not coberto(gitdir, nome) or chave not in pasta.do_codigo(gitdir, real, {chave: (modo, sha)}, [chave]):
        return None
    if _destinos_de(na_pasta).get("spec") == D.PROJETO and G.voltou_a_guardar(real, chave):
        return None
    return salvo


def _destinos_de(bruto):
    """Os destinos do texto de um kit.json, ou {}."""
    destinos = _bloco_git(bruto).get(CHAVE_DESTINOS)
    return destinos if isinstance(destinos, dict) else {}


def _destinos_da_pasta(projeto):
    try:
        with open(os.path.join(projeto, ARQ_KIT), "rb") as f:
            return _destinos_de(f.read())
    except OSError:
        return {}


def tira_a_spec(projeto, gitdir):
    """O kit.json da pasta não põe a spec à parte, e a lista daqui ainda a tem."""
    destinos = _destinos_da_pasta(projeto)
    return bool(destinos) and destinos.get("spec") != D.APARTE and coberto(gitdir, ARQ_KIT.replace(os.sep, "/"))


def kit_deixado(projeto, gitdir):
    """O kit_salvo, quando a pasta está sem kit.json porque o git do código deixou de guardá-lo no branch de agora."""
    from instalador.ambiente import do_codigo as G  # aqui dentro: ele carrega este módulo

    if os.path.lexists(os.path.join(projeto, ARQ_KIT)):
        return None
    chave = os.fsencode(ARQ_KIT.replace(os.sep, "/"))
    return kit_salvo(projeto, gitdir) if G.deixou_de_guardar(os.path.realpath(projeto), chave) else None


def o_que_fazer_com_o_kit(projeto, gitdir):
    """A frase para o kit.json que o salvar deixa de fora. Não oferece git rm: o que vai à parte se muda pelo instalar,
    com os grupos em que o da pasta difere do salvo já preenchidos. O --da-pasta só sai quando o da pasta deixa a spec
    no ambiente."""
    nome = ARQ_KIT.replace(os.sep, "/")
    salvo = C.git_sobreposto(gitdir, projeto, "cat-file", "-p", ":" + nome).stdout
    daqui, antes = _destinos_da_pasta(projeto), _destinos_de(salvo)
    trocas = " ".join(f"--destino {g}={daqui[g]}" for g in D.GRUPOS_PADRAO
                      if daqui.get(g) in (D.PROJETO, D.MAQUINA, D.APARTE) and daqui[g] != antes.get(g))
    frase = ("O que vai à parte segue o kit.json salvo no ambiente. Num branch antigo, volte ao seu branch. Se a equipe "
             f"mudou o que vai à parte, rode `{P.comando(P.NPX + ' instalar')} "
             f"{trocas or '--destino <grupo>=<destino>'}`.")
    if daqui.get("spec") == D.APARTE:
        frase += f" Se a versão certa é a da pasta, rode `{P.AMBIENTE} salvar --da-pasta {nome}`."
    return frase


def git_que_vale(projeto, gitdir=None):
    """O bloco git do kit.json que vale: o salvo no ambiente (kit_salvo) ou o da pasta. {} sem nenhum que leia."""
    salvo = kit_salvo(projeto, gitdir)
    if salvo is None:
        try:
            with open(os.path.join(projeto, ARQ_KIT), "rb") as f:
                salvo = f.read()
        except OSError:
            return {}
    return _bloco_git(salvo)


def gravar_resumo(projeto, renomear=False):
    """Reescreve só git.resumo do kit.json, a partir do git.destinos e do remoto confirmado. Sem kit.json, sem
    git.destinos (o legado) ou com o resumo que já confere, não toca no arquivo: outro nome para o mesmo servidor não
    regrava o que é de todos, salvo com `renomear`, quando quem o trocou foi a pessoa. O kit.json que veio do git do
    código também não se regrava. Devolve True quando gravou."""
    caminho = os.path.join(projeto, ARQ_KIT)
    if not os.path.isfile(caminho) or kit_salvo(projeto) is not None:
        return False
    with open(caminho, "rb") as f:
        bruto = f.read()
    if not bruto.strip():
        return False
    dados = _ler_kit(bruto, caminho)
    git = dados.get("git") if isinstance(dados, dict) else None
    if not isinstance(git, dict) or not isinstance(git.get(CHAVE_DESTINOS), dict):
        return False
    host = _host_confirmado(projeto)
    if not renomear and D.resumo_confere(git[CHAVE_DESTINOS], D.GRUPOS_PADRAO, host is not None, git.get(CHAVE_RESUMO)):
        return False
    frase = D.resumo(git[CHAVE_DESTINOS], D.GRUPOS_PADRAO, host)
    dados["git"] = _com_resumo(git, frase)
    novo = _texto_do_kit(dados)
    if novo == bruto:
        return False
    _escrever(caminho, novo)
    return True
