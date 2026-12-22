#!/usr/bin/env python3
"""Executor da avaliação do agente: repete tarefas já resolvidas num ambiente limpo e dá a nota pelo
resultado, nunca pelo caminho.

Uso (de qualquer diretório):
  python3 avaliar.py conferir <suite> [--casos a,b]
      Prova cada caso sem modelo e sem gasto: o juiz reprova o estado inicial e aprova a solução de
      referência. Caso que falha aqui mede o juiz, não o agente.
  python3 avaliar.py estimar <suite> [--runtime claude,opencode] [--repeticoes 3] [--casos ...] [--anterior r.json]
      O custo da rodada antes de gastar: o teto pelo orçamento dos casos e, com --anterior, o medido.
  python3 avaliar.py rodar <suite> [--runtime ...] [--repeticoes 3] [--casos ...] [--paralelo N]
                       [--modelo M] [--esforco E] [--agente NOME] [--rotulo braco] [--saida r.json] [--manter]
      A rodada paga. Grava o resultado em <suite>/resultados/ (ou --saida) e imprime o veredito. Sai 1 se algum
      caso e runtime não tem o veredito passa.
  python3 avaliar.py comparar <a.json> <b.json>
      Par a par, caso a caso. Sai 0 quando todo caso tem o mesmo veredito nas duas rodadas.

Suíte: <suite>/montar.sh <destino> monta o projeto com git e um commit. Cada <suite>/casos/<id>/ tem
tarefa.md (o prompt), conferir.sh (o juiz), solucao.sh (a referência) e, opcionais, preparar.sh e
caso.json ({"orcamento_usd": 1.5, "tempo_s": 900}). <suite>/suite.json, opcional, fixa o modelo e o
esforço da sessão do Claude Code e traz argumentos extras por runtime:
{"modelo": "opus", "esforco": "xhigh", "claude_args": [...], "opencode_args": [...]}. O juiz e a solução rodam na raiz
do projeto montado, com CASO (pasta do caso) e BASE (commit do estado inicial) no ambiente.

Caso com mais de uma sessão (dois devs, cada um no seu clone): caso.json traz
"sessoes": [{"tarefa": "tarefa.md", "pasta": ""}, {"tarefa": "tarefa-beto.md", "pasta": ".beto"}]. Cada sessão
roda ao mesmo tempo que as outras, na pasta do projeto montado com o sufixo `pasta` (o montar.sh cria a irmã), com
o prompt do arquivo dela: a prova é de dois devs juntos, e uma depois da outra esconderia a corrida. O custo e os turnos somam, e o erro é o da primeira sessão que errou. Sem "sessoes", é uma sessão só, com
tarefa.md na raiz do projeto.

O Claude Code roda sem as configurações do usuário, menos o modelo e o esforço da sessão: valem
--modelo e --esforco (é como se compara um braço com outro), senão os do suite.json, senão os do
~/.claude/settings.json. Os dois vão gravados no resultado.

--agente roda a sessão como um subagente do projeto montado (--agent nos dois runtimes), com o
modelo e o esforço do frontmatter dele: o suite.json e o padrão do usuário não entram, e só --modelo
e --esforco ainda forçam. É como se mede um subagente que a principal não chamaria numa tarefa
pequena (pleno contra mecanico, ou o pleno de hoje contra o com outro teto). Agente que não existe no
projeto montado reprova a execução, em vez de ela cair calada na sessão padrão.

Veredito por caso e runtime: passa (todas as repetições), falha (nenhuma) ou instavel. O custo do
Claude Code é o total_cost_usd do `claude -p`, com teto por --max-budget-usd; o do opencode, e as
chamadas por agente nos dois, vêm do medidor do kit rodado na pasta da execução.

Caso de commit (a tarefa que um commit do projeto já resolveu, repetida do pai dele): ver
manutencao/avaliacao/commit/commit.sh. A suíte fica no projeto, e os scripts chamam os do kit por AVALIACAO_KIT.

AVALIAR_CLAUDE e AVALIAR_OPENCODE trocam o binário de cada runtime (o harness usa runtime falso).
"""

