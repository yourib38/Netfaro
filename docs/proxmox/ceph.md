# Ceph

Ceph verdeelt de schijven van de drie nodes over één gedeelde opslag. Elk blok staat drie keer opgeslagen, op drie verschillende nodes.

## Zo is het ingesteld

| Instelling | Waarde |
|---|---|
| Versie | Tentacle (20.2), repository No-Subscription |
| Public network | 10.10.10.0/24 (eigen 10G-switch) |
| Cluster network | Hetzelfde als het public network |
| Monitors | pve001 (10.10.10.11), pve002 (.12), pve003 (.13), alle drie in quorum |
| Managers | pve001, pve002 en pve003 (één actief, de rest stand-by) |
| Metadata servers | pve001, pve002 en pve003 (één actief, de rest stand-by) |

## OSD's

Twee SSD's van 2 TB per node, dus zes OSD's.

| Node | OSD's |
|---|---|
| pve001 | osd.0, osd.1 |
| pve002 | osd.2, osd.3 |
| pve003 | osd.4, osd.5 |

- Ruwe ruimte: 12 TB (11 TiB). Omdat alles drie keer wordt opgeslagen, is er ongeveer 3,7 TB bruikbaar.
- In gebruik op 16 december 2026: 408 GB aan gegevens, en daarvoor 1,1 TB ruwe ruimte (9%).

## Pools

| Pool | Size / min. size | PG's | Waarvoor |
|---|---|---|---|
| `ceph-vm` | 3 / 2 | 32 (autoscale aan) | Schijven van de VM's (storage `ceph-vm`) |
| `cephfs_data` | 3 / 2 | 32 (autoscale aan) | Bestanden van CephFS (ISO's) |
| `cephfs_metadata` | 3 / 2 | 32 (autoscale aan) | Metadata van CephFS |
| `.mgr` | 3 / 2 | 1 | Intern voor Ceph |

## Zo is het opgebouwd

1. Per node: Ceph → Install Ceph → Tentacle → No-Subscription.
2. Op pve001 de configuratie: public network 10.1.30.11/24, cluster network gelijk, replicas 3, minimum 2. Op 11 december is dat verhuisd naar 10.10.10.0/24, zie hieronder.
3. Ceph → Monitor: een monitor en een manager op pve002 en pve003 erbij.
4. Per node: Ceph → OSD → Create: OSD op beide SSD's van 2 TB, met DB/WAL op dezelfde schijf.
5. Ceph → Pools → Create: `ceph-vm`, size 3, min. size 2, Add as Storage aan.
6. Ceph → CephFS: op elke node een Metadata Server, daarna Create CephFS `cephfs` met Add as Storage aan.
7. Datacenter → Storage → `cephfs` → Content: ISO image en Container template.

## Overgezet naar het 10G-netwerk (11 december 2026)

Eerst liep Ceph over dezelfde link van 1 Gbit/s als het beheer en corosync. Nu heeft Ceph een eigen netwerk over de poorten van 10 Gbit/s.

1. Per node: System → Network → de 10G-poort (pve001 `nic0`, pve002 `nic1`, pve003 `nic0`) → IPv4 `10.10.10.11/24` (.12, .13), Autostart aan, geen gateway. Daarna **Apply Configuration**. Zonder die klik blijft de wijziging op "Pending".
2. Testen: vanaf elke node de andere twee pingen op `10.10.10.x`.
3. In `/etc/pve/ceph.conf`: `public_network` en `cluster_network` op `10.10.10.0/24`.
4. Per node de OSD's herstarten, één node tegelijk. Wacht tot `ceph -s` alles `active+clean` geeft voordat je naar de volgende gaat.
5. De monitors één voor één verwijderen en opnieuw aanmaken (Ceph → Monitor → Destroy, daarna Create). Ze krijgen dan een adres op `10.10.10.x`.
6. Managers en metadataservers herstarten.

Resultaat: `HEALTH_OK`, `mon_host = 10.10.10.11 10.10.10.12 10.10.10.13`. Een test met `rados bench` op de pool `ceph-vm` gaf ongeveer 790 MB/s. Over 1 Gbit/s kan dat hooguit ongeveer 115 MB/s.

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
- Ceph heeft een eigen 10G-netwerk. Corosync loopt nog over de link van 1 Gbit/s. Valt de 10G-switch uit, dan staat Ceph stil, ook al is het cluster zelf nog in orde.
- Oude gegevens op een schijf (LVM van een vorige installatie of een oude OSD) moet je eerst weghalen. Zie [problemen en oplossingen](../problemen-en-oplossingen.md).

---
Laatst bijgewerkt: 16 december 2026
