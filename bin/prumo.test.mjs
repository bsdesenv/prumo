// prumo.test.mjs - Regressão da porta npm (bin/prumo.mjs).
//
// Rodar da raiz do kit:
//   node bin/prumo.test.mjs
//
// O repasse se prova num kit falso, com um instalar.py e um atualizar.py que só imprimem os
// argumentos, para o teste não depender do motor. A fumaça usa o motor real. Node, Python e
// plataforma se provam pela checar() exportada, porque a máquina do teste não muda.

import assert from "node:assert/strict"
import { spawnSync } from "node:child_process"
import fs from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import { checar, sugerir } from "./prumo.mjs"

const AQUI = dirname(fs.realpathSync(fileURLToPath(import.meta.url)))
const KIT = resolve(AQUI, "..")
const SHIM = join(AQUI, "prumo.mjs")

// Uma pasta só para o teste, apagada ao sair mesmo com falha.
const TMP = fs.mkdtempSync(join(tmpdir(), "prumo-npm."))
process.on("exit", () => fs.rmSync(TMP, { recursive: true, force: true }))

const VAZIO = join(TMP, "vazio")
fs.mkdirSync(VAZIO)

function lerJson(caminho) {
  return JSON.parse(fs.readFileSync(caminho, "utf8"))
}

// A casa e a configuração do git são de mentira: a sonda não lê o que é da máquina de quem roda o teste.
const CASA = join(TMP, "casa")
fs.mkdirSync(CASA)
const ISOLADO = { HOME: CASA, GIT_CONFIG_GLOBAL: join(CASA, "gitconfig"), GIT_CONFIG_NOSYSTEM: "1" }

// Roda um script com o node, sem shell, e devolve a saída como texto. Sem pasta, roda na vazia.
function rodar(script, args, opcoes = {}) {
  const { env = {}, ...resto } = opcoes
  return spawnSync(process.execPath, [script, ...args], {
    encoding: "utf8",
    cwd: VAZIO,
    ...resto,
    env: { ...process.env, ...ISOLADO, ...env },
  })
}

// Kit falso: o shim copiado, o package.json real e um motor falso por comando. O motor imprime os
// argumentos em JSON e sai com o código dele; com FAKE_SINAL, morre por sinal.
const FALSO = join(TMP, "kit-falso")
fs.mkdirSync(join(FALSO, "bin"), { recursive: true })
fs.copyFileSync(SHIM, join(FALSO, "bin", "prumo.mjs"))
fs.copyFileSync(join(KIT, "package.json"), join(FALSO, "package.json"))
const motorFalso = (codigo) =>
  [
    "import json, os, signal, sys",
    "print(json.dumps(sys.argv[1:]))",
    "sys.stdout.flush()",
    "if os.environ.get('FAKE_SINAL'):",
    "    os.kill(os.getpid(), signal.SIGTERM)",
    `sys.exit(${codigo})`,
    "",
  ].join("\n")
fs.writeFileSync(join(FALSO, "instalar.py"), motorFalso(7))
fs.writeFileSync(join(FALSO, "atualizar.py"), motorFalso(3))
const SHIM_FALSO = join(FALSO, "bin", "prumo.mjs")

// Projetos de prova: com o atalho do kit na raiz, sem ele, e com o nome prumo ocupado por outra coisa.
const VERSAO = lerJson(join(KIT, "package.json")).version
function projetoDeProva(nome) {
  const raiz = join(TMP, nome)
  fs.mkdirSync(join(raiz, "spec", "_fontes"), { recursive: true })
  fs.writeFileSync(join(raiz, "spec", "_fontes", "kit.json"), '{"versao": "v1.12.0"}\n')
  return raiz
}
const COM_ATALHO = projetoDeProva("com-atalho")
fs.writeFileSync(join(COM_ATALHO, "prumo"), "#!/bin/sh\n# prumo:atalho-do-kit\n")
const SEM_ATALHO = projetoDeProva("sem-atalho")
const OCUPADO_ARQUIVO = projetoDeProva("ocupado-arquivo")
fs.writeFileSync(join(OCUPADO_ARQUIVO, "prumo"), "#!/bin/sh\necho meu\n")
const OCUPADO_PASTA = projetoDeProva("ocupado-pasta")
fs.mkdirSync(join(OCUPADO_PASTA, "prumo"))
const OCUPADO_LINK = projetoDeProva("ocupado-link")
fs.symlinkSync(join(COM_ATALHO, "prumo"), join(OCUPADO_LINK, "prumo"))

