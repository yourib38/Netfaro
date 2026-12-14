"""Inloggen met het Kernvers-account (Microsoft Entra ID) en de testlogin.

De vestiging komt uit het veld Kantoor (officeLocation) van het account, bijvoorbeeld W01 of FAB.
De rol komt uit de app-rollen van de app-registratie 'HACCP Kernvers':
HACCP.Filiaalmanager, HACCP.Kwaliteit en HACCP.Beheerder. Zonder rol ben je Medewerker.
"""
import re
from urllib.parse import quote

import msal
import requests
from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for

from .db import db, logboek
from .rechten import ROLLEN, controleer_csrf, ingelogd

bp = Blueprint("auth", __name__)

GRAPH_ME = "https://graph.microsoft.com/v1.0/me?$select=id,displayName,userPrincipalName,officeLocation"

# Testaccounts, alleen als HACCP_TESTLOGIN=aan. Namen zoals in AD (test.winkel, test.kwaliteit).
TESTACCOUNTS = {
    "test.winkel": ("Test Winkel", "Medewerker", "W01"),
    "test.filiaal": ("Test Filiaalmanager", "Filiaalmanager", "W01"),
    "test.kwaliteit": ("Test Kwaliteit", "Kwaliteit", "FAB"),
    "test.beheer": ("Test Beheer", "Beheerder", None),
}


def entra_aan():
    c = current_app.config
    return bool(c["ENTRA_TENANT_ID"] and c["ENTRA_CLIENT_ID"] and c["ENTRA_CLIENT_SECRET"])


def _msal_app():
    c = current_app.config
    return msal.ConfidentialClientApplication(
        c["ENTRA_CLIENT_ID"],
        authority=f"https://login.microsoftonline.com/{c['ENTRA_TENANT_ID']}",
        client_credential=c["ENTRA_CLIENT_SECRET"],
    )


def zoek_vestiging(tekst):
    """Zet het veld Kantoor om naar een vestigingscode. 'W1', 'w01' en 'Winkel 01' worden W01."""
    if not tekst:
        return None
    tekst = tekst.strip()
    kandidaat = tekst.upper()
    m = re.fullmatch(r"W\s*0*(\d{1,2})", kandidaat)
    if m:
        kandidaat = f"W{int(m.group(1)):02d}"
    rij = db().execute(
        "SELECT code FROM vestigingen WHERE actief = 1 AND (UPPER(code) = ? OR LOWER(naam) = LOWER(?))",
        (kandidaat, tekst),
    ).fetchone()
    return rij["code"] if rij else None


def rol_uit_token(claims):
    rollen = set(claims.get("roles") or [])
    groepen = set(claims.get("groups") or [])
    for groep_id, groep_rol in current_app.config["ROL_GROEPEN"].items():
        if groep_id in groepen:
            rollen.add(f"HACCP.{groep_rol}")
    for naam in reversed(ROLLEN):  # hoogste rol wint
        if f"HACCP.{naam}" in rollen:
            return naam
    return "Medewerker"


def _start_sessie(gebruiker, naam, rol, vestiging, kantoor, testmodus):
    csrf = session.get("csrf")
    session.clear()
    session.permanent = True
    session.update(
        gebruiker=gebruiker,
        naam=naam,
        rol=rol,
        vestiging=vestiging,
        kantoor=kantoor or "",
        testmodus=testmodus,
    )
    if csrf:
        session["csrf"] = csrf
    logboek("ingelogd", f"rol {rol}, vestiging {vestiging or '-'}{' (testlogin)' if testmodus else ''}", gebruiker)


def _veilige_volgende(volgende):
    if volgende and volgende.startswith("/") and not volgende.startswith("//"):
        return volgende.rstrip("?")
    return url_for("registratie.vandaag")


@bp.get("/inloggen")
def inloggen():
    if ingelogd():
        return redirect(url_for("registratie.vandaag"))
    return render_template(
        "inloggen.html",
        entra=entra_aan(),
        testlogin=current_app.config["TESTLOGIN"],
        testaccounts=TESTACCOUNTS,
        volgende=request.args.get("volgende", ""),
    )


