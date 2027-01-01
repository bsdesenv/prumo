#!/usr/bin/env python3
"""Prova o que o instalar, o atualizar e o remover fazem com o painel, em projetos da banca.

O instalar diz uma vez como ver o painel; o atualizar troca a cópia que os gatilhos rodam, antes de o projeto passar
de versão; o remover tira o painel de todas as pastas de trabalho e deixa só o registro; e nenhuma falha do painel
derruba os três. Os kits de teste são clones da árvore de agora: um de versão antiga, um que dispara um gancho no meio
da troca e um com o painel quebrado.
Uso: python3 tests/painel-instalacao.test.py
"""
import contextlib
import fcntl
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(RAIZ, "tests", "painel")]
sys.dont_write_bytecode = True
import banca  # noqa: E402

FALHAS = []
TOTAL = 0
KIT = VELHA = MEIO = QUEBRADO = ""
ATUALIZAR = "o prumo atualizar troca a cópia do painel"
REMOVER = "o prumo remover tira o painel"
TITULO = "Para ver num lugar só o que está pronto, o que anda e o que falta:"
NAO_ATUALIZOU = "Não deu para atualizar o painel: "
NAO_TIROU = "Não deu para tirar o painel: "
PAROU = "O painel parou"
NO_PLANO = "o painel, na pasta do git"
# O aviso do OpenCode, chamado sozinho nos dois momentos dele.
PLUGIN = """
import { pathToFileURL } from "node:url"
const [plugin, pasta] = process.argv.slice(1)
const ganchos = await (await import(pathToFileURL(plugin))).AvisoPainel({ directory: pasta })
await ganchos["tool.execute.before"]({ tool: "task" }, { args: { subagent_type: "mecanico", prompt: "Tarefa: T-002" } })
await ganchos.event({ event: { type: "session.idle" } })
"""


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (str(detalhe)[-900:],) if detalhe != "" else ""))


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def mudar(caminho, antes, depois):
    texto = ler(caminho)
    assert antes in texto, (caminho, antes)
    escrever(caminho, texto.replace(antes, depois))


def clonar_o_kit(caixa):
    """O kit como está na árvore, num clone commitado: o instalador recusa peça sem commit."""
    kit = os.path.join(caixa, "kit")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(pasta, *args):
        # Sem a manutenção em segundo plano: a trava dela (maintenance.lock) sumia no meio da cópia do clone.
        return subprocess.run(["git", "-C", pasta, "-c", "maintenance.auto=false", "-c", "user.name=Teste",
                               "-c", "user.email=teste@exemplo.test", *args],
                              env=env, check=True, capture_output=True, timeout=120).stdout.decode("utf-8")

    git(RAIZ, "clone", "-q", RAIZ, kit)
    for rel in filter(None, git(RAIZ, "ls-files", "-z", "--modified", "--others", "--exclude-standard").split("\0")):
        os.makedirs(os.path.dirname(os.path.join(kit, rel)), exist_ok=True)
        shutil.copy2(os.path.join(RAIZ, rel), os.path.join(kit, rel))
    git(kit, "add", "-A")
    git(kit, "commit", "-q", "--allow-empty", "--no-verify", "-m", "a árvore de agora")
    return kit


def variantes(caixa):
    """(o kit de versão antiga, o que dispara um gancho no meio da troca, o de painel que não se importa)."""
    velha, meio, quebrado = (os.path.join(caixa, n) for n in ("kit-velho", "kit-meio", "kit-quebrado"))
    for destino in (velha, meio, quebrado):
        shutil.copytree(KIT, destino, symlinks=True)

    pacote = json.loads(ler(os.path.join(velha, "package.json")))
    escrever(os.path.join(velha, "package.json"), json.dumps(dict(pacote, version="1.0.0")))
    with open(os.path.join(velha, "instalador", "painel", "terminal.py"), "a", encoding="utf-8") as f:
        f.write("\n# a cópia antiga\n")

    elo = os.path.join(meio, "instalador", "com_painel.py")
    gancho = "__import__('subprocess').run(['sh', '-c', os.environ['%s']], cwd=proj, check=True)"
    mudar(elo, "gravar.PRAZO_DE_REMOVER) as minha:",
          "float(os.environ.get('PROVA_PRAZO') or gravar.PRAZO_DE_REMOVER)) as minha:")
    mudar(elo, "gravar.codigo(achado, comando.versao())\n",
          "gravar.codigo(achado, comando.versao())\n                    if os.environ.get('PROVA_NA_TRAVA'):\n"
          "                        %s\n" % (gancho % "PROVA_NA_TRAVA"))
    mudar(elo, "    yield falha\n",
          "    if os.environ.get('PROVA_SOLTA'):\n        %s\n    yield falha\n" % (gancho % "PROVA_SOLTA"))

    with open(os.path.join(quebrado, "instalador", "painel", "gravar.py"), "a", encoding="utf-8") as f:
        f.write("\nraise ImportError('quebrado')\n")
    return velha, meio, quebrado


