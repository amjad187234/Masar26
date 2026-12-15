<?php
/**
 * Kontaktformular-Handler – Masar Werbeagentur
 *
 * Nimmt die Formulare der Website entgegen und schickt sie an das eigene
 * Postfach. Es ist kein externer Dienst beteiligt: Die Daten verlassen die
 * Hostinger-Umgebung nicht, deshalb ist auch kein Auftragsverarbeitungs-
 * vertrag mit einem Formularanbieter nötig.
 *
 * Schutz gegen Spam: Honeypot-Feld, Mindestzeit zwischen Seitenaufruf und
 * Absenden, einfache Begrenzung pro IP-Adresse. Kein Captcha.
 *
 * Pflicht: Name und eine Kontaktmöglichkeit – Telefonnummer ODER E-Mail-Adresse.
 * Eine angegebene E-Mail-Adresse muss gültig sein; ohne E-Mail gibt es keine Eingangsbestätigung.
 * Kein Einwilligungs-Häkchen als Pflicht: Eine Anfrage ist eine vorvertragliche Maßnahme (Art. 6 Abs. 1 lit. b DSGVO).
 * Formulare, die noch ein Häkchen „consent“ mitschicken, funktionieren unverändert (wird nur vermerkt).
 * Feld „einstieg“ (Anfrage-Assistent): Schnell-Anfrage, Produkt konfigurieren oder Großprojekt / mehrere Standorte;
 * „messestand-3d“ vom 3D-Planer auf messebau-berlin.html. Ohne „einstieg“ = klassisches Formular. Kanal: website-formular.
 * Feld „quelle_kunde“ (freiwillig): „Wie sind Sie auf uns aufmerksam geworden?“ – nur Werte aus ANF_QUELLEN_KUNDE, sonst leer.
 * Feld „regionen“ (Großprojekt): alle gewählten Regionen – gewinnen bei der Zuordnung gegen die Herkunftsseite.
 * Anhang: geprüft in inc/upload.php (Endung + Inhalt, Größe, keine Skripte/Programme, SVG/ZIP-Regeln), nur als
 * Mail-Anhang an info@ – nie gespeichert, nie über die Website ausgeliefert.
 * Danach: /danke.html?nr=…#t=… – der persönliche Status-Schlüssel steht nach „#“ (nie im Server-Protokoll).
 * Fehlerseite mit Grund: /kontakt-fehler.html?grund=angaben|limit|technik
 */

declare(strict_types=1);

require_once __DIR__ . '/inc/schutz.php';   // Mengenbegrenzung mit Dateisperre, IP nur als HMAC, keine Fehlerausgabe

// ─────────────────────────── Konfiguration ───────────────────────────

const EMPFAENGER      = 'info@masar-werbeagentur.de';
const ABSENDER        = 'website@masar-werbeagentur.de';   // muss als Postfach existieren
const KONFIG_DATEI    = __DIR__ . '/kontakt-config.php';
const DANKE_SEITE     = '/danke.html';
const FEHLER_SEITE    = '/kontakt-fehler.html';
const MAX_UPLOAD_MB   = 10;
const MAX_PRO_STUNDE  = 6;      // Anfragen je IP-Adresse
const MIN_SEKUNDEN    = 3;      // schneller ausgefüllt = mit hoher Wahrscheinlichkeit ein Bot

// Erlaubte Endungen und Inhaltsprüfung: inc/upload.php (MASAR_UPLOAD_TYPEN)

// Diese Felder werden nicht als Inhalt ausgegeben (quelle_kunde und einstieg werden geprüft und mit Klartext ergänzt)
const INTERNE_FELDER = ['_subject', '_honey', '_t', 'consent', 'quelle_kunde', 'einstieg'];

