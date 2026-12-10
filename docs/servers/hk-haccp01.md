# hk-haccp01 – HACCP-app (eigen app)

> **Nog niet gebouwd.** Hieronder staat het plan. Pas de waarden aan als het anders wordt gebouwd.

Dit is de app die Netfaro IT zelf bouwt (FR07). Medewerkers in de winkels en Kwaliteit in de fabriek vullen hierin de temperaturen van koelcellen en vitrines in en vinken de schoonmaak af. Is een temperatuur te hoog of te laag, dan komt er een melding. De app werkt in de browser, op een pc en op een telefoon.

## Wat de app doet

| Scherm | Wie | Wat |
|---|---|---|
| Inloggen | Iedereen in `app-haccp` | Inloggen met het AD-account |
| Temperatuur | `app-haccp` | Kies een meetpunt, vul de temperatuur in, eventueel een opmerking |
| Schoonmaak | `app-haccp` | De taken van vandaag afvinken |
| Overzicht | `app-haccp` | Laatste metingen per meetpunt. Afwijkingen zijn rood |
| Beheer | `app-haccp-kwaliteit` | Meetpunten toevoegen, grenzen instellen, export (CSV) voor een controle van de NVWA |

De grenzen per meetpunt stelt Kwaliteit zelf in. Die zetten we dus niet vast in de code.

## Database (SQLite)

| Tabel | Velden |
|---|---|
| `meetpunten` | id, locatie, naam, soort (koeling, vriezer, vitrine), minimum, maximum |
| `metingen` | id, meetpunt, waarde, tijd, gebruiker, opmerking |
| `schoonmaaktaken` | id, locatie, taak |
| `schoonmaak` | id, taak, datum, gebruiker |

Het bestand staat in `/var/lib/haccp/haccp.db`. Veeam neemt het mee met de VM.

## Techniek

| Wat | Keuze |
|---|---|
| Taal | Python 3.12 met Flask. Namen in de code in het Nederlands |
| App-server | gunicorn, als service `haccp` |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Inloggen | LDAPS naar hk-dc01 en hk-dc02 met `ldap3`, serviceaccount `svc-haccp` |
| Rechten | AD-groepen `app-haccp` (registreren) en `app-haccp-kwaliteit` (beheer) |
| Geheimen | In `/etc/haccp/haccp.env`, nooit in de code of op GitHub |

## Melding bij een afwijking

De app programmeert zelf geen meldingen. Zabbix doet dat:

1. De app laat op `/status` zien hoeveel afwijkingen er open staan. nginx laat alleen hk-pim01 (10.1.30.30) op die pagina toe.
2. Zabbix leest `/status` elke minuut.
3. Is het getal hoger dan 0, dan geeft Zabbix een melding. Die wordt een ticket in Zammad.

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 127 / pve003 (in HA, regel `node3`) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 cores / 2 GB / 20 GB op `ceph-vm` (voorstel) |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | aan |
| Seriële poort | Serial Port 0, voor de xterm.js-console |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.70/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| FQDN | hk-haccp01.intern.kernvers.nl |
| Tijd | 10.1.20.10 |

## Bouwen in het kort

1. VM aanmaken met de waarden hierboven en Ubuntu installeren.
2. Vast IP, DNS en tijd instellen.
3. Het rootcertificaat van Kernvers-CA in `/usr/local/share/ca-certificates/` zetten en `sudo update-ca-certificates` draaien.
4. Python 3.12 (zit in Ubuntu 24.04), nginx en gunicorn installeren.
5. De app neerzetten en starten als service.
6. In Zabbix het item voor `/status` en de trigger maken.
7. Zabbix-agent installeren, de VM in HA zetten (regel `node3`) en toevoegen aan de Veeam-job.

## Firewall

Zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#firewall): F26, F27, F30, F31 en F32.

---
Laatst bijgewerkt: 10 december 2026
