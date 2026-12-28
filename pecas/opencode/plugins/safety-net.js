// safety-net.js - Trava de comando destrutivo, de leitura e escrita de arquivo intocavel, do
// pleno sem decisao nomeada, da escrita em arquivo de outra frente e da aprovacao de plano vermelho
// no opencode.
//
// Por que existe: ate 11/08/2026 o safety-net rodava so no Claude Code. O opencode
// executava bash sem rede nenhuma, e a mesma tarefa era barrada num runtime e passava
// no outro. Guarda que depende de qual programa voce abriu nao e guarda.
//
// Por que nao reimplementa as regras aqui: elas ja existem na guarda, que o .claude/hooks/safety-net.sh
// chama. Duas copias das mesmas regras divergem, e a copia
// desatualizada e sempre a que esta rodando quando alguem precisa dela. Este arquivo
// so entrega a chamada ao script e obedece o exit code:
//   exit 0 = deixar passar
//   exit 2 = bloquear (lanca, e o opencode aborta a tool call)
//   qualquer outra coisa (script que nao roda, outro codigo, saida JSON quebrada) = bloquear
// tambem, como o onFailure "block" do Claude Code: trava que libera quando falha parece cobertura.
//
// O task segue o mesmo caminho ate .claude/hooks/trava-pleno.py, que desvia ao mecanico o pleno
// sem a linha `Decidir:` no prompt (na mesma linha ou em lista logo abaixo). O desvio volta
// como o updatedInput do Claude Code, no stdout, e aqui vira os args da chamada.
//
// Depois do safety-net, edit, write e apply_patch passam pela trava-frente
// (.claude/hooks/trava-frente.py), com o tool_input cru (filePath, patchText): ela sai 0 ou 2,
// como o safety-net, e o resto barra. Bash nao passa por ela; a barreira do commit e o pre-commit.
//
// Por ultimo, toda ferramenta de escrita passa pela trava-aprovacao (.claude/hooks/trava-aprovacao.py),
// o apply_patch inclusive: ela monta o arquivo que o patch deixa e decide como no edit, e nega o plano
// que vai a `status: aprovado` com FALHA no validador.
//
// O que a guarda diz de um comando, sem roda-lo, e o que as outras travas testam:
//   python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"
//   python3 .claude/hooks/trava-pleno.test.py
//   python3 .claude/hooks/trava-aprovacao.test.py

import { spawn } from "node:child_process"
import { existsSync } from "node:fs"
import { basename, join, resolve, posix } from "node:path"

const EXIT_BLOQUEIA = 2

// Ferramentas nativas de arquivo do opencode e o nome que o hook conhece. O opencode
// nao obedece ao permissions.deny do Claude Code, onde mora a lista de arquivo
// intocavel (Read para quem le, Edit e Write para quem escreve); o script confere o
// caminho contra ela. Ate 13/11/2026 so a leitura vinha, e o opencode editava .env,
// vendor e database/seeders sem trava. Os argumentos vao crus (filePath, path, pattern,
// patchText): quem sabe onde esta o caminho e o script.
const ARQUIVO = {
  read: "Read", grep: "Grep", glob: "Glob", list: "LS",
  edit: "Edit", write: "Write", apply_patch: "Edit",
}

// As que escrevem arquivo: a trava-frente barra a escrita em arquivo de outra frente. O nome
// vai cru (edit, write, apply_patch), como o tool_input.
const ESCRITA = new Set(["edit", "write", "apply_patch"])

// As que a trava-aprovacao confere. Edit e write montam o conteudo novo dos args; o apply_patch monta o
// arquivo que o patch deixa. Os tres decidem como no edit.
const APROVACAO = new Set(["edit", "write", "apply_patch"])

function rodarHook(programa, script, payload) {
  return new Promise((resolve) => {
    const proc = spawn(programa, [script], { stdio: ["pipe", "pipe", "pipe"] })
    let stderr = ""
    let stdout = ""

    proc.stderr.on("data", (chunk) => { stderr += chunk })
    proc.stdout.on("data", (chunk) => { stdout += chunk })
    // Falha ao invocar (programa ou script ausente, sem permissao) volta sem codigo, e quem chama
    // barra com o motivo. O stdin ignora o EPIPE de quem morreu antes de ler.
    proc.on("error", (erro) => resolve({ codigo: null, stderr: `nao consegui rodar ${programa} ${script}: ${erro.message}`, stdout: "" }))
    proc.on("close", (codigo) => resolve({ codigo, stderr, stdout }))

    proc.stdin.on("error", () => {})
    proc.stdin.write(JSON.stringify(payload))
    proc.stdin.end()
  })
}

