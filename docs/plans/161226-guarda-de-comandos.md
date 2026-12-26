# A guarda de comandos: um motor que entende o comando, com regras em dado

> 16/12/2026 · kit `prumo` · parecer · status: decidido em 16/12/2026: aprovado pelo dono ("Aprovo", "Limpo e claro cada função", "Não deixe código morto"); a F1 é o plano 161226-2-guarda-f1-segredo, concluído em 20/12/2026 · devs: 1 ·
> Este parecer nasce de duas coisas:
> - O relatório de uma instalação da 1.6.2 num projeto com Docker, com seis itens. O primeiro, de prioridade alta, diz que a trava deixa ler e escrever o `.env`.
> - O pedido do dono em 16/12/2026: estudar como os frameworks tratam a trava e dar uma solução "limpa, segura, clean code, componentizada e definitiva", porque "toda vez precisamos fazer uma gambiarra".
>
> É um parecer, sem grafo: cada fase vira um plano próprio. Ele substitui o 141226-3 (o leitor único), e a F1 reaproveita o leitor daquele plano. As provas saíram na F1 e ficam no git no commit 7a118c6. Eram o protótipo, os casos e a saída da prova. Nada do kit foi alterado para medir. Elas saíram na última tarefa da F1, quando o protótipo já virou código e os casos já viraram testes; o git as guarda para a F2, que lê dali o destrutivo e as regras.

## Decisões do dono (16/12/2026)

- **A direção:** construir a guarda própria em três fases, no lugar do plano 141226-3.
- **Os nomes de segredo** ficam numa lista só, guardada num lugar só:
  - contam como segredo `.env`, `.env.*`, `*.env` (como `prod.env`) e `.envrc`;
  - os modelos ficam livres para ler: `.env.example`, `.exemplo`, `.sample`, `.dist`, `.template` e `.tpl`.
- **Limpo e claro cada função; nenhum código morto, arquivo morto ou coisa inútil deixada para trás.** Nenhuma fase cria chave de desligar nem cópia de reserva. O código velho que a guarda substitui sai inteiro na F3, que é a fase de remoção definitiva. As provas saem quando perdem o uso: as do 141226-3 saíram em 16/12/2026, e a lista de inofensivos que a prova lia veio para `provas/casos/`; as deste parecer saem no fim da F1.

Decisões da sessão, por serem de baixo risco. Ficam registradas para o dono rever:
- **A política de hoje fica como está.** `rm -rf node_modules`, `rm -rf dist` e `git branch -d` seguem barrados. O `-d` minúsculo cai hoje na regra do `-D` (`safety-net.sh:1488`). Mudar política é outra conversa.
- **A única mudança nos 393 casos de hoje é aceita.** O `grep -nE 'curl|wget' backup.sh` passa a ser liberado. Hoje ele cai como "pipe para shell", mas o padrão do grep é só texto. A mudança chega com a F2, quando a regra velha deixa de valer.
- **O `deny` nativo do Claude Code (`pecas/claude/settings.json:19-24`) fica.**
  - Ele é a camada do próprio runtime e não aceita exceção. Por isso o modelo segue barrado nas ferramentas de arquivo dos dois runtimes: no OpenCode, o juiz de hoje aplica o mesmo `deny`.
  - No Bash, o modelo fica livre pela guarda.
  - Tirar o `deny` seria trocar uma camada que funciona por outra.
  - A F3 passa a tirar as entradas de segredo do `deny` da mesma lista da guarda (o `*.env` entra aí).

## Decisões do dono (20/12/2026)

- **A stack não é do kit.** Palavras do dono: "isso, não está mais vinculado em nada a nenhuma stack. o prumo é totalmente genérico a stack. Particularidades de stacks, como mcps etc o segundo passo da instalação feita pelo agente ele deve propor."
- **A trava pode ficar sem a lista da stack até o segundo passo.** Palavras do dono: "Não vejo problema sem guarda até o segundo passo, pq antes do prumo não havia guarda pra quem instala e o prumo se dá por instalado após o segundo passo. O segundo passo só precisa ter instruções certeiras de como ele deve criar a lista de guarda daquele ambiente que se está."
- **Decisão da sessão, a partir das duas:** a lista de guarda da stack é do ambiente. O que a trava conhece de uma stack sai do kit e vai para uma lista em JSON do ambiente, que o agente cria no segundo passo. O kit fica com as regras que valem para qualquer projeto, o formato da lista e as instruções. Quem desenha a lista é a F2.

