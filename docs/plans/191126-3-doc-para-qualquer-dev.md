# Plano 3: doc para qualquer dev

> 19/11/2026 · kit `prumo` · status: pendente em 04/12/2026, a entrega 5 está adiada e a 7 em parte (seção 9): a prova de seguir só o README passou no OpenCode e falta a do Claude Code; o kit abriu ao público em 01/12/2026 ([011226-abertura-publica](011226-abertura-publica.md))
> Plano 3 de 5 do [programa](191126-programa-kit-compartilhavel.md). Pronto quando: um dev que nunca
> viu o kit, numa máquina limpa, clona o kit e, só com o pedido, instala num projeto Laravel + Quasar
> e atualiza um projeto, seguindo só o README; e cada assunto tem um dono na doc. Sem versão própria: não
> muda peça instalada, e os commits entram na versão do plano 4. Fechado este plano, o kit pode ser
> compartilhado.

## 1. Onde está hoje

- **O README não leva ninguém do zero ao fim.** "Como usar, em três passos" começa copiando a skill
  gatilho, como se o kit já estivesse na máquina; não diz requisitos; cita o container
  (`README.md:48`); e atualizar é uma frase.
- **O mesmo assunto em vários lugares.** Requisitos e "outra máquina" no LEIA-ME e na DOCUMENTACAO
  (seções 5.1 e 17); a tabela de travas no LEIA-ME, na DOCUMENTACAO (seção 10) e no template do
  `AMBIENTE-IA.md`; a escolha entre instalar e atualizar no README, no LEIA-ME, na DOCUMENTACAO e na
  skill gatilho. Duplicata deriva, e a regra é do próprio kit.
- **O LEIA-ME mistura uso com o que só importa a quem mantém o kit.**
- **Faltam assuntos:** sistema operacional; GPT, Gemini e outras ferramentas; o que esperar em outro
  stack; spec e branch; vários devs.
- **A regra do kit promete qualquer stack** (`README.md:107` e `LEIA-ME.md:145`), e o LEIA-ME abre
  dizendo "portável entre projetos Laravel" (`LEIA-ME.md:3`).

## 2. Decisões

1. **Um dono por assunto:**

   | Assunto | Dono |
   |---|---|
   | Primeiro contato, requisitos, preparar a máquina, instalar, atualizar, entrar num projeto que já usa o kit, agentes e modelos, stack | README |
   | Conceitos, fluxo de trabalho, travas, verificadores, custo, problemas comuns, GPT e Gemini, spec e branch, vários devs | DOCUMENTACAO |
   | Por dentro do kit: template contra instância, mudar o kit sem regredir, harnesses, avaliação e trava de genérico | LEIA-ME, para quem mantém o kit |
   | Procedimento que o agente executa | `COMO-REPLICAR` e `ATUALIZAR`, que apontam para a DOCUMENTACAO em vez de explicar conceito |
   | O que um projeto tem instalado | `spec/_IAdoc/AMBIENTE-IA.md`, gerado na instalação |

   Os outros arquivos apontam para o dono. O nome do arquivo de instrução aparece explicado num lugar
   só, para a troca do plano 4 ser pequena.
