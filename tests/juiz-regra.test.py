#!/usr/bin/env python3
"""T-1506 (plano 051226-7): a skill, o roteamento e a revisão apontam a peça do juiz (AC-1505), e o executor só
sinaliza o achado no plano, que o dono corrige (AC-1510, D18).

Cada caso lê as peças do kit e tem um mutante que o reprova. Molde: tests/skill-spec.test.py.

    python3 tests/juiz-regra.test.py
"""
import json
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
    """Da linha do título (## ou ###) até o próximo título de mesmo nível ou acima, ou o `---`."""
    m = re.search(r"^(#{1,3}) " + re.escape(titulo) + r"\s*$(.*?)(?=^#{1,3} |^---$|\Z)", texto, re.S | re.M)
    return m.group(2) if m else ""


def paragrafo(texto, inicio):
    """O parágrafo (blocos separados por linha em branco) que começa com `inicio`, ou vazio."""
    for p in texto.split("\n\n"):
        if p.lstrip().startswith(inicio):
            return p
    return ""


SPECIFY = secao(SKILL, "SPECIFY (sempre)")
REVISAO = secao(SKILL, "O passo de revisão")
CONDUTOR = secao(SKILL, "Conduzir a fase")
MONTAGEM_SKILL = secao(SKILL, "Erro de montagem")
MONTAGEM_ROT = secao(ROTEAMENTO, "Erro de montagem")
JUIZES = paragrafo(REVISAO, "**Os juízes.**")
MODEL_ROT = paragrafo(ROTEAMENTO, "O `model` por disparo segue proibido")
ESFORCO_ROT = paragrafo(ROTEAMENTO, "**O esforço do executor é fixo")

# ---------------------------------------------------------------- AC-1505


def paragrafo_os_juizes(par, revisao):
    """O parágrafo existe depois da tabela de triagem e traz o proporcional, o painel, o juiz de direção na frente
    da fila, nenhum juiz na mecânica e no texto, e o procedimento em spec/_fontes/juiz.md."""
    return (par != ""
            and "| Errado |" in revisao
            and revisao.index("| Errado |") < revisao.find(par)
            and "proporcional ao risco" in par
            and "(`painel:`)" in par
            and "1 juiz de direção" in par
            and "frente" in par and "antes da aprovação" in par and "sem conferir linha" in par
            and "mecânica e texto, nenhum juiz" in par
            and "`spec/_fontes/juiz.md`" in par)


def validador_e_direcao_antes_da_aprovacao(specify):
    """No SPECIFY, onde o plano vai ao dono: o validador, e 1 juiz de direção se o plano esperou na fila."""
    return ("antes de pedir a aprovação, o validador, e 1 juiz de direção se o plano esperou na fila" in specify
            and "antes de perguntar se pode executar" in specify)


def segunda_opiniao_aponta_os_juizes(revisao, template):
    """A frase "Sem segunda opinião" da skill e a do revisao-fechamento.md apontam **Os juízes**."""
    return ("Sem segunda opinião aqui: o contraditório é dos juízes, em **Os juízes**" in revisao
            and "segunda opinião aqui, porque o\n> contraditório é dos juízes, em **Os juízes**" in template
            and "juízes do nível da tarefa" not in revisao + template)


def roteamento_sem_model_por_disparo(par, esforco, texto):
    """O parágrafo vem logo depois de "O esforço do executor é fixo" e diz: model por disparo proibido no juiz, o
    agente escolhido pelo degrau do autor."""
    return (par != "" and esforco != ""
            and texto.find(esforco + "\n\n" + par) != -1
            and "O `model` por disparo segue proibido também no juiz" in par
            and "`juiz-forte` ou `juiz-medio`" in par
            and "pelo degrau do autor" in par
            and "o modelo é o do agente" in par
            and "`spec/_fontes/juiz.md`" in par)


def conduzir_juiz_de_trava(conduzir):
    """Conduzir a fase manda o juiz de trava sobre o diff, depois da última etapa com tarefa de trava."""
    return ("depois da última etapa com tarefa na lente `trava e segurança` do `painel:`, o juiz de trava sobre "
            "o diff dessas tarefas, antes da próxima" in conduzir)


