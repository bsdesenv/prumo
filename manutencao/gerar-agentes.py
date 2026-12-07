#!/usr/bin/env python3
"""Gera os agentes de cada runtime a partir da fonte única em manutencao/agentes/.

A fonte tem duas partes por agente:
- manutencao/agentes/<nome>.md: o corpo. Blocos <!--so claude--> ... <!--/so claude--> (e o mesmo para opencode)
  valem só no runtime nomeado. {{subagente_leitura}} vira o subagente de leitura desse runtime.
- manutencao/agentes/frontmatter/<runtime>/<nome>.yml: o cabeçalho que o runtime lê, com os delimitadores ---.
  Sem cabeçalho para um runtime, o agente não é gerado para ele (levantamento só existe no Claude).

A saída, pecas/claude/agents/<nome>.md e pecas/opencode/agents/<nome>.md, é gerada: não editar. Editar a fonte.

Uso, da raiz do kit:
  python3 manutencao/gerar-agentes.py              grava as saídas
  python3 manutencao/gerar-agentes.py --verificar  sai com 1 se alguma saída está defasada ou sobrando
  --help, -h                                       imprime este uso e sai 0, sem gravar
Argumento desconhecido sai 2, sem gravar.
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTE = os.path.join(RAIZ, "manutencao", "agentes")
# As saídas moram nas peças: o caminho relativo de cada uma (claude/agents/<nome>.md) parte daqui.
PECAS = os.path.join(RAIZ, "pecas")
RUNTIMES = ("claude", "opencode")
SUBAGENTE_DE_LEITURA = {"claude": "levantamento", "opencode": "explore"}
MARCA = re.compile(r"^\s*<!--(/?)so (claude|opencode)-->\s*$")
NOTA = "<!-- Gerado por manutencao/gerar-agentes.py a partir de manutencao/agentes/. Editar a fonte, não esta cópia. -->"
# Um corpo, mais de um agente (D12): a chave é o nome do agente; o valor, o corpo <valor>.md. Só as chaves daqui
# leem outro corpo, e cada uma continua precisando do próprio cabeçalho por runtime. O corpo sem cabeçalho não gera saída.
CORPO_COMPARTILHADO = {"juiz-forte": "juiz", "juiz-medio": "juiz"}


def corpo_do_runtime(texto, runtime, origem):
    """Tira os blocos de outro runtime e os marcadores, e troca o subagente de leitura."""
    saida, dentro = [], None
    for n, linha in enumerate(texto.split("\n"), 1):
        m = MARCA.match(linha)
        if m:
            fecha, alvo = m.group(1) == "/", m.group(2)
            if fecha:
                if dentro != alvo:
                    raise ValueError(f"{origem}:{n}: fechamento de {alvo} sem abertura correspondente")
                dentro = None
            else:
                if dentro is not None:
                    raise ValueError(f"{origem}:{n}: bloco {alvo} aberto dentro de {dentro}")
                dentro = alvo
            continue
        if dentro is None or dentro == runtime:
            saida.append(linha)
    if dentro is not None:
        raise ValueError(f"{origem}: bloco {dentro} sem fechamento")
    corpo = "\n".join(saida).replace("{{subagente_leitura}}", SUBAGENTE_DE_LEITURA[runtime])
    corpo = re.sub(r"\n{3,}", "\n\n", corpo)  # bloco removido não deixa linha em branco sobrando
    if "{{" in corpo:
        raise ValueError(f"{origem}: placeholder {{{{...}}}} sem valor para {runtime}")
    return corpo


def gerar(runtime, nome):
    """Texto da saída de um agente para um runtime, ou None se a fonte não tem cabeçalho dele."""
    cabecalho = os.path.join(FONTE, "frontmatter", runtime, nome + ".yml")
    if not os.path.isfile(cabecalho):
        return None
    with open(cabecalho, encoding="utf-8") as f:
        fm = f.read()
    if not fm.startswith("---\n") or "\n---\n" not in fm[4:]:
        raise ValueError(f"{cabecalho}: cabeçalho sem delimitadores ---")
    corpo_nome = CORPO_COMPARTILHADO.get(nome, nome)
    with open(os.path.join(FONTE, corpo_nome + ".md"), encoding="utf-8") as f:
        texto = f.read()
    corpo = corpo_do_runtime(texto, runtime, corpo_nome + ".md")
    return fm.rstrip("\n") + "\n\n" + NOTA + "\n\n" + corpo.strip("\n") + "\n"


def saidas():
    """{caminho relativo à raiz: texto} de tudo que a fonte produz."""
    nomes = sorted(set(f[:-3] for f in os.listdir(FONTE) if f.endswith(".md")) | set(CORPO_COMPARTILHADO))
    mapa = {}
    for runtime in RUNTIMES:
        for nome in nomes:
            texto = gerar(runtime, nome)
            if texto is not None:
                mapa[f"{runtime}/agents/{nome}.md"] = texto
    return mapa


def verificar(mapa):
    problemas = []
    for rel, texto in sorted(mapa.items()):
        caminho = os.path.join(PECAS, rel)
        if not os.path.isfile(caminho):
            problemas.append(f"falta {rel}")
            continue
        with open(caminho, encoding="utf-8") as f:
            if f.read() != texto:
                problemas.append(f"defasada {rel}")
    for runtime in RUNTIMES:
        pasta = os.path.join(PECAS, runtime, "agents")
        if not os.path.isdir(pasta):
            continue
        for arquivo in sorted(os.listdir(pasta)):
            if f"{runtime}/agents/{arquivo}" not in mapa:
                problemas.append(f"sobra {runtime}/agents/{arquivo} (a fonte não produz)")
    for p in problemas:
        print(p)
    if not problemas:
        print(f"agentes: {len(mapa)} saídas em dia com a fonte")
    return 1 if problemas else 0


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    desconhecidos = [a for a in argv if a != "--verificar"]
    if desconhecidos:
        print("gerar-agentes: argumento desconhecido: " + desconhecidos[0], file=sys.stderr)
        print(__doc__.strip(), file=sys.stderr)
        return 2
    mapa = saidas()
    if "--verificar" in argv:
        return verificar(mapa)
    for rel, texto in sorted(mapa.items()):
        with open(os.path.join(PECAS, rel), "w", encoding="utf-8") as f:
            f.write(texto)
        print("gerado", rel)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
