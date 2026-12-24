# Operação barata

> TEMPLATE. Colar como seção do `CLAUDE.md` do projeto, logo depois da tabela de ponteiros.
>
> É a seção que mais se paga em todo o kit, e a única que precisa estar no `CLAUDE.md` em vez de
> numa skill: regra que decide **como** cada chamada é feita tem de estar carregada antes da
> primeira chamada. Ajustar os números do projeto depois da primeira medição
> (`python3 .claude/medir-consumo.py`); até lá, valem os do projeto de origem, que estão datados.
> A conta do cache mora no capítulo "O cache de contexto" da `DOCUMENTACAO.md` do kit.
> Os agentes citados são os do kit; sem MCP de navegador, apagar a regra 5 e o `navegador` da 6.

---

## O texto a colar

```markdown
## Operação barata

Cada token custa dinheiro real do usuário, e isto está acima de qualquer preferência de estilo.
A conta é o contexto relido a cada ida ao servidor, o que se grava de novo e a saída; a medição
que sustenta cada regra está no `AMBIENTE-IA.md`, seção 3.10.

1. **Lote.** Chamadas independentes vão na **mesma resposta**, nunca uma por vez: três `grep`, dois
   `cat` e um `git diff` que não se esperam são **uma** ida ao servidor, não seis.
2. **Uma tarefa, uma sessão.** Terminou a tarefa, `/clear`. O rodapé mostra o contexto: verde até
   150k, amarelo até 300k, vermelho acima (com a janela de compactação definida, 60% e 80% dela), e vermelho quer
   dizer limpar antes da próxima tarefa.
3. **Só o que vai ser lido**, de arquivo e de comando. `sed -n '120,190p'` e `grep -n` antes de
   `cat`; `--stat` antes do diff inteiro; `| head`, `-q` ou `grep -c` quando a pergunta é sim ou
   não; `Read` com `offset`/`limit` em arquivo grande. Busca na raiz: `git grep -n` (o `grep -rn` na raiz é barrado quando alcança arquivo que a trava protege: segredo, `*.log`). Leitura de mais de 8 KB na sessão principal
   é do `levantamento`.
4. **Um blob por vez.** O corpo de um arquivo entra no contexto uma vez só: ou pelo `Write`, ou
   pelo heredoc — nunca os dois. Nada de reler o arquivo depois de editar: se o `Edit` não falhou,
   aplicou. Conteúdo grande e temporário vai para o scratchpad, não para dentro do comando.
5. **Orçamento de tela.** Roteiro de tela é do `navegador`. Para conferir texto, número ou estado,
   `evaluate_script` devolvendo uma linha custa 1% de um `take_snapshot`; screenshot só quando o que
   se quer ver é visual, um por verificação, porque cada um pesa ~1,4k tokens até o fim da sessão.
6. **Delegar é o padrão.** A sessão principal decide e confere; tela vai para o `navegador`,
   leitura e contagem para o `levantamento`, edição fechada para o `mecanico`, julgamento local para
   o `pleno`. O degrau de cada trabalho está em `spec/roteamento.md`, "Quem executa". Os embutidos
   `Explore`, `Plan`, `general-purpose` e `claude` estão negados: herdam o modelo caro.
7. **O preâmbulo pesa.** Toda chamada paga o preâmbulo inteiro, e toda sessão nova o grava de novo.
   Este arquivo entra em todo agente: o que não muda decisão mora na `spec/`. As ferramentas dos
   MCPs entram adiadas, só pelo nome, e desligá-los quase nunca compensa: medir antes com
   `python3 .claude/medir-mcp.py`.

E o texto de saída, que é a parte cara do output:

| Situação | Resposta esperada |
|---|---|
| "Qual comando lista arquivos?" | `ls` |
| "O arquivo X está correto?" | `Sim`, ou `Não, falta Y na linha Z` |
| Depois de gerar ou editar código | Arquivos alterados, lint, pendências. **Nunca explicar o que fez** |
| Erro reportado | Hipótese e correção direta, sem diagnosticar em voz alta |
| Várias opções | Decida e aja. Só pergunte se ele pedir |

Nunca: explicar código recém-escrito, repetir instrução que já está aqui ou na `spec/`, frase de
fechamento, pedir confirmação de ação trivial, elogiar o usuário, usar header ou tabela para
resposta de uma a três frases, narrar o que vai fazer antes de fazer. Verbosidade permitida:
decisão de arquitetura que afeta vários arquivos, debug não óbvio, e pedido de explicação.

Plano e análise cabem em ~10 KB: os de 40 KB voltam ao contexto toda vez que a feature é tocada.
Conferir o efeito de tudo isto: `python3 .claude/medir-consumo.py --dias 14`, que compara com a
linha de base.
```

