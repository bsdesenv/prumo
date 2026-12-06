#!/usr/bin/env python3
"""Harness do lançador da trava-frente: prova os dois ramos sem o miolo e o repasse com ele.

Uso:  python3 pecas/claude/hooks/prumo_frente/lancador.test.py   (de qualquer diretório)

Cada caso copia o lançador para uma pasta temporária com a forma do lugar onde ele mora:
pecas/claude/hooks no kit, .claude/hooks num projeto instalado. Sem o regra.py, o kit cala (saída 0,
stdout e stderr vazios) e o projeto barra (saída 2, com o comando que reinstala). Com um regra.py de
mentira, o lançador repassa 0 e 2 com a entrada e a saída, e barra qualquer outra saída.
"""

import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
LANCADOR = os.path.join(os.path.dirname(AQUI), "trava-frente.py")
# A regra de mentira: ecoa a entrada e sai conforme a palavra que ela traz.
REGRA_DE_MENTIRA = (
    "import sys\n"
    "s = sys.stdin.read()\n"
    "sys.stdout.write(s)\n"
    "sys.exit(2 if 'barra' in s else (0 if 'passa' in s else 1))\n"
)
casos = []


def conferir(nome, condicao):
    casos.append((nome, bool(condicao)))


def rodar(hooks, entrada="", regra=None):
    """Monta hooks/ com o lançador e a pasta prumo_frente (e regra.py, se dado) e roda o lançador."""
    pacote = os.path.join(hooks, "prumo_frente")
    os.makedirs(pacote, exist_ok=True)
    shutil.copy(LANCADOR, os.path.join(hooks, "trava-frente.py"))
    shutil.copy(os.path.join(AQUI, "__init__.py"), os.path.join(pacote, "__init__.py"))
    if regra is not None:
        with open(os.path.join(pacote, "regra.py"), "w", encoding="utf-8") as f:
            f.write(regra)
    p = subprocess.run([sys.executable, os.path.join(hooks, "trava-frente.py")],
                       input=entrada, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


with tempfile.TemporaryDirectory() as tmp:
    kit = os.path.join(tmp, "kit", "pecas", "claude", "hooks")
    projeto = os.path.join(tmp, "projeto", ".claude", "hooks")

    codigo, out, err = rodar(kit, entrada='{"tool_name": "Edit"}')
    conferir("sem-miolo-no-kit-passa-em-silencio", codigo == 0 and out == "" and err == "")

    codigo, out, err = rodar(projeto, entrada='{"tool_name": "Edit"}')
    conferir("sem-miolo-no-projeto-barra", codigo == 2 and out == ""
             and "npx @bsdesenv/prumo instalar" in err)

    codigo, out, err = rodar(os.path.join(tmp, "com-miolo-1", ".claude", "hooks"), "passa", REGRA_DE_MENTIRA)
    conferir("miolo-que-sai-0-repassa-0-e-a-saida", codigo == 0 and out == "passa" and err == "")

    codigo, out, err = rodar(os.path.join(tmp, "com-miolo-2", ".claude", "hooks"), "barra", REGRA_DE_MENTIRA)
    conferir("miolo-que-sai-2-repassa-2-e-a-saida", codigo == 2 and out == "barra")

    codigo, out, err = rodar(os.path.join(tmp, "com-miolo-3", ".claude", "hooks"), "outra", REGRA_DE_MENTIRA)
    conferir("miolo-que-sai-1-vira-2", codigo == 2 and "só repassa 0 ou 2" in err)

falhas = [nome for nome, ok in casos if not ok]
for nome in falhas:
    print(f"  falhou: {nome}")
print(f"lancador: {len(casos) - len(falhas)} passaram, {len(falhas)} falharam")
sys.exit(1 if falhas else 0)
