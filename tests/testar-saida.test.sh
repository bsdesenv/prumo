#!/bin/sh
# Prova o portão verde numa linha (AC-1903). Sem -v, a rodada verde imprime só o resumo e a vermelha mostra a
# falha como antes; com -v, a saída é a de antes, byte a byte. Cada caso roda uma cópia do testar.sh num
# repositório git temporário, com harnesses falsos e um manutencao/verificar-versao.sh falso.
# A falha diz o código de saída (AC-1904): com sinal, o número e o sinal; sem nenhuma saída, a linha (saída vazia).
# Os harnesses de relógio (a lista SERIAIS do testar.sh) rodam sozinhos depois da fase em paralelo: cada repositório
# temporário traz o nome real, com um harness falso, e os casos 11 a 15 observam a fase.
# Os casos 16 a 19 provam o prazo por harness, com a variável TESTAR_PRAZO em segundos: o que trava é encerrado,
# com o que abriu, e sai pelo nome; o rápido não muda, nem o que o harness enxerga.
#
# Uso (de qualquer diretório): sh tests/testar-saida.test.sh

set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd) || exit 1
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

# Fora do CI, o testar.sh exige ganchos e lista de termos. A variável de CI que a guarda lê é o caminho
# legítimo para o repositório temporário.
export GITHUB_ACTIONS=true

falhas=0

# confere NOME CODIGO [ARQ]: CODIGO 0 é ok; na falha, mostra o começo de ARQ
confere() {
  if [ "$2" -eq 0 ]; then
    echo "ok     $1"
  else
    echo "FALHA  $1"
    [ -n "${3:-}" ] && head -10 "$3" | sed 's/^/      | /'
    falhas=$((falhas + 1))
  fi
}

# base DIR: repositório git com a cópia do testar.sh, o verificar-versao e o package.json falsos e o harness de
# relógio que a lista SERIAIS da cópia exige, verde. A lista da cópia fica com o primeiro nome da do kit
base() {
  mkdir -p "$1/manutencao" "$1/tests" || exit 1
  printf 'print("guarda-tempo: 1 caso")\n' > "$1/tests/guarda-tempo.test.py"
  git init -q "$1" || exit 1
  awk -v q="'" '/^SERIAIS=/ && $0 !~ q "$" { print $0 q; resto = 1; next }
    resto { if ($0 ~ q "$") resto = 0; next } { print }' "$ROOT/testar.sh" > "$1/testar.sh" || exit 1
  printf '{"version": "9.9.9"}\n' > "$1/package.json"
  cat > "$1/manutencao/verificar-versao.sh" <<'EOF'
#!/bin/sh
echo "versao: $1 confere"
EOF
}

# falso DIR: a base com um harness verde, para os casos que trazem o próprio harness que falha
falso() {
  base "$1"
  cat > "$1/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
}

# roda DIR SAIDA [ARGS]: grava a saída do testar.sh em SAIDA e devolve o código de saída
roda() {
  r=$1; s=$2; shift 2
  sh "$r/testar.sh" "$@" > "$s" 2>&1
}

# sem_tempo ARQ: a saída sem o tempo do resumo verde ("em Ts"), para comparar o resto byte a byte
sem_tempo() {
  sed -E 's/^(testar: [0-9]+ harnesses verdes) em [0-9]+s$/\1/' "$1"
}

V=$TMP/verde
base "$V"
cat > "$V/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
cat > "$V/verde2.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "caso 2 ok"
echo "verde2: 2 casos"
EOF

M=$TMP/vermelho
base "$M"
cat > "$M/verde.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "verde: 1 caso"
EOF
cat > "$M/vermelho.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "FALHA caso 2: esperado 3, veio 4"
exit 1
EOF

# 1. rodada verde sem -v: só o resumo
roda "$V" "$TMP/s1"; c=$?
cat > "$TMP/e1" <<'EOF'
testar: 4 harnesses verdes
EOF
if [ "$c" -eq 0 ] && sem_tempo "$TMP/s1" | cmp -s - "$TMP/e1" && grep -qE '^testar: 4 harnesses verdes em [0-9]+s$' "$TMP/s1"; then r=0; else r=1; fi
confere "verde sem -v: só o resumo" "$r" "$TMP/s1"

