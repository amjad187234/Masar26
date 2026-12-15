<?php
/**
 * Anfragen-Speicher – Masar Werbeagentur
 *
 * Jede Anfrage (Formular, E-Mail-Assistent, WhatsApp-Assistent) bekommt eine
 * Nummer (ANF-2026-0001) und wird in data/anfragen.sqlite gespeichert.
 * Die Datei liegt im gesperrten Ordner data/ und ist nicht im Git-Repository.
 *
 * Benachrichtigung per Telegram: bewusst OHNE personenbezogene Daten
 * (nur Nummer, Leistung, Ort, Quelle) – die Details stehen nur in der
 * geschützten Übersicht /admin/anfragen.php.
 *
 * Aufbewahrung: Anfragen ohne Auftrag werden nach 6 Monaten automatisch gelöscht (wie in der Datenschutzerklärung),
 * sofern sie nicht vorher gelöscht wurden. Anfragen mit Auftrag (Status „Auftrag“/„Erledigt“) oder mit einer
 * Angebots-/Rechnungsnummer in der Tabelle „projekt“ bleiben bis zum Ende der Aufbewahrungsfrist
 * ('aufbewahrung_auftrag_jahre' in kontakt-config.php, Standard 6 Jahre – rechtlich zu prüfen, siehe anf_aufbewahrung()).
 *
 * Dezember 2026 (nachgerüstet, nur neue Spalten): einstieg (gewählter Weg), kanal (technischer Weg),
 * quelle_kunde (Antwort des Kunden „Wie sind Sie auf uns aufmerksam geworden?“), regionen (alle gewählten bzw.
 * erkannten Regionen/Orte als JSON), status_token_hash + status_token_bis (persönlicher Status-Link, nur der Hashwert).
 */

declare(strict_types=1);

require_once __DIR__ . '/schutz.php';           // Mengenbegrenzung, IP-Schlüssel, Herkunftsprüfung, keine Fehlerausgabe

date_default_timezone_set('Europe/Berlin');   // Server läuft auf UTC – Zeiten in deutscher Zeit anzeigen

const ANF_DB         = __DIR__ . '/../data/anfragen.sqlite';
const ANF_KONFIG     = __DIR__ . '/../kontakt-config.php';
const ANF_MONATE     = 6;
const ANF_STATUS     = ['neu' => 'Neu', 'kontakt' => 'In Kontakt', 'angebot' => 'Angebot gesendet', 'auftrag' => 'Auftrag', 'erledigt' => 'Erledigt', 'verloren' => 'Kein Auftrag'];

/**
 * Fehlermeldung, falls kontakt-config.php einen Tippfehler enthält ('' = alles in Ordnung).
 * Nur für das Fehlerprotokoll – die Meldung kann Teile von Passwörtern oder Tokens enthalten
 * und darf deshalb nie im Browser erscheinen (dort nur anf_konfig_fehler_zeile()).
 */
function anf_konfig_fehler(): string
{
    anf_konfig();
    return $GLOBALS['ANF_KONFIG_FEHLER'] ?? '';
}

/** Zeile des Tippfehlers in kontakt-config.php (0 = keine Angabe). */
function anf_konfig_fehler_zeile(): int
{
    anf_konfig();
    return (int) ($GLOBALS['ANF_KONFIG_FEHLER_ZEILE'] ?? 0);
}

function anf_konfig(): array
{
    static $k = null;
    if ($k === null) {
        $k = [];
        if (is_readable(ANF_KONFIG)) {
            // Tippfehler in kontakt-config.php dürfen die Seite nicht lahmlegen
            try { $k = require ANF_KONFIG; } catch (Throwable $e) {
                error_log('kontakt-config.php: ' . $e->getMessage());
                $GLOBALS['ANF_KONFIG_FEHLER'] = $e->getMessage() . ' (Zeile ' . $e->getLine() . ')';
                $GLOBALS['ANF_KONFIG_FEHLER_ZEILE'] = $e->getLine();
                $k = [];
            }
        }
        if (!is_array($k)) $k = [];
        // Beim Kopieren aus Telegram kommt oft Text mit – nur Token bzw. Chat-ID übernehmen
        if (preg_match('/\d{6,}:[A-Za-z0-9_-]{30,}/', (string) ($k['telegram_token'] ?? ''), $m)) $k['telegram_token'] = $m[0];
        if (preg_match('/-?\d{5,}/', (string) ($k['telegram_chat'] ?? ''), $m)) $k['telegram_chat'] = $m[0];
    }
    return $k;
}

