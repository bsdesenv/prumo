"""A ajuda e o erro de uso dos comandos do prumo, em português, montados pelo kit.

O formatador do argparse traz frases em inglês que mudam entre as versões do Python
(`optional arguments` no 3.8, `options` no 3.12). A AnalisadorPt monta o texto sozinha, a partir das
opções que o parser já conhece, e traduz os erros de uso. Assim o mesmo comando imprime a mesma ajuda
em qualquer Python.

Uma opção nova entra com `add_argument`, num grupo (`add_argument_group`) que dá o assunto dela, e
com `help` de uma frase. Não há tradução para `type=` nem para opções que se excluem entre si: use
`choices` ou confira o valor depois do parse.
"""

import argparse
import re
import sys
import textwrap

from instalador import destinos, problemas, respostas

LARGURA = 78
RECUO_OPCAO = "  "
RECUO_FRASE = "      "
COMO_RODAR = "Como rodar"


def _valor(acao):
    """O que a opção espera depois do nome, como a linha de uso mostra: DIR, {a,b} ou nada."""
    if acao.nargs == 0:
        return ""
    if acao.metavar:
        return acao.metavar
    if acao.choices:
        return "{" + ",".join(str(c) for c in acao.choices) + "}"
    return acao.dest.upper()


def _exemplo(acao):
    """O valor que o exemplo de erro mostra: o primeiro aceito, ou o que a opção espera (DIR, LISTA)."""
    return str(acao.choices[0]) if acao.choices else _valor(acao)


def _nome(acao):
    """A opção como o dev a digita, com o valor: `--etapa {a,b}` ou `-h, --help`."""
    if not acao.option_strings:
        return acao.metavar or acao.dest
    nomes = ", ".join(acao.option_strings)
    valor = _valor(acao)
    return nomes + (" " + valor if valor else "")


def _frase(texto, recuo):
    return textwrap.fill(texto, width=LARGURA, initial_indent=recuo, subsequent_indent=recuo)


