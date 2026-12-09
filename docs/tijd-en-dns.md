# Tijd en DNS

## Tijd

Klopt de tijd niet, dan werken MFA-codes en inloggen op het domein niet. Tijdservers op internet werken niet in de testopstelling: UDP 123 komt niet naar buiten. Daarom loopt de tijd via de FortiGate.

### Servers in VLAN 20

```
FortiGate (10.1.20.1)  ──▶  hk-dc01 (10.1.20.10)  ──▶  computers in het domein
                                                 ──▶  hk-vault01
```

- **FortiGate:** System → Settings → Setup device as local NTP server aan, luistert op de VLAN 20-interface. De FortiGate zelf synchroniseert met FortiGuard.
- **hk-dc01:** haalt zijn tijd bij 10.1.20.1 (zie [hk-dc01](servers/hk-dc01.md)).
- **Computers in het domein:** halen hun tijd vanzelf bij de DC.
- **hk-vault01:** `NTP=10.1.20.10` in `/etc/systemd/timesyncd.conf`.

### Proxmox-nodes

Zo staat het nu (9 december 2026):

| Node | Tijdbron |
|---|---|
| pve001 | Eigen klok (stratum 10). De internet-pool `2.debian.pool.ntp.org` is niet bereikbaar. |
| pve002 | pve001 (10.1.30.11) |
| pve003 | pve001 (10.1.30.11) |

De nodes lopen dus gelijk met elkaar, en dat is voor het cluster en Ceph het belangrijkste. Maar pve001 krijgt zelf geen tijd van buiten, dus de klok kan langzaam gaan afwijken.

### Windows-VM's

Windows-VM's van de Engelse ISO staan standaard op Amerikaanse tijd (Pacific). Zet ze op Nederland:

```
tzutil /s "W. Europe Standard Time"
```

## DNS

```
servers in VLAN 20  ──▶  hk-dc01 (10.1.20.10)  ──▶  forwarders 9.9.9.9 / 149.112.112.112
```

- hk-dc01 is de DNS-server voor `intern.kernvers.nl`. Namen van buiten stuurt hij door naar de forwarders.
- Servers in VLAN 20 gebruiken 10.1.20.10 als DNS-server.
- De Proxmox-nodes gebruiken 8.8.8.8.
- Laptops in VLAN 30 (bijvoorbeeld 10.1.30.103 via wifi) krijgen via DHCP niet 10.1.20.10 als DNS-server. Daarom vinden ze `hk-vault01.intern.kernvers.nl` niet vanzelf, en is er een regel in het hosts-bestand nodig (zie [Vaultwarden gebruiken](vaultwarden/gebruik.md#apparaten-buiten-het-domein)).

## Nog doen

- [ ] FortiGate: Setup device as local NTP server ook op de VLAN 30-interface aanzetten.
- [ ] pve001: in `/etc/chrony/chrony.conf` de regel `pool 2.debian.pool.ntp.org iburst` vervangen door `server 10.1.30.1 iburst`, daarna `systemctl restart chrony`. pve002 en pve003 volgen pve001 al.
- [ ] FortiGate: bij DHCP van VLAN 30 (en de andere VLAN's met laptops) 10.1.20.10 als DNS-server meegeven. Dan is het hosts-bestand niet meer nodig.

---
Laatst bijgewerkt: 9 december 2026
