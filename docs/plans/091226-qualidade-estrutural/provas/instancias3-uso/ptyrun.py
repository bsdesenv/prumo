import os, pty, re, select, time, fcntl, termios, struct, signal

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[()][A-Z0-9]")


def limpo(b):
    t = ANSI.sub("", b.decode("utf-8", "replace")).replace("\r\n", "\n").replace("\r", "\n")
    return t


def ptyrun(cmd, cwd, env, passos, timeout=120):
    """Roda cmd com um terminal de verdade (pty da stdlib) em stdin, stdout e stderr. passos: lista de
    (texto_a_esperar, bytes_a_enviar); o texto e procurado so no que chegou depois do passo anterior.
    Devolve (rc, transcricao_limpa, tela_nao_apareceu): rc 'TRAVOU' se estourar o prazo."""
    env = dict(env, TERM="xterm", COLUMNS="100", LINES="40")
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        os.execvpe(cmd[0], cmd, env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 100, 0, 0))
    buf, ini, i = b"", 0, 0
    limite = time.time() + timeout
    faltou = None
    while time.time() < limite:
        pr, _, _ = select.select([fd], [], [], 0.2)
        if pr:
            try:
                d = os.read(fd, 65536)
            except OSError:
                break
            if not d:
                break
            buf += d
        if i < len(passos) and passos[i][0] in limpo(buf[ini:]):
            time.sleep(0.3)
            os.write(fd, passos[i][1])
            ini = len(buf)
            i += 1
    else:
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
        return "TRAVOU(timeout %ds)" % timeout, limpo(buf), passos[i][0] if i < len(passos) else None
    _, st = os.waitpid(pid, 0)
    rc = os.waitstatus_to_exitcode(st) if hasattr(os, "waitstatus_to_exitcode") else (st >> 8)
    if i < len(passos):
        faltou = passos[i][0]
    return rc, limpo(buf), faltou
