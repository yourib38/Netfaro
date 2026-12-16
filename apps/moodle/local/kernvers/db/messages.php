<?php
// Twee soorten meldingen. Standaard per mail én in Moodle (het belletje).
// Medewerkers kunnen het per soort zelf aanpassen bij Voorkeuren → Meldingen.

defined('MOODLE_INTERNAL') || die();

$messageproviders = [
    'nieuwetraining' => [
        'defaults' => [
            'popup' => MESSAGE_PERMITTED + MESSAGE_DEFAULT_ENABLED,
            'email' => MESSAGE_PERMITTED + MESSAGE_DEFAULT_ENABLED,
        ],
    ],
    'herinnering' => [
        'defaults' => [
            'popup' => MESSAGE_PERMITTED + MESSAGE_DEFAULT_ENABLED,
            'email' => MESSAGE_PERMITTED + MESSAGE_DEFAULT_ENABLED,
        ],
    ],
];
