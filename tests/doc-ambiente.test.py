#!/usr/bin/env python3
"""Prova que a documentação diz o que a escolha do ambiente de IA muda e o que se perde (AC-2112).

- README: a pergunta única em linguagem simples, com os três atalhos e o Personalizado, e o link à DOCUMENTACAO.
- DOCUMENTACAO: os grupos, os destinos, as chaves do kit.json, a mensagem neutra, PRUMO_TAREFA, SPEC_OK,
  MENSAGEM_OK, o mapa local, e os avisos de git clean -x, git stash -a e worktree.
- SKILL e as três cópias do etapa.md: o commit vai com PRUMO_TAREFA=T-NNN; o T-NNN e o Spec-OK só entram na
  mensagem quando ela não é neutra; o título e a descrição da MR e o nome do branch não levam marca do kit.
- Com 2 ou mais devs: a nota menor vai à `### Frente <n>` (SKILL, juiz.md, ambiente-ia.md e as três cópias do
  etapa.md) e, com o plano no ambiente à parte, a aprovação e a fundação salvam e enviam o ambiente (SKILL).
- F2 (AC-2317): README e DOCUMENTACAO falam em quatro atalhos (o `aparte`), os sete subcomandos do
  `prumo ambiente` com os códigos de saída, o aviso de saída de dado, a lista de termos e onde ela mora, de quem
  são os arquivos termos, aceitos e escapes, o que o remover faz com o sobreposto e os limites (o worktree novo, o worktree ligado,
  o git clean -x, o git stash -a e o git cru com os ganchos desligados); o README diz o atalho 4 em linguagem simples.
- 281226-3 (AC-3607): README e DOCUMENTACAO dizem onde a chave para, o que fazer com o falso achado e com a chave
  que já subiu, e cada limite da procura; o COMO-REPLICAR manda a chave para uma variável.

Os textos têm quebra de linha no meio da frase: a comparação junta os espaços antes. Uso:
python3 tests/doc-ambiente.test.py [RAIZ]; sem RAIZ, testa o kit em que o teste está.
"""
import os
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.realpath(sys.argv[1]) if len(sys.argv) > 1 else AQUI

README = "README.md"
DOC = "docs/DOCUMENTACAO.md"
SKILL = "pecas/spec/SKILL.md"
ETAPAS = ["manutencao/agentes/etapa.md", "pecas/claude/agents/etapa.md", "pecas/opencode/agents/etapa.md"]
JUIZ = "pecas/spec/templates/juiz.md"
GUIA = "pecas/spec/templates/ambiente-ia.md"
ANTIGO = "ignorar e versionar"

FALHAS = []
TOTAL = 0


def conferir(nome, ok):
    global TOTAL
    TOTAL += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        FALHAS.append(nome)


def ler(rel):
    """O texto do arquivo com os espaços juntos; vazio se o arquivo não existe (a falha aparece nas frases)."""
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return " ".join(f.read().split())


def conferir_frases(rotulo, texto, frases):
    for nome, trecho in frases:
        conferir(f"{rotulo}: {nome}", trecho in texto)


README_FRASES = [
    ("a pergunta única", "Onde fica o ambiente de IA deste projeto?"),
    ("o atalho tudo junto", "Tudo junto com o projeto"),
    ("o atalho a spec junto", "A spec junto, o resto só nesta máquina"),
    ("o atalho tudo só nesta máquina", "Tudo só nesta máquina"),
    ("o Personalizado", "Há também o **Personalizado**"),
    ("o link para a DOCUMENTACAO", "](docs/DOCUMENTACAO.md)"),
]

