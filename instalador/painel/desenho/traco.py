"""O traço: o SVG de cada desenho, com a fonte recortada embutida e todo texto escapado.

Uma Svg é uma tela de medidas fixas: as formas e os textos entram nela, e desenho() devolve o Desenho, com o nome que
leva o resumo do conteúdo (conteúdo novo, arquivo novo). Só a biblioteca padrão e o pacote.
"""
import hashlib
import re

from . import letras, texto

CSS = """
.bg{fill:#fff}.halo{fill:#fff;stroke:#fff}.moldura{fill:#fff;stroke:#111110;stroke-width:2}.ink{fill:#111110}.suave{fill:#55554f}.inv{fill:#fff}
.amarelo{fill:#ffe600}.preto{fill:#111}.erro{fill:#b3261e}.concreto{fill:#ececea}
.fina{stroke:#c9c9c4;stroke-width:1;fill:none}.traco{stroke:#111110;fill:none}.tracosuave{stroke:#55554f;fill:none}
.tracoerro{stroke:#b3261e;fill:none}.leve{fill:#c9c9c4}.medio{fill:#85857e}.forte{fill:#2f2f2c}
@media (prefers-color-scheme:dark){
.bg{fill:#1a1a19}.halo{fill:#1a1a19;stroke:#1a1a19}.moldura{fill:#1a1a19;stroke:#ecece6}.ink{fill:#ecece6}.suave{fill:#a6a69f}.inv{fill:#1a1a19}
.erro{fill:#ff8a7a}.concreto{fill:#2a2a28}.fina{stroke:#3a3a37}.traco{stroke:#ecece6}.tracosuave{stroke:#a6a69f}
.tracoerro{stroke:#ff8a7a}.leve{fill:#55554f}.medio{fill:#8c8c85}.forte{fill:#ecece6}}
.pulsa{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.45}}
.balanca{animation:b 5s ease-in-out infinite}@keyframes b{0%,100%{transform:rotate(2.5deg)}50%{transform:rotate(-2.5deg)}}
@media (prefers-reduced-motion:reduce){.pulsa,.balanca{animation:none}}
"""
PESO = ("M2733.8 225.6Q2654.8 225.6 2595.6 191.2Q2536.4 156.8 2503.8 93.9Q2471.2 31.0 2471.2 -53.4Q2471.2 -138.4 2503.8 -200.8"
        "Q2536.4 -263.2 2595.6 -297.8Q2654.8 -332.4 2733.8 -332.4Q2812.8 -332.4 2871.7 -297.8Q2930.6 -263.2 2963.2 -200.8"
        "Q2995.8 -138.4 2995.8 -53.4Q2995.8 31.0 2963.2 93.9Q2930.6 156.8 2871.7 191.2Q2812.8 225.6 2733.8 225.6ZM2733.8 122.0"
        "Q2795.6 122.0 2829.5 75.7Q2863.4 29.4 2863.4 -53.4Q2863.4 -135.8 2829.5 -182.3Q2795.6 -228.8 2733.8 -228.8"
        "Q2672.0 -228.8 2637.8 -182.3Q2603.6 -135.8 2603.6 -53.4Q2603.6 29.4 2637.8 75.7Q2672.0 122.0 2733.8 122.0Z")
OURO = ('<defs><linearGradient id="ouro" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd600"/>'
        '<stop offset="1" stop-color="#f2a900"/></linearGradient></defs>')
NOME_DE_ARQUIVO = re.compile("[^a-z0-9-]")


def f(n):
    return ("%.1f" % n).rstrip("0").rstrip(".")


class Desenho:
    """O que todo desenho devolve: o nome do arquivo, o SVG, o texto alternativo e a largura, em px."""

    def __init__(self, nome, svg, alt, largura=0):
        self.nome, self.svg, self.alt, self.largura = nome, svg, alt, largura


