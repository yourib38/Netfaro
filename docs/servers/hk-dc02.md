# hk-dc02 – tweede domeincontroller

Tweede domeincontroller van `intern.kernvers.nl`. Valt hk-dc01 uit, dan blijven inloggen en DNS gewoon werken.

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 125 / pve002 (in HA) |
| Besturingssysteem | Windows Server 2025 (evaluatieversie) |
| CPU / geheugen / schijf | 4 vCPU (2 sockets × 2 cores) / 6 GB / 125 GB op `ceph-vm` |
| Firmware | UEFI (OVMF) |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| IP-adres | 10.1.20.12/24, gateway 10.1.20.1 |

## Rollen

- AD DS: extra domeincontroller in het bestaande domein `intern.kernvers.nl` (geen kloon van hk-dc01, nieuw geïnstalleerd).
- DNS: de zone `intern.kernvers.nl` komt via AD mee.

## Nooit samen met hk-dc01 op één node

In Proxmox staat een HA-regel die hk-dc01 en hk-dc02 uit elkaar houdt:

| Regel | Soort | VM's | Instelling |
|---|---|---|---|
| `ha-rule-735bcc26-465d` | Resource Affinity | vm:101, vm:125 | Keep Separate |

Zo valt bij het uitvallen van één node nooit het hele domein weg.

## Controleren

```
Get-ADDomainController -Filter * | ft Name,IPv4Address
repadmin /replsummary
```

Je moet hk-dc01 en hk-dc02 zien, en bij fails `0`.

---
Laatst bijgewerkt: 10 december 2026