function anf_db(): ?PDO
{
    static $pdo = null;
    if ($pdo instanceof PDO) return $pdo;
    if (!class_exists('PDO') || !in_array('sqlite', PDO::getAvailableDrivers(), true)) return null;
    try {
        $pdo = new PDO('sqlite:' . ANF_DB, null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
        $pdo->exec('PRAGMA journal_mode = WAL');
        $pdo->exec('CREATE TABLE IF NOT EXISTS anfragen (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nr TEXT UNIQUE,
            erstellt INTEGER NOT NULL,
            geaendert INTEGER NOT NULL,
            quelle TEXT,
            seite TEXT,
            status TEXT NOT NULL DEFAULT "neu",
            name TEXT, firma TEXT, email TEXT, telefon TEXT, ort TEXT,
            leistung TEXT, zusammenfassung TEXT, daten TEXT,
            notiz TEXT DEFAULT ""
        )');
        $pdo->exec('CREATE INDEX IF NOT EXISTS i_status ON anfragen(status)');
        // Stadt und Region (nachgerüstet) – bestehende Anfragen werden einmalig zugeordnet
        $spalten = array_column($pdo->query('PRAGMA table_info(anfragen)')->fetchAll(), 'name');
        if (!in_array('stadt', $spalten, true)) {
            $pdo->exec('ALTER TABLE anfragen ADD COLUMN stadt TEXT DEFAULT ""');
            $pdo->exec('ALTER TABLE anfragen ADD COLUMN region TEXT DEFAULT ""');
            $up = $pdo->prepare('UPDATE anfragen SET stadt = ?, region = ? WHERE id = ?');
            foreach ($pdo->query('SELECT id, ort, seite FROM anfragen')->fetchAll() as $r) {
                [$st, $rg] = anf_stadt((string) $r['ort'], (string) $r['seite']);
                $up->execute([$st, $rg, $r['id']]);
            }
        }
        $pdo->exec('CREATE INDEX IF NOT EXISTS i_stadt ON anfragen(stadt)');
        // Beratungstermine (nachgerüstet)
        $spalten = array_column($pdo->query('PRAGMA table_info(anfragen)')->fetchAll(), 'name');
        foreach (['termin' => 'INTEGER', 'termin_dauer' => 'INTEGER', 'termin_art' => 'TEXT', 'sprache' => 'TEXT', 'erste_reaktion' => 'INTEGER',
                  'hinweis' => 'TEXT', 'termin_wunsch' => 'TEXT', 'termin_wunsch_zeit' => 'INTEGER'] as $sp => $typ) {
            if (!in_array($sp, $spalten, true)) $pdo->exec("ALTER TABLE anfragen ADD COLUMN $sp $typ");
        }
        $pdo->exec('CREATE INDEX IF NOT EXISTS i_termin ON anfragen(termin)');
        // Dezember 2026: Einstieg, Kanal, Quelle laut Kunde, alle Regionen, Status-Link (nur neue Spalten, bestehende Daten bleiben)
        anf_migration_2026_12($pdo);
        // Aufbewahrungsfrist (Anfragen ohne Auftrag 6 Monate; mit Auftrag bzw. Angebots-/Rechnungsnummer länger)
        anf_aufbewahrung($pdo);
    } catch (Throwable $e) {
        error_log('Anfragen-DB: ' . $e->getMessage());
        $pdo = null;
    }
    return $pdo;
}

// ─── Einstieg, Kanal, Quelle laut Kunde (Dezember 2026) ─────────────────
/** Gewählter Weg bzw. Werkzeug (Schlüssel => Anzeige). „formular“ = klassisches Formular ohne Assistent. */
const ANF_EINSTIEGE = [
    'schnell' => 'Schnell-Anfrage', 'produkt' => 'Produkt konfigurieren', 'grossprojekt' => 'Großprojekt / mehrere Standorte',
    'konfigurator' => 'Konfigurator', 'genehmigung' => 'Genehmigungs-Check', 'druckcheck' => 'Druckdaten-Check',
    'messestand-3d' => 'Messestand-3D-Planer', 'termin' => 'Terminbuchung', 'formular' => 'Klassisches Formular',
];
/** Einstiege, die als „Werkzeug“ zählen (Filter „Konfigurator & andere Werkzeuge“). */
const ANF_WERKZEUGE = ['konfigurator', 'genehmigung', 'druckcheck', 'messestand-3d'];
/** Technischer Weg der Anfrage – nicht mit der Antwort des Kunden verwechseln. */
const ANF_KANAELE = ['website-formular' => 'Website-Formular', 'whatsapp' => 'WhatsApp (über die Website gespeichert)', 'rueckruf' => 'Rückruf-Wunsch', 'termin' => 'Terminbuchung'];
/** „Wie sind Sie auf uns aufmerksam geworden?“ – genau diese Antworten (freiwillig). */
const ANF_QUELLEN_KUNDE = [
    'google' => 'Google', 'chatgpt' => 'ChatGPT', 'ki_andere' => 'Gemini / Perplexity / andere KI', 'social' => 'Instagram / Facebook',
    'empfehlung' => 'Persönliche Empfehlung', 'bestandskunde' => 'Bestandskunde', 'sonstiges' => 'Sonstiges', 'keine_angabe' => 'Keine Angabe',
];
/** Status, die einen Auftrag bedeuten (werden nicht nach 6 Monaten gelöscht). */
const ANF_STATUS_AUFTRAG = ['auftrag', 'erledigt'];

/** Einstieg aus Schlüssel oder Anzeige-Text („Schnell-Anfrage“) → Schlüssel, sonst ''. */
function anf_einstieg_key(string $wert): string
{
    $w = trim($wert);
    if ($w === '') return '';
    if (isset(ANF_EINSTIEGE[$w])) return $w;
    foreach (ANF_EINSTIEGE as $k => $name) if (strcasecmp($name, $w) === 0) return $k;
    if (strcasecmp($w, 'Großprojekt') === 0 || $w === 'projekt') return 'grossprojekt';
    return '';
}

/** Antwort auf „Wie sind Sie auf uns aufmerksam geworden?“ prüfen: nur Werte aus ANF_QUELLEN_KUNDE (Schlüssel oder Text), sonst ''. */
function anf_quelle_kunde_key(string $wert): string
{
    $w = trim($wert);
    if ($w === '') return '';
    if (isset(ANF_QUELLEN_KUNDE[$w])) return $w;
    foreach (ANF_QUELLEN_KUNDE as $k => $name) if ($name === $w) return $k;
    return '';
}

/** Technischer Kanal aus der bisherigen Spalte „quelle“ (für neue Anfragen ohne Angabe und für die Nachrüstung). */
function anf_kanal_aus_quelle(string $quelle): string
{
    if ($quelle === 'E-Mail-Formular') return 'website-formular';
    if ($quelle === 'Terminbuchung') return 'termin';
    if ($quelle === 'Rückruf-Assistent') return 'rueckruf';
    if ($quelle === 'WhatsApp-Assistent' || str_starts_with($quelle, 'WhatsApp · ')) return 'whatsapp';
    return '';
}

/** Kleine Tabelle für Merker (z. B. „Nachrüstung erledigt“) – nur angelegt, nie geleert. */
function anf_meta(PDO $pdo, string $k, ?string $setzen = null): string
{
    $pdo->exec('CREATE TABLE IF NOT EXISTS anf_meta (k TEXT PRIMARY KEY, v TEXT)');
    if ($setzen !== null) { $pdo->prepare('INSERT OR REPLACE INTO anf_meta (k, v) VALUES (?, ?)')->execute([$k, $setzen]); return $setzen; }
    $st = $pdo->prepare('SELECT v FROM anf_meta WHERE k = ?'); $st->execute([$k]);
    return (string) ($st->fetchColumn() ?: '');
}

/**
 * Nachrüstung Dezember 2026 – nur ADD COLUMN, CREATE TABLE/INDEX IF NOT EXISTS und UPDATE auf die NEUEN, noch leeren Spalten.
 * Bestehende Werte (stadt, region, quelle …) bleiben unverändert. Einstieg/Kanal/Regionen werden für alte Anfragen nur
 * eingetragen, wenn sie sich sicher aus vorhandenen Spalten ergeben; quelle_kunde bleibt bei alten Anfragen leer (nie raten).
 */
function anf_migration_2026_12(PDO $pdo): void
{
    $spalten = array_column($pdo->query('PRAGMA table_info(anfragen)')->fetchAll(), 'name');
    $neu = false;
    foreach (['einstieg' => 'TEXT', 'kanal' => 'TEXT', 'quelle_kunde' => 'TEXT', 'regionen' => 'TEXT',
              'status_token_hash' => 'TEXT', 'status_token_bis' => 'INTEGER'] as $sp => $typ) {
        if (!in_array($sp, $spalten, true)) { $pdo->exec("ALTER TABLE anfragen ADD COLUMN $sp $typ"); $neu = true; }
    }
    $pdo->exec('CREATE INDEX IF NOT EXISTS i_token ON anfragen(status_token_hash)');
    if (!$neu && anf_meta($pdo, 'nachruestung_2026_12') !== '') return;
    // Nachrüstung: nur leere neue Spalten füllen, nur aus eindeutigen Angaben
    $pdo->beginTransaction();
    try {
        $up = $pdo->prepare("UPDATE anfragen SET kanal = CASE WHEN COALESCE(kanal, '') = '' THEN ? ELSE kanal END,
                                                 einstieg = CASE WHEN COALESCE(einstieg, '') = '' THEN ? ELSE einstieg END,
                                                 regionen = CASE WHEN COALESCE(regionen, '') = '' THEN ? ELSE regionen END WHERE id = ?");
        $werkzeug = ['WhatsApp · Konfigurator' => 'konfigurator', 'WhatsApp · Genehmigungs-Check' => 'genehmigung', 'WhatsApp · Druckdaten-Check' => 'druckcheck', 'WhatsApp · Messestand-3D' => 'messestand-3d'];
        foreach ($pdo->query("SELECT id, quelle, daten FROM anfragen WHERE COALESCE(kanal, '') = '' OR COALESCE(einstieg, '') = '' OR COALESCE(regionen, '') = ''")->fetchAll() as $r) {
            $quelle = (string) $r['quelle'];
            $daten = json_decode((string) $r['daten'], true); if (!is_array($daten)) $daten = [];
            $kanal = anf_kanal_aus_quelle($quelle);
            $einstieg = $quelle === 'Terminbuchung' ? 'termin' : ($werkzeug[$quelle] ?? anf_einstieg_key(is_string($daten['Einstieg'] ?? null) ? $daten['Einstieg'] : ''));
            // Regionen nur aus der ausdrücklichen Auswahl im Großprojekt (Feld „Regionen“), nie aus Ort oder Seite geraten
            $regionen = is_string($daten['Regionen'] ?? null) && trim($daten['Regionen']) !== '' ? anf_regionen_json(anf_regionen_auswahl($daten['Regionen'])) : '';
            if ($kanal !== '' || $einstieg !== '' || $regionen !== '') $up->execute([$kanal, $einstieg, $regionen, $r['id']]);
        }
        anf_meta($pdo, 'nachruestung_2026_12', (string) time());
        $pdo->commit();
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }
}

/** Aufbewahrung für Anfragen mit Auftrag bzw. Angebots-/Rechnungsnummer in Jahren (0 = nie automatisch löschen). Rechtlich zu prüfen. */
function anf_aufbewahrung_jahre(): int
{
    $k = anf_konfig();
    if (!array_key_exists('aufbewahrung_auftrag_jahre', $k)) return 6;
    return max(0, min(30, (int) $k['aufbewahrung_auftrag_jahre']));
}

/**
 * SQL-Bedingung „Anfrage ist geschützt“ (Auftrag, oder Angebots-/Rechnungsnummer in der Tabelle „projekt“ der
 * Projektverwaltung). null = Tabelle „projekt“ hat nicht die erwarteten Spalten → zur Sicherheit gar nichts löschen.
 */
function anf_schutz_sql(PDO $pdo): ?string
{
    $schutz = "status IN ('" . implode("','", ANF_STATUS_AUFTRAG) . "')";
    $gibt = $pdo->query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projekt'")->fetchColumn();
    if (!$gibt) return $schutz;
    $sp = array_column($pdo->query('PRAGMA table_info(projekt)')->fetchAll(), 'name');
    $ref = array_values(array_intersect(['angebot_nr', 'rechnung_nr'], $sp));
    if (!in_array('anfrage_id', $sp, true) || !$ref) return null;
    $teile = array_map(static fn($c) => "COALESCE(p.$c, '') <> ''", $ref);
    // Projektverwaltung (inc/projekt.php): Zahlung eingegangen bzw. Auftrag erteilt zählt ebenfalls (Vorschlag PRJ_AUFBEWAHREN_SQL)
    if (in_array('zahlungsstatus', $sp, true)) $teile[] = "p.zahlungsstatus IN ('anzahlung', 'bezahlt', 'ueberfaellig')";
    if (in_array('status_projekt', $sp, true)) $teile[] = "p.status_projekt IN ('auftrag', 'umsetzung', 'abgeschlossen')";
    $nummer = implode(' OR ', $teile);
    // anfrage_id darf die Zeilennummer (id) oder die Anfragenummer (ANF-…) sein
    return "($schutz OR EXISTS (SELECT 1 FROM projekt p WHERE (p.anfrage_id = anfragen.id OR p.anfrage_id = anfragen.nr) AND ($nummer)))";
}

/** Ist diese Anfrage vor der 6-Monats-Löschung geschützt (Auftrag oder Angebots-/Rechnungsnummer)? */
function anf_geschuetzt(array $r): bool
{
    $db = anf_db(); if (!$db) return in_array((string) ($r['status'] ?? ''), ANF_STATUS_AUFTRAG, true);
    try {
        $sql = anf_schutz_sql($db);
        if ($sql === null) return true;
        $st = $db->prepare("SELECT $sql FROM anfragen WHERE id = ?"); $st->execute([(int) ($r['id'] ?? 0)]);
        return (bool) $st->fetchColumn();
    } catch (Throwable $e) { return true; }
}

/**
 * Löschfristen: Anfragen ohne Auftrag nach 6 Monaten (Datenschutzerklärung Abschnitt 6, unverändert).
 * Geschützte Anfragen (Auftrag / Angebots-/Rechnungsnummer) erst nach Ablauf von 'aufbewahrung_auftrag_jahre'
 * (Standard 6) – gezählt ab Ende des Kalenderjahres der letzten Änderung der Anfrage oder ihrer Projektzeile
 * (wie § 257 Abs. 5 HGB); 0 = nie automatisch. Die Frist (6, 8 oder 10 Jahre) legt der Inhaber mit der Steuerberatung fest.
 * Achtung: Diese Regel und der Datenschutztext D-7 (intern/masar-2027/PRIVACY-DISCLOSURE-DRAFTS.md) nur gemeinsam ausliefern.
 * Fehlt etwas Erwartetes in der Tabelle „projekt“, wird in diesem Lauf nichts gelöscht (lieber zu lange als zu kurz).
 */
function anf_aufbewahrung(PDO $pdo): void
{
    $sql = anf_schutz_sql($pdo);
    if ($sql === null) { error_log('Anfragen-DB: Tabelle projekt ohne anfrage_id/angebot_nr/rechnung_nr – automatische Löschung ausgesetzt.'); return; }
    // Zahlen direkt als int einsetzen: ein gebundener Parameter wäre Text, und „Ausdruck < Text“ ist in SQLite immer wahr
    $pdo->exec('DELETE FROM anfragen WHERE erstellt < ' . (int) (time() - ANF_MONATE * 30 * 86400) . " AND NOT $sql");
    $jahre = anf_aufbewahrung_jahre();
    if ($jahre > 0) {
        $grenze = (int) mktime(0, 0, 0, 1, 1, (int) date('Y') - $jahre);   // z. B. 2033 bei 6 Jahren: alles, was zuletzt vor dem 1.1.2027 geändert wurde
        // Letzte Änderung = auch die letzte Änderung der Projektzeile (z. B. Rechnung erst später eingetragen) – Review SEC2-08.
        // Das verlängert die Frist nur, es wird nie früher gelöscht.
        $projekt = '0';
        $gibt = $pdo->query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projekt'")->fetchColumn();
        if ($gibt && in_array('geaendert', array_column($pdo->query('PRAGMA table_info(projekt)')->fetchAll(), 'name'), true)) {
            $projekt = 'COALESCE((SELECT MAX(p2.geaendert) FROM projekt p2 WHERE p2.anfrage_id = anfragen.id OR p2.anfrage_id = anfragen.nr), 0)';
        }
        $pdo->exec("DELETE FROM anfragen WHERE $sql AND MAX(erstellt, COALESCE(geaendert, 0), $projekt) < $grenze");
    }
}

const ANF_REGIONEN = ['Berlin' => 'Berlin', 'Brandenburg' => 'Brandenburg', 'NRW' => 'NRW', 'Hamburg' => 'Hamburg', 'Sonstige' => 'Sonstige'];

/** Bekannte Orte: Suchwort (kleingeschrieben, ä→ae …) => [Anzeigename, Region] */
const ANF_ORTE = [
    'berlin' => ['Berlin', 'Berlin'],
    'potsdam' => ['Potsdam', 'Brandenburg'], 'bernau' => ['Bernau', 'Brandenburg'],
    'brandenburganderhavel' => ['Brandenburg an der Havel', 'Brandenburg'], 'brandenburghavel' => ['Brandenburg an der Havel', 'Brandenburg'],
    'frankfurtoder' => ['Frankfurt (Oder)', 'Brandenburg'], 'koenigswusterhausen' => ['Königs Wusterhausen', 'Brandenburg'],
    'eberswalde' => ['Eberswalde', 'Brandenburg'], 'falkensee' => ['Falkensee', 'Brandenburg'],
    'teltow' => ['Teltow / Kleinmachnow', 'Brandenburg'], 'kleinmachnow' => ['Teltow / Kleinmachnow', 'Brandenburg'],
    'fuerstenwalde' => ['Fürstenwalde', 'Brandenburg'], 'hennigsdorf' => ['Hennigsdorf', 'Brandenburg'],
    'neuruppin' => ['Neuruppin', 'Brandenburg'], 'rathenow' => ['Rathenow', 'Brandenburg'], 'zossen' => ['Zossen', 'Brandenburg'],
    'luckenwalde' => ['Luckenwalde', 'Brandenburg'], 'jueterbog' => ['Jüterbog', 'Brandenburg'], 'beelitz' => ['Beelitz', 'Brandenburg'],
    'oranienburg' => ['Oranienburg', 'Brandenburg'], 'cottbus' => ['Cottbus', 'Brandenburg'], 'strausberg' => ['Strausberg', 'Brandenburg'],
    'ludwigsfelde' => ['Ludwigsfelde', 'Brandenburg'], 'schoenefeld' => ['Schönefeld', 'Brandenburg'], 'werder' => ['Werder (Havel)', 'Brandenburg'],
    'nauen' => ['Nauen', 'Brandenburg'], 'wildau' => ['Wildau', 'Brandenburg'], 'stahnsdorf' => ['Stahnsdorf', 'Brandenburg'],
    'koeln' => ['Köln', 'NRW'], 'duesseldorf' => ['Düsseldorf', 'NRW'], 'dortmund' => ['Dortmund', 'NRW'], 'essen' => ['Essen', 'NRW'],
    'bochum' => ['Bochum', 'NRW'], 'herne' => ['Herne', 'NRW'], 'muelheim' => ['Mülheim an der Ruhr', 'NRW'], 'bottrop' => ['Bottrop', 'NRW'],
    'duisburg' => ['Duisburg', 'NRW'], 'gelsenkirchen' => ['Gelsenkirchen', 'NRW'], 'oberhausen' => ['Oberhausen', 'NRW'],
    'wuppertal' => ['Wuppertal', 'NRW'], 'bonn' => ['Bonn', 'NRW'], 'leverkusen' => ['Leverkusen', 'NRW'], 'neuss' => ['Neuss', 'NRW'],
    'hagen' => ['Hagen', 'NRW'], 'recklinghausen' => ['Recklinghausen', 'NRW'], 'krefeld' => ['Krefeld', 'NRW'],
    'moenchengladbach' => ['Mönchengladbach', 'NRW'], 'muenster' => ['Münster', 'NRW'], 'bielefeld' => ['Bielefeld', 'NRW'], 'aachen' => ['Aachen', 'NRW'],
    'hamburg' => ['Hamburg', 'Hamburg'], 'altona' => ['Hamburg-Altona', 'Hamburg'], 'eimsbuettel' => ['Hamburg-Eimsbüttel', 'Hamburg'],
    'wandsbek' => ['Hamburg-Wandsbek', 'Hamburg'], 'harburg' => ['Hamburg-Harburg', 'Hamburg'], 'bergedorf' => ['Hamburg-Bergedorf', 'Hamburg'],
];

/**
 * Berliner Bezirke und Ortsteile ohne das Wort „Berlin“ (Review SEC2-02: „Wedding“, „Neukölln“ … landeten unter „Sonstige“).
 * Stadt bleibt „Berlin“ wie bei „Berlin-Wedding“; die genaue Angabe steht weiter in der Spalte „ort“.
 * Erst nach Ortsnamen und Postleitzahl geprüft (anf_ort_erkennen), damit gleichnamige Orte mit PLZ außerhalb Berlins nicht
 * Berlin werden. Mehrdeutige Namen fehlen bewusst (Mitte → nur mit Berliner Herkunftsseite, Buckow, Britz, Hermsdorf,
 * Schmargendorf, Heinersdorf, Lichterfelde, Blankenburg, Karow, Westend, Buch – gibt es auch in Brandenburg bzw. anderswo).
 */
const ANF_BERLIN_TEILE = [
    'wedding', 'gesundbrunnen', 'moabit', 'tiergarten', 'hansaviertel', 'kreuzberg', 'friedrichshain', 'neukoelln', 'gropiusstadt',
    'rudow', 'spandau', 'staaken', 'kladow', 'gatow', 'haselhorst', 'siemensstadt', 'charlottenburg', 'wilmersdorf', 'halensee',
    'grunewald', 'schoeneberg', 'friedenau', 'tempelhof', 'mariendorf', 'marienfelde', 'lichtenrade', 'steglitz', 'zehlendorf',
    'dahlem', 'lankwitz', 'wannsee', 'nikolassee', 'treptow', 'koepenick', 'adlershof', 'johannisthal', 'oberschoeneweide',
    'niederschoeneweide', 'friedrichshagen', 'mueggelheim', 'lichtenberg', 'friedrichsfelde', 'karlshorst', 'hohenschoenhausen',
    'marzahn', 'hellersdorf', 'kaulsdorf', 'mahlsdorf', 'biesdorf', 'pankow', 'prenzlauerberg', 'weissensee', 'niederschoenhausen',
    'reinickendorf', 'tegel', 'wittenau', 'frohnau', 'heiligensee', 'maerkischesviertel', 'alttreptow', 'plaenterwald', 'baumschulenweg',
];

/** Text für den Ortsvergleich: klein, ä→ae …, nur Buchstaben/Ziffern, Wörter mit Leerzeichen am Rand. */
function anf_ort_woerter(string $text): string
{
    $t = strtr(mb_strtolower($text), ['ä' => 'ae', 'ö' => 'oe', 'ü' => 'ue', 'ß' => 'ss']);
    return ' ' . trim(preg_replace('/[^a-z0-9]+/', ' ', $t) ?? '') . ' ';
}

/**
 * Alle bekannten Orte in einem Text, nach Position: [[Position, Stadt, Region], …].
 * Ganze Wörter („Berliner Straße“ ≠ Berlin, „Hessen“ ≠ Essen); lange Namen auch zusammengeschrieben.
 */
function anf_ort_namen(string $text): array
{
    $woerter = anf_ort_woerter($text);
    if (trim($woerter) === '') return [];
    $kompakt = str_replace(' ', '', $woerter);
    $treffer = [];
    foreach (ANF_ORTE as $wort => [$stadt, $region]) {
        $p = strpos($woerter, ' ' . $wort . ' ');
        if ($p === false && strlen($wort) >= 10) $p = strpos($kompakt, $wort);
        if ($p !== false && !isset($treffer[$stadt])) $treffer[$stadt] = [$p, $stadt, $region];
    }
    $treffer = array_values($treffer);
    usort($treffer, static fn($a, $b) => $a[0] <=> $b[0]);
    return $treffer;
}

/** Region einer Postleitzahl ('' = unbekannt). */
function anf_plz_region(int $plz): string
{
    $zwei = intdiv($plz, 1000);
    if ($plz >= 10115 && $plz <= 14199) return 'Berlin';
    if (($plz >= 14400 && $plz <= 16999) || $zwei === 3) return 'Brandenburg';
    if (in_array($zwei, [32, 33, 40, 41, 42, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 57, 58, 59], true)) return 'NRW';
    if (($plz >= 20000 && $plz <= 21149) || ($plz >= 22000 && $plz <= 22769)) return 'Hamburg';
    return '';
}

/**
 * Ort aus der Angabe des Kunden – ohne Herkunftsseite: Ortsname (frühester Treffer: „Berlin-Wedding“, „Essen-Rüttenscheid“),
 * sonst Postleitzahl, sonst nur ein Bundesland („NRW“, „Nordrhein-Westfalen“, „Brandenburg“, „Hamburg“). null = nicht erkannt.
 */
function anf_ort_erkennen(string $ort): ?array
{
    $ort = trim($ort);
    if ($ort === '') return null;
    if ($n = anf_ort_namen($ort)) return [$n[0][1], $n[0][2]];
    if (preg_match('/\b(\d{5})\b/', $ort, $m) && ($rg = anf_plz_region((int) $m[1])) !== '') {
        $rest = trim(preg_replace(['/\b\d{5}\b/', '/\s+/u'], ['', ' '], $ort) ?? '', " ,;");
        if ($rg === 'Berlin') return ['Berlin', 'Berlin'];
        return [$rest !== '' ? $rest : ($rg === 'Hamburg' ? 'Hamburg' : 'PLZ ' . $m[1]), $rg];
    }
    $w = anf_ort_woerter($ort);
    $kompakt = str_replace(' ', '', $w);
    foreach (ANF_BERLIN_TEILE as $teil) {
        if (str_contains($w, ' ' . $teil . ' ') || (strlen($teil) >= 10 && str_contains($kompakt, $teil))) return ['Berlin', 'Berlin'];
    }
    if (str_contains($w, ' nrw ') || str_contains($w, ' nordrhein westfalen ')) return ['NRW (ohne Ort)', 'NRW'];
    if (str_contains($w, ' brandenburg ')) return ['Brandenburg (ohne Ort)', 'Brandenburg'];
    return null;
}

/** Stadt-Anzeige für eine Region ohne genauen Ort. */
function anf_region_ohne_ort(string $region): string
{
    return ['Berlin' => 'Berlin', 'Hamburg' => 'Hamburg', 'NRW' => 'NRW (ohne Ort)', 'Brandenburg' => 'Brandenburg (ohne Ort)'][$region] ?? 'Ohne Ort';
}

/**
 * Vom Kunden ausdrücklich gewählte Regionen (Großprojekt: „Berlin, NRW, andere: Leipzig“ oder Liste) →
 * [['r' => Region, 's' => bekannte Stadt oder '', 'q' => 'kunde', 'text' => Freitext bei „andere“], …].
 * Unbekanntes wird „Sonstige“ (nie Berlin).
 */
function anf_regionen_auswahl($wahl): array
{
    $teile = is_array($wahl) ? $wahl : explode(',', (string) $wahl);
    $aus = [];
    foreach ($teile as $teil) {
        if (!is_string($teil)) continue;
        $t = trim($teil);
        if ($t === '') continue;
        $andere = (bool) preg_match('/^(andere|andere region|other)\s*(\(bitte angeben\))?\s*:?\s*/iu', $t, $m);
        if ($andere) $t = trim(mb_substr($t, mb_strlen($m[0])));
        $w = trim(anf_ort_woerter($t));
        $eintrag = null;
        if (!$andere && in_array($w, ['berlin', 'brandenburg', 'nrw', 'nordrhein westfalen', 'hamburg'], true)) {
            $r = ['berlin' => 'Berlin', 'brandenburg' => 'Brandenburg', 'nrw' => 'NRW', 'nordrhein westfalen' => 'NRW', 'hamburg' => 'Hamburg'][$w];
            $eintrag = ['r' => $r, 's' => in_array($r, ['Berlin', 'Hamburg'], true) ? $r : '', 'q' => 'kunde'];
        } elseif ($t !== '' && ($e = anf_ort_erkennen($t)) !== null) {
            $bekannt = isset(anf_bekannte_orte()[$e[0]]);
            $eintrag = ['r' => $e[1], 's' => $bekannt ? $e[0] : '', 'q' => 'kunde'];
        } else {
            $eintrag = ['r' => 'Sonstige', 's' => '', 'q' => 'kunde'];
        }
        if ($andere || $eintrag['r'] === 'Sonstige') $eintrag['text'] = mb_substr($t, 0, 60);
        $schon = false;
        foreach ($aus as $a) if ($a['r'] === $eintrag['r'] && $a['s'] === $eintrag['s'] && ($a['text'] ?? '') === ($eintrag['text'] ?? '')) $schon = true;
        if (!$schon) $aus[] = $eintrag;
        if (count($aus) >= 12) break;
    }
    return $aus;
}

/** Alle Orte/Regionen, die in einer Ortsangabe stehen (z. B. „Köln, Düsseldorf und 44137“), ohne Freitext. */
function anf_regionen_aus_ort(string $ort): array
{
    $aus = []; $gesehen = [];
    $namen = anf_ort_namen($ort);
    // „Hamburg-Altona“: der Stadtteil reicht, „Hamburg“ allein nicht zusätzlich
    $namen = array_values(array_filter($namen, static function ($n) use ($namen) {
        foreach ($namen as $o) if ($o[1] !== $n[1] && str_starts_with($o[1], $n[1] . '-')) return false;
        return true;
    }));
    foreach ($namen as [$p, $stadt, $region]) { $aus[] = ['r' => $region, 's' => $stadt, 'q' => 'ort']; $gesehen[$region] = true; }
    if (preg_match_all('/\b(\d{5})\b/', $ort, $m)) {
        foreach ($m[1] as $plz) {
            $rg = anf_plz_region((int) $plz);
            if ($rg !== '' && empty($gesehen[$rg])) { $aus[] = ['r' => $rg, 's' => $rg === 'Berlin' ? 'Berlin' : '', 'q' => 'ort']; $gesehen[$rg] = true; }
        }
    }
    if (!$aus && ($e = anf_ort_erkennen($ort)) !== null) $aus[] = ['r' => $e[1], 's' => isset(anf_bekannte_orte()[$e[0]]) ? $e[0] : '', 'q' => 'ort'];
    return array_slice($aus, 0, 12);
}

/** Regionen-Liste als JSON für die Spalte „regionen“ ('' = keine). */
function anf_regionen_json(array $liste): string
{
    return $liste ? (string) json_encode(array_values($liste), JSON_UNESCAPED_UNICODE) : '';
}

/** Regionen-Liste aus der Spalte „regionen“ (leer bei alten Anfragen). */
function anf_regionen_liste(array $r): array
{
    $j = json_decode((string) ($r['regionen'] ?? ''), true);
    if (!is_array($j)) return [];
    return array_values(array_filter($j, static fn($e) => is_array($e) && isset(ANF_REGIONEN[(string) ($e['r'] ?? '')])));
}

/** Alle Regionen einer Anfrage (je einmal): aus „regionen“, bei alten Anfragen die Spalte „region“. */
function anf_regionen_von(array $r): array
{
    $l = array_values(array_unique(array_map(static fn($e) => (string) $e['r'], anf_regionen_liste($r))));
    if (!$l) $l = [isset(ANF_REGIONEN[(string) ($r['region'] ?? '')]) ? (string) $r['region'] : 'Sonstige'];
    return $l;
}

/**
 * Ordnet eine Anfrage einer Stadt und Region zu. Rückgabe: [Stadt, Region].
 * Reihenfolge (Dezember 2026, Fehler F9: Großprojekte aus Hamburg/NRW landeten unter „Berlin“):
 *  1. Vom Kunden ausdrücklich gewählte Regionen ($regionen, z. B. Großprojekt) – gewinnen immer gegen die Herkunftsseite.
 *     Passt die Ortsangabe zu einer gewählten Region, zählt dieser Ort; sonst die zuerst gewählte Region.
 *  2. Ortsangabe des Kunden (Ortsname, Postleitzahl, Bundesland).
 *  3. Eine Ortsangabe, die wir nicht kennen → „Sonstige“ mit diesem Text (nie die Seite raten, nie stillschweigend Berlin).
 *  4. Ohne jede Ortsangabe: bei Großprojekten „Sonstige“; sonst wie bisher die Herkunftsseite (z. B. leuchtreklame-koeln.html),
 *     sonst „Sonstige“. Alle erkannten Regionen stehen zusätzlich in anf_zuordnung()['regionen'].
 */
function anf_stadt(string $ort, string $seite = '', $regionen = [], string $einstieg = ''): array
{
    $z = anf_zuordnung($ort, $seite, $regionen, $einstieg);
    return [$z['stadt'], $z['region']];
}

/** Wie anf_stadt(), zusätzlich 'regionen' (Liste für die Spalte „regionen“) und 'quelle' (kunde | ort | seite | keine). */
function anf_zuordnung(string $ort, string $seite = '', $regionen = [], string $einstieg = ''): array
{
    $ort = trim($ort);
    $wahl = anf_regionen_auswahl($regionen);
    $erkannt = anf_ort_erkennen($ort);
    $ausOrt = $ort !== '' ? anf_regionen_aus_ort($ort) : [];
    if ($wahl) {
        $gewaehlt = array_column($wahl, 'r');
        if ($erkannt && in_array($erkannt[1], $gewaehlt, true)) { [$stadt, $region] = $erkannt; }
        else {
            $region = $wahl[0]['r'];
            $stadt = $wahl[0]['s'] !== '' ? $wahl[0]['s'] : ($region === 'Sonstige' ? (($wahl[0]['text'] ?? '') !== '' ? $wahl[0]['text'] : 'Ohne Ort') : anf_region_ohne_ort($region));
        }
        // Liste: die gewählten Regionen; genauere Orte aus der Ortsangabe ergänzen, wenn sie in einer gewählten Region liegen
        $liste = $wahl;
        foreach ($ausOrt as $e) {
            if ($e['s'] === '' || !in_array($e['r'], $gewaehlt, true)) continue;
            $liste = array_values(array_filter($liste, static fn($w) => !($w['r'] === $e['r'] && $w['s'] === '')));
            $da = false; foreach ($liste as $w) if ($w['r'] === $e['r'] && $w['s'] === $e['s']) $da = true;
            if (!$da) $liste[] = ['r' => $e['r'], 's' => $e['s'], 'q' => 'kunde'];
        }
        return ['stadt' => mb_substr($stadt, 0, 60), 'region' => $region, 'regionen' => $liste, 'quelle' => 'kunde'];
    }
    if ($erkannt) return ['stadt' => mb_substr($erkannt[0], 0, 60), 'region' => $erkannt[1], 'regionen' => $ausOrt, 'quelle' => 'ort'];
    // „Mitte“ allein ist mehrdeutig (Berlin-Mitte, Hamburg-Mitte …): nur mit einer Berliner bzw. Hamburger Herkunftsseite zuordnen
    if ($ort !== '' && trim(anf_ort_woerter($ort)) === 'mitte') {
        $t = anf_ort_namen(basename((string) (parse_url($seite, PHP_URL_PATH) ?? '')));
        if ($t && in_array($t[0][2], ['Berlin', 'Hamburg'], true)) {
            $rg = $t[0][2];
            return ['stadt' => $rg, 'region' => $rg, 'regionen' => [['r' => $rg, 's' => $rg, 'q' => 'ort']], 'quelle' => 'ort'];
        }
    }
    if ($ort !== '') return ['stadt' => mb_substr($ort, 0, 60), 'region' => 'Sonstige', 'regionen' => [['r' => 'Sonstige', 's' => '', 'q' => 'ort']], 'quelle' => 'ort'];
    if ($einstieg !== 'grossprojekt') {
        $pfad = (string) (parse_url($seite, PHP_URL_PATH) ?? '');
        if ($pfad !== '') {
            $t = anf_ort_namen(basename($pfad));
            if ($t) return ['stadt' => $t[0][1], 'region' => $t[0][2], 'regionen' => [['r' => $t[0][2], 's' => $t[0][1], 'q' => 'seite']], 'quelle' => 'seite'];
            if (preg_match('/-nrw(\.html)?$/', $pfad)) return ['stadt' => 'NRW (ohne Ort)', 'region' => 'NRW', 'regionen' => [['r' => 'NRW', 's' => '', 'q' => 'seite']], 'quelle' => 'seite'];
        }
    }
    return ['stadt' => 'Ohne Ort', 'region' => 'Sonstige', 'regionen' => [], 'quelle' => 'keine'];
}

/** Bekannte Ortsnamen (dürfen in Telegram erscheinen): alle Städte aus ANF_ORTE + Regionen ohne Ort. */
function anf_bekannte_orte(): array
{
    static $b = null;
    if ($b === null) {
        $b = ['NRW (ohne Ort)' => true, 'Brandenburg (ohne Ort)' => true, 'Ohne Ort' => true];
        foreach (ANF_ORTE as [$name]) $b[$name] = true;
    }
    return $b;
}

/** Regionen/Orte für Telegram und Berichte: nur Regionen und bekannte Städte, nie Freitext („Hamburg · NRW: Köln, Essen“). */
function anf_regionen_oeffentlich(array $r): string
{
    $l = anf_regionen_liste($r);
    if (!$l) return '';
    $je = [];
    foreach ($l as $e) {
        $rg = (string) $e['r']; $s = (string) ($e['s'] ?? '');
        $je[$rg] = $je[$rg] ?? [];
        if ($s !== '' && $s !== $rg && isset(anf_bekannte_orte()[$s]) && !in_array($s, $je[$rg], true)) $je[$rg][] = $s;
    }
    $t = [];
    foreach ($je as $rg => $orte) $t[] = $rg . ($orte ? ': ' . implode(', ', array_slice($orte, 0, 4)) : '');
    return implode(' · ', $t);
}

function anf_kurz(string $s, int $n): string
{
    $s = trim(str_replace(["\r", "\0"], '', $s));
    return mb_substr($s, 0, $n);
}

/**
 * Ort für Telegram-Hinweise – nie Freitext (Straße, Namen): nur bekannte Städte aus ANF_ORTE,
 * sonst der PLZ-Bereich (z. B. „PLZ 157xx“) oder die Region, sonst „Ort siehe Übersicht“.
 * Die vollständige Angabe bleibt in der Datenbank (Übersicht /admin/anfragen.php).
 */
function anf_ort_oeffentlich(array $r, bool $mitRegion = true): string
{
    $bekannt = anf_bekannte_orte();
    $stadt = (string) ($r['stadt'] ?? '');
    $region = (string) ($r['region'] ?? '');
    if (!isset(ANF_REGIONEN[$region])) $region = 'Sonstige';
    if (isset($bekannt[$stadt])) {
        $ort = $stadt;
    } elseif (preg_match('/\b(\d{3})\d{2}\b/', $stadt . ' ' . (string) ($r['ort'] ?? ''), $m)) {
        $ort = 'PLZ ' . $m[1] . 'xx';
    } elseif ($region !== 'Sonstige') {
        return $region;
    } else {
        return 'Ort siehe Übersicht';
    }
    if ($mitRegion && $region !== 'Sonstige' && $region !== $ort) $ort .= ' (' . $region . ')';
    return $ort;
}

/** Leistung für Telegram-Hinweise: ohne E-Mail-Adressen, Internetadressen und Telefonnummern, kurz. */
function anf_leistung_oeffentlich(string $s, int $n = 80): string
{
    $s = preg_replace('/\s+/u', ' ', anf_kurz($s, 300)) ?? '';
    $s = preg_replace('~\S+@\S+|(?:https?://|www\.)\S+|\b[\w-]+\.(?:de|com|net|org|eu|info|io|biz)\b\S*~iu', '…', $s) ?? '';
    $s = preg_replace('~\+?\d[\d /().-]{4,}\d~', '…', $s) ?? '';
    return anf_kurz($s, $n);
}

/**
 * Name für die Anrede in E-Mails an nicht bestätigte Adressen (Terminbestätigung, Erinnerung):
 * nur kurz (bis 40 Zeichen, höchstens vier Wörter) und nur Buchstaben – sonst „Guten Tag,“ ohne Namen.
 * So lässt sich über das Namensfeld kein eigener Text (Links, Zahlungsaufforderungen) verschicken.
 */
function anf_anrede_name(string $name): string
{
    $n = trim(preg_replace('/\s+/u', ' ', $name) ?? '');
    if ($n === '' || mb_strlen($n) > 40 || substr_count($n, ' ') > 3) return '';
    if (!preg_match("/^\p{L}[\p{L}\p{M} .'’-]*$/u", $n) || preg_match('/\.\p{L}/u', $n)) return '';
    return $n;
}

/** Telefonnummer vergleichbar machen: nur Ziffern, 0049/+49/0 → 49 (deutsche Nummern), „+49 (0)176“ → 49176. */
function anf_tel_norm(string $tel): string
{
    $d = preg_replace('/\D+/', '', $tel) ?? '';
    if (str_starts_with($d, '00')) $d = substr($d, 2);
    elseif (str_starts_with($d, '0')) $d = '49' . substr($d, 1);
    if (str_starts_with($d, '490')) $d = '49' . substr($d, 3);
    return $d;
}

/** Neuer persönlicher Status-Schlüssel: 160 Bit Zufall (random_bytes), als 40 Hex-Zeichen. Gespeichert wird nur sha256. */
function anf_token_neu(): string
{
    return bin2hex(random_bytes(20));
}

function anf_token_hash(string $token): string
{
    return hash('sha256', 'masar-status|' . $token);
}

/**
 * Speichert eine Anfrage und gibt die Anfragenummer zurück (oder '' bei Fehler).
 * $f: name, firma, email, telefon, ort, leistung, zusammenfassung, daten (array), quelle, seite,
 *     einstieg (Schlüssel aus ANF_EINSTIEGE), kanal (ANF_KANAELE; sonst aus quelle), quelle_kunde (ANF_QUELLEN_KUNDE),
 *     regionen (vom Kunden gewählte Regionen, Text „Berlin, NRW, andere: …“ oder Liste), termin …
 * $token: bekommt den persönlichen Status-Schlüssel (nur für den Link an den Kunden – nie protokollieren, nie in Telegram).
 */
function anf_speichern(array $f, ?string &$token = null): string
{
    $token = '';
    $db = anf_db();
    if (!$db) return '';
    try {
        $jetzt = time();
        $einstieg = anf_einstieg_key((string) ($f['einstieg'] ?? ''));
        $z = anf_zuordnung((string) ($f['ort'] ?? ''), (string) ($f['seite'] ?? ''), $f['regionen'] ?? [], $einstieg);
        [$stadt, $region] = [$z['stadt'], $z['region']];
        $quelle = anf_kurz((string) ($f['quelle'] ?? 'Formular'), 30);
        $kanal = isset(ANF_KANAELE[(string) ($f['kanal'] ?? '')]) ? (string) $f['kanal'] : anf_kanal_aus_quelle($quelle);
        $quelleKunde = anf_quelle_kunde_key((string) ($f['quelle_kunde'] ?? ''));
        $neuToken = anf_token_neu();
        $termin = isset($f['termin']) ? (int) $f['termin'] : null;
        $st = $db->prepare('INSERT INTO anfragen (erstellt, geaendert, quelle, seite, name, firma, email, telefon, ort, leistung, zusammenfassung, daten, stadt, region, termin, termin_dauer, termin_art, sprache,
                                                  einstieg, kanal, quelle_kunde, regionen, status_token_hash, status_token_bis)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)');
        $st->execute([
            $jetzt, $jetzt,
            $quelle,
            anf_kurz((string) ($f['seite'] ?? ''), 200),
            anf_kurz((string) ($f['name'] ?? ''), 120),
            anf_kurz((string) ($f['firma'] ?? ''), 120),
            anf_kurz((string) ($f['email'] ?? ''), 160),
            anf_kurz((string) ($f['telefon'] ?? ''), 60),
            anf_kurz((string) ($f['ort'] ?? ''), 120),
            anf_kurz((string) ($f['leistung'] ?? ''), 200),
            anf_kurz((string) ($f['zusammenfassung'] ?? ''), 6000),
            json_encode($f['daten'] ?? [], JSON_UNESCAPED_UNICODE),
            $stadt, $region,
            $termin, $termin !== null ? (int) ($f['termin_dauer'] ?? 30) : null,
            anf_kurz((string) ($f['termin_art'] ?? ''), 40), anf_kurz((string) ($f['sprache'] ?? ''), 20),
            $einstieg, $kanal, $quelleKunde, anf_regionen_json($z['regionen']),
            anf_token_hash($neuToken), $jetzt + ANF_MONATE * 30 * 86400,   // gültig bis zur regulären Löschfrist
        ]);
        $id = (int) $db->lastInsertId();
        $nr = sprintf('ANF-%s-%04d', date('Y', $jetzt), $id);
        $db->prepare('UPDATE anfragen SET nr = ? WHERE id = ?')->execute([$nr, $id]);
        $token = $neuToken;
        // Benachrichtigung über den Telegram-Sekretär (Tasten, Arabisch, ohne Personendaten)
        try {
            require_once __DIR__ . '/sekretaer.php';
            sek_neue_anfrage($nr);
        } catch (Throwable $e) {
            error_log('Sekretär: ' . $e->getMessage());
        }
        return $nr;
    } catch (Throwable $e) {
        error_log('Anfrage speichern: ' . $e->getMessage());
        return '';
    }
}

/** Telegram-Text mit hinterlegtem Token/Chat senden (ohne personenbezogene Daten verwenden!). */
function anf_telegram_senden_k(string $text): bool
{
    $k = anf_konfig();
    $token = (string) ($k['telegram_token'] ?? ''); $chat = (string) ($k['telegram_chat'] ?? '');
    return $token !== '' && $chat !== '' && anf_telegram_senden($token, $chat, $text);
}

// ─── Beratungstermine ───────────────────────────────────────────────────
const ANF_TERMIN_ARTEN  = ['telefon' => 'Telefon', 'video' => 'WhatsApp-Video', 'vorort' => 'Vor Ort (Berlin)'];
const ANF_SPRACHEN      = ['de' => 'Deutsch', 'en' => 'Englisch', 'ar' => 'Arabisch', 'tr' => 'Türkisch'];
const ANF_TERMIN_TAGE   = 21;                 // so viele Tage im Voraus buchbar (ab morgen)
const ANF_TERMIN_RASTER = 30;                 // Minuten
// Wochentag (1 = Mo … 7 = So) => [Beginn, Ende] – letzter Termin beginnt 30 Min. vor Ende
const ANF_TERMIN_ZEITEN = [1 => ['09:00', '18:00'], 2 => ['09:00', '18:00'], 3 => ['09:00', '18:00'], 4 => ['09:00', '18:00'], 5 => ['09:00', '18:00'], 6 => ['10:00', '14:00']];
// Gesetzliche Feiertage Berlin
const ANF_FEIERTAGE = ['2026-01-01', '2026-03-08', '2026-04-03', '2026-04-06', '2026-05-01', '2026-05-14', '2026-05-25', '2026-10-03', '2026-12-25', '2026-12-26',
                       '2027-01-01', '2027-03-08', '2027-03-26', '2027-03-29', '2027-05-01', '2027-05-06', '2027-05-17', '2027-10-03', '2027-12-25', '2027-12-26'];

function anf_termin_dauer(string $art): int { return $art === 'vorort' ? 60 : 30; }   // vor Ort inkl. Anfahrt

function anf_termin_text(int $ts): string
{
    $tage = ['', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'];
    return $tage[(int) date('N', $ts)] . ' ' . date('d.m.Y', $ts) . ', ' . date('H:i', $ts) . ' Uhr';
}

/** Gesperrte Tage: Feiertage + optional 'termin_gesperrt' => ['2026-12-24', …] in kontakt-config.php */
function anf_tag_gesperrt(string $tag): bool
{
    $k = anf_konfig();
    return in_array($tag, ANF_FEIERTAGE, true) || in_array($tag, (array) ($k['termin_gesperrt'] ?? []), true);
}

/** Freie Startzeiten (Unix-Zeit) eines Tages für eine Terminart. */
function anf_termin_frei(string $tag, string $art): array
{
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $tag) || anf_tag_gesperrt($tag)) return [];
    $t0 = strtotime($tag . ' 00:00'); if ($t0 === false) return [];
    $morgen = strtotime('tomorrow'); $bis = $morgen + ANF_TERMIN_TAGE * 86400;
    if ($t0 < $morgen || $t0 >= $bis) return [];
    $wt = (int) date('N', $t0); if (!isset(ANF_TERMIN_ZEITEN[$wt])) return [];
    [$von, $ende] = ANF_TERMIN_ZEITEN[$wt];
    $a = strtotime($tag . ' ' . $von); $e = strtotime($tag . ' ' . $ende);
    $dauer = anf_termin_dauer($art) * 60;
    $belegt = [];
    if ($db = anf_db()) {
        $st = $db->prepare("SELECT termin, termin_dauer FROM anfragen WHERE termin >= ? AND termin < ? AND status <> 'verloren'");
        $st->execute([$t0 - 7200, $t0 + 86400]);
        foreach ($st->fetchAll() as $r) $belegt[] = [(int) $r['termin'], (int) $r['termin'] + 60 * (int) ($r['termin_dauer'] ?: 30)];
    }
    $frei = [];
    for ($t = $a; $t + $dauer <= $e; $t += ANF_TERMIN_RASTER * 60) {
        $ok = true;
        foreach ($belegt as [$b0, $b1]) if ($t < $b1 && $t + $dauer > $b0) { $ok = false; break; }
        if ($ok) $frei[] = $t;
    }
    return $frei;
}

