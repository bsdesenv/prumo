#!/bin/sh
# O fluxo real (instalar, atualizar e remover) com cada opcional sozinho, com todos e com nenhum
# (V6). Os opcionais saem do catálogo do maquina.json: com 8 deles são 10 voltas, no clone do kit, a
# porta que o instalacao.test.sh já usa (a porta npm tem o portas.test.sh; o motor é o mesmo). Em cada
# volta: o instalar termina sem "saiu N" e com a peça de cada opcional só quando ele está ligado; o
# settings.json fica igual ao modelo, e os comandos que não barram (o statusLine e os avisos) saem com 0
# com ou sem a peça; o atualizar, no diagnóstico e no --aplicar, sai com 0 e não mexe no arquivo; o remover
# reconhece tudo e não deixa arquivo do kit. Por fim, o mutante: um comando do modelo volta ao formato
# antigo, sem a conferência da peça, e a volta com o opcional desligado tem de falhar.
#
# Uso: sh fluxo-opcionais.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
export HOME="$T/home" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
export PYTHONDONTWRITEBYTECODE=1
unset PRUMO
mkdir -p "$HOME"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main
inicio=$(date +%s)
ok=0
falhas=0
conferir() {
  if [ "$2" = "$3" ]; then
    ok=$((ok + 1))
  else
    falhas=$((falhas + 1))
    printf 'FALHA  %s (esperado %s, veio %s)\n' "$1" "$2" "$3"
  fi
}

# O kit na pasta de cima: o HEAD, com os motores e o modelo do working tree por cima (o clone segue
# limpo para o --aplicar). $1 é a pasta; $2, o modelo de settings.json que ela leva.
montar_kit() {
  git clone -q "$KIT" "$1"
  for f in instalar.py atualizar.py remover.py problemas.py maquina.json; do cp "$KIT/$f" "$1/$f"; done
  cp "$2" "$1/pecas/claude/settings.json"
  rm -rf "$1/instalador" "$1/pecas/scripts"
  cp -R "$KIT/instalador" "$1/instalador"
  cp -R "$KIT/pecas/scripts" "$1/pecas/scripts"
  rm -rf "$1/instalador/__pycache__"
  (cd "$1" && git add -A && { git diff --cached --quiet || git commit -q -m "kit do working tree"; })
}

# Os opcionais do catálogo, e a volta de cada um: nenhum, todos e cada um sozinho.
python3 - "$KIT/maquina.json" > "$T/opcionais.txt" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    print(" ".join(json.load(f)["opcionais"]))
PY
OPCIONAIS=$(cat "$T/opcionais.txt")
[ -n "$OPCIONAIS" ]
conferir "o catálogo de opcionais do maquina.json não está vazio" 0 $?

# O que cada opcional liga: destino e estado esperado ($1 é a lista dos ligados, separada por vírgula).
esperado() {
  python3 - "$KIT/maquina.json" "$1" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    m = json.load(f)
ligados = [o for o in sys.argv[2].split(",") if o]
for p in m["pecas"] + m["instancias"]:
    if p.get("opcional"):
        print(("sim " if p["opcional"] in ligados else "nao ") + p["destino"])
PY
}

# Roda os comandos que não barram do settings.json instalado (o statusLine e cada hook sem onFailure
# block), no projeto e como o Claude Code os chama: CLAUDE_PROJECT_DIR e a entrada {}. Imprime
# "<quantos> <os que não saíram com 0>".
rodar_avisos() {
  python3 - "$1" <<'PY'
import json
import os
import subprocess
import sys

proj = sys.argv[1]
with open(os.path.join(proj, ".claude", "settings.json"), encoding="utf-8") as f:
    modelo = json.load(f)
cmds = [("statusLine", modelo["statusLine"]["command"])]
for evento, grupos in modelo["hooks"].items():
    for g in grupos:
        for h in g["hooks"]:
            if h.get("onFailure") != "block":
                cmds.append((evento, h["command"]))
ruins = []
for rotulo, cmd in cmds:
    r = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True, cwd=proj, timeout=60,
                       env={**os.environ, "CLAUDE_PROJECT_DIR": proj})
    if r.returncode != 0:
        ruins.append("%s=%d" % (rotulo, r.returncode))
print(len(cmds), " ".join(ruins))
PY
}

