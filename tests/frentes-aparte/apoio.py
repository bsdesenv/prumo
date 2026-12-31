"""O que os testes das frentes no ambiente à parte dividem: a cena em que Ana e Beto (e, pedindo, Sandro) repartem um
plano, com o código num servidor local e o plano num repositório à parte, noutro. Sem rede.

Cada pessoa tem casa, git e TMPDIR próprios e um npx de mentira no PATH, que chama o ambiente.py do kit: o real nunca
roda. O kit usado é uma cópia commitada do daqui: o instalar recusa kit com mudança sem commit, e quem muda uma peça
das frentes prova antes de commitar.

A cena se monta uma vez por arquivo de teste: guardar() tira a cópia dela, e restaurar() a devolve ao mesmo lugar.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys

TESTES = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
KIT = os.path.dirname(TESTES)


def _modulo(nome, arquivo):
    spec = importlib.util.spec_from_file_location(nome, os.path.join(TESTES, arquivo))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


D = _modulo("dois_devs", "ambiente-dois-devs.test.py")
I = _modulo("aparte_inteiro", "ambiente-aparte-inteiro.test.py")
provar = D.provar

P = "241224-pedido"
PLANO = "docs/plans/%s.md" % P
PASTA = "docs/plans/%s" % P
MAPA = "docs/plans/mapa-tarefas.tsv"
FR = "spec/_fontes/frentes.sh"
ARQUIVOS = ("src/types/pedido.ts", "src/pedidos/criar.ts", "src/comum.ts", "src/relatorio/relatorio.ts",
            "CHANGELOG.md")

NPX = """#!/bin/sh
# npx de mentira: só o `ambiente` do prumo, pelo kit. PROVA_ANTES_DE_ENVIAR roda antes de um `enviar`. A versão
# pedida vale: antes da 1.9.0, o `enviar --so` responde com o uso, como a 1.8.1; antes da 1.9.1, o `salvar --apagar`.
echo "$*" >> "%(log)s"
[ "$1" != --yes ] || shift
case $1 in @bsdesenv/prumo) v= ;; @bsdesenv/prumo@*) v=${1#@bsdesenv/prumo@} ;; *) echo "npx de mentira: $*" >&2; exit 97 ;; esac
shift
[ "$1" = ambiente ] || exit 97
shift
case "$1 $2" in "enviar --so") min=1.9.0 ;; "salvar --apagar") min=1.9.1 ;; *) min= ;; esac
if [ -n "$v" ] && [ -n "$min" ] && [ "$v" != "$min" ] &&
  [ "$(printf '%%s\n' "$v" "$min" | sort -t . -k 1,1n -k 2,2n -k 3,3n | sed -n 1p)" = "$v" ]; then
  echo "uso: npx @bsdesenv/prumo ambiente iniciar | clonar <url> | estado | salvar | enviar [--aceitar] | receber | remoto <url>" >&2
  exit 2
fi
[ "$1" != enviar ] || [ -z "${PROVA_ANTES_DE_ENVIAR:-}" ] || sh -c "$PROVA_ANTES_DE_ENVIAR"
exec "%(python)s" "%(kit)s/ambiente.py" "$@"
"""


def conferir(nome, ok, saida=""):
    D.conferir(nome, ok, str(saida))


def exigir(resultado, passo):
    """O passo de preparo que não saiu 0 para o teste: o que viria depois não provaria nada."""
    if resultado[0]:
        raise RuntimeError("preparo falhou em %s (saída %s): %s" % (passo, resultado[0], resultado[1:]))


def gravar(raiz, rel, texto, modo="w"):
    alvo = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, modo, encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def git_no(dir_git, *args):
    """O git direto num repositório bare, sem a configuração de ninguém."""
    env = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(["git", "--git-dir", dir_git, *args], env=env, capture_output=True, text=True,
                          check=True).stdout.strip()


def plano():
    """O plano de duas frentes do cenário das frentes, com a fundação concluída e a orientação de cada uma."""
    fonte = ler(os.path.join(TESTES, "frentes-cenario.test.sh"))
    corpo = fonte[fonte.index("plano_p() {"):]
    corpo = corpo[:corpo.index("\n}\n") + 3]
    texto = subprocess.run(["sh", "-c", corpo + "\nplano_p -"], capture_output=True, text=True, check=True).stdout
    texto = texto.replace("### T-001 — Contrato [pendente]", "### T-001 — Contrato [concluida]")
    orientacao = "".join("### Frente %d\nobjetivo: a frente %d.\nda fundação: o contrato do pedido.\ncuidado: -\n\n" % (n, n)
                         for n in (1, 2))
    return texto.replace("## Comunicados", "## Orientação por frente\n\n" + orientacao + "## Comunicados")


def plano_de_tres():
    """O mesmo plano com três frentes. A 1 ganha uma segunda tarefa: quem sai no meio dela deixa uma feita e outra
    aberta."""
    mais = "".join("""
