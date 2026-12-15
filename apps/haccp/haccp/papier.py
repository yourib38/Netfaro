"""Papieren noodlijst: lege lijst afdrukken en een ingevulde lijst later invoeren.

Werkt de app niet (geen netwerk, server stuk, toestel kapot), dan vult de winkel de papieren lijst in.
De filiaalmanager voert die binnen een werkdag in. Zo staat alles toch in de app, met de echte meettijden.
"""
from datetime import timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from .db import db, logboek
from .hulp import datum_tekst, lees_datum, vandaag
from .logica import PAPIER_DAGEN_TERUG, papier_bestaand, papier_controleren, papier_opslaan
from .rechten import controleer_csrf, controleer_vestiging, mag_alle, recht_nodig, zichtbare_vestigingen

bp = Blueprint("papier", __name__, url_prefix="/beheer/papier")

ONTVANGST_REGELS = 3
KERN_REGELS = 3


@bp.before_request
def _csrf_bij_post():
    if request.method == "POST":
        controleer_csrf()


def _vestigingen():
    zicht = zichtbare_vestigingen("papier")
    rijen = db().execute("SELECT * FROM vestigingen WHERE actief = 1 ORDER BY soort, code").fetchall()
    return [v for v in rijen if zicht is None or v["code"] in zicht]


def _vestiging(code):
    v = db().execute("SELECT * FROM vestigingen WHERE code = ? AND actief = 1", (code,)).fetchone()
    if not v:
        abort(404)
    controleer_vestiging("papier", code)
    return v


def _lijst_gegevens(code):
    return dict(
        punten=db().execute("SELECT * FROM meetpunten WHERE vestiging=? AND actief=1 ORDER BY volgorde, naam", (code,)).fetchall(),
        taken=db().execute("SELECT * FROM schoonmaaktaken WHERE vestiging=? AND actief=1 ORDER BY CASE moment WHEN 'opening' THEN 0 ELSE 1 END, volgorde", (code,)).fetchall(),
        normen_kern=db().execute("SELECT * FROM normen WHERE soort='kern' ORDER BY volgorde").fetchall(),
        normen_ontvangst=db().execute("SELECT * FROM normen WHERE soort='ontvangst' ORDER BY volgorde").fetchall(),
    )


@bp.get("/")
@recht_nodig("papier")
def overzicht():
    lijst = _vestigingen()
    codes = [v["code"] for v in lijst]
    recent = []
    if codes:
        plaats = ",".join("?" for _ in codes)
        recent = db().execute(
            f"""SELECT r.vestiging, v.naam, r.datum, COUNT(*) AS aantal, MAX(r.ontvangen_op) AS ingevoerd,
                       MAX(r.gebruiker_naam) AS door, MAX(r.papier_door) AS papier_door
                FROM registraties r JOIN vestigingen v ON v.code = r.vestiging
                WHERE r.bron = 'papier' AND r.vestiging IN ({plaats})
                GROUP BY r.vestiging, r.datum ORDER BY ingevoerd DESC LIMIT 15""", codes).fetchall()
    return render_template("beheer/papier.html", lijst=lijst, recent=recent, vandaag_iso=vandaag().isoformat(),
                           min_iso=(vandaag() - timedelta(days=PAPIER_DAGEN_TERUG)).isoformat(),
                           eigen_code=session.get("vestiging"), alle=mag_alle("papier"))


@bp.get("/lijst")
@recht_nodig("papier")
def lijst():
    """Lege papieren noodlijst om af te drukken en in de winkel klaar te leggen."""
    v = _vestiging(request.args.get("vestiging") or session.get("vestiging") or "")
    logboek("papieren lijst afgedrukt", v["code"])
    return render_template("beheer/papier_lijst.html", v=v, **_lijst_gegevens(v["code"]))


