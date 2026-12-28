#!/usr/bin/env python3
"""Harness do trava-escrita.py: alimenta o hook como o PreToolUse alimenta e confere a decisão.

Uso:  python3 .claude/hooks/trava-escrita.test.py   (de qualquer diretório)

Dois sentidos. Dentro de subagente, barra a autoria de conteúdo em arquivo do projeto pelo Bash:
`sed -i`, `perl -i`, redireção ou `tee` de `cat`, `echo`, `printf` ou heredoc, e o `python3 - <<` ou
`python3 -c` que grava texto do agente num caminho do projeto dado por literais, e o interpretador com
código na linha (`python3 -c`, `node -e`, `perl -e`, `ruby -e`, `--eval=`), a saída dele e o `bash -c`,
`sh -c` e `eval`: a união só soma, e o que uma das duas travas barra a união barra. Deixa passar a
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
barra("a redireção de um grupo entre parênteses", "(echo a; echo b) > src/novo.php")
barra("a redireção de um grupo entre chaves", "{ echo a; echo b; } > src/novo.php")
barra("a redireção de um laço", "for i in 1 2; do echo $i; done > src/novo.php")
barra("o shell aberto num container do projeto", "docker compose exec app sh -c 'echo x > src/novo.php'")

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
passa("grupo que grava fora do projeto", f"{{ echo a; echo b; }} > {FORA}/n.txt")
passa("grupo que grava saída de programa", "(cd src; npm test) > teste.log 2>&1")
passa("a seta do php num código na linha", "php -r 'echo $a->b;'")
passa("a seta do php entregue ao artisan", "php artisan tinker --execute='echo $user->name;'")
passa("o ssh que grava na outra máquina", "ssh servidor 'echo x > conf.php'")
passa("python com destino calculado não é adivinhado (limite registrado)",
      "python3 - <<'EOF'\nimport sys\nopen(sys.argv[1],'w').write('x')\nEOF")
passa("python que grava no scratchpad", f"python3 - <<'EOF'\nopen('{FORA}/a.txt','w').write('x')\nEOF")
passa("python que grava em /tmp com Path", "python3 -c \"from pathlib import Path; Path('/tmp/a.txt').write_text('x')\"")
passa("python que grava numa pasta temporária calculada",
      "python3 - <<'EOF'\nimport tempfile, os\nd = tempfile.mkdtemp()\nopen(os.path.join(d, 'a.php'), 'w').write('x')\nEOF")
passa("python que grava num caminho relativo depois do chdir",
      "python3 - <<'EOF'\nimport os, tempfile\nos.chdir(tempfile.mkdtemp())\nopen('src/a.php', 'w').write('x')\nEOF")
passa("python que só lê um arquivo do projeto", "python3 - <<'EOF'\nprint(open('src/x.php').read())\nEOF")
passa("python -c que só lê JSON", "python3 -c 'import json; print(json.load(open(\"spec/a.json\")))'")
passa("python -c que lê com Path", "python3 -c \"from pathlib import Path; print(Path('src/x.php').read_text())\"")
passa("python que abre o projeto para ler em binário", "python3 -c \"open('src/x.php', 'rb').read()\"")
passa("python que grava saída calculada no projeto (não é texto do agente)",
      "python3 - <<'EOF'\nimport json\ndados = json.load(open('/tmp/in.json'))\njson.dump(dados, open('build.json', 'w'))\nEOF")
passa("python que roda um script de teste", "python3 tests/x.test.py")
passa("python com heredoc de cat para o scratchpad",
      f"cat > {FORA}/t.py <<'EOF'\nopen('src/a.php','w').write('x')\nEOF")
barra("python - <<, open com w num arquivo do projeto", "python3 - <<'EOF'\nopen('src/a.php','w').write('conteudo')\nEOF")
barra("python - <<, uma linha depois de outro comando", "ls src\npython3 - <<EOF\nopen('spec/n.md', 'a').write('conteudo')\nEOF")
barra("python -c com write_text", "python3 -c \"from pathlib import Path; Path('src/a.php').write_text('conteudo')\"")
barra("python com variável de texto e caminho absoluto no projeto",
      f"python3 - <<'EOF'\nT = '<?php\\n'\nwith open('{PROJ}/src/a.php', 'w') as f:\n    f.write(T)\nEOF")
barra("python com Path e barra, write_text de texto longo",
      "python3 - <<'EOF'\nfrom pathlib import Path\nraiz = Path('src')\n(raiz / 'a.php').write_text('<?php\\n')\nEOF")
barra("python que refaz o sed -i com read_text e replace",
      "python3 - <<'EOF'\nfrom pathlib import Path\np = Path('src/x.php')\np.write_text(p.read_text().replace('foo', 'bar'))\nEOF")
barra("versão do python no nome do comando", "python3.12 - <<'EOF'\nopen('src/a.php', 'w').write('conteudo')\nEOF")
barra("python depois de cd para dentro do projeto", "cd src && python3 -c \"open('w.js','w').write('conteudo')\"")
barra("cat alimentando o python pelo pipe", "cat <<'EOF' | python3 -\nopen('src/a.php','w').write('conteudo')\nEOF")
barra("python dentro do mecanico também", "python3 -c \"open('src/a.php','w').write('conteudo')\"", de="mecanico")
passa("python que grava no projeto, na sessão principal", "python3 -c \"open('src/a.php','w').write('conteudo')\"", de=None)
passa("comando que o parser não lê", 'echo "aspas sem fim > src/x.php')
passa("outra ferramenta", "sed -i 's/a/b/' src/x.php", ferramenta="Edit")
passa("cp e mv de arquivo", "cp src/x.php src/x2.php && mv src/x2.php src/x3.php")

# Achados do juiz sobre a conferência do python
barra("NUL num literal python não apaga a barra do echo na linha seguinte",
      "python3 -c \"open('a\\x00','w').write('conteudo')\"\necho x > src/a.php")
barra("NUL num literal python não apaga a barra do sed -i", "python3 -c \"open('a\\x00','w').write('conteudo')\"\nsed -i s/a/b/ src/x.php")
passa("json.dump de dado calculado e sys.stderr.write de aviso",
      "python3 - <<'EOF'\nimport json, sys\nd = json.load(open('/tmp/in.json'))\njson.dump(d, open('build.json', 'w'))\nsys.stderr.write('feito tudo\\n')\nEOF")
passa("write de json.dumps calculado e sys.stdout.write",
      "python3 - <<'EOF'\nimport json, sys\nd = json.load(open('/tmp/in.json'))\nopen('build.json', 'w').write(json.dumps(d))\nsys.stdout.write('wrote it')\nEOF")
passa("write de um join de dados com separador curto",
      "python3 - <<'EOF'\nrows = [[1], [2]]\nopen('out.csv', 'w').write(','.join(str(r[0]) for r in rows))\nEOF")
passa("with open e f.write de dado calculado ao lado de um write alheio",
      "python3 - <<'EOF'\nimport sys\nd = open('/tmp/in.txt').read()\nwith open('out.txt', 'w') as f:\n    f.write(d.upper())\nsys.stderr.write('feito tudo')\nEOF")
barra("with open e f.write de texto do agente", "python3 - <<'EOF'\nwith open('src/a.php', 'w') as f:\n    f.write('<?php echo 1;')\nEOF")
barra("json.dump de dicionário literal para open", "python3 - <<'EOF'\nimport json\njson.dump({'chave': 'valor'}, open('src/a.json', 'w'))\nEOF")
barra("handle em atribuição e write depois", "python3 - <<'EOF'\nf = open('src/a.php', 'w')\nf.write('<?php echo 1;')\nf.close()\nEOF")
passa("código enorme não derruba a trava", "python3 - <<'EOF'\nx = " + "+".join(["'a'"] * 20000) + "\nEOF")
barra("heredoc de um script não rouba o corpo do python seguinte",
      "python3 gen.py <<'A'\nhi\nA\npython3 - <<'B'\nopen('src/a.php','w').write('conteudo')\nB")
passa("python só citado no echo não rouba o corpo do python que lê o stdin",
      "echo run python3 now && cat <<'A' > /tmp/s.txt\nopen('src/a','w').write('conteudo')\nA\npython3 - <<'B'\nprint(1)\nB")
barra("python -c com heredoc de outro lado ainda lê o -c",
      "python3 -c \"open('src/a.php','w').write('conteudo')\" <<'A'\nhi\nA")
barra("-c depois do script: a desenv lê o -c em qualquer posição (D8), e a união só soma",
      "python3 gen.py -c \"open('src/a.php','w').write('conteudo')\"")
barra("python -W ignore com script e -c depois: a desenv barra em qualquer posição", "python3 -W ignore gen.py -c \"open('src/a.php','w').write('conteudo')\"")
barra("python -W ignore -c lê o código", "python3 -W ignore -c \"open('src/a.php','w').write('conteudo')\"")
passa("cd para pasta calculada e python -c com relativo: cwd desconhecido não afirma (AC-932)",
      "cd \"$(mktemp -d)\" && python3 -c \"open('src/a.php','w').write('conteudo')\"")

# Segunda conferência do juiz: o conteúdo é o texto do agente, não o que um programa produz
def py(corpo):
    return "python3 - <<'EOF'\n" + corpo + "\nEOF"


passa("copiar um arquivo lendo outro com open", py("open('src/b.php','w').write(open('src/a.php').read())"))
passa("copiar com Path e read_text", py("from pathlib import Path\nPath('b.txt').write_text(Path('/tmp/a.txt').read_text())"))
passa("json.load alimentando o json.dump", py("import json\njson.dump(json.load(open('/tmp/in.json')), open('build.json','w'))"))
passa("saída do git gravada", py("import subprocess\nopen('log.txt','w').write(subprocess.check_output(['git','log']).decode())"))
passa("saída do git gravada com with", py("import subprocess\nwith open('log.txt','w') as f:\n    f.write(subprocess.check_output(['git','log']).decode())"))
passa("download gravado", py("import urllib.request\nopen('dados.json','wb').write(urllib.request.urlopen('https://example.com/a.json').read())"))
passa("variável de ambiente com padrão", py("import os\nopen('.env','w').write(os.environ.get('KEY','default'))"))
passa("data de hoje", py("import time\nopen('build.stamp','w').write(time.strftime('%Y-%m-%d'))"))
passa("hash de um binário", py("import hashlib\nopen('sha.txt','w').write(hashlib.sha256(open('a.bin','rb').read()).hexdigest())"))
passa("concatenação de leituras numa variável", py("d = open('/tmp/in.txt').read() + open('/tmp/x.txt').read()\nopen('src/b.php','w').write(d)"))
passa("argumento de decode não é texto do agente",
      py("import subprocess\nopen('log.txt','w').write(subprocess.check_output(['git','log']).decode('utf-8'))"))
passa("argumento de encode e strip não é texto do agente",
      py("import subprocess\nopen('log.bin','wb').write(subprocess.check_output(['git','log']).strip(' \\n-x').decode('utf-8', 'replace_x'))"))
passa("separador de join só de pontuação e espaço não é texto do agente",
      py("import os\nopen('idx.txt','w').write('\\n---\\n'.join(os.listdir('src')))"))
barra("receptor de encode é texto do agente", py("open('src/a.php','wb').write('<?php echo 1;'.encode('utf-8'))"))
barra("receptor de join com letras é texto do agente", py("import os\nopen('src/a.txt','w').write('separador longo'.join(os.listdir('src')))"))
barra("argumento de replace é texto do agente", py("import os\nopen('src/a.txt','w').write(os.environ.get('K','').replace('a', 'texto longo'))"))
barra("argumento de join é texto do agente", py("import os\nopen('src/a.txt','w').write(os.sep.join(['texto longo', os.getcwd()]))"))
barra("json.dumps de dicionário com texto", py("import json\nopen('src/a.json','w').write(json.dumps({'chave':'valor longo'}))"))
barra("format sobre texto do agente", py("x = 1\nopen('src/a.php','w').write('<?php {}'.format(x))"))
barra("textwrap.dedent de texto do agente", py("import textwrap\nopen('src/a.php','w').write(textwrap.dedent('''\n  <?php echo 1;\n'''))"))
passa("handle reusado: o texto vai para o /tmp e o dado para o projeto",
      py("import json\nd = json.load(open('/tmp/in.json'))\nf = open('/tmp/log','w')\nf.write('texto longo')\nf = open('build.json','w')\njson.dump(d,f)"))
passa("handle reusado na ordem inversa",
      py("import json\nd = json.load(open('/tmp/in.json'))\nf = open('build.json','w')\njson.dump(d,f)\nf = open('/tmp/log','w')\nf.write('texto longo')"))
passa("handle reusado: o dado vai para o projeto e o texto para dois arquivos do /tmp, em seguida",
      py("d = open('/tmp/in.txt').read()\nf = open('src/a.php','w')\nf.write(d)\nf = open('/tmp/x','w')\nf.write('texto longo')\nf = open('/tmp/y','w')"))
barra("handle reusado: o texto vai para o projeto depois do /tmp",
      py("f = open('/tmp/log','w')\nf.write('ok')\nf = open('src/a.php','w')\nf.write('texto longo')"))
barra("handle que escapa por atribuição", py("f = open('src/a.php','w')\ng = f\ng.write('texto longo')"))
barra("handle passado a uma função", py("def w(h, t):\n    h.write(t)\nf = open('src/a.php','w')\nw(f, 'texto longo')"))
barra("sys.stdout trocado pelo arquivo", py("import sys\nsys.stdout = open('src/a.php','w')\nsys.stdout.write('texto longo')"))
barra("pedaços de até 2 caracteres somam", py("f = open('src/a.php','w')\nf.write('ab')\nf.write('cd')\nf.write('ef')"))
barra("heredoc de stdin é o sem número de fd, com o outro depois",
      "python3 - <<'A' 3<<'B'\nopen('src/a.php','w').write('texto longo')\nA\nignorado\nB")
barra("heredoc de stdin com o fd antes",
      "python3 - 3<<'B' <<'A'\nprint('texto longo')\nB\nopen('src/a.php','w').write('texto longo')\nA")
passa("o código do outro fd não é o stdin",
      "python3 - <<'A' 3<<'B'\nprint(1)\nA\nopen('src/a.php','w').write('texto longo')\nB")
barra("print com file= no handle", py("f = open('src/a.php','w')\nprint('texto longo', file=f)"))
passa("print na saída de erro ao lado de gravação calculada",
      py("import sys\nopen('build.json','w').write(str(1 + 1))\nprint('terminei tudo', file=sys.stderr)"))
passa("cd para variável e python -c com relativo: cwd desconhecido não afirma (AC-932)", "cd $VAR && python3 -c \"open('src/a.php','w').write('texto longo')\"")
barra("pushd para pasta calculada e python -c com relativo",
      "pushd \"$(mktemp -d)\" && python3 -c \"open('src/a.php','w').write('texto longo')\"")

passa("python com literal de 1 caractere não é texto do agente (limite registrado)", "python3 - <<'EOF'\nopen('a','w').write('x')\nEOF")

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

# Achado do juiz de trava: o envoltório antes do interpretador não esconde a escrita (o leitor da guarda o pula)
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

# Correção do juiz de trava: caminho que não se resolve (surrogate) só deixa de contar aquele destino
barra("python -c com surrogate no caminho, quebra de linha e sed -i depois",
      "python3 -c \"open('\\ud800','w').write('conteudo')\"\nsed -i 's/a/b/' src/x.php")
barra("python -c com surrogate num caminho e outro caminho do projeto no mesmo código",
      "python3 -c \"open('\\udc00','w'); open('src/a.php','w').write('conteudo')\"")

# O heredoc reconhece as formas que o -c já reconhece: open(file=), codecs.open, os.open com os.write, re.sub
barra("heredoc com open(file=..., mode='w')", py("open(file='src/a.php', mode='w').write('<?php echo 1;')"))
barra("heredoc com codecs.open", py("import codecs\ncodecs.open('src/a.php','w','utf-8').write('<?php echo 1;')"))
barra("heredoc com os.open e os.write", py("import os\nfd = os.open('src/a.php', os.O_WRONLY | os.O_CREAT)\nos.write(fd, b'<?php echo 1;')"))
barra("heredoc com re.sub sobre o conteúdo lido",
      py("import re\nfrom pathlib import Path\np = Path('src/x.php')\np.write_text(re.sub('php', 'html', p.read_text()))"))

# Mutantes que sobreviviam: o -W com valor em palavra separada no heredoc, e o -c de várias linhas com bloco with
barra("python -W ignore - com heredoc gravando no projeto",
      "python3 -W ignore - <<'EOF'\nopen('src/a.php','w').write('<?php echo 1;')\nEOF")
barra("python -c de várias linhas com bloco with gravando no projeto",
      "python3 -c \"with open('src/a.php','w') as f:\n    f.write('<?php echo 1;')\"")

# Sem a pasta guarda instalada a trava barra com 2 e diz o que instalar: erro nosso não libera
with tempfile.TemporaryDirectory() as solto:
    copia = os.path.join(solto, "trava-escrita.py")
    with open(HOOK, encoding="utf-8") as f_in, open(copia, "w", encoding="utf-8") as f_out:
        f_out.write(f_in.read())
    p = subprocess.run([sys.executable, copia], input=json.dumps({"tool_name": "Bash", "agent_type": "pleno",
                       "tool_input": {"command": "ls"}}), capture_output=True, text=True)
    conferir("sem a pasta guarda a trava barra com 2 e diz o que instalar",
             p.returncode == 2 and "pasta guarda" in p.stderr and "instalar" in p.stderr)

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
