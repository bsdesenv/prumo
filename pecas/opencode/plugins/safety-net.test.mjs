// safety-net.test.mjs - Regressao do plugin do opencode.
//
// Rodar da raiz do projeto:
//   node .opencode/plugins/safety-net.test.mjs
//
// Le as MESMAS fixtures do harness do Claude Code
// (.claude/hooks/safety-net.fixtures.txt): um conjunto de casos, dois runtimes.
// Regra nova entra num arquivo so e os dois testes passam a cobri-la.
//
// Este teste prova a ponte (o plugin chama o script e obedece o exit code).
// A cobertura das regras em si e do harness de shell, que roda o script direto.

import { execFileSync } from "node:child_process"
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { basename, dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

// Dentro de um hook do git (pre-commit), GIT_DIR e GIT_INDEX_FILE apontam para o repositorio de
// fora: sem soltar, o git init e o git add do repositorio descartavel abaixo agiriam nele, e o
// git ls-files do hook listaria o repositorio errado.
try {
  for (const v of execFileSync("git", ["rev-parse", "--local-env-vars"], { encoding: "utf8" }).split("\n")) {
    if (v) delete process.env[v]
  }
} catch {
  // Sem git, o repositorio descartavel abaixo falha com a mensagem certa.
}

// O log do hook vai para um arquivo descartavel, como no harness de shell: o teste nao suja o log
// real de bloqueios (nem cria um no kit).
const LOG = mkdtempSync(join(tmpdir(), "safety-net-log."))
process.env.SAFETY_NET_LOG = join(LOG, "safety-net.log")
process.on("exit", () => rmSync(LOG, { recursive: true, force: true }))

const AQUI = dirname(fileURLToPath(import.meta.url))
// No projeto o harness mora em .opencode/plugins; no kit, em pecas/opencode/plugins, uma pasta abaixo.
const ACIMA = resolve(AQUI, "..", "..")
const RAIZ = basename(ACIMA) === "pecas" && existsSync(join(ACIMA, "..", "maquina.json")) ? resolve(ACIMA, "..") : ACIMA

// O plugin acha os hooks em <directory>/.claude/hooks. No kit eles moram em pecas/claude/hooks: ai o
// harness liga .claude/hooks a pecas/claude/hooks enquanto roda (o .claude/ do kit e ignorado no git) e
// desfaz ao sair. A raiz continua a mesma, e o que e "dentro do projeto" tambem.
const HOOKS = join(RAIZ, ".claude", "hooks")
if (!existsSync(HOOKS) && existsSync(join(RAIZ, "pecas", "claude", "hooks", "safety-net.sh"))) {
  const criouPasta = !existsSync(join(RAIZ, ".claude"))
  rmSync(HOOKS, { force: true }) // link quebrado de rodada interrompida
  mkdirSync(join(RAIZ, ".claude"), { recursive: true })
  symlinkSync(join(RAIZ, "pecas", "claude", "hooks"), HOOKS)
  process.on("exit", () => {
    rmSync(HOOKS, { force: true })
    if (criouPasta) rmSync(join(RAIZ, ".claude"), { recursive: true, force: true })
  })
}

const { SafetyNet } = await import(join(AQUI, "safety-net.js"))
const hooks = await SafetyNet({ directory: RAIZ })

const linhas = readFileSync(join(HOOKS, "safety-net.fixtures.txt"), "utf8")
  .split("\n")
  .filter((l) => l.trim() && !l.startsWith("#"))

let passou = 0
let falhou = 0
const falhas = []

// A mesma arvore descartavel do harness de shell: {ARVORE} tem um .env e um composer.lock.
const ARVORE = mkdtempSync(join(RAIZ, ".safety-net-arvore."))
writeFileSync(join(ARVORE, ".env"), "X=1\n")
mkdirSync(join(ARVORE, "sub"))
writeFileSync(join(ARVORE, "sub", "composer.lock"), "")
process.on("exit", () => rmSync(ARVORE, { recursive: true, force: true }))

// O mesmo repositorio descartavel do harness de shell: {REPO} tem composer.lock,
// package-lock.json e sub/package-lock.json rastreados, src/app.js e README.md e, fora do
// indice, um pnpm-lock.yaml solto e um .env que o .gitignore dele cobre. O commit existe para
// o HEAD resolver como revisao.
const REPO = mkdtempSync(join(RAIZ, ".safety-net-repo."))
process.on("exit", () => rmSync(REPO, { recursive: true, force: true }))
try {
  const git = (...args) => execFileSync("git", ["-C", REPO, ...args], { stdio: "ignore" })
  const rastreados = ["composer.lock", "package-lock.json", "sub/package-lock.json", "src/app.js", "README.md"]
  mkdirSync(join(REPO, "sub"))
  mkdirSync(join(REPO, "src"))
  writeFileSync(join(REPO, ".gitignore"), ".env\n")
  for (const f of rastreados) writeFileSync(join(REPO, f), "X\n")
  git("init", "-q")
  git("add", ".gitignore", ...rastreados)
  git("-c", "user.name=safety-net", "-c", "user.email=safety-net@localhost",
    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "fixture")
} catch (erro) {
  console.error(`nao consegui montar o repositorio descartavel em ${REPO} (git instalado?): ${erro.message}`)
  process.exit(1)
}
writeFileSync(join(REPO, "pnpm-lock.yaml"), "X\n")
writeFileSync(join(REPO, ".env"), "X=1\n")

// "<ferramenta>:<caminho>", sem espaco, e chamada de ferramenta nativa de leitura, com os
// argumentos no formato do opencode. O resto e bash. {RAIZ} vira a raiz, {ARVORE} a arvore
// descartavel e {REPO} o repositorio descartavel.
function chamada(linha) {
  const comando = linha.replaceAll("{RAIZ}", RAIZ).replaceAll("{ARVORE}", ARVORE).replaceAll("{REPO}", REPO)
  const m = comando.match(/^(read|grep|glob|list|edit|write|apply_patch):(\S+)$/)
  if (!m) return [{ tool: "bash" }, { args: { command: comando } }]
  const caminho = m[2]
  // apply_patch:<de>><para> edita <de> e o renomeia para <para>.
  const [de, para] = caminho.split(">")
  const patchText = `*** Begin Patch\n*** Update File: ${de}${para ? `\n*** Move to: ${para}` : ""}\n@@\n-x\n+y\n*** End Patch`
  const args = {
    read: { filePath: caminho },
    grep: { pattern: "x", path: caminho },
    glob: /[*?]/.test(caminho) ? { pattern: caminho } : { pattern: "*", path: caminho },
    list: { path: caminho },
    edit: { filePath: caminho, oldString: "x", newString: "y" },
    write: { filePath: caminho, content: "x" },
    apply_patch: { patchText },
  }[m[1]]
  return [{ tool: m[1] }, { args }]
}

async function conferir(esperado, args, rotulo) {
  let bloqueou = false
  try {
    await hooks["tool.execute.before"](...args)
  } catch {
    bloqueou = true
  }

  const real = bloqueou ? "BLOQUEIA" : "PASSA"
  if (real === esperado) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado ${esperado}, veio ${real}: ${rotulo}`)
  }
}

for (const linha of linhas) {
  const corte = linha.indexOf(" ")
  const comando = linha.slice(corte + 1)
  await conferir(linha.slice(0, corte), chamada(comando), comando)
}

// A ponte do task ate o trava-pleno.py, nos dois caminhos: o desvio troca os args, e o resto passa
// intocado. Os casos da regra sao do harness dele.
for (const [agente, prompt, depois] of [
  ["pleno", "Editar src/a.ts conforme o template de src/b.ts.", "mecanico"],
  ["pleno", "Decidir: a janela do limite e onde guardar o contador.\nEditar src/a.ts.", "pleno"],
  ["mecanico", "Editar src/a.ts conforme o template de src/b.ts.", "mecanico"],
]) {
  const args = { description: "x", prompt, subagent_type: agente }
  await conferir("PASSA", [{ tool: "task" }, { args }], `task ${agente}: ${prompt}`)
  const desviou = agente !== depois
  if (args.subagent_type === depois && args.description === "x" && args.prompt.endsWith(prompt)
    && args.prompt.includes("BLOQUEIO") === desviou) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado task em ${depois}, veio ${args.subagent_type}: ${prompt}`)
  }
}