# 2. rodada vermelha sem -v: a falha como hoje, com o código de saída
roda "$M" "$TMP/s2"; c=$?
cat > "$TMP/e2" <<'EOF'
FALHA  vermelho.test.sh (código 1)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 3 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s2" "$TMP/e2"; then r=0; else r=1; fi
confere "vermelha sem -v: falha como hoje, com o código" "$r" "$TMP/s2"

# 3. rodada verde com -v: a saída de hoje, byte a byte
roda "$V" "$TMP/s3" -v; c=$?
cat > "$TMP/e3" <<'EOF'
ok     tests/guarda-tempo.test.py: guarda-tempo: 1 caso
ok     verde.test.sh: verde: 1 caso
ok     verde2.test.sh: verde2: 2 casos
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 4 harnesses verdes
EOF
if [ "$c" -eq 0 ] && sem_tempo "$TMP/s3" | cmp -s - "$TMP/e3" && grep -qE '^testar: 4 harnesses verdes em [0-9]+s$' "$TMP/s3"; then r=0; else r=1; fi
confere "verde com -v: saída de hoje" "$r" "$TMP/s3"

# 4. rodada vermelha com -v: a saída de hoje, com o código na linha FALHA
roda "$M" "$TMP/s4" -v; c=$?
cat > "$TMP/e4" <<'EOF'
ok     tests/guarda-tempo.test.py: guarda-tempo: 1 caso
ok     verde.test.sh: verde: 1 caso
FALHA  vermelho.test.sh (código 1)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 3 verdes, falharam: vermelho.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s4" "$TMP/e4"; then r=0; else r=1; fi
confere "vermelha com -v: saída de hoje, com o código" "$r" "$TMP/s4"

# 5. harness que sai 1 sem nenhuma saída: o código e a linha (saída vazia), e o portão sai 1
S=$TMP/vazio
falso "$S"
cat > "$S/vazio.test.sh" <<'EOF'
#!/bin/sh
exit 1
EOF
roda "$S" "$TMP/s5"; c=$?
cat > "$TMP/e5" <<'EOF'
FALHA  vazio.test.sh (código 1)
       (saída vazia)
testar: 3 verdes, falharam: vazio.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s5" "$TMP/e5"; then r=0; else r=1; fi
confere "saída vazia: código 1 e a linha (saída vazia)" "$r" "$TMP/s5"

# 6. harness que morre por sinal (kill -9 no próprio processo) sem saída: o código >128 com o sinal
K=$TMP/sinal
falso "$K"
cat > "$K/morto.test.sh" <<'EOF'
#!/bin/sh
kill -9 $$
EOF
roda "$K" "$TMP/s6"; c=$?
# O shell escreve a sua linha de job (Killed, Terminated) no stderr do testar, fora do bloco, e varia de shell
# para shell: o caso compara só o bloco da falha.
grep -v -E 'Killed|Terminated' "$TMP/s6" > "$TMP/s6b"; mv "$TMP/s6b" "$TMP/s6"
cat > "$TMP/e6" <<'EOF'
FALHA  morto.test.sh (código 137: morto pelo sinal 9)
       (saída vazia)
testar: 3 verdes, falharam: morto.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s6" "$TMP/e6"; then r=0; else r=1; fi
confere "morto por sinal 9: código 137, sinal 9, saída vazia" "$r" "$TMP/s6"

# 7. harness que sai 3 com saída: o código 3, as linhas de hoje e nenhuma linha (saída vazia)
T3=$TMP/saiu3
falso "$T3"
cat > "$T3/saiu3.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo "FALHA caso 2: esperado 3, veio 4"
exit 3
EOF
roda "$T3" "$TMP/s7"; c=$?
cat > "$TMP/e7" <<'EOF'
FALHA  saiu3.test.sh (código 3)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 3 verdes, falharam: saiu3.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s7" "$TMP/e7"; then r=0; else r=1; fi
confere "saiu 3 com saída: código 3 e as linhas de hoje" "$r" "$TMP/s7"

