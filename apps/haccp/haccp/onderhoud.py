"""Back-up, controle en opruimen. Draait via haccp-beheer en de systemd-timers op de server.

    sudo haccp-beheer backup                 elke nacht om 01:30 (haccp-backup.timer)
    sudo haccp-beheer backup-controleren     hersteltest: pakt de nieuwste back-up uit en controleert hem
    sudo haccp-beheer controleren            database, beveiliging en de keten van het logboek
    sudo haccp-beheer opruimen               laat zien wat ouder is dan de bewaartermijn
    sudo haccp-beheer opruimen --uitvoeren   verwijdert dat ook (eens per maand, haccp-opruimen.timer)
"""
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from datetime import date, timedelta
from pathlib import Path

from flask import current_app

from .db import TRIGGER_NAMEN, bewaarjaren, controleer_keten, db, instelling, logboek, verbind
from .hulp import lokaal, naar_tekst, nu, nu_utc, vandaag

BACKUP_BESTAND = "laatste.json"
TABELLEN = ("vestigingen", "meetpunten", "schoonmaaktaken", "registraties", "correcties", "afwijkingen", "logboek")


def backup_map():
    return Path(current_app.config["BACKUP_MAP"])


def _sha256(pad):
    h = hashlib.sha256()
    with open(pad, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def _aantallen(con):
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABELLEN}


def maak_backup(bewaar_dagen=35):
    """Maakt een kopie van de draaiende database (SQLite online backup), controleert die en pakt hem in."""
    map_ = backup_map()
    map_.mkdir(parents=True, exist_ok=True)
    stempel = lokaal(nu()).strftime("%Y-%m-%d-%H%M")
    kopie = map_ / f".haccp-{stempel}.db"
    doel = map_ / f"haccp-{stempel}.db.gz"

    bron = sqlite3.connect(current_app.config["DATABASE"], timeout=30)
    doel_con = sqlite3.connect(kopie)
    bron.backup(doel_con)
    bron.close()
    doel_con.row_factory = sqlite3.Row
    integriteit = doel_con.execute("PRAGMA integrity_check").fetchone()[0]
    aantallen = _aantallen(doel_con)
    doel_con.close()

    with open(kopie, "rb") as invoer, gzip.open(doel, "wb", compresslevel=6) as uitvoer:
        shutil.copyfileobj(invoer, uitvoer)
    kopie.unlink()
    os.chmod(doel, 0o640)
    som = _sha256(doel)
    (map_ / (doel.name + ".sha256")).write_text(f"{som}  {doel.name}\n", encoding="utf-8")

    # Oude back-ups op deze server weg. Veeam bewaart de VM (met deze map) langer, ook buiten het pand.
    grens = nu().timestamp() - bewaar_dagen * 86400
    weg = 0
    for oud in map_.glob("haccp-*.db.gz"):
        if oud.stat().st_mtime < grens:
            oud.unlink()
            Path(str(oud) + ".sha256").unlink(missing_ok=True)
            weg += 1

    aantal_regels, fout_id = controleer_keten(db())
    status = dict(
        tijd=nu_utc(), bestand=doel.name, grootte=doel.stat().st_size, sha256=som,
        integriteit=integriteit, aantallen=aantallen, logboek_regels=aantal_regels,
        logboek_keten="ok" if fout_id is None else f"fout bij regel {fout_id}",
        aantal_backups=len(list(map_.glob("haccp-*.db.gz"))), verwijderd=weg, bewaar_dagen=bewaar_dagen,
    )
    tijdelijk = map_ / (BACKUP_BESTAND + ".tmp")
    tijdelijk.write_text(json.dumps(status, indent=2), encoding="utf-8")
    tijdelijk.replace(map_ / BACKUP_BESTAND)
    logboek("back-up gemaakt", f"{doel.name}, {round(doel.stat().st_size / 1024)} kB, controle: {integriteit}, "
                               f"logboek: {status['logboek_keten']}", gebruiker="systeem")
    return status


