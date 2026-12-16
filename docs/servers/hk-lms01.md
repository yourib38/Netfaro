# hk-lms01 – Moodle voor training

> **Nog niet gebouwd** (16 december 2026). Hieronder staat het plan. Pas de waarden aan als het anders wordt gebouwd.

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
| Moodle | 5.3 LTS (beveiligingsupdates tot oktober 2029) |
| PHP | 8.3 met php-fpm. `max_input_vars = 5000`, extensie `sodium` aan |
| Database | PostgreSQL 17 uit de PGDG-repository. Moodle 5.3 wil 17 of nieuwer, en Ubuntu 24.04 heeft zelf 16 |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Gegevensmap | `/var/moodledata`, buiten de webmap |
| Cron | elke minuut, als `www-data` |

Let op: sinds Moodle 5.1 staan de webbestanden in de map `public` in de Moodle-map. nginx moet naar die map wijzen, anders krijg je een lege pagina of een lijst met bestanden.

## Inloggen met Entra ID

Besloten op 10 december 2026: Moodle logt in via Entra ID, niet via LDAPS. Dan is er geen serviceaccount `svc-moodle` nodig, en komt MFA van Entra ID.

| Wat | Instelling |
|---|---|
| Plugins | OpenID Connect (`auth_oidc`) en Microsoft 365 Integration (`local_o365`), branch `MOODLE_503_STABLE` |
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

## Bouwen in het kort

1. VM aanmaken met de waarden hierboven en Ubuntu installeren.
2. Vast IP, DNS en tijd instellen.
3. Het rootcertificaat van Kernvers-CA in `/usr/local/share/ca-certificates/` zetten en `sudo update-ca-certificates` draaien.
4. nginx, PHP 8.3 (php-fpm) en PostgreSQL 17 (PGDG) installeren.
5. Moodle 5.3 installeren, met `/var/moodledata` als gegevensmap.
6. De cron instellen.
7. De app-registratie in Entra ID maken, de twee plugins installeren en instellen (zie hierboven), daarna de drie trainingen maken.
8. De VM in HA zetten (regel `node2`), toevoegen aan de Veeam-job en laten bewaken door PIM+ (SNMP).

## Firewall

Het adresobject `hk-lms01` (10.1.20.60) staat al op FGT-HQ-01, in de groep `apps`. Regel 55 `F26-IT-Apps` laat kantoor en medewerkers-wifi er al bij. Zie ook [netwerk](../netwerk.md#firewallregels).

---
Laatst bijgewerkt: 16 december 2026
