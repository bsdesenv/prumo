#!/usr/bin/env python3
"""Prova o painel em cada linha da tabela "Os cenários", de ponta a ponta, pelo pacote do `npm pack`: o roteiro numa
máquina da banca e o `prumo painel`. Confere o que a pessoa lê: o terminal e as páginas do README, com os desenhos.
Uso: python3 tests/painel-cenarios.test.py [caso ...]
"""
import html
import importlib.util
import os
import re
import select
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from functools import partial

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(RAIZ, "tests", "painel")]
sys.dont_write_bytecode = True
import banca  # noqa: E402


def _de(nome):
    """Outro teste do painel, como módulo: o que ele já sabe fazer não se escreve de novo."""
    spec = importlib.util.spec_from_file_location(nome, os.path.join(RAIZ, "tests", nome + ".test.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


COMANDO, INSTALACAO = _de("painel-comando"), _de("painel-instalacao")

FALHAS, TOTAL, PACOTE = [], 0, ""
P, EQUIPE, SEGUNDO, ANTIGO, SOLTO = banca.PLANO, banca.EQUIPE, "281225-frete", "100126-frete", "051225-notas"
NOMES = ("Ana", "Beto", "Caio", "Duda", "Enzo", "Flora", "Gil")
# O que uma tela diria se tratasse uma pessoa só como equipe.
CONTA_FRENTES = re.compile(r"(?i)\bfrentes?\s+\d|\b\d+\s+frentes?\b|\bfundação\b")
HA = r"há \d+ (min|h)"
# Folga para a máquina carregada: o teto de um redesenho é 20 s, e pode haver outro na fila.
PRAZO = 90


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (str(detalhe)[-900:],) if detalhe != "" else ""))


def corrido(texto):
    """O texto numa linha só: a tela quebra as frases na largura dela."""
    return " ".join(texto.split())


class Maquina(banca.Maquina):
    """A da banca, com o pacote montado. Na saída, nenhum processo do painel pode ter ficado."""

    def __init__(self):
        super().__init__(kit=PACOTE)

    def parada(self):
        """Espera não haver redesenho desta máquina em curso; False quando passa do prazo."""
        return INSTALACAO.esperar(lambda: INSTALACAO.quieto(self), PRAZO)

    def __exit__(self, *erro):
        try:
            conferir("não fica processo do painel solto", self.parada(), self.raiz)
        finally:
            super().__exit__(*erro)


def prumo(p, *args):
    return p.rodar("node", os.path.join(PACOTE, "bin", "prumo.mjs"), *args)


def pasta_do_painel(p):
    return os.path.join(COMANDO.pastas_git(p)[0], "prumo", "painel")


def painel(p, *args):
    """`prumo painel` pelo bin do pacote, depois de o redesenho anterior acabar. Devolve a tela."""
    p.maquina.parada()
    codigo, tela = prumo(p, "painel", *args)
    assert codigo == 0 and "Traceback" not in tela, (args, codigo, tela[-900:])
    if "O painel foi gravado" in tela:
        quebradas = COMANDO.quebradas(pasta_do_painel(p))
        assert not quebradas, ("link ou imagem sem destino", quebradas[:5])
    return tela


def terminal_de_verdade(p, passos, *args):
    """O comando do prumo num terminal, respondendo a cada (pergunta, teclas) quando ela aparece."""
    mestre, ponta = os.openpty()
    filho = subprocess.Popen(["node", os.path.join(PACOTE, "bin", "prumo.mjs"), *args], cwd=p.pasta,
                             env=dict(p.maquina.env, TERM="xterm-256color"), stdin=ponta, stdout=ponta, stderr=ponta,
                             start_new_session=True)
    os.close(ponta)
    lido, tela, visto, faltam, fim = b"", "", 0, list(passos), time.time() + 2 * PRAZO
    while time.time() < fim:
        if not select.select([mestre], [], [], 0.2)[0]:
            continue
        try:
            pedaco = os.read(mestre, 65536)
        except OSError:  # no Linux, o fim do outro lado chega como erro de leitura
            break
        if not pedaco:
            break
        lido += pedaco
        tela = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", lido.decode("utf-8", "replace"))
        while faltam and faltam[0][0] in tela[visto:]:
            pergunta, teclas = faltam.pop(0)
            visto = tela.index(pergunta, visto) + len(pergunta)
            os.write(mestre, teclas.encode())
    if faltam:  # a pergunta não veio, e o comando ficaria esperando a resposta
        filho.kill()
    filho.wait(PRAZO)
    os.close(mestre)
    assert not faltam and filho.returncode == 0, (args, filho.returncode, faltam, tela[-900:])


