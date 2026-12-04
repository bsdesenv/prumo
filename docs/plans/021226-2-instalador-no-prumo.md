# O instalador no prumo: o fio como trilho, uma pergunta de entrada e o fim que mostra o que é seu

Status: concluído em 03/12/2026, na v1.3.0 (commit 5cb06c5; CHANGELOG.md, v1.3.0). O dono aprovou a proposta tela a tela, depois de
conferida no código pergunta a pergunta e por um juiz independente.

## O que a execução de ponta a ponta mostrou

Num projeto Node de teste, com Enter em cada pergunta, a versão 1.2.0:

- abre o `instalar` com um painel de 17 linhas, e a primeira pergunta nasce no meio da tela;
- não reconhece o Claude Code instalado na máquina: a pergunta de agentes começa vazia;
- deixa as três perguntas de git em "decidir depois", e o caminho mais curto gera 3 pendências;
- avisa a árvore suja depois das 8 perguntas, e lista o plano arquivo por arquivo (mais de 60 linhas);
- dá a cada cópia a sua barra de progresso;
- fecha com 22 pendências na tela, 19 delas tarefas do agente, e o próximo passo vem por último;
- pergunta pela trava com um texto que promete barrar segredos como o `.env`, que o hook só barra se o
  projeto listar no `kit.json`, e não conta que ela liga o `commit-msg` da spec;
- mostra "ação(ões)", "arquivo(s)", "release nao" e "principal=opus" no lugar de português.

## Decisões do dono

1. Escolher "Recomendado" vale como consentimento do git, porque a tela mostra cada mudança antes do
   Enter. Valores: configuração da IA só nesta máquina, `spec/` no git, `docs/` fora, trava ligada.
2. O painel de abertura sai. O fio de prumo vira o trilho de toda a instalação e termina no "o"
   amarelo. O crédito vai para o `--help`.
3. Modelos: os três papéis ficam (sessão, pleno e leve), sem predefinições que juntem dois papéis num
   modelo, porque o escalonamento depende dos três degraus. No Claude, o recomendado é opus, sonnet e
   haiku; no OpenCode, a escolha sai da lista que a máquina reconhece.
4. Flag nova `--recomendado`: o caminho do Enter, sem perguntas, com os valores impressos por extenso.

## Decisões delegadas, pela recomendação

- **Agentes antes da entrada.** O recomendado depende dos agentes (custo e rodapé só com o Claude, os
  modelos de cada um), então a pergunta de agentes vem primeiro, já marcada pelo que a máquina tem.
- **Terminal para gente, pipe para o agente.** O trilho, a entrada, os formulários e o fechamento curto
  valem quando há terminal. Em pipe e no `--simular`, a saída segue completa, como hoje: é dali que o
  roteiro do agente lê as pendências e a frase.
- **Detecção pelo PATH só no terminal.** No modo linha, o padrão da pergunta de agentes continua o de
  hoje, pela pasta do projeto: o script e o CI não mudam de resposta por causa da máquina.
- **OpenCode em listas.** Os modelos do OpenCode seguem nas listas com filtro: trocar com ←→ entre
  dezenas de modelos não serve. A ajuda explica a escada dele (leve, sessão, pleno).
- **A frase pela porta.** Pelo npm, a frase de passagem leva `npx @bsdesenv/prumo@X caminho`, que acha o
  kit mesmo depois de o npm limpar o cache; pelo clone, segue com o caminho. O `COMO-REPLICAR.md` ganha
  a rota do `caminho`.

## Critérios de aceite

- **AC-501.** No terminal, o `instalar` abre com uma linha (`•  prumo X · operação`), confere o projeto
  antes de perguntar e fecha no "o" amarelo, com a frase como última linha.
- **AC-502.** Numa instalação nova no terminal, depois dos agentes vem "Como você quer instalar?", com o
  que o recomendado faz linha por linha, respeitando as condições de cada pergunta.
- **AC-503.** Personalizar mostra o git numa tela (configuração, `spec/`, `docs/`, trava) e os modelos do
  Claude numa tela (sessão, pleno, leve), com o efeito de cada valor e o aviso de dois papéis iguais.
