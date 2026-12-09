#!/usr/bin/env python3
"""Prova das correções de integridade e do instalador, sobre projetos simulados.

Uso:
  python3 instalador.py RAIZ_DO_KIT [--grupo A|B|C|D ...] [--comparar OUTRA_RAIZ]

Cada grupo roda contra o kit dado; o B e o byte a byte do A comparam o kit com o OUTRA_RAIZ (o clone
corrigido). Tudo acontece em temporários (tempfile): os projetos simulados têm `git init`, o kit é
instalado pelo instalar.py do próprio kit, sem perguntas, e o HOME de cada execução é um temporário, de
modo que nada toca o ~/.claude da máquina. Nada daqui grava no kit.

A: a gravação atômica. A falha no meio da gravação vem do kernel (RLIMIT_FSIZE: o arquivo passa do limite
   no meio da escrita, e o write grava parte e levanta OSError), sem trocar código nenhum do kit.
B: as duas árvores (instalar, atualizar, remover) com as mesmas respostas, lista e conteúdo.
C: o efeito do fable nas listas de modelos.
D: os códigos de saída.
"""
import hashlib
import importlib.util
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile

PY = sys.executable
RESPOSTAS = ["--runtimes", "claude", "--sem-perguntas", "--recomendado", "--ignorar", "time",
             "--versionar", "spec", "--trava", "nao"]


# ---------------------------------------------------------------------------------------------
# Projeto simulado
# ---------------------------------------------------------------------------------------------

def env_de(base):
    e = dict(os.environ)
    e.update(HOME=os.path.join(base, "home"), PRUMO_SEM_DETECCAO="1")
    e.pop("PRUMO_OPENCODE", None)
    os.makedirs(e["HOME"], exist_ok=True)
    return e


def git(proj, *args):
    subprocess.run(["git", "-C", proj, "-c", "user.email=a@b.c", "-c", "user.name=prova", *args],
                   check=True, capture_output=True)


def projeto_novo(base, nome="p"):
    proj = os.path.join(base, nome)
    os.makedirs(proj)
    subprocess.run(["git", "init", "-q", proj], check=True)
    with open(os.path.join(proj, "README.md"), "w", encoding="utf-8") as f:
        f.write("# simulado\n")
    git(proj, "add", ".")
    git(proj, "commit", "-qm", "inicio")
    return proj


