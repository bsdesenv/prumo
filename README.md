<!--
Agente lendo este README a pedido do usuário: comece por skills/ambiente-ia/SKILL.md. É ele que
confere o projeto e escolhe o roteiro, para instalar ou para atualizar.
-->

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/site/img/prumo-escuro.svg">
  <img src="docs/site/img/prumo-claro.svg" alt="prumo" width="440">
</picture>

**A IA trabalhando no seu projeto como alguém da casa.**

Regras do projeto, o contexto certo, um processo do tamanho de cada tarefa e travas que barram<br>
o erro antes de ele custar. Para Claude Code e OpenCode.

[Site](https://prumo.bsdesenv.com.br) · [Documentação](docs/DOCUMENTACAO.md) · [Novidades](CHANGELOG.md) · [Problemas comuns](PROBLEMAS.md)

[![npm](https://img.shields.io/npm/v/@bsdesenv/prumo)](https://www.npmjs.com/package/@bsdesenv/prumo)
[![testar](https://github.com/bsdesenv/prumo/actions/workflows/testar.yml/badge.svg)](https://github.com/bsdesenv/prumo/actions/workflows/testar.yml)
[![licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

</div>

```bash
npx @bsdesenv/prumo@1.2.0 instalar
```

---

## Por que o prumo

### Regras da casa, não improviso

Uma pasta `spec/` diz ao agente o que é o sistema, o que nunca pode ser feito e como se escreve
código ali. Cada pedido segue o mesmo caminho, e o agente lê só a regra que a tarefa toca.

<img src="docs/site/img/caminho.svg" alt="O caminho de cada tarefa: pedido, regras da casa, plano, execução, entrega e commit, com a trava de comando destrutivo em todo o caminho" width="100%">

### A tarefa grande vira um grafo

O pedido é quebrado em tarefas pequenas. Cada uma declara os arquivos que só ela escreve, de qual
depende e o comando que prova que ficou pronta. As que não dependem de outra rodam juntas, cada uma
num subagente do tamanho dela: o leve no que já está desenhado, o médio só onde há decisão, e subir
de degrau exige dizer qual decisão fica com quem executa. A sessão principal planeja, integra e
confere.

<img src="docs/site/img/grafo.svg" alt="Cinco tarefas em três ondas: o contrato primeiro, depois consulta, tela e exportação em paralelo, por fim o teste, cada uma com o seu subagente" width="100%">

### Times em paralelo, sem pisar no pé

Com mais de um dev, o plano se divide em frentes. A fundação vem primeiro, com os contratos e os
arquivos centrais; depois, cada dev pega uma frente com arquivos que só ela escreve, e o validador
barra o arquivo em duas frentes. O estado de cada tarefa fica na spec da feature: com a `spec/` no
git, todos sabem pelo `git pull` onde cada um está, e qualquer sessão retoma da onda certa.

<img src="docs/site/img/frentes.svg" alt="A fundação vem primeiro; depois a frente de cada dev, com o estado de cada tarefa, pendente, em andamento ou concluída, guardado na spec" width="100%">

### Travas que barram, não avisos

Um `rm -rf`, um `DROP` ou um `push --force` pedido pela IA é barrado antes de rodar. E o commit é
barrado quando o código mudou e a documentação ficou para trás, para a IA nunca acreditar numa spec
que mente.

---

## Requisitos

- **Sistema:** Linux, ou WSL2 no Windows
- **Ferramentas:** git, bash, `python3` 3.8+ e Node 22+
- **Agente:** [Claude Code](https://code.claude.com) 2.1.295+ ou [OpenCode](https://opencode.ai) 1.x
- **Stack:** nasceu em Laravel + Quasar; em Node, TypeScript ou outro stack, a instalação ajusta o kit
  ao seu projeto

> [!TIP]
> No Claude Code, ponha `"effortLevel": "high"` no `~/.claude/settings.json`, uma vez por máquina. O
> kit foi calibrado nesse esforço.

## Instalação

**1.** Na raiz do projeto, rode o instalador. Ele pergunta, mostra o resumo e só escreve depois de
você confirmar:

```bash
npx @bsdesenv/prumo@1.2.0 instalar
```

**2.** Abra o agente no projeto e peça:

```text
Instale o ambiente de IA a partir do projeto prumo.
```

Ele lê o código, confere o stack com você e faz uma entrevista curta sobre o que o código não diz.

**3.** Pronto. Peça as tarefas como pediria a alguém do time.

<details>
<summary>Como fica no terminal</summary>
<br>
<img src="docs/site/img/instalador.png" alt="Saída real do instalador numa simulação: o painel do kit, o resumo das escolhas e o começo do plano" width="680">
</details>

<details>
<summary>Sem npx: pelo clone</summary>

Clone o kit na pasta dos seus projetos, uma vez por máquina, e instale por ele:

```bash
git clone https://github.com/bsdesenv/prumo.git
python3 prumo/instalar.py --projeto meu-projeto
```

O agente acha o kit na pasta de cima. Clonou em outro lugar? Diga onde no pedido.

</details>

## Uso

| Quando | Faça |
|---|---|
| Qualquer tarefa | Peça em linguagem natural. A skill `spec` classifica e conduz |
| No fim da tarefa | `sh spec/_fontes/verificar-entrega.sh` confere lint, formatador e documentação de uma vez |
| A spec parece velha | `/spec-analyze` compara a `spec/` com o código. Só reporta |
| A conta subiu | `/consumo` mede o gasto real e propõe correções |
| Saiu versão nova | `npx @bsdesenv/prumo@1.2.0 atualizar --aplicar` |

## Comandos

| Comando | O que faz |
|---|---|
| `npx @bsdesenv/prumo@1.2.0 instalar` | Instala no projeto, com perguntas |
| `npx @bsdesenv/prumo@1.2.0 atualizar` | Diagnostica, sem escrever nada |
| `npx @bsdesenv/prumo@1.2.0 atualizar --aplicar` | Traz o que é novo; o que você editou só troca se você aceitar |
| `npx @bsdesenv/prumo@1.2.0 remover` | Tira o que é do kit, com backup antes |
| `npx @bsdesenv/prumo@1.2.0 problemas` | Os problemas conhecidos e a saída de cada um |

<details>
<summary>Opções</summary>

| Opção | Comando | Para |
|---|---|---|
| `--simular` | `instalar`, `remover` | Ver o plano sem escrever nada |
| `--projeto DIR` | todos | Rodar de fora do projeto |
| `--runtimes claude,opencode` | `instalar` | Escolher os agentes sem a pergunta |
| `--opcional custo=sim` | `instalar` | Ligar ou desligar um módulo: `custo`, `rodapé` ou `release` |
| `--reconfigurar` | `instalar` | Reabrir as escolhas gravadas |
| `--sem-perguntas` | `instalar`, `remover` | Rodar em script e CI |
| `--trocar CAMINHO` | `atualizar` | Trocar uma peça editada pela do kit |
| `--aceitar` | `atualizar` | Trocar todas as peças editadas pela do kit |
| `--spec`, `--memoria` | `remover` | Levar junto a `spec/` e a memória do agente |

`--help` em cada comando mostra todas.

</details>

<details>
<summary>Scripts no projeto</summary>

| Comando | Para |
|---|---|
| `sh spec/_fontes/verificar-entrega.sh` | O portão do fim da tarefa |
| `sh spec/_fontes/verificar-plano.sh` | Conferir o plano de uma feature: ciclo, arquivo com dois donos ou em duas frentes, tarefa sem prova |
| `sh spec/_fontes/verificar-inventario.sh` | Achar o que a `spec/` cita e não existe mais |
| `./spec/_fontes/backup.sh` | Guardar em `~/backups-ia/` o que o git não guarda |
| `python3 .claude/medir-consumo.py --dias 14` | Ver quanto foi gasto, e onde |
| `python3 .claude/medir-mcp.py` | Ver quanto cada servidor MCP cobra em toda chamada |

</details>

## Perguntas frequentes

<details>
<summary>O kit mexe no meu código?</summary>
<br>
Não. Ele instala arquivos de configuração e de documentação: a pasta <code>spec/</code>, a
configuração do agente e alguns scripts. O código continua seu, e quem o altera é o agente, quando
você pede.
</details>

<details>
<summary>Meu projeto não é Laravel + Quasar. Serve?</summary>
<br>
Serve. O kit nasceu e foi provado em Laravel + Quasar, mas não depende deles. Na instalação, o agente
lê o seu projeto, seja Node, TypeScript ou outro stack, confere com você o que achou e ajusta o kit a
ele: os caminhos, os comandos de teste e de lint, e as convenções da casa. O detalhe de cada stack está
na <a href="docs/DOCUMENTACAO.md#1-o-que-é-o-prumo">documentação técnica</a>.
</details>

<details>
<summary>Como o time divide uma feature?</summary>
<br>
Na hora do plano, a skill pergunta quantos devs vão trabalhar nela. Com dois ou mais, cada tarefa
ganha uma frente: a 0 é a fundação, e cada dev fica com a sua. Quem assume uma frente só diz qual é:
o nome vem do git, a spec grava, e as próximas sessões já sabem quem está em qual. O detalhe está na
<a href="docs/DOCUMENTACAO.md#frentes-uma-feature-um-ou-mais-devs">documentação técnica</a>.
</details>

<details>
<summary>E se eu não gostar?</summary>
<br>
<code>npx @bsdesenv/prumo@1.2.0 remover</code> tira só o que é do kit, com um backup em tar antes. O
que você editou fica, e sai listado.
</details>

<details>
<summary>Meu código sai da máquina?</summary>
<br>
O kit não envia nada do projeto a lugar nenhum: são arquivos e scripts locais. A única ida dele à
rede é conferir, uma vez por dia, se há versão nova.
</details>

<details>
<summary>Funciona com GPT ou Gemini?</summary>
<br>
Sim, pelo OpenCode 1.x: a spec, o processo, os subagentes, as travas e o medidor de consumo. Os avisos, o
rodapé e a medição diária são só do Claude Code: a [tabela dos runtimes](docs/DOCUMENTACAO.md#171-outros-agentes-gpt-gemini-e-codex)
diz o que vale em cada um. Na 2.x do OpenCode, a trava de comando destrutivo deixa de carregar.
</details>

<details>
<summary>Quanto custa?</summary>
<br>
Nada. É código aberto, licença MIT. O que você paga é o do seu agente, e o kit existe para que essa
conta seja menor.
</details>

## Documentação

| Quero | Leia |
|---|---|
| Entender como tudo funciona por dentro | [Documentação técnica](docs/DOCUMENTACAO.md) |
| Resolver um problema | [Problemas comuns](PROBLEMAS.md) |
| Ver os roteiros que o agente segue | [Instalar](COMO-REPLICAR.md) · [Atualizar](ATUALIZAR.md) |
| Contribuir com o kit | [LEIA-ME de quem mantém](docs/LEIA-ME.md) |

Licença [MIT](LICENSE) · dúvidas e problemas nas [issues](https://github.com/bsdesenv/prumo/issues)
