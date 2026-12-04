# Escolha de modelos por harness: o instalador pergunta, e cada runtime aceita o que sabe

> 28/11/2026 · kit `prumo` · status: concluído em 03/12/2026, na v1.3.0 (`instalador/modelos.py`; CHANGELOG.md, v1.3.0, "Como você quer instalar?")
> Relacionado: [ajustes de engenharia](281126-ajustes-de-engenharia.md), item B5 (instâncias não se atualizam), e a regra de que peça nova entra no instalador no mesmo commit ([LEIA-ME](../LEIA-ME.md), "Ao alterar o kit").
> Pronto quando: o instalador pergunta o modelo de cada papel em cada harness habilitado, valida o que pode validar, grava o que respondeu, e a instalação prova que o que foi gravado é o que foi respondido.

## 1. A pergunta do dono, respondida

**Qual é o agente principal?**

- **Claude Code:** a sessão. É o modelo que o dev escolhe dentro do Claude Code. O kit não o fixa: `claude/settings.json` não tem chave `model`. O kit só recomenda que a sessão seja o degrau forte, que planeja e delega.
- **opencode:** também a sessão, mas o kit grava o modelo. É a chave `model` do `opencode.json`, hoje o placeholder `<MODELO_MEDIO>`. A `small_model` recebe `<MODELO_LEVE>`.

**Quais são os subagentes?** Os papéis são fixos. O kit os nomeia, e os hooks e a trava dependem dos nomes:

| Papel | Degrau | Claude Code | opencode | Quando é usado |
|---|---|---|---|---|
| `mecanico` | leve | agente `mecanico` | agente `mecanico` | tarefa já desenhada, em qualquer número de arquivos |
| `pleno` | médio | agente `pleno` | agente `pleno` | o que resta decidir, nomeado na linha `Decidir:` |
| `navegador` | leve | agente, só com MCP de navegador | agente, só com MCP de navegador | roteiro de tela |
| leitura | leve | agente `levantamento` | subagente `explore`, declarado no `opencode.json` | busca e contagem, sem editar |
| `review` | revisão | gerado pelo `instalar-review.sh` | idem | auditoria do diff, só leitura |

**Qual modelo cada um usa?** Hoje ninguém pergunta. Os modelos são placeholders (`<MODELO_LEVE>`, `<MODELO_MEDIO>`, `<MODELO_PLENO>`) nos frontmatters e no `opencode.json`. Quem os preenche é a IA que conduz a instalação, a partir do item 10 da entrevista do `COMO-REPLICAR.md` ("modelos disponíveis em cada runtime"). Então:

- o `instalar.py` não pergunta modelo: o catálogo tem só runtimes e opcionais;
- a resposta fica em texto livre, na conversa, e não no `kit.json`, que é onde o instalador guarda as respostas;
- nada valida o nome do modelo;
- reconfigurar não reescreve esses arquivos, porque são instâncias (item B5).

## 2. O que acontece com um dev que usa opencode com Gemini

**Funciona:**

- A trava do pleno não depende de modelo. Ela lê só os nomes de papel e remove `model` e `effort` do disparo (`claude/hooks/trava-pleno.py`, linha 63). No OpenCode, roda pelo mesmo caminho, via o plugin `safety-net.js`.
- O `opencode models` lista os modelos disponíveis na própria máquina, no formato `provider/modelo`. Isso permite validar o nome antes de gravar. Testado aqui: a lista veio com provedores como `opencode-go/...`.

**Não funciona, ou não está garantido:**

