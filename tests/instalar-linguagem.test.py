"""O portão da experiência do instalador: o que o dev lê, de ponta a ponta, contra a árvore do kit.

Roda os cenários da auditoria (tests/instalar-auditoria) com o Claude Code, com o OpenCode e com os dois, num
terminal de verdade (pty), com binários falsos, HOME e repositório novos por corrida e repositórios git locais
no lugar do servidor. Confere o Recomendado (3 telas), os termos sem explicação (0), a frase de até 25
palavras, o "Falta você" com o passo certo em cada cenário, o mesmo fim nos pares, a ajuda dos seis comandos em
português, os cancelamentos, a continuação do Recomendado e os cenários do estado do remoto e da máquina.

O nome de uma opção (--etapa) não conta como termo: é o que o dev digita. Cada conferência tem a sua mutação:
a mesma regra, aplicada a um texto estragado, reprova. Sai 1 se alguma prova falhar ou, fora do
CI, se passar de 90 s.
"""
import hashlib
import glob
import json
import multiprocessing
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
import traceback

INICIO = time.monotonic()
RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tests", "instalar-auditoria"))
import driver  # noqa: E402
import medir  # noqa: E402

LIMITE_SEGUNDOS = 90
PRUMO = "node " + shlex.quote(os.path.join(RAIZ, "bin", "prumo.mjs"))
PRUMO_ARGV = shlex.split(PRUMO)
TERMOS = medir.carregar_termos()
RUNTIMES = ("claude", "opencode", "ambos")
NOMES = {"claude": "Claude Code", "opencode": "OpenCode"}
APARTE = ["--ambiente", "aparte", "--sem-perguntas"]
HOOKS = "spec/_fontes/hooks"

falhas = []
total = [0]


def conferir(nome, ok, detalhe=None):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)
        for linha in (detalhe or [])[:6]:
            print("         " + str(linha)[:220])


# O HOME e o gitconfig deste processo ficam numa pasta própria; cada corrida ainda tem os seus.
TMP = tempfile.mkdtemp()
os.environ["HOME"] = TMP
os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(TMP, "gitconfig")


# --------------------------------------------------------------------------------------------------------------
# As regras de conferência: funções puras sobre o texto, para valer na saída de verdade e na estragada.
# --------------------------------------------------------------------------------------------------------------

RE_OPCAO = re.compile(r"(?<![\w-])--[\w-]+")
RE_PASSO = re.compile(r"^(\d+)\.\s+(.*)$")
PREF_INSTALAR = r"(?:npx @bsdesenv/prumo@\S+ instalar|python3 \S*instalar\.py)"
PREF_AMBIENTE = r"(?:npx @bsdesenv/prumo@\S+ ambiente|python3 \S*ambiente\.py)"
# tipo: (começo do título, o comando de cada linha que ele traz). O comando é a linha inteira.
TIPOS = {
    "commit": (r"Guardar no git a mudança do \.gitignore",
               [r'git add \.gitignore && git commit -m "chore: ignora material de IA"']),
    "onde": (r"Escolher onde fica o ambiente de IA", [PREF_INSTALAR]),
    "trava": (r"Ligar a trava de commit, que barra", [PREF_INSTALAR + r" --trava sim"]),
    "modelos": (r"Escolher os modelos que ficaram sem resposta \(([^)]+)\)", [PREF_INSTALAR]),
    "ambiente": (r"(?:Depois de terminar com o assistente: l|L)evar o ambiente a um servidor",
                 [PREF_AMBIENTE + r" remoto <URL>", PREF_AMBIENTE + r" enviar", PREF_INSTALAR]),
    "servidor": (r"(?:Depois de terminar com o assistente: e|E)nviar ao servidor o que você mudou", [PREF_AMBIENTE + r" enviar"]),
    "recomendado": (r"Para responder tudo com o padrão, rode de novo com --recomendado:",
                    [PREF_INSTALAR + r" --recomendado"]),
}
# A ordem do contrato dos passos: o commit, onde fica o ambiente, a trava, os modelos e o ambiente.
ORDEM = ("commit", "onde", "trava", "modelos", "ambiente", "servidor", "recomendado")
LETRAS_DO_AMBIENTE = ("a) Crie um repositório novo, privado e vazio", "b) Ligar o ambiente ao servidor",
                      "c) Enviar leva o ambiente para fora deste computador", "d) Noutro computador")
EXEMPLOS_DO_AMBIENTE = ('"New repository"', '"Create blank project"', "No GitHub", "No GitLab",
                        "https://servidor/equipe/ambiente.git")


def termos_soltos(texto):
    """As linhas com termo da lista, sem explicação: o termo entre parênteses e o nome de opção não contam."""
    return [t["linha"] + "  [" + ", ".join(t["termos"]) + "]"
            for t in medir.termos_soltos(RE_OPCAO.sub(" ", texto), TERMOS)]


def normal(texto):
    return " ".join(texto.split())


