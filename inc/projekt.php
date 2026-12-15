<?php
/**
 * Projektverwaltung zu Anfragen – Masar Werbeagentur
 * Oberfläche: /admin/projekte.php · Tabelle „projekt“ in data/anfragen.sqlite (nur ergänzend angelegt)
 *
 * Kein zweites Auftragssystem: Jede Zeile gehört zu genau einer Anfrage (anfrage_id = anfragen.id, eindeutig) und
 * ergänzt sie um Angebots-/Rechnungsnummer, Zahlungsstatus, Betrag, Frist, „wartet auf Kunde“, interne Notiz und
 * die Verknüpfung zu einer privaten Kalkulation (data/kalkulation.sqlite).
 * Der Kunden-Status der Anfrage (anfragen.status, sichtbar auf status.html) wird hier NICHT automatisch geändert.
 *
 * Migration: nur CREATE TABLE IF NOT EXISTS / ALTER TABLE ADD COLUMN / CREATE INDEX IF NOT EXISTS – nichts wird gelöscht.
 * Aufbewahrung: Die automatische Löschung nach 6 Monaten (inc/anfragen.php) betrifft die Tabelle anfragen. Projektzeilen
 * bleiben bestehen (Angebots-/Rechnungsnummern sind Buchhaltungsbezüge) und behalten die Anfragenummer (anfrage_nr).
 * Die Löschregel in inc/anfragen.php (anf_schutz_sql()) liest dafür angebot_nr, rechnung_nr, zahlungsstatus und status_projekt
 * dieser Tabelle (Kriterien wie PRJ_AUFBEWAHREN_SQL unten); die Fristen selbst sind rechtlich zu prüfen (Inhaber/Steuerberatung).
 * Alle Namen beginnen mit prj_ bzw. PRJ_.
 */

declare(strict_types=1);

require_once __DIR__ . '/verwaltung.php';

const PRJ_ZAHLUNG = ['offen' => 'offen', 'anzahlung' => 'Anzahlung 60 % erhalten', 'bezahlt' => 'bezahlt', 'ueberfaellig' => 'überfällig'];
const PRJ_STATUS  = ['vorbereitung' => 'Angebot in Vorbereitung', 'angebot' => 'Angebot gesendet', 'auftrag' => 'Auftrag erteilt',
                     'umsetzung' => 'Produktion / Montage läuft', 'abgeschlossen' => 'Abgeschlossen', 'storniert' => 'Storniert / kein Auftrag'];
const PRJ_ENDE    = ['abgeschlossen', 'storniert'];
/** Angebotsnummern wie in tools/angebot/beispiel.json: AN-JJJJ-NNNN (optional mit Zusatz für korrigierte Fassungen, z. B. -2). */
const PRJ_AN_MUSTER   = '/^AN-\d{4}-\d{4}(-[A-Za-z0-9]{1,6})?$/';
/** Erlaubte Zeichen für Belegnummern (Angebot/Rechnung), damit nichts Fremdes in Exporte gelangt. */
const PRJ_NR_ZEICHEN  = '/^[A-Za-z0-9][A-Za-z0-9\/._-]{0,39}$/';
/**
 * Kriterien, nach denen Anfragen bei der 6-Monats-Löschung erhalten bleiben (Angebot, Rechnung, Zahlung, Auftrag).
 * AKTIV seit Dezember 2026: inc/anfragen.php anf_schutz_sql() wendet dieselben Kriterien an (diese Konstante ist nur die
 * Lesefassung). Die Frist der späteren Löschung (aufbewahrung_auftrag_jahre) und der zugehörige Datenschutztext (D-7)
 * stehen noch zur Freigabe beim Inhaber bzw. zur Prüfung durch die Steuerberatung – Code und Text nur gemeinsam ausliefern.
 */
const PRJ_AUFBEWAHREN_SQL = "SELECT anfrage_id FROM projekt WHERE rechnung_nr <> '' OR angebot_nr <> '' OR zahlungsstatus IN ('anzahlung','bezahlt','ueberfaellig') OR status_projekt IN ('auftrag','umsetzung','abgeschlossen')";

