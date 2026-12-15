<?php
/**
 * Preisverwaltung (Entwürfe, Freigaben, Verlauf, Export) – Masar Werbeagentur
 * Oberfläche: /admin/preise.php · Datenbank: data/preise-admin.sqlite (nur öffentliche Verkaufspreise, keine Kosten/Margen)
 *
 * Grundsatz: Diese Verwaltung schreibt NIE in öffentliche Dateien. Der Server ändert weder tools/preise/preisliste.json
 * noch Seiten, llms.txt oder preise.md. Veröffentlichung nur so:
 *   1. Entwurf anlegen/bearbeiten → Vorschau (Vergleich mit der ausgelieferten Preisliste, netto + brutto)
 *   2. Inhaber gibt die Version frei (Zeitpunkt + Notiz werden gespeichert)
 *   3. Export der freigegebenen Version als JSON (Download, Schema masar-preisexport/1)
 *   4. im Repository: python3.13 tools/preise/aus_freigabe.py <export.json> (zeigt den Unterschied; --schreiben übernimmt)
 *   5. Seiten/Generatoren + CLAUDE.md-Tabelle anpassen, Pipeline (tools/build_all.py) + Prüfer, Commit, Push;
 *      der Inhaber klickt in Hostinger auf „Bereitstellen“.
 * So gibt es keinen Konflikt mit der täglichen GitHub-Automation (sie arbeitet nur im Repository; der Server bleibt unverändert).
 *
 * Rücknahme (Rollback) = neuer Entwurf aus einer früher freigegebenen Version; er braucht wieder eine Freigabe.
 * Ersetzte (archivierte) Versionen lassen sich nicht als aktiv exportieren.
 * Alle Namen beginnen mit pa_ bzw. PA_.
 */

declare(strict_types=1);

require_once __DIR__ . '/verwaltung.php';

const PA_SCHEMA_ENTWURF = 'masar-preisfreigabe/1';
const PA_SCHEMA_EXPORT  = 'masar-preisexport/1';
const PA_REGIONEN       = ['berlin' => 'Berlin', 'brandenburg' => 'Brandenburg/Potsdam', 'nrw' => 'NRW', 'hamburg' => 'Hamburg'];
/** Welche Region auf welche andere verweisen darf („wie Berlin“, „wie NRW“). Berlin braucht immer einen eigenen Preis. */
const PA_WIE_ERLAUBT    = ['berlin' => [], 'nrw' => ['berlin'], 'brandenburg' => ['berlin', 'nrw'], 'hamburg' => ['berlin', 'nrw']];
/** Regeln der heutigen Website-Pipeline (tools/preise/preisliste.json → regionen.*.wie). */
const PA_PIPELINE_WIE   = ['brandenburg' => 'berlin', 'hamburg' => 'nrw'];
const PA_LEISTUNGEN     = ['design' => 'Gestaltung', 'produktion' => 'Produktion', 'lieferung' => 'Lieferung', 'montage' => 'Partner-Montage', 'elektro' => 'Elektroanschluss'];
const PA_LEISTUNG_WERTE = ['unklar' => 'unklar', 'enthalten' => 'enthalten', 'nicht' => 'nicht enthalten', 'aufpreis' => 'gegen Aufpreis', 'entfaellt' => 'entfällt'];
const PA_STATUS         = ['entwurf' => 'Entwurf', 'freigegeben' => 'Freigegeben (aktuell)', 'ersetzt' => 'Ersetzt (archiviert)', 'verworfen' => 'Verworfen'];
const PA_PREISARTEN     = ['ab' => '„ab“-Preis', 'mindest' => 'Mindestpreis', 'fest' => 'Festpreis'];
const PA_MAX_PREIS      = 1000000;   // ganze Euro
const PA_IMPORT_MAX     = 262144;    // Bytes
/** Platzhalter in Texten, die nie öffentlich werden dürfen (z. B. aus dem Import der internen Preis-Matrix). */
const PA_PLATZHALTER    = ['[INTERN', 'Validierung ausstehend'];