### T-%03d — %s [pendente]
- refs: AC-%03d
- depende: T-001
- escreve: %s
- possui: -
- le: ContratoPedido
- contexto: -
- prova: %s existe
- verifica: npm test -- t-%03d
- executor: mecanico
- frente: %d
""" % (t, nome, ac, arquivo, nome.lower(), t, frente)
                   for t, nome, ac, arquivo, frente in ((4, "Listar", 2, "src/pedidos/listar.ts", 1),
                                                        (5, "Saldo", 3, "src/estoque/saldo.ts", 3)))
    texto = plano().replace("devs: 2", "devs: 3").replace("- frente: 2\n```", "- frente: 2\n" + mais + "```")
    orientacao = "### Frente 3\nobjetivo: a frente 3.\nda fundação: o contrato do pedido.\ncuidado: -\n\n"
    texto = texto.replace("## Comunicados", orientacao + "## Comunicados")
    return texto.replace("\n## Execução", "### Frente 3\n\n## Execução") + "\n### Frente 3\n"


def de_um_dev(plano):
    """O mesmo plano com um dev só: sem `frente:` nas tarefas e com `devs: 1` no cabeçalho."""
    return re.sub(r"(?m)^- frente: \d\n", "", plano.replace("devs: 2", "devs: 1"))


def _copiar_kit(destino):
    """O kit daqui como está no disco, num repositório próprio com um commit só."""
    shutil.copytree(KIT, destino, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", ".claude", ".safety-net-*", "__pycache__", "plans",
                                                  "node_modules"))
    env = {"PATH": os.environ["PATH"], "HOME": destino, "GIT_CONFIG_GLOBAL": os.devnull}
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=kit", "-c", "user.email=kit@exemplo.test", "commit", "-qm", "kit"]):
        subprocess.run(["git", "-C", destino, *args], env=env, check=True)
    return destino


class Copia:
    """A cópia de uma pasta montada, e a volta dela ao mesmo lugar: os caminhos ficam gravados nos repositórios."""

    def __init__(self, pasta):
        self.pasta, self.molde = pasta, pasta + ".molde"
        shutil.copytree(pasta, self.molde, symlinks=True)

    def restaurar(self):
        shutil.rmtree(self.pasta)
        shutil.copytree(self.molde, self.pasta, symlinks=True)


class Pessoa:
    def __init__(self, cena, nome, onde=None):
        """onde: a pasta dela na cena, quando a mesma pessoa tem uma segunda cópia do projeto."""
        self.nome, self.base, self.kit = nome, os.path.join(cena.raiz, onde or nome), cena.kit
        os.makedirs(os.path.join(self.base, "tmp"))
        self.env = {k: v for k, v in I.montar_maquina(self.base).items() if not k.startswith("PRUMO_")}
        self.env["TMPDIR"] = os.path.join(self.base, "tmp")
        self.raiz, self.log = os.path.join(self.base, "app"), os.path.join(self.base, "npx.log")
        gravar(self.base, "gitconfig", "[user]\n\tname = %s\n\temail = %s@exemplo.test\n[init]\n\tdefaultBranch = desenv\n"
               % (nome, nome.lower()))
        gravar(self.base, "bin/npx", NPX % {"log": self.log, "python": sys.executable, "kit": self.kit})
        os.chmod(os.path.join(self.base, "bin/npx"), 0o755)

    def rodar(self, *args, pasta=None, env=None):
        """(código, saída padrão, erro padrão)."""
        r = subprocess.run(args, cwd=pasta or self.raiz, env=dict(self.env, **(env or {})), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=110)
        return r.returncode, r.stdout, r.stderr

    def git(self, *args):
        return self.rodar("git", *args)[1].strip()

    def amb(self, *args):
        c, o, e = self.rodar(sys.executable, os.path.join(self.kit, "ambiente.py"), *args)
        return c, o + e

    def salvar_e_enviar(self):
        exigir(self.amb("salvar"), "salvar de " + self.nome)
        exigir(self.amb("enviar"), "enviar de " + self.nome)

    def salvar_e_enviar_por_fora(self):
        """O envio que não passa pelo portão dos planos (o `git push` à mão, as peças de antes dele): é por aqui que
        um plano reprovado ainda chega ao servidor."""
        exigir(self.amb("salvar"), "salvar de " + self.nome)
        exigir(self.rodar("git", "--git-dir", self.gd(), "--work-tree", self.raiz, "push", "-q", "ambiente",
                          "HEAD:refs/heads/main"), "push à mão de " + self.nome)

    def frentes(self, *args, env=None):
        return self.rodar("/bin/sh", FR, *args, env=env)

    def assumir(self, n, env=None):
        return self.frentes("assumir", "%s.%s" % (P, n), "--nome", self.nome, env=env)

    def ler(self, rel=PLANO):
        return ler(os.path.join(self.raiz, rel))

    def gd(self):
        return self.git("config", "--local", "--get", "prumo.ambiente")

    def sobreposto(self, *args):
        return self.git("--git-dir", self.gd(), "--work-tree", self.raiz, *args)

    def chamadas(self):
        return ler(self.log).splitlines() if os.path.exists(self.log) else []

    def outra_copia(self, cena, onde):
        """Outra cópia do projeto, na mesma máquina: o código clonado e o ambiente da equipe."""
        outra = Pessoa(cena, self.nome, onde)
        exigir(outra.rodar("git", "clone", "-q", cena.codigo, outra.raiz, pasta=cena.raiz), "clonar o código")
        exigir(outra.amb("clonar", cena.ambiente), "ambiente clonar")
        outra.git("config", "core.hooksPath", "spec/_fontes/hooks")
        return outra

    def envios(self):
        return sum(1 for linha in self.chamadas() if " enviar --so " in linha)

    def sobreposto_commit(self, rel):
        """Salva só `rel` no ambiente: o resto fica por salvar."""
        self.sobreposto("add", "-f", "--", rel)
        return self.rodar("git", "--git-dir", self.gd(), "--work-tree", self.raiz, "commit", "-q", "-m", "só " + rel)

    def limpo(self):
        """O que ficou por salvar na pasta, no ambiente e no código."""
        return (self.sobreposto("status", "--porcelain", "--untracked-files=all", "--", "docs", "spec/convencoes.md"),
                self.git("status", "--porcelain"))


class Cena:
    """Ana com o código no servidor e o ambiente à parte instalado, o plano escrito e enviado sem os textos das
    frentes; Beto com o código e o ambiente clonados. Os dois com a trava do commit ligada. Com `tres`, o plano tem
    três frentes e há o Sandro, como o Beto."""

    def __init__(self, tmp, tres=False):
        self.kit = _copiar_kit(os.path.join(tmp, "kit"))
        self.raiz = os.path.join(tmp, "cena")
        self.codigo, self.ambiente = os.path.join(self.raiz, "codigo.git"), os.path.join(self.raiz, "ambiente.git")
        self.ana, self.beto = Pessoa(self, "Ana"), Pessoa(self, "Beto")
        self.devs, self.texto, self.arquivos = (self.ana, self.beto), plano(), ARQUIVOS
        if tres:
            self.sandro = Pessoa(self, "Sandro")
            self.devs, self.texto = self.devs + (self.sandro,), plano_de_tres()
            self.arquivos = ARQUIVOS + ("src/pedidos/listar.ts", "src/estoque/saldo.ts")
        self._montar()

    def _instalar(self, onde):
        """O código no servidor e na pasta da Ana, o kit instalado nela e o plano escrito. `onde`: o atalho do
        `--ambiente`."""
        ana = self.ana
        exigir(ana.rodar("git", "init", "-q", "--bare", "-b", "desenv", self.codigo, pasta=self.raiz), "criar o código")
        os.makedirs(ana.raiz)
        for rel in self.arquivos:
            gravar(ana.raiz, rel, "// começo\n")
        for a in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "código"), ("remote", "add", "origin", self.codigo),
                  ("push", "-q", "origin", "desenv")):
            exigir(ana.rodar("git", *a), "git " + a[0])
        exigir(ana.rodar(sys.executable, os.path.join(self.kit, "instalar.py"), "--projeto", ana.raiz, "--runtimes",
                         "claude,opencode", "--ambiente", onde, "--sem-perguntas"), "instalar")
        gravar(ana.raiz, "spec/convencoes.md", "# Convenções\n\nintegracao: desenv\n")
        gravar(ana.raiz, PLANO, self.texto)

    def _montar(self):
        ana = self.ana
        exigir(ana.rodar("git", "init", "-q", "--bare", "-b", "main", self.ambiente, pasta=self.raiz), "criar ambiente")
        self._instalar("aparte")
        exigir(I.responder_sim(ana.env, ana.raiz, sys.executable, os.path.join(self.kit, "ambiente.py"), "remoto",
                               self.ambiente), "ambiente remoto")
        ana.salvar_e_enviar()
        for quem in self.devs[1:]:
            exigir(quem.rodar("git", "clone", "-q", self.codigo, quem.raiz, pasta=self.raiz), "clonar o código")
            exigir(quem.amb("clonar", self.ambiente), "ambiente clonar")
        for quem in self.devs:
            quem.git("config", "core.hooksPath", "spec/_fontes/hooks")

    def publicar(self):
        """A Ana gera os textos das frentes, salva e envia."""
        exigir(self.ana.frentes("prompts", PLANO), "prompts (plano à parte não é recusado)")
        self.ana.salvar_e_enviar()

    def guardar(self):
        self.copia = Copia(self.raiz)

    def restaurar(self):
        self.copia.restaurar()

    def no_codigo(self, *args):
        return git_no(self.codigo, *args)

    def no_ambiente(self, *args):
        return git_no(self.ambiente, *args)

    def plano_no_servidor(self):
        return self.no_ambiente("show", "main:" + PLANO)
