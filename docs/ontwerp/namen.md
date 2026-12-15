# Namen

## Regels

- Kleine letters, opbouw `plek-soortNN`, maximaal 15 tekens.
- Plek: `hk` = hoofdkantoor en IT-cluster, `fb` = fabriek en OT (met de DMZ), `w01` = winkel 1.
- Proxmox VM-ID = 100 + VM-nummer. VM24 heeft dus ID 124.
- AD-domein: `intern.kernvers.nl`.
- Elk systeem met een webinterface krijgt een DNS-record op naam, bijvoorbeeld `hk-vault01.intern.kernvers.nl`.
- Certificaten komen van onze eigen CA (`Kernvers-CA`) en staan op de volledige naam.
- Accounts: gebruikers `voornaam.achternaam`, beheerders `adm-voornaam`, serviceaccounts `svc-doel`.
- Groepen: `afd-afdeling` (bijvoorbeeld afd-hr, afd-rnd). Maprechten: `map-map` (wijzigen) en `map-map-lezen` (lezen). Verder `app-` voor toepassingen en `beheer-` voor beheerders. Zie [AD: OU's en groepen](../OU/ad-ou-structuur.md).

## Wat er al staat

Uitgelezen uit Proxmox op 15 december 2026. Een ¹ betekent dat het IP-adres uit het ontwerp komt en niet uit de VM is uitgelezen (zie het [IP-plan](ip-plan.md)).

| Naam | VM-ID | Node | IP-adres | Wat |
|---|---|---|---|---|
| pve001 | – | – | 10.1.30.11 | Proxmox-node 1 |
| pve002 | – | – | 10.1.30.12 | Proxmox-node 2 |
| pve003 | – | – | 10.1.30.13 | Proxmox-node 3 |
| hk-worker01 | 100 | pve001 | 10.1.40.21 ¹ | Veeam-worker voor pve001 |
| hk-dc01 | 101 | pve001 | 10.1.20.10 | AD DS en DNS |
| hk-ca01 | 102 | pve001 | 10.1.20.11 | AD CS (Kernvers-CA) |
| hk-fs01 | 103 | pve001 | 10.1.20.20 | Fileserver |
| hk-erp01 | 104 | pve001 | 10.1.20.40 ¹ | VM04 ERP-testserver: Odoo voor kassa en voorraad |
| hk-worker03 | 105 | pve003 | 10.1.40.23 | Veeam-worker voor pve003 |
| hk-faz01 | 111 | pve002 | 10.1.30.20 ¹ | VM11 FortiAnalyzer |
| hk-pim01 | 114 | pve003 | 10.1.30.30 ¹ | pim+ |
| hk-qdevice01 | 121 | pve003 | 10.1.30.40 | VM21 QDevice |
| hk-Veaam01 | 122 | pve002 | 10.1.40.10 | Veeam Backup & Replication |
| hk-repo01 | 123 | pve003 | 10.1.40.11 ¹ | VM23 Veeam Hardened Repository |
| hk-vault01 | 124 | pve003 | 10.1.20.50 | Vaultwarden |
| hk-dc02 | 125 | pve002 | 10.1.20.12 | Tweede domeincontroller (AD DS en DNS) |
| hk-haccp01 | 127 | pve003 | 10.1.20.70 | VM27 HACCP-app (eigen app) |
| Test-Win | 1000 | pve003 | DHCP | Testclient Windows 11 (alleen om te testen) |

Afwijkingen van de afspraken:

- VM14, VM21 en VM22 heten in het cluster anders dan in het ontwerp: `hk-pim01` (ontwerp `hk-zabbix01`), `hk-qdevice01` (ontwerp `hk-qdev01`) en `hk-Veaam01` (ontwerp `hk-veeam01`).
- Test-Win en de Veeam-workers zijn geen VM's uit het ontwerp, dus voor hen geldt VM-ID = 100 + VM-nummer niet. Let op: hk-worker03 heeft ID 105, en dat ID hoort volgens de afspraak bij VM05 (w01-pc01). Geef w01-pc01 straks een ander ID, of zet de worker opnieuw neer met een vrij ID.
- hk-worker02 (pve002, 10.1.40.22) staat nog niet in het cluster.

In het naamdocument heten de nodes `hk-pve01` t/m `hk-pve03`. In het gebouwde cluster heten ze `pve001` t/m `pve003`. Een node hernoemen gaat na het instellen van Ceph bijna niet meer, dus die namen blijven.

## Nog te bouwen (namen uit het ontwerp)

| Naam | Wat |
|---|---|
| hk-fgt01 / hk-fsw01 / hk-fap01 | FortiGate, FortiSwitch, FortiAP flightcase 1 |
| w01-fgt01 / w01-fsw01 / w01-fap01 | FortiGate, FortiSwitch, FortiAP flightcase 2 (winkel) |
| w01-pc01 | VM05 winkel-pc |
| w01-kassa01 | VM06 kassa: browser met de Odoo-kassa |
| hk-tel01 / w01-tel01 | VM07 / VM08 telefoon kantoor / winkel |
| hk-fac01 | VM09 FortiAuthenticator |
| hk-fgd01 | VM10 FortiGuard |
| fb-fdc01 | VM12 FortiDeceptor |
| hk-zammad01 | VM13 Zammad |
| hk-pbx01 | VM15 FreePBX |
| fb-pam01 | VM16 FortiPAM |
| fb-zbxproxy01 | VM17 Zabbix-proxy |
| fb-scada01 | VM18 FUXA |
| fb-plc01 / fb-plc02 | VM19 / VM20 OpenPLC lijn 1 / 2 |
| hk-lms01 | VM26 Moodle (training) |

---
Laatst bijgewerkt: 15 december 2026
