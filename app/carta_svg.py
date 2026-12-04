"""Carta nord-indiana in SVG, con le linee curve "a petalo" in stile tradizionale."""
from __future__ import annotations

from html import escape

W, H = 600, 420  # proporzioni rettangolari, come nelle carte stampate

# Coordinate pensate su un quadrato 400x400 e poi scalate al rettangolo.
# Per ogni casa: (dove va il numero del segno, centro dove scrivere i pianeti)
_POS = {
    1: ((200, 156), (200, 84)),
    2: ((106, 76), (88, 30)),
    3: ((76, 106), (30, 92)),
    4: ((160, 200), (88, 200)),
    5: ((76, 294), (30, 308)),
    6: ((106, 324), (88, 370)),
    7: ((200, 244), (200, 316)),
    8: ((294, 324), (312, 370)),
    9: ((324, 294), (370, 308)),
    10: ((240, 200), (312, 200)),
    11: ((324, 106), (370, 92)),
    12: ((294, 76), (312, 30)),
}
DIAMANTI = {1, 4, 7, 10}


def _s(x: float, y: float) -> tuple[float, float]:
    return round(x * W / 400, 1), round(y * H / 400, 1)


def _petali() -> str:
    """Il rombo interno, con ogni lato disegnato come doppia curva.

    Si parte dal punto medio in alto, si scende fino al quarto della diagonale
    e si arriva al punto medio del lato sinistro; gli altri tre quarti sono
    ottenuti per simmetria.
    """
    # quarto superiore-sinistro, in coordinate 400x400
    tratto = [
        ((200, 0), (200, 60), (112, 52), (112, 112)),    # dal centro in alto alla diagonale (ogiva)
        ((112, 112), (52, 112), (60, 200), (0, 200)),    # dalla diagonale al centro a sinistra (ogiva)
    ]

    def specchia(p, sx, sy):
        x, y = p
        return (400 - x if sx else x, 400 - y if sy else y)

    percorsi = []
    for sx, sy in ((False, False), (True, False), (False, True), (True, True)):
        for a, c1, c2, b in tratto:
            pts = [_s(*specchia(p, sx, sy)) for p in (a, c1, c2, b)]
            percorsi.append("M{} {} C{} {} {} {} {} {}".format(*pts[0], *pts[1], *pts[2], *pts[3]))
    return " ".join(percorsi)


def carta_svg(tema: dict, *, con_ascendente: bool = True, linee: str = "#7A2F3A", testo: str = "#2F4A57",
              numeri: str = "#7A2F3A", sfondo: str = "#FDF8F2",
              font: str = "'Lenia Sans', Eosbodycustomfont, 'Helvetica Neue', Arial, sans-serif") -> str:
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3 -3 {W + 6} {H + 6}" '
        f'font-family="{escape(font, quote=True)}" role="img" aria-label="Carta natale nord-indiana">',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="{sfondo}" stroke="{linee}" stroke-width="1.6"/>',
        f'<g stroke="{linee}" stroke-width="1.2" fill="none" stroke-linecap="round">',
        f'<line x1="0" y1="0" x2="{W}" y2="{H}"/><line x1="{W}" y1="0" x2="0" y2="{H}"/>',
        f'<path d="{_petali()}"/></g>',
    ]
    for c in tema["case"]:
        n = c["casa"]
        (nx, ny), (px, py) = (_s(*p) for p in _POS[n])
        out.append(f'<text x="{nx}" y="{ny}" font-size="18" fill="{numeri}" '
                   f'text-anchor="middle" dominant-baseline="central">{c["rashi_numero"]}</text>')
        sigle = (["AS"] if n == 1 and con_ascendente else []) + c["pianeti"]
        if not sigle:
            continue
        retro = set(c.get("retrogradi", []))
        per_riga = 3 if n in DIAMANTI else 2
        gruppi = [sigle[i:i + per_riga] for i in range(0, len(sigle), per_riga)]
        passo_y, larghezza, spazio = 26, 28, 13
        y0 = py - (len(gruppi) - 1) * passo_y / 2
        for r, g in enumerate(gruppi):
            y = y0 + r * passo_y
            totale = larghezza * len(g) + spazio * (len(g) - 1)
            for k, sigla in enumerate(g):
                x = round(px - totale / 2 + larghezza / 2 + k * (larghezza + spazio), 1)
                out.append(f'<text x="{x}" y="{y}" font-size="21" fill="{testo}" letter-spacing="1" '
                           f'text-anchor="middle" dominant-baseline="central">{escape(sigla)}</text>')
                if sigla in retro:   # pianeta retrogrado: sottolineato
                    out.append(f'<line x1="{x - 15}" y1="{y + 12}" x2="{x + 15}" y2="{y + 12}" '
                               f'stroke="{testo}" stroke-width="1.4"/>')
    out.append("</svg>")
    return "".join(out)
