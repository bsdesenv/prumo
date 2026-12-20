STATUS: concluído

Base de trabalho: <scratch>/auditoria-instalador/
Saídas brutas e limpas (sem ANSI, com CR trocado por quebra de linha) em cada pasta: A1/sessao-bruta.log e A1/sessao-limpa.txt; A2 idem (Personalizar, ambiente padrão); A3 idem (Personalizar, aparte); A4 idem (Personalizar, junto); B1/saida-bruta.txt e B1/saida-limpa.txt (--recomendado); B2 idem (--ambiente aparte --runtimes claude --sem-perguntas); B3 idem (--ambiente maquina --runtimes claude,opencode --sem-perguntas); C/ambiente-estado.txt, C/ambiente-enviar.txt, C/help-geral.txt, C/help-instalar.txt (e as -limpa.txt). Driver pty: drv.py na mesma pasta.

## Número de linhas
- A1 Recomendado: bruta 139, limpa 316 (a limpa inclui os quadros de progresso)
- A2 Personalizar, ambiente padrão: bruta 192, limpa 420
- A3 Personalizar, aparte: bruta 220, limpa 469
- A4 Personalizar, junto: bruta 204, limpa 428
- B1: 166 · B2: 137 · B3: 171
- C: estado 9 · enviar 2 · --help 26 · instalar --help 72

## Cenário A (pty, respostas = recomendado ou primeiro item)
Perguntas, na ordem:
- A1 (Recomendado, 6 telas): "Quais assistentes de IA você usa neste projeto?" (A1:13; ajuda "Pode ser um ou os dois.") · "Como você quer instalar?" (A1:33; "Recomendado   pronto num Enter" / "Personalizar  escolher extras, modelos e git") · "Qual modelo você usa no OpenCode?" (A1:65) · "Modelo para tarefas simples no OpenCode?" (A1:103) · "Modelo para tarefas difíceis no OpenCode?" (A1:139) · "Instalar agora?" (A1:199; "Instalar / Ver os arquivos / Voltar e corrigir / Cancelar").
- A2/A3/A4 (Personalizar): Agentes · Como você quer instalar? · "Quais extras ligar?" (custo, rodapé, commits) · "Modelos do Claude Code" (sessão opus, pleno sonnet, leve haiku) · três telas de modelo do OpenCode · "Onde fica o ambiente de IA deste projeto?" (A3:231; opções "Tudo junto com o projeto  um repositório só", "A spec junto, o resto só nesta máquina  recomendado", "Tudo só nesta máquina     nada vai ao git", "Num repositório à parte   sem remoto; enviar é saída de dado", "Personalizado  um destino por grupo", "decidir depois") · "Ligar as travas de commit neste clone?" (A4:289; "decidir depois / sim / não"; texto: "Antes de cada commit, barram o material de IA (.claude/, CLAUDE.md e o que você listar no kit.json)...") · "Instalar agora?".
- Explicação do ambiente, sob cada opção: junto = "Entra nos commits: spec, planos, config do agente e instruções. A equipe vê: tudo... Frentes com outro dev: serve." (A4:277-281); aparte = "Entra nos commits: nada. Frentes com outro dev: não servem ainda. ... Mandar a outro servidor é saída de dado: decisão da equipe." (A3, tela do aparte); padrão = "Entra nos commits: só a spec/... Para desfazer: o instalar com --ambiente junto." (A4:247-253).

Bloco final, A1 (literal, linhas 285-313):
◇  Instalado em 0,8 s  243 arquivos, nada sobrescrito
│  O agente termina lendo o seu projeto:
│    escreve a spec/ e o CLAUDE.md      5 documentos
│    preenche o que só o projeto sabe   18 arquivos
│    decide os módulos do projeto       5 módulos
│    anota a memória e os preços        3 itens
│    cuida do resto do roteiro          4 tarefas
│  Falta você
│  ! commitar o .gitignore, que ganhou as linhas do kit
│    git add .gitignore && git commit -m "chore: ignora material de IA"
o  Abra o Claude Code ou o OpenCode nesta pasta e cole:
   Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@1.6.2 caminho
Pendências: para o agente, 5 blocos somando 35 itens; para o dev, 1 (o commit do .gitignore).
A3 (aparte) e A4 (junto) terminam com o mesmo bloco, sem "Falta você" (A3:446-end; A4:405-end). Para o dev: 0 listadas. Para o agente: os mesmos 35 itens. O OpenCode "decidir depois" aparece no Resumo (A3, por volta da linha 339) e não reaparece no bloco final.

