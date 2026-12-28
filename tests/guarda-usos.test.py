#!/usr/bin/env python3
"""Harness dos usos da guarda: o que cada comando lê, escreve e recebe pelo cano, e onde o programa de dentro começa.

Cobre as palavras como o shell as vê (aspas juntadas, `$'..'`, variável expandida até dentro da palavra, por ramo do
`for` e do `if`), o texto expandido que não é relido como comando, a leitura e a escrita por redirecionamento, o cano, o
`find -exec sh -c`, o NaoLi, o `visiveis` (o que o leitor não lê
inteiro não some), e que nenhuma lista de programa ou de opção mora em código: tudo vem dos dados. Confere
também o teto de 600 linhas, a sintaxe do Python 3.8 e que o módulo não carrega o que o protótipo tinha sem chamador.
"""
import ast
import copy
import os
import sys

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
sys.path.insert(0, PACOTE)
import dados  # noqa: E402
import leitor  # noqa: E402
import usos as pacote  # noqa: E402
from leitor import NaoLi  # noqa: E402

PROGRAMAS = dados.carregar()[0]
PASTA = "/proj"
TETO = 600
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def usos(texto, programas=None):
    return pacote.usos(texto, PASTA, programas)


def de(texto, programa, programas=None):
    """O primeiro uso do programa."""
    return next((u for u in usos(texto, programas) if u.programa == programa), None)


def palavras(texto, programa):
    uso = de(texto, programa)
    return [str(p) for p in uso.palavras] if uso else None


def primeiro(texto, programas=None):
    """O primeiro uso: o de um lançador que roda texto (ssh) tem como programa o próprio texto."""
    return usos(texto, programas)[0]


def nao_leu(texto):
    try:
        usos(texto)
    except NaoLi:
        return True
    return False


# ---- as palavras como o shell as vê (o que o segredo recebe)
raw = [c.palavras for t, c in leitor.eventos("x=.en; cat ${x}v", PROGRAMAS) if t == "cmd" and c.palavras]
conferir("antes: o leitor sozinho entrega ${x}v, sem o nome do arquivo", raw == [["cat", "${x}v"]])
conferir("aspas juntadas: cat .en\"\"v chega como .env", palavras('cat .en""v', "cat") == ["cat", ".env"])
conferir("$'..' decodificado: cat $'.env'", palavras("cat $'.env'", "cat") == ["cat", ".env"])
conferir("variável dentro da palavra: x=.en; cat ${x}v", palavras("x=.en; cat ${x}v", "cat") == ["cat", ".env"])
conferir("variável sem chaves: f=.env; cat \"$f\"", palavras('f=.env; cat "$f"', "cat") == ["cat", ".env"])
conferir("variável no lugar do programa: c=cat; $c .env", palavras("c=cat; $c .env", "cat") == ["cat", ".env"])
conferir("variável desconhecida fica como está", palavras("cat ${y}v", "cat") == ["cat", "${y}v"])
conferir("a pasta vale como o $PWD", palavras("cat $PWD/.env", "cat") == ["cat", "/proj/.env"])
conferir("variável de vetor: x=(.env); cat ${x[0]}", palavras("x=(.env); cat ${x[0]}", "cat") == ["cat", ".env"])
conferir("variável vira outra: a=.en; b=${a}v; cat $b", palavras("a=.en; b=${a}v; cat $b", "cat") == ["cat", ".env"])
conferir("o texto sem variável guarda a palavra como está", palavras("cat a.txt", "cat") == ["cat", "a.txt"])

# ---- o texto original, para a mensagem
cat = de("x=.en; cat ${x}v", "cat")
conferir("a palavra expandida guarda o que o leitor entregou", cat.palavras[1].original == "${x}v")
conferir("a palavra sem variável guarda a si mesma", cat.palavras[0].original == "cat")
conferir("a palavra continua sendo texto", isinstance(cat.palavras[1], str) and cat.palavras[1] == ".env")
conferir("o arquivo de < expandido guarda o original", de("x=.en; cat < ${x}v", "cat").le[0].original == "${x}v")

