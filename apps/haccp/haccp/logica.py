"""Regels van de HACCP-registratie.

Valt een temperatuur buiten de grens, dan:
1. vraagt de app om één controlemeting (koeling, vriezer en vitrine na 30 minuten, kern en ontvangst meteen);
2. is de controlemeting goed, dan is het klaar;
3. is de controlemeting ook fout, dan is het een afwijking: maatregel verplicht, rood in het beheerpanel
   en een melding via PIM+, die in Zammad een ticket maakt;
4. wordt de controlemeting niet op tijd gedaan, dan wordt het ook een afwijking.
"""
import json
import uuid as uuidlib
from datetime import timedelta

from .db import db, instelling_getal, logboek
from .hulp import (binnen_grens, getal_tekst, grens_tekst, klok, lees_getal, lees_tijd, lokaal,
                   lokale_datum, naar_tekst, nu, nu_utc, vandaag)


class Ongeldig(Exception):
    """Invoer klopt niet. De tekst is bedoeld voor de medewerker."""

    def __init__(self, bericht, maatregel_nodig=False):
        super().__init__(bericht)
        self.bericht = bericht
        self.maatregel_nodig = maatregel_nodig


# ---------------------------------------------------------------- moment van de dag

def huidig_moment(vestiging_rij, tijdstip=None):
    """Opening tot halverwege de dag, daarna sluiting."""
    tijdstip = lokaal(tijdstip or nu())
    dag = tijdstip.date()
    open_t = klok(dag, vestiging_rij["opening"])
    dicht_t = klok(dag, vestiging_rij["sluiting"])
    midden = open_t + (dicht_t - open_t) / 2
    return "opening" if tijdstip < midden else "sluiting"


def deadline(vestiging_rij, dag, moment):
    if moment == "opening":
        return klok(dag, vestiging_rij["opening"]) + timedelta(minutes=instelling_getal("opening_marge"))
    return klok(dag, vestiging_rij["sluiting"]) + timedelta(minutes=instelling_getal("sluiting_marge"))


# ---------------------------------------------------------------- controlemetingen

def open_controles(vestiging=None):
    """Registraties met uitkomst 'controle' waarvoor nog geen controlemeting is gedaan."""
    sql = """
        SELECT r.*, m.naam AS meetpunt_naam, n.naam AS norm_naam
        FROM registraties r
        LEFT JOIN meetpunten m ON m.id = r.meetpunt_id
        LEFT JOIN normen n ON n.sleutel = r.norm
        WHERE r.uitkomst = 'controle'
          AND NOT EXISTS (SELECT 1 FROM registraties c WHERE c.controle_van = r.id)
    """
    args = []
    if vestiging:
        sql += " AND r.vestiging = ?"
        args.append(vestiging)
    sql += " ORDER BY r.gemeten_op"
    return db().execute(sql, args).fetchall()


def controle_tijden(registratie):
    """Vanaf wanneer opnieuw meten, en wanneer het te laat is."""
    gemeten = lees_tijd(registratie["gemeten_op"])
    wachten = instelling_getal("controle_wachten") if registratie["soort"] == "temperatuur" else 0
    return gemeten + timedelta(minutes=wachten), gemeten + timedelta(minutes=instelling_getal("controle_uiterlijk"))


def escaleer_te_late_controles():
    """Controlemeting niet op tijd gedaan? Dan wordt het een afwijking. Wordt aangeroepen bij elke status-check."""
    nieuw = 0
    for r in open_controles():
        _, uiterlijk = controle_tijden(r)
        if nu() <= uiterlijk:
            continue
        bestaat = db().execute("SELECT 1 FROM afwijkingen WHERE registratie_id = ?", (r["id"],)).fetchone()
        if bestaat:
            continue
        reden = f"{wat_gemeten(r)}: controlemeting niet op tijd gedaan (eerste meting {getal_tekst(r['waarde'])} °C)"
        db().execute(
            "INSERT INTO afwijkingen (registratie_id, vestiging, reden, status, ontstaan_op, demo) VALUES (?, ?, ?, 'open', ?, ?)",
            (r["id"], r["vestiging"], reden, naar_tekst(uiterlijk), r["demo"]),
        )
        logboek("afwijking", f"{r['vestiging']}: {reden}", gebruiker="systeem", commit=False)
        nieuw += 1
    if nieuw:
        db().commit()
    return nieuw