def passos_do(bloco):
    """O bloco "Falta você" em passos: [(tipo ou None, número, linhas)]. A linha do --recomendado é um passo à parte."""
    brutos = []
    for linha in bloco[1:]:
        linha = linha.strip()
        achou = RE_PASSO.match(linha)
        if achou:
            brutos.append([achou.group(1), [achou.group(2)]])
        elif linha.startswith("Para responder tudo"):
            brutos.append(["", [linha]])
        elif linha and brutos:
            brutos[-1][1].append(linha)
    passos = []
    for numero, linhas in brutos:
        tipo, quem = None, None
        for nome, (titulo, _) in TIPOS.items():
            achou = re.match(titulo, normal(" ".join(linhas)))
            if achou:
                tipo, quem = nome, (achou.group(1) if achou.groups() else None)
                break
        passos.append((tipo, numero, linhas, quem))
    return passos


def problemas_do_falta(bloco, texto, esperado):
    """O que destoa do esperado no "Falta você". esperado: {tipo: True | o que o título cita entre parênteses}.
    Só os tipos ali existem; a ordem é a do contrato; cada passo traz o seu comando em linha própria."""
    passos = passos_do(bloco)
    if not esperado:
        return [] if not passos and "Não falta nada para você" in texto else ["devia dizer que nada falta"]
    problemas = []
    achados = [p[0] for p in passos]
    for tipo in ORDEM:
        if tipo in esperado and tipo not in achados:
            problemas.append("falta o passo " + tipo)
        if tipo not in esperado and tipo in achados:
            problemas.append("passo a mais: " + tipo)
    for tipo, _, linhas, _ in passos:
        if tipo is None:
            problemas.append("passo que nenhum tipo explica: " + " ".join(linhas))
    numeros = [p[1] for p in passos if p[1]]
    if numeros != [str(i) for i in range(1, len(numeros) + 1)]:
        problemas.append("numeração fora de ordem: %s" % numeros)
    posicoes = [ORDEM.index(t) for t in achados if t]
    if posicoes != sorted(posicoes):
        problemas.append("ordem fora do contrato: %s" % [t for t in achados if t])
    for tipo, _, linhas, quem in passos:
        if tipo not in esperado:
            continue
        for comando in TIPOS[tipo][1]:
            if not any(re.fullmatch(comando, linha.strip()) for linha in linhas):
                problemas.append("o passo %s não traz o comando %s em linha própria" % (tipo, comando))
        if tipo == "modelos" and quem != esperado[tipo]:
            problemas.append("o passo %s cita %r, e devia citar %r" % (tipo, quem, esperado[tipo]))
        corpo = normal(" ".join(linhas))
        if tipo == "ambiente":
            problemas += ["o ambiente não traz " + t for t in LETRAS_DO_AMBIENTE + EXEMPLOS_DO_AMBIENTE if t not in corpo]
        if tipo == "servidor":
            problemas += ["o servidor já ligado ainda traz " + t for t in ("a) Crie", "b) Ligar", " remoto <URL>")
                          if t in corpo]
    return problemas


def problemas_do_fim(texto, ef):
    """O fim tem os três blocos e o rodapé: o que foi feito, o "Falta você" ou o aviso de que nada falta, a frase
    para colar no assistente certo e o rodapé do pacote."""
    agente = ("o Claude Code ou o OpenCode" if len(ef) == 2 else "o " + NOMES[ef[0]])
    exigidos = ("O agente termina lendo o seu projeto:", "--simular", "Abra %s nesta pasta e cole:" % agente,
                "ontinue a instalação", "npmjs.com/package/@bsdesenv/prumo · MIT")
    corpo = normal(texto)
    problemas = ["o fim não traz: " + e for e in exigidos if e not in corpo]
    if not re.search(r"Instalado|Tudo em dia", texto):
        problemas.append("o fim não diz o que foi feito")
    if ("Falta você" in texto) == ("Não falta nada para você" in texto):
        problemas.append("o fim devia ter o Falta você ou o aviso de que nada falta, um dos dois")
    return problemas


def telas_do_recomendado(telas):
    return telas == ["Quais assistentes de IA você usa neste projeto?", "Como você quer instalar?", "Instalar agora?"]


def foto(*raizes):
    """O que há nas pastas: caminho e conteúdo de cada arquivo, as pastas vazias e o que o git do projeto guarda
    da escolha (config, exclude e HEAD). O .git fica fora, porque ler o estado já mexe no índice dele."""
    saida = {}
    for raiz in raizes:
        for atual, pastas, arquivos in os.walk(raiz):
            pastas[:] = sorted(p for p in pastas if p != ".git")
            for nome in arquivos:
                caminho = os.path.join(atual, nome)
                chave = os.path.relpath(caminho, raiz)
                if os.path.islink(caminho):
                    saida[(raiz, chave)] = os.readlink(caminho)
                else:
                    with open(caminho, "rb") as f:
                        saida[(raiz, chave)] = hashlib.sha256(f.read()).hexdigest()
            if not arquivos and not pastas:
                saida[(raiz, os.path.relpath(atual, raiz) + "/")] = None
        for dentro in ("config", "info/exclude", "HEAD"):
            caminho = os.path.join(raiz, ".git", dentro)
            if os.path.isfile(caminho):
                with open(caminho, "rb") as f:
                    saida[(raiz, ".git/" + dentro)] = hashlib.sha256(f.read()).hexdigest()
    return saida


