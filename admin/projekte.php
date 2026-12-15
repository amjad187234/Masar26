<?php
/**
 * Projekte zu Anfragen – Masar Werbeagentur
 * Aufruf nach der Anmeldung in /admin/anfragen.php:  /admin/projekte.php  (Detail: ?nr=ANF-2026-0001)
 *
 * Überblick: unbeantwortete und überfällige Anfragen, überschrittene Fristen, überfällige Zahlungen, „wartet auf Kunde“,
 * anstehende Termine und Fristen, Umwandlung Anfrage → Angebot → Auftrag (nur aus vorhandenen Daten).
 * Je Anfrage: Angebots-/Rechnungsnummer, Zahlungsstatus, Betrag, Frist, interne Notiz, Verknüpfung zur privaten Kalkulation,
 * Export als JSON für den Angebotsgenerator (tools/angebot/aus_anfrage.py).
 */

declare(strict_types=1);

require_once dirname(__DIR__) . '/inc/projekt.php';

vw_start();
$SEITE = 'projekte.php';
$db = prj_db();
if (!$db) vw_seite('Fehler', '<div class="err">Die Anfragen-Datenbank ist nicht verfügbar (PDO SQLite fehlt oder der Ordner data/ ist nicht beschreibbar).</div>', $SEITE);
$SPALTEN = vw_spalten($db, 'anfragen');

function prj_tag(string $text, string $cls = ''): string
{
    return '<span class="tag ' . $cls . '">' . vw_h($text) . '</span>';
}

/** Tabelle für eine Übersichtsliste. $spalte_zeit: welches Datum gezeigt wird. */
function prj_tabelle(array $rows, string $zeit_titel, callable $zeit): string
{
    if (!$rows) return '<p class="m">Keine.</p>';
    $z = '';
    foreach ($rows as $r) {
        $z .= '<tr><td><a href="projekte.php?nr=' . vw_h(rawurlencode((string) $r['nr'])) . '"><b>' . vw_h($r['nr']) . '</b></a></td><td>' . vw_h(anf_kurz((string) $r['leistung'], 70)) . '</td>'
            . '<td>' . vw_h((string) ($r['stadt'] ?? '')) . '</td><td>' . vw_h(ANF_STATUS[$r['status']] ?? $r['status']) . ($r['status_projekt'] ? '<br><span class="m">' . vw_h(PRJ_STATUS[$r['status_projekt']] ?? $r['status_projekt']) . '</span>' : '') . '</td>'
            . '<td>' . vw_h($zeit($r)) . '</td></tr>';
    }
    return '<div class="tw"><table><tr><th>Anfrage</th><th>Leistung</th><th>Ort</th><th>Status</th><th>' . vw_h($zeit_titel) . '</th></tr>' . $z . '</table></div>';
}

// ─── Aktionen ────────────────────────────────────────────────────────────
if (vw_post()) {
    $akt = vw_feld($_POST, 'aktion', 20);
    $a = prj_anfrage($db, vw_feld($_POST, 'nr', 30));
    if (!$a) { vw_meldung('Anfrage nicht gefunden.', true); vw_weiter('projekte.php'); }
    $ziel = 'projekte.php?nr=' . rawurlencode((string) $a['nr']);

    if ($akt === 'speichern') {
        [$w, $f, $h] = prj_pruefen([
            'angebot_nr' => vw_feld($_POST, 'angebot_nr', 40), 'rechnung_nr' => vw_feld($_POST, 'rechnung_nr', 40),
            'zahlungsstatus' => vw_feld($_POST, 'zahlungsstatus', 20), 'betrag_netto' => vw_feld($_POST, 'betrag_netto', 20),
            'frist' => vw_feld($_POST, 'frist', 10), 'status_projekt' => vw_feld($_POST, 'status_projekt', 20),
            'warte_auf_kunde' => !empty($_POST['warte_auf_kunde']), 'notiz' => vw_feld($_POST, 'notiz', 5000), 'kalkulation_id' => vw_feld($_POST, 'kalkulation_id', 10),
        ]);
        if ($w['kalkulation_id'] !== null && !vw_kalk_holen($w['kalkulation_id'])) $f[] = 'Kalkulation #' . $w['kalkulation_id'] . ' gibt es nicht.';
        if ($f) { vw_meldung('Nicht gespeichert: ' . implode(' · ', $f), true); vw_weiter($ziel); }
        foreach (['angebot_nr' => 'Angebotsnummer', 'rechnung_nr' => 'Rechnungsnummer'] as $k => $t) {
            $d = prj_doppelt($db, (int) $a['id'], $k, $w[$k]);
            if ($d) $h[] = $t . ' ' . $w[$k] . ' steht auch bei ' . implode(', ', $d) . '.';
        }
        prj_speichern($db, $a, $w);
        vw_meldung('Gespeichert.' . ($h ? ' Hinweis: ' . implode(' ', $h) : ''));
        vw_weiter($ziel);
    }

    if ($akt === 'export') {
        vw_json_download('anfrage-' . $a['nr'] . '.json', prj_export($a, prj_holen($db, (int) $a['id'])));
    }

    vw_meldung('Unbekannte Aktion.', true);
    vw_weiter($ziel);
}

