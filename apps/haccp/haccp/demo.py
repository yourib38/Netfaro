"""Commando's voor de server: database maken, standaard inrichten en demodata.

    flask --app wsgi database-aanmaken
    flask --app wsgi standaard-inrichting
    flask --app wsgi demo-data --dagen 14
    flask --app wsgi demo-verwijderen

Demodata staat met demo=1 in de database en is met één commando weer weg.
"""
import random
import uuid
from datetime import timedelta

import click

from .db import db, maak_tabellen
from .hulp import klok, lokale_datum, naar_tekst, nu, vandaag

WINKEL_MEETPUNTEN = [
    ("Koelcel", "koeling", 0, 7),
    ("Vitrine banket", "vitrine", 0, 7),
    ("Vitrine maaltijden", "vitrine", 0, 7),
    ("Vriezer", "vriezer", None, -18),
]
FABRIEK_MEETPUNTEN = [
    ("Koelcel grondstoffen", "koeling", 0, 7),
    ("Koelcel eindproduct", "koeling", 0, 7),
    ("Vriescel", "vriezer", None, -18),
    ("Expeditiekoeling", "koeling", 0, 7),
]
WINKEL_TAKEN = [
    ("Handenwasplek: zeep, papier en desinfectie aanwezig", "opening"),
    ("Vitrines en toonbank schoon", "opening"),
    ("Snijmachine schoongemaakt en ontsmet", "sluiting"),
    ("Werkbanken en toonbank ontsmet", "sluiting"),
    ("Vloer gedweild", "sluiting"),
    ("Afval weggebracht", "sluiting"),
]
FABRIEK_TAKEN = [
    ("Hygiënesluis: zeep, papier en desinfectie aanwezig", "opening"),
    ("Productielijnen vrijgegeven na reiniging", "opening"),
    ("Productielijnen gereinigd", "sluiting"),
    ("Werkbanken ontsmet", "sluiting"),
    ("Vloeren gereinigd", "sluiting"),
]

MAATREGELEN = [
    "Producten overgezet naar de koelcel. Monteur gebeld.",
    "Deur stond open. Producten gecontroleerd, alles boven 7 °C weggegooid.",
    "Koeling ontdooid en opnieuw gestart. Producten verplaatst.",
]
AFHANDELINGEN = [
    "Monteur is geweest, thermostaat vervangen. Temperatuur weer goed.",
    "Gesproken met de filiaalmanager. Deurdranger wordt nagekeken.",
    "Producten afgeschreven in Odoo. Koeling weer op temperatuur.",
]


def standaard_inrichting(aantal_winkels=34):
    con = db()
    nieuw = 0
    vestigingen = [("FAB", "Fabriek", "fabriek", "06:00", "22:00")]
    vestigingen += [(f"W{i:02d}", f"Winkel {i:02d}", "winkel", "07:30", "18:00") for i in range(1, aantal_winkels + 1)]
    for code, naam, soort, opening, sluiting in vestigingen:
        if con.execute("SELECT 1 FROM vestigingen WHERE code = ?", (code,)).fetchone():
            continue
        nieuw += 1
        con.execute("INSERT INTO vestigingen (code, naam, soort, opening, sluiting) VALUES (?, ?, ?, ?, ?)",
                    (code, naam, soort, opening, sluiting))
        punten = FABRIEK_MEETPUNTEN if soort == "fabriek" else WINKEL_MEETPUNTEN
        for volgorde, (mp, mp_soort, minimum, maximum) in enumerate(punten, 1):
            con.execute("INSERT INTO meetpunten (vestiging, naam, soort, minimum, maximum, volgorde) VALUES (?,?,?,?,?,?)",
                        (code, mp, mp_soort, minimum, maximum, volgorde))
        taken = FABRIEK_TAKEN if soort == "fabriek" else WINKEL_TAKEN
        for volgorde, (taak, moment) in enumerate(taken, 1):
            con.execute("INSERT INTO schoonmaaktaken (vestiging, taak, moment, volgorde) VALUES (?,?,?,?)",
                        (code, taak, moment, volgorde))
    con.commit()
    return nieuw


def verwijder_demodata():
    con = db()
    aantal = con.execute("SELECT COUNT(*) FROM registraties WHERE demo = 1").fetchone()[0]
    con.execute("DELETE FROM correcties WHERE demo = 1 OR registratie_id IN (SELECT id FROM registraties WHERE demo = 1)")
    con.execute("DELETE FROM afwijkingen WHERE demo = 1 OR registratie_id IN (SELECT id FROM registraties WHERE demo = 1)")
    # Eerst de controlemetingen, dan de metingen waar ze naar verwijzen.
    con.execute("DELETE FROM registraties WHERE demo = 1 AND controle_van IS NOT NULL")
    con.execute("DELETE FROM registraties WHERE demo = 1")
    con.commit()
    return aantal


