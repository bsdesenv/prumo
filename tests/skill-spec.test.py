#!/usr/bin/env python3
"""A skill spec revisa por cláusula, manda o prompt da sessão citar a fonte e conduz a fase etapa por etapa (AC-604
e AC-605, D2, D4, D6 e D8 de 041226-4).

Prova, um caso por exigência, que a skill aponta o prompt pronto da revisão por cláusula, para o
`pleno`, com teto de turnos e formato fixo, e que o prompt pronto pede o teste que prova a cláusula e a
borda que ele não exercita, com arquivo:linha. Prova também que a skill manda o prompt da sessão citar a
fonte por arquivo:linha, sem colar o texto, e conferir com `grep` o nome citado. Cada checagem roda
também sobre um texto sem a exigência, e tem de reprovar: é o que faz o caso poder falhar.

O condutor (AC-605): a skill manda cada etapa à peça `etapa`, num contexto novo e sem `/clear`; confere por
script entre as etapas; para só nas paradas de D2; retoma pela linha `retomar` no limite (D8) e diz o que
fazer com a árvore suja. No OpenCode o aninhamento vem desligado (subagent_depth 1, medido no opencode 1.19.5),
então cada etapa roda por `opencode run --agent etapa`, e o caso cobra esse caminho.

As frentes entre devs (AC-608, D10 de 041226-4): a skill traz o combinado de git da frente, uma regra por
caso (branch, commit por tarefa verde, fim de etapa, frente 0, CHANGELOG, worktree, conflito), põe a frente 0
na `desenv` e traz os comunicados entre frentes (seção, escrita só no próprio arquivo, leitura depois do
rebase, lista do que não entra); o `roteamento.md` diz o worktree de cada frente e leva os mesmos comunicados.
O texto vai aos projetos: não cita o verificador do kit e usa "aviso" só como nome de hook.

O degrau pela pergunta (AC-703 a AC-705, T-703 de 041226-6): o roteamento traz a pergunta e a lista "Onde o leve
não basta"; o feature descreve o `decidir`, a `justificativa_pleno` e a linha `Roteamento:`; a SKILL dá o leve como
padrão, define arquivo vivo e conduz a falha com a volta de 1 strike, igual ao roteamento; a revisão de fechamento
pergunta a alternativa de cada tarefa do `pleno`.

A T-921 (AC-914, AC-940, AC-943, AC-944 e AC-953 de 051226-2): o arquivo vivo é o plano em execução, a sessão do dev
grava a frente, os comunicados são endereçados e trazem o commit, os ids e o `depois:` são regra da skill, e a pasta do
plano, a linha do id e o rodapé do hook estão descritos.

A T-922 (AC-908, AC-910, AC-911, AC-914, AC-924, AC-929, AC-942 e AC-951 de 051226-2): a sessão pesada chama a peça
`condutor` (D10) no lugar do subagente `etapa`, e o runtime que não aninha (a medida da T-901) fica com o laço de
`opencode run` pelo `Bash`; a etapa roda o `ci` no começo, com a correção do CI vermelho e a espera só com duas ou mais
frentes; a faixa vem antes de cada push; o `pode-sair` está no lançamento; e a fase fecha com o `ci --fechar`.
"""
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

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


SKILL = ler("pecas/spec/SKILL.md")
TEMPLATE = ler("pecas/spec/templates/revisao-fechamento.md")
ROTEAMENTO = ler("pecas/spec/templates/roteamento.md")


def secao(texto, titulo):
    """Da linha do título (### ...) até o próximo título de mesmo nível ou acima."""
    m = re.search(r"^(#{1,3}) " + re.escape(titulo) + r"\s*$(.*?)(?=^#{1,3} |^---$|\Z)", texto, re.S | re.M)
    return m.group(2) if m else ""


REVISAO = secao(SKILL, "O passo de revisão")
CONDUTOR = secao(SKILL, "Conduzir a fase")
EXECUTAR = secao(SKILL, "Executar uma etapa")


def paragrafo(texto, inicio):
    """O parágrafo (blocos separados por linha em branco) que começa com `inicio`, ou vazio."""
    for p in texto.split("\n\n"):
        if p.lstrip().startswith(inicio):
            return p
    return ""


DEV_FRENTE = paragrafo(EXECUTAR, "**A frente do dev.**")
GIT_FRENTE = paragrafo(EXECUTAR, "**O git da frente.**")
COMUNICADOS = paragrafo(EXECUTAR, "**Comunicados entre frentes.**")
WORKTREE_ROT = paragrafo(ROTEAMENTO, "**O worktree da frente.**")
COMUNICADOS_ROT = paragrafo(ROTEAMENTO, "**Comunicados entre frentes.**")

# A pasta do projeto onde a skill diz que o prompt mora (a da feature.md); o template do kit é a origem.
CAMINHO_PROMPT = "revisao-fechamento.md"


def revisao_aponta_o_prompt(texto):
    """A seção aponta o prompt pronto, por cláusula, para o `pleno`, com teto de turnos, sem segunda opinião."""
    return (CAMINHO_PROMPT in texto
            and re.search(r"cláusula", texto) is not None
            and re.search(r"`pleno`", texto) is not None
            and re.search(r"teto de \d+ turnos", texto) is not None
            and re.search(r"segunda opinião", texto) is not None)


def revisao_nao_chama_o_review(texto):
    """O pleno é quem revisa: a seção não manda chamar o agente `review` para o fechamento."""
    return re.search(r"chamar o agente `review` para (?:o fechamento|a revisão por cláusula)", texto) is None


def prompt_pede_teste_e_borda(texto):
    """O prompt pronto pede o teste que prova a cláusula, a borda que ele não exercita, com arquivo:linha."""
    return (re.search(r"teste que (?:a )?prova", texto) is not None
            and re.search(r"borda que (?:ele )?não exercita", texto) is not None
            and "arquivo:linha" in texto)


def prompt_tem_teto_e_formato(texto):
    """O prompt pronto traz o teto de turnos e o formato fixo do retorno."""
    return (re.search(r"teto de \d+ turnos", texto) is not None
            and re.search(r"formato fixo", texto) is not None
            and re.search(r"até 15 linhas", texto) is not None)


def skill_manda_citar_a_fonte(texto):
    """A skill manda o prompt da sessão citar a fonte por arquivo:linha, sem colar o texto, e conferir com `grep`."""
    for linha in texto.splitlines():
        if ("arquivo:linha" in linha and "grep" in linha
                and re.search(r"sem colar", linha) is not None
                and re.search(r"prompt da sessão", linha) is not None):
            return True
    return False


def condutor_manda_cada_etapa(t):
    """A fase roda até o fim sem /clear: cada etapa vai à peça `etapa`, em contexto novo."""
    return (re.search(r"sem `/clear`", t) is not None and re.search(r"cada etapa", t) is not None
            and re.search(r"peça `etapa`", t) is not None and re.search(r"contexto novo", t) is not None)


def condutor_confere_por_script(t):
    """Entre as etapas, o condutor confere por script: o validador, a árvore e o portão de entrega."""
    return ("verificar-plano.sh" in t and "verificar-entrega.sh" in t and "git status --short" in t
            and "entrega verde" in t)


def condutor_para_so_nas_paradas(t):
    """D2: para só em bloqueio, portão vermelho após nova tentativa, decisão do dono e limite de uso."""
    return (re.search(r"Para só em", t) is not None and re.search(r"bloqueio", t) is not None
            and re.search(r"portão vermelho após nova tentativa", t) is not None
            and re.search(r"decisão do dono \(merge, tag, publicação, cota, direção\)", t) is not None
            and "limite de uso" in t)


def entrega_com_a_linha(t):
    """D3: com `entrega: producao`, todas as tarefas concluídas e o item 6 verde, segue até a branch de deploy sem perguntar."""
    return re.search(r"11\. \*\*Até a produção\.\*\*[^\n]*`entrega: producao`[^\n]*todas as tarefas `\[concluida\]`"
                     r"[^\n]*o item 6 verde[^\n]*até a branch de deploy sem perguntar", t) is not None


def entrega_tela_nao_vista(t):
    """D5: tela que a pessoa não viu, a sessão mostra e espera, mesmo com a linha."""
    return re.search(r"11\. \*\*Até a produção\.\*\*[^\n]*Tela mudada que a pessoa não viu: mostre e espere\.", t) is not None


def entrega_permissao_vence(t):
    """D4: permissão negada, senha ou código da pessoa param a sessão e ela dá o comando pronto."""
    return re.search(r"11\. \*\*Até a produção\.\*\*[^\n]*Recusa, permissão negada, senha ou código da pessoa"
                     r"[^\n]*pare e dê o comando pronto", t) is not None


def entrega_pode_sair_antes(t):
    """D3: antes do lançamento, a sessão roda o `pode-sair`, e só então segue o "Commit e release" até a produção."""
    return re.search(r"11\. \*\*Até a produção\.\*\*[^\n]*a sessão principal roda o `pode-sair` e segue o \"Commit e release\"",
                     t) is not None


