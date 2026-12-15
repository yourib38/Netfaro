# Proxmox: gebruikers en rechten

Iedereen logt in op Proxmox met een eigen account. `root` gebruiken we alleen voor beheer van het cluster zelf.

## Waarom zo

- **Je ziet wie wat deed.** Bij Tasks en in de logs staat de naam van wie een actie deed. Met één gedeeld `root`-account kan dat niet.
- **Niet meer rechten dan nodig.** In het dagelijks werk zijn we bezig met VM's. Een verkeerde klik of een gestolen wachtwoord kan dan het cluster, Ceph of het netwerk niet stukmaken.
- **Rechten op de groep, niet per persoon.** Komt er iemand bij, dan zet je hem alleen in de groep `beheerders`. Gaat iemand weg, dan haal je hem eruit.
- **`root` blijft voor het zware werk.** Het wachtwoord van `root` staat in Vaultwarden.

## Realms

| Realm | Wat | Voor wie |
|---|---|---|
| Proxmox VE authentication server (`pve`) | Account bestaat alleen in Proxmox. Aanmaken en beheren via de webpagina. | Teamleden |
| Linux PAM standard authentication (`pam`) | Linux-gebruiker op de node. Kan ook via SSH inloggen. | `root` en `backup-Proxmox` (Veeam) |

## Groep `beheerders`

| Path | Rol | Waarvoor |
|---|---|---|
| `/` | PVEVMAdmin | VM's maken, aanpassen, starten, migreren, snapshots en back-ups |
| `/storage` | PVEDatastoreUser | Schijven op `ceph-vm` zetten, een ISO kiezen en back-ups opslaan |
| `/sdn/zones/localnetwork` | PVESDNUser | Netwerkkaarten aan `vmbr0` hangen, met een VLAN-tag |
| `/` | PVEAuditor (optioneel) | Kijken naar nodes, opslag en taken |

Alleen PVEVMAdmin is niet genoeg: die rol mag niets met opslag en netwerk. Dan kun je geen schijf aanmaken en geen netwerkkaart toevoegen.

### Wat bij `root` blijft

- Cluster, Ceph, HA, netwerk en firewall van de nodes
- Updates
- Gebruikers en rechten
- ISO's uploaden

## Accounts

| Account | Realm | Rechten | Waarvoor |
|---|---|---|---|
| `root` | pam | Alles | Clusterbeheer, alleen als het nodig is |
| `adm-voornaam` | pve | Groep `beheerders` | Dagelijks werk aan VM's |
| `backup-Proxmox` | pam | Administrator op `/` | Veeam, zie [Veeam](../veeam/README.md) |

## Gebruiker aanmaken

1. Ga naar **Datacenter → Permissions → Users → Add**.
   - User name: `adm-voornaam`
   - Realm: *Proxmox VE authentication server*
   - Password: zet het in Vaultwarden
   - Group: `beheerders`
   - Expire: *never*, Enabled aan
2. Log uit en log in met het nieuwe account. Kies bij Realm *Proxmox VE authentication server*.
3. Optioneel: zet 2FA aan via **Datacenter → Permissions → Two Factor → Add → TOTP**.

Testen of de rechten kloppen: maak met het nieuwe account een test-VM met een schijf op `ceph-vm` en een netwerkkaart op `vmbr0` met een VLAN-tag. Lukt dat, dan zijn de rechten compleet.

## Inloggen lukt niet (401)

- Bij Realm staat nog *Linux PAM*. Kies *Proxmox VE authentication server*.
- De gebruikersnaam is ingevuld met `@pve` erachter. Typ alleen de naam.
- De gebruiker staat als `@pam` in de lijst. Verwijder hem en maak hem opnieuw aan met realm `pve`.
- Het account staat uit of is verlopen. Kijk bij Edit naar *Enabled* en *Expire*.
- De reden staat in **pve001 → System → Syslog**. Zoek op `authentication failure`.

---
Laatst bijgewerkt: 15 december 2026