def desenhado(caminho):
    """O que está escrito num desenho."""
    return " ".join(html.unescape(x) for x in re.findall(r"<text [^>]*>([^<]*)</text>", COMANDO.ler(caminho)))


def legivel(md, pasta):
    """Um trecho de página como a pessoa o vê: o texto e, no lugar de cada imagem, o que está desenhado nela."""
    md = re.sub(r'<img src="([^"]+\.svg)"[^>]*>', lambda a: " %s " % desenhado(os.path.join(pasta, a.group(1))), md)
    return corrido(html.unescape(re.sub(r"<[^>]+>", " ", md)).replace("\u2060", ""))


def arquivo_da_pagina(p, nome):
    return os.path.join(pasta_do_painel(p), *(["README.md"] if nome == "README" else ["telas", nome + ".md"]))


def pagina(p, nome="README"):
    caminho = arquivo_da_pagina(p, nome)
    return legivel(INSTALACAO.ler(caminho), os.path.dirname(caminho))  # a que não foi gravada reprova na conferência


def secao(p, nome, titulo):
    """O Markdown de uma seção `## titulo` de uma página."""
    partes = re.split(r"(?m)^## ", COMANDO.ler(arquivo_da_pagina(p, nome)))
    return next((x for x in partes if x.split("\n")[0] == titulo), "")


def imagens_de(p, nome, src, md=None):
    """(desenhado, texto alternativo) de cada imagem cujo nome casa com `src`, na página ou no trecho `md` dela."""
    caminho = arquivo_da_pagina(p, nome)
    achados = re.findall(r'<img src="((?:\.\./)?img/%s[^"]*)"[^>]*alt="([^"]*)"' % src,
                         COMANDO.ler(caminho) if md is None else md)
    return [(desenhado(os.path.join(os.path.dirname(caminho), x)), html.unescape(alt)) for x, alt in achados]


def linha_da_tarefa(p, plano, tarefa):
    """A linha de uma tarefa na tabela da tela do plano."""
    caminho = arquivo_da_pagina(p, "plano-" + plano)
    linhas = [x for x in COMANDO.ler(caminho).split("\n") if x.startswith("| <code>%s</code>" % tarefa)]
    return legivel(linhas[0], os.path.dirname(caminho)) if linhas else ""


def na_tela(tela, tarefa):
    """O que a tela do terminal diz de uma tarefa: a linha dela e as que a continuam."""
    achado = re.search(r"(?m)^  \S %s\s.*(\n    .*)*" % tarefa, tela)
    return corrido(achado.group()) if achado else ""


def faixas_na_tela(tela, titulo):
    """Os nomes das faixas de um plano na tela Frentes do terminal."""
    bloco = re.search(r"(?m)^%s \(.*\n((?:(?: .*)?\n)*)" % re.escape(titulo), tela)
    return [x.strip() for x in re.findall(r"(?m)^  \S.*$", bloco.group(1))] if bloco else []


def entregar(p, tarefa, assistente="claude"):
    """A tarefa entregue a um agente. A anotação é de um processo que o gancho solta, e se espera por ela."""
    saidas = p.entregar(tarefa, assistente)
    assert saidas and not any(codigo for codigo, _ in saidas), saidas
    fatos = os.path.join(COMANDO.pastas_git(p)[1], "prumo", "fatos")
    anotada = re.compile(r'"tipo":"comeca"[^\n]*"tarefa":"%s"' % tarefa)
    assert INSTALACAO.esperar(lambda: anotada.search(INSTALACAO.ler(fatos)), PRAZO), "a entrega não foi anotada"


def roteiro(p, plano, tarefa, frente=None):
    """Uma tarefa inteira: entregue, commitada, marcada e, havendo servidor, enviada. Devolve o sha curto."""
    entregar(p, tarefa)
    return p.trabalhar(plano, tarefa, enviar=bool(p.servidor), frente=frente)[:7]


