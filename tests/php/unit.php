<?php
/**
 * Kritische Unit-Tests für das Anfragesystem – nur synthetische Daten, keine echten Dienste.
 *
 * Aufruf (über tests/run.sh, nie direkt im Repository – die Tests legen eine SQLite-Datenbank an):
 *   php tests/php/unit.php <Kopie der Website>
 * Die Kopie braucht eine synthetische kontakt-config.php ohne Telegram-Token und ohne SMTP-Zugang (legt run.sh an).
 *
 * Geprüft: Region/Stadt (anf_stadt, anf_zuordnung), erlaubte Werte für Einstieg und „Wie sind Sie auf uns aufmerksam
 * geworden?“, persönlicher Status-Schlüssel (nur Hashwert gespeichert, Ablauf, Link mit #), Aufbewahrung (Anfragen ohne
 * Auftrag nach 6 Monaten weg, Aufträge/Angebote bleiben), Kalkulationsformel (inc/kalkulation.php), Upload-Prüfung.
 */
declare(strict_types=1);

// Nur auf der Kommandozeile (Review SEC2-06): über das Web nie ausführen
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }

$root = $argv[1] ?? '';
if ($root === '' || !is_file($root . '/inc/anfragen.php')) { fwrite(STDERR, "Aufruf: php tests/php/unit.php <Kopie der Website>\n"); exit(2); }
if (realpath($root) === realpath(__DIR__ . '/../..')) { fwrite(STDERR, "Nicht im Repository selbst ausführen (legt data/anfragen.sqlite an) – tests/run.sh benutzen.\n"); exit(2); }
$k = @include $root . '/kontakt-config.php';
if (!is_array($k) || !empty($k['telegram_token']) || !empty($k['pass']) || !empty($k['anthropic_key'])) {
    fwrite(STDERR, "kontakt-config.php der Kopie muss synthetisch sein (ohne telegram_token, pass, anthropic_key).\n"); exit(2);
}

require $root . '/inc/anfragen.php';

$pass = 0; $fail = 0; $gruppe = '';
function gruppe(string $g): void { global $gruppe; $gruppe = $g; echo "\n== $g\n"; }
function t(string $name, $ist, $soll): void
{
    global $pass, $fail;
    if ($ist === $soll) { $pass++; echo "  ok    $name\n"; return; }
    $fail++;
    echo "  FEHLER $name\n         ist:  " . json_encode($ist, JSON_UNESCAPED_UNICODE) . "\n         soll: " . json_encode($soll, JSON_UNESCAPED_UNICODE) . "\n";
    if (getenv('GITHUB_ACTIONS')) echo "::error title=Unit-Test::$name\n";
}

$S = 'https://masar-werbeagentur.de';

