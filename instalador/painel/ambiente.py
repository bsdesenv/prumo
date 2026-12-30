"""O ambiente de IA deste projeto, lido pelo nome, nunca pelo valor.

Da configuração só saem nomes, contagens, o programa ou o servidor de um MCP e as frases do catalogo.json.
Argumento, caminho e consulta de endereço, variável, cabeçalho, permissão do projeto e texto de comando ficam no
arquivo. O que tem forma de chave, um pedaço longo sem separador, não sai nem como nome, programa, servidor ou
modelo. O settings.local.json só é contado, e a pasta pessoal do assistente não é lida.
"""
import json
import os
import re
import shlex
from urllib.parse import urlsplit

from . import contrato, frases

CATALOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalogo.json")
TAMANHO = 1 << 20  # o que passa disto não é configuração
PEDACO = 20  # nome é feito de pedaços curtos; com este tamanho ou mais, parece chave

NOME = re.compile(r"\w[\w .:@+-]*")
PROGRAMA = re.compile(r"\w[\w.@+-]*")
MODELO = re.compile(r"[A-Za-z0-9][\w.:/@\[\]-]*")
PACOTE = re.compile(r"(@[a-z0-9~-][\w.~-]*/)?[a-z0-9~-][\w.~-]*(@[\w.^~-]+)?")
SERVIDOR = re.compile(r"[a-z0-9.-]+|[0-9a-f:]+")
SCRIPT = re.compile(r"(?:[\w.${}-]*/)*(\w[\w.-]*\.(?:sh|py|js|mjs|cjs|ts|rb|pl|php|ps1))")

# Os nomes que o git chama: de uma pasta de ganchos de outra ferramenta, só estes se mostram.
DO_GIT = frozenset("applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit prepare-commit-msg "
                   "commit-msg post-commit pre-rebase post-checkout post-merge pre-push post-rewrite".split())
DEGRAUS = {"forte": "forte", "medio": "médio", "leve": "leve"}
INSTALAR = "rode " + frases.INSTALAR
GANCHOS_DO_PRUMO = "spec/_fontes/hooks"


def _dic(valor):
    return valor if isinstance(valor, dict) else {}


def _lista(valor):
    return valor if isinstance(valor, list) else []


def _nome(valor, forma=NOME):
    """O texto que se pode mostrar como nome, ou "" quando não tem a forma dele ou parece chave."""
    if not isinstance(valor, str) or len(valor) > 100 or not forma.fullmatch(valor):
        return ""
    return valor if all(len(p) < PEDACO for p in re.split(r"[\W_]+", valor)) else ""


def _programa(comando):
    """O último pedaço do primeiro item do comando, sem as variáveis postas antes dele."""
    if isinstance(comando, list):
        comando = comando[0] if comando else ""
    if not isinstance(comando, str):
        return ""
    try:
        pedacos = shlex.split(comando)
    except ValueError:
        return ""
    while pedacos and re.match(r"[A-Za-z_]\w*=", pedacos[0]):
        pedacos.pop(0)
    if not pedacos or pedacos[0].startswith("-") or "=" in pedacos[0] or "://" in pedacos[0]:
        return ""
    return _nome(re.split(r"[/\\]", pedacos[0])[-1], PROGRAMA)


def _servidor(endereco):
    """Só o servidor do endereço. Um @ depois dele diz que a senha partiu o endereço: aí não sai nada."""
    if not isinstance(endereco, str) or len(endereco.split()) != 1:
        return ""
    inteiro = "://" in endereco
    try:
        partes = urlsplit(endereco if inteiro else "//" + endereco)
        partes.port  # porta que não é número lança: o que veio antes dela não é o servidor
        servidor = partes.hostname or ""
    except ValueError:
        return ""
    if "@" in partes.path + partes.query + partes.fragment:
        return ""
    if not inteiro and "." not in servidor and servidor != "localhost":
        return ""
    return _nome(servidor, SERVIDOR)


