#!/usr/bin/env python3
"""Prova do manifesto da instalacao (maquina.json, o ManifestoInstalacao).

Toda copia do Passo 6 tem entrada em pecas ou instancias, toda origem existe no kit, sinal e opcional
caem no que o instalador conhece, as lacunas aparecem na origem, e o pecas/claude/settings.json so chama
.claude/ que esta no manifesto. O manifesto real e lido; MAQUINA_JSON aponta para outra copia, e assim
a mutacao roda sem tocar no real.
"""
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def strings(valor):
    """Todas as strings de um JSON, em qualquer profundidade."""
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for v in valor.values():
            yield from strings(v)
    elif isinstance(valor, list):
        for v in valor:
            yield from strings(v)


# Escrito aqui, nao lido do roteiro: a copia nova que entrar no Passo 6 sem entrada no manifesto faz o
# teste ficar vermelho, em vez de sumir sem ninguem notar.
COPIAS_PASSO_6 = [
    ("pecas/spec/analyze/SKILL.md", ".claude/skills/spec-analyze/SKILL.md"),
    ("pecas/spec/templates/feature.md", "spec/_fontes/feature.md"),
    ("pecas/spec/templates/revisao-fechamento.md", "spec/_fontes/revisao-fechamento.md"),
    ("pecas/spec/templates/juiz.md", "spec/_fontes/juiz.md"),
    ("backup.sh", "spec/_fontes/backup.sh"),
    ("pecas/scripts/verificar-inventario.sh", "spec/_fontes/verificar-inventario.sh"),
    ("pecas/hooks/spec-acompanha", "spec/_fontes/hooks/spec-acompanha"),
    ("pecas/claude/settings.json", ".claude/settings.json"),
    ("pecas/claude/settings.local.json", ".claude/settings.local.json"),
    ("pecas/claude/agents/mecanico.md", ".claude/agents/mecanico.md"),
    ("pecas/claude/agents/pleno.md", ".claude/agents/pleno.md"),
    ("pecas/claude/agents/levantamento.md", ".claude/agents/levantamento.md"),
    ("pecas/claude/agents/navegador.md", ".claude/agents/navegador.md"),
    ("pecas/claude/agents/etapa.md", ".claude/agents/etapa.md"),
    ("pecas/claude/agents/juiz-forte.md", ".claude/agents/juiz-forte.md"),
    ("pecas/claude/agents/juiz-medio.md", ".claude/agents/juiz-medio.md"),
    ("pecas/opencode/agents/mecanico.md", ".opencode/agents/mecanico.md"),
    ("pecas/opencode/agents/navegador.md", ".opencode/agents/navegador.md"),
    ("pecas/opencode/agents/pleno.md", ".opencode/agents/pleno.md"),
    ("pecas/opencode/agents/etapa.md", ".opencode/agents/etapa.md"),
    ("pecas/opencode/agents/juiz-forte.md", ".opencode/agents/juiz-forte.md"),
    ("pecas/opencode/agents/juiz-medio.md", ".opencode/agents/juiz-medio.md"),
    ("pecas/mcp/mcp.json", ".mcp.json"),
    ("pecas/mcp/opencode.json", "opencode.json"),
    ("pecas/scripts/verificar-comentarios.sh", "spec/_fontes/verificar-comentarios.sh"),
    ("pecas/scripts/verificar-documentacao.sh", "spec/_fontes/verificar-documentacao.sh"),
    ("pecas/scripts/verificar-template.sh", "spec/_fontes/verificar-template.sh"),
    ("pecas/scripts/verificar-entrega.sh", "spec/_fontes/verificar-entrega.sh"),
]

# Os sete caminhos do Passo 2 que a escolha do usuario cobre (docs/ vai sempre, e e o time).
ESCOLHA_PASSO_2 = [".claude", ".opencode", "CLAUDE.md", "AGENTS.md", ".mcp.json", "opencode.json", "spec/"]

caminho = os.environ.get("MAQUINA_JSON", os.path.join(AQUI, "maquina.json"))
m = json.loads(ler(caminho))
pecas, instancias, catalogo = m["pecas"], m["instancias"], m["opcionais"]
entradas = pecas + instancias

