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
from instalador import acoes as A  # noqa: E402
from instalador import respostas as R  # noqa: E402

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

def valor(fn, *args):
    """O retorno da função, ou o texto do ErroDestinos: um destino recusado não derruba o teste."""
    try:
        return fn(*args)
    except D.ErroDestinos as e:
        return f"ErroDestinos: {e}"


def erro_de(fn, *args):
    """A mensagem do ErroDestinos, ou None quando a função aceitou."""
    try:
        fn(*args)
    except D.ErroDestinos as e:
        return str(e)
    return None


# O destino aparte (T-2300): sai do info/exclude e do fora como o maquina, e a mensagem é neutra.
TODO_APARTE = {g: D.APARTE for g in D.GRUPOS_PADRAO}
conferir("aparte: o info/exclude e o fora são os do maquina, e o liberar fica vazio",
         valor(D.linhas_exclude, TODO_APARTE, grupos) == D.linhas_exclude(MAQ, grupos)
         and valor(D.fora, TODO_APARTE, grupos) == D.fora(MAQ, grupos)
         and valor(D.liberar, TODO_APARTE, grupos) == ([], []))
conferir("aparte: a mensagem é neutra com os planos à parte, e kit só com os planos no projeto",
         valor(D.mensagem, TODO_APARTE) == "neutra"
         and valor(D.mensagem, dict(JUNTO, planos=D.APARTE, spec=D.PROJETO)) == "neutra"
         and D.mensagem(JUNTO) == "kit")
conferir("ATALHOS tem quatro (junto, spec, maquina e aparte), e o aparte é o ambiente todo à parte",
         list(D.ATALHOS) == ["junto", "spec", "maquina", "aparte"]
         and set(D.ATALHOS["aparte"].values()) == {D.APARTE})
conferir("a constante de artefatos da trava é a do respostas.py (ARTEFATOS_RUNTIME)",
         tuple(D.ARTEFATOS_EXECUCAO) == R.ARTEFATOS_RUNTIME)

# O spec à parte com os planos à parte; o spec no projeto com planos e agente à parte.
SPEC_APARTE = {"spec": D.APARTE, "planos": D.APARTE, "agente": D.MAQUINA, "instrucoes": D.PROJETO}
MIX = {"spec": D.PROJETO, "planos": D.APARTE, "agente": D.APARTE, "instrucoes": D.PROJETO}
neg = valor(D.negacoes_sobreposto, SPEC_APARTE, grupos)
conferir("negações: /* primeiro, e as pastas-pai de docs/plans/ com a negação do caminho, e de spec/",
         neg[0] == "/*" and all(l in neg for l in ["!/docs/", "/docs/*", "!/docs/plans/", "!/spec/"]))
conferir("negações: o que é desta máquina vem por último, com settings.local.json, safety-net.log e os artefatos",
         neg[-len(D.SEMPRE_NA_MAQUINA):] == list(D.SEMPRE_NA_MAQUINA)
         and ".claude/settings.local.json" in neg and ".claude/hooks/safety-net.log" in neg
         and "**/safety-net.log" in neg and "**/.DS_Store" in neg)
neg_mix = valor(D.negacoes_sobreposto, MIX, grupos)
conferir("negações com a spec no projeto e planos à parte: spec/estado.md entra pelas pastas-pai, e o spec/ fica",
         "!/spec/estado.md" in neg_mix and "/spec/*" in neg_mix and "!/.claude" in neg_mix
         and "!/.mcp.json" in neg_mix and "!/opencode.json" in neg_mix)
conferir("nenhum grupo projeto aparece nas negações nem nos caminhos aparte (CLAUDE.md e AGENTS.md)",
         not any("CLAUDE.md" in l or "AGENTS.md" in l
                 for l in neg + neg_mix + valor(D.caminhos_aparte, SPEC_APARTE, grupos)
                 + valor(D.caminhos_aparte, MIX, grupos)))

cam = valor(D.caminhos_aparte, SPEC_APARTE, grupos)
conferir("caminhos aparte: os caminhos aparte primeiro, depois as negadas (settings.local, safety-net.log e artefatos)",
         cam[:2] == ["spec/", "docs/plans/"] and cam[2:] == ["!" + s for s in D.SEMPRE_NA_MAQUINA]
         and "!.claude/settings.local.json" in cam and "!.claude/hooks/safety-net.log" in cam)

