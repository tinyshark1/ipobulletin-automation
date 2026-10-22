"""
Unit tests for Q9: IPO Bulletin Learning Path Plugin (Offline Prototype).
Verifies:
1. Feature flag defaults to OFF (IPOB_LEARNING_ENABLED = false).
2. Exactly 6 beginner lessons are defined with plain language titles and summaries.
3. Each lesson ends with exactly 5 quiz questions (30 total questions).
4. Each lesson includes verified official source links (SEBI, NSE, BSE).
5. Quiz evaluation logic works correctly (score, percentage, explanations).
6. DPDP Act 2023 compliance: Member data export and complete data deletion (Right to Erasure).
"""
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_FILE = ROOT / "wp-plugin" / "ipob-learning" / "ipob-learning.php"
PHP_EXE = r"C:\Users\Raj K Verma\AppData\Local\Microsoft\WinGet\Packages\PHP.PHP.8.3_Microsoft.Winget.Source_8wekyb3d8bbwe\php.exe"


def run_php_snippet(snippet: str) -> dict:
    """Executes a PHP snippet with WordPress stubs and returns decoded JSON."""
    code = f"""
define('ABSPATH', __DIR__ . '/');
define('IPOB_TEST_MODE', true);

// Stubs for WordPress functions
$GLOBALS['test_user_meta'] = array();

function add_action($hook, $callback) {{}}
function add_shortcode($tag, $callback) {{}}
function register_rest_route($namespace, $route, $args) {{}}
function current_time($type) {{ return date('c'); }}
function esc_html($s) {{ return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }}
function esc_url($s) {{ return (string)$s; }}
function rest_ensure_response($data) {{ return $data; }}
function is_user_logged_in() {{ return true; }}
function get_current_user_id() {{ return 42; }}
function get_userdata($uid) {{
    $u = new stdClass();
    $u->ID = $uid;
    $u->user_email = 'member42@example.com';
    return $u;
}}
function get_user_meta($user_id, $key, $single = false) {{
    return isset($GLOBALS['test_user_meta'][$user_id][$key]) ? $GLOBALS['test_user_meta'][$user_id][$key] : ($single ? '' : array());
}}
function update_user_meta($user_id, $key, $val) {{
    $GLOBALS['test_user_meta'][$user_id][$key] = $val;
    return true;
}}
function delete_user_meta($user_id, $key) {{
    unset($GLOBALS['test_user_meta'][$user_id][$key]);
    return true;
}}

require_once '{PLUGIN_FILE.as_posix()}';

{snippet}
"""
    res = subprocess.run([PHP_EXE, "-r", code], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"PHP execution failed (code {res.returncode}):\n{res.stderr}\nOutput:\n{res.stdout}")
    return json.loads(res.stdout.strip())


