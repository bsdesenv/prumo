#!/usr/bin/env python3
"""Caracterização da saída do instalar: o que a pessoa lê, byte a byte, numa instalação nova.

Roda o instalar.py de um kit falso (o instalador/ de verdade, o instalar.py de verdade, um atualizar que
aplica três peças e deixa uma pendência e um maquina.json pequeno) em cinco casos: o perfil mínimo, o
recomendado, o --simular e duas instalações que param numa ação com erro. Uma (`falha`) para com ações já
aplicadas. A outra (`falha-sem-feito`) roda uma instalação com sucesso antes, e só então faz o atualizar parar:
a rodada encontra tudo no lugar e para sem aplicar nada. Cada um roda sem terminal (stdout e
stderr em pipe, comparados separados) e com terminal simulado (stdin, stdout e stderr num pty, comparados
juntos). A saída, com o caminho temporário e o tempo trocados por marcas, é comparada linha a linha com o
gabarito deste arquivo. Mexer em texto do instalar, de onde ele morar, reprova aqui; mudar de lugar a
função que o monta, não.

`--mostrar` imprime o gabarito das saídas atuais, e `--gravar` o troca neste arquivo: só de propósito,
com o diff na mão. Sai 1 se alguma prova falhou.
"""
import json
import os
os.environ.setdefault("PRUMO_SEM_DETECCAO", "1")  # a máquina não marca agentes: o teste é o mesmo em toda máquina
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(ORIGEM, "tests", "instalar-auditoria"))
import driver  # noqa: E402

RESULTADOS = []
FALHAS = []

CATALOGO = {
    "custo": {"padrao": True, "decide": "usuario", "descricao": "medidor, avisos de consumo e skill consumo"},
    "rodape": {"padrao": True, "decide": "usuario", "descricao": "statusline com custo, contexto e cache"},
    "release": {"padrao": "sinal", "decide": "usuario", "descricao": "commitlint, pre-push e check de release"},
}

# O atualizar falso: aplica três peças e deixa uma editada pendente, como o de verdade faria; com o arquivo
# falhar-atualizar no projeto, para com um erro sem caminho (o texto dele não depende da pasta temporária).
ATUALIZAR_FALSO = '''import os

GIT = False


def alteradas():
    return []


def main(argv=None, resultado=None):
    if os.path.exists(os.path.join(argv[argv.index("--projeto") + 1], "falhar-atualizar")):
        raise ValueError("o atualizar falso parou")
    # como o de verdade, deixa no projeto a skill do prumo, que é o que faz a frase sair
    skill = os.path.join(argv[argv.index("--projeto") + 1], ".claude", "skills", "prumo")
    os.makedirs(skill, exist_ok=True)
    open(os.path.join(skill, "SKILL.md"), "w").close()
    resultado.update({"aplicadas": 3, "pendentes": [{"estado": "editada", "caminho": ".claude/hooks/a.py"}],
                      "avisos": []})
    return 1
'''

# Cada caso: os argumentos e o preparo, que recebe (kit, proj, env) e roda antes da rodada do caso.
ARGS_FALHA = ["--runtimes", "claude", "--ignorar", "nao", "--trava", "nao", "--sem-perguntas"]


def _atualizar_para(proj):
    with open(os.path.join(proj, "falhar-atualizar"), "w") as f:
        f.write("1\n")


def _instalar_e_atualizar_para(kit, proj, env):
    """Uma instalação que termina com sucesso (as ações ficam no lugar); só depois o atualizar passa a parar."""
    r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, *ARGS_FALHA],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError("a instalação de preparo saiu %d: %s%s" % (r.returncode, r.stdout, r.stderr))
    _atualizar_para(proj)


CASOS = {
    "minimo": (["--runtimes", "claude", "--ignorar", "nao", "--trava", "nao", "--sem-perguntas"], None),
    "recomendado": (["--runtimes", "claude", "--recomendado", "--sem-perguntas"], None),
    "simulacao": (["--runtimes", "claude", "--ignorar", "nao", "--trava", "nao", "--sem-perguntas",
                   "--simular"], None),
    # O ambiente por grupo: o resumo mostra o destino de cada grupo, não o ignorar e o versionar pendentes.
    "ambiente": (["--runtimes", "claude", "--ambiente", "maquina", "--trava", "nao", "--sem-perguntas"], None),
    "falha": (ARGS_FALHA, lambda kit, proj, env: _atualizar_para(proj)),
    "falha-sem-feito": (ARGS_FALHA, _instalar_e_atualizar_para),
}


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)


def montar_kit(base):
    kit = os.path.join(base, "kit")
    shutil.copytree(os.path.join(ORIGEM, "instalador"), os.path.join(kit, "instalador"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(kit, "pecas", "scripts"), exist_ok=True)  # o instalador/ lê o segredos.py
    shutil.copy(os.path.join(ORIGEM, "pecas", "scripts", "segredos.py"),
                os.path.join(kit, "pecas", "scripts", "segredos.py"))
    shutil.copy(os.path.join(ORIGEM, "instalar.py"), kit)
    with open(os.path.join(kit, "atualizar.py"), "w", encoding="utf-8") as f:
        f.write(ATUALIZAR_FALSO)
    os.makedirs(os.path.join(kit, "inst"))
    with open(os.path.join(kit, "inst", "agente.md"), "w", encoding="utf-8") as f:
        f.write("agente\n")
    with open(os.path.join(kit, "maquina.json"), "w", encoding="utf-8") as f:
        json.dump({"pecas": [{"origem": "inst/agente.md", "destino": ".claude/hooks/a.py", "sinal": "claude"}],
                   "instancias": [{"origem": "inst/agente.md", "destino": ".claude/agents/pleno.md",
                                   "sinal": "claude", "executavel": False}],
                   "pastas": [{"destino": ".claude/hooks", "sinal": "claude"}],
                   "ignorar": {"time": [".claude/hooks/"], "escolha": []}, "opcionais": CATALOGO},
                  f, indent=1, ensure_ascii=False)
    return kit


def projeto(base, nome):
    """Um projeto novo, com git e com a memória do Claude já escrita: o caminho dela leva o nome da pasta
    temporária, e a pendência que o cita quebraria a linha em lugar diferente a cada máquina."""
    p = os.path.join(base, "projetos", nome)
    os.makedirs(p)
    subprocess.run(["git", "-C", p, "init", "-q"], check=True)
    mem = os.path.join(base, "home", ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(p)),
                       "memory")
    os.makedirs(mem)
    for arquivo in ("spec-e-a-fonte-de-verdade.md", "MEMORY.md"):
        with open(os.path.join(mem, arquivo), "w", encoding="utf-8") as f:
            f.write("memória\n")
    return p


