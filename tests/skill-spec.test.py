#!/usr/bin/env python3
"""A skill spec revisa por cláusula e manda o prompt da sessão citar a fonte (AC-604, D4 e D6 de 041226-4).

Prova, um caso por exigência, que a skill aponta o prompt pronto da revisão por cláusula, para o
`pleno`, com teto de turnos e formato fixo, e que o prompt pronto pede o teste que prova a cláusula e a
borda que ele não exercita, com arquivo:linha. Prova também que a skill manda o prompt da sessão citar a
fonte por arquivo:linha, sem colar o texto, e conferir com `grep` o nome citado. Cada checagem roda
também sobre um texto sem a exigência, e tem de reprovar: é o que faz o caso poder falhar.
"""
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def ler(rel):
    """O arquivo pelo caminho a partir da raiz do kit, ou vazio se não existe."""
    caminho = os.path.join(RAIZ, rel)
    if not os.path.isfile(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return f.read()


SKILL = ler("pecas/spec/SKILL.md")
TEMPLATE = ler("pecas/spec/templates/revisao-fechamento.md")


def secao(texto, titulo):
    """Da linha do título (### ...) até o próximo título de mesmo nível ou acima."""
    m = re.search(r"^(#{1,3}) " + re.escape(titulo) + r"\s*$(.*?)(?=^#{1,3} |^---$|\Z)", texto, re.S | re.M)
    return m.group(2) if m else ""


REVISAO = secao(SKILL, "O passo de revisão")

# A pasta do projeto onde a skill diz que o prompt mora (a da feature.md); o template do kit é a origem.
CAMINHO_PROMPT = "revisao-fechamento.md"


def revisao_aponta_o_prompt(texto):
    """A seção aponta o prompt pronto, por cláusula, para o `pleno`, com teto de turnos, sem segunda opinião."""
    return (CAMINHO_PROMPT in texto
            and re.search(r"cláusula", texto) is not None
            and re.search(r"`pleno`", texto) is not None
            and re.search(r"teto de \d+ turnos", texto) is not None
            and re.search(r"segunda opinião", texto) is not None)


def revisao_nao_chama_o_review(texto):
    """O pleno é quem revisa: a seção não manda chamar o agente `review` para o fechamento."""
    return re.search(r"chamar o agente `review` para (?:o fechamento|a revisão por cláusula)", texto) is None


def prompt_pede_teste_e_borda(texto):
    """O prompt pronto pede o teste que prova a cláusula, a borda que ele não exercita, com arquivo:linha."""
    return (re.search(r"teste que (?:a )?prova", texto) is not None
            and re.search(r"borda que (?:ele )?não exercita", texto) is not None
            and "arquivo:linha" in texto)


def prompt_tem_teto_e_formato(texto):
    """O prompt pronto traz o teto de turnos e o formato fixo do retorno."""
    return (re.search(r"teto de \d+ turnos", texto) is not None
            and re.search(r"formato fixo", texto) is not None
            and re.search(r"até 15 linhas", texto) is not None)


def skill_manda_citar_a_fonte(texto):
    """A skill manda o prompt da sessão citar a fonte por arquivo:linha, sem colar o texto, e conferir com `grep`."""
    for linha in texto.splitlines():
        if ("arquivo:linha" in linha and "grep" in linha
                and re.search(r"sem colar", linha) is not None
                and re.search(r"prompt da sessão", linha) is not None):
            return True
    return False


# --- a revisão: o prompt pronto, para o pleno, com teto
conferir("revisão: o passo existe na skill", REVISAO != "")
conferir("revisão: aponta o prompt pronto por cláusula, para o `pleno`, com teto de turnos e sem segunda opinião",
         revisao_aponta_o_prompt(REVISAO))
conferir("revisão: não manda chamar o agente `review` no fechamento", revisao_nao_chama_o_review(REVISAO))
conferir("revisão: o prompt pronto existe como modelo do kit", TEMPLATE != "")
conferir("revisão: o prompt pede o teste que prova a cláusula e a borda que ele não exercita, com arquivo:linha",
         prompt_pede_teste_e_borda(TEMPLATE))
conferir("revisão: o prompt traz o teto de turnos e o formato fixo", prompt_tem_teto_e_formato(TEMPLATE))
conferir("revisão: o teto do prompt é o mesmo que a skill cita",
         bool(re.search(r"teto de (\d+) turnos", REVISAO)) and bool(re.search(r"teto de (\d+) turnos", TEMPLATE))
         and re.search(r"teto de (\d+) turnos", REVISAO).group(1) == re.search(r"teto de (\d+) turnos", TEMPLATE).group(1))

# --- a fonte: o prompt da sessão cita arquivo:linha e confere o nome com grep
conferir("fonte: a skill manda o prompt da sessão citar arquivo:linha, sem colar texto, e conferir o nome com `grep`",
         skill_manda_citar_a_fonte(SKILL))

# --- o caso pode falhar: a mesma checagem sobre o texto sem a exigência reprova
conferir("mutação: sem o arquivo do prompt, a revisão não aponta nada",
         not revisao_aponta_o_prompt(REVISAO.replace(CAMINHO_PROMPT, "")))
conferir("mutação: sem o `pleno`, a revisão não aponta o agente",
         not revisao_aponta_o_prompt(REVISAO.replace("`pleno`", "o agente")))
conferir("mutação: sem o teto, a revisão não aponta o limite",
         not revisao_aponta_o_prompt(re.sub(r"teto de \d+ turnos", "sem limite", REVISAO)))
conferir("mutação: sem a segunda opinião negada, a revisão não aponta a decisão",
         not revisao_aponta_o_prompt(REVISAO.replace("segunda opinião", "outro")))
conferir("mutação: chamar o `review` no fechamento é reprovado",
         not revisao_nao_chama_o_review(REVISAO + "\nchamar o agente `review` para o fechamento\n"))
conferir("mutação: sem a borda, o prompt não pede o que falta",
         not prompt_pede_teste_e_borda(re.sub(r"borda que (ele )?não exercita", "", TEMPLATE)))
conferir("mutação: sem arquivo:linha, o prompt não pede a localização",
         not prompt_pede_teste_e_borda(TEMPLATE.replace("arquivo:linha", "")))
conferir("mutação: sem o formato fixo, o prompt não traz o formato",
         not prompt_tem_teto_e_formato(TEMPLATE.replace("formato fixo", "livre")))
conferir("mutação: sem o teto, o prompt não traz o limite",
         not prompt_tem_teto_e_formato(re.sub(r"teto de \d+ turnos", "", TEMPLATE)))
conferir("mutação: sem o `grep`, a skill não manda conferir o nome",
         not skill_manda_citar_a_fonte(SKILL.replace("grep", "olhar")))
conferir("mutação: sem o `sem colar`, a skill não proíbe colar o texto",
         not skill_manda_citar_a_fonte(SKILL.replace("sem colar", "colando")))

if falhas:
    print(f"\n{len(falhas)} falha(s)")
    sys.exit(1)
print("\nskill spec: revisão por cláusula e fonte citada, ok")
