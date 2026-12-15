"""Verbinding met de database, het logboek en de bescherming van de gegevens.

Wat de database zelf afdwingt (triggers, ook als iemand met de hand in de database werkt):
- een registratie, correctie of afgehandelde afwijking kan niet meer worden gewijzigd;
- niets uit de bewaartermijn (standaard 8 jaar, minimaal 7) kan worden verwijderd. Alleen demodata wel;
- elke regel in het logboek krijgt een vingerafdruk (hash) die ook de vorige regel bevat.
  Wordt er een regel aangepast of weggehaald, dan klopt de keten niet meer (haccp-beheer controleren).
"""
import hashlib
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
    # Zo lang blijven registraties, correcties, afwijkingen en het logboek bewaard (eis Kernvers: 7 à 8 jaar).
    "bewaartermijn_jaren": "8",
}
TIJD_INSTELLINGEN = ("controle_wachten", "controle_uiterlijk", "opening_marge", "sluiting_marge")
MINIMUM_BEWAARJAREN = 7

# Grenzen uit de NVWA-checklist en de hygiënecodes. Kwaliteit kan ze aanpassen in Beheer.
STANDAARD_NORMEN = [
    ("kern-bereiden", "kern", "Bereiden (verhitten)", 75, None, 1),
    ("kern-opwarmen", "kern", "Opwarmen", 60, None, 2),
    ("kern-warmhouden", "kern", "Warmhouden", 60, None, 3),
    ("ontvangst-gekoeld", "ontvangst", "Gekoeld", None, 7, 1),
    ("ontvangst-diepvries", "ontvangst", "Diepvries", None, -18, 2),
    ("ontvangst-droog", "ontvangst", "Droog (geen temperatuur)", None, None, 3),
]

# Kolommen die er later bij zijn gekomen. Bestaande databases krijgen ze bij het bijwerken.
NIEUWE_KOLOMMEN = [
    ("registraties", "bron", "TEXT NOT NULL DEFAULT 'app'"),   # app of papier
    ("registraties", "papier_door", "TEXT"),                    # naam op de papieren lijst
    ("logboek", "hash", "TEXT"),
]

# De bewaartermijn in jaren, nooit minder dan 7. Gebruikt in de triggers.
_JAREN = (f"(SELECT max({MINIMUM_BEWAARJAREN}, CAST(COALESCE((SELECT waarde FROM instellingen "
          "WHERE sleutel = 'bewaartermijn_jaren'), '8') AS INTEGER)))")
_GRENS = f"date('now', '-' || {_JAREN} || ' years')"

TRIGGERS = f"""
CREATE TRIGGER IF NOT EXISTS registratie_niet_wijzigen BEFORE UPDATE ON registraties
BEGIN SELECT RAISE(ABORT, 'Een registratie kan niet worden gewijzigd. Maak een correctie.'); END;

CREATE TRIGGER IF NOT EXISTS registratie_bewaren BEFORE DELETE ON registraties
WHEN OLD.demo = 0 AND OLD.datum >= {_GRENS}
BEGIN SELECT RAISE(ABORT, 'Deze registratie valt binnen de bewaartermijn.'); END;

CREATE TRIGGER IF NOT EXISTS correctie_niet_wijzigen BEFORE UPDATE ON correcties
BEGIN SELECT RAISE(ABORT, 'Een correctie kan niet worden gewijzigd.'); END;

CREATE TRIGGER IF NOT EXISTS correctie_bewaren BEFORE DELETE ON correcties
WHEN OLD.demo = 0 AND OLD.tijd >= {_GRENS}
BEGIN SELECT RAISE(ABORT, 'Deze correctie valt binnen de bewaartermijn.'); END;

CREATE TRIGGER IF NOT EXISTS afwijking_niet_wijzigen BEFORE UPDATE ON afwijkingen
WHEN OLD.status = 'afgehandeld'
BEGIN SELECT RAISE(ABORT, 'Een afgehandelde afwijking kan niet worden gewijzigd.'); END;

CREATE TRIGGER IF NOT EXISTS afwijking_bewaren BEFORE DELETE ON afwijkingen
WHEN OLD.demo = 0 AND OLD.ontstaan_op >= {_GRENS}
BEGIN SELECT RAISE(ABORT, 'Deze afwijking valt binnen de bewaartermijn.'); END;

CREATE TRIGGER IF NOT EXISTS logboek_niet_wijzigen BEFORE UPDATE ON logboek
WHEN OLD.hash IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Het logboek kan niet worden gewijzigd.'); END;

CREATE TRIGGER IF NOT EXISTS logboek_bewaren BEFORE DELETE ON logboek
WHEN OLD.tijd >= {_GRENS}
BEGIN SELECT RAISE(ABORT, 'Deze logregel valt binnen de bewaartermijn.'); END;

CREATE TRIGGER IF NOT EXISTS bewaartermijn_minimaal BEFORE UPDATE ON instellingen
WHEN NEW.sleutel = 'bewaartermijn_jaren' AND CAST(NEW.waarde AS INTEGER) < {MINIMUM_BEWAARJAREN}
BEGIN SELECT RAISE(ABORT, 'De bewaartermijn is minimaal {MINIMUM_BEWAARJAREN} jaar.'); END;

CREATE TRIGGER IF NOT EXISTS bewaartermijn_minimaal_nieuw BEFORE INSERT ON instellingen
WHEN NEW.sleutel = 'bewaartermijn_jaren' AND CAST(NEW.waarde AS INTEGER) < {MINIMUM_BEWAARJAREN}
BEGIN SELECT RAISE(ABORT, 'De bewaartermijn is minimaal {MINIMUM_BEWAARJAREN} jaar.'); END;
"""
TRIGGER_NAMEN = [regel.split()[5] for regel in TRIGGERS.splitlines() if regel.startswith("CREATE TRIGGER")]


