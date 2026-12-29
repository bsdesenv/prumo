"""Lê um projeto com o prumo e devolve o objeto do contrato. Só leitura (o `buscar_remoto` faz `git fetch`).

O formato do plano tem um dono, o verificar-plano.sh: quais tarefas existem, etapa, frente, depende, escreve,
refs e nome de cada dev vêm do `--dados` dele. Aqui só se lê o que ele não entrega (estado, prova, verifica,
executor, histórias, decisões, texto). O que não se reconhece fica em `secoes` e é contado em `avisos`.
"""

import datetime as dt
import glob
import json
import os
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

LIMITE_ARQUIVO = 4 * 1024 * 1024
ESTADOS_TAREFA = {"pendente": "pendente", "em-andamento": "andamento", "concluida": "concluida"}
PESO = {"": 0, "pendente": 1, "andamento": 2, "parada": 2, "concluida": 3}
DEGRAU = {"mecanico": "leve", "levantamento": "leve", "navegador": "leve", "pleno": "medio", "etapa": "medio",
          "condutor": "medio", "juiz-medio": "medio", "juiz-forte": "forte"}
RE_COM = re.compile(r"^-[ \t]+\*\*(?:(mesmo caso|fechado): )?(C-(\d{6})-(\d{4})-([a-z0-9][a-z0-9.-]*?))"
                    r"(?: → ([a-z0-9][a-z0-9.-]*)| · (\d\d/\d\d/\d{4})):\*\*(?: @([0-9a-f]{7,40}))?[ \t]*(.*)$")
RE_TAREFA = re.compile(r"^###[ \t]+(T-\d+)")
RE_ESTADO = re.compile(r"\[([a-z-]+)\][ \t\r]*$")


def agora():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def data_iso(dia, mes, ano, hora=0, minuto=0):
    try:
        return dt.datetime(ano, mes, dia, hora, minuto).astimezone().isoformat(timespec="seconds")
    except (ValueError, OverflowError):
        return ""


def carimbo(caminho):
    try:
        s = os.stat(caminho)
        return (caminho, s.st_mtime_ns, s.st_size)
    except OSError:
        return (caminho, 0, -1)


def slug(nome):
    return re.sub(r"[^\w]+", "-", nome.lower()).strip("-")


def secoes_de(texto):
    """Corta nos `## ` fora de cerca; a primeira seção, sem título, é o preâmbulo."""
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


def fora_da_cerca(texto):
    """Devolve (linhas fora de qualquer cerca, linhas dos blocos ```plano), como o awk do validador separa."""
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


def campos_das_tarefas(bloco):
    tarefas, atual = {}, None
    for linha in bloco:
        m = RE_TAREFA.match(linha)
        if m:
            resto = linha[m.end():].strip()
            estado = RE_ESTADO.search(resto)
            titulo = RE_ESTADO.sub("", resto).strip().lstrip("—").strip()
            atual = tarefas.setdefault(m.group(1), {"titulo": titulo, "status": estado.group(1) if estado else ""})
            continue
        m = re.match(r"^[ \t]*(?:-[ \t]*)?([a-z_][a-z0-9_]*):(.*)$", linha)
        if m and atual is not None:
            atual.setdefault(m.group(1), m.group(2).strip())
    return tarefas


def lista(valor):
    return [x.strip() for x in (valor or "").split(",") if x.strip() not in ("", "-")]


def historias_de(linhas):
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
                ac = {"id": ident, "titulo": m.group(3), "dado": "", "quando": "", "entao": [], "estado": "aberto"}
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


def decisoes_de(secoes):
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


def perguntas_de(secoes, desde):
    perguntas = []
    for s in secoes:
        if not s["titulo"].startswith("Perguntas em aberto"):
            continue
        for linha in s["md"].split("\n"):
            if linha.startswith("|"):
                c = [x.strip() for x in linha.strip().strip("|").split("|")]
                if len(c) >= 3 and re.match(r"(QF|Q)-\d+$", c[0]) and c[1]:
                    perguntas.append({"id": c[0], "texto": c[1], "para": "", "desde": desde,
                                      "aberta": c[2].lower().startswith("aberta")})
                continue
            m = re.match(r"^[-*][ \t]+(.*)$", linha)
            if m and not re.match(r"(?i)nenhuma", m.group(1)):
                ident = re.match(r"\*{0,2}((?:QF|Q)-\d+)", m.group(1))
                perguntas.append({"id": ident.group(1) if ident else "", "texto": m.group(1), "para": "",
                                  "desde": desde, "aberta": True})
    return perguntas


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


