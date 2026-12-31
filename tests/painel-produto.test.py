#!/usr/bin/env python3
"""Prova o produto que o painel lê da spec: a direção, as perguntas abertas, as regras, o glossário, as suposições em
aberto e as funcionalidades. Com a spec preenchida, sai o conteúdo; com os modelos crus de pecas/spec/templates, nada
disso aparece como conteúdo; o que não deu para ler vai a limites, e o que ainda não existe a tela diz que não há, com o
que fazer. Uso: python3 tests/painel-produto.test.py
"""
import os
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, "tests", "painel")]
import banca  # noqa: E402
from instalador.painel import contrato, frases, produto, terminal  # noqa: E402
from instalador.painel import plano as painel_plano  # noqa: E402
from instalador.painel.desenho import telas  # noqa: E402
from instalador.painel.git import Repo  # noqa: E402

MODELOS = os.path.join(RAIZ, "pecas", "spec", "templates")
ARQUIVOS = ("produto.md", "regras.md", "estado.md", "glossario.md")
FALHAS = []
TOTAL = 0

PREENCHIDO = {
    "produto.md": "# Produto: Painel do projeto\n\n## Em uma frase\n\nMostra o trabalho de quem conduz agentes.\n",
    "regras.md": "# Regras invioláveis\n\n---\n\n## R-001 — Não apagar dado\n\nNão apagar o histórico.\n\n"
                 "**Por quê:** perde a história do projeto.\n\n---\n\n## R-002 — Não usar `<comum>` no texto\n\n"
                 "Nenhum texto da tela leva a marca de código.\n\n---\n",
    "estado.md": "# Estado atual\n\n## Direção atual\n\nPainel no computador, etapa 2, com `<comum>` e o HTML <div> "
                 "na tela.\n\n| Tema | Situação |\n|---|---|\n| Painel | em execução |\n\n## Lacunas abertas\n\n"
                 "### Q-001 — Qual o prazo da entrega 2?\n\n**Status:** aberta\n\nDetalhe da pergunta.\n\n"
                 "### Q-002 — Já foi decidido?\n\n**Status:** respondida\n\nSim.\n\n## Restrições de processo\n\n"
                 "Não mexer na pasta de outro setor.\n\n## Suposições em aberto\n\n| ID | Suposição | Status | "
                 "Resolução |\n|---|---|---|---|\n| ASM-001 | O servidor já existe | aberta | |\n| ASM-002 | O CI "
                 "roda em três núcleos | confirmada | |\n",
    "glossario.md": "# Glossário\n\n| Termo | Significa |\n|---|---|\n| Retrato | A forma do que o painel lê |\n",
    "features/F-busca.md": "# Feature: Busca por nome\n\n> status: em-implementacao\n\n## Contexto\n\nAcha o produto mesmo "
                           "sem acento e com o nome pela metade.\n\n## Fora de escopo\n\nNada além da busca.\n",
    "features/F-catalogo.md": "# Feature: Catálogo com fotos\n\n> status: pronta\n\n## Contexto\n\nProdutos por categoria, "
                              "com foto e preço.\n\n## Fora de escopo\n\nNada.\n",
}


def conferir(nome, ok, detalhe=""):
    global TOTAL
    TOTAL += 1
    if not ok:
        FALHAS.append(nome)
        print("FALHA  %s%s" % (nome, " | %s" % (detalhe,) if detalhe else ""))


def lido(arquivos):
    """Lê o produto de uma pasta de projeto com a spec dada: {caminho na spec: texto}, ou None para não criar a spec.
    Devolve (produto, limites, se algum limite mostra a pasta desta máquina)."""
    with tempfile.TemporaryDirectory() as tmp:
        if arquivos is not None:
            pasta = os.path.join(tmp, "spec")
            os.makedirs(pasta)
            for nome, dado in arquivos.items():
                caminho = os.path.join(pasta, nome)
                os.makedirs(os.path.dirname(caminho), exist_ok=True)
                with open(caminho, "wb") as f:
                    f.write(dado if isinstance(dado, bytes) else dado.encode("utf-8"))
        pr, limites = produto.ler(contrato.Lugar(tmp))
        vaza = any(tmp in "%s %s" % (x["onde"], x["texto"]) for x in limites)
    return pr, limites, vaza


