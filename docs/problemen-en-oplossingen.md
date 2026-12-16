# Problemen en oplossingen

Wat er misging tijdens het bouwen, en hoe we het oplosten. Kom je iets nieuws tegen? Zet het erbij.

## Proxmox en Ceph

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| `401 Unauthorized` bij `apt update` | De enterprise-repositories staan aan, en die werken alleen met een abonnement | Node → Updates → Repositories: enterprise op Disable, No-Subscription en Ceph Tentacle No-Subscription toevoegen |
| Wipe Disk lukt niet op de Ceph-schijven | Er staat nog LVM op van een oude installatie of een oude OSD | `vgs`, dan `vgchange -an <naam>` en `vgremove -f <naam>`. Nooit op de VG `pve`, want daar draait Proxmox zelf op |
| De gewenste storage staat niet in de lijst bij een nieuwe VM | De pool `ceph-vm` bestond nog niet | Ceph → Pools → Create `ceph-vm` met Add as Storage aan |
| `A dependency job for qemu-guest-agent.service failed` | Qemu Agent staat uit in Proxmox | VM → Options → QEMU Guest Agent aan, daarna Reboot via Proxmox |
| Geen ping over de 10G-poorten, terwijl het IP-adres goed staat | De wijziging stond nog op "Pending" | Per node: System → Network → **Apply Configuration** |

## Netwerk, DNS en tijd

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| Debian-installer: `Bad archive mirror` | De VM kon geen namen opzoeken | DNS-fout in VLAN 20 opgelost. Tijdelijk kun je 9.9.9.9 als DNS gebruiken |
| Wel ping naar 10.1.20.50, geen antwoord van 10.1.20.1 | Ping staat uit op de FortiGate-interface | Geen probleem. Test met `arp -a`: staat 10.1.20.1 erin, dan is de gateway er |
| `System clock synchronized: no` | UDP 123 naar internet is dicht | Tijd via de FortiGate en hk-dc01, zie [tijd en DNS](tijd-en-dns.md) |
| Windows-server staat op 01:54 terwijl het 10:54 is | Tijdzone staat op Pacific (Engelse ISO) | `tzutil /s "W. Europe Standard Time"` |
| `findstr domain` geeft niets | findstr let op hoofdletters | `systeminfo \| findstr /i domain` |

## Consoles

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| Plakken werkt niet in de console | noVNC kan niet plakken | Linux: seriële console met xterm.js. Windows: Remote Desktop |
| xterm.js blijft leeg | Er draait nog geen inlogscherm op de seriële poort | `sudo systemctl enable --now serial-getty@ttyS0.service` |
| serial-getty start niet | `tty50` getypt in plaats van `ttyS0` | Hoofdletter S en het cijfer 0 |

## Logserver (hk-log01)

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| `git clone`: `Could not resolve host`, en `ping 8.8.8.8`: `Network is unreachable` | In netplan stond bij de route het subnetmasker als gateway: `via: "255.255.255.0"` | `sudo sed -i 's/via: "255.255.255.0"/via: "10.1.30.1"/' /etc/netplan/*.yaml`, daarna `sudo netplan apply` |
| `nc -zv 10.1.30.41 514` vanaf hk-haccp01 blijft hangen | De FortiGate liet syslog van VLAN 20 naar VLAN 30 nog niet door | Regels F33 en F34 op FGT-HQ-01 (regel 67 en 68) |
| `nc` naar poort 514 geeft `Connection refused` | Er luisterde nog niets: de installer was nog niet gedraaid | `sudo bash installeren.sh` in `configs/hk-log01` |
| De regels komen binnen, maar er verschijnt geen logbestand | rsyslog draait op Ubuntu als gebruiker `syslog`. De map `/var/log/ontvangen` was van root | `sudo chown -R syslog:adm /var/log/ontvangen`, in `50-ontvangen.conf` `fileOwner="syslog"`, dan `sudo systemctl restart rsyslog`. Staat nu in `installeren.sh` |

## HACCP-app en Entra ID

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| `AADSTS7000215` bij inloggen met Microsoft | In `haccp.env` stond het Secret ID in plaats van de Value | In Entra ID een nieuw secret maken en de **Value** kopiëren. Die zie je maar één keer |
| Het secret komt niet goed in `haccp.env` met `read` | De prompttekst werd vervangen door het secret, waardoor `read` mislukte | Met `sudo nano /etc/haccp/haccp.env` de regel `ENTRA_CLIENT_SECRET=` aanpassen |
| Plakken in de xterm.js-console werkt niet met Ctrl+V | xterm.js gebruikt een andere toets | Ctrl+Shift+V |

