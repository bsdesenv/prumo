#!/usr/bin/env python3
"""O atalho ./prumo pelo instalador: quem o põe, atualiza e tira, e o nome que já é da pessoa.

Dois kits: o desta árvore, na forma de pacote (a kit_do_npm de manutencao/gerar-demonstracoes.py, que aceita mudança
por commitar), e o da 1.12.0, pelo git archive da tag, num repositório de um commit. Instalar, atualizar, remover e o
ambiente à parte rodam como processo, com HOME e configuração global do git só desta prova, e o servidor do ambiente
é um repositório local. No histórico do pacote entra o blob de uma "versão anterior" do atalho, para a troca no receber.

Uso: python3 tests/atalho.test.py
"""
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.dont_write_bytecode = True
ORIGEM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ORIGEM)
from instalador import atalho as ATALHO_MOD  # noqa: E402

ANTES = "v1.12.0"
CONFIG = ("[user]\n name = prova\n email = prova@exemplo.test\n[init]\n defaultBranch = main\n"
          "[protocol \"file\"]\n allow = always\n")
LINHAS = ["/prumo", "!/prumo/"]
FRENTES = os.path.join("spec", "_fontes", "frentes", "dono.sh")
FALHAS = []
TOTAL = [0]


def conferir(nome, ok, saida=""):
    TOTAL[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome, flush=True)
    if not ok:
        FALHAS.append(nome)
        print("".join("         " + l + "\n" for l in saida.splitlines()[-20:]), end="")


def corrido(texto):
    return " ".join(texto.split())


def ler(caminho):
    if not os.path.isfile(caminho):
        return None
    with open(caminho, encoding="utf-8", newline="") as f:
        return f.read()


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def blob(texto):
    dados = texto.encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


class Mesa:
    """Um HOME, uma configuração global do git e os projetos de um caso."""

    def __init__(self, tmp, nome):
        self.raiz = os.path.join(tmp, nome)
        casa = os.path.join(self.raiz, "casa")
        os.makedirs(casa)
        config = os.path.join(casa, "gitconfig")
        escrever(config, CONFIG)
        self.env = {"PATH": os.environ["PATH"], "HOME": casa, "GIT_CONFIG_GLOBAL": config, "GIT_CONFIG_NOSYSTEM": "1",
                    "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
        self.saidas = []

    def rodar(self, cmd, cwd, **mais):
        r = subprocess.run(cmd, cwd=cwd, env=dict(self.env, **mais), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=240)
        self.saidas.append("$ %s\n%s" % (" ".join(cmd[1:]), r.stdout))
        return r.returncode, r.stdout

    def projeto(self, nome="proj", antes=None):
        """Um repositório de código com um commit; antes(pasta) põe o que a pessoa já tinha."""
        proj = os.path.join(self.raiz, nome)
        escrever(os.path.join(proj, "app.py"), "x = 1\n")
        if antes:
            antes(proj)
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "inicio"]):
            self.rodar(["git", *args], proj)
        return proj

    def py(self, kit, script, proj, *args, **mais):
        return self.rodar([sys.executable, os.path.join(kit, script), *args], proj, **mais)

    def instalar(self, kit, proj, *args):
        return self.py(kit, "instalar.py", proj, "--sem-perguntas", "--runtimes", "claude", *args)

    def atualizar(self, kit, proj, *args):
        return self.py(kit, "atualizar.py", proj, "--aplicar", *args)

    def remover(self, kit, proj):
        return self.py(kit, "remover.py", proj, "--sem-perguntas")

    def ambiente(self, kit, proj, *args, **mais):
        return self.py(kit, "ambiente.py", proj, *args, **mais)

    def git(self, proj, *args):
        return self.rodar(["git", *args], proj)[1].strip()

    def status(self, proj):
        """Os caminhos que o git do código mostra como novos ou mudados."""
        return [l[3:] for l in self.rodar(["git", "status", "--porcelain", "--untracked-files=all"], proj)[1].splitlines()]

    def fim(self):
        return "".join(self.saidas[-3:])


def exclude(proj):
    return (ler(os.path.join(proj, ".git", "info", "exclude")) or "").splitlines()


def linhas_do_atalho(proj):
    return [l for l in exclude(proj) if l in LINHAS]


