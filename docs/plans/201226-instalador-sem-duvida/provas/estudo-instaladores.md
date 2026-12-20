Todas as fontes foram lidas no código real (curl dos arquivos raw em main/canary, 20/12/2026), com número de linha. O clig.dev eu citei por seção e frase, porque a página não tem número de linha. Nada foi editado no repositório.

Abreviações de URL (prefixo https://github.com/):
- VITE = vitejs/vite/blob/main/packages/create-vite/src/index.ts
- NEXT = vercel/next.js/blob/canary/packages/create-next-app/ (index.ts e create-app.ts)
- ASTRO = withastro/astro/blob/main/packages/create-astro/src/ (messages.ts e actions/*.ts)
- SHAD = shadcn-ui/ui/blob/main/packages/shadcn/src/commands/init.ts
- CLACK = bombshell-dev/clack/blob/main/packages/prompts/ (README.md e src/*.ts)
- CLIG = https://clig.dev

**15 padrões**
1. Ajuda curta, com exemplo primeiro. CLIG, Help: "Lead with examples"; ajuda concisa = descrição + 1 ou 2 invocações + "pass --help". VITE:48-62: `Usage: create-vite [OPTION]... [DIRECTORY]`.
2. Abertura que se identifica. VITE:484 `create-vite v<versão>`. ASTRO actions/intro.ts:8 `astro  Launch sequence initiated.` CLACK README:20-27 `intro('create-my-app')`.
3. Cada pergunta traz rótulo curto da etapa, o padrão e uma dica. ASTRO actions/dependencies.ts:26-33: label `deps`, "Install dependencies?", hint `recommended`, initial true. actions/git.ts:17: label `git`, "Initialize a new git repository?", hint `optional`.
4. A opção recomendada vem marcada e vem primeiro. ASTRO actions/template.ts:63: `A basic, helpful starter project (recommended)`. NEXT index.ts:367-369: `Yes, use recommended defaults`, com a descrição das escolhas embaixo.
5. Uma pergunta-mãe antes das individuais. NEXT index.ts:360-396: "Would you like to use the recommended Next.js defaults?" (initial 0), com `No, reuse previous settings` e `No, customize settings`. Quem aceita pula todas as outras.
6. Dizer cada mudança de estado, na hora. CLIG, Output: "If you change state, tell the user". VITE:723 `Scaffolding project in <pasta>...`. VITE:449 `Installing dependencies with npm...`. NEXT create-app.ts:161 `Creating a new Next.js app in <pasta>.`. create-app.ts:228 `Installing packages. This might take a couple of minutes.`. create-app.ts:281 `Initialized a git repository.`
7. Spinner com texto de início e de fim. ASTRO index.ts:57-61 `Project initializing...` e `Project initialized!`. ASTRO git.ts:20-22 `Git initializing...` e `Git initialized`. CLACK README:266-272 `Installing via npm` e `Installed via npm`. Em CI ou modo acessível o spinner imprime linhas simples, sem animação (CLACK src/spinner.ts:142-147 e 166).
8. Cancelar é saída limpa e dita. VITE:501 `Operation cancelled`, após cada `isCancel` (517, 552, 583...). CLACK README:30-44 e core/src/utils/settings.ts:54 (`Canceled`). CLIG, Interactivity: "Let the user escape".
9. Erro que traz o conserto. CLIG, Errors: `Can't write to file.txt. You might need to make it writable by running 'chmod +w file.txt'.` NEXT index.ts:196-201: `Please specify the project directory: ... For example: ... Run <cmd> --help to see all options.` SHAD:264-266: `To start over, remove the components.json file and run init again.`
10. Passo manual: a ferramenta para, diz o comando exato e o link. Detalhes na seção própria abaixo (SHAD:368-380).
11. O fim é uma lista curta de comandos copiáveis, em ordem. VITE:779-786: `Done. Now run:` / `cd x` / `npm install` / `npm run dev`. NEXT create-app.ts:306-309: `We suggest that you begin by typing:`. ASTRO messages.ts:105-136: `Enter your project directory using cd ./x`, `Run npm run dev to start the dev server. q + ENTER to stop.`, depois um único link `Stuck? Join us at ...`. SHAD:591: `Project initialization completed. You may now add components.`
12. Confirmar antes de escrever ou sobrescrever, nomeando o alvo. SHAD:705-712: `Write configuration to components.json. Proceed?` SHAD:257-259: `A components.json file already exists. Would you like to overwrite it?` (initial false). VITE:531-549: pasta não vazia vira select `Cancel operation` / `Remove existing files and continue` / `Ignore files and continue`. CLIG, Arguments: "Confirm before doing anything dangerous".
13. Ensaio sem efeito. ASTRO actions/git.ts:28: `--dry-run  Skipping Git initialization`. CLIG: "--dry-run ... describe the changes that would occur".
14. Detectar agente de IA e dizer o comando de uma vez. VITE:487-493: `To create in one go, run: create-vite <DIRECTORY> --no-interactive --template <TEMPLATE>`. NEXT index.ts:344-347 diz que as flags existem para agentes de IA.
15. Mostrar o que foi assumido e como mudar. NEXT index.ts:725-784 imprime `Using defaults for unprovided options:` e, por linha, a flag, o valor e a alternativa. O formato é `--ts` + rótulo + `(use --js for JavaScript)`.

**5 antipadrões**
1. Falar demais: despejar páginas de saída, ou colocar o que importa no meio. CLIG, Philosophy: "dumps pages and pages of debugging output, drowning what's truly important". CLIG, Errors: "Put the most important information at the end". CLIG, Help: a ajuda não deve ficar longa, e os exemplos exaustivos vão para outro lugar.
2. Falar de menos: ficar mudo e parecer travado. CLIG, Philosophy: "saying too little when it hangs for several minutes". CLIG, Output: `cp` não imprime nada, e isso "can make commands appear to be hanging or broken".
3. Exigir prompt ou travar sem terminal. CLIG, Arguments: "Never require a prompt". CLIG, Interactivity: sem TTY, "throw an error telling the user what flag to pass". O código faz isso em VITE:484 (`interactive = argInteractive ?? process.stdin.isTTY`) e NEXT index.ts:244 (`skipPrompt = ciInfo.isCI || opts.yes`).
4. Adivinhar a intenção e agir sem avisar, ou tocar arquivo e rede sem o dev saber. CLIG, Help: "Assuming what they meant can be dangerous, especially if the resulting action modifies state". CLIG, Output: ler ou gravar arquivo que o usuário não passou, ou falar com servidor remoto, "should usually be explicit".
5. Erro que não diz o que fazer, ou que despeja a pilha. CLIG, Errors: "Catch errors and rewrite them for humans", e agrupar erros iguais. O traceback fica em arquivo de log, não na tela.
Nota: nenhuma das fontes condena literalmente "mandar ler a doc". O que elas mostram é o oposto, com a instrução na própria tela e o link só como complemento (SHAD:374-378 `See <url> for more information.`). CLIG, Help: "link to the web version" é adendo, não substituto.

**Próximo passo manual, fora do instalador**
- SHAD:368-380 (Laravel não pode ser criado pela ferramenta). Imprime `Please create a new app with laravel new --react first then run shadcn init.` e `See <url>/docs/installation/laravel for more information.`. Sai com `process.exit(0)`, não como erro. O comando exato vai destacado, a ordem é dita ("first ... then run") e o retorno é o mesmo comando.
- Quando o dev recusa um opcional, a tela diz como fazer depois. ASTRO git.ts:30-33: `git [skip]  You can always run git init manually.` (com `--yes`, o texto é `Sounds good!`).
- Quando o instalador não roda os passos seguintes, o fecho lista os comandos para o dev rodar: VITE:779-786 e NEXT create-app.ts:306-309.
- CLACK `note(mensagem, título)` (src/note.ts:50) é o recurso de caixa com título para um "faça isto agora". Os instaladores acima não o usam para isso (os fechos são texto simples).
- Nenhum dos quatro tem passo de "criar algo num servidor e colar a URL". Só `text` com `validate` (VITE:507-516, devolve `Invalid project name`) mostra como receber um valor digitado. Para a URL do servidor git, o que as fontes sustentam é: pedir o valor com `text` e `validate`, aceitá-lo também por flag, e nunca ler segredo por flag (CLIG, Arguments: "Do not read secrets directly from flags"; usar arquivo ou stdin).

**Modo sem perguntas**
- Next (`--yes`, NEXT index.ts:90 e 244): "Use saved preferences or defaults". Também vale em CI. Pula todos os prompts, usa as preferências salvas ou os padrões (index.ts:421-432). O bloco `Using defaults for unprovided options:` aparece quando se passam outras flags sem `--yes` (index.ts:352-354 e 725). Com `--yes` sozinho ele não sai, porque `useRecommendedDefaults` fica falso.
- Astro (`-y/--yes` aceita os padrões, `-n/--no` recusa, ASTRO actions/help.ts:16-17): `yes` vale para as perguntas de deps e git (actions/dependencies.ts:24, git.ts:15). `--no` força `yes=false`, install=false e git=false (actions/context.ts:107-111). Some a animação do mascote (context.ts:113-115). Mostra o aviso `--dry-run` e a nota "You can always run git init manually". O fecho `next` continua.
- Vite (sem `--yes`; `--interactive/--no-interactive`, VITE:61 e 484): fora do TTY usa os padrões. Pasta não vazia sem `--overwrite` cancela (VITE:526-564), sem perguntar. DevTools vira `false` (695-700) e install e start viram `false` (719-720). Por isso imprime `Done. Now run:` com os comandos em vez de instalar.
- shadcn (`-y/--yes`, "skip confirmation prompt", SHAD:148): só pula o `Proceed?` de escrita (SHAD:705). `-d/--defaults` (150) usa a configuração padrão, e `-c/--cwd` (156) aponta a pasta.
- O que muda na saída: o cabeçalho e os passos continuam, e somem as perguntas. Alguns imprimem o que assumiram (Next) ou a saída vira a lista de comandos para o dev (Vite).

**Dev x agente (inferência minha, a partir de fontes)**
- Next pergunta se inclui `AGENTS.md` "to guide coding agents" (NEXT index.ts:678, flag `--agents-md` em 111). Astro tem `--no-ai` "Skip creating AI agent files" (ASTRO help.ts:15). Nas duas, o arquivo para o agente é opção do dev, e o fecho mostra só comandos de humano.
- Vite avisa o agente por texto separado (VITE:488-493). Nenhuma das fontes mistura "tarefa do agente" na lista de passos do dev.
