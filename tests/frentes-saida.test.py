#!/usr/bin/env python3
"""Ana na frente 1, Beto na 2, Sandro na 3, e a Ana sai com a frente 1 pelo meio: quem fica assume a frente inteira,
quem volta lê com quem ela está, e um plano aprovado com erro não chega a ninguém.

Tudo pelas portas de verdade: o commit com os ganchos do kit, o `faixa` e o push, o envio do ambiente à parte, a
trava-frente chamada com o JSON do Edit, e o `assumir`. Roda nos dois lugares do plano, ao mesmo tempo, um processo
por lugar. A cena à parte é a de frentes-aparte/apoio.py; a do plano no projeto só existe aqui.

Para mexer na cena à mão, já com a Ana fora (com `beto-terminou`, também com a frente 2 fechada):
    python3 tests/frentes-saida.test.py --montar <pasta nova> projeto|aparte [beto-terminou]
"""
import json
import os
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "frentes-aparte"))
import apoio as A  # noqa: E402

concluir = A._modulo("frentes_aparte", "frentes-aparte.test.py").concluir

INTEIRA = {"projeto": "quem fica assume a frente inteira e vai até o fim, com o plano no projeto",
           "aparte": "quem fica assume a frente inteira e vai até o fim, com o plano no ambiente à parte"}
NAO_SAIU = "a frente de quem não saiu continua barrada"
FUNDACAO = "a fundação de quem saiu segue com outra pessoa"
VOLTA = "quem volta lê com quem a frente está"
INDIVISIVEL = "a frente é indivisível: com a sua aberta, não se assume outra"
SEM_ERRO = "o plano aprovado por script com erro não chega a quem não o escreveu"
TERMINADA = "frente terminada antes do envio não barra os próprios arquivos"

TIPOS, CRIAR, LISTAR = "src/types/pedido.ts", "src/pedidos/criar.ts", "src/pedidos/listar.ts"
RELATORIO, SALDO, LIVRE = "src/relatorio/relatorio.ts", "src/estoque/saldo.ts", "src/livre.ts"
UM = A.P + ".1"
COM_BETO = "que agora está com Beto. Não edite: confirme com quem conduz esta sessão."


class NoProjeto(A.Cena):
    """A mesma gente com o plano no projeto: um repositório comum, um clone por pessoa e os ganchos do kit ligados."""

    aparte = False

    def _montar(self):
        ana = self.ana
        self._instalar("junto")
        for a in (("add", "-A"), ("commit", "-q", "-m", "kit e plano"), ("push", "-q", "origin", "desenv")):
            A.exigir(ana.rodar("git", *a), "git " + a[0])
        for quem in self.devs[1:]:
            A.exigir(quem.rodar("git", "clone", "-q", self.codigo, quem.raiz, pasta=self.raiz), "clonar o código")
        for quem in self.devs:
            quem.git("config", "core.hooksPath", "spec/_fontes/hooks")

    def plano_no_servidor(self):
        return self.no_codigo("show", "desenv:" + A.PLANO)


class Aparte(A.Cena):
    aparte = True


CENAS = {"projeto": NoProjeto, "aparte": Aparte}


def trava(quem, rel):
    """A trava-frente instalada na pasta da pessoa, com o Edit na entrada: (código, o que ela disse)."""
    evento = json.dumps({"hook_event_name": "PreToolUse", "cwd": quem.raiz, "tool_name": "Edit",
                         "tool_input": {"file_path": os.path.join(quem.raiz, rel)}})
    c, _, e = quem.rodar("/bin/sh", "-c", 'printf %s "$1" | "$2" .claude/hooks/trava-frente.py', "sh", evento,
                         sys.executable, env={"CLAUDE_PROJECT_DIR": quem.raiz})
    return c, e


def commitar(quem, rel, *opcoes, tarefa=None):
    A.gravar(quem.raiz, rel, "// %s\n" % quem.nome, "a")
    A.exigir(quem.rodar("git", "add", "--", rel), "git add")
    c, o, e = quem.rodar("git", "commit", "-q", "-m", "feat: muda " + rel, *opcoes,
                         env={"PRUMO_TAREFA": tarefa} if tarefa else None)
    return c, o + e


