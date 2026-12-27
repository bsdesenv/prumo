"""Separa as pendências do fim da instalação: o que é do agente (só contado) e o que é do dev (um passo por item).

separar(pendencias, destinos, runtimes, npx, envio) devolve (contagem, passos):

- contagem: as tarefas do agente por tipo, com as chaves documentos, arquivos, modulos, memoria e resto;
- passos: o que falta ao dev, na ordem: o commit, onde fica o ambiente, a trava de commit, os modelos,
  o servidor com marcador sem preencher e o ambiente à parte. Sem passo, a lista vem vazia.

Um passo é um dicionário com titulo, comando (ou None) e sub (a lista de passos com letra), a mesma forma
do passos_ambiente. O título diz o que fazer e por quê, em português simples; o comando sai pronto para colar.

repartir(pendencias) devolve (do agente, do dev), para quem lista as pendências inteiras (o --simular).

É do dev o que depende dele: o que o git pede (categoria git), a trava (trava), o modelo que ficou sem
resposta (modelo, só do Claude Code) e o servidor com marcador que nunca foi preenchido (servidor). O resto
é do agente.
Função pura: não lê disco e não imprime.
"""

import re

from instalador import passos_ambiente

# O "onde" das pendências de git que só uma nova resposta sobre o ambiente resolve: o instalar pergunta.
ONDE_DO_AMBIENTE = ("versionar", "ignorar", "destinos")
# Os grupos de passos do dev, na ordem em que aparecem.
GRUPOS_DO_DEV = ("commits", "onde", "resposta", "trava", "modelos", "servidor")

T_SEM_REPOSITORIO = "Criar o repositório git na raiz do projeto e rodar a instalação de novo."
T_COMMIT_IGNORE = "Guardar no git a mudança do .gitignore, para ela valer para o time todo."
T_GUARDAR = "Guardar no git {o_que}, para {valer} para o time todo."
T_TIRAR_DO_GIT = ("Tirar do git os arquivos de {onde}, que agora ficam fora dele. "
                  "Depois, guarde a mudança com um commit.")
T_POR_NO_IGNORE = "Pôr {onde} no .gitignore e guardar a mudança no git."
T_TIRAR_DO_IGNORE = ("Tirar {onde} do .gitignore e de .git/info/exclude, e guardar a mudança no git: "
                     "você escolheu versionar.")
T_ONDE_FICA = "Escolher onde fica o ambiente de IA (no git do projeto, só neste computador ou à parte)."
T_LIGAR_TRAVA = "Ligar a trava de commit, que barra arquivo da IA e código sem a spec/."
T_DESLIGAR_TRAVA = "Desligar a trava de commit, já que você disse que não a quer."
T_TROCAR_TRAVA = "Usar a trava do kit, no lugar da que este projeto já usa."
T_MOVER_HOOKS = ("Mover os hooks que você já usa para a pasta da trava (spec/_fontes/hooks) "
                 "e depois ligar a trava.")
T_MODELOS = "Escolher os modelos que ficaram sem resposta (Claude Code)."

_CRASES = re.compile(r"`([^`]+)`")


DEPOIS_DO_ASSISTENTE = "Depois de terminar com o assistente: "


def _passo(titulo, comando=None):
    return {"titulo": titulo, "comando": comando, "sub": []}


def _comando(texto):
    """O primeiro trecho entre crases do texto da pendência, ou None."""
    achou = _CRASES.search(texto)
    return achou.group(1) if achou else None


def _somar(lista, passo):
    if passo not in lista:
        lista.append(passo)


def _do_git(onde, comando):
    """O passo de uma pendência de git que pede commit: o comando vem do texto da pendência."""
    if comando and comando.startswith("git add"):
        return _passo(T_COMMIT_IGNORE, comando)
    if comando and comando.startswith("git rm"):
        return _passo(T_TIRAR_DO_GIT.format(onde=onde), comando)
    if comando and comando.startswith("echo"):
        return _passo(T_POR_NO_IGNORE.format(onde=onde), comando)
    return _passo(T_TIRAR_DO_IGNORE.format(onde=onde), comando)