// Schutz gegen das Vollbuchen des Kalenders mit wechselnden IP-Adressen (zusätzlich 5 Buchungen/Stunde je IP in termin.php)
const ANF_TERMIN_JE_KONTAKT = 2;    // offene, künftige Termine je Telefonnummer bzw. E-Mail-Adresse
const ANF_TERMIN_JE_TAG     = 12;   // neue Online-Buchungen in 24 Stunden insgesamt; darüber Hinweis „bitte anrufen“ + Warnung an uns

/** Offene, künftige Termine mit derselben Telefonnummer oder E-Mail-Adresse. */
function anf_termine_je_kontakt(string $tel, string $mail): int
{
    $db = anf_db(); if (!$db) return 0;
    $tel = anf_tel_norm($tel); $mail = strtolower(trim($mail));
    $st = $db->prepare("SELECT telefon, email FROM anfragen WHERE termin > ? AND status NOT IN ('verloren', 'erledigt')");
    $st->execute([time()]);
    $n = 0;
    foreach ($st->fetchAll() as $r) {
        if ((strlen($tel) >= 8 && anf_tel_norm((string) $r['telefon']) === $tel) || ($mail !== '' && strtolower(trim((string) $r['email'])) === $mail)) $n++;
    }
    return $n;
}

/** Online-Buchungen der letzten 24 Stunden (alle Besucher zusammen); „Kein Auftrag“ zählt nicht mit, so lässt sich die Sperre lösen. */
function anf_termine_24h(): int
{
    $db = anf_db(); if (!$db) return 0;
    $st = $db->prepare("SELECT COUNT(*) FROM anfragen WHERE quelle = 'Terminbuchung' AND erstellt > ? AND status <> 'verloren'");
    $st->execute([time() - 86400]);
    return (int) $st->fetchColumn();
}