def esperar(condicao, prazo=20):
    fim = time.time() + prazo
    while not condicao():
        if time.time() > fim:
            return False
        time.sleep(0.02)
    return True


def quieto(m):
    """Nenhum processo do painel desta máquina, três vezes seguidas."""
    marca, seguidas = os.path.basename(m.raiz) + "/", []

    def parado():
        saida = subprocess.run(["ps", "-A", "-ww", "-o", "args="], capture_output=True, timeout=30).stdout
        seguidas.append(not any(marca in x and "/prumo/painel/codigo " in x
                                for x in saida.decode("utf-8", "replace").split("\n")))
        return seguidas[-3:] == [True] * 3
    return esperar(parado)


def guarda(p):
    return os.path.join(p.pasta, ".git", "prumo", "painel")


def readme(p):
    return ler(os.path.join(guarda(p), "README.md"))


def rodar_o_kit(p, programa, *args, kit="", **mais):
    return p.rodar(sys.executable, os.path.join(kit or KIT, programa), *args, **mais)


def instalar(p, *args, **mais):
    return rodar_o_kit(p, "instalar.py", "--projeto", p.pasta, "--sem-perguntas", *args, **mais)


def atualizar(p, **mais):
    return rodar_o_kit(p, "atualizar.py", "--aplicar", "--projeto", p.pasta, **mais)


def remover(p, *args, **mais):
    return rodar_o_kit(p, "remover.py", "--projeto", p.pasta, *(args or ("--sem-perguntas",)), **mais)


def ligar(p, kit="", pasta=""):
    codigo, saida = p.maquina.rodar(pasta or p.pasta, sys.executable, os.path.join(kit or KIT, "painel.py"),
                                    "--sem-rede")
    assert codigo == 0, saida[-600:]


def commit(p, **env):
    return p.rodar("git", "commit", "-q", "--allow-empty", "--no-verify", "-m", "chore: ajuste", mais=env)


def envelhecer(p):
    """O projeto fica numa versão do prumo mais nova que a do kit antigo e mais velha que a de agora."""
    rel = "spec/_fontes/kit.json"
    kit = json.loads(p.ler(rel))
    p.escrever(rel, json.dumps(dict(kit, versao="v1.5.0"), indent=1, ensure_ascii=False) + "\n")
    p.git("add", rel)
    codigo, saida = commit(p)
    assert codigo == 0, saida[-600:]


def com_a_copia_velha(m, nome="loja"):
    """Um projeto com o painel ligado por um kit antigo, depois de o projeto passar de versão: ele parou."""
    p = m.projeto(nome)
    envelhecer(p)
    ligar(p, VELHA)
    commit(p)
    assert quieto(m) and PAROU in readme(p), readme(p)[:600]
    return p


def arquivos(pasta):
    """{caminho: conteúdo} de uma pasta, sem o que o Python gera; o link entra como link, sem seguir."""
    achados = {}
    for atual, pastas, nomes in os.walk(pasta):
        pastas[:] = [x for x in pastas if x != "__pycache__"]
        for nome in nomes:
            caminho = os.path.join(atual, nome)
            if not os.path.islink(caminho):
                with open(caminho, "rb") as f:
                    achados[os.path.relpath(caminho, pasta)] = f.read()
    return achados


def nomes(pasta):
    """Os caminhos de uma pasta, também os das pastas vazias, sem o .git e o que o Python gera."""
    achados = []
    for atual, pastas, soltos in os.walk(pasta):
        pastas[:] = [x for x in pastas if x not in (".git", "__pycache__")]
        achados += [os.path.relpath(os.path.join(atual, x), pasta) for x in pastas + soltos if x != ".git"]
    return sorted(achados)


