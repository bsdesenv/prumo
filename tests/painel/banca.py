"""A bancada do painel: projetos de verdade, com o kit instalado, um por cenário, numa máquina isolada.

Cada máquina tem casa e configuração do git próprias, dentro da pasta temporária: nada daqui lê nem grava a
casa de quem roda o teste. Uso, dentro de um teste:

    with banca.Maquina() as m:
        p = banca.montar(m, "maquina")          # um cenário pronto, dos CENARIOS
        p.trabalhar(banca.PLANO, "T-002")       # mais uma tarefa, como o roteiro do kit manda
        codigo, tela = p.painel("planos")       # o que a pessoa vê

`lugar` é onde o ambiente mora: "junto", "spec", "maquina" ou "aparte", os quatro atalhos do instalador.
"""
import json
import os
import pty
import re
import secrets
import select
import shutil
import string
import subprocess
import sys
import tempfile
import time

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SUJAS = ("GIT_", "XDG_", "CLAUDE", "ANTHROPIC", "OPENCODE", "GH_", "GITHUB_", "GITLAB_", "PRUMO_", "NPM_", "VSCODE_",
         "COLORTERM", "NO_COLOR", "FORCE_COLOR", "SSH_ASKPASS")

TAREFA = """### %(id)s — %(titulo)s [%(estado)s]
- refs: AC-%(num)s
- depende: %(depende)s
%(frente)s- escreve: src/%(id)s.py
- possui: -
- le: -
- contexto: src/%(id)s.py
- prova: a tela mostra %(titulo)s
- verifica: true
- executor: mecanico
%(motivo)s"""


# Carrega os plugins do projeto como o OpenCode carrega, e chama o gancho do momento em cada um.
PLUGINS = """
import { existsSync, readdirSync } from "node:fs"
import { join } from "node:path"
import { pathToFileURL } from "node:url"
const [pasta, momento, texto] = process.argv.slice(1)
const dados = JSON.parse(texto), plugins = join(pasta, ".opencode/plugins"), saidas = []
const mudo = new Proxy(function () {}, { get: (_, n) => (n === "then" ? undefined : mudo), apply: () => mudo })
for (const nome of existsSync(plugins) ? readdirSync(plugins).filter((n) => n.endsWith(".js")).sort() : []) {
  for (const criar of Object.values(await import(pathToFileURL(join(plugins, nome))))) {
    if (typeof criar !== "function") continue
    try {
      const ganchos = await criar({ client: mudo, $: mudo, project: { id: "p", worktree: pasta }, directory: pasta, worktree: pasta })
      if (momento === "session.idle") await ganchos.event?.({ event: { type: momento, properties: dados } })
      else await ganchos["tool.execute.before"]?.({ tool: momento, sessionID: "s1", callID: "c1" }, { args: dados })
      saidas.push([0, nome])
    } catch (erro) {
      saidas.push([1, nome + ": " + erro.message])
    }
  }
}
console.log("\\n" + JSON.stringify(saidas))
"""


def chave(tamanho=40):
    """Uma chave falsa, nova a cada chamada: o que se procura nas saídas é ela."""
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(tamanho))