import argparse
import collections
import concurrent.futures
import datetime as dt
import json
import os
import re
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEDIDOR = os.path.join(KIT, "pecas", "claude", "medir-consumo.py")
SEM_PRECO_SAIDA = 3  # o codigo do medidor para modelo sem preco (SEM_PRECO_SAIDA em medir-consumo.py)
ORCAMENTO = 1.5  # US$ por execução, quando o caso não declara
TEMPO = 900  # segundos por execução
# Variáveis da sessão de fora que mudariam o agente de dentro: ele roda como sessão nova
SESSAO_DE_FORA = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT", "CLAUDE_PROJECT_DIR")
GIT = ["git", "-c", "user.name=avaliacao", "-c", "user.email=avaliacao@exemplo.invalid",
       "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]


def carregar_casos(suite, filtro):
    raiz = os.path.join(suite, "casos")
    ids = sorted(d for d in os.listdir(raiz) if os.path.isdir(os.path.join(raiz, d)))
    if filtro:
        pedidos = filtro.split(",")
        falta = sorted(set(pedidos) - set(ids))
        if falta:
            sys.exit(f"caso inexistente: {', '.join(falta)}")
        ids = [i for i in ids if i in pedidos]
    casos = []
    for i in ids:
        d = os.path.join(raiz, i)
        falta = [f for f in ("tarefa.md", "conferir.sh", "solucao.sh") if not os.path.isfile(os.path.join(d, f))]
        if falta:
            sys.exit(f"{i}: falta {', '.join(falta)}")
        cfg_f = os.path.join(d, "caso.json")
        cfg = json.load(open(cfg_f, encoding="utf-8")) if os.path.isfile(cfg_f) else {}
        with open(os.path.join(d, "tarefa.md"), encoding="utf-8") as f:
            tarefa = f.read().strip()
        sessoes = [{"tarefa": tarefa, "pasta": ""}] if "sessoes" not in cfg else [
            {"tarefa": open(os.path.join(d, x["tarefa"]), encoding="utf-8").read().strip(), "pasta": x.get("pasta", "")}
            for x in cfg["sessoes"]]
        casos.append({"id": i, "dir": d, "sessoes": sessoes,
                      "orcamento": float(cfg.get("orcamento_usd", ORCAMENTO)), "tempo": int(cfg.get("tempo_s", TEMPO))})
    if not casos:
        sys.exit(f"nenhum caso em {raiz}")
    return casos


def sh(script, cwd, env=None, args=(), timeout=600):
    """Script da suíte, com AVALIACAO_KIT no ambiente: o caso de commit chama os passos do kit por ele."""
    return subprocess.run(["sh", script, *args], cwd=cwd, env={**os.environ, "AVALIACAO_KIT": KIT, **(env or {})},
                          capture_output=True, text=True, timeout=timeout)


def arquivos(raiz):
    """Todo arquivo do projeto, fora o que o runtime e as ferramentas geram sozinhos (.git, cache do
    Python, dependências que o opencode instala, log de hook): o que o agente criou sai da diferença."""
    vistos = set()
    for d, subs, fs in os.walk(raiz):
        subs[:] = [s for s in subs if s not in (".git", "__pycache__", "node_modules")]
        vistos.update(os.path.relpath(os.path.join(d, f), raiz) for f in fs if not f.endswith(".log"))
    return vistos


def preparar(suite, caso, base_dir, nome):
    """Projeto montado numa pasta nova, com o estado inicial do caso commitado: (destino, BASE)."""
    # Só letra, dígito e "-" no nome: é o que o Claude Code mantém na pasta de transcripts
    dest = os.path.realpath(os.path.join(base_dir, f"aval-{nome}-{secrets.token_hex(3)}"))
    os.makedirs(dest)
    r = sh(os.path.join(suite, "montar.sh"), suite, args=(dest,))
    if r.returncode:
        raise RuntimeError(f"montar.sh falhou: {(r.stderr or r.stdout).strip()[-300:]}")
    prep = os.path.join(caso["dir"], "preparar.sh")
    if os.path.isfile(prep):
        r = sh(prep, dest, {"CASO": caso["dir"]})
        if r.returncode:
            raise RuntimeError(f"preparar.sh falhou: {(r.stderr or r.stdout).strip()[-300:]}")
    subprocess.run(GIT + ["add", "-A"], cwd=dest, check=True, capture_output=True)
    subprocess.run(GIT + ["commit", "-q", "--allow-empty", "-m", "chore: estado do caso"], cwd=dest, check=True,
                   capture_output=True)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=dest, capture_output=True, text=True).stdout.strip()
    return dest, base


