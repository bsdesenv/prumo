"""Hooks: os comandos de hook do settings.json, lidos como dado.

Decide sobre o dict do settings.json que a borda já leu: separa os hooks com comando e diz se um comando
confere a peça antes de rodar. Não lê o disco nem fala com a tela.
"""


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
