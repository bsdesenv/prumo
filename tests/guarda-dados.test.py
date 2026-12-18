#!/usr/bin/env python3
"""Harness do dados.py da guarda: a carga lê os dois JSON e recusa o que não passa na validação.

Uso:  python3 tests/guarda-dados.test.py   (de qualquer diretório)

Confere que os nomes e os modelos de segredo são os da decisão do dono (parecer 161226-guarda-de-comandos), que a
busca recursiva e oculta está gravada, e que as tabelas do protótipo estão nos JSON, com as listas que estavam em código
(os shells, os que só recebem texto e os que só procuram o nome, do leitor; o que dá o padrão, o que dá arquivo e o que
lê mensagem, do usos; os objetos de código da citação do segredo) com os mesmos nomes de antes. Confere também que a
carga lê os JSON de verdade de qualquer pasta, que toda chave é lida (esvaziada, a carga recusa e nomeia a chave) e
recusa chave desconhecida ou faltando, lista vazia, texto inválido e programa em duas listas que se excluem. Os casos
de recusa mexem numa cópia em pasta temporária.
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


def shell_no_recebe_texto(o):
    o["recebe_texto"].append("bash")


def shell_no_so_texto(o):
    o["so_texto"]["entrada"].append("zsh")


def shell_no_so_olha(o):
    o["so_olha"]["programas"].append("sh")


def ssh_no_recebe_texto(o):
    o["recebe_texto"].append("ssh")


def sudo_no_recebe_texto(o):
    o["recebe_texto"].append("sudo")


def esvaziando(chave):
    """O editor que esvazia a chave: lista vira [], objeto vira {}."""
    def editar(o):
        o[chave] = type(o[chave])()
    return editar


# O que o leitor, o usos e o segredo tinham em código antes de virar chave: os mesmos nomes. O leitor guardava `SHELLS`,
# `TEXTO` e `PROCURA` (estrutura.py), o protótipo do usos, `DA_O_PADRAO`, `DA_ARQUIVO` e `GIT_LE_MENSAGEM`, e o do segredo,
# os objetos da regex `CAMPO`.
SHELLS = ["sh", "bash", "zsh", "dash", "ksh", "ash"]
TEXTO_DO_LEITOR = [
    "echo", "printf", "cat", "tee", "grep", "egrep", "fgrep", "rg", "ag", "ack", "git", "gh", "glab", "sed", "awk",
    "gawk", "jq", "yq", "head", "tail", "less", "more", "wc", "sort", "uniq", "cut", "tr", "diff", "ls", "stat",
    "file", "touch", "mkdir", "cp", "mv", "ln", "read", "test", "[", "export", "declare", "local", "readonly",
    "unset", "return", "exit", "cd", "pwd", "true", "false", ":", "which", "type", "man", "whereis", "basename",
    "dirname", "realpath", "readlink", "date", "sleep", "wait", "kill", "curl", "wget", "tar", "base64", "openssl"]
PROCURA = ["type", "which", "whereis", "hash"]
OBJETOS_DE_CODIGO = ["process", "meta", "Deno", "Bun", "app", "config", "self", "this"]


try:
    atual = os.getcwd()
    os.chdir(os.sep)
    try:
        programas, segredos = dados.carregar()
    finally:
        os.chdir(atual)

    conferir("os JSON de verdade passam na carga, de qualquer pasta", True)
    conferir("os nomes de segredo são os do parecer: o .env, o sufixo `.env`, o .envrc e as variantes fixas do .env",
             sorted(segredos["nomes"]) == sorted([".env", "*.env", ".envrc"] + [".env" + v for v in (
                 ".local", ".bak", ".old", ".backup", ".prod", ".production", ".dev", ".development", ".test", ".testing",
                 ".staging", "~")]))
    conferir("os modelos livres são os do parecer",
             sorted(segredos["modelos"]) == sorted(["example", "exemplo", "sample", "dist", "template", "tpl"]))
    conferir("as tabelas do protótipo e a busca estão nos JSON", set(programas) == set(dados.CHAVES_PROGRAMAS))
    conferir("segredos.json tem as chaves do contrato", set(segredos) == set(dados.CHAVES_SEGREDOS))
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
    conferir("shells é o SHELLS do leitor", sorted(programas["shells"]) == sorted(SHELLS))
    # o leitor junta as duas chaves (`so_texto` = recebe_texto ou so_procura), então o que só procura mora só em so_procura
    conferir("recebe_texto e so_procura juntas são o TEXTO do leitor, os 68, cada nome em uma só",
             len(TEXTO_DO_LEITOR) == 68 and len(programas["recebe_texto"]) == 65
             and sorted(programas["recebe_texto"]) == sorted(set(TEXTO_DO_LEITOR) - set(PROCURA))
             and set(TEXTO_DO_LEITOR) <= set(programas["recebe_texto"]) | set(programas["so_procura"])
             and not set(programas["recebe_texto"]) & set(programas["so_procura"]))
    fora = {"cd", "cp", "curl", "date", "declare", "exit", "export", "false", "kill", "ln", "local", "man", "mkdir", "mv",
            "openssl", "pwd", "read", "readonly", "return", "sleep", "tar", "touch", "unset", "wait", "wget"}
    conferir("recebe_texto traz os 25 que nenhuma outra chave tinha", len(fora) == 25 and fora <= set(programas["recebe_texto"]))
    conferir("so_procura é o PROCURA do leitor", sorted(programas["so_procura"]) == sorted(PROCURA))
    conferir("da_o_padrao é o DA_O_PADRAO do usos", sorted(programas["da_o_padrao"]) == ["--expression", "--regexp", "-e"])
    conferir("da_arquivo é o DA_ARQUIVO do usos",
             sorted(programas["da_arquivo"]) == ["--exclude-from", "--file", "--include-from"])
    conferir("git_le_mensagem é o GIT_LE_MENSAGEM do usos", sorted(programas["git_le_mensagem"]) == ["commit", "notes", "tag"])
    conferir("objetos_de_codigo são os da regex CAMPO", sorted(segredos["objetos_de_codigo"]) == sorted(OBJETOS_DE_CODIGO))
    busca = programas["busca"]
    conferir("busca: a família do grep, o rgrep, o rg, o ag e o git grep",
             set(busca) == {"grep", "egrep", "fgrep", "rgrep", "rg", "ag", "git grep"})
    recursao = ["-r", "-R", "--recursive", "--dereference-recursive", "--directories=recurse", "-d=recurse"]
    conferir("busca: grep, egrep e fgrep pedem a recursão, e o rgrep não pede",
             all(busca[p]["abre"] == recursao for p in ("grep", "egrep", "fgrep")) and busca["rgrep"]["sempre"] is True
             and "abre" not in busca["rgrep"])
    conferir("busca: as opções que seguem link",
             all(busca[p]["segue"] == ["-R", "--dereference-recursive"] for p in ("grep", "egrep", "fgrep", "rgrep"))
             and busca["rg"]["segue"] == ["-L", "--follow"] and busca["ag"]["segue"] == ["-f", "--follow"]
             and "segue" not in busca["git grep"])
    conferir("busca: o que faz o rg, o ag e o git grep lerem o oculto",
             busca["rg"]["abre"] == ["--hidden", "-.", "-u -u", "--unrestricted --unrestricted", "--no-ignore"]
             and busca["ag"]["abre"] == ["-u", "--unrestricted", "--hidden"]
             and busca["git grep"]["abre"] == ["--no-index", "--no-exclude-standard"])
    conferir("busca: os tipos do rg que leem o oculto, na forma do --type-add, com o glob de cada um (rg --type-list da 15), "
             "e nenhum nome de segredo à parte",
             busca["rg"]["tipos"] == ["all:.env", "sh:.env"]
             and all("variantes" not in regra and set(regra) <= set(dados.CHAVES_BUSCA) for regra in busca.values()))
    conferir("o rgrep está onde o grep está: em padrao e em so_texto.entrada",
             all("rgrep" in lista for lista in (programas["padrao"], programas["so_texto"]["entrada"])))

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
    # Os pares que se excluem são os que o protótipo mantém separados. Lançadores e roda_texto não são par: o protótipo
    # tem ssh e xargs nos dois, e a carga aceita.
    conferir("os pares que se excluem são os nove", set(dados.EXCLUEM) == {
        ("so_texto", "roda_texto"), ("so_texto", "lancadores"), ("so_olha", "roda_texto"), ("so_olha", "lancadores"),
        ("recebe_texto", "roda_texto"), ("recebe_texto", "lancadores"),
        ("shells", "so_texto"), ("shells", "recebe_texto"), ("shells", "so_olha")})
    conferir("lançadores e roda_texto dividem ssh e xargs, e não são par",
             {"ssh", "xargs"} <= set(programas["lancadores"]) & set(programas["roda_texto"])
             and ("lancadores", "roda_texto") not in dados.EXCLUEM and ("roda_texto", "lancadores") not in dados.EXCLUEM)
    recusa("bash em shells e em recebe_texto", editado("programas.json", shell_no_recebe_texto),
           "shells e recebe_texto dividem o programa bash")
    recusa("zsh em shells e em so_texto", editado("programas.json", shell_no_so_texto),
           "shells e so_texto dividem o programa zsh")
    recusa("sh em shells e em so_olha", editado("programas.json", shell_no_so_olha),
           "shells e so_olha dividem o programa sh")
    recusa("ssh em recebe_texto e em roda_texto", editado("programas.json", ssh_no_recebe_texto),
           "recebe_texto e roda_texto dividem o programa ssh")
    recusa("sudo em recebe_texto e em lancadores", editado("programas.json", sudo_no_recebe_texto),
           "recebe_texto e lancadores dividem o programa sudo")
    # Toda chave é lida: esvaziada, a carga recusa e diz qual.
    for chave in dados.CHAVES_PROGRAMAS:
        recusa("chave %s esvaziada em programas.json" % chave,
               editado("programas.json", esvaziando(chave)), chave)
    for chave in dados.CHAVES_SEGREDOS:
        recusa("chave %s esvaziada em segredos.json" % chave,
               editado("segredos.json", esvaziando(chave)), chave)
    def na_busca(programa, regra):
        def editar(d):
            d["busca"] = dict(d["busca"], **{programa: regra})
        return editado("programas.json", editar)

    recusa("busca sem o que abra o disco", na_busca("rg", {"segue": ["-L"]}), "busca.rg: deve ser um objeto com abre ou sempre")
    recusa("busca em forma de lista", na_busca("rg", ["--hidden"]), "busca.rg: deve ser um objeto")
    recusa("busca com chave desconhecida", na_busca("rg", {"abre": ["-."], "outra": ["x"]}), "busca.rg: chave desconhecida outra")
    recusa("busca com lista vazia", na_busca("rg", {"abre": ["-."], "tipos": []}), "busca.rg.tipos: deve ser uma lista não vazia")
    recusa("a variante saiu do programas.json: ela é do segredos.json", na_busca("rg", {"abre": ["-."], "variantes": [".local"]}),
           "busca.rg: chave desconhecida variantes")
    recusa("sempre que não é true", na_busca("rgrep", {"sempre": "sim"}), "busca.rgrep: sempre só pode ser true")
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
