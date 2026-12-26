#!/bin/sh
# Monta numa pasta nova o que as medições comparam: base/ (o kit no commit medido) e clone/ (o mesmo kit com o protótipo).
# Uso, de qualquer pasta: sh <esta pasta>/montar.sh
# As medições só leem o texto dos comandos; nenhum é executado.
set -eu
aqui=$(cd "$(dirname "$0")" && pwd)
kit=$(git -C "$aqui" rev-parse --show-toplevel)
p=$(mktemp -d)
for d in base clone; do
  mkdir "$p/$d"
  git -C "$kit" archive 7ae183e | tar -x -C "$p/$d"
done
cp -R "$aqui/guarda/." "$p/clone/pecas/claude/hooks/guarda/"
cp "$aqui"/*.py "$aqui"/*.txt "$p/"
mkdir "$p/tmp"
# O protótipo entra na guarda por uma linha: o segredo da 1.9.1, o que apaga e as peças da trava.
python3 - "$p/clone/pecas/claude/hooks/guarda/guarda.py" <<'FIM'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
velha = "motivo = segredo.julga(comando, pasta)"
assert t.count(velha) == 1
t = t.replace(velha, velha + ' or __import__("destrutivo").julga(comando, pasta) or __import__("pecas").do_comando(comando, pasta)')
open(sys.argv[1], "w", encoding="utf-8").write(t)
FIM
cat <<FIM
cd $p
python3 -I -B diferencial.py       # as 1.540 formas, contra a trava da 1.9.1 (uns 2 minutos)
python3 -I -B inofensivos.py       # os 1.283 comandos do dia a dia
python3 -I -B medir_pecas.py       # os casos das peças da trava
python3 -I -B julgar.py texto-casos.txt        # as formas de entregar um texto a um programa
python3 -I -B hoje.py sondas-contexto.txt --todos
python3 -I -B julgar.py sondas-contexto.txt    # as mesmas sondas, no protótipo (com - no lugar do arquivo, a entrada padrão)
python3 -I -B hoje.py pecas-casos.txt
python3 -I -B tempo.py             # em pares, com a máquina livre
FIM
