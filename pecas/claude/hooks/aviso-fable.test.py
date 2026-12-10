#!/usr/bin/env python3
"""Teste do aviso-fable: a queda do fable para o opus, com o payload de cada evento e o texto real do erro.

Cada caso roda o hook como o Claude Code o roda (JSON no stdin) com TMPDIR e CLAUDE_PROJECT_DIR de um diretório
do teste: a marca da sessão e os agentes não tocam o /tmp nem o projeto reais. Uso: python3 aviso-fable.test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-fable.py")
# O texto que o Claude Code devolveu na sonda de 09/12/2026 (conta Pro, subagente com model fable)
ERRO = ("Agent terminated early due to an API error: Claude stopped here because Fable 5.2 now requires usage "
        "credits. To keep this agent going, switch models or continue with usage credits. (error type rate_limit)")
casos = []


def conferir(nome, ok):
    casos.append((nome, bool(ok)))


def agente(raiz, nome, modelo):
    os.makedirs(os.path.join(raiz, ".claude", "agents"), exist_ok=True)
    with open(os.path.join(raiz, ".claude", "agents", nome + ".md"), "w", encoding="utf-8") as f:
        f.write("---\nname: %s\nmodel: %s\n---\n\ncorpo\n" % (nome, modelo))


def campo(h, nome):
    """O campo da saída do hook, ou vazio: a asserção falha por valor, não por TypeError, quando não há saída."""
    return (h or {}).get(nome, "")


def kit(raiz, modelos):
    os.makedirs(os.path.join(raiz, "spec", "_fontes"), exist_ok=True)
    with open(os.path.join(raiz, "spec", "_fontes", "kit.json"), "w", encoding="utf-8") as f:
        json.dump({"modelos": modelos}, f)


with tempfile.TemporaryDirectory() as tmp:
    raiz = os.path.join(tmp, "projeto")
    sem_kit = os.path.join(tmp, "projeto-sem-kit")
    os.makedirs(raiz)
    os.makedirs(sem_kit)
    estado = os.path.join(tmp, "tmp")
    os.makedirs(estado)
    env = dict(os.environ, TMPDIR=estado, CLAUDE_PROJECT_DIR=raiz)

    def rodar(entrada, ambiente=None, hook=HOOK):
        bruto = entrada if isinstance(entrada, str) else json.dumps(entrada)
        r = subprocess.run([sys.executable, hook], input=bruto, capture_output=True, text=True, env=ambiente or env)
        saida = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None
        return r.returncode, saida, r.stderr

    def marca(sessao):
        return os.path.exists(os.path.join(estado, "claude-aviso-fable", sessao))

    def pre(sessao, **entrada):
        return rodar({"session_id": sessao, "hook_event_name": "PreToolUse", "tool_name": "Agent",
                      "tool_input": entrada})

    agente(raiz, "pleno", "fable")
    agente(raiz, "mecanico", "haiku")
    agente(raiz, "juiz-forte", "opus")
    agente(raiz, "levantamento", "inherit")
    kit(raiz, {"claude": {"principal": "opus", "leve": "haiku", "pleno": "fable"}})
    ENTRADA = {"subagent_type": "pleno", "description": "d", "prompt": "Decidir: onde fica a query\nfaça",
               "model": "fable", "run_in_background": True}

    # 1. Sem marca, o fable segue como a pessoa escolheu: nada é reescrito
    conferir("sem marca: PreToolUse com fable não muda nada", pre("s1", **ENTRADA) == (0, None, ""))

    # 2. PostToolUse(Agent) com o erro real: grava a marca e orienta a repetir; o comando sai do kit.json
    c, h, _ = rodar({"session_id": "s1", "hook_event_name": "PostToolUse", "tool_name": "Agent", "tool_input": ENTRADA,
                     "tool_response": ERRO})
    conferir("PostToolUse com o texto real: grava a marca da sessão", c == 0 and marca("s1"))
    conferir("PostToolUse: additionalContext manda repetir a mesma chamada, que irá ao opus, no evento certo",
             h and h["hookEventName"] == "PostToolUse" and "Repita a mesma chamada" in h["additionalContext"]
             and "opus" in h["additionalContext"])
    conferir("PostToolUse: o comando exato fixa o opus no papel que está em fable (do kit.json), pelo instalador",
             h and "npx @bsdesenv/prumo instalar --etapa modelos --modelo claude:pleno=opus" in h["additionalContext"]
             and "--modelo claude:leve" not in h["additionalContext"])

    # 3. Com a marca: o PreToolUse troca só o fable, e o objeto sai inteiro
    c, h, _ = pre("s1", **ENTRADA)
    nova = (h or {}).get("updatedInput", {})
    conferir("com marca: model fable vira opus, com todos os outros campos intactos",
             c == 0 and nova == dict(ENTRADA, model="opus"))
    conferir("com marca: allow, motivo e aviso de uma linha",
             campo(h, "permissionDecision") == "allow" and campo(h, "additionalContext").count("\n") == 0
             and "Fable indisponível" in campo(h, "additionalContext") and "opus" in campo(h, "additionalContext"))
    sem_modelo = {k: v for k, v in ENTRADA.items() if k != "model"}
    conferir("com marca: sem model na chamada, vale o frontmatter do agente (pleno em fable): vira opus",
             (pre("s1", **sem_modelo)[1] or {}).get("updatedInput") == dict(sem_modelo, model="opus"))
    conferir("com marca: o model da chamada vence o frontmatter (sonnet na chamada, fable no agente): nada",
             pre("s1", **dict(ENTRADA, model="sonnet")) == (0, None, ""))
    conferir("com marca: id claude-fable e variante [1m] também caem",
             all((pre("s1", **dict(ENTRADA, model=m))[1] or {}).get("updatedInput", {}).get("model") == "opus"
                 for m in ("claude-fable-5-2", "fable[1m]", "FABLE")))
    conferir("com marca: só o fable cai: opus, sonnet, haiku, inherit e id de outro modelo ficam como estão",
             all(pre("s1", **dict(ENTRADA, model=m)) == (0, None, "")
                 for m in ("opus", "sonnet", "haiku", "inherit", "claude-sonnet-5-5")))
    conferir("com marca: agente cujo frontmatter não é fable (mecanico em haiku, juiz-forte em opus, inherit): nada",
             all(pre("s1", subagent_type=a, prompt="x") == (0, None, "")
                 for a in ("mecanico", "juiz-forte", "levantamento")))
    conferir("com marca: agente sem arquivo ou com nome estranho: nada, sem erro",
             pre("s1", subagent_type="nao-existe", prompt="x") == (0, None, "")
             and pre("s1", subagent_type="../x", prompt="x") == (0, None, ""))
    conferir("a marca é por sessão: outra sessão segue sem queda", pre("s2", **ENTRADA) == (0, None, ""))

    # 4. A trava-pleno ao lado: a entrada devolvida já tem a reescrita dela, qualquer que seja a ordem dos dois hooks
    sem_decidir = dict(ENTRADA, prompt="faça tudo")
    agente(raiz, "mecanico", "fable")
    c, h, _ = pre("s1", **sem_decidir)
    nova = (h or {}).get("updatedInput", {})
    conferir("trava-pleno + queda: pleno sem Decidir vai ao mecanico (trava), no opus (queda), com a nota da trava",
             c == 0 and nova.get("subagent_type") == "mecanico" and nova.get("model") == "opus"
             and nova.get("prompt", "").startswith("[trava-pleno]") and nova.get("prompt", "").endswith("faça tudo")
             and nova.get("run_in_background") is True)
    conferir("trava-pleno + queda: o contexto leva o desvio da trava e o aviso da queda",
             "trava-pleno" in campo(h, "additionalContext") and "Fable indisponível" in campo(h, "additionalContext"))
    agente(raiz, "mecanico", "haiku")
    conferir("trava-pleno sem fable no destino: a queda cala e deixa a saída da trava (mecanico em haiku)",
             pre("s1", **sem_decidir) == (0, None, ""))
    c, h, err = rodar({"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Agent",
                       "agent_type": "juiz-forte", "tool_input": ENTRADA})
    conferir("a trava barra (juiz chamando agente): a queda não diz nada por cima do bloqueio", (c, h) == (0, None))

    # 5. PostToolUseFailure, SubagentStop e StopFailure
    c, h, _ = rodar({"session_id": "f1", "hook_event_name": "PostToolUseFailure", "tool_name": "Agent",
                     "tool_input": ENTRADA, "error": ERRO})
    conferir("PostToolUseFailure com o erro: grava a marca e orienta, no evento certo",
             c == 0 and marca("f1") and campo(h, "hookEventName") == "PostToolUseFailure"
             and "Repita a mesma chamada" in campo(h, "additionalContext"))
    c, h, _ = rodar({"session_id": "f2", "hook_event_name": "SubagentStop", "agent_type": "pleno",
                     "last_assistant_message": ERRO})
    conferir("SubagentStop com o erro: só grava a marca, sem saída", (c, h) == (0, None) and marca("f2"))
    c, h, _ = rodar({"session_id": "f3", "hook_event_name": "StopFailure", "error": "rate_limit",
                     "error_details": ERRO, "last_assistant_message": ""})
    conferir("StopFailure com o erro em error_details: só grava a marca, sem saída",
             (c, h) == (0, None) and marca("f3"))
    c, h, _ = rodar({"session_id": "f4", "hook_event_name": "StopFailure", "error": "rate_limit", "error_details": "",
                     "last_assistant_message": ERRO})
    conferir("StopFailure com o erro em last_assistant_message: grava a marca", c == 0 and marca("f4"))

    # 6. O que não é o erro do fable não grava nada
    for nome, ev in (
        ("rate_limit de outro modelo", {"hook_event_name": "PostToolUseFailure", "error": "Claude stopped here "
                                        "because Opus 4.6 now requires usage credits (error type rate_limit)"}),
        ("erro de rede", {"hook_event_name": "PostToolUseFailure", "error": "API error: connection reset"}),
        ("o fable sem o erro de créditos", {"hook_event_name": "PostToolUseFailure", "error": "Fable ok, done"}),
        ("a frase só citada no relatório (PostToolUse sem 'API error')",
         {"hook_event_name": "PostToolUse", "tool_response": "O relatório cita: Fable 5.2 now requires usage credits."}),
        ("resposta normal do Agent", {"hook_event_name": "PostToolUse", "tool_response": "feito, 3 arquivos"}),
        ("SubagentStop normal", {"hook_event_name": "SubagentStop", "last_assistant_message": "pronto"}),
    ):
        sessao = "n-" + str(len(casos))
        c, h, _ = rodar(dict(ev, session_id=sessao, tool_name="Agent", tool_input={}))
        conferir("não grava marca: " + nome, (c, h) == (0, None) and not marca(sessao))
    c, h, _ = rodar({"session_id": "o1", "hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_response": ERRO})
    conferir("não grava marca: PostToolUse de outra ferramenta com a frase", (c, h) == (0, None) and not marca("o1"))
    c, h, _ = rodar({"session_id": "o2", "hook_event_name": "PostToolUse", "tool_name": "Agent",
                     "tool_response": {"content": [{"type": "text", "text": ERRO}]}})
    conferir("PostToolUse com a resposta em bloco de texto (objeto): também reconhece", c == 0 and marca("o2"))

    # 7. Sem kit.json ou sem fable nele, o comando leva o papel por preencher; com dois papéis, os dois
    c, h, _ = rodar({"session_id": "k1", "hook_event_name": "PostToolUseFailure", "tool_name": "Agent", "error": ERRO},
                    dict(env, CLAUDE_PROJECT_DIR=sem_kit))
    conferir("sem kit.json: o comando traz o papel por preencher, com o --modelo claude:<papel>=opus",
             "--modelo claude:<papel>=opus" in campo(h, "additionalContext"))
    kit(raiz, {"claude": {"leve": "fable", "pleno": "fable", "principal": "opus"}})
    c, h, _ = rodar({"session_id": "k2", "hook_event_name": "PostToolUseFailure", "tool_name": "Agent", "error": ERRO})
    conferir("dois papéis em fable no kit.json: o comando cobre os dois",
             "--modelo claude:leve=opus --modelo claude:pleno=opus" in campo(h, "additionalContext"))

    # 8. Entrada ruim ou evento de outra coisa: sempre exit 0 e silêncio (aviso nunca trava)
    conferir("entrada que não é JSON: exit 0, em silêncio", rodar("{quebrado")[::2] == (0, ""))
    conferir("evento de outra ferramenta ou sem nome: silêncio",
             rodar({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}})
             == (0, None, "") and rodar({}) == (0, None, ""))
    conferir("tool_input que não é objeto, com marca: silêncio",
             rodar({"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": "x"})
             == (0, None, ""))
    # A marca que não grava, isolada no TMPDIR do teste: o lugar da pasta de estado é um arquivo comum, então o
    # makedirs falha. (Com TMPDIR inválido o Python cairia no /tmp real e gravaria a marca lá.)
    sem_gravar = os.path.join(tmp, "tmp-sem-gravar")
    os.makedirs(sem_gravar)
    open(os.path.join(sem_gravar, "claude-aviso-fable"), "w").close()
    c, h, _ = rodar({"session_id": "z", "hook_event_name": "PostToolUse", "tool_name": "Agent", "tool_response": ERRO},
                    dict(env, TMPDIR=sem_gravar))
    conferir("a marca que não grava (pasta de estado ocupada por um arquivo): exit 0, em silêncio, sem barrar",
             (c, h) == (0, None) and os.path.isfile(os.path.join(sem_gravar, "claude-aviso-fable")))

    # 9. A trava-pleno que falha não é a trava que não reescreve: com falha, o aviso cala (sem updatedInput), para não
    #    devolver o pleno sem o rebaixamento dela (com dois updatedInput, vence o último a terminar). Cópia do hook
    #    com uma trava de mentira ao lado, por caso.
    agente(raiz, "mecanico", "fable")
    real = os.path.join(os.path.dirname(HOOK), "trava-pleno.py")
    pre_pleno = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Agent",
                 "tool_input": sem_decidir}
    com_decidir = dict(pre_pleno, tool_input=ENTRADA)

    def com_trava(nome, codigo=None):
        pasta = os.path.join(tmp, "hook-" + nome)
        os.makedirs(pasta)
        shutil.copy(HOOK, os.path.join(pasta, "aviso-fable.py"))
        if codigo is not None:
            with open(os.path.join(pasta, "trava-pleno.py"), "w", encoding="utf-8") as f:
                f.write(codigo)
        return os.path.join(pasta, "aviso-fable.py")

    ok_real = com_trava("real", open(real, encoding="utf-8").read())
    nova = campo(rodar(pre_pleno, hook=ok_real)[1], "updatedInput") or {}
    conferir("controle: a cópia com a trava real rebaixa (pleno sem Decidir vai ao mecanico, no opus)",
             nova.get("subagent_type") == "mecanico" and nova.get("model") == "opus")
    muda = com_trava("muda", "import sys\nsys.exit(0)\n")
    c, h, _ = rodar(com_decidir, hook=muda)
    conferir("a trava que não reescreve (exit 0 sem saída) não é falha: o aviso segue e põe o opus no pleno",
             c == 0 and campo(h, "updatedInput") == dict(ENTRADA, model="opus"))
    falhas_da_trava = (
        ("trava ausente", None),
        ("trava com exit 1", "import sys\nsys.exit(1)\n"),
        ("trava com exit 3", "import sys\nsys.exit(3)\n"),
        ("trava com exit 1 e a reescrita válida na saída",
         "import json, sys\ne = json.load(sys.stdin)['tool_input']\n"
         "print(json.dumps({'hookSpecificOutput': {'updatedInput': dict(e, subagent_type='mecanico')}}))\nsys.exit(1)\n"),
        ("trava com saída que não é JSON", "print('lixo')\n"),
        ("trava com JSON que não é objeto", "print('[]')\n"),
        ("trava com JSON sem updatedInput", "print('{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\"}}')\n"),
        ("trava que estoura os 10 s", "import time\ntime.sleep(30)\n"),
    )
    for nome, codigo in falhas_da_trava:
        c, h, _ = rodar(pre_pleno, hook=com_trava(nome.replace(" ", "-"), codigo))
        conferir("falha da trava (%s): o aviso cala, sem updatedInput" % nome, (c, h) == (0, None))
    c, h, _ = rodar(com_decidir, hook=com_trava("barra", "import sys\nsys.stderr.write('barrado')\nsys.exit(2)\n"))
    conferir("a trava que barra (exit 2): o aviso cala", (c, h) == (0, None))
    agente(raiz, "mecanico", "haiku")

    # 10. A frase só citada em SubagentStop e StopFailure não grava a marca: também exigem "API error"
    CITA = "Revisei o hook: ele reconhece 'Fable 5.2 now requires usage credits' e grava a marca."
    for nome, ev in (
        ("SubagentStop com o relatório que cita a frase",
         {"hook_event_name": "SubagentStop", "last_assistant_message": CITA}),
        ("StopFailure com a frase em last_assistant_message, sem 'API error'",
         {"hook_event_name": "StopFailure", "error": "rate_limit", "last_assistant_message": CITA}),
        ("StopFailure com a frase em error_details, sem 'API error'",
         {"hook_event_name": "StopFailure", "error": "rate_limit",
          "error_details": "Claude stopped here because Fable 5.2 now requires usage credits."}),
    ):
        sessao = "c-" + str(len(casos))
        c, h, _ = rodar(dict(ev, session_id=sessao))
        conferir("não grava marca: " + nome, (c, h) == (0, None) and not marca(sessao))
    c, h, _ = rodar({"session_id": "c-real", "hook_event_name": "SubagentStop", "last_assistant_message": ERRO})
    conferir("SubagentStop com o texto real medido: grava a marca", (c, h) == (0, None) and marca("c-real"))
    c, h, _ = rodar({"session_id": "c-real2", "hook_event_name": "StopFailure", "error": "rate_limit",
                     "error_details": ERRO})
    conferir("StopFailure com o texto real medido: grava a marca", (c, h) == (0, None) and marca("c-real2"))

falhas = [n for n, ok in casos if not ok]
for n in falhas:
    print("  falhou: " + n)
print("aviso-fable: %d passaram, %d falharam" % (len(casos) - len(falhas), len(falhas)))
sys.exit(1 if falhas else 0)