def conforme(pr):
    """O pedaço, posto num Retrato vazio, passa no conferir."""
    retrato = contrato.vazio()
    retrato["produto"] = pr
    return contrato.conferir(retrato)


def nas_telas(pr, limites, kit="1.0.0"):
    """(a frase do que falta, a tela Produto do README, a do terminal), com o texto corrido."""
    retrato = contrato.vazio()
    retrato.update(produto=pr, limites=limites)
    retrato["projeto"]["kit"] = kit
    paginas = [telas.desenhar(retrato)["telas/produto.md"].replace("\u2060", ""), terminal.tela("produto", retrato)]
    return [frases.falta_na_spec(retrato)] + [" ".join(p.replace("\xa0", " ").split()) for p in paginas]


def modelo_cru(nome):
    with open(os.path.join(MODELOS, nome), encoding="utf-8") as f:
        return f.read()


def documento(pr, ident):
    return next(d for d in pr["documentos"] if d["id"] == ident)


def caso_preenchido():
    pr, limites, vaza = lido(PREENCHIDO)
    estado = pr["estado"]
    conferir("a direção sai do modelo preenchido", estado["direcao"] == "Painel no computador, etapa 2, com `<comum>` e "
             "o HTML <div> na tela. Painel · em execução", repr(estado["direcao"]))
    conferir("a pergunta aberta sai, a fechada não", estado["perguntas"] == [
        {"id": "Q-001", "texto": "Qual o prazo da entrega 2?", "desde": "", "aberta": True}], repr(estado["perguntas"]))
    conferir("as regras saem com o porquê", [(r["id"], r["titulo"], r["porque"]) for r in pr["regras"]] == [
        ("R-001", "Não apagar dado", "perde a história do projeto."),
        ("R-002", "Não usar `<comum>` no texto", "")], repr(pr["regras"]))
    conferir("as funcionalidades saem com o estado do contrato e o arquivo", pr["funcionalidades"] == [
        {"id": "F-busca", "titulo": "Busca por nome", "estado": "em execução",
         "resumo": "Acha o produto mesmo sem acento e com o nome pela metade.", "arquivo": "spec/features/F-busca.md"},
        {"id": "F-catalogo", "titulo": "Catálogo com fotos", "estado": "aprovado",
         "resumo": "Produtos por categoria, com foto e preço.", "arquivo": "spec/features/F-catalogo.md"}],
        repr(pr["funcionalidades"]))
    conferir("o glossário sai", pr["glossario"] == [{"termo": "Retrato", "significado": "A forma do que o painel lê"}])
    conferir("a restrição de processo sai", estado["restricoes"] == "Não mexer na pasta de outro setor.")
    conferir("a suposição em aberto sai, a confirmada não",
             estado["suposicoes"] == [{"id": "ASM-001", "texto": "O servidor já existe"}], repr(estado["suposicoes"]))
    conferir("o estado diz de que arquivo veio", estado["arquivo"] == "spec/estado.md")
    conferir("o documento do produto traz o título e o arquivo, sem git",
             (documento(pr, "produto")["titulo"], documento(pr, "produto")["arquivo"], documento(pr, "produto")["mudouEm"])
             == ("Produto: Painel do projeto", "spec/produto.md", ""), repr(documento(pr, "produto")))
    conferir("a spec preenchida não deixa limite", limites == [], repr(limites))
    conferir("o produto preenchido passa no conferir", conforme(pr) == [], conforme(pr))
    conferir("nenhum limite mostra a pasta desta máquina", not vaza)


