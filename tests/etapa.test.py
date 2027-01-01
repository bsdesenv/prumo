#!/usr/bin/env python3
"""A peça `etapa` existe nos dois runtimes, entra no manifesto e no papel principal (AC-605, D2 e D8 de 041226-4).

Prova que a fonte única (manutencao/agentes/etapa.md e os dois cabeçalhos) gera a peça para o Claude Code e
para o OpenCode, que o maquina.json a registra com as lacunas dela, que o instalador a põe no papel
principal, e que o texto da peça traz o contrato da etapa: o formato de retorno com `limite`, a retomada
pela linha `retomar`, o que fazer com a árvore suja, a espera dos retornos antes de fechar, o portão por
script e o commit por tarefa. No OpenCode a peça é `mode: all`: o aninhamento vem desligado (subagent_depth
1) e cada etapa roda por `opencode run --agent etapa`, que recusa agente `subagent`. Cada checagem roda
também sobre um texto sem a exigência, e tem de reprovar: é o que faz o caso poder falhar.
"""
import importlib.util
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)

spec = importlib.util.spec_from_file_location("gerar_agentes", os.path.join(RAIZ, "manutencao", "gerar-agentes.py"))
gerar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gerar)
from instalador import modelos  # noqa: E402

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(rel):
    """O arquivo pelo caminho a partir da raiz do kit, ou vazio se não existe."""
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def cabecalho(texto):
    """O bloco entre os --- do começo."""
    return texto.split("\n---\n", 1)[0] if texto.startswith("---\n") else ""


def retorno_com_limite(t):
    return "STATUS: concluído | bloqueado | limite" in t


def retoma_pela_linha(t):
    """A retomada lê a linha `retomar` do validador e para entre tarefas ao bater o limite."""
    return ("linha `retomar`" in t and "entre tarefas" in t and "STATUS: limite" in t
            and re.search(r"cada tarefa é um commit", t) is not None)


def trata_arvore_suja(t):
    """Retomando com a árvore suja: confere pelo `escreve`, mantém o diff parcial, e o que é alheio fica intocado e nomeado em `RESTA`."""
    return ("árvore suja" in t and "git status --short" in t and "diff parcial" in t
            and re.search(r"fora de (?:todo|qualquer) `escreve`", t) is not None
            and "fica intocado e vai nomeado em `RESTA`" in t
            and re.search(r"Nunca `git checkout`", t) is not None
            and re.search(r"por caminho", t) is not None)


def espera_os_retornos(t):
    return re.search(r"espera[r]? (?:todos )?os retornos antes de fechar", t) is not None


def portao_por_script(t):
    return "verificar-entrega.sh" in t and "verificar-plano.sh" in t and "entrega verde" in t


def commit_por_tarefa(t):
    return re.search(r"um commit por tarefa", t) is not None and "T-NNN" in t and "`[concluida]`" in t


def so_para_em(t):
    """Para só em bloqueio, portão vermelho após nova tentativa, decisão do dono e limite de uso."""
    return (re.search(r"portão vermelho após nova tentativa", t) is not None
            and re.search(r"decisão do dono \(merge, tag, publicação, cota, direção\)", t) is not None
            and "limite de uso" in t)


def linha_da_spec(t):
    return "o que a spec precisa absorver" in t


def volta_no_mesmo_degrau(t):
    """Falha com defeito provado e local ganha uma volta no mesmo degrau, com o defeito."""
    return "defeito provado e local" in t and "ganha uma volta no mesmo degrau, com o defeito" in t


def sobe_ao_pleno(t):
    """A subida chama o pleno com o defeito e o diff parcial, pela regra de 1 strike; o item 13 só sobe pelo item 9."""
    return ("chama o `pleno` com o defeito e o diff parcial, que fica na árvore" in t
            and "pela regra de 1 strike de `spec/roteamento.md`" in t
            and "Chamar outra `etapa`, nunca; subir a tarefa, só pelo item 9." in t)


def teto_sobe_a_tarefa(t):
    """Na segunda falha, ou no teto de turnos, a etapa sobe a tarefa."""
    return "Na segunda falha, ou no teto de turnos, a etapa sobe a tarefa" in t


def pleno_que_falha_bloqueia(t):
    return "O `pleno` que falha leva a `STATUS: bloqueado`, e as outras tarefas não mexem no arquivo dela." in t


