# hk-lms01 – Moodle voor training

> **Wordt gebouwd** (16 december 2026). Het installatiescript staat in [configs/hk-lms01](../../configs/hk-lms01). Pas de waarden aan als het anders wordt gebouwd.

Op deze VM draait Moodle. Medewerkers loggen in met hun Microsoft-account (Entra ID) en zien welke training ze nog moeten doen. ICT ziet wie klaar is.

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 126 / pve002 (in HA, regel `node2`) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 cores / 4 GB / 50 GB op `ceph-vm` (voorstel) |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | aan |
| Seriële poort | Serial Port 0, voor de xterm.js-console |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.60/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| FQDN | hk-lms01.intern.kernvers.nl |
| Tijd | 10.1.20.10 |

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
| Logs | Via rsyslog ook naar de logserver hk-log01 |

Let op: sinds Moodle 5.1 staan de webbestanden in de map `public` in de Moodle-map. nginx moet naar die map wijzen, anders krijg je een lege pagina of een lijst met bestanden.

## Inloggen met Entra ID

Besloten op 10 december 2026: Moodle logt in via Entra ID, niet via LDAPS. Dan is er geen serviceaccount `svc-moodle` nodig, en komt MFA van Entra ID.

| Wat | Instelling |
|---|---|
| Plugins | OpenID Connect (`auth_oidc`) en Microsoft 365 Integration (`local_o365`), versie 5.3.2, branch `MOODLE_503_STABLE`. Het script zet ze neer |
| App-registratie | `Moodle Kernvers`, single tenant (nog aanmaken in de tenant Kernvers) |
| Redirect URI | `https://hk-lms01.intern.kernvers.nl/auth/oidc/` |
| Graph, delegated | `openid`, `profile`, `email`, `offline_access`, `User.Read` |
| Graph, application | `User.Read.All`, `Group.Read.All`, `Directory.Read.All`, met admin consent |
| Gebruikers | Elk uur gesynchroniseerd uit Entra ID |

**Trainingen klaarzetten:** Entra-groep `app-training-...` → cohort in Moodle (cohort sync elke 5 minuten, geneste groepen tellen mee) → in de training de inschrijfmethode **Cohort sync**. External unenrol action: *Disable course enrolment*.

**Let op:** MFA voor Moodle komt van Entra ID, niet van FortiToken. Dat wijkt af van het PoC-document.

## Trainingen in de PoC

| Training | Groep in Entra ID | Voor wie | Inhoud |
|---|---|---|---|
| Phishing herkennen | `app-training-phishing` | Iedereen | Nepmail herkennen en melden |
| Monteurs en leveranciers | `app-training-monteurs` | ICT, receptie, leveranciers | Toestemming via FortiPAM, alleen een laptop van Kernvers, geen USB-sticks in de fabriek |
| Wachtwoorden | `app-training-wachtwoorden` | Iedereen | Wachtzinnen, Vaultwarden, FortiToken |

- Elke training eindigt met een quiz.
- Voltooiing staat aan. De training is klaar als de quiz gehaald is.
- Wie nog niet klaar is, zie je in het rapport Course completion.

## Installeren

1. Maak de VM aan met de waarden hierboven en installeer Ubuntu, met het vaste IP en OpenSSH Server. Zet daarna de seriële console aan:
   ```bash
   sudo systemctl enable --now serial-getty@ttyS0.service
   ```
2. Maak op hk-dc01 in PowerShell het DNS-record:
   ```powershell
   Add-DnsServerResourceRecordA -ZoneName intern.kernvers.nl -Name hk-lms01 -IPv4Address 10.1.20.60
   ```
3. Op hk-lms01, in de xterm.js-console:
   ```bash
   git clone https://github.com/yourib38/Netfaro
   cd Netfaro/configs/hk-lms01
   sudo bash installeren.sh
   ```
   Het script vraagt het adres, de naam van de site, de beheerder, de taal en het wachtwoord van de beheerder.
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
6. Koppel Entra ID (hierboven) en maak de drie trainingen.
7. Zet VM 126 in HA (regel `node2`) en in de Veeam-job. Laat PIM+ hem bewaken (SNMP).

**Let op:**
- Ubuntu gebruikt bij het installeren maar een deel van de schijf. Het script vergroot dat zelf.
- `installeren.sh` mag je opnieuw draaien. Database, `config.php`, gegevens en certificaat blijven staan. Het werkt Moodle niet bij.
- Het wachtwoord van de beheerder komt niet op GitHub en niet in een bestand. Zet het in Vaultwarden. Het wachtwoord van de database staat alleen in `/var/www/moodle/config.php` (root en www-data).
- Staat `kernvers-ca.cer` al in `C:\certs`, dan kun je de regel met `certutil` overslaan.
- `certificaat.sh` laat Moodle zichzelf controleren. Moodle vraagt daarvoor zijn eigen adres op. Zonder DNS-record (stap 2) zie je `Could not resolve host`.

## Bestanden

| Bestand in `configs/hk-lms01` | Komt op hk-lms01 in |
|---|---|
| `installeren.sh` | Installeert alles (12 stappen) |
| `certificaat.sh` | Zet het certificaat van Kernvers-CA neer en vertrouwt Kernvers-CA |
| `nginx-moodle.conf` | `/etc/nginx/sites-available/moodle` |
| `php-moodle.ini` | `/etc/php/8.3/fpm/conf.d/90-moodle.ini` |
| `moodle-cron` | `/etc/cron.d/moodle` |
| `../hk-log01/doorsturen.conf` | `/etc/rsyslog.d/60-logserver.conf` |

| Map op de VM | Wat |
|---|---|
| `/var/www/moodle` | Moodle (van root, www-data mag alleen lezen) |
| `/var/www/moodle/config.php` | Instellingen en het wachtwoord van de database (root:www-data, 640) |
| `/var/moodledata` | Geüploade bestanden, cache en taalpakketten |
| `/etc/moodle/tls` | Sleutel en certificaat |
| `/opt/o365-moodle` | De plugins van Microsoft, waaruit het script kopieert |

## Firewall

Het adresobject `hk-lms01` (10.1.20.60) staat al op FGT-HQ-01, in de groep `apps`. Regel 55 `F26-IT-Apps` laat kantoor en medewerkers-wifi er al bij. Zie ook [netwerk](../netwerk.md#firewallregels).

---
Laatst bijgewerkt: 16 december 2026