# 8. dois caminhos que o nome derivado por tr '/' '_' confundia (x/y_z e x_y/z): a falha não sai verde. O
# verde dorme, para gravar por último se os dois dividirem o arquivo de saída.
C=$TMP/colisao
base "$C"
mkdir -p "$C/x" "$C/x_y"
cat > "$C/x/y_z.test.sh" <<'EOF'
#!/bin/sh
echo "FALHA colide"
exit 1
EOF
cat > "$C/x_y/z.test.sh" <<'EOF'
#!/bin/sh
sleep 1
echo "z verde"
EOF
roda "$C" "$TMP/s8"; c=$?
cat > "$TMP/e8" <<'EOF'
FALHA  x/y_z.test.sh (código 1)
     ! FALHA colide
       FALHA colide
testar: 3 verdes, falharam: x/y_z.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s8" "$TMP/e8"; then r=0; else r=1; fi
confere "caminhos x/y_z e x_y/z não colidem: a falha sai vermelha" "$r" "$TMP/s8"

# 9. caminhos com aspa simples, espaço no meio e barra invertida chegam intactos ao runner, na ordem da lista
N=$TMP/estranho
base "$N"
cat > "$N/a b.test.sh" <<'EOF'
#!/bin/sh
echo "a: 1 caso"
EOF
cat > "$N/back\slash.test.sh" <<'EOF'
#!/bin/sh
echo "back: 1 caso"
EOF
cat > "$N/fail's name.test.sh" <<'EOF'
#!/bin/sh
echo "FALHA fail"
exit 1
EOF
cat > "$N/it's ok.test.sh" <<'EOF'
#!/bin/sh
echo "it: 1 caso"
EOF
roda "$N" "$TMP/s9" -v; c=$?
cat > "$TMP/e9" <<'EOF'
ok     a b.test.sh: a: 1 caso
ok     back\slash.test.sh: back: 1 caso
FALHA  fail's name.test.sh (código 1)
     ! FALHA fail
       FALHA fail
ok     it's ok.test.sh: it: 1 caso
ok     tests/guarda-tempo.test.py: guarda-tempo: 1 caso
ok     manutencao/verificar-versao.sh: versao: v9.9.9 confere
testar: 5 verdes, falharam: fail's name.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s9" "$TMP/e9"; then r=0; else r=1; fi
confere "aspa, espaço e barra invertida no caminho: intactos, na ordem da lista" "$r" "$TMP/s9"

# 10. runner morto antes de gravar o código (o harness mata o processo que o recolhe): "não rodou", conta como
# falha e nenhum ruído de número ilegal. A linha do xargs sobre o sinal sai no stderr e varia de xargs para xargs.
D=$TMP/morreu
base "$D"
cat > "$D/matador.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
kill -9 $PPID
sleep 1
EOF
roda "$D" "$TMP/s10"; c=$?
if grep -q -i 'illegal\|integer expression' "$TMP/s10"; then ruido=1; else ruido=0; fi
grep -v -i 'xargs' "$TMP/s10" > "$TMP/s10b"
cat > "$TMP/e10" <<'EOF'
FALHA  matador.test.sh (não rodou)
       caso 1 ok
testar: 2 verdes, falharam: matador.test.sh
EOF
if [ "$c" -eq 1 ] && [ "$ruido" -eq 0 ] && cmp -s "$TMP/s10b" "$TMP/e10"; then r=0; else r=1; fi
confere "runner morto sem código: (não rodou), falha e sem ruído" "$r" "$TMP/s10"

# 11. harness de relógio vermelho: a linha FALHA com o código, e o portão sai 1
R=$TMP/relogio-vermelho
base "$R"
cat > "$R/tests/guarda-tempo.test.py" <<'EOF'
import sys
print("caso 1 ok")
print("FALHA caso 2: esperado 3, veio 4")
sys.exit(1)
EOF
roda "$R" "$TMP/s11"; c=$?
cat > "$TMP/e11" <<'EOF'
FALHA  tests/guarda-tempo.test.py (código 1)
     ! FALHA caso 2: esperado 3, veio 4
       caso 1 ok
       FALHA caso 2: esperado 3, veio 4
