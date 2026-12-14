# hk-haccp01 – HACCP-app (eigen app)

> **App gebouwd, VM nog niet.** De code staat in [apps/haccp](../../apps/haccp). Getest op Ubuntu 24.04 met de testaccounts. Inloggen met Entra ID wacht op de tenant.

Medewerkers in de winkels en de fabriek vullen hierin temperaturen, schoonmaak, ontvangst van goederen en kerntemperaturen in (FR07). Het beheerpanel laat per vestiging zien wat er is ingevuld. De app werkt in de browser en is als app op een telefoon te zetten (PWA), ook op een iPhone. Zonder verbinding kun je verder invullen: de app verstuurt het later.

## Wat de app doet

| Scherm | Wat |
|---|---|
| Vandaag | Wat er voor de opening of sluiting nog moet, en wat er al is ingevuld |
| Temperaturen | Koelingen, vriezers en vitrines. Twee keer per dag: opening en sluiting |
| Schoonmaak | Taken van de opening of sluiting afvinken |
| Ontvangst goederen | Bij elke levering: temperatuur, verpakking en houdbaarheidsdatum |
| Kerntemperatuur | Bij bereiden, opwarmen en warmhouden |
| Beheerpanel | Per vestiging: opening en sluiting klaar of te laat, afwijkingen, alles van een dag |
| Afwijkingen | Open afwijkingen afhandelen |
| Meetpunten en taken, Grenzen | Meetpunten, schoonmaaktaken en grenzen instellen. "Overnemen in alle winkels" zet ze in één keer in 34 winkels |
| Export NVWA | Alle registraties van een periode, als lijst om af te drukken of als bestand voor Excel |
| Logboek | Wie heeft wanneer ingelogd, ingevuld of iets veranderd |

## Rollen

| Rol | Mag | Hoe krijg je de rol |
|---|---|---|
| Medewerker | Invullen voor de eigen vestiging | Iedereen die kan inloggen en een vestiging heeft |
| Filiaalmanager | + beheerpanel, afwijkingen afhandelen, correcties en export van de eigen vestiging | App-rol `HACCP.Filiaalmanager` |
| Kwaliteit | Alle vestigingen zien, meetpunten, taken en grenzen instellen, export | App-rol `HACCP.Kwaliteit` |
| Beheerder | Alles, ook vestigingen en het logboek | App-rol `HACCP.Beheerder` |

De vestiging komt uit het veld **Kantoor** (Office location) van het account: `W01` t/m `W34` of `FAB`. Kwaliteit en Beheerder kunnen ook voor een andere vestiging invullen.

## Als een temperatuur buiten de grens valt

1. De app vraagt om één controlemeting. Koeling, vriezer en vitrine na 30 minuten, kern en ontvangst meteen.
2. Is de controlemeting goed, dan is het klaar.
3. Is de controlemeting ook fout, dan moet de medewerker een maatregel invullen. Het wordt een afwijking: rood in het beheerpanel en een ticket in Zammad via Zabbix.
4. Wordt de controlemeting na 60 minuten nog niet gedaan, dan wordt het ook een afwijking.
5. Een filiaalmanager of Kwaliteit handelt de afwijking af in het beheerpanel. Dan verdwijnt hij uit Zabbix.

Verpakking of houdbaarheidsdatum niet in orde bij ontvangst is meteen een afwijking. Een registratie kan niet worden aangepast of verwijderd. Een correctie komt ernaast te staan, met reden en naam.

## Techniek

| Wat | Keuze |
|---|---|
| Taal | Python 3.12 met Flask. Namen in de code in het Nederlands |
| App-server | gunicorn, service `haccp`, luistert alleen op 127.0.0.1:8000 |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Inloggen | Microsoft Entra ID (MSAL, app-registratie "HACCP Kernvers"). Tot de tenant er is: testaccounts |
| Database | SQLite in `/var/lib/haccp/haccp.db`. Veeam neemt hem mee met de VM |
| Telefoon | PWA: manifest, iconen en service worker. Geen App Store nodig |
| Offline | Registraties wachten op het toestel en gaan door als er weer verbinding is |
| Melding | Zabbix leest `/status` elke minuut (alleen vanaf hk-pim01) |
| Geheimen | `/etc/haccp/haccp.env`, nooit op GitHub |