class Svg:
    """Uma tela de w por h px: as formas, os textos e as letras que cada peso da fonte usa."""

    def __init__(self, w, h):
        self.w, self.h, self.p = w, h, []
        self.ouro = False
        self.letras = {}

    def rect(self, x0, y0, w, h, cls, rx=0, extra=""):
        """`extra` são atributos escritos pelo código do painel, nunca por texto de fora."""
        self.p.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"%s/>'
                      % (f(x0), f(y0), f(w), f(h), f(rx), texto.escapa(cls), extra))

    def linha(self, x1, y1, x2, y2, cls="fina", extra=""):
        self.p.append('<path d="M%s %sL%s %s" class="%s"%s/>' % (f(x1), f(y1), f(x2), f(y2), texto.escapa(cls), extra))

    def texto(self, x0, y0, t, tam=13, peso=400, cls="ink", maximo=None, mono=False, ancora="start"):
        """textLength fixa a largura medida: com qualquer fonte, o texto ocupa o mesmo lugar."""
        t = letras.cortar(t, maximo, tam, peso, mono) if maximo else texto.limpo(t)
        if not t:
            return 0
        w = letras.largura(t, tam, peso, mono)
        if not mono:
            self.letras.setdefault(peso, set()).update(t)
        x0 -= w / 2 if ancora == "middle" else w if ancora == "end" else 0
        fixa = ' textLength="%s" lengthAdjust="spacingAndGlyphs"' % f(w) if len(t) > 1 else ""
        self.p.append('<text x="%s" y="%s" font-size="%s" font-weight="%d" class="%s %s"%s>%s</text>'
                      % (f(x0), f(y0), f(tam), peso, texto.escapa(cls), "m" if mono else "s", fixa, texto.escapa(t)))
        return w

    def etiqueta(self, x0, y0, rotulo, estado, direita=False):
        """y0 é o topo da etiqueta; devolve a largura."""
        w = letras.largura(rotulo, 10.5, 700, True) + 12
        if direita:
            x0 -= w
        fundo, cor = {"concluida": ("ink", "inv"), "andamento": ("amarelo", "preto"), "parada": ("erro", "inv")}.get(estado, ("", "suave"))
        if fundo:
            self.rect(x0, y0, w, 17, fundo, 4)
        else:
            self.rect(x0 + .5, y0 + .5, w - 1, 16, "tracosuave", 4)
        self.texto(x0 + 6, y0 + 12.3, rotulo, 10.5, 700, cor, mono=True)
        return w

    def peso(self, cx, cy, tam=24):
        """O peso do prumo, centrado em cx,cy."""
        self.p.append('<circle cx="%s" cy="%s" r="%s" class="bg"/>' % (f(cx), f(cy), f(tam * .3)))
        self.p.append('<path transform="translate(%s %s) scale(%.5f) translate(-2733.5 53.4)" d="%s" fill="url(#ouro)" '
                      'class="traco" style="fill:url(#ouro)" stroke-width="18"/>' % (f(cx), f(cy), tam / 545.0, PESO))
        self.ouro = True

    def desenho(self, nome, rotulo):
        """O desenho pronto. O nome do arquivo leva só letras, números e hífen, e o resumo do conteúdo."""
        faces, sans = "", ""
        for peso in sorted(self.letras):
            faces += ('@font-face{font-family:PH;font-weight:%d;src:url(data:font/woff;base64,%s) format("woff")}'
                      % (peso, letras.recorte(peso).woff(self.letras[peso])))
            sans = "PH,"
        estilo = faces + ('.s{font-family:%s"Hanken Grotesk",system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}'
                          '.m{font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}' % sans) + CSS.replace("\n", "")
        conteudo = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
                    'aria-label="%s"><style>%s</style>%s%s</svg>\n'
                    % (self.w, self.h, self.w, self.h, texto.escapa(rotulo), estilo, OURO if self.ouro else "", "".join(self.p)))
        resumo = hashlib.sha256(conteudo.encode("utf-8")).hexdigest()[:8]
        arquivo = "%s.%s.svg" % (NOME_DE_ARQUIVO.sub("-", nome.lower())[:60], resumo)
        return Desenho(arquivo, conteudo, texto.limpo(rotulo), self.w)