// ─── Detail einer Anfrage ────────────────────────────────────────────────
if (isset($_GET['nr'])) {
    $a = prj_anfrage($db, trim((string) $_GET['nr']));
    if (!$a) vw_seite('Nicht gefunden', '<div class="err">Anfrage nicht gefunden (Nummer im Format ANF-JJJJ-NNNN).</div><p><a class="btn l" href="projekte.php">← Projekte</a></p>', $SEITE);
    $p = prj_holen($db, (int) $a['id']);
    $p ??= ['angebot_nr' => '', 'rechnung_nr' => '', 'zahlungsstatus' => 'offen', 'betrag_netto' => null, 'frist' => null, 'status_projekt' => 'vorbereitung',
            'warte_auf_kunde' => 0, 'warte_seit' => null, 'notiz' => '', 'kalkulation_id' => null, 'erstellt' => null, 'geaendert' => null];
    $opt = static function (array $werte, string $aktuell): string {
        $o = ''; foreach ($werte as $k => $t) $o .= '<option value="' . vw_h($k) . '"' . ($k === $aktuell ? ' selected' : '') . '>' . vw_h($t) . '</option>'; return $o;
    };
    // Kalkulationen zur Auswahl: zu dieser Anfrage + die zuletzt geänderten
    $kopt = '<option value="">– keine –</option>';
    $kdb = vw_kalk_db();
    $kalk = null;
    if ($kdb) {
        $st = $kdb->prepare('SELECT id, titel, anfrage_id FROM kalkulation WHERE archiviert = 0 AND (anfrage_id = ? OR anfrage_id IS NULL) ORDER BY (anfrage_id = ?) DESC, geaendert DESC LIMIT 50');
        $st->execute([(int) $a['id'], (int) $a['id']]);
        foreach ($st->fetchAll() as $k) $kopt .= '<option value="' . (int) $k['id'] . '"' . ((int) ($p['kalkulation_id'] ?? 0) === (int) $k['id'] ? ' selected' : '') . '>#' . (int) $k['id'] . ' ' . vw_h(anf_kurz((string) $k['titel'], 50)) . ((int) $k['anfrage_id'] === (int) $a['id'] ? ' (zu dieser Anfrage)' : '') . '</option>';
        if (!empty($p['kalkulation_id'])) {
            $kalk = vw_kalk_holen((int) $p['kalkulation_id']);
            if ($kalk && !str_contains($kopt, 'value="' . (int) $kalk['id'] . '"')) $kopt .= '<option value="' . (int) $kalk['id'] . '" selected>#' . (int) $kalk['id'] . ' ' . vw_h(anf_kurz((string) $kalk['titel'], 50)) . '</option>';
        }
    }
    // Wirtschaftlichkeit (privat)
    $wirt = '<p class="m">Keine Kalkulation verknüpft. <a href="kalkulation.php?anfrage=' . vw_h(rawurlencode((string) $a['nr'])) . '">Kalkulation zu dieser Anfrage anlegen</a></p>';
    if ($kalk) {
        $ziel = vw_ziel_marge_bp();
        $kosten = (int) $kalk['kosten_cent'];
        $wirt = '<table><tr><th>Kosten gesamt (netto)</th><td class="r">' . kalk_euro($kosten) . '</td></tr>'
              . '<tr><th>Kalkulierter Preis (' . kalk_prozent_text((int) $kalk['marge_bp']) . ' Marge)</th><td class="r">' . kalk_euro((int) $kalk['verkauf_cent']) . '</td></tr>';
        if ($p['betrag_netto'] !== null) {
            $ist = kalk_marge_bp((int) $p['betrag_netto'], $kosten);
            $wirt .= '<tr><th>Projektbetrag (netto)</th><td class="r">' . kalk_euro((int) $p['betrag_netto']) . '</td></tr>'
                   . '<tr class="summe"><th>Ist-Marge</th><td class="r ' . ($ist !== null && $ist < $ziel ? 'neg' : 'pos') . '">' . ($ist === null ? '–' : kalk_prozent_text($ist)) . ' · ' . kalk_euro((int) $p['betrag_netto'] - $kosten) . '</td></tr>';
        }
        $wirt .= '</table>';
        if ($p['betrag_netto'] !== null && (int) $p['betrag_netto'] < (int) $kalk['verkauf_cent']) $wirt .= '<div class="warn" style="margin-top:10px">Der Projektbetrag liegt unter dem kalkulierten Preis – Marge unter ' . kalk_prozent_text((int) $kalk['marge_bp']) . '.</div>';
        if ($p['betrag_netto'] !== null && (int) $p['betrag_netto'] < $kosten) $wirt .= '<div class="err">Verlust: Der Projektbetrag deckt die Kosten nicht.</div>';
        $wirt .= '<p class="m"><a href="kalkulation.php?id=' . (int) $kalk['id'] . '">Kalkulation #' . (int) $kalk['id'] . ' öffnen</a> · nur intern, nie an Kunden oder auf die Website.</p>';
    }
    $vorschlag = $p['angebot_nr'] === '' ? prj_naechste_angebot_nr($db) : '';
    $extra = '';
    foreach (['quelle_kunde' => 'Wie aufmerksam geworden', 'einstieg' => 'Einstieg'] as $sp => $t)
        if (in_array($sp, $SPALTEN, true) && (string) ($a[$sp] ?? '') !== '') $extra .= '<tr><th>' . vw_h($t) . '</th><td>' . vw_h($a[$sp]) . '</td></tr>';

    vw_seite($a['nr'], '<p><a href="projekte.php">← Projekte</a> · <a href="anfragen.php?nr=' . vw_h(rawurlencode((string) $a['nr'])) . '">In der Anfragen-Übersicht öffnen</a></p><div class="grid"><div>'
        . '<div class="k"><h1>' . vw_h($a['nr']) . ' ' . prj_tag(ANF_STATUS[$a['status']] ?? $a['status']) . '</h1>'
        . '<div class="tw"><table><tr><th>Eingang</th><td>' . vw_datum_text((int) $a['erstellt'], true) . ' · ' . vw_h($a['quelle']) . '</td></tr>'
        . '<tr><th>Leistung</th><td>' . vw_h($a['leistung']) . '</td></tr><tr><th>Ort</th><td>' . vw_h(trim((string) ($a['stadt'] ?? '') . ' · ' . (string) ($a['region'] ?? ''), ' ·')) . '</td></tr>'
        . '<tr><th>Kunde</th><td>' . vw_h($a['name']) . ((string) $a['firma'] !== '' ? ' (' . vw_h($a['firma']) . ')' : '') . '</td></tr>'
        . (!empty($a['termin']) ? '<tr><th>Termin</th><td>' . vw_h(anf_termin_text((int) $a['termin'])) . '</td></tr>' : '') . $extra . '</table></div>'
        . '<p class="m">Der Status oben ist der Kunden-Status (sichtbar auf status.html) – er wird hier nicht automatisch geändert. Bitte in der Anfragen-Übersicht aktuell halten.</p></div>'
        . '<div class="k"><h2>Projekt</h2><form method="post" action="projekte.php">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="speichern"><input type="hidden" name="nr" value="' . vw_h($a['nr']) . '">'
        . '<div class="zwei"><div><label for="an">Angebotsnummer</label><input id="an" name="angebot_nr" maxlength="40" value="' . vw_h($p['angebot_nr']) . '" placeholder="' . vw_h($vorschlag !== '' ? $vorschlag : 'AN-' . date('Y') . '-NNNN') . '"></div>'
        . '<div><label for="re">Rechnungsnummer</label><input id="re" name="rechnung_nr" maxlength="40" value="' . vw_h($p['rechnung_nr']) . '"></div>'
        . '<div><label for="zs">Zahlungsstatus</label><select id="zs" name="zahlungsstatus">' . $opt(PRJ_ZAHLUNG, (string) $p['zahlungsstatus']) . '</select></div>'
        . '<div><label for="bt">Betrag netto (laut Angebot/Rechnung)</label><input id="bt" name="betrag_netto" inputmode="decimal" value="' . vw_h(kalk_feldwert($p['betrag_netto'] === null ? null : (int) $p['betrag_netto'])) . '" placeholder="z. B. 1.250,00"></div>'
        . '<div><label for="fr">Frist (Lieferung/Montage)</label><input id="fr" type="date" name="frist" value="' . vw_h(!empty($p['frist']) ? date('Y-m-d', (int) $p['frist']) : '') . '"></div>'
        . '<div><label for="sp">Projektstatus (intern)</label><select id="sp" name="status_projekt">' . $opt(PRJ_STATUS, (string) $p['status_projekt']) . '</select></div>'
        . '<div><label for="kz">Kalkulation (privat)</label><select id="kz" name="kalkulation_id">' . $kopt . '</select></div>'
        . '<div><label style="color:inherit;margin-top:26px"><input type="checkbox" name="warte_auf_kunde" value="1"' . ((int) $p['warte_auf_kunde'] ? ' checked' : '') . '> Wartet auf Kunde' . (!empty($p['warte_seit']) ? ' (seit ' . vw_datum_text((int) $p['warte_seit']) . ')' : '') . '</label></div></div>'
        . '<p><label for="nz">Interne Notiz (nur Verwaltung)</label><textarea id="nz" name="notiz" maxlength="5000">' . vw_h($p['notiz']) . '</textarea></p>'
        . ($vorschlag !== '' ? '<p class="m">Vorschlag für die nächste Angebotsnummer: <b>' . vw_h($vorschlag) . '</b> – nur aus den hier erfassten Nummern; bitte mit dem Belegregister abgleichen.</p>' : '')
        . '<button>Speichern</button>' . ($p['geaendert'] ? ' <span class="m">zuletzt geändert ' . vw_datum_text((int) $p['geaendert'], true) . '</span>' : '') . '</form></div></div>'
        . '<div><div class="k"><h2>Wirtschaftlichkeit (privat)</h2>' . $wirt . '</div>'
        . '<div class="k"><h2>Angebot vorbereiten</h2><p class="m">Lädt die Anfrage als JSON für den Angebotsgenerator herunter (ohne E-Mail, Telefon, Notizen, Kosten). '
        . 'Umwandlung im Repository: <code>python3 tools/angebot/aus_anfrage.py anfrage-' . vw_h($a['nr']) . '.json tools/angebot/privat/' . vw_h($p['angebot_nr'] !== '' ? $p['angebot_nr'] : 'AN-JJJJ-NNNN') . '.json</code>. '
        . 'Die Datei enthält Kundendaten: nie ins öffentliche Repository.</p>'
        . '<form method="post" action="projekte.php">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="export"><input type="hidden" name="nr" value="' . vw_h($a['nr']) . '"><button class="l">Export herunterladen (JSON)</button></form></div></div></div>', $SEITE);
}

