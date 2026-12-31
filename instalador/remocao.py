"""O plano de remoção: o que pode sair do projeto, o que é do usuário e o que fica.

planejar(ctx, opcoes) é puro: lê o estado e devolve (acoes, pendencias, contagem), sem escrever
nada. Quem aplica é o acoes.executar; quem decide é este arquivo. A checagem de segurança mora
AQUI, não no executor: apaga só entra para o que é do kit.

O que é do kit:
- peça cujo blob do destino está no histórico da origem, ou está registrado em adaptadas no
  kit.json (quem portou à mão não perde o registro: o remover reconhece);
- instância cujo blob é o do template — ninguém preencheu —, ou o de uma versão que o template já
  teve (o histórico leva as instâncias, e o modelo muda depois da cópia), ou que difere de alguma
  dessas versões só pelos modelos que o instalar grava (o que o kit.json registra, mais o padrão que
  ele aplica; o modelo da versão se preenche antes de comparar): a gravação é do instalar, não do
  projeto (o mesmo critério das adaptadas);
- o que o kit já entregou e aposentou (as aposentadas do manifesto), se está como ele o entregou;
- o spec/_fontes/kit.json, que é do kit inteiro.

O painel, que mora na pasta do git, sai inteiro, de todas as pastas de trabalho, e sem backup: um comando o refaz.
Dele ficam os fatos (quando cada tarefa andou), como fica o mapa do kit. Vale também onde o kit já não está.

O que NÃO é do kit (vira pendência, nunca apaga):
- peça ou instância editada ou preenchida: "apague à mão";
- core.hooksPath com valor alheio;
- memória ($MEM) sem a flag memoria;
- o resto da pasta spec/ sem a flag spec.
- o sobreposto do atalho 4 (prumo.ambiente no .git/config): a ligação sai, o git-dir fica com o histórico do dev,
  e o relatório diz o caminho, os commits que não saíram e o comando para apagá-lo à mão.

settings.json preenchido (que não se apaga): a ação reescreve tira dele o que cita peça que não vai
estar no projeto depois da remoção, o statusLine, os allows e as quatro negações Agent(...) do kit. Ela
vai ANTES de todo apaga, porque o acoes.executar para na primeira falha e o arquivo não pode ficar
chamando o que já saiu. Sem JSON legível, o remover não consegue tirar o hook: a peça que ele cita
fica, como pendência que diz por quê. O plugin core do OpenCode que você editou fica, e com ele ficam
o safety-net.sh, o trava-pleno.py e o settings.json com o deny, que ele usa.

Formas das ações: painel, apaga, pasta-fora, desconfig, linha-fora e reescreve (as de remoção do acoes.py). O
destino de apaga é relativo ao projeto, ou absoluto para a memória. resumo(proj, acoes) diz o plano em
palavras de quem usa, agrupado por pasta e com contagem: é o que a tela mostra.

ctx tem a forma do 271126 (kit, proj, manifesto, respostas, git, mem); git é a raiz do repositório
ou None. opcoes é {"spec": bool, "memoria": bool}. contagem é (n_arquivos, n_pastas) do que entra
em apaga e pasta-fora. Pendências: {"categoria", "onde", "texto", "problema"}: a categoria em
palavra de quem usa (memória, editado, git, spec) e o id do roteiro.
"""
import importlib.util
import json
import os
import shlex

from instalador import acoes as acoes_mod
from instalador import atalho as atalho_mod
from instalador import com_painel
from instalador import git as git_do_kit
from instalador import modelos as modelos_mod
from instalador import destinos as destinos_mod
from instalador.respostas import HOOKS_PATH, PADRAO_MODELO, kit_json_path, ler_kit_json
from instalador.respostas import git as _git
from instalador.ambiente import sobreposto as sob
from instalador.ambiente.contrato import ContratoAmbiente as C
from instalador.nucleo.aposentadas import declaradas, estado_de


SETTINGS = ".claude/settings.json"
PLUGIN = ".opencode/plugins/safety-net.js"
# O que o plugin chama: sem o safety-net.sh, o trava-pleno.py e o settings.json com o deny, ele barra toda
# chamada no OpenCode (safety-net.js, o `rodarHook` e o `task`).
DO_PLUGIN = (".claude/hooks/safety-net.sh", ".claude/hooks/trava-pleno.py", SETTINGS)


