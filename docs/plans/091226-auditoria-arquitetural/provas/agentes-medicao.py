#!/usr/bin/env python3
"""Prova pratica das correções de agentes, medição e avisos (auditoria 091226). Só imprime contagens.

Uso, da raiz do projeto cujas transcrições se medem:  python3 agentes-medicao.py <raiz-do-kit> [<pasta-congelada>]
A pasta congelada guarda uma cópia da transcrição mais recente (criada na 1ª vez) para o antes e o depois medirem os mesmos eventos.
O kit é o principal (antes) ou o clone com as correções (depois). Nada é gravado fora de diretórios temporários.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

KIT = os.path.abspath(sys.argv[1])
PROJ = os.getcwd()
PY = sys.executable
HOOKS = os.path.join(KIT, "pecas", "claude", "hooks")
SLUG = re.sub(r"[^A-Za-z0-9]", "-", PROJ)
TRANSCR = os.path.expanduser("~/.claude/projects/" + SLUG)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ler(rel):
    try:
        return open(os.path.join(KIT, rel), encoding="utf-8").read()
    except OSError:
        return ""


print("== A. orcamento dos executores")
tem = {}
for rt in ("claude", "opencode"):
    for n in ("levantamento", "mecanico", "pleno", "etapa", "condutor", "juiz-forte", "juiz-medio"):
        t = ler(f"pecas/{rt}/agents/{n}.md")
        if t:
            tem[f"{rt}/{n}"] = "Orçamento" in t
print("agentes gerados com a regra de orçamento:", sum(tem.values()), "de", len(tem), "|",
      "sem a regra:", ",".join(k for k, v in tem.items() if not v) or "nenhum")
print("modelo de prompt da SKILL pede `Orçamento:`:", "`Orçamento:`" in ler("pecas/spec/SKILL.md"))
rot = ler("pecas/spec/templates/roteamento.md")
print("roteamento diz que o teto devolve trabalho parcial:", "devolve trabalho parcial" in rot)
g = sh([PY, os.path.join(KIT, "manutencao", "gerar-agentes.py"), "--verificar"], cwd=KIT)
print("gerar-agentes --verificar: rc", g.returncode)
ta = sh([PY, os.path.join(KIT, "tests", "agentes.test.py")], cwd=KIT)
print("tests/agentes.test.py: rc", ta.returncode, "|", (ta.stdout.strip().splitlines() or [""])[-1])

print("== B. a busca que passa")
corpos = [f"pecas/{rt}/agents/{n}.md" for rt in ("claude", "opencode") for n in ("levantamento", "mecanico", "pleno", "etapa", "condutor")]
corpos = [c for c in corpos if ler(c)]
print("corpos com `git grep -n` e --exclude-dir=.claude:", sum("git grep -n" in ler(c) and "--exclude-dir=.claude" in ler(c) for c in corpos), "de", len(corpos))
print("bytes de pecas/spec/templates/operacao-barata.md:", len(ler("pecas/spec/templates/operacao-barata.md").encode()))
tmp = tempfile.mkdtemp(prefix="am-")
kit = os.path.join(tmp, "kit")
shutil.copytree(KIT, kit)
if sh(["git", "status", "--porcelain"], cwd=kit).stdout.strip():  # o instalar recusa kit sujo: fixture efêmero, na cópia
    sh(["git", "add", "-A"], cwd=kit)
    sh(["git", "-c", "user.name=h", "-c", "user.email=h@h", "commit", "-qm", "fixture"], cwd=kit)
proj = os.path.join(tmp, "proj")
os.makedirs(proj)
sh(["git", "init", "-q"], cwd=proj)
ins = sh([PY, os.path.join(kit, "instalar.py"), "--projeto", proj, "--runtimes", "claude", "--recomendado", "--sem-perguntas"], cwd=proj)
hook = os.path.join(proj, ".claude", "hooks", "safety-net.sh")
print("instalar.py: rc", ins.returncode, "| hook instalado:", os.path.isfile(hook))
if os.path.isfile(hook):
    open(os.path.join(proj, ".claude", "hooks", "safety-net.log"), "w", encoding="utf-8").close()
    for c in ("grep -rn x .", "git grep -n x", "grep -rn --exclude-dir=.claude x .", "grep -rn x src"):
        ev = json.dumps({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": proj})
        r = sh(["sh", hook], input=ev, env={**os.environ, "CLAUDE_PROJECT_DIR": proj, "SAFETY_NET_LOG": os.path.join(tmp, "sn.log")})
        print(f"  hook com `{c}`:", "barra" if r.returncode == 2 else "passa", f"(rc {r.returncode})")

print("== C. medicao de skill (14 dias)")
mc = sh([PY, os.path.join(KIT, "pecas", "claude", "medir-consumo.py"), "--dias", "14"], cwd=PROJ)
sk = [l for l in mc.stdout.splitlines() if l.startswith("SKILLS")]
print("medir-consumo: rc", mc.returncode, "| linha SKILLS:", sk[0] if sk else "ausente")
print("medir-consumo: linhas LOTE e DELEGACAO presentes:", any(l.startswith("LOTE") for l in mc.stdout.splitlines()),
      any(l.startswith("DELEGACAO") for l in mc.stdout.splitlines()))
# conferência independente do medidor: cada tool_use Skill por id, por skill e por quem
nome_skill = (re.search(r"^name: (\S+)", ler("pecas/spec/SKILL.md"), re.M) or [0, "?"])[1]
cont, lidas_skill_md = {}, {}
for fp in glob.glob(os.path.join(TRANSCR, "**", "*.jsonl"), recursive=True):
    meta = fp[:-6] + ".meta.json"
    if os.sep + "subagents" + os.sep in fp:
        try:
            tipo = json.load(open(meta, encoding="utf-8")).get("agentType") or "outros"
        except (OSError, ValueError):
            tipo = "outros"
        quem = tipo if tipo in ("etapa", "condutor") else "outros"
    else:
        quem = "sessao"
    vistos = set()
    for l in open(fp, encoding="utf-8", errors="replace"):
        if '"tool_use"' not in l:
            continue
        try:
            o = json.loads(l)
        except ValueError:
            continue
        c = (o.get("message") or {}).get("content") if isinstance(o.get("message"), dict) else None
        for b in c if isinstance(c, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b["id"] not in vistos:
                vistos.add(b["id"])
                if b.get("name") == "Skill":
                    k = (b.get("input") or {}).get("skill") or "?"
                    cont.setdefault(k, {}).setdefault(quem, 0)
                    cont[k][quem] += 1
                elif b.get("name") == "Read" and str((b.get("input") or {}).get("file_path", "")).endswith("SKILL.md"):
                    lidas_skill_md[quem] = lidas_skill_md.get(quem, 0) + 1
print("contagem independente (Skill, historico inteiro das transcricoes):",
      {k: v for k, v in cont.items()} or "nenhuma", "| total:", sum(sum(v.values()) for v in cont.values()))
print("Read de arquivo SKILL.md por quem (outra via de carregar skill):", lidas_skill_md or "nenhum")
b = len(ler("pecas/spec/SKILL.md").encode())
vezes = sum(cont.get(nome_skill, {}).values())
print(f"peso estimado da skill do kit ({nome_skill}): {b} bytes x {vezes} cargas pelo Skill = {b * vezes} bytes (estimativa, sem Read)")

print("== D. avisos, sobre a transcricao mais recente da sessao")
principais = sorted(glob.glob(os.path.join(TRANSCR, "*.jsonl")), key=os.path.getmtime)
fp = principais[-1] if principais else None
if fp and len(sys.argv) > 2:
    cong = os.path.abspath(sys.argv[2])
    if not os.path.isdir(cong):
        os.makedirs(cong)
        shutil.copy(fp, cong)
        if os.path.isdir(fp[:-6]):
            shutil.copytree(fp[:-6], os.path.join(cong, os.path.basename(fp)[:-6]))
    fp = os.path.join(cong, os.path.basename(fp))
if fp:
    linhas = [json.loads(l) for l in open(fp, encoding="utf-8", errors="replace") if l.strip().startswith("{")]
    # (a) aviso-contexto, UserPromptSubmit: um evento por pedido do usuario e por notificacao de tarefa
    def texto_de(o):
        c = (o.get("message") or {}).get("content")
        if isinstance(c, str):
            return c
        if isinstance(c, list) and not any(isinstance(i, dict) and i.get("type") == "tool_result" for i in c):
            return "".join(i.get("text") or "" for i in c if isinstance(i, dict) and i.get("type") == "text")
        return None
    eventos = [(i, texto_de(o)) for i, o in enumerate(linhas)
               if o.get("type") == "user" and not o.get("isSidechain") and not o.get("isMeta") and texto_de(o)]
    ctxdir = tempfile.mkdtemp(prefix="am-ctx-")
    inj = {"notificacao": [0, 0], "pedido": [0, 0]}  # [eventos, com injecao]
    for n, (i, txt) in enumerate(eventos):
        pref = os.path.join(ctxdir, "t.jsonl")
        with open(pref, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(x, ensure_ascii=False) for x in linhas[:i]) + "\n")
        ev = {"session_id": f"s{n}", "hook_event_name": "UserPromptSubmit", "transcript_path": pref, "cwd": ctxdir, "prompt": txt}
        r = sh([PY, os.path.join(HOOKS, "aviso-contexto.py")], input=json.dumps(ev), env={**os.environ, "TMPDIR": ctxdir})
        tipo = "notificacao" if txt.startswith("<task-notification>") else "pedido"
        inj[tipo][0] += 1
        inj[tipo][1] += "additionalContext" in r.stdout
    print("aviso-contexto UserPromptSubmit: notificacoes de segundo plano: eventos", inj["notificacao"][0],
          "com injecao", inj["notificacao"][1], "| pedidos reais: eventos", inj["pedido"][0], "com injecao", inj["pedido"][1])

    # (b) aviso-lote: respostas com ferramenta, por fluxo (principal e subagentes de cada sessao, agentes separados)
    def fluxo(path):
        resp, vistos = {}, set()
        for l in open(path, encoding="utf-8", errors="replace"):
            if '"tool_use"' not in l:
                continue
            try:
                o = json.loads(l)
            except ValueError:
                continue
            if o.get("type") != "assistant" or "timestamp" not in o:
                continue
            m = o.get("message") or {}
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b["id"] not in vistos:
                    vistos.add(b["id"])
                    resp.setdefault(m.get("id"), []).append(b["name"])
        return list(resp.values())

    base = fp[:-6]
    fluxos = {"principal": [fluxo(fp)]}
    fluxos["subagentes"] = [fluxo(p) for p in sorted(glob.glob(os.path.join(base, "subagents", "*.jsonl")))]
    NEUTRAS = {"ToolSearch", "ReadNotifications", "SendMessage"}

    def classe(nomes):
        s = set(nomes)
        if s & NEUTRAS:
            return "com neutra"
        if s <= {"Bash"}:
            return "so Bash"
        if s & {"Write", "Edit"}:
            return "com Write/Edit"
        return "outras"

    def simular(fl, regra):
        """Réplica da conta do hook; `regra` decide o que não conta. Devolve (disparos, classes)."""
        disp, cls, seg, ult = 0, {}, [], None
        for r in fl:
            neutra = len(r) == 1 and r[0] in NEUTRAS
            apos_escrita = len(r) == 1 and ult is not None and set(ult) <= {"Write", "Edit"} and regra == "neutras+escrita"
            ult = r
            if regra != "atual" and neutra or apos_escrita:
                continue
            seg = seg + [r[0]] if len(r) == 1 else []
            if seg and len(seg) % 3 == 0:
                disp += 1
                c = classe(seg[-3:])
                cls[c] = cls.get(c, 0) + 1
        return disp, cls

    for grupo, fls in fluxos.items():
        n_resp = sum(len(f) for f in fls)
        res = {}
        for regra in ("atual", "neutras", "neutras+escrita"):
            tot, cl = 0, {}
            for f in fls:
                d, c = simular(f, regra)
                tot += d
                for k, v in c.items():
                    cl[k] = cl.get(k, 0) + v
            res[regra] = (tot, cl)
        # o hook de verdade, pelo mesmo fluxo
        tmpl = tempfile.mkdtemp(prefix="am-lote-")
        real = 0
        for k, f in enumerate(fls):
            for r in f:
                ev = {"session_id": f"{grupo}", "hook_event_name": "PostToolBatch", "agent_id": f"a{k}",
                      "tool_calls": [{"tool_name": n, "tool_input": {}, "tool_use_id": str(j)} for j, n in enumerate(r)]}
                p = sh([PY, os.path.join(HOOKS, "aviso-lote.py")], input=json.dumps(ev), env={**os.environ, "TMPDIR": tmpl})
                real += "respostas seguidas" in p.stdout
        print(f"aviso-lote [{grupo}]: fluxos {len(fls)}, respostas com ferramenta {n_resp} | disparos do hook instalado no kit: {real}")
        for regra, (tot, cl) in res.items():
            print(f"  replica regra '{regra}': {tot} disparos | por composicao da sequencia: {cl}")
else:
    print("sem transcricao")
shutil.rmtree(tmp, ignore_errors=True)
