<?php
/**
 * Preisverwaltung – Masar Werbeagentur
 * Aufruf nach der Anmeldung in /admin/anfragen.php:  /admin/preise.php
 *
 * Zeigt die ausgelieferten Preise (tools/preise/preisliste.json, nur lesen), verwaltet Entwürfe und freigegebene
 * Versionen in data/preise-admin.sqlite und exportiert eine freigegebene Version als JSON für
 * tools/preise/aus_freigabe.py. Diese Seite ändert KEINE öffentliche Datei (Ablauf: siehe inc/preise_admin.php).
 */

declare(strict_types=1);

require_once dirname(__DIR__) . '/inc/preise_admin.php';

vw_start();
$SEITE = 'preise.php';
$db = pa_db();
if (!$db) vw_seite('Fehler', '<div class="err">Die Preis-Datenbank ist nicht verfügbar (PDO SQLite fehlt oder der Ordner data/ ist nicht beschreibbar).</div>', $SEITE);
$LISTE = vw_preisliste();
$EINHEITEN = pa_einheiten($LISTE);
$WURZEL = dirname(__DIR__);

/** Zelle „149 € (177,31 € brutto)“. */
function pa_zelle(?int $n, ?int $alt = null, bool $vergleich = false): string
{
    if ($n === null || $n === 0) return '<td class="r">–</td>';
    $t = pa_eur($n) . '<br><span class="m">' . vw_brutto_text($n) . ' brutto</span>';
    if ($vergleich && $alt !== null && $alt !== $n) {
        $d = $n - $alt;
        $t = '<b>' . $t . '</b><br><span class="' . ($d > 0 ? 'pos' : 'neg') . '">' . ($d > 0 ? '+' : '−') . pa_eur(abs($d)) . '</span>';
    }
    return '<td class="r">' . $t . '</td>';
}

function pa_status_tag(string $s): string
{
    $cls = ['entwurf' => 'w', 'freigegeben' => '', 'ersetzt' => 'g', 'verworfen' => 'r'][$s] ?? 'g';
    return '<span class="tag ' . $cls . '">' . vw_h(PA_STATUS[$s] ?? $s) . '</span>';
}

function pa_leistung_text(array $l): string
{
    $t = [];
    foreach (PA_LEISTUNGEN as $k => $name) $t[] = $name . ': ' . (PA_LEISTUNG_WERTE[$l[$k] ?? 'unklar'] ?? 'unklar');
    return implode(' · ', $t);
}

/** Eingabe-Element für einen Regionalpreis. */
function pa_region_feld(string $r, $wert): string
{
    $opts = '<option value="eigen">eigener Preis</option>';
    foreach (PA_WIE_ERLAUBT[$r] as $ziel) $opts .= '<option value="wie:' . $ziel . '"' . ($wert === 'wie:' . $ziel ? ' selected' : '') . '>wie ' . PA_REGIONEN[$ziel] . '</option>';
    $zahl = is_int($wert) && $wert > 0 ? (string) $wert : (is_string($wert) && !str_starts_with($wert, 'wie:') ? $wert : '');
    return '<div class="row"><div><label for="w_' . $r . '">' . PA_REGIONEN[$r] . ' (netto, ganze Euro)</label>'
        . (PA_WIE_ERLAUBT[$r] ? '<select name="modus[' . $r . ']" aria-label="' . PA_REGIONEN[$r] . ': Art">' . $opts . '</select>' : '') . '</div>'
        . '<div><label for="w_' . $r . '">&nbsp;</label><input id="w_' . $r . '" name="wert[' . $r . ']" inputmode="numeric" value="' . vw_h($zahl) . '" placeholder="z. B. 149"></div></div>';
}

