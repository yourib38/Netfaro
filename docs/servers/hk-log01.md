# hk-log01 – Logserver

> **Draait sinds 15 december 2026.** hk-haccp01 stuurt zijn logs al. Vanaf 17 december komt het hele netwerk erop: FortiGates, Proxmox-nodes, Linux- en Windows-servers.

Een aparte server die de logregels van het hele netwerk ontvangt en bewaart, netjes per soort apparaat in een eigen map.

## Waarom een aparte server

- **Logs horen niet op de server die ze maakt.** Wie een server overneemt, kan daar ook de logs wissen. Op een aparte server blijft een kopie staan. Dat is ook het bewijs bij de eis van Kernvers dat te zien is wie een meting heeft aangepast.
- **Niet op hk-dc01 (of hk-dc02).** Een domeincontroller doet alleen AD en DNS:
  - elke extra dienst is een extra ingang op de belangrijkste server van het netwerk;
  - wie logs wil lezen, zou dan bij de domeincontroller moeten kunnen;
  - loopt de schijf vol met logs, dan kan AD stoppen;
  - Windows heeft zelf geen syslog-server, dus er moet extra software op de domeincontroller.
- **Klein en gratis.** Eén Ubuntu-VM met rsyslog. Geen licentie nodig.
- **Later uit te breiden.** Willen jullie zoeken en dashboards, dan kan Graylog of Wazuh op deze server.
- **Fortinet:** de FortiAnalyzer heeft geen licentie. Daarom sturen de FortiGates en FortiPAM hun logs zelf naar hk-log01 (syslog).

## VM

| Instelling | Waarde |
|---|---|
| Naam / VM-nummer / VM-ID | hk-log01 / VM28 / 128 |
| Node | pve001 (in HA) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 sockets × 2 cores / 4 GB / 200 GB op `ceph-vm` |
| Netwerk | `vmbr0`, zonder VLAN Tag (VLAN 30, beheer), VirtIO, interface `ens18` |
| Gebruiker | `netfaro` (met sudo) |
| Seriële poort | Serial Port 0, voor de xterm.js-console |
| Qemu Agent | uit |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.30.41/24 |
| Gateway | 10.1.30.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| Tijd | 10.1.20.10. Kloppen de tijden niet, dan zijn de logs weinig waard |
| Ontvangt | TCP 514 en UDP 514 (syslog) |
| Firewall | Regel 67 `F33-Servers-Syslog` (VLAN 20 naar hk-log01, 514) en regel 68 `F34-Log01-DNS-NTP` op FGT-HQ-01 |

## Installeren

1. Maak de VM aan met de waarden hierboven en installeer Ubuntu. Stel het vaste IP, DNS en de tijd in. Controleer in `/etc/netplan/*.yaml` dat bij `routes` staat `via: 10.1.30.1`, niet het subnetmasker.
2. Maak op hk-dc01 in PowerShell het DNS-record:
   ```powershell
   Add-DnsServerResourceRecordA -ZoneName intern.kernvers.nl -Name hk-log01 -IPv4Address 10.1.30.41
   ```
3. Op hk-log01:
   ```bash
   git clone https://github.com/yourib38/Netfaro
   cd Netfaro/configs/hk-log01
   sudo bash installeren.sh
   ```
4. Op hk-haccp01:
   ```bash
   cd ~/Netfaro && git pull
   sudo install -m 644 apps/haccp/deploy/rsyslog-logserver.conf /etc/rsyslog.d/60-logserver.conf
   sudo systemctl restart rsyslog
   logger -t haccp "test van hk-haccp01 naar de logserver"
   ```
5. Kijk op hk-log01 of de regel binnen is:
   ```bash
   sudo tail /var/log/ontvangen/haccp/$(date +%Y)/$(date +%F).log
   ```
6. Andere Linux-servers: zet `configs/hk-log01/doorsturen.conf` op dezelfde manier neer (stap 4, met `doorsturen.conf`).
7. Zet VM 128 in HA (staat erin) en in de Veeam-job. Laat PIM+ de vrije ruimte bewaken via SNMP (`snmpd` op hk-log01).

