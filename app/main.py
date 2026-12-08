"""API Jyotish: tema natale siderale Lahiri con carta nord-indiana."""
from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from . import lettura, mailerlite
from .calcolo import DatiNascita, ErroreInput, calcola_tema
from .carta_svg import carta_svg

QUI = Path(__file__).parent
TESTI = json.loads((QUI / "testi.json").read_text(encoding="utf-8"))
SI = ("si", "sì", "true", "1", "yes")
EMAIL_OBBLIGATORIA = os.getenv("EMAIL_OBBLIGATORIA", "si").lower() in SI
# Iscrizione alla newsletter (con il manuale in regalo): facoltativa, salvo NEWSLETTER_OBBLIGATORIA=si
NEWSLETTER_OBBLIGATORIA = os.getenv("NEWSLETTER_OBBLIGATORIA", "no").lower() in SI

app = FastAPI(
    title="API Jyotish",
    description="Tema natale siderale (ayanamsa Lahiri), case per segno intero, carta nord-indiana, "
                "nakshatra e Vimshottari dasha.",
    version="2.0.0",
)

# Domini autorizzati a chiamare l'API dal browser (es. il tuo sito), separati da virgola.
origini = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origini, allow_methods=["GET", "POST"],
                   allow_headers=["*"])
app.mount("/static", StaticFiles(directory=QUI / "static"), name="static")

# Limite semplice contro l'abuso: massimo N calcoli ogni 10 minuti per indirizzo IP.
LIMITE = int(os.getenv("LIMITE_RICHIESTE", "30"))
_richieste: dict[str, deque] = defaultdict(deque)


def _controlla_limite(ip: str) -> None:
    ora = time.time()
    coda = _richieste[ip]
    while coda and ora - coda[0] > 600:
        coda.popleft()
    if len(coda) >= LIMITE:
        raise HTTPException(429, "Troppe richieste: riprova tra qualche minuto.")
    coda.append(ora)


class Richiesta(BaseModel):
    data: str = Field(..., examples=["1990-06-15"], description="Data di nascita, AAAA-MM-GG")
    ora: str = Field("12:00", examples=["14:30"], description="Ora locale di nascita, HH:MM")
    ora_sconosciuta: bool = Field(False, description="Ora non nota: carta e lettura partono dalla Luna")
    lat: float = Field(..., examples=[45.4642], description="Latitudine (nord positiva)")
    lon: float = Field(..., examples=[9.19], description="Longitudine (est positiva)")
    luogo: str | None = Field(None, examples=["Milano"], description="Solo descrittivo")
    fuso: str | None = Field(None, examples=["Europe/Rome"],
                             description="Fuso IANA; se omesso viene dedotto dalle coordinate")
    offset_utc: float | None = Field(None, description="In alternativa al fuso, scarto da UTC in ore")
    nodo_vero: bool = Field(False, description="Usa il nodo lunare vero invece di quello medio")
    includi_svg: bool = Field(True, description="Includi la carta in SVG nella risposta")
    # Dati per MailerLite
    nome: str | None = Field(None, max_length=80)
    email: EmailStr | None = None
    consenso_privacy: bool = False
    consenso_newsletter: bool = False
    motivo: str | None = Field(None, max_length=40, description="Risposta alla domanda iniziale (id)")
    sito_web: str | None = Field(None, description="Campo trappola per i bot: deve restare vuoto")


def _eta(data: str) -> int:
    from datetime import date
    try:
        n = date.fromisoformat(data)
    except ValueError:
        return 0
    oggi = date.today()
    return oggi.year - n.year - ((oggi.month, oggi.day) < (n.month, n.day))


def _calcola(req: Richiesta, ora: str | None = None) -> dict:
    try:
        return calcola_tema(DatiNascita(
            data=req.data, ora=ora or ("12:00" if req.ora_sconosciuta else req.ora), lat=req.lat, lon=req.lon,
            fuso=req.fuso, offset_utc=req.offset_utc, nodo_vero=req.nodo_vero, lunare=req.ora_sconosciuta))
    except ErroreInput as e:
        raise HTTPException(status_code=422, detail=str(e))