def caso_modelo_cru():
    cru = {nome: modelo_cru(nome) for nome in ARQUIVOS}
    cru["features/feature.md"] = modelo_cru("feature.md")
    pr, limites, _ = lido(cru)
    estado = pr["estado"]
    conferir("o modelo cru não tem direção", estado["direcao"] == "", repr(estado["direcao"]))
    conferir("o modelo cru não tem pergunta", estado["perguntas"] == [], repr(estado["perguntas"]))
    conferir("o modelo cru não tem regra", pr["regras"] == [], repr(pr["regras"]))
    conferir("o modelo cru não tem termo", pr["glossario"] == [], repr(pr["glossario"]))
    conferir("o modelo cru não tem funcionalidade", pr["funcionalidades"] == [], repr(pr["funcionalidades"]))
    conferir("o modelo cru não tem restrição nem suposição",
             estado["restricoes"] == "" and estado["suposicoes"] == [])
    conferir("o modelo cru passa no conferir", conforme(pr) == [], conforme(pr))
    conferir("o título do modelo cru cai no nome do arquivo", documento(pr, "produto")["titulo"] == "produto",
             repr(documento(pr, "produto")["titulo"]))


def caso_pergunta_com_marcador():
    """Reprova a versão que mostra `<A pergunta, como pergunta>` como pergunta: o modelo com a linha de status
    trocada por "aberta" continua sem pergunta, porque o título ainda é o marcador."""
    antes = "**Status:** aberta / respondida."
    conferir("o modelo traz a linha de status a trocar", antes in modelo_cru("estado.md"))
    cru = modelo_cru("estado.md").replace(antes, "**Status:** aberta")
    pr, _, _ = lido({"estado.md": cru})
    conferir("o título com marcador não vira pergunta aberta", pr["estado"]["perguntas"] == [],
             repr(pr["estado"]["perguntas"]))
    conferir("nenhuma pergunta mostra o marcador",
             not any("<" in p["texto"] for p in pr["estado"]["perguntas"]))


def caso_marcador():
    marca = produto.MARCADOR.search
    conferir("<...> é marcador", marca("Branch: `<...>`") is not None)
    conferir("frase em maiúscula entre <> é marcador", marca("## R-001 — <Título curto e imperativo>") is not None)
    conferir("palavra em maiúscula entre <> sem espaço é marcador", marca("## R-002 — <Título>") is not None)
    conferir("texto em minúscula com espaço entre <> é marcador", marca("# Feature: <título legível>") is not None)
    conferir("código entre crases não é marcador", marca("use `<comum>` aqui") is None)
    conferir("tipo genérico em crase não é marcador", marca("o tipo `Array<T>` aceita") is None)
    conferir("tag de HTML em minúscula não é marcador", marca("o <div> da tela") is None)
    conferir("tipo genérico sem crase não é marcador", marca("a lista é List<Pedido>") is None)
    conferir("componente citado na frase não é marcador", marca("## R-003 — Usar o <Button>") is None)
    conferir("tag de HTML com atributo não é marcador", marca('o <div class="x"> da tela') is None)
    conferir("frase em crase com maiúscula não é marcador", marca("o `<Nome do sistema>` do código") is None)


def caso_estado_funcionalidade():
    arquivos = {"features/F-%s.md" % s: "# Feature: Item %s\n\n> status: %s\n\n## Contexto\n\nTexto.\n" % (s, st)
                for s, st in (("a", "rascunho"), ("b", "pronta"), ("c", "em-implementacao"), ("d", "implementada"),
                              ("e", "em implementação"))}
    pr, limites, _ = lido(arquivos)
    estados = {f["id"]: f["estado"] for f in pr["funcionalidades"]}
    conferir("cada status do modelo vira a palavra do contrato", estados == {
        "F-a": "rascunho", "F-b": "aprovado", "F-c": "em execução", "F-d": "concluído", "F-e": ""}, repr(estados))
    conferir("status fora dos quatro vai a limites",
             {"onde": "spec/features/F-e.md", "texto": "o status não está entre os quatro valores"} in limites,
             repr(limites))
    conferir("as funcionalidades passam no conferir", conforme(pr) == [], conforme(pr))


