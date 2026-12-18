# HACCP-app voor Kernvers

De eigen app van Netfaro IT (FR07). Medewerkers in de winkels en de fabriek registreren hierin temperaturen, schoonmaak, ontvangst van goederen en kerntemperaturen. Installeren, bijwerken, Entra ID, PIM+ en telefoons: zie [hk-haccp01](../../docs/servers/hk-haccp01.md). Handleidingen: [winkel](../../docs/handleidingen/haccp-medewerker.md) en [beheer](../../docs/handleidingen/haccp-beheerder.md).

Versie 1.2.1 (18 december 2026): nieuw logo van Kernvers en de kleuren navy en oranje. Versie 1.2.0 (15 december 2026): bewaartermijn van 8 jaar, nachtelijke back-up met hersteltest, wijzigingslog, papieren noodlijst invoeren, nieuw uiterlijk en testaccounts standaard uit.

## Wat staat waar

| Map of bestand | Inhoud |
|---|---|
| `haccp/__init__.py` | Start van de app, instellingen en beveiligingsheaders |
| `haccp/auth.py` | Inloggen met Entra ID en de testaccounts |
| `haccp/rechten.py` | De vier rollen en wat ze mogen |
| `haccp/logica.py` | De regels: controlemeting, afwijking, opening en sluiting, papieren lijst, `/status` |
| `haccp/registratie.py` | Schermen voor de medewerker en de API voor de app |
| `haccp/beheer.py` | Beheerpanel, afwijkingen, wijzigingslog, inrichten, export, bewaren en logboek |
| `haccp/papier.py` | Papieren noodlijst afdrukken en invoeren |
| `haccp/onderhoud.py` | Back-up, hersteltest, controle en opruimen na de bewaartermijn |
| `haccp/db.py` | Database, triggers die wijzigen en verwijderen tegenhouden, logboek met keten |
| `haccp/demo.py` | Commando's: standaard inrichten en demodata |
| `haccp/schema.sql` | De database |
| `haccp/templates/` | De schermen (HTML) en de service worker |
| `haccp/static/` | Opmaak, `app.js` (offline wachtrij, slider, zoeken, menu), pictogrammen (`iconen/symbolen.svg`) en lettertype |
| `haccp/static/logo/` | Logo van Kernvers: liggend logo en beeldmerk, voor een lichte en een donkere achtergrond |
| `deploy/` | Installatiescript, nginx, systemd (app, back-up, opruimen), rsyslog naar de logserver, voorbeeld van `haccp.env` |

## Op je eigen pc proberen

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
export HACCP_GEHEIM=test HACCP_DATABASE=./haccp.db HACCP_TESTLOGIN=aan HACCP_VEILIGE_COOKIE=uit
venv/bin/flask --app wsgi demo-data --dagen 14
venv/bin/flask --app wsgi run
```

Open http://localhost:5000 en kies een testaccount.

## Afspraken

- Geen geheimen in deze map. Die staan in `/etc/haccp/haccp.env` op de server en in Vaultwarden.
- Lettertype van de app: Source Sans 3 (SIL Open Font License, zie `haccp/static/fonts/OFL-licentie.txt`). Gewone nul en even brede cijfers, zodat temperaturen recht onder elkaar staan.
- Pictogrammen: zelf getekend, in `haccp/static/iconen/symbolen.svg`.
- Logo: het logo van Kernvers Groep B.V. (oranje cirkel met korenaar en twee bladeren, woordmerk "Kernvers" met "GROEP B.V." eronder), als scherpe SVG. In de kop de korte versie zonder "GROEP B.V.". Kleuren: navy `#1f2a44` (kop, knoppen, links) en oranje `#c8782a` (accent); in het beeldmerk ook crème `#fff6e8` en groen `#7fd1b9`/`#3fb8a5`.

---
Laatst bijgewerkt: 15 december 2026