// As telas de C3, linha por linha, como o plano as traz (a versão entra por função).
const TELA_DO_PROJETO = [
  "  Uso       ./prumo <comando> [opções]",
  "",
  "  Frentes: dois ou mais devs no mesmo plano",
  "    frentes assumir <frente>   pega a sua frente e prepara o branch",
  "    frentes frente             diz em que frente esta pasta está",
  "    frentes dono <arquivo>     diz de quem é um arquivo",
  "    frentes faixa              antes do push: há arquivo de outra frente?",
  "    frentes comunicar          manda um recado a outra frente",
  "    frentes comunicados        mostra os recados que chegaram",
  "",
  "  Equipe: o ambiente de IA guardado à parte",
  "    ambiente iniciar           começa a guardar à parte, uma vez por projeto",
  "    ambiente remoto <url>      escolhe o servidor da equipe, uma vez",
  "    ambiente receber           traz o que os outros enviaram",
  "    ambiente salvar            guarda o que você mudou",
  "    ambiente enviar            manda aos outros o que foi salvo",
  "    ambiente estado            diz o que falta salvar ou enviar",
  "",
  "  Projeto",
  "    painel                     planos, tarefas e quem fez o quê",
  "    problemas                  o que costuma dar errado e como resolver",
  "    atualizar                  mostra o que há de novo; --aplicar traz",
  "    instalar                   termina ou muda a instalação",
  "    remover                    tira o prumo, com cópia de segurança antes",
  "",
  "  Detalhe de um comando: ./prumo <comando> --help",
].join("\n")
const telaFora = () =>
  [
    `  Uso       npx @bsdesenv/prumo@${VERSAO} <comando> [opções]`,
    "",
    "  Esta pasta ainda não tem o prumo.",
    "",
    "  Começar",
    "    instalar                   instala no projeto desta pasta, com perguntas",
    "    instalar --recomendado     o recomendado, sem perguntas",
    "    instalar --simular         mostra o que faria, sem escrever nada",
    "",
    "  A equipe já usa o prumo neste projeto?",
    '    instalar                   e escolha "Usar o ambiente da equipe"',
    "    ambiente clonar <url>      o mesmo, num comando só",
    "",
    "  Antes de instalar",
    "    problemas                  o que costuma dar errado e como resolver",
    "    caminho                    mostra onde está a pasta do kit",
    "    --version                  mostra a versão do pacote",
    "",
    `  Detalhe de um comando: npx @bsdesenv/prumo@${VERSAO} <comando> --help`,
  ].join("\n")
const FRENTES_SEM_ATALHO = "    sh spec/_fontes/frentes.sh --help    os comandos das frentes"

let passou = 0
const falhas = []

function caso(nome, teste) {
  try {
    teste()
    passou += 1
    console.log(`${"ok".padEnd(7)}${nome}`)
  } catch (erro) {
    falhas.push(nome)
    console.log(`${"FALHA".padEnd(7)}${nome}`)
    console.error(`        ${erro.message.split("\n").join("\n        ")}`)
  }
}

caso("--help, -h e sem argumento mostram o uso sem as chaves; o instalar --help as traz", () => {
  const chaves = Object.keys(lerJson(join(KIT, "maquina.json")).opcionais)
  for (const args of [["--help"], ["-h"], []]) {
    const r = rodar(SHIM, args)
    assert.equal(r.status, 0, `${args.join(" ") || "(sem argumento)"} saiu ${r.status}`)
    assert.match(r.stdout, /^ \[o\] prumo .*regras, processo e travas/)
    assert.match(r.stdout, new RegExp("Uso\\s+npx @bsdesenv/prumo@\\S+ <comando>"))
    for (const chave of chaves) assert.ok(!r.stdout.includes(chave), `o uso traz a chave ${chave}`)
  }
  const ajuda = rodar(SHIM, ["instalar", "--help"])
  for (const chave of chaves) assert.ok(ajuda.stdout.includes(chave), `falta a chave ${chave} no instalar --help`)
})