SUBIDAS = "SUBIDAS: tarefa, de onde, para onde e motivo, uma por linha, ou `nenhuma`"


def item_9(t):
    """O item 9 (Falha e subida) do corpo da peça, numa linha só ('' se não existe)."""
    for l in t.splitlines():
        if l.startswith("9. **Falha e subida:**"):
            return l
    return ""


def decidir_no_item_9(t):
    """O item 9 exige a linha `Decidir:` com o defeito: sem ela, o trava-pleno devolve a tarefa ao mecanico."""
    i = item_9(t)
    return ("a linha `Decidir:` nomeando o defeito a resolver" in i
            and "sem ela, o `trava-pleno` devolve a tarefa ao `mecanico`" in i)


def repeticao_no_item_9(t):
    """No fim do item 9: a repetição que o pleno devolve em RESTA, com o molde e a lista, vai ao mecanico."""
    return item_9(t).endswith("A repetição que o `pleno` devolver em `RESTA`, com o molde por arquivo:linha "
                              "e a lista de arquivos, a etapa a manda ao `mecanico`.")


def secao_retorno(t):
    """O texto da seção ## Retorno, até o próximo título ('' se não existe)."""
    if "\n## Retorno\n" not in t:
        return ""
    return t.split("\n## Retorno\n", 1)[1].split("\n## ", 1)[0]


def subidas_no_retorno(t):
    """O retorno traz `SUBIDAS:` depois de `DESVIOS:` e antes de `RESTA:`."""
    s = secao_retorno(t)
    if SUBIDAS not in s:
        return False
    d, sb, r = s.find("DESVIOS:"), s.find(SUBIDAS), s.find("RESTA:")
    return -1 < d < sb < r


OUTRA = "OUTRA FRENTE: id do comunicado, destino e arquivo:linha, um por linha, ou `nenhuma`"


def outra_frente_no_retorno(t):
    """O retorno traz `OUTRA FRENTE:` depois de `SUBIDAS:` e antes de `RESTA:` (D16, item 6)."""
    s = secao_retorno(t)
    if OUTRA not in s:
        return False
    sb, o, r = s.find(SUBIDAS), s.find(OUTRA), s.find("RESTA:")
    return -1 < sb < o < r


def linha_do_retorno(t, rotulo):
    """A linha do retorno que começa pelo rótulo ('' se não existe)."""
    return next((l for l in secao_retorno(t).splitlines() if l.startswith(rotulo)), "")


def outra_frente_todo_achado(t):
    """O OUTRA FRENTE lista todo achado de outra frente, bloqueie ou não, e não só o que bloqueia (D17, AC-943)."""
    return "lista todo achado que toca arquivo, contrato ou regra de outra frente, bloqueie ou não" in t


def comunica_o_achado(t):
    """O achado vai ao comunicar, com a frente pelo dono (`frentes.sh dono`), no commit da tarefa que o achou (D6b)."""
    return ("sh spec/_fontes/frentes.sh dono <arquivo>" in t and "frentes.sh comunicar <frente> <texto>" in t
            and "no commit da tarefa que a achou" in t)


def comunicados_no_comeco(t):
    """A etapa lê `frentes.sh comunicados` no começo, depois do rebase (D6c)."""
    return "frentes.sh comunicados" in t and "depois do rebase" in t


def ci_no_prova(t):
    """A linha `ci:` do frentes.sh entra no PROVA, sem omitir sem gh (pulado), sem run nem sem conferência (D16, D22)."""
    p = linha_do_retorno(t, "PROVA:")
    return ("a linha `ci:`" in p and "sem gh (pulado)" in p and "sem run" in p and "sem conferência (<erro>)" in p)


def ci_vermelho_correcao_passa(t):
    """CI vermelho vira primeiro uma tarefa de correção; o push que a leva passa com o portão local verde, mesmo com o CI anterior vermelho (D7)."""
    return ("**CI vermelho** vira primeiro uma tarefa de correção" in t
            and "o push que a leva passa com o portão local verde, mesmo com o CI anterior vermelho, em qualquer projeto" in t)


def ci_pendente_espera(t):
    """Pendente espera por `ci --esperar --longo`: uma chamada em segundo plano no Claude Code, `CI pendente`; com uma frente, sem espera (D7, AC-929, T-4006)."""
    return ("frentes.sh ci --esperar" in t and "`CI pendente`" in t and "ci: pendente (sem espera)" in t
            and (("--longo" in t and "run_in_background" in t) or ("9 minutos" in t and "somar 2 horas" in t)))


