# hk-haccp01 – HACCP-app (eigen app)

> **Draait** op VM 127 (pve003). Inloggen met Entra ID werkt sinds 15 december 2026. Versie 1.2.0.
> Handleidingen: [voor de winkel](../handleidingen/haccp-medewerker.md) en [voor beheer](../handleidingen/haccp-beheerder.md).

Medewerkers in de winkels en de fabriek vullen hierin temperaturen, schoonmaak, ontvangst van goederen en kerntemperaturen in (FR07). Het beheerpanel laat per vestiging zien wat er is ingevuld. De app werkt in de browser en is als app op een telefoon te zetten (PWA), ook op een iPhone. Zonder verbinding kun je verder invullen: de app verstuurt het later.

## Wat de app doet

| Scherm | Wat |
|---|---|
| Vandaag | Wat er voor de opening of sluiting nog moet, hoe laat het klaar moet zijn, en wat er al is ingevuld |
| Temperaturen | Koelingen, vriezers en vitrines. Twee keer per dag: opening en sluiting |
| Schoonmaak | Taken van de opening of sluiting afvinken |
| Ontvangst goederen | Bij elke levering: temperatuur, verpakking en houdbaarheidsdatum |
| Kerntemperatuur | Bij bereiden, opwarmen en warmhouden |
| Beheerpanel | Per vestiging: opening en sluiting klaar of te laat, afwijkingen, alles van een dag |
| Afwijkingen | Open afwijkingen afhandelen |
| Wijzigingslog | Wie welke meting heeft gecorrigeerd, van wat naar wat en waarom |
| Papieren lijst | Lege noodlijst afdrukken, en een ingevulde lijst later invoeren |
| Export NVWA | Alle registraties van een periode, als lijst om af te drukken of als bestand voor Excel |
| Meetpunten en taken, Grenzen | Meetpunten, schoonmaaktaken en grenzen instellen. "Overnemen in alle winkels" zet ze in één keer in 34 winkels |
| Bewaren en back-up | Bewaartermijn, en of de back-up van vannacht gelukt is |
| Logboek | Wie heeft wanneer ingelogd, ingevuld of iets veranderd |

## Rollen

| Rol | Voor wie | Mag | Hoe krijg je de rol |
|---|---|---|---|
| Medewerker | Iedereen in een winkel of de fabriek | Invullen voor de eigen vestiging | Iedereen die kan inloggen en een vestiging heeft |
| Filiaalmanager | Leidinggevende van een winkel | + beheerpanel, afwijkingen, correcties, papieren lijst en export van de eigen vestiging | App-rol `HACCP.Filiaalmanager` |
| Kwaliteit | Afdeling kwaliteit en voedselveiligheid van Kernvers | Alle vestigingen zien, meetpunten, taken en grenzen instellen, export, bewaren en back-up zien | App-rol `HACCP.Kwaliteit` |
| Beheerder | ICT | Alles, ook vestigingen, de bewaartermijn en het logboek | App-rol `HACCP.Beheerder` |