function pa_db(): ?PDO
{
    static $db = null;
    if ($db instanceof PDO) return $db;
    $db = vw_pdo('preise-admin.sqlite');
    if (!$db) return null;
    try {
        $db->exec('CREATE TABLE IF NOT EXISTS version (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bezeichnung TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT "entwurf",
            herkunft TEXT NOT NULL DEFAULT "",
            herkunft_info TEXT DEFAULT "",
            basis_version TEXT DEFAULT "",
            daten TEXT NOT NULL,
            intern INTEGER NOT NULL DEFAULT 0,
            erstellt INTEGER NOT NULL,
            geaendert INTEGER NOT NULL,
            freigegeben_am INTEGER,
            freigabe_notiz TEXT DEFAULT "",
            ersetzt_am INTEGER,
            rollback_von INTEGER
        )');
        $db->exec('CREATE INDEX IF NOT EXISTS i_version_status ON version(status)');
        $db->exec('CREATE TABLE IF NOT EXISTS verlauf (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_id INTEGER,
            zeit INTEGER NOT NULL,
            aktion TEXT NOT NULL,
            text TEXT DEFAULT ""
        )');
    } catch (Throwable $e) {
        error_log('Preise-Admin DB: ' . $e->getMessage());
        $db = null;
    }
    return $db;
}

function pa_verlauf(PDO $db, ?int $version_id, string $aktion, string $text = ''): void
{
    $db->prepare('INSERT INTO verlauf (version_id, zeit, aktion, text) VALUES (?,?,?,?)')->execute([$version_id, time(), $aktion, mb_substr($text, 0, 1000)]);
}

/** Einheiten der ausgelieferten Preisliste (Schlüssel => Anzeigetext). */
function pa_einheiten(?array $liste): array
{
    $out = [];
    foreach (($liste['einheiten'] ?? []) as $k => $e) $out[(string) $k] = (string) (($e['text'] ?? '') !== '' ? $e['text'] : $k);
    return $out ?: ['pauschal' => 'pauschal'];
}

function pa_leistungen_leer(): array
{
    return array_fill_keys(array_keys(PA_LEISTUNGEN), 'unklar');
}

/** Ausgelieferte Preisliste → Entwurfsdaten (alle Leistungsangaben „unklar“, solange nichts dokumentiert ist). */
function pa_aus_preisliste(array $liste): array
{
    $preise = [];
    $gruppen = $liste['gruppen'] ?? [];
    foreach ($liste['preise'] as $p) {
        $n = $p['netto'] ?? [];
        if (isset($n['alle'])) { $netto = ['alle' => (int) $n['alle']]; $regional = false; }
        else {
            $netto = ['berlin' => (int) ($n['berlin'] ?? 0)];
            $netto['nrw'] = isset($n['nrw']) ? (int) $n['nrw'] : 'wie:berlin';
            foreach (['brandenburg', 'hamburg'] as $r) {
                $wie = (string) ($liste['regionen'][$r]['wie'] ?? 'berlin');
                $netto[$r] = isset($n[$r]) ? (int) $n[$r] : 'wie:' . $wie;
            }
            $regional = true;
        }
        $mm = $p['mindestmenge'] ?? (isset($p['gruppe'], $gruppen[$p['gruppe']]['mindestmenge']) ? $gruppen[$p['gruppe']]['mindestmenge'] : null);
        $preise[] = [
            'id' => (string) $p['id'], 'name' => (string) $p['name'], 'status' => 'aktiv',
            'preisart' => (string) $p['preisart'], 'einheit' => (string) $p['einheit'],
            'regional' => $regional, 'netto' => $netto,
            'mindestmenge' => $mm === null ? null : (int) $mm,
            'mindestauftrag' => isset($p['mindestauftrag']) ? (int) $p['mindestauftrag'] : null,
            'spezifikation' => (string) ($p['spezifikation'] ?? ''),
            'leistungen' => array_merge(pa_leistungen_leer(), array_intersect_key(is_array($p['leistungen'] ?? null) ? $p['leistungen'] : [], PA_LEISTUNGEN)),
            'seiten' => is_array($p['seiten'] ?? null) ? $p['seiten'] : [],
        ];
    }
    return ['schema' => PA_SCHEMA_ENTWURF, 'basis_version' => (string) ($liste['version'] ?? ''), 'mwst_prozent' => (int) ($liste['mwst_prozent'] ?? 19), 'preise' => $preise];
}