DOC_FRASES = [
    ("o grupo spec", "`spec`: a `spec/`"),
    ("o grupo planos", "`planos`: `docs/plans/` e `spec/estado.md`"),
    ("o grupo agente", "`agente`: `.claude/`, `.opencode/`"),
    ("o grupo instrucoes", "`instrucoes`: `CLAUDE.md` e `AGENTS.md`"),
    ("os destinos projeto e maquina", "`{grupo: projeto|maquina}`"),
    ("o atalho junto", "Tudo junto com o projeto (`junto`)"),
    ("o atalho spec", "A spec junto, o resto só nesta máquina (`spec`)"),
    ("o atalho maquina", "Tudo só nesta máquina (`maquina`)"),
    ("o Personalizado", "o Personalizado escolhe o destino de cada grupo"),
    ("a chave git.destinos", "git.destinos"),
    ("a chave git.fora", "git.fora"),
    ("a chave git.mensagem com kit ou neutra", "`git.mensagem`: `kit` ou `neutra`"),
    ("a mensagem neutra", "**A mensagem neutra**"),
    ("o que a neutra recusa", "`Plano:`, `Frente:`, `Spec-OK:`, `Doc-OK:` e `T-NNN`"),
    ("o padrão sem kit.json", "Sem `kit.json`, o hook assume a mensagem `kit`"),
    ("PRUMO_TAREFA", "PRUMO_TAREFA=T-NNN git commit"),
    ("SPEC_OK", 'SPEC_OK="<motivo>"'),
    ("MENSAGEM_OK", 'MENSAGEM_OK="<motivo>"'),
    ("o mapa local", "**O mapa local da tarefa**"),
    ("o caminho do mapa", "$(git rev-parse --git-common-dir)/prumo/mapa"),
    ("o aviso de git clean -x", "`git clean -x` apaga"),
    ("o aviso de git stash -a", "`git stash -a` recolhe"),
    ("o aviso de worktree", "Um worktree novo não traz `spec/` nem os hooks"),
    ("o limite do safety-net", "confere só os valores de `-m`, `--message` e `-F <arquivo>`"),
    ("o heredoc fora do safety-net", "O heredoc e o `-F -` ficam só com o hook `commit-msg`"),
]

# A mesma regra vai à SKILL e às três cópias do etapa.md (a fonte e as duas geradas).
COMMIT_FRASES = [
    ("o commit vai com PRUMO_TAREFA=T-NNN", "PRUMO_TAREFA=T-NNN git commit"),
    ("o T-NNN e o Spec-OK só entram quando a mensagem não é neutra", "só entram na mensagem quando ela não é neutra"),
    ("o SPEC_OK pelo ambiente", 'SPEC_OK="<motivo>"'),
    ("a MR e o branch sem marca do kit", "título e a descrição da MR e o nome do branch não levam marca do kit"),
]

# F2 (AC-2317): o quarto atalho, o comando prumo ambiente, os limites e o README em linguagem simples.
README_F2 = [
    ("os quatro atalhos", "São quatro atalhos"),
    ("o atalho à parte, com o nome técnico entre parênteses", "Num repositório à parte (`aparte`)"),
    ("o atalho à parte em linguagem simples", "o ambiente de IA fica num repositório separado, guardado fora da pasta do projeto"),
    ("a rede lista o enviar, o receber e o clonar", "`enviar`, `receber` e `clonar`"),
    ("a rede diz quatro coisas", "O prumo usa a internet para quatro coisas"),
]

