#!/usr/bin/env python3
"""Prova do que é chave (pecas/scripts/segredos.py, AC-3600 e AC-3601), pelo julgar, pelo ambiente enviar e o pre-push
de verdade, e pelo --commit.

As chaves são geradas na hora, em pedaços: nenhuma fica escrita no arquivo. A mesa é a de ambiente-dois-devs.test.py,
e o git roda com HOME e GIT_CONFIG_GLOBAL num tempdir.
"""
import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "dois_devs", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-dois-devs.test.py"))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
KIT, Mesa, conferir, rodar = D.KIT, D.Mesa, D.conferir, D.rodar

SCRIPT = os.path.join(KIT, "pecas", "scripts", "segredos.py")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.dirname(SCRIPT))

import segredos as S  # noqa: E402
from instalador import destinos  # noqa: E402
from instalador.ambiente import sobreposto, varredura as V  # noqa: E402

ARROBA = chr(64)  # montado aqui, para a trava do repositório não ler um segredo no teste
TUDO_APARTE = {"spec": "aparte", "planos": "aparte", "agente": "aparte", "instrucoes": "aparte"}


def chave(n=24):
    """Letras e números, sempre com os dois."""
    r = random.Random(n)
    return "aB3" + "".join(r.choice("abcdefghjkmnpqrsTUVWXYZ23456789") for _ in range(n - 3))


def treze():
    """(nome, arquivo, linha, a chave dentro dela, tipo): as 13 formas da medição."""
    c = chave()
    ghp = "gh" + "p_" + chave(36)
    ant = "s" + "k-ant-api03-" + chave(40) + "_" + chave(30) + "-AA"
    proj = "s" + "k-proj-" + chave(48)
    npm = "np" + "m_" + chave(36)
    return (
        ("ghp solta", "CLAUDE.md", "o token é " + ghp, ghp, "token GitHub"),
        ("X_API_KEY em env", ".mcp.json", '"X_API_KEY": "%s"' % c, c, "segredo em atribuição"),
        ("apiKey", "opencode.json", '"apiKey": "%s"' % c, c, "segredo em atribuição"),
        ("--token=valor", "CLAUDE.md", "rode com --token=" + c, c, "segredo em atribuição"),
        ("Authorization Bearer", ".mcp.json", '"Authorization": "Bearer %s"' % c, c, "chave em cabeçalho"),
        ("Authorization Basic", ".mcp.json", '"args": ["-H", "Authorization: Basic %s"]' % c, c,
         "chave em cabeçalho"),
        ("x-api-key", ".mcp.json", '"x-api-key": "%s"' % c, c, "chave em cabeçalho"),
        ("--api-key valor", "CLAUDE.md", "rode `servidor --api-key %s`" % c, c, "chave em opção"),
        ("--api-key=valor", ".mcp.json", '"args": ["--api-key=%s"]' % c, c, "chave em opção"),
        ("--token valor", ".mcp.json", '"args": ["--token", "%s"]' % c, c, "chave em opção"),
        ("sk-ant solta", "CLAUDE.md", "use " + ant + " aqui", ant, "chave Anthropic"),
        ("sk-proj solta", "CLAUDE.md", "use " + proj + " aqui", proj, "chave de API"),
        ("npm solta", "CLAUDE.md", "use " + npm + " aqui", npm, "token npm"),
    )


def duas_linhas():
    """(nome, arquivo, a linha da opção, a linha do valor, a chave)."""
    c = chave()
    return (
        ("args de um JSON", ".mcp.json", '  "--api-key",', '  "%s",' % c, c),
        ("lista de um YAML", ".claude/servidor.yml", "  - --token", "  - %s" % c, c),
        ("linha continuada do shell", "CLAUDE.md", "servidor --api-key \\", "  %s --porta 80" % c, c),
        ("JSON com CRLF", ".mcp.json", '"--token",\r', '"%s"\r' % c, c),
    )


def achados(arquivo, texto, novas=None):
    return [(a.linha, a.tipo) for a in S.julgar(arquivo, texto, novas)]


