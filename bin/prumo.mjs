#!/usr/bin/env node
// prumo: a porta npm do kit. Resolve caminho, versão e ajuda, e repassa instalar, atualizar,
// remover e problemas ao motor Python de mesmo nome. Não tem lógica própria: o motor é o mesmo do clone.

import { spawnSync } from "node:child_process"
import fs from "node:fs"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

// O npm chama o bin por link: a pasta do kit sai do caminho real do arquivo, não do link.
const ESTE = fs.realpathSync(fileURLToPath(import.meta.url))
const KIT = resolve(dirname(ESTE), "..")

const NODE_MINIMO = 22

// Devolve null se a máquina serve, ou a mensagem do que instalar. Os valores entram por argumento
// para o teste simular Node, Python e plataforma que não são os desta máquina.
export function checar({ plataforma, node, python }) {
  // O WSL informa linux, então win32 é sempre o Windows nativo.
  if (plataforma === "win32") {
    return "o prumo não roda no Windows direto. Instale o WSL2 (wsl --install) e rode o comando dentro dele."
  }
  const major = Number(String(node).replace(/^v/, "").split(".")[0])
  if (!(major >= NODE_MINIMO)) {
    return `o prumo pede Node ${NODE_MINIMO} ou mais; esta máquina tem ${node}. Instale o Node ${NODE_MINIMO} (LTS) e rode de novo.`
  }
  if (!python) {
    return "python3 não encontrado. Instale o Python 3.8 ou mais e confira com python3 --version."
  }
  const [maior, menor] = String(python).split(".").map(Number)
  if (!(maior > 3 || (maior === 3 && menor >= 8))) {
    return `python3 é ${python}; o prumo pede 3.8 ou mais. Instale um Python novo e confira com python3 --version.`
  }
  return null
}

// -E e -s: o Python do usuário (PYTHON* e site-packages) não muda o que o motor enxerga.
function versaoPython() {
  const r = spawnSync("python3", ["-E", "-s", "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], {
    encoding: "utf8",
  })
  if (r.error || r.status !== 0) return null
  const versao = r.stdout.trim()
  return /^\d+\.\d+$/.test(versao) ? versao : null
}

function lerJson(nome) {
  return JSON.parse(fs.readFileSync(join(KIT, nome), "utf8"))
}

// Cor só em terminal, e nunca com NO_COLOR ou TERM=dumb: a mesma regra do motor (instalador/ui.py).
function comCor(stream) {
  return Boolean(stream.isTTY) && !process.env.NO_COLOR && process.env.TERM !== "dumb"
}

function pintar(stream, codigo, texto) {
  return comCor(stream) ? `\x1b[${codigo}m${texto}\x1b[0m` : texto
}

// O titular do LICENSE, lido na hora, como o motor faz: o crédito não vira texto fixo no código.
function autor() {
  try {
    const achado = fs.readFileSync(join(KIT, "LICENSE"), "utf8").match(/Copyright \(c\) \d{4} (.+)/)
    return achado ? achado[1].trim() : "prumo"
  } catch {
    return "prumo"
  }
}

export function uso(stream = process.stdout) {
  let versao = ""
  try {
    versao = lerJson("package.json").version
  } catch {
    // Sem package.json, a primeira linha sai sem a versão.
  }
  const fraco = (t) => pintar(stream, "38;5;245", t)
  const negrito = (t) => pintar(stream, "1", t)
  const placa = comCor(stream) ? pintar(stream, "1;38;5;16;48;5;220", " o ") : "[o]"
  return ` ${placa} ${negrito("prumo")} ${versao} ${fraco("· regras, processo e travas para Claude Code e OpenCode")}

  ${fraco("Uso")}       npx @bsdesenv/prumo@1.12.0 <comando> [opções]

  ${fraco("Comandos")}
    ${negrito("instalar")}     instala no projeto da pasta atual, com perguntas
    ${negrito("atualizar")}    mostra o que mudou; --aplicar traz o que é novo
    ${negrito("remover")}      tira o que é do prumo, com backup antes
    ${negrito("problemas")}    problemas conhecidos e como resolver cada um
    ${negrito("ambiente")}     guarda o ambiente de IA num repositório à parte: iniciar, clonar, estado, salvar, enviar, receber, remoto
    ${negrito("painel")}       mostra o estado do projeto no terminal e num README local
    ${negrito("caminho")}      mostra onde está a pasta do kit
    ${negrito("--version")}    mostra a versão do pacote

  ${fraco("Exemplos")}
    npx @bsdesenv/prumo@1.12.0 instalar                  ${fraco("pergunta o que precisa")}
    npx @bsdesenv/prumo@1.12.0 instalar --recomendado    ${fraco("o recomendado, sem perguntas")}
    npx @bsdesenv/prumo@1.12.0 instalar --simular        ${fraco("mostra o plano sem escrever nada")}
    npx @bsdesenv/prumo@1.12.0 atualizar --aplicar       ${fraco("traz a versão nova")}
    npx @bsdesenv/prumo@1.12.0 problemas editada         ${fraco("um problema, com a saída")}

  ${fraco("Ajuda de um comando:")} npx @bsdesenv/prumo@1.12.0 instalar --help

  ${fraco("MIT · " + autor() + " · github.com/bsdesenv/prumo")}
`
}