def texto_do_plano(titulo, devs=1, tarefas=4, prontas=0, nomes=(), status="em-implementacao", primeira=1,
                   comunicados="", titulos=None):
    """Um plano no formato do kit, que o validador aceita. Com `devs` 2 ou mais, a tarefa 1 é a fundação e as
    outras se dividem entre as frentes; com um, as tarefas não levam `frente:`."""
    ids = ["T-%03d" % (primeira + i) for i in range(tarefas)]
    blocos = []
    for i, ident in enumerate(ids):
        frente = "" if devs == 1 else "- frente: %d\n" % (0 if i == 0 else (i - 1) % devs + 1)
        blocos.append(TAREFA % {
            "id": ident, "num": ident[2:], "titulo": (titulos or {}).get(ident, "Parte %d" % (primeira + i)),
            "estado": "concluida" if i < prontas else "pendente", "depende": "-" if i == 0 else ids[0],
            "frente": frente, "motivo": "" if i == 0 else "- motivo_depende: usa o que a primeira entrega\n"})
    cabeca = ["limite: 4", "devs: %d" % devs]
    if devs > 1:
        cabeca += ["dev_%d: %s" % (n, nome) for n, nome in enumerate(nomes, 1)]
    cabeca += ["justificativa: a primeira tarefa entrega o que as outras usam"]
    if tarefas > 1:
        cabeca += ["motivo_serial: a primeira entrega o que as outras usam"]
    historias = "\n\n".join("#### AC-%s — Parte %s\n\n- **Dado** a tela\n- **Quando** ela abre\n- **Então** mostra a "
                            "parte %s\n\nVerificação:\n1. `true`" % (x[2:], x[2:], x[2:]) for x in ids)
    return ("# %s\n\n> 28/12/2026 · status: %s · devs: %d\n\n## Histórias\n\n%s\n\n## Grafo de execução\n\n"
            "```plano\n%s\n\n%s```\n%s" % (titulo, status, devs, historias, "\n".join(cabeca), "\n".join(blocos),
                                          comunicados))


