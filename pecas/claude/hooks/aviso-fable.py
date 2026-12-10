#!/usr/bin/env python3
"""Aviso do fable: a queda do fable para o opus em tempo de uso, no Claude Code. Uma regra, um lugar.

Por que existe: o Prumo e publico e generico. Quem tem o Fable pode escolhe-lo para um papel no instalador
(o padrao e o --recomendado nunca o escolhem); quem escolheu sem ter o plano que o oferece ve o subagente parar
com "Claude stopped here because Fable ... now requires usage credits" (erro de API do tipo rate_limit, que o
Claude Code nao troca sozinho de modelo; o fallbackModel nao cobre cobranca nem limite). O hook faz a troca:

1. PreToolUse(Agent): com a marca "fable indisponivel" nesta sessao, e o modelo do subagente sendo fable, devolve
   updatedInput com model "opus" (os outros campos intactos) e um aviso de uma linha. Sem marca, nada: o fable
   so entra em uso quando a pessoa o escolheu, e a primeira chamada o tenta. So o fable e trocado: nenhum outro
   modelo escolhido no instalador e reescrito.
2. PostToolUse(Agent) e PostToolUseFailure(Agent), com o erro do fable: gravam a marca e dizem ao modelo para
   repetir a mesma chamada (ela vai ao opus) e como fixar o opus pelo instalador.
3. SubagentStop e StopFailure: so gravam a marca, e so com o texto do erro de API, "API error" incluido (o agente
   em segundo plano falha por notificacao, sem o retorno do Agent; a saida desses eventos e ignorada).

O modelo efetivo e o que o Claude Code usa: tool_input.model, que vale mais que o frontmatter, ou o `model:` do
frontmatter do agente instalado em .claude/agents/. Nenhum nome de agente vive aqui. Os papeis do comando de
correcao saem do bloco "modelos" do spec/_fontes/kit.json (os que a pessoa deixou em fable).

A marca e um arquivo por sessao em tempfile.gettempdir()/claude-aviso-fable/<session_id>, como o estado dos outros
avisos. Nova sessao (/clear), nova tentativa do fable: o plano pode ter mudado.

Convivencia com a trava-pleno: os dois hooks do Agent rodam em paralelo e, se ambos devolvessem updatedInput, o
ultimo a terminar venceria. Por isso este hook roda a trava-pleno ao lado (mesmo diretorio, mesma entrada), parte
da entrada que ela reescreveu e devolve a entrada ja composta: qualquer que seja a ordem, o resultado e o mesmo.

Falha da trava-pleno (ausente, exit diferente de 0 e 2, saida que nao le, mais de 10 s) ou bloqueio dela: este hook
sai calado, sem updatedInput. Devolver a entrada sem o rebaixamento dela e terminar por ultimo a desfaria.

A marca vale ate a sessao acabar: retomar a mesma sessao (resume) depois de comprar creditos mantem o opus;
/clear abre uma sessao nova e tenta o fable. Subagente com `model: inherit` sob uma sessao principal em fable
herda o fable sem que o hook o veja, e nao e tocado.

Aviso, nunca trava: toda falha sai com 0 e em silencio (a chamada segue como estava).
"""

import json
import os
import re
import subprocess
import sys
import tempfile

ESTADO = os.path.join(tempfile.gettempdir(), "claude-aviso-fable")
# O texto real do erro (sonda de 09/12/2026): "Agent terminated early due to an API error: Claude stopped here
# because Fable 5.2 now requires usage credits. To keep this agent going, switch models or continue with usage
# credits. (error type rate_limit)". O tipo rate_limit nao separa falta de creditos: so o texto separa.
CREDITOS = re.compile(r"fable\b[^\n]{0,24}?\brequires usage credits", re.I)
COMANDO = "npx @bsdesenv/prumo instalar --etapa modelos"
QUEDA = "[aviso-fable] Fable indisponível nesta sessão: este subagente vai ao opus."


class Silencio(Exception):
    """A trava barrou ou falhou: este hook nao diz nada (nem updatedInput) por cima dela."""


def sessao_do(e):
    return re.sub(r"[^\w-]", "_", str(e.get("session_id") or "sem-sessao"))


