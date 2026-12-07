#!/usr/bin/env python3
"""O corpo do juiz é isento, cético, só lê, prova o que acha e cumpre o orçamento (AC-1500, D1, D2, D6, D11 e D16 de 051226-7).

Lê manutencao/agentes/juiz.md e, nos cabeçalhos, as quatro peças geradas em pecas/. Cada regra é conferida por expressão tolerante à redação, ancorada nos
termos-chave (o plano manda o sentido, não a vírgula), e cada checagem roda também sobre um texto sem a
exigência, e tem de reprovar: é o que faz o caso poder falhar.
"""
import json
import os
import re
import sys

AQUI =os.path.dirname(os.path.abspath(__file__))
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


# --- as regras do corpo
def isencao(t):
    return tem(secao(t, "Regras"), r"recebe o plano \(ou o diff\) e uma lente",
               r"nunca a conclusão do autor nem a de outro juiz", r"ignore-a e diga no retorno")


def ceticismo(t):
    return tem(secao(t, "Regras"), r"cético e sem bajulação", r"não tem cota", r"não precisa achar nada",
               r"nada achado.{0,20}lista o que conferiu", r"`CONFERIDO:`")


def so_leitura(t):
    return tem(secao(t, "Regras"), r"só leia", r"cópia numa pasta temporária", r"nunca edite nem commite")


def prova(t):
    return tem(secao(t, "Regras"), r"sem prova \(`arquivo:linha`, ou comando e saída\) não conta",
               r"`DISPENSADO:` com o motivo")


def escopo(t):
    return tem(secao(t, "Regras"), r"leia o que o prompt cita", r"para provar um achado", r"não varra o repositório")


def orcamento(t):
    return tem(secao(t, "Regras"), r"orçamento é de 12 respostas", r"leituras e buscas independentes vão na mesma resposta",
               r"`LIMITE:` e `VEREDITO: não fecha`")


def fora_da_lente(t):
    return tem(secao(t, "Regras"), r"fugir da lente vai a `NOTA`, no máximo uma linha")


def formato(t):
    """O formato do painel: os campos na ordem, os tetos e o VEREDITO por último."""
    r = secao(t, "Retorno")
    if not r:
        return False
    bloco = r.split("```")[1] if r.count("```") >= 2 else ""
    campos = ("CONFERIDO:", "BLOQUEIA|CORRIGE|NOTA", "DISPENSADO:", "LIMITE:", "VEREDITO:")
    pos = [bloco.find(c) for c in campos]
    ultima = [l for l in bloco.strip().splitlines() if l.strip()][-1:] or [""]
    return (all(p >= 0 for p in pos) and pos == sorted(pos)
            and re.fullmatch(r"VEREDITO: fecha \| não fecha", ultima[0].strip()) is not None
            and tem(bloco, r"até 3 linhas por achado, até 6 achados")
            and tem(r, r"até 19 linhas", r"`fecha` só sem `BLOQUEIA` e sem `CORRIGE`"))


def limite_no_retorno(t):
    return tem(secao(t, "Retorno"), r"LIMITE: <o que ficou sem conferir> +\(só no orçamento\)")


def cruzado(t):
    return tem(secao(t, "Retorno"), r"cruzado", r"<CONFIRMADO\|REFUTADO> · <id do achado> · <a prova que reproduziu, ou a prova da refutação>")


CORPO = ler("manutencao/agentes/juiz.md")

conferir("corpo: o juiz.md existe, com a nota do OpenCode e as seções Fonte de verdade, Regras e Retorno",
         tem(CORPO, r"^# <NOME DO PROJETO> — Juiz", r"No OpenCode") and all(secao(CORPO, s) for s in ("Fonte de verdade", "Regras", "Retorno")))
conferir("isenção: recebe o plano ou o diff e uma lente", isencao(CORPO))
conferir("ceticismo: sem bajulação, sem cota", ceticismo(CORPO))
conferir("só leitura: prova em cópia temporária", so_leitura(CORPO))
conferir("prova: achado sem prova é dispensado com o motivo", prova(CORPO))
conferir("escopo: lê o que o prompt cita e não varre o repositório", escopo(CORPO))
conferir("orçamento: 12 respostas, em lote, e o LIMITE", orcamento(CORPO))
conferir("nada fora da lente: vai a NOTA, em uma linha", fora_da_lente(CORPO))
conferir("formato: até 6 achados de 3 linhas e o VEREDITO", formato(CORPO))
conferir("formato: o LIMITE só no orçamento", limite_no_retorno(CORPO))
conferir("formato: o cruzado, CONFIRMADO ou REFUTADO com a prova", cruzado(CORPO))

