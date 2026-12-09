#!/usr/bin/env python3
"""Prova pelo caminho do usuário: o pacote do npm instala, atualiza e remove, ANTES e DEPOIS.

Uso:
  python3 -I pacote.py rodar <kit> <saida> <pub> [--fixtures]   mede um kit (clone do prumo)
  python3 -I pacote.py comparar <saida-antes> <saida-depois>      compara duas medições

`rodar` faz o `npm pack` do kit (com o prepack), e, para cada runtime (claude, opencode e os dois) e perfil
(mínimo, o do tests/atualizacao-pacote.test.sh; recomendado, o do usuário que aceita o padrão), monta
três projetos: um nasce pelo pacote novo; dois nascem pelas versões publicadas em <pub> (1.4.1 e 1.5.1)
e sobem pelo `atualizar` do pacote novo. Em cada um: os códigos de saída, a árvore (caminho e sha256,
fora o .git), a config local do git, o hook do safety-net chamado como o settings.json o chama (um
caso que barra e um que passa), os testes instalados (com --fixtures) e, por fim, o `remover`, com o que
sobra comparado ao projeto de antes da instalação. A rede é só a do npm: nenhuma, porque tudo é
--offline sobre tarballs locais.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

RUNTIMES = ("claude", "opencode", "claude,opencode")
PERFIS = {"minimo": ["--ignorar", "nao", "--trava", "nao", "--sem-perguntas"],
          "recomendado": ["--recomendado", "--sem-perguntas"]}
CASOS_HOOK = (("barra", "rm -rf ~/x"), ("barra", "cat .env"), ("passa", "ls -la"))


def ambiente(t):
    env = {k: v for k, v in os.environ.items()
           if k not in ("PRUMO", "PRUMO_SO_PADROES", "GITHUB_ACTIONS", "GITHUB_EVENT_NAME", "CLAUDE_PROJECT_DIR")}
    env.update(HOME=os.path.join(t, "home"), GIT_CONFIG_GLOBAL=os.path.join(t, "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               npm_config_cache=os.path.join(t, "cache"), npm_config_userconfig=os.path.join(t, "npmrc"),
               npm_config_update_notifier="false", npm_config_audit="false", npm_config_fund="false",
               npm_config_loglevel="error", GIT_AUTHOR_NAME="prova", GIT_AUTHOR_EMAIL="prova@exemplo.invalid",
               GIT_COMMITTER_NAME="prova", GIT_COMMITTER_EMAIL="prova@exemplo.invalid")
    os.makedirs(env["HOME"], exist_ok=True)
    open(env["npm_config_userconfig"], "a", encoding="utf-8").close()
    # A lista de termos é inventada e vem só da configuração isolada, como no tests/atualizacao-pacote.test.sh.
    with open(os.path.join(t, "termos-proibidos"), "w", encoding="utf-8") as f:
        f.write("termo-de-teste\n")
    subprocess.run(["git", "config", "--global", "prumo.termos", os.path.join(t, "termos-proibidos")], env=env, check=True)
    return env


def run(cmd, cwd, env, entrada=None, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, env=env, input=entrada, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def normalizar(texto, t):
    texto = texto.replace(t, "<T>")
    texto = re.sub(r"\d{4}-\d{2}-\d{2}[T_ -]?\d{2}[:h-]?\d{2}([:m-]?\d{2})?", "<DATA>", texto)
    texto = re.sub(r"\b\d{8}-\d{6}\b|\b\d{14}\b", "<DATA>", texto)
    texto = re.sub(r"\d+(\.\d+)? ?(ms|s)\b", "<TEMPO>", texto)
    # a pasta temporária volta como slug na memória do runtime (~/.claude/projects/-tmp-...-pacote-xxxxxxxx-...)
    texto = re.sub(r"pacote[.-][A-Za-z0-9_]{8}", "pacote.<X>", texto)
    return texto


def arvore(p):
    itens = {}
    for base, pastas, arquivos in os.walk(p):
        pastas[:] = sorted(x for x in pastas if not (base == p and x == ".git") and x != "__pycache__")
        for a in sorted(arquivos):
            c = os.path.join(base, a)
            rel = os.path.relpath(c, p)
            if os.path.islink(c):
                itens[rel] = "link:" + os.readlink(c)
            else:
                with open(c, "rb") as f:
                    itens[rel] = hashlib.sha256(f.read()).hexdigest()[:16] + (" x" if os.access(c, os.X_OK) else "")
    return itens


def git_local(p, env):
    _, saida = run(["git", "config", "--local", "--list"], p, env)
    return sorted(l for l in saida.splitlines() if not l.startswith(("core.repositoryformatversion", "core.filemode",
                                                                       "core.bare", "core.logallrefupdates")))


def hook_como_o_runtime(p, env):
    """Chama os PreToolUse de Bash do settings.json instalado, como o Claude Code: comando do settings, JSON no stdin."""
    caminho = os.path.join(p, ".claude", "settings.json")
    if not os.path.exists(caminho):
        return "sem settings.json"
    with open(caminho, encoding="utf-8") as f:
        cfg = json.load(f)
    comandos = [h["command"] for g in cfg.get("hooks", {}).get("PreToolUse", [])
                if re.search(g.get("matcher", ".*"), "Bash") for h in g.get("hooks", [])]
    if not comandos:
        return "sem hook de Bash"
    e = dict(env, CLAUDE_PROJECT_DIR=p, SAFETY_NET_LOG=os.path.join(p, "..", os.path.basename(p) + ".log"))
    resultado = []
    for esperado, cmd in CASOS_HOOK:
        entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": p, "session_id": "prova",
                              "hook_event_name": "PreToolUse"})
        codigos = [run(["sh", "-c", c], p, e, entrada=entrada, timeout=60)[0] for c in comandos]
        obtido = "barra" if 2 in codigos else ("passa" if all(x == 0 for x in codigos) else "erro%s" % codigos)
        resultado.append("%s:%s%s" % (cmd, obtido, "" if obtido == esperado else " (ESPERADO %s)" % esperado))
    return "; ".join(resultado)


def testes_instalados(p, env):
    r = []
    for teste, cmd in ((".claude/hooks/safety-net.test.sh", "sh"), (".opencode/plugins/safety-net.test.mjs", "node")):
        if os.path.exists(os.path.join(p, teste)):
            rc, out = run([cmd, teste], p, dict(env, CLAUDE_PROJECT_DIR=p), timeout=1800)
            ultima = [l for l in out.splitlines() if l.strip()][-1:] or [""]
            r.append("%s rc=%d %s" % (teste, rc, ultima[0][:100]))
    return r


def rodar(kit, saida, pub, fixtures):
    os.makedirs(saida, exist_ok=True)
    t = tempfile.mkdtemp(prefix="pacote.", dir=os.path.dirname(os.path.abspath(saida)))
    env = ambiente(t)
    rc, out = run(["npm", "pack", "--ignore-scripts=false", "--pack-destination", t], kit, env)
    if rc != 0:
        sys.exit("npm pack falhou: " + out[-500:])
    novo = os.path.join(t, out.strip().splitlines()[-1].strip())
    origens = {"novo": novo}
    for v in ("1.4.1", "1.5.1"):
        # o tarball baixado com `npm pack <pacote>@<versao>` na pasta pub: <escopo>-prumo-<versao>.tgz
        achados = sorted(f for f in os.listdir(pub) if f.endswith("-prumo-%s.tgz" % v))
        if not achados:
            sys.exit("falta o tarball da %s em %s" % (v, pub))
        origens[v] = os.path.join(pub, achados[0])
    resumo = {}
    for perfil, flags in PERFIS.items():
        for rt in RUNTIMES:
            for nome, tar in origens.items():
                cen = "%s|%s|%s" % (perfil, rt, nome)
                p = os.path.join(t, "p-%s-%s-%s" % (perfil, rt.replace(",", "+"), nome))
                os.makedirs(p)
                run(["git", "init", "-q"], p, env)
                with open(os.path.join(p, "README.md"), "w", encoding="utf-8") as f:
                    f.write("# projeto simulado\n")
                run(["git", "add", "-A"], p, env)
                run(["git", "commit", "-qm", "inicio"], p, env)
                antes, cfg_antes = arvore(p), git_local(p, env)
                log = []
                rc, o = run(["npm", "exec", "--offline", "--yes", "--package=" + tar, "--", "prumo", "instalar",
                             "--projeto", p, "--runtimes", rt] + flags, t, env)
                passos = {"instalar": rc}
                log.append("## instalar (%s) rc=%d\n%s" % (nome, rc, o))
                if nome != "novo":
                    for passo, extra in (("diagnostico", []), ("aplicar", ["--aplicar"]), ("diagnostico-depois", [])):
                        rc, o = run(["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "atualizar",
                                     "--projeto", p] + extra, t, env)
                        passos[passo] = rc
                        log.append("## atualizar %s rc=%d\n%s" % (passo, rc, o))
                instalada = arvore(p)
                item = {"passos": passos, "arquivos": len(instalada),
                        "arvore_sha": hashlib.sha256(json.dumps(instalada, sort_keys=True).encode()).hexdigest()[:16],
                        "git_local": git_local(p, env), "hook": hook_como_o_runtime(p, env)}
                if fixtures and perfil == "recomendado" and nome in ("novo", "1.4.1") and rt == "claude,opencode":
                    item["testes_instalados"] = testes_instalados(p, env)
                rc, o = run(["npm", "exec", "--offline", "--yes", "--package=" + novo, "--", "prumo", "remover",
                             "--projeto", p, "--sem-perguntas"], t, env)
                passos["remover"] = rc
                log.append("## remover rc=%d\n%s" % (rc, o))
                depois = arvore(p)
                item["sobra_apos_remover"] = sorted(set(depois.items()) ^ set(antes.items()))
                item["git_local_apos_remover"] = sorted(set(git_local(p, env)) ^ set(cfg_antes))
                resumo[cen] = item
                with open(os.path.join(saida, cen.replace("|", "_").replace(",", "+") + ".arvore.json"), "w", encoding="utf-8") as f:
                    json.dump(instalada, f, indent=0, sort_keys=True)
                with open(os.path.join(saida, cen.replace("|", "_").replace(",", "+") + ".log"), "w", encoding="utf-8") as f:
                    f.write(normalizar("\n".join(log), t))
                print("%-40s %s arquivos=%d sobra=%d hook=%s" % (cen, passos, len(instalada), len(item["sobra_apos_remover"]),
                                                                item["hook"].count("ESPERADO") or "ok"), flush=True)
    with open(os.path.join(saida, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, indent=1, sort_keys=True)


def comparar(a, b):
    ra, rb = (json.load(open(os.path.join(x, "resumo.json"), encoding="utf-8")) for x in (a, b))
    iguais = 0
    for cen in sorted(set(ra) | set(rb)):
        x, y = ra.get(cen), rb.get(cen)
        if x is None or y is None:
            print("so num lado:", cen)
            continue
        dif = [k for k in sorted(set(x) | set(y)) if x.get(k) != y.get(k)]
        base = cen.replace("|", "_").replace(",", "+")
        log_igual = (normalizar(open(os.path.join(a, base + ".log"), encoding="utf-8").read(), "<T>")
                     == normalizar(open(os.path.join(b, base + ".log"), encoding="utf-8").read(), "<T>"))
        if not dif and log_igual:
            iguais += 1
            continue
        print("== %s: difere em %s%s" % (cen, dif, "" if log_igual else " + saída"))
        if "arvore_sha" in dif:
            ta, tb = (json.load(open(os.path.join(z, base + ".arvore.json"), encoding="utf-8")) for z in (a, b))
            for arq in sorted(set(ta) | set(tb)):
                if ta.get(arq) != tb.get(arq):
                    print("   arquivo %s: %s -> %s" % (arq, ta.get(arq), tb.get(arq)))
        for k in dif:
            if k not in ("arvore_sha", "arquivos"):
                print("   %s: %s -> %s" % (k, x.get(k), y.get(k)))
    print("cenarios iguais byte a byte (codigos, arvore, saida, hook, remover): %d de %d" % (iguais, len(set(ra) | set(rb))))


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "rodar":
        rodar(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4]), "--fixtures" in sys.argv)
    elif len(sys.argv) == 4 and sys.argv[1] == "comparar":
        comparar(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
