"""A porta do envio do ambiente à parte para o portão dos planos do projeto (spec/_fontes/frentes.sh planos): plano em
execução com erro novo não vai ao servidor. A regra mora no projeto; aqui só se chama e se diz o que ela respondeu."""
import os
import subprocess

from instalador.ambiente.contrato import _ambiente_limpo

PRAZO = 60  # segundos: conferir 80 planos, antes e depois, leva uns 16


def recusou(projeto, base, head):
    """O portão do projeto, de `base` a `head`. True quando ele sai 1, com o que ele disse na tela: a recusa, ou o
    projeto sem o verificar-plano.sh, com a frase que manda atualizar o prumo. Sem nada no servidor (`base`) ou sem o
    planos.sh instalado, não há o que conferir; sem resposta no prazo, ou com outra saída, o envio segue com aviso."""
    fontes = os.path.join(projeto, "spec", "_fontes")
    if not base or not os.path.isfile(os.path.join(fontes, "frentes", "planos.sh")):
        return False
    try:
        r = subprocess.run(["sh", os.path.join(fontes, "frentes.sh"), "planos", "--ambiente", base, head], cwd=projeto,
                           env=_ambiente_limpo(), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=PRAZO, check=False)
    except (OSError, subprocess.TimeoutExpired):
        r = None
    if r and r.returncode == 1:
        print("recusado: " + r.stderr.strip())
        return True
    if not r or r.returncode:
        print("os planos não foram conferidos: o portão do projeto não respondeu. O envio segue.")
    return False
