# Training, kassa en voorraad, HACCP-app

Gekozen op 10 december 2026. Niets hiervan is al gebouwd. De VM's, IP-adressen en regelnummers zijn het plan.

## Wat komt waar

| Wat | Software | Server | VM-ID / node | IP-adres | VLAN |
|---|---|---|---|---|---|
| Kassa en voorraad | Odoo 20 Community (onderdelen Kassa en Voorraad) | [hk-erp01](../servers/hk-erp01.md) | 104 / pve001 | 10.1.20.40 | 20 |
| Kassa winkel 1 | Browser met de Odoo-kassa | w01-kassa01 | 106 / pve001 (regel `winkel`) | 10.101.210.10 | 210 |
| Training | Moodle 5.3 LTS | [hk-lms01](../servers/hk-lms01.md) | 126 / pve002 | 10.1.20.60 | 20 |
| HACCP-registratie (eigen app) | Python 3.12 met Flask, database SQLite | [hk-haccp01](../servers/hk-haccp01.md) | 127 / pve003 | 10.1.20.70 | 20 |

IT-apparaten staan in Zammad (hk-zammad01, FR26). Daar verandert niets aan.

## Waarom zo

- **VLAN 20:** het zijn servers waar medewerkers met de browser op werken. Ze staan in hetzelfde VLAN als de domeincontrollers. Inloggen met het AD-account (LDAPS, poort 636) gaat dus niet door de FortiGate en heeft geen firewallregel nodig.
- **Ubuntu Server 24.04 LTS:** Moodle 5.3 wil PHP 8.3 of 8.4, Odoo 20 wil Python 3.12 en PostgreSQL 16 of nieuwer. Ubuntu 24.04 heeft precies die versies. hk-vault01 draait op Debian 13, maar voor deze drie houden we het bij Ubuntu.
- **Fabriek:** Kwaliteit registreert in de fabriek met een tablet of laptop op de wifi voor medewerkers (10.1.11.0/24). Zo hoeft er geen verkeer van OT naar IT.
- **Elk systeem een eigen serviceaccount:** dan zie je in de logs wie wat doet, en kun je er één uitzetten zonder dat de rest stopt.

## AD (hk-dc01)

| Wat | Naam | Waar | Leden of doel |
|---|---|---|---|
| Serviceaccount | `svc-moodle` | Beheer\Serviceaccounts | Moodle leest gebruikers en groepen (alleen lezen) |
| Groep | `app-training-phishing` | Groepen\Toepassingen | afd-iedereen |
| Groep | `app-training-wachtwoorden` | Groepen\Toepassingen | afd-iedereen |
| Groep | `app-training-monteurs` | Groepen\Toepassingen | afd-ict, afd-receptie, afd-leveranciers |
| Testaccount | `test.winkel` | Gebruikers\Winkels | afd-winkels, voor de demo |
| DNS-record (A) | hk-erp01, hk-lms01, hk-haccp01 | zone `intern.kernvers.nl` | 10.1.20.40, .60 en .70 |

De leden van de `app-`groepen zijn een voorstel.