DOC_F2 = [
    ("os quatro atalhos", "Os atalhos da tela são quatro"),
    ("o atalho à parte na tabela", "Num repositório à parte (`aparte`)"),
    ("a flag --ambiente com aparte", "`--ambiente junto|spec|maquina|aparte`"),
    ("a flag --destino com aparte", "`--destino GRUPO=projeto|maquina|aparte`"),
    ("a recusa fora da raiz git, com saída 2", "recusam com a saída `2` fora da raiz git"),
    ("o sobreposto mora em $HOME", "`$HOME/.prumo/ambientes/<nome>.git`"),
    ("o nome do sobreposto", "um hífen e 8 hexadecimais do caminho real"),
    ("a ligação nos dois lados", "no `.git/config` do projeto (`prumo.ambiente`)"),
    ("o subcomando iniciar", "`prumo ambiente iniciar`"),
    ("o subcomando clonar", "`prumo ambiente clonar <url>`"),
    ("o subcomando estado", "`prumo ambiente estado`"),
    ("o subcomando salvar", "`prumo ambiente salvar`"),
    ("o subcomando enviar", "`prumo ambiente enviar [--aceitar]`"),
    ("o subcomando receber", "`prumo ambiente receber`"),
    ("o subcomando remoto", "`prumo ambiente remoto <url>`"),
    ("o código de saída 0", "`0` feito, ou nada a fazer"),
    ("o código de saída 1", "`1` recusado, com o motivo"),
    ("o código de saída 2", "`2` uso inválido"),
    ("o código de saída 3", "`3` falta um passo seu, porque o outro lado andou"),
    ("o código de saída 4", "`4` o servidor não respondeu"),
    ("o estado sai sempre 0", "o `estado` sai sempre com `0`"),
    ("o aviso de saída de dado", "O aviso de saída de dado"),
    ("a URL com credencial não é impressa", "Se o endereço tiver senha ou token, eles não aparecem na tela"),
    ("a varredura confere cada commit que vai sair", "confere cada commit que vai sair"),
    ("o valor do achado mascarado", "só os 4 primeiros caracteres"),
    ("onde mora a lista de termos", "fica em `$HOME/.prumo/ambientes/<nome>.git/prumo/termos`, um termo por linha"),
    ("a lista de termos não é a do kit", "A lista do mantenedor do kit não serve aqui"),
    ("os arquivos termos, aceitos e escapes são do dev", "Os arquivos `termos`, `aceitos` e `escapes` são do dev"),
    ("o remover desliga e não apaga", "O `prumo remover` desliga o sobreposto e não o apaga"),
    ("nenhuma flag do remover apaga", "Nenhuma flag apaga"),
    ("o instalar depois religa o mesmo sobreposto", "religa o mesmo sobreposto"),
    ("a prévia do atualizar diz o que acontece ao sobreposto",
     "A prévia do `atualizar --escolhas` diz se o sobreposto nasce, é religado ou fica desligado"),
    ("o git.resumo do kit.json", "`git.resumo`"),
    ("o resumo nunca leva o caminho local nem credencial", "Ela nunca leva o caminho local nem credencial"),
    ("o resumo sem a spec à parte", "diz com remoto (veja `prumo ambiente estado`) no lugar do host"),
    ("o exemplo do resumo", "Num repositório à parte, enviado a github.com/org/ambiente"),
    ("o kit.json sem git.destinos não ganha resumo", "kit.json sem `git.destinos` não ganha resumo"),
    ("o limite do git clean -x no ambiente à parte", "O `git clean -x` apaga os arquivos do ambiente à parte"),
    ("o limite do git stash -a no ambiente à parte", "O `git stash -a` recolhe os arquivos do ambiente à parte"),
    ("o limite do worktree novo", "O worktree novo do projeto não traz o ambiente"),
    ("o limite do worktree ligado", "O worktree ligado"),
    ("o limite do git cru com os ganchos desligados",
     "O git cru com os ganchos desligados contorna o comando e os ganchos"),
]

# Com 2 ou mais devs, o `spec/estado.md` é um arquivo só para os dois: a nota menor vai à frente de cada um.
NA_FRENTE = "na `### Frente <n>` da `## Execução` do plano"
NOTA_FRASES = [
    (SKILL, "o que aparece fora da tarefa",
     "Com `devs` 2 ou mais, o registro vai à sua `### Frente <n>` da `## Execução` do plano"),
    (SKILL, "o achado menor da revisão", "| Menor | Vira uma linha em `spec/estado.md`; com `devs` 2 ou mais, " + NA_FRENTE),
    (JUIZ, "a NOTA do juiz", "`NOTA` vira uma linha em `spec/estado.md`, ou, com `devs` 2 ou mais, " + NA_FRENTE),
    (GUIA, "o guia do ambiente",
     "Com mais de um dev, o registro vai à `### Frente <n>` dele na `## Execução` do plano"),
] + [(etapa, "a triagem da etapa", "menor vira linha em `spec/estado.md` (com `devs` 2 ou mais, " + NA_FRENTE)
     for etapa in ETAPAS]

