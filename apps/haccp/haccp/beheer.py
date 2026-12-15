"""Beheerpanel: per vestiging zien wat er is ingevuld, afwijkingen afhandelen, inrichten en exporteren."""
import csv
import io
import json
from datetime import timedelta

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, session, url_for

from .db import MINIMUM_BEWAARJAREN, TIJD_INSTELLINGEN, db, logboek
from .hulp import datum_tekst, lees_datum, lees_getal, lokaal, nu_utc, vandaag
from .logica import dagstatus, escaleer_te_late_controles
from .rechten import controleer_csrf, controleer_vestiging, mag, mag_alle, recht_nodig, zichtbare_vestigingen

bp = Blueprint("beheer", __name__, url_prefix="/beheer")


def _codes(actie="beheer"):
    zicht = zichtbare_vestigingen(actie)
    if zicht is None:
        return [r["code"] for r in db().execute(
            "SELECT code FROM vestigingen WHERE actief = 1 ORDER BY soort, code")]
    return zicht


@bp.before_request
def _csrf_bij_post():
    if request.method == "POST":
        controleer_csrf()


# ---------------------------------------------------------------- overzicht

def _tegel(s):
    """Eén vestiging in de slider: kleur en korte tekst."""
    te_laat = any(m["staat"] == "te-laat" for m in s["momenten"].values())
    if s["afwijkingen"]:
        return "fout", f"{s['afwijkingen']} afwijking" + ("" if s["afwijkingen"] == 1 else "en")
    if te_laat:
        return "fout", "Te laat"
    if s["controles"]:
        return "let", "Opnieuw meten"
    if s["momenten"]["opening"]["staat"] == "klaar":
        return "goed", "Op schema"
    return "open", "Nog niets" if not s["laatste"] else "Bezig"


@bp.get("/")
@recht_nodig("beheer")
def overzicht():
    codes = _codes()
    if len(codes) == 1 and not mag_alle("beheer"):
        return redirect(url_for("beheer.vestiging", code=codes[0]))
    dag = lees_datum(request.args.get("datum"), vandaag())
    status = dagstatus(codes, dag)
    alleen_problemen = request.args.get("filter") == "problemen"
    tegels = []
    for code in codes:
        s = status.get(code)
        if not s:
            continue
        kleur, tekst = _tegel(s)
        if alleen_problemen and kleur not in ("fout", "let"):
            continue
        tegels.append(dict(v=s["vestiging"], kleur=kleur, tekst=tekst))
    gekozen = request.args.get("vestiging")
    if gekozen not in [t["v"]["code"] for t in tegels]:
        eerste_probleem = next((t for t in tegels if t["kleur"] == "fout"), None)
        gekozen = (eerste_probleem or (tegels[0] if tegels else {"v": {"code": None}}))["v"]["code"]
    samen = dict(
        totaal=len(status),
        opening_klaar=sum(1 for s in status.values() if s["momenten"]["opening"]["staat"] == "klaar"),
        sluiting_klaar=sum(1 for s in status.values() if s["momenten"]["sluiting"]["staat"] == "klaar"),
        te_laat=sum(1 for s in status.values() if any(m["staat"] == "te-laat" for m in s["momenten"].values())),
        afwijkingen=sum(s["afwijkingen"] for s in status.values()),
    )
    d = _vestiging_gegevens(gekozen, dag) if gekozen else None
    return render_template("beheer/overzicht.html", tegels=tegels, gekozen=gekozen, d=d, samen=samen,
                           alleen_problemen=alleen_problemen, **_dag_gegevens(dag))


