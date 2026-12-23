"""Os textos das perguntas do instalar: o título, a ajuda, o rótulo e a dica de cada opção.

Só texto. Quem monta o item com eles é o respostas.py, e quem mostra o efeito do git é o perguntas.py.
"""

from instalador import problemas

DICA_MODELO = {"claude": "haiku/sonnet/opus/fable",
               "opencode": "um id de `opencode models`"}
# O fable é opção do seletor, nunca o padrão nem o recomendado: quem o escolhe sem ter o plano que o oferece cai
# para o opus em tempo de uso (pecas/claude/hooks/aviso-fable.py).
AJUDA_FABLE = "O fable depende do seu plano: sem ele, o kit usa o opus no lugar, na hora de rodar."
TEXTOS = {
    "runtimes": {"titulo": "Quais assistentes de IA você usa neste projeto?",
                 "ajuda": ["Pode ser um ou os dois."]},
    "versionar": {"titulo": "Guardar a spec/ e a docs/ no git do projeto?",
                  "ajuda": ["A spec/ tem as especificações; a docs/, os planos e documentos.",
                            "No git, o time todo recebe; fora dele, ficam só na sua máquina."],
                  "rotulos": {"nenhum": "nenhuma das duas", "spec": "só a spec/", "docs": "só a docs/",
                              "ambos": "as duas"},
                  "dicas": {"nenhum": "ficam só na sua máquina", "spec": "a docs/ fica só na sua máquina",
                            "docs": "a spec/ fica só na sua máquina", "ambos": "o time todo recebe"}},
    "ignorar": {"titulo": "Deixar a configuração da IA fora do git?",
                "ajuda": ["São as pastas e os arquivos que o kit põe no projeto, como .claude/ e CLAUDE.md."],
                "rotulos": {"maquina": "só na minha máquina", "time": "para todo o time", "nao": "não"},
                "dicas": {"maquina": "ninguém mais é afetado", "time": "muda o .gitignore; você faz o commit",
                          "nao": "eles podem ir ao repositório"}},
    "trava": {"titulo": "Ligar a trava de commit?",
              "ajuda": ["A cada commit, ela barra dois enganos: arquivo da IA que devia ficar fora do git, e "
                        "código sem a spec/ que o descreve. Vale só nesta máquina."],
              "dicas": {"sim": "recomendado", "nao": "nenhum commit é conferido",
                        "pendente": "o instalar pergunta de novo na próxima vez"}},
    "modelo.claude.principal": {"titulo": "Qual é o modelo forte no Claude Code?",
                                "ajuda": ["É o das suas conversas, que você escolhe no /model. O prumo só anota."]},
    "modelo.claude.pleno": {"titulo": "Qual é o modelo médio no Claude Code?",
                            "ajuda": ["Para quando ainda há o que decidir no código."]},
    "modelo.claude.leve": {"titulo": "Qual é o modelo leve no Claude Code?",
                           "ajuda": ["Para as tarefas simples: editar, ler e navegar. Um mais barato basta."]},
    "modelo.opencode.pleno": {"titulo": "Qual é o modelo forte no OpenCode?",
                              "ajuda": ["Para as tarefas difíceis, quando ainda há o que decidir no código.",
                                        "Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modelo.opencode.principal": {"titulo": "Qual é o modelo médio no OpenCode?",
                                  "ajuda": ["É o das suas conversas, o do dia a dia.",
                                            "Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modelo.opencode.leve": {"titulo": "Qual é o modelo leve no OpenCode?",
                             "ajuda": ["Para as tarefas simples: editar, ler e navegar. Um mais barato basta.",
                                       "Só aparecem os modelos que o OpenCode desta máquina tem."]},
    "modulos": {"titulo": "Quais extras ligar?",
                "ajuda": ["Dá para ligar ou desligar depois."]},
}


DEPOIS = "Fica para depois: o instalar pergunta de novo na próxima vez."
FICA = "Fica como está."  # no --reconfigurar, sem resposta vale o que estava gravado


def efeitos_git():
    """O que cada valor da tela do git faz, com o comando que desfaz: o consentimento é sobre o fato."""
    desfaz = problemas.comando(problemas.NPX + " instalar --ignorar nao")
    return {
        "maquina": ".claude/, .opencode/, CLAUDE.md, AGENTS.md, .mcp.json e opencode.json entram no "
                   ".git/info/exclude: só esta máquina é afetada. Para desfazer: " + desfaz,
        "time": "Os mesmos arquivos entram no .gitignore, que vale para o time e pede um commit seu.",
        "nao": "Nada é ignorado: a configuração da IA pode ir ao repositório.",
        "spec:git": "A spec/ vai ao repositório: o time recebe as especificações pelo git pull.",
        "spec:fora": "A spec/ fica só nesta máquina.",
        "docs:git": "Os planos e documentos da docs/ vão ao repositório.",
        "docs:fora": "A docs/ fica fora do repositório; com a configuração da IA fora do git, ela entra "
                     "no .gitignore, que pede um commit seu.",
        "trava:sim": "A cada commit, ela barra dois enganos: arquivo da IA que devia ficar fora do git, e "
                     "código sem a spec/ que o descreve. Vale só nesta máquina.",
        "trava:nao": "Nenhum commit é conferido.",
    }

# A terceira opção de "Como você quer instalar?", só em projeto que ainda não tem o prumo.
OPCAO_EQUIPE = {"valor": "equipe", "rotulo": "Usar o ambiente da equipe",
                "dica": "alguém já o guardou num repositório à parte"}
PREVIA_EQUIPE = "Você só cola o endereço: o resto o ambiente da equipe já traz."