/** Ganze Euro > 0 aus Eingabe (Zahl oder Text „149“). Gibt [int|null, Fehler|null]. */
function pa_euro($v): array
{
    if (is_int($v)) return ($v > 0 && $v <= PA_MAX_PREIS) ? [$v, null] : [null, 'Preis muss zwischen 1 und ' . PA_MAX_PREIS . ' € liegen.'];
    $s = trim(str_replace(['€', ' ', "\u{00A0}"], '', (string) $v));
    if ($s === '') return [null, null];
    if (preg_match('/^\d{1,3}(\.\d{3})+$/', $s)) $s = str_replace('.', '', $s);
    if (preg_match('/^(\d+),00$/', $s, $m)) $s = $m[1];
    if (!preg_match('/^\d{1,7}$/', $s)) return [null, 'Bitte ganze Euro ohne Cent eintragen (die Preisliste führt nur ganze Euro).'];
    $n = (int) $s;
    if ($n <= 0 || $n > PA_MAX_PREIS) return [null, 'Preis muss zwischen 1 und ' . PA_MAX_PREIS . ' € liegen.'];
    return [$n, null];
}

function pa_seite_ok(string $s): bool
{
    return (bool) preg_match('~^[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*\.html$~', $s) && !str_contains($s, '..');
}

/**
 * Ein Produkt prüfen/vereinheitlichen (aus Formular-Daten oder Import).
 * Rückgabe [Produkt, Fehlerliste]. $einheiten = erlaubte Einheiten (pa_einheiten()).
 */
function pa_produkt_pruefen(array $p, array $einheiten): array
{
    $f = [];
    $id = (string) ($p['id'] ?? '');
    if (!preg_match('/^[a-z][a-z0-9_]{1,39}$/', $id)) $f[] = 'Kennung „' . mb_substr($id, 0, 40) . '“ ungültig (a–z, 0–9, _; 2–40 Zeichen, Anfang Buchstabe).';
    $wo = $id !== '' ? $id . ': ' : '';
    $name = trim((string) ($p['name'] ?? ''));
    if ($name === '' || mb_strlen($name) > 80) $f[] = $wo . 'Name fehlt oder ist zu lang (max. 80 Zeichen).';
    $status = ($p['status'] ?? 'aktiv') === 'archiviert' ? 'archiviert' : 'aktiv';
    $preisart = (string) ($p['preisart'] ?? '');
    if (!isset(PA_PREISARTEN[$preisart])) $f[] = $wo . 'Preisart unbekannt.';
    $einheit = (string) ($p['einheit'] ?? '');
    if (!isset($einheiten[$einheit])) $f[] = $wo . 'Einheit „' . mb_substr($einheit, 0, 20) . '“ unbekannt (erlaubt: ' . implode(', ', array_keys($einheiten)) . ').';
    $regional = !empty($p['regional']);
    $netto = [];
    $roh = is_array($p['netto'] ?? null) ? $p['netto'] : [];
    if (!$regional) {
        [$n, $e] = pa_euro($roh['alle'] ?? '');
        if ($n === null) $f[] = $wo . ($e ?? 'Preis „überall gleich“ fehlt.');
        $netto = ['alle' => $n ?? 0];
    } else {
        foreach (PA_REGIONEN as $r => $rname) {
            $v = $roh[$r] ?? '';
            if (is_string($v) && str_starts_with($v, 'wie:')) {
                $ziel = substr($v, 4);
                if (!in_array($ziel, PA_WIE_ERLAUBT[$r], true)) { $f[] = $wo . $rname . ': „wie ' . $ziel . '“ ist nicht erlaubt.'; $netto[$r] = 0; }
                else $netto[$r] = 'wie:' . $ziel;
                continue;
            }
            [$n, $e] = pa_euro($v);
            if ($n === null) $f[] = $wo . $rname . ': ' . ($e ?? 'Preis fehlt.');
            $netto[$r] = $n ?? 0;
        }
    }
    $mm = $p['mindestmenge'] ?? null;
    if ($mm === '' || $mm === null) $mm = null;
    elseif (is_int($mm) || (is_string($mm) && preg_match('/^\d{1,5}$/', trim($mm)))) { $mm = (int) $mm; if ($mm < 1) $mm = null; }
    else { $f[] = $wo . 'Mindestmenge: bitte ganze Zahl.'; $mm = null; }
    $ma = $p['mindestauftrag'] ?? null;
    if ($ma === '' || $ma === null) $ma = null;
    else { [$ma, $e] = pa_euro($ma); if ($e !== null) $f[] = $wo . 'Mindestauftrag: ' . $e; }
    $spez = trim((string) ($p['spezifikation'] ?? ''));
    if (mb_strlen($spez) > 1500) $f[] = $wo . 'Spezifikation zu lang (max. 1.500 Zeichen).';
    $leist = pa_leistungen_leer();
    foreach (is_array($p['leistungen'] ?? null) ? $p['leistungen'] : [] as $k => $v) {
        if (!isset(PA_LEISTUNGEN[$k])) continue;
        if (!isset(PA_LEISTUNG_WERTE[(string) $v])) { $f[] = $wo . PA_LEISTUNGEN[$k] . ': Wert unbekannt.'; continue; }
        $leist[$k] = (string) $v;
    }
    $seiten = [];
    foreach (is_array($p['seiten'] ?? null) ? $p['seiten'] : [] as $k => $v) {
        $k = (string) $k; $v = trim((string) $v);
        if ($v === '') continue;
        if (!in_array($k, ['alle', 'berlin', 'nrw'], true) || !pa_seite_ok($v)) { $f[] = $wo . 'Seite „' . mb_substr($v, 0, 60) . '“ ungültig (z. B. schilder-berlin.html).'; continue; }
        $seiten[$k] = $v;
    }
    if (isset($seiten['alle']) && count($seiten) > 1) unset($seiten['berlin'], $seiten['nrw']);
    return [[
        'id' => $id, 'name' => mb_substr($name, 0, 80), 'status' => $status, 'preisart' => $preisart, 'einheit' => $einheit,
        'regional' => $regional, 'netto' => $netto, 'mindestmenge' => $mm, 'mindestauftrag' => $ma,
        'spezifikation' => mb_substr($spez, 0, 1500), 'leistungen' => $leist, 'seiten' => $seiten,
    ], $f];
}

