#!/usr/bin/env python3
"""Parte mecanica do ATUALIZAR.md: diagnostica e traz as copias diretas do kit, sem o modelo.

Uso (da raiz do projeto):
  python3 <kit>/atualizar.py            diagnostico, nao escreve nada
  python3 <kit>/atualizar.py --aplicar  copia o que pode ser copiado e diz o que ficou para a mao

As pecas vem do maquina.json do kit. Cada uma cai num estado:
  migrar    pre-commit com listas do projeto (ou feature sem devs): o --aplicar leva as listas ao kit.json
            e troca a copia; feature ganha devs: 1. Sem edicao fora das listas
  ok        igual a origem atual
  modo      igual, mas sem o bit de execucao que a origem tem
  defasada  igual a uma versao antiga da origem, no historico do git do kit: copia sem edicao
  falta     nao existe, e o sinal da peca vale neste projeto
  editada   diferente de toda versao da origem: alguem a mudou aqui
  fora      o sinal nao vale (outro runtime, sem hooks de commit): nao entra
  sobra     arquivo numa pasta de copia direta que a origem nao tem mais

O kit e soberano nas pecas dele. A copia intacta (defasada, falta, modo, migrar) se atualiza sozinha. A
editada e a sobra nao se sobrescrevem sem a pessoa: o --aplicar pergunta, peca por peca, se troca
pela do kit (ou apaga a sobra) ou mantem. --aceitar troca todas; --trocar CAMINHO, as que cita (os dois
ja aplicam); sem terminal, mantem e avisa. A copia que sai vai antes a um tgz em ~/backups-ia, e o
caminho sai na tela antes de escrever. No pre-commit trocado, as listas do projeto vao antes ao
kit.json (git.naoversionar, git.liberar, git.versionar_apesar), tambem com o resto editado: a troca
nao tira proteção que o projeto pos. A peca mantida fica desatualizada, e o grupo dela espera junto:
o harness e o que ele testa andam juntos. Nao ha porte a mao, adaptacao registrada nem merge: o
registro antigo "adaptadas" do kit.json e ignorado e sai no --aplicar.

A copia intacta se reconhece pelo historico, nao por versao gravada: assim atualiza tambem o
projeto que nunca gravou versao. Com o kit sujo em peca do manifesto, o --aplicar recusa: copia suja
nao bate com commit nenhum e viraria editada no projeto. So o diagnostico roda.

Peca com "lacunas" no manifesto (marcadores que a IA preenche com o que e do projeto) que o --aplicar
escreve e ainda tem marcador: o fim diz a frase para colar no agente.

Respostas do spec/_fontes/kit.json que este script aplica: runtimes (lista; vence a deteccao pelas
pastas) e opcionais ({"custo": false} deixa fora as pecas do modulo; sem resposta, entram, e o hook
do settings.json que ainda aponta para peca fora vira pendencia, porque falharia a cada chamada).

Atribuicao nao e resposta: nenhum projeto leva a marca do Claude Code no commit nem no PR. Onde ha
.claude/settings.json, o "attribution" vazio entra. O settings.json so e regravado se a regravacao
preserva o resto dele byte a byte; senao, fica pendente, para a mao.

O opencode fica na linha 1.x: o safety-net.js e da API de plugin da 1.x, e na 2.x a trava some sem
erro. Onde o opencode vale, o CLI na 2.x vira pendencia.

Versao: quando o --aplicar deixa toda copia direta em dia, grava a do kit em spec/_fontes/kit.json
(com a data; sem o caminho do kit, que e de cada maquina e se acha pela
convencao), e o aviso-kit.py avisa na sessao quando sai tag nova. Com copia
pendente, a versao gravada fica a anterior: ela diz o que o projeto tem, nao o que tentou ter.

O settings.json do projeto deve ao do kit os hooks das pecas que tem: a fiacao (a peca chega pela
copia, a fiacao nao, e o hook ficaria mudo sem ninguem saber) e, nas travas, o "onFailure": "block",
sem o qual a trava que falha libera a chamada. O --aplicar regrava os dois pela regra do attribution;
no formato proprio, a pendencia traz o trecho exato a colar. O mesmo vale para o allow: a regra do
kit que cita peca ou instancia presente entra se nenhuma regra do allow, do ask ou do deny do
projeto alcanca o script, citando-o em qualquer forma ou por curinga ou prefixo (sem ela, cada
chamada ao script pede permissao). Nenhuma regra sai: a do kit cuja peca nao existe fica.

Ajuste que nao e copia (atribuicao, hook orfao, sem fiacao ou sem a forma que barra, allow, CLI do
opencode, erro de --trocar) avisa
e sai 1, mas nao segura a versao: senao um settings.json de formato proprio prendia a versao para
sempre, e o aviso-kit dizia "versao desconhecida" em toda sessao de um projeto em dia.
Sai 0 quando nada ficou pendente; 1 quando ha o que aplicar (no diagnostico) ou resolver a mao.
"""
import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import time

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import copias as copias_mod  # noqa: E402
from instalador import problemas as problemas_mod  # noqa: E402
from instalador import respostas as respostas_mod  # noqa: E402
from instalador import versao as versao_mod  # noqa: E402

ORDEM = ("migrar", "editada", "sobra", "defasada", "falta", "modo")
HOOK_ORIGEM = "pecas/hooks/pre-commit"
VALIDADOR = os.path.join("pecas", "scripts", "verificar-plano.sh")
# As listas do pre-commit: o bloco inteiro, do nome ao parêntese que fecha.
LISTAS_HOOK = re.compile(r"^(NAO_VERSIONAR|VERSIONAR_APESAR)=\(\n(.*?)^\)$", re.S | re.M)


def blob(caminho):
    """Hash de blob do git, sem chamar o git: compara o arquivo do projeto com o historico do kit."""
    with open(caminho, "rb") as f:
        dados = f.read()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def modo_git():
    """O git do kit so vale quando o toplevel e o proprio KIT: a regra e a do instalador/versao.py."""
    return versao_mod.em_clone(KIT)


GIT = modo_git()


_PACOTE = []


def pacote():
    """(pecas, versao) do pacote: o historico/pecas.json e o version do package.json, ou None se falta
    ou nao le. So existe sem git: o manutencao/gerar-historico.py grava isso no prepack. Le uma vez por execucao."""
    if not _PACOTE:
        _PACOTE.append(_ler_pacote())
    return _PACOTE[0]


def _ler_pacote():
    try:
        with open(os.path.join(KIT, "historico", "pecas.json"), encoding="utf-8") as f:
            hist = json.load(f)["pecas"]
        with open(os.path.join(KIT, "package.json"), encoding="utf-8") as f:
            versao = "v" + json.load(f)["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (hist, versao) if isinstance(hist, dict) else None


def historico(origem):
    """Todo blob que a origem ja teve no git do kit, renomeacoes incluidas."""
    if not GIT:
        return set((pacote()[0].get(origem) or {}).get("historico") or [])
    r = subprocess.run(["git", "-C", KIT, "log", "--follow", "--format=", "--raw", "--no-abbrev", "--", origem],
                       capture_output=True, text=True)
    hashes = set()
    for linha in r.stdout.splitlines():
        if linha.startswith(":"):
            hashes.update(linha.split()[2:4])
    hashes.discard("0" * 40)
    return hashes


def nome(proj, caminho):
    """O caminho como a saida e o kit.json o mostram: relativo ao projeto, ou com ~ na memoria."""
    if caminho.startswith(proj + os.sep):
        return os.path.relpath(caminho, proj)
    return caminho.replace(os.path.expanduser("~"), "~", 1)


def executavel(caminho):
    return bool(os.stat(caminho).st_mode & stat.S_IXUSR)


def sinais(proj, respostas):
    """O que o projeto tem para cada sinal valer. O claude vem das marcas do manifesto (a pasta .claude/ o
    projeto so com OpenCode tambem tem), e o runtime, da regra do instalador/copias._vale."""
    def tem(*ps):
        return any(os.path.exists(os.path.join(proj, p)) for p in ps)
    try:
        with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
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


def atribuicao(proj, aplicar):
    """A marca do Claude Code escondida no settings.json: ok, pendente, aplicada ou o motivo da mao.
    None sem settings.json, que chega com o attribution vazio quando vem do kit."""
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
    if not aplicar:
        return "pendente"
    cfg["attribution"] = dict(OCULTA)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return "aplicada"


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
    mem = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", proj) + "/memory")
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)["pecas"]
    for p in manifesto:
        destino = os.path.join(proj, p["destino"]) if not p["destino"].startswith("$MEM/") \
            else os.path.join(mem, p["destino"][5:])
        origem = os.path.join(KIT, p["origem"])
        if os.path.isdir(origem):
            for raiz, dirs, arqs in os.walk(origem):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for a in sorted(arqs):
                    rel = os.path.relpath(os.path.join(raiz, a), origem)
                    yield dict(p, origem=os.path.join(p["origem"], rel), destino=os.path.join(destino, rel), pasta=destino)
        else:
            yield dict(p, destino=destino)


