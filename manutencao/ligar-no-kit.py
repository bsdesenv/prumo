#!/usr/bin/env python3
"""Monta, na raiz do kit, um .claude/ local que chama as fontes de pecas/ no lugar.

O .claude/ fica fora do git (.gitignore) e não instala o kit: nada de hook ou script é copiado,
então editar a fonte já muda o que roda aqui. O script grava:
- .claude/agents/: mecanico, levantamento, pleno e etapa, com o modelo do recomendado do instalador
  (o navegador fica fora: depende do MCP do Chrome);
- .claude/settings.json: o statusLine e os hooks do pecas/claude/settings.json, com os caminhos
  trocados para as fontes. Ficam fora os hooks que só fazem sentido em projeto: aviso-kit,
  aviso-travas, aviso-plano e aviso-delegacao. O permissions.deny ganha as quatro regras de agente
  que faltarem, sem apagar o resto de permissions. O env ganha as três chaves da espera do retry
  (CLAUDE_CODE_RETRY_WATCHDOG*) que faltarem: o valor que a pessoa já pôs fica. Se permissions não é dict,
  deny não é lista ou env não é objeto, o settings local fica intacto, a montagem avisa, e o --conferir acusa difere.
- core.hooksPath=.githooks no git da raiz, se a chave está vazia. Com outro valor, não troca: o
  --conferir acusa, porque sem ele a trava de genérico e o rodapé não rodam.
- remote.origin.fetch ganha refs/heads/main:refs/heads/main (sem +): a main local acompanha cada fetch, só por
  avanço rápido, e sem origin o ligar pula.

Nenhum dos hooks que entram depende de caminho de projeto: o safety-net lê o settings.json vizinho
dele (pecas/claude/), e o aviso-consumo acha o medidor pelo próprio caminho.

Uso, da raiz do kit:
  python3 manutencao/ligar-no-kit.py             monta (rodar de novo não muda nada)
  python3 manutencao/ligar-no-kit.py --conferir  diz se o .claude/ bate, alimenta cada hook, se a tabela
                                                 de preço existe (pecas/claude/precos.json, ou a PRUMO_PRECOS;
                                                 ela é do dono: escreve-se pela seção 0 da skill consumo), se
                                                 core.hooksPath é .githooks e se o origin tem o refspec da main
  --raiz <pasta>                                 monta em outra pasta (os testes usam isso)
  --help, -h                                     imprime este uso e sai 0, sem gravar
Argumento desconhecido e --raiz sem a pasta saem 2, sem gravar.
"""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from instalador.modelos import AGENTES_POR_PAPEL, trocar_model  # noqa: E402
from instalador.respostas import RECOMENDADO_MODELO  # noqa: E402

# O mapa de degraus é o do instalador, uma fonte só. O navegador sai: depende do MCP do Chrome e só existe com o opcional.
AGENTES = {os.path.basename(c)[:-3]: p for c, p in AGENTES_POR_PAPEL["claude"].items()
           if os.path.basename(c) != "navegador.md"}
FORA = ("aviso-kit.py", "aviso-travas.py", "aviso-plano.py", "aviso-delegacao.py")
GITHOOKS = ".githooks"
# As quatro regras de agente de pecas/claude/settings.json (permissions.deny): lista fixa aqui, igual à fonte.
REGRAS_AGENTE = ("Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)", "Agent(claude)")
# A espera do retry vem do env da fonte pelo prefixo. A de compactação (CLAUDE_CODE_AUTO_COMPACT_WINDOW) fica de fora:
# mudaria a sessão de quem desenvolve.
PREFIXO_ESPERA = "CLAUDE_CODE_RETRY_WATCHDOG"
DE = '"$CLAUDE_PROJECT_DIR/.claude/'
PARA = '"$CLAUDE_PROJECT_DIR/pecas/claude/'


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def agentes():
    """{caminho relativo: texto} dos agentes, com o modelo do recomendado no lugar da lacuna."""
    modelos = RECOMENDADO_MODELO["claude"]
    saida = {}
    for nome, papel in AGENTES.items():
        texto = ler(os.path.join(KIT, "pecas", "claude", "agents", nome + ".md"))
        saida[os.path.join(".claude", "agents", nome + ".md")] = trocar_model(texto, modelos[papel])
    return saida


