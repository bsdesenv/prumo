// aviso-cache.js - Avisa no fim de cada resposta o estado do cache de prompt, para QUALQUER modelo.
//
// Por que existe: o aviso-contexto do Claude Code so enxerga modelos Claude. No opencode o modelo muda
// a cada conversa, e reler 200 mil tokens sem desconto custa o mesmo susto em qualquer um. Este plugin
// le o que o opencode ja grava (tokens por pedido) e mostra, num toast de 15 s no fim da resposta:
//   A) prazo fixo (Claude, que o opencode 1.19.5 marca sempre com 5 min): ate que horas o cache vale;
//   B) sem prazo garantido (OpenAI, Gemini, DeepSeek...): quanto do contexto veio do cache e o que custa
//      se ele cair, sem inventar horario;
//   C) conversa sem cache: cada mensagem relê o contexto inteiro;
//   D) pausa que perdeu o cache: o que a volta custou, antes da linha da vez.
//
// De onde vem cada numero (conferido no clone do opencode 1.19.5):
// - O contexto de um pedido e input + cache.read + cache.write. O tokens.input ja exclui o cache
//   (session.ts:340-375, getUsage subtrai leitura e escrita do total de entrada).
// - O tokens da mensagem NAO e a soma dos passos: processor.ts:459 atribui (=) a cada step-finish, entao
//   guarda o do ULTIMO passo; so o cost e somado (+=). O plugin le os tokens por passo, das partes
//   step-finish, e usa o da mensagem so quando nao ha parte com dado.
// - O instante do ultimo pedido nao e gravado. O pedido do ultimo passo sai quando o passo anterior
//   termina (fim da ultima parte antes do step-start dele) ou, sem passo anterior, quando a mensagem do
//   assistente e criada. E um instante igual ou anterior ao real: o horario mostrado nunca passa do
//   vencimento de verdade. Nunca o fim da resposta, que e mais tarde e empurraria o horario.
// - Prazo: so a Anthropic tem prazo fixo, e o opencode manda sempre o de 5 min (transform.ts:358-364 e
//   466-483, cacheControl sem ttl, so para modelo anthropic/claude fora de gateway). Nos demais provedores
//   a documentacao de cada um nao garante prazo: nenhum horario.
// - Mensagem com tokens zerados e "uso nao gravado", nao "sem cache": sem dado, nada e dito. O dado vem
//   das partes step-finish quando a mensagem veio zerada.
//
// Com a instalacao pela metade (ha spec/_fontes/kit.json e ainda falta spec/produto.md), nenhum toast: a
// mesma regra do estado_projeto.py, do lado do Claude Code. E na conversa que comeca pela frase do instalador
// nenhum toast, mesmo depois do produto.md: a mesma regra do aviso-contexto.py.
//
// Nunca lanca erro nem atrasa o opencode: tudo em try/catch, e toast que falhar e ignorado.
// O comando de conversa nova no opencode 1.19.5 e /new, com /clear de apelido (tui/src/app.tsx:570-576).

import { existsSync } from "node:fs"
import { join } from "node:path"

const TOAST_MS = 15_000
const PRAZO_MS = 5 * 60_000
const PAUSA_MS = 5 * 60_000
// Abaixo disso nenhum provedor cacheia (o minimo vai de 1024 a 4096 tokens conforme o modelo), entao a
// falta de leitura nao diz nada. Ficar no alto evita falso positivo.
const MIN_CACHEAVEL = 4096
// Leu menos que isto do contexto anterior depois da pausa: o cache se perdeu.
const FRACAO_PERDA = 0.5
const COMANDO_NOVA = "/new"

const instalacaoPelaMetade = (raiz) =>
  !!raiz && existsSync(join(raiz, "spec", "_fontes", "kit.json")) && !existsSync(join(raiz, "spec", "produto.md"))