/** Tabelle projekt anlegen bzw. fehlende Spalten ergänzen (nur ergänzend, idempotent). */
function prj_migrieren(PDO $db): void
{
    $db->exec('CREATE TABLE IF NOT EXISTS projekt (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        anfrage_id INTEGER NOT NULL UNIQUE,
        angebot_nr TEXT NOT NULL DEFAULT "",
        rechnung_nr TEXT NOT NULL DEFAULT "",
        zahlungsstatus TEXT NOT NULL DEFAULT "offen",
        betrag_netto INTEGER,
        frist INTEGER,
        status_projekt TEXT NOT NULL DEFAULT "vorbereitung",
        warte_auf_kunde INTEGER NOT NULL DEFAULT 0,
        notiz TEXT NOT NULL DEFAULT "",
        erstellt INTEGER NOT NULL,
        geaendert INTEGER NOT NULL,
        kalkulation_id INTEGER
    )');
    $spalten = vw_spalten($db, 'projekt');
    // spätere Ergänzungen – nur ADD COLUMN
    foreach (['anfrage_nr' => 'TEXT NOT NULL DEFAULT ""', 'warte_seit' => 'INTEGER'] as $sp => $typ) {
        if (!in_array($sp, $spalten, true)) $db->exec("ALTER TABLE projekt ADD COLUMN $sp $typ");
    }
    $db->exec('CREATE INDEX IF NOT EXISTS i_projekt_frist ON projekt(frist)');
    $db->exec('CREATE INDEX IF NOT EXISTS i_projekt_zahlung ON projekt(zahlungsstatus)');
}

/** Datenbank mit Projekttabelle (null, wenn SQLite nicht verfügbar). */
function prj_db(): ?PDO
{
    static $ok = null;
    $db = anf_db();
    if (!$db) return null;
    if ($ok === null) {
        try { prj_migrieren($db); $ok = true; }
        catch (Throwable $e) { error_log('Projekt-Migration: ' . $e->getMessage()); $ok = false; }
    }
    return $ok ? $db : null;
}

/** Anfrage per Nummer (ANF-…) oder id. */
function prj_anfrage(PDO $db, string $nr_oder_id): ?array
{
    if (preg_match(ANF_NR_MUSTER, $nr_oder_id)) { $st = $db->prepare('SELECT * FROM anfragen WHERE nr = ?'); $st->execute([$nr_oder_id]); }
    elseif (ctype_digit($nr_oder_id)) { $st = $db->prepare('SELECT * FROM anfragen WHERE id = ?'); $st->execute([(int) $nr_oder_id]); }
    else return null;
    $r = $st->fetch();
    return $r ?: null;
}

function prj_holen(PDO $db, int $anfrage_id): ?array
{
    $st = $db->prepare('SELECT * FROM projekt WHERE anfrage_id = ?');
    $st->execute([$anfrage_id]);
    $r = $st->fetch();
    return $r ?: null;
}

/**
 * Eingaben prüfen. $roh: angebot_nr, rechnung_nr, zahlungsstatus, betrag_netto (Text, Dezimalkomma), frist (JJJJ-MM-TT),
 * status_projekt, warte_auf_kunde (bool), notiz, kalkulation_id. Rückgabe [Werte, Fehler, Hinweise].
 */
