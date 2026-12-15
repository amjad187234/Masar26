<?php
/**
 * Private Projektkalkulation – Masar Werbeagentur
 * Aufruf nach der Anmeldung in /admin/anfragen.php:  /admin/kalkulation.php
 *
 * Verkaufspreis netto = Kosten gesamt / (1 − Zielmarge); Zielmarge und Warnschwelle aus der privaten kontakt-config.php (Zielmarge hier änderbar).
 * VERTRAULICH: Kosten und Margen liegen nur in data/kalkulation.sqlite und erscheinen nur hier (angemeldet, no-store).
 * Öffentliche Preise werden NICHT geändert – der Listenpreis wird nur zum Vergleich gelesen (tools/preise/preisliste.json).
 */

declare(strict_types=1);

require_once dirname(__DIR__) . '/inc/projekt.php';

vw_start();
$SEITE = 'kalkulation.php';
$kdb = vw_kalk_db();
if (!$kdb) vw_seite('Fehler', '<div class="err">Die Kalkulations-Datenbank ist nicht verfügbar (PDO SQLite fehlt oder der Ordner data/ ist nicht beschreibbar).</div>', $SEITE);
$LISTE = vw_preisliste();
$ZIEL = vw_ziel_marge_bp();
$WARN = vw_warnschwelle_bp();
const PA_REGIONEN_K = ['berlin' => 'Berlin', 'brandenburg' => 'Brandenburg/Potsdam', 'nrw' => 'NRW', 'hamburg' => 'Hamburg'];

/** Formularwerte → [Kopf (titel, anfrage, produkt, region, notiz), Eingabe, Fehler]. */
function kv_formular_lesen(array $post, int $ziel, ?array $liste): array
{
    $kopf = ['titel' => vw_feld($post, 'titel', 120), 'anfrage' => vw_feld($post, 'anfrage', 30), 'produkt' => vw_feld($post, 'produkt', 40),
             'region' => vw_feld($post, 'region', 20), 'notiz' => vw_feld($post, 'notiz', 3000)];
    $posten = [];
    foreach (array_keys(KALK_POSTEN) as $k) $posten[$k] = vw_feld(vw_arr($post['posten'] ?? null), $k, 20);
    $e = kalk_eingabe(['posten' => $posten, 'risiko_art' => vw_feld($post, 'risiko_art', 10), 'risiko' => vw_feld($post, 'risiko', 20),
                       'marge' => vw_feld($post, 'marge', 10), 'menge' => vw_feld($post, 'menge', 12), 'angebot' => vw_feld($post, 'angebot', 20)], $ziel);
    $f = $e['fehler'];
    if ($kopf['titel'] === '') $f[] = 'Bitte einen Titel eintragen (z. B. „Leuchtbuchstaben Café, 6 Stück“).';
    if (!isset(PA_REGIONEN_K[$kopf['region']])) $kopf['region'] = 'berlin';
    $ids = array_map(static fn($p) => (string) $p['id'], $liste['preise'] ?? []);
    if ($kopf['produkt'] !== '' && !in_array($kopf['produkt'], $ids, true)) { $f[] = 'Produkt unbekannt.'; $kopf['produkt'] = ''; }
    return [$kopf, $e, $f];
}

function kv_listen_info(?array $liste, string $produkt, string $region): array
{
    if ($produkt === '' || !$liste) return [null, 'ab', ''];
    foreach ($liste['preise'] as $p) if ((string) $p['id'] === $produkt) {
        $einheit = (string) ($liste['einheiten'][$p['einheit']]['text'] ?? '');
        return [vw_listenpreis($liste, $produkt, $region), (string) $p['preisart'], $einheit];
    }
    return [null, 'ab', ''];
}