## Decisões do dono (26/12/2026)

- **A trava impede a catástrofe, e não um mundo de possibilidades.** Palavras do dono, na escrita da F2: "Catástrofes, é isso que temos que impedir. Não há como dar segurança a um mundo de possibilidades. Isso gera gambiarra, antiprofissionalismos e redesenho contínuo."
- **A régua que sai disso,** para a F2 e a F3: entra o que um assistente faria sem querer, num dia comum, e não teria volta. A forma rara vira limite escrito, sem código e sem outra rodada de juiz.

## Por que cada caso novo vira remendo

- **O tamanho.** A trava é um arquivo de shell de 1.740 linhas (947 na v1.0.0), com dois programas Python dentro e 66 regras de regex. Teve 20 commits entre 01/12 e 14/12.
- **A pergunta errada.** Ela pergunta se o programa está na lista dos que leem arquivo (`LEITORES`, `safety-net.sh:165`). Tudo o que o relatório achou (`tee -a`, `cp`, `mv`, `python3 -c`, `docker exec ... cat`) está fora da lista. Corrigir pela lista, como o relatório pede, ainda deixaria passar cerca de 310 das 410 formas.
- **Quatro assuntos num lugar só:** segredo, comando destrutivo, ruído (vendor, lock e log, que é economia de tokens) e a proteção da cópia do kit.
- **A pasta que não chega.** No OpenCode o plugin manda só o comando, sem a pasta (`safety-net.js:89`). Por isso `cat a.php` com `workdir: backend/vendor` passa.
- **Medido hoje, em 10 ambientes:**
  - passam 355 das 410 formas de ler e escrever o `.env`;
  - dos 42 comandos que zeram banco em stacks (artisan, rails, prisma, SQL), passam 32.

## O que os outros fazem

Estudei pela fonte 12 projetos:
- 6 frameworks de SDD: BMAD, Spec Kit, OpenSpec, GSD, Agent OS e Superpowers;
- 3 travas e 1 sandbox;
- as políticas de comando do Codex e do Gemini.

| Projeto | O que faz | O que vale para nós |
|---|---|---|
| BMAD | Tem hooks só para o próprio repositório. Um programa Python, só com a biblioteca padrão, é chamado por adaptadores finos de 4 plataformas. Adaptador, motor e checagens ficam separados | Um motor só, e um adaptador fino por runtime |
| Spec Kit, OpenSpec e GSD | Não têm trava. Na atualização, guardam o hash do que instalaram: trocam o arquivo intocado e preservam o editado, com aviso. O GSD guarda o original para mesclar | O item 2 do relatório |
| cc-safety-net (TypeScript, Node 22) | 74 regras de git, rm e find, nenhuma de banco ou framework. O que não entende num caminho de segredo, barra | Barrar o que não entende onde há segredo |
| nah (Rust) | Cobre `.env`, banco e frameworks, mas a base dele libera um `docker exec box cat /repo/.env`, que é o caso do relatório | A base pública de casos (MIT) vira conferência |
| dcg (Rust) | Deixa passar quando falha e não cobre a leitura do `.env` | Nada |
| Codex | Regra como dado, com exemplos que casam e que não casam, conferidos ao carregar ("pense neles como testes") | Regra como dado, com exemplo obrigatório |
| Gemini CLI | Regras em TOML com faixas de prioridade. O que não entende, pergunta | Nada |
| srt (sandbox da Anthropic, beta) | Isola qualquer comando no sistema operacional | Camada opcional, para depois |

- O Agent OS e o Superpowers não têm nada disso.
- Nenhum framework de SDD entrega trava ao projeto de quem o instala.
- Quem entrega é ferramenta especializada. O cc-safety-net e o nah dizem com todas as letras que hook não é sandbox.

## Adotar ou construir

Nenhuma trava pronta cobre ao mesmo tempo:
- banco e migration;
- `.env` dentro de contêiner;
- as regras do próprio kit (a cópia do kit e as frentes).

