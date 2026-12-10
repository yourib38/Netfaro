# Onderhoud en VM's aanmaken

## Een nieuwe VM aanmaken

| Tabblad | Instelling |
|---|---|
| General | VM-ID = 100 + VM-nummer, naam volgens [de afspraken](../ontwerp/namen.md), Add to HA aan |
| OS | ISO van storage `cephfs` |
| System | Qemu Agent aan |
| Disks | Storage `ceph-vm`, Discard aan |
| Network | Bridge `vmbr0`, VLAN Tag van het juiste VLAN, Model VirtIO |

Daarna:

- Haal na de installatie de ISO uit de cd-speler (Hardware → CD/DVD Drive → Do not use any media). Een ISO in de cd-speler kan migratie tegenhouden.
- Windows Server sluit niet af op de knop Shutdown van Proxmox zolang de Qemu Agent niet werkt: Windows negeert dan het ACPI-signaal. Installeer daarom altijd `virtio-win-guest-tools.exe` en zet bij Options de QEMU Guest Agent aan. De agent werkt pas na een volledige stop en start van de VM (afsluiten in Windows, HA start hem daarna vanzelf).
- Maak een VM uit een template altijd als **full clone**. Veeam kan geen back-up maken van linked clones.
- Zet de VM in de HA-regel van de node waar hij hoort ([HA](ha.md)).
- Windows-VM's: installeer `virtio-win-guest-tools.exe` van de ISO `virtio-win.iso`. Zet de tijdzone op Nederland, want de Engelse ISO staat op Amerikaanse tijd:
```
tzutil /s "W. Europe Standard Time"
```
- Linux-VM's: installeer `qemu-guest-agent`. Wil je kunnen plakken in de console? Zet dan een seriële console aan (zie [hk-vault01](../servers/hk-vault01.md)).

## Onderhoud aan één node

1. Voer op een node uit:
```
ceph osd set noout
```
2. Ga naar Datacenter → HA, selecteer bij Status de regel `lrm` van de node → Node Maintenance → Enable. Wacht tot de VM's weg zijn.
3. Doe het onderhoud.
4. Zet Node Maintenance weer uit en voer dit uit:
```
ceph osd unset noout
```

## Alles uitzetten (aan het eind van de dag)

1. Datacenter → HA → Disarm HA → kies **Ignore**.
2. Voer `ceph osd set noout` uit.
3. Sluit de VM's af (Bulk Actions → Bulk Shutdown) en daarna de nodes.

## Alles weer aanzetten

1. Zet alle drie de nodes aan.
2. Wacht tot het quorum OK is (`pvecm status`) en `ceph -s` geen fouten meer geeft.
3. Voer `ceph osd unset noout` uit.
4. Klik op Datacenter → HA → Arm HA.

---
Laatst bijgewerkt: 10 december 2026
