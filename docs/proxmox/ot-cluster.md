# OT-cluster Kernvers-OT

De fabriek heeft een eigen Proxmox-cluster, los van het IT-cluster. Zo blijft de fabriek draaien als er op IT iets misgaat, en andersom.

Uitgelezen op 16 december 2026.

## Nodes

| Node | Adres | Webinterface | Poort op vmbr0 |
|---|---|---|---|
| pve004 | 10.2.120.11 | https://10.2.120.11:8006 | nic1 |
| pve005 | 10.2.120.12 | https://10.2.120.12:8006 | nic1 |

- Proxmox VE 9.3.1, kernel 7.0.14-30-pve.
- Hardware per node: Intel Core Ultra 7 265K (20 threads), 64 GB geheugen, een SK hynix-schijf van 256 GB voor Proxmox en twee Samsung 990 PRO's van 2 TB.
- Netwerk: `vmbr0` in VLAN 120 (OT-Beheer), gateway 10.2.120.1 (FGT-OT-01). `vmbr0` staat hier wel op VLAN-aware.
- DNS: 8.8.8.8. Tijdzone: Europe/Amsterdam.
- Bereikbaar vanuit VLAN 30 via regel 28 op FGT-HQ-01 en regel 7 op FGT-OT-01 (allebei TEMP).

## Quorum met een QDevice

Een cluster met twee nodes heeft een derde stem nodig. Anders valt bij het uitvallen van één node ook de andere stil. Die derde stem is de QDevice:

| Wat | Waarde |
|---|---|
| VM | `hk-qdevice01`, VM 121 op het IT-cluster (pve003), Debian 13 |
| Adres | 10.1.30.40, poort TCP 5403 |
| Status | Connected, algoritme Fifty-Fifty split |
| Firewall | Regel 31 op FGT-HQ-01 en regel 10 op FGT-OT-01 (F19-OT-QDevice) |

Controleren op een OT-node:
```
pvecm status
```
Goed is: `Quorate: Yes` en 3 stemmen (`Total votes: 3`).

## Opslag

Geen Ceph: daar zijn drie nodes voor nodig. Elke node heeft een eigen ZFS-pool.

| Storage | Soort | Waarvoor |
|---|---|---|
| `OT-Storage` | ZFS (pool `ot-zfs`, de twee SSD's van 2 TB), op elke node apart | Schijven van de VM's |
| `local` | Map | ISO's en back-ups |
| `local-lvm` | LVM-thin | Niet gebruiken |

Omdat de schijven niet gedeeld zijn, kopieert Proxmox ze elke minuut naar de andere node (Replication). Valt een node uit, dan start HA de VM op de andere node met de kopie van hooguit een minuut oud.

| VM | Repliceert naar | Schema |
|---|---|---|
| 118 ot-fuxa01 | pve004 | elke minuut |
| 119 ot-plc01 | pve004 | elke minuut |
| 120 ot-plc02 | pve004 | elke minuut |

## VM's

| VM-ID | Naam | Node | VLAN | Adres | In HA | Wat |
|---|---|---|---|---|---|---|
| 116 | fb-pam01 | pve004 | 100 (DMZ) | 10.2.100.10 | ja | FortiPAM |
| 118 | ot-fuxa01 | pve005 | 110 (Fabriek) | 10.2.110.10 | ja | FUXA (SCADA) |
| 119 | ot-plc01 | pve005 | 131 (Lijn 1) | 10.0.1.20 | ja | OpenPLC lijn 1 |
| 120 | ot-plc02 | pve005 | 132 (Lijn 2) | 10.0.2.20 | ja | OpenPLC lijn 2 |

In het naamontwerp heten FUXA en de PLC's `fb-scada01`, `fb-plc01` en `fb-plc02`.

## Back-up

Er staat geen back-upjob in Proxmox. Veeam mag via regel F20 bij de OT-nodes. Zie [Veeam](../veeam/README.md).

---
Laatst bijgewerkt: 16 december 2026
