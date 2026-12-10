# AD: OU's en groepen

Indeling van Active Directory voor Kernvers in de PoC.

| | |
|---|---|
| Domein | `intern.kernvers.nl` (NetBIOS: `INTERN`) |
| Domain controllers | VM01 `hk-dc01` (10.1.20.10, pve001) en `hk-dc02` (10.1.20.12, pve002), VLAN 20 |
| CA | VM02 `hk-ca01`, 10.1.20.11, VLAN 20, pve001 |
| Fileserver | VM03 `hk-fs01`, 10.1.20.20, VLAN 20, pve001 |
| Scripts | [`ou-kernvers.ps1`](../scripts/ou-kernvers.ps1), [`groepen-kernvers.ps1`](../scripts/groepen-kernvers.ps1), [`gpo-kernvers.ps1`](../scripts/gpo-kernvers.ps1) |
| GPO's | [gpo-kernvers.md](gpo-kernvers.md) |

> De fabriek krijgt volgens het TO (5.6) een eigen domein. Die staat hier niet in.

## OU-structuur

```
intern.kernvers.nl
└─ Kernvers
   ├─ Gebruikers
   │  ├─ Hoofdkantoor
   │  │  ├─ Directie
   │  │  ├─ Finance
   │  │  ├─ HR
   │  │  ├─ ICT
   │  │  ├─ Kwaliteit en HACCP
   │  │  ├─ Planning en logistiek
   │  │  ├─ R&D
   │  │  └─ Receptie
   │  ├─ Winkels
   │  ├─ Distributiecentrum
   │  └─ Externen
   │     ├─ Receptpartners
   │     └─ Leveranciers
   ├─ Computers
   │  ├─ Laptops
   │  ├─ Vaste pc's
   │  └─ Winkel-pc's
   ├─ Servers
   ├─ Groepen
   │  ├─ Afdelingen      (afd-)
   │  ├─ Mappen          (map-)
   │  ├─ Toepassingen    (app-)
   │  └─ Beheer          (beheer-)
   ├─ Beheer
   │  ├─ Beheeraccounts
   │  └─ Serviceaccounts
   └─ Uitgeschakeld
```

| OU | Wat staat erin | Eis |
|---|---|---|
| Gebruikers\Hoofdkantoor\… | Medewerkers, per afdeling | FR15 |
| Gebruikers\Winkels | Winkelpersoneel van alle winkels | FR08, FR27 |
| Gebruikers\Distributiecentrum | Personeel van het DC | FR28 |
| Gebruikers\Externen\Receptpartners | Externe partijen die meewerken aan recepten | FR38 |
| Gebruikers\Externen\Leveranciers | Accounts van monteurs voor FortiPAM | FR05 |
| Computers\… | Laptops, vaste pc's en winkel-pc's | FR15, FR29 |
| Servers | Windows-servers (VM01 t/m VM04) | – |
| Groepen\… | Alle groepen, zie hieronder | – |
| Beheer\Beheeraccounts | `adm-`accounts van ICT | – |
| Beheer\Serviceaccounts | `svc-`accounts voor koppelingen | – |
| Uitgeschakeld | Accounts van vertrokken medewerkers | FR37 |

## Groepen

### Zo onthoud je ze

De naam van een groep begint met wat de groep regelt:

| Begint met | Betekent | Voorbeeld |
|---|---|---|
| `afd-` | Wie je bent: je afdeling | `afd-rnd` |
| `map-` | Bij welke map je mag. Zonder toevoeging is dat wijzigen, met `-lezen` alleen lezen | `map-recepten`, `map-recepten-lezen` |
| `app-` | Welke toepassing je mag gebruiken | `app-vpn` |
| `beheer-` | Wat een beheerder mag | `beheer-servers` |

Eén regel: **een gebruiker zet je alleen in een `afd-`groep**, en waar nodig in een `app-`groep. De `afd-`groep zit al in de juiste `map-`groepen. Rechten op een map geef je alleen aan een `map-`groep.

```
gebruiker → afd-groep → map-groep → map op de fileserver
```

### Afdelingen (`afd-`)

| Groep | Leden |
|---|---|
| afd-directie, afd-finance, afd-hr, afd-ict, afd-kwaliteit, afd-planning, afd-rnd, afd-receptie | Medewerkers van die afdeling |
| afd-winkels | Winkelpersoneel, en de groep afd-winkelmanagers |
| afd-winkelmanagers | Winkelmanagers |
| afd-distributiecentrum | Personeel van het DC |
| afd-receptpartners, afd-leveranciers | Externen |
| afd-iedereen | Alle interne afd-groepen, geen externen |

