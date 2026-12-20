#!/usr/bin/env python3
"""Harness do instalador/ajuda.py: a ajuda e o erro de uso em português, sem o texto do argparse.

Prova que a ajuda do instalar traz o uso, os exemplos, as opções por assunto e uma frase por opção
(igual à fixture, com a versão trocada), sem `usage:`, `options:` nem linha em inglês, com os termos
da lista só entre parênteses e frases de até 25 palavras; que o parser aceita as mesmas opções,
valores e padrões do `montar_parser` do instalar.py; que o valor fora da lista, a opção desconhecida
e o valor que falta saem 2 em português; que o texto é o mesmo quando o gettext do argparse devolve
outra coisa (o que muda entre o Python 3.8 e o 3.12); e que um parser pequeno, feito com a mesma
classe, imprime a ajuda e o erro no mesmo desenho.

Sem argumento, compara a ajuda com tests/fixtures/instalar-ajuda.txt. Com --gravar, reescreve a fixture.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
from instalador import ajuda, problemas  # noqa: E402

FIXTURE = os.path.join(AQUI, "tests", "fixtures", "instalar-ajuda.txt")
VERSAO = "npx @bsdesenv/prumo@VERSAO"
CATALOGO = {
    "custo": {"descricao": "mostra quanto cada conversa gasta e avisa quando o gasto sobe"},
    "release": {"descricao": "confere o padrão das mensagens de commit antes de enviar o código"},
    "verificar-entrega": {"descricao": "confere o trabalho no fim de cada tarefa, antes de entregar"},
}
# Os termos que a ajuda não pode usar soltos (só entre parênteses ou no nome de uma opção).
TERMOS = ("sobreposto", "kit.json", "etapa", "opcional", "harness", "hooksPath", "_fontes", "_IAdoc",
          "ponte", "mescla", "docblock", "precos.json", "modelo-pendente", "opcional-pendente",
          "precos-ausente", "opencode-npm", "hooks-path", "saída de dado", "consentimento", "varredura",
          "instância", "roteiro")
PLACEHOLDERS = ("ID", "GRUPO", "HARNESS")
INGLES = re.compile(r"\b(usage|options?|arguments?|invalid|choice|choose|expected|unrecognized|"
                    r"show|this|help message|exit|the|and|error|required|ambiguous)\b")
falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def executar(f):
    """Roda f(); devolve o texto de stdout, o de stderr e o código de saída (0 se não saiu)."""
    saida, erro = io.StringIO(), io.StringIO()
    codigo = 0
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
        try:
            f()
        except SystemExit as e:
            codigo = e.code if isinstance(e.code, int) else 1
    return saida.getvalue(), erro.getvalue(), codigo


def ajuda_do(parser):
    return executar(lambda: parser.parse_args(["--help"]))


def sem_comandos(texto):
    """O texto sem as linhas de comando, o que está entre parênteses e as opções (--nome)."""
    linhas = [l for l in texto.splitlines() if "@bsdesenv/prumo@" not in l]
    return re.sub(r"--[\w-]+", "", re.sub(r"\([^)]*\)", "", "\n".join(linhas)))


def carregar_instalar():
    spec = importlib.util.spec_from_file_location("instalar_do_kit", os.path.join(AQUI, "instalar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assinatura(parser):
    return {tuple(a.option_strings): (type(a).__name__, a.dest, a.default, a.choices, a.nargs, a.const,
                                      a.metavar is None)
            for a in parser._actions if a.option_strings != ["-h", "--help"]}


def assinatura_sem_metavar(parser):
    return {k: v[:-1] for k, v in assinatura(parser).items()}


novo = ajuda.montar(CATALOGO)
texto, erro_ajuda, saiu = ajuda_do(novo)
texto = texto.replace(problemas.NPX, VERSAO)

if "--gravar" in sys.argv:
    with open(FIXTURE, "w", encoding="utf-8") as f:
        f.write(texto)
with open(FIXTURE, encoding="utf-8") as f:
    gabarito = f.read()

# --- o texto ---
conferir("--help sai 0 e imprime só em stdout", saiu == 0 and erro_ajuda == "" and texto != "")
conferir("o texto é igual ao da fixture, com a versão trocada", texto == gabarito)
conferir("nenhum usage:, options:, optional arguments nem show this help message and exit",
         not re.search(r"usage:|options:|optional arguments|positional arguments|show this help", texto))
conferir("nenhuma linha em inglês", INGLES.search(sem_comandos(texto)) is None)
ordem = [texto.find(t) for t in ("Uso: ", "Exemplos:", "O que instalar:", "O que fica no git:",
                                 "Modelos:", "Como rodar:", "Extras que o --opcional liga:")]
conferir("a ordem é uso, exemplos, o que instalar, o que fica no git, modelos, como rodar e os extras",
         all(i >= 0 for i in ordem) and ordem == sorted(ordem))
conferir("o uso traz o comando com a versão do pacote", texto.startswith("Uso: %s instalar [opções]\n" % VERSAO))
conferir("--etapa diz que roda só uma parte da instalação",
         "Roda só uma parte da instalação" in texto)
conferir("--runtimes diz para quais assistentes instala", "para quais assistentes de IA instalar" in texto)
conferir("o --pelo-atualizar não aparece", "pelo-atualizar" not in texto)
conferir("cada extra do catálogo vem com a descrição",
         all(c in texto and i["descricao"] in " ".join(texto.split()) for c, i in CATALOGO.items()))
conferir("a ajuda traz o -h em português", "-h, --help" in texto and "Mostra esta ajuda e sai." in texto)
visiveis = [x for x in novo._actions if x.help is not argparse.SUPPRESS]
conferir("toda opção vem com o nome e uma frase", all(ajuda._nome(x) in texto and x.help in
         " ".join(texto.split()) for x in visiveis))

# --- a lista de termos e o tamanho da frase ---
solto = sem_comandos(texto)
achados = [t for t in TERMOS if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(t), solto, re.IGNORECASE)]
achados += [p for p in PLACEHOLDERS if re.search(r"\b%s\b" % p, solto)]
conferir("nenhum termo da lista fora de parênteses ou do nome de uma opção (%s)" % ", ".join(achados), not achados)
longas = []
for linha in re.split(r"[.;:!?]\s", re.sub(r"\s+", " ", solto.split("Extras que o")[0])):
    if len(linha.split()) > 25:
        longas.append(linha)
conferir("nenhuma frase do texto fixo passa de 25 palavras (os extras vêm do catálogo)", not longas)

# --- as mesmas opções, valores e padrões do instalar de hoje ---
antigo = carregar_instalar().montar_parser(CATALOGO)
conferir("as opções, os destinos, os valores aceitos e os padrões são os do montar_parser de hoje",
         assinatura_sem_metavar(novo) == assinatura_sem_metavar(antigo))
amostras = [
    [],
    ["--projeto", "x", "--runtimes", "claude,opencode", "--opcional", "custo=sim", "--opcional", "release=nao"],
    ["--etapa", "ignorar", "--etapa", "trava", "--ignorar", "time", "--versionar", "ambos", "--trava", "nao"],
    ["--ambiente", "aparte", "--destino", "spec=maquina", "--modelo", "claude:leve=haiku"],
    ["--recomendado", "--simular", "--sem-perguntas", "--reconfigurar", "--anterior", "resolvido",
     "--pelo-atualizar"],
    ["--sem", "--proj=p"],
]
conferir("as mesmas linhas de comando dão o mesmo resultado nos dois parsers",
         all(vars(novo.parse_args(a)) == vars(antigo.parse_args(a)) for a in amostras))

# --- o erro de uso ---
def erro_de(parser, argv):
    return executar(lambda: parser.parse_args(argv))


def sem_ingles(texto):
    return INGLES.search(sem_comandos(texto)) is None and not re.search(r"usage:|error:", texto)


_, e, c = erro_de(novo, ["--etapa", "foo"])
conferir("valor fora da lista sai 2, diz os valores aceitos e dá um exemplo, em português",
         c == 2 and "o valor 'foo' não vale para --etapa." in e
         and "Valores aceitos: ignorar, maquina, modelos, trava." in e
         and "Exemplo: %s instalar --etapa ignorar" % problemas.NPX in e
         and "instalar --help" in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--ambiente", "nuvem"])
conferir("o valor fora da lista de --ambiente também",
         c == 2 and "Valores aceitos: junto, spec, maquina, aparte." in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--zzz"])
conferir("opção desconhecida sai 2 em português", c == 2 and "não conheço: --zzz." in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--projeto"])
conferir("opção sem o valor sai 2 e dá um exemplo",
         c == 2 and "--projeto precisa de um valor." in e and "instalar --projeto DIR" in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--etapa"])
conferir("opção de lista sem o valor dá o primeiro valor aceito no exemplo, não as chaves",
         c == 2 and "instalar --etapa ignorar\n" in e and "{" not in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--s"])
conferir("abreviação que serve a mais de uma opção sai 2 e pede o nome inteiro, em português",
         c == 2 and "'--s' pode ser mais de uma opção." in e and "Escreva o nome inteiro" in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--simular=sim"])
conferir("opção que não leva valor sai 2 em português",
         c == 2 and "--simular não leva valor." in e and sem_ingles(e))
_, e, c = erro_de(novo, ["--etapa", "ignorar", "--ignorar", "talvez", "--zzz"])
conferir("o primeiro erro vale e a saída fica só em stderr", c == 2 and "'talvez'" in e)

# --- o texto não depende das frases do argparse (o que muda entre o Python 3.8 e o 3.12) ---
original = argparse._
argparse._ = lambda s: "XX " + s
try:
    outro = ajuda.montar(CATALOGO)
    texto_outro = ajuda_do(outro)[0].replace(problemas.NPX, VERSAO)
    erros_outro = [erro_de(outro, a)[1] for a in (["--etapa", "foo"], ["--zzz"], ["--projeto"], ["--simular=1"], ["--s"])]
finally:
    argparse._ = original
erros_certos = [erro_de(novo, a)[1] for a in (["--etapa", "foo"], ["--zzz"], ["--projeto"], ["--simular=1"], ["--s"])]
conferir("com o gettext do argparse trocado, a ajuda é a mesma", texto_outro == texto)
conferir("com o gettext do argparse trocado, os erros são os mesmos", erros_outro == erros_certos)

# --- a mesma classe serve outro comando, no mesmo desenho ---
pequeno = ajuda.AnalisadorPt("prumo teste", "Faz um teste.", comando="prumo teste",
                             exemplos=("prumo teste --cor azul",))
grupo = pequeno.add_argument_group("A cor")
grupo.add_argument("--cor", choices=("azul", "verde"), help="Escolhe a cor.")
grupo.add_argument("--forte", action="store_true", help="Usa o tom forte.")
pequeno.adicionar_tabela("Cores", [("azul", "a cor do céu")])
txt, _, c = ajuda_do(pequeno)
conferir("o parser pequeno mostra Uso, Exemplos, o assunto, o -h e a tabela, sem inglês",
         c == 0 and txt.startswith("Uso: prumo teste [opções]\n\nFaz um teste.\n\nExemplos:\n  prumo teste --cor azul\n\n")
         and "A cor:\n  --cor {azul,verde}\n      Escolhe a cor.\n  --forte\n      Usa o tom forte.\n" in txt
         and "Opções:\n  -h, --help\n      Mostra esta ajuda e sai.\n" in txt
         and txt.endswith("Cores:\n  azul  a cor do céu\n") and sem_ingles(txt))
_, e, c = erro_de(pequeno, ["--cor", "rosa"])
conferir("o erro do parser pequeno tem o mesmo desenho do instalar",
         c == 2 and e == "prumo teste: o valor 'rosa' não vale para --cor.\nValores aceitos: azul, verde.\n"
         "Exemplo: prumo teste --cor azul\nVeja todas as opções com: prumo teste --help\n")
_, e, c = erro_de(pequeno, ["--zzz"])
conferir("a opção desconhecida do parser pequeno também",
         c == 2 and e == "prumo teste: não conheço: --zzz.\nVeja todas as opções com: prumo teste --help\n")
txt, _, c = ajuda_do(ajuda.AnalisadorPt("prumo vazio", "Sem opções."))
conferir("sem grupo, o -h cai em Opções", c == 0 and txt.endswith("Opções:\n  -h, --help\n      Mostra esta ajuda e sai.\n"))

# --- a ajuda de verdade, com o catálogo do kit ---
with open(os.path.join(AQUI, "maquina.json"), encoding="utf-8") as f:
    real = json.load(f)["opcionais"]
txt_real, _, c = ajuda_do(ajuda.montar(real))
conferir("com o catálogo do kit, a ajuda lista todas as chaves e não imprime usage: nem options:",
         c == 0 and all(k in txt_real for k in real) and "usage:" not in txt_real and "options:" not in txt_real)

print()
print("%d falha(s)" % len(falhas) if falhas else "tudo certo")
sys.exit(1 if falhas else 0)