// ─── Alle Projekte ───────────────────────────────────────────────────────
if (($_GET['ansicht'] ?? '') === 'alle') {
    $z = '';
    foreach ($db->query('SELECT p.*, a.nr, a.leistung, a.status FROM projekt p LEFT JOIN anfragen a ON a.id = p.anfrage_id ORDER BY p.geaendert DESC LIMIT 500') as $r) {
        $nr = (string) ($r['nr'] ?? $r['anfrage_nr']);
        $z .= '<tr><td>' . ($r['nr'] ? '<a href="projekte.php?nr=' . vw_h(rawurlencode($nr)) . '"><b>' . vw_h($nr) . '</b></a>' : '<b>' . vw_h($nr) . '</b><br><span class="m">Anfrage gelöscht</span>') . '</td>'
            . '<td>' . vw_h(anf_kurz((string) ($r['leistung'] ?? ''), 60)) . '</td><td>' . vw_h($r['angebot_nr']) . '</td><td>' . vw_h($r['rechnung_nr']) . '</td>'
            . '<td>' . vw_h(PRJ_ZAHLUNG[$r['zahlungsstatus']] ?? $r['zahlungsstatus']) . '</td><td class="r">' . ($r['betrag_netto'] !== null ? kalk_euro((int) $r['betrag_netto']) : '–') . '</td>'
            . '<td>' . vw_h(PRJ_STATUS[$r['status_projekt']] ?? $r['status_projekt']) . '</td><td>' . vw_datum_text($r['frist'] ? (int) $r['frist'] : null) . '</td></tr>';
    }
    vw_seite('Alle Projekte', '<p><a href="projekte.php">← Projekte</a></p><div class="k"><h1>Alle Projekte</h1><div class="tw"><table><tr><th>Anfrage</th><th>Leistung</th><th>Angebot</th><th>Rechnung</th><th>Zahlung</th><th class="r">Betrag netto</th><th>Status</th><th>Frist</th></tr>'
        . ($z ?: '<tr><td colspan="8" class="m">Noch keine Projekte. Ein Projekt entsteht beim ersten Speichern in der Detailansicht einer Anfrage.</td></tr>') . '</table></div></div>', $SEITE);
}

