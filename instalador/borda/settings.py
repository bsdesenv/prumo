"""Settings: o settings.json do projeto, e o allow que ele deve ao do kit.

Lê o projeto e o kit. O kit vem de `fonte.KIT` na hora da chamada, nunca por import de nome. Quem decide
se a regra alcança o script é o núcleo, em `nucleo/allows.py`; a peça desligada, em `nucleo/estado.py`.
"""
import json
import os

from instalador.borda import fonte
from instalador.nucleo.allows import citados, cobre
from instalador.nucleo.estado import desligada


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
