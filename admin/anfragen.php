<?php
/**
 * Anfragen-Übersicht – Masar Werbeagentur
 * Aufruf: https://masar-werbeagentur.de/admin/anfragen.php
 *
 * Einrichtung (einmalig, in kontakt-config.php auf dem Server):
 *   'admin_pass_hash' => '…'   // auf dieser Seite erzeugen lassen
 *   'telegram_token'  => '…'   // optional, von @BotFather
 *   'telegram_chat'   => '…'   // optional, Chat-ID (auf dieser Seite suchen)
 *
 * Dezember 2026: Filter nach Einstieg (Schnell-Anfrage, Produkt konfigurieren, Großprojekt, Werkzeuge …), Region (auch alle
 * gewählten Regionen eines Großprojekts), Leistung, „Aufmerksam geworden durch“ (Angabe des Kunden) und Status, jeweils mit
 * Anzahl. CSV der gefilterten Liste: ohne Kontaktdaten per Link; mit Kontaktdaten nur nach ausdrücklichem Klick (POST mit
 * CSRF-Schlüssel, Rückfrage), nie im Zwischenspeicher (no-store), Dateiname mit Datum.
 */

declare(strict_types=1);

header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');
header('X-Frame-Options: DENY');
header('Referrer-Policy: no-referrer');

require_once dirname(__DIR__) . '/inc/anfragen.php';   // bindet inc/schutz.php ein (keine Fehlerausgabe im Browser)
// Sitzung: Cookie nur /admin/, HttpOnly, SameSite=Strict, Secure bei HTTPS; Abmeldung nach 30 Min. ohne Aktivität
$ABGELAUFEN = masar_admin_sitzung();
$K = anf_konfig();
$HASH = (string) ($K['admin_pass_hash'] ?? '');

function h($s): string { return htmlspecialchars((string) $s, ENT_QUOTES, 'UTF-8'); }
function csrf(): string { if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = bin2hex(random_bytes(24)); return $_SESSION['csrf']; }
function csrf_ok(): bool { return isset($_POST['csrf']) && hash_equals(csrf(), (string) $_POST['csrf']); }
// Schutz gegen Durchprobieren (Zähler in Dateien mit Sperre, inc/schutz.php):
// je IP 5 Versuche in 15 Minuten; insgesamt 30 Versuche je Stunde – danach ist die Anmeldung für alle
// bis zu einer Stunde gesperrt und wir bekommen einen Hinweis (Telegram ohne Personendaten + E-Mail).
const LOGIN_JE_IP        = 5;
const LOGIN_IP_FENSTER   = 900;
const LOGIN_GESAMT       = 30;
const LOGIN_GESAMT_FENSTER = 3600;
const PASSWORT_MIN       = 14;
function wa_nummer(string $tel): string
{
    $d = preg_replace('/\D+/', '', $tel) ?? '';
    if (str_starts_with($d, '00')) $d = substr($d, 2);
    elseif (str_starts_with($d, '0')) $d = '49' . substr($d, 1);
    return strlen($d) >= 9 ? $d : '';
}

function seite(string $titel, string $inhalt): void
{
    echo '<!DOCTYPE html><html lang="de"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
       . '<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="no-referrer"><title>' . h($titel) . ' | Masar Anfragen</title><style>'
       . ':root{--n:#132e50;--t:#58d0bd;--ti:#177567;--b:#dce6ee;--m:#5a7070;--bg:#f4f7fa}'
       . '*{box-sizing:border-box}body{margin:0;font-family:Arial,Helvetica,sans-serif;background:var(--bg);color:var(--n);font-size:15px}'
       . 'header{background:var(--n);color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}'
       . 'header b{color:var(--t);letter-spacing:.5px}header a{color:#fff;font-size:14px;margin-left:14px}'
       . 'main{max-width:1100px;margin:0 auto;padding:18px}.k{background:#fff;border:1px solid var(--b);border-radius:12px;padding:18px;margin-bottom:16px}'
       . 'h1{font-size:22px;margin:0 0 12px}h2{font-size:17px;margin:0 0 10px}table{width:100%;border-collapse:collapse}'
       . 'th,td{text-align:left;padding:10px 8px;border-bottom:1px solid var(--b);vertical-align:top;font-size:14px}th{font-size:12px;text-transform:uppercase;color:var(--m)}'
       . 'tr.neu td:first-child{border-left:4px solid var(--t)}a{color:var(--ti)}'
       . '.tag{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:700;background:#e8f8f5;color:var(--ti)}'
       . '.tag.neu{background:var(--t);color:var(--n)}.tag.verloren{background:#f3e6e6;color:#8a3030}.tag.erledigt{background:#e6eef7;color:var(--n)}'
       . 'input,select,textarea{font:inherit;padding:10px 12px;border:1px solid var(--b);border-radius:8px;width:100%;background:#fff;color:var(--n)}'
       . 'textarea{min-height:110px}button,.btn{display:inline-flex;align-items:center;gap:.4rem;border:0;border-radius:8px;padding:10px 14px;font:700 14px Arial;cursor:pointer;background:var(--n);color:#fff;text-decoration:none}'
       . '.btn.wa{background:#25d366;color:#08331a}.btn.l{background:#fff;color:var(--n);border:1px solid var(--b)}.btn.r{background:#b3261e}'
       . '.row{display:flex;gap:10px;flex-wrap:wrap;align-items:end}.row>*{flex:1;min-width:160px}.chips{display:flex;gap:6px;flex-wrap:wrap}'
       . '.chips a{padding:6px 12px;border-radius:999px;border:1px solid var(--b);background:#fff;text-decoration:none;font-size:13px;color:var(--n)}.chips a.on{background:var(--n);color:#fff}'
       . 'pre{white-space:pre-wrap;background:var(--bg);border-radius:8px;padding:12px;font:13px/1.55 Arial;margin:0}.m{color:var(--m);font-size:13px}'
       . '.ok{background:#e8f8f5;border:1px solid var(--t);padding:10px 12px;border-radius:8px;margin-bottom:12px}.err{background:#fbeaea;border:1px solid #e3a0a0;padding:10px 12px;border-radius:8px;margin-bottom:12px}'
       . '.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px}.tile{background:#fff;border:1px solid var(--b);border-radius:12px;padding:12px 8px;text-align:center;text-decoration:none;color:var(--n)}.tile span{display:block;font-size:20px}.tile b{display:block;font-size:24px;line-height:1.2}.tile small{font-size:12px;color:var(--m);font-weight:700;text-transform:uppercase;letter-spacing:.4px}.tile.on{background:var(--n);border-color:var(--n);color:#fff}.tile.on small{color:var(--t)}'
       . '.filter .such{display:flex;gap:8px}.filter .such button{flex:0 0 auto}.filter .zwei{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}'
       . '.filter label{display:block;font-size:12px;font-weight:700;color:var(--m);text-transform:uppercase;letter-spacing:.4px;margin:0 0 3px}.export{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px}.export form{margin:0}'
       . '.tag.ein{background:#eef2f7;color:var(--n)}.tag.schutz{background:#fff4e5;color:#7a4a00}'
       . '.liste{display:grid;gap:10px;margin-bottom:10px}.karte{display:block;background:#fff;border:1px solid var(--b);border-left:4px solid var(--b);border-radius:12px;padding:12px 14px;text-decoration:none;color:var(--n)}.karte:hover{border-color:var(--t)}'
       . '.karte.st-neu{border-left-color:var(--t)}.karte.st-auftrag{border-left-color:#2e7d32}.karte.st-verloren{opacity:.7}'
       . '.karte .oben{display:flex;justify-content:space-between;align-items:center;gap:8px}.karte .oben b{font-size:15px}.karte .was{font-weight:700;font-size:16px;margin:6px 0}'
       . '.karte .infos{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:6px}.karte .infos span{background:var(--bg);border-radius:999px;padding:3px 10px;font-size:13px}.karte .infos .termin{background:var(--t);font-weight:700}.karte .infos .q{color:var(--m)}'
       . '.karte .unten{display:flex;justify-content:space-between;gap:8px;font-size:14px;color:var(--m)}'
       . '@media(max-width:520px){.tile{padding:10px 4px}.tile b{font-size:20px}.tile small{font-size:11px}.filter .zwei{grid-template-columns:1fr}}'
       . '.grid{display:grid;grid-template-columns:2fr 1fr;gap:16px}@media(max-width:800px){.grid{grid-template-columns:1fr}.hide-m{display:none}th,td{padding:8px 5px}}'
       . '</style></head><body><header><div><b>MASAR</b> · Anfragen</div>'
       . (!empty($_SESSION['ok']) ? '<nav><a href="anfragen.php">Übersicht</a><a href="anfragen.php?ansicht=einstellungen">Einstellungen</a><a href="anfragen.php?status=alle&amp;export=csv">CSV</a><a href="anfragen.php?abmelden=1">Abmelden</a></nav>' : '')
       . '</header><main>' . $inhalt . '</main></body></html>';
    exit;
}

