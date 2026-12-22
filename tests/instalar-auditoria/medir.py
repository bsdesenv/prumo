#!/usr/bin/env python3
"""A auditoria do instalador, repetível: roda os cenários no terminal e mede o que o dev lê.

Uso: python3 tests/instalar-auditoria/medir.py [--prumo "<comando>"] [--runtimes claude|opencode|ambos]
                                              [--cenario A1,B1,... | todos]

O --prumo é o comando que roda o kit (o padrão é o `node bin/prumo.mjs` desta árvore; pela porta npm:
`npx --yes --package=<arquivo.tgz> prumo`). Cada cenário roda com um HOME e um repositório novos, os binários
do Claude Code e do OpenCode trocados por falsos (PRUMO_CLAUDE e PRUMO_OPENCODE) e o driver do terminal
(driver.py), que manda a tecla pelo nome e espera cada tela. O --runtimes diz quais assistentes a máquina de
prova tem: só o Claude Code, só o OpenCode ou os dois.

Por cenário, a medida traz: as telas de pergunta, o fim, as linhas com termo da lista (termos.txt) fora de
parênteses e de comando copiável, as frases de mais de 25 palavras (fora da ajuda), o bloco "Falta você", as
linhas em inglês da ajuda e as pendências. Por par que deve terminar igual, traz "igual" ou o que difere.
Importável: medir() e medir_cenario() devolvem os dados; imprimir() é só a saída.
"""
import argparse
import contextlib
import difflib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import driver  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(AQUI))
TERMOS = os.path.join(AQUI, "termos.txt")
LIMITE_PALAVRAS = 25
CONJUNTOS = {"claude": ("claude",), "opencode": ("opencode",), "ambos": ("claude", "opencode")}

# O tema comum de quem escolhe "Personalizar" e anda até o destino pedido.
PERSONALIZAR = (r"Como você quer instalar", [("ir", "Personalizar"), "enter"])

# id: título, argumentos depois do comando, respostas (None: o comando não pergunta, e é lido até o fim),
# preparo (instalações antes da medida, no assistente primeiro da máquina de prova), ajuda (a saída é uma
# ajuda), rt (soma --runtimes aos argumentos: "primeiro" é só o primeiro assistente da máquina de prova e
# "todos" são todos) e pipe (roda também sem terminal, que é como um script lê o comando; as pendências vêm
# dessa saída).
APARTE = ["instalar", "--ambiente", "aparte", "--sem-perguntas"]
CENARIOS = {
    "A1": dict(titulo="Recomendado, pela tela", args=["instalar"], respostas=[]),
    "A2": dict(titulo="Personalizar, ambiente padrão", args=["instalar"], respostas=[PERSONALIZAR]),
    "A3": dict(titulo="Personalizar, ambiente à parte", args=["instalar"],
               respostas=[PERSONALIZAR, (r"Onde fica o ambiente", [("ir", "repositório à parte"), "enter"])]),
    "A4": dict(titulo="Personalizar, ambiente junto", args=["instalar"],
               respostas=[PERSONALIZAR, (r"Onde fica o ambiente", [("ir", "Tudo junto"), "enter"])]),
    "A5": dict(titulo="Personalizar, trava para decidir depois", args=["instalar"],
               respostas=[PERSONALIZAR, (r"a trava de commit", [("ir", "decidir depois"), "enter"])]),
    "B1": dict(titulo="--recomendado", args=["instalar", "--recomendado"], respostas=None, pipe=True),
    "B2": dict(titulo="--ambiente aparte --sem-perguntas", args=APARTE, respostas=None, rt="primeiro", pipe=True),
    "B3": dict(titulo="--ambiente maquina --sem-perguntas",
               args=["instalar", "--ambiente", "maquina", "--sem-perguntas"], respostas=None, rt="todos", pipe=True),
    "B4": dict(titulo="--recomendado --ambiente aparte",
               args=["instalar", "--recomendado", "--ambiente", "aparte"], respostas=None),
    "B5": dict(titulo="--sem-perguntas, como a trava para decidir depois",
               args=["instalar", "--sem-perguntas", "--ambiente", "spec", "--opcional", "custo=sim",
                     "--opcional", "rodape=sim", "--opcional", "release=nao", "--modelo", "claude:principal=opus",
                     "--modelo", "claude:pleno=sonnet", "--modelo", "claude:leve=haiku"],
               respostas=None, rt="todos"),
    "C1": dict(titulo="ambiente estado", args=["ambiente", "estado"], respostas=None, preparo=[APARTE]),
    "C2": dict(titulo="ambiente enviar, sem servidor", args=["ambiente", "enviar"], respostas=None,
               preparo=[APARTE]),
    "C3": dict(titulo="prumo --help", args=["--help"], respostas=None, ajuda=True),
    "C4": dict(titulo="instalar --help", args=["instalar", "--help"], respostas=None, ajuda=True),
    "C5": dict(titulo="atualizar --help", args=["atualizar", "--help"], respostas=None, ajuda=True),
    "C6": dict(titulo="remover --help", args=["remover", "--help"], respostas=None, ajuda=True),
    "C7": dict(titulo="problemas --help", args=["problemas", "--help"], respostas=None, ajuda=True),
    "C8": dict(titulo="ambiente --help", args=["ambiente", "--help"], respostas=None, ajuda=True),
}
# Os pares que devem terminar iguais, com as mesmas respostas: a tela e a flag.
PARES = (("A1", "B1"), ("A3", "B4"), ("A5", "B5"))