## Cenário B (flags)
- B1 --recomendado: bloco "Instalação concluída" (B1:63); "! 36 pendência(s) para o agente" (B1:65-66). Categorias na tela: agente 24, memória 2, modelo 3, módulo 5, git 1, opencode 1.
- B2 --ambiente aparte --sem-perguntas: "! 26 pendência(s)" (B2:~56). Categorias: agente 16, memória 2, módulo 6, modelo 1, trava 1. Trava fica pendente (B2:128-129: "Sem resposta sobre a trava. Com `--trava sim` o instalar roda `git config core.hooksPath spec/_fontes/hooks`"). Ambiente: "✓ ambiente à parte ~/.prumo/ambientes/proj-c13de050" (B2:53).
- B3 --ambiente maquina: "! 38 pendência(s)". Categorias: agente 24, memória 2, modelo 4, módulo 6, opencode 1, trava 1.
- Separação "para o agente" e "para o dev" (feita por mim, a tela não separa): para o agente = categorias "agente" e "memória" (B1 26, B2 18, B3 26). Para o dev = "git", "modelo", "módulo", "opencode", "trava" (B1 10, B2 8, B3 12). Os textos dos módulos e modelos dizem "rode com --opcional ..." ou "rode npx ...".
- Bloco final das flags (B1, literal, linhas 164-165): "Próximo passo — cole no agente:" / "  Continue a instalação do ambiente de IA. O kit: npx @bsdesenv/prumo@1.6.2 caminho". Roteiro: "roteiro: npx @bsdesenv/prumo@1.6.2 problemas" (B1:162; ids em B1:163).

## Cenário C
- `ambiente estado` (exit 0, 9 linhas, C/ambiente-estado-limpa.txt): ligação ok; remoto: sem remoto; "pela última busca: sem remoto"; "não enviado: sem remoto"; "sem salvar: 0 novo(s), 0 mudado(s) ou apagado(s)"; "termos: 0 em .../prumo/termos"; "aceitos em vigor: nenhum"; linha 8: "ALERTA: a lista de termos está vazia (...): a varredura só acha segredo. Ponha ali os termos do projeto".
- `ambiente enviar` (exit 1, 2 linhas, C/ambiente-enviar-limpa.txt:1): "recusado: o sobreposto não tem remoto; quem escolhe o remoto é o dev, com `prumo ambiente remoto <url>` num terminal".
- `--help` (exit 0, 26 linhas): lista de comandos em PT; linha 10 "ambiente o sobreposto: iniciar, clonar, estado, salvar, enviar, receber, remoto"; linhas 18-19 com exemplos "atualizar --aplicar" e "problemas editada"; linha 21 "Ajuda de um comando: npx ... instalar --help"; linha 25 "MIT · <titular> · github.com/bsdesenv/prumo".
- `instalar --help` (exit 0, 72 linhas): texto de argparse em inglês (C/help-instalar-limpa.txt:1 "usage: prumo instalar", :15 "options:", :16 "show this help message and exit"); o restante em PT.

## Menções a documentação e "rode/leia" (todas)
Não há menção a README, DOCUMENTACAO, ATUALIZAR.md, PROBLEMAS.md ou COMO-REPLICAR.md em nenhuma saída. Apontadores encontrados:
- "roteiro: npx @bsdesenv/prumo@1.6.2 problemas" com ids: B1:162-163, B2:133-134, B3:167-168.
- "Abra o Claude Code ou o OpenCode nesta pasta e cole:" A1:311-313 (e nas demais interativas).
- Pendências com "rode": B1:131-137 e B1:141-153 (opcionais, "rode com --opcional ..."), B1:159 "rode npm install em .opencode", B1:157 "na seção 0 da skill consumo".
- C/help-geral-limpa.txt:21 "Ajuda de um comando: ... instalar --help".
- A4:253 "Para desfazer: o instalar com --ambiente junto."