// ─── Tippfehler in kontakt-config.php ──────────────────────────────────
// Vor der Anmeldung sichtbar – deshalb nur die Zeilennummer. Die genaue PHP-Meldung kann Teile von
// Passwörtern oder Tokens enthalten und steht nur im Fehlerprotokoll des Servers (error_log in inc/anfragen.php).
if (anf_konfig_fehler() !== '') {
    $zeile = anf_konfig_fehler_zeile();
    seite('Konfiguration', '<div class="k" style="max-width:560px"><h1>Fehler in kontakt-config.php</h1>'
        . '<div class="err">Die Datei kontakt-config.php enthält einen Tippfehler' . ($zeile > 0 ? ' in Zeile ' . $zeile : '') . '. Die genaue Meldung steht im PHP-Fehlerprotokoll des Servers.</div>'
        . '<p class="m">Meist fehlt ein Anführungszeichen <code>\'</code> oder ein Komma <code>,</code> am Zeilenende, '
        . 'oder beim Einfügen ist zusätzlicher Text mitgekommen. Jede Zeile muss so aussehen: <code>\'name\' => \'wert\',</code></p>'
        . '<p class="m">Das Kontaktformular funktioniert trotzdem weiter (Versand über den Server).</p></div>');
    exit;
}

// ─── Einrichtung: noch kein Passwort hinterlegt ─────────────────────────
if ($HASH === '') {
    $out = '';
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && csrf_ok()) {
        $pw = (string) ($_POST['pw'] ?? '');
        if (mb_strlen($pw) < PASSWORT_MIN) $out = '<div class="err">Bitte mindestens ' . PASSWORT_MIN . ' Zeichen – zum Beispiel vier Wörter mit Leerzeichen.</div>';
        else $out = '<div class="ok"><b>Fertig.</b> Diese Zeile in <code>kontakt-config.php</code> (im return-Array) einfügen und speichern:</div><textarea id="zeile" readonly rows="3" style="width:100%;font-family:monospace;font-size:13px" onclick="this.select()">\'admin_pass_hash\' => \'' . h(password_hash($pw, PASSWORD_DEFAULT)) . '\',</textarea><button type="button" style="margin:8px 0" onclick="var t=document.getElementById(\'zeile\');t.select();navigator.clipboard?navigator.clipboard.writeText(t.value).then(function(){this.textContent=\'✓ Kopiert\'}.bind(this)):document.execCommand(\'copy\')">Zeile kopieren</button><p class="m">Das Passwort selbst wird nirgends gespeichert. Danach diese Seite neu laden und anmelden.</p>';
    }
    seite('Einrichtung', '<div class="k" style="max-width:560px"><h1>Einrichtung</h1><p class="m">Für die Anfragen-Übersicht ist noch kein Passwort hinterlegt. Wählen Sie ein Passwort – die Seite erzeugt daraus eine verschlüsselte Zeile für <code>kontakt-config.php</code>.</p>'
        . $out . '<form method="post"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><p><input type="password" name="pw" minlength="' . PASSWORT_MIN . '" required placeholder="Neues Passwort (mind. ' . PASSWORT_MIN . ' Zeichen)" autocomplete="new-password"></p><button>Zeile erzeugen</button></form></div>');
}

// ─── An-/Abmelden ───────────────────────────────────────────────────────
if (isset($_GET['abmelden'])) { $_SESSION = []; session_destroy(); header('Location: anfragen.php'); exit; }
if (empty($_SESSION['ok'])) {
    $msg = $ABGELAUFEN ? '<div class="ok">Sie wurden nach 30 Minuten ohne Aktivität abgemeldet. Bitte melden Sie sich neu an.</div>' : '';
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && csrf_ok()) {
        $gesamt = 0;
        if (masar_grenze('login_ip', masar_ip(), LOGIN_JE_IP, LOGIN_IP_FENSTER)) {
            $msg = '<div class="err">Zu viele Fehlversuche. Bitte 15 Minuten warten.</div>';
        } elseif (masar_grenze('login_alle', 'alle', LOGIN_GESAMT, LOGIN_GESAMT_FENSTER, $gesamt)) {
            $msg = '<div class="err">Wegen sehr vieler Fehlversuche ist die Anmeldung vorübergehend gesperrt (bis zu einer Stunde). Bitte später erneut versuchen.</div>';
        } elseif (password_verify((string) ($_POST['pw'] ?? ''), $HASH)) {
            session_regenerate_id(true); $_SESSION['ok'] = 1; $_SESSION['seit'] = $_SESSION['zuletzt'] = time();
            masar_zuruecksetzen('login_ip', masar_ip());
            // Zurück zur aufgerufenen Verwaltungsseite – nur gegen diese feste Liste (keine offene Weiterleitung)
            $zurueck = (string) ($_GET['zurueck'] ?? '');
            if (in_array($zurueck, ['projekte.php', 'preise.php', 'kalkulation.php'], true)) { header('Location: ' . $zurueck); exit; }
            header('Location: anfragen.php' . (isset($_GET['nr']) ? '?nr=' . rawurlencode((string) $_GET['nr']) : '')); exit;
        } else {
            if ($gesamt === LOGIN_GESAMT) {   // Grenze gerade erreicht: einmal melden (ohne Personendaten)
                error_log('Anfragen-Übersicht: ' . LOGIN_GESAMT . ' Anmeldeversuche in einer Stunde – Anmeldung gesperrt.');
                anf_telegram_senden_k('⚠️ ' . LOGIN_GESAMT . ' محاولة دخول على صفحة الطلبات خلال ساعة. الدخول مسكّر لكل الناس لمدة لحد ساعة. إذا ما كنت إنت، في حدا عم يجرّب كلمات سر – كلمة سر طويلة بتحميك.');
                anf_mail('info@masar-werbeagentur.de', 'Warnung: Anmeldung der Anfragen-Übersicht vorübergehend gesperrt',
                    'In der letzten Stunde gab es ' . LOGIN_GESAMT . " Anmeldeversuche auf https://masar-werbeagentur.de/admin/anfragen.php.\n"
                    . "Die Anmeldung ist deshalb bis zu einer Stunde für alle gesperrt.\n\n"
                    . "Wenn Sie das nicht selbst waren, probiert vermutlich jemand Passwörter aus. Ein langes Passwort schützt die Übersicht; "
                    . "zusätzlich lässt sich /admin/ im hPanel mit einem Verzeichnisschutz (Benutzername und Passwort) sichern.\n");
            }
            usleep(random_int(300000, 800000));
            $msg = '<div class="err">Passwort falsch.</div>';
        }
    }
    seite('Anmelden', '<div class="k" style="max-width:420px;margin:40px auto"><h1>Anmelden</h1>' . $msg . '<form method="post"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><p><input type="password" name="pw" required placeholder="Passwort" autocomplete="current-password" autofocus></p><button>Anmelden</button></form></div>');
}

