"""Rollen en wie wat mag.

Medewerker      vult in voor de eigen vestiging
Filiaalmanager  + beheerpanel, afwijkingen afhandelen, correcties, papieren lijst invoeren en export
                  voor de eigen vestiging
Kwaliteit       alle vestigingen zien, meetpunten, taken en grenzen instellen, export, bewaren en back-up zien
Beheerder       alles, ook vestigingen, de bewaartermijn en het logboek
"""
import secrets
from functools import wraps

from flask import abort, redirect, request, session, url_for

ROLLEN = ("Medewerker", "Filiaalmanager", "Kwaliteit", "Beheerder")

# Wat elke rol mag. 'eigen' = alleen voor de eigen vestiging.
RECHTEN = {
    "registreren": {"Medewerker": "eigen", "Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "beheer": {"Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "afhandelen": {"Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "corrigeren": {"Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "export": {"Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "papier": {"Filiaalmanager": "eigen", "Kwaliteit": "alle", "Beheerder": "alle"},
    "bewaren": {"Kwaliteit": "alle", "Beheerder": "alle"},
    "inrichten": {"Kwaliteit": "alle", "Beheerder": "alle"},
    "vestigingen": {"Beheerder": "alle"},
    "instellingen": {"Beheerder": "alle"},
    "logboek": {"Beheerder": "alle"},
}


def ingelogd():
    return bool(session.get("gebruiker"))


def rol():
    return session.get("rol", "Medewerker")


def eigen_vestiging():
    return session.get("vestiging")


def werk_vestiging():
    """De vestiging waarvoor iemand nu invult. Kwaliteit en Beheerder kunnen wisselen."""
    if mag_alle("registreren"):
        return session.get("werk_vestiging") or eigen_vestiging()
    return eigen_vestiging()


def mag(actie, vestiging=None):
    bereik = RECHTEN.get(actie, {}).get(rol())
    if bereik == "alle":
        return True
    if bereik == "eigen":
        if vestiging is None:
            return eigen_vestiging() is not None
        return vestiging == eigen_vestiging()
    return False


def mag_alle(actie):
    return RECHTEN.get(actie, {}).get(rol()) == "alle"


def zichtbare_vestigingen(actie="beheer"):
    """None = alle vestigingen, anders een lijst met codes."""
    if mag_alle(actie):
        return None
    return [eigen_vestiging()] if mag(actie) else []


def login_nodig(functie):
    @wraps(functie)
    def binnen(*args, **kwargs):
        if not ingelogd():
            if request.path.startswith("/api/"):
                return {"ok": False, "fout": "niet-ingelogd", "bericht": "Log opnieuw in."}, 401
            return redirect(url_for("auth.inloggen", volgende=request.full_path))
        return functie(*args, **kwargs)
    return binnen


def recht_nodig(actie):
    def versier(functie):
        @wraps(functie)
        @login_nodig
        def binnen(*args, **kwargs):
            if not mag(actie):
                abort(403)
            return functie(*args, **kwargs)
        return binnen
    return versier


def controleer_vestiging(actie, vestiging):
    if not mag(actie, vestiging):
        abort(403)


# --- Bescherming tegen formulieren van andere websites (CSRF) ---

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def controleer_csrf():
    verwacht = session.get("csrf")
    gekregen = request.headers.get("X-CSRF-Token") or request.form.get("csrf")
    if not verwacht or not gekregen or not secrets.compare_digest(verwacht, gekregen):
        abort(400, description="Het formulier is verlopen. Laad de pagina opnieuw.")
