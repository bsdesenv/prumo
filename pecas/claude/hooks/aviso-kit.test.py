#!/usr/bin/env python3
"""Harness do aviso-kit.py: kit falso com tags, projeto com e sem kit.json.

Prova os dois sentidos (avisa quando a ultima tag e mais nova, cala quando o projeto esta nela ou
depois dela) e o silencio em todo caso sem dado: sem kit.json, sem kit, sem tag, kit.json quebrado.
Na porta npm, sem kit clonado, um npm falso no PATH diz a versao do registro, uma vez por dia.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aviso-kit.py")
falhas = []
saidas = []  # cada saida do hook, para conferir as palavras proibidas em toda mensagem


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
                   capture_output=True)


with tempfile.TemporaryDirectory() as tmp:
    kit, proj = os.path.join(tmp, "kit"), os.path.join(tmp, "proj")
    os.makedirs(kit)
    os.makedirs(os.path.join(proj, "spec", "_fontes"))
    git(kit, "init", "-q")
    git(kit, "commit", "-q", "--allow-empty", "-m", "a")
    git(kit, "tag", "v1.9.0")
    git(kit, "commit", "-q", "--allow-empty", "-m", "b")
    git(kit, "tag", "v1.10.0")
    git(kit, "commit", "-q", "--allow-empty", "-m", "c, depois da tag")

    def rodar(gravado, pasta=None, **env):
        pasta = pasta or proj
        caminho = os.path.join(pasta, "spec", "_fontes", "kit.json")
        if gravado is None:
            if os.path.exists(caminho):
                os.remove(caminho)
        else:
            with open(caminho, "w") as f:
                f.write(gravado if isinstance(gravado, str) else json.dumps(gravado))
        e = {k: v for k, v in os.environ.items() if k != "PRUMO"}
        e.update(CLAUDE_PROJECT_DIR=pasta, **env)
        r = subprocess.run([sys.executable, HOOK], input="{}", capture_output=True, text=True, env=e)
        saidas.append(r.stdout.strip())
        return r.returncode, r.stdout.strip()

    def texto_clone(nova, atual):
        return (f"Há versão nova do prumo: {nova} (este projeto está em {atual}). O que mudou está no "
                "CHANGELOG.md do kit, e o passo a passo para atualizar, no ATUALIZAR.md do kit.")

    def texto_npm(nova, atual):
        fixa = f"npx @bsdesenv/prumo@{nova.lstrip('v')}"
        return (f"Há versão nova do prumo: {nova} (este projeto está em {atual}). Para ver o que muda: "
                f"{fixa} atualizar. Para aplicar: {fixa} atualizar --aplicar.")

    rc, out = rodar({"versao": "v1.9.0"}, PRUMO=kit)
    msg = json.loads(out).get("systemMessage", "") if out else ""
    conferir("avisa quando a ultima tag e mais nova, com a mensagem inteira",
             rc == 0 and msg == texto_clone("v1.10.0", "v1.9.0"))
    conferir("o aviso vai so ao usuario: sem contexto para o modelo", out and "additionalContext" not in out)
    conferir("versao numerica, nao de texto: v1.10.0 e mais nova que v1.9.0", bool(msg))
    conferir("cala na ultima tag", rodar({"versao": "v1.10.0"}, PRUMO=kit) == (0, ""))
    conferir("cala depois da ultima tag (commits sem release)",
             rodar({"versao": "v1.10.0-1-gabc1234-dirty"}, PRUMO=kit) == (0, ""))
    aviso = lambda out: json.loads(out).get("systemMessage", "") if out else ""
    conferir("sem versao gravada: avisa como desconhecida", "versão desconhecida" in aviso(rodar({}, PRUMO=kit)[1]))
    conferir("sem kit.json: silencio", rodar(None) == (0, ""))
    conferir("sem PRUMO e sem kit na pasta dos projetos: silencio", rodar({"versao": "v1.9.0"}) == (0, ""))
    conferir("kit.json quebrado: silencio", rodar("{nao e json") == (0, ""))
    semtag = os.path.join(tmp, "semtag")
    os.makedirs(semtag)
    git(semtag, "init", "-q")
    git(semtag, "commit", "-q", "--allow-empty", "-m", "a")
    conferir("kit sem tag: silencio", rodar({"versao": "v1.9.0"}, PRUMO=semtag) == (0, ""))

    # O kit pela convencao: clonado na raiz da pasta dos projetos e achado subindo a partir do projeto,
    # sem caminho no kit.json. A tag nova chega pela busca diaria, sem ninguem fazer git pull no kit.
    origem = os.path.join(tmp, "origem")
    os.makedirs(origem)
    git(origem, "init", "-q")
    git(origem, "commit", "-q", "--allow-empty", "-m", "a")
    git(origem, "tag", "v2.0.0")
    projetos = os.path.join(tmp, "projetos")
    clone = os.path.join(projetos, "prumo")
    subprocess.run(["git", "clone", "-q", origem, clone], check=True, capture_output=True)
    open(os.path.join(clone, "COMO-REPLICAR.md"), "w").close()
    app = os.path.join(projetos, "app")
    os.makedirs(os.path.join(app, "spec", "_fontes"))
    git(origem, "tag", "v2.1.0")
    conferir("acha o kit ao lado sem caminho no kit.json e busca a tag que o clone nao tinha",
             aviso(rodar({"versao": "v2.0.0"}, pasta=app)[1]) == texto_clone("v2.1.0", "v2.0.0"))
    git(origem, "tag", "v2.2.0")
    conferir("busca as tags no maximo uma vez por dia",
             aviso(rodar({"versao": "v2.0.0"}, pasta=app)[1]) == texto_clone("v2.1.0", "v2.0.0"))
    marca = os.path.join(clone, ".git", "prumo-busca")
    velho = time.time() - 2 * 86400

    def envelhecer():
        if os.path.exists(marca):
            os.utime(marca, (velho, velho))
    envelhecer()
    conferir("passado um dia, busca de novo",
             aviso(rodar({"versao": "v2.0.0"}, pasta=app)[1]) == texto_clone("v2.2.0", "v2.0.0"))
    git(clone, "remote", "set-url", "origin", os.path.join(tmp, "nao-existe"))
    envelhecer()
    rc, out = rodar({"versao": "v2.0.0"}, pasta=app)
    conferir("remoto fora do ar: avisa pelas tags que tem, sem erro",
             rc == 0 and aviso(out) == texto_clone("v2.2.0", "v2.0.0"))
    conferir("PRUMO vence a convencao", rodar({"versao": "v1.10.0"}, pasta=app, PRUMO=kit) == (0, ""))
    oculto = os.path.join(tmp, "outros", ".prumo")
    subprocess.run(["git", "clone", "-q", origem, oculto], check=True, capture_output=True)
    open(os.path.join(oculto, "COMO-REPLICAR.md"), "w").close()
    fundo = os.path.join(tmp, "outros", "cliente", "app")
    os.makedirs(os.path.join(fundo, "spec", "_fontes"))
    conferir("acha .prumo, de projeto numa subpasta",
             aviso(rodar({"versao": "v1.0.0"}, pasta=fundo)[1]) == texto_clone("v2.2.0", "v1.0.0"))

    # Porta npm: projeto do npx, sem kit clonado. O npm falso anota cada chamada e responde o que
    # NPM_VERSAO manda; NPM_MODO=falha sai com erro e NPM_MODO=trava nunca responde.
    falso = os.path.join(tmp, "npm-falso")
    os.makedirs(falso)
    chamadas = os.path.join(tmp, "npm-chamadas.txt")
    with open(os.path.join(falso, "npm"), "w") as f:
        f.write(f'#!/bin/sh\necho "$npm_config_update_notifier $*" >> "{chamadas}"\n'
                'case "$NPM_MODO" in\nfalha) exit 1 ;;\ntrava) exec sleep 30 ;;\nesac\necho "$NPM_VERSAO"\n')
    os.chmod(os.path.join(falso, "npm"), 0o755)
    com_npm = falso + os.pathsep + os.environ.get("PATH", "")
    sem_npm = os.path.join(tmp, "sem-npm")
    os.makedirs(sem_npm)
    os.symlink(shutil.which("git"), os.path.join(sem_npm, "git"))

    def projeto_npx(nome):
        p = os.path.join(tmp, "npx", nome)
        os.makedirs(os.path.join(p, "spec", "_fontes"))
        git(p, "init", "-q")
        return p

    def marca_de(p):
        return os.path.join(p, ".git", "prumo-busca")

    def ler(caminho):
        with open(caminho) as f:
            return f.read()

    def chamadas_npm():
        return ler(chamadas).splitlines() if os.path.exists(chamadas) else []

    a = projeto_npx("a")
    rc, out = rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=a, PATH=com_npm, NPM_VERSAO="2.2.0")
    conferir("porta npm sem kit: busca o registro e avisa com as duas versoes",
             rc == 0 and aviso(out) == texto_npm("v2.2.0", "v2.0.0"))
    conferir("porta npm: o caminho do npx não sai da mensagem, e o ATUALIZAR.md do kit não entra",
             "npx @bsdesenv/prumo@2.2.0 atualizar --aplicar" in aviso(out) and "caminho" not in aviso(out)
             and "ATUALIZAR.md" not in aviso(out))
    conferir("a busca e um npm view do pacote, com o aviso do npm desligado",
             chamadas_npm() == ["false view @bsdesenv/prumo version"])
    conferir("a marca guarda a versao lida do registro, sem o v", ler(marca_de(a)) == "2.2.0")
    rc, out = rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=a, PATH=com_npm, NPM_VERSAO="9.9.9")
    conferir("segunda sessao no mesmo dia: nao chama o npm e avisa pela marca",
             aviso(out) == texto_npm("v2.2.0", "v2.0.0") and len(chamadas_npm()) == 1)
    os.utime(marca_de(a), (velho, velho))
    rc, out = rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=a, PATH=com_npm, NPM_MODO="falha")
    conferir("marca de mais de um dia e registro fora do ar: sai 0 em silencio, marca guarda a versao antiga",
             (rc, out) == (0, "") and len(chamadas_npm()) == 2 and ler(marca_de(a)) == "2.2.0"
             and time.time() - os.path.getmtime(marca_de(a)) < 60)
    os.utime(marca_de(a), (velho, velho))
    rc, out = rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=a, PATH=com_npm, NPM_VERSAO="2.3.0")
    conferir("marca velha busca de novo e avisa a versao nova",
             aviso(out) == texto_npm("v2.3.0", "v2.0.0") and len(chamadas_npm()) == 3)

    f1 = projeto_npx("falha")
    conferir("npm que falha: sai 0 em silencio",
             rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=f1, PATH=com_npm, NPM_MODO="falha") == (0, ""))
    conferir("a falha conta o dia: a sessao seguinte nao chama o npm",
             rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=f1, PATH=com_npm, NPM_MODO="falha") == (0, "")
             and len(chamadas_npm()) == 4)
    t1 = projeto_npx("trava")
    inicio = time.time()
    rc, out = rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=t1, PATH=com_npm, NPM_MODO="trava")
    conferir("npm que nao responde: corta em 5 s e sai 0 em silencio", (rc, out) == (0, "") and time.time() - inicio < 8)
    s1 = projeto_npx("sem-npm")
    conferir("sem npm no PATH: sai 0 em silencio e nao gasta o dia",
             rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=s1, PATH=sem_npm) == (0, "")
             and not os.path.exists(marca_de(s1)))

    i1 = projeto_npx("igual")
    conferir("registro com a mesma versao: cala",
             rodar({"versao": "v2.3.0", "porta": "npm"}, pasta=i1, PATH=com_npm, NPM_VERSAO="2.3.0") == (0, ""))
    m1 = projeto_npx("menor")
    conferir("registro com versao menor: cala",
             rodar({"versao": "v2.3.0", "porta": "npm"}, pasta=m1, PATH=com_npm, NPM_VERSAO="2.2.9") == (0, ""))
    n1 = projeto_npx("numerica")
    conferir("versao do registro comparada como numero: 2.10.0 e mais nova que 2.9.0",
             aviso(rodar({"versao": "v2.9.0", "porta": "npm"}, pasta=n1, PATH=com_npm,
                         NPM_VERSAO="2.10.0")[1]) == texto_npm("v2.10.0", "v2.9.0"))

    antes = len(chamadas_npm())
    semgit = os.path.join(tmp, "npx", "sem-git")
    os.makedirs(os.path.join(semgit, "spec", "_fontes"))
    conferir("projeto sem git: sai 0 em silencio, sem npm",
             rodar({"versao": "v2.0.0", "porta": "npm"}, pasta=semgit, PATH=com_npm, NPM_VERSAO="2.2.0") == (0, "")
             and len(chamadas_npm()) == antes)
    c1 = projeto_npx("clone")
    conferir("porta clone sem kit achado: silencio, sem npm",
             rodar({"versao": "v1.9.0", "porta": "clone"}, pasta=c1, PATH=com_npm, NPM_VERSAO="9.9.9") == (0, "")
             and len(chamadas_npm()) == antes)
    conferir("porta clone com o kit achado segue como hoje",
             aviso(rodar({"versao": "v1.9.0", "porta": "clone"}, PRUMO=kit)[1]) == texto_clone("v1.10.0", "v1.9.0"))
    conferir("porta npm com o kit achado segue como hoje, sem npm",
             aviso(rodar({"versao": "v1.9.0", "porta": "npm"}, PRUMO=kit,
                         PATH=com_npm, NPM_VERSAO="9.9.9")[1]) == texto_clone("v1.10.0", "v1.9.0")
             and len(chamadas_npm()) == antes)

    mensagens = [aviso(s) for s in saidas if s]
    conferir("nenhuma mensagem ao usuario fala em vermelho, amarelo, regrava ou TTL",
             bool(mensagens) and not any(p in m.lower() for m in mensagens
                                         for p in ("vermelho", "amarelo", "regrava", "ttl")))

print(f"aviso-kit: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