$db = anf_db();
if (!$db) seite('Fehler', '<div class="err">Die Anfragen-Datenbank ist nicht verfügbar (PDO SQLite fehlt oder der Ordner data/ ist nicht beschreibbar).</div>');

// ─── Aktionen ───────────────────────────────────────────────────────────
$hinweis = '';
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && csrf_ok()) {
    $nr = (string) ($_POST['nr'] ?? '');
    $akt = (string) ($_POST['aktion'] ?? '');
    if ($akt === 'speichern' && $nr !== '') {
        $st = (string) ($_POST['status'] ?? 'neu'); if (!isset(ANF_STATUS[$st])) $st = 'neu';
        $hw = mb_substr(trim((string) ($_POST['hinweis'] ?? '')), 0, 500);
        $db->prepare("UPDATE anfragen SET status = ?, notiz = ?, hinweis = ?, geaendert = ?, erste_reaktion = COALESCE(erste_reaktion, CASE WHEN ? <> 'neu' THEN ? END) WHERE nr = ?")->execute([$st, mb_substr((string) ($_POST['notiz'] ?? ''), 0, 5000), $hw, time(), $st, time(), $nr]);
        if (!empty($_POST['wunsch_ok'])) $db->prepare('UPDATE anfragen SET termin_wunsch = NULL, termin_wunsch_zeit = NULL WHERE nr = ?')->execute([$nr]);
        // „Aufmerksam geworden durch“: nur Werte aus der festen Liste (z. B. wenn der Kunde es am Telefon gesagt hat), leer = keine Angabe
        if (isset($_POST['quelle_kunde'])) $db->prepare('UPDATE anfragen SET quelle_kunde = ? WHERE nr = ?')->execute([anf_quelle_kunde_key((string) $_POST['quelle_kunde']), $nr]);
        $neu = trim((string) ($_POST['stadt'] ?? ''));
        $alt = $db->prepare('SELECT stadt, regionen FROM anfragen WHERE nr = ?'); $alt->execute([$nr]); $alt = $alt->fetch() ?: ['stadt' => '', 'regionen' => ''];
        if ($neu !== '' && $neu !== (string) $alt['stadt']) {   // Stadt von Hand korrigieren – Region wird daraus neu bestimmt
            [$sname, $sreg] = anf_stadt($neu);
            if ($sreg === 'Sonstige') $sname = mb_substr($neu, 0, 60);
            // Regionen-Liste: abgeleitete Einträge ersetzen; vom Kunden gewählte Regionen bleiben, die neue Region kommt dazu
            $liste = anf_regionen_liste($alt);
            $kunde = array_values(array_filter($liste, static fn($e) => ($e['q'] ?? '') === 'kunde'));
            $eintrag = ['r' => $sreg, 's' => isset(anf_bekannte_orte()[$sname]) ? $sname : '', 'q' => 'admin'];
            if (!in_array($sreg, array_column($kunde, 'r'), true)) $kunde[] = $eintrag;
            $db->prepare('UPDATE anfragen SET stadt = ?, region = ?, regionen = ? WHERE nr = ?')->execute([$sname, $sreg, anf_regionen_json($kunde ?: [$eintrag]), $nr]);
        }
        header('Location: anfragen.php?nr=' . rawurlencode($nr) . '&ok=1'); exit;
    }
    if ($akt === 'loeschen' && $nr !== '') {
        $db->prepare('DELETE FROM anfragen WHERE nr = ?')->execute([$nr]);
        header('Location: anfragen.php?geloescht=' . rawurlencode($nr)); exit;
    }
    if (in_array($akt, ['sek_aktiv', 'sek_tag', 'sek_woche'], true)) {
        require_once dirname(__DIR__) . '/inc/sekretaer.php';
        if ($akt === 'sek_aktiv') {
            $r = sek_api('setWebhook', ['url' => 'https://masar-werbeagentur.de/telegram.php', 'secret_token' => sek_geheim('webhook'),
                                        'allowed_updates' => ['message', 'callback_query'], 'drop_pending_updates' => true]);
            sek_api('setMyCommands', ['commands' => [
                ['command' => 'heute', 'description' => 'مواعيد ومهام اليوم'], ['command' => 'morgen', 'description' => 'مواعيد بكرا'],
                ['command' => 'termine', 'description' => 'المواعيد الجاية'], ['command' => 'offen', 'description' => 'الطلبات المفتوحة'],
                ['command' => 'bericht', 'description' => 'تقرير الأسبوع'], ['command' => 'hilfe', 'description' => 'شو بيعمل السكرتير'],
            ]]);
            $ok = !empty($r['ok']);
            if ($ok) sek_senden(sek_hilfe());
            $hinweis = $ok ? '<div class="ok">Sekretär aktiviert – Tasten und Befehle funktionieren jetzt. Eine Begrüßung ist in Telegram.</div>'
                           : '<div class="err">Aktivierung fehlgeschlagen: ' . h((string) ($r['description'] ?? 'keine Verbindung')) . '</div>';
        } else {
            $ok = sek_senden($akt === 'sek_tag' ? sek_tagesbericht() : sek_wochenbericht(true));
            $hinweis = $ok ? '<div class="ok">Bericht gesendet – bitte in Telegram prüfen.</div>' : '<div class="err">Senden fehlgeschlagen.</div>';
        }
    }
    if ($akt === 'tg_test') {
        $ok = anf_telegram_senden((string) ($K['telegram_token'] ?? ''), (string) ($K['telegram_chat'] ?? ''), '✅ Test von masar-werbeagentur.de – Benachrichtigungen funktionieren.');
        $hinweis = $ok ? '<div class="ok">Testnachricht gesendet – bitte in Telegram prüfen.</div>' : '<div class="err">Senden fehlgeschlagen. Token und Chat-ID prüfen.</div>';
    }
}

// ─── Filter (Übersicht und CSV) ─────────────────────────────────────────
// Leistungs-Gruppen für den Filter (Treffer im Text der Leistung; eine Anfrage kann zu mehreren Gruppen gehören)
const LEISTUNG_GRUPPEN = [
    'beratung' => ['Beratungstermin', '~^Beratung~u'],
    'schild' => ['Schild & Leuchtreklame', '~schild|leucht|buchstab|neon|praxis|kanzlei|ausleger|lichtwerb~iu'],
    'schaufenster' => ['Schaufenster & Fensterfolie', '~schaufenster|fensterfolie|fenster|milchglas|sichtschutz|sonnenschutz|sicherheitsfolie|glasmark|opening|aktionsfolie~iu'],
    'fahrzeug' => ['Fahrzeug', '~fahrzeug|lkw|transporter|pkw|folierung|sattelzug|anhänger~iu'],
    'druck' => ['Druck & Banner', '~druck|banner|flyer|visitenkart|aufkleber|sticker|roll-?up|plakat|textil|t-shirt|hoodie~iu'],
    'design' => ['Logo & Design', '~logo|grafik|design|speisekart|menütafel|corporate~iu'],
    'web' => ['Website & Social Media', '~website|webdesign|online-shop|shop|social|instagram|tiktok|seo~iu'],
    'messe' => ['Messe', '~messe~iu'],
    'ki' => ['KI-Lösungen', '~\bki\b|ki-|chatbot~iu'],
];
const EINSTIEG_FILTER = ['schnell' => 'Schnell-Anfrage', 'produkt' => 'Produkt konfigurieren', 'grossprojekt' => 'Großprojekt',
                         'werkzeuge' => 'Konfigurator & andere Werkzeuge', 'konfigurator' => '– Konfigurator', 'genehmigung' => '– Genehmigungs-Check',
                         'druckcheck' => '– Druckdaten-Check', 'messestand-3d' => '– Messestand-3D-Planer',
                         'termin' => 'Terminbuchung', 'formular' => 'Klassisches Formular', 'unbekannt' => 'Ohne Angabe (ältere Anfragen)'];