// A frase de passagem do instalador como pedido inteiro, em minusculas e sem acento (a mesma do
// aviso-contexto.py): a curta, com ou sem "do prumo", e com a pasta do kit; a completa; as publicadas ate a
// 1.6.2; e, no fim, pontuacao e "por favor".
const FRASE_DO_INSTALADOR = new RegExp(
  String.raw`^continue a instalacao` +
  String.raw`(( do prumo)?(\. o kit esta em [^\n]+)?` +
  String.raw`| do prumo: leia \.claude/skills/prumo/skill\.md e siga` +
  String.raw`| do ambiente de ia\. o kit( esta em [^\n]+|: npx @bsdesenv/prumo@\S+ caminho))` +
  String.raw`([\s,.;!]*por favor)?[\s.!?…]*$`)
const LIMITE_DA_FRASE = 1000

// O primeiro pedido escrito pela pessoa e a frase? Parte sintetica (anexo, compactacao) nao e escrita dela.
function conversaDaInstalacao(msgs) {
  const escrito = (m) =>
    (m.parts ?? []).filter((p) => p.type === "text" && !p.synthetic).map((p) => p.text ?? "").join("").trim()
  const primeiro = msgs.filter((m) => m.info?.role === "user").map(escrito).find(Boolean) ?? ""
  return primeiro.length <= LIMITE_DA_FRASE &&
    FRASE_DO_INSTALADOR.test(primeiro.toLowerCase().normalize("NFD").replace(/\p{M}/gu, ""))
}