/** Formular für ein Produkt (Bearbeiten oder Neu). */
function pa_produkt_formular(array $v, array $p, bool $neu, array $fehler, array $einheiten): string
{
    $sel = static function (string $name, array $optionen, string $wert): string {
        $o = '';
        foreach ($optionen as $k => $t) $o .= '<option value="' . vw_h($k) . '"' . ((string) $k === $wert ? ' selected' : '') . '>' . vw_h($t) . '</option>';
        return '<select name="' . vw_h($name) . '" id="' . vw_h(str_replace(['[', ']'], '_', $name)) . '">' . $o . '</select>';
    };
    $leist = '';
    foreach (PA_LEISTUNGEN as $k => $name) $leist .= '<div><label for="leistung_' . $k . '_">' . vw_h($name) . '</label>' . $sel('leistung[' . $k . ']', PA_LEISTUNG_WERTE, (string) ($p['leistungen'][$k] ?? 'unklar')) . '</div>';
    $regionen = '';
    foreach (array_keys(PA_REGIONEN) as $r) $regionen .= pa_region_feld($r, $p['netto'][$r] ?? '');
    $s = $p['seiten'] ?? [];
    return ($fehler ? '<div class="err"><b>Nicht gespeichert:</b><ul><li>' . implode('</li><li>', array_map('vw_h', $fehler)) . '</li></ul></div>' : '')
        . '<div class="k"><h1>' . ($neu ? 'Neues Produkt' : 'Produkt bearbeiten: ' . vw_h($p['name'])) . '</h1>'
        . '<p class="m">Entwurf ' . vw_h($v['bezeichnung']) . ' (#' . (int) $v['id'] . ') · Änderungen gelten erst nach Freigabe und Übernahme ins Repository. '
        . 'Alles hier ist <b>öffentlich gedacht</b>: keine Kosten, Einkaufspreise, Margen oder Partnernamen eintragen (dafür: Kalkulation).</p>'
        . '<form method="post" action="preise.php?v=' . (int) $v['id'] . '">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="produkt"><input type="hidden" name="neu" value="' . ($neu ? '1' : '0') . '">'
        . '<div class="zwei"><div><label for="id">Kennung</label><input id="id" name="id" value="' . vw_h($p['id']) . '"' . ($neu ? ' required pattern="[a-z][a-z0-9_]{1,39}" placeholder="z. B. digitaldruckfolie_m2"' : ' readonly') . '></div>'
        . '<div><label for="name">Name auf der Website</label><input id="name" name="name" required maxlength="80" value="' . vw_h($p['name']) . '"></div>'
        . '<div><label for="status">Status</label>' . $sel('status', ['aktiv' => 'aktiv (öffentlicher Preis)', 'archiviert' => 'archivieren (nicht mehr anbieten)'], (string) $p['status']) . '</div>'
        . '<div><label for="preisart">Preisart</label>' . $sel('preisart', PA_PREISARTEN, (string) $p['preisart']) . '</div>'
        . '<div><label for="einheit">Einheit</label>' . $sel('einheit', $einheiten, (string) $p['einheit']) . '</div>'
        . '<div><label for="regional">Regionen</label>' . $sel('regional', ['1' => 'regionale Preise', '0' => 'überall gleich'], !empty($p['regional']) ? '1' : '0') . '</div></div>'
        . '<h3>Preis überall gleich</h3><div class="zwei"><div><label for="alle">Netto, ganze Euro (nur bei „überall gleich“)</label><input id="alle" name="alle" inputmode="numeric" value="' . vw_h(empty($p['regional']) && !empty($p['netto']['alle']) ? (string) $p['netto']['alle'] : '') . '"></div></div>'
        . '<h3>Regionale Preise (nur bei „regionale Preise“)</h3>' . $regionen
        . '<p class="m">Heute rechnet die Website „Brandenburg wie Berlin“ und „Hamburg wie NRW“. Ein eigener Preis dort ist als Entwurf möglich, die Übernahme auf die Website braucht aber zuerst eine Erweiterung der Generatoren.</p>'
        . '<h3>Mindestbestellung</h3><div class="zwei"><div><label for="mm">Mindestmenge (Stück, optional)</label><input id="mm" name="mindestmenge" inputmode="numeric" value="' . vw_h((string) ($p['mindestmenge'] ?? '')) . '"></div>'
        . '<div><label for="ma">Mindestauftrag (netto, ganze Euro, optional)</label><input id="ma" name="mindestauftrag" inputmode="numeric" value="' . vw_h((string) ($p['mindestauftrag'] ?? '')) . '"></div></div>'
        . '<h3>Im Preis enthalten?</h3><div class="zwei">' . $leist . '</div>'
        . '<h3>Spezifikation</h3><label for="spez">Maße, Material, Ausführung, Bedingungen (öffentlich, max. 1.500 Zeichen)</label><textarea id="spez" name="spezifikation" maxlength="1500">' . vw_h((string) $p['spezifikation']) . '</textarea>'
        . '<h3>Seiten mit diesem Preis</h3><div class="zwei"><div><label for="sb">Seite Berlin (oder „überall“ bei gleichen Preisen)</label><input id="sb" name="seite_berlin" value="' . vw_h((string) ($s['alle'] ?? $s['berlin'] ?? '')) . '" placeholder="z. B. schilder-berlin.html"></div>'
        . '<div><label for="sn">Seite NRW (optional)</label><input id="sn" name="seite_nrw" value="' . vw_h(isset($s['alle']) ? '' : (string) ($s['nrw'] ?? '')) . '" placeholder="z. B. schilder-nrw.html"></div></div>'
        . '<p style="margin-top:14px"><button>Im Entwurf speichern</button> <a class="btn l" href="preise.php?v=' . (int) $v['id'] . '">Abbrechen</a></p></form></div>';
}