def _vestiging_gegevens(code, dag):
    v = db().execute("SELECT * FROM vestigingen WHERE code = ?", (code,)).fetchone()
    if not v:
        abort(404)
    status = dagstatus([code], dag)[code]
    punten = db().execute("SELECT * FROM meetpunten WHERE vestiging=? AND actief=1 ORDER BY volgorde, naam", (code,)).fetchall()
    regs = db().execute(
        """SELECT r.*, a.id AS afw_id, a.status AS afw_status,
                  (SELECT COUNT(*) FROM correcties c WHERE c.registratie_id = r.id) AS n_correcties
           FROM registraties r LEFT JOIN afwijkingen a ON a.registratie_id = r.id
           WHERE r.vestiging = ? AND r.datum = ? ORDER BY r.gemeten_op""", (code, dag.isoformat())).fetchall()
    per_punt = {}
    for r in regs:
        if r["soort"] == "temperatuur":
            per_punt.setdefault((r["meetpunt_id"], r["moment"]), []).append(r)
    gecontroleerd = {r["controle_van"] for r in regs if r["controle_van"]}
    taken = db().execute("SELECT * FROM schoonmaaktaken WHERE vestiging=? AND actief=1 ORDER BY moment, volgorde", (code,)).fetchall()
    taken_gedaan = {r["taak_id"]: r for r in regs if r["soort"] == "schoonmaak"}
    open_afw = db().execute(
        """SELECT a.*, r.gemeten_op, r.maatregel, r.gebruiker_naam FROM afwijkingen a
           JOIN registraties r ON r.id = a.registratie_id WHERE a.vestiging = ? AND a.status = 'open'
           ORDER BY a.ontstaan_op DESC""", (code,)).fetchall()
    return dict(v=v, status=status, punten=punten, per_punt=per_punt, taken=taken, taken_gedaan=taken_gedaan,
                regs=regs, correcties=_correcties([r["id"] for r in regs]), open_afw=open_afw,
                gecontroleerd=gecontroleerd, mag_corrigeren=mag("corrigeren", code), mag_afhandelen=mag("afhandelen", code))


def _dag_gegevens(dag):
    return dict(dag=dag, is_vandaag=dag == vandaag(), dag_tekst=datum_tekst(dag, met_jaar=dag.year != vandaag().year),
                vorige=dag - timedelta(days=1), volgende=dag + timedelta(days=1))


@bp.get("/vestiging/<code>")
@recht_nodig("beheer")
def vestiging(code):
    controleer_vestiging("beheer", code)
    dag = lees_datum(request.args.get("datum"), vandaag())
    return render_template("beheer/vestiging.html", d=_vestiging_gegevens(code, dag), **_dag_gegevens(dag))


def _correcties(ids):
    if not ids:
        return {}
    lijst = {}
    plaats = ",".join("?" for _ in ids)
    for c in db().execute(f"SELECT * FROM correcties WHERE registratie_id IN ({plaats}) ORDER BY tijd", ids):
        lijst.setdefault(c["registratie_id"], []).append(c)
    return lijst


# ---------------------------------------------------------------- afwijkingen

@bp.get("/afwijkingen")
@recht_nodig("beheer")
def afwijkingen():
    escaleer_te_late_controles()
    codes = _codes()
    if not codes:
        abort(403)
    plaats = ",".join("?" for _ in codes)
    basis = f"""SELECT a.*, v.naam AS vestiging_naam, r.gemeten_op, r.maatregel, r.gebruiker_naam, r.soort
                FROM afwijkingen a JOIN registraties r ON r.id = a.registratie_id
                JOIN vestigingen v ON v.code = a.vestiging WHERE a.vestiging IN ({plaats})"""
    open_lijst = db().execute(basis + " AND a.status = 'open' ORDER BY a.ontstaan_op DESC", codes).fetchall()
    klaar = db().execute(basis + " AND a.status = 'afgehandeld' ORDER BY a.afgehandeld_op DESC LIMIT 40", codes).fetchall()
    return render_template("beheer/afwijkingen.html", open_lijst=open_lijst, klaar=klaar)


@bp.post("/afwijkingen/<int:afw_id>/afhandelen")
@recht_nodig("afhandelen")
def afhandelen(afw_id):
    a = db().execute("SELECT * FROM afwijkingen WHERE id = ?", (afw_id,)).fetchone()
    if not a:
        abort(404)
    controleer_vestiging("afhandelen", a["vestiging"])
    tekst = (request.form.get("afhandeling") or "").strip()[:500]
    if not tekst:
        flash("Schrijf op hoe de afwijking is opgelost.", "fout")
    elif a["status"] == "open":
        db().execute(
            """UPDATE afwijkingen SET status='afgehandeld', afgehandeld_door=?, afgehandeld_naam=?, afgehandeld_op=?,
               afhandeling=? WHERE id=?""", (session["gebruiker"], session["naam"], nu_utc(), tekst, afw_id))
        logboek("afwijking afgehandeld", f"{a['vestiging']}: {a['reden']} | {tekst}", commit=False)
        db().commit()
        flash("Afwijking afgehandeld.", "goed")
    terug = request.form.get("terug") or ""
    return redirect(terug if terug.startswith("/beheer") else url_for("beheer.afwijkingen"))


