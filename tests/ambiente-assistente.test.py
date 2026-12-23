#!/usr/bin/env python3
"""O que o assistente cria sozinho para si não vai ao ambiente da equipe: as bibliotecas e os locks do OpenCode, e os
worktrees, a memória local e as tarefas agendadas do Claude Code. O que a pessoa pôs nas mesmas pastas vai.

A mesa é a de ambiente-dois-devs.test.py, com a configuração do agente também no ambiente.
"""
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location(
    "dois_devs", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
KIT, AWS, Mesa, Dev, conferir, rodar = D.KIT, D.AWS, D.Mesa, D.Dev, D.conferir, D.rodar

sys.path.insert(0, KIT)
from instalador import destinos  # noqa: E402

APARTE = {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "maquina"}
# o que a pessoa (ou o kit) pôs: tem de ir
DA_PESSOA = {".opencode/agents/meu.md": "agente\n", ".opencode/plugins/meu.js": "export default 1\n",
             ".opencode/package.json": '{"type": "module"}\n', ".claude/agents/meu.md": "agente\n",
             ".claude/agent-memory/revisor/MEMORY.md": "da equipe\n"}
# como o OpenCode e o Claude Code deixam as pastas; uma biblioteca traz um exemplo com cara de segredo
DO_ASSISTENTE = {".opencode/.gitignore": "node_modules\npackage.json\npackage-lock.json\nbun.lock\n.gitignore",
                 ".opencode/package-lock.json": "{}\n", ".opencode/bun.lock": "{}\n",
                 ".opencode/node_modules/aws/LEIAME.md": "chave = %s\n" % AWS,
                 ".opencode/node_modules/aws/index.js": "1\n",
                 ".claude/skills/x/node_modules/y.js": "1\n", "spec/node_modules/z.js": "1\n",
                 ".claude/agent-memory-local/revisor/MEMORY.md": "só minha\n",
                 ".claude/scheduled_tasks.json": "[]\n", ".claude/scheduled_tasks.lock": "1\n"}
NAO_SALVO = "Mudanças que ainda não foram salvas: %d "


def pasta_usada(dev, nome="x"):
    """A pasta como os dois assistentes a deixam, com um worktree de verdade e um node_modules que é link."""
    for rel, texto in {**DA_PESSOA, **DO_ASSISTENTE}.items():
        dev.escrever(rel, texto)
    saida = dev.git("worktree", "add", "-q", ".claude/worktrees/" + nome, "-b", "worktree-" + nome)
    assert os.path.isfile(os.path.join(dev.projeto, ".claude", "worktrees", nome, "app.py")), saida
    os.symlink(dev.mesa.raiz, os.path.join(dev.projeto, ".opencode", "plugins", "node_modules"))


def junto(dev, arvore):
    """Os caminhos da árvore que não podiam estar nela."""
    return sorted(c for c in arvore if c in DO_ASSISTENTE or "node_modules" in c or "/worktrees/" in c)


def conferir_o_ciclo(mesa, caso):
    ana = mesa.devs[0]
    rc, saida = ana.amb("estado")
    conferir(caso + ": o estado conta só o que é da pessoa", rc == 0 and NAO_SALVO % len(DA_PESSOA) in saida, saida)
    rc, saida = ana.amb("salvar")
    arvore = ana.sob("ls-tree", "-r", "--name-only", "HEAD").splitlines()
    conferir(caso + ": o salvar não guarda o que o assistente criou", rc == 0 and junto(ana, arvore) == [],
             saida + "\n".join(junto(ana, arvore)))
    conferir(caso + ": o salvar não fala em git próprio", "git próprio" not in saida, saida)
    conferir(caso + ": o que a pessoa pôs vai", all(c in arvore for c in DA_PESSOA), "\n".join(arvore))
    ana.escrever(".opencode/package-lock.json", '{"outra": 1}\n')
    rc, saida = ana.amb("estado")
    conferir(caso + ": depois de salvo, o estado não conta mais nada", NAO_SALVO % 0 in saida, saida)
    rc, saida = ana.amb("enviar")
    no_servidor = mesa.no_servidor("ls-tree", "-r", "--name-only", "main").splitlines()
    conferir(caso + ": o enviar sai 0", rc == 0 and "Enviado:" in saida and "depois do último salvar" not in saida,
             saida)
    conferir(caso + ": o servidor não recebe o que o assistente criou",
             junto(ana, no_servidor) == [] and all(c in no_servidor for c in DA_PESSOA), "\n".join(no_servidor))


def caso_pasta_usada(tmp):
    mesa = Mesa(tmp, "usada", devs=("ana",), destinos=APARTE)
    pasta_usada(mesa.devs[0])
    conferir_o_ciclo(mesa, "pasta usada")
    beto = Dev(mesa, "beto")
    pasta_usada_por_beto = (".opencode/node_modules/b/index.js", ".claude/scheduled_tasks.json")
    for rel in pasta_usada_por_beto:
        beto.escrever(rel, "do beto\n")
    rc, saida = beto.amb("clonar", mesa.srv)
    conferir("quem chega com a pasta já usada: o clonar não conta o que o assistente criou",
             rc == 0 and "node_modules" not in saida and "scheduled_tasks" not in saida
             and all(beto.ler(c) == "do beto\n" for c in pasta_usada_por_beto), saida)


def sem_a_regra(dev):
    """Deixa o info/exclude e o prumo/caminhos como o ambiente criado antes da regra os tem."""
    for rel, sinal in (("info/exclude", ""), ("prumo/caminhos", "!")):
        caminho = os.path.join(dev.gitdir(), rel)
        velhas = [sinal + linha for linha in destinos.DO_ASSISTENTE]
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().splitlines()
        assert all(v in linhas for v in velhas), (rel, linhas)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("".join(linha + "\n" for linha in linhas if linha not in velhas))


def caso_ja_enviado(tmp):
    """O ambiente que já mandou um arquivo do assistente antes da regra: a mudança dele não fica por salvar."""
    mesa = Mesa(tmp, "enviado", devs=("ana",), destinos=APARTE)
    ana = mesa.devs[0]
    sem_a_regra(ana)
    lock = ".opencode/package-lock.json"
    ana.escrever(lock, "{}\n")
    ana.sob("add", "-f", lock)
    ana.sob("commit", "-qm", "antes da regra")
    ana.sob("push", "-q", "ambiente", "main")
    assert lock in mesa.no_servidor("ls-tree", "-r", "--name-only", "main"), "o lock não chegou ao servidor"
    ana.escrever(lock, '{"outra": 1}\n')
    ana.escrever(D.PLANO, "# outro\n")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("já enviado: o que o assistente mudou não conta como por salvar",
             rc == 0 and "Enviado:" in saida and "depois do último salvar" not in saida, saida)


def caso_ambiente_de_antes(tmp):
    """O ambiente criado antes da regra: o primeiro comando já a usa."""
    for comando in ("estado", "salvar"):
        mesa = Mesa(tmp, "antes-" + comando, devs=("ana",), destinos=APARTE)
        ana = mesa.devs[0]
        sem_a_regra(ana)
        pasta_usada(ana)
        if comando == "salvar":
            rc, saida = ana.amb("salvar")
            arvore = ana.sob("ls-tree", "-r", "--name-only", "HEAD").splitlines()
            conferir("ambiente de antes: o salvar, como primeiro comando, já usa a regra",
                     rc == 0 and junto(ana, arvore) == [], saida + "\n".join(junto(ana, arvore)))
            continue
        conferir_o_ciclo(mesa, "ambiente de antes")


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-assistente", (caso_pasta_usada, caso_ambiente_de_antes, caso_ja_enviado)))
