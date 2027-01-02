#!/usr/bin/env python3
"""O passo longo do ambiente: cada commit é lido uma vez, o que demora diz o que faz, e quem espera a vez não desiste
de quem está trabalhando. Nada aqui mede relógio: conta leituras, ou muda os prazos.

A mesa é a de ambiente-dois-devs.test.py.
"""
import importlib.util
import os
import random
import sys
import tempfile
import threading
import time

_spec = importlib.util.spec_from_file_location(
    "uma_vez", os.path.join(os.path.dirname(os.path.realpath(__file__)), "ambiente-uma-vez.test.py"))
U = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(U)
D, KIT, PRODUTO, ESTADO = U.D, U.KIT, U.PRODUTO, U.ESTADO
Mesa, conferir, remendado = U.Mesa, U.conferir, U.remendado
sys.path.insert(0, KIT)
from instalador.ambiente import varredura as V  # noqa: E402


def caso_uma_leitura_por_commit(tmp):
    mesa = Mesa(tmp, "leitura")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, "do beto\n")
    ana.escrever(ESTADO, "um\n")
    ana.amb("salvar")
    ana.escrever(ESTADO, "dois\n")
    ana.amb("salvar")
    conta = os.path.join(mesa.raiz, "leituras")
    remendo = ("from instalador.ambiente import varredura as R\n"
               "git = R._git\n"
               "def contar(gitdir, *args, **k):\n"
               "    if '-p' in args:\n"
               "        open(%r, 'a').write(args[-1] + '\\n')\n"
               "    return git(gitdir, *args, **k)\n"
               "R._git = contar") % conta
    rc, saida = remendado(ana, remendo, "enviar")
    with open(conta) as f:
        lidos = f.read().split()
    conferir("o enviar lê o diff de cada commit uma vez só no processo dele",
             rc == 0 and len(lidos) >= 2 and len(lidos) == len(set(lidos)), saida + str(lidos))


def pelas_expressoes(linha, termos):
    """achados_da_linha sem o primeiro corte: toda linha vai às expressões."""
    sinal = V.segredos._SINAL
    V.segredos._SINAL = V.re.compile("")
    try:
        return V.segredos.achados_da_linha(linha, termos)
    finally:
        V.segredos._SINAL = sinal


def caso_o_corte_nao_perde_achado(tmp):
    r = random.Random(226)

    def corpo(n, letras="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"):
        return "".join(r.choice(letras) for _ in range(n))

    ARROBA = chr(64)  # montado aqui, para a trava do repositório não ler um segredo no teste
    pedacos = ["-----BEG" + "IN RSA PRIVATE KEY-----", "-----BEG" + "IN PRIVATE KEY-----", "AK" + "IA" + corpo(16).upper(),
               "github_pat_" + corpo(30), "glpat-" + corpo(24), "AI" + "za" + corpo(35),
               "https://usuario:segredo" + ARROBA + "host.example/x", "SSH://a:b" + ARROBA + "h/", "://x:y" + ARROBA]
    pedacos += [p + "_" + corpo(30) for p in ("ghp", "gho", "ghu", "ghs", "ghr")]
    pedacos += ["xox%s-%s" % (c, corpo(20)) for c in "abprs"]
    for chave in ("password", "passwd", "senha", "pwd", "token", "secret", "api_key", "apikey", "chave"):
        for nome in (chave, chave.upper(), chave.title(), "DB_" + chave, "x." + chave, chave + "s"):
            pedacos += [nome + "=" + corpo(24), '"%s": "%s"' % (nome, corpo(9)), nome + " := '%s'" % corpo(16)]
    pedacos += ["s" + "k-ant-" + corpo(30), "s" + "k-" + corpo(30), "np" + "m_" + corpo(36),
                "Authorization: Bearer " + corpo(24), "AUTHORIZATION: basic " + corpo(24), "X-API-Key: " + corpo(24)]
    pedacos += ["--%s %s" % (o, corpo(24)) for o in ("api-key", "apikey", "API_KEY", "token", "secret", "password")]
    pedacos += ["", "nada aqui", "ZEBRA-SA", "zebra-sa", "http://sem.senha/", "gh pages", "Pass Word=12345678"]
    linhas = pedacos + [" ".join(r.sample(pedacos, 3)) for _ in range(400)]
    linhas += [corpo(40, "abKIApwdsn:/=_-. \"'") for _ in range(4000)]
    termos = ["Zebra-SA"]
    diferem = [l for l in linhas if V.segredos.achados_da_linha(l, termos) != pelas_expressoes(l, termos)]
    achadas = sum(1 for l in linhas if V.segredos.achados_da_linha(l, termos))
    conferir("o primeiro corte dá o mesmo conjunto de achados que as expressões sozinhas",
             not diferem and achadas > 300, "%d achadas; %r" % (achadas, diferem[:3]))