COMANDO = re.compile(r"^(?:\$\s*)?(?:npx\s|npm\s|node\s|python3?\s|sh\s|bash\s|prumo\s|PRUMO_\w+=|"
                     r"git\s+(?:add|commit|config|push|clone|init|remote|status|pull|checkout|switch|branch)\b|"
                     r"cd\s+\S)")
RE_CRASE = re.compile(r"`([^`]*)`")
RE_NPX = re.compile(r"(?:^|\s)npx\s.*$")
RE_MOLDURA = re.compile(r"^(?:\+-|[-=─]{3,})")
RE_DECORACAO = re.compile(r"^[\s│|◇◆✓✗!•▸▪]*(?:o\s{2,})?(?:\d+[.)]\s+|[a-d]\)\s+)?")
RE_FIM_DE_FRASE = re.compile(r"[.!?:]$")
RE_CONTINUA = re.compile(r"^[a-zà-ÿ(]")
RE_TABELA = re.compile(r"\S\s{3,}\S")
RE_INGLES = re.compile(r"^\s*(?:usage:|options:|optional arguments:|positional arguments:)|show this help message")
RE_COMECO_DO_FIM = re.compile(r"Instalado em|Instalação concluída")
RE_PENDENCIAS = re.compile(r"(\d+) pendência\(s\)")
RE_ITEM = re.compile(r"^(\d+)\.\s+(\S+)\s{2,}(.*)$")


def _decorar(linha):
    """A linha sem a moldura, o marcador e a numeração: o texto que o dev lê."""
    return RE_DECORACAO.sub("", linha.rstrip()).rstrip(" │|")


def carregar_termos(caminho=TERMOS):
    """Os termos do arquivo, um por linha (`#` comenta), como (termo, regex). Termo todo em maiúsculas
    (ID, GRUPO, HARNESS) vale só em maiúsculas; os outros, sem diferença de caixa."""
    achados = []
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            termo = linha.split("#", 1)[0].strip()
            if not termo:
                continue
            corpo = re.escape(termo).replace(r"\ ", r"\s+")
            caixa = 0 if termo.isupper() else re.IGNORECASE
            achados.append((termo, re.compile(r"(?<!\w)" + corpo + r"(?!\w)", caixa)))
    return achados


def _fora_dos_parenteses(linha, fundo):
    """A linha com o que está entre parênteses trocado por espaço. fundo é a profundidade em que a linha
    começa, porque o parêntese pode abrir numa linha e fechar na outra; devolve também a em que ela termina."""
    saida = []
    for c in linha:
        if c == "(":
            fundo += 1
            saida.append(" ")
        elif c == ")" and fundo:
            fundo -= 1
            saida.append(" ")
        else:
            saida.append(" " if fundo else c)
    return "".join(saida), fundo


def _sem_comando(linha):
    """A linha sem o comando copiável: o que está entre crases e é um comando, e o `npx ...` até o fim."""
    linha = RE_CRASE.sub(lambda m: " " if COMANDO.match(m.group(1).strip()) else m.group(0), linha)
    return RE_NPX.sub(" ", linha)


def termos_soltos(texto, termos):
    """As linhas com termo da lista, sem explicação: o termo solto conta; o entre parênteses e o do comando
    copiável não. Devolve [{"linha": texto, "termos": [os achados]}], cada linha distinta uma vez."""
    achados, vistas, fundo = [], set(), 0
    for bruta in texto.splitlines():
        linha = _decorar(bruta)
        if not linha:
            fundo = 0
            continue
        if linha in vistas or COMANDO.match(linha):
            continue
        vistas.add(linha)
        visivel, fundo = _fora_dos_parenteses(linha, fundo)
        visivel = _sem_comando(visivel)
        dentro = [termo for termo, regex in termos if regex.search(visivel)]
        if dentro:
            achados.append({"linha": linha, "termos": dentro})
    return achados