const contexto = (t) => (t.input || 0) + (t.cache?.read || 0) + (t.cache?.write || 0)
const temDado = (t) => !!t && contexto(t) > 0
const mil = (n) => Math.floor(n / 1000)
// Meio centavo sobe (0,075 -> 0,08): o toFixed puro cai no erro binario e desce.
const dinheiro = (v) => `~US$ ${(Math.round(v * 100 + 1e-7) / 100).toFixed(2).replace(".", ",")}`
const hora = (ms) => {
  const d = new Date(ms)
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`
}

function ehClaude(providerID, modelID, modelo) {
  if (modelo?.api?.npm === "@ai-sdk/gateway") return false
  const minusc = (s) => String(s ?? "").toLowerCase()
  return (
    providerID === "anthropic" || providerID === "google-vertex-anthropic" ||
    ["anthropic", "claude"].some((p) => minusc(modelID).includes(p) || minusc(modelo?.api?.id).includes(p))
  )
}

// Fim do que a parte gastou, para achar quando o passo seguinte pediu.
const fimDaParte = (p) => (p.type === "tool" ? p.state?.time?.end : p.time?.end) ?? 0

// Passos com dado, na ordem, de um conjunto de mensagens do assistente. Cada passo: tokens, msg e o
// instante (ou antes) em que o pedido saiu.
function passosDe(mensagens) {
  const passos = []
  for (const { info, parts = [] } of mensagens) {
    const criada = info.time?.created ?? 0
    let achou = false
    parts.forEach((p, i) => {
      if (p.type !== "step-finish" || !temDado(p.tokens)) return
      achou = true
      let limite = -1
      for (let j = i - 1; j >= 0 && limite < 0; j--) if (parts[j].type === "step-start") limite = j
      if (limite < 0) {
        for (let j = i - 1; j >= 0 && limite < 0; j--) if (parts[j].type === "step-finish") limite = j + 1
      }
      let inicio = criada
      for (let j = 0; j < Math.max(limite, 0); j++) inicio = Math.max(inicio, fimDaParte(parts[j]))
      passos.push({ tokens: p.tokens, info, inicio })
    })
    if (!achou && temDado(info.tokens)) passos.push({ tokens: info.tokens, info, inicio: criada })
  }
  return passos
}

// A faixa de preco que o opencode usa para cobrar (session.ts:380-385): a maior faixa de contexto vencida
// por este contexto, depois o experimentalOver200K, depois o preco base.
function faixaDePreco(c, contexto) {
  const faixa = (c.tiers ?? [])
    .filter((f) => f.tier?.type === "context" && contexto > f.tier.size)
    .sort((a, b) => b.tier.size - a.tier.size)[0]
  return faixa ?? (c.experimentalOver200K && contexto > 200_000 ? c.experimentalOver200K : c)
}

function precoSemCache(custo, tokens, fixo) {
  const escrita = (tokens.cache?.write > 0 || fixo) && custo.cache?.write > 0
  return escrita ? custo.cache.write : custo.input
}

export const AvisoCache = async ({ client, directory }) => {
  // Lista de provedores: so se guarda resposta valida (com data e nao vazia). O SDK nao rejeita em erro
  // HTTP, devolve {error} sem data: guardar isso prenderia a sessao inteira sem preco. Provedor ou modelo
  // fora da lista guardada (um /connect depois) busca de novo, uma vez por provedor/modelo.
  let lista
  const tentados = new Set()
  const buscar = async () => {
    try {
      const ps = (await client.config.providers())?.data?.providers
      if (Array.isArray(ps) && ps.length) { lista = ps; return true }
    } catch {
      // Sem a lista, sem preco: o aviso sai sem dinheiro.
    }
    return false
  }
  const avisado = new Map() // sessao -> id da ultima mensagem ja avisada

  const modeloDe = async (providerID, modelID) => {
    const achar = () => lista?.find((p) => p.id === providerID)?.models?.[modelID]
    if (!lista) await buscar()
    let m = achar()
    const chave = `${providerID}/${modelID}`
    if (!m && !tentados.has(chave) && (await buscar())) {
      tentados.add(chave)
      m = achar()
    }
    return m
  }

  async function avisar(sessionID) {
    if (instalacaoPelaMetade(directory)) return
    const sess = await client.session.get({ path: { id: sessionID } })
    // Erro HTTP volta como {error} sem data, sem rejeitar: sem a sessao nao ha como saber se e filha. Calar.
    const dados = sess?.data
    if (!dados || dados.parentID) return

    const r = await client.session.messages({ path: { id: sessionID } })
    const msgs = r?.data
    if (!Array.isArray(msgs) || conversaDaInstalacao(msgs)) return
    let iu = -1
    msgs.forEach((m, i) => { if (m.info?.role === "user") iu = i })
    const assistente = (m) => m.info?.role === "assistant"
    const resposta = msgs.slice(iu + 1).filter(assistente)
    const anteriores = msgs.slice(0, Math.max(iu, 0)).filter(assistente)
    const passos = passosDe(resposta)
    if (!passos.length) return

    const ultimo = passos[passos.length - 1]
    const primeiro = passos[0]
    const { info } = ultimo
    if (avisado.get(sessionID) === info.id) return
    avisado.set(sessionID, info.id)

    const t = ultimo.tokens
    const N = contexto(t)
    const lido = t.cache?.read || 0
    const modelo = await modeloDe(info.providerID, info.modelID)
    const c = modelo?.cost
    const comPreco = !!c && c.input > 0
    const fixo = ehClaude(info.providerID, info.modelID, modelo)
    const custo = comPreco ? faixaDePreco(c, N) : c
    const sem = comPreco ? precoSemCache(custo, t, fixo) : 0
    const mensagens = []
    let variante = "info"

    // D: depois de uma pausa, o primeiro pedido desta resposta leu bem menos do que o ultimo da anterior.
    // So ha o que perder se a conversa ja teve cache: o ultimo pedido anterior leu ou gravou, ou algum
    // anterior leu. Sem isso, uma conversa que nunca cacheou daria "perdeu" a cada pausa.
    const historico = passosDe(anteriores)
    const antes = historico[historico.length - 1]
    const jaTeveCache = historico.some((p) => (p.tokens.cache?.read || 0) > 0) || (antes?.tokens.cache?.write || 0) > 0
    if (antes && jaTeveCache && contexto(antes.tokens) >= MIN_CACHEAVEL) {
      const fimAntes = antes.info.time?.completed ?? antes.info.time?.created ?? 0
      const pausa = (primeiro.info.time?.created ?? 0) - fimAntes
      // Contexto que encolheu (compactacao, /undo) nao e cache perdido: o que se perdeu e no maximo o que
      // coube no contexto novo, e so se ele ainda e do tamanho do anterior.
      const ctxAntes = contexto(antes.tokens)
      const ctxPrimeiro = contexto(primeiro.tokens)
      const base = Math.min(ctxAntes, ctxPrimeiro)
      const perdidos = base - (primeiro.tokens.cache?.read || 0)
      if (pausa >= PAUSA_MS && ctxPrimeiro >= FRACAO_PERDA * ctxAntes && (primeiro.tokens.cache?.read || 0) < FRACAO_PERDA * base) {
        const semD = comPreco ? precoSemCache(custo, primeiro.tokens, fixo) : 0
        const extra = comPreco ? ` (${dinheiro((perdidos * (semD - custo.cache.read)) / 1e6)} a mais)` : ""
        mensagens.push(`A pausa de ${Math.round(pausa / 60_000)} min perdeu o cache: esta resposta releu ${mil(perdidos)} mil tokens sem desconto${extra}.`)
        variante = "warning"
      }
    }

    // A, B ou C, pelo ultimo pedido.
    if (N >= MIN_CACHEAVEL) {
      const escreveu = (t.cache?.write || 0) > 0
      if (fixo && (lido > 0 || escreveu)) {
        const preco = comPreco ? `, ${dinheiro((N * sem) / 1e6)}` : ""
        mensagens.push(`Cache ativo até ${hora(ultimo.inicio + PRAZO_MS)}. Depois desse horário, use ${COMANDO_NOVA}: outra mensagem faria o agente reler todo o contexto (${mil(N)} mil tokens${preco}).`)
      } else if (!fixo && lido > 0) {
        const preco = comPreco
          ? `a próxima mensagem custa ${dinheiro((N * sem) / 1e6)} em vez de ${dinheiro((N * custo.cache.read) / 1e6)}`
          : "a próxima mensagem relê todo o contexto"
        mensagens.push(`Contexto de ${mil(N)} mil tokens, ${Math.round((lido / N) * 100)}% lido do cache. Este provedor não garante prazo para o cache: se ele cair, ${preco}.`)
      } else if (!escreveu && lido === 0) {
        // Sem cache so se afirma com historico: a primeira resposta ainda nao tinha o que ler, e todo
        // pedido depois do primeiro precisa ter dado e leitura zero.
        const todos = passosDe([...anteriores, ...resposta])
        // Modelo que nao declara preco de leitura de cache (locais como Ollama e llama.cpp reaproveitam o KV
        // sem informar cache.read) nao da base para afirmar "sem cache".
        const leituraTemPreco = comPreco && custo.cache?.read > 0
        if (leituraTemPreco && todos.length >= 3 && todos.slice(1).every((p) => (p.tokens.cache?.read || 0) === 0 && (p.tokens.input || 0) > 0)) {
          const preco = ` (${dinheiro((N * sem) / 1e6)} por mensagem)`
          mensagens.push(`Sem cache nesta conversa: cada mensagem relê os ${mil(N)} mil tokens do contexto${preco}.`)
          variante = "warning"
        }
      }
    }
    if (!mensagens.length) return

    try {
      await client.tui.showToast({ body: { message: mensagens.join("\n"), variant: variante, duration: TOAST_MS } })
    } catch {
      // Toast que falha nao pode derrubar nem atrasar a resposta.
    }
  }

  return {
    event: async ({ event }) => {
      try {
        if (event?.type !== "session.idle") return
        const id = event.properties?.sessionID
        if (id) await avisar(id)
      } catch {
        // O plugin nunca lanca: o aviso e um extra, nao pode quebrar o opencode.
      }
    },
  }
}