# --------------------------------------------------------------------------------------------------------------
# Os cenários, numa corrida só cada um, em processos à parte: o que um escreve nunca chega a outro.
# --------------------------------------------------------------------------------------------------------------

def _medida(corrida):
    """A medida da auditoria sobre o que uma corrida do driver imprimiu."""
    medida = medir.analisar(corrida["bruto"], False, TERMOS)
    medida.update(codigo=corrida["codigo"], travou=corrida["travou"], erro=corrida["erro"],
                  sem_tela=corrida["sem_tela"])
    return medida


def _instalar(env, repo, args, ef, respostas=None):
    """Um `instalar` no terminal, com as flags dadas e os assistentes ef (o que o `--runtimes` leva)."""
    return _medida(driver.rodar(PRUMO_ARGV + ["instalar"] + args + ["--runtimes", ef], env, repo, respostas))


def _git(env, pasta, *args):
    feito = subprocess.run(["git"] + list(args), cwd=pasta, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True)
    if feito.returncode:
        raise RuntimeError("git %s saiu %d: %s" % (" ".join(args), feito.returncode, feito.stdout.strip()[-200:]))
    return feito.stdout.strip()


def _servidor_vazio(base, nome, env):
    """Um repositório git local e vazio, no lugar do servidor."""
    pasta = os.path.join(base, "servidor", nome)
    os.makedirs(pasta)
    _git(env, base, "init", "-q", "--bare", pasta)
    return pasta


def _ambiente_de(env):
    """A pasta do repositório do ambiente, que o instalar liga ao projeto."""
    return glob.glob(os.path.join(env["HOME"], ".prumo", "ambientes", "proj-*"))[0]


def _confirmar_remoto(env, repo, url):
    """O `ambiente remoto`, com o "sim" no terminal. Devolve o código de saída."""
    with driver.Sessao(PRUMO_ARGV + ["ambiente", "remoto", url], env, repo) as sessao:
        os.write(sessao.fd, b"s\r")
        sessao.ler_ate_o_fim(30)
        return sessao.fechar()


def _comando(env, repo, *args):
    feito = subprocess.run(PRUMO_ARGV + list(args), cwd=repo, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
    return feito.returncode, feito.stdout


def t_cenario(ident, rt):
    return medir.medir_cenario(ident, PRUMO, rt, TERMOS)


def t_spec(rt):
    """O atalho spec: a spec vai com o projeto e o resto fica na máquina; nada vai a um servidor."""
    ef = ",".join(medir.CONJUNTOS[rt])
    with medir.corrida_nova(rt) as (_, repo, env):
        return _instalar(env, repo, ["--ambiente", "spec", "--sem-perguntas"], ef)


def t_servidor(rt):
    """O ambiente à parte com o servidor já ligado: o `ambiente remoto` confirmado e o instalar de novo."""
    ef = ",".join(medir.CONJUNTOS[rt])
    with medir.corrida_nova(rt) as (base, repo, env):
        url = _servidor_vazio(base, "ambiente.git", env)
        preparo = _instalar(env, repo, APARTE, ef)
        remoto = _confirmar_remoto(env, repo, url)
        medida = _instalar(env, repo, APARTE, ef)
        medida.update(preparo=preparo["codigo"], remoto=remoto)
        return medida


def t_segunda_maquina(rt):
    """A segunda máquina: o ambiente sobe a um servidor local, e outro computador o traz com o `ambiente clonar`."""
    ef = ",".join(medir.CONJUNTOS[rt])
    with medir.corrida_nova(rt) as (base, repo, env):
        url = _servidor_vazio(base, "ambiente.git", env)
        _instalar(env, repo, APARTE, ef)
        _confirmar_remoto(env, repo, url)
        _comando(env, repo, "ambiente", "salvar")
        # o envio de verdade confere o conteúdo; aqui o servidor só precisa ter o que o clonar pede
        _git(env, _ambiente_de(env), "push", "--no-verify", url, "HEAD:refs/heads/main")
        with medir.corrida_nova(rt) as (_, repo2, env2):
            codigo, saida = _comando(env2, repo2, "ambiente", "clonar", url)
            confirmado = os.path.join(_ambiente_de(env2), "prumo", "remoto-confirmado")
            host = open(confirmado, encoding="utf-8").read().strip() if os.path.isfile(confirmado) else None
            medida = _instalar(env2, repo2, APARTE, ef)
            medida.update(clonar=codigo, clonar_saida=saida, host=host)
            return medida


def t_segundo_dev(rt):
    """O segundo dev no "junto": clona o código e liga a trava no próprio clone."""
    ef = ",".join(medir.CONJUNTOS[rt])
    flags = ["--sem-perguntas"]
    with medir.corrida_nova(rt) as (base, repo, env):
        codigo = _servidor_vazio(base, "codigo.git", env)
        _instalar(env, repo, ["--ambiente", "junto"] + flags, ef)
        _git(env, repo, "add", "-A")
        _git(env, repo, "-c", "core.hooksPath=" + os.devnull, "commit", "-q", "-m", "ambiente de IA")
        _git(env, repo, "push", "-q", codigo, "HEAD:refs/heads/main")
        clone = os.path.join(base, "dev2")
        _git(env, base, "clone", "-q", codigo, clone)

        def hooks(pasta):
            feito = subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=pasta, env=env,
                                   stdout=subprocess.PIPE, universal_newlines=True)
            return feito.stdout.strip()

        sem = dict(antes=hooks(clone), lido=_instalar(env, clone, flags, ef))
        sem["depois_do_instalar"] = hooks(clone)
        ligando = _instalar(env, clone, ["--trava", "sim"] + flags, ef)
        com = dict(depois=hooks(clone), lido=_instalar(env, clone, flags, ef), ligando=ligando["codigo"],
                   do_dev1=hooks(repo))
        return dict(sem=sem, com=com)