/** Vergleichstabelle Entwurf ↔ ausgelieferte Preisliste. */
function pa_vergleich_html(array $daten, ?array $liste, bool $nur_aenderungen): string
{
    $kopf = '<tr><th>Leistung</th><th>Änderung</th>';
    foreach (PA_REGIONEN as $r => $n) $kopf .= '<th class="r">' . vw_h($n) . ' bisher</th><th class="r">' . vw_h($n) . ' neu</th>';
    $kopf .= '</tr>';
    $zeilen = '';
    $art_text = ['neu' => 'neu', 'geaendert' => 'geändert', 'gleich' => 'unverändert', 'archivieren' => 'wird archiviert', 'archiviert' => 'archiviert (war nicht in der Liste)', 'fehlt' => 'fehlt im Entwurf'];
    $n = 0;
    foreach (pa_vergleich($daten, $liste) as $z) {
        if ($nur_aenderungen && $z['art'] === 'gleich') continue;
        $n++;
        $t = '<tr><td>' . vw_h($z['name']) . '<br><span class="m">' . vw_h($z['id']) . '</span></td><td><span class="tag ' . (in_array($z['art'], ['geaendert', 'neu'], true) ? 'w' : ($z['art'] === 'gleich' ? 'g' : 'r')) . '">' . vw_h($art_text[$z['art']] ?? $z['art']) . '</span>'
           . ($z['felder'] ? '<br><span class="m">' . vw_h(implode(', ', $z['felder'])) . ' geändert</span>' : '') . '</td>';
        foreach (array_keys(PA_REGIONEN) as $r) {
            $t .= pa_zelle($z['alt'][$r]);
            $t .= in_array($z['art'], ['archivieren', 'archiviert', 'fehlt'], true) ? '<td class="r">–</td>' : pa_zelle($z['neu'][$r], $z['alt'][$r], true);
        }
        $zeilen .= $t . '</tr>';
    }
    if ($n === 0) return '<p class="m">Keine Änderung gegenüber der ausgelieferten Preisliste.</p>';
    return '<p class="m vgl-tipp">Am Handy seitlich wischen – die Spalte „Leistung“ bleibt stehen.</p><div class="tw"><table class="vgl">' . $kopf . $zeilen . '</table></div>';
}

