#!/usr/bin/env python3
"""Harness do erro de montagem: a linha MONTAGEM: está nas peças dos executores, no manifesto, na skill e no
roteamento; a skill manda rodar a conferência conjunta antes de gravar status aprovado; e o catálogo
erros-de-montagem.md tem as onze classes, e toda `Checagem:` é um caso que existe no arquivo do `Caso:` (ou `juiz`,
que aponta para o corpo do juiz). Nenhuma classe diz `sem checagem` (AC-1609).

Os casos ficam em casos(raiz), para rodar igual no kit real e nas cópias dos mutantes. Os mutantes provam
que o teste acusa o que diz acusar: cada um troca um trecho numa cópia do kit e algum caso tem de reprovar.
Roda de qualquer diretório: a raiz é a pasta pai de tests/.
"""
import json
import os
import re
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

EXECUTORES = ("etapa", "pleno", "mecanico", "levantamento")
FONTES = [f"manutencao/agentes/{n}.md" for n in EXECUTORES]
PECAS_CLAUDE = [f"pecas/claude/agents/{n}.md" for n in EXECUTORES]
PECAS_OPENCODE = [f"pecas/opencode/agents/{n}.md" for n in ("etapa", "pleno", "mecanico")]
JUIZ = ["manutencao/agentes/juiz.md", "pecas/spec/templates/juiz.md"]
CATALOGO = "pecas/spec/templates/erros-de-montagem.md"
SKILL = "pecas/spec/SKILL.md"
ROTEAMENTO = "pecas/spec/templates/roteamento.md"
VALIDADORES = ["pecas/scripts/verificar-plano.sh", "pecas/scripts/verificar.test.sh"]
MANIFESTO = "maquina.json"
MARCA = "MONTAGEM:"
FRASE_APROVACAO = "antes de gravar `status: aprovado`"
SEM_CHECAGEM = "sem checagem: pendência ao dono"
JUIZ_CORPO = "manutencao/agentes/juiz.md"
APOSENTADORIA = "tests/aposentadoria.test.py"
CLASSES = ("escreve-sem-depois", "depois-so-na-prosa", "ciclo-de-depois", "verifica-impossivel-no-kit",
           "contrato-diverge-do-ac", "escreve-sem-o-teste", "aposentadoria-faltando", "linha-citada-defasada",
           "verificacao-casa-consigo", "peca-contradiz-ac", "uso-entre-frentes")
