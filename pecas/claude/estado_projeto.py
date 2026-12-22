"""O estado do projeto que decide o que os avisos de custo dizem: uma leitura só, do aviso-contexto e do
aviso-consumo."""

import os
import re

PASTAS_DE_PLANO = ("docs/plans", "spec/features")
# Os status de plano em aberto que o kit reconhece (verificar-plano.sh), mais o rascunho do modelo de feature.
ABERTOS = ("rascunho", "proposto", "pronta", "aprovado", "em-implementacao")
STATUS = re.compile(r"^(?:>.*)?status:\s*([a-z-]+)")


def instalacao_pela_metade(raiz):
    """Sim quando o kit já está no projeto e o roteiro não terminou (há spec/_fontes/kit.json e ainda falta
    spec/produto.md): conselho de custo no meio da instalação atrapalha quem está instalando."""
    return (os.path.exists(os.path.join(raiz, "spec", "_fontes", "kit.json"))
            and not os.path.exists(os.path.join(raiz, "spec", "produto.md")))


def _status_do_plano(caminho):
    """O status do cabeçalho: só as linhas antes da primeira seção, e no máximo 30. Ilegível ou sem, vazio."""
    try:
        with open(caminho, errors="replace", encoding="utf-8") as f:
            for _ in range(30):
                linha = f.readline()
                if not linha or linha.startswith("## "):
                    break
                achado = STATUS.match(linha)
                if achado:
                    return achado.group(1)
    except OSError:
        pass
    return ""


def plano_aberto(raiz):
    """Há plano em aberto em docs/plans/ ou spec/features/ (README.md não é plano)? Falha ao ler as pastas
    vale como sem plano."""
    try:
        for pasta in PASTAS_DE_PLANO:
            caminho = os.path.join(raiz, pasta)
            if not os.path.isdir(caminho):
                continue
            for nome in os.listdir(caminho):
                if (nome.endswith(".md") and nome != "README.md"
                        and _status_do_plano(os.path.join(caminho, nome)) in ABERTOS):
                    return True
    except OSError:
        pass
    return False
