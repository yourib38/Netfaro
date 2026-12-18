<?php
// Thema Kernvers: het logo van Kernvers, zonder dat iemand het hoeft te uploaden.

namespace theme_kernvers\output;

/**
 * Renderer van Boost, met het logo van Kernvers.
 *
 * @package theme_kernvers
 */
class core_renderer extends \theme_boost\output\core_renderer {

    /**
     * Logo op het inlogscherm (lichte achtergrond): donkere letters.
     *
     * @param int|null $maxwidth
     * @param int $maxheight
     * @return \moodle_url
     */
    public function get_logo_url($maxwidth = null, $maxheight = 200) {
        return $this->image_url('logo-donker', 'theme_kernvers');
    }

    /**
     * Logo in de donkerblauwe kop: korte versie (beeldmerk en Kernvers), lichte letters.
     *
     * @param int $maxwidth
     * @param int $maxheight
     * @return \moodle_url
     */
    public function get_compact_logo_url($maxwidth = 300, $maxheight = 300) {
        return $this->image_url('logo-kort-licht', 'theme_kernvers');
    }

    /**
     * Logo links op het inlogscherm (donkerblauw vlak): volledig logo, lichte letters.
     *
     * @return \moodle_url
     */
    public function kernvers_loginpaneel_logo() {
        return $this->image_url('logo-licht', 'theme_kernvers');
    }
}
