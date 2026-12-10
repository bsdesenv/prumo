#!/usr/bin/env python3
"""Harness das faixas: o aviso de contexto (pecas/claude/hooks/aviso-contexto.py) e a barra de status
(pecas/claude/statusline.py) têm cada um a sua cópia de faixas(), e as duas mudam juntas.

Compara as duas pelo AST, sem executar nenhum dos scripts, e prova que a comparação reprova quando uma
muda sozinha, numa cópia temporária fora do repo. Esta última checagem existe para a comparação poder falhar.
"""
import ast
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
HOOK = os.path.join(RAIZ, "pecas", "claude", "hooks", "aviso-contexto.py")
STATUSLINE = os.path.join(RAIZ, "pecas", "claude", "statusline.py")

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def faixas_de(caminho):
    """O corpo de faixas() como árvore normalizada (ast.dump, sem linha nem coluna; o ast.unparse não
    existe no Python 3.8, que o kit suporta): comentário e formatação não entram.
    None quando o arquivo não define exatamente uma faixas() no nível do módulo."""
    with open(caminho, encoding="utf-8") as f:
        arvore = ast.parse(f.read(), filename=caminho)
    definicoes = [no for no in arvore.body if isinstance(no, ast.FunctionDef) and no.name == "faixas"]
    if len(definicoes) != 1:
        return None
    return "\n".join(ast.dump(no) for no in definicoes[0].body)


def comparar(caminho_a, caminho_b):
    """True quando as faixas() dos dois arquivos são o mesmo código. Sem a função em um deles, reprova."""
    a = faixas_de(caminho_a)
    b = faixas_de(caminho_b)
    return a is not None and a == b


def trocar_em_copia(origem, destino, de, para):
    """Grava em destino a cópia de origem com o trecho `de` trocado por `para`. False se o trecho não
    existir exatamente uma vez: o teste não pode passar em vácuo por trecho que não achou."""
    with open(origem, encoding="utf-8") as f:
        texto = f.read()
    if texto.count(de) != 1:
        return False
    with open(destino, "w", encoding="utf-8") as f:
        f.write(texto.replace(de, para))
    return True


conferir("as faixas do aviso de contexto e da barra de status são o mesmo código", comparar(HOOK, STATUSLINE))

with tempfile.TemporaryDirectory(prefix="faixas-") as pasta:
    copia_hook = os.path.join(pasta, "aviso-contexto.py")
    copia_status = os.path.join(pasta, "statusline.py")
    shutil.copyfile(HOOK, copia_hook)
    shutil.copyfile(STATUSLINE, copia_status)
    conferir("controle: as cópias intactas na pasta temporária batem", comparar(copia_hook, copia_status))

    # Prova A: muda só o limiar padrão do aviso de contexto.
    mudado_hook = os.path.join(pasta, "aviso-contexto-mudado.py")
    trocou = trocar_em_copia(HOOK, mudado_hook, "return 150_000, 300_000", "return 150_000, 310_000")
    conferir("prova A: o trecho a mudar existe no aviso de contexto", trocou)
    conferir("prova A: mudar só o aviso reprova a comparação", trocou and not comparar(mudado_hook, STATUSLINE))

    # Prova B: muda só a fórmula com janela de auto-compact na barra de status.
    mudado_status = os.path.join(pasta, "statusline-mudado.py")
    trocou = trocar_em_copia(STATUSLINE, mudado_status, "janela * 80 // 100", "janela * 75 // 100")
    conferir("prova B: o trecho a mudar existe na barra de status", trocou)
    conferir("prova B: mudar só a barra reprova a comparação", trocou and not comparar(HOOK, mudado_status))

print(f"faixas: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
