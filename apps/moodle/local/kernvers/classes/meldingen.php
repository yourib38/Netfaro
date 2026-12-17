<?php
// Meldingen voor de trainingen van Kernvers.

namespace local_kernvers;

/**
 * Stuurt een melding bij een nieuwe training en herinneringen voor trainingen die nog open staan.
 *
 * Een training is een cursus in de categorie met idnummer 'trainingen'.
 *
 * @package local_kernvers
 */
class meldingen {

    /** Idnummer van de categorie met de trainingen. */
    const CATEGORIE = 'trainingen';

    /**
     * Is deze cursus een training?
     *
     * @param int $courseid
     * @return bool
     */
    public static function is_training(int $courseid): bool {
        global $DB;
        $sql = "SELECT 1
                  FROM {course} c
                  JOIN {course_categories} cc ON cc.id = c.category
                 WHERE c.id = ? AND cc.idnumber = ?";
        return $DB->record_exists_sql($sql, [$courseid, self::CATEGORIE]);
    }

    /**
     * Event: iemand is ingeschreven. Is het een training, dan krijgt hij een melding.
     *
     * @param \core\event\user_enrolment_created $event
     */
    public static function ingeschreven(\core\event\user_enrolment_created $event): void {
        global $DB;
        if (!self::is_training($event->courseid)) {
            return;
        }
        $user = $DB->get_record('user', ['id' => $event->relateduserid, 'deleted' => 0, 'suspended' => 0]);
        if (!$user) {
            return;
        }
        // Een training kan bij meer groepen horen. Zit iemand in twee van die groepen, dan stuur je één melding.
        $inschrijvingen = $DB->count_records_sql(
            "SELECT COUNT(1)
               FROM {user_enrolments} ue
               JOIN {enrol} e ON e.id = ue.enrolid
              WHERE e.courseid = ? AND ue.userid = ?",
            [$event->courseid, $user->id]
        );
        if ($inschrijvingen > 1) {
            return;
        }
        $course = get_course($event->courseid);
        if (!$course->visible) {
            return;
        }
        self::stuur($user, $course, 'nieuwetraining');
    }

    /**
     * Stuur een melding over een training.
     *
     * @param \stdClass $user ontvanger
     * @param \stdClass $course de training
     * @param string $soort 'nieuwetraining' of 'herinnering'
     * @return bool gelukt
     */
    public static function stuur(\stdClass $user, \stdClass $course, string $soort): bool {
        $url = new \moodle_url('/course/view.php', ['id' => $course->id]);
        $a = (object) [
            'naam' => $user->firstname,
            'training' => format_string($course->fullname, true, ['context' => \context_course::instance($course->id)]),
            'link' => $url->out(false),
        ];

        // De tekst in de taal van de ontvanger (Nederlands, Duits of Engels).
        $vorige = force_current_language($user->lang);
        $onderwerp = get_string($soort . '_onderwerp', 'local_kernvers', $a);
        $tekst = get_string($soort . '_tekst', 'local_kernvers', $a);
        $kort = get_string($soort . '_kort', 'local_kernvers', $a);
        $linknaam = get_string('naartraining', 'local_kernvers');
        force_current_language($vorige);

        $bericht = new \core\message\message();
        $bericht->component = 'local_kernvers';
        $bericht->name = $soort;
        $bericht->userfrom = \core_user::get_noreply_user();
        $bericht->userto = $user;
        $bericht->subject = $onderwerp;
        $bericht->fullmessage = $tekst;
        $bericht->fullmessageformat = FORMAT_PLAIN;
        $bericht->fullmessagehtml = text_to_html($tekst, false, false, true);
        $bericht->smallmessage = $kort;
        $bericht->notification = 1;
        $bericht->contexturl = $url;
        $bericht->contexturlname = $linknaam;
        $bericht->courseid = $course->id;

        // Een melding die niet weg kan (bijvoorbeeld de mailserver doet het niet) mag het inschrijven
        // of de taak niet laten mislukken.
        try {
            return (bool) message_send($bericht);
        } catch (\Throwable $e) {
            debugging('Melding niet verstuurd aan ' . $user->id . ': ' . $e->getMessage(), DEBUG_DEVELOPER);
            return false;
        }
    }

    /**
     * Herinneringen: wie een training nog niet heeft afgerond, krijgt elke X dagen een herinnering.
     *
     * @param int $nu tijdstip (voor testen)
     * @return int aantal verstuurde herinneringen
     */
    public static function herinneringen(int $nu): int {
        global $CFG, $DB;
        require_once($CFG->libdir . '/completionlib.php');

        $dagen = (int) get_config('local_kernvers', 'herinneringdagen');
        if ($dagen < 1) {
            $dagen = 7;
        }
        $wacht = $dagen * DAYSECS;

        $cat = $DB->get_record('course_categories', ['idnumber' => self::CATEGORIE]);
        if (!$cat) {
            return 0;
        }

        $verstuurd = 0;
        foreach ($DB->get_records('course', ['category' => $cat->id, 'visible' => 1]) as $course) {
            $voltooiing = new \completion_info($course);
            if (!$voltooiing->is_enabled()) {
                continue;
            }
            // Actieve inschrijvingen, met het moment van inschrijven.
            $sql = "SELECT u.*, MIN(ue.timecreated) AS ingeschreven
                      FROM {user} u
                      JOIN {user_enrolments} ue ON ue.userid = u.id
                      JOIN {enrol} e ON e.id = ue.enrolid
                     WHERE e.courseid = ? AND e.status = ? AND ue.status = ?
                           AND u.deleted = 0 AND u.suspended = 0
                  GROUP BY u.id";
            $deelnemers = $DB->get_records_sql($sql, [$course->id, ENROL_INSTANCE_ENABLED, ENROL_USER_ACTIVE]);
            foreach ($deelnemers as $user) {
                if ($voltooiing->is_course_complete($user->id)) {
                    continue;
                }
                $voorkeur = 'local_kernvers_herinnering_' . $course->id;
                $laatste = (int) get_user_preferences($voorkeur, 0, $user->id);
                $sinds = max($laatste, (int) $user->ingeschreven);
                if ($nu - $sinds < $wacht) {
                    continue;
                }
                unset($user->ingeschreven);
                if (self::stuur($user, $course, 'herinnering')) {
                    set_user_preference($voorkeur, $nu, $user->id);
                    $verstuurd++;
                }
            }
        }
        return $verstuurd;
    }
}