def faixa_antes_do_push(t):
    """A faixa roda antes de cada push da etapa (AC-924, D13)."""
    return "antes de cada `git push` da etapa" in t and "frentes.sh faixa" in t


PECA = {rt: ler(f"pecas/{rt}/agents/etapa.md") for rt in ("claude", "opencode")}

# --- a fonte e a geração
conferir("a fonte do corpo existe", ler("manutencao/agentes/etapa.md") != "")
for rt in ("claude", "opencode"):
    conferir(f"{rt}: o cabeçalho da fonte existe", ler(f"manutencao/agentes/frontmatter/{rt}/etapa.yml") != "")
mapa = gerar.saidas()
for rt in ("claude", "opencode"):
    conferir(f"{rt}: o gerador produz a peça e ela bate com a fonte (regenerar não muda nada)",
             f"{rt}/agents/etapa.md" in mapa and PECA[rt] == mapa.get(f"{rt}/agents/etapa.md"))
    conferir(f"{rt}: o cabeçalho da peça é o da fonte",
             PECA[rt] != "" and PECA[rt].startswith(ler(f"manutencao/agentes/frontmatter/{rt}/etapa.yml")))

# --- o cabeçalho de cada runtime
cab_claude, cab_oc = cabecalho(PECA["claude"]), cabecalho(PECA["opencode"])
conferir("claude: name etapa, modelo do papel principal, e chama os workers pelo Agent",
         "name: etapa" in cab_claude and "model: <MODELO_PRINCIPAL>" in cab_claude
         and re.search(r"^tools:.*\bAgent\b", cab_claude, re.M) is not None)
conferir("opencode: mode all, para o `opencode run --agent etapa` aceitar a peça",
         re.search(r"^mode: all$", cab_oc, re.M) is not None)
conferir("opencode: modelo do papel principal e só desce a worker (mecanico, pleno, explore)",
         "model: <MODELO_PRINCIPAL>" in cab_oc and re.search(r'"\*": deny', cab_oc) is not None
         and all(re.search(rf"^    {w}: allow$", cab_oc, re.M) for w in ("mecanico", "pleno", "explore")))
conferir("mutação: mode subagent no opencode faria o `--agent etapa` cair no agente padrão",
         re.search(r"^mode: all$", cab_oc.replace("mode: all", "mode: subagent"), re.M) is None)

# --- o manifesto e o papel principal
manifesto = json.loads(ler("maquina.json"))
destinos = {e["destino"]: e for e in manifesto["instancias"]}
for rt, sinal in (("claude", "claude"), ("opencode", "opencode")):
    e = destinos.get(f".{rt}/agents/etapa.md", {})
    conferir(f"{rt}: o manifesto copia pecas/{rt}/agents/etapa.md para .{rt}/agents/etapa.md, no sinal {sinal}",
             e.get("origem") == f"pecas/{rt}/agents/etapa.md" and e.get("sinal") == sinal
             and e.get("executavel") is False and "opcional" not in e)
    conferir(f"{rt}: as lacunas do manifesto são as que a peça tem",
             set(e.get("lacunas", [])) == {"<NOME DO PROJETO>", "<MODELO_PRINCIPAL>"}
             and all(l in PECA[rt] for l in e.get("lacunas", [])))
    conferir(f"{rt}: o instalador dá à etapa o papel principal",
             modelos.AGENTES_POR_PAPEL[rt].get(f".{rt}/agents/etapa.md") == "principal")
revisao = {"revisao-fechamento": next((e for e in manifesto["pecas"] + manifesto["instancias"] if e["origem"].endswith("templates/revisao-fechamento.md")), {})}
conferir("o prompt da revisão por cláusula está no manifesto, em spec/_fontes/",
         revisao["revisao-fechamento"].get("destino") == "spec/_fontes/revisao-fechamento.md"
         and revisao["revisao-fechamento"].get("sinal") == "spec"
         and revisao["revisao-fechamento"].get("lacunas") == [])