def alteradas():
    """O sujas() do pacote: arquivo do manifesto que nao bate com o atual registrado no historico.
    Sem git nao ha status; o blob registrado no prepack e o que o pacote tinha ao sair."""
    hist = pacote()[0]
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        origens = [p["origem"] for p in json.load(f)["pecas"]]
    achadas = set()
    for o in origens:
        c = os.path.join(KIT, o)
        arquivos = []
        if os.path.isdir(c):
            for raiz, dirs, arqs in os.walk(c):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                arquivos += [os.path.relpath(os.path.join(raiz, a), KIT) for a in sorted(arqs)]
        elif os.path.isfile(c):
            arquivos = [o]
        achadas.update(a for a in arquivos if (hist.get(a) or {}).get("atual") != blob(os.path.join(KIT, a)))
    return sorted(achadas)


def sujas(com_instancias=False):
    """Origens do manifesto com mudanca nao commitada no kit. Copia suja nao bate com commit
    nenhum: no projeto ela viraria editada inexplicavel. Aconteceu: o safety-net.sh de
    um projeto nao casava com blob nenhum do historico, porque veio de um kit sujo.

    O status sai com -z: sem ele, o git poe entre aspas e escapa o nome com espaco ou acento, e a
    peca suja passaria por limpa. O instalar pede tambem os templates das instancias. Falha fechada:
    se o git nao responde, levanta OSError, e quem chama recusa em vez de seguir com kit sujo."""
    r = subprocess.run(["git", "-C", KIT, "status", "--porcelain", "-z", "-uall", "--no-renames"],
                       capture_output=True)
    if r.returncode != 0:
        raise OSError("o git status do kit falhou: "
                      + (r.stderr.decode("utf-8", "replace").strip() or "saida %d" % r.returncode))
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        manifesto = json.load(f)
    origens = [p["origem"] for p in manifesto["pecas"]]
    if com_instancias:
        origens += [i["origem"] for i in manifesto.get("instancias", [])]
    caminhos = [os.fsdecode(e[3:]) for e in r.stdout.split(b"\0") if len(e) > 3]
    return sorted({c for c in caminhos if any(c == o or c.startswith(o + "/") for o in origens)})


