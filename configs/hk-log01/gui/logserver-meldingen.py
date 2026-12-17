#!/usr/bin/env python3
"""Meldingen van de log-GUI (Grafana) doorgeven aan PIM+.

Grafana stuurt elke melding (en het einde ervan) naar http://127.0.0.1:9095/melding.
PIM+ kijkt op https://logs.intern.kernvers.nl/status:
  "OK - geen meldingen"                      -> alles in orde
  "MELDING - 2 actief: <titel>; <titel>"     -> PIM+ maakt via de mail een ticket in Zammad
Komt in /usr/local/sbin/logserver-meldingen. Draait als dienst logserver-meldingen.
"""
import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAP = os.environ.get("STATE_DIRECTORY", "/var/lib/logserver-meldingen")
BESTAND = os.path.join(MAP, "actief.json")
SLOT = threading.Lock()


def lezen():
    try:
        with open(BESTAND, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def schrijven(actief):
    tijdelijk = BESTAND + ".nieuw"
    with open(tijdelijk, "w", encoding="utf-8") as f:
        json.dump(actief, f, ensure_ascii=False, indent=1)
    os.replace(tijdelijk, BESTAND)


def titel(melding):
    labels = melding.get("labels", {})
    tekst = melding.get("annotations", {}).get("summary") or labels.get("alertname", "melding")
    waar = labels.get("apparaat") or labels.get("locatie") or ""
    return f"{tekst} ({waar})" if waar else tekst


class Ontvanger(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/melding":
            self.send_error(404)
            return
        try:
            lengte = int(self.headers.get("Content-Length", "0"))
            bericht = json.loads(self.rfile.read(lengte) or b"{}")
        except ValueError:
            self.send_error(400)
            return
        with SLOT:
            actief = lezen()
            for melding in bericht.get("alerts", []):
                sleutel = melding.get("fingerprint") or titel(melding)
                if melding.get("status") == "firing":
                    actief[sleutel] = {"titel": titel(melding), "sinds": melding.get("startsAt", "")}
                else:
                    actief.pop(sleutel, None)
            schrijven(actief)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path not in ("/status", "/status/"):
            self.send_error(404)
            return
        with SLOT:
            actief = lezen()
        if actief:
            titels = "; ".join(sorted(m["titel"] for m in actief.values()))
            tekst = f"MELDING - {len(actief)} actief: {titels}\n"
        else:
            tekst = "OK - geen meldingen\n"
        tekst += f"Bijgewerkt: {datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}\n"
        data = tekst.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    os.makedirs(MAP, exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1", 9095), Ontvanger).serve_forever()