/** Ergebnis-Block (privat). */
function kv_ergebnis_html(array $r, ?int $listen, string $preisart, string $einheit, int $menge_milli): string
{
    $z = '';
    foreach (KALK_POSTEN as $k => $t) $z .= '<tr><td>' . vw_h($t) . '</td><td class="r">' . ($r['posten'][$k] === null ? '<span class="m">nicht erfasst</span>' : kalk_euro((int) $r['posten'][$k])) . '</td></tr>';
    $z .= '<tr><td>Zwischensumme</td><td class="r">' . kalk_euro($r['zwischensumme_cent']) . '</td></tr>'
        . '<tr><td>Risikozuschlag</td><td class="r">' . kalk_euro($r['risiko_cent']) . '</td></tr>'
        . '<tr class="summe"><td>Kosten gesamt (netto)</td><td class="r">' . kalk_euro($r['kosten_cent']) . '</td></tr>'
        . '<tr><td>Zielmarge</td><td class="r">' . kalk_prozent_text($r['marge_bp']) . ($r['aufschlag_bp'] !== null ? ' <span class="m">(= ' . kalk_prozent_text($r['aufschlag_bp']) . ' Aufschlag)</span>' : '') . '</td></tr>'
        . '<tr class="summe"><td>Verkaufspreis netto = Kosten / (1 − Marge)</td><td class="r">' . kalk_euro($r['verkauf_netto_cent']) . '</td></tr>'
        . '<tr><td>19 % MwSt.</td><td class="r">' . kalk_euro($r['mwst_cent']) . '</td></tr>'
        . '<tr><td>Verkaufspreis brutto</td><td class="r">' . kalk_euro($r['verkauf_brutto_cent']) . '</td></tr>'
        . '<tr><td>Marge (Betrag)</td><td class="r">' . kalk_euro($r['marge_cent']) . '</td></tr>'
        . '<tr><td>Glatter Preis (auf volle Euro aufgerundet)</td><td class="r">' . kalk_euro($r['glatt_netto_cent'], false) . ' netto</td></tr>';
    if ($r['listen_cent'] !== null) {
        $menge = rtrim(rtrim(number_format($menge_milli / 1000, 3, ',', '.'), '0'), ',');
        $z .= '<tr><td>Öffentlicher Listenpreis (' . vw_h($preisart === 'ab' ? '„ab“, ' : '') . pa_eur_k($listen) . ($einheit !== '' ? ' ' . vw_h($einheit) : '') . ' × ' . vw_h($menge) . ')</td><td class="r">' . kalk_euro($r['listen_cent']) . '</td></tr>'
            . '<tr><td>Marge beim Listenpreis</td><td class="r ' . ($r['listen_marge_bp'] !== null && $r['listen_marge_bp'] < $r['marge_bp'] ? 'neg' : 'pos') . '">' . ($r['listen_marge_bp'] === null ? '–' : kalk_prozent_text($r['listen_marge_bp'])) . '</td></tr>';
    }
    if ($r['angebot_cent'] !== null) {
        $z .= '<tr><td>Geplanter Angebotspreis netto</td><td class="r">' . kalk_euro((int) $r['angebot_cent']) . '</td></tr>'
            . '<tr><td>Marge beim Angebotspreis</td><td class="r ' . ($r['angebot_marge_bp'] !== null && $r['angebot_marge_bp'] < $r['marge_bp'] ? 'neg' : 'pos') . '">' . ($r['angebot_marge_bp'] === null ? '–' : kalk_prozent_text($r['angebot_marge_bp'])) . '</td></tr>';
    }
    return '<div class="k"><h2>Ergebnis (vertraulich)</h2>'
        . ($r['warnungen'] ? '<div class="warn"><b>Hinweise</b><ul><li>' . implode('</li><li>', array_map('vw_h', $r['warnungen'])) . '</li></ul></div>' : '<div class="ok">Keine Warnungen.</div>')
        . '<div class="tw"><table>' . $z . '</table></div><p class="m">Der öffentliche Preis wird hier nicht geändert. Preisänderungen nur über <a href="preise.php">Preise</a> (Entwurf → Freigabe).</p></div>';
}

function pa_eur_k(?int $v): string
{
    return $v === null ? '–' : number_format($v, 0, ',', '.') . ' €';
}