def um_dev():
    nome, sem = "um dev só: a pessoa aparece pelo nome", "um dev só: nenhuma saída fala em frente 1"
    with Maquina() as m:
        p = banca.montar(m, "junto")
        painel(p)
        entregar(p, "T-002")
        agora = painel(p)
        conferir(nome, "Ana está na T-002, “Parte 2”." in corrido(agora), agora)
        conferir(nome, "Ana está na T-002" in pagina(p) and "## Ana agora" in pagina(p), pagina(p))
        sha = p.trabalhar(P, "T-002", enviar=True)[:7]
        telas = {t: painel(p, t, "--sem-rede") for t in COMANDO.terminal.TELAS}
        plano = telas["plano"]
        conferir(nome, "Ana conduz o plano aberto." in telas["frentes"] and "Quem conduz • Ana" in corrido(plano)
                 and "concluída · Ana · " in na_tela(plano, "T-002") and sha in plano, (telas["frentes"], plano))
        linha = linha_da_tarefa(p, P, "T-002")
        conferir(nome, "Ana conduz o plano aberto." in pagina(p, "frentes") and "Ana" in pagina(p, "planos")
                 and "Ana" in linha and sha in linha, (pagina(p, "frentes"), linha))
        paginas = COMANDO.paginas(pasta_do_painel(p))
        # o texto alternativo fica no Markdown cru, e o desenhado só no legível
        tudo = [*telas.values(), *[COMANDO.ler(x) + legivel(COMANDO.ler(x), os.path.dirname(x)) for x in paginas]]
        achadas = [a.group() for t in tudo for a in CONTA_FRENTES.finditer(t)]
        conferir(sem, len(paginas) > 7 and not achadas, achadas[:5])


def varias_frentes():
    nome = "2, 3 e 7 frentes: uma faixa para cada, no desenho e no terminal"
    planos = {2: ("281220-dois", 1), 3: ("281221-tres", 11), 7: ("281222-sete", 21)}
    with Maquina() as m:
        p = m.projeto("loja")
        for devs, (ident, primeira) in planos.items():
            p.plano(ident, titulo="Plano de %d" % devs, devs=devs, tarefas=devs + 1, nomes=NOMES[:devs],
                    primeira=primeira, de_antes=devs != 2)
        painel(p)
        roteiro(p, "281222-sete", "T-021", frente=0)
        frentes = painel(p, "frentes")
        for devs, (ident, _) in planos.items():
            faixas = [("Fundação", "")] + [(n, "frente %d" % i) for i, n in enumerate(NOMES[:devs], 1)]
            no_terminal = faixas_na_tela(frentes, "Plano de %d" % devs)
            conferir(nome, sorted(no_terminal) == sorted(" · ".join(filter(None, f)) for f in faixas),
                     (devs, no_terminal))
            cartoes = imagens_de(p, "frentes", "cartao", secao(p, "frentes", "Plano de %d" % devs))
            sem_cartao = [(n, rotulo) for n, rotulo in faixas
                          if sum(alt.startswith(", ".join(filter(None, (n, rotulo))) + ":") and n in traco
                                 and rotulo in traco for traco, alt in cartoes) != 1]
            conferir(nome, len(cartoes) == len(faixas) and not sem_cartao, (devs, sem_cartao, cartoes))
            grafo = [traco for traco, _ in imagens_de(p, "plano-" + ident, "(?!menu-)")]
            conferir(nome, len(grafo) == 2 and all(n in g for g in grafo for n, _ in faixas[1:]), (devs, grafo))
        inicio = pagina(p)
        conferir(nome, "7 frentes" in inicio and all("%s frente %d" % (n, i) in inicio for i, n in enumerate(NOMES, 1)),
                 inicio)
        # a fundação não é uma pessoa
        quem = "Ana, Beto, Caio, Duda, Enzo, Flora e Gil conduzem os planos abertos."
        conferir(nome, quem in corrido(frentes) and "Fundação, " not in corrido(frentes) + pagina(p, "frentes")
                 and quem in pagina(p, "frentes"), pagina(p, "frentes"))