# Tudo o que os casos leem: é o que a cópia de cada mutante leva, no mesmo caminho relativo. Inclui os arquivos
# dos Caso: do catálogo (o validador e a aposentadoria).
LIDOS = (FONTES + PECAS_CLAUDE + PECAS_OPENCODE + JUIZ + [CATALOGO, SKILL, ROTEAMENTO, MANIFESTO, APOSENTADORIA]
         + VALIDADORES)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(raiz, rel):
    """O arquivo pelo caminho a partir da raiz; '' se não existe (a cópia do mutante pode não o ter)."""
    caminho = os.path.join(raiz, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def secao(texto, titulo):
    """O corpo da seção de cabeçalho `titulo` (#, ## ou ###), até o próximo cabeçalho de mesmo nível ou maior."""
    linhas = texto.split("\n")
    for i, linha in enumerate(linhas):
        m = re.match(r"^(#{1,3}) (.*)$", linha)
        if not m or m.group(2).strip() != titulo:
            continue
        nivel = len(m.group(1))
        corpo = []
        for prox in linhas[i + 1:]:
            m2 = re.match(r"^(#{1,3}) ", prox)
            if m2 and len(m2.group(1)) <= nivel:
                break
            corpo.append(prox)
        return "\n".join(corpo)
    return None


def classes(catalogo):
    """{nome: bloco} das seções ### do catálogo, na ordem; o bloco vai até o próximo ### ou o fim."""
    achadas = {}
    atual = None
    for linha in catalogo.split("\n"):
        m = re.match(r"^### (.+)$", linha)
        if m:
            atual = m.group(1).strip()
            achadas[atual] = []
        elif atual is not None:
            achadas[atual].append(linha)
    return {nome: "\n".join(corpo) for nome, corpo in achadas.items()}


def campo(bloco, rotulo):
    """O valor da linha '- <rotulo>: <valor>' do bloco, ou None."""
    m = re.search(r"^- " + re.escape(rotulo) + r": (.+)$", bloco, re.M)
    return m.group(1).strip() if m else None


def entradas_com_origem(no):
    """Todo dict com a chave 'origem' do manifesto, em qualquer nível."""
    if isinstance(no, dict):
        if "origem" in no:
            yield no
        for v in no.values():
            yield from entradas_com_origem(v)
    elif isinstance(no, list):
        for v in no:
            yield from entradas_com_origem(v)


def casos(raiz):
    out = []

    # A fonte: as quatro peças-fonte dos executores trazem a linha
    faltam = [r for r in FONTES if MARCA not in ler(raiz, r)]
    out.append(("montagem-na-fonte" + (": falta em " + ", ".join(faltam) if faltam else ""), not faltam))

    # As cópias de cada runtime (o levantamento só existe no Claude)
    faltam = [r for r in PECAS_CLAUDE + PECAS_OPENCODE if MARCA not in ler(raiz, r)]
    out.append(("montagem-nas-pecas-dos-executores" + (": falta em " + ", ".join(faltam) if faltam else ""),
                not faltam))

    # O manifesto: toda entrada de executor aponta para peça que existe e traz a linha; e há alguma
    try:
        manifesto = json.loads(ler(raiz, MANIFESTO) or "null")
    except ValueError:
        manifesto = None
    executores = []
    if manifesto is not None:
        padrao = re.compile(r"^pecas/(claude|opencode)/agents/(%s)\.md$" % "|".join(EXECUTORES))
        executores = [e["origem"] for e in entradas_com_origem(manifesto) if padrao.match(str(e["origem"]))]
    sem_linha = [o for o in executores if not os.path.isfile(os.path.join(raiz, o)) or MARCA not in ler(raiz, o)]
    if not executores:
        out.append(("montagem-no-manifesto: nenhuma entrada de executor no maquina.json", False))
    else:
        out.append(("montagem-no-manifesto" + (": sem a linha ou sem o arquivo: " + ", ".join(sem_linha)
                                               if sem_linha else ""), not sem_linha))

    # O juiz, se existir (051226-7): quando nenhum existe, o caso passa e diz que o juiz ainda não existe
    existem = [r for r in JUIZ if os.path.isfile(os.path.join(raiz, r))]
    if not existem:
        out.append(("montagem-no-juiz: juiz ainda não existe", True))
    else:
        faltam = [r for r in existem if MARCA not in ler(raiz, r)]
        out.append(("montagem-no-juiz" + (": falta em " + ", ".join(faltam) if faltam else ""), not faltam))

    # A seção "Erro de montagem" na skill e no roteamento, com a linha dentro
    sem_secao = []
    for rel in (SKILL, ROTEAMENTO):
        s = secao(ler(raiz, rel), "Erro de montagem")
        if s is None or MARCA not in s:
            sem_secao.append(rel)
    out.append(("montagem-na-skill-e-no-roteamento" + (": sem a seção ou sem MONTAGEM: em " + ", ".join(sem_secao)
                                                      if sem_secao else ""), not sem_secao))

    # A aprovação: a seção da skill manda rodar a conferência conjunta antes de gravar status aprovado
    s = secao(ler(raiz, SKILL), "Erro de montagem")
    ok = s is not None and FRASE_APROVACAO in s and "verificar-plano.sh" in s
    out.append(("montagem-aprovacao-na-skill", ok))

    # O catálogo: as oito classes da emenda, cada uma com seção ###
    catalogo = ler(raiz, CATALOGO)
    blocos = classes(catalogo)
    faltam = [c for c in CLASSES if c not in blocos]
    out.append(("catalogo-oito-classes" + (": faltam " + ", ".join(faltam) if faltam else ""), not faltam))

    # Cada classe tem os quatro campos, não vazios
    ruins = []
    for nome, bloco in blocos.items():
        for rotulo in ("O que é", "Checagem", "Caso", "Exemplo"):
            if not campo(bloco, rotulo):
                ruins.append(f"{nome} ({rotulo})")
    out.append(("catalogo-campos" + (": " + ", ".join(ruins) if ruins else ""), bool(blocos) and not ruins))

    # Nenhuma classe diz sem checagem: a pendência ao dono não é checagem (AC-1609)
    com_sem_checagem = [nome for nome, bloco in blocos.items() if "sem checagem" in bloco]
    out.append(("catalogo-sem-sem-checagem" + (": " + ", ".join(com_sem_checagem) if com_sem_checagem else ""),
                bool(blocos) and not com_sem_checagem))

    # Cada Checagem cita um caso que existe no arquivo do Caso; `juiz` aponta para o corpo do juiz (AC-1609)
    sem_caso = []
    for nome, bloco in blocos.items():
        valor = (campo(bloco, "Checagem") or "").strip()
        caminhos = [c for c in re.findall(r"`([^`]+)`", campo(bloco, "Caso") or "") if "/" in c]
        arquivo = caminhos[0] if caminhos else ""
        if valor == "juiz":
            if arquivo != JUIZ_CORPO or not ler(raiz, arquivo):
                sem_caso.append(nome)
            continue
        nomes = re.findall(r"`([^`]+)`", valor)
        texto = ler(raiz, arquivo) if arquivo else ""
        if not nomes or not texto or not all(n in texto for n in nomes):
            sem_caso.append(nome)
    out.append(("catalogo-caso-no-arquivo" + (": " + ", ".join(sem_caso) if sem_caso else ""),
                bool(blocos) and not sem_caso))

    # O laço: o catálogo traz a regra no parágrafo de abertura, e a skill também (catálogo e pendência)
    abertura = catalogo.split("\n### ", 1)[0]
    laco_catalogo = MARCA in abertura and "pendência" in abertura
    laco_skill = s is not None and "catálogo" in s and "pendência" in s
    out.append(("catalogo-laco", laco_catalogo and laco_skill))

    return out


def copiar_kit(destino):
    """Copia para o temporário só o que os casos leem, no mesmo caminho relativo."""
    for rel in LIDOS:
        origem = os.path.join(RAIZ, rel)
        if os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(destino, rel)), exist_ok=True)
            shutil.copyfile(origem, os.path.join(destino, rel))


