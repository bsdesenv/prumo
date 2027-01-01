"""Executor das acoes do instalador: aplica o que os modulos planejam, ou so descreve.

Os modulos planejam e nao escrevem. Quem escreve e este arquivo (e o atualizar.main(), chamado
daqui). Formas, cada acao com "tipo":
  pasta       {"destino"}                           cria a pasta, se falta
  copia       {"origem", "destino", "executavel"}   copia o arquivo; destino que existe nao e tocado
  linha       {"arquivo", "texto"}                  acrescenta a linha, se nenhuma do arquivo e igual
  git-config  {"chave", "valor"}                    git -C PROJ config CHAVE VALOR
  kitjson     {"dados"}                             mescla em spec/_fontes/kit.json
  apaga       {"destino"}                           apaga o arquivo; o que falta vai a pulado
  desconfig   {"chave", "valor"}                    git config --unset so se o valor atual e o dado
  linha-fora  {"arquivo", "texto"}                  remove a linha exata; o resto sai byte a byte
  pasta-fora  {"destino"[, "bytecode"]}             rmdir de pasta vazia; com conteudo, pulado; com "bytecode",
                                                    o __pycache__ leva antes os .pyc que tem
  reescreve   {"destino", "ausentes"}               tira do settings.json (JSON legivel) o que cita peca
                                                    ausente, o statusLine, os allows, as quatro negacoes
                                                    Agent(...) e as perguntas (ask) do kit, e a regra e o
                                                    evento que esvaziam;
                                                    sem nada a tirar, pulado. Vai antes de todo apaga: a
                                                    execucao para na primeira falha, e o arquivo nao pode
                                                    ficar chamando o que ja saiu
  painel      {}                                    tira o painel do projeto; o que não sai não para o resto
  atualizar  {"kit", "previstas", "arquivos"}      roda atualizar.main(argv, resultado) no mesmo processo
  modelos     {"modelos": {harness: {papel: id}}, "origens": {...}}  grava o model dos agentes e do opencode.json

Destinos sao relativos ao projeto; a origem da copia e absoluta. O destino de apaga e pasta-fora
tambem pode ser absoluto, para a memoria.

executar(acoes, proj) aplica na ordem e devolve:
  {"feito": [linha], "pulado": [linha], "falhou": [{"acao", "texto", "erro", "motivo"}],
   "atualizar": None ou {"codigo", "aplicadas", "pendentes": [{"estado", "caminho"}], "avisos",
                         "motivo", "saida"}: o resultado que o atualizar.main preenche, e o texto
                         que ele imprimiu,
   "modelos": None ou {"feito": [linha], "pulado": [linha], "falhou": [linha]},
   "painel": a frase da ação painel: o que ficou dele ou por que não saiu, ou ""}
  pulado e o que nao precisou escrever (pasta ja existe, linha ja esta, git config ja com o valor,
  kit.json ja igual, apaga sem o arquivo, desconfig sem a chave ou com valor alheio, linha-fora
  sem a linha, pasta-fora com conteudo, reescreve sem nada a tirar): rodar de novo, sem resposta nova, nao escreve nada.
  A acao atualizar nao vai a feito nem a pulado: o resultado dela e o campo "atualizar".
  A acao modelos vai com uma linha so a feito (gravou algo) ou a pulado (nada gravado), e o
  detalhe por arquivo fica no campo "modelos", com o motivo de cada pulado e de cada falho. O arquivo
  de modelo que falha não para os outros; acertados todos, a ação entra em falhou.
  A acao que falha (permissao negada, disco cheio, git que recusa, arquivo ilegivel) para a
  execucao: entra em falhou, com a excecao e o motivo numa linha, e as seguintes nao rodam. O que
  veio antes fica em feito e pulado: quem chama relata o estado parcial, nunca um traceback. Erro de
  programacao (TypeError, KeyError...) continua subindo, menos no atualizar, que e um programa
  inteiro: qualquer excecao dele e falha da acao. Ele restaura sys.argv e sys.stdout antes. Ctrl-C tambem para, com "interrompido": True no resultado.

escreveria(acao, proj) diz se a ação da instalação (pasta, copia, linha, linha-fora, git-config, kitjson,
modelos)
mudaria algo, pela mesma regra do pulado, sem escrever. diagnosticar_kit(kit, proj, kit_json) roda o
atualizar em modo diagnóstico, com aquele kit.json, e devolve o resultado dele.

descrever(acoes) devolve uma linha por acao, sem escrever nada. As linhas de feito e pulado
usam o mesmo texto.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys

from instalador import com_painel
from instalador import destinos as D
from instalador import modelos
from instalador.ambiente import local as ambiente_local
from instalador.ambiente import sobreposto as sobreposto_mod
from instalador.borda import gravacao

# As negacoes que o kit poe no deny so para rotear aos agentes dele; sem os agentes, so atrapalham.
NEGACOES_DO_KIT = ("Agent(Explore)", "Agent(Plan)", "Agent(general-purpose)", "Agent(claude)")
# As perguntas do kit: o settings.json pede o sim antes de gravar o .mcp.json, o opencode.json, o opencode.jsonc e os dois settings.
PERGUNTAS_DO_KIT = ("Edit(.mcp.json)", "Edit(opencode.json)", "Edit(opencode.jsonc)",
                    "Edit(**/.claude/settings.json)", "Edit(**/.claude/settings.local.json)")
# As proteções do kit: o deny que segura as peças da trava (a lista, a pasta guarda/, o safety-net, os trava-*.py,
# a prumo_frente/ e o plugin do OpenCode). Quem as muda é a pessoa.
PROTECOES_DO_KIT = ("Edit(**/.claude/guarda.json)", "Edit(**/.claude/hooks/guarda/**)", "Edit(**/.claude/hooks/safety-net.sh)",
                    "Edit(**/.claude/hooks/trava-*.py)", "Edit(**/.claude/hooks/prumo_frente/**)", "Edit(**/.opencode/plugins/safety-net.js)")
# A espera do limite de uso que o kit põe no env, com os valores do settings.json do kit. Só sai a chave que ainda
# tem o valor do kit: a que a pessoa mudou fica.
ENV_DO_KIT = {"CLAUDE_CODE_RETRY_WATCHDOG": "1", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "19800000",
              "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS": "600000"}
SUBCHAVES = ("opcionais", "git", "modelos")  # o kitjson mescla estas, em todos os níveis; as outras chaves de topo substituem


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def _texto(a):
    """A linha da acao. Tambem valida o tipo, antes de qualquer escrita da acao."""
    t = a["tipo"]
    if t == "pasta":
        return f"pasta {a['destino']}"
    if t == "copia":
        return f"copia {a['destino']}"
    if t == "linha":
        return f"linha {a['arquivo']}: {a['texto']}"
    if t == "git-config":
        return f"git config {a['chave']} {a['valor']}"
    if t == "kitjson":
        return f"kit.json: mescla {', '.join(a['dados'])}"
    if t == "apaga":
        return f"apaga {a['destino']}"
    if t == "desconfig":
        return f"git config --unset {a['chave']} {a['valor']}"
    if t == "linha-fora":
        return f"linha-fora {a['arquivo']}: {a['texto']}"
    if t == "pasta-fora":
        return f"pasta-fora {a['destino']}"
    if t == "reescreve":
        return f"reescreve {a['destino']}"
    if t == "painel":
        return "tira o painel"
    if t == "atualizar":
        return f"atualizar.py --aplicar: {len(a['previstas'])} peças previstas"
    if t == "modelos":
        pares = []
        for r, por in a["modelos"].items():
            pares.append(r + ": " + " ".join(f"{p}={v}" for p, v in por.items()))
        return "modelos: " + " · ".join(pares)
    raise ValueError(f"acao desconhecida: {t}")


def _pasta(a, proj, so_ver=False):
    caminho = os.path.join(proj, a["destino"])
    if os.path.isdir(caminho):
        return False
    if so_ver:
        return True
    os.makedirs(caminho)
    return True


def _copia(a, proj, so_ver=False):
    destino = os.path.join(proj, a["destino"])
    # lexists e nao exists: um link quebrado ja ocupa o nome, e o copyfile escreveria no alvo dele
    if os.path.lexists(destino):
        return False
    if so_ver:
        return True
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    shutil.copyfile(a["origem"], destino)  # copyfile nao leva o modo: o x vem so da acao
    if a["executavel"]:
        os.chmod(destino, os.stat(destino).st_mode | 0o111)
    return True


def _linha(a, proj, so_ver=False):
    caminho = os.path.join(proj, a["arquivo"])
    atual = _ler(caminho)
    if a["texto"] in atual.splitlines():  # linha inteira: um "in" no texto casaria prefixo
        return False
    if so_ver:
        return True
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a", encoding="utf-8") as f:
        if atual and not atual.endswith("\n"):  # sem isso a linha nova colaria na ultima
            f.write("\n")
        f.write(a["texto"] + "\n")
    return True


def _git_config(a, proj, so_ver=False):
    # --local: o valor que vale aqui e o deste clone; regravar o mesmo seria escrita sem mudanca
    atual = subprocess.run(["git", "-C", proj, "config", "--local", "--get", a["chave"]],
                           capture_output=True, text=True)
    if atual.returncode == 0 and atual.stdout.strip() == a["valor"]:
        return False
    if so_ver:
        return True
    subprocess.run(["git", "-C", proj, "config", a["chave"], a["valor"]], check=True, capture_output=True)
    return True


def _mesclar(atual, valor):
    """valor sobre atual, descendo nos dicionários: o que não veio fica como estava. O modelos tem dois
    níveis ({runtime: {papel: id}}), e a flag de um papel só não pode apagar os outros."""
    if not (isinstance(atual, dict) and isinstance(valor, dict)):
        return valor
    return {**atual, **{k: _mesclar(atual.get(k), v) for k, v in valor.items()}}


LISTAS_SOMADAS = ("liberar", "versionar_apesar")


def _como_lista(v):
    """O liberar e o versionar_apesar como lista de textos; o pre-commit aceita também um texto só."""
    if isinstance(v, list):
        return list(v)
    return [v] if isinstance(v, str) and v else []


def _git_ambiente(atual, dados):
    """O bloco git que dados faz sobre atual (AC-2104). Sem ignorar, versionar nem destinos em dados, é o
    _mesclar de sempre. Com destinos, as chaves legadas saem; com ignorar ou versionar, saem destinos, fora e
    mensagem: as duas formas nunca ficam juntas. O _somar de dados são as entradas que o kit soma ao liberar e
    ao versionar_apesar: o git.somado registra o que ele pôs, e trocar tira só isso. Uma entrada que já estava
    na lista (do dev, antes da primeira escrita) não se registra e sobrevive à troca."""
    dados = dict(dados)
    soma = dados.pop("_somar", None)
    novo = _mesclar(atual, dados)
    por_destinos = "destinos" in dados
    if not (por_destinos or "ignorar" in dados or "versionar" in dados):
        return novo
    novo = dict(novo)
    registrado = atual.get("somado") if isinstance(atual, dict) and isinstance(atual.get("somado"), dict) else {}
    chaves_fora = ("ignorar", "versionar") if por_destinos else ("destinos", "resumo", "fora", "mensagem")
    for chave in chaves_fora:
        novo.pop(chave, None)
    quer = soma if por_destinos and isinstance(soma, dict) else {}
    somado = {}
    for lista in LISTAS_SOMADAS:
        antes = _como_lista(registrado.get(lista))
        querem = _como_lista(quer.get(lista))
        em = _como_lista(novo.get(lista))
        tirar = [e for e in antes if e not in querem]
        resto = [e for e in em if e not in tirar]
        novos = [e for e in querem if e not in resto]
        resto += novos
        if tirar or novos:
            if resto:
                novo[lista] = resto
            else:
                novo.pop(lista, None)
        pos = [e for e in querem if e in antes or e in novos]
        if pos:
            somado[lista] = pos
    if somado:
        novo["somado"] = somado
    else:
        novo.pop("somado", None)
    return novo


def destinos_validos(gravado):
    """O git.destinos do kit.json como dicionário grupo -> destino, ou None quando não é uma escolha que
    o destinos.py aceite (tipo errado, grupo faltando, destino desconhecido ou a combinação recusada)."""
    if not isinstance(gravado, dict):
        return None
    try:
        D.linhas_exclude(gravado, D.GRUPOS_PADRAO)
    except D.ErroDestinos:
        return None
    return {g: gravado[g] for g in D.GRUPOS_PADRAO}


def destinos_das_flags(gravado, ambiente, trocas):
    """Os destinos que o --ambiente e o --destino pedem: o atalho (ou o git.destinos gravado, quando só veio
    --destino) com os grupos trocados. None quando nenhuma das duas veio. Levanta D.ErroDestinos para a
    combinação recusada e para o --destino sem ambiente por grupo gravado."""
    if ambiente is None and not trocas:
        return None
    if ambiente is not None:
        base = dict(D.ATALHOS[ambiente])
    else:
        base = destinos_validos(gravado)
        if base is None:
            raise D.ErroDestinos("--destino troca um grupo sobre o ambiente por grupo já gravado, e este "
                                 "projeto não tem um: passe também --ambiente junto, spec ou maquina")
    base.update(trocas or {})
    D.linhas_exclude(base, D.GRUPOS_PADRAO)  # a validação: levanta ErroDestinos
    return {g: base[g] for g in D.GRUPOS_PADRAO}


def git_dos_destinos(destinos, grupos=None):
    """O bloco git de uma escolha por grupo: destinos, resumo, fora, mensagem e, em _somar, o que o instalador
    soma ao liberar e ao versionar_apesar (D.liberar). O _somar é do _git_ambiente, que o tira antes de gravar e
    registra em git.somado o que o kit pôs. O resumo é o da frase de D.resumo, sem remoto: no instalar ele ainda
    não existe (o `prumo ambiente remoto` regrava a frase com o host confirmado)."""
    grupos = grupos or D.GRUPOS_PADRAO
    liberar, apesar = D.liberar(destinos, grupos)
    return {"destinos": {g: destinos[g] for g in D.GRUPOS_PADRAO}, "resumo": D.resumo(destinos, grupos, None),
            "fora": D.fora(destinos, grupos), "mensagem": D.mensagem(destinos),
            "_somar": {"liberar": liberar, "versionar_apesar": apesar}}


SEM_GIT_APARTE = ("o ambiente num repositório à parte liga-se ao .git/config do projeto, e %s não é a raiz de um "
                  "repositório git: rode `git init` nele, ou escolha outro ambiente (--ambiente junto, spec ou "
                  "maquina). Nada foi escrito.")


def aparte_pedido(etapas, destinos):
    """True quando a instalação cria o sobreposto: a etapa ignorar (None é todas) e algum grupo à parte."""
    return ("ignorar" in (etapas or ("ignorar",)) and isinstance(destinos, dict)
            and any(destinos.get(g) == D.APARTE for g in D.GRUPOS_PADRAO))


def ligar_ambiente(proj, destinos, do_ambiente=None):
    """Cria ou religa o sobreposto do projeto e faz o primeiro salvar, sem imprimir (o iniciar do prumo
    ambiente). Idempotente: reinstalar religa e não faz commit novo. Devolve (0, git-dir) ou (código, motivo).
    `do_ambiente` é o kit.json salvo quando o da pasta, antes de o instalar escrever, tinha vindo do git do código.
    Depois regrava o git.resumo com o remoto confirmado, para reinstalar com remoto não o voltar a "sem remoto"."""
    saida = io.StringIO()
    try:
        with contextlib.redirect_stdout(saida):
            codigo = ambiente_local.iniciar(proj, destinos, do_ambiente)
        if codigo:
            return codigo, " ".join(saida.getvalue().split())
        sobreposto_mod.gravar_resumo(proj)
    except (sobreposto_mod.ErroSobreposto, D.ErroDestinos) as erro:
        return 1, str(erro)
    return 0, sobreposto_mod.ligado(proj)


def kitjson_novo(antigo, dados):
    """O kit.json que a ação kitjson deixaria, sobre o antigo."""
    novo = dict(antigo)
    for chave, valor in dados.items():
        if chave == "git" and isinstance(valor, dict):
            novo[chave] = _git_ambiente(antigo.get(chave), valor)
        else:
            novo[chave] = _mesclar(antigo.get(chave), valor) if chave in SUBCHAVES else valor
    return novo


def _kitjson(a, proj, so_ver=False):
    caminho = os.path.join(proj, "spec", "_fontes", "kit.json")
    texto = _ler(caminho)
    antigo = json.loads(texto) if texto.strip() else {}  # arquivo que nao le: erro, nao sobrescreve
    novo = kitjson_novo(antigo, a["dados"])
    if novo == antigo:
        return False
    if so_ver:
        return True
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    gravacao.gravar_texto(caminho, json.dumps(novo, indent=1, ensure_ascii=False) + "\n")  # mesmo formato do atualizar.py
    return True


def _apaga(a, proj):
    caminho = os.path.join(proj, a["destino"])
    # lexists, como na copia: link quebrado tambem ocupa o nome; remove derruba o link, nao o alvo
    if not os.path.lexists(caminho):
        return False
    os.remove(caminho)
    return True


def _desconfig(a, proj):
    # --local: o valor que vale aqui e o deste clone; valor alheio nao e tocado
    atual = subprocess.run(["git", "-C", proj, "config", "--local", "--get", a["chave"]],
                           capture_output=True, text=True)
    if not (atual.returncode == 0 and atual.stdout.strip() == a["valor"]):
        return False
    subprocess.run(["git", "-C", proj, "config", "--unset", a["chave"]], check=True, capture_output=True)
    return True


def _linha_fora(a, proj, so_ver=False):
    caminho = os.path.join(proj, a["arquivo"])
    try:
        # newline="": sem traduzir quebra na leitura nem na escrita, o resto sai byte a byte
        with open(caminho, encoding="utf-8", newline="") as f:
            atual = f.read()
    except FileNotFoundError:
        return False
    # keepends: cada pedaco e a linha com a quebra que tinha; tirar o pedaco tira a linha inteira
    pedacos = atual.splitlines(keepends=True)
    # toda copia da linha sai: deixar uma faria a re-execucao escrever de novo
    restam = [p for p in pedacos if p.rstrip("\r\n") != a["texto"]]
    if len(restam) == len(pedacos):
        return False
    if so_ver:
        return True
    gravacao.gravar_texto(caminho, "".join(restam), newline="")
    return True


def _pasta_fora(a, proj):
    caminho = os.path.join(proj, a["destino"])
    # listdir conta link quebrado como conteudo: so pasta de verdade, e vazia, sai
    if not os.path.isdir(caminho):
        return False
    if a.get("bytecode") and os.path.basename(caminho) == "__pycache__" and not os.path.islink(caminho):
        # o bytecode que o Python gravou ao rodar o hook: só .pyc de arquivo; qualquer outra coisa faz a pasta ficar
        for nome in os.listdir(caminho):
            f = os.path.join(caminho, nome)
            if nome.endswith(".pyc") and os.path.isfile(f) and not os.path.islink(f):
                os.remove(f)
    if os.listdir(caminho):
        return False
    os.rmdir(caminho)
    return True


def citados(texto, destinos):
    """Os destinos que um comando, uma regra de permissao ou o texto cru de um settings.json citam.
    O reconhecimento e pela peca citada, nunca pelo texto do comando: vale para o comando do kit
    em qualquer forma (a peca entre aspas sob $CLAUDE_PROJECT_DIR, com ou sem a conferencia na
    frente) e para o allow Bash(python3 .claude/x.py:*)."""
    achados = []
    for t in re.split(r"[\s():;&|<>\[\]\"'`=\\]+", texto):
        t = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR\}?/", "", t)
        t = t[2:] if t.startswith("./") else t
        if t in destinos and t not in achados:
            achados.append(t)
    return achados


def settings_sem_kit(cfg, ausentes):
    """O settings.json sem o que o kit pos e nao pode ficar, numa copia: o hook e o statusLine cujo
    comando cita peca ausente, os allows que a citam, as quatro negacoes Agent(...), as perguntas
    do kit no ask, as chaves da espera que ainda têm o valor do kit, e a regra, o evento e o env que esse corte
    deixou vazios. O resto fica como estava,
    inclusive o vazio que o projeto ja tinha. Pura: quem grava e o _reescreve."""
    novo = copy.deepcopy(cfg)
    hooks = novo.get("hooks")
    if isinstance(hooks, dict):
        for ev in list(hooks):
            regras = hooks[ev]
            if not isinstance(regras, list):
                continue
            mantidas = []
            for r in regras:
                lista = r.get("hooks") if isinstance(r, dict) else None
                if not isinstance(lista, list):
                    mantidas.append(r)
                    continue
                resto = [h for h in lista if not (isinstance(h, dict) and isinstance(h.get("command"), str)
                                                  and citados(h["command"], ausentes))]
                if resto or not lista:
                    r["hooks"] = resto
                    mantidas.append(r)
            if mantidas:
                hooks[ev] = mantidas
            elif regras:
                del hooks[ev]
        if not hooks and cfg.get("hooks"):
            del novo["hooks"]
    status = novo.get("statusLine")
    if isinstance(status, dict) and isinstance(status.get("command"), str) \
            and citados(status["command"], ausentes):
        del novo["statusLine"]
    perm = novo.get("permissions")
    if isinstance(perm, dict):
        for chave, sai in (("allow", lambda r: citados(r, ausentes)), ("deny", lambda r: r in NEGACOES_DO_KIT or r in PROTECOES_DO_KIT),
                           ("ask", lambda r: r in PERGUNTAS_DO_KIT)):
            lista = perm.get(chave)
            if not isinstance(lista, list):
                continue
            resto = [r for r in lista if not (isinstance(r, str) and sai(r))]
            if len(resto) == len(lista):
                continue
            if resto:
                perm[chave] = resto
            else:
                del perm[chave]
        if not perm and cfg.get("permissions"):
            del novo["permissions"]
    env = novo.get("env")
    if isinstance(env, dict):
        for chave, valor in ENV_DO_KIT.items():
            if env.get(chave) == valor:
                del env[chave]
        if not env and cfg.get("env"):
            del novo["env"]
    return novo


def _reescreve(a, proj):
    caminho = os.path.realpath(os.path.join(proj, a["destino"]))  # o link do dotfile continua link
    if not os.path.isfile(caminho):
        return False
    with open(caminho, encoding="utf-8") as f:
        cfg = json.load(f)  # nao e JSON: ValueError, e a acao falha sem tocar no arquivo
    if not isinstance(cfg, dict):
        raise ValueError(f"{a['destino']}: o JSON nao e um objeto")
    novo = settings_sem_kit(cfg, set(a["ausentes"]))
    if novo == cfg:
        return False
    # grava num vizinho e troca: a reescrita nunca deixa o settings.json pela metade
    gravacao.gravar_texto(caminho, json.dumps(novo, indent=2, ensure_ascii=False) + "\n")
    return True


def _rodar_atualizar(kit, argv, resultado):
    """atualizar.main no mesmo processo; devolve o resultado dele, com o código e o que ele imprimiu."""
    # modulo novo a cada chamada: nenhum estado de uma execucao vaza para a seguinte
    spec = importlib.util.spec_from_file_location("atualizar_kit", os.path.join(kit, "atualizar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    saida_antiga, captura = sys.stdout, io.StringIO()
    try:
        sys.stdout = captura  # o diagnostico em texto e do atualizar; o instalar le o resultado
        codigo = modulo.main(argv, resultado=resultado)
    finally:  # se o main levanta, sobe a excecao, mas o processo volta como estava
        sys.stdout = saida_antiga
    return dict(resultado, codigo=codigo, saida=captura.getvalue())


def _atualizar(a, proj):
    # o modelo do opencode é da ação modelos, que vem depois e diz o que fez
    return _rodar_atualizar(a["kit"], ["--aplicar", "--projeto", proj], {"modelos_com_quem_chama": True})


def diagnosticar_kit(kit, proj, kit_json):
    try:
        return _rodar_atualizar(kit, ["--projeto", proj], {"modelos_com_quem_chama": True, "kit_json": kit_json})
    except Exception as e:  # noqa: BLE001  é um programa inteiro: a falha dele sai com o caso, ao aplicar
        return {"motivo": motivo(e)}


def escreveria(a, proj):
    if a["tipo"] == "modelos":
        return bool(modelos.aplicar(proj, a["modelos"], a.get("origens"), gravar=lambda *_: None)["feito"])
    return _APLICA[a["tipo"]](a, proj, True)


def _modelos(a, proj):
    """modelos: quem grava nos agentes e no opencode.json e o instalador, nunca a IA."""
    return modelos.aplicar(proj, a["modelos"], a.get("origens"))


# O que uma acao pode encontrar no disco e no git do projeto; o resto e bug e sobe.
FALHAS = (OSError, subprocess.CalledProcessError, ValueError)


def motivo(e):
    """A falha numa linha, sem traceback: o que o sistema disse e onde."""
    if isinstance(e, subprocess.CalledProcessError):
        err = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        cmd = os.path.basename(e.cmd[0]) if isinstance(e.cmd, (list, tuple)) and e.cmd else str(e.cmd)
        return "%s saiu %d%s" % (cmd, e.returncode, (": " + " ".join(err.split())) if err.strip() else "")
    if isinstance(e, OSError) and e.strerror and e.filename:
        return "%s: %s" % (e.strerror, e.filename)
    return "%s: %s" % (type(e).__name__, " ".join(str(e).split()))


_APLICA = {"pasta": _pasta, "copia": _copia, "linha": _linha, "git-config": _git_config,
           "kitjson": _kitjson, "apaga": _apaga, "desconfig": _desconfig, "linha-fora": _linha_fora,
           "pasta-fora": _pasta_fora, "reescreve": _reescreve}


def executar(acoes, proj):
    resultado = {"feito": [], "pulado": [], "falhou": [], "atualizar": None, "modelos": None, "painel": ""}
    for a in acoes:
        texto = _texto(a)
        try:
            if a["tipo"] == "painel":  # a falha dele é uma frase no fim, e não para o resto
                saiu, resultado["painel"] = com_painel.tirar(proj)
                if saiu:
                    resultado["feito"].append(texto)
            elif a["tipo"] == "atualizar":
                resultado["atualizar"] = _atualizar(a, proj)
            elif a["tipo"] == "modelos":
                parte = _modelos(a, proj)
                if parte["feito"]:
                    resultado["feito"].append(texto)
                elif parte["pulado"]:
                    resultado["pulado"].append(texto)
                resultado["modelos"] = parte
                if parte["falhou"]:  # os outros arquivos já foram acertados; a falha segura a saída
                    resultado["falhou"].append({"acao": a, "texto": texto, "erro": None,
                                                "motivo": "; ".join(parte["falhou"])})
                    break
            elif _APLICA[a["tipo"]](a, proj):
                resultado["feito"].append(texto)
            else:
                resultado["pulado"].append(texto)
        except Exception as e:  # noqa: BLE001
            # O atualizar é um programa inteiro no mesmo processo: qualquer exceção dele é falha da
            # ação. Nas outras, só o que o disco e o git dão; o resto é bug e sobe.
            if not isinstance(e, FALHAS) and a["tipo"] != "atualizar":
                raise
            resultado["falhou"].append({"acao": a, "texto": texto, "erro": e, "motivo": motivo(e)})
            break
        except KeyboardInterrupt:  # Ctrl-C: para aqui, e quem chama sabe quantas foram aplicadas
            resultado["interrompido"] = True
            break
    return resultado


def descrever(acoes):
    return [_texto(a) for a in acoes]