class AnalisadorPt(argparse.ArgumentParser):
    """Um ArgumentParser que imprime a ajuda e os erros de uso em português, no mesmo desenho.

    `comando` é o que o dev digita (o `npx ... instalar`), usado no Uso, nos exemplos dos erros e na
    dica de `--help`; `exemplos` são linhas de comando copiáveis; `grupo_da_ajuda` é o grupo em que
    aparece o `-h`. As opções se organizam por assunto com `add_argument_group`, e as tabelas de
    nome e frase (como a lista de extras) entram por `adicionar_tabela`.
    """

    def __init__(self, prog, descricao, comando=None, exemplos=(), grupo_da_ajuda="Opções", **kw):
        super().__init__(prog=prog, description=descricao, add_help=False, **kw)
        self.comando = comando or prog
        self.exemplos = tuple(exemplos)
        self.grupo_da_ajuda = grupo_da_ajuda
        self.tabelas = []
        self._positionals.title = "Argumentos"
        self._optionals.title = "Opções"
        self._ajuda = self._optionals.add_argument(
            "-h", "--help", action="help", help="Mostra esta ajuda e sai.")

    def adicionar_tabela(self, titulo, itens):
        """Uma lista de nome e frase no fim da ajuda, como os extras que `--opcional` liga."""
        self.tabelas.append((titulo, tuple(itens)))

    def _secoes(self):
        """Os grupos com opção visível, na ordem em que foram criados; o -h cai no grupo da ajuda."""
        secoes = []
        for grupo in self._action_groups:
            acoes = [a for a in grupo._group_actions
                     if a is not self._ajuda and a.help is not argparse.SUPPRESS]
            if acoes:
                secoes.append([grupo.title, acoes])
        for secao in secoes:
            if secao[0] == self.grupo_da_ajuda:
                secao[1].append(self._ajuda)
                return secoes
        secoes.append([self.grupo_da_ajuda, [self._ajuda]])
        return secoes

    def format_usage(self):
        return "Uso: %s [opções]\n" % self.comando

    def format_help(self):
        partes = [self.format_usage().rstrip("\n")]
        if self.description:
            partes.append(_frase(self.description, ""))
        if self.exemplos:
            partes.append("Exemplos:\n" + "\n".join(RECUO_OPCAO + e for e in self.exemplos))
        for titulo, acoes in self._secoes():
            linhas = [titulo + ":"]
            for acao in acoes:
                linhas.append(RECUO_OPCAO + _nome(acao))
                linhas.append(_frase(acao.help, RECUO_FRASE))
            partes.append("\n".join(linhas))
        for titulo, itens in self.tabelas:
            largura = max(len(nome) for nome, _ in itens) + 2
            recuo = RECUO_OPCAO + " " * largura
            linhas = [titulo + ":"]
            for nome, frase in itens:
                linhas.append(textwrap.fill(RECUO_OPCAO + nome.ljust(largura) + frase, width=LARGURA,
                                            subsequent_indent=recuo))
            partes.append("\n".join(linhas))
        return "\n\n".join(partes) + "\n"

    def _falhar(self, linhas):
        """Imprime o erro em português e sai 2; a última linha diz onde ver todas as opções."""
        linhas = ["%s: %s" % (self.prog, linhas[0])] + list(linhas[1:])
        linhas.append("Veja todas as opções com: %s --help" % self.comando)
        self.exit(2, "\n".join(linhas) + "\n")

    def _check_value(self, acao, valor):
        if acao.choices is not None and valor not in acao.choices:
            nome = acao.option_strings[0] if acao.option_strings else acao.dest
            aceitos = list(acao.choices)
            self._falhar(["o valor '%s' não vale para %s." % (valor, nome),
                          "Valores aceitos: %s." % ", ".join(str(c) for c in aceitos),
                          "Exemplo: %s %s %s" % (self.comando, nome, aceitos[0])])

    def parse_args(self, args=None, namespace=None):
        resultado, sobra = self.parse_known_args(args, namespace)
        if sobra:
            self._falhar(["não conheço: %s." % " ".join(sobra)])
        return resultado

    def error(self, message):
        """O argparse chama aqui com frase em inglês; ela não sai. A opção do erro vem da exceção."""
        erro = sys.exc_info()[1]
        nome = getattr(erro, "argument_name", None)
        acao = self._option_string_actions.get(nome.split("/")[0]) if nome else None
        abreviada = re.search(r"ambiguous option: (\S+)", message)
        if abreviada:
            self._falhar(["'%s' pode ser mais de uma opção." % abreviada.group(1),
                          "Escreva o nome inteiro da opção."])
        elif acao is None:
            self._falhar(["o comando foi usado de um jeito que não vale."])
        elif acao.nargs == 0:
            self._falhar(["%s não leva valor." % nome])
        else:
            self._falhar(["%s precisa de um valor." % nome,
                          "Exemplo: %s %s %s" % (self.comando, acao.option_strings[0], _exemplo(acao))])