def desfazer(quem, rel):
    """Tira do índice e da pasta o que o commit recusado deixou."""
    for a in (("reset", "-q", "--", rel), ("checkout", "-q", "--", rel)):
        A.exigir(quem.rodar("git", *a), "git " + a[0])


def faixa_e_push(quem):
    """O envio do código como o prompt da frente manda: o push só sai com a faixa verde."""
    c, o, e = quem.rodar("/bin/sh", "-c", 'sh "$1" faixa && git push -q origin HEAD:desenv', "sh", A.FR)
    return c, o + e


def receber(cena, quem):
    A.exigir(quem.rodar("git", "pull", "-q", "--rebase", "origin", "desenv"), "git pull de " + quem.nome)
    if cena.aparte:
        A.exigir(quem.amb("receber"), "ambiente receber de " + quem.nome)


def enviar_plano(cena, quem):
    if cena.aparte:
        quem.salvar_e_enviar()
        return
    A.exigir(quem.rodar("git", "add", "--", A.PLANO), "git add do plano")
    A.exigir(quem.rodar("git", "commit", "-q", "-m", "docs(plans): andamento"), "commit do plano de " + quem.nome)
    A.exigir(faixa_e_push(quem), "envio do plano de " + quem.nome)


def fechar(cena, quem, tarefa, frente):
    receber(cena, quem)
    concluir(quem, tarefa, frente, "%s: feita por %s." % (tarefa, quem.nome))
    enviar_plano(cena, quem)


def fazer(cena, quem, rel, tarefa, frente):
    """A tarefa inteira: o código commitado e enviado, e o plano marcado."""
    A.exigir(commitar(quem, rel, tarefa=tarefa), "commit da " + tarefa)
    A.exigir(quem.rodar("git", "pull", "-q", "--rebase", "origin", "desenv"), "git pull de " + quem.nome)
    A.exigir(faixa_e_push(quem), "envio da " + tarefa)
    fechar(cena, quem, tarefa, frente)


def ana_sai(cena):
    """Cada um assume a sua; a Ana faz a T-002, começa a T-004, envia o branch da frente e não volta mais."""
    for frente, quem in enumerate(cena.devs, 1):
        A.exigir(quem.assumir(frente), "%s assume a %d" % (quem.nome, frente))
    ana = cena.ana
    fazer(cena, ana, CRIAR, "T-002", 1)
    A.exigir(commitar(ana, LISTAR, tarefa="T-004"), "o meio da T-004")
    A.exigir(ana.rodar("git", "push", "-q", "origin", "frente/" + UM), "envio do branch da Ana")


def fundacao(cena, modo):
    """A fundação não tem dono no plano: quem segue grava a frente 0 e continua."""
    ana, beto, n = cena.ana, cena.beto, "%s (%s): " % (FUNDACAO, modo)
    feita, aberta = "### T-001 — Contrato [concluida]", "### T-001 — Contrato [pendente]"
    A.gravar(ana.raiz, A.PLANO, ana.ler().replace(feita, aberta))
    enviar_plano(cena, ana)
    A.exigir(ana.frentes("frente", A.P, "0"), "Ana grava a frente 0")
    A.exigir(commitar(ana, TIPOS, tarefa="T-001"), "o começo da fundação")
    A.exigir(faixa_e_push(ana), "envio do começo")

    receber(cena, beto)
    c, o, e = beto.frentes("frente", A.P, "0")
    A.conferir(n + "o Beto grava a frente 0 que era da Ana", c == 0 and A.P + ".0" in o, o + e)
    c, e = trava(beto, TIPOS)
    A.conferir(n + "a trava deixa o Beto editar", c == 0, e)
    c, s = commitar(beto, TIPOS, tarefa="T-001")
    A.conferir(n + "o commit passa", c == 0, s)
    c, s = faixa_e_push(beto)
    A.conferir(n + "a faixa e o envio passam", c == 0, s)
    c, e = trava(beto, CRIAR)
    A.conferir(n + "e a frente 1 continua fora do alcance dele", c == 2 and "é da frente " + UM in e, e)
    fechar(cena, beto, "T-001", 0)
    A.conferir(n + "o Beto conclui a fundação no servidor",
               feita in cena.plano_no_servidor(), cena.plano_no_servidor())


