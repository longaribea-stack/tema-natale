"""Compone la lettura di Ascendente, Luna e Sole a partire dal tema calcolato.

Per ognuno dei tre:
- il testo del segno (testi.json → rashi → <segno> → lagna/luna/sole)
- per Luna e Sole, la casa in cui si trovano (testi_lettura.json → luna_in_casa / sole_in_casa)
- il signore del segno: casa, segno, dignità, retrogradazione, combustione e pianeti accanto,
  con il testo del signore in quella casa (testi_lettura.json → signore_in_casa → <ruolo>)
"""
from __future__ import annotations

import json
from pathlib import Path

QUI = Path(__file__).parent
TESTI = json.loads((QUI / "testi.json").read_text(encoding="utf-8"))
LETTURA = json.loads((QUI / "testi_lettura.json").read_text(encoding="utf-8"))

# Signore di ogni segno, da Mesha a Meena
SIGNORE_SEGNO = ["marte", "venere", "mercurio", "luna", "sole", "mercurio",
                 "venere", "marte", "giove", "saturno", "saturno", "giove"]

ESALTAZIONE = {"sole": 0, "luna": 1, "marte": 9, "mercurio": 5, "giove": 3, "venere": 11, "saturno": 6}
CADUTA = {k: (v + 6) % 12 for k, v in ESALTAZIONE.items()}
DOMICILIO = {"sole": {4}, "luna": {3}, "marte": {0, 7}, "mercurio": {2, 5},
             "giove": {8, 11}, "venere": {1, 6}, "saturno": {9, 10}}
# Amicizie naturali secondo Parashara
AMICI = {"sole": {"luna", "marte", "giove"}, "luna": {"sole", "mercurio"},
         "marte": {"sole", "luna", "giove"}, "mercurio": {"sole", "venere"},
         "giove": {"sole", "luna", "marte"}, "venere": {"mercurio", "saturno"},
         "saturno": {"mercurio", "venere"}}
NEMICI = {"sole": {"venere", "saturno"}, "luna": set(), "marte": {"mercurio"},
          "mercurio": {"luna"}, "giove": {"mercurio", "venere"},
          "venere": {"sole", "luna"}, "saturno": {"sole", "luna", "marte"}}
# Distanza dal Sole entro cui un pianeta è "asta" (combusto); tra parentesi se retrogrado
COMBUSTIONE = {"luna": (12, 12), "marte": (17, 17), "mercurio": (14, 12),
               "giove": (11, 11), "venere": (10, 8), "saturno": (15, 15)}
FEMMINILI = {"luna", "venere"}
ARTICOLO = {"sole": "il Sole", "luna": "la Luna"}


def nome_con_articolo(chiave: str, nome: str) -> str:
    return ARTICOLO.get(chiave, nome)


def dignita(chiave: str, rashi_i: int) -> str:
    if chiave not in DOMICILIO:
        return "neutro"
    if ESALTAZIONE[chiave] == rashi_i:
        return "esaltato"
    if CADUTA[chiave] == rashi_i:
        return "caduta"
    if rashi_i in DOMICILIO[chiave]:
        return "domicilio"
    padrone = SIGNORE_SEGNO[rashi_i]
    if padrone in AMICI[chiave]:
        return "amico"
    if padrone in NEMICI[chiave]:
        return "nemico"
    return "neutro"


def combusto(p: dict, sole: dict) -> bool:
    if p["chiave"] not in COMBUSTIONE:
        return False
    distanza = abs((p["longitudine"] - sole["longitudine"] + 180) % 360 - 180)
    soglia = COMBUSTIONE[p["chiave"]][1 if p["retrogrado"] else 0]
    return distanza <= soglia


def _genere(testo: str, chiave: str) -> str:
    """Sostituisce {o} con la desinenza giusta (la Luna e Venere sono femminili)."""
    return testo.replace("{o}", "a" if chiave in FEMMINILI else "o")


def _ordinale(n: int) -> str:
    return f"{n}ª"