def sem_triagem_cruzado_nem_registro(par):
    """O parágrafo só aponta o juiz.md: não traz o cruzado, as marcas do cruzado e da triagem, nem o registro."""
    proibidos = ("cruzado", "CONFIRMADO", "REFUTADO", "BLOQUEIA", "CORRIGE", "Aceitos:", "Rebatidos:", "Ao dono:",
                 "Fechamento:", "## Conferência", "LIMITE")
    return par != "" and not any(p in par for p in proibidos)


conferir("skill: o parágrafo Os juízes aponta o painel e o juiz.md", paragrafo_os_juizes(JUIZES, REVISAO))
conferir("skill: o validador e o juiz de direção antes da aprovação", validador_e_direcao_antes_da_aprovacao(SPECIFY))
conferir("a frase Sem segunda opinião aponta Os juízes", segunda_opiniao_aponta_os_juizes(REVISAO, TEMPLATE))
conferir("roteamento: sem model por disparo, o juiz pelo agente",
         roteamento_sem_model_por_disparo(MODEL_ROT, ESFORCO_ROT, ROTEAMENTO))
conferir("conduzir: o juiz de trava sobre o diff, depois da etapa", conduzir_juiz_de_trava(CONDUTOR))
conferir("skill: sem triagem, cruzado nem registro", sem_triagem_cruzado_nem_registro(JUIZES))

# ---------------------------------------------------------------- AC-1510 (D18)


def regra_sinaliza(texto):
    """Achado no plano (juiz, etapa ou sessão) se sinaliza com a linha MONTAGEM: e a correção em texto ao dono, que
    emenda o plano; quem executa não edita o plano durante a execução."""
    return ("Achado no **plano**, de juiz, `etapa` ou sessão, se sinaliza, não se corrige" in texto
            and "a linha `MONTAGEM:` e a correção proposta, em texto, vão à sessão, que emenda o plano" in texto
            and "quem executa não edita o plano durante a execução, salvo o status, os registros e a emenda da sessão" in texto)


def regra_bloqueio(texto):
    """O bloqueio para a tarefa afetada e avisa o humano; no projeto instalado, vai à spec."""
    return ("Se o achado muda AC, contrato, decisão ou entrega, a tarefa afetada para e o dono é avisado" in texto
            and "em projeto instalado, o bloqueante vai também à spec "
                "(`## Comunicados` do arquivo vivo e `spec/estado.md`)" in texto)


def regra_codigo_contra_plano(texto):
    """"Corrija antes de seguir" vale para o código da tarefa, dentro do escopo; o plano vai ao dono."""
    return "\"Corrija antes de seguir\" vale para o achado no **código** da tarefa, dentro do escopo dela." in texto


def regra_registro(texto):
    """Registrar Conferência e Execução segue sendo escrita de registro, permitida."""
    return "Registrar `## Conferência` e `## Execução` é escrita de registro e segue permitida" in texto


def regra_leva_ao_dono(texto):
    """A sessão leva ao dono, que corrige a origem; "a sessão corrige a origem" sai."""
    return ("a sessão corrige o plano por emenda, registra e segue" in texto
            and "a sessão corrige a origem" not in texto
            and "Quem corrige a origem é a sessão" not in texto)


def nos_dois(regra, skill, rot):
    return regra(skill) and regra(rot)


def regra_quem_corrige_no_bullet(skill):
    b = [l for l in skill.split("\n") if l.startswith("- **Quem corrige.**")]
    return len(b) == 1 and regra_sinaliza(b[0]) and regra_bloqueio(b[0]) and regra_codigo_contra_plano(b[0]) \
        and regra_registro(b[0])


conferir("regra: achado no plano é sinalizado à sessão, e o executor não edita o plano durante a execução",
         nos_dois(regra_sinaliza, MONTAGEM_SKILL, MONTAGEM_ROT) and regra_quem_corrige_no_bullet(MONTAGEM_SKILL))
conferir("regra: o que muda AC, contrato, decisão ou entrega para a tarefa, avisa o dono e vai à spec do projeto instalado",
         nos_dois(regra_bloqueio, MONTAGEM_SKILL, MONTAGEM_ROT))
