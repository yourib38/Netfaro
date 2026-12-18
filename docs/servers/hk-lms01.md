# hk-lms01 – Moodle voor training

> **Geïnstalleerd** op 16 december 2026 met `installeren.sh` (commit 769d302). Moodle draait, de 4 trainingen staan erin en de eerste back-up is gelukt. DNS-records staan erin en het certificaat van Kernvers-CA is geplaatst (aanvraag 23, geldig tot 15 december 2028). Entra ID is gekoppeld (16 december 2026). Nog open: SMTP en SNMP (bij de vragen `later` gekozen). Het installatiescript staat in [configs/hk-lms01](../../configs/hk-lms01), het thema, de meldingen en de trainingen in [apps/moodle](../../apps/moodle).

Op deze VM draait Moodle. Medewerkers loggen in met hun Microsoft-account (Entra ID), zien welke training ze nog moeten doen en krijgen een melding bij een nieuwe training en een herinnering als ze hem nog niet af hebben. ICT ziet wie klaar is.

| Adres | Voor wie |
|---|---|
| https://training.intern.kernvers.nl | Medewerkers. Dit is het adres van Moodle |
| https://hk-lms01.intern.kernvers.nl | De server zelf (staat ook op het certificaat) |

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 126 / pve002 (in HA, regel `node2`) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 sockets × 2 cores / 4 GB / 100 GB op `ceph-vm` |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | aan |
| Seriële poort | Serial Port 0, voor de xterm.js-console (plakken met Ctrl+Shift+V). Toegevoegd, maar werkt pas na een herstart van de VM vanuit Proxmox. Tot dan: de noVNC-console |

### VM aanmaken in Proxmox

1. Log in op https://10.1.30.12:8006 met je `adm-`account.
2. **Create VM**.
3. General: Node `pve002`, VM ID `126`, Name `hk-lms01`, Add to HA aan.
4. OS: Storage `cephfs`, de Ubuntu Server 24.04-ISO (dezelfde als bij hk-haccp01). Type Linux.
5. System: Qemu Agent aan.
6. Disks: Storage `ceph-vm`, Disk size `50`, Discard aan.
7. CPU: Sockets `1`, Cores `2`.
8. Memory: `4096`.
9. Network: Bridge `vmbr0`, VLAN Tag `20`, Model `VirtIO (paravirtualized)`.
10. Confirm → Finish.
11. Hardware → Add → Serial Port → `0`.

### Ubuntu installeren

1. Taal en toetsenbord: hetzelfde als bij hk-haccp01.
2. Type: Ubuntu Server (niet minimized).
3. Netwerk `ens18` → Edit IPv4 → Manual: Subnet `10.1.20.0/24`, Address `10.1.20.60`, Gateway `10.1.20.1`, Name servers `10.1.20.10,10.1.20.12`, Search domains `intern.kernvers.nl`.
4. Storage: Use an entire disk, LVM aan.
5. Profile: Your name `netfaro`, Server name `hk-lms01`, Username `netfaro`, wachtwoord in Vaultwarden.
6. Ubuntu Pro: Skip. SSH: Install OpenSSH server aan. Featured snaps: niets.
7. Na de installatie: Hardware → CD/DVD Drive → Do not use any media, dan Reboot Now.
8. Log in en zet de seriële console aan, daarna Console → xterm.js:
   ```bash
   sudo systemctl enable --now serial-getty@ttyS0.service
   ```

**Let op:**
- Bij Gateway vul je `10.1.20.1` in, niet het subnetmasker (zie [problemen](../problemen-en-oplossingen.md)).
- Ping naar 10.1.20.1 geeft geen antwoord. Test met `ping 10.1.20.10` en `ping github.com`.
- Lukt Add to HA niet met je adm-account, dan doet iemand met `root` het (HA blijft bij root, zie [gebruikers](../proxmox/gebruikers.md)).

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.60/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| DNS-records | A `hk-lms01` → 10.1.20.60, CNAME `training` → `hk-lms01.intern.kernvers.nl` |
| Tijd | 10.1.20.10 (zet het script) |

## Software