def mutante(nome, arquivo, de, para, todas=False):
    """Troca um trecho numa cópia do kit: o trecho tem de achar-se, e algum caso tem de reprovar."""
    with tempfile.TemporaryDirectory() as tmp:
        copiar_kit(tmp)
        texto = ler(tmp, arquivo)
        achou = de in texto
        mudou = False
        if achou:
            novo = texto.replace(de, para) if todas else texto.replace(de, para, 1)
            mudou = novo != texto
            with open(os.path.join(tmp, arquivo), "w", encoding="utf-8") as f:
                f.write(novo)
        reprovou = any(not ok for _, ok in casos(tmp))
    conferir(f"montagem, mutante ({nome}): o trecho se acha, e algum caso reprova", achou and mudou and reprovou)


if __name__ == "__main__":
    for nome, ok in casos(RAIZ):
        conferir(nome, ok)

    mutante("peça sem a linha", "pecas/claude/agents/mecanico.md", MARCA, "MONTAGEM-", todas=True)
    mutante("fonte sem a linha", "manutencao/agentes/pleno.md", MARCA, "MONTAGEM-", todas=True)
    mutante("catálogo com checagem inventada", CATALOGO,
            "- Checagem: `depois-ciclo-reprova`", "- Checagem: `caso-que-nao-existe`")
    mutante("classe volta a sem checagem", CATALOGO,
            "- Checagem: `depois-ciclo-reprova`", "- Checagem: " + SEM_CHECAGEM)
    mutante("caso citado no arquivo errado", CATALOGO,
            "- Caso: `depois-ciclo-reprova` em `pecas/scripts/verificar.test.sh`",
            "- Caso: `depois-ciclo-reprova` em `tests/aposentadoria.test.py`")
    mutante("juiz apontando para outro arquivo", CATALOGO,
            "o corpo do juiz (`" + JUIZ_CORPO + "`)", "o corpo do juiz (`pecas/spec/templates/juiz.md`)")
    mutante("skill sem a frase da aprovação", SKILL, FRASE_APROVACAO, "ao aprovar")
    mutante("roteamento sem a seção", ROTEAMENTO, "## Erro de montagem", "## Erro de montagens")

    print(f"montagem: {len(falhas)} falha(s)")
    sys.exit(1 if falhas else 0)