def ler_settings(caminho):
    """O settings.json como dict, ou None se falta, nao e JSON ou nao e objeto."""
    try:
        with open(caminho, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return None
    return cfg if isinstance(cfg, dict) else None


def entradas(cfg):
    """Triplas (evento, regra, hook) dos hooks com comando. Settings escrito a mao pode ter qualquer
    forma: o que nao e o esperado se ignora."""
    def dicts(x):
        return [i for i in (x if isinstance(x, list) else []) if isinstance(i, dict)]
    hooks = cfg.get("hooks") if isinstance(cfg.get("hooks"), dict) else {}
    return [(ev, r, h) for ev, regras in hooks.items() for r in dicts(regras)
            for h in dicts(r.get("hooks")) if isinstance(h.get("command"), str)]


def ganchos(cfg):
    """Pares (evento, comando) dos hooks."""
    return [(ev, h["command"]) for ev, _, h in entradas(cfg)]


def confere(comando, d):
    """O comando confere a peca antes de rodar: o formato do modelo, `[ -f "$CLAUDE_PROJECT_DIR/<peca>" ]`."""
    return f'[ -f "$CLAUDE_PROJECT_DIR/{d}" ]' in comando


def hooks_orfaos(proj, itens):
    """Os comandos do settings.json que barram por peca fora: citam peca de estado "fora" (opcional
    desligado ou runtime ausente, a copia nao a traz) e nao conferem o arquivo antes de rodar, o formato
    antigo do modelo. Lista de (evento, comando, peca); o statusLine tem evento None. O comando que
    confere nao acusa, e o da peca que falta no disco tambem nao: a copia a traz de volta."""
    fora = sorted({os.path.relpath(i["destino"], proj) for i in itens if i["estado"] == "fora"})
    cfg = ler_settings(os.path.join(proj, ".claude", "settings.json"))
    if cfg is None:
        return []
    alvos = [(ev, h["command"]) for ev, _, h in entradas(cfg)]
    status = cfg.get("statusLine")
    if isinstance(status, dict) and isinstance(status.get("command"), str):
        alvos.append((None, status["command"]))
    achados = []
    for ev, c in alvos:
        d = next((d for d in fora if f"$CLAUDE_PROJECT_DIR/{d}" in c and not confere(c, d)), None)
        if d:
            achados.append((ev, c, d))
    return achados


def instancias_runtime(proj, itens, respostas):
    """As instancias de sinal runtime que faltam no projeto, quando a trava esta instalada (o settings.json
    e a lista de casos do safety-net, que o plugin do OpenCode e os harnesses da trava leem). Lista de
    (origem, destino absoluto). A trava esta instalada quando uma peca com `trava` que o sinal deixa
    entrar existe no disco; a instancia que existe fica como esta, e o que falta so se copia."""
    if not sinais(proj, respostas)["runtime"]:
        return []
    if not any(i.get("trava") and i["estado"] != "fora" and os.path.exists(i["destino"]) for i in itens):
        return []
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        instancias = json.load(f).get("instancias", [])
    return [(i["origem"], os.path.join(proj, i["destino"])) for i in instancias
            if i["sinal"] == "runtime" and not os.path.lexists(os.path.join(proj, i["destino"]))]


def copiar_instancias(proj, faltam, aplicar):
    """Copia o que falta, sem sobrescrever: a instancia que apareceu entre o diagnostico e a copia fica
    como esta. Devolve (linhas, pendentes): sem --aplicar, o que falta segura a saida em 1."""
    linhas, pendentes = [], []
    for origem, destino in faltam:
        n = nome(proj, destino)
        if not aplicar:
            linhas.append(f"falta {n}, que a trava usa; o --aplicar copia")
            pendentes.append(n)
        elif os.path.lexists(destino):
            continue
        else:
            copiar({"origem": origem, "destino": destino})
            linhas.append(f"copiado {n}, que a trava usa")
    return linhas, pendentes


def trocar_orfaos(proj, orfaos, aplicar):
    """Troca o comando do formato antigo (so a execucao: `python3 "$CLAUDE_PROJECT_DIR/<peca>"` ou
    `"$CLAUDE_PROJECT_DIR/<peca>"`) pelo comando que o modelo do kit tem para a peca, que confere. Regrava
    so quando a regravacao preserva o resto byte a byte, a regra do attribution; o comando em formato
    proprio, ou que o modelo nao tem, e o settings.json em formato proprio saem como linha para a mao.
    Devolve (linhas, pendentes): todo comando que barra segura a saida em 1."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    cfg = json.loads(texto)
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto
    kit = ler_settings(os.path.join(KIT, "pecas", "claude", "settings.json")) or {}
    do_kit = [(ev, h["command"]) for ev, _, h in entradas(kit)]
    if isinstance(kit.get("statusLine"), dict) and isinstance(kit["statusLine"].get("command"), str):
        do_kit.append((None, kit["statusLine"]["command"]))
    linhas, pendentes, trocas = [], [], {}
    for ev, c, d in orfaos:
        novos = [n for e, n in do_kit if confere(n, d) and f'"$CLAUDE_PROJECT_DIR/{d}"' in n and e == ev] \
            or [n for _, n in do_kit if confere(n, d) and f'"$CLAUDE_PROJECT_DIR/{d}"' in n]
        if c not in (f'python3 "$CLAUDE_PROJECT_DIR/{d}"', f'"$CLAUDE_PROJECT_DIR/{d}"') or not novos:
            linhas.append(f"hook aponta para peca fora, tirar a entrada: {c}")
            pendentes.append(c)
            continue
        o_que = f"hook que barra, a peca {d} esta fora"
        if not canonico:
            linhas.append(f"{o_que}; a mao, porque o settings.json tem formato proprio: trocar o comando "
                          f"{json.dumps(c, ensure_ascii=False)} por {json.dumps(novos[0], ensure_ascii=False)}")
            pendentes.append(c)
        elif not aplicar:
            linhas.append(f"{o_que}; o --aplicar troca o comando por {json.dumps(novos[0], ensure_ascii=False)}")
            pendentes.append(c)
        else:
            trocas[(ev, c)] = novos[0]
            linhas.append(f"comando que barra trocado, {d} em {ev or 'statusLine'}: confere a peca antes de rodar")
    if trocas:
        alvos = [(ev, h) for ev, _, h in entradas(cfg)]
        if isinstance(cfg.get("statusLine"), dict):
            alvos.append((None, cfg["statusLine"]))
        for ev, h in alvos:
            if (ev, h.get("command")) in trocas:
                h["command"] = trocas[(ev, h["command"])]
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def hooks_devidos(proj, itens):
    """O que o settings.json do projeto deve ao do kit nos hooks das pecas que o projeto tem: lista de
    (evento, peca, regra do kit, hook do kit, falta). Falta "fiacao": o evento nao chama a peca em
    formato de comando nenhum, e hook novo do kit (ou que mudou de evento) chegaria ao projeto sem
    nunca rodar. Falta "onFailure": chama, mas sem o "block" que o kit poe nas travas."""
    kit = ler_settings(os.path.join(KIT, "pecas", "claude", "settings.json"))
    cfg = ler_settings(os.path.join(proj, ".claude", "settings.json"))
    if kit is None or cfg is None:
        return []
    dentro = {os.path.relpath(i["destino"], proj) for i in itens
             if i["estado"] not in ("fora", "falta", "sobra")}
    locais = entradas(cfg)
    devidos = {}
    for ev, regra, hook in entradas(kit):
        for d in dentro:
            if f"$CLAUDE_PROJECT_DIR/{d}" not in hook["command"] or (ev, d) in devidos:
                continue
            ligados = [h for e, _, h in locais if e == ev and d in h["command"]]
            if not ligados:
                devidos[(ev, d)] = (ev, d, regra, hook, "fiacao")
            elif hook.get("onFailure") == "block" and any(h.get("onFailure") != "block" for h in ligados):
                devidos[(ev, d)] = (ev, d, regra, hook, "onFailure")
    return [devidos[k] for k in sorted(devidos)]


def ligar_hooks(proj, devidos, aplicar):
    """Leva ao settings.json o que ele deve ao do kit. Regrava so quando a regravacao preserva o resto
    byte a byte, a regra do attribution; senao, cada falta sai com o trecho exato a colar. A fiacao
    entra na regra de mesmo matcher, ou numa regra nova igual a do kit. Devolve (linhas, pendentes)."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    cfg = json.loads(texto)
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto
    linhas, pendentes = [], []
    for ev, d, regra, hook, falta in devidos:
        regras = cfg.get("hooks", {}).get(ev, []) if isinstance(cfg.get("hooks", {}), dict) else None
        if falta == "fiacao":
            o_que, feito = f"hook do kit sem fiacao, ligar {d} em {ev}", f"fiacao ligada, {d} em {ev}"
            trecho = f"em hooks.{ev}" + (f", na regra de matcher {regra['matcher']}" if regra.get("matcher") else "") \
                + ": " + json.dumps(hook, ensure_ascii=False)
        else:
            o_que, feito = f"trava sem a forma que barra, {d} em {ev}", f"trava com a forma que barra, {d} em {ev}"
            trecho = f'no hook de {d} em hooks.{ev}: "onFailure": "block"'
        if not canonico or not isinstance(regras, list):
            linhas.append(f"{o_que}; a mao, porque o settings.json tem formato proprio: colar {trecho}")
            pendentes.append(d)
        elif not aplicar:
            linhas.append(f"{o_que}; o --aplicar regrava")
            pendentes.append(d)
        else:
            if falta == "onFailure":
                for e, _, h in entradas(cfg):
                    if e == ev and d in h["command"]:
                        h["onFailure"] = "block"
            else:
                cfg.setdefault("hooks", {}).setdefault(ev, regras)
                alvo = next((r for r in regras if isinstance(r, dict) and r.get("matcher") == regra.get("matcher")
                             and isinstance(r.get("hooks"), list)), None)
                if alvo is None:
                    regras.append({**{k: v for k, v in regra.items() if k != "hooks"}, "hooks": [dict(hook)]})
                else:
                    alvo["hooks"].append(dict(hook))
            linhas.append(feito)
    if aplicar and len(pendentes) < len(devidos):
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def citados(regra, destinos):
    """Os destinos do manifesto que uma regra de permissao cita: Bash(python3 .claude/x.py:*). O
    caminho vale com ./, com aspas e com o $CLAUDE_PROJECT_DIR na frente."""
    achados = []
    for t in re.split(r"[\s():]+", regra):
        t = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR\}?/", "", t.strip("\"'"))
        t = t[2:] if t.startswith("./") else t
        if t in destinos:
            achados.append(t)
    return achados


def partes(regra):
    """(ferramenta, argumento) de uma regra de permissao: ("Bash", "sh x.sh") em Bash(sh x.sh). A
    regra so com a ferramenta, sem parenteses, vale para todo comando dela: argumento None."""
    m = re.match(r"^\s*([^()\s]+)\s*\((.*)\)\s*$", regra, re.S)
    return (m.group(1), m.group(2)) if m else (regra.strip(), None)


def padrao(arg, proj):
    """O argumento da regra como padrao de fnmatch, com o caminho relativo ao projeto: sem aspas,
    sem ./, sem o $CLAUDE_PROJECT_DIR e sem a raiz absoluta do projeto; o :* final vira *."""
    arg = re.sub(r"[\"']", "", arg).replace(proj.rstrip("/") + "/", "")
    arg = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?/", "", arg)
    arg = re.sub(r"(^|\s)\./", r"\1", arg)
    return arg[:-2] + "*" if arg.endswith(":*") else arg


def cobre(local, do_kit, destinos, proj):
    """A regra do projeto alcanca o script da regra do kit: mesma ferramenta, e cita o mesmo destino
    (em qualquer forma, ate mais estreita, que e escolha do projeto) ou casa o comando dele como
    curinga ou prefixo (Bash(python3:*), Bash(sh spec/_fontes/*), Bash sem parenteses)."""
    (fl, al), (fk, ak) = partes(local), partes(do_kit)
    if fl != fk:
        return False
    if al is None or set(citados(local, destinos)) & set(citados(do_kit, destinos)):
        return True
    comando = padrao(ak or "", proj).rstrip("*").rstrip()
    return fnmatch.fnmatchcase(comando, padrao(al, proj))