function prj_pruefen(array $roh): array
{
    $f = []; $h = [];
    $w = [];
    foreach (['angebot_nr' => 'Angebotsnummer', 'rechnung_nr' => 'Rechnungsnummer'] as $k => $titel) {
        $v = strtoupper(trim((string) ($roh[$k] ?? '')));
        if ($v !== '' && !preg_match(PRJ_NR_ZEICHEN, $v)) { $f[] = $titel . ': nur Buchstaben, Ziffern und - / . _ (max. 40 Zeichen).'; $v = ''; }
        $w[$k] = $v;
    }
    if ($w['angebot_nr'] !== '' && !preg_match(PRJ_AN_MUSTER, $w['angebot_nr'])) $h[] = 'Die Angebotsnummer folgt nicht dem Muster AN-JJJJ-NNNN (wie tools/angebot/beispiel.json).';
    $z = (string) ($roh['zahlungsstatus'] ?? 'offen');
    $w['zahlungsstatus'] = isset(PRJ_ZAHLUNG[$z]) ? $z : 'offen';
    if (!isset(PRJ_ZAHLUNG[$z])) $f[] = 'Zahlungsstatus unbekannt.';
    $s = (string) ($roh['status_projekt'] ?? 'vorbereitung');
    $w['status_projekt'] = isset(PRJ_STATUS[$s]) ? $s : 'vorbereitung';
    if (!isset(PRJ_STATUS[$s])) $f[] = 'Projektstatus unbekannt.';
    [$b, $e] = kalk_betrag((string) ($roh['betrag_netto'] ?? ''));
    if ($e !== null) $f[] = 'Betrag netto: ' . $e;
    $w['betrag_netto'] = $b;
    $fr = vw_datum((string) ($roh['frist'] ?? ''));
    if ($fr === false) { $f[] = 'Frist: Datum ungültig.'; $fr = null; }
    $w['frist'] = $fr;
    $w['warte_auf_kunde'] = !empty($roh['warte_auf_kunde']) ? 1 : 0;
    $w['notiz'] = mb_substr(trim((string) ($roh['notiz'] ?? '')), 0, 5000);
    $k = trim((string) ($roh['kalkulation_id'] ?? ''));
    $w['kalkulation_id'] = $k === '' ? null : (ctype_digit($k) ? (int) $k : null);
    if ($k !== '' && !ctype_digit($k)) $f[] = 'Kalkulation: bitte die Nummer (#) der Kalkulation.';
    if ($w['zahlungsstatus'] !== 'offen' && $w['rechnung_nr'] === '') $h[] = 'Zahlungsstatus gesetzt, aber noch keine Rechnungsnummer eingetragen.';
    return [$w, $f, $h];
}

/** Projekt speichern (anlegen oder aktualisieren). */
function prj_speichern(PDO $db, array $anfrage, array $w): void
{
    $jetzt = time();
    $alt = prj_holen($db, (int) $anfrage['id']);
    $warte_seit = $w['warte_auf_kunde'] ? (($alt && (int) $alt['warte_auf_kunde'] === 1 && $alt['warte_seit']) ? (int) $alt['warte_seit'] : $jetzt) : null;
    if ($alt) {
        $db->prepare('UPDATE projekt SET angebot_nr = ?, rechnung_nr = ?, zahlungsstatus = ?, betrag_netto = ?, frist = ?, status_projekt = ?, warte_auf_kunde = ?, warte_seit = ?, notiz = ?, kalkulation_id = ?, anfrage_nr = ?, geaendert = ? WHERE anfrage_id = ?')
           ->execute([$w['angebot_nr'], $w['rechnung_nr'], $w['zahlungsstatus'], $w['betrag_netto'], $w['frist'], $w['status_projekt'], $w['warte_auf_kunde'], $warte_seit, $w['notiz'], $w['kalkulation_id'], (string) $anfrage['nr'], $jetzt, (int) $anfrage['id']]);
    } else {
        $db->prepare('INSERT INTO projekt (anfrage_id, anfrage_nr, angebot_nr, rechnung_nr, zahlungsstatus, betrag_netto, frist, status_projekt, warte_auf_kunde, warte_seit, notiz, kalkulation_id, erstellt, geaendert) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)')
           ->execute([(int) $anfrage['id'], (string) $anfrage['nr'], $w['angebot_nr'], $w['rechnung_nr'], $w['zahlungsstatus'], $w['betrag_netto'], $w['frist'], $w['status_projekt'], $w['warte_auf_kunde'], $warte_seit, $w['notiz'], $w['kalkulation_id'], $jetzt, $jetzt]);
    }
}

