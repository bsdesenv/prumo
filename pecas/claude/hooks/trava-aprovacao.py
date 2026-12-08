#!/usr/bin/env python3
"""Trava da aprovação: hook PreToolUse de Edit, Write e MultiEdit no Claude Code; no OpenCode, o plugin
safety-net.js a chama para edit, write e apply_patch.

Olha a escrita em plano de docs/plans ou spec/features que passa o cabeçalho a `status: aprovado`: monta o
conteúdo novo, roda o verificar-plano.sh com a conferência conjunta e, vermelho, sai 2 com as linhas FALHA.
AVISO não barra, e escrita que não muda o status para aprovado não chama o validador.

O Edit e o MultiEdit montam sempre. Trecho que não está exato num plano que não está aprovado nega, qualquer que
seja o trecho: ele é parte de linha e pode cortar o `status:` (`atus: proposto` vira `atus: aprovado`).

O apply_patch toca o status quando algum trecho (linhas de espaço, `-`, `+` e o texto do `@@`) traz `status:` ou
cerca, quando traz linha fora de trecho, ou quando a origem que não é plano traz `status: aprovado`. O que não
toca passa sem ser montado, mesmo sem casar. O que toca se monta só pela busca exata: o texto do `@@` casa a
linha inteira; cada bloco velho casa exato a partir do cursor (com `*** End of File`, no fim primeiro). Trecho que
não casa exato, trecho sem linha velha e linha fora de trecho negam. A trava não reproduz a busca frouxa de
nenhuma ferramenta: ela se apoia só na premissa de a ferramenta tentar o exato primeiro, não na ordem das passadas
dela.

A origem de um Move to conta como plano de antes só quando é plano: nas pastas e terminada em `.md`, o mesmo
teste do destino. A base da montagem é o texto da origem no disco, esteja ela nas pastas ou não.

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


def e_plano(caminho):
    """Plano é .md nas pastas de plano: o mesmo teste para o destino e para a origem de um Move to."""
    return caminho.endswith(".md") and em_pasta_de_plano(caminho)


def texto_no_disco(caminho):
    """O texto do arquivo no disco, de qualquer pasta; vazio se ele não existe."""
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return f.read()


def texto_do_plano(caminho):
    """O status de antes do plano: o texto no disco se é plano; vazio se não é (plano novo)."""
    if not e_plano(caminho):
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


def marca_status(linha):
    """A linha do patch traz `status:`, ou cerca (sem espaço nas pontas, começa por ```), no trecho ou no `@@`."""
    texto = linha[2:] if linha.startswith("@@") else linha[1:]
    return "status:" in linha or texto.strip().startswith("```")


def trechos_do_update(corpo):
    """[{ctx, velho, novo, fim}] de cada trecho do Update; None se uma linha do corpo não é de trecho. O texto do
    `@@` é o que vem depois de `@@ `, sem tirar espaço; `@@` sozinho é sem texto."""
    trechos = []
    for linha in corpo:
        if linha.startswith("@@"):
            texto = linha[2:]
            if texto.startswith(" "):  # o separador `@@ `; o resto do texto fica como está
                texto = texto[1:]
            trechos.append({"ctx": texto or None, "velho": [], "novo": [], "fim": False})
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


def casa_em(linhas, bloco, i):
    return 0 <= i <= len(linhas) - len(bloco) and linhas[i:i + len(bloco)] == bloco


def achar(linhas, bloco, inicio, no_fim):
    """Índice onde o bloco casa exato a partir do cursor; com `*** End of File`, procura no fim primeiro."""
    if no_fim and casa_em(linhas, bloco, len(linhas) - len(bloco)):
        return len(linhas) - len(bloco)
    for i in range(inicio, len(linhas) - len(bloco) + 1):
        if casa_em(linhas, bloco, i):
            return i
    return None


def aplicar_trechos(texto, trechos):
    """O texto com cada trecho aplicado em busca exata; None se um trecho não casa ou não tem linha velha."""
    linhas = texto.split("\n")[:-1] if texto.endswith("\n") else (texto.split("\n") if texto else [])
    cursor = 0
    for t in trechos:
        if t["ctx"] is not None:
            i = achar(linhas, [t["ctx"]], cursor, False)
            if i is None:
                return None
            cursor = i + 1
        velho, novo = t["velho"], t["novo"]
        if not velho:  # trecho sem linha velha não tem onde casar
            return None
        i = achar(linhas, velho, cursor, t["fim"])
        if i is None:
            return None
        linhas[i:i + len(velho)] = novo
        cursor = i + len(novo)
    return "\n".join(linhas) + "\n" if linhas else ""


def conferir_patch(texto, base):
    """Monta o arquivo que o patch deixa em cada plano que toca o status, e confere como o edit confere. O que não
    toca o status passa sem ser montado."""
    for secao in partes_do_patch(texto):
        destino = secao["destino"]
        caminho = os.path.realpath(os.path.join(base, destino))
        if secao["acao"] == "Delete File" or not e_plano(caminho):
            continue
        origem = os.path.realpath(os.path.join(base, secao["origem"]))
        antigo = texto_do_plano(origem)  # o status de antes: vazio se a origem não é plano
        corpo = secao["corpo"]
        if secao["acao"] == "Add File":
            novo = "".join(linha[1:] + "\n" for linha in corpo if linha[:1] == "+")
            toca = any(marca_status(linha) for linha in corpo)
        else:
            trechos = trechos_do_update(corpo)
            toca = (trechos is None or any(marca_status(linha) for linha in corpo)
                    or (not e_plano(origem) and "status: aprovado" in texto_no_disco(origem)))
            novo = None
            if toca and trechos is not None:
                # A base é o texto da origem no disco, dentro das pastas ou não: sem ele, o Move to de fora não monta.
                novo = aplicar_trechos(texto_no_disco(origem), trechos)
        if not toca:
            continue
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
    if not e_plano(caminho):
        return 0
    antigo = texto_do_plano(caminho)
    if status(antigo) == "aprovado":
        return 0
    novo = montar(ferramenta, dados, antigo)
    if novo is None:
        # Trecho que não está exato nega, qualquer que seja: ele é parte de linha e pode cortar o `status:`.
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