def _palavras(frase):
    return len([t for t in frase.split() if re.search(r"\w", t)])


def frases_longas(texto, limite=LIMITE_PALAVRAS):
    """As frases com mais de `limite` palavras. As linhas do mesmo parágrafo se juntam (a linha que continua
    a anterior começa em minúscula e a anterior não fecha frase); linha de comando, de moldura e de colunas
    (três espaços entre dois textos) ficam de fora ou sozinhas. A frase acaba em ponto, "!" ou "?"."""
    blocos, anterior_solta = [], False
    for bruta in texto.splitlines():
        linha = _decorar(bruta)
        if not linha or COMANDO.match(linha) or RE_MOLDURA.match(bruta.strip()):
            anterior_solta = False
            continue
        tabela = bool(RE_TABELA.search(linha))
        if (blocos and anterior_solta and not tabela and not RE_FIM_DE_FRASE.search(blocos[-1])
                and RE_CONTINUA.match(linha)):
            blocos[-1] += " " + linha
        else:
            blocos.append(linha)
        anterior_solta = not tabela
    longas = []
    for bloco in blocos:
        for pedaco in re.split(r"(?<=[.!?])\s+| · ", bloco):
            if _palavras(pedaco) > limite and pedaco not in longas:
                longas.append(pedaco)
    return longas


def linhas_em_ingles(texto):
    """As linhas da ajuda que o argparse escreve em inglês."""
    return [linha.strip() for linha in texto.splitlines() if RE_INGLES.search(linha)]


def falta_voce(texto):
    """O bloco "Falta você": da linha do título até o aviso de abrir o assistente, o próximo passo, o rodapé
    ou o fim. Vazio quando não há o bloco."""
    bloco, dentro = [], False
    for bruta in texto.splitlines():
        if not dentro:
            dentro = "Falta você" in bruta
            if dentro:
                bloco.append(_decorar(bruta))
            continue
        if re.match(r"^\s*o\s{2,}\S|^Próximo passo|npmjs\.com", bruta):
            break
        bloco.append(bruta.strip(" │|").rstrip() if bruta.strip(" │|") else "")
    while bloco and not bloco[-1]:
        bloco.pop()
    return bloco


def pendencias(texto):
    """As pendências que a saída lista: {"total": n, "por_categoria": {...}, "itens": [...]}. total é None
    quando a saída não traz a contagem. O --simular lista dois grupos (o do agente e o do dev): o total soma."""
    achou = [int(n) for n in RE_PENDENCIAS.findall(texto)]
    itens = []
    for bruta in texto.splitlines():
        item = RE_ITEM.match(bruta.strip(" │|").strip())
        if item and item.group(2).isalpha() and achou:
            itens.append(item.group(1) + ". " + item.group(2) + "  " + item.group(3).strip())
    categorias = {}
    for item in itens:
        categoria = item.split(". ", 1)[1].split()[0]
        categorias[categoria] = categorias.get(categoria, 0) + 1
    return {"total": sum(achou) if achou else None, "por_categoria": categorias, "itens": itens}


def fim_do(texto):
    """As linhas do fim: da linha "Instalado em" ou "Instalação concluída" até o último texto. Sem essa
    linha (a ajuda, o ambiente), é a saída inteira."""
    linhas = texto.splitlines()
    for i, linha in enumerate(linhas):
        if RE_COMECO_DO_FIM.search(linha):
            linhas = linhas[i:]
            break
    return [linha.rstrip() for linha in linhas if linha.strip()]


def normalizar(linhas, bases):
    """O fim sem o que muda de corrida para corrida: a pasta de cada corrida, o tempo e o código do ambiente.
    Sai também o aviso do assistente que não respondeu, que só a tela dá: a flag não testa o assistente."""
    saida = []
    for linha in linhas:
        if linha.endswith("não respondeu ao --version."):
            continue
        for base in bases:
            for forma in (base, base.replace(os.sep, "-")):
                linha = linha.replace(forma, "<pasta>")
        linha = re.sub(r"\d+,\d+ s", "<t> s", linha)
        linha = re.sub(r"proj-[0-9a-f]{8}", "proj-<id>", linha)
        saida.append(linha)
    return saida


