// aviso-cache.test.mjs - Regressao do plugin aviso-cache do opencode.
//
// Rodar da raiz do projeto:
//   node .opencode/plugins/aviso-cache.test.mjs
//
// Sem dependencia nova e sem opencode: o client e simulado e grava o toast. O fuso e fixado em UTC antes
// de qualquer Date, para o horario do aviso ser o mesmo em qualquer maquina.

process.env.TZ = "UTC"

import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const AQUI = dirname(fileURLToPath(import.meta.url))
const { AvisoCache } = await import(join(AQUI, "aviso-cache.js"))

const T = Date.UTC(2026, 11, 8, 10, 0, 0) // 10:00:00 UTC
const MIN = 60_000

const PROVEDORES = [
  { id: "anthropic", models: { "claude-sonnet": { id: "claude-sonnet", api: { id: "claude-sonnet", npm: "@ai-sdk/anthropic" }, cost: { input: 3, output: 15, cache: { read: 0.3, write: 3.75 } } } } },
  { id: "openai", models: { "gpt-x": { id: "gpt-x", api: { id: "gpt-x", npm: "@ai-sdk/openai" }, cost: { input: 2.5, output: 10, cache: { read: 0.25, write: 0 } } } } },
  { id: "faixas", models: { "grande": { id: "grande", api: { id: "grande", npm: "@ai-sdk/openai" }, cost: {
    input: 2.5, output: 10, cache: { read: 0.25, write: 0 },
    tiers: [{ tier: { type: "context", size: 100_000 }, input: 5, output: 20, cache: { read: 0.5, write: 0 } }],
  } } } },
  { id: "local", models: { "llama": { id: "llama", api: { id: "llama", npm: "@ai-sdk/openai-compatible" }, cost: { input: 1, output: 1, cache: { read: 0, write: 0 } } } } },
  { id: "deepseek", models: { "deepseek-chat": { id: "deepseek-chat", api: { id: "deepseek-chat", npm: "@ai-sdk/openai-compatible" }, cost: { input: 0.27, output: 1.1, cache: { read: 0.07, write: 0 } } } } },
]

let seq = 0
const tk = (input, read = 0, write = 0) => ({ input, output: 100, reasoning: 0, cache: { read, write } })
const usuario = (t) => ({ info: { id: `u${++seq}`, role: "user", sessionID: "s", time: { created: t } }, parts: [] })

// Resposta do assistente. passos: [{ tokens, fim }]: fim e quando a ferramenta daquele passo terminou
// (o passo seguinte pede depois disso). O ultimo passo fecha com um texto que termina em `completed`.
function resposta({ created, completed, prov = "openai", modelo = "gpt-x", passos, tokensMsg }) {
  const parts = []
  passos.forEach((p, i) => {
    parts.push({ type: "step-start" })
    if (i < passos.length - 1) {
      parts.push({ type: "tool", state: { status: "completed", time: { start: created, end: p.fim ?? created } } })
    } else {
      parts.push({ type: "text", time: { start: created, end: completed } })
    }
    parts.push({ type: "step-finish", reason: "stop", cost: 0, tokens: p.tokens })
  })
  return {
    info: {
      id: `a${++seq}`, role: "assistant", sessionID: "s", providerID: prov, modelID: modelo,
      time: { created, completed }, tokens: tokensMsg ?? passos[passos.length - 1].tokens,
    },
    parts,
  }
}