// ─── Übersicht ───────────────────────────────────────────────────────────
$l = prj_listen($db);
$alter = static fn(array $r): string => vw_datum_text((int) $r['erstellt'], true);
$frist = static fn(array $r): string => vw_datum_text($r['frist'] ? (int) $r['frist'] : null);
$tile = static fn(string $anker, string $titel, int $n): string => '<a class="tile" href="#' . $anker . '"><b>' . $n . '</b><small>' . vw_h($titel) . '</small></a>';

$gruppen = prj_gruppen($db);
$gruppe = (string) ($_GET['gruppe'] ?? 'region');
if (!isset($gruppen[$gruppe])) $gruppe = (string) array_key_first($gruppen);
$umw = $gruppe !== '' ? prj_umwandlung($db, $gruppe) : [];
$gopt = ''; foreach ($gruppen as $k => $t) $gopt .= '<option value="' . vw_h($k) . '"' . ($k === $gruppe ? ' selected' : '') . '>' . vw_h($t) . '</option>';
$quote = static fn(int $teil, int $ganz): string => $ganz > 0 ? $teil . ' <span class="m">(' . number_format($teil * 100 / $ganz, 0, ',', '.') . ' %)</span>' : (string) $teil;
$uz = ''; $summe = ['anfragen' => 0, 'angebote' => 0, 'auftraege' => 0, 'umsatz_cent' => 0, 'mit_betrag' => 0];
foreach ($umw as $g => $w) {
    foreach ($summe as $k => $_) $summe[$k] += $w[$k];
    $uz .= '<tr><td>' . vw_h($g) . '</td><td class="r">' . $w['anfragen'] . '</td><td class="r">' . $quote($w['angebote'], $w['anfragen']) . '</td><td class="r">' . $quote($w['auftraege'], $w['anfragen']) . '</td>'
         . '<td class="r">' . ($w['mit_betrag'] ? kalk_euro($w['umsatz_cent']) . ' <span class="m">(' . $w['mit_betrag'] . ')</span>' : '–') . '</td></tr>';
}
if ($uz !== '') $uz .= '<tr class="summe"><td>Gesamt</td><td class="r">' . $summe['anfragen'] . '</td><td class="r">' . $quote($summe['angebote'], $summe['anfragen']) . '</td><td class="r">' . $quote($summe['auftraege'], $summe['anfragen']) . '</td><td class="r">' . ($summe['mit_betrag'] ? kalk_euro($summe['umsatz_cent']) . ' <span class="m">(' . $summe['mit_betrag'] . ')</span>' : '–') . '</td></tr>';
$aeltest = (int) $db->query('SELECT MIN(erstellt) FROM anfragen')->fetchColumn();
$fehlt_txt = [];
foreach (['quelle_kunde' => 'Kundenangabe „Wie aufmerksam geworden“', 'einstieg' => 'Einstieg im Assistenten'] as $k => $t) if (!isset($gruppen[$k])) $fehlt_txt[] = $t;

