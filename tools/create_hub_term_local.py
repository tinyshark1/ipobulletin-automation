import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

PHP_CODE = """<?php
require_once __DIR__ . '/wp-load.php';

// Ensure taxonomy 'ipo' is registered
if ( ! taxonomy_exists( 'ipo' ) ) {
    register_taxonomy( 'ipo', array( 'post' ), array(
        'labels' => array( 'name' => 'IPOs' ),
        'public' => true,
        'rewrite' => array( 'slug' => 'ipo' ),
        'has_archive' => true,
    ) );
}

$term = term_exists( 'tata-capital-ipo', 'ipo' );
if ( ! $term ) {
    $t = wp_insert_term( 'Tata Capital Limited', 'ipo', array( 'slug' => 'tata-capital-ipo' ) );
    echo "Created term tata-capital-ipo (ID: " . $t['term_id'] . ")\\n";
} else {
    echo "Term tata-capital-ipo already exists (ID: " . (is_array($term) ? $term['term_id'] : $term) . ")\\n";
}
"""

tfile = WP_DIR / "create_term.php"
tfile.write_text(PHP_CODE, encoding="utf-8")

res = subprocess.run([str(PHP_EXE), str(tfile)], capture_output=True, text=True, cwd=str(WP_DIR))
print(res.stdout)
if tfile.exists():
    tfile.unlink()