def allows_devidos(proj, itens, respostas):
    """O allow que o settings.json do projeto deve ao do kit: lista de (regra do kit, destino). A
    regra do kit que cita peca ou instancia do manifesto presente no projeto e devida quando nenhuma
    regra do allow, do ask ou do deny do projeto a alcanca (cobre): sem ela, cada
    chamada ao script pede permissao, e o diagnostico nao acusava (o settings.json e instancia,
    copiado uma vez e nunca atualizado). A que o projeto pos em ask ou deny e escolha dele. O
    settings.local.json nao conta: e de cada dev, e o allow do time mora no settings.json. Peca fora
    (opcional desligado, runtime ausente) nao deve allow, nem a instancia de opcional desligado; a
    peca que falta e o --aplicar traz conta na mesma volta, como na fiacao. A regra do kit cuja peca
    nao existe fica: tirar regravaria o settings.json de toda instalacao nova, e o opcional que o
    agente decide depois perderia o allow."""
    kit = ler_settings(os.path.join(KIT, "pecas", "claude", "settings.json"))
    cfg = ler_settings(os.path.join(proj, ".claude", "settings.json"))
    if kit is None or cfg is None:
        return []

    def regras(c, chave):
        p = c.get("permissions") if isinstance(c.get("permissions"), dict) else {}
        return [r for r in (p.get(chave) if isinstance(p.get(chave), list) else []) if isinstance(r, str)]
    estado = {os.path.relpath(i["destino"], proj): i["estado"] for i in itens}
    with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
        instancias = {i["destino"]: i for i in json.load(f).get("instancias", []) if not i["destino"].startswith("$MEM/")}
    destinos = set(estado) | set(instancias)
    locais = regras(cfg, "allow") + regras(cfg, "ask") + regras(cfg, "deny")
    devidos = []
    for r in regras(kit, "allow"):
        for d in citados(r, destinos):
            dentro = estado[d] not in ("fora", "falta", "sobra") if d in estado else not desligada(instancias[d], respostas)
            if dentro and os.path.exists(os.path.join(proj, d)) and (r, d) not in devidos \
                    and not any(cobre(x, r, destinos, proj) for x in locais):
                devidos.append((r, d))
    return devidos


