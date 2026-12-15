"""Schermen voor de medewerker: vandaag, temperaturen, schoonmaak, ontvangst en kerntemperatuur."""
from flask import (Blueprint, current_app, make_response, redirect, render_template, request, send_from_directory,
                   session, url_for)

from .db import db, logboek
from .hulp import datum_tekst, lokaal, nu, vandaag
from .logica import Ongeldig, controle_tijden, dagstatus, deadline, huidig_moment, open_controles, verwerk
from .rechten import controleer_csrf, ingelogd, login_nodig, mag, mag_alle, werk_vestiging

bp = Blueprint("registratie", __name__)


def _vestiging_of_kiezen():
    code = werk_vestiging()
    if not code:
        return None
    return db().execute("SELECT * FROM vestigingen WHERE code = ? AND actief = 1", (code,)).fetchone()


def _gekozen_moment(v):
    gekozen = request.args.get("moment")
    return gekozen if gekozen in ("opening", "sluiting") else huidig_moment(v)


def _open_controles_per(v_code):
    lijst = {}
    for r in open_controles(v_code):
        vanaf, uiterlijk = controle_tijden(r)
        lijst[r["uuid"]] = dict(rij=r, vanaf=lokaal(vanaf), uiterlijk=lokaal(uiterlijk), te_laat=nu() > uiterlijk)
    return lijst


@bp.get("/", endpoint="vandaag")
@login_nodig
def vandaag_scherm():
    v = _vestiging_of_kiezen()
    if not v:
        return redirect(url_for("registratie.kies_vestiging"))
    status = dagstatus([v["code"]])[v["code"]]
    controles = _open_controles_per(v["code"])
    vandaag_lijst = db().execute(
        """SELECT * FROM registraties WHERE vestiging = ? AND datum = ? ORDER BY gemeten_op DESC LIMIT 30""",
        (v["code"], vandaag().isoformat())).fetchall()
    moment = huidig_moment(v)
    klaar_voor = lokaal(deadline(v, vandaag(), moment)).strftime("%H:%M")
    return render_template("vandaag.html", v=v, status=status, moment=moment, controles=controles,
                           lijst=vandaag_lijst, dag=datum_tekst(vandaag()), klaar_voor=klaar_voor)


@bp.route("/vestiging-kiezen", methods=["GET", "POST"])
@login_nodig
def kies_vestiging():
    if not mag_alle("registreren"):
        if not werk_vestiging():
            return render_template("melding.html", titel="Je account hoort nog niet bij een vestiging",
                                   tekst="Vraag ICT om bij Kantoor de code van je vestiging in te vullen.",
                                   terug=url_for("auth.uitloggen")), 403
        return redirect(url_for("registratie.vandaag"))
    if request.method == "POST":
        controleer_csrf()
        code = request.form.get("vestiging")
        if db().execute("SELECT 1 FROM vestigingen WHERE code = ? AND actief = 1", (code,)).fetchone():
            session["werk_vestiging"] = code
            logboek("werkvestiging gekozen", code)
        terug = request.form.get("terug") or ""
        if not terug.startswith("/") or terug.startswith("//") or terug.startswith("/vestiging-kiezen"):
            terug = url_for("registratie.vandaag")
        return redirect(terug)
    from .beheer import _tegel
    lijst = db().execute("SELECT * FROM vestigingen WHERE actief = 1 ORDER BY soort, code").fetchall()
    status = dagstatus([v["code"] for v in lijst])
    staat = {code: _tegel(s) for code, s in status.items()}
    terug = request.args.get("terug") or ""
    return render_template("kies_vestiging.html", lijst=lijst, staat=staat,
                           terug=terug if terug.startswith("/") and not terug.startswith("//") else "")


@bp.get("/temperatuur")
@login_nodig
def temperatuur():
    v = _vestiging_of_kiezen()
    if not v:
        return redirect(url_for("registratie.kies_vestiging"))
    moment = _gekozen_moment(v)
    punten = db().execute(
        "SELECT * FROM meetpunten WHERE vestiging = ? AND actief = 1 ORDER BY volgorde, naam", (v["code"],)).fetchall()
    laatste = {}
    for r in db().execute(
            """SELECT * FROM registraties WHERE soort='temperatuur' AND vestiging=? AND datum=? AND moment=?
               ORDER BY gemeten_op""", (v["code"], vandaag().isoformat(), moment)):
        laatste[r["meetpunt_id"]] = r
    controles = {c["rij"]["meetpunt_id"]: c for c in _open_controles_per(v["code"]).values()
                 if c["rij"]["soort"] == "temperatuur"}
    return render_template("temperatuur.html", v=v, moment=moment, punten=punten, laatste=laatste,
                           controles=controles, dag=datum_tekst(vandaag()))