// Uma sessao simulada: idle(msgs) dispara o evento com essa lista de mensagens e devolve os toasts novos.
async function sessao({ filha = false, provedores = PROVEDORES, falhaToast = false, sessaoComErro = false, listas, directory = "/x" } = {}) {
  const toasts = []
  let atuais = []
  let chamadasToast = 0
  let chamadasLista = 0
  const respostas = listas ?? [{ data: { providers: provedores, default: {} } }]
  const client = {
    session: {
      // Erro HTTP no SDK: {error, request, response}, sem data e sem rejeitar.
      get: async () => (sessaoComErro
        ? { error: { name: "NotFoundError" }, request: {}, response: {} }
        : { data: { id: "s", ...(filha ? { parentID: "pai" } : {}) } }),
      messages: async () => ({ data: atuais }),
    },
    config: { providers: async () => respostas[Math.min(chamadasLista++, respostas.length - 1)] },
    tui: {
      showToast: async ({ body }) => {
        chamadasToast++
        if (falhaToast) throw new Error("tui indisponivel")
        toasts.push(body)
        return { data: true }
      },
    },
  }
  const hooks = await AvisoCache({ client, directory, worktree: directory })
  return {
    toasts,
    chamadas: () => chamadasToast,
    chamadasLista: () => chamadasLista,
    async idle(msgs) {
      atuais = msgs
      const antes = toasts.length
      await hooks.event({ event: { type: "session.idle", properties: { sessionID: "s" } } })
      return toasts.slice(antes)
    },
  }
}

let passou = 0
const falhas = []
function confere(nome, ok, detalhe = "") {
  if (ok) passou++
  else falhas.push(`${nome}${detalhe ? `\n       ${detalhe}` : ""}`)
}
const igual = (nome, obtido, esperado) =>
  confere(nome, obtido === esperado, `esperado: ${JSON.stringify(esperado)}\n       obtido:   ${JSON.stringify(obtido)}`)

// (a) Claude, prazo fixo: o horario sai do inicio do ULTIMO pedido, nao do fim da resposta.
// Passo 1 grava o cache e a ferramenta termina em 10:00:30; o passo 2 pede ali. A resposta so completa
// em 10:03:10. Vencimento: 10:00:30 + 5 min = 10:05, nao 10:08.
{
  const s = await sessao()
  const msgs = [usuario(T), resposta({
    created: T, completed: T + 3 * MIN + 10_000, prov: "anthropic", modelo: "claude-sonnet",
    passos: [{ tokens: tk(100, 0, 50_000), fim: T + 30_000 }, { tokens: tk(200, 50_000, 100) }],
  })]
  const [toast] = await s.idle(msgs)
  igual("(a) Claude com prazo fixo",
    toast?.message,
    "Cache ativo até 10:05. Depois desse horário, use /new: outra mensagem faria o agente reler todo o contexto (50 mil tokens, ~US$ 0,19).")
  igual("(a) variante e duracao", `${toast?.variant}/${toast?.duration}`, "info/15000")
  console.log(`  toast (a): ${toast?.message}`)
}

// (b) OpenAI com cache: sem horario, so o que custa se cair.
{
  const s = await sessao()
  const m1 = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(40_000) }] })]
  const r1 = await s.idle(m1)
  igual("(b) primeira resposta OpenAI sem leitura: nada", r1.length, 0)
  const m2 = [...m1, usuario(T + 2 * MIN), resposta({ created: T + 2 * MIN, completed: T + 3 * MIN, passos: [{ tokens: tk(2000, 38_000) }] })]
  const [toast] = await s.idle(m2)
  igual("(b) OpenAI com cache",
    toast?.message,
    "Contexto de 40 mil tokens, 95% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem custa ~US$ 0,10 em vez de ~US$ 0,01.")
  console.log(`  toast (b): ${toast?.message}`)
}

// (c) DeepSeek com cache.
{
  const s = await sessao()
  const [toast] = await s.idle([usuario(T), resposta({
    created: T, completed: T + MIN, prov: "deepseek", modelo: "deepseek-chat", passos: [{ tokens: tk(20_000, 180_000) }],
  })])
  igual("(c) DeepSeek com cache",
    toast?.message,
    "Contexto de 200 mil tokens, 90% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem custa ~US$ 0,05 em vez de ~US$ 0,01.")
  confere("(c) sem horario", !/até \d\d:\d\d/.test(toast?.message ?? ""))
}

