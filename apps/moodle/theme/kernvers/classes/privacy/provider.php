<?php
// Thema Kernvers bewaart geen persoonsgegevens.

namespace theme_kernvers\privacy;

/**
 * Privacy: dit thema slaat niets op.
 *
 * @package theme_kernvers
 */
class provider implements \core_privacy\local\metadata\null_provider {

    /**
     * Uitleg voor de privacypagina.
     *
     * @return string
     */
    public static function get_reason(): string {
        return 'privacy:metadata';
    }
}