# Com o plano no ambiente à parte, quem leva o plano ao outro dev é o ambiente.
SALVA_E_ENVIA = "`npx @bsdesenv/prumo ambiente salvar` e `npx @bsdesenv/prumo ambiente enviar`"
APARTE_FRASES = [
    ("a aprovação envia o plano",
     "Com `devs` 2 ou mais e os planos no ambiente à parte, a aprovação termina com " + SALVA_E_ENVIA),
    ("a fundação envia o código e depois o ambiente",
     "Com o plano no ambiente à parte, a frente 0 termina com o `git push` do código e, depois dele, " + SALVA_E_ENVIA),
    ("a etapa envia o código, e só depois marca a tarefa e envia o ambiente",
     "primeiro o `git push` do código; só depois a marca `[concluida]` no plano, " + SALVA_E_ENVIA),
    ("a nota menor aberta vai ao estado.md quando o plano fecha",
     "| Nota menor ainda aberta na `### Frente <n>` quando o plano fecha | `estado.md` |"),
    ("a nota menor, à parte, no fim da etapa (regra 7)",
     "o registro vai à sua `### Frente <n>` da `## Execução` do plano (à parte, no fim da etapa)"),
    ("a nota menor, à parte, no fim da etapa (triagem)",
     "na `### Frente <n>` da `## Execução` do plano (à parte, no fim da etapa) |"),
    ("o passo 4: a marca depois do último recado, e a retomada pelo mapa",
     "Numa frente com o plano no ambiente à parte (`devs` 2 ou mais), a marca vem depois do `git push` e do último recado; até lá, a tarefa do `.git/prumo/mapa` com sha no HEAD está feita e não se refaz"),
    ("na ordem do fim da etapa, o recado vem antes da marca",
     "Todo recado vai antes da marca: com todas as tarefas da frente marcadas, o `comunicar` recusa."),
    ("o dono da frente se decide no servidor do ambiente",
     "O `assumir` confere e grava o dono no servidor do ambiente"),
    ("a aprovação recebe o ambiente antes de conferir o plano",
     "(com os planos no ambiente à parte, `npx @bsdesenv/prumo ambiente receber` antes"),
    ("o comunicar envia só o recado, na hora", "O `comunicar` envia só o recado, na hora"),
    ("recado, dono e pode-sair vêm do servidor",
     "Os recados, o dono de cada frente e o `pode-sair` saem do que o servidor tem, e não do arquivo daqui."),
    ("a emenda e o fechamento recebem antes e enviam depois",
     "(a emenda que o dono aprovou, o `status: concluído` do fechamento) começa com `npx @bsdesenv/prumo ambiente "
     "receber` e termina com `ambiente salvar` e `ambiente enviar`"),
    ("a segunda frente pede outra cópia do projeto", "usa outra cópia do projeto, e não um worktree"),
]

# A etapa: no ambiente à parte, a marca vem depois do push, o recado antes dela, e a retomada lê o mapa local.
APARTE_ETAPA = [
    ("a marca vem depois do git push",
     "a marca e a `## Execução` vêm depois do `git push`, com `npx @bsdesenv/prumo ambiente salvar` e `enviar`"),
    ("a marca só é adiada numa frente, com dois devs ou mais",
     "Numa frente com o plano no ambiente à parte (`devs` 2 ou mais), o commit é só do código"),
    ("a nota menor, à parte, entra no fim da etapa",
     "na `### Frente <n>` da `## Execução` do plano; à parte, no fim da etapa)"),
    ("o recado vai antes da marca",
     "no ambiente à parte, o `comunicar` a envia sozinho: todo recado vai antes da marca"),
]

readme = ler(README)
doc = ler(DOC)
conferir_frases("README", readme, README_FRASES)
conferir("README: sem o par antigo ignorar e versionar", ANTIGO not in readme.lower())
conferir_frases("DOCUMENTACAO", doc, DOC_FRASES)
conferir("DOCUMENTACAO: sem o par antigo ignorar e versionar", ANTIGO not in doc.lower())
conferir_frases("README", readme, README_F2)
conferir("README: não diz mais que são três atalhos", "São três atalhos" not in readme)
conferir("README: o comando prumo ambiente fica na documentação, e no README só pelo ./prumo",
         "prumo ambiente" not in readme.replace("./prumo ambiente", ""))
# 311226-2 AC-3808: os comandos do README saem pelo ./prumo, nas três seções da ajuda.
conferir_frases("README", readme, [
    ("a seção Frentes da ajuda", "**Frentes:"),
    ("a seção Equipe da ajuda", "**Equipe:"),
    ("a seção Projeto da ajuda", "**Projeto**"),
    ("o assumir pelo ./prumo", "./prumo frentes assumir"),
    ("a ajuda inteira é o ./prumo --help", "`./prumo --help`"),
])
conferir("README: sem flag técnica nem a chave git.resumo", "--ambiente" not in readme and "git.resumo" not in readme)
conferir_frases("DOCUMENTACAO", doc, DOC_F2)
conferir("DOCUMENTACAO: não diz mais que os atalhos são três", "Os atalhos da tela são três" not in doc)
conferir_frases("SKILL", ler(SKILL), COMMIT_FRASES)
for etapa in ETAPAS:
    conferir_frases(etapa, ler(etapa), COMMIT_FRASES)