De vestiging komt uit het veld **Office location** (Kantoor) van het account: `W01` t/m `W34` of `FAB`. Kwaliteit en Beheerder kunnen ook voor een andere vestiging invullen. Hoe je iemand aan een winkel koppelt, staat in de [handleiding voor beheer](../handleidingen/haccp-beheerder.md#een-gebruiker-toevoegen-en-aan-een-winkel-koppelen).

## Als een temperatuur buiten de grens valt

1. De app vraagt om één controlemeting. Koeling, vriezer en vitrine na 30 minuten, kern en ontvangst meteen.
2. Is de controlemeting goed, dan is het klaar.
3. Is de controlemeting ook fout, dan moet de medewerker een maatregel invullen. Het wordt een afwijking: rood in het beheerpanel en een ticket in Zammad via Zabbix.
4. Wordt de controlemeting na 60 minuten nog niet gedaan, dan wordt het ook een afwijking.
5. Een filiaalmanager of Kwaliteit handelt de afwijking af in het beheerpanel. Dan verdwijnt hij uit Zabbix.

Verpakking of houdbaarheidsdatum niet in orde bij ontvangst is meteen een afwijking.

## Eisen van Kernvers (PO, 15 december 2026)

| Eis | Zo doet de app het |
|---|---|
| Bewaartermijn 7 à 8 jaar | Alles blijft 8 jaar staan (instelbaar, nooit minder dan 7). De database weigert eerder wijzigen of verwijderen, ook buiten de app om. Eens per maand ruimt de server op wat ouder is (`haccp-opruimen.timer`). |
| Back-up | Elke nacht om 01:30 een kopie in `/var/backups/haccp`, meteen gecontroleerd door hem uit te pakken (hersteltest). 35 dagen op de server, daarna Veeam, ook buiten het pand. Zabbix ziet het als de back-up mislukt. |
| Wijzigingslog: wie heeft een meting aangepast | Een meting wordt nooit overschreven. Een correctie komt ernaast, met naam, tijd, oude en nieuwe waarde en reden. Beheer → Wijzigingslog, ook als Excel-bestand. Elke correctie staat ook in het logboek (met een keten van vingerafdrukken) en op de logserver [hk-log01](hk-log01.md). |
| Papieren terugval weer in de app | De filiaalmanager drukt vooraf noodlijsten af (Beheer → Papieren lijst). Werkt de app niet, dan vult de winkel het papier in. Binnen een werkdag voert de filiaalmanager de lijst in, met de tijden van het papier. Die regels krijgen het label "papier", de naam van wie het invulde en wie het invoerde. Afwijkingen van het papier komen gewoon bij Afwijkingen. |

## Techniek

| Wat | Keuze |
|---|---|
| Taal | Python 3.12 met Flask. Namen in de code in het Nederlands |
| App-server | gunicorn, service `haccp`, luistert alleen op 127.0.0.1:8000 |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Inloggen | Microsoft Entra ID (MSAL, app-registratie "HACCP Kernvers"), MFA van Entra ID |
| Database | SQLite in `/var/lib/haccp/haccp.db`, met triggers die wijzigen en verwijderen tegenhouden |
| Back-up | `haccp-backup.timer` (01:30), daarna Veeam |
| Logs | journald, en via rsyslog naar de logserver hk-log01 |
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
| `/var/backups/haccp` | Back-ups van de database (35 dagen) |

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

## Bijwerken naar een nieuwe versie

Op hk-haccp01:

```bash
cd ~/Netfaro
git pull
sudo sed -i 's/^HACCP_TESTLOGIN=.*/HACCP_TESTLOGIN=uit/' /etc/haccp/haccp.env
sudo bash apps/haccp/deploy/installeren.sh
sudo haccp-beheer controleren
systemctl list-timers 'haccp-*'
```

**Let op:**
- `installeren.sh` stopt de app een paar seconden en werkt de database bij. Database, instellingen en certificaat blijven staan. Telefoons bewaren wat ze in die seconden invullen.
- Bij versie 1.2 komen er twee timers bij: `haccp-backup` en `haccp-opruimen`. Bij de eerste keer maakt het script meteen een back-up.
- De `sed`-regel haalt de testaccounts van het inlogscherm. Is Entra ID nog niet ingesteld, dan kan niemand meer inloggen.
- Laad de app daarna op de telefoon één keer opnieuw, of sluit hem en open hem weer. Dan haalt hij het nieuwe uiterlijk op.

## Installeren (nieuwe server)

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
6. Koppel Entra ID (hieronder).
7. Zet de demodata erin (34 winkels en de fabriek, 14 dagen terug):
   ```bash
   sudo haccp-beheer demo-data --dagen 14
   ```
8. Zet VM 127 in HA (regel `node3`) en in de Veeam-job. Installeer de Zabbix-agent.
9. Stuur de logs naar de logserver, zie [hk-log01](hk-log01.md#installeren).

**Let op:**
- `kernvers-ca.cer` heb je nodig voor de telefoons. Bewaar hem in de teammap.
- Draai `demo-data` op de ochtend van de demo opnieuw, dan klopt "vandaag". Winkel 01 blijft vandaag leeg voor de live demo. Echte registraties blijven staan.
- `scp` heeft OpenSSH Server op hk-haccp01 nodig (vinkje bij de Ubuntu-installatie) en OpenSSH Client op hk-ca01. Ontbreekt die: `Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0`.

## Entra ID

Ingericht op 14 december 2026 in de tenant van het team (Entra ID Free):

| Wat | Instelling |
|---|---|
| App-registratie | `HACCP Kernvers`, single tenant |
| Redirect URI's (Web) | `/auth/callback` en `/inloggen` op `haccp.intern.kernvers.nl` en `hk-haccp01.intern.kernvers.nl` |
| API permissions | Microsoft Graph `User.Read`, admin consent gegeven |
| App-rollen | `HACCP.Filiaalmanager`, `HACCP.Kwaliteit`, `HACCP.Beheerder` |
| Testgebruikers | test.winkel (W01), test.filiaal (W01), test.kwaliteit (FAB), youri.bochoven (Beheerder) |
| Op de server | `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID` en `ENTRA_CLIENT_SECRET` in `/etc/haccp/haccp.env` |

Het secret vervangen (verlopen, of iemand anders heeft het gezien):

1. Entra ID → App registrations → HACCP Kernvers → **Certificates & secrets** → **New client secret**, 12 months. Kopieer de **Value** naar Vaultwarden.
2. Op hk-haccp01:
   ```bash
   sudo nano /etc/haccp/haccp.env
   ```
3. Zet de Value achter `ENTRA_CLIENT_SECRET=`. Opslaan: Ctrl+X, Y, Enter.
4. Start de app opnieuw en verwijder daarna in Entra ID het oude secret:
   ```bash
   sudo systemctl restart haccp
   ```

**Let op:**
- Een groep aan een app-rol koppelen kan alleen met Entra ID P1 of P2. Met Free koppel je personen.
- MFA komt van Entra ID, niet van FortiToken. Net als bij Moodle.
- hk-haccp01 moet `login.microsoftonline.com` en `graph.microsoft.com` kunnen bereiken (regel F32). De telefoons en pc's ook.
- Maak geen screenshot van `haccp.env` of van het secret.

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
5. Items → Create item:
   - Name: `HACCP back-up gelukt`, Type: Dependent item, Key: `haccp.backup`, Master item: `HACCP status`
   - Type of information: Numeric (unsigned), Preprocessing: JSONPath `$.backup.ok`
6. Triggers → Create trigger:
   - Name: `HACCP-back-up mislukt of ouder dan een dag`, Severity: High
   - Expression: `last(/hk-haccp01/haccp.backup)=0`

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
| F33 | Servers (VLAN 20) naar de logserver hk-log01 (10.1.30.41), TCP 514 |

## Logs

| Wat | Waar |
|---|---|
| Registraties, afwijkingen en correcties | In de database. Te zien in het beheerpanel, het wijzigingslog en de export |
| Wie heeft wat gedaan | Beheer → Logboek |
| Fouten van de app | `sudo journalctl -u haccp` |
| Back-up en opruimen | `sudo journalctl -u haccp-backup` en `-u haccp-opruimen` |
| Kopie buiten deze server | Logserver [hk-log01](hk-log01.md), via `deploy/rsyslog-logserver.conf` |

---
Laatst bijgewerkt: 15 december 2026
