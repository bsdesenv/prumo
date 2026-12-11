"""Migração: leva a cópia do projeto ao que o kit manda, quando ela só difere em listas do pre-commit ou
falta o `devs:` das features.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. A regra das
listas do pre-commit é do núcleo, em `nucleo/pre_commit.py`, e a do `devs:`, em `nucleo/features.py`.
"""
import os
import shutil
import subprocess

from instalador.borda import fonte
from instalador.borda import gravacao
from instalador.borda.fonte import executavel, historico, texto_do_blob
from instalador.nucleo.features import inserir_devs
from instalador.nucleo.pre_commit import HOOK_ORIGEM, migracao_do_hook


VALIDADOR = os.path.join("pecas", "scripts", "verificar-plano.sh")


def ler_texto(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def base_do_hook(local, origem_rel, so_listas=False):
    """A versão do pre-commit de que a cópia do projeto saiu: a do kit ou uma do histórico, a que bate
    com o resto do arquivo quando as listas saem. Entre as que batem, a de menos liberação e, em
    empate, a mais recente: na dúvida, a migração não tira proteção do kit. Devolve (texto, ajuste)."""
    candidatos = [ler_texto(os.path.join(fonte.KIT, origem_rel))]
    for h in sorted(historico(origem_rel)):
        texto = texto_do_blob(h)
        if texto is not None and texto not in candidatos:
            candidatos.append(texto)
    achados = []
    for ordem, base in enumerate(candidatos):
        ajuste = migracao_do_hook(local, base, so_listas)
        if ajuste is not None:
            achados.append(((len(ajuste["liberar"]), len(ajuste["naoversionar"]), ordem), base, ajuste))
    if not achados:
        return None
    _, base, ajuste = min(achados, key=lambda x: x[0])
    return base, ajuste


def migravel_hook(i):
    """A peça do pre-commit com as listas do projeto: vira ajuste no kit.json e a cópia entra."""
    if i.get("origem") != HOOK_ORIGEM or i["estado"] != "editada":
        return False
    return base_do_hook(ler_texto(i["destino"]), i["origem"]) is not None


def migrar_hook(proj, i, gravado, so_listas=False):
    """Lista do projeto para o kit.json (git.naoversionar, git.liberar, git.versionar_apesar), sem
    repetir o que já está lá; a cópia do kit entra e a adaptação registrada sai."""
    origem = os.path.join(fonte.KIT, i["origem"])
    achado = base_do_hook(ler_texto(i["destino"]), i["origem"], so_listas) or (None, {})
    delta = achado[1]
    git = gravado.get("git") if isinstance(gravado.get("git"), dict) else {}
    for chave, valores in delta.items():
        if valores:
            atual = list(git.get(chave) or [])
            git[chave] = atual + [v for v in valores if v not in atual]
    if git:
        gravado["git"] = git
    shutil.copyfile(origem, i["destino"])
    if executavel(origem):
        os.chmod(i["destino"], os.stat(i["destino"]).st_mode | 0o111)
    i["estado"] = "ok"


def sem_devs(caminho):
    """O validador do kit reprova grafo pendente sem `devs:`. Quem roda aqui é o do kit, que é o que
    o projeto recebe no mesmo --aplicar."""
    r = subprocess.run(["sh", os.path.join(fonte.KIT, VALIDADOR), caminho], capture_output=True, text=True)
    return "falta devs" in r.stdout


def detectar_features(proj):
    """Feature com grafo pendente e sem `devs:` ganha `devs: 1`: é o que o grafo era até as frentes, um
    dev sem divisão. Feature concluída não entra: o validador não a reprova. Devolve [(caminho, texto de hoje)]
    do que mudaria; não grava."""
    pasta = os.path.join(proj, "spec", "features")
    if not os.path.isdir(pasta) or not os.path.isfile(os.path.join(fonte.KIT, VALIDADOR)):
        return []
    achados = []
    for n in sorted(os.listdir(pasta)):
        c = os.path.join(pasta, n)
        if not n.endswith(".md") or not os.path.isfile(c):
            continue
        texto = ler_texto(c)
        if "```plano" not in texto or not sem_devs(c):
            continue
        achados.append((c, texto))
    return achados


def aplicar_features(achados):
    """Grava `devs: 1` em cada feature que a detecção deu."""
    for c, texto in achados:
        gravacao.gravar_texto(c, inserir_devs(texto))


def migrar_features(proj, aplicar):
    """A detecção diz que feature ganha `devs: 1`, e o --aplicar grava. Devolve (caminho, feito)."""
    achados = detectar_features(proj)
    if aplicar:
        aplicar_features(achados)
    return [(os.path.relpath(c, proj), aplicar) for c, _ in achados]