def equipe(cenario):
    longe = "equipe: o que o outro faz agora não se vê daqui, e a tela diz"
    pergunta = "equipe: a pergunta do Beto espera pela Ana, com o projeto e à parte"
    nao_se_ve = "O que está em andamento no computador de Beto não se vê daqui; o último envio é de "
    espera = "Beto espera a resposta de Ana: “%s”" % banca.PERGUNTA
    with Maquina() as m:
        p = banca.montar(m, cenario)
        # antes de trazer qualquer coisa: o que o Beto enviou chega só pela busca do painel
        for passo in ("antes", "depois"):
            if passo == "depois":
                if cenario == "equipe-aparte":
                    codigo, saida = p.ambiente("receber")
                    assert codigo == 0, saida[-600:]
                p.git("pull", "-q", "--rebase")
                roteiro(p, EQUIPE, "T-002", frente=1)
            agora, recados = painel(p), painel(p, "mensagens")
            inicio, mensagens = pagina(p), pagina(p, "mensagens")
            conferir(longe, nao_se_ve in corrido(agora) and nao_se_ve in inicio and nao_se_ve in pagina(p, "frentes")
                     and "Beto está na" not in agora + inicio, (cenario, passo, agora, inicio))
            conferir(pergunta, espera in corrido(agora) and "de Beto para Ana" in corrido(recados)
                     and "sem resposta" in recados and banca.PERGUNTA in corrido(recados),
                     (cenario, passo, agora, recados))
            conferir(pergunta, espera in inicio and "diga ao assistente" in inicio and "Beto para Ana" in mensagens
                     and "sem resposta" in mensagens and banca.PERGUNTA in mensagens,
                     (cenario, passo, inicio, mensagens))
            # o cartão do recado traz o número inteiro, que é o que se diz ao assistente, e a hora
            numero = re.search(r"C-\d{6}-\d{4}-[a-z0-9.-]+\d", recados).group()
            cartoes = imagens_de(p, "README", "mensagem")
            conferir(pergunta, len(cartoes) == 1 and numero in cartoes[0][0] and numero + "…" not in cartoes[0][0]
                     and all(re.search(r"\d{1,2} \w{3}, \d\d:\d\d", x) for x in cartoes[0]), (numero, cartoes))


def de_um_para_dois():
    cada = "de um dev para dois: cada plano aparece do seu jeito"
    guarda = "de um dev para dois: o que já foi feito guarda hora, autor e commit"
    with Maquina() as m:
        # a primeira tarefa é de semanas atrás: a troca de lugar não pode dar a ela a hora de hoje
        datas = ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")
        m.env.update(dict.fromkeys(datas, "2026-12-01T10:00:00+00:00"))
        p = banca.montar(m, "maquina")  # sozinha, e só neste computador
        for data in datas:
            del m.env[data]
        p.plano(SEGUNDO, titulo="Cálculo do frete", tarefas=2, primeira=11)
        painel(p)
        sha = roteiro(p, P, "T-002")
        painel(p)

        def feito():
            return [linha_da_tarefa(p, P, t) for t in ("T-001", "T-002")]
        antes = feito()
        conferir(guarda, all(" Ana " in x and "pronta " in x and "commits: " in x for x in antes) and sha in antes[1],
                 antes)

        terminal_de_verdade(p, [("Onde fica o ambiente de IA?", "\x1b[A\x1b[A\r"), ("[s/N]", "s\r"),
                                ("Como você quer instalar?", "\r"), ("Aplicar as escolhas?", "\r")],
                            "atualizar", "--escolhas")
        p.lugar = "junto"
        p.git("add", "-A")
        mudanca = "chore: o ambiente passa a ir com o projeto"
        codigo, saida = p.rodar("git", "commit", "-q", "-m", mudanca, mais={"SPEC_OK": "bancada, sem spec"})
        conferir("de um dev para dois: dois planos em execução na pasta não entram, e a tela diz a saída",
                 codigo != 0 and "um plano ativo por vez" in saida
                 and "Conserte o plano, ou volte o status dele para proposto, e repita." in saida, (codigo, saida))
        # a faixa de cada plano pede os dois em execução: o estado de quem juntou antes do portão se monta por fora
        p.guardar(mudanca, de_antes=True)
        p.enviar()
        painel(p)
        conferir(guarda, "planos no projeto" in pagina(p) and feito() == antes, (antes, feito()))

        p.escrever("docs/plans/%s.md" % P, banca.texto_do_plano("Catálogo de fotos", devs=2, tarefas=4, prontas=2,
                                                                nomes=NOMES[:2]))
        p.guardar("docs(plans): o Beto entra no catálogo")
        p.enviar()
        entregar(p, "T-004")
        frentes, plano, tempo = painel(p, "frentes"), painel(p, "plano", "--plano", P), painel(p, "tempo")
        duas, uma = faixas_na_tela(frentes, "Catálogo de fotos"), faixas_na_tela(frentes, "Cálculo do frete")
        conferir(cada, sorted(duas) == ["Ana · frente 1", "Beto · frente 2", "Fundação"] and uma == ["Ana"],
                 (duas, uma, frentes))
        agora = painel(p)
        conferir(cada, "Ana está na T-004" in corrido(agora), agora)
        duas, uma = ([alt.split(":")[0] for _, alt in imagens_de(p, "frentes", "cartao", secao(p, "frentes", t))]
                     for t in ("Catálogo de fotos", "Cálculo do frete"))
        conferir(cada, sorted(duas) == ["Ana, frente 1", "Beto, frente 2", "Fundação"] and uma == ["Ana"], (duas, uma))
        conferir(guarda, feito() == antes, (antes, feito()))
        conferir(guarda, "concluída · Ana · " in na_tela(plano, "T-002") and sha in na_tela(plano, "T-002")
                 and "T-002 começou" in corrido(tempo), (plano, tempo))


