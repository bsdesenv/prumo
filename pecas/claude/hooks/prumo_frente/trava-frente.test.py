#!/usr/bin/env python3
"""Harness do miolo da trava-frente (regra.py) e do lançador com ele no lugar.

Uso:  python3 pecas/claude/hooks/prumo_frente/trava-frente.test.py   (de qualquer diretório)

Cada projeto de teste é um repositório git descartável numa pasta temporária, com os scripts do kit
copiados para spec/_fontes/ (como num projeto instalado), planos de fixture em docs/plans/ e, quando o
caso pede, o registro da frente gravado pelo próprio frentes.sh e um origin bare local. Nada de rede,
nada de commit ou configuração no repositório real. O regra.py roda como o lançador o roda: o evento do
PreToolUse no stdin, a raiz em CLAUDE_PROJECT_DIR; o motivo sai no stderr e o código é 0 ou 2.
Nomes fictícios.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
REGRA = os.path.join(AQUI, "regra.py")
LANCADOR = os.path.join(os.path.dirname(AQUI), "trava-frente.py")
# Os scripts do kit: instalado, em spec/_fontes/ do projeto (o teste fica em .claude/hooks/prumo_frente/);
# no kit, em pecas/scripts/. O que o teste copia (frentes.sh, verificar-plano.sh, frentes/) tem de estar lá.
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
SCRIPTS = next((c for c in (os.path.join(RAIZ, "spec", "_fontes"), os.path.join(RAIZ, "scripts"))
                if os.path.isfile(os.path.join(c, "frentes.sh"))), None)
_FALTA = [] if SCRIPTS is None else [a for a in ("frentes.sh", "verificar-plano.sh", "frentes")
                                     if not os.path.exists(os.path.join(SCRIPTS, a))]
if SCRIPTS is None or _FALTA:
    print("trava-frente: scripts do kit não encontrados em spec/_fontes/ nem em scripts/ da raiz do kit"
          + (f" (faltam: {', '.join(_FALTA)})" if _FALTA else ""))
    sys.exit(1)
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


# ---------------------------------------------------------------------------
# Os planos de fixture
# ---------------------------------------------------------------------------

def plano_md(devs, tarefas, compartilhados=None, dev=None, comunicados=None, status="aprovado"):
    """O plano vivo. `tarefas`: lista de (id, status, escreve, frente); a frente só vale com devs 2 ou mais.
    `dev`: {n: nome}. `comunicados`: {n da frente: [linhas]} (ou, com devs 1, a chave 0)."""
    acs = "".join(f"#### AC-{i:03d} — Caso {i}\n" for i in range(1, len(tarefas) + 1))
    bloco = f"limite: 2\ndevs: {devs}\n"
    for n, nome in (dev or {}).items():
        bloco += f"dev_{n}: {nome}\n"
    if compartilhados:
        bloco += f"compartilhados: {', '.join(compartilhados)}\n"
    bloco += ("justificativa: teste da trava\nparada: etapa vermelha para a fila\n"
              "motivo_serial: o teste não tem ordem entre as frentes\n")
    for i, (id_, st, escreve, frente) in enumerate(tarefas, 1):
        bloco += (f"\n### {id_} — Tarefa {id_} [{st}]\n- refs: AC-{i:03d}\n- depende: -\n"
                  f"- escreve: {escreve}\n- possui: -\n- le: -\n- contexto: -\n- prova: existe\n"
                  f"- verifica: true\n- executor: mecanico\n")
        if devs >= 2:
            bloco += f"- frente: {frente}\n"
    texto = (f"# Feature: Plano de teste\n\n> status: {status}\n\n## Histórias\n\n{acs}\n"
             f"## Grafo de execução\n\n```plano\n{bloco}```\n\n## Comunicados\n")
    comunicados = comunicados or {}
    if devs >= 2:
        for n in range(devs + 1):
            texto += f"\n### Frente {n}\n\n" + "".join(f"{x}\n" for x in comunicados.get(n, []))
        texto += "\n## Execução\n" + "".join(f"\n### Frente {n}\n" for n in range(devs + 1))
    else:
        texto += "\n" + "".join(f"{x}\n" for x in comunicados.get(0, [])) + "\n## Execução\n"
    return texto


P = "051226-9-pedido-de-teste"
# O plano de duas frentes: a 0 escreve o contrato, a 1 e a 2 cada uma o seu arquivo.
DOIS_DEVS = [("T-001", "pendente", "src/types/pedido.ts", 0),
             ("T-002", "pendente", "src/pedidos/criar.ts", 1),
             ("T-003", "pendente", "src/relatorio/relatorio.ts", 2)]
DA_1 = "src/pedidos/criar.ts"
DA_2 = "src/relatorio/relatorio.ts"
MSG_DA_2 = (f"{DA_2} é da frente {P}.2 (plano {P}, T-003). Não edite: registre em ## Comunicados →"
            f" {P}.2, no seu arquivo vivo.")


def msg_sem_frente(arq, frente, plano, tarefa):
    return (f"{arq} tem dono (frente {frente}, plano {plano}, {tarefa}) e não há frente gravada."
            " Grave a sua: frentes.sh frente <plano> [<n>].")


MSG_DA_1 = (f"{DA_1} é da frente {P}.1 (plano {P}, T-002). Não edite: registre em ## Comunicados → {P}.1,"
            " no seu arquivo vivo.")
# O plano em que o mesmo arquivo está em duas frentes: a 1 e a 2 escrevem o src/pedidos/criar.ts.
DUAS = [("T-001", "pendente", "src/types/pedido.ts", 0),
        ("T-002", "pendente", DA_1, 1),
        ("T-003", "pendente", DA_1, 2)]


def msg_duas_frentes(arq, minha, t, outra, u):
    return (f"{arq} está em duas frentes do plano {P}: {minha} ({t}) e {outra} ({u})."
            " Não edite: acerte o plano, que cada arquivo é de uma frente só.")


def msg_frente_perdida(arq, frente, t, com):
    return (f"{arq} é da frente {frente} (plano {P}, {t}), que agora está com {com}."
            " Não edite: confirme com quem conduz esta sessão.")


# ---------------------------------------------------------------------------
# O projeto de teste
# ---------------------------------------------------------------------------

def git(raiz, *args):
    return subprocess.run(["git", "-C", raiz, *args], capture_output=True, text=True, check=True).stdout


def novo_projeto(tmp, nome, planos, frente=None, dono="Ana"):
    """Repositório com os scripts em spec/_fontes/, os planos em docs/plans/ (commitados) e o miolo da
    trava em .claude/hooks/. `planos`: {nome do plano: texto}. `frente`: ("plano", "n") a gravar pelo
    frentes.sh, como a sessão do dev."""
    raiz = os.path.join(tmp, nome)
    os.makedirs(os.path.join(raiz, "spec", "_fontes"))
    os.makedirs(os.path.join(raiz, "docs", "plans"))
    for arq in ("frentes.sh", "verificar-plano.sh"):
        shutil.copy(os.path.join(SCRIPTS, arq), os.path.join(raiz, "spec", "_fontes", arq))
    shutil.copytree(os.path.join(SCRIPTS, "frentes"), os.path.join(raiz, "spec", "_fontes", "frentes"),
                    ignore=shutil.ignore_patterns("*.test.sh"))
    hooks = os.path.join(raiz, ".claude", "hooks")
    os.makedirs(os.path.join(hooks, "prumo_frente"))
    shutil.copy(LANCADOR, os.path.join(hooks, "trava-frente.py"))
    for arq in ("__init__.py", "regra.py"):
        shutil.copy(os.path.join(AQUI, arq), os.path.join(hooks, "prumo_frente", arq))
    shutil.copytree(os.path.join(os.path.dirname(AQUI), "guarda"), os.path.join(hooks, "guarda"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    for nome_plano, texto in planos.items():
        # Chave com barra (spec/features/...) leva o caminho inteiro; as outras vão para docs/plans/.
        arq = (os.path.join(raiz, nome_plano + ".md") if "/" in nome_plano
               else os.path.join(raiz, "docs", "plans", nome_plano + ".md"))
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        with open(arq, "w", encoding="utf-8") as f:
            f.write(texto)
    git(raiz, "init", "-q")
    git(raiz, "config", "user.name", dono)
    git(raiz, "config", "user.email", "dev@exemplo.test")
    git(raiz, "config", "commit.gpgsign", "false")
    git(raiz, "add", "-A")
    git(raiz, "commit", "-q", "-m", "plano")
    if frente:
        gravar_frente(raiz, *frente)
    return os.path.realpath(raiz)


def gravar_frente(raiz, plano, n=None):
    args = ["sh", "spec/_fontes/frentes.sh", "frente", plano] + ([n] if n else [])
    subprocess.run(args, cwd=raiz, capture_output=True, text=True, check=True)


def ambiente(raiz):
    amb = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE_"))}
    if raiz:
        amb["CLAUDE_PROJECT_DIR"] = raiz
    return amb


def chamar(raiz, ferramenta, entrada, agente=None, cwd=None, script=REGRA, bruto=None, amb=None):
    """Roda o hook com o evento; devolve (código, stdout, stderr)."""
    evento = {"hook_event_name": "PreToolUse", "tool_name": ferramenta, "tool_input": entrada,
              "cwd": cwd or raiz}
    if agente:
        evento.update(agent_id="a1", agent_type=agente)
    p = subprocess.run([sys.executable, script], input=bruto if bruto is not None else json.dumps(evento),
                       capture_output=True, text=True, cwd=raiz, env=amb or ambiente(raiz))
    return p.returncode, p.stdout, p.stderr


def barra(raiz, ferramenta, entrada, motivo, **kw):
    c, out, err = chamar(raiz, ferramenta, entrada, **kw)
    return c == 2 and out == "" and motivo in err


def passa(raiz, ferramenta, entrada, **kw):
    c, out, err = chamar(raiz, ferramenta, entrada, **kw)
    return c == 0 and out == "" and err == ""


def patch(*linhas):
    return "*** Begin Patch\n" + "\n".join(linhas) + "\n*** End Patch"


def bash(comando):
    return {"command": comando}


def ex_dono(tmp, nome, dev, codigo="utf-8"):
    """Projeto com a frente 1 gravada; depois, o plano com o dev_1 `dev` commitado: a frente ficou perdida."""
    raiz = novo_projeto(tmp, nome, {P: plano_md(2, um_aberto)}, dono="Caio")
    origem = os.path.join(tmp, f"origem-{nome}.git")
    git(tmp, "init", "-q", "--bare", origem)
    git(raiz, "remote", "add", "origin", origem)
    git(raiz, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    gravar_frente(raiz, P, "1")
    with open(os.path.join(raiz, "docs", "plans", P + ".md"), "wb") as arq:
        # O nome vai nos bytes do `codigo`; o resto do plano é UTF-8 (travessões etc.).
        arq.write(plano_md(2, um_aberto, dev={1: "@DEV@"}).encode("utf-8").replace(b"@DEV@", dev.encode(codigo)))
    git(raiz, "commit", "-q", "-am", "dev assume a frente 1")
    git(raiz, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    git(raiz, "fetch", "-q", "origin")
    return raiz


# ---------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    tmp = os.path.realpath(tmp)
    # O teste isola o HOME e a configuração global do git: nada lê nem grava a do dono.
    os.environ["HOME"] = os.path.join(tmp, "home")
    os.makedirs(os.environ["HOME"])
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull

    # ---- as sete ferramentas barram arquivo de outra frente, com e sem agent_type ----
    a = novo_projeto(tmp, "a", {P: plano_md(2, DOIS_DEVS)}, frente=(P, "1"))
    entradas = {
        "Edit": {"file_path": DA_2, "old_string": "x", "new_string": "y"},
        "Write": {"file_path": DA_2, "content": "x"},
        "MultiEdit": {"file_path": DA_2, "edits": [{"old_string": "x", "new_string": "y"}]},
        "NotebookEdit": {"notebook_path": DA_2, "new_source": "x"},
        "edit": {"filePath": DA_2, "oldString": "x", "newString": "y"},
        "write": {"filePath": DA_2, "content": "x"},
        "apply_patch": {"patchText": patch(f"*** Update File: {DA_2}", "@@", "-x", "+y")},
    }
    conferir("sessao-principal-barra", barra(a, "Edit", entradas["Edit"], MSG_DA_2))
    for ferramenta, entrada in entradas.items():
        for agente in (None, "pleno"):
            conferir(f"ferramenta-{ferramenta}-{'subagente' if agente else 'sessao'}-barra",
                     barra(a, ferramenta, entrada, MSG_DA_2, agente=agente))
    for nome, linhas in {
        "add": [f"*** Add File: {DA_2}", "+x"],
        "delete": [f"*** Delete File: {DA_2}"],
        "move": [f"*** Update File: {DA_1}", f"*** Move to: {DA_2}", "@@", "-x", "+y"],
        "move-da-frente-2-para-a-propria": [f"*** Update File: {DA_2}", f"*** Move to: {DA_1}", "@@", "-x", "+y"],
    }.items():
        conferir(f"apply_patch-{nome}-barra",
                 barra(a, "apply_patch", {"patchText": patch(*linhas)}, MSG_DA_2))
    conferir("apply_patch-so-da-frente-passa",
             passa(a, "apply_patch", {"patchText": patch(f"*** Update File: {DA_1}", "@@", "-x", "+y",
                                                          "*** Add File: src/novo.ts", "+x")}))

    # Caminho absoluto, caminho relativo e cwd numa subpasta resolvem contra a raiz do projeto.
    conferir("caminho-absoluto-barra", barra(a, "Edit", {"file_path": os.path.join(a, DA_2)}, MSG_DA_2))
    conferir("caminho-com-ponto-ponto-barra",
             barra(a, "Edit", {"file_path": "src/pedidos/../relatorio/relatorio.ts"}, MSG_DA_2))
    os.makedirs(os.path.join(a, "src"), exist_ok=True)
    sem_raiz_no_ambiente = ambiente(None)
    conferir("raiz-pelo-cwd-do-evento-barra",
             barra(a, "Edit", {"file_path": DA_2}, MSG_DA_2, cwd=os.path.join(a, "src"), amb=sem_raiz_no_ambiente))
    conferir("arquivo-fora-do-projeto-passa", passa(a, "Edit", {"file_path": "/tmp/fora/de/tudo.txt"}))

    # O que passa: a própria frente, o arquivo sem dono, as outras ferramentas, o Bash.
    conferir("arquivo-da-propria-frente-passa", passa(a, "Edit", {"file_path": DA_1}))
    conferir("arquivo-da-propria-frente-passa-no-subagente", passa(a, "Write", {"file_path": DA_1}, agente="pleno"))
    conferir("sem-dono-passa", passa(a, "Edit", {"file_path": "README.md"}))
    conferir("arquivo-do-proprio-plano-passa", passa(a, "Edit", {"file_path": f"docs/plans/{P}.md"}))
    conferir("read-de-arquivo-de-outra-frente-passa", passa(a, "Read", {"file_path": DA_2}))
    conferir("bash-passa", passa(a, "Bash", bash(f"cp x {DA_2}")))
    conferir("bash-do-subagente-nao-acha-arquivo-passa", passa(a, "Bash", bash(f"cp x {DA_2} && echo y > {DA_2}"), agente="pleno"))
    conferir("frente-0-e-de-quem-a-grava",
             barra(a, "Edit", {"file_path": "src/types/pedido.ts"},
                   f"src/types/pedido.ts é da frente {P}.0 (plano {P}, T-001)."))

    # ---- o caso aberto que já fala do arquivo é citado; o fechado não ----
    entrada_viva = (f"- **C-051226-1432-{P}.1 → {P}.2:** @1a2b3c4 mexi em {DA_2} sem querer; confira a seção Relatório.")
    fechado = f"- **fechado: C-051226-1432-{P}.1 · 05/12/2026:** @1a2b3c4 corrigido no commit abc."
    b = novo_projeto(tmp, "b", {P: plano_md(2, DOIS_DEVS, comunicados={1: [entrada_viva]})}, frente=(P, "1"))
    conferir("cita-o-caso-aberto",
             barra(b, "Edit", {"file_path": DA_2}, MSG_DA_2 + f" mesmo caso: C-051226-1432-{P}.1"))
    c = novo_projeto(tmp, "c", {P: plano_md(2, DOIS_DEVS, comunicados={1: [entrada_viva], 2: [fechado]})},
                     frente=(P, "1"))
    c_cod, c_out, c_err = chamar(c, "Edit", {"file_path": DA_2})
    conferir("caso-fechado-nao-e-citado", c_cod == 2 and "mesmo caso" not in c_err and MSG_DA_2 in c_err)

    # ---- sem frente gravada: barra o que tem dono com duas frentes abertas ----
    d = novo_projeto(tmp, "d", {P: plano_md(2, DOIS_DEVS)})
    conferir("sem-frente-com-duas-abertas",
             barra(d, "Edit", {"file_path": DA_2}, msg_sem_frente(DA_2, f"{P}.2", P, "T-003")))
    conferir("sem-frente-gravada-sem-dono-passa", passa(d, "Edit", {"file_path": "README.md"}))
    conferir("sem-frente-gravada-barra-no-subagente",
             barra(d, "Write", {"file_path": DA_1}, msg_sem_frente(DA_1, f"{P}.1", P, "T-002"), agente="pleno"))

    # Duas frentes abertas é duas frentes com tarefa aberta: com a 2 toda concluída, a 1 é a única.
    um_aberto = [DOIS_DEVS[0][:1] + ("concluida",) + DOIS_DEVS[0][2:],
                 DOIS_DEVS[1], DOIS_DEVS[2][:1] + ("concluida",) + DOIS_DEVS[2][2:]]
    e = novo_projeto(tmp, "e", {P: plano_md(2, um_aberto)})
    conferir("uma-frente-aberta-sem-frente-gravada-passa", passa(e, "Edit", {"file_path": DA_1}))

    # ---- um dev só ----
    um = [("T-001", "pendente", "src/a.ts", 0)]
    f = novo_projeto(tmp, "f", {"051226-1-um": plano_md(1, um)})
    conferir("um-dev-so-sem-frente-passa", passa(f, "Edit", {"file_path": "src/a.ts"}))
    conferir("um-dev-so-sem-frente-passa-no-subagente", passa(f, "Write", {"file_path": "src/a.ts"}, agente="pleno"))
    conferir("um-dev-so-patch-passa", passa(f, "apply_patch", {"patchText": patch("*** Delete File: src/a.ts")}))
    gravar_frente(f, "051226-1-um")
    conferir("um-dev-so-com-frente-passa", passa(f, "Edit", {"file_path": "src/a.ts"}))
    g = novo_projeto(tmp, "g", {})
    conferir("sem-plano-nenhum-passa", passa(g, "Edit", {"file_path": "src/a.ts"}))
    h = novo_projeto(tmp, "h", {"041226-antigo": "# Feature: formato antigo\n\n> status: aprovado\n"})
    conferir("plano-sem-bloco-passa", passa(h, "Edit", {"file_path": "src/a.ts"}))

    # Registro de plano que já fechou: vale como sem frente gravada, e com um dev só não barra nada.
    fechado_md = plano_md(1, [("T-001", "concluida", "src/velha.ts", 0)])
    i = novo_projeto(tmp, "i", {"051226-1-velho": fechado_md, "051226-2-novo": plano_md(1, [("T-101", "pendente", "src/nova.ts", 0)])})
    with open(os.path.join(i, ".git", "prumo-frente"), "w", encoding="utf-8") as arq:
        arq.write("plano: docs/plans/051226-1-velho.md\nfrente: 051226-1-velho\nvistos:\ndev: Ana\n")
    conferir("registro-velho-passa", passa(i, "Edit", {"file_path": "src/nova.ts"}))
    conferir("registro-de-plano-fechado-passa-no-bash",
             passa(i, "Bash", bash("git commit --no-verify -m x"), agente="pleno"))
    # Mas com duas frentes abertas o registro velho não vale: barra o que tem dono, pedindo a frente.
    j = novo_projeto(tmp, "j", {"051226-1-velho": fechado_md, P: plano_md(2, DOIS_DEVS)})
    with open(os.path.join(j, ".git", "prumo-frente"), "w", encoding="utf-8") as arq:
        arq.write("plano: docs/plans/051226-1-velho.md\nfrente: 051226-1-velho\nvistos:\ndev: Ana\n")
    conferir("registro-de-plano-fechado-vale-como-sem-frente",
             barra(j, "Edit", {"file_path": DA_1}, msg_sem_frente(DA_1, f"{P}.1", P, "T-002")))

    # ---- o registro de ex-dono vale como sem frente gravada (caso ex-dono-barra) ----
    k = novo_projeto(tmp, "k", {P: plano_md(2, DOIS_DEVS)}, dono="Caio")
    origem = os.path.join(tmp, "origem-k.git")
    git(tmp, "init", "-q", "--bare", origem)
    git(k, "remote", "add", "origin", origem)
    git(k, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    git(k, "fetch", "-q", "origin")
    gravar_frente(k, P, "1")
    conferir("dono-vigente-passa", passa(k, "Edit", {"file_path": DA_1}))
    with open(os.path.join(k, "docs", "plans", P + ".md"), "w", encoding="utf-8") as arq:
        arq.write(plano_md(2, DOIS_DEVS, dev={1: "Ana"}))
    git(k, "commit", "-q", "-am", "Ana assume a frente 1")
    git(k, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    git(k, "fetch", "-q", "origin")
    conferir("ex-dono-barra", barra(k, "Edit", {"file_path": DA_1}, msg_frente_perdida(DA_1, f"{P}.1", "T-002", "Ana")))
    conferir("ex-dono-barra-o-da-outra-frente",
             barra(k, "Edit", {"file_path": DA_2}, msg_sem_frente(DA_2, f"{P}.2", P, "T-003")))

    # ---- frente perdida com uma frente só aberta: barra, e diz com quem ela está (AC-3709) ----
    l = novo_projeto(tmp, "l", {P: plano_md(2, um_aberto)}, dono="Caio")
    origem_l = os.path.join(tmp, "origem-l.git")
    git(tmp, "init", "-q", "--bare", origem_l)
    git(l, "remote", "add", "origin", origem_l)
    git(l, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    git(l, "fetch", "-q", "origin")
    gravar_frente(l, P, "1")
    with open(os.path.join(l, "docs", "plans", P + ".md"), "w", encoding="utf-8") as arq:
        arq.write(plano_md(2, um_aberto, dev={1: "Ana"}))
    git(l, "commit", "-q", "-am", "Ana assume a frente 1")
    git(l, "push", "-q", "origin", "HEAD:refs/heads/desenv")
    git(l, "fetch", "-q", "origin")
    conferir("frente-perdida-barra-sozinha",
             barra(l, "Edit", {"file_path": DA_1}, msg_frente_perdida(DA_1, f"{P}.1", "T-002", "Ana")))
    conferir("frente-perdida-sem-dono-passa", passa(l, "Edit", {"file_path": "README.md"}))

    # ---- o mesmo arquivo em duas frentes do plano: barra para as duas, e cita o caso à outra (AC-3701) ----
    dfp = novo_projeto(tmp, "dfp", {P: plano_md(2, DUAS)}, frente=(P, "1"))
    conferir("duas-frentes-do-plano-barra",
             barra(dfp, "Edit", {"file_path": DA_1},
                   msg_duas_frentes(DA_1, f"{P}.1", "T-002", f"{P}.2", "T-003")))
    dfp2 = novo_projeto(tmp, "dfp2", {P: plano_md(2, DUAS)}, frente=(P, "2"))
    conferir("duas-frentes-do-plano-barra-da-outra-frente",
             barra(dfp2, "Write", {"file_path": DA_1, "content": "x"},
                   msg_duas_frentes(DA_1, f"{P}.2", "T-003", f"{P}.1", "T-002")))
    entrada_duas = (f"- **C-051226-1432-{P}.1 → {P}.2:** @1a2b3c4 mexi em {DA_1} sem querer;"
                    " confira a seção Relatório.")
    dfc = novo_projeto(tmp, "dfc", {P: plano_md(2, DUAS, comunicados={2: [entrada_duas]})}, frente=(P, "1"))
    conferir("duas-frentes-cita-o-caso-aberto",
             barra(dfc, "Edit", {"file_path": DA_1},
                   msg_duas_frentes(DA_1, f"{P}.1", "T-002", f"{P}.2", "T-003")
                   + f" mesmo caso: C-051226-1432-{P}.1"))

    # Um arquivo em dois planos de pastas diferentes (docs/plans e spec/features): quem é dono em um deles edita.
    beta = {"spec/features/051226-1-beta": plano_md(1, [("T-101", "pendente", DA_1, 0)])}
    dpm = novo_projeto(tmp, "dpm", {P: plano_md(2, DOIS_DEVS), **beta}, frente=(P, "1"))
    dpq = novo_projeto(tmp, "dpq", {P: plano_md(2, DOIS_DEVS), **beta}, frente=("051226-1-beta", None))
    conferir("dois-planos-mesmo-arquivo-passa",
             passa(dpm, "Edit", {"file_path": DA_1}) and passa(dpq, "Edit", {"file_path": DA_1}))

    # AC-3700: o plano repartido com dependência que não existe segue dono, e a trava barra quem não é a dona.
    erro = plano_md(2, DOIS_DEVS).replace("- depende: -\n- escreve: src/pedidos/criar.ts",
                                          "- depende: T-999\n- escreve: src/pedidos/criar.ts")
    rer = novo_projeto(tmp, "rer", {P: erro}, frente=(P, "2"))
    conferir("repartido-com-erro-barra", "- depende: T-999" in erro and barra(rer, "Edit", {"file_path": DA_1}, MSG_DA_1))

    # ---- arquivo compartilhado passa; plano inválido não barra Edit, Write nem Bash ----
    comp_a = [("T-001", "pendente", "src/a.ts, CHANGELOG.md", 0)]
    comp_b = [("T-101", "pendente", "src/b.ts, CHANGELOG.md", 0)]
    comp = {"051226-1-alfa": plano_md(1, comp_a, compartilhados=["CHANGELOG.md"]),
            "051226-2-beta": plano_md(1, comp_b, compartilhados=["CHANGELOG.md"])}
    m = novo_projeto(tmp, "m", comp, frente=("051226-1-alfa", None))
    conferir("compartilhado-passa", passa(m, "Edit", {"file_path": "CHANGELOG.md"}))
    conferir("duas-frentes-de-planos-barra-o-da-outra",
             barra(m, "Edit", {"file_path": "src/b.ts"},
                   "src/b.ts é da frente 051226-2-beta (plano 051226-2-beta, T-101)."))
    conferir("duas-frentes-de-planos-passa-o-proprio", passa(m, "Edit", {"file_path": "src/a.ts"}))

    m2 = novo_projeto(tmp, "m2", comp)
    conferir("compartilhado-sem-frente-gravada-passa", passa(m2, "Edit", {"file_path": "CHANGELOG.md"}))
    conferir("compartilhado-sem-frente-gravada-passa-no-patch",
             passa(m2, "apply_patch", {"patchText": patch("*** Update File: CHANGELOG.md", "@@", "-x", "+y")}))
    conferir("compartilhado-sem-frente-gravada-barra-o-que-tem-dono",
             barra(m2, "Edit", {"file_path": "src/b.ts"}, msg_sem_frente("src/b.ts", "051226-2-beta", "051226-2-beta", "T-101")))

    em_conflito = {"051226-1-alfa": plano_md(1, [("T-001", "pendente", "src/comum.ts", 0)]),
                   "051226-2-beta": plano_md(1, [("T-101", "pendente", "src/comum.ts", 0)])}
    n = novo_projeto(tmp, "n", em_conflito, frente=("051226-1-alfa", None))
    conferir("plano-invalido-nao-barra",
             passa(n, "Edit", {"file_path": "src/comum.ts"})
             and passa(n, "Write", {"file_path": "src/comum.ts"}, agente="pleno")
             and passa(n, "Bash", bash("git commit --no-verify -m x"), agente="pleno")
             and passa(n, "Bash", bash("git update-ref refs/heads/x HEAD"), agente="pleno"))

    # ---- o Bash do subagente: quem grava a frente é a sessão do dev (D4, AC-922, AC-931) ----
    for nome, comando in {
        "frente-por-subagente-barra": f"sh spec/_fontes/frentes.sh frente {P} 1",
        "frente-por-subagente-barra-com-nome": f"sh spec/_fontes/frentes.sh frente {P} 1 --nome Caio",
        "frente-por-subagente-barra-direto": f"./spec/_fontes/frentes.sh frente {P} 2",
        "frente-por-subagente-barra-em-sh-c": f"sh -c 'cd . && sh spec/_fontes/frentes.sh frente {P} 1'",
        "frente-por-subagente-barra-em-bash-lc": f"bash -lc \"sh spec/_fontes/frentes.sh frente {P} 2\"",
        "frente-por-subagente-barra-em-eval": f"eval 'sh spec/_fontes/frentes.sh frente {P} 2'",
        "frente-por-subagente-barra-em-subshell": f"x=$(sh spec/_fontes/frentes.sh frente {P} 1)",
        "frente-por-subagente-barra-em-heredoc": f"sh <<EOF\nsh spec/_fontes/frentes.sh frente {P} 1\nEOF",
        "frente-por-subagente-barra-encadeada": f"git status && sh spec/_fontes/frentes.sh frente {P} 1; ls",
        "assumir-por-subagente-barra": f"sh spec/_fontes/frentes.sh assumir {P}.1",
        "assumir-sh-por-subagente-barra": f"sh spec/_fontes/frentes/assumir.sh assumir {P}.1",
        "assumir-por-subagente-barra-em-sh-c": f"sh -c 'sh spec/_fontes/frentes.sh assumir {P}.2 --nome Caio'",
        "registro-sh-por-subagente-barra": f"sh spec/_fontes/frentes/registro.sh frente {P} 1",
        "registro-sh-por-subagente-barra-direto": f"spec/_fontes/frentes/registro.sh frente {P} 1",
        "registro-por-subagente-barra": f"printf 'plano: x\\n' > \"$(git rev-parse --git-path prumo-frente)\"",
        "registro-por-subagente-barra-no-caminho": "echo x > .git/prumo-frente",
        "registro-por-subagente-barra-no-tee": "echo x | tee \"$(git rev-parse --git-path prumo-frente)\"",
        "registro-por-subagente-barra-no-cp": "cp /tmp/x .git/prumo-frente",
        "registro-por-subagente-barra-no-python": "python3 -c \"open('.git/prumo-frente','w').write('x')\"",
        "registro-por-subagente-barra-em-sh-c": "sh -c 'echo x > .git/prumo-frente'",
        "registro-por-subagente-barra-no-grupo": "{ echo x; echo y; } > .git/prumo-frente",
    }.items():
        conferir(nome, barra(a, "Bash", bash(comando), "sessão do dev", agente="pleno"))
        if nome == "frente-por-subagente-barra":
            conferir("frente-pela-sessao-passa", passa(a, "Bash", bash(comando)))
        if nome == "assumir-por-subagente-barra":
            conferir("assumir-pela-sessao-passa", passa(a, "Bash", bash(comando)))
        if nome == "registro-por-subagente-barra":
            conferir("registro-pela-sessao-passa", passa(a, "Bash", bash(comando)))
    # O registro por Edit ou Write de subagente também é barrado; o da sessão não tem o que barrar aqui.
    registro_a = git(a, "rev-parse", "--git-path", "prumo-frente").strip()
    registro_a = registro_a if os.path.isabs(registro_a) else os.path.join(a, registro_a)
    conferir("registro-por-edit-de-subagente-barra",
             barra(a, "Write", {"file_path": registro_a, "content": "x"}, "sessão do dev", agente="pleno"))

    for nome, comando in {
        "frente-leitura-por-subagente-passa": "sh spec/_fontes/frentes.sh frente",
        "frente-leitura-por-subagente-passa-com-redirecao": "sh spec/_fontes/frentes.sh frente 2>&1",
        "frente-leitura-por-subagente-passa-em-sh-c": "sh -c 'sh spec/_fontes/frentes.sh frente'",
        "comunicar-por-subagente-passa": f"sh spec/_fontes/frentes.sh comunicar {P}.2 'achei algo'",
        "comunicados-por-subagente-passa": "sh spec/_fontes/frentes.sh comunicados",
        "dono-por-subagente-passa": f"sh spec/_fontes/frentes.sh dono {DA_2}",
        "ler-o-registro-passa": "cat \"$(git rev-parse --git-path prumo-frente)\"",
        "ler-o-registro-passa-com-redirecao-de-erro": "cat .git/prumo-frente 2>/dev/null",
        "grep-do-texto-passa": "grep -rn 'frentes.sh assumir' pecas/ docs/",
        "grep-do-texto-passa-frente": "grep -n \"frentes.sh frente\" docs/plans/x.md",
        "grep-do-texto-passa-registro": "grep -rl 'registro.sh' pecas/scripts",
        "cat-do-script-passa": "cat spec/_fontes/frentes/registro.sh spec/_fontes/frentes/assumir.sh",
        "teste-do-script-passa": "sh spec/_fontes/frentes/frentes.test.sh",
        "sintaxe-do-script-passa": "sh -n spec/_fontes/frentes/registro.sh",
        "citar-no-heredoc-passa": f"git commit -F - <<EOF\ndocs: o frentes.sh frente {P} 1 e o assumir.sh\nEOF",
        "citar-no-echo-passa": f"echo 'rode: sh frentes.sh frente {P} 1; depois registro.sh'",
        "bash-comum-passa": "git status && ls -la && npm test",
    }.items():
        conferir(nome, passa(a, "Bash", bash(comando), agente="pleno"))
    conferir("bash-sem-comando-passa", passa(a, "Bash", {}, agente="pleno"))

    # ---- as brechas do subagente com duas ou mais frentes abertas (AC-924), só no Claude Code ----
    brechas = {
        "subagente-no-verify-barra": "git commit --no-verify -m x",
        "subagente-no-verify-barra-no-meio": "git commit -m x --no-verify",
        "subagente-no-verify-barra-em-sh-c": "sh -c 'git commit --no-verify -m x'",
        "subagente-no-verify-barra-em-merge": "git merge --no-verify outra",
        "subagente-no-verify-abreviado-barra": "git commit --no-veri -m x",
        "subagente-no-verify-abreviado-barra-verif": "git commit --allow-empty --no-verif -m x",
        "subagente-no-verify-abreviado-barra-em-push": "git push --no-veri origin desenv",
        "subagente-no-verify-por-alias-barra": 'git -c alias.ci="commit --no-verify" ci',
        "subagente-no-verify-por-alias-abreviado-barra": "git -c alias.ci='commit --no-veri' ci",
        "subagente-no-verify-por-envoltorio-barra": "timeout 5 git commit --no-veri -m x",
        "subagente-no-verify-por-nice-n-barra": "nice -n 5 git commit --no-verify -m x",
        "subagente-hookspath-vazio-barra": "git -c core.hooksPath= commit -m x",
        "subagente-hookspath-sem-caixa-barra": "git -c core.hookspath=/dev/null commit -m x",
        "subagente-hookspath-em-maiusculas-barra": "git -c CORE.HOOKSPATH=/x commit -m x",
        "subagente-config-env-hookspath-barra": "git --config-env=core.hooksPath=CAMINHO commit -m x",
        "subagente-commit-tree-barra": "git commit-tree HEAD^{tree} -m x",
        "subagente-commit-tree-barra-com-c": "git -C . commit-tree HEAD^{tree} -m x",
        "subagente-update-ref-barra": "git update-ref refs/heads/desenv HEAD",
        "subagente-qnm-barra": "git commit -qnm 'x'",
        "subagente-qnm-barra-n-sozinho": "git commit -n -m x",
        "subagente-qnm-barra-anm": "git commit -anm x",
        "subagente-git-config-env-barra": "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x",
        "subagente-git-config-env-barra-so-count": "env GIT_CONFIG_COUNT=1 git commit -m x",
        "subagente-git-config-env-barra-export": "export GIT_CONFIG_KEY_0=core.hooksPath; git commit -m x",
        "subagente-git-config-hookspath-barra": "git config core.hooksPath /dev/null",
        "subagente-git-config-hookspath-sem-caixa-barra": "git config --local core.hookspath /dev/null",
        "subagente-git-config-hookspath-unset-barra": "git config --unset core.hooksPath",
    }
    for nome, comando in brechas.items():
        conferir(nome, barra(a, "Bash", bash(comando), "contorna o commit", agente="pleno"))
    # A sessão principal não é barrada por isso (a barreira é do subagente), nem com uma frente só.
    conferir("brecha-pela-sessao-passa", passa(a, "Bash", bash("git commit --no-verify -m x")))
    conferir("uma-frente-no-verify-passa", passa(f, "Bash", bash("git commit --no-verify -m x"), agente="pleno"))
    for nome, comando in brechas.items():
        if not passa(f, "Bash", bash(comando), agente="pleno"):
            conferir(f"{nome}-com-uma-frente-passa", False)
            break
    else:
        conferir("brechas-com-uma-frente-passam", True)
    conferir("brecha-sem-plano-nenhum-passa", passa(g, "Bash", bash("git commit --no-verify -m x"), agente="pleno"))
    # Mutantes: o que parece a brecha e não é passa, com duas frentes abertas.
    for nome, comando in {
        "commit-comum-passa": "git commit -m 'novo n'",
        "commit-qm-passa": "git commit -qm 'novo'",
        "commit-am-passa": "git commit -am 'nova mensagem'",
        "commit-mensagem-colada-passa": "git commit -mnovo",
        "commit-com-o-texto-passa": "git commit -m 'não use --no-verify nem commit-tree'",
        "push-n-passa": "git push -n origin desenv",
        "status-passa": "git status -sb",
        "config-leitura-passa": "git config --get core.hooksPath",
        "config-leitura-sem-valor-passa": "git config core.hooksPath",
        "config-de-nome-passa": "git config user.name Ana",
        "config-get-com-padrao-passa": "git config --get core.hooksPath /dev/null",
        "sh-n-no-comando-passa": f"sh -n -c 'sh spec/_fontes/frentes.sh frente {P} 1'",
        "c-de-outra-chave-passa": "git -c user.name=Ana commit -m x",
        "log-passa": "git log --oneline -n 3",
        "grep-do-texto-da-brecha-passa": "grep -rn 'GIT_CONFIG_COUNT' pecas/ && grep -n 'commit-tree' x",
        "rev-parse-passa": "git rev-parse --git-path hooks",
        "commit-no-verbose-passa": "git commit --no-verbose -m x",
        "commit-no-edit-passa": "git commit --amend --no-edit",
        "alias-sem-no-verify-passa": 'git -c alias.ci="commit -m x" ci',
        "alias-com-o-texto-colado-passa": 'git -c alias.ci="commit -m semno-verify" ci',
        "nice-n-sem-brecha-passa": "nice -n 5 git status -sb",
    }.items():
        conferir(f"mutante-{nome}", passa(a, "Bash", bash(comando), agente="pleno"))

    # ---- o atalho ./prumo frentes vale como frentes.sh para a trava (AC-3807, D8) ----
    for c, o in {
        "./prumo frentes assumir x.1": "frentes.sh assumir",
        "sh ./prumo frentes frente x 1": "frentes.sh frente x",
        "cd sub && ../prumo frentes assumir x.1": "frentes.sh assumir",
        f"./prumo frentes frente {P} 1": f"frentes.sh frente {P}",
        "/x/y/prumo frentes assumir x.1": "frentes.sh assumir",
    }.items():
        conferir(f"atalho-nao-assume: {c}", barra(a, "Bash", bash(c), f"{o} veio de um subagente", agente="pleno"))
    for c in ("./prumo frentes frente", "./prumo frentes comunicados", "./prumo painel", "./prumo frentes --help"):
        conferir(f"atalho-le-a-frente: {c}", passa(a, "Bash", bash(c), agente="pleno"))
    conferir("atalho-le-a-frente: a sessão principal assume", passa(a, "Bash", bash("./prumo frentes assumir x.1")))
    # ---- a frente perdida: o nome em Latin-1 e o U+2028 não quebram a leitura (juiz do 311226) ----
    conferir("frente-perdida-latin-1-le-com-quem-esta",
             barra(ex_dono(tmp, "lat", "José", "latin-1"), "Edit", {"file_path": DA_1},
                   msg_frente_perdida(DA_1, f"{P}.1", "T-002", "Jos\ufffd")))
    conferir("frente-perdida-u2028-nao-vira-outra-linha",
             barra(ex_dono(tmp, "u28", "Ana\u2028perdida: x"), "Edit", {"file_path": DA_1},
                   msg_frente_perdida(DA_1, f"{P}.1", "T-002", "Ana\u2028perdida: x")))
    # ---- um acento em Latin-1 num arquivo da frente 2 não solta os outros arquivos dela, com o sistema em UTF-8 ----
    bq = novo_projeto(tmp, "bq", {P: plano_md(2, [("T-001", "pendente", "src/types/pedido.ts", 0),
                                                  ("T-002", "pendente", DA_1, 1),
                                                  ("T-003", "pendente", "src/caf@E9@.txt, src/b.txt", 2)])},
                      frente=(P, "1"))
    with open(os.path.join(bq, "docs", "plans", P + ".md"), "rb") as arq:
        texto = arq.read()
    with open(os.path.join(bq, "docs", "plans", P + ".md"), "wb") as arq:
        arq.write(texto.replace(b"@E9@", b"\xe9"))
    git(bq, "commit", "-q", "-am", "acento em Latin-1 no plano")
    conferir("byte-estranho-nao-solta-arquivo-da-outra-frente",
             barra(bq, "Edit", {"file_path": "src/b.txt"},
                   f"src/b.txt é da frente {P}.2 (plano {P}, T-003). Não edite: registre em ## Comunicados → {P}.2,"
                   " no seu arquivo vivo.",
                   amb={**ambiente(bq), "LC_ALL": "C.UTF-8"}))

    # ---- a saída é só 0 ou 2, e trava que falha barra ----
    c0, o0, e0 = chamar(a, "Edit", {"file_path": DA_1}, bruto="isto não é json")
    conferir("entrada-quebrada-barra", c0 == 2 and "a trava falhou" in e0)
    conferir("entrada-que-nao-e-objeto-barra", chamar(a, "Edit", {}, bruto="[1, 2]")[0] == 2)
    conferir("tool-input-que-nao-e-objeto-barra", chamar(a, "Edit", {}, bruto='{"tool_name": "Edit", "tool_input": 3}')[0] == 2)

    q = novo_projeto(tmp, "q", {P: plano_md(2, DOIS_DEVS)}, frente=(P, "1"))
    with open(os.path.join(q, "spec", "_fontes", "verificar-plano.sh"), "w", encoding="utf-8") as arq:
        arq.write("#!/bin/sh\nexit 7\n")
    c1, o1, e1 = chamar(q, "Edit", {"file_path": DA_2})
    conferir("validador-que-falha-barra", c1 == 2 and o1 == "" and "a trava falhou" in e1)
    r = novo_projeto(tmp, "r", {P: plano_md(2, DOIS_DEVS)}, frente=(P, "1"))
    with open(os.path.join(r, "spec", "_fontes", "frentes", "registro.sh"), "w", encoding="utf-8") as arq:
        arq.write("#!/bin/sh\nexit 9\n")
    c2, o2, e2 = chamar(r, "Edit", {"file_path": DA_2})
    conferir("leitura-da-frente-que-falha-barra", c2 == 2 and "a trava falhou" in e2)
    conferir("falha-no-bash-do-subagente-barra",
             chamar(r, "Bash", bash("git commit --no-verify -m x"), agente="pleno")[0] == 2)
    codigos = [c0, c1, c2] + [chamar(a, f, e, agente=ag)[0] for f, e in entradas.items() for ag in (None, "pleno")]
    conferir("saida-so-0-ou-2", set(codigos) == {2} and all(x in (0, 2) for x in codigos))
    todos = [chamar(a, "Edit", {"file_path": DA_1})[0], chamar(a, "Bash", bash("ls"), agente="pleno")[0],
             chamar(a, "Read", {})[0], chamar(g, "Edit", {"file_path": "x"})[0]]
    conferir("saida-so-0-ou-2-no-que-passa", set(todos) == {0})

    # ---- o lançador, com o regra.py no lugar, barra um caso conhecido e repassa o que passa ----
    lancador = os.path.join(a, ".claude", "hooks", "trava-frente.py")
    c3, o3, e3 = chamar(a, "Edit", {"file_path": DA_2}, script=lancador)
    conferir("lancador-com-miolo-barra", c3 == 2 and o3 == "" and MSG_DA_2 in e3)
    conferir("lancador-com-miolo-passa", passa(a, "Edit", {"file_path": DA_1}, script=lancador))
    c4, o4, e4 = chamar(a, "Bash", bash(f"sh spec/_fontes/frentes.sh frente {P} 1"), agente="pleno", script=lancador)
    conferir("lancador-com-miolo-barra-o-bash-do-subagente", c4 == 2 and "sessão do dev" in e4)
    c5, o5, e5 = chamar(g, "Edit", {"file_path": "src/a.ts"}, script=os.path.join(g, ".claude", "hooks", "trava-frente.py"))
    conferir("lancador-com-miolo-sem-plano-passa-em-silencio", c5 == 0 and o5 == "" and e5 == "")

    # O kit sem plano de frentes: nada de barrar, nada na tela (o portão instala o kit em projetos temporários).
    s = os.path.join(tmp, "s")
    os.makedirs(os.path.join(s, ".claude", "hooks"))
    git(tmp, "init", "-q", s)
    conferir("projeto-sem-scripts-passa",
             passa(os.path.realpath(s), "Edit", {"file_path": "src/a.ts"}, script=REGRA)
             and passa(os.path.realpath(s), "Bash", bash("git commit --no-verify -m x"), agente="pleno"))

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"trava-frente: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
