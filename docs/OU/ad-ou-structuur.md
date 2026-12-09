# AD: OU- en groepsstructuur

Indeling van Active Directory voor Kernvers in de PoC.

| | |
|---|---|
| Domein | `intern.kernvers.nl` (NetBIOS: `INTERN`) |
| Domain controller | VM01 `hk-dc01`, 10.1.20.10, VLAN 20, node 1 |
| CA | VM02, 10.1.20.11, VLAN 20, node 1 |
| Script | [`scripts/ou-kernvers.ps1`](../scripts/ou-kernvers.ps1) |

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
   │  ├─ Afdelingen
   │  ├─ Rechten
   │  └─ Toepassingen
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
| Servers | Windows-servers (VM01, VM02, VM03, VM04) | – |
| Groepen\… | Alle groepen, zie hieronder | – |
| Beheer\Beheeraccounts | `adm-`accounts van ICT | – |
| Beheer\Serviceaccounts | `svc-`accounts voor koppelingen | – |
| Uitgeschakeld | Accounts van vertrokken medewerkers | FR37 |

## Groepen

Rechten gaan nooit direct naar een gebruiker, maar altijd via groepen:

```
gebruiker → GG-groep (afdeling) → DL-groep (recht) → map of dienst
```

### Afdelingen (`Groepen\Afdelingen`)

| Groep | Leden |
|---|---|
| GG-Directie, GG-Finance, GG-HR, GG-ICT, GG-Kwaliteit, GG-Planning, GG-RnD, GG-Receptie | Medewerkers van die afdeling |
| GG-Winkelmanagers, GG-Winkelmedewerkers | Winkelpersoneel |
| GG-Distributiecentrum | Personeel van het DC |
| GG-Receptpartners, GG-Leveranciers | Externen |
| GG-Alle-Medewerkers | Alle interne afdelingsgroepen |

### Rechten op de fileserver (`Groepen\Rechten`)

Fileserver: VM03, 10.1.20.20. De mappen staan op schijf D:.

| Groep | Map | Recht | Leden | Eis |
|---|---|---|---|---|
| DL-Recepten-Wijzigen | Recepten | Wijzigen | GG-RnD | FR14 |
| DL-Recepten-Lezen | Recepten | Lezen | GG-Kwaliteit, GG-Directie | FR14 |
| DL-Recepten-Extern | Recepten-Extern | Wijzigen | GG-Receptpartners, GG-RnD | FR38 |
| DL-HR-Wijzigen | HR | Wijzigen | GG-HR | FR18 |
| DL-Finance-Wijzigen | Finance | Wijzigen | GG-Finance | FR13 |
| DL-Algemeen-Wijzigen | Algemeen | Wijzigen | GG-Alle-Medewerkers | – |

### Toepassingen (`Groepen\Toepassingen`)

| Groep | Waarvoor | Eis |
|---|---|---|
| GG-VPN-Thuiswerkers | VPN met FortiToken | FR16 |
| GG-FortiPAM-Goedkeurders | Toegang van monteurs goedkeuren | FR05 |
| GG-Zammad-Agents | Tickets behandelen in Zammad | FR21 |
| GG-Piket | Meldingen buiten kantoortijd | FR20 |

### Beheer

| Groep | Leden | Waarvoor |
|---|---|---|
| Domain Admins | Maximaal 2 `adm-`accounts | Alleen domeinbeheer |
| GG-Beheer-Servers | `adm-`accounts van ICT | Lokale beheerder op servers |
| GG-Beheer-Werkplekken | `adm-`accounts van ICT | Lokale beheerder op laptops en pc's |
| GG-Helpdesk | ICT 1e lijn | Wachtwoorden resetten in `Gebruikers` |

## Afspraken

- **Namen:** gebruikers `voornaam.achternaam`, beheerders `adm-voornaam`, koppelingen `svc-toepassing`.
- **Groepen:** `GG-` voor afdelingen en rollen, `DL-` voor rechten op een map of dienst.
- **Twee accounts voor ICT:** een gewoon account voor mail en internet, een `adm-`account alleen voor beheer.
- **Vertrek of andere functie:** account dezelfde dag uitzetten en naar `Uitgeschakeld` verplaatsen (FR37).
- **GPO's:** 802.1X en het automatisch uitdelen van certificaten koppelen we aan `Kernvers\Computers`, niet aan het hele domein.
- **Nieuwe winkel:** medewerkers komen in de bestaande OU `Winkels`. De structuur blijft gelijk (FR27).
- **Beveiliging tegen verwijderen:** staat in de PoC uit, zodat we opnieuw kunnen beginnen. Bij Kernvers zelf staat die aan.

## Testaccounts voor de demo

| Account | Groep | Test |
|---|---|---|
| `test.rnd` | GG-RnD | Recepten lezen en wijzigen (FR14) |
| `test.kwaliteit` | GG-Kwaliteit | Recepten alleen lezen (FR14) |
| `test.hr` | GG-HR | Alleen HR in de HR-map (FR18) |
| `test.extern` | GG-Receptpartners | Alleen de map Recepten-Extern (FR38) |
| `test.thuis` | GG-VPN-Thuiswerkers | VPN met FortiToken (FR16) |

## Script draaien

Op de DC, als domeinbeheerder:

```powershell
.\scripts\ou-kernvers.ps1
```

Beveiliging op bestaande OU's uitzetten:

```powershell
Get-ADOrganizationalUnit -Filter * -SearchBase "OU=Kernvers,DC=intern,DC=kernvers,DC=nl" | Set-ADObject -ProtectedFromAccidentalDeletion $false
```