Adotar uma delas poria no host o Node 22 ou um binário Rust, e o remendo continuaria, só que no código dos outros. O kit já exige Python 3.8 (`conferir-maquina.sh:14`). Por isso a decisão é construir uma trava pequena, com as ideias deles.

## O desenho

```
Claude Code → safety-net.sh (fino) ─┐
                                    ├→ guarda
OpenCode    → safety-net.js (fino) ─┘    leitor → usos → checagens → veredito
                                                    ├ segredo
                                                    ├ destrutivo
                                                    ├ ruído
                                                    └ kit

os usos e o destrutivo leem duas listas:
  do kit       → o que vale para qualquer projeto
  do ambiente  → o que a stack pede; o agente cria no segundo passo
```

O guia do dono, aprovado em 20/12/2026: toda fase da guarda segue este desenho. O desenho de 16/12 está no histórico do git.

| Peça | O que faz, e só isso |
|---|---|
| Adaptadores | Levam o comando e a pasta ao motor e devolvem o veredito no formato de cada runtime. O plugin passa a mandar a pasta |
| Leitor | Entende a linha de shell: cano, `&&`, `$(...)`, heredoc, `sh -c`, `sudo`, `docker exec`, `xargs` e `find -exec`. Quando não consegue ler, avisa |
| Usos | Diz, para cada programa da linha, o que roda, o que lê, o que escreve e o que recebe pelo cano. As tabelas de programas (os que só recebem texto, os lançadores, os que rodam texto) são dado, não código, e são do kit e do ambiente |
| Segredo | Toda citação de arquivo de segredo precisa ser explicada por um uso inofensivo: ver se existe, listar, `--env-file`, excluir de uma busca. A citação que não se explica barra, e a que o leitor não lê também |
| Destrutivo | Aplica as regras do kit, que valem para qualquer projeto, e as da lista do ambiente |
| Ruído e kit | São os dois juízes de hoje, separados, fazendo o mesmo que fazem agora |

**A regra é dado.** Um exemplo real do protótipo (`provas/guarda/regras/banco.json`), com 2 dos 4 exemplos que barram:

```json
{"id": "artisan-zera",
 "quando": "artisan migrate:fresh|migrate:reset|migrate:refresh|migrate:rollback|db:wipe",
 "motivo": "zera ou reverte o banco, e nunca se libera",
 "barra": ["php artisan migrate:fresh", "./vendor/bin/sail artisan migrate:fresh"],
 "passa": ["php artisan migrate:status"]}
```

Pela decisão de 20/12/2026, as regras de uma stack, como esta, vão para a lista JSON do ambiente, e não para um JSON do kit.

- **O formato do `quando`.** É texto literal, nunca regex, com `|` para alternativas e `*` como curinga. A regex só aparece no campo `texto`, para SQL e código entregues a um programa (ORM, Redis, Mongo). São 15 das 88 regras, todas do kit.
  - A F2 troca a semântica implícita do `quando` por campos explícitos (programa, subcomando, opções). O protótipo mostrou que a mistura de "em ordem" e "em qualquer lugar" engana quem escreve a regra (`aws ~rm`, `docker ~prune`).
- **Os exemplos são testes.** Regra sem exemplo não carrega. Cada exemplo roda em todo lugar: direto, com `sudo`, `docker exec`, `sail`, `npx` e `sh -c`. As 88 regras do protótipo viram 2.410 testes.
- **A lista do ambiente,** no mesmo formato e com a mesma conferência, é criada pelo agente no segundo passo da instalação. A divisão entre kit e ambiente é proposta da sessão, que o plano da F2 confirma com o dono: o kit cuida do que todo projeto tem (arquivos, git e o próprio prumo); framework, banco, contêiner e nuvem vão para a lista do ambiente. A consequência: o projeto novo fica sem as regras que vão ao ambiente até o segundo passo. Se SQL, contêiner e nuvem ficam no kit ou vão ao ambiente é decisão do plano da F2, com o dono. O `BANCO_NASCE_DE_MIGRATION` solta só o `migrate` e o `db:seed`, nunca o que zera.
- **O fim do remendo.** Ferramenta nova vira uma regra nova em dado, com exemplo, sem código novo.
- **As ferramentas de quem usa.** O `--explicar "<comando>"` diz qual regra barrou, por quê e o que fazer em vez disso. O `--casos` roda um arquivo de casos e mostra o que diverge, que é o item 6 do relatório.