def copia_e_de(p, kit):
    """A cópia que os gatilhos rodam é o pacote do painel deste kit, sem sobra."""
    codigo = os.path.join(guarda(p), "codigo")
    pacote = arquivos(os.path.join(kit, "instalador", "painel"))
    return (arquivos(os.path.join(codigo, "painel")) == pacote
            and json.loads(ler(os.path.join(codigo, "versao.json")))
            == {"versao": json.loads(ler(os.path.join(kit, "package.json")))["version"]})


def versao_do_projeto(caminho):
    return json.loads(ler(caminho) or "{}").get("versao")


def redesenha_sem_aviso(m, p):
    arquivo = os.path.join(guarda(p), "README.md")
    antes = os.stat(arquivo).st_ino
    commit(p)
    return (esperar(lambda: os.stat(arquivo).st_ino != antes) and quieto(m) and PAROU not in readme(p)
            and not os.path.exists(os.path.join(guarda(p), "erro.txt")))


# ---------------- o atualizar ----------------

def troca():
    for caminho, roda in (("pelo atualizar", atualizar), ("pelo instalar", instalar)):
        with banca.Maquina(kit=KIT) as m:
            p = com_a_copia_velha(m)
            codigo, saida = roda(p)
            conferir(ATUALIZAR, codigo == 0 and quieto(m) and copia_e_de(p, KIT) and NAO_ATUALIZOU not in saida
                     and versao_do_projeto(os.path.join(p.pasta, "spec", "_fontes", "kit.json")) != "v1.5.0",
                     (caminho, codigo, saida))
            conferir("a frase de que o painel parou some depois de atualizar", PAROU not in readme(p),
                     (caminho, readme(p)[:600]))
            conferir("o próximo commit redesenha sem aviso", redesenha_sem_aviso(m, p), (caminho, readme(p)[:600]))


def no_meio():
    """Um commit com a cópia já trocada e a versão velha ainda no projeto: com a trava tomada e, noutra corrida, já
    solta."""
    for momento in ("PROVA_NA_TRAVA", "PROVA_SOLTA"):
        with banca.Maquina(kit=KIT) as m:
            p = com_a_copia_velha(m)
            anotado = os.path.join(m.raiz, "kit-no-meio")
            # espera o pedido do gancho ficar anotado ou, com a trava solta, o redesenho dele acabar; o [o] impede que
            # a procura ache o próprio sh que a faz
            andando = ("[ ! -s .git/prumo/painel/pedido ]" if momento == "PROVA_NA_TRAVA" else
                       'ps -A -ww -o args= | grep -q "%s/.*prumo/painel/codig[o] git"' % os.path.basename(m.raiz))
            gancho = ('cp spec/_fontes/kit.json "%s"; git commit -q --allow-empty --no-verify -m meio; i=0; '
                      'while %s; do sleep 0.05; i=$((i+1)); [ $i -lt 400 ] || exit 1; done' % (anotado, andando))
            codigo, saida = atualizar(p, kit=MEIO, mais={momento: gancho})
            conferir("a cópia troca antes de o projeto passar de versão",
                     codigo == 0 and versao_do_projeto(anotado) == "v1.5.0",
                     (momento, codigo, saida, versao_do_projeto(anotado)))
            conferir("o gancho no meio do atualizar não deixa frase nem pedido por atender",
                     quieto(m) and PAROU not in readme(p) and not ler(os.path.join(guarda(p), "pedido"))
                     and not os.path.exists(os.path.join(guarda(p), "erro.txt")),
                     (momento, readme(p)[:400], ler(os.path.join(guarda(p), "pedido")),
                      ler(os.path.join(guarda(p), "erro.txt"))))


def _sem_o_lugar(p, saida):
    for achado, nome in ((p.servidor, "<servidor>"), (p.pasta, "<projeto>")):
        saida = saida.replace(achado, nome)
    return saida


def sem_permissao(p):
    os.chmod(guarda(p), 0o500)
    return lambda: os.chmod(guarda(p), 0o755)


def link_plantado(p):
    codigo, fora = os.path.join(guarda(p), "codigo"), os.path.join(p.maquina.raiz, "fora")
    os.rename(codigo, fora)
    os.symlink(fora, codigo)
    return lambda: None


def trava_ocupada(p):
    descritor = os.open(os.path.join(guarda(p), "trava"), os.O_RDWR)
    fcntl.flock(descritor, fcntl.LOCK_EX)
    return lambda: os.close(descritor)


