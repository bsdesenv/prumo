"""A versão do kit, com uma regra só para o instalar, o atualizar e o remover.

Num clone, vale o `git describe`: ele diz o commit exato (`v1.0.0-3-g…`), e o package.json de um
clone já traz a versão que ainda não saiu. No pacote do npm, que não tem .git, vale o version do
package.json, o mesmo que o prepack gravou no histórico. Sem nenhum dos dois, string vazia.

- em_clone(kit): o toplevel do git é o próprio kit? Uma pasta dentro de outro repositório faria o
  git responder pelo outro, com o histórico errado.
- do_kit(kit): a versão, pela regra acima.
"""
import json
import os
import subprocess


def em_clone(kit):
    try:
        r = subprocess.run(["git", "-C", kit, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError:
        return False
    return r.returncode == 0 and os.path.realpath(r.stdout.strip()) == os.path.realpath(kit)


def do_kit(kit):
    if em_clone(kit):
        try:
            r = subprocess.run(["git", "-C", kit, "describe", "--tags", "--always", "--dirty"],
                               capture_output=True, text=True)
        except OSError:
            return ""
        return r.stdout.strip() if r.returncode == 0 else ""
    try:
        with open(os.path.join(kit, "package.json"), encoding="utf-8") as f:
            return "v" + json.load(f)["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return ""
