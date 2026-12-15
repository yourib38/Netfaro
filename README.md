# Netfaro IT – PoC voor Kernvers

Hier staat alles wat Netfaro IT bouwt voor de proof of concept (PoC) van Kernvers Groep B.V. Je vindt er hoe het is opgebouwd, welke instellingen we gebruiken en wat er onderweg misging.

> Dit is een schoolproject (Bedrijvenproject 2404, Graafschap College). Kernvers is een fictieve klant.

**Team:** Björn van Es, Youri Bochoven, Jesse Kelderman en Abdualrahman Ismail Basha (Abdul).

## Wat staat waar

| Map of bestand | Inhoud |
|---|---|
| [docs/ontwerp](docs/ontwerp) | Namen, IP-plan, VLAN's en de keuze voor [training, kassa en HACCP](docs/ontwerp/training-kassa-haccp.md) |
| [docs/proxmox](docs/proxmox) | Het Proxmox-cluster: opslag (Ceph), HA en onderhoud |
| [docs/servers](docs/servers) | Per server: instellingen en wat erop draait |
| [docs/handleidingen](docs/handleidingen) | Handleidingen voor gebruikers, zoals de HACCP-app |
| [docs/OU](docs/OU) | Active Directory: OU's, groepen en GPO's |
| [docs/scripts](docs/scripts) | PowerShell-scripts voor AD, GPO's en de fileserver |
| [docs/vaultwarden](docs/vaultwarden) | Wachtwoordbeheer: installatie, gebruik en apps |
| [docs/tijd-en-dns.md](docs/tijd-en-dns.md) | Waar servers hun tijd en DNS vandaan halen |
| [docs/problemen-en-oplossingen.md](docs/problemen-en-oplossingen.md) | Wat er misging tijdens het bouwen, en hoe we het oplosten |
| [configs](configs) | Configuratiebestanden, zonder wachtwoorden |
| [apps/haccp](apps/haccp) | De HACCP-app: onze eigen app voor Kernvers |

## Stand van de bouw

| Onderdeel | Server | Status |
|---|---|---|
| Proxmox-cluster ITCluster (3 nodes, Ceph, HA) | pve001 t/m pve003 | Draait |
| AD DS en DNS, domein `intern.kernvers.nl` | hk-dc01, hk-dc02 | Draait |
| AD CS, CA `Kernvers-CA` | hk-ca01 | Draait |
| OU's, groepen en GPO's | hk-dc01 | Draait, zie [docs/OU](docs/OU) |
| Fileserver met share `\\hk-fs01\Kernvers` | hk-fs01 | Draait |
| Vaultwarden (wachtwoordbeheer) | hk-vault01 | Draait |
| pim+ | hk-pim01 | VM draait, nog documenteren |
| Veeam (back-up) | hk-Veaam01 | VM draait, nog documenteren |
| FortiGate, FortiSwitch en FortiAP | flightcase 1 | Nog documenteren |
| FortiAuthenticator, FortiPAM, FortiAnalyzer, FortiDeceptor, FortiGuard | | Wacht op licenties |
| Winkel: netwerk, kassa en winkel-pc | | Nog niet gebouwd |
| ERP, kassa en voorraad (Odoo) | hk-erp01 | Gepland, zie [hk-erp01](docs/servers/hk-erp01.md) |
| Training (Moodle) | hk-lms01 | Gepland, zie [hk-lms01](docs/servers/hk-lms01.md) |
| HACCP-app (eigen app) | hk-haccp01 | Draait, inloggen met Entra ID. Zie [hk-haccp01](docs/servers/hk-haccp01.md) |
| Logserver | hk-log01 | Voorstel, zie [hk-log01](docs/servers/hk-log01.md) |
| Zammad, FreePBX | | Nog documenteren |
| FUXA en OpenPLC (fabriek) | | Nog documenteren |

## Afspraken voor deze repo

- **Deze repo is openbaar.** Zet er dus nooit wachtwoorden, tokens, sleutels, certificaten of hashes in. Gebruik `<...>` als je naar een geheim verwijst. Wachtwoorden staan in Vaultwarden.
- Schrijf in het Nederlands, kort en concreet.
- Eén map per onderdeel. Configuratiebestanden komen in `configs/<server>`.
- Pas je iets aan? Zet de datum onderaan bij "Laatst bijgewerkt".

---
Laatst bijgewerkt: 15 december 2026
