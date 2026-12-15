# Veeam Backup & Replication

Veeam maakt de back-ups van de VM's op het IT-cluster. Kernvers koos op 3 december voor Veeam Data Platform Foundation. In de PoC draait Veeam als VM's op het cluster. Bij Kernvers zelf komt er een eigen back-upserver (TO 11.6).

## Onderdelen

| Naam | VM-ID | Node | IP-adres | Wat |
|---|---|---|---|---|
| hk-Veaam01 | 122 | pve002 | 10.1.40.10 | Veeam B&R 13.2.0.193 op Windows. Beheer via `https://localhost` op de VM. |
| hk-repo01 | 123 | pve003 | 10.1.40.11 | Hardened Repository: Ubuntu met een XFS-volume |
| hk-worker01 | 100 | pve001 | 10.1.40.21 | Worker voor pve001 |
| hk-worker03 | 105 | pve003 | 10.1.40.23 | Worker voor pve003 |

Alles staat in VLAN 40 (Back-up). Daardoor is er tussen deze VM's geen firewallregel nodig.

We gebruiken de Community Edition. Die is gratis, maar werkt met maximaal 10 workloads.

## Koppeling met Proxmox

- Het cluster is toegevoegd als **Proxmox VE Cluster or Host**, via pve001 (`10.1.30.11`).
- Account: `backup-Proxmox` (realm `pam`):
  - Een Linux-gebruiker op pve001.
  - In Proxmox heeft hij de rol **Administrator** op `/`.
  - In Veeam staat *Elevate account privileges automatically* aan.
