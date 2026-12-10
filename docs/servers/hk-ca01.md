# hk-ca01 – certificaatautoriteit

Eigen CA van Kernvers (AD CS). Hij geeft certificaten uit voor webinterfaces (zoals Vaultwarden) en straks voor 802.1X en NPS.

## VM

| Instelling | Waarde |
|---|---|
| VM-ID / node | 102 / pve001 (in HA) |
| Besturingssysteem | Windows Server 2025 (evaluatieversie) |
| CPU / geheugen / schijf | 4 vCPU (2 sockets × 2 cores) / 4 GB / 50 GB op `ceph-vm` |
| Firmware | UEFI (OVMF), machine q35 |
| Netwerk | `vmbr0`, VLAN Tag 20, kaart Intel E1000 |
| Beeldscherm | Klembord via VNC aan (Display → Clipboard: VNC) |
| Domein | lid van `intern.kernvers.nl` |

## Netwerkinstellingen (IPv4)

| Instelling | Waarde |
|---|---|
| IP-adres | 10.1.20.11 |
| Subnetmasker | 255.255.255.0 |
| Gateway | 10.1.20.1 |
| DNS-server | 10.1.20.10 |

## Zo is de CA geïnstalleerd

Doe dit pas als de server zijn naam heeft en lid is van het domein: na het installeren van AD CS kun je de naam niet meer veranderen. Log in met een domeinbeheerder, niet met het lokale Administrator-account.

```
tzutil /s "W. Europe Standard Time"
Install-WindowsFeature ADCS-Cert-Authority -IncludeManagementTools
Install-AdcsCertificationAuthority -CAType EnterpriseRootCA -CACommonName "Kernvers-CA"
certutil -CATemplates
```

| Instelling | Waarde |
|---|---|
| Type | Enterprise Root CA |
| Naam | Kernvers-CA |
| Template voor webservers | WebServer |

Computers in het domein vertrouwen Kernvers-CA vanzelf. Apparaten buiten het domein hebben het CA-certificaat met de hand nodig.

## Een certificaat voor een webserver uitgeven

1. Maak op de server een sleutel en een aanvraag (`.csr`) met de volledige naam, bijvoorbeeld `hk-vault01.intern.kernvers.nl`.
2. Haal de aanvraag naar hk-ca01 en vraag het certificaat aan. Kies in het venster Kernvers-CA:
```
cd C:\certs
scp netfaro@10.1.20.50:/opt/vaultwarden/certs/hk-vault01.csr .
certreq -submit -attrib "CertificateTemplate:WebServer" hk-vault01.csr hk-vault01.cer
```
3. Stuur het certificaat terug naar de server:
```
scp hk-vault01.cer netfaro@10.1.20.50:/tmp/
```

## Het CA-certificaat opslaan

```
certutil "-ca.cert" Kernvers-CA.cer
```

In PowerShell moeten er aanhalingstekens om `-ca.cert`, anders leest PowerShell de punt verkeerd.

---
Laatst bijgewerkt: 10 december 2026
