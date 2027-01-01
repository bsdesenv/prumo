#!/usr/bin/env python3
"""Quem vem da 1.12.0 ganha o portão dos planos na atualização, sem passo nenhum (AC-3713).

Monta um kit próprio em dois commits, sem depender de tag nem de histórico (o clone pode ser raso): o de antes é
este kit sem o portão (sem o frentes/planos.sh, sem a chamada dele no indice.sh, sem o subcomando na casca e sem o
--situacao no validador), e por cima entra o de agora. Instala o de antes com os ganchos do git ligados e atualiza
pelo `prumo atualizar --aplicar`, a porta npm. Os ganchos que puxam o portão se conferem pelo blob da 1.12.0. HOME e
GIT_CONFIG_GLOBAL são falsos, num tempdir.

Mutações que o deixam vermelho: o frentes/planos.sh fora do kit de agora; o portão sem a conta do erro antigo (D4);
o validador fora do grupo das frentes no maquina.json.
"""
import atexit
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
BASE = os.path.realpath(tempfile.mkdtemp(prefix="atualizar-frentes-"))
atexit.register(shutil.rmtree, BASE, True)
CASA = os.path.join(BASE, "home")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_", "CLAUDE_", "PRUMO_"))}
ENV.update(HOME=CASA, GIT_CONFIG_GLOBAL=os.path.join(BASE, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
           PYTHONDONTWRITEBYTECODE="1", PRUMO_SEM_DETECCAO="1")
KIT = os.path.join(BASE, "kit")
FALHAS = []

# o que o kit de antes não tinha: os arquivos do portão, e o trecho de cada peça que o serve
ARQUIVOS_DO_PORTAO = ("pecas/scripts/frentes/planos.sh", "pecas/scripts/frentes/planos.test.sh")
TRECHOS_DO_PORTAO = (
    ("pecas/scripts/frentes/indice.sh", '  portao_dos_planos HEAD "$arvore" || recusou=1\n', ""),
    ("pecas/scripts/frentes.sh", "  planos) mod=planos.sh ;;\n", ""),
    ("pecas/scripts/verificar-plano.sh", "  --situacao)\n", "  --sem-situacao)\n"),
)
GANCHOS = "spec/_fontes/hooks"
# git rev-parse v1.12.0:pecas/hooks/<nome>. O kit de antes sai deste clone: o blob prova que o gancho é o da 1.12.0.
GANCHOS_DA_1_12 = {"frente-commit": "bd8d4afbcbe93633ca6c085b328f54f86ede21fb",
                   "frente-trailer": "f0cebb766c02f591945ee8790e83942693e39020",
                   "post-merge": "3efa6f82f2ea02dcfbd35df0ae531d2192f09ee8",
                   "spec-acompanha": "29a8847ec3e22a42fe999bd544f3c2eed1c64f28"}
PORTAO_SH = "spec/_fontes/frentes/planos.sh"
PLANO = "docs/plans/pedido.md"
VERIFICADOR = "spec/_fontes/verificar.test.sh"
VALIDADOR = "spec/_fontes/verificar-plano.sh"
RECUSA = "traz erro novo, e plano em execução não sai assim:"
SAIDA_PARA_QUEM_ENTRA = "Conserte o plano, ou volte o status dele para proposto, e repita."

MODELO = """# Feature: Pedido de teste

> status: %(status)s

## Histórias

#### AC-001 — Contrato do pedido

## Grafo de execução

```plano
limite: 2
devs: 1
justificativa: teste do portão
parada: etapa vermelha para a fila
%(erro)s
### T-001 — Contrato [%(t1)s]
- refs: AC-001
- depende: -
- escreve: src/a.ts
- possui: -
- le: -
- contexto: -
- prova: o contrato existe
- verifica: npm test -- a
- executor: mecanico

### T-002 — Tela [pendente]
- refs: AC-001
- depende: -
- escreve: src/b.ts
- possui: -
- le: -
- contexto: -
- prova: a tela abre
- verifica: npm test -- b
- executor: mecanico
```
"""


def plano(status, *erros, t1="pendente"):
    """O plano de teste, com o bloco; cada nome em `erros` é um campo que o validador reprova. A T-002 fica aberta:
    marcar a T-001 não fecha o plano."""
    return MODELO % {"status": status, "erro": "".join("%s: 1\n" % e for e in erros), "t1": t1}


def conferir(nome, ok, detalhe=""):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)
        print("".join("         %s\n" % linha for linha in str(detalhe)[-2000:].splitlines()), end="")