sem_entrada = [f"{o} -> {d}" for o, d in COPIAS_PASSO_6
               if not any(e["origem"] == o and e["destino"] == d for e in entradas)]
conferir("passo 6: toda copia de hoje tem entrada em pecas ou instancias"
         + (f" (faltam {sem_entrada})" if sem_entrada else ""), not sem_entrada)

# A origem se resolve no kit (AQUI), nunca na copia do manifesto: pasta vale por arquivo, e fixtures e pasta
faltam = [e["origem"] for e in entradas if not os.path.exists(os.path.join(AQUI, e["origem"]))]
conferir("toda origem existe no kit" + (f" (faltam {faltam})" if faltam else ""), not faltam)

# A devolucao do git (D7) e os ganchos do painel, em spec/_fontes/hooks, com o sinal spec. Os que chamam o
# aviso-painel, e ele, sao peca core, cada um no seu grupo: a versao nova chega a quem ja usa, e a copia editada
# de um nao prende os outros. O post-merge, que nao os chama, segue instancia.
DO_PAINEL = ("post-commit", "post-checkout", "post-rewrite", "aviso-painel")
ganchos = {h: [e for e in pecas if e["origem"] == f"pecas/hooks/{h}" and e["destino"] == f"spec/_fontes/hooks/{h}"]
           for h in DO_PAINEL}
conferir("o post-commit, o post-checkout, o post-rewrite e o aviso-painel sao core, no sinal spec, cada um no seu "
         "grupo, e executaveis",
         all([(e["sinal"], e.get("core"), e["grupo"], e.get("opcional")) for e in es]
             == [("spec", True, f"pecas/hooks/{h}", None)]
             and os.access(os.path.join(AQUI, "pecas", "hooks", h), os.X_OK) for h, es in ganchos.items()))
conferir("o post-merge entra como spec e executavel em spec/_fontes/hooks",
         any(e["origem"] == "pecas/hooks/post-merge" and e["destino"] == "spec/_fontes/hooks/post-merge"
             and e["sinal"] == "spec" and e.get("executavel") is True for e in instancias))

conferir("toda instancia tem sinal claude, opencode, spec ou runtime",
         all(i["sinal"] in ("claude", "opencode", "spec", "runtime") for i in instancias))

# O aviso do painel nos dois assistentes (D7): cada um no seu sinal, sem opcional, e o do Claude Code executavel
avisos = {e["destino"]: e for e in entradas if e["origem"].endswith(("/aviso-painel.sh", "/aviso-painel.js"))}
conferir("o aviso-painel dos dois assistentes e core, cada um no seu sinal, e o .sh e executavel",
         {d: (e["sinal"], e.get("core"), e.get("opcional")) for d, e in avisos.items()}
         == {".claude/hooks/aviso-painel.sh": ("claude", True, None),
             ".opencode/plugins/aviso-painel.js": ("opencode", True, None)}
         and os.access(os.path.join(AQUI, "pecas", "claude", "hooks", "aviso-painel.sh"), os.X_OK))

# O sinal runtime marca o que vale nos dois assistentes: o que o plugin do OpenCode usa (a trava e a guarda, o
# trava-pleno, a trava-frente, a trava-aprovacao, o settings.json e a lista do projeto), a skill prumo, o processo
# (spec e spec-analyze) e o medidor de gasto com o que ele importa. A trava-escrita e do Claude Code e nao tem o sinal
RUNTIME = {"pecas/spec/prumo/SKILL.md", "pecas/spec/SKILL.md", "pecas/spec/analyze/SKILL.md",
           "pecas/spec/consumo/SKILL.md", "pecas/claude/medir-consumo.py", "pecas/claude/medir-consumo.test.py",
           "pecas/claude/tabela_precos.py",
           "pecas/claude/hooks/safety-net.sh",
           "pecas/claude/hooks/trava-pleno.py", "pecas/claude/hooks/trava-pleno.test.py",
           "pecas/claude/hooks/trava-frente.py", "pecas/claude/hooks/prumo_frente",
           "pecas/claude/hooks/guarda",
           "pecas/claude/hooks/trava-aprovacao.py", "pecas/claude/hooks/trava-aprovacao.test.py",
           "pecas/claude/settings.json",
           "pecas/claude/gitignore", "pecas/claude/guarda.json"}