// ─── Aktionen (nur POST mit CSRF) ────────────────────────────────────────
if (vw_post()) {
    $akt = vw_feld($_POST, 'aktion', 30);
    $vid = (int) ($_GET['v'] ?? $_POST['v'] ?? 0);

    if ($akt === 'neu') {
        if (!$LISTE) { vw_meldung('tools/preise/preisliste.json ist nicht lesbar – kein Entwurf angelegt.', true); vw_weiter('preise.php'); }
        $id = pa_neu($db, pa_bezeichnung_vorschlag($db), 'preisliste', 'aus tools/preise/preisliste.json, Version ' . (string) ($LISTE['version'] ?? '?'), pa_aus_preisliste($LISTE));
        vw_meldung('Neuer Entwurf angelegt (aus der aktuellen Preisliste). Er ist nicht öffentlich.');
        vw_weiter('preise.php?v=' . $id);
    }

    if ($akt === 'import') {
        $json = '';
        if (!empty($_FILES['datei']['tmp_name']) && is_uploaded_file((string) $_FILES['datei']['tmp_name'])) {
            if ((int) ($_FILES['datei']['size'] ?? 0) > PA_IMPORT_MAX) { vw_meldung('Datei zu groß.', true); vw_weiter('preise.php'); }
            $json = (string) file_get_contents((string) $_FILES['datei']['tmp_name']);
        } else {
            $json = (string) ($_POST['json'] ?? '');
        }
        if (trim($json) === '') { vw_meldung('Bitte eine JSON-Datei wählen oder den Inhalt einfügen.', true); vw_weiter('preise.php'); }
        [$id, $f] = pa_import($db, $json, $EINHEITEN, 'Import');
        if ($id === null) { vw_meldung('Import abgelehnt: ' . implode(' · ', $f), true); vw_weiter('preise.php'); }
        vw_meldung('Import als Entwurf angelegt – nicht freigegeben, nicht öffentlich.');
        vw_weiter('preise.php?v=' . $id);
    }

    $v = $vid > 0 ? pa_version_holen($db, $vid) : null;
    if (!$v) { vw_meldung('Version nicht gefunden.', true); vw_weiter('preise.php'); }

    if (in_array($akt, ['bezeichnung', 'produkt', 'freigeben', 'verwerfen'], true) && $v['status'] !== 'entwurf') {
        vw_meldung('Nur Entwürfe lassen sich ändern. Für Änderungen an einer freigegebenen Version bitte „Als neuen Entwurf übernehmen“.', true);
        vw_weiter('preise.php?v=' . $vid);
    }

    if ($akt === 'bezeichnung') {
        $b = vw_feld($_POST, 'bezeichnung', 20);
        if (!pa_bezeichnung_ok($b)) { vw_meldung('Bezeichnung bitte im Format JJJJ-MM-Vn (z. B. 2027-01-V1).', true); vw_weiter('preise.php?v=' . $vid); }
        $db->prepare("UPDATE version SET bezeichnung = ?, geaendert = ? WHERE id = ? AND status = 'entwurf'")->execute([$b, time(), $vid]);
        pa_verlauf($db, $vid, 'geaendert', 'Bezeichnung: ' . $b);
        vw_meldung('Bezeichnung gespeichert.');
        vw_weiter('preise.php?v=' . $vid);
    }

    if ($akt === 'produkt') {
        $neu = ($_POST['neu'] ?? '') === '1';
        $regional = ($_POST['regional'] ?? '1') === '1';
        $netto = [];
        if ($regional) {
            foreach (array_keys(PA_REGIONEN) as $r) {
                $modus = (string) (vw_arr($_POST['modus'] ?? null)[$r] ?? 'eigen');
                $netto[$r] = ($modus !== 'eigen' && in_array(substr($modus, 4), PA_WIE_ERLAUBT[$r], true)) ? $modus : vw_feld(vw_arr($_POST['wert'] ?? null), $r, 12);
            }
        } else {
            $netto['alle'] = vw_feld($_POST, 'alle', 12);
        }
        $leist = [];
        foreach (array_keys(PA_LEISTUNGEN) as $k) $leist[$k] = vw_feld(vw_arr($_POST['leistung'] ?? null), $k, 20);
        $sb = vw_feld($_POST, 'seite_berlin', 120); $sn = vw_feld($_POST, 'seite_nrw', 120);
        $seiten = $sn === '' ? ($sb !== '' ? ($regional ? ['berlin' => $sb] : ['alle' => $sb]) : []) : ['berlin' => $sb, 'nrw' => $sn];
        $roh = ['id' => vw_feld($_POST, 'id', 40), 'name' => vw_feld($_POST, 'name', 80), 'status' => vw_feld($_POST, 'status', 20),
                'preisart' => vw_feld($_POST, 'preisart', 20), 'einheit' => vw_feld($_POST, 'einheit', 20), 'regional' => $regional, 'netto' => $netto,
                'mindestmenge' => vw_feld($_POST, 'mindestmenge', 8), 'mindestauftrag' => vw_feld($_POST, 'mindestauftrag', 12),
                'spezifikation' => vw_feld($_POST, 'spezifikation', 1500), 'leistungen' => $leist, 'seiten' => $seiten];
        [$p, $f] = pa_produkt_pruefen($roh, $EINHEITEN);
        foreach ($p['seiten'] as $seite) if (!is_file($WURZEL . '/' . $seite)) $f[] = 'Seite „' . $seite . '“ gibt es nicht.';
        $daten = $v['daten_arr'];
        $pos = null;
        foreach ($daten['preise'] as $i => $q) if ($q['id'] === $p['id']) $pos = $i;
        if ($neu && $pos !== null) $f[] = 'Die Kennung „' . $p['id'] . '“ gibt es in diesem Entwurf schon.';
        if (!$neu && $pos === null) $f[] = 'Produkt nicht gefunden.';
        if ($f) {
            $p['netto'] = $netto;   // Eingaben wieder anzeigen
            vw_seite('Produkt', pa_produkt_formular($v, $p, $neu, $f, $EINHEITEN), $SEITE);
        }
        if ($neu) $daten['preise'][] = $p; else $daten['preise'][$pos] = $p;
        pa_daten_speichern($db, $vid, $daten);
        pa_verlauf($db, $vid, 'geaendert', ($neu ? 'Produkt neu: ' : 'Produkt geändert: ') . $p['id'] . ' (' . implode(', ', array_map(static fn($r, $w) => $r . ' ' . $w, array_keys(pa_aufloesen($p)), pa_aufloesen($p))) . ')');
        vw_meldung('„' . $p['name'] . '“ im Entwurf gespeichert.');
        vw_weiter('preise.php?v=' . $vid);
    }

    if ($akt === 'freigeben') {
        $notiz = vw_feld($_POST, 'notiz', 500);
        if (empty($_POST['bestaetigt']) || $notiz === '') { vw_meldung('Für die Freigabe bitte das Häkchen setzen und eine Notiz eintragen (z. B. „Preise 2027 freigegeben, Inhaber“).', true); vw_weiter('preise.php?v=' . $vid); }
        [, $f] = pa_daten_pruefen($v['daten_arr'], $EINHEITEN);
        if ($pl = pa_platzhalter($v['daten_arr'])) $f[] = 'Interne Platzhalter in Name/Spezifikation (' . implode(', ', $pl) . ') – bitte erst durch die echte Leistungsbeschreibung ersetzen.';
        $andere = $db->prepare("SELECT COUNT(*) FROM version WHERE bezeichnung = ? AND status IN ('freigegeben','ersetzt') AND id <> ?");
        $andere->execute([$v['bezeichnung'], $vid]);
        if ((int) $andere->fetchColumn() > 0 || (string) $v['bezeichnung'] === (string) ($LISTE['version'] ?? '')) $f[] = 'Die Bezeichnung ' . $v['bezeichnung'] . ' ist schon vergeben – bitte vorher ändern.';
        if ($f) { vw_meldung('Freigabe nicht möglich: ' . implode(' · ', array_slice($f, 0, 10)), true); vw_weiter('preise.php?v=' . $vid); }
        if (!pa_freigeben($db, $vid, $notiz)) { vw_meldung('Freigabe fehlgeschlagen.', true); vw_weiter('preise.php?v=' . $vid); }
        vw_meldung('Version ' . $v['bezeichnung'] . ' freigegeben. Nächster Schritt: Export herunterladen und im Repository mit tools/preise/aus_freigabe.py übernehmen.');
        vw_weiter('preise.php?v=' . $vid);
    }

    if ($akt === 'verwerfen') {
        if (empty($_POST['bestaetigt'])) { vw_meldung('Zum Verwerfen bitte das Häkchen setzen.', true); vw_weiter('preise.php?v=' . $vid); }
        $db->prepare("UPDATE version SET status = 'verworfen', geaendert = ? WHERE id = ? AND status = 'entwurf'")->execute([time(), $vid]);
        pa_verlauf($db, $vid, 'verworfen', vw_feld($_POST, 'notiz', 300));
        vw_meldung('Entwurf verworfen (bleibt im Verlauf sichtbar).');
        vw_weiter('preise.php');
    }

    if ($akt === 'export') {
        $x = pa_export($v);
        if (!$x) { vw_meldung('Export nur für die aktuell freigegebene Version. Ersetzte (archivierte) Versionen und Entwürfe lassen sich nicht als aktiv exportieren.', true); vw_weiter('preise.php?v=' . $vid); }
        pa_verlauf($db, $vid, 'exportiert', 'Prüfsumme ' . substr($x['pruefsumme'], 0, 16));
        vw_json_download('preisfreigabe-' . $v['bezeichnung'] . '.json', $x);
    }

    if ($akt === 'rollback') {
        if ($v['status'] === 'entwurf') { vw_meldung('Das ist schon ein Entwurf.', true); vw_weiter('preise.php?v=' . $vid); }
        $daten = $v['daten_arr'];
        $daten['basis_version'] = (string) ($LISTE['version'] ?? $daten['basis_version'] ?? '');
        $art = in_array($v['status'], ['freigegeben', 'ersetzt'], true) ? 'rollback' : 'kopie';
        $id = pa_neu($db, pa_bezeichnung_vorschlag($db), $art, ($art === 'rollback' ? 'Rücknahme auf Version ' : 'Kopie von Version ') . $v['bezeichnung'] . ' (#' . $vid . ')', $daten, (bool) $v['intern'], $vid);
        vw_meldung('Neuer Entwurf aus Version ' . $v['bezeichnung'] . ' angelegt. Er wird erst nach einer neuen Freigabe gültig.');
        vw_weiter('preise.php?v=' . $id);
    }

    vw_meldung('Unbekannte Aktion.', true);
    vw_weiter('preise.php');
}

