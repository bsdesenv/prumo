"""As duas formas que as partes do painel trocam: o Lugar, de onde se lê, e o Retrato, o que se leu.

O Retrato é o que o desenho, o terminal e o --json mostram. Quem lê devolve pedaços dele; quem mostra só conhece
ele. O FORMATO abaixo diz cada campo, e o conferir() recusa campo a mais, campo a menos e valor fora da lista: um
leitor não cria campo por conta própria.

Regras que valem no Retrato inteiro:
- texto que não se sabe é "", número que não se sabe é None, lista sem item é []. O que não deu para ler
  entra em `limites`, com o motivo: o painel nunca mostra zero no lugar de "não sei";
- data e hora são ISO 8601 no fuso de quem lê ("2026-12-28T17:07:29-03:00"), como a hora() devolve, e só o dia
  ("2026-12-28") quando a fonte não diz a hora. Quem mostra não converte nada;
- nenhum campo leva caminho desta máquina, nem valor de variável, cabeçalho ou argumento de programa;
- `arquivo` é sempre o caminho a partir da raiz do projeto, com "/".

Quem dita quantos devs há é o `devs:` de cada plano. O plano traz `frentes`, sempre com uma ou mais. Com um
dev, há uma só, com `n` None: ela não tem número nem se chama frente. Só nome_da_faixa() e rotulo_da_faixa()
sabem essa diferença; quem desenha itera as frentes e não pergunta quantos devs há.
"""
import os
import re
from datetime import datetime

VERSAO = 1

LUGARES = ("projeto", "maquina", "aparte", "")
ESTADOS_PLANO = ("rascunho", "proposto", "aprovado", "em execução", "concluído", "arquivado", "")
ABERTOS = ("rascunho", "proposto", "aprovado", "em execução")
ESTADOS_TAREFA = ("pendente", "andamento", "parada", "concluida", "")
# De onde veio a hora: a história do git dos planos, o commit ligado à tarefa ou o registro desta máquina.
FONTES = ("historia", "commit", "maquina", "")
ESTADOS_MENSAGEM = ("sem resposta", "respondida", "fechada")
TIPOS_ACONTECIMENTO = ("commit", "tarefa", "comeco", "plano", "mensagem")
TIPOS_ESPERA = ("responder", "aprovar", "parada", "conferir")
ASSISTENTES = ("claude", "opencode")
NOMES_ASSISTENTES = {"claude": "Claude Code", "opencode": "OpenCode"}
TIPOS_GANCHO = ("trava", "aviso", "outro")
DEGRAUS = ("leve", "medio", "forte", "")
PARTES = ("spec", "planos", "agente", "instrucoes")


class Lugar:
    """De onde se lê cada coisa deste projeto, e onde o painel guarda as dele. Quem preenche é o lugar.achar().

    raiz       a pasta do projeto de que se pediu o painel
    principal  a pasta de onde se leem planos, spec e configuração: a própria raiz ou, numa segunda pasta de
               trabalho sem os planos, a pasta principal do projeto
    nome       o nome do projeto
    gitdir     o --git-dir da raiz; "" sem git
    comum      o --git-common-dir, o mesmo em todas as pastas de trabalho; "" sem git
    onde       {parte: "projeto", "maquina", "aparte" ou ""}, para cada uma das PARTES
    projeto    o Repo do projeto, ou None sem git
    aparte     o Repo do ambiente à parte, ou None
    kit        a versão do prumo instalada no projeto; "" sem ele
    validador  o caminho do verificar-plano.sh que veio com este pacote
    limites    o que não deu para saber: [{"onde", "texto"}]
    """

    def __init__(self, raiz, principal="", nome="", gitdir="", comum="", onde=None, projeto=None, aparte=None, kit="",
                 validador="", limites=()):
        self.raiz, self.principal = raiz, principal or raiz
        self.nome = nome or os.path.basename(os.path.normpath(raiz))
        self.gitdir, self.comum = gitdir, comum
        self.onde = {parte: (onde or {}).get(parte, "") for parte in PARTES}
        self.projeto, self.aparte = projeto, aparte
        self.kit, self.validador, self.limites = kit, validador, list(limites)

    def repo_de(self, parte):
        """O repositório que guarda uma parte; None quando ela só existe nesta máquina, ou não existe."""
        return {"projeto": self.projeto, "aparte": self.aparte}.get(self.onde[parte])

    @property
    def guarda(self):
        """O que é do projeto inteiro: o código dos gatilhos, o que já se leu, a trava e o último erro."""
        return os.path.join(self.comum, "prumo", "painel") if self.comum else ""

    @property
    def codigo(self):
        return os.path.join(self.guarda, "codigo") if self.guarda else ""

    @property
    def fatos(self):
        return os.path.join(self.comum, "prumo", "fatos") if self.comum else ""

    @property
    def painel(self):
        """O desenho desta pasta de trabalho: README.md, telas/ e img/."""
        return os.path.join(self.gitdir, "prumo", "painel") if self.gitdir else ""

    @property
    def ligado(self):
        return bool(self.codigo) and os.path.isfile(os.path.join(self.codigo, "__main__.py"))