def _titulo_de_guardar(caminhos, gitignore):
    """O que o comando guarda, pelo nome: até dois caminhos; mais que isso, "o ambiente de IA"."""
    # arquivo (tem ponto depois do começo do nome) leva "o"; pasta leva "a"
    nomes = [("o " if "." in c.rstrip("/").split("/")[-1].lstrip(".") else "a ") + c for c in caminhos]
    if len(nomes) > 2:
        nomes = ["o ambiente de IA"]
    if gitignore:
        nomes.append("a mudança do .gitignore")
    o_que = " e ".join(filter(None, [", ".join(nomes[:-1]), nomes[-1]]))
    return T_GUARDAR.format(o_que=o_que, valer="valerem" if len(nomes) > 1 else "valer")


def _da_trava(onde, comando):
    """O passo de uma pendência da trava de commit. O comando vem do texto, menos o do "sem resposta"."""
    if onde == "hooks":
        return _passo(T_MOVER_HOOKS, comando)
    if comando and "--unset" in comando:
        return _passo(T_DESLIGAR_TRAVA, comando)
    return _passo(T_TROCAR_TRAVA, comando)


def _contar(contagem, pend):
    """Soma a tarefa do agente no tipo dela."""
    categoria, texto = pend.get("categoria"), pend.get("texto") or ""
    if categoria == "módulo":
        tipo = "modulos"
    elif categoria == "memória":
        tipo = "memoria"
    elif categoria == "agente" and texto.startswith("escreva"):
        tipo = "documentos"
    elif categoria == "agente" and texto.startswith(("preencha", "responda")):     # "responda": a lista de guarda
        tipo = "arquivos"
    else:
        tipo = "resto"
    contagem[tipo] += 1


def _do_dev(pend, npx):
    """(grupo, passo) que a pendência pede ao dev, ou None quando ela é do agente. É a regra de quem faz o quê."""
    categoria, onde = pend.get("categoria"), pend.get("onde") or ""
    texto = " ".join((pend.get("texto") or "").split())
    comando = _comando(texto)
    if categoria in ("git", "trava") and onde == ".git":
        return "commits", _passo(T_SEM_REPOSITORIO, comando)
    if categoria == "git" and pend.get("rotulo") == "git":  # o que é de cada pessoa: o texto já diz o que fazer
        return "commits", _passo(texto)
    if categoria == "git" and onde in ONDE_DO_AMBIENTE:
        return "onde", _passo(T_ONDE_FICA, npx + " instalar")
    if categoria == "git" and "caminhos" in pend:  # o que foi escolhido para o git e ainda não está nele
        return "commits", _passo(_titulo_de_guardar(pend["caminhos"], pend["gitignore"]), pend["comando"])
    if categoria == "git":
        return "commits", _do_git(onde, comando)
    if categoria == "trava" and onde == "trava":
        return "resposta", _passo(T_LIGAR_TRAVA, npx + " instalar --trava sim")
    if categoria == "trava":
        return "trava", _da_trava(onde, comando)
    if categoria == "modelo":
        return "modelos", _passo(T_MODELOS, npx + " instalar")
    if categoria == "servidor":
        return "servidor", _passo(texto)
    return None


def repartir(pendencias):
    """(do agente, do dev): as mesmas pendências, na ordem recebida, pela regra do separar."""
    do_agente, do_dev = [], []
    for pend in pendencias:
        (do_agente if _do_dev(pend, "") is None else do_dev).append(pend)
    return do_agente, do_dev


def por_terminar(contagem):
    """O assistente ainda tem o que fazer. A memória, que é de cada computador, não conta."""
    return sum(contagem.values()) - contagem["memoria"] > 0


def separar(pendencias, destinos, npx, envio):
    """Devolve (contagem do agente por tipo, passos do dev na ordem do módulo)."""
    contagem = {"documentos": 0, "arquivos": 0, "modulos": 0, "memoria": 0, "resto": 0}
    grupos = {nome: [] for nome in GRUPOS_DO_DEV}
    for pend in pendencias:
        do_dev = _do_dev(pend, npx)
        if do_dev is None:
            _contar(contagem, pend)
        else:
            _somar(grupos[do_dev[0]], do_dev[1])
    passos = [passo for nome in GRUPOS_DO_DEV for passo in grupos[nome]]
    ambiente = passos_ambiente.passos_do_ambiente(destinos, npx, envio)
    if por_terminar(contagem):  # o que o assistente escreve ainda vai junto: o servidor vem depois
        ambiente = [dict(p, titulo=DEPOIS_DO_ASSISTENTE + p["titulo"][0].lower() + p["titulo"][1:]) for p in ambiente]
    return contagem, passos + ambiente
