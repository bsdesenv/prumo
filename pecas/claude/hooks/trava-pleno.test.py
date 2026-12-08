#!/usr/bin/env python3
"""Harness do trava-pleno.py: alimenta o hook como o PreToolUse alimenta e confere a decisao.

Uso:  python3 .claude/hooks/trava-pleno.test.py   (de qualquer diretório)

Confere os dois sentidos das duas regras: desvia ao mecanico o pleno sem a linha `Decidir:` ou com
ela vazia, tirando modelo e esforço por disparo, e barra a chamada de dentro de um degrau do kit que
não desce; deixa passar o pleno com decisão, a descida, o agente de fora do kit e a outra
ferramenta. Entrada quebrada barra com o motivo, porque trava que libera quando falha parece
cobertura; e o hook dela no settings.json vizinho tem o onFailure "block", que barra o que o script
não chega a decidir (python3 ausente, tempo estourado).
"""

import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trava-pleno.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


PROMPT = "Editar src/a.ts conforme o template de src/b.ts."


def chamada(prompt=PROMPT, agente="pleno", ferramenta="Agent", entrada=None, de=None, extra=None):
    e = {"hook_event_name": "PreToolUse", "tool_name": ferramenta,
         "tool_input": {"subagent_type": agente, "description": "x", "prompt": prompt, **(extra or {})}}
    if de:
        e.update(agent_id="a1", agent_type=de)
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def barra(*args, motivo, **kw):
    c, out, err = chamada(*args, **kw)
    return c == 2 and out == "" and motivo in err


def desviada(prompt=PROMPT, **kw):
    """A entrada nova, quando a chamada foi desviada ao mecanico do jeito certo; senão None."""
    c, out, err = chamada(prompt, **kw)
    try:
        h = json.loads(out)["hookSpecificOutput"]
    except (ValueError, KeyError, TypeError):
        return None
    n = h.get("updatedInput") or {}
    ok = (c == 0 and err == "" and h.get("hookEventName") == "PreToolUse" and h.get("permissionDecision") == "allow"
          and n.get("subagent_type") == "mecanico" and n.get("description") == "x"
          and str(n.get("prompt", "")).endswith(prompt) and "BLOQUEIO" in n["prompt"]
          and "mecanico" in h.get("additionalContext", ""))
    return n if ok else None


def desvia(*args, **kw):
    return desviada(*args, **kw) is not None


def passa(*args, **kw):
    return chamada(*args, **kw) == (0, "", "")


conferir("pleno sem Decidir desvia ao mecanico", desvia())
conferir("pleno com Decidir passa", passa("Decidir: a janela do limite e onde guardar o contador.\nEditar src/a.ts."))
conferir("Decidir no fim do prompt passa", passa("Editar src/a.ts.\n\nDecidir: o formato do índice da busca"))
conferir("Decidir em negrito passa", passa("**Decidir:** a ordem de aplicação dos filtros\nEditar src/a.ts."))
conferir("Decidir em item de lista passa", passa("- decidir: a query de agregação por mês"))
conferir("Decidir vazio desvia", desvia("Decidir:\nEditar src/a.ts."))
conferir("Decidir curto desvia", desvia("Decidir: -\nEditar src/a.ts."))
conferir("Decidir nada desvia", desvia("Decidir: nada, está tudo no diff\nEditar src/a.ts."))
conferir("Decidir nenhuma decisão desvia", desvia("Decidir: nenhuma decisão em aberto"))
conferir("Decidir com placeholder desvia", desvia("Decidir: <o que fica para ele decidir>"))
conferir("decidir no meio da frase não conta", desvia("O pleno vai decidir: tudo o que precisar."))
conferir("a primeira linha vazia não esconde a segunda boa",
         passa("Decidir: nada\nDecidir: o desenho da janela deslizante"))
conferir("(a) Decidir com lista de duas decisões passa",
         passa("Decidir:\n- a janela do limite e o contador\n- o formato do índice da busca\nEditar src/a.ts."))
conferir("(a) lista numerada e com asterisco passa",
         passa("**Decidir:**\n1. a janela do limite e o contador\n2) o formato do índice") and
         passa("Decidir:\n* a janela do limite e o contador"))
conferir("(a) basta um item bom na lista", passa("Decidir:\n- <placeholder>\n- a janela do limite"))
conferir("(b) Decidir com lista só de placeholders desvia",
         desvia("Decidir:\n- <a decisão um>\n- <a decisão dois>\nEditar src/a.ts."))
