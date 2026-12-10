# HA (hoge beschikbaarheid)

Valt een node uit, dan start Proxmox de VM's van die node na 2 à 3 minuten op een andere node.

## Zo staat het nu (10 december 2026)

| VM | Node | Request State |
|---|---|---|
| vm:101 (hk-dc01) | pve001 | started |
| vm:102 (hk-ca01) | pve001 | started |
| vm:103 (hk-fs01) | pve001 | started |
| vm:114 (hk-pim01) | pve003 | started |
| vm:122 (hk-Veaam01) | pve002 | started |
| vm:124 (hk-vault01) | pve003 | started |
| vm:125 (hk-dc02) | pve002 | started |

Max. Restart en Max. Relocate staan overal op de standaard (1).

### Regels

| Regel | Soort | VM's | Instelling |
|---|---|---|---|
| `ha-rule-735bcc26-465d` | Resource Affinity | vm:101 (hk-dc01), vm:125 (hk-dc02) | Keep Separate: de twee DC's staan nooit op dezelfde node |
| `node1` | Node Affinity | vm:101, vm:102, vm:103 | pve001, strict uit |
| `node2` | Node Affinity | vm:122, vm:125 | pve002, strict uit |
| `node3` | Node Affinity | vm:114, vm:124 | pve003, strict uit |

- Strict staat uit: valt een node uit, dan gaan zijn VM's naar een andere node. Komt de node terug, dan gaan ze vanzelf weer terug (failback staat aan).
- hk-dc01 en hk-dc02 staan in een node-regel én in de Keep Separate-regel. Dat mag, omdat hun node-regels maar één node hebben.

### Cluster-instellingen

| Waar | Instelling |
|---|---|
| Datacenter → HA → CRS Settings | HA Scheduling: Static Load |
| Datacenter → Options → HA Settings | Shutdown Policy: Migrate. Zet je een node uit, dan verhuizen zijn VM's eerst naar een andere node |

Een VM toevoegen: Datacenter → HA → Resources → Add. Of vink bij het aanmaken van een VM "Add to HA" aan.

## Gepland: regel voor de winkel

Datacenter → HA → Affinity Rules → HA Node Affinity Rules. Proxmox 9 heeft geen HA-groepen meer. Deze regels doen dat nu.

| Regel | VM's | Nodes | Strict |
|---|---|---|---|
| `winkel` | vm:105, vm:106, vm:108 | pve001 (prioriteit 2), pve002 (prioriteit 1) | aan |

Een nieuwe VM zet je in de regel van de node waar hij hoort (`node1`, `node2` of `node3`).

- De winkel-VM's mogen alleen op pve001 en pve002 draaien, omdat alleen die twee een kabel naar de winkel-switch krijgen.
- Gebruik voor de winkel-VM's geen Resource Affinity Rules. Een VM mag alleen in een node-regel én een resource-regel staan als de node-regel één prioriteit heeft, en de winkel-regel heeft er twee.

## Testen

1. Laat vanaf een laptop `ping -t <ip-van-test-vm>` lopen.
2. Migreer de test-VM naar een andere node. De ping moet blijven lopen.
3. Trek de stroomkabel uit de node waar de test-VM op draait en wacht 2 à 3 minuten.
4. Controleer bij Datacenter → HA → Resources dat de VM op een andere node op `started` staat.
5. Sluit de stroom weer aan en wacht tot `ceph -s` weer `HEALTH_OK` geeft.

Test dit met een VM die in geen enkele regel staat. Een VM met een regel gaat na handmatig migreren terug naar zijn eigen node.

## Nog doen

- [ ] De regel `winkel` aanmaken zodra de winkel-VM's er zijn.
- [ ] Nieuwe VM's in HA zetten zodra ze gebouwd zijn: vm:104 (hk-erp01) in `node1`, vm:126 (hk-lms01) in `node2`, vm:127 (hk-haccp01) in `node3`.

---
Laatst bijgewerkt: 10 december 2026
