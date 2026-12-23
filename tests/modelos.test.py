#!/usr/bin/env python3
"""Harness de instalador/modelos.py: validação de modelo por harness, troca do campo model e gravação.

O opencode é um binário falso, que responde a `models` com uma lista, como o de verdade. Cada regra
tem caso que passa e caso que deve recusar, para o teste poder falhar.
"""
import json
import os
import shutil
import stat
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from instalador import modelos  # noqa: E402

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


tmp = tempfile.mkdtemp()
try:
    # opencode falso: `models` imprime a lista (com linhas de log que não são modelo); outro comando falha
    binario = os.path.join(tmp, "opencode")
    with open(binario, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n"
                "if [ \"$1\" = models ]; then\n"
                "  echo 'INFO carregando providers'\n"
                "  echo 'opencode-go/mimo-v2.6-flash'\n"
                "  echo 'google/gemini-x'\n"
                "  exit 0\n"
                "fi\n"
                "exit 2\n")
    os.chmod(binario, os.stat(binario).st_mode | stat.S_IEXEC)

    lista = modelos.listar_opencode(tmp, binario)
    conferir("listar: traz só os ids provedor/modelo, sem a linha de log",
             lista == ["google/gemini-x", "opencode-go/mimo-v2.6-flash"])
    conferir("listar: sem binário, devolve None (opencode não configurado)",
             modelos.listar_opencode(tmp, os.path.join(tmp, "nao-existe")) is None)

    sem_lista = os.path.join(tmp, "opencode-falha")
    with open(sem_lista, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\nexit 1\n")
    os.chmod(sem_lista, os.stat(sem_lista).st_mode | stat.S_IEXEC)
    conferir("listar: comando que falha devolve None", modelos.listar_opencode(tmp, sem_lista) is None)

    onde = os.path.join(tmp, "opencode-onde")  # o OpenCode lê o opencode.json da pasta que o PWD diz
    with open(onde, "w", encoding="utf-8") as f:
        f.write('#!/usr/bin/env python3\nimport os\nprint("pwd/" + os.path.basename(os.environ["PWD"]))\n'
                'print("cwd/" + os.path.basename(os.getcwd()))\n')
    os.chmod(onde, 0o755)
    outro = os.path.join(tmp, "outro-projeto")
    os.makedirs(outro)
    conferir("listar: na pasta do projeto, e não na do comando",
             modelos.listar_opencode(outro, onde) == ["cwd/outro-projeto", "pwd/outro-projeto"])

    # Claude: o que o Claude Code documenta por papel; o nome de provedor entra com aviso
    conferir("claude aceita alias haiku", modelos.aceita("claude", "haiku"))
    conferir("claude aceita id claude-sonnet-5-5", modelos.aceita("claude", "claude-sonnet-5-5"))
    conferir("claude: fable e inherit valem no leve e no pleno",
             all(modelos.aceita("claude", v, papel=p) for v in ("fable", "inherit") for p in ("leve", "pleno")))
    conferir("claude: inherit não vale na sessão principal, e o motivo diz onde vale",
             not modelos.aceita("claude", "inherit", papel="principal")
             and "no médio (pleno) e no leve" in modelos.recusa_claude("inherit", "principal"))
    conferir("claude: best, opusplan, default e [1m] valem na sessão principal",
             all(modelos.aceita("claude", v, papel="principal")
                 for v in ("best", "opusplan", "default", "sonnet[1m]", "opus[1m]", "claude-opus-4-6[1m]")))
    conferir("claude: opusplan não vale no agente",
             not modelos.aceita("claude", "opusplan", papel="leve")
             and "só vale no forte (principal)" in modelos.recusa_claude("opusplan", "leve"))
    conferir("claude: erro de digitação de alias é recusado com a sugestão",
             not modelos.aceita("claude", "sonet", papel="pleno")
             and "sonnet" in modelos.recusa_claude("sonet", "pleno"))
    arn = "arn:aws:bedrock:us-east-1:123456789012:application-inference-profile/abc123"
    conferir("claude: nome de provedor ou gateway entra, com aviso",
             modelos.aceita("claude", arn, papel="pleno") and modelos.aceita("claude", "gemini-x", papel="leve")
             and any(arn in a and "provedor" in a for a in modelos.avisos({"claude": {"pleno": arn}})))
    conferir("claude: o que o Claude Code documenta não gera aviso de nome",
             not any("não conhece o nome" in a for a in modelos.avisos(
                 {"claude": {"principal": "opusplan", "leve": "haiku", "pleno": "fable"}})))
    # O fable está no degrau do opus (decisão do dono, 09/12/2026); inherit não tem degrau
    conferir("claude: o fable fica no degrau do opus, no alias e no id",
             modelos.DEGRAU["fable"] == modelos.DEGRAU["opus"]
             and modelos._degrau_claude("claude-fable-5-2") == modelos.DEGRAU["opus"])
    conferir("claude: leve=fable com pleno=sonnet é degrau invertido, como leve=opus",
             any("é mais forte que o médio" in a for a in modelos.avisos({"claude": {"leve": "fable", "pleno": "sonnet"}}))
             and any("é mais forte que o médio" in a for a in modelos.avisos({"claude": {"leve": "opus", "pleno": "sonnet"}})))
    conferir("claude: fable e opus no mesmo degrau não geram aviso de degrau, e inherit não tem degrau",
             not any("é mais forte" in a for a in modelos.avisos({"claude": {"leve": "opus", "pleno": "fable"}}))
             and not any("é mais forte" in a for a in modelos.avisos({"claude": {"leve": "opus", "pleno": "inherit"}})))
    av_fable = modelos.avisos({"claude": {"pleno": "fable"}})
    conferir("claude: escolher o fable avisa que depende do plano, que o kit usa o opus e como fixar o opus",
             len(av_fable) == 1 and "depende do plano" in av_fable[0] and "opus" in av_fable[0]
             and "--modelo claude:pleno=opus" in av_fable[0])
    conferir("claude: sem fable escolhido, nenhum aviso de fable",
             not any("fable" in a for a in modelos.avisos({"claude": {"leve": "haiku", "pleno": "sonnet", "principal": "opus"}})))
    conferir("claude: o seletor oferece fable", "fable" in modelos.opcoes("claude", None))
    conferir("claude recusa id vazio ou com espaço", not modelos.aceita("claude", "") and not modelos.aceita("claude", "claude- x"))
    conferir("claude recusa injeção no valor", not modelos.aceita("claude", "sonnet; rm -rf ~"))

    # opencode: só o que a lista traz (M2: sem a lista, não está configurado)
    conferir("opencode aceita o id da lista", modelos.aceita("opencode", "google/gemini-x", lista))
    conferir("opencode recusa id fora da lista", not modelos.aceita("opencode", "google/gemini-y", lista))
    conferir("opencode recusa tudo sem lista (API não configurada)",
             not modelos.aceita("opencode", "google/gemini-x", None))
    conferir("opencode: opções são a lista", modelos.opcoes("opencode", lista) == lista)
    conferir("opencode sem lista: nenhuma opção", modelos.opcoes("opencode", None) == [])

    # trocar_model: só o campo model do cabeçalho
    agente = ("---\nname: pleno\nmodel: <MODELO_PLENO>\neffort: high\n---\n\n"
              "# Corpo\n\nmodel: <MODELO_PLENO> no texto, que não é cabeçalho\n")
    novo = modelos.trocar_model(agente, "sonnet")
    conferir("trocar_model: troca o campo do cabeçalho",
             novo is not None and "\nmodel: sonnet\n" in novo)
    conferir("trocar_model: o corpo não muda",
             novo is not None and novo.endswith("model: <MODELO_PLENO> no texto, que não é cabeçalho\n"))
    conferir("trocar_model: sem cabeçalho, não troca nada", modelos.trocar_model("# so corpo\n", "x") is None)
    conferir("trocar_model: cabeçalho sem campo model, não inventa um",
             modelos.trocar_model("---\nname: x\n---\n\nc\n", "x") is None)
    conferir("trocar_model: é idempotente",
             modelos.trocar_model(novo, "sonnet") == novo)

    # OpenCode sem modelo: a linha da lacuna sai, e volta no mesmo lugar quando alguém escolhe
    conferir("incluir: a linha entra logo abaixo do mode",
             modelos.trocar_model("---\nmode: subagent\nsteps: 3\n---\nc\n", "p/x", incluir=True)
             == "---\nmode: subagent\nmodel: p/x\nsteps: 3\n---\nc\n")
    conferir("incluir: sem mode, a linha entra no fim do cabeçalho; sem cabeçalho, nada",
             modelos.trocar_model("---\nname: x\n---\nc\n", "p/x", incluir=True) == "---\nname: x\nmodel: p/x\n---\nc\n"
             and modelos.trocar_model("# corpo\n", "p/x", incluir=True) is None)
    conferir("tirar_lacuna: o modelo que a pessoa escreveu fica, e a lacuna no corpo também",
             modelos.tirar_lacuna("---\nmodel: meu/modelo\n---\nmodel: <MODELO_LEVE>\n")
             == "---\nmodel: meu/modelo\n---\nmodel: <MODELO_LEVE>\n")
    pasta_pecas = os.path.join(os.path.dirname(AQUI), "pecas", "opencode", "agents")
    for nome in sorted(os.listdir(pasta_pecas)):
        with open(os.path.join(pasta_pecas, nome), encoding="utf-8") as f:
            peca = f.read()
        sem = modelos.tirar_lacuna(peca)
        conferir("peça %s: sem a linha não sobra modelo, e incluir depois dá o mesmo que trocar no lugar" % nome,
                 modelos.modelo_do_cabecalho(sem) is None and "<MODELO_" not in sem.split("\n---\n")[0]
                 and modelos.trocar_model(sem, "p/x", incluir=True) == modelos.trocar_model(peca, "p/x"))
    lacunas = {"model": "<MODELO_PRINCIPAL>", "small_model": "<MODELO_LEVE>", "outra": {"a": 1},
               "agent": {"explore": {"model": "<MODELO_PRINCIPAL>"}}}
    conferir("opencode.json sem a lacuna: sem as chaves de modelo e sem objeto vazio, o resto igual",
             modelos.sem_lacuna_opencode(lacunas) == {"outra": {"a": 1}})
    conferir("opencode.json sem a lacuna: o que a pessoa escreveu fica, no explore e nos outros agentes",
             modelos.sem_lacuna_opencode({"model": "meu/m", "agent": {"explore": {"model": "<MODELO_PRINCIPAL>",
                                                                                  "steps": 2}, "outro": {}}})
             == {"model": "meu/m", "agent": {"explore": {"steps": 2}, "outro": {}}})

    # aplicar: grava nos agentes e no opencode.json, e não toca no que não é do modelo
    proj = os.path.join(tmp, "projeto")
    for pasta in (".claude/agents", ".opencode/agents"):
        os.makedirs(os.path.join(proj, pasta))
    for rel, papel_placeholder in ((".claude/agents/mecanico.md", "<MODELO_LEVE>"),
                                   (".claude/agents/pleno.md", "<MODELO_PLENO>"),
                                   (".opencode/agents/pleno.md", "<MODELO_PLENO>")):
        with open(os.path.join(proj, rel), "w", encoding="utf-8") as f:
            f.write("---\nname: x\nmodel: %s\n---\n\ncorpo\n" % papel_placeholder)
    with open(os.path.join(proj, "opencode.json"), "w", encoding="utf-8") as f:
        json.dump({"$schema": "x", "model": "<MODELO_PRINCIPAL>", "small_model": "<MODELO_LEVE>",
                   "agent": {"explore": {"model": "<MODELO_PRINCIPAL>"}},
                   "mcp": {"servidor-exemplo": {"command": ["servidor", "<CAMINHO_DO_SERVIDOR>"]}}}, f)

    escolhas = {"claude": {"leve": "haiku", "pleno": "sonnet"},
                "opencode": {"principal": "google/gemini-x", "leve": "opencode-go/mimo-v2.6-flash",
                             "pleno": "google/gemini-x"}}
    r = modelos.aplicar(proj, escolhas)
    conferir("aplicar: mecanico do Claude recebe o leve",
             "model: haiku" in open(os.path.join(proj, ".claude/agents/mecanico.md"), encoding="utf-8").read())
    conferir("aplicar: pleno do Claude recebe o pleno",
             "model: sonnet" in open(os.path.join(proj, ".claude/agents/pleno.md"), encoding="utf-8").read())
    conferir("aplicar: pleno do opencode recebe o pleno",
             "model: google/gemini-x" in open(os.path.join(proj, ".opencode/agents/pleno.md"), encoding="utf-8").read())
    # A etapa é do papel principal nos dois harness: o modelo da sessão, não o do worker.
    conferir("papéis: a etapa é do papel principal no Claude e no opencode",
             modelos.AGENTES_POR_PAPEL["claude"].get(".claude/agents/etapa.md") == "principal"
             and modelos.AGENTES_POR_PAPEL["opencode"].get(".opencode/agents/etapa.md") == "principal")
    # O condutor é do degrau pleno nos dois harness: a fase conduzida não gasta o degrau principal.
    conferir("papéis: o condutor é do pleno no Claude e no opencode",
             modelos.AGENTES_POR_PAPEL["claude"].get(".claude/agents/condutor.md") == "pleno"
             and modelos.AGENTES_POR_PAPEL["opencode"].get(".opencode/agents/condutor.md") == "pleno")
    # Os juízes seguem a tabela da D10 nos dois runtimes: o forte no papel do modelo forte, o médio no outro.
    D10 = {"claude": {".claude/agents/juiz-forte.md": "principal", ".claude/agents/juiz-medio.md": "pleno"},
           "opencode": {".opencode/agents/juiz-forte.md": "pleno", ".opencode/agents/juiz-medio.md": "principal"}}
    conferir("papéis: os juízes seguem a tabela da D10 nos dois runtimes",
             all(modelos.AGENTES_POR_PAPEL[rt].get(rel) == papel for rt, juizes in D10.items()
                 for rel, papel in juizes.items()))
    # aplicar: o modelo de cada juiz vem do papel; o model que o projeto escreveu num juiz não é trocado
    lacuna_juiz = {".claude/agents/juiz-forte.md": "<MODELO_PRINCIPAL>",
                   ".claude/agents/juiz-medio.md": "<MODELO_PLENO>",
                   ".opencode/agents/juiz-forte.md": "<MODELO_PLENO>",
                   ".opencode/agents/juiz-medio.md": "<MODELO_PRINCIPAL>"}

    def juizes_em(pasta, proprio=None):
        for rel, lacuna in lacuna_juiz.items():
            caminho = os.path.join(pasta, rel)
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write("---\nname: juiz\nmodel: %s\n---\n\ncorpo\n" % (proprio or {}).get(rel, lacuna))
        return pasta

    def modelo_em(pasta, rel):
        with open(os.path.join(pasta, rel), encoding="utf-8") as f:
            return modelos.modelo_do_cabecalho(f.read())

    base = juizes_em(os.path.join(tmp, "juizes"))
    modelos.aplicar(base, {"claude": {"principal": "opus", "pleno": "sonnet"},
                           "opencode": {"principal": "google/gemini-x", "pleno": "google/gemini-y"}})
    conferir("aplicar: cada juiz recebe o modelo do seu papel",
             [modelo_em(base, rel) for rel in lacuna_juiz] == ["opus", "sonnet", "google/gemini-y", "google/gemini-x"])
    proprio = juizes_em(os.path.join(tmp, "juizes-proprio"), {".claude/agents/juiz-medio.md": "meu-juiz"})
    modelos.aplicar(proprio, {"claude": {"principal": "opus", "pleno": "sonnet"}},
                    {"claude": {"principal": "padrao", "pleno": "padrao"}})
    conferir("aplicar: o juiz com model próprio do projeto fica como está, e o placeholder recebe o papel",
             modelo_em(proprio, ".claude/agents/juiz-medio.md") == "meu-juiz"
             and modelo_em(proprio, ".claude/agents/juiz-forte.md") == "opus")
    for rel in (".claude/agents/etapa.md", ".opencode/agents/etapa.md"):
        with open(os.path.join(proj, rel), "w", encoding="utf-8") as f:
            f.write("---\nname: etapa\nmodel: <MODELO_PRINCIPAL>\n---\n\ncorpo\n")
    modelos.aplicar(proj, {"claude": {"principal": "opus"}, "opencode": {"principal": "google/gemini-x"}})
    conferir("aplicar: a etapa do Claude recebe o principal",
             "model: opus" in open(os.path.join(proj, ".claude/agents/etapa.md"), encoding="utf-8").read())
    conferir("aplicar: a etapa do opencode recebe o principal",
             "model: google/gemini-x" in open(os.path.join(proj, ".opencode/agents/etapa.md"), encoding="utf-8").read())
    oc = json.load(open(os.path.join(proj, "opencode.json"), encoding="utf-8"))
    conferir("aplicar: opencode.json: model é o principal, small_model é o leve, explore segue o principal",
             oc["model"] == "google/gemini-x" and oc["small_model"] == "opencode-go/mimo-v2.6-flash"
             and oc["agent"]["explore"]["model"] == "google/gemini-x")
    conferir("aplicar: o resto do opencode.json fica como estava",
             oc["$schema"] == "x" and oc["mcp"]["servidor-exemplo"]["command"][1] == "<CAMINHO_DO_SERVIDOR>")
    # D16: o opencode.json que o kit traz não tem o bloco mcp: o servidor de stack é do segundo passo.
    modelo_oc = json.load(open(os.path.join(os.path.dirname(AQUI), "pecas", "mcp", "opencode.json"), encoding="utf-8"))
    conferir("pecas/mcp/opencode.json: sem o bloco mcp (D16)", "mcp" not in modelo_oc)
    # sem escolha para o opencode, o opencode.json e os agentes do opencode não são tocados
    so_claude = os.path.join(tmp, "so-claude")
    os.makedirs(os.path.join(so_claude, ".opencode/agents"))
    with open(os.path.join(so_claude, ".opencode/agents/pleno.md"), "w", encoding="utf-8") as f:
        f.write("---\nmodel: <MODELO_PLENO>\n---\n")
    with open(os.path.join(so_claude, "opencode.json"), "w", encoding="utf-8") as f:
        f.write('{"model": "<MODELO_PRINCIPAL>"}')
    modelos.aplicar(so_claude, {"claude": {"leve": "haiku"}})
    conferir("aplicar: sem escolha para o opencode, o opencode.json fica como estava",
             open(os.path.join(so_claude, "opencode.json"), encoding="utf-8").read() == '{"model": "<MODELO_PRINCIPAL>"}')
    conferir("aplicar: sem escolha para o opencode, o agente do opencode fica como estava",
             "model: <MODELO_PLENO>" in open(os.path.join(so_claude, ".opencode/agents/pleno.md"), encoding="utf-8").read())
    # o padrão sem resposta explícita não troca o modelo que o projeto escreveu
    protegido = os.path.join(tmp, "protegido")
    os.makedirs(os.path.join(protegido, ".claude/agents"))
    with open(os.path.join(protegido, ".claude/agents/mecanico.md"), "w", encoding="utf-8") as f:
        f.write("---\nname: mecanico\nmodel: meu-modelo-custom\n---\ncorpo\n")
    with open(os.path.join(protegido, ".claude/agents/pleno.md"), "w", encoding="utf-8") as f:
        f.write("---\nname: pleno\nmodel: <MODELO_PLENO>\n---\ncorpo\n")
    with open(os.path.join(protegido, "opencode.json"), "w", encoding="utf-8") as f:
        json.dump({"model": "projeto/meu-principal", "small_model": "<MODELO_LEVE>"}, f)
    r = modelos.aplicar(protegido, {"claude": {"leve": "haiku", "pleno": "sonnet"},
                                    "opencode": {"principal": "google/gemini-x",
                                                 "leve": "google/gemini-mini"}},
                        {"claude": {"leve": "padrao", "pleno": "padrao"},
                         "opencode": {"principal": "padrao", "leve": "padrao"}})
    mecanico = open(os.path.join(protegido, ".claude/agents/mecanico.md"), encoding="utf-8").read()
    pleno = open(os.path.join(protegido, ".claude/agents/pleno.md"), encoding="utf-8").read()
    oc = json.load(open(os.path.join(protegido, "opencode.json"), encoding="utf-8"))
    conferir("padrão sem resposta: o model próprio do agente fica intacto",
             "model: meu-modelo-custom" in mecanico
             and any("model próprio preservado" in l for l in r["pulado"]))
    conferir("padrão sem resposta: o placeholder do agente recebe o padrão",
             "model: sonnet" in pleno)
    conferir("padrão sem resposta: o model próprio do opencode.json fica intacto",
             oc["model"] == "projeto/meu-principal"
             and any("modelo próprio preservado" in l for l in r["pulado"]))
    conferir("padrão sem resposta: o placeholder do small_model recebe o padrão",
             oc["small_model"] == "google/gemini-mini")
    modelos.aplicar(protegido, {"claude": {"leve": "haiku"}},
                    {"claude": {"leve": "flag"}})
    conferir("flag explícita sobrescreve o model próprio do agente",
             "model: haiku" in open(os.path.join(protegido, ".claude/agents/mecanico.md"),
                                    encoding="utf-8").read())
    conferir("modelo_do_cabecalho lê só o cabeçalho",
             modelos.modelo_do_cabecalho("---\nmodel: x\n---\nmodel: y\n") == "x"
             and modelos.modelo_do_cabecalho("# sem cabeçalho\n") is None)
    # a regra do opencode.json é pura: o remover usa a mesma para reconhecer a gravação
    base = {"model": "<MODEO_PRINCIPAL>", "small_model": "<MODEO_LEVE>"}
    novo = modelos.com_modelos_opencode(base, {"principal": "google/gemini-x", "leve": "google/gemini-mini"})
    conferir("com_modelos_opencode: model, small_model e explore gravados",
             novo["model"] == "google/gemini-x" and novo["small_model"] == "google/gemini-mini"
             and novo["agent"]["explore"]["model"] == "google/gemini-x")
    conferir("com_modelos_opencode: o dict de entrada não é tocado",
             base["model"] == "<MODEO_PRINCIPAL>" and "agent" not in base
             and modelos.com_modelos_opencode(base, {}) == base)
    # os avisos de degrau: só o que o nome diz; entre provedores, nada a inventar
    conferir("degrau: alias e id claude-<tier>-... caem na mesma escada",
             modelos._degrau_claude("haiku") == modelos._degrau_claude("claude-haiku-4-5")
             and modelos._degrau_claude("sonnet") == modelos._degrau_claude("claude-sonnet-5-5")
             and modelos._degrau_claude("claude-3-7") is None)
    conferir("avisos: leve acima do pleno vira aviso com a troca no comando",
             modelos.avisos({"claude": {"leve": "sonnet", "pleno": "haiku"}})
             == ["No Claude Code, o modelo leve (sonnet) é mais forte que o médio (haiku). Funciona, mas as tarefas "
                 "simples saem mais caras que as difíceis.\nPara trocar os dois: --modelo claude:pleno=sonnet "
                 "--modelo claude:leve=haiku"])
    conferir("avisos: a inversão vale pelo id claude-<tier>-... também",
             len(modelos.avisos({"claude": {"leve": "claude-sonnet-5-5", "pleno": "claude-haiku-4-5"}})) == 1)
    conferir("já escolhido: a lista marca o modelo dos degraus acima, e junta os dois quando é o mesmo",
             modelos.dicas_ja_escolhidos("opencode", "pleno", {"pleno": "p/a", "principal": "p/b"}) == {}
             and modelos.dicas_ja_escolhidos("opencode", "principal", {"pleno": "p/a", "principal": "p/b"})
             == {"p/a": "já é o forte"}
             and modelos.dicas_ja_escolhidos("opencode", "leve", {"pleno": "p/a", "principal": "p/b"})
             == {"p/a": "já é o forte", "p/b": "já é o médio"}
             and modelos.dicas_ja_escolhidos("opencode", "leve", {"pleno": "p/a", "principal": "p/a"})
             == {"p/a": "já é o forte e o médio"})
    fundidos = modelos.avisos({"claude": {"leve": "haiku", "pleno": "haiku"},
                               "opencode": {"leve": "p/a", "pleno": "p/a"}})
    conferir("avisos: o mesmo id no leve e no pleno funde os degraus, com o nome deles em cada assistente",
             fundidos == ["No %s, o modelo %s e o leve são o mesmo (%s). Funciona, mas os dois degraus viram um, e as "
                          "tarefas simples pagam o preço do %s.\nPara trocar: --modelo %s:pleno=ID ou --modelo "
                          "%s:leve=ID" % (nome, degrau, modelo, degrau, rt, rt)
                          for nome, degrau, modelo, rt in (("Claude Code", "médio", "haiku", "claude"),
                                                           ("OpenCode", "forte", "p/a", "opencode"))])
    na_tela = modelos.avisos({"claude": {"leve": "sonnet", "pleno": "haiku", "principal": "haiku"},
                              "opencode": {"leve": "p/a", "pleno": "p/a"}}, True)
    conferir("avisos: diante das perguntas, o fim manda voltar, sem comando",
             len(na_tela) == 3 and all(a.endswith("escolha Voltar e corrigir.") and "--modelo" not in a for a in na_tela))
    conferir("avisos: nenhum traz o nome interno do papel nem do agente fora do comando",
             not any(nome in a.split("\nPara ")[0] for a in modelos.avisos(
                 {"claude": {"principal": "x y", "pleno": "fable", "leve": "fable"},
                  "opencode": {"principal": "p/a", "pleno": "p/a", "leve": "p/a"}})
                 for nome in ("principal", "pleno", "mecanico", "juiz", "aviso:")))
    conferir("avisos: escada correta e provedores distintos não avisam",
             modelos.avisos({"claude": {"leve": "haiku", "pleno": "sonnet"},
                             "opencode": {"leve": "google/gemini-mini", "pleno": "google/gemini-x"}}) == [])
    conferir("avisos: id do Claude sem tier legível não avisa",
             modelos.avisos({"claude": {"leve": "claude-3-7", "pleno": "claude-4-1"}}) == [])
    conferir("avisos: papel sem resposta não avisa",
             modelos.avisos({"claude": {"leve": "sonnet"}, "opencode": {"pleno": "google/gemini-x"}}) == [])
    # principal igual a pleno avisa (D13) e iguala os dois juízes no aplicar; principal diferente não avisa
    igual = juizes_em(os.path.join(tmp, "juizes-iguais"))
    modelos.aplicar(igual, {"claude": {"principal": "opus", "pleno": "opus"}})
    conferir("aviso: o mesmo modelo no principal e no pleno iguala os juízes",
             modelos.avisos({"claude": {"principal": "opus", "pleno": "opus"}}) == [
                 "No Claude Code, o modelo forte e o médio são o mesmo (opus). Funciona, mas quem confere o trabalho "
                 "usa o mesmo modelo de quem o fez.\nPara trocar: --modelo claude:principal=ID ou --modelo "
                 "claude:pleno=ID"]
             and modelos.avisos({"claude": {"principal": "opus", "pleno": "sonnet"}}) == []
             and modelo_em(igual, ".claude/agents/juiz-forte.md") == modelo_em(igual, ".claude/agents/juiz-medio.md")
             == "opus")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"modelos: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