function leistung_gruppen(string $leistung): array
{
    $g = [];
    foreach (LEISTUNG_GRUPPEN as $k => [, $re]) if (preg_match($re, $leistung)) $g[] = $k;
    return $g;
}

/** Filter aus GET bzw. POST lesen (nur bekannte Werte). */
function filter_lesen(array $q): array
{
    $f = ['status' => (string) ($q['status'] ?? 'offen'), 'q' => trim((string) ($q['q'] ?? '')), 'region' => (string) ($q['region'] ?? ''),
          'stadt' => trim((string) ($q['stadt'] ?? '')), 'einstieg' => (string) ($q['einstieg'] ?? ''), 'leistung' => (string) ($q['leistung'] ?? ''),
          'quelle' => (string) ($q['quelle'] ?? '')];
    $ortw = (string) ($q['ort'] ?? '');
    if (substr($ortw, 0, 2) === 'r:') { $f['region'] = substr($ortw, 2); $f['stadt'] = ''; } elseif (substr($ortw, 0, 2) === 's:') { $f['stadt'] = substr($ortw, 2); $f['region'] = ''; }
    if (!isset(ANF_REGIONEN[$f['region']])) $f['region'] = '';
    if (!in_array($f['status'], array_merge(['offen', 'termine', 'alle'], array_keys(ANF_STATUS)), true)) $f['status'] = 'offen';
    if (!isset(EINSTIEG_FILTER[$f['einstieg']])) $f['einstieg'] = '';
    if (!isset(LEISTUNG_GRUPPEN[$f['leistung']]) && $f['leistung'] !== 'sonst') $f['leistung'] = '';
    if (!isset(ANF_QUELLEN_KUNDE[$f['quelle']]) && $f['quelle'] !== 'leer') $f['quelle'] = '';
    return $f;
}

/** Gefilterte Anfragen (ohne Begrenzung; die Übersicht zeigt davon höchstens 300). */
function filter_rows(PDO $db, array $f): array
{
    $sql = 'SELECT * FROM anfragen WHERE 1'; $par = [];
    if ($f['status'] === 'termine') $sql .= " AND termin >= " . (strtotime('today')) . " AND status <> 'verloren'";
    elseif ($f['status'] === 'offen') $sql .= " AND status IN ('neu','kontakt','angebot')";
    elseif (isset(ANF_STATUS[$f['status']])) { $sql .= ' AND status = ?'; $par[] = $f['status']; }
    if ($f['region'] !== '') { $sql .= ' AND (region = ? OR regionen LIKE ?)'; $par[] = $f['region']; $par[] = '%"r":"' . $f['region'] . '"%'; }
    if ($f['stadt'] !== '') { $sql .= ' AND stadt = ?'; $par[] = $f['stadt']; }
    if ($f['einstieg'] === 'werkzeuge') $sql .= " AND einstieg IN ('" . implode("','", ANF_WERKZEUGE) . "')";
    elseif ($f['einstieg'] === 'unbekannt') $sql .= " AND COALESCE(einstieg, '') = ''";
    elseif ($f['einstieg'] !== '') { $sql .= ' AND einstieg = ?'; $par[] = $f['einstieg']; }
    if ($f['quelle'] === 'leer') $sql .= " AND COALESCE(quelle_kunde, '') = ''";
    elseif ($f['quelle'] !== '') { $sql .= ' AND quelle_kunde = ?'; $par[] = $f['quelle']; }
    if ($f['q'] !== '') { $sql .= ' AND (nr LIKE ? OR name LIKE ? OR firma LIKE ? OR ort LIKE ? OR leistung LIKE ? OR telefon LIKE ? OR email LIKE ?)'; $par = array_merge($par, array_fill(0, 7, '%' . $f['q'] . '%')); }
    $sql .= $f['status'] === 'termine' ? ' ORDER BY termin ASC' : ' ORDER BY id DESC';
    $st = $db->prepare($sql); $st->execute($par); $rows = $st->fetchAll();
    if ($f['leistung'] !== '') {
        $rows = array_values(array_filter($rows, static function ($r) use ($f) {
            $g = leistung_gruppen((string) $r['leistung']);
            return $f['leistung'] === 'sonst' ? !$g : in_array($f['leistung'], $g, true);
        }));
    }
    return $rows;
}

/** Filter als Link-Parameter (für CSV-Link und Formulare). */
function filter_query(array $f, array $extra = []): string
{
    $q = array_filter(['status' => $f['status'], 'q' => $f['q'], 'region' => $f['region'], 'stadt' => $f['stadt'], 'einstieg' => $f['einstieg'],
                       'leistung' => $f['leistung'], 'quelle' => $f['quelle']] + $extra, static fn($v) => $v !== '');
    return http_build_query($q);
}

// ─── CSV-Export der gefilterten Liste ──────────────────────────────────
// Ohne Kontaktdaten: Link (GET). Mit Kontaktdaten (Name, Firma, E-Mail, Telefon, Ort, Notiz): nur per Knopf (POST + CSRF).
$EXPORT_KONTAKT = ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && csrf_ok() && (string) ($_POST['aktion'] ?? '') === 'export_kontakt';
if (isset($_GET['export']) || $EXPORT_KONTAKT) {
    $ff = filter_lesen($EXPORT_KONTAKT ? $_POST : $_GET);
    $rows = filter_rows($db, $ff);
    header('Content-Type: text/csv; charset=UTF-8');
    header('Content-Disposition: attachment; filename="anfragen-' . date('Y-m-d') . ($EXPORT_KONTAKT ? '-mit-kontaktdaten' : '') . '.csv"');
    header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0');
    header('Pragma: no-cache');
    header('X-Content-Type-Options: nosniff');
    $o = fopen('php://output', 'w'); fwrite($o, "\xEF\xBB\xBF");
    $kopf = ['Nr', 'Datum', 'Status', 'Quelle (technisch)', 'Kanal', 'Einstieg', 'Aufmerksam geworden durch (laut Kunde)', 'Stadt', 'Region', 'Regionen', 'Leistung', 'Termin'];
    if ($EXPORT_KONTAKT) $kopf = array_merge($kopf, ['Name', 'Firma', 'E-Mail', 'Telefon', 'Ort (Angabe)', 'Notiz']);
    fputcsv($o, $kopf, ';');
    // Kundeneingaben, die mit = + - @ (oder Tab/CR) beginnen, würde Excel als Formel ausführen → mit ' entschärfen
    $zelle = static fn($v): string => preg_match('/^[=+\-@\t\r]/', (string) $v) ? "'" . $v : (string) $v;
    foreach ($rows as $r) {
        $z = [$r['nr'], date('d.m.Y H:i', (int) $r['erstellt']), ANF_STATUS[$r['status']] ?? $r['status'], $r['quelle'],
              ANF_KANAELE[(string) ($r['kanal'] ?? '')] ?? '', ANF_EINSTIEGE[(string) ($r['einstieg'] ?? '')] ?? '',
              ANF_QUELLEN_KUNDE[(string) ($r['quelle_kunde'] ?? '')] ?? '',
              // ohne Kontaktdaten: nur bekannte Orte bzw. PLZ-Bereich, Leistung ohne Telefon/E-Mail/Links
              $EXPORT_KONTAKT ? ($r['stadt'] ?? '') : anf_ort_oeffentlich($r, false), $r['region'] ?? '', anf_regionen_oeffentlich($r),
              $EXPORT_KONTAKT ? $r['leistung'] : anf_leistung_oeffentlich((string) $r['leistung'], 200),
              !empty($r['termin']) ? anf_termin_text((int) $r['termin']) : ''];
        if ($EXPORT_KONTAKT) $z = array_merge($z, [$r['name'], $r['firma'], $r['email'], $r['telefon'], $r['ort'], $r['notiz']]);
        fputcsv($o, array_map($zelle, $z), ';');
    }
    exit;
}

