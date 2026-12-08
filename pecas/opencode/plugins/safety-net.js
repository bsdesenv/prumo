// safety-net.js - Trava de comando destrutivo, de leitura e escrita de arquivo intocavel e do
// pleno sem decisao nomeada no opencode.
//
// Por que existe: ate 11/08/2026 o safety-net rodava so no Claude Code. O opencode
// executava bash sem rede nenhuma, e a mesma tarefa era barrada num runtime e passava
// no outro. Guarda que depende de qual programa voce abriu nao e guarda.
//
// Por que nao reimplementa as regras aqui: elas ja existem em .claude/hooks/safety-net.sh,
// com as fixtures de regressao. Duas copias das mesmas regras divergem, e a copia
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
// Testar as regras e no harness do script, nao aqui:
//   sh .claude/hooks/safety-net.test.sh
//   python3 .claude/hooks/trava-pleno.test.py

import { spawn } from "node:child_process"
import { existsSync } from "node:fs"
import { basename, join } from "node:path"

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

export const SafetyNet = async ({ directory }) => {
  const script = join(directory, ".claude", "hooks", "safety-net.sh")
  const trava = join(directory, ".claude", "hooks", "trava-pleno.py")

  return {
    "tool.execute.before": async (input, output) => {
      let payload
      let hook = ["bash", script]
      if (input.tool === "bash") {
        const comando = output.args?.command
        if (!comando) return
        payload = { tool_name: "Bash", tool_input: { command: comando } }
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
      // runtimes exercitarem exatamente o mesmo caminho de codigo. O cwd resolve
      // caminho relativo contra a raiz do projeto.
      const { codigo, stderr, stdout } = await rodarHook(...hook, { ...payload, cwd: directory })

      if (codigo === EXIT_BLOQUEIA) {
        throw new Error(stderr.trim() || `safety-net: bloqueado: ${input.tool}`)
      }
      if (codigo !== 0) {
        throw new Error(`safety-net: a trava falhou (${codigo === null ? "nao rodou" : `saida ${codigo}`}) e a `
          + `chamada fica barrada; rodar o harness dela e levar a correcao ao prumo. ${stderr.trim()}`)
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
    },
  }
}