### Mappen op de fileserver (`map-`)

De mappen staan op VM03 (hk-fs01), schijf Z:, in `Z:\Kernvers`. Zie [hk-fs01](../servers/hk-fs01.md).

| Groep | Map | Recht | Leden | Eis |
|---|---|---|---|---|
| map-recepten | Recepten | Wijzigen | afd-rnd | FR14 |
| map-recepten-lezen | Recepten | Lezen | afd-kwaliteit, afd-directie | FR14 |
| map-recepten-extern | Recepten-Extern | Wijzigen | afd-rnd, afd-receptpartners | FR38 |
| map-hr | HR | Wijzigen | afd-hr | FR18 |
| map-finance | Finance | Wijzigen | afd-finance | FR13 |
| map-algemeen | Algemeen | Wijzigen | afd-iedereen | – |

### Toepassingen (`app-`)

| Groep | Waarvoor | Leden | Eis |
|---|---|---|---|
| app-vpn | Thuiswerken met VPN en FortiToken | Per persoon | FR16 |
| app-fortipam | Toegang van monteurs goedkeuren in FortiPAM | OT-beheerder, hoofd IT/OT | FR05 |
| app-zammad | Tickets behandelen in Zammad | afd-ict | FR21 |
| app-piket | Meldingen buiten kantoortijd | ICT'ers in het piketrooster | FR20 |

### Beheer (`beheer-`)

| Groep | Leden | Waarvoor |
|---|---|---|
| beheer-servers | `adm-`accounts van ICT | Lokale beheerder op servers |
| beheer-werkplekken | `adm-`accounts van ICT | Lokale beheerder op laptops en pc's |
| beheer-helpdesk | ICT 1e lijn | Wachtwoorden resetten in `Gebruikers` |
| Domain Admins | Maximaal 2 `adm-`accounts | Alleen domeinbeheer |

## Afspraken

- **Namen:** gebruikers `voornaam.achternaam`, beheerders `adm-voornaam`, koppelingen `svc-toepassing`. Groepen altijd in kleine letters met het voorvoegsel.
- **Twee accounts voor ICT:** een gewoon account voor mail en internet, een `adm-`account alleen voor beheer.
- **Vertrek of andere functie:** account dezelfde dag uitzetten, uit de groepen halen en naar `Uitgeschakeld` verplaatsen (FR37).
- **GPO's:** staan in [gpo-kernvers.md](gpo-kernvers.md). Automatisch certificaten ophalen hangt aan `Kernvers` en `Domain Controllers`, 802.1X aan `Kernvers\Computers`. Niets hangt aan het hele domein, behalve het wachtwoordbeleid in de Default Domain Policy.
- **Nieuwe winkel:** medewerkers komen in de OU `Winkels` en in `afd-winkels`. Er hoeft niets nieuws bij (FR27).
- **Beveiliging tegen verwijderen:** staat in de PoC uit, zodat we opnieuw kunnen beginnen. Bij Kernvers zelf staat die aan.

## Testaccounts voor de demo

| Account | Groep | Test |
|---|---|---|
| `test.rnd` | afd-rnd | Recepten lezen en wijzigen (FR14) |
| `test.kwaliteit` | afd-kwaliteit | Recepten alleen lezen (FR14) |
| `test.hr` | afd-hr | Alleen HR in de HR-map (FR18) |
| `test.extern` | afd-receptpartners | Alleen de map Recepten-Extern (FR38) |
| `test.thuis` | afd-finance + app-vpn | VPN met FortiToken (FR16) |

## Scripts draaien

Op de DC, als domeinbeheerder (PowerShell ISE als administrator), in deze volgorde:

```powershell
docs\scripts\ou-kernvers.ps1
docs\scripts\groepen-kernvers.ps1
docs\scripts\gpo-kernvers.ps1
```
Beveiliging op bestaande OU's uitzetten:

```powershell
Get-ADOrganizationalUnit -Filter * -SearchBase "OU=Kernvers,DC=intern,DC=kernvers,DC=nl" | Set-ADObject -ProtectedFromAccidentalDeletion $false
```

---
Laatst bijgewerkt: 10 december 2026