function sek_einstellungen(): string
{
    require_once dirname(__DIR__) . '/inc/sekretaer.php';
    $f = static fn(string $a, string $t, string $cls = '') => '<form method="post" style="display:inline-block;margin:0 8px 8px 0"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><input type="hidden" name="aktion" value="' . $a . '"><button class="' . $cls . '">' . $t . '</button></form>';
    $wh = sek_api('getWebhookInfo', []);
    $aktiv = !empty($wh['result']['url']);
    $whfehler = (string) ($wh['result']['last_error_message'] ?? '');
    $whzeit = (int) ($wh['result']['last_error_date'] ?? 0);
    $letzt = sek_letzter_cron();
    $cron = 'wget -q -O /dev/null "https://masar-werbeagentur.de/cron.php?k=' . sek_cron_schluessel() . '"';
    return '<div class="k"><h2>🤖 Telegram-Sekretär</h2>'
        . '<p>Tasten &amp; Befehle: ' . ($aktiv ? '✅ aktiv' : '❌ noch nicht aktiviert') . ' · Zeitplan (Cronjob): '
        . ($letzt > time() - 900 ? '✅ läuft (zuletzt ' . date('H:i', $letzt) . ')' : ($letzt ? '⚠️ zuletzt ' . date('d.m. H:i', $letzt) : '❌ noch nicht eingerichtet')) . '</p>'
        . ($whfehler !== '' && $whzeit > time() - 86400 ? '<div class="err">Telegram meldet beim Zustellen (' . date('H:i', $whzeit) . '): ' . h($whfehler) . ((int) ($wh['result']['pending_update_count'] ?? 0) ? ' · ' . (int) $wh['result']['pending_update_count'] . ' Nachricht(en) warten' : '') . '</div>' : '')
        . '<p class="m">Der Sekretär schickt jede neue Anfrage mit Status-Tasten, erinnert 30 Min. vor jedem Termin, schickt Kunden 24 h vorher eine Erinnerungs-E-Mail, '
        . 'jeden Morgen um 8 Uhr einen Tagesbericht und montags einen Wochenbericht mit Verbesserungsvorschlägen. Befehle: /heute /morgen /termine /offen /bericht /hilfe.</p>'
        . $f('sek_aktiv', $aktiv ? 'Sekretär neu verbinden' : 'Sekretär aktivieren')
        . $f('sek_tag', 'Tagesbericht jetzt senden', 'btn l') . $f('sek_woche', 'Wochenbericht jetzt senden', 'btn l')
        . '<h2 style="margin-top:14px">Zeitplan einrichten (einmalig)</h2>'
        . '<ol class="m"><li>Hostinger → Website → <b>Erweitert → Cron-Jobs</b> (Cron Jobs).</li><li>„Benutzerdefiniert“ wählen, Zeit: <b>alle 5 Minuten</b> (*/5 * * * *).</li>'
        . '<li>Diesen Befehl einfügen und speichern:</li></ol>'
        . '<textarea readonly rows="3" style="width:100%;font-family:monospace;font-size:13px" onclick="this.select()">' . h($cron) . '</textarea>'
        . '<p class="m">Der Schlüssel im Befehl ist geheim – nicht weitergeben.'
        . (sek_cron_key() === '' ? ' Er ist aus dem Bot-Token abgeleitet; mit einem eigenen Eintrag <code>cron_key</code> in kontakt-config.php hängt der Zeitplan nicht mehr an Telegram (der bisherige Befehl gilt weiter): <code>\'cron_key\' => \'' . h(bin2hex(random_bytes(16))) . '\',</code>' : '')
        . '</p></div>';
}

/** Zeitplan ohne Telegram: Kunden-Erinnerungen 24 h vorher und IndexNow laufen über cron.php mit eigenem 'cron_key'. */
function cron_einstellungen(): string
{
    require_once dirname(__DIR__) . '/inc/sekretaer.php';
    $letzt = sek_letzter_cron();
    $t = '<div class="k"><h2>⏱ Zeitplan (Erinnerungs-E-Mails, IndexNow)</h2><p>Zeitplan (Cronjob): '
       . ($letzt > time() - 900 ? '✅ läuft (zuletzt ' . date('H:i', $letzt) . ')' : ($letzt ? '⚠️ zuletzt ' . date('d.m. H:i', $letzt) : '❌ noch nicht eingerichtet')) . '</p>';
    if (sek_cron_key() === '') {
        return $t . '<p class="m">Für die Erinnerungs-E-Mail 24 h vor einem Termin und die automatische IndexNow-Meldung braucht der Zeitplan einen Schlüssel. '
             . 'Diese Zeile in kontakt-config.php (im return-Array) einfügen und speichern, danach diese Seite neu laden:</p>'
             . '<textarea readonly rows="2" style="width:100%;font-family:monospace;font-size:13px" onclick="this.select()">\'cron_key\' => \'' . h(bin2hex(random_bytes(16))) . '\',</textarea></div>';
    }
    return $t . '<ol class="m"><li>Hostinger → Website → <b>Erweitert → Cron-Jobs</b> (Cron Jobs).</li><li>„Benutzerdefiniert“ wählen, Zeit: <b>alle 5 Minuten</b> (*/5 * * * *).</li><li>Diesen Befehl einfügen und speichern:</li></ol>'
         . '<textarea readonly rows="3" style="width:100%;font-family:monospace;font-size:13px" onclick="this.select()">' . h('wget -q -O /dev/null "https://masar-werbeagentur.de/cron.php?k=' . sek_cron_key() . '"') . '</textarea>'
         . '<p class="m">Der Schlüssel im Befehl ist geheim – nicht weitergeben.</p></div>';
}

// ─── Einstellungen ──────────────────────────────────────────────────────
if (($_GET['ansicht'] ?? '') === 'einstellungen') {
    $tok = (string) ($K['telegram_token'] ?? ''); $chat = (string) ($K['telegram_chat'] ?? '');
    $chats = '';
    if ($tok !== '' && isset($_GET['chatsuche'])) {
        $r = anf_telegram_abruf($tok, 'getUpdates');
        $j = $r ? json_decode($r, true) : null; $ids = [];
        foreach (($j['result'] ?? []) as $u) { $c = $u['message']['chat'] ?? null; if ($c) $ids[(string) $c['id']] = trim(($c['first_name'] ?? '') . ' ' . ($c['last_name'] ?? '') . ' ' . ($c['title'] ?? '')); }
        $chats = $ids ? '<div class="ok">Gefundene Chats:<br>' . implode('<br>', array_map(fn($id, $n) => '<code>' . h((string) $id) . '</code> – ' . h($n), array_keys($ids), $ids)) . '<br>Diese Zeile in kontakt-config.php einfügen: <code>\'telegram_chat\' => \'' . h((string) array_key_first($ids)) . '\',</code></div>'
                      : (!$r ? '<div class="err">Keine Verbindung zu Telegram möglich (Server blockiert ausgehende Verbindung).</div>'
                      : (empty($j['ok']) ? '<div class="err">Telegram meldet: ' . h((string) ($j['description'] ?? 'Fehler')) . ' – meist ist der Token falsch oder unvollständig eingefügt.</div>'
                      : '<div class="err">Kein Chat gefunden. Schreiben Sie Ihrem Bot in Telegram zuerst „/start“ und laden Sie diese Seite dann neu.</div>'));
    }
    $anz = (int) $db->query('SELECT COUNT(*) FROM anfragen')->fetchColumn();
    seite('Einstellungen', $hinweis . '<div class="k"><h1>Einstellungen</h1>'
        . '<p>Gespeicherte Anfragen: <b>' . $anz . '</b> · automatische Löschung nach ' . ANF_MONATE . ' Monaten (Anfragen ohne Auftrag)</p>'
        . '<p class="m">Anfragen mit Status „Auftrag“/„Erledigt“ oder mit Angebots-/Rechnungsnummer in der Projektverwaltung werden nicht nach '
        . ANF_MONATE . ' Monaten gelöscht, sondern ' . (anf_aufbewahrung_jahre() > 0 ? 'nach ' . anf_aufbewahrung_jahre() . ' Jahren (ab Ende des Jahres der letzten Änderung)' : 'nie automatisch')
        . ' – Einstellung <code>\'aufbewahrung_auftrag_jahre\'</code> in kontakt-config.php (Standard 6). Die richtige Frist klärt die Rechtsberatung.</p>'
        . '<h2>Telegram-Benachrichtigung</h2>'
        . '<p>Token: ' . ($tok !== '' ? '✅ hinterlegt' : '❌ fehlt') . ' · Chat-ID: ' . ($chat !== '' ? '✅ hinterlegt' : '❌ fehlt') . '</p>'
        . '<ol class="m"><li>In Telegram <b>@BotFather</b> öffnen, <code>/newbot</code> senden, Namen wählen → Token kopieren.</li>'
        . '<li>In kontakt-config.php einfügen: <code>\'telegram_token\' => \'…\',</code></li>'
        . '<li>Dem neuen Bot in Telegram „/start“ schreiben, dann hier „Chat-ID suchen“.</li>'
        . '<li>Chat-ID eintragen, speichern, „Test senden“.</li></ol>'
        . '<p class="m">Die Telegram-Nachricht enthält nur Anfragenummer, Leistung, Stadt bzw. PLZ-Bereich oder Region und Quelle – keine Namen, Telefonnummern, E-Mails oder Adressen.</p>'
        . $chats . '<div class="row" style="max-width:520px">' . ($tok !== '' ? '<a class="btn l" href="anfragen.php?ansicht=einstellungen&chatsuche=1">Chat-ID suchen</a>' : '')
        . ($tok !== '' && $chat !== '' ? '<form method="post"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><input type="hidden" name="aktion" value="tg_test"><button>Test senden</button></form>' : '') . '</div></div>'
        . ($tok !== '' && $chat !== '' ? sek_einstellungen() : cron_einstellungen()));
}

