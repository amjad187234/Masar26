<?php
/**
 * Zeitgesteuerte Aufgaben des Sekretärs (Erinnerungen, Tages- und Wochenbericht).
 * Hostinger → Erweitert → Cron-Jobs, alle 5 Minuten:
 *   wget -q -O /dev/null "https://masar-werbeagentur.de/cron.php?k=SCHLÜSSEL"
 * Den Schlüssel zeigt /admin/anfragen.php → Einstellungen. Auch per CLI aufrufbar: php cron.php
 *
 * Schlüssel: eigener Eintrag 'cron_key' in kontakt-config.php (läuft auch ohne Telegram: Kunden-Erinnerungen,
 * IndexNow). Der bisherige, aus dem Telegram-Token abgeleitete Schlüssel gilt weiter, damit ein schon
 * eingerichteter Cronjob nicht ausfällt.
 */

declare(strict_types=1);

require_once __DIR__ . '/inc/sekretaer.php';
require_once __DIR__ . '/inc/indexnow.php';

header('Content-Type: text/plain; charset=UTF-8');
header('X-Robots-Tag: noindex');
if (PHP_SAPI !== 'cli') {
    if (!sek_cron_schluessel_ok((string) ($_GET['k'] ?? ''))) { http_response_code(403); exit('403'); }
}
$log = sek_cron();
// Geänderte Seiten an IndexNow melden, sobald sitemap.xml neu ist (nach jedem „Bereitstellen“)
$in = indexnow_auto();
if ($in !== '') { $log[] = $in; }
// KI-Generator (nur wenn seine Datenbank existiert): Inhalte nach 24 Stunden löschen, IP-Hashwerte vom Vortag leeren
if (is_file(__DIR__ . '/data/ki-generator.sqlite')) {
    require_once __DIR__ . '/inc/ki_generator.php';
    kg_db();
}
echo 'ok ' . date('d.m.Y H:i') . ($log ? ': ' . implode(', ', $log) : '') . "\n";