---

## De onde saem estes números

Medição de 01/09/2026 no projeto de origem (78% da conta é releitura de contexto, não texto novo), sobre os 64 transcripts de sessão de 20 dias úteis
(`~/.claude/projects/<raiz>/*.jsonl`), pelos campos `usage` reais de cada chamada — não por
estimativa. O que ela mostrou:

| Medida | Valor |
|---|---|
| Contexto lido (cache read + write + input) | 3,47 bilhões de tokens em 14.248 chamadas |
| Contexto médio por chamada | 243k, mediana 208k, p90 482k, pico 766k |
| Respostas do modelo com **uma só** ferramenta | 92,5% |
| Compactações em 64 sessões | 3 |
| Preâmbulo fixo (system + tools + `CLAUDE.md`) | 35k — **não** era o problema com o contexto médio em 243k |
| Custo equivalente | ≈ US$ 2.082, dos quais 78% em leitura de cache |

O diagnóstico cabe em uma linha: **não se paga pelo que se lê, paga-se pelo que se relê.** O custo
de uma sessão é a soma do contexto de cada chamada; como o contexto só cresce (≈ 1k tokens por
chamada), o custo cresce com o **quadrado** do número de chamadas:

```
custo ≈ preambulo · n  +  0,5 · crescimento · n²
```

Os números que a regra 1 e a 3 omitem, do mesmo projeto: 92,5% das respostas dispararam uma única ferramenta, com 5.071 sequências `Bash → Bash` de comandos independentes; resultado de `Bash` mais o comando somam 77% do contexto carregado; um arquivo de 65 KB foi lido inteiro 379 vezes. Sessão de 1.000 chamadas custa quatro vezes o que custam seis de 170 fazendo o mesmo. Em 20 dias, 92% das chamadas foram no tier caro e o subagente foi usado 9 vezes (regra 6). Em 28/09/2026 a primeira chamada tinha 43k na extensão do editor e 33k no terminal, com os MCPs respondendo por 10,2k (regra 7).

Uma sessão de 1.034 chamadas custou 442 M tokens sozinha, 12,8% do gasto de 20 dias; as 12 maiores
somaram 73% de tudo. É por isso que a regra 2 vale tanto quanto a 1, e é por isso que as duas vêm
antes de qualquer poda de arquivo: cortar 10 KB de um `.md` não compensa uma sessão que não termina.

**O regime mudou em 07/10/2026.** Com os limites mecânicos (auto-compact perto de 200k, saída de
`Bash` cortada em 15000 caracteres, embutidos negados) e a delegação por subagente, o custo por
chamada caiu 2,7× e o contexto médio foi a 70k. Com sessão curta, a conta deixou de ser quase toda
releitura: 36% releitura, 29% gravação e 35% saída, com toda gravação a 1,25×; cobrando a gravação
de cache de 1 hora a 2×, como o medidor faz desde então, 22%, 40% e 38%, na linha
`COMPOSICAO DO CUSTO`. Três achados, que reescreveram a regra 7 e encurtaram o resto:

- **O preâmbulo virou a peça maior:** 45,7k na primeira chamada da sessão principal (mediana, linha
  `PREAMBULO`), pago em toda chamada e gravado de novo em toda sessão e em todo subagente. Daí o
  `CLAUDE.md` só com o que muda decisão: de 18 para 13 KB, ~1,4k tokens a menos por chamada, em
  todo agente.
- **A saída é quase toda raciocínio:** na sessão principal, 8,5M tokens gravados contra 2,5M
  escritos. A alavanca é o esforço (`roteamento.md`, "Esforço de raciocínio"), não o tamanho da
  resposta.
- **O transcript de subagente grava o `usage` parcial do streaming:** no modelo médio, 4,4k tokens
  de saída gravados contra ~69k escritos. O medidor conta a saída de cada resposta pelo maior entre
  o gravado e o escrito, a 3,6 caracteres por token, e a linha `SAIDA` separa a saída por agente
  e diz em quantas respostas valeu esse piso, que não inclui o raciocínio do subagente.

---

## O que **não** funciona, e o cache

Os becos já tentados (enxugar o `CLAUDE.md` antes de encurtar as sessões, pedir "seja conciso",
desligar MCP, negar ferramenta embutida) e as travas que mantêm as regras vivas estão na seção 13 da
`DOCUMENTACAO.md` do kit. O cache de contexto (camadas, TTL, o que o quebra, regras de sessão) tem
um capítulo só, "O cache de contexto", na mesma seção: não repetir aqui.
