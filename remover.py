"""prumo remover: tira do projeto o que é do kit, com backup antes e confirmação com padrão não.

O plano do que sai é do instalador/remocao.py, que só marca para apagar o que é do kit — blob no
histórico ou registrado em adaptadas. O que você editou fica, listado como pendência. O spec/
inteiro só sai com --spec; a memória do runtime, só com --memoria. Antes de apagar qualquer coisa,
um tar com tudo que sai é gravado em ~/backups-ia/prumo-remocao-<data>.tgz: falhou o backup,
nada é apagado. O --simular lista o plano e não escreve nem backup.

Uso:
  python3 remover.py [--projeto DIR] [--simular] [--sem-perguntas] [--spec] [--memoria]

Saídas: 0 deu certo, com ou sem pendência; 1 falhou; 2 uso errado (sem TTY e sem --sem-perguntas,
por exemplo); 130 interrompido na confirmação, sem nada apagado.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

KIT = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, KIT)  # o instalador/ é do kit, mesmo quando o script é chamado por link
from instalador import acoes, problemas, remocao, terminal, ui, versao  # noqa: E402


def ler_manifesto():
    """O maquina.json do kit. None se não dá para ler."""
    try:
        with open(os.path.join(KIT, "maquina.json"), encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def raiz_git(proj):
    """A raiz do repositório do projeto, ou None. O git decide; não se supõe a pasta."""
    try:
        r = subprocess.run(["git", "-C", proj, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:
        return None
    topo = r.stdout.strip()
    return os.path.realpath(topo) if r.returncode == 0 and topo else None


def caminho_mem(proj):
    """A memória do Claude Code do projeto, como o atualizar.py a calcula."""
    nome = re.sub(r"[^A-Za-z0-9]", "-", proj)
    return os.path.expanduser("~/.claude/projects/" + nome + "/memory")


def caminhos_que_saiem(proj, acoes, spec):
    """Os arquivos que o backup precisa levar, na ordem das ações e cada um uma vez (duas linhas
    tiradas do mesmo .gitignore são duas ações e um arquivo só); com --spec, a pasta toda."""
    saida = []
    for a in acoes:
        if a["tipo"] == "apaga":
            d = a["destino"]
            saida.append(d if os.path.isabs(d) else os.path.join(proj, d))
        elif a["tipo"] == "pasta-fora":
            saida.append(os.path.join(proj, a["destino"]))
        elif a["tipo"] == "linha-fora":
            saida.append(os.path.join(proj, a["arquivo"]))
        elif a["tipo"] == "reescreve":  # o original vai ao backup antes da reescrita
            saida.append(os.path.join(proj, a["destino"]))
    if spec:
        base = os.path.join(proj, "spec")
        if os.path.isdir(base):
            for raiz, dirs, arqs in os.walk(base):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for f in sorted(arqs):
                    saida.append(os.path.join(raiz, f))
    return list(dict.fromkeys(saida))


def fazer_backup(proj, acoes, spec):
    """Tar com tudo que sai, antes de apagar. Devolve o caminho, "" quando não há nada, ou None
    quando o tar não pôde ser gravado — e aí nada é apagado.

    O backup pode levar a memória e o que o projeto tem de privado: a pasta nasce 0700 e o tgz,
    0600, desde o primeiro byte. Cada caminho entra sozinho (recursive=False): a pasta que sai está
    vazia depois das ações, e os arquivos dela já vêm pelas próprias ações."""
    caminhos = caminhos_que_saiem(proj, acoes, spec)
    configuracoes = [a for a in acoes if a["tipo"] == "desconfig"]
    if not caminhos and not configuracoes:
        return ""
    # o nome leva o projeto: dois projetos removidos no mesmo segundo não se sobrescrevem
    slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.basename(proj.rstrip(os.sep)))
    pasta = os.path.join(os.path.expanduser("~"), "backups-ia")
    destino = os.path.join(pasta, "prumo-remocao-%s-%s.tgz" % (slug, time.strftime("%Y%m%d-%H%M%S")))
    registro = None
    try:
        os.makedirs(pasta, mode=0o700, exist_ok=True)
        if configuracoes:
            # o core.hooksPath sai do .git/config; o backup registra o valor e o comando de volta, sem
            # copiar o .git/config inteiro, que pode ter credencial.
            with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8",
                                             prefix="prumo-remocao-", suffix=".txt") as f:
                registro = f.name
                for a in configuracoes:
                    f.write("%s = %s\n" % (a["chave"], a["valor"]))
                    f.write("Restaurar: git config %s %s\n" % (a["chave"], a["valor"]))
        fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)  # o arquivo que já existia mantém o modo dele no open
        with os.fdopen(fd, "wb") as bruto, tarfile.open(fileobj=bruto, mode="w:gz") as tar:
            for c in caminhos:
                if os.path.lexists(c):
                    if c.startswith(proj + os.sep):
                        nome = os.path.relpath(c, proj)
                    else:
                        nome = os.path.relpath(c, os.path.expanduser("~"))
                    tar.add(c, arcname=nome, recursive=False)
            if registro:
                tar.add(registro, arcname="prumo-remocao-config.txt")
    except (OSError, tarfile.TarError):
        return None
    finally:
        if registro:
            try:
                os.remove(registro)
            except OSError:
                pass
    return destino


def confirmar(mudancas):
    """A confirmação da remoção: Enter e qualquer coisa que não seja sim valem NÃO."""
    while True:
        sys.stderr.write("Remover o plano acima (%d mudança(s))? [s/N]: " % mudancas)
        sys.stderr.flush()
        bruto = sys.stdin.readline()
        if bruto == "":  # fim da entrada: vale como cancelar, e quem chama quebra a linha
            raise KeyboardInterrupt
        resposta = bruto.strip().lower()
        if resposta in ("", "n", "nao", "não"):
            return False
        if resposta in ("s", "sim"):
            return True
        sys.stderr.write("Responda s ou n.\n")


def no_fio():
    """A saída é um terminal: o remover corre no fio de prumo, como o instalar. Em pipe, como sempre."""
    return ui.em_terminal(sys.stdout)


def falha(msg, codigo, problema):
    """O erro e o caso do catálogo: no terminal, o caso no próprio erro; em pipe, a linha do roteiro."""
    caso = problemas.por_id(problema)
    if caso and ui.em_tty(sys.stderr):
        for linha in ui.bloco_erro(msg, caso.get("causa"), caso.get("resolver") or (), problemas.dica(problema),
                                   saida=sys.stderr):
            print(linha, file=sys.stderr)
        return codigo
    print(msg, file=sys.stderr)
    print("  roteiro: " + problemas.dica(problema), file=sys.stderr)
    return codigo


def cancelada():
    """Esc, Ctrl-C ou não na confirmação: nada saiu, e a pessoa fica sabendo."""
    if no_fio() and terminal.disponivel():
        print(ui.MARGEM + ui.fraco("■", sys.stderr, sys.stderr) + "  remoção cancelada: nada foi removido",
              file=sys.stderr)
    else:
        print(("" if terminal.disponivel() else "\n") + "remoção cancelada: nada foi removido", file=sys.stderr)


def cabecalho(proj, simulando):
    """No terminal, o topo do fio e o projeto conferido. Em pipe, uma linha com a versão e a operação,
    e o projeto."""
    print(ui.linha_de_abertura(versao.do_kit(KIT), "remoção"))
    if no_fio():
        print(ui.trilho())
        print(ui.passo_feito("Projeto conferido", ui.abreviar(proj)))
        if simulando:
            print(ui.trilho(ui.fraco("· simulação: nada é escrito")))
        return
    sufixo = "  (simulação: nada é escrito)" if simulando else ""
    print(ui.fraco("  projeto   " + proj + sufixo))


def aviso_de_reescrita(resultado):
    """A reescrita do settings.json vem antes de todo apaga, e a execução para na primeira falha: quando
    um apaga falha depois dela, o arquivo já está sem o que era do kit, e o que falta é rodar de novo."""
    if resultado.get("falhou") and any(t.startswith("reescreve ") for t in resultado["feito"]):
        return ("o settings.json já foi reescrito e o original está no backup; resolva o motivo e "
                "rode o remover de novo para apagar o que sobrou")
    return ""


def conclusao_no_fio(resultado, pend, backup):
    """O fim no fio: o que saiu e o que ficou na corda; o peso com o veredito, o backup e como voltar.
    A falha sai como o erro do catálogo, com o caso no próprio erro."""
    feitas = len(resultado["feito"])
    falhou = resultado.get("falhou") or []
    linha = ui.ok("✓") + " " + ui.plural(feitas, "mudança aplicada", "mudanças aplicadas") if feitas \
        else ui.ok("✓") + " nada a fazer: o kit já não estava lá"
    if resultado["pulado"]:
        linha += ui.fraco(" · %d já não estava%s lá" % (len(resultado["pulado"]),
                                                        "" if len(resultado["pulado"]) == 1 else "m"))
    print(ui.trilho(linha))
    if pend:
        print(ui.trilho())
        print(ui.trilho("Ficou no projeto"))
        for l in ui.pendencias(pend, largura=max(20, ui.largura() - ui.RECUO)):
            print(ui.trilho(l))
        dicas(pend)
    if falhou:
        pid = problemas.da_falha(falhou[0])
        caso = problemas.por_id(pid) or {}
        print(ui.trilho())
        if aviso_de_reescrita(resultado):
            print(ui.trilho(ui.aviso("! " + aviso_de_reescrita(resultado))))
        for l in ui.bloco_erro("%s: %s" % (falhou[0]["texto"], falhou[0]["motivo"]), caso.get("causa"),
                               caso.get("resolver") or (), problemas.dica(pid)):
            print(l)
        return
    print(ui.trilho())
    print(ui.peso(ui.destaque("Remoção concluída") + "  " + ui.fraco(
        "o backup guarda o que saiu" if backup else "nada precisou de backup")))
    recuo = " " * ui.RECUO
    if backup:
        print(recuo + "Backup em " + ui.curto(backup))
    print(recuo + "Para instalar de novo: " + ui.acento(problemas.comando(problemas.NPX + " instalar")))


def conclusao(resultado, pend, backup):
    """A caixa do fim: o que saiu, o que falhou, o que ficou pendente e onde está o backup."""
    if no_fio():
        conclusao_no_fio(resultado, pend, backup)
        return
    linhas = []
    feitas = len(resultado["feito"])
    falhou = resultado.get("falhou") or []
    if falhou:
        linhas.append(ui.ok("✓ %d mudança(s) aplicadas antes da falha" % feitas) if feitas
                      else ui.aviso("nada foi removido antes da falha"))
        linhas.append(ui.erro("✗ %s: %s" % (falhou[0]["texto"], falhou[0]["motivo"])))
        linhas.append("O que saiu fica fora. Resolva o motivo e rode de novo: o remover apaga o que sobrou.")
        if aviso_de_reescrita(resultado):
            linhas.append(ui.aviso("! " + aviso_de_reescrita(resultado)))
    else:
        linhas.append(ui.ok("✓ %d mudança(s) aplicadas" % feitas) if feitas
                      else ui.ok("✓ nada a fazer: o kit já não estava lá"))
    if resultado["pulado"]:
        linhas.append(ui.fraco("%d já não estavam lá" % len(resultado["pulado"])))
    if pend:
        linhas.append(ui.aviso("! %d pendência(s):" % len(pend)))
        linhas += [ui.aviso(l) for l in ui.pendencias(pend, largura=max(20, ui.largura() - 4))]
    else:
        linhas.append(ui.ok("✓ nada pendente"))
    if backup:
        linhas.append(ui.ok("✓ backup em " + ui.curto(backup)))
    linhas.append(ui.fraco(ui.PAGINA + " · MIT · " + ui.autor(KIT)))
    for linha in ui.caixa("Remoção interrompida" if falhou else "Remoção concluída", linhas):
        print(linha)
    if falhou:
        print("  roteiro: " + problemas.dica(problemas.da_falha(falhou[0])))
    if pend:
        dicas(pend)


def dicas(pend):
    """O roteiro de cada pendência que tem um problema catalogado."""
    ids = []
    for p in pend:
        pid = p.get("problema")  # o id vem de onde a pendência nasce
        if pid and pid not in ids:
            ids.append(pid)
    if not ids:
        return
    if no_fio():  # no fio, o roteiro vai na corda, em cinza
        print(ui.trilho(ui.fraco("roteiro: " + problemas.dica(ids[0] if len(ids) == 1 else None))))
        if len(ids) > 1:
            print(ui.trilho(ui.fraco("         ids: " + ", ".join(ids))))
        return
    print("  roteiro: " + problemas.dica(ids[0] if len(ids) == 1 else None))
    if len(ids) > 1:
        print("           ids: " + ", ".join(ids))


def fim_sem_remover(titulo, resumo, depois=""):
    """O peso no fim de quem não removeu nada (a simulação, o projeto já sem o kit); só no fio."""
    if not no_fio():
        return
    print(ui.trilho())
    print(ui.peso(ui.destaque(titulo) + "  " + ui.fraco(resumo)))
    if depois:
        print(" " * ui.RECUO + depois)


def mostrar_no_fio(acoes_l, pend, proj):
    """O plano na corda do fio: o que sai, agrupado por pasta, e o que fica, numerado."""
    print(ui.trilho())
    if acoes_l:
        print(ui.passo_feito("Plano", "o que sai do projeto"))
        for linha in ui.etapas([{"tipo": "plano", "rotulo": g["rotulo"], "valor": g["valor"]}
                                for g in remocao.resumo(proj, acoes_l)]):
            print(ui.trilho(linha))
    else:
        print(ui.passo_feito("Plano", "nada a fazer: o kit já não está no projeto"))
    if pend:
        print(ui.trilho())
        print(ui.trilho(ui.aviso("!") + " " + ui.plural(len(pend), "coisa fica", "coisas ficam") + " no projeto:"))
        for linha in ui.pendencias(pend, largura=max(20, ui.largura() - ui.RECUO)):
            print(ui.trilho(linha))


def mostrar(acoes_l, pend, proj):
    """O plano agrupado por pasta, em palavras de quem usa, e as pendências numeradas. A lista
    arquivo por arquivo fica no backup; na tela, ela empurrava a pergunta para longe do plano."""
    if no_fio():
        mostrar_no_fio(acoes_l, pend, proj)
        return
    if acoes_l:
        print("Plano")
        for linha in ui.etapas([{"tipo": "plano", "rotulo": g["rotulo"], "valor": g["valor"]}
                                for g in remocao.resumo(proj, acoes_l)]):
            print("  " + linha)
    else:
        print("nada a fazer")
    if pend:
        print(ui.aviso("! %d pendência(s):" % len(pend)))
        for linha in ui.pendencias(pend, largura=max(20, ui.largura() - 2)):
            print("  " + ui.aviso(linha))
    else:
        print(ui.ok("✓ nada pendente"))


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="prumo remover",
        description="Remove do projeto o que é do kit, com backup antes. O que você editou fica.")
    ap.add_argument("--projeto", default=".", metavar="DIR", help="pasta do projeto; padrão: a atual")
    ap.add_argument("--simular", action="store_true", help="não apaga nada nem grava backup")
    ap.add_argument("--sem-perguntas", action="store_true", help="não pede confirmação")
    ap.add_argument("--spec", action="store_true", help="apaga a pasta spec/ inteira, com backup")
    ap.add_argument("--memoria", action="store_true",
                    help="leva junto a memória do runtime (~/.claude/projects/...)")
    a = ap.parse_args(argv)

    manifesto = ler_manifesto()
    if manifesto is None:
        return falha("maquina.json do kit não lido em %s: confira se o kit está inteiro" % KIT, 1,
                     "kit-incompleto")

    proj = os.path.realpath(a.projeto)
    kit = os.path.realpath(KIT)
    if not os.path.isdir(proj):
        return falha("--projeto: a pasta %s não existe; crie-a ou aponte para o projeto" % a.projeto, 1,
                     "projeto-invalido")
    if os.path.commonpath([proj, kit]) == kit:
        return falha("--projeto não pode ser o kit nem uma pasta dentro dele; aponte para o projeto", 1,
                     "projeto-invalido")

    ctx = {"kit": kit, "proj": proj, "manifesto": manifesto,
           "respostas": {"valor": {"runtimes": None}}, "git": raiz_git(proj), "mem": caminho_mem(proj)}
    opcoes = {"spec": a.spec, "memoria": a.memoria}
    acoes_l, pend, contagem = remocao.planejar(ctx, opcoes)
    n_arquivos, n_pastas = contagem

    cabecalho(proj, a.simular)
    if a.simular:
        mostrar(acoes_l, pend, proj)
        dicas(pend)
        fim_sem_remover("Simulação", "nada foi removido",
                        "Para remover de verdade: " + ui.acento(problemas.comando(problemas.NPX + " remover")))
        return 0

    if n_arquivos == 0 and n_pastas == 0 and not acoes_l and not a.spec:
        mostrar([], pend, proj)
        dicas(pend)
        fim_sem_remover("Nada a remover", "o kit já não está no projeto")
        return 0

    # Terminal é stdin e stderr num TTY, como no instalar. NO_COLOR e TERM=dumb mudam a cor e o
    # seletor, não a existência do terminal: com TERM=dumb a confirmação sai em linha.
    tem_tty = ui.em_terminal(sys.stdin) and ui.em_terminal(sys.stderr)
    if not tem_tty and not a.sem_perguntas:
        return falha("sem terminal para confirmar: passe --sem-perguntas para remover sem pedir", 2,
                     "remover-sem-terminal")
    if tem_tty and not a.sem_perguntas:
        mostrar(acoes_l, pend, proj)
        try:
            if terminal.disponivel():
                seguir = terminal.confirmar("Remover o plano acima (%s)?" % ui.plural(len(acoes_l), "mudança"),
                                            padrao=False)
            else:
                seguir = confirmar(len(acoes_l))
            if not seguir:
                cancelada()
                return 0
        except KeyboardInterrupt:  # Esc ou Ctrl-C na confirmação: a pessoa fica sabendo que nada saiu
            cancelada()
            return 130

    backup = fazer_backup(proj, acoes_l, a.spec)
    if backup is None:
        return falha("o backup não pôde ser gravado em ~/backups-ia: nada foi apagado", 1, "remover-backup")

    if no_fio():
        print(ui.trilho())
        print(ui.passo_ativo("Removendo"))
    if backup:  # antes de apagar: se algo parar no meio, o caminho do backup já está na tela
        print(ui.trilho(ui.ok("✓") + " backup em " + ui.curto(backup)) if no_fio()
              else ui.ok("✓ backup em " + ui.curto(backup)))
        sys.stdout.flush()
    resultado = acoes.executar(acoes_l, proj)
    if resultado.get("interrompido"):
        print("remover: interrompido com %d mudança(s) aplicadas; o backup está em %s"
              % (len(resultado["feito"]), backup or "(nada a guardar)"), file=sys.stderr)
        return 130
    spec = os.path.join(proj, "spec")
    if a.spec and not resultado["falhou"] and os.path.isdir(spec):
        try:
            shutil.rmtree(spec)
        except OSError as e:
            resultado["falhou"].append({"acao": {"tipo": "apaga", "destino": "spec"}, "texto": "apaga spec/",
                                        "erro": e, "motivo": acoes.motivo(e)})
    conclusao(resultado, pend, backup)
    return 1 if resultado["falhou"] else 0


if __name__ == "__main__":
    sys.exit(main())