com_runtime = {e["origem"] for e in entradas if e["sinal"] == "runtime"}
conferir("o sinal runtime marca as dezoito entradas dos dois assistentes, e so elas" + (f" ({sorted(com_runtime ^ RUNTIME)})"
         if com_runtime != RUNTIME else ""), com_runtime == RUNTIME)
# A guarda e a pasta que a trava (safety-net.sh) chama: sem ela a trava instalada fica sem o segredo, entao
# vai no grupo da trava e no core, que nenhuma escolha do usuario tira
guarda = [e for e in entradas if e["origem"] == "pecas/claude/hooks/guarda"]
conferir("a guarda e core, do grupo safety-net, e se instala em .claude/hooks/guarda",
         len(guarda) == 1 and guarda[0].get("core") is True and guarda[0].get("grupo") == "safety-net"
         and guarda[0]["destino"] == ".claude/hooks/guarda")
ordem = [e["destino"] for e in pecas]
conferir("a guarda se copia antes da trava, que a chama: a atualizacao cortada no meio nao deixa a trava nova sem ela",
         ordem.index(".claude/hooks/guarda") < ordem.index(".claude/hooks/safety-net.sh"))
conferir("a trava-escrita fica no sinal claude: no projeto so com OpenCode ela nao se instala",
         all(e["sinal"] == "claude" for e in entradas if e["origem"].startswith("pecas/claude/hooks/trava-escrita")))
conferir("a trava, de sinal runtime, nao tem opcional: nunca sai",
         all(not e.get("opcional") and not e.get("requer") for e in entradas if e["sinal"] == "runtime"
             and (e["origem"].startswith("pecas/claude/hooks/") or e["origem"] == "pecas/claude/settings.json")))

# Opcional fora do catalogo fica sem pergunta nem padrao no instalador
fora = [e["opcional"] for e in entradas if "opcional" in e and e["opcional"] not in catalogo]
conferir("todo opcional de peca ou instancia esta no catalogo" + (f" (fora: {fora})" if fora else ""), not fora)


def item_valido(v):
    # padrao e `is True` de proposito: 1 == True em Python, e o manifesto diz true, nao 1
    padrao_ok = "padrao" in v and (v["padrao"] is True or v["padrao"] is None or v["padrao"] == "sinal")
    return padrao_ok and v.get("decide") in ("usuario", "agente") and isinstance(v.get("descricao"), str) \
        and v["descricao"].strip() != ""


ruins = [k for k, v in catalogo.items() if not item_valido(v)]
conferir("todo item do catalogo tem padrao e decide validos, e descricao" + (f" (ruins: {ruins})" if ruins else ""),
         not ruins)

conferir("o catalogo tem rodape com padrao e decisao", item_valido(catalogo.get("rodape", {})))
statusline = [p for p in pecas if p["origem"] in ("pecas/claude/statusline.py", "pecas/claude/statusline.test.py")]
conferir("as duas pecas do statusline sao do opcional rodape",
         len(statusline) == 2 and all(p.get("opcional") == "rodape" for p in statusline))
# Sem tabela de preço fixa: o precos.json é do projeto, escrito no fim da instalação (ver a receita).
conferir("o kit não traz tabela de preço: nenhuma peça pecas/claude/precos.json",
         not any(p["origem"] == "pecas/claude/precos.json" for p in pecas))
fora_requer = sorted({k for e in entradas for k in e.get("requer", []) if k not in catalogo})
conferir("toda chave de requer existe no catalogo" + (f" (fora: {fora_requer})" if fora_requer else ""),
         not fora_requer)
duplos = [e["origem"] for e in entradas if "opcional" in e and "requer" in e]
conferir("nenhuma entrada tem opcional e requer juntos" + (f" ({duplos})" if duplos else ""), not duplos)

# Marcador que nao esta na origem nunca seria trocado: o agente procuraria uma lacuna que nao existe
sem_marcador = []
for i in instancias:
    arq = os.path.join(AQUI, i["origem"])
    texto = ler(arq) if os.path.isfile(arq) else ""
    sem_marcador += [f"{i['origem']}: {mk}" for mk in i["lacunas"] if mk not in texto]