def comparar(fim_a, fim_b):
    """[] se os dois fins são iguais; senão, as linhas que diferem, no formato do diff."""
    return list(difflib.unified_diff(fim_a, fim_b, "tela", "flag", lineterm="", n=0))


def analisar(bruto, ajuda=False, termos=None):
    """Mede a saída de um cenário: o dicionário com as telas, o fim e as contagens."""
    texto = "\n".join(driver.quadros(bruto))
    return {
        "telas": driver.telas(bruto),
        "texto": texto,
        "fim": fim_do(texto),
        "termos": termos_soltos(texto, termos if termos is not None else carregar_termos()),
        "frases_longas": [] if ajuda else frases_longas(texto),
        "falta_voce": falta_voce(texto),
        "ingles": linhas_em_ingles(texto) if ajuda else [],
        "pendencias": pendencias(texto),
    }


def _escrever(caminho, conteudo, modo=0o644):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo)
    os.chmod(caminho, modo)


def montar_ambiente(runtimes):
    """Uma pasta nova com o HOME, o repositório de um commit e os binários falsos. Devolve (base, repo, env)."""
    base = os.path.realpath(tempfile.mkdtemp(prefix="aud-"))
    home, repo, bin_ = (os.path.join(base, nome) for nome in ("home", "proj", "bin"))
    for pasta in (home, repo, bin_):
        os.makedirs(pasta)
    gitconfig = os.path.join(base, "gitconfig")
    _escrever(gitconfig, "[user]\n\tname = Teste\n\temail = teste@example.com\n[init]\n\tdefaultBranch = main\n")
    # não responde ao --version: o fim não pergunta se é para abrir, e a corrida mede a lista inteira
    _escrever(os.path.join(bin_, "claude-falso"), '#!/bin/sh\n[ "$1" = --version ] && exit 1\nexit 0\n', 0o755)
    _escrever(os.path.join(bin_, "opencode-falso"),
              "#!/bin/sh\nif [ \"$1\" = models ]; then\n  echo 'google/gemini-x'\n  echo 'google/gemini-mini'\n"
              "  exit 0\nfi\nexit 2\n", 0o755)
    env = {k: os.environ[k] for k in ("PATH", "TMPDIR", "LANG") if k in os.environ}
    env.update(HOME=home, TERM="xterm-256color", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_GLOBAL=gitconfig, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=os.devnull,
               PRUMO_CLAUDE=os.path.join(bin_, "claude-falso" if "claude" in CONJUNTOS[runtimes] else "sem-claude"),
               PRUMO_OPENCODE=os.path.join(
                   bin_, "opencode-falso" if "opencode" in CONJUNTOS[runtimes] else "sem-opencode"))
    _escrever(os.path.join(repo, "README.md"), "# projeto de prova\n")
    for comando in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-q", "-m", "inicio"]):
        subprocess.run(comando, cwd=repo, env=env, check=True, stdout=subprocess.DEVNULL)
    return base, repo, env


@contextlib.contextmanager
def corrida_nova(runtimes):
    """Um ambiente novo para uma corrida (base, repo, env); a pasta some no fim."""
    base, repo, env = montar_ambiente(runtimes)
    try:
        yield base, repo, env
    finally:
        shutil.rmtree(base, ignore_errors=True)


def pendencias_sem_terminal(comando, args, runtimes, prazo=120):
    """Roda o comando de novo, num ambiente novo e sem terminal (a saída vai para um pipe, que é como um
    script lê o comando), e devolve as pendências que ele lista."""
    with corrida_nova(runtimes) as (_, repo, env):
        feito = subprocess.run(comando + args, cwd=repo, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=prazo)
        return pendencias(driver.limpar(feito.stdout))