def wat_gemeten(r):
    keys = r.keys()
    if r["soort"] == "temperatuur":
        naam = r["meetpunt_naam"] if "meetpunt_naam" in keys else None
        return naam or "Meetpunt"
    if r["soort"] == "kern":
        return f"Kerntemperatuur {r['omschrijving'] or ''}".strip()
    if r["soort"] == "ontvangst":
        return f"Ontvangst {r['omschrijving'] or ''}".strip()
    return "Registratie"


# ---------------------------------------------------------------- een registratie verwerken

def _tekst(data, veld, lengte=300):
    waarde = (data.get(veld) or "").strip()
    return waarde[:lengte] or None


def verwerk(data, gebruiker, gebruiker_naam, vestiging, strikt=True):
    """Slaat één registratie op en geeft de uitkomst terug.

    strikt=True:  direct ingevuld; bij een afwijking zonder maatregel volgt een melding.
    strikt=False: komt uit de wachtrij van een toestel dat offline was; altijd opslaan.
    """
    con = db()
    reg_uuid = str(data.get("uuid") or "").strip()
    try:
        reg_uuid = str(uuidlib.UUID(reg_uuid))
    except ValueError:
        reg_uuid = str(uuidlib.uuid4())

    bestaand = con.execute("SELECT * FROM registraties WHERE uuid = ?", (reg_uuid,)).fetchone()
    if bestaand:
        return _antwoord(bestaand, al_ontvangen=True)

    soort = data.get("soort")
    if soort not in ("temperatuur", "kern", "ontvangst", "schoonmaak"):
        raise Ongeldig("Onbekend soort registratie.")

    v = con.execute("SELECT * FROM vestigingen WHERE code = ? AND actief = 1", (vestiging,)).fetchone()
    if not v:
        raise Ongeldig("Deze vestiging bestaat niet of staat uit.")

    # Tijd van meten: de tijd op het toestel (belangrijk bij offline), maar niet in de toekomst en niet te oud.
    gemeten = lees_tijd(data.get("gemeten_op")) or nu()
    if gemeten > nu() + timedelta(minutes=5) or gemeten < nu() - timedelta(days=7):
        gemeten = nu()
    datum = lokale_datum(gemeten)
    moment = data.get("moment") if data.get("moment") in ("opening", "sluiting") else huidig_moment(v, gemeten)

    rij = dict(uuid=reg_uuid, soort=soort, vestiging=vestiging, datum=datum, moment=None, meetpunt_id=None,
               taak_id=None, norm=None, omschrijving=None, waarde=None, minimum=None, maximum=None,
               controles=None, uitkomst="goed", controle_van=None, maatregel=_tekst(data, "maatregel", 500),
               opmerking=_tekst(data, "opmerking", 500), gebruiker=gebruiker, gebruiker_naam=gebruiker_naam,
               gemeten_op=naar_tekst(gemeten), ontvangen_op=nu_utc(), offline=1 if data.get("offline") else 0,
               demo=0)

    reden = None
    if soort == "schoonmaak":
        taak = con.execute("SELECT * FROM schoonmaaktaken WHERE id = ? AND vestiging = ?",
                           (data.get("taak_id"), vestiging)).fetchone()
        if not taak:
            raise Ongeldig("Deze schoonmaaktaak hoort niet bij deze vestiging.")
        al = con.execute("SELECT * FROM registraties WHERE soort='schoonmaak' AND taak_id=? AND datum=?",
                         (taak["id"], datum)).fetchone()
        if al:
            return _antwoord(al, al_ontvangen=True)
        rij.update(taak_id=taak["id"], moment=taak["moment"], omschrijving=taak["taak"])
    else:
        waarde = lees_getal(data.get("waarde"))
        if soort == "temperatuur":
            mp = con.execute("SELECT * FROM meetpunten WHERE id = ? AND vestiging = ?",
                             (data.get("meetpunt_id"), vestiging)).fetchone()
            if not mp:
                raise Ongeldig("Dit meetpunt hoort niet bij deze vestiging.")
            rij.update(meetpunt_id=mp["id"], moment=moment, minimum=mp["minimum"], maximum=mp["maximum"],
                       omschrijving=mp["naam"])
            naam = mp["naam"]
        else:
            norm = con.execute("SELECT * FROM normen WHERE sleutel = ? AND soort = ?",
                               (data.get("norm"), soort)).fetchone()
            if not norm:
                raise Ongeldig("Kies wat je doet." if soort == "kern" else "Kies het soort product.")
            omschrijving = _tekst(data, "omschrijving", 200)
            if not omschrijving:
                raise Ongeldig("Vul het product in." if soort == "kern" else "Vul de leverancier en het product in.")
            rij.update(norm=norm["sleutel"], minimum=norm["minimum"], maximum=norm["maximum"], omschrijving=omschrijving)
            naam = f"Kerntemperatuur {omschrijving}" if soort == "kern" else f"Ontvangst {omschrijving}"

        temperatuur_nodig = soort != "ontvangst" or rij["minimum"] is not None or rij["maximum"] is not None
        if temperatuur_nodig and waarde is None:
            raise Ongeldig("Vul een temperatuur in, bijvoorbeeld 4,5.")
        if waarde is not None and not -60 <= waarde <= 300:
            raise Ongeldig("Deze temperatuur kan niet kloppen. Kijk het getal nog eens na.")
        rij["waarde"] = waarde if temperatuur_nodig else None

        # Ontvangst: verpakking en houdbaarheidsdatum
        controles_fout = []
        if soort == "ontvangst":
            controles = {"verpakking": data.get("verpakking") in (True, "ja", "1", "on"),
                         "datum": data.get("datum_ok") in (True, "ja", "1", "on")}
            rij["controles"] = json.dumps(controles)
            if not controles["verpakking"]:
                controles_fout.append("verpakking niet in orde")
            if not controles["datum"]:
                controles_fout.append("houdbaarheidsdatum niet in orde")

        temp_goed = binnen_grens(rij["waarde"], rij["minimum"], rij["maximum"])
        eerste = _zoek_open_controle(data.get("controle_van_uuid"), rij)

        if controles_fout:
            rij["uitkomst"] = "afwijking"
            reden = f"{naam}: {', '.join(controles_fout)}"
            if eerste:
                rij["controle_van"] = eerste["id"]
        elif temp_goed:
            if eerste:
                rij["controle_van"] = eerste["id"]
        elif eerste:
            rij["controle_van"] = eerste["id"]
            rij["uitkomst"] = "afwijking"
            reden = (f"{naam}: {getal_tekst(rij['waarde'])} °C, ook bij de controlemeting "
                     f"(eerst {getal_tekst(eerste['waarde'])} °C, grens {grens_tekst(rij['minimum'], rij['maximum'])})")
        else:
            rij["uitkomst"] = "controle"

        if rij["uitkomst"] == "afwijking" and not rij["maatregel"] and strikt:
            raise Ongeldig("Vul in wat je hebt gedaan. Bijvoorbeeld: product weggegooid of monteur gebeld.",
                           maatregel_nodig=True)

    velden = list(rij.keys())
    cur = con.execute(
        f"INSERT INTO registraties ({', '.join(velden)}) VALUES ({', '.join('?' for _ in velden)})",
        [rij[k] for k in velden],
    )
    rij_id = cur.lastrowid
    if rij["uitkomst"] == "afwijking":
        if not rij["maatregel"]:
            reden += " (maatregel niet ingevuld)"
        con.execute(
            "INSERT INTO afwijkingen (registratie_id, vestiging, reden, status, ontstaan_op) VALUES (?, ?, ?, 'open', ?)",
            (rij_id, vestiging, reden, rij["gemeten_op"]),
        )
    details = f"{vestiging} {soort} {rij['omschrijving'] or ''} {getal_tekst(rij['waarde'])} {rij['uitkomst']}"
    logboek("registratie" + (" (offline)" if rij["offline"] else ""), details.replace("  ", " ").strip(), gebruiker, commit=False)
    con.commit()
    return _antwoord(con.execute("SELECT * FROM registraties WHERE id = ?", (rij_id,)).fetchone())