// ─── Verlauf ─────────────────────────────────────────────────────────────
if (($_GET['ansicht'] ?? '') === 'verlauf') {
    $z = '';
    foreach ($db->query('SELECT l.*, v.bezeichnung FROM verlauf l LEFT JOIN version v ON v.id = l.version_id ORDER BY l.id DESC LIMIT 500') as $r)
        $z .= '<tr><td>' . vw_datum_text((int) $r['zeit'], true) . '</td><td>' . ($r['version_id'] ? '<a href="preise.php?v=' . (int) $r['version_id'] . '">' . vw_h($r['bezeichnung'] ?? ('#' . $r['version_id'])) . '</a>' : '–') . '</td><td>' . vw_h($r['aktion']) . '</td><td>' . vw_h($r['text']) . '</td></tr>';
    vw_seite('Preisverlauf', '<p><a href="preise.php">← Preise</a></p><div class="k"><h1>Verlauf der Preisverwaltung</h1><div class="tw"><table><tr><th>Zeit</th><th>Version</th><th>Aktion</th><th>Details</th></tr>'
        . ($z ?: '<tr><td colspan="4" class="m">Noch keine Einträge.</td></tr>') . '</table></div></div>', $SEITE);
}

// ─── Version ansehen / bearbeiten ────────────────────────────────────────
if (isset($_GET['v'])) {
    $v = pa_version_holen($db, (int) $_GET['v']);
    if (!$v) vw_seite('Nicht gefunden', '<div class="err">Version nicht gefunden.</div><p><a class="btn l" href="preise.php">← Preise</a></p>', $SEITE);
    $d = $v['daten_arr'];
    $entwurf = $v['status'] === 'entwurf';

    if ($entwurf && (isset($_GET['p']) || isset($_GET['neu']))) {
        $p = null;
        if (isset($_GET['p'])) foreach ($d['preise'] as $q) if ($q['id'] === (string) $_GET['p']) $p = $q;
        if (isset($_GET['neu'])) $p = ['id' => '', 'name' => '', 'status' => 'aktiv', 'preisart' => 'ab', 'einheit' => 'pauschal', 'regional' => true,
                                       'netto' => ['nrw' => 'wie:berlin', 'brandenburg' => 'wie:berlin', 'hamburg' => 'wie:nrw'], 'mindestmenge' => null, 'mindestauftrag' => null,
                                       'spezifikation' => '', 'leistungen' => pa_leistungen_leer(), 'seiten' => []];
        if (!$p) vw_seite('Nicht gefunden', '<div class="err">Produkt nicht gefunden.</div>', $SEITE);
        vw_seite('Produkt', '<p><a href="preise.php?v=' . (int) $v['id'] . '">← Entwurf ' . vw_h($v['bezeichnung']) . '</a></p>' . pa_produkt_formular($v, $p, isset($_GET['neu']), [], $EINHEITEN), $SEITE);
    }

    $aktiv = ''; $archiviert = '';
    foreach ($d['preise'] as $p) {
        $w = pa_aufloesen($p);
        $z = '<tr><td><b>' . vw_h($p['name']) . '</b><br><span class="m">' . vw_h($p['id']) . ' · ' . vw_h(PA_PREISARTEN[$p['preisart']] ?? $p['preisart']) . ' · ' . vw_h($EINHEITEN[$p['einheit']] ?? $p['einheit']) . '</span></td>';
        foreach (array_keys(PA_REGIONEN) as $r) {
            $roh = $p['netto'][$r] ?? null;
            $z .= '<td class="r">' . pa_eur($w[$r] ?: null) . (is_string($roh) && str_starts_with($roh, 'wie:') ? '<br><span class="m">wie ' . vw_h(PA_REGIONEN[substr($roh, 4)] ?? '') . '</span>' : (empty($p['regional']) ? '<br><span class="m">überall</span>' : '')) . '</td>';
        }
        $z .= '<td><span class="m">' . vw_h(pa_leistung_text($p['leistungen']))
            . ($p['mindestmenge'] ? '<br>Mindestmenge ' . (int) $p['mindestmenge'] : '') . ($p['mindestauftrag'] ? '<br>Mindestauftrag ' . pa_eur((int) $p['mindestauftrag']) . ' netto' : '')
            . ($p['spezifikation'] !== '' ? '<br>' . vw_h(mb_substr($p['spezifikation'], 0, 160)) : '') . '</span></td>'
            . '<td>' . ($entwurf ? '<a href="preise.php?v=' . (int) $v['id'] . '&amp;p=' . vw_h(rawurlencode($p['id'])) . '">Bearbeiten</a>' : '') . '</td></tr>';
        if ($p['status'] === 'aktiv') $aktiv .= $z; else $archiviert .= $z;
    }
    $kopf = '<tr><th>Leistung</th>' . implode('', array_map(static fn($n) => '<th class="r">' . vw_h($n) . '</th>', PA_REGIONEN)) . '<th>Umfang</th><th></th></tr>';
    $gruppen = pa_hinweise_gruppen($d, $LISTE);
    $verlauf = '';
    $st = $db->prepare('SELECT * FROM verlauf WHERE version_id = ? ORDER BY id DESC LIMIT 50'); $st->execute([(int) $v['id']]);
    foreach ($st->fetchAll() as $r) $verlauf .= '<tr><td>' . vw_datum_text((int) $r['zeit'], true) . '</td><td>' . vw_h($r['aktion']) . '</td><td>' . vw_h($r['text']) . '</td></tr>';

    $aktionen = '';
    if ($entwurf) {
        $aktionen = '<div class="k"><h2>Freigabe (nur Inhaber)</h2><p class="m">Mit der Freigabe wird diese Version zur gültigen Preisversion der Verwaltung; die bisher freigegebene gilt dann als ersetzt. '
            . 'Auf der Website ändert sich dadurch noch nichts – erst nach Export, Übernahme ins Repository, Pipeline und Bereitstellen.</p>'
            . '<form method="post" action="preise.php?v=' . (int) $v['id'] . '">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="freigeben">'
            . '<p><label for="fn">Notiz zur Freigabe (Pflicht, bleibt intern)</label><input id="fn" name="notiz" maxlength="500" required placeholder="z. B. Preise Januar 2027 freigegeben – Inhaber"></p>'
            . '<p><label style="color:inherit"><input type="checkbox" name="bestaetigt" value="1" required> Ich habe die Vorschau und die Hinweise geprüft und gebe diese Preise als Inhaber frei.</label></p>'
            . '<button>Version freigeben</button></form></div>'
            . '<div class="k"><h2>Entwurf verwerfen</h2><form method="post" action="preise.php?v=' . (int) $v['id'] . '">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="verwerfen">'
            . '<p><input name="notiz" maxlength="300" placeholder="Grund (optional)"></p><p><label style="color:inherit"><input type="checkbox" name="bestaetigt" value="1" required> Entwurf verwerfen (bleibt im Verlauf)</label></p><button class="r">Verwerfen</button></form></div>';
    } elseif ($v['status'] === 'freigegeben') {
        $aktionen = '<div class="k"><h2>Export für die Website</h2><p class="m">Lädt diese freigegebene Version als JSON herunter (ohne Freigabenotiz). Übernahme im Repository:</p>'
            . '<pre style="white-space:pre-wrap;background:var(--bg);padding:10px;border-radius:8px;font-size:13px">python3.13 tools/preise/aus_freigabe.py ~/Downloads/preisfreigabe-' . vw_h($v['bezeichnung']) . ".json\npython3.13 tools/preise/aus_freigabe.py ~/Downloads/preisfreigabe-" . vw_h($v['bezeichnung']) . '.json --schreiben</pre>'
            . '<p class="m">Zuerst ohne <code>--schreiben</code> (zeigt nur den Unterschied). Danach Seiten/Generatoren und die Preistabelle in CLAUDE.md anpassen, Pipeline und Prüfer laufen lassen, committen – der Inhaber stellt in Hostinger bereit. '
            . 'Die Datei nicht ins Repository legen.</p>'
            . '<form method="post" action="preise.php?v=' . (int) $v['id'] . '">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="export"><button>Export herunterladen (JSON)</button></form></div>';
    }
    if (!$entwurf) {
        $aktionen .= '<div class="k"><h2>' . (in_array($v['status'], ['freigegeben', 'ersetzt'], true) ? 'Rücknahme / neue Fassung' : 'Wieder aufnehmen') . '</h2>'
            . '<p class="m">' . ($v['status'] === 'ersetzt' ? 'Diese Version ist ersetzt (archiviert) und kann nicht als aktiv exportiert werden. ' : '')
            . 'Legt einen <b>neuen Entwurf</b> mit genau diesen Preisen an. Er braucht eine neue Freigabe.</p>'
            . '<form method="post" action="preise.php?v=' . (int) $v['id'] . '">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="rollback"><button class="l">Als neuen Entwurf übernehmen</button></form></div>';
    }

    vw_seite('Preisversion ' . $v['bezeichnung'], '<p><a href="preise.php">← Preise</a></p>'
        . ($v['intern'] ? '<div class="err"><b>Interner Vorschlag – nicht freigegeben, nicht öffentlich.</b> Diese Werte dürfen erst nach ausdrücklicher Freigabe des Inhabers auf die Website.</div>' : '')
        . '<div class="k"><h1>Preisversion ' . vw_h($v['bezeichnung']) . ' ' . pa_status_tag($v['status']) . '</h1>'
        . '<p class="m">#' . (int) $v['id'] . ' · Herkunft: ' . vw_h($v['herkunft']) . ($v['herkunft_info'] !== '' ? ' (' . vw_h($v['herkunft_info']) . ')' : '') . ' · angelegt ' . vw_datum_text((int) $v['erstellt'], true)
        . ($v['freigegeben_am'] ? ' · freigegeben ' . vw_datum_text((int) $v['freigegeben_am'], true) . ($v['freigabe_notiz'] !== '' ? ' – „' . vw_h($v['freigabe_notiz']) . '“' : '') : '')
        . ($v['ersetzt_am'] ? ' · ersetzt ' . vw_datum_text((int) $v['ersetzt_am'], true) : '') . ' · Basis: Preisliste ' . vw_h($d['basis_version'] ?? '–') . '</p>'
        . ($entwurf ? '<form method="post" action="preise.php?v=' . (int) $v['id'] . '" class="row" style="max-width:520px">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="bezeichnung"><div><label for="bz">Bezeichnung (JJJJ-MM-Vn)</label><input id="bz" name="bezeichnung" value="' . vw_h($v['bezeichnung']) . '" pattern="\d{4}-\d{2}-V\d{1,3}"></div><div class="schmal"><button class="l">Ändern</button></div></form>' : '')
        . '</div>'
        . ($gruppen ? '<div class="warn hw"><b>Hinweise vor der Freigabe</b> <span class="m">(' . count($gruppen) . ' Bereiche – alle vor der Freigabe lesen)</span>'
            . implode('', array_map(static fn($gr) => '<details class="hw-g"><summary>' . vw_h($gr['titel']) . ' <span class="hw-n">' . count($gr['punkte']) . '</span></summary>'
                . ($gr['text'] !== '' ? '<p class="hw-t">' . vw_h($gr['text']) . '</p>' : '') . '<ul><li>' . implode('</li><li>', array_map('vw_h', $gr['punkte'])) . '</li></ul></details>', $gruppen)) . '</div>' : '')
        . '<div class="k"><h2>Vorschau: Unterschied zur ausgelieferten Preisliste' . ($LISTE ? ' (' . vw_h($LISTE['version'] ?? '') . ')' : '') . '</h2>'
        . ($LISTE ? pa_vergleich_html($d, $LISTE, true) : '<div class="err">tools/preise/preisliste.json ist nicht lesbar.</div>') . '<p class="m">Brutto = netto × 1,19 (wie tools/seo/brutto.py).</p></div>'
        . '<div class="k"><h2>Aktive Preise in dieser Version</h2>' . ($entwurf ? '<p><a class="btn l" href="preise.php?v=' . (int) $v['id'] . '&amp;neu=1">+ Produkt hinzufügen</a></p>' : '')
        . '<div class="tw"><table>' . $kopf . ($aktiv ?: '<tr><td colspan="7" class="m">Keine aktiven Preise.</td></tr>') . '</table></div></div>'
        . ($archiviert !== '' ? '<div class="k"><h2>In dieser Version archiviert (nicht mehr angeboten)</h2><div class="tw"><table>' . $kopf . $archiviert . '</table></div></div>' : '')
        . $aktionen
        . '<div class="k"><h2>Verlauf dieser Version</h2><div class="tw"><table><tr><th>Zeit</th><th>Aktion</th><th>Details</th></tr>' . ($verlauf ?: '<tr><td colspan="3" class="m">–</td></tr>') . '</table></div></div>', $SEITE);
}