def aprovado_com_erro(cena, modo):
    ana, beto, n = cena.ana, cena.beto, "%s (%s): " % (SEM_ERRO, modo)
    A.gravar(ana.raiz, A.PLANO, ana.ler().replace("> status: aprovado", "> status: proposto"))
    enviar_plano(cena, ana)
    receber(cena, beto)
    proposto = cena.plano_no_servidor()
    A.exigir(beto.rodar("/bin/sh", "-c", 'sed -e "s/^> status: proposto/> status: aprovado/" '
                        '-e "/^- verifica: npm test -- t-005$/d" "$1" > "$2" && cat "$2" > "$1"', "sh", A.PLANO,
                        os.path.join(beto.env["TMPDIR"], "plano")), "o script que aprova")
    A.conferir(n + "o script aprovou o plano e tirou um campo de uma tarefa",
               "> status: aprovado" in beto.ler() and "t-005" not in beto.ler(), beto.ler())
    if cena.aparte:
        c, s = beto.amb("salvar")
        A.conferir(n + "o salvar passa, que é local", c == 0, s)
        c, s = beto.amb("enviar")
        A.conferir(n + "o envio do ambiente recusa",
                   c != 0 and "recusado: " in s and "traz erro novo" in s and "FALHA" in s, s)
    else:
        A.exigir(beto.rodar("git", "add", "--", A.PLANO), "git add do plano")
        antes = beto.git("rev-parse", "HEAD")
        c, o, e = beto.rodar("git", "commit", "-q", "-m", "docs(plans): aprova")
        A.conferir(n + "o commit recusa",
                   c != 0 and "traz erro novo" in o + e and "FALHA" in o + e and beto.git("rev-parse", "HEAD") == antes,
                   o + e)
        A.exigir(beto.rodar("git", "commit", "-q", "--no-verify", "-m", "docs(plans): aprova"), "commit sem gancho")
        c, s = faixa_e_push(beto)
        A.conferir(n + "sem o gancho, a faixa recusa e o push não sai", c != 0 and "traz erro novo" in s, s)
    receber(cena, ana)
    A.conferir(n + "a Ana recebe e o plano dela não tem o erro",
               ana.ler().rstrip("\n") == proposto.rstrip("\n") == cena.plano_no_servidor().rstrip("\n")
               and "> status: proposto" in proposto and "t-005" in ana.ler(), ana.ler())


def beto_assume(cena, modo):
    beto, n = cena.beto, "%s: " % INTEIRA[modo]
    k = "%s (%s): " % (INDIVISIVEL, modo)
    antes = cena.plano_no_servidor()
    c, o, e = beto.frentes("assumir", UM, "--nome", "Beto", "--de", "Ana")
    A.conferir(k + "o Beto, com a T-003 aberta, é recusado e nada muda",
               c == 1 and "esta pasta está na frente %s.2, que ainda tem tarefa aberta" % A.P in o + e
               and cena.plano_no_servidor() == antes and beto.git("branch", "--show-current") == "frente/%s.2" % A.P,
               o + e)
    fazer(cena, beto, RELATORIO, "T-003", 2)
    c, o, e = beto.frentes("assumir", UM, "--nome", "Beto", "--de", "Ana")
    A.conferir(k + "terminada a 2, assume a 1 inteira",
               c == 0 and "A frente %s passou de Ana para você, inteira." % UM in o
               and "# Prompt da frente " + UM in o and "dev_1: Beto" in cena.plano_no_servidor()
               and beto.git("branch", "--show-current") == "frente/" + UM, o + e)
    receber(cena, beto)

    # o que ficou pelo meio, pelos comandos que o assumir ensina
    A.exigir(beto.rodar("git", "fetch", "-q", "origin", "frente/" + UM), "git fetch do branch da Ana")
    meio = beto.git("log", "--format=%H", "origin/desenv..FETCH_HEAD").split()
    c, o, e = beto.rodar("git", "cherry-pick", *meio) if meio else (1, "", "nada no branch da Ana")
    A.conferir(n + "o Beto traz o que a Ana deixou no branch da frente", c == 0 and len(meio) == 1, o + e)
    c, e = trava(beto, LISTAR)
    A.conferir(n + "a trava deixa editar o arquivo da frente", c == 0, e)
    c, s = commitar(beto, LISTAR, tarefa="T-004")
    A.conferir(n + "o commit passa", c == 0, s)
    c, s = faixa_e_push(beto)
    A.conferir(n + "a faixa e o envio passam", c == 0, s)


