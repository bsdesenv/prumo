#!/usr/bin/env python3
"""Harness do instalador/tela/escolhas.py: as escolhas da atualização num worktree, com a pergunta trocada.

Prova que a escolha nova de versionar é oferecida num worktree (o .git é arquivo), e que o instalar chamado
pelo atualizar recebe --pelo-atualizar. A pergunta de sim ou não e o subprocess são trocados no módulo
escolhas, e o kit da carga é o deste repositório.

Prova também a troca de ambiente (AC-2105): o seletor oferece junto, spec e maquina; a prévia sai antes do sim,
diz que os arquivos saem do índice e que o commit aparece no histórico; só o sim chama o instalar com --ambiente;
sem terminal, a linha escolhas mostra o atalho ou o Personalizado. Prova também a troca de e para o atalho 4
(AC-2304), com o instalar de verdade num HOME isolado: a prévia diz o sobreposto que nasce, fica ou é religado
e o que sai do índice; do 4 para outro atalho o sobreposto fica intacto e desligado, e o grupo que volta ao
projeto sai do índice dele. Três mutações (a prévia removida, o aplicar
sem o sim, e a condição antiga do versionar) são feitas no código do módulo e têm de fazer a checagem falhar.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


_run = subprocess.run


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                   capture_output=True)


sys.path.insert(0, AQUI)
from instalador.borda import fonte  # noqa: E402
from instalador.tela import escolhas as _esc  # noqa: E402

fonte.usar(AQUI)  # o kit da carga: o atualizar faz o mesmo ao carregar, e o escolhas lê fonte.KIT
from instalador import terminal as _T  # noqa: E402
from instalador import destinos as D  # noqa: E402
from instalador.ambiente import sobreposto as S  # noqa: E402
from instalador.ambiente.contrato import ContratoAmbiente as C  # noqa: E402

JUNTO = {"spec": "projeto", "planos": "projeto", "agente": "projeto", "instrucoes": "projeto"}
MAQUINA = {"spec": "maquina", "planos": "maquina", "agente": "maquina", "instrucoes": "maquina"}
INSTALAR = os.path.join(fonte.KIT, "instalar.py")
PREVIA_CHAMADA = "    previa_da_troca("
PREVIA_MUDA = "saem do índice"
HISTORICO = "histórico do projeto"


def rodar(mod, escolhe, sim, gravado, proj, real=False):
    """Roda trocar_ambiente do módulo com o seletor, o sim e o instalar trocados. Devolve o que a tela mostrou,
    o que cada pergunta de sim ou não viu na tela até ali, as opções do seletor e as chamadas ao instalar. Com
    real, o instalar roda de verdade, sem terminal (só a etapa ignorar), e o que ele escreveu fica no projeto."""
    tela, perguntas, chamadas, opcoes = io.StringIO(), [], [], []

    def selecionar(titulo, ops, indice=0, **k):
        opcoes.extend(o["valor"] for o in ops)
        return escolhe

    def pergunta(texto, padrao):
        perguntas.append((texto, tela.getvalue()))
        return sim

    def run(cmd, *a, **k):
        if cmd[0] == "git":
            return _run(cmd, *a, **k)
        chamadas.append(cmd)
        if real:
            return _run(cmd + ["--etapa", "ignorar", "--sem-perguntas"], *a, stdin=subprocess.DEVNULL,
                        capture_output=True, text=True, **k)

    antigos = (_T.disponivel, _T.selecionar, _T.confirmar, mod.perguntar_sim_nao, subprocess.run)
    _T.disponivel = lambda *a, **k: True
    _T.selecionar = selecionar
    _T.confirmar = lambda texto, padrao=False, *a, **k: False
    mod.perguntar_sim_nao = pergunta
    subprocess.run = run
    try:
        with contextlib.redirect_stdout(tela):
            aplicou = mod.trocar_ambiente(proj, gravado)
    finally:
        _T.disponivel, _T.selecionar, _T.confirmar, mod.perguntar_sim_nao, subprocess.run = antigos
    return {"aplicou": aplicou, "tela": tela.getvalue(), "perguntas": perguntas, "chamadas": chamadas,
            "opcoes": opcoes}


def mutante(trecho, troca):
    """O módulo escolhas com um trecho trocado, compilado a partir do fonte: a mutação que a checagem tem de pegar."""
    src = open(_esc.__file__, encoding="utf-8").read()
    if src.count(trecho) != 1:
        falhas.append("mutação: o trecho não existe uma vez só no escolhas.py (" + trecho.strip()[:50] + ")")
        return None
    mod = types.ModuleType("escolhas_mutante")
    mod.__file__ = _esc.__file__
    exec(compile(src.replace(trecho, troca, 1), _esc.__file__, "exec"), mod.__dict__)
    return mod


def antes_do_sim_ok(r):
    """A prévia saiu antes da pergunta de sim, com o que muda: os arquivos saem do índice e o commit aparece no histórico."""
    return bool(r["perguntas"]) and PREVIA_MUDA in r["perguntas"][0][1] and HISTORICO in r["perguntas"][0][1]


def sim_aplica_ok(r, atalho, proj):
    return r["aplicou"] and r["chamadas"] == [[sys.executable, INSTALAR, "--projeto", proj, "--ambiente", atalho,
                                              "--pelo-atualizar"]]


def nao_chama_ok(r):
    return not r["aplicou"] and not any("--ambiente" in c for c in r["chamadas"])


# --- escolhas: num worktree, o .git é arquivo, e a escolha nova de versionar sai igual ---
with tempfile.TemporaryDirectory() as _tw:
    _base = os.path.join(_tw, "base")
    os.makedirs(_base)
    git(_base, "init", "-q")
    git(_base, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "i")
    _wt = os.path.join(_tw, "wt")
    git(_base, "worktree", "add", "-q", _wt, "-b", "ramo")
    _perguntas = []
    _sn = _esc.perguntar_sim_nao
    _esc.perguntar_sim_nao = lambda texto, padrao: _perguntas.append(texto) or False  # não: nada roda
    try:
        _esc.escolhas_na_atualizacao(_wt, {})
    finally:
        _esc.perguntar_sim_nao = _sn
    _chamadas = []
    _sn, _run_antigo = _esc.perguntar_sim_nao, _esc.subprocess.run
    _esc.perguntar_sim_nao = lambda texto, padrao: True
    _esc.subprocess.run = lambda cmd, *a, **k: _chamadas.append(cmd) if cmd[0] != "git" else _run_antigo(cmd, *a, **k)
    try:
        _esc.escolhas_na_atualizacao(_wt, {})
    finally:
        _esc.perguntar_sim_nao, _esc.subprocess.run = _sn, _run_antigo
    conferir("escolhas: o instalar chamado pelo atualizar recebe --pelo-atualizar, que cala a frase do agente",
             len(_chamadas) == 2 and all("--pelo-atualizar" in c for c in _chamadas))
    conferir("escolhas: num worktree, a escolha nova de versionar é oferecida",
             os.path.isfile(os.path.join(_wt, ".git")) and any(t.startswith("Escolha nova do kit: versionar") for t in _perguntas))

# --- a troca de ambiente: o seletor, a prévia antes do sim, só o sim aplica ---
with tempfile.TemporaryDirectory() as _tp:
    _proj = os.path.realpath(os.path.join(_tp, "proj"))
    os.makedirs(_proj)
    git(_proj, "init", "-q")
    git(_proj, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "i")
    _g_junto = {"git": {"destinos": dict(JUNTO), "fora": [], "mensagem": "kit"}}
    _g_maquina = {"git": {"destinos": dict(MAQUINA), "fora": [], "mensagem": "neutra"}}

    _r = rodar(_esc, "maquina", True, _g_junto, _proj)
    conferir("ambiente: o seletor oferece junto, spec, maquina e aparte",
             _r["opcoes"] == ["junto", "spec", "maquina", "aparte"])
    conferir("ambiente: a prévia sai antes do sim, dizendo que os arquivos saem do índice e o commit fica no histórico",
             antes_do_sim_ok(_r) and "Trocar o ambiente para Tudo só nesta máquina?" in _r["perguntas"][0][0])
    conferir("ambiente: com o sim, o instalar é chamado com --ambiente maquina e --pelo-atualizar",
             sim_aplica_ok(_r, "maquina", _proj))

    _r = rodar(_esc, "maquina", False, _g_junto, _proj)
    conferir("ambiente: com o não, nada é chamado", nao_chama_ok(_r) and antes_do_sim_ok(_r))

    _r = rodar(_esc, "junto", True, _g_junto, _proj)
    conferir("ambiente: sem troca (mesmo atalho), não há prévia, pergunta nem chamada",
             not _r["aplicou"] and _r["perguntas"] == [] and PREVIA_MUDA not in _r["tela"] and _r["chamadas"] == [])

    _r = rodar(_esc, "maquina", True, {"git": {"ignorar": "maquina"}}, _proj)
    conferir("ambiente: sem git.destinos gravado (escolha legada), o seletor não é oferecido",
             _r["opcoes"] == [] and _r["perguntas"] == [] and _r["chamadas"] == [] and not _r["aplicou"])

    _r = rodar(_esc, None, True, _g_junto, _proj)
    conferir("ambiente: Esc no seletor não muda nada", nao_chama_ok(_r) and _r["perguntas"] == [])

    _r = rodar(_esc, "junto", True, _g_maquina, _proj)
    conferir("ambiente: quando nada sai do projeto, a prévia diz isso e aplica com o sim",
             "Nenhum arquivo sai do projeto." in _r["tela"] and sim_aplica_ok(_r, "junto", _proj))

    # a linha escolhas, sem terminal: o atalho ou o Personalizado
    _linha = _esc.linha_escolhas(_proj, _g_junto)
    conferir("linha: com o ambiente junto, a linha diz o atalho", "escolhas  " in _linha and "Tudo junto com o projeto" in _linha)
    _spec = {"git": {"destinos": {"spec": "projeto", "planos": "projeto", "agente": "maquina", "instrucoes": "maquina"},
                     "fora": [], "mensagem": "kit"}}
    conferir("linha: com um ambiente que não é atalho, a linha diz Personalizado",
             "Personalizado: " in _esc.linha_escolhas(_proj, _spec))
    _legado = _esc.linha_escolhas(_proj, {"git": {"ignorar": "maquina"}})
    conferir("linha: kit.json legado (sem git.destinos) segue como estava: o ignorar e sem rótulo de ambiente",
             "ignorar maquina" in _legado and "Personalizado" not in _legado and "Tudo" not in _legado)

    # a pergunta legada do versionar não sai com git.destinos gravado: a escolha por grupo manda, e nada é chamado
    def atualizar(mod):
        perguntas, chamadas = [], []

        def pergunta(texto, padrao):
            perguntas.append(texto)
            return texto.startswith("Escolha nova do kit: versionar")  # se a legada saísse, o sim chamaria o instalar

        def run(cmd, *a, **k):
            if cmd[0] == "git":
                return _run(cmd, *a, **k)
            chamadas.append(cmd)

        antigos = (_T.disponivel, mod.perguntar_sim_nao, subprocess.run)
        _T.disponivel = lambda *a, **k: False  # sem seletor: a troca de ambiente não pergunta e devolve False
        mod.perguntar_sim_nao = pergunta
        subprocess.run = run
        try:
            mod.escolhas_na_atualizacao(_proj, _g_junto)
        finally:
            _T.disponivel, mod.perguntar_sim_nao, subprocess.run = antigos
        return perguntas, chamadas

    _perg, _cham = atualizar(_esc)
    conferir("atualização: com git.destinos gravado e sem troca, a pergunta legada do versionar não sai",
             not any(t.startswith("Escolha nova do kit: versionar") for t in _perg))
    conferir("atualização: com git.destinos gravado e sem troca, o instalar não é chamado",
             _cham == [])

    # mutações: a prévia removida, e o aplicar sem o sim, têm de fazer a checagem falhar
    _m = mutante(PREVIA_CHAMADA, "    (lambda *a: None)(")
    if _m is not None:
        _r = rodar(_m, "maquina", True, _g_junto, _proj)
        conferir("mutação: sem a prévia, a checagem de antes-do-sim falha", not antes_do_sim_ok(_r))
    _m = mutante('if not perguntar_sim_nao(f"Trocar o ambiente para', 'if False and not perguntar_sim_nao(f"Trocar o ambiente para')
    if _m is not None:
        _r = rodar(_m, "maquina", False, _g_junto, _proj)
        conferir("mutação: aplicar sem o sim faz a checagem do não falhar", not nao_chama_ok(_r))
    _m = mutante('_destinos_gravados(gravado) is None and "versionar" not in git', '"versionar" not in git')
    if _m is not None:
        _p, _c = atualizar(_m)
        conferir("mutação: com a condição antiga, a pergunta legada sai e o instalar é chamado (a checagem acima falha)",
                 any(t.startswith("Escolha nova do kit: versionar") for t in _p) and _c != [])

# --- a troca de e para o atalho 4 (AC-2304): o instalar de verdade, num HOME e num git global só desta prova ---
def kit_do(proj):
    with open(os.path.join(proj, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
        return json.load(f)


def git_de(gitdir, proj, *args):
    return subprocess.run(["git", "--git-dir", gitdir, "--work-tree", proj, *args], cwd=proj, capture_output=True,
                          text=True).stdout.split()


_env_antes = dict(os.environ)
with tempfile.TemporaryDirectory() as _ta:
    _casa = os.path.join(_ta, "casa")
    os.makedirs(_casa)
    with open(os.path.join(_ta, "gitconfig"), "w"):
        pass
    os.environ.update(HOME=_casa, GIT_CONFIG_GLOBAL=os.path.join(_ta, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                      GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
                      GIT_COMMITTER_EMAIL="t@example.com")
    for _v in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        os.environ.pop(_v, None)
    try:
        _p = os.path.realpath(os.path.join(_ta, "proj"))
        os.makedirs(os.path.join(_p, "spec"))
        os.makedirs(os.path.join(_p, "docs", "plans"))
        for _rel in ("spec/a.md", "docs/plans/p.md", "CLAUDE.md"):
            with open(os.path.join(_p, _rel), "w", encoding="utf-8") as _f:
                _f.write("conteúdo de " + _rel + "\n")
        git(_p, "init", "-q")
        git(_p, "add", "-A")
        git(_p, "commit", "-q", "-m", "i")
        _i = _run([sys.executable, INSTALAR, "--projeto", _p, "--etapa", "ignorar", "--sem-perguntas",
                   "--ambiente", "junto"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        conferir("troca 4: o projeto de prova está no atalho 3 (o instalar do kit gravou o git.destinos)",
                 _i.returncode == 0 and kit_do(_p)["git"]["destinos"] == JUNTO)
        _gitdir = os.path.join(_casa, ".prumo", "ambientes", C.nome_do_sobreposto(_p))

        # para o 4: a prévia diz, antes do sim, o sobreposto que nasce e o que sai do índice do projeto
        _existia = os.path.exists(_gitdir)
        _r = rodar(_esc, "aparte", True, kit_do(_p), _p, real=True)
        _vista = _r["perguntas"][0][1] if _r["perguntas"] else ""
        conferir("troca 4: para o atalho 4, a prévia diz antes do sim o sobreposto que nasce, o que sai do índice e o histórico",
                 ("O repositório do ambiente nasce em " + _gitdir) in _vista and "Saem do projeto: a spec" in _vista
                 and PREVIA_MUDA in _vista and HISTORICO in _vista and not _existia)
        _gravado4 = kit_do(_p)["git"]
        conferir("troca 4: com o sim, o sobreposto nasce, fica ligado ao projeto e tem o primeiro salvar",
                 _r["aplicou"] and S.ligado(_p) == _gitdir and os.path.isfile(os.path.join(_gitdir, "HEAD"))
                 and git_de(_gitdir, _p, "rev-list", "--count", "HEAD") == ["1"]
                 and "spec/a.md" in git_de(_gitdir, _p, "ls-files"))
        conferir("troca 4: o git.resumo e o git.destinos gravados dizem o atalho novo",
                 _gravado4["destinos"] == D.ATALHOS["aparte"]
                 and _gravado4["resumo"] == D.resumo(D.ATALHOS["aparte"], D.GRUPOS_PADRAO, None))
        _cabeca = git_de(_gitdir, _p, "rev-parse", "HEAD")
        _indice = git_de(_gitdir, _p, "ls-files")

        # do 4 para o 3: o sobreposto fica intacto e desligado
        _m = mutante("            sobreposto_mod.desligar(proj)", "            pass")
        if _m is not None:
            _m.sair_do_sobreposto(_p, D.ATALHOS["aparte"], D.ATALHOS["maquina"])
            conferir("mutação: sem o desligar, o projeto segue ligado ao sobreposto (a checagem do desligado falha)",
                     S.ligado(_p) == _gitdir)
        _r = rodar(_esc, "maquina", True, kit_do(_p), _p, real=True)
        _vista = _r["perguntas"][0][1] if _r["perguntas"] else ""
        conferir("troca 4: do 4 para o 3, a prévia diz que o sobreposto fica, sem apagar nada, e não diz que nasce",
                 "O repositório do ambiente fica como está" in _vista and "nada dele é apagado" in _vista and "nasce" not in _vista)
        conferir("troca 4: do 4 para o 3, o sobreposto fica intacto (mesmo commit, mesmo índice) e desligado",
                 _r["aplicou"] and S.ligado(_p) is None and os.path.isfile(os.path.join(_gitdir, "HEAD"))
                 and git_de(_gitdir, _p, "rev-parse", "HEAD") == _cabeca and git_de(_gitdir, _p, "ls-files") == _indice
                 and _indice != [])
        conferir("troca 4: do 4 para o 3, o git.resumo diz o atalho novo",
                 kit_do(_p)["git"]["resumo"] == D.ROTULOS["maquina"])

        # de volta ao 4: a prévia diz que o mesmo sobreposto é religado, e não nasce commit
        _r = rodar(_esc, "aparte", True, kit_do(_p), _p, real=True)
        _vista = _r["perguntas"][0][1] if _r["perguntas"] else ""
        conferir("troca 4: de volta ao 4, a prévia diz que o sobreposto já existe e o instalar o religa sem commit novo",
                 ("O repositório do ambiente já existe em " + _gitdir) in _vista and "nasce" not in _vista
                 and S.ligado(_p) == _gitdir and git_de(_gitdir, _p, "rev-parse", "HEAD") == _cabeca)

        # o grupo que vai de à parte ao projeto sai do índice do sobreposto, que segue ligado se resta grupo à parte
        _m = mutante("        if voltam:\n", "        if False and voltam:\n")
        _custom = {"spec": D.PROJETO, "planos": D.APARTE, "agente": D.APARTE, "instrucoes": D.APARTE}
        if _m is not None:
            _m.sair_do_sobreposto(_p, D.ATALHOS["aparte"], _custom)
            conferir("mutação: sem o git rm --cached, a spec segue no índice (a checagem do grupo que volta falha)",
                     "spec/a.md" in git_de(_gitdir, _p, "ls-files"))
        _esc.sair_do_sobreposto(_p, D.ATALHOS["aparte"], _custom)
        _depois = git_de(_gitdir, _p, "ls-files")
        conferir("troca 4: o grupo que vai de à parte ao projeto sai do índice do sobreposto, e o resto fica",
                 "spec/a.md" not in _depois and "docs/plans/p.md" in _depois and "CLAUDE.md" in _depois
                 and os.path.isfile(os.path.join(_p, "spec", "a.md")) and S.ligado(_p) == _gitdir
                 and git_de(_gitdir, _p, "rev-parse", "HEAD") == _cabeca)
        conferir("troca 4: o que saiu do índice é a remoção para o próximo salvar, e o histórico dele guarda o arquivo",
                 "spec/a.md" in git_de(_gitdir, _p, "ls-tree", "-r", "--name-only", "HEAD")
                 and "spec/a.md" in git_de(_gitdir, _p, "diff", "--cached", "--name-only"))

        # do 4 para o 2: a spec volta ao projeto e sai do índice, o resto fica, e o sobreposto sai da ligação
        _r = rodar(_esc, "spec", True, kit_do(_p), _p, real=True)
        _vista = _r["perguntas"][0][1] if _r["perguntas"] else ""
        _depois = git_de(_gitdir, _p, "ls-files")
        conferir("troca 4: do 4 para o 2, a prévia diz o que sai do índice do sobreposto, e ele fica desligado e com o histórico",
                 "Saem do índice do repositório do ambiente, porque voltam ao projeto: a spec" in _vista
                 and S.ligado(_p) is None and "spec/a.md" not in _depois and "docs/plans/p.md" in _depois
                 and git_de(_gitdir, _p, "rev-parse", "HEAD") == _cabeca)

        # mutação da prévia: sem o trecho do sobreposto, a checagem de antes-do-sim falha
        _m = mutante("        for linha in _previa_do_sobreposto(proj, antes, novo):", "        for linha in []:")
        if _m is not None:
            _r = rodar(_m, "aparte", False, kit_do(_p), _p)
            _vista = _r["perguntas"][0][1] if _r["perguntas"] else ""
            conferir("mutação: sem o trecho do sobreposto na prévia, ela não diz o que nasce ou fica (a checagem falha)",
                     "O repositório do ambiente" not in _vista)
    finally:
        os.environ.clear()
        os.environ.update(_env_antes)

print(f"escolhas: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