| Wat | Versie of instelling |
|---|---|
| Moodle | 5.3 LTS (beveiligingsupdates tot oktober 2029), branch `MOODLE_503_STABLE` van GitHub, in `/var/www/moodle` |
| Onderdelen van derden | Via Composer (`composer install --no-dev`). Sinds Moodle 5.1 zitten ze niet meer in de code |
| PHP | 8.3 met php-fpm. `max_input_vars = 5000`, uploads tot 100 MB, OPcache aan |
| Database | PostgreSQL 17 uit de PGDG-repository. Moodle 5.3 wil 17 of nieuwer, en Ubuntu 24.04 heeft zelf 16. Database en gebruiker `moodle` |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA. HTTP gaat door naar HTTPS |
| Gegevensmap | `/var/moodledata`, buiten de webmap |
| Cron | elke minuut, als `www-data` (`/etc/cron.d/moodle`) |
| Talen | Nederlands (standaard), Duits en Engels. Medewerkers kiezen zelf rechtsboven |
| Logs | Via rsyslog ook naar de logserver hk-log01 |

Sinds Moodle 5.1 staan de webbestanden in de map `public` in de Moodle-map. nginx wijst naar die map.

## Wat Kernvers erbij heeft

| Onderdeel | Map op GitHub | Wat |
|---|---|---|
| Thema Kernvers | `apps/moodle/theme/kernvers` | Boost met het logo van Kernvers, de kleuren navy en oranje en het lettertype (Source Sans 3) van de HACCP-app. Ook het inlogscherm |
| Meldingen (`local_kernvers`) | `apps/moodle/local/kernvers` | Een melding bij een nieuwe training, en een herinnering voor een training die nog niet af is. Per mail en in Moodle (het belletje) |
| Trainingen | `apps/moodle/trainingen` | Vier trainingen met lessen en een toets. Het script maakt ze aan |

**Meldingen:**
- **Nieuwe training:** zodra iemand in een training komt (via de groep in Entra ID).
- **Herinnering:** wie een training 7 dagen na het inschrijven nog niet af heeft, krijgt elke werkdag om 08:30 een herinnering, en daarna elke 7 dagen opnieuw tot hij klaar is. Het aantal dagen pas je aan bij Site administration → Plugins → Local plugins → Kernvers. Het tijdstip bij Server → Tasks → Scheduled tasks.
- Medewerkers kunnen per soort melding zelf kiezen tussen mail en Moodle (Voorkeuren → Meldingen).
- Alleen cursussen in de categorie **Trainingen** tellen mee.

## Trainingen

| Training | Groep in Entra ID (= cohort in Moodle) | Voor wie | Lessen | Toets |
|---|---|---|---|---|
| Phishing en nepmail herkennen | `app-training-iedereen` | Iedereen | Wat is phishing, zo herken je een nepmail (met voorbeelden), wat doe je bij twijfel | 10 vragen, 8 goed |
| Veilig werken: USB-sticks en andere basisregels | `app-training-iedereen` | Iedereen | USB-sticks en andere apparaten, je werkplek en het gebouw | 8 vragen, 7 goed |
| Sterke wachtwoorden en inloggen met een tweede stap | `app-training-iedereen` | Iedereen | Wachtzinnen en de wachtwoordkluis, MFA | 8 vragen, 7 goed |
| Monteurs en leveranciers | `app-training-monteurs` | ICT, receptie, wie monteurs ontvangt | Wat er in maart gebeurde, de regels (toestemming, FortiPAM, laptop van Kernvers, geen USB-sticks) | 8 vragen, 7 goed |
| Iets vreemds gezien? Zo meld je het | `app-training-iedereen` | Iedereen | Wat "iets vreemds" is, melden in vijf stappen, wat je niet doet | 8 vragen, 7 goed |
| Bellers en bezoekers die niet zijn wie ze zeggen | `app-training-iedereen` | Iedereen | Social engineering aan de telefoon, meelopen, "monteurs" zonder afspraak | 8 vragen, 7 goed |
| Nepfacturen en CEO-fraude | `app-training-kantoor` | Kantoor | CEO-fraude, leveranciersfraude, de betaalregels van Kernvers | 8 vragen, 7 goed |
| Veilig werken aan de kassa | `app-training-winkels` | Winkels | Eigen inlog, geen apparaten aan kassa of pinautomaat, skimmers, internet weg | 8 vragen, 7 goed |
| De HACCP-app goed gebruiken | `app-training-winkels`, `app-training-fabriek` | Winkels en fabriek | Op tijd en eerlijk invullen, controlemeting en afwijking, noodlijst | 8 vragen, 7 goed |
| Privacy: klant- en personeelsgegevens | `app-training-kantoor`, `app-training-winkels` | Kantoor en winkels | Persoonsgegevens (ook taartbestellingen), BCC, vernietigingsbak, datalek binnen 72 uur | 8 vragen, 7 goed |
| Werken in de fabriek: machines en netwerk | `app-training-fabriek` | Fabriek | Waarom het OT-netwerk apart is, de regels op de vloer | 8 vragen, 7 goed |
| Waar sla je je bestanden op? | `app-training-kantoor` | Kantoor | Schijf S: en de mappen, delen, terugzetten uit de back-up | 6 vragen, 5 goed |
| AI-tools zoals ChatGPT | `app-training-iedereen` | Iedereen | Wat je intypt ben je kwijt, wat wel en niet mag, nagemaakte stemmen | 6 vragen, 5 goed |
| Je eerste dag: account en MFA | `app-training-nieuw` | Nieuwe medewerkers | Eerste keer inloggen, Microsoft Authenticator, waar je hulp vraagt | 6 vragen, 5 goed |