// Os arquivos de configuração que a pessoa aprova na gravação: servidor MCP, nos dois assistentes (o servidor roda um
// programa na máquina a cada sessão, e o OpenCode o liga sem perguntar), e os dois settings do Claude Code (o allow e o
// deny deles valem em toda sessão). Comparados pelo fim do caminho: o settings.json de outra pasta não é este. A pergunta
// entra aqui, depois da soma das configurações, e não no opencode.json do projeto: lá, a chave em objeto troca o "ask"
// ou o "deny" em texto da pessoa.
const PEDEM_SIM = [".mcp.json", "opencode.json", "opencode.jsonc", ".claude/settings.json", ".claude/settings.local.json"]
const casa = (padrao, nome) => new RegExp("^" + padrao.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".") + "$", "s").test(nome)
const emObjeto = (regra) => (typeof regra === "string" ? { "*": regra } : { ...regra })

// As regras que valem para gravar, na ordem em que o OpenCode as lê: a última que casa com o caminho decide.
const paraGravar = (permissao) => Object.entries(emObjeto(permissao))
  .filter(([nome]) => casa(nome, "edit")).flatMap(([, regra]) => Object.entries(emObjeto(regra)))
const decidido = (permissao, arquivo) => paraGravar(permissao).filter(([padrao]) => casa(padrao, arquivo)).pop()?.[1]
// As do kit entram logo depois da geral da pessoa: a dela por caminho vem depois, e vence. A regra repetida fica no
// último lugar em que aparece, que é o que decide.
const comRegras = (permissao, regras) => {
  const dela = paraGravar(permissao)
  const i = dela.findLastIndex(([padrao]) => /^\*+$/.test(padrao)) + 1
  const edit = new Map()
  for (const [padrao, acao] of [...dela.slice(0, i), ...Object.entries(regras), ...dela.slice(i)]) {
    edit.delete(padrao)
    edit.set(padrao, acao)
  }
  return { ...emObjeto(permissao), edit: Object.fromEntries(edit) }
}

// Soma a pergunta à configuração, sem trocar regra da pessoa. O plan e o explore do OpenCode nascem sem gravar nada, e
// seguem assim: a pergunta de cima abriria exceção neles.
const perguntarNaConfiguracao = (config) => {
  const pergunta = {}, nega = {}
  for (const arquivo of PEDEM_SIM) {
    const decisao = decidido(config.permission, arquivo)
    if (decisao === "ask" || decisao === "deny") continue
    pergunta["*" + arquivo] = "ask"
    if (decisao === undefined) nega["*" + arquivo] = "deny"
  }
  if (Object.keys(pergunta).length) config.permission = comRegras(config.permission, pergunta)
  for (const nome of ["plan", "explore"]) {
    const dele = config.agent?.[nome]
    const faltam = Object.entries(nega).filter(([padrao]) => decidido(dele?.permission, padrao.slice(1)) === undefined)
    if (faltam.length) config.agent = { ...config.agent, [nome]: { ...dele, permission: comRegras(dele?.permission, Object.fromEntries(faltam)) } }
  }
}

// O nome da lista que o caminho termina, ou undefined. Compara o fim do caminho, com a barra antes: ".claude/settings.json"
// casa "/x/.claude/settings.json", e "settings.json" de outra pasta não casa.
const naLista = (caminho) => PEDEM_SIM.find((nome) => caminho === nome || caminho.endsWith("/" + nome))
// A pergunta do OpenCode casa o nome como veio e, no apply_patch que move, só a origem. O que escaparia dela é barrado:
// o destino do "Move to" e o nome com outra maiúscula, que no macOS é o mesmo arquivo.
const gravacaoSemPergunta = (args) => {
  const alvo = (caminho) => posix.normalize(String(caminho ?? "").trim().replaceAll("\\", "/")).replace(/\/+$/, "")
  const doPatch = (cabecalho) => String(args?.patchText ?? "").split(/\r?\n/)
    .filter((linha) => linha.startsWith(cabecalho)).map((linha) => alvo(linha.slice(cabecalho.length)))
  const gravados = [alvo(args?.filePath), ...doPatch("*** Add File:"), ...doPatch("*** Update File:")]
  const achados = (caminhos) => caminhos.map((c) => naLista(c.toLowerCase())).find(Boolean)
  return achados(doPatch("*** Move to:")) ?? achados(gravados.filter((c) => !naLista(c)))
}