/** Andere Projekte mit derselben Angebots- oder Rechnungsnummer (Hinweis auf Tippfehler). */
function prj_doppelt(PDO $db, int $anfrage_id, string $feld, string $wert): array
{
    if ($wert === '' || !in_array($feld, ['angebot_nr', 'rechnung_nr'], true)) return [];
    $st = $db->prepare("SELECT anfrage_nr FROM projekt WHERE $feld = ? AND anfrage_id <> ?");
    $st->execute([$wert, $anfrage_id]);
    return $st->fetchAll(PDO::FETCH_COLUMN);
}

/** Vorschlag für die nächste Angebotsnummer – NUR aus den hier erfassten Nummern (mit dem Belegregister abgleichen). */
function prj_naechste_angebot_nr(PDO $db): string
{
    $jahr = date('Y');
    $max = 0;
    $st = $db->prepare('SELECT angebot_nr FROM projekt WHERE angebot_nr LIKE ?');
    $st->execute(['AN-' . $jahr . '-%']);
    foreach ($st->fetchAll(PDO::FETCH_COLUMN) as $nr) if (preg_match('/^AN-\d{4}-(\d{4})/', (string) $nr, $m)) $max = max($max, (int) $m[1]);
    return $max > 0 ? sprintf('AN-%s-%04d', $jahr, $max + 1) : '';
}

/**
 * Kontaktdaten aus dem Freitext der Anfrage entfernen (für den Export): Zeilen „Telefon:/E-Mail:/WhatsApp:/Adresse:“,
 * die Kontaktwerte der Anfrage selbst, E-Mail-Adressen und Telefonnummern (ab 8 Ziffern, beginnend mit 0 oder +),
 * dazu der technische Block nach „---“ (Herkunft, Zeitpunkt, Datenschutzvermerk).
 */
function prj_ohne_kontakt(string $text, array $a): string
{
    $text = str_replace("\r\n", "\n", $text);
    $teile = preg_split('/^---\s*$/m', $text);
    $text = (string) ($teile[0] ?? '');
    $zeilen = [];
    foreach (explode("\n", $text) as $z) {
        if (preg_match('/^\s*(Telefon|Tel\.?|Mobil|Handy|Rückruf(nummer)?|E-?Mail|Mail|WhatsApp|Adresse|Straße)\s*[:=]/iu', $z)) continue;
        $zeilen[] = $z;
    }
    $text = implode("\n", $zeilen);
    foreach (['telefon', 'email'] as $k) {
        $v = trim((string) ($a[$k] ?? ''));
        if (mb_strlen($v) >= 5) $text = str_ireplace($v, '[entfernt]', $text);
    }
    $text = (string) preg_replace('/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/iu', '[E-Mail entfernt]', $text);
    $text = (string) preg_replace_callback('/(?<![\w.\-\/])(?:\+|0)[\d][\d \/()\-]{5,}\d(?![\w.])/u',
        static fn($m) => preg_match_all('/\d/', $m[0]) >= 8 ? '[Telefon entfernt]' : $m[0], $text);
    return trim($text);
}

/**
 * Export einer Anfrage für den Angebotsgenerator (Schema masar-anfrage-export/1; Umwandlung mit tools/angebot/aus_anfrage.py).
 * Datensparsam: keine E-Mail, keine Telefonnummer (auch nicht im Freitext, prj_ohne_kontakt), keine Kosten/Margen, keine internen Notizen.
 */
function prj_export(array $a, ?array $p): array
{
    return [
        'schema' => 'masar-anfrage-export/1',
        'hinweis' => 'Enthält personenbezogene Daten. Nur in tools/angebot/privat/ (nicht im Git) oder außerhalb des Repositorys speichern, nie committen. Umwandlung: python3 tools/angebot/aus_anfrage.py <diese Datei> <ausgabe.json>',
        'exportiert_am' => date('c'),
        'anfrage' => [
            'nr' => (string) $a['nr'],
            'datum' => date('d.m.Y', (int) $a['erstellt']),
            'leistung' => (string) $a['leistung'],
            'zusammenfassung' => prj_ohne_kontakt((string) $a['zusammenfassung'], $a),
            'name' => (string) $a['name'],
            'firma' => (string) $a['firma'],
            'ort' => (string) $a['ort'],
            'stadt' => (string) ($a['stadt'] ?? ''),
            'region' => (string) ($a['region'] ?? ''),
        ],
        'projekt' => [
            'angebot_nr' => (string) ($p['angebot_nr'] ?? ''),
            'betrag_netto_cent' => isset($p['betrag_netto']) && $p['betrag_netto'] !== null ? (int) $p['betrag_netto'] : null,
            'frist' => !empty($p['frist']) ? date('Y-m-d', (int) $p['frist']) : null,
        ],
    ];
}