caso("no projeto, a ajuda sai por seção, com as frentes", () => {
  const r = rodar(SHIM, ["--help"], { cwd: COM_ATALHO })
  assert.equal(r.status, 0, r.stderr)
  assert.ok(r.stdout.startsWith(` [o] prumo ${VERSAO} `), r.stdout)
  assert.ok(r.stdout.includes(TELA_DO_PROJETO), r.stdout)
})

caso("fora do projeto, a ajuda diz como começar", () => {
  const r = rodar(SHIM, ["--help"], { cwd: VAZIO })
  assert.equal(r.status, 0, r.stderr)
  assert.ok(r.stdout.includes(telaFora()), r.stdout)
  assert.doesNotMatch(r.stdout, /Frentes/)
})

caso("as seis formas de pedir ajuda dão a mesma tela", () => {
  const formas = [["--help"], ["-h"], ["-help"], ["help"], ["ajuda"], []]
  for (const pasta of [VAZIO, COM_ATALHO]) {
    const telas = formas.map((args) => {
      const r = rodar(SHIM, args, { cwd: pasta })
      assert.equal(r.status, 0, `${args.join(" ") || "(sem argumento)"} saiu ${r.status}`)
      assert.equal(r.stderr, "")
      return r.stdout
    })
    assert.match(telas[0], /Uso/)
    for (const tela of telas) assert.equal(tela, telas[0])
  }
})

caso("ajuda de um comando", () => {
  // ajuda e help com um comando saem iguais ao <comando> --help.
  for (const [pedido, direto] of [[["ajuda", "instalar"], ["instalar", "--help"]], [["help", "atualizar"], ["atualizar", "--help"]]]) {
    const r = rodar(SHIM, pedido, { cwd: VAZIO })
    const d = rodar(SHIM, direto, { cwd: VAZIO })
    assert.equal(d.status, 0, d.stderr)
    assert.equal(r.status, 0, r.stderr)
    assert.equal(r.stdout, d.stdout)
  }
})

caso("frentes pelo npx diz o caminho que existe ali", () => {
  const com = "As frentes rodam do projeto: ./prumo frentes\n"
  for (const args of [["frentes"], ["frentes", "assumir", "x"], ["ajuda", "frentes"]]) {
    const r = rodar(SHIM, args, { cwd: COM_ATALHO })
    assert.equal(r.status, 2, args.join(" "))
    assert.equal(r.stdout, "")
    assert.equal(r.stderr, com, args.join(" "))
  }
  const sem = rodar(SHIM, ["frentes"], { cwd: SEM_ATALHO })
  assert.equal(sem.status, 2)
  assert.equal(sem.stderr, "As frentes rodam do projeto: sh spec/_fontes/frentes.sh\n")
  const fora = rodar(SHIM, ["frentes"], { cwd: VAZIO })
  assert.equal(fora.status, 2)
  assert.match(fora.stderr, /^Esta pasta ainda não tem o prumo\.\n/)
  assert.ok(fora.stderr.includes(`npx @bsdesenv/prumo@${VERSAO} instalar`), fora.stderr)
})

caso("subpasta de projeto dá a tela do projeto", () => {
  const sub = join(COM_ATALHO, "src", "modulo")
  fs.mkdirSync(sub, { recursive: true })
  const r = rodar(SHIM, ["--help"], { cwd: sub })
  assert.equal(r.status, 0, r.stderr)
  assert.ok(r.stdout.includes(TELA_DO_PROJETO), r.stdout)
})

caso("nome prumo ocupado dá a tela sem o atalho, e o frentes pelo spec/_fontes", () => {
  // Arquivo sem a marca, pasta e link: nenhum é o atalho do kit, e o link não é seguido.
  for (const pasta of [OCUPADO_ARQUIVO, OCUPADO_PASTA, OCUPADO_LINK]) {
    const r = rodar(SHIM, ["--help"], { cwd: pasta })
    assert.equal(r.status, 0, r.stderr)
    assert.ok(r.stdout.includes(`  Uso       npx @bsdesenv/prumo@${VERSAO} <comando> [opções]`), pasta)
    assert.ok(r.stdout.includes(FRENTES_SEM_ATALHO), pasta)
    assert.ok(!r.stdout.includes("./prumo"), pasta)
    const f = rodar(SHIM, ["frentes"], { cwd: pasta })
    assert.equal(f.status, 2, pasta)
    assert.equal(f.stderr, "As frentes rodam do projeto: sh spec/_fontes/frentes.sh\n", pasta)
  }
})