def entra(comando):
    return not any(comando.endswith(f + '"') for f in FORA)


def configuracao():
    """O statusLine, os hooks e as chaves da espera do settings da fonte, sem os de projeto e com os caminhos da fonte."""
    base = json.loads(ler(os.path.join(KIT, "pecas", "claude", "settings.json")))
    hooks = {}
    for evento, grupos in base["hooks"].items():
        for grupo in grupos:
            itens = [dict(h) for h in grupo["hooks"] if entra(h["command"])]
            for h in itens:
                h["command"] = h["command"].replace(DE, PARA)
            if itens:
                hooks.setdefault(evento, []).append({**grupo, "hooks": itens})
    status = dict(base["statusLine"])
    status["command"] = status["command"].replace(DE, PARA)
    env = {k: v for k, v in base.get("env", {}).items() if k.startswith(PREFIXO_ESPERA)}
    return {"statusLine": status, "hooks": hooks, "env": env}


def fundir_deny(atual):
    """Põe no permissions.deny as REGRAS_AGENTE que faltam, sem repetir e depois das que já estavam.
    Devolve False, sem mexer em nada, se permissions não é dict ou deny não é lista."""
    perm = atual.get("permissions", {})
    deny = perm.get("deny", []) if isinstance(perm, dict) else None
    if not isinstance(perm, dict) or not isinstance(deny, list):
        return False
    perm["deny"] = deny + [r for r in REGRAS_AGENTE if r not in deny]
    atual["permissions"] = perm
    return True


def fundir_env(atual, espera):
    """Põe no env as chaves da espera que faltam, sem trocar a que a pessoa já tem. Devolve False, sem mexer
    em nada, se env não é dict."""
    env = atual.get("env", {})
    if not isinstance(env, dict):
        return False
    atual["env"] = {**env, **{k: v for k, v in espera.items() if k not in env}}
    return True


def arquivos(raiz):
    """{caminho absoluto: texto} do que o script escreveria. Do settings.json existente, guarda o resto.
    O texto do settings local é None quando permissions, deny ou env têm tipo errado: montar() não o grava, e o
    --conferir acusa, porque None nunca bate com o arquivo."""
    saida = {os.path.join(raiz, rel): t for rel, t in agentes().items()}
    caminho = os.path.join(raiz, ".claude", "settings.json")
    atual = {}
    if os.path.isfile(caminho):
        try:
            atual = json.loads(ler(caminho))
        except ValueError:
            atual = {}
    atual = atual if isinstance(atual, dict) else {}
    cfg = configuracao()
    espera = cfg.pop("env")
    atual.update(cfg)
    if not fundir_deny(atual) or not fundir_env(atual, espera):
        saida[caminho] = None
    else:
        saida[caminho] = json.dumps(atual, indent=2, ensure_ascii=False) + "\n"
    return saida


def montar(raiz):
    """Grava o que difere e devolve os caminhos que mudou. O settings local com permissions, deny ou env de tipo
    errado não é gravado: sai um aviso, e o arquivo fica como estava."""
    mudou = []
    for caminho, texto in arquivos(raiz).items():
        if texto is None:
            print("AVISO  %s: permissions, permissions.deny ou env com tipo errado: arquivo local mantido"
                  % os.path.relpath(caminho, raiz))
            continue
        if os.path.isfile(caminho) and ler(caminho) == texto:
            continue
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        mudou.append(caminho)
    return mudou


