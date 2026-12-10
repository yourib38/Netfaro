# hk-lms01 – Moodle voor training

> **Nog niet gebouwd.** Hieronder staat het plan. Pas de waarden aan als het anders wordt gebouwd.

Op deze VM draait Moodle. Medewerkers loggen in met hun AD-account en zien welke training ze nog moeten doen. ICT ziet wie klaar is.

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
| Database | PostgreSQL 16 |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Gegevensmap | `/var/moodledata`, buiten de webmap |
| Cron | elke minuut, als `www-data` |

Let op: sinds Moodle 5.1 staan de webbestanden in de map `public` in de Moodle-map. nginx moet naar die map wijzen, anders krijg je een lege pagina of een lijst met bestanden.

## Koppeling met AD

**Inloggen:** Site administration → Plugins → Authentication → LDAP server.

| Instelling | Waarde |
|---|---|
| Host URL | `ldaps://hk-dc01.intern.kernvers.nl;ldaps://hk-dc02.intern.kernvers.nl` |
| Version | 3 |
| User type | MS ActiveDirectory |
| Contexts | `OU=Gebruikers,OU=Kernvers,DC=intern,DC=kernvers,DC=nl` |
| Search subcontexts | Yes |
| Distinguished name | `svc-moodle` (wachtwoord in Vaultwarden) |
| User attribute | `sAMAccountName` |

**Trainingen klaarzetten:** Site administration → Plugins → Enrolments → LDAP enrolments.

| Instelling | Waarde |
|---|---|
| Role mapping, Student: context | `OU=Toepassingen,OU=Groepen,OU=Kernvers,DC=intern,DC=kernvers,DC=nl` |
| Role mapping, Student: member attribute | `member` |
| Member attribute uses dn | Yes |
| Object class | `group` |
| Course ID number | `cn` |
| Nested groups | Yes, met Member of attribute `memberOf`. De trainingsgroepen bevatten `afd-`groepen, geen losse gebruikers |

Elke training krijgt als Course ID number de naam van zijn AD-groep. Moodle zet de leden van die groep dan zelf in de training.

## Trainingen in de PoC

| Training | Course ID number | Voor wie | Inhoud |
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
4. nginx, PHP 8.3 (php-fpm) en PostgreSQL 16 installeren.
5. Moodle 5.3 installeren, met `/var/moodledata` als gegevensmap.
6. De cron instellen.
7. LDAP-inloggen en LDAP-inschrijven instellen (zie hierboven), daarna de drie trainingen maken.
8. Zabbix-agent installeren, de VM in HA zetten (regel `node2`) en toevoegen aan de Veeam-job.

## Firewall

Zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#firewall): F26, F27, F30, F31 en F32.

---
Laatst bijgewerkt: 10 december 2026