def _zoek_open_controle(controle_van_uuid, rij):
    """Hoort deze meting bij een eerdere meting die opnieuw moest?"""
    con = db()
    basis = """SELECT * FROM registraties r WHERE r.uitkomst = 'controle' AND r.vestiging = ? AND r.soort = ?
               AND NOT EXISTS (SELECT 1 FROM registraties c WHERE c.controle_van = r.id)"""
    if controle_van_uuid:
        r = con.execute(basis + " AND r.uuid = ?", (rij["vestiging"], rij["soort"], controle_van_uuid)).fetchone()
        if r:
            return r
    if rij["soort"] == "temperatuur":
        return con.execute(basis + " AND r.meetpunt_id = ? ORDER BY r.gemeten_op DESC LIMIT 1",
                           (rij["vestiging"], rij["soort"], rij["meetpunt_id"])).fetchone()
    return None


def _antwoord(r, al_ontvangen=False):
    if r["uitkomst"] == "goed":
        bericht = "Afgevinkt." if r["soort"] == "schoonmaak" else "Opgeslagen. Binnen de grens."
        if r["controle_van"]:
            bericht = "Controlemeting is goed. Opgeslagen."
    elif r["uitkomst"] == "controle":
        vanaf, _ = controle_tijden(r)
        if r["soort"] == "temperatuur":
            bericht = f"Buiten de grens. Meet om {lokaal(vanaf).strftime('%H:%M')} opnieuw."
        elif r["soort"] == "kern":
            bericht = "Te laag. Verhit verder en meet opnieuw."
        else:
            bericht = "Buiten de grens. Meet een tweede product uit dezelfde levering."
    else:
        bericht = "Afwijking opgeslagen. Kwaliteit en ICT krijgen een melding."
    vanaf = controle_tijden(r)[0] if r["uitkomst"] == "controle" else None
    return {
        "ok": True,
        "al_ontvangen": al_ontvangen,
        "id": r["id"],
        "uuid": r["uuid"],
        "uitkomst": r["uitkomst"],
        "bericht": bericht,
        "tijd": lokaal(r["gemeten_op"]).strftime("%H:%M"),
        "opnieuw_vanaf": lokaal(vanaf).strftime("%H:%M") if vanaf else None,
    }