Gewijzigd op 16 december 2026: Moodle logt in via Entra ID. De groepen voor de trainingen staan daarom in Entra ID, niet in AD: `app-training-iedereen` en `app-training-monteurs`. Zie [hk-lms01](../servers/hk-lms01.md#trainingen).

De HACCP-app logt in via Entra ID (14 december 2026). Daarom zijn `svc-haccp`, `app-haccp` en `app-haccp-kwaliteit` vervallen. De rollen zijn app-rollen in Entra ID en de vestiging komt uit het veld Kantoor. Zie [hk-haccp01](../servers/hk-haccp01.md).

Certificaten: van `Kernvers-CA` (sjabloon WebServer), op de volledige naam, bijvoorbeeld `hk-lms01.intern.kernvers.nl`. De drie servers moeten het rootcertificaat van Kernvers-CA vertrouwen, anders werkt LDAPS niet.

## Firewall

De regelnummers volgen op F25 uit het PoC-document en zijn een voorstel.

### Adresobjecten (hk-fgt01)

| Naam | Adres |
|---|---|
| hk-erp01 | 10.1.20.40/32 |
| hk-lms01 | 10.1.20.60/32 |
| hk-haccp01 | 10.1.20.70/32 |
| apps (adresgroep) | hk-erp01, hk-lms01, hk-haccp01 |
| hk-log01 | 10.1.30.41/32 |

### Regels

| Nr | Naam | Van | Naar | Poort | FortiGate |
|---|---|---|---|---|---|
| F26 | kantoor-naar-apps | VLAN 10 (10.1.10.0/24) en wifi medewerkers (10.1.11.0/24) | apps | HTTPS 443 | hk-fgt01 |
| F27 | winkel-naar-apps | VLAN 220 (10.101.220.0/24) | apps | HTTPS 443 | w01-fgt01 en hk-fgt01 |
| F28 | kassa-naar-erp | VLAN 210 (10.101.210.0/28) | hk-erp01 | HTTPS 443 | w01-fgt01 en hk-fgt01 |
| F29 | winkel-naar-dns | VLAN 210 en 220 | hk-dc01, hk-dc02 | DNS 53 (UDP en TCP) | w01-fgt01 en hk-fgt01 |
| F30 | pim-naar-apps | hk-pim01 (10.1.30.30) | apps | HTTPS 443, SNMP UDP 161 | hk-fgt01 |
| F31 | beheer-naar-apps | VLAN 30 (10.1.30.0/24) | apps | SSH 22, HTTPS 443 | hk-fgt01 |
| F32 | apps-naar-internet | apps | internet (wan1) | HTTP 80, HTTPS 443 | hk-fgt01 |
| F33 | servers-naar-logserver | VLAN 20 (10.1.20.0/24) | hk-log01 | Syslog TCP 514 | hk-fgt01 |
| F34 | logserver-naar-dc | hk-log01 | hk-dc01, hk-dc02 | DNS 53, NTP UDP 123 | hk-fgt01 |
| F35 | logserver-naar-internet | hk-log01 | internet (wan1) | HTTP 80, HTTPS 443 | hk-fgt01 |

- F31 en F32 zijn alleen nodig als er nog geen regel is van beheer naar VLAN 20, of van VLAN 20 naar internet.
- F32 is voor installeren en updates. Na de bouw kan hij strakker. hk-lms01 en hk-haccp01 hebben hem ook nodig voor het inloggen bij Microsoft.
- F33 t/m F35 horen bij de logserver [hk-log01](../servers/hk-log01.md) (15 december 2026). F33 was eerst hk-haccp01 naar de FortiAnalyzer, maar die heeft geen licentie.
- F35 is alleen voor installeren en updates.
- De winkel-pc zit in het domein en heeft daarvoor meer poorten nodig dan alleen DNS. Dat hoort bij het bouwen van de winkel.
- F30 was eerst voor Zabbix (TCP 10050). Monitoring is PIM+ geworden, en die gebruikt SNMP.

### Zo staat het op FGT-HQ-01 (16 december 2026)

| Ontwerp | Gebouwd als |
|---|---|
| F26 | Regel 55 `F26-IT-Apps` |
| F27, F28, F29 | De winkelregels 41 `F08-Winkel-Kassa-ERP`, 46 `F09-Winkel-HTTPS` en 56 `F29-Winkel-DNS` |
| F30, F31 | Valt onder regel 20 `F05-Beheer-Servers` (beheer naar VLAN 20) |
| F32 | Valt onder regel 6 `Servers-naar-Internet` |
| F33 | Regel 67 `F33-Servers-Syslog` (TCP en UDP 514) |
| F34 | Regel 68 `F34-Log01-DNS-NTP` |
| F35 | Valt onder regel 2 `Beheer-naar-Internet` |

Zie [netwerk](../netwerk.md) voor alle regels.

### Verder op de FortiGates

- **Tunnel naar de winkel:** in phase 2 van de tunnels moeten 10.101.210.0/28 en 10.101.220.0/24 naar 10.1.20.0/24 mogen. Dit hoeft niet als de tunnel al alles doorlaat (0.0.0.0/0).
- **DHCP:** geef op VLAN 10, de wifi voor medewerkers en VLAN 220 de DNS-servers 10.1.20.10 en 10.1.20.12 mee. Anders vinden apparaten `hk-erp01.intern.kernvers.nl` niet (zie [tijd en DNS](../tijd-en-dns.md)).
- **Geen regel nodig:**
  - LDAPS naar de DC's, DNS en tijd voor de servers zelf: dat blijft binnen VLAN 20 of gaat naar de gateway.
  - Veeam: maakt de back-ups via de Proxmox-nodes, en die regels zijn er al.

## Volgorde van bouwen

1. Winkelnetwerk en tunnels (flightcase 2). Zonder winkel geen kassa-demo.
2. AD: serviceaccounts, groepen, testaccount en DNS-records.
3. De drie VM's, met certificaten van Kernvers-CA.
4. Firewallregels F26 t/m F32.
5. HA, Veeam-job en PIM+ voor VM 104, 126 en 127.

## Demo

| Onderdeel | Zo laten we het zien |
|---|---|
| Moodle | test.hr logt in en ziet "Phishing herkennen: nog te doen". Hij maakt de quiz. De beheerder ziet in het rapport wie nog niet klaar is. |
| Odoo | Een verkoop op w01-kassa01 haalt voorraad af op hk-erp01. Daarna de tunnel eruit: de kassa verkoopt door. Tunnel terug: de verkopen komen binnen. |
| HACCP-app | test.winkel vult 4 °C in bij de koelcel van Winkel 01: groen. Daarna 9 °C: de app vraagt om een controlemeting. Ook die is 9 °C: maatregel invullen, rood in het beheerpanel, PIM+ geeft een melding en Zammad maakt een ticket. Het beheerpanel toont alle 34 winkels en de fabriek. |

De kassa mag alleen in de PoC met akkoord van Bruggers.

---
Laatst bijgewerkt: 16 december 2026
