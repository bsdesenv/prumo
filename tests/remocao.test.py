#!/usr/bin/env python3
"""Prova o plano de remoção: o que é do kit sai, o que é do usuário fica e sai listado.

O kit é um git de mentira com peça de arquivo e de pasta, instância e peça de memória; o projeto
tem cópia igual, cópia editada, peça registrada em adaptadas, instância preenchida, kit.json,
pastas, ignore e a trava. A prova cobre o planejamento, a aplicação pelo executor e a segunda
chamada. A mutação (desligar a checagem de blob) deixa o teste vermelho.
"""
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, AQUI)

from instalador import acoes, modelos, remocao  # noqa: E402

RESULTADOS = []
FALHAS = []


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def blob(caminho):
    with open(caminho, "rb") as f:
        dados = f.read()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def git(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, text=True)


MANIFESTO = {
    "pecas": [
        {"origem": "pecas/um.txt", "destino": "spec/_fontes/um.txt", "sinal": "spec"},
        {"origem": "pasta", "destino": "spec/_fontes/pasta", "sinal": "spec"},
        {"origem": "mem.txt", "destino": "$MEM/mem.txt", "sinal": "claude"},
        {"origem": "adapt.txt", "destino": "spec/_fontes/adapt.txt", "sinal": "spec"},
    ],
    "instancias": [
        {"origem": "inst.txt", "destino": "inst.txt", "sinal": "spec", "executavel": False, "lacunas": []},
        {"origem": "cheio.txt", "destino": "cheio.txt", "sinal": "spec", "executavel": False, "lacunas": []},
        {"origem": "pleno-kit.md", "destino": ".claude/agents/pleno.md", "sinal": "claude",
         "executavel": False, "lacunas": ["<NOME DO PROJETO>", "<MODELO_PLENO>"]},
        {"origem": "oc-kit.json", "destino": "opencode.json", "sinal": "opencode",
         "executavel": False, "lacunas": ["<MODELO_PRINCIPAL>", "<MODEO_LEVE>"]},
    ],
    "pastas": [{"destino": "spec/vazia", "sinal": "spec"},
               {"destino": "spec/comconteudo", "sinal": "spec"}],
    "ignorar": {"time": ["docs/"], "escolha": ["spec/", ".claude"]},
    "opcionais": {},
}


def montar(base):
    home = os.path.join(base, "home")
    os.makedirs(home)
    escrever(os.path.join(base, "gitconfig"),
             "[user]\n\tname = Teste\n\temail = teste@example.com\n[init]\n\tdefaultBranch = main\n")
    env = dict(os.environ, HOME=home, GIT_CONFIG_GLOBAL=os.path.join(base, "gitconfig"),
               GIT_CONFIG_NOSYSTEM="1")
    os.environ.update(HOME=home, GIT_CONFIG_GLOBAL=os.path.join(base, "gitconfig"),
                      GIT_CONFIG_NOSYSTEM="1")

    kit = os.path.join(base, "kit")
    os.makedirs(kit)
    git(kit, "init", "-q")
    escrever(os.path.join(kit, "pecas/um.txt"), "conteudo um\n")
    escrever(os.path.join(kit, "pasta/a.txt"), "conteudo a\n")
    escrever(os.path.join(kit, "pasta/b.txt"), "conteudo b\n")
    escrever(os.path.join(kit, "mem.txt"), "conteudo mem\n")
    escrever(os.path.join(kit, "adapt.txt"), "original\n")
    escrever(os.path.join(kit, "inst.txt"), "template\n")
    escrever(os.path.join(kit, "cheio.txt"), "template2\n")
    escrever(os.path.join(kit, "pleno-kit.md"),
             "---\nname: pleno\nmodel: <MODELO_PLENO>\n---\ncorpo\n")
    escrever(os.path.join(kit, "oc-kit.json"),
             json.dumps({"model": "<MODELO_PRINCIPAL>", "small_model": "<MODEO_LEVE>"}))
    shutil.copy(os.path.join(AQUI, "atualizar.py"), os.path.join(kit, "atualizar.py"))
    escrever(os.path.join(kit, "maquina.json"), json.dumps(MANIFESTO, indent=1, ensure_ascii=False))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "-m", "kit")

    proj = os.path.join(base, "proj")
    os.makedirs(proj)
    git(proj, "init", "-q")
    escrever(os.path.join(proj, "spec/_fontes/um.txt"), "conteudo um\n")
    escrever(os.path.join(proj, "spec/_fontes/pasta/a.txt"), "conteudo a\n")
    escrever(os.path.join(proj, "spec/_fontes/pasta/b.txt"), "EDITADO\n")
    escrever(os.path.join(proj, "spec/_fontes/adapt.txt"), "meu port\n")
    escrever(os.path.join(proj, "inst.txt"), "template\n")
    escrever(os.path.join(proj, "cheio.txt"), "preenchido\n")
    os.makedirs(os.path.join(proj, "spec/vazia"))
    escrever(os.path.join(proj, "spec/comconteudo/do-usuario.txt"), "fica\n")
    escrever(os.path.join(proj, ".gitignore"), "docs/\nspec/\nlinha-alheia\n")
    escrever(os.path.join(proj, ".git/info/exclude"), "spec/\n.claude\n")
    git(proj, "add", "-A")
    git(proj, "commit", "-q", "-m", "projeto")
    escrever(os.path.join(proj, "spec/_fontes/kit.json"),
             json.dumps({"adaptadas": {"spec/_fontes/adapt.txt":
                                       {"local": blob(os.path.join(proj, "spec/_fontes/adapt.txt")),
                                        "kit": blob(os.path.join(kit, "adapt.txt"))}}}, indent=1))
    git(proj, "config", "core.hooksPath", "spec/_fontes/hooks")

    mem = os.path.join(base, "mem")
    escrever(os.path.join(mem, "mem.txt"), "conteudo mem\n")
    return kit, proj, mem