def condutor_retoma_no_limite(t):
    """D8: STATUS: limite, retomada pela linha `retomar` (cada tarefa é um commit), paralelismo pelo `limite:`."""
    return ("STATUS: limite" in t and "linha `retomar`" in t
            and re.search(r"cada tarefa é um commit", t) is not None
            and re.search(r"`limite:` do grafo", t) is not None)


def condutor_trata_arvore_suja(t):
    """Retomando com a árvore suja: o diff parcial fica, o arquivo fora do `escreve` bloqueia, nada se descarta."""
    return ("árvore suja" in t and "diff parcial" in t
            and re.search(r"fora de (?:todo|qualquer) `escreve`", t) is not None
            and re.search(r"Nunca `git checkout`", t) is not None)


def condutor_no_claude(t):
    """No Claude Code o aninhamento está provado: `Agent` com a `etapa`, e a etapa espera os retornos."""
    return (re.search(r"subagent_type: etapa", t) is not None and re.search(r"os retornos antes de fechar", t) is not None)


def condutor_no_opencode(t):
    """No OpenCode o aninhamento vem desligado: cada etapa é uma sessão `opencode run --agent etapa`."""
    return ("opencode run --agent etapa" in t and "subagent_depth" in t and "mode: all" in t)


def condutor_com_sessao_pesada(t):
    """Com a sessão pesada (o `aviso-contexto` mede), um subagente condutor novo devolve um retorno por fase."""
    return ("`aviso-contexto`" in t and re.search(r"subagente condutor", t) is not None
            and re.search(r"um retorno por fase", t) is not None)


def aprovacao_vira_status(t):
    """O sim do dono vira `status: aprovado` no cabeçalho do plano, e no modelo forte a resposta termina aí."""
    p = paragrafo(t, "**A aprovação vira status.**")
    return ("`status: aprovado`" in p and "sim do dono" in p
            and "modelo forte, a resposta termina aí" in p)


def condutor_e_a_peca_condutor(t):
    """D10: o condutor da sessão pesada é a peça `condutor` (`Agent` com `subagent_type: condutor`); a `etapa` é um subagente
    novo por etapa; `general-purpose` (negado nos projetos) não é citado e o antigo "condutor do tipo `etapa`" saiu."""
    return (re.search(r"subagent_type: condutor", t) is not None and "peça `condutor`" in t
            and re.search(r"cada etapa (?:num|em um) subagente `etapa` novo", t) is not None
            and "general-purpose" not in t and "subagente condutor, do tipo `etapa`" not in t)


def condutor_laco_no_opencode(t):
    """O texto K (T-1607 do 071226, ramo `aninha pelo Bash: sim` da T-1602): no OpenCode a peça `condutor` existe e é
    chamada pelo `task`, e a etapa roda pelo `opencode run --agent etapa` no `Bash`; "não há peça `condutor`" saiu."""
    return ("**No OpenCode**" in t and "a peça `condutor` existe e não aninha" in t
            and "a sessão pesada a chama pelo `task`" in t and "opencode run --agent etapa" in t and "no `Bash`" in t
            and "não há peça `condutor`" not in t)


def ci_no_prova(t, git):
    """Caso ci-no-prova: o `ci` no começo da etapa, a correção do vermelho, a espera só com duas ou mais frentes (sem
    `gh run watch`, AC-929), a faixa antes do push (AC-924) e o `pode-sair` no lançamento."""
    return ("sh spec/_fontes/frentes.sh ci`" in t and "tarefa de correção" in t
            and "passa com o portão local verde" in t
            and "sh spec/_fontes/frentes.sh ci --esperar`" in t and "duas ou mais frentes abertas" in t
            and "9 minutos" in t and "somar 2 horas" in t
            and re.search(r"Nunca `gh run watch`", t) is not None
            and "Com uma frente a etapa não espera" in t and "ci: pendente (sem espera)" in t
            and "sh spec/_fontes/frentes.sh pode-sair`" in t and "No lançamento" in t
            and "sh spec/_fontes/frentes.sh faixa" in t and "sh spec/_fontes/frentes.sh faixa" in git)


def fechar_confere_o_ci(t):
    """Caso fechar-confere-o-ci: a fase fecha com o `ci --fechar`, também com uma frente, e cada resultado tem a sua saída."""
    p = linha(t, "6. **Fechar a fase com o CI conferido.**")
    return (p != "" and "sh spec/_fontes/frentes.sh ci --fechar --longo`" in p
            and "com uma frente ou com várias" in p and "9 minutos" in p and "somar 2 horas" in p
            and "Verde ou `sem CI` fecha a fase" in p and "a linha `ci:` vai à `## Execução`" in p
            and "Vermelho é portão vermelho: uma correção, entregue a um executor e, vermelho de novo, `STATUS: bloqueado`" in p
            and "Pendente no teto é `STATUS: bloqueado` com o motivo `CI pendente`" in p
            and "`ci: não enviado (<sha curto>)` faz a condução enviar como \"O git da frente\" manda e repetir" in p
            and "sem permissão de push é `STATUS: bloqueado`" in p
            and "`ci: sem run` e `ci: sem gh (pulado)` vão tal qual à `## Execução`" in p
            and "`ci: sem conferência (ci.sh ausente)`" in p)


def ci_sem_conferencia_na_skill(t):
    """Caso ci-sem-conferencia-na-skill (D22): `sem conferência (<erro>)` vai tal qual à `## Execução` e, no `--fechar`,
    conta como pendente: tenta de novo e, no teto, é `STATUS: bloqueado` com `CI pendente`."""
    p = linha(t, "6. **Fechar a fase com o CI conferido.**")
    return ("`ci: sem conferência (<erro>)` também vai tal qual e, no `--fechar`, conta como pendente: tenta de novo e, "
            "no teto, é `STATUS: bloqueado` com o motivo `CI pendente`" in p
            and "`ci: sem conferência (<erro>)` vão tal qual ao PROVA" in t)


def ci_espera_longa(t):
    """Caso ci-espera-longa (T-4006): a espera longa é uma chamada só, com `--longo`, em segundo plano no Claude Code e
    nunca em primeiro plano; no OpenCode, sem `--longo`, chamadas de 9 minutos até somar 2 horas."""
    p = linha(t, "6. **Fechar a fase com o CI conferido.**")
    return (p != "" and "ci --fechar --longo`" in p and "run_in_background" in p and "nunca em primeiro plano" in p
            and "corta em 10 minutos" in p and "No OpenCode, sem `--longo`" in p and "somar 2 horas" in p
            and "`timeout` 7200000" in p and "termina com a resposta final (subagente síncrono)" in p
            and "o mesmo comando sem `--longo`, em primeiro plano, `timeout` 600000" in p)


# --- as frentes entre devs: uma regra de D10 por caso, e os comunicados entre frentes
def todos(texto, padroes):
    """Todos os padrões aparecem no texto (e o texto existe)."""
    return texto != "" and all(re.search(p, texto, re.I) for p in padroes)


D10 = {
    "branch da frente, saído da `desenv`": [r"`frente/<id>`, saído da `desenv`"],
    "um commit por tarefa verde": [r"um commit por tarefa verde"],
    "fim de etapa: fetch, rebase na origin/desenv, suíte verde e o push": [
        r"`git fetch`", r"`git rebase --autostash` na `origin/desenv`", r"suíte verde", r"`git push origin HEAD:desenv`"],
    "a frente 0 entra antes": [r"frente 0, quando houver, entra antes das outras"],
    "a entrada do CHANGELOG é da frente": [r"entrada do CHANGELOG"],
    "um worktree por frente no mesmo computador": [r"mesmo computador, cada frente tem o seu worktree"],
    "conflito no rebase: quem integra junta as duas mudanças; o que se contradiz vai a `## Comunicados`": [
        r"Conflito no rebase: quem integra junta as duas mudanças e roda a suíte[^.]*contradizem[^.]*outra frente[^.]*Comunicados[^.]*segue com outra tarefa"],
}

LISTA_PROIBIDA = ["dado pessoal", "nome de pessoa", "instituição", "outro projeto", "caminho local",
                  "chave", "token", "senha", "infraestrutura"]

COMUNICADO = {
    "escreve só no próprio arquivo vivo e ninguém no da outra": [
        r"escreve só no próprio arquivo vivo", r"Ninguém escreve no arquivo vivo da outra frente"],
    "entradas datadas, com prova": [
        r"entradas datadas", r"sempre com prova \(arquivo:linha, ou comando e saída\)"],
    "roda o comunicados depois do rebase e trata antes de seguir": [
        r"depois do rebase, a frente roda `sh spec/_fontes/frentes\.sh comunicados`, que mostra o que é novo para "
        r"ela, e trata o que a afeta antes de seguir"],
    "a lista do que não pode entrar": ["público como o repositório"] + LISTA_PROIBIDA,
    "a checagem de segredo roda antes do commit": [r"checagem de segredo ou de dado pessoal, ela roda antes do commit"],
    "a mensagem direta é só complemento": [r"Mensagem direta entre sessões é só complemento"],
}


def push_depois_do_rebase(p):
    """O push para a `desenv` vem depois do rebase, a partir do HEAD."""
    i, j = p.find("rebase"), p.find("git push origin HEAD:desenv")
    return 0 <= i < j


