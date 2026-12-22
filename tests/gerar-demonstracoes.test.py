#!/usr/bin/env python3
"""Harness dos argumentos do manutencao/gerar-demonstracoes.py: o --help e o argumento desconhecido não gravam.

A prova é por subprocesso numa cópia do kit com o site desatualizado (uma demonstração com saída antiga):
se o script gravasse, o docs/site/index.html da cópia mudaria. O controle vem antes: o --conferir da cópia
sai 1 (o site diverge) e o script sem argumento regrava, então "nada gravado" nos outros casos tem valor.
As demonstrações em si (que o site bate com as peças) são do tests/site.test.sh.

Também prova o bloco do instalador (T-2511): o site o traz como demonstração gerada, o --conferir sai 1
quando ele diverge e dá a mesma saída em duas corridas, a legenda não leva número escrito à mão, e cada troca
da lista fechada (TROCAS) tem a sua mutação: o valor de verdade sem trocar reprova a comparação, o trocado
passa, e a lista sem a troca reprova de novo.
"""
import html
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
falhas = []
SITE_REAL = os.path.join(RAIZ, "docs", "site", "index.html")


def conferir(nome, ok):
    print(("ok     " if ok else "FALHA  ") + nome)
    if not ok:
        falhas.append(nome)


def carregar_gerador():
    spec = importlib.util.spec_from_file_location("gerar_demonstracoes",
                                                  os.path.join(RAIZ, "manutencao", "gerar-demonstracoes.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


gerador = carregar_gerador()


def foto(pasta):
    """{caminho relativo: bytes} de tudo na pasta, para provar que nada mudou. O __pycache__ não conta: é o
    Python que o grava ao importar o instalador, e não é uma saída do gerador."""
    saida = {}
    for d, _, fs in os.walk(pasta):
        if "__pycache__" in d:
            continue
        for f in fs:
            with open(os.path.join(d, f), "rb") as g:
                saida[os.path.relpath(os.path.join(d, f), pasta)] = g.read()
    return saida


with tempfile.TemporaryDirectory() as tmp:
    # O kit da cópia é o do pacote (o instalador roda dele) mais o gerador, o site e o driver do terminal.
    kit = gerador.kit_do_npm(os.path.join(tmp, "kit"))
    os.makedirs(os.path.join(kit, "manutencao"))
    os.makedirs(os.path.join(kit, "docs", "site"), exist_ok=True)
    os.makedirs(os.path.join(kit, "tests", "instalar-auditoria"))
    shutil.copy(os.path.join(RAIZ, "manutencao", "gerar-demonstracoes.py"), os.path.join(kit, "manutencao"))
    shutil.copy(os.path.join(RAIZ, "tests", "instalar-auditoria", "driver.py"),
                os.path.join(kit, "tests", "instalar-auditoria"))
    site = os.path.join(kit, "docs", "site", "index.html")
    shutil.copy(os.path.join(RAIZ, "docs", "site", "index.html"), site)
    copia = os.path.join(kit, "manutencao", "gerar-demonstracoes.py")
    with open(site, encoding="utf-8") as f:
        pagina = f.read()
    velha, n = re.subn(r'(<pre data-demo="[^"]+"[^>]*>)(.*?)(</pre>)', r"\1saida antiga\3", pagina, count=1, flags=re.S)
    with open(site, "w", encoding="utf-8") as f:
        f.write(velha)
    antes = foto(kit)

    def na_copia(*args):
        return subprocess.run([sys.executable, copia, *args], capture_output=True, text=True, cwd=tmp)

    def intacto():
        return foto(kit) == antes

    controle = na_copia("--conferir")
    conferir("controle: o site da cópia está desatualizado e o --conferir sai 1 sem gravar",
             n == 1 and controle.returncode == 1 and intacto())

    ajuda = [na_copia(*a) for a in (("--help",), ("-h",), ("--conferir", "--help"), ("--help", "--zzz"))]
    conferir("help-nao-grava: --help e -h saem 0, imprimem o uso e não gravam nada",
             all(p.returncode == 0 and "Uso: python3 manutencao/gerar-demonstracoes.py" in p.stdout
                 and "--conferir" in p.stdout and "gravadas em" not in p.stdout and p.stderr == "" for p in ajuda)
             and intacto())

    recusas = [na_copia(*a) for a in (("--zzz",), ("zzz",), ("--conferir", "--zzz"), ("--verificar",))]
    conferir("argumento-desconhecido-sai-2: sai 2, diz o argumento e o uso, sem traceback e sem gravar",
             all(p.returncode == 2 and "argumento desconhecido" in p.stderr
                 and "Uso: python3 manutencao/gerar-demonstracoes.py" in p.stderr
                 and "Traceback" not in p.stderr and p.stdout == "" for p in recusas) and intacto())

    gravou = na_copia()
    conferir("as opções de hoje seguem: sem argumento regrava o site e o --conferir passa a sair 0",
             gravou.returncode == 0 and "demonstrações gravadas em" in gravou.stdout and foto(kit) != antes
             and na_copia("--conferir").returncode == 0)

    # ---- o bloco do instalador ----
    antes_do_bloco = foto(kit)
    bloco = re.compile(r'(<pre data-demo="instalador"[^>]*>)(.*?)(</pre>)', re.S)
    with open(site, encoding="utf-8") as f:
        gravada = f.read()
    assert bloco.search(gravada), "a cópia regravada não tem o bloco do instalador"
    with open(site, "w", encoding="utf-8") as f:
        f.write(bloco.sub(lambda m: m.group(1) + "saida antiga" + m.group(3), gravada, count=1))
    divergiu = na_copia("--conferir")
    conferir("mutação: o bloco do instalador diverge e o --conferir sai 1, sem gravar e dizendo como regravar",
             divergiu.returncode == 1 and "rode python3 manutencao/gerar-demonstracoes.py" in divergiu.stdout
             and "saida antiga" in open(site, encoding="utf-8").read())
    na_copia()
    controle_do_bloco = na_copia("--conferir")
    conferir("regravado o bloco, o --conferir volta a sair 0 e o bloco é o mesmo de antes",
             controle_do_bloco.returncode == 0 and foto(kit) == antes_do_bloco)
    outra = na_copia("--conferir")
    conferir("duas corridas seguidas do --conferir dão a mesma saída e o mesmo código",
             (outra.stdout, outra.stderr, outra.returncode) == (controle_do_bloco.stdout, controle_do_bloco.stderr,
                                                                controle_do_bloco.returncode))

# ---- o site que vai no repositório ----

with open(SITE_REAL, encoding="utf-8") as f:
    site_real = f.read()
terminal = re.search(r'<div class="term" data-term="instalador">.*?</div>\s*<figcaption[^>]*>(.*?)</figcaption>',
                     site_real, re.S)
conferir("o terminal do instalador no site é uma demonstração gerada (data-demo) e mantém o data-term da imagem",
         terminal is not None and '<pre data-demo="instalador">' in terminal.group(0))
conferir("a legenda do terminal não leva número escrito à mão", terminal is not None and not re.search(r"\d", terminal.group(1)))
pre = re.search(r'<pre data-demo="instalador"[^>]*>(.*?)</pre>', site_real, re.S)
marcadores = ("@V", "Python X.Y", "Node X", "N s", "<projeto>", "<titular>")
conferir("o bloco do instalador mostra os valores da vitrine: nenhum marcador da troca vaza para a página",
         pre is not None and not any(m in pre.group(1) for m in marcadores)
         and "prumo@" + gerador.versao() in pre.group(1) and gerador.PASTA_DA_VITRINE in pre.group(1))
conferir("o bloco do instalador não traz caminho desta máquina nem de quem rodou",
         pre is not None and not re.search(r"/(?:tmp|var|home|Users|private)/", pre.group(1)))
visivel = html.unescape(re.sub(r"<[^>]*>", "", pre.group(1))) if pre else ""
conferir("o bloco do instalador é uma instalação, não uma simulação",
         visivel.startswith("$ npx @bsdesenv/prumo@%s instalar\n" % gerador.versao()) and "simulação" not in visivel)
pergunta = visivel.rfind("◆")
aberta = visivel[pergunta:]
conferir("o bloco do instalador termina na pergunta do fim, aberta, com as duas opções e o aviso do Yes",
         aberta.startswith("◆  Falta o assistente") and "❯ Abrir o Claude Code" in aberta
         and "Eu abro depois" in aberta
         and 'desça até "Yes" com a seta e dê Enter.' in " ".join(aberta.replace("│", " ").split()))
conferir("depois da pergunta nada aparece: nenhum assistente foi aberto na captura", "Abrindo" not in visivel)
conferir("nada é cortado do bloco do instalador",
         bool(visivel) and not any(l.strip(" │") == "…" for l in visivel.split("\n")))
conferir("nenhum código de controle do terminal vaza para a página",
         pre is not None and "\x1b" not in pre.group(1) and "\r" not in pre.group(1))
legenda = terminal.group(1) if terminal else ""
conferir("a legenda diz o que a captura é: uma instalação, sem falar em simulação nem em corte",
         "instalando" in legenda and "imula" not in legenda and "cortada" not in legenda)

# ---- a tela que sobra no terminal: o que foi redesenhado não fica ----

conferir("a tela aplica o redesenho: sobe e apaga o bloco anterior",
         gerador.tela_do_terminal("a\r\nb\r\nc\r\n\x1b[2A\x1b[Jd\r\n") == "a\nd")
conferir("a tela aplica a linha reescrita no lugar e tira o cursor escondido, sem perder a cor",
         gerador.tela_do_terminal("\x1b[?25l\rum\x1b[K\r\x1b[Kdois\x1b[K\r\r\n\x1b[31mtres\x1b[0m\r\n\x1b[?25h")
         == "dois\n\x1b[31mtres\x1b[0m")
try:
    gerador.tela_do_terminal("\x1b[2Jlimpa tudo")
    recusou = False
except SystemExit:
    recusou = True
conferir("a tela recusa o código de controle que ela não sabe aplicar", recusou)

# ---- o mesmo resultado em duas corridas, e nas versões de Python que a máquina tem ----

with tempfile.TemporaryDirectory() as um, tempfile.TemporaryDirectory() as dois:
    conferir("o cenário do instalador dá o mesmo texto em duas corridas, em pastas diferentes",
             gerador.instalador(um) == gerador.instalador(dois))

for versao_do_python in ("3.8", "3.12"):
    exe = shutil.which("python" + versao_do_python)
    if exe is None:
        print("pulou  o --conferir no Python %s: a máquina não tem python%s" % (versao_do_python, versao_do_python))
        continue
    feito = subprocess.run([exe, os.path.join(RAIZ, "manutencao", "gerar-demonstracoes.py"), "--conferir"],
                           capture_output=True, text=True, cwd=RAIZ)
    conferir("o --conferir no Python %s sai 0, como no padrão" % versao_do_python,
             feito.returncode == 0 and "batem com as peças" in feito.stdout)

# ---- as trocas da lista fechada: o valor de verdade sem trocar reprova, o trocado passa ----

# nome da troca: (texto de uma máquina, texto de outra, (pastas, titular) de cada uma)
CASOS = {
    "versão do pacote": ("npx @bsdesenv/prumo@1.6.2 caminho\nprumo v1.6.2 · instalação",
                         "npx @bsdesenv/prumo@1.7.0 caminho\nprumo v1.7.0-3-gabc1234-dirty · instalação",
                         (((), ""), ((), ""))),
    "versões da máquina": ("✓ git na raiz, Node 22, Python 3.8", "✓ git na raiz, Node 24, Python 3.12", (((), ""), ((), ""))),
    "duração": ("Instalado em 2,3 s  231 arquivos", "Instalado em 11,0 s  231 arquivos", (((), ""), ((), ""))),
    "pasta do projeto": ("Projeto /tmp/aud-a1/proj  ~/.claude/projects/-tmp-aud-a1-proj/memory/MEMORY.md",
                         "Projeto /var/x/aud-b2/proj  ~/.claude/projects/-var-x-aud-b2-proj/memory/MEMORY.md",
                         ((("/tmp/aud-a1/proj",), ""), (("/var/x/aud-b2/proj",), ""))),
    "titular": ("npmjs.com/package/@bsdesenv/prumo · MIT · Ana Souza",
                "npmjs.com/package/@bsdesenv/prumo · MIT · Beto Lima", (((), "Ana Souza"), ((), "Beto Lima"))),
}
conferir("as cinco trocas da lista fechada têm um caso cada", [n for n, _ in gerador.trocas()] == list(CASOS))
for nome, (texto_a, texto_b, ((pastas_a, dono_a), (pastas_b, dono_b))) in CASOS.items():
    lista_a, lista_b = gerador.trocas(pastas_a, dono_a), gerador.trocas(pastas_b, dono_b)
    sem_a = [t for t in lista_a if t[0] != nome]
    sem_b = [t for t in lista_b if t[0] != nome]
    conferir("troca «%s»: o valor de verdade sem trocar reprova a comparação" % nome, texto_a != texto_b)
    conferir("troca «%s»: o valor trocado passa" % nome,
             gerador.normalizar(texto_a, lista_a) == gerador.normalizar(texto_b, lista_b))
    conferir("mutação da troca «%s»: sem ela na lista, a comparação reprova" % nome,
             gerador.normalizar(texto_a, sem_a) != gerador.normalizar(texto_b, sem_b))
    # Uma troca não come a outra: o que as outras trocam fica igual com ela tirada.
    conferir("troca «%s»: só ela muda o texto" % nome,
             all(gerador.normalizar(texto_a, [t]) == texto_a for t in lista_a if t[0] != nome))

conferir("a vitrine desfaz cada marcador: o texto trocado e depois mostrado traz a versão de verdade e a pasta da página",
         gerador.vitrine("prumo v@V · npx @bsdesenv/prumo@V\nNode X, Python X.Y\nInstalado em N s\n<projeto>")
         == "prumo v%s · npx @bsdesenv/prumo@%s\nNode 22, Python 3.12\nInstalado em 2,3 s\n%s"
         % (gerador.versao(), gerador.versao(), gerador.PASTA_DA_VITRINE))

print(f"gerar-demonstracoes: {len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
