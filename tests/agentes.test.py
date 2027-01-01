#!/usr/bin/env python3
"""Harness dos agentes: a fonte única em manutencao/agentes/ gera as cópias de cada runtime, e nenhuma regra se perde.

Prova que a cópia de cada runtime bate com a fonte (sem cópia defasada nem sobrando), que as regras de
segurança estão nos dois runtimes, que o subagente de leitura é o de cada um, e que o gerador recusa
bloco mal fechado. Esta última checagem existe para o gerador poder falhar.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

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
conferir("a fonte produz 15 cópias: 8 do Claude e 7 do opencode", len(mapa) == 15)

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

# Tamanhos de tela (AC-4007): uma linha por tamanho no navegador, FAIL onde a página passa da tela, e a aba volta no fim.
QA_TELA = ler("pecas/spec/templates/qa.md")


def um_resultado_por_tamanho(texto):
    return "uma linha de resultado por tamanho" in texto


def passa_da_tela_e_fail(texto):
    return "passa da tela é FAIL" in texto.replace("`", "")


def aba_volta_ao_tamanho(texto):
    return "No fim, `emulate` sem `viewport`." in texto


for rt in gerar.RUNTIMES:
    conferir(f"um resultado por tamanho, {rt}: o navegador devolve uma linha por tamanho",
             um_resultado_por_tamanho(ler(f"pecas/{rt}/agents/navegador.md")))
conferir("passa da tela é FAIL: a QA manda FAIL no tamanho em que a página passa da tela", passa_da_tela_e_fail(QA_TELA))
conferir("a aba volta ao tamanho dela: a QA manda emulate sem viewport no fim", aba_volta_ao_tamanho(QA_TELA))


# O ponteiro: a fonte e as duas cópias do navegador mandam seguir a seção "Tamanhos de tela" da skill.
def aponta_tamanhos(texto):
    return 'seguir a seção "Tamanhos de tela" da skill' in texto


for caminho in ("manutencao/agentes/navegador.md", "pecas/claude/agents/navegador.md", "pecas/opencode/agents/navegador.md"):
    conferir(f"navegador, {caminho}: o item com tamanhos aponta para a seção Tamanhos de tela",
             aponta_tamanhos(ler(caminho)))
conferir("mutação: sem o ponteiro na fonte do navegador, a checagem reprova",
         not aponta_tamanhos(ler("manutencao/agentes/navegador.md").replace('seguir a seção "Tamanhos de tela" da skill', "")))
conferir("mutação: sem a linha por tamanho, o navegador não passa na checagem",
         not um_resultado_por_tamanho(ler("pecas/opencode/agents/navegador.md").replace("uma linha de resultado por tamanho", "")))
conferir("mutação: sem o FAIL do tamanho que passa da tela, a checagem reprova",
         not passa_da_tela_e_fail(QA_TELA.replace("`passa da tela` é `FAIL`", "")))
conferir("mutação: sem o emulate do fim, a aba não volta ao tamanho dela",
         not aba_volta_ao_tamanho(QA_TELA.replace("No fim, `emulate` sem `viewport`.", "")))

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


# Os juízes têm o formato do painel e o caso próprio em tests/juiz.test.py: as duas checagens abaixo pulam os dois.
JUIZES = ("juiz-forte", "juiz-medio")
EXECUTORES = [rel for rel in mapa if rel.split("/")[-1][:-3] not in JUIZES]

formato_ruim = []
for rel in EXECUTORES:
    nome = rel.split("/")[-1][:-3]
    campos = ("STATUS", "ACHADOS", "PROVA", "DESVIOS", "RESTA") if nome == "levantamento" else ("STATUS", "FEITO", "PROVA", "DESVIOS", "RESTA")
    secao = secao_retorno(ler("pecas/" + rel))
    if "15 linhas" not in secao or not campos_na_ordem(secao, campos):
        formato_ruim.append(rel)
conferir("formato: a seção ## Retorno tem 15 linhas e os campos na ordem (ACHADOS no levantamento): " + ", ".join(formato_ruim), not formato_ruim)

# Regras de execução (D4). a) nos 4 executores; b) só o pleno; c) o mecanico e o pleno.
sem_a = [rel for rel in EXECUTORES if "Nada fora do critério"not in ler("pecas/" + rel) or "vai a `RESTA`" not in ler("pecas/" + rel)]
conferir("regra a: as cópias trazem 'Nada fora do critério' e 'vai a `RESTA`': " + ", ".join(sem_a), not sem_a)

sem_b = [f"{r}/pleno" for r in gerar.RUNTIMES if "vira teste antes do código" not in ler(f"pecas/{r}/agents/pleno.md")]
conferir("regra b: o pleno, nos 2 runtimes, traz 'vira teste antes do código': " + ", ".join(sem_b), not sem_b)

sem_c = [f"{r}/{n}" for r in gerar.RUNTIMES for n in ("mecanico", "pleno") if "nunca o que prova" not in ler(f"pecas/{r}/agents/{n}.md")]
conferir("regra c: o mecanico e o pleno, nos 2 runtimes, trazem 'nunca o que prova': " + ", ".join(sem_c), not sem_c)

# Orçamento e busca (auditoria 091226): o teto de turnos encerra o agente sem relatório, então os 5 executores
# longos mandam parar a 90% do teto e entregar o parcial, com o teto do próprio cabeçalho; e ensinam a busca que passa.
TETO_CHAVE = {"claude": "maxTurns", "opencode": "steps"}


def teto_do_cabecalho(runtime, nome):
    m = re.search(rf"^{TETO_CHAVE[runtime]}: (\d+)$", ler(f"manutencao/agentes/frontmatter/{runtime}/{nome}.yml"), re.M)
    return int(m.group(1)) if m else None


def orcamento_ok(texto, teto):
    return (f"**Orçamento:** seu teto é de {teto} respostas" in texto and f"ao chegar a {int(teto * 0.9)} (90%)" in texto
            and "linha `Orçamento:`" in texto and "sem relatório" in texto and "`orçamento`" in texto)


def busca_ok(texto):
    return "**Busca que passa:**" in texto and "`git grep -n`" in texto and "`grep -rn --exclude-dir=.claude`" in texto


COM_ORCAMENTO = ("levantamento", "mecanico", "pleno", "etapa", "condutor")
sem_orc, sem_busca = [], []
for rt in gerar.RUNTIMES:
    for n in COM_ORCAMENTO:
        caminho = f"pecas/{rt}/agents/{n}.md"
        if not os.path.isfile(os.path.join(RAIZ, caminho)):
            continue
        texto = ler(caminho)
        teto = teto_do_cabecalho(rt, n)
        if teto is None or not orcamento_ok(texto, teto):
            sem_orc.append(f"{rt}/{n}")
        if not busca_ok(texto):
            sem_busca.append(f"{rt}/{n}")
conferir("orçamento: levantamento, mecanico, pleno, etapa e condutor mandam parar a 90% do teto do cabeçalho: " + ", ".join(sem_orc), not sem_orc)
conferir("busca: os mesmos cinco ensinam `git grep -n` e `grep -rn --exclude-dir=.claude`: " + ", ".join(sem_busca), not sem_busca)
conferir("mutação: o teto errado no corpo reprova o orçamento",
         not orcamento_ok(ler("pecas/claude/agents/mecanico.md").replace("teto é de 30 respostas", "teto é de 99 respostas"), 30))
conferir("mutação: sem a busca que passa, a checagem reprova", not busca_ok(ler("pecas/claude/agents/pleno.md").replace("`git grep -n`", "`grep`")))
conferir("o modelo de prompt da skill e o roteamento pedem a linha `Orçamento:`",
         "`Orçamento:`" in ler("pecas/spec/SKILL.md") and "`Orçamento:`" in ler("pecas/spec/templates/roteamento.md")
         and "devolve trabalho parcial" not in ler("pecas/spec/templates/roteamento.md"))
conferir("a operação barata ensina a busca na raiz por `git grep -n`", "Busca na raiz: `git grep -n`" in ler("pecas/spec/templates/operacao-barata.md"))

# A descida do pleno e a repetição que volta em RESTA sem subagente aninhado, nos dois runtimes (AC-704, itens 2 e j).
DESCIDA = "vai ao subagente `mecanico`, com o arquivo que você escreveu como template"
SEM_SUBAGENTE_ANINHADO = ("Onde o runtime não deixa subagente chamar subagente (no OpenCode, a profundidade é 1), "
                          "a repetição volta em `RESTA`, com o molde por arquivo:linha e a lista de arquivos, "
                          "e a etapa a manda ao `mecanico`.")


def desce_a_repeticao(t):
    return DESCIDA in t


def resta_com_o_molde_no_item_2(t):
    """A frase fica entre o item 2 e o item 3, como continuação do item 2."""
    i2, i3 = t.find("2. **Descer o que não pede julgamento.**"), t.find("3. **Reusar antes de criar:**")
    return SEM_SUBAGENTE_ANINHADO in t and -1 < i2 < t.find(SEM_SUBAGENTE_ANINHADO) < i3


PLENO = {rt: ler(f"pecas/{rt}/agents/pleno.md") for rt in gerar.RUNTIMES}
for rt in gerar.RUNTIMES:
    conferir(f"pleno {rt}: desce a repetição ao mecanico, com o arquivo como template", desce_a_repeticao(PLENO[rt]))
    conferir(f"pleno {rt}: sem subagente aninhado (RESTA no OpenCode), a repetição volta em RESTA com o molde",
             resta_com_o_molde_no_item_2(PLENO[rt]))

# cada checagem reprova o pleno sem a exigência
conferir("mutação: sem a descida ao mecanico, o pleno não desce a repetição",
         not desce_a_repeticao(PLENO["opencode"].replace(DESCIDA, "vai ao subagente `mecanico`")))
conferir("mutação: sem a frase de RESTA, a repetição não volta em RESTA",
         not resta_com_o_molde_no_item_2(PLENO["opencode"].replace(SEM_SUBAGENTE_ANINHADO, "")))
conferir("mutação: a frase de RESTA fora do item 2 não vale",
         not resta_com_o_molde_no_item_2(PLENO["opencode"].replace(SEM_SUBAGENTE_ANINHADO, "") + SEM_SUBAGENTE_ANINHADO + "\n"))

# O --help e o argumento desconhecido não gravam. A prova é por subprocesso numa cópia do kit com as saídas
# desatualizadas (uma alterada, uma apagada, uma sobrando): se o gerador gravasse, a cópia mudaria.
def foto(pasta):
    """{caminho relativo: bytes} de tudo na pasta, para provar que nada mudou."""
    saida = {}
    for d, _, fs in os.walk(pasta):
        for f in fs:
            with open(os.path.join(d, f), "rb") as g:
                saida[os.path.relpath(os.path.join(d, f), pasta)] = g.read()
    return saida


with tempfile.TemporaryDirectory() as tmp:
    kit = os.path.join(tmp, "kit")
    os.makedirs(os.path.join(kit, "manutencao"))
    shutil.copy(os.path.join(RAIZ, "manutencao", "gerar-agentes.py"), os.path.join(kit, "manutencao"))
    shutil.copytree(os.path.join(RAIZ, "manutencao", "agentes"), os.path.join(kit, "manutencao", "agentes"))
    for runtime in gerar.RUNTIMES:
        shutil.copytree(os.path.join(PECAS, runtime, "agents"), os.path.join(kit, "pecas", runtime, "agents"))
    copia = os.path.join(kit, "manutencao", "gerar-agentes.py")
    agentes_claude = os.path.join(kit, "pecas", "claude", "agents")
    with open(os.path.join(agentes_claude, "pleno.md"), "a", encoding="utf-8") as f:
        f.write("desatualizado\n")
    os.remove(os.path.join(agentes_claude, "mecanico.md"))
    with open(os.path.join(agentes_claude, "sobra.md"), "w", encoding="utf-8") as f:
        f.write("sem fonte\n")
    antes = foto(kit)

    def na_copia(*args):
        return subprocess.run([sys.executable, copia, *args], capture_output=True, text=True, cwd=tmp)

    def intacto():
        return foto(kit) == antes

    conferir("controle: a cópia está desatualizada e o --verificar sai 1 sem gravar",
             na_copia("--verificar").returncode == 1 and intacto())

    ajuda = [na_copia(*a) for a in (("--help",), ("-h",), ("--verificar", "--help"), ("--help", "--zzz"))]
    conferir("help-nao-grava: --help e -h saem 0, imprimem o uso e não gravam nada",
             all(p.returncode == 0 and "Uso, da raiz do kit:" in p.stdout and "--verificar" in p.stdout
                 and not any(l.startswith("gerado ") for l in p.stdout.splitlines()) and p.stderr == "" for p in ajuda) and intacto())

    recusas = [na_copia(*a) for a in (("--zzz",), ("zzz",), ("--verificar", "--zzz"), ("--conferir",))]
    conferir("argumento-desconhecido-sai-2: sai 2, diz o argumento e o uso, sem traceback e sem gravar",
             all(p.returncode == 2 and "argumento desconhecido" in p.stderr and "Uso, da raiz do kit:" in p.stderr
                 and "Traceback" not in p.stderr and p.stdout == "" for p in recusas) and intacto())

    gravou = na_copia().stdout.count("gerado ")
    os.remove(os.path.join(agentes_claude, "sobra.md"))  # o gerador grava, não apaga: a sobra é de quem edita
    conferir("as opções de hoje seguem: sem argumento grava as 15 saídas e o --verificar passa a sair 0",
             gravou == 15 and na_copia("--verificar").returncode == 0)

# D12: um corpo, dois agentes. Numa fonte temporária: o corpo juiz.md, sem cabeçalho, não gera saída, e juiz-forte e
# juiz-medio saem dele, cada um com o próprio cabeçalho por runtime. A fonte real não é tocada.
CORPO_JUIZ = (
    "# Juiz\n"
    "Corpo único.\n"
    "<!--so claude-->\nSó no Claude.\n<!--/so claude-->\n"
    "<!--so opencode-->\nSó no OpenCode.\n<!--/so opencode-->\n"
)
fonte_real = gerar.FONTE
with tempfile.TemporaryDirectory() as tmp:
    try:
        gerar.FONTE = tmp
        for runtime in gerar.RUNTIMES:
            pasta = os.path.join(tmp, "frontmatter", runtime)
            os.makedirs(pasta)
            for nome, modelo in (("juiz-forte", "forte"), ("juiz-medio", "medio")):
                with open(os.path.join(pasta, nome + ".yml"), "w", encoding="utf-8") as f:
                    f.write(f"---\nname: {nome}\nmodel: {modelo}\n---\n")
        with open(os.path.join(tmp, "juiz.md"), "w", encoding="utf-8") as f:
            f.write(CORPO_JUIZ)
        mapa_juiz = gerar.saidas()
        sem_cabecalho = gerar.gerar("claude", "juiz") is None and gerar.gerar("opencode", "juiz") is None
    finally:
        gerar.FONTE = fonte_real

esperado = {f"{rt}/agents/{n}.md" for rt in gerar.RUNTIMES for n in ("juiz-forte", "juiz-medio")}
conferir("gerador: o corpo sem cabeçalho não gera saída", sem_cabecalho and set(mapa_juiz) == esperado)


def corpo_de(rt, nome):
    return mapa_juiz[f"{rt}/agents/{nome}.md"].split(gerar.NOTA)[1]


saiu_dois = set(mapa_juiz) == esperado
um_corpo = saiu_dois and all(
    corpo_de(rt, "juiz-forte") == corpo_de(rt, "juiz-medio") and "Corpo único." in corpo_de(rt, "juiz-forte")
    and ("Só no Claude." in corpo_de(rt, "juiz-forte")) == (rt == "claude")
    and ("Só no OpenCode." in corpo_de(rt, "juiz-forte")) == (rt == "opencode")
    and mapa_juiz[f"{rt}/agents/juiz-forte.md"].startswith("---\nname: juiz-forte\nmodel: forte\n---\n")
    and mapa_juiz[f"{rt}/agents/juiz-medio.md"].startswith("---\nname: juiz-medio\nmodel: medio\n---\n")
    for rt in gerar.RUNTIMES
)
conferir("gerador: um corpo compartilhado gera dois agentes", um_corpo)
conferir("gerador: a tabela CORPO_COMPARTILHADO é a da D12",
         gerar.CORPO_COMPARTILHADO == {"juiz-forte": "juiz", "juiz-medio": "juiz"})

print(f"agentes: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