# --- o contrato da etapa, nos dois runtimes
CONTRATO = (("o retorno traz STATUS: concluído | bloqueado | limite", retorno_com_limite),
            ("retoma pela linha `retomar` e para entre tarefas no limite", retoma_pela_linha),
            ("na retomada com árvore suja, confere pelo `escreve`, mantém o diff parcial e nomeia o alheio em `RESTA`",
             trata_arvore_suja),
            ("espera os retornos dos workers antes de fechar", espera_os_retornos),
            ("o portão é por script, e o `retomar` vem do validador", portao_por_script),
            ("um commit por tarefa, com o T-NNN e a tarefa `[concluida]`", commit_por_tarefa),
            ("para só em bloqueio, portão vermelho após nova tentativa, decisão do dono e limite", so_para_em),
            ("termina com a linha do que a spec precisa absorver", linha_da_spec),
            ("volta: falha com defeito provado e local ganha uma volta no mesmo degrau", volta_no_mesmo_degrau),
            ("subida: chama o pleno com o defeito e o diff parcial, e o item 13 só sobe pelo item 9", sobe_ao_pleno),
            ("teto: na segunda falha, ou no teto de turnos, a tarefa sobe", teto_sobe_a_tarefa),
            ("bloqueado: o pleno que falha leva STATUS: bloqueado", pleno_que_falha_bloqueia),
            ("SUBIDAS no retorno, entre DESVIOS e RESTA", subidas_no_retorno),
            ("subida: o item 9 exige a linha Decidir: com o defeito", decidir_no_item_9),
            ("subida: a repetição que o pleno devolve em RESTA vai ao mecanico, no fim do item 9", repeticao_no_item_9),
            ("OUTRA FRENTE no retorno, entre SUBIDAS e RESTA", outra_frente_no_retorno),
            ("outra-frente-todo-achado: o OUTRA FRENTE lista todo achado, bloqueie ou não", outra_frente_todo_achado),
            ("comunica-o-achado: o achado vai ao comunicar pela frente do dono, no commit da tarefa", comunica_o_achado),
            ("comunicados-no-comeco: a etapa lê o que chegou no começo, depois do rebase", comunicados_no_comeco),
            ("ci-no-prova: a linha ci: entra no PROVA, sem omitir sem gh, sem run e sem conferência", ci_no_prova),
            ("ci-vermelho-correcao-passa: CI vermelho vira tarefa de correção, e o push que a leva passa com o portão verde", ci_vermelho_correcao_passa),
            ("ci-pendente-espera: ci --esperar --longo numa chamada em segundo plano, e CI pendente", ci_pendente_espera),
            ("faixa-antes-do-push: a faixa roda antes de cada push da etapa", faixa_antes_do_push))
for rt in ("claude", "opencode"):
    for nome, teste in CONTRATO:
        conferir(f"{rt}: {nome}", teste(PECA[rt]))

# --- cada checagem reprova o texto sem a exigência
base = PECA["claude"]
conferir("mutação: sem `limite` no retorno, o formato não vale",
         not retorno_com_limite(base.replace("STATUS: concluído | bloqueado | limite", "STATUS: concluído | bloqueado")))
conferir("mutação: sem a linha `retomar`, a retomada não vale", not retoma_pela_linha(base.replace("linha `retomar`", "linha")))
conferir("mutação: sem parar entre tarefas, a retomada não vale", not retoma_pela_linha(base.replace("entre tarefas", "a qualquer hora")))
conferir("mutação: sem o `git status --short`, a árvore suja não vale",
         not trata_arvore_suja(base.replace("git status --short", "git status")))
conferir("mutação: sem manter o diff parcial, a árvore suja não vale",
         not trata_arvore_suja(base.replace("diff parcial", "diff")))
conferir("mutação: sem bloquear o arquivo fora do `escreve`, a árvore suja não vale",
         not trata_arvore_suja(re.sub(r"fora de (todo|qualquer) `escreve`", "dentro", base)))
conferir("mutação: sem a proibição do `git checkout`, a árvore suja não vale",
         not trata_arvore_suja(base.replace("Nunca `git checkout`", "Pode `git checkout`")))
conferir("mutação: sem esperar os retornos, o fechamento não vale",
         not espera_os_retornos(re.sub(r"espera[r]? (todos )?os retornos antes de fechar", "fecha", base)))