testar: 1 verdes, falharam: tests/guarda-tempo.test.py
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s11" "$TMP/e11"; then r=0; else r=1; fi
confere "harness de relógio vermelho: linha FALHA com o código e o portão sai 1" "$r" "$TMP/s11"

# 12. harness de relógio morto por sinal: a linha com o código e o sinal
G=$TMP/relogio-sinal
base "$G"
cat > "$G/tests/guarda-tempo.test.py" <<'EOF'
import os
os.kill(os.getpid(), 9)
EOF
roda "$G" "$TMP/s12"; c=$?
grep -v -E 'Killed|Terminated' "$TMP/s12" > "$TMP/s12b"; mv "$TMP/s12b" "$TMP/s12"
cat > "$TMP/e12" <<'EOF'
FALHA  tests/guarda-tempo.test.py (código 137: morto pelo sinal 9)
       (saída vazia)
testar: 1 verdes, falharam: tests/guarda-tempo.test.py
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s12" "$TMP/e12"; then r=0; else r=1; fi
confere "harness de relógio morto por sinal 9: a linha com o código 137" "$r" "$TMP/s12"

# 13. a fase dos de relógio não se sobrepõe à fase em paralelo nem a si mesma: o falso em paralelo dorme 2 s e grava
# o fim; o primeiro de relógio grava início e fim (com 2 s de sono) e o segundo grava o início. Os segundos inteiros
# bastam, porque cada intervalo tem 2 s. O nome do falso em paralelo vem depois dos de tests/, para que, sem a fase,
# nem a execução em fila única (uma CPU) deixe os de relógio depois dele.
O=$TMP/relogio-ordem
base "$O"
# a lista tem um nome só: a cópia do testar.sh ganha um segundo, para a prova do um por vez
awk -v q="'" '$0 == "SERIAIS=" q "tests/guarda-tempo.test.py" q {
  print "SERIAIS=" q "tests/guarda-tempo.test.py"; print "tests/relogio-dois.test.py" q; next } { print }' \
  "$O/testar.sh" > "$O/testar.dois" && mv "$O/testar.dois" "$O/testar.sh"
cat > "$O/z-dorme.test.sh" <<'EOF'
#!/bin/sh
sleep 2
date +%s > dorme.fim
EOF
cat > "$O/tests/guarda-tempo.test.py" <<'EOF'
import time
open("tempo.ini", "w").write(str(int(time.time())))
time.sleep(2)
open("tempo.fim", "w").write(str(int(time.time())))
EOF
cat > "$O/tests/relogio-dois.test.py" <<'EOF'
import time
open("dois.ini", "w").write(str(int(time.time())))
EOF
roda "$O" "$TMP/s13"; c=$?
if [ "$c" -eq 0 ] && [ "$(cat "$O/tempo.ini")" -ge "$(cat "$O/dorme.fim")" ] \
  && [ "$(cat "$O/dois.ini")" -ge "$(cat "$O/tempo.fim")" ]; then r=0; else r=1; fi
confere "relógio depois da fase em paralelo e um por vez, sem sobreposição" "$r" "$TMP/s13"

# 14. o harness de relógio conta no total de verdes: o falso em paralelo, os dois de relógio e o verificar-versao
if grep -qE '^testar: 4 harnesses verdes em [0-9]+s$' "$TMP/s13"; then r=0; else r=1; fi
confere "harness de relógio conta no N harnesses verdes" "$r" "$TMP/s13"

# 15. nome da lista que não está nos harnesses: erro e o portão sai 1, sem rodar nenhum harness
X=$TMP/relogio-falta
base "$X"
rm "$X/tests/guarda-tempo.test.py"
cat > "$X/marca.test.sh" <<'EOF'
#!/bin/sh
echo rodou > rodou
EOF
roda "$X" "$TMP/s15"; c=$?
cat > "$TMP/e15" <<'EOF'
testar: harness de relógio fora da lista: tests/guarda-tempo.test.py
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s15" "$TMP/e15" && [ ! -e "$X/rodou" ]; then r=0; else r=1; fi
confere "nome da lista de relógio que não existe: erro e o portão sai 1" "$r" "$TMP/s15"

