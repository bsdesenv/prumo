#!/usr/bin/env python3
"""Harness dos ajustes que a atualização faz sozinha, e da linha de escolhas.

Prova que o pre-commit com lista própria vira ajuste no kit.json (naoversionar, liberar, versionar_apesar)
e a cópia do kit entra, que edição fora das listas não se migra, que feature com grafo pendente e sem
`devs:` ganha `devs: 1` (e a concluída fica como está), e que a linha de escolhas diz o gravado e o
comando de mudança. Usa as funções do atualizar.py e o verificar-plano.sh do próprio kit.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest.mock

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
import atualizar as at  # noqa: E402
from instalador import ui  # noqa: E402


class CaixaFixa:
    """A ui com a largura fixa: prova a envolução sem depender do terminal do harness."""

    @staticmethod
    def largura():
        return 50

    @staticmethod
    def em_terminal():
        return True  # a envolução só vale no terminal; no pipe a linha sai como veio

    @staticmethod
    def sem_ansi(txt):
        return ui.sem_ansi(txt)

    @staticmethod
    def envolver(txt, recuo=0, largura=None):
        return ui.envolver(txt, recuo=recuo, largura=largura)

    RECUO = ui.RECUO  # o fio: a corda e a coluna do texto, como no ui de verdade, sem cor
    MARGEM = ui.MARGEM

    @staticmethod
    def trilho(texto="", saida=None, erro=None):
        return ui.MARGEM + "│" + (("  " + texto) if texto else "")

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


KIT_HOOK = ler(os.path.join(AQUI, "pecas", "hooks", "pre-commit"))
tmp = tempfile.mkdtemp(prefix="atualizar-ajustes-")

# --- 1. o pre-commit com listas próprias ---
# O projeto somou dois caminhos, tirou spec/ e mexeu só nas listas: a migração pega tudo.
copia = KIT_HOOK.replace('  "docs/"\n)', '  "docs/"\n  "backend/.env"\n  "pasta-local/"\n)', 1)
copia = copia.replace('  "spec/"\n', "", 1)
delta = at.migracao_do_hook(copia, KIT_HOOK)
conferir("listas: somado e tirado sai como ajuste do kit",
         delta == {"naoversionar": ["backend/.env", "pasta-local/"], "liberar": ["spec/"],
                   "versionar_apesar": []})
conferir("listas: o kit sozinho não tem ajuste nenhum",
         at.migracao_do_hook(KIT_HOOK, KIT_HOOK) == {"naoversionar": [], "liberar": [],
                                                       "versionar_apesar": []})
mexida_fora = copia.replace("#!/usr/bin/env sh\n", "#!/usr/bin/env sh\n# nota local\n", 1)
conferir("fora das listas: edição não se migra sozinha (None)",
         at.migracao_do_hook(mexida_fora, KIT_HOOK) is None)

# A migração no projeto: a peça vira 'migrar', o kit.json ganha os ajustes e a cópia entra.
proj = os.path.join(tmp, "proj")
caminho_hook = os.path.join(proj, "spec", "_fontes", "hooks", "pre-commit")
escrever(caminho_hook, copia)
escrever(os.path.join(proj, "spec", "_fontes", "kit.json"), json.dumps({"git": {"ignorar": "time"}}))
item = {"origem": "pecas/hooks/pre-commit", "destino": caminho_hook, "estado": "editada", "grupo": "versionamento"}
conferir("peça editada só com listas: migravel", at.migravel_hook(item))
gravado = {"git": {"ignorar": "time"}, "adaptadas": {at.nome(proj, caminho_hook): {"local": "x", "kit": "y"}}}
at.migrar_hook(proj, item, gravado)
conferir("migrar: git.naoversionar, git.liberar entram no kit.json, sem perder ignorar",
         gravado["git"] == {"ignorar": "time", "naoversionar": ["backend/.env", "pasta-local/"],
                            "liberar": ["spec/"]})
conferir("migrar: a cópia do projeto fica igual ao hook do kit", ler(caminho_hook) == KIT_HOOK)
at.aplicar(proj, [], gravado)
conferir("o registro de adaptação do modelo antigo sai no --aplicar", not gravado.get("adaptadas"))
# Cópia editada além das listas: o migrar normal recusa, mas a troca aceita leva as listas assim mesmo,
# e linha de comentário dentro da lista não vira item
editado = KIT_HOOK.replace('NAO_VERSIONAR=(\n', 'NAO_VERSIONAR=(\n  # dados reais: o repositorio e publico\n  "dados-reais"\n', 1) + "# edicao local fora das listas\n"
conferir("editada além das listas: o migrar normal recusa", at.migracao_do_hook(editado, KIT_HOOK) is None)
delta = at.migracao_do_hook(editado, KIT_HOOK, so_listas=True)
conferir("a troca aceita leva as listas mesmo com o resto editado, sem o comentário",
         delta is not None and delta["naoversionar"] == ["dados-reais"])
conferir("migrar: a peça fica ok", item["estado"] == "ok")
conferir("migrar: a peça já ok não é migrada de novo", not at.migravel_hook(item))
# No comando inteiro, a peça migrada conta entre as que já estavam no projeto e foram trocadas
inteiro, res = os.path.join(tmp, "inteiro"), {}
escrever(os.path.join(inteiro, "spec", "_fontes", "hooks", "pre-commit"), copia)
escrever(os.path.join(inteiro, "spec", "_fontes", "kit.json"), json.dumps({"git": {"ignorar": "time"}}))
with unittest.mock.patch.dict(os.environ, HOME=os.path.join(tmp, "casa")), contextlib.redirect_stdout(io.StringIO()):
    at.main(["--projeto", inteiro, "--aplicar"], res)  # o backup vai para o HOME de mentira
conferir("migrar: a peça migrada conta como trocada no resultado", res.get("trocadas") == 1)

# A cópia que veio de uma versão antiga do kit: o pre-commit do kit de hoje tem código a mais, e a
# migração tem de achar a versão de que a cópia saiu, no histórico do git. Se o histórico não tem uma
# versão antiga com a lista no formato de hoje, o caso não se prova aqui e é dito.
rev = subprocess.run(["git", "-C", AQUI, "log", "--format=%H", "--", "pecas/hooks/pre-commit"],
                     capture_output=True, text=True).stdout.split()
antigo = None
for sha in reversed(rev):
    texto = subprocess.run(["git", "-C", AQUI, "show", f"{sha}:pecas/hooks/pre-commit"],
                           capture_output=True, text=True).stdout
    if texto and texto != KIT_HOOK and at.listas_do_hook(texto)[0].get("NAO_VERSIONAR"):
        antigo = texto
        break
if antigo is None:
    print("pulado: sem versão antiga do pre-commit com a lista, no histórico deste clone")
else:
    copia_antiga = antigo.replace('"docs/"\n)', '"docs/"\n  "backend/.env"\n)', 1)
    achado = at.base_do_hook(copia_antiga, "pecas/hooks/pre-commit")
    conferir("base antiga: a cópia de uma versão antiga é achada no histórico",
             achado is not None and achado[0] == antigo)
    conferir("base antiga: o ajuste é só o que o projeto somou, sem tirar nada do kit",
             achado is not None and achado[1] == {"naoversionar": ["backend/.env"], "liberar": [],
                                                  "versionar_apesar": []})

# --- 2. feature com grafo pendente e sem devs ---
pasta = os.path.join(proj, "spec", "features")
GRAFO = ("# Feature: x\n\n#### AC-001 — A\n\n## Grafo de execução\n\n```plano\nlimite: 2\n"
         "justificativa: tarefas independentes\n{status}\n### T-001 — Um [{st}]\n- refs: AC-001\n"
         "- depende: -\n- escreve: src/a.ts\n- possui: -\n- le: -\n- contexto: -\n"
         "- prova: aparece\n- verifica: npm test -- um\n- executor: mecanico\n```\n")
escrever(os.path.join(pasta, "pendente.md"), GRAFO.format(status="parada: x", st="pendente"))
escrever(os.path.join(pasta, "concluida.md"), GRAFO.format(status="parada: x", st="concluida"))
escrever(os.path.join(pasta, "com-devs.md"),
         GRAFO.format(status="devs: 1\nparada: x", st="pendente"))
pendentes = at.migrar_features(proj, False)
conferir("features: só a pendente sem devs aparece, sem escrever",
         pendentes == [(os.path.join("spec", "features", "pendente.md"), False)]
         and "devs:" not in ler(os.path.join(pasta, "pendente.md")))
feitas = at.migrar_features(proj, True)
texto = ler(os.path.join(pasta, "pendente.md"))
conferir("features: devs: 1 entra logo depois do limite",
         feitas == [(os.path.join("spec", "features", "pendente.md"), True)]
         and "limite: 2\ndevs: 1\njustificativa:" in texto)
saida = subprocess.run(["sh", os.path.join(AQUI, "pecas", "scripts", "verificar-plano.sh"), os.path.join(pasta, "pendente.md")],
                       capture_output=True, text=True)
conferir("features: depois da migração o validador do kit passa", saida.returncode == 0)
conferir("features: concluída e com devs ficam como estão",
         "devs:" not in ler(os.path.join(pasta, "concluida.md"))
         and ler(os.path.join(pasta, "com-devs.md")).count("devs:") == 1)
conferir("features: segunda rodada não tem mais nada", at.migrar_features(proj, True) == [])
conferir("inserir_devs sem limite põe logo depois da abertura do bloco",
         at.inserir_devs("```plano\njustificativa: x\n```").startswith("```plano\ndevs: 1\njustificativa"))

# --- 3. a linha de escolhas ---
gravado_escolhas = {"runtimes": ["claude"], "opcionais": {"custo": True, "rodape": False},
                    "git": {"ignorar": "time", "versionar": "docs", "trava": True}}
linha = at.linha_escolhas(proj, gravado_escolhas)
conferir("escolhas: diz o gravado (agentes, módulos, ignore, versionar, trava)",
         all(t in linha for t in ("agentes claude", "módulos custo", "ignorar time", "versionar docs",
                                  "trava sim")))
conferir("escolhas: diz o comando de mudança com --reconfigurar",
         ("npx @bsdesenv/prumo@" in linha or "instalar.py" in linha) and "instalar" in linha
         and "--projeto " + proj in linha and "--reconfigurar" in linha)
conferir("escolhas: projeto sem nada gravado diz isso",
         "sem escolhas gravadas" in at.linha_escolhas(proj, {}))
conferir("escolhas: o opcional desligado vai pelo nome, com o comando modelo que liga um e o dos que o kit recomenda",
         "desligados rodape" in linha and "--reconfigurar --opcional NOME=sim" in linha
         and "kit recomenda (rodape)" in linha and linha.endswith("--reconfigurar --opcional rodape=sim"))
sem_desligado = at.linha_escolhas(proj, {"opcionais": {"custo": True}})
conferir("escolhas: sem opcional desligado, nenhum comando de ligar nem de recomendado",
         "desligados" not in sem_desligado and "--opcional" not in sem_desligado and "recomenda" not in sem_desligado)
conferir("escolhas: desligado que so o agente decide nao entra no recomendado",
         "recomenda" not in at.linha_escolhas(proj, {"opcionais": {"navegador": False}}))

# --- 3b. a linha de detalhe fora da caixa cabe na largura da caixa ---
prefixo = "  editada   "
corpo = "portar a mao: " + " ".join("palavra%d" % n for n in range(20))
saida = io.StringIO()
with contextlib.redirect_stdout(saida):
    at.imprimir_detalhe(prefixo, corpo, CaixaFixa)
linhas = saida.getvalue().splitlines()
conferir("detalhe: nenhuma linha passa da largura da caixa", all(len(l) <= 50 for l in linhas))
corda = "  │  "  # no terminal, a margem do prefixo vira a corda do fio
conferir("detalhe: no terminal, a linha corre na corda, e a continuação fica alinhada ao texto",
         linhas[0].startswith(corda + prefixo[2:])
         and all(l.startswith(corda + " " * len(prefixo[2:])) for l in linhas[1:]))
conferir("detalhe: não quebra palavra",
         set(sum((l.replace("│", " ").split() for l in linhas), [])) <= set((prefixo + corpo).split()))
saida = io.StringIO()
with contextlib.redirect_stdout(saida):
    at.imprimir_detalhe(prefixo, corpo, None)
conferir("detalhe: sem UI a linha sai inteira, como sempre",
         saida.getvalue() == prefixo + corpo + "\n")

# --- 4. a atualização sem terminal: diagnóstico, nada escrito ---
proj2 = os.path.join(tmp, "proj2")
escrever(os.path.join(proj2, "spec", "_fontes", "kit.json"), json.dumps({"git": {"ignorar": "time"}}))
escrever(os.path.join(proj2, "spec", "features", "pendente.md"),
         GRAFO.format(status="parada: x", st="pendente"))
dry = subprocess.run([sys.executable, os.path.join(AQUI, "atualizar.py"), "--projeto", proj2],
                     capture_output=True, text=True, stdin=subprocess.DEVNULL)
conferir("diagnóstico: diz que a feature pendente será migrada, com o aviso de devs",
         "migrar    spec/features/pendente.md: falta devs: 1" in dry.stdout)
conferir("diagnóstico: não escreve nada na feature",
         "devs:" not in ler(os.path.join(proj2, "spec", "features", "pendente.md")))
conferir("diagnóstico: traz a linha de escolhas com o comando de mudança",
         "escolhas  ignorar time." in dry.stdout and "--reconfigurar" in dry.stdout)

# --- 5. o porte das frentes no template está instruído no ATUALIZAR.md ---
_doc = ler(os.path.join(AQUI, "ATUALIZAR.md"))
conferir("ATUALIZAR.md instrui o porte de devs/frente/hubs/dev_<n> nos templates",
         "spec/_fontes/feature.md` e `spec/roteamento.md" in _doc
         and "devs: <n>" in _doc and "frente:" in _doc and "hubs:" in _doc
         and "dev_<n>" in _doc and "verificar-plano.sh" in _doc)

print()
print(f"{len(falhas)} falha(s)" if falhas else "tudo ok")
sys.exit(1 if falhas else 0)