# ---- o for e o if expandem por ramo
conferir("for: cada item vale", ".env" in de("for f in a .env; do cat $f; done", "cat").palavras[1].split())
conferir("for: o item colado a texto (${f}v)", ".env" in de("for f in .en .e; do cat ${f}v; done", "cat").palavras[1].split())
ramo = de("if t; then x=.env; else x=ok; fi; cat $x", "cat").palavras[1].split()
conferir("if/else: vale cada ramo", ".env" in ramo and "ok" in ramo)
ramo = de("if t; then x=.en; else x=.e; fi; cat ${x}v", "cat").palavras[1].split()
conferir("if/else: cada ramo colado a texto", ".env" in ramo and ".ev" in ramo)
conferir("o valor repetido não se repete", palavras("x=a; x=a; echo $x", "echo") == ["echo", "a"])
conferir("variáveis demais numa palavra só: NaoLi", nao_leu("if t; then x=1; else x=2; fi; cat " + "${x}" * 9))
conferir("variáveis até o limite ainda lê", not nao_leu("if t; then x=1; else x=2; fi; cat " + "${x}" * 8))

# ---- o texto expandido não é relido como comando
lidos = usos("x='rm -rf b'; cat $x")
conferir("o valor da variável fica uma palavra só", [str(p) for p in lidos[-1].palavras] == ["cat", "rm -rf b"])
conferir("o valor da variável não vira comando", [u.programa for u in lidos] == ["", "cat"])
conferir("o ; dentro do valor não separa comandos", [u.programa for u in usos("x='a; rm b'; cat $x")] == ["", "cat"])
conferir("o texto entre aspas ainda é relido como comando, com as variáveis do texto",
         [str(p) for p in de("x=.env; ssh h \"cat $x\"", "cat").palavras] == ["cat", ".env"])

# ---- o NaoLi
conferir("NaoLi: aspa sem fim", nao_leu("echo 'a"))
conferir("NaoLi: o shell que roda o que só rodando se sabe", nao_leu("sed s/a/b/ x | sh"))
conferir("NaoLi: parêntese que não abriu", nao_leu("cat )"))
conferir("o texto de dentro que o leitor não lê não derruba o de fora", not nao_leu("echo a; cat 'b (c'"))

# ---- ler e escrever por redirecionamento
conferir("< é o que lê", de("cat < .env", "cat").le == [".env"])
conferir("< expandido", de("x=.en; cat < ${x}v", "cat").le == [".env"])
conferir("> é o que escreve", de("echo oi > .env", "echo").escreve == [".env"])
conferir(">> é o que escreve", de("echo oi >> .env", "echo").escreve == [".env"])
conferir("a redireção de um grupo é o que ele escreve", [u.escreve for u in usos("{ a; b; } > .env")] == [[], [], [".env"]])

# ---- a pasta de cada comando
conferir("a pasta acompanha o cd, e o $PWD também",
         [(u.pasta, u.palavras[-1]) for u in usos("cd /tmp; cat $PWD/x")] == [("/proj", "/tmp"), ("/tmp", "/tmp/x")])
conferir("o cd de dentro do parêntese não muda a pasta de fora", [u.pasta for u in usos("(cd /tmp; ls); cat x")][-1] == "/proj")
conferir("depois do cd que só o shell resolve, a pasta é desconhecida e o $PWD fica como está",
         [(u.pasta, u.palavras[-1]) for u in usos("cd $X; cat $PWD/x")][-1] == (None, "$PWD/x"))
conferir("os NOME=valor da frente ficam em atribuicoes, os do env também",
         [de("A=1 cmd x", "cmd").atribuicoes, de("env B=2 cmd x", "cmd").atribuicoes] == [["A=1"], ["B=2"]])
conferir("o texto já escrito que o comando recebe fica em escritos",
         [de("cat <<< oi", "cat").escritos, de("echo oi | cat", "cat").escritos] == [["oi"], ["oi"]])
conferir("> expandido e de aspas juntadas", de('x=.en; echo oi > ${x}v', "echo").escreve == [".env"]
         and de('echo oi > .en""v', "echo").escreve == [".env"])
conferir("sem redireção, nada lê nem escreve", de("cat a", "cat").le == [] and de("cat a", "cat").escreve == [])

