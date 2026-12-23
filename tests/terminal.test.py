#!/usr/bin/env python3
"""Prova o seletor de terminal em pty: setas, espaço, todos, Enter, Esc/Ctrl-C e o restauro.

O filho do pty chama o seletor e imprime RESULT:<valor>; o pai envia as teclas e confere. O caso
sem TTY confere que disponivel() é falso e o seletor devolve None. A mutação (tirar o restauro do
termios) deixa o teste vermelho.
"""
import json
import os
import re
import pty
import select
import subprocess
import sys
import termios
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

RESULTADOS = []
FALHAS = []

CODIGO = r'''
import json, os, sys, termios
sys.path.insert(0, {kit!r})
from instalador import terminal

cena = sys.argv[1]
if cena == "selecionar":
    r = terminal.selecionar("Teste de seleção", [
        {{"valor": "a", "rotulo": "claude", "dica": "detectado"}},
        {{"valor": "b", "rotulo": "opencode"}},
        {{"valor": "c", "rotulo": "nenhum"}}], 0)
    print("RESULT:%s" % r, flush=True)
elif cena == "multipla":
    r = terminal.multiselecionar("Teste de módulos", [
        {{"valor": "custo", "rotulo": "custo"}},
        {{"valor": "rodape", "rotulo": "rodapé"}},
        {{"valor": "release", "rotulo": "release"}}], ["custo"], minimo=1)
    print("RESULT:%s" % ",".join(r), flush=True)
elif cena == "confirmar":
    r = terminal.confirmar("Confirma a ação?", False)
    print("RESULT:%s" % r, flush=True)
elif cena == "cancelar":
    fd = sys.stdin.fileno()
    antes = termios.tcgetattr(fd)
    try:
        terminal.selecionar("Cancela isto", [{{"valor": "a", "rotulo": "A"}}])
        print("RESULT:nao-cancelou", flush=True)
    except KeyboardInterrupt:
        depois = termios.tcgetattr(fd)
        # O kernel do BSD (macOS) liga o PENDIN ao voltar ao modo canonico, ate a proxima leitura:
        # e estado do kernel, que o tcsetattr nao controla (o Linux nem o implementa).
        pendin = getattr(termios, "PENDIN", 0)
        antes[3] &= ~pendin
        depois[3] &= ~pendin
        campos = [i for i in range(len(antes)) if antes[i] != depois[i]]
        print("RESULT:cancelou:%s%s" % (antes == depois, ":campos=%s" % campos if campos else ""), flush=True)
        sys.exit(130)
elif cena == "longa":
    opcoes = [{{"valor": "op%d" % n, "rotulo": "opção %02d" % n}} for n in range(30)]
    r = terminal.selecionar("Lista longa", opcoes, 0)
    print("RESULT:%s" % r, flush=True)
elif cena == "ajuda":
    r = terminal.selecionar("Com ajuda", [
        {{"valor": "a", "rotulo": "A"}},
        {{"valor": "b", "rotulo": "B"}}], 0, ajuda=["o que a escolha muda", "quem é afetado"])
    print("RESULT:%s" % r, flush=True)
elif cena == "voltar":
    try:
        r = terminal.selecionar("Volta isto", [{{"valor": "a", "rotulo": "A"}}], 0, pode_voltar=True)
        print("RESULT:nao-voltou:%s" % r, flush=True)
    except terminal.Voltar:
        print("RESULT:voltou", flush=True)
elif cena == "sem-volta":
    r = terminal.selecionar("Sem volta", [{{"valor": "a", "rotulo": "A"}}], 0)
    print("RESULT:%s" % r, flush=True)
elif cena.startswith("filtro"):
    # 30 modelos de três provedores, agrupados, com a fixa "decidir depois" no topo
    opcoes = [{{"valor": "pendente", "rotulo": "decidir depois", "fixa": True}}]
    for prov, nome in (("anthropic", "claude"), ("google", "gemini"), ("openai", "gpt")):
        opcoes += [{{"valor": "%s/%s-%d" % (prov, nome, n), "rotulo": "%s-%d" % (nome, n),
                    "resposta": "%s/%s-%d" % (prov, nome, n), "grupo": prov}} for n in range(10)]
    try:
        r = terminal.selecionar("Modelo", opcoes, 0, pode_voltar=True, filtro=True)
        print("RESULT:%s" % r, flush=True)
    except terminal.Voltar:
        print("RESULT:voltou", flush=True)
elif cena == "minimo":
    r = terminal.multiselecionar("Escolha ao menos um", [
        {{"valor": "a", "rotulo": "A"}}, {{"valor": "b", "rotulo": "B"}}], [], minimo=1)
    print("RESULT:%s" % ",".join(r), flush=True)
elif cena == "formulario":
    linhas = [{{"chave": "a", "rotulo": "primeira", "indice": 0, "opcoes": [
                 {{"valor": "x", "rotulo": "xis", "efeito": "efeito-de-xis"}},
                 {{"valor": "y", "rotulo": "ipsilon", "efeito": "efeito-de-ipsilon"}}]}},
              {{"chave": "b", "rotulo": "segunda", "indice": 0, "opcoes": [
                 {{"valor": "m", "rotulo": "eme"}}, {{"valor": "n", "rotulo": "ene"}}]}}]
    r = terminal.formulario("Teste de formulário", linhas,
                            aviso=lambda v: "aviso-teste" if v["b"] == "n" else "",
                            resumo=lambda v: "resumo-%s-%s" % (v["a"], v["b"]))
    print("RESULT:%s" % json.dumps(r, sort_keys=True), flush=True)
elif cena == "formulario-voltar":
    try:
        terminal.formulario("Volta o formulário", [{{"chave": "a", "rotulo": "a", "opcoes": [
            {{"valor": "x", "rotulo": "x"}}]}}], pode_voltar=True)
        print("RESULT:nao-voltou", flush=True)
    except terminal.Voltar:
        print("RESULT:voltou", flush=True)
elif cena == "explicacao":
    r = terminal.selecionar("Com explicação", [{{"valor": "a", "rotulo": "A"}}], 0,
                            explicacao=["linha-escondida"])
    print("RESULT:%s" % r, flush=True)
elif cena == "previa":
    r = terminal.selecionar("Com prévia", [{{"valor": "a", "rotulo": "A"}}, {{"valor": "b", "rotulo": "B"}}], 0,
                            previa={{"a": ["previa-de-a"], "b": ["previa-de-b"]}})
    print("RESULT:%s" % r, flush=True)
else:
    print("RESULT:disponivel:%s" % terminal.disponivel(), flush=True)
    print("RESULT2:%s" % terminal.selecionar("X", [{{"valor": "a", "rotulo": "A"}}]), flush=True)
'''