/** Ganze Entwurfsdaten prüfen; gibt [bereinigte Daten, Fehler]. */
function pa_daten_pruefen(array $d, array $einheiten): array
{
    $f = [];
    if (($d['schema'] ?? '') !== PA_SCHEMA_ENTWURF && ($d['schema'] ?? '') !== PA_SCHEMA_EXPORT) $f[] = 'Unbekanntes Format (erwartet ' . PA_SCHEMA_ENTWURF . ' oder ' . PA_SCHEMA_EXPORT . ').';
    $preise = [];
    $ids = [];
    $liste = is_array($d['preise'] ?? null) ? $d['preise'] : [];
    if (($d['schema'] ?? '') === PA_SCHEMA_EXPORT) $liste = array_merge($liste, is_array($d['archivieren'] ?? null) ? $d['archivieren'] : []);
    if (!$liste) $f[] = 'Keine Preise enthalten.';
    if (count($liste) > 300) $f[] = 'Zu viele Einträge (max. 300).';
    foreach (array_slice($liste, 0, 300) as $p) {
        if (!is_array($p)) { $f[] = 'Ungültiger Eintrag.'; continue; }
        [$q, $e] = pa_produkt_pruefen($p, $einheiten);
        $f = array_merge($f, $e);
        if (isset($ids[$q['id']])) $f[] = 'Kennung doppelt: ' . $q['id'];
        $ids[$q['id']] = true;
        $preise[] = $q;
    }
    return [['schema' => PA_SCHEMA_ENTWURF, 'basis_version' => mb_substr((string) ($d['basis_version'] ?? ''), 0, 40),
             'mwst_prozent' => 19, 'preise' => $preise], $f];
}

