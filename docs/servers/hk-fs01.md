# hk-fs01 – fileserver

Fileserver van Kernvers. Hier staan de mappen van de afdelingen. Wie welke map ziet en mag wijzigen, regelen de `map-`groepen uit [AD: OU's en groepen](../OU/ad-ou-structuur.md).

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 103 / pve001 (in HA) |
| Besturingssysteem | Windows Server 2025 Standard (evaluatieversie) |
| CPU / geheugen | 4 vCPU (2 sockets × 2 cores) / 6 GB |
| Schijven | C: 100 GB (scsi0) en Z: 450 GB (scsi1), allebei op `ceph-vm` |
| Firmware | UEFI (OVMF), machine q35 |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Beeldscherm | Klembord via VNC aan (Display → Clipboard: VNC) |
| Qemu Agent | aan |
| Domein | lid van `intern.kernvers.nl`, in de OU `Kernvers\Servers` |

## Netwerkinstellingen (IPv4)

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.20 |
| Subnetmasker | 255.255.255.0 |
| Gateway | 10.1.20.1 |
| DNS-server voorkeur | 10.1.20.10 (hk-dc01) |
| DNS-server alternatief | 10.1.20.12 (hk-dc02) |
| DNS-achtervoegsel | `intern.kernvers.nl` |

## Share

| | |
|---|---|
| Share | `\\hk-fs01\Kernvers` |
| Map op de server | `Z:\Kernvers` |
| Access-based enumeration | Aan: je ziet alleen de mappen waar je in mag |
| Sharerechten | Authenticated Users wijzigen, Administrators volledig. De echte rechten regelt NTFS. |

De dataschijf heeft letter Z:. Zo spreken we het af: de dataschijf krijgt altijd de laatste letter.

## Mappen en rechten

| Map | Wijzigen | Alleen lezen | Eis |
|---|---|---|---|
| Recepten | map-recepten | map-recepten-lezen | FR14 |
| Recepten-Extern | map-recepten-extern | – | FR38 |
| HR | map-hr | – | FR18 |
| Finance | map-finance | – | FR13 |
| Algemeen | map-algemeen | – | – |

- `Z:\Kernvers` zelf: overerving uit. SYSTEM en Administrators hebben volledig beheer. Authenticated Users mogen alleen deze map openen, niet de mappen eronder.
- De mappen eronder erven dat over en krijgen daarnaast hun `map-`groep: wijzigen (M) of lezen (RX).
- Rechten gaan nooit naar personen, alleen naar `map-`groepen. Wie in welke `map-`groep zit, staat in [AD: OU's en groepen](../OU/ad-ou-structuur.md).

## Schijf S: en snelkoppeling voor gebruikers

GPO `kernvers-Schijf-S`, gekoppeld aan `Kernvers\Gebruikers`:

| Onderdeel | Instelling |
|---|---|
| User Configuration → Preferences → Windows Settings → Drive Maps | S: → `\\hk-fs01\Kernvers`, Action Update, Reconnect aan, label `Kernvers` |
| User Configuration → Preferences → Windows Settings → Shortcuts | `Kernvers bestanden` op het bureaublad → `\\hk-fs01\Kernvers` |

Een gebruiker ziet in S: alleen zijn eigen mappen. Het plan met een schijf per groep staat in [GPO's Kernvers](../OU/gpo-kernvers.md) (nummer 11), maar is nog niet gebouwd.

## Scripts

| Script | Wat het doet |
|---|---|
| [`fileserver.ps1`](../scripts/fileserver.ps1) | Maakt wat ontbreekt: OU's, `afd-` en `map-`groepen met leden, testaccounts, mappen, rechten en de share. Controleert daarna alles (OK of FOUT). Log: `C:\fileserver-log.txt` |
| [`fileserver-test.ps1`](../scripts/fileserver-test.ps1) | Logt onzichtbaar in als elk testaccount, kijkt welke mappen het ziet en waar het mag schrijven, en vergelijkt dat met de tabel hieronder. Log: `C:\fileserver-test-log.txt` |

Draaien op hk-fs01, ingelogd met een domeinbeheerder (niet `hk-fs01\Administrator`), in PowerShell als administrator:

```
$u = "https://raw.githubusercontent.com/yourib38/Netfaro/main/docs/scripts"
curl.exe -o C:\fileserver.ps1 "$u/fileserver.ps1"
curl.exe -o C:\fileserver-test.ps1 "$u/fileserver-test.ps1"
powershell -ExecutionPolicy Bypass -File C:\fileserver.ps1
powershell -ExecutionPolicy Bypass -File C:\fileserver-test.ps1
```

Je kunt de scripts vaker draaien. Wat al bestaat, slaat `fileserver.ps1` over.

## Testen

| Account | Ziet in `\\hk-fs01\Kernvers` | Mag schrijven in |
|---|---|---|
| test.hr | Algemeen, HR | Algemeen, HR |
| test.kwaliteit | Algemeen, Recepten | Algemeen |
| test.rnd | Algemeen, Recepten, Recepten-Extern | Algemeen, Recepten, Recepten-Extern |
| test.extern | Recepten-Extern | Recepten-Extern |

Met de hand testen op een computer in het domein: log in als testaccount en kijk in S:. Of op hk-fs01:

```
runas /user:test.hr@intern.kernvers.nl powershell
dir \\hk-fs01\Kernvers
```

---
Laatst bijgewerkt: 10 december 2026
