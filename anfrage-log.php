<?php
/**
 * Erfasst Anfragen, die der Anfrage-Assistent per WhatsApp verschickt.
 * Der Besucher sendet die Nachricht selbst in WhatsApp; parallel landet die
 * Zusammenfassung mit Anfragenummer in der Übersicht /admin/anfragen.php,
 * und wir bekommen eine E-Mail an info@ (wie beim Formular über kontakt.php) –
 * so geht keine Anfrage verloren, auch wenn der Besucher WhatsApp nicht abschickt.
 * Mit "weg": "rueckruf" (Knopf „Rückruf anfordern“ im Assistenten, ohne WhatsApp) wird die Anfrage
 * als „Rückruf-Assistent“ gespeichert – sonst „WhatsApp-Assistent“.
 * "einstieg" (nur Werte aus LOG_EINSTIEGE): gewählter Weg im Assistenten (Schnell-Anfrage, Produkt konfigurieren,
 * Großprojekt) oder das Werkzeug (Konfigurator, Genehmigungs-Check, Druckdaten-Check, über fertig.js) – steht in
 * den Daten, in der E-Mail an uns und bei Werkzeugen in der Quelle. Großprojekt: zusätzlich "standorte", "regionen"
 * (alle gewählten Regionen – gewinnen bei der Zuordnung gegen die Herkunftsseite). Messestand-3D-Planer: "messestand-3d".
 * "quelle_kunde" (freiwillig): Antwort auf „Wie sind Sie auf uns aufmerksam geworden?“ – nur Werte aus ANF_QUELLEN_KUNDE.
 * Gespeichert werden Einstieg, technischer Kanal (whatsapp bzw. rueckruf) und die Antwort des Kunden getrennt.
 * Antwort: JSON {"nr": "ANF-2026-0001", "t": "…"} (t = persönlicher Status-Schlüssel, nur für den Browser des Kunden) oder {"nr": ""}.
 * Schutz: nur POST von der eigenen Website (Origin/Referer, wenn vorhanden), Honeypot, Mindestzeit
 * (auch wenn _t fehlt), 10 Meldungen pro Stunde und IP, 40 pro Stunde insgesamt, Längenlimits,
 * Name und Telefonnummer oder gültige E-Mail-Adresse erforderlich.
 */

declare(strict_types=1);

require_once __DIR__ . '/inc/schutz.php';

header('Content-Type: application/json; charset=UTF-8');
header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');

const LOG_JE_IP     = 10;   // Meldungen je Stunde und IP
const LOG_GESAMT    = 40;   // Meldungen je Stunde insgesamt (Schutz vor Fluten mit wechselnden IPs)
const LOG_MIN_MS    = 3000; // so schnell füllt kein Mensch den Assistenten aus
// Erlaubte Einstiege (Schlüssel aus assistent.js bzw. fertig.js) => Anzeige
const LOG_EINSTIEGE = ['schnell' => 'Schnell-Anfrage', 'produkt' => 'Produkt konfigurieren', 'grossprojekt' => 'Großprojekt / mehrere Standorte',
                       'konfigurator' => 'Konfigurator', 'genehmigung' => 'Genehmigungs-Check', 'druckcheck' => 'Druckdaten-Check',
                       'messestand-3d' => 'Messestand-3D-Planer'];
const LOG_WERKZEUGE = ['konfigurator', 'genehmigung', 'druckcheck', 'messestand-3d'];