| Map op de VM | Wat |
|---|---|
| `/opt/haccp` | De app |
| `/etc/haccp/haccp.env` | Instellingen en geheimen (root:haccp, 640) |
| `/etc/haccp/tls` | Sleutel en certificaat |
| `/var/lib/haccp` | Database |

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 127 / pve003 (in HA, regel `node3`) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 cores / 2 GB / 20 GB op `ceph-vm` |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | aan |
| Seriële poort | Serial Port 0, voor de xterm.js-console (plakken met Ctrl+Shift+V) |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.70/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| FQDN | hk-haccp01.intern.kernvers.nl |
| Adres voor medewerkers | https://haccp.intern.kernvers.nl (CNAME naar hk-haccp01) |
| Tijd | 10.1.20.10 |

## Installeren

1. Maak de VM aan met de waarden hierboven en installeer Ubuntu. Stel het vaste IP, DNS en tijd in.
2. Maak op hk-dc01 in PowerShell de DNS-records:
   ```powershell
   Add-DnsServerResourceRecordA -ZoneName intern.kernvers.nl -Name hk-haccp01 -IPv4Address 10.1.20.70
   Add-DnsServerResourceRecordCName -ZoneName intern.kernvers.nl -Name haccp -HostNameAlias hk-haccp01.intern.kernvers.nl
   ```
3. Op hk-haccp01:
   ```bash
   git clone https://github.com/yourib38/Netfaro
   cd Netfaro/apps/haccp
   sudo bash deploy/installeren.sh
   sudo cp /etc/haccp/tls/haccp.csr /tmp/
   ```
4. Op hk-ca01 in PowerShell:
   ```powershell
   mkdir C:\certs
   scp netfaro@10.1.20.70:/tmp/haccp.csr C:\certs\
   certreq -submit -attrib "CertificateTemplate:WebServer" C:\certs\haccp.csr C:\certs\haccp.cer
   certutil -ca.cert C:\certs\kernvers-ca.cer
   scp C:\certs\haccp.cer netfaro@10.1.20.70:/tmp/
   ```
   Kies bij `certreq` de CA Kernvers-CA.
5. Op hk-haccp01:
   ```bash
   sudo cp /tmp/haccp.cer /etc/haccp/tls/haccp.crt
   sudo systemctl reload nginx
   ```
6. Open op Test-Win https://haccp.intern.kernvers.nl en log in als `test.winkel`.
7. Zet de demodata erin (34 winkels en de fabriek, 14 dagen terug):
   ```bash
   sudo haccp-beheer demo-data --dagen 14
   ```
8. Zet VM 127 in HA (regel `node3`) en in de Veeam-job. Installeer de Zabbix-agent.

**Let op:**
- `kernvers-ca.cer` heb je nodig voor de telefoons. Bewaar hem in de teammap.
- Draai `demo-data` op de ochtend van de demo opnieuw, dan klopt "vandaag". Winkel 01 blijft vandaag leeg voor de live demo.
- Bijwerken na een `git pull`: dezelfde `installeren.sh` nog een keer draaien. Database, instellingen en certificaat blijven staan.
- `scp` heeft OpenSSH Server op hk-haccp01 nodig (vinkje bij de Ubuntu-installatie) en OpenSSH Client op hk-ca01. Ontbreekt die: `Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0`.

## Entra ID koppelen (zodra de tenant er is)

1. Ga in entra.microsoft.com naar App registrations → New registration.
   - Name: `HACCP Kernvers`
   - Supported account types: Accounts in this organizational directory only
   - Redirect URI: Web, `https://haccp.intern.kernvers.nl/auth/callback`
2. Authentication → Add URI: `https://haccp.intern.kernvers.nl/inloggen`.
3. Certificates & secrets → New client secret → 12 months. Zet de Value in Vaultwarden.
4. API permissions → Grant admin consent (Microsoft Graph `User.Read` staat er al).
5. App roles → Create app role, drie keer:

   | Display name | Allowed member types | Value |
   |---|---|---|
   | Filiaalmanager | Users/Groups | `HACCP.Filiaalmanager` |
   | Kwaliteit | Users/Groups | `HACCP.Kwaliteit` |
   | Beheerder | Users/Groups | `HACCP.Beheerder` |

6. Enterprise applications → HACCP Kernvers → Users and groups → Add user/group. Kies per persoon of groep de rol.
7. Vul bij elke gebruiker Office location in: `W01` t/m `W34` of `FAB`. Komt de gebruiker uit AD, vul dan in AD bij Eigenschappen → Algemeen het veld Kantoor in.
8. Op hk-haccp01:
   ```bash
   sudo nano /etc/haccp/haccp.env
   ```
   Vul `ENTRA_TENANT_ID` (Directory (tenant) ID), `ENTRA_CLIENT_ID` (Application (client) ID) en `ENTRA_CLIENT_SECRET` in. Zet `HACCP_TESTLOGIN=uit`.
   ```bash
   sudo systemctl restart haccp
   ```

