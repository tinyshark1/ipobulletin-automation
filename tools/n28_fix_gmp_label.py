"""Update GMP label in front-page.php."""

path = "wp-theme/ipobulletin-v4/front-page.php"
with open(path, "r", encoding="utf-8") as f:
    c = f.read()

target = '<span class="metric-label">GMP (unofficial)</span>'
replacement = '<span class="metric-label"><?php echo esc_html( function_exists( \'ipob_gmp_provenance_label\' ) ? ipob_gmp_provenance_label( $ipo[\'sources_n\'] ?? 0, $ipo[\'gmp_updated\'] ?? \'\' ) : \'Unofficial GMP\' ); ?></span>'

assert target in c, f"Target '{target}' not found"
c = c.replace(target, replacement, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(c)

print("Updated Unofficial GMP label in front-page.php")