def com_o_projeto():
    hora = "com o projeto: hora, autor e commit, os do outro dev também"
    quieto = "com o projeto: a busca não mexe na pasta, no índice nem no branch"
    with Maquina() as m:
        p = banca.montar(m, "equipe")
        p.git("pull", "-q", "--rebase")
        painel(p)
        minha = roteiro(p, EQUIPE, "T-002", frente=1)
        beto = banca.Projeto(m.outra("Beto"), os.path.join(m.raiz, "copia-beto"), "junto", p.servidor)
        beto.git("pull", "-q", "--rebase")
        dele = beto.trabalhar(EQUIPE, "T-005", enviar=True, frente=2)[:7]
        p.escrever("app.py", "x = 2\n")
        p.escrever("novo.py", "y = 1\n")
        p.git("add", "novo.py")

        def da_pessoa():
            return (p.git("status", "--porcelain", "-uall"), p.git("ls-files", "-s"), p.git("rev-parse", "HEAD"),
                    p.git("symbolic-ref", "HEAD"), p.ler("app.py"), p.ler("docs/plans/%s.md" % EQUIPE))
        antes = da_pessoa()
        tela = painel(p, "plano", "--plano", EQUIPE)
        conferir(quieto, p.git("rev-parse", "refs/remotes/origin/main") == beto.git("rev-parse", "HEAD"), tela)
        conferir(quieto, da_pessoa() == antes, (antes[0], da_pessoa()[0]))
        for tarefa, quem, sha in (("T-002", "Ana", minha), ("T-005", "Beto", dele)):
            dito, linha = na_tela(tela, tarefa), linha_da_tarefa(p, EQUIPE, tarefa)
            conferir(hora, re.search(r"concluída · %s · %s · %s" % (quem, HA, sha), dito), dito)
            conferir(hora, " %s pronta " % quem in linha and sha in linha, linha)
        conferir(hora, re.search(r"concluída · Beto · " + HA, na_tela(tela, "T-003"))
                 and " Beto pronta " in linha_da_tarefa(p, EQUIPE, "T-003"), tela)


def so_na_maquina():
    comeco = "só na máquina: começo, fim, autor e commit"
    registro = "só na máquina: sem commit, a hora leva a marca do registro"
    marca = "(anotado nesta máquina)"
    with Maquina() as m:
        p = banca.montar(m, "maquina")
        painel(p)
        entregar(p, "T-002")
        agora = painel(p)
        conferir(comeco, "Ana está na T-002" in corrido(agora) and "Ana está na T-002" in pagina(p), agora)
        sha = p.trabalhar(P, "T-002", enviar=True)[:7]
        plano, tempo = painel(p, "plano", "--plano", P), painel(p, "tempo")
        conferir(comeco, re.search(r"concluída · Ana · %s · %s" % (HA, sha), na_tela(plano, "T-002"))
                 and "Ana · T-002 começou: “Parte 2” " + marca in corrido(tempo)
                 and "Ana · T-002 concluída: “Parte 2”" in corrido(tempo), (plano, tempo))
        linha, historia = linha_da_tarefa(p, P, "T-002"), pagina(p, "linha-do-tempo")
        conferir(comeco, " Ana pronta " in linha and sha in linha and "T-002 começou" in historia
                 and "T-002 concluída" in historia, (linha, historia))

        entregar(p, "T-003")
        painel(p)
        p.marcar(P, "T-003")
        p.fim_da_resposta()
        # sem o comando: o fim da resposta é que redesenha
        redesenhou = INSTALACAO.esperar(lambda: "concluída" in linha_da_tarefa(p, P, "T-003"), PRAZO)
        conferir(registro, redesenhou and marca in linha_da_tarefa(p, P, "T-003"), linha_da_tarefa(p, P, "T-003"))
        plano = painel(p, "plano", "--plano", P)
        sem_commit = r"concluída · não se sabe quem concluiu · %s \(anotado nesta máquina\) · sem commit ligado" % HA
        conferir(registro, re.search(sem_commit, na_tela(plano, "T-003")), na_tela(plano, "T-003"))
        conferir(registro, marca not in na_tela(plano, "T-002") and marca not in na_tela(plano, "T-001"), plano)


