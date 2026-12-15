# IP-plan en VLAN's

## Regels

- Elk netwerk is `10.[plek].[VLAN].0/24`. Plek 1 = kantoor, 2 = fabriek, 100 + winkelnummer = winkel (winkel 1 = `10.101.x.x`).
- `.1` is altijd de gateway (de FortiGate).
- `.2` t/m `.99` zijn vaste adressen. Vanaf `.100` deelt de FortiGate adressen uit via DHCP.
- De productielijnen houden hun eigen adressen. In de PoC gebruiken we als voorbeeld `10.0.1.0/24` (lijn 1) en `10.0.2.0/24` (lijn 2).

## VLAN's in de PoC

| VLAN | Wat | Netwerk | Firewall |
|---|---|---|---|
| 10 | Kantoor bekabeld | 10.1.10.0/24 | Flightcase 1 |
| 11 | Kantoor wifi | 10.1.11.0/24 | Flightcase 1 |
| 12 | Telefoons (VoIP) | 10.1.12.0/24 | Flightcase 1 |
| 20 | Servers | 10.1.20.0/24 | Flightcase 1 |
| 30 | Beheer | 10.1.30.0/24 | Flightcase 1 |
| 40 | Back-up | 10.1.40.0/24 | Flightcase 1 |
| 60 | Gastenwifi kantoor | 10.1.60.0/24 | Flightcase 1 |
| 99 | Quarantaine | 10.1.99.0/24 | Flightcase 1 |
| 100 | Industriële DMZ | 10.2.100.0/24 | Flightcase 1, VDOM OT |
| 110 | Fabrieksdiensten | 10.2.110.0/24 | Flightcase 1, VDOM OT |
| 131 | Lijn 1 (voorbeeld) | 10.0.1.0/24 | Flightcase 1, VDOM OT |
| 132 | Lijn 2 (voorbeeld) | 10.0.2.0/24 | Flightcase 1, VDOM OT |
| 150 | Leveranciers | 10.2.150.0/24 | Flightcase 1, VDOM OT |
| 210 | Kassa en pin | 10.101.210.0/28 | Flightcase 2 |
| 220 | Medewerkers winkel | 10.101.220.0/24 | Flightcase 2 |
| 222 | Telefoons winkel | 10.101.222.0/24 | Flightcase 2 |
| 230 | Menuborden | 10.101.230.0/24 | Flightcase 2 |
| 240 | Gastenwifi winkel | 10.101.240.0/24 | Flightcase 2 |
| 250 | Beheer winkel | 10.101.250.0/24 | Flightcase 2 |

## Vaste adressen die al in gebruik zijn

| IP-adres | Naam | VLAN |
|---|---|---|
| 10.1.20.1 | FortiGate (gateway, DNS en tijdserver) | 20 |
| 10.1.20.10 | hk-dc01 | 20 |
| 10.1.20.11 | hk-ca01 | 20 |
| 10.1.20.12 | hk-dc02 | 20 |
| 10.1.20.20 | hk-fs01 | 20 |
| 10.1.20.50 | hk-vault01 | 20 |
| 10.1.20.70 | hk-haccp01 | 20 |
| 10.1.30.1 | FortiGate (gateway) | 30 |
| 10.1.30.11 | pve001 | 30 |
| 10.1.30.12 | pve002 | 30 |
| 10.1.30.13 | pve003 | 30 |
| 10.1.40.10 | hk-Veaam01 | 40 |

## Vastgelegd voor servers die nog gebouwd worden

| IP-adres | Naam | VLAN | Wat |
|---|---|---|---|
| 10.1.20.40 | hk-erp01 | 20 | Odoo: kassa en voorraad |
| 10.1.20.60 | hk-lms01 | 20 | Moodle: training |
| 10.1.30.41 | hk-log01 | 30 | Logserver (voorstel) |
| 10.101.210.10 | w01-kassa01 | 210 | Kassa winkel 1 |

Zie [training, kassa en HACCP](training-kassa-haccp.md).

Het volledige ontwerp (met de eindsituatie van 34 winkels) staat in het technisch ontwerp en het PoC-document.

---
Laatst bijgewerkt: 15 december 2026