# ---- o que o programa recebe pelo cano e por heredoc
conferir("cano: o texto que o echo escreve chega ao xargs", ".env" in de("echo .env | xargs cat", "cat").recebe)
conferir("cano: o texto expandido chega ao xargs", ".env" in de("x=.env; echo $x | xargs cat", "cat").recebe)
conferir("cano: o comando de quem escreve também chega (ls | xargs cat)", "ls" in de("ls | xargs cat", "cat").recebe)
conferir("cano: o comando do começo da cadeia chega", "find . -name .env" in de("find . -name .env | sort | xargs cat", "cat").recebe)
conferir("o cano para quem só mostra não recebe nada", de("echo .env | cat", "cat").recebe == [])
conferir("heredoc para quem só mostra não recebe nada", de("cat <<EOF\n.env\nEOF", "cat").recebe == [])
conferir("here-string para quem executa: recebe", ".env" in " ".join(de("python3 <<< 'open(\".env\")'", "python3").recebe))
conferir("heredoc para quem executa: recebe", ".env" in " ".join(de("python3 <<EOF\nopen('.env')\nEOF", "python3").recebe))
conferir("o heredoc expandido", ".env" in " ".join(de("x=.env; python3 <<EOF\nopen('$x')\nEOF", "python3").recebe))
conferir("tee >(cat): a saída do cano vai a outro programa", de("echo x | tee >(cat)", "tee").recebe != [])
conferir("tee sem >(): só guarda o que recebe", de("echo x | tee a", "tee").recebe == [])
conferir("tee >(bash): o shell que roda o que outro programa imprime é NaoLi", nao_leu("echo x | tee >(bash)"))
conferir("xargs: o comando de dentro é o programa, e o que chega pelo cano é recebido", de("echo a | xargs cat", "cat").recebe != [])

# ---- onde o programa de dentro começa
conferir("sudo", de("sudo cat .env", "cat").inicio == 1)
conferir("sudo com opção que leva valor", de("sudo -u root cat .env", "cat").inicio == 3)
conferir("env com atribuição", de("env A=1 cat .env", "cat").inicio == 2)
conferir("docker exec: o container solto fica antes", de("docker exec app test -f .env", "test").inicio == 3)
conferir("docker compose exec: dois nomes e o serviço", de("docker compose exec app cat .env", "cat").inicio == 4)
conferir("-- fecha as opções do lançador", de("sudo -- cat .env", "cat").inicio == 2)
conferir("lançador sem comando de dentro fica nele mesmo", de("sudo -u", "sudo").inicio == 0)
conferir("sem lançador, começa no 0", de("cat .env", "cat").inicio == 0)

# ---- o que o programa só mostra ou procura
conferir("echo: tudo é texto", de("echo .env", "echo").so_texto == {1})
conferir("git commit -m: a mensagem é texto", 3 in de("git commit -m 'x .env'", "git").so_texto)
conferir("git commit -am: a mensagem é texto", 3 in de("git commit -am 'x .env'", "git").so_texto)
conferir("git commit -mTEXTO colado: é texto", 2 in de("git commit -mfoo", "git").so_texto)
conferir("git log -- .env: o arquivo não é texto", 3 not in de("git log -- .env", "git").so_texto)
conferir("grep: o padrão é texto, o arquivo não", de("grep .env a.txt", "grep").so_texto == {1})
conferir("grep -e: o valor é texto", de("grep -e .env a.txt", "grep").so_texto == {2})
conferir("grep -ie: o valor é texto", de("grep -ie .env a.txt", "grep").so_texto == {2})
conferir("grep -ePADRAO colado: é texto", de("grep -e.env a.txt", "grep").so_texto == {1})
conferir("grep -f: o valor é arquivo, e o solto depois também", de("grep -f p.txt .env", "grep").so_texto == set())
conferir("grep --file=: o valor não é texto", 1 not in de("grep --file=.env x", "grep").so_texto)
conferir("grep --regexp=PADRAO: é texto", 1 in de("grep --regexp=.env a", "grep").so_texto)
conferir("git grep: o padrão é texto", 3 in de("git grep -n .env", "git").so_texto)
conferir("gh pr create --title: é texto", 4 in de("gh pr create --title x.env", "gh").so_texto)
conferir("cat não tem texto", de("cat .env", "cat").so_texto == set())
conferir("programa que roda texto: o texto é conferido por dentro e sai das palavras",
         2 in primeiro("ssh h 'test -f .env'").so_texto and de("ssh h 'test -f .env'", "test") is not None)
conferir("ssh atrás de um lançador também", 3 in primeiro("sudo ssh h 'test -f .env'").so_texto)
conferir("sh -c: o texto aberto pelo leitor sai das palavras e é conferido comando a comando",
         2 in de("sh -c 'cat .env'", "sh").so_texto and palavras("sh -c 'cat .env'", "cat") == ["cat", ".env"])