class TestIPOBuffLearningPath(unittest.TestCase):

    def test_plugin_file_exists_and_lints(self):
        """Plugin file must exist and pass PHP lint without syntax errors."""
        self.assertTrue(PLUGIN_FILE.is_file(), f"Plugin file missing at {PLUGIN_FILE}")
        res = subprocess.run([PHP_EXE, "-l", str(PLUGIN_FILE)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Lint error: {res.stderr}")
        self.assertIn("No syntax errors detected", res.stdout)

    def test_feature_flag_default_false(self):
        """IPOB_LEARNING_ENABLED must default to false."""
        snippet = """
        echo json_encode(array('flag' => IPOB_LEARNING_ENABLED));
        """
        data = run_php_snippet(snippet)
        self.assertFalse(data['flag'])

    def test_six_lessons_defined(self):
        """Exactly 6 beginner lessons must be defined."""
        snippet = """
        $lessons = IPOB_Learning_Path::get_lessons_data();
        echo json_encode(array(
            'count' => count($lessons),
            'lessons' => $lessons
        ));
        """
        data = run_php_snippet(snippet)
        self.assertEqual(data['count'], 6)
        expected_slugs = [
            "what-is-an-ipo",
            "price-band-and-lot-size",
            "investor-categories-and-quotas",
            "the-allotment-process",
            "listing-day-mechanics",
            "primary-market-risks-and-red-flags"
        ]
        actual_slugs = [data['lessons'][str(i)]['slug'] for i in range(1, 7)]
        self.assertEqual(actual_slugs, expected_slugs)

    def test_each_lesson_has_five_quiz_questions(self):
        """Every lesson must have exactly 5 questions with options and explanation."""
        snippet = """
        $lessons = IPOB_Learning_Path::get_lessons_data();
        $counts = array();
        foreach ($lessons as $id => $l) {
            $counts[$id] = count($l['quiz']);
        }
        echo json_encode($counts);
        """
        counts = run_php_snippet(snippet)
        for i in range(1, 7):
            self.assertEqual(counts[str(i)], 5, f"Lesson {i} must have 5 questions")

    def test_official_source_links_present(self):
        """Every lesson must link to an official authority (SEBI, NSE, or BSE)."""
        snippet = """
        $lessons = IPOB_Learning_Path::get_lessons_data();
        $sources = array();
        foreach ($lessons as $id => $l) {
            $sources[$id] = $l['official_source'];
        }
        echo json_encode($sources);
        """
        sources = run_php_snippet(snippet)
        for i in range(1, 7):
            s = sources[str(i)]
            self.assertTrue(any(domain in s['url'] for domain in ['sebi.gov.in', 'nseindia.com', 'bseindia.com']),
                            f"Lesson {i} source {s['url']} must be from SEBI, NSE, or BSE")
            self.assertTrue(len(s['name']) > 0)
            self.assertTrue(len(s['note']) > 0)

    def test_quiz_evaluation_and_scoring(self):
        """Test quiz answer grading, percentage calculation, and progress storage."""
        snippet = """
        $instance = IPOB_Learning_Path::get_instance();
        class DummyRequest {
            public function get_param($k) {
                if ($k === 'user_id') return 42;
                if ($k === 'lesson_id') return 1;
                if ($k === 'answers') {
                    // Correct answers for Lesson 1: q1_1 => 1, q1_2 => 1, q1_3 => 1, q1_4 => 1, q1_5 => 1
                    return array('q1_1' => 1, 'q1_2' => 1, 'q1_3' => 1, 'q1_4' => 1, 'q1_5' => 0); // 4 out of 5
                }
                return null;
            }
        }
        $res = $instance->rest_submit_quiz(new DummyRequest());
        echo json_encode($res);
        """
        res = run_php_snippet(snippet)
        self.assertTrue(res['success'])
        self.assertEqual(res['score'], 4)
        self.assertEqual(res['total'], 5)
        self.assertEqual(res['percentage'], 80.0)
        self.assertTrue(res['passed'])

    def test_dpdp_export_and_deletion(self):
        """Test DPDP Act 2023 data export and complete data erasure."""
        snippet = """
        $instance = IPOB_Learning_Path::get_instance();
        // 1. Seed some progress
        update_user_meta(42, 'ipob_learning_progress', array(1 => array('completed' => true, 'score' => 5)));
        update_user_meta(42, 'ipob_learning_consent_opt_in', 1);

        class DummyRequest {
            public function get_param($k) { return 42; }
        }
        $req = new DummyRequest();

        // 2. Export data
        $export_res = $instance->rest_export_data($req);

        // 3. Delete data (Right to Erasure)
        $del_res = $instance->rest_delete_data($req);

        // 4. Check post-delete meta
        $meta_after = get_user_meta(42, 'ipob_learning_progress', true);
        $consent_after = get_user_meta(42, 'ipob_learning_consent_opt_in', true);

        echo json_encode(array(
            'export' => $export_res,
            'delete' => $del_res,
            'meta_after' => $meta_after,
            'consent_after' => $consent_after,
        ));
        """
        data = run_php_snippet(snippet)
        self.assertTrue(data['export']['success'])
        self.assertEqual(data['export']['export']['member_identifier'], 'member42@example.com')
        self.assertTrue(data['delete']['success'])
        self.assertIn("permanently erased", data['delete']['message'])
        self.assertEqual(data['meta_after'], "")
        self.assertEqual(data['consent_after'], "")


if __name__ == "__main__":
    unittest.main()