@bp.get("/inloggen/microsoft")
def inloggen_microsoft():
    if not entra_aan():
        abort(404)
    stroom = _msal_app().initiate_auth_code_flow(
        ["User.Read"],
        redirect_uri=url_for("auth.terug_van_microsoft", _external=True),
        prompt="select_account",
    )
    session["stroom"] = stroom
    session["volgende"] = request.args.get("volgende", "")
    return redirect(stroom["auth_uri"])


@bp.get("/auth/callback")
def terug_van_microsoft():
    if not entra_aan():
        abort(404)
    stroom = session.pop("stroom", None)
    volgende = session.pop("volgende", "")
    if not stroom:
        return redirect(url_for("auth.inloggen"))
    try:
        resultaat = _msal_app().acquire_token_by_auth_code_flow(stroom, request.args.to_dict())
    except ValueError:  # state klopt niet, bijvoorbeeld een oude of dubbele link
        return redirect(url_for("auth.inloggen"))
    if "error" in resultaat:
        logboek("inloggen mislukt", resultaat.get("error_description", resultaat["error"])[:300], "-")
        return render_template("melding.html", titel="Inloggen is niet gelukt",
                               tekst="Microsoft gaf een fout terug. Probeer het opnieuw. Lukt het niet, meld het bij ICT.",
                               terug=url_for("auth.inloggen")), 400

    claims = resultaat.get("id_token_claims", {})
    try:
        antwoord = requests.get(GRAPH_ME, headers={"Authorization": f"Bearer {resultaat['access_token']}"}, timeout=10)
        antwoord.raise_for_status()
        ik = antwoord.json()
    except requests.RequestException:
        return render_template("melding.html", titel="Je gegevens konden niet worden opgehaald",
                               tekst="De app kon Microsoft niet bereiken. Probeer het over een minuut opnieuw.",
                               terug=url_for("auth.inloggen")), 502

    gebruiker = (ik.get("userPrincipalName") or claims.get("preferred_username") or "").lower()
    naam = ik.get("displayName") or claims.get("name") or gebruiker
    kantoor = ik.get("officeLocation")
    rol = rol_uit_token(claims)
    vestiging = zoek_vestiging(kantoor)

    if vestiging is None and rol in ("Medewerker", "Filiaalmanager"):
        logboek("geen vestiging", f"Kantoor = '{kantoor or ''}'", gebruiker)
        return render_template("melding.html", titel="Je account hoort nog niet bij een vestiging",
                               tekst=f"Bij jouw account staat bij Kantoor: '{kantoor or 'leeg'}'. "
                                     "Vraag ICT om daar de code van je vestiging in te vullen, bijvoorbeeld W01 of FAB.",
                               terug=url_for("auth.uitloggen")), 403

    _start_sessie(gebruiker, naam, rol, vestiging, kantoor, testmodus=False)
    return redirect(_veilige_volgende(volgende))


@bp.post("/inloggen/test")
def inloggen_test():
    if not current_app.config["TESTLOGIN"]:
        abort(404)
    controleer_csrf()
    account = request.form.get("account", "")
    if account not in TESTACCOUNTS:
        abort(400)
    naam, rol, vestiging = TESTACCOUNTS[account]
    _start_sessie(f"{account}@intern.kernvers.nl", naam, rol, vestiging, vestiging, testmodus=True)
    return redirect(_veilige_volgende(request.form.get("volgende")))


@bp.get("/uitloggen")
def uitloggen():
    testmodus = session.get("testmodus", True)
    if session.get("gebruiker"):
        logboek("uitgelogd")
    session.clear()
    if entra_aan() and not testmodus:
        # Ook bij Microsoft uitloggen, anders logt de volgende persoon op een gedeelde pc als jou in.
        terug = quote(url_for("auth.inloggen", _external=True), safe="")
        return redirect(
            f"https://login.microsoftonline.com/{current_app.config['ENTRA_TENANT_ID']}"
            f"/oauth2/v2.0/logout?post_logout_redirect_uri={terug}"
        )
    return redirect(url_for("auth.inloggen"))