/**
 * E-Mail über das Postfach aus kontakt-config.php (SMTP), sonst mail().
 * $signatur = true: an Kunden – mit Grußformel und der Masar-Signatur (signatur.php), als Text + HTML.
 */
function anf_mail(string $an, string $betreff, string $text, string $antwort_an = '', bool $signatur = false): bool
{
    $k = anf_konfig();
    // Vorschau/Staging ('vorschau' => true in kontakt-config.php): nichts nach außen senden – keine E-Mail, kein Telegram, kein IndexNow
    if (!empty($k['vorschau'])) { error_log('Vorschau: E-Mail nicht gesendet'); return true; }
    $von = (string) ($k['from'] ?? 'website@masar-werbeagentur.de');
    // Adressen kommen teils aus Kundeneingaben: nur gültige, einzeilige Adressen in die Kopfzeilen (Header-Injection)
    $an = trim($an);
    if (preg_match('/[\r\n]/', $an) || !filter_var($an, FILTER_VALIDATE_EMAIL)) return false;
    $antwort_an = trim($antwort_an);
    if ($antwort_an !== '' && (preg_match('/[\r\n]/', $antwort_an) || !filter_var($antwort_an, FILTER_VALIDATE_EMAIL))) $antwort_an = '';
    $kopf = [
        'From: =?UTF-8?B?' . base64_encode('Masar Werbeagentur') . '?= <' . $von . '>',
        'Reply-To: ' . ($antwort_an !== '' ? $antwort_an : 'info@masar-werbeagentur.de'),
        'Date: ' . date('r'),
        'Message-ID: <' . bin2hex(random_bytes(12)) . '@masar-werbeagentur.de>',
        'MIME-Version: 1.0',
    ];
    if ($signatur) {
        require_once dirname(__DIR__) . '/signatur.php';
        $grenze = 'masar_alt_' . bin2hex(random_bytes(12));
        $klar = rtrim($text) . "\n\nMit freundlichen Grüßen\n\n" . masar_signatur_text();
        $html = '<!DOCTYPE html><html lang="de"><head><meta charset="UTF-8"></head><body style="margin:0;padding:0;">'
              . '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;color:#132e50;max-width:600px;padding:16px;">'
              . implode('', array_map(static fn($absatz) => preg_match('/\p{Arabic}/u', $absatz)   // arabische Absätze von rechts nach links
                    ? '<p dir="rtl" lang="ar" style="margin:0 0 14px;text-align:right;">' . preg_replace('/(ANF-\d{4}-\d{4,7}|\p{L}{2} \d{2}\.\d{2}\.\d{4}, \d{2}:\d{2} Uhr)/u', '<bdi style="white-space:nowrap">$1</bdi>', nl2br(htmlspecialchars($absatz, ENT_QUOTES, 'UTF-8'), false)) . '</p>'
                    : '<p style="margin:0 0 14px;">' . nl2br(htmlspecialchars($absatz, ENT_QUOTES, 'UTF-8'), false) . '</p>', preg_split('/\n{2,}/', rtrim($text))))
              . '<p style="margin:18px 0;">Mit freundlichen Grüßen</p>' . masar_signatur_html() . '</div></body></html>';
        $kopf[] = 'Content-Type: multipart/alternative; boundary="' . $grenze . '"';
        $rumpf = "--{$grenze}\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($klar))
               . "\r\n--{$grenze}\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($html))
               . "\r\n--{$grenze}--\r\n";
    } else {
        $kopf[] = 'Content-Type: text/plain; charset=UTF-8';
        $kopf[] = 'Content-Transfer-Encoding: base64';
        $rumpf = chunk_split(base64_encode($text));
    }
    $b = '=?UTF-8?B?' . base64_encode($betreff) . '?=';
    if (!empty($k['user']) && !empty($k['pass'])) {
        require_once dirname(__DIR__) . '/mailer.php';
        if (masar_smtp_senden($k, $von, $an, implode("\r\n", array_merge(['To: ' . $an, 'Subject: ' . $b], $kopf)), $rumpf)) return true;
    }
    return @mail($an, $b, $rumpf, implode("\r\n", $kopf), '-f' . $von);
}