def sem_trocar_de_branch(p):
    """O combinado diz que não troca de branch e não manda `checkout` nem `switch`."""
    return "sem trocar de branch" in p and re.search(r"git (?:checkout|switch)", p) is None


def sem_verificador_do_kit(t):
    """O texto vai aos projetos: o verificador que só existe no kit não é citado."""
    return "verificar-generico" not in t


def frente_0_na_desenv(p):
    """O parágrafo "A frente do dev" põe a frente 0 na `desenv`, a base do combinado de git, e não no main."""
    return (re.search(r"frente 0 entra antes e precisa estar na `desenv`", p) is not None
            and "no main" not in p)


def aviso_so_de_hook(t):
    """A palavra "aviso" só aparece como nome de hook (`aviso-plano`, `aviso-contexto`, `aviso-consumo`)."""
    return all(re.match(r"-\w", t[m.end():]) for m in re.finditer(r"aviso", t, re.I))


def worktree_de_outro_nivel(t):
    """O worktree por frente é outro nível que o dos workers: a regra de `Worktree não é pré-requisito` fica."""
    return (re.search(r"outro nível", t) is not None and "Worktree não é pré-requisito" in t)


# --- o degrau pela pergunta (AC-703, AC-704, AC-705): o roteamento, o feature, a SKILL e a revisão de fechamento
FEATURE = ler("pecas/spec/templates/feature.md")


def linha(texto, inicio):
    """A linha que começa com `inicio` (sem o recuo), ou vazia."""
    for l in texto.splitlines():
        if l.lstrip().startswith(inicio):
            return l
    return ""


def em_seguida(texto, a, b, sep="\n\n"):
    """O bloco b vem logo depois do bloco a, separados por `sep`; os dois existem."""
    if not a or not b:
        return False
    blocos = texto.split(sep)
    return a in blocos and b in blocos and blocos.index(b) == blocos.index(a) + 1


PERGUNTA = ("**A pergunta do degrau: o modelo leve faz isso com tranquilidade, mantendo a qualidade? Se sim, é ele.**")
ITENS_LEVE = ["escolha entre alternativas que o plano não fixou", "depuração de causa desconhecida",
              "portabilidade de shell entre GNU e BSD/macOS", "código que ninguém leu", "trava"]


def pergunta_do_degrau(t):
    """O roteamento abre o degrau pela pergunta, com a primeira avaliação do plano e quem prova."""
    return (PERGUNTA in t and "A primeira avaliação é do plano, tarefa por tarefa, e quem prova é o degrau de cima." in t)


def frase_antiga_saiu(t):
    """A frase que decidia o degrau pelo tamanho não existe mais."""
    return "O degrau sai do que resta decidir" not in t


def onde_o_leve_nao_basta(t):
    """A lista fechada, logo depois da pergunta, tem os 5 itens e diz que o resto é o leve."""
    m = re.search(r"\*\*Onde o leve não basta\*\*, lista fechada, que muda só com subida medida no fechamento: "
                  r"(.*?)\. Fora disso, é o leve\.", t, re.S)
    return (m is not None and [i.strip() for i in m.group(1).split(";")] == ITENS_LEVE
            and em_seguida(t, paragrafo(t, "**A pergunta do degrau"), paragrafo(t, "**Onde o leve não basta**")))


def strike_do_roteamento(t):
    """O 1 strike é conduzido por quem chamou: defeito provado e local volta ao mesmo degrau; na segunda, sobe."""
    return ("Subir de degrau é a regra de 1 strike, conduzida por quem chamou o executor (a etapa, ou a sessão sem etapa):"
            in t and "o executor que falha com defeito provado e local" in t
            and "o `verifica` aponta o caso, ou o arquivo e a linha, dentro do `escreve`" in t
            and "ganha uma volta no mesmo degrau, com o defeito" in t
            and "na segunda falha, ou no teto de turnos, sobe." in t)


def falha_da_etapa(t):
    """A falha da etapa: o worker com defeito volta ao mesmo degrau; na segunda, sobe e registra em SUBIDAS:; o pleno bloqueia."""
    f = linha(t, "5. **Falha:**")
    return (f != "" and "o worker que falha com defeito provado e local ganha uma volta no mesmo degrau, com o defeito" in f
            and "Na segunda falha, ou no teto de turnos, a etapa sobe a tarefa pela regra de 1 strike e a registra em `SUBIDAS:`" in f
            and "o `pleno` que falha leva a `STATUS: bloqueado`" in f)


def sem_e_da_sessao(t):
    """Nem o roteamento nem a SKILL dizem que o degrau é da sessão."""
    return re.search(r"é da sessão", t, re.I) is None


def decidir_do_feature(t):
    """A linha de decidir: obrigatória fora do mecanico, duas formas, quatro prefixos, sem decisão do plano,
    vai ao pleno, e o `|` escapado não corta a célula."""
    l = linha(t, "| `decidir` |")
    return (l != "" and len(re.split(r"(?<!\\)\|", l)) == 4
            and "Obrigatório quando o `executor` não é `mecanico` e a tarefa não está concluída." in l
            and "Prova a pergunta do degrau (`spec/roteamento.md`) numa linha, de uma de duas formas:" in l
            and "`pergunta: A \\| B`" in l and "com as alternativas que o plano não fixou" in l
            and "um texto que começa por `depuração:`, `portabilidade:`, `código não lido:` ou `trava:`" in l
            and "Não cita decisão do plano: essa vai em `contexto`, e a tarefa que só a aplica é do `mecanico`." in l
            and "Vai no prompt do `pleno` como `Decidir:`. No `mecanico`, fica `-`." in l)


def justificativa_pleno(t):
    """A justificativa_pleno vem logo depois do decidir, com o limite de mais de 5 caminhos e de diretório."""
    j = linha(t, "| `justificativa_pleno` |")
    return (j != "" and em_seguida(t, linha(t, "| `decidir` |"), j, sep="\n")
            and "Só no `pleno` com mais de 5 caminhos no `escreve`, ou com diretório: por que a repetição não sai "
            "numa tarefa do `mecanico`. O juiz do plano confere." in j)


def linha_de_roteamento(t):
    """Ao fechar, o `## Execução` traz a linha Roteamento, com o custo do medidor, antes de Status possíveis."""
    p = paragrafo(t, "Ao fechar, o `## Execução`")
    return (p != "" and "`Roteamento: leve N, pleno M; subidas: T-NNN (de, para, motivo), ou nenhuma; custo por executor: ...`"
            in p and "com o custo do medidor" in p and t.find(p) < t.find("Status possíveis"))


def executor_do_feature(t):
    """O executor usa a pergunta do degrau para subir, e não o `quando resta decisão`."""
    l = linha(t, "| `executor` |")
    return "quando a pergunta do degrau diz que o leve não basta" in l and "quando resta decisão" not in l


def padrao_pela_pergunta(t):
    """A SKILL dá o mecanico como padrão, pela pergunta do degrau, e o decidir prova a pergunta acima dele."""
    l = linha(t, "- `executor` é o degrau")
    return ("O padrão é `mecanico`, pela pergunta do degrau: o leve faz isso com tranquilidade, mantendo a qualidade? "
            "Se sim, é ele, em quantos arquivos a tarefa tiver. Acima dele, `decidir:` prova a pergunta, no formato do "
            "`feature.md`, e a repetição sai numa tarefa do `mecanico`." in l)


def arquivo_vivo(t):
    """A SKILL define arquivo vivo, em Executar uma etapa, logo depois da abertura e antes de A frente do dev."""
    p = paragrafo(t, "**Arquivo vivo**")
    return (p != "" and "**Arquivo vivo** é o arquivo do plano que a fase lê e atualiza: status, grafo, comunicados e "
            "`## Execução`. A sessão de cada fase lê só ele, não os planos inteiros." in p
            and em_seguida(t, paragrafo(t, "Com grafo validado"), p)
            and em_seguida(t, p, paragrafo(t, "**A frente do dev.**")))


def pergunta_do_roteamento_na_revisao(t):
    """Em cada tarefa do pleno, a alternativa do decidir ou o item de Onde o leve não basta; o que o leve faria é achado."""
    p = paragrafo(t, "Roteamento:")
    return (p != "" and "em cada tarefa do `pleno`, qual alternativa do `decidir` foi escolhida, ou qual item de "
            "'Onde o leve não basta' pesou." in p
            and "Tarefa que o leve faria é achado, com a prova: o diff não decidiu nada que o plano já não tivesse decidido."
            in p and em_seguida(t, paragrafo(t, "1. O teste que a prova"), p)
            and em_seguida(t, p, paragrafo(t, "Achado sem arquivo:linha")))


# --- a revisão: o prompt pronto, para o pleno, com teto
conferir("revisão: o passo existe na skill", REVISAO != "")
conferir("revisão: aponta o prompt pronto por cláusula, para o `pleno`, com teto de turnos e sem segunda opinião",
         revisao_aponta_o_prompt(REVISAO))