- **AC-504.** A pergunta da trava diz o que ela barra de verdade, no terminal e no modo linha.
- **AC-505.** O fechamento no terminal conta as tarefas do agente por tipo e lista só o que é do usuário,
  com o comando pronto. Em pipe, a lista inteira continua.
- **AC-506.** O erro conhecido mostra o caso do catálogo no próprio erro; comando errado sugere o certo.
- **AC-507.** `--recomendado` instala sem perguntas e imprime os valores; o modo linha, as flags e as
  saídas 0, 1, 2 e 130 não mudam.
- **AC-508.** Os testes ficam verdes; a documentação (16B), o README, o `COMO-REPLICAR.md`, o terminal e
  a imagem do site e o CHANGELOG acompanham.

## Execução

- **T-501 · `ui.py`: o trilho.** Abertura, passo, linha do trilho, o peso, o bloco de erro, plural e
  caminho abreviado; o painel sai. [concluída]
- **T-502 · `terminal.py`.** Marcadores do trilho, rodapés curtos, a tecla `?`, a prévia abaixo das
  opções e o formulário com ←→. [concluída]
- **T-503 · `respostas.py` e `perguntas.py`.** O texto da trava, os valores recomendados, a detecção pelo
  PATH no terminal, a entrada e os formulários; o modo linha intacto. [concluída]
- **T-504 · `instalar.py`.** Verificação, resumo, plano agrupado com "Ver os arquivos", fases, fechamento,
  frase pela porta, erro com o catálogo, cancelar e `--recomendado`. [concluída]
- **T-505 · `bin/prumo.mjs`, `atualizar.py` e `remover.py`.** "Você quis dizer", a ajuda nova, a versão do
  Node para a verificação e a abertura no trilho. [concluída]
- **T-506 · Testes, documentação e site.** [concluída]
- **T-507 · `atualizar` e `remover` no fio inteiro.** O que a proposta prometia e o plano tinha encolhido
  para a abertura: o projeto conferido, o diagnóstico por estado e o plano do que sai e do que fica, as
  perguntas de reabrir escolhas como seletor (eram `[S/n]` digitado), o fim no peso com o veredito, o
  backup e a frase pela porta, e o `instalar` embutido no mesmo fio. "trava True" vira "trava sim".
  Em pipe, nada muda. [concluída]

## Decidido na execução

- **Pergunta solta segue seletor simples.** O formulário só junta perguntas que se decidem juntas (duas
  ou mais do git, dois ou mais papéis do Claude); a entrada só aparece com os extras e mais alguma coisa.
  Numa reexecução que só pergunta a trava, um formulário de uma linha atrapalharia.
- **O seletor segue descartando o que foi digitado antes da tela abrir** (`TCSAFLUSH`). É proteção: um
  Enter a mais não confirma "Instalar agora?" sem o resumo ter sido visto. Os testes de terminal mandam
  as teclas tela a tela.
- **A ação das peças do kit traz a contagem por peça** (`contagens`): algumas peças são pastas, e o
  resumo e o "Ver os arquivos" contam arquivos, não peças.
- **O passo 2 do site e do README manda colar a frase do fim do instalador**, a mesma que ele imprime,
  no lugar da frase da instalação por agente.
- **A dica de erro já saía no formato certo** (`npx` pelo pacote, `python3` pelo clone); o achado da
  proposta que dizia o contrário vinha de testar pelo clone e saiu antes da execução.

## Provas

- Novas: o trilho, o bloco de erro, o plural e o caminho (`ui.test.py`); o formulário, a tecla `?` e a
  prévia (`terminal.test.py`); a entrada com o recomendado e a tela do git (`instalar-perguntas.test.py`);
  `--recomendado` e a detecção pelo PATH só no terminal (`instalar-cli.test.py`); a sugestão de comando,
  provada por mutação (`bin/prumo.test.mjs`).
- O instalador rodado como pacote npm (cópia sem `.git`) mostra a versão limpa, a dica `npx` e a frase
  com `caminho`; o terminal e a imagem do site são essa saída real.
