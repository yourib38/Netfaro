# Overzicht van alle VM's

Per VM: waar hij draait, welk besturingssysteem, hoe groot en welk IP-adres. Alles komt uit de pagina's per server, het [IP-plan](ip-plan.md) en de [namen](namen.md). Wat daar niet staat, is leeg gelaten.

Een VM maken: zie [onderhoud](../proxmox/onderhoud.md#een-nieuwe-vm-aanmaken). Netwerk: VLAN 30 is untagged, dus een VM in VLAN 30 krijgt **geen** VLAN Tag. De andere VLAN's krijgen de VLAN Tag van hun nummer.

## IT-cluster (pve001 t/m pve003)

| VM-ID | Naam | Node | Besturingssysteem | CPU / geheugen / schijf | VLAN | IP-adres | Wat |
|---|---|---|---|---|---|---|---|
| 100 | hk-worker01 | pve001 | Door Veeam gemaakt | | 40 | 10.1.40.21 | Veeam-worker voor pve001 |
| 101 | [hk-dc01](../servers/hk-dc01.md) | pve001 | Windows Server 2025 (evaluatie) | 4 / 6 GB / 100 GB | 20 | 10.1.20.10 | AD DS en DNS |
| 102 | [hk-ca01](../servers/hk-ca01.md) | pve001 | Windows Server 2025 (evaluatie) | 4 / 4 GB / 50 GB | 20 | 10.1.20.11 | AD CS (Kernvers-CA) |
| 103 | [hk-fs01](../servers/hk-fs01.md) | pve001 | Windows Server 2025 Standard (evaluatie) | 4 / 6 GB / 100 + 450 GB | 20 | 10.1.20.20 | Fileserver |
| 104 | [hk-erp01](../servers/hk-erp01.md) | pve001 | Ubuntu Server 24.04 LTS | 4 / 4 GB / 150 GB | 20 | 10.1.20.40 | Odoo: kassa en voorraad |
| 105 | hk-worker03 | pve003 | Door Veeam gemaakt | | 40 | 10.1.40.23 | Veeam-worker voor pve003 |
| 111 | hk-faz01 | pve002 | FortiAnalyzer (VM van Fortinet) | | 30 | 10.1.30.20 | Logs van de FortiGates |
| 114 | [hk-pim01](../servers/hk-pim01.md) | pve003 | Windows | 4 / 6,5 GB / 128 GB | 30 | 10.1.30.30 | PIM+ (monitoring) |
| 121 | hk-qdevice01 | pve003 | Debian 13 | | 30 | 10.1.30.40 | QDevice voor het OT-cluster |
| 122 | hk-Veaam01 | pve002 | Windows | | 40 | 10.1.40.10 | Veeam Backup & Replication |
| 123 | hk-repo01 | pve003 | Ubuntu | | 40 | 10.1.40.11 | Veeam Hardened Repository |
| 124 | [hk-vault01](../servers/hk-vault01.md) | pve003 | Debian 13 | 2 / 4 GB / 200 GB | 20 | 10.1.20.50 | Vaultwarden |
| 125 | [hk-dc02](../servers/hk-dc02.md) | pve002 | Windows Server 2025 (evaluatie) | 4 / 6 GB / 125 GB | 20 | 10.1.20.12 | Tweede domeincontroller |
| 126 | [hk-lms01](../servers/hk-lms01.md) | pve002 | Ubuntu Server 24.04 LTS | 2 / 4 GB / 50 GB | 20 | 10.1.20.60 | Moodle (training). Wordt gebouwd |
| 127 | [hk-haccp01](../servers/hk-haccp01.md) | pve003 | Ubuntu Server 24.04 LTS | 2 / 2 GB / 20 GB | 20 | 10.1.20.70 | HACCP-app |
| 128 | [hk-log01](../servers/hk-log01.md) | pve001 | Ubuntu Server 24.04 LTS | 4 / 4 GB / 200 GB | 30 | 10.1.30.41 | Logserver |
| 1000 | Test-Win | pve003 | Windows 11 | | 20 | 10.1.20.110 | Testclient |

CPU is het totaal aantal vCPU's (sockets × cores).

## OT-cluster (pve004 en pve005)

| VM-ID | Naam | Node | Besturingssysteem | CPU / geheugen / schijf | VLAN | IP-adres | Wat |
|---|---|---|---|---|---|---|---|
| 116 | fb-pam01 | pve004 | FortiPAM (VM van Fortinet) | | 100 | 10.2.100.10 | FortiPAM |
| 118 | ot-fuxa01 | pve005 | | | 110 | 10.2.110.10 | FUXA (SCADA) |
| 119 | ot-plc01 | pve005 | | | 131 | 10.0.1.20 | OpenPLC lijn 1 |
| 120 | ot-plc02 | pve005 | | | 132 | 10.0.2.20 | OpenPLC lijn 2 |

Zie [het OT-cluster](../proxmox/ot-cluster.md).

## Nog te bouwen

| VM | Naam | Besturingssysteem | VLAN | IP-adres | Wat | Staat |
|---|---|---|---|---|---|---|
| VM05 | w01-pc01 | | | | Winkel-pc | Nog niet gebouwd. VM-ID 105 is al bezet door hk-worker03 |
| VM06 | w01-kassa01 (ID 106, pve001, regel `winkel`) | | 210 | 10.101.210.10 | Kassa: een browser met de Odoo-kassa | Nog niet gebouwd |
| VM07 / VM08 | hk-tel01 / w01-tel01 | | | | Telefoon kantoor / winkel | Nog niet gebouwd |
| VM09 | hk-fac01 | FortiAuthenticator (VM van Fortinet) | | | FortiAuthenticator | Wacht op licentie |
| VM10 | hk-fgd01 | | | | FortiGuard | Wacht op licentie |
| VM12 | fb-fdc01 | FortiDeceptor (VM van Fortinet) | 100 | 10.2.100.20 | FortiDeceptor | Wacht op licentie |
| VM13 | hk-zammad01 | | | | Zammad (servicedesk) | Nog niet gebouwd |
| VM15 | hk-pbx01 | | 12 | 10.1.12.10 | FreePBX | Nog niet gebouwd |
| VM17 | fb-zbxproxy01 | | | | Zabbix-proxy | Met PIM+ is nog niet bepaald of dit nodig is |
| | hk-worker02 | Door Veeam gemaakt | 40 | 10.1.40.22 | Veeam-worker voor pve002 | Nog niet gemaakt |

## Nog te bepalen

- Besturingssysteem en grootte van ot-fuxa01, ot-plc01 en ot-plc02.
- Besturingssysteem, VLAN en IP-adres van de VM's die nog gebouwd worden, als ze hierboven leeg zijn.
- Grootte van de VM's waar het vak leeg is.

---
Laatst bijgewerkt: 16 december 2026
