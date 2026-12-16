<?php
// Geplande taak: herinneringen voor trainingen die nog niet zijn afgerond.

namespace local_kernvers\task;

/**
 * Stuurt herinneringen. Elke werkdag, zie db/tasks.php.
 *
 * @package local_kernvers
 */
class herinneringen extends \core\task\scheduled_task {

    /**
     * Naam van de taak in Moodle.
     *
     * @return string
     */
    public function get_name() {
        return get_string('taakherinneringen', 'local_kernvers');
    }

    /**
     * Voer de taak uit.
     */
    public function execute() {
        $aantal = \local_kernvers\meldingen::herinneringen(time());
        mtrace("  Herinneringen verstuurd: $aantal");
    }
}