# --- cada checagem reprova o texto sem a exigência
conferir("mutação: sem o 'nunca a conclusão do autor', a isenção não vale",
         not isencao(troca(CORPO, r"Nunca a conclusão do autor nem a de outro juiz", "A conclusão do autor ajuda")))
conferir("mutação: com cota, o ceticismo não vale",
         not ceticismo(troca(CORPO, r"não tem cota", "tem cota de três achados")))
conferir("mutação: sem 'nunca edite nem commite', a leitura não vale",
         not so_leitura(troca(CORPO, r"nunca edite nem commite", "edite se precisar")))
conferir("mutação: achado sem prova que conta, a prova não vale",
         not prova(troca(CORPO, r"não conta:", "conta:")))
conferir("mutação: varrendo o repositório, o escopo não vale",
         not escopo(troca(CORPO, r"não varra o repositório", "varra o repositório")))
conferir("mutação: sem o lote na mesma resposta, o orçamento não vale",
         not orcamento(troca(CORPO, r"vão na mesma\s+resposta", "vão em respostas separadas")))
conferir("mutação: com 30 respostas, o orçamento não vale",
         not orcamento(troca(CORPO, r"12 respostas", "30 respostas")))
conferir("mutação: fora da lente sem teto de uma linha, a regra não vale",
         not fora_da_lente(troca(CORPO, r"no máximo uma linha", "à vontade")))
conferir("mutação: sem a linha do VEREDITO, o formato não vale",
         not formato(troca(CORPO, r"\nVEREDITO: fecha \| não fecha", "")))
conferir("mutação: sem os 6 achados, o formato não vale",
         not formato(troca(CORPO, r"até 6 achados", "sem teto de achados")))
conferir("mutação: sem o LIMITE só no orçamento, o formato não vale",
         not limite_no_retorno(troca(CORPO, r"\(só no orçamento\)", "(sempre)")))
conferir("mutação: sem o cruzado, o formato não vale",
         not cruzado(troca(CORPO, r"<CONFIRMADO\|REFUTADO>", "<VALE>")))

# --- os cabeçalhos das quatro peças geradas (AC-1501, D10 e o texto decidido "Os cabeçalhos")
RUNTIMOS = ("claude", "opencode")
NOMES = ("juiz-forte", "juiz-medio")
MODELO_D10 = {  # o mesmo corpo; o modelo é o do papel do frontmatter, que muda por runtime (D10)
    "claude": {"juiz-forte": "<MODELO_PRINCIPAL>", "juiz-medio": "<MODELO_PLENO>"},
    "opencode": {"juiz-forte": "<MODELO_PLENO>", "juiz-medio": "<MODELO_PRINCIPAL>"},
}


def cabecalho(texto):
    """O cabeçalho da peça, entre os dois --- iniciais ('' se não tem)."""
    if not texto.startswith("---\n") or "\n---\n" not in texto[4:]:
        return ""
    return texto[4:].split("\n---\n", 1)[0]


def sem_edit_nem_write(rt, h):
    """No Claude, Edit e Write fora de tools; no OpenCode, edit e write em deny."""
    if rt == "claude":
        m = re.search(r"^tools: (.*)$", h, re.M)
        return m is not None and not {"Edit", "Write"} & {t.strip() for t in m.group(1).split(",")}
    return all(re.search(rf"^  {c}: deny$", h, re.M) for c in ("edit", "write"))


def teto_de_20(rt, h):
    """maxTurns no Claude e steps no OpenCode, com 20."""
    chave = "maxTurns" if rt == "claude" else "steps"
    return re.search(rf"^{chave}: 20$", h, re.M) is not None


def modelo_da_d10(rt, nome, h):
    m = re.search(r"^model: (.*)$", h, re.M)
    return m is not None and m.group(1) == MODELO_D10[rt][nome]


CABECALHOS = {(rt, n): cabecalho(ler(f"pecas/{rt}/agents/{n}.md")) for rt in RUNTIMOS for n in NOMES}