def a_parte():
    chega = "à parte: a tarefa da outra máquina aparece"
    liga = "à parte: o commit do código aparece ligado à tarefa"
    with Maquina() as m:
        p = banca.montar(m, "aparte")
        painel(p)
        roteiro(p, P, "T-003")
        beto = m.outra("Beto").clonar(p)
        sha = beto.trabalhar(P, "T-002", enviar=True)[:7]
        tela = painel(p, "plano", "--plano", P)
        dito, linha = na_tela(tela, "T-002"), linha_da_tarefa(p, P, "T-002")
        conferir(chega, "### T-002 — Parte 2 [pendente]" in p.ler("docs/plans/%s.md" % P)
                 and re.search(r"concluída · Beto · " + HA, dito), tela)
        conferir(chega, " Beto pronta " in linha and "T-002 concluída" in pagina(p), linha)
        conferir(liga, re.search(r"concluída · Beto · %s · %s" % (HA, sha), dito) and "commits: " + sha in linha,
                 (sha, dito, linha))


def em_cada_lugar(cenario):
    nome = "uma parte em cada lugar: cada tela segue o lugar do que mostra"
    so_aqui = "só neste computador"
    planos = "no projeto" if cenario == "misto" else so_aqui
    onde = {"Spec": "no projeto", "Planos": planos, "Configuração do assistente": so_aqui, "Instruções": so_aqui}
    with Maquina() as m:
        p = banca.montar(m, cenario)
        p.escrever("spec/produto.md", "# Produto\n\nA loja vende fotos.\n")
        p.git("add", "spec/produto.md")
        codigo, saida = p.rodar("git", "commit", "-q", "-m", "docs(spec): o produto", mais={"SPEC_OK": "bancada"})
        assert codigo == 0, saida[-600:]
        painel(p)
        roteiro(p, P, "T-002")
        p.marcar(P, "T-003")  # pronta sem commit de código: só a história dos planos pode dizer quem e quando
        p.guardar("docs(plans): mais uma pronta")  # sem citar a tarefa, que ligaria o commit a ela
        ambiente, produto, plano = painel(p, "ambiente"), painel(p, "produto"), painel(p, "plano", "--plano", P)
        conferir(nome, all("%s: %s" % x in ambiente for x in onde.items()), (cenario, ambiente))
        na_pagina = pagina(p, "ambiente")
        conferir(nome, all("| %s | %s |" % x in na_pagina for x in onde.items()), (cenario, na_pagina))
        conferir(nome, "planos %s" % planos in corrido(plano) and "planos %s" % planos in pagina(p, "planos"),
                 (cenario, plano))
        conferir(nome, re.search(r"spec/produto\.md · atualizado %s por Ana" % HA, corrido(produto))
                 and "A loja vende fotos." in pagina(p, "produto") and " por Ana" in pagina(p, "produto"),
                 (cenario, produto))
        sem_commit = (r"concluída · Ana · %s · sem commit ligado" if cenario == "misto" else
                      r"concluída · não se sabe quem concluiu · %s \(anotado nesta máquina\) · sem commit ligado") % HA
        dito, linha = na_tela(plano, "T-003"), linha_da_tarefa(p, P, "T-003")
        conferir(nome, re.search(sem_commit, dito) and ("(anotado nesta máquina)" in linha) is (cenario != "misto"),
                 (cenario, dito, linha))


