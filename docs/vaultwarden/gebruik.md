# Vaultwarden gebruiken

## Organisaties en collecties

| Organisatie | Voor wie | Collecties |
|---|---|---|
| Netfaro Beheer | Het team | Netwerk en beveiliging · Toegang, fabriek en monitoring · Servers en back-up · Windows en werkplek |
| Kernvers | Medewerkers van Kernvers (in de PoC: testaccounts) | R&D · HR |

In beide organisaties staat het beleid **Require two-step login** aan: zonder MFA kom je niet in de organisatie.

## Iemand toevoegen

Er is geen mailserver. Een uitnodiging komt dus niet per mail binnen.

1. Organisatie → Members → Invite member: e-mailadres, rol User, en de collecties waar hij bij mag.
2. De nieuwe gebruiker gaat naar https://hk-vault01.intern.kernvers.nl → Create account, met precies dat e-mailadres.
3. De gebruiker zet MFA aan (zie hieronder).
4. Organisatie → Members → ⋮ → Confirm. Dit lukt pas als MFA aan staat.

Je eigen eerste account maak je via de beheerpagina: /admin → Users → Invite User.

## MFA aanzetten

1. Installeer een authenticator-app op je telefoon (bijvoorbeeld Microsoft Authenticator).
2. Settings → Security → Two-step login → Authenticator app → Manage.
3. Scan de QR-code, vul de code in → Turn on.
4. Bewaar de herstelcode (View recovery code) in de kluis van het team.

Deze MFA geldt alleen voor Vaultwarden. De rest van de omgeving gebruikt FortiToken via FortiAuthenticator.

## Iemand gaat weg

- /admin → Users → Disable User. Daarna kan hij niet meer inloggen.
- Haal hem ook uit de organisatie: Members → ⋮ → Remove.

Vaultwarden is niet gekoppeld aan AD. Een account uitzetten in AD zet dus niet zijn Vaultwarden-account uit.

## Apps koppelen

Elke app vraagt bij het inloggen om de server: kies **Self-hosted** en vul `https://hk-vault01.intern.kernvers.nl` in.

| App | Link |
|---|---|
| Chrome en Brave | https://chromewebstore.google.com/detail/nngceckbapebfimnlniiiahkandclblb |
| Edge | https://microsoftedge.microsoft.com/addons/detail/bitwarden-password-manage/jbkfoedolllekgbhcbcoahefnbanhhlh |
| Firefox | https://addons.mozilla.org/firefox/addon/bitwarden-password-manager/ |
| Windows, Mac, Linux | https://bitwarden.com/download/ |
| Android | https://play.google.com/store/apps/details?id=com.x8bit.bitwarden |
| iPhone | https://apps.apple.com/app/id1137397744 |

Werkt een app niet? Lees dan [apparaten buiten het domein](#apparaten-buiten-het-domein).

## Apparaten buiten het domein

Computers in het domein vertrouwen Kernvers-CA en vinden de naam via DNS. Op een laptop of telefoon buiten het domein:

- **Naam vinden:** zet in `C:\Windows\System32\drivers\etc\hosts` (Kladblok als administrator) de regel:
```
10.1.20.50 hk-vault01.intern.kernvers.nl
```
- **Certificaat:** zonder Kernvers-CA geeft de browser een waarschuwing (Geavanceerd → Doorgaan). De webversie werkt dan wel, maar de extensie en de apps niet. Installeer daarvoor Kernvers-CA.cer bij Vertrouwde basiscertificeringsinstanties (Lokale computer).
- **Adres:** typ altijd het volledige adres met `https://`. Zet de browser er zelf `http://` van, gebruik dan een privévenster.

## Demo (B3, FR15)

1. Inloggen met een verkeerde MFA-code lukt niet.
2. Het R&D-testaccount zet een wachtwoord in de collectie R&D.
3. Het HR-testaccount ziet dat wachtwoord niet.
4. Het HR-account uitzetten in /admin: daarna kan HR niet meer inloggen.
5. De extensie op een pc in het domein vult een wachtwoord in.
6. VM 124 migreren naar een andere node: de kluis blijft bereikbaar.

---
Laatst bijgewerkt: 9 december 2026