/** Eingabeformular. */
function kv_formular(array $kopf, array $e, ?int $id, ?array $liste, int $ziel): string
{
    $posten = '';
    foreach (KALK_POSTEN as $k => $t) $posten .= '<div><label for="p_' . $k . '">' . vw_h($t) . ' (netto)</label><input id="p_' . $k . '" name="posten[' . $k . ']" inputmode="decimal" value="' . vw_h(kalk_feldwert($e['posten'][$k] ?? null)) . '" placeholder="leer = nicht erfasst"></div>';
    $popt = '<option value="">– kein Vergleich –</option>';
    foreach (($liste['preise'] ?? []) as $p) $popt .= '<option value="' . vw_h($p['id']) . '"' . ($kopf['produkt'] === (string) $p['id'] ? ' selected' : '') . '>' . vw_h($p['name']) . '</option>';
    $ropt = ''; foreach (PA_REGIONEN_K as $k => $t) $ropt .= '<option value="' . $k . '"' . ($kopf['region'] === $k ? ' selected' : '') . '>' . vw_h($t) . '</option>';
    $risiko = $e['risiko_art'] === 'betrag' ? kalk_feldwert((int) $e['risiko']) : ((int) $e['risiko'] ? str_replace(' %', '', kalk_prozent_text((int) $e['risiko'])) : '');
    $menge = rtrim(rtrim(number_format(($e['menge_milli'] ?? 1000) / 1000, 3, ',', ''), '0'), ',');
    return '<div class="k"><h2>' . ($id ? 'Kalkulation #' . $id : 'Neue Kalkulation') . '</h2><form method="post" action="kalkulation.php' . ($id ? '?id=' . $id : '') . '">' . vw_csrf_feld()
        . '<input type="hidden" name="id" value="' . (int) $id . '">'
        . '<div class="zwei"><div><label for="ti">Titel</label><input id="ti" name="titel" maxlength="120" required value="' . vw_h($kopf['titel']) . '" placeholder="z. B. Leuchtbuchstaben Café, 6 Stück"></div>'
        . '<div><label for="an">Anfrage (optional)</label><input id="an" name="anfrage" maxlength="30" value="' . vw_h($kopf['anfrage']) . '" placeholder="ANF-' . date('Y') . '-0001"></div></div>'
        . '<h3>Kosten (netto, Euro – Dezimalkomma möglich)</h3><div class="zwei">' . $posten . '</div>'
        . '<h3>Risikozuschlag und Marge</h3><div class="zwei"><div><label for="ra">Risikozuschlag als</label><select id="ra" name="risiko_art"><option value="prozent"' . ($e['risiko_art'] !== 'betrag' ? ' selected' : '') . '>Prozent der Kosten</option><option value="betrag"' . ($e['risiko_art'] === 'betrag' ? ' selected' : '') . '>fester Betrag (€)</option></select></div>'
        . '<div><label for="rw">Risikozuschlag</label><input id="rw" name="risiko" inputmode="decimal" value="' . vw_h($risiko) . '" placeholder="z. B. 5 (%) oder 50,00 (€)"></div>'
        . '<div><label for="mg">Zielmarge in % (0–90, Standard ' . vw_h(kalk_prozent_text($ziel)) . ')</label><input id="mg" name="marge" inputmode="decimal" value="' . vw_h(str_replace(' %', '', kalk_prozent_text((int) $e['marge_bp']))) . '"></div>'
        . '<div><label for="ap">Geplanter Angebotspreis netto (optional)</label><input id="ap" name="angebot" inputmode="decimal" value="' . vw_h(kalk_feldwert($e['angebot_cent'] ?? null)) . '"></div></div>'
        . '<h3>Vergleich mit dem öffentlichen Listenpreis (nur lesen)</h3><div class="zwei"><div><label for="pr">Produkt</label><select id="pr" name="produkt">' . $popt . '</select></div>'
        . '<div><label for="rg">Region</label><select id="rg" name="region">' . $ropt . '</select></div>'
        . '<div><label for="me">Menge (z. B. Buchstaben, m²; Standard 1)</label><input id="me" name="menge" inputmode="decimal" value="' . vw_h($menge) . '"></div></div>'
        . '<p><label for="nz">Notiz (intern)</label><textarea id="nz" name="notiz" maxlength="3000">' . vw_h($kopf['notiz']) . '</textarea></p>'
        . '<p class="m">Bitte keine Namen, Telefonnummern oder E-Mail-Adressen in Titel und Notiz – für den Bezug zum Kunden reicht die Anfragenummer.</p>'
        . '<p><button name="aktion" value="berechnen" class="l">Berechnen (ohne Speichern)</button> <button name="aktion" value="speichern">Speichern</button></p></form></div>';
}

