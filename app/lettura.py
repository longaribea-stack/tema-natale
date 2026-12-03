"""Lettura gratuita (anteprima): quattro punti brevi, ognuno con una prova astrologica.

I.   Ascendente: come stai al mondo (con il signore dell'Ascendente come prova)
II.  Luna: ciò che ti nutre e ti ferisce (con il nakshatra come prova)
III. La frizione tra l'elemento dell'Ascendente e quello della Luna
IV.  Il tempo che stai attraversando (Mahadasha e Antardasha in corso)
"""
from __future__ import annotations

import json
from pathlib import Path

QUI = Path(__file__).parent
T = json.loads((QUI / "testi_anteprima.json").read_text(encoding="utf-8"))
BASE = json.loads((QUI / "testi.json").read_text(encoding="utf-8"))

SIGNORE_SEGNO = ["Marte", "Venere", "Mercurio", "Luna", "Sole", "Mercurio",
                 "Venere", "Marte", "Giove", "Saturno", "Saturno", "Giove"]
CHIAVE = {"Sole": "sole", "Luna": "luna", "Marte": "marte", "Mercurio": "mercurio",
          "Giove": "giove", "Venere": "venere", "Saturno": "saturno"}
ARTICOLO = {"Sole": "il Sole", "Luna": "la Luna"}
ELEMENTO_DI = {"Fuoco": "di fuoco", "Terra": "di terra", "Aria": "d'aria", "Acqua": "d'acqua"}
ROMANI = ["I", "II", "III", "IV"]


def a_qualcuno(nome: str) -> str:
    """'a' con la forma giusta: ad Agni, ai Naga, a Brahma."""
    if nome.startswith("i "):
        return "ai " + nome[2:]
    if nome[:1].lower() == "a":
        return "ad " + nome
    return "a " + nome


def opzione(motivo: str | None) -> dict | None:
    return next((o for o in T["domanda_iniziale"]["opzioni"] if o["id"] == motivo), None)


def componi(tema: dict, motivo: str | None = None) -> dict:
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    lagna, luna = tema["lagna"], per_chiave["luna"]
    rl, rm = lagna["rashi"], luna["rashi"]
    el_l, el_m = BASE["rashi"][rl]["elemento"], BASE["rashi"][rm]["elemento"]
    punti = []

    # I. Ascendente
    signore = SIGNORE_SEGNO[lagna["rashi_numero"] - 1]
    casa_signore = per_chiave[CHIAVE[signore]]["casa"]
    t = T["lagna"][rl]
    punti.append({
        **t, "tema": "Ascendente",
        "prova": (f"Quando sei natə sorgeva {rl} ({BASE['rashi'][rl]['italiano']}), e "
                  f"{ARTICOLO.get(signore, signore)}, che lo governa, si trova in {casa_signore}ª casa: "
                  f"{T['signore_lagna_in_casa'][str(casa_signore)]}."),
    })

    # II. Luna
    nak = BASE["nakshatra"][luna["nakshatra"]]
    t = T["luna"][rm]
    punti.append({
        **t, "tema": "Luna",
        "prova": (f"La tua Luna è in {rm} ({BASE['rashi'][rm]['italiano']}), nel nakshatra "
                  f"{luna['nakshatra']}, legato {a_qualcuno(nak['divinita'])}: {nak['essenza']}."),
    })

    # III. Frizione tra gli elementi
    t = T["frizione"][f"{el_l}-{el_m}"]
    if el_l == el_m:
        prova = f"Ascendente ({rl}) e Luna ({rm}) sono entrambi segni {ELEMENTO_DI[el_l]}."
    else:
        prova = (f"Il tuo Ascendente è un segno {ELEMENTO_DI[el_l]} ({rl}), "
                 f"la tua Luna un segno {ELEMENTO_DI[el_m]} ({rm}).")
    punti.append({"titolo": t["titolo"], "apertura": t["testo"], "svolta": "", "prova": prova,
                  "tema": "Ascendente e Luna"})

    # IV. Il tempo che stai attraversando
    d = tema["dasha"]
    md = next((m for m in d["mahadasha"] if m["in_corso"]), None)
    ad = next((a for a in d["antardasha_corrente"] if a["in_corso"]), None)
    if md:
        t = T["dasha"][md["signore"]]
        prova = (f"Dal {md['inizio'][:4]} al {md['fine'][:4]} stai vivendo la Mahadasha di "
                 f"{md['signore']}")
        prova += f", e in questo momento la sottofase di {ad['signore']}." if ad else "."
        punti.append({"titolo": t["titolo"], "apertura": t["testo"], "svolta": "", "prova": prova,
                      "tema": "Il tempo che stai attraversando"})

    for i, p in enumerate(punti):
        p["numero"] = ROMANI[i]

    o = opzione(motivo)
    return {
        "apertura": o["apertura"] if o else "",
        "punti": punti,
        "chiusura": T["chiusura"],
    }
