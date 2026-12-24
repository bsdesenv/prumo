#!/usr/bin/env python3
"""Historico do pacote: grava KIT/historico com o hash de toda versao de cada peca e instancia do manifesto, e o
texto antigo so de quem tem leitor.

Uso:
  python3 manutencao/gerar-historico.py [KIT]   KIT padrao: a pasta acima desta

Roda no prepack. O pacote do npm nao tem git, entao o atualizar.py le daqui o que o git daria: os hashes que
dizem se uma copia e defasada. Entram os de todos os commits, nao so os das tags: quem instalou de um clone fora
de tag tem a copia reconhecida.

O texto de cada versao vai em objetos/ so para as origens de com_texto(), as que alguem le:
  - a instancia (o modelo que o instalar copia e preenche: inventario, analise, settings.json, agentes): a copia
    so preenchida de modelo (o campo model) difere da versao antiga, e o remover a reconhece preenchendo o
    modelo antigo antes de comparar;
  - o pre-commit: a migracao acha de que versao dele saiu a copia com listas do projeto.
O texto antigo das outras pecas ninguem le, e por isso ele nao vai: era nove decimos do historico.

O pacote e publico, e a historia guarda o que a arvore de hoje ja nao tem. Cada versao passa pela trava
de generico do kit, no caminho de origem, com a lista local quando a maquina a tem:
  - versao atual com achado: sai 1, porque a peca vai ao pacote de qualquer jeito;
  - versao antiga com achado: sai 1 ate o hash entrar em manutencao/historico-retido. O hash retido
    fica no historico (a copia igual a ela ainda se reconhece como defasada), mas o conteudo nao vai.
O CI nao tem a lista: o arquivo versionado e o que faz o pacote de la sair igual ao da maquina de quem
lanca, onde a lista acha o que a camada de padroes nao ve.

"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KIT)
from instalador.nucleo.pre_commit import HOOK_ORIGEM  # noqa: E402

TRAVA = os.path.join("manutencao", "verificar-generico.sh")
RETIDO = os.path.join("manutencao", "historico-retido")
# Achado da trava no modo --historico: origem@hash:linha: motivo: trecho. O trecho nunca se repete aqui:
# o log do CI e publico para quem le o repositorio, e o trecho e justamente o que nao pode sair.
ACHADO = re.compile(r"^(?P<origem>.+)@(?P<hash>[0-9a-f]{40}):\d+: (?P<motivo>[^:]+): ")


def sair(motivo):
    print("gerar-historico: " + motivo, file=sys.stderr)
    sys.exit(1)


def git(kit, *args):
    return subprocess.run(["git", "-C", kit, *args], capture_output=True)


def blob(caminho):
    """O mesmo calculo do blob() do atualizar.py: o hash que o git daria ao arquivo do disco."""
    with open(caminho, "rb") as f:
        dados = f.read()
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def historico(kit, origem):
    """Todo blob que a origem teve no git do kit. Sem --follow a renomeacao corta a historia; sem -m o
    blob que so existe no merge (resolvido ou unido a mao) nao entra, e a copia dele viraria editada."""
    r = git(kit, "log", "--follow", "-m", "--format=", "--raw", "--no-abbrev", "--", origem)
    if r.returncode:
        sair("git log falhou em " + origem)
    hashes = set()
    for linha in r.stdout.splitlines():
        if linha.startswith(b":"):
            hashes.update(h.decode() for h in linha.split()[2:4])
    hashes.discard("0" * 40)  # criacao e remocao trazem zeros do lado que nao existe
    return sorted(hashes)


def retidos(kit):
    """Hashes de versoes antigas cujo conteudo o pacote nao leva. Uma por linha; # comenta."""
    caminho = os.path.join(kit, RETIDO)
    hashes = set()
    if not os.path.isfile(caminho):
        return hashes
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            linha = linha.split("#", 1)[0].strip()
            if not linha:
                continue
            if not re.fullmatch(r"[0-9a-f]{40}", linha):
                sair(f"{RETIDO}:{n}: esperado um hash de 40 caracteres")
            hashes.add(linha)
    return hashes



def achados(kit, pecas, objetos):
    """{(origem, hash): motivo} de cada versao que a trava acusa. Roda a trava que mora ao lado deste
    script, na raiz do kit alvo (as excecoes sao as dele), sobre uma copia do que iria ao pacote, com o
    pecas.json no formato final: o modo --historico le dali."""
    trava = os.path.join(KIT, TRAVA)
    if not os.path.isfile(trava):
        sair("falta " + TRAVA + ": sem a trava de generico, o historico nao vai ao pacote")
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "objetos"))
        for h, dados in objetos.items():
            with open(os.path.join(tmp, "objetos", h), "wb") as f:
                f.write(dados)
        with open(os.path.join(tmp, "pecas.json"), "w", encoding="utf-8") as f:
            json.dump({"formato": 1, "pecas": pecas}, f)
        r = subprocess.run(["sh", trava, "--historico", tmp], cwd=kit, capture_output=True)
    erro = r.stderr.decode("utf-8", "replace").splitlines()
    if r.returncode not in (0, 1):
        sair("a trava de generico nao conferiu o historico: " + " ".join(erro))
    for linha in erro:  # o aviso de lista ausente diz que so a camada de padroes rodou
        if "achado(s)" not in linha:
            print(linha, file=sys.stderr)
    achou = {}
    for linha in r.stdout.decode("utf-8", "replace").splitlines():
        m = ACHADO.match(linha)
        if not m:
            sair("a trava de generico deu uma linha fora do formato no historico")
        achou.setdefault((m["origem"], m["hash"]), m["motivo"])
    if r.returncode == 1 and not achou:
        sair("a trava de generico saiu 1 sem achado no formato")
    return achou