caso("nenhuma linha da ajuda passa de 80 colunas", () => {
  for (const pasta of [VAZIO, COM_ATALHO, SEM_ATALHO]) {
    const r = rodar(SHIM, ["--help"], { cwd: pasta })
    for (const linha of r.stdout.split("\n")) assert.ok([...linha].length <= 80, `${[...linha].length} colunas: ${linha}`)
  }
})

caso("--version imprime a versão do package.json", () => {
  const r = rodar(SHIM, ["--version"])
  assert.equal(r.status, 0)
  assert.equal(r.stdout.trim(), lerJson(join(KIT, "package.json")).version)
})

caso("caminho imprime a pasta do pacote", () => {
  const r = rodar(SHIM, ["caminho"])
  assert.equal(r.status, 0)
  assert.equal(r.stdout.trim(), fs.realpathSync(KIT))
})

caso("pelo link, caminho imprime a pasta do kit falso", () => {
  // O npm chama o bin por link: a pasta do kit tem de sair do caminho real, não do link.
  const atalho = join(TMP, "atalho")
  fs.mkdirSync(atalho)
  fs.symlinkSync(SHIM_FALSO, join(atalho, "prumo"))
  const r = rodar(join(atalho, "prumo"), ["caminho"])
  assert.equal(r.status, 0, r.stderr)
  assert.equal(r.stdout.trim(), fs.realpathSync(FALSO))
})

caso("instalar repassa argumento com espaço e $(...) literal, e o código de saída", () => {
  // Sem shell, nada disso é executado: chega ao motor como texto.
  const args = ["com espaço", "$(echo injetado)", "`echo crase`", "--projeto", "meu projeto; echo x"]
  const r = rodar(SHIM_FALSO, ["instalar", ...args])
  assert.equal(r.status, 7, r.stderr)
  assert.deepEqual(JSON.parse(r.stdout), args)
})

caso("atualizar repassa os argumentos e devolve o código do motor", () => {
  const args = ["--aplicar", "--portada", "caminho com espaço/CLAUDE.md"]
  const r = rodar(SHIM_FALSO, ["atualizar", ...args])
  assert.equal(r.status, 3, r.stderr)
  assert.deepEqual(JSON.parse(r.stdout), args)
})

caso("motor que morre por sinal faz o shim sair com 1", () => {
  const r = rodar(SHIM_FALSO, ["atualizar"], { env: { ...process.env, FAKE_SINAL: "1" } })
  assert.equal(r.status, 1)
})

caso("instalar real: --opcional com chave fora do catálogo sai 2", () => {
  const r = rodar(SHIM, ["instalar", "--opcional", "x=y"], { cwd: VAZIO })
  assert.equal(r.status, 2, r.stderr)
  assert.match(r.stderr, /catálogo/)
})

caso("atualizar real: --help sai 0", () => {
  const r = rodar(SHIM, ["atualizar", "--help"], { cwd: VAZIO })
  assert.equal(r.status, 0, r.stderr)
  assert.match(r.stdout, /Uso: .*atualizar \[opções\]/)
  assert.ok(!/usage:|options:|show this help/.test(r.stdout))
})

caso("remover real: --help sai 0 e o --help do shim lista os três verbos", () => {
  const r = rodar(SHIM, ["remover", "--help"], { cwd: VAZIO })
  assert.equal(r.status, 0, r.stderr)
  assert.match(r.stdout, /Uso: .*remover \[opções\]/)
  assert.ok(!/usage:|options:|show this help/.test(r.stdout))
  const uso = rodar(SHIM, ["--help"], { cwd: COM_ATALHO }).stdout
  assert.match(uso, /instalar/)
  assert.match(uso, /atualizar/)
  assert.match(uso, /remover/)
  assert.match(uso, /problemas/)
})