# vivo PID: o processo existe e não é só o resto à espera de ser recolhido
vivo() {
  case $(ps -o stat= -p "$1" 2>/dev/null) in '' | Z*) return 1 ;; *) return 0 ;; esac
}

# 16. harness preso, com filho e neto: é nomeado, o seguinte (o de relógio, depois dele) ainda roda, nenhum
# processo sobra e a conta fecha em vermelho
P=$TMP/preso
falso "$P"
cat > "$P/trava.test.sh" <<'EOF'
#!/bin/sh
echo "caso 1 ok"
echo $$ > harness.pid
sh -c 'echo $$ > filho.pid; sleep 60 & echo $! > neto.pid; wait' &
sleep 60
EOF
TESTAR_PRAZO=2 roda "$P" "$TMP/s16"; c=$?
grep -v -E 'Killed|Terminated' "$TMP/s16" > "$TMP/s16b"
cat > "$TMP/e16" <<'EOF'
FALHA  trava.test.sh (passou de 2 s: encerrado)
       caso 1 ok
testar: 3 verdes, falharam: trava.test.sh
EOF
if [ "$c" -eq 1 ] && cmp -s "$TMP/s16b" "$TMP/e16"; then r=0; else r=1; fi
confere "harness preso: FALHA pelo nome e pelo prazo, e os outros rodam" "$r" "$TMP/s16"
r=0
for f in harness.pid filho.pid neto.pid; do
  if [ ! -s "$P/$f" ] || vivo "$(cat "$P/$f")"; then r=1; echo "      | $f: $(cat "$P/$f" 2>/dev/null)"; fi
done
confere "harness preso: ele, o filho e o neto são encerrados" "$r"

# 17. harness Python preso: o que ele já imprimiu (ainda em memória) e a linha em que parou aparecem. O SIGINT é
# reposto no falso, para o caso valer também com o portão rodando em segundo plano.
Y=$TMP/preso-python
falso "$Y"
cat > "$Y/preso.test.py" <<'EOF'
import signal, time
signal.signal(signal.SIGINT, signal.default_int_handler)
print("caso 1 ok")
time.sleep(60)
EOF
TESTAR_PRAZO=2 roda "$Y" "$TMP/s17"; c=$?
if [ "$c" -eq 1 ] && grep -qx 'FALHA  preso.test.py (passou de 2 s: encerrado)' "$TMP/s17" \
  && grep -qx '       caso 1 ok' "$TMP/s17" && grep -q 'time.sleep(60)' "$TMP/s17" \
  && grep -q 'KeyboardInterrupt' "$TMP/s17"; then r=0; else r=1; fi
confere "harness Python preso: a saída em memória e a linha em que parou" "$r" "$TMP/s17"

# 18. harness rápido com o prazo ligado: a saída é a mesma, ninguém é marcado e o portão não espera o vigia
# (com o cano aberto por um vigia, ou por um sleep dele, a captura esperaria o prazo)
antes=$(date +%s)
saida=$(TESTAR_PRAZO=100 sh "$V/testar.sh" -v 2>&1); c=$?
depois=$(date +%s)
printf '%s\n' "$saida" > "$TMP/s18"
if [ "$c" -eq 0 ] && sem_tempo "$TMP/s18" | cmp -s - "$TMP/e3" && [ $((depois - antes)) -lt 50 ]; then r=0; else r=1; fi
confere "harness rápido com prazo: saída igual e sem espera" "$r" "$TMP/s18"

# 19. o que o harness enxerga é o de fora do portão: stdin no /dev/null, o grupo do processo pai e os sinais
Z=$TMP/enxerga
falso "$Z"
cat > "$Z/enxerga.test.py" <<'EOF'
import os, signal
nomes = ("SIGINT", "SIGQUIT", "SIGTERM")
visto = ["%s=%s" % (n, signal.getsignal(getattr(signal, n))) for n in nomes]
visto = [v.split(" at ")[0] for v in visto]
visto.append("grupo do pai: %s" % (os.getpgrp() == os.getpgid(os.getppid())))
visto.append("stdin nulo: %s" % os.path.samestat(os.fstat(0), os.stat(os.devnull)))
print(", ".join(visto))
EOF
fora=$(python3 "$Z/enxerga.test.py" < /dev/null)
roda "$Z" "$TMP/s19" -v; c=$?
dentro=$(sed -n 's/^ok     enxerga.test.py: //p' "$TMP/s19")
# o grupo de fora não se compara: chamado direto, o pai do falso é este script
if [ "$c" -eq 0 ] && [ "${dentro%, grupo*}" = "${fora%, grupo*}" ] \
  && [ "${dentro#*, grupo}" = " do pai: True, stdin nulo: True" ]; then r=0; else r=1; fi
