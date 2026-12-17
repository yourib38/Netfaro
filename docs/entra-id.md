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

### Testmedewerkers voor Moodle

Nep-medewerkers met echte namen, zodat de PoC er echt uitziet. Aangemaakt op 16 december 2026 (Daan Visser op 17 december) met een automatisch wachtwoord. Wil je met een van hen inloggen, reset dan eerst het wachtwoord in Entra (gebruiker openen, **Reset password**).

| Naam | Account | Functie | Afdeling | Office location | Groepen |
|---|---|---|---|---|---|
| Sanne de Vries | `sanne.devries@kernvers.netfaro.nl` | Verkoopmedewerker | Winkels | W01 | iedereen, winkels |
| Mark Jansen | `mark.jansen@kernvers.netfaro.nl` | Filiaalmanager | Winkels | W01 | iedereen, winkels |
| Daan Visser | `daan.visser@kernvers.netfaro.nl` | Verkoopmedewerker (nieuw) | Winkels | W02 | iedereen, winkels, nieuw |
| Fatima El Amrani | `fatima.elamrani@kernvers.netfaro.nl` | HR-medewerker | HR | Hoofdkantoor | iedereen, kantoor |
| Bas van Dijk | `bas.vandijk@kernvers.netfaro.nl` | Medewerker kwaliteit | Kwaliteit | Fabriek | iedereen, fabriek |
| Lotte Bakker | `lotte.bakker@kernvers.netfaro.nl` | Receptioniste | Facilitair | Fabriek | iedereen, monteurs, kantoor |
| Jeroen Smit | `jeroen.smit@kernvers.netfaro.nl` | Teamleider technische dienst | Technische dienst | Fabriek | iedereen, monteurs, fabriek |

Lotte en Jeroen zitten ook in de monteursgroep: de receptie ontvangt monteurs en de technische dienst begeleidt ze in de fabriek. Lotte werkt op de receptie en zit daarom in de kantoorgroep.

## App-registraties

| App | Waarvoor | Zie |
|---|---|---|
| HACCP Kernvers | Inloggen op de HACCP-app, met app-rollen voor filiaalmanager, kwaliteit en beheerder | [hk-haccp01](servers/hk-haccp01.md#entra-id) |
| Moodle Kernvers | Inloggen op Moodle en de sync van gebruikers en groepen (aangemaakt 16 december 2026, admin consent gegeven). Redirect URI `https://training.intern.kernvers.nl/auth/oidc/`. Client secret `Moodle hk-lms01` gemaakt op 16 december 2026, geldig 24 maanden. Moodle is gekoppeld | [hk-lms01](servers/hk-lms01.md#inloggen-met-entra-id) |

## Groepen

| Groep | Soort | Waarvoor |
|---|---|---|
| `app-training-iedereen` | Security, Assigned | Moodle: phishing, veilig werken, wachtwoorden, melden, bellers en bezoekers, AI-tools. Alleen leden van deze groep krijgen een account in Moodle |
| `app-training-monteurs` | Security, Assigned | Moodle: training monteurs en leveranciers |
| `app-training-winkels` | Security, Assigned | Moodle: kassa, HACCP-app en privacy |
| `app-training-kantoor` | Security, Assigned | Moodle: nepfacturen, privacy en bestanden opslaan |
| `app-training-fabriek` | Security, Assigned | Moodle: HACCP-app en werken in de fabriek |
| `app-training-nieuw` | Security, Assigned | Moodle: je eerste dag (account en MFA). Na de eerste week haal je iemand er weer uit |

`app-training-iedereen` en `-monteurs` zijn aangemaakt op 16 december 2026, de andere vier op 17 december. De leden staan bij de testmedewerkers hierboven. Wie in een groep zit, wordt in Moodle automatisch ingeschreven voor de trainingen van die groep. Beheerders in Moodle: AdminKernvers (`AdminBrood@kernvers.netfaro.nl`) en Netfaro IT (gastaccount `info@netfaro.nl`).

Secrets staan alleen in Vaultwarden en op de server zelf, nooit in deze repo.

## Goed om te weten

- Met Entra ID Free koppel je personen aan een app-rol, geen groepen. Groepen aan een rol koppelen kan pas met P1 of P2.
- AD (`intern.kernvers.nl`) en Entra ID zijn nog niet gekoppeld. Een gebruiker maak je dus op twee plekken aan.

---
Laatst bijgewerkt: 16 december 2026