// (d) Conversa sem cache depois de alguns pedidos: (C). A primeira resposta, e as duas primeiras, nao.
{
  const s = await sessao()
  let msgs = []
  const turno = (i) => {
    const c = T + i * 2 * MIN
    msgs = [...msgs, usuario(c), resposta({ created: c, completed: c + MIN, passos: [{ tokens: tk(20_000) }] })]
    return s.idle(msgs)
  }
  igual("(d) primeira resposta: sem (C)", (await turno(0)).length, 0)
  igual("(d) segunda resposta: ainda sem (C)", (await turno(1)).length, 0)
  const [toast] = await turno(2)
  igual("(d) terceira resposta: (C)",
    toast?.message,
    "Sem cache nesta conversa: cada mensagem relê os 20 mil tokens do contexto (~US$ 0,05 por mensagem).")
  igual("(d) variante de (C)", toast?.variant, "warning")
}

// (e) e (f) Pausa. Resposta 1 sem leitura (gravou nada, OpenAI), resposta 2 leu 38 mil, e a 3 volta depois
// de uma pausa. Em (e) o primeiro pedido da 3 nao leu nada (cache perdido) e o segundo leu; em (f) ja leu.
async function pausa(perdeu) {
  const s = await sessao()
  const m1 = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(40_000) }] })]
  await s.idle(m1)
  const m2 = [...m1, usuario(T + 2 * MIN), resposta({ created: T + 2 * MIN, completed: T + 3 * MIN, passos: [{ tokens: tk(2000, 38_000) }] })]
  await s.idle(m2)
  const volta = T + 3 * MIN + 12 * MIN
  const primeiro = perdeu ? tk(41_000) : tk(1000, 40_000)
  const m3 = [...m2, usuario(volta), resposta({
    created: volta, completed: volta + 2 * MIN,
    passos: [{ tokens: primeiro, fim: volta + 30_000 }, { tokens: tk(500, 41_000) }],
  })]
  return s.idle(m3)
}
{
  const toasts = await pausa(true)
  igual("(e) um toast com as duas linhas", toasts.length, 1)
  igual("(e) pausa que perdeu o cache: (D) e depois a linha da vez",
    toasts[0]?.message,
    "A pausa de 12 min perdeu o cache: esta resposta releu 40 mil tokens sem desconto (~US$ 0,09 a mais).\n"
    + "Contexto de 41 mil tokens, 99% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem custa ~US$ 0,10 em vez de ~US$ 0,01.")
  igual("(e) variante", toasts[0]?.variant, "warning")
  console.log(`  toast (e): ${JSON.stringify(toasts[0]?.message)}`)
}
{
  const toasts = await pausa(false)
  confere("(f) pausa que manteve o cache: sem (D)", toasts.length === 1 && !toasts[0].message.includes("perdeu o cache"), JSON.stringify(toasts))
  igual("(f) so a linha da vez", toasts[0]?.message.startsWith("Contexto de 41 mil tokens"), true)
}

// (g) Modelo sem preco: as frases saem sem a parte de dinheiro.
{
  const s = await sessao()
  const [b] = await s.idle([usuario(T), resposta({
    created: T, completed: T + MIN, prov: "outro", modelo: "sem-preco", passos: [{ tokens: tk(2000, 38_000) }],
  })])
  igual("(g) B sem preco",
    b?.message,
    "Contexto de 40 mil tokens, 95% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem relê todo o contexto.")
  const s2 = await sessao()
  const [a] = await s2.idle([usuario(T), resposta({
    created: T, completed: T + MIN, prov: "anthropic", modelo: "claude-novo", passos: [{ tokens: tk(100, 0, 50_000) }],
  })])
  igual("(g) A sem preco",
    a?.message,
    "Cache ativo até 10:05. Depois desse horário, use /new: outra mensagem faria o agente reler todo o contexto (50 mil tokens).")
}

// (h) Sessao filha (subagente): nada.
{
  const s = await sessao({ filha: true })
  const r = await s.idle([usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })])
  igual("(h) sessao filha: sem toast", r.length + s.chamadas(), 0)
}

