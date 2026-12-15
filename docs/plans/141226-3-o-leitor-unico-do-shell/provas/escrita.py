"""A trava-escrita (subagente gravando arquivo pelo Bash) le as mesmas formas? So o texto vai a trava."""
import json
import os
import subprocess
import sys

H = sys.argv[1]
CASOS = [("controle", "sed -i s/a/b/ src/x.js"), ("continuacao", "sed -i \\\n  s/a/b/ src/x.js"),
         ("continuacao depois da opcao", "sed \\\n  -i s/a/b/ src/x.js"), ("comentario com aspa", "# d'agua\nsed -i s/a/b/ src/x.js"),
         ("atribuicao com $( )", "A=$(date +%s) sed -i s/a/b/ src/x.js"), ("case", "case x in x) sed -i s/a/b/ src/x.js;; esac"),
         ("sh -c", "sh -c 'sed -i s/a/b/ src/x.js'"), ("controle echo >", "echo x > src/x.js"),
         ("echo > em 2 linhas", "echo x \\\n  > src/x.js"), ("inofensivo", "ls src")]
for n, c in CASOS:
    e = {"tool_name": "Bash", "tool_input": {"command": c}, "cwd": os.getcwd(), "agent_id": "a1", "agent_type": "mecanico"}
    p = subprocess.run(["python3", H], input=json.dumps(e), text=True, capture_output=True)
    print(f"{n:30} {'BARRA' if p.returncode == 2 or 'deny' in p.stdout else 'passa'}")
