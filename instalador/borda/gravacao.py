"""Gravação de texto de modo atômico: grava num vizinho e troca pelo arquivo, para uma falha no meio da
escrita nunca deixar o original pela metade.

O destino é o alvo do link simbólico, e o link continua link. O arquivo que já existe mantém o modo e o
dono; o que é novo sai com o modo que o open('w') daria (0o666 menos a umask). Com uma falha, o
temporário some e o original fica como estava.
"""
import errno
import os
import tempfile


def _modo_novo():
    mascara = os.umask(0)  # ler a umask exige trocá-la; volta na hora
    os.umask(mascara)
    return 0o666 & ~mascara


def _dono(temporario, st):
    try:
        os.chown(temporario, st.st_uid, st.st_gid)  # o que o open('w') mantinha; sem permissão, fica como está
    except OSError:
        pass


def gravar_texto(caminho, texto, newline=None):
    """Grava `texto` em `caminho`, em utf-8. `newline` é o do open: None traduz a quebra da plataforma,
    "" deixa a quebra como está."""
    alvo = os.path.realpath(caminho)  # o open('w') segue o link: a troca vai ao alvo
    try:
        st = os.stat(alvo)
    except FileNotFoundError:
        st = None
    if st is not None and not os.access(alvo, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), caminho)  # o open('w') recusava
    temporario = None
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", newline=newline,
                                         dir=os.path.dirname(alvo), prefix=".prumo-", suffix=".tmp") as f:
            temporario = f.name
            f.write(texto)
        os.chmod(temporario, st.st_mode & 0o7777 if st is not None else _modo_novo())
        if st is not None:
            _dono(temporario, st)
        os.replace(temporario, alvo)
    except BaseException:
        if temporario and os.path.lexists(temporario):
            os.remove(temporario)
        raise
