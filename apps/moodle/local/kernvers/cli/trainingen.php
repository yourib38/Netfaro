<?php
// Maakt de trainingen van Kernvers aan in Moodle, uit de map apps/moodle/trainingen.
// Per training: een cursus in de categorie Trainingen, de lessen (pagina's), een toets (vragen uit toets.gift),
// voltooiing (de training is klaar als de toets gehaald is) en inschrijving via een cohort.
// Het cohort heet zoals de groep in Entra ID (app-training-...). Koppel die groep in local_o365 aan het cohort.
// Een training hoort bij één groep ("groep") of bij meer groepen ("groepen": [...]).
//
// Gebruik (op hk-lms01):
//   sudo -u www-data php /var/www/moodle/public/local/kernvers/cli/trainingen.php --map=/opt/kernvers/trainingen
//
// Een training die al bestaat (zelfde korte naam) wordt niet aangeraakt.

define('CLI_SCRIPT', true);

require(__DIR__ . '/../../../config.php');
require_once($CFG->libdir . '/clilib.php');
require_once($CFG->libdir . '/completionlib.php');
require_once($CFG->libdir . '/resourcelib.php');
require_once($CFG->dirroot . '/course/lib.php');
require_once($CFG->dirroot . '/cohort/lib.php');
require_once($CFG->dirroot . '/mod/quiz/locallib.php');
require_once($CFG->dirroot . '/question/format.php');
require_once($CFG->dirroot . '/question/format/gift/format.php');
require_once($CFG->dirroot . '/completion/criteria/completion_criteria_activity.php');
require_once($CFG->dirroot . '/completion/completion_aggregation.php');

[$opties, $onbekend] = cli_get_params(
    ['map' => '/opt/kernvers/trainingen', 'help' => false],
    ['h' => 'help']
);
if ($opties['help'] || $onbekend) {
    echo "Maakt de trainingen van Kernvers aan.\n\n";
    echo "  --map=MAP   map met de trainingen (standaard /opt/kernvers/trainingen)\n";
    exit($onbekend ? 1 : 0);
}
$map = rtrim($opties['map'], '/');
if (!is_dir($map)) {
    cli_error("Map niet gevonden: $map");
}

\core\cron::setup_user();
$generator = \core\test\testing_util::get_data_generator();

// Categorie Trainingen.
$categorie = $DB->get_record('course_categories', ['idnumber' => \local_kernvers\meldingen::CATEGORIE]);
if (!$categorie) {
    $categorie = \core_course_category::create([
        'name' => 'Trainingen',
        'idnumber' => \local_kernvers\meldingen::CATEGORIE,
        'description' => '<p>Trainingen over veilig werken voor medewerkers van Kernvers.</p>',
        'descriptionformat' => FORMAT_HTML,
    ]);
    cli_writeln("Categorie Trainingen gemaakt.");
}
$categorieid = $categorie->id;

$studentrol = $DB->get_field('role', 'id', ['shortname' => 'student'], MUST_EXIST);
$mappen = glob($map . '/*/training.json');
natsort($mappen); // 2-... voor 10-...

