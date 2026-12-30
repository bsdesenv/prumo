#!/usr/bin/env python3
"""Prova as perguntas legíveis: bloco com passo, título curto, ajuda em linhas e prompt com a dica.

Nenhuma linha impressa passa da largura; o consentimento mostra "Enter decide depois"; a
resposta inválida repete com as opções; o fim da entrada interrompe. O fluxo pelo resolver numera
as perguntas (n/total). A mutação (voltar à linha gigante) deixa o teste vermelho.
"""
import importlib
import io
import json
import os
import pty
import re
import select
import sys
import time

AQUI = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "tests", "instalar-auditoria"))
import driver  # noqa: E402

from instalador import destinos as D, item_destinos, perguntas, respostas, terminal  # noqa: E402

RESULTADOS = []
FALHAS = []


def conferir(nome, ok):
    RESULTADOS.append(nome)
    if not ok:
        FALHAS.append(nome)
    print(("ok" if ok else "FALHA").ljust(7) + nome)



CODIGO = r"""
import json, sys
sys.path.insert(0, {kit!r})
from instalador import item_destinos, perguntas, respostas

cena = sys.argv[1]
if cena == "runtimes":
    itens = [respostas.item("runtimes", "runtimes", ["claude", "opencode"], passo=(1, 4))]
elif cena == "simnao":  # sim/não com padrão, sem consentimento
    itens = [respostas.item("trava", "simnao", True, passo=(2, 4))]
elif cena == "ignorar":
    itens = [respostas.item("ignorar", "escolha", None, True, list(respostas.IGNORAR), passo=(3, 4))]
elif cena == "trava":
    itens = [respostas.item("trava", "simnao", None, True, passo=(4, 4))]
elif cena == "modelo":
    itens = [respostas.item_modelo("claude", "principal", None, passo=(5, 6))]
elif cena in ("tela", "tela-oc"):  # o lote depois dos agentes numa instalação nova: extras, os três papéis e o git
    itens = [{{"chave": "modulos", "titulo": "Quais extras ligar?", "ajuda": [], "tipo": "modulos",
              "opcoes": ["custo", "rodape", "release"], "padrao": ["custo", "rodape"], "consentimento": False,
              "rotulos": {{"custo": "custo", "rodape": "rodapé", "release": "commits"}}, "dicas": {{}}}},
             respostas.item_modelo("claude", "principal", None),
             respostas.item_modelo("claude", "leve", None, "haiku"),
             respostas.item_modelo("claude", "pleno", None, "sonnet"),
             respostas.item("versionar", "escolha", None, True, list(respostas.VERSIONAR)),
             respostas.item("ignorar", "escolha", None, True, list(respostas.IGNORAR)),
             item_destinos.item(),
             respostas.item("trava", "simnao", None, True)]
    if cena == "tela-oc":  # com o OpenCode: o recomendado não pergunta o modelo dele, o personalizar pergunta
        itens.append(respostas.item_modelo("opencode", "principal", ["google/x", "google/y"]))
else:
    itens = [{{"chave": "modulos", "titulo": "Quais extras ligar?",
              "ajuda": [], "tipo": "modulos", "opcoes": ["custo", "rodape", "release"],
              "padrao": ["custo", "rodape"], "consentimento": False, "passo": (2, 4),
              "rotulos": {{"custo": "custo", "rodape": "rodapé", "release": "release"}},
              "dicas": {{"custo": "medidor e avisos", "rodape": "statusline",
                        "release": "commitlint e pre-push"}}}}]
r = perguntas.perguntar(itens)
print("RESULT:" + json.dumps(r, ensure_ascii=False), flush=True)
"""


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


def cena_pty(nome, teclas, prazo=15, primeiro=b"\xe2\x97\x86"):
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, "-c", CODIGO.format(kit=AQUI), nome],
                  dict(os.environ))
    lido_primeiro = ler_ate(fd, primeiro, prazo)  # ◇ do seletor, ou o começo do título na pergunta
    os.write(fd, teclas)
    # a saída leva também o que veio antes do alvo: o bloco da pergunta pode inteiro ter chegado
    # no primeiro read, e a prova do prompt (dica, ›) não pode depender de onde o chunk cortou
    saida = lido_primeiro + ler_ate(fd, b"RESULT:", prazo)
    # mutação ou filho travado morre na hora: não deixa o teste pendurado
    status, _, _ = driver.encerrar(fd, pid, prazo if b"RESULT:" in saida else 0)
    codigo = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
    texto = saida.decode("utf-8", "replace")
    for linha in texto.splitlines():
        if "RESULT:" in linha:
            return codigo, linha.split("RESULT:", 1)[1], texto
    return codigo, None, texto