# ---------------------------------------------------------------- dagstatus

def dagstatus(codes, dag=None):
    """Per vestiging: wat is er op deze dag ingevuld? Werkt voor één of alle 35 vestigingen tegelijk."""
    con = db()
    dag = dag or vandaag()
    datum = dag.isoformat()
    escaleer_te_late_controles()
    plaats = ",".join("?" for _ in codes)
    if not codes:
        return {}

    vestigingen = {r["code"]: r for r in con.execute(f"SELECT * FROM vestigingen WHERE code IN ({plaats})", codes)}
    mp_aantal = {r["vestiging"]: r["n"] for r in con.execute(
        f"SELECT vestiging, COUNT(*) n FROM meetpunten WHERE actief=1 AND vestiging IN ({plaats}) GROUP BY vestiging", codes)}
    taken = {}
    for r in con.execute(f"SELECT vestiging, moment, COUNT(*) n FROM schoonmaaktaken WHERE actief=1 AND vestiging IN ({plaats}) GROUP BY vestiging, moment", codes):
        taken[(r["vestiging"], r["moment"])] = r["n"]
    gemeten = {}
    for r in con.execute(f"""SELECT r.vestiging, r.moment, COUNT(DISTINCT r.meetpunt_id) n FROM registraties r
                             JOIN meetpunten m ON m.id = r.meetpunt_id AND m.actief = 1
                             WHERE r.soort='temperatuur' AND r.datum=? AND r.vestiging IN ({plaats})
                             GROUP BY r.vestiging, r.moment""", [datum, *codes]):
        gemeten[(r["vestiging"], r["moment"])] = r["n"]
    gedaan = {}
    for r in con.execute(f"""SELECT r.vestiging, r.moment, COUNT(DISTINCT r.taak_id) n FROM registraties r
                             JOIN schoonmaaktaken t ON t.id = r.taak_id AND t.actief = 1
                             WHERE r.soort='schoonmaak' AND r.datum=? AND r.vestiging IN ({plaats})
                             GROUP BY r.vestiging, r.moment""", [datum, *codes]):
        gedaan[(r["vestiging"], r["moment"])] = r["n"]
    afw = {r["vestiging"]: r["n"] for r in con.execute(
        f"SELECT vestiging, COUNT(*) n FROM afwijkingen WHERE status='open' AND vestiging IN ({plaats}) GROUP BY vestiging", codes)}
    controles = {}
    for r in open_controles():
        if r["vestiging"] in vestigingen:
            controles[r["vestiging"]] = controles.get(r["vestiging"], 0) + 1
    laatste = {r["vestiging"]: r["t"] for r in con.execute(
        f"SELECT vestiging, MAX(gemeten_op) t FROM registraties WHERE datum=? AND vestiging IN ({plaats}) GROUP BY vestiging",
        [datum, *codes])}

    nu_t = nu()
    uitkomst = {}
    for code, v in vestigingen.items():
        momenten = {}
        for moment in ("opening", "sluiting"):
            nodig_mp = mp_aantal.get(code, 0)
            nodig_tk = taken.get((code, moment), 0)
            klaar_mp = gemeten.get((code, moment), 0)
            klaar_tk = gedaan.get((code, moment), 0)
            compleet = klaar_mp >= nodig_mp and klaar_tk >= nodig_tk
            if compleet:
                staat = "klaar"
            elif nu_t > deadline(v, dag, moment):
                staat = "te-laat"
            elif moment == "sluiting" and nu_t < klok(dag, v["sluiting"]) - timedelta(minutes=60):
                staat = "later"
            else:
                staat = "bezig" if (klaar_mp or klaar_tk) else "open"
            momenten[moment] = dict(staat=staat, meetpunten=(klaar_mp, nodig_mp), taken=(klaar_tk, nodig_tk))
        uitkomst[code] = dict(
            vestiging=v,
            momenten=momenten,
            afwijkingen=afw.get(code, 0),
            controles=controles.get(code, 0),
            laatste=laatste.get(code),
        )
    return uitkomst


