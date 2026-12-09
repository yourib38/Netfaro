# Vaultwarden – wachtwoordbeheer

Vaultwarden is een gratis server voor wachtwoordbeheer, die werkt met de apps van Bitwarden. In de PoC is het VM24 (hk-vault01). Medewerkers bewaren en delen er wachtwoorden per afdeling, en inloggen gaat altijd met MFA.

- Kluis: https://hk-vault01.intern.kernvers.nl
- Beheerpagina: https://hk-vault01.intern.kernvers.nl/admin

## Hoe het in elkaar zit

```
browser / app  ──HTTPS 443──▶  Caddy  ──HTTP 80──▶  Vaultwarden
                               (certificaat van Kernvers-CA)
```

- Twee Docker-containers op hk-vault01: `caddy` en `vaultwarden`.
- Caddy regelt HTTPS met een certificaat van onze eigen CA (Kernvers-CA op hk-ca01). Op poort 80 stuurt hij alles door naar HTTPS.
- Vaultwarden is alleen via Caddy bereikbaar.
- Er is geen mailserver. Uitnodigingen gaan dus niet per mail.

## Bestanden op hk-vault01

| Pad | Wat | In deze repo |
|---|---|---|
| `/opt/vaultwarden/compose.yaml` | De twee containers | [configs/vaultwarden/compose.yaml](../../configs/vaultwarden/compose.yaml) |
| `/opt/vaultwarden/Caddyfile` | HTTPS en doorsturen | [configs/vaultwarden/Caddyfile](../../configs/vaultwarden/Caddyfile) |
| `/opt/vaultwarden/.env` | Hash van het admin-wachtwoord | Nee, alleen een [voorbeeld](../../configs/vaultwarden/env.voorbeeld) |
| `/opt/vaultwarden/certs/` | Certificaat en sleutel | Nee |
| `/opt/vaultwarden/vw-data/` | De database met alle kluizen | Nee |

## Belangrijkste instellingen

| Instelling | Waarde | Waarom |
|---|---|---|
| `DOMAIN` | https://hk-vault01.intern.kernvers.nl | Moet precies het adres zijn dat gebruikers intypen |
| `SIGNUPS_ALLOWED` | false | Niemand kan zelf een account aanmaken |
| `INVITATIONS_ALLOWED` | true | Wie uitgenodigd is, kan wel een account aanmaken |
| `ORG_CREATION_USERS` | youri.bochoven@netfaro.nl | Alleen Youri maakt organisaties |
| `PASSWORD_HINTS_ALLOWED` | false | Geen wachtwoordhints |
| `DISABLE_ICON_DOWNLOAD` | true | De server haalt geen icoontjes van websites op |

## Installatie in het kort

1. Debian 13-VM klaarmaken ([hk-vault01](../servers/hk-vault01.md)).
2. Docker installeren uit de officiële Docker-repository.
3. Map maken: `sudo mkdir -p /opt/vaultwarden/certs`
4. Admin-wachtwoord maken, er een hash van maken en die in `.env` zetten:
```
openssl rand -base64 24
sudo docker run --rm -it vaultwarden/server /vaultwarden hash
```
5. `compose.yaml` en `Caddyfile` uit deze repo in `/opt/vaultwarden` zetten.
6. Certificaat aanvragen bij Kernvers-CA (zie hieronder).
7. Starten:
```
cd /opt/vaultwarden
sudo docker compose up -d
sudo docker compose ps
```

## Certificaat

Op hk-vault01:

```
cd /opt/vaultwarden/certs
N=hk-vault01.intern.kernvers.nl
sudo openssl req -new -newkey rsa:2048 -nodes -keyout hk-vault01.key -out hk-vault01.csr -subj "/CN=$N" -addext "subjectAltName=DNS:$N"
sudo chmod 600 hk-vault01.key
```

Daarna op hk-ca01 het certificaat uitgeven (zie [hk-ca01](../servers/hk-ca01.md)) en terug op hk-vault01:

```
cd /opt/vaultwarden/certs
sudo openssl x509 -in /tmp/hk-vault01.cer -out hk-vault01.crt
openssl x509 -in hk-vault01.crt -noout -subject -issuer
cd /opt/vaultwarden
sudo docker compose restart caddy
```

Het certificaat van de Web Server-template is 2 jaar geldig. Controleer de einddatum met `openssl x509 -in hk-vault01.crt -noout -enddate`.

## Bijwerken

```
cd /opt/vaultwarden
sudo docker compose pull
sudo docker compose up -d
```

## Back-up

De hele VM gaat mee in de back-up van Veeam. Alle kluizen staan in `/opt/vaultwarden/vw-data`.

## Meer

- [Gebruik: accounts, MFA, organisaties en apps](gebruik.md)
- Vaultwarden-wiki: https://github.com/dani-garcia/vaultwarden/wiki

## Nog controleren

- [ ] Of VM 124 in de Veeam-job zit en er een back-up is gelukt.

---
Laatst bijgewerkt: 9 december 2026