conferir("regra: corrija antes de seguir vale para o código da tarefa",
         nos_dois(regra_codigo_contra_plano, MONTAGEM_SKILL, MONTAGEM_ROT))
conferir("regra: Conferência e Execução seguem como escrita de registro",
         nos_dois(regra_registro, MONTAGEM_SKILL, MONTAGEM_ROT))
conferir("regra: a sessão corrige o plano por emenda, registra e segue",
         nos_dois(regra_leva_ao_dono, MONTAGEM_SKILL, MONTAGEM_ROT))

# ---------------------------------------------------------------- o que a edição não tira (tests/montagem.test.py)
conferir("montagem: a linha MONTAGEM: e a frase da aprovação seguem na skill e no roteamento",
         "`MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`" in MONTAGEM_SKILL
         and "`MONTAGEM: <o que> · <arquivo:linha> · <plano e tarefa envolvidos>`" in MONTAGEM_ROT
         and "antes de gravar `status: aprovado`" in MONTAGEM_SKILL
         and "Antes de gravar `status: aprovado`" in MONTAGEM_ROT)

# ---------------------------------------------------------------- mutantes: o texto sem a exigência reprova o caso
conferir("mutação: sem \"proporcional\", o parágrafo Os juízes reprova",
         not paragrafo_os_juizes(JUIZES.replace("proporcional ao risco", "conforme o risco"), REVISAO))
conferir("mutação: sem `spec/_fontes/juiz.md`, o parágrafo Os juízes reprova",
         not paragrafo_os_juizes(JUIZES.replace("`spec/_fontes/juiz.md`", "o modelo"), REVISAO))
conferir("mutação: sem o juiz de direção antes da aprovação, o SPECIFY reprova",
         not validador_e_direcao_antes_da_aprovacao(
             SPECIFY.replace("antes de pedir a aprovação, o validador, e 1 juiz de direção se o plano esperou na fila",
                             "antes de pedir a aprovação, o validador")))
conferir("mutação: sem \"sem `model` por disparo\", o roteamento reprova",
         not roteamento_sem_model_por_disparo(
             MODEL_ROT.replace("O `model` por disparo segue proibido também no juiz", "O modelo segue o do agente"),
             ESFORCO_ROT, ROTEAMENTO.replace("O `model` por disparo segue proibido também no juiz",
                                             "O modelo segue o do agente")))
conferir("mutação: sem o juiz de trava em Conduzir a fase, o caso reprova",
         not conduzir_juiz_de_trava(CONDUTOR.replace("o juiz de trava sobre o diff dessas tarefas", "a sessão")))
conferir("mutação: a palavra \"cruzado\" posta na skill reprova o caso de não repetir",
         not sem_triagem_cruzado_nem_registro(JUIZES + " O cruzado confirma ou refuta."))
conferir("mutação: o registro posto na skill reprova o caso de não repetir",
         not sem_triagem_cruzado_nem_registro(JUIZES + " Aceitos: e Rebatidos: vão ao plano."))
conferir("mutação: a frase \"Sem segunda opinião\" antiga na skill reprova",
         not segunda_opiniao_aponta_os_juizes(
             REVISAO.replace("em **Os juízes**", "do nível da tarefa"), TEMPLATE))

SEM_DONO = "à sessão, que emenda o plano"
SEM_PROIBICAO = "quem executa não edita o plano durante a execução, salvo o status, os registros e a emenda da sessão"
SEM_BLOQUEIO = "Se o achado muda AC, contrato, decisão ou entrega, a tarefa afetada para e o dono é avisado"
SEM_SPEC = "em projeto instalado, o bloqueante vai também à spec (`## Comunicados` do arquivo vivo e `spec/estado.md`)"
SEM_RESSALVA = "\"Corrija antes de seguir\" vale para o achado no **código** da tarefa, dentro do escopo dela. "
SEM_REGISTRO = "Registrar `## Conferência` e `## Execução` é escrita de registro e segue permitida"
LEVA = "a sessão corrige o plano por emenda, registra e segue"


def regra_inteira(skill, rot):
    return all(nos_dois(r, skill, rot) for r in (regra_sinaliza, regra_bloqueio, regra_codigo_contra_plano,
                                                 regra_registro, regra_leva_ao_dono)) \
        and regra_quem_corrige_no_bullet(skill)