# ---------------------------------------------------------------- correctie

@bp.post("/registratie/<int:reg_id>/correctie")
@recht_nodig("corrigeren")
def correctie(reg_id):
    r = db().execute("SELECT * FROM registraties WHERE id = ?", (reg_id,)).fetchone()
    if not r:
        abort(404)
    controleer_vestiging("corrigeren", r["vestiging"])
    nieuw = lees_getal(request.form.get("nieuwe_waarde"))
    reden = (request.form.get("reden") or "").strip()[:300]
    if nieuw is None or not reden:
        flash("Vul de juiste temperatuur en de reden in.", "fout")
    else:
        vorige = db().execute("SELECT nieuwe_waarde FROM correcties WHERE registratie_id=? ORDER BY tijd DESC LIMIT 1",
                              (reg_id,)).fetchone()
        oud = vorige["nieuwe_waarde"] if vorige else r["waarde"]
        db().execute(
            """INSERT INTO correcties (registratie_id, oude_waarde, nieuwe_waarde, reden, gebruiker, gebruiker_naam, tijd)
               VALUES (?, ?, ?, ?, ?, ?, ?)""", (reg_id, oud, nieuw, reden, session["gebruiker"], session["naam"], nu_utc()))
        logboek("correctie", f"registratie {reg_id} ({r['vestiging']}): {oud} -> {nieuw}, {reden}", commit=False)
        db().commit()
        flash("Correctie opgeslagen. De oorspronkelijke waarde blijft zichtbaar.", "goed")
    terug = request.form.get("terug") or ""
    if not terug.startswith("/beheer"):
        terug = url_for("beheer.vestiging", code=r["vestiging"], datum=r["datum"])
    return redirect(terug + f"#r{reg_id}")


# ---------------------------------------------------------------- inrichten: meetpunten en schoonmaaktaken

@bp.get("/inrichting")
@recht_nodig("inrichten")
def inrichting():
    codes = _codes("inrichten")
    code = request.args.get("vestiging") or (codes[0] if codes else None)
    if code not in codes:
        abort(404)
    v = db().execute("SELECT * FROM vestigingen WHERE code = ?", (code,)).fetchone()
    punten = db().execute("SELECT * FROM meetpunten WHERE vestiging=? ORDER BY actief DESC, volgorde, naam", (code,)).fetchall()
    taken = db().execute("SELECT * FROM schoonmaaktaken WHERE vestiging=? ORDER BY actief DESC, moment, volgorde", (code,)).fetchall()
    lijst = db().execute("SELECT code, naam FROM vestigingen WHERE actief=1 ORDER BY soort, code").fetchall()
    return render_template("beheer/inrichting.html", v=v, punten=punten, taken=taken, lijst=lijst)


@bp.post("/inrichting/meetpunt")
@recht_nodig("inrichten")
def meetpunt_opslaan():
    code = request.form.get("vestiging")
    if not db().execute("SELECT 1 FROM vestigingen WHERE code=?", (code,)).fetchone():
        abort(404)
    naam = (request.form.get("naam") or "").strip()[:80]
    soort = request.form.get("soort")
    minimum = lees_getal(request.form.get("minimum"))
    maximum = lees_getal(request.form.get("maximum"))
    mp_id = request.form.get("id")
    if not naam or soort not in ("koeling", "vriezer", "vitrine") or (minimum is None and maximum is None):
        flash("Vul een naam, het soort en minstens één grens in.", "fout")
    elif minimum is not None and maximum is not None and minimum >= maximum:
        flash("De ondergrens moet lager zijn dan de bovengrens.", "fout")
    elif mp_id:
        oud = db().execute("SELECT * FROM meetpunten WHERE id=? AND vestiging=?", (mp_id, code)).fetchone()
        if not oud:
            abort(404)
        db().execute("UPDATE meetpunten SET naam=?, soort=?, minimum=?, maximum=? WHERE id=?",
                     (naam, soort, minimum, maximum, mp_id))
        logboek("meetpunt gewijzigd", f"{code} {oud['naam']} ({oud['minimum']}/{oud['maximum']}) -> {naam} ({minimum}/{maximum})", commit=False)
        db().commit()
        flash(f"{naam} opgeslagen.", "goed")
    else:
        volgorde = db().execute("SELECT COALESCE(MAX(volgorde),0)+1 FROM meetpunten WHERE vestiging=?", (code,)).fetchone()[0]
        db().execute("INSERT INTO meetpunten (vestiging, naam, soort, minimum, maximum, volgorde) VALUES (?,?,?,?,?,?)",
                     (code, naam, soort, minimum, maximum, volgorde))
        logboek("meetpunt toegevoegd", f"{code} {naam} ({minimum}/{maximum})", commit=False)
        db().commit()
        flash(f"{naam} toegevoegd.", "goed")
    return redirect(url_for("beheer.inrichting", vestiging=code))


