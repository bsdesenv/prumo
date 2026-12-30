#!/usr/bin/env python3
"""Prova o leitor do ambiente de IA: o que sai de um projeto com o kit, com um assistente e com os dois, e o que
nunca sai.

Cada parte da tela Ambiente vem preenchida; toda trava e todo aviso do kit têm frase no catálogo; nenhuma chave
plantada na configuração chega ao objeto; o que pede atenção é dito; entrada ruim vira limite, sem lançar.
Uso: python3 tests/painel-ambiente.test.py
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador import modelos  # noqa: E402
from instalador.painel import ambiente, contrato, terminal  # noqa: E402
from instalador.painel.desenho import telas  # noqa: E402
from instalador.painel.git import Repo  # noqa: E402

FALHAS = []
TOTAL = 0


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (str(detalhe)[:600],) if detalhe else ""))


def lugar(p, git=True):
    if not git:
        return contrato.Lugar(p.pasta)
    comum = p.git("rev-parse", "--absolute-git-dir")
    return contrato.Lugar(p.pasta, gitdir=comum, comum=comum, projeto=Repo(p.pasta))


def ler(caso, p, git=True):
    amb, limites = ambiente.ler(lugar(p, git))
    retrato = contrato.vazio()
    retrato["ambiente"], retrato["limites"] = amb, limites
    erros = contrato.conferir(retrato)
    conferir("%s: o pedaço passa no contrato" % caso, erros == [], erros[:3])
    return amb, limites


def mudar(p, rel, muda):
    try:
        dados = json.loads(p.ler(rel))
    except OSError:
        dados = {}
    muda(dados)
    p.escrever(rel, json.dumps(dados, indent=2) + "\n")


def na_tela(p, amb, kit=""):
    """A tela Ambiente no README e no terminal, numa linha só cada, sem marcação."""
    retrato = contrato.vazio()
    retrato["ambiente"], retrato["projeto"]["kit"] = amb, kit
    md = telas.desenhar(retrato)["telas/ambiente.md"]
    return [" ".join(re.sub(r"<[^>]*>|\*\*", " ", t).replace("\u2060", "").split())
            for t in (md, terminal.tela("ambiente", retrato, 120))]


def textos(amb):
    return " | ".join(a["texto"] for a in amb["atencao"])


def de(amb, parte, **campos):
    return [x for x in amb[parte] if all(x[k] == v for k, v in campos.items())]


# O catálogo, contra o que o kit instala
with open(ambiente.CATALOGO, encoding="utf-8") as f:
    CATALOGO = json.load(f)
with open(os.path.join(RAIZ, "maquina.json"), encoding="utf-8") as f:
    MANIFESTO = json.load(f)


def pecas(pasta, serve):
    return {n for n in os.listdir(os.path.join(RAIZ, "pecas", pasta))
            if os.path.isfile(os.path.join(RAIZ, "pecas", pasta, n)) and serve(n)}


DO_KIT = {
    "claude": pecas("claude/hooks", lambda n: n.endswith((".py", ".sh")) and not n.endswith(".test.py")),
    "opencode": pecas("opencode/plugins", lambda n: n.endswith((".js", ".ts"))),
    "git": pecas("hooks", lambda n: not n.endswith(".test.sh")),
}
for onde, nomes in DO_KIT.items():
    frases = CATALOGO["ganchos"][onde]
    conferir("toda trava e todo aviso do kit têm frase no catálogo", set(frases) == nomes,
             "%s: sem frase %s; sobrando %s" % (onde, sorted(nomes - set(frases)), sorted(set(frases) - nomes)))
    for nome, dados in frases.items():
        faz = dados if onde == "git" else dados["faz"]
        conferir("a frase de %s diz o que ela faz" % nome, len(faz) > 20 and faz.endswith("."), faz)
OPCIONAL = {os.path.basename(x["origem"]): x.get("opcional") for x in MANIFESTO["pecas"]}
for onde in ("claude", "opencode"):
    for nome, dados in CATALOGO["ganchos"][onde].items():
        conferir("o extra de %s é o do manifesto" % nome, dados.get("extra") == OPCIONAL.get(nome))
conferir("os extras do catálogo são os do kit", set(CATALOGO["extras"]) == set(MANIFESTO["opcionais"]))
for assistente, por_agente in modelos.AGENTES_POR_PAPEL.items():
    esperado = {os.path.basename(c)[:-3]: papel for c, papel in por_agente.items()}
    conferir("o papel de cada agente é o do instalador (%s)" % assistente,
             CATALOGO["agentes"][assistente] == esperado)
    degraus = [ambiente.DEGRAUS[CATALOGO["papeis"][assistente][p]] for p in modelos.ESCADA[assistente]]
    conferir("o degrau de cada papel é o do instalador (%s)" % assistente,
             list(CATALOGO["papeis"][assistente]) == list(modelos.ESCADA[assistente])
             and degraus == list(modelos.NOMES_DEGRAU))
with open(os.path.join(RAIZ, "pecas", "claude", "settings.json"), encoding="utf-8") as f:
    NEGADOS = json.load(f)["permissions"]["deny"]
conferir("os protegidos do catálogo são os do settings.json do kit",
         CATALOGO["protegidos"] == list(dict.fromkeys(
             m.group(1) for m in (re.fullmatch(r"(?:Read|Edit)\((.*)\)", x) for x in NEGADOS) if m)))

# O programa e o servidor de um MCP
PROGRAMAS = (
    ("npx", "npx"), (["/opt/ferramentas/bin/servidor", "--token", "x"], "servidor"),
    ("npx -y pacote --api-key SEGREDO", "npx"), ("CHAVE=SEGREDO node servidor.js", "node"),
    ('CHAVE="a SEGREDO b" node x.js', "node"), ('CHAVE="sem fim node', ""), ("--token SEGREDO", ""),
    ("X-API-KEY=SEGREDO node", ""), ("https://a.test/SEGREDO", ""), (["CHAVE=SEGREDO"], ""), ([], ""), (7, ""),
    ("A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6", ""), ("programa?chave=SEGREDO", ""),
)
for comando, esperado in PROGRAMAS:
    conferir("programa de %r" % (comando,), ambiente._programa(comando) == esperado, ambiente._programa(comando))
ENDERECOS = (
    ("https://mcp.exemplo.test/v1?k=SEGREDO", "mcp.exemplo.test"),
    ("https://%s@mcp.exemplo.test:8443/x" % "ana:SEGREDO", "mcp.exemplo.test"),
    ("ana:SEGREDO@mcp.exemplo.test/x", "mcp.exemplo.test"), ("mcp.exemplo.test/SEGREDO", "mcp.exemplo.test"),
    ("http://localhost:3000/sse", "localhost"), ("http://rastreio:3000/sse", "rastreio"),
    ("http://[::1]:3000/sse", "::1"), ("http://127.0.0.1:9222", "127.0.0.1"),
    ("https://%s@mcp.exemplo.test" % "ana:12/SEGREDO", ""),
    ("https://%s@mcp.exemplo.test" % "ana:abc#SEGREDO", ""),
    ("https://%s@mcp.exemplo.test" % "u:p@SEGREDO/resto", ""), ("https://ana:SEGREDO", ""), ("ana:SEGREDO", ""),
    ("SEGREDO", ""), ("https://A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6.exemplo.test", ""), ("${URL_DO_MCP}/x", ""),
    ("https://a.test/x SEGREDO", ""), (None, ""),
)
for endereco, esperado in ENDERECOS:
    conferir("servidor de %r" % (endereco,), ambiente._servidor(endereco) == esperado, ambiente._servidor(endereco))

campos = ambiente._cabecalho('---\nname: "x"\ndescription: |\n  Primeira frase.\n  Segunda.\nmodel: haiku\n---\ncorpo')
conferir("o cabeçalho junta o texto em várias linhas",
         campos == {"name": "x", "description": "Primeira frase. Segunda.", "model": "haiku"}, campos)

with banca.Maquina() as m:
    # Cada parte preenchida: com um assistente, com o outro e com os dois
    for caso, assistentes in (("os dois", "claude,opencode"), ("só Claude Code", "claude"),
                              ("só OpenCode", "opencode")):
        p = m.projeto(caso.replace(" ", "-"), assistentes=assistentes, remoto=False)
        em_uso = assistentes.split(",")
        p.escrever("CLAUDE.md", "# x\n\numa linha\n")
        p.escrever("AGENTS.md", "# x\n")
        if "opencode" in em_uso:
            mudar(p, "opencode.json", lambda d: d.update(mcp={
                "rastreio": {"type": "remote", "url": "https://mcp.exemplo.test/v1", "enabled": True}}))
        amb, limites = ler(caso, p)
        conferir("%s: nada deixou de ser lido" % caso, limites == [], limites)
        for parte in ("assistentes", "modelos", "agentes", "ganchos", "permissoes", "mcp", "skills", "extras",
                      "instrucoes"):
            conferir("%s: %s preenchido" % (caso, parte), amb[parte])
        conferir("%s: os ganchos do git ligados, com nome e frase" % caso,
                 amb["git"]["ligados"] is True and amb["git"]["ganchos"]
                 and all(g["faz"] != "gancho deste projeto" for g in amb["git"]["ganchos"]), amb["git"])
        conferir("%s: os assistentes em uso" % caso,
                 [a["id"] for a in amb["assistentes"] if a["ligado"]] == em_uso, amb["assistentes"])
        for parte in ("modelos", "agentes", "permissoes"):
            conferir("%s: %s só dos assistentes em uso" % (caso, parte),
                     {x["assistente"] for x in amb[parte]} == set(em_uso), amb[parte][:2])
        conferir("%s: o kit instalado não tem gancho de fora dele" % caso,
                 all(g["doKit"] and g["ligado"] and g["faz"] for g in amb["ganchos"]),
                 [g for g in amb["ganchos"] if not (g["doKit"] and g["ligado"])])
        conferir("%s: o consumo vem vazio" % caso, amb["consumo"] == contrato.vazio()["ambiente"]["consumo"])
        conferir("%s: as linhas das instruções" % caso,
                 amb["instrucoes"] == [{"arquivo": "CLAUDE.md", "linhas": 3}, {"arquivo": "AGENTS.md", "linhas": 1}])
        if "claude" in em_uso:
            conferir("%s: a trava e o aviso" % caso, {g["tipo"] for g in amb["ganchos"]} == {"trava", "aviso"})
            conferir("%s: os protegidos vêm do kit" % caso,
                     ".env" in de(amb, "permissoes", assistente="claude")[0]["protegidos"])
            conferir("%s: os dois servidores do kit, pelo programa" % caso,
                     [(x["nome"], x["alvo"], x["ligado"]) for x in de(amb, "mcp", assistente="claude")]
                     == [("chrome-devtools-mcp", "chrome-devtools-mcp", True), ("context7", "npx", True)], amb["mcp"])
            conferir("%s: o modelo que falta escolher pede atenção" % caso, "etapa, juiz-forte" in textos(amb))
            conferir("%s: o degrau do agente" % caso,
                     de(amb, "agentes", nome="mecanico", assistente="claude")[0]["degrau"] == "leve")
        else:
            conferir("%s: projeto em ordem não pede atenção" % caso, amb["atencao"] == [], amb["atencao"])

    # As chaves
    p = m.projeto("chaves", remoto=False)
    chaves = p.plantar_chaves()

    def nova(onde, antes="", depois=""):
        chaves[onde] = banca.chave()
        return antes + chaves[onde] + depois

    mudar(p, ".mcp.json", lambda d: d["mcpServers"].update({
        "texto-unico": {"command": "npx -y x --api-key " + nova("comando em texto único")},
        "variavel": {"command": nova("variável antes do programa", "CHAVE=", " servidor")},
        "citada": {"command": nova("variável entre aspas", 'CHAVE="a ', ' b" servidor')},
        "sem-esquema": {"url": nova("endereço sem esquema", "ana:", "@mcp.exemplo.test/x")},
        "senha-partida": {"url": nova("senha com barra", "https://ana:1/", "@mcp.exemplo.test")},
        "so-a-chave": {"url": nova("chave no lugar do endereço")},
        "programa-chave": {"command": nova("chave no lugar do programa")},
        nova("chave no nome do servidor"): {"command": "npx"}}))
    mudar(p, ".claude/settings.json", lambda d: d["hooks"]["Stop"][0]["hooks"].extend([
        {"type": "command", "command": nova("texto solto no gancho", "curl -d ", " https://a.test/x")},
        {"type": "command", "command": nova("consulta no arquivo do gancho", "sh scripts/envia.sh?token=")},
        {"type": "command", "command": nova("argumento colado no arquivo", "sh scripts/liga.sh --chave=")},
        {"type": "command", "command": "python3", "args": [nova("argumento separado do gancho")]},
        {"type": "command", "command": nova("aspas sem fim", 'echo "')},
        {"type": "http", "url": "https://a.test/" + nova("gancho de endereço")},
        {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso-lote.py" ' + nova("do kit")}]))
    mudar(p, ".claude/settings.json", lambda d: d.update(
        model=nova("modelo da sessão"), env={"X": nova("env do projeto")},
        statusLine={"type": "command", "command": nova("linha de estado")}))
    mudar(p, "spec/_fontes/kit.json", lambda d: d.update(
        modelos={"claude": {"principal": nova("modelo no kit.json")}},
        opcionais={"custo": nova("valor de extra"), nova("nome de extra"): True}))
    mudar(p, "opencode.json", lambda d: d.update(
        model=nova("modelo do OpenCode", "exemplo/"), plugin=[nova("plugin por endereço", "https://a.test/")],
        permission={"bash": {"curl " + nova("permissão do OpenCode"): "allow"}}))
    p.escrever(".claude/agents/meu.md", "---\nname: %s\nmodel: %s\ndescription: meu\n---\n" % (
        nova("nome de agente"), nova("modelo de agente")))
    p.escrever("CLAUDE.md", nova("corpo das instruções") + "\n")
    p.git("config", "core.hooksPath", nova("pasta de ganchos", "/tmp/"))
    amb, limites = ler("chaves", p)
    saiu = json.dumps([amb, limites], ensure_ascii=False).lower()
    vazou = [onde for onde, chave in chaves.items() if chave[:12].lower() in saiu]
    conferir("nenhuma chave plantada chega ao objeto", vazou == [], vazou)
    conferir("a chave plantada não vira modelo",
             {x["modelo"] for x in de(amb, "modelos", assistente="claude", papel="forte")} == {""})
    alvos = {x["nome"]: (x["como"], x["alvo"]) for x in de(amb, "mcp", assistente="claude")}
    conferir("do MCP sai o programa ou o servidor",
             alvos["com-argumento"] == ("programa", "npx") and alvos["com-endereco"] == ("endereço", "mcp.exemplo.test")
             and alvos["variavel"] == ("programa", "servidor") and alvos["citada"] == ("programa", "servidor"), alvos)
    conferir("o gancho que o projeto somou aparece pelo arquivo que ele chama",
             len(de(amb, "ganchos", nome="avisar.sh", doKit=False, tipo="outro")) == 1, amb["ganchos"])
    conferir("o gancho sem arquivo aparece como comando deste projeto",
             len(de(amb, "ganchos", nome="comando deste projeto", doKit=False)) == 1, amb["ganchos"])
    conferir("o comando do kit com algo somado aparece como do projeto",
             len(de(amb, "ganchos", nome="aviso-lote.py", doKit=False)) == 1, amb["ganchos"])
    conferir("a permissão do projeto entra na conta, a da máquina também",
             de(amb, "permissoes", assistente="claude")[0]["libera"] == sum(
                 len(json.loads(p.ler(".claude/" + f))["permissions"]["allow"])
                 for f in ("settings.json", "settings.local.json")), amb["permissoes"])
    conferir("a do OpenCode também", de(amb, "permissoes", assistente="opencode")[0]["libera"] == 1)
    conferir("o gancho de endereço e o plugin não escondem que existem",
             de(amb, "ganchos", nome="plugin deste projeto", assistente="opencode"), amb["ganchos"])
    conferir("o que não se mostra vira limite", len(limites) >= 2, limites)

    # O que pede atenção, e o que o projeto somou
    p = m.projeto("atencao", remoto=False)
    mudar(p, "spec/_fontes/kit.json", lambda d: d.update(
        modelos={"claude": {"principal": "opus", "pleno": "opus", "leve": "haiku"}},
        opcionais={"custo": True, "rodape": False}))
    os.remove(os.path.join(p.pasta, ".claude/hooks/trava-escrita.py"))
    os.remove(os.path.join(p.pasta, ".claude/statusline.py"))
    os.remove(os.path.join(p.pasta, ".opencode/plugins/safety-net.js"))
    mudar(p, ".claude/settings.json", lambda d: d.update(disabledMcpjsonServers=["context7"]))
    mudar(p, ".claude/settings.json", lambda d: d["hooks"].pop("UserPromptSubmit"))
    mudar(p, ".claude/settings.json", lambda d: d["hooks"]["Stop"][0]["hooks"].pop(0))
    mudar(p, ".mcp.json", lambda d: d["mcpServers"].update(novo={"command": "npx"}))
    mudar(p, ".claude/settings.local.json", lambda d: d.update(hooks={"Stop": [{"hooks": [
        {"type": "command", "command": "sh a.sh"}, {"type": "command", "command": "sh b.sh"}]}]}))
    p.escrever(".opencode/plugins/meu.js", "export const Meu = async () => ({})\n")
    p.escrever("spec/_fontes/hooks/pre-commit.d/10-lint", "#!/bin/sh\n")
    p.escrever("spec/_fontes/hooks/pre-merge-commit", "#!/bin/sh\n")
    amb, limites = ler("atenção", p)
    dito = textos(amb)
    conferir("a peça citada e ausente pede atenção",
             "cita o que não está no projeto: Trava de escrita pelo terminal" in dito
             and de(amb, "ganchos", nome="Trava de escrita pelo terminal", ligado=False), dito)
    conferir("o que veio de um extra desligado não pede atenção", "statusline" not in dito, dito)
    conferir("o plugin do prumo que falta pede atenção",
             "Falta no projeto uma peça do prumo: Travas do OpenCode" in dito
             and de(amb, "ganchos", nome="Travas do OpenCode", ligado=False), dito)
    conferir("a peça no projeto e desligada pede atenção",
             "a configuração não liga: Aviso de conversa grande" in dito, dito)
    conferir("o modelo diferente do kit.json pede atenção", "o agente pleno usa sonnet, e o kit.json diz opus" in dito,
             dito)
    conferir("o modelo de cada papel é o do kit.json",
             [x["modelo"] for x in de(amb, "modelos", assistente="claude")] == ["opus", "opus", "haiku"],
             amb["modelos"])
    conferir("o MCP desligado e o que o projeto não liga pedem atenção",
             "context7 está declarado e desligado" in dito and "novo está declarado, e o projeto não o liga" in dito
             and [x["ligado"] for x in de(amb, "mcp", nome="context7")] == [False]
             and [x["ligado"] for x in de(amb, "mcp", nome="novo")] == [None], dito)
    conferir("o extra gravado diz ligado ou desligado, e o que não foi gravado se vê pelo que há no projeto",
             [de(amb, "extras", chave=c)[0]["ligado"] for c in ("custo", "rodape", "release")] == [True, False, False])
    conferir("o plugin, a conferência e o gancho do git que o projeto somou aparecem",
             de(amb, "ganchos", nome="meu.js", doKit=False)
             and [g for g in amb["git"]["ganchos"] if g["nome"] == "pre-commit.d/10-lint"]
             and [g for g in amb["git"]["ganchos"] if g["nome"] == "pre-merge-commit"
                  and g["faz"] == "gancho deste projeto"], amb["git"])
    conferir("os ganchos só desta máquina são contados, sem nome",
             [g["faz"][-1] for g in de(amb, "ganchos", nome="ganchos só desta máquina")] == ["2"]
             and "a.sh" not in json.dumps(amb), amb["ganchos"])
    mudar(p, ".claude/settings.json", lambda d: d.update(disableAllHooks=True))
    amb, _ = ler("tudo desligado", p)
    conferir("com os ganchos desligados, nenhum do Claude Code diz que está ligado",
             not de(amb, "ganchos", assistente="claude", ligado=True) and "estão desligados no Claude" in textos(amb))

    # Os ganchos do git
    p.git("config", "--unset", "core.hooksPath")
    amb, _ = ler("git desligado", p)
    conferir("os ganchos do git desligados pedem atenção",
             amb["git"]["ligados"] is False and "do git do prumo estão desligados" in textos(amb)
             and amb["git"]["ganchos"], amb["git"])
    p.escrever(".husky/pre-push", "#!/bin/sh\n")
    p.escrever(".husky/SEGREDO", "x\n")
    p.git("config", "core.hooksPath", ".husky")
    amb, _ = ler("outra ferramenta", p)
    conferir("os ganchos de outra ferramenta pedem atenção, só com os nomes do git",
             amb["git"] == {"ligados": False, "ganchos": [{"nome": "pre-push", "faz": "gancho de outra ferramenta"}]}
             and "apontam para outra ferramenta" in textos(amb), amb["git"])
    amb, limites = ler("sem git", p, git=False)
    conferir("sem git, não se sabe se estão ligados",
             amb["git"]["ligados"] is None and [x for x in limites if x["onde"] == "Ganchos do git"], limites)

    # Instalado sem perguntas, o kit.json não grava os extras: o que há no projeto diz quais estão ligados
    p = m.projeto("sem-perguntas", remoto=False)
    conferir("a instalação sem perguntas não grava os extras",
             "opcionais" not in json.loads(p.ler("spec/_fontes/kit.json")))
    amb, _ = ler("sem perguntas", p)
    ligados = {x["chave"]: x["ligado"] for x in amb["extras"]}
    conferir("cada extra diz ligado ou desligado",
             ligados == dict({c: False for c in CATALOGO["extras"]}, custo=True, rodape=True), ligados)
    md, no_terminal = na_tela(p, amb, kit="1.11.0")
    conferir("e a tela não repete que não se sabe",
             "custo: ligado" in no_terminal and "commits: desligado" in no_terminal
             and "custo ligado" in " ".join(md.replace("|", " ").split()), (md[:1500], no_terminal[:1500]))
    p.escrever("spec/_fontes/verificar-entrega.sh", "#!/bin/sh\n")
    amb, _ = ler("conferência posta depois", p)
    conferir("a peça que o assistente põe depois conta como ligada",
             de(amb, "extras", chave="verificar-entrega")[0]["ligado"] is True, amb["extras"])
    for chave, rels in CATALOGO["pecas_dos_extras"].items():
        destinos = {x["destino"] for x in MANIFESTO["pecas"] + MANIFESTO["instancias"] if x.get("opcional") == chave}
        conferir("as peças que mostram o extra %s são as que o kit instala por ele" % chave,
                 set(rels) <= destinos or chave == "release" and not destinos, (rels, sorted(destinos)))
    conferir("todo extra tem peça que o mostra", set(CATALOGO["pecas_dos_extras"]) == set(CATALOGO["extras"]))

    # Entrada ruim
    p = m.projeto("ruim", remoto=False)
    p.escrever(".claude/settings.json", '{"env": {"X": "SEGREDO-DO-JSON-QUEBRADO"')
    p.escrever("opencode.json", "[1, 2]")
    p.escrever("spec/_fontes/kit.json", "[" * 100000)
    p.escrever(".mcp.json", '{"mcpServers": {"a": 3, "b": {"command": {}}, "c": {"url": []}}}')
    with open(os.path.join(p.pasta, "CLAUDE.md"), "wb") as f:
        f.write(b"\xff\xfe\x00binario")
    os.makedirs(os.path.join(p.pasta, "AGENTS.md"))
    p.escrever(".claude/settings.local.json", '{"permissions": "tudo", "hooks": [1]}')
    p.escrever(".claude/agents/solto.md", "sem cabeçalho\n")
    amb, limites = ler("entrada ruim", p)
    onde = {x["onde"] for x in limites}
    conferir("o que não se leu vira limite",
             {".claude/settings.json", "opencode.json", "spec/_fontes/kit.json", "CLAUDE.md", "AGENTS.md"} <= onde,
             limites)
    dito = json.dumps([amb, limites], ensure_ascii=False)
    conferir("o limite não leva conteúdo nem caminho desta máquina",
             "SEGREDO" not in dito and m.raiz not in dito, limites)
    conferir("permissão que não se leu não vira zero", amb["permissoes"] == [], amb["permissoes"])
    p.escrever(".claude/settings.json", '{"hooks": {"Stop": 3, "PreToolUse": [null, {"hooks": "x"}]}, '
               '"permissions": {"deny": [{}, 4]}, "enabledMcpjsonServers": {}, "statusLine": "x"}')
    p.escrever("spec/_fontes/kit.json",
               '{"runtimes": [[1]], "modelos": {"claude": 3}, "opcionais": [1]}')
    ler("tipo trocado", p)

    # Sem o prumo
    p = m.projeto("sem-prumo", kit=False, remoto=False)
    amb, limites = ler("sem prumo", p)
    conferir("sem prumo, nada é inventado",
             not any(amb[k] for k in ("modelos", "agentes", "ganchos", "permissoes", "extras", "atencao"))
             and amb["git"] == {"ligados": False, "ganchos": []} and limites == [], (amb, limites))
    for tela in na_tela(p, amb):
        conferir("sem o prumo, a tela diz o primeiro passo em vez de “desligado”",
                 "O prumo não está instalado neste projeto. O primeiro passo: npx @bsdesenv/prumo instalar." in tela
                 and "desligado" not in tela and "Nada encontrado de: assistentes" not in tela, tela[:900])
    for tela in na_tela(p, amb, kit="1.10.0"):
        conferir("com o prumo e nenhum assistente ligado, os dois aparecem desligados",
                 "Não se achou assistente ligado neste projeto." in tela and tela.count("desligado") >= 2
                 and "não está instalado" not in tela, tela[:900])

    # Ganchos de outra ferramenta, no alto e embaixo da tela
    p.escrever(".githooks/pre-commit", "#!/bin/sh\n")
    p.git("config", "core.hooksPath", ".githooks")
    amb, _ = ler("ganchos de outra ferramenta", p)
    for tela in na_tela(p, amb):
        alto, _, embaixo = tela.partition("Onde mora")
        conferir("ganchos de outra ferramenta: o alto e o fim da tela dizem o mesmo",
                 "são de outra ferramenta" in alto and "são de outra ferramenta: os do prumo não rodam" in embaixo
                 and "desligados" not in tela, tela[:1200])

print("painel-ambiente: %d de %d" % (TOTAL - len(FALHAS), TOTAL))
sys.exit(1 if FALHAS else 0)
