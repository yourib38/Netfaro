# Netwerk: FortiGates, switches en wifi

In de PoC staan twee losse FortiGates: één voor IT (flightcase 1) en één voor OT (de fabriek). Ze zijn verbonden met een eigen transitlink. Er zijn geen VDOM's: elke FortiGate heeft zijn eigen configuratie. De winkel (flightcase 2) krijgt een derde FortiGate.

```
internet (school)
     │ wan1
┌────┴───────────┐ port5  10.255.0.0/30  wan1 ┌────────────────┐
│   FGT-HQ-01    ├─────────────────────────────┤   FGT-OT-01    │
│ IT, 10.1.x.x   │ .1                       .2 │ OT, 10.2.x.x   │
└──┬──────────┬──┘                             └───────┬────────┘
   │ fortilink│ port3 / port4 (IPsec)                  │ fortilink
FortiSwitch   └── winkel 1 (nog niet gebouwd)    FortiSwitch + FortiAP
+ FortiAP
```

Uitgelezen op 16 december 2026. Alleen gelezen, niets aangepast. Wachtwoorden en sleutels staan niet in deze repo, maar in Vaultwarden.

## FGT-HQ-01 (IT)

| Wat | Waarde |
|---|---|
| Model / firmware | FortiGate 70G, FortiOS 7.6.9 |
| Beheer | https://10.1.30.1 (vanuit VLAN 30) |
| Tijd | Van FortiGuard. Is zelf NTP-server voor de VLAN's |
| DNS van de FortiGate zelf | FortiGuard (DNS over TLS) |
| Logs | Syslog naar hk-log01 `10.1.30.41` (TCP 514, RFC 5424, bron 10.1.30.1). De FortiAnalyzer `10.1.30.20` staat ook nog aan, maar heeft geen licentie |

### Interfaces

| Interface | VLAN | Adres | Wat |
|---|---|---|---|
| wan1 | – | adres van school | Internet |
| IT-Kantoor | 10 | 10.1.10.1/24 | Kantoor bekabeld |
| WiFiMedewerkers | – | 10.1.11.1/24 | Wifi medewerkers (tunnelmodus) |
| IT-VoIP | 12 | 10.1.12.1/24 | Telefoons |
| IT-Servers | 20 | 10.1.20.1/24 | Servers |
| IT-Beheer | 30 | 10.1.30.1/24 | Beheer: Proxmox, PIM+, FortiAnalyzer, logserver. HTTPS, SNMP en Fabric aan |
| IT-Backup | 40 | 10.1.40.1/24 | Veeam |
| WiFiGasten | – | 10.1.60.1/24 | Gastenwifi (tunnelmodus) |
| IT-Quarantaine | 99 | 10.1.99.1/24 | Quarantaine |
| HQ-Winkel-210/220/222/230 | 210, 220, 222, 230 | geen | Winkel-VLAN's op het hoofdkantoor, via VXLAN naar de winkel |
| port5 | – | 10.255.0.1/30 | Transitlink naar FGT-OT-01 |
| port3 | – | 10.255.101.9/30 | Winkel, hoofdlijn |
| port4 | – | 10.255.101.13/30 | Winkel, reservelijn |
| IPsec-Hoofd / IPsec-Reserve | – | 10.255.101.1 / .5 | IPsec-tunnels naar de winkel, in de SD-WAN-zone `SDWAN-Winkel-VPN` |
| VXLAN-Loopback | – | 10.1.254.1/32 | Eindpunt van de VXLAN naar de winkel (10.101.254.1) |
| fortilink | – | 10.255.1.1/24 | Beheer van de FortiSwitch |

### DHCP

| VLAN | Bereik | DNS-servers |
|---|---|---|
| IT-Kantoor | 10.1.10.100–199 | 10.1.20.10, 10.1.20.12 |
| WiFiMedewerkers | 10.1.11.100–199 | 10.1.20.10, 10.1.20.12 |
| IT-VoIP | 10.1.12.100–199 | 1.1.1.1 |
| IT-Beheer | 10.1.30.100–199 | 10.1.20.10, 10.1.20.12 |
| WiFiGasten | 10.1.60.100–199 | 1.1.1.1 |
| IT-Quarantaine | 10.1.99.100–199 | 10.1.99.1 |