conferir("sh -c com variável no texto", palavras("x=.en; sh -c 'cat ${x}v'", "cat") == ["cat", ".env"])
conferir("a palavra aberta que o leitor entregou com variável também sai das palavras",
         2 in de("x=.env; sh -c \"cat $x\"", "sh").so_texto)
conferir("programa desconhecido com espaço na palavra: conferido por dentro e a palavra fica",
         de("meuprog 'cat .env'", "cat") is not None and 1 not in primeiro("meuprog 'cat .env'").so_texto)

# ---- find -exec sh -c: o leitor lê o `.` de `find .` como builtin, e o texto se relê aqui
exec_sh = usos("find . -exec sh -c 'cat .env' \\;")
conferir("find . -exec sh -c: o cat de dentro aparece", any(u.programa == "cat" and ".env" in u.palavras for u in exec_sh))
conferir("find . -exec sh -c: o cat de dentro é conferido", any(u.programa == "cat" and u.conferidas() for u in exec_sh))

# ---- a pasta
conferir("sem pasta, o $PWD fica como está", [str(p) for p in pacote.usos("cat $PWD", "")[0].palavras] == ["cat", "$PWD"])

# ---- tudo vem dos dados: troco a lista no dado e o comportamento muda
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_texto"]["tudo"].append("meuecho")
conferir("dados: so_texto.tudo", de("meuecho .env", "meuecho", mudado).so_texto == {1}
         and de("meuecho .env", "meuecho").so_texto == set())
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_texto"]["opcoes"]["git"].append("--meu")
conferir("dados: so_texto.opcoes", 3 in de("git log --meu .env", "git", mudado).so_texto
         and 3 not in de("git log --meu .env", "git").so_texto)
mudado = copy.deepcopy(PROGRAMAS)
mudado["so_texto"]["entrada"].append("meucat")
conferir("dados: so_texto.entrada", de("echo a | meucat", "meucat", mudado).recebe == []
         and de("echo a | meucat", "meucat").recebe != [])
mudado = copy.deepcopy(PROGRAMAS)
mudado["padrao"].append("meugrep")
conferir("dados: padrao", de("meugrep .env a", "meugrep", mudado).so_texto == {1}
         and de("meugrep .env a", "meugrep").so_texto == set())
mudado = copy.deepcopy(PROGRAMAS)
mudado["da_o_padrao"].append("--padrao")
conferir("dados: da_o_padrao", 3 in de("grep a --padrao .env", "grep", mudado).so_texto
         and 3 not in de("grep a --padrao .env", "grep").so_texto)
mudado = copy.deepcopy(PROGRAMAS)
mudado["da_arquivo"].append("--lista")
conferir("dados: da_arquivo", 2 not in de("grep --lista p .env", "grep", mudado).so_texto
         and 2 in de("grep --lista p .env", "grep").so_texto)
mudado = copy.deepcopy(PROGRAMAS)
mudado["git_le_mensagem"].append("meucmd")
conferir("dados: git_le_mensagem", de("echo a | git meucmd", "git", mudado).recebe == []
         and de("echo a | git meucmd", "git").recebe != [])
mudado = copy.deepcopy(PROGRAMAS)
mudado["lancadores"]["meusudo"] = {"soltos": 1, "com_valor": ["--em"]}
conferir("dados: lancadores", de("meusudo --em x alvo cat .env", "cat", mudado).inicio == 4
         and de("meusudo --em x alvo cat .env", "meusudo").inicio == 0)
mudado = copy.deepcopy(PROGRAMAS)
mudado["roda_texto"].append("meurun")
conferir("dados: roda_texto", 1 in primeiro("meurun 'cat .env'", mudado).so_texto
         and 1 not in primeiro("meurun 'cat .env'").so_texto)

# ---- o visiveis: o que o leitor não lê não some
def visiveis(texto):
    return pacote.visiveis(texto, PASTA, PROGRAMAS)


def mostra(texto, programa="meucmd"):
    """O programa aparece como comando lido?"""
    return any(u.programa == programa and u.lido for u in visiveis(texto))


def por_palavra(texto):
    """As palavras de cada Uso do que não se leu como comando."""
    return [[str(p) for p in u.palavras] for u in visiveis(texto) if not u.lido]