def _cabecalho(texto):
    """Os campos do cabeçalho entre as linhas "---", cada um numa linha só."""
    linhas = texto.split("\n")
    if linhas[0].strip() != "---":
        return {}
    campos, chave = {}, ""
    for linha in linhas[1:]:
        if linha.rstrip() == "---":
            break
        achado = re.match(r"([A-Za-z_][\w-]*):(.*)", linha)
        if achado:
            chave = achado.group(1)
            campos[chave] = achado.group(2).strip()
        elif chave and linha[:1] in (" ", "\t"):
            campos[chave] += " " + linha.strip()
    for chave, valor in campos.items():
        valor = re.sub(r"^[|>][-+]?(\s+|$)", "", valor).strip()
        if len(valor) > 1 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1].replace('\\"', '"') if valor[0] == '"' else valor[1:-1].replace("''", "'")
        campos[chave] = " ".join(valor.split())
    return campos


def _chamados(gancho):
    """Os arquivos de programa que o gancho chama: [(como está escrito, o nome)]."""
    achados = []
    for texto in [gancho.get("command")] + _lista(gancho.get("args")):
        if not isinstance(texto, str):
            continue
        try:
            pedacos = shlex.split(texto)
        except ValueError:
            return []
        for pedaco in pedacos:
            achado = SCRIPT.fullmatch(pedaco.rstrip(";&|)"))
            if achado and _nome(achado.group(1)):
                achados.append((achado.group(0), achado.group(1)))
    return achados


def _do_prumo(gancho, peca):
    """O comando é o que o prumo grava para a peça, sem nada somado."""
    alvo = r'"?\$\{?CLAUDE_PROJECT_DIR\}?"?/\.claude/hooks/%s"?' % re.escape(peca)
    antes = r'(?:\[ -f %s \] \|\| (?:exit 0|\{ echo "[^"$`\\]*" >&2; exit 2; \}); )?' % alvo
    comando = gancho.get("command")
    return (isinstance(comando, str) and not gancho.get("args")
            and bool(re.fullmatch(antes + r"(?:(?:python3|sh|bash) )?" + alvo, comando.strip())))


def _comandos(ajustes):
    for grupos in _dic(ajustes.get("hooks")).values():
        for grupo in _lista(grupos):
            for gancho in _lista(_dic(grupo).get("hooks")):
                yield _dic(gancho)


