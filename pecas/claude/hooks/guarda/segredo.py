"""O juiz do segredo: toda citação do arquivo tem de ser explicada.

Ele não pergunta se o programa lê arquivo. Pergunta se o comando cita um arquivo de segredo fora de um uso inofensivo: ver
se existe, listar, mudar permissão, excluir de uma busca, entregar a quem só o carrega (--env-file). Citação que ninguém
explica barra, e o que a guarda não consegue ler também, se o texto cita o segredo.

- julga(texto, pasta): o motivo (texto) ou None.
- Os nomes de segredo, os modelos livres e os objetos de código vêm de `segredos` (dados/segredos.json), e o que só olha, o
  que carrega vêm de `programas` (dados/programas.json). O que fica aqui é a forma das regex e a
  gramática do que olha.
- Campo de código (`process.env.X`, `import.meta.env[...]`) não é citação. O objeto de código sozinho (`app.env`) é nome de
  arquivo, e só deixa de ser citação quando o programa não abre o argumento como arquivo e a pasta onde o comando roda não
  tem arquivo com esse nome (`estoquectl config:show app.env`, sem `app.env` no disco). Depois de um `cd`, o disco da pasta
  não responde pela nova, e o nome conta.
- A palavra vale como o shell a abre (disco.py): as chaves, o curinga e o link, que vale pelo alvo. O disco só responde pelo
  comando que roda nele: atrás de um lançador (`docker exec`, `ssh`) ou depois de um `cd`, a guarda só olha o nome.
- A busca recursiva é do busca.py, e não depende do `direto` da citação: ela anda as pastas possíveis. A de origem nunca sai,
  porque o leitor não diz se o `cd` rodou; a de cada `cd` com caminho escrito soma, e a que a guarda não resolve barra.
- Programa de texto que abre arquivo (`getline`, `system`, `r`, `w`, `load`) é conferido pelo texto do programa.
"""
import fnmatch
import os
import re

import busca
import dados
import disco
import usos as lei
from leitor import NaoLi

EXCLUI = re.compile(r"(?<!\S):[!^]\S*|:\(exclude\)\S*")      # pathspec do git que exclui: ':!.env'
GLOB_EXCLUIDO = re.compile(r"(?:-\w|--[\w-]+=)?!.")         # -g '!.env*', --glob=!.env*: o `!` exclui
PATCH = re.compile(r"-[pu]|--patch|-[SGL].*")                # git log que mostra o conteúdo: o diff e a busca nele
# O que abre arquivo no programa de texto: awk (`getline < "x"`, `"cmd" | getline`, `print > "x"`, `system("cmd")`), sed
# (`r x`, `1r x`, `w x`, `s/a/b/w x`, `e cmd`) e yq (`load("x")`).
CHAMA = re.compile(r"\b(?:getline|system)\b")
ANTES_DO_NOME = re.compile(r"(?:[<>|]|(?<![A-Za-z])[rRwW])\s*[\"']?$|(?<![A-Za-z])e\s+[^\"';\n]*$|\(\s*[\"'][^\"']*$")
NAO_LI = "não li o comando e ele cita um arquivo de segredo: escreva-o em partes mais simples"


