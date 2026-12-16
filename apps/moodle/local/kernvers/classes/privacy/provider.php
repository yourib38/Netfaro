<?php
// Privacy: deze plugin onthoudt per training wanneer iemand de laatste herinnering kreeg.

namespace local_kernvers\privacy;

use core_privacy\local\metadata\collection;
use core_privacy\local\request\writer;

/**
 * Privacy voor local_kernvers.
 *
 * @package local_kernvers
 */
class provider implements
    \core_privacy\local\metadata\provider,
    \core_privacy\local\request\user_preference_provider {

    /**
     * Wat er bewaard wordt.
     *
     * @param collection $collection
     * @return collection
     */
    public static function get_metadata(collection $collection): collection {
        $collection->add_user_preference('local_kernvers_herinnering', 'privacy:metadata:herinnering');
        return $collection;
    }

    /**
     * Gegevens van een gebruiker exporteren.
     *
     * @param int $userid
     */
    public static function export_user_preferences(int $userid) {
        $voorkeuren = get_user_preferences(null, null, $userid);
        foreach ($voorkeuren as $naam => $waarde) {
            if (strpos($naam, 'local_kernvers_herinnering_') === 0) {
                writer::export_user_preference('local_kernvers', $naam, userdate((int) $waarde),
                    get_string('privacy:metadata:herinnering', 'local_kernvers'));
            }
        }
    }
}
