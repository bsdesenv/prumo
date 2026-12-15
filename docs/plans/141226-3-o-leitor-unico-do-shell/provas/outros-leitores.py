#!/usr/bin/env python3
"""Os outros leitores de shell do mesmo arquivo: a leitura de arquivo intocavel, as regras da copia do kit e o
conteudo em varias linhas (SQL, tinker). Nada e executado: so o texto vai a trava."""
import json
import os
import subprocess
import sys
import tempfile

HOOK = sys.argv[1]
KIT = os.path.abspath(os.path.join(os.path.dirname(HOOK), "../../.."))


def trava(comando, cwd):
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": cwd})
    p = subprocess.run(["bash", HOOK], input=entrada, text=True, capture_output=True, cwd=cwd,
                       env=dict(os.environ, SAFETY_NET_LOG=os.devnull))
    return {0: "passa", 2: "BARRA"}.get(p.returncode, p.returncode), p.stderr.splitlines()[1][:90] if p.returncode == 2 else ""


# O arquivo de log da trava e o que a lista do kit tem de intocavel: serve de alvo sem citar segredo.
ALVO = "pecas/claude/hooks/safety-net.log"
CASOS = [
    ("--- arquivo intocavel", None, None),
    ("controle: direto", f"cat {ALVO}", KIT),
    ("continuacao", f"cat \\\n  {ALVO}", KIT),
    ("continuacao com flag", f"grep -n \\\n  x \\\n  {ALVO}", KIT),
    ("atribuicao com aspa", f'A="x\\" y" cat {ALVO}', KIT),
    ("atribuicao com $( )", f"A=$(date +%s) cat {ALVO}", KIT),
    ("sh -c no meio", f"sh -c 'cat {ALVO}' && true", KIT),
    ("sh -c no fim", f"sh -c 'cat {ALVO}'", KIT),
    ("docker exec", f"docker exec app cat {ALVO}", KIT),
    ("if/then", f"if true; then cat {ALVO}; fi", KIT),
    ("aspa solta no comentario", f"# d'agua\ncat {ALVO}", KIT),
    ("case", f"case x in x) cat {ALVO};; esac", KIT),
    ("heredoc com aspa solta antes", f"cat > /dev/null <<EOF\nd'agua\nEOF\ncat {ALVO}", KIT),
    ("--- regras da copia do kit", None, None),
    ("controle: --no-verify", "git commit -m x --no-verify", KIT),
    ("continuacao", "git commit -m x \\\n  --no-verify", KIT),
    ("continuacao depois do git", "git \\\n  commit -m x --no-verify", KIT),
    ("atribuicao com $( )", "A=$(date +%s) git commit -m x --no-verify", KIT),
    ("sh -c no meio", "sh -c 'git commit -m x --no-verify' && true", KIT),
    ("aspa solta no comentario", "# d'agua\ngit commit -m x --no-verify", KIT),
    ("heredoc com aspa solta", "git commit --no-verify -F - <<EOF\nd'agua\nEOF", KIT),
    ("redirecao antes", ">/dev/null git commit -m x --no-verify", KIT),
    ("if/then", "if true; then git commit -m x --no-verify; fi", KIT),
    ("case", "case x in x) git commit -m x --no-verify;; esac", KIT),
    ("--- conteudo em varias linhas", None, None),
    ("controle: alter drop", 'psql -c "ALTER TABLE u DROP COLUMN cpf"', "/tmp"),
    ("alter / drop em 2 linhas", 'psql -c "\nALTER TABLE u\n  DROP COLUMN cpf;\n"', "/tmp"),
    ("drop / table em 2 linhas", 'psql -c "DROP\nTABLE u"', "/tmp"),
    ("delete / from em 2 linhas", 'psql -c "DELETE\nFROM u"', "/tmp"),
    ("heredoc alter / drop", "psql <<EOF\nALTER TABLE u\n  DROP COLUMN cpf;\nEOF", "/tmp"),
    ("heredoc delete / from", "psql <<EOF\nDELETE\nFROM u;\nEOF", "/tmp"),
    ("heredoc drop table na linha", "psql <<EOF\nDROP TABLE u;\nEOF", "/tmp"),
    ("comentario sql no meio", 'psql -c "DROP /* x */ TABLE u"', "/tmp"),
    ("--- o texto inteiro, e nao o comando", None, None),
    ("force escondido pelo lease", "git push --force-with-lease origin a && git push --force origin main", "/tmp"),
    ("force junto do lease", "git push --force-with-lease --force origin main", "/tmp"),
    ("lease citado num echo", "echo force-with-lease; git push --force origin main", "/tmp"),
    ("--- falso positivo", None, None),
    ("grep com | nas aspas", 'grep -n -E "safety|rm -rf" x.md | head', "/tmp"),
    ("grep simples", 'grep -n "rm -rf" x.md', "/tmp"),
    ("rg em pipe", 'rg "git reset --hard" docs | head', "/tmp"),
    ("git rm -rf", "git rm -rf pasta", "/tmp"),
]
for nome, c, cwd in CASOS:
    if c is None:
        print(nome)
        continue
    r, m = trava(c, cwd)
    print(f"  {nome:34} {r:6} {m}")