def medir_cenario(ident, prumo, runtimes="ambos", termos=None):
    """Roda um cenário e devolve os dados: id, titulo, comando, codigo, travou, erro, sem_tela, base de
    normalização do fim e o resto de analisar(). A pasta da corrida some no fim."""
    cenario = CENARIOS[ident]
    args = list(cenario["args"])
    if cenario.get("rt"):
        escolhidos = CONJUNTOS[runtimes][:1] if cenario["rt"] == "primeiro" else CONJUNTOS[runtimes]
        args += ["--runtimes", ",".join(escolhidos)]
    with corrida_nova(runtimes) as (base, repo, env):
        comando = shlex.split(prumo)
        erro_preparo = None
        for passo in cenario.get("preparo", []):
            passo = passo + ["--runtimes", CONJUNTOS[runtimes][0]]
            feito = subprocess.run(comando + passo, cwd=repo, env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
            if feito.returncode != 0:
                erro_preparo = "o preparo %s saiu com %d: %s" % (" ".join(passo), feito.returncode,
                                                                 feito.stderr.strip()[:200])
        corrida = driver.rodar(comando + args, env, repo, cenario["respostas"])
        medida = analisar(corrida["bruto"], cenario.get("ajuda", False), termos)
        if cenario.get("pipe") and corrida["erro"] is None:
            medida["pendencias"] = pendencias_sem_terminal(comando, args, runtimes)
        medida["fim_normalizado"] = normalizar(medida["fim"], [base, repo])
        medida.update(id=ident, titulo=cenario["titulo"], runtimes=runtimes,
                      comando=" ".join(comando + args), codigo=corrida["codigo"], travou=corrida["travou"],
                      erro=erro_preparo or corrida["erro"], sem_tela=corrida["sem_tela"])
        return medida


def medir(prumo, runtimes="ambos", ids=None, termos=None):
    """Roda os cenários pedidos (todos, sem `ids`) e os pares que ficam inteiros. Devolve
    {"cenarios": {id: dados}, "pares": {"A1 x B1": [] ou o diff}}."""
    ids = list(CENARIOS) if not ids else list(ids)
    termos = termos if termos is not None else carregar_termos()
    resultados = {ident: medir_cenario(ident, prumo, runtimes, termos) for ident in ids}
    pares = {"%s x %s" % (a, b): comparar(resultados[a]["fim_normalizado"], resultados[b]["fim_normalizado"])
             for a, b in PARES if a in resultados and b in resultados}
    return {"cenarios": resultados, "pares": pares}


def _bloco(titulo, linhas, limite=160):
    print("  %s (%d)" % (titulo, len(linhas)))
    for linha in linhas:
        print("    - " + (linha if len(linha) <= limite else linha[:limite - 1] + "…"))


def imprimir(resultado):
    """A saída de medir(), por cenário e por par."""
    for ident, dados in resultado["cenarios"].items():
        marca = "" if not (dados["travou"] or dados["erro"]) else "  [ATENÇÃO: %s]" % (
            dados["erro"] or "o comando não acabou no prazo")
        print("== %s  %s  (código %s)%s" % (ident, dados["titulo"], dados["codigo"], marca))
        print("  $ " + dados["comando"].replace(RAIZ, "<kit>"))
        if dados["sem_tela"]:
            print("  respostas sem tela: " + "; ".join(dados["sem_tela"]))
        _bloco("telas de pergunta", dados["telas"])
        print("  fim: %d linha(s)" % len(dados["fim"]))
        _bloco("linhas com termo sem explicação",
               ["%s   [%s]" % (t["linha"], ", ".join(t["termos"])) for t in dados["termos"]])
        _bloco("frases com mais de %d palavras" % LIMITE_PALAVRAS, dados["frases_longas"])
        _bloco("Falta você", dados["falta_voce"])
        _bloco("linhas em inglês na ajuda", dados["ingles"])
        pend = dados["pendencias"]
        if pend["total"] is not None:
            print("  pendências: %d, por categoria %s" % (pend["total"], pend["por_categoria"]))
            _bloco("pendências listadas", pend["itens"])
    for nome, diferenca in resultado["pares"].items():
        if diferenca:
            print("== par %s: diferente" % nome)
            for linha in diferenca:
                print("    " + linha)
        else:
            print("== par %s: igual" % nome)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Roda a auditoria do instalador e mede o que o dev lê.")
    ap.add_argument("--prumo", default="node " + shlex.quote(os.path.join(RAIZ, "bin", "prumo.mjs")),
                    help="o comando que roda o kit; padrão: o bin/prumo.mjs desta árvore")
    ap.add_argument("--runtimes", choices=tuple(CONJUNTOS), default="ambos",
                    help="os assistentes da máquina de prova; padrão: ambos")
    ap.add_argument("--cenario", default="todos", help="os ids, separados por vírgula; padrão: todos")
    dado = ap.parse_args(argv)
    ids = None if dado.cenario == "todos" else [i.strip() for i in dado.cenario.split(",") if i.strip()]
    desconhecidos = [i for i in (ids or []) if i not in CENARIOS]
    if desconhecidos:
        ap.error("cenário desconhecido: %s (os que existem: %s)" % (", ".join(desconhecidos), ", ".join(CENARIOS)))
    resultado = medir(dado.prumo, dado.runtimes, ids)
    imprimir(resultado)
    problema = [i for i, d in resultado["cenarios"].items() if d["travou"] or d["erro"]]
    return 1 if problema else 0


if __name__ == "__main__":
    sys.exit(main())
