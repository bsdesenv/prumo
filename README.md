<!--
Agente lendo este README a pedido do usuário: comece por skills/ambiente-ia/SKILL.md. É ele que
confere o projeto e escolhe o roteiro, para instalar ou para atualizar.
-->

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/site/img/prumo-escuro.svg">
  <img src="docs/site/img/prumo-claro.svg" alt="prumo" width="440">
</picture>

**Sua IA no prumo.**

### A IA já sabe programar. Falta trabalhar do jeito do seu projeto.

O prumo dá à IA as regras da sua casa, barra o comando que destrói<br>
e confere cada entrega. Para Claude Code e OpenCode.

[Site](https://prumo.bsdesenv.com.br) · [Documentação](docs/DOCUMENTACAO.md) · [Novidades](CHANGELOG.md) · [Problemas comuns](PROBLEMAS.md)

[![npm](https://img.shields.io/npm/v/@bsdesenv/prumo)](https://www.npmjs.com/package/@bsdesenv/prumo)
[![testar](https://github.com/bsdesenv/prumo/actions/workflows/testar.yml/badge.svg)](https://github.com/bsdesenv/prumo/actions/workflows/testar.yml)
[![licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

</div>

```bash
npx @bsdesenv/prumo@1.14.0 instalar
```

---

## Por que o prumo

### As regras do projeto, não improviso

As regras ficam numa pasta do projeto, a `spec/`: o que é o sistema, o que nunca pode ser feito e
como se escreve código ali. Todo pedido segue o mesmo caminho, e o agente lê só as regras que a
tarefa toca.

<img src="docs/site/img/caminho.svg" alt="O caminho de cada tarefa: o pedido, as regras, o plano, a execução, a entrega e o commit, com a trava de comandos perigosos do começo ao fim" width="100%">

### A tarefa grande vira partes

O pedido grande é dividido em partes pequenas. Cada parte diz quais arquivos só ela altera, de qual
outra depende e qual comando mostra que ficou pronta. As independentes rodam ao mesmo tempo, cada
uma num agente auxiliar com o modelo do tamanho dela: o leve para o que já está decidido, o médio só
onde ainda há uma decisão a tomar, e para usar o médio a IA precisa dizer qual é essa decisão. A
conversa principal planeja, junta as partes e confere o resultado.

<img src="docs/site/img/grafo.svg" alt="Cinco partes em três etapas: o contrato primeiro, depois a consulta, a tela e a exportação ao mesmo tempo, por fim o teste, cada uma no seu modelo" width="100%">

### Times em paralelo, sem pisar no pé

Com mais de um dev, o plano se divide em frentes de trabalho. Primeiro vem a base que todos usam,
como os contratos e os arquivos centrais. Depois, cada dev pega uma frente, com arquivos que só ela
altera, e um script barra o plano que põe o mesmo arquivo em duas frentes. O andamento de cada
tarefa fica registrado na `spec/`: com ela no git, um `git pull` mostra onde cada um está, e
qualquer conversa nova continua da etapa certa. Dois planos ou duas frentes também não mexem no mesmo
arquivo ao mesmo tempo: o git recusa o commit de quem tenta e diz de quem é o arquivo.

<img src="docs/site/img/frentes.svg" alt="A base vem primeiro; depois a frente de cada dev, com o andamento de cada tarefa, pendente, em andamento ou concluída, registrado no projeto" width="100%">

### Travas que barram, não avisos

Um `rm -rf`, um `DROP` ou um `push --force` pedido pela IA é barrado antes de rodar. E o commit é
barrado quando o código muda e a documentação fica para trás, para a IA nunca trabalhar em cima de
regras velhas.

---

## Requisitos

- **Sistema:** Linux, macOS ou WSL2 no Windows
- **Ferramentas:** git, bash, `python3` 3.8+ e Node 22+
- **Agente:** [Claude Code](https://code.claude.com) 2.1.295+ ou [OpenCode](https://opencode.ai) 1.x
- **Projeto:** serve a qualquer stack: no segundo passo da instalação, o agente propõe o que a sua stack pede.

O instalador confere o Node, o Python e o git antes de perguntar, e diz o que falta.

> [!TIP]
> No Claude Code, ponha `"effortLevel": "high"` no `~/.claude/settings.json`, uma vez por máquina. O
> prumo foi ajustado para esse nível de esforço.

## Instalação

**1.** Na raiz do projeto, rode o instalador. Ele faz poucas perguntas, mostra um resumo e só grava
depois que você confirma:

```bash
npx @bsdesenv/prumo@1.14.0 instalar
```

O instalador pergunta **Como você quer instalar?**. No **Recomendado**, não há mais o que escolher: a spec vai junto com o projeto e o resto do ambiente fica só nesta máquina. Quem chega a um projeto cuja equipe guardou o ambiente num repositório à parte escolhe **Usar o ambiente da equipe**.

No **Personalizar**, o instalador pergunta **Onde fica o ambiente de IA deste projeto?** O ambiente de IA são as regras do projeto (a spec), os planos, a configuração do agente e as instruções. São quatro atalhos. Para cada um, o que entra nos commits do projeto, o que a equipe vê e se serve para trabalhar com outro dev:

- **Tudo junto com o projeto:** tudo entra nos commits do projeto, e a equipe vê tudo. Dois devs podem dividir um mesmo plano.
- **A spec junto, o resto só nesta máquina:** só a spec (a pasta `spec/`) entra nos commits do projeto, e a equipe vê só ela. Não serve para dividir um plano com outro dev, porque os planos não chegam a ele.
- **Tudo só nesta máquina:** nada do ambiente entra nos commits do projeto, e a equipe não vê nada. Não serve para outro dev.
- **Num repositório à parte (`aparte`):** o ambiente de IA fica num repositório separado, guardado fora da pasta do projeto e fora dos commits dele. Nada sai desta máquina sem você escolher o servidor, e o que sai é só o ambiente de IA, nunca o código. Outro dev recebe o ambiente pelo mesmo servidor, e os dois podem dividir um mesmo plano.

Há também o **Personalizado**, que escolhe parte por parte. O que cada escolha grava e o que se perde ao trocar estão na [documentação](docs/DOCUMENTACAO.md), seção 6.

**2.** Aperte Enter. No fim, o instalador pergunta se deve abrir o assistente, e o Enter abre o
Claude Code ou o OpenCode na pasta do projeto, já com o pedido escrito. Se o Claude Code perguntar se
você confia na pasta, desça até "Yes" com a seta e dê Enter. Quando você fecha o assistente, o
instalador confere e diz se a instalação terminou.

- **No terminal do VS Code ou do Cursor, com a extensão do Claude Code:** o instalador não pergunta.
  Abra uma conversa nova pelo ícone do Claude Code e escreva `continue a instalação do prumo`.
- **Se você deixar para depois:** abra o assistente na pasta do projeto e escreva `continue a instalação do prumo`.
- **Sem Claude Code nem OpenCode nesta máquina:** o instalador mostra uma frase mais completa. Copie
  e cole no assistente.

O agente lê o código, confere com você as tecnologias e os comandos e faz algumas perguntas sobre o
que o código não mostra.

**3.** Pronto. Peça as tarefas como pediria a alguém do time.

<details>
<summary>Como fica no terminal</summary>
<br>
<img src="docs/site/img/instalador.png" alt="Saída real do instalador no Recomendado: o projeto conferido, o resumo das escolhas, o que foi instalado e a pergunta para abrir o Claude Code" width="680">
</details>

<details>
<summary>Sem npx: pelo clone</summary>

Clone o prumo na pasta onde ficam seus projetos, uma vez por máquina, e instale a partir dele:

```bash
git clone https://github.com/bsdesenv/prumo.git
python3 prumo/instalar.py --projeto meu-projeto
```

O fim é o mesmo. A frase para o agente leva também a pasta do clone, que muda de máquina para máquina.

</details>

## Uso

| Quando | Faça |
|---|---|
| Qualquer tarefa | Peça do seu jeito. O prumo vê o tamanho da tarefa e conduz o trabalho |
| No fim da tarefa | `sh spec/_fontes/verificar-entrega.sh` confere lint, formatador e documentação de uma vez |
| Não sabe onde fica algo | `/<nome-do-projeto>` é o mapa do projeto: onde fica cada coisa e como cada parte do código é escrita |
| As regras parecem velhas | `/spec-analyze` compara a `spec/` com o código. Só relata, não muda nada |
| A conta subiu | `/consumo` mede o gasto real, pelos registros que o agente já guarda na sua máquina, e sugere até cinco economias, para você aprovar |
| Saiu versão nova | `./prumo atualizar --aplicar`; se o fim pedir, escreva ao agente `continue a atualização do prumo` |

Os comandos com barra são do Claude Code. No OpenCode, peça pelo nome.

## Comandos

Depois de instalado, o projeto tem o arquivo `./prumo` na raiz. Ele roda o prumo na versão que o
projeto usa. Aqui estão os do dia a dia; `./prumo --help` mostra todos.

| **Frentes: dois ou mais devs no mesmo plano** | O que faz |
|---|---|
| `./prumo frentes assumir <frente>` | Pega a sua frente e prepara o branch |
| `./prumo frentes comunicar <destino> "<texto>"` | Manda um recado a outra frente |
| `./prumo frentes comunicados` | Mostra os recados que chegaram |

| **Equipe: o ambiente de IA guardado à parte** | O que faz |
|---|---|
| `./prumo ambiente receber` | Traz o que os outros enviaram |
| `./prumo ambiente salvar` | Guarda o que você mudou |
| `./prumo ambiente enviar` | Manda aos outros o que foi salvo |

| **Projeto** | O que faz |
|---|---|
| `./prumo painel` | Mostra o que está pronto, o que anda e o que falta, no terminal e num README só seu |
| `./prumo atualizar` | Mostra o que ficou velho e o que você editou, sem mudar nada |
| `./prumo atualizar --aplicar` | Traz o que é novo; o que você editou só é trocado se você aceitar |
| `./prumo instalar` | Termina ou muda a instalação |
| `./prumo problemas` | Lista os problemas conhecidos e como resolver cada um |
| `./prumo remover` | Tira o que é do prumo, com backup antes; só apaga se você disser sim |

Antes de instalar, o comando é o `npx @bsdesenv/prumo@1.14.0`. Ele também vale no lugar do `./prumo`
quando o arquivo não existe: num projeto instalado por uma versão anterior, ou quando você já tem
algo seu chamado `prumo`. Nas frentes, ali, use `sh spec/_fontes/frentes.sh`.

<details>
<summary>Opções</summary>

| Opção | Comando | Para |
|---|---|---|
| `--simular` | `instalar`, `remover` | Ver o que seria feito, sem gravar nada |
| `--projeto DIR` | `instalar`, `atualizar`, `remover` | Rodar de fora do projeto |
| `--runtimes claude,opencode` | `instalar` | Escolher os agentes sem a pergunta |
| `--opcional custo=sim` | `instalar` | Ligar ou desligar um extra: `custo`, `rodape`, `release` e outros |
| `--reconfigurar` | `instalar` | Refazer as escolhas da instalação |
| `--sem-perguntas` | `instalar`, `remover` | Rodar sem perguntas, em script ou CI |
| `--recomendado` | `instalar` | Instalar o recomendado sem perguntas; o resumo mostra o que foi escolhido |
| `--trocar CAMINHO` | `atualizar` | Trocar um arquivo que você editou pela versão nova |
| `--aceitar` | `atualizar` | Trocar todos os arquivos editados pela versão nova |
| `--spec`, `--memoria` | `remover` | Apagar também a `spec/` e a memória do agente |

`--help` em cada comando mostra todas.

</details>

<details>
<summary>Scripts no projeto</summary>

| Comando | Para |
|---|---|
| `sh spec/_fontes/verificar-entrega.sh` | Conferir tudo no fim da tarefa: lint, formatador e documentação |
| `sh spec/_fontes/verificar-plano.sh` | Conferir o plano de uma feature: dependência em círculo, o mesmo arquivo em duas partes ou em duas frentes, parte sem verificação |
| `sh spec/_fontes/verificar-inventario.sh` | Achar o que a `spec/` cita e não existe mais |
| `./spec/_fontes/backup.sh` | Guardar em `~/backups-ia/` o que o git não guarda |
| `python3 .claude/medir-consumo.py --dias 14` | Ver quanto foi gasto, e em quê |
| `python3 .claude/medir-mcp.py` | Ver quanto cada servidor MCP pesa em toda chamada ao modelo |

</details>

## Perguntas frequentes

<details>
<summary>O prumo mexe no meu código?</summary>
<br>
Não. Ele só acrescenta arquivos de apoio: as regras do projeto (a pasta <code>spec/</code>), a
configuração do agente e as travas. As travas conferem cada commit antes de ele entrar, valem só no
seu computador e só são ligadas se você aceitar. Se o seu projeto já tem verificações próprias de
commit, o prumo não mexe nelas e avisa. Quem altera o código é o agente, quando você pede.
</details>

<details>
<summary>Meu código sai da máquina?</summary>
<br>
Pelo prumo, não. Ele não tem servidor nem telemetria, e seu código continua indo só para onde o
agente já manda, o provedor do modelo. O prumo usa a internet para quatro coisas: ver se há versão
nova, uma vez por dia; consultar documentação de bibliotecas pelo context7, que vem configurado e você pode tirar;
nas frentes de dev e no comando do painel, falar com o repositório remoto (git fetch e, nas frentes, git push) e ler o resultado do CI
pelo gh, a ferramenta de linha de comando do GitHub; e, com o ambiente de IA num repositório à parte,
enviar e receber esse ambiente, e trazê-lo a outra máquina (`enviar`, `receber` e `clonar`, que o
instalar também usa), só com o servidor que você escolheu.

Além disso, o `./prumo` busca o pacote do prumo no npm, como o `npx` faz. O `./prumo frentes` não:
ele roda dos arquivos que já estão no projeto, e só chama o pacote quando o ambiente fica num
repositório à parte, para falar com o servidor dele.

A medição de custo não busca nada: ela só compara a data da tabela de preços e, quando a data vence,
é o agente que confere a tabela na página do provedor.

Se você guardar o ambiente de IA (planos, regras e instruções do agente) num repositório à parte, ele nasce sem servidor: nada sai da máquina até você escolher um servidor e confirmar, num terminal. Para outro dev ou outra máquina, o ambiente chega por esse servidor, pela opção "Usar o ambiente da equipe".
</details>

<details>
<summary>E se eu escrever uma senha ou uma chave num arquivo do assistente?</summary>
<br>
O prumo procura por ela e para antes de ela sair. Com o ambiente de IA junto do projeto, ele para no commit, se a trava de commit estiver ligada. Com o ambiente num repositório à parte, ele para no envio. A tela diz o arquivo, a linha e o que pôr no lugar: o nome de uma variável, em vez da chave. A configuração que é só sua (`settings.local.json`) e o login do assistente param no commit pelo nome do arquivo.

- **Não era uma chave?** No commit, rode de novo com `SEGREDO_OK="<motivo>"` na frente do `git commit`. Quem decide é você, e não o assistente. Esses arquivos que são só seus não têm essa saída.
- **A chave já subiu?** Troque-a no serviço que a criou. Tirar do arquivo não a tira da história do git.

**Onde ele não olha:**

- O código do projeto: ele só olha os arquivos do ambiente de IA. Um `CLAUDE.md`, `AGENTS.md`, `.mcp.json` ou `.claude/settings.json` fora da raiz, e o `opencode.jsonc`, também ficam de fora.
- O commit sem a trava: o computador em que ninguém a ligou, e o commit com `--no-verify`.
- O cherry-pick, o revert, o rebase e o merge sem conflito: neles o git não chama a trava.
- O arquivo binário ou em UTF-16, no commit.
- A chave sem formato conhecido nem nome que a denuncie, e a escondida mais fundo dentro de outro valor, em certas formas raras.

Os detalhes e a lista completa estão na [documentação técnica](docs/DOCUMENTACAO.md#onde-a-chave-para-e-onde-não).
</details>

<details>
<summary>A equipe usa junto?</summary>
<br>
Sim. Com tudo junto com o projeto, o colega recebe o ambiente junto com o código. Ele também pode ficar num repositório só dele, como neste exemplo.

A Ana começa o projeto e guarda o ambiente num repositório à parte. Ela cria um repositório privado e vazio no servidor (GitHub, GitLab ou outro) e, na pasta do projeto, roda `./prumo ambiente remoto <endereço>`, num terminal, que pede a confirmação dela, e depois `./prumo ambiente enviar`; só a partir daí algo sai da máquina. O primeiro envio mostra a mensagem pronta para mandar à equipe.

O Beto, na pasta do projeto, roda `npx @bsdesenv/prumo@1.14.0 instalar`, escolhe "Usar o ambiente da equipe" e cola o endereço.

Daí em diante os dois mudam o que precisarem: o assistente recebe no começo da conversa e envia ao fechar a tarefa, e o prumo junta o que os dois mudaram. Se os dois mudaram o mesmo trecho de um texto, o assistente mostra as duas versões e a pessoa escolhe. A [documentação técnica](docs/DOCUMENTACAO.md#o-repositório-à-parte-o-comando-prumo-ambiente) traz o resto.

Os dois também podem dividir um mesmo plano. A Ana pede o plano ao assistente, diz que são duas pessoas e aprova; o assistente envia o plano ao servidor do ambiente, e ele chega ao Beto. Quando a parte que vem antes das duas está pronta e o código dela enviado, a Ana diz ao assistente "sou a frente 1" e o Beto, "sou a frente 2" (frente é a parte de cada um). O código de cada um vai pelo git do projeto; o plano, o que já está pronto e os recados entre os dois vão pelo ambiente. A mensagem do commit não leva nada do plano.
</details>

<details>
<summary>Como vejo o que está acontecendo no projeto?</summary>
<br>
Na pasta do projeto, rode <code>./prumo painel</code>. Ele mostra o que está pronto, o
que anda, o que falta e quem espera por quem: a Ana vê ali que o Beto aguarda uma resposta dela. Grava
também um README só seu, dentro da pasta do git, que se atualiza enquanto você trabalha. É opcional, não
entra no commit, e <code>./prumo painel --remover</code> desliga. Os detalhes estão na
<a href="docs/DOCUMENTACAO.md#8b-o-painel-o-que-está-acontecendo-no-projeto">documentação técnica</a>.
</details>

<details>
<summary>Quanto custa?</summary>
<br>
Nada: é código aberto, licença MIT. Você continua pagando só o seu agente, e o prumo mede esse gasto
e mostra onde cortar.
</details>

<details>
<summary>Serve para projeto pequeno?</summary>
<br>
Serve. O processo acompanha o tamanho da tarefa: uma correção de três linhas vai direto, sem plano;
só a feature ganha plano e partes.
</details>

<details>
<summary>O prumo serve para a minha stack?</summary>
<br>
O prumo serve a qualquer stack: ele não depende de uma linguagem nem de um framework.
No segundo passo da instalação, o agente lê o seu projeto e propõe o que a sua stack pede.
Ele propõe os caminhos, os comandos de teste e de lint, as convenções e os servidores MCP, um de cada vez.
Servidor MCP roda um programa na sua máquina, e por isso o agente só grava o que você aceitar. O Claude Code e o OpenCode também perguntam, na hora de gravar.
O detalhe de cada stack está na
<a href="docs/DOCUMENTACAO.md#1-o-que-é-o-prumo">documentação técnica</a>.
</details>

<details>
<summary>Funciona com GPT ou Gemini?</summary>
<br>
Sim, pelo OpenCode 1.x, que conversa com vários provedores. Lá valem as regras, o processo, os
agentes auxiliares, as travas e a medição de gasto. Os avisos, a linha de status e a medição diária
automática são só do Claude Code: a
<a href="docs/DOCUMENTACAO.md#171-outros-agentes-gpt-gemini-e-codex">tabela por agente</a> mostra o
que vale em cada um. Na versão 2.x do OpenCode, a trava de comandos perigosos não carrega; por isso,
fique na 1.x.
</details>

<details>
<summary>O próprio prumo pesa no contexto?</summary>
<br>
Pouco, e medido. O que o agente carrega em toda chamada é curto por regra, e o comando do fim de
cada tarefa confere se esse texto passou do limite. As regras do projeto e as instruções do prumo só
entram quando a tarefa pede.
</details>

<details>
<summary>Já uso spec no projeto. Por que o prumo?</summary>
<br>
A spec é a parte que outros métodos também têm. O prumo acrescenta o que faz ela valer: travas
testadas, conferência no fim de cada tarefa, o commit barrado quando a spec fica velha e a medição do
que tudo isso custa.
</details>

<details>
<summary>Como o time divide uma feature?</summary>
<br>
Na hora do plano, o agente pergunta quantos devs vão trabalhar na feature. Com dois ou mais, cada
tarefa ganha uma frente: a frente 0 é a base que todos usam, e cada dev fica com a sua. Para assumir
uma frente, basta dizer qual: o nome vem do git, o prumo registra, e as próximas conversas já sabem
quem está em qual. O detalhe está na
<a href="docs/DOCUMENTACAO.md#frentes-uma-feature-um-ou-mais-devs">documentação técnica</a>.
</details>

<details>
<summary>E se eu não gostar?</summary>
<br>
<code>./prumo remover</code> tira só o que é do prumo, com um backup antes. O que
você editou fica no projeto e aparece listado no fim.
</details>

<details>
<summary>Ele atualiza sozinho?</summary>
<br>
Não sem você. No Claude Code, uma linha avisa quando sai versão nova; a atualização faz backup e
pergunta antes de trocar o que você ajustou.
</details>

## Documentação

| Quero | Leia |
|---|---|
| Entender como tudo funciona por dentro | [Documentação técnica](docs/DOCUMENTACAO.md) |
| Resolver um problema | [Problemas comuns](PROBLEMAS.md) |
| Ver os roteiros que o agente segue | [Instalar](COMO-REPLICAR.md) · [Atualizar](ATUALIZAR.md) |
| Contribuir com o prumo | [LEIA-ME de quem mantém](docs/LEIA-ME.md) |

Licença [MIT](LICENSE) · dúvidas e problemas nas [issues](https://github.com/bsdesenv/prumo/issues)
