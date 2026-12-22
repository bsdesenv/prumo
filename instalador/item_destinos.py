"""O item "destinos" da lista de perguntas: "Onde fica o ambiente de IA deste projeto?".

Monta à mão o dict do item, na forma da docstring de respostas.py, e traz os textos: o título e, embaixo
de cada atalho, em linguagem simples, o que entra nos commits, o que a equipe vê e se serve para dividir
o trabalho com outro dev (as frentes). Cada linha da prévia cabe em 74 caracteres: a tela corta o que passa.
Não importa respostas.py (o item() de lá lê TEXTOS[chave], e o destinos não está lá).
É um item de tipo "destinos": só o fluxo do terminal o pergunta (perguntas._tela, pela tela do ambiente);
sem terminal, quem responde é a linha legada (ignorar e versionar) ou a flag --ambiente.
"""
from instalador import destinos as D

CHAVE = "destinos"
TITULO = "Onde fica o ambiente de IA deste projeto?"
PERSONALIZADO = "personalizado"
AJUDA = ["São as regras do projeto (spec/), os planos e a configuração do agente."]

# Embaixo de cada atalho: o que entra nos commits, o que a equipe vê e se serve para dividir o trabalho com
# outro dev (as frentes só rodam com tudo junto, até as frentes aprenderem o resto).
PREVIA = {
    "junto": ["Entra nos commits: spec, planos, config do agente e instruções.",
              "A equipe vê: tudo, ao receber o projeto pelo git.",
              "Dois devs no mesmo plano: funciona."],
    "spec": ["Entra nos commits: só a spec/.",
             "A equipe vê: só a spec. O resto fica com você.",
             "Dois devs no mesmo plano: não funciona, os planos não chegam ao outro."],
    "maquina": ["Entra nos commits: nada do ambiente de IA.",
                "A equipe vê: nada. Tudo fica só nesta máquina.",
                "Dois devs no mesmo plano: não funciona, o outro não recebe nada."],
    "aparte": ["Entra nos commits: nada. Dois devs no mesmo plano: não funciona.",
               "O plano e a spec ganham um git próprio, que começa só nesta máquina.",
               "Depois o assistente ajuda a ligá-lo ao GitHub, GitLab ou outro servidor."],
    PERSONALIZADO: ["Você escolhe, parte por parte, o que vai com o projeto e o que fica aqui."],
}
DICA = {"junto": "um repositório só", "spec": "recomendado", "maquina": "nada vai ao git",
        "aparte": "separado do projeto; enviar é escolha sua"}


def item(padrao=None):
    """O item destinos. padrao são os destinos já dados ({grupo: destino}: o gravado no --reconfigurar, ou
    o que a pessoa deu antes de voltar), ou None. Com consentimento: sem resposta, fica para decidir depois."""
    return {"chave": CHAVE, "titulo": TITULO, "ajuda": list(AJUDA), "tipo": "destinos",
            "opcoes": list(D.ATALHOS) + [PERSONALIZADO], "padrao": padrao, "consentimento": True,
            "rotulos": dict(D.ROTULOS, **{PERSONALIZADO: "Personalizado"}), "dicas": dict(DICA)}