def origens(kit, manifesto):
    """Cada origem do manifesto. Pasta abre em arquivos, em ordem e sem __pycache__, como no atualizar.py."""
    for p in manifesto:
        caminho = os.path.join(kit, p["origem"])
        if os.path.isdir(caminho):
            for raiz, dirs, arqs in os.walk(caminho):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for a in sorted(arqs):
                    yield os.path.relpath(os.path.join(raiz, a), kit)
        elif os.path.isfile(caminho):
            yield p["origem"]
        else:
            sair("a peca " + p["origem"] + " nao existe no kit")


def com_texto(kit, dados):
    """As origens cujo texto antigo alguem le: as instancias (remocao.py) e o pre-commit (migracao.py)."""
    return {HOOK_ORIGEM} | set(origens(kit, dados.get("instancias", [])))


def main():
    kit = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else KIT)
    topo = git(kit, "rev-parse", "--show-toplevel")
    if topo.returncode:
        sair(kit + " nao e um repositorio git")
    # Pasta dentro de outro repositorio: o git que responde seria o outro, e o historico sairia errado.
    if os.path.realpath(topo.stdout.decode().strip()) != os.path.realpath(kit):
        sair(kit + " nao e a raiz do proprio repositorio git")
    # Clone raso nao tem os commits antigos: o historico sairia pela metade, sem aviso.
    if git(kit, "rev-parse", "--is-shallow-repository").stdout.strip() == b"true":
        sair("clone raso: o historico precisa do git completo (git fetch --unshallow)")

    with open(os.path.join(kit, "maquina.json"), encoding="utf-8") as f:
        dados = json.load(f)
    # Peca e instancia: as duas levam os hashes. A instancia nao tem destino aqui, so a origem.
    manifesto = list(dados["pecas"]) + list(dados.get("instancias", []))

    # Tudo em memoria antes de apagar a pasta: se algo falha, o historico anterior fica como estava.
    retido = retidos(kit)
    lidas = com_texto(kit, dados)
    pecas, objetos, atuais = {}, {}, {}
    for origem in sorted(set(origens(kit, manifesto))):
        hashes = sorted(set(historico(kit, origem)))
        atual = blob(os.path.join(kit, origem))
        if atual in retido:
            sair(f"{RETIDO} retem {atual}, que e a versao atual de {origem}: ela vai ao pacote de qualquer jeito")
        pecas[origem] = {"atual": atual, "historico": hashes}
        with open(os.path.join(kit, origem), "rb") as f:
            atuais[atual] = f.read()
        for h in hashes if origem in lidas else ():
            if h in objetos or h in retido:
                continue
            r = git(kit, "cat-file", "blob", h)
            if r.returncode != 0:
                sair("git cat-file falhou em " + h)
            objetos[h] = r.stdout

    # A versao atual tambem se confere: com a arvore suja, ela ainda nao esta no historico do git.
    achou = achados(kit, pecas, dict(atuais, **objetos))
    sujas = sorted(f"{o} ({m})" for (o, h), m in achou.items() if h == pecas[o]["atual"])
    if sujas:
        sair("versao atual com achado da trava de generico, corrija antes de empacotar: " + ", ".join(sujas))
    if achou:
        linhas = sorted(f"  {h}  # {o} ({m})" for (o, h), m in achou.items())
        sair(f"versao antiga com achado da trava de generico. O conteudo dela nao pode ir ao pacote:\n"
             f"acrescente a {RETIDO} (o hash fica no historico, o conteudo nao vai):\n" + "\n".join(linhas))

    destino = os.path.join(kit, "historico")
    # Refaz tudo: objeto de versao que saiu do manifesto nao pode sobrar no pacote.
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(os.path.join(destino, "objetos"))
    for h, dados in objetos.items():
        with open(os.path.join(destino, "objetos", h), "wb") as f:
            f.write(dados)
    texto = json.dumps({"formato": 1, "pecas": pecas}, sort_keys=True, indent=1, ensure_ascii=False)
    with open(os.path.join(destino, "pecas.json"), "wb") as f:
        f.write((texto + "\n").encode("utf-8"))
    usados = {h for p in pecas.values() for h in p["historico"]} & retido
    nota = f", {len(usados)} versao(oes) retida(s) sem conteudo" if usados else ""
    print(f"gerar-historico: {len(pecas)} origens, {len(objetos)} objetos em {destino}{nota}")


if __name__ == "__main__":
    main()