@bp.post("/inrichting/taak")
@recht_nodig("inrichten")
def taak_opslaan():
    code = request.form.get("vestiging")
    if not db().execute("SELECT 1 FROM vestigingen WHERE code=?", (code,)).fetchone():
        abort(404)
    taak = (request.form.get("taak") or "").strip()[:120]
    moment = request.form.get("moment")
    if not taak or moment not in ("opening", "sluiting"):
        flash("Vul de taak en het moment in.", "fout")
    else:
        volgorde = db().execute("SELECT COALESCE(MAX(volgorde),0)+1 FROM schoonmaaktaken WHERE vestiging=?", (code,)).fetchone()[0]
        db().execute("INSERT INTO schoonmaaktaken (vestiging, taak, moment, volgorde) VALUES (?,?,?,?)",
                     (code, taak, moment, volgorde))
        logboek("schoonmaaktaak toegevoegd", f"{code} {taak} ({moment})", commit=False)
        db().commit()
        flash("Taak toegevoegd.", "goed")
    return redirect(url_for("beheer.inrichting", vestiging=code))


@bp.post("/inrichting/<soort>/<int:item_id>/aan-uit")
@recht_nodig("inrichten")
def aan_uit(soort, item_id):
    tabel = {"meetpunt": "meetpunten", "taak": "schoonmaaktaken"}.get(soort)
    if not tabel:
        abort(404)
    rij = db().execute(f"SELECT * FROM {tabel} WHERE id=?", (item_id,)).fetchone()
    if not rij:
        abort(404)
    db().execute(f"UPDATE {tabel} SET actief = 1 - actief WHERE id=?", (item_id,))
    naam = rij["naam"] if soort == "meetpunt" else rij["taak"]
    logboek(f"{soort} {'uitgezet' if rij['actief'] else 'aangezet'}", f"{rij['vestiging']} {naam}", commit=False)
    db().commit()
    return redirect(url_for("beheer.inrichting", vestiging=rij["vestiging"]))


@bp.post("/inrichting/kopieren")
@recht_nodig("inrichten")
def kopieren():
    """Neem de meetpunten en taken van deze vestiging over in alle andere winkels."""
    bron = request.form.get("vestiging")
    v = db().execute("SELECT * FROM vestigingen WHERE code=?", (bron,)).fetchone()
    if not v or v["soort"] != "winkel":
        abort(400)
    punten = db().execute("SELECT * FROM meetpunten WHERE vestiging=? AND actief=1", (bron,)).fetchall()
    taken = db().execute("SELECT * FROM schoonmaaktaken WHERE vestiging=? AND actief=1", (bron,)).fetchall()
    doelen = [r["code"] for r in db().execute("SELECT code FROM vestigingen WHERE soort='winkel' AND actief=1 AND code<>?", (bron,))]
    for doel in doelen:
        bestaand_mp = {r["naam"]: r for r in db().execute("SELECT * FROM meetpunten WHERE vestiging=?", (doel,))}
        for p in punten:
            if p["naam"] in bestaand_mp:
                db().execute("UPDATE meetpunten SET soort=?, minimum=?, maximum=?, volgorde=?, actief=1 WHERE id=?",
                             (p["soort"], p["minimum"], p["maximum"], p["volgorde"], bestaand_mp[p["naam"]]["id"]))
            else:
                db().execute("INSERT INTO meetpunten (vestiging, naam, soort, minimum, maximum, volgorde) VALUES (?,?,?,?,?,?)",
                             (doel, p["naam"], p["soort"], p["minimum"], p["maximum"], p["volgorde"]))
        bestaande_taken = {(r["taak"], r["moment"]) for r in db().execute("SELECT * FROM schoonmaaktaken WHERE vestiging=?", (doel,))}
        for t in taken:
            if (t["taak"], t["moment"]) not in bestaande_taken:
                db().execute("INSERT INTO schoonmaaktaken (vestiging, taak, moment, volgorde) VALUES (?,?,?,?)",
                             (doel, t["taak"], t["moment"], t["volgorde"]))
    logboek("inrichting gekopieerd", f"van {bron} naar {len(doelen)} winkels", commit=False)
    db().commit()
    flash(f"Meetpunten en taken van {v['naam']} staan nu ook in {len(doelen)} andere winkels.", "goed")
    return redirect(url_for("beheer.inrichting", vestiging=bron))