for rel, nome, trecho in NOTA_FRASES:
    conferir(f"{rel}: {nome} vai à frente, com dois devs", trecho in ler(rel))
conferir_frases("SKILL", ler(SKILL), APARTE_FRASES)
RETOMA = "Numa frente à parte, a tarefa do `.git/prumo/mapa` com sha no HEAD está feita, mesmo sem a marca: não refazer."
for etapa in ETAPAS:
    item_2 = next((l for l in open(os.path.join(RAIZ, etapa), encoding="utf-8").read().split("\n") if l.startswith("2. **Começar")), "")
    conferir(f"{etapa}: o item 2 diz como retomar numa frente à parte", RETOMA in item_2)
conferir("juiz.md: a nota menor, à parte, entra no fim da etapa",
         "`## Execução` do plano (à parte, no fim da etapa)" in ler(JUIZ))
conferir("ambiente-ia.md: a nota menor, à parte, entra no fim da etapa",
         "`## Execução` do plano (à parte, no fim da etapa)" in ler(GUIA))
conferir("DOCUMENTACAO: à parte, o recado antes da marca e a retomada pelo mapa",
         "Todo recado vai antes da marca e, retomando, a tarefa do `.git/prumo/mapa` com sha no HEAD está feita" in " ".join(doc.split()))
for etapa in ETAPAS:
    conferir_frases(etapa, ler(etapa), APARTE_ETAPA)

# A documentação do instalador e do ambiente: as frases sem stack, os blocos de tela e as chaves novas.
FRASES_SEM_STACK = [
    "O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.",
    "No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede.",
    "Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez.",
    "Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar.",
]
CRU = open(os.path.join(RAIZ, DOC), encoding="utf-8").read()
LINHAS = CRU.split("\n")
for frase in FRASES_SEM_STACK:
    conferir(f"DOCUMENTACAO: a frase '{frase[:36]}' numa linha só", any(frase in linha for linha in LINHAS))
conferir("DOCUMENTACAO: nenhuma linha cita a stack (Laravel, Quasar, artisan, laravel-boost)",
         not any(p in linha for linha in LINHAS for p in ("Laravel", "Quasar", "artisan", "laravel-boost")))


def blocos_tela(texto):
    blocos, atual = [], None
    for linha in texto.split("\n"):
        if atual is None and linha.strip() == "```tela":
            atual = []
        elif atual is not None and linha.strip() == "```":
            blocos.append(atual)
            atual = None
        elif atual is not None:
            atual.append(linha)
    return blocos


BLOCOS = blocos_tela(CRU)


def lista_inteira_em_duas_linhas(bloco):
    return any(
        linha.strip() == "A lista inteira, sem escrever nada:" and i + 1 < len(bloco)
        and bloco[i + 1].startswith("    npx ") and bloco[i + 1].rstrip().endswith("instalar --simular")
        for i, linha in enumerate(bloco))


conferir("DOCUMENTACAO: o fim está num bloco tela, com as três partes", any(
    "Falta você" in "\n".join(b) and "Abra o Claude Code nesta pasta e cole:" in "\n".join(b) for b in BLOCOS))
conferir("DOCUMENTACAO: a lista inteira do fim tem o rótulo e o comando recuado, em duas linhas",
         any(lista_inteira_em_duas_linhas(b) for b in BLOCOS))
conferir("DOCUMENTACAO: o ambiente enviar sem servidor está num bloco tela", any(
    "ainda não tem servidor" in "\n".join(b) and "Usar o ambiente da equipe" in "\n".join(b) for b in BLOCOS))
conferir("DOCUMENTACAO: os blocos tela não trazem caminho desta máquina", not any(
    "/var/www" in linha or "/tmp/" in linha or "/home/" in linha for b in BLOCOS for linha in b))