def conferir(nome, ok):
    RESULTADOS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)
    if not ok:
        FALHAS.append(nome)


def ler_ate(fd, alvo, prazo=15):
    lido = bytearray()
    fim = time.time() + prazo
    while alvo not in lido and time.time() < fim:
        prontos, _, _ = select.select([fd], [], [], 0.2)
        if not prontos:
            continue
        try:
            bloco = os.read(fd, 4096)
        except OSError:
            break
        if not bloco:
            break
        lido.extend(bloco)
    return bytes(lido)


def cena(nome, teclas, espera=b"RESULT:", prazo=15):
    """Roda uma cena do filho em pty, envia as teclas e devolve a saída inteira."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, "-c", CODIGO.format(kit=AQUI), nome],
                  dict(os.environ))
    ler_ate(fd, b"\xe2\x97\x86")  # espera o bloco aparecer (◆)
    os.write(fd, teclas)
    saida = ler_ate(fd, espera, prazo)
    # o filho travado morre na hora; o que respondeu é colhido antes de o mestre fechar (senão vem SIGHUP)
    status, _, _ = driver.encerrar(fd, pid, 15 if espera in saida else 0)
    codigo = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    return codigo, saida.decode("utf-8", "replace")


def resultado(saida, marca="RESULT:"):
    for linha in saida.splitlines():
        if marca in linha:
            return linha.split(marca, 1)[1].strip()
    return None


def main():
    # --- seleção simples: desce uma e confirma ---
    codigo, saida = cena("selecionar", b"\x1b[B\r")
    conferir("selecionar: seta desce e Enter devolve a segunda opção", codigo == 0
             and resultado(saida) == "b")
    conferir("selecionar: o bloco mostra o trilho, o ponteiro e as opções",
             "│" in saida and "❯" in saida and "claude" in saida and "opencode" in saida)
    conferir("selecionar: linhas em modo raw começam na coluna zero",
             "\r\n  │" in re.sub(r"\x1b\[[0-9;]*m", "", saida))
    conferir("selecionar: a pergunta vira linha de histórico",
             "◇  Teste de seleção" in re.sub(r"\x1b\[[0-9;]*m", "", saida) and "opencode" in saida.split("◇")[-1])

    # --- múltipla: desmarca o primeiro, marca o segundo ---
    codigo, saida = cena("multipla", b" \x1b[B \r")
    conferir("multipla: espaço alterna, seta move e Enter devolve os marcados", codigo == 0
             and resultado(saida) == "rodape")
    conferir("multipla: as marcas aparecem como caixa, [✓] e [ ]", "[✓]" in saida and "[ ]" in saida)

    # --- todos ---
    codigo, saida = cena("multipla", b"a\r")
    conferir("multipla: a marca todos", codigo == 0
             and set(resultado(saida).split(",")) == {"custo", "rodape", "release"})

    # --- confirmação com padrão não ---
    codigo, saida = cena("confirmar", b"\r")
    conferir("confirmar: Enter aceita o padrão não", codigo == 0 and resultado(saida) == "False")
    codigo, saida = cena("confirmar", b"\x1b[A\r")
    conferir("confirmar: seta para sim e Enter devolve verdadeiro", codigo == 0
             and resultado(saida) == "True")

    # --- mínimo ---
    codigo, saida = cena("minimo", b"\r \r")
    conferir("múltipla: Enter sem marca avisa e não fecha; depois marca e confirma",
             codigo == 0 and resultado(saida) == "a" and "marque ao menos" in saida)

    # --- filtro: lista longa sem rolar ---
    codigo, saida = cena("filtro", b"gemini-3\r")
    conferir("filtro: digitar filtra, e Enter devolve a primeira que sobrou",
             codigo == 0 and resultado(saida) == "google/gemini-3")
    conferir("filtro: a linha de histórico traz o id inteiro, com o provedor",
             "◇  Modelo  google/gemini-3" in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida))
    codigo, saida = cena("filtro-apaga", b"x\x7f\x1b[B\r")
    conferir("filtro: Backspace apaga o filtro antes de voltar, e a lista volta inteira",
             codigo == 0 and resultado(saida) == "anthropic/claude-0")
    codigo, saida = cena("filtro-volta", b"\x7f")
    conferir("filtro: com o filtro vazio, Backspace volta à pergunta anterior",
             resultado(saida) == "voltou")
    codigo, saida = cena("filtro-nada", b"zzz\x1b", espera="“zzz”: apague".encode())
    conferir("filtro: quando nada casa, o aviso aparece na hora, sem precisar do Enter",
             "nenhuma opção com “zzz”: apague com Backspace" in saida and "RESULT:" not in saida)

    # --- a ajuda fica sob o título, antes das opções ---
    codigo, saida = cena("ajuda", b"\x1b[B\r")
    conferir("selecionar: a ajuda aparece sob o título, antes das opções",
             codigo == 0 and resultado(saida) == "b"
             and "o que a escolha muda" in saida and "quem é afetado" in saida)

    # --- lista maior que a tela rola em janela ---
    codigo, saida = cena("longa", b"\x1b[B" * 29 + b"\r")
    conferir("lista longa: o cursor chega ao fim, com a janela rolando",
             codigo == 0 and resultado(saida) == "op29"
             and "acima" in saida and "abaixo" in saida)

    # --- cancelamento e restauro ---
    # Na falha, o nome traz o código e o que o filho viu: os campos do termios que não voltaram.
    codigo, saida = cena("cancelar", b"\x1b")
    ok = codigo == 130 and resultado(saida) == "cancelou:True"
    conferir("Esc cancela com 130 e restaura o termios"
             + ("" if ok else " (saiu %s, %s)" % (codigo, resultado(saida))), ok)
    codigo, saida = cena("cancelar", b"\x03")
    ok = codigo == 130 and resultado(saida) == "cancelou:True"
    conferir("Ctrl-C cancela com 130 e restaura o termios"
             + ("" if ok else " (saiu %s, %s)" % (codigo, resultado(saida))), ok)

    # --- sem TTY: modo linha assume ---
    r = subprocess.run([sys.executable, "-c", CODIGO.format(kit=AQUI), "sem-tty"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    conferir("sem TTY: disponivel() é falso e o seletor devolve None",
             r.returncode == 0 and resultado(r.stdout) == "disponivel:False"
             and resultado(r.stdout, "RESULT2:") == "None")

    codigo, saida = cena("voltar", b"\x7f")
    conferir("voltar: Backspace levanta Voltar", codigo == 0 and resultado(saida) == "voltou")
    codigo, saida = cena("voltar", b"\x1b[D")
    conferir("voltar: ← também volta", codigo == 0 and resultado(saida) == "voltou")
    codigo, saida = cena("sem-volta", b"\x1b[D\r")
    conferir("voltar: sem para onde voltar, ← não faz nada", codigo == 0 and resultado(saida) == "a")

    # --- o desenho das linhas, sem pty: a opção não passa pelo envolver ---
    sys.path.insert(0, AQUI)
    from instalador import terminal

    # --- sequências de tecla, alimentadas por um pipe: cada sequência é uma tecla só ---
    def teclas(seq, n):
        r, w = os.pipe()
        os.write(w, seq)
        os.close(w)
        try:
            return [terminal._ler_tecla(r) for _ in range(n)]
        finally:
            os.close(r)

    conferir("tecla: ESC O A (seta em modo de aplicação) move para cima, sem cancelar",
             teclas(b"\x1bOA", 1) == [terminal._CIMA])
    conferir("tecla: ESC [ 1 ; 2 A (Shift+↑) é uma tecla só, e não marca nada",
             teclas(b"\x1b[1;2A" + b"x", 2) == [terminal._CIMA, "outra"])
    conferir("tecla: ESC [ B desce, e F1 (ESC O P) e Home (ESC [ H) são ignorados",
             teclas(b"\x1b[B\x1bOP\x1b[H", 3) == [terminal._BAIXO, "outra", "outra"])
    conferir("tecla: Esc sozinho cancela", teclas(b"\x1b", 1) == ["cancela"])

    class Sem:
        def isatty(self):
            return False

    def tty_de_cor():
        return type("Tty", (), {"isatty": lambda self: True})()

    opcoes = [{"valor": "claude", "rotulo": "Claude Code", "dica": "custo medidor e rodapé"},
              {"valor": "opencode", "rotulo": "OpenCode"},
              {"valor": "longo", "rotulo": "rótulo " + "comprido " * 8, "dica": "dica que não cabe"}]
    linhas = terminal._linhas("Agentes", opcoes, 1, {"claude"}, True, "", 60, Sem())
    das_opcoes = [l for l in linhas if l.startswith("  │  ") and l[5] in "❯ "][:3]
    colunas = {l.index(op["rotulo"][:6]) for l, op in zip(das_opcoes, opcoes)}
    conferir("desenho: todas as opções com o rótulo na mesma coluna, com e sem o ponteiro",
             len(das_opcoes) == 3 and len(colunas) == 1)
    conferir("desenho: dois espaços, ao menos, entre o rótulo e a dica", "Claude Code  custo medidor e rodapé" in das_opcoes[0])
    alinhadas = terminal._linhas("Módulos", [{"valor": "custo", "rotulo": "custo", "dica": "medidor"},
                                             {"valor": "rodape", "rotulo": "rodapé", "dica": "statusline"},
                                             {"valor": "release", "rotulo": "release", "dica": "commitlint"}],
                                 0, set(), True, "", 60, Sem())
    conferir("desenho: as dicas começam na mesma coluna",
             len({l.index(d) for l, d in zip(alinhadas[1:4], ("medidor", "statusline", "commitlint"))}) == 1)
    conferir("desenho: a opção que não cabe é cortada com …, e nenhuma linha passa da largura",
             das_opcoes[2].endswith("…") and all(len(l) <= 60 for l in linhas))
    rodape = linhas[linhas.index(next(l for l in linhas if l.startswith("  │  1 de 3 ·"))):]
    conferir("desenho: o rodapé conta os marcados, envolve na largura e mantém o trilho com dois espaços",
             len(rodape) >= 2 and all(l.startswith("  │  ") and len(l) <= 60 for l in rodape))
    conferir("desenho: o rodapé oferece ← voltar só quando há para onde voltar",
             any("← voltar" in l for l in terminal._linhas("T", opcoes, 0, set(), False, "", 80, Sem(), (), True))
             and not any("← voltar" in l for l in terminal._linhas("T", opcoes, 0, set(), False, "", 80, Sem())))
    conferir("desenho: o marcado sai com [✓], e o desmarcado com [ ]",
             "[✓] Claude Code" in das_opcoes[0] and "[ ] OpenCode" in das_opcoes[1])

    # Lista agrupada: o cabeçalho sai quando o grupo muda, e a janela com os cabeçalhos cabe na tela
    os.environ["LINES"] = "20"
    agrupadas = [{"valor": "%s/m%d" % (g, n), "rotulo": "m%d" % n, "grupo": g}
                 for g in ("anthropic", "google", "openai") for n in range(10)]
    bloco = terminal._linhas("Modelo", agrupadas, 12, set(), False, "", 60, Sem(), busca="")
    conferir("grupos: o cabeçalho do provedor sai uma vez, antes dos modelos dele",
             sum(1 for l in bloco if l == "  │  google") == 1
             and bloco.index("  │  google") < next(i for i, l in enumerate(bloco) if "❯ m2" in l))
    conferir("grupos: com os cabeçalhos, o bloco cabe na altura da tela", len(bloco) <= 20)
    conferir("filtro: a linha do filtro e a dica de digitar aparecem",
             any("filtro:" in l for l in bloco) and any("digite para filtrar" in l for l in bloco))
    del os.environ["LINES"]

    unica = terminal._linhas("Modelo", opcoes[:2], 1, set(), False, "", 60, Sem())
    das_unicas = [l for l in unica if l.startswith("  │  ") and l[5] in "❯ "][:2]
    conferir("desenho: a escolha única não tem bolinha nem caixa, só o ❯ na opção do cursor",
             das_unicas == ["  │    Claude Code  custo medidor e rodapé", "  │  ❯ OpenCode"]
             and not any(c in "".join(unica) for c in "●○◉["))

    # com cor: o [✓] em verde; o desmarcado esmaecido, menos o que está sob o cursor
    from instalador import ui as _ui
    os.environ.pop("NO_COLOR", None)
    os.environ["TERM"] = "xterm-256color"

    class Tty:
        def isatty(self):
            return True

    tty = Tty()
    cor = terminal._linhas("Agentes", opcoes[:2] + [{"valor": "c", "rotulo": "Codex"}], 1, {"claude"},
                           True, "", 80, tty)
    das_opcoes_cor = [l for l in cor if _ui.sem_ansi(l)[5:6] in ("❯", " ") and "[" in l]
    conferir("desenho com cor: o [✓] do marcado é verde",
             _ui.ok("[✓]", tty, tty) in das_opcoes_cor[0] and "\x1b[" in das_opcoes_cor[0])
    conferir("desenho com cor: o desmarcado sob o cursor não esmaece; o de fora do cursor, sim",
             _ui.fraco("OpenCode", tty, tty) not in das_opcoes_cor[1]
             and _ui.fraco("Codex", tty, tty) in das_opcoes_cor[2])

    unica_cor = [l for l in terminal._linhas("Modelo", opcoes[:2], 1, set(), False, "", 80, tty)
                 if _ui.sem_ansi(l)[5:6] in ("❯", " ") and "Code" in _ui.sem_ansi(l) or "OpenCode" in l]
    conferir("desenho com cor: na única, a opção do cursor sai no amarelo do kit, e as outras não",
             _ui.acento("OpenCode", tty, tty) in unica_cor[-1]
             and _ui.acento("Claude Code", tty, tty) not in unica_cor[0])

    # --- a explicação nunca sai cortada: quebra entre palavras, e nada pula ao mover o cursor ---
    import json
    from instalador import destinos as D, item_destinos as ID

    def junto(bloco):
        return " ".join(" ".join(bloco).replace("│", " ").split())

    ambiente = [{"valor": n, "rotulo": D.ROTULOS[n], "dica": ID.DICA[n]} for n in D.ATALHOS]
    telas = {w: [terminal._linhas(ID.TITULO, ambiente, i, set(), False, "", w - 1, Sem(), previa=ID.PREVIA)
                 for i in range(len(ambiente))] for w in (60, 73, 100)}
    for w, blocos in telas.items():
        conferir("ambiente em %d colunas: a dica e a prévia de cada atalho saem inteiras, sem …" % w,
                 all("…" not in junto(b) and all(len(l) < w for l in b)
                     and all(p in junto(b) for p in ID.PREVIA[op["valor"]])
                     and junto(b).count("separado do") == 1 and "código" in junto(b)
                     for op, b in zip(ambiente, blocos)))
        conferir("ambiente em %d colunas: a tela tem a mesma altura com o cursor em qualquer opção" % w,
                 len({len(b) for b in blocos}) == 1)
    with open(os.path.join(AQUI, "maquina.json"), encoding="utf-8") as f:
        catalogo = json.load(f)["opcionais"]
    extras = [{"valor": k, "rotulo": k, "dica": catalogo[k]["descricao"]} for k in ("custo", "rodape", "release")]
    bloco = terminal._linhas("Quais extras?", extras, 0, set(), True, "", 59, Sem())
    conferir("extras em 60 colunas: a dica quebra entre palavras, sem …",
             "…" not in junto(bloco) and all(len(l) < 60 for l in bloco)
             and all(palavra in junto(bloco).split() for e in extras for palavra in e["dica"].split()))
    longo = [{"valor": "a", "rotulo": "rótulo " * 6, "dica": "incompatibilidade, só isso"},
             {"valor": "b", "rotulo": "B", "dica": "curta"}]
    bloco = terminal._linhas("T", longo, 0, set(), False, "", 59, Sem())
    conferir("dica cuja maior palavra não cabe ao lado do rótulo desce inteira, recuada",
             "  │      incompatibilidade, só isso" in bloco)
    os.environ["LINES"] = "16"
    muitas = [{"valor": str(n), "rotulo": "opção %d" % n, "dica": "palavra " * 12} for n in range(12)]
    bloco = terminal._linhas("T", muitas, 7, set(), False, "", 59, Sem())
    del os.environ["LINES"]
    conferir("lista com dicas quebradas: a janela conta a altura delas e cabe na tela",
             len(bloco) <= 16 and any("❯ opção 7" in l for l in bloco))
    formulario = [{"chave": "a", "rotulo": "a", "opcoes": [
        {"valor": 1, "rotulo": "um", "efeito": "curto"},
        {"valor": 2, "rotulo": "dois", "efeito": "palavra " * 20}]}, {"chave": "b", "rotulo": "b", "opcoes": [
            {"valor": 1, "rotulo": "um"}]}]
    alturas = {len(terminal._linhas_formulario("F", formulario, idx, cur, 59, Sem(), (), "", False, (), False))
               for idx, cur in (([0, 0], 0), ([1, 0], 0), ([0, 0], 1))}
    conferir("formulário: a altura não muda com o efeito do valor escolhido", len(alturas) == 1)
    pintada = terminal._linhas("T", longo, 0, set(), False, "", 59, tty_de_cor(),
                               previa={"a": ["\x1b[2m" + "palavra " * 12 + "\x1b[0m"], "b": []})
    das_pintadas = [l for l in pintada if "palavra" in l]
    conferir("prévia pintada que quebra mantém a cor em cada pedaço",
             len(das_pintadas) == 2 and all("\x1b[2m" in l and l.endswith("\x1b[0m") for l in das_pintadas))

    # --- o formulário, a explicação do ? e a prévia que segue o cursor ---
    codigo, saida = cena("formulario", b"\x1b[C\x1b[B\x1b[C\r")
    limpo = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida)
    conferir("formulário: → troca o valor, ↓ muda de linha, Enter devolve tudo",
             codigo == 0 and resultado(saida) == json.dumps({"a": "y", "b": "n"}, sort_keys=True))
    conferir("formulário: a linha do cursor mostra ‹ valor ›, e embaixo o efeito do valor",
             "‹ ipsilon ›" in limpo and "efeito-de-ipsilon" in limpo)
    conferir("formulário: o aviso aparece quando a combinação pede", "aviso-teste" in limpo)
    conferir("formulário: a linha de histórico traz o resumo", "◇  Teste de formulário  resumo-y-n" in limpo)
    codigo, saida = cena("formulario-voltar", b"\x7f")
    conferir("formulário: Backspace volta à pergunta anterior", resultado(saida) == "voltou")
    codigo, saida = cena("explicacao", b"?\r")
    limpo = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida)
    conferir("explicação: o rodapé oferece ? ajuda, e ? mostra a linha escondida",
             resultado(saida) == "a" and "? ajuda" in limpo and "linha-escondida" in limpo)
    codigo, saida = cena("previa", b"\x1b[B\r")
    limpo = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", saida)
    conferir("prévia: o bloco sob as opções segue a opção do cursor",
             resultado(saida) == "b" and "previa-de-b" in limpo
             and limpo.rfind("previa-de-a") < limpo.rfind("previa-de-b"))

    print("terminal: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
