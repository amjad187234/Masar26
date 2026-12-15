<?php
/**
 * Gemeinsame Hilfen der Verwaltungsseiten – Masar Werbeagentur
 * (/admin/projekte.php, /admin/preise.php, /admin/kalkulation.php)
 *
 * • Anmeldung: dieselbe Sitzung wie /admin/anfragen.php (masar_admin_sitzung() aus inc/schutz.php,
 *   Abmeldung nach 30 Min. ohne Aktivität bzw. nach 12 h). Es gibt KEINE zweite Anmeldung – ohne gültige
 *   Sitzung geht es zur Anmeldung auf /admin/anfragen.php.
 * • CSRF: derselbe Schlüssel $_SESSION['csrf'] wie in anfragen.php, dazu Herkunftsprüfung (Origin/Referer).
 * • Kopfzeilen: noindex, kein Zwischenspeichern (no-store), kein Einbetten, kein Referer, strenge CSP (kein JavaScript).
 * • Datenbanken (alle im gesperrten Ordner data/, nicht im Git):
 *     data/anfragen.sqlite      – Anfragen (inc/anfragen.php) + Tabelle projekt (inc/projekt.php, nur ergänzend)
 *     data/preise-admin.sqlite  – Preisentwürfe, Versionen, Freigaben, Verlauf (nur öffentliche Verkaufspreise)
 *     data/kalkulation.sqlite   – PRIVAT: Kosten und Margen; nie in öffentliche Dateien, nie ohne Anmeldung ausgeben
 *
 * Alle Namen beginnen mit vw_.
 */

declare(strict_types=1);

require_once __DIR__ . '/anfragen.php';     // bindet inc/schutz.php ein (keine Fehlerausgabe im Browser)
require_once __DIR__ . '/kalkulation.php';  // reine Rechenfunktionen (Beträge, Prozent, Euro-Format)

const VW_DATEN       = __DIR__ . '/../data';
const VW_PREISLISTE  = __DIR__ . '/../tools/preise/preisliste.json';
const VW_SEITEN      = ['projekte.php' => 'Projekte', 'preise.php' => 'Preise', 'kalkulation.php' => 'Kalkulation'];

/** Kopfzeilen + Sitzung. Ohne Anmeldung → Anmeldeseite der Anfragen-Übersicht. */
function vw_start(): void
{
    header('X-Robots-Tag: noindex, nofollow');
    header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0');
    header('Pragma: no-cache');
    header('X-Frame-Options: DENY');
    header('X-Content-Type-Options: nosniff');
    // same-origin statt no-referrer: Bei no-referrer schicken Browser bei eigenen POSTs „Origin: null“,
    // und vw_post() würde jedes Formular ablehnen (Review SEC2-01). Fremde Seiten bekommen weiterhin keinen Referer.
    header('Referrer-Policy: same-origin');
    header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
    masar_admin_sitzung();
    $k = anf_konfig();
    if (anf_konfig_fehler() !== '' || (string) ($k['admin_pass_hash'] ?? '') === '' || empty($_SESSION['ok'])) {
        // zurueck = Seite nach der Anmeldung (anfragen.php darf ihn nur gegen die Liste VW_SEITEN verwenden)
        $seite = basename((string) ($_SERVER['SCRIPT_NAME'] ?? ''));
        header('Location: /admin/anfragen.php' . (isset(VW_SEITEN[$seite]) ? '?zurueck=' . rawurlencode($seite) : ''));
        exit;
    }
}

