#!/usr/bin/env python3
"""Harness do leitor de shell da guarda: que comandos o shell rodaria, e não que texto foi escrito.

Cobre o léxico (aspas, escapes, $'..', heredoc), a estrutura (cano, listas, subshell, $(...)), os lançadores que abrem
um shell (sh -c, sudo, docker exec, xargs, find -exec) e o NaoLi. Confere também o teto de 600 linhas por módulo, a sintaxe
do Python 3.8 e que a API do pacote não carrega o que o protótipo tinha sem chamador.
"""
import ast
import os
import shlex
import sys

sys.dont_write_bytecode = True                  # rodar o teste não pode deixar __pycache__ no pacote

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACOTE = os.path.join(KIT, "pecas", "claude", "hooks", "guarda")
sys.path.insert(0, PACOTE)
import dados  # noqa: E402
import leitor as pacote  # noqa: E402
from leitor import NaoLi, escrito_por  # noqa: E402

PROGRAMAS = dados.carregar()[0]

TETO = 600
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def eventos(texto, programas=PROGRAMAS):
    return pacote.eventos(texto, programas)


def codigos(cmd, programas=PROGRAMAS):
    return pacote.codigos(cmd, programas)


def comandos(texto):
    """As palavras de cada comando, na ordem em que o shell os vê."""
    return [c.palavras for tipo, c in eventos(texto) if tipo == "cmd" and c.palavras]


def nao_leu(texto):
    try:
        eventos(texto)
    except NaoLi:
        return True
    return False


# ---- léxico: aspas e escapes
conferir("palavra simples", comandos("echo a b") == [["echo", "a", "b"]])
conferir("aspas simples guardam tudo, inclusive a barra", comandos("echo 'a b\\c $x'") == [["echo", "a b\\c $x"]])
conferir("aspas duplas juntam a palavra", comandos('echo "a  b" c') == [["echo", "a  b", "c"]])
conferir("aspas coladas formam uma palavra só", comandos("cat '.e'\"n\"v") == [["cat", ".env"]])
conferir("barra escapa o espaço", comandos("cat .e\\ nv") == [["cat", ".e nv"]])
conferir("barra dentro de aspas duplas só desfaz $ ` \" e a barra", comandos('echo "a\\"b\\$c\\nd"') == [["echo", 'a"b$c\\nd']])
conferir("barra no fim da linha continua o comando", comandos("cat \\\n.env") == [["cat", ".env"]])
conferir("a barra antes de uma letra a deixa só a letra", comandos("cat \\.env") == [["cat", ".env"]])
conferir("comentário não é comando", comandos("echo a # cat .env") == [["echo", "a"]])
conferir("variável fica como está, sem expandir", comandos("cat $HOME/.env ${x}v") == [["cat", "$HOME/.env", "${x}v"]])

# ---- léxico: $'..'
conferir("$'..' decodifica o hexadecimal e o unicode", comandos("cat $'\\x2e\\u0065nv'") == [["cat", ".env"]])
conferir("$'..' decodifica o octal", comandos("cat $'\\056env'") == [["cat", ".env"]])
conferir("$'..' decodifica o \\n e o \\t", comandos("echo $'a\\nb\\tc'") == [["echo", "a\nb\tc"]])
conferir("$'..' aceita a aspa simples escapada", comandos("echo $'it\\'s'") == [["echo", "it's"]])
conferir("$\"..\" é aspas duplas", comandos('echo $"a b"') == [["echo", "a b"]])
conferir("$'..' sem fim é NaoLi", nao_leu("echo $'abc"))

# ---- léxico: heredoc
texto = "cat <<EOF\nlinha 1\nlinha 2\nEOF\necho depois"
conferir("heredoc: o corpo não é comando", comandos(texto) == [["cat"], ["echo", "depois"]])
leu = [c for tipo, c in eventos(texto) if tipo == "cmd" and c.palavras[0] == "cat"][0]
conferir("heredoc: o corpo vai em textos", leu.textos == ["linha 1\nlinha 2"])
conferir("heredoc sem aspa na marca: o $(...) do corpo roda", comandos("cat <<EOF\nhoje $(date)\nEOF") == [["cat"], ["date"]])
conferir("heredoc com a marca entre aspas é texto puro", comandos("cat <<'EOF'\nhoje $(date)\nEOF") == [["cat"]])
conferir("heredoc <<- tira as tabulações da marca", comandos("cat <<-EOF\n\tx\n\tEOF\necho y") == [["cat"], ["echo", "y"]])
conferir("here-string vai em textos", [c.textos for tipo, c in eventos("cat <<< 'a b'") if c] == [["a b"]])