def quem_nao_saiu(cena, modo):
    beto, n = cena.beto, "%s (%s): " % (NAO_SAIU, modo)
    da_tres = "é da frente %s.3" % A.P
    c, e = trava(beto, SALDO)
    A.conferir(n + "a trava barra o arquivo do Sandro", c == 2 and da_tres in e, e)
    antes = beto.git("rev-parse", "HEAD")
    c, s = commitar(beto, SALDO)
    A.conferir(n + "o commit barra", c != 0 and da_tres in s and beto.git("rev-parse", "HEAD") == antes, s)
    desfazer(beto, SALDO)
    A.exigir(commitar(beto, SALDO, "--no-verify"), "commit sem gancho")
    servidor = cena.no_codigo("rev-parse", "desenv")
    c, s = faixa_e_push(beto)
    A.conferir(n + "a faixa barra e o push não sai",
               c != 0 and da_tres in s and cena.no_codigo("rev-parse", "desenv") == servidor, s)
    A.exigir(beto.rodar("git", "reset", "-q", "--hard", "HEAD~1"), "tirar o commit")


def ana_volta(cena, modo):
    ana, n = cena.ana, "%s (%s): " % (VOLTA, modo)
    fazer(cena, cena.sandro, SALDO, "T-005", 3)
    A.conferir(n + "só a frente 1 está aberta", cena.plano_no_servidor().count("[pendente]") == 1,
               cena.plano_no_servidor())

    # sem buscar nada, o computador dela ainda diz que a frente é dela: a faixa busca antes de conferir
    A.exigir(commitar(ana, LISTAR), "commit da Ana antes de saber")
    servidor = cena.no_codigo("rev-parse", "desenv")
    c, s = faixa_e_push(ana)
    A.conferir(n + "sem buscar nada antes, a faixa barra e o push não sai",
               c != 0 and LISTAR in s and COM_BETO in s and cena.no_codigo("rev-parse", "desenv") == servidor, s)
    # o commit feito às cegas sai: bateria com o do Beto na hora de receber
    A.exigir(ana.rodar("git", "reset", "-q", "--hard", "HEAD~1"), "tirar o commit")

    receber(cena, ana)
    c, e = trava(ana, LISTAR)
    A.conferir(n + "a trava barra", c == 2 and LISTAR in e and COM_BETO in e, e)
    antes = ana.git("rev-parse", "HEAD")
    c, s = commitar(ana, LISTAR)
    A.conferir(n + "o commit barra", c != 0 and COM_BETO in s and ana.git("rev-parse", "HEAD") == antes, s)
    desfazer(ana, LISTAR)
    A.exigir(commitar(ana, LISTAR, "--no-verify"), "commit sem gancho")
    c, s = faixa_e_push(ana)
    A.conferir(n + "depois de receber, a faixa barra", c != 0 and COM_BETO in s, s)
    c, o, e = ana.frentes("frente")
    A.conferir(n + "o frente diz com quem está",
               c == 1 and o == "sem frente gravada\nperdida: %s\ncom: Beto\n" % UM, o + e)
    c, o, e = ana.frentes("comunicados")
    A.conferir(n + "os comunicados dizem o mesmo",
               c == 1 and "sem frente gravada: a frente %s está com Beto" % UM in o + e, o + e)

    A.exigir(ana.rodar("git", "checkout", "-q", "-b", "solto", "origin/desenv"), "branch novo")
    c, e = trava(ana, LIVRE)
    A.conferir(n + "a trava deixa o arquivo sem dono", c == 0, e)
    c, s = commitar(ana, LIVRE)
    A.conferir(n + "o commit do arquivo sem dono passa", c == 0, s)
    c, s = faixa_e_push(ana)
    A.conferir(n + "a faixa e o envio do arquivo sem dono passam", c == 0, s)