2. **O README, nesta ordem, curto o bastante para fazer o caminho inteiro sem abrir outro arquivo:**
   1. o que é, em três linhas;
   2. requisitos: Linux ou WSL2 (macOS não testado; Windows fora do WSL não suportado), git, bash,
      `python3`, Claude Code ou OpenCode 1.x, e node só para o OpenCode e para o versionamento pelo
      commit;
   3. clonar o kit na raiz da pasta dos projetos: o único passo de máquina (plano 2, decisão 3);
   4. instalar: em qualquer projeto, no Claude Code ou no OpenCode, pedir "Instale o ambiente de IA a
      partir do projeto prumo"; o que o agente vai perguntar e pedir para aprovar; o que fica no
      projeto; como conferir que deu certo;
   5. atualizar: a mesma frase, que traz o kit em dia antes; o aviso de versão nova na sessão;
   6. entrar num projeto que já usa o kit, inclusive sem ter a spec: se a spec não vai ao git, pedir
      ao colega a pasta `spec/` antes de abrir o agente, porque instalar do zero cria uma segunda
      spec, diferente da dele (o plano 5 troca isso pelo pacote de partida e pelo diagnóstico da
      porta);
   7. spec no git: opcional; altamente recomendado com mais de um dev; recomendado sozinho para quem
      usa branches; hoje se escolhe dizendo ao agente, na instalação;
   8. agentes e modelos: Claude Code; opencode, com GPT, Gemini e outros; Gemini CLI e Codex não
      suportados, com o que funciona neles;
   9. stack: feito para Laravel + Quasar, sem prometer outro (decisão de 19/11, abaixo);
   10. onde aprofundar.

   Em 19/11, depois deste plano, o README ganhou duas peças que a lista mantém, a pedido do
   usuário: o resumo de como o kit economiza (o grafo e a escada de subagentes, com link para as
   seções 8, 9 e 13 da DOCUMENTACAO) e a linha em itálico do container de desenvolvimento, que fica como ambiente
   pronto e opcional, sem dizer que ele instala o kit (o plano 2 tira o kit do container). Os números de medição e a regra de quem mantém o kit saíram do README e não voltam. A
   DOCUMENTACAO passou a ser a doc técnica: ganhou as portas, as camadas e o caminho de uma tarefa
   (seção 4), o formato do grafo (8), a escada (9), o mapa de hooks por momento (10) e o mecanismo
   da atualização (16).

   Com o plano 2, a skill gatilho sai da doc de uso: o passo 1 do README; na DOCUMENTACAO, as seções
   4, 5.1, 5.3, 17, 19 e 20; e o LEIA-ME, em "Como usar" e "Levar para outra máquina". Onde ela
   aparecia, entram o clone na raiz da pasta dos projetos e a frase.
3. **Seções novas na DOCUMENTACAO:**
   - **requisitos (5.1), completos e verdadeiros**, no lugar do quadro atual e da seção 17;
   - **GPT, Gemini e outras ferramentas:** o que funciona em cada runtime (no OpenCode faltam os
     avisos, o rodapé, os medidores e a memória); o OpenCode fica na 1.x; no Gemini CLI, o `AGENTS.md`
     só entra listado em `context.fileName`, e a página oficial avisa que, para contas gratuitas e
     Google One, ele foi substituído pelo Antigravity CLI em 18/06/2026, que o kit não conferiu;
   - **outro stack: sem seção.** Em 19/11 o usuário decidiu que a doc não diz que o kit funciona em
     outro stack: quem tentar, tenta por conta própria. O README diz que o kit é feito para Laravel +
     Quasar; a seção 1 da DOCUMENTACAO e a regra do LEIA-ME dizem também "em outros stacks pode não
     haver suporte", e não "não há": pode ser que instale. A regra já deixou de citar framework;
   - **spec e branch:** com a spec fora do git existe uma cópia só, no disco, que não muda quando se
     troca de branch; com a spec no git, cada branch carrega a sua versão, e trocar de branch troca o
     código e a spec juntos. Com um exemplo de dois branches;
   - **vários devs:** a recomendação e o porquê; o como fica com o plano 5;
   - **instrução que vale para a máquina inteira:** vai no arquivo de instrução do usuário, não no
     projeto.
