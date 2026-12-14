"""/status voor Zabbix (hk-pim01). Alleen bereikbaar vanaf de adressen in HACCP_STATUS_IPS."""
from flask import Blueprint, abort, current_app, request

from .logica import status_voor_zabbix
from .db import db

bp = Blueprint("status", __name__)


@bp.before_request
def alleen_zabbix():
    if request.remote_addr not in current_app.config["STATUS_IPS"]:
        abort(403)


@bp.get("/status")
def status():
    """Aantal open afwijkingen, totaal en per vestiging."""
    return status_voor_zabbix()


@bp.get("/status/ontdekking")
def ontdekking():
    """Lijst met vestigingen voor low-level discovery in Zabbix: één item en trigger per vestiging."""
    return [{"{#VESTIGING}": r["code"], "{#NAAM}": r["naam"]}
            for r in db().execute("SELECT code, naam FROM vestigingen WHERE actief = 1 ORDER BY code")]
