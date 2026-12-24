#!/usr/bin/env python3
"""Prova do instalador/copias.py com o maquina.json real, num projeto temporario, sem escrever nada.

Com claude so ou opencode so, nenhuma acao toca o outro runtime. Opcional desligado ou pendente nao
copia a instancia dele. As pastas entram, o executavel vem do manifesto e o atualizar vem por ultimo,
com previstas igual ao filtro das pecas e o $MEM resolvido pelo ctx. Sai 1 se alguma prova falhou.
"""
import json
import os
import re
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, KIT)
from instalador import copias, respostas  # noqa: E402

# Os destinos que o instalacao.test.sh confere hoje (27/11/2026). A lista e copiada de la.
HARNESS = [
    ".claude/skills/spec-analyze/SKILL.md", "spec/_fontes/feature.md", "spec/_fontes/backup.sh",
    "spec/_fontes/verificar-inventario.sh", "spec/_fontes/hooks/spec-acompanha", ".claude/settings.json",
    ".claude/settings.local.json", ".claude/.gitignore", ".claude/hooks/safety-net.fixtures.txt", ".claude/agents/mecanico.md",
    ".claude/agents/pleno.md", ".claude/agents/levantamento.md", ".claude/agents/navegador.md",
    ".opencode/agents/mecanico.md", ".opencode/agents/navegador.md", ".opencode/agents/pleno.md",
    ".claude/agents/etapa.md", ".opencode/agents/etapa.md", ".mcp.json", "opencode.json", "spec/_fontes/verificar-entrega.sh",
    ".claude/agents/juiz-forte.md", ".claude/agents/juiz-medio.md", ".opencode/agents/juiz-forte.md",
    ".opencode/agents/juiz-medio.md", "spec/_fontes/juiz.md",
]
AGENTE = ["verificar-comentarios", "verificar-documentacao", "verificar-template", "verificar-entrega", "navegador"]
ORDEM = {"pasta": 0, "copia": 1, "atualizar": 2}

with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
    MANIFESTO = json.load(f)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def destinos(acoes):
    """Tudo que as acoes tocam: pasta, copia e as previstas do atualizar."""
    saida = []
    for a in acoes:
        if a["tipo"] in ("pasta", "copia"):
            saida.append(a["destino"])
        elif a["tipo"] == "atualizar":
            saida.extend(a["previstas"])
    return saida


def toca_opencode(acoes):
    return any(d.startswith(".opencode") or d == "opencode.json" for d in destinos(acoes))


def toca_claude(acoes):
    return any(d.startswith(".claude") for d in destinos(acoes))


def ctx_de(proj, mem, runtimes, opcionais=None):
    args = {"runtimes": runtimes, "opcionais": opcionais or {}}
    resp = respostas.resolver(proj, MANIFESTO, args)
    return {"kit": KIT, "proj": proj, "manifesto": MANIFESTO, "respostas": resp, "git": None, "mem": mem}


def previstas_esperadas(ctx):
    """O filtro das pecas escrito de novo, para conferir o planejar contra uma conta separada."""
    valor, mem = ctx["respostas"]["valor"], ctx["mem"]
    saida = []
    for p in MANIFESTO["pecas"]:
        rts = valor["runtimes"] or []
        if p["sinal"] == "runtime":
            if not rts:
                continue
        elif p["sinal"] not in ("spec", "hooks") and p["sinal"] not in rts:
            continue
        if p.get("opcional") and valor["opcionais." + p["opcional"]] is False:
            continue
        if p.get("requer") and all(valor["opcionais." + k] is False for k in p["requer"]):
            continue
        d = p["destino"]
        saida.append(mem + "/" + d[len("$MEM/"):] if d.startswith("$MEM/") else d)
    return saida