def mutante_regra(nome, antigo, novo):
    """O texto sem a exigência, na skill ou no roteamento, reprova a regra inteira."""
    ok_skill = MONTAGEM_SKILL.count(antigo) >= 1 and MONTAGEM_ROT.count(antigo) >= 1
    sem_na_skill = not regra_inteira(MONTAGEM_SKILL.replace(antigo, novo), MONTAGEM_ROT)
    sem_no_rot = not regra_inteira(MONTAGEM_SKILL, MONTAGEM_ROT.replace(antigo, novo))
    conferir("mutação: regra do executor " + nome + ", na skill e no roteamento reprova",
             ok_skill and sem_na_skill and sem_no_rot)


mutante_regra("sem \"a sessão emenda\"", SEM_DONO, "ao dono")
mutante_regra("sem \"não edita Contratos, AC, `escreve`, `depende` nem decisões\"", SEM_PROIBICAO,
              "quem executa corrige o plano na execução")
mutante_regra("sem o bloqueio e o aviso ao humano", SEM_BLOQUEIO, "Se o achado muda AC, a tarefa segue")
mutante_regra("sem a spec do projeto instalado", SEM_SPEC, "em projeto instalado, nada mais")
mutante_regra("sem a ressalva do código", SEM_RESSALVA, "\"Corrija antes de seguir\" vale para tudo. ")
mutante_regra("sem a escrita de registro", SEM_REGISTRO, "Registrar `## Conferência` e `## Execução` é proibido")
mutante_regra("com \"a sessão corrige a origem\" de volta", LEVA, "a sessão corrige a origem")

# ---------------------------------------------------------------- AC-1506 e AC-1508 (T-1507)

DOCUMENTACAO = ler("docs/DOCUMENTACAO.md")
COMO_REPLICAR = ler("COMO-REPLICAR.md")
ATUALIZAR = ler("ATUALIZAR.md")
CHANGELOG = ler("CHANGELOG.md")
DOCS = (DOCUMENTACAO, COMO_REPLICAR, ATUALIZAR, CHANGELOG)
TERMOS_DA_REGRA = ("painel", "spec/trava.txt", "orçamento", "cruzado", "## Conferência")
JUIZES_NO_ROTEIRO = (".claude/agents/juiz-forte.md", ".claude/agents/juiz-medio.md",
                     ".opencode/agents/juiz-forte.md", ".opencode/agents/juiz-medio.md")


def docs_dizem_a_regra(docs):
    """Cada doc nomeia os dois agentes, e o conjunto diz o painel (com o spec/trava.txt), o orçamento, o cruzado e o
    registro."""
    juntos = "\n".join(docs)
    return all("juiz-forte" in d and "juiz-medio" in d for d in docs) \
        and all(t in juntos for t in TERMOS_DA_REGRA)


def lista_a_mao(t):
    """Os destinos que o roteiro lista à mão, no formato `"destino|descrição"` (a lista saiu: o atualizar a cobre)."""
    return set(re.findall(r'^\s*"([\w./-]+)\|[^"\n]*"\s*\\?$', t, re.M))


def manda_ler_a_saida(t):
    """Um parágrafo do roteiro diz que as instâncias que faltam saem do atualizar (`falta`, `voltou`, o maquina.json)."""
    return any("instâncias que faltam" in p and all(k in p for k in ("`atualizar.py`", "`maquina.json`", "`falta`",
                                                                     "`voltou`", "`--aplicar`"))
               for p in t.split("\n\n"))


def quatro_juizes_no_manifesto(m):
    """Os quatro juízes são instâncias do manifesto, cada um com o sinal do runtime dele: o atualizar os traz quando faltam."""
    sinais = {i["destino"]: i["sinal"] for i in m["instancias"]}
    return all(sinais.get(d) == d.split("/")[0].lstrip(".") for d in JUIZES_NO_ROTEIRO)


def juizes_no_roteiro(m, t):
    """Os quatro juízes saem do atualizar, que o roteiro manda ler, e o roteiro não guarda lista à mão que os deixe de fora."""
    return quatro_juizes_no_manifesto(m) and manda_ler_a_saida(t) and not lista_a_mao(t)


