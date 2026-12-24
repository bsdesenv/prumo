#!/usr/bin/env python3
"""Harness do manutencao/gerar-historico.py: um kit falso git com renomeacao e uma pasta, e o pecas.json conferido
contra o proprio git.

Prova que cada origem sai aberta em arquivos, com o atual igual ao blob da arvore e o historico igual
ao do git log --follow (a renomeacao entra); que os objetos tem o conteudo de cada blob das instancias e
do pre-commit, e de mais ninguem; que duas execucoes dao os mesmos bytes; e que clone raso e subpasta saem
1 dizendo por que.

E prova a trava de generico no historico: versao atual com achado sai 1; versao antiga com achado sai 1
listando o hash, sem repetir o trecho, ate o hash entrar no historico-retido, que tira o conteudo e
deixa o hash; a lista local acha o termo que a camada de padroes nao ve; sem a trava, sai 1.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        f.write(texto)


def arvore(raiz):
    """Conteudo de todo arquivo sob a raiz: duas execucoes tem que dar o mesmo mapa."""
    r = {}
    for d, _, arqs in os.walk(raiz):
        for a in arqs:
            with open(os.path.join(d, a), "rb") as f:
                r[os.path.relpath(os.path.join(d, a), raiz)] = f.read()
    return r


def git(cwd, env, *args):
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, check=True).stdout


def commit(kit, env, msg):
    git(kit, env, "add", "-A")
    git(kit, env, "commit", "-q", "-m", msg)


def por_gerador(pasta):
    """O gerador e o que ele importa do kit, na pasta que vai roda-lo."""
    os.makedirs(os.path.join(pasta, "manutencao"), exist_ok=True)
    shutil.copy(os.path.join(AQUI, "manutencao", "gerar-historico.py"), os.path.join(pasta, "manutencao"))
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(pasta, "instalador"), dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))


def rodar(pasta, env):
    return subprocess.run([sys.executable, "manutencao/gerar-historico.py"], cwd=pasta, env=env,
                          capture_output=True, text=True)


def esperado(kit, env, origem):
    """O historico como o git o conta: todo blob da origem no git log --follow -m, renomeacoes e merges incluidos."""
    saida = git(kit, env, "log", "--follow", "-m", "--format=", "--raw", "--no-abbrev", "--", origem).decode()
    hashes = set()
    for linha in saida.splitlines():
        if linha.startswith(":"):
            hashes.update(linha.split()[2:4])
    hashes.discard("0" * 40)
    return sorted(hashes)


with tempfile.TemporaryDirectory() as tmp:
    home = os.path.join(tmp, "home")
    os.makedirs(home)
    cfg = os.path.join(tmp, "gitconfig")
    escrever(cfg, "[user]\n\tname = teste\n\temail = teste@example.com\n[commit]\n\tgpgsign = false\n")
    # Sem GIT_* herdado (um hook pode trazer GIT_INDEX_FILE) e sem a config do usuario.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "XDG_CONFIG_HOME"}
    env.update(HOME=home, GIT_CONFIG_GLOBAL=cfg, GIT_CONFIG_NOSYSTEM="1")
    # O modo do CI de pull request nao entra: a trava confere com a lista, como no prepack da maquina.
    for var in ("PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME"):
        env.pop(var, None)
    # A lista de termos vem so da chave prumo.termos, na configuracao isolada, com um termo inventado.
    # O caso sem a chave usa env_sem_chave.
    lista = os.path.join(tmp, "termos-proibidos")
    escrever(lista, "termo-de-teste\n")
    env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="prumo.termos", GIT_CONFIG_VALUE_0=lista)
    env_sem_chave = {k: v for k, v in env.items()
                     if k not in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")}

    kit = os.path.join(tmp, "kit")
    os.makedirs(kit)
    git(kit, env, "init", "-q")
    escrever(os.path.join(kit, "arq.txt"), "v1\n")
    escrever(os.path.join(kit, "antigo.md"), "linha 1\nlinha 2\nlinha 3\nlinha 4\n")
    escrever(os.path.join(kit, "pasta", "a.txt"), "a\n")
    escrever(os.path.join(kit, "pasta", "b.txt"), "".join("b%d\n" % i for i in range(1, 9)))
    escrever(os.path.join(kit, "pasta", "__pycache__", "a.cpython-312.pyc"), "lixo\n")
    escrever(os.path.join(kit, "maquina.json"), json.dumps({"pecas": [
        {"origem": "arq.txt", "destino": "arq.txt"},
        {"origem": "novo.md", "destino": "novo.md"},
        {"origem": "pasta", "destino": "pasta"},
        {"origem": "pecas/hooks/pre-commit", "destino": "spec/_fontes/hooks/pre-commit"},
    ], "instancias": [
        {"origem": "inst/agente.md", "destino": ".claude/agents/agente.md"},
    ]}))
    agente_v1 = "---\nname: agente\nmodel: <MODELO_PLENO>\n---\ncorpo v1\n"
    escrever(os.path.join(kit, "inst", "agente.md"), agente_v1)
    escrever(os.path.join(kit, "pecas", "hooks", "pre-commit"), "#!/bin/sh\n# v1\n")
    por_gerador(kit)
    escrever(os.path.join(kit, ".gitignore"), "/historico/\n__pycache__/\n")  # como no kit: o gerado nao entra nos commits
    trava = os.path.join(kit, "manutencao", "verificar-generico.sh")
    os.makedirs(os.path.dirname(trava), exist_ok=True)
    shutil.copy(os.path.join(AQUI, "manutencao", "verificar-generico.sh"), trava)
    commit(kit, env, "v1")
    antigo_v1 = git(kit, env, "rev-parse", "HEAD:antigo.md").decode().strip()

    escrever(os.path.join(kit, "arq.txt"), "v2\n")
    escrever(os.path.join(kit, "inst", "agente.md"), agente_v1.replace("<MODELO_PLENO>", "<MODELO_NOVO>"))
    escrever(os.path.join(kit, "pecas", "hooks", "pre-commit"), "#!/bin/sh\n# v2\n")
    commit(kit, env, "arq.txt v2")

    # Renomeia com conteudo quase igual: so o --follow liga o novo.md ao antigo.md.
    git(kit, env, "mv", "antigo.md", "novo.md")
    escrever(os.path.join(kit, "novo.md"), "linha 1\nlinha 2\nlinha 3\nlinha 4\nlinha 5\n")
    commit(kit, env, "renomeia antigo.md para novo.md")
    conferir("o kit falso tem a renomeacao que o --follow precisa achar",
             antigo_v1 in esperado(kit, env, "novo.md"))

    # Um merge sem conflito que une duas edicoes de b.txt em regioes distintas: o blob resultante nao
    # existe em nenhum dos pais, so no merge. Sem o -m do git log ele some do historico.
    arq_b = os.path.join(kit, "pasta", "b.txt")
    git(kit, env, "switch", "-q", "-c", "lado")
    escrever(arq_b, "".join(("b1 lado\n" if i == 1 else "b%d\n" % i) for i in range(1, 9)))
    commit(kit, env, "b.txt no lado")
    git(kit, env, "switch", "-q", "-")
    escrever(arq_b, "".join(("b8 main\n" if i == 8 else "b%d\n" % i) for i in range(1, 9)))
    commit(kit, env, "b.txt no main")
    git(kit, env, "merge", "-q", "--no-ff", "-m", "merge do lado", "lado")
    blob_merge = git(kit, env, "rev-parse", "HEAD:pasta/b.txt").decode().strip()
    conferir("o kit falso tem um blob que so existe no merge (nenhum pai o tem)",
             blob_merge not in (git(kit, env, "rev-parse", "HEAD^1:pasta/b.txt").decode().strip(),
                                git(kit, env, "rev-parse", "HEAD^2:pasta/b.txt").decode().strip()))

    r = rodar(kit, env)
    conferir("o script roda na raiz do kit falso", r.returncode == 0)
    with open(os.path.join(kit, "historico", "pecas.json"), encoding="utf-8") as f:
        dados = json.load(f)
    pecas = dados["pecas"]
    conferir("pecas.json: formato 1, e a pasta aberta em arquivos sem __pycache__",
             dados.get("formato") == 1 and sorted(pecas) == ["arq.txt", "inst/agente.md", "novo.md", "pasta/a.txt", "pasta/b.txt",
                                                            "pecas/hooks/pre-commit"])
    for origem, p in pecas.items():
        conferir(f"{origem}: atual e o blob da arvore",
                 p["atual"] == git(kit, env, "rev-parse", "HEAD:" + origem).decode().strip())
        conferir(f"{origem}: historico igual ao git log --follow", p["historico"] == esperado(kit, env, origem))
    conferir("novo.md: a versao antes da renomeacao entra no historico", antigo_v1 in pecas["novo.md"]["historico"])
    conferir("pasta/b.txt: o blob que so existe no merge entra no historico", blob_merge in pecas["pasta/b.txt"]["historico"])

    objetos = os.path.join(kit, "historico", "objetos")
    # So a instancia (o remover) e o pre-commit (a migracao) tem quem leia o texto antigo.
    hashes = {h for o in ("inst/agente.md", "pecas/hooks/pre-commit") for h in pecas[o]["historico"]}
    conferir("objetos: um arquivo por versao da instancia e do pre-commit, com o conteudo do git cat-file, e mais nenhum",
             len(hashes) == 4 and arvore(objetos) == {h: git(kit, env, "cat-file", "blob", h) for h in hashes})

    # A instancia leva o historico e o TEXTO de cada versao: o remover preenche o modelo antes de comparar.
    ag = pecas.get("inst/agente.md", {"atual": "", "historico": []})
    conferir("instancia: atual e o blob da arvore, e as duas versoes (a de antes do modelo mudar) no historico",
             ag["atual"] == git(kit, env, "rev-parse", "HEAD:inst/agente.md").decode().strip()
             and ag["historico"] == esperado(kit, env, "inst/agente.md") and len(ag["historico"]) == 2)
    conferir("instancia: o texto de cada versao esta em objetos, com o campo model como era",
             all(h in arvore(objetos) for h in ag["historico"])
             and agente_v1.encode() in arvore(objetos).values())

    antes = arvore(os.path.join(kit, "historico"))
    escrever(os.path.join(objetos, "0" * 40), "objeto de versao que saiu\n")
    r = rodar(kit, env)
    conferir("duas execucoes dao os mesmos bytes, e o objeto que sobrou some",
             r.returncode == 0 and arvore(os.path.join(kit, "historico")) == antes)

    # A trava de generico no historico. O e-mail se monta por partes: este arquivo passa pela trava do kit.
    real = "ana.souza" + "@" + "empresa-real.com.br"
    retido = os.path.join(kit, "manutencao", "historico-retido")
    antes = arvore(os.path.join(kit, "historico"))
    escrever(os.path.join(kit, "arq.txt"), "v3\ncontato: " + real + "\n")
    commit(kit, env, "arq.txt com e-mail")
    plantado = git(kit, env, "rev-parse", "HEAD:arq.txt").decode().strip()
    r = rodar(kit, env)
    conferir("versao atual com e-mail real sai 1 e diz que e a atual",
             r.returncode == 1 and "versao atual" in r.stderr and "arq.txt" in r.stderr)
    conferir("a falha deixa o historico anterior como estava", arvore(os.path.join(kit, "historico")) == antes)

    escrever(os.path.join(kit, "arq.txt"), "v4\n")
    commit(kit, env, "arq.txt sem e-mail")
    r = rodar(kit, env)
    conferir("versao antiga com e-mail numa peca sem leitor nao para o prepack, e o texto dela nao vai",
             r.returncode == 0 and plantado not in arvore(objetos))

    inst = os.path.join(kit, "inst", "agente.md")
    escrever(inst, agente_v1 + "contato: " + real + "\n")
    commit(kit, env, "agente com e-mail")
    plantado = git(kit, env, "rev-parse", "HEAD:inst/agente.md").decode().strip()
    escrever(inst, agente_v1 + "v4\n")
    commit(kit, env, "agente sem e-mail")
    r = rodar(kit, env)
    conferir("versao antiga com e-mail real sai 1 e lista o hash a reter",
             r.returncode == 1 and plantado in r.stderr and "historico-retido" in r.stderr)
    conferir("a saida nao repete o trecho acusado", real not in r.stderr + r.stdout)

    escrever(retido, "# versao com e-mail\n" + plantado + "  # inst/agente.md\n")
    r = rodar(kit, env)
    with open(os.path.join(kit, "historico", "pecas.json"), encoding="utf-8") as f:
        pecas = json.load(f)["pecas"]
    conferir("com o hash retido, sai 0 e conta a versao retida", r.returncode == 0 and "1 versao(oes) retida" in r.stdout)
    conferir("o hash retido fica no historico da peca (a copia igual ainda e defasada)",
             plantado in pecas["inst/agente.md"]["historico"])
    conferir("o conteudo retido fica fora dos objetos", not os.path.exists(os.path.join(objetos, plantado)))

    escrever(inst, "linha 1\nProjeto Zorbax\n")
    commit(kit, env, "agente com termo")
    escrever(inst, agente_v1 + "v5\n")
    commit(kit, env, "agente sem termo")
    termo = git(kit, env, "rev-parse", "HEAD~1:inst/agente.md").decode().strip()
    r = rodar(kit, env_sem_chave)
    conferir("sem a chave prumo.termos, o gerador sai 1 e repassa a recusa da trava",
             r.returncode == 1 and "sem a lista de termos" in r.stderr)
    escrever(lista, "zorbax\n")
    r = rodar(kit, env)
    conferir("com a lista, o termo numa versao antiga sai 1 e lista o hash, com o motivo da lista local",
             r.returncode == 1 and termo in r.stderr and "# inst/agente.md (termo da lista local)" in r.stderr)
    # O gerador so repassa o motivo: a linha com a linha da lista sai da trava. Roda a trava como o gerador
    # a chama (--historico, na mesma configuracao), e a linha tem de casar o ACHADO do gerador.
    pasta_hist = os.path.join(tmp, "achado-de-termo")
    os.makedirs(os.path.join(pasta_hist, "objetos"))
    with open(os.path.join(pasta_hist, "objetos", termo), "wb") as f:
        f.write(git(kit, env, "cat-file", "blob", termo))
    atual_inst = git(kit, env, "rev-parse", "HEAD:inst/agente.md").decode().strip()
    with open(os.path.join(pasta_hist, "pecas.json"), "w", encoding="utf-8") as f:
        json.dump({"formato": 1, "pecas": {"inst/agente.md": {"atual": atual_inst, "historico": [termo]}}}, f)
    t = subprocess.run(["sh", trava, "--historico", pasta_hist], cwd=kit, env=env, capture_output=True, text=True)
    spec = importlib.util.spec_from_file_location("gerar_historico", os.path.join(AQUI, "manutencao", "gerar-historico.py"))
    gerador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gerador)
    linhas = t.stdout.splitlines()
    achado = gerador.ACHADO.match(linhas[0]) if len(linhas) == 1 else None
    conferir("a trava, rodada como o gerador a chama, acusa o termo com a linha da lista, e a linha casa o ACHADO do gerador",
             t.returncode == 1 and linhas == [f"inst/agente.md@{termo}:2: termo da lista local: linha 1 da lista"]
             and achado is not None and achado["motivo"] == "termo da lista local")
    conferir("a trava nao imprime o termo casado", "zorbax" not in (t.stdout + t.stderr).lower())
    escrever(lista, "termo-de-teste\n")

    atual = git(kit, env, "rev-parse", "HEAD:arq.txt").decode().strip()
    escrever(retido, plantado + "\n" + atual + "\n")
    r = rodar(kit, env)
    conferir("reter a versao atual sai 1", r.returncode == 1 and "versao atual de arq.txt" in r.stderr)
    escrever(retido, "nao-e-hash\n")
    r = rodar(kit, env)
    conferir("linha do historico-retido que nao e hash sai 1", r.returncode == 1 and "40 caracteres" in r.stderr)
    escrever(retido, plantado + "\n")
    os.remove(trava)
    r = rodar(kit, env)
    conferir("sem a trava de generico, sai 1 dizendo que falta", r.returncode == 1 and "falta" in r.stderr)
    shutil.copy(os.path.join(AQUI, "manutencao", "verificar-generico.sh"), trava)


    raso = os.path.join(tmp, "raso")
    git(tmp, env, "clone", "-q", "--depth", "1", "file://" + kit, raso)
    por_gerador(raso)
    r = rodar(raso, env)
    conferir("clone raso sai 1 dizendo que e raso", r.returncode == 1 and "raso" in r.stderr)
    conferir("clone raso nao grava historico", not os.path.exists(os.path.join(raso, "historico")))

    sub = os.path.join(kit, "sub")
    por_gerador(sub)
    r = rodar(sub, env)
    conferir("pasta dentro de outro repositorio sai 1 dizendo que nao e a raiz",
             r.returncode == 1 and "raiz" in r.stderr)

print(f"gerar-historico: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