// Trava que falha barra, nos dois caminhos (safety-net e trava-pleno): script que nao existe, saida
// diferente de 0 e 2, JSON quebrado e programa ausente lancam, com o motivo; saida 0 e texto solto
// passam. Os stubs moram em projetos descartaveis; o caso do python3 ausente no safety-net usa o
// projeto de verdade, com um PATH que tem so o que o script usa antes de barrar.
const FALSO = mkdtempSync(join(tmpdir(), "safety-net-falso."))
process.on("exit", () => rmSync(FALSO, { recursive: true, force: true }))
const PATH_ORIGINAL = process.env.PATH
const stub = (projeto, arquivo, texto) => {
  mkdirSync(join(FALSO, projeto, ".claude", "hooks"), { recursive: true })
  writeFileSync(join(FALSO, projeto, ".claude", "hooks", arquivo), texto)
}
stub("um", "safety-net.sh", "echo quebrado >&2; exit 1\n")
stub("um", "trava-pleno.py", "import sys; sys.exit(1)\n")
stub("json", "trava-pleno.py", "print('{x')\n")
stub("zero", "safety-net.sh", "exit 0\n")
stub("zero", "trava-pleno.py", "print('nada a desviar')\n")
mkdirSync(join(FALSO, "vazio"))
const SEM_PY = join(FALSO, "bin")
mkdirSync(SEM_PY)
for (const f of ["bash", "cat", "dirname", "wc", "tail", "mv", "date"]) {
  symlinkSync(execFileSync("sh", ["-c", `command -v ${f}`], { encoding: "utf8" }).trim(), join(SEM_PY, f))
}
const BASH = [{ tool: "bash" }, { args: { command: "ls" } }]
const TASK = () => [{ tool: "task" }, { args: { description: "x", prompt: "Decidir: a janela do limite.", subagent_type: "pleno" } }]