caso("problemas real: lista, detalhe e id desconhecido", () => {
  const lista = rodar(SHIM, ["problemas"], { cwd: VAZIO })
  assert.equal(lista.status, 0, lista.stderr)
  assert.match(lista.stdout, /editada/)
  const detalhe = rodar(SHIM, ["problemas", "editada"], { cwd: VAZIO })
  assert.equal(detalhe.status, 0, detalhe.stderr)
  // no pacote, o npx da versão; no clone, o python3 do próprio kit
  assert.ok(detalhe.stdout.includes("npx @bsdesenv/prumo@") || /python3 \S+atualizar\.py/.test(detalhe.stdout),
    detalhe.stdout)
  const errado = rodar(SHIM, ["problemas", "nao-existe"], { cwd: VAZIO })
  assert.equal(errado.status, 1)
  assert.match(errado.stderr, /não existe/)
})

caso("subcomando desconhecido sai 2, com o uso no stderr", () => {
  const r = rodar(SHIM, ["fazer-algo"])
  assert.equal(r.status, 2)
  assert.equal(r.stdout, "")
  assert.match(r.stderr, /comando desconhecido: fazer-algo/)
  assert.doesNotMatch(r.stderr, /você quis dizer/)
  assert.match(r.stderr, new RegExp("Uso\\s+npx @bsdesenv/prumo"))
})

caso("comando com erro de digitação sugere o certo; fora do terminal, só sugere e sai 2", () => {
  const r = rodar(SHIM, ["instala"])
  assert.equal(r.status, 2)
  assert.match(r.stderr, /comando desconhecido: instala\nvocê quis dizer: instalar\?/)
})

caso("sugerir: o comando a até duas trocas, ou o começo de um; nada quando está longe", () => {
  assert.equal(sugerir("instala"), "instalar")
  assert.equal(sugerir("atualiza"), "atualizar")
  assert.equal(sugerir("remove"), "remover")
  assert.equal(sugerir("probelmas"), "problemas")
  assert.equal(sugerir("ins"), "instalar")
  assert.equal(sugerir("fazer-algo"), null)
})

caso("sem python3, instalar sai 1 dizendo o que instalar", () => {
  // O PATH só tem uma pasta vazia; o node entra pelo caminho absoluto, então ele ainda roda.
  const r = spawnSync(process.execPath, [SHIM, "instalar"], { encoding: "utf8", cwd: VAZIO, env: { PATH: VAZIO } })
  assert.equal(r.status, 1)
  assert.match(r.stderr, /python3 não encontrado/)
  assert.match(r.stderr, /3\.8/)
})

caso("python3 abaixo de 3.8 sai 1 dizendo o que instalar", () => {
  const antigo = join(TMP, "python-antigo")
  fs.mkdirSync(antigo)
  fs.writeFileSync(join(antigo, "python3"), "#!/bin/sh\necho 3.7\n")
  fs.chmodSync(join(antigo, "python3"), 0o755)
  const r = spawnSync(process.execPath, [SHIM, "instalar"], { encoding: "utf8", cwd: VAZIO, env: { PATH: antigo } })
  assert.equal(r.status, 1)
  assert.match(r.stderr, /python3 é 3\.7/)
  assert.match(r.stderr, /3\.8 ou mais/)
})

caso("checar: win32 aponta o WSL2", () => {
  assert.match(checar({ plataforma: "win32", node: "v22.23.5", python: "3.12" }), /WSL2/)
})

caso("checar: Node 20 pede o Node 22", () => {
  assert.match(checar({ plataforma: "linux", node: "v20.19.0", python: "3.12" }), /Node 22/)
})

caso("checar: sem python3, python 3.7 pedem o que instalar; 3.8 e Node 22 passam", () => {
  assert.match(checar({ plataforma: "linux", node: "v22.23.5", python: null }), /python3 não encontrado/)
  assert.match(checar({ plataforma: "linux", node: "v22.23.5", python: "3.7" }), /python3 é 3\.7/)
  assert.equal(checar({ plataforma: "linux", node: "v22.23.5", python: "3.8" }), null)
  assert.equal(checar({ plataforma: "darwin", node: "v22.0.0", python: "3.12" }), null)
})

caso("package.json: nome, bin e engines, e scripts só com prepack", () => {
  const pkg = lerJson(join(KIT, "package.json"))
  assert.equal(pkg.name, "@bsdesenv/prumo")
  assert.deepEqual(pkg.bin, { "prumo": "bin/prumo.mjs" })
  assert.equal(pkg.engines.node, ">=22")
  assert.deepEqual(Object.keys(pkg.scripts), ["prepack"])
})