// ─── Übersicht ───────────────────────────────────────────────────────────
$aktuell = '';
$archiv = '';
if ($LISTE) {
    foreach ($LISTE['preise'] as $p) {
        $z = '<tr><td><b>' . vw_h($p['name']) . '</b><br><span class="m">' . vw_h($p['id']) . ' · ' . vw_h(PA_PREISARTEN[$p['preisart']] ?? $p['preisart']) . ' · ' . vw_h($EINHEITEN[$p['einheit']] ?? $p['einheit']) . '</span></td>';
        foreach (array_keys(PA_REGIONEN) as $r) $z .= pa_zelle(vw_listenpreis($LISTE, (string) $p['id'], $r));
        $z .= '<td class="m">' . vw_h(implode(', ', array_unique(array_values($p['seiten'] ?? [])))) . '</td></tr>';
        $aktuell .= $z;
    }
    foreach (($LISTE['archiv'] ?? []) as $a) {
        $n = $a['netto'] ?? [];
        $archiv .= '<tr><td>' . vw_h($a['id'] ?? '') . '</td><td class="r">' . (isset($n['alle']) ? pa_eur((int) $n['alle']) . ' überall' : pa_eur(isset($n['berlin']) ? (int) $n['berlin'] : null) . ' / ' . pa_eur(isset($n['nrw']) ? (int) $n['nrw'] : null)) . '</td><td>bis ' . vw_h($a['gueltig_bis'] ?? '') . '</td><td class="m">' . vw_h($a['quelle'] ?? '') . '</td></tr>';
    }
}
$versionen = '';
foreach ($db->query('SELECT * FROM version ORDER BY id DESC LIMIT 200') as $r)
    $versionen .= '<tr><td><a href="preise.php?v=' . (int) $r['id'] . '"><b>' . vw_h($r['bezeichnung']) . '</b></a>' . ($r['intern'] ? ' <span class="tag r">intern</span>' : '') . '<br><span class="m">#' . (int) $r['id'] . '</span></td><td>' . pa_status_tag((string) $r['status']) . '</td>'
        . '<td class="m">' . vw_h($r['herkunft']) . ($r['herkunft_info'] !== '' ? '<br>' . vw_h(mb_substr((string) $r['herkunft_info'], 0, 80)) : '') . '</td><td class="m">' . vw_datum_text((int) $r['erstellt'], true) . '</td><td class="m">' . vw_datum_text($r['freigegeben_am'] ? (int) $r['freigegeben_am'] : null, true) . '</td></tr>';
