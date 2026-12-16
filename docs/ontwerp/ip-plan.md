# IP-plan en VLAN's

## Regels

- Elk netwerk is `10.[plek].[VLAN].0/24`. Plek 1 = kantoor, 2 = fabriek, 100 + winkelnummer = winkel (winkel 1 = `10.101.x.x`).
- `.1` is altijd de gateway (de FortiGate).
- `.2` t/m `.99` zijn vaste adressen. Vanaf `.100` deelt de FortiGate adressen uit via DHCP.
- De productielijnen houden hun eigen adressen. In de PoC gebruiken we als voorbeeld `10.0.1.0/24` (lijn 1) en `10.0.2.0/24` (lijn 2).

## VLAN's in de PoC

| VLAN | Wat | Netwerk | Firewall |
|---|---|---|---|
| 10 | Kantoor bekabeld | 10.1.10.0/24 | FGT-HQ-01 |
| 11 | Kantoor wifi | 10.1.11.0/24 | FGT-HQ-01 |
| 12 | Telefoons (VoIP) | 10.1.12.0/24 | FGT-HQ-01 |
| 20 | Servers | 10.1.20.0/24 | FGT-HQ-01 |
| 30 | Beheer | 10.1.30.0/24 | FGT-HQ-01 |
| 40 | Back-up | 10.1.40.0/24 | FGT-HQ-01 |
| 60 | Gastenwifi kantoor | 10.1.60.0/24 | FGT-HQ-01 |
| 99 | Quarantaine | 10.1.99.0/24 | FGT-HQ-01 |
| 100 | Industriële DMZ | 10.2.100.0/24 | FGT-OT-01 |
| 110 | Fabrieksdiensten | 10.2.110.0/24 | FGT-OT-01 |
| 120 | Beheer OT | 10.2.120.0/24 | FGT-OT-01 |
| 131 | Lijn 1 (voorbeeld) | 10.0.1.0/24 | FGT-OT-01 |
| 132 | Lijn 2 (voorbeeld) | 10.0.2.0/24 | FGT-OT-01 |
| 150 | Leveranciers | 10.2.150.0/24 | FGT-OT-01 |
| 210 | Kassa en pin | 10.101.210.0/28 | Winkel-FortiGate (flightcase 2) |
| 220 | Medewerkers winkel | 10.101.220.0/24 | Winkel-FortiGate (flightcase 2) |
| 222 | Telefoons winkel | 10.101.222.0/24 | Winkel-FortiGate (flightcase 2) |
| 230 | Menuborden | 10.101.230.0/24 | Winkel-FortiGate (flightcase 2) |
| 240 | Gastenwifi winkel | 10.101.240.0/24 | Winkel-FortiGate (flightcase 2) |
| 250 | Beheer winkel | 10.101.250.0/24 | Winkel-FortiGate (flightcase 2) |

In het PoC-document staat één FortiGate met een VDOM voor OT. Gebouwd zijn twee losse FortiGates: FGT-HQ-01 voor IT en FGT-OT-01 voor OT. Zie [netwerk](../netwerk.md).

## Andere netwerken

| Netwerk | Wat |
|---|---|
| 10.10.10.0/24 | Ceph, over de 10G-switch. Alleen pve001–pve003 (.11–.13), geen gateway |
| 10.255.0.0/30 | Transitlink FGT-HQ-01 (.1) ↔ FGT-OT-01 (.2) |
| 10.255.1.0/24 | FortiLink IT (FortiSwitch 10.255.1.2) |
| 10.255.3.0/24 | FortiLink OT (FortiSwitch 10.255.3.2) |
| 10.255.101.8/30 en .12/30 | Lijnen naar de winkel (port3 en port4) |
| 10.255.101.0/30 en .4/30 | IPsec-tunnels naar de winkel |
| 10.1.254.1 en 10.101.254.1 | VXLAN-eindpunten hoofdkantoor en winkel |
| 10.10.1.10–100 | VPN voor thuiswerkers en monteurs |

## Vaste adressen die al in gebruik zijn

| IP-adres | Naam | VLAN |
|---|---|---|
| 10.1.20.1 | FortiGate (gateway, DNS en tijdserver) | 20 |
| 10.1.20.10 | hk-dc01 | 20 |
| 10.1.20.11 | hk-ca01 | 20 |
| 10.1.20.12 | hk-dc02 | 20 |
| 10.1.20.20 | hk-fs01 | 20 |
| 10.1.20.40 | hk-erp01 | 20 |
| 10.1.20.50 | hk-vault01 | 20 |
| 10.1.20.70 | hk-haccp01 | 20 |
| 10.1.20.110 | Test-Win | 20 |
| 10.1.30.1 | FortiGate (gateway) | 30 |
| 10.1.30.11 | pve001 | 30 |
| 10.1.30.12 | pve002 | 30 |
| 10.1.30.13 | pve003 | 30 |
| 10.1.30.20 | hk-faz01 (FortiAnalyzer) | 30 |
| 10.1.30.30 | hk-pim01 (PIM+) | 30 |
| 10.1.30.40 | hk-qdevice01 | 30 |
| 10.1.30.41 | hk-log01 | 30 |
| 10.1.40.10 | hk-Veaam01 | 40 |
| 10.1.40.11 | hk-repo01 | 40 |
| 10.1.40.21 | hk-worker01 | 40 |
| 10.1.40.23 | hk-worker03 | 40 |
| 10.2.100.10 | fb-pam01 (FortiPAM) | 100 |
| 10.2.110.10 | ot-fuxa01 | 110 |
| 10.2.120.1 | FGT-OT-01 (gateway) | 120 |
| 10.2.120.5 | FortiAP OT | 120 |
| 10.2.120.11 | pve004 | 120 |
| 10.2.120.12 | pve005 | 120 |
| 10.0.1.20 | ot-plc01 | 131 |
| 10.0.2.20 | ot-plc02 | 132 |

## Vastgelegd voor servers die nog gebouwd worden

| IP-adres | Naam | VLAN | Wat |
|---|---|---|---|
| 10.1.12.10 | hk-pbx01 | 12 | FreePBX |
| 10.1.20.60 | hk-lms01 | 20 | Moodle: training (adres voor medewerkers: training.intern.kernvers.nl) |
| 10.1.40.22 | hk-worker02 | 40 | Veeam-worker voor pve002 |
| 10.2.100.20 | fb-fdc01 | 100 | FortiDeceptor |
| 10.101.210.10 | w01-kassa01 | 210 | Kassa winkel 1 |

Zie [training, kassa en HACCP](training-kassa-haccp.md).

Het volledige ontwerp (met de eindsituatie van 34 winkels) staat in het technisch ontwerp en het PoC-document.

---
Laatst bijgewerkt: 16 december 2026
