# Convenções de processo: plano, parecer e destino de arquivo

> TEMPLATE. Gravar em `spec/convencoes-processo.md`.
>
> COMO se escreve o que **não** é código: plano, parecer, explicação técnica, e onde cada arquivo
> novo mora. Separado de `convencoes.md` porque só se lê na fase de plano: tarefa de código não
> paga esta leitura, e são umas 50 linhas em toda tarefa que não precisava delas.
>
> Esta é a **dona do critério** que separa `docs/plans/` de `spec/features/`. Os outros lugares
> (o `CLAUDE.md`, a skill `spec`, o índice de planos) apontam para cá e não repetem.

---

## Estilo de plano, parecer e explicação técnica

Seções, uso de tabela, formato de referência de código, e o que é proibido no texto (emoji, travessão, frase de fechamento).

Plano de mudança reversível exige seção **Rollback** e uma **fase de remoção definitiva** do código morto criado, separada do código morto pré-existente.

### Onde grava: os dois artefatos

**Esta seção não é opcional e não se apaga na instanciação.** Sem ela, os dois destinos abaixo existem sem critério que os separe, o `docs/plans/` vence (porque está no arquivo de instrução, que carrega em todo turno) e a `spec/features/` fica vazia para sempre. Foi exatamente o que aconteceu no projeto de origem: 73 planos contra zero features, com a checagem 8 do `spec-analyze` devolvendo N/A por vacuidade desde que foi escrita.

| | `docs/plans/<DDMMAA>-<nome>.md` | `spec/features/<nome-em-kebab>.md` |
|---|---|---|
| O que é | Registro datado do raciocínio de **uma sessão** | Estado vivo de **uma feature** |
| Muda depois de escrito? | Não. É histórico | Sim, até virar `implementada` |
| Ordenação | Cronológica, pela data no nome | Por nome de feature |
| Conteúdo | Problema, dados disponíveis, plano, rollback | US, AC, ASM, Q, grafo T e status |
| Quem cobra | O índice em `docs/plans/README.md` | Checagem 8 do `spec-analyze` e `verificar-plano.sh` |

**A feature é a dona do grafo; o plano não o repete.** O plano conta por que a mudança existe e o
que foi decidido; a lista executável, com dono de arquivo, contrato, etapa e prova, mora em
`spec/features/<nome>.md`, no bloco `plano`. Quando a feature muda depois do plano, o plano não é
reescrito: recebe uma nota datada. Quando as duas divergem, vale a feature. O grafo é validado por
`sh spec/_fontes/verificar-plano.sh` antes de executar.

**Todo plano, parecer e análise vai para `docs/plans/`, sempre, e antes de perguntar se pode executar.** Vale inclusive para o que nunca vira feature: parecer, diagnóstico, auditoria, análise de código morto.

**Tarefa de 3 ou 4 fases ganha também o arquivo em `spec/features/`**, a partir de `spec/_fontes/feature.md`. Os dois se apontam: o plano cita a feature no cabeçalho, a feature cita o plano que a originou.

Ao gravar um plano, acrescentar a linha correspondente ao índice `docs/plans/README.md`.

---

## Onde vai cada arquivo novo

**`docs/` fica inteira fora do git**, ignorada junto com o resto do material de trabalho. É onde vive o que serve ao processo e não ao produto: plano, análise, script de schema, suíte de teste, código morto guardado para consulta.

| Tipo | Destino |
|---|---|
| Plano, parecer, análise | `docs/plans/<DDMMAA>-<nome>.md`. **Sempre**, e antes de perguntar se pode executar. Mais a linha no índice `docs/plans/README.md` |
| Alteração de schema | `docs/sql/<assunto>-<DDMMAA>/`, numerado, rollback por último |
| Suíte de teste exploratório | `docs/testes/<pasta>/` |
| Código removido que ainda pode ser consultado | `docs/mortos/` |
| Spec de feature | `spec/features/<nome-em-kebab>.md` |
| `<demais destinos do stack>` | `<caminho>` |

Arquivo que não se encaixa em nenhuma linha é sinal de que falta uma linha, não de que pode ir em qualquer lugar. Acrescentar aqui antes de criar.
