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

function uso() {
  // As chaves de --opcional vêm do catálogo do maquina.json, para não virarem lista à mão.
  let chaves = []
  try {
    chaves = Object.keys(lerJson("maquina.json").opcionais || {})
  } catch {
    // Kit sem catálogo: o uso sai sem as chaves.
  }
  const lista = chaves.length ? ` (chaves: ${chaves.join(", ")})` : ""
  return `uso: prumo <comando> [opções]

comandos:
  instalar     instala o kit no projeto; opções: prumo instalar --help
  atualizar    diagnóstico do kit instalado; --aplicar faz a troca
  remover      tira do projeto o que é do kit, com backup antes; --help traz as opções
  problemas    lista os problemas de instalar, atualizar e remover, com o que fazer
  caminho      mostra a pasta do kit
  --version    mostra a versão do pacote
  --help       mostra este uso

exemplos:
  npx @bsdesenv/prumo@1.0.0 instalar --runtimes claude
  npx @bsdesenv/prumo@1.0.0 instalar --simular --sem-perguntas --runtimes claude
  npx @bsdesenv/prumo@1.0.0 atualizar --aplicar
  npx @bsdesenv/prumo@1.0.0 problemas editada-core

--opcional CHAVE=sim|nao${lista}
`
}

function principal(argv) {
  const [comando, ...resto] = argv
  if (comando === undefined || comando === "--help" || comando === "-h") {
    process.stdout.write(uso())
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
  if (comando !== "instalar" && comando !== "atualizar" && comando !== "remover" && comando !== "problemas") {
    process.stderr.write(`prumo: comando desconhecido: ${comando}\n\n${uso()}`)
    return 2
  }
  // Os quatro comandos precisam de Python; ajuda, versão e caminho saem em qualquer máquina.
  const erro = checar({ plataforma: process.platform, node: process.version, python: versaoPython() })
  if (erro !== null) {
    process.stderr.write(`prumo: ${erro}\n`)
    return 1
  }
  // Lista de argumentos e sem shell: argumento com espaço ou $(...) chega ao motor literal.
  const r = spawnSync("python3", ["-E", "-s", join(KIT, `${comando}.py`), ...resto], { stdio: "inherit" })
  if (r.error) {
    process.stderr.write(`prumo: não consegui rodar o python3: ${r.error.message}\n`)
    return 1
  }
  // Sinal (o processo morreu) sai como 1: o código de saída nunca fica nulo.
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