// (i) showToast que lanca erro, e client que lanca: o plugin nao lanca.
{
  const s = await sessao({ falhaToast: true })
  let lancou = false
  try {
    await s.idle([usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })])
  } catch {
    lancou = true
  }
  igual("(i) showToast com erro: o plugin nao lanca", lancou, false)
  igual("(i) o toast foi tentado", s.chamadas(), 1)
  const hooks = await AvisoCache({ client: { session: { get: async () => { throw new Error("fora do ar") } } } })
  lancou = false
  try {
    await hooks.event({ event: { type: "session.idle", properties: { sessionID: "s" } } })
  } catch {
    lancou = true
  }
  igual("(i) client com erro: o plugin nao lanca", lancou, false)
}

// (j) Resposta de varios passos: o contexto e o do ULTIMO passo (30 mil), nao a soma dos passos (40 mil).
{
  const s = await sessao()
  const [toast] = await s.idle([usuario(T), resposta({
    created: T, completed: T + 2 * MIN,
    passos: [{ tokens: tk(10_000), fim: T + 20_000 }, { tokens: tk(1000, 29_000) }],
  })])
  igual("(j) contexto do ultimo passo",
    toast?.message,
    "Contexto de 30 mil tokens, 97% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem custa ~US$ 0,08 em vez de ~US$ 0,01.")
}

// (k) Uso nao gravado: mensagem com tokens zerados e sem partes com dado = sem toast nenhum, em qualquer
// provedor e mesmo depois de varias respostas (zerado nao e "sem cache"). Com tokens so nas partes, vale a parte.
{
  const s = await sessao()
  let msgs = []
  let total = 0
  for (let i = 0; i < 4; i++) {
    const c = T + i * 2 * MIN
    msgs = [...msgs, usuario(c), resposta({ created: c, completed: c + MIN, prov: "anthropic", modelo: "claude-sonnet", passos: [{ tokens: tk(0) }] })]
    total += (await s.idle(msgs)).length
  }
  igual("(k) tokens zerados: nenhum toast", total, 0)

  const s2 = await sessao()
  const m = resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }], tokensMsg: tk(0) })
  const [toast] = await s2.idle([usuario(T), m])
  igual("(k) mensagem zerada, partes com dado: usa as partes", toast?.message.startsWith("Contexto de 40 mil tokens, 95%"), true)

  // Mensagem com dado e sem partes: vale o dado da mensagem.
  const s3 = await sessao()
  const sem = resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })
  sem.parts = []
  const [t3] = await s3.idle([usuario(T), sem])
  igual("(k) sem partes: usa o da mensagem", t3?.message.startsWith("Contexto de 40 mil tokens, 95%"), true)
}

// Abaixo do minimo cacheavel: a falta de leitura nao diz nada.
{
  const s = await sessao()
  let msgs = []
  let total = 0
  for (let i = 0; i < 4; i++) {
    const c = T + i * 2 * MIN
    msgs = [...msgs, usuario(c), resposta({ created: c, completed: c + MIN, passos: [{ tokens: tk(1500) }] })]
    total += (await s.idle(msgs)).length
  }
  igual("contexto abaixo do minimo cacheavel: nenhum toast", total, 0)
}

// ---- Achados do juiz (A a E) ----

// (A) session.get com erro HTTP devolve {error} sem data: nao da para saber se a sessao e filha, entao calar.
{
  const s = await sessao({ sessaoComErro: true })
  const r = await s.idle([usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })])
  igual("(A) session.get com erro: sem toast", r.length, 0)
}

// (B) Faixa de preco por contexto (cost.tiers): 150 mil passa da faixa de 100 mil, que custa input 5 e leitura 0,5.
{
  const s = await sessao()
  const [toast] = await s.idle([usuario(T), resposta({
    created: T, completed: T + MIN, prov: "faixas", modelo: "grande", passos: [{ tokens: tk(10_000, 140_000) }],
  })])
  igual("(B) preco pela faixa de contexto",
    toast?.message,
    "Contexto de 150 mil tokens, 93% lido do cache. Este provedor não garante prazo para o cache: se ele cair, a próxima mensagem custa ~US$ 0,75 em vez de ~US$ 0,08.")
}

