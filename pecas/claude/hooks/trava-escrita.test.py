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

# Plano 051226-2, D8: o interpretador com código na linha, a saída dele e o bash -c, sh -c e eval. Só soma.
barra("python3 -c que abre arquivo do projeto para escrita", """python3 -c "open('src/n.txt', 'w').write('x')" """)
barra("python3 -c com mode= por palavra-chave e acrescentando", """python3 -c "open('src/n.txt', mode='a').write('x')" """)
barra("python3 -c com Path.write_text", """python3 -c "import pathlib; pathlib.Path('src/p.txt').write_text('x')" """)
barra("python3 -c com caminho absoluto no projeto", f"""python3 -c "open('{PROJ}/src/a.txt', 'w')" """)
barra("node -e com fs.writeFileSync", """node -e "require('fs').writeFileSync('src/n.txt', 'x')" """)
barra("node -e com fs.appendFileSync", """node -e "require('fs').appendFileSync('src/n.txt', 'x')" """)
barra("perl -e com open de escrita em três argumentos", """perl -e 'open(my $f, ">", "src/n.txt"); print $f "x"'""")
barra("perl -e com open de escrita em dois argumentos", """perl -e 'open(F, ">src/n.txt"); print F "x"'""")
barra("ruby -e com File.write", """ruby -e "File.write('src/n.txt', 'x')" """)
barra("ruby -e com File.open de escrita", """ruby -e "File.open('src/n.txt', 'w') { |f| f.write('x') }" """)
barra("python3 -c depois de cd para dentro do projeto", """cd src && python3 -c "open('w.py', 'w').write('x')" """)
barra("saída de python3 -c redirecionada para o projeto", "python3 -c 'print(1)' > saida.txt")
barra("saída de node -e redirecionada para o projeto", "node -e 'console.log(1)' >> saida.txt")
barra("saída de perl -e redirecionada para o projeto", "perl -e 'print 1' > saida.txt")
barra("saída de ruby -e redirecionada para o projeto", "ruby -e 'puts 1' > saida.txt")
barra("python3 -c com o caminho por file=", """python3 -c "open(file='src/n.txt', mode='w')" """)
barra("python3 -c com file= e o modo em segundo lugar", """python3 -c "open(file='src/n.txt', mode='a').write('x')" """)
barra("node --eval= com fs.writeFileSync", """node --eval="require('fs').writeFileSync('src/n.txt','x')" """)
barra("node --print= com fs.writeFileSync", """node --print="require('fs').writeFileSync('src/n.txt','x')" """)
barra("saída de node --eval= redirecionada para o projeto", """node --eval="console.log(1)" > saida.txt""")
barra("bash -c com sed -i dentro", """bash -c "sed -i 's/a/b/' src/x.php" """)
barra("sh -c com redireção de echo dentro", """sh -c 'echo x > src/n.txt'""")
barra("bash -lc com python3 -c que escreve dentro", """bash -lc "python3 -c \\"open('src/n.txt', 'w')\\"" """)
barra("eval com redireção de echo dentro", """eval "echo x > src/n.txt" """)
barra("eval com sed -i dentro, sem aspas", "eval sed -i 's/a/b/' src/x.php")