- **Sudo-regels:** het blok *13.2.x → Proxmox VE Cluster or Host* uit [Veeam KB4701](https://www.veeam.com/kb4701), met `veeamdep` vervangen door `backup-Proxmox`. Ze staan in `/etc/sudoers.d/backup-Proxmox` op pve001. Ze zijn alleen nodig bij het toevoegen en bij een update van Veeam. Haal het bestand daarna weg.
- Veeam zet op elke node een eigen service neer: `veeam-pve-service`, op TCP 18545.
- **Snapshot Storage:** die wordt alleen gebruikt als een opslag zelf geen snapshots kan maken. Ceph kan dat wel.

## Workers

Een worker is een kleine Linux-VM die de schijven van de VM's leest en de gegevens naar de repository stuurt. Veeam zet hem alleen aan tijdens een back-up. Veeam raadt één worker per node aan. Zonder worker op een node leent Veeam er een van een andere node, en dan gaat het trager.

| Instelling | Waarde |
|---|---|
| Netwerk | `vmbr0`, VLAN 40, één netwerkkaart |
| IP-adres | vast: `10.1.40.21` t/m `.23`, gateway `10.1.40.1` |
| DNS | `10.1.20.10` |
| Opslag | `ceph-vm` |

## Repositories

| Naam | Waar | Grootte | Niet te wissen | Gebruik |
|---|---|---|---|---|
| Backup-Repo-MAIN | Schijf B: op hk-Veaam01 | 750 GB | Nee | Eerste repository |
| Hardened Repository | hk-repo01, `/BackupHardendNetfaro` | ca. 410 GB | Ja | De back-upjob |

### hk-repo01

- **Schijf:** een apart LVM-volume (`ubuntu-vg/backup`) met XFS, `-b size=4096 -m reflink=1,crc=1`, gemount via `/etc/fstab`. Gebruik niet `sda3`: daar staat Ubuntu zelf op.
- **Rechten op de map:** eigenaar is `netfaro`, met rechten `700`.
- **Toegevoegd met eenmalige inloggegevens.** Veeam bewaart het wachtwoord dus niet.
- **Na het toevoegen** is de gebruiker uit sudo gehaald en SSH uitgezet. Beheer gaat via de console van Proxmox.
- **Fast Clone op XFS** staat aan.
- **Niet te wissen:** gewone back-ups minstens 7 dagen, GFS-back-ups hun hele bewaartijd.
- **Tijd:** komt van de FortiGate (`10.1.40.1`). Dat is belangrijk, want het niet-wissen werkt op tijd.

## Back-upjob IT-cluster

| Instelling | Waarde | Waarom |
|---|---|---|
| VM's | Alle IT-VM's, behalve hk-Veaam01, hk-repo01 en de workers | Geen back-up van de back-up |
| Storage | Hardened Repository | Back-ups zijn niet te wissen |
| Bewaren | 30 dagen | TO 16.2 |
| GFS | Wekelijks 12 weken (maandag), maandelijks 12 maanden (eerste maandag) | TO 16.2 |
| Guest Processing | Application-aware voor de DC's, met `INTERN\svc-veeam` | De AD-database is consistent in de back-up |
| Schema | Ma t/m vr om 10:30, 3 nieuwe pogingen met 10 min ertussen | De servers staan alleen aan tijdens de les. 10:30 is elke dag pauze. |
| Active full | Uit | Leest alles opnieuw uit Ceph, en dat is zware belasting |
| Synthetic full | Maandag | De volledige back-up wordt gebouwd uit wat al in de repository staat |
| Health check | Woensdag, na de back-up | Controleert of de back-ups goed terug te zetten zijn (TO) |

De kopie naar de PBS van school draait apart, vanuit Proxmox, op ma, wo en do om 12:30. Zo maken Veeam en PBS nooit tegelijk snapshots. Zet de servers niet uit terwijl er een back-up draait.

## Accounts

| Account | Waar | Rechten | Waarvoor |
|---|---|---|---|
| `backup-Proxmox` | Proxmox (`pam`) | Administrator op `/`, tijdelijk sudo | Cluster koppelen |
| `INTERN\svc-veeam` | AD, OU `Beheer\Serviceaccounts` | Lid van *Administrators* (Builtin), geen Domain Admin. Mag niet lokaal of via RDP inloggen. | Application-aware back-up van de DC's |
| `netfaro` | hk-repo01 (lokaal) | Eigenaar van `/BackupHardendNetfaro` | Hardened Repository |

Alle wachtwoorden staan in Vaultwarden.

## Firewall (FortiGate)

| Regel | Van | Naar | Poorten | Waarvoor |
|---|---|---|---|---|
| F06 | HK-Veeam, Veeam-workers (IT-Backup) | IT-nodes (VLAN 30) | 8006, 22, 18545 | Proxmox-API, SSH en de Veeam-service op de nodes |
| F27-Veeam-DC | HK-Veeam, Veeam-workers (IT-Backup) | DC's (IT-Servers) | DNS, 135, 445, 49152–65535 | DNS en de back-up van de DC's |
| TEMP-Veeam-Internet | HK-Veeam, Veeam-workers (IT-Backup) | wan1 | DNS, HTTP, HTTPS | Updates van Veeam (tijdelijk) |
| F20 | HQ-Veeam-Backup | OT-nodes | Veeam | Voor later: het OT-cluster |

De tijd komt van de FortiGate: *local NTP server* staat ook aan op de interface van VLAN 40.

## Waarom een Hardened Repository, als alles toch op Ceph staat?

Ceph en de Hardened Repository beschermen tegen verschillende dingen:

| | Ceph | Hardened Repository |
|---|---|---|
| Kapotte schijf of node | ✅ Alles staat 3 keer op verschillende nodes | – |
| Back-up per ongeluk gewist | ❌ Ceph wist het netjes op alle 3 de kopieën | ✅ Kan 7 dagen niet gewist worden |
| Ransomware of een hacker met het Veeam-wachtwoord | ❌ Versleutelde of gewiste data wordt ook 3 keer opgeslagen | ✅ Veeam zelf kan de back-ups niet wissen. Er is geen opgeslagen wachtwoord en SSH staat uit. |

Ceph beschermt dus tegen **hardware** die kapotgaat. De Hardened Repository beschermt tegen **mensen en ransomware** die back-ups willen wissen. Op schijf B: kan iedereen met beheerrechten de back-ups weggooien.

**De grens in de PoC:** hk-repo01 staat zelf ook op Ceph, in hetzelfde cluster. Wie in Proxmox VM's mag verwijderen, kan de hele VM weggooien, en bij brand of een kapot cluster ben je alles kwijt. Daarom:

- **Kopie buiten het cluster:** de PBS van school.
- **hk-repo01 afschermen:** geef de groep `beheerders` op `/vms/123` de rol *NoAccess*. Dan kan alleen `root` de VM weggooien.
- **Bij Kernvers zelf** komt een eigen fysieke back-upserver in ruimte B (TO 11.6), los van de servers die hij beschermt.

## Nog doen

- [ ] hk-worker01: de tweede netwerkkaart (`net0`, zonder VLAN-tag) weghalen.
- [ ] hk-worker03: opnieuw neerzetten met een vrij VM-ID. ID 105 hoort bij VM05 (w01-pc01).
- [ ] hk-worker02 neerzetten op pve002 (`10.1.40.22`).

---
Laatst bijgewerkt: 15 december 2026