/** Regionale Werte auflösen: ['berlin'=>…, 'brandenburg'=>…, 'nrw'=>…, 'hamburg'=>…] (ganze Euro). */
function pa_aufloesen(array $p): array
{
    $n = $p['netto'] ?? [];
    if (empty($p['regional']) || isset($n['alle'])) {
        $v = (int) ($n['alle'] ?? 0);
        return array_fill_keys(array_keys(PA_REGIONEN), $v);
    }
    $out = [];
    foreach (array_keys(PA_REGIONEN) as $r) {
        $v = $n[$r] ?? 0; $tiefe = 0;
        while (is_string($v) && str_starts_with($v, 'wie:') && $tiefe++ < 3) $v = $n[substr($v, 4)] ?? 0;
        $out[$r] = is_int($v) ? $v : 0;
    }
    return $out;
}

/** Werte der ausgelieferten Preisliste je Region (wie preise.py: Hamburg wie NRW, Brandenburg wie Berlin). */
function pa_liste_aufloesen(array $liste, array $p): array
{
    $out = [];
    foreach (array_keys(PA_REGIONEN) as $r) $out[$r] = vw_listenpreis($liste, (string) $p['id'], $r);
    return $out;
}

/** Vergleich Entwurf ↔ ausgelieferte Preisliste. */
function pa_vergleich(array $daten, ?array $liste): array
{
    $alt = [];
    foreach (($liste['preise'] ?? []) as $p) $alt[(string) $p['id']] = $p;
    $zeilen = [];
    $gesehen = [];
    foreach ($daten['preise'] as $p) {
        $id = $p['id']; $gesehen[$id] = true;
        $neu = pa_aufloesen($p);
        $a = isset($alt[$id]) ? pa_liste_aufloesen($liste, $alt[$id]) : array_fill_keys(array_keys(PA_REGIONEN), null);
        $art = !isset($alt[$id]) ? 'neu' : 'gleich';
        if ($p['status'] === 'archiviert') $art = isset($alt[$id]) ? 'archivieren' : 'archiviert';
        $felder = [];
        if (isset($alt[$id]) && $p['status'] === 'aktiv') {
            foreach ($neu as $r => $v) if ($a[$r] !== $v) $art = 'geaendert';
            foreach (['name', 'preisart', 'einheit'] as $k) if ((string) ($alt[$id][$k] ?? '') !== (string) $p[$k]) { $felder[] = $k; $art = 'geaendert'; }
        }
        $zeilen[] = ['id' => $id, 'name' => $p['name'], 'art' => $art, 'alt' => $a, 'neu' => $neu, 'felder' => $felder, 'p' => $p, 'alt_p' => $alt[$id] ?? null];
    }
    foreach ($alt as $id => $p) if (!isset($gesehen[$id])) $zeilen[] = ['id' => $id, 'name' => (string) $p['name'], 'art' => 'fehlt', 'alt' => pa_liste_aufloesen($liste, $p), 'neu' => array_fill_keys(array_keys(PA_REGIONEN), null), 'felder' => [], 'p' => null, 'alt_p' => $p];
    return $zeilen;
}

/** Produkte, deren öffentliche Texte noch interne Platzhalter enthalten (blockiert die Freigabe). */
function pa_platzhalter(array $daten): array
{
    $out = [];
    foreach ($daten['preise'] as $p) {
        if ($p['status'] !== 'aktiv') continue;
        foreach (PA_PLATZHALTER as $x) if (stripos($p['name'] . ' ' . $p['spezifikation'], $x) !== false) { $out[] = $p['name']; break; }
    }
    return $out;
}

/** Hinweise vor der Freigabe, nach Art gruppiert (blockieren nicht, müssen aber gelesen werden).
 *  Jede Gruppe: ['titel' => …, 'punkte' => [Positionen], 'text' => Erläuterung]. pa_hinweise() liefert dieselben Hinweise als Sätze. */