def do_kit(proj, kit):
    """A raiz tem o atalho deste kit, como arquivo comum e executável."""
    alvo = os.path.join(proj, "prumo")
    return (os.path.isfile(alvo) and not os.path.islink(alvo) and os.access(alvo, os.X_OK)
            and ler(alvo) == ler(os.path.join(kit, "pecas", "scripts", "prumo")))


def foto(proj):
    """Conteúdo e hora de cada arquivo do projeto e do info/exclude: o que não se escreve não muda."""
    saida = {}
    for pasta, subs, arquivos in os.walk(proj):
        subs[:] = [s for s in subs if s != ".git"]
        for a in arquivos:
            saida[os.path.relpath(os.path.join(pasta, a), proj)] = os.path.join(pasta, a)
    saida["exclude"] = os.path.join(proj, ".git", "info", "exclude")
    return {k: (os.lstat(c).st_mtime_ns, ler(c)) for k, c in saida.items()}


def montar_os_kits(tmp):
    """(o kit desta árvore como pacote, o kit da 1.12.0, o texto de uma versão anterior do atalho)."""
    spec = importlib.util.spec_from_file_location("demos", os.path.join(ORIGEM, "manutencao", "gerar-demonstracoes.py"))
    demos = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demos)
    novo = demos.kit_do_npm(os.path.join(tmp, "kit-novo"))
    velho_atalho = ler(os.path.join(novo, "pecas", "scripts", "prumo")) + "# versão anterior\n"
    hist = os.path.join(novo, "historico", "pecas.json")
    dados = json.loads(ler(hist))
    dados["pecas"]["pecas/scripts/prumo"]["historico"].append(blob(velho_atalho))
    escrever(hist, json.dumps(dados))

    antes = os.path.join(tmp, "kit-antes")
    r = subprocess.run(["git", "-C", ORIGEM, "archive", "--format=tar", ANTES], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
        tar.extractall(antes)
    mesa = Mesa(tmp, "kit-antes-git")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", ANTES], ["tag", ANTES]):
        codigo, saida = mesa.rodar(["git", *args], antes)
        assert codigo == 0, saida
    return novo, antes, velho_atalho


# -------------------------------------------------------------------------------------------------
# O nome que já é da pessoa
# -------------------------------------------------------------------------------------------------

def arquivo_dela(proj):
    escrever(os.path.join(proj, "prumo"), "#!/bin/sh\necho meu\n")


def pasta_dela(proj):
    escrever(os.path.join(proj, "prumo", "modulo.py"), "y = 2\n")


def link_dela(proj):
    os.symlink("app.py", os.path.join(proj, "prumo"))


def retrato(proj):
    """O que a pessoa tem sob o nome prumo: o tipo e o conteúdo."""
    alvo = os.path.join(proj, "prumo")
    if os.path.islink(alvo):
        return "link", os.readlink(alvo)
    if os.path.isdir(alvo):
        return "pasta", sorted((a, ler(os.path.join(alvo, a))) for a in os.listdir(alvo))
    return "arquivo", ler(alvo)


def nome_ocupado(tmp, novo):
    for nome, antes in (("arquivo", arquivo_dela), ("pasta", pasta_dela), ("link", link_dela)):
        mesa = Mesa(tmp, "ocupado-" + nome)
        proj = mesa.projeto(antes=antes)
        if nome == "arquivo":  # uma linha que a pessoa mesma escreveu no exclude
            with open(os.path.join(proj, ".git", "info", "exclude"), "a", encoding="utf-8") as f:
                f.write("/prumo\n")
        dela, linhas_dela = retrato(proj), linhas_do_atalho(proj)
        passos = []
        for rotulo, passo in (("instalar", lambda: mesa.instalar(novo, proj, "--ambiente", "aparte")),
                              ("atualizar", lambda: mesa.atualizar(novo, proj)),
                              ("remover", lambda: mesa.remover(novo, proj))):
            codigo, saida = passo()
            passos.append((rotulo, codigo, saida, retrato(proj), linhas_do_atalho(proj)))
        conferir(f"o que já se chama prumo na raiz não é tocado ({nome})",
                 all(c == 0 and r == dela and l == linhas_dela for _, c, _, r, l in passos),
                 "\n".join(f"{p}: {c} {r} {l}\n{s}" for p, c, s, r, l in passos))
        instalou, atualizou, removeu = (corrido(p[2]) for p in passos)
        linha = corrido(ATALHO_MOD.OCUPADO)
        conferir(f"a tela diz que o atalho não foi criado ({nome})",
                 linha in instalou and linha in atualizou and "Os comandos do prumo aqui: npx @bsdesenv/prumo@" in instalou
                 and "./prumo --help" not in instalou and "prumo: editado por você" not in removeu,
                 "\n".join(p[2] for p in passos))

    mesa = Mesa(tmp, "ocupado-sem-leitura")
    proj = mesa.projeto()
    arquivo_dela(proj)
    alvo = os.path.join(proj, "prumo")
    os.chmod(alvo, 0)
    passos = [mesa.instalar(novo, proj, "--ambiente", "aparte"), mesa.atualizar(novo, proj), mesa.remover(novo, proj)]
    modo = os.stat(alvo).st_mode & 0o777
    os.chmod(alvo, 0o600)
    conferir("o arquivo prumo que não se deixa ler é da pessoa, e nenhum comando cai por causa dele",
             [c for c, _ in passos] == [0, 0, 0] and modo == 0 and ler(alvo) == "#!/bin/sh\necho meu\n",
             "\n".join(s for _, s in passos))

    mesa = Mesa(tmp, "ocupado-novo")
    proj = mesa.projeto(antes=pasta_dela)
    mesa.instalar(novo, proj, "--ambiente", "aparte")
    escrever(os.path.join(proj, "prumo", "novo.py"), "z = 3\n")
    conferir("arquivo novo na pasta prumo da pessoa segue à vista do git (a pasta já existia)",
             "prumo/novo.py" in mesa.status(proj), str(mesa.status(proj)) + mesa.fim())

    proj = mesa.projeto("depois")
    codigo, saida = mesa.instalar(novo, proj, "--ambiente", "aparte")
    conferir("a tela do fim da instalação ensina o ./prumo",
             "Os comandos do prumo aqui: ./prumo --help" in saida and ATALHO_MOD.OCUPADO not in saida, saida)
    os.remove(os.path.join(proj, "prumo"))
    escrever(os.path.join(proj, "prumo", "novo.py"), "z = 3\n")
    conferir("arquivo novo na pasta prumo da pessoa segue à vista do git (a pasta veio depois do atalho)",
             "prumo/novo.py" in mesa.status(proj), str(exclude(proj)))
    mesa.atualizar(novo, proj)
    conferir("com o nome que passou a ser da pessoa, o atualizar tira as linhas do atalho",
             linhas_do_atalho(proj) == [] and "prumo/novo.py" in mesa.status(proj), str(exclude(proj)) + mesa.fim())


# -------------------------------------------------------------------------------------------------
# Instalar, atualizar, o exclude e o remover
# -------------------------------------------------------------------------------------------------

def instalar_e_remover(tmp, novo):
    mesa = Mesa(tmp, "instalar")
    proj = mesa.projeto()
    codigo, saida = mesa.instalar(novo, proj, "--ambiente", "aparte")
    conferir("quem instala, atualiza, clona ou recebe ganha o atalho (instalar)", codigo == 0 and do_kit(proj, novo),
             saida)
    conferir("o git do código não mostra o atalho",
             linhas_do_atalho(proj) == LINHAS and "prumo" not in mesa.status(proj), str(exclude(proj)))
    antes = foto(proj)
    codigo, saida = mesa.atualizar(novo, proj)
    conferir("o atualizar em dia não escreve o atalho nem o exclude",
             codigo == 0 and {k: v for k, v in foto(proj).items() if k in ("prumo", "exclude")}
             == {k: v for k, v in antes.items() if k in ("prumo", "exclude")}, saida)

    codigo, saida = mesa.instalar(novo, proj, "--ambiente", "junto")
    conferir("com a spec no commit do projeto, o atalho vai junto: sem linha no exclude e à vista do git",
             codigo == 0 and linhas_do_atalho(proj) == [] and "prumo" in mesa.status(proj),
             str(exclude(proj)) + saida)
    mesa.instalar(novo, proj, "--ambiente", "maquina")
    conferir("de volta só a esta máquina, as linhas voltam, e o git do código não mostra o atalho (maquina)",
             linhas_do_atalho(proj) == LINHAS and "prumo" not in mesa.status(proj), str(exclude(proj)) + mesa.fim())

    codigo, saida = mesa.remover(novo, proj)
    conferir("o remover tira o atalho e as linhas do exclude",
             codigo == 0 and not os.path.lexists(os.path.join(proj, "prumo")) and linhas_do_atalho(proj) == [],
             str(exclude(proj)) + saida)

    proj = mesa.projeto("editado")
    mesa.instalar(novo, proj, "--ambiente", "aparte")
    meu = ler(os.path.join(proj, "prumo")) + "# minha linha\n"
    escrever(os.path.join(proj, "prumo"), meu)
    codigo, saida = mesa.remover(novo, proj)
    conferir("o atalho editado fica, e a tela diz",
             codigo == 0 and ler(os.path.join(proj, "prumo")) == meu and "prumo: editado por você" in saida, saida)


def da_1_12(tmp, novo, antes):
    mesa = Mesa(tmp, "de-antes")
    proj = mesa.projeto("sem-destino")
    codigo, saida = mesa.instalar(antes, proj, "--ignorar", "maquina", "--versionar", "nenhum")
    registro = json.loads(ler(os.path.join(proj, "spec", "_fontes", "kit.json")) or "{}").get("git", {})
    conferir("preparo: a instalação antiga não grava o destino e não tem o atalho",
             codigo == 0 and "destinos" not in registro and not os.path.lexists(os.path.join(proj, "prumo")),
             str(registro) + saida)
    codigo, saida = mesa.atualizar(novo, proj)
    conferir("a instalação antiga sem o destino gravado ganha o atalho fora do git do código",
             do_kit(proj, novo) and linhas_do_atalho(proj) == LINHAS and "prumo" not in mesa.status(proj),
             str(exclude(proj)) + saida)

    proj = mesa.projeto("frentes-editada")
    codigo, saida = mesa.instalar(antes, proj, "--ambiente", "aparte")
    meu = (ler(os.path.join(proj, FRENTES)) or "") + "# minha linha\n"
    escrever(os.path.join(proj, FRENTES), meu)
    codigo_at, saida_at = mesa.atualizar(novo, proj)
    conferir("quem editou um arquivo das frentes ganha o atalho assim mesmo",
             codigo == 0 and codigo_at == 1 and do_kit(proj, novo) and ler(os.path.join(proj, FRENTES)) == meu
             and "prumo" not in mesa.status(proj), saida + saida_at)
    conferir("quem instala, atualiza, clona ou recebe ganha o atalho (atualizar da 1.12.0)", do_kit(proj, novo),
             saida_at)


# -------------------------------------------------------------------------------------------------
# O ambiente à parte
# -------------------------------------------------------------------------------------------------

def ligar_servidor(mesa, kit, proj):
    """O remoto do ambiente num repositório local, já confirmado (a pergunta pede terminal)."""
    srv = os.path.join(mesa.raiz, "srv.git")
    mesa.rodar(["git", "init", "-q", "--bare", srv], mesa.raiz)
    gitdir = mesa.git(proj, "config", "--local", "prumo.ambiente")
    mesa.git(proj, "--git-dir", gitdir, "--work-tree", proj, "remote", "add", "ambiente", srv)
    escrever(os.path.join(gitdir, "prumo", "remoto-confirmado"), "local\n")
    for passo in ("salvar", "enviar"):
        codigo, saida = mesa.ambiente(kit, proj, passo)
        assert codigo == 0, saida
    return srv


def clone_do_codigo(mesa, origem, nome):
    proj = os.path.join(mesa.raiz, nome)
    mesa.rodar(["git", "clone", "-q", origem, proj], mesa.raiz)
    return proj


def ambiente_a_parte(tmp, novo, antes, velho_atalho):
    mesa = Mesa(tmp, "equipe")
    ana = mesa.projeto("ana")
    codigo, saida = mesa.instalar(antes, ana, "--ambiente", "aparte")
    conferir("preparo: a Ana instala na 1.12.0", codigo == 0, saida)
    srv = ligar_servidor(mesa, antes, ana)

    beto = clone_do_codigo(mesa, ana, "beto")
    codigo, saida = mesa.ambiente(antes, beto, "clonar", srv)
    conferir("preparo: o Beto clona na 1.12.0, sem atalho",
             codigo == 0 and not os.path.lexists(os.path.join(beto, "prumo")), saida)

    caio = clone_do_codigo(mesa, ana, "caio")
    codigo, saida = mesa.ambiente(novo, caio, "clonar", srv)
    conferir("quem instala, atualiza, clona ou recebe ganha o atalho (clonar)",
             codigo == 0 and do_kit(caio, novo) and linhas_do_atalho(caio) == LINHAS and "prumo" not in mesa.status(caio),
             str(exclude(caio)) + saida)

    codigo, saida = mesa.ambiente(novo, beto, "receber")
    conferir("quem instala, atualiza, clona ou recebe ganha o atalho (quem só recebe)",
             codigo == 0 and "nada a receber" in saida and do_kit(beto, novo) and linhas_do_atalho(beto) == LINHAS
             and "prumo" not in mesa.status(beto), str(exclude(beto)) + saida)
    parada = foto(beto)
    codigo, saida = mesa.ambiente(novo, beto, "receber")
    agora = foto(beto)
    conferir("o segundo receber, sem nada novo, não escreve nada",
             codigo == 0 and agora == parada,
             saida + str(sorted(k for k in set(parada) | set(agora) if parada.get(k) != agora.get(k))))

    alvo = os.path.join(beto, "prumo")
    escrever(alvo, velho_atalho)
    codigo, saida = mesa.ambiente(novo, beto, "receber")
    conferir("o receber troca a cópia de uma versão anterior do atalho", codigo == 0 and do_kit(beto, novo), saida)
    meu = ler(alvo) + "# minha linha\n"
    escrever(alvo, meu)
    codigo, saida = mesa.ambiente(novo, beto, "receber")
    conferir("o receber deixa o atalho que a pessoa editou", codigo == 0 and ler(alvo) == meu, saida)
    os.remove(alvo)
    codigo, saida = mesa.ambiente(novo, beto, "receber", "--so-busca")
    conferir("o receber --so-busca não mexe no projeto", codigo == 0 and not os.path.lexists(alvo), saida)

    dani = clone_do_codigo(mesa, ana, "dani")
    mesa.ambiente(antes, dani, "clonar", srv)
    passos = [mesa.atualizar(novo, ana)]
    conferir("quem instala, atualiza, clona ou recebe ganha o atalho (atualizar no ambiente à parte)",
             do_kit(ana, novo) and linhas_do_atalho(ana) == LINHAS and "prumo" not in mesa.status(ana), passos[0][1])
    passos += [mesa.ambiente(novo, ana, "salvar"), mesa.ambiente(novo, ana, "enviar"),
               mesa.ambiente(antes, dani, "receber")]
    escrever(os.path.join(dani, "spec", "estado.md"), "# Estado\n\ndo dani\n")
    passos += [mesa.ambiente(antes, dani, "salvar"), mesa.ambiente(antes, dani, "enviar"),
               mesa.ambiente(novo, ana, "receber")]
    conferir("o dev na 1.12.0 recebe e envia",
             all(c == 0 for c, _ in passos[1:]) and "do dani" in (ler(os.path.join(ana, "spec", "estado.md")) or "")
             and not os.path.lexists(os.path.join(dani, "prumo")), "".join(s for _, s in passos))

    eva = clone_do_codigo(mesa, ana, "eva")
    pasta_dela(eva)
    codigo, saida = mesa.ambiente(novo, eva, "clonar", srv)
    conferir("o clonar com o nome ocupado não toca no que é da pessoa nem no exclude",
             codigo == 0 and retrato(eva) == ("pasta", [("modulo.py", "y = 2\n")]) and linhas_do_atalho(eva) == []
             and "prumo/modulo.py" in mesa.status(eva), saida)

    fran = clone_do_codigo(mesa, ana, "fran")
    escrever(os.path.join(fran, "spec", "_fontes", "kit.json"), "{}\n")
    codigo, saida = mesa.ambiente(novo, fran, "clonar", srv, PRUMO_ATALHO="1")
    conferir("a recusa do clonar manda instalar pelo npx",
             codigo == 1 and "`./prumo remover`" in saida and "depois `npx @bsdesenv/prumo@" in saida
             and "./prumo instalar" not in saida, saida)


def main():
    tmp = os.path.realpath(tempfile.mkdtemp(prefix="atalho-"))
    try:
        novo, antes, velho_atalho = montar_os_kits(tmp)
        nome_ocupado(tmp, novo)
        instalar_e_remover(tmp, novo)
        da_1_12(tmp, novo, antes)
        ambiente_a_parte(tmp, novo, antes, velho_atalho)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{TOTAL[0] - len(FALHAS)}/{TOTAL[0]} checagens ok")
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
