# hk-vault01 – Debian-server voor Vaultwarden

Op deze VM draait Vaultwarden. Hoe Vaultwarden zelf is ingesteld, staat in [docs/vaultwarden](../vaultwarden).

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 124 / pve003 (in HA) |
| Besturingssysteem | Debian 13 (netinst-ISO) |
| CPU / geheugen / schijf | 2 cores / 4 GB / 200 GB op `ceph-vm` (IO thread aan) |
| Netwerk | `vmbr0`, VLAN Tag 20, VirtIO |
| Cd-speler | Debian-ISO van `cephfs` zit er nog in (kan eruit) |
| Gebruiker | `netfaro` (met sudo) |
| Qemu Agent | aan (Options → QEMU Guest Agent) |
| Seriële poort | Serial Port 0, voor de xterm.js-console |

## Netwerk

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.50/24 |
| Gateway | 10.1.20.1 |
| DNS | 10.1.20.10, zoekdomein `intern.kernvers.nl` |
| FQDN | hk-vault01.intern.kernvers.nl |

```
printf "nameserver 10.1.20.10\nsearch intern.kernvers.nl\n" | sudo tee /etc/resolv.conf
```

## Tijd

Debian haalt zijn tijd bij hk-dc01. In `/etc/systemd/timesyncd.conf` staat:

```
NTP=10.1.20.10
```

Controleren: `timedatectl`. Bij System clock synchronized moet `yes` staan.

## Geïnstalleerd

```
sudo apt install -y qemu-guest-agent systemd-timesyncd ca-certificates curl nano openssh-server
```

Docker komt uit de officiële Docker-repository: docker-ce, docker-ce-cli, containerd.io, docker-buildx-plugin en docker-compose-plugin.

## Console met kopiëren en plakken

In de gewone noVNC-console kun je niet plakken. Daarom staat er een seriële console aan:

1. Proxmox → VM 124 → Hardware → Add → Serial Port → 0.
2. In Debian:
```
sudo systemctl enable --now serial-getty@ttyS0.service
```
3. Herstart de VM met de Reboot-knop van Proxmox.
4. Console → xterm.js. Plakken doe je met Ctrl+Shift+V.

Let op: het is `ttyS0`, met een hoofdletter S en het cijfer 0.

---
Laatst bijgewerkt: 9 december 2026