def texto_de(valor):
    """Todo o texto de uma resposta do Claude Code, seja string, lista de blocos ou objeto."""
    if isinstance(valor, str):
        return valor
    try:
        return json.dumps(valor, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(valor)


def fable_indisponivel(e):
    """O evento traz o erro de fable sem creditos? No PostToolUse (resposta do Agent), no SubagentStop (a ultima
    fala do subagente, texto conversacional) e no StopFailure, o texto tambem tem de trazer 'API error': o
    relatorio que apenas cita a frase nao grava a marca. So o PostToolUseFailure, cujo campo `error` e o erro,
    basta a frase."""
    exige = e.get("hook_event_name") in ("PostToolUse", "SubagentStop", "StopFailure")
    campos = ("error", "error_details", "last_assistant_message", "tool_response")
    for c in campos:
        texto = texto_de(e.get(c)) if e.get(c) else ""
        if CREDITOS.search(texto) and (not exige or "api error" in texto.lower()):
            return True
    return False


def marcar(e):
    os.makedirs(ESTADO, exist_ok=True)
    with open(os.path.join(ESTADO, sessao_do(e)), "w", encoding="utf-8") as f:
        f.write("fable indisponivel\n")


def marcado(e):
    return os.path.exists(os.path.join(ESTADO, sessao_do(e)))


def projeto(e):
    return os.environ.get("CLAUDE_PROJECT_DIR") or e.get("cwd") or os.getcwd()


def modelo_do_agente(raiz, nome):
    """O `model:` do cabecalho do agente instalado, ou None."""
    if not isinstance(nome, str) or not re.fullmatch(r"[\w.-]+", nome):
        return None
    try:
        with open(os.path.join(raiz, ".claude", "agents", nome + ".md"), encoding="utf-8") as f:
            texto = f.read()
    except OSError:
        return None
    if not texto.startswith("---\n") or texto.find("\n---\n", 4) < 0:
        return None
    achado = re.search(r"(?m)^model:[ \t]*(.*)$", texto[:texto.find("\n---\n", 4) + 1])
    return achado.group(1).strip().strip("\"'") if achado else None


def papeis_em_fable(raiz):
    """Os papeis do Claude que o kit.json deixa em fable, na ordem do arquivo."""
    try:
        with open(os.path.join(raiz, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            por_papel = json.load(f)["modelos"]["claude"]
        return [p for p, v in por_papel.items() if v == "fable" and re.fullmatch(r"\w+", p)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def comando_do_opus(raiz):
    papeis = papeis_em_fable(raiz)
    pares = " ".join("--modelo claude:%s=opus" % p for p in papeis) or "--modelo claude:<papel>=opus"
    return COMANDO + " " + pares


def reescrita_da_trava(e):
    """A entrada que a trava-pleno devolve para este evento, e o resto da saida dela. (None, None) so quando ela
    nao reescreve (exit 0 sem saida). Trava que barra (exit 2) ou que falha (ausente, outro exit, saida que nao
    le, tempo esgotado) levanta Silencio: o hook sai calado, sem updatedInput, porque devolver a entrada sem o
    rebaixamento dela, e terminando por ultimo, desfaria a trava (com dois updatedInput vence o ultimo)."""
    trava = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trava-pleno.py")
    if not os.path.isfile(trava):
        raise Silencio()
    try:
        r = subprocess.run([sys.executable, trava], input=json.dumps(e), capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and not r.stdout.strip():
            return None, None
        saida = json.loads(r.stdout)["hookSpecificOutput"] if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        raise Silencio()
    if not isinstance(saida, dict) or not isinstance(saida.get("updatedInput"), dict):
        raise Silencio()
    return saida["updatedInput"], saida


def pre(e):
    if not marcado(e):
        return
    entrada = e.get("tool_input")
    if not isinstance(entrada, dict):
        return
    try:
        nova, da_trava = reescrita_da_trava(e)
    except Silencio:
        return
    base = nova if nova is not None else entrada
    modelo = base.get("model")
    if not modelo:
        modelo = modelo_do_agente(projeto(e), base.get("subagent_type"))
    if "fable" not in str(modelo or "").lower():
        return  # outro modelo, ou inherit: nada a trocar; a saida da trava, se houve, e a dela
    base = dict(base, model="opus")
    contexto = QUEDA if da_trava is None else da_trava.get("additionalContext", "") + "\n" + QUEDA
    saida = {"hookEventName": "PreToolUse", "permissionDecision": "allow",
             "permissionDecisionReason": "aviso-fable: fable indisponível, subagente desviado ao opus",
             "updatedInput": base, "additionalContext": contexto.strip()}
    print(json.dumps({"hookSpecificOutput": saida}, ensure_ascii=False))


def depois(e):
    if not fable_indisponivel(e):
        return
    marcar(e)
    if e.get("hook_event_name") not in ("PostToolUse", "PostToolUseFailure"):
        return
    aviso = ("Fable indisponível neste plano: o subagente parou por falta de créditos. Repita a mesma chamada do "
             "Agent, sem mudar nada: o kit a envia ao opus. Para deixar o opus fixo, rode: " + comando_do_opus(projeto(e)))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": e["hook_event_name"], "additionalContext": aviso}},
                     ensure_ascii=False))


def main():
    e = json.load(sys.stdin)
    evento = e.get("hook_event_name")
    if evento == "PreToolUse":
        if e.get("tool_name") in ("Agent", "Task"):
            pre(e)
    elif evento in ("PostToolUse", "PostToolUseFailure"):
        if e.get("tool_name") in ("Agent", "Task"):
            depois(e)
    elif evento in ("SubagentStop", "StopFailure"):
        depois(e)


try:
    main()
except Exception:  # inclui o Silencio: aviso nunca trava
    pass
sys.exit(0)