def status_voor_monitoring():
    """Wat PIM+ (hk-pim01) elke minuut leest via /status."""
    escaleer_te_late_controles()
    con = db()
    vestigingen = []
    totaal = 0
    for v in con.execute("SELECT code, naam FROM vestigingen WHERE actief = 1 ORDER BY code"):
        open_rijen = con.execute(
            "SELECT reden FROM afwijkingen WHERE status='open' AND vestiging=? ORDER BY ontstaan_op DESC",
            (v["code"],)).fetchall()
        totaal += len(open_rijen)
        vestigingen.append({
            "code": v["code"],
            "naam": v["naam"],
            "open": len(open_rijen),
            "laatste": open_rijen[0]["reden"] if open_rijen else "",
        })
    return {"bijgewerkt": nu_utc(), "open": totaal, "vestigingen": vestigingen}


# ---------------------------------------------------------------- papieren noodlijst invoeren
#
# Werkt de app of het netwerk niet, dan vult de winkel de papieren noodlijst in (Beheer > Papieren lijst).
# Daarna voert de filiaalmanager die lijst in. Elke regel krijgt bron = 'papier', de echte tijd van meten
# en de naam van wie het op papier invulde. Wie het invoert, staat bij 'gebruiker'.

PAPIER_DAGEN_TERUG = 31


def _papier_tijd(dag, hhmm):
    try:
        return klok(dag, (hhmm or "").strip())
    except (ValueError, AttributeError):
        return None


def papier_bestaand(code, dag):
    """Wat er voor deze dag al in de app staat, zodat het niet dubbel wordt ingevoerd."""
    con = db()
    temps = {(r["meetpunt_id"], r["moment"]): r for r in con.execute(
        """SELECT * FROM registraties WHERE soort='temperatuur' AND vestiging=? AND datum=? AND controle_van IS NULL
           ORDER BY gemeten_op""", (code, dag.isoformat()))}
    taken = {r["taak_id"]: r for r in con.execute(
        "SELECT * FROM registraties WHERE soort='schoonmaak' AND vestiging=? AND datum=?", (code, dag.isoformat()))}
    overig = con.execute(
        """SELECT * FROM registraties WHERE soort IN ('ontvangst','kern') AND vestiging=? AND datum=?
           AND controle_van IS NULL ORDER BY gemeten_op""", (code, dag.isoformat())).fetchall()
    return temps, taken, overig