def falhas_ao_trocar():
    casos = (("sem permissão", sem_permissao, "", "sem permissão", {}),
             ("link plantado", link_plantado, "", "há um link no lugar de prumo/painel/codigo", {}),
             ("trava ocupada", trava_ocupada, MEIO, "o painel está sendo desenhado agora", {"PROVA_PRAZO": "0.3"}),
             ("painel que não se importa", lambda p: lambda: None, QUEBRADO, "um erro do próprio painel, ImportError",
              {}))
    for nome, preparar, kit, motivo, env in casos:
        with banca.Maquina(kit=KIT) as m:
            p, sem = com_a_copia_velha(m), m.projeto("sem")
            envelhecer(sem)
            desfazer = preparar(p)
            copia = os.path.join(guarda(p), "codigo")
            antes = arquivos(os.path.realpath(copia))
            try:
                codigo, saida = atualizar(p, kit=kit, mais=env)
                do_outro, sem_painel = atualizar(sem, kit=kit, mais=env)
                pelo_instalar = instalar(p, kit=kit, mais=env)
                depois = arquivos(os.path.realpath(copia))
            finally:
                desfazer()
            linha = "%s%s" % (NAO_ATUALIZOU, motivo)
            comando = "painel.py"
            dito = _sem_o_lugar(p, saida).split("\n")
            conferir("a falha ao trocar a cópia não muda o código de saída nem os arquivos",
                     codigo == do_outro == 0 and p.ler("spec/_fontes/kit.json") == sem.ler("spec/_fontes/kit.json")
                     and p.git("status", "--porcelain") == sem.git("status", "--porcelain"),
                     (nome, codigo, do_outro, saida))
            conferir("a falha ao trocar a cópia sai numa linha no fim, com o que fazer",
                     len(dito) > 2 and dito[:-2] + [""] == _sem_o_lugar(sem, sem_painel).split("\n")
                     and dito[-2].startswith(linha) and "Com isso resolvido, rode: " in dito[-2] and dito[-2].endswith(comando),
                     (nome, saida, sem_painel))
            conferir("a falha também chega à tela do instalar, que segue",
                     pelo_instalar[0] == 0 and pelo_instalar[1].count(linha) == 1, (nome, pelo_instalar))
            conferir("com a falha, a cópia antiga fica inteira", depois == antes, (nome, sorted(set(antes) ^ set(depois))))
            if preparar is trava_ocupada:
                commit(p)
                conferir("com a falha, a cópia antiga avisa que parou no próximo gancho",
                         quieto(m) and PAROU in readme(p) and "@bsdesenv/prumo" in readme(p), readme(p)[:600])


def desligado():
    with banca.Maquina(kit=KIT) as m:
        # nomes do mesmo tamanho: a caixa do remover se alinha por ele
        p, sem = m.projeto("loja"), m.projeto("roda")
        ligar(p)
        codigo, saida = rodar_o_kit(p, "painel.py", "--remover")
        assert codigo == 0, saida
        for nome, roda in (("atualizar", atualizar), ("remover", remover)):
            envelhecer(p)
            envelhecer(sem)
            (a, saida), (b, sem_painel) = roda(p), roda(sem)
            limpa, outra = (re.sub(r"\d{8}-\d{6}", "<hora>", _sem_o_lugar(x, s))
                            for x, s in ((p, saida), (sem, sem_painel)))
            conferir("com o painel desligado, o %s diz o mesmo que num projeto sem ele" % nome,
                     a == b == 0 and limpa == outra.replace("roda-ana", "loja-ana")
                     and "o painel" not in saida.lower(), (saida, sem_painel))
            conferir("com o painel desligado, nada novo aparece na pasta do git",
                     nomes(os.path.join(p.pasta, ".git", "prumo")) == nomes(os.path.join(sem.pasta, ".git", "prumo")),
                     nomes(os.path.join(p.pasta, ".git", "prumo")))


