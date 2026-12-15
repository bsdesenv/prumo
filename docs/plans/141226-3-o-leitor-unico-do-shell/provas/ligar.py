#!/usr/bin/env python3
"""Liga o leitor num clone do kit, como as tarefas do plano ligam: so soma, e nenhuma linha que decide sai.
Uso: ligar.py <raiz do clone> <leitor.py>"""
import os
import shutil
import sys

RAIZ, LEITOR = sys.argv[1], sys.argv[2]
H = os.path.join(RAIZ, "pecas/claude/hooks")
shutil.copy2(LEITOR, os.path.join(H, "leitor_shell.py"))


def editar(rel, *trocas):
    p = os.path.join(RAIZ, rel)
    s = open(p, encoding="utf-8").read()
    for a, b in trocas:
        assert s.count(a) == 1, (rel, s.count(a), a[:80])
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)


# ---- a trava: o leitor roda uma vez, e as regras conferem tambem as linhas dele
IMPORTA = '''sys.dont_write_bytecode = True
    sys.path.insert(0, os.environ["HOOKS"])
    from leitor_shell import eventos
'''
editar("pecas/claude/hooks/safety-net.sh", ('''# Desembrulha bash -c / sh -c / eval pra analisar o comando real escondido dentro,
''', '''# O que o shell rodaria, uma linha por comando, pelo leitor unico (leitor_shell.py, ao lado). As regras abaixo conferem
# o texto escrito, como sempre, e estas linhas tambem. O que o leitor nao entende nao passa.
CANONICO="$(printf '%s' "$CMD" | python3 -B "$HOOKS/leitor_shell.py" 2>/dev/null)"
case $? in
    0) ;;
    3) block "a trava nao leu este comando ($CANONICO): escreva-o em partes mais simples, ou grave-o num script com o Write e rode o script" ;;
    *) block "o leitor de shell da trava nao rodou (leitor_shell.py): rode npx @bsdesenv/prumo instalar" ;;
esac
CANONICO="$(printf '%s' "$CANONICO" | tr '[:upper:]' '[:lower:]')"

# Desembrulha bash -c / sh -c / eval pra analisar o comando real escondido dentro,
'''), ('''RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
''', '''RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
HOOKS="$(cd "$(dirname "$0")" && pwd)"
'''), ('''check() {
    acha "$1" && block "$2"
}
''', '''check() {
    acha "$1" && block "$2"
}
[ -z "$CANONICO" ] || ANALISADO_LOWER="$ANALISADO_LOWER"$'\\n'"$CANONICO"
'''), ('''# ============================================
# 1. WHITELIST''', '''# O --force-with-lease libera o push em que esta, e nao outro push do mesmo texto: sem ele, a linha nao pode ter force.
# O +ref forca sem a opcao, e o :ref apaga o branch remoto.
if printf '%s' "$CANONICO" | sed 's/--force-with-lease[^[:space:]]*//g;s/--force-if-includes//g' \\
    | grep -qE '(^|[[:space:]])git[[:space:]]+([^[:space:]]+[[:space:]]+)*push[[:space:]]+([^[:space:]]+[[:space:]]+)*(--force|-[a-z]*f[a-z]*)([[:space:]]|$)'; then
    block "git push --force/-f - sobrescreve historico remoto"
fi
if printf '%s' "$CANONICO" | grep -qE '(^|[[:space:]])git[[:space:]]+([^[:space:]]+[[:space:]]+)*push[[:space:]]+([^[:space:]]+[[:space:]]+)*[+:][^[:space:]]'; then
    block "git push com +ref ou :ref - forca ou apaga o branch remoto"
fi

# ============================================
# 1. WHITELIST'''), ('''    segmentos.append((palavras, entradas))
    lidos, buscas, greps = [], [], []
    for palavras, entradas in segmentos:
''', '''    segmentos.append((palavras, entradas))
    return lidos_dos_segmentos(segmentos, cwd)

def lidos_pelo_leitor(eventos, cwd):
    # O mesmo exame sobre os comandos que o leitor unico viu; parentese guarda e devolve o diretorio.
    return lidos_dos_segmentos([(c.atribuicoes + c.palavras, c.entradas) if t == "cmd" else t for t, c in eventos], cwd)

def lidos_dos_segmentos(segmentos, cwd):
    lidos, buscas, greps, pilha = [], [], [], []
    for segmento in segmentos:
        if segmento == "(":
            pilha.append(cwd)
            continue
        if segmento == ")":
            cwd = pilha.pop() if pilha else cwd
            continue
        palavras, entradas = segmento
'''), ('''    alvos, buscas, greps = lidos_pelo_bash(analisado, cwd)
''', '''    ''' + IMPORTA + '''    achados = lidos_pelo_bash(analisado, cwd), lidos_pelo_leitor(eventos(entrada.get("command") or ""), cwd)
    alvos, buscas, greps = (a + b for a, b in zip(*achados))
'''), ('''def conferir_bash(comando, sessao):
    if not re.search(r"git|gh|prumo", comando, re.I):
        return None
    est = analisa(comando, sessao)
''', '''def analisa_lidos(eventos, sessao):
    # O mesmo exame sobre os comandos que o leitor unico viu.
    est = {"cwd": sessao, "pilha": [], "dirs": [], "palavras": [], "git": [], "gh": []}
    dentro = []
    for tipo, c in eventos:
        if tipo == "(":
            dentro.append(est["cwd"])
        elif tipo == ")":
            est["cwd"] = dentro.pop() if dentro else est["cwd"]
        else:
            processa(c.atribuicoes + c.palavras, est)
    return est

def conferir_bash(comando, sessao):
    if not re.search(r"git|gh|prumo", comando, re.I):
        return None
    ''' + IMPORTA + '''    return (motivo_do_estado(analisa(comando, sessao), sessao)
            or motivo_do_estado(analisa_lidos(eventos(entrada.get("command") or ""), sessao), sessao))

def motivo_do_estado(est, sessao):
'''), ('''RAIZ="$RAIZ" SETTINGS="$SETTINGS" python3 -c "$JUIZ_INTOCAVEL"''',
       '''RAIZ="$RAIZ" HOOKS="$HOOKS" SETTINGS="$SETTINGS" python3 -c "$JUIZ_INTOCAVEL"'''),
    ('''RAIZ="$RAIZ" python3 -c "$JUIZ_KIT"''', '''RAIZ="$RAIZ" HOOKS="$HOOKS" python3 -c "$JUIZ_KIT"'''))

