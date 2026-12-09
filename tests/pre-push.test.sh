#!/bin/sh
# Harness do .githooks/pre-push, em repositórios descartáveis com remoto bare. O gancho, a trava e o portão
# de versão são copiados para cada repositório temporário, e a lista de termos inventada entra só pelo
# config desse repositório (prumo.termos). HOME e o git config do usuário são isolados: o resultado não
# depende da máquina de quem roda (nem da lista real, nem de prumo.termos global).
#
# Casos: o termo que entra num commit e sai no seguinte (recusado, o remoto bare fica sem a ref); o envio
# limpo (aceito, controle); a tag v* com termo na mensagem e com termo na árvore (recusadas); a tag limpa
# (aceita); e a tag com e-mail fora do domínio de exemplo no tagger (aceita: o cabeçalho não passa pela
# trava, só o corpo). Os achados de propósito se montam aqui por partes, e este arquivo passa pela trava.
#
# Uso: sh tests/pre-push.test.sh

set -u
KIT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

export HOME="$T/home" XDG_CONFIG_HOME="$T/config" GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_CONFIG_NOSYSTEM=1
unset PRUMO_SO_PADROES GITHUB_ACTIONS GITHUB_EVENT_NAME GIT_CONFIG_COUNT
mkdir -p "$HOME"
git config --global user.name Teste
git config --global user.email teste@example.com
git config --global init.defaultBranch main

arroba=@
termo=zumbi-quartzo
LISTA="$T/lista-de-termos"
printf '# lista inventada deste teste\n%s\n' "$termo" > "$LISTA"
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

# Repositório temporário com o gancho, a trava, o portão de versão, a lista no config e um remoto bare.
# O commit inicial é limpo, com a versão 1.0.0 no package.json e no CHANGELOG, para a tag v1.0.0 passar no portão.
repo() {
  R="$T/$1"
  B="$T/$1.git"
  git init -q --bare "$B" || exit 1
  mkdir -p "$R/.githooks" "$R/manutencao" && cd "$R" || exit 1
  git init -q
  cp "$KIT/.githooks/pre-push" .githooks/pre-push && chmod +x .githooks/pre-push
  cp "$KIT/manutencao/verificar-generico.sh" "$KIT/manutencao/verificar-versao.sh" manutencao/
  git config core.hooksPath .githooks
  git config prumo.termos "$LISTA"
  git remote add origin "$B"
  printf '{"version": "1.0.0"}\n' > package.json
  printf '## v1.0.0 (2026-12-08)\n\nPrimeira versão.\n' > CHANGELOG.md
  printf '# Projeto de teste\n' > README.md
  git add -A && git commit -q -m "versão inicial"
}

# Envia e diz "aceito" ou "recusado". A saída do gancho vai a $T/err.
envio() {
  if git push -q origin "$@" > "$T/out" 2> "$T/err"; then echo aceito; else echo recusado; fi
}
# Diz "presente" ou "ausente" a ref no remoto bare do repositório atual.
no_remoto() {
  if git -C "$B" rev-parse -q --verify "$1" > /dev/null; then echo presente; else echo ausente; fi
}
# Diz "sim" se o termo apareceu na saída do envio (o gancho não pode imprimir o texto casado).
vazou() {
  if grep -qF "$termo" "$T/out" "$T/err"; then echo sim; else echo nao; fi
}

# 1. O termo entra num commit e sai no seguinte: o envio é recusado, e o remoto bare não recebe a ref.
repo entra-e-sai
printf 'nota: %s\n' "$termo" > nota.md && git add -A && git commit -q -m "nota com o termo"
printf 'nota limpa\n' > nota.md && git add -A && git commit -q -m "nota sem o termo"
conferir "entra e sai: o envio é recusado" recusado "$(envio main)"
conferir "entra e sai: o remoto fica sem a ref" ausente "$(no_remoto refs/heads/main)"
conferir "entra e sai: a saída não traz o termo" nao "$(vazou)"

# Controle: a mesma história sem o termo sobe, para o gancho não recusar tudo.
repo limpo
printf 'nota limpa\n' > nota.md && git add -A && git commit -q -m "nota limpa"
conferir "limpo: o envio é aceito" aceito "$(envio main)"
conferir "limpo: o remoto recebe a ref" presente "$(no_remoto refs/heads/main)"

# 2. Tag v* com termo na mensagem: a árvore está limpa, e a tag é recusada pelo corpo da mensagem.
repo tag-mensagem
printf 'Versão 1.0.0\n\nInclui %s.\n' "$termo" > "$T/msg"
git tag -a v1.0.0 -F "$T/msg"
conferir "tag com termo na mensagem: recusada" recusado "$(envio refs/tags/v1.0.0)"
conferir "tag com termo na mensagem: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v1.0.0)"
conferir "tag com termo na mensagem: a saída não traz o termo" nao "$(vazou)"

# 3. Tag v* com termo na árvore do commit tagueado. O commit já está no remoto (entrou com --no-verify, como
# na nota do D3), então só a conferência da árvore da tag pega; a faixa de commits não tem nada a subir.
repo tag-arvore
printf 'nota: %s\n' "$termo" > nota.md && git add -A && git commit -q -m "nota com o termo"
git push -q --no-verify origin main
git tag -a v1.0.0 -m "Versão 1.0.0"
conferir "tag com termo na árvore: recusada" recusado "$(envio refs/tags/v1.0.0)"
conferir "tag com termo na árvore: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v1.0.0)"

# 4. Tag v* limpa: aceita.
repo tag-limpa
git tag -a v1.0.0 -m "Versão 1.0.0"
conferir "tag limpa: aceita" aceito "$(envio refs/tags/v1.0.0)"
conferir "tag limpa: o remoto recebe a tag" presente "$(no_remoto refs/tags/v1.0.0)"

