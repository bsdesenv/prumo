"""Os passos do ambiente à parte no "Falta você": o item de levar o ambiente a um servidor.

Sem grupo à parte, não há item. Sem servidor confirmado, o item traz as letras a, b, c e d. Com servidor,
só há item quando há o que enviar. Quem lê o disco é o chamador, que passa o estado do envio.

O --simular leva, no lugar das letras, uma linha opcional, enquanto não há servidor confirmado.

Função pura: não lê disco e não imprime.
"""

from instalador import destinos as D

TITULO = "Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, com histórico)"
TITULO_COM_SERVIDOR = "Enviar ao servidor o que você mudou"
# O estado do envio, com servidor confirmado. None é sem servidor.
EM_DIA, A_ENVIAR, A_SALVAR = "", "enviar", "salvar"

LETRA_A = (
    "a) Crie um repositório novo, privado e vazio (sem README, sem .gitignore e sem licença).",
    "Copie o endereço dele, que termina em .git, como https://servidor/equipe/ambiente.git.",
    "Em qualquer servidor git é assim.",
    'No GitHub: botão "+" no alto da página, "New repository", dê um nome e troque "Public" por "Private".',
    'Deixe "Add README" desligado, clique em "Create repository" e copie o endereço HTTPS, no alto da página que abre.',
    'No GitLab: botão "+" no alto, "New project/repository", "Create blank project", dê um nome, marque "Private".',
    'Desmarque "Initialize repository with a README", clique "Create project", depois no botão "Code" '
    'e copie o "Clone with HTTPS".',
    "Os nomes dos botões são os dos sites e podem mudar.",
)
LETRA_B = 'b) Ligar o ambiente ao servidor. O comando mostra o que vai sair e pede o seu "sim".'
LETRA_C = 'c) Enviar leva o ambiente para fora deste computador. O passo b pede o seu "sim" antes.'
SALVAR_ANTES = ("a) Salvar as mudanças no repositório do ambiente.", "b) Enviar.")
LETRA_D = ('d) Noutro computador: rode o instalar na pasta do projeto, escolha "Usar o ambiente da equipe" '
           'e cole o endereço.')
SEM_SERVIDOR = ("opcional: o ambiente de IA está só neste computador. Para ligá-lo ao GitHub, GitLab "
                "ou outro servidor, veja os passos:")


def ha_aparte(destinos):
    return any(destinos.get(g) == D.APARTE for g in D.GRUPOS_PADRAO)


def _passo(titulo, comando=None, sub=()):
    return {"titulo": titulo, "comando": comando, "sub": list(sub)}


def _letras(npx):
    """As letras do item sem servidor."""
    return [_passo("\n".join(LETRA_A)),
            _passo(LETRA_B, npx + " ambiente remoto <URL>"),
            _passo(LETRA_C, npx + " ambiente enviar"),
            _passo(LETRA_D, npx + " instalar")]


def passos_do_ambiente(destinos, npx, envio):
    """Os passos do ambiente à parte: [] sem grupo aparte, ou com servidor e nada a enviar (ver o módulo).

    destinos é o dict de grupos (como em instalador/destinos.py). npx é o comando com a versão do pacote.
    envio é None sem servidor confirmado; com ele, EM_DIA, A_ENVIAR ou A_SALVAR.
    """
    if not ha_aparte(destinos) or envio == EM_DIA:
        return []
    if envio is None:
        return [_passo(TITULO, sub=_letras(npx))]
    if envio == A_SALVAR:
        salvar, enviar = SALVAR_ANTES
        return [_passo(TITULO_COM_SERVIDOR, sub=[_passo(salvar, npx + " ambiente salvar"),
                                                 _passo(enviar, npx + " ambiente enviar")])]
    return [_passo(TITULO_COM_SERVIDOR, npx + " ambiente enviar")]


def opcional_do_ambiente(destinos, npx, envio):
    """O que o --simular oferece fora das pendências: None sem grupo aparte ou com servidor."""
    if envio is not None or not ha_aparte(destinos):
        return None
    return _passo(SEM_SERVIDOR, npx + " ambiente enviar")


def como_criar_o_repositorio(npx):
    """As linhas da letra a e dos comandos b, c e d, para o enviar imprimir sem servidor."""
    linhas = []
    for letra in _letras(npx):
        linhas.extend(letra["titulo"].split("\n"))
        if letra["comando"]:
            linhas.append("   " + letra["comando"])
    return linhas
