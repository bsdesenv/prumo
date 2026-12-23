"""Um comando do ambiente por vez em cada git-dir.

A vez é um flock num arquivo em prumo/: o sistema a solta quando o processo morre, então não sobra trava velha.
"""

import contextlib
import fcntl
import os
import time

from instalador.ambiente import sobreposto as S
from instalador.ambiente import varredura as V

ARQ = "prumo/vez"
AVISA_APOS, DESISTE_APOS = 2, 30
SEM_SINAL = 5  # o dono da vez num passo longo renova a hora do arquivo a cada V.BATIDA
_minhas = set()


def _esperar(arquivo, caminho):
    """Espera a vez; devolve True quando outro comando a tinha."""
    inicio, avisou, esperou, disse = time.monotonic(), False, False, 0
    while True:
        try:
            fcntl.flock(arquivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return esperou
        except BlockingIOError:
            esperou = True
            passou = time.monotonic() - inicio
        except OSError as erro:  # o sistema de arquivos não sabe travar (rede, por exemplo)
            print(f"aviso: esta pasta não deixa travar o ambiente ({erro.strerror}). Sigo sem a trava: não rode dois "
                  "comandos do ambiente ao mesmo tempo aqui.", flush=True)
            return esperou
        if passou >= DESISTE_APOS:
            arquivo.seek(0)
            dono = arquivo.read().strip()
            quem = f" (processo {dono})" if dono.isdigit() else ""
            if time.time() - os.path.getmtime(caminho) < SEM_SINAL:
                if passou - disse >= DESISTE_APOS:
                    print(f"O outro comando{quem} segue trabalhando. Continuo esperando...", flush=True)
                    disse = passou
                time.sleep(0.1)
                continue
            raise S.ErroSobreposto(f"outro comando do ambiente{quem} ainda está trabalhando nesta pasta, e não mexi em "
                                   "nada. Tente de novo daqui a pouco.")
        if passou >= AVISA_APOS and not avisou:
            print("Outro comando do ambiente está terminando nesta pasta. Esperando...", flush=True)
            avisou = True
        time.sleep(0.1)


@contextlib.contextmanager
def vez(gitdir, projeto):
    """Segura a vez do git-dir enquanto o comando roda, e diz se teve de esperar por outro; o mesmo processo entra de
    novo sem esperar."""
    caminho = os.path.realpath(os.path.join(gitdir, ARQ))
    if caminho in _minhas:
        yield False
        return
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "a+", encoding="ascii", errors="replace") as arquivo:
        esperou = _esperar(arquivo, caminho)
        arquivo.truncate(0)
        arquivo.write(f"{os.getpid()}\n")
        arquivo.flush()
        _minhas.add(caminho)
        V.SINAIS.add(caminho)
        try:
            S.garantir_bytes(gitdir, projeto)
            S.completar_regra(gitdir)
            yield esperou
        finally:
            _minhas.discard(caminho)
            V.SINAIS.discard(caminho)