/** Übersichtslisten (nur aus vorhandenen Daten, nichts geschätzt). */
function prj_listen(PDO $db): array
{
    $jetzt = time(); $heute = strtotime('today'); $in14 = $heute + 15 * 86400;
    $q = static function (string $sql, array $par = []) use ($db): array { $st = $db->prepare($sql); $st->execute($par); return $st->fetchAll(); };
    $sel = 'SELECT a.id, a.nr, a.erstellt, a.geaendert, a.status, a.leistung, a.stadt, a.region, a.termin, p.angebot_nr, p.rechnung_nr, p.zahlungsstatus, p.frist, p.status_projekt, p.warte_auf_kunde, p.warte_seit, p.betrag_netto FROM anfragen a LEFT JOIN projekt p ON p.anfrage_id = a.id';
    $ende = "('" . implode("','", PRJ_ENDE) . "')";
    return [
        'unbeantwortet' => $q($sel . " WHERE a.status = 'neu' AND (a.termin IS NULL OR a.termin = 0) AND a.erstellt < ? ORDER BY a.erstellt ASC LIMIT 100", [$jetzt - 86400]),
        'frist_ueber'   => $q($sel . " WHERE p.frist IS NOT NULL AND p.frist < ? AND p.status_projekt NOT IN $ende ORDER BY p.frist ASC LIMIT 100", [$heute]),
        'zahlung_ueber' => $q($sel . " WHERE p.zahlungsstatus = 'ueberfaellig' ORDER BY p.geaendert ASC LIMIT 100"),
        'warten'        => $q($sel . " WHERE p.warte_auf_kunde = 1 AND (p.status_projekt NOT IN $ende) ORDER BY p.warte_seit ASC LIMIT 100"),
        'nachfassen'    => $q($sel . " WHERE a.status = 'angebot' AND a.geaendert < ? AND (p.id IS NULL OR p.warte_auf_kunde = 0) ORDER BY a.geaendert ASC LIMIT 100", [$jetzt - 7 * 86400]),
        'fristen'       => $q($sel . " WHERE p.frist IS NOT NULL AND p.frist >= ? AND p.frist < ? AND p.status_projekt NOT IN $ende ORDER BY p.frist ASC LIMIT 100", [$heute, $in14]),
        'termine'       => $q($sel . " WHERE a.termin IS NOT NULL AND a.termin >= ? AND a.termin < ? AND a.status <> 'verloren' ORDER BY a.termin ASC LIMIT 100", [$jetzt, $in14]),
        'ohne_anfrage'  => $q("SELECT p.* FROM projekt p LEFT JOIN anfragen a ON a.id = p.anfrage_id WHERE a.id IS NULL ORDER BY p.geaendert DESC LIMIT 100"),
    ];
}

/**
 * Umwandlung Anfrage → Angebot → Auftrag, gruppiert nach einer Spalte (nur Spalten, die es gibt).
 * Angebot = Projekt mit Angebotsnummer ODER Anfrage-Status angebot/auftrag/erledigt ODER Projektstatus ab „Angebot gesendet“.
 * Auftrag = Anfrage-Status auftrag/erledigt ODER Projektstatus auftrag/umsetzung/abgeschlossen.
 * Umsatz = Summe der eingetragenen Projektbeträge (netto) der Aufträge – nur, wo ein Betrag erfasst ist.
 */
