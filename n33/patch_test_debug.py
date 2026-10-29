with open('tests/test_n15_glossary.php', 'r', encoding='utf-8') as f:
    c = f.read()

target = "check( 'allotment is NOT linked inside basis-of-allotment attributes', false === strpos( $out_nest, 'data-term=\"allotment\"' ) );"
replacement = "echo \"OUT_NEST:\\n\" . $out_nest . \"\\n\";\ncheck( 'allotment is NOT linked inside basis-of-allotment attributes', false === strpos( $out_nest, 'data-term=\"allotment\"' ) );"
c = c.replace(target, replacement)

with open('tests/test_n15_glossary.php', 'w', encoding='utf-8') as f:
    f.write(c)