**Let op:**
- Een groep aan een app-rol koppelen kan alleen met Entra ID P1 of P2. Zonder die licentie koppel je personen.
- MFA komt van Entra ID, niet van FortiToken. Net als bij Moodle. Dat moet nog in het PoC-document.
- hk-haccp01 moet `login.microsoftonline.com` en `graph.microsoft.com` kunnen bereiken (regel F32). De telefoons en pc's ook.

## Zabbix (hk-pim01)

1. Data collection → Hosts → hk-haccp01 → Items → Create item:
   - Name: `HACCP status`, Type: HTTP agent, Key: `haccp.status`
   - URL: `https://haccp.intern.kernvers.nl/status`
   - Type of information: Text, Update interval: `1m`
2. Discovery rules → Create discovery rule:
   - Name: `HACCP vestigingen`, Type: Dependent item, Key: `haccp.vestigingen`, Master item: `HACCP status`
   - Preprocessing: JSONPath `$.vestigingen`
   - LLD macros: `{#VESTIGING}` = `$.code`, `{#NAAM}` = `$.naam`
3. Item prototypes → Create item prototype:
   - Name: `Open afwijkingen {#NAAM}`, Type: Dependent item, Key: `haccp.open[{#VESTIGING}]`, Master item: `HACCP status`
   - Type of information: Numeric (unsigned)
   - Preprocessing: JSONPath `$.vestigingen[?(@.code=='{#VESTIGING}')].open.first()`
4. Trigger prototypes → Create trigger prototype:
   - Name: `HACCP-afwijking in {#NAAM}`, Severity: High
   - Expression: `last(/hk-haccp01/haccp.open[{#VESTIGING}])>0`

**Let op:** zet het rootcertificaat van Kernvers-CA op hk-pim01, anders weigert Zabbix de HTTPS-verbinding. De bestaande actie van Zabbix naar Zammad maakt het ticket.

## Op de telefoon zetten

Telefoons en tablets van de zaak (Intune):

1. Devices → Configuration → Create → iOS/iPadOS → Templates → Trusted certificate. Upload `kernvers-ca.cer`. Doe hetzelfde voor Android Enterprise.
2. Apps → All apps → Add → Web link. URL `https://haccp.intern.kernvers.nl`, naam `Kernvers HACCP`. Wijs toe aan de winkelmedewerkers.

Eigen iPhone:

1. Stuur `kernvers-ca.cer` naar de telefoon (mail of AirDrop) en open hem.
2. Instellingen → Profiel gedownload → Installeer.
3. Instellingen → Algemeen → Info → Certificaatvertrouwensinstellingen → zet Kernvers-CA aan.
4. Open https://haccp.intern.kernvers.nl in Safari → Deel → Zet op beginscherm.

Eigen Android-telefoon:

1. Zet `kernvers-ca.cer` op de telefoon.
2. Instellingen → Beveiliging → Versleuteling en inloggegevens → Certificaat installeren → CA-certificaat.
3. Open https://haccp.intern.kernvers.nl in Chrome → menu (⋮) → App installeren.

**Let op:**
- De telefoon moet op de wifi van Kernvers zitten of via de VPN verbonden zijn. De app staat niet open naar internet.
- De menunamen op Android verschillen per merk.

## Firewall

| Regel | Waarom |
|---|---|
| F26 | Kantoor en medewerkers-wifi naar de app (443) |
| F27 | Winkel (VLAN 220) naar de app (443) |
| F30 | Zabbix (hk-pim01) naar de app (10050 en 443) |
| F31 | Beheer (VLAN 30) naar de app (22 en 443) |
| F32 | App naar internet (80 en 443): updates en inloggen bij Microsoft |
| F33 (nieuw, nog uit) | hk-haccp01 naar hk-faz01 (10.1.30.20), UDP 514: logs naar de FortiAnalyzer |

## Logs

| Wat | Waar |
|---|---|
| Registraties, afwijkingen en correcties | In de database. Te zien in het beheerpanel en de export |
| Wie heeft wat gedaan | Beheer → Logboek |
| Fouten van de app | `sudo journalctl -u haccp` |
| Naar de FortiAnalyzer | `deploy/rsyslog-fortianalyzer.conf`. Nog uit: de FortiAnalyzer wacht op een licentie |

Er is geen aparte logserver nodig.

---
Laatst bijgewerkt: 14 december 2026