def _opencode_com_tres_modelos(env):
    """O OpenCode falso da corrida passa a listar três modelos: com dois, três papéis repetem um modelo, e o
    aviso de modelo repetido entra na conta."""
    caminho = env["PRUMO_OPENCODE"]
    if os.path.exists(caminho):
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\nif [ \"$1\" = models ]; then\n  echo 'google/gemini-x'\n"
                    "  echo 'google/gemini-mini'\n  echo 'google/gemini-pro'\n  exit 0\nfi\nexit 2\n")


def t_continuacao(rt):
    """O Recomendado deixa o OpenCode no modelo que a pessoa já usa; o instalar seguinte pergunta só esses e os grava."""
    with medir.corrida_nova(rt) as (_, repo, env):
        _opencode_com_tres_modelos(env)
        primeiro = _medida(driver.rodar(PRUMO_ARGV + ["instalar"], env, repo, []))
        respostas = [(r"modelo forte no OpenCode", [("ir", "gemini-pro"), "enter"]),
                     (r"modelo médio no OpenCode", [("ir", "gemini-x"), "enter"]),
                     (r"modelo leve no OpenCode", [("ir", "gemini-mini"), "enter"])]
        segundo = _medida(driver.rodar(PRUMO_ARGV + ["instalar"], env, repo, respostas))
        terceiro = _medida(driver.rodar(PRUMO_ARGV + ["instalar"], env, repo, []))
        with open(os.path.join(repo, "spec", "_fontes", "kit.json"), encoding="utf-8") as f:
            modelos = json.load(f).get("modelos", {})
        return dict(primeiro=primeiro, segundo=segundo, terceiro=terceiro, modelos=modelos)


# Cada tela em que o dev pode cancelar: o título e o que responder antes dela (o resto leva Enter).
TELAS_DO_CANCELAR = {
    "assistentes": (r"^Quais assistentes", []),
    "como instalar": (r"^Como você quer instalar", []),
    "modelo do OpenCode": (r"^Qual é o modelo forte no OpenCode", [medir.PERSONALIZAR]),
    "instalar agora": (r"^Instalar agora", []),
}


def t_cancelar(rt, tela, tecla):
    """Cancela na tela com a tecla dada, e confere que nada foi escrito no projeto nem no HOME."""
    titulo, antes_dela = TELAS_DO_CANCELAR[tela]
    with medir.corrida_nova(rt) as (_, repo, env):
        antes = foto(repo, env["HOME"])
        corrida = driver.rodar(PRUMO_ARGV + ["instalar"], env, repo, list(antes_dela) + [(titulo, [tecla])])
        texto = driver.limpar(corrida["bruto"])
        depois = foto(repo, env["HOME"])
        mudou = sorted(chave[1] for chave in set(antes) | set(depois) if antes.get(chave) != depois.get(chave))
        return dict(codigo=corrida["codigo"], erro=corrida["erro"], travou=corrida["travou"], texto=texto,
                    usou=titulo not in corrida["sem_tela"], mudou=mudou)


FUNCOES = {"cenario": t_cenario, "spec": t_spec, "servidor": t_servidor, "segunda": t_segunda_maquina,
           "dev2": t_segundo_dev, "continuacao": t_continuacao, "cancelar": t_cancelar}


def _tarefa(item):
    chave, nome, args = item
    try:
        return chave, FUNCOES[nome](*args)
    except Exception:  # a corrida que quebra é uma prova que falha, e não leva o resto junto
        return chave, {"excecao": traceback.format_exc().strip().splitlines()[-1]}


def tarefas():
    """A fila: primeiro os cenários que mais demoram. Cada item é (chave, função, argumentos)."""
    fila = []
    for rt in RUNTIMES:
        for nome in ("segunda", "dev2", "continuacao", "servidor", "spec"):
            fila.append(((nome, rt), nome, (rt,)))
        for tela in TELAS_DO_CANCELAR:
            if tela == "modelo do OpenCode" and rt == "claude":
                continue
            for tecla in ("esc", "ctrl-c"):
                fila.append((("cancelar", rt, tela, tecla), "cancelar", (rt, tela, tecla)))
    for rt in RUNTIMES:
        for ident in medir.CENARIOS:
            fila.append((("cenario", rt, ident), "cenario", (ident, rt)))
    return fila


