# GPO's Kernvers

Alle groepsbeleid (GPO's) in het domein `intern.kernvers.nl` van de PoC: wat er is ingesteld, waar het aan hangt en waarom.

| | |
|---|---|
| Script | [`scripts/gpo-kernvers.ps1`](../scripts/gpo-kernvers.ps1) |
| Draaien | Op de DC (VM01, 10.1.20.10), als domeinbeheerder, na `ou-kernvers.ps1` en `groepen-kernvers.ps1`. Opnieuw draaien mag: het script haalt zijn eigen GPO's eerst weg en maakt ze opnieuw |
| Testen | Op een client `gpupdate /force` en daarna `gpresult /r` |

## Overzicht

| Nr | GPO | Gekoppeld aan | Kort | Eis / bron |
|---|---|---|---|---|
| 1 | Default Domain Policy | Domein | Wachtwoordbeleid (met de hand) | FR15 |
| 2 | gpo-schermvergrendeling | Computers\Laptops, Computers\Vaste pc's | Scherm op slot na 10 minuten | FR14, FR18, NFR12 |
| 4 | gpo-inlogmelding | Kernvers, Domain Controllers | Melding bij inloggen | FR24 |
| 5 | gpo-certificaten | Kernvers, Domain Controllers | Certificaten automatisch ophalen | FR15, FR16, TO 10.3, 10.5 |
| 6 | gpo-firewall | Computers, Servers | Windows Firewall aan, inkomend dicht | FR01, PoC F05 |
| 7 | gpo-rdp-servers | Servers | RDP alleen vanaf beheer | FR09, TO K20 |
| 8 | gpo-usb-blokkeren | Computers | USB-opslag geblokkeerd | FR14, TO 10.2 |
| 9 | gpo-logging | Kernvers | Logging aan, LLMNR uit | FR24, FR25 |
| 12 | gpo-winkel-pc | Gebruikers\Winkels | Winkel-pc beperkt | FR15 |
| – | 802.1X (met de hand) | Computers | 802.1X voor bekabeld en wifi | FR15 |

De nummers volgen de keuzelijst. Nummer 3 (LAPS), 10 (Windows Update) en 11 (netwerkschijven) zijn bewust niet ingesteld, zie onderaan.

## 1. Wachtwoordbeleid (met de hand)

Niet in het script. Wachtwoordbeleid buiten de Default Domain Policy om instellen werkt niet: die GPO zet het bij de volgende update weer terug. Stel het daarom in de GPO zelf in.

Group Policy Management → *Default Domain Policy* → Edit → *Computer Configuration → Policies → Windows Settings → Security Settings → Account Policies*:

| Onderdeel | Instelling | Waarde |
|---|---|---|
| Password Policy | Minimum password length | 8 tekens |
| Password Policy | Password must meet complexity requirements | Enabled |
| Password Policy | Maximum password age | 90 dagen |
| Account Lockout Policy | Account lockout threshold | 5 foute pogingen |
| Account Lockout Policy | Account lockout duration | 30 minuten |
| Account Lockout Policy | Reset account lockout counter after | 30 minuten |

Controleren op de DC: `gpupdate /force` en daarna `Get-ADDefaultDomainPasswordPolicy`.

Inloggen op de VPN en FortiPAM gaat daarnaast altijd met FortiToken (MFA).

## 2. gpo-schermvergrendeling

**Gekoppeld aan:** `Computers\Laptops` en `Computers\Vaste pc's`.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| Scherm op slot na 10 minuten niets doen | `HKLM\Software\Microsoft\Windows\CurrentVersion\Policies\System` → `InactivityTimeoutSecs` | 600 |

**Waarom:** een onbewaakte pc geeft geen toegang tot recepten of HR-gegevens.

De winkel-pc's krijgen dit bewust niet. Volgens NFR12 krijgt een winkelmedewerker hooguit één extra handeling per dienst.

## 4. gpo-inlogmelding

**Gekoppeld aan:** `Kernvers` (computers en servers) en `Domain Controllers`.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| Titel | `HKLM\…\Policies\System` → `legalnoticecaption` | Kernvers |
| Tekst | `HKLM\…\Policies\System` → `legalnoticetext` | Dit systeem is van Kernvers. Alleen voor bevoegd gebruik. Activiteiten worden vastgelegd. |

**Waarom:** iedereen weet dat er wordt meegekeken. Dat helpt bij het vastleggen van incidenten.

## 5. gpo-certificaten

**Gekoppeld aan:** `Kernvers` en `Domain Controllers`. NPS draait op de DC en heeft ook een certificaat nodig.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| Automatisch certificaten ophalen, computers | `HKLM\Software\Policies\Microsoft\Cryptography\AutoEnrollment` → `AEPolicy` | 7 |
| Automatisch certificaten ophalen, gebruikers | `HKCU\Software\Policies\Microsoft\Cryptography\AutoEnrollment` → `AEPolicy` | 7 |

Waarde 7 betekent: aan, verlopen certificaten vernieuwen en sjablonen bijwerken.

**Waarom:** computers krijgen zelf het certificaat voor 802.1X van de CA (VM02). Zonder certificaat komt een apparaat in quarantaine (VLAN 99). Met hetzelfde certificaat kan de VPN controleren of het een laptop van Kernvers is (FR16, TO 10.3). Dat 802.1X met certificaten werkt, staat in TO 10.5.

## 6. gpo-firewall

**Gekoppeld aan:** `Computers` en `Servers`. De DC valt hier bewust buiten.

| Instelling | Waarde |
|---|---|
| Firewall aan, profielen Domein, Privé en Openbaar | `EnableFirewall` = 1 |
| Inkomend verkeer | Blokkeren (`DefaultInboundAction` = 1) |
| Uitgaand verkeer | Toestaan (`DefaultOutboundAction` = 0) |
| Lokale regels samenvoegen | Aan (standaard), zodat de regels van serverrollen blijven werken |

Registersleutel: `HKLM\Software\Policies\Microsoft\WindowsFirewall\<profiel>`.

| Regel | Richting | Protocol en poort | Van | Actie |
|---|---|---|---|---|
| Ping vanaf beheer | In | ICMPv4 echo (type 8) | 10.1.30.0/24 | Toestaan |
| Zabbix vanaf beheer | In | TCP 10050 | 10.1.30.0/24 | Toestaan |

**Waarom:** elk apparaat beschermt zichzelf, ook als de FortiGate iets doorlaat. De Zabbix-server (10.1.30.30) moet de agents wel kunnen bereiken, net als in PoC-regel F05.

## 7. gpo-rdp-servers

**Gekoppeld aan:** `Servers`. Voor de DC verandert er niets.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| RDP aan | `HKLM\Software\Policies\Microsoft\Windows NT\Terminal Services` → `fDenyTSConnections` | 0 |
| Verificatie op netwerkniveau (NLA) verplicht | Zelfde sleutel → `UserAuthentication` | 1 |

| Regel | Richting | Protocol en poort | Van | Actie |
|---|---|---|---|---|
| RDP vanaf beheer | In | TCP 3389 | 10.1.30.0/24 | Toestaan |
| RDP buiten beheer blokkeren | In | TCP 3389 | 0.0.0.0–10.1.29.255 en 10.1.31.0–255.255.255.255 | Blokkeren |

**Waarom:** alleen beheer mag servers op afstand bedienen (TO K20). De blokkeerregel is nodig, omdat de lokale RDP-regel van Windows anders iedereen binnenlaat. Een blokkeerregel wint altijd van een toestaanregel.

## 8. gpo-usb-blokkeren

**Gekoppeld aan:** `Computers`.

Registersleutel: `HKLM\Software\Policies\Microsoft\Windows\RemovableStorageDevices\<klasse>`, met `Deny_Read` = 1 en `Deny_Write` = 1.

| Klasse | Wat |
|---|---|
| `{53f5630d-b6bf-11d0-94f2-00a0c91efb8b}` | USB-sticks en externe schijven |
| `{6AC27878-A6FA-4155-BA85-F98F491D4F33}` | Telefoons en tablets als opslag (WPD) |
| `{F33FDC04-D1AC-4E8E-9A30-19BBD4B108AE}` | Telefoons en tablets als opslag (WPD) |

**Waarom:** de recepten zijn een bedrijfsgeheim. Kopiëren naar een USB-stick of privéopslag is geblokkeerd (TO 10.2). Ook komt er geen malware binnen via een stick.

## 9. gpo-logging

**Gekoppeld aan:** `Kernvers`.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| PowerShell-scripts worden gelogd | `HKLM\Software\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging` → `EnableScriptBlockLogging` | 1 |
| Security-logboek groter | `HKLM\Software\Policies\Microsoft\Windows\EventLog\Security` → `MaxSize` | 196608 KB (192 MB) |
| LLMNR uit | `HKLM\Software\Policies\Microsoft\Windows NT\DNSClient` → `EnableMulticast` | 0 |

**Waarom:** bij een incident is te zien wat er is gebeurd (FR24, FR25, crisisplan). LLMNR is een oude manier om namen op te zoeken die aanvallers misbruiken om wachtwoorden te onderscheppen. DNS van de DC doet dat werk al.

## 12. gpo-winkel-pc

**Gekoppeld aan:** `Gebruikers\Winkels`. Geldt voor iedereen die in de winkel inlogt, ook winkelmanagers.

| Instelling | Registersleutel | Waarde |
|---|---|---|
| Geen Configuratiescherm en Instellingen | `HKCU\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer` → `NoControlPanel` | 1 |
| Geen opdrachtprompt (scripts werken wel) | `HKCU\Software\Policies\Microsoft\Windows\System` → `DisableCMD` | 2 |
| Geen registereditor | `HKCU\Software\Microsoft\Windows\CurrentVersion\Policies\System` → `DisableRegistryTools` | 1 |

**Waarom:** er is geen ICT in de winkels. Zo kan een medewerker de winkel-pc niet per ongeluk verkeerd instellen.

## 802.1X (met de hand)

Dit kan niet goed met een script, omdat Windows deze instellingen op een eigen manier in AD bewaart. Maak het in Group Policy Management onder *Computer Configuration → Policies → Windows Settings → Security Settings*:

| Onderdeel | Instelling |
|---|---|
| Wired Network (IEEE 802.3) Policies | 802.1X aan, *Microsoft: Smart Card or other certificate*, *Computer authentication* |
| Wireless Network (IEEE 802.11) Policies | SSID `Kernvers`, WPA2/WPA3-Enterprise, zelfde EAP-instelling |
| System Services | *Wired AutoConfig* op Automatic |

## Bewust niet ingesteld

| Wat | Waarom |
|---|---|
| Windows LAPS (keuze 3) | Niet gekozen voor de PoC |
| Windows Update via GPO (keuze 10) | Laptops krijgen hun updates via Intune. Servers worden in de PoC met de hand bijgewerkt |
| Netwerkschijven via GPO (keuze 11) | Weggehaald uit de PoC |

## Wat er buiten de GPO's moet kloppen

- **FortiGate, regel F05:** voeg RDP (TCP 3389) en ping toe. Anders laat Windows het verkeer door, maar houdt de FortiGate het tegen.
- **ERP-testserver (VM04):** de kassa stuurt de omzet via HTTPS (PoC F08). Zet op de server zelf een regel open voor TCP 443 vanaf 10.101.210.0/28, als de software dat niet zelf doet.
- **Fileserver:** de mappen in `Z:\Kernvers` hebben NTFS-rechten op de `map-`groepen (wijzigen of lezen), niet op personen.