def lugar_do_ambiente():
    with banca.Maquina(kit=KIT) as m:
        p = m.projeto("loja")
        ligar(p)
        codigo_copia = os.path.join(guarda(p), "codigo")
        antes = os.stat(codigo_copia).st_ino
        codigo, saida = instalar(p, "--ambiente", "maquina", "--pelo-atualizar")
        p.rodar("sh", "-c", "sh spec/_fontes/hooks/aviso-painel $$")
        tela = os.path.join(guarda(p), "telas", "ambiente.md")
        conferir("a mudança do lugar do ambiente não pede nada ao painel",
                 codigo == 0 and quieto(m) and "só neste computador" in ler(tela) and os.stat(codigo_copia).st_ino == antes
                 and "painel" not in saida.replace(m.raiz, "").replace("aviso-painel", ""), (codigo, saida, ler(tela)[:600]))


# ---------------- o remover ----------------

def tira():
    with banca.Maquina(kit=KIT) as m:
        p, sem = m.projeto("loja"), m.projeto("sem")
        for x in (p, sem):
            x.git("worktree", "add", "-q", "-b", "outra", x.pasta + "-outra")
            escrever(os.path.join(x.pasta, ".git", "prumo", "mapa"), "T-001\tabc\n")
        outra = p.pasta + "-outra"
        ligar(p)
        ligar(p, pasta=outra)
        p.entregar("T-002")
        assert quieto(m)
        comum, do_outro = os.path.join(p.pasta, ".git"), os.path.join(sem.pasta, ".git")
        mapa = ler(os.path.join(comum, "prumo", "mapa"))

        codigo, saida = remover(p, "--simular")
        conferir("o --simular do remover diz que o painel sai, e não o apaga",
                 codigo == 0 and NO_PLANO in saida and os.path.isdir(os.path.join(guarda(p), "codigo")) and readme(p),
                 saida)
        # TERM=dumb tira o seletor: a confirmação sai em linha
        codigo, saida = m.no_terminal(p.pasta, "/usr/bin/env", "TERM=dumb", sys.executable,
                                      os.path.join(KIT, "remover.py"), "--projeto", p.pasta, resposta="n")
        conferir("o plano que pede a confirmação diz que o painel sai, sem backup dele",
                 codigo == 0 and NO_PLANO in saida and "não vai ao" in saida and readme(p), saida)

        (codigo, saida), (sem_codigo, sem_saida) = remover(p), remover(sem)
        aplicadas = [int(re.search(r"(\d+) mudança\(s\) aplicadas", x).group(1)) for x in (saida, sem_saida)]
        prumo, esperado = nomes(os.path.join(comum, "prumo")), nomes(os.path.join(do_outro, "prumo"))
        das_outras = [nomes(os.path.join(c, "worktrees", n + "-outra"))
                      for c, n in ((comum, "loja-ana"), (do_outro, "sem-ana"))]
        conferir(REMOVER, codigo == sem_codigo == 0 and mapa and aplicadas[0] == aplicadas[1] + 1
                 and NAO_TIROU not in saida
                 and prumo == sorted(esperado + ["fatos"]) and ler(os.path.join(comum, "prumo", "mapa")) == mapa
                 and [x for x in das_outras[0] if x.startswith("prumo")]
                 == [x for x in das_outras[1] if x.startswith("prumo")],
                 (codigo, saida, prumo, esperado, das_outras))
        conferir("o remover diz onde ficou o registro", "em .git/prumo/fatos." in saida and ".git/prumo" not in sem_saida,
                 saida)
        conferir("fora da pasta do git, o remover deixa o mesmo que num projeto sem painel",
                 nomes(p.pasta) == nomes(sem.pasta), sorted(set(nomes(p.pasta)) ^ set(nomes(sem.pasta))))

        na_outra = banca.Projeto(m, outra, "junto", p.servidor)
        ganchos = ("git", "-c", "core.hooksPath=spec/_fontes/hooks")
        saidas = [na_outra.rodar(*ganchos, *args, mais={"SPEC_OK": "teste"})
                  for args in (("commit", "-q", "--allow-empty", "-m", "chore: depois"), ("switch", "-q", "-c", "mais"),
                               ("switch", "-q", "outra"))]
        conferir("na outra pasta de trabalho, commit e troca de branch não mostram nada do painel",
                 all(c == 0 and "painel" not in s.replace(m.raiz, "") for c, s in saidas), saidas)
        recado = json.dumps({"hook_event_name": "Stop", "cwd": outra})
        avisos = [na_outra.rodar("sh", "spec/_fontes/hooks/aviso-painel", "0"),
                  m.rodar(outra, "sh", ".claude/hooks/aviso-painel.sh", entrada=recado,
                          mais={"CLAUDE_PROJECT_DIR": outra}),
                  na_outra.rodar("node", "--input-type=module", "-e", PLUGIN,
                                 os.path.join(outra, ".opencode", "plugins", "aviso-painel.js"), outra)]
        conferir("na outra pasta de trabalho, os avisos do git e dos dois assistentes ficam calados",
                 avisos == [(0, "")] * 3 and quieto(m) and not os.path.exists(guarda(p)), avisos)