def normalizar(texto, base):
    """Só o que varia por rodada: o caminho temporário (e o projeto, que a verificação do terminal abrevia
    pelo tamanho dele), a versão do Python, o tempo e os quadros do spinner, que dependem de quantas voltas
    deu."""
    texto = texto.replace(os.path.realpath(base), "<TMP>").replace(base, "<TMP>")
    texto = re.sub(r"(Projeto conferido  \x1b\[2m)[^\x1b]*", r"\1<PROJ>", texto)
    texto = re.sub(r"Python \d+\.\d+", "Python <V>", texto)
    texto = re.sub(r"Instalado em \d+,\d s", "Instalado em <T> s", texto)
    return re.sub(r"\r[^\r\n]*\x1b\[33m[\u2800-\u28ff]\x1b\[0m ", "", texto)


def rodar_pipe(kit, proj, caso, env):
    r = subprocess.run([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, *CASOS[caso][0]],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
    return {"codigo": r.returncode, "stdout": r.stdout, "stderr": r.stderr}


def rodar_pty(kit, proj, caso, env, prazo=20):
    """stdin, stdout e stderr no mesmo pseudo-terminal: é o que liga o fio da tela."""
    mestre, escravo = os.openpty()
    proc = subprocess.Popen([sys.executable, os.path.join(kit, "instalar.py"), "--projeto", proj, *CASOS[caso][0]],
                            stdin=escravo, stdout=escravo, stderr=escravo, env=env, start_new_session=True)
    os.close(escravo)
    lido, fim = bytearray(), time.time() + prazo
    while time.time() < fim:
        prontos, _, _ = select.select([mestre], [], [], 0.1)
        if prontos:
            try:
                parte = os.read(mestre, 4096)
            except OSError:
                break
            if not parte:
                break
            lido.extend(parte)
        elif proc.poll() is not None:
            break
    # terminal fechado: quem fechou está saindo, e matar agora trocaria o código dele
    _, _, sobra = driver.encerrar(mestre, proc.pid, max(0.1, fim - time.time()), proc.poll)
    lido.extend(sobra)
    return {"codigo": proc.returncode, "terminal": lido.decode("utf-8", "replace")}


def coletar():
    """As saídas normalizadas, por caso e modo: o código de saída e o texto, em linhas."""
    base = tempfile.mkdtemp(prefix="saida-instalar-")
    try:
        home = os.path.join(base, "home")
        os.makedirs(home)
        gitcfg = os.path.join(base, "gitconfig")
        with open(gitcfg, "w") as f:
            f.write("[user]\n\tname = teste\n\temail = teste@example.com\n[commit]\n\tgpgsign = false\n")
        env = dict(os.environ, HOME=home, GIT_CONFIG_GLOBAL=gitcfg, GIT_CONFIG_NOSYSTEM="1", TERM="xterm",
                   COLUMNS="100", LINES="40", PRUMO_SEM_DETECCAO="1")
        for chave in ("NO_COLOR", "COLORTERM", "PRUMO_NODE"):
            env.pop(chave, None)
        kit = montar_kit(base)
        saidas = {}
        for caso, (_, preparo) in CASOS.items():
            for modo, rodar in (("pipe", rodar_pipe), ("pty", rodar_pty)):
                proj = projeto(base, caso + "-" + modo)
                if preparo:
                    preparo(kit, proj, env)
                r = rodar(kit, proj, caso, env)
                saidas[caso + "/" + modo] = {k: normalizar(v, base).split("\n") if isinstance(v, str) else v
                                              for k, v in r.items()}
        return saidas
    finally:
        shutil.rmtree(base, ignore_errors=True)


# O gabarito: a saída do instalar de antes de as funções de texto irem para instalador/tela/instalacao.py.
INICIO = "GABARITO = {"
FIM = "# fim do gabarito"
GABARITO = {
    'ambiente/pipe': {
        'codigo': 0,
        'stderr': [
            "aviso: o atualizar.py --aplicar saiu 1; a instalação segue com a pendência.",
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/ambiente-pipe",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release pendente                          |",
            "| git       Tudo só nesta máquina · trava nao                                  |",
            "| modelos   claude: principal pendente pleno=sonnet leve=haiku                 |",
            "+------------------------------------------------------------------------------+",
            "Instalando",
            "  ✓ linha  .git/info/exclude: spec/",
            "  ✓ linha  .git/info/exclude: docs/plans/",
            "  ✓ linha  .git/info/exclude: .claude",
            "  ✓ linha  .git/info/exclude: .opencode",
            "  ✓ linha  .git/info/exclude: .mcp.json",
            "  ✓ linha  .git/info/exclude: opencode.json",
            "  ✓ linha  .git/info/exclude: CLAUDE.md",
            "  ✓ linha  .git/info/exclude: AGENTS.md",
            "  ✓ kit.json:  mescla runtimes, git",
            "  ✓ pasta  .claude/hooks",
            "  ✓ copia  .claude/agents/pleno.md ########## 1/1",
            "  ! peças do kit  1 arquivo(s)",
            "  · 1 ação(ões) já estavam no lugar",
            "Instalado  5 arquivos, nada sobrescrito",
            "",
            "O agente termina lendo o seu projeto:",
            "  escreve a spec/ e o CLAUDE.md             4 documentos",
            "  decide os extras que dependem do código   1 módulo",
            "  cuida do restante                         1 tarefa",
            "  A lista inteira, sem escrever nada:",
            "    npx @bsdesenv/prumo@latest instalar --simular",
            "",
            "Não falta nada para você: o resto é do agente.",
            "",
            "Para ver num lugar só o que está pronto, o que anda e o que falta:",
            "  npx @bsdesenv/prumo painel",
            "",
            "Os comandos do prumo aqui: ./prumo --help",
            "",
            "Abra o Claude Code nesta pasta e cole:",
            "continue a instalação do prumo",
            "npmjs.com/package/@bsdesenv/prumo · MIT · prumo",
            "",
        ],
    },
    'ambiente/pty': {
        'codigo': 0,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte: decidir depois · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       Tudo só nesta máquina · trava desligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m3 arquivos no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[33m◆\u001b[0m  \u001b[1mInstalando\u001b[0m\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m░░░░░░░░░░\u001b[0m  0/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m█░░░░░░░░░\u001b[0m  1/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m██░░░░░░░░\u001b[0m  2/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m████░░░░░░\u001b[0m  3/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m█████░░░░░\u001b[0m  4/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m██████░░░░\u001b[0m  5/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m████████░░\u001b[0m  6/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m o que o git ignora    \u001b[33m█████████░\u001b[0m  7/8\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m o que o git ignora    \u001b[2m.git/info/exclude\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m░░░░░░░░░░\u001b[0m  0/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███░░░░░░░\u001b[0m  1/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███████░░░\u001b[0m  2/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m arquivos do projeto   \u001b[2mo registro das escolhas (kit.json) e 1 arquivo\u001b[0m\u001b[K\r",
            "\r\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m!\u001b[0m arquivos do kit       \u001b[2mo atualizar deixou pendência\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[2m· modelos dos agentes   em dia\u001b[0m\u001b[K\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Instalado em <T> s  \u001b[2m5 arquivos, nada sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  O agente termina lendo o seu projeto:\r",
            "  \u001b[2m│\u001b[0m    escreve a spec/ e o CLAUDE.md             \u001b[2m4 documentos\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    decide os extras que dependem do código   \u001b[2m1 módulo\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    cuida do restante                         \u001b[2m1 tarefa\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    A lista inteira, sem escrever nada:\r",
            "  \u001b[2m│\u001b[0m      \u001b[33mnpx @bsdesenv/prumo@latest instalar --simular\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Não falta nada para você: o resto é do agente.\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para ver num lugar só o que está pronto, o que anda e o que falta:\r",
            "  \u001b[2m│\u001b[0m    \u001b[33mnpx @bsdesenv/prumo painel\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Os comandos do prumo aqui: \u001b[33m./prumo --help\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            " \u001b[1;30;43m o \u001b[0m \u001b[1mAbra o Claude Code nesta pasta e cole:\u001b[0m\r",
            "     \u001b[33mContinue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.\u001b[0m\r",
            "     \u001b[2mnpmjs.com/package/@bsdesenv/prumo · MIT · prumo\u001b[0m\r",
            "",
        ],
    },
    'falha-sem-feito/pipe': {
        'codigo': 1,
        'stderr': [
            "aviso: a árvore do projeto tem mudanças não commitadas; o instalar segue sem mexer nelas.",
            "  roteiro: npx @bsdesenv/prumo@latest problemas arvore-suja",
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/falha-sem-feito-pipe",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release pendente                          |",
            "| git       ignorar nao · versionar pendente · trava nao                       |",
            "| modelos   claude: principal pendente pleno=sonnet leve=haiku                 |",
            "+------------------------------------------------------------------------------+",
            "Instalando",
            "  ✗ peças do kit  1 arquivo(s)",
            "      ValueError: o atualizar falso parou",
            "  · 3 ação(ões) já estavam no lugar",
            "+- Instalação interrompida ----------------------------------------------------+",
            "| nada foi aplicado antes da falha                                             |",
            "| ✗ atualizar.py --aplicar: 1 peças previstas: ValueError: o atualizar falso   |",
            "| parou                                                                        |",
            "| O que foi aplicado fica. Resolva o motivo e rode de novo: o instalador refaz |",
            "| só o que falta.                                                              |",
            "| npmjs.com/package/@bsdesenv/prumo · MIT · prumo                              |",
            "+------------------------------------------------------------------------------+",
            "  roteiro: npx @bsdesenv/prumo@latest problemas atualizar-falhou",
            "",
        ],
    },
    'falha-sem-feito/pty': {
        'codigo': 1,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m  \u001b[33m!\u001b[0m 3 arquivos não commitados\u001b[2m · o prumo não mexe neles\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  · prumo já instalado\r",
            "  \u001b[2m│\u001b[0m  \u001b[2m· suas respostas valem: só pergunto o que ficou em aberto\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte: decidir depois · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       configuração da IA no git · spec/ e docs/: decidir depois · trava desligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m1 arquivo no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[33m◆\u001b[0m  \u001b[1mInstalando\u001b[0m\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m░░░░░░░░░░\u001b[0m  0/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███░░░░░░░\u001b[0m  1/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███████░░░\u001b[0m  2/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[2m· arquivos do projeto   em dia\u001b[0m\u001b[K\r",
            "\r\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[31m✗\u001b[0m arquivos do kit       \u001b[2mparou em atualizar.py --aplicar: 1 peças previstas\u001b[0m\u001b[K\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[31m✗\u001b[0m  \u001b[1mValueError: o atualizar falso parou\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mUma peça não pôde ser copiada ou o `kit.json` não pôde ser gravado.\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para resolver\r",
            "  \u001b[2m│\u001b[0m  1. Rode o diagnóstico, que não escreve nada, e resolva o que ele apontar.\r",
            "  \u001b[2m│\u001b[0m  2. Depois aplique só o que é seguro com \u001b[33m--aplicar\u001b[0m, ou rode o instalador de novo: ele refaz só\r",
            "  \u001b[2m│\u001b[0m     o que falta.\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mmais casos: npx @bsdesenv/prumo@latest problemas atualizar-falhou\u001b[0m\r",
            "",
        ],
    },
    'falha/pipe': {
        'codigo': 1,
        'stderr': [
            "aviso: a árvore do projeto tem mudanças não commitadas; o instalar segue sem mexer nelas.",
            "  roteiro: npx @bsdesenv/prumo@latest problemas arvore-suja",
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/falha-pipe",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release pendente                          |",
            "| git       ignorar nao · versionar pendente · trava nao                       |",
            "| modelos   claude: principal pendente pleno=sonnet leve=haiku                 |",
            "+------------------------------------------------------------------------------+",
            "Instalando",
            "  ✓ kit.json:  mescla runtimes, git",
            "  ✓ pasta  .claude/hooks",
            "  ✓ copia  .claude/agents/pleno.md ########## 1/1",
            "  ✗ peças do kit  1 arquivo(s)",
            "      ValueError: o atualizar falso parou",
            "+- Instalação interrompida ----------------------------------------------------+",
            "| ✓ 3 ação(ões) aplicadas antes da falha                                       |",
            "| ✗ atualizar.py --aplicar: 1 peças previstas: ValueError: o atualizar falso   |",
            "| parou                                                                        |",
            "| O que foi aplicado fica. Resolva o motivo e rode de novo: o instalador refaz |",
            "| só o que falta.                                                              |",
            "| npmjs.com/package/@bsdesenv/prumo · MIT · prumo                              |",
            "+------------------------------------------------------------------------------+",
            "  roteiro: npx @bsdesenv/prumo@latest problemas atualizar-falhou",
            "",
        ],
    },
    'falha/pty': {
        'codigo': 1,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m  \u001b[33m!\u001b[0m 1 arquivo não commitado\u001b[2m · o prumo não mexe nele\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte: decidir depois · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       configuração da IA no git · spec/ e docs/: decidir depois · trava desligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m3 arquivos no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[33m◆\u001b[0m  \u001b[1mInstalando\u001b[0m\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m░░░░░░░░░░\u001b[0m  0/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███░░░░░░░\u001b[0m  1/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███████░░░\u001b[0m  2/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m arquivos do projeto   \u001b[2mo registro das escolhas (kit.json) e 1 arquivo\u001b[0m\u001b[K\r",
            "\r\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[31m✗\u001b[0m arquivos do kit       \u001b[2mparou em atualizar.py --aplicar: 1 peças previstas\u001b[0m\u001b[K\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[31m✗\u001b[0m  \u001b[1mValueError: o atualizar falso parou\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mUma peça não pôde ser copiada ou o `kit.json` não pôde ser gravado.\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para resolver\r",
            "  \u001b[2m│\u001b[0m  1. Rode o diagnóstico, que não escreve nada, e resolva o que ele apontar.\r",
            "  \u001b[2m│\u001b[0m  2. Depois aplique só o que é seguro com \u001b[33m--aplicar\u001b[0m, ou rode o instalador de novo: ele refaz só\r",
            "  \u001b[2m│\u001b[0m     o que falta.\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mmais casos: npx @bsdesenv/prumo@latest problemas atualizar-falhou\u001b[0m\r",
            "",
        ],
    },
    'minimo/pipe': {
        'codigo': 0,
        'stderr': [
            "aviso: o atualizar.py --aplicar saiu 1; a instalação segue com a pendência.",
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/minimo-pipe",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release pendente                          |",
            "| git       ignorar nao · versionar pendente · trava nao                       |",
            "| modelos   claude: principal pendente pleno=sonnet leve=haiku                 |",
            "+------------------------------------------------------------------------------+",
            "Instalando",
            "  ✓ kit.json:  mescla runtimes, git",
            "  ✓ pasta  .claude/hooks",
            "  ✓ copia  .claude/agents/pleno.md ########## 1/1",
            "  ! peças do kit  1 arquivo(s)",
            "  · 1 ação(ões) já estavam no lugar",
            "Instalado  5 arquivos, nada sobrescrito",
            "",
            "O agente termina lendo o seu projeto:",
            "  escreve a spec/ e o CLAUDE.md             4 documentos",
            "  decide os extras que dependem do código   1 módulo",
            "  cuida do restante                         1 tarefa",
            "  A lista inteira, sem escrever nada:",
            "    npx @bsdesenv/prumo@latest instalar --simular",
            "",
            "Falta você",
            "1. Pôr .claude/hooks/ no .gitignore e guardar a mudança no git.",
            "     echo '.claude/hooks/' >> .gitignore",
            "2. Escolher onde fica o ambiente de IA (no git do projeto, só neste",
            "   computador ou à parte).",
            "     npx @bsdesenv/prumo@latest instalar",
            "",
            "Para responder tudo com o padrão, rode de novo com --recomendado:",
            "     npx @bsdesenv/prumo@latest instalar --recomendado",
            "",
            "Para ver num lugar só o que está pronto, o que anda e o que falta:",
            "  npx @bsdesenv/prumo painel",
            "",
            "Os comandos do prumo aqui: ./prumo --help",
            "",
            "Abra o Claude Code nesta pasta e cole:",
            "continue a instalação do prumo",
            "npmjs.com/package/@bsdesenv/prumo · MIT · prumo",
            "",
        ],
    },
    'minimo/pty': {
        'codigo': 0,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte: decidir depois · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       configuração da IA no git · spec/ e docs/: decidir depois · trava desligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m3 arquivos no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[33m◆\u001b[0m  \u001b[1mInstalando\u001b[0m\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m░░░░░░░░░░\u001b[0m  0/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███░░░░░░░\u001b[0m  1/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███████░░░\u001b[0m  2/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m arquivos do projeto   \u001b[2mo registro das escolhas (kit.json) e 1 arquivo\u001b[0m\u001b[K\r",
            "\r\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m!\u001b[0m arquivos do kit       \u001b[2mo atualizar deixou pendência\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[2m· modelos dos agentes   em dia\u001b[0m\u001b[K\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Instalado em <T> s  \u001b[2m5 arquivos, nada sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  O agente termina lendo o seu projeto:\r",
            "  \u001b[2m│\u001b[0m    escreve a spec/ e o CLAUDE.md             \u001b[2m4 documentos\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    decide os extras que dependem do código   \u001b[2m1 módulo\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    cuida do restante                         \u001b[2m1 tarefa\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    A lista inteira, sem escrever nada:\r",
            "  \u001b[2m│\u001b[0m      \u001b[33mnpx @bsdesenv/prumo@latest instalar --simular\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Falta você\r",
            "  \u001b[2m│\u001b[0m  1. Pôr .claude/hooks/ no .gitignore e guardar a mudança no git.\r",
            "  \u001b[2m│\u001b[0m       \u001b[33mecho '.claude/hooks/' >> .gitignore\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  2. Escolher onde fica o ambiente de IA (no git do projeto, só neste computador ou à parte).\r",
            "  \u001b[2m│\u001b[0m       \u001b[33mnpx @bsdesenv/prumo@latest instalar\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para responder tudo com o padrão, rode de novo com --recomendado:\r",
            "  \u001b[2m│\u001b[0m       \u001b[33mnpx @bsdesenv/prumo@latest instalar --recomendado\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para ver num lugar só o que está pronto, o que anda e o que falta:\r",
            "  \u001b[2m│\u001b[0m    \u001b[33mnpx @bsdesenv/prumo painel\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Os comandos do prumo aqui: \u001b[33m./prumo --help\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            " \u001b[1;30;43m o \u001b[0m \u001b[1mAbra o Claude Code nesta pasta e cole:\u001b[0m\r",
            "     \u001b[33mContinue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.\u001b[0m\r",
            "     \u001b[2mnpmjs.com/package/@bsdesenv/prumo · MIT · prumo\u001b[0m\r",
            "",
        ],
    },
    'recomendado/pipe': {
        'codigo': 0,
        'stderr': [
            "aviso: o atualizar.py --aplicar saiu 1; a instalação segue com a pendência.",
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/recomendado-pipe",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release nao                               |",
            "| git       ignorar maquina · versionar spec · trava sim                       |",
            "| modelos   claude: principal=opus pleno=sonnet leve=haiku                     |",
            "| Quer trocar algo? Rode de novo com a opção: --opcional, --modelo, --ambiente |",
            "| ou --trava (instalar --help explica cada uma).                               |",
            "+------------------------------------------------------------------------------+",
            "Instalando",
            "  ✓ linha  .gitignore: .claude/hooks/",
            "  ✓ kit.json:  mescla runtimes, opcionais, modelos, git",
            "  ✓ pasta  .claude/hooks",
            "  ✓ copia  .claude/agents/pleno.md ########## 1/1",
            "  ! peças do kit  1 arquivo(s)",
            "  ✓ git  config core.hooksPath spec/_fontes/hooks",
            "  · 1 ação(ões) já estavam no lugar",
            "Instalado  5 arquivos, nada sobrescrito",
            "",
            "O agente termina lendo o seu projeto:",
            "  escreve a spec/ e o CLAUDE.md   4 documentos",
            "  cuida do restante               1 tarefa",
            "  A lista inteira, sem escrever nada:",
            "    npx @bsdesenv/prumo@latest instalar --simular",
            "",
            "Falta você",
            "1. Guardar no git a mudança do .gitignore, para ela valer para o time",
            "   todo.",
            "     git add .gitignore && git commit -m \"chore: ignora material de IA\"",
            "",
            "Para ver num lugar só o que está pronto, o que anda e o que falta:",
            "  npx @bsdesenv/prumo painel",
            "",
            "Os comandos do prumo aqui: ./prumo --help",
            "",
            "Abra o Claude Code nesta pasta e cole:",
            "continue a instalação do prumo",
            "npmjs.com/package/@bsdesenv/prumo · MIT · prumo",
            "",
        ],
    },
    'recomendado/pty': {
        'codigo': 0,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte opus · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       configuração da IA só nesta máquina · spec/ no git · docs/ fora · trava ligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m3 arquivos no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mQuer trocar algo? Rode de novo com a opção: --opcional, --modelo, --ambiente ou --trava\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2m(instalar --help explica cada uma).\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[33m◆\u001b[0m  \u001b[1mInstalando\u001b[0m\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m o que o git ignora    \u001b[2m.gitignore\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m░░░░░░░░░░\u001b[0m  0/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███░░░░░░░\u001b[0m  1/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m◒\u001b[0m arquivos do projeto   \u001b[33m███████░░░\u001b[0m  2/3\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m arquivos do projeto   \u001b[2mo registro das escolhas (kit.json) e 1 arquivo\u001b[0m\u001b[K\r",
            "\r\u001b[K\r  \u001b[2m│\u001b[0m  \u001b[33m!\u001b[0m arquivos do kit       \u001b[2mo atualizar deixou pendência\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[2m· modelos dos agentes   em dia\u001b[0m\u001b[K\r",
            "\r  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m trava de commit       \u001b[2mligada nesta máquina (core.hooksPath)\u001b[0m\u001b[K\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Instalado em <T> s  \u001b[2m5 arquivos, nada sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  O agente termina lendo o seu projeto:\r",
            "  \u001b[2m│\u001b[0m    escreve a spec/ e o CLAUDE.md   \u001b[2m4 documentos\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    cuida do restante               \u001b[2m1 tarefa\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    A lista inteira, sem escrever nada:\r",
            "  \u001b[2m│\u001b[0m      \u001b[33mnpx @bsdesenv/prumo@latest instalar --simular\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Falta você\r",
            "  \u001b[2m│\u001b[0m  1. Guardar no git a mudança do .gitignore, para ela valer para o time todo.\r",
            "  \u001b[2m│\u001b[0m       \u001b[33mgit add .gitignore && git commit -m \"chore: ignora material de IA\"\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Para ver num lugar só o que está pronto, o que anda e o que falta:\r",
            "  \u001b[2m│\u001b[0m    \u001b[33mnpx @bsdesenv/prumo painel\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  Os comandos do prumo aqui: \u001b[33m./prumo --help\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            " \u001b[1;30;43m o \u001b[0m \u001b[1mAbra o Claude Code nesta pasta e cole:\u001b[0m\r",
            "     \u001b[33mContinue a instalação do prumo: leia .claude/skills/prumo/SKILL.md e siga.\u001b[0m\r",
            "     \u001b[2mnpmjs.com/package/@bsdesenv/prumo · MIT · prumo\u001b[0m\r",
            "",
        ],
    },
    'simulacao/pipe': {
        'codigo': 0,
        'stderr': [
            "",
        ],
        'stdout': [
            "prumo · instalação",
            "  projeto   <TMP>/projetos/simulacao-pipe  (simulação: nada é escrito)",
            "  runtime   claude",
            "+- Resumo ---------------------------------------------------------------------+",
            "| agentes   claude                                                             |",
            "| módulos   custo sim · rodapé sim · release pendente                          |",
            "| git       ignorar nao · versionar pendente · trava nao                       |",
            "| modelos   claude: principal pendente pleno=sonnet leve=haiku                 |",
            "+------------------------------------------------------------------------------+",
            "Plano",
            "  ○ kit.json:  mescla runtimes, git",
            "  ○ pasta  .claude/hooks",
            "  ○ copia  .claude/agents/pleno.md",
            "  ○ peças do kit  1 arquivo(s)",
            "      .claude/hooks/a.py",
            "  ○ modelos:  claude: pleno=sonnet leve=haiku",
            "  ! 5 pendência(s) para o agente:",
            "  1. agente  spec/produto.md: escreva spec/produto.md com o que é do projeto",
            "  2. agente  spec/_fontes/review.md",
            "     escreva spec/_fontes/review.md com o que é do projeto",
            "  3. agente  CLAUDE.md: escreva CLAUDE.md com o que é do projeto",
            "  4. agente  spec/_IAdoc/AMBIENTE-IA.md",
            "     escreva spec/_IAdoc/AMBIENTE-IA.md com o que é do projeto",
            "  5. módulo  decida o opcional release (commitlint, pre-push e check de",
            "     release): rode com --opcional release=sim ou release=nao",
            "  ! 2 pendência(s) para o dev:",
            "  1. git  versionar",
            "     Sem resposta sobre versionar spec/ e docs/. Com `--versionar nenhum`,",
            "     `spec`, `docs` ou `ambos`, o instalar grava a escolha; sem ela, os dois",
            "     ficam fora do repositório.",
            "  2. git  .claude/hooks/",
            "     .claude/hooks/ não está no .gitignore, e a cobertura de time dele não é",
            "     escolha: `echo '.claude/hooks/' >> .gitignore` e commite.",
            "  roteiro: npx @bsdesenv/prumo@latest problemas opcional-pendente",
            "  Antes de o assistente continuar, instale o prumo. Rode na pasta do projeto: npx @bsdesenv/prumo@latest instalar",
            "",
        ],
    },
    'simulacao/pty': {
        'codigo': 0,
        'terminal': [
            "  \u001b[1m•\u001b[0m  \u001b[1mprumo\u001b[0m\u001b[2m · instalação do ambiente de IA\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Projeto conferido  \u001b[2m<PROJ>\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[32m✓\u001b[0m git na raiz, Python <V>\r",
            "  \u001b[2m│\u001b[0m  \u001b[2m· simulação: nada é escrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m◇\u001b[0m  Resumo\r",
            "  \u001b[2m│\u001b[0m  agentes   Claude Code\r",
            "  \u001b[2m│\u001b[0m  extras    custo e rodapé\r",
            "  \u001b[2m│\u001b[0m  modelos   Claude Code: forte: decidir depois · médio sonnet · leve haiku\r",
            "  \u001b[2m│\u001b[0m  git       configuração da IA no git · spec/ e docs/: decidir depois · trava desligada\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mvai escrever  \u001b[0m3 arquivos no projeto\r",
            "  \u001b[2m│\u001b[0m                \u001b[2mnada do que já existe é sobrescrito\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  .claude/  \u001b[2m2 arquivos\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  spec/     \u001b[2m1 arquivo\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            "  \u001b[2m│\u001b[0m  \u001b[33m! 5 pendências para o agente:\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    1. agente  spec/produto.md: escreva spec/produto.md com o que é do projeto\r",
            "  \u001b[2m│\u001b[0m    2. agente  spec/_fontes/review.md: escreva spec/_fontes/review.md com o que é do projeto\r",
            "  \u001b[2m│\u001b[0m    3. agente  CLAUDE.md: escreva CLAUDE.md com o que é do projeto\r",
            "  \u001b[2m│\u001b[0m    4. agente  spec/_IAdoc/AMBIENTE-IA.md\r",
            "  \u001b[2m│\u001b[0m       escreva spec/_IAdoc/AMBIENTE-IA.md com o que é do projeto\r",
            "  \u001b[2m│\u001b[0m    5. módulo  decida o opcional release (commitlint, pre-push e check de release): rode com\r",
            "  \u001b[2m│\u001b[0m       --opcional release=sim ou release=nao\r",
            "  \u001b[2m│\u001b[0m  \u001b[33m! 2 pendências para você:\u001b[0m\r",
            "  \u001b[2m│\u001b[0m    1. git  versionar\r",
            "  \u001b[2m│\u001b[0m       Sem resposta sobre versionar spec/ e docs/. Com `--versionar nenhum`, `spec`, `docs` ou\r",
            "  \u001b[2m│\u001b[0m       `ambos`, o instalar grava a escolha; sem ela, os dois ficam fora do repositório.\r",
            "  \u001b[2m│\u001b[0m    2. git  .claude/hooks/\r",
            "  \u001b[2m│\u001b[0m       .claude/hooks/ não está no .gitignore, e a cobertura de time dele não é escolha: `echo\r",
            "  \u001b[2m│\u001b[0m       '.claude/hooks/' >> .gitignore` e commite.\r",
            "  \u001b[2m│\u001b[0m  \u001b[2mroteiro: npx @bsdesenv/prumo@latest problemas opcional-pendente\u001b[0m\r",
            "  \u001b[2m│\u001b[0m\r",
            " \u001b[1;30;43m o \u001b[0m \u001b[1mAntes de o assistente continuar, instale o prumo. Rode na pasta do projeto:\u001b[0m\r",
            "     \u001b[33mnpx @bsdesenv/prumo@latest instalar\u001b[0m\r",
            "",
        ],
    },
}
# fim do gabarito


def primeira_diferenca(atual, esperado):
    for n, (a, e) in enumerate(zip(atual, esperado)):
        if a != e:
            return "linha %d: saiu %r, o gabarito tem %r" % (n + 1, a, e)
    return "saiu com %d linhas, o gabarito tem %d" % (len(atual), len(esperado))


def gabarito_em_codigo(saidas):
    """O gabarito como código Python, uma linha de texto por linha de código."""
    linhas = [INICIO]
    for chave in sorted(saidas):
        linhas.append("    %r: {" % chave)
        for campo in sorted(saidas[chave]):
            valor = saidas[chave][campo]
            if isinstance(valor, list):
                linhas.append("        %r: [" % campo)
                linhas += ["            %s," % json.dumps(linha, ensure_ascii=False) for linha in valor]
                linhas.append("        ],")
            else:
                linhas.append("        %r: %r," % (campo, valor))
        linhas.append("    },")
    linhas.append("}")
    return "\n".join(linhas) + "\n"


def gravar(saidas):
    """Troca o gabarito deste arquivo pelas saídas de agora: só de propósito, com o diff na mão."""
    caminho = os.path.realpath(__file__)
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    # as marcas, como linha inteira: as mesmas palavras dentro de uma string deste arquivo não valem
    comeco = texto.index("\n" + INICIO) + 1
    fim = texto.index("\n" + FIM + "\n", comeco) + 1
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto[:comeco] + gabarito_em_codigo(saidas) + texto[fim:])


def caso_terminal_fechado():
    """Um instalar que recusa, fecha o terminal e demora a sair: o rodar_pty espera o código dele, não o mata."""
    base = tempfile.mkdtemp(prefix="saida-instalar-")
    try:
        kit = os.path.join(base, "kit")
        os.makedirs(kit)
        with open(os.path.join(kit, "instalar.py"), "w", encoding="utf-8") as f:
            f.write("import os, time\n"
                    "os.write(2, b\"recusa\\n\"); os.close(0); os.close(1); os.close(2); time.sleep(0.3); os._exit(2)\n")
        r = rodar_pty(kit, projeto(base, "recusa"), "minimo", dict(os.environ, TERM="xterm"))
        conferir("rodar_pty: quem fecha o terminal e demora a sair não é morto, e o código é o dele",
                 r["codigo"] == 2 and "recusa" in r["terminal"])
    finally:
        shutil.rmtree(base, ignore_errors=True)


def caso_resumo_do_recomendado():
    """O resumo do recomendado fecha com a linha de como trocar (a da tela e a das flags), traz a linha do
    OpenCode em português, e só aparece quando o que foi respondido é o recomendado."""
    sys.path.insert(0, ORIGEM)
    from instalador import respostas as R
    from instalador.tela import instalacao as I

    def resposta(origem, **muda):
        valor = {"runtimes": ["claude", "opencode"], "opcionais.custo": True, "opcionais.rodape": True,
                 "opcionais.release": False, "ignorar": "maquina", "versionar": "spec", "trava": True}
        for papel, v in R.RECOMENDADO_MODELO["claude"].items():
            valor[R.MODELO + "claude." + papel] = v
        for papel in ("principal", "pleno", "leve"):
            valor[R.MODELO + "opencode." + papel] = None
        valor.update(muda)
        return {"valor": valor, "origem": {k: origem for k in valor}}

    def texto(linhas):
        """As linhas numa só, sem cor, sem o fio e sem a borda da caixa: a quebra de linha não conta."""
        return " ".join(re.sub(r"\x1b\[[0-9;]*m|[|│]", " ", "\n".join(linhas)).split())

    with tempfile.TemporaryDirectory() as proj:
        rec = texto(I.resumo_tela(resposta("tty"), [], proj, {}, None, True))
        flags = texto(I.resumo_tela(resposta("flag"), [], proj, {}, None, False))
        outro = texto(I.resumo_tela(resposta("tty", **{R.MODELO + "claude.leve": "sonnet"}), [], proj, {}, None, True))
        padrao = texto(I.resumo_tela(resposta("padrao"), [], proj, {}, None, True))
        conferir("o resumo do recomendado na tela fecha mandando voltar com ←",
                 rec.rstrip().endswith("Quer trocar algo? Volte com ←."))
        conferir("sem a pergunta (--recomendado), a linha manda rodar de novo com a opção",
                 "Quer trocar algo? Rode de novo com a opção: --opcional, --modelo, --ambiente ou"
                 in flags and "--trava (instalar --help explica cada uma)." in flags and "Volte com" not in flags)
        conferir("a linha do OpenCode diz em português que ele usa o modelo que a pessoa já usa",
                 "OpenCode: o modelo que você já usa" in rec and "médio: decidir depois" not in rec)
        conferir("com um modelo diferente do recomendado, ou só com os padrões, não há linha de como trocar",
                 "Quer trocar" not in outro and "Quer trocar" not in padrao)
        caixa = texto(I.resumo_escolhas(resposta("flag")))
        conferir("o resumo das flags traz a linha de como trocar e a do OpenCode",
                 "Quer trocar algo? Rode de novo com a opção" in caixa
                 and "opencode: o modelo que você já usa" in caixa)
        conferir("o resumo das flags sem o recomendado não traz a linha",
                 "Quer trocar" not in texto(I.resumo_escolhas(resposta("flag", trava=False))))


def caso_resumo_com_avisos_de_modelo():
    """Os avisos de modelo quebram dentro do trilho em 80 colunas; o fim manda voltar só a quem respondeu na tela."""
    from instalador import respostas as R
    from instalador.tela import instalacao as I
    resolvidos = {"claude": {"principal": "claude-opus-4-6", "pleno": "claude-haiku-4-5",
                             "leve": "claude-sonnet-5-5"},
                  "opencode": {p: "opencode-go/glm-5.3" for p in ("pleno", "principal", "leve")}}
    valor = {"runtimes": ["claude", "opencode"], "trava": True}
    for runtime, por in resolvidos.items():
        valor.update({R.MODELO + runtime + "." + p: v for p, v in por.items()})

    def resumo(origem, pergunta):
        with tempfile.TemporaryDirectory() as proj:
            r = {"valor": valor, "origem": {k: origem for k in valor}}
            return [re.sub(r"\x1b\[[0-9;]*m", "", l) for l in I.resumo_tela(r, [], proj, resolvidos, None, pergunta)]

    def corrido(linhas):
        return " ".join(" ".join(linhas).replace("│", " ").split())

    casos = {"na tela": resumo("tty", True), "sem pergunta": resumo("tty", False), "por flag": resumo("flag", True)}
    compridas = [l for linhas in casos.values() for l in linhas if len(l) > 80]
    conferir("com os avisos de modelo, toda linha do resumo cabe em 80 colunas e segue o trilho",
             not compridas and all(l.lstrip().startswith(("│", "◇")) for ls in casos.values() for l in ls))
    mesmo = ("No OpenCode, o modelo forte e o médio são o mesmo (opencode-go/glm-5.3). Funciona, mas quem confere "
             "o trabalho usa o mesmo modelo de quem o fez.")
    conferir("o aviso na tela diz o problema em palavras simples e manda voltar",
             mesmo + " Para trocar, escolha Voltar e corrigir." in corrido(casos["na tela"])
             and "--modelo" not in corrido(casos["na tela"]))
    conferir("sem a pergunta, ou com o modelo vindo de flag, o mesmo começo fecha com o comando",
             all(mesmo + " Para trocar: --modelo opencode:principal=ID ou --modelo opencode:pleno=ID"
                 in corrido(casos[n]) for n in ("sem pergunta", "por flag")))
    from instalador.borda.projeto import aviso_opencode_2
    with tempfile.TemporaryDirectory() as proj:
        linhas = [re.sub(r"\x1b\[[0-9;]*m", "", l) for l in I.resumo_tela(
            {"valor": valor, "origem": {k: "tty" for k in valor}}, [], proj, {}, aviso_opencode_2("2.3.0"), True)]
    conferir("o aviso do OpenCode 2.x cabe em 80 colunas, no trilho, com acento e o que fazer",
             all(len(l) <= 80 and l.lstrip().startswith(("│", "◇")) for l in linhas)
             and "OpenCode 2.3.0: o prumo é feito para o OpenCode 1.x. No 2.x, a trava de segurança e os avisos "
             "não carregam, e nenhum erro aparece na tela. Volte para a versão 1.19.5." in corrido(linhas))


def caso_resumo_conta_o_que_falta():
    """O resumo e a lista dos arquivos contam só o que ainda não existe no projeto."""
    sys.path.insert(0, ORIGEM)
    from instalador import copias
    from instalador.tela import instalacao as I

    def texto(linhas):
        return " ".join(re.sub(r"\x1b\[[0-9;]*m|[|│]", " ", "\n".join(linhas)).split())

    def escrever(*partes):
        caminho = os.path.join(*partes)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("x\n")

    with tempfile.TemporaryDirectory() as base:
        kit, proj = os.path.join(base, "kit"), os.path.join(base, "proj")
        os.makedirs(proj)
        for nome in ("instancia.md", "peca.md", "pasta/um.md", "pasta/dois.md"):
            escrever(kit, nome)
        manifesto = {"pastas": [], "instancias": [{"origem": "instancia.md", "destino": "instancia.md",
                                                   "sinal": "spec", "executavel": False}],
                     "pecas": [{"origem": "peca.md", "destino": "peca.md", "sinal": "spec"},
                               {"origem": "pasta", "destino": "spec/pasta", "sinal": "spec"}]}
        r = {"valor": {"runtimes": ["claude"]}, "origem": {"runtimes": "flag"}}

        def plano():
            ctx = {"kit": kit, "proj": proj, "manifesto": manifesto, "respostas": r, "mem": os.path.join(base, "mem")}
            return copias.planejar(ctx) + [{"tipo": "kitjson", "dados": {"runtimes": ["claude"]}}]

        def resumo(previsao=None):
            return texto(I.resumo_tela(r, plano(), proj, {}, None, False, previsao))

        conferir("projeto novo: o resumo conta todos os arquivos", "vai escrever 5 arquivos no projeto" in resumo())
        conferir("projeto novo: o resumo diz que nada do que existe é sobrescrito",
                 "nada do que já existe é sobrescrito" in resumo())
        for nome in ("instancia.md", "spec/pasta/um.md", "spec/_fontes/kit.json"):
            escrever(proj, nome)
        conferir("com parte no lugar, o resumo conta só o que falta", "vai escrever 2 arquivos no projeto" in resumo())
        lista = texto(I.arquivos_agrupados(plano(), proj, completo=True))
        conferir("a lista dos arquivos também só traz o que falta",
                 "peca.md" in lista and "spec/pasta" in lista and "instancia.md" not in lista
                 and "kit.json" not in lista)
        for nome in ("peca.md", "spec/pasta/dois.md"):
            escrever(proj, nome)
        cheio = resumo()
        conferir("com nada a criar, o resumo diz que não há nada novo no projeto",
                 "vai escrever nada novo no projeto" in cheio and "0 arquivo" not in cheio)
        conta = {"de": "v1.6.98", "para": "v1.6.100", "mudam": 13, "novos": 0, "saem": 0, "esperam": 0,
                 "ficam": 0, "atualiza": True, "escreve": True}
        so = resumo(conta)
        conferir("já instalado: diz quantos arquivos mudam, de que versão para que versão",
                 "vai atualizar 13 arquivos do kit, da v1.6.98 para a v1.6.100" in so
                 and "o que você editou fica como está" in so and "vai escrever" not in so)
        tudo = resumo(dict(conta, novos=2, saem=1, esperam=2))
        conferir("já instalado: o novo, o que sai e o que espera entram na frase, com número",
                 "vai atualizar 13 arquivos do kit, criar 2 e apagar 1 que saiu, da v1.6.98 para a v1.6.100" in tudo
                 and "2 arquivos esperam junto, por estarem ligados a um que você editou" in tudo)
        conferir("já instalado sem nada a gravar: diz que está em dia, naquela versão",
                 "o prumo já está em dia, na v1.6.100" in resumo(dict(conta, mudam=0, atualiza=False, escreve=False)))


def main():
    saidas = coletar()
    if "--mostrar" in sys.argv:
        print(gabarito_em_codigo(saidas), end="")
        return 0
    if "--gravar" in sys.argv:
        gravar(saidas)
        return 0
    for chave in sorted(GABARITO):
        igual = saidas.get(chave) == GABARITO[chave]
        conferir("saída de %s igual ao gabarito, byte a byte" % chave, igual)
        if not igual:
            for campo in sorted(GABARITO[chave]):
                if saidas.get(chave, {}).get(campo) != GABARITO[chave][campo]:
                    atual, esperado = saidas.get(chave, {}).get(campo), GABARITO[chave][campo]
                    detalhe = (primeira_diferenca(atual, esperado) if isinstance(atual, list)
                               else "saiu %r, o gabarito tem %r" % (atual, esperado))
                    print("        %s: %s" % (campo, detalhe))
    conferir("o gabarito cobre os casos (mínimo, recomendado, simulação, ambiente por grupo, falha e falha sem "
             "nada feito; sem e com terminal)",
             sorted(GABARITO) == sorted(saidas) and len(saidas) == 2 * len(CASOS))
    simulada = "\n".join(saidas["simulacao/pipe"]["stdout"])
    conferir("--simular com o custo ligado e sem precos.json: a tabela de preço não é pendência",
             "custo sim" in simulada and "precos" not in simulada)
    agente, _, dev = simulada.partition("para o agente:")[2].partition("para o dev:")
    conferir("--simular em pipe: o commit e o git saem para o dev, o que a IA escreve para o agente",
             ". agente  " in agente and ". git  " not in agente and ". git  " in dev and ". agente  " not in dev)
    terminal = "\n".join(saidas["simulacao/pty"]["terminal"])
    conferir("--simular no terminal: o grupo da pessoa diz para você",
             "para o agente:" in terminal and "para você:" in terminal and "para o dev" not in terminal)
    caso_terminal_fechado()
    caso_resumo_conta_o_que_falta()
    caso_resumo_do_recomendado()
    caso_resumo_com_avisos_de_modelo()
    print("\n%d provas, %d falhas" % (len(RESULTADOS), len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