def _regels_uit_formulier(f, gegevens):
    """Zet het formulier om in regels. Lege regels tellen niet mee."""
    regels, fouten = [], {}
    for p in gegevens["punten"]:
        for moment in ("opening", "sluiting"):
            k = f"t-{p['id']}-{moment}"
            waarde, cwaarde, maatregel = (f.get(f"{k}-waarde", "").strip(), f.get(f"{k}-cwaarde", "").strip(),
                                          f.get(f"{k}-maatregel", "").strip())
            if waarde or cwaarde or maatregel:
                regels.append(dict(sleutel=k, soort="temperatuur", meetpunt_id=p["id"], moment=moment,
                                   tijd=f.get(f"{k}-tijd"), waarde=waarde, controle_waarde=cwaarde,
                                   controle_tijd=f.get(f"{k}-ctijd"), maatregel=maatregel))
    for t in gegevens["taken"]:
        k = f"s-{t['id']}"
        if f.get(f"{k}-gedaan"):
            regels.append(dict(sleutel=k, soort="schoonmaak", taak_id=t["id"], tijd=f.get(f"{k}-tijd")))
    for soort, letter, aantal in (("ontvangst", "o", ONTVANGST_REGELS), ("kern", "k", KERN_REGELS)):
        geldige_normen = {n["sleutel"] for n in gegevens[f"normen_{soort}"]}
        for i in range(1, aantal + 1):
            k = f"{letter}-{i}"
            omschrijving = f.get(f"{k}-omschrijving", "").strip()
            waarde = f.get(f"{k}-waarde", "").strip()
            if not (omschrijving or waarde or f.get(f"{k}-maatregel", "").strip()):
                continue
            regel = dict(sleutel=k, soort=soort, tijd=f.get(f"{k}-tijd"), omschrijving=omschrijving,
                         norm=f.get(f"{k}-norm"), waarde=waarde, controle_waarde=f.get(f"{k}-cwaarde", "").strip(),
                         controle_tijd=f.get(f"{k}-ctijd") or f.get(f"{k}-tijd"), maatregel=f.get(f"{k}-maatregel", "").strip())
            if regel["norm"] not in geldige_normen:
                fouten[k] = "Kies wat je doet." if soort == "kern" else "Kies het soort product."
            if soort == "ontvangst":
                if f.get(f"{k}-verpakking") not in ("ja", "nee") or f.get(f"{k}-datum") not in ("ja", "nee"):
                    fouten.setdefault(k, "Vul in of de verpakking en de datum in orde waren.")
                regel.update(verpakking=f.get(f"{k}-verpakking") == "ja", datum_ok=f.get(f"{k}-datum") == "ja")
            regels.append(regel)
    return regels, fouten


@bp.route("/invoeren", methods=["GET", "POST"])
@recht_nodig("papier")
def invoeren():
    v = _vestiging(request.values.get("vestiging") or session.get("vestiging") or "")
    dag = lees_datum(request.values.get("datum"), vandaag())
    if dag > vandaag() or dag < vandaag() - timedelta(days=PAPIER_DAGEN_TERUG):
        flash(f"Je kunt een papieren lijst van de afgelopen {PAPIER_DAGEN_TERUG} dagen invoeren.", "fout")
        return redirect(url_for("papier.overzicht"))
    gegevens = _lijst_gegevens(v["code"])
    temps, taken, overig = papier_bestaand(v["code"], dag)
    fouten, algemeen = {}, None

    if request.method == "POST":
        papier_door = request.form.get("papier_door", "").strip()[:120]
        regels, fouten = _regels_uit_formulier(request.form, gegevens)
        fouten = {**papier_controleren(v, dag, [r for r in regels if r["sleutel"] not in fouten]), **fouten}
        if not papier_door:
            algemeen = "Vul in wie de lijst heeft ingevuld (de namen of parafen op het papier)."
        elif not regels:
            algemeen = "Er is niets ingevuld. Neem de waarden van het papier over."
        elif fouten:
            algemeen = f"Kijk de regels met een melding na ({len(fouten)})."
        else:
            aantal, afwijkingen = papier_opslaan(v, dag, papier_door, regels, session["gebruiker"], session["naam"])
            tekst = f"Papieren lijst ingevoerd: {aantal} registraties."
            if afwijkingen:
                tekst += f" {afwijkingen} afwijking{'en' if afwijkingen > 1 else ''} staan open in Afwijkingen."
            flash(tekst, "goed")
            return redirect(url_for("beheer.vestiging", code=v["code"], datum=dag.isoformat()))

    return render_template("beheer/papier_invoeren.html", v=v, dag=dag, dag_tekst=datum_tekst(dag, met_jaar=True),
                           temps=temps, taken_gedaan=taken, overig=overig, fouten=fouten, algemeen=algemeen,
                           f=request.form, ontvangst_regels=ONTVANGST_REGELS, kern_regels=KERN_REGELS, **gegevens)