// Hübsche Beschriftungen für die Mail
const BESCHRIFTUNG = [
    'firma'      => 'Firma',
    'dienst'     => 'Pflegedienst',
    'praxis'     => 'Praxis',
    'name'       => 'Ansprechpartner',
    'email'      => 'E-Mail',
    'telefon'    => 'Telefon / WhatsApp',
    'ort'        => 'Ort / Standort',
    'branche'    => 'Branche',
    'thema'      => 'Thema',
    'produkt'    => 'Produkt',
    'wann'       => 'Zeitrahmen',
    'groesse'    => 'Größe',
    'nachricht'  => 'Nachricht',
    'betreff'    => 'Betreff',
    'bereich'    => 'Bereich',
    'art'        => 'Art',
    'leistung'   => 'Leistung',
    'anzahl'     => 'Anzahl Bildschirme',
    'anzahl_fahrzeuge' => 'Anzahl Fahrzeuge',
    'folie'      => 'Folien-Art',
    'design'     => 'Design-Leistung',
    'schild'     => 'Schild-Art',
    'beschreibung' => 'Beschreibung',
    'bestehende_seite' => 'Bestehende Website',
    'anlass'     => 'Häufigster Anlass',
    'pvs'        => 'Praxisverwaltungssystem',
    'daten'      => 'Personenbezogene Daten betroffen',
    'einstieg'   => 'Einstieg',
    'standorte'  => 'Anzahl Standorte',
    'regionen'   => 'Regionen',
    'stichtag'   => 'Fester Termin',
    'quelle_kunde' => 'Aufmerksam geworden durch',
];

// ─────────────────────────── Hilfsfunktionen ───────────────────────────

function weiter(string $ziel)
{
    header('Location: ' . $ziel, true, 303);
    exit;
}

/** Entfernt Zeilenumbrüche – schützt vor Header-Injection. */
function einzeilig(string $wert): string
{
    return trim(str_replace(["\r", "\n", "\0"], ' ', $wert));
}

function feldwert(string $name): string
{
    return isset($_POST[$name]) && is_string($_POST[$name]) ? trim($_POST[$name]) : '';
}

/** Einfache Mengenbegrenzung je IP-Adresse, ohne Datenbank (Datei mit Sperre, IP nur als HMAC). */
function zu_viele_anfragen(): bool
{
    return masar_grenze('form', masar_ip(), MAX_PRO_STUNDE, 3600);
}

/** Telefonnummer brauchbar? Nur Ziffern, Leerzeichen und + ( ) / . - , 6 bis 20 Ziffern. */
function telefon_ok(string $tel): bool
{
    $ziffern = strlen(preg_replace('/\D/', '', $tel) ?? '');
    return (bool) preg_match('~^[0-9+()/. -]{6,40}$~', $tel) && $ziffern >= 6 && $ziffern <= 20;
}

// ─────────────────────────── Ablauf ───────────────────────────

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    weiter('/');
}

// Herkunft: Formulare fremder Websites dürfen keine Anfragen (und keine Eingangsbestätigung an fremde Adressen) auslösen.
// Fehlen Origin und Referer ganz, wird nichts blockiert (masar_herkunft_ok in inc/schutz.php).
if (!masar_herkunft_ok()) {
    weiter(FEHLER_SEITE . '?grund=technik');
}

// 1. Honeypot: von Menschen nie ausgefüllt
if (feldwert('_honey') !== '') {
    weiter(DANKE_SEITE);   // Bots bekommen die Erfolgsseite, merken nichts
}

// 2. Mindestzeit (nur prüfen, wenn das Feld per JavaScript gesetzt wurde)
$start = feldwert('_t');
if ($start !== '' && ctype_digit($start)) {
    // Millisekunden auf beiden Seiten: mit time() (volle Sekunden) ergab ein
    // sofortiges Absenden einen negativen Wert und wurde nie erkannt.
    $sekunden = (microtime(true) * 1000 - (int) $start) / 1000;
    if ($sekunden >= 0 && $sekunden < MIN_SEKUNDEN) {
        weiter(DANKE_SEITE);
    }
}

// 3. Mengenbegrenzung
if (zu_viele_anfragen()) {
    weiter(FEHLER_SEITE . '?grund=limit');
}

// 4. Pflichtangaben: Name und Telefonnummer ODER E-Mail-Adresse (eine angegebene E-Mail muss gültig sein)
$email   = einzeilig(feldwert('email'));
$name    = einzeilig(feldwert('name'));
$telefon = einzeilig(feldwert('telefon'));