def hora(valor):
    """A hora como o Retrato a guarda, no fuso de quem lê. Aceita segundos desde 1970 e ISO 8601 com fuso; o que
    não é hora vira ""."""
    try:
        if isinstance(valor, (int, float)):
            d = datetime.fromtimestamp(valor)
        else:
            d = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
            if d.tzinfo is None:
                return ""
        return d.astimezone().replace(microsecond=0).isoformat()
    except (ValueError, OverflowError, OSError, AttributeError):
        return ""


class Um:
    """O valor é um destes."""
    def __init__(self, *valores):
        self.valores = valores


class Ou:
    """Um destes tipos (type(None) aceita o que não se sabe)."""
    def __init__(self, *tipos):
        self.tipos = tipos


class Hora:
    """O que a hora() devolve, só o dia, ou "" quando não se sabe."""
    FORMA = re.compile(r"\d{4}-\d\d-\d\d(T\d\d:\d\d:\d\d[+-]\d\d:\d\d)?")

    def aceita(self, valor):
        if not isinstance(valor, str) or (valor and not self.FORMA.fullmatch(valor)):
            return False
        try:
            return not valor or bool(datetime.fromisoformat(valor))
        except ValueError:
            return False


HORA = Hora()
N = Ou(int, type(None))          # número da frente: None quando o plano tem um dev
SIM_NAO = Ou(bool, type(None))   # None: não deu para saber
VALOR = Ou(int, float)

FRENTE = {"n": N, "pessoa": str, "titulo": str, "orientacao": str}

TAREFA = {
    "id": str, "titulo": str, "frente": N, "estado": Um(*ESTADOS_TAREFA),
    "motivoParada": str,          # por que está parada
    "executor": str,              # o agente que o plano pede
    "depende": [str], "escreve": [str], "criterios": [str],
    "prova": str, "verifica": str,
    "resultado": str,             # o que o plano registrou ao concluir
    "inicio": HORA, "inicioFonte": Um(*FONTES),
    "fim": HORA, "fimFonte": Um(*FONTES),
    "quem": str,                  # quem concluiu
    "commits": [str],             # os sha ligados à tarefa, do mais novo ao mais antigo
}

PERGUNTA = {"id": str, "texto": str, "desde": HORA, "aberta": bool}

PLANO = {
    "id": str,                    # o nome do arquivo sem .md
    "titulo": str, "data": HORA, "arquivo": str,
    "estado": Um(*ESTADOS_PLANO),
    "estadoTexto": str,           # o status como está escrito
    "resumo": str, "podeSair": str,
    "atividade": HORA,            # a hora do último fato ou commit dele
    "devs": int, "frentes": [FRENTE], "etapas": [[str]], "tarefas": [TAREFA],
    "historias": [{"id": str, "titulo": str,
                   "criterios": [{"id": str, "titulo": str, "texto": str, "provado": bool}]}],
    "decisoes": [{"id": str, "titulo": str, "texto": str}],
    "perguntas": [PERGUNTA],
    "secoes": [{"titulo": str, "md": str}],
}