def julgar(caso, dest, base):
    """(passou, motivo): o motivo é a última linha do juiz, e o fim da saída dele vai junto para
    explicar a falha depois que a pasta da execução já foi apagada."""
    r = sh(os.path.join(caso["dir"], "conferir.sh"), dest, {"CASO": caso["dir"], "BASE": base})
    linhas = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode == 0 or not linhas:
        return r.returncode == 0, ""
    return False, " | ".join([linhas[-1], *linhas[-12:-1]])[:1500]


def cmd_conferir(a):
    suite = os.path.abspath(a.suite)
    problemas = []
    with tempfile.TemporaryDirectory() as base_dir:
        for caso in carregar_casos(suite, a.casos):
            antes = len(problemas)
            dest, base = preparar(suite, caso, base_dir, caso["id"])
            ok, motivo = julgar(caso, dest, base)
            if ok:
                problemas.append(f"{caso['id']}: o juiz aprova o estado inicial")
            r = sh(os.path.join(caso["dir"], "solucao.sh"), dest, {"CASO": caso["dir"], "BASE": base})
            if r.returncode:
                problemas.append(f"{caso['id']}: a solução de referência saiu {r.returncode}: {r.stderr.strip()[-200:]}")
            ok, motivo = julgar(caso, dest, base)
            if not ok:
                problemas.append(f"{caso['id']}: o juiz reprova a solução de referência ({motivo})")
            print(f"{'ok   ' if len(problemas) == antes else 'FALHA'}  {caso['id']}")
            shutil.rmtree(dest, ignore_errors=True)
    for p in problemas:
        print(f"  {p}")
    print(f"conferir: {len(problemas)} problema(s)")
    return 1 if problemas else 0


def ambiente(caso):
    env = {k: v for k, v in os.environ.items() if k not in SESSAO_DE_FORA}
    env["AVALIACAO_CASO"] = caso["id"]
    return env


def agente_claude(caso, dest, extra, tarefa):
    cmd = [os.environ.get("AVALIAR_CLAUDE", "claude"), "-p", "--output-format", "json",
           "--max-budget-usd", f"{caso['orcamento']:g}", "--setting-sources", "project,local",
           "--strict-mcp-config", "--permission-mode", "bypassPermissions", *extra, tarefa]
    r = subprocess.run(cmd, cwd=dest, env=ambiente(caso), capture_output=True, text=True, timeout=caso["tempo"])
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        o = {}
    erro = o.get("subtype") if o.get("is_error") else None
    if r.returncode and not erro:
        erro = f"saiu {r.returncode}: {r.stderr.strip()[-200:]}"
    # O fim da resposta final: numa falha, diz se o agente errou, desistiu ou devolveu uma pergunta
    return {"custo": o.get("total_cost_usd"), "turnos": o.get("num_turns"), "modelos": sorted(o.get("modelUsage") or {}),
            "resposta": (o.get("result") or "")[-400:], "erro": erro}


def agente_opencode(caso, dest, extra, tarefa):
    cmd = [os.environ.get("AVALIAR_OPENCODE", "opencode"), "run", "--dir", dest, "--auto", *extra, tarefa]
    r = subprocess.run(cmd, cwd=dest, env=ambiente(caso), capture_output=True, text=True, timeout=caso["tempo"])
    return {"custo": None, "turnos": None, "modelos": [],
            "erro": f"saiu {r.returncode}: {r.stderr.strip()[-200:]}" if r.returncode else None}


AGENTES = {"claude": agente_claude, "opencode": agente_opencode}
PASTA_AGENTES = {"claude": ".claude/agents", "opencode": ".opencode/agents"}