$KOPF_LEER = ['titel' => '', 'anfrage' => '', 'produkt' => '', 'region' => 'berlin', 'notiz' => ''];

// ─── Aktionen ────────────────────────────────────────────────────────────
if (vw_post()) {
    $akt = vw_feld($_POST, 'aktion', 20);
    $id = (int) ($_POST['id'] ?? 0);

    if ($akt === 'ziel') {
        [$bp, $f] = kalk_prozent(vw_feld($_POST, 'ziel', 10), KALK_MARGE_MAX_BP);
        if ($f !== null || $bp === null) { vw_meldung('Zielmarge: ' . ($f ?? 'bitte einen Wert eintragen.'), true); vw_weiter('kalkulation.php'); }
        $kdb->prepare("INSERT INTO einstellung (k, v) VALUES ('ziel_marge_bp', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v")->execute([(string) $bp]);
        vw_meldung('Zielmarge auf ' . kalk_prozent_text($bp) . ' gesetzt (gilt für neue Kalkulationen und die Warnungen).');
        vw_weiter('kalkulation.php');
    }

    if ($akt === 'archivieren' || $akt === 'wiederherstellen') {
        $kdb->prepare('UPDATE kalkulation SET archiviert = ?, geaendert = ? WHERE id = ?')->execute([$akt === 'archivieren' ? 1 : 0, time(), $id]);
        vw_meldung($akt === 'archivieren' ? 'Kalkulation archiviert.' : 'Kalkulation wiederhergestellt.');
        vw_weiter('kalkulation.php' . ($akt === 'wiederherstellen' ? '?id=' . $id : ''));
    }

    if ($akt === 'berechnen' || $akt === 'speichern') {
        [$kopf, $e, $f] = kv_formular_lesen($_POST, $ZIEL, $LISTE);
        $anfrage_id = null;
        if ($kopf['anfrage'] !== '') {
            $adb = anf_db();
            $a = $adb ? prj_anfrage($adb, $kopf['anfrage']) : null;
            if (!$a) $f[] = 'Anfrage ' . $kopf['anfrage'] . ' nicht gefunden.'; else { $anfrage_id = (int) $a['id']; $kopf['anfrage'] = (string) $a['nr']; }
        }
        [$listen, $preisart, $einheit] = kv_listen_info($LISTE, $kopf['produkt'], $kopf['region']);
        $r = kalk_rechnen($e, $listen, $preisart, $ZIEL, $WARN);
        if ($akt === 'speichern' && !$f) {
            $jetzt = time();
            $json = json_encode(kalk_eingabe_speichern($e), JSON_UNESCAPED_UNICODE);
            if ($id > 0 && vw_kalk_holen($id)) {
                $kdb->prepare('UPDATE kalkulation SET titel = ?, anfrage_id = ?, produkt_id = ?, region = ?, eingabe = ?, kosten_cent = ?, verkauf_cent = ?, marge_bp = ?, notiz = ?, geaendert = ? WHERE id = ?')
                    ->execute([$kopf['titel'], $anfrage_id, $kopf['produkt'], $kopf['region'], $json, $r['kosten_cent'], $r['verkauf_netto_cent'], $r['marge_bp'], $kopf['notiz'], $jetzt, $id]);
            } else {
                $kdb->prepare('INSERT INTO kalkulation (titel, anfrage_id, produkt_id, region, eingabe, kosten_cent, verkauf_cent, marge_bp, notiz, archiviert, erstellt, geaendert) VALUES (?,?,?,?,?,?,?,?,?,0,?,?)')
                    ->execute([$kopf['titel'], $anfrage_id, $kopf['produkt'], $kopf['region'], $json, $r['kosten_cent'], $r['verkauf_netto_cent'], $r['marge_bp'], $kopf['notiz'], $jetzt, $jetzt]);
                $id = (int) $kdb->lastInsertId();
            }
            vw_meldung('Kalkulation gespeichert.');
            vw_weiter('kalkulation.php?id=' . $id);
        }
        vw_seite('Kalkulation', '<h1>' . ($id > 0 ? 'Kalkulation #' . $id : 'Neue Kalkulation') . '</h1><p><a href="kalkulation.php">← Kalkulationen</a></p>'
            . ($f ? '<div class="err"><b>' . ($akt === 'speichern' ? 'Nicht gespeichert' : 'Bitte prüfen') . ':</b><ul><li>' . implode('</li><li>', array_map('vw_h', $f)) . '</li></ul></div>' : '')
            . '<div class="grid"><div>' . kv_formular($kopf, $e, $id > 0 ? $id : null, $LISTE, $ZIEL) . '</div><div>' . kv_ergebnis_html($r, $listen, $preisart, $einheit, (int) $e['menge_milli']) . '</div></div>', $SEITE);
    }

    vw_meldung('Unbekannte Aktion.', true);
    vw_weiter('kalkulation.php');
}

