"""Os passos do ambiente à parte no "Falta você": o item de levar o ambiente a um servidor.

Sem grupo à parte, não há item. Com ele, o item traz as letras a, b, c e d. Com o host de um servidor
já confirmado, traz só as letras c e d. Quem lê o host é o chamador, que o passa como parâmetro.

O --simular leva, no lugar das letras, uma linha opcional, enquanto não há servidor confirmado.

Função pura: não lê disco e não imprime.
"""

from instalador import destinos as D

TITULO = "Levar o ambiente a um servidor (opcional: sem isto ele fica só neste computador, com histórico)"
TITULO_COM_SERVIDOR = "Enviar o ambiente ao servidor {host} (opcional: sem isto ele fica só neste computador)"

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
LETRA_C_COM_SERVIDOR = "c) Enviar leva o ambiente para fora deste computador."
LETRA_D = ('d) Noutro computador: rode o instalar na pasta do projeto, escolha "Usar o ambiente da equipe" '
           'e cole o endereço.')
SEM_SERVIDOR = ("opcional: o ambiente de IA está só neste computador. Para ligá-lo ao GitHub, GitLab "
                "ou outro servidor, veja os passos:")


def ha_aparte(destinos):
    return any(destinos.get(g) == D.APARTE for g in D.GRUPOS_PADRAO)


def _passo(titulo, comando=None, sub=()):
    return {"titulo": titulo, "comando": comando, "sub": list(sub)}


def _letras(npx, remoto):
    """As letras do item: a e b só sem servidor; c e d sempre. O texto de c muda com o servidor."""
    if remoto:
        return [_passo(LETRA_C_COM_SERVIDOR, npx + " ambiente enviar"),
                _passo(LETRA_D, npx + " instalar")]
    return [_passo("\n".join(LETRA_A)),
            _passo(LETRA_B, npx + " ambiente remoto <URL>"),
            _passo(LETRA_C, npx + " ambiente enviar"),
            _passo(LETRA_D, npx + " instalar")]


def passos_do_ambiente(destinos, npx, remoto):
    """Os passos do ambiente à parte: [] sem grupo aparte, ou o item com as letras (ver o módulo).

    destinos é o dict de grupos (como em instalador/destinos.py). npx é o comando com a versão do pacote.
    remoto é o host do servidor já confirmado, ou None.
    """
    if not ha_aparte(destinos):
        return []
    if remoto:
        titulo = TITULO_COM_SERVIDOR.format(host=remoto)
    else:
        titulo = TITULO
    return [_passo(titulo, sub=_letras(npx, remoto))]


def opcional_do_ambiente(destinos, npx, remoto):
    """O que o --simular oferece fora das pendências: None sem grupo aparte ou com servidor."""
    if remoto or not ha_aparte(destinos):
        return None
    return _passo(SEM_SERVIDOR, npx + " ambiente enviar")


def como_criar_o_repositorio(npx):
    """As linhas da letra a e dos comandos b, c e d, para o enviar imprimir sem servidor."""
    linhas = []
    for letra in _letras(npx, None):
        linhas.extend(letra["titulo"].split("\n"))
        if letra["comando"]:
            linhas.append("   " + letra["comando"])
    return linhas