FORMATO = {
    "versao": int, "exemplo": bool, "lidoEm": HORA,
    "pessoa": str,                # o nome desta máquina no git; "" quando não há
    "projeto": {
        "nome": str, "branch": str, "kit": str,
        "lugar": {parte: Um(*LUGARES) for parte in PARTES},
        "servidor": str,          # o endereço do servidor dos planos, sem usuário nem senha, ou o nome dele; "" quando não há
        "buscadoEm": HORA,        # a última busca que deu certo
        "outraPasta": bool,       # os planos foram lidos da pasta principal do projeto
    },
    "planos": [PLANO],
    # O que está andando. `fonte`: "agente" quando a tarefa foi entregue a um; "arquivos" quando os arquivos
    # dela é que mudaram. `ultimo` é o último sinal; passado o prazo, `semNoticia` fica True. `quem`, aqui e em
    # `longe`, nunca é "": sem o nome da pessoa, é o nome_da_faixa().
    "agora": [{"plano": str, "tarefa": str, "frente": N, "quem": str, "agente": str, "desde": HORA,
               "ultimo": HORA, "semNoticia": bool, "fonte": Um("agente", "arquivos")}],
    # As faixas de quem trabalha em outra máquina: o que ela faz agora não se vê daqui, só o que ela enviou.
    "longe": [{"plano": str, "frente": N, "quem": str, "ultimo": HORA}],
    # O que espera por alguém. `titulo` é a pergunta, o nome do plano ou o da tarefa, e `texto`, o que mais ajuda a
    # decidir. `de` é quem espera, `por` é por quem se espera, e `dizer` é a frase para o assistente. Quem monta a
    # linha é a frases.espera().
    "espera": [{"tipo": Um(*TIPOS_ESPERA), "titulo": str, "texto": str, "de": str, "por": str, "desde": HORA,
                "dizer": str, "plano": str, "tarefa": str, "mensagem": str, "arquivo": str}],
    # `frente` é a de quem escreveu; `para` é o nome de quem recebe, ou "todas".
    "mensagens": [{"id": str, "plano": str, "de": str, "frente": N, "para": str, "texto": str, "quando": HORA,
                   "commit": str, "estado": Um(*ESTADOS_MENSAGEM),
                   "respostas": [{"de": str, "frente": N, "texto": str, "quando": HORA}]}],
    # Do mais novo ao mais antigo. `ref` é o sha, a tarefa, a mensagem ou o plano, pelo tipo. `texto` é só o assunto do
    # commit, o título da tarefa ou do plano, ou a mensagem: quem monta a linha é a frases.acontecimento().
    "acontecimentos": [{"quando": HORA, "tipo": Um(*TIPOS_ACONTECIMENTO), "pessoa": str, "frente": N,
                        "plano": str, "tarefa": str, "texto": str, "ref": str, "fonte": Um(*FONTES)}],
    "produto": {
        "documentos": [{"id": str, "titulo": str, "arquivo": str, "md": str, "mudouEm": HORA, "mudouPor": str}],
        "regras": [{"id": str, "titulo": str, "porque": str, "md": str}],
        "funcionalidades": [{"id": str, "titulo": str, "estado": str, "resumo": str, "arquivo": str}],
        "glossario": [{"termo": str, "significado": str}],
        # O spec/estado.md: para onde o projeto vai, o que falta decidir e no que ele se apoia.
        "estado": {"arquivo": str, "direcao": str, "perguntas": [PERGUNTA], "restricoes": str,
                   "suposicoes": [{"id": str, "texto": str}]},
    },
    "ambiente": {
        "assistentes": [{"id": Um(*ASSISTENTES), "nome": str, "ligado": bool}],
        "modelos": [{"assistente": Um(*ASSISTENTES), "papel": str, "modelo": str}],
        "agentes": [{"nome": str, "assistente": Um(*ASSISTENTES), "para": str, "modelo": str,
                     "degrau": Um(*DEGRAUS), "doKit": bool}],
        "ganchos": [{"nome": str, "assistente": Um(*ASSISTENTES), "tipo": Um(*TIPOS_GANCHO), "faz": str,
                     "doKit": bool, "ligado": bool}],
        # Só números, e os arquivos protegidos que vêm do kit: a linha que o projeto somou pode trazer uma chave.
        "permissoes": [{"assistente": Um(*ASSISTENTES), "libera": int, "pergunta": int, "barra": int,
                        "protegidos": [str]}],
        # `alvo` é o nome do programa ou o servidor do endereço: nunca argumento, caminho nem consulta.
        "mcp": [{"nome": str, "assistente": Um(*ASSISTENTES), "como": Um("programa", "endereço"), "alvo": str,
                 "ligado": SIM_NAO}],
        "skills": [{"nome": str, "assistente": Um(*ASSISTENTES), "para": str}],
        "extras": [{"chave": str, "nome": str, "ligado": SIM_NAO}],
        "git": {"ligados": SIM_NAO, "ganchos": [{"nome": str, "faz": str}]},
        "instrucoes": [{"arquivo": str, "linhas": int}],
        # A última medida que a pessoa pediu, por dia e degrau. Sem medida, `dias` é [] e `comoMedir` diz o que fazer.
        "consumo": {"medidoEm": HORA, "unidade": str, "comoMedir": str,
                    "dias": [{"dia": HORA, "leve": VALOR, "medio": VALOR, "forte": VALOR}]},
        # O que pede atenção: onde, o que há e o que fazer.
        "atencao": [{"onde": str, "texto": str, "fazer": str}],
    },
    "limites": [{"onde": str, "texto": str}],
}