const COMANDOS = ["instalar", "atualizar", "remover", "problemas", "ambiente", "painel", "caminho"]

// A distância de edição (Levenshtein) entre duas palavras curtas.
function distancia(a, b) {
  const linha = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    let anterior = linha[0]
    linha[0] = i
    for (let j = 1; j <= b.length; j++) {
      const guardado = linha[j]
      linha[j] = Math.min(linha[j] + 1, linha[j - 1] + 1, anterior + (a[i - 1] === b[j - 1] ? 0 : 1))
      anterior = guardado
    }
  }
  return linha[b.length]
}

// O comando mais perto do digitado, quando ele está a até duas trocas ou o digitado é o começo dele.
export function sugerir(palavra) {
  const alvo = String(palavra || "").toLowerCase()
  if (!alvo) return null
  let melhor = null
  for (const c of COMANDOS) {
    const d = c.startsWith(alvo) && alvo.length >= 3 ? 0 : distancia(alvo, c)
    if (d <= 2 && (melhor === null || d < melhor.d)) melhor = { c, d }
  }
  return melhor ? melhor.c : null
}

// Uma linha do terminal, lida sem eventos: o shim é síncrono do começo ao fim.
function lerLinha() {
  const buf = Buffer.alloc(1)
  let linha = ""
  try {
    while (fs.readSync(0, buf, 0, 1, null) === 1) {
      const c = buf.toString("utf8")
      if (c === "\n") break
      linha += c
    }
  } catch {
    // Sem entrada (fechada, ou não é terminal): vale como "não".
  }
  return linha
}

function principal(argv) {
  const [comando, ...resto] = argv
  if (comando === undefined || comando === "--help" || comando === "-h") {
    process.stdout.write(uso(process.stdout))
    return 0
  }
  if (comando === "--version") {
    process.stdout.write(`${lerJson("package.json").version}\n`)
    return 0
  }
  if (comando === "caminho") {
    process.stdout.write(`${KIT}\n`)
    return 0
  }
  if (!COMANDOS.includes(comando)) {
    const sugestao = sugerir(comando)
    // No terminal, pergunta antes de corrigir (o clig.dev pede isso: sugerir não é trocar sozinho).
    if (sugestao && process.stdin.isTTY && process.stderr.isTTY) {
      process.stderr.write(`  ${pintar(process.stderr, "38;5;210", "✗")}  ${pintar(process.stderr, "1", "Comando desconhecido: " + comando)}\n`)
      process.stderr.write(`  ${pintar(process.stderr, "38;5;245", "│")}  Você quis dizer ${pintar(process.stderr, "1", sugestao)}? (S/n) `)
      const resposta = lerLinha().trim().toLowerCase()
      if (resposta === "" || resposta === "s" || resposta === "sim") return principal([sugestao, ...resto])
      process.stderr.write(`\n${uso(process.stderr)}`)
      return 2
    }
    const dica = sugestao ? `você quis dizer: ${sugestao}?\n` : ""
    process.stderr.write(`prumo: comando desconhecido: ${comando}\n${dica}\n${uso(process.stderr)}`)
    return 2
  }
  // Os comandos do motor precisam de Python; ajuda, versão e caminho saem em qualquer máquina.
  const erro = checar({ plataforma: process.platform, node: process.version, python: versaoPython() })
  if (erro !== null) {
    if (comCor(process.stderr)) {
      process.stderr.write(`  ${pintar(process.stderr, "38;5;210", "✗")}  ${pintar(process.stderr, "1", erro)}\n`)
    } else {
      process.stderr.write(`prumo: ${erro}\n`)
    }
    return 1
  }
  // Lista de argumentos e sem shell: argumento com espaço ou $(...) chega ao motor literal.
  // A versão do Node vai ao motor para a verificação do terminal mostrar o que a máquina tem.
  // O Ctrl+C chega a todos do grupo de processos (no instalar, antes de o assistente entrar em modo cru). Sem
  // tratador o node morre, o shell volta, e a mensagem do instalar, do ambiente ou do painel sai depois do prompt.
  const espera = comando === "instalar" || comando === "ambiente" || comando === "painel"
  const esperaOMotor = () => {}
  if (espera) process.on("SIGINT", esperaOMotor)
  const r = spawnSync("python3", ["-E", "-s", join(KIT, `${comando}.py`), ...resto], {
    stdio: "inherit",
    env: { ...process.env, PRUMO_NODE: process.version },
  })
  process.removeListener("SIGINT", esperaOMotor)
  if (r.error) {
    process.stderr.write(`prumo: não consegui rodar o python3: ${r.error.message}\n`)
    return 1
  }
  // Sinal (o processo morreu) sai como 1: o código de saída nunca fica nulo. Onde o node espera, o Ctrl+C sai como
  // 130, o código que o shell dava quando o node morria junto.
  if (espera && r.signal === "SIGINT") return 130
  return r.status === null ? 1 : r.status
}

// Roda só quando este arquivo é o executado, pelo caminho ou pelo link. Importado pelo teste, não roda.
function ehExecutado() {
  try {
    return fs.realpathSync(process.argv[1]) === ESTE
  } catch {
    return false
  }
}

if (ehExecutado()) {
  process.exitCode = principal(process.argv.slice(2))
}