def rodar_tudo():
    fila = tarefas()
    pessoas = max(2, min(8, os.cpu_count() or 2))
    with multiprocessing.get_context("fork").Pool(pessoas) as piscina:
        return dict(piscina.map(_tarefa, fila, chunksize=1))


# --------------------------------------------------------------------------------------------------------------
# O que cada cenário deve dizer
# --------------------------------------------------------------------------------------------------------------

def efetivos(ident, rt):
    """Os assistentes que o cenário instala: o primeiro da máquina, ou todos."""
    todos = medir.CONJUNTOS[rt]
    return todos[:1] if medir.CENARIOS[ident].get("rt") == "primeiro" else todos


def esperado(ident, rt):
    """O "Falta você" de cada cenário do instalar: os passos que ele traz, e o que o título dos modelos cita."""
    ef = efetivos(ident, rt)
    passos = {}
    if ident in ("A1", "B1"):
        passos["commit"] = True
    if ident in ("A5", "B2", "B3", "B5"):
        passos["trava"] = True
        passos["recomendado"] = True
    if ident in ("B2", "B3") and "claude" in ef:  # o OpenCode sem modelo não é passo: usa o que a pessoa já usa
        passos["modelos"] = NOMES["claude"]
    if ident in ("A3", "B2", "B4"):
        passos["ambiente"] = True
    return passos


def esperado_sem_resposta(rt, servidor=None, trava=True):
    """O "Falta você" de um `instalar --sem-perguntas` num projeto novo: a trava, os modelos do Claude Code e, com
    servidor ligado, o item que só leva e traz."""
    ef = medir.CONJUNTOS[rt]
    passos = {"modelos": NOMES["claude"]} if "claude" in ef else {}
    if trava:
        passos["trava"] = True
        passos["recomendado"] = True
    if servidor:
        passos["servidor"] = servidor
    return passos


def problemas_do_texto(medida, ajuda=False):
    """O que todo cenário deve cumprir: sem termo solto, sem frase de mais de 25 palavras (fora da ajuda)."""
    problemas = ["termo: " + t for t in termos_soltos(medida["texto"])]
    if not ajuda:
        problemas += ["frase longa: " + f for f in medir.frases_longas(medida["texto"])]
    if "sobreposto" in medida["texto"].lower():
        problemas.append("ainda diz sobreposto")
    return problemas


def problemas_da_corrida(medida, codigo=0):
    problemas = []
    if medida.get("excecao"):
        return ["a corrida quebrou: " + medida["excecao"]]
    if medida["erro"] or medida["travou"]:
        problemas.append("a corrida não acabou limpa: %s" % (medida["erro"] or "travou"))
    if medida["codigo"] != codigo:
        problemas.append("saiu %s, e devia sair %s" % (medida["codigo"], codigo))
    return problemas


def avaliar(medida, passos, codigo=0, ajuda=False):
    """Tudo o que uma corrida do instalar deve cumprir: acabar limpa, sem termo solto nem frase longa e com o
    "Falta você" esperado (passos None: a corrida não é do instalar)."""
    if medida.get("excecao"):
        return ["a corrida quebrou: " + medida["excecao"]]
    problemas = problemas_da_corrida(medida, codigo) + problemas_do_texto(medida, ajuda)
    if passos is not None:
        problemas += problemas_do_falta(medida["falta_voce"], medida["texto"], passos)
    return problemas


def mostrar(nome, problemas):
    conferir(nome, not problemas, problemas)


MODELOS_DO_OPENCODE = ["Qual é o modelo forte no OpenCode?", "Qual é o modelo médio no OpenCode?",
                       "Qual é o modelo leve no OpenCode?"]
ESCOLHIDOS = {"principal": "google/gemini-x", "leve": "google/gemini-mini", "pleno": "google/gemini-pro"}


def tem_modelos(medida):
    return "modelos" in [passo[0] for passo in passos_do(medida["falta_voce"])]