def backup_status():
    """Wat het beheerpanel en Zabbix laten zien over de laatste back-up."""
    try:
        status = json.loads((backup_map() / BACKUP_BESTAND).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    tijd = lokaal(status.get("tijd"))
    status["leeftijd_uur"] = round((nu() - tijd).total_seconds() / 3600, 1) if tijd else None
    status["ok"] = (status["leeftijd_uur"] is not None and status["leeftijd_uur"] <= 26
                    and status.get("integriteit") == "ok" and status.get("logboek_keten") == "ok")
    return status


def controleer_backup(bestand=None):
    """Hersteltest: pakt een back-up uit in een tijdelijke map en kijkt of hij bruikbaar is."""
    map_ = backup_map()
    if bestand:
        pad = Path(bestand)
        if not pad.is_absolute():
            pad = map_ / pad
    else:
        lijst = sorted(map_.glob("haccp-*.db.gz"))
        if not lijst:
            return {"ok": False, "melding": f"Geen back-ups gevonden in {map_}"}
        pad = lijst[-1]
    uitslag = {"bestand": str(pad)}
    som_bestand = Path(str(pad) + ".sha256")
    if som_bestand.exists():
        verwacht = som_bestand.read_text(encoding="utf-8").split()[0]
        uitslag["sha256"] = "ok" if verwacht == _sha256(pad) else "KLOPT NIET"
    with tempfile.TemporaryDirectory() as tmp:
        uitgepakt = Path(tmp) / "haccp.db"
        with gzip.open(pad, "rb") as invoer, open(uitgepakt, "wb") as uitvoer:
            shutil.copyfileobj(invoer, uitvoer)
        con = verbind(str(uitgepakt))
        uitslag["integriteit"] = con.execute("PRAGMA integrity_check").fetchone()[0]
        uitslag["aantallen"] = _aantallen(con)
        laatste = con.execute("SELECT MAX(gemeten_op) FROM registraties").fetchone()[0]
        uitslag["laatste_registratie"] = lokaal(laatste).strftime("%d-%m-%Y %H:%M") if laatste else "-"
        regels, fout_id = controleer_keten(con)
        uitslag["logboek_keten"] = "ok" if fout_id is None else f"fout bij regel {fout_id}"
        con.close()
    uitslag["ok"] = uitslag["integriteit"] == "ok" and uitslag["logboek_keten"] == "ok" and uitslag.get("sha256", "ok") == "ok"
    return uitslag


def controleer_database():
    """Is de database heel, staan alle beveiligingen erop en klopt het logboek?"""
    con = db()
    integriteit = con.execute("PRAGMA integrity_check").fetchone()[0]
    aanwezig = {r["name"] for r in con.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
    ontbreekt = [t for t in TRIGGER_NAMEN if t not in aanwezig]
    regels, fout_id = controleer_keten(con)
    return dict(integriteit=integriteit, triggers_ontbreken=ontbreekt, logboek_regels=regels,
                logboek_keten="ok" if fout_id is None else f"fout bij regel {fout_id}",
                ok=integriteit == "ok" and not ontbreekt and fout_id is None)


def bewaargrens(con=None):
    """Alles van voor deze datum valt buiten de bewaartermijn."""
    jaren = bewaarjaren(con)
    vandaag_d = vandaag()
    try:
        return vandaag_d.replace(year=vandaag_d.year - jaren)
    except ValueError:  # 29 februari
        return vandaag_d.replace(year=vandaag_d.year - jaren, day=28)


def opruimen(uitvoeren=False):
    """Verwijdert wat ouder is dan de bewaartermijn. Zonder uitvoeren=True alleen tellen."""
    con = db()
    grens = bewaargrens(con).isoformat()
    oud = "SELECT id FROM registraties WHERE datum < :g AND demo = 0"
    # Een oude meting blijft staan als een nieuwere controlemeting ernaar verwijst.
    telling = dict(
        registraties=con.execute(f"SELECT COUNT(*) FROM ({oud})", {"g": grens}).fetchone()[0],
        correcties=con.execute(f"SELECT COUNT(*) FROM correcties WHERE registratie_id IN ({oud})", {"g": grens}).fetchone()[0],
        afwijkingen=con.execute(f"SELECT COUNT(*) FROM afwijkingen WHERE registratie_id IN ({oud})", {"g": grens}).fetchone()[0],
        logboek=con.execute("SELECT COUNT(*) FROM logboek WHERE tijd < :g", {"g": grens}).fetchone()[0],
    )
    if not uitvoeren or not any(telling.values()):
        return grens, telling
    con.execute(f"DELETE FROM correcties WHERE registratie_id IN ({oud})", {"g": grens})
    con.execute(f"DELETE FROM afwijkingen WHERE registratie_id IN ({oud})", {"g": grens})
    con.execute(f"""DELETE FROM registraties WHERE id IN ({oud}) AND controle_van IS NOT NULL""", {"g": grens})
    con.execute(f"""DELETE FROM registraties WHERE id IN ({oud})
                    AND NOT EXISTS (SELECT 1 FROM registraties c WHERE c.controle_van = registraties.id)""", {"g": grens})
    laatste_oud = con.execute("SELECT hash FROM logboek WHERE tijd < :g ORDER BY id DESC LIMIT 1", {"g": grens}).fetchone()
    if laatste_oud:
        # Het anker: de keten van het logboek begint daarna bij deze hash.
        con.execute("INSERT OR REPLACE INTO instellingen (sleutel, waarde) VALUES ('logboek_anker', ?)", (laatste_oud["hash"],))
        con.execute("DELETE FROM logboek WHERE tijd < :g", {"g": grens})
    con.commit()
    logboek("opgeruimd", f"ouder dan {grens} ({bewaarjaren(con)} jaar): " + ", ".join(f"{k} {v}" for k, v in telling.items()),
            gebruiker="systeem")
    return grens, telling


def overzicht_bewaren():
    """Cijfers voor het scherm Bewaren en back-up."""
    con = db()
    oudste = con.execute("SELECT MIN(datum) FROM registraties WHERE demo = 0").fetchone()[0]
    try:
        grootte = os.path.getsize(current_app.config["DATABASE"])
    except OSError:
        grootte = None
    return dict(
        jaren=bewaarjaren(con),
        grens=bewaargrens(con),
        oudste=date.fromisoformat(oudste) if oudste else None,
        registraties=con.execute("SELECT COUNT(*) FROM registraties WHERE demo = 0").fetchone()[0],
        demo=con.execute("SELECT COUNT(*) FROM registraties WHERE demo = 1").fetchone()[0],
        correcties=con.execute("SELECT COUNT(*) FROM correcties WHERE demo = 0").fetchone()[0],
        logboek=con.execute("SELECT COUNT(*) FROM logboek").fetchone()[0],
        grootte=grootte,
        backup=backup_status(),
        anker=bool(instelling("logboek_anker", con)),
    )


def registreer(app):
    import click

    @app.cli.command("backup")
    @click.option("--dagen", default=35, help="Zoveel dagen blijven back-ups op deze server staan.")
    def backup_cmd(dagen):
        """Maakt een back-up van de database in HACCP_BACKUP_MAP."""
        s = maak_backup(dagen)
        click.echo(f"Back-up: {s['bestand']} ({round(s['grootte'] / 1024)} kB)")
        click.echo(f"Controle database: {s['integriteit']}, logboek: {s['logboek_keten']}")
        click.echo(f"Back-ups op deze server: {s['aantal_backups']} (oudere dan {dagen} dagen verwijderd: {s['verwijderd']})")
        if s["integriteit"] != "ok" or s["logboek_keten"] != "ok":
            raise SystemExit(1)

    @app.cli.command("backup-controleren")
    @click.option("--bestand", default=None, help="Bestandsnaam van de back-up. Leeg = de nieuwste.")
    def backup_controleren_cmd(bestand):
        """Hersteltest: pakt een back-up uit en controleert hem."""
        u = controleer_backup(bestand)
        if "melding" in u:
            click.echo(u["melding"])
            raise SystemExit(1)
        click.echo(f"Back-up: {u['bestand']}")
        if "sha256" in u:
            click.echo(f"Controlesom: {u['sha256']}")
        click.echo(f"Database: {u['integriteit']}")
        click.echo(f"Logboek: {u['logboek_keten']}")
        click.echo(f"Laatste registratie: {u['laatste_registratie']}")
        click.echo("Aantallen: " + ", ".join(f"{k} {v}" for k, v in u["aantallen"].items()))
        click.echo("Uitslag: " + ("GOED, deze back-up is terug te zetten." if u["ok"] else "NIET GOED"))
        if not u["ok"]:
            raise SystemExit(1)

    @app.cli.command("controleren")
    def controleren_cmd():
        """Controleert de database, de beveiliging (triggers) en de keten van het logboek."""
        u = controleer_database()
        click.echo(f"Database: {u['integriteit']}")
        click.echo("Beveiliging: " + ("alles aanwezig" if not u["triggers_ontbreken"] else "ONTBREEKT: " + ", ".join(u["triggers_ontbreken"])))
        click.echo(f"Logboek: {u['logboek_regels']} regels, keten {u['logboek_keten']}")
        logboek("controle", f"database {u['integriteit']}, logboek {u['logboek_keten']}", gebruiker="systeem")
        if not u["ok"]:
            raise SystemExit(1)

    @app.cli.command("opruimen")
    @click.option("--uitvoeren", is_flag=True, help="Echt verwijderen. Zonder deze optie wordt alleen geteld.")
    def opruimen_cmd(uitvoeren):
        """Verwijdert gegevens die ouder zijn dan de bewaartermijn."""
        grens, telling = opruimen(uitvoeren)
        click.echo(f"Bewaartermijn: alles vanaf {grens} blijft staan.")
        click.echo("Ouder dan dat: " + ", ".join(f"{k} {v}" for k, v in telling.items()))
        if not uitvoeren and any(telling.values()):
            click.echo("Niets verwijderd. Gebruik --uitvoeren om dit te verwijderen.")
