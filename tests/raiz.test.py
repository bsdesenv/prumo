#!/usr/bin/env python3
"""Trava da raiz do kit: nenhum item versionado entra na raiz sem estar nesta lista.

A raiz cresceu para 56 arquivos porque nada a guardava. Este harness barra o próximo: um item novo na
raiz faz o teste ficar vermelho. Para aceitar, ponha o item numa pasta que diga o que ele é (pecas/,
manutencao/, tests/, docs/...) ou acrescente aqui, com o motivo de estar na raiz. Conta o que o git versiona ou ainda não ignora.
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

# Arquivos da raiz, cada um com o motivo de estar nela.
ARQUIVOS = {
    ".gitignore": "regras do git",
    "CLAUDE.md": "regras de operação da sessão que trabalha no próprio kit: aponta para as fontes em pecas/spec/templates; o Claude Code o lê pela raiz",
    "README.md": "porta de entrada, o que o npm mostra",
    "CHANGELOG.md": "uma seção por versão; o npm empacota",
    "PROBLEMAS.md": "lista gerada dos problemas de instalar, atualizar e remover, empacotada e ligada no README",
    "LICENSE": "licença, exigida na raiz pelo npm",
    "ATUALIZAR.md": "receita de atualização que o agente lê pelo caminho da raiz",
    "COMO-REPLICAR.md": "receita de instalação que o agente lê; marca de identidade do kit (aviso-kit.py)",
    "package.json": "pacote npm: versão, bin, files e prepack",
    "maquina.json": "manifesto das cópias, lido pelo instalador",
    "instalar.py": "entrada pública da instalação (bin/prumo.mjs chama pelo nome)",
    "atualizar.py": "entrada pública da atualização (bin/prumo.mjs chama pelo nome)",
    "remover.py": "entrada pública da remoção (bin/prumo.mjs chama pelo nome)",
    "problemas.py": "entrada pública dos roteiros de problema (bin/prumo.mjs chama pelo nome)",
    "ambiente.py": "entrada pública do prumo ambiente, o sobreposto fora do git do código (bin/prumo.mjs chama pelo nome; o miolo é instalador/ambiente/)",
    "painel.py": "entrada pública do prumo painel (bin/prumo.mjs chama pelo nome; o miolo é instalador/painel/)",
    "conferir-maquina.sh": "primeiro comando dos roteiros, o usuário roda pelo nome",
    "testar.sh": "roda todos os harnesses; o CI e a documentação chamam pelo nome",
    "backup.sh": "empacota a camada de IA; decisão do dono de manter na raiz",
    "verificar-generico.permitidos": "exceções da trava de genérico, lidas na raiz do repositório",
}

# Pastas da raiz, cada uma com o que contém.
PASTAS = {
    "bin": "CLI do npm",
    "docs": "documentação técnica e planos",
    "instalador": "pacote Python do instalador",
    "manutencao": "só de quem mantém, fora do pacote: trava de genérico, verificadores do kit, agentes-fonte, avaliação e o gerar-historico.py do prepack",
    "pecas": "tudo o que vai ao projeto: lados Claude Code e OpenCode, git hooks, MCP, memórias, modelo de CI, spec e verificadores",
    "skills": "skill do roteador de instalação",
    "tests": "harnesses do kit",
    ".github": "CI do próprio kit",
    ".githooks": "hooks do próprio kit (core.hooksPath)",
}

PERMITIDOS = set(ARQUIVOS) | set(PASTAS)

falhas = []


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def fora_da_lista(nomes):
    """Itens da raiz que não estão na lista: entrada é o primeiro componente de cada caminho do git."""
    return sorted(n for n in set(nomes) if n not in PERMITIDOS)


# Mesma régua do testar.sh: o versionado e o novo que não está no ignore; o ignorado fica de fora.
versionados = subprocess.run(["git", "-C", RAIZ, "ls-files", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, text=True, check=True)
raiz = [linha.split("/")[0] for linha in versionados.stdout.split() if linha]

conferir("a raiz do git tem itens para conferir", len(raiz) > 0)
conferir("a raiz versionada não tem nada fora da lista: " + ", ".join(fora_da_lista(raiz)),
         fora_da_lista(raiz) == [])
conferir("um arquivo novo na raiz falha o teste", fora_da_lista(list(PERMITIDOS) + ["novo.md"]) == ["novo.md"])
conferir("uma pasta nova na raiz falha o teste", fora_da_lista(list(PERMITIDOS) + ["fixtures"]) == ["fixtures"])
conferir("pasta da lista, com arquivos dentro, passa",
         fora_da_lista(list(PERMITIDOS) + ["pecas", "docs"]) == [])
conferir("cada entrada da lista tem motivo escrito",
         all(motivo.strip() for motivo in list(ARQUIVOS.values()) + list(PASTAS.values())))

print(f"raiz: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