def beto_termina(cena, modo):
    beto, n = cena.beto, "%s: " % INTEIRA[modo]
    fechar(cena, beto, "T-004", 1)
    plano = cena.plano_no_servidor()
    A.conferir(n + "a frente 1 fecha no servidor, com o plano inteiro concluído",
               "[pendente]" not in plano and "dev_1: Beto" in plano and "T-004: feita por Beto." in plano, plano)


def terminada_antes_do_envio(cena, modo):
    """Quem termina a frente marca a última tarefa antes de enviar: o código dela passa na faixa, e o arquivo de outra
    frente aberta barra."""
    ana, n = cena.ana, "%s (%s): " % (TERMINADA, modo)
    A.exigir(ana.assumir(1), "Ana assume a 1")
    fazer(cena, ana, CRIAR, "T-002", 1)
    A.exigir(commitar(ana, LISTAR, tarefa="T-004"), "o código da última tarefa da Ana")
    concluir(ana, "T-004", 1, "T-004: feita por Ana.")
    c, o, e = ana.frentes("faixa")
    A.conferir(n + "marcada e por enviar, a faixa passa", c == 0, o + e)
    A.exigir(commitar(ana, SALDO, "--no-verify"), "commit com o arquivo da frente 3")
    c, o, e = ana.frentes("faixa")
    A.conferir(n + "um arquivo de outra frente aberta barra a faixa e aparece na saída",
               c != 0 and "%s é da frente %s.3" % (SALDO, A.P) in o + e, o + e)


def historias(modo):
    def rodar(tmp):
        cena = CENAS[modo](tmp, tres=True)
        cena.guardar()
        for historia in (fundacao, aprovado_com_erro):
            historia(cena, modo)
            cena.restaurar()
        ana_sai(cena)
        for passo in (beto_assume, quem_nao_saiu, ana_volta, beto_termina):
            passo(cena, modo)
        terminada_antes_do_envio(CENAS[modo](os.path.join(tmp, "terminada"), tres=True), modo)
    return rodar


# só estas vão ao entrar.sh: o resto do ambiente de quem monta pode trazer chave
VARIAVEIS = ("HOME", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "GIT_TERMINAL_PROMPT", "PATH", "TMPDIR")


def montar(pasta, modo, beto_terminou):
    """A cena para mexer à mão: cada pessoa ganha um entrar.sh que abre o terminal dela, isolado do seu."""
    pasta = os.path.realpath(pasta)
    os.makedirs(pasta, exist_ok=True)
    if os.listdir(pasta):
        sys.exit("a pasta precisa estar vazia: " + pasta)
    cena = CENAS[modo](pasta, tres=True)
    ana_sai(cena)
    if beto_terminou:
        fazer(cena, cena.beto, RELATORIO, "T-003", 2)
    for quem in cena.devs:
        linhas = ["export %s=%s" % (k, shlex.quote(quem.env[k])) for k in VARIAVEIS]
        linhas += ["unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE", "cd %s" % shlex.quote(quem.raiz),
                   'export CLAUDE_PROJECT_DIR="$PWD"', "exec /bin/sh"]
        A.gravar(quem.base, "entrar.sh", "\n".join(linhas) + "\n")
        print("%s: sh %s" % (quem.nome, os.path.join(quem.base, "entrar.sh")))
    print("plano: %s; frentes: sh %s" % (A.PLANO, A.FR))
    return 0


def main(args):
    if args[:1] == ["--montar"]:
        return montar(args[1], args[2], args[3:] == ["beto-terminou"])
    if args[:1] == ["--modo"]:
        return A.provar("frentes-saida (%s)" % args[1], (historias(args[1]),))
    filhos = [subprocess.Popen([sys.executable, os.path.realpath(__file__), "--modo", modo], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
              for modo in CENAS]
    codigo = 0
    for filho in filhos:
        print(filho.communicate()[0], end="")
        codigo = 1 if filho.returncode else codigo
    return codigo


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