if ($name === '' || ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL))) {
    weiter(FEHLER_SEITE . '?grund=angaben');
}
if ($email === '' && !telefon_ok($telefon)) {
    weiter(FEHLER_SEITE . '?grund=angaben');
}

// 5. Betreff
$betreff = einzeilig(feldwert('_subject'));
if ($betreff === '') {
    $betreff = 'Anfrage über die Website';
}
$betreff = mb_substr($betreff, 0, 120);

// 6. Inhalt zusammenstellen
require_once __DIR__ . '/inc/anfragen.php';   // Listen für Einstieg und „Wie sind Sie auf uns aufmerksam geworden?“
$einstieg_key = anf_einstieg_key(feldwert('einstieg'));
if ($einstieg_key === '' || in_array($einstieg_key, ['termin'], true)) $einstieg_key = feldwert('einstieg') === '' ? 'formular' : '';
$quelle_kunde = anf_quelle_kunde_key(feldwert('quelle_kunde'));
$zeilen = [];
if ($einstieg_key !== '') $zeilen[] = 'Einstieg: ' . ANF_EINSTIEGE[$einstieg_key];
foreach ($_POST as $schluessel => $wert) {
    if (!is_string($schluessel) || in_array($schluessel, INTERNE_FELDER, true)) {
        continue;
    }
    if (!is_string($wert) || trim($wert) === '') {
        continue;
    }
    $titel = BESCHRIFTUNG[$schluessel] ?? ucfirst($schluessel);
    $inhalt = trim(str_replace("\r\n", "\n", $wert));
    $zeilen[] = $titel . ': ' . $inhalt;
}

if ($quelle_kunde !== '') $zeilen[] = BESCHRIFTUNG['quelle_kunde'] . ': ' . ANF_QUELLEN_KUNDE[$quelle_kunde] . ' (Angabe des Kunden)';

$herkunft = einzeilig((string) ($_SERVER['HTTP_REFERER'] ?? ''));
$zeilen[] = '';
$zeilen[] = '---';
$zeilen[] = 'Gesendet über: ' . ($herkunft !== '' ? $herkunft : 'masar-werbeagentur.de');
$zeilen[] = 'Zeitpunkt: ' . date('d.m.Y H:i') . ' Uhr';
$zeilen[] = 'Datenschutz: Bearbeitung der Anfrage (Art. 6 Abs. 1 lit. b DSGVO)' . (feldwert('consent') !== '' ? ', Hinweis im Formular bestätigt' : ', Hinweis im Formular angezeigt');

$text = implode("\n", $zeilen) . "\n";

// 6b. Anfrage mit Nummer speichern (Übersicht /admin/anfragen.php, Telegram-Hinweis)
$anfrage_nr = '';
$anfrage_token = '';   // persönlicher Status-Schlüssel – nur für den Link an den Kunden, nie protokollieren
try {
    $daten = [];
    if ($einstieg_key !== '') $daten['Einstieg'] = ANF_EINSTIEGE[$einstieg_key];
    foreach ($_POST as $k => $v) {
        if (is_string($k) && is_string($v) && trim($v) !== '' && !in_array($k, INTERNE_FELDER, true)) {
            $daten[BESCHRIFTUNG[$k] ?? ucfirst($k)] = mb_substr(trim($v), 0, 2000);
        }
    }
    if ($quelle_kunde !== '') $daten[BESCHRIFTUNG['quelle_kunde']] = ANF_QUELLEN_KUNDE[$quelle_kunde];
    $leistung = trim(feldwert('thema') . ' ' . feldwert('produkt'));
    if ($leistung === '') $leistung = feldwert('betreff') !== '' ? feldwert('betreff') : $betreff;
    $anfrage_nr = anf_speichern([
        'quelle' => 'E-Mail-Formular', 'kanal' => 'website-formular', 'einstieg' => $einstieg_key, 'quelle_kunde' => $quelle_kunde,
        'seite' => $herkunft, 'name' => $name, 'firma' => feldwert('firma'),
        'email' => $email, 'telefon' => feldwert('telefon'), 'ort' => feldwert('ort'), 'regionen' => feldwert('regionen'),
        'leistung' => $leistung, 'zusammenfassung' => $text, 'daten' => $daten,
    ], $anfrage_token);
} catch (Throwable $e) {
    error_log('Anfrage-Speicher: ' . $e->getMessage());
}
if ($anfrage_nr !== '') {
    [$anfrage_stadt] = anf_stadt(feldwert('ort'), $herkunft, feldwert('regionen'), $einstieg_key);
    $betreff = mb_substr('[' . $anfrage_nr . ' · ' . $anfrage_stadt . '] ' . $betreff, 0, 140);
    $text = 'Anfragenummer: ' . $anfrage_nr . ' · Stadt: ' . $anfrage_stadt . "\n\n" . $text;
}

