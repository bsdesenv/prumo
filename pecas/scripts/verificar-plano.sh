#!/bin/sh
# Valida o grafo de execucao de uma feature: dependencias, etapas, donos de arquivo e de contrato.
#
# Uso:
#   sh spec/_fontes/verificar-plano.sh                      # todas as features com bloco ```plano
#   sh spec/_fontes/verificar-plano.sh spec/features/x.md   # uma feature
#   sh spec/_fontes/verificar-plano.sh --dados spec/features/x.md   # so os dados do plano, sem conferir prompt
#   sh spec/_fontes/verificar-plano.sh --donos [<plano ou pasta>]   # o dono de cada arquivo, nos planos em execucao
#   sh spec/_fontes/verificar-plano.sh --ids [<plano ou pasta>]     # o maior id T- em uso e onde o plano novo comeca
#   sh spec/_fontes/verificar-plano.sh --montagem                   # os casos de montagem, por plano e por classe
#
# Comunicado de montagem: o texto, logo depois do `@<sha>`, comeca por `MONTAGEM <classe>:`. A classe e um
# `### <classe>` do catalogo erros-de-montagem.md, ou `nova`; fora disso e FALHA. O catalogo fica ao lado
# deste script (projeto) ou em ../spec/templates/ (kit); sem ele a classe nao se confere e sai AVISO.
# O `--montagem` le o `## Comunicados` dos planos de docs/plans e spec/features, pela data do nome (o
# formato de `docs/plans/<...>-` no spec/convencoes-processo.md, DDMMAA sem ele), e imprime:
#   montagem <plano> <total> <classe>=<n>...      uma por plano com caso
#   classe <classe> <n>                           uma por classe
#   para o kit:                                   so com caso `nova` sem `fechado:`, e abaixo um por
#     <id> <texto>                                linha, com dois espacos de recuo
# `mesmo caso:` nao conta como caso. Sai 0; qualquer argumento depois dele sai 2.
#
# Com um plano aberto (D1: proposto ou em execucao, com tarefa nao concluida), o plano e conferido
# sozinho e depois contra os outros planos abertos da pasta dele: id repetido, arquivo em dois donos
# e `depois:` (D1, D2, D3 e D12). Com um so plano aberto a saida e a de sempre.
# Conflito de arquivo ou de id entre dois planos em execucao e FALHA nos dois; so convivem se um declara
# `depois: <o outro>` (so no bloco `plano`; prosa `> ... depois:` no cabecalho nao conta). O que declara
# espera, verde, enquanto nenhuma tarefa dele comecou, e reprova se ja comecou com o citado aberto. Ciclo
# de `depois:` reprova. O plano que a conferencia conjunta reprova, e o que espera, ficam fora do `--donos`
# (a causa vai ao stderr).
#
# O bloco vive na secao "Grafo de execucao" da feature e e a fonte executavel das tarefas. O
# formato esta em spec/_fontes/feature.md. O script nao executa nada do plano: so prova que o
# grafo e aciclico, que os arquivos de cada etapa sao disjuntos, que cada contrato tem um dono e
# que nenhum consumidor comeca antes do dono.
#
# Sai 0 com o resumo das etapas, ou 1 com uma linha FALHA por problema. Nao tem dependencia alem de
# awk POSIX: roda em qualquer projeto, sem yq, sem python.

set -u

dir=$(cd "$(dirname "$0")" && pwd)
case "$dir" in
  */spec/_fontes) raiz=$(cd "$dir/../.." && pwd) ;;
  *) raiz=$dir ;;
esac

# O catalogo das classes de montagem (D4): ao lado do script (projeto) ou nos templates (kit).
catalogo=""
for c in "$dir/erros-de-montagem.md" "$dir/../spec/templates/erros-de-montagem.md"; do
  [ -f "$c" ] || continue
  catalogo=$c
  break
done

# A raiz do projeto do plano, base dos caminhos do `escreve`: a primeira pasta acima dele com `.git`
# ou `spec/_fontes`. Sai do plano, e nao do cwd nem do script, que no kit nao mora na raiz.
raiz_do_plano() {
  b=$(dirname "$1")
  while [ "$b" != / ] && [ ! -e "$b/.git" ] && [ ! -d "$b/spec/_fontes" ]; do
    b=$(dirname "$b")
  done
  [ "$b" != / ] || b=$raiz
  printf '%s\n' "$b"
}

