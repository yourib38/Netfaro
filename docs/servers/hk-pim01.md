# hk-pim01 – PIM+ (monitoring)

> **Wordt ingericht** (16 december 2026). Hieronder staan de VM en het netwerk. Wat PIM+ bewaakt en hoe, komt erbij zodra het klaar is.

PIM+ is de monitoring van Kernvers, in plaats van Zabbix uit het ontwerp. Het bewaakt servers, switches, access points en firewalls, en geeft een melding als er iets mis is. Een melding gaat per mail naar Zammad, en Zammad maakt er een ticket van.

## VM

| Instelling | Waarde |
|---|---|
| Naam / VM-ID | hk-pim01 / 114 (ontwerp: VM14 `hk-zabbix01`) |
| Node | pve003, in HA (regel `node3`) |
| Besturingssysteem | Windows |
| CPU / geheugen / schijf | 4 cores / 6,5 GB / 128 GB op `ceph-vm` (IDE) |
| Netwerk | `vmbr0`, zonder VLAN Tag (VLAN 30, beheer), e1000 |
| Firmware | OVMF (UEFI) met TPM |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.30.30/24 |
| Gateway | 10.1.30.1 |
| Adresobject op de FortiGates | `HK-PIM` |

## Firewall

| FortiGate | Regel | Naar | Dienst |
|---|---|---|---|
| FGT-HQ-01 | 20 F05-Beheer-Servers | Servers (VLAN 20) | Beheer, ook HTTPS naar `/status` van de HACCP-app |
| FGT-HQ-01 | 25 PIM-naar-FortiSwitch | FortiSwitch IT | SNMP (UDP 161) |
| FGT-HQ-01 | 35 F16-PIM-OT-Network | FGT-OT-01, FortiSwitch en FortiAP OT | SNMP |
| FGT-HQ-01 | 50 PIM-Winkel-Network | FortiGate, FortiSwitch en FortiAP winkel | SNMP |
| FGT-OT-01 | 14 en 15 F24-PIM-OT-FortiSwitch/FortiAP | FortiSwitch en FortiAP OT | SNMP |

Apparaten in VLAN 30 (de Proxmox-nodes, hk-log01, hk-faz01) zitten in hetzelfde netwerk als hk-pim01. Daar is geen firewallregel voor nodig.

## Plan: wat PIM+ bewaakt

| Wat | Hoe |
|---|---|
| Windows-servers | Systeemstatus, services en Windows Event Log |
| Linux-servers (hk-haccp01, hk-log01, hk-erp01, hk-vault01) | SNMP (`snmpd` op de server) |
| FortiGates, FortiSwitches en FortiAP's | SNMP |
| HACCP-app | `/status`: open afwijkingen en de back-up, zie [hk-haccp01](hk-haccp01.md#monitoring-met-pim-hk-pim01) |

---
Laatst bijgewerkt: 16 december 2026
