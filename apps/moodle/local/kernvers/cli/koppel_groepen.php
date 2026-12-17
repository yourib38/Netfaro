<?php
// Koppelt elk cohort app-training-... aan de groep in Entra ID met dezelfde naam (cohortsynchronisatie van local_o365).
// Zo hoef je een nieuwe groep niet met de hand te koppelen in Microsoft 365 → Cohortsynchronisatie.
// Daarna draait de cohortsynchronisatie meteen één keer, zodat de leden er direct in staan.
//
// Gebruik (op hk-lms01, installeren.sh doet dit ook):
//   sudo -u www-data php /var/www/moodle/public/local/kernvers/cli/koppel_groepen.php
//
// Is Entra ID nog niet gekoppeld, dan doet het script niets.

define('CLI_SCRIPT', true);

require(__DIR__ . '/../../../config.php');
require_once($CFG->libdir . '/clilib.php');

if (!\core_component::get_component_directory('local_o365') || !\local_o365\utils::is_connected()) {
    cli_writeln('   Entra ID is nog niet gekoppeld. Groepen koppelen overgeslagen.');
    exit(0);
}

\core\cron::setup_user();

$graph = \local_o365\feature\cohortsync\main::get_unified_api('koppel_groepen');
if (empty($graph)) {
    cli_error('Geen verbinding met Microsoft Graph. Controleer de koppeling met Entra ID.');
}
$sync = new \local_o365\feature\cohortsync\main($graph);

// De lijst met groepen uit Entra ID bijwerken. null = net bijgewerkt (wachttijd), dan de bestaande lijst gebruiken.
ob_start();
$sync->update_groups_cache();
ob_end_clean();

$gekoppeld = [];
foreach ($sync->get_mappings() as $mapping) {
    $gekoppeld[(int) $mapping->moodleid] = true;
}

$cohorten = $DB->get_records_select('cohort', 'contextid = ? AND ' . $DB->sql_like('idnumber', '?'),
    [context_system::instance()->id, 'app-training-%'], 'idnumber');
$nieuw = 0;
foreach ($cohorten as $cohort) {
    if (isset($gekoppeld[(int) $cohort->id])) {
        continue;
    }
    $groep = $DB->get_record('local_o365_groups_cache', ['name' => $cohort->idnumber, 'not_found_since' => 0]);
    if (!$groep) {
        cli_writeln("   Groep $cohort->idnumber bestaat (nog) niet in Entra ID. Maak hem aan en draai dit opnieuw.");
        continue;
    }
    if ($sync->add_mapping($groep->objectid, (int) $cohort->id)) {
        cli_writeln("   Groep $cohort->idnumber gekoppeld aan het cohort met dezelfde naam.");
        $nieuw++;
    }
}
cli_writeln("   Gekoppeld: " . count($gekoppeld) . " al, $nieuw nieuw.");

// Meteen de leden overnemen, niet wachten op de geplande taak (elke 5 minuten).
$taak = \core\task\manager::get_scheduled_task(\local_o365\task\cohortsync::class);
ob_start();
$taak->execute();
ob_end_clean();
cli_writeln('   Leden van de groepen bijgewerkt.');
