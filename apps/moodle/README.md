# Moodle voor Kernvers

Wat Netfaro IT bij Moodle (hk-lms01) heeft gemaakt. `configs/hk-lms01/installeren.sh` zet het neer.

| Map | Wat | Komt op de server in |
|---|---|---|
| `theme/kernvers` | Thema: Boost met het logo, de kleuren en het lettertype van Kernvers (zoals de HACCP-app) | `/var/www/moodle/public/theme/kernvers` |
| `local/kernvers` | Meldingen bij een nieuwe training en herinneringen. In `cli` de scripts die Moodle inrichten en de trainingen aanmaken | `/var/www/moodle/public/local/kernvers` |
| `trainingen` | De trainingen: per map `training.json`, de lessen (`.html`) en de toets (`toets.gift`) | `/opt/kernvers/trainingen` |

Uitleg: [hk-lms01](../../docs/servers/hk-lms01.md).

## Een training toevoegen

1. Maak een map in `trainingen`, bijvoorbeeld `5-thuiswerken`.
2. Zet er een `training.json` in (kijk naar een bestaande), de lessen als `.html` en de vragen in `toets.gift` (GIFT-formaat van Moodle).
3. Gebruik in `training.json` een bestaande groep (`app-training-iedereen` of `app-training-monteurs`), of maak in Entra ID een nieuwe groep aan.
4. Op hk-lms01: `cd ~/Netfaro && git pull`, daarna `cd configs/hk-lms01 && sudo bash installeren.sh`.

In GIFT moet je deze tekens met een `\` ervoor schrijven: `~ = # { } :`.