conferir("mutação: sem o validador, o portão não vale", not portao_por_script(base.replace("verificar-plano.sh", "x")))
conferir("mutação: sem o T-NNN, o commit não vale", not commit_por_tarefa(base.replace("T-NNN", "")))
conferir("mutação: sem o limite de uso, a parada não vale", not so_para_em(base.replace("limite de uso", "cansaço")))
conferir("mutação: sem a linha da spec, o fim não vale", not linha_da_spec(base.replace("o que a spec precisa absorver", "")))
conferir("mutação: sem a volta no mesmo degrau, a falha sobe de imediato",
         not volta_no_mesmo_degrau(base.replace("ganha uma volta no mesmo degrau, com o defeito", "sobe de imediato")))
conferir("mutação: sem o defeito provado e local, a volta vale para qualquer falha",
         not volta_no_mesmo_degrau(base.replace("defeito provado e local", "falha qualquer")))
conferir("mutação: sem o pleno com o defeito e o diff parcial, a subida não vale",
         not sobe_ao_pleno(base.replace("chama o `pleno` com o defeito e o diff parcial", "chama o `mecanico`")))
conferir("mutação: sem o item 13 só pelo item 9, a subida avulsa não vale",
         not sobe_ao_pleno(base.replace("subir a tarefa, só pelo item 9.", "subir a tarefa.")))
conferir("mutação: sem o teto de turnos, o teto não vale",
         not teto_sobe_a_tarefa(base.replace("Na segunda falha, ou no teto de turnos", "Na segunda falha")))
conferir("mutação: sem o bloqueado do pleno, a falha dele não vale",
         not pleno_que_falha_bloqueia(base.replace("leva a `STATUS: bloqueado`", "para")))
conferir("mutação: sem a linha SUBIDAS, o retorno não vale", not subidas_no_retorno(base.replace(SUBIDAS + "\n", "")))
conferir("mutação: SUBIDAS depois de RESTA, a ordem não vale",
         not subidas_no_retorno(re.sub(r"(RESTA: [^\n]*\n)", r"\1" + SUBIDAS + "\n", base.replace(SUBIDAS + "\n", ""), count=1)))
conferir("mutação: sem a linha Decidir: na subida, o item 9 não exige o pleno com o defeito",
         not decidir_no_item_9(base.replace("a linha `Decidir:` nomeando o defeito a resolver", "a linha de contexto")))
conferir("mutação: sem o motivo do trava-pleno, o item 9 não explica a linha Decidir:",
         not decidir_no_item_9(base.replace("devolve a tarefa ao `mecanico`", "devolve a tarefa")))
conferir("mutação: sem a repetição ao mecanico no fim do item 9, a repetição não vale",
         not repeticao_no_item_9(base.replace("a etapa a manda ao `mecanico`.", "a etapa a reescreve.")))
conferir("mutação: a repetição fora do fim do item 9 não vale",
         not repeticao_no_item_9(base.replace("a etapa a manda ao `mecanico`.", "a etapa a manda ao `mecanico`. Fim.")))

# --- as frentes: o OUTRA FRENTE, o comunicar, o CI e a faixa (cada checagem reprova o texto sem a exigência)
conferir("mutação: sem a linha OUTRA FRENTE, o retorno não vale",
         not outra_frente_no_retorno(base.replace(OUTRA + "\n", "")))
conferir("mutação: OUTRA FRENTE depois de RESTA, a ordem não vale",
         not outra_frente_no_retorno(re.sub(r"(RESTA: [^\n]*\n)", r"\1" + OUTRA + "\n", base.replace(OUTRA + "\n", ""), count=1)))
conferir("mutação: OUTRA FRENTE só do que bloqueia, o achado de fora não vale",
         not outra_frente_todo_achado(base.replace("lista todo achado", "lista só o que bloqueia")))
conferir("mutação: sem o comunicar, o achado não vale",
         not comunica_o_achado(base.replace("frentes.sh comunicar <frente> <texto>", "comunique")))
conferir("mutação: sem o comunicados no começo, a leitura não vale",
         not comunicados_no_comeco(base.replace("frentes.sh comunicados", "frentes.sh lidos")))
conferir("mutação: sem a linha ci: no PROVA, o CI não vale", not ci_no_prova(base.replace("a linha `ci:`", "a linha")))
conferir("mutação: sem o push com o CI anterior vermelho, a correção não vale",
         not ci_vermelho_correcao_passa(base.replace("mesmo com o CI anterior vermelho", "")))
conferir("mutação: sem o `--longo` nem o teto de 2 horas, a espera não vale",
         not ci_pendente_espera(base.replace("--longo", "").replace("somar 2 horas", "")))
