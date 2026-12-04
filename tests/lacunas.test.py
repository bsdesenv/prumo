"""Prova a classe das lacunas dos modelos de shell, nos dois sentidos, e o inventario que falha fechado.

1. Todo `<...>` fora de comentario nos modelos de shell esta declarado em `lacunas` do maquina.json,
   ou esta na lista explicita do que nao e lacuna (NAO_LACUNA).
2. Toda lacuna declarada aparece fora de comentario: a que mora so num comentario nunca some da copia,
   porque o preenchimento nao a toca, e o instalador a cobraria para sempre.
3. O verificar-inventario.sh sai com erro sem `$skill/SKILL.md` e com o achador falhando.

Sai 1 se alguma prova falhou.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ORIGEM = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
INVENTARIO = os.path.join(ORIGEM, "pecas/scripts/verificar-inventario.sh")

# `<` seguido de qualquer coisa que nao seja espaco, ate o primeiro `>` da linha.
ANGULAR = re.compile(r"<[^<>\s][^<>\n]*>")

# O que casa o padrao e nao e lacuna: sintaxe de HTML/Vue que o script le, ou de shell.
# Por origem, o trecho exato. Entrada nova aqui e decisao: o trecho nao e para preencher.
NAO_LACUNA = {
    "pecas/scripts/verificar-documentacao.sh": [
        "<!-- cobre: *//p' | sed 's/ *-->",   # o sed que le o cabecalho `<!-- cobre: ... -->` dos capitulos
        "<!-- cobre: -->",                     # a mensagem que cita esse cabecalho
    ],
    "pecas/scripts/verificar-template.sh": [
        "<template[ >",                        # a regex awk que abre o bloco template do Vue
        "<\\/template>",                       # a que fecha
    ],
    "pecas/scripts/verificar-entrega.sh": [
        '<"*">',                               # o case que reconhece o valor ainda no formato `<...>`
    ],
}

falhas = []
total = [0]


def conferir(nome, ok):
    total[0] += 1
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def linhas_de_codigo(caminho):
    """(numero, linha) das linhas que nao sao comentario de shell."""
    with open(caminho, encoding="utf-8") as f:
        return [(n, l) for n, l in enumerate(f, 1) if not l.lstrip().startswith("#")]


with open(os.path.join(ORIGEM, "maquina.json"), encoding="utf-8") as f:
    MAQUINA = json.load(f)
MODELOS = [i for i in MAQUINA["instancias"] if i["origem"].endswith(".sh") and i.get("lacunas")]
conferir("ha modelos de shell com lacuna no manifesto", len(MODELOS) >= 5)

for inst in MODELOS:
    origem = inst["origem"]
    codigo = linhas_de_codigo(os.path.join(ORIGEM, origem))
    declaradas = inst["lacunas"]
    nao = NAO_LACUNA.get(origem, [])

    achados = []
    for n, linha in codigo:
        for m in ANGULAR.finditer(linha):
            if m.group(0) not in declaradas and m.group(0) not in nao:
                achados.append(f"{n}: {m.group(0)}")
    conferir(f"{origem}: todo <...> fora de comentario esta declarado ou na lista do que nao e lacuna",
             not achados)
    for a in achados:
        print(f"         {a}")

    so_comentario = [d for d in declaradas if not any(d in l for _, l in codigo)]
    conferir(f"{origem}: toda lacuna declarada aparece fora de comentario", not so_comentario)
    for d in so_comentario:
        print(f"         {d}")

for origem, trechos in NAO_LACUNA.items():
    codigo = linhas_de_codigo(os.path.join(ORIGEM, origem))
    sobra = [t for t in trechos if not any(t in l for _, l in codigo)]
    conferir(f"{origem}: a lista do que nao e lacuna so tem o que o modelo ainda usa", not sobra)
    for t in sobra:
        print(f"         {t}")

# O verificar-template.sh :60 so tinha a lacuna num comentario, e a lista que vale esta fixa na linha seguinte.
template = next(i for i in MAQUINA["instancias"] if i["origem"] == "pecas/scripts/verificar-template.sh")
conferir("a lacuna da lista das globais, so de comentario, saiu do manifesto",
         not any("globais" in d for d in template["lacunas"]))
inventario = next(i for i in MAQUINA["instancias"] if i["origem"] == "pecas/scripts/verificar-inventario.sh")
conferir("a lacuna do caminho da skill de inventario esta no manifesto",
         any(d.startswith("<caminho da skill de inventário") for d in inventario["lacunas"]))

# O inventario falha fechado. Um projeto de mentira: o modelo com o cabecalho preenchido e as
# categorias que o teste escolhe, no lugar dos exemplos.
TMP = tempfile.mkdtemp()
with open(INVENTARIO, encoding="utf-8") as f:
    texto = f.read()
cabeca = texto.split("# Exemplos.")[0]
cauda = texto[texto.index("printf '\\n'\n[ \"$falhas\""):]
cabeca = re.sub(r'^skill="<[^\n]*"$', 'skill="skill"', cabeca, flags=re.M)
assert 'skill="skill"' in cabeca


def projeto(nome, categorias, com_skill=True):
    """Monta TMP/nome/spec/_fontes/verificar-inventario.sh e devolve (saida, codigo) da execucao."""
    raiz = os.path.join(TMP, nome)
    pasta = os.path.join(raiz, "spec", "_fontes")
    os.makedirs(pasta)
    if com_skill:
        os.makedirs(os.path.join(raiz, "skill"))
        with open(os.path.join(raiz, "skill", "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("Citamos `FooController` aqui.\n")
    script = os.path.join(pasta, "verificar-inventario.sh")
    with open(script, "w", encoding="utf-8") as f:
        f.write(cabeca + categorias + "\n" + cauda)
    r = subprocess.run(["sh", script], capture_output=True, text=True)
    return r.stdout + r.stderr, r.returncode


CATEGORIA = "conferir \"controller\" '`[A-Z][A-Za-z]*Controller`' \\\n  \"%s\"\n"

saida, codigo = projeto("controle", CATEGORIA % "printf 'FooController\\n'")
conferir("controle: com a skill e o achador certo, o inventario sai 0", codigo == 0)

saida, codigo = projeto("sem-skill", CATEGORIA % "printf 'FooController\\n'", com_skill=False)
conferir("sem $skill/SKILL.md, o inventario sai com erro", codigo != 0 and "SKILL.md" in saida)

saida, codigo = projeto("achador-falha", CATEGORIA % "false")
conferir("com o achador falhando, o inventario sai com erro", codigo != 0 and "achador falhou" in saida)

saida, codigo = projeto("achador-lista-e-falha", CATEGORIA % "printf 'FooController\\n'; false")
conferir("o achador que lista o nome e depois falha tambem reprova", codigo != 0 and "achador falhou" in saida)

saida, codigo = projeto("achador-sai", CATEGORIA % "printf 'FooController\\n'; exit 3")
conferir("o achador que da exit tambem reprova", codigo != 0 and "achador falhou" in saida)

# O achador do modelo e um pipeline, e o sh POSIX nao tem pipefail: o find que erra no caminho sai 0 pelo sed.
PIPE = "find caminho-que-nao-existe -name '*.php' | sed 's#.*/##' | sed 's/\\.php//'"
saida, codigo = projeto("achador-pipeline", CATEGORIA % PIPE)
conferir("o achador em pipeline com caminho inexistente reprova e mostra a mensagem do find",
         codigo != 0 and "achador falhou" in saida and "No such file" in saida
         and "ok     controller" not in saida)

PIPE_OK = "find skill -name 'SKILL.md' | sed 's#.*/##' | sed 's/\\.md//'"
saida, codigo = projeto("achador-pipeline-ok", CATEGORIA % PIPE_OK)
conferir("o achador em pipeline que funciona nao reprova pela checagem nova", "achador falhou" not in saida)

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{total[0] - len(falhas)}/{total[0]} provas ok" + (f"; falharam: {', '.join(falhas)}" if falhas else ""))
sys.exit(1 if falhas else 0)
