# hk-log01 – Logserver

> **Voorstel, nog niet gebouwd** (15 december 2026). Naam, VM-nummer en IP-adres zijn een voorstel.

Een aparte server die logregels van de andere servers ontvangt en bewaart. Begint met hk-haccp01, daarna de andere Linux-servers en (als Abdul dat wil) de FortiGates.

## Waarom een aparte server

- **Logs horen niet op de server die ze maakt.** Wie een server overneemt, kan daar ook de logs wissen. Op een aparte server blijft een kopie staan. Dat is ook het bewijs bij de eis van Kernvers dat te zien is wie een meting heeft aangepast.
- **Niet op hk-dc01 (of hk-dc02).** Een domeincontroller doet alleen AD en DNS:
  - elke extra dienst is een extra ingang op de belangrijkste server van het netwerk;
  - wie logs wil lezen, zou dan bij de domeincontroller moeten kunnen;
  - loopt de schijf vol met logs, dan kan AD stoppen;
  - Windows heeft zelf geen syslog-server, dus er moet extra software op de domeincontroller.
- **Klein en gratis.** Eén Ubuntu-VM met rsyslog. Geen licentie nodig.
- **Later uit te breiden.** Willen jullie zoeken en dashboards, dan kan Graylog of Wazuh op deze server. De FortiAnalyzer blijft voor de Fortinet-logs als de licentie er is.

## VM

| Instelling | Waarde |
|---|---|
| Naam / VM-nummer / VM-ID | hk-log01 / VM28 / 128 |
| Node | pve001 (in HA) |
| Besturingssysteem | Ubuntu Server 24.04 LTS |
| CPU / geheugen / schijf | 2 cores / 2 GB / 60 GB op `ceph-vm` |
| Netwerk | `vmbr0`, zonder VLAN Tag (VLAN 30, beheer), VirtIO |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent en seriële poort | aan, zoals bij hk-haccp01 |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.30.41/24 |
| Gateway | 10.1.30.1 |
| DNS | 10.1.20.10 en 10.1.20.12, zoekdomein `intern.kernvers.nl` |
| Tijd | 10.1.20.10. Kloppen de tijden niet, dan zijn de logs weinig waard |
| Ontvangt | TCP 514 en UDP 514 (syslog) |

## Installeren

1. Maak de VM aan met de waarden hierboven en installeer Ubuntu. Stel het vaste IP, DNS en de tijd in.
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
7. Zet VM 128 in HA en in de Veeam-job. Installeer de Zabbix-agent en laat Zabbix de vrije ruimte op `/var/log` bewaken.

**Let op:**
- Zonder firewallregel F33 komen de logs van VLAN 20 niet aan in VLAN 30 (zie [training, kassa en HACCP](../ontwerp/training-kassa-haccp.md#regels)).
- rsyslog op hk-haccp01 bewaart regels die niet weg kunnen (max. 200 MB) en stuurt ze later. Er gaat dus niets verloren als hk-log01 even uit staat.
- De FortiGates kunnen ook naar hk-log01 loggen (Log & Report → Log Settings → Send logs to syslog, 10.1.30.41). Dat stelt Abdul in, als hij dat wil.
- Windows-servers sturen geen syslog. Daar is later NXLog of Windows Event Forwarding voor nodig.

## Waar staat wat

| Map | Wat | Hoe lang |
|---|---|---|
| `/var/log/ontvangen/<server>/<datum>.log` | Alles van die server, per dag | 1 jaar |
| `/var/log/ontvangen/haccp/<jaar>/<datum>.log` | Het logboek van de HACCP-app (correcties, registraties, inloggen, back-ups) | 8 jaar |

- Elke nacht om 03:15 pakt `logserver-opruimen` de bestanden van gisteren in (`.log.gz`) en gooit weg wat ouder is dan de termijn.
- Lezen: `sudo zgrep 'correctie' /var/log/ontvangen/haccp/2026/*.gz`
- Alleen root en de groep `adm` kunnen de logs lezen. Inloggen op hk-log01 gaat via FortiPAM.

## Bestanden

| Bestand in `configs/hk-log01` | Komt op hk-log01 in |
|---|---|
| `50-ontvangen.conf` | `/etc/rsyslog.d/50-ontvangen.conf` |
| `logserver-opruimen` | `/usr/local/sbin/logserver-opruimen` |
| `logserver-opruimen.service` en `.timer` | `/etc/systemd/system/` |
| `doorsturen.conf` | Op de andere Linux-servers: `/etc/rsyslog.d/60-logserver.conf` |

---
Laatst bijgewerkt: 15 december 2026
