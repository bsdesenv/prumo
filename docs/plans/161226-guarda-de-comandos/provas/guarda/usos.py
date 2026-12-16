"""O que cada comando recebe, e o que disso é só texto.

A guarda não lista programa perigoso, container nem linguagem. Ela lista quem recebe texto sem executar nem abrir: o
echo, o padrão do grep, a mensagem do commit. O que não está na lista é conferido, então programa novo e ambiente novo
já nascem cobertos, e o erro que sobra é barrar a mais, nunca de menos."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

import leitor

# Programa -> opções cujo valor é só texto. TUDO: todo argumento é.
TUDO = None
TEXTO = {
    "echo": TUDO, "printf": TUDO, "true": TUDO, ":": TUDO,
    "git": {"-m", "--message", "--author", "--trailer", "--grep", "--format", "--pretty", "--date"},
    "gh": {"-t", "--title", "-b", "--body", "-n", "--notes", "--search", "-q", "--jq"},
    "glab": {"-t", "--title", "-d", "--description", "-m", "--message"},
}
# O primeiro argumento solto destes é padrão de busca ou filtro, e não arquivo.
PADRAO = {"grep", "egrep", "fgrep", "zgrep", "rg", "ag", "ack", "sed", "awk", "gawk", "jq", "yq"}
DA_O_PADRAO = {"-e", "--regexp", "--expression"}
DA_ARQUIVO = {"--file", "--exclude-from", "--include-from"}   # o valor é um arquivo que a busca abre
# Quem só mostra, conta ou guarda o que chega pela entrada.
ENTRADA_E_TEXTO = PADRAO | {"cat", "tee", "wc", "head", "tail", "sort", "uniq", "less", "more", "tr", "cut", "column",
                            "fold", "nl", "rev", "base64", "pbcopy", "xclip", "diff", "gh", "glab", "echo", "printf"}
GIT_LE_MENSAGEM = {"commit", "tag", "notes"}
EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
EXECUTA_TEXTO = leitor.SHELLS | {"eval", "source", "."}

# Quem só roda o comando de dentro -> (argumentos soltos antes dele, opções que levam valor). Serve para a EXCEÇÃO valer
# lá dentro (docker exec app test -f .env). Quem falta aqui barra a mais.
LANCADORES = {
    "sudo": (0, "-u -g -h -p -C -D -R -r -T -t -U --user --group --host --prompt --chdir"), "doas": (0, "-u -C"),
    "env": (0, "-u -C --unset --chdir"), "command": (0, ""), "builtin": (0, ""), "exec": (0, "-a"), "nohup": (0, ""),
    "time": (0, "-f -o"), "nice": (0, "-n"), "setsid": (0, ""), "stdbuf": (0, "-i -o -e"), "ionice": (0, "-c -n -p"),
    "timeout": (1, "-s -k --signal --kill-after"), "xargs": (0, "-I -n -P -L -d -a -E -s"), "busybox": (0, ""),
    "npx": (0, "-p --package"), "bunx": (0, ""), "pnpx": (0, ""), "pnpm exec": (0, ""), "pnpm dlx": (0, ""),
    "yarn": (0, ""), "pnpm": (0, ""), "bun x": (0, ""),
    "yarn exec": (0, ""), "yarn dlx": (0, ""), "npm exec": (0, ""), "bundle exec": (0, ""), "poetry run": (0, ""),
    "pipenv run": (0, ""), "uv run": (0, "--env-file --with -p --python"), "composer exec": (0, ""),
    "docker exec": (1, "-w --workdir -u --user -e --env --env-file --detach-keys"),
    "docker compose exec": (1, "-w --workdir -u --user -e --env --index"),
    "docker compose run": (1, "-w --workdir -u --user -e --env --name -v --volume --entrypoint"),
    "docker-compose exec": (1, "-w --workdir -u --user -e --env --index"),
    "podman exec": (1, "-w --workdir -u --user -e --env --env-file"), "nerdctl exec": (1, "-w --workdir -u --user -e --env"),
    "kubectl exec": (1, "-n --namespace -c --container --context"), "oc exec": (1, "-n --namespace -c --container"),
    "ssh": (1, "-p -i -l -o -F -J -L -R -D"), "sail exec": (1, ""), "ddev exec": (0, "-s --service -d --dir"),
}

# Quem roda um texto inteiro como comando: o texto é lido e conferido por dentro, e não como palavra.
RODA_TEXTO = {"ssh", "su", "runuser", "vagrant", "script", "watch", "tmux", "lando", "ddev", "fly", "flyctl", "heroku",
              "gcloud", "xargs", "parallel", "nix-shell", "nix", "wsl"}


@dataclass
class Uso:
    palavras: list                              # o programa e os argumentos, com as aspas e as variáveis resolvidas
    inicio: int = 0                             # onde começa o comando de dentro, depois dos lançadores
    so_texto: set = field(default_factory=set)  # índices das palavras que o programa só mostra ou procura
    le: list = field(default_factory=list)      # arquivos de <
    escreve: list = field(default_factory=list)  # arquivos de >, >> e afins
    recebe: list = field(default_factory=list)  # textos que chegam pela entrada e que o programa executa ou abre
    atribui: list = field(default_factory=list)  # VAR=valor
    inicios: list = field(default_factory=list)  # onde começa cada comando que roda: o de dentro e os de find -exec
    entregue: bool = False                      # a saída dele é o que um shell vai executar (sh -c com um baixa-e-roda)
    veio: list = field(default_factory=list)    # as palavras de quem escreve na entrada dele, quando ele não é só de texto

    @property
    def programa(self):
        return os.path.basename(self.palavras[self.inicio]) if self.inicio < len(self.palavras) else ""

    def conferidas(self):
        """(índice, palavra) do que não é só texto."""
        return [(i, p) for i, p in enumerate(self.palavras) if i not in self.so_texto]


def inicio_de_dentro(ps):
    """O índice do programa que roda de verdade, depois de sudo, env, docker exec, npx..."""
    i = 0
    while i < len(ps):
        nome = os.path.basename(ps[i])
        achou = None
        for tamanho in (3, 2, 1):
            chave = " ".join([nome] + ps[i + 1:i + tamanho])
            if len(ps) > i + tamanho - 1 and chave in LANCADORES:
                achou = (tamanho, LANCADORES[chave])
                break
        if not achou:
            return i
        tamanho, (soltos, com_valor) = achou
        com_valor, j = set(com_valor.split()), i + tamanho
        while j < len(ps):
            if ps[j] == "--":
                j += 1
                break
            if ps[j].startswith("-") and len(ps[j]) > 1:
                j += 2 if ps[j] in com_valor else 1
            elif re.match(r"\w+=", ps[j]) and nome == "env":
                j += 1
            elif soltos:
                soltos, j = soltos - 1, j + 1
            else:
                break
        if j >= len(ps):
            return i
        i = j
    return i


def _pede_texto(nome, p, opcoes):
    """p é uma opção cujo valor, na palavra seguinte, é só texto? O git aceita -m e -am; o grep, -e e -ie."""
    curta = "m" if nome == "git" else "e" if nome in PADRAO else ""
    return p in opcoes or (bool(curta) and re.fullmatch(r"-[A-Za-z]*" + curta, p) is not None)


def indices_de_texto(ps, inicio):
    """Os índices das palavras que o programa de dentro só mostra ou procura."""
    if inicio >= len(ps):
        return set()
    nome = os.path.basename(ps[inicio])
    if nome in TEXTO and TEXTO[nome] is TUDO:
        return set(range(inicio + 1, len(ps)))
    out = set()
    busca = nome in PADRAO or (nome == "git" and "grep" in ps[inicio + 1:inicio + 4])   # git grep PADRAO
    opcoes = DA_O_PADRAO | TEXTO.get(nome, set()) if busca else TEXTO.get(nome, set())
    tem_padrao, i = False, inicio + 1 + (ps[inicio + 1:].index("grep") + 1 if nome == "git" and busca else 0)
    while i < len(ps):
        p = ps[i]
        if busca and (p in DA_ARQUIVO or re.fullmatch(r"-[A-Za-z]*f", p)) and i + 1 < len(ps):
            tem_padrao, i = tem_padrao or not p.endswith("-from"), i + 2     # -f ARQ traz os padrões; o valor é arquivo
            continue
        if _pede_texto(nome, p, opcoes) and i + 1 < len(ps):
            out.add(i + 1)
            tem_padrao, i = True, i + 2
            continue
        colada = p[:2] in ("-S", "-G") if nome == "git" else (p[:2] == "-e" if nome in PADRAO else False)
        if any(p.startswith(o + "=") for o in opcoes if o.startswith("--")) or (colada and len(p) > 2):
            out.add(i)
            tem_padrao = True
        elif busca and not p.startswith("-") and not tem_padrao:
            out.add(i)
            tem_padrao = True
        i += 1
    return out


def entrada_e_texto(uso):
    if any(a.startswith(">(") for a in uso.escreve + uso.palavras):
        return False                    # o texto vai para outro programa: tee >(bash)
    if any(os.path.basename(p) == "xargs" for p in uso.palavras[:uso.inicio]):
        return False                    # a entrada do xargs vira argumento do comando que ele roda
    if uso.programa == "git":
        return any(p in GIT_LE_MENSAGEM for p in uso.palavras[uso.inicio + 1:uso.inicio + 4])
    return uso.programa in ENTRADA_E_TEXTO


def inicios_de(ps, inicio):
    """Onde começa cada comando que roda: o de dentro e o que vem depois de find -exec."""
    return [inicio] + [k + 1 + inicio_de_dentro(ps[k + 1:]) for k, p in enumerate(ps) if p in EXEC and k + 1 < len(ps)]


def expande(p, variaveis):
    """A palavra com as variáveis que o texto já atribuiu (f=.env, for f in a b) trocadas pelo valor."""
    return re.sub(r"\$\{?(\w+)\}?", lambda m: variaveis.get(m.group(1), m.group(0)), p)


def entregues(eventos):
    """Os ids dos comandos cuja saída um shell executa: a substituição como comando, ou como argumento de sh, eval e source."""
    out = set()
    for tipo, cmd in eventos:
        if tipo != "cmd" or not cmd.palavras:
            continue
        i = inicio_de_dentro(cmd.palavras)
        executa = os.path.basename(cmd.palavras[i]) in EXECUTA_TEXTO
        for k, p in enumerate(cmd.palavras):
            if p.startswith(("$(", "<(")) and (k == i or (executa and k > i)):
                out |= {id(c) for e in cmd.dentro[k] for t, c in e if t == "cmd"}
    return out


def produtores(cmd):
    """As palavras de cada comando que escreve na entrada do próximo, até o começo do cano."""
    out = []
    while cmd:
        out.append(" ".join(cmd.palavras))
        cmd = cmd.cano
    return out


def _uso_de(cmd, variaveis, mandados):
    ps = [expande(p, variaveis) for p in cmd.palavras]
    inicio = inicio_de_dentro(ps)
    uso = Uso(ps, inicio, indices_de_texto(ps, inicio), cmd.entradas, [a for _, a in cmd.saidas], [], cmd.atribuicoes,
              inicios_de(ps, inicio), id(cmd) in mandados)
    # O texto que o leitor já abriu (sh -c, eval) é conferido comando a comando, e não como palavra.
    if ps:
        abertos = leitor.codigos(cmd)
        uso.so_texto |= {i for i, p in enumerate(ps) if p in abertos}
    if not entrada_e_texto(uso):
        uso.recebe = list(cmd.textos) + (leitor.escrito_por(cmd.cano) or [])
        uso.veio = produtores(cmd.cano)
    return uso


def usos(texto, fundo=0):
    """Os comandos que o shell rodaria, na ordem, já com o `sh -c`, o `eval` e o heredoc abertos. Levanta leitor.NaoLi."""
    out, variaveis = [], {}
    eventos = leitor.eventos(texto)
    mandados = entregues(eventos)
    for tipo, cmd in eventos:
        if tipo != "cmd":
            continue
        uso = _uso_de(cmd, variaveis, mandados)
        for a in cmd.atribuicoes:
            nome, _, valor = a.partition("=")
            variaveis[nome] = (variaveis.get(nome, "") + " " + expande(valor, variaveis)).strip()   # if/else: vale cada ramo
        out.append(uso)
        # Texto com espaço entregue a quem não é de texto pode ser comando (ssh host "..."): confere-se também por dentro.
        for i, p in enumerate(cmd.palavras):              # as palavras de antes da expansão: o valor de uma variável não é comando
            if fundo < 4 and i and i not in uso.so_texto and re.search(r"\s", p):
                try:
                    dentro = usos(p, fundo + 1)
                except leitor.NaoLi:
                    continue
                out += dentro
                if os.path.basename(uso.palavras[0]) in RODA_TEXTO:
                    uso.so_texto.add(i)
    return out
