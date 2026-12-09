# Proxmox-cluster ITCluster

Op drie servers van school draait Proxmox VE 9.3.1 als één cluster. De opslag loopt via Ceph, zodat elke VM op elke node kan draaien. Valt er een node uit, dan start HA de VM's op een andere node opnieuw op.

## Nodes

| Node | Beheeradres | Netwerkkaart op vmbr0 | Webinterface |
|---|---|---|---|
| pve001 | 10.1.30.11 | nic1 | https://10.1.30.11:8006 |
| pve002 | 10.1.30.12 | nic0 | https://10.1.30.12:8006 |
| pve003 | 10.1.30.13 | nic1 | https://10.1.30.13:8006 |

- Hardware per node: Intel Core Ultra 7 265K (20 threads), 64 GB geheugen, een systeemschijf voor Proxmox en twee SSD's van 2 TB voor Ceph.
- Kernel: 7.0.14-30-pve.
- Clusternaam: `ITCluster`, 3 nodes, quorum OK.
- Bij drie nodes is geen QDevice nodig.

## Netwerk

- `vmbr0` is de bridge naar de switch. Gateway: 10.1.30.1 (FortiGate).
- De nodes hebben alleen een adres in VLAN 30 (beheer). VLAN 30 is untagged op de switchpoort.
- `vmbr0` staat niet op VLAN-aware. Geef je een VM een VLAN Tag (bijvoorbeeld 20), dan maakt Proxmox zelf een aparte bridge voor dat VLAN aan. Dat werkt gewoon.
- DNS-server van de nodes: 8.8.8.8, zoekdomein `netfaro.nl`.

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
| Proxmox VE No-Subscription | **ontbreekt nog** op alle drie de nodes |

Bijwerken, node voor node:
```
apt update && apt full-upgrade -y
```

## VM's in het cluster

| VM-ID | Naam | Node | In HA |
|---|---|---|---|
| 101 | hk-dc01 | pve001 | ja |
| 102 | hk-ca01 | pve001 | ja |
| 124 | hk-vault01 | pve003 | ja |

## Meer

- [Ceph](ceph.md)
- [HA](ha.md)
- [Onderhoud en VM's aanmaken](onderhoud.md)

## Nog doen

- [ ] Op alle drie de nodes de repository **No-Subscription** voor Proxmox VE toevoegen (Node → Updates → Repositories → Add). Zonder die repository krijgen de nodes geen updates van Proxmox zelf.
- [ ] De tijd van de nodes via de FortiGate laten lopen, zie [tijd en DNS](../tijd-en-dns.md).

---
Laatst bijgewerkt: 9 december 2026
