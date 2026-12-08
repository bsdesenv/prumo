#!/usr/bin/env python3
"""Trava da aprovação: hook PreToolUse de Edit, Write e MultiEdit no Claude Code; no OpenCode, o plugin
safety-net.js a chama para edit, write e apply_patch.

Olha a escrita em plano de docs/plans ou spec/features que passa o cabeçalho a `status: aprovado`: monta o
conteúdo novo, roda o verificar-plano.sh com a conferência conjunta e, vermelho, sai 2 com as linhas FALHA.
AVISO não barra, e escrita que não muda o status para aprovado não chama o validador.

O apply_patch monta o arquivo que o patch deixa, com cada trecho aplicado como o apply_patch do OpenCode, e
decide com o mesmo critério do edit. Trecho que não casa, em arquivo de plano, nega: sem o arquivo montado
não há status para conferir.

O validador lê os outros planos da pasta do alvo, então o conteúdo novo roda num espelho temporário da raiz
do projeto, feito de ligações, com o plano trocado e o mesmo nome. Uma cópia na pasta de verdade conviveria
com o original (ids e arquivos em dobro) e deixaria sobra no repositório. A origem de um Move to fica de fora
do espelho, senão a conferência conjunta vê o plano duas vezes.

Falha da própria trava barra com 2, porque trava que libera quando falha parece cobertura.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
# No projeto o hook mora em .claude/hooks; no kit, em pecas/claude/hooks.
VALIDADORES = (os.path.join(AQUI, "..", "..", "spec", "_fontes", "verificar-plano.sh"),
               os.path.join(AQUI, "..", "..", "scripts", "verificar-plano.sh"))
FERRAMENTAS = ("Edit", "Write", "MultiEdit", "edit", "write")  # as do Claude Code e as do OpenCode
PASTAS = (("docs", "plans"), ("spec", "features"))  # só o primeiro nível, como o validador
LINHAS = 5  # teto de linhas FALHA na mensagem
BLOCO = re.compile(r"^```plano[ \t\r]*$", re.M)
PATCH_ARQUIVO = re.compile(r"^\*\*\* (Add File|Update File|Delete File|Move to): (.+?)\s*$")
# Travessões, aspas curvas e espaços unicode viram ASCII na segunda passada de casamento do apply_patch.
TROCAS_ASCII = {**dict.fromkeys(map(ord, "‐‑‒–—―−"), "-"),
                **{ord(c): "'" for c in "‘’‚‛"},
                **{ord(c): '"' for c in "“”„‟"},
                **dict.fromkeys(map(ord, "   　" + "".join(chr(c) for c in range(0x2000, 0x200b))),
                                " ")}


def status(texto):
    """O status do cabeçalho, como o validador o lê: a primeira linha `>` com `status:`, fora do bloco plano."""
    dentro = False
    for linha in texto.split("\n"):
        if dentro:
            dentro = not re.match(r"```+[ \t\r]*$", linha)
        elif BLOCO.match(linha):
            dentro = True
        elif linha.startswith(">"):
            m = re.search(r"status: ([a-z-]+)", linha)
            if m:
                return m.group(1)
    return ""


def lf(texto):
    return (texto or "").replace("\r\n", "\n")


def trocas(ferramenta, dados):
    """(antigo, novo, todas) de cada edição, com os nomes de campo do Claude Code ou do OpenCode."""
    for t in (dados.get("edits") or []) if ferramenta == "MultiEdit" else [dados]:
        yield (lf(t.get("old_string", t.get("oldString"))), lf(t.get("new_string", t.get("newString"))),
               bool(t.get("replace_all", t.get("replaceAll"))))


def montar(ferramenta, dados, texto):
    """O conteúdo depois da escrita, ou None se um trecho a trocar não está no arquivo."""
    if ferramenta.lower() == "write":
        return lf(dados.get("content"))
    for antigo, novo, todas in trocas(ferramenta, dados):
        if not antigo:
            texto = novo
        elif antigo not in texto:
            return None
        else:
            texto = texto.replace(antigo, novo, -1 if todas else 1)
    return texto


def raiz_do_plano(pasta):
    """A mesma raiz que o validador acha: a primeira pasta acima com .git ou spec/_fontes."""
    b = pasta
    while b != os.path.dirname(b):
        if os.path.exists(os.path.join(b, ".git")) or os.path.isdir(os.path.join(b, "spec", "_fontes")):
            return b
        b = os.path.dirname(b)
    return os.path.dirname(os.path.dirname(pasta))


def em_pasta_de_plano(caminho):
    return tuple(os.path.dirname(caminho).split(os.sep)[-2:]) in PASTAS


def texto_no_disco(caminho):
    """O texto do arquivo no disco, de qualquer pasta; vazio se ele não existe."""
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return f.read()


def texto_do_plano(caminho):
    """O status de antes do plano: o texto no disco, ou vazio se está fora das pastas de plano (é plano novo)."""
    if not em_pasta_de_plano(caminho):
        return ""
    return texto_no_disco(caminho)


def espelhar(raiz, rel, destino, texto, sair=()):
    """Em destino, a raiz por ligações: as pastas até o plano são de verdade, o plano leva o texto novo, e os
    caminhos de `sair` (a origem de um Move to) ficam de fora."""
    alvo = os.path.normpath(rel)
    sair = {os.path.normpath(s) for s in sair}

    def ligar(de, para, dentro):
        for nome in os.listdir(de):
            caminho = os.path.normpath(os.path.join(dentro, nome))
            if caminho in sair or caminho == alvo:
                continue
            if any(x.startswith(caminho + os.sep) for x in sair | {alvo}):
                os.mkdir(os.path.join(para, nome))
                ligar(os.path.join(de, nome), os.path.join(para, nome), caminho)
            else:
                os.symlink(os.path.join(de, nome), os.path.join(para, nome))

    ligar(raiz, destino, "")
    final = os.path.join(destino, alvo)
    os.makedirs(os.path.dirname(final), exist_ok=True)
    with open(final, "w", encoding="utf-8") as f:
        f.write(texto)
    return final


def barrar(*linhas):
    sys.stderr.write("\n".join(linhas) + "\n")
    return 2


def validar(antigo, novo, caminho, sair=()):
    """0, ou 2 com as linhas FALHA: o plano que passa a `status: aprovado` se confere pelo validador no espelho.
    `sair` são as origens de um Move to, que o espelho deixa de fora."""
    if status(antigo) == "aprovado" or status(novo) != "aprovado" or not (BLOCO.search(novo) or BLOCO.search(antigo)):
        return 0
    raiz = raiz_do_plano(os.path.dirname(caminho))
    rel = os.path.relpath(caminho, raiz)
    validador = next((os.path.normpath(v) for v in VALIDADORES if os.path.isfile(v)), None)
    if not validador:
        return barrar("prumo: o verificar-plano.sh não está em spec/_fontes, e a aprovação não se confere."
                      " Rode npx @bsdesenv/prumo instalar.")
    with tempfile.TemporaryDirectory() as tmp:
        alvo = espelhar(raiz, rel, os.path.realpath(tmp), novo, [os.path.relpath(s, raiz) for s in sair])
        p = subprocess.run(["sh", validador, alvo], capture_output=True, text=True, timeout=120)
    if p.returncode == 0:
        return 0
    falhas = [x for x in p.stdout.splitlines() if x.startswith("FALHA")]
    if not falhas:
        falhas = [f"o validador saiu com {p.returncode} sem linha FALHA: {p.stderr.strip()[-300:]}"]
    resto = [f"(mais {len(falhas) - LINHAS} falha(s))"] if len(falhas) > LINHAS else []
    return barrar(f"trava-aprovacao: {rel} reprova no validador, e `status: aprovado` não se grava.",
                  *falhas[:LINHAS], *resto,
                  "Leve estas linhas ao dono como `MONTAGEM:` e corrija o plano antes de aprovar.")


def partes_do_patch(texto):
    """[{acao, origem, destino, corpo}] de cada arquivo do apply_patch; o destino é o Move to, quando há."""
    secoes = []
    for linha in lf(texto).split("\n"):
        if linha == "*** End Patch":
            break
        m = PATCH_ARQUIVO.match(linha)
        if m and m.group(1) == "Move to":
            if secoes:
                secoes[-1]["destino"] = m.group(2)
        elif m:
            secoes.append({"acao": m.group(1), "origem": m.group(2), "destino": m.group(2), "corpo": []})
        elif secoes:
            secoes[-1]["corpo"].append(linha)
    return secoes


def trechos_do_update(corpo):
    """[{ctx, velho, novo, fim}] de cada trecho do Update; None se uma linha do corpo não é de trecho."""
    trechos = []
    for linha in corpo:
        if linha.startswith("@@"):
            trechos.append({"ctx": linha[2:].strip() or None, "velho": [], "novo": [], "fim": False})
            continue
        if not trechos:
            trechos.append({"ctx": None, "velho": [], "novo": [], "fim": False})
        t = trechos[-1]
        if linha == "*** End of File":
            t["fim"] = True
        elif linha[:1] == " " or linha == "":
            t["velho"].append(linha[1:])
            t["novo"].append(linha[1:])
        elif linha[:1] == "-":
            t["velho"].append(linha[1:])
        elif linha[:1] == "+":
            t["novo"].append(linha[1:])
        else:
            return None
    return trechos


PASSADAS = (lambda t: t, lambda t: t.translate(TROCAS_ASCII).strip())


def casa_em(linhas, bloco, i, norm):
    return 0 <= i <= len(linhas) - len(bloco) and all(
        norm(linhas[i + k]) == norm(bloco[k]) for k in range(len(bloco)))


def achar(linhas, bloco, inicio, no_fim):
    """Índice onde o bloco casa, em duas passadas, a exata antes da normalizada; com `*** End of File`, procura no fim
    primeiro."""
    if no_fim:
        i = len(linhas) - len(bloco)
        if any(casa_em(linhas, bloco, i, norm) for norm in PASSADAS):
            return i
    for norm in PASSADAS:
        for i in range(inicio, len(linhas) - len(bloco) + 1):
            if casa_em(linhas, bloco, i, norm):
                return i
    return None


def aplicar_trechos(texto, trechos):
    """O texto com cada trecho aplicado como o apply_patch do OpenCode; None se um trecho não casa."""
    linhas = texto.split("\n")[:-1] if texto.endswith("\n") else (texto.split("\n") if texto else [])
    cursor = 0
    for t in trechos:
        if t["ctx"] is not None:
            i = achar(linhas, [t["ctx"]], cursor, False)
            if i is None:
                return None
            cursor = i + 1
        velho, novo = t["velho"], t["novo"]
        if not velho:  # trecho sem linha velha soma no fim
            linhas += novo
            cursor = len(linhas)
            continue
        i = achar(linhas, velho, cursor, t["fim"])
        if i is None:
            return None
        linhas[i:i + len(velho)] = novo
        cursor = i + len(novo)
    return "\n".join(linhas) + "\n" if linhas else ""


def conferir_patch(texto, base):
    """Monta o arquivo que o patch deixa em cada plano que ele escreve, e confere como o edit confere."""
    for secao in partes_do_patch(texto):
        destino = secao["destino"]
        caminho = os.path.realpath(os.path.join(base, destino))
        if secao["acao"] == "Delete File" or not destino.endswith(".md") or not em_pasta_de_plano(caminho):
            continue
        origem = os.path.realpath(os.path.join(base, secao["origem"]))
        antigo = texto_do_plano(origem)  # o status de antes: vazio se a origem está fora das pastas
        if secao["acao"] == "Add File":
            novo = "".join(linha[1:] + "\n" for linha in secao["corpo"] if linha[:1] == "+")
        else:
            # A base é o texto da origem no disco, dentro das pastas ou não: sem ele, o Move to de fora não monta.
            trechos = trechos_do_update(secao["corpo"])
            novo = aplicar_trechos(texto_no_disco(origem), trechos) if trechos is not None else None
            if novo is None:
                return barrar(f"trava-aprovacao: o apply_patch não casa com {destino}, e a trava não calcula o status."
                              " Refaça o patch sobre o texto atual.")
        codigo = validar(antigo, novo, caminho, [origem] if origem != caminho else [])
        if codigo:
            return codigo
    return 0


def main():
    e = json.load(sys.stdin)
    ferramenta = e.get("tool_name")
    dados = e.get("tool_input") or {}
    base = e.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if ferramenta == "apply_patch":
        return conferir_patch(dados.get("patchText") or "", base)
    caminho = dados.get("file_path") or dados.get("filePath") or ""
    if ferramenta not in FERRAMENTAS or not caminho.endswith(".md"):
        return 0
    caminho = os.path.realpath(os.path.join(base, caminho))
    if not em_pasta_de_plano(caminho):
        return 0
    antigo = texto_do_plano(caminho)
    if status(antigo) == "aprovado":
        return 0
    novo = montar(ferramenta, dados, antigo)
    if novo is None:
        # O OpenCode casa trecho aproximado: sem o texto exato não há o que validar.
        if not any("aprovado" in n for _, n, _ in trocas(ferramenta, dados)):
            return 0
        rel = os.path.relpath(caminho, raiz_do_plano(os.path.dirname(caminho)))
        return barrar(f"trava-aprovacao: o trecho a trocar não está exato em {rel}, e a aprovação não se confere.",
                      "Releia o arquivo e repita a edição com o texto exato.")
    return validar(antigo, novo, caminho)


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-aprovacao: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correção ao prumo.\n")
    codigo = 2
sys.exit(codigo)