# ---- a trava-escrita: o exame de sempre, e depois o mesmo sobre a forma simples. Sem o leitor ao lado (o grupo safety-net
# editado no projeto), fica o exame de sempre, e a trava antiga nao barra o que nao le: nada regride
editar("pecas/claude/hooks/trava-escrita.py", ('''    from prumo_frente.descascar import nucleo
''', '''    from prumo_frente.descascar import nucleo
'''), ('''    except ValueError:  # aspas sem fim e afins: o comando passa, e quem roda é o shell
        return 0
''', '''    except ValueError:  # o exame de sempre não leu: vale o do leitor, abaixo
        achado = None
    if not achado:
        try:
            from leitor_shell import NaoLi, limpo
            achado = escrita(limpo(comando), cwd, raiz)
        except ImportError:  # o leitor não chegou: o exame de sempre, como antes
            pass
        except (NaoLi, ValueError):  # o que o leitor não lê o safety-net já barra, na mesma chamada
            achado = None
'''))

# ---- quem copia o hook sozinho leva o leitor junto
editar("pecas/claude/hooks/safety-net.test.sh",
       ('''cp "$HOOK" "$CONF_DIR/safety-net.sh"
''', '''cp "$HOOK" "$CONF_DIR/safety-net.sh"; cp "$DIR/leitor_shell.py" "$CONF_DIR/"
'''), ('''cp "$HOOK" "$RAIZ2/$HOOK_REL/safety-net.sh"
''', '''cp "$HOOK" "$RAIZ2/$HOOK_REL/safety-net.sh"; cp "$DIR/leitor_shell.py" "$RAIZ2/$HOOK_REL/"
'''), ('''cp "$HOOK" "$SEMLISTA/$HOOK_REL/safety-net.sh"
''', '''cp "$HOOK" "$SEMLISTA/$HOOK_REL/safety-net.sh"; cp "$DIR/leitor_shell.py" "$SEMLISTA/$HOOK_REL/"
'''), ('''cp "$HOOK" "$RR/pecas/claude/hooks/safety-net.sh"
''', '''cp "$HOOK" "$RR/pecas/claude/hooks/safety-net.sh"; cp "$DIR/leitor_shell.py" "$RR/pecas/claude/hooks/"
'''))
editar("pecas/claude/hooks/aviso-travas.test.py", ('''    shutil.copy2(os.path.join(ORIGEM, "safety-net.sh"), hooks)
''', '''    shutil.copy2(os.path.join(ORIGEM, "safety-net.sh"), hooks)
    shutil.copy2(os.path.join(ORIGEM, "leitor_shell.py"), hooks)
'''))
p = os.path.join(RAIZ, "pecas/opencode/plugins/safety-net.test.mjs")
s = open(p, encoding="utf-8").read()
for pasta in ("SEMLISTA", "dir", "DUAS_LINHAS"):
    a = f'''copyFileSync(join(HOOKS, "safety-net.sh"), join({pasta}, ".claude", "hooks", "safety-net.sh"))\n'''
    assert s.count(a) == 1, pasta
    s = s.replace(a, a + f'''copyFileSync(join(HOOKS, "leitor_shell.py"), join({pasta}, ".claude", "hooks", "leitor_shell.py"))\n''')