def vazio():
    """Um Retrato inteiro, sem dado nenhum. O leitor preenche o que souber."""
    def de(forma):
        if isinstance(forma, dict):
            return {k: de(v) for k, v in forma.items()}
        if isinstance(forma, list):
            return []
        if isinstance(forma, (Um, Hora)):
            return ""
        if isinstance(forma, Ou):
            return None if type(None) in forma.tipos else forma.tipos[0]()
        return forma()
    retrato = de(FORMATO)
    retrato["versao"] = VERSAO
    return retrato


def _formato(valor, forma, onde, erros):
    if isinstance(forma, dict):
        if not isinstance(valor, dict):
            erros.append("%s: esperado objeto, veio %s" % (onde, type(valor).__name__))
            return
        for chave in forma:
            if chave not in valor:
                erros.append("%s: falta %s" % (onde, chave))
            else:
                _formato(valor[chave], forma[chave], "%s.%s" % (onde, chave), erros)
        for chave in valor:
            if chave not in forma:
                erros.append("%s: campo fora do contrato: %s" % (onde, chave))
    elif isinstance(forma, list):
        if not isinstance(valor, list):
            erros.append("%s: esperado lista, veio %s" % (onde, type(valor).__name__))
            return
        for i, item in enumerate(valor):
            _formato(item, forma[0], "%s[%d]" % (onde, i), erros)
    elif isinstance(forma, Um):
        if valor not in forma.valores or isinstance(valor, bool):
            erros.append("%s: %r não está em %s" % (onde, valor, ", ".join(map(repr, forma.valores))))
    elif isinstance(forma, Hora):
        if not forma.aceita(valor):
            erros.append("%s: %r não é hora no formato do contrato" % (onde, valor))
    else:
        tipos = forma.tipos if isinstance(forma, Ou) else (forma,)
        # bool é um int no Python, e aqui não vale por número
        if not isinstance(valor, tipos) or (isinstance(valor, bool) and bool not in tipos):
            erros.append("%s: esperado %s, veio %s" % (onde, " ou ".join(t.__name__ for t in tipos),
                                                       type(valor).__name__))


