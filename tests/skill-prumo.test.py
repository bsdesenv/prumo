#!/usr/bin/env python3
"""Prova a skill `prumo`: a frase curta ("continue a instalação") acha o kit e segue o roteiro.

A peça é uma só (pecas/spec/prumo/SKILL.md), com sinal runtime: vale no Claude Code e no OpenCode, igual
byte a byte e sem número de versão. A prova instala de verdade, a partir de um clone temporário do kit,
nas três combinações de assistentes; roda o comando que a skill manda montar, com um npx falso no PATH;
e passa o atualizar e o remover num projeto que só usa o OpenCode, que não pode virar projeto com Claude
Code por causa dela. A skill não dispensa confirmação nenhuma, e o motivo está nos casos abaixo.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
# O produto resolve o caminho do projeto (realpath); no macOS o TMPDIR passa pelo link /var.
tempfile.tempdir = os.path.realpath(tempfile.gettempdir())
sys.path.insert(0, AQUI)

from instalador import respostas  # noqa: E402

PECA = "pecas/spec/prumo/SKILL.md"
DESTINO = ".claude/skills/prumo/SKILL.md"
FORMA_DO_VERSAO = ("Só rode o comando se o que ficou for exatamente três números separados por ponto. "
                   "Em qualquer outra forma, não rode e pergunte ao dev")
FALHAS = []


def conferir(nome, ok):
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def manifesto_e_texto():
    with open(os.path.join(AQUI, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    achadas = [p for p in manifesto["pecas"] if p["origem"] == PECA]
    conferir("o manifesto tem a peça uma vez, com destino em .claude/skills/prumo/, sinal runtime, core e sem opcional",
             len(achadas) == 1 and achadas[0]["destino"] == DESTINO and achadas[0]["sinal"] == "runtime"
             and achadas[0].get("core") is True and "opcional" not in achadas[0])
    existe = os.path.isfile(os.path.join(AQUI, PECA))
    conferir("a peça existe no kit", existe)
    return manifesto, ler(os.path.join(AQUI, PECA)) if existe else ""


def provas_do_texto(texto):
    partes = texto.split("---\n")
    cabecalho = partes[1] if len(partes) > 2 else ""
    chaves = re.findall(r"^([A-Za-z][\w-]*):", cabecalho, re.M)
    descricao = (re.findall(r"^description:(.*)$", cabecalho, re.M) or [""])[0]
    conferir("o nome é prumo e a descrição cita a frase curta",
             "name: prumo\n" in cabecalho and all(f in descricao for f in (
                 "continue a instalação do prumo", "continue a atualização do prumo", "continue a instalação")))
    conferir("a descrição diz que não serve para instalar biblioteca nem programa",
             "Não serve para instalar biblioteca" in descricao and "programa" in descricao)
    # A pergunta do fim diz que o assistente pode pedir a leitura da pasta do kit: a skill tem de avisar antes.
    conferir("a skill avisa ao dev, antes de ler a pasta do kit, que a leitura pode pedir confirmação",
             "Vou ler o roteiro do prumo, que fica fora do projeto. Se aparecer um pedido para permitir essa leitura, "
             "pode aceitar." in " ".join(texto.split()))
    # O `*` de uma regra Bash casa qualquer texto, com espaço: no lugar da versão ele aprovaria `npm:outro` ou um
    # endereço de git, que o npx baixa e roda. E skill com allowed-tools passa a pedir confirmação para ser usada.
    conferir("a skill não dispensa confirmação nenhuma: o cabeçalho só tem name e description",
             chaves == ["name", "description"])
    conferir("a skill não traz número de versão", bool(texto) and not re.search(r"\d+\.\d+|@v?\d", texto))
    conferir("a skill manda ler o versao do spec/_fontes/kit.json sem o v, e perguntar ao dev se falhar",
             "spec/_fontes/kit.json" in texto and "`versao`" in texto and 'tire o "v"' in texto
             and "pergunte ao dev" in texto)
    # O versao vem de um arquivo do projeto: `npm:outro`, um endereço de git, um `.tgz` ou um texto com `;` viraria outro
    # pacote ou outro comando, e no OpenCode o shell roda sem perguntar.
    seguido = " ".join(texto.split())
    conferir("a skill só roda o comando com o versao em três números separados por ponto; em outra forma, pergunta ao dev",
             FORMA_DO_VERSAO in seguido
             and seguido.index(FORMA_DO_VERSAO) < seguido.index("npx --yes @bsdesenv/prumo@<versao> caminho"))
    conferir("a skill leva ao Retomar do COMO-REPLICAR.md, ao ATUALIZAR.md, ao latest e à simulação",
             all(t in texto for t in ("COMO-REPLICAR.md", '"Retomar"', "ATUALIZAR.md",
                                      "npx --yes @bsdesenv/prumo@latest caminho",
                                      "instalar.py --projeto . --simular")))
    # Com peça pendente o kit.json fica na versão antiga: continuar a atualização por ela levaria ao roteiro velho.
    secoes = {t: " ".join(c.split()) for t, c in re.findall(r"^## \d+\. ([^\n]+)\n(.*?)(?=^## |\Z)", texto, re.M | re.S)}
    atualizacao = secoes.get("Continuar a atualização, ou atualizar para a versão nova", "")
    conferir("a atualização, continuada ou nova, acha o kit pelo latest, salvo a pasta que o pedido diz",
             list(secoes) == ["Achar a pasta do kit", "Continuar a instalação",
                              "Continuar a atualização, ou atualizar para a versão nova", "Dizer o que falta"]
             and "Se o pedido diz a pasta do kit, use essa." in atualizacao
             and "npx --yes @bsdesenv/prumo@latest caminho" in atualizacao
             and "o `kit.json` pode ainda dizer a versão antiga" in atualizacao
             and "@<versao>" not in atualizacao)
    # No OpenCode o external_directory também vale para editar e para o shell, com o edit liberado por padrão; e uma
    # chave em objeto no projeto troca o "deny" em texto do usuário. Por isso o kit não põe permissão nenhuma.
    mcp = json.loads(ler(os.path.join(AQUI, "pecas/mcp/opencode.json")))
    conferir("o opencode.json do kit não põe permissão nenhuma", "permission" not in mcp)


def preparar(base):
    """Um clone do kit com o instalador e o manifesto desta árvore, e um HOME e um git vazios."""
    home = os.path.join(base, "home")
    os.makedirs(home)
    gitconfig = os.path.join(base, "gitconfig")
    with open(gitconfig, "w", encoding="utf-8") as f:
        f.write("[user]\n\tname = Teste\n\temail = teste@example.com\n[init]\n\tdefaultBranch = main\n")
    env = dict(os.environ, HOME=home, GIT_CONFIG_GLOBAL=gitconfig, GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_SYSTEM=os.devnull, PYTHONDONTWRITEBYTECODE="1")
    opencode = os.path.join(base, "opencode-falso")
    with open(opencode, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\nif [ \"$1\" = models ]; then echo 'google/gemini-x'; exit 0; fi\nexit 2\n")
    os.chmod(opencode, 0o755)
    env["PRUMO_OPENCODE"] = opencode
    kit = os.path.join(base, "kit")
    subprocess.run(["git", "clone", "-q", AQUI, kit], check=True, env=env)
    for nome in ("instalar.py", "atualizar.py", "remover.py", "maquina.json"):
        shutil.copy2(os.path.join(AQUI, nome), os.path.join(kit, nome))
    shutil.rmtree(os.path.join(kit, "instalador"))
    shutil.copytree(os.path.join(AQUI, "instalador"), os.path.join(kit, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(AQUI, "pecas", "scripts", "segredos.py"),
                os.path.join(kit, "pecas", "scripts", "segredos.py"))
    return kit, env


def rodar(kit, env, comando, proj, *argumentos):
    return subprocess.run([sys.executable, os.path.join(kit, comando), "--projeto", proj, *argumentos],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)


def provas_da_instalacao(manifesto, base, kit, env):
    projetos = {}
    for rotulo, runtimes in (("so o Claude Code", "claude"), ("so o OpenCode", "opencode"),
                             ("os dois", "claude,opencode")):
        proj = os.path.join(base, "p-" + runtimes.replace(",", "-"))
        os.makedirs(proj)
        subprocess.run(["git", "-C", proj, "init", "-q"], check=True, env=env)
        r = rodar(kit, env, "instalar.py", proj, "--etapa", "maquina", "--runtimes", runtimes)
        skill = os.path.join(proj, DESTINO)
        conferir("%s: a instalação deixa a skill igual byte a byte à peça, e só uma cópia" % rotulo,
                 r.returncode == 0 and os.path.isfile(skill)
                 and ler_bytes(skill) == ler_bytes(os.path.join(AQUI, PECA))
                 and not os.path.exists(os.path.join(proj, ".opencode/skills/prumo"))
                 and not os.path.exists(os.path.join(proj, ".opencode/skill/prumo")))
        oc = os.path.join(proj, "opencode.json")
        if os.path.isfile(oc):
            conferir("%s: o opencode.json instalado não tem permissão nova" % rotulo,
                     "permission" not in json.loads(ler(oc)))
        projetos[runtimes] = proj
    proj = projetos["opencode"]
    # a skill, e o que está dentro das peças de sinal runtime que são pasta (a prumo_frente), não contam como Claude Code
    conferir("so o OpenCode: com a skill e a trava em .claude/, o projeto não é lido como projeto com Claude Code",
             os.path.isdir(os.path.join(proj, ".claude/hooks/prumo_frente"))
             and respostas.detectados(proj, manifesto) == ["opencode"])
    do_dev = os.path.join(base, "p-do-dev")
    shutil.copytree(proj, do_dev)
    with open(os.path.join(do_dev, ".claude/hooks/prumo_frente-do-dev.py"), "w", encoding="utf-8") as f:
        f.write("# do dev\n")
    conferir("arquivo do dev em .claude/, com nome parecido ao de uma pasta do kit, segue contando como Claude Code",
             respostas.detectados(do_dev, manifesto) == ["claude", "opencode"])
    r = rodar(kit, env, "instalar.py", proj, "--etapa", "maquina")
    kit_json = json.loads(ler(os.path.join(proj, "spec/_fontes/kit.json")))
    conferir("so o OpenCode: a segunda rodada segue só com o OpenCode",
             r.returncode == 0 and kit_json.get("runtimes") == ["opencode"]
             and not os.path.exists(os.path.join(proj, "CLAUDE.md"))
             and not os.path.exists(os.path.join(proj, ".claude/statusline.py")))
    return projetos


def provas_do_comando(texto, base, kit, env, proj):
    """O comando que a skill manda montar, com o versao do kit.json, imprime a pasta do kit."""
    molde = re.findall(r"`(npx --yes @bsdesenv/prumo@<versao> caminho)`", texto)
    conferir("a skill traz o comando a montar, com <versao> no lugar da versão", bool(molde))
    if not molde:
        return
    with open(os.path.join(kit, "package.json"), encoding="utf-8") as f:
        numero = json.load(f)["version"]
    bin_falso = os.path.join(base, "bin")
    os.makedirs(bin_falso)
    npx = os.path.join(bin_falso, "npx")
    with open(npx, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n[ \"$1\" = --yes ] && [ \"$2\" = \"@bsdesenv/prumo@$ESPERADA\" ] && [ \"$3\" = caminho ] "
                "&& [ $# = 3 ] || exit 9\nexec node \"$KIT_DO_PACOTE/bin/prumo.mjs\" caminho\n")
    os.chmod(npx, 0o755)
    # o versao que o kit grava no pacote do npm vem com "v"
    versao = "v" + numero
    ambiente = dict(env, PATH=bin_falso + os.pathsep + env["PATH"], KIT_DO_PACOTE=kit, ESPERADA=numero)
    comando = molde[0].replace("<versao>", versao[1:])
    r = subprocess.run(["sh", "-c", comando], cwd=proj, capture_output=True, text=True, env=ambiente)
    linhas = r.stdout.splitlines()
    conferir("o comando montado com o versao do kit.json, sem o v, imprime a pasta do kit na última linha",
             r.returncode == 0 and linhas != [] and linhas[-1] == os.path.realpath(kit))


def provas_do_atualizar_e_remover(manifesto, kit, env, proj):
    """Projeto de antes da skill (só OpenCode): o atualizar a traz, e o remover a leva embora."""
    pasta = os.path.dirname(os.path.join(proj, DESTINO))
    shutil.rmtree(pasta, ignore_errors=True)
    r = rodar(kit, env, "atualizar.py", proj, "--aplicar")
    conferir("atualizar --aplicar leva a skill a um projeto só com OpenCode que não a tem",
             r.returncode == 0 and os.path.isfile(os.path.join(proj, DESTINO)))
    r = rodar(kit, env, "atualizar.py", proj, "--aplicar")
    conferir("atualizar de novo: o projeto segue só com o OpenCode, sem peça do Claude Code",
             r.returncode == 0 and respostas.detectados(proj, manifesto) == ["opencode"]
             and not os.path.exists(os.path.join(proj, "CLAUDE.md"))
             and not os.path.exists(os.path.join(proj, ".claude/statusline.py")))
    r = rodar(kit, env, "remover.py", proj, "--sem-perguntas")
    conferir("remover tira a skill e a pasta dela, e não deixa o projeto com cara de Claude Code",
             r.returncode == 0 and not os.path.exists(pasta)
             and "claude" not in respostas.detectados(proj, manifesto))


def main():
    manifesto, texto = manifesto_e_texto()
    provas_do_texto(texto)
    with tempfile.TemporaryDirectory(prefix="skill-prumo-") as base:
        kit, env = preparar(base)
        projetos = provas_da_instalacao(manifesto, base, kit, env)
        provas_do_comando(texto, base, kit, env, projetos["claude"])
        provas_do_atualizar_e_remover(manifesto, kit, env, projetos["opencode"])
    print("\n%d falha(s)" % len(FALHAS))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