def problemas_da_continuacao(rt, c):
    """O Recomendado não pede os modelos do OpenCode e diz que ele usa o que a pessoa já usa; o instalar seguinte
    pergunta só eles e os grava. Sem OpenCode, nada disso se pergunta."""
    if c.get("excecao"):
        return ["a corrida quebrou: " + c["excecao"]]
    p, s, t = c["primeiro"], c["segundo"], c["terceiro"]
    problemas = problemas_da_corrida(p) + problemas_da_corrida(s) + problemas_da_corrida(t)
    problemas += problemas_do_texto(s) + problemas_do_texto(t)
    if "opencode" not in medir.CONJUNTOS[rt]:
        return problemas + (["sem OpenCode, o segundo instalar perguntou %s" % s["telas"]]
                            if [x for x in s["telas"] if "OpenCode" in x or x.startswith("Quais assistentes")] else [])
    if tem_modelos(p):
        problemas.append("o primeiro instalar não devia pedir modelo")
    if "o modelo que você já usa" not in normal(p["texto"]):
        problemas.append("a tela do Recomendado não diz que o OpenCode usa o modelo que a pessoa já usa")
    if s["telas"] != MODELOS_DO_OPENCODE + ["Instalar agora?"]:
        problemas.append("o segundo instalar perguntou %s" % s["telas"])
    if not ("já é o forte" in normal(s["texto"]) and "já é o médio" in normal(s["texto"])):
        problemas.append("a lista do OpenCode não marca o modelo já escolhido num degrau acima")
    if "suas respostas valem: só pergunto o que ficou em aberto" not in normal(s["texto"]):
        problemas.append("a tela não diz que só pergunta o que ficou em aberto")
    if c["modelos"].get("opencode") != ESCOLHIDOS:
        problemas.append("o registro ficou com %s" % c["modelos"].get("opencode"))
    if "claude" in medir.CONJUNTOS[rt] and set(c["modelos"].get("claude", {})) != {"principal", "leve", "pleno"}:
        problemas.append("os modelos do Claude Code se perderam: %s" % c["modelos"].get("claude"))
    return problemas + ["o %s instalar ainda manda escolher os modelos" % q
                        for q, medida in (("segundo", s), ("terceiro", t)) if tem_modelos(medida)]


def problemas_do_cancelar(c):
    """Cancelar sai 130, diz que nada foi escrito e como recomeçar, não despeja a pilha e deixa tudo como estava."""
    if c.get("excecao"):
        return ["a corrida quebrou: " + c["excecao"]]
    problemas = []
    if not c["usou"] or c["erro"] or c["travou"]:
        problemas.append("a tela não abriu (%s)" % (c["erro"] or "travou"))
    if c["codigo"] != 130:
        problemas.append("saiu %s" % c["codigo"])
    problemas += ["não diz " + f for f in ("instalação cancelada: nada foi escrito", "Para recomeçar:")
                  if f not in c["texto"]]
    if c["mudou"]:
        problemas.append("a pasta mudou: " + ", ".join(c["mudou"][:4]))
    if "Traceback" in c["texto"]:
        problemas.append("despejou a pilha")
    return problemas


def problemas_do_pipe(medida):
    """Em pipe, o fim é o mesmo texto: não sai a lista de pendências de antes, com a contagem."""
    return [] if medida["pendencias"]["total"] is None else ["em pipe, saiu a lista de %s pendência(s)"
                                                           % medida["pendencias"]["total"]]


def reordenar(bloco):
    """O bloco "Falta você" com os passos numerados na ordem contrária e renumerados."""
    passos = [p for p in passos_do(bloco) if p[1]]
    novo = ["Falta você"]
    for i, (_, _, linhas, _) in enumerate(reversed(passos), 1):
        novo += ["%d. %s" % (i, linhas[0])] + linhas[1:]
    return novo


# --------------------------------------------------------------------------------------------------------------
# A corrida
# --------------------------------------------------------------------------------------------------------------

R = rodar_tudo()

for rt in RUNTIMES:
    print("\n== assistentes: %s" % ", ".join(medir.CONJUNTOS[rt]))
    for ident, cenario in medir.CENARIOS.items():
        m = R[("cenario", rt, ident)]
        ajuda = bool(cenario.get("ajuda"))
        passos = esperado(ident, rt) if ident[0] in "AB" else None
        problemas = avaliar(m, passos, 1 if ident == "C2" else 0, ajuda)
        if not m.get("excecao"):
            if passos is not None:
                problemas += problemas_do_fim(m["texto"], efetivos(ident, rt))
            if cenario.get("pipe"):
                problemas += problemas_do_pipe(m)
            if ajuda:
                problemas += ["em inglês: " + linha for linha in m["ingles"]]
                problemas += [] if m["texto"].strip() else ["a ajuda saiu vazia"]
        mostrar("%s %s [%s]" % (ident, cenario["titulo"], rt), problemas)

    a1 = R[("cenario", rt, "A1")]
    conferir("o Recomendado faz 3 perguntas, e nenhuma é de modelo do OpenCode [%s]" % rt,
             telas_do_recomendado(a1["telas"]), a1["telas"])
    esperadas = {"claude": 7, "opencode": 9, "ambos": 10}[rt]
    conferir("o Personalizar segue com as telas de sempre (%d) [%s]" % (esperadas, rt),
             len(R[("cenario", rt, "A2")]["telas"]) == esperadas, R[("cenario", rt, "A2")]["telas"])
    for a, b in medir.PARES:
        diferenca = medir.comparar(R[("cenario", rt, a)]["fim_normalizado"], R[("cenario", rt, b)]["fim_normalizado"])
        conferir("a tela (%s) e a flag (%s) terminam no mesmo fim [%s]" % (a, b, rt), not diferenca, diferenca)
    conferir("o `ambiente estado` termina com o próximo passo [%s]" % rt,
             "Próximo passo:" in R[("cenario", rt, "C1")]["texto"])
    conferir("o `ambiente enviar` sem servidor ensina a criar o repositório [%s]" % rt,
             all(t in normal(R[("cenario", rt, "C2")]["texto"]) for t in LETRAS_DO_AMBIENTE + EXEMPLOS_DO_AMBIENTE))

