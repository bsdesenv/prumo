# Plano 5: spec no git, a porta de entrada e o segundo dev

> 19/11/2026 · kit `prumo` · status: proposto em 04/12/2026, o `atualizar.py` não tem a opção `--porta` (conferido em 04/12/2026)
> Plano 5 de 5 do [programa](191126-programa-kit-compartilhavel.md). Antecipa da F4 o pacote de
> partida e o modo time da [seção 4.6 do programa revisado](121126-programa-revisado.md). Pronto
> quando: a porta (instalar, atualizar ou entrar) se decide por diagnóstico; quem chega sem a spec
> nunca cria uma segunda spec sem saber; a instalação pergunta o que vai ao git, com a recomendação;
> nenhum modo deixa passar dado de máquina, dado pessoal do ambiente, dado que conflita entre devs ou
> chave; e um piloto com um ou dois devs do grupo passou. Versão: v1.7.0.

## 1. Onde está hoje

- **A porta se decide por um teste só,** `[ -f spec/produto.md ]`, na skill gatilho. Quem chega a um
  projeto cuja spec está só na máquina de um colega cai na instalação e cria uma segunda spec,
  diferente da dele, sem nada que avise.
- O Passo 2 do `COMO-REPLICAR` diz, como regra, que a `spec/` não é versionada, e a instalação não
  pergunta.