def papier_controleren(v, dag, regels):
    """Kijkt de regels na. Geeft per regel (sleutel) een foutmelding."""
    fouten = {}
    bestaand_temps, bestaand_taken, _ = papier_bestaand(v["code"], dag)
    for r in regels:
        k = r["sleutel"]
        tijdstip = _papier_tijd(dag, r.get("tijd"))
        if tijdstip is None:
            fouten[k] = "Vul de tijd in, bijvoorbeeld 08:05."
            continue
        if tijdstip > nu():
            fouten[k] = "Deze tijd ligt in de toekomst."
            continue
        if r["soort"] == "schoonmaak":
            if r["taak_id"] in bestaand_taken:
                fouten[k] = "Deze taak staat al in de app."
            continue
        if r["soort"] == "temperatuur" and (r["meetpunt_id"], r["moment"]) in bestaand_temps:
            fouten[k] = "Dit meetpunt staat voor dit moment al in de app."
            continue
        if r["soort"] in ("ontvangst", "kern") and not (r.get("omschrijving") or "").strip():
            fouten[k] = "Vul het product in." if r["soort"] == "kern" else "Vul de leverancier en het product in."
            continue
        temperatuur_nodig = r["soort"] != "ontvangst" or r.get("norm") != "ontvangst-droog"
        waarde = lees_getal(r.get("waarde"))
        if temperatuur_nodig and waarde is None:
            fouten[k] = "Vul de temperatuur in, bijvoorbeeld 4,5."
            continue
        if waarde is not None and not -60 <= waarde <= 300:
            fouten[k] = "Deze temperatuur kan niet kloppen."
            continue
        if (r.get("controle_waarde") or "").strip():
            if lees_getal(r["controle_waarde"]) is None:
                fouten[k] = "De controlemeting is geen temperatuur."
                continue
            controle_t = _papier_tijd(dag, r.get("controle_tijd") or r.get("tijd"))
            if controle_t is None or controle_t < tijdstip:
                fouten[k] = "De tijd van de controlemeting moet na de eerste meting liggen."
                continue
    return fouten