Servers (VLAN 20) en back-up (VLAN 40) hebben vaste adressen, zie het [IP-plan](ontwerp/ip-plan.md).

### FortiSwitch (FortiLink)

| Poort | Native VLAN | Getagd | Wat |
|---|---|---|---|
| port2, port3, port4 | IT-Beheer (30) | VoIP, Servers, Backup, Winkel 210/220/222/230 | Proxmox-nodes pve001–pve003 (1 Gbit/s) |
| port5 | HQ-Winkel-210 | – | Kassa-VLAN |
| port6 | IT-Beheer (30) | – | FortiAP |
| port7 | IT-Kantoor (10) | – | Testpoort met 802.1X (policy `Kernvers-8021X-Policy`) |

Het 10G-netwerk voor Ceph loopt over een eigen switch, niet over de FortiSwitch. Zie [Proxmox](proxmox/README.md#netwerk).

### Wifi

| SSID | Modus | Netwerk |
|---|---|---|
| Netfaro-Medewerkers | Tunnel | 10.1.11.0/24 |
| Netfaro-Gasten | Tunnel | 10.1.60.0/24 |
| Netfaro-Beheer | Bridge | VLAN 30 |

Eén FortiAP 231K. In het ontwerp heten de SSID's `Kernvers` en `Kernvers-Gast`.

### 802.1X en VPN

- **RADIUS:** server `Kernvers-NPS` = NPS op hk-dc01 (10.1.20.10). De FortiSwitch mag daarvoor bij hk-dc01 (regel 24).
- **VPN voor thuiswerkers en monteurs:** IKEv2 op wan1, adressen uit 10.10.1.10–100. Twee groepen: `VPN-Thuiswerkers` (naar de servers) en `VPN-Monteurs` (alleen naar FortiPAM). Alleen het verkeer naar de servers en FortiPAM gaat door de tunnel (split tunnel).
- **Winkel:** twee IPsec-tunnels (IKEv2) via port3 en port4, samen in SD-WAN. De winkel-VLAN's lopen via VXLAN.

### Routes

- Standaardroute via wan1.
- Naar OT via 10.255.0.2 (port5): DMZ (10.2.100.0/24), OT-Beheer (10.2.120.0/24) en het FortiLink-netwerk van OT. Voor de FortiPAM, FUXA en de PLC's staan losse routes (/32).
- De andere OT-netten (fabriek, lijnen, leveranciers) hebben een blackhole-route. Die zijn vanaf IT dus niet te bereiken.
- Winkel 1 (10.101.0.0/16) via de VPN, met een blackhole als reserve.

### Firewallregels

De nummers F01 t/m F34 komen uit het PoC-document. Regels met `TEMP` in de naam zijn tijdelijk, voor het bouwen.

| Nr. | Naam | Van | Naar | Diensten |
|---|---|---|---|---|
| 2–6 | Beheer-, Kantoor-, Medewerkers-, VoIP-, Servers-naar-Internet | elk VLAN | internet | DNS, HTTP, HTTPS (servers ook ping) |
| 7 | Gasten-Block-Internal | gastenwifi | privé-netten en het schoolnetwerk | alles geweigerd |
| 8 | F04-Gasten-Internet | gastenwifi | internet | HTTP, HTTPS, DNS |
| 9–16 | F01-Kantoor/Medewerkers-DNS, -AD, -SMB, -HTTPS | kantoor en medewerkerswifi | DC's, hk-dc01, hk-fs01, hk-vault01 | DNS, AD, SMB, HTTPS |
| 17–21 | F05-Beheer-Kantoor/-Medewerkers/-VoIP/-Servers/-Backup | beheer | elk VLAN | beheer en ping |
| 22 | F06-Veeam-Proxmox | hk-Veaam01, workers | Proxmox-nodes | Veeam |
| 23 | Quarantaine-Block-All | quarantaine | alles | geweigerd |
| 24 | FortiSwitch-naar-NPS | FortiSwitch | hk-dc01 | RADIUS |
| 25 | PIM-naar-FortiSwitch | hk-pim01 | FortiSwitch | SNMP |
| 26 | F05-Beheer-RDP | beheer | servers | RDP |
| 27–30 | IT-Beheer-OT-FortiGate, TEMP-IT-Beheer-OT-Proxmox, F14-IT-FortiPAM, F17-Beheer-FortiDeceptor | IT | OT | HTTPS, Proxmox |
| 31 | F19-OT-QDevice | OT-nodes | hk-qdevice01 | TCP 5403 |
| 33, 36 | F18-Deceptor-Analyzer, OT-FortiGate-Analyzer | FortiDeceptor, FGT-OT-01 | FortiAnalyzer | logs |
| 34 | F20-Veeam-OT-Proxmox | hk-Veaam01 | OT-nodes | Veeam |
| 35 | F16-PIM-OT-Network | hk-pim01 | FGT-OT-01, FortiSwitch en FortiAP OT | SNMP |
| 37 | F02-VPN-Thuiswerkers | VPN | servers | DNS, AD, SMB, HTTPS |
| 38 | F15-VPN-Monteurs-FortiPAM | VPN | FortiPAM | HTTPS |
| 40 | TEMP-Veeam-Internet | hk-Veaam01 | internet | DNS, HTTP, HTTPS |
| 41–46, 54, 56 | F08, F09, F10, F11, F29 en DNS voor de winkel | winkel | ERP, servers, FreePBX, DC's | per regel |
| 47 | F05-HQ-Winkel-Beheer | beheer | beheer winkel | HTTPS, SSH, ping |
| 48–49 | Winkel-Block-Internal, Winkel-Internet-Transit | winkel-FortiGate | internet | DNS, HTTP, HTTPS |
| 50–53 | PIM-Winkel-Network, Winkel-FortiGate-Analyzer, VXLAN | | | SNMP, logs, VXLAN |
| 55 | F26-IT-Apps | kantoor, medewerkerswifi | groep `apps` (hk-erp01, hk-lms01, hk-haccp01) | HTTPS |
| 57 | QDevice-naar-DNS | hk-qdevice01 | DC's | DNS |
| 58 | Proxmox-naar-PBS | Proxmox-nodes | PBS van school | TCP 8007 |
| 59–64 | TEMP- en PAM-regels | | FUXA, PLC's, FortiPAM | SSH, HTTPS, DNS |
| 65 | F27-Veeam-DC | hk-Veaam01, workers | DC's | DNS, Veeam Guest |
| 66 | IT-Beheer-naar-DNS | beheer | DC's | DNS |
| 67 | F33-Servers-Syslog | servers (VLAN 20) | hk-log01 | TCP en UDP 514 |
| 68 | F34-Log01-DNS-NTP | hk-log01 | DC's | DNS, NTP |
| 71 | Logserver-OT | FGT-OT-01, pve004/pve005, FortiPAM, FUXA (via port5) | hk-log01 | TCP en UDP 514 |
| 72 | Logserver-Backup | hk-Veaam01 | hk-log01 | TCP en UDP 514 |
| 73 | Logserver-Winkel | winkel-FortiGate (via de tunnel) | hk-log01 | TCP en UDP 514 |

## FGT-OT-01 (OT)

| Wat | Waarde |
|---|---|
| Model / firmware | FortiGate 70G, FortiOS 7.6.8 |
| Beheer | https://10.255.0.2 (vanuit VLAN 30, regel 27 op FGT-HQ-01) |
| Tijd | Van FGT-HQ-01 (10.255.0.1). Is zelf NTP-server voor OT |
| Logs | Syslog naar hk-log01 `10.1.30.41` (TCP 514, RFC 5424, bron 10.255.0.2). De FortiAnalyzer staat ook nog aan |

### Interfaces

| Interface | VLAN | Adres | Wat |
|---|---|---|---|
| wan1 | – | 10.255.0.2/30 | Transitlink naar FGT-HQ-01 |
| OT-DMZ | 100 | 10.2.100.1/24 | Industriële DMZ: FortiPAM, FortiDeceptor |
| OT-Fabriek | 110 | 10.2.110.1/24 | Fabrieksdiensten: FUXA (SCADA) |
| OT-Beheer | 120 | 10.2.120.1/24 | Beheer OT: Proxmox-nodes pve004 en pve005, FortiAP |
| OT-Lijn1 | 131 | 10.0.1.1/24 | Productielijn 1: PLC 1 |
| OT-Lijn2 | 132 | 10.0.2.1/24 | Productielijn 2: PLC 2 |
| OT-Leveranciers | 150 | 10.2.150.1/24 | Leveranciers: alleen naar FortiPAM |
| fortilink | – | 10.255.3.1/24 | Beheer van de FortiSwitch |

DHCP staat aan op OT-Beheer en OT-Leveranciers (.100–.199). De rest heeft vaste adressen.

### FortiSwitch en FortiAP

- FortiSwitch 108F-POE via FortiLink: port2 en port3 naar de OT-nodes (native OT-Beheer, de andere VLAN's getagd), port7 voor de leverancier (OT-Leveranciers).
- FortiAP 231K op 10.2.120.5.

### Firewallregels

| Nr. | Naam | Van | Naar | Diensten |
|---|---|---|---|---|
| 2 | F15-Leveranciers-FortiPAM | leveranciers | FortiPAM | HTTPS |
| 3 | F22-FortiPAM-Proxmox | FortiPAM | OT-nodes | SSH, 8006 |
| 4 | F23-FortiPAM-PLC01 (uit) | FortiPAM | PLC 1 | Modbus, OpenPLC-web |
| 5–6 | F25-FUXA-PLC01/02 | FUXA | PLC 1 en 2 | Modbus TCP 502 |
| 7 | TEMP-IT-Beheer-OT-Proxmox | IT-beheer | OT-nodes | 8006, SSH, ping |
| 8 | F14-IT-FortiPAM | IT | FortiPAM | HTTPS |
| 9 | F17-Beheer-FortiDeceptor | IT-beheer | FortiDeceptor | HTTPS |
| 10 | F19-OT-QDevice | OT-nodes | hk-qdevice01 | TCP 5403 |
| 12 | F18-Deceptor-Analyzer | FortiDeceptor | FortiAnalyzer | 514 |
| 13 | F20-Veeam-OT-Proxmox | hk-Veaam01 | OT-nodes | SSH, 8006 |
| 14–15 | F24-PIM-OT-FortiSwitch/FortiAP | hk-pim01 | FortiSwitch, FortiAP | SNMP |
| 16 | F15-VPN-Monteurs-FortiPAM | VPN-monteurs | FortiPAM | HTTPS |
| 17, 19 | TEMP-Beheer-FUXA-SSH, TEMP-Beheer-PLC-SSH | beheerlaptop | FUXA, PLC's | SSH |
| 18 | TEMP-OT-Internet-Installatie (uit) | FUXA, PLC's | internet | DNS, HTTP, HTTPS |
| 20–22 | PAM-IT-Beheer-GUI, PAM-Internet-License, PAM-DNS-DC01 | | FortiPAM | HTTPS, DNS |
| 26–28 | Logserver-OT-Proxmox, -FortiPAM, -FUXA | OT-nodes, FortiPAM, FUXA | hk-log01 | TCP en UDP 514 |

Er gaat geen verkeer van de productielijnen naar IT. Alleen beheer en logs lopen tussen IT en OT. De PLC's (lijn 1 en 2) sturen geen logs naar hk-log01.

## FGT-WINKEL-01 (winkel)

| Wat | Waarde |
|---|---|
| Firmware | FortiOS 7.4.8 |
| Beheer | https://10.101.250.1 (vanuit VLAN 30, regel 47 op FGT-HQ-01) |
| Logs | Syslog naar hk-log01 `10.1.30.41` (TCP 514, RFC 5424, bron 10.101.250.1, via de tunnel). De FortiAnalyzer staat ook nog aan |

---
Laatst bijgewerkt: 17 december 2026