def cabecalhos_ok(H):
    return all(sem_edit_nem_write(rt, H[rt, n]) and teto_de_20(rt, H[rt, n]) for rt in RUNTIMOS for n in NOMES)


def modelos_ok(H):
    return all(modelo_da_d10(rt, n, H[rt, n]) for rt in RUNTIMOS for n in NOMES)


conferir("cabeçalhos: sem Edit nem Write, teto de 20 turnos, nos dois runtimes", cabecalhos_ok(CABECALHOS))
conferir("cabeçalhos: o modelo de cada juiz é o do papel da D10", modelos_ok(CABECALHOS))

# --- cada checagem reprova o cabeçalho sem a exigência
conferir("mutação: Edit somado ao tools do juiz, o cabeçalho não vale",
         not cabecalhos_ok({**CABECALHOS, ("claude", "juiz-forte"): troca(CABECALHOS[("claude", "juiz-forte")], r"tools: Read", "tools: Edit, Read")}))
conferir("mutação: edit liberado no OpenCode, o cabeçalho não vale",
         not cabecalhos_ok({**CABECALHOS, ("opencode", "juiz-medio"): troca(CABECALHOS[("opencode", "juiz-medio")], r"  edit: deny", "  edit: allow")}))
conferir("mutação: teto de 40 turnos, o cabeçalho não vale",
         not cabecalhos_ok({**CABECALHOS, ("opencode", "juiz-medio"): troca(CABECALHOS[("opencode", "juiz-medio")], r"steps: 20", "steps: 40")}))
conferir("mutação: modelo trocado entre os papéis, o modelo não vale",
         not modelos_ok({**CABECALHOS, ("claude", "juiz-forte"): troca(CABECALHOS[("claude", "juiz-forte")], r"model: <MODELO_PRINCIPAL>", "model: <MODELO_PLENO>")}))

# --- o manifesto copia os quatro juízes e o modelo, cada um com a origem, o sinal e as lacunas da D10 (AC-1506)
ESPERADO_JUIZ = {
    ".claude/agents/juiz-forte.md": ("pecas/claude/agents/juiz-forte.md", "claude", ["<NOME DO PROJETO>", "<MODELO_PRINCIPAL>"]),
    ".claude/agents/juiz-medio.md": ("pecas/claude/agents/juiz-medio.md", "claude", ["<NOME DO PROJETO>", "<MODELO_PLENO>"]),
    ".opencode/agents/juiz-forte.md": ("pecas/opencode/agents/juiz-forte.md", "opencode", ["<NOME DO PROJETO>", "<MODELO_PLENO>"]),
    ".opencode/agents/juiz-medio.md": ("pecas/opencode/agents/juiz-medio.md", "opencode", ["<NOME DO PROJETO>", "<MODELO_PRINCIPAL>"]),
    "spec/_fontes/juiz.md": ("pecas/spec/templates/juiz.md", "spec", []),
}


def manifesto_juizes(m):
    """True se cada destino dos juízes e do modelo tem uma entrada, com a origem, o sinal e as lacunas esperadas."""
    por_destino = {}
    for chave in ("pecas", "instancias"):
        for e in m[chave]:
            por_destino.setdefault(e["destino"], []).append(e)
    for destino, (origem, sinal, lacunas) in ESPERADO_JUIZ.items():
        achados = por_destino.get(destino, [])
        if len(achados) != 1 or achados[0]["origem"] != origem or achados[0]["sinal"] != sinal \
                or achados[0].get("lacunas") != lacunas or achados[0]["executavel"] is not False:
            return False
    return True


with open(os.path.join(RAIZ, "maquina.json"), encoding="utf-8") as f:
    MANIFESTO = json.load(f)
conferir("manifesto: os quatro agentes e as lacunas de cada um", manifesto_juizes(MANIFESTO))
# o mutante troca a lacuna do modelo do juiz-forte do Claude, e a checagem tem de reprovar
mutante = json.loads(json.dumps(MANIFESTO))
for e in mutante["instancias"]:
    if e["destino"] == ".claude/agents/juiz-forte.md":
        e["lacunas"] = ["<NOME DO PROJETO>", "<MODELO_PLENO>"]
conferir("mutação: o juiz-forte do Claude com a lacuna do médio, o manifesto não vale", not manifesto_juizes(mutante))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\njuiz: corpo isento, cético, só leitura, prova, orçamento e formato, ok")
