<?php
// Elke werkdag om 08:30 herinneringen sturen. Het tijdstip pas je aan in Moodle:
// Site administration → Server → Tasks → Scheduled tasks.

defined('MOODLE_INTERNAL') || die();

$tasks = [
    [
        'classname' => '\local_kernvers\task\herinneringen',
        'blocking' => 0,
        'minute' => '30',
        'hour' => '8',
        'day' => '*',
        'month' => '*',
        'dayofweek' => '1-5',
    ],
];
