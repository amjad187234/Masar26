<?php
/**
 * Kostenlose Beratung – Terminbuchung (Masar Werbeagentur)
 *
 *   GET  termin.php?tage=1&art=telefon          → buchbare Tage mit Anzahl freier Zeiten
 *   GET  termin.php?tag=2026-10-20&art=telefon  → freie Uhrzeiten des Tages
 *   POST termin.php (JSON)                      → Termin buchen, Antwort {nr, termin, start, dauer, t}
 *                                                 (t = persönlicher Status-Schlüssel nur für den Browser des Kunden)
 * Optional „quelle_kunde“: Antwort auf „Wie sind Sie auf uns aufmerksam geworden?“ (nur Werte aus ANF_QUELLEN_KUNDE).
 *
 * Termine werden als Anfrage gespeichert (inc/anfragen.php, Quelle „Terminbuchung“)
 * und erscheinen in /admin/anfragen.php. Ein Termin mit Status „Kein Auftrag“
 * gibt die Zeit wieder frei; Löschen ebenso.
 *
 * Schutz beim Buchen: nur von der eigenen Website (Origin/Referer, wenn vorhanden), Honeypot, Mindestzeit,
 * 5 Buchungen pro Stunde je IP, höchstens ANF_TERMIN_JE_KONTAKT offene Termine je Telefonnummer/E-Mail und
 * ANF_TERMIN_JE_TAG neue Buchungen in 24 Stunden insgesamt (darüber „bitte anrufen“ und eine Warnung an uns).
 * Die Bestätigung an die (nicht bestätigte) E-Mail-Adresse enthält keinen Freitext aus der Buchung.
 */

declare(strict_types=1);

require_once __DIR__ . '/inc/anfragen.php';

header('Content-Type: application/json; charset=UTF-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');

function aus(array $d, int $code = 200): void
{
    http_response_code($code);
    echo json_encode($d, JSON_UNESCAPED_UNICODE);
    exit;
}

$art = (string) ($_GET['art'] ?? 'telefon');
if (!isset(ANF_TERMIN_ARTEN[$art])) $art = 'telefon';

// ─── Abfragen ──────────────────────────────────────────────────────────
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') {
    if (isset($_GET['tage'])) {
        $liste = [];
        for ($i = 1; $i <= ANF_TERMIN_TAGE; $i++) {
            $tag = date('Y-m-d', strtotime("+$i day"));
            $liste[] = ['tag' => $tag, 'frei' => count(anf_termin_frei($tag, $art))];
        }
        aus(['tage' => $liste]);
    }
    $tag = (string) ($_GET['tag'] ?? '');
    aus(['zeiten' => array_map(static fn($t) => date('H:i', $t), anf_termin_frei($tag, $art))]);
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') aus(['fehler' => 'Methode'], 405);
if (!masar_herkunft_ok()) aus(['fehler' => 'Nicht erlaubt.'], 403);

// ─── Buchen ────────────────────────────────────────────────────────────
$d = json_decode((string) file_get_contents('php://input'), true);
if (!is_array($d)) aus(['fehler' => 'Ungültige Daten'], 400);
$f = static fn(string $k, int $n = 300): string => is_string($d[$k] ?? null) ? mb_substr(trim(str_replace(["\r", "\0"], '', $d[$k])), 0, $n) : '';

// Spam-Schutz: Honeypot, Mindestzeit, Begrenzung je IP
if ($f('_honey') !== '') aus(['nr' => ''], 200);
if ((int) ($d['_t'] ?? 0) < 3000) aus(['fehler' => 'Bitte kurz warten und erneut senden.'], 429);   // _t = Millisekunden seit Öffnen der Seite
if (masar_anzahl('termin', masar_ip(), 3600) >= 5) aus(['fehler' => 'Zu viele Buchungen. Bitte rufen Sie uns an: 0178 514 3918.'], 429);