## Termos internos sem explicação na tela
- sobreposto: C/help-geral-limpa.txt:10; C/ambiente-enviar-limpa.txt:1 (nunca explicado).
- ponte: não encontrado (busquei em todas as saídas capturadas).
- git.resumo: não encontrado (idem).
- kit.json: A1/sessao-limpa.txt:263 ("kit.json e 30 instâncias"); A4/sessao-limpa.txt:293 (trava: "o que você listar no kit.json"); B1/saida-limpa.txt:19; C/help-instalar-limpa.txt:13.
- etapa: C/help-instalar-limpa.txt:2 e :18 (--etapa {ignorar,maquina,modelos,trava}); B1/saida-limpa.txt:132 ("--etapa modelos"). Sem explicação do que é uma etapa.
- opcional: B1/saida-limpa.txt:140 ("decida o opcional verificar-comentarios"); C/help-geral-limpa.txt:22 ("--opcional CHAVE=sim|nao").
- trava: A1/sessao-limpa.txt:53 ("travas de commit neste clone"); A4/sessao-limpa.txt:289 ("Ligar as travas de commit"); B2/saida-limpa.txt:128.
- hooksPath: A1/sessao-limpa.txt:281 ("✓ trava de commit core.hooksPath"); B1/saida-limpa.txt:62 ("config core.hooksPath spec/_fontes/hooks").
- harness: C/help-instalar-limpa.txt:3 e :23 ("HARNESS:PAPEL=ID"). Sem explicação.
- Outros: "maquina" B1/saida-limpa.txt:7 ("ignorar maquina"); "ids: modelo-pendente, opcional-pendente, precos-ausente, opencode-npm, hooks-path" B1:163 e B2:134; "termos" e "prumo/termos" C/ambiente-estado-limpa.txt:6, :8; "pela última busca", "aceitos em vigor" C/ambiente-estado-limpa.txt:3, :7; "Frentes com outro dev" A2/sessao-limpa.txt:251; "_fontes" e "_IAdoc" B1/saida-limpa.txt:23, :74; "navegador.md: ainda não existe" B1/saida-limpa.txt:61; "precos.json" B1/saida-limpa.txt:155; "MCP" B1/saida-limpa.txt:16; "juiz" B1/saida-limpa.txt:26; "release" e "docblock" B1/saida-limpa.txt:6, :141; "peças do kit" A1/sessao-limpa.txt:266; "mescla" B1/saida-limpa.txt:19; "--destino GRUPO=projeto|maquina|aparte" e "--anterior {resolvido}" C/help-instalar-limpa.txt:8, :46; "ID" como placeholder B1/saida-limpa.txt:132.
- sessão, pleno, leve, principal: explicados na tela de modelos do Claude (A2, "A tarefa sobe do leve para o pleno...") e na de OpenCode (A1:65-67).

## O que deu erro ou saiu diferente
1. Recomendado: a tela diz "Recomendado   pronto num Enter" (A1:35), mas o fluxo teve 6 respostas: Agentes (A1:13), Como (A1:33), três telas de modelo do OpenCode (A1:65, :103, :139) e Instalar agora (A1:199).
2. Interativa sem lista de pendências: o bloco final (A1:285-313 e A3/A4) não lista as pendências; só o resumo em frases (5 documentos, 18 arquivos, 5 módulos, 3 itens, 4 tarefas). As flags listam 26 a 38 pendências com IDs (B1:65, B2:56, B3:~58). A1 tem "Falta você" (A1:303); A3 e A4 não têm.
3. Contagem: Resumo "241 arquivos no projeto, 2 na memória" (A1:193) e final "243 arquivos" (A1:285). Batem (241 + 2), mas são dois números.
4. Padrão da trava diferente: interativa padrão "sim" (A4:289, "Trava de commit sim"); com --sem-perguntas a trava fica pendente (B2:128, B3).
5. Texto do próximo passo diferente: interativa "Abra o Claude Code ou o OpenCode nesta pasta e cole:" (A1:311); flags "Próximo passo — cole no agente:" (B1:164).
6. instalar --help em inglês, resto em PT (C/help-instalar-limpa.txt:1, :15, :16).
7. ambiente estado sai com código 0 e um ALERTA (C/ambiente-estado-limpa.txt:8) sobre a lista de termos vazia.
8. Pendência com placeholder cru: "instalar --etapa modelos --modelo opencode:leve=ID" (B1/saida-limpa.txt:132).
9. Erro real: nenhum. Único código != 0 é o `ambiente enviar`, esperado (sem remoto).
Nota de execução: o primeiro par de corridas pty com teclas erradas (ambiente trocado) ficou em A3-teclas-erradas e A4-teclas-erradas. Não usar. A repetição de telas em A3/sessao-limpa.txt entre as linhas 123 e 165 vem de eu mandar duas setas num só envio pelo driver. Não é o instalador.

## DESVIOS
- O Retorno padrão limita a 15 linhas. Segui o formato que o prompt pediu (por cenário, com todos os itens listados), porque o prompt é mais específico.
- Rodei o instalador por `node <prumo.mjs>` com HOME próprio, não pelo `prumo` do PATH. Nenhuma variável GIT_CONFIG_*.
- [item omitido na gravação: o safety-net barrou o texto literal do comando de remoção recursiva que estava neste item; o restante do item era: as pastas de teclas erradas foram movidas com `mv`, não apagadas]
- Não rodei `prumo caminho`, nem `ambiente iniciar/clonar/salvar/receber/remoto`, nem `atualizar`, nem `problemas`.
- Não comparei o conteúdo do pacote com o commit 86a1eac; só confirmei que o commit existe.
- Não escrevi em <raiz do kit>.

## RESTA
- O rodapé diz "MIT · <titular>" (C/help-geral-limpa.txt:25; B1/saida-limpa.txt:160), tirado do LICENSE.
- Não exercitei "Ver os arquivos" nem "Voltar e corrigir" na tela de instalar agora.