def papier_opslaan(v, dag, papier_door, regels, gebruiker, gebruiker_naam):
    """Slaat de regels van één papieren lijst op, alles in één keer. Geeft (aantal, aantal afwijkingen)."""
    con = db()
    aantal = afwijkingen = 0
    for r in regels:
        tijdstip = _papier_tijd(dag, r["tijd"])
        basis = dict(soort=r["soort"], vestiging=v["code"], datum=dag.isoformat(), moment=None, meetpunt_id=None,
                     taak_id=None, norm=None, omschrijving=None, waarde=None, minimum=None, maximum=None,
                     controles=None, uitkomst="goed", controle_van=None, maatregel=None,
                     opmerking=(r.get("opmerking") or "").strip()[:500] or None, gebruiker=gebruiker,
                     gebruiker_naam=gebruiker_naam, gemeten_op=naar_tekst(tijdstip), ontvangen_op=nu_utc(),
                     offline=0, demo=0, bron="papier", papier_door=papier_door)
        if r["soort"] == "schoonmaak":
            taak = con.execute("SELECT * FROM schoonmaaktaken WHERE id=? AND vestiging=?", (r["taak_id"], v["code"])).fetchone()
            basis.update(taak_id=taak["id"], moment=taak["moment"], omschrijving=taak["taak"])
            _papier_rij(con, basis)
            aantal += 1
            continue

        if r["soort"] == "temperatuur":
            mp = con.execute("SELECT * FROM meetpunten WHERE id=? AND vestiging=?", (r["meetpunt_id"], v["code"])).fetchone()
            basis.update(meetpunt_id=mp["id"], moment=r["moment"], minimum=mp["minimum"], maximum=mp["maximum"],
                         omschrijving=mp["naam"])
            naam = mp["naam"]
        else:
            norm = con.execute("SELECT * FROM normen WHERE sleutel=? AND soort=?", (r["norm"], r["soort"])).fetchone()
            omschrijving = r["omschrijving"].strip()[:200]
            basis.update(norm=norm["sleutel"], minimum=norm["minimum"], maximum=norm["maximum"],
                         omschrijving=omschrijving, moment=huidig_moment(v, tijdstip))
            naam = f"Kerntemperatuur {omschrijving}" if r["soort"] == "kern" else f"Ontvangst {omschrijving}"

        temperatuur_nodig = r["soort"] != "ontvangst" or basis["minimum"] is not None or basis["maximum"] is not None
        basis["waarde"] = lees_getal(r.get("waarde")) if temperatuur_nodig else None
        maatregel = (r.get("maatregel") or "").strip()[:500] or None

        controles_fout = []
        if r["soort"] == "ontvangst":
            controles = {"verpakking": bool(r.get("verpakking")), "datum": bool(r.get("datum_ok"))}
            basis["controles"] = json.dumps(controles)
            if not controles["verpakking"]:
                controles_fout.append("verpakking niet in orde")
            if not controles["datum"]:
                controles_fout.append("houdbaarheidsdatum niet in orde")

        if controles_fout:
            basis.update(uitkomst="afwijking", maatregel=maatregel)
            reden = f"{naam}: {', '.join(controles_fout)}"
            afwijkingen += _papier_rij(con, basis, reden)
            aantal += 1
            continue
        if binnen_grens(basis["waarde"], basis["minimum"], basis["maximum"]):
            _papier_rij(con, basis)
            aantal += 1
            continue

        controle_waarde = lees_getal(r.get("controle_waarde"))
        grens = grens_tekst(basis["minimum"], basis["maximum"])
        if controle_waarde is None:
            basis.update(uitkomst="afwijking", maatregel=maatregel)
            reden = (f"{naam}: {getal_tekst(basis['waarde'])} °C (grens {grens}), "
                     "geen controlemeting op de papieren lijst")
            afwijkingen += _papier_rij(con, basis, reden)
            aantal += 1
            continue
        eerste_id = _papier_rij(con, dict(basis, uitkomst="controle"))
        controle_t = _papier_tijd(dag, r.get("controle_tijd") or r["tijd"])
        tweede = dict(basis, uuid=None, waarde=controle_waarde, controle_van=eerste_id, gemeten_op=naar_tekst(controle_t))
        aantal += 2
        if binnen_grens(controle_waarde, basis["minimum"], basis["maximum"]):
            _papier_rij(con, tweede)
            continue
        tweede.update(uitkomst="afwijking", maatregel=maatregel)
        reden = (f"{naam}: {getal_tekst(controle_waarde)} °C, ook bij de controlemeting "
                 f"(eerst {getal_tekst(basis['waarde'])} °C, grens {grens})")
        afwijkingen += _papier_rij(con, tweede, reden)

    logboek("papieren lijst ingevoerd",
            f"{v['code']} {dag.isoformat()}: {aantal} registraties, {afwijkingen} afwijkingen, op papier: {papier_door}",
            gebruiker, commit=False)
    con.commit()
    return aantal, afwijkingen


def _papier_rij(con, rij, reden=None):
    """Zet één regel van de papieren lijst in de database. Met reden: ook een open afwijking."""
    rij = dict(rij, uuid=str(uuidlib.uuid4()))
    velden = list(rij.keys())
    cur = con.execute(f"INSERT INTO registraties ({', '.join(velden)}) VALUES ({', '.join('?' for _ in velden)})",
                      [rij[k] for k in velden])
    if reden is None:
        return cur.lastrowid
    if not rij["maatregel"]:
        reden += " (maatregel niet ingevuld)"
    con.execute("INSERT INTO afwijkingen (registratie_id, vestiging, reden, status, ontstaan_op) VALUES (?, ?, ?, 'open', ?)",
                (cur.lastrowid, rij["vestiging"], reden + " [papieren lijst]", rij["gemeten_op"]))
    return 1