**Let op:**
- Zonder firewallregel F33 komen de logs van VLAN 20 niet aan in VLAN 30 (zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#regels)).
- rsyslog draait op Ubuntu als gebruiker `syslog`, niet als root. Daarom is `syslog` eigenaar van `/var/log/ontvangen`. Is de map van root, dan ontvangt hk-log01 de regels wel, maar schrijft hij niets weg.
- rsyslog op hk-haccp01 bewaart regels die niet weg kunnen (max. 200 MB) en stuurt ze later. Er gaat dus niets verloren als hk-log01 even uit staat.
- De map hangt af van het IP-adres van de afzender, via `apparaten.json`. Een apparaat dat er niet in staat, komt in `onbekend/<ip-adres>`.
- Windows heeft zelf geen syslog. Daarom draait op de Windows-servers Fluent Bit (gratis, open source) met `configs/hk-log01/fluent-bit.conf`. Installeren: in PowerShell als administrator `irm https://raw.githubusercontent.com/yourib38/Netfaro/main/configs/hk-log01/windows-installeren.ps1 | iex`. In de Windows-regels op hk-log01 staat het event-nummer vooraan, bijv. `EventID=4625` (foute login).

## Testen

1. Op hk-haccp01:
   ```bash
   logger -t haccp "test van hk-haccp01"
   ```
2. Op hk-log01:
   ```bash
   sudo tail /var/log/ontvangen/haccp/$(date +%Y)/$(date +%F).log
   ```
3. Zet daarna op hk-log01 rsyslog even uit (`sudo systemctl stop rsyslog`), log in de HACCP-app uit en weer in, en zet rsyslog weer aan (`sudo systemctl start rsyslog`). Binnen een minuut staan de regels er alsnog. Zo zie je dat er niets verloren gaat.

Ook inloggen, uitloggen, een opgeslagen meting en een correctie in de app komen als regel op hk-log01.

## Waar staat wat

Indeling: **locatie / soort / apparaat / dag**. Kernvers bestaat uit drie werelden: hoofdkantoor, fabriek en winkels.

```
/var/log/ontvangen/
├── hoofdkantoor/  fortinet/ (fgt-hq-01)  proxmox/ (pve001-003)  windows/ (hk-dc01, hk-dc02, hk-fs01, ...)  linux/ (hk-haccp01, hk-lms01, ...)
├── fabriek/       fortinet/ (fgt-ot-01, fb-pam01)  proxmox/ (pve004, pve005)  scada/ (ot-fuxa01)
├── winkel-w01/    fortinet/ (fgt-winkel-01)  kassa/ (w01-kassa01, als die er is)
├── haccp/         <jaar>/<datum>.log
└── onbekend/      <ip-adres>/
```

| Map | Wat | Hoe lang |
|---|---|---|
| `<locatie>/<soort>/<apparaat>/<datum>.log` | Alles van dat apparaat, per dag | 1 jaar |
| `haccp/<jaar>/<datum>.log` | Het logboek van de HACCP-app (correcties, registraties, inloggen, back-ups) | 8 jaar |
| `onbekend/<ip-adres>/<datum>.log` | Afzender staat niet in `apparaten.json` | 1 jaar |

- De FortiSwitches en FortiAP's sturen niet zelf: hun meldingen zitten in de logs van hun FortiGate. Het verkeer in de fabriek en de winkel staat in de logs van FGT-OT-01 en FGT-WINKEL-01.
- De PLC's (productielijnen) sturen bewust niets naar IT.

Nieuw apparaat: zet een regel in `/etc/rsyslog.d/apparaten.json` (IP-adres en map) en doe `sudo systemctl restart rsyslog`.

- Elke nacht om 03:15 pakt `logserver-opruimen` de bestanden van gisteren in (`.log.gz`) en gooit weg wat ouder is dan de termijn.
- Lezen: `sudo zgrep 'correctie' /var/log/ontvangen/haccp/2026/*.gz`
- Alleen `syslog`, root en de groep `adm` kunnen de logs lezen. Inloggen op hk-log01 gaat via FortiPAM.

## Bestanden

| Bestand in `configs/hk-log01` | Komt op hk-log01 in |
|---|---|
| `50-ontvangen.conf` | `/etc/rsyslog.d/50-ontvangen.conf` |
| `apparaten.json` | `/etc/rsyslog.d/apparaten.json` (welk IP-adres in welke map) |
| `logserver-opruimen` | `/usr/local/sbin/logserver-opruimen` |
| `logserver-opruimen.service` en `.timer` | `/etc/systemd/system/` |
| `doorsturen.conf` | Op de Linux-servers en Proxmox-nodes: `/etc/rsyslog.d/60-logserver.conf` |
| `fluent-bit.conf` en `windows-installeren.ps1` | Op de Windows-servers: `C:\Program Files\fluent-bit\conf\logserver.conf` (dienst `fluent-bit`) |

---
Laatst bijgewerkt: 17 december 2026
