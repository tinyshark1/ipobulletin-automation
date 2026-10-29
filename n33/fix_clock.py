import pathlib

p = pathlib.Path('tests/test_part3_lists.php')
s = p.read_text(encoding='utf-8')
target = "date( 'Y-m-d', strtotime( '-5 days' ) )"
repl = "date( 'Y-m-d', strtotime( $GLOBALS['FIXED_TODAY'] . ' -5 days' ) )"
if target in s:
    p.write_text(s.replace(target, repl), encoding='utf-8')
    print("Fixed target successfully")
else:
    print("Target not found")