// ─── Detailansicht ──────────────────────────────────────────────────────
if (isset($_GET['nr'])) {
    $st = $db->prepare('SELECT * FROM anfragen WHERE nr = ?'); $st->execute([(string) $_GET['nr']]); $r = $st->fetch();
    if (!$r) seite('Nicht gefunden', '<div class="err">Anfrage nicht gefunden.</div><a class="btn l" href="anfragen.php">← Übersicht</a>');
    $vor = trim((string) $r['name']);
    $anrede = 'Guten Tag' . ($vor !== '' ? ' ' . $vor : '') . ',';
    $sig = "\n\nViele Grüße\nAmjad Alblili\nMasar Werbeagentur";
    $vorlagen = [
        'Fotos & Maße erbitten' => "$anrede\n\nvielen Dank für Ihre Anfrage {$r['nr']}! Damit ich Ihnen schnell ein Festpreis-Angebot machen kann, schicken Sie mir bitte ein Foto vom Ort und die ungefähren Maße (Breite × Höhe). Haben Sie schon ein Logo oder Design?$sig",
        'Angebot kommt heute' => "$anrede\n\nvielen Dank für Ihre Anfrage {$r['nr']}. Ich bereite Ihr Angebot vor – Sie bekommen es heute noch per E-Mail.$sig",
        'Termin vorschlagen' => "$anrede\n\nzu Ihrer Anfrage {$r['nr']}: Gern vereinbaren wir einen Termin für das Aufmaß. Wann passt es Ihnen in den nächsten Tagen?$sig",
        'Nach Angebot nachfragen' => "$anrede\n\nich wollte kurz nachfragen, ob Sie unser Angebot zu Ihrer Anfrage {$r['nr']} erhalten haben und ob noch Fragen offen sind.$sig",
        'Nach Abschluss: Bewertung' => "$anrede\n\nvielen Dank für Ihren Auftrag! Wenn Sie zufrieden sind, würden wir uns sehr über eine kurze Google-Bewertung freuen: https://masar-werbeagentur.de/google-bewertung$sig",
    ];
    $wa = wa_nummer((string) $r['telefon']);
    $btn = '';
    foreach ($vorlagen as $titel => $text) {
        $btn .= $wa !== '' ? '<a class="btn wa" target="_blank" rel="noopener noreferrer" href="https://wa.me/' . h($wa) . '?text=' . h(rawurlencode($text)) . '">' . h($titel) . '</a> ' : '';
    }
    if ($r['email'] !== '') $btn .= '<a class="btn l" href="mailto:' . h($r['email']) . '?subject=' . h(rawurlencode('Ihre Anfrage ' . $r['nr'] . ' – Masar Werbeagentur')) . '&body=' . h(rawurlencode($vorlagen['Fotos & Maße erbitten'])) . '">E-Mail schreiben</a> ';
    if ($r['telefon'] !== '') $btn .= '<a class="btn l" href="tel:' . h(preg_replace('/[^\d+]/', '', (string) $r['telefon'])) . '">Anrufen</a>';
    $opt = ''; foreach (ANF_STATUS as $k => $v) $opt .= '<option value="' . $k . '"' . ($r['status'] === $k ? ' selected' : '') . '>' . $v . '</option>';
    $wunsch = (string) ($r['termin_wunsch'] ?? '');
    // Einstieg, technischer Kanal und Angabe des Kunden getrennt; alle Regionen (mit Freitext bei „andere Region“ – nur hier)
    $regTxt = [];
    foreach (anf_regionen_liste($r) as $e) {
        $regTxt[] = $e['r'] . (($e['s'] ?? '') !== '' && $e['s'] !== $e['r'] ? ': ' . $e['s'] : '') . (($e['text'] ?? '') !== '' ? ' („' . $e['text'] . '“)' : '')
                  . (($e['q'] ?? '') === 'seite' ? ' – aus der Herkunftsseite abgeleitet, bitte prüfen' : (($e['q'] ?? '') === 'admin' ? ' – von Hand' : ''));
    }
    $geschuetzt = anf_geschuetzt($r);
    $qopt = '<option value="">– keine Angabe –</option>';
    foreach (ANF_QUELLEN_KUNDE as $k => $v) $qopt .= '<option value="' . h($k) . '"' . (($r['quelle_kunde'] ?? '') === $k ? ' selected' : '') . '>' . h($v) . '</option>';
    $mehr = '<tr><th>Einstieg</th><td>' . h(ANF_EINSTIEGE[(string) ($r['einstieg'] ?? '')] ?? '– (ältere Anfrage)') . '</td></tr>'
          . '<tr><th>Kanal</th><td>' . h(ANF_KANAELE[(string) ($r['kanal'] ?? '')] ?? '–') . ' <span class="m">(technisch)</span></td></tr>'
          . '<tr><th>Aufmerksam durch</th><td>' . h(ANF_QUELLEN_KUNDE[(string) ($r['quelle_kunde'] ?? '')] ?? '–') . ' <span class="m">(Angabe des Kunden)</span></td></tr>'
          . ($regTxt ? '<tr><th>Regionen</th><td>' . h(implode(' · ', $regTxt)) . '</td></tr>' : '')
          . ($geschuetzt ? '<tr><th>Aufbewahrung</th><td><span class="tag schutz">Auftrag bzw. Angebots-/Rechnungsnummer</span> <span class="m">wird nicht nach ' . ANF_MONATE . ' Monaten gelöscht</span></td></tr>' : '');
    $wunschBox = $wunsch !== '' ? '<div class="ok" style="background:#fff4e5;border-color:#f0a020;color:#7a4a00">'
        . ($wunsch === 'absagen' ? '❌ Der Kunde möchte den Termin <b>absagen</b>' : '🔁 Der Kunde möchte den Termin <b>verschieben</b>')
        . (!empty($r['termin_wunsch_zeit']) ? ' (gemeldet am ' . date('d.m.Y, H:i', (int) $r['termin_wunsch_zeit']) . ' Uhr)' : '') . '. Details in der Notiz. '
        . 'Bitte Kunden kontaktieren; zum Absagen Status „Kein Auftrag“ setzen (gibt die Zeit frei).</div>' : '';
    seite($r['nr'], (isset($_GET['ok']) ? '<div class="ok">Gespeichert.</div>' : '') . $wunschBox
        . '<p><a href="anfragen.php">← Übersicht</a></p><div class="grid"><div>'
        . '<div class="k"><h1>' . h($r['nr']) . ' <span class="tag">📍 ' . h(($r['stadt'] ?? '') . (($r['region'] ?? '') !== '' && ($r['region'] ?? '') !== ($r['stadt'] ?? '') ? ' · ' . $r['region'] : '')) . '</span> <span class="tag ' . h($r['status']) . '">' . h(ANF_STATUS[$r['status']] ?? $r['status']) . '</span></h1>'
        . '<p class="m">' . date('d.m.Y H:i', (int) $r['erstellt']) . ' · ' . h($r['quelle']) . (preg_match('~^https?://~i', (string) $r['seite']) && masar_eigene_url((string) $r['seite']) ? ' · <a href="' . h($r['seite']) . '" target="_blank" rel="noopener noreferrer">Seite</a>' : ((string) $r['seite'] !== '' ? ' · <span title="fremde oder unbekannte Herkunft – nicht verlinkt">Herkunft: ' . h(anf_kurz((string) $r['seite'], 80)) . '</span>' : '')) . '</p>'
        . '<table>' . (!empty($r['termin']) ? '<tr><th>Termin</th><td><b>📅 ' . h(anf_termin_text((int) $r['termin'])) . '</b> (' . (int) $r['termin_dauer'] . ' Min.)<br>' . h($r['termin_art'] ?? '') . ' · ' . h($r['sprache'] ?? '') . '</td></tr>' : '') . '<tr><th>Name</th><td>' . h($r['name']) . ($r['firma'] ? ' (' . h($r['firma']) . ')' : '') . '</td></tr><tr><th>Telefon</th><td>' . h($r['telefon']) . '</td></tr><tr><th>E-Mail</th><td>' . h($r['email']) . '</td></tr><tr><th>Ort</th><td>' . h($r['ort']) . '</td></tr><tr><th>Leistung</th><td>' . h($r['leistung']) . '</td></tr>' . $mehr . '</table></div>'
        . '<div class="k"><h2>Antworten</h2><div class="chips" style="gap:8px">' . ($btn ?: '<span class="m">Keine Telefonnummer oder E-Mail angegeben.</span>') . '</div></div>'
        . '<div class="k"><h2>Anfrage</h2><pre>' . h($r['zusammenfassung']) . '</pre></div></div>'
        . '<div><div class="k"><h2>Bearbeiten</h2><form method="post"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><input type="hidden" name="nr" value="' . h($r['nr']) . '"><input type="hidden" name="aktion" value="speichern">'
        . '<p><label class="m">Status</label><select name="status">' . $opt . '</select></p><p><label class="m">Aufmerksam geworden durch <small>(nur, was der Kunde gesagt hat)</small></label><select name="quelle_kunde">' . $qopt . '</select></p><p><label class="m">Stadt (bei Bedarf korrigieren)</label><input name="stadt" value="' . h($r['stadt'] ?? '') . '" placeholder="z. B. Köln oder 44137"></p><p><label class="m">Notiz <small>(nur intern)</small></label><textarea name="notiz" placeholder="z. B. Preis genannt, Termin 26.10., Datei fehlt …">' . h($r['notiz']) . '</textarea></p>'
        . '<p><label class="m">Hinweis für den Kunden <small>(sieht er auf der Status-Seite)</small></label><textarea name="hinweis" rows="2" maxlength="500" placeholder="z. B. Montage am 12.11. um 10 Uhr">' . h($r['hinweis'] ?? '') . '</textarea></p>'
        . ($wunsch !== '' ? '<p><label style="font-weight:400"><input type="checkbox" name="wunsch_ok" value="1"> Terminwunsch erledigt</label></p>' : '')
        . '<button>Speichern</button></form></div>'
        . '<div class="k"><h2>Löschen</h2><p class="m">Auf Wunsch des Kunden oder wenn die Anfrage erledigt ist (Datenschutz).</p>'
        . ($geschuetzt ? '<div class="err">Achtung: Zu dieser Anfrage gibt es einen Auftrag bzw. eine Angebots- oder Rechnungsnummer. Geschäftsunterlagen können einer gesetzlichen Aufbewahrungspflicht unterliegen – vor dem Löschen prüfen.</div>' : '') . '<form method="post" onsubmit="return confirm(\'Anfrage endgültig löschen?\')"><input type="hidden" name="csrf" value="' . h(csrf()) . '"><input type="hidden" name="nr" value="' . h($r['nr']) . '"><input type="hidden" name="aktion" value="loeschen"><button class="btn r">Endgültig löschen</button></form></div></div></div>');
}

