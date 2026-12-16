#!/usr/bin/env python3
"""Harness do dados.py da guarda: a carga lê os dois JSON e recusa o que não passa na validação.

Uso:  python3 tests/guarda-dados.test.py   (de qualquer diretório)

Confere que os nomes e os modelos de segredo são os da decisão do dono (parecer 161226-guarda-de-comandos), que a
busca recursiva e oculta está gravada, e que as tabelas do protótipo estão nos JSON. Confere também que a carga lê
os JSON de verdade de qualquer pasta, e recusa chave desconhecida ou faltando, lista vazia, texto inválido e programa
em duas listas que se excluem. Os casos de recusa mexem numa cópia em pasta temporária.
"""
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARDA = os.path.join(AQUI, "pecas", "claude", "hooks", "guarda")
sys.path.insert(0, GUARDA)

import dados  # noqa: E402

casos = []
temporarias = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def pasta_com(arquivo, conteudo):
    """Uma pasta temporária com os dois JSON de verdade, e o `arquivo` trocado pelo `conteudo`."""
    pasta = tempfile.mkdtemp()
    temporarias.append(pasta)
    for nome in ("programas.json", "segredos.json"):
        shutil.copy(os.path.join(dados.PASTA, nome), pasta)
    with open(os.path.join(pasta, arquivo), "w", encoding="utf-8") as f:
        f.write(conteudo)
    return pasta


def editado(arquivo, editar):
    """Uma pasta temporária com o JSON `arquivo` de verdade, depois de `editar` mexer nele."""
    with open(os.path.join(dados.PASTA, arquivo), encoding="utf-8") as f:
        obj = json.load(f)
    editar(obj)
    return pasta_com(arquivo, json.dumps(obj))


def recusa(nome, pasta, trecho):
    try:
        dados.carregar(pasta)
    except dados.ErroDados as e:
        conferir("%s: %s" % (nome, e), trecho in str(e))
        return
    conferir("%s: a carga aceitou" % nome, False)


def sem_chave(o):
    del o["busca"]


def com_chave_extra(o):
    o["xyz"] = ["a"]


def lista_vazia(o):
    o["padrao"] = []


def lista_interna_vazia(o):
    o["so_olha"]["git"] = []


def ssh_no_so_texto(o):
    o["so_texto"]["tudo"].append("ssh")


def env_no_so_olha(o):
    o["so_olha"]["programas"].append("env")


def soltos_negativo(o):
    o["lancadores"]["sudo"]["soltos"] = -1


def segredo_extra(o):
    o["extra"] = ["x"]


def segredo_vazio(o):
    o["nomes"] = []


try:
    atual = os.getcwd()
    os.chdir(os.sep)
    try:
        programas, segredos = dados.carregar()
    finally:
        os.chdir(atual)

    conferir("os JSON de verdade passam na carga, de qualquer pasta", True)
    conferir("os nomes de segredo são os do parecer",
             sorted(segredos["nomes"]) == sorted([".env", ".env.*", "*.env", ".envrc"]))
    conferir("os modelos livres são os do parecer",
             sorted(segredos["modelos"]) == sorted(["example", "exemplo", "sample", "dist", "template", "tpl"]))
    conferir("as tabelas do protótipo e a busca estão nos JSON", set(programas) == set(dados.CHAVES_PROGRAMAS))
    conferir("so_texto traz echo (tudo), git (opções) e grep (entrada)",
             "echo" in programas["so_texto"]["tudo"] and "--format" in programas["so_texto"]["opcoes"]["git"]
             and "grep" in programas["so_texto"]["entrada"])
    conferir("padrao e roda_texto têm o que o protótipo tinha",
             "grep" in programas["padrao"] and "ssh" in programas["roda_texto"] and "xargs" in programas["roda_texto"])
    conferir("lancadores guarda soltos e opções com valor (sudo -u, command sem opção)",
             programas["lancadores"]["sudo"]["com_valor"][0] == "-u"
             and programas["lancadores"]["command"] == {"soltos": 0, "com_valor": []})
    conferir("so_olha traz test, git status e find -delete",
             "test" in programas["so_olha"]["programas"] and "status" in programas["so_olha"]["git"]
             and "-delete" in programas["so_olha"]["find"])
    conferir("carrega traz --env-file e zip -x",
             "--env-file" in programas["carrega"]["longas"] and programas["carrega"]["curtas"]["zip"] == ["-x"])
    busca = programas["busca"]
    conferir("busca: grep -r e -R, rg --hidden -uu --no-ignore, ag -u",
             set(busca) == {"grep", "rg", "ag"} and {"-r", "-R"} <= set(busca["grep"])
             and set(busca["rg"]) == {"--hidden", "-uu", "--no-ignore"} and busca["ag"] == ["-u"])

    recusa("JSON quebrado", pasta_com("programas.json", "{"), "não lê")
    recusa("chave desconhecida em programas.json", editado("programas.json", com_chave_extra), "chave desconhecida xyz")
    recusa("chave faltando em programas.json", editado("programas.json", sem_chave), "falta a chave busca")
    recusa("lista vazia", editado("programas.json", lista_vazia), "padrao: deve ser uma lista não vazia")
    recusa("lista interna vazia", editado("programas.json", lista_interna_vazia), "so_olha.git")
    recusa("ssh em so_texto e em roda_texto", editado("programas.json", ssh_no_so_texto),
           "so_texto e roda_texto dividem o programa ssh")
    recusa("env em so_olha e em lancadores", editado("programas.json", env_no_so_olha),
           "so_olha e lancadores dividem o programa env")
    recusa("soltos negativo", editado("programas.json", soltos_negativo), "soltos deve ser inteiro não negativo")
    recusa("chave desconhecida em segredos.json", editado("segredos.json", segredo_extra),
           "chave desconhecida extra")
    recusa("nomes vazio em segredos.json", editado("segredos.json", segredo_vazio), "nomes: deve ser")
finally:
    for pasta in temporarias:
        shutil.rmtree(pasta, ignore_errors=True)

falhas = [nome for nome, ok in casos if not ok]
for nome, ok in casos:
    print(f"  ok     {nome}" if ok else f"  falhou: {nome}")
print(f"guarda-dados: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