// ── 1. Region und Stadt ─────────────────────────────────────────────────────────────────────────────
gruppe('Region und Stadt (anf_stadt, anf_zuordnung)');
$z = anf_zuordnung('Hamburg', $S . '/index.html', 'Hamburg', 'grossprojekt');
t('Großprojekt Hamburg von der Startseite → Hamburg', [$z['stadt'], $z['region']], ['Hamburg', 'Hamburg']);
$z = anf_zuordnung('Hamburg', $S . '/leuchtreklame-berlin.html', 'Hamburg, NRW', 'grossprojekt');
t('Großprojekt Hamburg + NRW von Berliner Seite → Hamburg', [$z['stadt'], $z['region']], ['Hamburg', 'Hamburg']);
t('Großprojekt Hamburg + NRW: beide Regionen gespeichert', array_column($z['regionen'], 'r'), ['Hamburg', 'NRW']);
$z = anf_zuordnung('Leipzig', $S . '/schilder-berlin.html', 'andere: Leipzig', 'grossprojekt');
t('Großprojekt „andere Region“ von Berliner Seite → nie Berlin', [$z['stadt'], $z['region']], ['Leipzig', 'Sonstige']);
t('Großprojekt ohne Ort und Auswahl → Sonstige, nicht die Seite', anf_stadt('', $S . '/schilder-berlin.html', [], 'grossprojekt'), ['Ohne Ort', 'Sonstige']);
$z = anf_zuordnung('Köln, Düsseldorf und Essen', $S . '/werbeagentur-nrw.html');
t('Mehrere NRW-Städte → erste Stadt', [$z['stadt'], $z['region']], ['Köln', 'NRW']);
t('Mehrere NRW-Städte: alle Orte gespeichert', array_column($z['regionen'], 's'), ['Köln', 'Düsseldorf', 'Essen']);
t('Berliner Seite, Ort Hamburg → Hamburg', anf_stadt('Hamburg', $S . '/schilder-berlin.html'), ['Hamburg', 'Hamburg']);
t('Berliner Seite, unbekannter Ort → Sonstige (nicht Berlin)', anf_stadt('Leipzig', $S . '/leuchtreklame-berlin.html'), ['Leipzig', 'Sonstige']);
t('PLZ 13349 → Berlin', anf_stadt('13349'), ['Berlin', 'Berlin']);
t('PLZ 20095 → Hamburg', anf_stadt('20095'), ['Hamburg', 'Hamburg']);
t('PLZ 50667 → NRW', anf_stadt('50667'), ['PLZ 50667', 'NRW']);
t('PLZ 14467 → Brandenburg', anf_stadt('14467'), ['PLZ 14467', 'Brandenburg']);
t('Telegram-Ort: nur die Region, nie Stadt oder PLZ', [anf_ort_oeffentlich(['stadt' => 'Berlin', 'region' => 'Berlin', 'ort' => '13349 Bristolstraße']), anf_ort_oeffentlich(['stadt' => 'Köln', 'region' => 'NRW']), anf_ort_oeffentlich(['stadt' => '', 'region' => 'Sonstige'])], ['Berlin', 'NRW', 'Ort siehe Übersicht']);
t('Leerer Ort ohne Seite → Ohne Ort/Sonstige', anf_stadt(''), ['Ohne Ort', 'Sonstige']);
t('Leerer Ort von NRW-Stadtseite → Stadt der Seite', anf_stadt('', $S . '/leuchtreklame-koeln.html'), ['Köln', 'NRW']);
t('Berlin-Wedding → Berlin', anf_stadt('Berlin-Wedding'), ['Berlin', 'Berlin']);
t('Essen-Rüttenscheid auf Berliner Seite → Essen/NRW', anf_stadt('Essen-Rüttenscheid', $S . '/schilder-berlin.html'), ['Essen', 'NRW']);
t('„Hessen“ ist nicht Essen', anf_stadt('Hessen')[1], 'Sonstige');
// Review SEC2-02: Berliner Bezirke/Ortsteile ohne das Wort „Berlin“
t('Wedding von Berliner Seite → Berlin', anf_stadt('Wedding', $S . '/schilder-berlin.html'), ['Berlin', 'Berlin']);
t('Neukölln von Berliner Seite → Berlin', anf_stadt('Neukölln', $S . '/schilder-berlin.html'), ['Berlin', 'Berlin']);
t('Prenzlauer Berg von Berliner Seite → Berlin', anf_stadt('Prenzlauer Berg', $S . '/schilder-berlin.html'), ['Berlin', 'Berlin']);
t('Charlottenburg-Wilmersdorf ohne Seite → Berlin', anf_stadt('Charlottenburg-Wilmersdorf'), ['Berlin', 'Berlin']);
t('Kreuzberg, Oranienstraße → Berlin', anf_stadt('Kreuzberg, Oranienstraße 1'), ['Berlin', 'Berlin']);
t('Spandau von Hamburger Seite → Berlin (Angabe des Kunden zählt)', anf_stadt('Spandau', $S . '/werbeagentur-hamburg.html'), ['Berlin', 'Berlin']);
t('Mitte von Berliner Seite → Berlin', anf_stadt('Mitte', $S . '/schilder-berlin.html'), ['Berlin', 'Berlin']);
t('Mitte von Hamburger Seite → Hamburg (nicht Berlin)', anf_stadt('Mitte', $S . '/werbeagentur-hamburg.html'), ['Hamburg', 'Hamburg']);
t('Mitte ohne Seite → Sonstige', anf_stadt('Mitte'), ['Mitte', 'Sonstige']);
t('PLZ außerhalb Berlins gewinnt gegen Ortsteilnamen', anf_stadt('Tegel 20095')[1], 'Hamburg');
t('Großprojekt Hamburg, Ort Wedding → Hamburg (gewählte Region gewinnt)', anf_stadt('Wedding', $S . '/index.html', 'Hamburg', 'grossprojekt')[1], 'Hamburg');
$z = anf_zuordnung('Wedding', $S . '/schilder-berlin.html');
t('Wedding: Regionen-Liste Berlin (für Filter/Telegram)', anf_regionen_oeffentlich(['regionen' => anf_regionen_json($z['regionen'])]), 'Berlin');
$z = anf_zuordnung('Leipzig', '', 'Berlin, andere: Leipzig Musterstraße 4', 'grossprojekt');
t('Öffentliche Regionen ohne Freitext (Telegram)', anf_regionen_oeffentlich(['regionen' => anf_regionen_json($z['regionen'])]), 'Berlin · Sonstige');

gruppe('Erlaubte Werte (Einstieg, Herkunft laut Kunde)');
t('Einstieg: Anzeige → Schlüssel, Unbekanntes → leer',
  [anf_einstieg_key('Schnell-Anfrage'), anf_einstieg_key('Großprojekt / mehrere Standorte'), anf_einstieg_key('messestand-3d'), anf_einstieg_key('<script>')],
  ['schnell', 'grossprojekt', 'messestand-3d', '']);
