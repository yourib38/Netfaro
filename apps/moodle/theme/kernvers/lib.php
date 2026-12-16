<?php
// Thema Kernvers: SCSS laden.

defined('MOODLE_INTERNAL') || die();

/**
 * De SCSS van Boost, met daarna de aanpassingen voor Kernvers.
 *
 * @param theme_config $theme
 * @return string
 */
function theme_kernvers_get_main_scss_content($theme) {
    global $CFG;
    return file_get_contents($CFG->dirroot . '/theme/boost/scss/preset/default.scss') . "\n"
        . file_get_contents($CFG->dirroot . '/theme/kernvers/scss/kernvers.scss');
}

/**
 * Variabelen die vóór Boost geladen worden: kleuren en lettertype.
 *
 * @param theme_config $theme
 * @return string
 */
function theme_kernvers_get_pre_scss($theme) {
    global $CFG;
    return file_get_contents($CFG->dirroot . '/theme/kernvers/scss/variabelen.scss');
}