// ─── Status für Kunden (/status.html) ─────────────────────────────────
// Kundenfreundliche Bezeichnung, Erklärung und Schritt im Ablauf (1–5)
const ANF_STATUS_KUNDE = [
    'neu'      => ['Eingegangen', 'Ihre Anfrage ist bei uns angekommen. Wir melden uns innerhalb von 24 Stunden, an Werktagen meist schneller.', 1],
    'kontakt'  => ['In Bearbeitung', 'Wir sind mit Ihnen in Kontakt und klären die Details (Maße, Material, Gestaltung).', 2],
    'angebot'  => ['Angebot verschickt', 'Ihr Angebot ist unterwegs. Fragen dazu? Antworten Sie einfach auf unsere E-Mail oder schreiben Sie per WhatsApp.', 3],
    'auftrag'  => ['Auftrag bestätigt – in Arbeit', 'Danke für Ihren Auftrag – wir freuen uns sehr! Wir gestalten, planen und koordinieren Ihr Projekt. Wenn Fertigung oder Montage dazugehören, übernehmen das qualifizierte Partnerbetriebe. Termine stimmen wir mit Ihnen ab.', 4],
    'erledigt' => ['Fertig', 'Ihr Auftrag ist abgeschlossen. Wir freuen uns, wenn Sie wieder bei uns bestellen.', 5],
    'verloren' => ['Abgeschlossen', 'Diese Anfrage ist abgeschlossen. Für ein neues Vorhaben stellen Sie einfach eine neue Anfrage.', 0],
];

