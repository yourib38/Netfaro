# Huisstijl van Kernvers in Odoo: de kleur van de kop, knoppen en kassa wordt navy uit het logo.
# Alleen een SCSS-bestand, geen Python. Daarom kan hij ook via Apps -> Module importeren.
{
    "name": "Kernvers huisstijl",
    "summary": "Kleuren van Kernvers (navy en oranje) in Odoo en de kassa",
    "version": "20.0.1.0.0",
    "category": "Hidden",
    "author": "Netfaro IT",
    "license": "LGPL-3",
    "depends": ["web"],
    "assets": {
        "web._assets_primary_variables": [
            ("before", "web/static/src/scss/primary_variables.scss",
             "kernvers_huisstijl/static/src/scss/kleuren.scss"),
        ],
    },
    "installable": True,
    "application": False,
}