# ---- o estado do remoto e da máquina
for rt in RUNTIMES:
    print("\n== estado do remoto e da máquina: %s" % ", ".join(medir.CONJUNTOS[rt]))
    mostrar("o atalho spec não traz o item do ambiente à parte [%s]" % rt,
            avaliar(R[("spec", rt)], esperado_sem_resposta(rt)))

    m = R[("servidor", rt)]
    mostrar("o à parte com o servidor ligado e o que enviar traz só o passo de enviar [%s]" % rt,
            avaliar(m, esperado_sem_resposta(rt, "local"))
            + ([] if m.get("excecao") or (m["preparo"], m["remoto"]) == (0, 0)
               else ["o preparo saiu %s e o remoto %s" % (m["preparo"], m["remoto"])]))

    m = R[("segunda", rt)]
    mostrar("a segunda máquina, depois do ambiente clonar, não manda criar o repositório [%s]" % rt,
            avaliar(m, esperado_sem_resposta(rt, "local"))
            + ([] if m.get("excecao") or (m["clonar"], m["host"]) == (0, "local")
               else ["o clonar saiu %s, host %r: %s" % (m["clonar"], m["host"], m["clonar_saida"][-120:])]))

for rt in RUNTIMES:
    d = R[("dev2", rt)]
    if d.get("excecao"):
        mostrar("o segundo dev no junto liga a trava no próprio clone [%s]" % rt, ["a corrida quebrou: " + d["excecao"]])
        continue
    sem, com = d["sem"], d["com"]
    mostrar("o segundo dev no junto, com o clone sem a trava, recebe o passo de ligá-la [%s]" % rt,
            avaliar(sem["lido"], esperado_sem_resposta(rt))
            + ([] if (sem["antes"], sem["depois_do_instalar"]) == ("", "") else ["o instalar ligou a trava sozinho"]))
    mostrar("o segundo dev liga a trava só no próprio clone, e o passo some quando o clone já a tem [%s]" % rt,
            avaliar(com["lido"], esperado_sem_resposta(rt, trava=False))
            + ([] if (com["ligando"], com["depois"], com["do_dev1"]) == (0, HOOKS, "")
               else ["o clone ficou com %r (instalar saiu %s) e o clone do dev 1 com %r"
                     % (com["depois"], com["ligando"], com["do_dev1"])]))

# ---- a continuação do Recomendado e os cancelamentos
for rt in RUNTIMES:
    mostrar("a continuação do Recomendado: o instalar seguinte pergunta só o que ficou em aberto e grava [%s]" % rt,
            problemas_da_continuacao(rt, R[("continuacao", rt)]))
for rt in RUNTIMES:
    problemas = []
    for tela in TELAS_DO_CANCELAR:
        for tecla in ("esc", "ctrl-c"):
            if ("cancelar", rt, tela, tecla) in R:
                problemas += ["%s com %s: %s" % (tela, tecla, p)
                              for p in problemas_do_cancelar(R[("cancelar", rt, tela, tecla)])]
    mostrar("cancelar em cada tela, com Esc e com Ctrl-C, sai 130 e não escreve nada [%s]" % rt, problemas)

# ---- as conferências não passam no vazio: a mesma regra, num texto estragado, reprova
print("\n== mutações")
a3 = R[("cenario", "ambos", "A3")]
b2 = R[("cenario", "ambos", "B2")]
b1 = R[("cenario", "ambos", "B1")]
a1 = R[("cenario", "ambos", "A1")]
DOIS = ("claude", "opencode")
fiel = problemas_do_falta(a3["falta_voce"], a3["texto"], esperado("A3", "ambos"))
conferir("a regra do Falta você passa na saída de verdade (A3, os dois assistentes)", not fiel, fiel)
sem_letra_b = [x for x in a3["falta_voce"] if not x.strip().startswith("b) Ligar")]
conferir("sem a letra b do ambiente, o passo reprova",
         problemas_do_falta(sem_letra_b, a3["texto"], esperado("A3", "ambos")) != [])
conferir("o passo da trava onde não é dele reprova, e o que falta também",
         problemas_do_falta(a3["falta_voce"], a3["texto"], dict(esperado("A3", "ambos"), trava=True)) != []
         and problemas_do_falta(b2["falta_voce"], b2["texto"], esperado("A3", "ambos")) != [])
conferir("os passos fora de ordem reprovam",
         problemas_do_falta(reordenar(b2["falta_voce"]), b2["texto"], esperado("B2", "ambos")) != [])
conferir("o servidor já ligado que ainda manda criar o repositório reprova",
         problemas_do_falta(a3["falta_voce"], a3["texto"], dict(
             {k: v for k, v in esperado("A3", "ambos").items() if k != "ambiente"}, servidor="local")) != [])