caso("package.json não tem preinstall, install, postinstall nem prepare", () => {
  // Nenhum script roda na máquina de quem instala.
  const scripts = lerJson(join(KIT, "package.json")).scripts
  for (const nome of ["preinstall", "install", "postinstall", "prepare"]) {
    assert.equal(nome in scripts, false, nome)
  }
})

caso("files tem as pastas da 4.11 e as origens da raiz do manifesto", () => {
  const { files } = lerJson(join(KIT, "package.json"))
  const pastas = ["bin/", "pecas/", "skills/", "instalador/", "historico/"]
  for (const pasta of pastas) assert.ok(files.includes(pasta), pasta)
  const arquivos = ["instalar.py", "atualizar.py", "maquina.json", "conferir-maquina.sh", "COMO-REPLICAR.md", "ATUALIZAR.md", "docs/DOCUMENTACAO.md", "CHANGELOG.md"]
  for (const arquivo of arquivos) assert.ok(files.includes(arquivo), arquivo)
  // Origem da raiz vem do manifesto, não de lista à mão. Pasta vale com ou sem a barra no fim.
  const manifesto = lerJson(join(KIT, "maquina.json"))
  for (const peca of [...manifesto.pecas, ...manifesto.instancias]) {
    if (peca.origem.includes("/")) {
      assert.ok(files.some((f) => f.endsWith("/") && peca.origem.startsWith(f)), peca.origem)
      continue
    }
    assert.ok(files.includes(peca.origem) || files.includes(`${peca.origem}/`), peca.origem)
  }
  // O .gitignore da raiz não vale dentro das pastas do files: sem a exclusão, o bytecode que o
  // testar.sh do publicar.yml gera iria para o pacote publicado.
  assert.ok(files.includes("!**/__pycache__/"), "!**/__pycache__/")
})

caso("ambiente: a ajuda lista o comando; ele chega ao ambiente.py, e o uso errado sai 2", () => {
  const ajuda = rodar(SHIM, ["--help"], { cwd: COM_ATALHO }).stdout
  assert.match(ajuda, /Equipe: o ambiente de IA guardado à parte/)
  assert.match(ajuda, /ambiente iniciar\s+começa a guardar à parte/)
  assert.ok(!/sobreposto/.test(ajuda))
  const proj = join(TMP, "projeto-sem-ambiente")
  const casa = join(TMP, "casa-do-ambiente")
  fs.mkdirSync(proj)
  fs.mkdirSync(casa)
  const opcoes = { cwd: proj, env: { HOME: casa } }
  const estado = rodar(SHIM, ["ambiente", "estado"], opcoes)
  assert.equal(estado.status, 0, estado.stderr)
  assert.match(estado.stdout, /ligação: este projeto não tem ambiente/)
  const errado = rodar(SHIM, ["ambiente", "fazer-algo"], opcoes)
  assert.equal(errado.status, 2)
  assert.match(errado.stderr, /uso: (npx \S+ ambiente|python3 \S+) iniciar/)
})

caso("painel: a ajuda lista o comando; ele chega ao painel.py, e a tela errada sai 2", () => {
  assert.match(rodar(SHIM, ["--help"], { cwd: COM_ATALHO }).stdout, /painel\s+planos, tarefas e quem fez o quê/)
  assert.equal(sugerir("painell"), "painel")
  const ajuda = rodar(SHIM, ["painel", "-h"], { cwd: VAZIO })
  assert.equal(ajuda.status, 0, ajuda.stderr)
  assert.ok(ajuda.stdout.startsWith("Uso: npx @bsdesenv/prumo painel "), ajuda.stdout)
  const errado = rodar(SHIM, ["painel", "fazer-algo"], { cwd: VAZIO })
  assert.equal(errado.status, 2)
  assert.match(errado.stderr, /Não há a tela “fazer-algo”/)
})

const total = passou + falhas.length
if (falhas.length > 0) {
  console.log(`FALHOU: ${falhas.length} de ${total} provas`)
  process.exitCode = 1
} else {
  console.log(`OK: ${total} provas`)
}