## A prova do protótipo

Rodada em 16/12/2026 (`provas/saida-da-prova.txt`):

| Conjunto | Hoje | Nova |
|---|---|---|
| Os 13 casos do relatório | 8 errados | 0 |
| 410 formas de ler e escrever o `.env`, em 10 ambientes | 355 passam | 0 |
| 92 casos novos de `.env` | 54 errados | 0 |
| 42 comandos que zeram banco em stacks | 32 passam | 0 |
| 49 comandos inofensivos que citam `.env` | 0 errados | 0 |
| Os 393 casos de teste de hoje | (referência) | 1 muda |
| 1.217 comandos inofensivos do dia a dia | não medido | 0 barrados |
| Tempo por chamada | ~435 ms | 32 ms |

**A base pública** tem 975 casos de duas travas abertas (MIT): 621 perigosos e 354 inofensivos.
- Ficaram fora da conta 107 trechos soltos do cc-safety-net e 140 casos de despejo de variáveis de ambiente (67 perigosos e 73 inofensivos).
- Dividi o resto em duas metades: uma de ajuste e uma guardada sem olhar.
  - Na de ajuste, a nova deixa 10 furos em 293 casos perigosos.
  - Na guardada, deixa 8 em 261: não piorou, sinal de que não decoramos casos.
- Dos 174 inofensivos que sobram, a nova barra 47. A maioria vem da política do kit, mais dura que a do nah: ele libera `git commit -F .env`, e o kit barra de propósito.
- Hoje, na base inteira, passam 413 dos 621 casos perigosos.

**O teste cego** (`provas/casos/cego.txt`) tem 111 casos, escritos sem olhar o código. Deu 8 divergências:
- Três são política de hoje: `rm -rf node_modules`, `rm -rf dist` e `git branch -d`.
- Cinco são furos de `.env`:
  - Em três, a guarda confunde o nome de um arquivo com campo de código, como `cat app.env`, por causa da exceção a `process.env`. O `cat app.env` também passa hoje.
  - Nos outros dois, o nome é montado: `.en""v` e `x=.en; cat ${x}v`.
  - Os cinco se consertam num lugar só, conferindo a palavra do jeito que o shell vai vê-la. O conserto entra na F1.

**O juiz da proposta** (juiz-medio, 16/12/2026) conferiu os números contra a saída da prova, o teste cego rodado de novo, as regras e o kit. Ele achou seis imprecisões de texto, já corrigidas aqui, e nenhum erro que bloqueasse.

## Os limites

A trava lê o comando, mas não vê o que o programa faz por dentro. Por isso passam:
- o script que abre o `.env` sem citá-lo;
- o nome montado na hora (`cat $(printf '.%s' env)`);
- o despejo de variáveis (`env`).

A busca recursiva que chega ao `.env` (`grep -r SENHA .`) fecha na F1, olhando o disco. O resto só um sandbox de sistema operacional fecha, e ele fica como camada opcional, fora destas fases. "Definitiva" vale para o desenho: ferramenta nova vira regra em dado, com exemplo, sem código novo. Cobertura total, nenhum hook dá.

## As fases

Cada fase é um plano, com juízes e uma versão menor própria. Cada uma prova a instalação e a atualização pela porta npm, nos dois runtimes. A ordem é F1 → F2 → F3. A F1 espera a F2 do ambiente (151226) fechar, porque só um plano fica ativo por vez.

**F1, o segredo** (plano 161226-2-guarda-f1-segredo):
- **O que entra:**
  - o pacote `guarda` com o leitor, os usos e o segredo, e as tabelas de programas e de nomes de segredo em dado;
  - a guarda chamada pelo `safety-net.sh` antes das checagens de hoje, no Bash dos dois runtimes;
  - o plugin mandando a pasta;
  - o `--explicar` e o `--casos`;
  - o teto de 600 linhas por módulo, o teste de código morto e o de mutação.
- **O que sai:** nada do velho ainda. A guarda só soma bloqueio na frente, e a trava de hoje segue inteira atrás dela até a F3. Na última tarefa saem as provas deste parecer: o protótipo virou código, e os casos viraram testes.