- Een training is klaar als de toets gehaald is. De toets mag zo vaak als nodig. Na het inleveren zie je per vraag wat goed was en waarom.
- Wie nog niet klaar is, zie je in de training bij Reports → Course completion.
- Een training kan bij meer groepen horen (`"groepen": [...]` in `training.json`). Zit iemand in twee van die groepen, dan krijgt hij één melding.
- Een training aanpassen: in Moodle zelf. Het script maakt een training alleen aan als hij er nog niet is (zelfde korte naam). Een nieuwe training: een map erbij in `apps/moodle/trainingen` met `training.json`, lessen (`.html`) en `toets.gift`, en het script opnieuw draaien.

## Inloggen met Entra ID

Besloten op 10 december 2026: Moodle logt in via Entra ID, niet via LDAPS. Dan is er geen serviceaccount `svc-moodle` nodig, en komt MFA van Entra ID.

| Wat | Instelling |
|---|---|
| Plugins | OpenID Connect (`auth_oidc`) en Microsoft 365 Integration (`local_o365`), versie 5.3.2, branch `MOODLE_503_STABLE`. Het script zet ze neer |
| App-registratie | `Moodle Kernvers`, single tenant, client-ID `0f6f4f9a-378c-4b6f-9a86-59ede0e29126`, tenant-ID `d3713f2a-105b-455d-9ca1-23f8834d5fc2`. Admin consent gegeven. Client secret `Moodle hk-lms01` gemaakt op 16 december 2026, geldig 24 maanden: staat alleen in Moodle (OpenID Connect → IdP en authenticatie) |
| Redirect URI | `https://training.intern.kernvers.nl/auth/oidc/` |
| Graph, delegated | `openid`, `profile`, `email`, `offline_access`, `User.Read` |
| Graph, application | `User.Read.All`, `Group.Read.All`, `Directory.Read.All`, met admin consent |
| Gebruikers | Elk uur (minuut 15) gesynchroniseerd uit Entra ID, alleen leden van `app-training-iedereen`. Elke keer volledig (optie `nodelta`): met een groepsfilter ziet de snelle delta-sync nieuwe groepsleden niet. Aanmaken, bijwerken, en opschorten als ze in Entra ID verwijderd of uitgeschakeld zijn. Velden: voornaam, achternaam, e-mail (= UPN, want de accounts hebben geen mailbox), afdeling, bedrijfsnaam |
| Groepen | `app-training-iedereen`, `-monteurs`, `-winkels`, `-kantoor`, `-fabriek` en `-nieuw` (zie Trainingen). In `local_o365` → Cohortsynchronisatie gekoppeld aan de cohorten met dezelfde naam |

**Gekoppeld op 16 december 2026:**

