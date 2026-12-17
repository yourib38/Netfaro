# hk-log01 – Logserver

> **Draait sinds 15 december 2026.** hk-haccp01 stuurt zijn logs al. Vanaf 17 december komt het hele netwerk erop: FortiGates, Proxmox-nodes, Linux- en Windows-servers.

Een aparte server die de logregels van het hele netwerk ontvangt en bewaart, netjes per soort apparaat in een eigen map.

## Waarom een aparte server

- **Logs horen niet op de server die ze maakt.** Wie een server overneemt, kan daar ook de logs wissen. Op een aparte server blijft een kopie staan. Dat is ook het bewijs bij de eis van Kernvers dat te zien is wie een meting heeft aangepast.
- **Niet op hk-dc01 (of hk-dc02).** Een domeincontroller doet alleen AD en DNS:
  - elke extra dienst is een extra ingang op de belangrijkste server van het netwerk;
  - wie logs wil lezen, zou dan bij de domeincontroller moeten kunnen;
  - loopt de schijf vol met logs, dan kan AD stoppen;
  - Windows heeft zelf geen syslog-server, dus er moet extra software op de domeincontroller.
- **Klein en gratis.** Eén Ubuntu-VM met rsyslog. Geen licentie nodig.
- **Later uit te breiden.** Willen jullie zoeken en dashboards, dan kan Graylog of Wazuh op deze server.
- **Fortinet:** de FortiAnalyzer heeft geen licentie. Daarom sturen de FortiGates en FortiPAM hun logs zelf naar hk-log01 (syslog).

## VM

| Instelling | Waarde |
|---|---|
| Naam / VM-nummer / VM-ID | hk-log01 / VM28 / 128 |
| Node | pve001 (in HA) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 sockets × 2 cores / 6 GB (was 4 GB, meer voor de GUI) / 200 GB op `ceph-vm` |
| Netwerk | `vmbr0`, zonder VLAN Tag (VLAN 30, beheer), VirtIO, interface `ens18` |
| Gebruiker | `netfaro` (met sudo) |
| Seriële poort | Serial Port 0, voor de xterm.js-console |
| Qemu Agent | uit |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.30.41/24 |
| Gateway | 10.1.30.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| Tijd | 10.1.20.10. Kloppen de tijden niet, dan zijn de logs weinig waard |
| Ontvangt | TCP 514 en UDP 514 (syslog) |
| Firewall | Regel 67 `F33-Servers-Syslog` (VLAN 20 naar hk-log01, 514) en regel 68 `F34-Log01-DNS-NTP` op FGT-HQ-01 |

## Installeren

1. Maak de VM aan met de waarden hierboven en installeer Ubuntu. Stel het vaste IP, DNS en de tijd in. Controleer in `/etc/netplan/*.yaml` dat bij `routes` staat `via: 10.1.30.1`, niet het subnetmasker.
2. Maak op hk-dc01 in PowerShell het DNS-record:
   ```powershell
   Add-DnsServerResourceRecordA -ZoneName intern.kernvers.nl -Name hk-log01 -IPv4Address 10.1.30.41
   ```
3. Op hk-log01:
   ```bash
   git clone https://github.com/yourib38/Netfaro
   cd Netfaro/configs/hk-log01
   sudo bash installeren.sh
   ```
4. Op hk-haccp01:
   ```bash
   cd ~/Netfaro && git pull
   sudo install -m 644 apps/haccp/deploy/rsyslog-logserver.conf /etc/rsyslog.d/60-logserver.conf
   sudo systemctl restart rsyslog
   logger -t haccp "test van hk-haccp01 naar de logserver"
   ```
5. Kijk op hk-log01 of de regel binnen is:
   ```bash
   sudo tail /var/log/ontvangen/haccp/$(date +%Y)/$(date +%F).log
   ```
6. Andere Linux-servers: zet `configs/hk-log01/doorsturen.conf` op dezelfde manier neer (stap 4, met `doorsturen.conf`).
7. Zet VM 128 in HA (staat erin) en in de Veeam-job. Laat PIM+ de vrije ruimte bewaken via SNMP (`snmpd` op hk-log01).

