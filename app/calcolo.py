"""Calcolo del tema natale siderale (ayanamsa Lahiri, case per segno intero)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import swisseph as swe
from timezonefinder import TimezoneFinder

# Effemeridi Moshier: incluse nella libreria, non servono file esterni
# (precisione dell'ordine dell'arcosecondo, più che sufficiente per lo Jyotish).
FLAGS = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

_tf = TimezoneFinder()

RASHI = [
    ("Mesha", "Ariete"), ("Vrishabha", "Toro"), ("Mithuna", "Gemelli"),
    ("Karka", "Cancro"), ("Simha", "Leone"), ("Kanya", "Vergine"),
    ("Tula", "Bilancia"), ("Vrishchika", "Scorpione"), ("Dhanu", "Sagittario"),
    ("Makara", "Capricorno"), ("Kumbha", "Acquario"), ("Meena", "Pesci"),
]

NAKSHATRA = [
    ("Ashwini", "Ketu"), ("Bharani", "Venere"), ("Krittika", "Sole"),
    ("Rohini", "Luna"), ("Mrigashira", "Marte"), ("Ardra", "Rahu"),
    ("Punarvasu", "Giove"), ("Pushya", "Saturno"), ("Ashlesha", "Mercurio"),
    ("Magha", "Ketu"), ("Purva Phalguni", "Venere"), ("Uttara Phalguni", "Sole"),
    ("Hasta", "Luna"), ("Chitra", "Marte"), ("Swati", "Rahu"),
    ("Vishakha", "Giove"), ("Anuradha", "Saturno"), ("Jyeshtha", "Mercurio"),
    ("Mula", "Ketu"), ("Purva Ashadha", "Venere"), ("Uttara Ashadha", "Sole"),
    ("Shravana", "Luna"), ("Dhanishta", "Marte"), ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Giove"), ("Uttara Bhadrapada", "Saturno"), ("Revati", "Mercurio"),
]

# (chiave, nome italiano, nome sanscrito, sigla per la carta, id Swiss Ephemeris)
GRAHA = [
    ("sole", "Sole", "Surya", "SU", swe.SUN),
    ("luna", "Luna", "Chandra", "MO", swe.MOON),
    ("marte", "Marte", "Mangala", "MA", swe.MARS),
    ("mercurio", "Mercurio", "Budha", "ME", swe.MERCURY),
    ("giove", "Giove", "Guru", "JP", swe.JUPITER),
    ("venere", "Venere", "Shukra", "VE", swe.VENUS),
    ("saturno", "Saturno", "Shani", "SA", swe.SATURN),
]


class ErroreInput(ValueError):
    """Dati di nascita non validi."""


@dataclass
class DatiNascita:
    data: str            # "AAAA-MM-GG"
    ora: str             # "HH:MM" o "HH:MM:SS", ora locale del luogo di nascita
    lat: float
    lon: float
    fuso: str | None = None          # es. "Europe/Rome"; se assente, dedotto dalle coordinate
    offset_utc: float | None = None  # alternativa al fuso, in ore (es. 5.5); utile per date antiche
    nodo_vero: bool = False          # False = nodo medio (uso più diffuso), True = nodo vero
    lunare: bool = False             # True = carta lunare (Chandra Lagna): la Luna fa da prima casa


def _gradi_in_testo(g: float) -> str:
    d = int(g)
    m_float = (g - d) * 60
    m = int(m_float)
    s = int(round((m_float - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""


def _ora_utc(d: DatiNascita) -> tuple[datetime, str]:
    try:
        parti = [int(x) for x in d.ora.split(":")]
        while len(parti) < 3:
            parti.append(0)
        locale = datetime.strptime(d.data, "%Y-%m-%d").replace(
            hour=parti[0], minute=parti[1], second=parti[2])
    except (ValueError, IndexError):
        raise ErroreInput("Data o ora non valide: usa AAAA-MM-GG e HH:MM.")

    if not (-90 <= d.lat <= 90 and -180 <= d.lon <= 180):
        raise ErroreInput("Coordinate fuori intervallo.")

    if d.offset_utc is not None:
        tz = timezone(timedelta(hours=d.offset_utc))
        etichetta = f"UTC{d.offset_utc:+g}"
    else:
        nome = d.fuso or _tf.timezone_at(lat=d.lat, lng=d.lon)
        if not nome:
            raise ErroreInput("Non riesco a dedurre il fuso orario: indicalo con 'fuso' o 'offset_utc'.")
        try:
            tz = ZoneInfo(nome)
        except Exception:
            raise ErroreInput(f"Fuso orario sconosciuto: {nome}")
        etichetta = nome
    return locale.replace(tzinfo=tz).astimezone(timezone.utc), etichetta


def _posizione(lon_sid: float) -> dict:
    rashi_i = int(lon_sid // 30)
    nak_i = int(lon_sid // (360 / 27))
    pada = int((lon_sid % (360 / 27)) // (360 / 108)) + 1
    gradi = lon_sid % 30
    return {
        "longitudine": round(lon_sid, 6),
        "rashi_numero": rashi_i + 1,
        "rashi": RASHI[rashi_i][0],
        "segno": RASHI[rashi_i][1],
        "gradi_nel_segno": round(gradi, 4),
        "gradi_testo": _gradi_in_testo(gradi),
        "nakshatra": NAKSHATRA[nak_i][0],
        "nakshatra_signore": NAKSHATRA[nak_i][1],
        "pada": pada,
    }


# Vimshottari: ordine dei signori e durata in anni (totale 120)
DASHA = [("Ketu", 7), ("Venere", 20), ("Sole", 6), ("Luna", 10), ("Marte", 7),
         ("Rahu", 18), ("Giove", 16), ("Saturno", 19), ("Mercurio", 17)]
ANNO_GIORNI = 365.2425


def _aggiungi_anni(t: datetime, anni: float) -> datetime:
    return t + timedelta(days=anni * ANNO_GIORNI)


def vimshottari(lon_luna: float, nascita: datetime, adesso: datetime | None = None) -> dict:
    """Mahadasha dalla nascita per 120 anni, con le antardasha della mahadasha in corso."""
    adesso = adesso or datetime.now(timezone.utc)
    ampiezza = 360 / 27
    nak_i = int(lon_luna // ampiezza)
    trascorsa = (lon_luna % ampiezza) / ampiezza       # frazione del nakshatra già percorsa
    primo = [n for n, _ in NAKSHATRA].index(NAKSHATRA[nak_i][0]) % 9
    indice = [s for s, _ in DASHA].index(NAKSHATRA[nak_i][1])
    assert primo == indice  # il signore del nakshatra apre la sequenza

    # La prima mahadasha è iniziata "prima" della nascita, per la parte già trascorsa.
    inizio = _aggiungi_anni(nascita, -trascorsa * DASHA[indice][1])
    mahadasha = []
    for k in range(9):
        signore, anni = DASHA[(indice + k) % 9]
        fine = _aggiungi_anni(inizio, anni)
        mahadasha.append({
            "signore": signore,
            "anni": anni,
            "inizio": max(inizio, nascita).strftime("%Y-%m-%d"),
            "fine": fine.strftime("%Y-%m-%d"),
            "in_corso": inizio <= adesso < fine,
            "_inizio": inizio, "_fine": fine,
        })
        inizio = fine

    corrente = next((m for m in mahadasha if m["in_corso"]), None)
    antardasha = []
    if corrente:
        i0 = [s for s, _ in DASHA].index(corrente["signore"])
        t = corrente["_inizio"]
        for k in range(9):
            signore, anni = DASHA[(i0 + k) % 9]
            fine = _aggiungi_anni(t, corrente["anni"] * anni / 120)
            antardasha.append({
                "signore": signore,
                "inizio": t.strftime("%Y-%m-%d"),
                "fine": fine.strftime("%Y-%m-%d"),
                "in_corso": t <= adesso < fine,
            })
            t = fine

    for m in mahadasha:
        m.pop("_inizio"), m.pop("_fine")
    return {
        "sistema": "Vimshottari (anno di 365,2425 giorni)",
        "nakshatra_di_nascita": NAKSHATRA[nak_i][0],
        "saldo_alla_nascita_anni": round((1 - trascorsa) * DASHA[indice][1], 2),
        "mahadasha": mahadasha,
        "mahadasha_corrente": corrente["signore"] if corrente else None,
        "antardasha_corrente": antardasha,
    }


def calcola_tema(d: DatiNascita) -> dict:
    utc, fuso = _ora_utc(d)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    jd = swe.julday(utc.year, utc.month, utc.day,
                    utc.hour + utc.minute / 60 + utc.second / 3600)

    # Ascendente siderale (case per segno intero)
    _, ascmc = swe.houses_ex(jd, d.lat, d.lon, b"W", swe.FLG_SIDEREAL)
    lagna = _posizione(ascmc[0])
    lagna_i = lagna["rashi_numero"] - 1
    if d.lunare:   # ora di nascita sconosciuta: la Luna fa da Ascendente (Chandra Lagna)
        lagna_i = int(swe.calc_ut(jd, swe.MOON, FLAGS)[0][0] // 30)

    def casa(rashi_numero: int) -> int:
        return (rashi_numero - 1 - lagna_i) % 12 + 1

    pianeti = []
    for chiave, nome, sanscrito, sigla, pid in GRAHA:
        xx, _ = swe.calc_ut(jd, pid, FLAGS)
        p = _posizione(xx[0])
        p.update(chiave=chiave, nome=nome, sanscrito=sanscrito, sigla=sigla,
                 retrogrado=xx[3] < 0, casa=casa(p["rashi_numero"]))
        pianeti.append(p)

    nodo_id = swe.TRUE_NODE if d.nodo_vero else swe.MEAN_NODE
    xx, _ = swe.calc_ut(jd, nodo_id, FLAGS)
    for chiave, nome, sigla, lon in (("rahu", "Rahu", "RA", xx[0]),
                                     ("ketu", "Ketu", "KE", (xx[0] + 180) % 360)):
        p = _posizione(lon)
        p.update(chiave=chiave, nome=nome, sanscrito=nome, sigla=sigla,
                 retrogrado=True, casa=casa(p["rashi_numero"]))
        pianeti.append(p)

    # Le 12 case della carta nord-indiana: la casa 1 è sempre in alto al centro,
    # in ogni casa compare il numero del segno che la occupa.
    case = []
    for n in range(1, 13):
        rashi_i = (lagna_i + n - 1) % 12
        case.append({
            "casa": n,
            "rashi_numero": rashi_i + 1,
            "rashi": RASHI[rashi_i][0],
            "segno": RASHI[rashi_i][1],
            "pianeti": [p["sigla"] for p in pianeti if p["casa"] == n],
            # retrogradi da sottolineare (Rahu e Ketu lo sono sempre)
            "retrogradi": [p["sigla"] for p in pianeti if p["casa"] == n and p["retrogrado"]],
        })

    luna = next(p for p in pianeti if p["chiave"] == "luna")
    dasha = vimshottari(luna["longitudine"], utc)

    return {
        "dasha": dasha,
        "impostazioni": {
            "zodiaco": "siderale",
            "ayanamsa": "Lahiri (Chitrapaksha)",
            "ayanamsa_valore": _gradi_in_testo(swe.get_ayanamsa_ut(jd)),
            "case": "segno intero",
            "nodi": "veri" if d.nodo_vero else "medi",
            "fuso_usato": fuso,
            "ora_utc": utc.strftime("%Y-%m-%d %H:%M:%S"),
            "riferimento": "Chandra Lagna (carta lunare)" if d.lunare else "Lagna (Ascendente)",
        },
        "lagna": lagna,
        "pianeti": pianeti,
        "case": case,
    }