class _Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.con = db()
        self.teller = 0

    def registratie(self, **velden):
        rij = dict(uuid=str(uuid.uuid4()), uitkomst="goed", demo=1, offline=0, moment=None, meetpunt_id=None,
                   taak_id=None, norm=None, omschrijving=None, waarde=None, minimum=None, maximum=None, controles=None,
                   controle_van=None, maatregel=None, opmerking=None)
        rij.update(velden)
        rij["datum"] = lokale_datum(rij["gemeten_op"])
        rij["gemeten_op"] = naar_tekst(rij["gemeten_op"])
        rij["ontvangen_op"] = rij["gemeten_op"]
        k = list(rij)
        cur = self.con.execute(f"INSERT INTO registraties ({','.join(k)}) VALUES ({','.join('?' * len(k))})", [rij[x] for x in k])
        self.teller += 1
        return cur.lastrowid

    def waarde(self, soort, maximum):
        if soort == "vriezer":
            return round(min(self.r.gauss(-21, 1.1), -18.3), 1)
        basis = 3.4 if soort == "koeling" else 4.6
        return round(max(0.5, min(self.r.gauss(basis, 0.9), (maximum or 7) - 0.3)), 1)


def maak_demodata(dagen=14, seed=2404):
    """Registraties voor alle vestigingen, zodat het beheerpanel er uitziet als na een paar weken gebruik.
    Winkel 01 krijgt vandaag niets: daar laat je in de demo zelf zien hoe het invullen gaat."""
    m = _Maker(seed)
    r = m.r
    con = m.con
    t_nu = nu()
    vestigingen = con.execute("SELECT * FROM vestigingen WHERE actief = 1 ORDER BY code").fetchall()
    # Vandaag een paar vestigingen die achterlopen of een probleem hebben, zodat het panel iets laat zien.
    vandaag_te_laat = {"W17", "W29"}
    vandaag_half = {"W08"}
    vandaag_afwijking = {"W12"}
    vandaag_controle = {"W23"}

    for terug in range(dagen, -1, -1):
        dag = vandaag() - timedelta(days=terug)
        for v in vestigingen:
            code = v["code"]
            is_vandaag = terug == 0
            if is_vandaag and code == "W01":
                continue
            wie = f"demo.{code.lower()}@intern.kernvers.nl"
            naam = f"Demo {code}"
            punten = con.execute("SELECT * FROM meetpunten WHERE vestiging=? AND actief=1 ORDER BY volgorde", (code,)).fetchall()
            taken = con.execute("SELECT * FROM schoonmaaktaken WHERE vestiging=? AND actief=1", (code,)).fetchall()
            for moment in ("opening", "sluiting"):
                if is_vandaag and code in vandaag_te_laat and moment == "opening":
                    continue
                if not is_vandaag and r.random() < 0.015:
                    continue  # af en toe een vergeten ronde, dat zie je terug in de historie
                if moment == "opening":
                    start = klok(dag, v["opening"]) + timedelta(minutes=r.randint(4, 45))
                else:
                    start = klok(dag, v["sluiting"]) - timedelta(minutes=r.randint(10, 55))
                tijd = start
                for i, p in enumerate(punten):
                    tijd = tijd + timedelta(minutes=r.randint(1, 3))
                    if tijd > t_nu:
                        break
                    if is_vandaag and code in vandaag_half and i >= 2:
                        break
                    forceer = is_vandaag and moment == "opening" and i == 0 and code in vandaag_afwijking | vandaag_controle
                    uitschieter = forceer or r.random() < 0.02
                    if p["soort"] == "vriezer":
                        waarde = round(r.uniform(-16.5, -13.0), 1) if uitschieter else m.waarde("vriezer", p["maximum"])
                    else:
                        waarde = round(p["maximum"] + r.uniform(1.2, 3.8), 1) if uitschieter else m.waarde(p["soort"], p["maximum"])
                    basis = dict(soort="temperatuur", vestiging=code, moment=moment, meetpunt_id=p["id"],
                                 omschrijving=p["naam"], minimum=p["minimum"], maximum=p["maximum"],
                                 gebruiker=wie, gebruiker_naam=naam)
                    if not uitschieter:
                        m.registratie(gemeten_op=tijd, waarde=waarde, **basis)
                        continue
                    eerste = m.registratie(gemeten_op=tijd, waarde=waarde, uitkomst="controle", **basis)
                    controle_tijd = tijd + timedelta(minutes=r.randint(30, 42))
                    if is_vandaag and code in vandaag_controle:
                        continue  # controlemeting staat nog open
                    if controle_tijd > t_nu:
                        continue
                    nog_fout = (is_vandaag and code in vandaag_afwijking) or r.random() < 0.25
                    if not nog_fout:
                        m.registratie(gemeten_op=controle_tijd, waarde=m.waarde(p["soort"], p["maximum"]),
                                      controle_van=eerste, **basis)
                        continue
                    tweede_waarde = round(waarde + r.uniform(-0.6, 0.4), 1)
                    tweede = m.registratie(gemeten_op=controle_tijd, waarde=tweede_waarde, uitkomst="afwijking",
                                           controle_van=eerste, maatregel=r.choice(MAATREGELEN), **basis)
                    reden = (f"{p['naam']}: {str(tweede_waarde).replace('.', ',')} °C, ook bij de controlemeting "
                             f"(eerst {str(waarde).replace('.', ',')} °C)")
                    afgehandeld = not is_vandaag
                    con.execute(
                        """INSERT INTO afwijkingen (registratie_id, vestiging, reden, status, ontstaan_op, afgehandeld_door,
                           afgehandeld_naam, afgehandeld_op, afhandeling, demo) VALUES (?,?,?,?,?,?,?,?,?,1)""",
                        (tweede, code, reden, "afgehandeld" if afgehandeld else "open", naar_tekst(controle_tijd),
                         "demo.kwaliteit@intern.kernvers.nl" if afgehandeld else None,
                         "Demo Kwaliteit" if afgehandeld else None,
                         naar_tekst(controle_tijd + timedelta(hours=r.randint(2, 20))) if afgehandeld else None,
                         r.choice(AFHANDELINGEN) if afgehandeld else None))
                # Schoonmaak
                if is_vandaag and code in vandaag_half:
                    continue
                for t in taken:
                    if t["moment"] != moment or (not is_vandaag and r.random() < 0.02):
                        continue
                    tijd = tijd + timedelta(minutes=r.randint(2, 9))
                    if tijd > t_nu:
                        break
                    m.registratie(soort="schoonmaak", vestiging=code, moment=moment, taak_id=t["id"],
                                  omschrijving=t["taak"], gemeten_op=tijd, gebruiker=wie, gebruiker_naam=naam)
            # Ontvangst en kerntemperatuur in de winkels
            if v["soort"] != "winkel":
                continue
            levering = klok(dag, v["opening"]) + timedelta(minutes=r.randint(40, 120))
            if levering <= t_nu:
                m.registratie(soort="ontvangst", vestiging=code, norm="ontvangst-gekoeld", minimum=None, maximum=7,
                              omschrijving="Fabriek Kernvers: maaltijden en banket", waarde=round(r.uniform(2.4, 5.6), 1),
                              controles='{"verpakking": true, "datum": true}', gemeten_op=levering,
                              gebruiker=wie, gebruiker_naam=naam)
            opwarmen = klok(dag, "11:30") + timedelta(minutes=r.randint(0, 40))
            if opwarmen <= t_nu:
                m.registratie(soort="kern", vestiging=code, norm="kern-opwarmen", minimum=60, maximum=None,
                              omschrijving=r.choice(["Lasagne", "Stamppot boerenkool", "Kip-pasta", "Soep van de dag"]),
                              waarde=round(r.uniform(66, 82), 1), gemeten_op=opwarmen, gebruiker=wie, gebruiker_naam=naam)
    con.commit()
    return m.teller


def registreer_commandos(app):
    @app.cli.command("database-aanmaken")
    def database_aanmaken():
        """Maakt de tabellen (veilig om opnieuw te draaien)."""
        maak_tabellen()
        click.echo("Database klaar.")

    @app.cli.command("standaard-inrichting")
    @click.option("--winkels", default=34, help="Aantal winkels (W01 t/m W34).")
    def inrichting(winkels):
        """Maakt de fabriek en de winkels met standaard meetpunten en schoonmaaktaken."""
        maak_tabellen()
        click.echo(f"{standaard_inrichting(winkels)} vestigingen aangemaakt.")

    @app.cli.command("demo-data")
    @click.option("--dagen", default=14, help="Hoeveel dagen terug.")
    def demo_data(dagen):
        """Vult alle vestigingen met demoregistraties (niet Winkel 01 vandaag)."""
        maak_tabellen()
        standaard_inrichting()
        verwijder_demodata()
        click.echo(f"{maak_demodata(dagen)} demoregistraties gemaakt.")

    @app.cli.command("demo-verwijderen")
    def demo_verwijderen():
        """Verwijdert alle demoregistraties."""
        click.echo(f"{verwijder_demodata()} demoregistraties verwijderd.")