// 7. Datei-Anhang prüfen (inc/upload.php): Endung + Inhalt, Größe, keine Skripte/Programme; nur als Mail-Anhang, nie gespeichert
$anhang = null;
$datei = $_FILES['attachment'] ?? null;
if (is_array($datei) && isset($datei['error']) && !is_array($datei['error']) && (int) $datei['error'] !== UPLOAD_ERR_NO_FILE) {
    require_once __DIR__ . '/inc/upload.php';
    $fehler = (int) $datei['error'];
    $tmp = is_string($datei['tmp_name'] ?? null) ? $datei['tmp_name'] : '';
    $roh = is_string($datei['name'] ?? null) ? $datei['name'] : '';
    $groesse = is_int($datei['size'] ?? null) || is_string($datei['size'] ?? null) ? (int) $datei['size'] : 0;
    $pruef = ['ok' => false, 'grund' => in_array($fehler, [UPLOAD_ERR_INI_SIZE, UPLOAD_ERR_FORM_SIZE], true) ? 'zu groß' : 'Übertragung unvollständig'];
    if ($fehler === UPLOAD_ERR_OK) {
        $pruef = is_uploaded_file($tmp) ? masar_upload_pruefen($tmp, $roh, $groesse) : ['ok' => false, 'grund' => 'keine Upload-Datei'];
    }
    if ($pruef['ok']) {
        $anhang = [
            'name'    => $pruef['name'],
            'daten'   => (string) file_get_contents($tmp),
            'typ'     => 'application/octet-stream',   // nie inline anzeigen lassen (auch SVG nicht)
        ];
        $text .= "\nAnhang: " . $anhang['name'] . ' ('
               . round($groesse / 1024) . " KB)\n";
    } else {
        $text .= "\nHinweis: Es wurde eine Datei angehängt, die nicht übernommen werden konnte "
               . '(' . $pruef['grund'] . "). Bitte beim Kunden nachfragen.\n";
    }
}

// 8. Mail bauen und senden
$absender_name = '=?UTF-8?B?' . base64_encode('Masar Website') . '?=';
$nachricht_id = '<' . bin2hex(random_bytes(12)) . '@masar-werbeagentur.de>';
$kopf = [
    'From: ' . $absender_name . ' <' . ABSENDER . '>',
    // Antwort direkt an den Kunden (Name kodiert: Komma/Anführungszeichen/Umlaute); ohne E-Mail an uns selbst
    'Reply-To: ' . ($email !== '' ? '=?UTF-8?B?' . base64_encode(einzeilig($name)) . '?= <' . $email . '>' : EMPFAENGER),
    'Date: ' . date('r'),
    'Message-ID: ' . $nachricht_id,
    'X-Mailer: Masar Kontaktformular',
    'Auto-Submitted: auto-generated',
    'MIME-Version: 1.0',
];

if ($anhang === null) {
    $kopf[] = 'Content-Type: text/plain; charset=UTF-8';
    $kopf[] = 'Content-Transfer-Encoding: 8bit';
    $rumpf = $text;
} else {
    $grenze = 'masar_' . bin2hex(random_bytes(12));
    $kopf[] = 'Content-Type: multipart/mixed; boundary="' . $grenze . '"';

    $rumpf  = "--{$grenze}\r\n";
    $rumpf .= "Content-Type: text/plain; charset=UTF-8\r\n";
    $rumpf .= "Content-Transfer-Encoding: 8bit\r\n\r\n";
    $rumpf .= $text . "\r\n";
    $rumpf .= "--{$grenze}\r\n";
    $rumpf .= 'Content-Type: ' . $anhang['typ'] . '; name="' . $anhang['name'] . "\"\r\n";
    $rumpf .= "Content-Transfer-Encoding: base64\r\n";
    $rumpf .= 'Content-Disposition: attachment; filename="' . $anhang['name'] . "\"\r\n\r\n";
    $rumpf .= chunk_split(base64_encode($anhang['daten'])) . "\r\n";
    $rumpf .= "--{$grenze}--\r\n";
}