function pa_hinweise_gruppen(array $daten, ?array $liste): array
{
    $g = [];
    $archiv = [];
    foreach (($liste['archiv'] ?? []) as $a) $archiv[(string) $a['id']][] = $a['netto'] ?? [];
    $unklar = []; $eigen = []; $ohne_seite = []; $arch = [];
    foreach ($daten['preise'] as $p) {
        if ($p['status'] !== 'aktiv') continue;
        $w = pa_aufloesen($p);
        foreach (PA_PIPELINE_WIE as $r => $basis) {
            if (!empty($p['regional']) && $w[$r] !== $w[$basis]) $eigen[$r][] = $p['name'] . ' (' . $w[$r] . ' €)';
        }
        $offen = array_keys(array_filter($p['leistungen'], static fn($v) => $v === 'unklar'));
        if ($offen) $unklar[] = $p['name'] . ' (' . implode(', ', array_map(static fn($k) => PA_LEISTUNGEN[$k], $offen)) . ')';
        $neuListe = !in_array($p['id'], array_map(static fn($q) => (string) $q['id'], $liste['preise'] ?? []), true);
        if ($neuListe && empty($p['seiten'])) $ohne_seite[] = $p['name'];
        foreach ($archiv[$p['id']] ?? [] as $an) {
            foreach (['berlin' => 'berlin', 'nrw' => 'nrw', 'alle' => 'berlin'] as $ak => $r) {
                // nur geänderte Werte, die einen früher ersetzten Preis wieder aufnehmen
                if (isset($an[$ak]) && (int) $an[$ak] === $w[$r] && vw_listenpreis($liste, $p['id'], $r) !== $w[$r]) { $arch[] = $p['name'] . ': ' . PA_REGIONEN[$r] . ' ' . $w[$r] . ' € entspricht einem archivierten (früher ersetzten) Preis.'; break 2; }
            }
        }
    }
    if ($arch) $g[] = ['art' => 'archiv', 'titel' => 'Archivierte (früher ersetzte) Preise wieder aufgenommen', 'punkte' => $arch, 'text' => ''];
    foreach ($eigen as $r => $namen) $g[] = ['art' => 'region', 'titel' => 'Eigener Preis für ' . PA_REGIONEN[$r], 'punkte' => $namen,
        'text' => 'Die Website rechnet heute „' . PA_REGIONEN[$r] . ' wie ' . PA_REGIONEN[PA_PIPELINE_WIE[$r]]
        . '“ – tools/preise/aus_freigabe.py lehnt den Export ab, bis Preisquelle, Generatoren und Assistent eine eigene Region unterstützen (Entscheidung des Inhabers).'];
    if ($ohne_seite) $g[] = ['art' => 'seite', 'titel' => 'Neue Produkte ohne Seite', 'punkte' => $ohne_seite, 'text' => 'Für die Preisliste muss feststehen, auf welcher Seite der Preis steht.'];
    if ($pl = pa_platzhalter($daten)) $g[] = ['art' => 'platzhalter', 'titel' => 'Interne Platzhalter in Name/Spezifikation', 'punkte' => $pl,
        'text' => '„[INTERN …]“ bzw. „Validierung ausstehend“ vor der Freigabe durch die echte Leistungsbeschreibung ersetzen (sonst ist keine Freigabe möglich).'];
    if ($unklar) $g[] = ['art' => 'unklar', 'titel' => 'Leistungsumfang noch „unklar“', 'punkte' => $unklar,
        'text' => 'Vor der Veröffentlichung klären, ob Gestaltung, Produktion, Lieferung, Partner-Montage und Elektroanschluss enthalten sind.'];
    $fehlt = []; $archivieren = [];
    foreach (pa_vergleich($daten, $liste) as $z) {
        if ($z['art'] === 'fehlt') $fehlt[] = $z['name'];
        if ($z['art'] === 'archivieren') $archivieren[] = $z['name'];
    }
    if ($fehlt) $g[] = ['art' => 'fehlt', 'titel' => 'Steht in der Preisliste, fehlt aber im Entwurf', 'punkte' => $fehlt, 'text' => 'Bitte aufnehmen oder ausdrücklich archivieren.'];
    if ($archivieren) $g[] = ['art' => 'archivieren', 'titel' => 'Wird archiviert', 'punkte' => $archivieren, 'text' => 'Seiten, die den Preis zeigen, müssen danach angepasst werden.'];
    return $g;
}