conferir("todo marcador de lacunas aparece literalmente na origem"
         + (f" (faltam {sem_marcador})" if sem_marcador else ""), not sem_marcador)

# O Passo 1 manda rodar o medir-mcp.py para anotar o custo fixo dos servers: sem a peca no custo, o
# projeto nao recebe o script e o total nao sai
conferir("o pecas/claude/medir-mcp.py e peca do opcional custo, sinal claude e sem core",
         any(p["origem"] == "pecas/claude/medir-mcp.py" and p["destino"] == ".claude/medir-mcp.py"
             and p.get("sinal") == "claude" and p.get("opcional") == "custo" and not p.get("core")
             for p in pecas))

# Um .claude chamado por python3 no settings sem destino no manifesto fica sem instalar no projeto
chamados = {c for s in strings(json.loads(ler(os.path.join(AQUI, "pecas", "claude", "settings.json"))))
            for c in re.findall(r'python3\s+"?(?:\$CLAUDE_PROJECT_DIR/)?(\.claude/[^\s"\':)]+)', s)}
# a entrada que é pasta vale por arquivo: o chamado dentro dela tem destino quando a origem traz o arquivo
sem_destino = sorted(c for c in chamados if not any(
    c == e["destino"] or c.startswith(e["destino"] + "/")
    and os.path.isfile(os.path.join(AQUI, e["origem"], c[len(e["destino"]) + 1:])) for e in entradas))
conferir("todo .claude que o pecas/claude/settings.json chama por python3 tem destino no manifesto"
         + (f" (faltam {sem_destino})" if sem_destino else ""), bool(chamados) and not sem_destino)

# O campo trava do manifesto diz qual peca o comando do modelo trata como trava (sai com 2 se ela falta): bate
# com o onFailure block do modelo, nem mais nem menos
modelo = json.loads(ler(os.path.join(AQUI, "pecas", "claude", "settings.json")))
com_block = {re.search(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"', h["command"]).group(1)
             for gs in modelo["hooks"].values() for g in gs for h in g["hooks"] if h.get("onFailure") == "block"}
travas = {e["destino"] for e in entradas if e.get("trava")}
conferir("o campo trava do manifesto bate com o onFailure block do modelo"
         + (f" (so no manifesto: {sorted(travas - com_block)}; so no modelo: {sorted(com_block - travas)})"
            if travas != com_block else ""), bool(com_block) and travas == com_block)
conferir("trava so vale true, em peca (nao em instancia)",
         all(e["trava"] is True for e in entradas if "trava" in e)
         and not any("trava" in i for i in instancias))

# O comando confere a peca antes de rodar, citando a mesma peca na conferencia e na execucao (o que o
# hooks_orfaos, o hooks_devidos e o ligar-no-kit procuram); o comportamento esta em peca-ausente.test.py
comandos = [modelo["statusLine"]["command"]] + [h["command"] for gs in modelo["hooks"].values()
                                                for g in gs for h in g["hooks"]]
sem_conferencia = [c[:70] for c in comandos
                   if not c.startswith("[ -f ") or len(set(re.findall(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"', c))) != 1]
conferir("todo comando do modelo confere a peca e cita a mesma peca na execucao"
         + (f" ({sem_conferencia})" if sem_conferencia else ""), not sem_conferencia)

ignorar = m["ignorar"]
conferir("ignorar.time e docs/ e ignorar.escolha tem os sete caminhos do Passo 2",
         ignorar["time"] == ["docs/"] and sorted(ignorar["escolha"]) == sorted(ESCOLHA_PASSO_2))

# O catálogo aparece para quem instala: a descrição sai acentuada, como o resto da tela
sem_acento = re.compile(r"\b(so|codigo|portao|comentario|expressao|nao|padrao|configuracao|memoria)\b")
sem = sorted(k for k, v in m["opcionais"].items() if sem_acento.search(v.get("descricao", "")))
conferir("as descrições do catálogo saem acentuadas" + (f" (sem acento: {sem})" if sem else ""), not sem)

print(f"manifesto: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
