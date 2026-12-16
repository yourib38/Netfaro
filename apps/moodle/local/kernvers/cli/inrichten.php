<?php
// Stelt Moodle op hk-lms01 in zoals in docs/servers/hk-lms01.md staat.
// Wordt gedraaid door configs/hk-lms01/installeren.sh. Opnieuw draaien is veilig.
//
//   sudo -u www-data php /var/www/moodle/public/local/kernvers/cli/inrichten.php

define('CLI_SCRIPT', true);

require(__DIR__ . '/../../../config.php');
require_once($CFG->libdir . '/clilib.php');
require_once($CFG->libdir . '/adminlib.php');

\core\cron::setup_user();

/**
 * Zet een instelling en laat zien wat er veranderde.
 *
 * @param string $naam
 * @param mixed $waarde
 * @param string|null $plugin
 */
function zet(string $naam, $waarde, ?string $plugin = null): void {
    $oud = get_config($plugin ?? 'core', $naam);
    if ((string) $oud !== (string) $waarde) {
        set_config($naam, $waarde, $plugin);
        cli_writeln('   ' . ($plugin ? "$plugin/" : '') . "$naam = $waarde");
    }
}

// Talen: standaard Nederlands, Duits en Engels kunnen gekozen worden.
$talen = new \tool_langimport\controller();
$nodig = array_diff(['nl', 'de'], array_keys(get_string_manager()->get_list_of_translations(true)));
if ($nodig) {
    try {
        $talen->install_languagepacks(array_values($nodig));
        cli_writeln('   Taalpakketten geïnstalleerd: ' . implode(', ', $nodig));
    } catch (\Throwable $e) {
        // Geen reden om de rest niet in te stellen. Later opnieuw draaien, of via
        // Site administration → Language → Language packs.
        cli_writeln('   Taalpakketten (' . implode(', ', $nodig) . ') downloaden mislukt: ' . $e->getMessage());
    }
}
zet('lang', 'nl');
zet('langmenu', 1);
zet('langlist', 'nl,de,en');
zet('timezone', 'Europe/Amsterdam');

// Uiterlijk van Kernvers.
zet('theme', 'kernvers');

// Alleen met inloggen. Geen gasten en geen eigen accounts aanmaken.
zet('forcelogin', 1);
zet('guestloginbutton', 0);
zet('registerauth', '');

// Voltooiing aan (nodig om te zien wie een training af heeft).
zet('enablecompletion', 1);

// Wie uit de groep in Entra ID gaat, wordt in de training uitgeschakeld (niet verwijderd: de voortgang blijft bewaard).
zet('unenrolaction', ENROL_EXT_REMOVED_SUSPEND, 'enrol_cohort');

// Automatische back-up van elke cursus, elke nacht om 02:00, naar de server (naast de back-up van de database).
zet('backup_auto_active', 1, 'backup');
zet('backup_auto_weekdays', '1111111', 'backup');
zet('backup_auto_hour', 2, 'backup');
zet('backup_auto_minute', 0, 'backup');
zet('backup_auto_storage', 1, 'backup');
zet('backup_auto_destination', '/var/backups/moodle/cursussen', 'backup');
zet('backup_auto_max_kept', 10, 'backup');

// Mail. Zonder SMTP-server kan Moodle geen mail versturen, en dan geeft Moodle een foutmelding
// (bijvoorbeeld na het inleveren van een toets). Daarom staat mail uit tot de SMTP-server is ingesteld.
// Meldingen in Moodle zelf (het belletje) werken altijd.
$mail = $DB->get_record('message_processors', ['name' => 'email']);
$mailaan = !empty($CFG->smtphosts) ? 1 : 0;
if ((int) $mail->enabled !== $mailaan) {
    \core_message\api::update_processor_status($mail, $mailaan);
}
cli_writeln('   Mail: ' . ($mailaan ? "aan, via $CFG->smtphosts" : 'uit (nog geen SMTP-server ingesteld)'));

// Volledige namen van trainingen in het kruimelpad, niet de korte namen.
zet('navshowfullcoursenames', 1);

// Beheerders. Naast het nood-account (adm-youri) zijn dit accounts uit Entra ID. Die bestaan in Moodle pas
// na de eerste keer inloggen of de gebruikerssync. Draai dit script daarna opnieuw (installeren.sh doet dat ook).
// Een account telt als het de gebruikersnaam heeft, of (bij inloggen met Microsoft) het mailadres.
$beheerders = [
    'adminbrood@kernvers.netfaro.nl',                     // AdminKernvers
    'info_netfaro.nl#ext#@infonetfaro.onmicrosoft.com',   // Netfaro IT (gastaccount in de tenant)
    'info@netfaro.nl',                                    // Netfaro IT, als Moodle het mailadres als naam gebruikt
];
$admins = array_filter(explode(',', $CFG->siteadmins));
[$innaam, $parnaam] = $DB->get_in_or_equal($beheerders, SQL_PARAMS_NAMED, 'naam');
[$inmail, $parmail] = $DB->get_in_or_equal($beheerders, SQL_PARAMS_NAMED, 'mail');
$sql = "SELECT id, username FROM {user}
         WHERE deleted = 0 AND (LOWER(username) $innaam OR (auth = 'oidc' AND LOWER(email) $inmail))";
foreach ($DB->get_records_sql($sql, $parnaam + $parmail) as $u) {
    if (!in_array($u->id, $admins)) {
        $admins[] = $u->id;
        cli_writeln("   Beheerder gemaakt: $u->username");
    }
}
zet('siteadmins', implode(',', array_unique($admins)));

// Herinneringen voor trainingen: na 7 dagen, en daarna elke 7 dagen.
if (get_config('local_kernvers', 'herinneringdagen') === false) {
    zet('herinneringdagen', 7, 'local_kernvers');
}

theme_reset_all_caches();
purge_all_caches();
cli_writeln('   Moodle is ingesteld.');
