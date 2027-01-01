#!/bin/sh
# Valida o grafo de execucao de uma feature: dependencias, etapas, donos de arquivo e de contrato.
#
# Uso:
#   sh spec/_fontes/verificar-plano.sh                      # todas as features com bloco ```plano
#   sh spec/_fontes/verificar-plano.sh spec/features/x.md   # uma feature
#   sh spec/_fontes/verificar-plano.sh --dados spec/features/x.md   # so os dados do plano, sem conferir prompt
#   sh spec/_fontes/verificar-plano.sh --donos [<plano ou pasta>]   # o dono de cada arquivo, nos planos em execucao
#   sh spec/_fontes/verificar-plano.sh --ids [<plano ou pasta>]     # o maior id T- em uso e onde o plano novo comeca
#   sh spec/_fontes/verificar-plano.sh --situacao <plano>           # a situacao do plano, uma palavra: proposto, execucao, concluido, fora ou sem
#   sh spec/_fontes/verificar-plano.sh --montagem                   # os casos de montagem, por plano e por classe
#
# Comunicado de montagem: o texto, logo depois do `@<sha>`, comeca por `MONTAGEM <classe>:`. A classe e um
# `### <classe>` do catalogo erros-de-montagem.md, ou `nova`; fora disso e FALHA. O catalogo fica ao lado
# deste script (projeto) ou em ../spec/templates/ (kit); sem ele a classe nao se confere e sai AVISO.
# Checagens por classe de montagem, com a classe no fim da mensagem, `(<classe>)`: FALHA
# verifica-impossivel-no-kit (a verificacao executa modelo de projeto: arquivo sob pecas/, fora de
# `*.test.*`, com linha que comeca por `# TEMPLATE` nas cinco primeiras) e verificacao-casa-consigo
# (procura no proprio plano o que sempre acha) e uso-entre-frentes (com devs 2 ou mais, arquivo do `escreve` de
# uma frente que importa arquivo do `escreve` de outra); AVISO linha-citada-defasada (tarefa pendente cita
# `arquivo:N` de arquivo que mudou no git depois do plano).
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
# de `depois:` reprova. No `--donos`, o plano que espera fica fora; o que reprova sai dele, salvo o repartido
# (devs 2 ou mais) que e o unico em execucao e nao tem ciclo entre as tarefas: esse segue dono, com a quinta
# coluna `erro` (D1). A causa vai ao stderr.
#
# O bloco vive na secao "Grafo de execucao" da feature e e a fonte executavel das tarefas. O
# formato esta em spec/_fontes/feature.md. O script nao executa nada do plano: so prova que o
# grafo e aciclico, que os arquivos de cada etapa sao disjuntos, que cada contrato tem um dono e
# que nenhum consumidor comeca antes do dono.
#
# Sai 0 com o resumo das etapas, ou 1 com uma linha FALHA por problema. Nao tem dependencia alem de
# awk POSIX: roda em qualquer projeto, sem yq, sem python.

set -u

# O plano se lê por byte, em qualquer idioma do sistema: em UTF-8, um byte estranho faz o grep parar ali, calado.
LC_ALL=C
export LC_ALL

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
  [ -z "${PRUMO_RAIZ:-}" ] || { printf '%s\n' "$PRUMO_RAIZ"; return 0; }
  b=$(dirname "$1")
  while [ "$b" != / ] && [ ! -e "$b/.git" ] && [ ! -d "$b/spec/_fontes" ]; do
    b=$(dirname "$b")
  done
  [ "$b" != / ] || b=$raiz
  printf '%s\n' "$b"
}

# As funções awk que o validar e o conjunto usam iguais: uma fonte só, somada ao início dos dois programas.
AWK_COMUM='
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
# A familia da palavra de status, num lugar so: proposto, execucao, concluido, fora (o prumo conhece e nao conta) ou
# sem (nenhuma, ou palavra que ele nao conhece). O painel conhece as mesmas, e o painel-produto.test.py confere.
function familia(s) {
  if (s ~ /^(proposto|pronta)$/) return "proposto"
  if (s ~ /^(aprovado|em-implementacao)$/) return "execucao"
  if (s ~ /^(conclu|implementad)/) return "concluido"
  if (s ~ /^(arquiv|absorvid|substitu)/ || s ~ /^(pendente|rascunho)$/) return "fora"
  return "sem"
}
'