class Projeto:
    """Uma pasta de projeto numa máquina, com o git e o servidor dela."""

    def __init__(self, maquina, pasta, lugar, servidor):
        self.maquina, self.pasta, self.lugar, self.servidor = maquina, pasta, lugar, servidor
        self.servidor_do_ambiente = ""

    def rodar(self, *args, **mais):
        return self.maquina.rodar(self.pasta, *args, **mais)

    def git(self, *args):
        codigo, saida = self.rodar("git", *args)
        assert codigo == 0, "git %s saiu %d: %s" % (" ".join(args), codigo, saida[-400:])
        return saida.strip()

    def escrever(self, rel, texto):
        alvo = os.path.join(self.pasta, rel)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with open(alvo, "w", encoding="utf-8") as f:
            f.write(texto)
        return alvo

    def ler(self, rel):
        with open(os.path.join(self.pasta, rel), encoding="utf-8") as f:
            return f.read()

    def ambiente(self, *args):
        return self.rodar(sys.executable, os.path.join(self.maquina.kit, "ambiente.py"), *args)

    def ligar_servidor_do_ambiente(self, servidor=""):
        """Cria o servidor do ambiente à parte, liga (o comando pede o sim num terminal) e envia."""
        self.servidor_do_ambiente = servidor or self.pasta + "-ambiente.git"
        if not os.path.isdir(self.servidor_do_ambiente):
            self.rodar("git", "init", "-q", "--bare", self.servidor_do_ambiente)
        codigo, tela = self.maquina.no_terminal(self.pasta, sys.executable, os.path.join(self.maquina.kit, "ambiente.py"),
                                                "remoto", self.servidor_do_ambiente, resposta="s")
        assert codigo == 0, tela[-600:]
        return self.ambiente("enviar")

    def plano(self, ident, de_antes=False, **campos):
        """Grava (ou regrava) docs/plans/<ident>.md e o guarda no lugar dele, sem mexer em código.
        `de_antes` vai ao guardar."""
        campos.setdefault("titulo", ident)
        self.escrever("docs/plans/%s.md" % ident, texto_do_plano(**campos))
        self.guardar("docs(plans): %s" % ident, de_antes=de_antes)

    def guardar(self, mensagem, de_antes=False):
        """O que o roteiro do kit manda depois de mexer num plano: commit com o projeto, `salvar` à parte, e nada
        com ele só na máquina.

        `de_antes` leva --no-verify, que pula o pre-commit (o portão dos planos) e o commit-msg (spec, mensagem e
        rodapé de frente). O painel também mostra o plano reprovado que já estava no projeto antes do portão, como dois
        em execução na mesma pasta, e hoje esse commit é recusado: só os commits que criam esse estado o usam."""
        if self.lugar == "junto":
            self.git("add", "-A", "docs", "spec")
            pular = ["--no-verify"] if de_antes else []
            codigo, saida = self.rodar("git", "commit", "-q", "--allow-empty", *pular, "-m", mensagem,
                                       mais={"SPEC_OK": "bancada do painel, sem spec de verdade"})
            assert codigo == 0, saida[-600:]
        elif self.lugar == "aparte":
            self.ambiente("salvar")

    def enviar(self):
        """Leva ao servidor o que está pronto: o código e, com o ambiente à parte, o ambiente."""
        self.git("push", "-q", "origin", "HEAD")
        if self.lugar == "aparte":
            self.ambiente("enviar")

    def integracao(self, ramo="main"):
        """Diz no convencoes.md, que o assistente escreve no primeiro uso do kit, em que branch as frentes se
        juntam: o comando de recado pede isso."""
        self.escrever("spec/convencoes.md", "# Convenções\n\nintegracao: %s\n" % ramo)
        self.guardar("docs(spec): o branch em que as frentes se juntam")

    def comunicar(self, *args):
        """Um recado para outra frente, pelo comando do kit: comunicar("<plano>.<n>", "texto")."""
        codigo, saida = self.rodar("sh", "spec/_fontes/frentes.sh", "comunicar", *args)
        assert codigo == 0, saida[-600:]
        self.guardar("docs(plans): recado entre as frentes")
        return saida

    def marcar(self, ident, tarefa, estado="concluida"):
        """Muda o estado de uma tarefa no arquivo do plano."""
        rel = "docs/plans/%s.md" % ident
        linhas = self.ler(rel).split("\n")
        for i, linha in enumerate(linhas):
            if linha.startswith("### %s " % tarefa):
                linhas[i] = linha[:linha.rindex("[")] + "[%s]" % estado
        self.escrever(rel, "\n".join(linhas))

    def assumir(self, ident, frente=None):
        """Diz nesta pasta em que plano e frente a pessoa trabalha: com mais de um plano aberto, a trava de commit
        do kit pede isso."""
        codigo, saida = self.rodar("sh", "spec/_fontes/frentes.sh", "frente", ident,
                                   *([] if frente is None else [str(frente)]))
        assert codigo == 0, saida[-600:]

    def entregar(self, tarefa, assistente="claude", agente="mecanico", pedido="", titulo="a tarefa"):
        """A tarefa entregue a um agente, como o assistente faz: roda os ganchos que o projeto tem para isso.
        `titulo` é o `description` do pedido. Devolve [(código, o que o gancho imprimiu)]; no OpenCode, código 1 é o
        plugin que lançou erro."""
        pedido = pedido or "Tarefa: %s\ncontexto: src/%s.py\nescreve: src/%s.py\nverifica: true" % ((tarefa,) * 3)
        if assistente == "claude":
            return self._ganchos_do_claude("PreToolUse", "Agent", {
                "tool_name": "Agent", "tool_input": {"subagent_type": agente, "description": titulo, "prompt": pedido}})
        return self._plugins_do_opencode("task", {"subagent_type": agente, "description": titulo, "prompt": pedido})

    def fim_da_resposta(self, assistente="claude"):
        """O assistente terminou de responder: os ganchos do projeto para esse momento, com o retorno do entregar()."""
        if assistente == "claude":
            return self._ganchos_do_claude("Stop", "", {"stop_hook_active": False})
        return self._plugins_do_opencode("session.idle", {"sessionID": "s1"})

    def _ganchos_do_claude(self, evento, ferramenta, dados):
        dados = dict(dados, hook_event_name=evento, session_id="s1", cwd=self.pasta, transcript_path="")
        saidas = []
        for grupo in json.loads(self.ler(".claude/settings.json")).get("hooks", {}).get(evento, []):
            if grupo.get("matcher") and not re.fullmatch(grupo["matcher"], ferramenta):
                continue
            for gancho in grupo["hooks"]:
                saidas.append(self.rodar("sh", "-c", gancho["command"], entrada=json.dumps(dados),
                                         mais={"CLAUDE_PROJECT_DIR": self.pasta}))
        return saidas

    def _plugins_do_opencode(self, momento, dados):
        codigo, saida = self.rodar("node", "--input-type=module", "-e", PLUGINS, self.pasta, momento, json.dumps(dados))
        assert codigo == 0, saida[-600:]
        return [tuple(x) for x in json.loads(saida.rstrip("\n").split("\n")[-1])]

    def painel(self, *args, **mais):
        """`prumo painel` nesta pasta: (código, tela)."""
        return self.rodar(sys.executable, os.path.join(self.maquina.kit, "painel.py"), *args, **mais)

    def trabalhar(self, ident, tarefa, enviar=False, frente=None):
        """Uma tarefa como o roteiro manda: o código, o commit ligado à tarefa e a marca no plano."""
        self.assumir(ident, frente)
        self.escrever("src/%s.py" % tarefa, "x = %r\n" % tarefa)
        if self.lugar == "junto":
            self.marcar(ident, tarefa)
            self.git("add", "-A", "src", "docs")
            saida = self.rodar("git", "commit", "-q", "-m", "feat(loja): %s, faz a parte dela\n\nPlano: docs/plans/%s.md\n"
                               "Spec-OK: bancada do painel, sem spec de verdade" % (tarefa, ident))
        else:
            self.git("add", "-A", "src")
            saida = self.rodar("git", "commit", "-q", "-m", "feat(loja): faz a parte dela",
                               mais={"PRUMO_TAREFA": tarefa, "SPEC_OK": "bancada do painel, sem spec de verdade"})
            self.marcar(ident, tarefa)
            self.guardar("")
        assert saida[0] == 0, saida[1][-600:]
        if enviar:
            self.enviar()
        return self.git("rev-parse", "HEAD")

    def plantar_chaves(self):
        """Uma chave falsa em cada lugar da configuração onde alguém já pôs uma. Devolve {onde: chave}."""
        achadas = {}

        def nova(onde, prefixo=""):
            achadas[onde] = chave()
            return prefixo + achadas[onde]

        def mudar(rel, muda):
            try:
                dados = json.loads(self.ler(rel))
            except (OSError, ValueError):
                dados = {}
            muda(dados)
            self.escrever(rel, json.dumps(dados, indent=2) + "\n")

        def mcp(d):
            d.setdefault("mcpServers", {}).update({
                "com-env": {"command": "npx", "args": ["-y", "x"], "env": {"X_API_KEY": nova("env do MCP")}},
                "com-argumento": {"command": "npx", "args": ["--api-key", nova("argumento do MCP")]},
                "com-cabecalho": {"type": "http", "url": "https://mcp.exemplo.test/v1",
                                  "headers": {"Authorization": nova("cabeçalho do MCP", "Bearer ")}},
                "com-endereco": {"type": "http", "url": "https://" + nova("senha no endereço", "fulano:")
                                 + "@mcp.exemplo.test/" + nova("caminho do endereço") + "?chave=" + nova("consulta do endereço")}})

        def opencode(d):
            d.setdefault("provider", {})["exemplo"] = {"options": {"apiKey": nova("apiKey do OpenCode")}}
            d.setdefault("mcp", {})["local"] = {"type": "local", "command": ["npx", "--token", nova("comando no OpenCode")]}

        def permissao(onde):
            return lambda d: d.setdefault("permissions", {}).setdefault("allow", []).append(
                "Bash(curl -H 'Authorization: %s')" % nova(onde))

        def gancho(d):
            permissao("permissão do projeto")(d)
            d.setdefault("hooks", {}).setdefault("Stop", []).append({"hooks": [
                {"type": "command", "command": "AVISO=%s sh scripts/avisar.sh" % nova("comando de gancho")}]})

        mudar(".mcp.json", mcp)
        mudar("opencode.json", opencode)
        mudar(".claude/settings.json", gancho)
        mudar(".claude/settings.local.json", permissao("permissão da máquina"))
        return achadas