def ctx_de(kit, proj, mem):
    return {"kit": kit, "proj": proj, "manifesto": MANIFESTO,
            "respostas": {"valor": {"runtimes": ["claude"]}}, "git": proj, "mem": mem}


def main():
    base = tempfile.mkdtemp(prefix="remocao-")
    try:
        kit, proj, mem = montar(base)
        ctx = ctx_de(kit, proj, mem)

        # --- planejar sem as flags ---
        planejadas, pend, contagem = remocao.planejar(ctx, {})
        destinos = {a["destino"] for a in planejadas if a["tipo"] == "apaga"}
        conferir("peça igual ao kit entra em apaga", "spec/_fontes/um.txt" in destinos)
        conferir("peça de pasta abre em arquivos e a igual entra", "spec/_fontes/pasta/a.txt" in destinos)
        conferir("peça registrada em adaptadas entra", "spec/_fontes/adapt.txt" in destinos)
        conferir("instância do template entra", "inst.txt" in destinos)
        conferir("o kit.json entra", "spec/_fontes/kit.json" in destinos)
        conferir("contagem: 5 arquivos e 1 pasta", contagem == (5, 1))

        textos = [p["texto"] for p in pend]
        ondes = [p["onde"] for p in pend]
        conferir("peça editada vira pendência e não entra em apaga",
                 "spec/_fontes/pasta/b.txt" in ondes and "spec/_fontes/pasta/b.txt" not in destinos
                 and any("apague à mão" in t for t in textos))
        conferir("instância preenchida vira pendência", "cheio.txt" in ondes)
        conferir("memória sem a flag vira pendência",
                 any(p["categoria"] == "memória" for p in pend)
                 and not any(a["tipo"] == "apaga" and a["destino"].startswith(mem)
                             for a in planejadas))
        conferir("spec/ sem a flag vira pendência",
                 any(p["categoria"] == "spec" and p["onde"] == "spec/" for p in pend))

        pastas = [a["destino"] for a in planejadas if a["tipo"] == "pasta-fora"]
        conferir("pasta vazia entra em pasta-fora", "spec/vazia" in pastas)
        conferir("pasta com conteúdo do usuário fica", "spec/comconteudo" not in pastas)

        desconfig = [a for a in planejadas if a["tipo"] == "desconfig"]
        conferir("core.hooksPath do kit entra em desconfig",
                 len(desconfig) == 1 and desconfig[0]["valor"] == "spec/_fontes/hooks")
        gitignore = [a for a in planejadas if a["tipo"] == "linha-fora" and a["arquivo"] == ".gitignore"]
        conferir("linha-fora do .gitignore: as duas que estão lá", len(gitignore) == 2)
        exclude = [a for a in planejadas if a["tipo"] == "linha-fora" and a["arquivo"] != ".gitignore"]
        conferir("linha-fora do exclude: as duas que estão lá", len(exclude) == 2)

        # --- aplicar e conferir o chão ---
        resultado = acoes.executar(planejadas, proj)
        conferir("aplicar remove o que era do kit",
                 not os.path.exists(os.path.join(proj, "spec/_fontes/um.txt"))
                 and not os.path.exists(os.path.join(proj, "inst.txt"))
                 and not os.path.exists(os.path.join(proj, "spec/_fontes/kit.json")))
        conferir("aplicar não mexe no que é do usuário",
                 os.path.exists(os.path.join(proj, "spec/_fontes/pasta/b.txt"))
                 and os.path.exists(os.path.join(proj, "cheio.txt"))
                 and os.path.exists(os.path.join(proj, "spec/comconteudo/do-usuario.txt")))
        conferir("linha alheia fica no .gitignore",
                 "linha-alheia" in open(os.path.join(proj, ".gitignore"), encoding="utf-8").read()
                 and "spec/" not in open(os.path.join(proj, ".gitignore"), encoding="utf-8").read())
        conferir("o exclude perde as linhas do kit",
                 open(os.path.join(proj, ".git/info/exclude"), encoding="utf-8").read() == "")
        conferir("pasta vazia sai", not os.path.exists(os.path.join(proj, "spec/vazia")))
        _, hooks = remocao._git(proj, "config", "--get", "core.hooksPath")
        conferir("core.hooksPath volta vazio", hooks == "")

        # --- segunda chamada: nada a fazer ---
        planejadas2, pend2, contagem2 = remocao.planejar(ctx, {})
        conferir("segunda chamada: nada para apagar", contagem2 == (0, 0))
        conferir("segunda chamada: as pendências do usuário seguem",
                 "spec/_fontes/pasta/b.txt" in [p["onde"] for p in pend2])

        # --- a gravação de modelos do instalar é do kit: o remover a reconhece ---
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: sonnet\n---\ncorpo\n")
        escrever(os.path.join(proj, "opencode.json"),
                 json.dumps({"model": "google/gemini-x", "small_model": "google/gemini-mini",
                             "agent": {"explore": {"model": "google/gemini-x"}}}, indent=2) + "\n")
        escrever(os.path.join(proj, "spec/_fontes/kit.json"),
                 json.dumps({"modelos": {"claude": {"pleno": "sonnet"},
                                         "opencode": {"principal": "google/gemini-x",
                                                      "leve": "google/gemini-mini"}}}, indent=1))
        planejadas_m, _, _ = remocao.planejar(ctx, {})
        destinos_m = {a["destino"] for a in planejadas_m if a["tipo"] == "apaga"}
        conferir("a instância com só os modelos do kit.json gravados entra em apaga",
                 ".claude/agents/pleno.md" in destinos_m and "opencode.json" in destinos_m)
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: sonnet\nnome: o projeto\n---\ncorpo\n")
        _, pend_nome, _ = remocao.planejar(ctx, {})
        conferir("a instância que o projeto editou além do modelo fica",
                 any(p["onde"] == ".claude/agents/pleno.md" and "apague à mão" in p["texto"]
                     for p in pend_nome))
        escrever(os.path.join(proj, ".claude/agents/pleno.md"),
                 "---\nname: pleno\nmodel: claude-sonnet-5-5\n---\ncorpo\n")
        escrever(os.path.join(proj, "spec/_fontes/kit.json"), json.dumps({"adaptadas": {}}, indent=1))
        _, pend_sj, _ = remocao.planejar(ctx, {})
        conferir("sem os modelos no kit.json, o model fora do padrão fica de fora",
                 any(p["onde"] == ".claude/agents/pleno.md" and "apague à mão" in p["texto"]
                     for p in pend_sj))

        # --- com as flags ---
        escrever(os.path.join(proj, "spec/produto.md"), "do usuario\n")
        _, _, _ = remocao.planejar(ctx, {"spec": True})
        conferir("com --spec não há pendência de spec/",
                 not any(p["categoria"] == "spec" for p in remocao.planejar(ctx, {"spec": True})[1]))
        com_mem, pend_mem, cont_mem = remocao.planejar(ctx, {"memoria": True})
        conferir("com --memoria a peça de memória entra",
                 any(a["destino"] == os.path.join(mem, "mem.txt") for a in com_mem)
                 and not any(p["categoria"] == "memória" for p in pend_mem))

        # --- hooksPath alheio ---
        git(proj, "config", "core.hooksPath", "outra/pasta")
        _, pend3, _ = remocao.planejar(ctx, {})
        conferir("hooksPath alheio vira pendência e não mexe",
                 any(p["categoria"] == "git" and "valor alheio" in p["texto"] for p in pend3)
                 and not any(a["tipo"] == "desconfig" for a in remocao.planejar(ctx, {})[0]))

        # --- mutação: sem a checagem de blob ---
        caminho = os.path.join(AQUI, "instalador", "remocao.py")
        original = open(caminho, encoding="utf-8").read()
        mutado = original.replace('if b in atualizar.historico(origem_rel):\n            return True',
                                  'if True:\n            return True')
        try:
            open(caminho, "w", encoding="utf-8").write(mutado)
            importlib.reload(remocao)
            vermelho, pend_vermelho, _ = remocao.planejar(ctx, {})
            conferir("mutação: sem a checagem, o editado entra em apaga (vermelho)",
                     any(a["tipo"] == "apaga" and a["destino"] == "spec/_fontes/pasta/b.txt"
                         for a in vermelho)
                     and not any(p["onde"] == "spec/_fontes/pasta/b.txt" for p in pend_vermelho))
        finally:
            open(caminho, "w", encoding="utf-8").write(original)
            importlib.reload(remocao)
            _, pend_verde, _ = remocao.planejar(ctx, {})
            conferir("mutação desfeita: o editado volta a ficar de fora (verde)",
                     any(p["onde"] == "spec/_fontes/pasta/b.txt"
                         and "apague à mão" in p["texto"] for p in pend_verde))
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("remocao: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
