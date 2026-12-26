#!/usr/bin/env python3
"""A entrada "Usar o ambiente da equipe", com duas pessoas num terminal de verdade.

A Ana instala o ambiente num repositório à parte e o envia; o Beto roda o instalar, escolhe o ambiente da equipe
e cola o endereço. Os servidores são repositórios bare locais; cada pessoa tem HOME e GIT_CONFIG_GLOBAL
próprios. O git que pergunta é um ssh falso, que lê do terminal como o de verdade. Cada mutação roda numa cópia
do kit com o trecho trocado.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

KIT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(KIT, "tests", "instalar-auditoria"))
sys.path.insert(0, KIT)
import driver  # noqa: E402
from instalador.ambiente.varredura import endereco_colado, endereco_para_equipe  # noqa: E402

SEGREDO = "Zq7segredoDoBeto"
ARROBA = "@"
SERVIDOR_SSH = "ssh://git" + ARROBA + "servidor.exemplo"
AGENTES, ENTRADA, ENDERECO, TRAVA = ("Quais assistentes", "Como você quer instalar", "endereço do ambiente",
                                     "Ligar a trava")
OPCAO = "Usar o ambiente da equipe"
FALHAS = []
TOTAL = [0]


def conferir(nome, ok, saida=""):
    TOTAL[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome, flush=True)
    if not ok:
        FALHAS.append(nome)
        print("".join("         " + l + "\n" for l in saida.splitlines()[-30:]), end="")


def corrido(texto):
    """A tela sem a corda e sem as quebras: a frase inteira, qualquer que seja a largura."""
    return " ".join(l.strip().lstrip("│").strip() for l in texto.splitlines() if l.strip().strip("│"))


class Pessoa:
    """Uma pessoa numa máquina: HOME, gitconfig e o projeto, clonado do servidor do código."""

    def __init__(self, mesa, nome):
        self.mesa, self.nome = mesa, nome
        self.casa = os.path.join(mesa.raiz, "casa-" + nome)
        os.makedirs(self.casa)
        self.gitconfig = os.path.join(self.casa, "gitconfig")
        with open(self.gitconfig, "w") as f:
            f.write("[user]\n name = %s\n email = %s@example.com\n[init]\n defaultBranch = main\n" % (nome, nome))
        falso = os.path.join(self.casa, "claude-falso")
        with open(falso, "w") as f:
            f.write('#!/bin/sh\n[ "$1" = --version ] && exit 1\nexit 0\n')
        os.chmod(falso, 0o755)
        self.env = {"PATH": os.environ["PATH"], "HOME": self.casa, "GIT_CONFIG_GLOBAL": self.gitconfig,
                    "LANG": "C.UTF-8", "TERM": "xterm", "PRUMO_CLAUDE": falso,
                    "PRUMO_OPENCODE": os.path.join(self.casa, "sem-opencode")}
        self.projeto = os.path.join(mesa.raiz, nome)
        self.rodar(["git", "clone", "-q", mesa.origem, self.projeto], mesa.raiz)

    def rodar(self, cmd, cwd=None, extra=None):
        r = subprocess.run(cmd, cwd=cwd or self.projeto, env=dict(self.env, **(extra or {})),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        return r.returncode, r.stdout

    def git(self, *args):
        return self.rodar(["git", *args])[1].strip()

    def amb(self, *args, **extra):
        return self.rodar([sys.executable, os.path.join(self.mesa.kit, "ambiente.py"), *args], extra=extra)

    def instalar(self, *args):
        return self.rodar([sys.executable, os.path.join(self.mesa.kit, "instalar.py"), "--projeto", self.projeto,
                           *args])

    def sessao(self, *args, extra=None, colunas=100, script="instalar.py"):
        resto = ["--projeto", self.projeto] if script == "instalar.py" else []
        return driver.Sessao([sys.executable, os.path.join(self.mesa.kit, script), *resto, *args],
                             dict(self.env, **(extra or {})), self.projeto, 60, colunas)

    def escrever(self, rel, texto):
        caminho = os.path.join(self.projeto, rel)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)

    def ler(self, rel):
        caminho = os.path.join(self.projeto, rel)
        if not os.path.exists(caminho):
            return None
        with open(caminho, encoding="utf-8") as f:
            return f.read()

    def ambientes(self):
        pasta = os.path.join(self.casa, ".prumo", "ambientes")
        return os.listdir(pasta) if os.path.isdir(pasta) else []

    def arvore(self):
        """O que há no projeto fora do .git, mais a configuração do git dele."""
        achados = []
        for base, pastas, arquivos in os.walk(self.projeto):
            pastas[:] = [p for p in pastas if p != ".git"]
            achados += [os.path.relpath(os.path.join(base, a), self.projeto) for a in arquivos]
        return sorted(achados), self.git("config", "--local", "--list")


def ate(sessao, texto, prazo=40):
    """Lê até o texto aparecer na tela, depois da última tecla."""
    limite = time.time() + prazo
    while time.time() < limite:
        fim = sessao._ler(0.1) == "fim"
        if texto in corrido(driver.limpar(sessao.desde_a_marca())):
            return True
        if fim:
            break
    return False


def digitar(sessao, texto):
    """O que a pessoa cola ou digita, de uma vez."""
    sessao.marca = len(sessao.bruto)
    sessao.confirmou = texto.endswith("\r")
    os.write(sessao.fd, texto.encode())


def ate_o_endereco(sessao):
    """Passa pelos agentes e escolhe o ambiente da equipe."""
    assert sessao.esperar_tela() and AGENTES in sessao.titulo(), driver.limpar(sessao.bruto)
    sessao.enviar("enter")
    assert sessao.esperar_tela() and ENTRADA in sessao.titulo(), driver.limpar(sessao.bruto)
    sessao.enviar(("ir", OPCAO), "enter")
    assert sessao.esperar_tela() and ENDERECO in sessao.titulo(), driver.limpar(sessao.bruto)


def terminar(sessao):
    """Lê até o fim e devolve (código, tudo o que o terminal mostrou)."""
    sessao.ler_ate_o_fim(90)
    codigo = sessao.fechar()
    return codigo, driver.limpar(bytes(sessao.bruto))


class Mesa:
    """O servidor do código, o do ambiente e a Ana, que já instalou e enviou."""

    def __init__(self, tmp, nome, kit=KIT, pronta=True, trava="sim", enviar=True):
        self.raiz, self.kit = os.path.join(tmp, nome), kit
        os.makedirs(self.raiz)
        self.origem = self.bare("origem.git")
        self.srv = self.bare("ambiente.git")
        self.ana = ana = Pessoa(self, "ana")
        ana.escrever("app.py", "x = 1\n")
        ana.git("add", "-A")
        ana.git("commit", "-qm", "inicio")
        ana.git("push", "-q", "origin", "HEAD")
        args = ["--runtimes", "claude", "--ambiente", "aparte", "--recomendado"]
        if not trava:
            args = ["--runtimes", "claude", "--ambiente", "aparte", "--sem-perguntas"]
        rc, saida = ana.instalar(*args)
        assert rc == 0, saida
        if pronta:
            self.assistente_termina()
        if enviar:
            self.enviar_primeiro()

    def bare(self, nome):
        repo = os.path.join(self.raiz, nome)
        env = {"PATH": os.environ["PATH"], "HOME": self.raiz, "GIT_CONFIG_GLOBAL": os.devnull}
        for cmd in (["git", "init", "-q", "--bare", repo],
                    ["git", "--git-dir", repo, "symbolic-ref", "HEAD", "refs/heads/main"]):
            subprocess.run(cmd, env=env, check=True)
        return repo

    def assistente_termina(self):
        """O que o segundo passo da instalação deixa: os documentos, as lacunas preenchidas e a seção."""
        ana = self.ana
        for rel in ("spec/produto.md", "spec/_fontes/review.md", "spec/_IAdoc/AMBIENTE-IA.md"):
            ana.escrever(rel, "# Do projeto\n")
        ana.escrever("CLAUDE.md", "# Projeto\n\n## Ambiente à parte\n\n`npx @bsdesenv/prumo ambiente receber`\n")
        with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
            manifesto = json.load(f)
        decide = []  # os extras que o assistente decide olhando o código
        for chave, cfg in manifesto["opcionais"].items():
            if cfg.get("decide") == "agente":
                decide += ["--opcional", chave + "=nao"]
        rc, saida = ana.instalar("--sem-perguntas", *decide)
        assert rc == 0, saida
        for inst in manifesto["instancias"]:
            texto = ana.ler(inst["destino"]) if not inst["destino"].startswith("$MEM") else None
            if texto is None:
                continue
            for marcador in inst.get("lacunas", []):
                # a lacuna entre aspas é de arquivo JSON: o que entra no lugar continua entre aspas
                texto = texto.replace(marcador, '"x"' if marcador.startswith('"') else "x")
            ana.escrever(inst["destino"], texto)
        json.loads(ana.ler(".claude/settings.json"))  # o que sai daqui tem de ser um projeto terminado de verdade
        rc, saida = ana.amb("salvar")
        assert rc == 0, saida

    def enviar_primeiro(self, url=None, **extra):
        ana = self.ana
        with ana.sessao("remoto", url or self.srv, script="ambiente.py", extra=extra) as s:
            assert ate(s, "[s/N]"), driver.limpar(s.bruto)
            digitar(s, "s\r")
            codigo, saida = terminar(s)
        assert codigo == 0, saida
        rc, self.primeiro_envio = ana.amb("enviar", **extra)
        assert rc == 0, self.primeiro_envio

    def beto(self, nome="beto"):
        return Pessoa(self, nome)


def ssh_falso(mesa, pergunta=True, trava_de_vez=False):
    """Um ssh que pergunta a senha no terminal, como o de verdade, e serve o repositório local."""
    caminho = os.path.join(mesa.raiz, "ssh-falso-%d%d" % (pergunta, trava_de_vez))
    with open(caminho, "w") as f:
        f.write("#!/bin/sh\n")
        if pergunta:
            f.write("echo \"Warning: Permanently added 'servidor' to the list of known hosts.\" >&2\n"
                    "printf 'Senha do servidor: ' > /dev/tty\nread senha < /dev/tty\n"
                    "[ \"$senha\" = abracadabra ] || { echo 'Permission denied (publickey).' >&2; exit 255; }\n")
        if trava_de_vez:
            f.write("sleep 60\n")
        f.write('for ultimo; do :; done\nexec sh -c "$ultimo"\n')
    os.chmod(caminho, 0o755)
    return {"GIT_SSH_COMMAND": shlex.quote(caminho), "GIT_SSH_VARIANT": "simple"}


def entrar_com(beto, endereco, extra=None, depois=(), colunas=100):
    """O caminho até o endereço, o endereço colado e, para cada tela seguinte, as teclas dadas."""
    with beto.sessao(extra=extra, colunas=colunas) as s:
        ate_o_endereco(s)
        digitar(s, endereco + "\r")
        for teclas in depois:
            assert s.esperar_tela(60), driver.limpar(s.bruto)
            s.enviar(*teclas)
        return terminar(s)


# --- o endereço que se passa adiante --------------------------------------------------------------------------

def provas_do_endereco():
    # {a} é a arroba e {s} o segredo: escritos por inteiro, a trava de genérico os tomaria por dado de verdade
    modelos = {
        "https://servidor/equipe/amb.git": "https://servidor/equipe/amb.git",
        "https://ana:{s}{a}servidor/e/amb.git": "https://servidor/e/amb.git",
        "https://{s}{a}github.com/e/amb.git": "https://github.com/e/amb.git",
        "http://oauth2:{s}{a}servidor:8443/e/amb.git?token={s}#x": "http://servidor:8443/e/amb.git",
        "https://ana:p{a}{s}{a}servidor/amb.git": "https://servidor/amb.git",
        "ssh://git{a}github.com/e/amb.git": "ssh://git{a}github.com/e/amb.git",
        "ssh://git:{s}{a}github.com:22/e/amb.git": "ssh://git{a}github.com:22/e/amb.git",
        "ssh://ana{a}servidor/srv/amb.git": "ssh://servidor/srv/amb.git",
        "git{a}github.com:e/amb.git": "git{a}github.com:e/amb.git",
        "ana{a}servidor:/srv/amb.git": "servidor:/srv/amb.git",
        "/srv/repos/amb{a}2.git": "/srv/repos/amb{a}2.git",
        "file:///srv/a{a}b/amb.git": "file:///srv/a{a}b/amb.git",
    }
    casos = {de.format(a=ARROBA, s=SEGREDO): para.format(a=ARROBA) for de, para in modelos.items()}
    erros = ["%s virou %s" % (url, endereco_para_equipe(url)) for url, quer in casos.items()
             if endereco_para_equipe(url) != quer]
    conferir("o endereço sai sem usuário, senha nem token, em toda forma de URL; o git@ do ssh fica",
             not erros, "\n".join(erros))
    alvo = "https://servidor/equipe/amb.git"
    colados = [alvo, '"%s"' % alvo, "'%s' " % alvo, "git clone " + alvo, 'git clone "%s"' % alvo,
               '"git clone %s"' % alvo]
    conferir("o endereço colado entre aspas ou com git clone na frente vale como o endereço",
             all(endereco_colado(c) == alvo for c in colados), str([endereco_colado(c) for c in colados]))


# --- o caminho inteiro ------------------------------------------------------------------------------------------

def caminho_inteiro(tmp):
    mesa = Mesa(tmp, "inteiro")
    ana, convite = mesa.ana, mesa.primeiro_envio
    junto = corrido(convite)
    conferir("Ana: o primeiro envio traz a mensagem pronta, com o acesso, o comando, a opção e o endereço",
             all(t in junto for t in ("Para a equipe usar o mesmo ambiente:",
                                      "Dê a cada pessoa acesso ao repositório", "npx @bsdesenv/prumo instalar",
                                      'Escolha "%s"' % OPCAO, mesa.srv)), convite)
    conferir("Ana: quem já tem o prumo lê o remover antes do instalar",
             "Se este projeto já tem o prumo aí, rode antes: npx @bsdesenv/prumo remover Depois rode: "
             "npx @bsdesenv/prumo instalar" in junto, convite)
    conferir("Ana: o aviso diz de que projeto é o ambiente, sem falar em ramo",
             "Este é o ambiente do projeto que está em " + mesa.origem in junto and "ramo" not in junto, convite)
    ana.escrever("spec/estado.md", "# Estado\n\nsegundo envio\n")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("Ana: o envio seguinte não repete a mensagem", rc == 0 and "Enviado" in saida
             and "Para a equipe" not in saida and OPCAO not in saida, saida)
    rc, saida = ana.amb("estado")
    mensagem = saida[saida.find("Para chamar alguém da equipe:"):]
    conferir("Ana: o estado, com a instalação pronta, traz a mensagem inteira de novo, com o endereço dentro dela",
             "Para chamar alguém da equipe:" in saida and "Endereço para a equipe:" not in saida
             and mensagem.split("\n", 1)[1].strip() == convite.split("Para a equipe usar o mesmo ambiente:\n")[1].strip(),
             saida)

    beto = mesa.beto()
    with beto.sessao() as s:
        assert s.esperar_tela()
        s.enviar("enter")
        assert s.esperar_tela()
        entrada = corrido(s.quadro_atual())
        s.enviar(("ir", OPCAO), "enter")
        assert s.esperar_tela()
        pergunta_crua = s.quadro_atual()
        pergunta = corrido(pergunta_crua)
        digitar(s, mesa.srv + "\r")
        codigo, saida = terminar(s)
    junto = corrido(saida)
    conferir("Beto: a entrada traz a opção com a dica",
             OPCAO in entrada and "alguém já o guardou num repositório à parte" in entrada, entrada)
    conferir("Beto: a pergunta diz de onde vem o endereço e dá um exemplo",
             "Qual é o endereço do ambiente da equipe?" in pergunta
             and "É o endereço que quem começou o projeto mandou." in pergunta and "Exemplo: https://" in pergunta
             and "esc cancelar" in pergunta, pergunta)
    conferir("Beto: o aviso do que o git pode perguntar sai antes da busca",
             0 < junto.find("Se o git pedir usuário ou senha") < junto.find("Ambiente trazido de"), saida)
    conferir("Beto: um Enter traz o ambiente, sem segunda confirmação, e sai 0",
             codigo == 0 and beto.ler("spec/estado.md") == "# Estado\n\nsegundo envio\n"
             and "Instalar agora?" not in junto and "Ambiente trazido de local" in junto, saida)
    conferir("Beto: com tudo pronto, o fim manda abrir o assistente e pedir a primeira tarefa",
             "Pronto: o ambiente da equipe está neste projeto." in junto
             and "Abra o Claude Code nesta pasta e peça a primeira tarefa." in junto
             and "continue a instalação" not in junto and "combine com a equipe" not in junto
             and "evar o ambiente" not in junto and "Enviar o ambiente ao servidor" not in junto
             and "Sem resposta sobre a trava" not in junto and "Ligar a trava" not in junto, saida)
    conferir("Beto: a trava que a equipe ligou vale no computador dele, sem perguntar",
             beto.git("config", "--get", "core.hooksPath") == "spec/_fontes/hooks", saida)
    conferir("Beto: nada fica por salvar", "Mudanças que ainda não foram salvas: 0" in beto.amb("estado")[1])

    blocos_da_documentacao(convite + "\n" + pergunta_crua + "\n" + saida, mesa.srv)

    ana.escrever("spec/estado.md", "# Estado\n\nda Ana\n")
    ana.amb("salvar")
    ana.amb("enviar")
    rc, saida = beto.amb("receber")
    conferir("Beto vê a mudança da Ana", rc == 0 and beto.ler("spec/estado.md") == "# Estado\n\nda Ana\n", saida)
    beto.escrever("spec/produto.md", "# Do Beto\n")
    beto.amb("salvar")
    rc, saida = beto.amb("enviar")
    conferir("Beto envia sem receber a mensagem da equipe", rc == 0 and "Para a equipe" not in saida, saida)
    rc, saida = ana.amb("receber")
    conferir("Ana vê a mudança do Beto", rc == 0 and ana.ler("spec/produto.md") == "# Do Beto\n", saida)
    return mesa


def blocos_da_documentacao(saida, servidor):
    """Os blocos ```equipe da documentação: cada linha é uma linha que as duas pessoas viram, com o endereço do
    servidor desta corrida trocado pelo do exemplo."""
    with open(os.path.join(KIT, "docs", "DOCUMENTACAO.md"), encoding="utf-8") as f:
        texto = f.read()
    blocos = [b.split("\n```", 1)[0] for b in texto.split("```equipe\n")[1:]]
    exemplo = "https://github.com/equipe/projeto-ambiente.git"
    vistas = {l.rstrip() for l in saida.replace(servidor, exemplo).splitlines()}
    faltam = [l for b in blocos for l in b.splitlines() if l.strip() and l.rstrip() not in vistas]
    conferir("a documentação mostra a tela da equipe com as linhas que saem de verdade",
             len(blocos) == 3 and not faltam, "\n".join(faltam))


def por_terminar_e_assistente_a_mais(tmp):
    mesa = Mesa(tmp, "por-terminar", pronta=False)
    beto = mesa.beto()
    with beto.sessao() as s:
        assert s.esperar_tela()
        s.enviar(("ir", "OpenCode"), "espaco", "enter")  # o Beto marca também o OpenCode
        assert s.esperar_tela()
        s.enviar(("ir", OPCAO), "enter")
        assert s.esperar_tela()
        digitar(s, mesa.srv + "\r")
        codigo, saida = terminar(s)
    junto = corrido(saida)
    conferir("quem começou não terminou: o fim de sempre, com a linha de combinar com a equipe",
             codigo == 0 and "combine com a equipe quem faz essa parte" in junto
             and "continue a instalação do prumo" in junto and "Pronto: o ambiente" not in junto
             and "evar o ambiente" not in junto and "Enviar o ambiente ao servidor" not in junto, saida)
    conferir("o assistente que o Beto marcou e a equipe não tem: uma linha com o comando que o inclui",
             "O ambiente da equipe não tem o OpenCode. Para incluir, rode:" in junto
             and "--runtimes claude,opencode" in junto, saida)
    rc, saida = beto.instalar("--runtimes", "claude,opencode")
    conferir("o comando da linha inclui o assistente no ambiente recebido",
             rc == 0 and os.path.isdir(os.path.join(beto.projeto, ".opencode")), saida)

    espera = corrido(mesa.primeiro_envio)
    conferir("Ana por terminar: o envio sai e, no lugar da mensagem, diz o que falta e quando ela aparece",
             "Enviado" in espera and "Antes de chamar a equipe, termine a instalação com o assistente. "
             "A mensagem para a equipe aparece no próximo envio." in espera
             and "Para a equipe usar" not in espera and OPCAO not in espera, mesa.primeiro_envio)
    conferir("Ana por terminar: o estado dá o endereço",
             "Endereço para a equipe: " + mesa.srv in mesa.ana.amb("estado")[1])
    conferir("Ana por terminar: o estado não traz a mensagem",
             "Para chamar alguém" not in mesa.ana.amb("estado")[1])
    outro = mesa.beto("beto-que-envia")  # sem o assistente a mais, que deixaria a Ana com o que terminar
    rc, saida = outro.amb("clonar", mesa.srv)
    assert rc == 0, saida
    outro.escrever("spec/do-beto.md", "do Beto\n")
    outro.amb("salvar")
    rc, saida = outro.amb("enviar")
    assert rc == 0, saida
    mesa.assistente_termina()  # o envio da Ana agora junta com o que o Beto mandou
    rc, saida = mesa.ana.amb("enviar")
    conferir("Ana pronta: o próximo envio, que junta o do Beto, traz a mensagem", rc == 0
             and mesa.ana.ler("spec/do-beto.md") == "do Beto\n" and "Para a equipe usar" in saida, saida)
    mesa.ana.escrever("spec/estado.md", "# Estado\n\nmais um\n")
    mesa.ana.amb("salvar")
    rc, saida = mesa.ana.amb("enviar")
    conferir("Ana pronta: a mensagem sai uma vez só", rc == 0 and "Para a equipe usar" not in saida, saida)


def endereco_errado_e_depois_o_certo(tmp, mesa):
    beto = mesa.beto("beto-errado")
    vazio = mesa.bare("vazio.git")
    outro = mesa.bare("codigo.git")
    mesa.ana.git("push", "-q", outro, "HEAD:main")  # um repositório com conteúdo, que não é um ambiente
    antes = beto.arvore()
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, "\r")
        assert ate(s, "Cole o endereço, ou aperte Esc para cancelar.")
        vistos = []
        for endereco in (os.path.join(mesa.raiz, "nao-existe.git"), vazio, outro):
            digitar(s, endereco + "\r")
            assert s.esperar_tela(60), driver.limpar(s.bruto)
            vistos.append(corrido(driver.limpar(s.desde_a_marca())))
            conferir("nada fica no computador depois do endereço que não serve: %s" % os.path.basename(endereco),
                     beto.arvore() == antes and not beto.ambientes(), vistos[-1])
        digitar(s, mesa.srv + "\r")
        codigo, saida = terminar(s)
    conferir("endereço errado: palavras simples, a linha do git e a volta à pergunta, com o cancelar",
             "Não consegui trazer o ambiente desse endereço." in vistos[0]
             and "se você já tem acesso ao repositório" in vistos[0] and "O git respondeu:" in vistos[0]
             and "Cole o endereço de novo, ou aperte Esc para cancelar." in vistos[0]
             and "recusado" not in vistos[0], vistos[0])
    conferir("repositório que não é um ambiente, vazio ou com código: diz isso e pergunta de novo",
             all("não tem um ambiente do prumo" in v and ENDERECO in v for v in vistos[1:]), "\n".join(vistos[1:]))
    conferir("depois do errado, o certo traz o ambiente", codigo == 0 and beto.ler("spec/produto.md") is not None,
             saida)

    beto = mesa.beto("beto-desiste")
    with beto.sessao() as s:
        ate_o_endereco(s)
        s.enviar("esc")
        codigo, saida = terminar(s)
    conferir("Esc na pergunta do endereço cancela sem escrever nada",
             codigo == 130 and "instalação cancelada: nada foi escrito" in saida and not beto.ambientes()
             and beto.ler("spec/produto.md") is None, saida)


def guardados(pessoa):
    """Os arquivos que o prumo tirou do projeto, por caminho relativo à pasta de cada vez."""
    base = os.path.join(pessoa.casa, ".prumo", "guardados")
    achados = {}
    for pasta, _, nomes in os.walk(base):
        for nome in nomes:
            rel = os.path.relpath(os.path.join(pasta, nome), base).split(os.sep, 1)[1]
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                achados[rel] = f.read()
    return achados


def ate_o_fim_com_enter(sessao):
    """Enter em toda tela que vier depois do que já foi respondido; devolve (código, saída)."""
    for _ in range(12):
        if not sessao.esperar_tela(60):
            break
        sessao.enviar("enter")
    return terminar(sessao)


def arquivo_diferente(tmp, mesa):
    beto = mesa.beto("beto-diferente")
    beto.escrever("CLAUDE.md", "o meu\n")
    antes = beto.arvore()
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, mesa.srv + "\r")
        assert s.esperar_tela(60), driver.limpar(s.bruto)
        quadro = corrido(s.quadro_atual())
        s.enviar(("ir", "Cancelar"), "enter")
        codigo, saida = terminar(s)
    conferir("arquivo do projeto diferente: a pergunta lista o arquivo e as duas escolhas, com o que cada uma faz",
             "Estes arquivos daqui são diferentes dos da equipe, ou só existem aqui:" in quadro and "CLAUDE.md" in quadro
             and "Guardar os meus e usar os da equipe" in quadro
             and "os seus vão para uma pasta fora do projeto" in quadro and "nada muda" in quadro, quadro)
    conferir("Cancelar: nada muda no projeto, nada é guardado e nada fica no computador",
             codigo == 130 and "instalação cancelada: nada foi escrito" in saida and beto.arvore() == antes
             and beto.ler("CLAUDE.md") == "o meu\n" and not beto.ambientes() and not guardados(beto), saida)

    codigo, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    junto = corrido(saida)
    conferir("Guardar os meus: o da equipe entra, o meu vai para fora do projeto e a tela diz a pasta",
             codigo == 0 and beto.ler("CLAUDE.md") == mesa.ana.ler("CLAUDE.md")
             and guardados(beto) == {"CLAUDE.md": "o meu\n"} and "Pronto: o ambiente" in junto
             and "Os seus arquivos ficaram guardados em ~/.prumo/guardados/beto-diferente-" in junto.replace("/ ", "/"),
             saida)



def so_aqui_e_guardar_que_nao_da(tmp, mesa):
    """O que só o Beto tem não vai à equipe sem ele saber; e o que o impede é dito antes de mexer em algo."""
    meus = {"spec/meu-rascunho.md": "rascunho\n", "docs/plans/meu-plano.md": "plano\n"}
    beto = mesa.beto("beto-so-aqui")
    for rel, conteudo in meus.items():
        beto.escrever(rel, conteudo)
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, mesa.srv + "\r")
        assert s.esperar_tela(60), driver.limpar(s.bruto)
        quadro = corrido(s.quadro_atual())
        s.enviar("enter")
        codigo, saida = terminar(s)
    junto = corrido(saida)
    conferir("só os que a equipe não tem: a pergunta aparece e lista o que é dele",
             "ou só existem aqui:" in quadro and "spec/meu-rascunho.md" in quadro and "docs/plans" in quadro, quadro)
    conferir("guardar: os dele saem do projeto, ficam inteiros na pasta de fora e a tela diz como levar",
             codigo == 0 and guardados(beto) == meus and all(beto.ler(r) is None for r in meus)
             and "Para levar algum à equipe, copie-o de volta." in junto, saida + str(guardados(beto)))
    conferir("depois de trazer, nada fica por salvar",
             "Mudanças que ainda não foram salvas: 0" in beto.amb("estado")[1], beto.amb("estado")[1])

    beto = mesa.beto("beto-clonar")
    beto.escrever("spec/meu-rascunho.md", "rascunho\n")
    rc, saida = beto.amb("clonar", mesa.srv)
    conferir("o clonar, que não pergunta, avisa o que só existe aqui e vai à equipe no próximo salvar",
             rc == 0 and "o próximo salvar os leva à equipe" in saida and "spec/meu-rascunho.md" in saida, saida)

    beto = mesa.beto("beto-agents")
    beto.escrever("CLAUDE.md", "o meu\n")
    os.symlink("CLAUDE.md", os.path.join(beto.projeto, "AGENTS.md"))
    codigo, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    atalho = os.path.join(beto.projeto, "AGENTS.md")
    conferir("guardar os meus com o AGENTS.md ligado ao CLAUDE.md: o ambiente entra e nada fica por salvar",
             codigo == 0 and "Pronto: o ambiente" in corrido(saida) and guardados(beto).get("CLAUDE.md") == "o meu\n"
             and beto.ler("CLAUDE.md") == mesa.ana.ler("CLAUDE.md")
             and os.path.lexists(atalho) == os.path.lexists(os.path.join(mesa.ana.projeto, "AGENTS.md"))
             and "Mudanças que ainda não foram salvas: 0" in beto.amb("estado")[1], saida + beto.amb("estado")[1])

    beto = mesa.beto("beto-sem-espaco")
    beto.escrever("CLAUDE.md", "o meu\n")
    beto.escrever(os.path.join(beto.casa, ".prumo", "guardados"), "não é pasta\n")
    antes = beto.arvore()
    codigo, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    junto = corrido(saida)
    conferir("guardar que não dá: diz o arquivo e o motivo, e os dele continuam no lugar",
             codigo == 1 and "não consegui guardar CLAUDE.md: sem espaço, ou a pasta não deixa escrever. "
             "Os seus continuam no lugar." in junto.lower().replace("claude.md", "CLAUDE.md").replace(
                 "os seus", "Os seus") and beto.arvore() == antes and not beto.ambientes()
             and "Traceback" not in saida, saida)

    beto = mesa.beto("beto-link")
    fora = os.path.join(mesa.raiz, "fora-do-beto")
    os.makedirs(fora)
    os.symlink(fora, os.path.join(beto.projeto, "spec"))
    codigo, saida = entrar_com(beto, mesa.srv)
    junto = corrido(saida)
    conferir("pasta do ambiente que aqui é um link: recusa clara, sem escrever por ele",
             codigo == 1 and "a pasta spec daqui é um link para outro lugar" in junto.replace("A pasta", "a pasta")
             and "Troque o link por uma pasta de verdade e rode de novo." in junto and not os.listdir(fora)
             and os.path.islink(os.path.join(beto.projeto, "spec")) and not beto.ambientes(), saida)


def comando_da_tela(saida):
    """A linha do git rm que a tela mandou rodar, como a pessoa a copia."""
    linhas = [l.strip().lstrip("│").strip() for l in saida.splitlines()]
    return shlex.split(next((l for l in linhas if l.startswith("git rm ")), "false"))


def no_codigo(tmp):
    """O arquivo do ambiente que está no git do código, posto pelo Beto e posto pela Ana: só o que a tela manda."""
    mesa = Mesa(tmp, "no-codigo")
    beto = mesa.beto("beto-pos")
    beto.escrever("CLAUDE.md", "o do Beto\n")
    beto.git("add", "-f", "CLAUDE.md")
    beto.git("commit", "-qm", "claude")
    antes = beto.arvore()
    codigo, saida = entrar_com(beto, mesa.srv)
    junto = corrido(saida)
    conferir("no git do código: nada muda, e a tela traz os dois passos e como rodar de novo",
             codigo == 1 and "Estes arquivos estão no git do código, e a equipe os guarda no ambiente à parte:"
             in junto and "CLAUDE.md" in junto and "1. Atualize o código: git pull" in junto
             and "2. Se eles continuarem no git, tire-os de lá (o arquivo fica no disco):" in junto
             and "e faça um commit." in junto and "Depois, rode de novo:" in junto
             and "Peça a quem começou" not in junto and "Nada foi mudado" not in junto
             and beto.arvore() == antes and not beto.ambientes(), saida)
    assert beto.rodar(["git", "pull", "-q"])[0] == 0
    rc, saida_rm = beto.rodar(comando_da_tela(saida))
    assert beto.rodar(["git", "commit", "-qm", "chore: tira do git"])[0] == 0
    conferir("posto pelo Beto: o comando da tela tira do git e o arquivo fica no disco",
             rc == 0 and beto.ler("CLAUDE.md") == "o do Beto\n" and not beto.git("ls-files", "CLAUDE.md"), saida_rm)
    codigo, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    conferir("posto pelo Beto: depois dos passos, o ambiente da equipe entra",
             codigo == 0 and "Pronto: o ambiente" in corrido(saida) and beto.ler("CLAUDE.md") == mesa.ana.ler(
                 "CLAUDE.md") and guardados(beto).get("CLAUDE.md") == "o do Beto\n", saida)

    mesa = Mesa(tmp, "da-ana", enviar=False)
    ana = mesa.ana
    ana.git("add", "-f", "CLAUDE.md", "spec/produto.md")
    ana.git("commit", "--no-verify", "-qm", "o ambiente no codigo")  # posto antes de a trava barrar
    assert ana.rodar(["git", "push", "--no-verify", "-q", "origin", "HEAD"])[0] == 0
    beto = mesa.beto()
    mesa.enviar_primeiro()
    convite = mesa.primeiro_envio
    junto = corrido(convite)
    conferir("Ana: antes da mensagem da equipe, o que ainda está no git do código e o comando",
             0 <= junto.find("Antes de chamar a equipe: estes arquivos ainda estão no git do código")
             < junto.find("Para a equipe usar") and "e envie o código, antes de chamar a equipe. Se não tirar agora, o seu próximo git pull pode parar." in junto, convite)
    rc, saida = ana.amb("estado")
    conferir("Ana: o estado traz o mesmo aviso do git do código antes da mensagem", 0 <= corrido(saida).find(
        "ainda estão no git do código") < corrido(saida).find("Para chamar alguém da equipe:"), saida)
    rc, saida_rm = ana.rodar(comando_da_tela(convite))
    commit, saida_commit = ana.rodar(["git", "commit", "-qm", "chore: tira o ambiente do git"])
    envio, saida_envio = ana.rodar(["git", "push", "-q", "origin", "HEAD"])
    conferir("Ana: o comando da tela, o commit e o envio passam com a trava ligada",
             commit == 0 and envio == 0, saida_commit + saida_envio)
    conferir("Ana: os arquivos ficam no disco dela",
             rc == 0 and ana.ler("CLAUDE.md") and ana.ler("spec/produto.md")
             and not ana.git("ls-files", "CLAUDE.md", "spec"), saida_rm)
    codigo, saida = entrar_com(beto, mesa.srv)
    conferir("posto pela Ana, o Beto com o código antigo: a mesma tela", codigo == 1
             and "1. Atualize o código: git pull" in corrido(saida), saida)
    assert beto.rodar(["git", "pull", "-q"])[0] == 0
    codigo, saida = entrar_com(beto, mesa.srv)
    conferir("posto pela Ana: o git pull basta", codigo == 0 and "Pronto: o ambiente" in corrido(saida)
             and beto.ler("CLAUDE.md") == ana.ler("CLAUDE.md"), saida)


def removeu_e_voltou(tmp, mesa):
    beto = mesa.beto("beto-removeu")
    codigo, saida = entrar_com(beto, mesa.srv)
    assert codigo == 0, saida
    beto.escrever("spec/estado.md", "salvo e não enviado\n")
    beto.amb("salvar")
    rc, saida = beto.rodar([sys.executable, os.path.join(mesa.kit, "remover.py"), "--projeto", beto.projeto,
                            "--sem-perguntas"])
    assert rc == 0 and len(beto.ambientes()) == 1, saida
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, 'git clone "%s"\r' % mesa.srv)
        codigo, saida = ate_o_fim_com_enter(s)
    junto = corrido(saida)
    antigos = [n for n in beto.ambientes() if "-antigo-" in n]
    conferir("removeu e voltou: o ambiente de antes muda de nome, a tela diz onde e quantas mudanças não saíram",
             codigo == 0 and len(antigos) == 1 and len(beto.ambientes()) == 2
             and "O ambiente que este projeto tinha antes ficou guardado em" in junto and antigos[0] in junto.replace(
                 " ", "") and "(1 mudança dele não tinha sido enviada)" in junto and "Pronto: o ambiente" in junto,
             saida)
    conferir("o endereço colado com git clone e aspas traz o ambiente", codigo == 0
             and "Endereço " + mesa.srv in " ".join(junto.split()), saida)


def instalou_sozinho_e_entrou(tmp, mesa):
    beto = mesa.beto("beto-sozinho")
    rc, saida = beto.instalar("--runtimes", "claude", "--ambiente", "maquina", "--recomendado")
    conferir("quem instala pela primeira vez não vê a linha da equipe", rc == 0 and "Recebeu da equipe" not in saida, saida)
    beto.escrever("CLAUDE.md", "# O meu projeto\n")  # o segundo passo, simulado
    beto.escrever("spec/produto.md", "# O meu produto\n")
    rc, saida = beto.rodar([sys.executable, os.path.join(mesa.kit, "instalar.py"), "--projeto", beto.projeto,
                            "--sem-perguntas"])
    linhas = [l.strip() for l in saida.rstrip().splitlines()[-3:]]
    conferir("quem já tem o prumo só neste computador vê, no fim, o caminho até o ambiente da equipe",
             rc == 0 and linhas[0] == "Recebeu da equipe o endereço do ambiente?"
             and linhas[1].startswith("Rode ") and "remover" in linhas[1]
             and linhas[2].startswith("e depois ") and "instalar" in linhas[2]
             and "guarda uma cópia" in linhas[1], saida)
    os.rename(os.path.join(beto.projeto, ".claude", "agents", "mecanico.md"), os.path.join(tmp, "mecanico-fora.md"))
    rc, saida = beto.instalar("--sem-perguntas")
    conferir("com algo a atualizar, a linha da equipe não aparece",
             rc == 0 and "Recebeu da equipe" not in saida, saida)
    with beto.sessao() as s:
        codigo, saida = ate_o_fim_com_enter(s)
    conferir("a mesma linha no terminal", codigo == 0 and "Recebeu da equipe o endereço do ambiente?" in saida, saida)
    rc, saida = beto.amb("clonar", mesa.srv)
    conferir("o clonar em cima de um prumo próprio diz isso logo, sem a lista de arquivos",
             rc == 1 and "já tem o prumo instalado aqui" in saida and "remover" in saida
             and "conteúdo diferente" not in saida and not beto.ambientes(), saida)
    rc, saida = beto.rodar([sys.executable, os.path.join(mesa.kit, "remover.py"), "--projeto", beto.projeto,
                            "--sem-perguntas"])
    assert rc == 0, saida
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, mesa.srv + "\r")
        codigo, saida = ate_o_fim_com_enter(s)
    meus = guardados(beto)
    conferir("o caminho inteiro: instalar sozinho, remover, instalar e usar o ambiente da equipe",
             codigo == 0 and "Pronto: o ambiente" in corrido(saida)
             and beto.ler("CLAUDE.md") == mesa.ana.ler("CLAUDE.md")
             and beto.ler("spec/produto.md") == mesa.ana.ler("spec/produto.md")
             and "# O meu" in "".join(meus.values()), saida + str(sorted(meus)))

    junto = mesa.beto("beto-nos-commits")
    junto.instalar("--runtimes", "claude", "--ambiente", "junto", "--recomendado")
    rc, saida = junto.instalar("--sem-perguntas")
    conferir("em dia e sem servidor, a linha aparece também com o ambiente nos commits do projeto",
             rc == 0 and "Recebeu da equipe o endereço do ambiente?" in saida, saida)


def so_opencode(tmp, mesa):
    beto = mesa.beto("beto-opencode")
    with beto.sessao() as s:
        assert s.esperar_tela()
        s.enviar(("ir", "OpenCode"), "espaco", "cima", "espaco", "enter")
        assert s.esperar_tela()
        s.enviar(("ir", OPCAO), "enter")
        assert s.esperar_tela()
        digitar(s, mesa.srv + "\r")
        codigo, saida = terminar(s)
    junto = corrido(saida)
    conferir("só OpenCode num ambiente só de Claude Code: um passo que falta, sem Pronto e sem mandar abrir o outro",
             codigo == 0 and "Falta um passo para usar o OpenCode: rode" in junto
             and "--runtimes claude,opencode" in junto and "e depois abra o OpenCode nesta pasta." in junto
             and "Pronto:" not in junto and "abra o Claude Code" not in junto and "Abra o Claude Code" not in junto,
             saida)


def o_envio_no_fim(tmp, mesa):
    ana = mesa.ana

    def reabrir():  # sem mudança no kit, o instalar no terminal não executa nada: não salva por ela
        with ana.sessao() as s:
            codigo, saida = ate_o_fim_com_enter(s)
        assert codigo == 0, saida
        return saida

    saida = reabrir()
    conferir("quem está em dia com o servidor não vê passo de envio nem a linha da equipe",
             "nviar ao servidor" not in saida and "Recebeu da equipe" not in saida, saida)
    ana.escrever("spec/estado.md", "# Estado\n\nmudei\n")
    saida = reabrir()
    conferir("a spec editada não vira tarefa do assistente: só o que falta salvar e enviar, sem nome de script",
             "1. Enviar ao servidor o que você mudou" in saida and "ambiente.py salvar" in saida
             and "ambiente.py enviar" in saida and "Depois de terminar" not in saida
             and "cuida do restante" not in saida and "saiu" not in saida and "atualizar.py" not in saida
             and "Recebeu da equipe" not in saida, saida)
    ana.amb("salvar")
    saida = reabrir()
    conferir("salvo e não enviado: o passo de enviar, com o título e o comando",
             "1. Enviar ao servidor o que você mudou" in saida and "ambiente.py enviar" in saida
             and "ambiente.py salvar" not in saida, saida)
    ana.amb("enviar")
    saida = reabrir()
    conferir("depois de enviar, o passo some", "nviar ao servidor" not in saida, saida)


def aviso_do_servidor_estreito(tmp, mesa):
    with mesa.ana.sessao("remoto", mesa.srv, script="ambiente.py", colunas=60) as s:
        assert ate(s, "[s/N]"), driver.limpar(s.bruto)
        antes = driver.limpar(s.bruto)
        digitar(s, "n\r")
        terminar(s)
    aviso = antes[:antes.index("[s/N]")]
    longas = [l for l in aviso.splitlines() if len(l.rstrip()) > 60 and mesa.srv not in l]
    conferir("o aviso do remoto, a 60 colunas, quebra entre palavras",
             not longas and "para fora deste computador" in " ".join(aviso.split()), aviso)
    conferir("o aviso do remoto diz, em palavras simples, que a senha não aparece",
             "Se o endereço tiver senha ou token, eles não aparecem na tela." in " ".join(aviso.split()), aviso)
    with mesa.ana.sessao("remoto", 'git clone "%s"' % mesa.srv, script="ambiente.py") as s:
        assert ate(s, "[s/N]"), driver.limpar(s.bruto)
        digitar(s, "s\r")
        codigo, saida = terminar(s)
    estado = mesa.ana.amb("estado")[1].splitlines()
    conferir("o remoto com o endereço colado entre aspas e git clone grava só o endereço",
             codigo == 0 and "     " + mesa.srv in estado, saida + "\n".join(estado))


def terminal_simples(tmp, mesa):
    beto = mesa.beto("beto-dumb")
    with beto.sessao(extra={"TERM": "dumb"}) as s:
        disse = ate(s, "clonar <url>")
        time.sleep(1)
        s._ler(0.5)
        antes = corrido(driver.limpar(s.bruto))
        digitar(s, "\x03")
        terminar(s)
    conferir("no terminal simples, o comando da equipe sai antes da primeira pergunta",
             disse and "equipe já guardou num repositório à parte" in antes
             and 0 <= antes.find("ambiente.py clonar <url>") < antes.find("(1)"), antes)
    rc, saida = beto.amb("--help")
    conferir("a ajuda do ambiente cita o caminho pelo instalar", OPCAO in " ".join(saida.split()), saida)


def volta_e_quem_ja_tem(tmp, mesa):
    beto = mesa.beto("beto-volta")
    for nome, tecla in (("←", "esquerda"), ("Backspace no campo vazio", "voltar")):
        with beto.sessao() as s:
            ate_o_endereco(s)
            digitar(s, "abc")
            assert ate(s, "abc")
            s.enviar("voltar", "voltar", "voltar")  # apaga o que escreveu, sem sair da pergunta
            assert ate(s, "› ▏") and ENDERECO in s.titulo(), driver.limpar(s.bruto)
            s.enviar(tecla)
            assert s.esperar_tela()
            de_volta, quadro = s.titulo(), s.quadro_atual()
            s.enviar("enter")  # o cursor ficou na opção de antes: o Enter a reabre
            assert s.esperar_tela()
            conferir("%s volta a \"Como você quer instalar?\" com a opção marcada" % nome,
                     ENTRADA in de_volta and any(m and OPCAO in t for m, t in driver.opcoes(quadro))
                     and ENDERECO in s.titulo(), quadro)
            s.enviar("esc")
            terminar(s)

    com_prumo = mesa.beto("beto-ja-tem")
    com_prumo.escrever("spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}) + "\n")
    with com_prumo.sessao() as s:
        assert s.esperar_tela()
        titulo, quadro = s.titulo(), corrido(s.quadro_atual())
        s.enviar("esc")
        terminar(s)
    conferir("projeto que já tem o prumo não oferece o ambiente da equipe",
             ENTRADA in titulo and "Recomendado" in quadro and OPCAO not in quadro, quadro)


def trava_sem_resposta(tmp):
    mesa = Mesa(tmp, "sem-trava", trava=None)
    gravado = json.loads(mesa.ana.ler("spec/_fontes/kit.json"))["git"]
    assert "trava" not in gravado, gravado
    for resposta, nome in (("sim", "beto"), ("nao", "beto-nao")):
        beto = mesa.beto(nome)
        with beto.sessao() as s:
            ate_o_endereco(s)
            digitar(s, mesa.srv + "\r")
            assert s.esperar_tela(60), driver.limpar(s.bruto)
            quadro = corrido(s.quadro_atual())
            s.enviar("enter") if resposta == "sim" else s.enviar("baixo", "enter")
            codigo, saida = terminar(s)
        hooks = beto.git("config", "--get", "core.hooksPath")
        novo = json.loads(beto.ler("spec/_fontes/kit.json"))["git"]
        conferir("trava sem resposta (%s): pergunta como o instalar, sem mandar rodar flag, e aplica" % resposta,
                 codigo == 0 and "Ligar a trava de commit?" in quadro and "nenhum commit é conferido" in quadro
                 and "--trava" not in saida and novo["trava"] is (resposta == "sim")
                 and novo["destinos"] == gravado["destinos"]
                 and hooks == ("spec/_fontes/hooks" if resposta == "sim" else ""), saida)
        conferir("trava (%s): a resposta fica salva no ambiente" % resposta,
                 "Mudanças que ainda não foram salvas: 0" in beto.amb("estado")[1])
    return mesa


def senha_no_terminal(tmp, mesa):
    ssh = SERVIDOR_SSH + mesa.srv
    beto = mesa.beto("beto-senha")
    with beto.sessao(extra=ssh_falso(mesa)) as s:
        ate_o_endereco(s)
        digitar(s, ssh + "\r")
        perguntou = ate(s, "Senha do servidor:")
        antes = corrido(driver.limpar(s.desde_a_marca()))
        digitar(s, "abracadabra\r")
        codigo, saida = terminar(s)
    conferir("o pedido de senha aparece no terminal, depois do aviso, e a resposta vale",
             perguntou and 0 <= antes.find("responda aqui mesmo") < antes.find("Senha do servidor:")
             and codigo == 0 and beto.ler("spec/produto.md") is not None, saida)

    beto = mesa.beto("beto-senha-errada")
    with beto.sessao(extra=ssh_falso(mesa)) as s:
        ate_o_endereco(s)
        digitar(s, ssh + "\r")
        assert ate(s, "Senha do servidor:")
        digitar(s, "errada\r")
        voltou = ate(s, "Cole o endereço de novo")
        s.enviar("esc")
        codigo, saida = terminar(s)
    conferir("senha errada não deixa a pessoa parada: diz o que houve e pergunta o endereço de novo",
             voltou and codigo == 130 and "Permission denied" in saida and not beto.ambientes(), saida)
    junto = corrido(saida)
    conferir("chave ssh recusada: manda cadastrar a chave ou usar o https, sem falar em token",
             "Este endereço usa uma chave ssh. Cadastre a sua no site do servidor, ou peça o endereço que começa "
             "com https." in junto and "token" not in junto
             and "O git respondeu: Permission denied" in junto and "O git respondeu: Warning" not in junto
             and "se você já tem acesso ao repositório" not in junto, saida)

    beto = mesa.beto("beto-espera")
    with beto.sessao(extra=ssh_falso(mesa, pergunta=False, trava_de_vez=True)) as s:
        ate_o_endereco(s)
        digitar(s, ssh + "\r")
        assert ate(s, "Para desistir, aperte Ctrl+C.")
        time.sleep(1)
        digitar(s, "\x03")
        codigo, saida = terminar(s)
    conferir("Ctrl+C numa busca que não anda cancela e não deixa resto: a próxima tentativa funciona",
             codigo == 130 and "instalação cancelada" in saida and not beto.ambientes()
             and "Traceback" not in saida, saida)


def credencial_nunca_aparece(tmp):
    """A URL com senha, dos dois lados: a Ana envia por ela, o Beto a cola."""
    mesa = Mesa(tmp, "credencial", enviar=False)
    url = SERVIDOR_SSH.replace(ARROBA, ":" + SEGREDO + ARROBA) + mesa.srv
    ssh = ssh_falso(mesa, pergunta=False)
    mesa.enviar_primeiro(url, **ssh)
    estado = mesa.ana.amb("estado", **ssh)[1]
    limpo = SERVIDOR_SSH + mesa.srv
    conferir("Ana: a mensagem e o estado trazem o endereço sem a senha",
             limpo in mesa.primeiro_envio and limpo in estado and SEGREDO not in mesa.primeiro_envio + estado,
             mesa.primeiro_envio + estado)
    for nome, colado, extra, fim in (
            ("certa", url, ssh, 0),
            ("errada", "https://beto:" + SEGREDO + ARROBA + "127.0.0.1:1/e/amb.git", None, 130)):
        beto = mesa.beto("beto-" + nome)
        with beto.sessao(extra=extra) as s:
            ate_o_endereco(s)
            digitar(s, colado + "\r")
            if fim:
                assert s.esperar_tela(60), driver.limpar(s.bruto)
                s.enviar("esc")
            codigo, saida = terminar(s)
        conferir("Beto, endereço com senha (%s): ela não aparece em tela nenhuma" % nome,
                 codigo == fim and SEGREDO not in saida and SEGREDO.encode() not in bytes(s.bruto)
                 and "Endereço" in saida, saida)
        if fim:
            conferir("endereço https: o aviso de antes da busca já fala da chave de acesso",
                     "é uma chave de acesso (token), não a do site" in corrido(saida), saida)


def sem_terminal_e_sem_git(tmp, mesa):
    beto = mesa.beto("beto-pipe")
    rc, saida = beto.instalar()
    conferir("sem terminal: a mensagem aponta o ambiente clonar <url>",
             rc == 2 and "ambiente clonar <url>" in saida.replace(os.path.join(mesa.kit, "ambiente.py"),
                                                                 "ambiente"), saida)
    shutil.rmtree(os.path.join(beto.projeto, ".git"))
    with beto.sessao() as s:
        assert s.esperar_tela()
        s.enviar("enter")
        assert s.esperar_tela()
        s.enviar(("ir", OPCAO), "enter")
        codigo, saida = terminar(s)
    conferir("pasta que não é projeto com git: diz o que fazer, sem pedir endereço",
             codigo == 1 and "não é a pasta principal de um projeto com git" in corrido(saida)
             and "Qual é o endereço" not in saida, saida)


def opcao_do_segundo_ambiente(tmp, mesa):
    """Na tela "Onde fica o ambiente": a opção à parte avisa de quem já criou, sem corte, na mesma altura."""
    frase = 'Se alguém da equipe já criou um, volte e escolha "%s".' % OPCAO
    for colunas in (60, 80, 100):
        beto = mesa.beto("beto-tela-%d" % colunas)
        with beto.sessao(colunas=colunas) as s:
            assert s.esperar_tela()
            s.enviar("enter")
            assert s.esperar_tela()
            s.enviar(("ir", "Personalizar"), "enter")
            while s.esperar_tela() and "Onde fica o ambiente" not in s.titulo():
                s.enviar("enter")
            alturas, aparte = [], ""
            for n in range(6):
                if n:
                    s.enviar("baixo")
                    assert s.esperar_tela()
                else:
                    s.enviar("cima", "cima", "cima", "cima", "cima")
                    assert s.esperar_tela()
                quadro = s.quadro_atual().split("◆")[-1].rstrip()
                alturas.append(len(quadro.splitlines()))
                if any(m and "Num repositório à parte" in t for m, t in driver.opcoes(quadro)):
                    aparte = quadro
            s.enviar("esc")
            terminar(s)
        conferir("%d colunas: a opção à parte avisa, sem corte" % colunas,
                 frase in corrido(aparte) and "…" not in aparte
                 and all(len(l) <= colunas for l in aparte.splitlines()), aparte)
        conferir("%d colunas: a tela tem a mesma altura em qualquer opção (%s)" % (colunas, alturas),
                 len(set(alturas)) == 1, aparte)


# --- mutações -------------------------------------------------------------------------------------------------

def mutante(tmp, nome, arquivo, de, para):
    """Uma cópia do kit com o trecho trocado; o trecho que não se acha é falha do próprio teste."""
    destino = os.path.join(tmp, "kit-" + nome)
    shutil.copytree(KIT, destino, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", ".claude", ".safety-net-*", "__pycache__", "plans",
                                                  "node_modules"))
    caminho = os.path.join(destino, arquivo)
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    assert texto.count(de) == 1, "mutação %s: trecho não achado em %s" % (nome, arquivo)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto.replace(de, para))
    env = {"PATH": os.environ["PATH"], "HOME": tmp, "GIT_CONFIG_GLOBAL": os.devnull}
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=kit", "-c", "user.email=kit@example.com", "commit", "-qm", "kit"]):
        subprocess.run(["git", "-C", destino, *args], env=env, check=True)
    return destino


def mutacoes(tmp):
    kit = mutante(tmp, "oferece-sempre", "instalar.py",
                  "a.pelo_atualizar or os.path.exists(respostas.kit_json_path(proj))", "a.pelo_atualizar")
    mesa = Mesa(tmp, "m-oferece", kit=kit, enviar=False)
    com_prumo = mesa.beto()
    com_prumo.escrever("spec/_fontes/kit.json", json.dumps({"runtimes": ["claude"]}) + "\n")
    with com_prumo.sessao() as s:
        assert s.esperar_tela()
        quadro = corrido(s.quadro_atual())
        s.enviar("esc")
        terminar(s)
    conferir("mutação: sem olhar o kit.json, a opção aparece em quem já tem o prumo", OPCAO in quadro, quadro)

    kit = mutante(tmp, "sem-faxina", "instalador/ambiente/clonar.py",
                  "            self.desfazer()\n            raise\n", "            raise\n")
    mesa = Mesa(tmp, "m-faxina", kit=kit)
    beto = mesa.beto()
    with beto.sessao(extra=ssh_falso(mesa, pergunta=False, trava_de_vez=True)) as s:
        ate_o_endereco(s)
        digitar(s, SERVIDOR_SSH + mesa.srv + "\r")
        assert ate(s, "Para desistir")
        time.sleep(1)
        digitar(s, "\x03")
        terminar(s)
    conferir("mutação: sem a faxina no Ctrl+C, o repositório pela metade fica", bool(beto.ambientes()))

    kit = mutante(tmp, "sem-mascara", "instalador/tela/equipe.py",
                  'return re.sub(r"://[^/\\s]*@", "://***@", texto)', "return texto")
    mesa = Mesa(tmp, "m-mascara", kit=kit)
    beto = mesa.beto()
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, "https://beto:" + SEGREDO + ARROBA + "127.0.0.1:1/a.git")
        apareceu = ate(s, SEGREDO)
        s.enviar("esc")
        terminar(s)
    conferir("mutação: sem esconder, a senha colada aparece no campo", apareceu)

    kit = mutante(tmp, "toda-vez", "instalador/ambiente/troca.py", "        if base is None:", "        if True:")
    mesa = Mesa(tmp, "m-toda-vez", kit=kit)
    mesa.ana.escrever("spec/estado.md", "outro\n")
    mesa.ana.amb("salvar")
    conferir("mutação: sem olhar se o servidor estava vazio, a mensagem repete",
             "Para a equipe" in mesa.ana.amb("enviar")[1])

    kit = mutante(tmp, "memoria-conta", "instalador/passos.py", ' - contagem["memoria"] > 0', " > 0")
    mesa = Mesa(tmp, "m-memoria", kit=kit)
    codigo, saida = entrar_com(mesa.beto(), mesa.srv)
    conferir("mutação: contando a memória, o ambiente pronto parece por terminar",
             "Pronto: o ambiente da equipe" not in saida and "combine com a equipe" in corrido(saida), saida)


    kit = mutante(tmp, "sem-renomear", "instalador/ambiente/clonar.py", "        self.guardar_o_antigo()\n", "")
    mesa = Mesa(tmp, "m-renomear", kit=kit)
    beto = mesa.beto()
    entrar_com(beto, mesa.srv)
    beto.rodar([sys.executable, os.path.join(kit, "remover.py"), "--projeto", beto.projeto, "--sem-perguntas"])
    with beto.sessao() as s:
        ate_o_endereco(s)
        digitar(s, mesa.srv + "\r")
        _, saida = ate_o_fim_com_enter(s)
    conferir("mutação: sem renomear o que sobrou, voltar depois de remover não funciona",
             "ficou guardado em" not in saida, saida)

    kit = mutante(tmp, "mexe-no-codigo", "instalador/ambiente/clonar.py",
                  "            self.conferir_git_do_codigo(destinos, grupos)\n", "")
    mesa = Mesa(tmp, "m-codigo", kit=kit)
    beto = mesa.beto()
    beto.escrever("CLAUDE.md", "o do time de código\n")
    beto.git("add", "CLAUDE.md")
    beto.git("commit", "-qm", "claude")
    _, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    conferir("mutação: sem olhar o git do código, o arquivo com commit sai do lugar",
             beto.ler("CLAUDE.md") != "o do time de código\n", saida)

    kit = mutante(tmp, "envia-sempre", "instalador/passos_ambiente.py",
                  "if not ha_aparte(destinos) or envio == EM_DIA:", "if not ha_aparte(destinos):")
    mesa = Mesa(tmp, "m-envio", kit=kit)
    conferir("mutação: sem olhar se há o que enviar, o passo aparece para quem está em dia",
             "nviar ao servidor" in mesa.ana.instalar("--sem-perguntas")[1])

    kit = mutante(tmp, "pronto-sem-o-meu", "instalador/tela/equipe.py",
                  "if da_equipe and runtimes and not set(runtimes) & set(da_equipe):", "if False:")
    mesa = Mesa(tmp, "m-pronto", kit=kit)
    with mesa.beto().sessao() as s:
        assert s.esperar_tela()
        s.enviar(("ir", "OpenCode"), "espaco", "cima", "espaco", "enter")
        assert s.esperar_tela()
        s.enviar(("ir", OPCAO), "enter")
        assert s.esperar_tela()
        digitar(s, mesa.srv + "\r")
        _, saida = terminar(s)
    conferir("mutação: sem olhar o assistente da pessoa, sai o Pronto que manda abrir o que ela não tem",
             "Pronto:" in saida and "Falta um passo" not in corrido(saida), saida)


def veio_com_o_codigo(tmp, mesa):
    """A spec/ veio no git do código e ninguém instalou aqui: a tela manda rodar o remover, e a equipe aparece."""
    origem = mesa.bare("com-spec.git")
    dono = mesa.beto("dono-do-codigo")
    dono.instalar("--runtimes", "claude", "--ambiente", "maquina", "--recomendado")
    dono.git("add", "-f", "spec/_fontes/kit.json")
    dono.git("commit", "--no-verify", "-qm", "kit no codigo")
    assert dono.rodar(["git", "push", "--no-verify", "-q", origem, "HEAD:main"])[0] == 0
    beto = mesa.beto("beto-clone-com-spec")
    assert beto.rodar(["git", "pull", "-q", "--no-rebase", origem, "main"])[0] == 0
    with beto.sessao() as s:
        assert s.esperar_tela()
        antes = corrido(driver.limpar(s.bruto))
        s.enviar("esc")
        terminar(s)
    conferir("spec que veio com o código: o resumo diz de onde veio e o que fazer com o endereço da equipe",
             "O prumo daqui veio com o código. Recebeu um endereço da equipe? Rode antes:" in antes
             and "remover.py" in antes, antes)
    rc, saida = beto.rodar([sys.executable, os.path.join(mesa.kit, "remover.py"), "--projeto", beto.projeto,
                            "--sem-perguntas"])
    with beto.sessao() as s:
        assert s.esperar_tela()
        s.enviar("enter")
        assert s.esperar_tela()
        entrada = corrido(s.quadro_atual())
        s.enviar("esc")
        terminar(s)
    conferir("depois do remover, a entrada da equipe aparece", rc == 0 and OPCAO in entrada, saida + entrada)
    with dono.sessao() as s:
        _, saida = ate_o_fim_com_enter(s)
    tela = corrido(saida)
    conferir("quem instalou nesta máquina não lê a linha",
             "prumo já instalado" in tela and "veio com o código" not in tela, tela)


def mutacoes_do_que_e_do_beto(tmp):
    kit = mutante(tmp, "estado-so-endereco", "instalador/ambiente/local.py",
                  '        troca.mensagem_da_equipe(gitdir, real, "Para chamar alguém da equipe:")\n', "        pass\n")
    mesa = Mesa(tmp, "m-estado", kit=kit)
    conferir("mutação: sem a mensagem no estado, quem não a viu no envio fica sem ela",
             "Para chamar alguém" not in mesa.ana.amb("estado")[1])

    kit = mutante(tmp, "so-os-diferentes", "instalador/ambiente/clonar.py",
                  "ocupados = {self.no_lugar(c) for c in diferem} | set(so_aqui)",
                  "ocupados = {self.no_lugar(c) for c in diferem}")
    mesa = Mesa(tmp, "m-so-aqui", kit=kit)
    beto = mesa.beto()
    beto.escrever("spec/meu-rascunho.md", "rascunho\n")
    codigo, saida = entrar_com(beto, mesa.srv)
    conferir("mutação: sem contar o que só há aqui, ele fica no projeto para ir à equipe sem pergunta",
             beto.ler("spec/meu-rascunho.md") is not None and not guardados(beto), saida)

    kit = mutante(tmp, "convite-cedo", "instalador/ambiente/troca.py", "    if por_terminar and por_terminar():",
                  "    if False:")
    mesa = Mesa(tmp, "m-cedo", kit=kit, pronta=False)
    conferir("mutação: sem olhar o assistente, a mensagem sai antes da hora",
             "Para a equipe usar" in mesa.primeiro_envio, mesa.primeiro_envio)

    kit = mutante(tmp, "sem-aviso-do-codigo", "instalador/ambiente/troca.py",
                  "    _avisar_do_codigo(gitdir, projeto)\n    url", "    url")
    mesa = Mesa(tmp, "m-aviso", kit=kit, enviar=False)
    mesa.ana.git("add", "-f", "CLAUDE.md")
    mesa.ana.git("commit", "-qm", "claude")
    mesa.enviar_primeiro()
    conferir("mutação: sem o aviso, a Ana chama a equipe com o arquivo ainda no git do código",
             "ainda estão no git do código" not in mesa.primeiro_envio, mesa.primeiro_envio)

    kit = mutante(tmp, "copia-pela-metade", "instalador/ambiente/guardados.py", "            shutil.move(de, para)\n",
                  '            open(para, "w").close()\n            raise OSError(28, "sem lugar")\n')
    mesa = Mesa(tmp, "m-metade", kit=kit)
    beto = mesa.beto()
    beto.escrever("CLAUDE.md", "o meu\n")
    codigo, saida = entrar_com(beto, mesa.srv, depois=[("enter",)])
    conferir("falha no meio da cópia: a incompleta sai e o original fica",
             codigo == 1 and not guardados(beto) and beto.ler("CLAUDE.md") == "o meu\n"
             and "consegui guardar CLAUDE.md" in corrido(saida), saida)


PLANO_DA_EQUIPE = "docs/plans/251226-teste.md"
REMOVIDOS = ("CLAUDE.md", PLANO_DA_EQUIPE, "spec/_fontes/kit.json", "spec/produto.md")


def fotografia(*raizes):
    """O conteúdo de todo arquivo sob estas pastas, para provar que nada mudou."""
    saida = {}
    for raiz in raizes:
        for base, _, arquivos in os.walk(raiz):
            for arq in arquivos:
                caminho = os.path.join(base, arq)
                with open(caminho, "rb") as f:
                    saida[caminho] = f.read()
    return saida


def no_servidor(mesa, rel):
    return subprocess.run(["git", "--git-dir", mesa.srv, "show", "main:" + rel],
                          env={"PATH": os.environ["PATH"], "HOME": mesa.raiz, "GIT_CONFIG_GLOBAL": os.devnull},
                          capture_output=True).stdout


def roteiro_da_pasta_esvaziada(mesa):
    """A pasta de quem tem o ambiente da equipe, esvaziada do que é do ambiente; depois o instalar, o salvar e o
    enviar. Devolve as provas por nome, sem conferir: quem chama decide o que conta."""
    sys.path.insert(0, KIT)
    from instalador.ambiente.contrato import ContratoAmbiente as C
    ana = mesa.ana
    ana.escrever(PLANO_DA_EQUIPE, "# Plano da equipe\n")
    ana.amb("salvar")
    ana.amb("enviar")
    beto = mesa.beto("beto-esvaziada")
    rc_clonar, _ = beto.amb("clonar", mesa.srv)
    for rel in REMOVIDOS:
        os.remove(os.path.join(beto.projeto, rel))
    gitdir = os.path.join(beto.casa, ".prumo", "ambientes", C.nome_do_sobreposto(beto.projeto))
    antes = fotografia(beto.projeto, gitdir)
    rc_s, saida_s = beto.instalar("--runtimes", "claude", "--ambiente", "aparte", "--recomendado", "--simular")
    depois_s = fotografia(beto.projeto, gitdir)
    simular = rc_s == 0 and "do ambiente não est" in saida_s and "receber`" in saida_s and depois_s == antes
    rc, saida = beto.instalar("--runtimes", "claude", "--ambiente", "aparte", "--recomendado")
    pos = saida.find("do ambiente não estav")
    # a devolução vem antes do cabeçalho do instalar e da primeira linha de arquivo (o ✓ do kit.json)
    antes_do_resto = [i for i in (saida.find("  projeto   "), saida.find("  ✓ ")) if i >= 0]
    ordem = (rc == 0 and pos >= 0 and len(antes_do_resto) == 2 and pos < min(antes_do_resto)
             and "?" not in saida[:pos] and "[S/n]" not in saida[:pos])
    beto.amb("salvar")
    rc_e, _ = beto.amb("enviar")
    kit_json = "spec/_fontes/kit.json"
    servidor = (rc_clonar == 0 and rc_e == 0
                and all(no_servidor(mesa, rel) == open(os.path.join(ana.projeto, rel), "rb").read()
                        for rel in ("CLAUDE.md", PLANO_DA_EQUIPE))
                and all(json.loads(no_servidor(mesa, kit_json)).get(k) == json.loads(ana.ler(kit_json)).get(k)
                        for k in ("git", "opcionais")))
    outra = os.path.join(mesa.raiz, "worktree-do-beto")
    beto.git("worktree", "add", "-q", outra, "-b", "wt-beto")
    antes_wt = fotografia(outra, gitdir)
    rc_w, saida_w = beto.rodar([sys.executable, os.path.join(mesa.kit, "instalar.py"), "--projeto", outra,
                                "--sem-perguntas"], cwd=mesa.raiz)
    worktree = rc_w == 1 and "obedece a uma pasta só" in saida_w and fotografia(outra, gitdir) == antes_wt
    return {"servidor": servidor, "ordem": ordem, "simular": simular, "worktree": worktree,
            "saida": saida, "saida_simular": saida_s, "saida_worktree": saida_w}