conferir("(b) lista de itens vazios, curtos ou nada desvia",
         desvia("Decidir:\n-\n- \n- curto\n- nada, tudo no diff\nEditar src/a.ts."))
conferir("(c) linha vazia entre Decidir e a lista desvia",
         desvia("Decidir:\n\n- a janela do limite e o contador\nEditar src/a.ts."))
conferir("(d) Decidir com parágrafo comum embaixo desvia",
         desvia("Decidir:\nA janela do limite e o contador ficam com o pleno.\nEditar src/a.ts."))
conferir("a lista só vale até o primeiro item que não é lista",
         desvia("Decidir:\n- <a decisão>\nEditar src/a.ts.\n- a janela do limite e o contador"))
conferir("decisão na mesma linha não olha a lista, que não a anula",
         passa("Decidir: o formato do índice da busca\n- <x>"))
conferir("CRLF: Decidir vazio com lista passa",
         passa("Decidir:\r\n- a janela do limite e o contador\r\nEditar"))
conferir("CRLF: lista só de placeholder desvia", desvia("Decidir:\r\n- <decisao>\r\n"))
conferir("nome antigo Task também desvia", desvia(ferramenta="Task"))
conferir("o desvio tira modelo e esforço por disparo e guarda o resto",
         (desviada(extra={"model": "opus", "effort": "xhigh", "run_in_background": True}) or {}).keys()
         == {"subagent_type", "description", "prompt", "run_in_background"})
conferir("mecanico sem Decidir passa", passa(agente="mecanico"))
conferir("levantamento sem Decidir passa", passa(agente="levantamento"))
conferir("outra ferramenta passa", passa(ferramenta="Bash"))
conferir("o pleno desce ao mecanico", passa(agente="mecanico", de="pleno"))
conferir("o pleno desce ao levantamento", passa(agente="levantamento", de="pleno"))
conferir("o pleno não chama outro pleno, nem com Decidir",
         barra("Decidir: a janela do limite e o contador", de="pleno", motivo="só se desce"))
conferir("o pleno não chama o navegador", barra(agente="navegador", de="pleno", motivo="só se desce"))
conferir("o pleno não chama o juiz",
         all(barra(agente=j, de="pleno", motivo="só se desce") for j in ("juiz-forte", "juiz-medio")))
conferir("o juiz-forte não chama ninguém",
         all(barra(agente=a, de="juiz-forte", motivo="só se desce") for a in ("mecanico", "levantamento", "pleno", "navegador")))
conferir("o juiz-medio não chama ninguém",
         all(barra(agente=a, de="juiz-medio", motivo="só se desce") for a in ("mecanico", "levantamento", "pleno", "navegador")))
conferir("o condutor não chama o mecanico", barra(agente="mecanico", de="condutor", motivo="só se desce"))
conferir("o condutor chama a etapa", passa(agente="etapa", de="condutor"))
conferir("o pleno não chama agente sem tipo", barra(agente=None, de="pleno", motivo="só se desce"))
conferir("o mecanico não chama ninguém", barra(agente="levantamento", de="mecanico", motivo="último degrau"))
conferir("o levantamento não chama ninguém", barra(agente="mecanico", de="levantamento", motivo="último degrau"))
conferir("agente de fora do kit chama o mecanico", passa(agente="mecanico", de="review"))
conferir("agente de fora do kit chamando o pleno ainda pede Decidir", desvia(de="review"))
conferir("entrada quebrada barra", barra(entrada="{", motivo="a trava falhou"))
conferir("entrada vazia barra", barra(entrada="", motivo="a trava falhou"))
conferir("entrada que não é objeto barra", barra(entrada="[1]", motivo="a trava falhou"))
conferir("tool_input que não é objeto barra",
         barra(entrada=json.dumps({"tool_name": "Agent", "tool_input": "pleno"}), motivo="a trava falhou"))
VIZINHO = os.path.join(os.path.dirname(HOOK), "..", "settings.json")
if os.path.exists(VIZINHO):
    with open(VIZINHO) as f:
        travas = [h for r in json.load(f).get("hooks", {}).get("PreToolUse", []) for h in r.get("hooks", [])
                  if "trava-pleno.py" in h.get("command", "")]
    conferir("o hook da trava no settings.json tem onFailure block",
             travas and all(h.get("onFailure") == "block" for h in travas))

falhas = [nome for nome, ok in casos if not ok]
for nome, ok in casos:
    print(f"  ok     {nome}" if ok else f"  falhou: {nome}")
print(f"trava-pleno: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
