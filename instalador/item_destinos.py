"""O item "destinos" da lista de perguntas: "Onde fica o ambiente de IA deste projeto?".

Monta à mão o dict do item, na forma da docstring de respostas.py, e traz os textos: o título e, embaixo
de cada atalho, em linguagem simples, o que vai nos commits do projeto, o que a equipe recebe e se serve
para dois devs dividirem um mesmo plano. Cada linha da prévia é um parágrafo: a tela quebra entre palavras.
Não importa respostas.py (o item() de lá lê TEXTOS[chave], e o destinos não está lá).
É um item de tipo "destinos": só o fluxo do terminal o pergunta (perguntas._tela, pela tela do ambiente);
sem terminal, quem responde é a linha legada (ignorar e versionar) ou a flag --ambiente.
"""
from instalador import destinos as D

CHAVE = "destinos"
TITULO = "Onde fica o ambiente de IA deste projeto?"
PERSONALIZADO = "personalizado"
AJUDA = ["São as regras do projeto (spec/), os planos e a configuração do agente."]

# Embaixo de cada atalho: o que vai nos commits do projeto e o que a equipe recebe. Dividir um mesmo plano
# entre dois devs dá com tudo junto e com o repositório à parte: nos outros, os planos não chegam ao outro.
PREVIA = {
    "junto": ["Tudo vai nos commits do projeto: a spec, os planos, a configuração e as instruções.",
              "A equipe recebe junto com o código. Dois devs podem dividir um mesmo plano."],
    "spec": ["Só a spec/ vai nos commits do projeto, e a equipe a recebe junto com o código.",
             "Os planos e a configuração do agente ficam só nesta máquina."],
    "maquina": ["Nada vai nos commits do projeto. Tudo fica só nesta máquina, e a equipe não recebe nada."],
    "aparte": ["Os commits do projeto não levam nada do ambiente: ele tem os próprios commits, num "
               "repositório só dele, que começa nesta máquina.",
               "Para a equipe usar também, o assistente ajuda a ligá-lo ao GitHub, GitLab ou outro servidor. "
               "Ligado, dois devs podem dividir um mesmo plano."],
    PERSONALIZADO: ["Você escolhe, parte por parte, o que vai com o projeto e o que fica aqui."],
}
# Na opção do repositório à parte, quando a tela anterior oferece o da equipe: sem isto nasce um segundo.
JA_CRIADO = 'Se alguém da equipe já criou um, volte e escolha "Usar o ambiente da equipe".'
DICA = {"junto": "um repositório só", "spec": "recomendado", "maquina": "nada vai ao git",
        "aparte": "o ambiente tem o próprio git, separado do código"}


def item(padrao=None, equipe=False):
    """O item destinos. padrao são os destinos já dados ({grupo: destino}: o gravado no --reconfigurar, ou
    o que a pessoa deu antes de voltar), ou None. equipe: a entrada oferece o ambiente da equipe, e a opção do
    repositório à parte avisa. Com consentimento: sem resposta, fica para decidir depois."""
    return {"chave": CHAVE, "titulo": TITULO, "ajuda": list(AJUDA), "tipo": "destinos",
            "opcoes": list(D.ATALHOS) + [PERSONALIZADO], "padrao": padrao, "consentimento": True, "equipe": equipe,
            "rotulos": dict(D.ROTULOS, **{PERSONALIZADO: "Personalizado"}), "dicas": dict(DICA)}