def rodar(kit, script, base, *args, cwd=None):
    r = subprocess.run([PY, os.path.join(kit, script), *args], capture_output=True, text=True,
                       env=env_de(base), cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def instalado(kit, base, nome="p"):
    proj = projeto_novo(base, nome)
    code, out, err = rodar(kit, "instalar.py", base, "--projeto", proj, *RESPOSTAS)
    return proj, code, out, err


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def sha(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def gravar_canonico(caminho, cfg):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def tmp():
    return tempfile.mkdtemp(prefix="prova-instalador-")


def limpar(*pastas):
    for p in pastas:
        shutil.rmtree(p, ignore_errors=True)


# ---------------------------------------------------------------------------------------------
# A: gravação atômica
# ---------------------------------------------------------------------------------------------

def hook_com_arquivo(kit_cfg, exige_block=False):
    """(evento, regra, hook, peça) do primeiro hook do kit que cita uma peça por $CLAUDE_PROJECT_DIR."""
    for ev, regras in kit_cfg.get("hooks", {}).items():
        for regra in regras:
            for hook in regra.get("hooks", []):
                m = re.search(r'\$CLAUDE_PROJECT_DIR/([^"\s]+)', hook.get("command", ""))
                if m and (not exige_block or hook.get("onFailure") == "block"):
                    return ev, regra, hook, m.group(1)
    raise RuntimeError("sem hook de peça no settings do kit")


def preparar_caso(kit, proj, caso):
    """Põe o projeto no estado em que a gravação do caso acontece. Devolve (caminho do arquivo, função)."""
    sys.path.insert(0, kit)
    from instalador.borda import fonte
    fonte.usar(kit)
    cam = os.path.join(proj, ".claude", "settings.json")
    cfg = json.loads(ler(cam))
    kit_cfg = json.loads(ler(os.path.join(kit, "pecas", "claude", "settings.json")))
    if caso == "settings.acertar_allows":
        from instalador.borda import settings
        gravar_canonico(cam, cfg)
        return cam, lambda: settings.acertar_allows(proj, [('Bash(python3 "$CLAUDE_PROJECT_DIR/x.py":*)', "x.py")], True)
    if caso == "settings.trocar_orfaos":
        from instalador.borda import settings
        ev, regra, hook, d = hook_com_arquivo(kit_cfg)
        antigo = f'python3 "$CLAUDE_PROJECT_DIR/{d}"'
        for r in cfg["hooks"][ev]:
            for h in r["hooks"]:
                if d in h.get("command", ""):
                    h["command"] = antigo
        gravar_canonico(cam, cfg)
        return cam, lambda: settings.trocar_orfaos(proj, [(ev, antigo, d)], True)
    if caso == "settings.ligar_hooks":
        from instalador.borda import settings
        ev, regra, hook, d = hook_com_arquivo(kit_cfg, exige_block=True)
        for r in cfg["hooks"][ev]:
            for h in r["hooks"]:
                if d in h.get("command", ""):
                    h.pop("onFailure", None)
        gravar_canonico(cam, cfg)
        return cam, lambda: settings.ligar_hooks(proj, [(ev, d, regra, hook, "onFailure")], True)
    if caso == "projeto.atribuicao":
        from instalador.borda import projeto
        cfg.pop("attribution", None)
        gravar_canonico(cam, cfg)
        return cam, lambda: projeto.atribuicao(proj, True)
    if caso == "modelos.opencode.json":
        from instalador import modelos
        alvo = os.path.join(proj, "opencode.json")
        with open(alvo, "w", encoding="utf-8") as f:
            f.write(json.dumps({"$schema": "https://opencode.ai/config.json", "instructions": ["a"] * 12},
                               indent=2) + "\n")
        return alvo, lambda: modelos._opencode_json(proj, {"principal": "a/b", "leve": "c/d"}, [], [], None)
    if caso == "acoes.kit.json":
        from instalador import acoes
        alvo = os.path.join(proj, "spec", "_fontes", "kit.json")
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with open(alvo, "w", encoding="utf-8") as f:
            json.dump({"versao": "v0", "opcionais": {"a": True, "b": False, "c": True}, "git": {"x": [1, 2]}},
                      f, indent=1)
            f.write("\n")
        return alvo, lambda: acoes._kitjson({"dados": {"versao": "v9", "novo": "x" * 80}}, proj)
    if caso == "acoes._reescreve (remover)":
        from instalador import acoes
        ev, regra, hook, d = hook_com_arquivo(kit_cfg)
        return cam, lambda: acoes._reescreve({"destino": ".claude/settings.json", "ausentes": [d]}, proj)
    if caso == "acoes._linha_fora (.gitignore)":
        from instalador import acoes
        alvo = os.path.join(proj, ".gitignore")
        with open(alvo, "w", encoding="utf-8") as f:
            f.write("".join("linha-%02d\n" % n for n in range(40)))
        return alvo, lambda: acoes._linha_fora({"arquivo": ".gitignore", "texto": "linha-05"}, proj)
    raise RuntimeError(caso)


CASOS_A = ["settings.acertar_allows", "settings.trocar_orfaos", "settings.ligar_hooks", "projeto.atribuicao",
           "modelos.opencode.json", "acoes.kit.json", "acoes._reescreve (remover)",
           "acoes._linha_fora (.gitignore)"]


def sonda_a(kit, proj, caso):
    """Filho: prepara o caso, limita o tamanho de arquivo a metade do original e roda a gravação."""
    alvo, funcao = preparar_caso(kit, proj, caso)
    antes = ler(alvo)
    tam = len(antes.encode("utf-8"))
    duro = resource.getrlimit(resource.RLIMIT_FSIZE)[1]
    resource.setrlimit(resource.RLIMIT_FSIZE, (max(8, tam // 2), duro))
    erro = None
    try:
        funcao()
    except BaseException as e:  # noqa: BLE001 - a prova quer o que sair
        erro = type(e).__name__
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (resource.RLIM_INFINITY, duro))
    depois = open(alvo, "rb").read()
    try:
        json.loads(depois.decode("utf-8")) if alvo.endswith(".json") else None
        valido = True if alvo.endswith(".json") else None
    except ValueError:
        valido = False
    residuos = sorted(n for n in os.listdir(os.path.dirname(alvo)) if n.startswith(".prumo-") or n.endswith(".tmp"))
    print(json.dumps({"erro": erro, "intacto": depois.decode("utf-8", "replace") == antes, "bytes_antes": tam,
                      "bytes_depois": len(depois), "json_valido": valido, "residuos": residuos}))


def grupo_a(kit, outro):
    print("== A. Gravação: falha no meio de cada escrita (limite de tamanho de arquivo, metade do original)")
    print("kit:", rotulo(kit))
    for caso in CASOS_A:
        base = tmp()
        proj, code, _, err = instalado(kit, base)
        if code != 0:
            print(f"  {caso}: instalação do projeto simulado saiu {code}: {err[-200:]}")
            limpar(base)
            continue
        r = subprocess.run([PY, os.path.abspath(__file__), "--sonda-a", kit, proj, caso], capture_output=True,
                           text=True, env=env_de(base))
        linha = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "sem saida: " + r.stderr[-300:]
        d = json.loads(linha) if linha.startswith("{") else None
        if d:
            veredito = "ORIGINAL INTACTO" if d["intacto"] else "ARQUIVO TRUNCADO/ALTERADO"
            print(f"  {caso:34} {veredito:26} erro={d['erro']} bytes {d['bytes_antes']}->{d['bytes_depois']} "
                  f"json_valido={d['json_valido']} residuos={d['residuos']}")
        else:
            print(f"  {caso}: {linha}")
        limpar(base)
    print("  (atualizar.py:434, o kit.json do atualizar: NÃO CONFERIDO por falha injetada, o ponto fica dentro do main)")
    if outro:
        print("-- byte a byte: o settings.json depois do atualizar --aplicar sobre um settings.json desalinhado")
        saidas = {}
        for k in (kit, outro):
            base = tmp()
            proj, code, _, err = instalado(k, base)
            cam = os.path.join(proj, ".claude", "settings.json")
            cfg = json.loads(ler(cam))
            kit_cfg = json.loads(ler(os.path.join(k, "pecas", "claude", "settings.json")))
            cfg.pop("attribution", None)
            cfg["permissions"]["allow"] = cfg["permissions"]["allow"][:-2]
            ev, regra, hook, d = hook_com_arquivo(kit_cfg, exige_block=True)
            for r in cfg["hooks"][ev]:
                for h in r["hooks"]:
                    if d in h.get("command", ""):
                        h.pop("onFailure", None)
            gravar_canonico(cam, cfg)
            antes = sha(cam)
            c2, out, err2 = rodar(k, "atualizar.py", base, "--projeto", proj, "--aplicar")
            saidas[k] = (sha(cam), ler(cam), c2, antes)
            limpar(base)
        (s1, t1, c1, a1), (s2, t2, c2, a2) = saidas[kit], saidas[outro]
        print(f"  mudou pelo atualizar: {a1 != s1}; sha kit={s1} clone={s2}; saidas {c1}/{c2}; "
              f"IDENTICO byte a byte: {t1 == t2}")
        # instalação normal: o settings.json final
        b1, b2 = tmp(), tmp()
        p1, _, _, _ = instalado(kit, b1)
        p2, _, _, _ = instalado(outro, b2)
        h1, h2 = sha(os.path.join(p1, ".claude", "settings.json")), sha(os.path.join(p2, ".claude", "settings.json"))
        print(f"  instalação normal, .claude/settings.json: kit={h1} clone={h2} IDENTICO: {h1 == h2}")
        limpar(b1, b2)


# ---------------------------------------------------------------------------------------------
# B: árvores iguais
# ---------------------------------------------------------------------------------------------

def normalizar(texto, base, proj_nome):
    texto = texto.replace(base, "<BASE>")
    texto = texto.replace(re.sub(r"[^A-Za-z0-9]", "-", base), "<SLUG>")
    texto = re.sub(r"\d{4}-\d{2}-\d{2}(T[\d:.+Z-]+)?", "<DATA>", texto)
    texto = re.sub(r"\d{8}-\d{6}", "<CARIMBO>", texto)
    return re.sub(r"prumo-[A-Za-z0-9_]{6,8}", "prumo-<TMP>", texto)


def arvore(base):
    """{caminho relativo normalizado: (modo executável, hash do conteúdo normalizado)} do projeto e do HOME."""
    saida = {}
    for raiz, dirs, arqs in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
        for a in sorted(arqs):
            c = os.path.join(raiz, a)
            rel = normalizar(os.path.relpath(c, base), base, "p")
            if os.path.islink(c):
                conteudo = "link:" + os.readlink(c)
            else:
                with open(c, "rb") as f:
                    bruto = f.read()
                try:
                    conteudo = normalizar(bruto.decode("utf-8"), base, "p")
                except UnicodeDecodeError:
                    conteudo = "bin:" + str(len(bruto))  # tarball de backup: carrega data e caminho
            if rel.endswith(".tgz"):
                conteudo = "tgz"
            saida[rel] = (os.access(c, os.X_OK), hashlib.sha256(conteudo.encode()).hexdigest()[:12])
    return saida


def comparar_arvores(rotulo_etapa, t1, t2, saida1, saida2):
    so1, so2 = sorted(set(t1) - set(t2)), sorted(set(t2) - set(t1))
    difere = sorted(k for k in set(t1) & set(t2) if t1[k] != t2[k])
    print(f"  {rotulo_etapa}: {len(t1)} arquivos x {len(t2)}; só no kit: {so1[:5]}; só no clone: {so2[:5]}; "
          f"conteúdo/modo diferente: {difere[:5]}; saída (stdout normalizada) igual: {saida1 == saida2}"
          + ("" if not difere else " DIFERE"))
    return not (so1 or so2 or difere) and saida1 == saida2


def grupo_b(kit, outro):
    print("== B. Duplicadas: as árvores com o kit principal e com o clone, mesmas respostas")
    if not outro:
        print("  precisa de --comparar")
        return
    base1, base2 = tmp(), tmp()
    resultado = {}
    for rot, k, base in (("kit", kit, base1), ("clone", outro, base2)):
        proj, code, out, err = instalado(k, base, "proj")
        resultado[rot] = {"proj": proj, "inst": (code, normalizar(out.replace(k, "<KIT>"), base, "proj")), "base": base}
        resultado[rot]["arv_inst"] = arvore(base)
    ok = comparar_arvores("instalar", resultado["kit"]["arv_inst"], resultado["clone"]["arv_inst"],
                          resultado["kit"]["inst"], resultado["clone"]["inst"])
    # atualizar: o kit.json cru e um arquivo do projeto desalinhado
    for rot, k in (("kit", kit), ("clone", outro)):
        r = resultado[rot]
        arq = os.path.join(r["proj"], ".claude", "statusline.py")
        with open(arq, "a", encoding="utf-8") as f:
            f.write("# editado\n")
        os.remove(os.path.join(r["proj"], ".claude", "medir-mcp.py"))
        code, out, err = rodar(k, "atualizar.py", r["base"], "--projeto", r["proj"], "--aplicar")
        r["atu"] = (code, normalizar((out + err).replace(k, "<KIT>"), r["base"], "proj"))
        r["arv_atu"] = arvore(r["base"])
    ok &= comparar_arvores("atualizar --aplicar", resultado["kit"]["arv_atu"], resultado["clone"]["arv_atu"],
                           resultado["kit"]["atu"], resultado["clone"]["atu"])
    for rot, k in (("kit", kit), ("clone", outro)):
        r = resultado[rot]
        code, out, err = rodar(k, "remover.py", r["base"], "--projeto", r["proj"], "--sem-perguntas")
        r["rem"] = (code, normalizar((out + err).replace(k, "<KIT>"), r["base"], "proj"))
        r["arv_rem"] = arvore(r["base"])
    ok &= comparar_arvores("remover", resultado["kit"]["arv_rem"], resultado["clone"]["arv_rem"],
                           resultado["kit"]["rem"], resultado["clone"]["rem"])
    print(f"  códigos de saída (kit/clone): instalar {resultado['kit']['inst'][0]}/{resultado['clone']['inst'][0]}, "
          f"atualizar {resultado['kit']['atu'][0]}/{resultado['clone']['atu'][0]}, "
          f"remover {resultado['kit']['rem'][0]}/{resultado['clone']['rem'][0]}")
    print("  ÁRVORES IGUAIS:", ok)
    limpar(base1, base2)


# ---------------------------------------------------------------------------------------------
# C: modelos por degrau
# ---------------------------------------------------------------------------------------------

def carregar(caminho, nome):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.stdin = open(os.devnull, encoding="utf-8")
    try:
        spec.loader.exec_module(mod)
    except SystemExit:  # o hook sai 0 ao carregar sem entrada; as funções já estão definidas
        pass
    return mod


def grupo_c(kit, outro):
    print("== C. Modelos por degrau: fable pelas flags do instalar")
    print("kit:", rotulo(kit))
    base = tmp()
    proj = projeto_novo(base)
    casos = [("leve=fable pleno=haiku (leve acima do pleno)", ["claude:leve=fable", "claude:pleno=haiku"]),
             ("leve=opus pleno=haiku (o mesmo erro com opus)", ["claude:leve=opus", "claude:pleno=haiku"]),
             ("pleno=fable leve=fable (fundidos)", ["claude:leve=fable", "claude:pleno=fable"])]
    for rot, flags in casos:
        args = ["--projeto", proj, "--runtimes", "claude", "--etapa", "modelos", "--sem-perguntas", "--simular"]
        for f in flags:
            args += ["--modelo", f]
        code, out, err = rodar(kit, "instalar.py", base, *args)
        avisos = [l.strip() for l in (out + err).splitlines() if "aviso" in l.lower() and "degrau" in l.lower()
                  or "fundiram" in l]
        print(f"  {rot}: saída {code}; avisos de degrau: {avisos if avisos else 'NENHUM'}")
    sys.path.insert(0, kit)
    from instalador import modelos
    print("  modelos._degrau_claude: " + ", ".join(f"{v}={modelos._degrau_claude(v)}" for v in
                                                  ("haiku", "sonnet", "opus", "fable", "claude-fable-5")))
    aviso = carregar(os.path.join(kit, "pecas", "claude", "hooks", "aviso-contexto.py"), "aviso_contexto_prova")
    print("  aviso-contexto.familia: " + ", ".join(f"{v}={aviso.familia(v)}" for v in
                                                   ("claude-opus-5", "claude-sonnet-5", "claude-fable-5", "fable")))
    sit = aviso.situacoes(None, {"p": {"status": "aprovado", "texto": "status: aprovado", "escreveu": True}},
                          150000, "claude-opus-5", "5m", 100000, 300000)
    sit_f = aviso.situacoes(None, {"p": {"status": "aprovado", "texto": "status: aprovado", "escreveu": True}},
                            150000, "claude-fable-5", "5m", 100000, 300000)
    chaves = lambda sit_: [c for g in sit_ for c, _ in g]  # noqa: E731
    print(f"  situações de plano aprovado (conversa de 150 mil tokens): sessão opus {chaves(sit)}; "
          f"sessão fable {chaves(sit_f) or 'NENHUMA (o aviso de trocar para o Sonnet não sai)'}")
    limpar(base)


# ---------------------------------------------------------------------------------------------
# D: códigos de saída
# ---------------------------------------------------------------------------------------------

def grupo_d(kit, outro):
    print("== D. Códigos de saída")
    print("kit:", rotulo(kit))
    base = tmp()
    proj, code, _, _ = instalado(kit, base)
    code, out, err = rodar(kit, "atualizar.py", base, "--projeto", proj)
    print(f"  atualizar sem mudança: saída {code}")
    # pendência: peça do projeto editada
    arq = os.path.join(proj, ".claude", "statusline.py")
    with open(arq, "a", encoding="utf-8") as f:
        f.write("# editado\n")
    code, out, err = rodar(kit, "atualizar.py", base, "--projeto", proj)
    print(f"  atualizar com peça editada no projeto (pendência): saída {code}; {ultima(out + err)}")
    # kit sujo: o atualizar recusa (erro real)
    base_k = tmp()
    kit_sujo = os.path.join(base_k, "kit")
    subprocess.run(["git", "clone", "-q", kit, kit_sujo], check=True)
    with open(os.path.join(kit_sujo, "pecas", "claude", "statusline.py"), "a", encoding="utf-8") as f:
        f.write("# sujo\n")
    p2 = projeto_novo(base, "p2")
    rodar(kit, "instalar.py", base, "--projeto", p2, *RESPOSTAS)
    code, out, err = rodar(kit_sujo, "atualizar.py", base, "--projeto", p2, "--aplicar")
    print(f"  atualizar --aplicar com o KIT sujo (erro real): saída {code}; {ultima(out + err)}")
    code, out, err = rodar(kit_sujo, "instalar.py", base, "--projeto", p2, *RESPOSTAS)
    print(f"  instalar com o KIT sujo: saída {code}; {ultima(out + err)}")
    # pacote incompleto: kit sem git, sem historico/
    pacote = os.path.join(base_k, "pacote")
    shutil.copytree(kit_sujo, pacote, ignore=shutil.ignore_patterns(".git"))
    with open(os.path.join(pacote, "pecas", "claude", "statusline.py"), "a", encoding="utf-8") as f:
        f.write("")
    p3 = projeto_novo(base, "p3")
    code, out, err = rodar(pacote, "atualizar.py", base, "--projeto", p3, "--aplicar")
    print(f"  atualizar --aplicar com pacote incompleto (sem .git nem historico/): saída {code}; {ultima(out + err)}")
    # instalar com o atualizar que sai 1 (pendência): peça editada e instalar de novo
    code, out, err = rodar(kit, "instalar.py", base, "--projeto", proj, *RESPOSTAS)
    print(f"  instalar sobre projeto com peça editada (o atualizar interno sai com pendência): saída {code}; "
          f"{[l for l in (out + err).splitlines() if 'atualizar.py --aplicar saiu' in l][:1]}")
    code, out, err = rodar(kit, "problemas.py", base, "nao-existe")
    print(f"  python3 problemas.py nao-existe: saída {code}; {ultima(out + err)}")
    code, out, err = rodar(kit, "problemas.py", base, "--verificar")
    print(f"  python3 problemas.py --verificar: saída {code}")
    r = subprocess.run(["node", os.path.join(kit, "bin", "prumo.mjs"), "comando-que-nao-existe"],
                       capture_output=True, text=True, env=env_de(base), stdin=subprocess.DEVNULL)
    print(f"  node bin/prumo.mjs comando-que-nao-existe: saída {r.returncode}; {ultima(r.stderr)}")
    r = subprocess.run([PY, os.path.join(kit, "pecas", "claude", "medir-mcp.py"), "--json",
                        os.path.join(base, "nao-existe.json")], capture_output=True, text=True, env=env_de(base))
    print(f"  python3 pecas/claude/medir-mcp.py --json arquivo-que-nao-existe: saída {r.returncode}; "
          f"{ultima(r.stdout + r.stderr)}")
    limpar(base, base_k)


def ultima(texto):
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    return (linhas[-1][:150] if linhas else "(sem saída)")


def rotulo(kit):
    r = subprocess.run(["git", "-C", kit, "status", "--short"], capture_output=True, text=True)
    return f"raiz dada ({len(r.stdout.splitlines())} arquivo(s) alterado(s) no git)"


def main():
    args = sys.argv[1:]
    if args and args[0] == "--sonda-a":
        return sonda_a(args[1], args[2], args[3])
    if not args:
        print(__doc__)
        return 2
    kit = os.path.realpath(args[0])
    outro = None
    grupos = []
    i = 1
    while i < len(args):
        if args[i] == "--comparar":
            outro = os.path.realpath(args[i + 1])
            i += 2
        elif args[i] == "--grupo":
            grupos.append(args[i + 1])
            i += 2
        else:
            i += 1
    for g in (grupos or ["A", "B", "C", "D"]):
        {"A": grupo_a, "B": grupo_b, "C": grupo_c, "D": grupo_d}[g](kit, outro)
    return 0


if __name__ == "__main__":
    sys.exit(main())