def comunicados_de(secoes, plano):
    """As linhas de `## Comunicados`; a frente de quem escreveu a linha é a da subseção ou a do id."""
    linhas_com, fora = [], 0
    for s in secoes:
        if s["titulo"] != "Comunicados":
            fora += s["titulo"].startswith("Comunicados")
            continue
        for sub, corpo in subsecoes(s["md"]):
            f = re.match(r"Frente (\d+)$", sub)
            for linha in corpo.split("\n"):
                if not linha.startswith("- "):
                    continue
                m = RE_COM.match(linha)
                if not m:
                    fora += 1
                    continue
                tipo, ident, ddmmaa, hhmm, quem, destino, data, sha, texto = m.groups()
                num = re.search(r"\.(\d+)[a-z]*$", quem)
                quando = data_iso(int(ddmmaa[:2]), int(ddmmaa[2:4]), 2000 + int(ddmmaa[4:]), int(hhmm[:2]), int(hhmm[2:]))
                if data:
                    quando = data_iso(int(data[:2]), int(data[3:5]), int(data[6:]))
                linhas_com.append({"tipo": tipo or "entrada", "id": ident, "destino": destino or "", "quando": quando,
                                   "commit": sha or "", "texto": texto, "plano": plano,
                                   "frente": int(f.group(1)) if f else (int(num.group(1)) if num else 1)})
    return linhas_com, fora


def ler_plano(texto, ident):
    """Tudo o que sai do Markdown de um plano, sem git e sem o validador."""
    fora, bloco, tem_bloco = fora_da_cerca(texto)
    secoes = secoes_de(texto)
    topo = []
    for linha in fora:
        if linha.startswith("## "):
            break
        topo.append(linha)
    titulo = next((x[2:].strip() for x in topo if x.startswith("# ")), ident)
    cabecalho = " ".join(x.lstrip("> ").strip() for x in topo if x.startswith(">"))
    achar = lambda t: re.search(r"status:\s*([\w-]+)([^·]*)", t)
    # os planos antigos escrevem o status fora do `>`, nas primeiras linhas
    m = achar(cabecalho) or next((achar(x) for x in topo[:8] if re.match(r"(\*\*Data:\*\*.*)?status:", x)), None)
    palavra = m.group(1).lower() if m else ""
    estado_texto = (m.group(1) + m.group(2)).strip() if m else ""
    d = re.search(r"(\d\d)/(\d\d)/(\d{4})", cabecalho)
    if d:
        data = data_iso(int(d.group(1)), int(d.group(2)), int(d.group(3)))
    else:
        d = re.match(r"(\d\d)(\d\d)(\d\d)-", ident)
        data = data_iso(int(d.group(1)), int(d.group(2)), 2000 + int(d.group(3))) if d else ""
    lema = re.search(r"Lema:\s*(.*?)(?:Linha de base:|$)", cabecalho)
    resumo = lema.group(1).strip() if lema else ""
    if not resumo:
        for s in secoes:
            if s["titulo"] and re.match(r"(Contexto|O pedido|Objetivo|Resumo|Em uma frase)", s["titulo"]):
                resumo = s["md"].split("\n\n")[0].strip()
                break
    if not resumo:
        resumo = next((x.strip() for x in topo if x.strip() and x[0] not in "#>|-`<"), "")
    pode = next((x.split(":", 1)[1].strip() for x in fora if x.startswith("pode sair:")), "")
    resultados, orientacao, nao_conferido = {}, {}, []
    for s in secoes:
        if s["titulo"].startswith("Execução"):
            for linha in s["md"].split("\n"):
                r = re.match(r"^-[ \t]+(T-\d+)[:,]?[ \t]+(.*)$", linha)
                if r:
                    resultados[r.group(1)] = (resultados.get(r.group(1), "") + "\n" + r.group(2)).strip()
        elif s["titulo"].startswith("Orientação por frente"):
            for sub, corpo in subsecoes(s["md"]):
                f = re.match(r"Frente (\d+)", sub)
                if f:
                    orientacao[int(f.group(1))] = corpo
    nc = None
    for linha in fora:
        if linha.startswith("#"):
            nc = [] if re.match(r"^#+[ \t]+N[ÃA]O CONFERIDO", linha) else None
        elif nc is not None and linha.startswith("|"):
            c = [x.strip() for x in linha.strip().strip("|").split("|")]
            if re.match(r"^:?-+:?$", c[0]):
                nc.append(None)
            elif nc and c[0] not in ("", "-"):
                nao_conferido.append(c[0])
    comunicados, fora_com = comunicados_de(secoes, ident)
    avisos = []
    if not tem_bloco:
        avisos.append("sem bloco de tarefas: o plano aparece só como texto")
    if fora_com:
        avisos.append("%d linha(s) ou seção de comunicados em formato antigo: só no texto" % fora_com)
    criterios = historias_de(fora)
    decisoes = decisoes_de(secoes)
    if not decisoes and any(s["titulo"].startswith("Decis") for s in secoes):
        avisos.append("decisões fora do formato D<n>: só no texto")
    return {"id": ident, "titulo": titulo, "data": data, "status": palavra, "estadoTexto": estado_texto,
            "resumo": resumo, "podeSair": pode, "temBloco": tem_bloco, "campos": campos_das_tarefas(bloco),
            "historias": criterios, "decisoes": decisoes, "perguntas": perguntas_de(secoes, data),
            "secoes": secoes, "comunicados": comunicados, "resultados": resultados, "orientacao": orientacao,
            "naoConferido": nao_conferido, "avisos": avisos}


def estado_do_plano(status, estados):
    if status.startswith(("conclu", "implementad")):
        return "concluído"
    if status in ("arquivado", "absorvido", "substituído", "substituido"):
        return "arquivado"
    comecou = any(e in ("andamento", "concluida") for e in estados)
    if status == "em-implementacao" or (status == "aprovado" and comecou):
        return "em execução"
    if status == "aprovado":
        return "aprovado"
    if status in ("proposto", "pendente", "pronta", "rascunho"):
        return "proposto"
    return ""