- **Custo.** `claude/precos.json` tem só modelos Claude (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` e as versões anteriores). Um modelo Gemini não tem preço, e o medidor não tem o que medir.
- **Medição e avisos.** O medidor (`claude/medir-consumo.py`, 1053 linhas), o `statusline` e os avisos de consumo leem transcrição do Claude Code. O lado do OpenCode tem só `safety-net.js`. Ou seja, no OpenCode não há aviso de pausa, de contexto nem de custo.
- **Validação.** Nada impede `gemini-x` inexistente, nem um `mecanico` mais forte que o `pleno`.
- **Papel de navegador.** Depende de um MCP de navegador que o projeto precise ter.

Conclusão: o desenho dos papéis aguenta outro provedor. O que não aguenta é a ausência de preço, de medição e de validação, e isso precisa ser dito ao dev na instalação, e não descoberto depois.

## 3. Recomendação

**O que perguntar, por harness habilitado:**

1. **Modelo da sessão principal.** No Claude Code, o kit só registra e recomenda, porque não controla a sessão. No OpenCode, grava em `model`.
2. **Modelo leve:** `mecanico`, `navegador` e a leitura (`levantamento` ou `explore`).
3. **Modelo médio ou pleno:** `pleno`. No OpenCode, também o `explore`, se o dev quiser outro modelo para ele.
4. **Review:** segue o degrau de revisão do kit, salvo resposta em contrário.

**Nome de papel não se pergunta.** O dev não renomeia `pleno` nem `mecanico`. Os hooks dependem dos nomes.

**Validação:**

- *Claude Code:* aliases `haiku`, `sonnet` e `opus`, ou um id completo que conste em `precos.json`.
- *opencode:* o id tem de aparecer em `opencode models`. Se não aparecer, recusar e mostrar a lista.

**Avisos, sem bloquear (só o que o kit consegue provar):**

- **degrau invertido no Claude:** a escada está no próprio nome — alias, ou id `claude-<tier>-...` —, com `haiku` < `sonnet` < `opus`. O leve em tier acima do pleno vira linha `aviso:`, com o comando de correção;
- **degraus fundidos:** o mesmo id no leve e no pleno, em qualquer runtime — o mecanico paga preço de pleno em tarefa trivial;
- **modelo sem preço:** `SEM PRECO` no medidor e `US$ ?` no rodapé; os preços são da IA, por último, buscados na página do provedor (M3).

O que o kit **não** avisa, com o motivo: **força entre provedores** (opencode) — sem tabela de força, aviso sem prova mente, e a tabela envelhece no primeiro lançamento de modelo; quem decide é o dev, com as respostas lado a lado no resumo. **`navegador` sem MCP de navegador** — a checagem de estado é ambígua (o projeto pode usar outro MCP de navegador que não o do kit, e o aviso viraria falso positivo); a pendência da skill de QA já existe e a linha do `.mcp.json` no roteiro cobre o resto.

**Gravação feita pelo instalador, nunca pela IA:**

- as respostas no `kit.json` (bloco `modelos`), para reconfigurar depois;
- as lacunas dos agentes e do `opencode.json`.

Assim, a pergunta e a gravação entram no mesmo commit, como o `LEIA-ME.md` pede para qualquer peça nova. **A tabela de `roteamento.md` o instalador não preenche:** o arquivo é instância que a IA escreve nos passos 3 a 5, antes da instalação existir — não há como o instalador gravar o que nasceu antes dele. Ela escreve a tabela a partir das MESMAS respostas do usuário (pergunta no passo 4, flags no passo 6), registradas no bloco `modelos`; o roteiro amarra os dois lados.

**Mudança depois da instalação:** depende do item B5. Hoje instância não se atualiza. Sem B5, trocar o modelo exige reinstalar ou editar à mão, e a pergunta vira "decidiu uma vez".

## 4. Decisões do dono

- **M1. A sessão principal entra na pergunta?** **Sim (dono).** No Claude Code o kit só registra: quem escolhe é o dev no `/model`. No OpenCode, grava no `model` do `opencode.json`, com o `explore` seguindo o principal.
- **M2. Id de opencode que não aparece em `opencode models`: bloquear.** **Decidido pelo dono:** tem de estar na lista, caso contrário a API não está configurada. O terminal repete com a dica; a flag sai 2 mostrando a lista. Sem lista (`opencode` não responde nesta máquina), a pergunta nem sai e o papel fica pendente.
- **M3. Provedor sem preço (Gemini e outros): aceitar.** O medidor trata modelo sem preço como `SEM PRECO` e o rodapé mostra `US$ ?`, sem custo zero silencioso. Quem busca os preços é a IA, por último, na página do provedor, para os modelos registrados no bloco `modelos` do `kit.json`, e escreve o `.claude/precos.json` do projeto (o roteiro, passo 6 da tabela de lacunas, diz isso).
- **M4. Mudar modelo depois da instalação:** a etapa `modelos` é o caminho, e dispensa o B5 para este campo: `prumo instalar --etapa modelos --modelo HARNESS:PAPEL=ID` regrava o `model` por cima, porque a gravação é do instalador e não atualização de instância. O B5 continua em aberto para o resto do corpo da instância.

## 5. Passos, se aprovado

1. Catálogo de modelos por harness: aliases e `precos.json` para o Claude; `opencode models`, lido na hora da instalação, para o OpenCode.
2. Perguntas `modelo:principal`, `modelo:leve` e `modelo:pleno`, por harness, com as flags `--modelo` e a resposta no `kit.json`.
3. Preenchimento determinístico das lacunas, no mesmo commit da pergunta.
4. Avisos de preço e de degrau.
5. Testes: id válido gravado no lugar certo; id inexistente recusado com a lista; `grep MODELO_` sem resultado depois da instalação; Claude com o padrão; reconfigurar (depois do B5).

**Prova:** a instalação com `--modelo` grava exatamente a resposta, e o `grep` de placeholder de modelo volta vazio.

## 6. O que não foi verificado

- Não testei uma sessão real de opencode com Gemini. A validação de id foi pela lista local (`opencode models`), que depende dos provedores configurados nesta máquina.
- Não conferi se existe um provedor Google na lista; a que apareceu tem `opencode-go/gemini-4-argon`, e não assumi o prefixo.
- Não medi se o `pleno` com modelo menos forte degrada a qualidade. Isso é o que o avaliador (`avaliacao/`) mede, e não foi rodado para esses modelos.

## 7. O que a execução da C3 mostrou

- **O remover precisou aprender a gravação do instalar.** O `model` preenchido fazia a instância divergir do template, e o remover a classificava como "preenchida pelo projeto" e a deixava. Como a gravação é do instalador (o mesmo critério das `adaptadas`), o remover agora a reconhece: a instância que difere do template só pelo que o kit grava — o que o `kit.json` registra, mais o padrão que ele aplica (`haiku` no leve e `sonnet` no pleno do Claude) — é do kit e sai com o remover; o que o projeto escrever além disso fica.
- **O padrão do Claude não se grava no `kit.json`, mas se reconhece no remover.** A regra "padrão aplicado não vai ao kit.json" ficou; o remover reconstrói com o padrão para reconhecer a própria gravação.
- **A suíte do pty andou junto:** as perguntas de modelo entram no fluxo do terminal de verdade (seletor com setas; linha validada só no pipe/CI), com `PRUMO_OPENCODE` falso para a prova ser determinística em qualquer máquina. O pty de confirmação prova que a escolha chega ao arquivo.
- **O roteiro andou junto:** a chamada do passo 6 leva `--etapa modelos`, a tabela de lacunas não cobra mais o que o instalador preenche, e o `precos.json` é da IA, com os preços buscados na web (M3).
- **A prova da seção 5 saiu:** instalar com todos os papéis respondidos deixa o `grep MODELO_` vazio, o `kit.json` guarda só o que veio de flag e terminal, e a segunda rodada com as mesmas respostas não escreve nada. A suíte inteira ficou verde nas duas versões de Python do CI (3.12 e 3.8), com as contagens das provas só a subir nos harnesses tocados.
- **Os avisos saíram como a seção 3 emenda pede, e só ela:** `modelos.avisos()` é pura e devolve as frases; o instalar imprime depois do resumo e no `--simular`. Inversão de degrau no Claude, lida do próprio nome (alias ou id `claude-<tier>-...`), e degraus fundidos (o mesmo id no leve e no pleno). Entre provedores o kit não avisa o que não sabe, e o `navegador` sem MCP fica por conta da pendência da skill de QA e da linha do `.mcp.json` no roteiro — os dois motivos estão na seção 3.
- **O `roteamento.md` saiu da lista de gravação do instalador** (emenda da seção 3): a tabela é da IA, escrita nos passos 3 a 5 a partir das mesmas respostas do usuário; o `kit.json` é o registro único e o roteiro amarra os dois lados.