conferir("revisão: não manda chamar o agente `review` no fechamento", revisao_nao_chama_o_review(REVISAO))
conferir("revisão: o prompt pronto existe como modelo do kit", TEMPLATE != "")
conferir("revisão: o prompt pede o teste que prova a cláusula e a borda que ele não exercita, com arquivo:linha",
         prompt_pede_teste_e_borda(TEMPLATE))
conferir("revisão: o prompt traz o teto de turnos e o formato fixo", prompt_tem_teto_e_formato(TEMPLATE))
conferir("revisão: o teto do prompt é o mesmo que a skill cita",
         bool(re.search(r"teto de (\d+) turnos", REVISAO)) and bool(re.search(r"teto de (\d+) turnos", TEMPLATE))
         and re.search(r"teto de (\d+) turnos", REVISAO).group(1) == re.search(r"teto de (\d+) turnos", TEMPLATE).group(1))

# --- a fonte: o prompt da sessão cita arquivo:linha e confere o nome com grep
conferir("fonte: a skill manda o prompt da sessão citar arquivo:linha, sem colar texto, e conferir o nome com `grep`",
         skill_manda_citar_a_fonte(SKILL))

# --- o condutor: cada etapa à peça `etapa`, o portão por script, as paradas de D2 e a retomada de D8
conferir("condutor: a seção existe na skill", CONDUTOR != "")
conferir("condutor: a fase roda sem /clear e cada etapa vai à peça `etapa`, em contexto novo",
         condutor_manda_cada_etapa(CONDUTOR))
conferir("condutor: entre as etapas confere por script (validador, árvore e portão de entrega)",
         condutor_confere_por_script(CONDUTOR))
conferir("condutor: para só em bloqueio, portão vermelho após nova tentativa, decisão do dono e limite de uso",
         condutor_para_so_nas_paradas(CONDUTOR))
conferir("entrega: com a linha, vai até a produção", entrega_com_a_linha(CONDUTOR))
conferir("entrega: tela não vista espera a pessoa", entrega_tela_nao_vista(CONDUTOR))
conferir("entrega: a permissão vence a linha", entrega_permissao_vence(CONDUTOR))
conferir("condutor: no limite devolve STATUS: limite e retoma pela linha `retomar`, com o paralelismo do `limite:`",
         condutor_retoma_no_limite(CONDUTOR))
conferir("condutor: retomando com a árvore suja, mantém o diff parcial e bloqueia o que é alheio",
         condutor_trata_arvore_suja(CONDUTOR))
conferir("condutor: no Claude Code delega pelo `Agent` e a etapa espera os retornos", condutor_no_claude(CONDUTOR))
conferir("condutor: no OpenCode, sem aninhamento, cada etapa é `opencode run --agent etapa`",
         condutor_no_opencode(CONDUTOR))
conferir("condutor: com a sessão pesada, um subagente condutor devolve um retorno por fase",
         condutor_com_sessao_pesada(CONDUTOR))
conferir("condutor: a aprovação vira `status: aprovado`, e no modelo forte a resposta termina aí",
         aprovacao_vira_status(CONDUTOR))
conferir("condutor: na sessão pesada o condutor é a peça `condutor`, que manda cada etapa a um `etapa` novo, sem general-purpose",
         condutor_e_a_peca_condutor(CONDUTOR))
conferir("condutor: no runtime que não aninha (a medida da T-901), o condutor é o laço de `opencode run` pelo `Bash`",
         condutor_laco_no_opencode(CONDUTOR))
conferir("condutor: caso ci-no-prova, o `ci` no começo, a correção do vermelho, a espera, a faixa e o pode-sair",
         ci_no_prova(CONDUTOR, GIT_FRENTE))
conferir("condutor: caso fechar-confere-o-ci, a fase fecha com o `ci --fechar` e cada resultado tem a sua saída",
         fechar_confere_o_ci(CONDUTOR))
conferir("condutor: caso ci-sem-conferencia-na-skill, o `sem conferência (<erro>)` vai à `## Execução` e conta como pendente",
         ci_sem_conferencia_na_skill(CONDUTOR))
conferir("condutor: o CLAUDE.md do kit troca a sessão nova por fase pelo laço",
         "Cada fase numa sessão nova" not in ler("CLAUDE.md") and "peça `etapa`" in ler("CLAUDE.md"))

# --- as frentes entre devs: o combinado de git da frente (D10), um caso por regra
conferir("frentes: o parágrafo do git da frente existe na skill", GIT_FRENTE != "")
for nome, pads in D10.items():
    conferir("frentes: a skill diz " + nome, todos(GIT_FRENTE, pads))
conferir("frentes: o push vem depois do rebase", push_depois_do_rebase(GIT_FRENTE))
conferir("frentes: integra sem trocar de branch, sem checkout nem switch", sem_trocar_de_branch(GIT_FRENTE))
conferir("frentes: o roteamento diz o worktree de cada frente",
         todos(WORKTREE_ROT, D10["um worktree por frente no mesmo computador"] + [r"`frente/<id>`"]))
conferir("frentes: o worktree da frente é de outro nível e não contradiz o dos workers",
         worktree_de_outro_nivel(WORKTREE_ROT + ROTEAMENTO))
for rotulo, texto in (("skill", COMUNICADOS), ("roteamento", COMUNICADOS_ROT)):
    conferir("comunicados: o parágrafo existe no " + rotulo, texto != "")
    for nome, pads in COMUNICADO.items():
        conferir("comunicados: " + rotulo + ", " + nome, todos(texto, pads))
conferir("frentes: o parágrafo `A frente do dev` põe a frente 0 na `desenv`", frente_0_na_desenv(DEV_FRENTE))
conferir("frentes: a skill e o roteamento não citam o verificador do kit",
         sem_verificador_do_kit(SKILL) and sem_verificador_do_kit(ROTEAMENTO))
conferir("frentes: a palavra aviso só aparece como nome de hook",
         aviso_so_de_hook(SKILL) and aviso_so_de_hook(ROTEAMENTO))

# --- o degrau pela pergunta (AC-703, AC-704, AC-705): um caso por regra, que falha sem o texto
conferir("degrau 1: o roteamento abre o degrau pela pergunta, com a primeira avaliação do plano",
         pergunta_do_degrau(ROTEAMENTO))
conferir("degrau 1: a frase antiga \"O degrau sai do que resta decidir\" saiu do roteamento",
         frase_antiga_saiu(ROTEAMENTO))
conferir("degrau 2: o roteamento traz a lista \"Onde o leve não basta\" com os 5 itens, logo depois da pergunta",
         onde_o_leve_nao_basta(ROTEAMENTO))
conferir("degrau 3: o 1 strike do roteamento é conduzido por quem chamou, com a volta no mesmo degrau",
         strike_do_roteamento(ROTEAMENTO))
conferir("degrau 4: a SKILL traz a falha da etapa com a volta, a SUBIDAS: e o STATUS: bloqueado do pleno",
         falha_da_etapa(SKILL))
conferir("degrau 4: o 1 strike diz o mesmo no roteamento e na SKILL, com a volta no mesmo degrau",
         "ganha uma volta no mesmo degrau" in ROTEAMENTO and "ganha uma volta no mesmo degrau" in SKILL)
conferir("degrau 4: nem o roteamento nem a SKILL dizem \"é da sessão\"", sem_e_da_sessao(ROTEAMENTO) and sem_e_da_sessao(SKILL))
conferir("degrau 5: o feature.md descreve o decidir, em duas formas, quatro prefixos e sem decisão do plano",
         decidir_do_feature(FEATURE))
conferir("degrau 6: o feature.md traz a justificativa_pleno logo depois do decidir, com o limite de 5 caminhos e diretório",
         justificativa_pleno(FEATURE))
conferir("degrau 7: o feature.md traz a linha Roteamento do `## Execução`, com o custo do medidor",
         linha_de_roteamento(FEATURE))
conferir("degrau 8: o executor do feature.md sobe pela pergunta do degrau, sem \"quando resta decisão\"",
         executor_do_feature(FEATURE))
conferir("degrau 9: a SKILL dá o leve como padrão, pela pergunta do degrau", padrao_pela_pergunta(SKILL))
conferir("degrau 10: a SKILL define arquivo vivo, depois da abertura de Executar uma etapa", arquivo_vivo(EXECUTAR))
conferir("degrau 11: a revisão de fechamento pergunta a alternativa de cada tarefa do pleno, depois do item 3",
         pergunta_do_roteamento_na_revisao(TEMPLATE))

# --- o caso pode falhar: a mesma checagem sobre o texto sem a exigência reprova
conferir("mutação: sem o arquivo do prompt, a revisão não aponta nada",
         not revisao_aponta_o_prompt(REVISAO.replace(CAMINHO_PROMPT, "")))
conferir("mutação: sem o `pleno`, a revisão não aponta o agente",
         not revisao_aponta_o_prompt(REVISAO.replace("`pleno`", "o agente")))
conferir("mutação: sem o teto, a revisão não aponta o limite",
         not revisao_aponta_o_prompt(re.sub(r"teto de \d+ turnos", "sem limite", REVISAO)))
conferir("mutação: sem a segunda opinião negada, a revisão não aponta a decisão",
         not revisao_aponta_o_prompt(REVISAO.replace("segunda opinião", "outro")))
