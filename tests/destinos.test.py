#!/usr/bin/env python3
"""Prova do contrato Destinos (instalador/destinos.py, AC-2100): atalhos, fora, liberar, mensagem e rotulos.

Os grupos vêm da chave grupos do maquina.json, e GRUPOS_PADRAO tem de ser a mesma coisa. MAQUINA_JSON aponta
para outra copia, como no manifesto. As funções legadas rodam com a escrita barrada: nada grava.
"""
import builtins
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

from instalador import destinos as D  # noqa: E402

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ordenado(lista):
    return sorted(lista)


def levanta(fn, *args):
    try:
        fn(*args)
    except D.ErroDestinos:
        return True
    return False


m = json.loads(ler(os.environ.get("MAQUINA_JSON", os.path.join(AQUI, "maquina.json"))))
grupos = m["grupos"]
JUNTO, SPEC, MAQ = D.ATALHOS["junto"], D.ATALHOS["spec"], D.ATALHOS["maquina"]

conferir("a chave grupos do maquina.json é GRUPOS_PADRAO, com os quatro grupos",
         grupos == D.GRUPOS_PADRAO and ordenado(grupos) == ["agente", "instrucoes", "planos", "spec"])
conferir("ignorar do manifesto segue igual (time docs/, escolha com os sete caminhos)",
         m["ignorar"]["time"] == ["docs/"] and len(m["ignorar"]["escolha"]) == 7)

# Atalho junto: tudo com o projeto
lib, apesar = D.liberar(JUNTO, grupos)
conferir("junto: sem linha no info/exclude e sem fora",
         D.linhas_exclude(JUNTO, grupos) == [] and D.fora(JUNTO, grupos) == [])
conferir("junto: o liberar leva spec, agente e instruções na grafia do pre-commit; docs/plans/ vai ao versionar_apesar",
         ordenado(lib) == ordenado(["spec/", ".claude/", ".opencode/", ".mcp.json", "opencode.json",
                                    "CLAUDE.md", "AGENTS.md"])
         and apesar == ["docs/plans/"])
conferir("junto: mensagem kit e rótulo do atalho",
         D.mensagem(JUNTO) == "kit" and D.rotulo(JUNTO) == D.ROTULOS["junto"])

# Atalho spec: a spec junto, o resto só nesta máquina
conferir("spec: o info/exclude leva planos, agente e instruções, e o spec/ não",
         ordenado(D.linhas_exclude(SPEC, grupos)) == ordenado(
             ["docs/plans/", "spec/estado.md", ".claude", ".opencode", ".mcp.json", "opencode.json",
              "CLAUDE.md", "AGENTS.md"]))
conferir("spec com planos maquina: o fora barra só o spec/estado.md do grupo spec, e o spec/ não sai do git",
         "spec/" not in D.fora(SPEC, grupos) and "spec/estado.md" in D.fora(SPEC, grupos)
         and ordenado(D.fora(SPEC, grupos)) == ordenado(
             ["spec/estado.md", "docs/plans/", ".claude/", ".opencode/", ".mcp.json", "opencode.json",
              "CLAUDE.md", "AGENTS.md"]))
conferir("spec: o liberar leva só o spec/ e nada vai ao versionar_apesar",
         D.liberar(SPEC, grupos) == (["spec/"], []))
conferir("spec: mensagem neutra e o rótulo do atalho é A spec junto, o resto só nesta máquina",
         D.mensagem(SPEC) == "neutra" and D.rotulo(SPEC) == "A spec junto, o resto só nesta máquina")

# Atalho maquina: tudo só nesta máquina
conferir("maquina: o info/exclude e o fora cobrem spec/ e docs/plans/, sem repetir o spec/estado.md",
         ordenado(D.linhas_exclude(MAQ, grupos)) == ordenado(
             ["spec/", "docs/plans/", ".claude", ".opencode", ".mcp.json", "opencode.json", "CLAUDE.md",
              "AGENTS.md"])
         and ordenado(D.fora(MAQ, grupos)) == ordenado(
             ["spec/", "docs/plans/", ".claude/", ".opencode/", ".mcp.json", "opencode.json", "CLAUDE.md",
              "AGENTS.md"]))