$art = $f('art', 20); if (!isset(ANF_TERMIN_ARTEN[$art])) aus(['fehler' => 'Bitte die Art der Beratung wählen.'], 422);
$spr = $f('sprache', 5); if (!isset(ANF_SPRACHEN[$spr])) aus(['fehler' => 'Bitte eine Sprache wählen.'], 422);
$name = $f('name', 120); if (mb_strlen($name) < 2) aus(['fehler' => 'Bitte Ihren Namen angeben.'], 422);
$tel = $f('telefon', 60); if (strlen(preg_replace('/\D/', '', $tel) ?? '') < 6) aus(['fehler' => 'Bitte eine Telefonnummer angeben.'], 422);
$mail = $f('email', 160); if ($mail !== '' && !filter_var($mail, FILTER_VALIDATE_EMAIL)) aus(['fehler' => 'Die E-Mail-Adresse ist ungültig.'], 422);
$adr = $f('adresse', 200);
if ($art === 'vorort') {
    if (!preg_match('/\b(1[0-4]\d{3})\b/', $adr, $m) || (int) $m[1] < 10115 || (int) $m[1] > 14199) {
        aus(['fehler' => 'Termine vor Ort bieten wir nur in Berlin an. Bitte Straße und Berliner PLZ angeben – oder Telefon/Video wählen.'], 422);
    }
}
// Kein Einwilligungs-Häkchen mehr nötig: Terminbuchung = vorvertragliche Maßnahme (Art. 6 Abs. 1 lit. b DSGVO), termin.js zeigt einen Hinweis.
$tag = $f('tag', 10); $uhr = $f('zeit', 5);
$ts = preg_match('/^\d{2}:\d{2}$/', $uhr) ? strtotime($tag . ' ' . $uhr) : false;
if ($ts === false) aus(['fehler' => 'Bitte Tag und Uhrzeit wählen.'], 422);

$db = anf_db(); if (!$db) aus(['fehler' => 'Buchung gerade nicht möglich. Bitte rufen Sie uns an: 0178 514 3918.'], 500);
$thema = $f('thema', 120); $info = $f('nachricht', 1000); $firma = $f('firma', 120);
$quelle_kunde = anf_quelle_kunde_key($f('quelle_kunde', 40));

// Kalender nicht vollbuchen lassen: offene Termine je Kontakt und neue Buchungen in 24 Stunden begrenzen
if (anf_termine_je_kontakt($tel, $mail) >= ANF_TERMIN_JE_KONTAKT) {
    aus(['fehler' => 'Für diese Telefonnummer bzw. E-Mail-Adresse sind schon ' . ANF_TERMIN_JE_KONTAKT . ' Termine gebucht. Verschieben oder absagen können Sie sie auf der Status-Seite – oder rufen Sie uns an: 0178 514 3918.'], 429);
}
if (anf_termine_24h() >= ANF_TERMIN_JE_TAG) {
    try {   // einmal am Tag melden, ohne Personendaten
        require_once __DIR__ . '/inc/sekretaer.php';
        sek_einmal('termin-grenze:' . date('Y-m-d'), static function (): bool {
            $tg = sek_senden('⚠️ <b>كتير حجوزات مواعيد بآخر 24 ساعة</b> (' . ANF_TERMIN_JE_TAG . ")\nالحجز أونلاين موقّف لحد ما يخف العدد. شوف الطلبات – إذا في حجوزات وهمية، حط حالتها \"ما صار شغل\" لترجع المواعيد فاضية.");
            $ml = anf_mail('info@masar-werbeagentur.de', 'Warnung: Terminbuchung vorübergehend gestoppt',
                'In den letzten 24 Stunden wurden ' . ANF_TERMIN_JE_TAG . " Beratungstermine online gebucht. Weitere Online-Buchungen sind gestoppt, bis es weniger sind.\n\n"
                . "Bitte die Termine in der Übersicht prüfen: https://masar-werbeagentur.de/admin/anfragen.php?status=termine\n"
                . "Falsche Buchungen auf „Kein Auftrag“ setzen oder löschen – das gibt die Zeiten und die Online-Buchung wieder frei.\n");
            return $tg || $ml;
        });
    } catch (Throwable $e) { error_log('Termin-Grenze: ' . $e->getMessage()); }
    aus(['fehler' => 'Gerade sind sehr viele Termine gebucht worden. Bitte rufen Sie uns an (0178 514 3918) oder schreiben Sie uns per WhatsApp – wir finden schnell einen Termin.'], 429);
}

