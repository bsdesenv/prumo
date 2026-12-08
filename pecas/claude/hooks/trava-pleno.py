#!/usr/bin/env python3
"""Trava do pleno: hook PreToolUse do Agent no Claude Code, e do task no opencode pelo plugin.

Por que existe: o degrau sai do que resta decidir, nao do tamanho, e o texto sozinho nao segurou.
Tarefa que a sessao ja tinha desenhado ia para o pleno por ter dois ou tres arquivos, e o modelo
leve resolveria. Duas regras:

1. O pleno sem a linha `Decidir:` no prompt, nomeando a decisao que fica com ele, roda no mecanico,
   com uma nota para devolver BLOQUEIO se faltar decisao. Desvia em vez de barrar porque a recusa
   custava um turno da sessao principal, com o contexto inteiro relido, e a reescrita do prompt;
   desviando, o engano sai de graca e o pedido que pedia mesmo decisao volta como BLOQUEIO barato.
2. De dentro de um degrau do kit so se desce: o pleno chama mecanico e levantamento; o juiz (forte e
   medio) e o resto nao chamam ninguem. O `tools:` do agente nao restringe o tipo (o Claude Code ignora a lista entre
   parenteses), entao a regra mora aqui, pelo `agent_type` que o hook recebe dentro de subagente.
   No opencode o plugin nao sabe quem chama; ali quem segura e o `permission.task` de cada agente.

Desvio e exit 0 com `updatedInput` no stdout, que o plugin do opencode aplica nos args; bloqueio e
exit 2 com o motivo no stderr, o protocolo do safety-net. Entrada que nao se le, ou erro da propria
trava, tambem barra com 2: trava que libera quando falha parece cobertura, e o motivo diz o que fazer.
"""

import json
import re
import sys

AGENTE = "pleno"
DESTINO = "mecanico"
# Quem cada degrau chama de dentro dele. Agente fora daqui nao e do kit e nao e conferido.
DESCE = {"pleno": ("mecanico", "levantamento"), "mecanico": (), "levantamento": (), "navegador": (),
         "juiz-forte": (), "juiz-medio": (), "condutor": ("etapa", "juiz-forte", "juiz-medio")}
LINHA = re.compile(r"^[ \t>*_-]*decidir[*_]*[ \t]*:[*_]*[ \t]*(.*)$", re.I | re.M)
VAZIA = re.compile(r"(nada|nenhum|nenhuma)\b", re.I)
ITEM = re.compile(r"^[ \t]*(?:[-*]|\d+[.)])(?:[ \t]+(.*))?$")
NOTA = ("[trava-pleno] Este pedido veio ao `mecanico` porque não nomeava, numa linha `Decidir:` (ou na lista logo"
        " abaixo dela), a decisão que ficaria com o `pleno`. Se ele exigir julgamento que o prompt não fixa, PARAR"
        " antes de editar e devolver BLOQUEIO dizendo qual decisão falta.\n\n")
DESVIO = ("trava-pleno: o `pleno` sem decisão nomeada em `Decidir:` rodou no `mecanico`, o degrau da tarefa já"
          " desenhada. BLOQUEIO por decisão no retorno: relançar no `pleno` nomeando a decisão.")
SUBIDA = ("trava-pleno: de dentro do `{}` só se desce de degrau, e `{}` não está abaixo dele ({})."
          " Subir é da sessão principal, pela regra de 1 strike: devolva o bloqueio no retorno.")


def nomeia(valor):
    valor = valor.strip(" \t*_")
    return len(valor) >= 8 and "<" not in valor and not VAZIA.match(valor)


def itens(resto):
    """Os itens de lista logo abaixo da linha `Decidir:`, até a primeira linha vazia ou que não é item."""
    for linha in resto.split("\n")[1:]:
        item = ITEM.match(linha.rstrip("\r"))
        if not item:
            return
        yield item.group(1) or ""


def decisao(prompt):
    # A decisão na mesma linha vem primeiro e não mudou; a lista só vale com a linha `Decidir:` vazia.
    for achado in LINHA.finditer(prompt):
        valor = achado.group(1)
        if valor.strip(" \t*_\r") == "":
            if any(nomeia(i) for i in itens(prompt[achado.end():])):
                return True
        elif nomeia(valor):
            return True
    return False


def main():
    e = json.load(sys.stdin)
    entrada = e.get("tool_input") or {}
    if e.get("tool_name") not in ("Agent", "Task"):
        return 0
    alvo, chamador = entrada.get("subagent_type"), e.get("agent_type")
    if chamador in DESCE and alvo not in DESCE[chamador]:
        abaixo = ", ".join(f"`{a}`" for a in DESCE[chamador]) or "é o último degrau"
        sys.stderr.write(SUBIDA.format(chamador, alvo, abaixo) + "\n")
        return 2
    prompt = str(entrada.get("prompt", ""))
    if alvo != AGENTE or decisao(prompt):
        return 0
    # Modelo e esforço por disparo eram do pleno: o mecanico roda nos do frontmatter dele.
    nova = {k: v for k, v in entrada.items() if k not in ("model", "effort")}
    nova.update(subagent_type=DESTINO, prompt=NOTA + prompt)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": "trava-pleno: pleno sem Decidir desviado ao mecanico",
        "updatedInput": nova,
        "additionalContext": DESVIO,
    }}, ensure_ascii=False))
    return 0


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-pleno: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correcao ao prumo.\n")
    codigo = 2
sys.exit(codigo)
