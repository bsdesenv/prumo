#!/bin/sh
# Confere a máquina antes de instalar ou atualizar o ambiente de IA num projeto. É o primeiro comando
# dos dois roteiros, e quem o roda é o agente: o usuário só clona o kit e pede. Não escreve nada.
#
# Falta de git, de bash ou de python3 (ou python3 abaixo da mínima) sai com 1 e diz o que instalar:
# sem eles as travas barram toda chamada e o roteiro não roda. O resto só avisa: o node serve ao
# opencode e ao versionamento pelo commit; o opencode na 2.x perde a trava de comando destrutivo; o
# Claude Code antes da 2.1.295 deixa passar a chamada quando a trava falha. Windows fora do WSL e
# macOS recebem uma linha de informação, porque o kit é provado em Linux e no WSL2.
#
# Uso, de qualquer pasta: sh conferir-maquina.sh

PY_MIN_MAIOR=3
PY_MIN_MENOR=8   # a sintaxe dos scripts do kit pede a 3.8, e o CI roda os harnesses nela
CLAUDE_MIN=2.1.295

falta=0
ok() { printf 'ok     %s\n' "$1"; }
falta() { printf 'FALTA  %s\n' "$1"; falta=1; }
aviso() { printf 'AVISO  %s\n' "$1"; }
info() { printf 'INFO   %s\n' "$1"; }
primeira() { "$@" 2>/dev/null | { IFS= read -r l; printf '%s' "$l"; }; }
# 0 quando a versão $1 (x.y.z) é menor que $2
menor_que() {
  printf '%s\n%s\n' "$1" "$2" | awk -F. 'NR == 1 { split($0, a, ".") } NR == 2 { split($0, b, ".")
    for (i = 1; i <= 3; i++) { if (a[i] + 0 < b[i] + 0) exit 0; if (a[i] + 0 > b[i] + 0) exit 1 } exit 1 }'
}

if command -v git > /dev/null 2>&1; then ok "git"; else falta "git: instale pelo gerenciador de pacotes do sistema"; fi
if command -v bash > /dev/null 2>&1; then ok "bash"; else falta "bash: instale pelo gerenciador de pacotes do sistema"; fi
if command -v python3 > /dev/null 2>&1; then
  v=$(primeira python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
  maior=${v%%.*}
  menor=${v#*.}
  case "$maior$menor" in
    '' | *[!0-9]*) falta "python3 instalado mas não roda; o kit pede o $PY_MIN_MAIOR.$PY_MIN_MENOR ou mais novo" ;;
    *)
      if [ "$maior" -gt "$PY_MIN_MAIOR" ] || { [ "$maior" -eq "$PY_MIN_MAIOR" ] && [ "$menor" -ge "$PY_MIN_MENOR" ]; }; then
        ok "python3 $v"
      else
        falta "python3 $v: o kit pede o $PY_MIN_MAIOR.$PY_MIN_MENOR ou mais novo"
      fi
      ;;
  esac
else
  falta "python3: instale o $PY_MIN_MAIOR.$PY_MIN_MENOR ou mais novo; sem ele as travas barram toda chamada"
fi

if command -v node > /dev/null 2>&1; then
  ok "node $(primeira node --version)"
else
  aviso "node ausente: o opencode e o versionamento pelo commit precisam dele"
fi
if command -v opencode > /dev/null 2>&1; then
  vo=$(primeira opencode --version)
  case " $vo" in
    *" 2."* | *" v2."*) aviso "opencode $vo: o kit fica na linha 1.x, porque na 2.x a trava de comando destrutivo some sem erro" ;;
    *) ok "opencode $vo" ;;
  esac
fi
if command -v claude > /dev/null 2>&1; then
  vc=$(primeira claude --version)
  vc=${vc%% *}
  if menor_que "$vc" "$CLAUDE_MIN"; then
    aviso "Claude Code $vc: abaixo do $CLAUDE_MIN, a trava que falha sem decidir deixa a chamada passar"
  else
    ok "Claude Code $vc"
  fi
fi

case $(primeira uname -s) in
  Darwin) info "macOS: o kit é provado em Linux e no WSL2, e aqui pode haver diferença" ;;
  MINGW* | MSYS* | CYGWIN*) info "Windows fora do WSL não é suportado: use o WSL2" ;;
esac

if [ "$falta" -ne 0 ]; then
  echo "conferir-maquina: falta requisito. Instale o que está acima e peça de novo."
  exit 1
fi
echo "conferir-maquina: máquina pronta"
