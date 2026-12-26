"""O juiz das peças da trava: o comando que cita uma delas só passa se o programa só lê, ou se é a própria peça que roda.

As peças são a lista de guarda do projeto, os arquivos da trava e o settings.json (dados/pecas.json). Quem muda a lista é a
pessoa, no editor; o agente só soma regra, pelo `guarda.py --somar`.

- julga(lidos, pasta, raiz, tabela): o motivo, ou None. `lidos` são os Uso do motor; `raiz` é a pasta do projeto desta guarda.
- Valem as peças vivas, as da `raiz`: a cópia noutra pasta não é peça. A palavra vale pelo caminho que ela vira nas pastas em
  que o comando pode estar. Atrás de um lançador (docker exec, ssh), ou quando só o shell sabe a pasta (`$(pwd)/x`), o disco
  não responde, e vale o nome do caminho.
- O código entregue a um programa (python3 -c, heredoc) passa se cita a peça e não tem nada que escreva.
- Mover ou apagar a pasta que guarda as peças é tirar as peças.
"""
import fnmatch
import json
import os
import re

import dados
import disco
import usos

PEDACO = re.compile(r"[\w.$~*?{}\[\]/-]+")       # o que pode ser um caminho dentro de um texto de programa
TEXTO = re.compile(r"[\s('\"]")
ESCREVE = re.compile(r"['\"][wax]b?\+?b?['\"]|write|dump\(|remove|unlink|rename|replace|move|copy|truncate|rmtree|chmod|symlink|open\([^)]*mode|"
                     r"\b(?:rm|mv|cp|tee|sed)\b|>", re.I)
SUBSTITUI = re.compile(r"\$\([^()]*\)|`[^`]*`")  # o que ela vira só o shell sabe; o comando de dentro é outro Uso, conferido à parte


def _aberta(palavra):
    """A palavra com `$@` no lugar da substituição de comando, até a mais de fora."""
    nova = SUBSTITUI.sub("$@", palavra)
    return palavra if nova == palavra else _aberta(nova)


class Pecas:
    def __init__(self, tabela, raiz):
        self.t, self.raiz, self.caminhos = tabela, os.path.realpath(raiz), tabela["caminhos"]
        self.pastas = sorted({p for c in self.caminhos for p in (os.path.dirname(c), os.path.dirname(os.path.dirname(c))) if p})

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
        """A peça que o código cita, se ele tem algo que escreva."""
        if not ESCREVE.search(texto):
            return None
        return next((c for c in (self.cita(p, pastas) for p in PEDACO.findall(texto)) if c), None)

    def so_le(self, uso, i):
        """O uso da palavra `i` só lê a peça, ou a roda?"""
        t, ps, nome = self.t, uso.palavras[uso.inicio:], uso.programa
        if i <= uso.inicio:
            return True
        if nome in t["roda"]:
            soltas = [k for k, p in enumerate(uso.palavras) if k > uso.inicio and not p.startswith("-")]
            return soltas[:1] == [i] or (ps[1:3] == t["modulo_que_le"] and soltas[1:] == [i])
        if nome == "git":
            sub = next((p for p in ps[1:] if not p.startswith("-")), "")
            return sub in t["git"] and all(o in ps for o in t["git"][sub])
        if nome == "find":
            return not set(t["find"]).intersection(ps)
        return nome in t["le"] and not any(fnmatch.fnmatchcase(p, a) for a in t["escreve_com"].get(nome, ()) for p in ps[1:])


def _julga_uso(uso, regras, pastas, produzidos):
    t = regras.t
    for a in uso.escreve:
        c = regras.cita(a, pastas)
        if c:
            return "escreve em %s, que é peça da trava" % c
    pelo_xargs = any(os.path.basename(p) == "xargs" for p in uso.palavras[:uso.inicio])
    if pelo_xargs and uso.programa not in t["le"]:
        c = next((c for x in uso.recebe for c in (regras.cita(p, pastas) for p in PEDACO.findall(x)) if c), None)
    else:
        c = next((c for c in (regras.no_texto(x, pastas) for x in uso.recebe if x not in produzidos) if c), None)
    if c:
        return "%s recebe um texto que mexe em %s, que é peça da trava" % (uso.programa, c)
    tira = uso.programa in t["tira"] or (uso.programa == "git" and {"rm", "mv"} & set(uso.palavras[1:4]))
    for i, p in uso.conferidas():
        if tira and i > uso.inicio and regras.cita_a_pasta(p, pastas):
            return "tira do lugar a pasta %s, que guarda as peças da trava" % p
        if TEXTO.search(_aberta(p)):
            c = regras.no_texto(p, pastas)
        else:
            c = None if regras.so_le(uso, i) else regras.cita(p, pastas)
        if c:
            return "%s pode mudar %s, que é peça da trava" % (uso.programa, c)
    return None


def julga(lidos, pasta, raiz, tabela):
    regras, pastas = Pecas(tabela, raiz), [pasta]
    produzidos = {" ".join(u.palavras) for u in lidos}
    for uso in lidos:
        motivo = _julga_uso(uso, regras, None if _atras_de_lancador(uso) else pastas, produzidos)
        if motivo:
            return motivo
        pastas = disco.depois_do_cd(uso, pastas)
    return None


def _atras_de_lancador(uso):
    """O comando roda noutro disco? sudo, env, time e afins rodam neste."""
    return any(os.path.basename(p) in ("docker", "podman", "docker-compose", "kubectl", "ssh", "nerdctl", "sail", "lando", "ddev", "vagrant", "oc")
               for p in uso.palavras[:max(uso.inicio, 1)])


def do_comando(comando, pasta, raiz=None):
    """O motivo, ou None, para o comando inteiro. Sem `raiz`, a pasta do comando vale como a do projeto (só nas medições)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "pecas.json"), encoding="utf-8") as f:
        tabela = json.load(f)
    return julga(usos.visiveis(comando, pasta, dados.carregar()[0]), pasta, raiz or pasta, tabela)