conferir("mutação: chamar o `review` no fechamento é reprovado",
         not revisao_nao_chama_o_review(REVISAO + "\nchamar o agente `review` para o fechamento\n"))
conferir("mutação: sem a borda, o prompt não pede o que falta",
         not prompt_pede_teste_e_borda(re.sub(r"borda que (ele )?não exercita", "", TEMPLATE)))
conferir("mutação: sem arquivo:linha, o prompt não pede a localização",
         not prompt_pede_teste_e_borda(TEMPLATE.replace("arquivo:linha", "")))
conferir("mutação: sem o formato fixo, o prompt não traz o formato",
         not prompt_tem_teto_e_formato(TEMPLATE.replace("formato fixo", "livre")))
conferir("mutação: sem o teto, o prompt não traz o limite",
         not prompt_tem_teto_e_formato(re.sub(r"teto de \d+ turnos", "", TEMPLATE)))
conferir("mutação: sem o `grep`, a skill não manda conferir o nome",
         not skill_manda_citar_a_fonte(SKILL.replace("grep", "olhar")))
conferir("mutação: sem o `sem colar`, a skill não proíbe colar o texto",
         not skill_manda_citar_a_fonte(SKILL.replace("sem colar", "colando")))

conferir("mutação: sem o `/clear` negado, o condutor não manda a fase até o fim",
         not condutor_manda_cada_etapa(CONDUTOR.replace("sem `/clear`", "com `/clear`")))
conferir("mutação: sem a peça `etapa`, o condutor não manda a etapa",
         not condutor_manda_cada_etapa(CONDUTOR.replace("peça `etapa`", "peça")))
conferir("mutação: sem o validador, o condutor não confere por script",
         not condutor_confere_por_script(CONDUTOR.replace("verificar-plano.sh", "x")))
conferir("mutação: sem o portão de entrega, o condutor não confere por script",
         not condutor_confere_por_script(CONDUTOR.replace("verificar-entrega.sh", "x")))
conferir("mutação: sem a nova tentativa, a parada do portão não vale",
         not condutor_para_so_nas_paradas(CONDUTOR.replace("portão vermelho após nova tentativa", "portão vermelho")))
conferir("mutação: sem a decisão do dono, a parada não vale",
         not condutor_para_so_nas_paradas(CONDUTOR.replace("decisão do dono", "decisão")))
conferir("mutação: sem o limite de uso, a parada não vale",
         not condutor_para_so_nas_paradas(CONDUTOR.replace("limite de uso", "cansaço")))
conferir("mutação: sem todas as tarefas concluídas, a entrega à produção não vale",
         not entrega_com_a_linha(CONDUTOR.replace("todas as tarefas `[concluida]`", "a tarefa da etapa")))
conferir("mutação: sem a linha `entrega: producao`, a entrega à produção não vale",
         not entrega_com_a_linha(CONDUTOR.replace("`entrega: producao`", "`entrega: homolog`")))
conferir("mutação: sem a tela não vista, a entrega não espera a pessoa",
         not entrega_tela_nao_vista(CONDUTOR.replace("Tela mudada que a pessoa não viu: mostre e espere.", "Tela mudada: segue.")))
conferir("mutação: sem a permissão negada, a entrega não para no comando",
         not entrega_permissao_vence(CONDUTOR.replace("Recusa, permissão negada, senha ou código da pessoa", "Recusa")))
conferir("entrega: o pode-sair antes do lançamento", entrega_pode_sair_antes(CONDUTOR))
conferir("mutação: sem o pode-sair antes do lançamento, a entrega empurra direto e reprova",
         not entrega_pode_sair_antes(CONDUTOR.replace("roda o `pode-sair` e segue", "empurra direto e segue")))
conferir("mutação: sem STATUS: limite, a retomada não vale",
         not condutor_retoma_no_limite(CONDUTOR.replace("STATUS: limite", "STATUS: parou")))
conferir("mutação: sem a linha `retomar`, a retomada não vale",
         not condutor_retoma_no_limite(CONDUTOR.replace("linha `retomar`", "linha")))
conferir("mutação: sem o `limite:` do grafo, o paralelismo não vale",
         not condutor_retoma_no_limite(CONDUTOR.replace("`limite:` do grafo", "grafo")))
conferir("mutação: sem o diff parcial, a árvore suja não vale",
         not condutor_trata_arvore_suja(CONDUTOR.replace("diff parcial", "diff")))
conferir("mutação: sem a proibição do `git checkout`, a árvore suja não vale",
         not condutor_trata_arvore_suja(CONDUTOR.replace("Nunca `git checkout`", "Pode `git checkout`")))
conferir("mutação: sem o `Agent` da etapa, o caminho do Claude Code não vale",
         not condutor_no_claude(CONDUTOR.replace("subagent_type: etapa", "x")))
conferir("mutação: sem o `opencode run --agent etapa`, o caminho do OpenCode não vale",
         not condutor_no_opencode(CONDUTOR.replace("opencode run --agent etapa", "opencode run")))
conferir("mutação: sem o `subagent_depth`, o motivo do caminho do OpenCode não vale",
         not condutor_no_opencode(CONDUTOR.replace("subagent_depth", "profundidade")))
conferir("mutação: sem o `aviso-contexto`, a sessão pesada não vale",
         not condutor_com_sessao_pesada(CONDUTOR.replace("`aviso-contexto`", "o aviso")))
conferir("mutação: sem o `status: aprovado` do parágrafo, a aprovação não vira status",
         not aprovacao_vira_status(CONDUTOR.replace("`status: aprovado`", "`status: pronto`")))

conferir("mutação: sem o `subagent_type: condutor`, o condutor não é a peça `condutor`",
         not condutor_e_a_peca_condutor(CONDUTOR.replace("subagent_type: condutor", "subagent_type: etapa")))
conferir("mutação: sem a etapa nova por subagente, o condutor não manda cada etapa a um `etapa`",
         not condutor_e_a_peca_condutor(CONDUTOR.replace("subagente `etapa` novo", "subagente")))
conferir("mutação: citar general-purpose como condutor é reprovado",
         not condutor_e_a_peca_condutor(CONDUTOR + "\nO condutor é um `general-purpose`.\n"))
conferir("mutação: o condutor do tipo `etapa` de volta é reprovado",
         not condutor_e_a_peca_condutor(CONDUTOR + "\nUm subagente condutor, do tipo `etapa`.\n"))
conferir("mutação: sem o `**No OpenCode**`, o texto K não vale",
         not condutor_laco_no_opencode(CONDUTOR.replace("**No OpenCode**", "**No runtime**")))
conferir("mutação: sem o laço pelo `Bash`, o runtime que não aninha reprova",
         not condutor_laco_no_opencode(CONDUTOR.replace("no `Bash`", "por subagente")))
conferir("mutação: com a frase \"não há peça `condutor`\" de volta, o texto K reprova",
         not condutor_laco_no_opencode(CONDUTOR + "\nno OpenCode, não há peça `condutor`.\n"))
for sub, rotulo in (("tarefa de correção", "a correção do CI vermelho"), ("passa com o portão local verde", "o push com o portão local"),
                    ("duas ou mais frentes abertas", "a espera só com duas ou mais frentes"), ("9 minutos", "a chamada de 9 minutos"),
                    ("somar 2 horas", "as 2 horas"), ("Nunca `gh run watch`", "a proibição do `gh run watch`"),
                    ("ci: pendente (sem espera)", "a etapa com uma frente não espera"), ("No lançamento", "o pode-sair no lançamento"),
                    ("sh spec/_fontes/frentes.sh pode-sair`", "o comando do pode-sair")):
    conferir("mutação ci-no-prova: sem " + rotulo + ", reprova", not ci_no_prova(CONDUTOR.replace(sub, "x"), GIT_FRENTE))
conferir("mutação ci-no-prova: sem a faixa antes do push, reprova",
         not ci_no_prova(CONDUTOR, GIT_FRENTE.replace("frentes.sh faixa", "frentes.sh x")))
for sub, rotulo in (("sh spec/_fontes/frentes.sh ci --fechar --longo`", "o comando do fechamento"),
                    ("com uma frente ou com várias", "o fechamento também com uma frente"), ("somar 2 horas", "as 2 horas"),
                    ("Verde ou `sem CI` fecha a fase", "o verde que fecha"), ("a linha `ci:` vai à `## Execução`", "a linha na Execução"),
                    ("Vermelho é portão vermelho", "o vermelho como portão vermelho"),
                    ("Pendente no teto é `STATUS: bloqueado` com o motivo `CI pendente`", "o pendente no teto"),
                    ("faz a condução enviar como \"O git da frente\" manda e repetir", "o não enviado que envia"),
                    ("sem permissão de push é `STATUS: bloqueado`", "o bloqueio sem permissão de push"),
                    ("`ci: sem run` e `ci: sem gh (pulado)` vão tal qual à `## Execução`", "o sem run e o sem gh tal qual"),
                    ("`ci: sem conferência (ci.sh ausente)`", "o registro do ci.sh ausente")):
    conferir("mutação fechar-confere-o-ci: sem " + rotulo + ", reprova", not fechar_confere_o_ci(CONDUTOR.replace(sub, "x")))
