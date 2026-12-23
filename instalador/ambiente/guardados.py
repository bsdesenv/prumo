"""Os arquivos da pessoa que saem do projeto para o ambiente da equipe entrar.

Vão, um por um, para ~/.prumo/guardados/<projeto>-<data e hora>/, e voltam se a entrada não se completar. Nada se
apaga: só sai a cópia incompleta, com o original ainda no lugar.
"""
import os
import shutil
import time

from instalador.ambiente import sobreposto as S


def imprimivel(texto):
    """O texto sem caracteres de controle, para a tela."""
    return "".join(c for c in str(texto) if c.isprintable())


def livre(nome):
    """O nome, ou o primeiro com número no fim que ainda não existe: nada é escrito por cima."""
    achado, n = nome, 1
    while os.path.lexists(achado):
        achado, n = f"{nome}-{n}", n + 1
    return achado


def _tirar_vazias(pasta):
    """Tira a pasta e as de dentro que ficaram vazias; a que tem arquivo fica."""
    for base, _, _ in os.walk(pasta, topdown=False):
        try:
            os.rmdir(base)
        except OSError:
            pass


class Guardados:
    """O que saiu de um projeto numa entrada no ambiente."""

    def __init__(self, real):
        self.real, self.pasta, self.feitos = real, None, []  # feitos: (de onde saiu, onde está)

    def levar(self, caminhos):
        """Tira do projeto os caminhos, relativos a ele; o que não der para tirar é ErroSobreposto."""
        self.pasta = livre(os.path.join(os.path.expanduser("~"), ".prumo", "guardados",
                                        f"{os.path.basename(self.real)}-{time.strftime('%Y-%m-%d-%H%M%S')}"))
        for caminho in caminhos:
            origem = os.path.join(self.real, caminho)
            pasta = os.path.isdir(origem) and not os.path.islink(origem)
            dentro = [os.path.join(base, nome) for base, pastas, nomes in os.walk(origem)
                      for nome in nomes + [p for p in pastas if os.path.islink(os.path.join(base, p))]]
            for de in (dentro if pasta else [origem]):
                self._levar_um(de, os.path.join(self.pasta, os.path.relpath(de, self.real)))
            if pasta:
                _tirar_vazias(origem)

    def _levar_um(self, de, para):
        """Leva um arquivo para fora do projeto; se não der, a cópia incompleta sai e o original fica."""
        try:
            os.makedirs(os.path.dirname(para), exist_ok=True)
            shutil.move(de, para)
        except (OSError, shutil.Error):
            if os.path.lexists(de) and os.path.lexists(para):
                os.remove(para)  # o original está no lugar: o que sai é a cópia que sobrou do lado de fora
            nome = imprimivel(os.path.relpath(de, self.real).replace(os.sep, "/"))
            raise S.ErroSobreposto(f"não consegui guardar {nome}: sem espaço, ou a pasta não deixa escrever. "
                                   "Os seus continuam no lugar.") from None
        self.feitos.append((de, para))

    def devolver(self, erro):
        """Os guardados voltam ao lugar; o que não voltar é dito em erro, com o lugar onde ficou."""
        for de, para in reversed(self.feitos):
            try:
                os.makedirs(os.path.dirname(de), exist_ok=True)
                shutil.move(para, de)
            except (OSError, shutil.Error):  # nada se apaga: o arquivo fica onde foi guardado
                print(f"o seu {imprimivel(de)} ficou em {imprimivel(para)}", file=erro)
        if self.pasta:
            _tirar_vazias(self.pasta)
