#!/usr/bin/env python3
"""Trava da aprovação: hook PreToolUse de Edit, Write e MultiEdit no Claude Code; no OpenCode, o plugin
safety-net.js a chama para edit, write e apply_patch.

Olha a escrita em plano de docs/plans ou spec/features que passa o cabeçalho a `status: aprovado`: monta o
conteúdo novo, roda o verificar-plano.sh com a conferência conjunta e, vermelho, sai 2 com as linhas FALHA.
AVISO não barra, e escrita que não muda o status para aprovado não chama o validador.

O apply_patch não monta conteúdo: nega o patch que põe `status: aprovado` numa linha `+>` (citação) de plano
que o disco não tem aprovado, e manda aprovar pelo edit ou pelo write, que conferem. Linha `-` e corpo não contam.

O validador lê os outros planos da pasta do alvo, então o conteúdo novo roda num espelho temporário da raiz
do projeto, feito de ligações, com o plano trocado e o mesmo nome. Uma cópia na pasta de verdade conviveria
com o original (ids e arquivos em dobro) e deixaria sobra no repositório.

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


def espelhar(raiz, rel, destino, texto):
    """Em destino, a raiz por ligações; só as pastas até o plano são de verdade, e o plano leva o texto novo."""
    de, para = raiz, destino
    partes = rel.split(os.sep)
    for i, parte in enumerate(partes):
        for nome in os.listdir(de) if os.path.isdir(de) else []:
            if nome != parte:
                os.symlink(os.path.join(de, nome), os.path.join(para, nome))
        de, para = os.path.join(de, parte), os.path.join(para, parte)
        if i < len(partes) - 1:
            os.mkdir(para)
    with open(para, "w", encoding="utf-8") as f:
        f.write(texto)
    return para


def barrar(*linhas):
    sys.stderr.write("\n".join(linhas) + "\n")
    return 2


def secoes_do_patch(texto):
    """(origem, destino, linhas `+` e `-`) de cada arquivo do apply_patch; o destino é o Move to, quando há."""
    secoes = []
    for linha in lf(texto).split("\n"):
        m = PATCH_ARQUIVO.match(linha)
        if m and m.group(1) == "Move to":
            if secoes:
                secoes[-1][1] = m.group(2)
        elif m:
            secoes.append([m.group(2), m.group(2), []])
        elif secoes and linha[:1] in ("+", "-"):
            secoes[-1][2].append(linha)
    return secoes


def ja_aprovado_no_disco(caminhos):
    """Sim se algum dos caminhos existe e todos os que existem trazem `status: aprovado`; arquivo novo não conta."""
    existentes = [c for c in caminhos if os.path.isfile(c)]
    if not existentes:
        return False
    for c in existentes:
        with open(c, encoding="utf-8", errors="replace") as f:
            if status(f.read()) != "aprovado":
                return False
    return True


def conferir_patch(texto, base):
    """Nega o patch que põe `status: aprovado` numa citação `+>` de plano que o disco não tem aprovado."""
    for origem, destino, linhas in secoes_do_patch(texto):
        caminho = os.path.realpath(os.path.join(base, destino))
        if not destino.endswith(".md") or tuple(os.path.dirname(caminho).split(os.sep)[-2:]) not in PASTAS:
            continue
        ganha = any(l.startswith("+>") and "status: aprovado" in l for l in linhas)
        if ganha and not ja_aprovado_no_disco([os.path.realpath(os.path.join(base, origem)), caminho]):
            return barrar(f"trava-aprovacao: o apply_patch aprova {destino} (`status: aprovado` numa linha +>)"
                          " e não se confere pelo validador.",
                          "Aprove pelo edit ou pelo write, que rodam o verificar-plano.sh antes de gravar.")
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
    pasta = os.path.dirname(caminho)
    if tuple(pasta.split(os.sep)[-2:]) not in PASTAS:
        return 0
    antigo = ""
    if os.path.isfile(caminho):
        with open(caminho, encoding="utf-8", errors="replace") as f:
            antigo = f.read()
    if status(antigo) == "aprovado":
        return 0
    raiz = raiz_do_plano(pasta)
    rel = os.path.relpath(caminho, raiz)
    novo = montar(ferramenta, dados, antigo)
    if novo is None:
        # O OpenCode casa trecho aproximado: sem o texto exato não há o que validar.
        if not any("aprovado" in n for _, n, _ in trocas(ferramenta, dados)):
            return 0
        return barrar(f"trava-aprovacao: o trecho a trocar não está exato em {rel}, e a aprovação não se confere.",
                      "Releia o arquivo e repita a edição com o texto exato.")
    if status(novo) != "aprovado" or not (BLOCO.search(novo) or BLOCO.search(antigo)):
        return 0
    validador = next((os.path.normpath(v) for v in VALIDADORES if os.path.isfile(v)), None)
    if not validador:
        return barrar("prumo: o verificar-plano.sh não está em spec/_fontes, e a aprovação não se confere."
                      " Rode npx @bsdesenv/prumo instalar.")
    with tempfile.TemporaryDirectory() as tmp:
        alvo = espelhar(raiz, rel, os.path.realpath(tmp), novo)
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


try:
    codigo = main()
except Exception as erro:
    sys.stderr.write(f"trava-aprovacao: a trava falhou ({type(erro).__name__}: {erro}) e a chamada fica barrada;"
                     " rodar o harness dela e levar a correção ao prumo.\n")
    codigo = 2
sys.exit(codigo)