vw_seite('Projekte', '<div class="k"><h1>Projekte &amp; Nachverfolgung</h1>'
    . '<form method="get" action="projekte.php" class="row" style="max-width:520px"><div><label for="nr">Anfrage öffnen</label><input id="nr" name="nr" placeholder="ANF-' . date('Y') . '-0001" pattern="ANF-\d{4}-\d{4,7}|\d+"></div><div class="schmal"><button>Öffnen</button></div></form>'
    . '<p class="m" style="margin-top:10px"><a href="projekte.php?ansicht=alle">Alle Projekte</a> · Nur Angaben aus der Datenbank, nichts geschätzt.</p></div>'
    . '<div class="tiles">' . $tile('unbeantwortet', 'Unbeantwortet > 24 h', count($l['unbeantwortet'])) . $tile('frist', 'Frist überschritten', count($l['frist_ueber']))
    . $tile('zahlung', 'Zahlung überfällig', count($l['zahlung_ueber'])) . $tile('warten', 'Wartet auf Kunde', count($l['warten'])) . '</div>'
    . '<div class="k" id="unbeantwortet"><h2>Unbeantwortete Anfragen (Status „Neu“, älter als 24 Stunden, ohne Termin)</h2>' . prj_tabelle($l['unbeantwortet'], 'Eingang', $alter) . '</div>'
    . '<div class="k" id="frist"><h2>Frist überschritten</h2>' . prj_tabelle($l['frist_ueber'], 'Frist', $frist) . '</div>'
    . '<div class="k" id="zahlung"><h2>Zahlung überfällig</h2>' . prj_tabelle($l['zahlung_ueber'], 'Rechnung', static fn($r) => (string) ($r['rechnung_nr'] ?: '–')) . '</div>'
    . '<div class="k" id="warten"><h2>Wartet auf Kunde</h2>' . prj_tabelle($l['warten'], 'Seit', static fn($r) => vw_datum_text($r['warte_seit'] ? (int) $r['warte_seit'] : null)) . '</div>'
    . '<div class="k"><h2>Angebot gesendet, seit über 7 Tagen keine Änderung (nachfassen?)</h2>' . prj_tabelle($l['nachfassen'], 'Zuletzt geändert', static fn($r) => vw_datum_text((int) $r['geaendert'], true)) . '</div>'
    . '<div class="k"><h2>Anstehende Termine (14 Tage)</h2>' . prj_tabelle($l['termine'], 'Termin', static fn($r) => anf_termin_text((int) $r['termin'])) . '</div>'
    . '<div class="k"><h2>Anstehende Fristen (14 Tage)</h2>' . prj_tabelle($l['fristen'], 'Frist', $frist) . '</div>'
    . ($l['ohne_anfrage'] ? '<div class="k"><h2>Projekte, deren Anfrage gelöscht wurde</h2><p class="m">Die Anfrage selbst ist gelöscht. Belegbezüge (Angebots-/Rechnungsnummer, Zahlung) und eine interne Notiz der Projektzeile bleiben hier gespeichert – über die Löschung dieser Restdaten entscheidet der Inhaber (offen: DS-9).</p><div class="tw"><table><tr><th>Anfrage</th><th>Angebot</th><th>Rechnung</th><th>Zahlung</th></tr>'
        . implode('', array_map(static fn($r) => '<tr><td>' . vw_h($r['anfrage_nr']) . '</td><td>' . vw_h($r['angebot_nr']) . '</td><td>' . vw_h($r['rechnung_nr']) . '</td><td>' . vw_h(PRJ_ZAHLUNG[$r['zahlungsstatus']] ?? $r['zahlungsstatus']) . '</td></tr>', $l['ohne_anfrage'])) . '</table></div></div>' : '')
    . '<div class="k"><h2>Umwandlung Anfrage → Angebot → Auftrag</h2>'
    . ($gruppen ? '<form method="get" action="projekte.php" class="row" style="max-width:520px"><div><label for="gr">Gruppiert nach</label><select id="gr" name="gruppe">' . $gopt . '</select></div><div class="schmal"><button class="l">Zeigen</button></div></form>' : '')
    . ($uz !== '' ? '<div class="tw" style="margin-top:10px"><table><tr><th>' . vw_h($gruppen[$gruppe] ?? '') . '</th><th class="r">Anfragen</th><th class="r">mit Angebot</th><th class="r">Aufträge</th><th class="r">Umsatz netto (Projekte mit Betrag)</th></tr>' . $uz . '</table></div>' : '<p class="m">Noch keine Anfragen.</p>')
    . '<p class="m">Zeitraum: alle gespeicherten Anfragen' . ($aeltest ? ' (seit ' . vw_datum_text($aeltest) . ')' : '') . ' – Anfragen werden nach ' . ANF_MONATE . ' Monaten gelöscht, ältere Zahlen fehlen. '
    . '„Mit Angebot“ = Angebotsnummer eingetragen oder Status ab „Angebot gesendet“; „Aufträge“ = Status Auftrag/Erledigt oder Projektstatus ab „Auftrag erteilt“. Umsatz nur, wo ein Betrag eingetragen ist.'
    . ($fehlt_txt ? ' Noch nicht auswertbar (Spalte fehlt in der Datenbank): ' . vw_h(implode(', ', $fehlt_txt)) . '.' : '') . '</p></div>', $SEITE);
