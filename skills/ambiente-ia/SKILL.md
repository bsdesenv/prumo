---
name: ambiente-ia
description: "Instalar, refazer ou atualizar o ambiente de IA padrão em um projeto: pasta spec/, skills, subagentes, MCPs, travas de commit e memória, nos dois runtimes. Usar quando o usuário pedir para montar, instalar, refazer ou padronizar o ambiente de IA, o contexto ou a spec deste projeto."
---

# Instalar o ambiente de IA padrão

Monta neste projeto a mesma estrutura de contexto que os outros projetos usam: `spec/` como fonte de verdade, pipeline de spec-driven development, skills, subagentes, MCPs, duas travas mecânicas e memória do runtime. Calibrado para **este** projeto, nunca copiado de outro.

## 1. Achar o kit

O procedimento completo está no kit, fora de qualquer repositório. Quem pediu "a partir do projeto prumo" já o achou: é a pasta de onde se leu este arquivo, dois níveis acima de `skills/ambiente-ia/`. Os blocos dos roteiros o acham sozinhos, por esta linha, que todos repetem:

```bash
K=${PRUMO:-$(d=$PWD; while [ "$d" != / ]; do d=$(dirname "$d"); for n in prumo .prumo; do [ -f "$d/$n/COMO-REPLICAR.md" ] && echo "$d/$n" && exit; done; done)}
if [ -z "$K" ] && command -v npx >/dev/null 2>&1; then K=$(npx --yes @bsdesenv/prumo@1.10.0 caminho 2>/dev/null) || K=; fi
[ -n "$K" ] || { echo "kit não achado: clone o prumo na raiz da pasta dos projetos (ou export PRUMO=<caminho do kit>), ou instale o Node para usar o npx"; exit 1; }
```

Ela vale o `PRUMO`, se houver, e senão sobe a partir do projeto até a pasta que tem `prumo/` (ou `.prumo/`) dentro: o kit clonado na raiz da pasta dos projetos. Clonado em outro lugar, o kit vale com `PRUMO=<caminho do kit>` na frente de cada bloco. Sem `PRUMO` e sem clone, o último recurso é o pacote publicado: o bloco roda `npx --yes @bsdesenv/prumo@1.10.0 caminho` e usa a saída, se não vazia, como `K`. A versão é fixa, nunca `@latest`.

Se não achar nem pelo `npx`, **pare e avise**: o usuário clona o kit na raiz da pasta dos projetos (`git clone https://github.com/bsdesenv/prumo.git`), ou instala o Node para usar o npx.

**Não improvise a estrutura de memória.** Um ambiente montado de cabeça fica parecido com o dos outros projetos e diferente no detalhe, que é o pior resultado possível, porque ninguém percebe até doer.

## 2. Decidir qual dos dois procedimentos, ANTES de ler qualquer um

O kit tem dois roteiros, e escolher o errado destrói trabalho. **Rodar isto primeiro, sempre:**

```bash
[ -f spec/produto.md ] && echo "JA TEM AMBIENTE -> ATUALIZAR.md" || echo "NAO TEM -> COMO-REPLICAR.md"
```

| Saída | Roteiro | Por quê |
|---|---|---|
| Não tem | `$K/COMO-REPLICAR.md` | Escreve a `spec/` do zero, entrevistando o usuário. Não há o que perder |
| Já tem | `$K/ATUALIZAR.md` | Traz só as peças de máquina novas e porta o resto à mão, sem tocar no conteúdo do projeto |

**Nunca rodar o `COMO-REPLICAR` num projeto que já tem o ambiente.** Ele copia por cima o `spec-analyze` calibrado para os caminhos daquele projeto, as fixtures com os nomes reais de tabela e de branch, e os arquivos de `spec/` que descrevem aquele produto. Nada disso é versionado, então não há como recuperar. O sintoma não aparece na hora: aparece semanas depois, quando a auditoria passa a reportar `N/A` em tudo.

"Instalar", "refazer" e "padronizar" no pedido do usuário **não** significam que é instalação nova. Quem decide é o teste acima, não a palavra que ele usou.

Escolhido o roteiro, ler o arquivo inteiro antes de começar e seguir os passos na ordem. O topo dos dois traz o kit em dia e confere a máquina (`conferir-maquina.sh`): se o pull trouxe commit, releia o roteiro; se faltar requisito, pare e diga ao usuário o que instalar.

**O kit é lido de fora, nunca copiado para dentro do projeto.** O que fica aqui é só o resultado.

## 2B. Se for atualização

O `ATUALIZAR.md` separa o que é **cópia direta** (substitui sem pensar) do que é **instância** (nunca se sobrescreve, a novidade entra por edição pontual). A tabela está lá; o que não pode ser esquecido aqui:

- **Backup antes de tudo**, no passo 1 do roteiro. É o único caminho de volta.
- **Conferir se a seção já existe antes de acrescentar.** Projeto atualizado duas vezes não pode ganhar a mesma seção duplicada.
- **A doc do ambiente é sempre o último passo**, porque ela descreve o que passou a existir.

## 3. Cinco coisas que o kit exige e o agente costuma pular

**O projeto manda na estrutura; o kit se acomoda a ela.** O mesmo kit instala em SPA de componentes, em template server-side, em qualquer versão do framework de backend e em projeto sem front nenhum. Estrutura de pastas, convenção de nome e jeito de fazer são os **daqui** — `app/` ou `application/`, `src/` ou `assets/js/`, doc em `docs/` ou dentro do produto. Fora de `spec/`, `.claude/` e `docs/plans/`, que são o contrato do próprio ambiente, nenhum caminho do kit é obrigatório: o que muda é o preenchimento das lacunas. Se parecer que o projeto é que deveria se mexer para caber no kit, a leitura está invertida. A estrutura se reconhece por busca no projeto onde veio a ordem, e nunca pela de outro projeto da mesma pasta nem pela mais comum: instala-se o que é pertinente à arquitetura encontrada.

**Peça sem alvo real não se instala.** Verificador que não tem o que verificar, skill que descreve procedimento impossível, checagem de auditoria sobre pasta inexistente: os três não reprovam nada e dão sensação de cobertura, que é pior que a ausência declarada. A tabela "Que peça entra, e por qual sinal" (passo 6 do `COMO-REPLICAR.md`) é o critério, e vale igual na atualização. Não instalado é `N/A` dito em três palavras, não peça vazia.

**Confirmar o stack antes de escrever qualquer regra.** Herdar de outro projeto a restrição de um banco que este nem usa transforma a regra em ruído, e ruído ensina todo mundo a ignorar o arquivo inteiro.

**Se já existe instrução de agente, ela é a fonte principal, não obstáculo.** É o Passo 1B. O código diz o que o sistema faz; só o arquivo antigo diz por que uma regra existe e o que já deu errado. Descartar isso e reler o código é jogar fora anos de decisão.

**Nada é apagado antes da verificação final passar.** Material de IA não é versionado, então não há histórico para recuperar. Backup fora do repositório primeiro.

## 4. Fechar

Ao final, relatar o que foi instalado, o que ficou pendente do usuário (só o que pede decisão dele: o que escreve em `.git/` o agente roda, com a aprovação) e onde está o backup do material antigo. Depois rodar a skill `spec-analyze` recém-instalada: a primeira execução dela é o teste de que a `spec/` nasceu batendo com o código.
