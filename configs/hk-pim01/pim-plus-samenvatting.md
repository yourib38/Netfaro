# PIM+ monitoring Kernvers – samenvatting

Stand: 18-12-2026. Ingericht op 15 t/m 17-12-2026 door Netfaro IT.
Wachtwoorden en API-tokens staan bewust **niet** in dit document (die horen in Vaultwarden).

## Server
| Onderdeel | Waarde |
|---|---|
| VM | 114 `hk-pim01` (Windows) op pve003 |
| IP | 10.1.30.100 |
| Webinterface | http://10.1.30.100:8080 (alleen vanaf 10.1.30.0/24, firewallregel `pimplus`, TCP 8080) |
| Login | beheerder "Netfaro ICT" (nog geen tweede factor, verbinding is http) |
| Licentie | 22 van 25 apparaten in gebruik |

## Apparaten
Groep **Kernvers Netwerk** (19 apparaten), met een submap per locatie/node:

| Submap | Apparaten |
|---|---|
| netwerk | fortigate-kantoor (10.1.30.1), fortiap-kantoor (10.1.30.5) |
| pve001 | pve001 (10.1.30.11), hk-ca01, hk-dc01, hk-erp01, hk-fs01, hk-log01 |
| pve002 | pve002 (10.1.30.12), hk-dc02, hk-faz01, hk-lms01, hk-veeam01 |
| pve003 | pve003 (10.1.30.13), hk-haccp01, hk-pim01, hk-qdevice01, hk-repo01, hk-vault01 |

Groep **nieuw**: automatisch gevonden apparaten. Nu: abood, jesseslaptop, 10.1.30.103 (mogen eruit).

De indeling per node volgt een HA-verhuizing van een VM niet vanzelf.

## Automatische detectie
- Monitor "nieuwe apparaten vlan 20 30 40" (Ping Discovery, elke 10 minuten) zet nieuwe apparaten in de groep `nieuw`.
- Overgeslagen: 10.1.21.0–10.1.29.255, 10.1.31.0–10.1.39.255, gateways 10.1.20.1 en 10.1.40.1, 10.1.40.23 (hk-worker03) en 10.1.30.101–10.1.30.199 (laptops). Een server in dat laatste bereik moet je zelf toevoegen.

## Monitors
| Monitor | Wat | Apparaten |
|---|---|---|
| ping alle servers | ping, Critical na 3 gemiste pings | groep Kernvers Netwerk (behalve hk-veeam01) |
| webdiensten https 443 | poort 443 | hk-erp01, hk-haccp01, hk-vault01, hk-veeam01 |
| proxmox web 8006 | poort 8006 | pve001–003 |
| dns domeincontrollers 53 | poort 53 | hk-dc01, hk-dc02 |
| backupopslag ssh 22 | poort 22 | hk-repo01 |
| qdevice ot-cluster 5403 | poort 5403 | hk-qdevice01 |
| proxmox nodes en vms | Proxmox VE Node (API-token), elke 2 min | pve001–003 |
| ceph vm opslag | Proxmox VE Storage, pool ceph-vm, elke 5 min | via pve001 |
| cephfs opslag | Proxmox VE Storage, cephfs, elke 5 min | via pve001 |
| systeemstatus linux en proxmox | System Health via SSH (account `pimplus`, zonder sudo) | pve001–003, hk-erp01, hk-haccp01, hk-qdevice01, hk-vault01 |
| systeemstatus windows | System Health | hk-pim01 |
| systeemstatus snmp | System Health via SNMP – **staat op pauze** (geen apparaat antwoordt op SNMP) | Forti-apparatuur en Windows-servers |

Ceph-monitors melden bij 15/10/5/2% vrije ruimte, bij een storing in de opslag en bij een slechte SMART-status.
hk-repo01 (Veeam Hardened Repository) zit bewust niet in de SSH-monitor: geen extra account op die machine.

## Accounts voor monitoring
- Proxmox: gebruiker `pimplus@pve`, rol **PVEAuditor** op `/` (alleen lezen), API-token `pimplus@pve!monitor`.
- Linux: account `pimplus` zonder sudo op pve001–003, hk-erp01, hk-haccp01, hk-qdevice01, hk-vault01.
- In PIM+ opgeslagen als authentication profiles "proxmox token" en "linux ssh".

## Dashboards
| Dashboard | Inhoud |
|---|---|
| **netwerk live** | Netwerkkaart van alle 19 apparaten op statuskleur met Kernvers-logo, live verkeer per Proxmox-node op de lijnen, ring "alle apparaten", grafiek netwerkverkeer laatste 6 uur, tegels CPU per node en Ceph-gebruik. Thema Aqua Dark. |
| overzicht kernvers | Actuele storingen, servers en netwerk, alle monitors |
| per server | Lijst per node en lijst met nieuwe apparaten |
| prestaties | CPU, geheugen, bandbreedte, grafieken CPU/geheugen en "ceph verloop" (24 uur) |

Volledig scherm: rechtsklik op het dashboard in de lijst → **Show Full Screen**.
De kaart in "netwerk live" is met de hand ingedeeld; een nieuwe of verhuisde VM moet je zelf verplaatsen.

## Bekende beperkingen
- Internetverkeer en verkeer per VLAN/poort: pas mogelijk als SNMP op de FortiGate aanstaat. Het verkeer in de dashboards is het totaal per Proxmox-node (ook intern verkeer).
- Temperatuur en stroomverbruik: geen sensoren aanwezig.
- Windows-servers (dc01, dc02, fs01, ca01): alleen ping/poorten; LDAP, SMB en RPC zijn vanaf VLAN 30 niet bereikbaar, SNMP staat nog niet aan.
- Nog geen meldingen per mail of sms; alleen zichtbaar in PIM+ (Headquarters, Event History).

## Opgemerkt tijdens inrichting
- pve002 viel op 15-12 twee keer kort weg (09:46 en 10:56); oorzaak onbekend.
- hk-faz01 stond op 17-12 uit; pve001 had 3 mislukte taken in 24 uur.
- hk-veeam01 was op 17-12 rond 13:15 af en toe niet bereikbaar op poort 443.
- De noVNC-console van Proxmox laat Shift weg: wachtwoorden liever via SSH instellen.

## Nog te doen
1. abood, jesseslaptop en 10.1.30.103 uit PIM+ verwijderen.
2. SNMP aanzetten op FortiGate, FortiAP, hk-faz01 en de Windows-servers; daarna "systeemstatus snmp" van pauze halen.
3. Mailmelding instellen (SMTP-server in Settings → Notifications, drempel 80% CPU/geheugen).
4. Monitor voor Ceph-gezondheid (Proxmox VE Cluster) toevoegen.
5. Wachtwoorden en het token opslaan in Vaultwarden; tweede factor aanzetten op PIM+.