confere "o harness enxerga o mesmo stdin, grupo e sinais" "$r" "$TMP/s19"

L=$TMP/lista
base "$L"
for par in um:dois dois:um; do
  cat > "$L/${par%:*}.test.sh" <<EOF
#!/bin/sh
: > ${par%:*}.marca
for i in 1 2 3; do [ -e ${par#*:}.marca ] && exit 0; sleep 1; done
exit 1
EOF
done
roda "$L" "$TMP/l1" um.test.sh dois.test.sh; c=$?
if [ "$c" -eq 0 ] && tail -1 "$TMP/l1" | grep -q 'parcial, 2 harnesses'; then r=0; else r=1; fi
confere "lista: dois testes que se esperam passam juntos" "$r" "$TMP/l1"
N=$TMP/lista-nome
base "$N"
printf '#!/bin/sh\n: > um.marca\n' > "$N/um.test.sh"
printf '#!/bin/sh\nexit 1\n' > "$N/ruim.test.sh"
roda "$N" "$TMP/l3" um.test.sh nao.test.sh; d=$?
if [ -e "$N/um.marca" ]; then d=rodou; fi
roda "$N" "$TMP/l2" ruim.test.sh; c=$?
if [ "$c" -eq 1 ] && [ "$d" = 2 ]; then r=0; else r=1; fi
confere "lista: vermelho sai 1, nome errado sai 2" "$r" "$TMP/l3"
( unset GITHUB_ACTIONS; export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1; roda "$L" "$TMP/l4" um.test.sh dois.test.sh ); c=$?
confere "lista: roda sem ganchos e sem lista de termos" "$c" "$TMP/l4"
TESTAR_PRAZO=2 roda "$TMP/preso" "$TMP/l6" trava.test.sh; c=$?
if [ "$c" -eq 1 ] && grep -qx 'FALHA  trava.test.sh (passou de 2 s: encerrado)' "$TMP/l6"; then r=0; else r=1; fi
confere "lista: o teste que trava é encerrado no prazo" "$r" "$TMP/l6"
D=$TMP/repetido
base "$D"
printf '#!/bin/sh\necho rodou >> vezes\n' > "$D/um.test.sh"
roda "$D" "$TMP/l8" um.test.sh um.test.sh; c=$?
if [ "$c" -eq 0 ] && [ "$(wc -l < "$D/vezes")" -eq 1 ] && tail -1 "$TMP/l8" | grep -q 'parcial, 1 harnesses'; then r=0; else r=1; fi
confere "lista: teste repetido roda uma vez só" "$r" "$TMP/l8"
( unset GITHUB_ACTIONS; export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1; roda "$L" "$TMP/l5" ); c=$?
G=$TMP/sem-termos
base "$G"
printf '#!/bin/sh\nexit 2\n' > "$G/manutencao/verificar-generico.sh"
git -C "$G" config core.hooksPath .githooks
( unset GITHUB_ACTIONS; export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1; roda "$G" "$TMP/l7" ); d=$?
if [ "$c" -eq 1 ] && grep -q 'ganchos do kit' "$TMP/l5" && [ "$d" -eq 1 ] && grep -q 'lista de termos' "$TMP/l7"; then r=0; else r=1; fi
confere "sem argumentos: o portão inteiro, com as exigências" "$r" "$TMP/l7"

if [ "$falhas" -eq 0 ]; then
  echo "testar-saida: 26 casos verdes"
  exit 0
fi
echo "testar-saida: $falhas caso(s) falharam"
exit 1