/** Hinweise vor der Freigabe als Sätze (gleiche Inhalte wie pa_hinweise_gruppen()). */
function pa_hinweise(array $daten, ?array $liste): array
{
    $h = [];
    foreach (pa_hinweise_gruppen($daten, $liste) as $gr) {
        switch ($gr['art']) {
            case 'archiv': foreach ($gr['punkte'] as $x) $h[] = $x; break;
            case 'region': $h[] = $gr['titel'] . ' bei: ' . implode(', ', $gr['punkte']) . '. ' . $gr['text']; break;
            case 'seite': $h[] = 'Neue Produkte ohne Seite: ' . implode(', ', $gr['punkte']) . ' – für die Preisliste muss feststehen, auf welcher Seite der Preis steht.'; break;
            case 'platzhalter': $h[] = 'Interne Platzhalter („[INTERN …]“, „Validierung ausstehend“) in Name/Spezifikation bei: ' . implode(', ', $gr['punkte']) . ' – vor der Freigabe durch die echte Leistungsbeschreibung ersetzen (sonst ist keine Freigabe möglich).'; break;
            case 'unklar': $h[] = 'Leistungsumfang noch „unklar“ bei: ' . implode('; ', $gr['punkte']) . '. ' . $gr['text']; break;
            case 'fehlt': foreach ($gr['punkte'] as $x) $h[] = $x . ': steht in der Preisliste, fehlt aber im Entwurf (bitte aufnehmen oder ausdrücklich archivieren).'; break;
            case 'archivieren': foreach ($gr['punkte'] as $x) $h[] = $x . ': wird archiviert – Seiten, die den Preis zeigen, müssen danach angepasst werden.'; break;
        }
    }
    return $h;
}

function pa_version_holen(PDO $db, int $id): ?array
{
    $st = $db->prepare('SELECT * FROM version WHERE id = ?');
    $st->execute([$id]);
    $v = $st->fetch();
    if (!$v) return null;
    $v['daten_arr'] = json_decode((string) $v['daten'], true) ?: ['schema' => PA_SCHEMA_ENTWURF, 'preise' => []];
    return $v;
}

function pa_bezeichnung_vorschlag(PDO $db): string
{
    $monat = date('Y-m');
    $n = (int) $db->query("SELECT COUNT(*) FROM version WHERE bezeichnung LIKE " . $db->quote($monat . '-V%'))->fetchColumn();
    return $monat . '-V' . ($n + 1);
}

function pa_bezeichnung_ok(string $b): bool
{
    return (bool) preg_match('/^\d{4}-\d{2}-V\d{1,3}$/', $b);
}

function pa_json(array $d): string
{
    return (string) json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_LINE_TERMINATORS);
}

function pa_neu(PDO $db, string $bezeichnung, string $herkunft, string $info, array $daten, bool $intern = false, ?int $rollback_von = null): int
{
    $jetzt = time();
    $db->prepare('INSERT INTO version (bezeichnung, status, herkunft, herkunft_info, basis_version, daten, intern, erstellt, geaendert, rollback_von) VALUES (?,?,?,?,?,?,?,?,?,?)')
       ->execute([$bezeichnung, 'entwurf', $herkunft, mb_substr($info, 0, 300), (string) ($daten['basis_version'] ?? ''), pa_json($daten), $intern ? 1 : 0, $jetzt, $jetzt, $rollback_von]);
    $id = (int) $db->lastInsertId();
    pa_verlauf($db, $id, 'angelegt', $herkunft . ($info !== '' ? ': ' . $info : ''));
    return $id;
}

function pa_daten_speichern(PDO $db, int $id, array $daten): bool
{
    $st = $db->prepare("UPDATE version SET daten = ?, geaendert = ? WHERE id = ? AND status = 'entwurf'");
    $st->execute([pa_json($daten), time(), $id]);
    return $st->rowCount() === 1;
}