function antwort(string $nr = '', int $code = 200): void
{
    http_response_code($code);
    echo json_encode(['nr' => $nr]);
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') antwort('', 405);
if (!masar_herkunft_ok()) antwort('', 403);

$roh = (string) file_get_contents('php://input', false, null, 0, 20000);
$d = json_decode($roh, true);
if (!is_array($d)) antwort('', 400);

$f = static fn(string $k, int $n = 300): string => is_string($d[$k] ?? null) ? mb_substr(trim(str_replace(["\r", "\0"], '', $d[$k])), 0, $n) : '';

// Honeypot und Mindestzeit: Der Assistent sendet die Ladezeit der Seite (Millisekunden seit 1970).
// Fehlt sie, ist sie keine Zahl oder liegt sie weniger als 3 Sekunden zurück, wird nichts gespeichert.
// Liegt sie in der Zukunft (Uhr des Geräts geht vor), lässt sich die Zeit nicht prüfen – nur grob unplausible Werte zählen dann als Bot.
if ($f('_honey') !== '') antwort('');
$t = $f('_t', 20);
if (!ctype_digit($t)) antwort('');
$vergangen = (int) floor(microtime(true) * 1000) - (int) $t;
if (($vergangen >= 0 && $vergangen < LOG_MIN_MS) || $vergangen < -86400000) antwort('');

// Begrenzung je IP (zählt jeden Aufruf, auch unvollständige)
if (masar_grenze('wa_ip', masar_ip(), LOG_JE_IP, 3600)) antwort('', 429);

$name = $f('name', 120);
if (mb_strlen($name) < 2) antwort('', 422);
$telefon = $f('telefon', 60);
$email = str_replace("\n", ' ', $f('email', 160));
$email_ok = $email !== '' && (bool) filter_var($email, FILTER_VALIDATE_EMAIL);
$tel_ok = strlen(preg_replace('/\D/', '', $telefon) ?? '') >= 6;
if (!$tel_ok && !$email_ok) antwort('', 422);   // ohne Telefonnummer oder gültige E-Mail können wir uns nicht melden

// Gesamtgrenze erst nach der Prüfung: abgelehnte, unvollständige Aufrufe verbrauchen das gemeinsame Kontingent nicht
if (masar_grenze('wa_alle', 'alle', LOG_GESAMT, 3600)) antwort('', 429);

// Seite: vom Assistenten mitgeschickter Pfad (nur eigene Seiten), sonst Referer – aber nur von der eigenen Website
$pfad = $f('seite', 160);
$referer = mb_substr((string) ($_SERVER['HTTP_REFERER'] ?? ''), 0, 200);
$seite = preg_match('~^/[A-Za-z0-9/_.-]{0,150}$~', $pfad) ? 'https://masar-werbeagentur.de' . $pfad
       : (preg_match('~^https?://~i', $referer) && masar_eigene_url($referer) ? $referer : '');

$einstieg_key = $f('einstieg', 20);
if (!isset(LOG_EINSTIEGE[$einstieg_key])) $einstieg_key = '';
$einstieg = LOG_EINSTIEGE[$einstieg_key] ?? '';
$daten = ['Einstieg' => $einstieg, 'Leistung' => $f('leistung', 200), 'Details' => $f('details', 400), 'Für' => $f('wer', 40), 'Zeitrahmen' => $f('wann', 60),
          'Anzahl Standorte' => $f('standorte', 40), 'Regionen' => $f('regionen', 200)];
$daten = array_filter($daten, static fn(string $w): bool => $w !== '');
if ($email !== '' && !$email_ok) $daten['E-Mail (ungültig, bitte prüfen)'] = $email;   // nicht als Antwortadresse verwenden

$rueckruf = $f('weg', 20) === 'rueckruf';

require_once __DIR__ . '/inc/anfragen.php';
$quelle_kunde = anf_quelle_kunde_key($f('quelle_kunde', 40));
if ($quelle_kunde !== '') $daten['Aufmerksam geworden durch'] = ANF_QUELLEN_KUNDE[$quelle_kunde];
$eintrag = [
    // Spalte „quelle“ hat höchstens 30 Zeichen: „WhatsApp · Messestand-3D“ statt des langen Namens
    'quelle' => $rueckruf ? 'Rückruf-Assistent' : (in_array($einstieg_key, LOG_WERKZEUGE, true) ? 'WhatsApp · ' . ($einstieg_key === 'messestand-3d' ? 'Messestand-3D' : $einstieg) : 'WhatsApp-Assistent'),
    'kanal' => $rueckruf ? 'rueckruf' : 'whatsapp', 'einstieg' => $einstieg_key, 'quelle_kunde' => $quelle_kunde,
    'regionen' => $f('regionen', 200),
    'seite' => $seite,
    'name' => $name, 'firma' => $f('firma', 120), 'email' => $email_ok ? $email : '', 'telefon' => $telefon,
    'ort' => $f('ort', 120), 'leistung' => $f('leistung', 200), 'zusammenfassung' => $f('zusammenfassung', 4000),
    'daten' => $daten,
];
$token = '';
$nr = anf_speichern($eintrag, $token);

// Antwort sofort schicken – der Assistent wartet auf die Nummer, bevor WhatsApp aufgeht. Die E-Mail an uns folgt danach.
http_response_code(200);
echo json_encode($nr !== '' ? ['nr' => $nr, 't' => $token] : ['nr' => '']);
if (function_exists('fastcgi_finish_request')) fastcgi_finish_request();
elseif (function_exists('litespeed_finish_request')) litespeed_finish_request();
else flush();
if ($nr === '') exit;
ignore_user_abort(true);

// ─── E-Mail an info@ (gleicher Aufbau wie die Formular-Mails aus kontakt.php, keine Antwort an den Kunden) ───
$einzeilig = static fn(string $s): string => trim(str_replace(["\r", "\n", "\0"], ' ', $s));
[$stadt] = anf_stadt($eintrag['ort'], $seite, $eintrag['regionen'], $einstieg_key);
$zeilen = [];
foreach (['Ansprechpartner' => $eintrag['name'], 'Firma' => $eintrag['firma'], 'Telefon / WhatsApp' => $eintrag['telefon'], 'E-Mail' => $eintrag['email'],
          'Ort / Standort' => $eintrag['ort']] + $daten as $titel => $wert) {
    if (trim((string) $wert) !== '') $zeilen[] = $titel . ': ' . $wert;
}
$text = 'Anfragenummer: ' . $nr . ' · Stadt: ' . $stadt . "\n\n"
      . ($rueckruf ? "Weg: Rückruf-Assistent – der Kunde wartet auf unseren Rückruf bzw. unsere Nachricht.\n\n"
                   : 'Weg: ' . $eintrag['quelle'] . " – der Kunde hat WhatsApp zum Senden geöffnet. Kommt dort keine Nachricht an, bitte selbst melden.\n\n")
      . implode("\n", $zeilen) . "\n"
      . ($eintrag['zusammenfassung'] !== '' ? "\nZusammenfassung" . ($rueckruf ? '' : ' (wie in der WhatsApp-Nachricht)') . ":\n" . $eintrag['zusammenfassung'] . "\n" : '')
      . "\n---\n"
      . 'Gesendet über: ' . ($seite !== '' ? $seite : 'masar-werbeagentur.de') . "\n"
      . 'Zeitpunkt: ' . date('d.m.Y H:i') . " Uhr\n"
      . 'Übersicht: https://masar-werbeagentur.de/admin/anfragen.php?nr=' . rawurlencode($nr) . "\n";
$betreff = mb_substr('[' . $nr . ' · ' . $einzeilig($stadt) . '] ' . ($rueckruf ? 'Rückruf-Anfrage' : 'WhatsApp-Anfrage') . ($eintrag['leistung'] !== '' ? ': ' . $einzeilig($eintrag['leistung']) : ''), 0, 140);
try {
    if (!anf_mail('info@masar-werbeagentur.de', $betreff, $text, $eintrag['email'])) error_log('anfrage-log: E-Mail zu ' . $nr . ' nicht versendet');
} catch (Throwable $e) {
    error_log('anfrage-log Mail: ' . $e->getMessage());
}
exit;