class Maquina:
    """Uma casa e um git próprios, numa pasta temporária que some no fim."""

    def __init__(self, nome="Ana", kit=KIT):
        self.nome, self.kit, self._pasta = nome, kit, None

    def __enter__(self):
        self._pasta = os.path.realpath(tempfile.mkdtemp(prefix="painel-"))
        self.raiz = self._pasta
        self.env = self._ambiente(self.nome)
        return self

    def __exit__(self, *_):
        shutil.rmtree(self._pasta, ignore_errors=True)

    def _ambiente(self, nome):
        casa = os.path.join(self.raiz, "casa-" + nome.lower())
        caixa, config = os.path.join(casa, "bin"), os.path.join(casa, "gitconfig")
        os.makedirs(caixa, exist_ok=True)
        with open(config, "w", encoding="utf-8") as f:
            f.write("[user]\n\tname = %s\n\temail = %s@exemplo.test\n[init]\n\tdefaultBranch = main\n" % (nome, nome.lower()))
        falso = os.path.join(caixa, "opencode")
        with open(falso, "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\n[ "$1" = --version ] && echo 1.19.5\nexit 0\n')
        os.chmod(falso, 0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith(SUJAS)}
        env.update(HOME=casa, GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                   PATH=caixa + os.pathsep + env["PATH"])
        return env

    def outra(self, nome):
        """Outra pessoa, noutra casa, que divide com esta só os servidores."""
        m = Maquina(nome, self.kit)
        m._pasta, m.raiz = None, self.raiz
        m.env = m._ambiente(nome)
        return m

    def rodar(self, pasta, *args, mais=None, prazo=120, entrada=""):
        r = subprocess.run(args, cwd=pasta, env=dict(self.env, **(mais or {})), input=entrada.encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=prazo)
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def no_terminal(self, pasta, *args, resposta="", mais=None, prazo=60):
        """O comando num terminal de verdade; `resposta` vai quando ele pergunta com [s/N]. (código, tela)."""
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(pasta)
            os.execve(args[0], list(args), dict(self.env, **dict({"TERM": "xterm-256color"}, **(mais or {}))))
        tela, respondeu, fim = b"", not resposta, time.time() + prazo
        while time.time() < fim:
            if not select.select([fd], [], [], 0.2)[0]:
                continue
            try:
                pedaco = os.read(fd, 65536)
            except OSError:  # no Linux, o fim do outro lado chega como erro de leitura
                break
            if not pedaco:
                break
            tela += pedaco
            if not respondeu and b"[s/N]" in tela:
                os.write(fd, resposta.encode() + b"\n")
                respondeu = True
        else:
            os.kill(pid, 9)
        _, status = os.waitpid(pid, 0)
        os.close(fd)
        return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), tela.decode("utf-8", "replace")

    def projeto(self, nome, lugar="junto", remoto=True, assistentes="claude,opencode", trava="sim", destinos=(),
                git=True, kit=True):
        """Um projeto novo com um commit de código, o servidor dele e o kit instalado. `destinos` muda o lugar de
        uma parte só ("agente=maquina"). Com `kit=False`, o projeto fica como era antes do prumo; com `git=False`,
        é só a pasta."""
        pasta = os.path.join(self.raiz, "%s-%s" % (nome, self.nome.lower()))
        os.makedirs(pasta)
        servidor = os.path.join(self.raiz, nome + ".git")
        p = Projeto(self, pasta, lugar, servidor if remoto and git else "")
        p.escrever("app.py", "x = 1\n")
        if not git:
            return p
        for args in (("init", "-q"), ("add", "app.py"), ("commit", "-q", "-m", "chore: código inicial")):
            p.git(*args)
        if remoto:
            p.git("init", "-q", "--bare", servidor)
            p.git("remote", "add", "origin", servidor)
            p.git("push", "-q", "-u", "origin", "HEAD:main")
        if not kit:
            return p
        codigo, saida = p.rodar(sys.executable, os.path.join(self.kit, "instalar.py"), "--projeto", pasta, "--runtimes",
                                assistentes, "--ambiente", lugar, "--trava", trava, "--sem-perguntas",
                                *[x for d in destinos for x in ("--destino", d)])
        assert codigo == 0, "instalar saiu %d: %s" % (codigo, saida[-800:])
        p.git("add", "-A")
        p.rodar("git", "commit", "-q", "-m", "chore: ambiente de IA", mais={"SPEC_OK": "bancada do painel, instalação"})
        if remoto:
            p.git("push", "-q", "origin", "HEAD:main")
        return p

    def clonar(self, outro, nome="copia"):
        """A mesma obra nesta máquina: o clone do código e, com o ambiente à parte, o ambiente da equipe."""
        pasta = os.path.join(self.raiz, "%s-%s" % (nome, self.nome.lower()))
        self.rodar(self.raiz, "git", "clone", "-q", outro.servidor, pasta)
        p = Projeto(self, pasta, outro.lugar, outro.servidor)
        if outro.lugar == "aparte":
            p.servidor_do_ambiente = outro.servidor_do_ambiente
            codigo, saida = p.ambiente("clonar", outro.servidor_do_ambiente)
            assert codigo == 0, saida[-600:]
        p.git("config", "core.hooksPath", "spec/_fontes/hooks")
        return p


