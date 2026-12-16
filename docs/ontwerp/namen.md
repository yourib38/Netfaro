# Namen

## Regels

- Kleine letters, opbouw `plek-soortNN`, maximaal 15 tekens.
- Plek: `hk` = hoofdkantoor en IT-cluster, `fb` = fabriek en OT (met de DMZ), `w01` = winkel 1.
- Proxmox VM-ID = 100 + VM-nummer. VM24 heeft dus ID 124.
- AD-domein: `intern.kernvers.nl`.
- Elk systeem met een webinterface krijgt een DNS-record op naam, bijvoorbeeld `hk-vault01.intern.kernvers.nl`.
- Certificaten komen van onze eigen CA (`Kernvers-CA`) en staan op de volledige naam.
- Accounts: gebruikers `voornaam.achternaam`, beheerders `adm-voornaam`, serviceaccounts `svc-doel`.
- Groepen: `afd-` (afdeling), `map-` (rechten op een map, met `-lezen` voor alleen lezen), `app-` (toepassing) en `beheer-` (beheerrechten). Zie [OU-structuur](../OU/ad-ou-structuur.md).

## Wat er al staat

### IT-cluster en netwerk IT

| Naam | VM-ID | Node | IP-adres | Wat |
|---|---|---|---|---|
| FGT-HQ-01 | – | – | 10.1.30.1 | FortiGate IT (ontwerp `hk-fgt01`) |
| pve001 | – | – | 10.1.30.11 | Proxmox-node 1 |
| pve002 | – | – | 10.1.30.12 | Proxmox-node 2 |
| pve003 | – | – | 10.1.30.13 | Proxmox-node 3 |
| hk-worker01 | 100 | pve001 | 10.1.40.21 | Veeam-worker |
| hk-dc01 | 101 | pve001 | 10.1.20.10 | AD DS en DNS |
| hk-ca01 | 102 | pve001 | 10.1.20.11 | AD CS (Kernvers-CA) |
| hk-fs01 | 103 | pve001 | 10.1.20.20 | Fileserver |
| hk-erp01 | 104 | pve001 | 10.1.20.40 | Odoo: kassa en voorraad |
| hk-worker03 | 105 | pve003 | 10.1.40.23 | Veeam-worker |
| hk-faz01 | 111 | pve002 | 10.1.30.20 | FortiAnalyzer |
| hk-pim01 | 114 | pve003 | 10.1.30.30 | PIM+ (monitoring) |
| hk-qdevice01 | 121 | pve003 | 10.1.30.40 | QDevice voor het OT-cluster |
| hk-Veaam01 | 122 | pve002 | 10.1.40.10 | Veeam Backup & Replication |
| hk-repo01 | 123 | pve003 | 10.1.40.11 | Veeam Hardened Repository |
| hk-vault01 | 124 | pve003 | 10.1.20.50 | Vaultwarden |
| hk-dc02 | 125 | pve002 | 10.1.20.12 | Tweede domeincontroller (AD DS en DNS) |
| hk-haccp01 | 127 | pve003 | 10.1.20.70 | HACCP-app (eigen app) |
| hk-log01 | 128 | pve001 | 10.1.30.41 | Logserver |
| Test-Win | 1000 | pve003 | 10.1.20.110 | Testclient Windows 11 (alleen om te testen) |

### OT-cluster en netwerk OT

| Naam | VM-ID | Node | IP-adres | Wat |
|---|---|---|---|---|
| FGT-OT-01 | – | – | 10.255.0.2 | FortiGate OT |
| pve004 | – | – | 10.2.120.11 | OT-node 1 (ontwerp `fb-pve04`) |
| pve005 | – | – | 10.2.120.12 | OT-node 2 (ontwerp `fb-pve05`) |
| fb-pam01 | 116 | pve004 | 10.2.100.10 | FortiPAM |
| ot-fuxa01 | 118 | pve005 | 10.2.110.10 | FUXA (SCADA) |
| ot-plc01 | 119 | pve005 | 10.0.1.20 | OpenPLC lijn 1 |
| ot-plc02 | 120 | pve005 | 10.0.2.20 | OpenPLC lijn 2 |

### Namen die afwijken van het ontwerp

| Gebouwd | Ontwerp | Waarom |
|---|---|---|
| `pve001`–`pve003` | `hk-pve01`–`hk-pve03` | Een node hernoemen gaat na het instellen van Ceph bijna niet meer |
| `pve004`, `pve005` | `fb-pve04`, `fb-pve05` | Zelfde opbouw als het IT-cluster |
| `FGT-HQ-01`, `FGT-OT-01` | `hk-fgt01` | Twee losse FortiGates in plaats van één met een VDOM |
| `hk-pim01` | `hk-zabbix01` | Monitoring is PIM+ geworden, geen Zabbix |
| `hk-Veaam01` | `hk-veeam01` | Hoofdletter en typfout |
| `hk-qdevice01` | `hk-qdev01` | |
| `ot-fuxa01`, `ot-plc01`, `ot-plc02` | `fb-scada01`, `fb-plc01`, `fb-plc02` | |
| `hk-worker01` (100), `hk-worker03` (105) | geen | Veeam-workers, niet in het ontwerp. ID 105 hoort eigenlijk bij VM05, zie [Veeam](../veeam/README.md) |
| `Test-Win` (1000) | geen | Testclient, geen VM uit het ontwerp |

## Nog te bouwen (namen uit het ontwerp)

| Naam | Wat |
|---|---|
| w01-fgt01 / w01-fsw01 / w01-fap01 | FortiGate, FortiSwitch, FortiAP flightcase 2 (winkel) |
| w01-pc01 | VM05 winkel-pc |
| w01-kassa01 | VM06 kassa: browser met de Odoo-kassa |
| hk-tel01 / w01-tel01 | VM07 / VM08 telefoon kantoor / winkel |
| hk-fac01 | VM09 FortiAuthenticator |
| hk-fgd01 | VM10 FortiGuard |
| fb-fdc01 | VM12 FortiDeceptor |
| hk-zammad01 | VM13 Zammad |
| hk-pbx01 | VM15 FreePBX |
| fb-zbxproxy01 | VM17 Zabbix-proxy. Met PIM+ is nog niet bepaald of dit nodig is |
| hk-worker02 | Veeam-worker voor pve002 (10.1.40.22) |
| hk-lms01 | VM26 Moodle (training) |

---
Laatst bijgewerkt: 16 december 2026