conferir("a documentação: os dois agentes, o painel, o orçamento, o cruzado e o registro", docs_dizem_a_regra(DOCS))
MANIFESTO = json.loads(ler("maquina.json"))
conferir("ATUALIZAR.md: os quatro juízes são instâncias do manifesto, e o roteiro manda ler a saída do atualizar que os traz",
         juizes_no_roteiro(MANIFESTO, ATUALIZAR))
conferir("mutação: sem o `juiz-forte` do Claude Code nas instâncias do manifesto, o caso reprova",
         not juizes_no_roteiro({"instancias": [i for i in MANIFESTO["instancias"]
                                               if i["destino"] != ".claude/agents/juiz-forte.md"]}, ATUALIZAR))
conferir("mutação: sem o parágrafo que manda ler a saída do atualizar, o caso reprova",
         not juizes_no_roteiro(MANIFESTO, ATUALIZAR.replace("instâncias que faltam", "x")))
conferir("mutação: uma lista à mão no roteiro, o caso reprova",
         not juizes_no_roteiro(MANIFESTO, ATUALIZAR + '\n  ".claude/agents/pleno.md|x" \\\n'))
conferir("mutação: sem o spec/trava.txt na documentação, o caso reprova",
         not docs_dizem_a_regra([d.replace("spec/trava.txt", "trava") for d in DOCS]))

CLAUDE_MD = ler("CLAUDE.md")
PAINEL_NO_CLAUDE = ("- Juízes: o painel é o que `verificar-plano.sh` imprime, e o procedimento está em "
                    "`pecas/spec/templates/juiz.md`; plano que esperou na fila, 1 juiz de direção antes da aprovação. "
                    "Achado sem prova não conta: é dispensado, com o motivo.")


def claude_aponta_painel_e_peca(t):
    """O CLAUDE.md do kit aponta o painel do validador e a peça do juiz, no lugar da regra solta."""
    return PAINEL_NO_CLAUDE in t and "Juiz só para desenho novo ou trava" not in t


conferir("CLAUDE.md: aponta o painel do validador e a peça", claude_aponta_painel_e_peca(CLAUDE_MD))
conferir("mutação: sem o painel do validador no CLAUDE.md, o caso reprova",
         not claude_aponta_painel_e_peca(CLAUDE_MD.replace("o painel é o que `verificar-plano.sh` imprime",
                                                           "o painel é o da cabeça")))

# ---------------------------------------------------------------- a regra do `escreve` (execução livre dentro da frente)
REGRA_A = "O `escreve` é previsão. Quem executa muda também o arquivo de fora dele que o AC ou o teste pedir, e o diz no retorno. Não toca no arquivo de outra frente, no de tarefa que roda ao mesmo tempo, nem no de trava. AC, contrato e decisão do plano não mudam na execução. No teste, muda só a afirmação que o AC mudou: nada se apaga, pula nem afrouxa."
PECAS_REGRA_A = ["pecas/claude/agents/etapa.md", "pecas/opencode/agents/etapa.md", "pecas/claude/agents/pleno.md",
                 "pecas/opencode/agents/pleno.md", "pecas/claude/agents/mecanico.md", "pecas/opencode/agents/mecanico.md",
                 "pecas/spec/SKILL.md", "pecas/spec/templates/roteamento.md"]
sem_regra_a = [f for f in PECAS_REGRA_A if REGRA_A not in ler(f)]
conferir("regra A: a frase inteira está na etapa, no pleno, no mecanico (nos dois runtimes), na SKILL e no roteamento"
         + (": falta em " + ", ".join(sem_regra_a) if sem_regra_a else ""), not sem_regra_a)
for trecho in ("nada se apaga, pula nem afrouxa", "AC, contrato e decisão do plano não mudam na execução"):
    conferir("mutação: a regra A sem \"" + trecho + "\" reprova",
             REGRA_A.replace(trecho, "") != REGRA_A and all(REGRA_A.replace(trecho, "") not in ler(f) for f in PECAS_REGRA_A))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\njuiz-regra: a skill, o roteamento e a revisão apontam a peça; o executor só sinaliza o plano, ok")