function vw_h($s): string
{
    return htmlspecialchars((string) $s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

/** CSRF-Schlüssel – derselbe wie in /admin/anfragen.php. */
function vw_csrf(): string
{
    if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = bin2hex(random_bytes(24));
    return (string) $_SESSION['csrf'];
}

function vw_csrf_feld(): string
{
    return '<input type="hidden" name="csrf" value="' . vw_h(vw_csrf()) . '">';
}

/**
 * Herkunft eines Verwaltungs-POSTs: wie masar_herkunft_ok(); „Origin: null“ (z. B. bei strengen
 * Datenschutz-Einstellungen des Browsers) gilt nur dann als eigen, wenn der Browser selbst
 * „Sec-Fetch-Site: same-origin“ meldet. CSRF-Schlüssel und SameSite=Strict bleiben Pflicht.
 */
function vw_herkunft_ok(): bool
{
    $origin = trim((string) ($_SERVER['HTTP_ORIGIN'] ?? ''));
    if ($origin === 'null' && trim((string) ($_SERVER['HTTP_REFERER'] ?? '')) === '') {
        return strtolower(trim((string) ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? ''))) === 'same-origin';
    }
    return masar_herkunft_ok();
}

/** true = POST mit gültigem CSRF-Schlüssel und eigener Herkunft. Ungültige POSTs werden mit 403 beendet. */
function vw_post(): bool
{
    if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') return false;
    $ok = isset($_POST['csrf']) && is_string($_POST['csrf']) && hash_equals(vw_csrf(), $_POST['csrf']) && vw_herkunft_ok();
    if (!$ok) {
        http_response_code(403);
        vw_seite('Abgelehnt', '<div class="err"><b>Sicherheitsprüfung fehlgeschlagen.</b> Das Formular war abgelaufen oder kam nicht von dieser Seite. '
            . 'Bitte die Seite neu laden und noch einmal versuchen.</div><p><a class="btn l" href="' . vw_h(basename((string) ($_SERVER['SCRIPT_NAME'] ?? 'projekte.php'))) . '">Zurück</a></p>', '');
    }
    return true;
}

/** Text-Feld aus POST/GET (getrimmt, auf $max Zeichen gekürzt, Steuerzeichen außer Zeilenumbruch entfernt). */
function vw_feld(array $quelle, string $name, int $max = 200): string
{
    $v = $quelle[$name] ?? '';
    if (!is_string($v)) return '';
    $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
    return mb_substr(trim($v), 0, $max);
}

/** Feld, das ein Array sein soll (z. B. name="wert[berlin]") – sonst []. */
function vw_arr($v): array
{
    return is_array($v) ? $v : [];
}

/** Kurzmeldung für die nächste Seite (nach Weiterleitung). */
function vw_meldung(string $text, bool $fehler = false): void
{
    $_SESSION['vw_meldung'] = [$text, $fehler];
}

function vw_meldung_html(): string
{
    if (empty($_SESSION['vw_meldung'])) return '';
    [$t, $f] = $_SESSION['vw_meldung'];
    unset($_SESSION['vw_meldung']);
    return '<div class="' . ($f ? 'err' : 'ok') . '">' . vw_h($t) . '</div>';
}

function vw_weiter(string $url): void
{
    header('Location: ' . $url, true, 303);
    exit;
}

/** SQLite-Verbindung zu einer eigenen Datei in data/ (ohne WAL: eine einzige Datei, einfach zu sichern). */
function vw_pdo(string $datei): ?PDO
{
    if (!class_exists('PDO') || !in_array('sqlite', PDO::getAvailableDrivers(), true)) return null;
    if (!preg_match('/^[a-z0-9-]+\.sqlite$/', $datei)) return null;
    try {
        $pdo = new PDO('sqlite:' . VW_DATEN . '/' . $datei, null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
        $pdo->exec('PRAGMA busy_timeout = 5000');
        return $pdo;
    } catch (Throwable $e) {
        error_log('Verwaltung DB ' . $datei . ': ' . $e->getMessage());
        return null;
    }
}

/** Spaltennamen einer Tabelle ([] wenn es sie nicht gibt). */
function vw_spalten(PDO $db, string $tabelle): array
{
    if (!preg_match('/^[a-z_]+$/', $tabelle)) return [];
    try { return array_column($db->query('PRAGMA table_info(' . $tabelle . ')')->fetchAll(), 'name'); }
    catch (Throwable $e) { return []; }
}

// ─── Private Kalkulationen (data/kalkulation.sqlite) ─────────────────────
// Kosten und Margen sind vertraulich: Diese Datenbank wird nur von den angemeldeten Verwaltungsseiten gelesen.

function vw_kalk_db(): ?PDO
{
    static $db = null;
    if ($db instanceof PDO) return $db;
    $db = vw_pdo('kalkulation.sqlite');
    if (!$db) return null;
    try {
        $db->exec('CREATE TABLE IF NOT EXISTS kalkulation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titel TEXT NOT NULL DEFAULT "",
            anfrage_id INTEGER,
            produkt_id TEXT DEFAULT "",
            region TEXT DEFAULT "",
            eingabe TEXT NOT NULL,
            kosten_cent INTEGER NOT NULL DEFAULT 0,
            verkauf_cent INTEGER NOT NULL DEFAULT 0,
            marge_bp INTEGER NOT NULL DEFAULT 0,
            notiz TEXT DEFAULT "",
            archiviert INTEGER NOT NULL DEFAULT 0,
            erstellt INTEGER NOT NULL,
            geaendert INTEGER NOT NULL
        )');
        $db->exec('CREATE INDEX IF NOT EXISTS i_kalk_anfrage ON kalkulation(anfrage_id)');
        $db->exec('CREATE TABLE IF NOT EXISTS einstellung (k TEXT PRIMARY KEY, v TEXT NOT NULL)');
    } catch (Throwable $e) {
        error_log('Kalkulation DB: ' . $e->getMessage());
        $db = null;
    }
    return $db;
}

/** Prozentwert aus der privaten kontakt-config.php (z. B. 'kalk_zielmarge_prozent') → Basispunkte oder null. */
function vw_cfg_prozent_bp(string $schluessel): ?int
{
    $v = anf_konfig()[$schluessel] ?? null;
    if ($v === null || $v === '') return null;
    [$bp] = kalk_prozent((string) $v, KALK_MARGE_MAX_BP);
    return $bp;
}

/** Ziel-Marge in Basispunkten: zuerst die Einstellung auf /admin/kalkulation.php, sonst 'kalk_zielmarge_prozent' aus der
 *  privaten kontakt-config.php, sonst 0 (= nicht festgelegt). Kein geschäftlicher Wert im Code. */
function vw_ziel_marge_bp(): int
{
    $cfg = vw_cfg_prozent_bp('kalk_zielmarge_prozent') ?? KALK_MARGE_STANDARD_BP;
    $db = vw_kalk_db();
    if (!$db) return $cfg;
    $v = $db->query("SELECT v FROM einstellung WHERE k = 'ziel_marge_bp'")->fetchColumn();
    $bp = $v === false ? $cfg : (int) $v;
    return ($bp >= 0 && $bp <= KALK_MARGE_MAX_BP) ? $bp : $cfg;
}

/** Warnschwelle in Basispunkten aus der privaten kontakt-config.php ('kalk_warnschwelle_prozent'), sonst null. */
function vw_warnschwelle_bp(): ?int
{
    return vw_cfg_prozent_bp('kalk_warnschwelle_prozent');
}

function vw_kalk_holen(int $id): ?array
{
    $db = vw_kalk_db();
    if (!$db || $id <= 0) return null;
    $st = $db->prepare('SELECT * FROM kalkulation WHERE id = ?');
    $st->execute([$id]);
    $r = $st->fetch();
    return $r ?: null;
}

// ─── Öffentliche Preisliste (nur lesen) ──────────────────────────────────

/** tools/preise/preisliste.json, wie ausgeliefert (nur lesen). null = fehlt oder ungültig. */
function vw_preisliste(): ?array
{
    static $d = false;
    if ($d !== false) return $d;
    $d = null;
    if (is_readable(VW_PREISLISTE)) {
        $j = json_decode((string) file_get_contents(VW_PREISLISTE), true);
        if (is_array($j) && isset($j['preise']) && is_array($j['preise'])) $d = $j;
    }
    return $d;
}

/** Netto-Listenpreis (ganze Euro) eines Produkts in einer Region nach den Regeln von tools/preise/preise.py (Hamburg wie NRW, Brandenburg wie Berlin). */
function vw_listenpreis(?array $liste, string $id, string $region): ?int
{
    if (!$liste) return null;
    foreach ($liste['preise'] as $p) {
        if (($p['id'] ?? '') !== $id) continue;
        $n = $p['netto'] ?? [];
        if (isset($n['alle'])) return (int) $n['alle'];
        $basis = $liste['regionen'][$region]['wie'] ?? $region;
        return isset($n[$basis]) ? (int) $n[$basis] : null;
    }
    return null;
}

/** Brutto wie tools/seo/brutto.py für ganze Euro: netto × 1,19 (exakt in Cent). */
function vw_brutto_text(int $netto_euro, int $mwst = KALK_MWST_PROZENT): string
{
    return kalk_euro(kalk_brutto_cent($netto_euro * 100, $mwst), false);
}

// ─── Seitenrahmen ────────────────────────────────────────────────────────

function vw_seite(string $titel, string $inhalt, string $aktiv): void
{
    $nav = '<a href="anfragen.php">Anfragen</a>';
    foreach (VW_SEITEN as $datei => $name) $nav .= '<a href="' . $datei . '"' . ($aktiv === $datei ? ' class="on" aria-current="page"' : '') . '>' . $name . '</a>';
    $nav .= '<a href="anfragen.php?abmelden=1">Abmelden</a>';
    echo '<!DOCTYPE html><html lang="de"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
       . '<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="same-origin"><title>' . vw_h($titel) . ' | Masar Verwaltung</title><style>'
       . ':root{--n:#132e50;--t:#58d0bd;--ti:#177567;--b:#dce6ee;--m:#5a7070;--bg:#f4f7fa;--w:#7a4a00}'
       . '*{box-sizing:border-box}body{margin:0;font-family:Arial,Helvetica,sans-serif;background:var(--bg);color:var(--n);font-size:15px}'
       . 'header{background:var(--n);color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}'
       . 'header b{color:var(--t);letter-spacing:.5px}header nav{display:flex;flex-wrap:wrap;gap:4px 14px}header a{color:#fff;font-size:14px}header a.on{color:var(--t);font-weight:700}'
       . 'main{max-width:1100px;margin:0 auto;padding:18px 16px}.k{background:#fff;border:1px solid var(--b);border-radius:12px;padding:18px;margin-bottom:16px}'
       . 'h1{font-size:22px;margin:0 0 12px}h2{font-size:17px;margin:0 0 10px}h3{font-size:15px;margin:14px 0 8px}'
       . '.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}table{width:100%;border-collapse:collapse}'
       . '.hw details.hw-g{border-top:1px solid #f0d39a;padding:6px 0}.hw details.hw-g:first-of-type{margin-top:8px}.hw summary{cursor:pointer;font-weight:600;padding:4px 0}'
       . '.hw .hw-n{display:inline-block;min-width:22px;padding:0 6px;border-radius:10px;background:#f0a020;color:#fff;font-size:12px;text-align:center;margin-left:4px}'
       . '.hw .hw-t{margin:4px 0 6px;font-size:13px}.hw ul{margin:4px 0 4px 18px;padding:0}'
       . '.tw table.vgl th:first-child,.tw table.vgl td:first-child{position:sticky;left:0;background:#fff;z-index:1;box-shadow:1px 0 0 #e3ebeb}.vgl-tipp{display:none}'
       . '@media(max-width:700px){table.vgl{font-size:12.5px}table.vgl th,table.vgl td{white-space:nowrap}table.vgl td:first-child,table.vgl th:first-child{white-space:normal;min-width:118px;max-width:150px}.vgl-tipp{display:block}}'
       . 'th,td{text-align:left;padding:8px 7px;border-bottom:1px solid var(--b);vertical-align:top;font-size:14px}th{font-size:12px;text-transform:uppercase;color:var(--m)}'
       . 'td.r,th.r{text-align:right;white-space:nowrap}a{color:var(--ti)}.m{color:var(--m);font-size:13px}'
       . '.tag{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:700;background:#e8f8f5;color:var(--ti)}'
       . '.tag.w{background:#fff4e5;color:var(--w)}.tag.r{background:#f3e6e6;color:#8a3030}.tag.g{background:#e6eef7;color:var(--n)}'
       . 'input,select,textarea{font:inherit;padding:9px 11px;border:1px solid var(--b);border-radius:8px;width:100%;background:#fff;color:var(--n)}'
       . 'input[type=checkbox],input[type=radio]{width:auto}textarea{min-height:90px}label{display:block;font-size:13px;color:var(--m);margin:0 0 4px}'
       . 'button,.btn{display:inline-flex;align-items:center;gap:.4rem;border:0;border-radius:8px;padding:10px 14px;font:700 14px Arial;cursor:pointer;background:var(--n);color:#fff;text-decoration:none}'
       . '.btn.l,button.l{background:#fff;color:var(--n);border:1px solid var(--b)}.btn.r,button.r{background:#b3261e}'
       . '.row{display:flex;gap:10px;flex-wrap:wrap;align-items:end}.row>*{flex:1;min-width:150px}.row>.schmal{flex:0 0 auto;min-width:0}'
       . '.ok{background:#e8f8f5;border:1px solid var(--t);padding:10px 12px;border-radius:8px;margin-bottom:12px}'
       . '.err{background:#fbeaea;border:1px solid #e3a0a0;padding:10px 12px;border-radius:8px;margin-bottom:12px}'
       . '.warn{background:#fff4e5;border:1px solid #f0a020;color:var(--w);padding:10px 12px;border-radius:8px;margin-bottom:12px}'
       . '.warn ul,.err ul{margin:6px 0 0 18px;padding:0}.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px}'
       . '.tile{background:#fff;border:1px solid var(--b);border-radius:12px;padding:12px 8px;text-align:center;text-decoration:none;color:var(--n)}'
       . '.tile b{display:block;font-size:24px;line-height:1.2}.tile small{font-size:12px;color:var(--m);font-weight:700;text-transform:uppercase;letter-spacing:.4px}'
       . '.grid{display:grid;grid-template-columns:2fr 1fr;gap:16px}.grid>*{min-width:0}.zwei{display:grid;grid-template-columns:1fr 1fr;gap:10px}'
       . '.summe td{font-weight:700}.neg{color:#8a3030;font-weight:700}.pos{color:var(--ti);font-weight:700}code{font-size:13px}'
       . '@media(max-width:800px){.grid{grid-template-columns:1fr}}@media(max-width:560px){.tiles{grid-template-columns:repeat(2,1fr)}.zwei{grid-template-columns:1fr}th,td{padding:7px 5px}}'
       . '</style></head><body><header><div><b>MASAR</b> · Verwaltung</div><nav>' . $nav . '</nav></header><main>'
       . vw_meldung_html() . $inhalt . '</main></body></html>';
    exit;
}

/** JSON als Download (nur für angemeldete Verwaltungsseiten). */
function vw_json_download(string $dateiname, array $daten): void
{
    $dateiname = preg_replace('/[^A-Za-z0-9._-]/', '_', $dateiname) ?? 'export.json';
    header('Content-Type: application/json; charset=UTF-8');
    header('Content-Disposition: attachment; filename="' . $dateiname . '"');
    header('X-Content-Type-Options: nosniff');
    header('Cache-Control: no-store');
    echo json_encode($daten, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

/** Datum aus <input type="date"> (JJJJ-MM-TT) → Zeitstempel 00:00 Berliner Zeit; '' → null; ungültig → false. */
function vw_datum(string $s)
{
    $s = trim($s);
    if ($s === '') return null;
    if (!preg_match('/^(\d{4})-(\d{2})-(\d{2})$/', $s, $m) || !checkdate((int) $m[2], (int) $m[3], (int) $m[1])) return false;
    $ts = strtotime($s . ' 00:00:00');
    return $ts === false ? false : $ts;
}

function vw_datum_text(?int $ts, bool $zeit = false): string
{
    return $ts ? date($zeit ? 'd.m.Y, H:i' : 'd.m.Y', $ts) : '–';
}