def provas_das_formas():
    ruins = []
    for nome, arquivo, linha, segredo, tipo in treze():
        texto = "primeira\n" + linha + "\nfim\n"
        deu = S.julgar(arquivo, texto)
        ok = [(a.linha, a.tipo, a.mascarado) for a in deu] == [(2, tipo, segredo[:4] + "***")]
        conferir(nome + ": um achado, com a linha, o tipo e só os 4 primeiros", ok and segredo not in repr(deu),
                 repr(deu))
        if not ok:
            ruins.append(nome)
    conferir("as 13 formas de chave são achadas", len(treze()) == 13 and not ruins, repr(ruins))

    for nome, arquivo, opcao, valor, segredo in duas_linhas():
        texto = "{\n" + opcao + "\n" + valor + "\n}\n"
        conferir("opção numa linha e valor na outra, %s: achado na linha do valor" % nome,
                 achados(arquivo, texto) == [(3, "chave em opção")], repr(achados(arquivo, texto)))
        conferir("%s: com só a linha do valor nova, é achado; com só a da opção, não" % nome,
                 achados(arquivo, texto, {3}) == [(3, "chave em opção")] and achados(arquivo, texto, {2}) == [])

    c = chave()
    conferir("a linha que não é nova não é cobrada", achados("CLAUDE.md", "token=%s\noutra\n" % c, {2}) == [])
    conferir("o termo da lista é achado", [a.tipo for a in S.julgar("a.md", "cliente ZEBRA-SA", None, ["zebra-sa"])]
             == ["termo da lista"])
    ghp = "gh" + "p_" + chave(36)
    conferir("o que já era achado não ganha tipo novo: o aceite de antes continua valendo",
             achados("a.txt", "--token=" + ghp) == [(1, "token GitHub"), (1, "segredo em atribuição")]
             and achados("a.txt", "API_KEY=" + "s" + "k-ant-" + chave(40)) == [(1, "segredo em atribuição")])
    onde = [S.julgar(a, "x " + ghp)[0].no_lugar for a in (".mcp.json", "opencode.json", ".opencode/x.json",
                                                          "CLAUDE.md", "docs/plans/ação.md\"")]
    conferir("o que pôr no lugar segue o arquivo",
             onde == ["${VAR}", "{env:VAR}", "{env:VAR}", "o nome da variável", "o nome da variável"], repr(onde))