**F2, as regras em dado.** Absorve as regras por stack que estavam previstas para a 1.7.0.
- **A stack sai do kit (decisão do dono de 20/12/2026):**
  - a fase tira do kit o que a trava conhece de uma stack: os comandos do `artisan` (`pecas/claude/hooks/safety-net.sh:1720-1739`), o ajuste `BANCO_NASCE_DE_MIGRATION` (`:30-33`) e o `sail exec` dos lançadores (`pecas/claude/hooks/guarda/dados/programas.json:396`);
  - ela os põe na lista JSON do ambiente, que o segundo passo da instalação cria;
  - a atualização copia para a lista dos projetos que já existem toda regra que sai do kit, para ninguém perder proteção. O levantamento é da F2, feito no código, e não só nas linhas citadas acima. Hoje ficariam de fora, por exemplo: o allow do `artisan` e do `BANCO_NASCE_DE_MIGRATION` (`safety-net.sh:1475` e `:1480-1484`), o ORM (`:1714-1717`), o docker (`:1683-1694`), o `kubectl` e o SQL (`:1706`);
  - **a lista do ambiente é protegida:** o agente não a afrouxa. A trava barra a escrita dele nela pelo Edit, pelo Write e pelo Bash, nos dois runtimes, com mutação. As regras do kit e as copiadas são o piso, e a lista só soma. Quem afrouxa é o dev, e o aviso vai no Stop;
  - a F2 desenha como o segundo passo cria a lista sem abrir essa porta.
- **O que entra:**
  - o `destrutivo` com as 88 regras do protótipo, com o `quando` em campos explícitos;
  - a lista JSON do ambiente, no mesmo formato e com a mesma conferência das regras do kit, em lugar da `safety-net.conf`;
  - as instruções certeiras do COMO-REPLICAR para o segundo passo criar essa lista (a decisão D20 do plano 201226);
  - o diferencial do novo contra o velho sobre os 393 casos, a matriz, as bases públicas e um sorteio. Cada diferença aceita fica listada;
  - o fim do furo do `VAR="x\" ..." rm -rf`, que o protótipo já barra.
- **O que sai:** nada do velho ainda. O diferencial é a prova que autoriza a F3.

**F3, o fim do velho.** É a fase de remoção definitiva.
- **O que entra:**
  - o ruído e o kit no pacote;
  - as ferramentas de arquivo do OpenCode passando pela guarda;
  - as entradas de segredo do `deny` geradas da lista da guarda;
  - a `trava-escrita` e a `trava-frente` lendo o comando pelo mesmo leitor.
- **O que sai:** o código antigo inteiro do `safety-net.sh`, que vira um adaptador de umas 40 linhas.

O índice tinha quatro pendências da trava:
- A extração do Python do `safety-net.sh` vai à F3.
- A parte do `.env` na escrita pelo Bash em caminho do `deny` vai à F1. O resto daquela linha (proteger as peças da própria trava) segue no índice.
- O furo do `VAR="x\" ..." rm -rf` vai à F2.
- As regras por stack vão à F2.

## Os outros itens do relatório

- **Item 2, o `atualizar` não troca peça personalizada.** Procede, e é pior: entre a 1.6.1 e hoje as três peças mudaram, e ele nem troca nem avisa.
  - A correção segue o mesmo princípio: peça do núcleo não se edita no projeto, e o que varia vira valor no `kit.json`, como o `pre-commit` já faz (`pecas/hooks/pre-commit:54-64`).
  - Os modelos que o projeto edita de propósito guardam o hash do que foi instalado. O `atualizar` troca o arquivo intocado, mantém o editado, avisa e deixa a versão nova ao lado.
  - Vai num plano próprio e pequeno, junto com o item 4. Fica no índice como candidato.
- **Item 3, Node no host.** A guarda é só Python. O `npx` fica só no MCP, que é opcional. Rodar tudo dentro do contêiner seria uma função nova.
- **Item 4, o detector acusa o comentário do `settings.json`.** Procede, e o conserto é pequeno; vai junto do item 2.
- **Item 5, o preço do Haiku com data.** Não se reproduz: o `medir-consumo.py:188` já tira a data.
- **Item 6, testar a trava na sessão.** É o `--casos` da F1.