def so_o_painel():
    with banca.Maquina(kit=KIT) as m:
        p = banca.montar(m, "sem-prumo")
        escrever(os.path.join(guarda(p), "codigo", "__main__.py"), "")
        codigo, saida = remover(p)
        conferir("quem só tem o painel o tira pelo remover",
                 codigo == 0 and "1 mudança(s) aplicadas" in saida and not os.path.exists(guarda(p)), saida)

        p = m.projeto("cheia")
        ligar(p)
        sub = os.path.join(p.pasta, "sub")
        os.makedirs(sub)
        codigo, saida = rodar_o_kit(p, "remover.py", "--projeto", sub, "--sem-perguntas")
        conferir("o remover de uma subpasta não tira o painel do repositório",
                 codigo == 0 and os.path.isdir(os.path.join(guarda(p), "codigo")), saida)


def falhas_ao_tirar():
    for nome, kit, motivo in (("link plantado", "", "há um link no lugar de prumo"),
                              ("painel que não se importa", QUEBRADO, "um erro do próprio painel, ImportError")):
        with banca.Maquina(kit=KIT) as m:
            p = m.projeto("loja")
            p.git("worktree", "add", "-q", "-b", "outra", p.pasta + "-outra")
            ligar(p)
            fora = os.path.join(m.raiz, "fora")
            escrever(os.path.join(fora, "painel", "alheio"), "x\n")
            if not kit:
                os.symlink(fora, os.path.join(p.pasta, ".git", "worktrees", "loja-ana-outra", "prumo"))
                os.symlink(fora, os.path.join(guarda(p), "telas", "fora"))
            codigo, saida = remover(p, kit=kit)
            linha = [x.strip() for x in saida.split("\n") if NAO_TIROU in x]
            conferir("a falha do painel não derruba a remoção, e sai numa linha com o que fazer",
                     codigo == 0 and not os.path.exists(os.path.join(p.pasta, ".claude")) and len(linha) == 1
                     and linha[0].startswith(NAO_TIROU + motivo) and linha[0].endswith("painel.py --remover"),
                     (nome, codigo, saida))
            conferir("o remover não apaga o painel através de link", arquivos(fora) == {"painel/alheio": b"x\n"},
                     (nome, arquivos(fora)))


# ---------------- a dica do instalar ----------------

def dicas(saida):
    """Quantas vezes o título e o comando, cada um numa linha só dele, saíram na tela."""
    linhas = [re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]|[│]", "", x).strip() for x in saida.split("\n")]
    return linhas.count(TITULO), linhas.count("python3 %s" % os.path.join(KIT, "painel.py"))


def dica():
    escolhas = ("--runtimes", "claude,opencode", "--ambiente", "junto", "--trava", "sim")
    with banca.Maquina(kit=KIT) as m:
        p = m.projeto("loja", kit=False)
        codigo, saida = instalar(p, *escolhas)
        conferir("o instalar em pipe diz uma vez como ver o painel", codigo == 0 and dicas(saida) == (1, 1), saida)
        codigo, saida = instalar(p)
        conferir("o reinstalar diz uma vez como ver o painel", codigo == 0 and dicas(saida) == (1, 1), saida)
        for nome, roda in (("o atualizar", lambda: atualizar(p)), ("o --simular", lambda: instalar(p, "--simular")),
                           ("o instalar chamado pelo atualizar", lambda: instalar(p, "--pelo-atualizar"))):
            codigo, saida = roda()
            conferir("%s não traz a dica do painel" % nome, codigo == 0 and dicas(saida) == (0, 0), saida)
        ligar(p)
        codigo, saida = instalar(p)
        conferir("quem já ligou o painel não lê a dica", codigo == 0 and dicas(saida) == (0, 0), saida)

        p = m.projeto("tela", kit=False)
        codigo, saida = m.no_terminal(p.pasta, sys.executable, os.path.join(KIT, "instalar.py"), "--projeto", p.pasta,
                                      "--sem-perguntas", *escolhas, prazo=90)
        conferir("o instalar no terminal diz uma vez como ver o painel", codigo == 0 and dicas(saida) == (1, 1), saida)

        sub = os.path.join(m.projeto("varios", kit=False).pasta, "sub")
        os.makedirs(sub)
        codigo, saida = m.rodar(sub, sys.executable, os.path.join(KIT, "instalar.py"), "--sem-perguntas", *escolhas)
        conferir("na subpasta de um repositório, que o painel não mostra, a dica não sai",
                 codigo == 0 and "Instalado" in saida and dicas(saida) == (0, 0), saida)

        p = m.projeto("solta", git=False)
        codigo, saida = instalar(p, "--runtimes", "claude")
        conferir("sem git, o instalar também diz como ver o painel", codigo == 0 and dicas(saida) == (1, 1), saida)