# ---- estrutura: cano, listas, subshell
conferir("cano separa os comandos", comandos("a | b | c") == [["a"], ["b"], ["c"]])
conferir("o cano liga o comando ao que escreve nele",
         [c.cano.palavras for tipo, c in eventos("a | b") if c and c.palavras == ["b"]] == [["a"]])
conferir("&&, || ; e & separam", comandos("a && b || c; d &") == [["a"], ["b"], ["c"], ["d"]])
conferir("a linha de baixo continua o cano", comandos("a |\nb") == [["a"], ["b"]])
conferir("subshell lê os comandos de dentro", comandos("(a; b) | c") == [["a"], ["b"], ["c"]])
conferir("a conta aritmética não é comando", comandos("echo $((1+2)) $(( x * 2 ))") == [["echo", "$(())", "$(())"]])
conferir("dois subshells colados não são conta", comandos("((a); (b))") == [["a"], ["b"]])
conferir("o ; entre aspas não separa", comandos("echo 'a; b' \"c | d\"") == [["echo", "a; b", "c | d"]])
conferir("if/while/for: o comando de dentro aparece", comandos("if a; then b; fi; while c; do d; done") ==
         [["a"], ["b"], ["c"], ["d"]])
conferir("for com lista vira atribuição da variável",
         [c.atribuicoes for tipo, c in eventos("for f in a b; do cat $f; done") if c and not c.palavras] == [["f=a b"]])
conferir("case: cada ramo aparece", comandos("case x in a) echo 1;; b|c) echo 2;; esac") == [["echo", "1"], ["echo", "2"]])
conferir("[[ ]]: && dentro não separa comando", comandos("[[ -f x && -f y ]] && echo ok") == [["echo", "ok"]])
conferir("função: o corpo é lido", comandos("f() { cat x; }; f") == [["cat", "x"], ["f"]])
conferir("atribuição antes do comando", [c.atribuicoes for tipo, c in eventos("A=1 B=2 cmd") if c] == [["A=1", "B=2"]])

# ---- estrutura: redireção
leu = [c for tipo, c in eventos("cmd <in >out 2>&1 >>log") if c][0]
conferir("redireção: entrada e saídas ficam à parte", (leu.palavras, leu.entradas, leu.saidas) ==
         (["cmd"], ["in"], [(">", "out"), (">>", "log")]))

conferir("redireção de um grupo: sai como um comando sem palavras, depois dos de dentro",
         [[(c.palavras, c.saidas) for _, c in eventos(t) if c] for t in ("{ a; b; } > f", "(a; b) > f", "if a; then b; fi > f")] ==
         [[(["a"], []), (["b"], []), ([], [(">", "f")])]] * 3)
conferir("redireção sem comando nenhum também sai", [(c.palavras, c.saidas) for _, c in eventos("> f") if c] == [([], [(">", "f")])])

# ---- estrutura: $(...), crase e <(...)
conferir("$(...) roda por dentro e deixa a marca na palavra", comandos("echo $(cat .env)") == [["cat", ".env"], ["echo", "$(cat)"]])
conferir("crase é $(...)", comandos("echo `cat .env`") == [["cat", ".env"], ["echo", "$(cat)"]])
conferir("$(...) dentro de aspas duplas roda", comandos('echo "a $(b c)"') == [["b", "c"], ["echo", "a $(b)"]])
conferir("$(...) dentro de aspas simples é texto", comandos("echo '$(b c)'") == [["echo", "$(b c)"]])
conferir("$(...) dentro de $(...)", comandos("echo $(a $(b))") == [["b"], ["a", "$(b)"], ["echo", "$(b)"]])
conferir("<(...) roda por dentro", comandos("diff <(a x) <(b y)") == [["a", "x"], ["b", "y"], ["diff", "<(a)", "<(b)"]])