def cena_pty_passos(nome, passos, prazo=15):
    """Como cena_pty, mas tela a tela: espera cada texto aparecer e só então manda as teclas dele. O
    seletor descarta o que foi digitado antes de a tela abrir (TCSAFLUSH), de propósito: um Enter a mais
    não confirma a tela seguinte sem ela ter sido vista."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(sys.executable, [sys.executable, "-c", CODIGO.format(kit=AQUI), nome], dict(os.environ))
    lido = bytearray()
    for texto, teclas in passos:
        alvo = texto.encode("utf-8")
        while alvo not in lido:
            mais = ler_ate(fd, alvo, prazo)
            if not mais:
                break
            lido.extend(mais)
        lido = bytearray(lido.split(alvo, 1)[1]) if alvo in lido else lido
        os.write(fd, teclas)
    saida = ler_ate(fd, b"RESULT:", prazo)
    status, _, _ = driver.encerrar(fd, pid, prazo if b"RESULT:" in saida else 0)
    texto = saida.decode("utf-8", "replace")
    for linha in texto.splitlines():
        if "RESULT:" in linha:
            return (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1), linha.split("RESULT:", 1)[1], texto
    return -1, None, texto


def rodar(itens, entradas):
    """Roda perguntar com a entrada e a saída em memória; devolve (respostas, linhas)."""
    saida = io.StringIO()
    resposta = perguntas.perguntar(itens, entrada=io.StringIO(entradas), saida=saida)
    return resposta, saida.getvalue().splitlines()


IGNORAR = respostas.item("ignorar", "escolha", None, True, list(respostas.IGNORAR))
SIMNAO = respostas.item("trava", "simnao", True, passo=(2, 5))  # sim/não com padrão, sem consentimento
TRAVA = respostas.item("trava", "simnao", None, True)
RUNTIMES = respostas.item("runtimes", "runtimes", ["claude"])
MODELO_CLAUDE = respostas.item_modelo("claude", "leve", None, "haiku", passo=(3, 6))
MODELO_PRINCIPAL = respostas.item_modelo("claude", "principal", None)
MODELO_OC = respostas.item_modelo("opencode", "principal",
                                  ["google/gemini-mini", "google/gemini-x"])


def main():
    # --- o bloco da pergunta ---
    r, linhas = rodar([SIMNAO], "\n")
    conferir("sim/não: responde o padrão com Enter", r == {"trava": True})
    conferir("sim/não: o título é a linha de pergunta",
             any("(2/5) Ligar a trava de commit?" in l for l in linhas))
    conferir("sim/não: a ajuda sai indentada em linha própria",
             any(l.startswith("      A cada commit") for l in linhas))
    conferir("sim/não: o prompt traz a dica e o símbolo",
             any("› [S/n, Enter aceita: sim]:" in l for l in linhas))
    conferir("sim/não: nenhuma linha passa de 80", all(len(l) <= 80 for l in linhas))

    r, linhas = rodar([IGNORAR], "\n")
    conferir("ignorar: Enter no consentimento deixa pendente", r == {})
    conferir("ignorar: cada opção sai na ajuda, uma por linha, com o efeito dela",
             sum(1 for l in linhas if l.strip().startswith(("maquina ", "time ", "nao "))) == 3
             and any("ninguém mais é afetado" in l for l in linhas))
    conferir("ignorar: o prompt diz que Enter decide depois",
             any("Enter decide depois" in l for l in linhas))
    conferir("ignorar: nenhuma linha passa de 80", all(len(l) <= 80 for l in linhas))

    r, linhas = rodar([RUNTIMES], "claude,opencode\n")
    conferir("runtimes: o padrão aceito por Enter vem na dica",
             any("Enter aceita: claude" in l for l in rodar([RUNTIMES], "\n")[1]))
    conferir("runtimes: dois runtimes valem", r == {"runtimes": ["claude", "opencode"]})

    # --- modelo: modo linha (sem TTY) validado pelo runtime ---
    r, linhas = rodar([MODELO_CLAUDE], "\n")
    conferir("modelo: Enter aceita o padrão do papel", r == {"modelo.claude.leve": "haiku"})
    conferir("modelo: a dica do runtime vem no prompt",
             any("› [haiku/sonnet/opus/fable, Enter aceita: haiku]" in l
                 for l in linhas))
    conferir("modelo: no modo linha, a ajuda diz que o fable depende do plano e que o kit usa o opus",
             any("depende do seu plano" in l for l in linhas) and any("usa o opus" in l for l in linhas))
    conferir("modelo: nenhuma linha passa de 80", all(len(l) <= 80 for l in linhas))

    r, linhas = rodar([MODELO_CLAUDE, MODELO_PRINCIPAL], "opus\n<\nsonnet\nclaude-sonnet-5-5\n")
    conferir("voltar no modo linha: < refaz a pergunta anterior, que fica com a nova resposta",
             r == {"modelo.claude.leve": "sonnet", "modelo.claude.principal": "claude-sonnet-5-5"}
             and any("< volta" in l for l in linhas) and any("Enter aceita: opus" in l for l in linhas))
    r, linhas = rodar([MODELO_PRINCIPAL], "claude-sonnet-5-5\n")
    conferir("modelo: o id claude-... vale", r == {"modelo.claude.principal": "claude-sonnet-5-5"})
    r, linhas = rodar([MODELO_PRINCIPAL], "\n")
    conferir("modelo: sem padrão, o Enter decide depois",
             r == {} and any("Enter decide depois" in l for l in linhas))

    r, linhas = rodar([MODELO_PRINCIPAL], "sonet\nclaude-sonnet-5-5\n")
    conferir("modelo: a resposta que não vale (erro de digitação) repete com as válidas",
             r == {"modelo.claude.principal": "claude-sonnet-5-5"}
             and sum(1 for l in linhas if "› [" in l) == 2
             and any("Opções válidas: haiku, sonnet, opus" in l for l in linhas))

    r, linhas = rodar([MODELO_OC], "google/gemini-x\n")
    conferir("modelo do opencode: o id da lista vale", r == {"modelo.opencode.principal": "google/gemini-x"})
    conferir("modelo do opencode: a dica não lista os modelos",
             any("› [um id de `opencode models`, Enter decide depois]" in l for l in linhas)
             and not any("gemini-x," in l for l in linhas))
    r, linhas = rodar([MODELO_OC], "google/outro\ngoogle/gemini-mini\n")
    conferir("modelo do opencode: id fora da lista repete dizendo quantos existem, o da lista vale",
             r == {"modelo.opencode.principal": "google/gemini-mini"}
             and any("Opções válidas: um id de opencode models — 2 nesta máquina" in l for l in linhas))

    sem_lista = respostas.item_modelo("opencode", "leve", None)
    r, linhas = rodar([sem_lista], "qualquer\n\n")
    conferir("modelo do opencode sem lista: nada é válido e o Enter decide depois",
             r == {} and any("Opções válidas: nenhum modelo: o OpenCode não está configurado" in l
                             for l in linhas))

    # --- inválida repete ---
    r, linhas = rodar([IGNORAR], "x\ntime\n")
    conferir("inválida: repete com as opções válidas",
             any("Opções válidas" in l for l in linhas) and r == {"ignorar": "time"}
             and sum(1 for l in linhas if "› [" in l) == 2)

    # --- consentimento segue para a próxima ---
    r, _ = rodar([IGNORAR, SIMNAO], "\n\n")
    conferir("consentimento pendente segue para a próxima pergunta",
             r == {"trava": True})

    # --- fim da entrada interrompe ---
    try:
        rodar([SIMNAO], "")
        interrompeu = False
    except KeyboardInterrupt:
        interrompeu = True
    conferir("fim da entrada levanta KeyboardInterrupt", interrompeu)

    # --- a linha gigante não volta: uma ajuda longa envolve ---
    respostas.TEXTOS["pergunta.teste"] = {
        "titulo": "Título de teste",
        "ajuda": [" ".join("palavra%d" % n for n in range(30))]}
    longo = respostas.item("pergunta.teste", "escolha", None, True, ["sim", "nao"])
    _, linhas = rodar([longo], "sim\n")
    conferir("ajuda longa: nenhuma linha passa de 80", all(len(l) <= 80 for l in linhas))
    conferir("ajuda longa: sem quebrar palavra",
             all(l.strip().split()[0].startswith("palavra") for l in linhas
                 if l.startswith("      ") and "›" not in l))
    conferir("ajuda longa: as continuações alinham",
             all(l.startswith("      ") for l in linhas if l.strip().startswith("palavra")))
    del respostas.TEXTOS["pergunta.teste"]

    # --- o fluxo pelo resolver numera (n/total) ---
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".")
    import tempfile
    import subprocess
    tmp = tempfile.mkdtemp(prefix="perguntas-")
    proj = os.path.join(tmp, "p")
    os.makedirs(os.path.join(proj, ".claude"))
    subprocess.run(["git", "-C", proj, "init", "-q"], capture_output=True)
    capturadas = []

    def falso(itens):
        capturadas.extend(itens)
        if all(i["chave"] == "runtimes" for i in itens):
            return {"runtimes": ["claude"]}  # a primeira chamada responde; a segunda fica vazia
        return {}

    manifesto = {"opcionais": {"custo": {"padrao": True, "decide": "usuario", "descricao": "custo"},
                               "rodape": {"padrao": True, "decide": "usuario",
                                          "descricao": "rodape"},
                               "release": {"padrao": "sinal", "decide": "usuario",
                                           "descricao": "release"}}}
    args = {"etapas": ["ignorar", "maquina", "trava"], "runtimes": None, "opcionais": {},
            "ignorar": None, "trava": None, "anterior": None}
    respostas.resolver(proj, manifesto, args, perguntar=falso)
    # O Claude Code se detecta pelo CLAUDE.md da raiz ou por arquivo sob .claude/ que nao seja de sinal runtime
    # (a trava, o settings.json) nem artefato dela; .claude/ vazio, ou so com as copias runtime, nao e Claude
    rt = {"pecas": [{"destino": ".claude/hooks/safety-net.sh", "sinal": "runtime"}],
          "instancias": [{"destino": ".claude/settings.json", "sinal": "runtime"}]}
    conferir("detectados: .claude/ vazio nao e Claude", respostas.detectados(proj, rt) == [])
    for rel in (".claude/hooks/safety-net.sh", ".claude/settings.json", ".claude/hooks/safety-net.log",
                ".claude/hooks/__pycache__/x.pyc"):
        os.makedirs(os.path.dirname(os.path.join(proj, rel)), exist_ok=True)
        open(os.path.join(proj, rel), "w").close()
    conferir("detectados: so as copias runtime e os artefatos dela nao sao Claude", respostas.detectados(proj, rt) == [])
    os.makedirs(os.path.join(proj, ".claude/commands"))
    open(os.path.join(proj, ".claude/commands/deploy.md"), "w").close()
    conferir("detectados: arquivo do time sob .claude/ sem marca do kit e Claude", respostas.detectados(proj, rt) == ["claude"])
    passos = [i.get("passo") for i in capturadas if i["tipo"] != "destinos"]  # o destinos não tem passo
    conferir("resolver: a de agentes sai sem total, e as outras de (2/5) a (5/5)",
             passos == [(1, None), (2, 5), (3, 5), (4, 5), (5, 5)])

    # Os modelos do OpenCode no seletor: agrupados pelo provedor, com o nome curto no rótulo e o id
    # inteiro na resposta; "decidir depois" fica com qualquer filtro
    ops = perguntas._opcoes_terminal(respostas.item_modelo(
        "opencode", "principal", ["openai/gpt-5", "google/gemini-x", "openai/gpt-4o", "google/gemini-mini"]))
    conferir("opencode no seletor: agrupado por provedor, rótulo curto e id inteiro na resposta",
             [o.get("grupo") for o in ops[1:]] == ["google", "google", "openai", "openai"]
             and ops[1]["rotulo"] == "gemini-x" and ops[1]["resposta"] == "google/gemini-x"
             and ops[0]["valor"] == "pendente" and ops[0].get("fixa"))

    # O opencode models é um subprocesso lento: só roda depois da resposta de agentes, e só com o
    # OpenCode escolhido
    listagens, perguntas_feitas = [], []
    original = respostas.modelos_mod.listar_opencode

    def lista_falsa(proj):
        listagens.append(len(perguntas_feitas))
        return ["google/gemini-x"]

    def responde(rts):
        def falso_rts(itens):
            perguntas_feitas.append([i["chave"] for i in itens])
            return {"runtimes": rts} if itens[0]["chave"] == "runtimes" else {}
        return falso_rts

    args_mod = dict(args, etapas=["maquina", "modelos"])
    vazio = os.path.join(tmp, "vazio")  # nada detectado: antes, o total contava o OpenCode e listava
    os.makedirs(vazio)
    respostas.modelos_mod.listar_opencode = lista_falsa
    try:
        respostas.resolver(vazio, manifesto, args_mod, perguntar=responde(["claude"]))
        so_claude = list(listagens)
        del listagens[:], perguntas_feitas[:]
        respostas.resolver(vazio, manifesto, args_mod, perguntar=responde(["opencode"]))
    finally:
        respostas.modelos_mod.listar_opencode = original
    conferir("só Claude escolhido: o opencode models não roda", so_claude == [])
    conferir("OpenCode escolhido: a lista sai depois da pergunta de agentes, e uma vez só",
             listagens == [1] and perguntas_feitas[0] == ["runtimes"])
    conferir("resolver: runtimes abre e trava fecha",
             capturadas[0]["chave"] == "runtimes" and capturadas[-1]["chave"] == "trava")
    conferir("resolver: versionar vem antes de ignorar, com as quatro escolhas",
             [i["chave"] for i in capturadas[2:4]] == ["versionar", "ignorar"]
             and capturadas[2]["opcoes"] == ["nenhum", "spec", "docs", "ambos"]
             and capturadas[2]["tipo"] == "escolha")
    conferir("resolver: módulos reúnem custo, rodapé e release",
             capturadas[1]["chave"] == "modulos"
             and capturadas[1]["opcoes"] == ["custo", "rodape", "release"])

    # --- o seletor começa na resposta anterior, e no consentimento sem padrão, em "deixar pendente" ---
    opcs = [{"valor": v} for v in ["pendente", "nenhum", "spec", "docs", "ambos"]]
    it_docs = respostas.item("versionar", "escolha", "docs", True, ["nenhum", "spec", "docs", "ambos"])
    conferir("indice: escolha com padrão começa na resposta anterior",
             perguntas._indice_padrao(it_docs, opcs) == 3)
    it_vazio = respostas.item("versionar", "escolha", None, True, ["nenhum", "spec", "docs", "ambos"])
    conferir("indice: sem padrão começa em deixar pendente", perguntas._indice_padrao(it_vazio, opcs) == 0)
    it_trava = respostas.item("trava", "simnao", False, True)
    conferir("indice: consentimento com padrão falso começa em nao, não em deixar pendente",
             perguntas._indice_padrao(it_trava, [{"valor": "pendente"}, {"valor": "sim"}, {"valor": "nao"}]) == 2)
    it_mod = respostas.item_modelo("claude", "leve", None, "haiku")
    ops_mod = perguntas._opcoes_terminal(it_mod)
    conferir("modelo: o seletor começa no padrão e oferece deixar pendente",
             [o["valor"] for o in ops_mod] == ["pendente", "haiku", "sonnet", "opus", "fable"]
             and perguntas._indice_padrao(it_mod, ops_mod) == 1
             and ops_mod[1]["dica"] == "leve")
    conferir("modelo: o seletor diz, ao lado do fable, que depende do plano e que o kit usa o opus; a ajuda também",
             ops_mod[-1]["valor"] == "fable" and "depende do plano" in ops_mod[-1]["dica"]
             and "opus" in ops_mod[-1]["dica"] and respostas.AJUDA_FABLE in it_mod["ajuda"]
             and not any("fable" in str(v) for v in respostas.PADRAO_MODELO["claude"].values())
             and "fable" not in respostas.RECOMENDADO_MODELO["claude"].values())
    conferir("modelo do opencode: sem a ajuda do fable",
             respostas.AJUDA_FABLE not in respostas.item_modelo("opencode", "leve", ["a/b"])["ajuda"])
    it_mod_sem = respostas.item_modelo("claude", "principal", None)
    ops_sem = perguntas._opcoes_terminal(it_mod_sem)
    conferir("modelo sem padrão: o seletor começa em deixar pendente",
             perguntas._indice_padrao(it_mod_sem, ops_sem) == 0)
    it_oc = respostas.item_modelo("opencode", "principal", ["google/gemini-mini", "google/gemini-x"])
    conferir("modelo do opencode: as opções do seletor são a lista da máquina",
             [o["valor"] for o in perguntas._opcoes_terminal(it_oc)]
             == ["pendente", "google/gemini-mini", "google/gemini-x"])

    # --- o caminho com setas, em pty ---
    codigo, resultado, saida = cena_pty("runtimes", b" \r")
    conferir("pty runtimes: espaço desmarca o primeiro e Enter devolve só o segundo",
             codigo == 0 and json.loads(resultado) == {"runtimes": ["opencode"]}
             and "◇" in saida and "◆" in saida)

    codigo, resultado, saida = cena_pty("simnao", b"\r")
    conferir("pty sim/não: Enter aceita o padrão mostrado",
             codigo == 0 and json.loads(resultado) == {"trava": True})

    codigo, resultado, saida = cena_pty("ignorar", b"\x1b[B\x1b[B\r")
    conferir("pty escolha: duas setas chegam em time, com a ajuda na tela",
             codigo == 0 and json.loads(resultado) == {"ignorar": "time"}
             and "ninguém mais é afetado" in saida and "muda o .gitignore" in saida)

    codigo, resultado, saida = cena_pty("trava", b"\x1b[B\x1b[A\r")
    conferir("pty consentimento: seta para sim, Enter devolve verdadeiro, com a ajuda",
             codigo == 0 and json.loads(resultado) == {"trava": True}
             and "barra dois enganos" in saida and "nenhum commit é conferido" in saida)

    codigo, resultado, saida = cena_pty("modulos", b" \r")
    conferir("pty módulos: espaço desmarca o custo e Enter devolve o rodapé",
             codigo == 0 and json.loads(resultado) == {"modulos": ["rodape"]}
             and "rodapé" in saida)

    # --- o fluxo do terminal: a entrada, o recomendado e a tela do git ---
    recomendado = {"modulos": ["custo", "rodape"], "modelo.claude.principal": "opus",
                   "modelo.claude.leve": "haiku", "modelo.claude.pleno": "sonnet",
                   "versionar": "spec", "ignorar": "maquina", "trava": True}
    codigo, resultado, saida = cena_pty("tela", b"\r")
    conferir("tela: Enter na entrada responde o recomendado, git incluído, e a prévia diz o que ele faz",
             codigo == 0 and json.loads(resultado) == recomendado and "O recomendado faz isto:" in saida
             and "forte opus · médio sonnet · leve haiku" in saida and "OpenCode" not in saida)
    conferir("tela: a opção Recomendado diz que usa os padrões, sem mais perguntas, e não promete um Enter",
             "usa os padrões, sem mais perguntas" in saida and "pronto num Enter" not in saida)
    conferir("tela: o sim marcado na trava do recomendado é o do recomendado do git",
             recomendado["trava"] is respostas.RECOMENDADO_GIT["trava"]
             and perguntas._recomendado(None, [], [respostas.item("trava", "simnao", None, True)])["trava"]
             is respostas.RECOMENDADO_GIT["trava"])
    sem_par = {k: v for k, v in recomendado.items() if k not in ("ignorar", "versionar")}
    codigo, resultado, saida = cena_pty_passos("tela", [("Como você quer instalar?", b"\x1b[B\r"),
                                                        ("Quais extras", b"\r"),
                                                        ("Modelos do Claude Code", b"\r"),
                                                        ("Onde fica o ambiente de IA deste projeto?", b"\x1b[B\r"),
                                                        ("Ligar a trava", b"\r")])
    conferir("tela: personalizar abre a pergunta do ambiente, e ↓ troca o atalho (o recomendado marcado é a spec)",
             codigo == 0 and json.loads(resultado) == dict(sem_par, destinos=D.ATALHOS["maquina"]))
    codigo, resultado, saida = cena_pty_passos("tela", [("Como você quer instalar?", b"\x1b[B\r"),
                                                        ("Quais extras", b"\r"),
                                                        ("Modelos do Claude Code", b"\r"),
                                                        ("Onde fica o ambiente de IA deste projeto?", b"\x1b[B\x1b[B\x1b[B\r"),
                                                        ("as instruções", b"\x1b[B\x1b[D\r"),
                                                        ("Ligar a trava", b"\r")])
    conferir("tela: o personalizado abre um destino por grupo, e ← põe os planos no projeto",
             codigo == 0 and json.loads(resultado) == dict(sem_par, destinos=dict(D.ATALHOS["spec"], planos=D.PROJETO)))

    codigo, resultado, saida = cena_pty("tela-oc", b"\r")
    conferir("tela com o OpenCode: o recomendado termina na entrada, sem tela de modelo do OpenCode, e diz que "
             "ele usa o modelo que a pessoa já usa",
             codigo == 0 and json.loads(resultado) == recomendado
             and "modelo.opencode.principal" not in resultado and "no OpenCode?" not in saida
             and "OpenCode: o modelo que você já usa" in saida)
    codigo, resultado, saida = cena_pty_passos("tela-oc", [("Como você quer instalar?", b"\x1b[B\r"),
                                                           ("Quais extras", b"\r"),
                                                           ("Modelos do Claude Code", b"\r"),
                                                           ("modelo médio no OpenCode", b"\x1b[B\r"),
                                                           ("Onde fica o ambiente de IA deste projeto?",
                                                            b"\x1b[B\x1b[B\x1b[B\x1b[B\r"),
                                                           ("Ligar a trava", b"\r")])
    conferir("tela com o OpenCode: o personalizar segue com a tela do modelo do OpenCode e a resposta vale",
             codigo == 0 and json.loads(resultado).get("modelo.opencode.principal") == "google/x"
             and not {"ignorar", "versionar", "destinos"} & set(json.loads(resultado)))
    codigo, resultado, saida = cena_pty_passos("tela-oc", [("Como você quer instalar?", b"\x1b[B\r"),
                                                           ("Quais extras", b"\r"),
                                                           ("Modelos do Claude Code", b"\r"),
                                                           ("modelo médio no OpenCode", b"\x1b[B\r"),
                                                           ("Onde fica o ambiente de IA deste projeto?", b"\x1b[D"),
                                                           ("modelo médio no OpenCode", b"\x1b[D"),
                                                           ("Modelos do Claude Code", b"\x7f"),  # no formulário, ← troca o modelo: ⌫ volta
                                                           ("Quais extras", b"\x1b[D"),
                                                           ("Como você quer instalar?", b"\x1b[A\r")])
    conferir("tela com o OpenCode: voltar do personalizar ao recomendado não leva a resposta do OpenCode junto",
             codigo == 0 and json.loads(resultado) == recomendado)

    # sem terminal o item destinos não é perguntado: quem responde é a linha legada, e o resultado não o traz
    resp, linhas = rodar([respostas.item("versionar", "escolha", None, True, list(respostas.VERSIONAR)),
                          IGNORAR, item_destinos.item()], "spec\nmaquina\n")
    conferir("modo linha: o item destinos não é perguntado, e a resposta é a do par legado",
             resp == {"versionar": "spec", "ignorar": "maquina"} and not any("Onde fica" in l for l in linhas))
    padrao_gravado = item_destinos.item(D.ATALHOS["maquina"])
    conferir("o item destinos: título e prévia do AC-2104, tipo destinos e o gravado como padrão",
             padrao_gravado["tipo"] == "destinos" and padrao_gravado["padrao"] == D.ATALHOS["maquina"]
             and padrao_gravado["titulo"] == "Onde fica o ambiente de IA deste projeto?"
             and all(item_destinos.PREVIA[n] for n in D.ATALHOS))
    aparte = " ".join(item_destinos.PREVIA["aparte"] + [item_destinos.DICA["aparte"]])
    conferir("o 4 (aparte): a prévia e a dica dizem em português simples que começa aqui e de que commits fala",
             "Os commits do projeto não levam nada do ambiente" in aparte and "começa nesta máquina" in aparte
             and "ajuda a ligá-lo ao GitHub, GitLab ou outro servidor." in aparte
             and item_destinos.DICA["aparte"] == "o ambiente tem o próprio git, separado do código"
             and "saída de dado" not in aparte and "Dois devs" not in aparte)
    textos = [item_destinos.TITULO] + item_destinos.AJUDA + list(item_destinos.DICA.values())
    textos += [t for linhas in item_destinos.PREVIA.values() for t in linhas] + list(perguntas._efeitos_git().values())
    textos += perguntas._previa_recomendado(None, [], [respostas.item_modelo("opencode", "leve", ["a/b"])], [], {},
                                            io.StringIO())
    frases = [f for t in textos for f in re.split(r"(?<=[.!?])\s+", t)]
    conferir("as perguntas e as opções de ambiente e git: nenhuma frase passa de 25 palavras",
             all(len(f.split()) <= 25 for f in frases))
    conferir("o texto da trava e o da prévia do ambiente não trazem o nome interno solto",
             all(t not in " ".join(textos).replace("(git config core.hooksPath)", "").replace("(spec/_fontes/kit.json)", "")
                 for t in ("kit.json", "hooksPath", "Frentes com outro dev")))

    # os textos das perguntas cabem em 80 colunas e dizem o que cada opção faz
    with open(os.path.join(AQUI, "maquina.json"), encoding="utf-8") as f:
        catalogo = json.load(f)["opcionais"]
    extras = ["custo", "rodape", "release"]
    modulos = respostas.item("modulos", "modulos", extras, opcoes=extras,
                             rotulos={"custo": "custo", "rodape": "rodapé", "release": "commits"},
                             dicas={k: catalogo[k]["descricao"] for k in extras})
    tela = terminal._linhas(modulos["titulo"], perguntas._opcoes_terminal(modulos), 0, set(extras), True, "", 80,
                            io.StringIO())
    conferir("extras: em 80 colunas a explicação dos três sai inteira, sem corte",
             not any("…" in l for l in tela)
             and all(any(catalogo[k]["descricao"] in l for l in tela) for k in extras))
    git_todo = [respostas.item(c, "escolha", None, True, ["x"]) for c in ("versionar", "ignorar")]
    git_todo.append(respostas.item("trava", "simnao", None, True))

    def cartao(mods_extras, git_lote):
        return perguntas._previa_recomendado({"padrao": mods_extras}, [], [], git_lote,
                                             {"modulos": mods_extras}, io.StringIO())[1:]
    conferir("cartão do Recomendado: diz o que os extras e o git fazem, em linhas de até 74",
             cartao(["custo", "rodape"], git_todo) == [
                 "extras    custo e rodapé: mostram quanto cada conversa gasta",
                 "git       a spec/, com as regras do projeto, vai ao git",
                 "          o resto do ambiente de IA fica só nesta máquina",
                 "          a trava de commit barra arquivo da IA e código sem a spec/"]
             and all(len(l) <= 74 for l in cartao(extras, git_todo)))
    conferir("cartão do Recomendado: cada linha só sai quando o lote pergunta o assunto",
             cartao(["release"], git_todo[2:]) == [
                 "extras    commits: confere a mensagem do commit e a versão",
                 "git       a trava de commit barra arquivo da IA e código sem a spec/"])
    conferir("OpenCode: decidir depois diz que segue com o modelo que a pessoa já usa",
             perguntas._opcoes_terminal(respostas.item_modelo("opencode", "leve", ["a/b"]))[0].get("dica")
             == "segue com o modelo que você já usa"
             and "dica" not in perguntas._opcoes_terminal(respostas.item_modelo("claude", "leve", None))[0])
    for runtime in ("claude", "opencode"):
        it = respostas.item_modelo(runtime, "leve", ["a/b"], "a/b" if runtime == "opencode" else "haiku")
        it["gravado"] = True
        conferir("%s com modelo gravado: decidir depois diz que fica como está" % runtime,
                 perguntas._opcoes_terminal(it)[0]["dica"] == "fica como está")
    trava = respostas.item("trava", "simnao", None, True)
    opcoes = perguntas._opcoes_terminal(trava)
    conferir("trava: sim, não e decidir depois, com o cursor no sim e cada uma com a sua dica",
             trava["titulo"] == "Ligar a trava de commit?" and perguntas._indice_padrao(trava, opcoes) == 0
             and [(o["valor"], o["dica"]) for o in opcoes]
             == [("sim", "recomendado"), ("nao", "nenhum commit é conferido"),
                 ("pendente", "o instalar pergunta de novo na próxima vez")])
    conferir("trava no modo linha: Enter continua sem ligar", rodar([trava], "\n")[0] == {})

    codigo, resultado, saida = cena_pty("modelo", b"\x1b[B\x1b[B\r",
                                        primeiro="Qual é o modelo".encode())
    conferir("pty modelo: é seletor, e as setas escolhem o alias",
             codigo == 0 and json.loads(resultado) == {"modelo.claude.principal": "sonnet"}
             and "◇" in saida and "decidir depois" in saida
             and "haiku" in saida and "sonnet" in saida and "opus" in saida
             and "◆" in saida)

    # --- mutação: voltar à linha gigante ---
    caminho = os.path.join(AQUI, "instalador", "perguntas.py")
    original = open(caminho, encoding="utf-8").read()
    mutado = original.replace(
        '    saida.write(ui.destaque(passo + item["titulo"], saida, saida) + "\\n")\n'
        '    colunas = ui.largura(saida)\n'
        '    for linha in item.get("ajuda", []):\n'
        '        for continua in ui.envolver(linha, largura=colunas - 6):\n'
        '            saida.write(ui.fraco("      " + continua, saida, saida) + "\\n")\n',
        '    saida.write(ui.destaque(passo + item["titulo"] + " [" + _dica(item) + "]: ",\n'
        '                           saida, saida))\n')
    # só na memória: o arquivo do kit mudado por um instante muda a versão que os outros testes leem dele
    antes = os.stat(caminho).st_mtime_ns
    try:
        exec(compile(mutado, caminho, "exec"), vars(perguntas))
        _, linhas = rodar([IGNORAR], "maquina\n")
        conferir("mutação: a linha única deixa o teste vermelho",
                 not any(l.startswith("      São as pastas") for l in linhas)
                 and any("configuração da IA fora do git" in l and "[" in l for l in linhas))
    finally:
        importlib.reload(perguntas)
        _, linhas = rodar([IGNORAR], "maquina\n")
        conferir("mutação desfeita: o bloco volta ao verde",
                 all(len(l) <= 80 for l in linhas))
    conferir("a mutação não escreve no arquivo do kit", os.stat(caminho).st_mtime_ns == antes)

    print("perguntas: %d falha(s)   (%d ok)" % (len(FALHAS), len(RESULTADOS) - len(FALHAS)))
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