def nos_fins_com_pergunta():
    """Cada fim do terminal com perguntas, e o da instalação da equipe, chamados como o instalar os chama."""
    with banca.Maquina(kit=KIT) as m:
        p = m.projeto("loja")
        antes = dict(os.environ)
        os.environ.update(HOME=m.env["HOME"], GIT_CONFIG_GLOBAL=m.env["GIT_CONFIG_GLOBAL"])
        sys.path.insert(0, KIT)
        try:
            from instalador import destinos
            from instalador.tela import abrir, equipe
            junto = destinos.ATALHOS["junto"]
            falta = [{"categoria": "agente", "onde": "spec/produto.md", "texto": "escreva spec/produto.md"}]
            escolha = []
            abrir.terminal.disponivel = lambda: True
            abrir.terminal.selecionar = lambda *_a, **_k: escolha[0]
            abrir._conferir_versoes = lambda _: (["claude"], [])
            abrir._abrir = lambda *_: (0, False)

            def fim(pendencias, no_editor=False, resposta="", feito=None):
                escolha[:] = [resposta]
                abrir.assistentes.no_editor = lambda: no_editor
                tela = io.StringIO()
                with contextlib.redirect_stdout(tela):
                    abrir.encerrar(feito or {"feito": [], "pulado": [], "atualizar": None}, pendencias, KIT, ["claude"],
                                   1.0, junto, None, p.pasta, lambda: ([], junto, None))
                return tela.getvalue()

            for nome, tela in (("sem nada para o assistente", fim([])), ("no editor", fim(falta, no_editor=True)),
                               ("abrindo depois", fim(falta, resposta=abrir.DEPOIS)),
                               ("abrindo o assistente", fim(falta, resposta="claude"))):
                conferir("o fim com pergunta diz uma vez como ver o painel", dicas(tela) == (1, 1), (nome, tela))
            tela = fim([], feito={"feito": [], "pulado": [], "atualizar": {"painel": NAO_ATUALIZOU + "x"}})
            conferir("com a falha do painel, o fim a diz no lugar da dica",
                     tela.count(NAO_ATUALIZOU) == 1 and dicas(tela) == (0, 0), tela)
            tela = io.StringIO()
            with contextlib.redirect_stdout(tela):
                equipe._fechar(KIT, p.pasta, ["claude"], lambda: ([], junto, None))
            conferir("a instalação da equipe diz uma vez como ver o painel", dicas(tela.getvalue()) == (1, 1),
                     tela.getvalue())
        finally:
            sys.path.remove(KIT)
            os.environ.clear()
            os.environ.update(antes)


CASOS = (troca, no_meio, falhas_ao_trocar, desligado, lugar_do_ambiente, tira, so_o_painel, falhas_ao_tirar, dica,
         nos_fins_com_pergunta)


def main():
    global KIT, VELHA, MEIO, QUEBRADO
    with tempfile.TemporaryDirectory(prefix="kit-") as caixa:
        caixa = os.path.realpath(caixa)
        KIT = clonar_o_kit(caixa)
        VELHA, MEIO, QUEBRADO = variantes(caixa)
        for caso in [c for c in CASOS if c.__name__ in sys.argv[1:]] or CASOS:
            try:
                caso()
            except Exception:
                conferir("o caso %s rodou até o fim" % caso.__name__, False, traceback.format_exc())
    print("painel-instalacao: %d conferências, %d falha(s)" % (TOTAL, len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
