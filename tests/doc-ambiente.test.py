#!/usr/bin/env python3
"""Prova que a documentação diz o que a escolha do ambiente de IA muda e o que se perde (AC-2112).

- README: a pergunta única em linguagem simples, com os três atalhos e o Personalizado, e o link à DOCUMENTACAO.
- DOCUMENTACAO: os grupos, os destinos, as chaves do kit.json, a mensagem neutra, PRUMO_TAREFA, SPEC_OK,
  MENSAGEM_OK, o mapa local, e os avisos de git clean -x, git stash -a e worktree.
- SKILL e as três cópias do etapa.md: o commit vai com PRUMO_TAREFA=T-NNN; o T-NNN e o Spec-OK só entram na
  mensagem quando ela não é neutra; o título e a descrição da MR e o nome do branch não levam marca do kit.

Os textos têm quebra de linha no meio da frase: a comparação junta os espaços antes. Uso:
python3 tests/doc-ambiente.test.py [RAIZ]; sem RAIZ, testa o kit em que o teste está.
"""
import os
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI

README = "README.md"
DOC = "docs/DOCUMENTACAO.md"
SKILL = "pecas/spec/SKILL.md"
ETAPAS = ["manutencao/agentes/etapa.md", "pecas/claude/agents/etapa.md", "pecas/opencode/agents/etapa.md"]
ANTIGO = "ignorar e versionar"

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def ler(rel):
    """O texto do arquivo com os espaços juntos; vazio se o arquivo não existe (a falha aparece nas frases)."""
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return " ".join(f.read().split())


def conferir_frases(rotulo, texto, frases):
    for nome, trecho in frases:
        conferir(f"{rotulo}: {nome}", trecho in texto)


README_FRASES = [
    ("a pergunta única", "Onde fica o ambiente de IA deste projeto?"),
    ("o atalho tudo junto", "Tudo junto com o projeto"),
    ("o atalho a spec junto", "A spec junto, o resto só nesta máquina"),
    ("o atalho tudo só nesta máquina", "Tudo só nesta máquina"),
    ("o Personalizado", "Há também o **Personalizado**"),
    ("o link para a DOCUMENTACAO", "](docs/DOCUMENTACAO.md)"),
]

DOC_FRASES = [
    ("o grupo spec", "`spec`: a `spec/`"),
    ("o grupo planos", "`planos`: `docs/plans/` e `spec/estado.md`"),
    ("o grupo agente", "`agente`: `.claude/`, `.opencode/`"),
    ("o grupo instrucoes", "`instrucoes`: `CLAUDE.md` e `AGENTS.md`"),
    ("os destinos projeto e maquina", "`{grupo: projeto|maquina}`"),
    ("o atalho junto", "Tudo junto com o projeto (`junto`)"),
    ("o atalho spec", "A spec junto, o resto só nesta máquina (`spec`)"),
    ("o atalho maquina", "Tudo só nesta máquina (`maquina`)"),
    ("o Personalizado", "o Personalizado escolhe o destino de cada grupo"),
    ("a chave git.destinos", "git.destinos"),
    ("a chave git.fora", "git.fora"),
    ("a chave git.mensagem com kit ou neutra", "`git.mensagem`: `kit` ou `neutra`"),
    ("a mensagem neutra", "**A mensagem neutra**"),
    ("o que a neutra recusa", "`Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:` e `T-NNN`"),
    ("o padrão sem kit.json", "Sem `kit.json`, o hook assume a mensagem `kit`"),
    ("PRUMO_TAREFA", "PRUMO_TAREFA=T-NNN git commit"),
    ("SPEC_OK", 'SPEC_OK="<motivo>"'),
    ("MENSAGEM_OK", 'MENSAGEM_OK="<motivo>"'),
    ("o mapa local", "**O mapa local da tarefa**"),
    ("o caminho do mapa", "$(git rev-parse --git-common-dir)/prumo/mapa"),
    ("o aviso de git clean -x", "`git clean -x` apaga"),
    ("o aviso de git stash -a", "`git stash -a` recolhe"),
    ("o aviso de worktree", "Um worktree novo não traz `spec/` nem os hooks"),
    ("o limite do safety-net", "confere só os valores de `-m`, `--message` e `-F <arquivo>`"),
    ("o heredoc fora do safety-net", "O heredoc e o `-F -` ficam só com o hook `commit-msg`"),
]

# A mesma regra vai à SKILL e às três cópias do etapa.md (a fonte e as duas geradas).
COMMIT_FRASES = [
    ("o commit vai com PRUMO_TAREFA=T-NNN", "PRUMO_TAREFA=T-NNN git commit"),
    ("o T-NNN e o Spec-OK só entram quando a mensagem não é neutra", "só entram na mensagem quando ela não é neutra"),
    ("o SPEC_OK pelo ambiente", 'SPEC_OK="<motivo>"'),
    ("a MR e o branch sem marca do kit", "título e a descrição da MR e o nome do branch não levam marca do kit"),
]

readme = ler(README)
doc = ler(DOC)
conferir_frases("README", readme, README_FRASES)
conferir("README: sem o par antigo ignorar e versionar", ANTIGO not in readme.lower())
conferir_frases("DOCUMENTACAO", doc, DOC_FRASES)
conferir("DOCUMENTACAO: sem o par antigo ignorar e versionar", ANTIGO not in doc.lower())
conferir_frases("SKILL", ler(SKILL), COMMIT_FRASES)
for etapa in ETAPAS:
    conferir_frases(etapa, ler(etapa), COMMIT_FRASES)

print(f"doc-ambiente: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
