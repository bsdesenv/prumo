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


def condutor_e_subagente_etapa(t):
    """O condutor da sessão pesada é um subagente do tipo `etapa`, e `general-purpose` (negado nos projetos) não é citado."""
    return (re.search(r"subagente condutor, do tipo `etapa`", t) is not None
            and re.search(r"cada etapa (?:num|em um) subagente `etapa` novo", t) is not None
            and "general-purpose" not in t)


# --- as frentes entre devs: uma regra de D10 por caso, e os comunicados entre frentes
def todos(texto, padroes):
    """Todos os padrões aparecem no texto (e o texto existe)."""
    return texto != "" and all(re.search(p, texto, re.I) for p in padroes)


D10 = {
    "branch da frente, saído da `desenv`": [r"`frente/<nome>`, saído da `desenv`"],
    "um commit por tarefa verde": [r"um commit por tarefa verde"],
    "fim de etapa: fetch, rebase na origin/desenv, suíte verde e o push": [
        r"`git fetch`", r"rebase na `origin/desenv`", r"suíte verde", r"`git push origin HEAD:desenv`"],
    "a frente 0 entra antes": [r"frente 0, quando houver, entra antes das outras"],
    "a entrada do CHANGELOG é da frente": [r"entrada do CHANGELOG"],
    "um worktree por frente no mesmo computador": [r"mesmo computador, cada frente tem o seu worktree"],
    "conflito em arquivo da outra frente para a etapa e vai ao dono": [
        r"conflito[^.]*arquivo da outra frente[^.]*para[^.]*dono[^.]*recorte errou"],
}

LISTA_PROIBIDA = ["dado pessoal", "nome de pessoa", "instituição", "outro projeto", "caminho local",
                  "chave", "token", "senha", "infraestrutura"]

COMUNICADO = {
    "o nome da seção": [r"`## Comunicados para a outra frente`"],
    "escreve só no próprio arquivo vivo e ninguém no da outra": [
        r"escreve só no próprio arquivo vivo", r"Ninguém escreve no arquivo vivo da outra frente"],
    "entradas datadas, com prova": [
        r"entradas datadas", r"sempre com prova \(arquivo:linha, ou comando e saída\)"],
    "lê a seção da outra depois do rebase e trata antes de seguir": [
        r"depois do rebase, a frente lê essa seção no arquivo vivo da outra e trata o que a afeta antes de seguir"],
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
conferir("condutor: no limite devolve STATUS: limite e retoma pela linha `retomar`, com o paralelismo do `limite:`",
         condutor_retoma_no_limite(CONDUTOR))
conferir("condutor: retomando com a árvore suja, mantém o diff parcial e bloqueia o que é alheio",
         condutor_trata_arvore_suja(CONDUTOR))
conferir("condutor: no Claude Code delega pelo `Agent` e a etapa espera os retornos", condutor_no_claude(CONDUTOR))
conferir("condutor: no OpenCode, sem aninhamento, cada etapa é `opencode run --agent etapa`",
         condutor_no_opencode(CONDUTOR))
conferir("condutor: com a sessão pesada, um subagente condutor devolve um retorno por fase",
         condutor_com_sessao_pesada(CONDUTOR))
conferir("condutor: na sessão pesada o condutor é um subagente `etapa`, que manda cada etapa a um `etapa` novo, sem general-purpose",
         condutor_e_subagente_etapa(CONDUTOR))
conferir("condutor: o CLAUDE.md do kit troca a sessão nova por fase pelo laço",
         "Cada fase numa sessão nova" not in ler("CLAUDE.md") and "peça `etapa`" in ler("CLAUDE.md"))

# --- as frentes entre devs: o combinado de git da frente (D10), um caso por regra
conferir("frentes: o parágrafo do git da frente existe na skill", GIT_FRENTE != "")
for nome, pads in D10.items():
    conferir("frentes: a skill diz " + nome, todos(GIT_FRENTE, pads))
conferir("frentes: o push vem depois do rebase", push_depois_do_rebase(GIT_FRENTE))
conferir("frentes: integra sem trocar de branch, sem checkout nem switch", sem_trocar_de_branch(GIT_FRENTE))
conferir("frentes: o roteamento diz o worktree de cada frente",
         todos(WORKTREE_ROT, D10["um worktree por frente no mesmo computador"] + [r"`frente/<nome>`"]))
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

conferir("mutação: sem o tipo `etapa`, o condutor não é o subagente `etapa`",
         not condutor_e_subagente_etapa(CONDUTOR.replace("do tipo `etapa`", "do tipo geral")))
conferir("mutação: sem a etapa nova por subagente, o condutor não manda cada etapa a um `etapa`",
         not condutor_e_subagente_etapa(CONDUTOR.replace("subagente `etapa` novo", "subagente")))
conferir("mutação: citar general-purpose como condutor é reprovado",
         not condutor_e_subagente_etapa(CONDUTOR + "\nO condutor é um `general-purpose`.\n"))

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

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\nskill spec: revisão por cláusula, fonte citada, condutor e frentes, ok")
