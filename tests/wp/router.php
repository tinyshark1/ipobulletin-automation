<?php
// Router for `php -S` so WordPress pretty permalinks work: serve real files, send everything else to index.php.
$file = $_SERVER['DOCUMENT_ROOT'] . parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if ($file !== $_SERVER['DOCUMENT_ROOT'] . '/' && is_file($file)) { return false; }
$_SERVER['SCRIPT_NAME'] = '/index.php';
require $_SERVER['DOCUMENT_ROOT'] . '/index.php';