def entrada(evento, ferramenta, raiz):
    """Uma entrada inofensiva do evento: comando que só lista, subagente sem pedido, resposta curta."""
    e = {"session_id": "ligar-no-kit", "hook_event_name": evento, "cwd": raiz, "transcript_path": ""}
    if evento == "PreToolUse":
        e["tool_name"] = ferramenta
        e["tool_input"] = {"command": "ls"} if ferramenta == "Bash" else \
            {"subagent_type": "mecanico", "description": "x", "prompt": "Ler um arquivo."}
    elif evento == "PostToolUse":
        e.update(tool_name="Read", tool_input={}, tool_response="ok")
    elif evento == "SessionStart":
        e["source"] = "startup"
    elif evento == "UserPromptSubmit":
        e["prompt"] = "oi"
    return e


def tabela_de_preco():
    """A falha da tabela de preço, ou None. Vale a regra do medidor (precos_vencidos), que lê a mesma
    PRUMO_PRECOS: só a tabela ausente, ilegível ou sem modelo reprova; a vencida é do aviso-consumo."""
    spec = importlib.util.spec_from_file_location("medir_consumo", os.path.join(KIT, "pecas", "claude", "medir-consumo.py"))
    medidor = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stderr(io.StringIO()):  # o medidor avisa no stderr que a tabela falta
        spec.loader.exec_module(medidor)
    estado = medidor.precos_vencidos(medidor.CAMINHO_PRECOS)
    if estado and estado["motivo"] == "ausente":
        return "tabela de preço ausente: %s (escrever pela seção 0 da skill consumo, fora do git)" % medidor.CAMINHO_PRECOS
    return None


def git(raiz, *args):
    return subprocess.run(["git", "-C", raiz, *args], capture_output=True, text=True)


def repo_da_raiz(raiz):
    """Se a raiz é o topo do próprio repositório git. Uma pasta solta dentro de outro repositório não conta:
    gravar ali mexeria no git de outro."""
    p = git(raiz, "rev-parse", "--show-toplevel")
    return p.returncode == 0 and os.path.realpath(p.stdout.strip()) == os.path.realpath(raiz)


def hooks_atual(raiz):
    p = git(raiz, "config", "--local", "--get", "core.hooksPath")
    return p.stdout.strip() if p.returncode == 0 else ""


def ligar_hooks(raiz):
    """Grava core.hooksPath=.githooks se a chave está vazia. Com outro valor, não troca. Sem git na raiz, não
    grava nada. Devolve (falhou, linha para imprimir ou None)."""
    if not repo_da_raiz(raiz):
        return False, "sem repositório git na raiz: core.hooksPath não gravado"
    atual = hooks_atual(raiz)
    if atual == GITHOOKS:
        return False, None
    if atual:
        return False, "core.hooksPath é %s: não troquei (o --conferir acusa)" % atual
    p = git(raiz, "config", "--local", "core.hooksPath", GITHOOKS)
    if p.returncode != 0:
        return True, "FALHA ao gravar core.hooksPath: " + p.stderr.strip()
    return False, "gravou core.hooksPath=" + GITHOOKS


def falha_hooks(raiz):
    """A falha do core.hooksPath, ou None. Sem ele em .githooks, a trava de genérico e o rodapé não rodam."""
    if not repo_da_raiz(raiz):
        return "sem repositório git na raiz: a trava de genérico e o rodapé não rodam"
    atual = hooks_atual(raiz)
    if atual != GITHOOKS:
        return ("core.hooksPath é %s, não %s: a trava de genérico e o rodapé não rodam"
                % (atual or "vazio", GITHOOKS))
    return None


REFSPEC_MAIN = "refs/heads/main:refs/heads/main"


def linhas_fetch(raiz):
    p = git(raiz, "config", "--get-all", "remote.origin.fetch")
    return [linha.strip() for linha in p.stdout.splitlines()] if p.returncode == 0 else []


def tem_origin(raiz):
    """Se a raiz é topo de repositório com o remoto origin. Sem repositório na raiz, não tem: o git de fora não conta."""
    return repo_da_raiz(raiz) and "origin" in git(raiz, "remote").stdout.split()


