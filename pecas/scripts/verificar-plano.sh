#!/bin/sh
# Valida o grafo de execucao de uma feature: dependencias, etapas, donos de arquivo e de contrato.
#
# Uso:
#   sh spec/_fontes/verificar-plano.sh                      # todas as features com bloco ```plano
#   sh spec/_fontes/verificar-plano.sh spec/features/x.md   # uma feature
#   sh spec/_fontes/verificar-plano.sh --dados spec/features/x.md   # so os dados do plano, sem conferir prompt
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
  awk -v arquivo="$1" -v base="$(raiz_do_plano "$1")" -v dados="${2:-0}" '
function trim(s) {
  sub(/^[ \t\r]+/, "", s)
  sub(/[ \t\r]+$/, "", s)
  return s
}
function erro(msg) {
  erros[++nerros] = msg
}
# O degrau fala por erro no plano com `Verificação:` e por aviso nos mais antigos (D5).
function degrau(msg) {
  if (anyver) erro(msg)
  else avdegrau = avdegrau (avdegrau == "" ? "" : "; ") msg
}
# Diretorio: o caminho com `/` no fim, ou o que ja e pasta no disco. O que ainda nao existe e
# arquivo a criar. O awk POSIX nao testa pasta, e o caminho vai entre aspas simples para o shell.
function ehdir(c,   n, q, k, s) {
  if (c == "") return 0
  if (substr(c, length(c), 1) == "/") return 1
  n = split(base "/" c, q, "\047")
  s = q[1]
  for (k = 2; k <= n; k++) s = s "\047\\\047\047" q[k]
  return system("test -d \047" s "\047") == 0
}
function par(i, j) {
  return (i < j) ? i SUBSEP j : j SUBSEP i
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
function flush(   i, n, p, c) {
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
  comp_v = ""; statusplano = ""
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
        if (chk ~ /^[ \t]*[0-9]+[.)][ \t]/ && chk ~ /`[^`]+`/) nitem[curac]++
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

  nome = arquivo; sub(/^.*\//, "", nome)
  if (nerros > 0) {
    for (e = 1; e <= nerros; e++) print "FALHA  " nome ": " erros[e]
    print "plano vermelho: " nerros " falha(s) em " nome
    exit 1
  }

  printf "plano ok: %s: %d tarefas, %d etapas, etapa 1 com %d (limite %d), caminho critico %d\n", nome, nt, maxetapa, largura[1], limite, maxetapa
  if (aviso != "") print "AVISO  " nome ": " aviso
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

dados=0
if [ "${1:-}" = "--dados" ]; then
  dados=1
  shift
  [ "$#" -eq 1 ] || { printf 'uso: verificar-plano.sh --dados <plano>\n' >&2; exit 2; }
fi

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
    validar "$alvo" "$dados" || falhas=$((falhas + 1))
  done
else
  achou=0
  for alvo in "$raiz"/spec/features/*.md; do
    [ -f "$alvo" ] || continue
    grep -q '^```plano' "$alvo" || continue
    achou=1
    validar "$alvo" || falhas=$((falhas + 1))
  done
  [ "$achou" -eq 1 ] || printf 'plano: nenhum grafo em spec/features\n'
fi

[ "$falhas" -eq 0 ]