conferir_frases("DOCUMENTACAO", doc, [
    ("a chave lacunas_aposentadas", "`lacunas_aposentadas`"),
    ("a categoria servidor, ao lado de atualização", "`atualização`, `servidor`"),
    ("o rótulo servidor do atualizar, ao lado do ajuste", "o rótulo `servidor` fica ao lado do `ajuste`"),
    ("o Recomendado em três telas", "pronto em três telas"),
    ("o fim em três blocos", "O fim tem três blocos"),
    ("o --sem-perguntas sem padrão", "`--sem-perguntas` não assume padrão"),
    ("a ajuda em português", "sai em português, com os exemplos primeiro"),
])
conferir_frases("DOCUMENTACAO", doc, [
    ("o salvar --apagar na tabela", "`prumo ambiente salvar --apagar <arquivo ou pasta>...`"),
    ("o salvar --da-pasta na tabela", "`prumo ambiente salvar --da-pasta <arquivo ou pasta>...`"),
    ("o enviar abre com o que sai do servidor", "`Sai do servidor: N arquivos`"),
    ("o receber diz o que o outro apagou", "`Quem enviou apagou: N arquivos`"),
    ("o estado lista o que falta na pasta", "Lista o que falta na pasta"),
    ("os dois ganchos na lista dos hooks do git", "pre-push, post-checkout, post-merge e spec-acompanha"),
    ("os dois ganchos na tabela de quando rodam", "com a trava do git ligada, `post-checkout` e `post-merge`"),
    ("o arquivo que some da pasta volta", "**O arquivo que some da pasta volta.**"),
    ("apagar é um pedido, com a recusa dita", "recusa o que não está no ambiente, o que tem mudança por salvar, o que tem junção por terminar"),
    ("salvar antes de trocar de branch", "rode `prumo ambiente salvar` antes de trocar de branch"),
    ("uma pasta só", "**O ambiente obedece a uma pasta só.**"),
    ("a worktree recusa e diz a pasta", "O `salvar`, o `receber`, o `enviar` e o `iniciar` nele recusam e dizem qual é a pasta do ambiente"),
    ("o git clean -x volta com o receber", "O que foi salvo volta com o `receber` ou o `salvar`"),
    ("o git stash pop recusa o que existe", "o `git stash pop` recusa os que existem"),
    ("o instalar e o atualizar devolvem", "**O instalar e o atualizar devolvem antes de escrever.**"),
    ("o gancho do branch antigo", "quem devolve os arquivos é o `receber` ou o `salvar`"),
])
conferir_frases("SKILL", ler(SKILL), [
    ("apagar é salvar --apagar, e não rm", "Apagar é `npx @bsdesenv/prumo ambiente salvar --apagar <arquivo>`, e não `rm`"),
    ("o da-pasta só com a pessoa", "só entra com `npx @bsdesenv/prumo ambiente salvar --da-pasta <arquivo>`, e quem decide é a pessoa"),
])

# 281226-3 AC-3607: quem lê sabe onde a chave para, o que fazer com um falso achado e com a chave que já subiu.
def trecho_entre(texto, inicio, fim):
    """O trecho do início até o fim, com o fim; vazio se um dos dois não existe (a falha aparece nas frases)."""
    i = texto.find(inicio)
    j = texto.find(fim, i) if i >= 0 else -1
    return texto[i:j + len(fim)] if j >= 0 else ""


def secao(rel, titulo):
    """A seção do título até o próximo título, com os espaços juntos; vazio se o título não existe."""
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        linhas = f.read().split("\n")
    for i, linha in enumerate(linhas):
        if linha.strip() == titulo:
            corpo = []
            for l in linhas[i + 1:]:
                if l.startswith("#"):
                    break
                corpo.append(l)
            return " ".join(" ".join(corpo).split())
    return ""