def medir(dest, runtime):
    """As métricas do medidor do kit para a pasta da execução: chamadas, delegação, lote e custo.

    O medidor sai 3 quando algum modelo ficou sem preço, mas grava a linha de base inteira: as
    contagens valem. O custo, não: modelo sem preço entra com zero, então o custo do runtime sem
    preço fica ausente (a execução mostra `US$ ?`), nunca 0.00 inventado."""
    r = subprocess.run([sys.executable, MEDIDOR, "--gravar-baseline"], cwd=dest, capture_output=True, text=True)
    if r.returncode not in (0, SEM_PRECO_SAIDA):
        return {}
    try:
        with open(os.path.join(dest, ".claude", "consumo-baseline.json"), encoding="utf-8") as f:
            m = json.load(f)["runtimes"].get(runtime) or {}
    except (OSError, ValueError, KeyError):
        return {}
    chaves = ("chamadas", "pct_delegacao", "pct_lote") + (() if m.get("sem_preco") else ("custo",))
    return {k: m[k] for k in chaves if k in m}


def juntar(saidas):
    """O resultado de um caso com várias sessões: custo e turnos somam, os modelos se juntam, a resposta é a da
    última sessão e o erro, o da primeira que errou."""
    def soma(chave):
        valores = [s[chave] for s in saidas if s.get(chave) is not None]
        return sum(valores) if valores else None
    return {**saidas[-1], "custo": soma("custo"), "turnos": soma("turnos"),
            "modelos": sorted({m for s in saidas for m in s["modelos"]}),
            "erro": next((s["erro"] for s in saidas if s["erro"]), None)}


def pasta_transcripts(dest):
    return os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", dest))


def executar(suite, caso, runtime, rep, extra, base_dir, manter, agente=None):
    e = {"caso": caso["id"], "runtime": runtime, "repeticao": rep}
    dest = None
    try:
        dest, base = preparar(suite, caso, base_dir, f"{caso['id']}-{runtime}-{rep}")
        if agente and not os.path.isfile(os.path.join(dest, PASTA_AGENTES[runtime], agente + ".md")):
            raise RuntimeError(f"agente {agente} nao existe em {PASTA_AGENTES[runtime]}/ do projeto montado")
        antes = arquivos(dest)
        inicio = dt.datetime.now()
        try:
            with concurrent.futures.ThreadPoolExecutor(len(caso["sessoes"])) as pool:
                e.update(juntar(list(pool.map(
                    lambda s: AGENTES[runtime](caso, dest + s["pasta"], extra, s["tarefa"]), caso["sessoes"]))))
        except subprocess.TimeoutExpired:
            e.update({"custo": None, "turnos": None, "modelos": [], "erro": f"tempo esgotado ({caso['tempo']} s)"})
        e["duracao_s"] = round((dt.datetime.now() - inicio).total_seconds(), 1)
        e["arquivos_novos"] = sorted(arquivos(dest) - antes)
        e["passou"], e["motivo"] = julgar(caso, dest, base)
        e["medidor"] = medir(dest, runtime)
        if e["custo"] is None:
            e["custo"] = e["medidor"].get("custo")
    except Exception as erro:  # execução que nem chegou ao agente conta como falha, com o motivo
        e.update({"passou": False, "motivo": f"execucao: {erro}", "custo": e.get("custo"), "erro": str(erro)})
    finally:
        if dest and not manter:
            shutil.rmtree(dest, ignore_errors=True)
            for s in caso["sessoes"]:
                shutil.rmtree(pasta_transcripts(dest + s["pasta"]), ignore_errors=True)
    if manter and dest:
        e["pasta"] = dest
    return e


def veredito(execucoes):
    por = collections.defaultdict(list)
    for e in execucoes:
        por[f"{e['caso']}|{e['runtime']}"].append(e["passou"])
    return {k: "passa" if all(v) else "falha" if not any(v) else "instavel" for k, v in sorted(por.items())}


def custos(execucoes):
    """Custo médio por caso|runtime, só das execuções com custo conhecido."""
    por = collections.defaultdict(list)
    for e in execucoes:
        if e.get("custo") is not None:
            por[f"{e['caso']}|{e['runtime']}"].append(e["custo"])
    return {k: statistics.mean(v) for k, v in por.items()}