// (C) Modelo local, sem preco de leitura de cache: ele reaproveita o KV sem informar cache.read, entao
// leitura zero nao prova "sem cache".
{
  const s = await sessao()
  let msgs = []
  let total = 0
  for (let i = 0; i < 4; i++) {
    const c = T + i * 2 * MIN
    msgs = [...msgs, usuario(c), resposta({ created: c, completed: c + MIN, prov: "local", modelo: "llama", passos: [{ tokens: tk(20_000) }] })]
    total += (await s.idle(msgs)).length
  }
  igual("(C) preco de leitura 0: nunca diz 'sem cache'", total, 0)
}

// (D) Pausa em que o contexto encolhe (compactacao, /undo). Contexto anterior: 100 mil, lido.
async function aposPausa(primeiro) {
  const s = await sessao()
  const m1 = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(100_000) }] })]
  await s.idle(m1)
  const m2 = [...m1, usuario(T + 2 * MIN), resposta({ created: T + 2 * MIN, completed: T + 3 * MIN, passos: [{ tokens: tk(2000, 98_000) }] })]
  await s.idle(m2)
  const volta = T + 15 * MIN
  return s.idle([...m2, usuario(volta), resposta({ created: volta, completed: volta + MIN, passos: [{ tokens: primeiro }] })])
}
{
  // Encolheu para 30%: nao e cache perdido, e contexto menor.
  igual("(D) contexto encolheu muito: sem (D)", (await aposPausa(tk(30_000))).length, 0)
  // Encolheu para 60% e nao leu nada: perdeu so o que coube no contexto novo (60 mil, nao 100 mil).
  const [toast] = await aposPausa(tk(60_000))
  igual("(D) encolheu pouco: perdidos contra o menor contexto",
    toast?.message,
    "A pausa de 12 min perdeu o cache: esta resposta releu 60 mil tokens sem desconto (~US$ 0,14 a mais).")
}

// (E) Precos memorizados.
{
  // Primeira resposta da API de provedores e erro (sem data): nao fica preso, a seguinte busca de novo.
  const s = await sessao({ listas: [{ error: { name: "x" }, request: {}, response: {} }, { data: { providers: PROVEDORES, default: {} } }] })
  const m1 = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })]
  await s.idle(m1)
  const [toast] = await s.idle([...m1, usuario(T + 2 * MIN), resposta({ created: T + 2 * MIN, completed: T + 3 * MIN, passos: [{ tokens: tk(2000, 38_000) }] })])
  confere("(E) lista com erro nao fica presa", /~US\$ 0,10 em vez de ~US\$ 0,01/.test(toast?.message ?? ""), JSON.stringify(toast?.message))
}
{
  // Lista guardada sem o provedor (um /connect depois): busca de novo, uma vez.
  const antes = PROVEDORES.filter((p) => p.id === "anthropic")
  const s = await sessao({ listas: [{ data: { providers: antes, default: {} } }, { data: { providers: PROVEDORES, default: {} } }] })
  const m1 = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(1000) }] })]
  await s.idle(m1) // abaixo do minimo: sem toast, mas ja consulta os precos
  const [toast] = await s.idle([...m1, usuario(T + 2 * MIN), resposta({ created: T + 2 * MIN, completed: T + 3 * MIN, passos: [{ tokens: tk(2000, 38_000) }] })])
  confere("(E) provedor novo apos /connect e achado", /~US\$ 0,10 em vez de ~US\$ 0,01/.test(toast?.message ?? ""), JSON.stringify(toast?.message))
  // Modelo que nunca existe: a busca extra acontece uma vez so por modelo.
  const s2 = await sessao()
  let msgs = []
  for (let i = 0; i < 3; i++) {
    const c = T + i * 2 * MIN
    msgs = [...msgs, usuario(c), resposta({ created: c, completed: c + MIN, prov: "nada", modelo: "nunca", passos: [{ tokens: tk(2000, 38_000) }] })]
    await s2.idle(msgs)
  }
  igual("(E) modelo ausente: lista buscada 2 vezes no total (1a + 1 retentativa)", s2.chamadasLista(), 2)
}