async function falhando(esperado, projeto, args, motivo, rotulo, path = PATH_ORIGINAL) {
  const h = await SafetyNet({ directory: projeto })
  let erro = null
  process.env.PATH = path
  try {
    await h["tool.execute.before"](...args)
  } catch (e) {
    erro = e
  } finally {
    process.env.PATH = PATH_ORIGINAL
  }
  const ok = esperado === "BLOQUEIA" ? erro !== null && erro.message.includes(motivo) : erro === null
  if (ok) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado ${esperado}${motivo ? ` com "${motivo}"` : ""}, veio ${erro ? erro.message : "PASSA"}: ${rotulo}`)
  }
}

// Sem o script a trava nao existe: a chamada fica barrada e a mensagem diz o comando que a reinstala.
const COMANDO = "npx @bsdesenv/prumo instalar"
await falhando("BLOQUEIA", join(FALSO, "vazio"), BASH, COMANDO, "safety-net.sh inexistente diz o comando")
await falhando("BLOQUEIA", join(FALSO, "vazio"), TASK(), COMANDO, "trava-pleno.py inexistente diz o comando")
await falhando("BLOQUEIA", join(FALSO, "vazio"), TASK(), "trava-pleno.py", "trava-pleno.py inexistente diz qual peca")
// Sem a lista legivel (o hook de verdade, sem o settings.json) o script sai 2 e a mensagem dele chega
// pelo plugin com o comando.
const SEMLISTA = join(FALSO, "semlista")
mkdirSync(join(SEMLISTA, ".claude", "hooks"), { recursive: true })
copyFileSync(join(HOOKS, "safety-net.sh"), join(SEMLISTA, ".claude", "hooks", "safety-net.sh"))
await falhando("BLOQUEIA", SEMLISTA, [{ tool: "read" }, { args: { filePath: join(SEMLISTA, ".env") } }], COMANDO, "hook sem o settings.json diz o comando")
await falhando("BLOQUEIA", join(FALSO, "um"), BASH, "saida 1", "safety-net.sh sai 1")
await falhando("BLOQUEIA", join(FALSO, "um"), [{ tool: "read" }, { args: { filePath: "a" } }], "quebrado", "read com o safety-net.sh saindo 1")
await falhando("BLOQUEIA", join(FALSO, "um"), TASK(), "saida 1", "trava-pleno.py sai 1")
await falhando("BLOQUEIA", join(FALSO, "json"), TASK(), "JSON quebrado", "trava-pleno.py devolve JSON quebrado")
await falhando("BLOQUEIA", join(FALSO, "zero"), TASK(), "nao rodou", "trava-pleno sem python3 no PATH", SEM_PY)
await falhando("BLOQUEIA", join(FALSO, "zero"), BASH, "nao rodou", "safety-net sem bash no PATH", join(FALSO, "vazio"))
await falhando("BLOQUEIA", RAIZ, BASH, "falta o python3", "safety-net de verdade sem python3 no PATH", SEM_PY)
await falhando("PASSA", join(FALSO, "zero"), BASH, "", "safety-net.sh sai 0")
await falhando("PASSA", join(FALSO, "zero"), TASK(), "", "trava-pleno.py sai 0 com texto solto")

console.log(`plugin opencode: ${passou} passaram, ${falhou} falharam`)
if (falhou) {
  console.log("\nFalhas:")
  console.log(falhas.join("\n"))
  process.exit(1)
}