foreach ($mappen as $jsonbestand) {
    $dir = dirname($jsonbestand);
    $t = json_decode(file_get_contents($jsonbestand));
    if (!$t) {
        cli_error("Kan $jsonbestand niet lezen.");
    }

    // Cohorten, ook als de training al bestaat. Eén per groep.
    $groepen = !empty($t->groepen) ? $t->groepen : [$t->groep];
    $cohorten = [];
    foreach ($groepen as $groep) {
        $cohort = $DB->get_record('cohort', ['idnumber' => $groep, 'contextid' => context_system::instance()->id]);
        if (!$cohort) {
            $cohort = (object) [
                'contextid' => context_system::instance()->id,
                'name' => $groep,
                'idnumber' => $groep,
                'description' => 'Wie in de groep ' . $groep . ' in Entra ID zit, krijgt de trainingen van deze groep.',
                'descriptionformat' => FORMAT_PLAIN,
            ];
            $cohort->id = cohort_add_cohort($cohort);
            cli_writeln("Cohort $groep gemaakt.");
        }
        $cohorten[$groep] = $cohort;
    }

    if ($DB->record_exists('course', ['shortname' => $t->korte_naam])) {
        cli_writeln("Training \"$t->naam\" bestaat al, overgeslagen.");
        continue;
    }

    // De cursus. Gaat er onderweg iets mis, dan gaat de halve training weer weg.
    $course = null;
    try {
        $course = create_course((object) [
            'category' => $categorieid,
            'fullname' => $t->naam,
            'shortname' => $t->korte_naam,
            'idnumber' => $t->korte_naam,
            'summary' => $t->samenvatting,
            'summaryformat' => FORMAT_HTML,
            'format' => 'topics',
            'numsections' => 2,
            'enablecompletion' => 1,
            'newsitems' => 0,
            'showcompletionconditions' => 1,
            'startdate' => usergetmidnight(time()),
            'enddate' => 0,
            'visible' => 1,
        ]);
        course_update_section($course, $DB->get_record('course_sections', ['course' => $course->id, 'section' => 0]),
            ['name' => 'Over deze training', 'summary' => $t->samenvatting, 'summaryformat' => FORMAT_HTML]);
        course_update_section($course, $DB->get_record('course_sections', ['course' => $course->id, 'section' => 1]),
            ['name' => 'Lessen']);
        course_update_section($course, $DB->get_record('course_sections', ['course' => $course->id, 'section' => 2]),
            ['name' => 'Toets']);

        // Lessen: een pagina per les. Klaar als je hem hebt bekeken.
        foreach ($t->lessen as $les) {
            $generator->create_module('page', [
                'course' => $course->id,
                'section' => 1,
                'name' => $les->titel,
                'intro' => '',
                'content' => file_get_contents($dir . '/' . $les->bestand),
                'contentformat' => FORMAT_HTML,
                'display' => RESOURCELIB_DISPLAY_OPEN,
                'printintro' => 0,
                'printlastmodified' => 0,
                'completion' => COMPLETION_TRACKING_AUTOMATIC,
                'completionview' => 1,
            ]);
        }

        // Toets. Eén punt per vraag. Klaar als je genoeg goed hebt.
        $gift = $dir . '/' . $t->toets->bestand;
        $aantal = preg_match_all('/^::/m', file_get_contents($gift));
        $quiz = $generator->create_module('quiz', [
            'course' => $course->id,
            'section' => 2,
            'name' => $t->toets->titel,
            'intro' => $t->toets->uitleg,
            'introformat' => FORMAT_HTML,
            'grade' => $aantal,
            'gradepass' => $t->toets->nodig_goed,
            'questionsperpage' => 0,
            'shuffleanswers' => 1,
            'preferredbehaviour' => 'deferredfeedback',
            'attempts' => 0,
            'grademethod' => QUIZ_GRADEHIGHEST,
            'decimalpoints' => 0,
            'completion' => COMPLETION_TRACKING_AUTOMATIC,
            'completionusegrade' => 1,
            'completionpassgrade' => 1,
            'overallfeedbacks' => [
                ['mingrade' => $t->toets->nodig_goed, 'maxgrade' => $aantal + 1,
                    'feedbacktext' => '<p>Gehaald. Goed gedaan!</p>'],
                ['mingrade' => 0, 'maxgrade' => $t->toets->nodig_goed,
                    'feedbacktext' => '<p>Nog niet gehaald. Lees bij de vragen die fout gingen de uitleg, en probeer het nog een keer.</p>'],
            ],
        ]);
        $quizcontext = context_module::instance($quiz->cmid);

        // Vragen uit toets.gift in de vragenbank van de toets zetten.
        $vragencategorie = question_get_default_category($quizcontext->id, true);
        $import = new qformat_gift();
        $import->setCategory($vragencategorie);
        $import->setContexts([$quizcontext]);
        $import->setCourse($course);
        $import->setFilename($gift);
        $import->setRealfilename(basename($gift));
        $import->setMatchgrades('error');
        $import->setCatfromfile(false);
        $import->setContextfromfile(false);
        $import->setStoponerror(true);
        ob_start();
        $gelukt = $import->importpreprocess() && $import->importprocess() && $import->importpostprocess();
        $uitvoer = ob_get_clean();
        if (!$gelukt || count($import->questionids) != $aantal) {
            echo strip_tags($uitvoer);
            cli_error("Vragen importeren mislukt voor \"$t->naam\".");
        }
        $quizrecord = $DB->get_record('quiz', ['id' => $quiz->id]);
        $quizrecord->cmid = $quiz->cmid;
        foreach ($import->questionids as $vraagid) {
            quiz_add_quiz_question($vraagid, $quizrecord, 0, 1);
        }
        \mod_quiz\quiz_settings::create($quiz->id)->get_grade_calculator()->recompute_quiz_sumgrades();

        // Voltooiing van de training: de toets gehaald.
        $criterium = new completion_criteria_activity();
        $instellingen = (object) ['id' => $course->id, 'criteria_activity' => [$quiz->cmid => 1]];
        $criterium->update_config($instellingen);
        $samen = new completion_aggregation(['course' => $course->id, 'criteriatype' => null]);
        $samen->setMethod(COMPLETION_AGGREGATION_ALL);
        $samen->save();

        // Inschrijven via de cohorten (wie in een van de groepen zit, komt erin).
        foreach ($cohorten as $groep => $cohort) {
            enrol_get_plugin('cohort')->add_instance($course, [
                'customint1' => $cohort->id,
                'customint2' => 0,
                'roleid' => $studentrol,
                'name' => $groep,
            ]);
        }

        rebuild_course_cache($course->id, true);
    } catch (\Throwable $e) {
        if ($course) {
            delete_course($course, false);
        }
        cli_error("Training \"$t->naam\" maken mislukt: " . $e->getMessage());
    }
    cli_writeln("Training \"$t->naam\" gemaakt: " . count($t->lessen) . " lessen, toets met $aantal vragen "
        . "(gehaald bij {$t->toets->nodig_goed} goed), inschrijving via cohort " . implode(' en ', array_keys($cohorten)) . '.');
}

// Volgorde in de categorie gelijk aan de mappen (1, 2, ... 10). Moodle zet een nieuwe cursus anders bovenaan.
$vorige = 0;
foreach ($mappen as $jsonbestand) {
    $t = json_decode(file_get_contents($jsonbestand));
    $courseid = $DB->get_field('course', 'id', ['shortname' => $t->korte_naam, 'category' => $categorieid]);
    if ($courseid) {
        course_change_sortorder_after_course($courseid, $vorige);
        $vorige = $courseid;
    }
}

// Inschrijvingen van de cohorten bijwerken.
require_once($CFG->dirroot . '/enrol/cohort/locallib.php');
enrol_cohort_sync(new null_progress_trace());
cli_writeln('Klaar.');
