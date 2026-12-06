#!/usr/bin/env python3
"""Grava no site a saída real das peças que a página mostra: a trava de comando, o commit barrado
pela spec, o portão de entrega, o validador do plano e o medidor de consumo.

Cada cenário monta um projeto descartável num diretório temporário, roda a peça do kit (pecas/) como
o projeto a rodaria e grava o que ela imprimiu no <pre data-demo="NOME"> do docs/site/index.html.
Nada vem de sessão ou projeto real: o plano é uma fixture do verificador e o consumo é uma sessão
sintética, com a tabela de preço do harness do medidor. Assim a página não mostra saída escrita à mão,
e a saída que mudar no kit muda no site.

Uso: python3 manutencao/gerar-demonstracoes.py             # regrava o site
     python3 manutencao/gerar-demonstracoes.py --conferir  # sai 1 se o site divergir (tests/site.test.sh)
     python3 manutencao/gerar-demonstracoes.py --help      # imprime este uso e sai 0, sem gravar (também -h)
Argumento desconhecido sai 2, sem gravar.
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "docs", "site", "index.html")
PECAS = os.path.join(RAIZ, "pecas")
GIT_LIMPO = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}  # dentro de hook, GIT_DIR miraria o kit


def rodar(cmd, cwd, entrada=None, env=None):
    """Saída e erro juntos, como o terminal mostraria."""
    r = subprocess.run(cmd, cwd=cwd, input=entrada, capture_output=True, text=True, timeout=120,
                       env={**GIT_LIMPO, **(env or {})})
    return (r.stdout + r.stderr).rstrip("\n")


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=GIT_LIMPO)


def projeto(tmp, nome="loja"):
    raiz = os.path.join(tmp, nome)
    os.makedirs(raiz)
    git(raiz, "init", "-q")
    git(raiz, "config", "user.name", "Dev")
    git(raiz, "config", "user.email", "dev@exemplo.invalid")
    git(raiz, "config", "commit.gpgsign", "false")
    return raiz


def escrever(raiz, caminho, texto):
    arq = os.path.join(raiz, caminho)
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        f.write(texto)


def trava(tmp):
    """O safety-net recebe o pedido de Bash da IA, como no PreToolUse, e barra antes do shell."""
    raiz = projeto(tmp)
    pedido = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf src/relatorios"}})
    saida = rodar(["sh", os.path.join(PECAS, "claude", "hooks", "safety-net.sh")], raiz, pedido,
                  {"SAFETY_NET_LOG": os.path.join(tmp, "safety-net.log")})
    return "# a IA pede: rm -rf src/relatorios", saida


def commit(tmp):
    """Rota nova sem a spec junto: o commit-msg chama o spec-acompanha, e o commit não sai."""
    raiz = projeto(tmp)
    hooks = os.path.join(raiz, "spec", "_fontes", "hooks")
    os.makedirs(hooks)
    for h in ("commit-msg", "spec-acompanha"):
        shutil.copy(os.path.join(PECAS, "hooks", h), hooks)
    acompanha = os.path.join(hooks, "spec-acompanha")
    with open(acompanha, encoding="utf-8") as f:
        texto = f.read()
    texto, n = re.subn(r"GATILHOS=\(\n.*?\n\)", 'GATILHOS=(\n  "src/router/|spec/produto.md|mapa de telas e perfis|*"\n)',
                       texto, count=1, flags=re.S)
    if n != 1:
        sys.exit("gerar-demonstracoes: o bloco GATILHOS do spec-acompanha mudou de forma")
    with open(acompanha, "w", encoding="utf-8") as f:
        f.write(texto)
    for h in os.listdir(hooks):
        os.chmod(os.path.join(hooks, h), 0o755)
    escrever(raiz, "spec/produto.md", "# Produto\n\n## Telas\n\n- /pedidos: lista de pedidos\n")
    escrever(raiz, "src/router/rotas.mjs", "export const rotas = [{ path: '/pedidos' }];\n")
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", "chore: base")
    git(raiz, "config", "core.hooksPath", "spec/_fontes/hooks")
    escrever(raiz, "src/router/rotas.mjs", "export const rotas = [{ path: '/pedidos' }, { path: '/relatorios' }];\n")
    git(raiz, "add", "src")
    mensagem = "feat(relatorio): tela de relatorios"
    return f'$ git commit -m "{mensagem}"', rodar(["git", "commit", "-q", "-m", mensagem], raiz)


def entrega(tmp):
    """O portão roda todas as etapas e mostra só a que falhou. O lint é uma regra da casa, em shell,
    para a saída não depender da versão de ferramenta nenhuma."""
    raiz = projeto(tmp)
    os.makedirs(os.path.join(raiz, "spec", "_fontes"))
    shutil.copy(os.path.join(PECAS, "scripts", "verificar-entrega.sh"), os.path.join(raiz, "spec", "_fontes"))
    escrever(raiz, "scripts/lint.sh", "#!/bin/sh\n# Regra da casa: console.log não entra no código.\n"
             "! grep -Hn 'console\\.log' \"$@\"\n")
    escrever(raiz, "src/pedido.mjs", "export const total = (itens) => itens.length;\n")
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", "chore: base")
    escrever(raiz, "src/relatorio.mjs", "export function filtrar(pedidos, de, ate) {\n"
             "  console.log(pedidos);\n  return pedidos.filter((p) => p.data >= de && p.data <= ate);\n}\n")
    env = {"ENTREGA_LINT": "sh scripts/lint.sh", "ENTREGA_LINT_PASTAS": "src", "ENTREGA_LINT_EXTENSOES": "mjs",
           "ENTREGA_FORMATADOR": "", "ENTREGA_FORMATADOR_PASTAS": "", "ENTREGA_FORMATADOR_EXTENSOES": "",
           "ENTREGA_INVENTARIO": "", "ENTREGA_DOCUMENTACAO": "", "ENTREGA_PREAMBULO": ""}
    return "$ sh spec/_fontes/verificar-entrega.sh", rodar(["sh", "spec/_fontes/verificar-entrega.sh"], raiz, env=env)


def plano(tmp):
    """Uma fixture que reprova: o mesmo arquivo em duas frentes."""
    raiz = projeto(tmp)
    destino = os.path.join(raiz, "spec", "features", "pedidos.md")
    os.makedirs(os.path.dirname(destino))
    shutil.copy(os.path.join(PECAS, "scripts", "fixtures", "plano", "reprova-arquivo-em-duas-frentes.md"), destino)
    cmd = ["sh", os.path.join(PECAS, "scripts", "verificar-plano.sh"), "spec/features/pedidos.md"]
    return "$ sh spec/_fontes/verificar-plano.sh spec/features/pedidos.md", rodar(cmd, raiz)


CONSUMO_LINHAS = ("== CLAUDE CODE", "chamadas de API", "COMPOSICAO DO CUSTO", "SAIDA por agente", "DELEGACAO")


def consumo(tmp):
    """Uma sessão sintética: doze chamadas da sessão principal e oito de um subagente leve."""
    raiz = projeto(tmp)
    casa = os.path.join(tmp, "casa")
    pasta = os.path.join(casa, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(raiz)))
    os.makedirs(os.path.join(pasta, "sessao-1", "subagents"))

    def linha(mid, modelo, lido, gravado, saida, hora, lateral, esforco):
        o = {"type": "assistant", "timestamp": f"2026-11-20T{hora}Z", "effort": esforco,
             "message": {"id": mid, "model": modelo, "content": [{"type": "text", "text": "ok"}],
                         "usage": {"cache_read_input_tokens": lido, "cache_creation_input_tokens": gravado,
                                   "input_tokens": 10, "output_tokens": saida}}}
        if lateral:
            o["isSidechain"] = True
        return json.dumps(o)

    principal = [linha(f"m{n}", "claude-opus-5-5", 40000 + n * 6000, 3000, 1500, f"12:{n:02d}:00", False, "high")
                 for n in range(12)]
    sub = [linha(f"s{n}", "claude-haiku-5-5", 9000 + n * 2000, 1500, 800, f"12:{n:02d}:30", True, "medium")
           for n in range(8)]
    escrever(pasta, "sessao-1.jsonl", "\n".join(principal) + "\n")
    escrever(pasta, "sessao-1/subagents/agent-a1.jsonl", "\n".join(sub) + "\n")
    precos = {"fonte": "https://platform.claude.com/docs/en/about-claude/pricing",
              "conferido_em": dt.date.today().isoformat(), "unidade": "US$ por milhão de tokens",
              "gravacao": {"5m": 1.25, "1h": 2.0},
              "modelos": {"claude-opus-5-5": {"entrada": 4, "saida": 20, "leitura": 0.2},
                          "claude-haiku-5-5": {"entrada": 0.1, "saida": 0.5, "leitura": 0.01}}}
    escrever(tmp, "precos.json", json.dumps(precos))
    saida = rodar(["python3", os.path.join(PECAS, "claude", "medir-consumo.py")], raiz,
                  env={"HOME": casa, "PRUMO_PRECOS": os.path.join(tmp, "precos.json")})
    linhas, anterior = [], -1
    for i, l in enumerate(saida.splitlines()):
        if l.startswith(CONSUMO_LINHAS):
            if linhas and i != anterior + 1:
                linhas.append("\x00…")  # trecho: as linhas puladas viram uma reticência
            linhas.append(l)
            anterior = i
    if len(linhas) < len(CONSUMO_LINHAS):
        sys.exit("gerar-demonstracoes: o medidor não imprimiu as linhas esperadas:\n" + saida)
    return "$ python3 .claude/medir-consumo.py", "\n".join(linhas)


CENARIOS = {"trava": trava, "commit": commit, "entrega": entrega, "plano": plano, "consumo": consumo}


def em_html(prompt, saida):
    """Escapa, troca o vermelho ANSI pela classe do site e tira o resto das cores."""
    corpo = html.escape(saida, quote=False)
    corpo = corpo.replace("\x1b[31m", '<span class="r">').replace("\x1b[0m", "</span>")
    corpo = re.sub(r"\x1b\[[0-9;]*m", "", corpo)
    corpo = corpo.replace("\x00…", '<span class="d">…</span>')
    if prompt.startswith("#"):
        topo = f'<span class="d">{html.escape(prompt, quote=False)}</span>'
    else:
        topo = f'<span class="p"><b>$</b>{html.escape(prompt[1:], quote=False)}</span>'
    return topo + "\n" + corpo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    desconhecidos = [a for a in argv if a != "--conferir"]
    if desconhecidos:
        print("gerar-demonstracoes: argumento desconhecido: " + desconhecidos[0], file=sys.stderr)
        print(__doc__.strip(), file=sys.stderr)
        return 2
    conferir = "--conferir" in argv
    with open(SITE, encoding="utf-8") as f:
        pagina = f.read()
    nova = pagina
    for nome, cenario in CENARIOS.items():
        with tempfile.TemporaryDirectory() as tmp:
            prompt, saida = cenario(tmp)
        if not saida:
            sys.exit(f"gerar-demonstracoes: o cenário {nome} não imprimiu nada")
        nova, n = re.subn(rf'(<pre data-demo="{nome}"[^>]*>)(.*?)(</pre>)',
                          lambda m: m.group(1) + em_html(prompt, saida) + m.group(3), nova, count=1, flags=re.S)
        if n != 1:
            sys.exit(f'gerar-demonstracoes: o site não tem <pre data-demo="{nome}">')
    if conferir:
        if nova != pagina:
            print("gerar-demonstracoes: o site mostra uma saída que as peças já não imprimem; "
                  "rode python3 manutencao/gerar-demonstracoes.py")
            sys.exit(1)
        print(f"gerar-demonstracoes: as {len(CENARIOS)} demonstrações do site batem com as peças")
        return 0
    if nova != pagina:
        with open(SITE, "w", encoding="utf-8") as f:
            f.write(nova)
    print(f"gerar-demonstracoes: {len(CENARIOS)} demonstrações gravadas em {os.path.relpath(SITE, RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