# ---- lançadores: o texto que vira comando abre por dentro
conferir("sh -c abre o texto", comandos("sh -c 'cat .env'") == [["sh", "-c", "cat .env"], ["cat", ".env"]])
conferir("bash -lc abre o texto", comandos("bash -lc 'cat .env'")[-1] == ["cat", ".env"])
conferir("sudo bash -c abre o texto", comandos("sudo bash -c 'cat .env'")[-1] == ["cat", ".env"])
conferir("docker exec ... sh -c abre o texto", comandos("docker exec app sh -c 'cat .env'")[-1] == ["cat", ".env"])
conferir("xargs sh -c abre o texto", comandos("echo x | xargs sh -c 'cat .env'")[-1] == ["cat", ".env"])
conferir("find -exec sh -c abre o texto", comandos("find /tmp -exec sh -c 'cat .env' \\;")[-1] == ["cat", ".env"])
conferir("o texto aberto vem entre parênteses, como subshell",
         [t for t, _ in eventos("sh -c 'a'")] == ["cmd", "(", "cmd", ")"])
conferir("sh -c com texto em aspas aninhadas", comandos("sh -c \"sh -c 'cat .env'\"")[-1] == ["cat", ".env"])
conferir("eval abre o texto", comandos("eval 'cat .env'")[-1] == ["cat", ".env"])
conferir("source de um $(...) abre o que ele imprime", comandos("source <(echo 'cat .env')")[-1] == ["cat", ".env"])
conferir("trap abre o texto", comandos("trap 'cat .env' EXIT")[-1] == ["cat", ".env"])
conferir("env -S abre o texto", comandos("env -S 'bash -c x'")[-1] == ["x"])
conferir("echo 'cat .env' | sh abre o que o echo escreve", comandos("echo 'cat .env' | sh")[-1] == ["cat", ".env"])
conferir("printf | sh abre o que o printf escreve", comandos("printf '%s\\n' 'cat .env' | sh")[-1] == ["cat", ".env"])
conferir("heredoc para sh abre o corpo", comandos("sh <<EOF\ncat .env\nEOF")[-1] == ["cat", ".env"])
conferir("bash <(echo ...) abre o que o echo escreve", comandos("bash <(echo 'cat .env')")[-1] == ["cat", ".env"])
conferir("echo bash -c x é só texto: nada se abre", comandos("echo bash -c 'cat .env'") == [["echo", "bash", "-c", "cat .env"]])
conferir("bash arquivo.sh não abre nada", comandos("bash x.sh") == [["bash", "x.sh"]])
conferir("a API de codigos abre o -c de cada shell", all(codigos([c for t, c in eventos("%s -c 'a'" % sh) if c][0]) == ["a"]
                                                          for sh in ("sh", "bash", "zsh", "dash", "ksh", "ash")))
# Os nomes vêm do argumento, não do código: sem o bash nas tabelas, `bash -c` é só um programa; e `git` como só texto
# é o que faz `git log bash -c x` não abrir nada.
def ultimo(texto, programas):
    return [c.palavras for t, c in eventos(texto, programas) if t == "cmd" and c.palavras][-1]


sem_shell = dict(PROGRAMAS, shells=["sh"])
conferir("sem o bash em shells, bash -c nao abre nada", ultimo("bash -c 'cat .env'", PROGRAMAS) == ["cat", ".env"] and
         ultimo("bash -c 'cat .env'", sem_shell) == ["bash", "-c", "cat .env"])
sem_texto = dict(PROGRAMAS, recebe_texto=["git"])
conferir("sem echo em recebe_texto, echo bash -c abre o texto", ultimo("echo bash -c 'cat .env'", PROGRAMAS) == ["echo", "bash", "-c", "cat .env"]
         and ultimo("echo bash -c 'cat .env'", sem_texto) == ["cat", ".env"])