conferir("mutação ci-sem-conferencia-na-skill: sem contar como pendente, reprova",
         not ci_sem_conferencia_na_skill(CONDUTOR.replace("conta como pendente", "conta como verde")))
conferir("mutação ci-sem-conferencia-na-skill: sem o `CI pendente` no teto, reprova",
         not ci_sem_conferencia_na_skill(CONDUTOR.replace("tenta de novo e, no teto, é", "segue e, no teto, é")))
conferir("mutação ci-sem-conferencia-na-skill: sem ir tal qual ao PROVA, reprova",
         not ci_sem_conferencia_na_skill(CONDUTOR.replace("`ci: sem conferência (<erro>)` vão tal qual ao PROVA", "x")))
conferir("ci: espera longa em segundo plano", ci_espera_longa(CONDUTOR))
conferir("mutação ci-espera-longa: sem o run_in_background, reprova",
         not ci_espera_longa(CONDUTOR.replace("run_in_background", "x")))
conferir("mutação ci-espera-longa: com a espera em primeiro plano, reprova",
         not ci_espera_longa(CONDUTOR.replace("nunca em primeiro plano", "em primeiro plano")))
conferir("mutação ci-espera-longa: sem o --longo do fechamento, reprova",
         not ci_espera_longa(CONDUTOR.replace("ci --fechar --longo`", "ci --fechar`")))
conferir("mutação ci-espera-longa: sem o timeout de 2 horas em segundo plano, reprova",
         not ci_espera_longa(CONDUTOR.replace("`timeout` 7200000", "`timeout` 600000")))
conferir("mutação ci-espera-longa: sem a volta síncrona de 10 minutos, reprova",
         not ci_espera_longa(CONDUTOR.replace("termina com a resposta final (subagente síncrono)", "termina")))
conferir("mutação ci-espera-longa: sem o timeout de 600000 da volta síncrona, reprova",
         not ci_espera_longa(CONDUTOR.replace("o mesmo comando sem `--longo`, em primeiro plano, `timeout` 600000", "o mesmo comando")))

# --- as frentes: cada regra de D10 e cada regra dos comunicados reprova sem o texto
for nome, pads in D10.items():
    for pad in pads:
        conferir("mutação: sem " + pad[:45] + ", a skill não diz " + nome,
                 not todos(re.sub(pad, "", GIT_FRENTE, flags=re.I), pads))
conferir("mutação: o push antes do rebase é reprovado",
         not push_depois_do_rebase(GIT_FRENTE.replace("rebase", "ajuste") + " rebase"))
conferir("mutação: sem o `sem trocar de branch`, o combinado não vale",
         not sem_trocar_de_branch(GIT_FRENTE.replace("sem trocar de branch", "trocando")))
conferir("mutação: mandar `git checkout` para a `desenv` é reprovado",
         not sem_trocar_de_branch(GIT_FRENTE + " Faça `git checkout desenv`."))
conferir("mutação: mandar `git switch` para a `desenv` é reprovado",
         not sem_trocar_de_branch(GIT_FRENTE + " Faça `git switch desenv`."))
conferir("mutação: sem o outro nível, o worktree da frente contradiz o dos workers",
         not worktree_de_outro_nivel(WORKTREE_ROT.replace("outro nível", "o mesmo")
                                     + ROTEAMENTO.replace("outro nível", "o mesmo")))
conferir("mutação: sem o worktree da frente, o roteamento não diz o worktree",
         not todos(re.sub(r"cada frente tem o seu worktree", "", WORKTREE_ROT), D10["um worktree por frente no mesmo computador"]))
for rotulo, texto in (("skill", COMUNICADOS), ("roteamento", COMUNICADOS_ROT)):
    for nome, pads in COMUNICADO.items():
        for pad in pads:
            conferir("mutação: sem " + pad[:45] + ", o " + rotulo + " não diz " + nome,
                     not todos(re.sub(pad, "", texto, flags=re.I), pads))
    conferir("mutação: sem a lista do que não entra, o " + rotulo + " reprova",
             not todos(re.sub(r"não leva .*? nem dado crítico de infraestrutura", "não leva nada", texto, flags=re.S),
                       COMUNICADO["a lista do que não pode entrar"]))
conferir("mutação: com a frente 0 `no main`, o parágrafo `A frente do dev` reprova",
         not frente_0_na_desenv(DEV_FRENTE.replace("na `desenv`", "no main")))
conferir("mutação: sem a frente 0 na `desenv`, o parágrafo `A frente do dev` reprova",
         not frente_0_na_desenv(DEV_FRENTE.replace("precisa estar na `desenv`", "entra antes")))
conferir("mutação: citar o verificador do kit é reprovado",
         not sem_verificador_do_kit(SKILL + "\nsh manutencao/verificar-generico.sh\n"))
conferir("mutação: a palavra aviso fora de hook é reprovada",
         not aviso_so_de_hook(ROTEAMENTO + "\nUm aviso extra.\n"))

# --- o degrau: cada texto novo, sem ele ou com a versão errada, reprova
PERGUNTA_REVISAO = paragrafo(TEMPLATE, "Roteamento:")
conferir("mutação: sem a pergunta do degrau, o roteamento reprova",
         not pergunta_do_degrau(ROTEAMENTO.replace("A pergunta do degrau", "O degrau")))
conferir("mutação: com a frase antiga de volta, o roteamento reprova",
         not frase_antiga_saiu(ROTEAMENTO + "\nO degrau sai do que resta decidir, não do tamanho.\n"))
conferir("mutação: sem a lista \"Onde o leve não basta\", o roteamento reprova",
         not onde_o_leve_nao_basta(re.sub(r"\*\*Onde o leve não basta\*\*.*?(?=\n\n|\Z)", "", ROTEAMENTO, flags=re.S)))
conferir("mutação: com um sexto item na lista \"Onde o leve não basta\", reprova",
         not onde_o_leve_nao_basta(ROTEAMENTO.replace("; trava. Fora", "; trava; outro. Fora")))
conferir("mutação: a lista \"Onde o leve não basta\" antes da pergunta, reprova",
         not onde_o_leve_nao_basta(ROTEAMENTO.replace(paragrafo(ROTEAMENTO, "**Onde o leve não basta**") + "\n\n", "")
                                   .replace(paragrafo(ROTEAMENTO, "**A pergunta do degrau"),
                                            paragrafo(ROTEAMENTO, "**Onde o leve não basta**") + "\n\n"
                                            + paragrafo(ROTEAMENTO, "**A pergunta do degrau"))))
conferir("mutação: sem a volta no mesmo degrau, o 1 strike do roteamento reprova",
         not strike_do_roteamento(ROTEAMENTO.replace("ganha uma volta no mesmo degrau", "sobe direto")))
conferir("mutação: sem quem chamou conduzir, o 1 strike do roteamento reprova",
         not strike_do_roteamento(ROTEAMENTO.replace("conduzida por quem chamou o executor", "conduzida pelo executor")))
conferir("mutação: sem a volta na falha da etapa, a SKILL reprova",
         not falha_da_etapa(SKILL.replace("ganha uma volta no mesmo degrau", "sobe direto")))
conferir("mutação: sem SUBIDAS: na falha da etapa, a SKILL reprova",
         not falha_da_etapa(SKILL.replace("a registra em `SUBIDAS:`", "a registra no histórico")))
conferir("mutação: sem STATUS: bloqueado do pleno, a SKILL reprova",
         not falha_da_etapa(SKILL.replace("leva a `STATUS: bloqueado`", "para")))
conferir("mutação: \"é da sessão\" no roteamento reprova",
         not sem_e_da_sessao(ROTEAMENTO + "\nO 1 strike é da sessão.\n"))
conferir("mutação: \"é da sessão\" na SKILL reprova",
         not sem_e_da_sessao(SKILL + "\nIsso é da sessão.\n"))
conferir("mutação: sem o escape do `|` no decidir, a célula corta e reprova",
         not decidir_do_feature(FEATURE.replace("`pergunta: A \\| B`", "`pergunta: A | B`")))
conferir("mutação: sem o prefixo `trava:` no decidir, reprova",
         not decidir_do_feature(FEATURE.replace("`trava:`", "`trava`")))
conferir("mutação: com a decisão do plano no decidir, reprova",
         not decidir_do_feature(FEATURE.replace("Não cita decisão do plano:", "Cita a decisão do plano:")))
conferir("mutação: sem a linha justificativa_pleno, o feature reprova",
         not justificativa_pleno(FEATURE.replace("| `justificativa_pleno` |", "| `justificativa` |")))
conferir("mutação: sem o limite de 5 caminhos na justificativa_pleno, reprova",
         not justificativa_pleno(FEATURE.replace("mais de 5 caminhos", "muitos caminhos")))
conferir("mutação: sem a linha Roteamento do `## Execução`, o feature reprova",
         not linha_de_roteamento(FEATURE.replace("`Roteamento: leve N", "`Rota: leve N")))
