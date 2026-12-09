# HA (hoge beschikbaarheid)

Valt een node uit, dan start Proxmox de VM's van die node na 2 à 3 minuten op een andere node.

## Zo staat het nu (9 december 2026)

| VM | Request State | Max. Restart | Max. Relocate |
|---|---|---|---|
| vm:101 (hk-dc01) | started | 1 (standaard) | 1 (standaard) |
| vm:102 (hk-ca01) | started | 1 (standaard) | 1 (standaard) |
| vm:124 (hk-vault01) | started | 1 (standaard) | 1 (standaard) |

- Er zijn nog **geen affinity rules**. Valt een node uit, dan kiest Proxmox zelf een andere node.
- Cluster Resource Scheduling en de Shutdown Policy staan nog op de standaardinstelling.

Een VM toevoegen: Datacenter → HA → Resources → Add. Of vink bij het aanmaken van een VM "Add to HA" aan.

## Gepland: regels voor welke VM waar draait

Datacenter → HA → Affinity Rules → HA Node Affinity Rules. Proxmox 9 heeft geen HA-groepen meer. Deze regels doen dat nu.

| Regel | VM's | Nodes | Strict |
|---|---|---|---|
| `winkel` | vm:105, vm:106, vm:108 | pve001 (prioriteit 2), pve002 (prioriteit 1) | aan |
| `node1` | vm:101, vm:102 en de andere VM's van node 1 | pve001 | uit |
| `node2` | de VM's van node 2 | pve002 | uit |
| `node3` | vm:124 en de andere VM's van node 3 | pve003 | uit |

- De winkel-VM's mogen alleen op pve001 en pve002 draaien, omdat alleen die twee een kabel naar de winkel-switch krijgen.
- Gebruik voor de winkel-VM's geen Resource Affinity Rules. Een VM mag alleen in een node-regel én een resource-regel staan als de node-regel één prioriteit heeft, en de winkel-regel heeft er twee.

## Gepland: cluster-instellingen

| Waar | Instelling |
|---|---|
| Datacenter → HA → CRS Settings | HA Scheduling: Static Load, automatisch herverdelen uit |
| Datacenter → Options → HA Settings | Shutdown Policy: Migrate |

## Testen

1. Laat vanaf een laptop `ping -t <ip-van-test-vm>` lopen.
2. Migreer de test-VM naar een andere node. De ping moet blijven lopen.
3. Trek de stroomkabel uit de node waar de test-VM op draait en wacht 2 à 3 minuten.
4. Controleer bij Datacenter → HA → Resources dat de VM op een andere node op `started` staat.
5. Sluit de stroom weer aan en wacht tot `ceph -s` weer `HEALTH_OK` geeft.

Test dit met een VM die in geen enkele regel staat. Een VM met een regel gaat na handmatig migreren terug naar zijn eigen node.

## Nog doen

- [ ] De regels `node1`, `node2` en `node3` aanmaken, en `winkel` zodra de winkel-VM's er zijn.
- [ ] CRS op Static Load en de Shutdown Policy op Migrate zetten.

---
Laatst bijgewerkt: 9 december 2026