class Leitor:
    def __init__(self, raiz):
        self.raiz = os.path.realpath(raiz)
        g = (self.git("rev-parse", "--git-dir", "--git-common-dir") or "").split("\n")
        self.gits = [os.path.join(self.raiz, x) for x in g[:2] if x]
        self.scripts = [os.path.join(self.raiz, "spec/_fontes/verificar-plano.sh"),
                        os.path.join(self.raiz, "pecas/scripts/verificar-plano.sh")]
        self.planos_cache, self.saude_cache, self.git_cache, self.conf_cache = {}, {}, {}, None
        self.geracao = 0
        self.trava = threading.RLock()

    # ---------------- git ----------------

    def git(self, *args, gd=None, timeout=20, entrada=None):
        env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
        env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
        env.setdefault("GIT_SSH_COMMAND", "ssh -oBatchMode=yes -oConnectTimeout=5")
        base = ["git", "-C", self.raiz, "-c", "core.quotepath=off", "-c", "gc.auto=0", "-c", "maintenance.auto=false"]
        if gd:
            base += ["--git-dir=" + gd, "--work-tree=" + self.raiz]
        try:
            p = subprocess.run(base + list(args), env=env, timeout=timeout, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return p.stdout.decode("utf-8", "replace").rstrip("\n") if p.returncode == 0 else None

    def config(self):
        """Branch, endereço do servidor e o git do ambiente à parte; relidos quando um config ou HEAD muda."""
        chave = tuple(carimbo(os.path.join(d, n)) for d in self.gits for n in ("config", "HEAD"))
        if not self.conf_cache or self.conf_cache[0] != chave:
            amb = self.git("config", "--get", "prumo.ambiente") or ""
            if amb:
                amb = os.path.join(self.raiz, amb)
                amb = amb if os.path.isdir(amb) else ""
            url = self.git("config", "--get", "remote.origin.url") or ""
            url = re.sub(r"(?<=://)[^/@]*@", "", url)  # sem usuário nem senha
            self.conf_cache = (chave, {"branch": self.git("rev-parse", "--abbrev-ref", "HEAD") or "",
                                       "servidor": url, "ambiente": amb})
        return self.conf_cache[1]

    def repos(self):
        amb = self.config()["ambiente"]
        return [None] + ([amb] if amb else [])

    def buscar_remoto(self):
        """Uma pergunta por repositório (`ls-remote`); busca só quando algum sha é novo. True se buscou."""
        buscou = False
        for gd in self.repos():
            la = self.git("ls-remote", "--heads", "origin", gd=gd, timeout=15)
            if la is None:
                continue
            aqui = self.git("for-each-ref", "--format=%(objectname)\t%(refname)", "refs/remotes/origin", gd=gd) or ""
            tenho = {r.split("\t")[1].replace("refs/remotes/origin/", "", 1): r.split("\t")[0]
                     for r in aqui.split("\n") if r}
            novo = any(tenho.get(n.replace("refs/heads/", "", 1)) != s
                       for s, n in (x.split("\t") for x in la.split("\n") if x))
            if novo and self.git("fetch", "--quiet", "--no-tags", "origin",
                                 "+refs/heads/*:refs/remotes/origin/*", gd=gd, timeout=60) is not None:
                buscou = True
        return buscou

    def estado_git(self):
        marcas = []
        for d in self.gits + ([self.config()["ambiente"]] if self.config()["ambiente"] else []):
            marcas += [carimbo(os.path.join(d, n)) for n in ("HEAD", "packed-refs", "logs/HEAD", "config")]
            for pasta, _, nomes in os.walk(os.path.join(d, "refs")):
                marcas += [carimbo(os.path.join(pasta, n)) for n in nomes]
        return tuple(sorted(set(marcas)))

    def historico(self):
        """Commits, estados e autores pela história, e os planos que o servidor tem à frente. Cache pelas refs."""
        chave = self.estado_git()
        if self.git_cache.get("chave") == chave:
            return self.git_cache["dados"]
        commits, estados, autores, criados, remotos, nomes = {}, {}, {}, {}, [], set()
        integ = "desenv"
        conv = self.texto(os.path.join(self.raiz, "spec/convencoes.md")) or ""
        # como o `integracao_de` do kit; o marcador `<...>` do modelo e o `-` não são branch
        m = re.search(r"(?m)^integracao:[ \t]*([\w./-]+)[ \t\r]*$", conv)
        if m and m.group(1) != "-":
            integ = m.group(1)
        for gd in self.repos():
            fmt = ("%x1e%H%x1f%cI%x1f%an%x1f%s%x1f%(trailers:key=Plano,valueonly,separator=%x2C)"
                   "%x1f%(trailers:key=Frente,valueonly,separator=%x2C)")
            saida = self.git("log", "--format=" + fmt, "HEAD", "--remotes", "--", gd=gd) or ""
            for bloco in saida.split("\x1e"):
                c = bloco.strip("\n").split("\x1f")
                if len(c) == 6:
                    commits[c[0]] = dict(zip(("sha", "quando", "pessoa", "assunto", "plano", "frente"), c))
                    nomes.add(c[2])
            saida = self.git("log", "-p", "-U0", "--no-renames", "--no-color", "--reverse", "--format=%x1e%cI%x1f%an",
                             "HEAD", "--remotes", "--", "docs/plans", "spec/features", gd=gd) or ""
            quando = autor = plano = ""
            for linha in saida.split("\n"):
                if linha.startswith("\x1e"):
                    quando, _, autor = linha[1:].partition("\x1f")
                elif linha.startswith("diff --git "):
                    plano = os.path.basename(linha.split(" b/")[-1])[:-3]
                elif linha.startswith("new file mode"):
                    criados.setdefault(plano, (quando, autor))
                elif linha.startswith("+### T-"):
                    t, e = RE_TAREFA.match(linha[1:]), RE_ESTADO.search(linha)
                    if t and e:
                        estados.setdefault((plano, t.group(1), e.group(1)), (quando, autor))
                elif linha.startswith("+- **"):
                    r = RE_COM.match(linha[1:])
                    if r:
                        autores.setdefault((r.group(1) or "entrada", r.group(2)), autor)
            refs = ["origin/" + integ, "origin/main", "@{upstream}"]
            refs += (self.git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/frente", gd=gd) or "").split()
            vistos = set()
            for ref in refs:
                sha = self.git("rev-parse", "--verify", "-q", ref + "^{commit}", gd=gd)
                if not sha or sha in vistos:
                    continue
                vistos.add(sha)
                mudados = self.git("diff", "--name-only", "--diff-filter=AM", "HEAD..." + sha, "--",
                                   "docs/plans", "spec/features", gd=gd) or ""
                for rel in mudados.split("\n"):
                    if re.match(r"(docs/plans|spec/features)/[^/]+\.md$", rel) and not rel.endswith("README.md"):
                        texto = self.git("show", "%s:%s" % (sha, rel), gd=gd)
                        if texto is not None:
                            remotos.append((rel, texto))
        self.git_cache = {"chave": chave, "dados": {
            "commits": sorted(commits.values(), key=lambda c: c["quando"], reverse=True), "estados": estados,
            "autores": autores, "criados": criados, "remotos": remotos, "nomes": nomes, "spec": {}}}
        return self.git_cache["dados"]

    # ---------------- arquivos ----------------

    def texto(self, caminho):
        real = os.path.realpath(caminho)
        if not real.startswith(self.raiz + os.sep):
            return None
        try:
            if os.path.getsize(real) > LIMITE_ARQUIVO:
                return None
            with open(real, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return None

    def arquivos_de_plano(self):
        return sorted(p for d in ("docs/plans", "spec/features")
                      for p in glob.glob(os.path.join(glob.escape(self.raiz), d, "*.md"))
                      if os.path.basename(p) != "README.md")

    def assinatura(self):
        """Só `stat`: muda quando algo que a página mostra pode ter mudado."""
        r = glob.escape(self.raiz)
        vigiados = self.arquivos_de_plano()
        for padrao in ("spec/*.md", "spec/_fontes/kit.json", "spec/_fontes/verificar-plano.sh", "spec/trava.txt",
                       "package.json", ".claude/settings.json", ".claude/agents/*.md", ".githooks/*", "docs/plans"):
            vigiados += sorted(glob.glob(os.path.join(r, padrao)))
        return tuple(carimbo(p) for p in vigiados) + self.estado_git() + (self.geracao,)

    def dados_do_validador(self, caminho):
        """`verificar-plano.sh --dados`: o dono das tarefas e das etapas. None se ele não roda ou há ciclo."""
        script = next((s for s in self.scripts if os.path.isfile(s)), None)
        if not script:
            return None
        try:
            p = subprocess.run(["sh", script, "--dados", caminho], timeout=20, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if p.returncode:
            return None
        d = {"devs": 1, "nomes": {}, "tarefas": []}
        for linha in p.stdout.decode("utf-8", "replace").split("\n"):
            c = linha.split("\t")
            if c[0] == "devs":
                d["devs"] = int(c[1])
            elif c[0] == "dev" and c[2] != "-":
                d["nomes"][int(c[1])] = c[2]
            elif c[0] == "tarefa" and len(c) >= 8:
                d["tarefas"].append({"id": c[1], "titulo": c[2], "etapa": int(c[3]),
                                     "frente": int(c[4]) if c[4].isdigit() else 1, "refs": lista(c[5]),
                                     "depende": lista(c[6]), "escreve": lista(c[7])})
        return d

    def plano_do_arquivo(self, caminho):
        chave = carimbo(caminho)
        guardado = self.planos_cache.get(caminho)
        if guardado and guardado[0] == chave:
            return guardado[1], guardado[2]
        texto = self.texto(caminho)
        if texto is None:
            return None, None
        p = ler_plano(texto, os.path.basename(caminho)[:-3])
        v = self.dados_do_validador(caminho) if p["temBloco"] else None
        self.planos_cache[caminho] = (chave, p, v)
        return p, v

    def plano_remoto(self, rel, texto):
        chave = ("remoto", rel, hash(texto))
        if chave not in self.planos_cache:
            p = ler_plano(texto, os.path.basename(rel)[:-3])
            v = None
            if p["temBloco"]:
                with tempfile.TemporaryDirectory() as tmp:
                    copia = os.path.join(tmp, os.path.basename(rel))
                    with open(copia, "w", encoding="utf-8") as f:
                        f.write(texto)
                    v = self.dados_do_validador(copia)
            self.planos_cache[chave] = (chave, p, v)
        return self.planos_cache[chave][1], self.planos_cache[chave][2]

    # ---------------- o objeto ----------------

    def ler(self):
        with self.trava:
            return self._ler()

    def _ler(self):
        h = self.historico()
        brutos = {}
        caminhos = self.arquivos_de_plano()
        with ThreadPoolExecutor(8) as ex:  # do zero, o custo é um validador por plano
            lidos = list(ex.map(self.plano_do_arquivo, caminhos))
        for caminho, (p, v) in zip(caminhos, lidos):
            if p:
                brutos[p["id"]] = [p, v, {}, list(p["comunicados"]), caminho]
        for rel, texto in h["remotos"]:
            p, v = self.plano_remoto(rel, texto)
            if p["id"] not in brutos:
                brutos[p["id"]] = [p, v, {}, list(p["comunicados"]), ""]
                continue
            alvo = brutos[p["id"]]
            for ident, campos in p["campos"].items():
                alvo[2][ident] = max(campos["status"], alvo[2].get(ident, ""),
                                     key=lambda s: PESO[ESTADOS_TAREFA.get(s, "")])
            tenho = {(c["tipo"], c["id"]) for c in alvo[3]}
            alvo[3] += [c for c in p["comunicados"] if (c["tipo"], c["id"]) not in tenho]
        nomes_dev = {i: (b[1] or {}).get("nomes", {}) for i, b in brutos.items()}
        mensagens = self.mensagens(brutos, nomes_dev, h)
        commits_de = self.ligar_commits(brutos, h["commits"])
        planos = [self.montar(b, h, mensagens, commits_de) for b in brutos.values()]
        planos.sort(key=lambda p: (p["data"], p["id"]), reverse=True)
        spec = self.spec(h, brutos)
        pessoas = sorted(h["nomes"] | {n for d in nomes_dev.values() for n in d.values()})
        conf = self.config()
        return {"versao": 1, "lidoEm": agora(),
                "projeto": {"nome": os.path.basename(self.raiz), "branch": conf["branch"], "kit": self.versao_do_kit(),
                            "servidor": conf["servidor"],
                            "ambiente": "repositório à parte" if conf["ambiente"] else "junto do código"},
                "pessoas": [{"id": slug(n), "nome": n} for n in pessoas],
                "planos": planos, "mensagens": mensagens,
                "acontecimentos": self.acontecimentos(planos, mensagens, h, commits_de),
                "spec": spec, "ambiente": self.ambiente(planos),
                "precisaDeVoce": self.precisa(planos, mensagens, brutos, spec)}

    def mensagens(self, brutos, nomes_dev, h):
        todas = [c for b in brutos.values() for c in b[3]]
        pessoa = lambda c: h["autores"].get((c["tipo"], c["id"])) or nomes_dev.get(c["plano"], {}).get(c["frente"], "")
        entradas = []
        for c in todas:
            if c["tipo"] != "entrada":
                continue
            respostas = [r for r in todas if (r["tipo"] == "mesmo caso" and r["id"] == c["id"])
                         or (r["tipo"] == "entrada" and r["id"] != c["id"] and c["id"] in r["texto"])]
            fechos = [r for r in todas if r["tipo"] == "fechado" and r["id"] == c["id"]]
            entradas.append({"id": c["id"], "plano": c["plano"], "de": pessoa(c), "frente": c["frente"],
                             "para": c["destino"], "texto": c["texto"], "quando": c["quando"], "commit": c["commit"],
                             "estado": "fechada" if fechos else ("respondida" if respostas else "sem resposta"),
                             "respostas": [{"de": pessoa(r), "frente": r["frente"], "texto": r["texto"],
                                            "quando": r["quando"]} for r in respostas + fechos]})
        return sorted(entradas, key=lambda m: m["quando"], reverse=True)

    def ligar_commits(self, brutos, commits):
        donos = {}
        for i, b in brutos.items():
            for t in b[0]["campos"]:
                donos.setdefault(t, []).append(i)
        curtos = {}
        for i in brutos:
            m = re.match(r"\d{6}(-\d+)?", i)
            if m:
                curtos.setdefault(m.group(0), []).append(i)
        ligados = {}
        for c in commits:
            tarefas = re.findall(r"T-\d+", c["assunto"])
            plano = c["plano"].split(",")[0].strip()
            plano = os.path.basename(plano)[:-3] if plano.endswith(".md") else os.path.basename(plano)
            if plano not in brutos:
                plano = ""
                for curto in re.findall(r"\d{6}(?:-\d+)?", c["assunto"]):
                    if len(curtos.get(curto, [])) == 1:
                        plano = curtos[curto][0]
                if not plano and tarefas and len(donos.get(tarefas[0], [])) == 1:
                    plano = donos[tarefas[0]][0]
            if plano:
                ligados.setdefault(plano, []).append((c, tarefas))
        return ligados

    def montar(self, bruto, h, mensagens, commits_de):
        p, v, do_servidor, _, caminho = bruto
        ident = p["id"]
        commits = commits_de.get(ident, [])
        paradas = {}
        for m in mensagens:
            if m["plano"] == ident and m["estado"] != "fechada" and re.match(r"(MONTAGEM\b|erro de montagem)", m["texto"]):
                for t in re.findall(r"T-\d+", m["texto"]):
                    paradas.setdefault(t, m["texto"])
        tarefas, etapas = [], {}
        for t in (v or {}).get("tarefas", []):
            campos = p["campos"].get(t["id"], {})
            status = max(campos.get("status", ""), do_servidor.get(t["id"], ""),
                         key=lambda s: PESO[ESTADOS_TAREFA.get(s, "")])
            estado = ESTADOS_TAREFA.get(status, "")
            motivo = ""
            if estado != "concluida" and t["id"] in paradas:
                estado, motivo = "parada", paradas[t["id"]]
            quando = lambda s: h["estados"].get((ident, t["id"], s), ("",))[0]
            tarefas.append({"id": t["id"], "titulo": t["titulo"], "frente": t["frente"], "estado": estado,
                            "motivoParada": motivo, "executor": campos.get("executor", ""), "depende": t["depende"],
                            "escreve": t["escreve"], "criterios": t["refs"], "prova": campos.get("prova", ""),
                            "verifica": campos.get("verifica", ""), "resultado": p["resultados"].get(t["id"], ""),
                            "inicio": quando("em-andamento"),
                            "fim": quando("concluida") if estado == "concluida" else "",
                            "commits": [c["sha"] for c, ts in commits if t["id"] in ts]})
            etapas.setdefault(t["etapa"], []).append(t["id"])
        avisos = list(p["avisos"])
        if p["temBloco"] and v is None:
            avisos.append("o verificar-plano.sh não entregou os dados (ciclo, erro ou sem o script): só no texto")
        estado = estado_do_plano(p["status"], [t["estado"] for t in tarefas])
        if not estado:
            avisos.append("status fora do vocabulário: " + (p["estadoTexto"][:60] or "(sem status)"))
        historias = json.loads(json.dumps(p["historias"]))
        for hist in historias:
            for ac in hist["criterios"]:
                provas = [t for t in tarefas if ac["id"] in t["criterios"] or (hist["id"] and hist["id"] in t["criterios"])]
                if provas and all(t["estado"] == "concluida" for t in provas):
                    ac["estado"] = "provado"
        nomes = (v or {}).get("nomes", {})
        numeros = sorted({t["frente"] for t in tarefas}) or [1]
        if (v or {}).get("devs", 1) < 2:
            numeros = [1]
        autores = {c["pessoa"] for c, _ in commits}
        frentes = [{"n": n, "pessoa": nomes.get(n) or (next(iter(autores)) if len(numeros) == 1 and len(autores) == 1 else ""),
                    "titulo": "Fundação" if n == 0 else "Frente %d" % n, "orientacao": p["orientacao"].get(n, "")}
                   for n in numeros]
        atividade = [c["quando"] for c, _ in commits] + [h["criados"].get(ident, ("",))[0]]
        return {"id": ident, "titulo": p["titulo"], "data": p["data"], "estado": estado,
                "estadoTexto": p["estadoTexto"], "resumo": p["resumo"], "podeSair": p["podeSair"],
                "atividade": max(atividade), "arquivo": os.path.relpath(caminho, self.raiz) if caminho else "",
                "avisos": avisos, "frentes": frentes, "etapas": [etapas[n] for n in sorted(etapas)],
                "tarefas": tarefas, "historias": historias, "decisoes": p["decisoes"], "perguntas": p["perguntas"],
                "secoes": p["secoes"]}

    def acontecimentos(self, planos, mensagens, h, commits_de):
        eventos = []

        def novo(quando, tipo, pessoa, texto, ref, plano="", tarefa="", frente=None):
            if quando:
                eventos.append({"quando": quando, "tipo": tipo, "pessoa": pessoa, "frente": frente, "plano": plano,
                                "tarefa": tarefa, "texto": texto, "ref": ref})

        do_commit = {c["sha"]: (i, ts) for i, pares in commits_de.items() for c, ts in pares}
        for c in h["commits"]:
            plano, ts = do_commit.get(c["sha"], ("", []))
            frente = re.search(r"(\d+)$", c["frente"])
            novo(c["quando"], "commit", c["pessoa"], c["assunto"], c["sha"], plano, ts[0] if ts else "",
                 int(frente.group(1)) if frente and "." in c["frente"] else None)
        for p in planos:
            if p["id"] in h["criados"]:
                novo(h["criados"][p["id"]][0], "plano", h["criados"][p["id"]][1], "Plano criado: " + p["titulo"],
                     p["id"], p["id"])
            for t in p["tarefas"]:
                if t["fim"]:
                    autor = h["estados"][(p["id"], t["id"], "concluida")][1]
                    novo(t["fim"], "tarefa", autor, "%s concluída: %s" % (t["id"], t["titulo"]), t["id"], p["id"],
                         t["id"], t["frente"])
        for m in mensagens:
            novo(m["quando"], "mensagem", m["de"], m["texto"], m["id"], m["plano"], "", m["frente"])
        return sorted(eventos, key=lambda e: e["quando"], reverse=True)

    def spec(self, h, brutos):
        documentos, regras, perguntas, funcionalidades, glossario = [], [], [], [], []
        for caminho in sorted(glob.glob(os.path.join(glob.escape(self.raiz), "spec", "*.md"))):
            md = self.texto(caminho)
            if md is None:
                continue
            nome = os.path.basename(caminho)[:-3]
            rel = "spec/%s.md" % nome
            if rel not in h["spec"]:
                h["spec"][rel] = (self.git("log", "-1", "--format=%cI%x1f%an%x1f%(trailers:key=Plano,valueonly)",
                                           "--", rel, gd=self.repos()[-1]) or "").split("\x1f") + ["", "", ""]
            ultimo = h["spec"][rel]
            titulo = re.search(r"(?m)^# (.+)$", md)
            documentos.append({"id": nome, "titulo": titulo.group(1) if titulo else nome, "arquivo": rel, "md": md,
                               "mudouEm": ultimo[0], "mudouPor": ultimo[1], "mudouNoPlano": ultimo[2].strip()})
            if nome == "regras":
                for m in re.finditer(r"(?ms)^## (R-\d+)\s*[—:-]?\s*(.*?)\n(.*?)(?=^## |\Z)", md):
                    corpo = re.sub(r"\n---\s*$", "", m.group(3).strip())
                    porque = re.search(r"\*\*Por quê:?\*\*:?\s*(.*?)(?=\n\n|\Z)", corpo, re.S)
                    regras.append({"id": m.group(1), "titulo": m.group(2), "md": corpo,
                                   "porque": porque.group(1) if porque else ""})
            elif nome == "estado":
                for m in re.finditer(r"(?ms)^### (Q-\d+)\s*[—:-]?\s*(.*?)\n(.*?)(?=^##|\Z)", md):
                    if re.search(r"\*\*Status:\*\*\s*aberta\s*\.?\s*$", m.group(3), re.M):
                        perguntas.append({"id": m.group(1), "texto": m.group(2), "para": "", "desde": ""})
            elif nome == "glossario":
                linhas = [[x.strip() for x in l.strip().strip("|").split("|")]
                          for l in md.split("\n") if l.startswith("|")]
                for c in linhas:
                    if len(c) >= 2 and c[0] and c[0] != "Termo" and not re.match(r"^:?-+:?$", c[0]):
                        glossario.append({"termo": c[0], "significado": c[1]})
        for p, _v, _e, _c, caminho in brutos.values():
            if os.path.dirname(caminho).endswith(os.path.join("spec", "features")):
                funcionalidades.append({"id": p["id"], "titulo": p["titulo"], "resumo": p["resumo"],
                                        "estado": estado_do_plano(p["status"], []) or p["estadoTexto"]})
        return {"documentos": documentos, "regras": regras, "perguntas": perguntas,
                "funcionalidades": sorted(funcionalidades, key=lambda f: f["id"]), "glossario": glossario}

    def versao_do_kit(self):
        for rel, chave in (("spec/_fontes/kit.json", "versao"), ("package.json", "version")):
            try:
                dados = json.loads(self.texto(os.path.join(self.raiz, rel)) or "")
                if rel != "package.json" or "prumo" in dados.get("name", ""):
                    return str(dados.get(chave, ""))
            except (ValueError, AttributeError):
                pass
        return ""

    def saude_do_plano(self, caminho):
        """O validador em modo texto custa mais que o resto junto: roda em segundo plano e avisa pela `geracao`."""
        script = next((s for s in self.scripts if os.path.isfile(s)), None)
        if not script:
            return "atencao", "sem o verificar-plano.sh neste projeto"
        chave = (carimbo(caminho), carimbo(script))
        guardado = self.saude_cache.get(caminho)
        if guardado and guardado[0] == chave:
            return guardado[1]

        def rodar():
            try:
                p = subprocess.run(["sh", script, caminho], timeout=60, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                saida = p.stdout.decode("utf-8", "replace").split("\n")
                falhas = [x for x in saida if x.startswith("FALHA")]
                avisos = [x for x in saida if x.startswith("AVISO")]
                if p.returncode:
                    res = "erro", (falhas or saida)[0]
                else:
                    res = ("atencao", avisos[0]) if avisos else ("ok", saida[0])
            except (OSError, subprocess.TimeoutExpired):
                res = "atencao", "o validador não respondeu"
            self.saude_cache[caminho] = (chave, res)
            self.geracao += 1

        # enquanto reconfere, vale o resultado anterior: a página só muda se ele mudar
        anterior = guardado[1] if guardado else ("atencao", "conferindo")
        self.saude_cache[caminho] = (chave, anterior)
        threading.Thread(target=rodar, daemon=True).start()
        return anterior

    def ambiente(self, planos):
        ativos = [p for p in planos if p["estado"] in ("em execução", "aprovado", "proposto")]
        atual = sorted(ativos, key=lambda p: p["estado"] != "em execução")[:1]
        agentes = []
        for caminho in sorted(glob.glob(os.path.join(glob.escape(self.raiz), ".claude", "agents", "*.md"))):
            md = self.texto(caminho) or ""
            campo = lambda n: (re.search(r"(?m)^%s:[ \t]*(.*)$" % n, md) or [None, ""])[1].strip().strip('"')
            nome = campo("name") or os.path.basename(caminho)[:-3]
            tipo = os.path.basename(caminho)[:-3]
            agentes.append({"nome": tipo, "para": campo("description") or nome, "degrau": DEGRAU.get(tipo, ""),
                            "tarefas": sum(1 for p in atual for t in p["tarefas"]
                                           if t["executor"] == tipo and t["estado"] == "concluida")})
        saude = []
        kit = self.versao_do_kit()
        saude.append({"nome": "Versão do kit", "estado": "ok" if kit else "atencao", "texto": kit or "não gravada"})
        for p in ativos:
            if p["arquivo"] and p["tarefas"]:
                estado, texto = self.saude_do_plano(os.path.join(self.raiz, p["arquivo"]))
                saude.append({"nome": "Validador do plano " + p["id"], "estado": estado, "texto": texto})
        return {"agentes": agentes, "travas": self.travas(), "consumo": {"dias": [], "unidade": "US$"},
                "saude": saude}

    def travas(self):
        try:
            conf = json.loads(self.texto(os.path.join(self.raiz, ".claude/settings.json")) or "{}")
            comandos = [h.get("command", "") for g in conf.get("hooks", {}).get("PreToolUse", []) for h in g["hooks"]]
        except (ValueError, KeyError, TypeError, AttributeError):
            comandos = []
        achadas = {}
        for comando in comandos:
            for rel in re.findall(r"\$CLAUDE_PROJECT_DIR/([\w./-]+?/((?:trava-|safety-net)[\w-]*)\.(?:py|sh))", comando):
                achadas[rel[1]] = rel[0]
        travas = []
        for nome, rel in sorted(achadas.items()):
            fonte = self.texto(os.path.join(self.raiz, rel))
            travas.append({"nome": nome, "barra": primeira_frase(fonte or ""), "ligada": fonte is not None})
        caminho = self.git("config", "--get", "core.hooksPath") or ""
        for arq in sorted(glob.glob(os.path.join(glob.escape(self.raiz), ".githooks", "*"))):
            travas.append({"nome": "git " + os.path.basename(arq), "barra": primeira_frase(self.texto(arq) or ""),
                           "ligada": os.path.realpath(os.path.join(self.raiz, caminho)) == os.path.realpath(os.path.dirname(arq))})
        return travas

    def precisa(self, planos, mensagens, brutos, spec):
        itens = []

        def novo(tipo, titulo, texto, desde, dizer, link):
            itens.append({"tipo": tipo, "titulo": titulo, "texto": texto, "desde": desde, "dizer": dizer, "link": link})

        abertos = {p["id"]: p for p in planos if p["estado"] in ("proposto", "aprovado", "em execução")}
        for p in abertos.values():
            link = "#plano/" + quote(p["id"])
            if p["estado"] == "proposto":
                novo("aprovar", p["titulo"], "Plano proposto, esperando o seu sim.", p["data"],
                     "aprovo o plano %s" % p["id"], link)
            for q in p["perguntas"]:
                if q["aberta"]:
                    novo("responder", q["id"] or p["titulo"], q["texto"], q["desde"],
                         "a resposta da %s do plano %s é: " % (q["id"] or "pergunta", p["id"]), link)
            for t in p["tarefas"]:
                if t["estado"] == "parada":
                    novo("parada", "%s: %s" % (t["id"], t["titulo"]), t["motivoParada"], t["inicio"],
                         "o que falta para a %s do plano %s andar?" % (t["id"], p["id"]), link + "/grafo/" + t["id"])
            pendentes = brutos[p["id"]][0]["naoConferido"]
            if pendentes and p["tarefas"] and all(t["estado"] == "concluida" for t in p["tarefas"]):
                novo("conferir", p["titulo"], "; ".join(pendentes), p["atividade"],
                     "o que falta conferir no plano %s?" % p["id"], link)
        for m in mensagens:
            if m["estado"] == "sem resposta" and m["plano"] in abertos:
                novo("responder", "Mensagem da frente %d" % m["frente"], m["texto"], m["quando"],
                     "responda o comunicado %s" % m["id"], "#mensagens")
        for q in spec["perguntas"]:
            novo("responder", q["id"], q["texto"], q["desde"], "a resposta da %s é: " % q["id"], "#perguntas")
        return itens


def primeira_frase(fonte):
    """A primeira frase da docstring ou do primeiro comentário: é a descrição que o próprio arquivo traz."""
    m = re.match(r'(?:#![^\n]*\n)?"""(.*?)(?:\n\n|""")', fonte, re.S)
    if m:
        bloco = m.group(1)
    else:
        linhas = []
        for linha in fonte.split("\n")[:15]:
            if linha.startswith("#!"):
                continue
            if linha.startswith("#"):
                linhas.append(linha.lstrip("# "))
            elif linhas:
                break
        bloco = " ".join(linhas)
    frase = re.split(r"(?<=\.)\s", " ".join(bloco.split()), 1)[0]
    return re.sub(r"^[\w.-]+\.sh - ", "", frase)[:240]
