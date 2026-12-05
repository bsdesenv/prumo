"""Settings: o settings.json do projeto, o allow e os hooks que ele deve ao do kit.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. Quem decide
se a regra alcança o script é o núcleo, em `nucleo/allows.py`; os comandos de hook, em `nucleo/hooks.py`;
a peça desligada, em `nucleo/estado.py`.
"""
import json
import os

from instalador.borda import fonte
from instalador.borda.diagnostico import copiar
from instalador.borda.projeto import sinais
from instalador.nucleo.allows import citados, cobre
from instalador.nucleo.caminhos import nome
from instalador.nucleo.estado import desligada
from instalador.nucleo.hooks import confere, entradas


def ler_settings(caminho):
    """O settings.json como dict, ou None se falta, nao e JSON ou nao e objeto."""
    try:
        with open(caminho, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return None
    return cfg if isinstance(cfg, dict) else None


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
    kit = ler_settings(os.path.join(fonte.KIT, "pecas", "claude", "settings.json"))
    cfg = ler_settings(os.path.join(proj, ".claude", "settings.json"))
    if kit is None or cfg is None:
        return []

    def regras(c, chave):
        p = c.get("permissions") if isinstance(c.get("permissions"), dict) else {}
        return [r for r in (p.get(chave) if isinstance(p.get(chave), list) else []) if isinstance(r, str)]
    estado = {os.path.relpath(i["destino"], proj): i["estado"] for i in itens}
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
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
    with open(os.path.join(fonte.KIT, "maquina.json"), encoding="utf-8") as f:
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
    kit = ler_settings(os.path.join(fonte.KIT, "pecas", "claude", "settings.json")) or {}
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
    kit = ler_settings(os.path.join(fonte.KIT, "pecas", "claude", "settings.json"))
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