def rodar(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    return r.returncode, r.stdout


def git(pasta, *args):
    rc, saida = rodar(["git", "-C", pasta] + list(args))
    assert rc == 0, saida
    return saida.strip()


def escrever(pasta, rel, texto):
    os.makedirs(os.path.dirname(os.path.join(pasta, rel)), exist_ok=True)
    with open(os.path.join(pasta, rel), "w", encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def blob(caminho):
    dados = ler(caminho)
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def copiar_o_kit():
    """Os arquivos deste clone no lugar do que o kit de teste tem (tests/ e docs/ ficam fora)."""
    for nome in os.listdir(KIT):
        if nome != ".git":
            caminho = os.path.join(KIT, nome)
            shutil.rmtree(caminho) if os.path.isdir(caminho) else os.remove(caminho)
    lista = subprocess.run(["git", "-C", AQUI, "ls-files", "-co", "--exclude-standard", "-z"], stdout=subprocess.PIPE,
                           check=True).stdout.decode("utf-8").split("\0")
    for rel in lista:
        origem = os.path.join(AQUI, rel)
        if rel and rel.split("/")[0] not in ("tests", "docs") and os.path.isfile(origem):
            os.makedirs(os.path.dirname(os.path.join(KIT, rel)), exist_ok=True)
            shutil.copy2(origem, os.path.join(KIT, rel))


def publicar(tag):
    git(KIT, "add", "-A", "-f")
    git(KIT, "commit", "-q", "-m", tag)
    git(KIT, "tag", tag)


def kit_de_antes():
    copiar_o_kit()
    for rel, trecho, no_lugar in TRECHOS_DO_PORTAO:
        texto = ler(os.path.join(KIT, rel)).decode("utf-8")
        assert texto.count(trecho) == 1, "o trecho do portão mudou em %s: %r" % (rel, trecho)
        escrever(KIT, rel, texto.replace(trecho, no_lugar))
    for rel in ARQUIVOS_DO_PORTAO:
        if os.path.exists(os.path.join(KIT, rel)):
            os.remove(os.path.join(KIT, rel))
    publicar("v1.12.0")


def prumo(proj, *args):
    return rodar(["node", os.path.join(KIT, "bin", "prumo.mjs")] + list(args), cwd=proj)


def projeto(nome):
    """Uma cópia do projeto instalado com o kit de antes."""
    proj = os.path.join(BASE, nome)
    shutil.copytree(MOLDE, proj, symlinks=True)
    return proj


def commitar(proj, rel, texto):
    """Grava o arquivo e commita só ele, pelos ganchos do projeto: (código, saída, o commit entrou)."""
    escrever(proj, rel, texto)
    git(proj, "add", "-f", rel)
    antes = git(proj, "rev-parse", "HEAD")
    rc, saida = rodar(["git", "-C", proj, "commit", "-q", "-m", "docs(plans): pedido"])
    return rc, saida, git(proj, "rev-parse", "HEAD") != antes


def ganchos_de(proj):
    """Todo arquivo de gancho do projeto e do git dele, e o core.hooksPath."""
    nomes = [os.path.join(pasta, n) for pasta in (GANCHOS, ".git/hooks") if os.path.isdir(os.path.join(proj, pasta))
             for n in os.listdir(os.path.join(proj, pasta))]
    return sorted(nomes), git(proj, "config", "--get", "core.hooksPath")


os.makedirs(CASA)
escrever(BASE, "gitconfig", "[user]\n name = Ana\n email = dev@exemplo.test\n[init]\n defaultBranch = main\n")
os.makedirs(KIT)
git(KIT, "init", "-q")
kit_de_antes()
MOLDE = os.path.join(BASE, "molde")
git(BASE, "init", "-q", MOLDE)
rc, saida = prumo(MOLDE, "instalar", "--projeto", MOLDE, "--runtimes", "claude,opencode", "--recomendado",
                  "--trava", "sim", "--versionar", "ambos")
assert os.path.isfile(os.path.join(MOLDE, "spec/_fontes/frentes/indice.sh")), saida
git(MOLDE, "add", "-A")
git(MOLDE, "commit", "-q", "-m", "chore: projeto na 1.12.0")

# os quatro projetos saem do mesmo molde; o que se commita com o kit de antes entra aqui
portao, velho, datado, editado = projeto("portao"), projeto("velho"), projeto("datado"), projeto("editado")

CASO = "quem vem da 1.12.0 ganha o portão sem passo nenhum"
CASO_EDITADO = "quem editou uma peça de conferência não fica com o portão novo e o validador velho"
conferir(CASO + ": o projeto de antes não tem o portão, e os ganchos são os da 1.12.0, ligados",
         not os.path.exists(os.path.join(portao, PORTAO_SH)) and ganchos_de(portao)[1] == GANCHOS
         and all(blob(os.path.join(portao, GANCHOS, n)) == h for n, h in GANCHOS_DA_1_12.items()),
         {n: blob(os.path.join(portao, GANCHOS, n)) for n in GANCHOS_DA_1_12})
rc, saida, entrou = commitar(portao, PLANO, plano("proposto"))
assert entrou, saida
COM_ERRO = plano("aprovado", "erro_a")
rc, saida, entrou = commitar(portao, PLANO, COM_ERRO)
conferir(CASO + ": antes de atualizar, o commit que põe em execução o plano reprovado passa", rc == 0 and entrou, saida)
# o commit volta para o índice, para se repetir igual depois de atualizar
git(portao, "reset", "-q", "--soft", "HEAD~1")

rc, saida, entrou = commitar(velho, PLANO, COM_ERRO)
assert entrou, saida

# o editado: o plano commitado com o kit de antes, e uma linha de comentário no fim de uma peça do grupo frentes
rc, saida, entrou = commitar(editado, PLANO, plano("aprovado"))
assert entrou, saida
escrever(editado, VERIFICADOR, ler(os.path.join(editado, VERIFICADOR)).decode("utf-8") + "# ajuste do projeto\n")

copiar_o_kit()
publicar("v9.0.0")

antes = ganchos_de(portao)
rc, saida = prumo(portao, "atualizar", "--aplicar")
conferir(CASO + ": o atualizar sai 0, sem pendência nem passo para a pessoa",
         rc == 0 and "versao gravada" in saida and "cole no agente" not in saida, saida)
conferir(CASO + ": nenhum gancho novo apareceu, e os da 1.12.0 ficam sem mudar byte",
         ganchos_de(portao) == antes
         and all(blob(os.path.join(portao, GANCHOS, n)) == h for n, h in GANCHOS_DA_1_12.items()),
         "%s\n%s" % (antes, ganchos_de(portao)))
rc, saida, entrou = commitar(portao, PLANO, COM_ERRO)
conferir(CASO + ": depois de atualizar, o mesmo commit é recusado, com a saída para quem está entrando",
         rc != 0 and not entrou and RECUSA in saida and SAIDA_PARA_QUEM_ENTRA in saida, saida)

rc, saida = prumo(velho, "atualizar", "--aplicar")
assert rc == 0, saida
rc, saida, entrou = commitar(velho, PLANO, plano("aprovado", "erro_a", t1="concluida"))
conferir("o plano velho com erro continua commitando", rc == 0 and entrou
         and os.path.isfile(os.path.join(velho, PORTAO_SH)), saida)
rc, saida, entrou = commitar(velho, PLANO, plano("aprovado", "erro_a", "erro_b", t1="concluida"))
conferir("o plano velho com erro continua commitando: o par, um erro novo nele é recusado",
         rc != 0 and not entrou and RECUSA in saida and "erro_b" in saida and "erro_a" not in saida, saida)

rc, saida = prumo(datado, "atualizar", "--aplicar")
assert rc == 0, saida
rc, saida, entrou = commitar(datado, "docs/plans/010126-aviso.md",
                             "# Aviso por e-mail\n\n> status: aprovado\n\n## Porquê\n\nO pedido muda sem avisar.\n")
conferir("o plano datado sem o bloco, aprovado, é commitado sem recusa", rc == 0 and entrou
         and os.path.isfile(os.path.join(datado, PORTAO_SH)), saida)

rc, saida = prumo(editado, "atualizar", "--aplicar")
conferir(CASO_EDITADO + ": o --aplicar não traz o portão, e o validador segue sem --situacao",
         not os.path.exists(os.path.join(editado, PORTAO_SH))
         and "  --situacao)" not in ler(os.path.join(editado, VALIDADOR)).decode("utf-8"), saida)
rc, saida, entrou = commitar(editado, PLANO, plano("aprovado", t1="concluida"))
conferir(CASO_EDITADO + ": o plano com mudança válida entra, com o validador velho", rc == 0 and entrou, saida)
rc, saida = prumo(editado, "atualizar", "--aplicar", "--trocar", VERIFICADOR)
conferir(CASO_EDITADO + ": o --trocar traz o portão, e o validador ganha o --situacao",
         os.path.isfile(os.path.join(editado, PORTAO_SH))
         and "  --situacao)" in ler(os.path.join(editado, VALIDADOR)).decode("utf-8"), saida)
rc, saida, entrou = commitar(editado, PLANO, plano("aprovado", "erro_a", t1="concluida"))
conferir(CASO_EDITADO + ": com o portão novo, o erro novo é recusado", rc != 0 and not entrou and RECUSA in saida, saida)

print("\n%d falha(s)" % len(FALHAS))
sys.exit(1 if FALHAS else 0)