t('Herkunft: nur die 12 erlaubten Antworten', [anf_quelle_kunde_key('google'), anf_quelle_kunde_key('Persönliche Empfehlung'), anf_quelle_kunde_key('TikTok'), anf_quelle_kunde_key(''), anf_quelle_kunde_key('perplexity'), anf_quelle_kunde_key('copilot'), anf_quelle_kunde_key('claude'), anf_quelle_kunde_key('gemini')],
  ['google', 'empfehlung', '', '', 'perplexity', 'copilot', 'claude', 'gemini']);
t('Herkunft: genau 12 Antworten', count(ANF_QUELLEN_KUNDE), 12);

// ── 2. Status-Schlüssel ─────────────────────────────────────────────────────────────────────────────
gruppe('Persönlicher Status-Schlüssel');
$db = anf_db();
t('Datenbank der Kopie lässt sich anlegen', $db instanceof PDO, true);
if (!$db) { echo "\n$pass bestanden, $fail fehlgeschlagen\n"; exit(1); }
$tk = anf_token_neu();
t('Schlüssel: 40 Hexzeichen (160 Bit)', (bool) preg_match('/^[a-f0-9]{40}$/', $tk), true);
t('Zwei Schlüssel sind verschieden', anf_token_neu() !== anf_token_neu(), true);
t('Hashwert: sha256 (64 Hex) und nicht der Schlüssel selbst', [strlen(anf_token_hash($tk)), anf_token_hash($tk) !== $tk], [64, true]);
$token = null;
$nr = anf_speichern(['name' => 'Test Person', 'telefon' => '0176 0000001', 'ort' => 'Köln', 'leistung' => 'Schild (Test)',
    'zusammenfassung' => 'synthetisch', 'quelle' => 'WhatsApp-Assistent', 'seite' => $S . '/schilder-berlin.html', 'einstieg' => 'produkt',
    'quelle_kunde' => 'google'], $token);
t('anf_speichern: Nummer ANF-JJJJ-NNNN', (bool) preg_match('/^ANF-\d{4}-\d{4,7}$/', $nr), true);
t('anf_speichern: Schlüssel zurückgegeben', (bool) preg_match('/^[a-f0-9]{40}$/', (string) $token), true);
// Telegram (Inhaber, 15.12.2026): allgemeine Meldungen ohne Anfragenummer und ohne Kundendetails
require_once $root . '/inc/sekretaer.php';
$tgt = sek_aufgaben() . sek_fristen() . sek_termin_liste([['termin' => time() + 3600]]) . implode(' ', array_map(static fn($x) => json_encode($x), sek_tasten($nr)));
t('Telegram: keine Anfragenummer in Aufgaben/Terminen/Tasten', str_contains($tgt, 'ANF-') || str_contains($tgt, $nr), false);
t('Telegram: keine Leistung, Stadt oder Name aus der Anfrage', str_contains($tgt, 'Schild (Test)') || str_contains($tgt, 'Köln') || str_contains($tgt, 'Test Person'), false);
$r = $db->query('SELECT * FROM anfragen WHERE nr = ' . $db->quote($nr))->fetch();
t('Gespeichert ist nur der Hashwert', $r['status_token_hash'], anf_token_hash((string) $token));
$klar = false; foreach ($r as $v) if (is_string($v) && $token !== '' && str_contains($v, (string) $token)) $klar = true;
t('Der Schlüssel selbst steht in keiner Spalte', $klar, false);
t('Region aus dem Ort (Köln), nicht aus der Berliner Seite', [$r['stadt'], $r['region']], ['Köln', 'NRW']);
t('Einstieg, Kanal, Herkunft getrennt gespeichert', [$r['einstieg'], $r['kanal'], $r['quelle_kunde']], ['produkt', 'whatsapp', 'google']);
$gef = anf_kunde_per_token((string) $token);
t('Richtiger Schlüssel findet die Anfrage', $gef['nr'] ?? null, $nr);
t('Schlüssel in Großbuchstaben/mit Leerraum wird normalisiert', (anf_kunde_per_token(' ' . strtoupper((string) $token) . ' ')['nr'] ?? null), $nr);
t('Falscher Schlüssel → nichts', anf_kunde_per_token(str_repeat('a', 40)), null);
t('Ungültiges Format → nichts', [anf_kunde_per_token('zzz'), anf_kunde_per_token(''), anf_kunde_per_token((string) $token . 'a')], [null, null, null]);
$db->prepare('UPDATE anfragen SET status_token_bis = ? WHERE nr = ?')->execute([time() - 1, $nr]);
t('Abgelaufener Schlüssel → nichts', anf_kunde_per_token((string) $token), null);
$db->prepare('UPDATE anfragen SET status_token_bis = ? WHERE nr = ?')->execute([time() + 86400, $nr]);
$d = anf_status_daten($r);
t('Status für Kunden ohne Kontaktdaten und Schlüssel', array_values(array_intersect(array_keys($d), ['name', 'telefon', 'email', 'firma', 'status_token_hash', 'zusammenfassung', 'daten', 'notiz'])), []);
$link = anf_status_link($nr, (string) $token);
t('Status-Link: Schlüssel nach „#“ (nie im Server-Protokoll)', [str_contains($link, '#t=' . $token), str_contains(explode('#', $link)[0], (string) $token)], [true, false]);
t('Status-Link ohne gültigen Schlüssel: ohne „#t=“', anf_status_link($nr, 'kaputt'), 'https://masar-werbeagentur.de/status.html?nr=' . rawurlencode($nr));
t('Alter Weg: Nummer + Telefon (+49) findet die Anfrage', (anf_kunde_pruefen($nr, '+49 176 0000001')['nr'] ?? null), $nr);
t('Alter Weg: Nummer + falsches Telefon → nichts', anf_kunde_pruefen($nr, '0176 0000002'), null);