def montar(catalogo, npx=problemas.NPX):
    """O parser do `instalar`: as opções, os destinos e os padrões de sempre, com a ajuda em português."""
    comando = npx + " instalar"
    p = AnalisadorPt(
        "prumo instalar",
        "Instala o ambiente de IA no projeto. Pergunta só o que você ainda não respondeu, "
        "nas opções ou numa instalação anterior.",
        comando=comando,
        exemplos=(
            comando + " --projeto ../meu-projeto --runtimes claude",
            comando + " --runtimes claude,opencode --opcional release=nao",
            comando + " --etapa ignorar --ignorar maquina",
            comando + " --etapa modelos --modelo claude:leve=haiku --modelo opencode:principal=google/gemini-x",
            comando + " --recomendado",
            comando + " --simular --sem-perguntas --runtimes claude"),
        grupo_da_ajuda=COMO_RODAR)

    instalar = p.add_argument_group("O que instalar")
    instalar.add_argument("--projeto", default=".", metavar="DIR",
                          help="A pasta do projeto. Sem esta opção, usa a pasta atual.")
    instalar.add_argument("--runtimes", metavar="LISTA",
                          help="Escolhe para quais assistentes de IA instalar: claude (Claude Code), "
                               "opencode (OpenCode) ou os dois, separados por vírgula.")
    instalar.add_argument("--etapa", action="append", choices=respostas.ETAPAS,
                          help="Roda só uma parte da instalação. Pode repetir. Sem ela, roda as quatro. "
                               "ignorar: o que o git ignora. maquina: copia os arquivos do ambiente. "
                               "modelos: os modelos de cada assistente. trava: as travas de commit.")
    instalar.add_argument("--opcional", action="append", metavar="CHAVE=sim|nao",
                          help="Liga ou desliga um extra da lista no fim desta ajuda. Pode repetir.")

    git = p.add_argument_group("O que fica no git")
    git.add_argument("--ambiente", choices=tuple(destinos.ATALHOS),
                     help="Diz onde fica o ambiente de IA. junto: tudo com o projeto. "
                          "spec: só a spec com o projeto. maquina: tudo só neste computador. "
                          "aparte: a spec num repositório à parte, fora do projeto. "
                          "Não vale junto com --ignorar nem com --versionar.")
    git.add_argument("--destino", action="append", metavar="ITEM=projeto|maquina|aparte",
                     help="Troca onde fica um item do ambiente: spec, planos, agente ou instrucoes. "
                          "Vale sobre o --ambiente ou sobre o que já está gravado. Pode repetir.")
    git.add_argument("--ignorar", choices=respostas.IGNORAR,
                     help="Diz como o git ignora o material de IA. maquina: só neste computador. "
                          "time: para toda a equipe, no .gitignore. nao: não ignora.")
    git.add_argument("--versionar", choices=respostas.VERSIONAR,
                     help="Diz o que vai para o repositório: nenhum, spec (a pasta spec/), "
                          "docs (a pasta docs/) ou ambos.")
    git.add_argument("--trava", choices=("sim", "nao"),
                     help="Liga ou desliga as travas de commit deste clone.")

    modelos = p.add_argument_group("Modelos")
    modelos.add_argument("--modelo", action="append", metavar="ASSISTENTE:PAPEL=MODELO",
                         help="Escolhe o modelo de um papel num assistente. Do forte ao leve: no Claude "
                              "Code, principal, pleno e leve; no OpenCode, pleno, principal e leve. Pode repetir.")

    rodar = p.add_argument_group(COMO_RODAR)
    rodar.add_argument("--recomendado", action="store_true",
                       help="Instala com os padrões, sem perguntar: os extras padrão, os modelos do Claude "
                            "(opus, sonnet, haiku) e o git (os arquivos de IA só neste computador, "
                            "a spec/ no git, trava ligada). O resumo mostra cada valor.")
    rodar.add_argument("--simular", action="store_true",
                       help="Mostra o que faria, sem escrever nada e sem perguntar.")
    rodar.add_argument("--sem-perguntas", action="store_true",
                       help="Nunca pergunta no terminal. O que faltar vira passo para você no fim.")
    rodar.add_argument("--reconfigurar", action="store_true",
                       help="Abre de novo as escolhas gravadas. Pergunta tudo outra vez, "
                            "com a resposta de hoje como padrão.")
    rodar.add_argument("--anterior", choices=("resolvido",),
                       help="Avisa que você já distribuiu o material de IA que o projeto tinha antes do prumo.")
    # O atualizar reabre as escolhas por aqui: a frase de passagem para o agente não cabe no meio dele.
    rodar.add_argument("--pelo-atualizar", action="store_true", help=argparse.SUPPRESS)

    p.adicionar_tabela("Extras que o --opcional liga",
                       [(chave, info.get("descricao", "")) for chave, info in catalogo.items()])
    return p
