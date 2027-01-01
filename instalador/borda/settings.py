"""Settings: o settings.json do projeto, o allow e os hooks que ele deve ao do kit.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. Quem decide
se a regra alcança o script é o núcleo, em `nucleo/allows.py`; os comandos de hook, em `nucleo/hooks.py`;
a peça desligada, em `nucleo/estado.py`.
"""
import json
import os
from collections import namedtuple

from instalador.borda import fonte
from instalador.borda import gravacao
from instalador.nucleo.allows import citados, cobre, partes
from instalador.nucleo.estado import desligada
from instalador.nucleo.hooks import confere, entradas
from instalador.passos_ambiente import ha_aparte

# A regra do comando do ambiente à parte: ele vai pelo npx e não cita peça, e só quem tem grupo à parte a deve.
ALLOW_AMBIENTE = "Bash(npx @bsdesenv/prumo ambiente "

# Como o diagnóstico chama a regra que falta, e como o --aplicar a chama depois de posta, por lista do settings.json.
ROTULOS = {"allow": ("o allow do kit", "allow do kit posto"), "ask": ("a pergunta do kit", "pergunta do kit posta"),
           "deny": ("a proteção do kit", "proteção do kit posta")}

# As proteções do kit que cabem ao projeto: o deny das peças da trava, em .claude/ ou .opencode/.
PASTAS_DA_TRAVA = ("/.claude/", "/.opencode/")

# A guarda tem por segredo também o nome que termina em .env (prod.env), que o .env* não alcança. A regra dele vai a quem
# ainda tem a vizinha no deny: quem a tirou decidiu.
VIZINHAS_DO_ENV = {"Read(**/*.env)": "Read(**/.env*)", "Edit(**/*.env)": "Edit(**/.env*)"}


