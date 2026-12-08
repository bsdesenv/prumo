#!/usr/bin/env python3
"""O modelo juiz.md: quando o painel roda, quem julga, os prompts do painel e do cruzado, a triagem e o registro (AC-1502 e o "quem" do AC-1503 de 051226-7; D3 a D8, D11, D13 e D18).

Lê só pecas/spec/templates/juiz.md. Cada checagem é um padrão tolerante à redação, ancorado nos termos-chave (o plano
manda o sentido, não a vírgula), e cada caso roda também sobre um texto sem a exigência, e tem de reprovar: é o que faz
o caso poder falhar. Os oito mutantes são esses textos sem a exigência, um por caso que a exige.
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


def secao(texto, titulo):
    """O texto da seção `## titulo`, até a próxima seção ('' se não existe)."""
    marca = f"\n## {titulo}\n"
    if marca not in texto:
        return ""
    return texto.split(marca, 1)[1].split("\n## ", 1)[0]


def plano(texto):
    """O texto com a quebra de linha e o recuo de uma frase dobrada vistos como um espaço."""
    return re.sub(r"\s+", " ", texto)


def tem(texto, *padroes):
    """Todos os padrões aparecem no texto (sem distinguir caixa)."""
    t = plano(texto)
    return bool(texto) and all(re.search(p, t, re.I) for p in padroes)


def troca(texto, padrao, novo):
    """O texto com a primeira ocorrência do padrão trocada. Se o padrão não acha nada, o mutante seria vazio: falha alto."""
    mutante, n = re.subn(padrao, novo, texto, count=1, flags=re.I)
    if n != 1:
        raise SystemExit(f"mutante sem efeito: {padrao}")
    return mutante


TEMPLATE = ler("pecas/spec/templates/juiz.md")
QUANDO = secao(TEMPLATE, "Quando o painel roda")
QUEM = secao(TEMPLATE, "Quem julga")
PAINEL = secao(TEMPLATE, "Prompt do painel e do fechamento")
CRUZADO = secao(TEMPLATE, "Prompt do cruzado")
TRIAGEM = secao(TEMPLATE, "Triagem e registro")


# --- as exigências, cada uma sobre a seção que a prova
def quando(q):
    return tem(q, r"só o validador", r"na frente da fila, antes da aprovação, 1 juiz de `direção`", r"sem conferir linha",
               r"coerência sobre o plano, antes da primeira etapa", r"trava sobre o diff",
               r"depois da última etapa que as tem", r"Emenda que soma critérios",
               r"painel das tarefas que ela soma ou muda", r"Mecânica e texto:\*\* nenhum juiz")


def painel(p):
    """Alvo, lente, fonte e orçamento como `<...>`; e sem o que o corpo já diz (edição, veredito, bloco de retorno)."""
    return tem(p, r"Julgue `<o plano", r"pela lente `<lente>`", r"Fonte: `<os trechos",
               r"Orçamento: `<12, ou 6 no fechamento>` respostas") and not re.search(r"edite|veredito|conferido|```", p, re.I)


def cruzado(c):
    return tem(c, r"só o achado", r"não sabe quem o trouxe", r"o que a sessão acha dele", r"prova da refutação",
               r"`<id · prova · problema>`", r"Orçamento: 6 respostas")


def triagem(t):
    return tem(t, r"LIMITE", r"1 rodada só do que ficou sem conferir", r"orçamento de 6", r"ou o ponto ao dono",
               r"e só com `BLOQUEIA`", r"trouxe `BLOQUEIA`", r"sem segunda rodada", r"`Painel:`")


def achado_no_plano(t):
    return tem(t, r"vale para o achado no código da tarefa", r"dentro do escopo dela", r"achado no plano vai ao dono",
               r"linha `MONTAGEM:", r"correção proposta")


def quem(q):
    return tem(q, r"autor no degrau médio ou abaixo, `juiz-forte`", r"autor no forte, `juiz-medio`",
               r"sem `model` por disparo")


# --- os casos do AC-1502 e o "quem" do AC-1503
conferir("quando: fila, coerência antes de rodar, trava no diff, emenda e nenhum na mecânica", quando(QUANDO))
conferir("painel: alvo, lente, fonte e orçamento, sem repetir o corpo", painel(PAINEL))
conferir("cruzado: só o achado, sem autoria nem posição, e a prova da refutação", cruzado(CRUZADO))
conferir("triagem, LIMITE, fechamento com BLOQUEIA e registro com Painel", triagem(TRIAGEM))
conferir("triagem: o código da tarefa se corrige, o plano vai ao dono", achado_no_plano(TRIAGEM))
conferir("quem: forte para o autor médio, médio para o forte, sem model por disparo", quem(QUEM))

# --- os oito mutantes: cada um tira uma exigência, e o caso dela tem de reprovar
conferir("mutação: sem o juiz de direção na frente da fila, o quando não vale",
         not quando(troca(QUANDO, r"na frente da fila, antes da aprovação, 1 juiz de `direção`",
                          "na frente da fila, antes da aprovação, nenhum juiz")))
conferir("mutação: sem a trava sobre o diff, o quando não vale",
         not quando(troca(QUANDO, r"trava sobre o diff", "trava sobre o plano")))
conferir("mutação: sem a lente entre os `<...>`, o painel não vale",
         not painel(troca(PAINEL, r"pela lente `<lente>`", "pela lente `direção`")))
conferir("mutação: com 'nunca edite' no prompt do painel, o painel não vale",
         not painel(troca(PAINEL, r"Julgue ", "Nunca edite. Julgue ")))
conferir("mutação: sem 'só o achado' no cruzado, o cruzado não vale",
         not cruzado(troca(CRUZADO, r"só o achado", "o achado e o contexto")))
conferir("mutação: sem as duas saídas do LIMITE, a triagem não vale",
         not triagem(troca(TRIAGEM, r"ou o ponto ao dono", "e segue com o que tem")))
conferir("mutação: sem o fechamento só com BLOQUEIA, a triagem não vale",
         not triagem(troca(TRIAGEM, r"e só com `BLOQUEIA`", "e com qualquer achado")))
conferir("mutação: sem o achado no plano ao dono na triagem, a triagem não vale",
         not achado_no_plano(troca(TRIAGEM, r"achado no plano vai ao dono", "achado no plano se corrige aqui")))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\njuiz-prompts: cinco casos do AC-1502, o quem do AC-1503 e os oito mutantes, ok")