PALAVRAS_DE_STATUS = ("proposto", "pronta", "aprovado", "em-implementacao", "concluido", "concluído", "concluída",
                      "implementada", "implementado", "arquivado", "arquivada", "absorvido", "substituído",
                      "substituido", "pendente", "rascunho", "aprovadp", "aprovado-ontem", "aprovados", "propsto",
                      "conclido", "arqivado", "Aprovado", "em execução", "")


def caso_situacao_de_palavra():
    """Para cada palavra de status, o --situacao do validador diz `sem` exatamente quando o painel não conhece a
    palavra (_estado_do_plano devolve vazio). Cada palavra tem a sua conferência, com ela no nome."""
    verificador = os.path.join(RAIZ, "pecas", "scripts", "verificar-plano.sh")
    with tempfile.TemporaryDirectory() as tmp:
        # Casa isolada: o validador não deve ler a configuração do dono.
        casa = os.path.join(tmp, "casa")
        os.makedirs(casa)
        config = os.path.join(tmp, "gitconfig")
        open(config, "w").close()
        ambiente = dict(os.environ, HOME=casa, GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1")
        plano = os.path.join(tmp, "p.md")
        for palavra in PALAVRAS_DE_STATUS:
            with open(plano, "w", encoding="utf-8") as f:
                f.write("# Feature: p\n\n> status: %s\n" % palavra)
            r = subprocess.run(["sh", verificador, "--situacao", plano], capture_output=True, env=ambiente)
            obtido = r.stdout.decode("utf-8", "replace").strip()
            painel = painel_plano._estado_do_plano(palavra, ["pendente"])
            conferir("situação sem exatamente quando o painel não conhece a palavra %r" % palavra,
                     (obtido == "sem") == (painel == ""), "validador %r, painel %r" % (obtido, painel))


def caso_spec_ausente():
    pr, limites, _ = lido(None)
    conferir("sem spec, o produto sai vazio", pr["documentos"] == [] and pr["regras"] == [], repr(pr))
    conferir("sem spec, nada vai a limites: o que não existe não é falha de leitura", limites == [], repr(limites))
    conferir("sem spec, o produto passa no conferir", conforme(pr) == [], conforme(pr))
    frase, readme, tela = nas_telas(pr, limites, kit="")
    esperada = ("Este projeto ainda não tem a descrição do produto, as regras, o estado do projeto e o glossário: para "
                "ter, rode npx @bsdesenv/prumo instalar.")
    conferir("sem spec, o README e o terminal dizem o que ainda não há e o que fazer",
             frase == esperada and esperada in readme and esperada in tela
             and "Não deu para ler" not in readme + tela and "Não há spec que se leia" not in readme + tela,
             (frase, readme, tela))


def caso_spec_parcial():
    pr, limites, _ = lido({"estado.md": PREENCHIDO["estado.md"]})
    conferir("o que falta da spec não vai a limites", limites == [], repr(limites))
    frase, readme, tela = nas_telas(pr, limites)
    esperada = ("Este projeto ainda não tem a descrição do produto, as regras e o glossário: para ter, escreva ao "
                "assistente “continue a instalação do prumo”.")
    conferir("sem a descrição do produto, a instalação não terminou, e é o que as duas telas pedem",
             frase == esperada and esperada in readme and esperada in tela, (frase, readme, tela))
    pr_so, limites_so, _ = lido({n: PREENCHIDO[n] for n in ("produto.md", "regras.md", "estado.md")})
    frase, readme, tela = nas_telas(pr_so, limites_so)
    esperada = "Este projeto ainda não tem o glossário: para ter, peça ao assistente que escreva."
    conferir("com a instalação feita, o que falta se pede ao assistente",
             frase == esperada and esperada in readme and esperada in tela, (frase, readme, tela))
    conferir("com a spec inteira, nada falta", nas_telas(*lido(PREENCHIDO)[:2])[0] == "")
    conferir("o que existe da spec sai mesmo assim", pr["estado"]["direcao"] != "" and pr["regras"] == [])
    conferir("a spec parcial passa no conferir", conforme(pr) == [], conforme(pr))


def caso_nao_le_texto():
    arquivos = dict(PREENCHIDO)
    arquivos["regras.md"] = b"\x00\x01\x02 binario"
    pr, limites, _ = lido(arquivos)
    conferir("arquivo binário não derruba a leitura, e vai a limites",
             {"onde": "spec/regras.md", "texto": "o arquivo não é texto"} in limites, repr(limites))
    conferir("arquivo binário não sai como regra", pr["regras"] == [])
    conferir("o resto da spec sai", pr["glossario"] != [])
    conferir("arquivo binário passa no conferir", conforme(pr) == [], conforme(pr))


def caso_pasta_no_lugar_do_arquivo():
    with tempfile.TemporaryDirectory() as tmp:
        spec = os.path.join(tmp, "spec")
        os.makedirs(os.path.join(spec, "regras.md"))
        os.symlink(os.path.join(tmp, "sumiu"), os.path.join(spec, "glossario.md"))
        pr, limites = produto.ler(contrato.Lugar(tmp))
    for nome, o_que in (("regras.md", "pasta no lugar do arquivo"), ("glossario.md", "link quebrado")):
        conferir(o_que + " vai a limites",
                 {"onde": "spec/" + nome, "texto": "não deu para abrir o arquivo"} in limites, repr(limites))
    conferir("o que não se lê não conta como o que falta", "regras" not in nas_telas(pr, limites)[0]
             and "glossário" not in nas_telas(pr, limites)[0], nas_telas(pr, limites)[0])
    conferir("pasta no lugar do arquivo passa no conferir", conforme(pr) == [], conforme(pr))


def caso_sem_permissao():
    """Reprova a versão que diz "ainda não tem" do que existe e não se deixa ler. Quem roda como root lê tudo: aí o
    arquivo sai como os outros, e também não falta."""
    for alvo, modo in (("regras.md", 0), ("", 0o000), ("", 0o444)):
        with tempfile.TemporaryDirectory() as tmp:
            spec = os.path.join(tmp, "spec")
            os.makedirs(spec)
            for nome in ARQUIVOS:
                with open(os.path.join(spec, nome), "w", encoding="utf-8") as f:
                    f.write(PREENCHIDO[nome])
            fechado = os.path.join(spec, alvo) if alvo else spec
            os.chmod(fechado, modo)
            try:
                pr, limites = produto.ler(contrato.Lugar(tmp))
            finally:
                os.chmod(fechado, 0o755)
        frase, readme, tela = nas_telas(pr, limites)
        lidos = os.geteuid() == 0
        conferir("sem permissão (%s %o) vai a Não deu para ler, e não ao que falta" % (alvo or "a pasta", modo),
                 frase == "" and (lidos or bool(limites) and "Não deu para ler" in readme
                                  and "Não deu para ler" in tela), (frase, limites))


def caso_spec_que_nao_e_pasta():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "spec"), "w", encoding="utf-8") as f:
            f.write("outra coisa\n")
        pr, limites = produto.ler(contrato.Lugar(tmp))
    conferir("outra coisa no lugar da pasta spec vai a limites, e não ao que falta",
             limites == [{"onde": "spec", "texto": "não deu para abrir a pasta"}] and nas_telas(pr, limites)[0] == "",
             (limites, nas_telas(pr, limites)[0]))