def _atualizar(kit):
    """blob, historico e nome do atualizar.py do kit, por importlib, como o acoes faz com o main."""
    spec = importlib.util.spec_from_file_location("atualizar_kit", os.path.join(kit, "atualizar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _json_dict(texto):
    """O texto é um JSON que abre em objeto? Uma versão antiga do modelo pode não ser."""
    try:
        return isinstance(json.loads(texto), dict)
    except ValueError:
        return False


def _sem_ordem(cfg):
    """O settings.json com as listas de permissão em ordem fixa: o atualizar soma a regra no fim, e a ordem não muda nada."""
    perm = cfg.get("permissions")
    if not isinstance(perm, dict):
        return cfg
    return dict(cfg, permissions={k: sorted(v, key=str) if isinstance(v, list) else v for k, v in perm.items()})


def _bytecode(caminho):
    """É um __pycache__ só de .pyc (arquivo de verdade): o que o Python grava ao rodar o hook, e o kit regera."""
    if os.path.basename(caminho) != "__pycache__" or os.path.islink(caminho) or not os.path.isdir(caminho):
        return False
    try:
        nomes = os.listdir(caminho)
    except OSError:
        return False
    return all(n.endswith(".pyc") and os.path.isfile(os.path.join(caminho, n))
               and not os.path.islink(os.path.join(caminho, n)) for n in nomes)


def _arquivos_da_peca(kit, origem):
    """A peça que é pasta abre em arquivos, como o atualizar faz; devolve caminhos relativos ao kit."""
    base = os.path.join(kit, origem)
    saida = []
    if os.path.isdir(base):
        for raiz, dirs, arqs in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for a in sorted(arqs):
                saida.append(os.path.relpath(os.path.join(raiz, a), kit))
    elif os.path.isfile(base):
        saida.append(origem)
    return saida


def _texto_sobreposto(proj, gitdir):
    """O que o relatório diz do sobreposto que fica: os commits que não saíram (ou sem remoto) e o comando para
    apagá-lo. Só lê o git-dir; a contagem é a do git, pelo remoto ambiente (o ramo main)."""
    if not os.path.isfile(os.path.join(gitdir, "HEAD")):
        estado = "sem commits"
    elif C.git_sobreposto(gitdir, proj, "remote", "get-url", C.REMOTO).returncode:
        estado = "sem remoto"
    else:
        base = "refs/remotes/%s/%s" % (C.REMOTO, C.RAMO)
        args = ["rev-list", "--count", "HEAD"]
        if C.git_sobreposto(gitdir, proj, "rev-parse", "--verify", "-q", base).returncode == 0:
            args.append("^" + base)
        r = C.git_sobreposto(gitdir, proj, *args)
        n = r.stdout.strip() if r.returncode == 0 else "0"
        estado = "1 commit não enviado" if n == "1" else "%s commits não enviados" % n
    return "repositório do ambiente desligado, sem apagar: %s. Para apagar à mão: rm -rf %s" % (estado, shlex.quote(gitdir))


def planejar(ctx, opcoes):
    """Devolve (acoes, pendencias, (n_arquivos, n_pastas)) do que é do kit neste projeto."""
    proj, mem, kit, man = ctx["proj"], ctx["mem"], ctx["kit"], ctx["manifesto"]
    acoes, pend = [], []
    universo = set()  # o destino de cada peça e instância do manifesto, no projeto ou não

    roteiro = {"memória": "remover-memoria", "editado": "remover-editado", "git": "remover-hooks-path",
               "spec": "remover-spec"}

    def add(categoria, onde, texto):
        pend.append({"categoria": categoria, "onde": onde, "texto": texto, "problema": roteiro[categoria]})

    atualizar = _atualizar(kit)
    kj = ler_kit_json(proj)
    adaptadas = kj.get("adaptadas") if isinstance(kj.get("adaptadas"), dict) else {}
    na_raiz = bool(ctx.get("git")) and os.path.realpath(ctx["git"]) == os.path.realpath(proj)

    def apagavel(caminho, origem_rel):
        """O arquivo é do kit: blob no histórico da origem, ou registrado em adaptadas."""
        try:
            b = atualizar.blob(caminho)
        except OSError:
            return False
        if b in atualizar.historico(origem_rel):
            return True
        reg = adaptadas.get(atualizar.nome(proj, caminho))
        return bool(reg) and reg.get("local") == b

    def memoria(destino, origem_rel):
        """Peça de memória: sem a flag vira pendência; com ela, a mesma regra de blob."""
        caminho = os.path.join(mem, destino[len("$MEM/"):])
        if not os.path.lexists(caminho):
            return
        if not opcoes.get("memoria"):
            add("memória", caminho, "memória do runtime: rode com --memoria para levar")
            return
        if apagavel(caminho, origem_rel):
            acoes.append({"tipo": "apaga", "destino": caminho})
        else:
            add("memória", caminho, "editado por você; apague à mão")

    # --- peças e instâncias ---
    for peca in man.get("pecas", []):
        destino = peca["destino"]
        if destino == atalho_mod.ATALHO and atalho_mod.ocupado(proj):
            continue  # o nome é da pessoa: não se apaga nem se cita
        if destino.startswith("$MEM/"):
            for origem_rel in _arquivos_da_peca(kit, peca["origem"]):
                memoria(destino, origem_rel)
            continue
        e_pasta = os.path.isdir(os.path.join(kit, peca["origem"]))
        for origem_rel in _arquivos_da_peca(kit, peca["origem"]):
            rel = os.path.relpath(origem_rel, peca["origem"]) if e_pasta else ""
            rel_destino = os.path.normpath(os.path.join(destino, rel)) if rel else destino
            caminho = os.path.join(proj, rel_destino)
            universo.add(rel_destino)
            if not os.path.lexists(caminho):
                continue
            if apagavel(caminho, origem_rel):
                acoes.append({"tipo": "apaga", "destino": rel_destino})
            else:
                add("editado", rel_destino, "editado por você; apague à mão")

    modelos_kj = kj["modelos"] if isinstance(kj.get("modelos"), dict) else {}

    def escolhas_efetivas(runtime):
        """O que o instalar pode ter gravado nesse runtime: o que o kit.json registra, mais o
        padrão do kit para o papel sem resposta (o padrão não se grava, mas se aplica)."""
        por_kj = modelos_kj.get(runtime) if isinstance(modelos_kj.get(runtime), dict) else {}
        return {papel: por_kj.get(papel) or PADRAO_MODELO.get(runtime, {}).get(papel)
                for papel in modelos_mod.PAPEIS}

    def versoes_da_instancia(inst):
        """Os textos que o modelo da instância já teve: o atual do kit e, do histórico, cada versão antiga
        (no clone o git, no pacote o historico/objetos). O blob de uma versão que o pacote reteve não tem
        texto, e fica de fora: o blob dela ainda vale na comparação direta."""
        textos = []
        for h in sorted(atualizar.historico(inst["origem"])):
            texto = atualizar.texto_do_blob(h)
            if texto is not None:
                textos.append(texto)
        return textos

    def instancia_apagavel(caminho, inst):
        """A instância é do kit: igual a alguma versão do modelo (a atual ou uma que o kit já teve, porque o
        modelo muda depois da cópia), ou diferente dela só pelos modelos que o instalar grava (o kit.json
        registra, mais o padrão que ele aplica), com os modelos preenchidos na versão antes de comparar."""
        template = os.path.join(kit, inst["origem"])
        if not os.path.isfile(template):
            return False
        b = atualizar.blob(caminho)
        if b == atualizar.blob(template) or b in atualizar.historico(inst["origem"]):
            return True
        runtime = inst.get("sinal")
        escolhas = escolhas_efetivas(runtime)
        if not escolhas:
            return False
        destino = inst["destino"]
        try:
            with open(template, encoding="utf-8") as f:
                modelos_do_kit = [f.read()] + versoes_da_instancia(inst)
            with open(caminho, encoding="utf-8") as f:
                texto_proj = f.read()
        except (OSError, ValueError):
            return False
        if destino == "opencode.json":
            try:
                dados_proj = json.loads(texto_proj)
                return any(dados_proj == modelos_mod.com_modelos_opencode(base, escolhas)
                           for t in modelos_do_kit if _json_dict(t)
                           for base in (json.loads(t), modelos_mod.sem_lacuna_opencode(json.loads(t))))
            except ValueError:
                return False
        papel = modelos_mod.AGENTES_POR_PAPEL.get(runtime, {}).get(destino)
        if not papel:
            return False
        valor, opencode = escolhas.get(papel), runtime == "opencode"
        for t in modelos_do_kit:
            if not valor:  # o papel sem escolha: no opencode, o arquivo do kit sem a lacuna
                esperados = [modelos_mod.tirar_lacuna(t)] if opencode else []
            elif opencode:  # gravado sobre a lacuna, ou incluído depois no arquivo já sem ela
                esperados = [modelos_mod.trocar_model(t, valor),
                             modelos_mod.trocar_model(modelos_mod.tirar_lacuna(t), valor, incluir=True)]
            else:
                esperados = [modelos_mod.trocar_model(t, valor)]
            if texto_proj in esperados:
                return True
        return False

    for inst in man.get("instancias", []):
        destino = inst["destino"]
        if destino.startswith("$MEM/"):
            memoria(destino, inst["origem"])
            continue
        caminho = os.path.join(proj, destino)
        universo.add(destino)
        if not os.path.lexists(caminho):
            continue
        # a instância confere com o modelo do kit, o atual ou uma versão que ele já teve: ninguém preencheu.
        # O modelo muda depois da cópia, então só o atual não basta.
        if instancia_apagavel(caminho, inst):
            acoes.append({"tipo": "apaga", "destino": destino})
        else:
            add("editado", destino, "preenchida pelo projeto; apague à mão")

    # --- o que o kit já entregou e aposentou: quem remove sem ter atualizado ainda tem ---
    for destino, entregues in declaradas(man).items():
        universo.add(destino)
        caminho = os.path.join(proj, destino)
        if not os.path.lexists(caminho):
            continue
        try:
            b = atualizar.blob(caminho)
        except OSError:
            b = None  # sem blob não é arquivo comum: fica, como a apagavel trata
        if estado_de(b, entregues) == "aposentada":
            acoes.append({"tipo": "apaga", "destino": destino})
        else:
            add("editado", destino, "editado por você; apague à mão")

    # --- o que fica por causa de outra coisa que fica, e o settings.json que não se apaga ---
    def apagando():
        return {a["destino"] for a in acoes if a["tipo"] == "apaga"}

    def fica(destino, texto):
        """A peça sai do plano de apaga e vira pendência: o que fica a usa."""
        acoes[:] = [a for a in acoes if not (a["tipo"] == "apaga" and a["destino"] == destino)]
        pend[:] = [p for p in pend if p["onde"] != destino]
        add("editado", destino, texto)

    do_plugin = "%s, que você editou, o usa; apague os dois à mão" % PLUGIN
    segura_o_settings = False
    plugin_fica = os.path.lexists(os.path.join(proj, PLUGIN)) and PLUGIN not in apagando()
    if plugin_fica:
        for d in DO_PLUGIN:
            if d in apagando():
                fica(d, do_plugin)
                segura_o_settings = segura_o_settings or d == SETTINGS

    inst_dest = {i["destino"] for i in man.get("instancias", [])}

    def so_do_kit(cfg, ausentes):
        """O settings.json é só do kit: tirado o que o remover tira (a fiação das peças que saem, os allows, as
        negações), sobra o mesmo que sobra de uma versão que o kit entregou, a atual ou uma do histórico. A
        fiação que o atualizar acrescentou a um projeto antigo é desse resto, e é por isso que o blob não
        bate. Chave que o projeto escreveu, ou valor que ele mudou, deixa o resto diferente: fica."""
        inst = next((i for i in man.get("instancias", []) if i["destino"] == SETTINGS), None)
        template = os.path.join(kit, inst["origem"]) if inst else ""
        if not os.path.isfile(template):
            return False
        try:
            with open(template, encoding="utf-8") as f:
                versoes = [f.read()] + versoes_da_instancia(inst)
        except (OSError, ValueError):
            return False
        resto = _sem_ordem(acoes_mod.settings_sem_kit(cfg, ausentes))
        for t in versoes:
            if _json_dict(t) and _sem_ordem(acoes_mod.settings_sem_kit(json.loads(t), ausentes)) == resto:
                return True
        return False
    caminho_s = os.path.join(proj, SETTINGS)
    if SETTINGS in inst_dest and os.path.isfile(caminho_s) and SETTINGS not in apagando():
        texto_s, cfg_s = "", None
        try:
            with open(caminho_s, encoding="utf-8") as f:
                texto_s = f.read()
            cfg_s = json.loads(texto_s)
        except (OSError, ValueError):
            pass
        if isinstance(cfg_s, dict):
            sai = apagando()
            ausentes = {d for d in universo if d in sai or not os.path.lexists(os.path.join(proj, d))}
            if not plugin_fica and so_do_kit(cfg_s, ausentes):
                # só o que o kit escreveu, numa versão que ele já teve, mais a fiação que o atualizar ligou
                acoes.append({"tipo": "apaga", "destino": SETTINGS})
                pend[:] = [p for p in pend if p["onde"] != SETTINGS]
            elif acoes_mod.settings_sem_kit(cfg_s, ausentes) != cfg_s:
                acoes.insert(0, {"tipo": "reescreve", "destino": SETTINGS, "ausentes": sorted(ausentes)})
                pend[:] = [p for p in pend if p["onde"] != SETTINGS]
                add("editado", SETTINGS, ("o plugin do OpenCode que você editou usa o deny dele; "
                                          if segura_o_settings else "preenchido pelo projeto; ")
                    + "o remover tirou dele o que era do kit, e o original está no backup; apague à mão o resto")
        else:
            # sem JSON legível o remover não tira o hook: a peça que ele cita fica, senão o hook barra
            for d in sorted(acoes_mod.citados(texto_s, apagando())):
                fica(d, "%s não é JSON legível e o hook dele chama este arquivo: o remover não consegue tirar "
                     "o hook, e sem o arquivo ele barra; conserte o JSON e rode de novo, ou apague os dois à mão"
                     % SETTINGS)
            pend[:] = [p for p in pend if p["onde"] != SETTINGS]
            add("editado", SETTINGS, "não é JSON legível: o remover não a reescreveu; conserte o JSON e rode "
                "de novo, ou apague à mão")

    # --- o kit.json ---
    if os.path.lexists(kit_json_path(proj)):
        acoes.append({"tipo": "apaga", "destino": os.path.relpath(kit_json_path(proj), proj)})

    # --- pastas do kit que ficariam vazias, de baixo para cima ---
    # A remoção apaga arquivos; sem esta parte, as pastas de peças e de instâncias (.claude/agents,
    # .opencode/..., spec/_fontes/fixtures) ficariam vazias no projeto. Só entra pasta que o plano
    # esvazia por inteiro: conteúdo do usuário, .git, .claude e .opencode com arquivos ficam.
    planejados = {os.path.realpath(os.path.join(proj, a["destino"]))
                  for a in acoes if a["tipo"] == "apaga"}
    candidatas = set()
    for a in acoes:
        if a["tipo"] != "apaga":
            continue
        caminho = a["destino"] if os.path.isabs(a["destino"]) else os.path.join(proj, a["destino"])
        atual = os.path.realpath(os.path.dirname(caminho))
        raiz = os.path.realpath(proj)
        while raiz != atual and os.path.commonpath([raiz, atual]) == raiz:
            candidatas.add(atual)
            atual = os.path.dirname(atual)
    raiz_proj = os.path.realpath(proj)
    for pasta in man.get("pastas", []):
        alvo = os.path.realpath(os.path.join(proj, pasta["destino"]))
        candidatas.add(alvo)
        # a pasta que o kit criou arrasta a pai que só ela segurava (docs/ de docs/plans): a pai entra
        # quando a filha do kit existe, e sai só se ficar vazia. Pasta vazia sem filha do kit nunca entra.
        atual = os.path.dirname(alvo)
        while os.path.isdir(alvo) and raiz_proj != atual and os.path.commonpath([raiz_proj, atual]) == raiz_proj:
            candidatas.add(atual)
            atual = os.path.dirname(atual)

    vazio = {}

    def esvazia(caminho):
        if caminho in vazio:
            return vazio[caminho]
        try:
            nomes = os.listdir(caminho)
        except OSError:
            return False
        for nome in nomes:
            filho = os.path.realpath(os.path.join(caminho, nome))
            if filho in planejados or _bytecode(os.path.join(caminho, nome)):
                continue  # o bytecode que o Python gravou ao rodar a peça sai junto com a pasta
            if os.path.isdir(filho) and not os.path.islink(filho) and esvazia(filho):
                continue
            vazio[caminho] = False
            return False
        vazio[caminho] = True
        return True

    for caminho in sorted(candidatas, key=lambda c: c.count(os.sep), reverse=True):
        if not os.path.isdir(caminho) or os.path.islink(caminho):
            continue
        if esvazia(caminho):
            for nome in sorted(os.listdir(caminho)):  # o __pycache__ sai antes da pasta que o guarda
                if _bytecode(os.path.join(caminho, nome)):
                    acoes.append({"tipo": "pasta-fora", "bytecode": True,
                                  "destino": os.path.relpath(os.path.join(caminho, nome), proj)})
            acoes.append({"tipo": "pasta-fora", "destino": os.path.relpath(caminho, proj)})
            planejados.add(caminho)
            vazio[caminho] = True

    # --- a trava ---
    _, hooks = _git(proj, "config", "--get", "core.hooksPath")
    if hooks == HOOKS_PATH:
        acoes.append({"tipo": "desconfig", "chave": "core.hooksPath", "valor": HOOKS_PATH})
    elif hooks:
        add("git", "core.hooksPath",
            "valor alheio (%s): desconfigure à mão com git config --unset core.hooksPath" % hooks)

    # --- o sobreposto do atalho 4: a ligação sai do .git/config e o git-dir fica, com o histórico do dev ---
    gitdir = sob.ligado(proj)
    if gitdir:
        acoes.append({"tipo": "desconfig", "chave": C.CHAVE_AMBIENTE, "valor": gitdir})
        pend.append({"categoria": "git", "onde": gitdir, "problema": None,
                     "texto": _texto_sobreposto(proj, gitdir)})

    # --- as linhas de ignore que o instalar escreveu: só as exatas do manifesto, e só as que
    # estão lá — a segunda chamada não tem nada a fazer ---
    caminhos = list(man.get("ignorar", {}).get("time", [])) + list(man.get("ignorar", {}).get("escolha", []))

    def linhas_de(caminho):
        try:
            with open(os.path.join(proj, caminho), encoding="utf-8") as f:
                return f.read().splitlines()
        except OSError:
            return []

    tiradas = [c for c in caminhos if c in linhas_de(".gitignore")]
    for c in tiradas:
        acoes.append({"tipo": "linha-fora", "arquivo": ".gitignore", "texto": c})
    # o .gitignore que o instalar criou só com as linhas do kit: tiradas elas, sobra vazio. Sai se o git não
    # o rastreia (o rastreado é do projeto, e o com texto dele nunca fica vazio); sem git, não há como saber.
    if tiradas and ctx.get("git") and not "".join(
            l for l in linhas_de(".gitignore") if l not in tiradas).strip():
        rastreado, _ = _git(proj, "ls-files", "--error-unmatch", "--", ".gitignore")
        if rastreado == 1:
            acoes.append({"tipo": "apaga", "destino": ".gitignore"})
    if na_raiz:
        code, rel = _git(proj, "rev-parse", "--git-path", "info/exclude")
        if code == 0 and rel:
            # o exclude leva as listas do manifesto e as linhas que o destinos.py escreve (todas_as_linhas dos
            # grupos do manifesto, ou GRUPOS_PADRAO); só a linha exata, e cada texto uma vez
            todas = destinos_mod.todas_as_linhas(man.get("grupos") or destinos_mod.GRUPOS_PADRAO)
            do_exclude = caminhos + [c for c in todas if c not in caminhos]
            # as do ./prumo saem em par, como entraram: um /prumo sozinho é da pessoa
            if all(c in linhas_de(rel) for c in git_do_kit.LINHAS_ATALHO):
                do_exclude += git_do_kit.LINHAS_ATALHO
            for c in do_exclude:
                if c in linhas_de(rel):
                    acoes.append({"tipo": "linha-fora", "arquivo": rel, "texto": c})

    # --- o que ficou ---
    if os.path.isdir(os.path.join(proj, "spec")) and not opcoes.get("spec"):
        add("spec", "spec/", "spec/ fica: --spec apaga a pasta inteira, com backup")

    # antes de tudo: sem a cópia, os avisos que ainda estão no projeto e nas outras pastas de trabalho não fazem nada
    if com_painel.ha(proj):
        acoes.insert(0, {"tipo": "painel"})

    n_arquivos = sum(1 for a in acoes if a["tipo"] == "apaga")
    n_pastas = sum(1 for a in acoes if a["tipo"] == "pasta-fora")
    return acoes, pend, (n_arquivos, n_pastas)


def _grupo(proj, caminho, pasta=False):
    """A pasta que agrupa o que sai: a primeira do caminho no projeto (.claude/, spec/), o próprio
    arquivo na raiz, e a pasta inteira, com ~, para o que é de fora, como a memória."""
    if os.path.isabs(caminho):
        if caminho.startswith(proj + os.sep):
            caminho = os.path.relpath(caminho, proj)
        else:
            from instalador import ui
            return ui.curto(os.path.dirname(caminho)) + "/"
    partes = caminho.split("/", 1)
    return partes[0] + "/" if len(partes) > 1 or pasta else partes[0]


def _conta(n, um, varios):
    return "%d %s" % (n, um if n == 1 else varios)


def resumo(proj, acoes):
    """O plano em palavras de quem usa, agrupado por pasta e com contagem, na ordem em que cada grupo
    aparece. Devolve [{"rotulo", "valor", "indices"}]; indices são as posições das ações do grupo,
    para quem mostra o resultado marcar o que foi feito."""
    grupos, ordem = {}, []

    def entra(chave, rotulo, i):
        if chave not in grupos:
            grupos[chave] = {"rotulo": rotulo, "arquivos": 0, "pastas": 0, "linhas": 0, "indices": []}
            ordem.append(chave)
        grupos[chave]["indices"].append(i)
        return grupos[chave]

    for i, a in enumerate(acoes):
        if a["tipo"] == "painel":
            entra(("painel", ""), "apagar", i)
        elif a["tipo"] == "apaga":
            entra(("apagar", _grupo(proj, a["destino"])), "apagar", i)["arquivos"] += 1
        elif a["tipo"] == "pasta-fora":
            entra(("apagar", _grupo(proj, a["destino"], pasta=True)), "apagar", i)["pastas"] += 1
        elif a["tipo"] == "linha-fora":
            entra(("tirar", a["arquivo"]), "tirar do", i)["linhas"] += 1
        elif a["tipo"] == "desconfig":
            entra(("desfazer", a["chave"]), "desfazer", i)
        elif a["tipo"] == "reescreve":
            entra(("reescrever", a["destino"]), "reescrever", i)
    saida = []
    for chave in ordem:
        g = grupos[chave]
        if chave[0] == "painel":
            valor = "o painel, na pasta do git (não vai ao backup: um comando o refaz)"
        elif chave[0] == "apagar" and not chave[1].endswith("/"):  # um arquivo da raiz, como o CLAUDE.md
            valor = chave[1]
        elif chave[0] == "apagar":
            partes = [_conta(g["arquivos"], "arquivo", "arquivos")] if g["arquivos"] else []
            if g["pastas"]:
                partes.append(_conta(g["pastas"], "pasta vazia", "pastas vazias"))
            valor = "%s (%s)" % (chave[1], ", ".join(partes))
        elif chave[0] == "tirar":
            valor = "%s (%s do kit)" % (chave[1], _conta(g["linhas"], "linha", "linhas"))
        elif chave[0] == "reescrever":
            valor = "%s (tira o que é do kit; o original vai ao backup)" % chave[1]
        elif chave[0] == "desfazer" and chave[1] == C.CHAVE_AMBIENTE:
            valor = "%s (a ligação ao repositório do ambiente; ele fica)" % chave[1]
        else:
            valor = "%s (a trava de commit que o kit ligou)" % chave[1]
        saida.append({"rotulo": g["rotulo"], "valor": valor, "indices": g["indices"]})
    return saida