class _Leitura:
    def __init__(self, lugar):
        self.lugar, self.raiz = lugar, lugar.principal
        with open(CATALOGO, encoding="utf-8") as f:
            self.catalogo = json.load(f)
        self.saida = contrato.vazio()["ambiente"]
        self.limites = []

    def limite(self, onde, texto):
        item = {"onde": onde, "texto": texto}
        if item not in self.limites:
            self.limites.append(item)

    def atencao(self, onde, texto, fazer):
        item = {"onde": onde, "texto": texto, "fazer": fazer}
        if item not in self.saida["atencao"]:
            self.saida["atencao"].append(item)

    def existe(self, rel):
        return os.path.exists(os.path.join(self.raiz, rel))

    def texto(self, rel):
        """O arquivo do projeto, ou None quando ele não existe ou não se lê."""
        caminho = os.path.join(self.raiz, rel)
        if not os.path.exists(caminho):
            return None
        onde = "/".join(p if _nome(p.lstrip(".")) else "…" for p in rel.split("/"))
        if not os.path.isfile(caminho):
            self.limite(onde, "não é um arquivo")
            return None
        try:
            with open(caminho, "rb") as f:
                dados = f.read(TAMANHO + 1)
            if len(dados) <= TAMANHO and b"\0" not in dados:
                return dados.decode("utf-8").lstrip("\ufeff")
        except OSError:
            self.limite(onde, "não deu para abrir o arquivo")
            return None
        except UnicodeDecodeError:
            pass
        self.limite(onde, "o arquivo não é um texto que se leia")
        return None

    def json(self, rel):
        """O objeto de um arquivo JSON; {} quando ele não existe, e None quando existe e não se lê."""
        texto = self.texto(rel)
        if texto is None:
            return None if self.existe(rel) else {}
        try:
            dados = json.loads(texto)
        except (ValueError, RecursionError):
            dados = None
        if not isinstance(dados, dict):
            self.limite(rel, "o conteúdo não é um JSON que se leia")
            return None
        return dados

    def pasta(self, rel, onde=""):
        """Os nomes dentro de uma pasta do projeto, em ordem."""
        try:
            return sorted(os.listdir(os.path.join(self.raiz, rel)))
        except (FileNotFoundError, NotADirectoryError):
            return []
        except OSError:
            self.limite(onde or rel, "não deu para listar a pasta")
            return []

    # quem está ligado

    def assistentes(self):
        escolhidos = _lista(self.kit.get("runtimes"))
        em_uso = [a for a in contrato.ASSISTENTES if a in escolhidos]
        if not em_uso:
            em_uso = [a for a, rel in (("claude", ".claude"), ("opencode", ".opencode"), ("opencode", "opencode.json"))
                      if self.existe(rel)]
        self.em_uso = [a for a in contrato.ASSISTENTES if a in em_uso]
        self.saida["assistentes"] = [{"id": a, "nome": contrato.NOMES_ASSISTENTES[a], "ligado": a in self.em_uso}
                                     for a in contrato.ASSISTENTES]

    def extras(self):
        """O que o kit.json diz; do extra que ele não grava, como o da instalação sem perguntas, vale a peça que o
        kit instala por ele estar ou não no projeto."""
        gravados = _dic(self.kit.get("opcionais"))
        conhecidos, pecas = self.catalogo["extras"], self.catalogo["pecas_dos_extras"]
        if self.kit:
            self.saida["extras"] = [{"chave": c, "nome": n, "ligado": gravados[c] if isinstance(gravados.get(c), bool)
                                     else any(self.existe(rel) for rel in pecas[c])}
                                    for c, n in conhecidos.items()]
        if set(gravados) - set(conhecidos):
            self.limite("spec/_fontes/kit.json", "há um extra que este painel não conhece")

    def dispensada(self, peca):
        """A peça não veio porque o extra dela foi desligado: a falta dela não é problema."""
        return _dic(self.kit.get("opcionais")).get(peca.get("extra")) is False

    # agentes, modelos e skills

    def modelo(self, valor, onde):
        nome = _nome(valor, MODELO)
        if valor and not nome and not (isinstance(valor, str) and valor.startswith("<")):
            self.limite(onde, "um modelo não parece nome de modelo, e não é mostrado")
        return nome

    def agentes(self):
        vazios = []
        for assistente, pastas in (("claude", (".claude/agents",)),
                                   ("opencode", (".opencode/agent", ".opencode/agents"))):
            do_prumo = self.catalogo["agentes"][assistente]
            for pasta in pastas:
                for arquivo in self.pasta(pasta):
                    texto = self.texto(pasta + "/" + arquivo) if arquivo.endswith(".md") else None
                    if texto is None:
                        continue
                    campos, curto = _cabecalho(texto), arquivo[:-3]
                    nome = _nome(campos.get("name")) or _nome(curto)
                    if not nome:
                        self.limite(pasta, "um agente tem um nome que não é mostrado")
                        continue
                    papel = do_prumo.get(curto, "")
                    escrito = campos.get("model", "")
                    if escrito.startswith("<"):
                        vazios.append(nome)
                    self.saida["agentes"].append({
                        "nome": nome, "assistente": assistente, "para": campos.get("description", ""),
                        "modelo": self.modelo(escrito, pasta), "doKit": bool(papel),
                        "degrau": self.catalogo["papeis"][assistente].get(papel, "")})
        if "<" in str(self.opencode.get("model", "")) + str(self.opencode.get("small_model", "")):
            vazios.append("opencode.json")
        if vazios:
            self.atencao("Modelos", "Falta escolher o modelo em: %s." % ", ".join(sorted(set(vazios))),
                         INSTALAR + " e escolha os modelos")

    def modelos(self):
        """O modelo de cada papel: o que o kit.json diz e, sem ele, o que a configuração já traz."""
        for assistente in self.em_uso:
            gravados = _dic(_dic(self.kit.get("modelos")).get(assistente))
            if assistente == "claude":
                na_sessao = {"principal": self.ajustes.get("model")}
            else:
                na_sessao = {"principal": self.opencode.get("model"), "leve": self.opencode.get("small_model")}
            for papel, degrau in self.catalogo["papeis"][assistente].items():
                pedido = self.modelo(gravados.get(papel), "spec/_fontes/kit.json")
                do_papel = [a for a in self.saida["agentes"]
                            if a["doKit"] and (a["assistente"], a["degrau"]) == (assistente, degrau)]
                for agente in do_papel:
                    if pedido and agente["modelo"] and agente["modelo"] != pedido:
                        self.atencao("Modelos", "No %s, o agente %s usa %s, e o kit.json diz %s." % (
                            contrato.NOMES_ASSISTENTES[assistente], agente["nome"], agente["modelo"], pedido),
                            "%s, ou acerte o agente ou o spec/_fontes/kit.json" % INSTALAR)
                outros = [self.modelo(na_sessao.get(papel), "opencode.json" if assistente == "opencode"
                                      else ".claude/settings.json")] + [a["modelo"] for a in do_papel]
                self.saida["modelos"].append({"assistente": assistente, "papel": DEGRAUS[degrau],
                                              "modelo": next((m for m in [pedido] + outros if m), "")})

    def skills(self):
        do_claude = "claude" if "claude" in self.em_uso or "opencode" not in self.em_uso else "opencode"
        for assistente, pasta in ((do_claude, ".claude/skills"), ("opencode", ".opencode/skill"),
                                  ("opencode", ".opencode/skills")):
            for curto in self.pasta(pasta):
                texto = self.texto("%s/%s/SKILL.md" % (pasta, curto))
                if texto is None:
                    continue
                campos = _cabecalho(texto)
                nome = _nome(campos.get("name")) or _nome(curto)
                if nome:
                    self.saida["skills"].append({"nome": nome, "assistente": assistente,
                                                 "para": campos.get("description", "")})
                else:
                    self.limite(pasta, "uma skill tem um nome que não é mostrado")

    # travas e avisos

    def gancho(self, assistente, nome, tipo, faz, do_prumo, ligado):
        item = {"nome": nome, "assistente": assistente, "tipo": tipo, "faz": faz, "doKit": do_prumo, "ligado": ligado}
        if item not in self.saida["ganchos"]:
            self.saida["ganchos"].append(item)

    def peca(self, assistente, arquivo, ligado):
        dados = self.catalogo["ganchos"][assistente][arquivo]
        self.gancho(assistente, dados["nome"], "aviso" if arquivo.startswith("aviso-") else "trava", dados["faz"],
                    True, ligado)

    def ausente(self, nome, frase="A configuração cita o que não está no projeto: %s."):
        self.atencao("Travas e avisos", frase % nome, INSTALAR + ", ou tire a citação")

    def ganchos_do_claude(self):
        ajustes, local = self.ajustes, self.local
        pecas = self.catalogo["ganchos"]["claude"]
        desligados = True in (ajustes.get("disableAllHooks"), local.get("disableAllHooks"))
        citadas, mudadas, outros = set(), set(), []
        for gancho in _comandos(ajustes):
            peca = next((p for p in pecas if _do_prumo(gancho, p)), "")
            if peca:
                citadas.add(peca)
                continue
            chamados = _chamados(gancho)
            mudadas.update(n for c, n in chamados if n in pecas and c.endswith(".claude/hooks/" + n))
            outros += chamados or [("", "")]
        if "claude" in self.em_uso:
            for arquivo, dados in pecas.items():
                existe = self.existe(".claude/hooks/" + arquivo)
                citada = arquivo in citadas or arquivo in mudadas
                if not existe and (not citada or self.dispensada(dados)):
                    continue
                self.peca("claude", arquivo, existe and citada and not desligados)
                if not existe:
                    self.ausente(dados["nome"])
                elif not citada:
                    self.atencao("Travas e avisos", "Está no projeto, mas a configuração não liga: %s." % dados["nome"],
                                 INSTALAR)
                elif arquivo in mudadas and arquivo not in citadas:
                    self.atencao("Travas e avisos", "O comando que liga não é o do prumo: %s." % dados["nome"],
                                 "confira no .claude/settings.json se ele ainda roda")
            if desligados:
                self.atencao("Travas e avisos", "Os ganchos deste projeto estão desligados no Claude Code.",
                             "tire o disableAllHooks da configuração")
        for caminho, nome in outros:
            self.gancho("claude", nome or "comando deste projeto", "outro", "gancho deste projeto", False,
                        not desligados)
            if "/" in caminho and not os.path.isabs(caminho):
                rel = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR\}?/", "", caminho)
                if "$" not in rel and not self.existe(rel):
                    self.ausente(nome)
        na_maquina = sum(1 for _ in _comandos(local))
        if na_maquina:
            self.gancho("claude", "ganchos só desta máquina", "outro",
                        "comandos no settings.local.json, que o painel só conta: %d" % na_maquina, False,
                        not desligados)
        linha = _dic(ajustes.get("statusLine"))
        if "claude" in self.em_uso and not self.dispensada({"extra": "rodape"}):
            for caminho, nome in _chamados(linha):
                if caminho.endswith(".claude/statusline.py") and not self.existe(".claude/statusline.py"):
                    self.ausente(nome)

    def ganchos_do_opencode(self):
        pecas = self.catalogo["ganchos"]["opencode"]
        em_uso = "opencode" in self.em_uso
        for pasta in (".opencode/plugin", ".opencode/plugins"):
            for arquivo in self.pasta(pasta):
                if not arquivo.endswith((".js", ".ts")):
                    continue
                if pasta.endswith("plugins") and arquivo in pecas:
                    if em_uso:
                        self.peca("opencode", arquivo, True)
                else:
                    self.gancho("opencode", _nome(arquivo) or "plugin deste projeto", "outro",
                                "plugin deste projeto", False, True)
        for item in _lista(self.opencode.get("plugin")):
            item = item[0] if isinstance(item, list) and item else item
            self.gancho("opencode", _nome(item, PACOTE) or "plugin deste projeto", "outro",
                        "plugin que o opencode.json deste projeto pede", False, True)
        if not em_uso or not self.kit:
            return
        for arquivo, dados in pecas.items():
            if not self.existe(".opencode/plugins/" + arquivo):
                if not self.dispensada(dados):
                    self.peca("opencode", arquivo, False)
                    self.ausente(dados["nome"], "Falta no projeto uma peça do prumo: %s.")
                continue
            for usada in dados.get("usa", ()):
                if not self.existe(".claude/hooks/" + usada):
                    self.ausente(self.catalogo["ganchos"]["claude"][usada]["nome"])

    # permissões e servidores

    def permissoes(self):
        if "claude" in self.em_uso and self.ajustes_lidos:
            conta = {"libera": 0, "pergunta": 0, "barra": 0}
            for ajustes in (self.ajustes, self.local):
                permissoes = _dic(ajustes.get("permissions"))
                for campo, chave in (("libera", "allow"), ("pergunta", "ask"), ("barra", "deny")):
                    conta[campo] += len(_lista(permissoes.get(chave)))
            barrados = _lista(_dic(self.ajustes.get("permissions")).get("deny"))
            protegidos = [p for p in self.catalogo["protegidos"]
                          if "Read(%s)" % p in barrados or "Edit(%s)" % p in barrados]
            self.saida["permissoes"].append(dict(conta, assistente="claude", protegidos=protegidos))
        if "opencode" in self.em_uso and self.opencode_lido:
            conta = {"allow": 0, "ask": 0, "deny": 0}
            fila = [self.opencode.get("permission")]
            while fila:
                valor = fila.pop()
                if isinstance(valor, dict):
                    fila.extend(valor.values())
                elif isinstance(valor, str) and valor in conta:
                    conta[valor] += 1
            self.saida["permissoes"].append({"assistente": "opencode", "libera": conta["allow"],
                                             "pergunta": conta["ask"], "barra": conta["deny"], "protegidos": []})

    def servidor_mcp(self, assistente, nome, dados, ligado):
        dados = _dic(dados)
        nome = _nome(nome) or "servidor sem nome à vista"
        por_endereco = "url" in dados
        alvo = _servidor(dados.get("url")) if por_endereco else _programa(dados.get("command"))
        self.saida["mcp"].append({"nome": nome, "assistente": assistente, "alvo": alvo, "ligado": ligado,
                                  "como": "endereço" if por_endereco else "programa"})
        onde = "Servidores MCP"
        if ligado is False:
            self.atencao(onde, "O servidor %s está declarado e desligado no %s." % (
                nome, contrato.NOMES_ASSISTENTES[assistente]), "ligue-o na configuração, ou tire a declaração")
        elif ligado is None:
            self.atencao(onde, "O servidor %s está declarado, e o projeto não o liga sozinho." % nome,
                         "no terminal ele espera o seu sim; para ligar para todos, some o nome em "
                         "enabledMcpjsonServers, no .claude/settings.json")

    def mcp(self):
        ligados = _lista(self.ajustes.get("enabledMcpjsonServers"))
        desligados = _lista(self.ajustes.get("disabledMcpjsonServers"))
        todos = self.ajustes.get("enableAllProjectMcpServers") is True
        for nome, dados in _dic((self.json(".mcp.json") or {}).get("mcpServers")).items():
            self.servidor_mcp("claude", nome, dados,
                              False if nome in desligados else True if todos or nome in ligados else None)
        for nome, dados in _dic(self.opencode.get("mcp")).items():
            self.servidor_mcp("opencode", nome, dados, _dic(dados).get("enabled") is not False)

    # git e instruções

    def da_pasta_de_ganchos(self, rel, so_do_git):
        """Os ganchos de uma pasta: [{nome, faz}]. De outra ferramenta, só os nomes que o git chama."""
        achados = []
        for arquivo in self.pasta(rel, "Ganchos do git"):
            if not os.path.isfile(os.path.join(self.raiz, rel, arquivo)):
                continue
            if so_do_git:
                if arquivo in DO_GIT:
                    achados.append({"nome": arquivo, "faz": frases.DE_OUTRA})
            elif not arquivo.endswith((".test.sh", ".sample")) and _nome(arquivo):
                achados.append({"nome": arquivo,
                                "faz": self.catalogo["ganchos"]["git"].get(arquivo, "gancho deste projeto")})
        return achados

    def git(self):
        do_prumo = self.da_pasta_de_ganchos(GANCHOS_DO_PRUMO, False)
        do_prumo += [{"nome": "pre-commit.d/" + n, "faz": "conferência que este projeto somou ao commit"}
                     for n in self.pasta(GANCHOS_DO_PRUMO + "/pre-commit.d") if _nome(n)]
        saida = self.saida["git"]
        repo = self.lugar.projeto
        # --local: sem ele, o git responde com o ajuste que o próprio painel passa para não rodar gancho nenhum
        escrito = repo.rodar("config", "--local", "--default", "", "--get", "core.hooksPath") if repo else None
        if escrito is None:
            saida["ganchos"] = do_prumo
            self.limite("Ganchos do git", "sem o git, não dá para saber se eles estão ligados")
            return
        pasta = os.path.join(self.raiz, os.path.expanduser(escrito)) if escrito else os.path.join(
            self.lugar.comum, "hooks")
        real = os.path.realpath(pasta)
        saida["ligados"] = bool(do_prumo) and bool(escrito) and real == os.path.realpath(
            os.path.join(self.raiz, GANCHOS_DO_PRUMO))
        if saida["ligados"]:
            saida["ganchos"] = do_prumo
            return
        dentro = real.startswith(os.path.realpath(self.raiz) + os.sep) or not escrito
        de_outra = self.da_pasta_de_ganchos(pasta, True) if dentro else []
        saida["ganchos"] = de_outra or do_prumo
        if de_outra or (escrito and do_prumo):
            self.atencao("Ganchos do git", "Os ganchos do git deste projeto são de outra ferramenta." if not do_prumo
                         else "Os ganchos do git apontam para outra ferramenta: os do prumo não rodam.",
                         "peça ao assistente para chamar os do prumo de dentro dela")
        elif do_prumo:
            self.atencao("Ganchos do git", "Os ganchos do git do prumo estão desligados.",
                         "rode git config core.hooksPath " + GANCHOS_DO_PRUMO)

    def instrucoes(self):
        for arquivo in ("CLAUDE.md", "AGENTS.md"):
            texto = self.texto(arquivo)
            if texto is not None:
                self.saida["instrucoes"].append({"arquivo": arquivo, "linhas": len(texto.splitlines())})

    def tudo(self):
        self.kit = self.json("spec/_fontes/kit.json") or {}
        self.assistentes()
        ajustes = self.json(".claude/settings.json")
        opencode = self.json("opencode.json")
        self.ajustes_lidos, self.ajustes = ajustes is not None, ajustes or {}
        self.opencode_lido, self.opencode = opencode is not None, opencode or {}
        self.local = self.json(".claude/settings.local.json") or {}
        if self.existe("opencode.jsonc"):
            self.limite("opencode.jsonc", "o painel lê só o opencode.json")
        self.extras()
        self.agentes()
        self.modelos()
        self.skills()
        self.ganchos_do_claude()
        self.ganchos_do_opencode()
        self.permissoes()
        self.mcp()
        self.git()
        self.instrucoes()
        return self.saida, self.limites


def ler(lugar):
    """(ambiente, limites) no formato do Retrato, com o consumo vazio: quem o preenche é o consumo.py."""
    return _Leitura(lugar).tudo()
