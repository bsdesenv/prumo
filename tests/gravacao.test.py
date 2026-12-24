#!/usr/bin/env python3
"""Harness do instalador/borda/gravacao.py e dos pontos que gravam por ele.

Prova, em cada ponto de escrita (settings, projeto, migração, kit.json, o remover e o .gitignore):
  1. sem falha a escrita chega ao arquivo (controle); com uma falha no meio, o original fica como
     estava e não sobra .prumo-*.tmp. A falha é real: o filho roda com RLIMIT_FSIZE pequeno;
  2. o gravador preserva o modo do arquivo que existe, segue o link simbólico, dá o modo do open('w')
     ao arquivo novo, e recusa o arquivo sem escrita como o open('w');
  3. nenhum arquivo do escreve, fora o gravacao.py, abre arquivo com open(..., 'w');
  4. um mutante (o gravador de volta ao open('w') direto) é morto pela checagem de 1.
"""
import ast
import glob
import json
import os
import re
import resource
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador import acoes  # noqa: E402
from instalador.borda import fonte, gravacao, migracao, projeto, settings  # noqa: E402
from instalador.nucleo.hooks import confere, entradas  # noqa: E402

LIMITE = 64  # bytes: os originais passam disso, e a escrita para antes do fim
LONGO = "x" * 80
ESCREVE = ["instalador/borda/settings.py", "instalador/borda/projeto.py", "instalador/borda/migracao.py",
           "instalador/acoes.py", "atualizar.py"]
falhas = []


def conferir(nome, ok, detalhe=None):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)
        for linha in (detalhe or [])[:4]:
            print("         " + linha)


def ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def fixture(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    return caminho


def gravador_mutante(caminho, texto, newline=None):
    """O gravador de volta ao open('w') direto: o original é truncado antes da escrita."""
    with open(os.path.realpath(caminho), "w", encoding="utf-8", newline=newline) as f:
        f.write(texto)


def _settings(proj, extra=None):
    cfg = {"_comentario": LONGO, "permissions": {"allow": ["Bash(git status)"]}}
    cfg.update(extra or {})
    return fixture(os.path.join(proj, ".claude", "settings.json"),
                   json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def _peca_do_kit():
    """Um evento e uma peça do kit cujo comando confere: o que o trocar_orfaos troca de fato."""
    kit = settings.ler_settings(os.path.join(AQUI, "pecas", "claude", "settings.json")) or {}
    for ev, _, h in entradas(kit):
        m = re.search(r'\$CLAUDE_PROJECT_DIR/([^"\s]+)"', h.get("command", ""))
        if m and confere(h["command"], m.group(1)):
            return ev, m.group(1)
    raise RuntimeError("o kit não tem peça com comando que confere")


# Cada ponto: (preparar(proj) -> arquivo gravado, chamar(proj)). O filho só chama; a parte de cá prepara.
def _prep_acertar(proj):
    return _settings(proj)


def _chama_acertar(proj):
    settings.acertar_allows(proj, [("Bash(ls -la)", ".claude/x.py", "allow")], True)


def _prep_trocar(proj):
    ev, d = _peca_do_kit()
    return _settings(proj, {"hooks": {ev: [{"matcher": "", "hooks": [
        {"type": "command", "command": f'python3 "$CLAUDE_PROJECT_DIR/{d}"'}]}]}})


def _chama_trocar(proj):
    ev, d = _peca_do_kit()
    settings.trocar_orfaos(proj, [(ev, f'python3 "$CLAUDE_PROJECT_DIR/{d}"', d)], True)


def _prep_ligar(proj):
    return _settings(proj)


def _chama_ligar(proj):
    cmd = 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"'
    settings.ligar_hooks(proj, [("PostToolUse", ".claude/hooks/x.py", {"matcher": "Bash"},
                                 {"type": "command", "command": cmd}, "fiacao")], True)


def _prep_atribuicao(proj):
    return _settings(proj, {"attribution": {"commit": "x", "pr": ""}})


def _chama_atribuicao(proj):
    projeto.atribuicao(proj, True)


def _prep_features(proj):
    tarefa = ("### T-9 — tarefa [pendente]\n- refs: AC-9\n- depende: -\n- escreve: x.py\n- possui: -\n"
              "- le: -\n- contexto: -\n- prova: -\n- verifica: -\n- executor: mecanico\n- decidir: -\n")
    return fixture(os.path.join(proj, "spec", "features", "f.md"),
                   "# Funcionalidade\n\n```plano\nlimite: 3\njustificativa: fixture\n" + tarefa + "```\n\n"
                   + LONGO + "\n")


def _chama_features(proj):
    migracao.migrar_features(proj, True)


def _prep_kitjson(proj):
    return fixture(os.path.join(proj, "spec", "_fontes", "kit.json"),
                   json.dumps({"versao": "1.0.0", "_nota": LONGO}, indent=1, ensure_ascii=False) + "\n")


def _chama_kitjson(proj):
    acoes._kitjson({"dados": {"versao": "2.0.0"}}, proj)


def _prep_linha(proj):
    return fixture(os.path.join(proj, ".gitignore"), "a\nLINHA-X\n" + LONGO + "\n")


def _chama_linha(proj):
    acoes._linha_fora({"arquivo": ".gitignore", "texto": "LINHA-X"}, proj)


def _prep_reescreve(proj):
    return _settings(proj, {"permissions": {"allow": ["Bash(git status)"],
                                            "deny": ["Agent(Explore)", "Agent(Plan)"]}})


def _chama_reescreve(proj):
    acoes._reescreve({"destino": ".claude/settings.json", "ausentes": []}, proj)


PONTOS = {
    "settings.acertar_allows": (_prep_acertar, _chama_acertar),
    "settings.trocar_orfaos": (_prep_trocar, _chama_trocar),
    "settings.ligar_hooks": (_prep_ligar, _chama_ligar),
    "projeto.atribuicao": (_prep_atribuicao, _chama_atribuicao),
    "migracao.migrar_features": (_prep_features, _chama_features),
    "acoes._kitjson": (_prep_kitjson, _chama_kitjson),
    "acoes._linha_fora": (_prep_linha, _chama_linha),
    "acoes._reescreve (remover)": (_prep_reescreve, _chama_reescreve),
}
CHAMADAS = {nome: chamar for nome, (_, chamar) in PONTOS.items()}


def filho(argv):
    """O processo que escreve: com RLIMIT_FSIZE, a escrita para no meio. Sai 0 sempre; a prova é o arquivo."""
    nome, proj = argv[0], argv[1]
    fonte.usar(AQUI)
    if "--mutante" in argv:
        gravacao.gravar_texto = gravador_mutante
    if "--sem-limite" not in argv:
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)  # sem isto, o kernel mata o processo
        resource.setrlimit(resource.RLIMIT_FSIZE, (LIMITE, LIMITE))
    try:
        CHAMADAS[nome](proj)
    except Exception as erro:  # a falha no meio é o que se testa
        print(repr(erro), file=sys.stderr)
    return 0


def caso(nome, *flags):
    """Roda um ponto num projeto novo: (antes, depois, temporários sobrados, stderr do filho)."""
    tmp = tempfile.mkdtemp(prefix="gravacao-")
    try:
        proj = os.path.join(tmp, "p")
        os.makedirs(proj)
        alvo = PONTOS[nome][0](proj)
        antes = ler(alvo)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--filho", nome, proj, *flags],
                           env=env, capture_output=True, text=True)
        temporarios = glob.glob(os.path.join(os.path.dirname(alvo), ".prumo-*.tmp"))
        return antes, ler(alvo), temporarios, r.stderr.strip().splitlines()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def testes_de_modo_e_link():
    tmp = tempfile.mkdtemp(prefix="gravacao-modo-")
    try:
        arq = fixture(os.path.join(tmp, "a.txt"), "velho\n" * 20)
        os.chmod(arq, 0o640)
        gravacao.gravar_texto(arq, "novo\n")
        conferir("modo: o arquivo que existe mantém o modo 0640 e recebe o texto",
                 stat.S_IMODE(os.stat(arq).st_mode) == 0o640 and ler(arq) == b"novo\n")
        alvo = fixture(os.path.join(tmp, "alvo.txt"), "antes\n")
        link = os.path.join(tmp, "link.txt")
        os.symlink(alvo, link)
        gravacao.gravar_texto(link, "pelo link\n")
        conferir("link: o link continua link e o alvo recebe o texto",
                 os.path.islink(link) and ler(alvo) == b"pelo link\n")
        novo = os.path.join(tmp, "novo.txt")
        gravacao.gravar_texto(novo, "x")
        mascara = os.umask(0)
        os.umask(mascara)
        conferir("modo novo: 0666 menos a umask, como o open('w')",
                 stat.S_IMODE(os.stat(novo).st_mode) == 0o666 & ~mascara)
        crlf = os.path.join(tmp, "crlf.txt")
        gravacao.gravar_texto(crlf, "a\r\nb", newline="")
        conferir("newline='': a quebra sai como veio", ler(crlf) == b"a\r\nb")
        if os.geteuid() != 0:  # o root escreve em arquivo sem permissão; o teste só vale para os outros
            ro = fixture(os.path.join(tmp, "ro.txt"), "intacto\n")
            os.chmod(ro, 0o444)
            try:
                gravacao.gravar_texto(ro, "x")
                recusou = False
            except PermissionError:
                recusou = True
            conferir("sem escrita: recusa, como o open('w'), e o arquivo fica",
                     recusou and ler(ro) == b"intacto\n")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def abre_para_escrita(caminho):
    """As chamadas open(..., 'w'/'x') e NamedTemporaryFile('w'/'x') do arquivo."""
    with open(os.path.join(AQUI, caminho), encoding="utf-8") as f:
        arvore = ast.parse(f.read(), filename=caminho)
    achados = []
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call):
            continue
        nome = no.func.id if isinstance(no.func, ast.Name) else getattr(no.func, "attr", "")
        if nome not in ("open", "NamedTemporaryFile"):
            continue
        modo = None
        if nome == "open" and len(no.args) > 1:
            modo = no.args[1]
        if nome == "NamedTemporaryFile" and no.args:
            modo = no.args[0]
        modo = next((k.value for k in no.keywords if k.arg == "mode"), modo)
        if isinstance(modo, ast.Constant) and isinstance(modo.value, str) and any(c in modo.value for c in "wx"):
            achados.append("%s:%d" % (caminho, no.lineno))
    return achados


def principal():
    fonte.usar(AQUI)
    for nome in PONTOS:
        antes, depois, temporarios, erros = caso(nome, "--sem-limite")
        conferir(f"{nome}: sem falha, a escrita chega ao arquivo (controle)", antes != depois,
                 erros)
        antes, depois, temporarios, erros = caso(nome)
        conferir(f"{nome}: falha no meio da escrita deixa o original íntegro", depois == antes, erros)
        conferir(f"{nome}: a falha não deixa .prumo-*.tmp sobrando", not temporarios, temporarios)
        antes, depois, temporarios, erros = caso(nome, "--mutante")
        conferir(f"mutante (open('w') direto) em {nome}: a checagem o mata", depois != antes)

    testes_de_modo_e_link()

    for caminho in ESCREVE:
        achados = abre_para_escrita(caminho)
        conferir(f"guarda: {caminho} não abre arquivo para escrita com open('w')", not achados, achados)

    print(f"gravacao: {len(falhas)} falha(s)")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--filho"]:
        sys.exit(filho(sys.argv[2:]))
    principal()
