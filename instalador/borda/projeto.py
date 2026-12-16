"""Projeto: o que o projeto tem para cada sinal valer, a marca do Claude Code escondida no settings.json, a
versão do opencode, a pendência do medidor de custo e as peças do manifesto com o destino resolvido.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. A regra de peça
desligada é do núcleo, em `nucleo/estado.py`.
"""
import json
import os
import re
import subprocess

from instalador import copias as copias_mod
from instalador import respostas as respostas_mod
from instalador.borda import fonte
from instalador.borda import gravacao
from instalador.nucleo.aposentadas import declaradas
from instalador.nucleo.caminhos import caminho_mem
from instalador.nucleo.estado import desligada


def sinais(proj, respostas):
    """O que o projeto tem para cada sinal valer. O claude vem das marcas do manifesto (a pasta .claude/ o
    projeto so com OpenCode tambem tem), e o runtime, da regra do instalador/copias._vale."""
    def tem(*ps):
        return any(os.path.exists(os.path.join(proj, p)) for p in ps)
    try:
        with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
            manifesto = json.load(f)
    except (OSError, ValueError):
        manifesto = {}
    s = {"claude": respostas_mod.tem_claude(proj, manifesto), "opencode": tem(".opencode", "opencode.json"),
         "spec": tem("spec/_fontes"), "hooks": tem("spec/_fontes/hooks")}
    if isinstance(respostas.get("runtimes"), list):  # a resposta vence a deteccao
        s.update(claude="claude" in respostas["runtimes"], opencode="opencode" in respostas["runtimes"])
    s["runtime"] = copias_mod._vale("runtime", [r for r in copias_mod.RUNTIMES if s[r]])
    return s


OCULTA = {"commit": "", "pr": ""}  # o Claude Code esconde a atribuicao com texto vazio


def detectar_atribuicao(proj):
    """A marca do Claude Code escondida no settings.json: ok, pendente (o --aplicar esconde) ou o motivo da
    mao. None sem settings.json, que chega com o attribution vazio quando vem do kit. Nao grava."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    if not os.path.exists(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        cfg = json.loads(texto)
    except (OSError, ValueError):
        return "a mao: sem .claude/settings.json legivel"
    if not isinstance(cfg, dict):
        return "a mao: sem .claude/settings.json legivel"
    if cfg.get("attribution") == OCULTA:
        return "ok"
    if json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" != texto:
        return "a mao: o settings.json tem formato proprio, e regravar mudaria o resto dele"
    return "pendente"


def aplicar_atribuicao(proj):
    """Esconde a marca do Claude Code no settings.json, que a detecção deu como pendente. Devolve "aplicada"."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    with open(caminho, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["attribution"] = dict(OCULTA)
    gravacao.gravar_texto(caminho, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return "aplicada"


def atribuicao(proj, aplicar):
    """A marca do Claude Code escondida no settings.json: ok, pendente, aplicada ou o motivo da mao. A
    detecção diz o que falta, e o --aplicar grava."""
    estado = detectar_atribuicao(proj)
    return aplicar_atribuicao(proj) if aplicar and estado == "pendente" else estado


def opencode_2(tem):
    """A versao do CLI do opencode quando e 2.x ou mais nova, onde o opencode vale; senao None."""
    if not tem["opencode"]:
        return None
    try:
        r = subprocess.run(["opencode", "--version"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.match(r"\s*v?(\d+)\.", r.stdout)
    return r.stdout.strip() if m and int(m.group(1)) >= 2 else None


def aviso_opencode_2(versao):
    """O aviso da versao 2.x do opencode: o kit e da linha 1.x, e o que ele usa some sem erro na 2.x."""
    return (f"OpenCode {versao}: o kit e da linha 1.x (o safety-net.js e da API de plugin da 1.x e, na 2.x, "
            "some sem erro); voltar a 1.19.5")


MEDIDOR = ".claude/medir-consumo.py"


def precos_do_projeto(proj, gravado):
    """A pendência do .claude/precos.json (a regra é a do instalar, em instalador/pendencias.py), ou
    None. Vale onde o medidor está no projeto e o custo não foi desligado. É trabalho do agente, como
    a lacuna: sai no fim, com a frase para colar, e não muda o código de saída, que é o das peças."""
    if not sinais(proj, gravado)["claude"] or desligada({"opcional": "custo"}, gravado) \
            or not os.path.exists(os.path.join(proj, MEDIDOR)):
        return None
    from instalador import pendencias as pendencias_mod
    return pendencias_mod.precos_pendente(proj)


def pecas(proj):
    """As pecas do manifesto, com pasta aberta em arquivos e o $MEM resolvido."""
    mem = caminho_mem(proj)
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)["pecas"]
    for p in manifesto:
        destino = os.path.join(proj, p["destino"]) if not p["destino"].startswith("$MEM/") \
            else os.path.join(mem, p["destino"][5:])
        origem = os.path.join(fonte.KIT, p["origem"])
        if os.path.isdir(origem):
            for raiz, dirs, arqs in os.walk(origem):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for a in sorted(arqs):
                    rel = os.path.relpath(os.path.join(raiz, a), origem)
                    yield dict(p, origem=os.path.join(p["origem"], rel), destino=os.path.join(destino, rel), pasta=destino)
        else:
            yield dict(p, destino=destino)


def aposentadas(proj):
    """As aposentadas do manifesto com o destino resolvido no projeto: [(caminho, blobs entregues)]."""
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    return [(os.path.join(proj, destino), entregues) for destino, entregues in declaradas(manifesto).items()]