// ─── Gespeicherte Kalkulation ────────────────────────────────────────────
if (isset($_GET['id'])) {
    $k = vw_kalk_holen((int) $_GET['id']);
    if (!$k) vw_seite('Nicht gefunden', '<div class="err">Kalkulation nicht gefunden.</div><p><a class="btn l" href="kalkulation.php">← Kalkulationen</a></p>', $SEITE);
    $e = kalk_eingabe_laden(json_decode((string) $k['eingabe'], true), $ZIEL);
    $nr = '';
    if ($k['anfrage_id']) { $adb = anf_db(); $a = $adb ? prj_anfrage($adb, (string) (int) $k['anfrage_id']) : null; $nr = $a ? (string) $a['nr'] : ''; }
    $kopf = ['titel' => (string) $k['titel'], 'anfrage' => $nr, 'produkt' => (string) $k['produkt_id'], 'region' => (string) ($k['region'] ?: 'berlin'), 'notiz' => (string) $k['notiz']];
    [$listen, $preisart, $einheit] = kv_listen_info($LISTE, $kopf['produkt'], $kopf['region']);
    $r = kalk_rechnen($e, $listen, $preisart, $ZIEL, $WARN);
    $arch = (int) $k['archiviert'] === 1;
    vw_seite('Kalkulation #' . (int) $k['id'], '<h1>Kalkulation #' . (int) $k['id'] . ': ' . vw_h(anf_kurz((string) $k['titel'], 80)) . '</h1><p><a href="kalkulation.php">← Kalkulationen</a>' . ($nr !== '' ? ' · <a href="projekte.php?nr=' . vw_h(rawurlencode($nr)) . '">Projekt ' . vw_h($nr) . '</a>' : '') . '</p>'
        . ($arch ? '<div class="warn">Diese Kalkulation ist archiviert.</div>' : '')
        . ($k['anfrage_id'] && $nr === '' ? '<div class="warn">Die verknüpfte Anfrage gibt es nicht mehr (gelöscht).</div>' : '')
        . '<div class="grid"><div>' . kv_formular($kopf, $e, (int) $k['id'], $LISTE, $ZIEL) . '</div><div>' . kv_ergebnis_html($r, $listen, $preisart, $einheit, (int) $e['menge_milli'])
        . '<div class="k"><form method="post" action="kalkulation.php">' . vw_csrf_feld() . '<input type="hidden" name="id" value="' . (int) $k['id'] . '"><input type="hidden" name="aktion" value="' . ($arch ? 'wiederherstellen' : 'archivieren') . '"><button class="l">' . ($arch ? 'Wiederherstellen' : 'Archivieren') . '</button></form>'
        . '<p class="m">Angelegt ' . vw_datum_text((int) $k['erstellt'], true) . ' · geändert ' . vw_datum_text((int) $k['geaendert'], true) . '</p></div></div></div>', $SEITE);
}

