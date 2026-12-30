// aviso-painel.js - Com o painel do prumo ligado, pede que ele seja redesenhado: na tarefa entregue a um agente
// (a `task`) e no fim de cada resposta. Faz no OpenCode o que o aviso-painel.sh faz no Claude Code: solta a cópia
// de .git/prumo/painel/codigo, com o mesmo JSON na entrada, e volta sem esperar.
//
// Nunca lança, não imprime e não toca no pedido. Com o painel desligado, não abre processo nenhum: o `.git` se lê
// daqui mesmo. A cópia se solta pelo node:child_process, que vale no Bun do OpenCode e no node, separada do grupo
// (detached) e sem segurar a saída (unref).

import { spawn } from "node:child_process"
import { existsSync, readFileSync, statSync } from "node:fs"
import { dirname, join, resolve } from "node:path"

// A pasta do git que todas as pastas de trabalho dividem; "" fora de um repositório. Numa segunda pasta de
// trabalho, o .git é um arquivo que aponta a dela, e o commondir dela aponta a comum.
const comum = (pasta) => {
  for (let atual = pasta; ; atual = dirname(atual)) {
    const git = join(atual, ".git")
    if (existsSync(git)) {
      if (statSync(git).isDirectory()) return git
      const daqui = resolve(atual, readFileSync(git, "utf8").replace(/^gitdir:/, "").trim())
      const aponta = join(daqui, "commondir")
      return existsSync(aponta) ? resolve(daqui, readFileSync(aponta, "utf8").trim()) : daqui
    }
    if (dirname(atual) === atual) return ""
  }
}

const avisar = (pasta, recado) => {
  try {
    const git = comum(pasta)
    const codigo = git && join(git, "prumo", "painel", "codigo")
    if (!codigo || !existsSync(join(codigo, "__main__.py"))) return
    const copia = spawn("python3", ["-I", codigo, "assistente"], {
      cwd: pasta,
      detached: true,
      stdio: ["pipe", "ignore", "ignore"],
    })
    // sem ouvinte, o python3 que falta e a entrada que não se escreve derrubam o OpenCode
    copia.on("error", () => {})
    copia.stdin.on("error", () => {})
    copia.stdin.end(JSON.stringify(recado))
    copia.unref()
  } catch {
    // o painel é um extra: nada dele atrapalha o pedido
  }
}

export const AvisoPainel = async ({ directory }) => ({
  "tool.execute.before": async (input, output) => {
    if (input?.tool !== "task") return
    const { subagent_type, prompt, description } = output?.args ?? {}
    avisar(directory, {
      hook_event_name: "PreToolUse", tool_name: "Task", tool_input: { subagent_type, prompt, description },
    })
  },
  event: async ({ event }) => {
    if (event?.type === "session.idle") avisar(directory, { hook_event_name: "Stop" })
  },
})
