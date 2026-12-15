"""HACCP-registratie voor Kernvers Groep B.V.

Gebouwd door ICT-partner Netfaro IT. Starten: gunicorn wsgi:app (zie deploy/installeren.sh).
"""
import logging
import os
from datetime import timedelta

from flask import Flask, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from . import hulp
from .db import sluit_db

VERSIE = "1.2.0"


def _aan(waarde, standaard=False):
    if waarde is None:
        return standaard
    return waarde.strip().lower() in ("1", "aan", "ja", "true", "on")


def _rol_groepen(tekst):
    """HACCP_ROL_GROEPEN=<groep-id>=Kwaliteit,<groep-id>=Beheerder (alleen nodig zonder app-rollen)."""
    uitkomst = {}
    for deel in (tekst or "").split(","):
        if "=" in deel:
            groep, rol = deel.split("=", 1)
            uitkomst[groep.strip()] = rol.strip()
    return uitkomst


def create_app(testconfig=None):
    app = Flask(__name__)
    omgeving = os.environ
    app.config.update(
        SECRET_KEY=omgeving.get("HACCP_GEHEIM", ""),
        DATABASE=omgeving.get("HACCP_DATABASE", "/var/lib/haccp/haccp.db"),
        BACKUP_MAP=omgeving.get("HACCP_BACKUP_MAP", "/var/backups/haccp"),
        ENTRA_TENANT_ID=omgeving.get("ENTRA_TENANT_ID", "").strip(),
        ENTRA_CLIENT_ID=omgeving.get("ENTRA_CLIENT_ID", "").strip(),
        ENTRA_CLIENT_SECRET=omgeving.get("ENTRA_CLIENT_SECRET", "").strip(),
        TESTLOGIN=_aan(omgeving.get("HACCP_TESTLOGIN")),
        ROL_GROEPEN=_rol_groepen(omgeving.get("HACCP_ROL_GROEPEN")),
        STATUS_IPS=[ip.strip() for ip in omgeving.get("HACCP_STATUS_IPS", "127.0.0.1,10.1.30.30").split(",") if ip.strip()],
        SESSION_COOKIE_NAME="haccp_sessie",
        SESSION_COOKIE_SECURE=_aan(omgeving.get("HACCP_VEILIGE_COOKIE"), True),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),  # één werkdag
        MAX_CONTENT_LENGTH=256 * 1024,
        VERSIE=VERSIE,
    )
    if testconfig:
        app.config.update(testconfig)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("HACCP_GEHEIM ontbreekt in /etc/haccp/haccp.env")

    # nginx staat ervoor: gebruik het echte IP-adres en https van de bezoeker.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    from . import auth, beheer, onderhoud, papier, registratie, status
    from .demo import registreer_commandos
    from .rechten import csrf_token, eigen_vestiging, ingelogd, mag, mag_alle, werk_vestiging

    app.register_blueprint(auth.bp)
    app.register_blueprint(registratie.bp)
    app.register_blueprint(beheer.bp)
    app.register_blueprint(papier.bp)
    app.register_blueprint(status.bp)
    app.teardown_appcontext(sluit_db)
    registreer_commandos(app)
    onderhoud.registreer(app)

    app.jinja_env.filters.update(
        graden=hulp.graden, getal=hulp.getal_tekst, kortgetal=hulp.kort_getal, tijd=hulp.tijd_tekst, datumtijd=hulp.datum_tijd_tekst,
        datum=hulp.datum_tekst, isodatum=hulp.lokale_datum,
    )
    app.jinja_env.globals.update(grens=hulp.grens_tekst)

    @app.context_processor
    def algemeen():
        werk = None
        if ingelogd() and werk_vestiging():
            from .db import db
            werk = db().execute("SELECT * FROM vestigingen WHERE code = ?", (werk_vestiging(),)).fetchone()
        wachten = None
        if ingelogd():
            from .db import instelling
            wachten = instelling("controle_wachten")
        return dict(ingelogd=ingelogd(), mag=mag, mag_alle=mag_alle, csrf=csrf_token, werk=werk,
                    eigen=eigen_vestiging(), versie=VERSIE, testlogin=app.config["TESTLOGIN"], controle_wachten=wachten)

    @app.after_request
    def beveiliging(antwoord):
        h = antwoord.headers
        h.setdefault("Content-Security-Policy",
                     "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
                     "connect-src 'self'; manifest-src 'self'; worker-src 'self'; frame-ancestors 'none'; "
                     "base-uri 'self'; form-action 'self'")
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("Referrer-Policy", "same-origin")
        h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.path != "/sw.js" and antwoord.mimetype == "text/html":
            h.setdefault("Cache-Control", "no-store" if request.path.startswith("/beheer") else "no-cache")
        return antwoord

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def fout(e):
        teksten = {
            400: ("Dat ging niet goed", e.description if isinstance(e.description, str) else "Laad de pagina opnieuw."),
            403: ("Geen toegang", "Je account mag deze pagina niet openen. Denk je dat dit niet klopt? Meld het bij ICT."),
            404: ("Pagina niet gevonden", "Deze pagina bestaat niet (meer)."),
        }
        titel, tekst = teksten[e.code]
        if request.path.startswith("/api/") or request.path.startswith("/status"):
            return {"ok": False, "fout": e.code, "bericht": tekst}, e.code
        return render_template("melding.html", titel=titel, tekst=tekst, terug="/"), e.code

    return app
