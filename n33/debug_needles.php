<?php
$title = "GMP (grey market premium)";
if ( preg_match( '/^(.+?)\s*\((.+?)\)$/', $title, $m ) ) {
    echo "Matched! Primary: '" . trim($m[1]) . "', Alt: '" . trim($m[2]) . "'\n";
} else {
    echo "Not matched!\n";
}
