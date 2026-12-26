"""O juiz das peças da trava: o comando que cita uma delas só passa se o programa só lê, ou se é a própria peça que roda.

As peças são a lista de guarda do projeto, os arquivos da trava e o settings.json (dados/pecas.json). Quem muda a lista é a
pessoa, no editor; o agente só soma regra, pelo `guarda.py --somar`.

- julga(lidos, pasta, raiz, tabela): o motivo, ou None. `lidos` são os Uso do motor; `raiz` é a pasta do projeto desta guarda.
- Valem as peças vivas, as da `raiz`: a cópia noutra pasta não é peça. A palavra vale pelo caminho que ela vira nas pastas em
  que o comando pode estar. Atrás de um lançador (docker exec, ssh), ou quando só o shell sabe a pasta (`$(pwd)/x`), o disco
  não responde, e vale o nome do caminho.
- A pasta em que uma peça mora vale como peça para quem tira, copia, extrai ou baixa. Para pôr outro arquivo ali, o destino
  diz o nome dele: `cp a.md .claude/a.md`.
- De quem copia, só o destino conta: a origem é lida.
- O comando do `xargs` e do `find -exec` é julgado como o direto, com a pasta de onde saem os nomes no lugar deles.
- O código entregue a um programa (python3 -c, heredoc) passa se cita a peça e não tem nada que escreva.
"""
import fnmatch
import itertools
import json
import os
import re

import dados
import disco
import usos

PEDACO = re.compile(r"[\w.$~*?{}\[\]/-]+")       # o que pode ser um caminho dentro de um texto de programa
TEXTO = re.compile(r"[\s('\"]")
ESCREVE = re.compile(r"['\"][wax]b?\+?b?['\"]|write|dump\(|remove|unlink|rename|replace|move|copy|truncate|rmtree|chmod|symlink|open\([^)]*mode|"
                     r"append|\b(?:rm|mv|cp|tee|sed)(?:Sync)?\b|>", re.I)
TIRA = re.compile(r"(?:rmtree|rename|move|rm)(?:Sync)?\(")
SEPARADO = r"['\"]([\w.*/-]+)['\"]"              # o caminho montado de textos separados: join('.claude', 'x'), Path('.claude') / 'x'
MONTADO = re.compile(r"(?:%s\s*\)?\s*[,/+]\s*)+%s" % (SEPARADO, SEPARADO))
SUBSTITUI = re.compile(r"\$\([^()]*\)|`[^`]*`")  # o que ela vira só o shell sabe; o comando de dentro é outro Uso, conferido à parte


def _aberta(palavra):
    """A palavra com `$@` no lugar da substituição de comando, até a mais de fora."""
    nova = SUBSTITUI.sub("$@", palavra)
    return palavra if nova == palavra else _aberta(nova)


def _de_onde(ps):
    """De onde saem os nomes que um comando entrega a outro: os operandos e, no find, só as pastas em que ele parte."""
    if os.path.basename(ps[0]) == "find":
        return list(itertools.takewhile(lambda p: not p.startswith(("-", "(", "!")), ps[1:])) or ["."]
    return [p for p in ps if not p.startswith("-")]


def _no_lugar(ps, marca, nomes):
    """O comando com os nomes que ele recebe no lugar da marca."""
    for p in ps:
        if p == marca:
            yield from nomes
        else:
            yield p.replace(marca, nomes[0])