def acertar_allows(proj, devidos, aplicar):
    """Poe no allow a regra que ele deve ao do kit, pela regra do attribution: regrava so quando o
    resto fica byte a byte; senao, cada uma sai com o trecho exato a colar. Devolve (linhas,
    pendentes)."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    cfg = json.loads(texto)
    perm = cfg.get("permissions", {})
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto and isinstance(perm, dict) \
        and isinstance(perm.get("allow", []), list)
    linhas, pendentes = [], []
    for r, d in devidos:
        regra = json.dumps(r, ensure_ascii=False)
        if not canonico:
            linhas.append(f"falta o allow do kit para {d}; a mao, porque o settings.json tem formato proprio: "
                          f"colar em permissions.allow: {regra}")
            pendentes.append(r)
        elif not aplicar:
            linhas.append(f"falta o allow do kit para {d}; o --aplicar poe {regra}")
            pendentes.append(r)
        else:
            cfg.setdefault("permissions", perm).setdefault("allow", []).append(r)
            linhas.append(f"allow do kit posto, {regra}")
    if aplicar and canonico:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def desligada(p, respostas):
    """A peca esta fora por opcional desligado ou por todos os requisitos desligados."""
    opc = respostas.get("opcionais") if isinstance(respostas.get("opcionais"), dict) else {}
    if p.get("opcional") and opc.get(p["opcional"]) is False:
        return True
    req = p.get("requer") or []
    return bool(req) and all(opc.get(k) is False for k in req)



def ler_texto(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def listas_do_hook(texto):
    """As listas do pre-commit (nome e itens) e o texto com as listas esvaziadas. O resto precisa bater
    com o kit para a cópia ser só uma cópia com listas próprias: edição fora das listas não se migra."""
    listas = {}

    def guarda(m):
        listas[m.group(1)] = [x.strip().strip('"') for x in m.group(2).splitlines()
                              if x.strip() and not x.strip().startswith("#")]
        return f"{m.group(1)}=(\n)"
    return listas, LISTAS_HOOK.sub(guarda, texto)


def migracao_do_hook(local, do_kit, so_listas=False):
    """O que o projeto pôs ou tirou das listas do pre-commit, em forma de ajuste do kit.json. None quando
    a cópia mexeu em mais que as listas, salvo com so_listas: a troca aceita leva as listas assim mesmo."""
    la, resto_local = listas_do_hook(local)
    ka, resto_kit = listas_do_hook(do_kit)
    if resto_local != resto_kit and not so_listas:
        return None
    base, mine = ka.get("NAO_VERSIONAR", []), la.get("NAO_VERSIONAR", [])
    apesar_kit, apesar = ka.get("VERSIONAR_APESAR", []), la.get("VERSIONAR_APESAR", [])
    return {"naoversionar": [x for x in mine if x not in base],
            "liberar": [x for x in base if x not in mine],
            "versionar_apesar": [x for x in apesar if x not in apesar_kit]}


def texto_do_blob(h):
    """Conteúdo de uma versão da peça que o kit já teve: do git do kit, ou do historico/ do pacote."""
    if not re.fullmatch(r"[0-9a-f]{40}", h):
        return None
    if GIT:
        r = subprocess.run(["git", "-C", KIT, "cat-file", "blob", h], capture_output=True)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    try:
        with open(os.path.join(KIT, "historico", "objetos", h), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def base_do_hook(local, origem_rel, so_listas=False):
    """A versão do pre-commit de que a cópia do projeto saiu: a do kit ou uma do histórico, a que bate
    com o resto do arquivo quando as listas saem. Entre as que batem, a de menos liberação e, em
    empate, a mais recente: na dúvida, a migração não tira proteção do kit. Devolve (texto, ajuste)."""
    candidatos = [ler_texto(os.path.join(KIT, origem_rel))]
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
    origem = os.path.join(KIT, i["origem"])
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
    r = subprocess.run(["sh", os.path.join(KIT, VALIDADOR), caminho], capture_output=True, text=True)
    return "falta devs" in r.stdout


def inserir_devs(texto):
    """`devs: 1` logo depois do `limite:` do primeiro bloco plano (ou depois da abertura, sem limite)."""
    linhas = texto.split("\n")
    dentro, ponto = False, None
    for k, linha in enumerate(linhas):
        if linha.strip() == "```plano":
            dentro = True
            ponto = ponto if ponto is not None else k + 1
        elif dentro and linha.startswith("limite:"):
            ponto = k + 1
            break
    linhas.insert(ponto, "devs: 1")
    return "\n".join(linhas)


def migrar_features(proj, aplicar):
    """Feature com grafo pendente e sem `devs:` ganha `devs: 1`: é o que o grafo era até as frentes, um
    dev sem divisão. Feature concluída não entra: o validador não a reprova. Devolve (caminho, feito)."""
    pasta = os.path.join(proj, "spec", "features")
    if not os.path.isdir(pasta) or not os.path.isfile(os.path.join(KIT, VALIDADOR)):
        return []
    achados = []
    for n in sorted(os.listdir(pasta)):
        c = os.path.join(pasta, n)
        if not n.endswith(".md") or not os.path.isfile(c):
            continue
        texto = ler_texto(c)
        if "```plano" not in texto or not sem_devs(c):
            continue
        if aplicar:
            with open(c, "w", encoding="utf-8") as f:
                f.write(inserir_devs(texto))
        achados.append((os.path.relpath(c, proj), aplicar))
    return achados


def em_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def perguntar_sim_nao(texto, padrao):
    """Pergunta de terminal: Enter vale o padrão, e fim de entrada ou Ctrl-C vale não."""
    try:
        resposta = input(f"{texto} [{'S/n' if padrao else 's/N'}] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("")
        return False
    return padrao if resposta == "" else resposta.startswith("s")


def escolhas_na_atualizacao(proj, gravado):
    """Em terminal, a atualização oferece o que o kit trouxe de escolha nova e reabre as anteriores. O
    instalar grava o kit.json, por isso quem chama relê o arquivo depois. Fora da raiz de um
    repositório (o git decide, também num worktree, em que o .git é arquivo) não há escolha de git."""
    instalar = os.path.join(KIT, "instalar.py")
    git = gravado.get("git") if isinstance(gravado.get("git"), dict) else {}
    if respostas_mod.na_raiz_git(proj) and "versionar" not in git \
            and confirmar_no_fio("Escolha nova do kit: versionar spec/ e docs/ no git. Responder agora?", True):
        subprocess.run([sys.executable, instalar, "--projeto", proj, "--etapa", "ignorar", "--pelo-atualizar"])
    if confirmar_no_fio("Mudar alguma escolha anterior (agentes, módulos, ignore, versionar, trava)?", False):
        subprocess.run([sys.executable, instalar, "--projeto", proj, "--reconfigurar", "--pelo-atualizar"])


def confirmar_no_fio(texto, padrao):
    """Sim ou não no seletor do fio, quando há terminal para ele; senão, a linha [S/n]. Esc e Ctrl-C
    valem não, como na linha."""
    try:
        sys.path.insert(0, KIT)
        from instalador import terminal
        if terminal.disponivel():
            try:
                resposta = terminal.confirmar(texto, padrao)
            except KeyboardInterrupt:
                return False
            if resposta is not None:
                return resposta
    except ImportError:
        pass
    return perguntar_sim_nao(texto, padrao)


def linha_escolhas(proj, gravado):
    """Uma linha com o que está gravado e o comando que muda. Sem terminal, é tudo o que a atualização
    diz sobre escolhas: quem decide é quem roda o comando."""
    git = gravado.get("git") if isinstance(gravado.get("git"), dict) else {}
    opc = gravado.get("opcionais") if isinstance(gravado.get("opcionais"), dict) else {}
    partes = []
    if gravado.get("runtimes"):
        partes.append("agentes " + ", ".join(gravado["runtimes"]))
    modulos = [k for k, v in sorted(opc.items()) if v is True]
    if modulos:
        partes.append("módulos " + ", ".join(modulos))
    for chave in ("ignorar", "versionar", "trava"):
        if chave in git:
            valor = {True: "sim", False: "nao"}.get(git[chave], git[chave]) if isinstance(git[chave], bool) else git[chave]
            partes.append(f"{chave} {valor}")
    resumo = " · ".join(partes) or "sem escolhas gravadas"
    return problemas_mod.comando(f"escolhas  {resumo}. Para mudar: {problemas_mod.NPX} instalar "
            f"--projeto {proj} --reconfigurar")


def diagnosticar(proj, respostas):
    tem = sinais(proj, respostas)
    itens, pastas = [], {}
    for p in pecas(proj):
        origem = os.path.join(KIT, p["origem"])
        if p.get("pasta"):
            pastas.setdefault(p["pasta"], set()).add(p["destino"])
        if not tem[p["sinal"]] or desligada(p, respostas):
            estado = "fora"
        elif not os.path.exists(p["destino"]):
            estado = "falta"
        else:
            b = blob(p["destino"])
            if b == blob(origem):
                estado = "modo" if executavel(origem) and not executavel(p["destino"]) else "ok"
            elif b in historico(p["origem"]):
                estado = "defasada"
            else:
                estado = "editada"
        itens.append(dict(p, estado=estado))
    for pasta, esperados in pastas.items():
        if os.path.isdir(pasta):
            for raiz, dirs, arqs in os.walk(pasta):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for a in arqs:
                    c = os.path.join(raiz, a)
                    if c not in esperados:
                        itens.append({"origem": None, "destino": c, "grupo": None, "sinal": None, "estado": "sobra"})
    for i in itens:  # antes dos grupos parados: a lista migrada não pode travar o grupo do pre-commit
        if migravel_hook(i):
            i["estado"] = "migrar"
    parados = {i["grupo"] for i in itens if i["estado"] == "editada"}
    tamanho = {}
    for i in itens:
        tamanho[i["grupo"]] = tamanho.get(i["grupo"], 0) + 1
    for i in itens:  # grupo de uma peca so nao precisa de nome na saida
        i["sozinha"] = tamanho[i["grupo"]] == 1
    return itens, parados


def copiar(i):
    """A copia do kit no lugar da do projeto, com o bit de execucao da origem."""
    origem = os.path.join(KIT, i["origem"])
    os.makedirs(os.path.dirname(i["destino"]) or ".", exist_ok=True)
    shutil.copyfile(origem, i["destino"])
    if executavel(origem):
        os.chmod(i["destino"], os.stat(i["destino"]).st_mode | 0o111)


def fazer_backup(proj, caminhos):
    """Tar com as copias que saem, antes de escrever. Devolve o caminho, ou None quando nao pôde ser
    gravado: sem backup, nada se troca."""
    pasta = os.path.join(os.path.expanduser("~"), "backups-ia")
    slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.basename(proj.rstrip(os.sep)))
    destino = os.path.join(pasta, "prumo-atualizacao-%s-%s.tgz" % (slug, time.strftime("%Y%m%d-%H%M%S")))
    try:
        os.makedirs(pasta, mode=0o700, exist_ok=True)
        fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)  # 0600 desde o primeiro byte; o que ja existia mantem o modo no open
        with os.fdopen(fd, "wb") as bruto, tarfile.open(fileobj=bruto, mode="w:gz") as tar:
            for c in caminhos:
                tar.add(c, arcname=os.path.relpath(c, proj), recursive=False)
    except (OSError, tarfile.TarError):
        return None
    return destino


def citadas(proj, caminhos):
    """Os nomes (relativos ao projeto) que o --trocar cita, como o diagnostico os mostra."""
    saida = set()
    for dado in caminhos:
        caminho = os.path.expanduser(dado)
        saida.add(nome(proj, caminho if os.path.isabs(caminho) else os.path.normpath(os.path.join(proj, caminho))))
    return saida


def perguntar_peca(proj, i, itens):
    """A pergunta de uma peca editada ou sobra: "trocar" (apagar, na sobra) ou "manter"."""
    n = nome(proj, i["destino"])
    if i["estado"] == "sobra":
        titulo = "Apagar %s? O kit não tem mais este arquivo." % n
        sim, dica_sim = "apagar", "vai para o backup em ~/backups-ia"
    else:
        titulo = "Trocar %s pela versão do kit? Ela foi editada neste projeto." % n
        sim, dica_sim = "trocar pela do kit", "a sua cópia vai para o backup"
    nao = "fica desatualizada"
    ajuda = []
    vizinhos = [x for x in itens if x is not i and x.get("grupo") and x.get("grupo") == i.get("grupo")]
    if vizinhos:
        nao += ", com o grupo"
        ajuda.append("Mantida, ela e as peças do grupo %s ficam na versão de hoje." % i["grupo"])
    if i.get("origem") == HOOK_ORIGEM:
        ajuda.append("Trocada, as listas do projeto (o que não vai ao git) passam para o spec/_fontes/kit.json.")
    try:
        sys.path.insert(0, KIT)
        from instalador import terminal
        if terminal.disponivel():
            escolha = terminal.selecionar(titulo, [{"valor": "trocar", "rotulo": sim, "dica": dica_sim},
                                                   {"valor": "manter", "rotulo": "manter a minha", "dica": nao}],
                                          0, ajuda=ajuda)
            return escolha or "manter"
    except ImportError:
        pass
    for linha in ajuda:
        print("  " + linha)
    return "trocar" if perguntar_sim_nao(titulo + " (%s)" % nao, True) else "manter"


def decidir(proj, itens, aceitar, trocar):
    """A escolha de quem atualiza para cada editada e cada sobra: --aceitar troca todas, --trocar as
    que cita, o terminal pergunta peca por peca, e sem terminal fica como esta. Marca i["decisao"]."""
    pedidas = citadas(proj, trocar)
    pergunta = em_terminal() and not aceitar
    for i in itens:
        if i["estado"] not in ("editada", "sobra"):
            continue
        if aceitar or nome(proj, i["destino"]) in pedidas:
            i["decisao"] = "trocar"
        elif pergunta:
            i["decisao"] = perguntar_peca(proj, i, itens)
        else:
            i["decisao"] = "manter"


def aplicar(proj, itens, gravado, ui_mod=None):
    """O backup do que sai, a troca do que a pessoa aceitou (o pre-commit leva as listas ao kit.json
    antes), a migracao das listas e a copia do que esta defasado, falta ou perdeu o bit. Grupo com peca
    mantida fica parado inteiro. Devolve (feitas, grupos parados, backup, arquivos escritos)."""
    trocar = [i for i in itens if i.get("decisao") == "trocar"]
    backup = ""
    if trocar:
        backup = fazer_backup(proj, [i["destino"] for i in trocar])
        if backup is None:  # sem backup nao se troca nada: a copia do projeto fica
            imprimir_detalhe("  backup    ", "nao pôde ser gravado em ~/backups-ia: nada foi trocado", ui_mod)
            for i in trocar:
                i["decisao"] = "manter"
            trocar = []
        else:
            imprimir_detalhe("  backup    ", backup, ui_mod)  # antes de escrever: o caminho ja esta na tela
    parados = {i["grupo"] for i in itens if i["estado"] == "editada" and i.get("decisao") != "trocar"}
    feitos, escritos = 0, []
    for i in trocar:
        if i["estado"] == "sobra":
            os.remove(i["destino"])
            i["estado"] = "apagada"
        elif i.get("origem") == HOOK_ORIGEM:
            migrar_hook(proj, i, gravado, so_listas=True)
            escritos.append(i)
        else:
            copiar(i)
            i["estado"] = "ok"
            escritos.append(i)
        feitos += 1
    for i in itens:
        if i["estado"] == "migrar" and i["grupo"] not in parados:
            migrar_hook(proj, i, gravado)
            escritos.append(i)
            feitos += 1
    for i in itens:
        if i["estado"] not in ("defasada", "falta", "modo") or i["grupo"] in parados:
            continue
        if i["estado"] != "modo":
            copiar(i)
            escritos.append(i)
        else:
            origem = os.path.join(KIT, i["origem"])
            os.chmod(i["destino"], os.stat(i["destino"]).st_mode | (0o111 if executavel(origem) else 0))
        i["estado"] = "ok"
        feitos += 1
    gravado.pop("adaptadas", None)  # o registro de adaptacao do modelo antigo nao vale mais
    return feitos, parados, backup, escritos


def com_lacunas(escritos):
    """As pecas escritas agora que ainda tem marcador de lacuna para a IA preencher."""
    saida = []
    for i in escritos:
        lacunas = i.get("lacunas") or []
        texto = ler_texto(i["destino"]) or ""
        if any(m in texto for m in lacunas):
            saida.append(i)
    return saida


def em_tty():
    """A saída é um terminal para apresentar; a UI decide cor ou ASCII. Pipe segue como antes."""
    import sys
    try:
        sys.path.insert(0, KIT)
        from instalador import ui
        return ui.em_terminal(), ui
    except ImportError:
        return False, None


def _conta(itens, estados):
    return sum(1 for item in itens if item["estado"] in estados)


def problema_de(item, parados):
    """O id do roteiro para o estado da peça; None quando não há o que resolver."""
    estado = item["estado"]
    if estado in ("defasada", "falta", "modo") and item.get("grupo") in parados:
        return "grupo-parado"
    if estado in ("defasada", "falta", "modo"):
        return "atualizar-aplicar"
    if estado == "editada":
        return "editada"
    if estado == "migrar":
        return "migrar"
    if estado == "sobra":
        return "sobra"
    return None


def imprimir_detalhe(prefixo, corpo, ui_mod):
    """Uma linha fora de caixa nos limites da caixa, com a continuação alinhada ao prefixo.

    Sem UI (pipe), a linha sai exatamente como veio: a saída de máquina não depende do terminal.
    A palavra que não cabe inteira fica inteira, como na caixa: não se corta caminho.
    """
    if ui_mod is None or not ui_mod.em_terminal():
        print(prefixo + corpo)
        return
    # No terminal, a linha corre na corda do fio: a margem do prefixo vira "  │  ".
    frente = prefixo[2:] if prefixo.startswith("  ") else prefixo
    recuo = len(ui_mod.sem_ansi(frente))
    quebras = ui_mod.envolver(corpo, recuo=recuo, largura=max(20, ui_mod.largura() - ui_mod.RECUO))
    print(ui_mod.trilho(frente + quebras[0]))
    for linha in quebras[1:]:
        print(ui_mod.trilho(linha))


def imprimir_resumo_tty(ui_mod, itens, aplicadas, aplicar):
    """O diagnóstico no fio, antes do detalhe por arquivo: as peças contadas por estado."""
    em_dia = _conta(itens, ("ok",))
    disponiveis = _conta(itens, ("defasada", "falta", "modo"))
    revisao = _conta(itens, ("editada", "sobra"))
    fora = _conta(itens, ("fora",))
    linhas = []
    if aplicar and aplicadas:
        linhas.append(ui_mod.ok("✓") + " " + ui_mod.plural(aplicadas, "peça aplicada", "peças aplicadas")
                      + " nesta execução")
    if em_dia:
        linhas.append(ui_mod.ok("✓") + " " + ui_mod.plural(em_dia, "peça em dia", "peças em dia"))
    if disponiveis:
        linhas.append(ui_mod.aviso("!") + " " + ui_mod.plural(disponiveis, "atualização disponível",
                                                              "atualizações disponíveis"))
    if revisao:
        acao = ("mantida, fica desatualizada" if revisao == 1 else "mantidas, ficam desatualizadas") if aplicar \
            else "o --aplicar pergunta se troca pela do kit"
        linhas.append(ui_mod.aviso("!") + " " + ui_mod.plural(revisao, "peça editada no projeto",
                                                              "peças editadas no projeto") + "; " + acao)
    if fora:
        linhas.append(ui_mod.fraco("· %d fora do escopo dos agentes detectados" % fora))
    if not linhas:
        linhas.append(ui_mod.ok("✓") + " nenhuma peça precisa de alteração para os agentes detectados")
    print(ui_mod.trilho())
    print(ui_mod.passo_feito("Diagnóstico"))
    for linha in linhas:
        print(ui_mod.trilho(linha))


def imprimir_final_tty(ui_mod, itens, pendentes, avisos, aplicadas, aplicar, agente=(), trabalho=(), frase=""):
    """O fim do fio: o peso com o veredito e, embaixo, o que fazer. agente: os arquivos que só a IA
    escreve e ainda faltam; trabalho e frase: o que colar no agente, quando há."""
    total_pendencias = len(pendentes) + len(avisos)
    disponiveis = _conta(itens, ("defasada", "falta", "modo"))
    revisao = _conta(itens, ("editada", "sobra"))
    abaixo = []
    if total_pendencias:
        titulo = "Revisão necessária"
        resumo = ui_mod.plural(total_pendencias, "item precisa", "itens precisam") + " de atenção"
        if not aplicar and disponiveis:
            abaixo.append("Rode de novo com --aplicar para trazer as mudanças disponíveis.")
        if revisao and aplicar:
            abaixo.append("As peças mantidas ficam desatualizadas. Para trocar, rode de novo e escolha trocar.")
        elif revisao:
            abaixo.append("O --aplicar pergunta, peça por peça, se troca pela versão do kit.")
        elif aplicar:
            abaixo.append("O detalhe acima diz o que restou e como resolver.")
    else:
        titulo = "Atualização concluída" if aplicar else "Diagnóstico concluído"
        if aplicar and aplicadas:
            resumo = ui_mod.plural(aplicadas, "peça aplicada", "peças aplicadas") + ", " + (
                "as peças estão em dia" if agente else "nada pendente")
        else:
            resumo = "as peças estão em dia" if agente else "nada pendente para os agentes detectados"
    if trabalho:
        abaixo.append("Falta o trabalho do agente: %s. Abra o agente nesta pasta e cole:" % " e ".join(trabalho))
    print(ui_mod.trilho())
    print(ui_mod.peso(ui_mod.destaque(titulo) + "  " + ui_mod.fraco(resumo)))
    recuo = " " * ui_mod.RECUO
    for texto in abaixo:
        for linha in ui_mod.envolver(texto, largura=max(20, ui_mod.largura() - ui_mod.RECUO)):
            print(recuo + linha)
    if trabalho and frase:
        print(recuo + ui_mod.acento(frase))


def frase_de_atualizacao():
    """A frase para o agente continuar. Pelo clone, com o caminho do kit; pelo npm, com o comando que
    acha o kit mesmo depois de o npm limpar o cache, como a do instalar."""
    base = "Continue a atualização do ambiente de IA. "
    return base + ("O kit está em " + KIT if problemas_mod.CLONE else "O kit: " + problemas_mod.NPX + " caminho")


def kit_json_invalido(caminho):
    """None se o kit.json falta ou e um objeto lido; senao o motivo, para nao regravar o que nao
    se conseguiu ler. O arquivo ausente e projeto novo, e vale."""
    if not os.path.exists(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return "nao e um JSON legivel"
    if not isinstance(dados, dict):
        return "nao e um objeto JSON"
    return None


def main(argv=None, resultado=None):
    """argv como o da linha de comando (None: sys.argv). Quem chama no mesmo processo, como o
    instalar, passa um dict em resultado, e o main o preenche com o que a saida diz em texto:
    {"codigo", "aplicadas", "pendentes": [{"estado", "caminho"}], "avisos": [str], "motivo"}."""
    if resultado is None:
        resultado = {}
    resultado.update(codigo=1, aplicadas=0, pendentes=[], avisos=[], motivo=None)
    ap = argparse.ArgumentParser(
        prog="prumo atualizar",
        description="Compara as peças do kit no projeto com as do kit e, com --aplicar, traz as novas. "
                    "Peça que você editou só é trocada se você aceitar.")
    ap.add_argument("--aplicar", action="store_true",
                    help="traz as peças novas; num terminal, pergunta peça por peça o que você editou")
    ap.add_argument("--projeto", default=".", metavar="DIR", help="pasta do projeto; padrão: a atual")
    ap.add_argument("--trocar", action="append", default=[], metavar="CAMINHO",
                    help="troca esta peça editada pela do kit (ou apaga esta sobra), sem perguntar; já aplica")
    ap.add_argument("--aceitar", action="store_true",
                    help="troca toda peça editada pela do kit e apaga as sobras, sem perguntar; já aplica")
    ap.add_argument("--escolhas", action="store_true",
                    help="num terminal, pergunta a escolha nova e reabre as anteriores pelo instalar, que "
                         "aplica o que a resposta muda (agentes e módulos trazem as cópias deles)")
    a = ap.parse_args(argv)
    if a.trocar or a.aceitar:  # escolher trocar ja e escolher escrever
        a.aplicar = True
    proj = os.path.realpath(a.projeto)
    arq_versao = os.path.join(proj, "spec", "_fontes", "kit.json")
    invalido = kit_json_invalido(arq_versao)
    if invalido:  # antes de carregar e de qualquer acao: o arquivo ilegivel nao se regrava
        resultado["motivo"] = "o kit.json " + invalido
        print(f"atualizar: o {arq_versao} {invalido}: corrija ou apague o arquivo e rode de novo",
              file=sys.stderr)
        print("  roteiro: " + problemas_mod.dica("kit-json-invalido"), file=sys.stderr)
        return 1
    versao = versao_mod.do_kit(KIT)  # a mesma regra do instalar e do remover
    if not GIT and not pacote():  # sem o historico nao ha defasada: diagnosticar assim enganaria
        resultado["motivo"] = "pacote incompleto: falta historico/pecas.json ou o version do package.json"
        print("atualizar: pacote incompleto: falta historico/pecas.json ou o version do package.json em " + KIT)
        print("           reinstalar pela versao fixada (npx @bsdesenv/prumo@X.Y.Z, como na doc), ou rodar o "
              "atualizar.py de um clone do prumo")
        print("  roteiro: " + problemas_mod.dica("pacote-incompleto"))
        return 1

    def carregar():
        try:
            with open(arq_versao, encoding="utf-8") as f:
                dados = json.load(f)
        except (OSError, ValueError):
            dados = {}
        return dados

    gravado = carregar()
    enfeita, ui_mod = em_tty()
    if enfeita and ui_mod is not None:  # o topo do fio e o projeto conferido, antes de qualquer pergunta
        print(ui_mod.linha_de_abertura(versao, "atualização"))
        print(ui_mod.trilho())
        print(ui_mod.passo_feito("Projeto conferido", ui_mod.abreviar(proj)))
        instalado = gravado.get("versao") or ""
        if instalado and instalado == versao:
            print(ui_mod.trilho(ui_mod.ok("✓") + " instalado " + instalado + ", a mesma versão do kit"))
        else:
            print(ui_mod.trilho(ui_mod.aviso("!") + " instalado " + (instalado or "sem versão gravada")
                                + " · o kit tem " + versao))
        sys.stdout.flush()
    if (a.aplicar or a.escolhas) and em_terminal() and os.path.isdir(os.path.dirname(arq_versao)):
        escolhas_na_atualizacao(proj, gravado)  # o instalar grava o kit.json: relê-se abaixo
        gravado = carregar()
    antes = json.dumps(gravado, sort_keys=True)
    itens, parados = diagnosticar(proj, gravado)
    if not (enfeita and ui_mod is not None):
        print(f"atualizar: kit {versao}, projeto {proj} em {gravado.get('versao') or 'versao nao gravada'}")
    if os.path.isdir(os.path.dirname(arq_versao)):
        rotulo = "escolhas  "
        texto = linha_escolhas(proj, gravado)
        imprimir_detalhe("  " + rotulo, texto[len(rotulo):], ui_mod)
    try:
        suja = (sujas() if GIT else alteradas()) if a.aplicar else []
    except (OSError, ValueError, KeyError) as e:  # sem saber se o kit esta limpo, nao aplica
        imprimir_detalhe("  kit  ", "não deu para conferir se o kit tem mudança não commitada: %s" % e, ui_mod)
        imprimir_detalhe("  ", "nada foi aplicado; confira o git do kit e rode de novo", ui_mod)
        resultado["motivo"] = "kit não conferido: %s" % e
        return 1
    if suja and GIT:
        imprimir_detalhe("  kit sujo  ",
                         "mudanca nao commitada em peca do manifesto: " + ", ".join(suja),
                         ui_mod)
        imprimir_detalhe("            ",
                         "copia suja nao bate com commit nenhum e viraria editada no projeto:",
                         ui_mod)
        imprimir_detalhe("            ",
                         "commitar (ou descartar) no kit antes de aplicar ou trocar",
                         ui_mod)
        imprimir_detalhe("            ", "roteiro: " + problemas_mod.dica("kit-sujo"), ui_mod)
        resultado["motivo"] = "kit sujo: " + ", ".join(suja)
        return 1
    if suja:
        imprimir_detalhe("  kit alterado  ",
                         "arquivo do pacote difere do registrado no historico: " + ", ".join(suja),
                         ui_mod)
        imprimir_detalhe("                ",
                         "copia alterada nao bate com versao nenhuma do kit e viraria editada no projeto:",
                         ui_mod)
        imprimir_detalhe("                ",
                         "reinstalar o pacote (ou desfazer a mudanca) antes de aplicar ou trocar",
                         ui_mod)
        imprimir_detalhe("                ", "roteiro: " + problemas_mod.dica("kit-sujo"), ui_mod)
        resultado["motivo"] = "kit alterado: " + ", ".join(suja)
        return 1
    pendente, avisos = [], []
    escolhiveis = {nome(proj, i["destino"]) for i in itens if i["estado"] in ("editada", "sobra")}
    for dado in a.trocar:
        if nome(proj, os.path.normpath(os.path.join(proj, os.path.expanduser(dado)))) not in escolhiveis \
                and next(iter(citadas(proj, [dado]))) not in escolhiveis:
            avisos.append(f"--trocar {dado}: não é peça editada nem sobra do kit neste projeto")
            imprimir_detalhe("  erro      ", avisos[-1], ui_mod)
    lacunas = []
    if a.aplicar:
        try:
            decidir(proj, itens, a.aceitar, a.trocar)
        except KeyboardInterrupt:
            if enfeita and ui_mod is not None:
                print(ui_mod.MARGEM + ui_mod.fraco("■", sys.stderr, sys.stderr)
                      + "  atualizar: cancelado nas perguntas; nada foi trocado", file=sys.stderr)
            else:
                print("\natualizar: cancelado nas perguntas; nada foi trocado", file=sys.stderr)
            resultado.update(codigo=130, motivo="cancelado nas perguntas")
            return 130
        feitos, parados, _, escritos = aplicar(proj, itens, gravado, ui_mod)
        lacunas = com_lacunas(escritos)
        resultado["aplicadas"] = feitos
        if not (enfeita and ui_mod is not None):  # no fio, o diagnóstico já conta as aplicadas
            imprimir_detalhe("  aplicado: ", f"{feitos} peca(s)", ui_mod)
    if enfeita and ui_mod is not None:
        imprimir_resumo_tty(ui_mod, itens, feitos if a.aplicar else 0, a.aplicar)
    for estado in ORDEM:
        for i in itens:
            if i["estado"] == estado:
                nota, n = "", nome(proj, i["destino"])
                if estado in ("editada", "sobra"):
                    grupo = "" if i.get("sozinha", True) or estado == "sobra" else f"; o grupo {i['grupo']} espera junto"
                    if not a.aplicar:
                        verbo = "apaga" if estado == "sobra" else "troca pela do kit"
                        nota = f"  (o --aplicar pergunta se {verbo}{grupo})"
                    else:
                        nota = f"  (mantida: fica desatualizada{grupo}; --trocar {n} troca)"
                elif estado == "migrar":
                    nota = "  (as listas do projeto viram git.naoversionar, git.liberar e git.versionar_apesar " \
                           "no kit.json; a cópia do kit entra)"
                elif i["grupo"] in parados:
                    nota = f"  (espera o grupo {i['grupo']})"
                if enfeita and ui_mod is not None:
                    tinta = (ui_mod.ok if estado == "ok"
                             else ui_mod.aviso if estado in ("editada", "sobra", "defasada", "migrar")
                             else ui_mod.erro if estado in ("falta", "modo")
                             else None)
                    palavra = tinta("%-9s" % estado) if tinta else "%-9s" % estado
                else:
                    palavra = "%-9s" % estado
                imprimir_detalhe(f"  {palavra} ", f"{n}{nota}", ui_mod)
    conta = lambda e: sum(1 for i in itens if i["estado"] == e)
    if not (enfeita and ui_mod is not None):  # no fio, o diagnóstico acima já contou; a linha é da pipe
        imprimir_detalhe("  ", f"ok {conta('ok')} | fora {conta('fora')} (sinal ausente)", ui_mod)
    ids = []
    for i in itens:
        pid = problema_de(i, parados)
        if pid and pid not in ids:
            ids.append(pid)
    if ids:
        imprimir_detalhe("  roteiro   ",
                         problemas_mod.dica(ids[0] if len(ids) == 1 else None), ui_mod)
        if len(ids) > 1:
            imprimir_detalhe("            ", "ids: " + ", ".join(ids), ui_mod)
    for rel, feito in migrar_features(proj, a.aplicar):
        if feito:
            imprimir_detalhe("  migrar    ", f"{rel}: devs: 1 (grafo sem a pergunta de devs: um dev, "
                                             "sem frentes)", ui_mod)
        else:
            imprimir_detalhe("  migrar    ", f"{rel}: falta devs: 1 (o --aplicar põe; um dev, sem frentes)",
                             ui_mod)
            avisos.append(f"{rel}: falta devs")
    pendente += [i for i in itens if i["estado"] in ORDEM]
    faltam = instancias_runtime(proj, itens, gravado)
    if faltam:
        linhas, pendentes = copiar_instancias(proj, faltam, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  instancia ", linha, ui_mod)
        avisos += pendentes
    orfaos = hooks_orfaos(proj, itens)
    if orfaos:
        linhas, pendentes = trocar_orfaos(proj, orfaos, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes
    devidos = hooks_devidos(proj, itens)
    if devidos:
        linhas, pendentes = ligar_hooks(proj, devidos, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}",
                             ui_mod)
        avisos += pendentes
    allows = allows_devidos(proj, itens, gravado)
    if allows:
        linhas, pendentes = acertar_allows(proj, allows, a.aplicar)
        for linha in linhas:
            imprimir_detalhe("  ajuste    ", f".claude/settings.json: {linha}", ui_mod)
        avisos += pendentes
    v2 = opencode_2(sinais(proj, gravado))
    if v2:
        imprimir_detalhe("  ambiente  ", f"OpenCode {v2}: o kit e da linha 1.x (o safety-net.js e da API "
                                         "de plugin da 1.x e, na 2.x, some sem erro); voltar a 1.19.5",
                         ui_mod)
        avisos.append(v2)
    atr = atribuicao(proj, a.aplicar) if sinais(proj, gravado)["claude"] else None
    if atr and atr != "ok":
        imprimir_detalhe("  ajuste    ", f".claude/settings.json: atribuicao {atr}",
                         ui_mod)
        if atr != "aplicada":
            avisos.append(atr)
    precos = precos_do_projeto(proj, gravado)
    if precos:
        imprimir_detalhe("  agente    ", f"{precos['onde']}: {precos['texto']}", ui_mod)
        imprimir_detalhe("  roteiro   ", problemas_mod.dica("precos-ausente"), ui_mod)
    if a.aplicar and os.path.isdir(os.path.dirname(arq_versao)):
        # A porta diz onde o aviso de versao nova procura: vale com pendencia ou sem, senao o projeto
        # com uma editada nunca teria o aviso.
        gravado["porta"] = "clone" if GIT else "npm"
        no_fio = enfeita and ui_mod is not None
        if pendente:  # so copia fora de dia segura a versao: ela diz o que o projeto tem
            if no_fio:
                print(ui_mod.trilho(ui_mod.aviso("!") + " a versão fica em %s até resolver o que está acima"
                                    % (gravado.get('versao') or 'nenhuma')))
            else:
                imprimir_detalhe("  ", f"versao fica em {gravado.get('versao') or 'nenhuma'} ate resolver o "
                                       "que esta acima", ui_mod)
        else:
            gravado.update(versao=versao, atualizado_em=dt.date.today().isoformat())
            gravado.pop("kit", None)  # o caminho e de cada maquina, e o kit.json pode ir ao git
            if no_fio:
                print(ui_mod.trilho(ui_mod.ok("✓") + " versão gravada no projeto: " + versao))
            else:
                imprimir_detalhe("  ", f"versao gravada: {versao}", ui_mod)
    if json.dumps(gravado, sort_keys=True) != antes and os.path.isdir(os.path.dirname(arq_versao)):
        with open(arq_versao, "w", encoding="utf-8") as f:  # so quando algo mudou: listas, versao ou porta
            json.dump(gravado, f, indent=1, ensure_ascii=False)
            f.write("\n")
    # O que so a IA faz (a lacuna da peca trocada, a tabela de preco): o fim diz o que colar
    trabalho = (["%d peça(s) trocada(s) têm lacunas para a IA preencher" % len(lacunas)] if lacunas else []) + (
        ["o preço dos modelos falta em " + precos["onde"]] if precos else [])
    frase = frase_de_atualizacao()
    if enfeita and ui_mod is not None:
        trabalho_tty = ([ui_mod.plural(len(lacunas), "peça trocada tem", "peças trocadas têm")
                         + " lacunas para a IA preencher"] if lacunas else []) + (
            ["o preço dos modelos em " + precos["onde"]] if precos else [])
        imprimir_final_tty(ui_mod, itens, pendente, avisos, feitos if a.aplicar else 0, a.aplicar,
                           agente=[precos["onde"]] if precos else [], trabalho=trabalho_tty, frase=frase)
    elif trabalho:
        print("Próximo passo — %s; cole no agente:" % " e ".join(trabalho))
        print("  " + frase)
    resultado["lacunas"] = [nome(proj, i["destino"]) for i in lacunas]
    resultado.update(codigo=1 if pendente or avisos else 0, avisos=[str(x) for x in avisos],
                     pendentes=[{"estado": i["estado"], "caminho": nome(proj, i["destino"])} for i in pendente])
    return resultado["codigo"]


if __name__ == "__main__":
    sys.exit(main())