def _sentido(retrato, erros):
    """O que o formato não enxerga: as faixas de cada plano e as referências entre as partes."""
    planos = {}
    for p in retrato["planos"]:
        onde = "planos[%s]" % p["id"]
        if p["id"] in planos:
            erros.append("%s: plano repetido" % onde)
        numeros = [f["n"] for f in p["frentes"]]
        ids = [t["id"] for t in p["tarefas"]]
        planos[p["id"]] = set(ids)
        if p["devs"] < 1:
            erros.append("%s: devs é 1 ou mais, veio %d" % (onde, p["devs"]))
        elif p["devs"] == 1 and numeros != [None]:
            erros.append("%s: um dev é uma faixa só, sem número; veio %s" % (onde, numeros))
        elif p["devs"] > 1 and (None in numeros or not set(range(1, p["devs"] + 1)) <= set(numeros)):
            erros.append("%s: %d devs pedem as faixas de 1 a %d; veio %s" % (onde, p["devs"], p["devs"], numeros))
        if len(set(numeros)) != len(numeros):
            erros.append("%s: faixa repetida: %s" % (onde, numeros))
        if len(set(ids)) != len(ids):
            erros.append("%s: tarefa repetida" % onde)
        for t in p["tarefas"]:
            if t["frente"] not in numeros:
                erros.append("%s.%s: a faixa %s não existe no plano" % (onde, t["id"], t["frente"]))
            for campo in ("inicio", "fim"):
                if bool(t[campo]) != bool(t[campo + "Fonte"]):
                    erros.append("%s.%s: %s e a fonte dele andam juntos" % (onde, t["id"], campo))
        for etapa in p["etapas"]:
            for ident in etapa:
                if ident not in planos[p["id"]]:
                    erros.append("%s: a etapa cita %s, que não é tarefa dele" % (onde, ident))
    for parte in ("agora", "longe", "espera", "mensagens", "acontecimentos"):
        for i, item in enumerate(retrato[parte]):
            if item["plano"] and item["plano"] not in planos:
                erros.append("%s[%d]: o plano %s não está no retrato" % (parte, i, item["plano"]))
            elif item.get("tarefa") and item["tarefa"] not in planos.get(item["plano"], ()):
                erros.append("%s[%d]: a tarefa %s não é do plano %s" % (parte, i, item["tarefa"], item["plano"]))
            if parte in ("agora", "longe") and not item["quem"]:
                erros.append("%s[%d]: falta dizer quem" % (parte, i))
            if parte == "espera" and item["tipo"] == "parada" and not item["tarefa"]:
                erros.append("%s[%d]: o que parou é uma tarefa, e falta dizer qual" % (parte, i))
    horas = [datetime.fromisoformat(a["quando"]) for a in retrato["acontecimentos"] if len(a["quando"]) > 10]
    if horas != sorted(horas, reverse=True):
        erros.append("acontecimentos: fora de ordem; é do mais novo ao mais antigo")


def conferir(retrato):
    """Os erros do objeto, um por linha; vazia quando ele está certo."""
    erros = []
    _formato(retrato, FORMATO, "retrato", erros)
    if not erros:
        _sentido(retrato, erros)
    return erros


def faixa_da_tarefa(plano, tarefa):
    """A faixa de uma tarefa."""
    return next(f for f in plano["frentes"] if f["n"] == tarefa["frente"])


def nome_da_faixa(faixa):
    """Como chamar uma faixa: a pessoa, quando se sabe quem é. Sem o nome, a frente tem número, e o plano de
    um dev só diz "Quem conduz"."""
    if faixa["pessoa"]:
        return faixa["pessoa"]
    if faixa["n"] is None:
        return "Quem conduz"
    return "Fundação" if faixa["n"] == 0 else "Frente %d" % faixa["n"]


def rotulo_da_faixa(faixa):
    """A linha pequena ao lado do nome. Vazia com um dev só: ali não há frente. Também vazia quando o nome já
    é o rótulo, para não dizer duas vezes a mesma coisa."""
    if faixa["n"] is None:
        return ""
    frente = "fundação" if faixa["n"] == 0 else "frente %d" % faixa["n"]
    partes = [frente] if nome_da_faixa(faixa).lower() != frente else []
    if faixa["titulo"] and faixa["titulo"].lower() != frente:
        partes.append(faixa["titulo"])
    return " · ".join(partes)