# A recusa: spec à parte com os planos fora do à parte, em todas as funções que tiram caminhos.
recusas = [erro_de(fn, dict(SPEC_APARTE, planos=p), grupos)
           for p in (D.PROJETO, D.MAQUINA)
           for fn in (D.linhas_exclude, D.fora, D.liberar, D.negacoes_sobreposto, D.caminhos_aparte)]
recusas.append(erro_de(D.resumo, dict(SPEC_APARTE, planos=D.PROJETO), grupos, None))
conferir("spec à parte com os planos fora dele é recusada com a mensagem, por todas as funções",
         len(recusas) == 11 and all(m == D.RECUSADA_APARTE for m in recusas))
conferir("planos à parte com a spec no projeto passam (o caso contrário da decisão)",
         erro_de(D.linhas_exclude, MIX, grupos) is None and erro_de(D.caminhos_aparte, MIX, grupos) is None)

# O resumo do kit.json: a frase de cada atalho, do Personalizado, com o remoto e sem caminho nem credencial.
HOST = "github.com/org/ambiente"
conferir("resumo dos três atalhos é o rótulo da F1, sem remoto",
         [valor(D.resumo, a, grupos, None) for a in (JUNTO, SPEC, MAQ)]
         == [D.ROTULOS["junto"], D.ROTULOS["spec"], D.ROTULOS["maquina"]])
r_spec = valor(D.resumo, SPEC_APARTE, grupos, HOST)
conferir("resumo com a spec à parte leva o host, junto do primeiro grupo aparte",
         r_spec == "Personalizado: a spec num repositório à parte, enviado a github.com/org/ambiente, "
                   "os planos e o estado num repositório à parte, a configuração do agente só nesta máquina, "
                   "as instruções no projeto")
r_mix = valor(D.resumo, MIX, grupos, HOST)
conferir("resumo com a spec no projeto leva 'com remoto (veja prumo ambiente estado)', sem o host",
         "com remoto (veja `prumo ambiente estado`)" in r_mix and HOST not in r_mix
         and r_mix.startswith("Personalizado: a spec no projeto, os planos e o estado num repositório à parte, "))
conferir("resumo sem remoto diz 'sem remoto' (com a spec à parte e com a spec no projeto)",
         "sem remoto" in valor(D.resumo, SPEC_APARTE, grupos, None)
         and "sem remoto" in valor(D.resumo, MIX, grupos, None)
         and "com remoto" not in valor(D.resumo, MIX, grupos, None))
# O atalho aparte (T-2300): a frase é a do rótulo mais o remoto, e não o Personalizado.
conferir("resumo do atalho aparte sem host diz 'Num repositório à parte, sem remoto'",
         valor(D.resumo, D.ATALHOS["aparte"], grupos, None) == "Num repositório à parte, sem remoto")
conferir("resumo do atalho aparte com host diz 'Num repositório à parte, enviado a github.com/org/ambiente'",
         valor(D.resumo, D.ATALHOS["aparte"], grupos, HOST)
         == "Num repositório à parte, enviado a github.com/org/ambiente")
conferir("resumo do Personalizado não muda: a spec no projeto segue com a frase de Personalizado e o remoto no planos",
         r_mix == "Personalizado: a spec no projeto, os planos e o estado num repositório à parte, "
                  "com remoto (veja `prumo ambiente estado`), a configuração do agente num repositório à parte, "
                  "as instruções no projeto")
saidas_resumo = [r_spec, r_mix, valor(D.resumo, SPEC_APARTE, grupos, None), valor(D.resumo, MIX, grupos, None)]
conferir("resumo sem caminho local nem credencial",
         not any(x in r for r in saidas_resumo for x in ("/home", "$HOME", "~", "@", "://", "senha")))
recusa_host = [erro_de(D.resumo, SPEC_APARTE, grupos, h) for h in (
    # Montados em partes: o verificador de genérico recusa o texto inteiro, com os padrões de e-mail, pasta e segredo.
    "https://" + "usuario" + ":" + "senha" + "@" + "github.com/org/ambiente",
    "/" + "home" + "/dev/ambiente.git",
    "~/ambiente.git")]
conferir("resumo recusa o host com credencial, esquema ou caminho local", all(m for m in recusa_host))

# O kit.json com aparte passa pelo destinos_validos do instalador, e o que não vale continua None.
conferir("destinos_validos aceita o aparte, e recusa a spec à parte sem os planos à parte",
         A.destinos_validos(dict(SPEC_APARTE)) == SPEC_APARTE
         and A.destinos_validos(dict(TODO_APARTE)) == TODO_APARTE
         and A.destinos_validos(dict(SPEC_APARTE, planos=D.PROJETO)) is None)

print(f"destinos: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
