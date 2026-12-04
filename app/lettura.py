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


def _luna_e_signore(per_chiave: dict) -> str:
    """Per la carta lunare: dove si trova il signore del segno della Luna, contando dalla Luna."""
    luna = per_chiave["luna"]
    signore = SIGNORE_SEGNO[luna["rashi_numero"] - 1]
    ps = per_chiave[CHIAVE[signore]]
    if signore == "Luna":
        return "La Luna governa il suo stesso segno: la tua mente ha radici proprie, e sa nutrirsi da sé."
    nome = ARTICOLO.get(signore, signore)
    return (f"{nome[0].upper() + nome[1:]}, che governa il segno della tua Luna, si trova nella "
            f"{T['casa_breve'][str(ps['casa'])]} contata dalla Luna: {T['signore_lagna_in_casa'][str(ps['casa'])]}.")


def componi_lunare(tema: dict, motivo: str | None, incertezza: dict) -> dict:
    """Lettura per chi non conosce l'ora di nascita: tutto parte dalla Luna (Chandra Lagna)."""
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    luna, sole = per_chiave["luna"], per_chiave["sole"]
    rm, rs = luna["rashi"], sole["rashi"]
    el_m, el_s = BASE["rashi"][rm]["elemento"], BASE["rashi"][rs]["elemento"]
    S = T["senza_ora"]
    punti = []

    t = T["luna"][rm]
    punti.append({
        "tema": "Luna", **t, "ponte": _ponte("luna", rm, motivo),
        "prova": (f"La tua Luna è in {rm} ({BASE['rashi'][rm]['italiano']}), nella nakshatra "
                  f"{luna['nakshatra']}: {T['nakshatra_luna'][luna['nakshatra']]}. {_luna_e_signore(per_chiave)}"),
    })

    t = T["frizione"][f"{el_s}-{el_m}"]
    prova = (f"Sole ({rs}) e Luna ({rm}) sono entrambi segni {ELEMENTO_DI[el_s]}." if el_s == el_m else
             f"Il tuo Sole è un segno {ELEMENTO_DI[el_s]} ({rs}), la tua Luna un segno {ELEMENTO_DI[el_m]} ({rm}).")
    punti.append({"tema": "Sole e Luna", **t, "prova": prova,
                  "ponte": _ponte("frizione", f"{el_s}-{el_m}", motivo)})

    note = [S["nota"]]
    if incertezza.get("luna"):
        a, b = incertezza["luna"]
        note.append(S["luna_cambia"].replace("{a}", a).replace("{b}", b).replace("{mezzo}", rm))
    elif incertezza.get("nakshatra"):
        a, b = incertezza["nakshatra"]
        note.append(S["nakshatra_cambia"].replace("{a}", a).replace("{b}", b).replace("{mezzo}", luna["nakshatra"]))

    if incertezza.get("mahadasha"):
        note.append(S["dasha_incerta"])
    else:
        punto = _punto_dasha(tema, motivo, con_antardasha=not incertezza.get("antardasha"))
        if punto:
            punti.append(punto)

    for i, p in enumerate(punti):
        p["numero"] = ROMANI[i]
    o = opzione(motivo)
    chiusura = dict(T["chiusura"])
    if o:
        chiusura["testo"] += " " + T["chiusura_motivo"][o["id"]]
    return {"apertura": o["apertura"] if o else "", "punti": punti, "chiusura": chiusura,
            "invito_testo": (T["invito_motivo"][o["id"]] if o else BASE["invito"]["testo"]) + " " + S["invito_aggiunta"],
            "nota": " ".join(note), "senza_ora": True, "date_indicative": S["date_indicative"]}


def _punto_dasha(tema: dict, motivo: str | None, con_antardasha: bool = True) -> dict | None:
    d = tema["dasha"]
    md = next((m for m in d["mahadasha"] if m["in_corso"]), None)
    ad = next((a for a in d["antardasha_corrente"] if a["in_corso"]), None) if con_antardasha else None
    if not md:
        return None
    t = T["dasha"][md["signore"]]
    svolta, prova = "", f"Mahadasha di {md['signore']}, dal {md['inizio'][:4]} al {md['fine'][:4]}"
    if ad:
        if ad["signore"] == md["signore"]:
            svolta = T["antardasha_stessa"]
        else:
            svolta = (T["antardasha_testo"].replace("{fine}", _mese_anno(ad["fine"]))
                      .replace("{pianeta}", ad["signore"]).replace("{clausola}", T["antardasha"][ad["signore"]]))
        prova += f" · sottofase (Antardasha) di {ad['signore']} fino a {_mese_anno(ad['fine'])}"
    return {"tema": "Il tempo che stai attraversando", **t, "svolta": svolta, "prova": prova + ".",
            "ponte": _ponte("dasha", md["signore"], motivo)}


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
    punto = _punto_dasha(tema, motivo)
    if punto:
        punti.append(punto)

    for i, p in enumerate(punti):
        p["numero"] = ROMANI[i]

    o = opzione(motivo)
    chiusura = dict(T["chiusura"])
    if o:
        chiusura["testo"] = chiusura["testo"] + " " + T["chiusura_motivo"][o["id"]]
    return {"apertura": o["apertura"] if o else "", "punti": punti, "chiusura": chiusura,
            "invito_testo": T["invito_motivo"][o["id"]] if o else ""}