// ── 3. Aufbewahrung ─────────────────────────────────────────────────────────────────────────────────
gruppe('Aufbewahrung (anf_aufbewahrung)');
$jetzt = time(); $alt = $jetzt - 7 * 30 * 86400; $sehrAlt = (int) mktime(0, 0, 0, 6, 1, (int) date('Y') - 8);
$ein = $db->prepare('INSERT INTO anfragen (nr, erstellt, geaendert, quelle, status, name) VALUES (?,?,?,?,?,?)');
$zeilen = [
    'T-ALT-OHNE'     => [$alt, $alt, 'neu'],          // 7 Monate, ohne Auftrag → löschen
    'T-ALT-ANGEBOT'  => [$alt, $alt, 'angebot'],      // 7 Monate, Angebot gesendet (ohne Nummer) → löschen
    'T-ALT-AUFTRAG'  => [$alt, $alt, 'auftrag'],      // 7 Monate, Auftrag → bleibt
    'T-ALT-ERLEDIGT' => [$alt, $alt, 'erledigt'],     // bleibt
    'T-ALT-NUMMER'   => [$alt, $alt, 'kontakt'],      // Angebotsnummer im Projekt → bleibt
    'T-ALT-BEZAHLT'  => [$alt, $alt, 'kontakt'],      // Zahlung eingegangen im Projekt → bleibt
    'T-NEU'          => [$jetzt - 30 * 86400, $jetzt, 'neu'],   // 1 Monat → bleibt
    'T-FRIST-ABGELAUFEN' => [$sehrAlt, $sehrAlt, 'erledigt'],   // Auftrag, Frist (6 Jahre ab Jahresende) vorbei → löschen
    'T-FRIST-PROJEKT'    => [$sehrAlt, $sehrAlt, 'erledigt'],   // wie oben, aber Rechnung erst im letzten Monat eingetragen → bleibt (SEC2-08)
];
foreach ($zeilen as $n => [$e, $g, $st]) $ein->execute([$n, $e, $g, 'Test', $st, 'Synthetisch']);
$id = fn(string $n): int => (int) $db->query('SELECT id FROM anfragen WHERE nr = ' . $db->quote($n))->fetchColumn();
require_once $root . '/inc/projekt.php';
t('Projekttabelle (inc/projekt.php) lässt sich anlegen', prj_db() instanceof PDO, true);
$pe = $db->prepare('INSERT INTO projekt (anfrage_id, angebot_nr, zahlungsstatus, erstellt, geaendert) VALUES (?,?,?,?,?)');
$pe->execute([$id('T-ALT-NUMMER'), 'AN-2026-0001', 'offen', $alt, $alt]);
$pe->execute([$id('T-ALT-BEZAHLT'), '', 'bezahlt', $alt, $alt]);
$db->prepare('INSERT INTO projekt (anfrage_id, rechnung_nr, zahlungsstatus, erstellt, geaendert) VALUES (?,?,?,?,?)')->execute([$id('T-FRIST-PROJEKT'), 'RE-SYNTH-1', 'bezahlt', $sehrAlt, $jetzt - 30 * 86400]);
anf_aufbewahrung($db);
$da = fn(string $n): bool => (bool) $db->query('SELECT COUNT(*) FROM anfragen WHERE nr = ' . $db->quote($n))->fetchColumn();
t('7 Monate ohne Auftrag → gelöscht', $da('T-ALT-OHNE'), false);
t('7 Monate „Angebot gesendet“ ohne Angebotsnummer → gelöscht', $da('T-ALT-ANGEBOT'), false);
t('7 Monate mit Auftrag → bleibt', $da('T-ALT-AUFTRAG'), true);
t('7 Monate erledigt → bleibt', $da('T-ALT-ERLEDIGT'), true);
t('7 Monate mit Angebotsnummer im Projekt → bleibt', $da('T-ALT-NUMMER'), true);
t('7 Monate mit Zahlung im Projekt → bleibt', $da('T-ALT-BEZAHLT'), true);
t('1 Monat alt → bleibt', $da('T-NEU'), true);
t('Auftrag nach Ablauf der Aufbewahrungsfrist → gelöscht', $da('T-FRIST-ABGELAUFEN'), false);
t('Frist zählt ab der letzten Projektänderung (Rechnung später eingetragen) → bleibt', $da('T-FRIST-PROJEKT'), true);
t('Frische Anfrage aus dem Schlüssel-Test → bleibt', $da($nr), true);
// Unerwartete Projekttabelle: lieber nichts löschen
$m = new PDO('sqlite::memory:', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$m->exec('CREATE TABLE anfragen (id INTEGER PRIMARY KEY, nr TEXT, erstellt INTEGER, geaendert INTEGER, status TEXT)');
$m->exec('CREATE TABLE projekt (id INTEGER PRIMARY KEY, irgendwas TEXT)');
$m->exec("INSERT INTO anfragen (nr, erstellt, geaendert, status) VALUES ('M-ALT', $alt, $alt, 'neu')");
@anf_aufbewahrung($m);
t('Projekttabelle ohne erwartete Spalten → nichts gelöscht', (int) $m->query('SELECT COUNT(*) FROM anfragen')->fetchColumn(), 1);

// ── 4. Kalkulation ──────────────────────────────────────────────────────────────────────────────────
if (is_file($root . '/inc/kalkulation.php')) {
    gruppe('Kalkulation (inc/kalkulation.php, synthetische Beträge)');
    require_once $root . '/inc/kalkulation.php';
    t('Verkauf = Kosten / (1 − Marge): 500 € bei 50 % → 1.000 € (synthetisch)', kalk_verkauf_cent(50000, 5000), 100000);
    t('Verkauf wird auf den Cent aufgerundet: 100 € bei 30 % → 142,86 €', kalk_verkauf_cent(10000, 3000), 14286);
    t('Marge 0 % → Verkauf = Kosten', kalk_verkauf_cent(12345, 0), 12345);
    t('Marge über 90 % wird auf 90 % begrenzt', kalk_verkauf_cent(10000, 9900), kalk_verkauf_cent(10000, 9000));
    t('Ohne Kosten kein Preis', kalk_verkauf_cent(0, 5000), 0);
    t('Brutto kaufmännisch gerundet (142,86 € → 170,00 €)', kalk_brutto_cent(14286), 17000);
    t('Marge zurückgerechnet (125,00 € bei 100 € Kosten) = 20 %', kalk_marge_bp(12500, 10000), 2000);
    t('Beträge lesen: „1.234,56“, „650“, „1.234“, „-5“',
      [kalk_betrag('1.234,56')[0], kalk_betrag('650')[0], kalk_betrag('1.234')[0], kalk_betrag('-5')[0]], [123456, 65000, 123400, null]);
    t('Prozent lesen: „20“, „20,5“, „95“ (zu hoch)', [kalk_prozent('20')[0], kalk_prozent('20,5')[0], kalk_prozent('95')[0]], [2000, 2050, null]);
    $e = kalk_eingabe(['posten' => ['produktion' => '400', 'montage' => '150', 'design' => '50', 'projekt' => '0', 'reise' => '0', 'lieferung' => '0', 'geraet' => '0', 'sonstiges' => '0'],
                       'risiko_art' => 'prozent', 'risiko' => '10', 'marge' => '50']);
    $r = kalk_rechnen($e, 500, 'ab', 5000);
    t('Rechnung: 600 € + 10 % Risiko = 660 € Kosten', [$r['zwischensumme_cent'], $r['risiko_cent'], $r['kosten_cent']], [60000, 6000, 66000]);
    t('Rechnung: Verkauf 1.320,00 € netto, Marge ≥ 50 % (synthetisch)', [$r['verkauf_netto_cent'], $r['marge_bp'], kalk_marge_bp($r['verkauf_netto_cent'], 66000) >= 5000], [132000, 5000, true]);
    t('Warnung, wenn der Listenpreis unter dem kalkulierten Preis liegt', (bool) array_filter($r['warnungen'], fn($w) => str_contains($w, 'Listenpreis')), true);
    t('Warnung bei Verlust zum Listenpreis', (bool) array_filter($r['warnungen'], fn($w) => str_contains($w, 'Verlust')), true);
    $ew = kalk_eingabe(['posten' => ['produktion' => '100', 'montage' => '0', 'design' => '0', 'projekt' => '0', 'reise' => '0', 'lieferung' => '0', 'geraet' => '0', 'sonstiges' => '0'],
                        'risiko_art' => 'prozent', 'risiko' => '0', 'marge' => '10']);
    $rw = kalk_rechnen($ew, null, 'ab', 0, 2000);
    t('Warnschwelle (synthetisch 20 %): 10 % Marge → Warnhinweis', (bool) array_filter($rw['warnungen'], fn($w) => str_contains($w, 'Warnschwelle')), true);
    t('Ohne Zielmarge (0) und ohne Warnschwelle → keine Zielwarnung', (bool) array_filter(kalk_rechnen($ew, null, 'ab', 0, null)['warnungen'], fn($w) => str_contains($w, 'Zielmarge') || str_contains($w, 'Warnschwelle')), false);
    // Review PD-R09: Menge in deutscher Schreibweise
    $mg = fn(string $v) => kalk_eingabe(['menge' => $v]);
    t('Menge lesen: „1.000“ = tausend, „1,5“, „1.000,5“, „2“', [$mg('1.000')['menge_milli'], $mg('1,5')['menge_milli'], $mg('1.000,5')['menge_milli'], $mg('2')['menge_milli']], [1000000, 1500, 1000500, 2000]);
    t('Menge „1,000.5“ (englische Schreibweise) → Fehler', (bool) array_filter($mg('1,000.5')['fehler'], fn($f) => str_starts_with($f, 'Menge')), true);
}

// ── 5. Upload-Prüfung ───────────────────────────────────────────────────────────────────────────────
gruppe('Upload-Prüfung (inc/upload.php)');
require_once $root . '/inc/upload.php';
$tmp = sys_get_temp_dir() . '/masar-upload-test-' . bin2hex(random_bytes(4));
mkdir($tmp);
function datei(string $dir, string $name, string $inhalt): string { $p = $dir . '/' . $name; file_put_contents($p, $inhalt); return $p; }
function zip_bauen(array $dateien, array $lokaleNamen = []): string   // kleines ZIP (gespeichert, ohne Kompression); $lokaleNamen: abweichender Name im lokalen Kopf
{
    $lokal = ''; $zentral = ''; $n = 0;
    foreach ($dateien as $name => $inhalt) {
        $name = (string) $name;
        $crc = crc32($inhalt); $len = strlen($inhalt); $off = strlen($lokal); $ln = (string) ($lokaleNamen[$name] ?? $name);
        $lokal .= pack('VvvvvvVVVvv', 0x04034b50, 20, 0, 0, 0, 0, $crc, $len, $len, strlen($ln), 0) . $ln . $inhalt;
        $zentral .= pack('VvvvvvvVVVvvvvvVV', 0x02014b50, 20, 20, 0, 0, 0, 0, $crc, $len, $len, strlen($name), 0, 0, 0, 0, 0, $off) . $name;
        $n++;
    }
    return $lokal . $zentral . pack('VvvvvVVv', 0x06054b50, 0, 0, $n, $n, strlen($zentral), strlen($lokal), 0);
}
$png = base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==');
$jpg = "\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" . str_repeat("\x00", 64) . "\xff\xd9";
$pdf = "%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n";
$pr = function (string $name, string $inhalt, ?int $groesse = null) use ($tmp): array { $p = datei($tmp, 'f-' . bin2hex(random_bytes(3)), $inhalt); return masar_upload_pruefen($p, $name, $groesse ?? strlen($inhalt)); };
t('Gültiges PNG wird angenommen', $pr('logo.png', $png), ['ok' => true, 'name' => 'logo.png', 'grund' => '']);
t('Gültiges PDF wird angenommen', $pr('plan.pdf', $pdf)['ok'], true);
t('Dateiname wird bereinigt („rechnung.php.jpg“ → „rechnung_php.jpg“)', $pr('rechnung.php.jpg', $jpg)['name'], 'rechnung_php.jpg');
t('Endung .php → abgelehnt', $pr('x.php', '<?php echo 1;')['grund'], 'Dateityp nicht erlaubt');
t('PHP-Inhalt mit Endung .jpg → abgelehnt', $pr('bild.jpg', '<?php system($_GET["c"]); ?>')['ok'], false);
t('JPEG mit eingebettetem PHP (Polyglott) → abgelehnt', $pr('bild.jpg', $jpg . '<?php echo 1; ?>')['grund'], 'eingebetteter Code');
t('Programmdatei (MZ) mit Endung .pdf → abgelehnt', $pr('handbuch.pdf', 'MZ' . str_repeat("\x00", 100) . '%PDF-1.4')['grund'], 'Programmdatei');
t('PDF mit JavaScript → abgelehnt', $pr('plan.pdf', $pdf . "<< /S /JavaScript /JS (app.alert(1)) >>")['grund'], 'PDF mit JavaScript oder Startbefehl');
t('Über 10 MB → abgelehnt', $pr('gross.pdf', $pdf, 11 * 1024 * 1024)['grund'], 'zu groß');
t('Leere Datei → abgelehnt', $pr('leer.png', '', 0)['ok'], false);
t('SVG mit Skript → abgelehnt', $pr('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')['grund'], 'SVG mit Skript oder externen Inhalten');
t('SVG mit onload → abgelehnt', $pr('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><rect width="1" height="1"/></svg>')['ok'], false);
t('SVG mit externem Bild → abgelehnt', $pr('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.invalid/x.png"/></svg>')['ok'], false);
t('Sauberes SVG → angenommen', $pr('logo.svg', '<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="#132e50"/></svg>')['ok'], true);
t('ZIP mit PDF und PNG → angenommen (nicht entpackt)', $pr('standorte.zip', zip_bauen(['plan.pdf' => $pdf, 'logo.png' => $png]))['ok'], true);
t('ZIP mit .exe → abgelehnt', $pr('standorte.zip', zip_bauen(['plan.pdf' => $pdf, 'setup.exe' => 'MZ']))['ok'], false);
t('ZIP mit .php → abgelehnt', $pr('standorte.zip', zip_bauen(['index.php' => '<?php']))['ok'], false);
t('ZIP im ZIP → abgelehnt', $pr('standorte.zip', zip_bauen(['innen.zip' => zip_bauen(['a.pdf' => $pdf])]))['ok'], false);
t('Kaputtes ZIP → abgelehnt', $pr('standorte.zip', "PK\x03\x04kaputt")['ok'], false);
// Review SEC2-05, MISS-01, MISS-02: Umgehungen der Upload-Prüfung
$svgKopf = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 10 10">';
t('SVG: <s:script> mit SVG-Präfix → abgelehnt', $pr('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg" xmlns:s="http://www.w3.org/2000/svg"><s:script>document.title=1</s:script></svg>')['ok'], false);
t('SVG: <h:script> im XHTML-Namensraum → abgelehnt', $pr('logo.svg', '<svg xmlns="http://www.w3.org/2000/svg"><h:script xmlns:h="http://www.w3.org/1999/xhtml">document.title=1</h:script></svg>')['ok'], false);
t('SVG: SMIL <set> mit &#104;ref/&#106;avascript → abgelehnt', $pr('logo.svg', $svgKopf . '<a href="#x"><set attributeName="&#104;ref" to="&#106;avascript:alert(1)"/><rect width="1" height="1"/></a></svg>')['ok'], false);
t('SVG: CSS-Escape \\75 rl( in <style> → abgelehnt', $pr('logo.svg', $svgKopf . '<style>rect{fill:\\75 rl(https://tracker.invalid/p.svg#a)}</style><rect width="1" height="1"/></svg>')['ok'], false);
t('SVG: @\\69mport → abgelehnt', $pr('logo.svg', $svgKopf . '<style>@\\69mport "https://tracker.invalid/a.css";</style></svg>')['ok'], false);
t('SVG: &#117;rl( im Attribut → abgelehnt', $pr('logo.svg', $svgKopf . '<rect width="1" height="1" fill="&#117;rl(https://tracker.invalid/p.svg#a)"/></svg>')['ok'], false);
t('SVG: xml-stylesheet → abgelehnt', $pr('logo.svg', '<?xml version="1.0"?><?xml-stylesheet href="https://tracker.invalid/a.css"?>' . $svgKopf . '<rect width="1" height="1"/></svg>')['ok'], false);
t('SVG: unbekanntes SVG-Element → abgelehnt', $pr('logo.svg', $svgKopf . '<cursor href="#a"/></svg>')['ok'], false);
t('SVG: kaputtes XML → abgelehnt', $pr('logo.svg', $svgKopf . '<rect width="1"></svg>')['ok'], false);
$inkscape = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>' . "\n" . '<!-- Created with Inkscape (http://www.inkscape.org/) -->' . "\n"
    . '<svg xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:cc="http://creativecommons.org/ns#" xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
    . 'xmlns:svg="http://www.w3.org/2000/svg" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    . 'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" viewBox="0 0 210 297" version="1.1">'
    . '<defs><linearGradient id="g"><stop offset="0" style="stop-color:#132e50"/><stop offset="1" style="stop-color:#58d0bd"/></linearGradient></defs>'
    . '<sodipodi:namedview id="base" pagecolor="#ffffff" inkscape:zoom="0.35"/><metadata><rdf:RDF><cc:Work rdf:about=""><dc:format>image/svg+xml</dc:format></cc:Work></rdf:RDF></metadata>'
    . '<style type="text/css"><![CDATA[ .st0{fill:url(#g);font-family:\'Barlow\'} ]]></style>'
    . '<g inkscape:label="Ebene 1" inkscape:groupmode="layer"><rect class="st0" width="100" height="50" x="10" y="10"/><use xlink:href="#g"/><text x="5" y="80">Masar</text>'
    . '<image width="1" height="1" xlink:href="data:image/png;base64,iVBORw0KGgo="/></g></svg>';
t('SVG: typische Inkscape-Datei mit Metadaten → angenommen', $pr('logo.svg', $inkscape)['ok'], true);
t('PDF: /J#61vaScript → abgelehnt', $pr('plan.pdf', $pdf . "<< /S /J#61vaScript /JS (app.alert(1)) >>")['ok'], false);
t('PDF: /L#61unch → abgelehnt', $pr('plan.pdf', $pdf . "<< /S /L#61unch /F (cmd.exe) >>")['ok'], false);
t('PDF: /OpenAction mit /URI allein → angenommen (normale Druck-PDF)', $pr('plan.pdf', $pdf . "<< /OpenAction 3 0 R >> << /S /URI /URI (https://example.invalid) >>")['ok'], true);
t('JPEG mit <?= … ?> → abgelehnt', $pr('bild.jpg', $jpg . '<?= `id` ?>')['grund'], 'eingebetteter Code');
t('JPEG mit <? system(…) ?> → abgelehnt', $pr('bild.jpg', $jpg . '<? system($_GET[1]); ?>')['grund'], 'eingebetteter Code');
t('JPEG mit XMP-Metadaten (<?xpacket) → angenommen', $pr('bild.jpg', $jpg . '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"></x:xmpmeta><?xpacket end="w"?>')['ok'], true);
t('ZIP: lokaler Name evil.exe, Inhaltsverzeichnis plan.pdf → abgelehnt', $pr('standorte.zip', zip_bauen(['plan.pdf' => $pdf], ['plan.pdf' => 'evil.exe']))['ok'], false);
t('ZIP: „evil.exe “ (Leerzeichen am Ende) → abgelehnt', $pr('standorte.zip', zip_bauen(['evil.exe ' => 'MZ']))['ok'], false);
t('ZIP: „plan.pdf.“ (Punkt am Ende) → abgelehnt', $pr('standorte.zip', zip_bauen(['plan.pdf.' => $pdf]))['ok'], false);
t('ZIP: .url-Datei → abgelehnt', $pr('standorte.zip', zip_bauen(['x.url' => "[InternetShortcut]\nURL=file://x"]))['ok'], false);
t('ZIP: Richtungszeichen U+202E → abgelehnt', $pr('standorte.zip', zip_bauen(["rechnung\u{202E}fdp.exe" => 'MZ']))['ok'], false);
t('ZIP: Datei ohne Endung → abgelehnt', $pr('standorte.zip', zip_bauen(['programm' => "\x7fELF"]))['ok'], false);
t('ZIP: unbekannte Endung (.xyz) → abgelehnt', $pr('standorte.zip', zip_bauen(['daten.xyz' => 'x']))['ok'], false);
t('ZIP mit Ordner, Mac-Begleitdateien, TIFF, Schrift und DOCX → angenommen', $pr('druckdaten.zip', zip_bauen([
    'Druckdaten/' => '', 'Druckdaten/plan.pdf' => $pdf, 'Druckdaten/foto.tif' => 'II*', 'Druckdaten/Barlow.ttf' => 'x', 'Druckdaten/text.docx' => 'PK',
    '__MACOSX/Druckdaten/._plan.pdf' => 'x', '__MACOSX/._Druckdaten' => 'x', 'Druckdaten/.DS_Store' => 'x']))['ok'], true);
t('ZIP mit unkomprimierter DOCX (innere PK-Köpfe gehören zum Inhalt) → angenommen', $pr('texte.zip', zip_bauen(['brief.docx' => zip_bauen(['[Content_Types].xml' => '<x/>', 'word/document.xml' => '<w/>'])]))['ok'], true);
t('ZIP mit verstecktem Eintrag vor dem ersten Eintrag → abgelehnt', $pr('standorte.zip', (function () use ($pdf) {
    $z = zip_bauen(['plan.pdf' => $pdf]); $vor = pack('VvvvvvVVVvv', 0x04034b50, 20, 0, 0, 0, 0, 0, 2, 2, 8, 0) . 'evil.exe' . 'MZ';
    // Offsets im Inhaltsverzeichnis um die Länge des versteckten Kopfes verschieben
    $n = strlen($vor); $cd = strrpos($z, "PK\x01\x02"); $z = substr_replace($z, pack('V', $n), $cd + 42, 4);
    $eocd = strrpos($z, "PK\x05\x06"); $off = unpack('V', substr($z, $eocd + 16, 4))[1]; $z = substr_replace($z, pack('V', $off + $n), $eocd + 16, 4);
    return $vor . $z;
})())['grund'], 'ZIP mit verstecktem Eintrag');
array_map('unlink', glob($tmp . '/*')); rmdir($tmp);

echo "\n$pass bestanden, $fail fehlgeschlagen\n";
exit($fail ? 1 : 0);