/** Format der Anfragenummer: ANF-JJJJ-NNNN, ab der 10.000. Anfrage mit mehr Ziffern (ANF-2027-10000). */
const ANF_NR_MUSTER = '/^ANF-\d{4}-\d{4,7}$/';

/**
 * Öffentlicher Status einer Anfrage – nur wenn die vollständige Telefonnummer oder die vollständige
 * E-Mail-Adresse der Anfrage passt (Telefon: Schreibweise egal, +49/0049/0 gleichwertig).
 * Gibt KEINE Kontaktdaten zurück, nur Status, Leistung, Stadt, Datum und ggf. Termin. null = nicht gefunden.
 * Fehlversuche je Anfragenummer begrenzt status.php.
 */
function anf_kunde_pruefen(string $nr, string $kontakt): ?array
{
    $db = anf_db(); if (!$db) return null;
    $nr = strtoupper(trim($nr)); $kontakt = trim($kontakt);
    if (!preg_match(ANF_NR_MUSTER, $nr) || $kontakt === '') return null;
    $st = $db->prepare('SELECT * FROM anfragen WHERE nr = ?'); $st->execute([$nr]); $r = $st->fetch();
    if (!$r) return null;
    $ok = false;
    if (strpos($kontakt, '@') !== false) {
        $ok = (string) $r['email'] !== '' && strcasecmp(trim((string) $r['email']), $kontakt) === 0;
    } else {
        $ein = preg_replace('/\D/', '', $kontakt) ?? ''; $gesp = preg_replace('/\D/', '', (string) $r['telefon']) ?? '';
        // Mindestens 6 Ziffern wie in den Formularen (kontakt.php, anfrage-log.php, termin.php, assistent.js), aber immer die
        // vollständige Nummer: genau gleich oder nach Normalisierung (+49 / 0049 / 0) gleich. Fehlversuche bleiben begrenzt (status.php).
        $ok = strlen($ein) >= 6 && strlen($gesp) >= 6
            && ($ein === $gesp || hash_equals(anf_tel_norm((string) $r['telefon']), anf_tel_norm($kontakt)));   // +49 176… = 0176…
    }
    return $ok ? $r : null;
}

