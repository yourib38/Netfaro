<?php
// Kernvers voor Moodle op hk-lms01: meldingen bij een nieuwe training en herinneringen,
// en de scripts die Moodle inrichten en de trainingen aanmaken (map cli).

defined('MOODLE_INTERNAL') || die();

$plugin->component = 'local_kernvers';
$plugin->version   = 2026121600;
$plugin->requires  = 2026100500; // Moodle 5.3.
$plugin->maturity  = MATURITY_STABLE;
$plugin->release   = '1.0';