def ligar_refspec_main(raiz):
    """Soma ao origin o refspec da main, se ainda não tem a linha exata. Sem origin, pula e diz isso numa linha.
    Devolve (falhou, linha para imprimir ou None)."""
    if not tem_origin(raiz):
        return False, "sem origin: refspec da main pulado"
    if REFSPEC_MAIN in linhas_fetch(raiz):
        return False, None
    p = git(raiz, "config", "--add", "remote.origin.fetch", REFSPEC_MAIN)
    if p.returncode != 0:
        return True, "FALHA ao gravar o refspec da main: " + p.stderr.strip()
    return False, "gravou remote.origin.fetch=" + REFSPEC_MAIN


def falha_refspec_main(raiz):
    """A falha do refspec da main no origin, ou None. Sem ele, a main local para de acompanhar o fetch. Sem origin, não falha."""
    if not tem_origin(raiz) or REFSPEC_MAIN in linhas_fetch(raiz):
        return None
    return ("remote.origin.fetch sem %s: a main local não acompanha o fetch (rodar python3 manutencao/ligar-no-kit.py)"
            % REFSPEC_MAIN)


def conferir(raiz):
    """As falhas: a tabela de preço que falta, o que não bate com o que o script escreveria, o core.hooksPath
    fora de .githooks, o refspec da main que falta no origin e o hook que não sai com 0."""
    falhas = [f for f in (tabela_de_preco(), falha_hooks(raiz), falha_refspec_main(raiz)) if f]
    for caminho, texto in arquivos(raiz).items():
        if not os.path.isfile(caminho) or ler(caminho) != texto:
            falhas.append("difere do que o script escreve: " + os.path.relpath(caminho, raiz))
    if falhas:
        return falhas
    cfg = json.loads(ler(os.path.join(raiz, ".claude", "settings.json")))
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "CLAUDE_PROJECT_DIR": KIT, "TMPDIR": tmp}
        comandos = [("statusLine", None, cfg["statusLine"]["command"])]
        for evento, grupos in cfg["hooks"].items():
            for g in grupos:
                comandos += [(evento, g.get("matcher", "Bash").split("|")[0], h["command"]) for h in g["hooks"]]
        for evento, ferramenta, cmd in comandos:
            if evento == "statusLine":
                dado = {"session_id": "ligar-no-kit", "cwd": raiz, "model": {"display_name": "x"}}
            else:
                dado = entrada(evento, "Agent" if ferramenta == "Agent" else ferramenta, raiz)
            p = subprocess.run(cmd, shell=True, input=json.dumps(dado), capture_output=True, text=True,
                               cwd=KIT, env=env, timeout=60)
            if p.returncode != 0:
                falhas.append("saiu com %d: %s %s" % (p.returncode, evento, cmd))
    return falhas


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    raiz, conferindo, i = KIT, False, 0
    while i < len(argv):
        if argv[i] == "--conferir":
            conferindo = True
        elif argv[i] == "--raiz":
            if i + 1 >= len(argv) or argv[i + 1].startswith("-"):
                return recusar("--raiz pede uma pasta")
            raiz = os.path.abspath(argv[i + 1])
            i += 1
        else:
            return recusar("argumento desconhecido: " + argv[i])
        i += 1
    if conferindo:
        falhas = conferir(raiz)
        for f in falhas:
            print("FALHA  " + f)
        print("ligar-no-kit --conferir: %d falha(s)" % len(falhas))
        return 1 if falhas else 0
    mudou = montar(raiz)
    for c in mudou:
        print("gravou " + os.path.relpath(c, raiz))
    print("ligar-no-kit: %d arquivo(s) mudaram" % len(mudou))
    falhou, linha = ligar_hooks(raiz)
    if linha:
        print(linha, file=sys.stderr if falhou else sys.stdout)
    falhou_main, linha_main = ligar_refspec_main(raiz)
    if linha_main:
        print(linha_main, file=sys.stderr if falhou_main else sys.stdout)
    return 1 if falhou or falhou_main else 0


def recusar(motivo):
    """Diz o motivo e o uso no erro e sai 2, antes de gravar qualquer coisa."""
    print("ligar-no-kit: " + motivo, file=sys.stderr)
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
