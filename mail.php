<?php
/**
 * Stillgelegt am 14.12.2026.
 *
 * Hier lag der Versand des alten Mehrschritt-Formulars („masarForm“), das keine Seite mehr benutzt.
 * Er schickte eine automatische Antwort mit frei eingegebenem Text an jede beliebige Adresse
 * (offenes Mail-Relay im Namen von Masar) und enthielt veraltete Firmendaten.
 *
 * Diese Datei verschickt nichts mehr und antwortet immer mit „410 Gone“. Sie bleibt als Platzhalter,
 * damit das nächste „Bereitstellen“ eine alte Kopie auf dem Server sicher überschreibt.
 * Zusätzlich sperrt .htaccess den Aufruf (RewriteRule ^mail\.php$ - [F,L]).
 * Anfragen laufen über kontakt.php (Formular), anfrage-log.php (WhatsApp-Assistent) und termin.php.
 */

declare(strict_types=1);

http_response_code(410);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex, nofollow');
echo json_encode([
    'status'  => 'error',
    'message' => 'Dieses Formular gibt es nicht mehr. Bitte nutzen Sie das Anfrageformular auf masar-werbeagentur.de oder schreiben Sie an info@masar-werbeagentur.de.',
], JSON_UNESCAPED_UNICODE);
