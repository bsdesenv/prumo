#!/usr/bin/env python3
"""Harness da trava-aprovacao.py: alimenta o hook como o PreToolUse alimenta e confere o 0 ou o 2.

Uso:  python3 .claude/hooks/trava-aprovacao.test.py   (de qualquer diretório)

Cada projeto é descartável, com o hook e o validador copiados para o layout do projeto (.claude/hooks e
spec/_fontes) ou do kit (pecas/claude/hooks e pecas/scripts), então os dois são provados onde quer que o
harness rode. O validador é o de verdade, menos nos casos que provam que ele não é chamado.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(AQUI, "trava-aprovacao.py")
VALIDADOR = next((c for c in (os.path.join(AQUI, "..", "..", "spec", "_fontes", "verificar-plano.sh"),
                              os.path.join(AQUI, "..", "..", "scripts", "verificar-plano.sh")) if os.path.isfile(c)), None)
LAYOUTS = {"projeto": (".claude/hooks", "spec/_fontes"), "kit": ("pecas/claude/hooks", "pecas/scripts")}
casos = []


def conferir(nome, condicao, detalhe=""):
    casos.append((nome, bool(condicao), detalhe))


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return f.read()


def tarefa(tid, escreve, prova="- prova: aparece\n"):
    return (f"\n### {tid} — {tid} [pendente]\n- refs: AC-001\n- depende: -\n- escreve: {escreve}\n- possui: -\n"
            f"- le: -\n- contexto: -\n{prova}- verifica: npm test -- {tid}\n- executor: mecanico\n")


def plano(*tarefas, st="proposto"):
    return (f"# Feature: x\n\n> status: {st}\n\n#### AC-001 — A\n\n## Grafo de execução\n\n```plano\nlimite: 2\n"
            "devs: 1\njustificativa: tarefas independentes\n" + "".join(tarefas) + "```\n")


def aprovado(texto):
    return texto.replace("> status: proposto", "> status: aprovado")


def patch(corpo):
    return f"*** Begin Patch\n{corpo}\n*** End Patch"


def mais(texto):
    """As linhas do texto como `+` de um Add File ou de um trecho que só soma."""
    return "\n".join("+" + linha for linha in texto.rstrip("\n").split("\n"))


VERDE = plano(tarefa("T-001", "src/a.ts"), tarefa("T-002", "src/b.ts"))
VERMELHO = plano(tarefa("T-001", "src/a.ts", prova=""))
MUITAS = plano(*(tarefa(f"T-{n:03}", f"src/{n}.ts", prova="") for n in range(1, 9)))
TROCA = {"old_string": "> status: proposto", "new_string": "> status: aprovado"}
# A citação do status no corpo, fora do bloco plano, e o travessão do corpo que o patch traz com hífen.
CITA = VERMELHO.replace("#### AC-001 — A\n", "#### AC-001 — A\n\n> o modelo diz status: aprovado\n", 1)
VERDE_NOTA = VERDE.replace("> status: proposto\n\n#### AC-001", "> status: proposto\n\nNota — a regra do topo.\n\n#### AC-001", 1)


def projeto(tmp, layout="projeto", validador=None):
    """(raiz, hook): um projeto descartável com a trava e o validador no layout pedido."""
    raiz = tempfile.mkdtemp(dir=tmp)
    hooks, scripts = LAYOUTS[layout]
    os.makedirs(os.path.join(raiz, ".git"))
    os.makedirs(os.path.join(raiz, hooks))
    shutil.copy(HOOK, os.path.join(raiz, hooks, "trava-aprovacao.py"))
    destino = os.path.join(raiz, scripts, "verificar-plano.sh")
    if validador is None:
        os.makedirs(os.path.dirname(destino))
        shutil.copy(VALIDADOR, destino)
    elif validador:
        escrever(destino, validador)
    return raiz, os.path.join(raiz, hooks, "trava-aprovacao.py")


def chamar(hook, raiz, ferramenta, dados, bruto=None):
    e = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": ferramenta, "tool_input": dados, "cwd": raiz}
    p = subprocess.run([sys.executable, hook], input=bruto if bruto is not None else json.dumps(e),
                       capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": raiz})
    return p.returncode, p.stderr


def fotografia(raiz):
    return sorted((os.path.join(d, n), ler(os.path.join(d, n)))
                  for d, _, nomes in os.walk(raiz) for n in nomes if n.endswith(".md"))


def negou(saida, *trechos):
    codigo, erro = saida
    return codigo == 2 and all(t in erro for t in trechos)


if not VALIDADOR:
    print("trava-aprovacao: verificar-plano.sh não encontrado em spec/_fontes/ nem em pecas/scripts/")
    sys.exit(1)

with tempfile.TemporaryDirectory() as tmp:
    for layout in LAYOUTS:
        for pasta in ("docs/plans", "spec/features"):
            raiz, hook = projeto(tmp, layout)
            alvo = os.path.join(raiz, pasta, "p.md")
            escrever(alvo, VERMELHO)
            onde = f"{layout}, {pasta}"
            antes = fotografia(raiz)
            for ferramenta, dados in (("Edit", {"file_path": alvo, **TROCA}),
                                      ("Write", {"file_path": alvo, "content": aprovado(VERMELHO)}),
                                      ("MultiEdit", {"file_path": alvo, "edits": [
                                          {"old_string": "> status: proposto", "new_string": "> status: x"},
                                          {"old_string": "> status: x", "new_string": "> status: aprovado"}]}),
                                      ("edit", {"filePath": alvo, "oldString": TROCA["old_string"],
                                                "newString": TROCA["new_string"]}),
                                      ("write", {"filePath": os.path.relpath(alvo, raiz), "content": aprovado(VERMELHO)})):
                saida = chamar(hook, raiz, ferramenta, dados)
                conferir(f"{onde}: {ferramenta} que aprova o plano vermelho é negado",
                         negou(saida, "FALHA  p.md: T-001", "prova", "MONTAGEM:", f"{pasta}/p.md"), saida)
            conferir(f"{onde}: a trava não grava nem deixa sobra", fotografia(raiz) == antes)

            escrever(alvo, VERDE)
            saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
            conferir(f"{onde}: o plano que passa grava", saida == (0, ""), saida)
            saida = chamar(hook, raiz, "Write", {"file_path": alvo, "content": aprovado(VERDE)})
            conferir(f"{onde}: o plano que passa grava também por Write", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, MUITAS)
    codigo, erro = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("a negação leva 5 linhas FALHA e conta o resto",
             codigo == 2 and sum(x.startswith("FALHA") for x in erro.splitlines()) == 5 and "(mais " in erro, erro)

    # A conferência conjunta: o plano é verde sozinho e vermelho contra o que já está em execução.
    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE)
    escrever(os.path.join(raiz, "docs/plans/outro.md"), aprovado(plano(tarefa("T-900", "src/a.ts"))))
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("o conflito com outro plano em execução nega", negou(saida, "FALHA  p.md:", "outro"), saida)

    # Plano novo, em pasta que ainda não existe, já nascendo aprovado.
    raiz, hook = projeto(tmp)
    novo = os.path.join(raiz, "docs/plans/novo.md")
    saida = chamar(hook, raiz, "Write", {"file_path": novo, "content": aprovado(VERMELHO)})
    conferir("o Write que cria o plano já aprovado e vermelho é negado", negou(saida, "FALHA  novo.md"), saida)
    conferir("e o arquivo não nasce", not os.path.exists(novo))

    # CRLF no disco: a ferramenta troca pelo texto em LF.
    escrever(novo, VERMELHO.replace("\n", "\r\n"))
    saida = chamar(hook, raiz, "Edit", {"file_path": novo, "old_string": "> status: proposto\n",
                                         "new_string": "> status: aprovado\n"})
    conferir("o arquivo em CRLF também é conferido", negou(saida, "FALHA  novo.md"), saida)

    # replace_all: a primeira ocorrência está fora do cabeçalho, e só a troca de todas o aprova.
    citado = "status: proposto é o começo\n\n" + VERMELHO
    dados = {"file_path": novo, "old_string": "status: proposto", "new_string": "status: aprovado"}
    escrever(novo, citado)
    saida = chamar(hook, raiz, "Edit", dados)
    conferir("sem replace_all a troca fora do cabeçalho não muda o status", saida == (0, ""), saida)
    for ferramenta, extra in (("Edit", {**dados, "replace_all": True}),
                              ("edit", {"filePath": novo, "oldString": "status: proposto",
                                        "newString": "status: aprovado", "replaceAll": True})):
        saida = chamar(hook, raiz, ferramenta, extra)
        conferir(f"{ferramenta} com replace_all monta todas as trocas", negou(saida, "FALHA  novo.md"), saida)

    escrever(novo, VERMELHO)
    saida = chamar(hook, raiz, "edit", {"filePath": novo, "oldString": ">  status:  proposto",
                                         "newString": "> status: aprovado"})
    conferir("a aprovação por trecho que não está exato é negada", negou(saida, "não está exato"), saida)
    saida = chamar(hook, raiz, "Edit", {"file_path": novo, "old_string": "> status:  proposto\n", "new_string": ""})
    conferir("edit com trecho fora do exato que toca o status é negado", negou(saida, "não está exato"), saida)
    saida = chamar(hook, raiz, "Edit", {"file_path": novo, "old_string": "não existe", "new_string": "outro"})
    conferir("trecho ausente em plano não aprovado é negado", negou(saida, "não está exato"), saida)
    raiz, hook = projeto(tmp)
    corta = os.path.join(raiz, "docs/plans/p.md")
    escrever(corta, VERMELHO)
    saida = chamar(hook, raiz, "Edit", {"file_path": corta, "old_string": "atus: proposto", "new_string": "atus: aprovado"})
    conferir("edit exato que corta o status no meio é negado", negou(saida, "FALHA  p.md: T-001"), saida)

    # AVISO não nega.
    raiz, hook = projeto(tmp, validador="echo 'AVISO  p.md: nada'\nexit 0\n")
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO)
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("validador verde com AVISO não nega", saida == (0, ""), saida)

    # Escrita que não muda o status para aprovado não chama o validador: este deixa marca e reprova.
    raiz, hook = projeto(tmp, validador='echo x >> "$(dirname "$0")/chamado"\necho "FALHA  x"\nexit 1\n')
    alvo = os.path.join(raiz, "docs/plans/p.md")
    marca = os.path.join(raiz, "spec/_fontes/chamado")
    escrever(alvo, VERMELHO)
    fora = os.path.join(raiz, "docs/p.md")
    escrever(fora, VERMELHO)
    sub = os.path.join(raiz, "docs/plans/p/frente-1/prompt.md")
    sem_bloco = os.path.join(raiz, "spec/features/solta.md")
    escrever(sem_bloco, "# x\n\n> status: proposto\n")
    calados = [
        ("edição que não toca o status", "Edit", {"file_path": alvo, "old_string": "npm test", "new_string": "npm t"}),
        ("troca para outro status", "Edit", {"file_path": alvo, "old_string": "status: proposto",
                                             "new_string": "status: em-implementacao"}),
        ("Write que segue proposto", "Write", {"file_path": alvo, "content": VERMELHO + "mais\n"}),
        ("arquivo fora das duas pastas", "Edit", {"file_path": fora, **TROCA}),
        ("subpasta do plano", "Write", {"file_path": sub, "content": aprovado(VERMELHO)}),
        ("feature sem bloco plano", "Edit", {"file_path": sem_bloco, **TROCA}),
        ("outra ferramenta", "Read", {"file_path": alvo}),
        ("apply_patch", "apply_patch", {"patchText": "*** Begin Patch\n*** End Patch"}),
        ("chamada sem caminho", "Agent", {"prompt": "x"}),
    ]
    for nome, ferramenta, dados in calados:
        saida = chamar(hook, raiz, ferramenta, dados)
        conferir(f"{nome}: passa sem chamar o validador", saida == (0, "") and not os.path.exists(marca), saida)
    escrever(alvo, aprovado(VERMELHO))
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, "old_string": "npm test", "new_string": "npm t"})
    conferir("plano já aprovado: passa sem chamar o validador", saida == (0, "") and not os.path.exists(marca), saida)
    escrever(alvo, VERMELHO)
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("e a aprovação chama o validador (a marca funciona)", negou(saida, "FALHA  x") and os.path.exists(marca), saida)

    # O apply_patch monta o arquivo que o patch deixa e confere como o edit: o que aprova plano que reprova é
    # negado com as linhas FALHA; o que não muda o status, ou só cita o status no corpo, passa.
    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO)
    aprova = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": aprova})
    conferir("apply_patch que aprova é negado", negou(saida, "FALHA  p.md: T-001", "prova", "MONTAGEM:", "docs/plans/p.md"), saida)
    conferir("e o plano segue como estava", ler(alvo) == VERMELHO)
    cita_no_menos = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado\n-cita status: aprovado no corpo")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": cita_no_menos})
    conferir("apply_patch que aprova com o corpo citando o status na linha - é negado", negou(saida, "docs/plans/p.md"), saida)
    novo = patch("*** Add File: docs/plans/novo.md\n" + mais(aprovado(VERMELHO)))
    saida = chamar(hook, raiz, "apply_patch", {"patchText": novo})
    conferir("apply_patch que cria o plano já aprovado é negado", negou(saida, "FALHA  novo.md", "docs/plans/novo.md"), saida)
    movido = patch("*** Update File: docs/p.md\n*** Move to: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": movido})
    conferir("apply_patch que move para docs/plans já aprovado é negado", negou(saida, "docs/plans/p.md"), saida)
    saida = chamar(hook, raiz, "apply_patch", {"patchText": patch("*** Update File: docs/plans/p.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B")})
    conferir("apply_patch que não muda o status passa", saida == (0, ""), saida)
    so_no_corpo = patch("*** Update File: docs/plans/p.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B\n+Cita status: aprovado no corpo do plano.")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": so_no_corpo})
    conferir("apply_patch que só cita o status no corpo passa", saida == (0, ""), saida)
    ja = patch("*** Update File: docs/plans/p.md\n@@\n-> status: aprovado\n+> status: aprovado\n \n-#### AC-001 — A\n+#### AC-001 — B")
    escrever(alvo, aprovado(VERMELHO))
    saida = chamar(hook, raiz, "apply_patch", {"patchText": ja})
    conferir("apply_patch em plano que já está aprovado passa", saida == (0, ""), saida)
    fora = patch("*** Update File: docs/p.md\n@@\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": fora})
    conferir("apply_patch de arquivo fora das duas pastas passa", saida == (0, ""), saida)

    # Casos do AC-1604 (emenda 4): cada um em projeto novo.
    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE)
    saida = chamar(hook, raiz, "apply_patch", {"patchText": patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado")})
    conferir("apply_patch que aprova plano que passa grava", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, CITA)
    apaga = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": apaga})
    conferir("apply_patch que apaga a linha do cabeçalho e promove a citação do corpo é negado",
             negou(saida, "FALHA  p.md: T-001", "docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, CITA)
    desce = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n \n #### AC-001 — A\n \n"
                  " > o modelo diz status: aprovado\n+> status: proposto")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": desce})
    conferir("apply_patch que leva a linha do cabeçalho para baixo da citação do corpo é negado",
             negou(saida, "FALHA  p.md: T-001", "docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    de_fora = os.path.join(raiz, "docs/q.md")
    escrever(de_fora, aprovado(VERMELHO))
    move = patch("*** Update File: docs/q.md\n*** Move to: docs/plans/q.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": move})
    conferir("apply_patch que move de fora das pastas um arquivo já aprovado é negado",
             negou(saida, "FALHA  q.md: T-001", "docs/plans/q.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, aprovado(VERMELHO))
    troca_pasta = patch("*** Update File: docs/plans/p.md\n*** Move to: spec/features/p.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": troca_pasta})
    conferir("apply_patch que renomeia um plano aprovado entre as pastas passa", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE)
    renomeia = patch("*** Update File: docs/plans/p.md\n*** Move to: spec/features/p.md\n@@\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": renomeia})
    conferir("apply_patch que renomeia e aprova um plano que passa grava", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO)
    sem_casar = patch("*** Update File: docs/plans/p.md\n@@\n-npm inexistente\n+npm t\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": sem_casar})
    conferir("apply_patch que não casa com o plano é negado", negou(saida, "não casa com docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE_NOTA)
    travessao = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado\n \n Nota - a regra do topo.")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": travessao})
    conferir("apply_patch que aprova com o travessão trocado por hífen é negado", negou(saida, "não casa com docs/plans/p.md"), saida)

    # Regras da T-1614 (emenda 5b), um caso para cada uma; o plano de cada um reprova, menos o do Add.
    raiz, hook = projeto(tmp, validador='echo x >> "$(dirname "$0")/chamado"\necho "FALHA  x"\nexit 1\n')
    alvo = os.path.join(raiz, "docs/plans/p.md")
    marca = os.path.join(raiz, "spec/_fontes/chamado")
    escrever(alvo, "# x\n\n> status: proposto\n\nsem bloco plano\n")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto\n+> status: aprovado")})
    conferir("apply_patch em plano sem bloco plano passa sem chamar o validador",
             saida == (0, "") and not os.path.exists(marca), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO.replace("#### AC-001 — A\n", "#### AC-001 — A\n\n> status: proposto\n", 1))
    cabeca = patch("*** Update File: docs/plans/p.md\n@@ #### AC-001 — A\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": cabeca})
    conferir("apply_patch com @@ texto muda a linha depois do texto", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO.replace("> status: proposto\n", "> status: proposto — rascunho\n", 1)
             .replace("#### AC-001 — A\n", "#### AC-001 — A\n\n> status: proposto - rascunho\n", 1))
    exata = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto - rascunho\n+> status: aprovado - rascunho")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": exata})
    conferir("apply_patch casa primeiro a linha exata", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO + "> status: proposto\n")
    fim = patch("*** Update File: docs/plans/p.md\n-> status: proposto\n+> status: aprovado\n*** End of File")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": fim})
    conferir("apply_patch com *** End of File muda a linha do fim", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO)
    soma = patch("*** Update File: docs/plans/p.md\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": soma})
    conferir("apply_patch que mexe no status com trecho só de + é negado", negou(saida, "não casa com docs/plans/p.md"), saida)
    neutro = patch("*** Update File: docs/plans/p.md\n@@\n-npm inexistente\n+npm t")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": neutro})
    conferir("apply_patch que não toca o status e não casa passa", saida == (0, ""), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, CITA.replace("> status: proposto\n", "  > status: proposto\n\n> status: proposto\n", 1))
    espaco = patch("*** Update File: docs/plans/p.md\n@@\n-> status: proposto \n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": espaco})
    conferir("apply_patch que mexe no status com espaço a mais não casa e é negado", negou(saida, "não casa com docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO.replace("# Feature: x\n\n", "# Feature: x\n\n  marcador\n\n", 1)
             .replace("#### AC-001 — A\n", "#### AC-001 — A\n\nmarcador\n\n> status: proposto\n", 1))
    arroba = patch("*** Update File: docs/plans/p.md\n@@   marcador\n-> status: proposto\n+> status: aprovado")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": arroba})
    conferir("apply_patch que aprova pelo @@ com espaço no começo é negado", negou(saida, "FALHA  p.md: T-001"), saida)

    raiz, hook = projeto(tmp)
    escrever(os.path.join(raiz, "docs/plans/p.txt"), aprovado(VERMELHO))
    txt = patch("*** Update File: docs/plans/p.txt\n*** Move to: docs/plans/p.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": txt})
    conferir("apply_patch que move um .txt aprovado das pastas para .md é negado", negou(saida, "FALHA  p.md: T-001", "docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERMELHO)
    solta = patch("*** Update File: docs/plans/p.md\n@@\n-#### AC-001 — A\n+#### AC-001 — B\nlinha sem prefixo de trecho")
    saida = chamar(hook, raiz, "apply_patch", {"patchText": solta})
    conferir("apply_patch com linha fora de trecho é negado", negou(saida, "não casa com docs/plans/p.md"), saida)

    raiz, hook = projeto(tmp)
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, aprovado(VERMELHO))
    recria = patch("*** Add File: docs/plans/p.md\n" + mais(aprovado(VERMELHO)))
    saida = chamar(hook, raiz, "apply_patch", {"patchText": recria})
    conferir("apply_patch que recria por Add um plano aprovado passa", saida == (0, ""), saida)

    # Trava que falha barra.
    raiz, hook = projeto(tmp, validador="")
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE)
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("sem o validador a aprovação é negada", negou(saida, "npx @bsdesenv/prumo instalar"), saida)
    saida = chamar(hook, raiz, "Edit", {}, bruto="{x")
    conferir("entrada quebrada barra", negou(saida, "a trava falhou"), saida)
    raiz, hook = projeto(tmp, validador="echo quebrou >&2\nexit 3\n")
    alvo = os.path.join(raiz, "docs/plans/p.md")
    escrever(alvo, VERDE)
    saida = chamar(hook, raiz, "Edit", {"file_path": alvo, **TROCA})
    conferir("validador que quebra sem linha FALHA nega e diz por quê", negou(saida, "saiu com 3", "quebrou"), saida)

falhas = [(n, d) for n, ok, d in casos if not ok]
for nome, detalhe in falhas:
    print(f"FALHA  {nome}: {detalhe}")
print(f"trava-aprovacao: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