@bp.get("/schoonmaak")
@login_nodig
def schoonmaak():
    v = _vestiging_of_kiezen()
    if not v:
        return redirect(url_for("registratie.kies_vestiging"))
    moment = _gekozen_moment(v)
    taken = db().execute(
        "SELECT * FROM schoonmaaktaken WHERE vestiging=? AND moment=? AND actief=1 ORDER BY volgorde, taak",
        (v["code"], moment)).fetchall()
    gedaan = {r["taak_id"]: r for r in db().execute(
        "SELECT * FROM registraties WHERE soort='schoonmaak' AND vestiging=? AND datum=?",
        (v["code"], vandaag().isoformat()))}
    return render_template("schoonmaak.html", v=v, moment=moment, taken=taken, gedaan=gedaan,
                           dag=datum_tekst(vandaag()))


def _normen(soort):
    return db().execute("SELECT * FROM normen WHERE soort = ? ORDER BY volgorde", (soort,)).fetchall()


def _vandaag_soort(v_code, soort):
    return db().execute(
        "SELECT * FROM registraties WHERE soort=? AND vestiging=? AND datum=? ORDER BY gemeten_op DESC",
        (soort, v_code, vandaag().isoformat())).fetchall()


@bp.get("/ontvangst")
@login_nodig
def ontvangst():
    v = _vestiging_of_kiezen()
    if not v:
        return redirect(url_for("registratie.kies_vestiging"))
    controles = [c for c in _open_controles_per(v["code"]).values() if c["rij"]["soort"] == "ontvangst"]
    return render_template("ontvangst.html", v=v, normen=_normen("ontvangst"), lijst=_vandaag_soort(v["code"], "ontvangst"),
                           controles=controles, dag=datum_tekst(vandaag()))


@bp.get("/kerntemperatuur")
@login_nodig
def kern():
    v = _vestiging_of_kiezen()
    if not v:
        return redirect(url_for("registratie.kies_vestiging"))
    controles = [c for c in _open_controles_per(v["code"]).values() if c["rij"]["soort"] == "kern"]
    return render_template("kern.html", v=v, normen=_normen("kern"), lijst=_vandaag_soort(v["code"], "kern"),
                           controles=controles, dag=datum_tekst(vandaag()))


# ---------------------------------------------------------------- API voor de app (ook voor de offline wachtrij)

@bp.post("/api/registraties")
@login_nodig
def api_registratie():
    controleer_csrf()
    data = request.get_json(silent=True) or {}
    vestiging = data.get("vestiging") or werk_vestiging()
    if not mag("registreren", vestiging):
        return {"ok": False, "fout": "geen-recht", "bericht": "Je mag niet invullen voor deze vestiging."}, 403
    # Een registratie uit de wachtrij moet van dezelfde persoon zijn.
    if data.get("gebruiker") and data["gebruiker"] != session["gebruiker"]:
        return {"ok": False, "fout": "andere-gebruiker", "bericht": "Deze registratie is van iemand anders."}, 409
    try:
        antwoord = verwerk(data, session["gebruiker"], session["naam"], vestiging, strikt=not data.get("offline"))
    except Ongeldig as fout:
        return {"ok": False, "fout": "ongeldig", "bericht": fout.bericht, "maatregel_nodig": fout.maatregel_nodig}, 422
    return antwoord, 200 if antwoord["al_ontvangen"] else 201


@bp.get("/api/sessie")
def api_sessie():
    if not ingelogd():
        return {"ingelogd": False}
    return {"ingelogd": True, "gebruiker": session["gebruiker"], "vestiging": werk_vestiging()}


# ---------------------------------------------------------------- PWA

@bp.get("/sw.js")
def service_worker():
    antwoord = make_response(render_template("sw.js"))
    antwoord.mimetype = "text/javascript"
    antwoord.headers["Cache-Control"] = "no-cache"
    return antwoord


@bp.get("/manifest.webmanifest")
def manifest():
    antwoord = send_from_directory(current_app.static_folder, "manifest.webmanifest", max_age=3600)
    antwoord.mimetype = "application/manifest+json"
    return antwoord


@bp.get("/offline")
def offline():
    return render_template("offline.html")


@bp.get("/favicon.ico")
def favicon():
    return send_from_directory(current_app.static_folder, "iconen/favicon.ico", max_age=86400)