/** Termin kann vom Kunden geändert/abgesagt werden: liegt mehr als 2 h in der Zukunft, Anfrage nicht abgeschlossen. */
function anf_termin_aenderbar(array $r): bool
{
    return !empty($r['termin']) && (int) $r['termin'] > time() + 2 * 3600 && !in_array($r['status'], ['verloren', 'erledigt'], true);
}

/** Format des persönlichen Status-Schlüssels (anf_token_neu). */
const ANF_TOKEN_MUSTER = '/^[a-f0-9]{40}$/';

/**
 * Anfrage zum persönlichen Status-Link (status.html#t=…). Gespeichert ist nur der sha256-Hashwert; der Vergleich
 * läuft zusätzlich zeitkonstant (hash_equals). Abgelaufene Schlüssel (status_token_bis) gelten nicht. null = nicht gefunden.
 * Versuche begrenzt status.php (je IP).
 */
function anf_kunde_per_token(string $token): ?array
{
    $token = strtolower(trim($token));
    if (!preg_match(ANF_TOKEN_MUSTER, $token)) return null;
    $db = anf_db(); if (!$db) return null;
    $h = anf_token_hash($token);
    $st = $db->prepare('SELECT * FROM anfragen WHERE status_token_hash = ? LIMIT 1'); $st->execute([$h]); $r = $st->fetch();
    if (!$r || !hash_equals((string) $r['status_token_hash'], $h)) return null;
    if ((int) ($r['status_token_bis'] ?? 0) < time()) return null;
    return $r;
}