def caso_passo_longo(tmp):
    mesa = Mesa(tmp, "frases")
    ana, beto = mesa.devs
    beto.manda(PRODUTO, "do beto\n")
    ana.escrever(ESTADO, "da ana\n")
    ana.amb("salvar")
    depressa = "from instalador.ambiente import varredura as R\nR.DIZER_APOS = 0"
    rc, saida = remendado(ana, depressa, "enviar")
    frases = ("Buscando o que está no servidor...", "Juntando o que os dois mudaram...",
              "Gravando no projeto o que chegou do servidor...", "Conferindo se há senha ou chave no que vai sair...",
              "Conferindo de novo e enviando ao servidor...")
    conferir("cada passo que pode demorar diz o que está fazendo",
             rc == 0 and all(f in saida for f in frases), saida)
    ana.escrever(ESTADO, "outra\n")
    ana.amb("salvar")
    rc, saida = ana.amb("enviar")
    conferir("e o passo rápido não diz nada", rc == 0 and not any(f in saida for f in frases), saida)

    sinal = os.path.join(tmp, "sinal")
    batida, V.BATIDA = V.BATIDA, 0.01
    try:
        for vivo, renova in ((True, True), (False, False)):
            open(sinal, "w").close()
            os.utime(sinal, (1e9, 1e9))
            V.SINAIS.add(sinal)
            with V.dizendo("x", vivo=vivo):
                for _ in range(200 if renova else 20):
                    if os.path.getmtime(sinal) > 2e9 - 1e8 or os.path.getmtime(sinal) > 1.1e9:
                        break
                    time.sleep(0.05)
            conferir("o passo %s" % ("dá sinal de vida" if renova else "de rede não dá sinal"),
                     (os.path.getmtime(sinal) > 1.1e9) == renova)
    finally:
        V.BATIDA = batida
        V.SINAIS.discard(sinal)


def caso_dono_trabalhando(tmp):
    mesa = Mesa(tmp, "vivo", ("ana",))
    ana = mesa.devs[0]
    ana.escrever(PRODUTO, "novo\n")
    caminho = os.path.join(ana.gitdir(), "prumo", "vez")
    remendo = ("import time\n"
               "from instalador.ambiente import indice as IX, varredura as R\n"
               "R.BATIDA, por = 0.01, IX.por_no_indice\n"
               "def lento(gitdir, real, *mais):\n"
               "    vez = os.path.join(gitdir, 'prumo', 'vez')\n"
               "    os.utime(vez, (1e9, 1e9))\n"
               "    with R.dizendo('x'):\n"
               "        for _ in range(500):\n"
               "            if os.path.getmtime(vez) > 1.1e9:\n"
               "                break\n"
               "            time.sleep(0.01)\n"
               "    print('sinal', os.path.getmtime(vez) > 1.1e9)\n"
               "    return por(gitdir, real, *mais)\n"
               "IX.por_no_indice = lento")
    rc, saida = remendado(ana, remendo, "salvar")
    conferir("o comando num passo longo dá sinal na vez que é dele", rc == 0 and "sinal True" in saida, saida)
    ana.escrever(PRODUTO, "mais novo\n")
    arquivo = U.segurar(ana)
    fim = threading.Event()

    def bater(por):
        ate = time.monotonic() + por
        while time.monotonic() < ate and not fim.wait(0.05):
            os.utime(caminho)

    prazos = "V.AVISA_APOS, V.DESISTE_APOS, V.SEM_SINAL = 0.1, 0.5, 1.5"
    dono = threading.Thread(target=lambda: (bater(4), arquivo.close()))
    os.utime(caminho)
    dono.start()
    rc, saida = remendado(ana, prazos, "salvar")
    dono.join()
    conferir("enquanto o dono da vez dá sinal, quem espera continua, e diz",
             rc == 0 and "segue trabalhando. Continuo esperando..." in saida and "commit feito" in saida, saida)

    arquivo = U.segurar(ana)
    os.utime(caminho)
    rc, saida = remendado(ana, prazos, "salvar")
    fim.set()
    arquivo.close()
    conferir("sem sinal, passado o prazo, recusa", rc == 1 and "Tente de novo daqui a pouco" in saida, saida)


if __name__ == "__main__":
    sys.exit(D.provar("ambiente-tempo", (
        caso_uma_leitura_por_commit, caso_o_corte_nao_perde_achado, caso_passo_longo, caso_dono_trabalhando)))