def outra_pasta():
    nome = "outra pasta de trabalho: lê os planos da principal e diz isso"
    aviso = "Os planos foram lidos da pasta principal do projeto."
    with Maquina() as m:
        outra = banca.montar(m, "outra-pasta")
        principal = banca.Projeto(m, outra.pasta[:-len("-outra")], "maquina", outra.servidor)
        painel(principal)
        entregar(principal, "T-002")  # o assistente vive na pasta principal, que é onde estão os ganchos dele
        agora, inicio = painel(outra), pagina(outra)
        conferir(nome, not os.path.exists(os.path.join(outra.pasta, "docs", "plans"))
                 and all(aviso in x and "Ana está na T-002" in x for x in (corrido(agora), inicio)), (agora, inicio))
        # o código é da outra pasta; a marca vai no plano, que só há na principal
        outra.escrever("src/T-002.py", "x = 2\n")
        outra.git("add", "src")
        outra.git("commit", "-q", "-m", "feat(loja): T-002, faz a parte dela")
        sha = outra.git("rev-parse", "HEAD")[:7]
        principal.marcar(P, "T-002")
        tela = painel(outra, "plano", "--plano", P)
        conferir(nome, re.search(r"concluída · Ana · %s · %s" % (HA, sha), na_tela(tela, "T-002"))
                 and aviso in corrido(tela), tela)
        linha = linha_da_tarefa(outra, P, "T-002")
        conferir(nome, sha in linha and aviso in pagina(outra, "plano-" + P), linha)


def sem_servidor_ou_rede():
    nome = "sem servidor ou sem rede: mostra o que há na máquina, com a hora da última busca"
    hora = r"Última busca no servidor: \d{1,2} \w{3}, \d\d:\d\d\."
    so_aqui = "Sem servidor: só aparece o que há neste computador."
    nao_buscou = "Não deu para buscar no servidor. O painel mostra o que já estava neste computador."
    for cenario in ("sem-servidor", "junto"):
        with Maquina() as m:
            p = banca.montar(m, cenario)
            painel(p)
            sha = roteiro(p, P, "T-002")
            if cenario == "junto":
                p.git("remote", "set-url", "origin", os.path.join(m.raiz, "fora-do-ar.git"))
            tela = painel(p, "plano", "--plano", P)
            inicio = pagina(p)
            conferir(nome, "concluída · Ana · " in na_tela(tela, "T-002") and sha in tela
                     and sha in linha_da_tarefa(p, P, "T-002"), tela)
            if cenario == "junto":
                conferir(nome, nao_buscou in corrido(tela) and re.search(hora, corrido(tela))
                         and re.search(hora, inicio), (tela, inicio))
            else:
                conferir(nome, so_aqui in corrido(tela) and so_aqui in inicio and "git remote add origin" in tela,
                         (tela, inicio))


def falta():
    """Uma pasta sem nada, e a pessoa faz o primeiro passo que a tela manda, até haver plano."""
    nome = "sem git, sem o prumo ou sem plano: diz o que falta, e o primeiro passo resolve"
    with Maquina() as m:
        p = banca.montar(m, "sem-git")
        tela = painel(p)
        conferir(nome, "não usa git" in corrido(tela) and "O primeiro passo: git init\n" in tela
                 and "não foi gravado" in tela, tela)
        p.git("init", "-q")
        tela = painel(p)
        conferir(nome, "o prumo não está instalado" in corrido(tela) and "não foi gravado" in tela
                 and "O primeiro passo: npx @bsdesenv/prumo instalar\n" in tela, tela)
        codigo, saida = prumo(p, *"instalar --runtimes claude --ambiente junto --trava sim --sem-perguntas".split())
        assert codigo == 0, saida[-900:]
        tela = painel(p)
        sem_plano = "Ainda não há plano neste projeto."
        conferir(nome, sem_plano in corrido(tela) and sem_plano in pagina(p)
                 and "Para começar um plano, conte ao assistente o que você quer construir." in corrido(tela), tela)
        p.plano(P, titulo="Catálogo de fotos", tarefas=2)
        tela = painel(p, "planos")
        conferir(nome, "Catálogo de fotos" in tela and "Para começar um plano" not in tela
                 and "Catálogo de fotos" in pagina(p, "planos"), tela)