// ─── Übersicht ──────────────────────────────────────────────────────────
$F = filter_lesen($_GET);
$filter = $F['status']; $such = $F['q']; $reg = $F['region']; $stadt = $F['stadt'];
$treffer = filter_rows($db, $F);
$rows = array_slice($treffer, 0, 300);
$zahl = []; foreach ($db->query('SELECT status, COUNT(*) c FROM anfragen GROUP BY status') as $z) $zahl[$z['status']] = (int) $z['c'];
$offen = ($zahl['neu'] ?? 0) + ($zahl['kontakt'] ?? 0) + ($zahl['angebot'] ?? 0);
$tz = (int) $db->query("SELECT COUNT(*) FROM anfragen WHERE termin >= " . strtotime('today') . " AND status <> 'verloren'")->fetchColumn();
$alle = array_sum($zahl);
// Zahlen je Einstieg, Leistung, Angabe des Kunden und Region (über alle gespeicherten Anfragen)
$ez = []; $lz = []; $qz = []; $rz = [];
foreach ($db->query('SELECT einstieg, quelle_kunde, leistung, region, regionen FROM anfragen') as $z) {
    $e = (string) ($z['einstieg'] ?? '');
    $ez[$e !== '' ? $e : 'unbekannt'] = ($ez[$e !== '' ? $e : 'unbekannt'] ?? 0) + 1;
    if (in_array($e, ANF_WERKZEUGE, true)) $ez['werkzeuge'] = ($ez['werkzeuge'] ?? 0) + 1;
    $q = (string) ($z['quelle_kunde'] ?? ''); $q = isset(ANF_QUELLEN_KUNDE[$q]) ? $q : 'leer'; $qz[$q] = ($qz[$q] ?? 0) + 1;
    $g = leistung_gruppen((string) $z['leistung']); if (!$g) $g = ['sonst'];
    foreach ($g as $k) $lz[$k] = ($lz[$k] ?? 0) + 1;
    foreach (anf_regionen_von($z) as $k) $rz[$k] = ($rz[$k] ?? 0) + 1;
}
// Kacheln oben: die vier wichtigsten Ansichten
$kachel = static function (string $k, string $titel, int $n, string $icon) use ($filter) {
    return '<a class="tile' . ($filter === $k ? ' on' : '') . '" href="?status=' . $k . '"><span>' . $icon . '</span><b>' . $n . '</b><small>' . $titel . '</small></a>';
};
$tiles = '<div class="tiles">' . $kachel('neu', 'Neu', $zahl['neu'] ?? 0, '🔔') . $kachel('termine', 'Termine', $tz, '📅')
       . $kachel('offen', 'Offen', $offen, '📂') . $kachel('alle', 'Alle', $alle, '🗂') . '</div>';