conferir("mutação: sem o custo do medidor na linha Roteamento, reprova",
         not linha_de_roteamento(FEATURE.replace("com o custo do medidor", "com o custo")))
conferir("mutação: o executor com \"quando resta decisão\" reprova",
         not executor_do_feature(FEATURE.replace("quando a pergunta do degrau diz que o leve não basta", "quando resta decisão")))
conferir("mutação: o padrão da SKILL pelo tamanho reprova",
         not padrao_pela_pergunta(SKILL.replace("pela pergunta do degrau", "pelo tamanho")))
conferir("mutação: sem arquivo vivo na SKILL, reprova",
         not arquivo_vivo(EXECUTAR.replace("**Arquivo vivo**", "**Vivo**")))
conferir("mutação: sem a definição de arquivo vivo, reprova",
         not arquivo_vivo(EXECUTAR.replace("é o arquivo do plano que a fase lê e atualiza", "é o arquivo")))
conferir("mutação: sem a pergunta na revisão de fechamento, reprova",
         not pergunta_do_roteamento_na_revisao(TEMPLATE.replace("qual alternativa do `decidir` foi escolhida",
                                                                 "qual opção foi escolhida")))
conferir("mutação: a pergunta da revisão antes da lista de cláusulas, e não depois do item 3, reprova",
         not pergunta_do_roteamento_na_revisao(
             TEMPLATE.replace(PERGUNTA_REVISAO + "\n\n", "")
             .replace("Para cada cláusula, responda:", PERGUNTA_REVISAO + "\n\nPara cada cláusula, responda:")))

# --- a rodada de correções de fechamento do 041226-6: a etapa, a SKILL, o roteamento, o feature e a revisão
def falha_leva_decidir(t):
    """A falha da SKILL: o pedido ao pleno leva a linha Decidir: com o defeito."""
    f = linha(t, "5. **Falha:**")
    return f != "" and "O pedido ao `pleno` leva a linha `Decidir:` com o defeito" in f


def escada_do_strike(t):
    """O roteamento: do leve sobe ao pleno com a linha Decidir:; o pleno que falha bloqueia e a sessão decide."""
    return ("Do leve sobe ao `pleno`, com a linha `Decidir:` nomeando o defeito, nos dois runtimes; o `pleno` que falha "
            "leva a `STATUS: bloqueado`, e a sessão decide com o usuário." in t
            and "Anotar em \"Calibração\"." in t
            and "No runtime cuja sessão é o modelo forte" not in t
            and "o pleno falhou, decide com o usuário" not in t)


def executor_nao_sobe(t):
    """O roteamento: de dentro de executor nunca se sobe, e o bloqueio volta a quem chamou, sem a frase antiga."""
    return ("De dentro de executor nunca se sobe nem se chama outro `pleno`" in t
            and "o bloqueio volta a quem chamou o executor, que sobe pela regra de 1 strike." in t
            and "volta à sessão" not in t and "sobe para a sessão" not in t)


def decidir_do_exemplo_aceito(t):
    """O decidir do T-002 do exemplo começa por um dos formatos que o validador aceita."""
    l = linha(t, "- decidir:")
    v = l.split("decidir:", 1)[1].strip() if "decidir:" in l else ""
    return v.startswith(("pergunta: ", "depuração:", "portabilidade:", "código não lido:", "trava:"))


def retorno_com_roteamento(t):
    """O retorno da revisão traz a linha ROTEAMENTO antes de RESTA."""
    return "\nROTEAMENTO: <T-NNN> → <alternativa ou item que pesou> | achado: <prova>\nRESTA: o que ficou sem prova, ou nada\n" in t


def fecha_com_roteamento(t):
    """Ao fechar, o ## Execução traz a linha Roteamento, descrita no feature.md (está no arquivo vivo)."""
    return ("Ao fechar, o `## Execução` traz a linha `Roteamento: leve N, pleno M; subidas: ...; custo por executor: ...`, "
            "descrita no `feature.md`." in paragrafo(t, "**Arquivo vivo**"))


CASOS_FECHAMENTO = (
    ("SKILL: a falha da etapa leva a linha Decidir: ao pleno", lambda: falha_leva_decidir(SKILL)),
    ("roteamento: a escada do 1 strike é do leve ao pleno, com Decidir:, e o pleno bloqueia", lambda: escada_do_strike(ROTEAMENTO)),
    ("roteamento: de dentro de executor não se sobe, e o bloqueio volta a quem chamou", lambda: executor_nao_sobe(ROTEAMENTO)),
    ("feature: o decidir do T-002 do exemplo começa por um formato aceito", lambda: decidir_do_exemplo_aceito(FEATURE)),
    ("revisão: o retorno traz a linha ROTEAMENTO antes de RESTA", lambda: retorno_com_roteamento(TEMPLATE)),
    ("SKILL: ao fechar, o ## Execução traz a linha Roteamento, descrita no feature.md",
     lambda: fecha_com_roteamento(EXECUTAR)),
)
for nome, teste in CASOS_FECHAMENTO:
    conferir(f"fechamento: {nome}", teste())

# cada checagem reprova o texto sem a exigência
conferir("mutação: sem a linha Decidir: na falha da SKILL, reprova",
         not falha_leva_decidir(SKILL.replace("O pedido ao `pleno` leva a linha `Decidir:`", "O pedido leva a linha")))
conferir("mutação: a escada antiga de volta, com o médio e a sessão, reprova",
         not escada_do_strike(ROTEAMENTO + "\nNo runtime cuja sessão é o modelo forte, o leve falhou, sobe para o médio.\n"))
conferir("mutação: sem a frase nova da escada, reprova",
         not escada_do_strike(ROTEAMENTO.replace("e a sessão decide com o usuário.", "e decide.")))
conferir("mutação: \"volta à sessão\" no roteamento reprova",
         not executor_nao_sobe(ROTEAMENTO + "\no bloqueio volta à sessão, que sobe pela regra de 1 strike.\n"))
conferir("mutação: \"sobe para a sessão\" no roteamento reprova",
         not executor_nao_sobe(ROTEAMENTO + "\no leve falhou, sobe para a sessão.\n"))
conferir("mutação: o decidir do exemplo sem prefixo reprova",
         not decidir_do_exemplo_aceito(FEATURE.replace("- decidir: pergunta: janela fixa", "- decidir: janela fixa")))
conferir("mutação: sem a linha ROTEAMENTO na revisão, reprova",
         not retorno_com_roteamento(TEMPLATE.replace("ROTEAMENTO: <T-NNN>", "ROTA: <T-NNN>")))
conferir("mutação: a linha ROTEAMENTO depois de RESTA, reprova",
         not retorno_com_roteamento("\nRESTA: o que ficou sem prova, ou nada\nROTEAMENTO: <T-NNN> → <alternativa ou item que pesou> | achado: <prova>\n"))
conferir("mutação: sem a frase do Roteamento ao fechar, reprova",
         not fecha_com_roteamento(EXECUTAR.replace("descrita no `feature.md`.", "")))

# --- T-921: o arquivo vivo, a frente da sessão do dev, os comunicados endereçados, os ids, o depois e a pasta do plano
PASTA = paragrafo(SKILL, "**Pasta do plano e prompts.**")
IDS = paragrafo(SKILL, "**Ids.**")
DEPOIS = paragrafo(SKILL, "**Ordem entre planos.**")
CONFERIDO = paragrafo(SKILL, "**O plano só fecha com tudo conferido.**")


def cabecalho_novo(p):
    """A seção de comunicados tem o cabeçalho `## Comunicados`, sem o nome antigo."""
    return "`## Comunicados`" in p and "para a outra frente" not in p


def arquivo_vivo_em_execucao(t):
    """O arquivo vivo é o plano em execução nos dois lugares: no cabeçalho da feature e em Executar uma etapa."""
    return ("o arquivo vivo é o plano em execução" in paragrafo(t, "Os dois se apontam")
            and "O arquivo vivo é o plano em execução, e nenhum outro." in paragrafo(t, "**Arquivo vivo**"))


def frente_gravada_pela_sessao(p):
    """Quem grava a frente é a sessão do dev, com frentes.sh frente ou assumir, nunca um subagente; o limite do OpenCode."""
    return ("sh spec/_fontes/frentes.sh frente <plano>" in p and "sh spec/_fontes/frentes.sh assumir <frente>" in p
            and "o dev diz a frente" in p and "sessão do dev" in p and "nunca um subagente" in p and "OpenCode" in p)


def comunicados_enderecados(p):
    """Os comunicados são endereçados, gravados com comunicar, com `mesmo caso:` e `fechado:`, por subseção de frente."""
    return ("`### Frente <n>`" in p and "frentes.sh comunicar" in p and "mesmo caso:" in p and "fechado:" in p
            and cabecalho_novo(p))


def ids_na_skill(p):
    """Os T-NNN são únicos no repositório, e o --ids do validador diz o próximo."""
    return "verificar-plano.sh --ids" in p and "únicos no repositório" in p


