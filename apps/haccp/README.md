# HACCP-app voor Kernvers

De eigen app van Netfaro IT (FR07). Medewerkers in de winkels en de fabriek registreren hierin temperaturen, schoonmaak, ontvangst van goederen en kerntemperaturen. Installeren, Entra ID, Zabbix en telefoons: zie [hk-haccp01](../../docs/servers/hk-haccp01.md).

## Wat staat waar

| Map of bestand | Inhoud |
|---|---|
| `haccp/__init__.py` | Start van de app, instellingen en beveiligingsheaders |
| `haccp/auth.py` | Inloggen met Entra ID en de testaccounts |
| `haccp/rechten.py` | De vier rollen en wat ze mogen |
| `haccp/logica.py` | De regels: controlemeting, afwijking, opening en sluiting, `/status` |
| `haccp/registratie.py` | Schermen voor de medewerker en de API voor de app |
| `haccp/beheer.py` | Beheerpanel, afwijkingen, inrichten, export en logboek |
| `haccp/demo.py` | Commando's: standaard inrichten en demodata |
| `haccp/schema.sql` | De database |
| `haccp/templates/` | De schermen (HTML) en de service worker |
| `haccp/static/` | Opmaak, `app.js` (offline wachtrij en slider), iconen en lettertype |
| `haccp/static/logo/` | Logo van Kernvers: liggend logo en beeldmerk, voor een lichte en een donkere achtergrond |
| `deploy/` | Installatiescript, nginx, systemd, voorbeeld van `haccp.env` |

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
- Lettertype van de app: Atkinson Hyperlegible Next (SIL Open Font License, zie `haccp/static/fonts/OFL-licentie.txt`).
- Logo: beeldmerk is een K waarvan de bovenste arm een graankorrel is (kern en vers). Woordmerk in Young Serif (SIL Open Font License), omgezet naar lijnen. Kleuren: korstbruin `#573219`, graan `#e0ad4f`, meel `#f6ecd9`.

---
Laatst bijgewerkt: 14 december 2026