# O que aponta para a chave, o que só cita a opção e a frase de spec.
PASSAM = (
    (".mcp.json", '"API_KEY": "${API_KEY}"'),
    (".mcp.json", '"apiKey": "$CHAVE_DA_EQUIPE_DE_PRODUTO"'),
    (".mcp.json", '"token": "${input:github_token}"'),
    (".mcp.json", '"Authorization": "Bearer ${input:token_do_servidor_2}"'),
    (".mcp.json", '"GITHUB_TOKEN": "${env:GITHUB_TOKEN}"'),
    ("opencode.json", '"apiKey": "{env:MINHA_CHAVE}"'),
    ("opencode.json", '"apiKey": "{file:~/.segredos/chave-2}"'),
    ("opencode.json", '"x-api-key": "{env:CHAVE_DO_SERVIDOR_2}"'),
    (".claude/servidor.js", "API_TOKEN: process.env.API_TOKEN,"),
    (".claude/servidor.js", "const url = { password: process.env.DB_PASSWORD }"),
    (".mcp.json", '"args": ["--api-key", "${CHAVE_DO_SERVIDOR_2}"]'),
    (".mcp.json", '"args": [\n "--api-key",\n "${CHAVE_DO_SERVIDOR_2}"\n]'),
    (".mcp.json", '"args": [\n "--token",\n "--verbose-2-saida-completa"\n]'),
    (".claude/env.sh", "API_KEY=${API_KEY:-...}"),
    (".claude/env.sh", "DB_PASSWORD=${DB_PASSWORD:-}"),
    (".claude/env.sh", "DB_PASSWORD=${DB_PASSWORD:?defina}"),
    (".claude/env.sh", "echo ${GITHUB_TOKEN:-${OUTRO_TOKEN}}"),
    (".claude/env.sh", "npm_config_cache=/tmp/cache-2 npm_config_userconfig=/tmp/npmrc"),
    (".claude/env.sh", "servidor --token abc"),
    ("CLAUDE.md", "o banco é postgres://${DB_USER}:${DB_PASS}" + ARROBA + "db:5432/app"),
    ("opencode.json", '"url": "postgres://{env:DB_USER}:{env:DB_PASS}' + ARROBA + 'db/app"'),
    ("CLAUDE.md", "postgres://app:${DB_PASS:-}" + ARROBA + "db/app"),
    ("CLAUDE.md", "ssh://<usuario>:<sua senha>" + ARROBA + "servidor"),
    ("CLAUDE.md", "token=<cole-aqui-o-seu-token-2>"),
    ("CLAUDE.md", "Authorization: Bearer <token-da-equipe-2>"),
    ("CLAUDE.md", "passe `--api-key` com a chave da equipe"),
    ("CLAUDE.md", "use `--token <valor>` ou `--api-key=VALOR` no terminal"),
    ("CLAUDE.md", "o --token é obrigatório, e o cabeçalho x-api-key leva a chave"),
    ("CLAUDE.md", "a opção é --api-key\ncoloque a chave numa variável"),
    ("CLAUDE.md", "a opção é `--api-key`\n" + "versao2-do-servidor-de-busca"),
    ("CLAUDE.md", "- senha: obrigatória"),
    ("docs/plans/x.md", "password: required,"),
    ("docs/plans/x.md", "**senha:** obrigatória."),
    ("spec/produto.md", "token: tokenDeAcessoDoUsuario"),
    ("spec/produto.md", "- senha: **obrigatória**"),
    (".mcp.json", '"url": "https://x.exemplo/mcp?token=${CHAVE_DO_SERVIDOR_2}"'),
    (".mcp.json", '"url": "https://x.exemplo/mcp?token=${CHAVE_DO_SERVIDOR_2}&versao=2"'),
    ("opencode.json", '"url": "https://x.exemplo/mcp?api_key={env:CHAVE_DO_SERVIDOR_2}&x=1"'),
    (".claude/env.sh", 'curl "https://x.exemplo/a?secret=$CHAVE_DO_SERVIDOR_2&x=1"'),
    ("CLAUDE.md", "https://x.exemplo/mcp?access_token=<o-seu-token-da-equipe-2>&x=1"),
    ("CLAUDE.md", "veja [a rota](https://x.exemplo/mcp?apiKey=<token>)."),
    ("CLAUDE.md", "o endereço leva ?token=SEUTOKENDEACESSOAQUI no fim"),
    (".mcp.json", '"url": "https://x.exemplo/mcp?token=abc123&pagina=abcdefghijklmnopqrst"'),
    (".mcp.json", '"url": "https://x.exemplo/mcp?token=abcdefghijklmnopqrst"'),
    (".mcp.json", '"url": "https://x.exemplo/mcp?exaApiKey=${VAR}"'),
    (".mcp.json", '"command": "API_KEY=${API_KEY} ./gancho.sh"'),
    ("CLAUDE.md", "Rode: API_KEY=<a-chave-da-equipe-2> npm start"),
    ("CLAUDE.md", "Atenção: senha: obrigatória"),
    (".mcp.json", '"headers": {"api-key": "${input:chave_do_servidor_2}"}'),
    ("CLAUDE.md", "o cabeçalho api-key: obrigatório"),
)