with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    os.makedirs(home)
    os.environ["HOME"] = home  # a memoria cai aqui, nunca na casa de quem roda o teste


    def projeto(nome):
        proj = os.path.join(tmp, nome)
        os.makedirs(proj)
        return proj


    def mem_de(proj):
        """Mesmo calculo do ctx do instalar: o caminho real do projeto com o que nao e alfanumerico trocado."""
        return os.path.join(home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(proj)), "memory")


    # Projeto vazio: planejar devolve as acoes e nao cria nada.
    proj = projeto("puro")
    acoes = copias.planejar(ctx_de(proj, mem_de(proj), ["claude", "opencode"], {k: True for k in AGENTE}))
    conferir("planejar nao escreve: o projeto segue vazio", os.listdir(proj) == [])

    # Claude so: nada de opencode, nem a pasta nem o opencode.json.
    proj = projeto("so-claude")
    acoes = copias.planejar(ctx_de(proj, mem_de(proj), ["claude"]))
    conferir("claude so: nenhuma acao toca .opencode nem opencode.json", not toca_opencode(acoes))
    conferir("claude so: o .claude entra", ".claude/settings.json" in destinos(acoes))

    # Opencode so: nada de .claude, nem as pecas com $MEM, que sao do claude.
    proj = projeto("so-opencode")
    mem = mem_de(proj)
    acoes = copias.planejar(ctx_de(proj, mem, ["opencode"]))
    runtime_dest = {e["destino"] for k in ("pecas", "instancias") for e in MANIFESTO[k] if e["sinal"] == "runtime"}
    previstas_oc = copias.planejar(ctx_de(proj, mem, ["opencode"]))[-1]["previstas"]
    no_claude = {d for d in destinos(acoes) + previstas_oc if d.startswith(".claude")}
    conferir("opencode so: do .claude entra so o que tem sinal runtime, e a memoria fica fora",
             no_claude == runtime_dest and not any(d.startswith(mem) for d in destinos(acoes) + previstas_oc))
    conferir("opencode so: a trava, o settings.json e a lista de casos entram; a trava-escrita fica fora",
             {".claude/hooks/safety-net.sh", ".claude/hooks/trava-pleno.py"} <= set(previstas_oc)
             and {".claude/settings.json", ".claude/hooks/safety-net.fixtures.txt"} <= set(destinos(acoes))
             and ".claude/hooks/trava-escrita.py" not in previstas_oc)
    sem_rt = copias.planejar(ctx_de(projeto("sem-runtime"), mem, []))
    conferir("sem runtime, o sinal runtime nao entra",
             not any(d.startswith(".claude") for d in destinos(sem_rt) + sem_rt[-1]["previstas"]))
    conferir("opencode so: o .opencode e o opencode.json entram",
             ".opencode/agents/pleno.md" in destinos(acoes) and "opencode.json" in destinos(acoes))

    # Opcional: False nao copia, pendente (sem resposta) nao copia, True copia.
    proj = projeto("opcionais")
    acoes = copias.planejar(ctx_de(proj, mem_de(proj), ["claude", "opencode"],
                                   {"navegador": False, "verificar-comentarios": True}))
    copiados = [a["destino"] for a in acoes if a["tipo"] == "copia"]
    conferir("opcional False nao copia a instancia dele",
             ".claude/agents/navegador.md" not in copiados and ".opencode/agents/navegador.md" not in copiados)
    conferir("opcional pendente nao copia a instancia dele",
             "spec/_fontes/verificar-entrega.sh" not in copiados and "spec/_fontes/verificar-documentacao.sh" not in copiados)
    conferir("opcional True copia a instancia dele", "spec/_fontes/verificar-comentarios.sh" in copiados)

    # Os dois runtimes e o agente em sim: pastas, copias, executavel e o atualizar por ultimo.
    proj = projeto("tudo")
    acoes = copias.planejar(ctx_de(proj, mem_de(proj), ["claude", "opencode"], {k: True for k in AGENTE}))
    tipos = [a["tipo"] for a in acoes]
    conferir("ordem: pastas, copias, e o atualizar por ultimo, uma vez",
             tipos == sorted(tipos, key=ORDEM.get) and tipos[-1] == "atualizar" and tipos.count("atualizar") == 1)
    conferir("o atualizar leva o kit", acoes[-1]["kit"] == KIT)
    conferir("as pastas do manifesto entram, na ordem dele",
             [a["destino"] for a in acoes if a["tipo"] == "pasta"] == [p["destino"] for p in MANIFESTO["pastas"]])

    copias_ = [a for a in acoes if a["tipo"] == "copia"]
    esperado = {i["destino"]: i for i in MANIFESTO["instancias"]}
    conferir("executavel e origem absoluta vem do manifesto, destino relativo",
             bool(copias_) and all(a["executavel"] == esperado[a["destino"]]["executavel"]
                                   and a["origem"] == os.path.join(KIT, esperado[a["destino"]]["origem"])
                                   and not os.path.isabs(a["destino"]) for a in copias_))
    por_destino = {a["destino"]: a for a in copias_}
    conferir("executavel: backup.sh sai True e o navegador do claude sai False",
             por_destino["spec/_fontes/backup.sh"]["executavel"] is True
             and por_destino[".claude/agents/navegador.md"]["executavel"] is False)
    faltam = [d for d in HARNESS if d not in por_destino]
    conferir("os dois runtimes e o agente em sim: cada destino do instalacao.test.sh entra", not faltam)

    # Previstas: igual ao filtro das pecas, com $MEM resolvido pelo ctx.
    cenarios = [
        ("claude so", ["claude"], {}),
        ("opencode so", ["opencode"], {}),
        ("os dois, agente em sim", ["claude", "opencode"], {k: True for k in AGENTE}),
        ("os dois, custo desligado", ["claude", "opencode"], {"custo": False}),
    ]
    for nome, runtimes, opcionais in cenarios:
        proj = projeto("prev-" + nome.replace(" ", "-").replace(",", ""))
        ctx = ctx_de(proj, mem_de(proj), runtimes, opcionais)
        previstas = copias.planejar(ctx)[-1]["previstas"]
        conferir(f"previstas bate com o filtro das pecas: {nome}", previstas == previstas_esperadas(ctx))
        conferir(f"previstas sem $MEM cru: {nome}", not any("$MEM" in d for d in previstas))

    proj = projeto("sem-custo")
    previstas = copias.planejar(ctx_de(proj, mem_de(proj), ["claude"], {"custo": False}))[-1]["previstas"]
    conferir("custo desligado tira a skill consumo das previstas", ".claude/skills/consumo/SKILL.md" not in previstas)

    def previstas_com(nome, opcionais):
        p = projeto("requer-" + nome)
        return copias.planejar(ctx_de(p, mem_de(p), ["claude"], opcionais))[-1]["previstas"]

    # o precos.json não é peça do kit em nenhuma combinação: a tabela é escrita no fim da instalação
    for nome, opc in (("rodape", {"custo": False, "rodape": True}), ("custo", {"custo": True, "rodape": False}),
                      ("nenhum", {"custo": False, "rodape": False})):
        previstas = previstas_com("loop-" + nome, opc)
        conferir(f"{nome}: precos.json nunca é previsto pelo kit", ".claude/precos.json" not in previstas)
    previstas = previstas_com("rodape2", {"custo": False, "rodape": True})
    conferir("rodape sem custo: statusline entra, o medidor fica",
             ".claude/statusline.py" in previstas and ".claude/medir-consumo.py" not in previstas)
    previstas = previstas_com("custo2", {"custo": True, "rodape": False})
    conferir("custo sem rodape: o statusline fica de fora", ".claude/statusline.py" not in previstas)

    print(f"instalar-copias: {len(falhas)} falha(s)")
    sys.exit(1 if falhas else 0)