def logboek_hash(vorige, tijd, gebruiker, actie, details, ip):
    """Vingerafdruk van een logregel, inclusief die van de regel ervoor."""
    tekst = "\x1f".join(str(x if x is not None else "") for x in (vorige, tijd, gebruiker, actie, details, ip))
    return hashlib.sha256(tekst.encode("utf-8")).hexdigest()


def verbind(pad):
    con = sqlite3.connect(pad, timeout=15)
    con.row_factory = sqlite3.Row
    # Schrijven begint meteen met een slot op de database. Zo lezen twee workers nooit dezelfde
    # 'vorige hash' van het logboek.
    con.isolation_level = "IMMEDIATE"
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 15000")
    con.create_function("haccp_hash", 6, logboek_hash, deterministic=True)
    return con


def db():
    if "db" not in g:
        g.db = verbind(current_app.config["DATABASE"])
    return g.db


def sluit_db(_fout=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()


def maak_tabellen():
    """Maakt de tabellen, of werkt een bestaande database bij. Veilig om opnieuw te draaien."""
    con = db()
    con.execute("PRAGMA journal_mode = WAL")
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    con.executescript(schema)
    for tabel, kolom, soort in NIEUWE_KOLOMMEN:
        bestaand = {r["name"] for r in con.execute(f"PRAGMA table_info({tabel})")}
        if kolom not in bestaand:
            con.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {soort}")
    con.commit()
    for sleutel, waarde in STANDAARD_INSTELLINGEN.items():
        con.execute("INSERT OR IGNORE INTO instellingen (sleutel, waarde) VALUES (?, ?)", (sleutel, waarde))
    con.executemany(
        "INSERT OR IGNORE INTO normen (sleutel, soort, naam, minimum, maximum, volgorde) VALUES (?, ?, ?, ?, ?, ?)",
        STANDAARD_NORMEN,
    )
    con.commit()
    _keten_aanvullen(con)
    con.executescript(TRIGGERS)
    con.commit()


def _keten_aanvullen(con):
    """Logregels van voor versie 1.2 hebben nog geen hash. Die krijgen ze één keer, in volgorde."""
    open_rijen = con.execute("SELECT * FROM logboek WHERE hash IS NULL ORDER BY id").fetchall()
    if not open_rijen:
        return
    vorige_rij = con.execute("SELECT hash FROM logboek WHERE hash IS NOT NULL AND id < ? ORDER BY id DESC LIMIT 1",
                             (open_rijen[0]["id"],)).fetchone()
    vorige = vorige_rij["hash"] if vorige_rij else instelling("logboek_anker", con) or ""
    for r in open_rijen:
        vorige = logboek_hash(vorige, r["tijd"], r["gebruiker"], r["actie"], r["details"], r["ip"])
        con.execute("UPDATE logboek SET hash = ? WHERE id = ?", (vorige, r["id"]))
    con.commit()


def controleer_keten(con):
    """Rekent de keten van het logboek na. Geeft (aantal regels, id van de eerste fout of None)."""
    vorige = instelling("logboek_anker", con) or ""
    aantal = 0
    for r in con.execute("SELECT * FROM logboek ORDER BY id"):
        aantal += 1
        verwacht = logboek_hash(vorige, r["tijd"], r["gebruiker"], r["actie"], r["details"], r["ip"])
        if r["hash"] != verwacht:
            return aantal, r["id"]
        vorige = r["hash"]
    return aantal, None


def instelling(sleutel, con=None):
    rij = (con or db()).execute("SELECT waarde FROM instellingen WHERE sleutel = ?", (sleutel,)).fetchone()
    if rij:
        return rij["waarde"]
    return STANDAARD_INSTELLINGEN.get(sleutel, "")


def instelling_getal(sleutel):
    try:
        return int(instelling(sleutel))
    except ValueError:
        return int(STANDAARD_INSTELLINGEN[sleutel])


def bewaarjaren(con=None):
    try:
        return max(MINIMUM_BEWAARJAREN, int(instelling("bewaartermijn_jaren", con)))
    except ValueError:
        return int(STANDAARD_INSTELLINGEN["bewaartermijn_jaren"])


def logboek(actie, details="", gebruiker=None, commit=True):
    """Schrijft een regel in het logboek van de app en naar de systeemlog (journald, daarna de logserver)."""
    wie = gebruiker or session.get("gebruiker") or "-"
    try:
        ip = request.remote_addr or ""
    except RuntimeError:
        ip = ""
    tijd = nu_utc()
    db().execute(
        """INSERT INTO logboek (tijd, gebruiker, actie, details, ip, hash)
           SELECT :tijd, :wie, :actie, :details, :ip,
                  haccp_hash(COALESCE((SELECT hash FROM logboek ORDER BY id DESC LIMIT 1),
                                      (SELECT waarde FROM instellingen WHERE sleutel = 'logboek_anker'), ''),
                             :tijd, :wie, :actie, :details, :ip)""",
        dict(tijd=tijd, wie=wie, actie=actie, details=details, ip=ip),
    )
    if commit:
        db().commit()
    log.info("%s | %s | %s | %s", wie, actie, details, ip)