/** Freigabe durch den Inhaber: diese Version wird „freigegeben“, die bisher freigegebene „ersetzt“. */
function pa_freigeben(PDO $db, int $id, string $notiz): bool
{
    $db->beginTransaction();
    try {
        $jetzt = time();
        $alt = $db->query("SELECT id FROM version WHERE status = 'freigegeben'")->fetchAll(PDO::FETCH_COLUMN);
        $st = $db->prepare("UPDATE version SET status = 'freigegeben', freigegeben_am = ?, freigabe_notiz = ?, geaendert = ? WHERE id = ? AND status = 'entwurf'");
        $st->execute([$jetzt, mb_substr($notiz, 0, 500), $jetzt, $id]);
        if ($st->rowCount() !== 1) { $db->rollBack(); return false; }
        foreach ($alt as $a) {
            $db->prepare("UPDATE version SET status = 'ersetzt', ersetzt_am = ?, geaendert = ? WHERE id = ?")->execute([$jetzt, $jetzt, (int) $a]);
            pa_verlauf($db, (int) $a, 'ersetzt', 'ersetzt durch Version #' . $id);
        }
        pa_verlauf($db, $id, 'freigegeben', $notiz);
        $db->commit();
        return true;
    } catch (Throwable $e) {
        if ($db->inTransaction()) $db->rollBack();
        error_log('Preisfreigabe: ' . $e->getMessage());
        return false;
    }
}

/** Prüfsumme über die exportierten Preise (gleiche Berechnung in tools/preise/aus_freigabe.py). */
function pa_pruefsumme(array $preise, array $archivieren): string
{
    return hash('sha256', pa_json(['preise' => $preise, 'archivieren' => $archivieren]));
}

/** Export einer freigegebenen Version (Schema masar-preisexport/1) – ohne Freigabenotiz (kann Internes enthalten). */
function pa_export(array $v): ?array
{
    if (($v['status'] ?? '') !== 'freigegeben') return null;
    $d = $v['daten_arr'];
    $aktiv = []; $arch = [];
    foreach ($d['preise'] as $p) {
        $p['netto_aufgeloest'] = pa_aufloesen($p);
        if ($p['status'] === 'aktiv') $aktiv[] = $p; else $arch[] = $p;
    }
    $fa = (int) $v['freigegeben_am'];
    return [
        'schema' => PA_SCHEMA_EXPORT,
        'hinweis' => 'Freigegebene Preisversion aus /admin/preise.php. Übernahme nur im Repository mit tools/preise/aus_freigabe.py (zuerst ohne --schreiben). Diese Datei nicht committen.',
        'version_id' => (int) $v['id'],
        'version' => (string) $v['bezeichnung'],
        'status' => 'freigegeben',
        'intern_vorschlag' => (bool) $v['intern'],
        'freigegeben_am' => date('c', $fa),
        'stand' => date('Y-m-d', $fa),
        'exportiert_am' => date('c'),
        'basis_version' => (string) ($d['basis_version'] ?? ''),
        'mwst_prozent' => 19,
        'preise' => $aktiv,
        'archivieren' => $arch,
        'pruefsumme' => pa_pruefsumme($aktiv, $arch),
    ];
}

/** Import (Datei/Text) → neuer Entwurf. Gibt [id|null, Fehler]. Ein Import ist IMMER ein Entwurf, auch wenn die Datei etwas anderes sagt. */
function pa_import(PDO $db, string $json, array $einheiten, string $herkunft_info): array
{
    if (strlen($json) > PA_IMPORT_MAX) return [null, ['Datei zu groß (max. ' . intdiv(PA_IMPORT_MAX, 1024) . ' KB).']];
    $d = json_decode($json, true);
    if (!is_array($d)) return [null, ['Keine gültige JSON-Datei.']];
    [$daten, $f] = pa_daten_pruefen($d, $einheiten);
    if ($f) return [null, array_slice($f, 0, 30)];
    $intern = !empty($d['intern']) || !empty($d['intern_vorschlag']) || !empty($d['nur_intern']);
    $b = (string) ($d['version'] ?? $d['bezeichnung'] ?? '');
    $id = pa_neu($db, pa_bezeichnung_ok($b) ? $b : pa_bezeichnung_vorschlag($db), 'import', mb_substr(($d['quelle'] ?? '') !== '' ? (string) $d['quelle'] : $herkunft_info, 0, 300), $daten, $intern);
    return [$id, []];
}

/** Euro-Anzeige für ganze Euro: „1.234 €“. */
function pa_eur(?int $v): string
{
    return $v === null ? '–' : number_format($v, 0, ',', '.') . ' €';
}
