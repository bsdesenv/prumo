import os, pty, sys, time, select, json
# uso: drv.py LOG RESPOSTAS_JSON -- cmd...
log_path = sys.argv[1]
respostas = json.loads(sys.argv[2])  # lista de strings enviadas a cada pausa de prompt (fila)
cmd = sys.argv[3:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
out = b""
log = open(log_path, "wb")
fila = list(respostas)
idle_limit = 2.0
while True:
    r, _, _ = select.select([fd], [], [], idle_limit)
    if r:
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        log.write(data); log.flush()
        out += data
    else:
        # pausa: provavelmente aguardando resposta
        if fila:
            resp = fila.pop(0)
            log.write(("\n<<<ENVIO:" + repr(resp) + ">>>\n").encode()); log.flush()
            os.write(fd, (resp + "\r").encode())
        else:
            os.write(fd, b"\r")
            log.write(b"\n<<<ENVIO:Enter (fila vazia)>>>\n"); log.flush()
            # evita loop infinito
            ocioso = globals().get("ocioso", 0) + 1
            globals()["ocioso"] = ocioso
            if ocioso > 15:
                break
_, status = os.waitpid(pid, 0)
log.write(("\n<<<FIM codigo=%s>>>\n" % (os.waitstatus_to_exitcode(status))).encode())
log.close()
print("codigo", os.waitstatus_to_exitcode(status))