# ---------------------------------------------------------------- grenzen en controletijden

@bp.route("/grenzen", methods=["GET", "POST"])
@recht_nodig("inrichten")
def grenzen():
    if request.method == "POST":
        for n in db().execute("SELECT * FROM normen").fetchall():
            if f"min_{n['sleutel']}" not in request.form:
                continue
            minimum = lees_getal(request.form.get(f"min_{n['sleutel']}"))
            maximum = lees_getal(request.form.get(f"max_{n['sleutel']}"))
            if (minimum, maximum) != (n["minimum"], n["maximum"]):
                db().execute("UPDATE normen SET minimum=?, maximum=? WHERE sleutel=?", (minimum, maximum, n["sleutel"]))
                logboek("grens gewijzigd", f"{n['naam']}: {n['minimum']}/{n['maximum']} -> {minimum}/{maximum}", commit=False)
        for sleutel in TIJD_INSTELLINGEN:
            waarde = request.form.get(sleutel, "").strip()
            if waarde.isdigit() and 0 < int(waarde) <= 600:
                oud = db().execute("SELECT waarde FROM instellingen WHERE sleutel=?", (sleutel,)).fetchone()
                if not oud or oud["waarde"] != waarde:
                    db().execute("INSERT OR REPLACE INTO instellingen (sleutel, waarde) VALUES (?, ?)", (sleutel, waarde))
                    logboek("instelling gewijzigd", f"{sleutel}: {oud['waarde'] if oud else '-'} -> {waarde}", commit=False)
        db().commit()
        flash("Opgeslagen.", "goed")
        return redirect(url_for("beheer.grenzen"))
    normen = db().execute("SELECT * FROM normen ORDER BY soort, volgorde").fetchall()
    inst = {r["sleutel"]: r["waarde"] for r in db().execute("SELECT * FROM instellingen")}
    return render_template("beheer/grenzen.html", normen=normen, inst=inst)


# ---------------------------------------------------------------- vestigingen (Beheerder)

@bp.route("/vestigingen", methods=["GET", "POST"])
@recht_nodig("vestigingen")
def vestigingen():
    if request.method == "POST":
        code = (request.form.get("code") or "").strip().upper()[:6]
        naam = (request.form.get("naam") or "").strip()[:60]
        plaats = (request.form.get("plaats") or "").strip()[:60]
        opening = request.form.get("opening") or "07:00"
        sluiting = request.form.get("sluiting") or "18:00"
        soort = "fabriek" if request.form.get("soort") == "fabriek" else "winkel"
        if not code or not naam or opening >= sluiting:
            flash("Vul code en naam in. De sluitingstijd moet na de openingstijd liggen.", "fout")
        else:
            bestaat = db().execute("SELECT 1 FROM vestigingen WHERE code=?", (code,)).fetchone()
            db().execute("""INSERT INTO vestigingen (code, naam, soort, plaats, opening, sluiting) VALUES (?,?,?,?,?,?)
                            ON CONFLICT(code) DO UPDATE SET naam=excluded.naam, plaats=excluded.plaats,
                            opening=excluded.opening, sluiting=excluded.sluiting""",
                         (code, naam, soort, plaats, opening, sluiting))
            logboek("vestiging " + ("gewijzigd" if bestaat else "toegevoegd"), f"{code} {naam} {plaats} {opening}-{sluiting}", commit=False)
            db().commit()
            flash(f"{naam} opgeslagen.", "goed")
        return redirect(url_for("beheer.vestigingen"))
    lijst = db().execute(
        """SELECT v.*, (SELECT COUNT(*) FROM meetpunten m WHERE m.vestiging=v.code AND m.actief=1) AS n_punten,
                  (SELECT COUNT(*) FROM schoonmaaktaken t WHERE t.vestiging=v.code AND t.actief=1) AS n_taken
           FROM vestigingen v ORDER BY v.soort, v.code""").fetchall()
    demo = db().execute("SELECT COUNT(*) FROM registraties WHERE demo=1").fetchone()[0]
    return render_template("beheer/vestigingen.html", lijst=lijst, demo=demo)