conferir("mutação: sem a faixa antes do push, o push não vale",
         not faixa_antes_do_push(base.replace("antes de cada `git push` da etapa", "")))

# --- o roteiro de atualização: a etapa no manifesto que o atualizar lê, na tabela de executores e nas lacunas
ROTEIRO = ler("ATUALIZAR.md")


def lista_a_mao(t):
    """Os destinos que o roteiro lista à mão, no formato `"destino|descrição"` (a lista saiu: o atualizar a cobre)."""
    return set(re.findall(r'^\s*"([\w./-]+)\|[^"\n]*"\s*\\?$', t, re.M))


def manda_ler_a_saida(t):
    """Um parágrafo do roteiro diz que as instâncias que faltam saem do atualizar (`falta`, `voltou`, o maquina.json)."""
    return any("instâncias que faltam" in p and all(k in p for k in ("`atualizar.py`", "`maquina.json`", "`falta`",
                                                                     "`voltou`", "`--aplicar`"))
               for p in t.split("\n\n"))


def etapa_no_manifesto(m):
    """A etapa é instância do manifesto nos dois runtimes (cada um com o sinal dele), e o atualizar a traz quando falta."""
    sinais = {i["destino"]: i["sinal"] for i in m["instancias"]}
    return sinais.get(".claude/agents/etapa.md") == "claude" and sinais.get(".opencode/agents/etapa.md") == "opencode"


def roteiro_traz_a_etapa(t):
    """O roteiro manda ler a saída do atualizar, e não guarda lista à mão, que ficaria sem a etapa."""
    return manda_ler_a_saida(t) and not lista_a_mao(t)


def tabela_de_executores_nomeia_etapa(t):
    return any(l.startswith("| `.claude/agents/`") and "`etapa`" in l for l in t.splitlines())


def tabela_de_lacunas_tem_etapa(t):
    """A linha de lacunas dos agentes lista a etapa e o `<MODELO_PRINCIPAL>` dela (o papel principal)."""
    linhas = [l for l in t.splitlines() if l.startswith("| `.claude/agents/mecanico.md`")]
    return len(linhas) == 1 and "etapa.md" in linhas[0] and "<MODELO_PRINCIPAL>" in linhas[0]


CASOS_ROTEIRO = (
    ("maquina.json: `.claude/agents/etapa.md` e `.opencode/agents/etapa.md` são instâncias, e o atualizar as traz",
     etapa_no_manifesto(manifesto)),
    ("roteiro: manda ler a saída do atualizar, sem lista à mão que deixe a etapa de fora", roteiro_traz_a_etapa(ROTEIRO)),
    ("tabela de executores nomeia a `etapa`", tabela_de_executores_nomeia_etapa(ROTEIRO)),
    ("tabela de lacunas dos agentes: a etapa com `<MODELO_PRINCIPAL>`", tabela_de_lacunas_tem_etapa(ROTEIRO)),
)
for nome, ok in CASOS_ROTEIRO:
    conferir(f"ATUALIZAR.md, {nome}", ok)

# cada checagem reprova o roteiro sem a exigência
sem_a_etapa = {"instancias": [i for i in manifesto["instancias"] if not i["destino"].endswith("/agents/etapa.md")]}
conferir("mutação: sem a etapa nas instâncias do manifesto, o atualizar não a traz e o caso reprova",
         not etapa_no_manifesto(sem_a_etapa))
conferir("mutação: sem o parágrafo que manda ler a saída do atualizar, o roteiro não vale",
         not roteiro_traz_a_etapa(ROTEIRO.replace("instâncias que faltam", "x")))
conferir("mutação: uma lista à mão no roteiro, o roteiro não vale",
         not roteiro_traz_a_etapa(ROTEIRO + '\n  ".claude/agents/pleno.md|x" \\\n'))
conferir("mutação: sem a `etapa` na tabela de executores, a menção não vale",
         not tabela_de_executores_nomeia_etapa(ROTEIRO.replace("`etapa`", "`x`")))
conferir("mutação: sem a etapa na linha de lacunas, o papel principal não vale",
         not tabela_de_lacunas_tem_etapa("\n".join(
             l.replace("etapa.md", "") if l.startswith("| `.claude/agents/mecanico.md`") else l
             for l in ROTEIRO.splitlines())))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\netapa: peça nos dois runtimes, manifesto e contrato, ok")