passa("python3 -c que só lê arquivo do projeto", """python3 -c "print(open('src/x.php').read())" """)
passa("python3 -c que escreve fora do projeto", f"""python3 -c "open('{FORA}/n.txt', 'w').write('x')" """)
passa("python3 -c com o caminho numa variável (não se resolve)", """python3 -c "import sys; open(sys.argv[1], 'w')" src/n.txt""")
passa("python3 -c sem escrita", """python3 -c "print(1)" """)
passa("python3 -c que lê por file=", """python3 -c "print(open(file='src/x.php').read())" """)
passa("python3 -c com file= que escreve fora do projeto", f"""python3 -c "open(file='{FORA}/n.txt', mode='w')" """)
passa("node --eval= sem escrita", """node --eval="console.log(1)" """)
passa("node --eval= que escreve fora do projeto", f"""node --eval="require('fs').writeFileSync('{FORA}/n.txt','x')" """)
passa("node --version", "node --version")
passa("python3 -c com sintaxe que o ast não lê", """python3 -c "open('src/n.txt', 'w'" """)
passa("node -e sem escrita", """node -e "console.log(require('fs').readFileSync('src/x.php', 'utf8'))" """)
passa("perl -e que só lê", """perl -e 'open(F, "<src/x.php"); print <F>'""")
passa("ruby -e que só lê", """ruby -e "puts File.read('src/x.php')" """)
passa("node -e que escreve fora do projeto", f"""node -e "require('fs').writeFileSync('{FORA}/n.txt', 'x')" """)
passa("saída de python3 -c para o scratchpad", f"python3 -c 'print(1)' > {FORA}/saida.txt")
passa("python3 -c sem redireção e com 2>&1 para o /tmp", "python3 -c 'print(1)' > /tmp/saida.txt 2>&1")
passa("bash -c sem escrita", """bash -c "ls src && git log --oneline" """)
passa("sh -c que escreve fora do projeto", f"""sh -c 'echo x > {FORA}/n.txt'""")
passa("eval sem escrita", 'eval "ls src"')
passa("bash -c com aspas sem fim dentro", """bash -c "echo 'x > src/n.txt" """)
passa("pip freeze > requirements.txt", "pip freeze > requirements.txt")
passa("git show HEAD:f > f", "git show HEAD:src/x.php > src/x.php")
passa("jq . a.json > f", "jq . a.json > saida.json")
passa("cd $VAR && make > out", "cd $VAR && make > out")
passa("cd-var-vazia-heredoc-passa", "cd $VAR_VAZIA\ncat > n.txt <<EOF\nx\nEOF")
passa("cd-var-vazia-python-passa", """cd $VAR_VAZIA\npython3 -c "open('n.txt', 'w').write('x')" """)
barra("cd com variável que não se resolve não afrouxa o caminho absoluto", f"cd $VAR_VAZIA\ncat > {PROJ}/src/y.php <<EOF\nx\nEOF")

# Achado do juiz de trava: o envoltório antes do interpretador não esconde a escrita (descascar.py, o mesmo da trava-frente)
barra("env python3 -c que escreve", """env python3 -c "open('src/n.txt', 'w')" """)
barra("env com atribuição e python3 -c que escreve", """env FOO=1 python3 -c "open('src/n.txt', 'w')" """)
barra("timeout 5 python3 -c que escreve", """timeout 5 python3 -c "open('src/n.txt', 'w')" """)
barra("timeout -s KILL 5 python3 -c que escreve", """timeout -s KILL 5 python3 -c "open('src/n.txt', 'w')" """)
barra("nice -n 5 perl -e que escreve", """nice -n 5 perl -e 'open(F, ">", "src/n.txt")'""")
barra("nohup node -e que escreve", """nohup node -e "require('fs').writeFileSync('src/n.txt', 'x')" """)
barra("command ruby -e que escreve", """command ruby -e "File.write('src/n.txt', 'x')" """)
barra("exec python3 -c que escreve", """exec python3 -c "open('src/n.txt', 'w')" """)
barra("stdbuf -oL python3 -c que escreve", """stdbuf -oL python3 -c "open('src/n.txt', 'w')" """)
barra("VAR=valor python3 -c que escreve", """FOO=1 python3 -c "open('src/n.txt', 'w')" """)
barra("envoltórios empilhados", """env FOO=1 nice -n 5 timeout 5 python3 -c "open('src/n.txt', 'w')" """)
barra("env sed -i", "env LC_ALL=C sed -i 's/a/b/' src/x.php")
barra("saída de env python3 -c redirecionada para o projeto", "env python3 -c 'print(1)' > saida.txt")
barra("env bash -c com escrita dentro", """env bash -c 'echo x > src/n.txt'""")
barra("caminho completo do interpretador", """/usr/bin/python3 -c "open('src/n.txt', 'w')" """)
passa("env com atribuição e comando sem escrita", "env FOO=1 ls")
passa("timeout e nice sem escrita", "timeout 5 nice -n 5 ls src")
passa("env python3 -c que só lê", """env python3 -c "print(open('src/x.php').read())" """)
passa("env python3 -c que escreve fora do projeto", f"""env python3 -c "open('{FORA}/n.txt', 'w')" """)
passa("env sozinho", "env")

# Sem o descascar.py instalado a trava barra com 2 e diz o que instalar: erro nosso não libera
with tempfile.TemporaryDirectory() as solto:
    copia = os.path.join(solto, "trava-escrita.py")
    with open(HOOK, encoding="utf-8") as f_in, open(copia, "w", encoding="utf-8") as f_out:
        f_out.write(f_in.read())
    p = subprocess.run([sys.executable, copia], input=json.dumps({"tool_name": "Bash", "agent_type": "pleno",
                       "tool_input": {"command": "ls"}}), capture_output=True, text=True)
    conferir("sem o descascar.py a trava barra com 2 e diz o que instalar",
             p.returncode == 2 and "descascar.py" in p.stderr and "instalar" in p.stderr)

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
