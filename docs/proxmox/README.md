# Proxmox-cluster ITCluster

Op drie servers van school draait Proxmox VE 9.3.1 als één cluster. De opslag loopt via Ceph, zodat elke VM op elke node kan draaien. Valt er een node uit, dan start HA de VM's op een andere node opnieuw op.

## Nodes

| Node | Beheeradres (1 Gbit/s) | Poort op vmbr0 | Ceph-adres (10 Gbit/s) | Poort voor Ceph | Webinterface |
|---|---|---|---|---|---|
| pve001 | 10.1.30.11 | nic1 | 10.10.10.11 | nic0 | https://10.1.30.11:8006 |
| pve002 | 10.1.30.12 | nic0 | 10.10.10.12 | nic1 | https://10.1.30.12:8006 |
| pve003 | 10.1.30.13 | nic1 | 10.10.10.13 | nic0 | https://10.1.30.13:8006 |

- Hardware per node: Intel Core Ultra 7 265K (20 threads), 64 GB geheugen, een SK hynix-schijf van 256 GB voor Proxmox en twee Samsung 990 PRO's van 2 TB voor Ceph.
- Kernel: 7.0.14-32-pve.
- Clusternaam: `ITCluster`, 3 nodes, quorum OK.
- Bij drie nodes is geen QDevice nodig. De VM `hk-qdevice01` op dit cluster is de QDevice van het OT-cluster, dat maar twee nodes heeft.

## Netwerk

Elke node heeft twee poorten. Welke `nic` welke is, verschilt per node (zie de tabel). Haal ze niet door elkaar: zet je de poort onder `vmbr0` uit, dan is de node onbereikbaar.

| Poort | Snelheid | Switch | Adres | Waarvoor |
|---|---|---|---|---|
| Intel I219-LM, onder `vmbr0` | 1 Gbit/s | FortiSwitch | 10.1.30.11–13 (VLAN 30) | Beheer, VM's en het clusterverkeer (corosync) |
| Aquantia, zonder bridge | 10 Gbit/s | Eigen 10G-switch | 10.10.10.11–13 | Alleen Ceph |

- `vmbr0` is de bridge naar de FortiSwitch. Gateway: 10.1.30.1 (FortiGate). VLAN 30 is untagged op de switchpoort.
- `vmbr0` staat niet op VLAN-aware. Geef je een VM een VLAN Tag (bijvoorbeeld 20), dan maakt Proxmox zelf een aparte bridge voor dat VLAN aan. Dat werkt gewoon.
- Het 10G-netwerk `10.10.10.0/24` heeft geen gateway en komt niet op de FortiGate. Alleen de drie nodes zitten erin.
- Corosync (het clusterverkeer) loopt nog over één link: `10.1.30.11–13`.
- DNS-server van de nodes: 8.8.8.8, zoekdomein `netfaro.nl`. Tijdzone: Europe/Amsterdam.

## Opslag

| Storage | Soort | Inhoud | Waarvoor |
|---|---|---|---|
| `ceph-vm` | Ceph RBD (krbd uit) | Disk image, Container | Schijven van de VM's (3 kopieën, minimaal 2) |
| `cephfs` | CephFS | ISO image, Container template | ISO's, gedeeld door alle nodes |
| `local` | Map | ISO, back-up, templates, import | Niet weghalen: Veeam heeft deze nodig voor tijdelijke snapshots |
| `local-lvm` | LVM-thin | Disk image, Container | Niet gebruiken voor VM's: die kunnen dan niet naar een andere node |
| `pbs-faro` | Proxmox Backup Server | Back-up | De PBS van school (`pbs.gc-ict.nl`), datastore `Datastore`, namespace `faro`, met een encryptiesleutel |

ISO's staan in `/mnt/pve/cephfs/template/iso/` en zijn op alle nodes te zien.

## Back-up

Er zijn twee back-ups naast elkaar:

| Wat | Waar naartoe | Wanneer | Bewaren |
|---|---|---|---|
| Veeam, zie [Veeam](../veeam/README.md) | Hardened Repository op hk-repo01 | Ma t/m vr 10:30 | 30 dagen, plus wekelijks en maandelijks |
| Proxmox-back-upjob, alle VM's, modus snapshot | `pbs-faro`, de PBS van school | Ma, wo en do 12:30 | 7 dagelijkse en 4 wekelijkse |

De PBS staat buiten het cluster. Gaat het hele cluster verloren, dan staan de VM's daar nog. De encryptiesleutel staat in Vaultwarden. Zonder die sleutel kun je niets terugzetten.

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
| 100 | hk-worker01 | pve001 | 40 | nee | Veeam-worker voor pve001, staat uit tot er een back-up draait |
| 101 | hk-dc01 | pve001 | 20 | ja | AD DS en DNS |
| 102 | hk-ca01 | pve001 | 20 | ja | AD CS (Kernvers-CA) |
| 103 | hk-fs01 | pve001 | 20 | ja | Fileserver |
| 104 | hk-erp01 | pve001 | 20 | ja | Odoo: kassa en voorraad |
| 105 | hk-worker03 | pve003 | 40 | nee | Veeam-worker voor pve003, staat uit tot er een back-up draait |
| 111 | hk-faz01 | pve002 | 30 | nee | FortiAnalyzer (wordt ingericht) |
| 114 | hk-pim01 | pve003 | 30 | ja | PIM+ (monitoring) |
| 121 | hk-qdevice01 | pve003 | 30 | nee | QDevice voor het OT-cluster (Debian 13) |
| 122 | hk-Veaam01 | pve002 | 40 | ja | Veeam Backup & Replication |
| 123 | hk-repo01 | pve003 | 40 | ja | Veeam Hardened Repository |
| 124 | hk-vault01 | pve003 | 20 | ja | Vaultwarden |
| 125 | hk-dc02 | pve002 | 20 | ja | Tweede domeincontroller |
| 127 | hk-haccp01 | pve003 | 20 | ja | HACCP-app |
| 128 | hk-log01 | pve001 | 30 | ja | Logserver |
| 1000 | Test-Win | pve003 | 20 | nee | Testclient Windows 11, voor testen met de testaccounts |

Besturingssysteem, grootte en IP-adres per VM: zie het [VM-overzicht](../ontwerp/vm-overzicht.md).

VLAN 30 is untagged: een VM zonder VLAN Tag komt in VLAN 30.

Alle schijven staan op `ceph-vm`. Ceph had op 16 december 408 GB aan gegevens, en gebruikt daarvoor 1,1 TB van de 12 TB ruwe ruimte (alles staat drie keer).

## Meer

- [Ceph](ceph.md)
- [HA](ha.md)
- [Onderhoud en VM's aanmaken](onderhoud.md)
- [Gebruikers en rechten](gebruikers.md)
- [Het OT-cluster](ot-cluster.md)

## Nog doen

- [ ] De tijd van de nodes via de FortiGate laten lopen, zie [tijd en DNS](../tijd-en-dns.md).

---
Laatst bijgewerkt: 16 december 2026