open(p, "w", encoding="utf-8").write(s)
editar("tests/safety-net-sobras.test.sh", ('''for f in safety-net.sh safety-net.test.sh safety-net.fixtures.txt; do''',
                                           '''for f in safety-net.sh leitor_shell.py safety-net.test.sh safety-net.fixtures.txt; do'''))

# ---- o manifesto: no grupo da trava, com o sinal do plugin, para chegar e ficar junto com ela
editar("maquina.json", ('''   "origem": "pecas/claude/hooks/safety-net.sh",
   "destino": ".claude/hooks/safety-net.sh",
   "sinal": "runtime",
   "grupo": "safety-net",
   "core": true,
   "trava": true
  },
''', '''   "origem": "pecas/claude/hooks/safety-net.sh",
   "destino": ".claude/hooks/safety-net.sh",
   "sinal": "runtime",
   "grupo": "safety-net",
   "core": true,
   "trava": true
  },
  {
   "origem": "pecas/claude/hooks/leitor_shell.py",
   "destino": ".claude/hooks/leitor_shell.py",
   "sinal": "runtime",
   "grupo": "safety-net",
   "core": true
  },
'''))
editar("tests/manifesto.test.py", ('''RUNTIME = {"pecas/claude/hooks/safety-net.sh", ''', '''RUNTIME = {"pecas/claude/hooks/safety-net.sh", "pecas/claude/hooks/leitor_shell.py", '''),
       ("o sinal runtime marca as dez entradas", "o sinal runtime marca as onze entradas"))
editar("tests/instalacao.test.sh", ('''  .claude/hooks/trava-aprovacao.py .claude/hooks/trava-frente.py ''',
                                        '''  .claude/hooks/trava-aprovacao.py .claude/hooks/trava-frente.py .claude/hooks/leitor_shell.py '''))
print("ligado")
