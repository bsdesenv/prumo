"""Lê um plano do kit e devolve o que ele diz para o Retrato.

As tarefas, as etapas, as faixas e o estado de cada tarefa vêm do `--dados` do verificar-plano.sh, que é o dono
do formato. Do texto saem o que ele não diz: a prova, o verifica, o resultado, as histórias, as decisões, as
perguntas, as seções e os comunicados. O que vem do git (quando começou, quem concluiu, os commits) não é daqui.
"""
import os
import re
import subprocess
from datetime import datetime

from . import contrato, git

PRAZO = 20
ESTADOS_DO_VALIDADOR = {"pendente": "pendente", "em-andamento": "andamento", "concluida": "concluida"}
RE_TAREFA = re.compile(r"^###[ \t]+(T-\d+)")
RE_COM = re.compile(r"^-[ \t]+\*\*(?:(mesmo caso|fechado): )?(C-(\d{6})-(\d{4})-([a-z0-9][a-z0-9.-]*?))"
                    r"(?: → ([a-z0-9][a-z0-9.-]*)| · (\d\d/\d\d/\d{4})):\*\*(?: @([0-9a-f]{7,40}))?[ \t]*(.*)$")


def ler(caminho, arquivo, validador):
    """O plano e os seus comunicados. Não lança: o que não deu para ler vai a `limites`, com o motivo.

    caminho    o arquivo do plano, no disco
    arquivo    o caminho dele a partir da raiz do projeto, com "/"
    validador  o verificar-plano.sh que veio com este pacote
    """
    limites = []
    ident = re.sub(r"\.md$", "", os.path.basename(arquivo))
    texto = _texto(caminho, arquivo, limites)
    if texto is None:
        texto = ""
    fora, bloco, tem_bloco = _fora_e_bloco(texto)
    secoes = separar(texto)
    if texto and not tem_bloco:
        limites.append({"onde": arquivo, "texto": "sem bloco de tarefas: o plano aparece só como texto"})
    cab = _cabecalho(fora, ident, secoes)
    orientacao, resultados = _execucao(secoes)
    dados = _dados(validador, caminho, arquivo, limites) if tem_bloco else None
    dados = dados or {"devs": 1, "nomes": {}, "tarefas": []}
    devs = max(1, dados["devs"])
    tarefas_v = dados["tarefas"]
    for t in tarefas_v:
        if devs == 1:
            t["frente"] = None
        elif t["frente"] is None:
            t["frente"] = 1
    frentes = _frentes(devs, dados["nomes"], tarefas_v, orientacao)
    campos = _campos(bloco)
    etapas = _etapas(tarefas_v)
    tarefas = [_tarefa(t, campos.get(t["id"], {}), resultados) for t in tarefas_v]
    plano = {
        "id": ident, "titulo": cab["titulo"], "data": cab["data"], "arquivo": arquivo,
        "estado": _estado_do_plano(cab["status"], [t["estado"] for t in tarefas]), "estadoTexto": cab["estadoTexto"],
        "resumo": cab["resumo"], "podeSair": cab["podeSair"], "atividade": "", "devs": devs, "frentes": frentes,
        "etapas": etapas, "tarefas": tarefas, "historias": _historias(fora, tarefas),
        "decisoes": _decisoes(secoes), "perguntas": _perguntas(secoes, cab["data"]), "secoes": secoes,
    }
    mensagens = _comunicados(secoes, ident, arquivo, devs, frentes, limites)
    if cab["status"] and not plano["estado"]:
        limites.append({"onde": arquivo, "texto": "o status não é um dos que o kit conhece: o plano fica sem estado"})
    return {"plano": plano, "mensagens": mensagens, "limites": limites}


def _texto(caminho, arquivo, limites):
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        motivo = "o arquivo não é texto, e o plano não sai"
    except OSError:
        motivo = "não deu para abrir o plano"
    limites.append({"onde": arquivo, "texto": motivo})
    return None