def caso_arquivo_de_fora():
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as fora:
        spec = os.path.join(tmp, "spec")
        os.makedirs(spec)
        alvo = os.path.join(fora, "regras.md")
        with open(alvo, "w", encoding="utf-8") as f:
            f.write(PREENCHIDO["regras.md"])
        os.symlink(alvo, os.path.join(spec, "regras.md"))
        pr, limites = produto.ler(contrato.Lugar(tmp))
        vaza = any(fora in "%s %s" % (x["onde"], x["texto"]) for x in limites)
    conferir("link para fora da pasta não é lido, e vai a limites",
             {"onde": "spec/regras.md", "texto": "o arquivo fica fora da pasta do projeto, e não é lido"} in limites,
             repr(limites))
    conferir("link para fora não traz regra", pr["regras"] == [])
    conferir("o limite de link não mostra a pasta de fora", not vaza)


def caso_quem_mudou():
    """Cada documento diz quando mudou e quem mudou, com uma chamada só de git log."""
    def mudancas(pr):
        return {d["id"]: (d["mudouEm"], d["mudouPor"]) for d in pr["documentos"]}

    with banca.Maquina() as m:
        p = m.projeto("loja", remoto=False, kit=False)
        for nome in ("produto.md", "regras.md"):
            p.escrever("spec/" + nome, PREENCHIDO[nome])
        p.git("add", "spec")
        p.git("commit", "-q", "-m", "docs(spec): primeira")
        p.escrever("spec/regras.md", PREENCHIDO["regras.md"] + "\nMais uma linha.\n")
        p.git("add", "spec")
        p.git("commit", "-q", "--date", "2026-12-01T10:00:00-03:00", "-m", "docs(spec): regras")
        p.escrever("spec/estado.md", PREENCHIDO["estado.md"])  # ainda fora do git
        primeira = contrato.hora(int(p.git("log", "--format=%at", "--", "spec/produto.md")))
        do_arquivo = contrato.hora(os.path.getmtime(os.path.join(p.pasta, "spec", "estado.md")))
        chamadas, rodar = [], Repo.rodar

        def contado(repo, *args, **mais):
            chamadas.append(args[0])
            return rodar(repo, *args, **mais)

        Repo.rodar = contado
        try:
            pr, _ = produto.ler(contrato.Lugar(p.pasta, onde={"spec": "projeto"}, projeto=Repo(p.pasta)))
        finally:
            Repo.rodar = rodar
        conferir("cada documento diz quando mudou e quem mudou, pelo git", mudancas(pr) == {
            "produto": (primeira, "Ana"), "regras": (contrato.hora("2026-12-01T10:00:00-03:00"), "Ana"),
            "estado": (do_arquivo, "")}, repr(mudancas(pr)))
        conferir("uma chamada só ao git para todos os documentos", chamadas == ["log"], repr(chamadas))
        conferir("as horas passam no conferir", conforme(pr) == [], conforme(pr))
        pr, _ = produto.ler(contrato.Lugar(p.pasta, onde={"spec": "maquina"}, projeto=Repo(p.pasta)))
        conferir("com a spec só na máquina, a hora é a do arquivo e o nome fica vazio",
                 mudancas(pr)["estado"] == (do_arquivo, "") and all(h and not quem for h, quem in mudancas(pr).values()),
                 repr(mudancas(pr)))


for caso in (caso_quem_mudou, caso_preenchido, caso_modelo_cru, caso_pergunta_com_marcador, caso_marcador, caso_estado_funcionalidade,
             caso_situacao_de_palavra, caso_spec_ausente, caso_spec_parcial, caso_nao_le_texto, caso_pasta_no_lugar_do_arquivo, caso_sem_permissao,
             caso_spec_que_nao_e_pasta, caso_arquivo_de_fora):
    caso()

print("painel-produto: %d passaram, %d falharam" % (TOTAL - len(FALHAS), len(FALHAS)))
sys.exit(1 if FALHAS else 0)