so_which = dict(PROGRAMAS, recebe_texto=["git"], so_procura=["which"])
sem_procura = dict(PROGRAMAS, recebe_texto=["git"], so_procura=["hash"])
conferir("sem which em so_procura, which bash -c abre o texto", ultimo("which bash -c 'cat .env'", so_which) == ["which", "bash", "-c", "cat .env"]
         and ultimo("which bash -c 'cat .env'", sem_procura) == ["cat", ".env"])

# ---- o que o comando escreve
unico = lambda texto: [c for tipo, c in eventos(texto) if c][0]  # noqa: E731
conferir("escrito_por: echo", escrito_por(unico("echo a b")) == ["a b"])
conferir("escrito_por: echo -e também traz o texto com os escapes desfeitos", escrito_por(unico("echo -e 'a\\nb'")) == ["a\\nb", "a\nb"])
conferir("escrito_por: printf com o formato reaplicado", escrito_por(unico("printf '%s\\n' a b")) == ["a\nb\n"])
conferir("escrito_por: programa que só rodando se sabe é None", escrito_por(unico("curl x")) is None)
conferir("escrito_por: sem comando é None", escrito_por(None) is None)

# ---- NaoLi
conferir("NaoLi: aspa simples sem fim", nao_leu("echo 'a"))
conferir("NaoLi: aspa dupla sem fim", nao_leu('echo "a'))
conferir("NaoLi: crase sem fim", nao_leu("echo `a"))
conferir("NaoLi: ${ sem fim", nao_leu("echo ${a"))
conferir("NaoLi: parêntese que não abriu", nao_leu("cat )"))
conferir("NaoLi: parêntese sem fechar", nao_leu("(a; b"))
conferir("NaoLi: [[ sem fim", nao_leu("[[ -f x"))
conferir("NaoLi: o shell que roda o que só rodando se sabe", nao_leu("sed s/a/b/ x | sh"))
conferir("NaoLi: $(...) fundo demais", nao_leu("echo " + "$(echo " * 60 + ")" * 60))
fundo = "cat .env"
for _ in range(12):
    fundo = "sh -c " + shlex.quote(fundo)
conferir("NaoLi: sh -c dentro de sh -c fundo demais", nao_leu(fundo))
conferir("sh -c dentro de sh -c até o limite ainda lê", not nao_leu("sh -c " + shlex.quote("sh -c 'cat .env'")))

# ---- o pacote
modulos = [os.path.join(PACOTE, "leitor", nome) for nome in ("__init__.py", "lexico.py", "estrutura.py")]
for caminho in modulos:
    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()
    nome = os.path.basename(caminho)
    conferir("%s: ate %d linhas" % (nome, TETO), len(fonte.splitlines()) <= TETO)
    try:
        ast.parse(fonte, caminho, feature_version=(3, 8))
        ok = True
    except SyntaxError:
        ok = False
    conferir("%s: sintaxe do Python 3.8" % nome, ok)
    conferir("%s: sem removeprefix, removesuffix nem match" % nome,
             not any(x in fonte for x in (".removeprefix(", ".removesuffix(", "\nmatch ")))

leitor = pacote

conferir("a API do pacote e so o que os usos chamam",
         sorted(n for n in dir(leitor) if not n.startswith("_") and n not in ("estrutura", "lexico")) ==
         ["NaoLi", "codigos", "escrito_por", "eventos"])
conferir("o leitor so tem a gramatica: nenhuma tabela de programa em codigo",
         not any(hasattr(leitor.estrutura, n) for n in ("SHELLS", "TEXTO", "PROCURA")))
conferir("nada do prototipo sem chamador entrou",
         not any(hasattr(leitor.estrutura, n) for n in ("limpo", "linhas", "do_comando", "main", "APAGA", "SQL", "instrucoes")))
conferir("rodar o teste nao deixa __pycache__ no pacote",
         not [r for r, ds, _ in os.walk(PACOTE) if "__pycache__" in ds])

falhas = [n for n, ok in casos if not ok]
for n, ok in casos:
    print(("ok     " if ok else "FALHA  ") + n)
print("guarda-leitor: %d caso(s), %d falha(s)" % (len(casos), len(falhas)))
sys.exit(1 if falhas else 0)