def ler_settings(caminho):
    """O settings.json como dict, ou None se falta, nao e JSON ou nao e objeto."""
    try:
        with open(caminho, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return None
    return cfg if isinstance(cfg, dict) else None


# O que a detecção acha para o settings.json: `linha` é o que o diagnóstico diz, `pendente` é o que segura a
# saída em 1, `feito` é a linha de quando o --aplicar grava (None: só à mão, que sai igual nos dois modos) e
# `dados` é o que a gravação precisa. A detecção devolve a lista e não grava.
Mudanca = namedtuple("Mudanca", "linha pendente feito dados")


def _no_diagnostico(mudancas):
    """A lista da detecção como o diagnóstico a dá: (linhas, pendentes), sem gravar."""
    return [m.linha for m in mudancas], [m.pendente for m in mudancas]


def _ler_cfg(caminho):
    """O settings.json do projeto: (texto, cfg)."""
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    return texto, json.loads(texto)


def allows_devidos(proj, itens, respostas):
    """O allow e o ask que o settings.json do projeto deve ao do kit: lista de (regra do kit, destino, lista). A
    regra do kit que cita peca ou instancia do manifesto presente no projeto e devida quando nenhuma
    regra do allow, do ask ou do deny do projeto a alcanca (cobre): sem ela, cada
    chamada ao script pede permissao, e o diagnostico nao acusava (o settings.json e instancia,
    copiado uma vez e nunca atualizado). A que o projeto pos em ask ou deny e escolha dele. O
    settings.local.json nao conta: e de cada dev, e o allow do time mora no settings.json. Peca fora
    (opcional desligado, runtime ausente) nao deve allow, nem a instancia de opcional desligado; a
    peca que falta e o --aplicar traz conta na mesma volta, como na fiacao. A regra do ambiente à parte
    (ALLOW_AMBIENTE) nao cita peca: e devida quando o kit.json (respostas, git.destinos) tem grupo à parte,
    pela mesma conta do que o projeto ja tem. A regra do kit cuja peca
    nao existe fica: tirar regravaria o settings.json de toda instalacao nova, e o opcional que o
    agente decide depois perderia o allow. As perguntas do kit (o ask,
    antes de gravar um servidor MCP) sao devidas quando nenhuma regra de ask ou de deny do projeto as
    alcanca: o allow do projeto nao conta, porque a pergunta vence o allow."""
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
    perguntas = regras(cfg, "ask") + regras(cfg, "deny")
    git = respostas.get("git") if isinstance(respostas.get("git"), dict) else {}
    aparte = ha_aparte(git["destinos"] if isinstance(git.get("destinos"), dict) else {})
    devidos = []
    for r in regras(kit, "ask"):
        if not any(cobre(x, r, destinos, proj) for x in perguntas):
            devidos.append((r, partes(r)[1], "ask"))
    # O deny das peças da trava e o do *.env: o do projeto que já alcança a regra vale, e as outras do deny são do projeto.
    deny_proj = regras(cfg, "deny")
    for r in regras(kit, "deny"):
        if (any(p in r for p in PASTAS_DA_TRAVA) or VIZINHAS_DO_ENV.get(r) in deny_proj) \
                and not any(cobre(x, r, destinos, proj) for x in deny_proj):
            devidos.append((r, partes(r)[1], "deny"))
    for r in regras(kit, "allow"):
        if aparte and r.startswith(ALLOW_AMBIENTE) and not any(cobre(x, r, destinos, proj) for x in locais):
            devidos.append((r, "o ambiente à parte", "allow"))
        for d in citados(r, destinos):
            dentro = estado[d] not in ("fora", "falta", "sobra") if d in estado else not desligada(instancias[d], respostas)
            if dentro and os.path.exists(os.path.join(proj, d)) and (r, d, "allow") not in devidos \
                    and not any(cobre(x, r, destinos, proj) for x in locais):
                devidos.append((r, d, "allow"))
    return devidos


def detectar_allows(proj, devidos):
    """O que falta de allow do kit no settings.json, pela regra do attribution: regrava so quando o resto
    fica byte a byte; senao, cada uma sai com o trecho exato a colar. Lista de Mudanca (dados: (lista, regra));
    nao grava."""
    texto, cfg = _ler_cfg(os.path.join(proj, ".claude", "settings.json"))
    perm = cfg.get("permissions", {})
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto and isinstance(perm, dict) \
        and isinstance(perm.get("allow", []), list) and isinstance(perm.get("ask", []), list)
    mudancas = []
    for r, d, lista in devidos:
        regra = json.dumps(r, ensure_ascii=False)
        falta, posto = ROTULOS[lista]
        if not canonico:
            mudancas.append(Mudanca(f"falta {falta} para {d}; a mao, porque o settings.json tem formato proprio: "
                                    f"colar em permissions.{lista}: {regra}", r, None, None))
        else:
            mudancas.append(Mudanca(f"falta {falta} para {d}; o --aplicar poe {regra}", r,
                                    f"{posto}, {regra}", (lista, r)))
    return mudancas


def aplicar_allows(proj, mudancas):
    """Poe no allow o que a detecção achou e grava o settings.json; o que ficou a mao sai como linha.
    Devolve (linhas, pendentes)."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    _, cfg = _ler_cfg(caminho)
    perm = cfg.get("permissions", {})
    linhas, pendentes, gravar = [], [], False
    for m in mudancas:
        if m.dados is None:
            linhas.append(m.linha)
            pendentes.append(m.pendente)
        else:
            lista, regra = m.dados
            cfg.setdefault("permissions", perm).setdefault(lista, []).append(regra)
            linhas.append(m.feito)
            gravar = True
    if gravar:
        gravacao.gravar_texto(caminho, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def acertar_allows(proj, devidos, aplicar):
    """Poe no allow a regra que ele deve ao do kit: a detecção diz o que muda, e o --aplicar grava.
    Devolve (linhas, pendentes)."""
    mudancas = detectar_allows(proj, devidos)
    return aplicar_allows(proj, mudancas) if aplicar else _no_diagnostico(mudancas)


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


def detectar_orfaos(proj, orfaos):
    """O que o settings.json tem de comando do formato antigo (so a execucao: `python3 "$CLAUDE_PROJECT_DIR/<peca>"`
    ou `"$CLAUDE_PROJECT_DIR/<peca>"`) e o comando que o modelo do kit tem para a peca, que confere. Regrava
    so quando a regravacao preserva o resto byte a byte, a regra do attribution; o comando em formato
    proprio, ou que o modelo nao tem, e o settings.json em formato proprio saem como linha para a mao.
    Lista de Mudanca (dados: ((evento, comando), comando novo)); nao grava."""
    texto, cfg = _ler_cfg(os.path.join(proj, ".claude", "settings.json"))
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto
    kit = ler_settings(os.path.join(fonte.KIT, "pecas", "claude", "settings.json")) or {}
    do_kit = [(ev, h["command"]) for ev, _, h in entradas(kit)]
    if isinstance(kit.get("statusLine"), dict) and isinstance(kit["statusLine"].get("command"), str):
        do_kit.append((None, kit["statusLine"]["command"]))
    mudancas = []
    for ev, c, d in orfaos:
        novos = [n for e, n in do_kit if confere(n, d) and f'"$CLAUDE_PROJECT_DIR/{d}"' in n and e == ev] \
            or [n for _, n in do_kit if confere(n, d) and f'"$CLAUDE_PROJECT_DIR/{d}"' in n]
        if c not in (f'python3 "$CLAUDE_PROJECT_DIR/{d}"', f'"$CLAUDE_PROJECT_DIR/{d}"') or not novos:
            mudancas.append(Mudanca(f"hook aponta para peca fora, tirar a entrada: {c}", c, None, None))
            continue
        o_que = f"hook que barra, a peca {d} esta fora"
        if not canonico:
            mudancas.append(Mudanca(f"{o_que}; a mao, porque o settings.json tem formato proprio: trocar o comando "
                                    f"{json.dumps(c, ensure_ascii=False)} por {json.dumps(novos[0], ensure_ascii=False)}",
                                    c, None, None))
        else:
            mudancas.append(Mudanca(f"{o_que}; o --aplicar troca o comando por {json.dumps(novos[0], ensure_ascii=False)}",
                                    c, f"comando que barra trocado, {d} em {ev or 'statusLine'}: confere a peca antes de rodar",
                                    ((ev, c), novos[0])))
    return mudancas


def aplicar_orfaos(proj, mudancas):
    """Troca os comandos que a detecção achou e grava o settings.json; o que ficou a mao sai como linha.
    Devolve (linhas, pendentes): todo comando que barra segura a saida em 1."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    _, cfg = _ler_cfg(caminho)
    linhas, pendentes, trocas = [], [], {}
    for m in mudancas:
        if m.dados is None:
            linhas.append(m.linha)
            pendentes.append(m.pendente)
        else:
            trocas[m.dados[0]] = m.dados[1]
            linhas.append(m.feito)
    if trocas:
        alvos = [(ev, h) for ev, _, h in entradas(cfg)]
        if isinstance(cfg.get("statusLine"), dict):
            alvos.append((None, cfg["statusLine"]))
        for ev, h in alvos:
            if (ev, h.get("command")) in trocas:
                h["command"] = trocas[(ev, h["command"])]
        gravacao.gravar_texto(caminho, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def trocar_orfaos(proj, orfaos, aplicar):
    """Troca o comando do formato antigo pelo que o modelo do kit tem para a peca: a detecção diz o que
    muda, e o --aplicar grava. Devolve (linhas, pendentes)."""
    mudancas = detectar_orfaos(proj, orfaos)
    return aplicar_orfaos(proj, mudancas) if aplicar else _no_diagnostico(mudancas)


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


def detectar_hooks(proj, devidos):
    """O que falta ao settings.json do que ele deve ao do kit nos hooks. Regrava so quando a regravacao
    preserva o resto byte a byte, a regra do attribution; senao, cada falta sai com o trecho exato a colar.
    Lista de Mudanca (dados: (evento, peca, regra, hook, falta)); nao grava."""
    texto, cfg = _ler_cfg(os.path.join(proj, ".claude", "settings.json"))
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto
    mudancas = []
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
            mudancas.append(Mudanca(f"{o_que}; a mao, porque o settings.json tem formato proprio: colar {trecho}",
                                    d, None, None))
        else:
            mudancas.append(Mudanca(f"{o_que}; o --aplicar regrava", d, feito, (ev, d, regra, hook, falta)))
    return mudancas


def aplicar_hooks(proj, mudancas):
    """Liga o que a detecção achou e grava o settings.json; o que ficou a mao sai como linha. A fiacao
    entra na regra de mesmo matcher, ou numa regra nova igual a do kit. Devolve (linhas, pendentes)."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    _, cfg = _ler_cfg(caminho)
    linhas, pendentes, gravar = [], [], False
    for m in mudancas:
        if m.dados is None:
            linhas.append(m.linha)
            pendentes.append(m.pendente)
            continue
        ev, d, regra, hook, falta = m.dados
        regras = cfg.get("hooks", {}).get(ev, [])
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
        linhas.append(m.feito)
        gravar = True
    if gravar:
        gravacao.gravar_texto(caminho, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def ligar_hooks(proj, devidos, aplicar):
    """Leva ao settings.json o que ele deve ao do kit nos hooks: a detecção diz o que muda, e o --aplicar
    grava. Devolve (linhas, pendentes)."""
    mudancas = detectar_hooks(proj, devidos)
    return aplicar_hooks(proj, mudancas) if aplicar else _no_diagnostico(mudancas)


# As chaves da espera do limite de uso: o kit as põe no env do settings.json, e o projeto recebe as que não tem.
PREFIXO_ESPERA = "CLAUDE_CODE_RETRY_WATCHDOG"


def env_devido(proj):
    """As chaves CLAUDE_CODE_RETRY_WATCHDOG* do env do settings.json do kit que o do projeto não tem: lista de
    (chave, valor). A que o projeto tem, com qualquer valor, é escolha dele ("0" desliga a espera). Lida do kit e
    não de lista fixa: kit sem env não deve nada. Env ausente no projeto nasce; env que não é objeto vira pendência."""
    kit = ler_settings(os.path.join(fonte.KIT, "pecas", "claude", "settings.json"))
    cfg = ler_settings(os.path.join(proj, ".claude", "settings.json"))
    if kit is None or cfg is None or not isinstance(kit.get("env"), dict):
        return []
    do_projeto = cfg["env"] if isinstance(cfg.get("env"), dict) else {}
    return [(k, v) for k, v in kit["env"].items() if k.startswith(PREFIXO_ESPERA) and k not in do_projeto]


def detectar_env(proj, devidos):
    """O que falta de chave da espera no settings.json. Regrava só quando a regravação preserva o resto byte a byte
    e o env é objeto, a regra do attribution; senão, cada chave sai com o trecho exato a colar. Lista de Mudanca
    (dados: (chave, valor)); não grava."""
    texto, cfg = _ler_cfg(os.path.join(proj, ".claude", "settings.json"))
    canonico = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n" == texto and isinstance(cfg.get("env", {}), dict)
    mudancas = []
    for k, v in devidos:
        trecho = f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}"
        if not canonico:
            mudancas.append(Mudanca(f"falta {k} em env; a mao, porque o settings.json tem formato proprio ou env nao e objeto: "
                                    f"colar em env: {trecho}", k, None, None))
        else:
            mudancas.append(Mudanca(f"falta {k} em env; o --aplicar poe {trecho}", k, f"env, {k} posto", (k, v)))
    return mudancas


def aplicar_env(proj, mudancas):
    """Põe no env as chaves que a detecção achou e grava o settings.json; o que ficou a mão sai como linha.
    Devolve (linhas, pendentes)."""
    caminho = os.path.join(proj, ".claude", "settings.json")
    _, cfg = _ler_cfg(caminho)
    linhas, pendentes, gravar = [], [], False
    for m in mudancas:
        if m.dados is None:
            linhas.append(m.linha)
            pendentes.append(m.pendente)
        else:
            k, v = m.dados
            cfg.setdefault("env", {})[k] = v
            linhas.append(m.feito)
            gravar = True
    if gravar:
        gravacao.gravar_texto(caminho, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return linhas, pendentes


def ligar_env(proj, devidos, aplicar):
    """Leva ao settings.json as chaves da espera que ele deve ao do kit: a detecção diz o que muda, e o --aplicar
    grava. Devolve (linhas, pendentes)."""
    mudancas = detectar_env(proj, devidos)
    return aplicar_env(proj, mudancas) if aplicar else _no_diagnostico(mudancas)
