# Entra ID

Kernvers gebruikt Microsoft Entra ID om in te loggen op de webapps. Medewerkers loggen in met hun Microsoft-account en krijgen MFA van Entra ID.

Uitgelezen op 16 december 2026.

## Tenant

| Wat | Waarde |
|---|---|
| Naam | Kernvers |
| Licentie | Entra ID Free |
| Domein | `infonetfaro.onmicrosoft.com` |
| Beheer | https://entra.microsoft.com, met het account van Netfaro IT |
| Gegevens | In de EU (land Nederland) |

Het domein bevat nog "netfaro", omdat het bij het aanmaken van de tenant zo is gekozen. Een `onmicrosoft.com`-naam kun je niet hernoemen. Wil je een Kernvers-naam, dan maak je een tweede `onmicrosoft.com`-domein of koppel je een eigen domein, en zet je dat als standaard.

## Gebruikers

| Naam | Wat |
|---|---|
| Netfaro IT | Beheeraccount (`info@netfaro.nl`, het account waarmee de tenant is gemaakt) |
| Youri Bochoven | Beheerder in de HACCP-app |
| Test Winkel | Testaccount, Winkel 01 |
| Test Filiaalmanager | Testaccount, filiaalmanager Winkel 01 |
| Test Kwaliteit | Testaccount, afdeling kwaliteit (fabriek) |

De vestiging van een gebruiker staat in het veld **Office location** (bijvoorbeeld `W01` of `FAB`). De HACCP-app leest dat veld.

## App-registraties

| App | Waarvoor | Zie |
|---|---|---|
| HACCP Kernvers | Inloggen op de HACCP-app, met app-rollen voor filiaalmanager, kwaliteit en beheerder | [hk-haccp01](servers/hk-haccp01.md#entra-id) |
| Moodle Kernvers | Inloggen op Moodle en de sync van gebruikers en groepen (aangemaakt 16 december 2026, admin consent gegeven). Redirect URI `https://training.intern.kernvers.nl/auth/oidc/`. Het secret wordt gemaakt bij het koppelen van Moodle | [hk-lms01](servers/hk-lms01.md#inloggen-met-entra-id) |

## Groepen

| Groep | Soort | Waarvoor |
|---|---|---|
| `app-training-iedereen` | Security, Assigned | Moodle: trainingen phishing, veilig werken en wachtwoorden |
| `app-training-monteurs` | Security, Assigned | Moodle: training monteurs en leveranciers |

Aangemaakt op 16 december 2026, nog zonder leden. Beheerders in Moodle: AdminKernvers (`AdminBrood@kernvers.netfaro.nl`) en Netfaro IT (gastaccount `info@netfaro.nl`).

Secrets staan alleen in Vaultwarden en op de server zelf, nooit in deze repo.

## Goed om te weten

- Met Entra ID Free koppel je personen aan een app-rol, geen groepen. Groepen aan een rol koppelen kan pas met P1 of P2.
- AD (`intern.kernvers.nl`) en Entra ID zijn nog niet gekoppeld. Een gebruiker maak je dus op twee plekken aan.

---
Laatst bijgewerkt: 16 december 2026