## Vaultwarden

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| `The "VW_ADMIN_TOKEN" variable is not set` | In `.env` stond `ADMIN_TOKEN=` zonder `VW_` | `VW_` ervoor zetten en `sudo docker compose up -d` |
| Inloggen op de webversie lukt niet | Verkeerd adres ingetypt | Altijd precies https://hk-vault01.intern.kernvers.nl |
| Collega's komen niet op de site | Hun laptop vindt de naam niet | Regel in het hosts-bestand, zie [Vaultwarden gebruiken](vaultwarden/gebruik.md#apparaten-buiten-het-domein) |
| `nslookup` faalt terwijl het hosts-bestand klopt | nslookup kijkt niet in het hosts-bestand | Test met `Test-NetConnection hk-vault01.intern.kernvers.nl -Port 443` |
| De browser maakt van `https://` zelf `http://` | De browser vult een oude link uit de geschiedenis in | Privévenster, of de oude suggestie verwijderen met Shift+Delete |
| "Niet beveiligd" op een laptop buiten het domein | De laptop kent Kernvers-CA niet | Waarschuwing overslaan, of Kernvers-CA.cer installeren |

## Certificaten (hk-ca01)

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| `0x80072082 ERROR_DS_RANGE_CONSTRAINT` bij het installeren van de CA | Ingelogd met het lokale Administrator-account | Inloggen met een domeinbeheerder en opnieuw installeren |
| `The Certification Authority is already installed` | De eerste poging was al gelukt | Negeren, de CA staat er |
| certreq: `ERROR_FILE_NOT_FOUND` | Niet in `C:\certs`, of het `.csr`-bestand was nog niet opgehaald | `cd C:\certs` en eerst `scp` |
| `certutil -ca.cert`: `Expected no more than 1 args` | PowerShell leest de punt in `-ca.cert` verkeerd | `certutil "-ca.cert" Kernvers-CA.cer` |
| Aanvraag met de verkeerde naam | Gemaakt vóór de naamswijziging van het domein | Nieuwe aanvraag met `-key hk-vault01.key` en de nieuwe naam |

## Fileserver (hk-fs01) en Windows

| Probleem | Oorzaak | Oplossing |
|---|---|---|
| Nieuwe schijf staat in Disk Management op `Offline` en is niet in te richten | Windows Server zet een nieuwe schijf standaard offline | Rechtsklik op het vak `Disk 1` → Online, daarna Initialize Disk (GPT) |
| De dataschijf kan niet de gewenste letter krijgen | Een cd-station heeft die letter al | Eerst de letter van het cd-station veranderen (Change Drive Letter and Paths) |
| RDP vanaf een laptop: `A certification authority could not be contacted for authentication` | De laptop probeert vooraf in te loggen met zijn eigen Windows-account | Werken via de Proxmox-console met klembord (Display → Clipboard: VNC) of scripts van GitHub ophalen |
| Plakken in de Proxmox-console geeft rare tekst | Het klembord van de console neemt de opmaak niet goed over | Script op GitHub zetten en op de server ophalen met `curl.exe -o C:\script.ps1 <raw-link>` |
| Script stopt direct met de melding dat je lokaal bent ingelogd | Ingelogd als `hk-fs01\Administrator` in plaats van met een domeinaccount | Afmelden, Other user, inloggen als `Administrator@intern.kernvers.nl`. Controleren met `whoami` |
| `Add-ADGroupMember: Cannot find an object with identity 'DL-…'` | Oude groepsnamen (`GG-`/`DL-`) en de OU `Rechten` bestaan niet meer | De nieuwe namen gebruiken: `afd-` en `map-`, OU `Mappen` |
| `gpmc.msc` niet gevonden | Gestart op een Windows 11-client, daar staat het niet op | Op hk-dc01 openen. Ontbreekt het daar: `Install-WindowsFeature GPMC` |
| User Configuration niet te vinden in Group Policy Management | Dat staat in een apart venster | Rechtsklik op de GPO → Edit |
| Schijf S: verschijnt niet na `gpupdate /force` | Netwerkschijven worden alleen bij het inloggen gezet | `Y` bij de vraag om af te melden, en opnieuw inloggen. Controleren met `gpresult /r` |

---
Laatst bijgewerkt: 16 december 2026