4. **LEIA-ME para quem mantém o kit.** Sai o que é de uso; entra como ligar a trava do kit e preencher
   a lista local. A regra deixa de citar framework ("nada de outro projeto nem dado pessoal entra
   aqui"), e a calibração Laravel + Quasar aparece como fato, não como regra.
5. **Sem prometer o que não existe.** A doc descreve o que o kit faz no dia em que o plano fecha.

## 3. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | O mapa de donos aplicado: duplicata vira ponteiro | Cada assunto da decisão 1 tem texto num lugar só; os outros apontam |
| 2 | README novo (decisão 2) | A prova da entrega 7 |
| 3 | DOCUMENTACAO: as seções da decisão 3 | Leitura; todo comando citado roda |
| 4 | LEIA-ME de quem mantém, com a regra nova | `verificar-generico.sh` verde |
| 5 | Roteiros apontando para a DOCUMENTACAO em vez de explicar | Leitura |
| 6 | Links | Script que confere todo link relativo do README, da DOCUMENTACAO, do LEIA-ME e dos roteiros: nenhum quebrado |
| 7 | Prova do dev novo | Numa máquina limpa (`HOME` novo, nada do kit), seguindo só o README: clonar o kit e pedir a instalação numa cópia descartável de um projeto Laravel + Quasar sem spec e atualizar um projeto instalado na v1.4.0. Cada ponto em que travar vira correção da doc antes de fechar, e fica anotado neste plano |

### Como cada mudança chega ao projeto

Nenhuma muda o projeto: o plano mexe só na doc do kit. O README passa a descrever as três portas do
programa (instalar num projeto sem spec, atualizar e entrar num projeto que já usa o kit), cada uma
com o seu caminho, e a prova da entrega 7 passa pela instalação num projeto sem spec e pela
atualização.

## 4. Ordem

A entrega 1 primeiro, porque decide onde cada texto mora. Depois 2, 3, 4 e 5; os links (6); e a prova
(7), por último.

## 5. Fora do escopo

- O `AGENTS.md` como arquivo de instrução: é o plano 4, que muda o nome no lugar de dono.
- O como do trabalho em time: é o plano 5.
- Doc em outro idioma.

## 6. Riscos

- **A doc voltar a crescer.** O mapa de donos e o README curto seguram; texto novo entra no dono.
- **A doc à frente do mecanismo.** A decisão 5: descrever só o que existe.
- **Fato de terceiro envelhecer** (Gemini CLI, Antigravity CLI, versões do OpenCode). Vai com data e
  fonte.

## 7. Rollback

`git revert` dos commits.

## 8. Remoção definitiva

Não cria código morto: as duplicatas saem no lugar.

## 9. Execução

| # | Situação | Nota |
|---|---|---|
| 1 | Feita | Requisitos e outra máquina num lugar só, a 5.1 da DOCUMENTACAO, que absorveu a antiga seção 17; o README traz o resumo para quem chega, como pede a doc em duas camadas. A tabela de travas e a de template contra instância saíram do LEIA-ME: a de travas já estava completa na seção 10, e a de template, mais completa no LEIA-ME, foi para a seção 15. Desvio da decisão 1, de propósito: template contra instância fica na DOCUMENTACAO, que é a doc técnica completa, e o LEIA-ME aponta. A duplicata já tinha derivado: a seção 10 dizia que o `aviso-lote` dispara a cada cinco respostas, e o código usa três |
| 2 | Feita | Requisitos, instalar (o que o agente pede, o que fica, como conferir), atualizar, entrar num projeto que já usa o kit, spec no git, agentes e modelos e stack. A linha que manda o agente ao roteador ficou, em itálico, logo depois da frase: é ela que faz a frase funcionar |
| 3 | Feita | A seção 17 virou "Outros agentes, branches e time": GPT, Gemini e Codex com as fontes de 19/11, spec e branch com exemplo, vários devs e a instrução da máquina inteira. A 5.1 ganhou os requisitos completos, com sistema operacional, OpenCode 1.x e node |
| 4 | Feita | O LEIA-ME passou a ser para quem mantém: a regra sem framework, a trava de genérico, os testes, a avaliação e o lançamento de uma versão |
| 5 | Adiada | Os roteiros são instrução do agente: mexer neles passa pela avaliação paga (decisão 9 do programa). Vai junto do plano 4, que muda a instrução e já tem rodada de avaliação |
| 6 | Feita | `verificar-links.py`, com harness que monta os casos em tempo de execução; entra no `testar.sh` e no CI pelo nome. Mutações pegas: âncora trocada no README e a conferência de seção desligada |
| 7 | Em parte | É a mesma rodada da prova 9 do plano 2, e a nota está lá. No OpenCode passou seguindo só o README; o Claude Code vai na rodada paga |
