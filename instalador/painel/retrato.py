"""Junta o que cada leitor achou num Retrato só.

`ler(lugar, quando=None)` devolve o Retrato inteiro do contrato. Não vai à rede e não lança: o que não deu para
ler vai a `limites`.

Só aqui se veem todos os planos, deste branch e dos outros, e por isso se fecham aqui o recado respondido no
arquivo de outro plano e a tarefa que um recado MONTAGEM parou. A hora de uma tarefa vem da história dos planos,
do commit ou, só na falta dos dois, do registro desta máquina.

Os planos se leem oito por vez. O que o plano.ler devolveu fica em lidos.json, ao lado do que mais o painel guarda,
e vale enquanto a data e o tamanho do arquivo forem os mesmos; num plano de outro branch, enquanto o conteúdo for o
mesmo. Muda o código que lê ou o validador, e o guardado todo se descarta. O plano em que o validador não respondeu
a tempo sai sem tarefas, com o aviso, e não se guarda: a leitura seguinte tenta de novo.
"""
import hashlib
import json
import os
import re
import stat
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from . import ambiente, consumo, contrato, fatos, frases, historia, plano, produto
from .git import Repo
from .lugar import PASTAS_DE_PLANOS

JUNTOS = 8
RE_RECADO = re.compile(r"C-\d{6}-\d{4}-[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
RE_MONTAGEM = re.compile(r"(MONTAGEM\b|erro de montagem)")
RE_DESTINO = re.compile(r"(.+)\.(\d+)$")
# Pedaços das frases do plano.ler: o que aqui se refaz, ou não se guarda
RECUSOU = "recusou o plano"
NAO_ABRIU = "não deu para abrir o plano"
ORFA = "a um recado que não está no plano"
DEMOROU = "o verificador de planos não respondeu a tempo: o texto aparece, sem as tarefas nem as faixas"
SEM_GIT = {"onde": "git", "texto": "Este projeto não usa git: a hora, o autor e o commit das tarefas não aparecem."}


def _limite(onde, texto):
    return {"onde": onde, "texto": texto}


def _ordem(hora):
    """Para comparar as horas do Retrato, também a que só diz o dia."""
    momento = datetime.fromisoformat(hora)
    return momento if momento.tzinfo else momento.astimezone()


def _ultima(horas):
    return max((h for h in horas if h), key=_ordem, default="")


# ---------------- o que já se leu ----------------

def _marca(validador):
    """Diz que versão do painel e do validador leu; "" quando não dá para saber, e aí nada se guarda."""
    resumo = hashlib.sha256()
    try:
        for caminho in (plano.__file__, contrato.__file__, __file__, validador):
            with open(caminho, "rb") as f:
                resumo.update(f.read() + b"\0")
    except OSError:
        return ""
    return resumo.hexdigest()


def _serve(lido):
    """O guardado tem a forma do que o plano.ler devolve."""
    try:
        retrato = contrato.vazio()
        retrato.update(planos=[lido["plano"]], mensagens=lido["mensagens"], limites=lido["limites"])
        return not contrato.conferir(retrato)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return False


class _Lidos:
    def __init__(self, lugar):
        self.marca = _marca(lugar.validador)
        self.arquivo = os.path.join(lugar.guarda, "lidos.json") if lugar.guarda and self.marca else ""
        self.antes, self.agora = {}, {}
        if self.arquivo:
            try:
                with open(self.arquivo, encoding="utf-8") as f:
                    dados = json.load(f)
                if dados["marca"] == self.marca:
                    self.antes = dict(dados["planos"])
            except (OSError, ValueError, TypeError, KeyError, RecursionError):
                pass

    def achar(self, chave, selo):
        item = self.antes.get(chave)
        if isinstance(item, dict) and item.get("selo") == selo and _serve(item.get("lido")):
            self.agora[chave] = item
            return item["lido"]
        return None

    def guardar(self, chave, selo, lido):
        self.agora[chave] = {"selo": selo, "lido": lido}

    def gravar(self):
        """Por um arquivo à parte e uma troca: dois ganchos podem ler ao mesmo tempo."""
        if not self.arquivo or self.agora == self.antes:
            return
        temporario = ""
        try:
            os.makedirs(os.path.dirname(self.arquivo), exist_ok=True)
            descritor, temporario = tempfile.mkstemp(dir=os.path.dirname(self.arquivo), prefix="lidos-")
            with os.fdopen(descritor, "w", encoding="ascii") as f:
                json.dump({"marca": self.marca, "planos": self.agora}, f)
            os.replace(temporario, self.arquivo)
        except OSError:
            if temporario and os.path.exists(temporario):
                os.remove(temporario)


# ---------------- os planos ----------------

def _arquivos(lugar, limites):
    """[(caminho no projeto, caminho no disco, [data, tamanho])] dos planos desta pasta."""
    achados = []
    dentro = os.path.realpath(lugar.principal) + os.sep
    for pasta in PASTAS_DE_PLANOS:
        try:
            nomes = sorted(os.listdir(os.path.join(lugar.principal, pasta)))
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            limites.append(_limite(pasta, "não deu para listar os planos"))
            continue
        for nome in nomes:
            if not nome.endswith(".md") or nome == "README.md":
                continue
            rel, caminho = pasta + "/" + nome, os.path.join(lugar.principal, pasta, nome)
            try:
                dados = os.stat(caminho)
            except OSError:
                limites.append(_limite(rel, NAO_ABRIU))
                continue
            if not os.path.realpath(caminho).startswith(dentro):
                limites.append(_limite(rel, "o arquivo fica fora da pasta do projeto, e não é lido"))
            elif stat.S_ISREG(dados.st_mode):
                achados.append((rel, caminho, [dados.st_mtime_ns, dados.st_size]))
    return achados


def _ler_um(caminho, rel, validador):
    """(o que o plano.ler devolveu, se serve para guardar)."""
    antes = time.monotonic()
    lido = plano.ler(caminho, rel, validador)
    demorou = time.monotonic() - antes >= plano.PRAZO
    for limite in lido["limites"]:
        if demorou and RECUSOU in limite["texto"]:
            limite["texto"] = DEMOROU
    return lido, not demorou and not any(x["texto"] == NAO_ABRIU for x in lido["limites"])


def _de_outros_branches(repo, limites):
    """{(caminho no projeto, conteúdo)} dos planos que os outros branches mudaram: o da integração, o de cima
    deste e os das frentes, daqui e do servidor."""
    if not repo:
        return []
    pedidos = ["refs/heads/frente"]
    if repo.remoto:
        base = "refs/remotes/%s/" % repo.remoto
        pedidos += [base + ramo for ramo in sorted({repo.ramo or "main", "main", "frente"})]
    pontas = (repo.rodar("for-each-ref", "--format=%(objectname)", *pedidos) or "").split()
    pontas.append(repo.rodar("rev-parse", "--verify", "-q", "@{upstream}^{commit}") or "")
    aqui = repo.rodar("rev-parse", "--verify", "-q", "HEAD")
    achados = {}
    for ponta in dict.fromkeys(pontas):
        if not ponta or not aqui or ponta == aqui:
            continue
        saida = repo.rodar("diff", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=AM",
                           aqui + "..." + ponta, "--", *historia.SO_PLANOS)
        if saida is None:
            limites.append(_limite("outros branches", "Não deu para ler os planos de um dos outros branches."))
            continue
        for linha in saida.split("\n"):
            campos, _, rel = linha.partition("\t")
            if rel and not rel.endswith("/README.md"):
                achados[(rel, campos.split()[3])] = None
    return list(achados)


def _ler_planos(lugar, limites):
    """(os planos desta pasta, os dos outros branches), cada um como o plano.ler devolve."""
    lidos = _Lidos(lugar)
    repo = lugar.repo_de("planos")
    def um(pedido):
        rel, caminho, selo, chave = pedido
        guardado = lidos.achar(chave, selo)
        if guardado:
            return guardado
        if caminho:
            lido, serve = _ler_um(caminho, rel, lugar.validador)
        else:  # de outro branch: o validador pede um arquivo
            texto = repo.rodar("cat-file", "blob", selo)
            if texto is None:
                return None
            # a pasta só existe durante esta leitura: o teto do redesenho encerra o processo sem passar pela limpeza
            with tempfile.TemporaryDirectory(prefix="painel-") as copia:
                copiado = os.path.join(copia, os.path.basename(rel))
                with open(copiado, "w", encoding="utf-8") as f:
                    f.write(texto + "\n")
                lido, serve = _ler_um(copiado, rel, lugar.validador)
        if serve:
            lidos.guardar(chave, selo, lido)
        return lido

    daqui = [(rel, caminho, selo, rel) for rel, caminho, selo in _arquivos(lugar, limites)]
    fora = [(rel, "", blob, "%s:%s" % (blob, rel)) for rel, blob in _de_outros_branches(repo, limites)]
    with ThreadPoolExecutor(JUNTOS) as juntos:
        resultados = list(juntos.map(um, daqui + fora))
    lidos.gravar()
    return resultados[:len(daqui)], [x for x in resultados[len(daqui):] if x]


def _juntar(daqui, fora, limites):
    """({id: plano}, o que se leu e vale). Do plano que só outro branch tem, vale a versão dele; do que há aqui,
    as outras versões só somam recados."""
    planos, valem = {}, []
    for lido in daqui:
        p = lido["plano"]
        if p["id"] in planos:
            limites.append(_limite(p["arquivo"], "há outro plano com o mesmo nome, e só o primeiro aparece"))
            continue
        planos[p["id"]] = p
        valem.append(lido)
    for lido in fora:
        planos.setdefault(lido["plano"]["id"], lido["plano"])
        valem.append(lido)
    return planos, valem


# ---------------- a hora, o autor e o commit ----------------

def _da_historia(planos, git):
    for p in planos.values():
        for t in p["tarefas"]:
            sabe = git["tarefas"].get((p["id"], t["id"]))
            if sabe:
                t.update(sabe, estado=sabe["estado"] or t["estado"])


def _com_nome(planos, git, sozinha):
    """O plano de um dev leva o nome de quem o conduz: o único autor dos commits dele, quem o criou ou `sozinha`,
    a pessoa desta máquina quando os planos são só dela. Devolve {plano: quem o criou}."""
    criadores = {m["plano"]: m["pessoa"] for m in git["mudancas"] if not m["tarefa"]}
    for p in planos.values():
        faixa = p["frentes"][0]
        if p["devs"] == 1 and not faixa["pessoa"]:
            autores = {c["pessoa"] for c in git["commits"] if c["plano"] == p["id"]}
            faixa["pessoa"] = autores.pop() if len(autores) == 1 else criadores.get(p["id"], sozinha)
    return criadores


def _plano_do_fato(fato, planos):
    """O plano da tarefa de um fato; None na dúvida."""
    com = [p for p in planos.values() if any(t["id"] == fato["tarefa"] for t in p["tarefas"])]
    if fato["plano"]:
        return next((p for p in com if p["id"] == fato["plano"]), None)
    com = [p for p in com if p["data"][:10] <= fato["quando"][:10]]
    escolha = [p for p in com if p["estado"] in contrato.ABERTOS] or com
    return escolha[0] if len(escolha) == 1 else None


def _do_registro(planos, registro):
    """O começo e o fim que a história e os commits não dizem. Devolve {plano: [horas do registro]}."""
    por_tarefa, horas = {}, {}
    for fato in registro:
        p = _plano_do_fato(fato, planos)
        if p and fato["quando"]:
            por_tarefa.setdefault((p["id"], fato["tarefa"]), []).append(fato)
            horas.setdefault(p["id"], []).append(fato["quando"])
    for p in planos.values():
        for t in p["tarefas"]:
            comeco = fim = ""
            for fato in por_tarefa.get((p["id"], t["id"]), []):
                if fato["estado"] == "pendente":
                    comeco = fim = ""
                    continue
                if not comeco and (fato["tipo"] == "comeca" or fato["estado"] == "andamento"):
                    comeco = fato["quando"]
                if fato["estado"] == "concluida":
                    fim = fato["quando"]
            if t["estado"] == "concluida" and not t["fim"] and fim:
                t.update(fim=fim, fimFonte="maquina")
            # o começo vale também na tarefa que o arquivo ainda diz pendente: ninguém precisa marcar "em andamento"
            if not t["inicio"] and comeco:
                if not t["fim"] or _ordem(comeco) <= _ordem(t["fim"]):
                    t.update(inicio=comeco, inicioFonte="maquina")
    return horas


# ---------------- os recados ----------------

def _linhas(lido):
    """(tipo, id, faixa em que está escrita, destino, texto, dia) de cada linha de recado do arquivo."""
    for secao in lido["plano"]["secoes"]:
        if secao["titulo"] != "Comunicados":
            continue
        for sub, corpo in plano.subsecoes(secao["md"]):
            faixa = re.match(r"Frente (\d+)$", sub)
            for item in plano.itens(corpo):
                m = plano.RE_COM.match(item)
                if m:
                    tipo, ident, _, _, _, destino, dia, _, texto = m.groups()
                    yield tipo or "recado", ident, int(faixa.group(1)) if faixa else None, destino, texto, dia


def _nome(p, n):
    """Quem é a faixa `n` do plano; "" quando o texto não diz de que faixa veio."""
    if p["devs"] == 1:
        return contrato.nome_da_faixa(p["frentes"][0])
    faixa = next((f for f in p["frentes"] if f["n"] == n), None)
    return contrato.nome_da_faixa(faixa) if faixa else ""


def _para(destino, planos):
    if destino == "todas":
        return "todas"
    m = RE_DESTINO.match(destino or "")
    alvo = m and historia.nomeado(list(planos.values()), m.group(1))
    return _nome(alvo, int(m.group(2))) if alvo else ""


def _recados(valem, planos, autores, limites):
    """As mensagens de todos os planos, cada uma com as respostas, venham de que arquivo e branch vierem."""
    mensagens, linhas = {}, {}
    for lido in valem:
        origem = lido["plano"]["id"]
        for m in lido["mensagens"]:
            mensagens.setdefault((origem, m["id"]), dict(m, respostas=[], estado="sem resposta"))
        for tipo, ident, faixa, destino, texto, dia in _linhas(lido):
            linhas.setdefault((origem, tipo, ident, texto), (faixa, destino, dia, lido["plano"]["arquivo"]))
    por_id, quantas = {}, {}
    for m in mensagens.values():
        por_id.setdefault(m["id"], []).append(m)
        m["de"] = autores.get(("recado", m["id"])) or _nome(planos[m["plano"]], m["frente"])
    for _, tipo, ident, _ in linhas:
        quantas[(tipo, ident)] = quantas.get((tipo, ident), 0) + 1
    fechadas, orfas = set(), {}
    for (origem, tipo, ident, texto), (faixa, destino, dia, arquivo) in linhas.items():
        if tipo == "recado":
            if (origem, ident) in mensagens:
                mensagens[(origem, ident)]["para"] = _para(destino, planos)
            continue
        alvos = [m for m in por_id.get(ident, []) if m["plano"] == origem] or por_id.get(ident, [])
        if not alvos:
            orfas[arquivo] = orfas.get(arquivo, 0) + 1
        frente = faixa if planos[origem]["devs"] > 1 else None
        quem = (quantas[(tipo, ident)] == 1 and autores.get((tipo, ident))) or _nome(planos[origem], frente)
        for m in alvos:
            m["respostas"].append({"de": quem, "frente": frente, "texto": texto, "quando": plano.dia_br(dia or "")})
            if tipo == "fechado":
                fechadas.add((m["plano"], m["id"]))
    for outra in mensagens.values():
        for citado in set(RE_RECADO.findall(outra["texto"])) - {outra["id"]}:
            for m in por_id.get(citado, []):
                m["respostas"].append({c: outra[c] for c in ("de", "frente", "texto", "quando")})
    for chave, m in mensagens.items():
        m["respostas"].sort(key=lambda r: r["quando"][:10])
        m["estado"] = "fechada" if chave in fechadas else "respondida" if m["respostas"] else "sem resposta"
    limites.extend(_limite(a, frases.plural(n, "resposta", "respostas") + " a um recado que não está em plano nenhum")
                   for a, n in orfas.items())
    return sorted(mensagens.values(), key=lambda m: (m["quando"], m["id"]), reverse=True)


def _parar(planos, mensagens):
    """O recado MONTAGEM em aberto para a tarefa afetada: a primeira do plano que ele cita e não está pronta. As
    outras que ele cita são o motivo. Devolve {(plano, tarefa): recado}."""
    paradas = {}
    for m in reversed(mensagens):
        if m["estado"] != "fechada" and RE_MONTAGEM.match(m["texto"]):
            abertas = {t["id"]: t for t in planos[m["plano"]]["tarefas"] if t["estado"] != "concluida"}
            afetada = next((abertas[i] for i in fatos.TAREFA.findall(m["texto"]) if i in abertas), None)
            if afetada:
                afetada.update(estado="parada", motivoParada=m["texto"])
                paradas.setdefault((m["plano"], afetada["id"]), m)
    return paradas


def _fechar_planos(planos, git, horas):
    """O que depende do estado final das tarefas: o do plano, os critérios provados e a última atividade."""
    for p in planos.values():
        if p["estado"] == "aprovado" and any(t["estado"] not in ("pendente", "") for t in p["tarefas"]):
            p["estado"] = "em execução"
        for h in p["historias"]:
            for criterio in h["criterios"]:
                citam = [t for t in p["tarefas"] if criterio["id"] in t["criterios"]]
                criterio["provado"] = bool(citam) and all(t["estado"] == "concluida" for t in citam)
        p["atividade"] = _ultima([c["quando"] for c in git["commits"] if c["plano"] == p["id"]]
                                 + [m["quando"] for m in git["mudancas"] if m["plano"] == p["id"]]
                                 + horas.get(p["id"], []))


# ---------------- quem espera, quem está longe e o que aconteceu ----------------

def _longe(planos, git, mensagens, eu, assumidas, agora):
    """As faixas abertas de outra pessoa: o que ela faz agora não se vê daqui, só o que ela enviou.

    Desta máquina são o nome do git e o que o plano dá a uma frente registrada aqui com ele. A faixa com tarefa
    andando aqui também não está longe."""
    nomes = [eu] + [f["pessoa"] for p in planos for f in p["frentes"]
                    if (p["id"], f["n"], f["pessoa"].casefold()) in assumidas]
    meus = {n.casefold() for n in nomes if n}
    aqui = {(a["plano"], a["frente"]) for a in agora}
    faixas = []
    for p in planos:
        if p["estado"] not in contrato.ABERTOS or not meus:
            continue
        for faixa in p["frentes"]:
            nome = faixa["pessoa"]
            falta = any(t["frente"] == faixa["n"] and t["estado"] != "concluida" for t in p["tarefas"])
            if not nome or nome.casefold() in meus or (p["id"], faixa["n"]) in aqui or not falta:
                continue
            sinais = [x["quando"] for x in git["commits"] + git["mudancas"]
                      if x["plano"] == p["id"] and x["pessoa"] == nome]
            sinais += [m["quando"] for m in mensagens if m["plano"] == p["id"] and m["de"] == nome]
            faixas.append({"plano": p["id"], "frente": faixa["n"], "quem": contrato.nome_da_faixa(faixa),
                           "ultimo": _ultima(sinais)})
    return faixas


def _nao_conferido(p):
    """A primeira coluna de cada linha das tabelas "NÃO CONFERIDO" do plano."""
    achados, tabela = [], None
    for secao in p["secoes"]:
        for linha in ["## " + secao["titulo"]] + secao["md"].split("\n"):
            if linha.startswith("#"):
                tabela = [] if re.match(r"#+[ \t]+N[ÃA]O CONFERIDO", linha) else None
            elif tabela is not None and linha.startswith("|"):
                primeira = linha.strip().strip("|").split("|")[0].strip()
                if re.match(r":?-+:?$", primeira):
                    tabela.append(None)
                elif tabela and primeira not in ("", "-"):
                    achados.append(primeira)
    return achados


def _espera(planos, mensagens, paradas, perguntas, criadores, eu):
    itens = []

    def somar(tipo, titulo, texto, por, desde, dizer, p=None, tarefa="", mensagem="", de="", arquivo=""):
        itens.append({"tipo": tipo, "titulo": titulo, "texto": texto, "de": de, "por": por, "desde": desde,
                      "dizer": dizer, "plano": p["id"] if p else "", "tarefa": tarefa, "mensagem": mensagem,
                      "arquivo": p["arquivo"] if p else arquivo})

    abertos = {p["id"]: p for p in planos if p["estado"] in contrato.ABERTOS}
    for p in abertos.values():
        dono = (p["devs"] == 1 and p["frentes"][0]["pessoa"]) or criadores.get(p["id"]) or eu
        if p["estado"] == "proposto":
            somar("aprovar", p["titulo"], "Plano proposto: nada começa sem o sim.", dono, p["data"],
                  "aprovo o plano %s" % p["id"], p)
        for q in p["perguntas"]:
            if q["aberta"]:
                somar("responder", q["texto"], p["titulo"], dono, q["desde"],
                      "a resposta da %s do plano %s é: " % (q["id"] or "pergunta", p["id"]), p)
        for t in p["tarefas"]:
            m = paradas.get((p["id"], t["id"]))
            if t["estado"] == "parada":
                destino = m["para"] if m and m["para"] not in ("", "todas") else ""
                somar("parada", t["titulo"], t["motivoParada"], destino or _nome(p, t["frente"]),
                      m["quando"] if m else t["inicio"],
                      "o que falta para a %s do plano %s andar?" % (t["id"], p["id"]), p, t["id"],
                      m["id"] if m else "")
        pendentes = _nao_conferido(p)
        if pendentes and p["tarefas"] and all(t["estado"] == "concluida" for t in p["tarefas"]):
            somar("conferir", p["titulo"], "; ".join(pendentes), dono, p["atividade"],
                  "o que falta conferir no plano %s?" % p["id"], p)
    paradoras = {m["id"] for m in paradas.values()}
    autor_de = {m["id"]: m["de"] for m in mensagens}
    for m in mensagens:
        p = abertos.get(m["plano"])
        # a que já parou uma tarefa tem a linha dela, e a resposta a quem perguntou não pede outra
        resposta = any(m["para"] and autor_de.get(c) == m["para"]
                       for c in set(RE_RECADO.findall(m["texto"])) - {m["id"]})
        if not p or m["estado"] != "sem resposta" or m["id"] in paradoras or resposta:
            continue
        por = m["para"]
        if por == "todas":
            outros = [contrato.nome_da_faixa(f) for f in p["frentes"] if f["n"] not in (None, 0, m["frente"])]
            por = frases.lista(outros)
        somar("responder", m["texto"], p["titulo"], por, m["quando"], "responda o comunicado %s" % m["id"], p,
              mensagem=m["id"], de=m["de"] if m["de"] != por else "")
    for q in perguntas:
        if q["aberta"]:
            somar("responder", q["texto"], "", eu, q["desde"], "a resposta da %s é: " % q["id"],
                  arquivo="spec/estado.md")
    return sorted(itens, key=lambda e: _ordem(e["desde"]).timestamp() if e["desde"] else 0, reverse=True)


def _acontecimentos(planos, git, mensagens, eu):
    eventos = []
    por_id = {p["id"]: p for p in planos}

    def somar(quando, tipo, pessoa, texto, ref, plano_id="", tarefa="", frente=None, fonte="historia"):
        p = por_id.get(plano_id)
        if quando:
            eventos.append({
                "quando": quando, "tipo": tipo, "pessoa": pessoa, "texto": texto, "ref": ref, "fonte": fonte,
                "frente": frente if p and p["devs"] > 1 else None, "plano": p["id"] if p else "",
                "tarefa": tarefa if p and any(t["id"] == tarefa for t in p["tarefas"]) else ""})

    for c in git["commits"]:
        somar(c["quando"], "commit", c["pessoa"], c["assunto"], c["sha"], c["plano"], c["tarefa"], c["frente"],
              "commit")
    comecou = {(m["plano"], m["tarefa"]): m["pessoa"] for m in reversed(git["mudancas"]) if m["estado"] == "andamento"}
    for m in git["mudancas"]:
        if not m["tarefa"] and m["plano"] in por_id:
            somar(m["quando"], "plano", m["pessoa"], por_id[m["plano"]]["titulo"], m["plano"], m["plano"])
    for p in planos:
        for t in p["tarefas"]:
            autor = comecou.get((p["id"], t["id"]), "") if t["inicioFonte"] == "historia" else eu
            somar(t["inicio"], "comeco", autor, t["titulo"], t["id"], p["id"], t["id"], t["frente"], t["inicioFonte"])
            somar(t["fim"], "tarefa", t["quem"], t["titulo"], t["id"], p["id"], t["id"], t["frente"], t["fimFonte"])
    for m in mensagens:
        somar(m["quando"], "mensagem", m["de"], m["texto"], m["id"], m["plano"], frente=m["frente"],
              fonte="historia" if ("recado", m["id"]) in git["autores"] else "")
    return sorted(eventos, key=lambda e: _ordem(e["quando"]), reverse=True)


# ---------------- o Retrato ----------------

def _mudados(repo, limites):
    """Os arquivos mudados e os novos desta pasta."""
    if not repo:
        return []
    saida = repo.rodar("status", "--porcelain", "-z", "-uall", "--no-renames")
    if saida is None:
        limites.append(_limite("git", "Não deu para ver os arquivos mudados: o que está andando pode faltar."))
        return []
    return [item[3:] for item in saida.split("\0") if len(item) > 3]


def ler(lugar, quando=None):
    retrato = contrato.vazio()
    retrato["lidoEm"] = contrato.hora(quando or time.time())
    limites = []
    daqui, fora = _ler_planos(lugar, limites)
    # antes de juntar: o registro guarda o que esta máquina viu nos arquivos dela
    fatos.notar_mudancas(lugar, [x["plano"] for x in daqui])
    planos, valem = _juntar(daqui, fora, limites)
    for lido in valem:
        limites += [x for x in lido["limites"] if ORFA not in x["texto"]]
    git = historia.ler(lugar, list(planos.values()))
    eu = Repo(lugar.raiz).rodar("config", "--get", "user.name") or ""
    _da_historia(planos, git)
    criadores = _com_nome(planos, git, eu if lugar.onde["planos"] == "maquina" else "")
    registro = fatos.ler(lugar)
    horas = _do_registro(planos, registro)
    mensagens = _recados(valem, planos, git["autores"], limites)
    paradas = _parar(planos, mensagens)
    _fechar_planos(planos, git, horas)
    lista = sorted(planos.values(), key=lambda p: (p["data"], p["id"]), reverse=True)

    do_produto, faltas_do_produto = produto.ler(lugar)
    do_ambiente, faltas_do_ambiente = ambiente.ler(lugar)
    do_ambiente["consumo"], faltas_do_consumo = consumo.guardado(lugar)
    repo = lugar.repo_de("planos")
    agora = fatos.agora(lista, registro, _mudados(lugar.projeto, limites), retrato["lidoEm"])
    retrato["pessoa"] = eu
    retrato["projeto"] = {
        "nome": lugar.nome, "kit": lugar.kit, "lugar": dict(lugar.onde),
        "branch": (lugar.projeto and lugar.projeto.rodar("symbolic-ref", "--short", "-q", "HEAD")) or "",
        # o nome do remoto quando o endereço não se mostra (uma pasta, um file://): vazio é não haver servidor
        "servidor": (repo.servidor or repo.remoto) if repo else "", "buscadoEm": git["buscado"],
        "outraPasta": lugar.principal != lugar.raiz}
    retrato.update(
        planos=lista, mensagens=mensagens, produto=do_produto, ambiente=do_ambiente, agora=agora,
        longe=_longe(lista, git, mensagens, eu, fatos.assumidas(lugar), agora),
        espera=_espera(lista, mensagens, paradas, do_produto["estado"]["perguntas"], criadores, eu),
        acontecimentos=_acontecimentos(lista, git, mensagens, eu))
    # por último: o fatos.ler também soma limites ao Lugar
    # o Lugar já diz quando o git falta ou não abre o repositório: aí não se diz que o projeto não o usa
    sem_git = [] if lugar.projeto or any(x["onde"] == "git" for x in lugar.limites) else [SEM_GIT]
    todos = (lugar.limites + sem_git + limites + git["limites"] + faltas_do_produto + faltas_do_ambiente
             + faltas_do_consumo)
    retrato["limites"] = [_limite(*x) for x in dict.fromkeys((x["onde"], x["texto"]) for x in todos)]
    return retrato
