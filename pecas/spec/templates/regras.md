# Regras invioláveis

> O que **não** pode ser violado, e o porquê. Violar isso quebra produção, vaza dado ou some com dado.
> Se uma tarefa exigir violar algo daqui, PARE e pergunte. Não decida sozinho.

Só entra aqui o que tem consequência grave e irreversível. Preferência de estilo não é regra inviolável: isso vai para `convencoes.md`.

---

## R-001 — <Título curto e imperativo>

<O que é proibido, em uma ou duas frases.>

**Por quê:** <a consequência concreta de violar. Sem isso, a regra vira burocracia e alguém vai contorná-la.>

**Como fazer em vez disso:** <o caminho correto.>

---

## R-002 — <Título>

<...>

---

## Modelo sugerido de regras que quase todo projeto tem

Apagar as que não se aplicam.

| Tema | Pergunta que a regra responde |
|---|---|
| Schema e migration | Quem pode alterar a estrutura do banco, e por qual caminho |
| Limitações da versão do banco | Que sintaxe derruba a query em produção |
| Autorização | Quais camadas de checagem existem, e se alguma pode ser pulada |
| Dado sensível | O que nunca pode ser gerado, **e o que nunca pode ser lido para log, teste ou contexto** |
| Remoção de dado | Ver abaixo. Quase sempre necessária, e quase sempre esquecida |
| Arquivos intocáveis | O que o agente nunca abre. Se já houver bloqueio executável, apontar para ele em vez de reescrever a lista. No kit, são os `Read(...)` do `permissions.deny`, que o `safety-net` estende ao Bash e ao OpenCode, inclusive ao `git grep` cujo pathspec alcança arquivo rastreado da lista |
| Delegação | A sessão decide e o degrau leve executa: o que o modelo leve resolve vai para ele, o médio faz o padrão, sem esperar pedido a cada tarefa |

### Delegação: a sessão decide, o degrau leve executa

> Texto da regra, para adaptar: no Claude Code a sessão decide, orquestra e conversa; o que o modelo leve pode fazer, ele faz; o que o modelo médio pode fazer, é delegado a ele. Delegar é pedido permanente do usuário, não se espera que ele peça a cada tarefa. O degrau de cada trabalho, e a única exceção (escrever o prompt custa mais que fazer), estão em `spec/roteamento.md`, "Quem executa". Os subagentes embutidos `Explore`, `Plan`, `general-purpose` e `claude` herdam o modelo da sessão e ficam negados no `settings.json`. No OpenCode a sessão roda no modelo médio, desce ao `mecanico` no que é fechado e sobe ao `pleno` no que exige julgamento; tela vai para o `navegador`, só com `take_snapshot`.

**Por quê:** o custo não está no preço do modelo, e sim em reler o contexto grande a cada ida ao servidor. Leitura pesada (tela, varredura, log) feita na sessão principal se paga de novo em toda chamada seguinte. O subagente começa vazio, lê no contexto dele e devolve um resumo. Sem a regra escrita e sem o `deny` dos embutidos, a delegação fica em zero e ninguém percebe: o sintoma é só a fatura.

### Três que escapam em quase todo projeto

**Dado sensível tem duas metades, e a segunda é a que ninguém escreve.** Proibir *gerar* CPF e e-mail reais é o óbvio. A metade esquecida é proibir *ler*: o banco de desenvolvimento costuma ter dado real de gente, e teste que lê linha real põe dado pessoal na saída do teste, no log e no contexto do agente, que sai da máquina. O vazamento não vem de um `echo` deliberado, vem da asserção que falha e imprime o valor recebido, ou do `dd()` deixado na depuração. Escrever a regra nas duas direções.

**Remoção de dado precisa de regra própria se o banco de desenvolvimento for compartilhado ou povoado com dado real.** O texto que funciona é absoluto, porque qualquer ressalva vira brecha:

> Nunca remover dado nem estrutura, com `WHERE` ou sem, em teste ou fora dele, por SQL, por ORM ou por script: `DELETE`, `TRUNCATE`, `DROP`, `ALTER ... DROP`, `RENAME`, `->delete()`, `->forceDelete()`, `->truncate()`, `Schema::drop*`. Ação legítima é do humano, à mão.

Duas consequências que vale explicitar junto:

- **Em teste, isolamento é transação com rollback, nunca limpeza.** `DatabaseTransactions`, jamais `RefreshDatabase`, que roda `migrate`. Teste que só funcionaria apagando algo não é escrito.
- **Em Oracle, DDL faz COMMIT implícito**, antes e depois de si. Um `TRUNCATE` dentro de uma transação comita tudo que veio antes e o rollback vira no-op. Outros bancos têm armadilha equivalente: conferir a do banco deste projeto antes de confiar no rollback.

O `safety-net.sh` instalado pelo kit já barra todos esses comandos, sem escape. A regra escrita existe para a pessoa entender **por que** foi barrada.

**Trava sem fixture não é trava, e essa regra também precisa estar escrita.** Toda regra nova de bloqueio entra no `safety-net.sh` **com fixture** em `safety-net.fixtures.txt`, e os dois harnesses têm de sair com zero falhas. Vale igual para verificador estático (`spec/_fontes/verificar-*.sh`): fixture nos dois sentidos, `reprova-*` e `passa-*`, rodada por `verificar.test.sh`; o portão de entrega, que só encadeia etapas, tem harness próprio (`verificar-entrega.test.sh`). Fixture que falha aponta defeito na trava: corrige-se a trava, nunca a fixture. Fixture leva o nome real do projeto, de tabela, branch e container, e não se troca por um que a trava pega. A exceção é o bloco `{REPO}` do `safety-net.fixtures.txt`: o harness cria o repositório com os nomes da fixture, que por isso não são do projeto e se copiam como vieram.

**Por quê:** regra que não dispara é pior que regra ausente, porque parece cobertura. E régua que só testa o que pega vira alarme falso, é desligada no primeiro dia corrido, e ninguém lembra de religar. O atalho de mexer na fixture já aconteceu: a regra do `RENAME` só aceitava letra e `_` no nome, uma tabela real com dígito no nome (no molde `tb_mod1_tabela`) passava sem bloqueio, e o subagente tirou o dígito da fixture até o teste passar. A falha só apareceu porque outro agente comparou a fixture com o nome real.
