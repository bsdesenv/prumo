"""Roteiros dos problemas de instalar, atualizar e remover.

Esta lista é a fonte única: o `prumo problemas` imprime, o `PROBLEMAS.md` é gerado dela
(`python3 -c "import sys, instalador.problemas as p; sys.stdout.write(p.markdown())" > PROBLEMAS.md`,
rodado na raiz do repo), e os três comandos citam o id quando detectam o caso. Um problema novo
entra aqui, com o comando que o resolve, antes de entrar em qualquer mensagem.
"""

import json
import os
import re

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
ETAPAS = ("instalar", "atualizar", "remover")


def _versao():
    """A versão do package.json, que fixa o npx; sem ele, latest ainda é um comando válido."""
    try:
        with open(os.path.join(AQUI, "package.json"), encoding="utf-8") as f:
            return json.load(f)["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return "latest"


PACOTE = "npx @bsdesenv/prumo@" + _versao()
# O começo do comando nas telas: o atalho do projeto (pecas/scripts/prumo), quando foi ele que chamou.
_PELO_ATALHO = bool(os.environ.get("PRUMO_ATALHO"))
NPX = "./prumo" if _PELO_ATALHO else PACOTE
NPX_YES = "./prumo" if _PELO_ATALHO else "npx --yes @bsdesenv/prumo@" + _versao()
# O kit rodando de um clone (o .git é pasta, ou arquivo num worktree). Ali o npx da versão pode nem
# estar publicado ainda: o comando que a pessoa consegue rodar é o python3 do próprio clone.
CLONE = os.path.exists(os.path.join(AQUI, ".git"))
_NPX_CMD = re.compile(r"npx (?:--yes )?@bsdesenv/prumo(?:@\S+)? (instalar|atualizar|remover|problemas|ambiente|painel)\b")


def comando(texto):
    """O texto com cada comando do npx na forma que roda aqui: no clone, python3 <kit>/<cmd>.py."""
    if not CLONE:
        return texto
    return _NPX_CMD.sub(lambda m: "python3 " + os.path.join(AQUI, m.group(1) + ".py"), texto)


# O comando do ambiente nas frases que ele imprime: o npx, ou o python3 do clone.
AMBIENTE = comando(NPX + " ambiente")


CATALOGO = [
    {
        "id": "windows-nativo",
        "etapas": ["instalar"],
        "sintoma": "O comando recusa rodar no Windows nativo.",
        "causa": "O kit é provado em Linux, macOS e WSL2; o Windows fora do WSL não é suportado.",
        "resolver": [
            "Instale o WSL2 com `wsl --install` e reinicie a máquina.",
            "Abra o terminal do WSL, entre na pasta do projeto e rode o comando de novo.",
        ],
        "comandos": [
            "wsl --install",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "node-antigo",
        "etapas": ["instalar"],
        "sintoma": "O prumo pede Node 22 ou mais, e a máquina tem uma versão menor.",
        "causa": "O shim do npm roda em Node; abaixo da 22 ele nem chega ao motor Python.",
        "resolver": [
            "Instale o Node 22 LTS e confira com `node --version`.",
            "Rode o comando de novo no terminal em que o Node novo está no PATH.",
        ],
        "comandos": [
            "node --version",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "python-ausente",
        "etapas": ["instalar"],
        "sintoma": "O shim não encontra python3, ou a versão é menor que 3.8.",
        "causa": "O motor do instalador, as travas e os verificadores são Python; sem ele nada roda.",
        "resolver": [
            "Instale Python 3.8 ou mais novo e confira com `python3 --version`.",
            "Rode o comando de novo.",
        ],
        "comandos": [
            "python3 --version",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "sem-terminal",
        "etapas": ["instalar"],
        "sintoma": "A instalação parou porque não há terminal para perguntar os runtimes, ou porque o `--simular` não pergunta.",
        "causa": "Em pipe, CI ou cron não existe TTY, e o `--simular` não faz perguntas nem no terminal. O instalador não inventa resposta.",
        "resolver": [
            "Passe os runtimes na linha de comando e use `--sem-perguntas`.",
            "O que continuar sem resposta fica listado como pendência, com o comando para resolver.",
        ],
        "comandos": [
            f"{NPX} instalar --runtimes claude --sem-perguntas",
            f"{NPX} instalar --runtimes claude --simular",
            f"{NPX} instalar --help",
        ],
    },
    {
        "id": "uso-invalido",
        "etapas": ["instalar"],
        "sintoma": "Uma flag, chave de `--opcional`, modelo ou runtime foi recusado (saída 2).",
        "causa": "O valor está fora do catálogo ou fora do formato que o comando aceita.",
        "resolver": [
            "Veja as chaves e os exemplos no `--help`.",
            "Corrija só o valor recusado e rode de novo; nada foi escrito.",
        ],
        "comandos": [
            f"{NPX} instalar --help",
        ],
    },
    {
        "id": "projeto-invalido",
        "etapas": ["instalar", "remover"],
        "sintoma": "O `--projeto` não existe, ou aponta para o kit ou para uma pasta dentro dele.",
        "causa": "As duas ferramentas escrevem no projeto; o kit é só a origem.",
        "resolver": [
            "Aponte `--projeto` para a raiz do projeto, não para `prumo/`.",
            "Se a pasta ainda não existe, crie-a antes de rodar.",
        ],
        "comandos": [
            f"{NPX} instalar --projeto <caminho-do-projeto>",
            f"{NPX} remover --projeto <caminho-do-projeto> --simular",
        ],
    },
    {
        "id": "kit-json-invalido",
        "etapas": ["instalar", "atualizar"],
        "sintoma": "O `spec/_fontes/kit.json` existe, mas não é um objeto JSON legível.",
        "causa": "Edição manual, merge ou arquivo truncado; o kit não regrava o que não consegue ler.",
        "resolver": [
            "Confira o JSON e corrija a vírgula, a chave ou o fechamento que faltou.",
            "Se não quiser recuperar, mova o arquivo para um backup: o instalador recria o que falta.",
            "Rode de novo.",
        ],
        "comandos": [
            "python3 -m json.tool spec/_fontes/kit.json",
            "mv spec/_fontes/kit.json spec/_fontes/kit.json.bak",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "kit-sujo",
        "etapas": ["instalar", "atualizar"],
        "sintoma": "O kit tem mudança não commitada em peça do manifesto, o arquivo do pacote difere do histórico, ou não deu para conferir o git do kit.",
        "causa": "Cópia suja não bate com commit nenhum e a peça viraria `editada` inexplicável no projeto. Sem conseguir conferir, o kit recusa em vez de arriscar.",
        "resolver": [
            "No clone: commite ou descarte a mudança no próprio kit e rode de novo.",
            "Se o `git status` do kit dá erro, resolva o erro do git primeiro (índice corrompido, `index.lock` esquecido) e rode de novo.",
            "No pacote npm: reinstale a versão fixada, que leva o histórico gerado no prepack.",
            "Não aplique, porte ou troque enquanto o kit estiver sujo.",
        ],
        "comandos": [
            "git -C <caminho-do-kit> status --porcelain",
            "git -C <caminho-do-kit> add -A && git -C <caminho-do-kit> commit -m 'estado do kit'",
            f"{NPX} atualizar",
        ],
    },
    {
        "id": "kit-incompleto",
        "etapas": ["instalar", "atualizar", "remover"],
        "sintoma": "Falta o `maquina.json` legível, o motor das etapas ou o histórico do pacote.",
        "causa": "Clone interrompido, instalação npm corrompida ou cópia parcial do kit.",
        "resolver": [
            "Reinstale a versão fixada pelo npx, que traz o kit inteiro.",
            "No clone, refaça o clone ou restaure a pasta do kit.",
        ],
        "comandos": [
            f"{NPX_YES} instalar",
            f"{NPX} atualizar",
        ],
    },
    {
        "id": "sumiu",
        "etapas": ["instalar", "atualizar"],
        "sintoma": "Os planos ou as regras sumiram da pasta, ou voltaram a uma versão antiga.",
        "causa": "O git do código troca e apaga, sem perguntar, o arquivo que ele ignora, por exemplo ao ir a um branch antigo que ainda guarda a cópia. Até a 1.9.0, o salvar e o enviar levavam essa falta, ou o texto velho, ao servidor.",
        "resolver": [
            f"Na raiz do projeto, no seu branch, rode `{NPX} ambiente receber`: ele traz de volta o que está salvo e sumiu da pasta.",
            "Se o arquivo não voltou, ele foi apagado no ambiente. Ache o commit que o apagou com o comando do log que tem `--diff-filter=D`.",
            "Se o arquivo está na pasta com o texto antigo, rode o comando do log que tem `-p`, trocando `<arquivo>` pelo caminho dele. Ele mostra, do commit mais novo ao mais velho, o que mudou no arquivo. Ache o commit que pôs o texto antigo: nele, o texto certo está nas linhas com `-`.",
            "Nos dois casos, traga a versão anterior ao commit que você achou com o comando do checkout, trocando `<commit>` por ele e `<arquivo>` pelo caminho do arquivo. O checkout troca o arquivo da pasta: o que não foi salvo nele se perde.",
            f"Rode `{NPX} ambiente salvar` e depois `{NPX} ambiente enviar`.",
            f"Rode `{NPX} ambiente salvar` antes de trocar de branch: a edição que não foi salva não volta, e o git do código a troca sem perguntar.",
        ],
        "comandos": [
            f"{NPX} ambiente receber",
            'git --git-dir="$(git config prumo.ambiente)" log --diff-filter=D --name-only -- <pasta>',
            'git --git-dir="$(git config prumo.ambiente)" log -p -- <arquivo>',
            'git --git-dir="$(git config prumo.ambiente)" checkout <commit>^ -- <arquivo>',
            f"{NPX} ambiente salvar",
            f"{NPX} ambiente enviar",
        ],
    },
    {
        "id": "opencode-modelos",
        "etapas": ["instalar"],
        "sintoma": "O `--modelo opencode` foi recusado porque `opencode models` não listou nada.",
        "causa": "O OpenCode não tem provedor configurado, ou o binário não está no PATH.",
        "resolver": [
            "Configure o provedor no OpenCode e confira com `opencode models`.",
            "Se o binário está em outro caminho, aponte com `PRUMO_OPENCODE`.",
        ],
        "comandos": [
            "opencode models",
            f"{NPX} instalar",
            f"PRUMO_OPENCODE=/caminho/opencode {NPX} instalar",
        ],
    },
    {
        "id": "atualizar-falhou",
        "etapas": ["instalar"],
        "sintoma": "A instalação parou no motor de atualização, com o motivo ao lado do ✗.",
        "causa": "Uma peça não pôde ser copiada ou o `kit.json` não pôde ser gravado.",
        "resolver": [
            "Rode o diagnóstico, que não escreve nada, e resolva o que ele apontar.",
            "Depois aplique só o que é seguro com `--aplicar`, ou rode o instalador de novo: ele refaz só o que falta.",
        ],
        "comandos": [
            f"{NPX} atualizar",
            f"{NPX} atualizar --aplicar",
            f"{NPX} problemas",
        ],
    },
    {
        "id": "acao-falhou",
        "etapas": ["instalar", "remover"],
        "sintoma": "Uma ação falhou no meio da execução, com o motivo ao lado do ✗, e o comando parou.",
        "causa": "O sistema recusou a escrita ou a remoção daquele caminho: permissão negada, disco cheio, arquivo em uso ou o git do projeto. O que veio antes já foi aplicado e fica; o que vinha depois não rodou.",
        "resolver": [
            "Resolva o motivo que o ✗ mostra: dono e permissão da pasta (`ls -ld <pasta>`), espaço em disco (`df -h .`) ou o programa que segura o arquivo.",
            "Rode o mesmo comando de novo: o instalador refaz só o que falta, e o remover apaga o que sobrou. O backup do remover é gravado antes de apagar, e o caminho dele sai na tela.",
            "Se o remover avisou que o `.claude/settings.json` já foi reescrito, o original está no backup, e rodar o remover de novo termina o que sobrou: ele reescreve antes de apagar, para o arquivo nunca chamar o que já saiu.",
        ],
        "comandos": [
            f"{NPX} instalar",
            f"{NPX} remover --simular",
            f"{NPX} problemas acao-falhou",
        ],
    },
    {
        "id": "arvore-suja",
        "etapas": ["instalar"],
        "sintoma": "Aviso: a árvore do projeto tem mudanças não commitadas.",
        "causa": "O instalador não mexe nelas, mas misturar instalação com trabalho local dificulta a revisão.",
        "resolver": [
            "Faça commit ou stash do trabalho atual antes de instalar.",
            "Só depois rode o instalador de novo.",
        ],
        "comandos": [
            "git status --short",
            "git stash push -u -m antes-do-prumo",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "modelo-pendente",
        "etapas": ["instalar"],
        "sintoma": "Ficou um marcador `<MODELO_...>` num agente ou no `opencode.json`.",
        "causa": "No Claude Code, o modelo daquele papel não foi respondido, e o instalador não grava palpite. No "
                 "OpenCode, sobra de instalação antiga: com o marcador ele não começa.",
        "resolver": [
            "Responda pela flag `--modelo HARNESS:PAPEL=ID`.",
            "Rode só a etapa `modelos`: ela regrava os agentes que já existem, sem reinstalar.",
            "No OpenCode não precisa escolher: a mesma etapa tira o marcador, e ele usa o modelo que você já usa.",
        ],
        "comandos": [
            f"{NPX} instalar --etapa modelos --modelo claude:principal=opus --modelo claude:pleno=sonnet --modelo claude:leve=haiku",
            f"{NPX} instalar --etapa modelos",
            f"{NPX} instalar --etapa modelos --modelo opencode:pleno=<id> --modelo opencode:principal=<id> --modelo opencode:leve=<id>",
        ],
    },
    {
        "id": "opcional-pendente",
        "etapas": ["instalar"],
        "sintoma": "Um módulo do catálogo ficou sem decisão.",
        "causa": "Sem resposta, o instalador não liga nem desliga o módulo.",
        "resolver": [
            "Decida com `--opcional CHAVE=sim` ou `--opcional CHAVE=nao`.",
            "As chaves válidas estão no `--help`.",
        ],
        "comandos": [
            f"{NPX} instalar --opcional release=nao",
            f"{NPX} instalar --help",
        ],
    },
    {
        "id": "sobra",
        "etapas": ["instalar", "atualizar"],
        "sintoma": "Arquivo numa pasta do kit que o kit não tem mais, ou de módulo e runtime desligados.",
        "causa": "A escolha mudou, ou o kit tirou o arquivo, e a cópia antiga ficou.",
        "resolver": [
            "Na atualização, num terminal, escolha apagar; o arquivo vai para o backup. Sem terminal, `--trocar <caminho>` apaga um, e `--aceitar` apaga todos.",
            "Se o módulo ou o runtime deve voltar, religue em vez de apagar.",
        ],
        "comandos": [
            f"{NPX} atualizar --aplicar",
            f"{NPX} atualizar --trocar <caminho>",
            f"{NPX} instalar --opcional <chave>=sim",
        ],
    },
    {
        "id": "anterior",
        "etapas": ["instalar"],
        "sintoma": "O `kit.json` acusa material de IA anterior ao kit.",
        "causa": "O projeto já tinha uma camada de IA; redistribuí-la é decisão humana.",
        "resolver": [
            "Redistribua o que está na chave `anterior` do `kit.json`.",
            "Só então rode de novo com `--anterior resolvido`.",
        ],
        "comandos": [
            f"{NPX} instalar --anterior resolvido",
        ],
    },
    {
        "id": "git-init",
        "etapas": ["instalar"],
        "sintoma": "O projeto não é a raiz de um repositório git.",
        "causa": "As etapas `ignorar` e `trava` precisam do git na raiz do projeto.",
        "resolver": [
            "Rode `git init` na raiz, ou aponte `--projeto` para a raiz do repositório.",
            "Rode o instalador de novo.",
        ],
        "comandos": [
            "git init",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "hooks-path",
        "etapas": ["instalar", "remover"],
        "sintoma": "O `pre-commit` e o `commit-msg` não bloqueiam nada, ou o remover deixou um `core.hooksPath` alheio.",
        "causa": "O git só usa `spec/_fontes/hooks` quando `core.hooksPath` aponta para lá.",
        "resolver": [
            "Confira o valor atual.",
            "Ligue a trava com o caminho do kit, ou desligue com `--unset` se quiser voltar aos hooks antigos.",
        ],
        "comandos": [
            "git config --get core.hooksPath",
            "git config core.hooksPath spec/_fontes/hooks",
            "git config --unset core.hooksPath",
            f"{NPX} instalar",
        ],
    },
    {
        "id": "atualizar-aplicar",
        "aliases": ["defasada", "falta", "modo", "aposentada"],
        "etapas": ["atualizar"],
        "sintoma": "Estados `defasada`, `falta`, `modo` e `aposentada`: cópia sem edição, atrás do kit, sem o bit de execução ou de arquivo que o kit tirou.",
        "causa": "Instalação anterior, peça nova, modo perdido em zip/checkout ou arquivo que o kit aposentou; ninguém editou o conteúdo.",
        "resolver": [
            "Rode `--aplicar`: ele troca a defasada, cria a que falta, corrige o modo e apaga a aposentada, que está como o kit a entregou.",
            "O git do kit guarda a versão que sai; nada do projeto se perde.",
        ],
        "comandos": [
            f"{NPX} atualizar",
            f"{NPX} atualizar --aplicar",
        ],
    },
    {
        "id": "editada",
        "etapas": ["atualizar"],
        "sintoma": "Uma peça do kit foi editada no projeto, e a atualização a manteve como está.",
        "causa": "O kit é a referência das peças dele. A atualização pergunta, peça por peça, se troca pela versão do kit; quem mantém fica com a peça desatualizada, e o grupo dela espera junto.",
        "resolver": [
            "Rode a atualização num terminal e escolha trocar pela do kit; a sua cópia vai para o backup em `~/backups-ia`.",
            "Sem terminal, `--trocar <caminho>` troca uma peça, e `--aceitar` troca todas.",
        ],
        "comandos": [
            f"{NPX} atualizar --aplicar",
            f"{NPX} atualizar --trocar <caminho>",
            f"{NPX} atualizar --aceitar",
        ],
    },
    {
        "id": "migrar",
        "etapas": ["atualizar"],
        "sintoma": "As listas do `pre-commit` do projeto vão para o `kit.json`.",
        "causa": "O `pre-commit` virou peça core e lê as listas do `kit.json`, não do arquivo copiado.",
        "resolver": [
            "Rode `--aplicar`: ele leva as listas para `git.naoversionar`, `git.liberar` e `git.versionar_apesar` e troca a cópia.",
            "Confira o bloco `git` no `kit.json` depois.",
        ],
        "comandos": [
            f"{NPX} atualizar --aplicar",
        ],
    },
    {
        "id": "grupo-parado",
        "etapas": ["atualizar"],
        "sintoma": "Peça pronta para atualizar espera o grupo inteiro.",
        "causa": "Uma peça do mesmo grupo foi mantida editada: a peça e o que a testa andam juntas.",
        "resolver": [
            "Troque a peça mantida pela do kit; o grupo anda junto.",
        ],
        "comandos": [
            f"{NPX} atualizar --aplicar",
            f"{NPX} atualizar --trocar <caminho>",
        ],
    },
    {
        "id": "fora",
        "etapas": ["atualizar"],
        "sintoma": "Peça fora do escopo dos agentes detectados, com o sinal ausente.",
        "causa": "O runtime ou módulo da peça não está instalado neste projeto.",
        "resolver": [
            "Nada a fazer: a peça não entra.",
            "Se ela deveria entrar, confira os runtimes gravados no `kit.json` e na instalação.",
        ],
        "comandos": [
            f"{NPX} atualizar",
            f"{NPX} instalar --runtimes claude,opencode",
        ],
    },
    {
        "id": "versao-suja",
        "etapas": ["atualizar"],
        "sintoma": "A versão do kit termina em `-dirty`.",
        "causa": "O clone do kit tem mudança não commitada; o `-dirty` é do kit, não do projeto.",
        "resolver": [
            "Commit ou descarte a mudança no clone do kit.",
            "Ou rode pelo pacote npm, que não depende do estado do clone.",
        ],
        "comandos": [
            "git -C <caminho-do-kit> status --short",
            f"{NPX} atualizar",
        ],
    },
    {
        "id": "pacote-incompleto",
        "etapas": ["atualizar"],
        "sintoma": "Falta `historico/pecas.json` ou o `version` do `package.json`.",
        "causa": "Pacote montado sem o prepack, ou instalação npm corrompida.",
        "resolver": [
            "Reinstale a versão fixada pelo npx, que inclui o histórico.",
            "Ou rode a partir de um clone, que tem o histórico no git.",
        ],
        "comandos": [
            f"{NPX_YES} atualizar",
        ],
    },
    {
        "id": "escolhas",
        "etapas": ["atualizar"],
        "sintoma": "Falta responder se `spec/` e `docs/` vão ao git.",
        "causa": "A escolha `versionar` não foi gravada.",
        "resolver": [
            "Em terminal, `--escolhas` reabre a pergunta e as escolhas anteriores.",
            "Ou responda direto com `--versionar`.",
        ],
        "comandos": [
            f"{NPX} atualizar --escolhas",
            f"{NPX} instalar --versionar ambos",
        ],
    },
    {
        "id": "remover-sem-terminal",
        "etapas": ["remover"],
        "sintoma": "O remover não confirma sem terminal.",
        "causa": "A confirmação é obrigatória; Enter e qualquer coisa diferente de sim valem não.",
        "resolver": [
            "Veja o plano com `--simular`, que não escreve nem grava backup.",
            "Em CI ou pipe, use `--sem-perguntas` depois de conferir o plano.",
        ],
        "comandos": [
            f"{NPX} remover --simular",
            f"{NPX} remover --sem-perguntas",
        ],
    },
    {
        "id": "remover-backup",
        "etapas": ["remover"],
        "sintoma": "O backup não pôde ser gravado em `~/backups-ia`; nada foi apagado.",
        "causa": "Pasta sem permissão, disco cheio ou `HOME` inválido.",
        "resolver": [
            "Confira espaço e permissão da pasta de backup.",
            "Rode de novo: sem backup, o remover não apaga nada.",
        ],
        "comandos": [
            "ls -ld ~/backups-ia",
            "df -h ~",
            f"{NPX} remover",
        ],
    },
    {
        "id": "remover-editado",
        "etapas": ["remover"],
        "sintoma": "Arquivo editado por você ficou e saiu como pendência.",
        "causa": "O remover só apaga o que reconhece como do kit. O `.claude/settings.json` preenchido não se apaga: o remover o reescreve, tira dele o que o kit pôs (os comandos de arquivo que saiu, o `statusLine`, os allows e as quatro negações `Agent(...)`) e guarda o original no backup. Duas coisas seguram peça do kit para o projeto não ficar barrando: o plugin do OpenCode que você editou, que usa o `safety-net.sh`, o `trava-pleno.py` e o `settings.json` com o deny; e o `settings.json` que não é JSON legível, que o remover não consegue reescrever.",
        "resolver": [
            "Confira a lista com `--simular`.",
            "Apague à mão o que não quiser manter; o backup já tem o que saiu.",
            "Se o `settings.json` não é JSON legível, conserte o arquivo e rode o remover de novo: ele o reescreve e apaga o que ficou por causa dele.",
        ],
        "comandos": [
            f"{NPX} remover --simular",
            "rm <caminho>",
        ],
    },
    {
        "id": "remover-memoria",
        "etapas": ["remover"],
        "sintoma": "A memória do runtime ficou.",
        "causa": "Ela só sai com `--memoria`, porque é conhecimento acumulado do projeto.",
        "resolver": [
            "Rode de novo com `--memoria`.",
            "O backup leva a memória junto antes de apagar.",
        ],
        "comandos": [
            f"{NPX} remover --memoria",
        ],
    },
    {
        "id": "remover-spec",
        "etapas": ["remover"],
        "sintoma": "A pasta `spec/` ficou.",
        "causa": "Ela só sai com `--spec`, e é o conteúdo mais valioso do projeto.",
        "resolver": [
            "Se quiser mesmo remover, rode com `--spec`.",
            "O backup leva a pasta inteira antes de apagar.",
        ],
        "comandos": [
            f"{NPX} remover --spec",
        ],
    },
    {
        "id": "remover-confirmacao",
        "etapas": ["remover"],
        "sintoma": "A resposta não foi `s`, então nada foi removido.",
        "causa": "Enter e qualquer coisa diferente de sim valem não.",
        "resolver": [
            "Rode de novo e responda `s` na confirmação.",
        ],
        "comandos": [
            f"{NPX} remover",
        ],
    },
]


def por_id(pid):
    """O problema pelo id ou por um alias de estado; None se não existe."""
    for p in CATALOGO:
        if p["id"] == pid or pid in p.get("aliases", []):
            return p
    return None


def da_falha(falha):
    """O roteiro de uma ação que falhou ({"acao", "erro"} do acoes.executar), pelo tipo dela."""
    tipo = falha["acao"]["tipo"]
    if tipo == "atualizar":
        return "atualizar-falhou"
    if tipo == "kitjson" and isinstance(falha.get("erro"), ValueError):
        return "kit-json-invalido"
    return "acao-falhou"


def dica(pid=None):
    """O comando curto que abre o roteiro; sem id, a lista inteira."""
    alvo = " " + pid if pid and por_id(pid) else ""
    return comando(NPX + " problemas" + alvo)


def listar():
    linhas = ["problemas do prumo · " + comando(NPX + " problemas") + " <id>", ""]
    for etapa in ETAPAS:
        itens = [p for p in CATALOGO if etapa in p["etapas"]]
        if not itens:
            continue
        linhas.append(etapa)
        largura = max(len(p["id"]) for p in itens)
        for p in itens:
            linhas.append("  %-*s  %s" % (largura, p["id"], p["sintoma"]))
        linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"


def detalhar(pid):
    """O roteiro completo, ou None se o id não existe."""
    p = por_id(pid)
    if p is None:
        return None
    linhas = [
        p["id"] + " · " + ", ".join(p["etapas"]),
        "",
        "O que aparece",
        "  " + p["sintoma"],
        "",
        "Por que acontece",
        "  " + p["causa"],
        "",
        "Como resolver",
    ]
    for n, passo in enumerate(p["resolver"], 1):
        linhas.append("  %d. %s" % (n, comando(passo)))
    linhas += ["", "Comandos"]
    for cmd in p["comandos"]:
        linhas.append("  " + comando(cmd))
    return "\n".join(linhas) + "\n"


def markdown():
    """O PROBLEMAS.md inteiro, gerado da mesma lista que o terminal imprime."""
    linhas = [
        "# Problemas comuns: instalar, atualizar e remover",
        "",
        "Lista gerada de `instalador/problemas.py`. No terminal, o mesmo conteúdo sai por:",
        "",
        "```sh",
        NPX + " problemas",
        NPX + " problemas editada",
        "```",
        "",
        "| Etapa | Problema | O que aparece |",
        "|---|---|---|",
    ]
    for p in CATALOGO:
        linhas.append("| %s | `%s` | %s |" % (", ".join(p["etapas"]), p["id"], p["sintoma"]))
    for etapa in ETAPAS:
        itens = [p for p in CATALOGO if p["etapas"] == [etapa]]
        if not itens:
            continue
        linhas += ["", "## " + etapa.capitalize()]
        for p in itens:
            linhas += _markdown_problema(p)
    comuns = [p for p in CATALOGO if len(p["etapas"]) > 1]
    if comuns:
        linhas += ["", "## Comuns"]
        for p in comuns:
            linhas += _markdown_problema(p)
    return "\n".join(linhas) + "\n"


def _markdown_problema(p):
    linhas = [
        "",
        "### " + p["id"],
        "",
        p["sintoma"],
        "",
        "**Causa:** " + p["causa"],
        "",
        "**Como resolver:**",
        "",
    ]
    for n, passo in enumerate(p["resolver"], 1):
        linhas.append("%d. %s" % (n, passo))
    linhas += ["", "**Comandos:**", "", "```sh"]
    linhas += p["comandos"]
    linhas.append("```")
    return linhas