def recusam():
    """A referência não é escapatória, e a configuração segue a regra de sempre."""
    c = chave()
    banco = ARROBA + "db/app"
    return (
        (".claude/env.sh", "API_KEY=${API_KEY:-%s}" % c),
        (".claude/env.sh", "echo ${API_TOKEN:-%s}" % c),
        (".claude/env.sh", "DB_PASSWORD=${DB_PASSWORD:-Ab3defgh9}"),
        (".claude/env.sh", "token=${PREFIXO}" + c),
        (".claude/env.sh", "senha=Ab3$defgh"),
        (".mcp.json", '"Authorization": "Bearer ${TOKEN:-%s}"' % c),
        (".mcp.json", '"args": ["--api-key", "${CHAVE:-%s}"]' % c),
        ("CLAUDE.md", "postgres://${DB_USER}:" + "Ab3defgh" + banco),
        ("CLAUDE.md", "postgres://app:${PREFIXO}" + "Ab3defgh" + banco),
        ("CLAUDE.md", "postgres://app:${DB_PASS:-Ab3defgh}" + banco),
        ("CLAUDE.md", "veja <https://usuario:senhaforte" + ARROBA + "servidor.exemplo/x>"),
        ("CLAUDE.md", "senha: Ab3defgh"),
        (".mcp.json", '"password": "abcdefghijkl"'),
        (".claude/servidor.yml", "senha: obrigatória"),
        ("docs/nota.txt", "GITHUB_TOKEN=" + "x" * 20),
        (".mcp.json", '"url": "https://x.exemplo/mcp?token=%s"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?a=1&api_key=%s&x=1"' % c),
        ("opencode.json", '"url": "https://x.exemplo/mcp?apiKey=%s#topo"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?access_token=%s"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?a=1&secret=%s"' % c),
        ("CLAUDE.md", "use https://x.exemplo/mcp?api-key=%s na configuração" % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?exaApiKey=%s"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?client_secret=%s"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?auth_token=%s"' % c),
        (".mcp.json", '"url": "https://x.exemplo/mcp?password=%s"' % c),
        # a chave dentro do valor de outra, que a primeira atribuição da linha consumia
        (".mcp.json", '"command": "API_KEY=%s ./gancho.sh"' % c),
        (".mcp.json", '"env": "GITHUB_TOKEN=%s"' % c),
        (".claude/servidor.yml", "run: API_KEY=%s" % c),
        ("CLAUDE.md", "Rode: API_KEY=%s npm start" % c),
        (".claude/servidor.yml", "run: API_KEY='%s' ./gancho.sh" % c),
        (".mcp.json", '{"headers":{"api-key":"%s"}}' % c),
        (".claude/env.sh", 'curl -H "api-key: %s" https://x.exemplo' % c),
    )


def provas_do_que_ja_era_achado():
    """A releitura do valor e o cabeçalho api-key só somam: um achado por chave, com o tipo de antes."""
    c = chave()
    ghp = "gh" + "p_" + chave(36)
    for linha, tipo in (("token: API_KEY=" + c, "segredo em atribuição"), ("env: GITHUB_TOKEN=" + ghp, "token GitHub"),
                        ("args: --token=" + c, "chave em opção"), ("rode --token api-key=" + c, "chave em opção"),
                        ("x --api-key=" + c, "chave em opção"), ("x-api-key: " + c, "chave em cabeçalho"),
                        ("https://x.exemplo/a?api-key=" + c, "chave em endereço")):
        deu = achados("a.yml", linha)
        conferir("um achado só, com o tipo de antes: %s" % linha.split(c[:4])[0].split(ghp[:4])[0],
                 deu == [(1, tipo)], repr(deu))


def provas_do_que_passa():
    barrados = [(a, t, S.julgar(a, t)) for a, t in PASSAM if S.julgar(a, t)]
    conferir("a referência, o texto que só cita a opção e a prosa passam", not barrados, repr(barrados))
    soltos = [(a, t) for a, t in recusam() if not S.julgar(a, t)]
    conferir("o valor escrito junto de uma referência, ou no padrão dela, continua recusado", not soltos, repr(soltos))


def provas_do_endereco():
    c = chave()
    deu = S.julgar(".mcp.json", '"url": "https://x.exemplo/mcp?token=%s&x=1"' % c)
    conferir("a chave no parâmetro de um endereço é achada uma vez, com o valor até o &",
             [(a.tipo, a.mascarado, a.no_lugar) for a in deu] == [("chave em endereço", c[:4] + "***", "${VAR}")],
             repr(deu))
    deu = achados(".mcp.json", '"token": "https://x.exemplo/mcp?token=%s"' % c)
    conferir("o que a atribuição já achava no endereço não conta de novo", deu == [(1, "segredo em atribuição")],
             repr(deu))
    deu = S.julgar(".mcp.json", '"url": "https://x.exemplo/mcp?token_type=%s&x=1"' % c)
    conferir("um parâmetro com o nome no meio, como token_type, não é chave", not deu,
             repr(deu))


# As expressões de antes, que tentavam de cada posição: a de agora tem de achar o mesmo, em tempo linear.
ATRIBUICAO_DE_ANTES = re.compile(
    r"([A-Za-z_][A-Za-z0-9_.\-]*)[\"']?[ \t]*[:=]{1,2}[ \t]*[\"']?([^\s\"'`,;]+)")
URL_DE_ANTES = re.compile(r"\b[A-Za-z][A-Za-z0-9+.\-]*://[^\s/:@]+:([^\s/@]+)@")
NO_FIM_DE_ANTES = re.compile(S._OPCAO + r"\s*[,\\]?\s*$", re.I)


def linhas_geradas(pedacos, n=20000):
    r = random.Random(7)
    return ["".join(r.choice(pedacos) for _ in range(r.randint(1, 14))) for _ in range(n)]


def provas_da_igualdade():
    atrib = linhas_geradas(("a", "Z", "_", "9", ".", "-", "é", "=", ":", " ", "\t", '"', "'", ",", ";", "$", "{", "}",
                            "token", "x" * 20))
    difere = [l for l in atrib
              if [(m.group(1), m.group(2), m.start(1)) for m in S._ATRIBUICAO.finditer(l)]
              != [(m.group(1), m.group(2), m.start(1)) for m in ATRIBUICAO_DE_ANTES.finditer(l)]]
    conferir("a atribuição acha o mesmo que a expressão de antes, em linhas geradas", not difere, repr(difere[:5]))

    urls = linhas_geradas(("a", "b", "_", "9", ".", "-", "+", "é", "://", ":", "@", "/", " ", "\0"))
    urls += ["%sx://u:p%s" % (a, ARROBA) for a in ("_", "9", "9-", "é", "_.", "..")]

    def de_agora(linha):
        saida = []
        for m in S._URL.finditer(linha):
            letra = S._LETRA_DO_ESQUEMA.search(linha, m.start(), linha.index("://", m.start()))
            if letra:
                saida.append((linha[letra.start():m.end()], m.group(1)))
        return saida

    difere = [l for l in urls if de_agora(l) != [(m.group(0), m.group(1)) for m in URL_DE_ANTES.finditer(l)]]
    conferir("o endereço com usuário e senha acha o mesmo que a expressão de antes", not difere, repr(difere[:5]))

    opcoes = linhas_geradas(("--token", "--api-key", "--x", "--", "-", "=", " ", ",", '"', "a1b2c3d4e5f6g7h8", "abc",
                             "$", "{", "}", ":-", "<", ">", "\\", "\t"))

    de_antes = re.compile(S._OPCAO + r"(?:[ \t]*[=,][ \t]*|[ \t]+)\\?[\"']?(?=" + S._VALOR + ")", re.I)

    def antes(linha):
        """O que as outras regras acham, mais o laço das opções como era."""
        atual, S._EM_OPCAO = S._EM_OPCAO, re.compile(r"(?!)")
        try:
            soma = S.achados_da_linha(linha, ())
        finally:
            S._EM_OPCAO = atual
        for m in de_antes.finditer(linha):
            S._somar(soma, "chave em opção", S._de_cabecalho_ou_opcao(m.group(1)))
        return soma

    difere = [l for l in opcoes if S.achados_da_linha(l, ()) != antes(l)]
    conferir("a opção acha o mesmo que antes, em linhas geradas", not difere,
             repr(difere[:5]))
    difere = [l for l in linhas_geradas(("--token", " ", ",", "\\", "x", "\t"))
              if bool(S._OPCAO_NO_FIM.search(l)) != bool(NO_FIM_DE_ANTES.search(l))]
    conferir("a opção no fim da linha é reconhecida como antes", not difere, repr(difere[:5]))


def provas_do_tempo():
    """Linhas enormes, sem quebra, com o sinal presente. O teto é folgado: o quadrático passa de minutos."""
    c, n = chave(), 200000

    def repetido(pedaco):
        return pedaco * (n // len(pedaco))

    sem_achado = (
        "token" + repetido("a"), "token " + repetido("ab-"), "token " + repetido("9.-"), "://" + repetido("a."),
        "token=" + repetido(" ") + '"', "--token" + repetido(" ") + "x", "token --" + repetido("a-"),
        repetido("--token=a="), repetido("--token=<a="), repetido("--token="), repetido("?token="),
        "?" + repetido("token-"), repetido("?a") + "token",
        repetido("x-api-key="), repetido("${a-"), "token " + repetido("<"), "token " + repetido("${env:"),
        "token " + repetido("a=b="), "token " + repetido("a: b= "), "token " + repetido("a: api-key= "),
    )
    inicio = time.time()
    for linha in sem_achado:
        S.julgar(".mcp.json", linha + "\n--token x")
    S.julgar("a.md", "--token" + repetido(" ") + "x\noutra")
    meio = repetido("ab-")
    soltos = [nome for nome, linha in (
        ("no fim", meio + " token=" + c), ("no meio", meio + " token=" + c + " " + meio),
        ("nome que começa por número", meio + " 9token=" + c), ("no endereço", meio + " https://x/?token=" + c),
        ("na opção", meio + " --token " + c), ("na senha do endereço", meio + " x://u:" + c + ARROBA + "h")
    ) if not S.julgar(".mcp.json", linha)]
    levou = time.time() - inicio
    conferir("a chave no fim ou no meio de uma linha enorme continua achada", not soltos, repr(soltos))
    conferir("linhas de 200 mil caracteres são conferidas em poucos segundos", levou < 20, "%.1f s" % levou)


def entregues():
    """Tudo o que o kit leva ao projeto, mais a documentação e os planos dele."""
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        m = json.load(f)
    origens = {p["origem"] for p in m["pecas"] + m["instancias"]} | {"pecas", "skills", "docs"}
    origens |= {n for n in os.listdir(KIT) if n.endswith(".md")}
    for origem in origens:
        caminho = os.path.join(KIT, origem)
        if os.path.isfile(caminho):
            yield origem
        for raiz, pastas, nomes in os.walk(caminho):
            pastas[:] = [p for p in pastas if p != "__pycache__"]
            for nome in nomes:
                if not nome.endswith((".pyc", ".log")):
                    yield os.path.relpath(os.path.join(raiz, nome), KIT)


def provas_do_que_o_kit_entrega():
    lidos, barrados = 0, []
    for rel in sorted(set(entregues())):
        try:
            with open(os.path.join(KIT, rel), encoding="utf-8") as f:
                texto = f.read()
        except UnicodeDecodeError:
            continue
        if "\0" not in texto:
            lidos += 1
            barrados += ["%s:%d %s" % (rel, a.linha, a.tipo) for a in S.julgar(rel, texto)]
    conferir("nenhum arquivo que o kit entrega, nem os docs dele, é recusado", lidos > 200 and not barrados,
             "\n".join(barrados[:12]) or str(lidos))


def enviar_recusa(ana, nome, esperados, segredos, env=None):
    """O enviar recusa, diz cada `arquivo:linha tipo mascara`, e não mostra chave nenhuma."""
    antes = ana.mesa.topo()
    ana.env.update(env or {})
    rc, saida = ana.amb("enviar")
    for k in env or {}:
        del ana.env[k]
    faltam = [e for e in esperados if not re.search(r"recusado: [0-9a-f]{12} " + re.escape(e), saida)]
    conferir(nome + ": o envio recusa, com o arquivo, a linha e o tipo",
             rc == 1 and not faltam and ana.mesa.topo() == antes, repr(faltam) + saida)
    conferir(nome + ": a chave não sai inteira", not any(s in saida for s in segredos), saida)


def provas_do_envio(tmp):
    mesa = Mesa(tmp, "formas", ("ana",), TUDO_APARTE)
    ana = mesa.devs[0]
    arquivos, esperados, segredos = {}, [], []
    for _, arquivo, linha, segredo, tipo in treze():
        linhas = arquivos.setdefault(arquivo, [])
        linhas.append(linha)
        esperados.append("%s:%d %s %s***" % (arquivo, len(linhas), tipo, segredo[:4]))
        segredos.append(segredo)
    for arquivo, linhas in arquivos.items():
        ana.escrever(arquivo, "\n".join(linhas) + "\n")
    rc, saida = ana.amb("salvar")
    assert rc == 0, saida
    enviar_recusa(ana, "as 13 formas", esperados, segredos)
    rc, saida = rodar(["git", "--git-dir", ana.gitdir(), "--work-tree", ana.projeto, "-c",
                       "core.hooksPath=" + os.path.join(ana.gitdir(), "hooks"), "push", "ambiente", "main"],
                      ana.projeto, ana.env)
    conferir("o pre-push do ambiente recusa as 13 formas", rc != 0 and all(e in saida for e in esperados)
             and not any(s in saida for s in segredos), saida)

    mesa = Mesa(tmp, "duas", ("ana",), TUDO_APARTE)
    ana = mesa.devs[0]
    c = chave()
    ana.manda(".mcp.json", '{"args": [\n "--api-key",\n "trocar"\n]}\n')
    ana.escrever(".mcp.json", '{"args": [\n "--api-key",\n "%s"\n]}\n' % c)
    ana.amb("salvar")
    # a opção já estava no servidor; o GIT_DIFF_OPTS de quem usa não pode tirar ela do contexto
    enviar_recusa(ana, "a opção na linha antiga e o valor na nova",
                  [".mcp.json:3 chave em opção %s***" % c[:4]], [c], {"GIT_DIFF_OPTS": "--unified=0"})


def provas_das_chamadas(tmp):
    mesa = Mesa(tmp, "muitos", ("ana",), TUDO_APARTE)
    ana = mesa.devs[0]
    for n in range(30):
        ana.escrever("docs/plans/%02d.md" % n, "plano %d\n" % n)
    ana.amb("salvar")
    gitdir, sha, feitas, git = ana.gitdir(), ana.head(), [], V._git

    def contar(*args, **k):
        feitas.append(args[1])
        return git(*args, **k)

    V._git = contar
    try:
        V.achados_do_commit(gitdir, sha, [])
    finally:
        V._git = git
    conferir("a varredura de um commit com 30 arquivos não chama o git por arquivo",
             sorted(feitas) == ["diff-tree", "log", "rev-list"], repr(feitas))


def provas_da_copia(tmp):
    gitdir, ordem, copiar = os.path.join(tmp, "copia.git"), [], sobreposto._copiar

    def anotar(origem, destino):
        ordem.append(os.path.basename(destino))
        copiar(origem, destino)

    sobreposto._copiar = anotar
    try:
        sobreposto.copiar_ganchos(gitdir)
    finally:
        sobreposto._copiar = copiar
    conferir("a lista de segredos é copiada antes da varredura que a importa",
             ordem.index("segredos.py") < ordem.index("varredura.py"), repr(ordem))
    ganchos = os.path.join(gitdir, "hooks")
    with open(os.path.join(ganchos, "segredos.py"), "rb") as a, open(SCRIPT, "rb") as b:
        conferir("o segredos.py vai ao git-dir igual ao do pacote", a.read() == b.read())
    alheio = os.path.join(tmp, "alheio")
    os.makedirs(alheio)
    with open(os.path.join(alheio, "segredos.py"), "w", encoding="utf-8") as f:
        f.write("raise SystemExit('o segredos.py do projeto foi importado')\n")
    env = {"PATH": os.environ["PATH"], "HOME": alheio, "GIT_CONFIG_GLOBAL": os.devnull, "PYTHONPATH": alheio}
    for nome, caminho in (("a cópia do git-dir", os.path.join(ganchos, "varredura.py")), ("a do pacote", V.__file__)):
        rc, saida = rodar([sys.executable, caminho], alheio, env)
        conferir("%s usa o segredos.py do kit, e não o do projeto" % nome, rc == 2 and "uso: varredura.py" in saida,
                 saida)
    conferir("e nenhum __pycache__ fica ao lado dela", not os.path.exists(os.path.join(ganchos, "__pycache__")))


def provas_do_commit(tmp):
    repo = os.path.join(tmp, "codigo")
    os.makedirs(repo)
    env = {"PATH": os.environ["PATH"], "HOME": tmp, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova" + ARROBA + "exemplo.invalid",
           "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova" + ARROBA + "exemplo.invalid"}

    def escrever(rel, texto):
        os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
        with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
            f.write(texto)

    def git(*args):
        rc, saida = rodar(["git"] + list(args), repo, env)
        assert rc == 0, saida

    def commit():
        return rodar([sys.executable, SCRIPT, "--commit"], repo, env)

    c = chave()
    git("init", "-q")
    escrever("CLAUDE.md", "token=%s\n" % c)
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit sem HEAD: acha no índice e sai 1", rc == 1 and saida.startswith("CLAUDE.md:1 segredo em "), saida)
    git("commit", "-qm", "ja estava")

    escrever("CLAUDE.md", "token=%s\noutra linha\n" % c)
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit não cobra a linha que o HEAD já tem", rc == 0 and saida == "", saida)

    ambiente = (".mcp.json", "spec/regras.md", "docs/plans/plano de ação.md", ".claude/x.json")
    for rel in ambiente + ("app.py", "docs/guia.md", "pacote/CLAUDE.md"):
        escrever(rel, "token: %s\n" % c)
    escrever("spec/imagem.bin", "token: %s\0" % c)
    git("add", "-A")
    rc, saida = commit()
    achados = sorted(l.split(":1 ")[0] for l in saida.splitlines())
    conferir("--commit olha os arquivos do ambiente, um achado por linha, e não o código",
             rc == 1 and achados == sorted(ambiente), saida)
    conferir("--commit mascara a chave e diz o que pôr no lugar",
             c not in saida and c[:4] + "*** (no lugar: ${VAR})" in saida, saida)
    escrever(".mcp.json", "limpo\n")
    rc, saida = commit()
    conferir("--commit lê o índice, e não o disco", rc == 1 and ".mcp.json:1" in saida, saida)

    fora = os.path.join(tmp, "sem-git")
    os.makedirs(fora)
    rc, saida = rodar([sys.executable, SCRIPT, "--commit"], fora, dict(env, GIT_CEILING_DIRECTORIES=tmp))
    conferir("--commit que não consegue ler sai 2", rc == 2 and "não deu para procurar segredo" in saida, saida)

    git("commit", "-qm", "limpa o que ficou")
    texto = "".join("linha %d do roteiro\n" % n for n in range(8))
    escrever("spec/antigo.md", texto + "token=%s\n" % c)
    escrever("app.py", texto + "token = %s\n" % c)
    git("add", "-A")
    git("commit", "-qm", "ja estava")
    git("mv", "spec/antigo.md", "spec/novo.md")
    escrever("spec/novo.md", texto + "token=%s\nmais uma\n" % c)
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit não cobra a linha que o arquivo renomeado já tinha", rc == 0 and saida == "", saida)
    outra = chave(25)
    escrever("spec/novo.md", texto + "token=%s\nsenha: %s\n" % (c, outra))
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit cobra a linha nova do renomeado, e só ela",
             rc == 1 and saida.startswith("spec/novo.md:10 ") and len(saida.splitlines()) == 1, saida)
    escrever("spec/novo.md", texto + "token=%s\n" % c)
    git("mv", "app.py", "spec/veio-do-codigo.md")
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit cobra inteiro o arquivo que vem do código para o ambiente",
             rc == 1 and saida.startswith("spec/veio-do-codigo.md:9 "), saida)
    git("commit", "-qm", "movido")

    rc, base = rodar(["git", "symbolic-ref", "--short", "HEAD"], repo, env)
    for ramo in ("um", "dois"):
        git("checkout", "-q", "-b", ramo, base.strip())
        escrever("spec/%s.md" % ramo, "token=%s\n" % c)
        git("add", "-A")
        git("commit", "-qm", ramo)
    git("checkout", "-q", base.strip())
    git("merge", "-q", "--no-commit", "um", "dois")
    rc, saida = commit()
    conferir("--commit num merge de vários lados não cobra o que veio deles", rc == 0 and saida == "", saida)
    escrever("spec/um.md", "token=%s\nsenha: %s\n" % (c, outra))
    git("add", "-A")
    rc, saida = commit()
    conferir("--commit num merge cobra a linha que nenhum lado tem",
             rc == 1 and saida.startswith("spec/um.md:2 ") and len(saida.splitlines()) == 1, saida)

    motivo = lambda texto: rodar([sys.executable, SCRIPT, "--motivo"], repo, dict(env, SEGREDO_OK=texto))
    rc, saida = motivo("é um valor de exemplo da bancada")
    conferir("--motivo aceita o motivo que diz por que não é chave", rc == 0 and saida == "", saida)
    rc, saida = motivo("o %s é de exemplo da bancada" % outra.upper())
    conferir("--motivo recusa o que repete o valor achado, sem o repetir",
             rc == 1 and "traz a chave" in saida and outra.lower() not in saida.lower(), saida)
    url = [("CLAUDE.md", a, v) for a, v in S._com_valor("CLAUDE.md", "x://app:Ab3defgh" + ARROBA + "h", None, ())]
    conferir("--motivo recusa o que repete só a senha do endereço",
             bool(S.recusa_do_motivo("a Ab3defgh é de exemplo", url)) and not S.recusa_do_motivo("é só de exemplo", url))
    # o mínimo do motivo é de 10 letras (AC-3604): dígito e pontuação não contam
    conferir("--motivo recusa o motivo de 9 letras, mesmo com dígitos de sobra",
             S.recusa_do_motivo("abcdefghi 1234567890", []) is not None)
    conferir("--motivo aceita o motivo de 10 letras, mesmo com dígitos de sobra",
             S.recusa_do_motivo("abcdefghij 1234567890", []) is None)

    todos = {c.rstrip("/") for grupo in destinos.GRUPOS_PADRAO.values() for c in grupo}
    conferir("os caminhos do --commit são os dos quatro grupos",
             all(S.do_ambiente(c) for c in todos) and set(S.AMBIENTE) <= todos,
             repr(sorted(todos)))

    with open(SCRIPT, encoding="utf-8") as f:
        imports = re.findall(r"^(?:import|from)\s+([A-Za-z_][\w.]*)", f.read(), re.M)
    conferir("o segredos.py usa só a biblioteca padrão", set(imports) <= {"collections", "os", "re", "subprocess",
                                                                         "sys"}, repr(imports))


def main():
    tmp = tempfile.mkdtemp(prefix="segredos-")
    try:
        provas_das_formas()
        provas_do_que_passa()
        provas_do_que_ja_era_achado()
        provas_do_endereco()
        provas_da_igualdade()
        provas_do_tempo()
        provas_do_que_o_kit_entrega()
        provas_do_envio(tmp)
        provas_das_chamadas(tmp)
        provas_da_copia(tmp)
        provas_do_commit(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


main()
print("segredos: %d falha(s)" % len(D.FALHAS))
sys.exit(1 if D.FALHAS else 0)
