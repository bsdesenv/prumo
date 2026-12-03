#!/bin/sh
# Harness do conferir-maquina.sh: cada cenário monta um PATH só com stubs, que respondem à versão
# como o programa de verdade, e confere a saída e o código. Prova os dois sentidos: o que falta barra,
# o que só avisa deixa passar, e o script não escreve nada.
#
# Uso: sh conferir-maquina.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
SH=$(command -v sh)
AWK=$(command -v awk)
ok=0
falhas=0

conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
    sed 's/^/       /' "$T/out"
  fi
}
tem() { grep -q -- "$1" "$T/out" && echo sim || echo nao; }

# stub NOME SAIDA: um programa que imprime SAIDA e sai 0
stub() { printf '#!%s\nprintf "%%s\\n" "%s"\n' "$SH" "$2" > "$B/$1"; chmod +x "$B/$1"; }
# maquina [programa=versão ...]: um PATH completo e bom, com as trocas pedidas; "-" tira o programa
maquina() {
  B="$T/bin-$1"
  shift
  rm -rf "$B" && mkdir -p "$B"
  ln -s "$AWK" "$B/awk"
  stub git "git version 2.43.0"
  stub bash "GNU bash"
  stub python3 "3.12"
  stub node "v22.1.0"
  stub opencode "1.19.5"
  stub claude "2.1.330 (Claude Code)"
  stub uname "Linux"
  for troca in "$@"; do
    nome=${troca%%=*}
    valor=${troca#*=}
    if [ "$valor" = "-" ]; then rm -f "$B/$nome"; else stub "$nome" "$valor"; fi
  done
}
rodar() { (cd "$T/vazio" && HOME="$T/vazio" PATH="$B" "$SH" "$KIT/conferir-maquina.sh" > "$T/out" 2>&1); echo $?; }
mkdir -p "$T/vazio"

maquina boa
conferir "máquina completa passa" 0 "$(rodar)"
conferir "e diz que está pronta" sim "$(tem 'máquina pronta')"
conferir "não escreve nada, nem na pasta nem no HOME" "" "$(ls -A "$T/vazio")"

maquina semgit git=-
conferir "sem git, barra" 1 "$(rodar)"
conferir "e diz o que falta" sim "$(tem 'FALTA  git')"

maquina sembash bash=-
conferir "sem bash, barra" 1 "$(rodar)"

maquina sempy python3=-
conferir "sem python3, barra" 1 "$(rodar)"
conferir "e diz a versão mínima" sim "$(tem 'FALTA  python3: instale o 3.8')"

maquina pyvelho python3=3.7
conferir "python3 abaixo da mínima barra" 1 "$(rodar)"
conferir "e diz qual tem e qual pede" sim "$(tem 'python3 3.7: o kit pede o 3.8')"

maquina pyminimo python3=3.8
conferir "python3 na mínima passa" 0 "$(rodar)"

maquina pyquebrado python3=
conferir "python3 que não responde barra" 1 "$(rodar)"

maquina semnode node=-
conferir "sem node, só avisa" 0 "$(rodar)"
conferir "e o aviso diz para que serve" sim "$(tem 'AVISO  node ausente')"

maquina opencode2 opencode=2.0.1
conferir "opencode 2.x só avisa" 0 "$(rodar)"
conferir "e o aviso fala da trava" sim "$(tem 'AVISO  opencode 2.0.1')"

# 2.1.40 é mais velho que 2.1.295 por número, e "mais novo" se comparado como texto
maquina claudevelho "claude=2.1.40 (Claude Code)"
conferir "Claude Code antigo só avisa" 0 "$(rodar)"
conferir "e o aviso diz a versão mínima" sim "$(tem 'abaixo do 2.1.295')"

maquina claudenovo "claude=2.10.0 (Claude Code)"
rodar > /dev/null
conferir "Claude Code compara por número: 2.10.0 é mais novo que 2.1.295" nao "$(tem 'AVISO  Claude')"

maquina mac uname=Darwin
conferir "macOS passa" 0 "$(rodar)"
conferir "e sem informação, porque o macOS é provado no CI" nao "$(tem 'INFO   macOS')"

maquina windows uname=MINGW64_NT-10.0
rodar > /dev/null
conferir "Windows fora do WSL recebe a informação" sim "$(tem 'INFO   Windows fora do WSL')"

maquina so-claude opencode=- node=-
conferir "sem opencode e sem node, quem usa só o Claude Code passa" 0 "$(rodar)"

printf 'conferir-maquina: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