CHAVE_README = trecho_entre(readme, "<summary>E se eu escrever uma senha ou uma chave", "</details>")
CHAVE_DOC = secao(DOC, "#### Onde a chave para, e onde não")
conferir_frases("README, a pergunta da chave", CHAVE_README, [
    ("o commit para com o ambiente junto", "Com o ambiente de IA junto do projeto, ele para no commit"),
    ("o envio para com o ambiente à parte", "Com o ambiente num repositório à parte, ele para no envio"),
    ("a tela diz o que pôr no lugar", "o nome de uma variável, em vez da chave"),
    ("os arquivos só da pessoa param pelo nome", "param no commit pelo nome do arquivo"),
    ("o falso achado tem o SEGREDO_OK", 'rode de novo com `SEGREDO_OK="<motivo>"` na frente do `git commit`'),
    ("a chave que já subiu se troca no serviço", "Troque-a no serviço que a criou"),
    ("o limite do commit sem a trava", "O commit sem a trava: o computador em que ninguém a ligou"),
    ("o limite dos arquivos fora da raiz", "fora da raiz, e o `opencode.jsonc`"),
    ("o limite do --no-verify", "com `--no-verify`"),
    ("o limite do cherry-pick, revert, rebase e merge", "O cherry-pick, o revert, o rebase e o merge sem conflito: neles o git não chama a trava"),
    ("o limite do UTF-16", "O arquivo binário ou em UTF-16, no commit"),
    ("o limite da chave dentro de outro valor", "a escondida mais fundo dentro de outro valor"),
    ("o limite do código do projeto", "O código do projeto: ele só olha os arquivos do ambiente de IA"),
    ("o limite da chave sem formato conhecido", "A chave sem formato conhecido nem nome que a denuncie"),
    ("o link para a âncora da seção", "](docs/DOCUMENTACAO.md#onde-a-chave-para-e-onde-não)"),
])
conferir_frases("DOCUMENTACAO, a subseção da chave", CHAVE_DOC, [
    ("onde a chave para no commit, junto do projeto", "junto do projeto, no `git commit`, pelo `pre-commit`"),
    ("onde a chave para no envio, à parte", "num repositório à parte, no `prumo ambiente enviar`"),
    ("onde a chave para só nesta máquina", "só nesta máquina, nada sai"),
    ("o falso achado com o SEGREDO_OK", 'SEGREDO_OK="<motivo>" git commit ...'),
    ("o falso achado fica em prumo/escapes", "fica em `prumo/escapes`"),
    ("o falso achado é decisão da pessoa", "o assistente não o usa por conta própria"),
    ("a chave que já subiu se troca no serviço", "trocar no serviço que a criou"),
    ("a chave que já subiu não se tira do arquivo", "Tirar do arquivo não a tira da história"),
    ("os três nomes de cada pessoa", "`settings.local.json`, `.credentials.json` e `auth.json`"),
    ("os três nomes sem escape", "Sem escape: nem o `SEGREDO_OK`"),
    ("os três nomes saem com git rm --cached -f", "`git rm --cached -f <arquivo>`"),
    ("a documentação nomeia cada limite da procura de chave: o fora da raiz", "`.claude/settings.json` fora da raiz, nem o `opencode.jsonc`"),
    ("a documentação nomeia cada limite da procura de chave: o --no-verify", "e o `--no-verify`"),
    ("a documentação nomeia cada limite da procura de chave: o python3", "Sem `python3`, a trava avisa que não procurou a chave"),
    ("a documentação nomeia cada limite da procura de chave: o cherry-pick, revert, rebase e merge", "no cherry-pick, no revert, no rebase e no merge sem conflito"),
    ("a documentação nomeia cada limite da procura de chave: o conflito que cobra o outro lado", "cobra também as linhas que chegam do outro lado"),
    ("a documentação nomeia cada limite da procura de chave: o UTF-16", "Arquivo binário ou em UTF-16 não é lido no commit"),
    ("a documentação nomeia cada limite da procura de chave: a chave dentro de outro valor", "dois níveis para dentro de outro valor"),
    ("a documentação nomeia cada limite da procura de chave: o serviço sem formato conhecido", "A chave de um serviço sem formato conhecido só é achada pelo nome que termina em"),
    ("a documentação nomeia cada limite da procura de chave: a referência depois de um nome de senha", "Depois de `password`, `passwd`, `senha` ou `pwd`, as referências"),
])
conferir_frases("COMO-REPLICAR, a variável", ler("COMO-REPLICAR.md"), [
    ("a chave vai numa variável", "A chave vai numa variável, e o arquivo aponta para ela."),
    ("o .mcp.json aponta com a variável", "`${NOME}` no `.mcp.json`"),
    ("o opencode.json aponta com a variável", "`{env:NOME}` no `opencode.json`"),
    ("a trava recusa a chave escrita", "A trava de commit e o envio do ambiente recusam a chave escrita."),
])

print(f"doc-ambiente: {TOTAL - len(FALHAS)} passaram, {len(FALHAS)} falharam")
sys.exit(1 if FALHAS else 0)