conferir("o comando ao lado do `x | sh` de dentro do ssh aparece", mostra("ssh h 'meucmd alvo; foo | sh'"))
conferir("o usos() segue como antes: ali o comando de dentro não aparece", de("ssh h 'meucmd alvo; foo | sh'", "meucmd") is None)
conferir("o comando ao lado do `x | sh` de fora aparece, onde o usos() é NaoLi",
         mostra("meucmd alvo; foo | sh") and nao_leu("meucmd alvo; foo | sh"))
BLOCO = "sh <<'EOF'\nmeucmd alvo\nEOF\n"
conferir("o bloco entregue ao shell abre mesmo ao lado de um pedaço ilegível",
         all(mostra(BLOCO + resto) for resto in ("foo | sh", "ssh h 'cat )'", "ssh h 'foo | sh'")))
conferir("o que o echo entrega ao shell também abre", mostra("echo 'meucmd alvo' | sh; foo | sh"))
conferir("o texto de dentro que não se lê vira palavras",
         por_palavra("ssh h 'meucmd (alvo'") == [["meucmd", "alvo"]]
         and [u.recebe for u in visiveis("ssh h 'meucmd (alvo'") if not u.lido] == [["meucmd (alvo"]])
conferir("a linha que nem sem os shells se lê vira palavras, sem levantar", por_palavra("meucmd 'alvo") == [["meucmd", "alvo"]])
conferir("variáveis demais: vira palavras, sem levantar",
         por_palavra("if t; then x=1; else x=2; fi; meucmd " + "${x}" * 9) != [])
FUNDA = "meucmd alvo"
for nivel in range(pacote.FUNDO + 2):
    FUNDA = "bash <<'E%d'\n%s\nE%d\nfoo | sh" % (nivel, FUNDA, nivel)
conferir("além do FUNDO, o que se entrega ao shell vira palavras, e não some",
         not mostra(FUNDA) and any("meucmd" in ps for ps in por_palavra(FUNDA)))
conferir("o que se lê sai igual pelos dois",
         [(u.lido, u.palavras) for u in visiveis("x=a; ssh h 'cat $x' | wc -l")]
         == [(True, u.palavras) for u in usos("x=a; ssh h 'cat $x' | wc -l")])

# ---- o módulo
with open(os.path.join(PACOTE, "usos.py"), encoding="utf-8") as f:
    fonte = f.read()
arvore = ast.parse(fonte, "usos.py", feature_version=(3, 8))
conferir("usos.py: ate %d linhas" % TETO, len(fonte.splitlines()) <= TETO)
conferir("usos.py: sem removeprefix, removesuffix nem match",
         not any(x in fonte for x in (".removeprefix(", ".removesuffix(", "\nmatch ")))
colecoes = [n for n in ast.walk(arvore) if isinstance(n, (ast.Set, ast.List, ast.Tuple))
            and sum(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts) >= 2]
conferir("usos.py: nenhuma lista de nomes de programa ou de opção em código (%s)" % [n.lineno for n in colecoes], not colecoes)
conferir("usos.py: nenhum mapa de nomes em código",
         not [n for n in ast.walk(arvore) if isinstance(n, ast.Dict) and len(n.keys) >= 2])
conferir("o Uso tem só o que o segredo chama, na mesma ordem, e sem dataclass",
         list(vars(pacote.Uso(["x"]))) == ["palavras", "inicio", "so_texto", "le", "escreve", "recebe"]
         and "from dataclasses" not in fonte and "@dataclass" not in fonte)
uso_a, uso_b = pacote.Uso(["a"]), pacote.Uso(["b"])
uso_a.le.append("x")
uso_a.escreve.append("y")
uso_a.recebe.append("z")
uso_a.so_texto.add(1)
conferir("dois Uso não dividem a mesma lista nem o mesmo conjunto (default mutável)",
         uso_b.le == [] and uso_b.escreve == [] and uso_b.recebe == [] and uso_b.so_texto == set())
conferir("nada do protótipo sem chamador entrou",
         not any(hasattr(pacote, n) for n in ("TEXTO", "PADRAO", "LANCADORES", "RODA_TEXTO", "EXEC", "ENTRADA_E_TEXTO",
                                              "EXECUTA_TEXTO", "TUDO", "DA_O_PADRAO", "DA_ARQUIVO", "GIT_LE_MENSAGEM",
                                              "entregues", "inicios_de")))
conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])

falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-usos: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