// ─── Übersicht / neue Kalkulation ────────────────────────────────────────
$kopf = $KOPF_LEER;
if (isset($_GET['anfrage'])) $kopf['anfrage'] = vw_feld($_GET, 'anfrage', 30);
$e = kalk_eingabe_laden(null, $ZIEL);
$alle = isset($_GET['archiv']);
$z = '';
$adb = anf_db();
foreach ($kdb->query('SELECT * FROM kalkulation WHERE archiviert = ' . ($alle ? 1 : 0) . ' ORDER BY geaendert DESC LIMIT 300') as $k) {
    $nr = '';
    if ($k['anfrage_id'] && $adb) { $a = prj_anfrage($adb, (string) (int) $k['anfrage_id']); $nr = $a ? (string) $a['nr'] : '(gelöscht)'; }
    $z .= '<tr><td><a href="kalkulation.php?id=' . (int) $k['id'] . '"><b>#' . (int) $k['id'] . ' ' . vw_h(anf_kurz((string) $k['titel'], 60)) . '</b></a></td><td>' . vw_h($nr) . '</td>'
        . '<td class="r">' . kalk_euro((int) $k['kosten_cent']) . '</td><td class="r">' . kalk_euro((int) $k['verkauf_cent']) . '</td><td class="r">' . kalk_prozent_text((int) $k['marge_bp']) . '</td><td class="m">' . vw_datum_text((int) $k['geaendert'], true) . '</td></tr>';
}
vw_seite('Kalkulation', '<div class="k"><h1>Private Kalkulation</h1><p class="m"><b>Vertraulich.</b> Kosten und Margen bleiben in der Verwaltung (data/kalkulation.sqlite) – nie auf die Website, in llms.txt/preise.md, '
    . 'in Angebote an Kunden oder ins öffentliche Repository. Formel: Verkaufspreis netto = Kosten gesamt / (1 − Zielmarge). Beispiel (synthetisch): 500 € Kosten bei 50 % → 1.000 € netto.'
    . ($ZIEL > 0 ? '' : ' <b>Zielmarge noch nicht festgelegt</b> – in kontakt-config.php (\'kalk_zielmarge_prozent\') oder unten eintragen.')
    . ($WARN !== null ? ' Warnschwelle: ' . vw_h(kalk_prozent_text($WARN)) . ' (aus kontakt-config.php).' : ' Keine Warnschwelle gesetzt (\'kalk_warnschwelle_prozent\' in kontakt-config.php).') . '</p>'
    . '<form method="post" action="kalkulation.php" class="row" style="max-width:520px">' . vw_csrf_feld() . '<input type="hidden" name="aktion" value="ziel"><div><label for="zl">Zielmarge (Standard für neue Kalkulationen und Warnungen)</label><input id="zl" name="ziel" inputmode="decimal" value="' . vw_h(str_replace(' %', '', kalk_prozent_text($ZIEL))) . '"></div><div class="schmal"><button class="l">Speichern</button></div></form></div>'
    . '<div class="grid"><div>' . kv_formular($kopf, $e, null, $LISTE, $ZIEL) . '</div><div><div class="k"><h2>' . ($alle ? 'Archivierte Kalkulationen' : 'Gespeicherte Kalkulationen') . '</h2>'
    . '<div class="tw"><table><tr><th>Kalkulation</th><th>Anfrage</th><th class="r">Kosten</th><th class="r">Preis netto</th><th class="r">Marge</th><th>Geändert</th></tr>' . ($z ?: '<tr><td colspan="6" class="m">Keine.</td></tr>') . '</table></div>'
    . '<p class="m"><a href="kalkulation.php' . ($alle ? '' : '?archiv=1') . '">' . ($alle ? 'Aktuelle zeigen' : 'Archivierte zeigen') . '</a></p></div></div></div>', $SEITE);
