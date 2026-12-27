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
import { copyFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs"
import { availableParallelism, tmpdir } from "node:os"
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

// Pasta temporaria dos registros dos stubs (a trava-frente e o safety-net do projeto), apagada ao sair.
const LOG = mkdtempSync(join(tmpdir(), "safety-net-log."))
// O stub da trava-frente (abaixo) anota aqui cada chamada, com o JSON que recebeu.
const REGISTRO = join(LOG, "trava-frente.jsonl")
process.env.TRAVA_FRENTE_REGISTRO = REGISTRO
// O stub do safety-net do projeto do workdir (mais abaixo) anota aqui o JSON que recebeu, com o cwd.
const REGISTRO_WORKDIR = join(LOG, "workdir.jsonl")
process.env.WORKDIR_REGISTRO = REGISTRO_WORKDIR
process.on("exit", () => rmSync(LOG, { recursive: true, force: true }))

const AQUI = dirname(fileURLToPath(import.meta.url))
// No projeto o harness mora em .opencode/plugins; no kit, em pecas/opencode/plugins, uma pasta abaixo.
const ACIMA = resolve(AQUI, "..", "..")
const RAIZ = basename(ACIMA) === "pecas" && existsSync(join(ACIMA, "..", "maquina.json")) ? resolve(ACIMA, "..") : ACIMA

// O plugin acha os hooks em <directory>/.claude/hooks. No kit eles moram em pecas/claude/hooks: ai o
// harness monta .claude/hooks enquanto roda (o .claude/ do kit e ignorado no git) e desfaz ao sair. A
// raiz continua a mesma, e o que e "dentro do projeto" tambem.
//
// A trava-frente do kit nao entra por link: o lancador so cala quando roda do caminho do kit, e por
// .claude/hooks ele se acha instalado sem o regra.py (T-916), e barraria toda escrita. Por isso ela e
// um stub que anota a chamada em REGISTRO e sai 2 quando o caminho (ou o patch) e de "da-frente-2".
// O miolo real e provado no trava-frente.test.py, da T-916.
const STUB_TRAVA_FRENTE = `import json, os, sys
entrada = json.load(sys.stdin)
with open(os.environ["TRAVA_FRENTE_REGISTRO"], "a") as registro:
    registro.write(json.dumps(entrada) + "\\n")
ferramenta = entrada.get("tool_input", {})
alvo = ferramenta.get("filePath", "") + ferramenta.get("patchText", "")
if "da-frente-2" in alvo:
    sys.stderr.write("arquivo e da frente 2 (plano P, T-NNN). Nao edite: registre em ## Comunicados.\\n")
    sys.exit(2)
sys.exit(0)
`
// O juiz do safety-net le as regras em <hooks>/../settings.json, e o ".." de um link cai na pasta de
// destino, nao na do link. Por isso .claude/hooks liga a uma pasta descartavel, cujo settings.json liga
// ao do kit: o ".." cai nas regras do kit, como caia quando o link apontava a pasta do kit.
const KIT_HOOKS = join(RAIZ, "pecas", "claude", "hooks")
const HOOKS = join(RAIZ, ".claude", "hooks")
const STUB_NO_KIT = !existsSync(HOOKS) && existsSync(join(KIT_HOOKS, "safety-net.sh"))
if (STUB_NO_KIT) {
  const criouPasta = !existsSync(join(RAIZ, ".claude"))
  rmSync(HOOKS, { force: true }) // link quebrado de rodada interrompida
  const DESCARTAVEL = mkdtempSync(join(tmpdir(), "safety-net-hooks."))
  mkdirSync(join(DESCARTAVEL, "hooks"))
  symlinkSync(join(RAIZ, "pecas", "claude", "settings.json"), join(DESCARTAVEL, "settings.json"))
  for (const nome of readdirSync(KIT_HOOKS)) {
    if (nome !== "trava-frente.py") symlinkSync(join(KIT_HOOKS, nome), join(DESCARTAVEL, "hooks", nome))
  }
  writeFileSync(join(DESCARTAVEL, "hooks", "trava-frente.py"), STUB_TRAVA_FRENTE)
  mkdirSync(join(RAIZ, ".claude"), { recursive: true })
  symlinkSync(join(DESCARTAVEL, "hooks"), HOOKS)
  process.on("exit", () => {
    rmSync(HOOKS, { force: true })
    rmSync(DESCARTAVEL, { recursive: true, force: true })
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

// Projeto instalado (.claude/hooks de verdade) em que a casca da trava-frente ja esta, mas o miolo
// (prumo_frente/regra.py, da T-916) ainda nao: a casca barra toda escrita, como a T-902 desenhou. Os
// casos das regras do safety-net (as linhas do fixtures) esperam PASSA em edit e write, e la o que
// barra e a trava-frente, que roda depois do safety-net. Nesse caso, e so com essa mensagem, a
// escrita que o safety-net deixou passar vale como PASSA. Com o miolo instalado, ou no kit (onde a
// trava-frente e o stub), nada disso se aplica e o PASSA e o do plugin inteiro. A ponte em si nao
// depende disto: ela roda num projeto descartavel com o stub (ponteFrente, mais abaixo).
const SEM_MIOLO_INSTALADO = !STUB_NO_KIT
  && existsSync(join(HOOKS, "trava-frente.py")) && !existsSync(join(HOOKS, "prumo_frente", "regra.py"))
const ESCRITA = new Set(["edit", "write", "apply_patch"])
const MENSAGEM_SEM_MIOLO = "o miolo da trava-frente nao esta instalado"
const MENSAGEM_SEM_MIOLO_ACENTO = "o miolo da trava-frente não está instalado"

async function conferir(esperado, args, rotulo) {
  let bloqueou = false
  try {
    await hooks["tool.execute.before"](...args)
  } catch (e) {
    bloqueou = !(esperado === "PASSA" && SEM_MIOLO_INSTALADO && ESCRITA.has(args[0].tool)
      && (e.message.includes(MENSAGEM_SEM_MIOLO) || e.message.includes(MENSAGEM_SEM_MIOLO_ACENTO)))
  }

  const real = bloqueou ? "BLOQUEIA" : "PASSA"
  if (real === esperado) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado ${esperado}, veio ${real}: ${rotulo}`)
  }
}

// HOME descartavel so da tabela de fixtures, com um .gitconfig global que liga core.hooksPath .githooks:
// a raiz do kit so deixa passar git commit e git push com os ganchos ligados (regra dos ganchos), e o
// checkout do CI nao os liga. Assim os casos antigos nao dependem da config da maquina; a regra em si e
// provada pelos casos de copia do harness de shell. O hook solta as GIT_* do ambiente, por isso a config
// vai pelo HOME e nao por GIT_CONFIG_GLOBAL.
const HOME_GANCHOS = join(LOG, "home-ganchos")
mkdirSync(HOME_GANCHOS)
writeFileSync(join(HOME_GANCHOS, ".gitconfig"), "[core]\n\thooksPath = .githooks\n")
const HOME_ORIGINAL = process.env.HOME
process.env.HOME = HOME_GANCHOS
// Os casos rodam em fila com várias vagas: o plugin chama a trava num processo próprio, e um caso não depende do outro.
// Metade dos núcleos, de 1 a 4.
const vagas = Math.min(4, Math.max(1, Math.floor(availableParallelism() / 2)))
const fila = [...linhas]
await Promise.all(Array.from({ length: vagas }, async () => {
  for (let linha = fila.shift(); linha !== undefined; linha = fila.shift()) {
    const corte = linha.indexOf(" ")
    const comando = linha.slice(corte + 1)
    await conferir(linha.slice(0, corte), chamada(comando), comando)
  }
}))
if (passou + falhou !== linhas.length) {
  falhou++
  falhas.push(`  a tabela tem ${linhas.length} casos e foram julgados ${passou + falhou - 1}`)
}
if (HOME_ORIGINAL === undefined) delete process.env.HOME
else process.env.HOME = HOME_ORIGINAL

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

// A ponte da trava-frente: edit, write e apply_patch chegam a ela com o tool_input cru (filePath e
// patchText, com Add, Update, Delete e Move), e a saida 2 vira o erro com a mensagem dela. Bash e
// leitura nao chegam. O stub anota o que recebeu no REGISTRO, e o teste confere o que chegou.
const DA_FRENTE_2 = "src/da-frente-2.js"
const registros = () => existsSync(REGISTRO)
  ? readFileSync(REGISTRO, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l))
  : []
const patch = (cabecalho) => `*** Begin Patch\n${cabecalho}\n*** End Patch`

// A ponte roda num projeto descartavel com o stub no lugar da trava-frente, no kit e no projeto
// instalado: la a casca de verdade ja esta em .claude/hooks e, sem o miolo (T-916), barraria tudo.
// O safety-net dele sai 0: as regras dele sao dos casos de cima.
const PONTE = mkdtempSync(join(tmpdir(), "safety-net-ponte."))
process.on("exit", () => rmSync(PONTE, { recursive: true, force: true }))
mkdirSync(join(PONTE, ".claude", "hooks"), { recursive: true })
writeFileSync(join(PONTE, ".claude", "hooks", "safety-net.sh"), "exit 0\n")
writeFileSync(join(PONTE, ".claude", "hooks", "trava-frente.py"), STUB_TRAVA_FRENTE)
writeFileSync(join(PONTE, ".claude", "hooks", "trava-aprovacao.py"), "")
const ponte = await SafetyNet({ directory: PONTE })

// Passa sem erro e com o numero de chamadas esperado na trava-frente (0 para o que nao e escrita).
async function ponteSemBarrar(ferramenta, args, chamadas, rotulo) {
  const antes = registros().length
  let erro = null
  try {
    await ponte["tool.execute.before"]({ tool: ferramenta }, { args })
  } catch (e) {
    erro = e
  }
  const novos = registros().length - antes
  if (erro === null && novos === chamadas) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado PASSA com ${chamadas} chamada(s) na trava-frente, veio ${erro ? erro.message : `${novos} chamada(s)`}: ${rotulo}`)
  }
}

async function ponteFrente(ferramenta, args, rotulo) {
  const antes = registros().length
  let erro = null
  try {
    await ponte["tool.execute.before"]({ tool: ferramenta }, { args })
  } catch (e) {
    erro = e
  }
  const novos = registros().slice(antes)
  const certo = erro !== null && erro.message.includes("e da frente 2") && novos.length === 1
    && novos[0].tool_name === ferramenta && JSON.stringify(novos[0].tool_input) === JSON.stringify(args)
    && novos[0].cwd === PONTE
  if (certo) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado BLOQUEIA com o tool_input cru na trava-frente, veio ${erro ? erro.message : "PASSA"}: ${rotulo}`)
  }
}

await ponteFrente("edit", { filePath: DA_FRENTE_2, oldString: "x", newString: "y" }, "edit em arquivo de outra frente")
await ponteFrente("write", { filePath: DA_FRENTE_2, content: "x" }, "write em arquivo de outra frente")
await ponteFrente("apply_patch", { patchText: patch(`*** Update File: ${DA_FRENTE_2}\n@@\n-x\n+y`) }, "apply_patch Update")
await ponteFrente("apply_patch", { patchText: patch(`*** Add File: ${DA_FRENTE_2}\n+x`) }, "apply_patch Add")
await ponteFrente("apply_patch", { patchText: patch(`*** Delete File: ${DA_FRENTE_2}`) }, "apply_patch Delete")
await ponteFrente("apply_patch", { patchText: patch(`*** Update File: src/app.js\n*** Move to: ${DA_FRENTE_2}\n@@\n-x\n+y`) }, "apply_patch Move para outra frente")

// Arquivo que nao e da frente passa, e a trava so recebe a escrita: leitura e bash nao chegam a ela.
await ponteSemBarrar("edit", { filePath: "src/app.js", oldString: "x", newString: "y" }, 1, "edit em arquivo sem a marca passa")
await ponteSemBarrar("read", { filePath: DA_FRENTE_2 }, 0, "read em arquivo de outra frente passa")
// Bash nao passa pela trava-frente: o commit com --no-verify, com duas frentes abertas, chega ao
// plugin e passa fora da copia do kit (PONTE); a barreira contra ele ali e o pre-commit
// (frente-commit), que roda no git, e a do subagente e so do Claude Code. Na raiz do kit (RAIZ e copia
// do kit) o safety-net de verdade o recusa (D2); num projeto instalado, fora da copia, passa.
await ponteSemBarrar("bash", { command: "git commit --no-verify -m fixture" }, 0, "opencode-no-verify-passa")
if (existsSync(join(RAIZ, "manutencao", "verificar-generico.sh"))) await conferir("BLOQUEIA", [{ tool: "bash" }, { args: { command: "git commit --no-verify -m fixture" } }], "opencode-no-verify recusado na raiz do kit pelo safety-net de verdade")
else await conferir("PASSA", [{ tool: "bash" }, { args: { command: "git commit --no-verify -m fixture" } }], "opencode-no-verify-passa no safety-net de verdade, fora da copia do kit")

// O cwd que vai ao safety-net num bash: a pasta da sessao, ou o workdir da chamada (relativo resolvido a
// partir dela), como o Claude Code manda. O stub anota o JSON que recebeu, e o teste confere o cwd.
const STUB_SAFETY_NET = `python3 -c 'import json, os, sys; open(os.environ["WORKDIR_REGISTRO"], "a").write(json.dumps(json.load(sys.stdin)) + "\\n")'
exit 0
`
const WORKDIR = mkdtempSync(join(tmpdir(), "safety-net-workdir."))
process.on("exit", () => rmSync(WORKDIR, { recursive: true, force: true }))
mkdirSync(join(WORKDIR, ".claude", "hooks"), { recursive: true })
writeFileSync(join(WORKDIR, ".claude", "hooks", "safety-net.sh"), STUB_SAFETY_NET)
const workdir = await SafetyNet({ directory: WORKDIR })
const registrosWorkdir = () => existsSync(REGISTRO_WORKDIR)
  ? readFileSync(REGISTRO_WORKDIR, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l))
  : []
async function cwdDoBash(args, esperado, rotulo) {
  const antes = registrosWorkdir().length
  let erro = null
  try {
    await workdir["tool.execute.before"]({ tool: "bash" }, { args })
  } catch (e) {
    erro = e
  }
  const novos = registrosWorkdir().slice(antes)
  if (erro === null && novos.length === 1 && novos[0].cwd === esperado) {
    passou++
  } else {
    falhou++
    falhas.push(`  esperado cwd ${esperado}, veio ${erro ? erro.message : novos.map((n) => n.cwd).join(", ") || "nenhum"}: ${rotulo}`)
  }
}
await cwdDoBash({ command: "ls" }, WORKDIR, "bash sem workdir manda a pasta da sessao")
await cwdDoBash({ command: "ls", workdir: join(WORKDIR, "sub") }, join(WORKDIR, "sub"), "bash com workdir absoluto manda o workdir")
await cwdDoBash({ command: "ls", workdir: "sub" }, join(WORKDIR, "sub"), "bash com workdir relativo manda o workdir resolvido a partir da sessao")
// O cat de arquivo que o workdir leva para dentro de vendor barra, como o cd backend/vendor && cat a.php barra hoje.
await conferir("BLOQUEIA", [{ tool: "bash" }, { args: { command: "cat a.php", workdir: "backend/vendor" } }], "cat a.php com workdir backend/vendor barra")
// O heredoc de varias linhas que escreve no segredo nao cabe numa linha das fixtures (T-2406): entra aqui, pelo plugin e pela guarda.
await conferir("BLOQUEIA", [{ tool: "bash" }, { args: { command: "cd backend && cat > .env <<'F'\nA=1\nF" } }], "heredoc de varias linhas que escreve no .env barra")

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
stub("frente-zero", "safety-net.sh", "exit 0\n")
stub("frente-zero", "trava-frente.py", "import sys; sys.exit(0)\n")
stub("frente-zero", "trava-aprovacao.py", "import sys; sys.exit(0)\n")
stub("sem-aprovacao", "safety-net.sh", "exit 0\n")
stub("sem-aprovacao", "trava-frente.py", "import sys; sys.exit(0)\n")
stub("aprovacao-um", "safety-net.sh", "exit 0\n")
stub("aprovacao-um", "trava-frente.py", "import sys; sys.exit(0)\n")
stub("aprovacao-um", "trava-aprovacao.py", "import sys; sys.exit(1)\n")
stub("frente-um", "safety-net.sh", "exit 0\n")
stub("frente-um", "trava-frente.py", "import sys; sys.exit(1)\n")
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
// A trava chama a guarda que mora ao lado dela (guarda/guarda.py, T-2406): a copia da trava leva a pasta da guarda, e
// sem ela toda chamada de bash na copia barraria com "a guarda nao esta".
const copiaTrava = (dir) => {
  mkdirSync(join(dir, ".claude", "hooks"), { recursive: true })
  copyFileSync(join(HOOKS, "safety-net.sh"), join(dir, ".claude", "hooks", "safety-net.sh"))
  cpSync(join(HOOKS, "guarda"), join(dir, ".claude", "hooks", "guarda"), { recursive: true, filter: (origem) => !origem.endsWith("__pycache__") })
}
const SEMLISTA = join(FALSO, "semlista")
copiaTrava(SEMLISTA)
await falhando("BLOQUEIA", SEMLISTA, [{ tool: "read" }, { args: { filePath: join(SEMLISTA, ".env") } }], COMANDO, "hook sem o settings.json diz o comando")
// A conf saiu do kit: a que sobrar ao lado do hook nao libera nada, e o motivo do bloqueio que o plugin entrega
// e o da regra da lista do projeto.
const MIGRATE = [{ tool: "bash" }, { args: { command: "php artisan migrate" } }]
const HERDADA = JSON.stringify({ regras: [{ id: "artisan-migrate", programa: ["artisan"], subcomando: ["migrate"], motivo: "altera o schema do banco", barra: ["php artisan migrate"], passa: ["php artisan test"] }] })
for (const [nome, conf] of [["conf-que-liberava", "BANCO_NASCE_DE_MIGRATION=1\n"], ["conf-quebrada", "if then fi (\n"]]) {
  const dir = join(FALSO, nome)
  copiaTrava(dir)
  writeFileSync(join(dir, ".claude", "hooks", "safety-net.conf"), conf)
  writeFileSync(join(dir, ".claude", "guarda.json"), HERDADA)
  await falhando("PASSA", dir, BASH, "", `${nome}: ls passa`)
  await falhando("BLOQUEIA", dir, MIGRATE, "regra artisan-migrate", `${nome}: migrate barra pela regra da lista`)
  await falhando("BLOQUEIA", dir, MIGRATE, "lista do projeto", `${nome}: o motivo diz a lista`)
}
// Comando de duas linhas (D1): a quebra de linha conta como encadeado, e o destrutivo na segunda barra.
const DUAS_LINHAS = join(FALSO, "duas-linhas")
copiaTrava(DUAS_LINHAS)
await falhando("BLOQUEIA", DUAS_LINHAS, [{ tool: "bash" }, { args: { command: "cd x\ngit reset --hard origin/main" } }], "git reset --hard", "comando em duas linhas barra o destrutivo da segunda")
await falhando("BLOQUEIA", join(FALSO, "um"), BASH, "saída 1", "safety-net.sh sai 1")
await falhando("BLOQUEIA", join(FALSO, "um"), [{ tool: "read" }, { args: { filePath: "a" } }], "quebrado", "read com o safety-net.sh saindo 1")
await falhando("BLOQUEIA", join(FALSO, "um"), TASK(), "saída 1", "trava-pleno.py sai 1")
await falhando("BLOQUEIA", join(FALSO, "json"), TASK(), "JSON quebrado", "trava-pleno.py devolve JSON quebrado")
await falhando("BLOQUEIA", join(FALSO, "zero"), TASK(), "não rodou", "trava-pleno sem python3 no PATH", SEM_PY)
await falhando("BLOQUEIA", join(FALSO, "zero"), BASH, "não rodou", "safety-net sem bash no PATH", join(FALSO, "vazio"))
await falhando("BLOQUEIA", RAIZ, BASH, "falta o python3", "safety-net de verdade sem python3 no PATH", SEM_PY)
await falhando("PASSA", join(FALSO, "zero"), BASH, "", "safety-net.sh sai 0")
await falhando("PASSA", join(FALSO, "zero"), TASK(), "", "trava-pleno.py sai 0 com texto solto")

// A trava-frente, depois do safety-net, nas escritas: ausente, saindo 1, sem python3 e saindo 0.
const EDIT = [{ tool: "edit" }, { args: { filePath: "src/a.js", oldString: "x", newString: "y" } }]
await falhando("BLOQUEIA", join(FALSO, "zero"), EDIT, COMANDO, "trava-frente ausente diz o comando")
await falhando("BLOQUEIA", join(FALSO, "zero"), EDIT, "trava-frente.py", "trava-frente ausente diz qual peca")
await falhando("BLOQUEIA", join(FALSO, "frente-um"), EDIT, "saída 1", "trava-frente sai 1")
await falhando("BLOQUEIA", join(FALSO, "frente-zero"), EDIT, "não rodou", "trava-frente sem python3 no PATH", SEM_PY)
await falhando("PASSA", join(FALSO, "frente-zero"), EDIT, "", "trava-frente sai 0")
// A casca de verdade num projeto sem o miolo: sai 2 com a mensagem que manda reinstalar, e o plugin
// barra com ela. Ela mora em pecas/claude/hooks no kit e em .claude/hooks no projeto instalado. No kit
// o .claude/hooks e o link para o descartavel, e la o trava-frente.py e o stub: por isso o kit vem antes.
// Sem casca nenhuma (projeto so com o opencode), o caso e pulado, dizendo por que.
const CASCA = [join(KIT_HOOKS, "trava-frente.py"), join(RAIZ, ".claude", "hooks", "trava-frente.py")].find((c) => existsSync(c))
if (CASCA) {
  stub("casca-real", "safety-net.sh", "exit 0\n")
  copyFileSync(CASCA, join(FALSO, "casca-real", ".claude", "hooks", "trava-frente.py"))
  await falhando("BLOQUEIA", join(FALSO, "casca-real"), EDIT, "o miolo da trava-frente", "casca real sem o miolo barra com a mensagem dela")
} else {
  console.log("casca real: caso pulado, nem pecas/claude/hooks nem .claude/hooks tem o trava-frente.py (projeto so com o opencode)")
}

// A trava-aprovacao, depois da trava-frente, em toda ferramenta de escrita: ausente, saindo 1 e a de verdade num
// projeto descartavel, que nega o plano vermelho com as linhas FALHA e deixa gravar o que passa.
await falhando("BLOQUEIA", join(FALSO, "sem-aprovacao"), EDIT, "trava-aprovacao.py", "trava-aprovacao ausente diz qual peca")
await falhando("BLOQUEIA", join(FALSO, "aprovacao-um"), EDIT, "saída 1", "trava-aprovacao sai 1")
await falhando("BLOQUEIA", join(FALSO, "sem-aprovacao"), [{ tool: "apply_patch" }, { args: { patchText: patch("*** Add File: src/a.js\n+x") } }], "trava-aprovacao.py", "apply_patch sem a trava-aprovacao diz qual peca")

// No kit a trava mora em pecas/claude/hooks e o validador em pecas/scripts; no projeto, em .claude/hooks
// e spec/_fontes.
const primeiro = (...caminhos) => caminhos.find((c) => existsSync(c))
const TRAVA_APROVACAO = primeiro(join(KIT_HOOKS, "trava-aprovacao.py"), join(RAIZ, ".claude", "hooks", "trava-aprovacao.py"))
const VALIDADOR = primeiro(join(RAIZ, "pecas", "scripts", "verificar-plano.sh"), join(RAIZ, "spec", "_fontes", "verificar-plano.sh"))
if (TRAVA_APROVACAO && VALIDADOR) {
  stub("aprovar", "safety-net.sh", "exit 0\n")
  stub("aprovar", "trava-frente.py", "import sys; sys.exit(0)\n")
  const APROVAR = join(FALSO, "aprovar")
  copyFileSync(TRAVA_APROVACAO, join(APROVAR, ".claude", "hooks", "trava-aprovacao.py"))
  mkdirSync(join(APROVAR, "spec", "_fontes"), { recursive: true })
  copyFileSync(VALIDADOR, join(APROVAR, "spec", "_fontes", "verificar-plano.sh"))
  mkdirSync(join(APROVAR, "docs", "plans"), { recursive: true })
  const tarefa = (prova) => "### T-001 — a [pendente]\n- refs: AC-001\n- depende: -\n- escreve: src/a.js\n- possui: -\n"
    + `- le: -\n- contexto: -\n${prova}- verifica: npm test\n- executor: mecanico\n`
  const plano = (prova) => "# x\n\n> status: proposto\n\n#### AC-001 — A\n\n## Grafo de execução\n\n```plano\nlimite: 2\n"
    + `devs: 1\njustificativa: uma tarefa\n\n${tarefa(prova)}\`\`\`\n`
  const alvo = join(APROVAR, "docs", "plans", "p.md")
  const aprovar = () => [
    [{ tool: "edit" }, { args: { filePath: alvo, oldString: "status: proposto", newString: "status: aprovado" } }],
    [{ tool: "write" }, { args: { filePath: alvo, content: readFileSync(alvo, "utf8").replace("status: proposto", "status: aprovado") } }],
  ]
  writeFileSync(alvo, plano(""))
  for (const args of aprovar()) {
    await falhando("BLOQUEIA", APROVAR, args, "FALHA  p.md", `${args[0].tool} que aprova o plano vermelho traz a FALHA`)
    await falhando("BLOQUEIA", APROVAR, args, "MONTAGEM:", `${args[0].tool} que aprova o plano vermelho pede o MONTAGEM`)
  }
  writeFileSync(alvo, plano("- prova: aparece\n"))
  for (const args of aprovar()) await falhando("PASSA", APROVAR, args, "", `${args[0].tool} que aprova o plano verde grava`)
  // O apply_patch monta o plano que o patch deixa, como o edit: no disco, o plano vermelho e o patch que aprova.
  const aprovaPatch = [{ tool: "apply_patch" }, { args: { patchText: patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado") } }]
  writeFileSync(alvo, plano(""))
  await falhando("BLOQUEIA", APROVAR, aprovaPatch, "FALHA  p.md", "apply_patch que aprova é negado")
  await falhando("BLOQUEIA", APROVAR, aprovaPatch, "MONTAGEM:", "apply_patch que aprova é negado")
  // O que não muda o status passa: o plano verde no disco, e o patch mexe no bloco plano sem aprovar.
  writeFileSync(alvo, plano("- prova: aparece\n"))
  await falhando("PASSA", APROVAR, [{ tool: "apply_patch" }, { args: { patchText: patch("*** Update File: docs/plans/p.md\n@@\n-- verifica: npm test\n+- verifica: npm t") } }],
    "", "apply_patch que não muda o status passa")
} else {
  console.log("trava-aprovacao real: caso pulado, sem a trava ou sem o verificar-plano.sh")
}

// Caso: toda ferramenta de ESCRITA passa pela trava-aprovacao. Os dois conjuntos saem do texto do plugin,
// porque o opencode carrega cada export como plugin e um Set exportado quebraria a carga. Um nome do
// ESCRITA que falte no APROVACAO reprova.
const FONTE_PLUGIN = readFileSync(join(AQUI, "safety-net.js"), "utf8")
const conjuntoDoPlugin = (nome) => {
  const m = FONTE_PLUGIN.match(new RegExp(`const ${nome} = new Set\\(\\[([^\\]]*)\\]\\)`))
  return m ? [...m[1].matchAll(/"([^"]+)"/g)].map((x) => x[1]) : []
}
const ESCRITA_PLUGIN = conjuntoDoPlugin("ESCRITA")
const APROVACAO_PLUGIN = conjuntoDoPlugin("APROVACAO")
const fora_da_aprovacao = ESCRITA_PLUGIN.filter((n) => !APROVACAO_PLUGIN.includes(n))
if (ESCRITA_PLUGIN.length > 0 && fora_da_aprovacao.length === 0) {
  passou++
} else {
  falhou++
  falhas.push(`  toda ferramenta de ESCRITA passa pela trava-aprovacao: fora do APROVACAO: ${fora_da_aprovacao.join(", ") || "conjunto nao achado"}`)
}

// O OpenCode pergunta antes de gravar servidor MCP: .mcp.json, opencode.json e opencode.jsonc, em qualquer pasta.
// O julgamento é o do OpenCode, escrito aqui à parte do plugin: as chaves de permissão que casam com edit valem na
// ordem do objeto (a string inteira e a geral "*" inclusive), a ÚLTIMA regra que casa com o caminho decide, e as do
// agente valem depois das gerais. O "*" casa qualquer texto, inclusive "/".
const globCasa = (padrao, texto) => new RegExp("^" + [...padrao].map((c) => (c === "*" ? ".*" : c === "?" ? "." : c.replace(/[.+^${}()|[\]\\]/g, "\\$&"))).join("") + "$", "s").test(texto)
const regrasDeEdit = (permissao) => {
  if (permissao === undefined) return []
  if (typeof permissao === "string") return [["*", permissao]]
  return Object.entries(permissao)
    .filter(([chave]) => globCasa(chave, "edit"))
    .flatMap(([, regra]) => (typeof regra === "string" ? [["*", regra]] : Object.entries(regra)))
}
const decisaoDoOpencode = (config, caminho, agente = null) => [
  ...regrasDeEdit(config.permission),
  ...(agente ? regrasDeEdit(config.agent?.[agente]?.permission) : []),
].filter(([padrao]) => globCasa(padrao, caminho)).pop()?.[1]

// Um caso de config. Cada cenário monta a configuração, chama o gancho config e julga os caminhos em `checar`
// ([caminho, agente ou null, decisão esperada]). O arquivo comum (src/a.js) tem de manter a decisão de antes, e o
// `intacto` exige a configuração igual à de antes. Um caso conta uma vez, com todos os cenários dele.
async function casoConfig(nome, cenarios) {
  const erros = []
  for (const { config, checar, intacto = false } of cenarios) {
    const antes = JSON.parse(JSON.stringify(config))
    try {
      if (typeof hooks.config !== "function") throw new Error("o gancho config não existe")
      await hooks.config(config)
    } catch (e) {
      erros.push(e.message)
      continue
    }
    for (const [caminho, agente, esperado] of checar) {
      const veio = decisaoDoOpencode(config, caminho, agente)
      if (veio !== esperado) erros.push(`${agente ? `${agente} ` : ""}${caminho}: esperado ${esperado}, veio ${veio}`)
    }
    if (decisaoDoOpencode(config, "src/a.js") !== decisaoDoOpencode(antes, "src/a.js")) erros.push("src/a.js mudou de decisão")
    if (intacto && JSON.stringify(config) !== JSON.stringify(antes)) erros.push("a configuração mudou e devia ficar como estava")
  }
  if (erros.length === 0) {
    passou++
  } else {
    falhou++
    falhas.push(`  ${nome}: ${erros.join("; ")}`)
  }
}

// Gravações que escapariam da pergunta do OpenCode: têm de barrar na ponte, com a mensagem que diz o motivo e o jeito certo.
async function servidorBarra(nome, casos) {
  const erros = []
  for (const [ferramenta, args, rotulo] of casos) {
    let erro = null
    try {
      await ponte["tool.execute.before"]({ tool: ferramenta }, { args })
    } catch (e) {
      erro = e
    }
    if (erro === null) erros.push(`${rotulo} passou`)
    else if (!erro.message.includes("é configuração que a pessoa aprova") || !erro.message.includes("edit ou o write")) erros.push(`${rotulo} barrou sem a mensagem certa`)
  }
  if (erros.length === 0) {
    passou++
  } else {
    falhou++
    falhas.push(`  ${nome}: ${erros.join("; ")}`)
  }
}

await casoConfig("servidor pergunta: sem regra da pessoa, os três arquivos perguntam na raiz e em subpasta", [{
  config: {},
  checar: [[".mcp.json", null, "ask"], ["opencode.json", null, "ask"], ["opencode.jsonc", null, "ask"],
    ["sub/.mcp.json", null, "ask"], ["sub/opencode.json", null, "ask"], ["sub/opencode.jsonc", null, "ask"]],
}])
await casoConfig("servidor pergunta: edit em texto ask, nada muda", [{
  config: { permission: { edit: "ask" } }, intacto: true,
  checar: [[".mcp.json", null, "ask"], ["sub/opencode.json", null, "ask"]],
}])
await casoConfig("servidor pergunta: edit em texto deny segue negando", [{
  config: { permission: { edit: "deny" } }, intacto: true,
  checar: [[".mcp.json", null, "deny"], ["opencode.json", null, "deny"], ["opencode.jsonc", null, "deny"]],
}])
await casoConfig("servidor pergunta: a permissão inteira em texto, allow pergunta e deny segue negando", [
  { config: { permission: "allow" }, checar: [[".mcp.json", null, "ask"], ["sub/opencode.jsonc", null, "ask"]] },
  { config: { permission: "deny" }, intacto: true, checar: [[".mcp.json", null, "deny"], ["sub/opencode.json", null, "deny"]] },
])
await casoConfig("servidor pergunta: regra por pasta que nega segue negando naquela pasta", [{
  config: { permission: { edit: { "pasta/*": "deny" } } },
  checar: [["pasta/.mcp.json", null, "deny"], ["pasta/sub/opencode.json", null, "deny"], [".mcp.json", null, "ask"]],
}])
await casoConfig("servidor pergunta: o plan e o explore seguem negando", [{
  config: { agent: { plan: { permission: { edit: { "outra/*": "allow" } } } } },
  checar: [[".mcp.json", "plan", "deny"], ["opencode.jsonc", "plan", "deny"], [".mcp.json", "explore", "deny"], [".mcp.json", null, "ask"]],
}])
await casoConfig("servidor pergunta: *: allow no fim ainda pergunta, e a liberação do próprio arquivo vence", [
  { config: { permission: { edit: { "pasta/*": "deny", "*": "allow" } } }, checar: [[".mcp.json", null, "ask"], ["sub/.mcp.json", null, "ask"]] },
  { config: { permission: { edit: { "*": "allow", "*.mcp.json": "allow" } } }, checar: [[".mcp.json", null, "allow"], ["opencode.json", null, "ask"]] },
])
await casoConfig("servidor pergunta: a regra da pessoa no agente vale", [
  { config: { agent: { plan: { permission: { edit: { "pasta/*": "allow" } } } } }, checar: [["pasta/.mcp.json", "plan", "allow"], [".mcp.json", "plan", "deny"], [".mcp.json", null, "ask"]] },
  { config: { agent: { plan: { permission: { edit: { "*.mcp.json": "allow" } } } } }, checar: [[".mcp.json", "plan", "allow"], [".mcp.json", null, "ask"]] },
])
await casoConfig("servidor pergunta: pasta negada pela pessoa segue negada, e a raiz pergunta", [{
  config: { permission: { edit: { "*": "allow", "pacotes/*": "deny" } } },
  checar: [["pacotes/.mcp.json", null, "deny"], ["pacotes/sub/opencode.jsonc", null, "deny"], [".mcp.json", null, "ask"]],
}])
await casoConfig("servidor pergunta: ** e */* por pasta seguem negando sub", [
  { config: { permission: { edit: { "*": "allow", "**/*": "deny" } } }, checar: [["sub/.mcp.json", null, "deny"], [".mcp.json", null, "ask"]] },
  { config: { permission: { edit: { "*": "allow", "*/*": "deny" } } }, checar: [["sub/.mcp.json", null, "deny"], [".mcp.json", null, "ask"]] },
])
await casoConfig("servidor pergunta: a regra em objeto na chave geral segue negando sub", [{
  config: { permission: { "*": { "*": "allow", "sub/*": "deny" } } },
  checar: [["sub/.mcp.json", null, "deny"], [".mcp.json", null, "ask"]],
}])
await servidorBarra("servidor pergunta: mover por cima e trocar a maiúscula barram", [
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: .mcp.json\n@@\n-x\n+y") }, "apply_patch que move para .mcp.json"],
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: opencode.jsonc\n@@\n-x\n+y") }, "apply_patch que move para opencode.jsonc"],
  ["apply_patch", { patchText: patch("*** Update File: .MCP.json\n@@\n-x\n+y") }, "apply_patch que edita .MCP.json"],
  ["write", { filePath: ".MCP.json", content: "x" }, "write em .MCP.json"],
  ["edit", { filePath: "Opencode.json", oldString: "x", newString: "y" }, "edit em Opencode.json"],
])
await servidorBarra("servidor pergunta: o caminho escrito de outro jeito também barra", [
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: .mcp.json/\n@@\n-x\n+y") }, "mover para .mcp.json/"],
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: sub/.mcp.json/.\n@@\n-x\n+y") }, "mover para sub/.mcp.json/."],
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: opencode.json/x/..\n@@\n-x\n+y") }, "mover para opencode.json/x/.."],
  ["write", { filePath: ".MCP.json/.", content: "x" }, "write em .MCP.json/."],
])
await ponteSemBarrar("apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: src/renomeado.js\n@@\n-x\n+y") }, 1, "servidor pergunta: mover para um nome comum passa")

// O settings.json do Claude Code entra na pergunta pelo fim do caminho: o de .claude/ pergunta, em qualquer pasta acima, e
// o settings.json de outra pasta não.
await casoConfig("servidor pergunta: o settings do Claude Code pergunta em .claude/, e o settings.json de outra pasta não", [{
  config: {},
  checar: [[".claude/settings.json", null, "ask"], [".claude/settings.local.json", null, "ask"], ["/proj/.claude/settings.json", null, "ask"],
    ["sub/settings.json", null, undefined], ["settings.json", null, undefined], ["config/settings.json", null, undefined]],
}])
// O OpenCode barra a gravação que pularia a pergunta: o settings do .claude/ escrito por outro nome, e o que sai pelo Move to.
await servidorBarra("servidor pergunta: o settings do Claude Code não sai da pergunta por caixa ou por mover", [
  ["apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: .claude/settings.json\n@@\n-x\n+y") }, "apply_patch que move para .claude/settings.json"],
  ["write", { filePath: ".CLAUDE/Settings.json", content: "x" }, "write em .CLAUDE/Settings.json"],
])
await ponteSemBarrar("apply_patch", { patchText: patch("*** Update File: src/app.js\n*** Move to: config/settings.json\n@@\n-x\n+y") }, 1, "servidor pergunta: mover para o settings.json de outra pasta passa")
await ponteSemBarrar("write", { filePath: "config/Settings.json", content: "x" }, 1, "servidor pergunta: gravar o Settings.json de outra pasta passa")
// A lista da trava: o safety-net de verdade barra a edição de .claude/guarda.json antes de qualquer pergunta. O deny é o
// que o settings.json do kit traz (provado no tests/deny-da-peca.test.py), escrito aqui para o caso não depender de pecas/.
const LISTA = join(FALSO, "lista")
copiaTrava(LISTA)
writeFileSync(join(LISTA, ".claude", "settings.json"), JSON.stringify({ permissions: { deny: ["Edit(**/.claude/guarda.json)"] } }))
await falhando("BLOQUEIA", LISTA, [{ tool: "edit" }, { args: { filePath: join(LISTA, ".claude", "guarda.json"), oldString: "a", newString: "b" } }], "casa com Edit(**/.claude/guarda.json)", "edit em .claude/guarda.json")
// A lista do projeto: a regra que ela soma barra o bash pelo plugin, e a mensagem diz de que lista veio. O `estoquectl` é
// uma ferramenta inventada.
writeFileSync(join(LISTA, ".claude", "guarda.json"), JSON.stringify({ regras: [{ id: "estoquectl-zera", programa: ["estoquectl"],
  subcomando: ["zerar"], motivo: "apaga todos os dados do banco", barra: ["estoquectl zerar"], passa: ["estoquectl listar"] }] }))
await falhando("BLOQUEIA", LISTA, [{ tool: "bash" }, { args: { command: "sudo estoquectl zerar" } }], "(regra estoquectl-zera, lista do projeto)", "a regra da lista do projeto barra pelo plugin")

console.log(`plugin opencode: ${passou} passaram, ${falhou} falharam`)
if (falhou) {
  console.log("\nFalhas:")
  console.log(falhas.join("\n"))
  process.exit(1)
}
