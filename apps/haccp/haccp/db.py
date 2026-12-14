"""Verbinding met de database en het logboek."""
import logging
import sqlite3
from pathlib import Path

from flask import current_app, g, request, session

from .hulp import nu_utc

log = logging.getLogger("haccp")

STANDAARD_INSTELLINGEN = {
    # Na hoeveel minuten een medewerker een koeling, vriezer of vitrine opnieuw moet meten.
    "controle_wachten": "30",
    # Is de controlemeting na zoveel minuten nog niet gedaan, dan wordt het een afwijking.
    "controle_uiterlijk": "60",
    # Zoveel minuten na de openingstijd moet de opening klaar zijn.
    "opening_marge": "60",
    # Zoveel minuten na de sluitingstijd moet de sluiting klaar zijn.
    "sluiting_marge": "30",
}

# Grenzen uit de NVWA-checklist en de hygiënecodes. Kwaliteit kan ze aanpassen in Beheer.
STANDAARD_NORMEN = [
    ("kern-bereiden", "kern", "Bereiden (verhitten)", 75, None, 1),
    ("kern-opwarmen", "kern", "Opwarmen", 60, None, 2),
    ("kern-warmhouden", "kern", "Warmhouden", 60, None, 3),
    ("ontvangst-gekoeld", "ontvangst", "Gekoeld", None, 7, 1),
    ("ontvangst-diepvries", "ontvangst", "Diepvries", None, -18, 2),
    ("ontvangst-droog", "ontvangst", "Droog (geen temperatuur)", None, None, 3),
]


def db():
    if "db" not in g:
        con = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 15000")
        g.db = con
    return g.db


def sluit_db(_fout=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def maak_tabellen():
    con = db()
    con.execute("PRAGMA journal_mode = WAL")
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    con.executescript(schema)
    for sleutel, waarde in STANDAARD_INSTELLINGEN.items():
        con.execute("INSERT OR IGNORE INTO instellingen (sleutel, waarde) VALUES (?, ?)", (sleutel, waarde))
    con.executemany(
        "INSERT OR IGNORE INTO normen (sleutel, soort, naam, minimum, maximum, volgorde) VALUES (?, ?, ?, ?, ?, ?)",
        STANDAARD_NORMEN,
    )
    con.commit()


def instelling(sleutel):
    rij = db().execute("SELECT waarde FROM instellingen WHERE sleutel = ?", (sleutel,)).fetchone()
    if rij:
        return rij["waarde"]
    return STANDAARD_INSTELLINGEN.get(sleutel, "")


def instelling_getal(sleutel):
    try:
        return int(instelling(sleutel))
    except ValueError:
        return int(STANDAARD_INSTELLINGEN[sleutel])


def logboek(actie, details="", gebruiker=None, commit=True):
    """Schrijft een regel in het logboek van de app en naar de systeemlog (journald/syslog)."""
    wie = gebruiker or session.get("gebruiker") or "-"
    try:
        ip = request.remote_addr or ""
    except RuntimeError:
        ip = ""
    db().execute(
        "INSERT INTO logboek (tijd, gebruiker, actie, details, ip) VALUES (?, ?, ?, ?, ?)",
        (nu_utc(), wie, actie, details, ip),
    )
    if commit:
        db().commit()
    log.info("%s | %s | %s | %s", wie, actie, details, ip)
