#!/usr/bin/env python3
"""Prova os avisos dos dois assistentes que redesenham o painel, em projetos da banca.

O gancho registrado no settings.json roda como o Claude Code o roda, e o plugin se carrega pelo node. Com o painel
ligado, a tarefa entregue aparece como "agora" e o fim da resposta redesenha; do pedido só fica a linha que o abre;
desligado, quebrado ou sem python3, o pedido ao agente segue igual. A banca e o painel ligado vêm do painel-gatilhos.
Uso: python3 tests/painel-assistentes.test.py
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.realpath(__file__))
sys.dont_write_bytecode = True
_modulo = importlib.util.spec_from_file_location("gatilhos", os.path.join(AQUI, "painel-gatilhos.test.py"))
g = importlib.util.module_from_spec(_modulo)
_modulo.loader.exec_module(g)
banca = g.banca
CENARIOS = {"so-claude": ("claude",), "so-opencode": ("opencode",), "junto": ("claude", "opencode")}
PLUGIN = ".opencode/plugins/aviso-painel.js"
GANCHO = ".claude/hooks/aviso-painel.sh"
EVENTOS = ("PreToolUse", "Stop")
# Carrega um plugin como o OpenCode carrega, chama o gancho do momento e diz se o pedido ficou como estava e quanto
# a chamada levou. Espera antes de sair: o erro do processo que o plugin solta chega depois da chamada.
SONDA = """
import { execFileSync } from "node:child_process"
import { pathToFileURL } from "node:url"
const [plugin, pasta, momento, texto, opcoes] = process.argv.slice(1)
const { espera = 0, enche = 0, depois = null } = JSON.parse(opcoes)
const { AvisoPainel } = await import(pathToFileURL(plugin))
const ganchos = await AvisoPainel({ directory: pasta, worktree: pasta })
const args = JSON.parse(texto)
if (enche) args.prompt += "x".repeat(enche)
const antes = JSON.stringify(args), saida = { args }
const chamar = async () => {
  if (momento === "session.idle") await ganchos.event({ event: { type: momento, properties: { sessionID: "s1" } } })
  else await ganchos["tool.execute.before"]({ tool: momento, sessionID: "s1", callID: "c1" }, saida)
}
const t = performance.now()
await chamar()
const ms = performance.now() - t
if (depois) {
  execFileSync(depois[0], depois.slice(1), { cwd: pasta, stdio: "ignore" })
  await chamar()
}
const igual = saida.args === args && JSON.stringify(args) === antes
await new Promise((r) => setTimeout(r, espera))
console.log(JSON.stringify({ igual, ms }))
"""


def pedido(tarefa, agente="mecanico"):
    return {"subagent_type": agente, "description": "a tarefa", "prompt": "Tarefa: %s\ncontexto: src/x.py" % tarefa}


def comando(p, evento):
    """O comando do aviso-painel que o settings.json do projeto registra no evento, com o matcher e o prazo."""
    achados = [(grupo.get("matcher", ""), h) for grupo in json.loads(p.ler(".claude/settings.json"))["hooks"][evento]
               for h in grupo["hooks"] if "aviso-painel" in h["command"]]
    assert len(achados) == 1, (evento, achados)
    return achados[0]


def recado(p, evento, **mais):
    """O JSON que o Claude Code entrega ao gancho."""
    dados = {"hook_event_name": evento, "session_id": "s1", "cwd": p.pasta, "transcript_path": ""}
    if evento == "PreToolUse":
        dados.update(tool_name="Agent", tool_input=pedido("T-002"))
    return json.dumps(dict(dados, **mais))


def gancho(p, evento, entrada=None, projeto="", **env):
    """O gancho registrado, rodado como o Claude Code o roda: (código, o que imprimiu)."""
    return p.rodar("sh", "-c", comando(p, evento)[1]["command"], entrada=recado(p, evento) if entrada is None
                   else entrada, mais=dict(env, CLAUDE_PROJECT_DIR=projeto or p.pasta))


def sonda(p, momento, dados=None, pasta="", plugin="", env=None, **opcoes):
    """O plugin chamado pelo node: (código, o que saiu)."""
    return p.maquina.rodar(p.pasta, "node", "--input-type=module", "-e", SONDA, plugin or os.path.join(p.pasta, PLUGIN),
                           pasta or p.pasta, momento, json.dumps(dados or pedido("T-002")), json.dumps(opcoes), mais=env)


def quieta(saida):
    """O plugin não lançou, não imprimiu nada e não tocou no pedido."""
    codigo, texto = saida
    linhas = texto.split("\n")
    return codigo == 0 and len(linhas) == 2 and linhas[0].startswith('{"igual":true,') and linhas[1] == ""


def anotadas(painel):
    """[(tarefa, agente)] do que foi anotado como entregue."""
    linhas = g.ler(os.path.join(painel.comum, "prumo", "fatos")).split("\n")
    return [(f["tarefa"], f["agente"]) for f in map(json.loads, filter(None, linhas)) if f["tipo"] == "comeca"]


def anda(tarefa, readme):
    """O README diz que alguém está na tarefa."""
    return re.search(r"está (na|em \d+ tarefas:)[^\n]*%s" % tarefa, g.ler(readme)) is not None


def mostra(tarefa, readme):
    return g.esperar(lambda: anda(tarefa, readme))


def saiu_bem(saidas):
    return bool(saidas) and all(codigo == 0 for codigo, _ in saidas)


def redesenham():
    """a tarefa entregue e o fim da resposta redesenham, no Claude Code e no OpenCode"""
    nome = "a tarefa entregue e o fim da resposta redesenham, no Claude Code e no OpenCode"
    agora = "a tarefa entregue a um agente aparece como agora"
    for cenario, assistentes in CENARIOS.items():
        with banca.Maquina(kit=g.KIT) as m:
            p = banca.montar(m, cenario)
            painel = g.Painel(p)
            tem = tuple(os.path.isfile(os.path.join(p.pasta, rel)) for rel in (GANCHO, PLUGIN))
            g.conferir("%s (%s): cada assistente ganha a sua peça" % (nome, cenario),
                       tem == ("claude" in assistentes, "opencode" in assistentes), tem)
            if "claude" in assistentes:
                registro = {e: comando(p, e) for e in EVENTOS}
                g.conferir("%s (%s): registrado nos dois eventos, com o prazo" % (nome, cenario),
                           [(registro[e][0], registro[e][1].get("timeout")) for e in EVENTOS]
                           == [("Agent|Task", 5), ("", 5)], registro)
            entregues = []
            for tarefa, assistente, agente in zip(("T-002", "T-003"), assistentes, ("mecanico", "pleno")):
                caso = "(%s, %s)" % (cenario, assistente)
                g.conferir("%s %s: antes de entregar, ninguém está na %s" % (agora, caso, tarefa),
                           not anda(tarefa, painel.readme), g.ler(painel.readme)[:400])
                painel.quieto()
                saidas = []
                g.conferir("%s %s: a entrega" % (nome, caso),
                           painel.redesenhou(lambda: saidas.extend(p.entregar(tarefa, assistente, agente)))
                           and saiu_bem(saidas), (saidas, g.ler(os.path.join(painel.guarda, "erro.txt"))))
                entregues.append((tarefa, agente))
                g.conferir("%s %s" % (agora, caso), mostra(tarefa, painel.readme) and anotadas(painel) == entregues,
                           (anotadas(painel), g.ler(painel.readme)[:600]))
                painel.quieto()
                saidas = []
                g.conferir("%s %s: o fim da resposta, que não anota nada" % (nome, caso),
                           painel.redesenhou(lambda: saidas.extend(p.fim_da_resposta(assistente)))
                           and saiu_bem(saidas) and painel.quieto() and anotadas(painel) == entregues,
                           (saidas, anotadas(painel)))


def outra_pasta():
    agora = "a tarefa entregue a um agente aparece como agora"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)
        pasta, readme = painel.segunda()
        segunda = banca.Projeto(m, pasta, "junto", "")
        for tarefa, assistente in (("T-002", "claude"), ("T-003", "opencode")):
            painel.quieto()
            g.conferir("%s: entregue na segunda pasta de trabalho, nas duas telas (%s)" % (agora, assistente),
                       painel.redesenhou(lambda: segunda.entregar(tarefa, assistente), readme)
                       and mostra(tarefa, readme) and mostra(tarefa, painel.readme), g.ler(painel.readme)[:600])

        painel.quieto()
        g.conferir("%s: a conversa aberta na principal que trabalha na segunda redesenha a segunda" % agora,
                   painel.redesenhou(lambda: gancho(p, "Stop", recado(p, "Stop", cwd=pasta)), readme))
        alheia = os.path.join(m.raiz, "outro repositório")
        m.rodar(m.raiz, "git", "init", "-q", alheia)
        painel.quieto()
        dito = recado(p, "PreToolUse", cwd=alheia, tool_input=pedido("T-004"))
        g.conferir("%s: a conversa que entrou noutro repositório anota no projeto em que abriu" % agora,
                   painel.redesenhou(lambda: gancho(p, "PreToolUse", dito)) and ("T-004", "mecanico") in anotadas(painel)
                   and not os.path.exists(os.path.join(alheia, ".git", "prumo")), anotadas(painel))


def so_a_linha():
    nome = "a tarefa entregue a um agente aparece como agora"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)

        def entrega(texto, assistente="claude", agente="mecanico", titulo="a tarefa"):
            antes = len(anotadas(painel))
            painel.quieto()
            desenhou = painel.redesenhou(lambda: p.entregar("T-002", assistente, agente, texto, titulo))
            painel.quieto()
            return desenhou, anotadas(painel)[antes:]

        for assistente in ("claude", "opencode"):
            g.conferir("%s: só a tarefa da linha que abre o pedido (%s)" % (nome, assistente),
                       entrega("Tarefa: T-002\ndepende: T-003\nTarefa: T-004\n", assistente)
                       == (True, [("T-002", "mecanico")]), anotadas(painel))
            g.conferir("%s: sem número na abertura nem no título, só redesenha (%s)" % (nome, assistente),
                       entrega("Faça a parte dela.\nTarefa: T-003", assistente) == (True, []), anotadas(painel))
            g.conferir("%s: o pedido real, com a tarefa na linha e no título (%s)" % (nome, assistente),
                       entrega('Tarefa T-003 "O carrinho", do plano docs/plans/loja.md, no repositório', assistente,
                               titulo="T-003: O carrinho") == (True, [("T-003", "mecanico")]), anotadas(painel))
            g.conferir("%s: o número no meio da linha que abre o pedido (%s)" % (nome, assistente),
                       entrega("Implemente a T-003 do plano loja", assistente) == (True, [("T-003", "mecanico")]),
                       anotadas(painel))
            g.conferir("%s: duas na linha e uma no título, anota a do título (%s)" % (nome, assistente),
                       entrega("Tarefa T-002 e T-004, do plano loja", assistente, titulo="T-004: o frete")
                       == (True, [("T-004", "mecanico")]), anotadas(painel))
            g.conferir("%s: duas na linha e título sem número, não anota (%s)" % (nome, assistente),
                       entrega("Faça a T-002 e a T-004", assistente, titulo="o frete") == (True, []), anotadas(painel))
            g.conferir("%s: número só da 2ª linha em diante, não anota (%s)" % (nome, assistente),
                       entrega("Faça a parte dela.\nAgora a T-003", assistente) == (True, []), anotadas(painel))
            g.conferir("%s: XT-003 não é T-003 (%s)" % (nome, assistente),
                       entrega("Implemente a XT-003 do plano loja", assistente) == (True, []), anotadas(painel))
            g.conferir("%s: T-0031x não é T-003 (%s)" % (nome, assistente),
                       entrega("Implemente a T-0031x do plano loja", assistente)
                       == (True, [("T-0031x", "mecanico")]), anotadas(painel))
            g.conferir("%s: levantamento que só lê não anota (%s)" % (nome, assistente),
                       entrega("Levante onde se usa a T-003", assistente, agente="levantamento")
                       == (True, []), anotadas(painel))
            g.conferir("%s: plan em outra caixa que só lê não anota (%s)" % (nome, assistente),
                       entrega("Compare a T-003 com o código", assistente, agente="Plan") == (True, []), anotadas(painel))
            g.conferir("%s: a linha exata vale para levantamento (%s)" % (nome, assistente),
                       entrega("Tarefa: T-003", assistente, agente="levantamento")
                       == (True, [("T-003", "levantamento")]), anotadas(painel))
            g.conferir("%s: título que não é texto não derruba nem anota (%s)" % (nome, assistente),
                       entrega("Faça a parte dela.", assistente, titulo=["T-003"]) == (True, []), anotadas(painel))
            g.conferir("%s: espaço antes da linha conta (%s)" % (nome, assistente),
                       entrega(" Tarefa: T-003", assistente) == (True, [("T-003", "mecanico")]), anotadas(painel))
            g.conferir("%s: tarefa em minúscula conta (%s)" % (nome, assistente),
                       entrega("tarefa: T-003", assistente) == (True, [("T-003", "mecanico")]), anotadas(painel))
        for texto in ("Tarefa: T-003 e a T-004", "Tarefa: X-3", "Tarefa: T-", ""):
            g.conferir("%s: %r sem tarefa reconhecível só redesenha" % (nome, texto),
                       entrega(texto or "nada") == (True, []), anotadas(painel))
        g.conferir("%s: a linha com fim de linha do Windows" % nome,
                   entrega("Tarefa: T-003\r\nverifica: true") == (True, [("T-003", "mecanico")]), anotadas(painel))
        g.conferir("%s: nome de agente fora do formato não apaga a entrega" % nome,
                   entrega("Tarefa: T-004", agente="um agente com uma frase no nome") == (True, [("T-004", "")]),
                   anotadas(painel))


def entradas_ruins():
    nome = "painel quebrado ou desligado: o pedido ao agente segue igual"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)
        entrega = {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": pedido("T-002")}

        def copia(entrada):
            saidas = []
            desenhou = painel.redesenhou(lambda: saidas.append(p.rodar(sys.executable, "-I", painel.codigo,
                                                                       "assistente", entrada=entrada)))
            painel.quieto()
            return desenhou and saidas == [(0, "")] and not os.path.exists(os.path.join(painel.guarda, "erro.txt"))

        ruins = {
            "vazia": "", "cortada": "{", "lista": "[1]", "número": "7", "funda demais": "[" * 100000,
            "maior que o limite": json.dumps(dict(entrega, enche="x" * (1 << 20))),
            "pedido que não é texto": json.dumps(dict(entrega, tool_input={"prompt": ["Tarefa: T-002"]})),
            "entrada que não é objeto": json.dumps(dict(entrega, tool_input="Tarefa: T-002")),
            "fim de resposta com pedido": json.dumps(dict(entrega, hook_event_name="Stop")),
            "pasta que não é texto": json.dumps({"hook_event_name": "Stop", "cwd": ["x"]}),
        }
        for qual, entrada in ruins.items():
            g.conferir("%s: entrada %s só redesenha" % (nome, qual), copia(entrada) and not anotadas(painel),
                       (anotadas(painel), g.ler(os.path.join(painel.guarda, "erro.txt"))))
        g.conferir("%s: agente que não é texto" % nome,
                   copia(json.dumps(dict(entrega, tool_input=dict(pedido("T-002"), subagent_type=7))))
                   and anotadas(painel) == [("T-002", "")], anotadas(painel))

        aberta = subprocess.Popen([sys.executable, "-I", painel.codigo, "assistente"], cwd=p.pasta, env=m.env,
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            aberta.wait(15)
        except subprocess.TimeoutExpired:
            aberta.kill()
        g.conferir("%s: a entrada que ninguém fecha não deixa processo para trás" % nome, aberta.returncode == -14,
                   aberta.returncode)
        aberta.stdin.close()


def chaves():
    nome = "um pedido com chave plantada não deixa rastro na pasta do git"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)
        plantadas = [banca.chave() for _ in range(7)]
        dentro = "Tarefa: %s\nuse a chave " + plantadas[0]

        def entregas():
            for assistente in ("claude", "opencode"):
                for texto, agente, titulo in ((dentro % "T-002", "mecanico", "a tarefa"),
                                              ("Tarefa: T-002 " + plantadas[1], plantadas[2], "a tarefa"),
                                              ("Tarefa: T-003", plantadas[3], "a tarefa"),
                                              ("Faça a parte dela.", "mecanico", "T-003: " + plantadas[6])):
                    painel.quieto()
                    p.entregar("T-002", assistente, agente, texto, titulo)
            gancho(p, "Stop", recado(p, "Stop", last_assistant_message=plantadas[4], cwd="/" + plantadas[5]))
            painel.quieto()

        def rastro():
            vistos, achadas = 0, []
            for atual, _, nomes in os.walk(painel.comum):
                if "prumo" in os.path.relpath(atual, painel.comum).split(os.sep):
                    for arquivo in nomes:
                        vistos += 1
                        with open(os.path.join(atual, arquivo), "rb") as f:
                            dados = f.read()
                        achadas += [arquivo for chave in plantadas if chave.encode() in dados]
            return vistos, achadas

        entregas()
        vistos, achadas = rastro()
        g.conferir(nome, vistos > 5 and anotadas(painel) and not achadas, (vistos, achadas))
        # a mensagem do erro pode trazer texto dos outros: ela não vai ao erro.txt
        painel.mudar("desenho/telas.py", "def desenhar(",
                     "def desenhar(*_):\n    raise KeyError('texto da mensagem')\n\n\ndef _antes(")
        entregas()
        vistos, achadas = rastro()
        erro = g.ler(os.path.join(painel.guarda, "erro.txt"))
        g.conferir(nome + ": com a cópia que falha",
                   re.fullmatch(r"KeyError em desenho/telas\.py, linha \d+\n", erro) and not achadas, (erro, achadas))


def igual():
    """painel quebrado ou desligado: o pedido ao agente segue igual"""
    nome = "painel quebrado ou desligado: o pedido ao agente segue igual"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p, ligar=False)
        grande = "Tarefa: T-002\n" + "x" * 500000

        def nossos(**env):
            """Os dois avisos, nos dois momentos: os do Claude Code calados, e o do OpenCode sem tocar no pedido."""
            claude = [gancho(p, e, **env) for e in EVENTOS]
            opencode = [sonda(p, momento, env=env, espera=300) for momento in ("task", "session.idle")]
            return claude == [(0, "")] * 2 and all(map(quieta, opencode)), (claude, opencode)

        def todos():
            """Tudo o que o projeto roda numa entrega e num fim de resposta, nos dois assistentes."""
            return [f(*a) for a in (("claude",), ("opencode",))
                    for f in (lambda x: p.entregar("T-002", x), p.fim_da_resposta)]

        # um python3 que anota quando é chamado: com o painel desligado, nenhum dos dois avisos o abre
        falso, abriu = os.path.join(m.raiz, "falso"), os.path.join(m.raiz, "abriu")
        os.makedirs(falso)
        g.escrever(os.path.join(falso, "python3"), "#!/bin/sh\necho abriu >> '%s'\n" % abriu)
        os.chmod(os.path.join(falso, "python3"), 0o755)
        vigiado = {"PATH": falso + os.pathsep + m.env["PATH"]}

        ok, saidas = nossos(**vigiado)
        g.conferir(nome + ": desligado, e sem abrir processo", ok and not os.path.exists(abriu), saidas)
        base = todos()
        g.conferir(nome + ": desligado, nada se anota", not os.path.exists(os.path.join(painel.comum, "prumo", "fatos")))

        ligar = ["node", os.path.join(m.kit, "bin", "prumo.mjs"), "painel", "--sem-rede"]
        saida = sonda(p, "task", pedido("T-004", "pleno"), depois=ligar, espera=300)
        g.conferir(nome + ": ligado no meio da conversa, o plugin já o vê", quieta(saida)
                   and g.esperar(lambda: anotadas(painel) == [("T-004", "pleno")]), (saida, anotadas(painel)))
        painel.quieto()
        ok, saidas = nossos()
        g.conferir(nome + ": ligado", ok and todos() == base, saidas)

        painel.quieto()
        sem = {"PATH": g.sem_python(m)}
        assert m.rodar(p.pasta, "sh", "-c", "command -v python3", mais=sem)[0] != 0
        antes = os.stat(painel.readme).st_ino
        ok, saidas = nossos(**sem)
        g.conferir(nome + ": sem python3", ok and os.stat(painel.readme).st_ino == antes, saidas)

        sem_git = os.path.join(m.raiz, "sem-git")
        os.makedirs(sem_git)
        for programa in ("sh", "python3"):
            os.symlink(next(os.path.join(d, programa) for d in m.env["PATH"].split(os.pathsep)
                            if os.path.isfile(os.path.join(d, programa))), os.path.join(sem_git, programa))
        saida = p.rodar("/bin/sh", os.path.join(p.pasta, GANCHO), entrada="{}",
                        mais={"PATH": sem_git, "CLAUDE_PROJECT_DIR": p.pasta})
        g.conferir(nome + ": sem git", saida == (0, ""), saida)

        solta = os.path.join(m.raiz, "solta")
        os.makedirs(solta)
        sh = p.rodar("sh", os.path.join(p.pasta, GANCHO), entrada="{}", mais={"CLAUDE_PROJECT_DIR": solta})
        js = sonda(p, "task", pasta=solta, espera=300)
        g.escrever(os.path.join(solta, ".git"), "isto não aponta lugar nenhum")
        torto = sonda(p, "task", pasta=solta, espera=300)
        g.conferir(nome + ": fora de um repositório", sh == (0, "") and quieta(js) and quieta(torto), (sh, js, torto))

        painel.quieto()
        g.escrever(os.path.join(painel.codigo, "__main__.py"), "isto não é python (\n")
        ok, saidas = nossos()
        g.conferir(nome + ": quebrado", ok and todos() == base, saidas)
        # a cópia sai sem ler a entrada, e o pedido é maior do que cabe no caminho até ela
        sh = [gancho(p, "PreToolUse", recado(p, "PreToolUse", tool_input={"prompt": grande}))]
        js = sonda(p, "task", enche=4000000, espera=800)
        g.conferir(nome + ": quebrado, com um pedido enorme", sh == [(0, "")] and quieta(js), (sh, js))

        codigo, saida = p.painel("--remover")
        g.conferir(nome + ": tirado", codigo == 0 and nossos(**vigiado)[0] and not os.path.exists(abriu)
                   and todos() == base, saida[-400:])


def repetido():
    nome = "o fim da resposta repetido não empilha desenho nem processo"
    with banca.Maquina(kit=g.KIT) as m:
        p = banca.montar(m, "junto")
        painel = g.Painel(p)
        painel.contar()
        for assistente, chamar in (("claude", lambda: gancho(p, "Stop")), ("opencode", lambda: sonda(p, "session.idle"))):
            painel.quieto()
            if os.path.exists(painel.registro):
                os.remove(painel.registro)
            with painel.segurado():
                antes = time.monotonic()
                chamar()
                voltou = time.monotonic() - antes < 10  # com o desenho preso, quem chamou não espera por ele
                comecou = g.esperar(painel.desenhos)
                for _ in range(9):
                    chamar()
                sozinho = g.esperar(lambda: painel.vivos() == 1)
            painel.quieto()
            g.conferir("%s (%s)" % (nome, assistente),
                       voltou and comecou and sozinho and len(painel.desenhos()) == 2,
                       (voltou, comecou, sozinho, painel.desenhos()))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="painel assistentes é-") as caixa:
        tempfile.tempdir = os.path.realpath(caixa)
        g.KIT = g.clonar_o_kit(tempfile.tempdir)
        with ThreadPoolExecutor(4) as juntos:
            list(juntos.map(g.rodar_o_grupo, (redesenham, outra_pasta, so_a_linha, entradas_ruins, chaves, igual,
                                              repetido)))
    print("painel-assistentes: %d de %d" % (g.TOTAL - len(g.FALHAS), g.TOTAL))
    sys.exit(1 if g.FALHAS else 0)