**Let op:**
- Zonder firewallregel F33 komen de logs van VLAN 20 niet aan in VLAN 30 (zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#regels)).
- rsyslog draait op Ubuntu als gebruiker `syslog`, niet als root. Daarom is `syslog` eigenaar van `/var/log/ontvangen`. Is de map van root, dan ontvangt hk-log01 de regels wel, maar schrijft hij niets weg.
- rsyslog op hk-haccp01 bewaart regels die niet weg kunnen (max. 200 MB) en stuurt ze later. Er gaat dus niets verloren als hk-log01 even uit staat.
- De map hangt af van het IP-adres van de afzender, via `apparaten.json`. Een apparaat dat er niet in staat, komt in `onbekend/<ip-adres>`.
- Windows heeft zelf geen syslog. Daarom draait op de Windows-servers Fluent Bit (gratis, open source) met `configs/hk-log01/fluent-bit.conf`. Installeren: in PowerShell als administrator `irm https://raw.githubusercontent.com/yourib38/Netfaro/main/configs/hk-log01/windows-installeren.ps1 | iex`. In de Windows-regels op hk-log01 staat het event-nummer vooraan, bijv. `EventID=4625` (foute login).

## Testen

1. Op hk-haccp01:
   ```bash
   logger -t haccp "test van hk-haccp01"
   ```
2. Op hk-log01:
   ```bash
   sudo tail /var/log/ontvangen/haccp/$(date +%Y)/$(date +%F).log
   ```
3. Zet daarna op hk-log01 rsyslog even uit (`sudo systemctl stop rsyslog`), log in de HACCP-app uit en weer in, en zet rsyslog weer aan (`sudo systemctl start rsyslog`). Binnen een minuut staan de regels er alsnog. Zo zie je dat er niets verloren gaat.

Ook inloggen, uitloggen, een opgeslagen meting en een correctie in de app komen als regel op hk-log01.

## Waar staat wat

Indeling: **locatie / soort / apparaat / dag**. Kernvers bestaat uit drie werelden: hoofdkantoor, fabriek en winkels.

```
/var/log/ontvangen/
├── hoofdkantoor/  fortinet/ (fgt-hq-01)  proxmox/ (pve001-003)  windows/ (hk-dc01, hk-dc02, hk-fs01, ...)  linux/ (hk-haccp01, hk-lms01, ...)
├── fabriek/       fortinet/ (fgt-ot-01, fb-pam01)  proxmox/ (pve004, pve005)  scada/ (ot-fuxa01)
├── winkel-w01/    fortinet/ (fgt-winkel-01)  kassa/ (w01-kassa01, als die er is)
├── haccp/         <jaar>/<datum>.log
└── onbekend/      <ip-adres>/
```

| Map | Wat | Hoe lang |
|---|---|---|
| `<locatie>/<soort>/<apparaat>/<datum>.log` | Alles van dat apparaat, per dag | 1 jaar |
| `haccp/<jaar>/<datum>.log` | Het logboek van de HACCP-app (correcties, registraties, inloggen, back-ups) | 8 jaar |
| `onbekend/<ip-adres>/<datum>.log` | Afzender staat niet in `apparaten.json` | 1 jaar |

- De FortiSwitches en FortiAP's sturen niet zelf: hun meldingen zitten in de logs van hun FortiGate. Het verkeer in de fabriek en de winkel staat in de logs van FGT-OT-01 en FGT-WINKEL-01.
- De PLC's (productielijnen) sturen bewust niets naar IT.

Nieuw apparaat: zet een regel in `/etc/rsyslog.d/apparaten.json` (IP-adres en map) en doe `sudo systemctl restart rsyslog`.

- Elke nacht om 03:15 pakt `logserver-opruimen` de bestanden van gisteren in (`.log.gz`) en gooit weg wat ouder is dan de termijn.
- Lezen: `sudo zgrep 'correctie' /var/log/ontvangen/haccp/2026/*.gz`
- Alleen `syslog`, root en de groep `adm` kunnen de logs lezen. Inloggen op hk-log01 gaat via FortiPAM.

## Log-GUI (Grafana)

Op **https://logs.intern.kernvers.nl** staan alle logs in een webpagina. Alleen bereikbaar vanuit beheer (VLAN 30).

| Onderdeel | Wat het doet |
|---|---|
| Grafana | De GUI: dashboards en zoeken. Inloggen met Microsoft (Entra ID), app-registratie "Logserver Kernvers" (client-ID `cddab0f8-53f9-4e06-b96c-77bf82f13314`, toewijzing verplicht) |
| Loki | Zoekmachine achter de GUI. Logs 1 jaar doorzoekbaar (`/var/lib/loki`) |
| Alloy | Leest de mappen in `/var/log/ontvangen` en zet ze in Loki. De mappen blijven de echte bron |
| nginx | HTTPS met een certificaat van Kernvers-CA, alleen voor 10.1.30.0/24 |
| logserver-meldingen | Meldingen voor PIM+ op `https://logs.intern.kernvers.nl/status` |

**Dashboards** (map Kernvers): Overzicht (startpagina, de drie locaties naast elkaar), Logs zoeken, Fortinet, Windows en AD, Proxmox, Linux-servers, HACCP-app.

**Rollen in Entra ID** (Enterprise applications → Logserver Kernvers → Users and groups):

| Rol | Voor wie | In Grafana |
|---|---|---|
| Beheerder (Netfaro IT) | Netfaro IT | Admin |
| Lezer (ICT Kernvers) | ICT van Kernvers | Viewer: dashboards en zoeken |

Wie geen rol heeft, komt er niet in. Nood-account: `noodbeheer`, wachtwoord in `/etc/grafana/noodbeheer.wachtwoord` (zet het in Vaultwarden).

**Meldingen** (Grafana → Alerting, map "Kernvers meldingen"):

| Melding | Wanneer |
|---|---|
| Veel foute logins | Meer dan 10 in 5 minuten (Windows, Linux, Proxmox), of meer dan 3 beheerlogins op een FortiGate/FortiPAM |
| Apparaat stuurt 15 minuten niets | Wel logs in de laatste 24 uur, niet in de laatste 15 minuten. Linux en Proxmox sturen elke 5 minuten een `-- MARK --` |
| Verdachte gebeurtenis op Windows | Logboek gewist (1102/104), account geblokkeerd (4740), nieuwe service (7045) |
| Wijziging in een AD-groep of nieuw account | 4720, 4728, 4732, 4756 |
| Aanval gezien door FortiGate | IPS, virus, anomaly, botnet |
| Mogelijke poortscan | Meer dan 200 geblokkeerde verbindingen in 1 minuut vanaf één adres |
| Nieuw account of verdachte sudo op Linux | useradd, foute sudo-wachtwoorden |

PIM+ kijkt op `/status`: `OK - geen meldingen` of `MELDING - …`. Bij een melding maakt PIM+ via de mail een ticket in Zammad.

**Installeren of bijwerken** (op hk-log01, vanuit `~/Netfaro/configs/hk-log01/gui`):

```bash
cd ~/Netfaro && git pull
sudo bash configs/hk-log01/gui/gui-installeren.sh
sudo bash configs/hk-log01/gui/gui-certificaat.sh   # na certreq op hk-ca01, zie hieronder
sudo bash configs/hk-log01/gui/gui-entra.sh         # client-ID en secret van de app-registratie
```

Certificaat: kopieer `/etc/logserver/tls/logs.csr` naar hk-ca01 en vraag het aan met template WebServer:

```powershell
certreq -submit -attrib "CertificateTemplate:WebServer" logs.csr logs.cer
```

Zet `logs.cer` en het rootcertificaat (`kernvers-ca.cer`) in `/tmp` op hk-log01 en draai `gui-certificaat.sh`.

De VM heeft voor de GUI 6 GB geheugen nodig (was 4 GB).

## Bestanden

| Bestand in `configs/hk-log01` | Komt op hk-log01 in |
|---|---|
| `50-ontvangen.conf` | `/etc/rsyslog.d/50-ontvangen.conf` |
| `apparaten.json` | `/etc/rsyslog.d/apparaten.json` (welk IP-adres in welke map) |
| `logserver-opruimen` | `/usr/local/sbin/logserver-opruimen` |
| `logserver-opruimen.service` en `.timer` | `/etc/systemd/system/` |
| `doorsturen.conf` | Op de Linux-servers en Proxmox-nodes: `/etc/rsyslog.d/60-logserver.conf` |
| `gui/` | De log-GUI: Grafana, Loki, Alloy, nginx, dashboards en meldingen (zie hierboven) |
| `fluent-bit.conf` en `windows-installeren.ps1` | Op de Windows-servers: `C:\Program Files\fluent-bit\conf\logserver.conf` (dienst `fluent-bit`) |

---
Laatst bijgewerkt: 17 december 2026