def versao(binario):
    try:
        return subprocess.run([binario, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None


def padrao_do_usuario(chave):
    try:
        with open(os.path.expanduser("~/.claude/settings.json"), encoding="utf-8") as f:
            return json.load(f).get(chave)
    except (OSError, ValueError):
        return None


def cmd_rodar(a):
    suite = os.path.abspath(a.suite)
    casos = carregar_casos(suite, a.casos)
    runtimes = a.runtime.split(",")
    cfg_f = os.path.join(suite, "suite.json")
    cfg = json.load(open(cfg_f, encoding="utf-8")) if os.path.isfile(cfg_f) else {}
    if a.agente:  # o frontmatter do agente decide modelo e esforco; so as flags forcam
        sessao = {"agente": a.agente, "modelo": a.modelo, "esforco": a.esforco}
        cfg["opencode_args"] = ["--agent", a.agente, *cfg.get("opencode_args", [])]
    else:
        sessao = {"modelo": a.modelo or cfg.get("modelo") or padrao_do_usuario("model"),
                  "esforco": a.esforco or cfg.get("esforco") or padrao_do_usuario("effortLevel")}
    cfg["claude_args"] = ([*(["--agent", a.agente] if a.agente else []),
                           *(["--model", sessao["modelo"]] if sessao["modelo"] else []),
                           *(["--effort", sessao["esforco"]] if sessao["esforco"] else []), *cfg.get("claude_args", [])])
    kit = subprocess.run(["git", "-C", KIT, "describe", "--always", "--dirty"], capture_output=True, text=True).stdout.strip()
    tarefas = [(c, rt, rep) for c in casos for rt in runtimes for rep in range(1, a.repeticoes + 1)]
    print(f"rodar: {len(tarefas)} execucoes, kit {kit}", flush=True)
    execucoes = []
    base_dir = tempfile.mkdtemp(prefix="avaliacao-")
    with concurrent.futures.ThreadPoolExecutor(a.paralelo) as pool:
        futuros = [pool.submit(executar, suite, c, rt, rep, cfg.get(f"{rt}_args", []), base_dir, a.manter, a.agente)
                   for c, rt, rep in tarefas]
        for fut in concurrent.futures.as_completed(futuros):
            e = fut.result()
            execucoes.append(e)
            custo = f"US$ {e['custo']:.2f}" if e.get("custo") is not None else "US$ ?"
            print(f"  {'passou' if e['passou'] else 'falhou'}  {e['caso']} {e['runtime']} #{e['repeticao']}  {custo}"
                  + (f"  {e['motivo'].split(' | ')[0]}" if not e["passou"] and e.get("motivo") else ""), flush=True)
    if a.manter:
        print(f"pastas mantidas em {base_dir}")
    else:
        shutil.rmtree(base_dir, ignore_errors=True)
    execucoes.sort(key=lambda e: (e["caso"], e["runtime"], e["repeticao"]))
    resultado = {"data": dt.datetime.now().isoformat(timespec="seconds"), "rotulo": a.rotulo, "suite": suite,
                 "kit": kit, "repeticoes": a.repeticoes, "runtimes": runtimes, "sessao_claude": sessao,
                 "versoes": {rt: versao(os.environ.get(f"AVALIAR_{rt.upper()}", rt)) for rt in runtimes},
                 "custo_total": round(sum(e.get("custo") or 0 for e in execucoes), 4),
                 "veredito": veredito(execucoes), "execucoes": execucoes}
    saida = a.saida or os.path.join(suite, "resultados", f"{dt.datetime.now():%Y-%m-%d-%H%M%S}-{a.rotulo}.json")
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(resultado, f, indent=1, ensure_ascii=False)
    resumo(resultado)
    print(f"resultado: {saida}")
    return 0 if all(v == "passa" for v in resultado["veredito"].values()) else 1


def resumo(r):
    passes = collections.defaultdict(list)
    for e in r["execucoes"]:
        passes[f"{e['caso']}|{e['runtime']}"].append(e)
    print(f"{'caso|runtime':40} {'passou':>6}  {'veredito':9} {'US$ medio':>9}  turnos")
    for k, v in r["veredito"].items():
        es = passes[k]
        cs = [e["custo"] for e in es if e.get("custo") is not None]
        ts = [e["turnos"] for e in es if e.get("turnos") is not None]
        print(f"{k:40} {sum(e['passou'] for e in es)}/{len(es):<4}  {v:9} "
              f"{statistics.mean(cs) if cs else 0:9.2f}  {statistics.mean(ts) if ts else '-'}")
    n = collections.Counter(r["veredito"].values())
    print(f"total: US$ {r['custo_total']:.2f} em {len(r['execucoes'])} execucoes | "
          f"passa {n['passa']}, falha {n['falha']}, instavel {n['instavel']}")


def cmd_estimar(a):
    casos = carregar_casos(os.path.abspath(a.suite), a.casos)
    runtimes = a.runtime.split(",")
    n = len(casos) * len(runtimes) * a.repeticoes
    teto = sum(c["orcamento"] for c in casos) * len(runtimes) * a.repeticoes
    print(f"estimar: {n} execucoes ({len(casos)} casos x {len(runtimes)} runtime(s) x {a.repeticoes} repeticoes)")
    print(f"  teto pelo orcamento dos casos: US$ {teto:.2f} (no opencode o orcamento e estimativa, sem corte)")
    if a.anterior:
        with open(a.anterior, encoding="utf-8") as f:
            medio = custos(json.load(f)["execucoes"])
        conhecidos = [medio[f"{c['id']}|{rt}"] for c in casos for rt in runtimes if f"{c['id']}|{rt}" in medio]
        faltam = len(casos) * len(runtimes) - len(conhecidos)
        print(f"  pela rodada anterior: US$ {sum(conhecidos) * a.repeticoes:.2f}"
              + (f" ({faltam} caso|runtime sem medida, fora da conta)" if faltam else ""))
    return 0


def cmd_comparar(a):
    with open(a.a, encoding="utf-8") as f:
        ra = json.load(f)
    with open(a.b, encoding="utf-8") as f:
        rb = json.load(f)
    va, vb = ra["veredito"], rb["veredito"]
    ca, cb = custos(ra["execucoes"]), custos(rb["execucoes"])
    mudou = [k for k in sorted(set(va) | set(vb)) if va.get(k) != vb.get(k)]
    print(f"{'caso|runtime':40} {ra.get('rotulo') or 'a':>9} {rb.get('rotulo') or 'b':>9}  US$ a -> b")
    for k in sorted(set(va) | set(vb)):
        custo = f"{ca[k]:.2f} -> {cb[k]:.2f}" if k in ca and k in cb else "-"
        print(f"{k:40} {va.get(k, '-'):>9} {vb.get(k, '-'):>9}  {custo}{'  MUDOU' if k in mudou else ''}")
    print(f"custo total: US$ {ra['custo_total']:.2f} -> US$ {rb['custo_total']:.2f}")
    print("mesmo veredito" if not mudou else f"veredito mudou em {len(mudou)}: {', '.join(mudou)}")
    return 1 if mudou else 0


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="comando", required=True)
    for nome in ("conferir", "estimar", "rodar"):
        s = sub.add_parser(nome)
        s.add_argument("suite")
        s.add_argument("--casos")
        if nome != "conferir":
            s.add_argument("--runtime", default="claude,opencode")
            s.add_argument("--repeticoes", type=int, default=3)
    sub.choices["estimar"].add_argument("--anterior")
    r = sub.choices["rodar"]
    r.add_argument("--paralelo", type=int, default=1)
    r.add_argument("--modelo", help="modelo da sessao do Claude Code; padrao: o do suite.json, senao o do usuario")
    r.add_argument("--esforco", help="esforco da sessao do Claude Code; padrao: o do suite.json, senao o do usuario")
    r.add_argument("--agente", help="roda a sessao como esse subagente do projeto, com o modelo e o esforco dele")
    r.add_argument("--rotulo", default="rodada")
    r.add_argument("--saida")
    r.add_argument("--manter", action="store_true", help="guarda a pasta e os transcripts de cada execucao")
    c = sub.add_parser("comparar")
    c.add_argument("a")
    c.add_argument("b")
    a = p.parse_args()
    if getattr(a, "runtime", None) and set(a.runtime.split(",")) - set(AGENTES):
        p.error(f"runtime desconhecido: {a.runtime}")
    return {"conferir": cmd_conferir, "estimar": cmd_estimar, "rodar": cmd_rodar, "comparar": cmd_comparar}[a.comando](a)


if __name__ == "__main__":
    sys.exit(main())