- O `pre-commit` barra `spec/`, `.claude/`, `.opencode/`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json`,
  `opencode.json` e `docs/` (`hooks/pre-commit:29-38`). Para versionar, o projeto edita o
  `pre-commit`, que vira instância: é o fork de peça do kit que a regra do kit proíbe.
- **Quem chega com a spec também não tem caminho.** Clonando um projeto com a spec no git, cai no
  `ATUALIZAR`, feito para quem já tem o ambiente. O `atualizar.py` traz só as cópias diretas. As peças
  calibradas que moram em `.claude/` (a auditoria `spec-analyze`, a skill de inventário, as fixtures
  do `safety-net` com os nomes reais e os agentes) não vêm do git e teriam de ser refeitas, cada dev
  com a sua calibração.
- **Dado de um dev só mora no projeto:**
  - a linha de base de consumo, `.claude/consumo-baseline.json` (`claude/medir-consumo.py:48`);
  - o log do `safety-net`, `.claude/hooks/safety-net.log` (`claude/hooks/safety-net.sh:12`);
  - as permissões pessoais, `.claude/settings.local.json`;
  - os pareceres da skill `consumo`, gravados no `docs/plans/` do projeto (`spec/consumo/SKILL.md:15`
    e `:26`): com `docs/plans/` no git, a medição de um dev iria para o repositório de todos e
    conflitaria com a do outro.
- **Caminho de máquina em arquivo de projeto:** o `.mcp.json` e o `opencode.json` levam o caminho
  absoluto do `artisan` (`mcp/mcp.json` e `mcp/opencode.json`).
- **O que já serve:** o `spec-acompanha` exige a spec no mesmo commit quando ela está no git (decide
  pelo `git ls-files`), e a checagem 6B do `spec-analyze` confere o que a spec diz sobre o git.

## 2. Decisões

1. **A porta se decide por diagnóstico.** `python3 "$K/atualizar.py" --porta` responde uma de três,
   com o motivo em linguagem simples. O roteador (o arquivo da skill gatilho, que desde o plano 2 fica
   no kit) e o topo dos dois roteiros passam a usá-lo no lugar do teste de hoje:

   | Resposta | Quando | Roteiro |
   |---|---|---|
   | `instalar` | Não há `spec/produto.md` | `COMO-REPLICAR`, depois da pergunta da decisão 2 |
   | `entrar` | Há a spec, mas falta a este clone o que faz o ambiente rodar aqui: a configuração do runtime, o `core.hooksPath` ou a memória desta máquina | A seção nova do `ATUALIZAR`, para quem chega |
   | `atualizar` | Há a spec e o ambiente desta máquina | `ATUALIZAR` |

2. **Antes de instalar, a pergunta que evita a segunda spec.** Na resposta `instalar`, antes de
   qualquer outra coisa, o agente pergunta se alguém já usa o kit neste projeto com a spec fora do
   git. Se sim, não instala do zero: a pessoa pede ao colega o pacote de partida, extrai na raiz e
   roda o diagnóstico de novo, que passa a dar `entrar`. Sem o pacote, ela escolhe sabendo: instalar
   do zero, e nasce outra spec, ou esperar. A mesma pergunta abre o Passo 1 do `COMO-REPLICAR`, para
   quem chega a ele sem passar pelo roteador.
3. **Três modos de versionamento, com a resposta no `kit.json` (`"git"`):**

   | Modo | O que vai ao git | Quando |
   |---|---|---|
   | `nada` | Nenhum material de IA | O repositório não aceita, como no cliente que não autorizou |
   | `spec` | `spec/`, `docs/plans/` e `AGENTS.md` | O repositório aceita documentação, mas não configuração de ferramenta |
   | `ambiente` | O do `spec`, mais `CLAUDE.md`, `.claude/` e `.opencode/`, menos a lista "nunca" | O repositório aceita tudo |

4. **A pergunta do modo entra no Passo 4**, junto da de runtimes que a F2 pôs lá, com a recomendação
   escrita assim: "Com mais de um dev no repositório, versionar é altamente recomendado: `ambiente`,
   ou `spec` se o repositório não aceita configuração de ferramenta. Sozinho, é recomendado para quem
   trabalha com branches." Sem resposta, vale `nada`, que é o comportamento de hoje.
5. **Lista "nunca", em todo modo, sem escape:** `.claude/settings.local.json`;
   `.claude/consumo-baseline.json`; todo `*.log`; `.opencode/node_modules/`; `.env*` (o exemplo sem
   segredo passa pela lista de exceção); arquivo de chave (`*.pem`, `*.key`, `id_rsa*` e `*.p12`); os
   backups do kit; os pareceres de consumo; e o `.mcp.json` e o `opencode.json` enquanto levarem
   caminho de máquina. A lista nasce do inventário do que cada peça do kit grava dentro do projeto, e o
   harness confere cada item.
6. **O `pre-commit` lê o modo do `kit.json`** e volta a ser cópia direta em todo projeto. A lista de
   exceção (`VERSIONAR_APESAR`) também passa ao `kit.json`, como instância que a peça lê. Sem
   `kit.json` legível, vale `nada`, o mais estrito, e a mensagem diz por quê.
7. **Os pareceres de consumo saem do `docs/plans/`** para `docs/consumo/`, com índice próprio, fora do
   git em todo modo. A skill `consumo` e o `aviso-consumo.py` leem e gravam lá.
8. **MCP sem caminho de máquina, se a fonte confirmar.** Se o `.mcp.json` e o `opencode.json` aceitarem
   caminho relativo ou variável no comando do servidor, os templates deixam o caminho absoluto, e os
   dois arquivos vão ao git no modo `ambiente`. Se não aceitarem, ficam na lista "nunca", e quem chega
   os gera do template.
9. **O ignore de cada modo é impresso pelo roteiro,** que continua sem escrever no `.gitignore` nem em
   `.git/` por conta própria. Nos modos `spec` e `ambiente`, `docs/` segue fora, menos `docs/plans/`.
10. **O `backup.sh` deriva do modo o que guardar** (o que não está no git), deixa de ser instância e
    ganha `--pacote`: o pacote de partida para outro dev, sem a lista "nunca". No modo `nada`, o
    pacote traz também a spec.
11. **Quem chega, em qualquer modo:**
    - clona o kit na raiz da pasta dos projetos, uma vez por máquina (plano 2, decisão 3);
    - no modo `spec` ou `nada`, extrai na raiz do projeto o pacote do colega;
    - pede ao agente o ambiente de IA do projeto: o diagnóstico dá `entrar`, e o `atualizar.py` gera o
      que é de máquina (o MCP a partir do template e a memória do runtime), e o agente roda, com a
      aprovação do usuário, os comandos que escrevem em `.git/` (`git config core.hooksPath`,
      `push.followTags` se o projeto versiona pelo commit) e o `npm install` (plano 2, decisão 3).
      Rodados os comandos, o diagnóstico passa a dar `atualizar`.
12. **Nos modos com git, atualizar o kit é uma mudança do projeto:** um dev atualiza e commita, e os
    outros recebem pelo merge. O `kit.json` registra a versão de todos.
13. **Projeto com o `pre-commit` editado,** que é a instância de hoje: o `atualizar.py` infere o modo
    pelo que saiu do `NAO_VERSIONAR`, grava no `kit.json` e devolve a cópia direta. Sem inferência
    segura, lista para a mão.

## 3. Entregas

| # | Entrega | Prova |
|---|---|---|
| 1 | Conferência na fonte: caminho relativo ou variável no comando de MCP do `.mcp.json` e do `opencode.json` | Citação, com link, na seção Fontes |
| 2 | Inventário do que cada peça grava dentro do projeto, que vira a lista "nunca" | Tabela neste plano, com um caso no harness da entrega 5 para cada linha |
| 3 | Diagnóstico da porta (`--porta`), o roteador e o topo dos dois roteiros usando-o, e a pergunta da decisão 2 no roteador e no Passo 1 do `COMO-REPLICAR` | `atualizar.test.py` com um projeto de fixture em cada estado: sem spec dá `instalar`; spec sem o ambiente desta máquina dá `entrar`; tudo presente dá `atualizar`. Leitura da pergunta nos dois lugares |
| 4 | Modo no `kit.json`, pergunta no Passo 4 e Passo 2 reescrito com os três modos e o ignore de cada um | `atualizar.test.py` com cada modo |
| 5 | `pre-commit` pelo modo, com a lista "nunca" e o modo estrito sem `kit.json` | `versionamento.test.sh`: cada modo contra um arquivo da spec, um de `.claude/agents/`, o `settings.local.json`, um `.env`, um `.log`, a linha de base e um arquivo de chave; `kit.json` ilegível cai no `nada` |
| 6 | Pareceres em `docs/consumo/` | `aviso-consumo.test.py` e um caso da skill achando o parecer anterior no lugar novo |
| 7 | MCP sem caminho de máquina, se a entrega 1 confirmar | O servidor sobe a partir do arquivo versionado, num clone em outro caminho |
| 8 | `backup.sh` pelo modo, como cópia direta, e o `--pacote` | `tar -tzf` do pacote sem nenhum item da lista "nunca"; no modo `nada`, com a spec |
| 9 | A porta de entrada no `atualizar.py` e no `ATUALIZAR` | Cenário novo no experimento do CI, para cada modo: clone só com o que está no git, pacote extraído quando o modo pede, diagnóstico `entrar`, `atualizar.py`, comandos impressos rodados, diagnóstico `atualizar` e todos os harnesses verdes; o `spec-acompanha` exigindo a spec no mesmo commit |
| 10 | Inferência do modo no `pre-commit` editado | `atualizar.test.py`: `NAO_VERSIONAR` sem `spec/` vira `spec`; sem `.claude/`, vira `ambiente`; edição que não se encaixa fica para a mão |
| 11 | Checagem 6B do `spec-analyze` nos três modos | Rodada no projeto da prova |
| 12 | Doc: no README, as três portas com o diagnóstico, "spec no git" com a pergunta e "entrar num projeto que já usa o kit" completo; na DOCUMENTACAO, "vários devs" com o como | A prova do dev novo, repetida nas três portas: instalar num projeto sem spec, atualizar e entrar com e sem a spec no git |
| 13 | Piloto: um ou dois devs do grupo, num projeto deles, seguindo só o README, no modo `ambiente` | O que travou e o que mudou por causa disso, numa nota datada neste plano |
| 14 | Versão v1.7.0 | `sh testar.sh` e CI verdes |

### Como cada mudança chega ao projeto

| Mudança | Instalação (projeto sem spec) | Atualização | Entrada (quem chega) |
|---|---|---|---|
| Diagnóstico da porta e a pergunta do colega | Mandam para o `COMO-REPLICAR` só depois da pergunta | Mandam para o `ATUALIZAR` | Mandam para a seção de quem chega |
| Modo no `kit.json` | Pergunta no Passo 4 | O `ATUALIZAR` pergunta uma vez (sem resposta, `nada`); com o `pre-commit` editado, a inferência da decisão 13 | Vem no `kit.json` versionado (modos `spec` e `ambiente`) ou no pacote (`nada`) |
| `pre-commit` pelo modo | Cópia direta, no Passo 6 | Cópia direta, pelo `atualizar.py` | Vem pelo git nos modos com git; senão, pelo `atualizar.py` |
| Pareceres em `docs/consumo/` | A skill nova já grava lá | O `ATUALIZAR` move os antigos | Não se aplica: parecer é de cada dev |
| MCP sem caminho de máquina | Template novo | O `ATUALIZAR` troca o caminho absoluto pelo relativo, se a fonte confirmar | Vem pelo git no modo `ambiente`; senão, o `atualizar.py` gera do template |
| `backup.sh` pelo modo, com `--pacote` | Cópia direta, no Passo 6 | O `atualizar.py` troca a instância antiga pela cópia direta, e o `ATUALIZAR` confere o que ela guardava | É o que o colega gera para quem chega |
| Checagem 6B nos três modos | Template novo | O `ATUALIZAR` porta a checagem, sem tocar nos comandos do projeto | Vem com o `.claude/` no modo `ambiente`; nos outros, no pacote |

## 4. Ordem

As entregas 1 e 2 vêm primeiro, porque decidem a lista "nunca" e o destino dos arquivos de MCP. Depois
a 3, que decide a porta; 4 e 5; 6, 7 e 8 juntas; 9 e 10; 11 e 12. O piloto (13) roda no main antes da
tag, para o que travar entrar na versão (14).

## 5. Fora do escopo

- O resto da F4: frentes, cartões, rastreador e a lista do que chegou de outros devs.
- Manter specs separadas em sincronia no modo `nada`, além do pacote de partida: é a F4.
- Varredura de segredo no conteúdo dos arquivos; a lista "nunca" é por nome de arquivo. Uma
  ferramenta de varredura pode entrar pelo `pre-commit.d` do plano 2, por escolha do projeto.

## 6. Riscos

- **Arquivo pessoal fora da lista "nunca".** A lista nasce do inventário, e o harness tem um caso por
  item. Peça nova do kit que grave no projeto entra no inventário no mesmo commit.
- **Pessoa que responde "não" à pergunta do colega sem saber.** A pergunta diz o que acontece (nasce
  outra spec), e o `spec-analyze` da primeira rodada mostra a spec nova; o resto é combinado entre
  as pessoas.
- **Conflito de merge na spec.** É o fluxo normal de código, e o `spec-acompanha` obriga a spec a
  andar junto com o código que ela descreve.
- **Projeto que muda de modo.** Ao sair do git, o arquivo já rastreado continua rastreado: o roteiro
  manda `git rm --cached` e avisa que isso o remove para todos, a armadilha que o Passo 2 já descreve.

## 7. Rollback

- Kit: `git revert` dos commits.
- Projeto: o modo volta a `nada` no `kit.json`, e o `pre-commit` volta a barrar tudo.

## 8. Remoção definitiva

A inferência do modo a partir do `pre-commit` editado sai quando nenhum projeto ativo tiver essa
instância, com nota no CHANGELOG da versão que a remover.

## Fontes

A preencher na entrega 1:

- MCP no Claude Code: https://code.claude.com/docs/en/mcp
- Configuração do OpenCode: https://opencode.ai/docs/config/
