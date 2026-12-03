"""Lettura gratuita (anteprima): quattro punti, ognuno con apertura, rilancio e una prova astrologica.

I.   Ascendente: segno (con i suoi simboli) e signore dell'Ascendente nella sua casa
II.  Luna: segno e nakshatra della Luna
III. La frizione tra l'elemento dell'Ascendente e quello della Luna
IV.  Il tempo che stai attraversando: Mahadasha e Antardasha intrecciate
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
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
ROMANI = ["I", "II", "III", "IV"]


def opzione(motivo: str | None) -> dict | None:
    return next((o for o in T["domanda_iniziale"]["opzioni"] if o["id"] == motivo), None)


def _ponte(sezione: str, chiave: str, motivo: str | None) -> str:
    """Frase che collega il punto alla risposta data alla domanda iniziale."""
    return T["ponte"][sezione].get(chiave, {}).get(motivo or "", "")


def _mese_anno(data: str) -> str:
    a, m, _ = data.split("-")
    return f"{MESI[int(m) - 1]} {a}"


def componi(tema: dict, motivo: str | None = None) -> dict:
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    lagna, luna = tema["lagna"], per_chiave["luna"]
    rl, rm = lagna["rashi"], luna["rashi"]
    el_l, el_m = BASE["rashi"][rl]["elemento"], BASE["rashi"][rm]["elemento"]
    punti = []

    # I. Ascendente, con il suo signore
    signore = SIGNORE_SEGNO[lagna["rashi_numero"] - 1]
    ps = per_chiave[CHIAVE[signore]]
    nome = ARTICOLO.get(signore, signore)
    t = T["lagna"][rl]
    punti.append({
        "tema": "Ascendente", **t, "ponte": _ponte("lagna", rl, motivo),
        "prova": (f"Quando sei natə sorgeva {rl}, {T['simbolo'][rl]}; {nome}, che lo governa, si trova "
                  f"nella {T['casa_breve'][str(ps['casa'])]} ({ps['casa']}ª casa): "
                  f"{T['signore_lagna_in_casa'][str(ps['casa'])]}."),
    })

    # II. Luna, con la sua nakshatra
    t = T["luna"][rm]
    punti.append({
        "tema": "Luna", **t, "ponte": _ponte("luna", rm, motivo),
        "prova": (f"La tua Luna è in {rm} ({BASE['rashi'][rm]['italiano']}), nella nakshatra "
                  f"{luna['nakshatra']}: {T['nakshatra_luna'][luna['nakshatra']]}."),
    })

    # III. Frizione tra gli elementi
    t = T["frizione"][f"{el_l}-{el_m}"]
    prova = (f"Ascendente ({rl}) e Luna ({rm}) sono entrambi segni {ELEMENTO_DI[el_l]}." if el_l == el_m else
             f"Il tuo Ascendente è un segno {ELEMENTO_DI[el_l]} ({rl}), la tua Luna un segno {ELEMENTO_DI[el_m]} ({rm}).")
    punti.append({"tema": "Ascendente e Luna", **t, "prova": prova,
                  "ponte": _ponte("frizione", f"{el_l}-{el_m}", motivo)})

    # IV. Mahadasha e Antardasha
    d = tema["dasha"]
    md = next((m for m in d["mahadasha"] if m["in_corso"]), None)
    ad = next((a for a in d["antardasha_corrente"] if a["in_corso"]), None)
    if md:
        t = T["dasha"][md["signore"]]
        svolta, prova = "", f"Mahadasha di {md['signore']}, dal {md['inizio'][:4]} al {md['fine'][:4]}"
        if ad:
            if ad["signore"] == md["signore"]:
                svolta = T["antardasha_stessa"]
            else:
                svolta = (T["antardasha_testo"].replace("{fine}", _mese_anno(ad["fine"]))
                          .replace("{pianeta}", ad["signore"]).replace("{clausola}", T["antardasha"][ad["signore"]]))
            prova += f" · sottofase (Antardasha) di {ad['signore']} fino a {_mese_anno(ad['fine'])}"
        punti.append({"tema": "Il tempo che stai attraversando", **t, "svolta": svolta, "prova": prova + ".",
                      "ponte": _ponte("dasha", md["signore"], motivo)})

    for i, p in enumerate(punti):
        p["numero"] = ROMANI[i]

    o = opzione(motivo)
    chiusura = dict(T["chiusura"])
    if o:
        chiusura["testo"] = chiusura["testo"] + " " + T["chiusura_motivo"][o["id"]]
    return {"apertura": o["apertura"] if o else "", "punti": punti, "chiusura": chiusura,
            "invito_testo": T["invito_motivo"][o["id"]] if o else ""}