class Pecas:
    def __init__(self, tabela, raiz):
        self.t, self.raiz, self.caminhos = tabela, os.path.realpath(raiz), tabela["caminhos"]
        self.pastas = {p for c in self.caminhos for p in (os.path.dirname(c), os.path.dirname(os.path.dirname(c))) if p}

    def _formas(self, palavra, pastas):
        """Os caminhos que a palavra pode ser, já relativos à raiz do projeto quando o disco responde."""
        palavra = _aberta(palavra.partition("=")[2] or palavra)
        if pastas is None:
            for forma in disco.formas(palavra):
                yield os.path.normpath(forma), False
            return
        for base in pastas:
            for caminho in disco.caminhos(palavra, base):
                if disco.SO_O_SHELL_ABRE.search(caminho):
                    yield os.path.normpath(caminho), False
                    continue
                for c in {os.path.normpath(caminho), os.path.realpath(caminho)}:
                    if c == self.raiz or c.startswith(self.raiz + os.sep):
                        yield os.path.relpath(c, self.raiz), True

    def cita(self, palavra, pastas):
        """A peça que a palavra cita, ou None."""
        if not re.search(r"\w", palavra) or len(palavra) > disco.MAIOR_CAMINHO:
            return None
        for f, vivo in self._formas(palavra, pastas):
            for c in self.caminhos:
                if fnmatch.fnmatchcase(f + "/", c + "/*") if vivo else fnmatch.fnmatchcase("/" + f + "/", "*/" + c + "/*"):
                    return c
        return None

    def cita_a_pasta(self, palavra, pastas):
        return any(f in self.pastas if vivo else ("/" + f).endswith(tuple("/" + p for p in self.pastas))
                   for f, vivo in self._formas(palavra, pastas))

    def no_texto(self, texto, pastas):
        """A peça que o código cita, se ele tem algo que escreva, ou a pasta delas, se tem algo que a tire do lugar."""
        if not ESCREVE.search(texto):
            return None
        citados = PEDACO.findall(texto) + ["/".join(re.findall(SEPARADO, m.group())) for m in MONTADO.finditer(texto)]
        return next((c for c in (self.cita(p, pastas) for p in citados) if c), None) \
            or (next((p for p in citados if self.cita_a_pasta(p, pastas)), None) if TIRA.search(texto) else None)

    def destino(self, ps):
        """O índice da palavra que diz para onde a cópia vai: o valor da opção dela, ou a última. Zero, se não é cópia."""
        opcoes = self.t["copia"].get(os.path.basename(ps[0]))
        if opcoes is None:
            return 0
        achada = next((k for k, p in enumerate(ps) if p.partition("=")[0] in opcoes), None)
        return len(ps) - 1 if achada is None else achada + ("=" not in ps[achada])

    def so_le(self, uso, i):
        """O uso da palavra `i` só lê a peça, ou a roda?"""
        t, ps, nome, k = self.t, uso.palavras[uso.inicio:], uso.programa, i - uso.inicio
        if k <= 0:
            return True
        if nome in t["tira"]:
            return False
        if nome in t["copia"]:
            return k != self.destino(ps)
        if nome in t["roda"]:
            if "-m" in ps:
                return "".join(ps[ps.index("-m") + 1:][:1]) in t["modulo_que_le"]
            return next((j for j, p in enumerate(ps) if j and not p.startswith("-")), 0) == k
        if nome == "git":
            soltas = itertools.dropwhile(lambda j: ps[j].startswith("-") or ps[j - 1] in t["git_com_valor"], range(1, len(ps)))
            sub = "".join(ps[j] for j in itertools.islice(soltas, 1))
            return sub in t["git"] and all(o in ps for o in t["git"][sub])
        # o padrão sem hífen vale só na primeira palavra: `tar xzf`
        escreve = any(fnmatch.fnmatchcase(p, a) for a in t["escreve_com"].get(nome, ()) for p in (ps[1:] if a[0] == "-" else ps[1:2]))
        return nome in t["le"] and not escreve

    def comandos(self, uso):
        """(comando, os nomes vêm de uma pasta) do uso ou do que roda dentro dele, pelo xargs e pelo find."""
        antes, ps = uso.palavras[:uso.inicio], uso.palavras[uso.inicio:]
        xargs = next((j for j, p in enumerate(antes) if os.path.basename(p) == "xargs"), None)
        if xargs is not None:
            marca = next((p[2:] or "".join(antes[j + 1:j + 2]) for j, p in enumerate(antes) if j > xargs and p.startswith("-I")), None)
            nomes = [p for x in uso.recebe if x.split() for p in _de_onde(x.split())]
            yield usos.Uso(list(_no_lugar(ps if marca else ps + ["{}"], marca or "{}", nomes or [""])), escreve=uso.escreve), True
        elif uso.programa == "find":
            nomes = _de_onde(ps)
            if "-delete" in ps:
                yield usos.Uso(["rm"] + nomes), True
            for j, p in enumerate(ps):
                if p in self.t["find_roda"]:
                    yield usos.Uso(list(_no_lugar(itertools.takewhile(lambda q: q not in (";", "+"), ps[j + 1:]), "{}", nomes))), True
        else:
            yield uso, uso.programa in self.t["na_pasta"]


def _julga_uso(uso, na_pasta, regras, pastas, produzidos):
    t = regras.t
    for a in uso.escreve:
        c = regras.cita(a, pastas)
        if c:
            return "escreve em %s, que é peça da trava" % c
    c = next((c for c in (regras.no_texto(x, pastas) for x in uso.recebe if x not in produzidos) if c), None)
    if c:
        return "%s recebe um texto que mexe em %s, que é peça da trava" % (uso.programa, c)
    ps = uso.palavras[uso.inicio:]
    d = regras.destino(ps) if ps else 0
    if uso.programa in t["na_pasta_atual"] and pastas and not regras.so_le(uso, len(uso.palavras) - 1) and regras.cita_a_pasta(".", pastas):
        return "%s grava na pasta das peças da trava; rode de outra pasta" % uso.programa
    for i, p in uso.conferidas():
        if TEXTO.search(_aberta(p)):
            c = regras.no_texto(p, pastas)
        elif not regras.so_le(uso, i):
            c = regras.cita(p, pastas)
            if not c and na_pasta and regras.cita_a_pasta(p, pastas):
                return "%s mexe em %s, a pasta das peças da trava; para pôr outro arquivo ali, diga o nome dele no destino" % (uso.programa, p)
        elif d and i - uso.inicio in range(1, d):
            chega = os.path.join(ps[d].partition("=")[2] or ps[d], os.path.basename(p.rstrip("/")))
            c = regras.cita(chega, pastas) or (chega if regras.cita_a_pasta(chega, pastas) else None)
        if c:
            return "%s pode mudar %s, que é peça da trava" % (uso.programa, c)
    return None


def julga(lidos, pasta, raiz, tabela):
    regras, pastas = Pecas(tabela, raiz), [pasta]
    produzidos = {" ".join(u.palavras) for u in lidos}
    for uso in lidos:
        noutro_disco = any(os.path.basename(p) in tabela["outro_disco"] for p in uso.palavras[:max(uso.inicio, 1)])
        for comando, na_pasta in regras.comandos(uso):
            motivo = _julga_uso(comando, na_pasta, regras, None if noutro_disco else pastas, produzidos)
            if motivo:
                return motivo
        pastas = disco.depois_do_cd(uso, pastas)
    return None


def do_comando(comando, pasta, raiz=None):
    """O motivo, ou None, para o comando inteiro. Sem `raiz`, a pasta do comando vale como a do projeto (só nas medições)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "pecas.json"), encoding="utf-8") as f:
        tabela = json.load(f)
    return julga(usos.visiveis(comando, pasta, dados.carregar()[0]), pasta, raiz or pasta, tabela)