$kopf = '<tr><th>Leistung</th>' . implode('', array_map(static fn($n) => '<th class="r">' . vw_h($n) . '</th>', PA_REGIONEN)) . '<th>Seiten</th></tr>';

vw_seite('Preise', '<div class="k"><h1>Preisverwaltung</h1>'
    . '<p class="m">Die Website zeigt nur Preise aus <code>tools/preise/preisliste.json</code>. Diese Seite ändert sie nicht: Entwürfe und Freigaben liegen in der Verwaltung; '
    . 'veröffentlicht wird über Export → <code>tools/preise/aus_freigabe.py</code> im Repository → Pipeline → Commit → „Bereitstellen“ in Hostinger. Kosten und Margen gehören in die <a href="kalkulation.php">Kalkulation</a>.</p>'
    . '<div class="row" style="margin-top:10px"><form method="post" class="schmal">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="neu"><button>Neuer Entwurf aus der aktuellen Preisliste</button></form>'
    . '<a class="btn l schmal" href="preise.php?ansicht=verlauf">Verlauf</a></div></div>'
    . '<div class="k"><h2>Entwürfe und Versionen</h2><div class="tw"><table><tr><th>Version</th><th>Status</th><th>Herkunft</th><th>Angelegt</th><th>Freigegeben</th></tr>'
    . ($versionen ?: '<tr><td colspan="5" class="m">Noch keine Entwürfe.</td></tr>') . '</table></div></div>'
    . '<div class="k"><h2>Aktuelle öffentliche Preise' . ($LISTE ? ' · Preisliste ' . vw_h($LISTE['version'] ?? '') . ', Stand ' . vw_h($LISTE['stand'] ?? '') : '') . '</h2>'
    . ($LISTE ? '<p class="m">Netto, darunter brutto (× 1,19). Brandenburg/Potsdam wie Berlin, Hamburg wie NRW – so rechnet die Website heute.</p><div class="tw"><table>' . $kopf . $aktuell . '</table></div>' : '<div class="err">tools/preise/preisliste.json ist nicht lesbar.</div>') . '</div>'
    . '<div class="k"><h2>Archivierte Preise (nicht mehr gültig)</h2><p class="m">Früher veröffentlichte, inzwischen ersetzte Werte – nur zur Nachvollziehbarkeit, nie als aktive Preise verwenden.</p><div class="tw"><table><tr><th>Kennung</th><th class="r">Berlin / NRW</th><th>Gültig</th><th>Quelle</th></tr>'
    . ($archiv ?: '<tr><td colspan="4" class="m">Keine.</td></tr>') . '</table></div></div>'
    . '<div class="k"><h2>Entwurf importieren (JSON)</h2><p class="m">Formate <code>' . PA_SCHEMA_ENTWURF . '</code> (z. B. interne Preis-Matrix) oder <code>' . PA_SCHEMA_EXPORT . '</code> (früherer Export). Ein Import wird <b>immer als Entwurf</b> angelegt und ist nicht öffentlich.</p>'
    . '<form method="post" enctype="multipart/form-data">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="import">'
    . '<p><label for="datei">Datei (max. ' . intdiv(PA_IMPORT_MAX, 1024) . ' KB)</label><input id="datei" type="file" name="datei" accept="application/json,.json"></p>'
    . '<p><label for="json">… oder Inhalt einfügen</label><textarea id="json" name="json" rows="4" spellcheck="false"></textarea></p><button class="l">Als Entwurf importieren</button></form></div>', $SEITE);