def _incertezza(req: Richiesta, tema: dict) -> dict:
    """Senza ora: che cosa cambia tra l'inizio e la fine del giorno di nascita."""
    inizio, fine = _calcola(req, "00:00"), _calcola(req, "23:59")
    def luna(t): return next(p for p in t["pianeti"] if p["chiave"] == "luna")
    def md(t): return t["dasha"]["mahadasha_corrente"]
    def ad(t): return next((a["signore"] for a in t["dasha"]["antardasha_corrente"] if a["in_corso"]), None)
    out = {}
    if luna(inizio)["rashi"] != luna(fine)["rashi"]:
        out["luna"] = (luna(inizio)["rashi"], luna(fine)["rashi"])
    if luna(inizio)["nakshatra"] != luna(fine)["nakshatra"]:
        out["nakshatra"] = (luna(inizio)["nakshatra"], luna(fine)["nakshatra"])
    if not (md(inizio) == md(fine) == md(tema)):
        out["mahadasha"] = True
    if not (ad(inizio) == ad(fine) == ad(tema)):
        out["antardasha"] = True
    return out


@app.post("/api/tema-natale")
def tema_natale(req: Richiesta, request: Request, background: BackgroundTasks) -> dict:
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0].strip()
    _controlla_limite(ip or "?")
    if req.sito_web:                       # compilato da un bot
        raise HTTPException(400, "Richiesta non valida.")
    if EMAIL_OBBLIGATORIA and not req.email:
        raise HTTPException(422, "Inserisci la tua email per ricevere il tema.")
    if req.email and not req.consenso_privacy:
        raise HTTPException(422, "Per continuare serve la presa visione dell'informativa privacy.")
    if req.email and NEWSLETTER_OBBLIGATORIA and not req.consenso_newsletter:
        raise HTTPException(422, "Per ricevere la lettura e il manuale in regalo, spunta anche l'iscrizione.")

    tema = _calcola(req)
    per_chiave = {p["chiave"]: p for p in tema["pianeti"]}
    luna, sole = per_chiave["luna"], per_chiave["sole"]
    d = tema["dasha"]

    risposta = {
        "nascita": {"data": req.data, "ora": None if req.ora_sconosciuta else req.ora,
                    "ora_sconosciuta": req.ora_sconosciuta, "luogo": req.luogo, "lat": req.lat, "lon": req.lon},
        **tema,
        "lettura": (lettura.componi_lunare(tema, req.motivo, _incertezza(req, tema)) if req.ora_sconosciuta
                    else lettura.componi(tema, req.motivo)),
        "invito": TESTI["invito"],
    }
    if req.includi_svg:
        risposta["carta_svg"] = carta_svg(tema, con_ascendente=not req.ora_sconosciuta)

    # A MailerLite arriva solo chi ha scelto il regalo (iscrizione alla newsletter) ed è maggiorenne,
    # come dice l'informativa privacy del sito. La lettura si mostra comunque a tuttə.
    if req.email and req.consenso_newsletter and _eta(req.data) >= 18:
        background.add_task(
            mailerlite.iscrivi, email=req.email, nome=req.nome, compleanno=req.data,
            ora="sconosciuta" if req.ora_sconosciuta else req.ora,
            luogo=req.luogo, ascendente="" if req.ora_sconosciuta else tema["lagna"]["rashi"], luna=luna["rashi"], sole=sole["rashi"],
            nakshatra=luna["nakshatra"], mahadasha=d["mahadasha_corrente"],
            newsletter=req.consenso_newsletter, ip=ip or None,
            motivo=(lettura.opzione(req.motivo) or {}).get("etichetta", ""))
    return risposta


@app.get("/api/carta.svg", response_class=Response)
def carta(data: str, ora: str, lat: float, lon: float,
          fuso: str | None = None, offset_utc: float | None = None,
          nodo_vero: bool = False) -> Response:
    tema = _calcola(Richiesta(data=data, ora=ora, lat=lat, lon=lon, fuso=fuso,
                              offset_utc=offset_utc, nodo_vero=nodo_vero))
    return Response(carta_svg(tema), media_type="image/svg+xml")


@app.get("/api/configurazione")
def configurazione() -> dict:
    """Usata dalla pagina per sapere se chiedere l'email."""
    return {"email_obbligatoria": EMAIL_OBBLIGATORIA, "newsletter_obbligatoria": NEWSLETTER_OBBLIGATORIA,
            "codice_sorgente": os.getenv("CODICE_SORGENTE_URL", "https://github.com/longaribea-stack/tema-natale"),
            "privacy_url": os.getenv("PRIVACY_URL", "https://beatricelongari.com/privacy-policy/")}


@app.get("/api/domanda")
def domanda() -> dict:
    """La domanda iniziale con le risposte e le schermate "specchio"."""
    return lettura.T["domanda_iniziale"]


@app.get("/api/salute")
def salute() -> dict:
    return {"stato": "ok", "mailerlite": mailerlite.configurato()}


@app.get("/", include_in_schema=False)
def pagina() -> FileResponse:
    return FileResponse(QUI / "static" / "index.html")
