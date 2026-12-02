#!/usr/bin/env python3
"""Harness do trava-escrita.py: alimenta o hook como o PreToolUse alimenta e confere a decisão.

Uso:  python3 .claude/hooks/trava-escrita.test.py   (de qualquer diretório)

Dois sentidos. Dentro de subagente, barra a autoria de conteúdo em arquivo do projeto pelo Bash:
`sed -i`, `perl -i`, e redireção ou `tee` de `cat`, `echo`, `printf` ou heredoc. Deixa passar a
sessão principal, a escrita fora do projeto (scratchpad, /tmp), a leitura, a saída de programa
gravada em arquivo e o comando que o parser não lê. Entrada quebrada barra, como na trava-pleno, e o
hook no settings.json vizinho tem o onFailure "block".
"""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trava-escrita.py")
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


PROJ = os.path.realpath(tempfile.mkdtemp())
os.makedirs(os.path.join(PROJ, "src"))
with open(os.path.join(PROJ, "src", "x.php"), "w") as f:
    f.write("<?php\n")
FORA = os.path.realpath(tempfile.mkdtemp())


def bash(comando, de="pleno", entrada=None, cwd=PROJ, ferramenta="Bash"):
    e = {"hook_event_name": "PreToolUse", "tool_name": ferramenta, "cwd": cwd, "tool_input": {"command": comando}}
    if de:
        e.update(agent_id="a1", agent_type=de)
    env = dict(os.environ, CLAUDE_PROJECT_DIR=PROJ)
    p = subprocess.run([sys.executable, HOOK], input=entrada if entrada is not None else json.dumps(e),
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


def barra(nome, comando, **kw):
    codigo, erro = bash(comando, **kw)
    conferir(f"barra: {nome}", codigo == 2 and "Edit ou Write" in erro)


def passa(nome, comando, **kw):
    codigo, erro = bash(comando, **kw)
    conferir(f"passa: {nome}", codigo == 0 and not erro)


barra("sed -i num arquivo do projeto", "sed -i 's/a/b/' src/x.php")
barra("sed com -i junto de outra flag e -e", "sed -Ei -e 's/a/b/' src/x.php")
barra("sed --in-place", "sed --in-place 's/a/b/' src/x.php")
barra("perl -pi", "perl -pi -e 's/a/b/' src/x.php")
barra("heredoc redirecionado para arquivo do projeto, com apóstrofo no corpo",
      "cat > src/novo.php <<'EOF'\n<?php\necho 'it''s';\nEOF")
barra("heredoc com a redireção depois", "cat <<EOF > src/novo.php\nlinha\nEOF")
barra("echo acrescentando a arquivo do projeto", 'echo "x" >> spec/notas.md')
barra("printf para arquivo do projeto", "printf '%s' x > saida.txt")
barra("caminho absoluto dentro do projeto", f"cat > {PROJ}/src/y.php <<EOF\nx\nEOF")
barra("$CLAUDE_PROJECT_DIR no destino", 'cat > "$CLAUDE_PROJECT_DIR/src/z.php" <<EOF\nx\nEOF')
barra("cd para dentro e redireção relativa", "cd src && cat > w.js <<EOF\nx\nEOF")
barra("tee alimentado por heredoc", "tee src/t.txt <<EOF\nx\nEOF")
barra("tee alimentado por cat", "cat src/x.php | tee src/copia.php")
barra("na segunda linha de um comando de várias", "ls src\nsed -i 's/a/b/' src/x.php")
barra("dentro do mecanico também", "sed -i 's/a/b/' src/x.php", de="mecanico")

passa("sessão principal", "sed -i 's/a/b/' src/x.php", de=None)
passa("sed -i fora do projeto", f"sed -i 's/a/b/' {FORA}/x.txt")
passa("heredoc para o scratchpad", f"cat > {FORA}/nota.md <<'EOF'\nnota\nEOF")
passa("cd para fora e redireção relativa", f"cd {FORA} && cat > n.txt <<EOF\nx\nEOF")
passa("leitura com sed -n", "sed -n '1,20p' src/x.php")
passa("saída de programa gravada no projeto", "npm run build > build.log 2>&1")
passa("saída de teste para o /tmp com 2>&1", "php artisan test > /tmp/saida.txt 2>&1")
passa("descarte em /dev/null", "grep -n x src/x.php > /dev/null")
passa("tee de saída de programa", "npm test | tee teste.log")
passa("pipeline sem escrita", "git log --oneline | head -5")
passa("python que escreve não é adivinhado (limite registrado)", "python3 - <<'EOF'\nopen('a','w').write('x')\nEOF")
passa("comando que o parser não lê", 'echo "aspas sem fim > src/x.php')
passa("outra ferramenta", "sed -i 's/a/b/' src/x.php", ferramenta="Edit")
passa("cp e mv de arquivo", "cp src/x.php src/x2.php && mv src/x2.php src/x3.php")

codigo, erro = bash("", entrada="{quebrado")
conferir("entrada quebrada barra com o motivo", codigo == 2 and "trava-escrita" in erro)
codigo, erro = bash("sed -i 's/a/b/' src/x.php")
conferir("o motivo diz o que fazer e onde o Bash ainda escreve",
         "Edit ou Write" in erro and "scratchpad" in erro and "src/x.php" in erro)

VIZINHO = os.path.join(os.path.dirname(HOOK), "..", "settings.json")
if os.path.exists(VIZINHO):
    with open(VIZINHO, encoding="utf-8") as f:
        ligados = [h for r in json.load(f).get("hooks", {}).get("PreToolUse", []) if r.get("matcher") == "Bash"
                   for h in r.get("hooks", []) if "trava-escrita.py" in h.get("command", "")]
    conferir("o hook está ligado no Bash do settings.json, com onFailure block",
             len(ligados) == 1 and ligados[0].get("onFailure") == "block")

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"trava-escrita: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
