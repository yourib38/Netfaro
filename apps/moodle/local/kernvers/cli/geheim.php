<?php
// Zet een wachtwoord of geheim in Moodle zonder dat het op de opdrachtregel staat
// (wat op de opdrachtregel staat, kan iedereen op de server even zien met ps).
// Het geheim komt via stdin binnen. Wordt gebruikt door configs/hk-lms01/installeren.sh.
//
//   printf '%s' "$WW" | sudo -u www-data php geheim.php --gebruiker=adm-youri
//   printf '%s' "$WW" | sudo -u www-data php geheim.php --instelling=smtppass

define('CLI_SCRIPT', true);

require(__DIR__ . '/../../../config.php');
require_once($CFG->libdir . '/clilib.php');

[$opties, $onbekend] = cli_get_params(['gebruiker' => '', 'instelling' => '', 'help' => false], ['h' => 'help']);
if ($opties['help'] || $onbekend || (!$opties['gebruiker'] && !$opties['instelling'])) {
    echo "Gebruik: geheim.php --gebruiker=NAAM of --instelling=NAAM, met het geheim via stdin.\n";
    exit(1);
}

$geheim = stream_get_contents(STDIN);
if ($geheim === false || $geheim === '') {
    cli_error('Geen geheim ontvangen op stdin.');
}

if ($opties['gebruiker']) {
    $user = $DB->get_record('user', ['username' => $opties['gebruiker'], 'mnethostid' => $CFG->mnet_localhost_id, 'deleted' => 0],
        '*', MUST_EXIST);
    update_internal_user_password($user, $geheim);
    cli_writeln("   Wachtwoord van {$user->username} gezet.");
} else {
    set_config($opties['instelling'], $geheim);
    cli_writeln("   {$opties['instelling']} gezet.");
}
