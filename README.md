# Netfaro IT – PoC voor Kernvers

Hier staat alles wat Netfaro IT bouwt voor de proof of concept (PoC) van Kernvers Groep B.V. Je vindt er hoe het is opgebouwd, welke instellingen we gebruiken en wat er onderweg misging.

> Dit is een schoolproject (Bedrijvenproject 2404, Graafschap College). Kernvers is een fictieve klant.

**Team:** Björn van Es, Youri Bochoven, Jesse Kelderman en Abdualrahman Ismail Basha (Abdul).

## Wat staat waar

| Map of bestand | Inhoud |
|---|---|
| [docs/ontwerp](docs/ontwerp) | Namen, IP-plan, VLAN's, [alle VM's met IP-adres en besturingssysteem](docs/ontwerp/vm-overzicht.md) en de keuze voor [training, kassa en HACCP](docs/ontwerp/training-kassa-haccp.md) |
| [docs/netwerk.md](docs/netwerk.md) | De FortiGates van IT en OT: interfaces, switches, wifi, VPN en firewallregels |
| [docs/proxmox](docs/proxmox) | Het IT-cluster (Ceph, HA, onderhoud, gebruikers) en het [OT-cluster](docs/proxmox/ot-cluster.md) |
| [docs/veeam](docs/veeam) | Back-up met Veeam, en de kopie naar de PBS van school |
| [docs/servers](docs/servers) | Per server: instellingen en wat erop draait |
| [docs/handleidingen](docs/handleidingen) | Handleidingen voor gebruikers, zoals de HACCP-app |
| [docs/OU](docs/OU) | Active Directory: OU's, groepen en GPO's |
| [docs/scripts](docs/scripts) | PowerShell-scripts voor AD, GPO's en de fileserver |
| [docs/vaultwarden](docs/vaultwarden) | Wachtwoordbeheer: installatie, gebruik en apps |
| [docs/entra-id.md](docs/entra-id.md) | Entra ID: tenant, gebruikers en app-registraties |
| [docs/tijd-en-dns.md](docs/tijd-en-dns.md) | Waar servers hun tijd en DNS vandaan halen |
| [docs/problemen-en-oplossingen.md](docs/problemen-en-oplossingen.md) | Wat er misging tijdens het bouwen, en hoe we het oplosten |
| [configs](configs) | Configuratiebestanden, zonder wachtwoorden |
| [apps/haccp](apps/haccp) | De HACCP-app: onze eigen app voor Kernvers |
| [apps/moodle](apps/moodle) | Moodle: het thema van Kernvers, de meldingen en de trainingen |

## Stand van de bouw

Bijgewerkt op 16 december 2026.

| Onderdeel | Server | Status |
|---|---|---|
| Proxmox-cluster ITCluster (3 nodes, Ceph over 10G, HA) | pve001 t/m pve003 | Draait, zie [Proxmox](docs/proxmox/README.md) |
| Proxmox-cluster Kernvers-OT (2 nodes, ZFS met replicatie, QDevice) | pve004, pve005, hk-qdevice01 | Draait, zie [OT-cluster](docs/proxmox/ot-cluster.md) |
| FortiGate, FortiSwitch en FortiAP, IT en OT | FGT-HQ-01, FGT-OT-01 | Draait, zie [netwerk](docs/netwerk.md) |
| AD DS en DNS, domein `intern.kernvers.nl` | hk-dc01, hk-dc02 | Draait |
| AD CS, CA `Kernvers-CA` | hk-ca01 | Draait |
| OU's, groepen en GPO's | hk-dc01 | Draait, zie [docs/OU](docs/OU) |
| Fileserver met share `\\hk-fs01\Kernvers` | hk-fs01 | Draait |
| Vaultwarden (wachtwoordbeheer) | hk-vault01 | Draait |
| Entra ID, tenant Kernvers | | Ingericht voor de HACCP-app |
| Veeam (back-up) | hk-Veaam01, hk-repo01, workers | Draait, zie [Veeam](docs/veeam/README.md) |
| Back-up naar de PBS van school | Proxmox-back-upjob | Draait: ma, wo en do om 12:30 |
| PIM+ (monitoring, in plaats van Zabbix) | hk-pim01 | Wordt ingericht, zie [hk-pim01](docs/servers/hk-pim01.md) |
| FortiAnalyzer | hk-faz01 | VM draait, wordt ingericht |
| FortiPAM | fb-pam01 (OT-cluster) | VM draait |
| FortiAuthenticator, FortiDeceptor, FortiGuard | | Wacht op licenties |
| ERP, kassa en voorraad (Odoo) | hk-erp01 | Odoo draait, zie [hk-erp01](docs/servers/hk-erp01.md) |
| HACCP-app (eigen app) | hk-haccp01 | Draait, versie 1.2.0, inloggen met Entra ID. Zie [hk-haccp01](docs/servers/hk-haccp01.md) |
| Logserver | hk-log01 | Draait, ontvangt van hk-haccp01. Zie [hk-log01](docs/servers/hk-log01.md) |
| FUXA en OpenPLC (fabriek) | ot-fuxa01, ot-plc01, ot-plc02 | Draait op het OT-cluster |
| Training (Moodle) | hk-lms01 | Geïnstalleerd (16 december 2026) met DNS, certificaat en Entra ID. Nog zonder mail en SNMP: https://training.intern.kernvers.nl. Script in [configs/hk-lms01](configs/hk-lms01), thema, meldingen en trainingen in [apps/moodle](apps/moodle). Zie [hk-lms01](docs/servers/hk-lms01.md) |
| Winkel: netwerk, kassa en winkel-pc | | Nog niet gebouwd. Tunnels, VXLAN en regels staan al op FGT-HQ-01 |
| Zammad, FreePBX | | Nog niet gebouwd |

## Afspraken voor deze repo

- **Deze repo is openbaar.** Zet er dus nooit wachtwoorden, tokens, sleutels, certificaten of hashes in. Gebruik `<...>` als je naar een geheim verwijst. Wachtwoorden staan in Vaultwarden.
- Schrijf in het Nederlands, kort en concreet.
- Eén map per onderdeel. Configuratiebestanden komen in `configs/<server>`.
- Pas je iets aan? Zet de datum onderaan bij "Laatst bijgewerkt".

---
Laatst bijgewerkt: 16 december 2026