# Uma volta: o fluxo inteiro num projeto novo. $1 é o nome; $2, os opcionais ligados (vírgula); $3, o kit.
volta() {
  nome=$1
  ligados=$2
  K=$3
  A="$T/v-$nome"
  mkdir -p "$A"
  (cd "$A" && git init -q)
  set -- --runtimes claude,opencode --ignorar nao --trava nao --sem-perguntas
  for op in $OPCIONAIS; do
    case ",$ligados," in
      *",$op,"*) set -- "$@" --opcional "$op=sim" ;;
      *) set -- "$@" --opcional "$op=nao" ;;
    esac
  done

  # 1. O instalar: sai 0, sem "saiu N", com o settings.json igual ao modelo e a peça de cada opcional
  # só com ele ligado.
  python3 "$K/instalar.py" --projeto "$A" "$@" > "$T/$nome.instalar" 2>&1
  conferir "$nome: o instalar sai 0" 0 $?
  conferir "$nome: o instalar não diz que o atualizar saiu com erro" 0 "$(grep -cE 'saiu [0-9]' "$T/$nome.instalar")"
  cmp -s "$A/.claude/settings.json" "$K/pecas/claude/settings.json"
  conferir "$nome: o settings.json instalado é igual ao modelo" 0 $?
  esperado "$ligados" > "$T/$nome.esperado"
  while read -r estado destino; do
    if [ -e "$A/$destino" ]; then achou=sim; else achou=nao; fi
    conferir "$nome: $destino (opcional ligado: $estado)" "$estado" "$achou"
  done < "$T/$nome.esperado"
  avisos=$(rodar_avisos "$A")
  [ "${avisos%% *}" -gt 0 ]
  conferir "$nome: há comandos que não barram para rodar" 0 $?
  conferir "$nome: os comandos que não barram saem com 0" "" "$(printf '%s' "${avisos#* }" | tr -d ' ')"

  # 2. O atualizar: o diagnóstico e o --aplicar saem 0, e o settings.json segue igual ao modelo.
  (cd "$A" && python3 "$K/atualizar.py") > "$T/$nome.diag" 2>&1
  conferir "$nome: o diagnóstico do atualizar sai 0" 0 $?
  conferir "$nome: o diagnóstico não acusa cópia direta fora de dia" 0 \
    "$(grep -cE '^ *(falta|defasada|editada|modo|merge|fork) ' "$T/$nome.diag")"
  (cd "$A" && python3 "$K/atualizar.py" --aplicar) > "$T/$nome.aplicar" 2>&1
  conferir "$nome: o atualizar --aplicar sai 0" 0 $?
  cmp -s "$A/.claude/settings.json" "$K/pecas/claude/settings.json"
  conferir "$nome: o atualizar deixa o settings.json igual ao modelo" 0 $?

  # 3. O remover: reconhece o que é do kit, sai 0 e não deixa arquivo (só o .git).
  python3 "$K/remover.py" --projeto "$A" --spec --memoria --sem-perguntas > "$T/$nome.remover" 2>&1
  conferir "$nome: o remover sai 0" 0 $?
  conferir "$nome: o remover não deixa pendência" 1 "$(grep -c 'nada pendente' "$T/$nome.remover")"
  sobrou=$(find "$A" -path "$A/.git" -prune -o -type f -print | wc -l | tr -d ' ')
  conferir "$nome: nenhum arquivo do kit sobra depois do remover" 0 "$sobrou"
}

montar_kit "$T/kit" "$KIT/pecas/claude/settings.json"

# As voltas: nenhum, todos e cada um sozinho. Só imprime as falhas, e uma linha por volta.
todos=$(printf '%s' "$OPCIONAIS" | tr ' ' ',')
for v in "nenhum:" "todos:$todos"; do
  f0=$falhas
  volta "${v%%:*}" "${v#*:}" "$T/kit"
  printf 'volta %-26s %s\n' "${v%%:*}" "$([ "$falhas" -eq "$f0" ] && echo ok || echo FALHOU)"
done
for o in $OPCIONAIS; do
  f0=$falhas
  volta "so-$o" "$o" "$T/kit"
  printf 'volta %-26s %s\n' "so-$o" "$([ "$falhas" -eq "$f0" ] && echo ok || echo FALHOU)"
done

# O mutante: num kit à parte, o comando do aviso do custo volta ao formato antigo (sem a conferência da
# peça). Com o custo desligado, o comando chama uma peça que não existe e barra: a volta tem de falhar.
python3 - "$KIT/pecas/claude/settings.json" "$T/mutante.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    modelo = json.load(f)
achou = 0
for grupos in modelo["hooks"].values():
    for g in grupos:
        for h in g["hooks"]:
            if "aviso-consumo.py" in h["command"] and "|| exit 0; " in h["command"]:
                h["command"] = h["command"].split("|| exit 0; ", 1)[1]
                achou += 1
if not achou:
    sys.exit("o modelo não tem mais o comando do aviso-consumo no formato com conferência")
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump(modelo, f, ensure_ascii=False, indent=2)
PY
conferir "o mutante se monta a partir do modelo" 0 $?
montar_kit "$T/kit-mutante" "$T/mutante.json"
f0=$falhas
(volta mutante "" "$T/kit-mutante"; [ "$falhas" -eq "$f0" ]) > "$T/mutante.out" 2>&1
r=$?
conferir "o mutante (comando sem a conferência da peça) faz a volta falhar" 1 "$([ "$r" -ne 0 ] && echo 1 || echo 0)"
primeira=$(grep -m 1 FALHA "$T/mutante.out" || true)
printf 'mutante: a volta falhou em: %s\n' "${primeira:-nenhuma linha (inesperado)}"

fim=$(date +%s)
printf 'fluxo-opcionais: %s ok, %s falha(s), %ss\n' "$ok" "$falhas" "$((fim - inicio))"
[ "$falhas" -eq 0 ]
