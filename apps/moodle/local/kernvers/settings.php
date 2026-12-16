<?php
// Instelling: na hoeveel dagen een herinnering.

defined('MOODLE_INTERNAL') || die();

if ($hassiteconfig) {
    $settings = new admin_settingpage('local_kernvers', get_string('pluginname', 'local_kernvers'));
    $ADMIN->add('localplugins', $settings);

    $settings->add(new admin_setting_configtext(
        'local_kernvers/herinneringdagen',
        get_string('herinneringdagen', 'local_kernvers'),
        get_string('herinneringdagen_desc', 'local_kernvers'),
        7,
        PARAM_INT
    ));
}