$betreff_kodiert = '=?UTF-8?B?' . base64_encode($betreff) . '?=';

$erfolg = false;

// Bevorzugt über das eigene Postfach versenden: nur so greifen SPF und DKIM,
// und die Mail landet zuverlässig im Posteingang statt im Spam-Ordner.
if (is_readable(KONFIG_DATEI)) {
    try { $konfig = require KONFIG_DATEI; } catch (Throwable $e) { error_log('kontakt-config.php: ' . $e->getMessage()); $konfig = null; }
    if (is_array($konfig)) {
        require_once __DIR__ . '/mailer.php';
        $smtp_kopf = array_merge(
            ['To: ' . EMPFAENGER, 'Subject: ' . $betreff_kodiert],
            $kopf
        );
        $erfolg = masar_smtp_senden(
            $konfig,
            (string) ($konfig['from'] ?? ABSENDER),
            EMPFAENGER,
            implode("\r\n", $smtp_kopf),
            $rumpf
        );
    }
}

if (!$erfolg) {
    $erfolg = @mail(
        EMPFAENGER,
        $betreff_kodiert,
        $rumpf,
        implode("\r\n", $kopf),
        '-f' . ABSENDER
    );
}

// 9. Eingangsbestaetigung an den Absender (nur wenn eine E-Mail-Adresse angegeben ist)
// Fester Text ohne Angaben aus dem Formular: Wer eine fremde Adresse
// eintraegt, kann so keine eigenen Inhalte an Dritte verschicken. Scheitert
// der Versand, bleibt die Anfrage trotzdem erfolgreich.
if ($erfolg && $email !== '') {
    require_once __DIR__ . '/signatur.php';

    $a_text = "Guten Tag,\n\n"
            . "vielen Dank für Ihre Anfrage – sie ist bei uns angekommen"
            . ($anfrage_nr !== '' ? " (Anfragenummer {$anfrage_nr})" : '') . ". Wir melden uns "
            . "innerhalb von 24 Stunden bei Ihnen, an Werktagen meist schneller.\n\n"
            . "Ihre Anfrage ist kostenlos und unverbindlich. Ein Vertrag kommt erst mit unserer schriftlichen "
            . "Auftragsbestätigung oder mit Beginn der Leistung zustande.\n\n"
            . ($anfrage_nr !== '' ? "Den Stand Ihrer Anfrage sehen Sie über Ihren persönlichen Link (6 Monate gültig):\n" . anf_status_link($anfrage_nr, $anfrage_token) . "\n(Bitte nicht weitergeben. Alternativ mit Anfragenummer und Ihrer Telefonnummer oder E-Mail-Adresse.)\n\n" : '')
            . "Wenn es eilt, erreichen Sie uns telefonisch oder per WhatsApp unter 0178 514 3918.\n\n"
            . "Mit freundlichen Grüßen\n\n"
            . masar_signatur_text()
            . "\nDiese E-Mail wurde automatisch versendet. Sie können direkt darauf antworten.\n";

    $a_html = '<!DOCTYPE html><html lang="de"><head><meta charset="UTF-8"></head>'
            . '<body style="margin:0;padding:24px;background:#ffffff;">'
            . '<div style="max-width:560px;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;color:#1a2a2a;">'
            . '<p style="margin:0 0 14px;">Guten Tag,</p>'
            . '<p style="margin:0 0 14px;">vielen Dank für Ihre Anfrage – sie ist bei uns angekommen'
            . ($anfrage_nr !== '' ? ' (Anfragenummer <strong>' . htmlspecialchars($anfrage_nr, ENT_QUOTES, 'UTF-8') . '</strong>)' : '') . '. '
            . 'Wir melden uns innerhalb von 24 Stunden bei Ihnen, an Werktagen meist schneller.</p>'
            . '<p style="margin:0 0 14px;">Ihre Anfrage ist kostenlos und unverbindlich. Ein Vertrag kommt erst mit unserer schriftlichen '
            . 'Auftragsbestätigung oder mit Beginn der Leistung zustande.</p>'
            . ($anfrage_nr !== '' ? '<p style="margin:0 0 14px;">Den Stand Ihrer Anfrage sehen Sie über Ihren persönlichen Link (6 Monate gültig): <a href="' . htmlspecialchars(anf_status_link($anfrage_nr, $anfrage_token), ENT_QUOTES, 'UTF-8') . '" style="color:#177567;font-weight:bold;">Anfrage-Status ansehen</a> (bitte nicht weitergeben)</p>' : '')
            . '<p style="margin:0 0 14px;">Wenn es eilt, erreichen Sie uns telefonisch oder per WhatsApp unter '
            . '<a href="tel:+491785143918" style="color:#132e50;font-weight:bold;text-decoration:none;">0178 514 3918</a>.</p>'
            . '<p style="margin:0 0 18px;">Mit freundlichen Grüßen</p>'
            . masar_signatur_html()
            . '<p style="margin:22px 0 0;font-size:11px;color:#5a7070;">Diese E-Mail wurde automatisch versendet. '
            . 'Sie können direkt darauf antworten.</p>'
            . '</div></body></html>';

    $a_grenze  = 'masar_alt_' . bin2hex(random_bytes(12));
    $a_betreff = '=?UTF-8?B?' . base64_encode('Ihre Anfrage bei Masar Werbeagentur' . ($anfrage_nr !== '' ? ' – ' . $anfrage_nr : '')) . '?=';
    $a_kopf = [
        'From: =?UTF-8?B?' . base64_encode('Masar Werbeagentur') . '?= <' . ABSENDER . '>',
        'Reply-To: ' . EMPFAENGER,
        'Date: ' . date('r'),
        'Message-ID: <' . bin2hex(random_bytes(12)) . '@masar-werbeagentur.de>',
        'Auto-Submitted: auto-replied',
        'X-Auto-Response-Suppress: All',
        'MIME-Version: 1.0',
        'Content-Type: multipart/alternative; boundary="' . $a_grenze . '"',
    ];
    $a_rumpf = "--{$a_grenze}\r\n"
             . "Content-Type: text/plain; charset=UTF-8\r\n"
             . "Content-Transfer-Encoding: base64\r\n\r\n"
             . chunk_split(base64_encode($a_text)) . "\r\n"
             . "--{$a_grenze}\r\n"
             . "Content-Type: text/html; charset=UTF-8\r\n"
             . "Content-Transfer-Encoding: base64\r\n\r\n"
             . chunk_split(base64_encode($a_html)) . "\r\n"
             . "--{$a_grenze}--\r\n";

    $a_ok = false;
    if (isset($konfig) && is_array($konfig)) {
        $a_ok = masar_smtp_senden(
            $konfig,
            (string) ($konfig['from'] ?? ABSENDER),
            $email,
            implode("\r\n", array_merge(['To: ' . $email, 'Subject: ' . $a_betreff], $a_kopf)),
            $a_rumpf
        );
    }
    if (!$a_ok) {
        @mail($email, $a_betreff, $a_rumpf, implode("\r\n", $a_kopf), '-f' . ABSENDER);
    }
}

// Auch wenn der Mailversand scheitert: gespeicherte Anfragen gehen nicht verloren (Übersicht /admin/anfragen.php)
// Der Status-Schlüssel steht hinter „#“: Browser schicken ihn nie an den Server (kein Eintrag im Zugriffsprotokoll)
weiter(($erfolg || $anfrage_nr !== '') ? DANKE_SEITE . ($anfrage_nr !== '' ? '?nr=' . rawurlencode($anfrage_nr) . ($anfrage_token !== '' ? '#t=' . $anfrage_token : '') : '') : FEHLER_SEITE . '?grund=technik');
