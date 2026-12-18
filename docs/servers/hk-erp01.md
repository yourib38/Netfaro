# hk-erp01 – Odoo voor kassa en voorraad

> **Odoo draait** (16 december 2026). Hieronder staat hoe het gepland was. Wijkt iets af van wat er gebouwd is, pas het dan aan.

Op deze VM draait Odoo 20 Community met de onderdelen Kassa (Point of Sale) en Voorraad (Inventory). Een verkoop in de winkel haalt meteen voorraad af. Waarom we hiervoor kozen, staat in [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md).

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 104 / pve001 (in HA) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 sockets × 2 cores / 4 GB / 150 GB op `ceph-vm` |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | uit |
| Seriële poort | Serial Port 0, voor de xterm.js-console (plakken met Ctrl+Shift+V) |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.40/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| FQDN | hk-erp01.intern.kernvers.nl |
| Tijd | 10.1.20.10 |

## Software

| Wat | Versie of instelling |
|---|---|
| Odoo | 20 Community |
| Database | PostgreSQL 16 (uit Ubuntu) |
| Webserver | nginx met HTTPS, certificaat van Kernvers-CA |
| Odoo luistert op | alleen 127.0.0.1 (poort 8069, en 8072 voor `/websocket`). nginx stuurt door. |
| In `odoo.conf` | `proxy_mode = True`, `list_db = False` |

`list_db = False` zet de databasebeheerpagina uit. Anders kan iedereen in het netwerk proberen databases te maken of te wissen. Het hoofdwachtwoord (`admin_passwd`) staat in Vaultwarden.

## Bouwen in het kort

1. VM aanmaken met de waarden hierboven en Ubuntu installeren.
2. Vast IP, DNS en tijd instellen.
3. Het rootcertificaat van Kernvers-CA in `/usr/local/share/ca-certificates/` zetten en `sudo update-ca-certificates` draaien.
4. PostgreSQL 16 en Odoo 20 Community installeren.
5. nginx ervoor zetten met het certificaat voor `hk-erp01.intern.kernvers.nl`.
6. In Odoo de onderdelen Kassa en Voorraad installeren. Winkel 1 als locatie aanmaken, producten invoeren en een kassa voor winkel 1 aanmaken.
7. De VM in HA zetten (regel `node1`), toevoegen aan de Veeam-job en laten bewaken door PIM+ (SNMP).

## Huisstijl

- Logo van Kernvers Groep B.V. staat bij het bedrijf (Instellingen → Bedrijven). Odoo toont het op het inlogscherm, in de kassa en op bonnen en documenten.
- Kleuren voor documenten: navy `#1f2a44` en oranje `#c8782a`.
- De kop, knoppen en kassa zijn navy door de module `kernvers_huisstijl` ([apps/odoo/kernvers_huisstijl](../../apps/odoo/kernvers_huisstijl)). Alleen een SCSS-bestand, daarom geïmporteerd via Apps → Module importeren (zip van de map, met ontwikkelaarsmodus). Bijwerken: zip opnieuw importeren.

## De kassa: w01-kassa01

| Instelling | Waarde |
|---|---|
| VM-ID / node | 106 / pve001, regel `winkel` (zie [HA](../proxmox/ha.md)) |
| Netwerk | VLAN 210, 10.101.210.10/28, gateway 10.101.210.1 |
| DNS | 10.1.20.10 en 10.1.20.12 |
| Wat erop staat | Een browser met `https://hk-erp01.intern.kernvers.nl` en het rootcertificaat van Kernvers-CA |

Valt de verbinding weg, dan verkoopt de kassa door en stuurt hij de verkopen later. Dat werkt alleen als de kassa al open stond. Zonder verbinding open je geen nieuwe kassa. Open de kassa dus vóór de demo.

## Firewall

Zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#firewall). Op FGT-HQ-01 staan nu: regel 55 `F26-IT-Apps` (kantoor en wifi naar de apps), 41 `F08-Winkel-Kassa-ERP` (de kassa naar Odoo, HTTPS), 46 `F09-Winkel-HTTPS` en 56 `F29-Winkel-DNS`.

---
Laatst bijgewerkt: 16 december 2026