conferir("o fim sem o rodapé reprova",
         problemas_do_fim(a1["texto"].replace("npmjs.com/package/@bsdesenv/prumo", ""), DOIS) != []
         and problemas_do_fim(a1["texto"], DOIS) == [])
conferir("o fim que chama o assistente errado reprova", problemas_do_fim(a1["texto"], ("claude",)) != [])
conferir("uma quarta tela no Recomendado reprova", not telas_do_recomendado(a1["telas"] + ["Qual é o modelo forte no OpenCode?"])
         and not telas_do_recomendado(a1["telas"][:2]))
conferir("a palavra sobreposto em qualquer tela reprova",
         problemas_do_texto(dict(a1, texto=a1["texto"] + "\no sobreposto não tem remoto")) != []
         and problemas_do_texto(a1) == [])
conferir("o termo solto reprova, o entre parênteses e o nome de opção passam",
         termos_soltos("Cada etapa leva um minuto.") != []
         and termos_soltos("O repositório do ambiente (o sobreposto).") == []
         and termos_soltos("Rode com --etapa trava para ligar.") == []
         and termos_soltos("o sobreposto não tem remoto") != [])
conferir("a frase de 26 palavras reprova, a de 25 passa",
         medir.frases_longas(" ".join(["palavra"] * 26) + ".") != []
         and medir.frases_longas(" ".join(["palavra"] * 25) + ".") == [])
conferir("a ajuda com uma linha em inglês reprova",
         medir.linhas_em_ingles("Uso: prumo\nusage: prumo [-h]\n") != [] and medir.linhas_em_ingles("Uso: prumo\n") == [])
conferir("o fim diferente em uma linha reprova o par",
         medir.comparar(b1["fim_normalizado"], b1["fim_normalizado"][:-1] + ["outra linha"]) != []
         and medir.comparar(b1["fim_normalizado"], b1["fim_normalizado"]) == [])
continuacao, cancelar = R[("continuacao", "ambos")], R[("cancelar", "ambos", "instalar agora", "esc")]
conferir("a continuação reprova se o registro não grava, se pergunta de mais ou se o passo dos modelos fica",
         problemas_da_continuacao("ambos", continuacao) == []
         and problemas_da_continuacao("ambos", dict(continuacao, modelos={})) != []
         and problemas_da_continuacao("ambos", dict(continuacao, segundo=dict(
             continuacao["segundo"], telas=["Instalar agora?"]))) != []
         and problemas_da_continuacao("ambos", dict(continuacao, terceiro=dict(
             continuacao["terceiro"], falta_voce=b2["falta_voce"]))) != []
         and problemas_da_continuacao("ambos", dict(continuacao, primeiro=dict(continuacao["primeiro"], texto=""))) != [])
conferir("o cancelar reprova se sai 0, se escreve ou se não diz como recomeçar",
         problemas_do_cancelar(cancelar) == [] and problemas_do_cancelar(dict(cancelar, codigo=0)) != []
         and problemas_do_cancelar(dict(cancelar, mudou=["spec/x"])) != []
         and problemas_do_cancelar(dict(cancelar, texto=cancelar["texto"].replace("Para recomeçar:", ""))) != [])
conferir("o fim em pipe reprova se traz a lista de pendências de antes",
         problemas_do_pipe(b1) == [] and problemas_do_pipe(dict(b1, pendencias={"total": 3})) != [])
dev2 = R[("dev2", "ambos")]["com"]["lido"]
conferir("o clone que já tem a trava reprova se o passo da trava continua",
         problemas_do_falta(dev2["falta_voce"], dev2["texto"], esperado_sem_resposta("ambos", trava=False)) == []
         and problemas_do_falta(dev2["falta_voce"], dev2["texto"], esperado_sem_resposta("ambos")) != [])
with medir.corrida_nova("claude") as (_, repo_foto, env_foto):
    antes_foto = foto(repo_foto, env_foto["HOME"])
    conferir("a foto da pasta igual passa", foto(repo_foto, env_foto["HOME"]) == antes_foto)
    with open(os.path.join(repo_foto, "novo.txt"), "w") as f:
        f.write("x")
    com_arquivo = foto(repo_foto, env_foto["HOME"])
    conferir("um arquivo novo no projeto muda a foto", com_arquivo != antes_foto)
    with open(os.path.join(env_foto["HOME"], ".prumo"), "w") as f:
        f.write("x")
    conferir("um arquivo novo no HOME muda a foto", foto(repo_foto, env_foto["HOME"]) != com_arquivo)

segundos = time.monotonic() - INICIO
if os.environ.get("GITHUB_ACTIONS") == "true":  # na máquina do CI o relógio mede a máquina, e não o portão
    print("  info   o portão levou %.0f s; o limite de %d s vale fora do CI" % (segundos, LIMITE_SEGUNDOS))
else:
    conferir("o portão leva menos de %d s (levou %.0f s)" % (LIMITE_SEGUNDOS, segundos), segundos < LIMITE_SEGUNDOS)

print(f"\n{total[0] - len(falhas)}/{total[0]} provas ok" + (f"; falharam: {len(falhas)}" if falhas else ""))
sys.exit(1 if falhas else 0)