conferir("maquina: liberar vazio, mensagem neutra e rótulo do atalho",
         D.liberar(MAQ, grupos) == ([], []) and D.mensagem(MAQ) == "neutra"
         and D.rotulo(MAQ) == D.ROTULOS["maquina"])

# Nenhuma linha vai ao .gitignore; docs/ fora de docs/plans/ não é tocado
saidas = []
for atalho in (JUNTO, SPEC, MAQ):
    saidas += D.linhas_exclude(atalho, grupos) + D.fora(atalho, grupos) + sum(D.liberar(atalho, grupos), [])
conferir("nenhuma linha vai ao .gitignore, e o docs/ fora de docs/plans/ não é tocado",
         not any(".gitignore" in s for s in saidas)
         and not any(s.startswith("docs/") and not s.startswith("docs/plans/") for s in saidas))

# Combinação recusada: spec só nesta máquina com os planos no projeto
RECUSADO = {"spec": D.MAQUINA, "planos": D.PROJETO, "agente": D.MAQUINA, "instrucoes": D.MAQUINA}
conferir("spec maquina com planos projeto é recusada por linhas_exclude, fora e liberar",
         all(levanta(fn, RECUSADO, grupos) for fn in (D.linhas_exclude, D.fora, D.liberar)))
conferir("destino fora de projeto ou maquina, ou grupo faltando, também é recusado",
         levanta(D.fora, dict(JUNTO, spec="time"), grupos)
         and levanta(D.linhas_exclude, {"spec": D.PROJETO}, grupos))

# Combinações legadas: sem gravar nada, devolvem atalho ou Personalizado, e trava não muda o rótulo
real_open = builtins.open


def proibido(arquivo, modo="r", *args, **kwargs):
    if any(c in modo for c in "wax+"):
        raise AssertionError(f"escrita em {arquivo}")
    return real_open(arquivo, modo, *args, **kwargs)


legado = []
erro_legado = None
builtins.open = proibido
try:
    for ig in ("maquina", "time", "nao"):
        for ve in ("nenhum", "spec", "docs", "ambos"):
            for tr in (True, False):
                legado.append((ig, ve, tr, D.do_legado(ig, ve, tr, [])))
    com_lib = D.do_legado("maquina", "nenhum", True, ["meu/"])
    com_lib_spec = D.do_legado("maquina", "spec", False, ["x"])
except Exception as e:  # o teste quer saber se alguma legada escreveu ou levantou
    erro_legado = repr(e)
finally:
    builtins.open = real_open

conferir("as 24 combinações legadas rodam sem gravar nem levantar" + (f" ({erro_legado})" if erro_legado else ""),
         erro_legado is None and len(legado) == 24)
esperado = {("maquina", "nenhum"): D.ROTULOS["maquina"], ("maquina", "spec"): D.ROTULOS["spec"]}
ok_atalho = all(lab == esperado[(ig, ve)] for ig, ve, _, lab in legado if (ig, ve) in esperado)
ok_pers = all(lab.startswith("Personalizado: ") for ig, ve, _, lab in legado if (ig, ve) not in esperado)
trava_nao_muda = all(len({lab for ig2, ve2, _, lab in legado if (ig2, ve2) == (ig, ve)}) == 1
                     for ig, ve in {(a, b) for a, b, _, _ in legado})
conferir("legadas: maquina/nenhum e maquina/spec devolvem o atalho; o resto, Personalizado",
         ok_atalho and ok_pers)
conferir("legadas: o trava não muda o rótulo (sim e não dão o mesmo)", trava_nao_muda)
conferir("o caso com liberar à mão é Personalizado e leva o caminho",
         com_lib.startswith("Personalizado: ") and "meu/" in com_lib and com_lib_spec.startswith("Personalizado: "))

# O liberar casa por igualdade com a lista fixa do pre-commit (.claude/ com barra)
bloco = re.search(r"NAO_VERSIONAR=\((.*?)\n\)", ler(os.path.join(AQUI, "pecas", "hooks", "pre-commit")), re.S)
lista_hook = re.findall(r'"([^"]+)"', bloco.group(1)) if bloco else []
conferir("o liberar do junto casa a lista fixa do pre-commit por igualdade exata",
         bool(lista_hook) and all(c in lista_hook for c in D.liberar(JUNTO, grupos)[0]))

print(f"destinos: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
