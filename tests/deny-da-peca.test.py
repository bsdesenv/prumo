#!/usr/bin/env python3
"""O deny da peça não tem regra Write(...), e quem instalou com elas é avisado.

O Claude Code confere a escrita pelas regras Edit(...), que valem para toda ferramenta que edita, e ignora
a Write(caminho) com um aviso por regra ao abrir. O settings.json é do dev, que o atualizar não troca: o
aviso sai pela chave lacunas_aposentadas do maquina.json.
"""
import fnmatch
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)

from instalador import pendencias  # noqa: E402
from instalador.nucleo.allows import partes  # noqa: E402

FALHAS = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def ler(rel):
    with open(os.path.join(AQUI, rel), encoding="utf-8") as f:
        return f.read()


def avisos(manifesto, texto):
    with tempfile.TemporaryDirectory() as proj:
        os.makedirs(os.path.join(proj, ".claude"))
        with open(os.path.join(proj, ".claude", "settings.json"), "w", encoding="utf-8") as f:
            f.write(texto)
        return pendencias.lacunas_aposentadas(manifesto, proj)


def casa(regra, ferramenta, caminho):
    """A regra Ferramenta(padrão) do deny alcança o caminho, pelo fnmatch das globs."""
    f, arg = partes(regra)
    return f == ferramenta and arg is not None and fnmatch.fnmatchcase(caminho, arg)


PECA = ler("pecas/claude/settings.json")
DENY = json.loads(PECA)["permissions"]["deny"]
MANIFESTO = json.loads(ler("maquina.json"))

conferir("o deny da peça não tem regra Write(...)", not [r for r in DENY if r.startswith("Write(")])
conferir("o deny da peça protege a escrita pelas regras Edit(...)",
         {"Edit(.env)", "Edit(**/.git/**)", "Edit(**/.idea/**)"} <= set(DENY))

# Um nome de segredo da guarda, com o * trocado por uma letra, tem de cair em uma leitura e em uma edição do deny.
SEGREDOS = json.loads(ler("pecas/claude/hooks/guarda/dados/segredos.json"))["nomes"]
conferir("cada nome de segredo da guarda tem a leitura e a edição no deny do kit",
         all(any(casa(r, "Read", f"pasta/{n.replace('*', 'a')}") for r in DENY)
             and any(casa(r, "Edit", f"pasta/{n.replace('*', 'a')}") for r in DENY) for n in SEGREDOS))

conferir("o settings.json novo não ganha aviso", avisos(MANIFESTO, PECA) == [])
velho = json.dumps({"permissions": {"deny": ["Edit(**/.idea/**)", "Write(**/.idea/**)"]}}, indent=2)
r = avisos(MANIFESTO, velho)
conferir("o settings.json com as regras antigas ganha um aviso, no .claude/settings.json",
         [p["onde"] for p in r] == [".claude/settings.json"])
conferir("o aviso diz o que apagar e o que já protege",
         bool(r) and r[0]["rotulo"] == "deny" and "`Write(...)`" in r[0]["texto"]
         and "`Edit(...)`" in r[0]["texto"] and "apague essas linhas" in r[0]["texto"])

PERGUNTAS = json.loads(PECA)["permissions"].get("ask")
conferir("o settings.json do kit pergunta antes de gravar o .mcp.json, o opencode.json e o opencode.jsonc",
         PERGUNTAS[:3] == ["Edit(.mcp.json)", "Edit(opencode.json)", "Edit(opencode.jsonc)"] and len(PERGUNTAS) == 5)
conferir("o settings.json do kit pergunta antes de gravar os dois settings",
         {"Edit(**/.claude/settings.json)", "Edit(**/.claude/settings.local.json)"} <= set(PERGUNTAS))
conferir("o deny do kit protege as peças da trava nos dois assistentes",
         {"Edit(**/.claude/guarda.json)", "Edit(**/.claude/hooks/guarda/**)", "Edit(**/.claude/hooks/safety-net.sh)",
          "Edit(**/.claude/hooks/trava-*.py)", "Edit(**/.claude/hooks/prumo_frente/**)", "Edit(**/.opencode/plugins/safety-net.js)"} <= set(DENY))
conferir("o settings.json do kit não aprova todo servidor", "enableAllProjectMcpServers" not in PECA)
conferir("os dois servidores do kit são aprovados pelo nome no settings.json, e não no settings.local.json",
         json.loads(PECA).get("enabledMcpjsonServers") == ["chrome-devtools-mcp", "context7"]
         and "enabledMcpjsonServers" not in json.loads(ler("pecas/claude/settings.local.json")))
r = avisos(MANIFESTO, json.dumps({"enableAllProjectMcpServers": True}, indent=2))
conferir("o settings.json que aprova todo servidor ganha um aviso, que some quando a linha sai",
         [p["onde"] for p in r] == [".claude/settings.json"] and r[0]["rotulo"] == "servidor"
         and "no lugar da linha" in r[0]["texto"] and "um por linha" in r[0]["texto"]
         and avisos(MANIFESTO, PECA) == [])

# O atualizar regrava só este settings, e só na forma do json.dumps: lista numa linha só tira a peça dessa forma.
conferir("o settings.json do kit está na forma que o atualizar regrava",
         PECA == json.dumps(json.loads(PECA), indent=2, ensure_ascii=False) + "\n")

print(f"deny-da-peca: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
