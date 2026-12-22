#!/usr/bin/env python3
"""Harness do instalador/acoes.py: cada tipo de acao num projeto temporario.

Prova que a copia cria a pasta e nunca sobrescreve (o que existe vai a pulado, link quebrado
conta), que o executavel vem da acao e nao da origem, que a linha so acrescenta o que falta, que o
git-config grava pelo git do projeto, que o kitjson mescla sem apagar e grava no formato do
atualizar.py, que o atualizar roda sobre um kit git falso e devolve codigo e saida, que a excecao
dele sobe com sys.argv e sys.stdout restaurados, que o apaga apaga e pula o que falta (link
quebrado conta, destino absoluto tambem), que o desconfig so faz unset quando o valor atual e o
dado, que o linha-fora tira a linha exata e deixa o resto byte a byte, que o pasta-fora so remove
pasta vazia, que o reescreve tira do settings.json o que cita peca ausente (nos dois formatos de
comando), o statusLine, os allows e as quatro negacoes Agent(...) sem deixar regra vazia, e e
falha, sem tocar no arquivo, quando ele nao e JSON, e que o descrever lista sem escrever nada.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
from instalador import acoes, problemas  # noqa: E402  (o pacote fica na raiz do kit, um nível acima deste teste)
import importlib.util  # noqa: E402

falhas = []

IDENTIDADE = ["-c", "user.name=instalador-teste", "-c", "user.email=teste@example.com"]


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def escrever(caminho, texto, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    os.chmod(caminho, 0o755 if exe else 0o644)


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def ler_bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def bits_x(caminho):
    return os.stat(caminho).st_mode & 0o111


def git(cwd, *args):
    subprocess.run(["git", *IDENTIDADE, *args], cwd=cwd, check=True, capture_output=True)


def foto(raiz):
    """Conteudo e modo de toda a arvore: descrever nao pode mudar nada."""
    r = {}
    for d, _, arqs in os.walk(raiz):
        for a in arqs:
            c = os.path.join(d, a)
            with open(c, "rb") as f:
                r[c] = (f.read(), os.stat(c).st_mode)
    return r


with tempfile.TemporaryDirectory() as tmp:
    # git le configuracao global e do sistema: aponta para vazio, para o teste nao depender da maquina
    casa = os.path.join(tmp, "casa")
    os.makedirs(casa)
    escrever(os.path.join(tmp, "gitconfig"), "")
    os.environ["HOME"] = casa
    os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(tmp, "gitconfig")
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"

    origem = os.path.join(tmp, "origem")
    escrever(os.path.join(origem, "a.txt"), "novo\n")
    escrever(os.path.join(origem, "exec.sh"), "#!/bin/sh\n", exe=True)
    escrever(os.path.join(origem, "plano.sh"), "#!/bin/sh\n")

    # pasta
    proj = os.path.join(tmp, "proj")
    os.makedirs(os.path.join(proj, "spec", "_fontes"))
    res = acoes.executar([{"tipo": "pasta", "destino": "spec/novo/sub"}], proj)
    conferir("pasta: cria a pasta que falta", os.path.isdir(os.path.join(proj, "spec/novo/sub"))
             and res["feito"] == ["pasta spec/novo/sub"])
    res = acoes.executar([{"tipo": "pasta", "destino": "spec/novo/sub"}], proj)
    conferir("pasta: a que ja existe vai a pulado", res["pulado"] == ["pasta spec/novo/sub"] and not res["feito"])

    # copia
    res = acoes.executar([{"tipo": "copia", "origem": os.path.join(origem, "a.txt"),
                           "destino": "x/a.txt", "executavel": False}], proj)
    conferir("copia: cria a pasta e copia o conteudo", res["feito"] == ["copia x/a.txt"]
             and ler(os.path.join(proj, "x/a.txt")) == "novo\n")
    escrever(os.path.join(proj, "y/a.txt"), "meu\n")
    res = acoes.executar([{"tipo": "copia", "origem": os.path.join(origem, "a.txt"),
                           "destino": "y/a.txt", "executavel": False}], proj)
    conferir("copia: destino que existe vai a pulado e nao muda",
             res["pulado"] == ["copia y/a.txt"] and ler(os.path.join(proj, "y/a.txt")) == "meu\n")
    acoes.executar([{"tipo": "copia", "origem": os.path.join(origem, "exec.sh"),
                     "destino": "bin/sem.sh", "executavel": False}], proj)
    conferir("copia: executavel False fica sem x, mesmo com origem executavel",
             bits_x(os.path.join(proj, "bin/sem.sh")) == 0)
    acoes.executar([{"tipo": "copia", "origem": os.path.join(origem, "plano.sh"),
                     "destino": "bin/com.sh", "executavel": True}], proj)
    conferir("copia: executavel True liga x para dono, grupo e outros, mesmo com origem sem x",
             bits_x(os.path.join(proj, "bin/com.sh")) == 0o111)
    alvo = os.path.join(tmp, "alvo-que-nao-existe.txt")
    os.makedirs(os.path.join(proj, "quebrado"))
    os.symlink(alvo, os.path.join(proj, "quebrado/a.txt"))
    res = acoes.executar([{"tipo": "copia", "origem": os.path.join(origem, "a.txt"),
                           "destino": "quebrado/a.txt", "executavel": False}], proj)
    conferir("copia: link quebrado no destino conta como existente, e o alvo dele nao e criado",
             res["pulado"] == ["copia quebrado/a.txt"] and not os.path.exists(alvo))

    # linha
    escrever(os.path.join(proj, "b/.gitignore"), "a\nb")
    res = acoes.executar([{"tipo": "linha", "arquivo": "b/.gitignore", "texto": "b"}], proj)
    conferir("linha: igual a uma que ja esta, vai a pulado e o arquivo nao muda",
             res["pulado"] == ["linha b/.gitignore: b"] and ler(os.path.join(proj, "b/.gitignore")) == "a\nb")
    escrever(os.path.join(proj, "c/.gitignore"), "ab\n")
    acoes.executar([{"tipo": "linha", "arquivo": "c/.gitignore", "texto": "a"}], proj)
    conferir("linha: prefixo de outra linha nao conta como presente",
             ler(os.path.join(proj, "c/.gitignore")) == "ab\na\n")
    escrever(os.path.join(proj, "d/.gitignore"), "a\nb")
    acoes.executar([{"tipo": "linha", "arquivo": "d/.gitignore", "texto": "c"}], proj)
    conferir("linha: quebra de linha garantida antes da linha nova",
             ler(os.path.join(proj, "d/.gitignore")) == "a\nb\nc\n")
    res = acoes.executar([{"tipo": "linha", "arquivo": "novo/.gitignore", "texto": "um"},
                          {"tipo": "linha", "arquivo": "novo/.gitignore", "texto": "dois"}], proj)
    conferir("linha: cria o arquivo e a pasta se faltam, e aplica na ordem",
             ler(os.path.join(proj, "novo/.gitignore")) == "um\ndois\n" and len(res["feito"]) == 2)

    # git-config
    git(proj, "init", "-q")
    res = acoes.executar([{"tipo": "git-config", "chave": "instalador.teste", "valor": "sim"}], proj)
    lido = subprocess.run(["git", "-C", proj, "config", "--local", "--get", "instalador.teste"],
                          capture_output=True, text=True).stdout.strip()
    conferir("git-config: grava pelo git do projeto", lido == "sim"
             and res["feito"] == ["git config instalador.teste sim"])
    res = acoes.executar([{"tipo": "git-config", "chave": "instalador.teste", "valor": "sim"}], proj)
    conferir("git-config: o mesmo valor vai a pulado, sem regravar o .git/config",
             res["pulado"] == ["git config instalador.teste sim"] and res["feito"] == [])

    # kitjson
    arq_kit = os.path.join(proj, "spec", "_fontes", "kit.json")
    inicial = {"versao": "v1", "adaptadas": {"a.txt": {"local": "x", "kit": "y"}},
               "runtimes": ["claude"], "opcionais": {"custo": True, "outro": False},
               "git": {"rastreador": "nenhum"}}
    escrever(arq_kit, json.dumps(inicial, indent=1, ensure_ascii=False) + "\n")
    dados = {"runtimes": ["claude", "opencode"], "opcionais": {"custo": False},
             "git": {"commit": "x"}, "nota": "ação"}
    esperado = {"versao": "v1", "adaptadas": {"a.txt": {"local": "x", "kit": "y"}},
                "runtimes": ["claude", "opencode"], "opcionais": {"custo": False, "outro": False},
                "git": {"rastreador": "nenhum", "commit": "x"}, "nota": "ação"}
    res = acoes.executar([{"tipo": "kitjson", "dados": dados}], proj)
    conferir("kitjson: chave de topo substitui, subchave de opcionais e git mescla, o resto fica",
             json.loads(ler(arq_kit)) == esperado and res["feito"] == ["kit.json: mescla runtimes, opcionais, git, nota"])
    conferir("kitjson: grava no formato do atualizar.py (indent 1, acento sem escape, quebra no fim)",
             ler(arq_kit) == json.dumps(esperado, indent=1, ensure_ascii=False) + "\n")
    res = acoes.executar([{"tipo": "kitjson", "dados": dados}], proj)
    conferir("kitjson: dados ja iguais vao a pulado", res["pulado"] == ["kit.json: mescla runtimes, opcionais, git, nota"])
    com_modelos = dict(esperado, modelos={"claude": {"principal": "opus", "leve": "haiku", "pleno": "sonnet"},
                                          "opencode": {"leve": "x/y"}})
    escrever(arq_kit, json.dumps(com_modelos, indent=1, ensure_ascii=False) + "\n")
    acoes.executar([{"tipo": "kitjson", "dados": {"modelos": {"claude": {"leve": "sonnet"}}}}], proj)
    conferir("kitjson: modelos mescla por runtime e por papel, sem apagar o que nao veio",
             json.loads(ler(arq_kit))["modelos"] == {"claude": {"principal": "opus", "leve": "sonnet", "pleno": "sonnet"},
                                                    "opencode": {"leve": "x/y"}})
    escrever(arq_kit, json.dumps(esperado, indent=1, ensure_ascii=False) + "\n")
    proj_novo = os.path.join(tmp, "proj-novo")
    os.makedirs(proj_novo)
    acoes.executar([{"tipo": "kitjson", "dados": {"versao": "v2"}}], proj_novo)
    conferir("kitjson: cria spec/_fontes/kit.json se falta",
             ler(os.path.join(proj_novo, "spec/_fontes/kit.json")) == json.dumps({"versao": "v2"}, indent=1) + "\n")
    escrever(arq_kit, "{ruim")
    res = acoes.executar([{"tipo": "kitjson", "dados": {"versao": "v3"}},
                          {"tipo": "pasta", "destino": "depois-da-falha"}], proj)
    conferir("kitjson: arquivo que nao le vai a falhou com o motivo, nao e sobrescrito, e a execucao para",
             len(res["falhou"]) == 1 and res["falhou"][0]["acao"]["tipo"] == "kitjson"
             and res["falhou"][0]["motivo"].startswith("JSONDecodeError: ") and ler(arq_kit) == "{ruim"
             and not os.path.exists(os.path.join(proj, "depois-da-falha")))
    conferir("kitjson ilegivel: o roteiro sai do tipo da acao", problemas.da_falha(res["falhou"][0]) == "kit-json-invalido")

    # falha no meio: a acao vai a falhou com o motivo, a anterior fica, a seguinte nao roda
    if os.geteuid() != 0:  # root ignora a permissao da pasta
        trancada = os.path.join(proj, "trancada")
        os.makedirs(trancada)
        os.chmod(trancada, 0o555)
        try:
            res = acoes.executar([{"tipo": "pasta", "destino": "antes"},
                                  {"tipo": "pasta", "destino": "trancada/dentro"},
                                  {"tipo": "pasta", "destino": "depois"}], proj)
        finally:
            os.chmod(trancada, 0o755)
        f = res["falhou"][0] if res["falhou"] else {}
        conferir("permissao negada: falhou com o motivo e o caminho, a anterior em feito, a seguinte nao roda",
                 res["feito"] == ["pasta antes"] and f.get("texto") == "pasta trancada/dentro"
                 and os.path.join(trancada, "dentro") in f.get("motivo", "")
                 and not os.path.exists(os.path.join(proj, "depois")))
        conferir("permissao negada: o roteiro e o de acao que falhou", problemas.da_falha(f) == "acao-falhou")
    r_git = subprocess.CalledProcessError(255, ["git", "-C", "x", "config", "a.b", "c"],
                                          stderr=b"error: could not lock config file\n")
    conferir("motivo: o git que recusa sai numa linha, com o que ele disse",
             acoes.motivo(r_git) == "git saiu 255: error: could not lock config file")

    # Ctrl-C no meio: para ali, e o resultado diz quantas foram aplicadas
    original, chamadas = acoes._APLICA["pasta"], []

    def pasta_com_ctrl_c(a, p):
        chamadas.append(a)
        if len(chamadas) == 2:
            raise KeyboardInterrupt
        return original(a, p)

    acoes._APLICA["pasta"] = pasta_com_ctrl_c
    try:
        res = acoes.executar([{"tipo": "pasta", "destino": "c%d" % n} for n in range(3)], proj)
    finally:
        acoes._APLICA["pasta"] = original
    acoes._APLICA["pasta"] = lambda a, p: {}["bug"]
    try:
        acoes.executar([{"tipo": "pasta", "destino": "bug"}], proj)
        subiu = False
    except KeyError:
        subiu = True
    finally:
        acoes._APLICA["pasta"] = original
    conferir("erro de programacao numa acao do kit sobe, em vez de virar falha calada", subiu)
    conferir("Ctrl-C: a execucao para, marca interrompido e guarda o que ja foi aplicado",
             res.get("interrompido") and res["feito"] == ["pasta c0"] and len(chamadas) == 2)

    # o instalar: o spinner do atualizar para no finally, e o Ctrl-C vira interrompido, sem traceback
    spec_inst = importlib.util.spec_from_file_location("instalar_kit", os.path.join(AQUI, "instalar.py"))
    inst = importlib.util.module_from_spec(spec_inst)
    spec_inst.loader.exec_module(inst)
    paradas = []

    class GiroFalso:
        def start(self, texto):
            pass

        def stop(self):
            paradas.append(True)

    class MotorFalso:
        @staticmethod
        def descrever(lista):
            return ["%s %s" % (a["tipo"], a.get("destino", "")) for a in lista]

        @staticmethod
        def executar(lista, proj_):
            if lista[0]["tipo"] == "atualizar":
                raise KeyboardInterrupt
            return {"feito": ["pasta x"], "pulado": [], "falhou": [], "atualizar": None, "modelos": None}

    giro_original = inst.ui.Spinner
    inst.ui.Spinner = GiroFalso
    try:
        res = inst.imprimir_execucao([{"tipo": "pasta", "destino": "x"}, {"tipo": "atualizar", "previstas": []},
                                      {"tipo": "pasta", "destino": "y"}], (MotorFalso,), proj)
    finally:
        inst.ui.Spinner = giro_original
    conferir("instalar: Ctrl-C no atualizar para o spinner e devolve interrompido com uma aplicada",
             res["interrompido"] and res["feito"] == ["pasta x"] and paradas == [True])

    # apaga
    escrever(os.path.join(proj, "rem/letra.txt"), "x\n")
    res = acoes.executar([{"tipo": "apaga", "destino": "rem/letra.txt"}], proj)
    conferir("apaga: apaga o arquivo", res["feito"] == ["apaga rem/letra.txt"]
             and not os.path.lexists(os.path.join(proj, "rem/letra.txt")))
    res = acoes.executar([{"tipo": "apaga", "destino": "rem/letra.txt"}], proj)
    conferir("apaga: a segunda execucao vai a pulado",
             res["pulado"] == ["apaga rem/letra.txt"] and res["feito"] == [])
    res = acoes.executar([{"tipo": "apaga", "destino": "rem/nao-ha.txt"}], proj)
    conferir("apaga: inexistente vai a pulado",
             res["pulado"] == ["apaga rem/nao-ha.txt"] and res["feito"] == [])
    memoria = os.path.join(tmp, "memoria", "velho.txt")
    escrever(memoria, "x\n")
    res = acoes.executar([{"tipo": "apaga", "destino": memoria}], proj)
    conferir("apaga: destino absoluto, fora do projeto, tambem apaga",
             res["feito"] == [f"apaga {memoria}"] and not os.path.lexists(memoria))
    alvo_link = os.path.join(tmp, "alvo-do-link-rem.txt")
    os.symlink(alvo_link, os.path.join(proj, "rem/link.txt"))
    res = acoes.executar([{"tipo": "apaga", "destino": "rem/link.txt"}], proj)
    conferir("apaga: link quebrado conta como existente, cai o link e o alvo nem e criado",
             res["feito"] == ["apaga rem/link.txt"]
             and not os.path.lexists(os.path.join(proj, "rem/link.txt"))
             and not os.path.exists(alvo_link))

    # desconfig
    res = acoes.executar([{"tipo": "desconfig", "chave": "instalador.teste", "valor": "sim"}], proj)
    lido = subprocess.run(["git", "-C", proj, "config", "--local", "--get", "instalador.teste"],
                          capture_output=True, text=True)
    conferir("desconfig: unset quando o valor atual e o dado",
             res["feito"] == ["git config --unset instalador.teste sim"] and lido.returncode != 0)
    config = os.path.join(proj, ".git", "config")
    antes = ler(config)
    res = acoes.executar([{"tipo": "desconfig", "chave": "instalador.teste", "valor": "sim"}], proj)
    conferir("desconfig: sem a chave vai a pulado, sem tocar no .git/config",
             res["pulado"] == ["git config --unset instalador.teste sim"] and res["feito"] == []
             and ler(config) == antes)
    git(proj, "config", "instalador.teste", "alheio")
    antes = ler(config)
    res = acoes.executar([{"tipo": "desconfig", "chave": "instalador.teste", "valor": "sim"}], proj)
    conferir("desconfig: valor alheio vai a pulado, sem tocar no .git/config",
             res["pulado"] == ["git config --unset instalador.teste sim"] and ler(config) == antes)

    # linha-fora
    escrever(os.path.join(proj, "rem/notas.txt"), "um\nmeio\ndois\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/notas.txt", "texto": "meio"}], proj)
    conferir("linha-fora: tira a linha do meio e o resto sai byte a byte",
             res["feito"] == ["linha-fora rem/notas.txt: meio"]
             and ler_bytes(os.path.join(proj, "rem/notas.txt")) == b"um\ndois\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/notas.txt", "texto": "meio"}], proj)
    conferir("linha-fora: sem a linha vai a pulado e o arquivo nao muda",
             res["pulado"] == ["linha-fora rem/notas.txt: meio"] and res["feito"] == []
             and ler_bytes(os.path.join(proj, "rem/notas.txt")) == b"um\ndois\n")
    escrever(os.path.join(proj, "rem/fim.txt"), "um\ncauda")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/fim.txt", "texto": "cauda"}], proj)
    conferir("linha-fora: ultima linha sem quebra no fim sai, e o resto nao ganha quebra",
             res["feito"] == ["linha-fora rem/fim.txt: cauda"]
             and ler_bytes(os.path.join(proj, "rem/fim.txt")) == b"um\n")
    escrever(os.path.join(proj, "rem/crlf.txt"), "um\r\nmeio\r\nfim\r\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/crlf.txt", "texto": "meio"}], proj)
    conferir("linha-fora: arquivo com fim de linha CRLF mantem as quebras que tinha",
             res["feito"] == ["linha-fora rem/crlf.txt: meio"]
             and ler_bytes(os.path.join(proj, "rem/crlf.txt")) == b"um\r\nfim\r\n")
    escrever(os.path.join(proj, "rem/dupla.txt"), "a\nb\na\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/dupla.txt", "texto": "a"}], proj)
    conferir("linha-fora: copias repetidas saem juntas, para a re-execucao nao escrever",
             res["feito"] == ["linha-fora rem/dupla.txt: a"]
             and ler_bytes(os.path.join(proj, "rem/dupla.txt")) == b"b\n")
    escrever(os.path.join(proj, "rem/prefixo.txt"), "abc\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/prefixo.txt", "texto": "ab"}], proj)
    conferir("linha-fora: prefixo de linha nao conta como a linha",
             res["pulado"] == ["linha-fora rem/prefixo.txt: ab"]
             and ler_bytes(os.path.join(proj, "rem/prefixo.txt")) == b"abc\n")
    res = acoes.executar([{"tipo": "linha-fora", "arquivo": "rem/linha-nao-ha.txt", "texto": "x"}], proj)
    conferir("linha-fora: arquivo que falta vai a pulado e nao e criado",
             res["pulado"] == ["linha-fora rem/linha-nao-ha.txt: x"]
             and not os.path.exists(os.path.join(proj, "rem/linha-nao-ha.txt")))

    # pasta-fora
    os.makedirs(os.path.join(proj, "rem/vazia"))
    res = acoes.executar([{"tipo": "pasta-fora", "destino": "rem/vazia"}], proj)
    conferir("pasta-fora: remove a pasta vazia", res["feito"] == ["pasta-fora rem/vazia"]
             and not os.path.exists(os.path.join(proj, "rem/vazia")))
    res = acoes.executar([{"tipo": "pasta-fora", "destino": "rem/vazia"}], proj)
    conferir("pasta-fora: a que ja foi embora vai a pulado",
             res["pulado"] == ["pasta-fora rem/vazia"] and res["feito"] == [])
    os.makedirs(os.path.join(proj, "rem/cheia"))
    escrever(os.path.join(proj, "rem/cheia/fica.txt"), "x\n")
    res = acoes.executar([{"tipo": "pasta-fora", "destino": "rem/cheia"}], proj)
    conferir("pasta-fora: com conteudo vai a pulado e o conteudo fica",
             res["pulado"] == ["pasta-fora rem/cheia"]
             and ler(os.path.join(proj, "rem/cheia/fica.txt")) == "x\n")
    os.makedirs(os.path.join(proj, "rem/quase-vazia"))
    os.symlink(os.path.join(tmp, "alvo-rem-nao-existe"), os.path.join(proj, "rem/quase-vazia/link"))
    res = acoes.executar([{"tipo": "pasta-fora", "destino": "rem/quase-vazia"}], proj)
    conferir("pasta-fora: link quebrado dentro conta como conteudo",
             res["pulado"] == ["pasta-fora rem/quase-vazia"]
             and os.path.isdir(os.path.join(proj, "rem/quase-vazia")))

    # atualizar: kit git falso com o atualizar.py real e uma peca
    kit = os.path.join(tmp, "kit")
    os.makedirs(kit)
    shutil.copyfile(os.path.join(AQUI, "atualizar.py"), os.path.join(kit, "atualizar.py"))
    escrever(os.path.join(kit, "maquina.json"), json.dumps({"pecas": [
        {"origem": "a.txt", "destino": "spec/_fontes/a.txt", "sinal": "spec", "grupo": "a.txt"}]}))
    escrever(os.path.join(kit, "a.txt"), "peca v1\n")
    git(kit, "init", "-q")
    git(kit, "add", "-A")
    git(kit, "commit", "-qm", "v1")
    proj_atu = os.path.join(tmp, "proj-atu")
    os.makedirs(os.path.join(proj_atu, "spec", "_fontes"))
    argv_antes, stdout_antes = sys.argv, sys.stdout
    res = acoes.executar([{"tipo": "atualizar", "kit": kit, "previstas": ["spec/_fontes/a.txt"]}], proj_atu)
    conferir("atualizar: a peca do kit chega ao projeto",
             ler(os.path.join(proj_atu, "spec/_fontes/a.txt")) == "peca v1\n")
    conferir("atualizar: devolve o resultado que o main preenche, sem ler o texto",
             res["atualizar"] is not None and res["atualizar"]["codigo"] == 0
             and res["atualizar"]["aplicadas"] == 1 and res["atualizar"]["trocadas"] == 0
             and res["atualizar"]["pendentes"] == []
             and res["atualizar"]["avisos"] == [] and "atualizar: kit" in res["atualizar"]["saida"])
    escrever(os.path.join(kit, "a.txt"), "peca v2\n")
    git(kit, "commit", "-qam", "v2")
    res = acoes.executar([{"tipo": "atualizar", "kit": kit, "previstas": ["spec/_fontes/a.txt"]}], proj_atu)
    conferir("atualizar: a peça antiga que o projeto tinha conta como trocada, e o fim não diz que nada mudou",
             ler(os.path.join(proj_atu, "spec/_fontes/a.txt")) == "peca v2\n"
             and res["atualizar"]["aplicadas"] == 1 and res["atualizar"]["trocadas"] == 1)
    escrever(os.path.join(proj_atu, "spec/_fontes/a.txt"), "editada no projeto\n")
    res = acoes.executar([{"tipo": "atualizar", "kit": kit, "previstas": ["spec/_fontes/a.txt"]}], proj_atu)
    conferir("atualizar: a peça editada volta no resultado, com o estado e o caminho",
             res["atualizar"]["codigo"] == 1
             and res["atualizar"]["pendentes"] == [{"estado": "editada", "caminho": "spec/_fontes/a.txt"}])
    conferir("atualizar: sys.argv e sys.stdout voltam como estavam",
             sys.argv is argv_antes and sys.stdout is stdout_antes)

    kit_erro = os.path.join(tmp, "kit-erro")
    escrever(os.path.join(kit_erro, "atualizar.py"),
             "def main(argv=None, resultado=None):\n    print('antes do erro')\n    raise RuntimeError('erro de teste')\n")
    argv_antes, stdout_antes = sys.argv, sys.stdout
    res = acoes.executar([{"tipo": "atualizar", "kit": kit_erro, "previstas": []}], proj_atu)
    f = res["falhou"][0] if res["falhou"] else {}
    conferir("atualizar: excecao do main vira falha da acao, com sys.argv e sys.stdout restaurados",
             f.get("motivo") == "RuntimeError: erro de teste" and problemas.da_falha(f) == "atualizar-falhou"
             and sys.argv is argv_antes and sys.stdout is stdout_antes)

    # descrever: as mesmas acoes, sem escrever nada; o feito e o pulado usam as mesmas linhas
    proj_desc = os.path.join(tmp, "proj-desc")
    os.makedirs(os.path.join(proj_desc, "spec", "_fontes"))
    git(proj_desc, "init", "-q")
    # os alvos das formas de remocao existem antes: a primeira execucao vai a feito, a segunda pula
    escrever(os.path.join(proj_desc, "m/velho.txt"), "x\n")
    escrever(os.path.join(proj_desc, "m/velha-linha.txt"), "x\n")
    git(proj_desc, "config", "instalador.outro", "sim")
    os.makedirs(os.path.join(proj_desc, "m/vazia"))
    mix = [{"tipo": "pasta", "destino": "m/pasta"},
           {"tipo": "copia", "origem": os.path.join(origem, "a.txt"), "destino": "m/a.txt", "executavel": False},
           {"tipo": "linha", "arquivo": "m/.gitignore", "texto": "x"},
           {"tipo": "git-config", "chave": "instalador.teste", "valor": "sim"},
           {"tipo": "kitjson", "dados": {"versao": "v3"}},
           {"tipo": "apaga", "destino": "m/velho.txt"},
           {"tipo": "desconfig", "chave": "instalador.outro", "valor": "sim"},
           {"tipo": "linha-fora", "arquivo": "m/velha-linha.txt", "texto": "x"},
           {"tipo": "pasta-fora", "destino": "m/vazia"}]
    antes = foto(proj_desc)
    linhas = acoes.descrever(mix)
    conferir("descrever: uma linha por acao, e nada escrito no projeto",
             len(linhas) == len(mix) and foto(proj_desc) == antes)
    conferir("descrever: a acao atualizar vira a linha com as pecas previstas",
             acoes.descrever([{"tipo": "atualizar", "kit": kit, "previstas": ["a", "b"]}])
             == ["atualizar.py --aplicar: 2 peças previstas"])
    conferir("descrever: as linhas das quatro formas novas",
             acoes.descrever([{"tipo": "apaga", "destino": "rem/x.txt"},
                              {"tipo": "desconfig", "chave": "chave.de.teste", "valor": "sim"},
                              {"tipo": "linha-fora", "arquivo": "rem/y.txt", "texto": "texto"},
                              {"tipo": "pasta-fora", "destino": "rem/z"}])
             == ["apaga rem/x.txt", "git config --unset chave.de.teste sim",
                 "linha-fora rem/y.txt: texto", "pasta-fora rem/z"])
    res = acoes.executar(mix, proj_desc)
    conferir("executar: feito e pulado trazem as linhas do descrever", sorted(res["feito"] + res["pulado"]) == sorted(linhas))
    res2 = acoes.executar(mix, proj_desc)
    conferir("executar: rodar de novo nao escreve nada, e tudo vai a pulado",
             sorted(res2["pulado"]) == sorted(linhas) and res2["feito"] == [])

    # reescreve: o settings.json sem o que o kit pos e nao pode ficar; o resto fica como estava
    proj_re = os.path.join(tmp, "proj-reescreve")
    ausentes = [".claude/hooks/aviso.py", ".claude/statusline.py"]
    cfg_re = {"effortLevel": "high",
              "statusLine": {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/statusline.py"'},
              "permissions": {"allow": ["Bash(git status:*)", "Bash(python3 .claude/statusline.py:*)"],
                              "deny": ["Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)", "Agent(claude)",
                                       "Agent(meu)", "Read(**/vendor/**)"]},
              "hooks": {"Stop": [{"hooks": [{"type": "command",
                                             "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py"'}]}],
                        "PostToolUse": [{"matcher": "Bash", "hooks": [
                            {"type": "command",
                             "command": '[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py" ] && python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/aviso.py"'},
                            {"type": "command", "command": "echo meu"}]}],
                        "SessionStart": []}}
    destino_re = os.path.join(proj_re, ".claude/settings.json")
    escrever(destino_re, json.dumps(cfg_re, indent=4) + "\n")
    os.chmod(destino_re, 0o640)
    acao_re = {"tipo": "reescreve", "destino": ".claude/settings.json", "ausentes": ausentes}
    res = acoes.executar([acao_re], proj_re)
    novo_re = json.loads(ler(destino_re))
    conferir("reescreve: a linha vai a feito",
             res["feito"] == ["reescreve .claude/settings.json"] and res["falhou"] == [])
    conferir("reescreve: sai o statusLine, o allow e as quatro negacoes; ficam o do projeto e o vazio que ja era",
             "statusLine" not in novo_re
             and novo_re["permissions"] == {"allow": ["Bash(git status:*)"],
                                            "deny": ["Agent(meu)", "Read(**/vendor/**)"]}
             and novo_re["hooks"]["SessionStart"] == [] and novo_re["effortLevel"] == "high")
    conferir("reescreve: o hook que cita peca ausente sai nos dois formatos, e a regra e o evento vazios com ele",
             "Stop" not in novo_re["hooks"]
             and novo_re["hooks"]["PostToolUse"] == [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo meu"}]}])
    conferir("reescreve: o modo do arquivo fica e nao sobra temporario",
             os.stat(destino_re).st_mode & 0o777 == 0o640
             and os.listdir(os.path.dirname(destino_re)) == ["settings.json"])
    antes = ler_bytes(destino_re)
    res = acoes.executar([acao_re], proj_re)
    conferir("reescreve: a segunda execucao vai a pulado e o arquivo nao muda",
             res["pulado"] == ["reescreve .claude/settings.json"] and res["feito"] == []
             and ler_bytes(destino_re) == antes)
    res = acoes.executar([{"tipo": "reescreve", "destino": ".claude/nao-ha.json", "ausentes": ausentes}], proj_re)
    conferir("reescreve: arquivo que falta vai a pulado", res["pulado"] == ["reescreve .claude/nao-ha.json"])
    escrever(destino_re, "{ruim")
    res = acoes.executar([acao_re, {"tipo": "apaga", "destino": ".claude/settings.json"}], proj_re)
    conferir("reescreve: JSON ilegivel e falha da acao, o arquivo fica e as acoes seguintes nao rodam",
             len(res["falhou"]) == 1 and res["falhou"][0]["acao"]["tipo"] == "reescreve"
             and ler(destino_re) == "{ruim" and res["feito"] == [] and res["pulado"] == []
             and problemas.da_falha(res["falhou"][0]) == "acao-falhou")
    escrever(destino_re, "[1, 2]\n")
    res = acoes.executar([acao_re], proj_re)
    conferir("reescreve: JSON que nao e objeto tambem e falha, sem tocar no arquivo",
             len(res["falhou"]) == 1 and ler(destino_re) == "[1, 2]\n")
    conferir("reescreve: o comando e reconhecido pela peca citada, nao pelo texto",
             acoes.citados('[ -f "$CLAUDE_PROJECT_DIR/.claude/x.py" ] && python3 "${CLAUDE_PROJECT_DIR}/.claude/x.py" || exit 0',
                           {".claude/x.py"}) == [".claude/x.py"]
             and acoes.citados("Bash(sh ./spec/y.sh:*)", {"spec/y.sh"}) == ["spec/y.sh"]
             and acoes.citados("python3 .claude/xx.py", {".claude/x.py"}) == [])
    conferir("descrever: a linha da acao reescreve",
             acoes.descrever([acao_re]) == ["reescreve .claude/settings.json"])

    # modelos: grava o model dos agentes e do opencode.json; quem grava e a acao, nunca a IA
    proj_mod = os.path.join(tmp, "proj-modelos")
    os.makedirs(os.path.join(proj_mod, ".claude/agents"))
    os.makedirs(os.path.join(proj_mod, ".opencode/agents"))
    escrever(os.path.join(proj_mod, ".claude/agents/pleno.md"),
             "---\nname: pleno\nmodel: <MODEO_PLENO>\n---\ncorpo\n")
    escrever(os.path.join(proj_mod, ".claude/agents/levantamento.md"),
             "---\nname: levantamento\n---\ncorpo\n")
    escrever(os.path.join(proj_mod, ".opencode/agents/mecanico.md"),
             "---\nname: mecanico\nmodel: <MODEO_LEVE>\n---\ncorpo\n")
    escrever(os.path.join(proj_mod, "opencode.json"),
             json.dumps({"model": "<MODEO_PRINCIPAL>", "small_model": "<MODEO_LEVE>",
                         "agent": {"explore": {"model": "<MODEO_PRINCIPAL>"}}}))
    acao_modelos = {"tipo": "modelos", "modelos": {
        "claude": {"pleno": "sonnet", "leve": "haiku"},
        "opencode": {"principal": "google/gemini-x", "leve": "google/gemini-mini"}}}
    res = acoes.executar([acao_modelos], proj_mod)
    conferir("modelos: a linha resumo vai a feito e o detalhe fica no campo modelos",
             res["feito"] == ["modelos: claude: pleno=sonnet leve=haiku "
                              "· opencode: principal=google/gemini-x leve=google/gemini-mini"]
             and any("pleno.md: model sonnet" in l for l in res["modelos"]["feito"]))
    conferir("modelos: o pleno do claude e os dois lados do opencode gravados",
             "model: sonnet" in ler(os.path.join(proj_mod, ".claude/agents/pleno.md"))
             and "model: google/gemini-mini" in ler(os.path.join(proj_mod, ".opencode/agents/mecanico.md"))
             and json.loads(ler(os.path.join(proj_mod, "opencode.json")))
             == {"model": "google/gemini-x", "small_model": "google/gemini-mini",
                 "agent": {"explore": {"model": "google/gemini-x"}}})
    conferir("modelos: papel sem agente ou sem campo model vai a pulado com o motivo",
             any("navegador.md: ainda não existe" in l for l in res["modelos"]["pulado"])
             and any("levantamento.md: sem campo model no cabeçalho" in l for l in res["modelos"]["pulado"]))
    res = acoes.executar([acao_modelos], proj_mod)
    conferir("modelos: rodar de novo nao escreve nada, com o motivo de cada pulado",
             res["feito"] == [] and len(res["pulado"]) == 1
             and any("já estão gravados" in l for l in res["modelos"]["pulado"]))

    res = acoes.executar([{"tipo": "modelos", "modelos": {"claude": {"pleno": "sonnet"}}},
                          {"tipo": "modelos", "modelos": {}}], proj_mod)
    conferir("modelos: acao sem nada resolvido nao vai a feito nem a pulado",
             res["feito"] == [] and res["pulado"] == ["modelos: claude: pleno=sonnet"])

    escrever(os.path.join(proj_mod, "opencode.json"), "{ruim")
    res = acoes.executar([{"tipo": "modelos", "modelos": {"opencode": {"principal": "google/gemini-x"}}}],
                         proj_mod)
    conferir("modelos: opencode.json ilegível não é sobrescrito",
             ler(os.path.join(proj_mod, "opencode.json")) == "{ruim"
             and any("não é JSON válido" in l for l in res["modelos"]["pulado"]))
    conferir("descrever: a acao modelos vira a linha com os pares",
             acoes.descrever([{"tipo": "modelos", "modelos": {"claude": {"leve": "haiku"}}}])
             == ["modelos: claude: leve=haiku"])

print(f"instalar-acoes: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