class Regras:
    """As regex da citação, montadas dos nomes, dos modelos e dos objetos de código de `segredos`."""

    def __init__(self, segredos):
        modelos = "|".join(re.escape(m) for m in segredos["modelos"])
        corpos, prefixados, miolos = [], [], []
        for nome in segredos["nomes"]:
            prefixo, miolo = nome.startswith("*"), nome.lstrip("*")
            miolos.append(miolo)
            corpo = re.escape(miolo) + r"(?!\.(?:%s)\b)" % modelos
            if prefixo:
                prefixados.append(re.escape(miolo))
                corpo = r"(?!(?:%s)%s)[\w-]*" % (modelos, re.escape(miolo)) + corpo
            corpos.append(corpo)
        nomes = "|".join(corpos)
        # Depois de lido, a barra marca o regex (`\.env`) e não cita; antes de ler, `cat \.env` já é o arquivo.
        self.cita = re.compile(r"(?<![\w.\\!)\]^])(?:" + nomes + r")(?![\w-])")
        self.antes_de_ler = re.compile(r"(?<![\w.!)\]^])(?:" + nomes + r")(?![\w-])")
        objetos = "|".join(re.escape(o) for o in segredos["objetos_de_codigo"])
        pares = "|".join(prefixados)
        self.campo = re.compile(r"\b(?:%s)(?:%s)(?=[.\[])" % (objetos, pares))
        self.fraca = re.compile(r"(?:%s)(?:%s)" % (objetos, pares))
        self.sem_glob = [n for n in segredos["nomes"] if not any(c in n for c in "*?[")]
        self.miolos = tuple(m for m in set(miolos) if not any(o != m and o in m for o in miolos))   # o que já contém outro sai

    def nomeia(self, nome):
        """O nome de arquivo é de segredo? O miolo vem antes da regex, que é cara e roda em cada nome da pasta."""
        for miolo in self.miolos:       # sem any(): o gerador, refeito a cada nome, custa mais que a procura
            if miolo in nome:
                return bool(self.achados(nome))
        return False

    def achados(self, texto, antes_de_ler=False):
        """Os pedaços do texto que citam o segredo, cada um com o dizer se é só um nome que parece campo de código."""
        limpo = self.campo.sub("", EXCLUI.sub("", texto))
        regex = self.antes_de_ler if antes_de_ler else self.cita
        return [(m.group(), bool(self.fraca.fullmatch(m.group())) and not limpo[:m.start()].endswith("/"))
                for m in regex.finditer(limpo)]

    def curinga(self, palavra):
        """O curinga que o shell expande até o segredo: .e*, .en?, .[e]nv. O * sozinho não alcança arquivo oculto."""
        ultima = palavra.strip("\"'").split("/")[-1]
        return ultima.startswith(".") and any(c in ultima for c in "*?[") and any(
            fnmatch.fnmatchcase(n, ultima) for n in self.sem_glob)

    def cita_palavra(self, palavra, abre_arquivo=True, pasta=None):
        """A palavra cita o segredo? O nome que parece campo de código só deixa de contar quando o programa não abre o
        argumento e não há, na pasta onde o comando roda, um arquivo com esse nome (nem link, nem quebrado): na dúvida, conta."""
        achou = any(abre_arquivo or not fraca or (pasta is not None and os.path.lexists(os.path.join(pasta, nome)))
                    for nome, fraca in self.achados(palavra))
        return achou or any(self.curinga(f) for f in palavra.split())

    def cita_texto(self, texto):
        """Para o que a guarda não leu: o texto inteiro, sem aspas, que tiraria a palavra do lugar. A barra invertida vale
        das duas formas: tirada, como o shell a tira (`.en\\v`), e mantida, porque num `\\n` literal ela separa."""
        sem_aspas = re.sub(r"[\"']", "", texto)
        for lido in (sem_aspas, re.sub(r"\\\n?", "", sem_aspas)):
            formas = [f for p in lido.split() for f in disco.formas(p)]
            if self.achados(lido, True) or any(self.curinga(f) or self.achados(f, True) for f in formas):
                return True
        return False


def _original(palavra):
    """A palavra como o usuário a escreveu, e entre parênteses o que ela vale se a variável mudou o texto."""
    antes = getattr(palavra, "original", palavra)
    return antes if antes == palavra else "%s (= %s)" % (antes, palavra)


def _ate_o_comando(uso, curtas, carrega):
    """Até que índice vale a opção curta do programa. Quem roda outro comando com o arquivo carregado a tem antes dele
    (`env-cmd -f X npm start`): depois, ela é do outro (`env-cmd tail -f X`). O subcomando que lê ou muda o arquivo, em vez
    de só carregá-lo (`dotenv -f X list`), a anula."""
    if uso.programa not in carrega["roda_outro"]:
        return len(uso.palavras)
    i = uso.inicio + 1
    while i < len(uso.palavras):
        p = uso.palavras[i]
        if p in carrega["usam"]:
            return 0
        if p == "--" or not (p.startswith("-") or p in carrega["subcomandos"]):
            return i
        i += 2 if p in curtas else 1
    return i


def _carregadas(uso, carrega):
    """Os índices das palavras que só carregam ou excluem o arquivo, sem mostrá-lo: `--env-file X`, `--exclude=X`, `-g !X`."""
    longas, curtas = carrega["longas"], tuple(carrega["curtas"].get(uso.programa, ()))
    ate = _ate_o_comando(uso, curtas, carrega)
    out = set()
    for i, p in enumerate(uso.palavras):
        opcao, igual, _ = p.partition("=")
        if opcao in longas or (p in curtas and i < ate):
            out.add(i if igual else i + 1)
        elif GLOB_EXCLUIDO.match(p) or (curtas and p.startswith(curtas) and i < ate):
            out.add(i)
    return out


