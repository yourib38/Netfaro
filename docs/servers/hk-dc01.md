# hk-dc01 – domeincontroller

Domeincontroller van Kernvers: AD DS en DNS voor het domein `intern.kernvers.nl`. De DC is ook de tijdserver voor het domein.

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 101 / pve001 (in HA) |
| Besturingssysteem | Windows Server 2025 (evaluatieversie) |
| CPU / geheugen / schijf | 4 vCPU (2 sockets × 2 cores) / 6 GB / 100 GB op `ceph-vm` |
| Firmware | UEFI (OVMF), machine q35 |
| Netwerk | `vmbr0`, VLAN Tag 20, kaart Intel E1000 |

Een HA-regel houdt hk-dc01 en hk-dc02 altijd op verschillende nodes (zie [hk-dc02](hk-dc02.md)).

## Netwerkinstellingen (IPv4)

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.10 |
| Subnetmasker | 255.255.255.0 |
| Gateway | 10.1.20.1 |
| DNS-server voorkeur | 10.1.20.10 |
| DNS-server alternatief | 127.0.0.1 |

Zet geen externe DNS-server (zoals 9.9.9.9) in de netwerkkaart van de DC. Externe namen gaan via de forwarders.

## Rollen

- AD DS, nieuw forest `intern.kernvers.nl`.
- DNS, met de zone `intern.kernvers.nl`.

## DNS-records die we met de hand hebben gemaakt

| Naam | IP-adres |
|---|---|
| hk-vault01 | 10.1.20.50 |

Nieuw record: `dnsmgmt.msc` → Forward Lookup Zones → `intern.kernvers.nl` → rechtsklik → New Host.

## Forwarders (externe namen)

`dnsmgmt.msc` → rechtsklik op HK-DC01 → Properties → Forwarders: `9.9.9.9` en `149.112.112.112`.

## Tijd

De DC haalt zijn tijd bij de FortiGate. Andere computers in het domein halen hun tijd vanzelf bij de DC.

```
w32tm /config /manualpeerlist:10.1.20.1 /syncfromflags:manual /reliable:yes /update
net stop w32time
net start w32time
w32tm /resync
w32tm /query /source
```

## Nog doen

- [ ] Controleren op de DC zelf (hk-dc01 was vergrendeld): de NetBIOS-naam (`echo %USERDOMAIN%`), de forwarders (`Get-DnsServerForwarder`) en de tijdbron (`w32tm /query /source`).
- [ ] De tijdzone op Nederland zetten. Het inlogscherm toont Amerikaanse tijd (03:36 terwijl het 12:36 was). De klok zelf loopt goed, alleen de tijdzone staat verkeerd:
```
tzutil /s "W. Europe Standard Time"
```

---
Laatst bijgewerkt: 10 december 2026
