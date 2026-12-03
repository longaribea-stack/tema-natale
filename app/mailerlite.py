"""Invio delle iscrizioni a MailerLite (API "connect", la versione attuale)."""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

import httpx

log = logging.getLogger("mailerlite")

API_URL = os.getenv("MAILERLITE_API_URL", "https://connect.mailerlite.com/api")


def configurato() -> bool:
    return bool(os.getenv("MAILERLITE_API_KEY"))


def iscrivi(*, email: str, nome: str | None, compleanno: str, ora: str, luogo: str | None,
            ascendente: str, luna: str, sole: str, nakshatra: str, mahadasha: str | None,
            newsletter: bool, ip: str | None, motivo: str = "") -> bool:
    """Crea o aggiorna il contatto. Restituisce True se MailerLite ha accettato.

    I campi personalizzati devono esistere in MailerLite con queste chiavi;
    quelli che non esistono vengono semplicemente ignorati da MailerLite.
    """
    chiave = os.getenv("MAILERLITE_API_KEY")
    if not chiave:
        log.info("MailerLite non configurato: contatto non inviato")
        return False

    gruppi = [g for g in (os.getenv("MAILERLITE_GRUPPO_TEMA"),
                          os.getenv("MAILERLITE_GRUPPO_NEWSLETTER") if newsletter else None) if g]
    adesso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    corpo: dict = {
        "email": email,
        "fields": {
            "name": nome or "",
            "compleanno": compleanno,          # campo di tipo data: AAAA-MM-GG
            "ora_nascita": ora,
            "luogo_nascita": luogo or "",
            "ascendente": ascendente,
            "luna": luna,
            "sole": sole,
            "nakshatra": nakshatra,
            "mahadasha": mahadasha or "",
            "consenso_marketing": "si" if newsletter else "no",
            "motivo": motivo,          # risposta alla domanda iniziale
        },
        "groups": gruppi,
    }
    if ip:
        corpo["ip_address"] = ip
    if newsletter:
        corpo["opted_in_at"] = adesso
        if ip:
            corpo["optin_ip"] = ip

    try:
        r = httpx.post(f"{API_URL}/subscribers", json=corpo, timeout=10, headers={
            "Authorization": f"Bearer {chiave}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
    except httpx.HTTPError as e:
        log.error("MailerLite non raggiungibile: %s", e)
        return False
    if r.status_code in (200, 201):
        return True
    log.error("MailerLite ha rifiutato il contatto (%s): %s", r.status_code, r.text[:300])
    return False