$option = static fn(string $wert, string $text, int $n, bool $an): string => '<option value="' . h($wert) . '"' . ($an ? ' selected' : '') . '>' . h($text) . ' (' . $n . ')</option>';
// Status-Auswahl
$sopt = '';
foreach (['offen' => 'Offen (neu, Kontakt, Angebot)', 'termine' => '📅 Termine ab heute', 'alle' => 'Alle Status'] + ANF_STATUS as $k => $v) {
    $n = $k === 'offen' ? $offen : ($k === 'termine' ? $tz : ($k === 'alle' ? $alle : ($zahl[$k] ?? 0)));
    $sopt .= $option($k, $v, $n, $filter === $k);
}
// Ort-Auswahl: Regionen (inkl. aller gewählten Regionen eines Großprojekts) mit ihren Städten
$staedte = []; foreach ($db->query('SELECT stadt, region, COUNT(*) c FROM anfragen GROUP BY stadt, region ORDER BY c DESC, stadt') as $z) $staedte[(string) $z['region']][] = $z;
$oopt = '<option value="">📍 Alle Regionen und Orte</option>';
foreach (ANF_REGIONEN as $k => $v) {
    $oopt .= '<optgroup label="' . h($v) . '">' . $option('r:' . $k, $v . ' – alle', $rz[$k] ?? 0, $reg === $k && $stadt === '');
    foreach ($staedte[$k] ?? [] as $z) if ((string) $z['stadt'] !== $v) $oopt .= $option('s:' . $z['stadt'], (string) $z['stadt'], (int) $z['c'], $stadt === (string) $z['stadt']);
    $oopt .= '</optgroup>';
}
$eopt = '<option value="">🧭 Alle Einstiege</option>';
foreach (EINSTIEG_FILTER as $k => $v) $eopt .= $option($k, $v, $ez[$k] ?? 0, $F['einstieg'] === $k);
$lopt = '<option value="">🛠 Alle Leistungen</option>';
foreach (LEISTUNG_GRUPPEN as $k => [$v]) $lopt .= $option($k, $v, $lz[$k] ?? 0, $F['leistung'] === $k);
$lopt .= $option('sonst', 'Sonstige / nicht zugeordnet', $lz['sonst'] ?? 0, $F['leistung'] === 'sonst');
$qopt = '<option value="">📣 Alle Angaben „aufmerksam geworden“</option>';
foreach (ANF_QUELLEN_KUNDE as $k => $v) $qopt .= $option($k, $v, $qz[$k] ?? 0, $F['quelle'] === $k);
$qopt .= $option('leer', 'Nicht beantwortet', $qz['leer'] ?? 0, $F['quelle'] === 'leer');
$aktiv = $F['einstieg'] !== '' || $F['leistung'] !== '' || $F['quelle'] !== '' || $reg !== '' || $stadt !== '' || $such !== '';
$filterform = '<form method="get" class="filter">'
    . '<div class="such"><input name="q" value="' . h($such) . '" placeholder="Suchen: Name, Nummer, Leistung …" aria-label="Suchen"><button>Suchen</button></div>'
    . '<div class="zwei"><div><label for="f-status">Status</label><select id="f-status" name="status" onchange="this.form.submit()">' . $sopt . '</select></div>'
    . '<div><label for="f-ort">Region / Ort</label><select id="f-ort" name="ort" onchange="this.form.submit()">' . $oopt . '</select></div></div>'
    . '<div class="zwei"><div><label for="f-einstieg">Einstieg</label><select id="f-einstieg" name="einstieg" onchange="this.form.submit()">' . $eopt . '</select></div>'
    . '<div><label for="f-leistung">Leistung</label><select id="f-leistung" name="leistung" onchange="this.form.submit()">' . $lopt . '</select></div></div>'
    . '<div class="zwei"><div><label for="f-quelle">Aufmerksam geworden durch (laut Kunde)</label><select id="f-quelle" name="quelle" onchange="this.form.submit()">' . $qopt . '</select></div>'
    . '<div style="align-self:end">' . ($aktiv ? '<a class="btn l" href="anfragen.php?status=' . h(rawurlencode($filter)) . '">Filter zurücksetzen</a>' : '') . '</div></div>'
    . '<noscript><p><button>Filter anwenden</button></p></noscript></form>';
// CSV der gefilterten Liste: ohne Kontaktdaten als Link, mit Kontaktdaten nur per Knopf (POST + CSRF + Rückfrage)
$hidden = '';
foreach (['status' => $F['status'], 'q' => $F['q'], 'region' => $F['region'], 'stadt' => $F['stadt'], 'einstieg' => $F['einstieg'], 'leistung' => $F['leistung'], 'quelle' => $F['quelle']] as $k => $v) {
    if ($v !== '') $hidden .= '<input type="hidden" name="' . h($k) . '" value="' . h($v) . '">';
}
$export = '<div class="export"><span class="m">' . count($treffer) . ' Treffer · CSV:</span>'
    . '<a class="btn l" href="anfragen.php?' . h(filter_query($F, ['export' => 'csv'])) . '">ohne Kontaktdaten</a>'
    . '<form method="post" onsubmit="return confirm(\'CSV mit Namen, Telefonnummern und E-Mail-Adressen herunterladen? Datei nur auf eigenem Gerät speichern und danach löschen.\')">'
    . '<input type="hidden" name="csrf" value="' . h(csrf()) . '"><input type="hidden" name="aktion" value="export_kontakt">' . $hidden
    . '<button class="btn l" type="submit">mit Kontaktdaten …</button></form></div>';
// Liste als Karten
$tr = '';
foreach ($rows as $r) {
    $alt = time() - (int) $r['erstellt']; $warn = $r['status'] === 'neu' && empty($r['termin']) && $alt > 86400;
    $ein = (string) ($r['einstieg'] ?? ''); $mehrReg = count(anf_regionen_von($r)) > 1;
    $tr .= '<a class="karte st-' . h($r['status']) . '" href="?nr=' . h(rawurlencode($r['nr'])) . '">'
         . '<div class="oben"><b>' . h($r['nr']) . '</b>' . (!empty($r['termin_wunsch']) ? '<span class="tag" style="background:#fff4e5;color:#7a4a00">' . ($r['termin_wunsch'] === 'absagen' ? '❌ Absage' : '🔁 Verschieben') . '</span>' : '') . '<span class="tag ' . h($r['status']) . '">' . h(ANF_STATUS[$r['status']] ?? $r['status']) . '</span></div>'
         . '<div class="was">' . h($r['leistung'] !== '' ? $r['leistung'] : 'Anfrage') . '</div>'
         . '<div class="infos"><span>📍 ' . h(($r['stadt'] ?? '') . ($mehrReg ? ' + ' . (count(anf_regionen_von($r)) - 1) . ' Region(en)' : '')) . '</span>' . (!empty($r['termin']) ? '<span class="termin">📅 ' . h(anf_termin_text((int) $r['termin'])) . '</span>' : '')
         . ($ein !== '' && isset(ANF_EINSTIEGE[$ein]) ? '<span class="tag ein">' . h(ANF_EINSTIEGE[$ein]) . '</span>' : '')
         . '<span class="q">' . h($r['quelle']) . '</span></div>'
         . '<div class="unten"><span>' . h($r['name']) . ($r['firma'] ? ' · ' . h($r['firma']) : '') . '</span><span class="m">' . ($warn ? '⚠️ ' : '') . date('d.m. H:i', (int) $r['erstellt']) . '</span></div></a>';
}
seite('Übersicht', (isset($_GET['geloescht']) ? '<div class="ok">Anfrage ' . h((string) $_GET['geloescht']) . ' gelöscht.</div>' : '')
    . $tiles . '<div class="k">' . $filterform . $export . '</div>'
    . ($tr ? '<div class="liste">' . $tr . '</div><p class="m">⚠️ = seit über 24 Stunden unbeantwortet · ' . count($rows) . (count($treffer) > count($rows) ? ' von ' . count($treffer) : '') . ' Anfrage(n)</p>' : '<div class="k"><p class="m">Keine Anfragen in dieser Ansicht.</p></div>'));