PLANO = "281226-catalogo"
EQUIPE = "281227-equipe"
PERGUNTA = "A foto do catálogo vem em que tamanho?"
# As situações da tabela "Os cenários" do desenho (docs/plans/251226-2-o-painel-no-readme.md).
CENARIOS = ("junto", "spec", "maquina", "aparte", "aparte-sem-servidor", "misto", "equipe", "equipe-aparte",
            "sem-servidor", "outra-pasta", "so-claude", "so-opencode", "sem-plano", "sem-prumo", "sem-git", "kit")
_OPCOES = {
    "sem-servidor": {"remoto": False}, "so-claude": {"assistentes": "claude"}, "so-opencode": {"assistentes": "opencode"},
    "outra-pasta": {"lugar": "maquina"}, "misto": {"destinos": ("agente=maquina", "instrucoes=maquina")},
    "aparte-sem-servidor": {"lugar": "aparte"}, "equipe": {}, "equipe-aparte": {"lugar": "aparte"}, "sem-plano": {},
    "sem-prumo": {"kit": False}, "sem-git": {"git": False},
}


def montar(m, cenario):
    """O projeto de um cenário, na máquina `m`. Onde há plano, a T-001 está pronta, com o commit dela, e enviada
    quando há servidor. Na equipe, a Ana está na frente 1; o Beto clonou, terminou a T-003 da frente 2, fez a
    PERGUNTA à Ana e enviou."""
    assert cenario in CENARIOS, cenario
    if cenario == "kit":
        pasta = os.path.join(m.raiz, "kit")
        codigo, saida = m.rodar(m.raiz, "git", "clone", "-q", KIT, pasta)  # o pacote montado não é um repositório
        assert codigo == 0, saida[-400:]
        return Projeto(m, pasta, "junto", KIT)
    p = m.projeto("loja", **_OPCOES.get(cenario, {"lugar": cenario}))
    if cenario in ("sem-plano", "sem-prumo", "sem-git"):
        return p
    if cenario in ("aparte", "equipe-aparte"):
        p.ligar_servidor_do_ambiente()
    if cenario.startswith("equipe"):
        p.plano(EQUIPE, titulo="Catálogo da equipe", devs=2, tarefas=5, nomes=("Ana", "Beto"))
        p.integracao()
        p.trabalhar(EQUIPE, "T-001", enviar=True, frente=0)  # a fundação, antes de as frentes se dividirem
        p.assumir(EQUIPE, 1)
        beto = m.outra("Beto").clonar(p)
        beto.trabalhar(EQUIPE, "T-003", frente=2)
        beto.comunicar(EQUIPE + ".1", PERGUNTA)
        beto.enviar()
        return p
    p.plano(PLANO, titulo="Catálogo de fotos", tarefas=3)
    p.trabalhar(PLANO, "T-001", enviar=bool(p.servidor))
    if cenario == "outra-pasta":
        p.git("worktree", "add", "-q", "-b", "outra", p.pasta + "-outra")
        return Projeto(m, p.pasta + "-outra", "maquina", p.servidor)
    return p
