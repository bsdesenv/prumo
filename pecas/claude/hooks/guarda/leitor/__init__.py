"""O leitor de linha de shell da guarda: diz que comandos o shell rodaria, e não que texto foi escrito.

Quem usa importa daqui: `from leitor import eventos, NaoLi`, e passa as tabelas de programa (`dados.carregar()[0]`). O
léxico (lexico.py) e a estrutura (estrutura.py) ficam por dentro.
"""

from .estrutura import codigos, escrito_por, eventos
from .lexico import NaoLi

__all__ = ("NaoLi", "codigos", "escrito_por", "eventos")
