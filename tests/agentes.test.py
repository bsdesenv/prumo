#!/usr/bin/env python3
"""Harness dos agentes: a fonte única em manutencao/agentes/ gera as cópias de cada runtime, e nenhuma regra se perde.

Prova que a cópia de cada runtime bate com a fonte (sem cópia defasada nem sobrando), que as regras de
segurança estão nos dois runtimes, que o subagente de leitura é o de cada um, e que o gerador recusa
bloco mal fechado. Esta última checagem existe para o gerador poder falhar.
"""
import importlib.util
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PECAS = os.path.join(RAIZ, "pecas")  # as saídas do gerador: claude/agents/<nome>.md parte daqui

spec = importlib.util.spec_from_file_location("gerar_agentes", os.path.join(RAIZ, "manutencao", "gerar-agentes.py"))
gerar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gerar)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(rel):
    """O arquivo pelo caminho a partir da raiz do kit."""
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
        return f.read()


mapa = gerar.saidas()
conferir("a fonte produz 7 cópias: 4 do Claude e 3 do opencode", len(mapa) == 7)

defasadas = [rel for rel, texto in mapa.items() if not os.path.isfile(os.path.join(PECAS, rel)) or ler("pecas/" + rel) != texto]
conferir("cada cópia bate com a fonte (regenerar não muda nada): " + ", ".join(defasadas), not defasadas)

sobrando = []
for runtime in gerar.RUNTIMES:
    pasta = os.path.join(PECAS, runtime, "agents")
    for arquivo in os.listdir(pasta):
        if f"{runtime}/agents/{arquivo}" not in mapa:
            sobrando.append(f"{runtime}/agents/{arquivo}")
conferir("nenhuma cópia sobra sem fonte: " + ", ".join(sobrando), not sobrando)

restos = [rel for rel, texto in mapa.items() if "<!--so" in texto or "{{" in texto]
conferir("nenhum marcador de bloco ou placeholder sobra na cópia", not restos)

levantamento_so_claude = (not os.path.exists(os.path.join(RAIZ, "pecas", "opencode", "agents", "levantamento.md"))
                          and os.path.isfile(os.path.join(RAIZ, "pecas", "claude", "agents", "levantamento.md")))
conferir("levantamento existe só no Claude", levantamento_so_claude)

for runtime in gerar.RUNTIMES:
    for nome in ("mecanico", "pleno", "navegador"):
        cabecalho = ler(f"manutencao/agentes/frontmatter/{runtime}/{nome}.yml")
        conferir(f"{runtime}/{nome}: o cabeçalho do runtime é o de sempre",
                 ler(f"pecas/{runtime}/agents/{nome}.md").startswith(cabecalho))

# Regras de segurança do navegador: têm de estar nos dois runtimes, e o termo é o do QA.
for runtime in gerar.RUNTIMES:
    navegador = ler(f"pecas/{runtime}/agents/navegador.md")
    conferir(f"navegador {runtime}: nunca tenta logar, nem com senha salva",
             "Nunca tentar logar, nem com senha salva." in navegador)
    conferir(f"navegador {runtime}: não copia dado pessoal para o retorno",
             "Nunca copiar para o retorno** dado pessoal real" in navegador)
    conferir(f"navegador {runtime}: não muda dado", "**Não mudar dado:**" in navegador)
    conferir(f"navegador {runtime}: devolve PASS, FAIL ou BLOCKED, e não BLOQUEIO",
             "BLOCKED" in navegador and "BLOQUEIO" not in navegador)

# A condição da suíte do backend não pode sumir de nenhum runtime.
for runtime in gerar.RUNTIMES:
    conferir(f"mecanico {runtime}: a suíte do backend roda quando o critério de teste se aplicar",
             "quando o critério de teste de `spec/convencoes.md` se aplicar" in ler(f"pecas/{runtime}/agents/mecanico.md"))

# O subagente de leitura é o de cada runtime, e não o do outro.
conferir("pleno do Claude manda leitura grande ao levantamento",
         "vai ao `levantamento`" in ler("pecas/claude/agents/pleno.md") and "`explore`" not in ler("pecas/claude/agents/pleno.md"))
conferir("pleno do opencode manda leitura grande ao explore",
         "vai ao `explore`" in ler("pecas/opencode/agents/pleno.md") and "levantamento" not in ler("pecas/opencode/agents/pleno.md"))

# O gerador tem de recusar bloco mal fechado, senão a guarda acima nunca falharia.
ruins = {
    "bloco sem fechamento": "a\n<!--so claude-->\nb\n",
    "fechamento sem abertura": "a\n<!--/so opencode-->\n",
    "bloco dentro de outro": "<!--so claude-->\n<!--so opencode-->\nx\n<!--/so opencode-->\n<!--/so claude-->\n",
}
for nome, texto in ruins.items():
    try:
        gerar.corpo_do_runtime(texto, "claude", "teste")
        recusou = False
    except ValueError:
        recusou = True
    conferir(f"o gerador recusa {nome}", recusou)

# Retorno de formato fixo (D3), nos 7 executores gerados: até 15 linhas, campos nesta ordem.
def secao_retorno(texto):
    """O texto da seção ## Retorno, até o próximo título de seção ('' se não existe)."""
    if "\n## Retorno\n" not in texto:
        return ""
    return texto.split("\n## Retorno\n", 1)[1].split("\n## ", 1)[0]


def campos_na_ordem(texto, campos):
    pos = [texto.find(c + ":") for c in campos]
    return all(p >= 0 for p in pos) and pos == sorted(pos)


formato_ruim = []
for rel in mapa:
    nome = rel.split("/")[-1][:-3]
    campos = ("STATUS", "ACHADOS", "PROVA", "DESVIOS", "RESTA") if nome == "levantamento" else ("STATUS", "FEITO", "PROVA", "DESVIOS", "RESTA")
    secao = secao_retorno(ler("pecas/" + rel))
    if "15 linhas" not in secao or not campos_na_ordem(secao, campos):
        formato_ruim.append(rel)
conferir("formato: a seção ## Retorno tem 15 linhas e os campos na ordem (ACHADOS no levantamento): " + ", ".join(formato_ruim), not formato_ruim)

# Regras de execução (D4). a) nos 4 executores; b) só o pleno; c) o mecanico e o pleno.
sem_a = [rel for rel in mapa if "Nada fora do critério" not in ler("pecas/" + rel) or "vai a `RESTA`" not in ler("pecas/" + rel)]
conferir("regra a: as cópias trazem 'Nada fora do critério' e 'vai a `RESTA`': " + ", ".join(sem_a), not sem_a)

sem_b = [f"{r}/pleno" for r in gerar.RUNTIMES if "vira teste antes do código" not in ler(f"pecas/{r}/agents/pleno.md")]
conferir("regra b: o pleno, nos 2 runtimes, traz 'vira teste antes do código': " + ", ".join(sem_b), not sem_b)

sem_c = [f"{r}/{n}" for r in gerar.RUNTIMES for n in ("mecanico", "pleno") if "nunca o que prova" not in ler(f"pecas/{r}/agents/{n}.md")]
conferir("regra c: o mecanico e o pleno, nos 2 runtimes, trazem 'nunca o que prova': " + ", ".join(sem_c), not sem_c)

print(f"agentes: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