def _so_olha(uso, so_olha):
    """O programa só olha: não lê o conteúdo nem muda o arquivo."""
    ps = uso.palavras[uso.inicio:]
    if uso.programa in so_olha["programas"]:
        return True
    if uso.programa == "find":
        return not set(so_olha["find"]).intersection(ps)
    if uso.programa == "git":
        sub = next((p for p in ps[1:] if not p.startswith("-")), "")
        return sub in so_olha["git"] or (sub == "rm" and "--cached" in ps) or (
            sub == "log" and not any(PATCH.fullmatch(p) for p in ps))
    return False


def _programa_abre(uso, regras, programas):
    """O programa de texto (awk, sed, yq...) abre o arquivo de segredo? O texto dele é só texto para o usos, mas ele pode
    ler e escrever arquivo por dentro. Barra quando o texto cita o segredo e o programa o chama ou o abre."""
    if uso.programa not in programas["padrao"]:
        return None
    for i in sorted(uso.so_texto):
        if i >= len(uso.palavras):
            continue
        texto = str(uso.palavras[i])
        achados = list(regras.cita.finditer(EXCLUI.sub("", texto)))
        if achados and (CHAMA.search(texto) or any(ANTES_DO_NOME.search(texto[:m.start()]) for m in achados)):
            return "%s abre o arquivo de segredo por dentro do programa de texto %s" % (uso.programa, _original(uso.palavras[i]))
    return None


def _e_o_arquivo(caminho, regras):
    """O arquivo que existe em `caminho` tem nome de segredo, ele ou o alvo do link?"""
    return os.path.isfile(caminho) and any(
        regras.nomeia(os.path.basename(c)) for c in (caminho, os.path.realpath(caminho)))


def _julga_uso(uso, regras, programas, pasta, direto, pastas):
    def toca(palavra, abre_arquivo=True, onde=None):
        return any(regras.cita_palavra(f, abre_arquivo, onde) for f in disco.formas(palavra)) or (
            direto and any(_e_o_arquivo(c, regras) for c in disco.caminhos(palavra, pasta)))

    for a in uso.escreve:
        if toca(a):
            return "escreve no arquivo de segredo %s" % _original(a)
    for a in uso.le:
        if toca(a):
            return "lê o arquivo de segredo %s" % _original(a)
    if any(regras.achados(t) for t in uso.recebe):
        return "entrega a %s um texto que abre o arquivo de segredo" % (uso.programa or "um programa")
    if not uso.palavras:
        return None                     # f=.env sozinho não abre nada: quem o usa depois já vem com o valor posto
    carregadas = _carregadas(uso, programas["carrega"])
    abre = not direto or uso.programa in programas["so_texto"]["entrada"]      # depois de um `cd`, o disco de `pasta` não responde
    conferidas = [] if _so_olha(uso, programas["so_olha"]) else uso.conferidas()
    citada = next((p for i, p in conferidas if i not in carregadas and toca(p, abre, pasta)), None)
    if citada is not None:
        return "%s abre o arquivo de segredo %s" % (uso.programa or os.path.basename(uso.palavras[0]), _original(citada))
    return _programa_abre(uso, regras, programas) or busca.chega(uso, regras, programas, pastas)


def julga(texto, pasta, programas=None, segredos=None):
    """O motivo, ou None. `pasta` é onde o comando roda. As tabelas vêm do dados.carregar(), salvo as que o chamador passar."""
    if programas is None or segredos is None:
        carregados = dados.carregar()
        programas = carregados[0] if programas is None else programas
        segredos = carregados[1] if segredos is None else segredos
    regras = Regras(segredos)
    try:
        lidos = lei.usos(texto, pasta, programas)
    except (NaoLi, RecursionError):
        return NAO_LI if regras.cita_texto(texto) else None
    pasta, mudou = pasta or os.getcwd(), False
    pastas = [pasta]
    for uso in lidos:
        motivo = _julga_uso(uso, regras, programas, pasta, not (mudou or uso.inicio), pastas)
        if motivo:
            return motivo
        mudou = mudou or disco.MUDA_PASTA.fullmatch(uso.programa)
        pastas = disco.depois_do_cd(uso, pastas)
    return None