@bp.post("/vestigingen/<code>/aan-uit")
@recht_nodig("vestigingen")
def vestiging_aan_uit(code):
    v = db().execute("SELECT * FROM vestigingen WHERE code=?", (code,)).fetchone()
    if not v:
        abort(404)
    db().execute("UPDATE vestigingen SET actief = 1 - actief WHERE code=?", (code,))
    logboek("vestiging " + ("uitgezet" if v["actief"] else "aangezet"), code, commit=False)
    db().commit()
    return redirect(url_for("beheer.vestigingen"))


@bp.post("/demodata-verwijderen")
@recht_nodig("vestigingen")
def demodata_verwijderen():
    from .demo import verwijder_demodata
    aantal = verwijder_demodata()
    logboek("demodata verwijderd", f"{aantal} registraties")
    flash(f"{aantal} demoregistraties verwijderd.", "goed")
    return redirect(url_for("beheer.vestigingen"))


# ---------------------------------------------------------------- export voor de NVWA

def _export_rijen(codes, van, tot):
    plaats = ",".join("?" for _ in codes)
    regs = db().execute(
        f"""SELECT r.*, v.naam AS vestiging_naam, a.status AS afw_status, a.afhandeling, a.afgehandeld_naam,
                   a.afgehandeld_op, n.naam AS norm_naam
            FROM registraties r JOIN vestigingen v ON v.code = r.vestiging
            LEFT JOIN afwijkingen a ON a.registratie_id = r.id
            LEFT JOIN normen n ON n.sleutel = r.norm
            WHERE r.vestiging IN ({plaats}) AND r.datum BETWEEN ? AND ?
            ORDER BY r.vestiging, r.gemeten_op""", [*codes, van.isoformat(), tot.isoformat()]).fetchall()
    return regs, _correcties([r["id"] for r in regs])


def _export_keuze():
    codes = _codes("export")
    gekozen = request.args.get("vestiging")
    if gekozen:
        if gekozen not in codes:
            abort(403)
        codes = [gekozen]
    tot = lees_datum(request.args.get("tot"), vandaag())
    van = lees_datum(request.args.get("van"), tot - timedelta(days=6))
    if van > tot:
        van, tot = tot, van
    if (tot - van).days > 400:
        van = tot - timedelta(days=400)
    return codes, van, tot


@bp.get("/export")
@recht_nodig("export")
def export():
    lijst = db().execute("SELECT code, naam FROM vestigingen ORDER BY soort, code").fetchall()
    codes = _codes("export")
    lijst = [v for v in lijst if v["code"] in codes]
    return render_template("beheer/export.html", lijst=lijst, van=(vandaag() - timedelta(days=6)).isoformat(),
                           tot=vandaag().isoformat(), alle=mag_alle("export"))


SOORT_TEKST = {"temperatuur": "Temperatuur", "kern": "Kerntemperatuur", "ontvangst": "Ontvangst", "schoonmaak": "Schoonmaak"}