def plano_antigo():
    nome = "plano antigo: aparece como texto, com o link, e não some"
    textos = {ANTIGO: ("Frete por região", "O frete se calcula hoje numa planilha, à mão."),
              SOLTO: (SOLTO, "Anotações soltas sobre o estoque, sem título nem seção.")}
    with Maquina() as m:
        p = banca.montar(m, "junto")
        p.escrever("docs/plans/%s.md" % ANTIGO, "# %s\n\n## Como era\n\n%s\n" % textos[ANTIGO])
        p.escrever("docs/plans/%s.md" % SOLTO, textos[SOLTO][1] + "\n")
        p.guardar("docs(plans): os planos de antes")
        painel(p)
        roteiro(p, P, "T-002")
        planos = painel(p, "planos")
        for ident, (titulo, texto) in textos.items():
            tela = painel(p, "plano", "--plano", ident)
            conferir(nome, titulo in planos and ident in planos and "docs/plans/%s.md" % ident in tela
                     and "sem tarefa que se leia" in corrido(tela) and "o plano aparece só como texto" in corrido(tela),
                     (planos, tela))
            caminho, lida = arquivo_da_pagina(p, "plano-" + ident), pagina(p, "plano-" + ident)
            destinos = [os.path.realpath(os.path.join(os.path.dirname(caminho), x))
                        for x in re.findall(r"\]\(([^)]+\.md)\)", COMANDO.ler(caminho))]
            conferir(nome, texto in lida and titulo in pagina(p, "planos")
                     and os.path.join(p.pasta, "docs", "plans", ident + ".md") in destinos, (lida, destinos))
    with Maquina() as m:
        kit = banca.montar(m, "kit")  # os planos de verdade do kit, de todas as épocas
        no_disco = {x[:-3] for x in os.listdir(os.path.join(kit.pasta, "docs", "plans"))
                    if x.endswith(".md") and x != "README.md"}
        linhas = {x.strip() for x in painel(kit, "planos", "--sem-rede").split("\n")}
        conferir(nome, len(no_disco) > 50 and no_disco <= linhas, sorted(no_disco - linhas)[:8])


def assistentes(cenario, ligados):
    nome = "Claude Code, OpenCode ou os dois: o Ambiente mostra o que cada um tem"
    nomes = {"claude": "Claude Code", "opencode": "OpenCode"}
    with Maquina() as m:
        p = banca.montar(m, cenario)
        painel(p)
        entregar(p, "T-002", ligados[-1])
        agora = painel(p)
        conferir(nome, "Ana está na T-002" in corrido(agora), (cenario, agora))
        p.trabalhar(P, "T-002", enviar=True)
        tela, lida = painel(p, "ambiente"), pagina(p, "ambiente")
        frase = "%s %s neste projeto." % (" e ".join(nomes[x] for x in ligados),
                                          "ligado" if len(ligados) == 1 else "ligados")
        conferir(nome, frase in corrido(tela) and frase in lida, (cenario, tela))
        # o papel sem modelo não fica em branco
        conferir(nome, "papel " in tela and not re.search(r"(?m)papel \S+:$", tela), (cenario, tela))
        for ident, dito in nomes.items():
            tem = ident in ligados
            estado = "ligado" if tem else "desligado"
            conferir(nome, "• %s: %s" % (dito, estado) in tela and "| %s | %s |" % (dito, estado) in lida,
                     (cenario, dito, tela))
            # o que cada um tem: agentes, travas e permissões só aparecem para quem está ligado
            na_tela_dele = ("(%s ·" % dito in corrido(tela), "• %s: libera " % dito in tela)
            nas_secoes = [dito in secao(p, "ambiente", t) for t in ("Agentes", "Travas e avisos", "Permissões")]
            conferir(nome, na_tela_dele == (tem, tem) and nas_secoes == [tem] * 3,
                     (cenario, dito, na_tela_dele, nas_secoes, tela))


CASOS = {
    "um_dev": um_dev, "varias_frentes": varias_frentes, "de_um_para_dois": de_um_para_dois, "a_parte": a_parte,
    "equipe": partial(equipe, "equipe"), "equipe_aparte": partial(equipe, "equipe-aparte"), "falta": falta,
    "com_o_projeto": com_o_projeto, "so_na_maquina": so_na_maquina, "outra_pasta": outra_pasta,
    "misto": partial(em_cada_lugar, "misto"), "so_a_spec": partial(em_cada_lugar, "spec"), "plano_antigo": plano_antigo,
    "sem_servidor_ou_rede": sem_servidor_ou_rede, "so_claude": partial(assistentes, "so-claude", ("claude",)),
    "so_opencode": partial(assistentes, "so-opencode", ("opencode",)),
    "os_dois": partial(assistentes, "junto", ("claude", "opencode")),
}


def rodar(nome):
    try:
        CASOS[nome]()
    except Exception:  # um caso que quebra não esconde os outros
        conferir("o caso %s roda até o fim" % nome, False, traceback.format_exc())


def main():
    global PACOTE
    with tempfile.TemporaryDirectory(prefix="cenarios-") as caixa:
        PACOTE = COMANDO.montar_pacote(os.path.realpath(caixa))
        with ThreadPoolExecutor(8) as juntos:
            list(juntos.map(rodar, sys.argv[1:] or CASOS))
    print("painel-cenarios: %d de %d" % (TOTAL - len(FALHAS), TOTAL))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