def _dados(validador, caminho, arquivo, limites):
    """O `--dados` do verificar-plano.sh. None quando ele não roda, recusa o plano ou responde fora do formato."""
    if not validador or not os.path.isfile(validador):
        limites.append({"onde": arquivo, "texto": "o verificador de planos não veio com este pacote: as tarefas não saem"})
        return None
    try:
        p = subprocess.run(["sh", validador, "--dados", caminho], timeout=PRAZO, env=git.ambiente(),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        dados = _ler_dados(p.stdout.decode("utf-8", "replace")) if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
        dados = None
    if dados is None:
        limites.append({"onde": arquivo, "texto": "o verificador de planos recusou o plano: o texto aparece, "
                                                  "sem as tarefas nem as faixas"})
    return dados


def _ler_dados(saida):
    dados = {"devs": 1, "nomes": {}, "tarefas": []}
    for linha in saida.split("\n"):
        c = linha.split("\t")
        if c[0] == "devs":
            dados["devs"] = int(c[1])
        elif c[0] == "dev" and c[2] != "-":
            dados["nomes"][int(c[1])] = c[2]
        elif c[0] == "tarefa":
            dados["tarefas"].append({
                "id": c[1], "titulo": c[2], "etapa": int(c[3]),
                "frente": int(c[4]) if c[4].isdigit() else None,
                "criterios": _lista(c[5]), "depende": _lista(c[6]), "escreve": _lista(c[7]),
                "estado": ESTADOS_DO_VALIDADOR.get(c[8], ""),
            })
    return dados


def _lista(valor):
    return [x.strip() for x in valor.split(",") if x.strip() not in ("", "-")]


def _frentes(devs, nomes, tarefas, orientacao):
    """Com um dev, uma faixa só, sem número. Com mais, de 1 a N, e a fundação (0) quando há tarefa dela."""
    if devs == 1:
        numeros = [None]
    else:
        numeros = list(range(1, devs + 1))
        if any(t["frente"] == 0 for t in tarefas):
            numeros.insert(0, 0)
    return [{"n": n, "pessoa": nomes.get(1 if n is None else n, ""), "titulo": "",
             "orientacao": orientacao.get(n, "")} for n in numeros]


def _etapas(tarefas):
    por_etapa = {}
    for t in tarefas:
        por_etapa.setdefault(t["etapa"], []).append(t["id"])
    return [por_etapa[k] for k in sorted(por_etapa)]


def _tarefa(t, campos, resultados):
    return {
        "id": t["id"], "titulo": t["titulo"], "frente": t["frente"], "estado": t["estado"],
        "motivoParada": "", "executor": campos.get("executor", ""),
        "depende": t["depende"], "escreve": t["escreve"], "criterios": t["criterios"],
        "prova": campos.get("prova", ""), "verifica": campos.get("verifica", ""),
        "resultado": resultados.get(t["id"], ""), "inicio": "", "inicioFonte": "", "fim": "", "fimFonte": "",
        "quem": "", "commits": [],
    }


def _estado_do_plano(status, estados):
    if status.startswith(("conclu", "implementad")):
        return "concluído"
    if status.startswith(("arquiv", "absorvid", "substitu")):
        return "arquivado"
    comecou = any(e in ("andamento", "concluida") for e in estados)
    if status == "em-implementacao" or (status == "aprovado" and comecou):
        return "em execução"
    return {"rascunho": "rascunho", "pronta": "aprovado", "aprovado": "aprovado", "proposto": "proposto",
            "pendente": "proposto"}.get(status, "")


def _fora_e_bloco(texto):
    """As linhas fora dos blocos ```plano, as do bloco e se o plano tem bloco. Cerca que não é plano fica fora."""
    fora, bloco, cerca, no_plano, tem = [], [], 0, False, False
    for linha in texto.split("\n"):
        if no_plano:
            if re.match(r"^```[ \t\r]*$", linha):
                no_plano = False
            else:
                bloco.append(linha)
            continue
        if cerca:
            m = re.match(r"^(```+)[ \t\r]*$", linha)
            if m and len(m.group(1)) >= cerca:
                cerca = 0
            continue
        if re.match(r"^```plano[ \t\r]*$", linha):
            no_plano = tem = True
            continue
        m = re.match(r"^(```+)", linha)
        if m:
            cerca = len(m.group(1))
            continue
        fora.append(linha)
    return fora, bloco, tem


def separar(texto):
    """Corta nos `## ` fora de cerca. A primeira parte, sem título, é o preâmbulo e fica de fora."""
    secoes, titulo, linhas, cerca = [], "", [], 0
    for linha in texto.split("\n"):
        m = re.match(r"^(`{3,})", linha)
        if m:
            n = len(m.group(1))
            if not cerca:
                cerca = n
            elif n >= cerca and not linha[n:].strip():
                cerca = 0
        if not cerca and linha.startswith("## "):
            secoes.append((titulo, "\n".join(linhas).strip("\n")))
            titulo, linhas = linha[3:].strip(), []
        else:
            linhas.append(linha)
    secoes.append((titulo, "\n".join(linhas).strip("\n")))
    return [{"titulo": t, "md": md} for t, md in secoes if t or md]


def subsecoes(md):
    partes, titulo, linhas = [], "", []
    for linha in md.split("\n"):
        if linha.startswith("### "):
            partes.append((titulo, "\n".join(linhas).strip()))
            titulo, linhas = linha[4:].strip(), []
        else:
            linhas.append(linha)
    partes.append((titulo, "\n".join(linhas).strip()))
    return partes


def _dia(dd, mm, aaaa):
    """A data que a fonte dá, em AAAA-MM-DD; "" quando não existe."""
    try:
        return datetime(aaaa, mm, dd).strftime("%Y-%m-%d")
    except ValueError:
        return ""


def dia_br(texto):
    m = re.search(r"(\d\d)/(\d\d)/(\d{4})", texto)
    return _dia(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else ""


def _hora(ddmmaa, hhmm):
    """A hora que o id do comunicado guarda, no fuso de quem lê, como o contrato a recebe."""
    try:
        d = datetime(2000 + int(ddmmaa[4:]), int(ddmmaa[2:4]), int(ddmmaa[:2]), int(hhmm[:2]), int(hhmm[2:]))
        return contrato.hora(d.astimezone().isoformat())
    except (ValueError, OverflowError, OSError):
        return ""


def _cabecalho(fora, ident, secoes):
    topo = []
    for linha in fora:
        if linha.startswith("## "):
            break
        topo.append(linha)
    titulo = next((x[2:].strip() for x in topo if x.startswith("# ")), ident)
    cab = " ".join(x.lstrip("> ").strip() for x in topo if x.startswith(">"))
    m = _status(cab) or next((_status(x) for x in topo[:8] if re.match(r"(\*\*Data:\*\*.*)?status:", x)), None)
    lema = re.search(r"Lema:\s*(.*?)(?:Linha de base:|$)", cab)
    resumo = lema.group(1).strip() if lema else ""
    if not resumo:
        resumo = next((s["md"].split("\n\n")[0].strip() for s in secoes
                       if re.match(r"(Contexto|O pedido|Objetivo|Resumo|Em uma frase)", s["titulo"])), "")
    if not resumo:
        resumo = next((x.strip() for x in topo if x.strip() and x[0] not in "#>|-`<"), "")
    data = dia_br(cab)
    if not data:
        d = re.match(r"(\d\d)(\d\d)(\d\d)-", ident)
        data = _dia(int(d.group(1)), int(d.group(2)), 2000 + int(d.group(3))) if d else ""
    return {"titulo": titulo, "data": data, "status": m.group(1).lower() if m else "",
            "estadoTexto": (m.group(1) + m.group(2)).strip() if m else "", "resumo": resumo,
            "podeSair": next((x.split(":", 1)[1].strip() for x in fora if x.startswith("pode sair:")), "")}


def _status(texto):
    return re.search(r"status:\s*([\w-]+)([^·]*)", texto)


def _execucao(secoes):
    """O resultado de cada tarefa (a seção Execução) e a orientação de cada faixa (Orientação por frente)."""
    resultados, orientacao = {}, {}
    for s in secoes:
        if s["titulo"].startswith("Execução"):
            for item in itens(s["md"]):
                r = re.match(r"^-[ \t]+(?:(T-\d+)|\*\*(T-\d+)\*\*)[ \t]*[:,·]?[ \t]+(.*)$", item)
                if r:
                    ident = r.group(1) or r.group(2)
                    resultados[ident] = (resultados.get(ident, "") + "\n" + r.group(3)).strip()
        elif s["titulo"].startswith("Orientação por frente"):
            for sub, corpo in subsecoes(s["md"]):
                f = re.match(r"Frente (\d+)", sub)
                if f:
                    orientacao[int(f.group(1))] = corpo
    return orientacao, resultados


def _campos(bloco):
    """Os campos de texto de cada tarefa do bloco: prova, verifica, executor e os outros que o validador não lê."""
    campos, atual = {}, None
    for linha in bloco:
        m = RE_TAREFA.match(linha)
        if m:
            atual = campos.setdefault(m.group(1), {})
            continue
        m = re.match(r"^[ \t]*(?:-[ \t]*)?([a-z_][a-z0-9_]*):(.*)$", linha)
        if m and atual is not None:
            atual.setdefault(m.group(1), m.group(2).strip())
    return campos


def _historias(fora, tarefas):
    """As histórias e os critérios do texto. Um critério está provado quando todas as tarefas que o citam estão
    concluídas, o que o validador diz."""
    citados = {}
    for t in tarefas:
        for ac in t["criterios"]:
            citados.setdefault(ac, []).append(t["estado"] == "concluida")
    historias = []
    for h in _historias_do_texto(fora):
        criterios = []
        for ac in h["criterios"]:
            feitos = citados.get(ac["id"], [])
            criterios.append({"id": ac["id"], "titulo": ac["titulo"],
                              "texto": " ".join(x for x in [ac["dado"], ac["quando"]] + ac["entao"] if x),
                              "provado": bool(feitos) and all(feitos)})
        historias.append({"id": h["id"], "titulo": h["titulo"], "criterios": criterios})
    return historias


def _historias_do_texto(linhas):
    historias, us, ac, chave = [], None, None, None
    for linha in linhas:
        cab = re.match(r"^#+[ \t]+(.*)$", linha)
        if cab:
            ac = chave = None
            m = re.match(r"(US|AC)-(\d+)\s*(?:[—:.-]+\s*)?(.*)$", cab.group(1).strip())
            if not m:
                if linha.startswith("## "):
                    us = None
                continue
            ident = "%s-%s" % (m.group(1), m.group(2))
            if m.group(1) == "US":
                us = {"id": ident, "titulo": m.group(3), "criterios": []}
                historias.append(us)
            else:
                if us is None:
                    us = {"id": "", "titulo": "", "criterios": []}
                    historias.append(us)
                ac = {"id": ident, "titulo": m.group(3), "dado": "", "quando": "", "entao": []}
                us["criterios"].append(ac)
            continue
        if ac is None:
            continue
        m = re.match(r"^[ \t]*[-*][ \t]+(?:\*\*)?(Dado|Quando|Então|E)(?:\*\*)?[ \t,:]+(.*)$", linha)
        if m:
            palavra, texto = m.groups()
            if palavra == "E":
                if chave == "entao":
                    ac["entao"].append(texto)
                elif chave:
                    ac[chave] += "\ne " + texto
                continue
            chave = {"Dado": "dado", "Quando": "quando", "Então": "entao"}[palavra]
            if chave == "entao":
                ac["entao"].append(texto)
            else:
                ac[chave] = texto
        elif chave and re.match(r"^[ \t]+\S", linha):
            if chave == "entao":
                ac["entao"][-1] += " " + linha.strip()
            else:
                ac[chave] += " " + linha.strip()
        else:
            chave = None
    return historias


def _decisoes(secoes):
    decisoes = []
    for s in secoes:
        if not re.match(r"Decis(ões|ão|oes)", s["titulo"]):
            continue
        atual = None
        for linha in s["md"].split("\n"):
            m = (re.match(r"^(?:[-*][ \t]+)?\*\*(D\d+[a-z]?)[.:)]?[ \t]+(.*?)\*\*[ \t]*(.*)$", linha)
                 or re.match(r"^###+[ \t]+(D\d+[a-z]?)[ \t]*[—.:-]*[ \t]*(.*?)()$", linha))
            if m:
                atual = {"id": m.group(1), "titulo": m.group(2).strip().rstrip("."), "texto": m.group(3).strip()}
                decisoes.append(atual)
            elif linha.startswith("#") or re.match(r"^[-*] ", linha):
                atual = None
            elif atual is not None:
                atual["texto"] = (atual["texto"] + "\n" + linha).strip("\n")
    for d in decisoes:
        d["texto"] = d["texto"].strip()
    return decisoes


def _perguntas(secoes, data):
    perguntas = []
    for s in secoes:
        if not s["titulo"].startswith("Perguntas em aberto"):
            continue
        for linha in s["md"].split("\n"):
            if linha.startswith("|"):
                c = [x.strip() for x in linha.strip().strip("|").split("|")]
                if len(c) >= 3 and re.match(r"(QF|Q)-\d+$", c[0]) and c[1]:
                    perguntas.append({"id": c[0], "texto": c[1], "desde": data,
                                      "aberta": c[2].lower().startswith("aberta")})
                continue
            m = re.match(r"^[-*][ \t]+(.*)$", linha)
            if m and not re.match(r"(?i)nenhuma", m.group(1)):
                ident = re.match(r"\*{0,2}((?:QF|Q)-\d+)", m.group(1))
                perguntas.append({"id": ident.group(1) if ident else "", "texto": m.group(1), "desde": data,
                                  "aberta": True})
    return perguntas


def _comunicados(secoes, ident, arquivo, devs, frentes, limites):
    """As linhas de `## Comunicados`: cada recado, com as respostas (mesmo caso, fechado) e o estado."""
    entradas, linhas_fora, secoes_antigas = [], 0, 0
    for s in secoes:
        if s["titulo"] != "Comunicados":
            secoes_antigas += s["titulo"].startswith("Comunicados")
            continue
        for sub, corpo in subsecoes(s["md"]):
            f = re.match(r"Frente (\d+)$", sub)
            for item in itens(corpo):
                m = RE_COM.match(item)
                if not m:
                    linhas_fora += 1
                    continue
                entradas.append((m, int(f.group(1)) if f else None))
    if linhas_fora:
        limites.append({"onde": arquivo, "texto": "%d linha(s) de comunicados fora do formato: só no texto"
                                                  % linhas_fora})
    if secoes_antigas:
        limites.append({"onde": arquivo, "texto": "seção de comunicados em formato antigo: só no texto"})
    mensagens, respostas = [], []
    for m, sub_frente in entradas:
        tipo, id_recado, ddmmaa, hhmm, quem, destino, data, sha, texto = m.groups()
        if tipo:
            respostas.append((id_recado, tipo, None if devs <= 1 else sub_frente, texto, dia_br(data)))
            continue
        autor = None if devs <= 1 else _frente_do_id(quem)
        if autor is None and devs > 1:
            autor = sub_frente
        mensagens.append({
            "id": id_recado, "plano": ident, "de": _quem(frentes, autor, devs),
            "frente": autor, "para": _para(destino, ident, frentes, devs), "texto": texto,
            "quando": _hora(ddmmaa, hhmm), "commit": sha or "", "estado": "sem resposta", "respostas": [],
        })
    por_id = {x["id"]: x for x in mensagens}
    orfas = 0
    for id_recado, tipo, frente, texto, quando in respostas:
        alvo = por_id.get(id_recado)
        if alvo is None:
            orfas += 1
            continue
        alvo["respostas"].append({"de": _quem(frentes, frente, devs), "frente": frente, "texto": texto,
                                  "quando": quando})
        if tipo == "fechado":
            alvo["estado"] = "fechada"
        elif alvo["estado"] == "sem resposta":
            alvo["estado"] = "respondida"
    if orfas:
        limites.append({"onde": arquivo, "texto": "%d resposta(s) a um recado que não está no plano" % orfas})
    return mensagens


def itens(corpo):
    """Cada item `- ` com as linhas que o continuam (as que começam com dois espaços)."""
    blocos = []
    for linha in corpo.split("\n"):
        if linha.startswith("- "):
            blocos.append(linha)
        elif linha.startswith("  ") and blocos and linha.strip():
            blocos[-1] += " " + linha.strip()
    return blocos


def _frente_do_id(quem):
    """O número da frente de quem escreveu: o `.N` no fim do id do recado."""
    m = re.search(r"\.(\d+)[a-z]*$", quem)
    return int(m.group(1)) if m else None


def _faixa(frentes, n):
    return next((f for f in frentes if f["n"] == n), {"n": n, "pessoa": "", "titulo": "", "orientacao": ""})


def _quem(frentes, n, devs):
    """O nome de quem está na faixa `n`; "" quando o texto não diz de que faixa veio."""
    if devs > 1 and n is None:
        return ""
    return contrato.nome_da_faixa(_faixa(frentes, n))


def _para(destino, ident, frentes, devs):
    """`todas`, a faixa do próprio plano ou "" quando o destino é de outro plano."""
    if destino == "todas":
        return "todas"
    m = re.match(r"(.+)\.(\d+)$", destino)
    if m and m.group(1) == ident:
        return _quem(frentes, int(m.group(2)), devs)
    return ""