validar() {
  awk -v arquivo="$1" -v base="$(raiz_do_plano "$1")" -v dados="${2:-0}" -v catalogo="$catalogo" "$AWK_COMUM"'
function erro(msg) {
  erros[++nerros] = msg
}
# O molde do AVISO por classe de montagem: uma linha `AVISO  <plano>: <msg> (<classe>)` por chamada, so no
# plano verde. A FALHA por classe e o `erro` com ` (<classe>)` no fim.
function aviso_classe(classe, msg) {
  avisos[++navisos] = msg " (" classe ")"
}
# O texto entre aspas simples, para o shell: nada dele se expande nem executa.
function aspas(t,   n, q, k, r) {
  n = split(t, q, "\047")
  r = q[1]
  for (k = 2; k <= n; k++) r = r "\047\\\047\047" q[k]
  return "\047" r "\047"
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
# A secao NÃO CONFERIDO (T-1918, D10): as linhas `|` dela ficam em nc_l, de 1 a nc_n, e o que o plano
# com todas as tarefas concluidas nao pode ter e o item aberto na tabela (item, destino, prova que fecha).
function nc_celulas(l,   n, k) {
  n = split(l, nc_c, "|")
  for (k = 1; k <= n; k++) nc_c[k] = trim(nc_c[k])
  return n
}
# A linha separadora da tabela (`|---|---|`): todas as celulas nao vazias sao tracos.
function nc_sep(l,   n, k, v) {
  n = nc_celulas(l); v = 0
  for (k = 2; k <= n; k++) {
    if (nc_c[k] == "") continue
    if (nc_c[k] !~ /^:?-+:?$/) return 0
    v++
  }
  return v > 0
}
# O item aberto de cada linha de dados vira erro: a que vem logo antes do separador e o cabecalho, e a
# linha sem item (vazia ou `-`) e a tabela vazia.
function nc_confere(   k, n) {
  for (k = 1; k <= nc_n; k++) {
    if (nc_sep(nc_l[k])) continue
    if (k < nc_n && nc_sep(nc_l[k + 1])) continue
    n = nc_celulas(nc_l[k])
    if (nc_c[2] == "" || nc_c[2] == "-") continue
    erro("NÃO CONFERIDO aberto com todas as tarefas concluidas: " nc_c[2] " (destino: " ((n >= 3 && nc_c[3] != "") ? nc_c[3] : "sem destino") "); confira e mova o item para a linha Conferido, com a prova")
  }
}
# O degrau fala por erro no plano com `Verificação:` e por aviso nos mais antigos (D5).
function degrau(msg) {
  if (anyver) erro(msg)
  else avdegrau = avdegrau (avdegrau == "" ? "" : "; ") msg
}
# O caminho do projeto entre aspas simples, para o shell (o `\047` dentro do caminho vira `\047\\\047\047`).
function entre_aspas(c) {
  return aspas(base "/" c)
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
# as aspas: o resultado fica em tkw (a palavra ou o separador), tko (1 no separador) e tkq (1 na palavra
# que comeca por aspas ou `\`, e por isso nao e redirecionamento), de 1 a ntk.
function palavras_do_item(s,   n, i, c, q, tok, tem, lit) {
  split("", tkw); split("", tko); split("", tkq); ntk = 0; lit = 0
  n = length(s); q = ""; tok = ""; tem = 0
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (q != "") {
      # Entre aspas duplas o `\` so escapa `$`, crase, `"` e `\`; nos outros ele fica, como no shell.
      if (q == "\"" && c == "\\" && i < n && index("$`\"\\", substr(s, i + 1, 1))) { tok = tok substr(s, ++i, 1); continue }
      if (c == q) q = ""; else tok = tok c
      continue
    }
    if (c == "\047" || c == "\"") { q = c; if (!tem) lit = 1; tem = 1; continue }
    if (c == "\\" && i < n) { tok = tok substr(s, ++i, 1); if (!tem) lit = 1; tem = 1; continue }
    # O `&` de `2>&1` e do redirecionamento, nao separa.
    if (c == "&" && tok ~ /[<>]$/) { tok = tok c; continue }
    if (c == " " || c == "\t" || c == "\r") {
      if (tem) { tkw[++ntk] = tok; tko[ntk] = 0; tkq[ntk] = lit; lit = 0 }
      tok = ""; tem = 0
      continue
    }
    if (c == ";" || c == "&" || c == "|" || c == "\n") {
      if (tem) { tkw[++ntk] = tok; tko[ntk] = 0; tkq[ntk] = lit; lit = 0 }
      tok = ""; tem = 0
      if ((c == "&" || c == "|") && substr(s, i + 1, 1) == c) { i++; c = c c }
      tkw[++ntk] = c; tko[ntk] = 1
      continue
    }
    tok = tok c; tem = 1
  }
  if (tem) { tkw[++ntk] = tok; tko[ntk] = 0; tkq[ntk] = lit }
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
# O arquivo que a palavra nomeia: sem o `<` do redirecionamento e com a variavel do item resolvida.
function arquivo_da_palavra(x,   v) {
  sub(/^[0-9]*</, "", x)
  if (index(x, "$") == 1) {
    v = substr(x, 2)
    sub(/^[{]/, "", v); sub(/[}]$/, "", v)
    if (v in vars) x = vars[v]
  }
  return x
}
function eh_o_plano(f) {
  sub(/^.*\//, "", f)
  return f == pnc ".md"
}
# O `cat` das palavras a..b le o plano? E o que o poe na entrada do `grep` do outro lado do `|`.
function cat_le_plano(a, b,   k, cmd) {
  cmd = tkw[a]
  sub(/^.*\//, "", cmd)
  if (cmd != "cat") return 0
  for (k = a + 1; k <= b; k++) if (eh_o_plano(arquivo_da_palavra(tkw[k]))) return 1
  return 0
}
# O padrao, aplicado pelo `grep` do sistema a linha, com as flags do item, casa com ela?
function casa_na_linha(pat, flags, linha) {
  return system("printf \047%s\\n\047 " aspas(linha) " | grep -q" flags " -e " aspas(pat) " > /dev/null 2>&1") == 0
}
# O `grep` das palavras a..b le o proprio plano e sempre acha? Le o plano o `grep` cujo arquivo e o caminho
# do plano ou a variavel que o item atribui a ele, com `-r` tambem a pasta que o contem, e o sem arquivo que
# recebe o `cat <plano> |` (cano); sem nada disso ele le a saida de um comando e passa. Devolve 1 no padrao
# sem ancora (`^` ou `[`; cada padrao, de `-e` a `-e`, vale sozinho, e com `-F` os dois sao literais) e 2
# no padrao que casa com a propria linha do item. O `-v` e o `-L` invertem a selecao: sao filtro, e a
# propria linha nao se confere neles.
function grep_le_plano(a, b, cano, linha,   k, x, n, c, ch, resto, fixo, rec, np, tempat, fim, f, le, flags, inv, nf, pula, deArquivo) {
  split("", gpat); split("", deArquivo); np = 0
  tempat = 0; fim = 0; le = 0; rec = 0; inv = 0; nf = 0; pula = 0
  fixo = (tkw[a - 1] ~ /(^|\/)fgrep$/)
  flags = (tkw[a - 1] ~ /(^|\/)egrep$/) ? " -E" : ""
  for (k = a; k <= b; k++) {
    x = tkw[k]
    if (!fim && x == "--") { fim = 1; continue }
    if (!fim && x ~ /^-./) {
      if (x ~ /^--/) {
        if (x == "--fixed-strings") fixo = 1
        else if (x == "--recursive" || x == "--dereference-recursive") rec = 1
        else if (x == "--ignore-case") flags = flags " -i"
        else if (x == "--word-regexp") flags = flags " -w"
        else if (x == "--line-regexp") flags = flags " -x"
        else if (x == "--extended-regexp") flags = flags " -E"
        else if (x == "--perl-regexp") flags = flags " -P"
        else if (x == "--invert-match" || x == "--files-without-match") inv = 1
        else if (x ~ /^--regexp=/) { gpat[++np] = substr(x, 10); tempat = 1 }
        else if (x == "--regexp") { k++; gpat[++np] = tkw[k]; tempat = 1 }
        else if (x ~ /^--file(=|$)/) { if (x == "--file") k++; gpat[++np] = "^"; deArquivo[np] = 1; tempat = 1 }
        else if (x ~ /^--(max-count|after-context|before-context|include|exclude|exclude-dir)$/) k++
        continue
      }
      n = length(x)
      for (c = 2; c <= n; c++) {
        ch = substr(x, c, 1)
        if (ch == "F") fixo = 1
        else if (ch == "r" || ch == "R") rec = 1
        else if (ch == "i" || ch == "y") flags = flags " -i"
        else if (ch ~ /[wxEP]/) flags = flags " -" ch
        else if (ch == "v" || ch == "L") inv = 1
        else if (ch ~ /[efmABCdD]/) {
          resto = substr(x, c + 1)
          if (resto == "") { k++; resto = tkw[k] }
          if (ch == "e") { gpat[++np] = resto; tempat = 1 }
          else if (ch == "f") { gpat[++np] = "^"; deArquivo[np] = 1; tempat = 1 }
          break
        }
      }
      continue
    }
    if (!tempat) { gpat[++np] = x; tempat = 1; continue }
    # So o arquivo de entrada tira o `grep` do cano: o `-`, o destino do `>` e o proprio `>` nao sao.
    if (pula) pula = 0
    else if (!tkq[k] && x ~ /^[0-9]*>/) pula = (x ~ /^[0-9]*>+$/)
    else if (x != "-" && x != "/dev/stdin") nf++
    f = arquivo_da_palavra(x)
    if (eh_o_plano(f) || (rec && ancestral_do_plano(f))) le = 1
  }
  if (cano && !rec && nf == 0) le = 1
  if (!le) return 0
  for (k = 1; k <= np; k++)
    if (fixo || !(index(gpat[k], "^") || index(gpat[k], "["))) return 1
  if (!inv)
    for (k = 1; k <= np; k++)
      if (!(k in deArquivo) && casa_na_linha(gpat[k], flags, linha)) return 2
  return 0
}
# Modelo de projeto: arquivo sob pecas/, de nome fora de `*.test.*`, com uma linha que comeca por
# `# TEMPLATE` nas cinco primeiras. No projeto instalado nao ha pecas/, e nada ali conta.
function eh_modelo(f,   nome, cam, l, n, achou) {
  if (index(f, base "/") == 1) f = substr(f, length(base) + 2)
  sub(/^(\.\/)+/, "", f)
  nome = f; sub(/^.*\//, "", nome)
  if (index(f, "pecas/") != 1 || nome ~ /[.]test[.]/ || ehdir(f)) return 0
  cam = base "/" f
  achou = 0
  for (n = 1; n <= 5 && !achou && (getline l < cam) > 0; n++) achou = (index(l, "# TEMPLATE") == 1)
  close(cam)
  return achou
}
# O trecho de cada `$(...)` fora de aspas simples, em v[1..n]: o que esta ali tambem se executa.
function substituicoes(s, v,   n, i, k, c, q, qq, d, prof, nv) {
  n = length(s); q = ""; nv = 0
  for (i = 1; i <= n; i++) {
    c = substr(s, i, 1)
    if (q == "\047") { if (c == q) q = ""; continue }
    if (c == "\\") { i++; continue }
    if (c == "\047" && q == "") { q = c; continue }
    if (c == "\"") { q = (q == "") ? c : ""; continue }
    if (c != "$" || substr(s, i + 1, 1) != "(") continue
    prof = 1; qq = ""
    for (k = i + 2; k <= n; k++) {
      d = substr(s, k, 1)
      if (qq != "") { if (d == qq) qq = ""; continue }
      if (d == "\047" || d == "\"") qq = d
      else if (d == "(") prof++
      else if (d == ")" && --prof == 0) break
    }
    v[++nv] = substr(s, i + 2, k - i - 2)
    i = k
  }
  return nv
}
# O primeiro modelo de projeto que o item executa, ou "": o arquivo depois de `sh`, `bash`, `python3` ou
# `node`, ou chamado por `./`. Ler com `grep`, `cat` ou `sed` nao conta, nem o `-n` que so confere a
# sintaxe. Depois de um `cd` o caminho relativo ja nao se sabe de onde e, e a conferencia para.
function modelo_executado(s,   i, j, m, k, w, x, cmd, f, nv, v, r) {
  nv = substituicoes(s, v)
  palavras_do_item(s)
  for (i = 1; i <= ntk; i = j + 1) {
    for (j = i; j <= ntk && !tko[j]; j++) ;
    w = ""
    for (m = i; m < j; m++) {
      w = tkw[m]
      sub(/^[(]+/, "", w)
      if (w != "" && w !~ /^(!|[{]|if|then|else|elif|while|until|do|time|exec|command|export|readonly)$/ && w !~ /^[A-Za-z_][A-Za-z0-9_]*=/) break
    }
    if (m >= j) continue
    if (w == "cd" || w == "pushd") return ""
    cmd = w
    sub(/^.*\//, "", cmd)
    f = ""
    if (cmd ~ /^(sh|bash|python3|node)$/) {
      for (k = m + 1; k < j; k++) {
        x = tkw[k]
        if (!tkq[k] && x ~ /^[0-9]*>/) { if (x ~ /^[0-9]*>+$/) k++; continue }
        if (x == "<") continue
        if (x !~ /^-/) { f = x; break }
        if ((cmd == "sh" || cmd == "bash") && x ~ /^-[A-Za-z]*[cns]/) break
        if (cmd == "python3" && x ~ /^-[cm]/) break
        if (cmd == "node" && x ~ /^(-e|-p|-c|--eval|--print|--check)(=|$)/) break
        if (x ~ /^(-o|-W|-X|-r|--require)$/) k++
      }
    } else if (index(w, "./") == 1) f = w
    sub(/[)]+$/, "", f)
    f = arquivo_da_palavra(f)
    if (f != "" && eh_modelo(f)) return f
  }
  for (k = 1; k <= nv; k++) {
    r = modelo_executado(v[k])
    if (r != "") return r
  }
  return ""
}
# O item de verificacao (da tarefa ou do AC): s e o comando e linha, a linha do plano onde ele esta.
function verifica_item(quem, s, linha,   i, j, m, ini, cmd, v, nome, r, cano, nega, comeco) {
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
  i = 1; cano = 0; nega = 0; comeco = 1
  while (i <= ntk) {
    j = i
    while (j <= ntk && !tko[j]) j++
    m = i
    while (m < j && tkw[m] ~ /^[A-Za-z_][A-Za-z0-9_]*=/) m++
    # O `!` no comeco nega o pipeline inteiro: o `! cat <plano> | grep` prova ausencia.
    if (comeco) nega = (m < j && tkw[m] == "!")
    r = 0
    if (m < j) {
      cmd = tkw[m]
      sub(/^.*\//, "", cmd)
      if (tkw[m] != "!" && (cmd == "grep" || cmd == "egrep" || cmd == "fgrep"))
        r = grep_le_plano(m + 1, j - 1, cano && !nega, linha)
    }
    if (r) {
      erro(quem ": verificação lê o próprio plano com padrão " (r == 1 ? "sem âncora" : "que casa com a própria linha") ": sempre casa (verificacao-casa-consigo)")
      break
    }
    comeco = !(j <= ntk && tkw[j] == "|")
    cano = (!comeco && m < j && cat_le_plano(m, j - 1))
    i = j + 1
  }
  r = modelo_executado(s)
  if (r != "")
    erro(quem ": verificação executa modelo de projeto: " r " tem o cabeçalho `# TEMPLATE` e não roda no kit; leia-o com grep, cat ou sed (verifica-impossivel-no-kit)")
}
# O arquivo f mudou em commit posterior ao ultimo do plano? Sem git, ou com o plano sem commit, nao.
function mudou_depois_do_plano(f,   git, cmd, l) {
  if (f in mudou) return mudou[f]
  git = "unset GIT_DIR GIT_WORK_TREE; git -C " aspas(base) " log -1 --format=%H "
  if (!viu_commit) {
    viu_commit = 1
    cmd = git "-- " aspas(arquivo) " 2>/dev/null"
    if ((cmd | getline l) > 0) commit_plano = l
    close(cmd)
  }
  mudou[f] = 0
  if (commit_plano != "") {
    cmd = git aspas(commit_plano) "..HEAD -- " aspas(f) " 2>/dev/null"
    if ((cmd | getline l) > 0) mudou[f] = 1
    close(cmd)
  }
  return mudou[f]
}
# plano_fora_do_git: o plano nao esta no git (nao rastreado E ignorado: `ls-files --error-unmatch` falha e
# `check-ignore` casa). Erro do git fora de repositorio nao conta, so o check-ignore que casa. Cacheado.
# Fora do git do codigo e rastreado no sobreposto ligado (AC-2315), a base e o Codigo-HEAD do ultimo commit do
# sobreposto que tocou o plano: ponte_do_plano a poe em commit_plano e o plano passa a medir como no git do codigo.
# Sem a base, fora_git fica 1 e msg_fora diz o porque, para o unico AVISO do plano.
function plano_fora_do_git(   pre) {
  if (!viu_fora) {
    viu_fora = 1
    msg_fora = "linha citada não conferida: o plano não está no git"
    pre = "unset GIT_DIR GIT_WORK_TREE; git -C " aspas(base) " "
    fora_git = (system(pre "ls-files --error-unmatch -- " aspas(arquivo) " > /dev/null 2>&1") != 0 && system(pre "check-ignore -q -- " aspas(arquivo) " > /dev/null 2>&1") == 0)
    if (fora_git) ponte_do_plano()
  }
  return fora_git
}
# ponte_do_plano: o plano ignorado no git do codigo, mas rastreado no sobreposto que o `prumo.ambiente` do projeto
# aponta (o git-dir). Os nomes `prumo.ambiente` e `Codigo-HEAD` repetem o contrato.py, que o teste confere. O
# `Codigo-HEAD` chega de qualquer escritor do servidor do ambiente: so vale se for 7 a 40 hexadecimais, e entra
# entre aspas. Valendo, a base vai a commit_plano e fora_git zera; senao msg_fora diz o que faltou.
function ponte_do_plano(   env, cmd, gd, l, v, nv, sob) {
  env = "unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE; "
  cmd = env "git -C " aspas(base) " config --get " chave_ambiente " 2>/dev/null"
  gd = ""
  if ((cmd | getline l) > 0) gd = trim(l)
  close(cmd)
  if (gd == "") return
  if (substr(gd, 1, 1) != "/") gd = base "/" gd
  if (system("test -d " aspas(gd)) != 0) return
  sob = env "git -C " aspas(base) " --git-dir=" aspas(gd) " --work-tree=" aspas(base) " "
  if (system(sob "ls-files --error-unmatch -- " aspas(plano_rel) " > /dev/null 2>&1") != 0) return
  cmd = sob "log -1 --format=" aspas("%(trailers:key=" trailer_head ",valueonly)") " -- " aspas(plano_rel) " 2>/dev/null"
  v = ""; nv = 0
  while ((cmd | getline l) > 0) {
    l = trim(l)
    if (l == "") continue
    if (++nv == 1) v = l
  }
  close(cmd)
  if (nv == 0) { msg_fora = "linha citada não conferida: o plano foi salvo antes de existir código"; return }
  if (nv > 1 || v !~ /^[0-9a-f]+$/ || length(v) < 7 || length(v) > 40) { msg_fora = "linha citada não conferida: a ponte do plano não é um sha"; return }
  if (system(env "git -C " aspas(base) " cat-file -e " aspas(v "^{commit}") " > /dev/null 2>&1") != 0) {
    msg_fora = "linha citada não conferida: o commit " substr(v, 1, 7) " do código não existe aqui"
    return
  }
  commit_plano = v; viu_commit = 1; fora_git = 0
}
# linha-citada-defasada: a tarefa pendente que cita `arquivo:N` de arquivo mudado depois do plano. Uma
# linha por tarefa, com ate 3 citacoes e o total. Plano fora do git: um AVISO so por plano, sem comparar.
function confere_linhas_citadas(i,   resto, s, f, n, lista, ja, sem_git) {
  resto = textotarefa[i]
  n = 0; lista = ""
  while (match(resto, /[A-Za-z0-9_.\/-]+:[0-9]+/)) {
    s = substr(resto, RSTART, RLENGTH)
    resto = substr(resto, RSTART + RLENGTH)
    f = s
    sub(/:[0-9]+$/, "", f)
    sub(/^(\.\/)+/, "", f)
    if (s in ja || f !~ /[.\/]/ || f ~ /^\//) continue
    if (plano_fora_do_git()) { sem_git = 1; continue }
    if (!mudou_depois_do_plano(f)) continue
    ja[s] = 1
    if (++n <= 3) lista = lista (lista == "" ? "" : ", ") s
  }
  if (sem_git && !avisou_sem_git) {
    avisou_sem_git = 1
    aviso_classe("linha-citada-defasada", msg_fora)
  }
  if (n > 0)
    aviso_classe("linha-citada-defasada", tid[i] ": cita linha de arquivo que mudou depois do último commit do plano: " lista (n > 3 ? " (" n " no total)" : "") "; cite o texto, não o número")
}
# ache_caminho: o caminho p aparece em s inteiro, nao como pedaco de outro nome; `./` na frente conta.
function ache_caminho(s, p,   off, pos, antes, c, lb, r, rb) {
  off = 0
  while ((pos = index(substr(s, off + 1), p)) > 0) {
    pos += off
    off = pos
    antes = (pos > 1) ? substr(s, pos - 1, 1) : ""
    lb = (antes == "" || antes !~ /[A-Za-z0-9_.\/-]/)
    if (!lb && antes == "/" && pos > 2 && substr(s, pos - 2, 1) == ".") {
      c = (pos > 3) ? substr(s, pos - 3, 1) : ""
      lb = (c == "" || c !~ /[A-Za-z0-9_.\/-]/)
    }
    r = substr(s, pos + length(p))
    rb = (r == "" || r ~ /^[^A-Za-z0-9_.\/-]/ || r ~ /^\.([^A-Za-z0-9_.\/-]|$)/)
    if (lb && rb) return 1
  }
  return 0
}
function dirde(p) { if (!sub(/\/[^\/]*$/, "", p)) return ""; return p }
function nomede(p) { sub(/^.*\//, "", p); return p }
function sem_ext(p) { sub(/\.[A-Za-z0-9]+$/, "", p); return p }
function resolve(p,   n, i, k, parts, out, r) {
  n = split(p, parts, "/"); k = 0
  for (i = 1; i <= n; i++) {
    if (parts[i] == "" || parts[i] == ".") continue
    if (parts[i] == "..") { if (k == 0) return ""; k--; continue }
    out[++k] = parts[i]
  }
  r = ""
  for (i = 1; i <= k; i++) r = r (i > 1 ? "/" : "") out[i]
  return r
}
# o token t em s inteiro: sem letra, digito, `_`, `-` ou `/` colado de cada lado
function ache_tok(s, t,   off, pos, antes, depois) {
  off = 0
  while ((pos = index(substr(s, off + 1), t)) > 0) {
    pos += off
    off = pos
    antes = (pos > 1) ? substr(s, pos - 1, 1) : ""
    depois = substr(s, pos + length(t), 1)
    if ((antes == "" || antes !~ /[A-Za-z0-9_\/-]/) && (depois == "" || depois !~ /[A-Za-z0-9_\/-]/)) return 1
  }
  return 0
}
# Uso entre frentes: regra de montagem. Enquanto toda tarefa das frentes 1 em diante esta `pendente`, o arquivo
# do `escreve` de uma frente que importa o arquivo que outra frente escreve reprova o plano (uso-entre-frentes).
# Plano ja comecado nao reprova por ela. So a linha de import (import, from, require, use, include, load,
# source), sem o comentario, e so o arquivo que ja existe. Entre aspas e caminho; fora delas, nome de modulo. Nos
# dois so vale o caminho inteiro: o `./api/client` do proprio modulo nao e o `api/client.ts` da outra frente.
# O caminho que nao e relativo parte de uma pasta que tem os dois arquivos; o atalho (`@/`, `~/`) parte do `src`
# de quem importa; e o teste fora do `src` usa o `src` ao lado.
# O que ela nao reconhece passa calado: o `/` para a raiz, o namespace que troca o nome da pasta (o `App\` do PHP em
# `src/`), o `src/main` visto do `src/test`, Go, Rust, `import pacote` da raiz, `use X\{A, B}`, o nome ou o caminho
# na linha de baixo (`from pacote import (`), caminho montado com variavel, pasta no `escreve`, arquivo novo e teste
# que ninguem escreve.
#
# so_import: a linha l sem o comentario, ou "" quando ela nao importa nada. O `#include` do C nao e comentario.
function so_import(l) {
  gsub(/\/\*[^*]*\*+([^\/*][^*]*\*+)*\//, " ", l)
  if (l ~ /^[ \t]*(\/\/|\*|\/\*|--|<!--)/) return ""
  if (l !~ /^[ \t]*#/) sub(/[ \t]#.*$/, "", l)
  else if (l !~ /^[ \t]*#[ \t]*include[^A-Za-z0-9_]/) return ""
  sub(/[ \t]\/\/.*$/, "", l)
  return (l ~ /(^|[^A-Za-z0-9_])(import|from|require|require_relative|use|using|include|load|source)([^A-Za-z0-9_]|$)/) ? l : ""
}
# mesmo_arquivo: o caminho r, ja resolvido, e o de f. b1 e o f sem a extensao, e b0 a pasta, no `index` e no
# `__init__`. O `./api.js` vale para o `api.ts`; o `./api.css`, nao.
function mesmo_arquivo(r, f, b1, b0) {
  if (r == "") return 0
  if (r == f || r == b1 || r == b0) return 1
  return f ~ /\.[cm]?tsx?$/ && sub(/\.[cm]?jsx?$/, "", r) && r == b1
}
# src_de: a pasta `src` mais perto acima de p, com a barra no fim; sem ela, "". Sem `match`: o one-true-awk, base do
# awk do macOS, erra o RLENGTH desta busca de vez em quando.
function src_de(p,   n, i, x, s, r) {
  n = split(p, x, "/")
  for (i = 1; i < n; i++) { s = s x[i] "/"; if (x[i] == "src") r = s }
  return r
}
# raizes: enche R com as pastas de onde o caminho que nao e relativo pode partir, e devolve quantas: o projeto,
# cada pasta de f que tambem tem a e, com a fora de todo `src`, o `src` de f, se a pasta dele tem a.
function raizes(a, f, R,   i, n, nx, x, p, s) {
  R[n = 1] = ""
  nx = split(f, x, "/")
  for (i = 1; i < nx; i++) {
    p = p x[i] "/"
    if (substr(a, 1, length(p)) == p) R[++n] = p
  }
  s = src_de(f); p = substr(s, 1, length(s) - 4)
  if (s != "" && src_de(a) == "" && substr(a, 1, length(p)) == p) R[++n] = s
  return n
}
# importa: a linha de import l, do arquivo a, traz o arquivo f. O caminho entre aspas parte da pasta de a quando
# comeca por `./` ou `../` (o `/../` do `__DIR__` tambem) e no `#include`; senao, de uma das raizes. Com o atalho
# (`@/`, `~/`), a dentro de um `src` so parte dele; fora, a raiz e um `src` ou o nome tem barra. O que comeca por
# `/` e rota (`app.use("/pedidos", ...)`).
function importa(l, a, f,   b0, b1, d, nm, q, m, r, resto, pos, pat, sa, R, nr, k, n, atalho, barra) {
  sub(/^(\.\/)+/, "", a)
  sa = src_de(a); nr = raizes(a, f, R)
  b1 = sem_ext(f); b0 = b1
  if (nomede(b1) == "index" || nomede(b1) == "__init__") b0 = dirde(b1)
  nm = nomede(b0); d = dirde(b0)
  q = sprintf("%c", 39)
  while (match(l, "\"[^\"]*\"|" q "[^" q "]*" q)) {
    m = substr(l, RSTART + 1, RLENGTH - 2)
    l = substr(l, 1, RSTART - 1) " " substr(l, RSTART + RLENGTH)
    sub(/\?.*$/, "", m)
    if (m ~ /^\/?\.\.?(\/|$)/) {
      if (mesmo_arquivo(resolve(dirde(a) "/" m), f, b1, b0)) return 1
      continue
    }
    if (m == f || (l ~ /^[ \t]*#/ && resolve(dirde(a) "/" m) == f)) return 1
    atalho = sub(/^[@~#$]\/?/, "", m)
    barra = (m ~ /^[^\/].*\//)
    for (k = 1; k <= nr; k++) {
      if (atalho && sa != "") { if (R[k] != sa) continue }
      else if (!barra && !(atalho && R[k] ~ /(^|\/)src\/$/)) continue
      if (mesmo_arquivo(resolve(R[k] m), f, b1, b0)) return 1
    }
    # o nome com pontos do Lua
    if (m !~ /\// && index(m, ".")) {
      gsub(/\./, "/", m)
      for (k = 1; k <= nr; k++) if (R[k] m == b0) return 1
    }
  }
  if (ache_caminho(l, f)) return 1
  # o `from` com pontos do Python: um ponto e a pasta de a, e cada ponto a mais sobe uma
  if (match(l, /(^|[ \t])from[ \t]+\.[A-Za-z0-9_.]*[ \t]+import/)) {
    m = substr(l, RSTART, RLENGTH); resto = substr(l, RSTART + RLENGTH)
    sub(/^[ \t]*from[ \t]+\./, "", m); sub(/[ \t]+import$/, "", m)
    r = dirde(a)
    while (sub(/^\./, "", m)) r = dirde(r)
    gsub(/\./, "/", m)
    r = resolve(r "/" m)
    return r != "" && (r == b0 || (r == d && ache_tok(resto, nm)))
  }
  # `from x` sem o `import` nao e import: e a consulta de SQL, numa linha dela
  if (l ~ /(^|[ \t])from[ \t]/ && l !~ /[ \t]import([^A-Za-z0-9_]|$)/) return 0
  sub(/use[ \t]+\\/, "use ", l)
  l = tolower(l); gsub(/[\\.]/, "/", l)
  b0 = tolower(b0); gsub(/\./, "/", b0); d = tolower(d); gsub(/\./, "/", d); nm = tolower(nm)
  for (k = 1; k <= nr; k++) {
    n = length(R[k])
    # sem pasta depois da raiz sobra um nome solto, e nome solto e pacote
    if (length(d) <= n) continue
    if (ache_tok(l, substr(b0, n + 1))) return 1
    pat = "from " substr(d, n + 1) " import"
    pos = index(l, pat)
    if (pos > 0 && ache_tok(substr(l, pos + length(pat)), nm)) return 1
  }
  return 0
}
function confere_uso_entre_frentes(   i, j, x, y, a, f, n, l, nl, ni, imp, txt, num, ja) {
  for (i = 1; i <= nt; i++) if (fr[i] > 0 && status[i] != "pendente") return
  for (i = 1; i <= nt; i++) {
    if (fr[i] == 0) continue
    for (x = 1; x <= nw[i]; x++) {
      a = w[i, x]
      # JSON e texto nao importam nada; pasta, com ou sem a barra no fim, faz o mawk abortar na leitura.
      if (a == "" || a == "-" || a ~ /\.(md|txt|csv|json)$/ || ehdir(a)) continue
      if (!(a in imp)) {
        nl = ni = 0
        while ((getline l < (base "/" a)) > 0) {
          nl++
          if ((l = so_import(l)) != "") { txt[a, ++ni] = l; num[a, ni] = nl }
        }
        close(base "/" a)
        imp[a] = ni
      }
      for (j = 1; j <= nt; j++) {
        if (j == i || fr[j] == 0 || fr[j] == fr[i]) continue
        for (y = 1; y <= nw[j]; y++) {
          f = w[j, y]; sub(/^(\.\/)+/, "", f)
          if (f == "" || f == "-" || substr(f, length(f), 1) == "/" || f == a || (a SUBSEP f) in ja) continue
          for (n = 1; n <= imp[a]; n++) if (importa(txt[a, n], a, f)) break
          if (n > imp[a]) continue
          ja[a, f] = 1
          erro(tid[i] " (frente " fr[i] ") e " tid[j] " (frente " fr[j] "): " a ":" num[a, n] " usa " f ", que a frente " fr[j] " escreve; leve o que as duas usam para a frente 0, ou junte as tarefas na mesma frente (uso-entre-frentes)")
        }
      }
    }
  }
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
    verifica_item(tid[atual], verifica[atual], linhaverifica[atual])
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
  nc_sec = 0; nc_n = 0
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
  navisos = 0; viu_commit = 0; commit_plano = ""; viu_fora = 0; avisou_sem_git = 0
  chave_ambiente = "prumo.ambiente"; trailer_head = "Codigo-HEAD"; msg_fora = ""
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
    # NÃO CONFERIDO (T-1918, D10): as linhas de tabela da secao (de qualquer nivel) ate o proximo titulo.
    if (line ~ /^#+[ \t]/) nc_sec = (line ~ /^#+[ \t]+(NÃO|NAO) CONFERIDO[ \t\r]*$/)
    else if (nc_sec && line ~ /^[ \t]*\|/) nc_l[++nc_n] = line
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
          for (cm = 2; cm <= ncm; cm += 2) { itac[++nitm] = curac; ittx[nitm] = cmdi[cm]; itlinha[nitm] = line }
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
      else if (campo == "entrega") {
        if (++visto_h[campo] > 1) erro("campo duplicado no cabecalho: " campo)
        if (valor != "producao") erro("entrega so aceita producao, e veio: " valor " (sem a linha, a entrega para na branch de integracao)")
        else entrega_v = valor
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
      textotarefa[atual] = textotarefa[atual] " " valor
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
      else if (campo == "verifica") { verifica[atual] = valor; linhaverifica[atual] = line }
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
  if (entrega_v != "" && devs_n > 1) erro("entrega so com devs 1: com mais devs, quem junta as frentes leva a producao")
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
  for (i = 1; i <= nitm; i++) if (itac[i] in aberto) verifica_item(itac[i], ittx[i], itlinha[i])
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

  # D10 (T-1918): o plano fechado (todas as tarefas concluidas, ou o status concluido) so vale com tudo
  # conferido. Plano sem a secao NÃO CONFERIDO, ou ainda com tarefa aberta, nao e alcancado.
  if (nt > 0 && nc_n > 0) {
    fechou = (statusplano ~ /^(conclu|implementada)/)
    if (!fechou) { fechou = 1; for (i = 1; i <= nt; i++) if (status[i] != "concluida") fechou = 0 }
    if (fechou) nc_confere()
  }

  # --dados (AC-941): imprime o que o `prompts` e o `trailer` leem, por tabulacao, sem conferir prompt.
  # Com ciclo nao ha etapa e sai 1; os demais erros de conferencia nao mudam a saida.
  # A ultima coluna da linha `tarefa` e o estado: pendente, em-andamento ou concluida, e `-` sem status.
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
      print "tarefa\t" tid[i] "\t" ttl[i] "\t" etapa[i] "\t" (frente[i] == "" ? "-" : frente[i]) "\t" refs[i] "\t" depende[i] "\t" escreve[i] "\t" (status[i] == "" ? "-" : status[i])
    exit 0
  }

  # --registro (T-910, D1 a D3 e D12): o que a conferencia conjunta le de cada plano, por tabulacao,
  # depois de conferir o plano sozinho: `valido` diz se ele passou. O awk de um plano nao sabe dos
  # outros; quem junta e o segundo passo em sh. Sempre sai 0.
  if (dados == 2) {
    pn = arquivo; sub(/^.*\//, "", pn); sub(/\.md$/, "", pn)
    propria = arquivo
    if (index(propria, base "/") == 1) propria = substr(propria, length(base) + 2)
    # sit: a familia do status, com o plano sem tarefa aberta como concluido. Sem tarefa que se leia ele nao esta
    # fechado: ab ja comeca aberto quando nt == 0.
    sit = familia(statusplano)
    ab = (nt == 0)
    for (i = 1; i <= nt; i++) if (status[i] != "concluida") ab = 1
    if (!ab && (sit == "proposto" || sit == "execucao")) sit = "concluido"
    dp = depois_v; sub(/\.md$/, "", dp); if (dp == "") dp = "-"
    # O 4o campo e sim, nao ou ciclo (ciclo entre as tarefas): o plano vale so com sim.
    print "plano\t" pn "\t" sit "\t" (ciclo ? "ciclo" : (nerros == 0 ? "sim" : "nao")) "\t" devs_n "\t" dp "\t" (comp_v == "" ? "-" : comp_v) "\t" propria
    for (i = 1; i <= nt; i++) {
      fid = pn
      if (devs_n >= 2 && frente[i] ~ /^[0-9]+$/) fid = pn "." frente[i]
      print "tarefa\t" tid[i] "\t" (status[i] == "" ? "-" : status[i]) "\t" fid "\t" (escreve[i] == "" ? "-" : escreve[i])
    }
    for (c = 1; c <= ncom; c++) print "comunicado\t" pnc "\t" ctipo[c] "\t" cid[c] "\t" cdest[c]
    exit 0
  }

  nome = arquivo; sub(/^.*\//, "", nome)
  if (nerros == 0)
    for (i = 1; i <= nt; i++) if (status[i] == "pendente") confere_linhas_citadas(i)
  # Fora do --registro, de proposito: a regra le o codigo da arvore, e a frente que acabou de digitar o import
  # sairia do --donos, com a trava solta para ela.
  if (devs_n >= 2) confere_uso_entre_frentes()
  if (nerros > 0) {
    for (e = 1; e <= nerros; e++) print "FALHA  " nome ": " erros[e]
    print "plano vermelho: " nerros " falha(s) em " nome
    exit 1
  }

  printf "plano ok: %s: %d tarefas, %d etapas, etapa 1 com %d (limite %d), caminho critico %d\n", nome, nt, maxetapa, largura[1], limite, maxetapa
  if (aviso != "") print "AVISO  " nome ": " aviso
  for (k = 1; k <= navisos; k++) print "AVISO  " nome ": " avisos[k]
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
  printf '%s' "$reg" | awk -F '\t' -v modo="$1" -v arquivo="$2" "$AWK_COMUM"'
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
# Com devs 2 ou mais, a frente da tarefa e de 0 a devs (o fid e <plano>.<n>): a tarefa sem frente nao sai no --donos.
function fr_ok(p, k,   f, n) {
  f = tfr[p, k]
  if (index(f, nome[p] ".") != 1) return 0
  n = substr(f, length(nome[p]) + 2)
  return (n ~ /^[0-9]+$/ && n + 0 <= dvs[p] + 0)
}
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
  np++; nome[np] = $2; sit[np] = $3; val[np] = $4; dvs[np] = $5; depois[np] = $6; comp[np] = $7; propria[np] = $8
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
    # o plano sai como `compartilhado`. Fora dos donos: o plano que espera o citado em `depois:` (D12) e o que
    # reprova (AC-930), salvo o repartido (devs 2 ou mais), unico em execucao e sem ciclo: esse segue dono, com a
    # quinta coluna `erro` (AC-3700). A causa vai ao stderr.
    vivos = 0
    for (p = 1; p <= np; p++) if (sit[p] == "execucao" && !espera(p)) vivos++
    ne = 0
    for (p = 1; p <= np; p++) {
      if (sit[p] != "execucao") continue
      comerro[p] = 0
      if (val[p] != "sim") {
        comerro[p] = (dvs[p] + 0 >= 2 && vivos == 1 && val[p] != "ciclo" && !espera(p))
        print (comerro[p] ? "com erro, e segue dono" : "fora do --donos") ": o plano " nome[p] " reprova sozinho; rode o verificar-plano.sh nele para ver a causa" > "/dev/stderr"
        if (!comerro[p]) continue
      } else {
        if (espera(p)) continue
        confere(p)
        fora = 0
        for (e = 1; e <= nmsg; e++) {
          if (msg[e] !~ /^FALHA/) continue
          fora = 1
          comerro[p] = (dvs[p] + 0 >= 2 && vivos == 1)
          x = msg[e]; sub(/^FALHA  [^:]*: /, "", x)
          print (comerro[p] ? "com erro, e segue dono" : "fora do --donos") ": o plano " nome[p] " reprova na conferencia conjunta: " x > "/dev/stderr"
        }
        if (fora && !comerro[p]) continue
      }
      for (k = 1; k <= nt[p]; k++) {
        if (!aberta(p, k) || (dvs[p] + 0 >= 2 && !fr_ok(p, k))) continue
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
      print ea[e] "\t" (comum ? "compartilhado" : nome[ep[e]]) "\t" et[e] "\t" ef[e] (comerro[ep[e]] ? "\terro" : "")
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

# O status do cabecalho de um plano (`> ... status: aprovado ...`), como o awk de cada plano o le.
status_do_cabecalho() {
  awk '/^>/ && match($0, /status: [a-z-]+/) { print substr($0, RSTART + 8, RLENGTH - 8); exit }' "$1"
}

# Um plano ativo por vez: ativo e o `aprovado` ou o `em-implementacao` (os dois estao em execucao). Com um plano
# ativo, outro ativo na mesma pasta reprova, nomeando-o. Fechar (`concluido`) ou arquivar (`arquivado`) o atual
# vem antes de aprovar o seguinte; os outros status (pendente, proposto) nao contam.
outro_ativo() {
  case "$(status_do_cabecalho "$1")" in aprovado|em-implementacao) ;; *) return 0 ;; esac
  for o in "$(dirname "$1")"/*.md; do
    [ -f "$o" ] || continue
    [ "$o" = "$1" ] && continue
    st=$(status_do_cabecalho "$o")
    case "$st" in
      aprovado|em-implementacao)
        printf 'FALHA  %s: o plano %s tambem esta ativo (%s) na mesma pasta; feche (concluido) ou arquive (arquivado) um dos dois antes de aprovar o outro (um plano ativo por vez)\n' "$(basename "$1")" "$(basename "$o")" "$st" ;;
    esac
  done
  return 0
}

# situacao_de <plano>: proposto, execucao, concluido, fora ou sem, como a conferencia conjunta o ve. Sem linha
# `plano` (o arquivo sem bloco), le o cabecalho: o que fechou e concluido, o que nao tem status e sem.
situacao_de() {
  s=$(validar "$1" 2 | awk -F '\t' '$1 == "plano" { print $3; exit }')
  [ -n "$s" ] || s=$(awk -v palavra="$(status_do_cabecalho "$1")" "$AWK_COMUM"'BEGIN { print familia(palavra) }')
  printf '%s\n' "$s"
}

# conferir_alvo <plano>: o plano sozinho, como sempre, e depois contra os outros abertos da pasta.
# So o plano aberto (D1) e conferido em conjunto, e so com dois ou mais abertos: fora disso a saida e a
# de sempre, byte a byte (AC-912).
conferir_alvo() {
  saida=$(validar "$1" 0); rc=$?
  situacao=$(situacao_de "$1")
  extra=""
  case "$situacao" in
    proposto|execucao)
      registros "$(dirname "$1")"
      extra=$(conjunto verificar "$(basename "$1")"; comunicados_conjunto "$(basename "$1" .md)") ;;
  esac
  aprovados=$(outro_ativo "$1")
  if [ -n "$aprovados" ]; then
    extra=$(printf '%s\n%s' "$extra" "$aprovados" | grep .)
  fi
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
  done | awk -F '\t' -v formato="${formato:-DDMMAA}" '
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
  --situacao)
    [ "$#" -eq 2 ] && [ -f "$2" ] || { printf 'uso: verificar-plano.sh --situacao <plano>\n' >&2; exit 2; }
    situacao_de "$2"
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