def lettura_signore(ruolo: str, segno_i: int, tema: dict, per_chiave: dict,
                    gia_descritti: dict | None = None) -> dict:
    chiave = SIGNORE_SEGNO[segno_i]
    p = per_chiave[chiave]
    g = LETTURA["graha"][chiave]
    casa = p["casa"]
    bhava = LETTURA["bhava"][str(casa)]
    segno_lord = p["rashi_numero"] - 1
    nome_segno = p["rashi"]
    dig = dignita(chiave, segno_lord)
    asta = combusto(p, per_chiave["sole"])
    nome = nome_con_articolo(chiave, g["nome"])
    Nome = nome[0].upper() + nome[1:]

    # Il pianeta di cui si parla è anche il signore del proprio segno (Luna in Karka, Sole in Simha)
    if (ruolo == "luna" and chiave == "luna") or (ruolo == "sole" and chiave == "sole"):
        return {
            "pianeta": g["nome"], "sanscrito": g["sanscrito"], "casa": casa,
            "bhava": bhava["nome"], "rashi": nome_segno, "dignita": dig,
            "retrogrado": False, "combusto": False, "accanto": [],
            "testo": LETTURA["signore_di_se"][ruolo],
        }

    gia_descritti = gia_descritti if gia_descritti is not None else {}
    base = {
        "pianeta": g["nome"], "sanscrito": g["sanscrito"], "casa": casa, "bhava": bhava["nome"],
        "rashi": nome_segno, "segno": TESTI["rashi"][nome_segno]["italiano"],
        "dignita": dig, "retrogrado": p["retrogrado"], "combusto": asta,
    }
    # Stesso signore già descritto per un altro punto (es. Ascendente e Sole entrambi governati da Venere)
    if chiave in gia_descritti:
        prima = gia_descritti[chiave]
        testo = (f"Anche {LETTURA['di_cosa'][ruolo].replace('del ', 'il ', 1)} è governato da {nome}: "
                 f"come hai letto per {LETTURA['nome_ruolo'][prima]}, si trova in {_ordinale(casa)} casa, "
                 f"in {nome_segno}. " + LETTURA["signore_in_casa"][ruolo][str(casa)])
        return {**base, "accanto": [], "testo": testo}
    gia_descritti[chiave] = ruolo

    frasi = [
        f"{Nome} ({g['sanscrito']}) è {'la signora' if chiave in FEMMINILI else 'il signore'} "
        f"{LETTURA['di_cosa'][ruolo]}: {g['natura']}.",
        f"Nel tuo tema si trova in {_ordinale(casa)} casa – {bhava['nome']}, {bhava['significato']} – "
        f"nel segno di {nome_segno} ({TESTI['rashi'][nome_segno]['italiano']}), "
        f"{LETTURA['colore_segno'][nome_segno]}.",
    ]
    if dig != "neutro":
        frasi.append(_genere(LETTURA["dignita"][dig], chiave).replace("{pianeta}", Nome))
    if p["retrogrado"]:
        frasi.append(_genere(LETTURA["retrogrado"], chiave).replace("{pianeta}", Nome))
    if asta:
        frasi.append(_genere(LETTURA["combusto"], chiave).replace("{pianeta}", Nome))

    accanto = [q for q in tema["pianeti"] if q["casa"] == casa and q["chiave"] != chiave]
    if accanto:
        pezzi = [f"{nome_con_articolo(q['chiave'], LETTURA['graha'][q['chiave']]['nome'])} "
                 f"({LETTURA['graha'][q['chiave']]['breve']})" for q in accanto]
        elenco = pezzi[0] if len(pezzi) == 1 else ", ".join(pezzi[:-1]) + " e " + pezzi[-1]
        verbo = "condivide" if len(pezzi) == 1 else "condividono"
        frasi.append(f"Con {'lei' if chiave in FEMMINILI else 'lui'} {verbo} la casa {elenco}: "
                     f"{LETTURA['congiunzione']}")

    # Tre paragrafi: chi è e dove si trova · in che condizione è · che cosa significa per te
    paragrafi = [" ".join(frasi[:2]), " ".join(frasi[2:]), LETTURA["signore_in_casa"][ruolo][str(casa)]]
    return {**base, "accanto": [q["nome"] for q in accanto],
            "testo": "\n\n".join(x for x in paragrafi if x)}


def sintesi(ruolo: str, pos: dict, tema: dict, gia_descritti: dict | None = None) -> dict:
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    rashi = pos["rashi"]
    r = TESTI["rashi"][rashi]
    info = TESTI["ruoli"][ruolo]
    out = {
        "titolo": info["titolo"], "sanscrito": info["sanscrito"],
        "sottotitolo": info["sottotitolo"], "intro": info["intro"],
        "rashi": rashi, "segno": pos["segno"], "gradi": pos["gradi_testo"],
        "nakshatra": pos["nakshatra"], "pada": pos["pada"],
        "elemento": r["elemento"], "modalita": r["modalita"], "signore_del_segno": r["signore"],
        "simbolo": r["simbolo"],
        "testo": r[ruolo]["testo"], "domanda": r[ruolo]["domanda"],
    }
    if ruolo == "lagna":            # nello Jyotish il Lagna è il corpo
        out["corpo"] = r["corpo"]
    else:
        casa = pos["casa"]
        out["casa"] = casa
        out["casa_nome"] = LETTURA["bhava"][str(casa)]["nome"]
        out["casa_testo"] = LETTURA[f"{ruolo}_in_casa"][str(casa)]
    out["signore"] = lettura_signore(ruolo, pos["rashi_numero"] - 1, tema, per_chiave, gia_descritti)
    return out


def letture(tema: dict) -> dict:
    """Ascendente e Luna: le due letture offerte gratuitamente."""
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    descritti: dict = {}
    out = {
        "lagna": sintesi("lagna", tema["lagna"], tema, descritti),
        "luna": sintesi("luna", per_chiave["luna"], tema, descritti),
    }
    for ruolo, s in out.items():
        varianti = LETTURA["accenno"][ruolo]
        if ruolo == "luna" and s["rashi"] == "Karka":      # la Luna è signora di sé: niente {pianeta}
            varianti = [v for v in varianti if "{pianeta}" not in v]
        scelta = varianti[(TESTI_ORDINE.index(s["rashi"]) + s["signore"]["casa"]) % len(varianti)]
        s["accenno"] = (scelta.replace("{pianeta}", nome_con_articolo(
            SIGNORE_SEGNO[TESTI_ORDINE.index(s["rashi"])], s["signore"]["pianeta"]))
            .replace("{casa}", _ordinale(s["signore"]["casa"])))
    return out


TESTI_ORDINE = list(TESTI["rashi"].keys())