// Instalacao pela metade (kit.json sem produto.md): nenhum toast; com o produto.md, o aviso de sempre.
{
  const raiz = mkdtempSync(join(tmpdir(), "aviso-cache-"))
  try {
    mkdirSync(join(raiz, "spec", "_fontes"), { recursive: true })
    writeFileSync(join(raiz, "spec", "_fontes", "kit.json"), "{}")
    const msgs = [usuario(T), resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })]
    const s = await sessao({ directory: raiz })
    igual("instalacao pela metade: nenhum toast", (await s.idle(msgs)).length, 0)
    writeFileSync(join(raiz, "spec", "produto.md"), "# Produto\n")
    igual("instalacao terminada: o toast da mesma resposta sai", (await s.idle(msgs)).length, 1)
  } finally {
    rmSync(raiz, { recursive: true, force: true })
  }
}

// A conversa que comeca pela frase do instalador e a da instalacao: nenhum toast nela.
{
  const toasts = async (...pedidos) => {
    const perguntas = pedidos.map((partes) => ({ ...usuario(T), parts: partes }))
    const s = await sessao()
    return (await s.idle([...perguntas, resposta({ created: T, completed: T + MIN, passos: [{ tokens: tk(2000, 38_000) }] })])).length
  }
  const texto = (t, extra = {}) => ({ type: "text", text: t, ...extra })
  const FRASE = "continue a instalação do prumo"
  const COMPLETA = "Continue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga."
  igual("conversa da instalacao: a frase curta", await toasts([texto(FRASE)]), 0)
  igual("conversa da instalacao: a curta sem o nome", await toasts([texto("continue a instalação")]), 0)
  igual("conversa da instalacao: maiusculas e sem acento", await toasts([texto("Continue a Instalacao do Prumo.")]), 0)
  igual("conversa da instalacao: com a pasta do kit", await toasts([texto(`${FRASE}. O kit está em /opt/kit`)]), 0)
  igual("conversa da instalacao: a completa", await toasts([texto(COMPLETA)]), 0)
  igual("conversa da instalacao: a publicada ate a 1.6.2, com o comando",
    await toasts([texto("Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@1.6.2 caminho")]), 0)
  igual("conversa da instalacao: a publicada ate a 1.6.2, com a pasta",
    await toasts([texto("Continue a instalação do ambiente de IA. O kit está em /opt/kit")]), 0)
  igual("conversa da instalacao: com exclamacao", await toasts([texto(`${FRASE}!`)]), 0)
  igual("conversa da instalacao: com por favor", await toasts([texto(`${FRASE}, por favor`)]), 0)
  igual("outro pedido junto: o toast sai",
    await toasts([texto(`${FRASE} e depois refatore o checkout`)]), 1)
  igual("a completa com outro pedido junto: o toast sai",
    await toasts([texto(`${COMPLETA} Depois apague o resto`)]), 1)
  igual("conversa da instalacao: parte sintetica antes nao conta",
    await toasts([texto("anexo", { synthetic: true }), texto(FRASE)]), 0)
  igual("sem a frase: o toast sai", await toasts([texto("faça X")]), 1)
  igual("outra instalacao: o toast sai", await toasts([texto("continue a instalação do redis")]), 1)
  igual("a frase so no segundo pedido: o toast sai", await toasts([texto("faça X")], [texto(FRASE)]), 1)
}

if (falhas.length) {
  for (const f of falhas) console.log(`FALHA  ${f}`)
  console.log(`aviso-cache: ${passou} verificacoes verdes, ${falhas.length} falharam`)
  process.exit(1)
}
console.log(`aviso-cache: ${passou} verificacoes verdes`)
