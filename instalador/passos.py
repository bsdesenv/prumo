"""Separa as pendências do fim da instalação: o que é do agente (só contado) e o que é do dev (um passo por item).

separar(pendencias, destinos, runtimes, npx, remoto) devolve (contagem, passos):

- contagem: as tarefas do agente por tipo, com as chaves documentos, arquivos, modulos, memoria e resto;
- passos: o que falta ao dev, na ordem: o commit, onde fica o ambiente, a trava de commit, os modelos,
  o servidor com marcador sem preencher, o npm install do OpenCode e o ambiente à parte. Sem passo, a lista
  vem vazia.

Um passo é um dicionário com titulo, comando (ou None) e sub (a lista de passos com letra), a mesma forma
do passos_ambiente. O título diz o que fazer e por quê, em português simples; o comando sai pronto para colar.

É do dev o que depende dele: o que o git pede (categoria git), a trava (trava), o modelo que ficou sem
resposta (modelo), o servidor com marcador que nunca foi preenchido (servidor) e o npm install do plugin
do OpenCode (opencode, só com o OpenCode instalado). O resto é do agente.
Função pura: não lê disco e não imprime.
"""

import re

from instalador import passos_ambiente

# O "onde" das pendências de git que só uma nova resposta sobre o ambiente resolve: o instalar pergunta.
ONDE_DO_AMBIENTE = ("versionar", "ignorar", "destinos")

T_SEM_REPOSITORIO = "Criar o repositório git na raiz do projeto e rodar a instalação de novo."
T_COMMIT_IGNORE = "Guardar no git a mudança do .gitignore, para ela valer para o time todo."
T_TIRAR_DO_GIT = ("Tirar do git os arquivos de {onde}, que agora ficam fora dele. "
                  "Depois, guarde a mudança com um commit.")
T_POR_NO_IGNORE = "Pôr {onde} no .gitignore e guardar a mudança no git."
T_TIRAR_DO_IGNORE = ("Tirar {onde} do .gitignore e de .git/info/exclude, e guardar a mudança no git: "
                     "você escolheu versionar.")
T_ONDE_FICA = "Escolher onde fica o ambiente de IA (no git do projeto, só neste computador ou à parte)."
T_LIGAR_TRAVA = "Ligar as travas de commit deste clone, que barram no commit o que deve ficar fora do git."
T_DESLIGAR_TRAVA = "Desligar as travas de commit deste clone, já que você disse que não as quer."
T_TROCAR_TRAVA = "Usar as travas do kit neste clone, no lugar das que ele já usa."
T_MOVER_HOOKS = ("Mover os hooks que você já usa para a pasta das travas (spec/_fontes/hooks) "
                 "e depois ligar as travas.")
T_MODELOS = "Escolher os modelos que ficaram sem resposta ({quem})"
T_SEM_RECOMENDADO = ": o OpenCode não tem modelo recomendado."
ASSISTENTES = (("claude", "Claude Code"), ("opencode", "OpenCode"))
T_NPM = "Instalar a dependência do plugin do OpenCode, que precisa de rede."
COMANDO_NPM = "cd .opencode && npm install"

_CRASES = re.compile(r"`([^`]+)`")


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


def _da_trava(onde, comando):
    """O passo de uma pendência da trava de commit. O comando vem do texto, menos o do "sem resposta"."""
    if onde == "hooks":
        return _passo(T_MOVER_HOOKS, comando)
    if comando and "--unset" in comando:
        return _passo(T_DESLIGAR_TRAVA, comando)
    return _passo(T_TROCAR_TRAVA, comando)


def _contar(contagem, pend):
    """Soma a tarefa do agente no tipo dela."""
    categoria, texto, onde = pend.get("categoria"), pend.get("texto") or "", pend.get("onde") or ""
    if categoria == "módulo":
        tipo = "modulos"
    elif categoria == "memória" or onde.endswith("precos.json"):
        tipo = "memoria"
    elif categoria == "agente" and texto.startswith("escreva"):
        tipo = "documentos"
    elif categoria == "agente" and texto.startswith("preencha"):
        tipo = "arquivos"
    else:
        tipo = "resto"
    contagem[tipo] += 1


def separar(pendencias, destinos, runtimes, npx, remoto):
    """Devolve (contagem do agente por tipo, passos do dev na ordem do módulo)."""
    contagem = {"documentos": 0, "arquivos": 0, "modulos": 0, "memoria": 0, "resto": 0}
    commits, trava, modelos, servidor = [], [], [], []
    onde_fica = sem_resposta_de_trava = npm = False
    for pend in pendencias:
        categoria, onde = pend.get("categoria"), pend.get("onde") or ""
        texto = " ".join((pend.get("texto") or "").split())
        comando = _comando(texto)
        if categoria in ("git", "trava") and onde == ".git":
            _somar(commits, _passo(T_SEM_REPOSITORIO, comando))
        elif categoria == "git" and onde in ONDE_DO_AMBIENTE:
            onde_fica = True
        elif categoria == "git":
            _somar(commits, _do_git(onde, comando))
        elif categoria == "trava" and onde == "trava":
            sem_resposta_de_trava = True
        elif categoria == "trava":
            _somar(trava, _da_trava(onde, comando))
        elif categoria == "modelo":
            modelos.append(texto)
        elif categoria == "servidor":
            _somar(servidor, _passo(texto))
        elif categoria == "opencode" and "opencode" in (runtimes or []):
            npm = True
        else:
            _contar(contagem, pend)
    passos = list(commits)
    if onde_fica:
        passos.append(_passo(T_ONDE_FICA, npx + " instalar"))
    if sem_resposta_de_trava:
        passos.append(_passo(T_LIGAR_TRAVA, npx + " instalar --trava sim"))
    passos += trava
    if modelos:
        nomes = [nome for sinal, nome in ASSISTENTES if any("do %s sem" % sinal in texto for texto in modelos)]
        titulo = T_MODELOS.format(quem=" e ".join(nomes))
        passos.append(_passo(titulo + (T_SEM_RECOMENDADO if "OpenCode" in nomes else "."), npx + " instalar"))
    passos += servidor
    if npm:
        passos.append(_passo(T_NPM, COMANDO_NPM))
    return contagem, passos + passos_ambiente.passos_do_ambiente(destinos, npx, remoto)