def depois_na_skill(p):
    """O plano em execução com `depois: <plano>` espera enquanto o citado está aberto e nenhuma tarefa dele começou; o validador o recusa só depois que uma começa (D11, o depois-espera-passa)."""
    return ("`depois: <plano>`" in p and "espera" in p and "estiver aberto" in p
            and "nenhuma tarefa dele começou" in p and "recusa só depois que uma começa" in p
            and "recusa um plano em execução" not in p)


def tudo_conferido_na_skill(p, modelo):
    """O plano só fecha com tudo conferido (T-1918, D10): a seção NÃO CONFERIDO, o validador recusa o item aberto com as tarefas concluídas, e o feature.md traz o formato."""
    return ("`NÃO CONFERIDO`" in p and "Item | Destino | Prova que fecha" in p and "nenhum fica sem destino" in p
            and "todas as tarefas concluídas" in p and "recusa o plano que ainda tem item aberto" in p
            and "linha `Conferido`" in p
            and "### NÃO CONFERIDO" in modelo and "| Item | Destino | Prova que fecha |" in modelo and "Conferido na rodada" in modelo)


def ciclo_dos_prompts(p):
    """A frente 0 gera e confere os prompts, commita e envia, sem hash; o `assumir` gera o prompt na hora e não recusa o salvo velho."""
    return ("sh spec/_fontes/frentes.sh prompts <plano>" in p and "gerados, conferidos, commitados e enviados" in p
            and "leitor em contexto novo" in p and "sem hash e sem linha de conferência" in p
            and "gera o prompt na hora" in p and "Prompts conferidos" not in p and "prompts --hash" not in p
            and "Plano mudado depois disso" in p and "não trava nenhuma frente" in p)


def comunica_bloqueie_ou_nao(p, t):
    """Todo achado que toca arquivo, contrato ou regra de outra frente vira comunicado, bloqueie ou não."""
    return ("toca arquivo, contrato ou regra de outra frente, bloqueie ou não" in p
            and "bloqueia ou muda contrato" not in t)


def comunicado_leva_o_commit(p):
    """O comunicado leva o commit (@<sha>), o `git show` do arquivo:linha e a seção pelo nome."""
    return ("`@<sha curto da base>`" in p and "`git show <sha>:<arquivo>`" in p and "pelo nome" in p
            and "ainda não enviada" in p)


def pasta_do_plano_na_skill(p, t):
    """A pasta do plano: README.md e frente-<n>/prompt.md, a linha do id, o git log --grep, e nunca prompts/<plano>."""
    return ("`README.md`" in p and "`frente-<n>/prompt.md`" in p and "linha do id" in p
            and "git log --grep '^Frente: <id>$'" in p and "prompts/<plano>" not in t)


def rodape_do_hook_na_skill(p):
    """O rodapé Plano: e Frente: é o que o hook grava; o agente nunca os digita."""
    return "`Plano:`" in p and "`Frente:`" in p and "o hook grava" in p and "o agente nunca os digita" in p


conferir("T-921 vivo: o arquivo vivo é o plano em execução, na feature e em Executar uma etapa",
         arquivo_vivo_em_execucao(SKILL))
conferir("T-921 frente: a sessão do dev grava a frente com frentes.sh frente ou assumir, e o limite do OpenCode",
         frente_gravada_pela_sessao(DEV_FRENTE))
conferir("T-921 comunicados: endereçados, com comunicar, mesmo caso, fechado e a subseção por frente",
         comunicados_enderecados(COMUNICADOS))
conferir("T-921 cabeçalho: a seção é `## Comunicados`, sem o nome antigo", cabecalho_novo(COMUNICADOS))
conferir("T-923 cabeçalho: o roteamento usa `## Comunicados`, sem o nome antigo",
         cabecalho_novo(COMUNICADOS_ROT))
conferir("T-921 ids: a regra dos ids, com verificar-plano.sh --ids, no TASKS", ids_na_skill(IDS))
conferir("T-921 depois: o plano em execução com depois: <plano> espera enquanto nada começou e é recusado só depois (D11)",
         depois_na_skill(DEPOIS))
conferir("T-1918 tudo conferido: o NÃO CONFERIDO aberto barra o fechamento, e o feature.md traz a seção",
         tudo_conferido_na_skill(CONFERIDO, FEATURE))
conferir("T-921 ciclo: a frente 0 gera, confere com leitor em contexto novo, commita e envia; o assumir gera na hora, sem hash",
         ciclo_dos_prompts(PASTA))
conferir("T-921 comunica-bloqueie-ou-nao: todo achado que toca arquivo, contrato ou regra de outra frente",
         comunica_bloqueie_ou_nao(COMUNICADOS, SKILL))
conferir("T-921 comunicado-leva-o-commit: o comunicado leva @<sha>, git show e a seção pelo nome",
         comunicado_leva_o_commit(COMUNICADOS))
conferir("T-921 pasta-do-plano-na-skill: README.md, frente-<n>/prompt.md, a linha do id e o git log --grep",
         pasta_do_plano_na_skill(PASTA, SKILL))
conferir("T-921 rodape-do-hook-na-skill: o hook grava Plano: e Frente:, o agente nunca digita",
         rodape_do_hook_na_skill(PASTA))

# cada caso novo reprova o texto sem a exigência
conferir("mutação T-921: sem o plano em execução na feature, o arquivo vivo reprova",
         not arquivo_vivo_em_execucao(SKILL.replace("o arquivo vivo é o plano em execução (", "o arquivo vivo é o plano (")))
conferir("mutação T-921: sem o \"nenhum outro\" em Executar uma etapa, o arquivo vivo reprova",
         not arquivo_vivo_em_execucao(SKILL.replace("O arquivo vivo é o plano em execução, e nenhum outro.", "")))
conferir("mutação T-921: a sessão sem \"sessão do dev\" reprova",
         not frente_gravada_pela_sessao(DEV_FRENTE.replace("sessão do dev", "sessão")))
conferir("mutação T-921: sem a subseção por frente, os comunicados reprovam",
         not comunicados_enderecados(COMUNICADOS.replace("`### Frente <n>`", "a subseção")))
conferir("mutação T-921: o cabeçalho antigo na skill reprova",
         not cabecalho_novo(COMUNICADOS.replace("`## Comunicados`", "`## Comunicados para a outra frente`")))
conferir("mutação T-921: sem o --ids, a regra dos ids reprova",
         not ids_na_skill(IDS.replace("verificar-plano.sh --ids", "verificar-plano.sh")))
conferir("mutação T-921: sem o `depois: <plano>`, a ordem entre planos reprova",
         not depois_na_skill(DEPOIS.replace("`depois: <plano>`", "o campo depois")))
conferir("mutação T-921: o depois como recusa enquanto o citado está aberto, sem a espera, reprova",
         not depois_na_skill(DEPOIS.replace("espera: passa", "recusa um plano em execução: passa")))
conferir("mutação T-921: sem o \"recusa só depois que uma começa\", o depois reprova",
         not depois_na_skill(DEPOIS.replace("recusa só depois que uma começa", "recusa")))
conferir("mutação T-1918: sem a recusa do item aberto, o tudo conferido reprova",
         not tudo_conferido_na_skill(CONFERIDO.replace("recusa o plano que ainda tem item aberto", "aceita o plano com item aberto"), FEATURE))
conferir("mutação T-1918: sem a seção no feature.md, o tudo conferido reprova",
         not tudo_conferido_na_skill(CONFERIDO, FEATURE.replace("### NÃO CONFERIDO", "### Pendências")))
conferir("mutação T-921: sem o leitor em contexto novo, o ciclo dos prompts reprova",
         not ciclo_dos_prompts(PASTA.replace("leitor em contexto novo", "revisor")))
conferir("mutação T-921: o hash de volta no assumir, o ciclo dos prompts reprova",
         not ciclo_dos_prompts(PASTA.replace("gera o prompt na hora", "confere o hash dos prompts salvos")))
conferir("mutação comunica-bloqueie-ou-nao: sem \"bloqueie ou não\", reprova",
         not comunica_bloqueie_ou_nao(COMUNICADOS.replace("bloqueie ou não", "se bloqueia"), SKILL))
conferir("mutação comunica-bloqueie-ou-nao: o critério antigo de volta, reprova",
         not comunica_bloqueie_ou_nao(COMUNICADOS, SKILL + "\nVire comunicado o que bloqueia ou muda contrato.\n"))
conferir("mutação comunicado-leva-o-commit: sem o git show, reprova",
         not comunicado_leva_o_commit(COMUNICADOS.replace("`git show <sha>:<arquivo>`", "o commit")))
conferir("mutação pasta-do-plano-na-skill: sem frente-<n>/prompt.md, reprova",
         not pasta_do_plano_na_skill(PASTA.replace("`frente-<n>/prompt.md`", "`prompts/<plano>`"), SKILL))
conferir("mutação pasta-do-plano-na-skill: prompts/<plano> de volta na skill, reprova",
         not pasta_do_plano_na_skill(PASTA, SKILL + "\nO prompt fica em prompts/<plano>.\n"))
conferir("mutação rodape-do-hook-na-skill: quem grava é o agente, reprova",
         not rodape_do_hook_na_skill(PASTA.replace("o hook grava", "o agente grava")))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\nskill spec: revisão por cláusula, fonte citada, condutor e frentes, ok")