function prj_umwandlung(PDO $db, string $spalte): array
{
    $erlaubt = array_intersect(['region', 'quelle', 'quelle_kunde', 'einstieg'], vw_spalten($db, 'anfragen'));
    if (!in_array($spalte, $erlaubt, true)) return [];
    $rows = $db->query("SELECT a.$spalte AS g, a.status, p.angebot_nr, p.status_projekt, p.betrag_netto FROM anfragen a LEFT JOIN projekt p ON p.anfrage_id = a.id")->fetchAll();
    $out = [];
    foreach ($rows as $r) {
        $g = trim((string) ($r['g'] ?? ''));
        if ($g === '') $g = '(keine Angabe)';
        $o = &$out[$g];
        $o ??= ['anfragen' => 0, 'angebote' => 0, 'auftraege' => 0, 'umsatz_cent' => 0, 'mit_betrag' => 0];
        $o['anfragen']++;
        $ps = (string) ($r['status_projekt'] ?? '');
        $angebot = (string) ($r['angebot_nr'] ?? '') !== '' || in_array($r['status'], ['angebot', 'auftrag', 'erledigt'], true) || in_array($ps, ['angebot', 'auftrag', 'umsetzung', 'abgeschlossen'], true);
        $auftrag = in_array($r['status'], ['auftrag', 'erledigt'], true) || in_array($ps, ['auftrag', 'umsetzung', 'abgeschlossen'], true);
        if ($angebot || $auftrag) $o['angebote']++;
        if ($auftrag) {
            $o['auftraege']++;
            if ($r['betrag_netto'] !== null) { $o['umsatz_cent'] += (int) $r['betrag_netto']; $o['mit_betrag']++; }
        }
        unset($o);
    }
    uasort($out, static fn($a, $b) => $b['anfragen'] <=> $a['anfragen']);
    return $out;
}

/** Spalten, nach denen die Umwandlung gruppiert werden kann (nur vorhandene). */
function prj_gruppen(PDO $db): array
{
    $namen = ['region' => 'Region', 'quelle' => 'Übermittlungsweg (technisch)', 'quelle_kunde' => 'Wie aufmerksam geworden (Kundenangabe)', 'einstieg' => 'Einstieg im Assistenten'];
    return array_intersect_key($namen, array_flip(vw_spalten($db, 'anfragen')));
}

/**
 * VORBEREITET, nicht eingebunden: kurze Erinnerung für den Inhaber per Telegram (Arabisch, ohne Personendaten –
 * nur Anzahlen und Anfragenummern). Einbau in inc/sekretaer.php (Tagesbericht) erst nach Datenschutz-Prüfung.
 */
function prj_erinnerung_text(PDO $db): string
{
    $l = prj_listen($db);
    $nrn = static fn(array $rows): string => implode('، ', array_slice(array_map(static fn($r) => (string) $r['nr'], $rows), 0, 5));
    $z = [];
    if ($l['frist_ueber'])   $z[] = '⏰ مواعيد تسليم فاتت: ' . count($l['frist_ueber']) . ' (' . $nrn($l['frist_ueber']) . ')';
    if ($l['zahlung_ueber']) $z[] = '💶 دفعات متأخرة: ' . count($l['zahlung_ueber']) . ' (' . $nrn($l['zahlung_ueber']) . ')';
    if ($l['warten'])        $z[] = '⏳ ناطرين رد الزبون: ' . count($l['warten']) . ' (' . $nrn($l['warten']) . ')';
    if ($l['fristen'])       $z[] = '📌 مواعيد تسليم خلال أسبوعين: ' . count($l['fristen']);
    return $z ? "📋 تذكير المشاريع\n" . implode("\n", $z) : '';
}

/** Nach dem Löschen einer Anfrage (Wunsch des Kunden): interne Notiz leeren, Belegbezüge behalten. Vorbereitet für admin/anfragen.php. */
function prj_anfrage_geloescht(PDO $db, int $anfrage_id): void
{
    $db->prepare("UPDATE projekt SET notiz = '', warte_auf_kunde = 0, warte_seit = NULL, geaendert = ? WHERE anfrage_id = ?")->execute([time(), $anfrage_id]);
}