# 5. Tag v* limpa com e-mail fora do domínio de exemplo no tagger: aceita. O e-mail fica no cabeçalho da tag;
# o corpo, que é o que passa pela trava, não o tem. O e-mail se monta por partes, por causa da trava.
repo tag-tagger
dominio=provedor-fantasia.net
email="ana${arroba}${dominio}"
GIT_COMMITTER_EMAIL="$email" git tag -a v1.0.0 -m "Versão 1.0.0"
conferir "tagger: o e-mail está no cabeçalho da tag" sim "$(git cat-file -p refs/tags/v1.0.0 | grep -qF "$email" && echo sim || echo nao)"
conferir "tagger: aceita" aceito "$(envio refs/tags/v1.0.0)"
conferir "tagger: o remoto recebe a tag" presente "$(no_remoto refs/tags/v1.0.0)"

# 6. Tag anotada que não é de versão: o corpo dela chega ao remoto do mesmo jeito, e a decisão é pela ref
# remota. Termo no corpo: recusada. Controle: a mesma tag limpa sobe.
repo marco-mensagem
git tag -a marco -m "marco com $termo"
conferir "marco com termo no corpo: recusada" recusado "$(envio refs/tags/marco)"
conferir "marco com termo no corpo: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/marco)"
conferir "marco com termo no corpo: a saída não traz o termo" nao "$(vazou)"
repo marco-limpo
git tag -a marco -m "marco limpo"
conferir "marco limpo: aceita" aceito "$(envio refs/tags/marco)"
conferir "marco limpo: o remoto recebe a tag" presente "$(no_remoto refs/tags/marco)"

# 7. A linha # do corpo da tag é texto publicado: a tag a leva, e a trava a confere.
repo tag-comentario
printf 'Versão 1.0.0\n\n# %s\n' "$termo" > "$T/msg"
git tag -a v1.0.0 -F "$T/msg" --cleanup=verbatim
conferir "tag com termo numa linha #: o corpo guardado tem a linha" sim "$(git for-each-ref --format='%(contents)' refs/tags/v1.0.0 | grep -qF "# $termo" && echo sim || echo nao)"
conferir "tag com termo numa linha #: recusada" recusado "$(envio refs/tags/v1.0.0)"
conferir "tag com termo numa linha #: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v1.0.0)"

# 8. A ref remota decide, não a local: a tag local com outro nome sobe como versão e passa pelo portão
# inteiro (corpo, árvore e versão); sem o termo e com a versão errada, o portão de versão recusa.
repo remota-versao-mensagem
git tag -a marco -m "marco com $termo"
conferir "marco:v9.9.9 com termo no corpo: recusada" recusado "$(envio refs/tags/marco:refs/tags/v9.9.9)"
conferir "marco:v9.9.9 com termo no corpo: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v9.9.9)"
repo remota-versao-arvore
printf 'nota: %s\n' "$termo" > nota.md && git add -A && git commit -q -m "nota com o termo"
git push -q --no-verify origin main
git tag -a marco -m "marco limpo"
conferir "marco:v1.0.0 com termo na árvore: recusada" recusado "$(envio refs/tags/marco:refs/tags/v1.0.0)"
conferir "marco:v1.0.0 com termo na árvore: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v1.0.0)"
repo remota-versao-portao
git tag -a marco -m "marco limpo"
conferir "marco:v9.9.9 limpa, versão que não bate: recusada pelo portão de versão" recusado "$(envio refs/tags/marco:refs/tags/v9.9.9)"
conferir "marco:v9.9.9 limpa, versão que não bate: o remoto fica sem a tag" ausente "$(no_remoto refs/tags/v9.9.9)"
repo remota-versao-limpa
git tag -a marco -m "marco limpo"
conferir "marco:v1.0.0 limpa, versão que bate: aceita" aceito "$(envio refs/tags/marco:refs/tags/v1.0.0)"
conferir "marco:v1.0.0 limpa, versão que bate: o remoto recebe a tag" presente "$(no_remoto refs/tags/v1.0.0)"
# A tag de versão que sobe com outro nome na ref remota deixa de ser de versão: só o corpo é conferido.
repo versao-como-marco
git tag -a v1.0.0 -m "Versão 1.0.0"
conferir "v1.0.0:marco limpa: aceita" aceito "$(envio refs/tags/v1.0.0:refs/tags/marco)"

# 9. Commit de merge: a mensagem e a árvore dele contam, mesmo que as pontas estejam limpas.
repo merge-mensagem
git checkout -q -b lado && printf 'lado\n' > lado.md && git add -A && git commit -q -m "lado"
git checkout -q main && printf 'main\n' > main.md && git add -A && git commit -q -m "main"
git push -q origin main
git merge -q --no-ff -m "merge com $termo" lado > /dev/null 2>&1
conferir "merge com termo na mensagem: recusado" recusado "$(envio main)"
repo merge-arvore
git checkout -q -b lado && printf 'lado\n' > lado.md && git add -A && git commit -q -m "lado"
git checkout -q main && printf 'main\n' > main.md && git add -A && git commit -q -m "main"
git push -q origin main
git merge -q --no-commit --no-ff lado > /dev/null 2>&1
printf 'soma: %s\n' "$termo" > soma.md && git add -A && git commit -q --no-verify -m "merge lado"
conferir "merge com termo somado na árvore: recusado" recusado "$(envio main)"
conferir "merge com termo somado na árvore: o remoto fica onde estava" ausente "$(git -C "$B" log -1 --format=%H -- soma.md > "$T/h"; [ -s "$T/h" ] && echo presente || echo ausente)"

printf 'pre-push: %s ok, %s falha(s)\n' "$ok" "$falhas"
[ "$falhas" -eq 0 ]