| Instelling | Waarde |
|---|---|
| OpenID Connect → IdP-type | Microsoft identity platform (v2.0), authenticatie met een geheim |
| Endpoints | `https://login.microsoftonline.com/d3713f2a-105b-455d-9ca1-23f8834d5fc2/oauth2/v2.0/authorize` en `.../token` (single tenant, dus niet `organizations`) |
| Scope | `openid profile email offline_access` |
| Authenticatie | OpenID Connect aangezet in Beheer authenticatie. Op de loginpagina staat de knop Microsoft |
| Microsoft 365 → Microsoft Entra-tenant | `kernvers.netfaro.nl` (OneDrive-URL leeg: geen OneDrive in Entra ID Free) |
| Getest | 17 december 2026: de 7 testmedewerkers staan in precies de trainingen van hun groepen (8 tot 10 per persoon, zie [entra-id](../entra-id.md#testmedewerkers-voor-moodle)) |

Na het opslaan van de instellingen kan `local_o365` een mislukte poging van eerder in de cache houden ("Microsoft 365 not configured" in de sync). Dan helpt het om een nieuw token af te dwingen, of even te wachten tot het oude verloopt.

**Trainingen klaarzetten:** het script maakt per groep een cohort met de naam van de groep, en schrijft dat cohort in bij de trainingen van die groep. `koppel_groepen.php` koppelt daarna elk cohort `app-training-...` aan de groep in Entra ID met dezelfde naam (`local_o365` → Cohortsynchronisatie) (cohort sync elke 5 minuten, geneste groepen tellen mee). Wie uit de groep gaat, wordt uitgeschakeld in de training (*Disable course enrolment*): zijn voortgang blijft bewaard.

**Beheerders in Moodle** (Youri, 16 december 2026):

| Account | Wat |
|---|---|
| AdminKernvers, `AdminBrood@kernvers.netfaro.nl` | Beheerder, logt in met Microsoft |
| Netfaro IT, `info_netfaro.nl#EXT#@infonetfaro.onmicrosoft.com` | Beheerder, logt in met Microsoft (gastaccount in de tenant) |
| `adm-youri` | Nood-account met een eigen wachtwoord (Vaultwarden), voor als inloggen met Microsoft niet werkt |

De twee Microsoft-accounts bestaan in Moodle pas na de eerste keer inloggen of na de gebruikerssync. `inrichten.php` maakt ze dan beheerder: draai `installeren.sh` daarna nog een keer. Een gastaccount heeft een `#` in de naam, en dat staat Moodle standaard niet toe als gebruikersnaam. Daarom kijkt het script ook naar het mailadres (`info@netfaro.nl`).

**Let op:** MFA voor Moodle komt van Entra ID, niet van FortiToken. Dat wijkt af van het PoC-document.

## Mail

Moodle stuurt mail via een SMTP-server. Er is in de PoC geen eigen mailserver, en er komt er ook geen bij.

**Gekozen (Youri, 16 december 2026):** een mailbox bij de hosting van netfaro.nl (DirectAdmin), zoals `training@netfaro.nl`. Moodle verstuurt via de mailserver van die hosting (SMTP, poort 587 met STARTTLS). De mail komt alleen aan als de gebruikers in Entra ID een echt mailadres hebben (veld Email).

- Het script vraagt de SMTP-server, gebruikersnaam, wachtwoord en afzender. Het wachtwoord gaat via stdin naar Moodle en komt niet op GitHub.
- Zonder SMTP-server staat mail in Moodle uit. Anders geeft Moodle een foutmelding, bijvoorbeeld na het inleveren van een toets. De meldingen in Moodle zelf werken wel.
- Testen: Site administration → Server → Email → Test outgoing mail configuration.
- Mail naar buiten heeft een firewallregel nodig van hk-lms01 naar de SMTP-server (zie Firewall).

## Back-up

| Wat | Waar | Wanneer | Bewaren |
|---|---|---|---|
| Database (`pg_dump`) en gegevensmap (`tar`), met hersteltest | `/var/backups/moodle` | Elke nacht 01:30 (`moodle-backup.timer`). Stond de server uit, dan na het opstarten | 35 dagen |
| Elke cursus apart (`.mbz`), door Moodle zelf | `/var/backups/moodle/cursussen` | Elke nacht 02:00 | 10 per cursus |
| De hele VM | Veeam | Ma t/m vr 10:30 | Zie [Veeam](../veeam/README.md) |

- **Hersteltest:** na elke back-up zet het script de database terug in een aparte testdatabase en vergelijkt het aantal cursussen. Het pakket van de gegevensmap wordt ook gecontroleerd. Lukt dat niet, dan geldt de back-up als mislukt.
- Zien of het gelukt is: `moodle-backup-status`. Met de hand een back-up: `sudo moodle-backup`.
- Logs: `sudo journalctl -u moodle-backup`, en een regel op hk-log01.
- Een cursus terugzetten: Site administration → Courses → Restore course, kies het `.mbz`-bestand.

## Monitoring met PIM+ (hk-pim01)

`snmpd` draait op hk-lms01. Alleen hk-pim01 (10.1.30.30) en de server zelf mogen lezen. De standaard community `public` is uit.

| Wat | OID | Melding als |
|---|---|---|
| Back-up van Moodle (1 = goed) | `.1.3.6.1.4.1.8072.1.3.2.3.1.1.13.109.111.111.100.108.101.45.98.97.99.107.117.112` (`nsExtendOutput1Line."moodle-backup"`) | 0: mislukt of ouder dan 26 uur |
| Schijf vol (%) | `.1.3.6.1.4.1.2021.9.1.9.1` (`dskPercent`) | Boven 90% |
| Systeem, geheugen, CPU, netwerk | De standaard-MIB's (HOST-RESOURCES, IF-MIB, UCD) | Zoals bij de andere servers |

De SNMP-versie (2c of 3) en de community of het SNMPv3-account vraagt het script. Ze staan in `/etc/snmp/snmpd.conf.d/toegang.conf` en `/var/lib/snmp/snmpd.conf`, nooit op GitHub.

## Installeren

1. Maak de VM aan en installeer Ubuntu (zie hierboven).
2. Maak op hk-dc01 in PowerShell de DNS-records:
   ```powershell
   Add-DnsServerResourceRecordA -ZoneName intern.kernvers.nl -Name hk-lms01 -IPv4Address 10.1.20.60
   Add-DnsServerResourceRecordCName -ZoneName intern.kernvers.nl -Name training -HostNameAlias hk-lms01.intern.kernvers.nl
   ```
3. Op hk-lms01, in de xterm.js-console:
   ```bash
   git clone https://github.com/yourib38/Netfaro
   cd Netfaro/configs/hk-lms01
   sudo bash installeren.sh
   ```
   Het script stelt eerst al zijn vragen (zie hieronder), daarna loopt het zonder vragen door.
4. Op hk-ca01 in PowerShell:
   ```powershell
   cd C:\certs
   scp netfaro@10.1.20.60:/tmp/hk-lms01.csr .
   certreq -submit -attrib "CertificateTemplate:WebServer" hk-lms01.csr hk-lms01.cer
   certutil "-ca.cert" kernvers-ca.cer
   scp hk-lms01.cer kernvers-ca.cer netfaro@10.1.20.60:/tmp/
   ```
   Kies bij `certreq` de CA Kernvers-CA.
5. Op hk-lms01:
   ```bash
   sudo bash certificaat.sh
   ```
6. Koppel Entra ID: app-registratie, groepen en de instellingen van de plugins (hierboven).
7. Zet VM 126 in HA (regel `node2`) en in de Veeam-job. Voeg hk-lms01 toe in PIM+ (SNMP).

**Wat het script vraagt:**

| Vraag | Waarom |
|---|---|
| Wachtwoord van `adm-youri` (twee keer) | Minimaal 8 tekens met hoofdletter, kleine letter, cijfer en leesteken. Zet het in Vaultwarden |
| SNMP-versie, en de community of het SNMPv3-account | Voor PIM+. `later` kan ook |
| SMTP-server, beveiliging, gebruikersnaam, wachtwoord en afzender | Voor de mail. Enter = later |

Het adres, de naam van de site (Kernvers Training / Training), de beheerder (`adm-youri`, mailadres `youri.bochoven@infonetfaro.onmicrosoft.com`) en de taal (Nederlands) staan bovenin `installeren.sh`.

**Let op:**
- Ubuntu gebruikt bij het installeren maar een deel van de schijf. Het script vergroot dat zelf.
- `installeren.sh` mag je opnieuw draaien. Database, `config.php`, gegevens, certificaat en wat al is ingesteld blijven staan. Vragen over SNMP en mail komen alleen als die nog niet zijn ingesteld.
- Het wachtwoord van de database staat alleen in `/var/www/moodle/config.php` (root en www-data).
- Staat `kernvers-ca.cer` al in `C:\certs`, dan kun je de regel met `certutil` overslaan.
- `certificaat.sh` laat Moodle zichzelf controleren. Moodle vraagt daarvoor zijn eigen adres op. Zonder de DNS-records (stap 2) zie je `Could not resolve host`.

## Bijwerken

Een nieuwe versie van het thema, de meldingen, de trainingen of de plugins van Microsoft:

```bash
cd ~/Netfaro && git pull
cd configs/hk-lms01 && sudo bash installeren.sh
```

Alleen het thema (sneller, en ook te typen in de noVNC-console, die geen Shift doorgeeft):

```bash
wget -q raw.githubusercontent.com/yourib38/netfaro/main/configs/hk-lms01/thema-bijwerken.sh
sudo bash thema-bijwerken.sh
```

Moodle zelf bijwerken (de weekelijkse versie van 5.3):

```bash
cd /var/www/moodle
sudo -u www-data php admin/cli/maintenance.php --enable
sudo git pull
sudo COMPOSER_ALLOW_SUPERUSER=1 composer install --no-dev --classmap-authoritative
sudo systemctl restart php8.3-fpm
sudo -u www-data php admin/cli/upgrade.php --non-interactive
sudo -u www-data php admin/cli/maintenance.php --disable
```

Maak eerst een back-up: `sudo moodle-backup`.

## Bestanden

| Bestand in `configs/hk-lms01` | Komt op hk-lms01 in |
|---|---|
| `installeren.sh` | Installeert of werkt bij (15 stappen) |
| `certificaat.sh` | Zet het certificaat van Kernvers-CA neer en vertrouwt Kernvers-CA |
| `nginx-moodle.conf` | `/etc/nginx/sites-available/moodle` |
| `php-moodle.ini` | `/etc/php/8.3/fpm/conf.d/90-moodle.ini` |
| `moodle-cron` | `/etc/cron.d/moodle` |
| `moodle-backup`, `moodle-backup-status` | `/usr/local/sbin/` |
| `moodle-backup.service`, `moodle-backup.timer` | `/etc/systemd/system/` |
| `snmpd.conf` | `/etc/snmp/snmpd.conf` |
| `../hk-log01/doorsturen.conf` | `/etc/rsyslog.d/60-logserver.conf` |

| Map op de VM | Wat |
|---|---|
| `/var/www/moodle` | Moodle (van root, www-data mag alleen lezen) |
| `/var/www/moodle/config.php` | Instellingen en het wachtwoord van de database (root:www-data, 640) |
| `/var/moodledata` | Geüploade bestanden, cache en taalpakketten |
| `/var/backups/moodle` | Back-ups (alleen root) en de map `cursussen` (www-data) |
| `/etc/moodle/tls` | Sleutel en certificaat |
| `/opt/o365-moodle` | De plugins van Microsoft, waaruit het script kopieert |
| `/opt/kernvers/trainingen` | De trainingen, waaruit het script ze aanmaakt |

## Firewall

| Regel op FGT-HQ-01 | Waarom | Staat er al? |
|---|---|---|
| 55 `F26-IT-Apps` | Kantoor en medewerkers-wifi naar Moodle (HTTPS). `hk-lms01` zit in de groep `apps` | Ja |
| 46 `F09-Winkel-HTTPS` | Winkelmedewerkers (VLAN 220) naar de servers (HTTPS) | Ja |
| 6 `Servers-naar-Internet` | Installeren en updates (GitHub, PGDG, Packagist, moodle.org) en inloggen bij Microsoft | Ja |
| 20 `F05-Beheer-Servers` | Beheer en PIM+ (SNMP, UDP 161) | Ja, controleren of SNMP erin zit |
| 67 `F33-Servers-Syslog` | Logs naar hk-log01 | Ja |
| Nieuw | hk-lms01 naar de mailserver van de hosting van netfaro.nl (TCP 587) | Nee |

## Wie doet wat

| Wie | Wat |
|---|---|
| Youri | VM, Ubuntu, `installeren.sh`, certificaat, Entra ID |
| Een domeinbeheerder | De DNS-records op hk-dc01 |
| Abdul (firewall) | Regel van hk-lms01 naar de mailserver van netfaro.nl, TCP 587. Controleren dat regel 20 SNMP toelaat van hk-pim01 naar hk-lms01 |
| Jesse (PIM+) | hk-lms01 toevoegen in PIM+, met de OID's hierboven. De SNMP-instellingen doorgeven aan Youri |
| Iemand met `root` op Proxmox | VM 126 in HA en in de regel `node2` |
| Wie Veeam beheert | Controleren dat VM 126 in de job van het IT-cluster staat |

---
Laatst bijgewerkt: 16 december 2026