try {
    $db->exec('BEGIN IMMEDIATE');   // verhindert Doppelbuchungen bei gleichzeitigen Anfragen
    if (!in_array($ts, anf_termin_frei($tag, $art), true)) {
        $db->exec('ROLLBACK');
        aus(['fehler' => 'Diese Uhrzeit ist leider gerade vergeben worden. Bitte eine andere wählen.', 'vergeben' => true], 409);
    }
    $wann = anf_termin_text($ts);
    $text = "Kostenlose Beratung – Termin\n\n"
          . "Termin:   {$wann} (" . anf_termin_dauer($art) . " Min.)\n"
          . "Art:      " . ANF_TERMIN_ARTEN[$art] . "\n"
          . "Sprache:  " . ANF_SPRACHEN[$spr] . "\n"
          . ($art === 'vorort' ? "Adresse:  {$adr}\n" : '')
          . ($thema !== '' ? "Thema:    {$thema}\n" : '')
          . "\nName:     {$name}" . ($firma !== '' ? " ({$firma})" : '') . "\nTelefon:  {$tel}\n" . ($mail !== '' ? "E-Mail:   {$mail}\n" : '')
          . ($info !== '' ? "\nNachricht:\n{$info}\n" : '')
          . ($quelle_kunde !== '' ? "\nAufmerksam geworden durch: " . ANF_QUELLEN_KUNDE[$quelle_kunde] . " (Angabe des Kunden)\n" : '');
    $token = '';
    $daten = ['Termin' => $wann, 'Art' => ANF_TERMIN_ARTEN[$art], 'Sprache' => ANF_SPRACHEN[$spr], 'Adresse' => $adr, 'Thema' => $thema];
    if ($quelle_kunde !== '') $daten['Aufmerksam geworden durch'] = ANF_QUELLEN_KUNDE[$quelle_kunde];
    $nr = anf_speichern([
        'quelle' => 'Terminbuchung', 'kanal' => 'termin', 'einstieg' => 'termin', 'quelle_kunde' => $quelle_kunde,
        'seite' => 'https://masar-werbeagentur.de/termin.html',
        'name' => $name, 'firma' => $firma, 'email' => $mail, 'telefon' => $tel,
        'ort' => $art === 'vorort' ? $adr : ($f('ort', 120) !== '' ? $f('ort', 120) : ''),
        'leistung' => 'Beratung' . ($thema !== '' ? ': ' . $thema : ''), 'zusammenfassung' => $text,
        'daten' => $daten,
        'termin' => $ts, 'termin_dauer' => anf_termin_dauer($art), 'termin_art' => ANF_TERMIN_ARTEN[$art], 'sprache' => ANF_SPRACHEN[$spr],
    ], $token);
    $db->exec('COMMIT');
} catch (Throwable $e) {
    try { $db->exec('ROLLBACK'); } catch (Throwable $e2) {}
    error_log('Terminbuchung: ' . $e->getMessage());
    aus(['fehler' => 'Buchung gerade nicht möglich. Bitte rufen Sie uns an: 0178 514 3918.'], 500);
}
if ($nr === '') aus(['fehler' => 'Buchung gerade nicht möglich. Bitte rufen Sie uns an: 0178 514 3918.'], 500);

masar_buchen('termin', masar_ip(), 3600);

// E-Mail an uns
anf_mail('info@masar-werbeagentur.de', "[{$nr}] Beratungstermin {$wann} – " . ANF_TERMIN_ARTEN[$art] . ', ' . ANF_SPRACHEN[$spr],
    "Anfragenummer: {$nr}\n\n" . $text . "\nÜbersicht: https://masar-werbeagentur.de/admin/anfragen.php?nr=" . rawurlencode($nr) . "\n", $mail);

// Bestätigung an den Kunden (nur Deutsch). Die Adresse ist nicht bestätigt: deshalb kein Freitext aus der Buchung
// (keine Telefonnummer, keine Adresse), der Name nur kurz und nur aus Buchstaben (anf_anrede_name).
if ($mail !== '') {
    $wie = ['telefon' => 'Wir rufen Sie zum Termin unter der angegebenen Telefonnummer an.',
            'video'   => 'Wir rufen Sie zum Termin per WhatsApp-Video unter der angegebenen Nummer an.',
            'vorort'  => 'Wir kommen zum Termin zu der angegebenen Adresse in Berlin.'][$art];
    $anrede = anf_anrede_name($name);
    anf_mail($mail, "Ihr Beratungstermin am {$wann} – Masar Werbeagentur",
        'Guten Tag' . ($anrede !== '' ? ' ' . $anrede : '') . ",\n\nvielen Dank – wir freuen uns auf das Gespräch mit Ihnen! Ihre kostenlose Beratung ist gebucht:\n\n"
        . "  {$wann} (" . anf_termin_dauer($art) . " Min.)\n  " . ANF_TERMIN_ARTEN[$art] . ' · ' . ANF_SPRACHEN[$spr] . "\n  Terminnummer: {$nr}\n\n"
        . $wie . "\n\nSie möchten den Termin verschieben oder absagen? Antworten Sie einfach auf diese E-Mail "
        . "oder schreiben Sie uns per WhatsApp: https://wa.me/491785143918\n\n"
        . "Stand Ihres Termins und Ihrer Anfrage (dort können Sie den Termin auch verschieben oder absagen) – Ihr persönlicher Link, bitte nicht weitergeben: " . anf_status_link($nr, $token) . "\n\n"
        , '', true);
}

aus(['nr' => $nr, 'termin' => $wann, 'start' => date('c', $ts), 'dauer' => anf_termin_dauer($art), 't' => $token]);
