# Ceph

Ceph verdeelt de schijven van de drie nodes over één gedeelde opslag. Elk blok staat drie keer opgeslagen, op drie verschillende nodes.

## Zo is het ingesteld

| Instelling | Waarde |
|---|---|
| Versie | Tentacle (20.2), repository No-Subscription |
| Public network | 10.1.30.0/24 (VLAN 30) |
| Cluster network | Hetzelfde als het public network (over de poort van 1 Gbit/s) |
| Monitors | pve001, pve002, pve003 (alle drie in quorum) |
| Managers | pve001, pve002 en pve003 (één actief, de rest stand-by) |
| Metadata servers | pve001, pve002 en pve003 (één actief, de rest stand-by) |

## OSD's

Twee SSD's van 2 TB per node, dus zes OSD's.

| Node | OSD's |
|---|---|
| pve001 | osd.0, osd.1 |
| pve002 | osd.2, osd.3 |
| pve003 | osd.4, osd.5 |

- Ruwe ruimte: 11 TiB. Omdat alles drie keer wordt opgeslagen, is er ongeveer 3,7 TiB bruikbaar.
- In gebruik op 10 december 2026: de pool `ceph-vm` is voor ongeveer 3% gevuld.

## Pools

| Pool | Size / min. size | PG's | Waarvoor |
|---|---|---|---|
| `ceph-vm` | 3 / 2 | 32 (autoscale aan) | Schijven van de VM's (storage `ceph-vm`) |
| `cephfs_data` | 3 / 2 | 32 (autoscale aan) | Bestanden van CephFS (ISO's) |
| `cephfs_metadata` | 3 / 2 | 32 (autoscale aan) | Metadata van CephFS |
| `.mgr` | 3 / 2 | 1 | Intern voor Ceph |

## Zo is het opgebouwd

1. Per node: Ceph → Install Ceph → Tentacle → No-Subscription.
2. Op pve001 de configuratie: public network 10.1.30.11/24, cluster network gelijk, replicas 3, minimum 2.
3. Ceph → Monitor: een monitor en een manager op pve002 en pve003 erbij.
4. Per node: Ceph → OSD → Create: OSD op beide SSD's van 2 TB, met DB/WAL op dezelfde schijf.
5. Ceph → Pools → Create: `ceph-vm`, size 3, min. size 2, Add as Storage aan.
6. Ceph → CephFS: op elke node een Metadata Server, daarna Create CephFS `cephfs` met Add as Storage aan.
7. Datacenter → Storage → `cephfs` → Content: ISO image en Container template.

## Controleren

```
ceph -s
ceph osd tree
ceph df
```

Goed is: `HEALTH_OK`, 3 monitors, 6 OSD's `up` en `in`.

## Goed om te weten

- Valt één node uit, dan geeft Ceph `HEALTH_WARN`, maar alles blijft werken. Vallen er twee uit, dan staat alles stil.
- Blijf onder de 80% gebruik. Daarboven wordt Ceph traag en gaat hij waarschuwen.
- Ceph en het clusterverkeer delen dezelfde link van 1 Gbit/s. Verplaats daarom niet veel schijven tegelijk, anders kan HA een node herstarten.
- Oude gegevens op een schijf (LVM van een vorige installatie of een oude OSD) moet je eerst weghalen. Zie [problemen en oplossingen](../problemen-en-oplossingen.md).

---
Laatst bijgewerkt: 10 december 2026
