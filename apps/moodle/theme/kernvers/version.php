<?php
// Thema Kernvers voor Moodle op hk-lms01.
// Boost, met het logo, de kleuren en het lettertype van Kernvers (dezelfde als de HACCP-app).
// 1.1 (18-12-2026): nieuw logo van Kernvers, kleuren navy en oranje.

defined('MOODLE_INTERNAL') || die();

$plugin->component = 'theme_kernvers';
$plugin->version   = 2026121800;
$plugin->requires  = 2026100500; // Moodle 5.3.
$plugin->maturity  = MATURITY_STABLE;
$plugin->release   = '1.1';
$plugin->dependencies = ['theme_boost' => 2026100500];
