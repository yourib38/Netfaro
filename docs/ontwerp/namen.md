# Namen

## Regels

- Kleine letters, opbouw `plek-soortNN`, maximaal 15 tekens.
- Plek: `hk` = hoofdkantoor en IT-cluster, `fb` = fabriek en OT (met de DMZ), `w01` = winkel 1.
- Proxmox VM-ID = 100 + VM-nummer. VM24 heeft dus ID 124.
- AD-domein: `intern.kernvers.nl`.
- Elk systeem met een webinterface krijgt een DNS-record op naam, bijvoorbeeld `hk-vault01.intern.kernvers.nl`.
- Certificaten komen van onze eigen CA (`Kernvers-CA`) en staan op de volledige naam.
- Accounts: gebruikers `voornaam.achternaam`, beheerders `adm-voornaam`, serviceaccounts `svc-doel`.
- Groepen: `GG-afdeling` (bijvoorbeeld GG-HR, GG-RD). Maprechten: `DL-map-L` (lezen) en `DL-map-W` (schrijven).

## Wat er al staat

| Naam | VM-ID | Node | IP-adres | Wat |
|---|---|---|---|---|
| pve001 | – | – | 10.1.30.11 | Proxmox-node 1 |
| pve002 | – | – | 10.1.30.12 | Proxmox-node 2 |
| pve003 | – | – | 10.1.30.13 | Proxmox-node 3 |
| hk-dc01 | 101 | pve001 | 10.1.20.10 | AD DS en DNS |
| hk-ca01 | 102 | pve001 | 10.1.20.11 | AD CS (Kernvers-CA) |
| hk-vault01 | 124 | pve003 | 10.1.20.50 | Vaultwarden |

In het naamdocument heten de nodes `hk-pve01` t/m `hk-pve03`. In het gebouwde cluster heten ze `pve001` t/m `pve003`. Een node hernoemen gaat na het instellen van Ceph bijna niet meer, dus die namen blijven.

## Nog te bouwen (namen uit het ontwerp)

| Naam | Wat |
|---|---|
| hk-fgt01 / hk-fsw01 / hk-fap01 | FortiGate, FortiSwitch, FortiAP flightcase 1 |
| w01-fgt01 / w01-fsw01 / w01-fap01 | FortiGate, FortiSwitch, FortiAP flightcase 2 (winkel) |
| hk-fs01 | VM03 fileserver |
| hk-erp01 | VM04 ERP-testserver |
| w01-pc01 | VM05 winkel-pc |
| w01-kassa01 | VM06 kassa |
| hk-tel01 / w01-tel01 | VM07 / VM08 telefoon kantoor / winkel |
| hk-fac01 | VM09 FortiAuthenticator |
| hk-fgd01 | VM10 FortiGuard |
| hk-faz01 | VM11 FortiAnalyzer |
| fb-fdc01 | VM12 FortiDeceptor |
| hk-zammad01 | VM13 Zammad |
| hk-zabbix01 | VM14 Zabbix |
| hk-pbx01 | VM15 FreePBX |
| fb-pam01 | VM16 FortiPAM |
| fb-zbxproxy01 | VM17 Zabbix-proxy |
| fb-scada01 | VM18 FUXA |
| fb-plc01 / fb-plc02 | VM19 / VM20 OpenPLC lijn 1 / 2 |
| hk-qdev01 | VM21 QDevice |
| hk-veeam01 | VM22 Veeam Software Appliance |
| hk-repo01 | VM23 Veeam Hardened Repository |

---
Laatst bijgewerkt: 9 december 2026
