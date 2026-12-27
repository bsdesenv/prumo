#!/usr/bin/env python3
"""O atualizar traz de volta toda instancia que a instalacao traria e que falta.

Instancia e o arquivo que o kit copia uma vez e nunca troca (o conteudo e do projeto). O filtro e o da
instalacao: o sinal vale (claude, opencode, spec; o runtime so com a trava instalada) e o opcional dela, se tem,
esta ligado. A que passa e falta: o diagnostico a acusa (sai 1), o --aplicar a traz igual a origem, com o bit de
execucao, e a saida diz o que voltou e por que; a de lacunas volta e sai na lista da IA. O opcional desligado ou
pendente nao volta nem e cobrado. A linha `escolhas` cita o opcional desligado e o comando que o liga.

O ATUALIZAR.md (o roteiro que a IA lê) nao guarda lista a mao dessas instancias: manda ler a saida do atualizar. Os
casos dele: nenhuma instancia do manifesto fica sem quem a traga, a conferencia PROMETIDO E INEXISTENTE confere cada
agente do projeto e nao acusa o `explore` (nativo), e o reconfigurar do roteiro e o que a linha `escolhas` imprime.
Uso do roteiro mutado: INSTANCIAS_ROTEIRO=<arquivo>.

Os projetos sao instalados de verdade, com HOME e git isolados, e depois se apaga o que o caso pede.
Uso: INSTANCIAS_KIT=<raiz de um kit> python3 tests/atualizar-instancias.test.py (o padrao e este kit; a prova
de mutacao aponta para uma copia mutada).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("INSTANCIAS_KIT") or AQUI
tempfile.tempdir = os.path.realpath("/tmp") if os.path.isdir("/tmp") else os.path.realpath(tempfile.gettempdir())
falhas = []


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome + ("" if ok else (" :: " + detalhe if detalhe else "")))
    if not ok:
        falhas.append(nome)


def ler(caminho):
    try:
        with open(caminho, "rb") as f:
            return f.read()
    except OSError:
        return None


def existe(proj, rel):
    return os.path.exists(os.path.join(proj, rel))


def apagar(proj, *rels):
    for rel in rels:
        os.remove(os.path.join(proj, rel))


def kit_json(proj, **mudar):
    caminho = os.path.join(proj, "spec", "_fontes", "kit.json")
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    if mudar:
        for k, v in mudar.items():
            if v is None:
                dados.pop(k, None)
            else:
                dados[k] = v
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, indent=1)
    return dados


def ambiente(base):
    """A configuracao isolada: nem o HOME, nem o git global, nem a lista de termos da maquina entram."""
    home = os.path.join(base, "home")
    os.makedirs(home, exist_ok=True)
    cfg = os.path.join(base, "gitconfig")
    with open(cfg, "w"):
        pass
    env = {**os.environ, "HOME": home, "GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1", "PRUMO_SEM_DETECCAO": "1"}
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "NO_COLOR"):
        env.pop(var, None)
    return env


def rodar(env, proj, *args, kit=None, stdin=subprocess.DEVNULL):
    r = subprocess.run([sys.executable, os.path.join(kit or KIT, "atualizar.py"), "--projeto", proj, *args], env=env,
                       capture_output=True, text=True, cwd=env["HOME"], stdin=stdin)
    return r.returncode, r.stdout + r.stderr


def instalar(env, kit, projeto, runtimes, extra=()):
    os.makedirs(projeto, exist_ok=True)
    subprocess.run(["git", "init", "-q", projeto], env=env, check=True, capture_output=True)
    r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", projeto, "--runtimes", runtimes,
                        "--ignorar", "nao", "--versionar", "nenhum", "--trava", "nao", "--sem-perguntas", *extra],
                       env=env, capture_output=True, text=True, cwd=env["HOME"], stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("a instalacao de preparo falhou (%d):\n%s" % (r.returncode, (r.stdout + r.stderr)[-1500:]))


with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
    MANIFESTO = json.load(f)
INSTANCIAS = {i["destino"]: i for i in MANIFESTO["instancias"]}
AGENTE = ".claude/agents/etapa.md"          # com lacunas
FONTE = "spec/_fontes/juiz.md"              # sem lacunas
BACKUP = "spec/_fontes/backup.sh"           # executavel
LOCAL = ".claude/settings.local.json"
MCP = ".mcp.json"                           # com lacunas
OPENCODE = "opencode.json"                  # com lacunas
NAVEGADOR = ".claude/agents/navegador.md"   # de opcional
NAVEGADOR_OC = ".opencode/agents/navegador.md"
PORQUE = "o kit instala este arquivo, e ele não está no projeto"
ROTEIRO = (ler(os.environ.get("INSTANCIAS_ROTEIRO") or os.path.join(AQUI, "ATUALIZAR.md")) or b"").decode("utf-8")


def lista_a_mao(t):
    """Os destinos que o roteiro lista a mao, no formato `"destino|descricao"` do laco de conferencia."""
    return set(re.findall(r'^\s*"([\w./-]+)\|[^"\n]*"\s*\\?$', t, re.M))


def manda_ler_a_saida(t):
    """Um paragrafo do roteiro diz que as instancias que faltam saem do atualizar (`falta`, `voltou`, o maquina.json)."""
    return any("instâncias que faltam" in p and all(k in p for k in ("`atualizar.py`", "`maquina.json`", "`falta`",
                                                                     "`voltou`", "`--aplicar`"))
               for p in t.split("\n\n"))


def sem_quem_traga(da_saida, t):
    """As instancias do manifesto que ninguem traga: o caminho que o roteiro manda seguir (a saida do atualizar, ou a
    lista a mao) nao as cobre."""
    return sorted(set(INSTANCIAS) - (da_saida if manda_ler_a_saida(t) else lista_a_mao(t)))


def bloco_prometido(t):
    """O bloco bash do roteiro que tem a conferencia PROMETIDO E INEXISTENTE."""
    return next((b for b in re.findall(r"```bash\n(.*?)```", t, re.S) if "PROMETIDO E INEXISTENTE" in b), "")


def reconfigurar_no_roteiro(t, versao):
    """O roteiro traz o reconfigurar nas duas formas que a linha `escolhas` imprime: a do npx (a da porta npm) e a do
    clone (o python3 do kit)."""
    return all(f"{f} --projeto . --reconfigurar" in t
               for f in (f"npx @bsdesenv/prumo@{versao} instalar", 'python3 "$K/instalar.py"'))




def linha(saida, rotulo, destino):
    """A linha `rotulo  destino  (...)` da saida em texto, ou None."""
    m = re.search(r"^  %s +%s  \((.*)\)$" % (rotulo, re.escape(destino)), saida, re.M)
    return m.group(1) if m else None


with tempfile.TemporaryDirectory() as t:
    env = ambiente(t)
    modelo = os.path.join(t, "modelo")
    instalar(env, KIT, modelo, "claude,opencode", ("--opcional", "navegador=sim"))
    rc, saida = rodar(env, modelo)
    conferir("projeto em dia: sai 0 e sem linha de instancia", rc == 0 and not re.search(
        r"^  (falta|voltou) ", saida, re.M), "rc=%d\n%s" % (rc, saida))

    def projeto(nome, *sem, base=modelo):
        destino = os.path.join(t, nome)
        shutil.copytree(base, destino, symlinks=True)
        rodar(env, destino, "--aplicar")  # a memoria do agente mora por pasta de projeto: nasce na primeira volta
        apagar(destino, *sem)
        return destino

    # --- a instancia comum que falta: acusa, volta, diz por que --------------------------------------------
    proj = projeto("comum", AGENTE, FONTE)
    antes = ler(os.path.join(proj, "spec/_fontes/kit.json"))
    rc, saida = rodar(env, proj)
    conferir("instancia que falta: o diagnostico a lista como falta, diz por que e sai 1",
             rc == 1 and all(linha(saida, "falta", d) == PORQUE + "; o --aplicar o põe" for d in (AGENTE, FONTE)),
             "rc=%d\n%s" % (rc, saida))
    conferir("instancia que falta: o diagnostico nao escreve", not existe(proj, AGENTE) and not existe(proj, FONTE)
             and ler(os.path.join(proj, "spec/_fontes/kit.json")) == antes)
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("instancia que falta: o --aplicar a traz igual a origem, e a saida diz o que voltou e por que",
             all(ler(os.path.join(proj, d)) == ler(os.path.join(modelo, d)) and ler(os.path.join(proj, d))
                 for d in (AGENTE, FONTE))
             and all(linha(saida, "voltou", d) == PORQUE for d in (AGENTE, FONTE)), "rc=%d\n%s" % (rc, saida))
    conferir("instancia de lacuna: volta e e listada para a IA preencher; a sem lacuna, nao",
             "1 arquivo(s) que voltaram têm lacunas para a IA preencher" in saida and "\n  continue a atualização do prumo" in saida,
             saida)
    conferir("instancia que voltou: a saida fecha em 0 e o diagnostico seguinte nao acha falta",
             rc == 0 and rodar(env, proj)[0] == 0, "rc=%d" % rc)

    # --- as quatro que ja foram opcionais da pessoa: voltam como as outras, uma a uma -------------------------
    for destino in (BACKUP, LOCAL, MCP, OPENCODE):
        proj = projeto("quatro-" + os.path.basename(destino), destino)
        rc, saida = rodar(env, proj)
        conferir("%s apagado: o diagnostico a acusa e sai 1" % destino,
                 rc == 1 and linha(saida, "falta", destino) is not None, "rc=%d\n%s" % (rc, saida))
        rc, saida = rodar(env, proj, "--aplicar")
        conferir("%s apagado: o --aplicar o traz igual a origem, e o bit de execucao e o da origem" % destino,
                 ler(os.path.join(proj, destino)) == ler(os.path.join(modelo, destino))
                 and os.access(os.path.join(proj, destino), os.X_OK) == os.access(os.path.join(modelo, destino), os.X_OK)
                 and linha(saida, "voltou", destino) == PORQUE and rodar(env, proj)[0] == 0, "rc=%d\n%s" % (rc, saida))
    conferir("o backup.sh volta executavel", os.access(os.path.join(t, "quatro-backup.sh", BACKUP), os.X_OK))

    # --- de runtime: so com a trava instalada --------------------------------------------------------------
    SETTINGS, TRAVA = ".claude/settings.json", ".claude/hooks/safety-net.sh"
    proj = projeto("runtime", SETTINGS)
    rc, saida = rodar(env, proj)
    conferir("settings.json de runtime que falta, com a trava instalada: o diagnostico a lista e sai 1",
             rc == 1 and linha(saida, "falta", SETTINGS) is not None, "rc=%d\n%s" % (rc, saida))
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("settings.json de runtime: o --aplicar o traz de volta, igual a origem",
             ler(os.path.join(proj, SETTINGS)) == ler(os.path.join(modelo, SETTINGS))
             and linha(saida, "voltou", SETTINGS) is not None, "rc=%d\n%s" % (rc, saida))
    with open(os.path.join(proj, SETTINGS), "w") as f:
        f.write('{"meu": 1}\n')
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("settings.json que existe, mesmo diferente, nao e sobrescrito nem cobrado",
             ler(os.path.join(proj, SETTINGS)) == b'{"meu": 1}\n' and "voltou" not in saida
             and linha(saida, "falta", SETTINGS) is None, saida)
    travas = [p["destino"] for p in MANIFESTO["pecas"] if p.get("trava") and p["sinal"] in ("runtime", "claude")]
    proj = projeto("sem-trava", SETTINGS, *travas)
    rc, saida = rodar(env, proj)
    conferir("sem a trava instalada, o settings.json de runtime nao e cobrado (so a peca da trava falta)",
             linha(saida, "falta", SETTINGS) is None and re.search(r"^  falta +%s" % re.escape(TRAVA), saida, re.M) is not None,
             saida)

    # --- o sinal: a instancia de um agente que o projeto nao tem nao e cobrada ----------------------------------
    for runtimes, ausente in (("claude", OPENCODE), ("opencode", LOCAL)):
        so = os.path.join(t, "so-" + runtimes)
        instalar(env, KIT, so, runtimes)
        rc, saida = rodar(env, so)
        conferir("projeto so %s: a instancia do outro agente (%s) nao e cobrada nem volta" % (runtimes, ausente),
                 rc == 0 and not existe(so, ausente) and ausente not in saida, "rc=%d\n%s" % (rc, saida))

    # --- o opcional: so ligado ----------------------------------------------------------------------------------
    proj = projeto("desligado", NAVEGADOR, NAVEGADOR_OC)
    kit_json(proj, opcionais={"navegador": False})
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("opcional desligado no kit.json: o agente dele nao volta nem e cobrado, nos dois agentes",
             not existe(proj, NAVEGADOR) and not existe(proj, NAVEGADOR_OC) and "navegador.md" not in saida and rc == 0,
             "rc=%d\n%s" % (rc, saida))
    proj = projeto("pendente", NAVEGADOR, NAVEGADOR_OC)
    kit_json(proj, opcionais={})
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("opcional sem resposta (pendente): o agente dele nao volta nem e cobrado",
             not existe(proj, NAVEGADOR) and not existe(proj, NAVEGADOR_OC) and "navegador.md" not in saida and rc == 0,
             "rc=%d\n%s" % (rc, saida))
    proj = projeto("ligado", NAVEGADOR, NAVEGADOR_OC)
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("opcional ligado: o agente dele volta, nos dois agentes",
             existe(proj, NAVEGADOR) and existe(proj, NAVEGADOR_OC)
             and linha(saida, "voltou", NAVEGADOR) is not None and linha(saida, "voltou", NAVEGADOR_OC) is not None,
             "rc=%d\n%s" % (rc, saida))

    proj = projeto("opcionais-ruins", NAVEGADOR)
    kit_json(proj, opcionais=["navegador"])
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("kit.json com opcionais que nao e objeto: nao estoura, e o opcional conta como sem resposta",
             rc == 0 and not existe(proj, NAVEGADOR) and "Traceback" not in saida, "rc=%d\n%s" % (rc, saida))

    # --- o filtro le o opcional so no kit.json (true), e a instalacao tambem usa o padrao do catalogo, que o kit.json nao
    # grava: so equivalem enquanto nenhuma instancia for de opcional com padrao nao nulo (NAO CONFERIDO da T-1914) ---
    catalogo = MANIFESTO["opcionais"]
    de_opcional = {i["opcional"] for i in MANIFESTO["instancias"] if i.get("opcional")}
    conferir("toda instancia de opcional tem opcional no catalogo, e o padrao dele e nulo (o kit.json cobre a instalacao)",
             de_opcional and all(k in catalogo and catalogo[k].get("padrao") is None for k in de_opcional),
             str({k: catalogo.get(k, {}).get("padrao", "sem catalogo") for k in sorted(de_opcional)}))

    # --- a linha escolhas: cita o desligado, o comando que liga um e o dos que o kit recomenda ----------------
    def escolhas(nome, opcionais, sinal_release=False):
        proj = projeto(nome)
        kit_json(proj, opcionais=opcionais)
        if sinal_release:
            with open(os.path.join(proj, "commitlint.config.js"), "w") as f:
                f.write("module.exports = {};\n")
        rc, saida = rodar(env, proj)
        m = re.search(r"^  escolhas +(.*)$", saida, re.M)
        return proj, (m.group(1) if m else saida)

    def recomendado(l):
        """(nomes entre parenteses, comando) da frase dos que o kit recomenda, ou None"""
        m = re.search(r"Para ligar só os que o kit recomenda \(([^)]*)\): (.*)$", l)
        return (m.group(1), m.group(2)) if m else None

    proj, l = escolhas("escolhas-desligado", {"navegador": False, "custo": False})
    conferir("a linha escolhas cita os opcionais desligados, pelo nome", "desligados custo, navegador" in l, l)
    conferir("a linha escolhas traz um comando modelo que liga um",
             re.search(r"Para ligar um dos desligados: (?:npx \S+ instalar|python3 \S*instalar\.py) --projeto %s --reconfigurar --opcional NOME=sim"
                       % re.escape(proj), l) is not None, l)
    rec = recomendado(l)
    conferir("o recomendado liga o que o catalogo liga por padrao (custo) e deixa o navegador de fora",
             rec is not None and rec[0] == "custo" and rec[1].endswith("--reconfigurar --opcional custo=sim")
             and "navegador" not in rec[1], l)
    proj, l = escolhas("escolhas-recomendado-dois", {"custo": False, "rodape": False, "navegador": False})
    rec = recomendado(l)
    conferir("o recomendado e um comando so, com as flags juntas (custo e rodape)",
             rec is not None and rec[0] == "custo, rodape"
             and rec[1].endswith("--reconfigurar --opcional custo=sim --opcional rodape=sim"), l)
    proj, l = escolhas("escolhas-so-agente", {"navegador": False, "verificar-entrega": False})
    conferir("so desligado de decide agente: a linha cita e traz o comando de ligar um, sem recomendado",
             "desligados navegador, verificar-entrega" in l and "Para ligar um dos desligados" in l
             and recomendado(l) is None, l)
    proj, l = escolhas("escolhas-release-sem-sinal", {"release": False})
    conferir("release desligado, sem o sinal dele no projeto: a linha nao o cita (a instalacao o desligou, nao a pessoa), "
             "e sem outro desligado nao ha lista nem comando de ligar",
             "desligados" not in l and "--opcional" not in l and "recomenda" not in l, l)
    proj, l = escolhas("escolhas-release-sem-sinal-e-custo", {"release": False, "custo": False})
    conferir("release sem sinal junto de outro desligado: so o outro entra na lista e no recomendado",
             re.search(r"desligados custo( ·|\.)", l) and "release=sim" not in l
             and (recomendado(l) or ("", ""))[0] == "custo", l)
    proj, l = escolhas("escolhas-release-com-sinal", {"release": False}, sinal_release=True)
    rec = recomendado(l)
    conferir("release desligado, com o sinal dele no projeto: entra no recomendado",
             rec is not None and rec[0] == "release" and rec[1].endswith("--opcional release=sim")
             and "desligados release" in l, l)
    proj, l = escolhas("escolhas-desconhecido", {"que-o-kit-tirou": False})
    conferir("opcional gravado que o catalogo nao tem mais: a linha cita e nao estoura, e nao entra no recomendado",
             "desligados que-o-kit-tirou" in l and recomendado(l) is None, l)
    proj, l = escolhas("escolhas-ligado", {"navegador": True})
    conferir("sem opcional desligado, a linha escolhas fica como era: sem lista e sem comando de ligar",
             "desligados" not in l and "--opcional" not in l and "recomenda" not in l, l)

    # --- o roteiro nao guarda lista: nenhuma instancia do manifesto fica sem quem a traga ---------------------------
    completo = os.path.join(t, "completo")
    instalar(env, KIT, completo, "claude,opencode",
             tuple(x for k in sorted(de_opcional) for x in ("--opcional", "%s=sim" % k)))
    existem = [d for d in INSTANCIAS if existe(completo, d)]
    conferir("a instalacao com os dois agentes e todo opcional ligado traz as %d instancias do manifesto" % len(INSTANCIAS),
             len(existem) == len(INSTANCIAS), str(sorted(set(INSTANCIAS) - set(existem))))
    proj = projeto("todas-faltam", *existem, base=completo)
    rc, saida = rodar(env, proj)
    da_saida = {d for d in INSTANCIAS if linha(saida, "falta", d) is not None}
    lista = ".claude/guarda.json"  # com a trava instalada, quem a cria é a herança, e a tela a diz só na linha da guarda
    if re.search(r"^  guarda +o --aplicar cria %s " % re.escape(lista), saida, re.M):
        da_saida.add(lista)
    conferir("com todas as instancias apagadas, o diagnostico acusa cada uma do manifesto e sai 1",
             rc == 1 and da_saida == set(INSTANCIAS), "rc=%d, sem acusar: %s" % (rc, sorted(set(INSTANCIAS) - da_saida)))
    rc, saida = rodar(env, proj, "--aplicar")
    conferir("com todas apagadas, o --aplicar traz de volta cada uma, e o diagnostico seguinte fecha em 0",
             all(existe(proj, d) and linha(saida, "voltou", d) == PORQUE for d in INSTANCIAS if d != lista)
             and existe(proj, lista) and re.search(r"^  guarda +criada %s " % re.escape(lista), saida, re.M) is not None
             and rodar(env, proj)[0] == 0,
             "rc=%d" % rc)
    conferir("nenhuma instancia do manifesto fica sem quem a traga (a saida do atualizar que o roteiro manda ler, ou a lista dele)",
             not sem_quem_traga(da_saida, ROTEIRO), "%d sem quem a traga" % len(sem_quem_traga(da_saida, ROTEIRO)))
    conferir("o roteiro nao guarda lista a mao das instancias (uma lista incompleta engana)", not lista_a_mao(ROTEIRO),
             str(len(lista_a_mao(ROTEIRO))))
    conferir("mutacao: uma instancia fora da saida do atualizar, o caso reprova",
             sem_quem_traga(da_saida - {AGENTE}, ROTEIRO) == [AGENTE])
    conferir("mutacao: sem o paragrafo que manda ler a saida, o caso reprova",
             len(sem_quem_traga(da_saida, ROTEIRO.replace("instâncias que faltam", "x"))) == len(INSTANCIAS))
    conferir("mutacao: uma linha de lista a mao no roteiro, o caso reprova",
             lista_a_mao(ROTEIRO + '\n  ".claude/agents/pleno.md|x" \\\n') == {".claude/agents/pleno.md"} | lista_a_mao(ROTEIRO))

    # --- PROMETIDO E INEXISTENTE: cada agente do projeto, e o explore (nativo) fora -------------------------------
    BLOCO = bloco_prometido(ROTEIRO)

    def prometidos(bloco, proj):
        """(os que a conferencia acusa, os que ela deu como ok), cada um como (nome, agente)."""
        r = subprocess.run(["bash", "-c", bloco], cwd=proj, env=env, capture_output=True, text=True)
        achar = lambda rotulo: sorted(re.findall(r"^  %s +(\S+)(?: \((\w+)\))?$" % rotulo, r.stdout, re.M))
        return achar("PROMETIDO E INEXISTENTE"), [(n, rt) for n, rt in achar("ok") if rt]

    def com_roteamento(nome, *sem, base=completo):
        proj = projeto(nome, *sem, base=base)
        shutil.copy(os.path.join(KIT, "pecas", "spec", "templates", "roteamento.md"), os.path.join(proj, "spec", "roteamento.md"))
        return proj

    conferir("o roteiro tem o bloco da conferencia PROMETIDO E INEXISTENTE", BLOCO != "")
    proj = com_roteamento("prometido-em-dia")
    acusa, ok = prometidos(BLOCO, proj)
    conferir("projeto com os dois agentes e tudo no lugar: nada acusado, e confere cada agente (nao e vazio)",
             acusa == [] and ("pleno", "claude") in ok and ("pleno", "opencode") in ok and ("levantamento", "claude") in ok,
             "%s | %s" % (acusa, ok))
    conferir("o levantamento so existe no Claude Code (no OpenCode e o explore): nao e cobrado la", ("levantamento", "opencode") not in ok + acusa)
    conferir("o explore (nativo, sem arquivo) nao e cobrado nem aparece", all(n != "explore" for n, _ in ok + acusa))
    proj = com_roteamento("prometido-falta-um", ".opencode/agents/pleno.md")
    acusa, ok = prometidos(BLOCO, proj)
    conferir("o agente que falta so no OpenCode aparece, mesmo existindo no Claude Code", acusa == [("pleno", "opencode")],
             "%s" % acusa)
    proj = com_roteamento("prometido-falta-claude", ".claude/agents/levantamento.md")
    acusa, ok = prometidos(BLOCO, proj)
    conferir("o agente que falta so no Claude Code aparece, mesmo existindo no OpenCode", acusa == [("levantamento", "claude")],
             "%s" % acusa)
    proj = com_roteamento("prometido-sem-opencode-json", OPENCODE)
    acusa, ok = prometidos(BLOCO, proj)
    conferir("sem o opencode.json, o explore nativo nao e acusado (o opencode.json que falta e do atualizar)", acusa == [],
             "%s" % acusa)
    so_oc = os.path.join(t, "prometido-so-opencode")
    instalar(env, KIT, so_oc, "opencode", ("--opcional", "navegador=sim"))
    shutil.copy(os.path.join(KIT, "pecas", "spec", "templates", "roteamento.md"), os.path.join(so_oc, "spec", "roteamento.md"))
    acusa, ok = prometidos(BLOCO, so_oc)
    conferir("projeto so OpenCode: os agentes do Claude Code nao sao cobrados, e o que existe confere",
             acusa == [] and ("pleno", "opencode") in ok and all(rt == "opencode" for _, rt in ok), "%s | %s" % (acusa, ok))
    ou_dos_dois = '{ [ -f ".claude/agents/$a.md" ] || [ -f ".opencode/agents/$a.md" ]; }'
    proj = com_roteamento("prometido-mutante", ".opencode/agents/pleno.md")
    conferir("mutacao: aceitar o agente em qualquer dos dois, a falta em um deles some e o caso reprova",
             BLOCO.count('[ -f ".$rt/agents/$a.md" ]') == 1
             and prometidos(BLOCO.replace('[ -f ".$rt/agents/$a.md" ]', ou_dos_dois), proj)[0] != [("pleno", "opencode")])
    conferir("mutacao: o explore de volta na lista, o caso reprova",
             prometidos(BLOCO.replace("juiz-medio)", "juiz-medio|explore)"), proj)[0] != [("pleno", "opencode")])

    # --- o reconfigurar do roteiro e o que a linha escolhas imprime ------------------------------------------------
    versao = json.loads(ler(os.path.join(KIT, "package.json")))["version"]
    proj, l = escolhas("reconfigurar", {"navegador": False})
    m = re.search(r"Para mudar: (.+?) --projeto \S+ --reconfigurar", l)
    conferir("a linha escolhas imprime o reconfigurar pelo npx da versao (porta npm) ou pelo instalar.py do kit (clone)",
             m is not None and (m.group(1) == "npx @bsdesenv/prumo@%s instalar" % versao
                                or re.fullmatch(r"python3 \S*instalar\.py", m.group(1)) is not None), l)
    conferir("o roteiro traz o reconfigurar nessas duas formas", reconfigurar_no_roteiro(ROTEIRO, versao))
    conferir("mutacao: so o python3 <kit> no roteiro (a forma de antes), o caso reprova",
             not reconfigurar_no_roteiro(ROTEIRO.replace("npx @bsdesenv/prumo@%s instalar --projeto . --reconfigurar" % versao,
                                                         "python3 <kit>/instalar.py --projeto . --reconfigurar"), versao))
    conferir("mutacao: sem o python3 do clone no roteiro, o caso reprova",
             not reconfigurar_no_roteiro(ROTEIRO.replace('python3 "$K/instalar.py" --projeto . --reconfigurar', "x"), versao))

print("atualizar-instancias: %d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