function anf_status_kunde(string $nr, string $kontakt): ?array
{
    $r = anf_kunde_pruefen($nr, $kontakt);
    return $r ? anf_status_daten($r) : null;
}

/** Die für Kunden sichtbaren Angaben einer Anfrage – keine Kontaktdaten, kein Schlüssel. */
function anf_status_daten(array $r): array
{
    $k = ANF_STATUS_KUNDE[$r['status']] ?? ANF_STATUS_KUNDE['neu'];
    $wunsch = (string) ($r['termin_wunsch'] ?? '');
    return [
        'nr' => $r['nr'], 'status' => $r['status'], 'titel' => $k[0], 'text' => $k[1], 'schritt' => $k[2],
        'leistung' => (string) $r['leistung'], 'stadt' => (string) ($r['stadt'] ?? ''),
        'datum' => date('d.m.Y', (int) $r['erstellt']), 'aktualisiert' => date('d.m.Y, H:i', (int) $r['geaendert']) . ' Uhr',
        'termin' => !empty($r['termin']) ? anf_termin_text((int) $r['termin']) . ' · ' . $r['termin_art'] : '',
        'hinweis' => (string) ($r['hinweis'] ?? ''),
        'termin_aenderbar' => $wunsch === '' && anf_termin_aenderbar($r),
        'termin_wunsch' => $wunsch !== '' ? ($wunsch === 'absagen' ? 'Absage' : 'Verschiebung') : '',
    ];
}

/**
 * Link zur Status-Seite. Mit $token der persönliche Link: Der Schlüssel steht nach „#“ – dieser Teil wird vom Browser
 * nie an den Server geschickt (kein Server-Protokoll, kein Referer). Ohne $token wie bisher (Nummer + Telefon/E-Mail).
 */
function anf_status_link(string $nr, string $token = ''): string
{
    return 'https://masar-werbeagentur.de/status.html?nr=' . rawurlencode($nr) . ($token !== '' && preg_match(ANF_TOKEN_MUSTER, $token) ? '#t=' . $token : '');
}

/**
 * Kunde möchte den Termin verschieben oder absagen (von /status.html). Der Termin bleibt bestehen, bis wir ihn
 * bearbeiten – wir bekommen eine E-Mail und einen Telegram-Hinweis ohne Personendaten.
 */
function anf_termin_wunsch(string $nr, string $kontakt, string $art, string $text): string
{
    $r = anf_kunde_pruefen($nr, $kontakt);
    if (!$r) return 'nicht_gefunden';
    return anf_termin_wunsch_r($r, $art, $text);
}

/** Wie anf_termin_wunsch(), für eine schon geprüfte Anfrage (z. B. über den persönlichen Status-Link). */
function anf_termin_wunsch_r(array $r, string $art, string $text): string
{
    if (!in_array($art, ['absagen', 'verschieben'], true)) return 'fehler';
    if ((string) ($r['termin_wunsch'] ?? '') !== '' || !anf_termin_aenderbar($r)) return 'nicht_moeglich';
    $text = anf_kurz(trim($text), 500);
    $wann = anf_termin_text((int) $r['termin']);
    $zeile = date('d.m.Y H:i') . ' – Kunde möchte den Termin ' . ($art === 'absagen' ? 'ABSAGEN' : 'VERSCHIEBEN') . ($text !== '' ? ': ' . $text : '');
    $db = anf_db();
    $db->prepare('UPDATE anfragen SET termin_wunsch = ?, termin_wunsch_zeit = ?, notiz = CASE WHEN COALESCE(notiz, \'\') = \'\' THEN ? ELSE notiz || char(10) || ? END WHERE nr = ?')
       ->execute([$art, time(), $zeile, $zeile, $r['nr']]);
    anf_mail('info@masar-werbeagentur.de', "[{$r['nr']}] Termin {$wann}: Kunde möchte " . ($art === 'absagen' ? 'absagen' : 'verschieben'),
        $zeile . "\n\nTermin: {$wann}\nName: {$r['name']}\nTelefon: {$r['telefon']}\nE-Mail: {$r['email']}\n\n"
        . 'Übersicht: https://masar-werbeagentur.de/admin/anfragen.php?nr=' . rawurlencode((string) $r['nr']) . "\n", (string) $r['email']);
    $k = anf_konfig();
    $token = (string) ($k['telegram_token'] ?? ''); $chat = (string) ($k['telegram_chat'] ?? '');
    if ($token !== '' && $chat !== '') {   // ohne Personendaten
        anf_telegram_senden($token, $chat, ($art === 'absagen' ? '❌ الزبون بدو يلغي الموعد ' : '🔁 الزبون بدو يأجّل الموعد ') . $r['nr'] . "\n🗓 " . $wann
            . "\nالتفاصيل بصفحة الطلب: https://masar-werbeagentur.de/admin/anfragen.php?nr=" . rawurlencode((string) $r['nr']));
    }
    return 'ok';
}

/** Telegram-Hinweis ohne personenbezogene Daten. */
function anf_telegram(string $nr, string $leistung, string $ort, string $quelle): bool
{
    $k = anf_konfig();
    $token = (string) ($k['telegram_token'] ?? '');
    $chat  = (string) ($k['telegram_chat'] ?? '');
    if ($token === '' || $chat === '') return false;
    // nur bekannte Orte bzw. Region, nie Freitext (Datenschutz)
    [$stadt, $region] = anf_stadt($ort);
    $ort = $ort !== '' ? anf_ort_oeffentlich(['stadt' => $stadt, 'region' => $region, 'ort' => $ort]) : '';
    $text = "🔔 Neue Anfrage {$nr}" . ($ort !== '' ? ' · 📍 ' . $ort : '') . "\n"
          . ($leistung !== '' ? "Leistung: " . anf_leistung_oeffentlich($leistung) . "\n" : '')
          . "Über: {$quelle}\n"
          . "https://masar-werbeagentur.de/admin/anfragen.php?nr=" . rawurlencode($nr);
    return anf_telegram_senden($token, $chat, $text);
}

/** GET-Abruf der Bot-API (gibt die Antwort auch bei HTTP-Fehlern zurück, '' wenn keine Verbindung). */
function anf_telegram_abruf(string $token, string $methode): string
{
    $url = 'https://api.telegram.org/bot' . $token . '/' . $methode;
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 8]);
        $r = curl_exec($ch); curl_close($ch);
        return is_string($r) ? $r : '';
    }
    $r = @file_get_contents($url, false, stream_context_create(['http' => ['timeout' => 8, 'ignore_errors' => true]]));
    return is_string($r) ? $r : '';
}

function anf_telegram_senden(string $token, string $chat, string $text): bool
{
    if (!empty(anf_konfig()['vorschau'])) return false;   // Vorschau/Staging: kein Telegram
    $url = 'https://api.telegram.org/bot' . $token . '/sendMessage';
    $body = http_build_query(['chat_id' => $chat, 'text' => $text, 'disable_web_page_preview' => 'true']);
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $body, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 6]);
        $r = curl_exec($ch); $code = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
        return $r !== false && $code === 200;
    }
    $ctx = stream_context_create(['http' => ['method' => 'POST', 'header' => "Content-Type: application/x-www-form-urlencoded\r\n", 'content' => $body, 'timeout' => 6, 'ignore_errors' => true]]);
    return @file_get_contents($url, false, $ctx) !== false;
}