validar() {
  awk -v arquivo="$1" -v base="$(raiz_do_plano "$1")" -v dados="${2:-0}" -v catalogo="$catalogo" '
function trim(s) {
  sub(/^[ \t\r]+/, "", s)
  sub(/[ \t\r]+$/, "", s)
  return s
}
function erro(msg) {
  erros[++nerros] = msg
}
# Id de comunicado (D5): `C-ddmmaa-hhmm-` e a frente, com sufixo `b`, `c`... no fim. Sem `{n}`: o awk
# da casa e o mawk, e o POSIX basico nao tem intervalo.
function idok(s) {
  return s ~ /^C-[0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]-[a-z0-9][a-z0-9.-]*$/
}
# O sha curto logo depois do `:**`: ` @` com 7 a 40 hexadecimais, seguido de espaco ou do fim (AC-944).
function shaok(t,   s, n, c) {
  if (substr(t, 1, 2) != " @") return 0
  s = substr(t, 3)
  n = 0
  while (n < length(s) && index("0123456789abcdef", substr(s, n + 1, 1)) > 0) n++
  if (n < 7 || n > 40) return 0
  c = substr(s, n + 1, 1)
  return (c == "" || c == " " || c == "\t" || c == "\r")
}
# Uma linha `- ` do `## Comunicados` exato (T-911, D5): a entrada (`- **C-id → destino:**`), o `mesmo caso:`
# e o `fechado:` (`- **... C-id · dd/mm/aaaa:**`). Fora dessas formas e FALHA, e sem `@<sha>` depois do `:**`
# tambem. O dono (a subsecao `### Frente <n>`) so vale para a entrada. Id repetido e o dono saem aqui; o
# destino e a citacao so a conferencia conjunta sabe, e vao ao --registro.
function comentrada(l,   r, tipo, ck, p, k, cab, tail, sep, j, id, dest, dt, fr, txt, cl) {
  r = l
  sub(/^-[ \t]+/, "", r)
  if (substr(r, 1, 2) != "**") { erro("comunicado fora do formato: " trim(l)); return }
  r = substr(r, 3)
  tipo = "entrada"; ck = "e"
  p = "mesmo caso: "
  if (substr(r, 1, length(p)) == p) { tipo = "mesmo caso"; ck = "m"; r = substr(r, length(p) + 1) }
  else {
    p = "fechado: "
    if (substr(r, 1, length(p)) == p) { tipo = "fechado"; ck = "f"; r = substr(r, length(p) + 1) }
  }
  k = index(r, ":**")
  if (k == 0) { erro("comunicado fora do formato: " trim(l)); return }
  cab = substr(r, 1, k - 1)
  tail = substr(r, k + 3)
  dest = "-"
  if (ck == "e") {
    sep = " → "
    j = index(cab, sep)
    if (j == 0) { erro("comunicado fora do formato: " trim(l)); return }
    id = substr(cab, 1, j - 1)
    dest = substr(cab, j + length(sep))
    if (dest !~ /^[a-z0-9][a-z0-9.-]*$/) { erro("comunicado fora do formato: " trim(l)); return }
  } else {
    sep = " · "
    j = index(cab, sep)
    if (j == 0) { erro("comunicado fora do formato: " trim(l)); return }
    id = substr(cab, 1, j - 1)
    dt = substr(cab, j + length(sep))
    if (dt !~ /^[0-9][0-9]\/[0-9][0-9]\/[0-9][0-9][0-9][0-9]$/) { erro("comunicado fora do formato: " trim(l)); return }
  }
  if (!idok(id)) { erro("comunicado fora do formato: " trim(l)); return }
  if (!shaok(tail)) erro(tipo " sem @<sha curto> depois do :**: " id)
  if (ck == "e") {
    if (id in vistos) erro("id repetido: " id)
    vistos[id] = 1
    if (comfr != "") {
      # A frente do id sai depois do `C-ddmmaa-hhmm-` (14 caracteres) e sem o sufixo de mesmo minuto.
      fr = substr(id, 15)
      if (fr ~ /\.[0-9]+[a-z]+$/) sub(/[a-z]+$/, "", fr)
      if (fr != pnc "." comfr) erro("entrada da frente " fr " sob ### Frente " comfr ": " id)
    }
  }
  ncom++
  ctipo[ncom] = ck; cid[ncom] = id; cdest[ncom] = dest
  # O prefixo `MONTAGEM <classe>:` e o comeco do texto, depois do `@<sha> ` (D1).
  if (!shaok(tail)) return
  txt = tail
  sub(/^ @[0-9a-f]+/, "", txt)
  txt = trim(txt)
  if (!match(txt, /^MONTAGEM [^ \t:]+:/)) return
  cl = substr(txt, 10, RLENGTH - 10)
  gsub(/\t/, " ", txt)
  cclasse[ncom] = cl; ctexto[ncom] = txt
  if (cl == "nova") return
  if (catalogo == "") semcat++
  else if (!(cl in classes)) erro("classe de montagem fora do catalogo: " cl " em " id)
}
# O degrau fala por erro no plano com `Verificação:` e por aviso nos mais antigos (D5).
function degrau(msg) {
  if (anyver) erro(msg)
  else avdegrau = avdegrau (avdegrau == "" ? "" : "; ") msg
}
# O caminho do projeto entre aspas simples, para o shell (o `\047` dentro do caminho vira `\047\\\047\047`).
function entre_aspas(c,   n, q, k, s) {
  n = split(base "/" c, q, "\047")
  s = q[1]
  for (k = 2; k <= n; k++) s = s "\047\\\047\047" q[k]
  return "\047" s "\047"
}
# Diretorio: o caminho com `/` no fim, ou o que ja e pasta no disco. O que ainda nao existe e
# arquivo a criar. O awk POSIX nao testa pasta, e o caminho vai entre aspas simples para o shell.
function ehdir(c) {
  if (c == "") return 0
  if (substr(c, length(c), 1) == "/") return 1
  return system("test -d " entre_aspas(c)) == 0
}
# Os arquivos sob a pasta c com uma linha `<!-- Gerado por` (o achador da marca, que marca_de confere):
# ficam em gerados, de 1 a ngerados, como caminho do projeto.
function gerados_sob(c,   cmd, l) {
  split("", gerados); ngerados = 0
  sub(/\/+$/, "", c)
  if (c == "") return
  cmd = "grep -rIl --exclude-dir=.git -e \047^<!-- Gerado por\047 -- " entre_aspas(c) " 2>/dev/null"
  while ((cmd | getline l) > 0)
    if (index(l, base "/") == 1) gerados[++ngerados] = substr(l, length(base) + 2)
  close(cmd)
}
function par(i, j) {
  return (i < j) ? i SUBSEP j : j SUBSEP i
}
# A marca de gerado (D17): a linha que COMECA por `<!-- Gerado por`, em qualquer ponto antes do primeiro
# `## ` do arquivo (ou no arquivo todo, se ele nao tem `## `). A linha que so cita a marca, ou a marca
# depois do primeiro `## `, nao conta. Devolve 1 com marca, e deixa em marca_fonte o que vem depois de
# `a partir de `, sem o ponto final: o diretorio ou o arquivo que gera a copia.
function marca_de(caminho,   f, l, k, t, achou) {
  marca_fonte = ""
  # O mawk aborta ao ler pasta, e o `escreve` aceita pasta sem a barra no fim.
  if (caminho == "" || ehdir(caminho)) return 0
  f = base "/" caminho
  achou = 0
  while ((getline l < f) > 0) {
    if (l ~ /^## /) break
    if (index(l, "<!-- Gerado por") == 1) { achou = 1; break }
  }
  close(f)
  if (!achou) return 0
  k = index(l, " a partir de ")
  if (k > 0) {
    t = substr(l, k + 13)
    sub(/[ \t].*$/, "", t)
    sub(/\.$/, "", t)
    marca_fonte = t
  }
  return 1
}
# Escrever na fonte da marca: o caminho exato, ou qualquer caminho sob o diretorio dela (o prefixo vale
# com a barra: `manutencao/agentes-x/` nao e `manutencao/agentes/`). A barra final, de um lado ou do
# outro, nao conta: o `escreve` aceita a pasta com e sem ela.
function sob_a_fonte(q, fonte) {
  sub(/^\.\//, "", q); sub(/^\.\//, "", fonte)
  sub(/\/+$/, "", q); sub(/\/+$/, "", fonte)
  if (fonte == "") return 0
  if (q == fonte) return 1
  return index(q, fonte "/") == 1
}
# D17: o arquivo gerado arq, escrito pelo item i dos n do `escreve` (ps), pede a fonte da marca no mesmo `escreve`.
function confere_gerado(arq, i, n, ps,   x, achou, fonte) {
  if (!marca_de(arq)) return
  fonte = marca_fonte
  achou = 0
  for (x = 1; x <= n; x++)
    if (x != i && sob_a_fonte(trim(ps[x]), fonte)) achou = 1
  if (!achou)
    erro(tid[atual] ": escreve em arquivo gerado: " arq " (edite " (fonte == "" ? "a fonte" : fonte) ")")
}
# Caminho de trava (D5): a lista do kit e os padroes ERE de `spec/trava.txt` do projeto.
function trava_de(c,   b, k) {
  sub(/^\.\//, "", c)
  b = c; sub(/^.*\//, "", b)
  if (index("/" c "/", "/hooks/")) return 1
  if (index("/" c "/", "/opencode/plugins/")) return 1
  if (index("/" c "/", "/.githooks/")) return 1
  if (b == "settings.json" || b == "settings.local.json" || b == "opencode.json") return 1
  if (b ~ /^verificar-.*\.sh$/) return 1
  for (k = 1; k <= ntrava; k++) if (c ~ trava[k]) return 1
  return 0
}
# Um item de verificacao em palavras e separadores (`&&`, `||`, `;`, `|`, quebra de linha), respeitando
# as aspas: o resultado fica em tkw (a palavra ou o separador) e tko (1 no separador), de 1 a ntk.
function palavras_do_item(s,   n, i, c, q, tok, tem) {
  split("", tkw); split("", tko); ntk = 0
  n = length(s); q = ""; tok = ""; tem = 0
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (q != "") {
      if (q == "\"" && c == "\\" && i < n) { tok = tok substr(s, ++i, 1); continue }
      if (c == q) q = ""; else tok = tok c
      continue
    }
    if (c == "\047" || c == "\"") { q = c; tem = 1; continue }
    if (c == "\\" && i < n) { tok = tok substr(s, ++i, 1); tem = 1; continue }
    if (c == " " || c == "\t" || c == "\r") {
      if (tem) { tkw[++ntk] = tok; tko[ntk] = 0 }
      tok = ""; tem = 0
      continue
    }
    if (c == ";" || c == "&" || c == "|" || c == "\n") {
      if (tem) { tkw[++ntk] = tok; tko[ntk] = 0 }
      tok = ""; tem = 0
      if ((c == "&" || c == "|") && substr(s, i + 1, 1) == c) i++
      tkw[++ntk] = c; tko[ntk] = 1
      continue
    }
    tok = tok c; tem = 1
  }
  if (tem) { tkw[++ntk] = tok; tko[ntk] = 0 }
}
# A pasta que contem o plano (caminho do projeto), no `grep -r`: a que e ancestral do caminho do plano.
function ancestral_do_plano(f) {
  if (index(f, base "/") == 1) f = substr(f, length(base) + 2)
  sub(/\/+$/, "", f)
  if (f == ".") return 1
  sub(/^(\.\/)+/, "", f)
  if (f == "") return 0
  return index(plano_rel "/", f "/") == 1
}
# O `grep` das palavras a..b le o proprio plano com padrao que sempre casa? Le o plano o `grep` cujo
# arquivo e o caminho do plano ou a variavel que o item atribui a ele, e com `-r` tambem a pasta que o
# contem; sem arquivo ele le a saida de um comando e passa. O padrao esta na propria linha da
# verificacao, e so uma ancora (`^` ou `[`) o tira dela: cada padrao (`-e` a `-e`) vale sozinho, e com
# `-F` o `^` e o `[` sao literais e nao ancoram.
function grep_le_plano(a, b,   k, x, n, c, ch, resto, fixo, rec, np, tempat, fim, f, v, le, pn) {
  split("", gpat); np = 0
  tempat = 0; fim = 0; le = 0; rec = 0
  fixo = (tkw[a - 1] ~ /(^|\/)fgrep$/)
  for (k = a; k <= b; k++) {
    x = tkw[k]
    if (!fim && x == "--") { fim = 1; continue }
    if (!fim && x ~ /^-./) {
      if (x ~ /^--/) {
        if (x == "--fixed-strings") fixo = 1
        else if (x == "--recursive" || x == "--dereference-recursive") rec = 1
        else if (x ~ /^--regexp=/) { gpat[++np] = substr(x, 10); tempat = 1 }
        else if (x == "--regexp") { k++; gpat[++np] = tkw[k]; tempat = 1 }
        else if (x ~ /^--file(=|$)/) { if (x == "--file") k++; gpat[++np] = "^"; tempat = 1 }
        else if (x ~ /^--(max-count|after-context|before-context|include|exclude|exclude-dir)$/) k++
        continue
      }
      n = length(x)
      for (c = 2; c <= n; c++) {
        ch = substr(x, c, 1)
        if (ch == "F") fixo = 1
        else if (ch == "r" || ch == "R") rec = 1
        else if (ch ~ /[efmABCdD]/) {
          resto = substr(x, c + 1)
          if (resto == "") { k++; resto = tkw[k] }
          if (ch == "e") { gpat[++np] = resto; tempat = 1 }
          else if (ch == "f") { gpat[++np] = "^"; tempat = 1 }
          break
        }
      }
      continue
    }
    if (!tempat) { gpat[++np] = x; tempat = 1; continue }
    f = x
    if (index(f, "$") == 1) {
      v = substr(f, 2)
      sub(/^[{]/, "", v); sub(/[}]$/, "", v)
      if (v in vars) f = vars[v]
    }
    pn = f; sub(/^.*\//, "", pn)
    if (pn == pnc ".md" || (rec && ancestral_do_plano(f))) le = 1
  }
  if (!le) return 0
  for (k = 1; k <= np; k++)
    if (fixo || !(index(gpat[k], "^") || index(gpat[k], "["))) return 1
  return 0
}
function verifica_item(quem, s,   i, j, m, ini, cmd, v, nome) {
  palavras_do_item(s)
  split("", vars)
  ini = 1
  for (i = 1; i <= ntk; i++) {
    if (tko[i]) { ini = 1; continue }
    # `export` e `readonly` no comeco do comando so atribuem: `export P=<plano>; grep ... $P`.
    if (ini && (tkw[i] == "export" || tkw[i] == "readonly")) continue
    if (ini && tkw[i] ~ /^[A-Za-z_][A-Za-z0-9_]*=/) {
      v = tkw[i]
      nome = substr(v, 1, index(v, "=") - 1)
      vars[nome] = substr(v, index(v, "=") + 1)
      continue
    }
    ini = 0
  }
  i = 1
  while (i <= ntk) {
    j = i
    while (j <= ntk && !tko[j]) j++
    m = i
    while (m < j && tkw[m] ~ /^[A-Za-z_][A-Za-z0-9_]*=/) m++
    if (m < j) {
      cmd = tkw[m]
      sub(/^.*\//, "", cmd)
      if (tkw[m] != "!" && (cmd == "grep" || cmd == "egrep" || cmd == "fgrep"))
        if (grep_le_plano(m + 1, j - 1)) {
          erro(quem ": verificação lê o próprio plano com padrão sem âncora: sempre casa")
          return
        }
    }
    i = j + 1
  }
}
function overlap(a, b) {
  a = trim(a); b = trim(b)
  sub(/^\.\//, "", a); sub(/^\.\//, "", b)
  if (a == b) return 1
  if (substr(a, length(a), 1) == "/" && index(b, a) == 1) return 1
  if (substr(b, length(b), 1) == "/" && index(a, b) == 1) return 1
  if (index(b, a "/") == 1) return 1
  if (index(a, b "/") == 1) return 1
  return 0
}
function flush(   i, n, p, c, x, fonte, achou) {
  if (atual == 0) return
  if (refs[atual] == "") erro(tid[atual] ": falta refs")
  if (depende[atual] == "") erro(tid[atual] ": falta depende")
  if (escreve[atual] == "") erro(tid[atual] ": falta escreve")
  if (possui[atual] == "") erro(tid[atual] ": falta possui")
  if (le[atual] == "") erro(tid[atual] ": falta le")
  if (contexto[atual] == "") erro(tid[atual] ": falta contexto")
  if (prova[atual] == "") erro(tid[atual] ": falta prova")
  if (verifica[atual] == "") erro(tid[atual] ": falta verifica")
  if (executor[atual] == "") erro(tid[atual] ": falta executor")
  if (status[atual] !~ /^(pendente|em-andamento|concluida)$/)
    erro(tid[atual] ": status invalido: " status[atual])
  if (executor[atual] ~ /^(navegador|levantamento|explore)$/)
    erro(tid[atual] ": executor " executor[atual] " so le: tela vai no gate da etapa, levantamento no PLAN")
  else if (executor[atual] != "" && executor[atual] !~ /^(sessao|sessão|principal|pleno|mecanico)$/)
    erro(tid[atual] ": executor invalido: " executor[atual])
  if (verifica[atual] == "-")
    erro(tid[atual] ": verifica nao pode ser -")
  else if (verifica[atual] != "" && status[atual] != "concluida")
    verifica_item(tid[atual], verifica[atual])
  if (prova[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/)
    erro(tid[atual] ": prova com placeholder")
  if (verifica[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/)
    erro(tid[atual] ": verifica com placeholder")
  if (contexto[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/)
    erro(tid[atual] ": contexto com placeholder")
  if (jpleno[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(jpleno[atual], "<") || index(jpleno[atual], ">"))
    erro(tid[atual] ": justificativa_pleno com placeholder")
  if (motivo_depende[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/)
    erro(tid[atual] ": motivo_depende com placeholder")
  # O degrau sai do que resta decidir: acima do mecanico, a tarefa nomeia a decisao. Tarefa
  # concluida fica de fora, para feature antiga nao ficar vermelha.
  if (decidir[atual] ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(decidir[atual], "<") || index(decidir[atual], ">"))
    erro(tid[atual] ": decidir com placeholder")
  else if (executor[atual] ~ /^(sessao|sessão|principal|pleno)$/ && status[atual] != "concluida") {
    if (decidir[atual] == "")
      erro(tid[atual] ": executor " executor[atual] " sem decidir: tarefa que o plano ja desenhou e do mecanico")
    else if (decidir[atual] == "-" || tolower(decidir[atual]) ~ /^(nada|nenhum|nenhuma)([^a-z]|$)/)
      erro(tid[atual] ": decidir sem decisao: tarefa que o plano ja desenhou e do mecanico")
  }

  n = split(escreve[atual], p, ",")
  for (i = 1; i <= n; i++) {
    p[i] = trim(p[i])
    if (p[i] == "-") { erro(tid[atual] ": escreve nao pode ser -"); continue }
    if (index(p[i], "*") || index(p[i], "?") || index(p[i], "["))
      erro(tid[atual] ": escreve com glob: " p[i])
    if (p[i] ~ /^\//)
      erro(tid[atual] ": escreve com caminho absoluto: " p[i])
    if (p[i] ~ /(^|\/)\.\.(\/|$)/)
      erro(tid[atual] ": escreve com ..: " p[i])
    if (p[i] ~ / /)
      erro(tid[atual] ": escreve com espaco: " p[i])
    if (index(p[i], "<") || index(p[i], ">"))
      erro(tid[atual] ": escreve com lacuna: " p[i])
    # D17: o arquivo com a marca de gerado so se escreve junto com a fonte dela (a tarefa concluida
    # fica de fora: o arquivo passou a ser gerado depois dela).
    # A pasta no `escreve` escreve cada arquivo dela: os que trazem a marca pedem a fonte do mesmo jeito.
    if (status[atual] != "concluida") {
      if (ehdir(p[i])) {
        gerados_sob(p[i])
        for (x = 1; x <= ngerados; x++) confere_gerado(gerados[x], i, n, p)
      } else confere_gerado(p[i], i, n, p)
    }
    w[atual, ++nw[atual]] = p[i]
  }

  n = split(possui[atual], p, ",")
  for (i = 1; i <= n; i++) {
    c = trim(p[i])
    if (c == "-") continue
    pos[atual, ++npos[atual]] = c
    if (c ~ / /) erro(tid[atual] ": contrato com espaco: " c)
    if (c ~ /^@/) erro(tid[atual] ": possui nao aceita @: " c)
    if (index(c, "<") || index(c, ">")) erro(tid[atual] ": possui com lacuna: " c)
    if ((atual SUBSEP c) in ownseen) continue
    ownseen[atual, c] = 1
    if (c in owner) erro(tid[atual] ": contrato " c " ja tem dono em " tid[owner[c]])
    else owner[c] = atual
  }

  n = split(le[atual], p, ",")
  for (i = 1; i <= n; i++) {
    c = trim(p[i])
    if (c == "-") continue
    if (c ~ / /) erro(tid[atual] ": le com espaco: " c)
    if (index(c, "<") || index(c, ">")) erro(tid[atual] ": le com lacuna: " c)
    rd[atual, ++nrd[atual]] = c
  }

  n = split(contexto[atual], p, ",")
  for (i = 1; i <= n; i++) {
    c = trim(p[i])
    sub(/#.*$/, "", c)
    if (c != "-" && c != "") ctx[atual, ++nctx[atual]] = c
  }
  atual = 0
}
BEGIN {
  inbloco = 0; viu = 0; atual = 0; nt = 0; nerros = 0; limite = 0
  justificativa = ""; parada = ""; motivo = ""; aviso = ""; cerca = 0
  curac = ""; emv = 0; nac = 0; anyver = 0; avdegrau = ""
  devs_v = ""; hubs_v = ""; nhub = 0; curus = ""
  comp_v = ""; statusplano = ""; depois_v = ""
  comsec = 0; comfr = ""; ncom = 0; pnc = arquivo; sub(/^.*\//, "", pnc); sub(/\.md$/, "", pnc)
  plano_rel = arquivo; if (index(plano_rel, base "/") == 1) plano_rel = substr(plano_rel, length(base) + 2); sub(/^(\.\/)+/, "", plano_rel)
  # Os padroes de trava do projeto (D5): `spec/trava.txt` na raiz, um ERE por linha, `#` comenta. Sem o
  # arquivo, so a lista do kit.
  ntrava = 0
  while ((getline tl < (base "/spec/trava.txt")) > 0) {
    sub(/[ \t]*#.*$/, "", tl)
    tl = trim(tl)
    if (tl != "") trava[++ntrava] = tl
  }
  close(base "/spec/trava.txt")
  semcat = 0
  if (catalogo != "") {
    while ((getline tl < catalogo) > 0)
      if (tl ~ /^### /) classes[trim(substr(tl, 5))] = 1
    close(catalogo)
  }
}
{
  line = $0
  # A linha de status do arquivo vivo (`> ... status: aprovado ...`) diz se o plano esta aberto (D1).
  if (!inbloco && statusplano == "" && line ~ /^>/ && match(line, /status: [a-z-]+/))
    statusplano = substr(line, RSTART + 8, RLENGTH - 8)
  if (!inbloco) {
    if (cerca > 0) {
      if (line ~ /^```+[ \t\r]*$/) {
        s = line; n = 0
        while (substr(s, 1, 1) == "`") { n++; s = substr(s, 2) }
        if (n >= cerca) cerca = 0
      }
      next
    }
    if (line ~ /^```plano[ \t\r]*$/) { inbloco = 1; viu = 1; curac = ""; next }
    if (line ~ /^```+/) {
      s = line; n = 0
      while (substr(s, 1, 1) == "`") { n++; s = substr(s, 2) }
      if (n >= 3) { cerca = n; next }
    }
    # Comunicados (T-911, D5): so o `## Comunicados` exato e conferido; o formato antigo, `## Comunicados
    # para a outra frente`, passa sem conferencia. A subsecao `### Frente <n>` marca o dono da entrada.
    if (line ~ /^##?[ \t]/) {
      comsec = (line ~ /^## Comunicados[ \t\r]*$/)
      comfr = ""
    } else if (line ~ /^###[ \t]/) {
      comfr = ""
      if (comsec && line ~ /^### Frente [0-9]+[ \t\r]*$/) {
        comfr = line
        sub(/^### Frente /, "", comfr)
        sub(/[ \t\r]+$/, "", comfr)
      }
    } else if (comsec && line ~ /^-[ \t]/) comentrada(line)
    # So o titulo define US e AC: o ID citado em prosa pode ser de outra feature.
    if (line ~ /^#+[ \t]/) curac = ""
    if (match(line, /^#+[ \t]+(US|AC)-[0-9]+/)) {
      s = substr(line, RSTART, RLENGTH)
      sub(/^#+[ \t]+/, "", s)
      if (s ~ /^AC-/ && !(s in corpo)) acs[++nac] = s
      corpo[s] = 1
      if (s ~ /^AC-/) { curac = s; emv = 0 }
      # A historia de cada AC: a frente que a divide em duas vira aviso.
      if (s ~ /^US-/) curus = s
      else usdeac[s] = curus
    } else if (curac != "") {
      # Corpo do AC. `Verificação:` marca o formato novo; antes dela, cada `Então` e `E` (com ou sem
      # negrito) e uma clausula; depois, o item numerado so conta se traz um comando entre crases.
      chk = line " "
      if (chk ~ /^[ \t]*(\*\*)?Verificação:(\*\*)?[ \t]/) { temver[curac] = 1; emv = 1; anyver = 1 }
      else if (emv) {
        if (chk ~ /^[ \t]*[0-9]+[.)][ \t]/ && chk ~ /`[^`]+`/) {
          nitem[curac]++
          # Cada trecho entre crases e um comando: o item com dois comandos (`a` e `b`) se confere por trecho.
          ncm = split(chk, cmdi, "`")
          for (cm = 2; cm <= ncm; cm += 2) { itac[++nitm] = curac; ittx[nitm] = cmdi[cm] }
        }
      }
      else if (chk ~ /^[ \t]*[-*][ \t]+(\*\*)?Então(\*\*)?[ \t,:]/) { nentao[curac]++; nclaus[curac]++ }
      else if (chk ~ /^[ \t]*[-*][ \t]+(\*\*)?E(\*\*)?[ \t,:]/) nclaus[curac]++
    }
    next
  }
  if (line ~ /^```[ \t\r]*$/) { flush(); inbloco = 0; next }
  if (line ~ /^[ \t\r]*$/) next
  if (line ~ /^###[ \t]+T-[0-9]+/) {
    flush()
    nt++
    atual = nt
    rest = line
    sub(/^###[ \t]+/, "", rest)
    id = rest
    sub(/[ \t].*$/, "", id)
    tid[nt] = id
    # O titulo sai sem o id, o travessao e o status: e o que o `--dados` imprime.
    ttl[nt] = rest
    sub(/^T-[0-9]+/, "", ttl[nt])
    ttl[nt] = trim(ttl[nt])
    if (index(ttl[nt], "—") == 1) ttl[nt] = trim(substr(ttl[nt], length("—") + 1))
    sub(/[ \t]*\[[a-z-]+\][ \t\r]*$/, "", ttl[nt])
    status[nt] = ""
    if (match(rest, /\[[a-z-]+\][ \t\r]*$/)) {
      st = substr(rest, RSTART + 1)
      sub(/\].*$/, "", st)
      status[nt] = st
    }
    next
  }
  if (line ~ /^[ \t]*-[ \t]*[a-z_][a-z0-9_]*:/ || line ~ /^[a-z_][a-z0-9_]*:/) {
    sline = line
    sub(/^[ \t]*-[ \t]*/, "", sline)
    i = index(sline, ":")
    campo = substr(sline, 1, i - 1)
    valor = trim(substr(sline, i + 1))
    if (atual == 0) {
      if (campo == "limite") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        if (valor !~ /^[0-9]+$/) erro("limite nao e inteiro: " valor)
        else limite = valor + 0
      }
      else if (campo == "justificativa" || campo == "parada" || campo == "motivo_serial") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        if (campo == "justificativa") justificativa = valor
        else if (campo == "parada") parada = valor
        else motivo = valor
      }
      else if (campo == "devs" || campo == "hubs") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        if (campo == "devs") devs_v = valor
        else hubs_v = valor
      }
      else if (campo == "compartilhados") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        comp_v = valor
      }
      else if (campo == "depois") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        if (valor == "" || valor == "-") erro("depois sem plano")
        else if (index(valor, "<") || index(valor, ">") || valor ~ /TODO/) erro("depois com lacuna")
        else depois_v = valor
      }
      else if (campo ~ /^dev_[0-9]+$/) {
        nd = substr(campo, 5) + 0
        if (nd in nome_dev) erro("dev repetido para a frente " nd)
        else if (valor == "" || valor == "-") erro("dev_" nd " sem nome")
        else if (index(valor, "<") || index(valor, ">") || valor ~ /TODO/) erro("dev_" nd " com lacuna")
        else nome_dev[nd] = valor
      }
      else erro("campo de cabecalho desconhecido: " campo)
    } else {
      if (campo !~ /^(refs|depende|escreve|possui|le|contexto|prova|verifica|executor|decidir|motivo_depende|frente|justificativa_pleno)$/) {
        erro(tid[atual] ": campo desconhecido: " campo)
      } else if (++visto_t[atual, campo] > 1) {
        erro(tid[atual] ": campo duplicado: " campo)
      } else if (campo == "refs") refs[atual] = valor
      else if (campo == "depende") depende[atual] = valor
      else if (campo == "escreve") escreve[atual] = valor
      else if (campo == "possui") possui[atual] = valor
      else if (campo == "le") le[atual] = valor
      else if (campo == "contexto") contexto[atual] = valor
      else if (campo == "prova") prova[atual] = valor
      else if (campo == "verifica") verifica[atual] = valor
      else if (campo == "executor") executor[atual] = valor
      else if (campo == "motivo_depende") motivo_depende[atual] = valor
      else if (campo == "decidir") decidir[atual] = valor
      else if (campo == "frente") frente[atual] = valor
      else if (campo == "justificativa_pleno") jpleno[atual] = valor
    }
    next
  }
  erro("linha fora do formato no bloco: " line)
}
END {
  flush()
  # --montagem: so os comunicados, mesmo de arquivo sem bloco plano.
  if (dados == 3) {
    for (c = 1; c <= ncom; c++) {
      if (ctipo[c] == "f") print "fechado\t" cid[c]
      else if (ctipo[c] == "e" && (c in cclasse)) print "caso\t" pnc "\t" cid[c] "\t" cclasse[c] "\t" ctexto[c]
    }
    exit 0
  }
  if (!viu) {
    nome = arquivo; sub(/^.*\//, "", nome)
    print "FALHA  " nome ": nenhum bloco plano"
    exit 1
  }
  if (nt == 0) erro("nenhuma tarefa no bloco")
  if (limite == 0) erro("limite ausente ou zero")
  if (justificativa == "") erro("justificativa ausente")
  if (limite > 8) aviso = "limite " limite " acima de 8: confirme a capacidade de revisao"
  if (justificativa ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(justificativa, "<") || index(justificativa, ">"))
    erro("justificativa com placeholder")
  if (parada ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(parada, "<") || index(parada, ">"))
    erro("parada com placeholder")
  if (motivo ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(motivo, "<") || index(motivo, ">"))
    erro("motivo_serial com placeholder")

  for (i = 1; i <= nt; i++) {
    if (tid[i] in idx) erro("tarefa duplicada: " tid[i])
    else idx[tid[i]] = i
  }

  for (i = 1; i <= nt; i++) {
    n = split(refs[i], arr, ",")
    for (j = 1; j <= n; j++) {
      t = trim(arr[j])
      if (t == "-") { erro(tid[i] ": refs nao pode ser -"); continue }
      if (t !~ /^(US|AC)-[0-9]+$/) { erro(tid[i] ": ref invalido: " t); continue }
      refl[i, ++nrefs[i]] = t
      if (!(t in corpo)) erro(tid[i] ": ref inexistente na feature: " t)
      else { coberto[t] = 1; if (status[i] != "concluida") aberto[t] = 1 }
    }
    n = split(depende[i], arr, ",")
    for (j = 1; j <= n; j++) {
      d = trim(arr[j])
      if (d == "-") continue
      if (!(d in idx)) { erro(tid[i] ": dependencia inexistente: " d); continue }
      if (d == tid[i]) { erro(tid[i] ": autodependencia"); continue }
      dep[i, ++ndep[i]] = idx[d]
      anc[i, idx[d]] = 1
    }
  }

  for (i = 1; i <= nt; i++)
    for (k = 1; k <= ndep[i]; k++) {
      d = dep[i, k]
      just = 0
      for (x = 1; x <= nw[i] && just == 0; x++)
        for (y = 1; y <= nw[d] && just == 0; y++)
          if (overlap(w[i, x], w[d, y])) just = 1
      for (x = 1; x <= nrd[i] && just == 0; x++)
        # O `in` antes de ler: em awk, ler owner[@Externo] cria a chave vazia, e o laco de donos
        # abaixo reprovava o contrato externo de toda tarefa que depende por motivo_depende.
        if ((rd[i, x] in owner) && owner[rd[i, x]] == d) just = 1
      if (!just && motivo_depende[i] == "")
        erro(tid[i] ": depende de " tid[d] " sem contrato ou arquivo; justifique em motivo_depende")
    }

  # Frentes: com devs 2 ou mais, cada tarefa diz de qual dev e. A frente 0 e a fundacao, que entra
  # antes das outras: nela ficam os contratos, os arquivos centrais e a dependencia entre frentes.
  # O mapa opcional `dev_<n>: <nome>` guarda quem pega cada frente; ele e preenchido quando o dev
  # assume, e o indice, o nome vazio e a frente repetida sao conferidos. O mesmo nome em duas ou mais
  # frentes passa: um dev pode ter varias frentes (D15).
  devs_n = 1
  if (devs_v != "") {
    if (devs_v !~ /^[0-9]+$/ || devs_v + 0 < 1) erro("devs nao e inteiro maior que zero: " devs_v)
    else devs_n = devs_v + 0
  } else {
    for (i = 1; i <= nt; i++) if (status[i] != "concluida") pendente = 1
    if (pendente) erro("falta devs: pergunte quantos devs trabalham na frente (1 e o padrao)")
  }
  for (nd in nome_dev) {
    if (devs_n < 2) erro("dev_" nd " so com devs 2 ou mais")
    else if (nd + 0 > devs_n) erro("dev_" nd " fora do intervalo: 0 a " devs_n)
  }
  n = split(hubs_v, p, ",")
  for (i = 1; i <= n; i++) {
    h = trim(p[i])
    if (h == "-" || h == "") continue
    if (index(h, "*") || index(h, "?") || index(h, "[")) erro("hubs com glob: " h)
    else hub[++nhub] = h
  }
  for (i = 1; i <= nt; i++) {
    if (devs_n >= 2) {
      if (frente[i] == "") erro(tid[i] ": falta frente (devs " devs_n ")")
      else if (frente[i] !~ /^[0-9]+$/ || frente[i] + 0 > devs_n)
        erro(tid[i] ": frente invalida: " frente[i] " (de 0 a " devs_n ")")
      else fr[i] = frente[i] + 0
    } else if (frente[i] != "") erro(tid[i] ": frente so com devs 2 ou mais")
  }
  if (devs_n >= 2) {
    for (i = 1; i <= nt; i++) {
      if (fr[i] == 0) continue
      for (c = 1; c <= npos[i]; c++)
        erro(tid[i] ": possui " pos[i, c] " fora da frente 0: o contrato e congelado na fundacao")
      for (x = 1; x <= nw[i]; x++)
        for (h = 1; h <= nhub; h++)
          if (overlap(w[i, x], hub[h]))
            erro(tid[i] ": escreve " w[i, x] ", arquivo central (" hub[h] "): so a frente 0 edita")
    }
    # Dependencia entre frentes so passa pela frente 0: frente i depende de 0 ou de si mesma.
    for (i = 1; i <= nt; i++)
      for (k = 1; k <= ndep[i]; k++) {
        d = dep[i, k]
        if (fr[d] != 0 && fr[d] != fr[i])
          erro(tid[i] " (frente " fr[i] ") depende de " tid[d] " (frente " fr[d] "): so a frente 0 pode ser dependencia")
      }
    # Um arquivo so em uma frente, com ou sem dependencia entre as tarefas.
    for (i = 1; i < nt; i++)
      for (j = i + 1; j <= nt; j++) {
        if (fr[i] == fr[j]) continue
        achou = ""
        for (x = 1; x <= nw[i] && achou == ""; x++)
          for (y = 1; y <= nw[j] && achou == ""; y++)
            if (overlap(w[i, x], w[j, y])) achou = w[i, x]
        if (achou != "")
          erro(tid[i] " (frente " fr[i] ") e " tid[j] " (frente " fr[j] ") escrevem " achou ": nenhum arquivo em duas frentes")
      }
    # Cada dev precisa de trabalho, e o desequilibrio grande vira aviso.
    for (i = 1; i <= nt; i++) nfr[fr[i]]++
    for (f = 1; f <= devs_n; f++)
      if (nfr[f] == 0) erro("frente " f " sem tarefa: um dev ficaria sem trabalho")
    mx = 0; mn = -1
    for (f = 1; f <= devs_n; f++) {
      if (nfr[f] > mx) mx = nfr[f]
      if (mn < 0 || nfr[f] < mn) mn = nfr[f]
    }
    if (mn > 0 && mx > 1.5 * mn)
      aviso = aviso (aviso == "" ? "" : "; ") "frentes desequilibradas: a maior tem " mx " tarefas e a menor " mn
    # Uma historia inteira numa frente so: ela sai em mais de uma frente de dev, aviso.
    for (i = 1; i <= nt; i++)
      for (x = 1; x <= nrefs[i]; x++) {
        t = refl[i, x]
        us = (t ~ /^US-/) ? t : usdeac[t]
        if (us == "" || fr[i] == 0) continue
        if (!((us SUBSEP fr[i]) in ufr)) { ufr[us, fr[i]] = 1; nufr[us]++ }
      }
    for (us in nufr)
      if (nufr[us] > 1)
        aviso = aviso (aviso == "" ? "" : "; ") us " sai em " nufr[us] " frentes: historia inteira numa frente so"
  }

  for (k = 1; k <= nt; k++)
    for (i = 1; i <= nt; i++)
      if (i == k || anc[i, k])
        for (j = 1; j <= nt; j++)
          if (anc[k, j]) anc[i, j] = 1
  ciclo = 0
  for (i = 1; i <= nt; i++)
    if (anc[i, i]) { erro("ciclo envolvendo " tid[i]); ciclo = 1 }

  if (!ciclo) {
    for (i = 1; i <= nt; i++) etapa[i] = 1
    for (iter = 1; iter <= nt; iter++)
      for (i = 1; i <= nt; i++)
        for (k = 1; k <= ndep[i]; k++)
          if (etapa[dep[i, k]] + 1 > etapa[i]) etapa[i] = etapa[dep[i, k]] + 1
    for (i = 1; i <= nt; i++) { largura[etapa[i]]++; if (etapa[i] > maxetapa) maxetapa = etapa[i] }
    if (largura[1] == 1 && nt > 1 && motivo == "") erro("etapa 1 com uma tarefa sem motivo_serial")
  }

  for (c in owner) {
    o = owner[c]
    if (nw[o] == 0) erro(tid[o] ": dono do contrato " c " nao escreve arquivo")
  }

  for (i = 1; i <= nt; i++)
    for (k = 1; k <= nrd[i]; k++) {
      c = rd[i, k]
      if (substr(c, 1, 1) == "@") continue
      if (!(c in owner)) { erro(tid[i] ": contrato sem dono no plano: " c " (use @" c " se for externo)"); continue }
      o = owner[c]
      if (o == i) continue
      if (!ciclo && anc[i, o] != 1)
        erro(tid[i] ": le " c " antes do dono " tid[o] " (dependencia ausente)")
      conflito[par(i, o)] = 1
      for (x = 1; x <= nw[i]; x++)
        for (y = 1; y <= nw[o]; y++)
          if (overlap(w[i, x], w[o, y]))
            erro(tid[i] ": le " c " e escreve arquivo do dono " tid[o] ": " w[i, x])
    }

  for (i = 1; i < nt; i++)
    for (j = i + 1; j <= nt; j++) {
      if (conflito[par(i, j)]) continue
      if (ciclo || anc[i, j] || anc[j, i]) continue
      if (devs_n >= 2 && fr[i] != fr[j]) continue  # entre frentes, a regra das frentes responde
      achou = ""
      for (x = 1; x <= nw[i] && achou == ""; x++)
        for (y = 1; y <= nw[j] && achou == ""; y++)
          if (overlap(w[i, x], w[j, y])) achou = w[i, x]
      if (achou != "")
        erro(tid[i] " e " tid[j] " escrevem " achou " sem dependencia")
    }

  # Na mesma etapa, o arquivo que a vizinha escreve chega pela metade ou velho a quem o le.
  if (!ciclo)
    for (i = 1; i <= nt; i++)
      for (j = 1; j <= nt; j++) {
        if (i == j || etapa[i] != etapa[j]) continue
        for (x = 1; x <= nctx[j]; x++) {
          achou = 0
          for (y = 1; y <= nw[i] && !achou; y++)
            if (overlap(ctx[j, x], w[i, y])) achou = 1
          if (achou) erro(tid[j] ": le " ctx[j, x] " no contexto, e " tid[i] " escreve isso na mesma etapa")
        }
      }

  for (c in corpo)
    if (c ~ /^AC-/ && !(c in coberto))
      erro("AC sem tarefa: " c)

  # Verificacao por clausula. O sinal do formato novo e a presenca de `Verificacao:` no AC: sem ela o
  # AC e do formato antigo, que passa com aviso, porque reprovar quebraria todo plano aberto. No novo,
  # o AC aberto (alguma tarefa que o cita nao esta concluida) precisa de `Entao` e de um item com
  # comando por clausula; o concluido passa.
  for (a = 1; a <= nac; a++) {
    c = acs[a]
    if (!(c in temver)) { antigo = antigo (antigo == "" ? "" : ", ") c; continue }
    if (!(c in aberto)) continue
    if (nentao[c] == 0) erro(c ": sem Então")
    if (nitem[c] < nclaus[c])
      erro(c ": Verificação com " nitem[c] + 0 " item(ns) para " nclaus[c] + 0 " cláusula(s)")
  }
  # D17: o item de verificacao do AC aberto que le o proprio plano com padrao sem ancora (o AC concluido
  # passa, como nas outras conferencias).
  for (i = 1; i <= nitm; i++) if (itac[i] in aberto) verifica_item(itac[i], ittx[i])
  if (antigo != "") aviso = aviso (aviso == "" ? "" : "; ") "formato antigo: " antigo " sem Verificação:"

  # O degrau (D3 a D5): a forma do `decidir` e o tamanho do `pleno`, na tarefa aberta. A concluida
  # fica isenta.
  for (i = 1; i <= nt; i++) {
    ex = executor[i]
    if (ex ~ /^(sessao|sessão|principal)$/) ex = "sessao"
    if (ex != "mecanico" && ex != "pleno" && ex != "sessao") continue
    ntot[ex]++
    if (status[i] == "concluida") continue
    naberta++; nab[ex]++
    dv = decidir[i]
    if (dv ~ /TODO|similar a tarefa|similar à tarefa|ajustar conforme/ || index(dv, "<") || index(dv, ">")) continue
    vazio = (dv == "" || dv == "-" || tolower(dv) ~ /^(nada|nenhum|nenhuma)([^a-z]|$)/)
    if (ex == "mecanico" && !vazio)
      degrau(tid[i] ": mecanico com decidir cheio: se ha decisao, o degrau esta errado; use pleno com a pergunta do degrau, ou deixe decidir -")
    if (ex != "pleno") continue
    if (!vazio) {
      forma = 0
      na = split("pergunta:|depuração:|portabilidade:|código não lido:|trava:", pref, "|")
      for (k = 1; k <= na; k++) {
        if (index(dv, pref[k]) != 1) continue
        resto = substr(dv, length(pref[k]) + 1)
        if (k == 1) {
          nalt = 0
          nr = split(resto, alt, "|")
          for (m = 1; m <= nr; m++) if (trim(alt[m]) != "") nalt++
          if (nalt >= 2) forma = 1
        } else if (trim(resto) != "") forma = 1
      }
      if (!forma)
        degrau(tid[i] ": decidir do pleno sem pergunta nem prefixo: use `pergunta: A | B` com duas alternativas ou mais, ou comece por depuração:, portabilidade:, código não lido: ou trava:")
      if (dv ~ /(^|[^A-Za-z0-9_])D[0-9]+/)
        degrau(tid[i] ": decidir cita decisao do plano (D<n>): a decisao tomada vai em contexto, e a tarefa que so a aplica e do mecanico")
    }
    jp = trim(jpleno[i])
    liberada = (jp != "" && jp != "-")
    temdir = ""
    for (x = 1; x <= nw[i]; x++) if (temdir == "" && ehdir(w[i, x])) temdir = w[i, x]
    if (nw[i] > 5) {
      if (liberada) libera[++nj] = tid[i] ": " jp
      else degrau(tid[i] ": pleno com " nw[i] " caminhos no escreve (limite 5): separe a repeticao numa tarefa do mecanico que dependa desta e cite o molde por arquivo:linha, ou justifique em justificativa_pleno:")
    }
    if (temdir != "") {
      if (liberada) { if (nw[i] <= 5) libera[++nj] = tid[i] ": " jp }
      else degrau(tid[i] ": pleno com diretorio no escreve (" temdir "): liste os arquivos, ou separe a repeticao numa tarefa do mecanico que dependa desta e cite o molde por arquivo:linha, ou justifique em justificativa_pleno:")
    }
  }
  if (avdegrau != "") aviso = aviso (aviso == "" ? "" : "; ") "degrau em plano sem Verificação: " avdegrau
  if (naberta > 0 && nab["pleno"] * 2 > naberta)
    aviso = aviso (aviso == "" ? "" : "; ") "pleno em " nab["pleno"] " de " naberta " tarefas abertas: mais da metade, confira a pergunta do degrau"

  # --dados (AC-941): imprime o que o `prompts` e o `trailer` leem, por tabulacao, sem conferir prompt.
  # Com ciclo nao ha etapa e sai 1; os demais erros de conferencia nao mudam a saida.
  if (dados == 1) {
    if (ciclo) exit 1
    print "devs\t" devs_n
    aberto_sn = "nao"
    if (statusplano ~ /^(proposto|aprovado|pronta|em-implementacao)$/)
      for (i = 1; i <= nt; i++) if (status[i] != "concluida") aberto_sn = "sim"
    print "aberto\t" aberto_sn
    print "compartilhados\t" (comp_v == "" ? "-" : comp_v)
    for (nd = 1; nd <= devs_n; nd++) print "dev\t" nd "\t" ((nd in nome_dev) ? nome_dev[nd] : "-")
    for (i = 1; i <= nt; i++)
      print "tarefa\t" tid[i] "\t" ttl[i] "\t" etapa[i] "\t" (frente[i] == "" ? "-" : frente[i]) "\t" refs[i] "\t" depende[i] "\t" escreve[i]
    exit 0
  }

  # --registro (T-910, D1 a D3 e D12): o que a conferencia conjunta le de cada plano, por tabulacao,
  # depois de conferir o plano sozinho: `valido` diz se ele passou. O awk de um plano nao sabe dos
  # outros; quem junta e o segundo passo em sh. Sempre sai 0.
  if (dados == 2) {
    pn = arquivo; sub(/^.*\//, "", pn); sub(/\.md$/, "", pn)
    propria = arquivo
    if (index(propria, base "/") == 1) propria = substr(propria, length(base) + 2)
    # sit: proposto, execucao, concluido (fechou, ou nao tem tarefa aberta), fora (outro status) ou sem.
    sit = "sem"
    if (statusplano != "") {
      sit = "fora"
      ab = 0
      for (i = 1; i <= nt; i++) if (status[i] != "concluida") ab = 1
      if (statusplano ~ /^(conclu|implementada)/ || (!ab && statusplano ~ /^(proposto|aprovado|pronta|em-implementacao)$/)) sit = "concluido"
      else if (ab && statusplano ~ /^(proposto|pronta)$/) sit = "proposto"
      else if (ab && statusplano ~ /^(aprovado|em-implementacao)$/) sit = "execucao"
    }
    dp = depois_v; sub(/\.md$/, "", dp); if (dp == "") dp = "-"
    print "plano\t" pn "\t" sit "\t" (nerros == 0 ? "sim" : "nao") "\t" devs_n "\t" dp "\t" (comp_v == "" ? "-" : comp_v) "\t" propria
    for (i = 1; i <= nt; i++) {
      fid = pn
      if (devs_n >= 2 && frente[i] ~ /^[0-9]+$/) fid = pn "." frente[i]
      print "tarefa\t" tid[i] "\t" (status[i] == "" ? "-" : status[i]) "\t" fid "\t" (escreve[i] == "" ? "-" : escreve[i])
    }
    for (c = 1; c <= ncom; c++) print "comunicado\t" pnc "\t" ctipo[c] "\t" cid[c] "\t" cdest[c]
    exit 0
  }

  nome = arquivo; sub(/^.*\//, "", nome)
  if (nerros > 0) {
    for (e = 1; e <= nerros; e++) print "FALHA  " nome ": " erros[e]
    print "plano vermelho: " nerros " falha(s) em " nome
    exit 1
  }

  printf "plano ok: %s: %d tarefas, %d etapas, etapa 1 com %d (limite %d), caminho critico %d\n", nome, nt, maxetapa, largura[1], limite, maxetapa
  if (aviso != "") print "AVISO  " nome ": " aviso
  if (semcat) print "AVISO  " nome ": sem catalogo de erros de montagem; classe nao conferida em " semcat " comunicado(s)"
  linha = ""
  nl = split("mecanico pleno sessao", exs, " ")
  for (k = 1; k <= nl; k++)
    if (ntot[exs[k]] > 0) linha = linha (linha == "" ? "" : ", ") exs[k] " " nab[exs[k]] + 0 "/" ntot[exs[k]]
  if (linha != "") print "  executores (abertas/total): " linha
  for (k = 1; k <= nj; k++) print "  justificativa_pleno " libera[k]
  for (etapaAtual = 1; etapaAtual <= maxetapa; etapaAtual++) {
    linha = "  etapa " etapaAtual ":"
    count = 0
    for (i = 1; i <= nt; i++) {
      if (etapa[i] != etapaAtual) continue
      if (count == limite) { linha = linha " |"; count = 0 }
      linha = linha " " tid[i]
      count++
    }
    print linha
  }

  # O painel (D5, AC-1504): um juiz por lente, nao por tarefa. A coerencia e a execucao entram com
  # `decidir:` ou `possui:` diferente de `-`; a trava e a seguranca, com `escreve:` em caminho de trava.
  pn_coer = ""; pn_trava = ""
  for (i = 1; i <= nt; i++) {
    dv = trim(decidir[i]); ps = trim(possui[i])
    if ((dv != "" && dv != "-") || (ps != "" && ps != "-")) pn_coer = pn_coer (pn_coer == "" ? "" : ", ") tid[i]
    tv = 0
    for (x = 1; x <= nw[i]; x++) if (trava_de(w[i, x])) tv = 1
    if (tv) pn_trava = pn_trava (pn_trava == "" ? "" : ", ") tid[i]
  }
  njz = (pn_coer != "") + (pn_trava != "")
  if (njz == 0) print "  painel: nenhum juiz (mecânica e texto)"
  else {
    linha = "  painel: " njz (njz == 1 ? " juiz" : " juízes")
    if (pn_coer != "") linha = linha " · coerência e execução (" pn_coer ")"
    if (pn_trava != "") linha = linha " · trava e segurança (" pn_trava ")"
    print linha
  }

  if (devs_n >= 2) {
    print "  devs " devs_n ": a frente 0 entra antes; cada dev pega a sua"
    for (f = 0; f <= devs_n; f++) {
      linha = (f == 0) ? "  frente 0 (fundacao" : "  frente " f
      if (f in nome_dev) {
        if (f == 0) linha = linha ", " nome_dev[f] ")"
        else linha = linha " (" nome_dev[f] ")"
      } else if (f == 0) linha = linha ")"
      linha = linha ":"
      for (i = 1; i <= nt; i++) if (fr[i] == f) linha = linha " " tid[i]
      print linha
    }
  }

  # Feature em curso: a etapa mais baixa com tarefa aberta e de onde se retoma, e a tarefa
  # em-andamento vem primeiro porque ja ocupa vaga do limite.
  for (i = 1; i <= nt; i++) {
    if (status[i] != "pendente") emcurso = 1
    if (status[i] != "concluida" && (retoma == 0 || etapa[i] < retoma)) retoma = etapa[i]
  }
  if (emcurso) {
    linha = retoma ? "  retomar na etapa " retoma ":" : "  retomar: nada, todas concluidas"
    count = 0
    for (vez = 1; retoma && vez <= 2; vez++)
      for (i = 1; i <= nt; i++) {
        if (etapa[i] != retoma || status[i] == "concluida") continue
        if ((vez == 1) != (status[i] == "em-andamento")) continue
        if (count == limite) { linha = linha " |"; count = 0 }
        linha = linha " " tid[i] (status[i] == "em-andamento" ? "(em-andamento)" : "")
        count++
      }
    print linha
  }
}' "$1"
}

# A conferencia conjunta (T-910, D1 a D3 e D12): um segundo passo em sh sobre o `--registro` que o awk
# de cada plano imprime. O awk de um plano segue conferindo um plano so, e a saida dele nao muda.
reg_pasta=""
reg=""

# Os registros de todos os planos com bloco da pasta, na ordem do nome. Lidos uma vez por pasta.
registros() {
  [ "$1" = "$reg_pasta" ] && return 0
  reg_pasta=$1
  reg=""
  [ -d "$1" ] || return 0
  for p in "$1"/*.md; do
    [ -f "$p" ] || continue
    grep -q '^```plano' "$p" || continue
    reg="$reg$(validar "$p" 2 | grep -E '^(plano|tarefa|comunicado)	')
"
  done
}

# conjunto verificar <plano.md>: as linhas FALHA e AVISO do plano contra os outros abertos da pasta.
# conjunto donos: `<arquivo> <plano> <T-NNN> <frente>` das tarefas nao concluidas dos planos em execucao.
# conjunto ids: o maior id T- em uso, em todos os planos com bloco.
conjunto() {
  printf '%s' "$reg" | awk -F '\t' -v modo="$1" -v arquivo="$2" '
function trim(s) {
  sub(/^[ \t\r]+/, "", s)
  sub(/[ \t\r]+$/, "", s)
  return s
}
function overlap(a, b) {
  a = trim(a); b = trim(b)
  sub(/^\.\//, "", a); sub(/^\.\//, "", b)
  if (a == b) return 1
  if (substr(a, length(a), 1) == "/" && index(b, a) == 1) return 1
  if (substr(b, length(b), 1) == "/" && index(a, b) == 1) return 1
  if (index(b, a "/") == 1) return 1
  if (index(a, b "/") == 1) return 1
  return 0
}
function abre(p) { return sit[p] == "proposto" || sit[p] == "execucao" }
function aberta(p, k) { return tst[p, k] == "pendente" || tst[p, k] == "em-andamento" }
function emcomp(p, c,   n, q, i, x) {
  n = split(comp[p], q, ",")
  sub(/^\.\//, "", c)
  for (i = 1; i <= n; i++) {
    x = trim(q[i]); sub(/^\.\//, "", x)
    if (x != "-" && x == c) return 1
  }
  return 0
}
# O plano a espera o plano b (a `depois: b`, direto ou por uma cadeia de planos abertos)? Quem espera nao
# conflita com quem esta na frente dele (D12).
function ordem(a, b,   x, s, d) {
  x = a
  for (s = 1; s <= np; s++) {
    d = depois[x]
    if (d == "-" || !(d in pidx) || !abre(pidx[d])) return 0
    if (d == nome[b]) return 1
    x = pidx[d]
  }
  return 0
}
# O plano p ja comecou (tarefa em-andamento ou concluida)? E o que espera: em execucao, com o citado em
# `depois:` aberto e nenhuma tarefa comecada. Quem espera nao e dono de nada (D12).
function comecou(p,   k) {
  for (k = 1; k <= nt[p]; k++) if (tst[p, k] == "em-andamento" || tst[p, k] == "concluida") return 1
  return 0
}
function citado_aberto(p) { return depois[p] != "-" && (depois[p] in pidx) && abre(pidx[depois[p]]) }
function espera(p) { return sit[p] == "execucao" && citado_aberto(p) && !comecou(p) }
# O plano t reprova pelo conflito com o aberto p? Entre um proposto e um em execucao reprova so o
# proposto (D1), e a ordem por `depois:`, de um lado ou do outro, tira o conflito (D12).
function reprova(t, p) {
  if (ordem(t, p) || ordem(p, t)) return 0
  if (sit[t] == "execucao" && sit[p] == "proposto") return 0
  return 1
}
function estado(p) { return (sit[p] == "proposto") ? "proposto" : "em execucao" }
function dica(t, p, sufixo) {
  if (sit[t] == "proposto") return " (este plano e proposto: declare `depois: " nome[p] "` ou " sufixo ")"
  return " (declare `depois: " nome[p] "` neste plano, ou `depois: " nome[t] "` no outro, ou " sufixo ")"
}
function falha(t, texto) { msg[++nmsg] = "FALHA  " nome[t] ".md: " texto }
# confere(t): as linhas FALHA e AVISO do plano t contra os outros abertos, em msg[1..nmsg].
function confere(t,   p, k, m, i, j, a, b, id, d, x, s, caminho, ciclo, comuns, achou) {
  nmsg = 0
  # D12: o ciclo de `depois:` entre planos abertos reprova, e diz o ciclo.
  x = t; caminho = nome[t]; ciclo = 0
  for (s = 1; s <= np && !ciclo; s++) {
    d = depois[x]
    if (d == "-" || !(d in pidx) || !abre(pidx[d])) break
    caminho = caminho " -> " d
    if (d == nome[t]) ciclo = 1
    x = pidx[d]
  }
  if (ciclo) falha(t, "depois em ciclo: " caminho ": a ordem entre planos nao pode voltar a si; desfaca um dos `depois:`")
  nab = 0
  for (p = 1; p <= np; p++) if (abre(p)) nab++
  if (nab < 2) return

  # D12: o plano que declara `depois: X` com X aberto espera, e so reprova se ja comecou.
  d = depois[t]
  if (sit[t] == "execucao" && citado_aberto(t) && comecou(t))
    falha(t, "depois: " d " esta aberto (" estado(pidx[d]) ") e este plano ja comecou: so comeca depois que " d " concluir")

  # D2: o id repetido entre abertos reprova; com concluido e so aviso.
  for (p = 1; p <= np; p++) {
    if (p == t) continue
    comuns = ""
    for (k = 1; k <= nt[t]; k++) {
      id = tid[t, k]
      if (!((p SUBSEP id) in ids)) continue
      if (abre(p)) {
        if (reprova(t, p))
          falha(t, id " tambem e do plano " nome[p] " (" estado(p) ")" dica(t, p, "mude o id"))
      } else if (sit[p] == "concluido") comuns = comuns (comuns == "" ? "" : ", ") id
    }
    if (comuns != "") msg[++nmsg] = "AVISO  " nome[t] ".md: ids repetidos com o plano concluido " nome[p] ": " comuns
  }

  # D3: um dono por arquivo entre as tarefas nao concluidas; o plano e a frente do dono vao na mensagem.
  if (val[t] == "sim")
    for (p = 1; p <= np; p++) {
      if (p == t || !abre(p) || val[p] != "sim" || !reprova(t, p)) continue
      for (k = 1; k <= nt[t]; k++) {
        if (!aberta(t, k)) continue
        for (i = 1; i <= nw[t, k]; i++) {
          a = w[t, k, i]
          if (a in viva) continue
          achou = 0
          for (m = 1; m <= nt[p] && !achou; m++) {
            if (!aberta(p, m)) continue
            for (j = 1; j <= nw[p, m] && !achou; j++) {
              b = w[p, m, j]
              if (b in viva || !overlap(a, b)) continue
              if (a == b && emcomp(t, a) && emcomp(p, b)) continue
              achou = 1
              falha(t, tid[t, k] " escreve " a ", que e do plano " nome[p] " (" tid[p, m] ", frente " tfr[p, m] ")" dica(t, p, "mude o arquivo"))
            }
          }
        }
      }
    }
}
$1 == "plano" {
  np++; nome[np] = $2; sit[np] = $3; val[np] = $4; depois[np] = $6; comp[np] = $7; propria[np] = $8
  pidx[$2] = np; viva[$8] = 1; cur = np
  next
}
$1 == "tarefa" {
  k = ++nt[cur]
  tid[cur, k] = $2; tst[cur, k] = $3; tfr[cur, k] = $4
  n = split($5, q, ",")
  for (i = 1; i <= n; i++) {
    x = trim(q[i]); sub(/^\.\//, "", x)
    if (x != "" && x != "-") w[cur, k, ++nw[cur, k]] = x
  }
  ids[cur, $2] = 1
  next
}
END {
  if (modo == "ids") {
    mx = 0
    for (p = 1; p <= np; p++)
      for (k = 1; k <= nt[p]; k++)
        if (tid[p, k] ~ /^T-[0-9]+$/ && substr(tid[p, k], 3) + 0 > mx) mx = substr(tid[p, k], 3) + 0
    if (mx == 0) print "maior id em uso: nenhum; o plano novo começa em T-001"
    else printf "maior id em uso: T-%03d; o plano novo começa em T-%d\n", mx, int(mx / 100) * 100 + 100
    exit 0
  }
  if (modo == "donos") {
    # Um dono por arquivo e plano e frente: a primeira tarefa aberta que o escreve. O arquivo de um plano
    # nunca tem dono. Com o arquivo em `compartilhados:` de todos os planos que o escrevem (dois ou mais),
    # o plano sai como `compartilhado`. Fora dos donos: o plano que espera o citado em `depois:` (D12) e o
    # plano invalido, tambem o que a conferencia conjunta reprova (AC-930); a causa vai ao stderr.
    ne = 0
    for (p = 1; p <= np; p++) {
      if (sit[p] != "execucao" || val[p] != "sim" || espera(p)) continue
      confere(p)
      fora = 0
      for (e = 1; e <= nmsg; e++) {
        if (msg[e] !~ /^FALHA/) continue
        fora = 1
        x = msg[e]; sub(/^FALHA  [^:]*: /, "", x)
        print "fora do --donos: o plano " nome[p] " reprova na conferencia conjunta: " x > "/dev/stderr"
      }
      if (fora) continue
      for (k = 1; k <= nt[p]; k++) {
        if (!aberta(p, k)) continue
        for (i = 1; i <= nw[p, k]; i++) {
          a = w[p, k, i]
          if (a in viva) continue
          if ((a SUBSEP p SUBSEP tfr[p, k]) in visto) continue
          visto[a, p, tfr[p, k]] = 1
          ne++; ea[ne] = a; ep[ne] = p; et[ne] = tid[p, k]; ef[ne] = tfr[p, k]
          if (!((a SUBSEP p) in vp)) { vp[a, p] = 1; nplanos[a]++; if (emcomp(p, a)) ncomp[a]++ }
        }
      }
    }
    for (e = 1; e <= ne; e++) {
      comum = (nplanos[ea[e]] >= 2 && ncomp[ea[e]] == nplanos[ea[e]])
      print ea[e] "\t" (comum ? "compartilhado" : nome[ep[e]]) "\t" et[e] "\t" ef[e]
    }
    exit 0
  }

  # modo verificar: o plano alvo contra os outros abertos.
  alvo = arquivo; sub(/^.*\//, "", alvo); sub(/\.md$/, "", alvo)
  if (!(alvo in pidx)) exit 0
  t = pidx[alvo]
  if (!abre(t)) exit 0
  confere(t)
  for (e = 1; e <= nmsg; e++) print msg[e]
}'
}

# comunicados_conjunto <plano, sem .md>: o que so a conferencia conjunta sabe do `## Comunicados` (T-911,
# D5). O destino tem de ser frente aberta (ou `todas`); o id de entrada nao repete em outro plano; e
# `mesmo caso` e `fechado` citam id de alguma entrada da pasta. Le o `--registro` que `registros` juntou.
comunicados_conjunto() {
  printf '%s' "$reg" | awk -F '\t' -v alvo="$1" '
$1 == "plano" && ($3 == "proposto" || $3 == "execucao") {
  if ($5 + 0 >= 2) { for (i = 0; i <= $5 + 0; i++) aberta[$2 "." i] = 1 }
  else aberta[$2] = 1
}
$1 == "comunicado" { n++; dono[n] = $2; tipo[n] = $3; cid[n] = $4; dest[n] = $5 }
END {
  for (i = 1; i <= n; i++) {
    if (dono[i] != alvo) continue
    if (tipo[i] == "e") {
      for (j = 1; j <= n; j++)
        if (j != i && tipo[j] == "e" && cid[j] == cid[i] && dono[j] != alvo) {
          print "FALHA  " alvo ".md: id " cid[i] " repetido no plano " dono[j] ".md"
          break
        }
      if (dest[i] != "todas" && !(dest[i] in aberta))
        print "FALHA  " alvo ".md: destino " dest[i] " nao e frente aberta: " cid[i]
    } else {
      achou = 0
      for (j = 1; j <= n; j++) if (tipo[j] == "e" && cid[j] == cid[i]) { achou = 1; break }
      if (!achou) print "FALHA  " alvo ".md: " (tipo[i] == "m" ? "mesmo caso" : "fechado") " cita id inexistente: " cid[i]
    }
  }
}'
}

# conferir_alvo <plano>: o plano sozinho, como sempre, e depois contra os outros abertos da pasta.
# So o plano aberto (D1) e conferido em conjunto, e so com dois ou mais abertos: fora disso a saida e a
# de sempre, byte a byte (AC-912).
conferir_alvo() {
  saida=$(validar "$1" 0); rc=$?
  situacao=$(validar "$1" 2 | awk -F '\t' '$1 == "plano" { print $3; exit }')
  extra=""
  case "$situacao" in
    proposto|execucao)
      registros "$(dirname "$1")"
      extra=$(conjunto verificar "$(basename "$1")"; comunicados_conjunto "$(basename "$1" .md)") ;;
  esac
  if [ -z "$extra" ]; then
    printf '%s\n' "$saida"
    return "$rc"
  fi
  # Com falha conjunta o resultado do plano sozinho fica na tela (a linha `retomar` entre elas), e as
  # falhas da conferencia conjunta vem depois, com a contagem refeita no `plano vermelho`.
  nfalha=$(printf '%s\n' "$extra" | grep -c '^FALHA')
  if [ "$nfalha" -eq 0 ]; then
    printf '%s\n' "$saida"
    [ "$rc" -eq 0 ] && printf '%s\n' "$extra"
    return "$rc"
  fi
  proprias=$(printf '%s\n' "$saida" | grep -c '^FALHA  ')
  printf '%s\n' "$saida" | grep -v '^plano vermelho: '
  printf '%s\n' "$extra"
  printf 'plano vermelho: %d falha(s) em %s\n' "$((proprias + nfalha))" "$(basename "$1")"
  return 1
}

# A contagem dos casos de montagem (D2). A ordem sai da data do nome: ano, mes, dia e o numero do plano no
# dia; nome sem data (a feature) vai ao fim, por nome. O `fechado:` vale de qualquer plano.
montagem() {
  base=$(raiz_do_plano "$dir/verificar-plano.sh")
  formato=""
  [ ! -f "$base/spec/convencoes-processo.md" ] ||
    formato=$(sed -n 's/.*docs\/plans\/<\([DMA][DMA._-]*\)>-.*/\1/p' "$base/spec/convencoes-processo.md" | head -n 1)
  for p in "$base"/docs/plans/*.md "$base"/spec/features/*.md; do
    [ -f "$p" ] || continue
    grep -q '^## Comunicados' "$p" || continue
    validar "$p" 3
  done | LC_ALL=C awk -F '\t' -v formato="${formato:-DDMMAA}" '
function chave(nome,   i, f, c, d, m, a, la, resto, seq) {
  d = index(formato, "DD"); m = index(formato, "MM"); a = index(formato, "AAAA"); la = 4
  if (!a) { a = index(formato, "AA"); la = 2 }
  if (!d || !m || !a || length(nome) < length(formato)) return "~" nome
  for (i = 1; i <= length(formato); i++) {
    f = substr(formato, i, 1); c = substr(nome, i, 1)
    if (f ~ /[DMA]/) { if (c !~ /[0-9]/) return "~" nome }
    else if (c != f) return "~" nome
  }
  resto = substr(nome, length(formato) + 1)
  seq = 0
  if (match(resto, /^-[0-9]+/)) seq = substr(resto, 2, RLENGTH - 1) + 0
  return (la == 2 ? "20" : "") substr(nome, a, la) substr(nome, m, 2) substr(nome, d, 2) sprintf("%06d", seq) nome
}
function ordenar(v, n,   i, j, x) {
  for (i = 2; i <= n; i++) {
    x = v[i]
    for (j = i - 1; j >= 1 && (v[j] "") > (x ""); j--) v[j + 1] = v[j]
    v[j + 1] = x
  }
}
$1 == "fechado" { fechado[$2] = 1; next }
$1 == "caso" {
  k = chave($2)
  if (!(k in nome)) { ord[++np] = k; nome[k] = $2 }
  if (!($4 in soma)) cls[++nc] = $4
  soma[$4]++; total[k]++; n[k, $4]++
  if ($4 == "nova") { q = ++nn[k]; nid[k, q] = $3; ntx[k, q] = $5 }
}
END {
  ordenar(ord, np); ordenar(cls, nc)
  for (i = 1; i <= np; i++) {
    k = ord[i]
    linha = "montagem " nome[k] " " total[k]
    for (j = 1; j <= nc; j++) if ((k, cls[j]) in n) linha = linha " " cls[j] "=" n[k, cls[j]]
    print linha
  }
  for (j = 1; j <= nc; j++) print "classe " cls[j] " " soma[cls[j]]
  for (i = 1; i <= np; i++) {
    k = ord[i]
    for (q = 1; q <= nn[k]; q++) {
      if (nid[k, q] in fechado) continue
      if (!titulo) { print "para o kit:"; titulo = 1 }
      print "  " nid[k, q] " " ntx[k, q]
    }
  }
}'
}

dados=0
case "${1:-}" in
  --montagem)
    [ "$#" -eq 1 ] || { printf 'uso: verificar-plano.sh --montagem\n' >&2; exit 2; }
    montagem
    exit 0
    ;;
  --dados)
    dados=1
    shift
    [ "$#" -eq 1 ] || { printf 'uso: verificar-plano.sh --dados <plano>\n' >&2; exit 2; }
    ;;
  --donos|--ids)
    modo=${1#--}
    shift
    [ "$#" -le 1 ] || { printf 'uso: verificar-plano.sh --%s [<plano ou pasta>]\n' "$modo" >&2; exit 2; }
    alvo=${1:-$raiz/spec/features}
    if [ -d "$alvo" ]; then pasta=$(cd "$alvo" && pwd)
    elif [ -f "$alvo" ]; then pasta=$(cd "$(dirname "$alvo")" && pwd)
    else pasta=""; fi
    registros "$pasta"
    conjunto "$modo" ""
    exit 0
    ;;
esac

falhas=0
if [ "$#" -gt 0 ]; then
  for alvo in "$@"; do
    case "$alvo" in
      /*) ;;
      *) alvo=$(cd "$(dirname "$alvo")" && pwd)/$(basename "$alvo") ;;
    esac
    if [ ! -f "$alvo" ]; then
      printf 'FALHA  arquivo nao encontrado: %s\n' "$alvo"
      falhas=$((falhas + 1))
      continue
    fi
    if [ "$dados" -eq 1 ]; then
      validar "$alvo" 1 || falhas=$((falhas + 1))
    else
      conferir_alvo "$alvo" || falhas=$((falhas + 1))
    fi
  done
else
  achou=0
  for alvo in "$raiz"/spec/features/*.md; do
    [ -f "$alvo" ] || continue
    grep -q '^```plano' "$alvo" || continue
    achou=1
    conferir_alvo "$alvo" || falhas=$((falhas + 1))
  done
  [ "$achou" -eq 1 ] || printf 'plano: nenhum grafo em spec/features\n'
fi

[ "$falhas" -eq 0 ]