@bp.get("/export.csv")
@recht_nodig("export")
def export_csv():
    codes, van, tot = _export_keuze()
    regs, corr = _export_rijen(codes, van, tot)
    buffer = io.StringIO()
    w = csv.writer(buffer, delimiter=";")
    w.writerow(["Vestiging", "Datum", "Tijd", "Moment", "Soort", "Wat", "Temperatuur", "Ondergrens", "Bovengrens",
                "Uitkomst", "Controlemeting", "Maatregel", "Opmerking", "Ingevuld door", "Offline ingevuld", "Van papieren lijst",
                "Correctie", "Afwijking", "Afgehandeld door", "Afhandeling"])
    for r in regs:
        correctie = " | ".join(f"{c['nieuwe_waarde']} ({c['reden']}, {c['gebruiker_naam']})" for c in corr.get(r["id"], []))
        wat = r["omschrijving"] or ""
        if r["norm_naam"]:
            wat = f"{wat} ({r['norm_naam']})"
        if r["controles"]:
            c = json.loads(r["controles"])
            wat += f"; verpakking {'ok' if c.get('verpakking') else 'niet ok'}; datum {'ok' if c.get('datum') else 'niet ok'}"
        w.writerow([
            r["vestiging_naam"], lokaal(r["gemeten_op"]).strftime("%d-%m-%Y"), lokaal(r["gemeten_op"]).strftime("%H:%M"),
            r["moment"] or "", SOORT_TEKST[r["soort"]], wat,
            "" if r["waarde"] is None else str(r["waarde"]).replace(".", ","),
            "" if r["minimum"] is None else str(r["minimum"]).replace(".", ","),
            "" if r["maximum"] is None else str(r["maximum"]).replace(".", ","),
            r["uitkomst"], "ja" if r["controle_van"] else "", r["maatregel"] or "", r["opmerking"] or "",
            r["gebruiker_naam"], "ja" if r["offline"] else "",
            f"ja, op papier: {r['papier_door']}" if r["bron"] == "papier" else "", correctie, r["afw_status"] or "",
            r["afgehandeld_naam"] or "", r["afhandeling"] or "",
        ])
    naam = f"haccp-{'alle' if len(codes) > 1 else codes[0].lower()}-{van.isoformat()}-tot-{tot.isoformat()}.csv"
    logboek("export", f"{', '.join(codes) if len(codes) < 4 else f'{len(codes)} vestigingen'} {van} t/m {tot}")
    return Response("﻿" + buffer.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{naam}"'})


@bp.get("/export/afdrukken")
@recht_nodig("export")
def export_afdrukken():
    codes, van, tot = _export_keuze()
    regs, corr = _export_rijen(codes, van, tot)
    logboek("export afdrukken", f"{', '.join(codes) if len(codes) < 4 else f'{len(codes)} vestigingen'} {van} t/m {tot}")
    per_vestiging = {}
    for r in regs:
        per_vestiging.setdefault(r["vestiging_naam"], []).append(r)
    return render_template("beheer/afdrukken.html", per_vestiging=per_vestiging, corr=corr, van=van, tot=tot,
                           soort_tekst=SOORT_TEKST, gemaakt=nu_utc())


# ---------------------------------------------------------------- logboek (Beheerder)

@bp.get("/logboek")
@recht_nodig("logboek")
def logboek_scherm():
    zoek = (request.args.get("zoek") or "").strip()
    sql = "SELECT * FROM logboek"
    args = []
    if zoek:
        sql += " WHERE gebruiker LIKE ? OR actie LIKE ? OR details LIKE ?"
        args = [f"%{zoek}%"] * 3
    rijen = db().execute(sql + " ORDER BY id DESC LIMIT 500", args).fetchall()
    return render_template("beheer/logboek.html", rijen=rijen, zoek=zoek)


# ---------------------------------------------------------------- wijzigingslog

def _wijzigingen(codes, van, tot):
    plaats = ",".join("?" for _ in codes)
    return db().execute(
        f"""SELECT c.*, r.vestiging, v.naam AS vestiging_naam, r.soort, r.omschrijving, r.gemeten_op, r.datum,
                   r.moment, r.waarde AS oorspronkelijk, r.gebruiker_naam AS gemeten_door, r.bron, r.papier_door
            FROM correcties c JOIN registraties r ON r.id = c.registratie_id
            JOIN vestigingen v ON v.code = r.vestiging
            WHERE r.vestiging IN ({plaats}) AND substr(c.tijd, 1, 10) BETWEEN ? AND ?
            ORDER BY c.tijd DESC""", [*codes, (van - timedelta(days=1)).isoformat(), tot.isoformat()]).fetchall()


def _wijzigingen_keuze():
    codes = _codes()
    gekozen = request.args.get("vestiging") or ""
    if gekozen:
        if gekozen not in codes:
            abort(403)
        codes = [gekozen]
    tot = lees_datum(request.args.get("tot"), vandaag())
    van = lees_datum(request.args.get("van"), tot - timedelta(days=90))
    if van > tot:
        van, tot = tot, van
    return codes, gekozen, van, tot


@bp.get("/wijzigingen")
@recht_nodig("beheer")
def wijzigingen():
    """Wie heeft welke meting aangepast, wanneer, van wat naar wat en waarom."""
    codes, gekozen, van, tot = _wijzigingen_keuze()
    rijen = [r for r in _wijzigingen(codes, van, tot) if van <= lokaal(r["tijd"]).date() <= tot] if codes else []
    lijst = db().execute("SELECT code, naam FROM vestigingen ORDER BY soort, code").fetchall()
    zicht = _codes()
    return render_template("beheer/wijzigingen.html", rijen=rijen, lijst=[v for v in lijst if v["code"] in zicht],
                           gekozen=gekozen, van=van, tot=tot, alle=mag_alle("beheer"))


@bp.get("/wijzigingen.csv")
@recht_nodig("beheer")
def wijzigingen_csv():
    codes, _gekozen, van, tot = _wijzigingen_keuze()
    rijen = [r for r in _wijzigingen(codes, van, tot) if van <= lokaal(r["tijd"]).date() <= tot] if codes else []
    buffer = io.StringIO()
    w = csv.writer(buffer, delimiter=";")
    w.writerow(["Gewijzigd op", "Gewijzigd door", "Account", "Vestiging", "Meting van", "Wat", "Gemeten door",
                "Oorspronkelijke waarde", "Was", "Wordt", "Reden"])
    for r in rijen:
        w.writerow([lokaal(r["tijd"]).strftime("%d-%m-%Y %H:%M"), r["gebruiker_naam"], r["gebruiker"], r["vestiging_naam"],
                    lokaal(r["gemeten_op"]).strftime("%d-%m-%Y %H:%M"), r["omschrijving"] or "",
                    r["papier_door"] or r["gemeten_door"],
                    "" if r["oorspronkelijk"] is None else str(r["oorspronkelijk"]).replace(".", ","),
                    "" if r["oude_waarde"] is None else str(r["oude_waarde"]).replace(".", ","),
                    "" if r["nieuwe_waarde"] is None else str(r["nieuwe_waarde"]).replace(".", ","), r["reden"]])
    logboek("export wijzigingslog", f"{', '.join(codes) if len(codes) < 4 else f'{len(codes)} vestigingen'} {van} t/m {tot}")
    return Response("\ufeff" + buffer.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="haccp-wijzigingen-{van}-tot-{tot}.csv"'})


# ---------------------------------------------------------------- bewaren en back-up

@bp.route("/bewaren", methods=["GET", "POST"])
@recht_nodig("bewaren")
def bewaren():
    from .onderhoud import overzicht_bewaren
    if request.method == "POST":
        if not mag("instellingen"):
            abort(403)
        waarde = (request.form.get("bewaartermijn_jaren") or "").strip()
        if not waarde.isdigit() or not MINIMUM_BEWAARJAREN <= int(waarde) <= 30:
            flash(f"De bewaartermijn is minimaal {MINIMUM_BEWAARJAREN} en maximaal 30 jaar.", "fout")
        else:
            oud = db().execute("SELECT waarde FROM instellingen WHERE sleutel='bewaartermijn_jaren'").fetchone()
            if not oud or oud["waarde"] != waarde:
                db().execute("INSERT OR REPLACE INTO instellingen (sleutel, waarde) VALUES ('bewaartermijn_jaren', ?)", (waarde,))
                logboek("bewaartermijn gewijzigd", f"{oud['waarde'] if oud else '-'} -> {waarde} jaar", commit=False)
                db().commit()
            flash(f"Bewaartermijn: {waarde} jaar.", "goed")
        return redirect(url_for("beheer.bewaren"))
    return render_template("beheer/bewaren.html", o=overzicht_bewaren(), minimum=MINIMUM_BEWAARJAREN)