export const SafetyNet = async ({ directory }) => {
  const script = join(directory, ".claude", "hooks", "safety-net.sh")
  const trava = join(directory, ".claude", "hooks", "trava-pleno.py")

  const passarPelaTravaPrincipal = async (input, output) => {
    let payload
    let hook = ["bash", script]
    // A pasta em que o comando roda: a da sessao, ou o workdir do bash (relativo, a partir dela).
    let pasta = directory
    if (input.tool === "bash") {
      const comando = output.args?.command
      if (!comando) return
      payload = { tool_name: "Bash", tool_input: { command: comando } }
      if (output.args.workdir) pasta = resolve(directory, output.args.workdir)
    } else if (ARQUIVO[input.tool]) {
      payload = { tool_name: ARQUIVO[input.tool], tool_input: output.args ?? {} }
    } else if (input.tool === "task") {
      payload = { tool_name: "Agent", tool_input: output.args ?? {} }
      hook = ["python3", trava]
    } else {
      return
    }

    // Sem o script, a trava nao existe e a chamada fica barrada, como com qualquer outra falha dela.
    // A mensagem chega ao modelo e diz o comando que a reinstala, o mesmo da mensagem do Claude Code.
    if (!existsSync(hook[1])) {
      const nome = basename(hook[1], hook[0] === "bash" ? ".sh" : ".py")
      throw new Error(`prumo: a trava ${nome} nao esta instalada em .claude/hooks/${basename(hook[1])}. `
        + "Para usar a trava neste projeto, rode npx @bsdesenv/prumo instalar.")
    }

    // Mesmo formato que o hook PreToolUse do Claude Code entrega, para os dois
    // runtimes exercitarem exatamente o mesmo caminho de codigo. O cwd e a pasta
    // do comando, como no Claude Code; o hook resolve caminho relativo contra ela.
    const { codigo, stderr, stdout } = await rodarHook(...hook, { ...payload, cwd: pasta })

    if (codigo === EXIT_BLOQUEIA) {
      throw new Error(stderr.trim() || `safety-net: bloqueado: ${input.tool}`)
    }
    if (codigo !== 0) {
      throw new Error(`safety-net: a trava falhou (${codigo === null ? "não rodou" : `saída ${codigo}`}) e a `
        + `chamada fica barrada; levar a correção ao prumo. ${stderr.trim()}`)
    }

    // Texto solto no stdout nao e decisao; JSON quebrado e trava que falhou.
    if (!stdout.trim().startsWith("{")) return
    let novo
    try {
      novo = JSON.parse(stdout).hookSpecificOutput?.updatedInput
    } catch {
      throw new Error(`safety-net: a trava devolveu JSON quebrado e a chamada fica barrada: ${stdout.trim().slice(0, 200)}`)
    }
    if (novo && typeof novo === "object") {
      for (const campo of Object.keys(output.args)) if (!(campo in novo)) delete output.args[campo]
      Object.assign(output.args, novo)
    }
  }

  // Rodam depois da principal, com os args que a ferramenta vai usar. Saem 0 ou 2 (o resto barra), e
  // a saida 2 vira o erro com a mensagem da trava. Ausente ou que falha barra, como as outras pontes.
  const passarPelaTravaDeEscrita = async (nome, ferramentas, input, output) => {
    if (!ferramentas.has(input.tool)) return

    const arquivo = join(directory, ".claude", "hooks", `${nome}.py`)
    if (!existsSync(arquivo)) {
      throw new Error(`prumo: a trava ${nome} nao esta instalada em .claude/hooks/${nome}.py. `
        + "Para usar a trava neste projeto, rode npx @bsdesenv/prumo instalar.")
    }

    const { codigo, stderr } = await rodarHook("python3", arquivo, { tool_name: input.tool, tool_input: output.args ?? {}, cwd: directory })

    if (codigo === EXIT_BLOQUEIA) {
      throw new Error(stderr.trim() || `${nome}: bloqueado: ${input.tool}`)
    }
    if (codigo !== 0) {
      throw new Error(`${nome}: a trava falhou (${codigo === null ? "não rodou" : `saída ${codigo}`}) e a `
        + `chamada fica barrada; rodar o harness dela e levar a correção ao prumo. ${stderr.trim()}`)
    }
  }

  return {
    config: async (config) => perguntarNaConfiguracao(config),
    "tool.execute.before": async (input, output) => {
      await passarPelaTravaPrincipal(input, output)
      const escapou = ESCRITA.has(input.tool) && gravacaoSemPergunta(output.args)
      if (escapou) {
        throw new Error(`safety-net: gravação bloqueada\nMotivo: o ${escapou} é configuração que a pessoa aprova, e por este caminho ela não é perguntada\nGrave com o edit ou o write, no nome certo: a pergunta aparece.`)
      }
      await passarPelaTravaDeEscrita("trava-frente", ESCRITA, input, output)
      await passarPelaTravaDeEscrita("trava-aprovacao", APROVACAO, input, output)
    },
  }
}
