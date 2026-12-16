<?php
// Melding sturen zodra iemand in een training wordt ingeschreven (ook via de groep in Entra ID).

defined('MOODLE_INTERNAL') || die();

$observers = [
    [
        'eventname' => '\core\event\user_enrolment_created',
        'callback' => '\local_kernvers\meldingen::ingeschreven',
    ],
];