def instalar_na_pasta_esvaziada(tmp):
    prova = roteiro_da_pasta_esvaziada(Mesa(tmp, "esvaziada"))
    conferir("instalar na pasta esvaziada mantém o ambiente da equipe no servidor", prova["servidor"])
    conferir("instalar na pasta esvaziada devolve antes de tudo o que o instalar imprime", prova["ordem"], prova["saida"])
    conferir("instalar --simular não escreve nada e manda rodar o receber", prova["simular"], prova["saida_simular"])
    conferir("instalar na worktree do ambiente sai 1 sem escrever nada", prova["worktree"], prova["saida_worktree"])


def mutacao_sem_devolver(tmp):
    kit = mutante(tmp, "sem-devolver", "instalar.py", "devolver_do_ambiente(proj, not a.simular)", "pass")
    prova = roteiro_da_pasta_esvaziada(Mesa(tmp, "m-sem-devolver", kit=kit))
    conferir("mutação: sem devolver antes da escrita, o servidor perde a equipe (a prova reprova)", not prova["servidor"])


def main():
    provas_do_endereco()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        mesa = caminho_inteiro(tmp)
        por_terminar_e_assistente_a_mais(tmp)
        endereco_errado_e_depois_o_certo(tmp, mesa)
        arquivo_diferente(tmp, mesa)
        so_aqui_e_guardar_que_nao_da(tmp, mesa)
        no_codigo(tmp)
        veio_com_o_codigo(tmp, mesa)
        removeu_e_voltou(tmp, mesa)
        instalou_sozinho_e_entrou(tmp, mesa)
        so_opencode(tmp, mesa)
        o_envio_no_fim(tmp, mesa)
        aviso_do_servidor_estreito(tmp, mesa)
        terminal_simples(tmp, mesa)
        volta_e_quem_ja_tem(tmp, mesa)
        sem_terminal_e_sem_git(tmp, mesa)
        opcao_do_segundo_ambiente(tmp, mesa)
        senha_no_terminal(tmp, mesa)
        trava_sem_resposta(tmp)
        credencial_nunca_aparece(tmp)
        mutacoes(tmp)
        mutacoes_do_que_e_do_beto(tmp)
        instalar_na_pasta_esvaziada(tmp)
        mutacao_sem_devolver(tmp)
    print("equipe: %d falha(s)   (%d ok)" % (len(FALHAS), TOTAL[0] - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
