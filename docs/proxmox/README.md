# Proxmox-cluster ITCluster

Op drie servers van school draait Proxmox VE 9.3.1 als één cluster. De opslag loopt via Ceph, zodat elke VM op elke node kan draaien. Valt er een node uit, dan start HA de VM's op een andere node opnieuw op.

## Nodes

| Node | Beheeradres | Netwerkkaart op vmbr0 | Andere poort (nog niet in gebruik) | Webinterface |
|---|---|---|---|---|
| pve001 | 10.1.30.11 | nic1 | nic0 | https://10.1.30.11:8006 |
| pve002 | 10.1.30.12 | nic0 | nic1 | https://10.1.30.12:8006 |
| pve003 | 10.1.30.13 | nic1 | nic0 | https://10.1.30.13:8006 |

- Hardware per node: Intel Core Ultra 7 265K (20 threads), 64 GB geheugen, een systeemschijf voor Proxmox en twee SSD's van 2 TB voor Ceph.
- Kernel: 7.0.14-32-pve.
- Clusternaam: `ITCluster`, 3 nodes, quorum OK.
- Bij drie nodes is geen QDevice nodig.

## Netwerk

- `vmbr0` is de bridge naar de switch. Gateway: 10.1.30.1 (FortiGate).
- De nodes hebben alleen een adres in VLAN 30 (beheer). VLAN 30 is untagged op de switchpoort.
- `vmbr0` staat niet op VLAN-aware. Geef je een VM een VLAN Tag (bijvoorbeeld 20), dan maakt Proxmox zelf een aparte bridge voor dat VLAN aan. Dat werkt gewoon.
- DNS-server van de nodes: 8.8.8.8, zoekdomein `netfaro.nl`.
- Elke node heeft twee poorten: 1 Gbit/s (Intel I219-LM) naar de FortiSwitch, en 10 Gbit/s (Aquantia) voor een eigen 10G-switch. Alleen de poort van 1 Gbit/s is in gebruik. Welke `nic` welke is, verschilt per node (zie de tabel).

## Opslag

| Storage | Soort | Inhoud | Waarvoor |
|---|---|---|---|
| `ceph-vm` | Ceph RBD (krbd uit) | Disk image, Container | Schijven van de VM's (3 kopieën, minimaal 2) |
| `cephfs` | CephFS | ISO image, Container template | ISO's, gedeeld door alle nodes |
| `local` | Map | ISO, back-up, templates, import | Niet weghalen: Veeam heeft deze nodig voor tijdelijke snapshots |
| `local-lvm` | LVM-thin | Disk image, Container | Niet gebruiken voor VM's: die kunnen dan niet naar een andere node |

ISO's staan in `/mnt/pve/cephfs/template/iso/` en zijn op alle nodes te zien.

## Updates

| Repository | Stand |
|---|---|
| Debian (trixie, trixie-updates, trixie-security) | aan |
| Ceph Tentacle No-Subscription | aan |
| Proxmox VE Enterprise | uit (werkt alleen met een abonnement) |
| Proxmox VE No-Subscription | aan |

Bijwerken, node voor node:
```
apt update && apt full-upgrade -y
```

## VM's in het cluster

| VM-ID | Naam | Node | VLAN | In HA | Wat |
|---|---|---|---|---|---|
| 101 | hk-dc01 | pve001 | 20 | ja | AD DS en DNS |
| 102 | hk-ca01 | pve001 | 20 | ja | AD CS (Kernvers-CA) |
| 103 | hk-fs01 | pve001 | 20 | ja | Fileserver |
| 114 | hk-pim01 | pve003 | 30 | ja | pim+ |
| 122 | hk-Veaam01 | pve002 | 40 | ja | Veeam Backup & Replication |
| 124 | hk-vault01 | pve003 | 20 | ja | Vaultwarden |
| 125 | hk-dc02 | pve002 | 20 | ja | Tweede domeincontroller |
| 127 | hk-haccp01 | pve003 | 20 | | HACCP-app |
| 1000 | Test-Win | pve003 | 20 | nee | Testclient Windows 11, voor testen met de testaccounts |

VLAN 30 is untagged: een VM zonder VLAN Tag komt in VLAN 30.

## Meer

- [Ceph](ceph.md)
- [HA](ha.md)
- [Onderhoud en VM's aanmaken](onderhoud.md)

## Nog doen

- [ ] De tijd van de nodes via de FortiGate laten lopen, zie [tijd en DNS](../tijd-en-dns.md).

---
Laatst bijgewerkt: 15 december 2026
