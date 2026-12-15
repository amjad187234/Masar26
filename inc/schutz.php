<?php
/**
 * Gemeinsame Schutzfunktionen der Formular- und Admin-Endpunkte – Masar Werbeagentur
 *
 * • Mengenbegrenzung in Dateien mit flock: gleichzeitige Aufrufe zählen sicher mit
 * • IP-Adressen nur als HMAC mit geheimem Salz (ein md5 der IP wäre in Sekunden zurückzurechnen)
 * • Herkunftsprüfung (Origin/Referer): Aufrufe von fremden Websites werden abgelehnt
 * • Admin-Sitzung: Cookie nur für /admin/, HttpOnly, SameSite=Strict, Secure bei HTTPS,
 *   Abmeldung nach 30 Minuten ohne Aktivität und spätestens nach 12 Stunden
 *
 * Eingebunden von inc/anfragen.php (und damit von allen Endpunkten, die es nutzen) sowie direkt
 * von kontakt.php, anfrage-log.php und bewertung.php. Alle Namen beginnen mit masar_.
 */

declare(strict_types=1);

// Fehlermeldungen nie an Besucher ausgeben (sie können Pfade oder Teile von Zugangsdaten enthalten) – nur ins Protokoll
@ini_set('display_errors', '0');
@ini_set('log_errors', '1');
// Alle Zeitangaben (E-Mails, Protokolle) in Berliner Zeit – der Server läuft auf UTC. kontakt.php baut die Mail
// vor dem Laden von inc/anfragen.php zusammen; deshalb wird die Zeitzone schon hier gesetzt.
date_default_timezone_set('Europe/Berlin');

const MASAR_HOSTS            = ['masar-werbeagentur.de', 'www.masar-werbeagentur.de'];
const MASAR_ADMIN_LEERLAUF   = 1800;    // Sekunden ohne Aktivität bis zur Abmeldung (30 Minuten)
const MASAR_ADMIN_HOECHSTENS = 43200;   // längste Sitzung (12 Stunden)

/** Geheimes Salz für IP-Schlüssel; liegt im temporären Ordner neben den Zählerdateien (nur für diesen Benutzer lesbar). */
function masar_salz(): string
{
    static $salz = null;
    if ($salz !== null) return $salz;
    $datei = sys_get_temp_dir() . '/masar_salz.txt';
    $salz = is_readable($datei) ? trim((string) @file_get_contents($datei)) : '';
    if (strlen($salz) < 32) {
        $neu = bin2hex(random_bytes(32));
        $maske = umask(0077);
        $fp = @fopen($datei, 'x');   // nur anlegen, wenn es die Datei noch nicht gibt
        if ($fp) { fwrite($fp, $neu); fclose($fp); $salz = $neu; }
        else { $da = trim((string) @file_get_contents($datei)); $salz = strlen($da) >= 32 ? $da : $neu; }
        umask($maske);
    }
    return $salz;
}

/** Nicht umkehrbarer Schlüssel (HMAC-SHA256 mit geheimem Salz) für IP-Adressen, Telefonnummern usw. */
function masar_schluessel(string $wert): string
{
    return substr(hash_hmac('sha256', $wert, masar_salz()), 0, 32);
}

/**
 * IP des Besuchers für die Mengenbegrenzung – nur REMOTE_ADDR, nie X-Forwarded-For (setzt der Besucher selbst).
 * IPv6: nur das /64-Präfix. Ein einzelner Anschluss bekommt meist ein ganzes /64-Netz und könnte sonst mit
 * wechselnden Adressen jede Begrenzung je IP umgehen. IPv4 bleibt unverändert.
 */
function masar_ip(): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? 'unbekannt');
    if (strpos($ip, ':') !== false) {
        $b = @inet_pton($ip);
        if ($b !== false && strlen($b) === 16) {
            if (strncmp($b, str_repeat("\0", 10) . "\xff\xff", 12) === 0) return (string) inet_ntop(substr($b, 12));   // ::ffff:a.b.c.d = IPv4
            return (string) inet_ntop(substr($b, 0, 8) . str_repeat("\0", 8)) . '/64';
        }
    }
    return $ip;
}

/**
 * Liest die Zeitstempel eines Zählers unter Dateisperre, lässt $tun sie ändern und speichert sie.
 * $tun bekommt die Zeitstempel im Fenster und gibt [neue Zeitstempel, Ergebnis] zurück.
 */
function masar_zeiten(string $topf, string $schluessel, int $fenster, callable $tun, $ersatz)
{
    $datei = sys_get_temp_dir() . '/masar_' . (preg_replace('/[^a-z0-9_]/', '', strtolower($topf)) ?? 'x') . '_' . masar_schluessel($topf . '|' . $schluessel) . '.txt';
    $fp = @fopen($datei, 'c+');
    if (!$fp) return $ersatz;   // ohne Schreibrecht nichts blockieren
    $ergebnis = $ersatz;
    if (flock($fp, LOCK_EX)) {
        $jetzt = time();
        $zeiten = array_values(array_filter(array_map('intval', explode(',', (string) stream_get_contents($fp))), static fn($z) => $z > $jetzt - $fenster));
        [$zeiten, $ergebnis] = $tun($zeiten, $jetzt);
        $zeiten = array_slice($zeiten, -500);
        ftruncate($fp, 0); rewind($fp); fwrite($fp, implode(',', $zeiten)); fflush($fp);
        flock($fp, LOCK_UN);
    }
    fclose($fp);
    return $ergebnis;
}

/**
 * Grenze prüfen und den Aufruf in einem Schritt zählen.
 * true = Grenze erreicht (ablehnen, wird nicht gezählt); false = erlaubt und gezählt. $anzahl: Stand danach.
 */
function masar_grenze(string $topf, string $schluessel, int $max, int $fenster, ?int &$anzahl = null): bool
{
    [$voll, $anzahl] = masar_zeiten($topf, $schluessel, $fenster, static function (array $z, int $jetzt) use ($max) {
        if (count($z) >= $max) return [$z, [true, count($z)]];
        $z[] = $jetzt;
        return [$z, [false, count($z)]];
    }, [false, 0]);
    return $voll;
}

/** Anzahl der Ereignisse im Fenster (ohne zu zählen). */
function masar_anzahl(string $topf, string $schluessel, int $fenster): int
{
    return (int) masar_zeiten($topf, $schluessel, $fenster, static fn(array $z) => [$z, count($z)], 0);
}

/** Ereignis zählen (z. B. Fehlversuch); gibt die neue Anzahl im Fenster zurück. */
function masar_buchen(string $topf, string $schluessel, int $fenster): int
{
    return (int) masar_zeiten($topf, $schluessel, $fenster, static function (array $z, int $jetzt) { $z[] = $jetzt; return [$z, count($z)]; }, 0);
}

/** Zähler leeren (z. B. nach erfolgreicher Anmeldung). */
function masar_zuruecksetzen(string $topf, string $schluessel): void
{
    masar_zeiten($topf, $schluessel, 1, static fn(array $z) => [[], null], null);
}

/** Gehört die Adresse zur eigenen Website (eigene Domain oder der aufgerufene Host)? */
function masar_eigene_url(string $url): bool
{
    $p = parse_url($url);
    if (!is_array($p) || empty($p['host'])) return false;
    $host = strtolower((string) $p['host']);
    if (in_array($host, MASAR_HOSTS, true)) return true;
    $eigen = strtolower((string) ($_SERVER['HTTP_HOST'] ?? ''));
    return $eigen !== '' && ($host . (isset($p['port']) ? ':' . $p['port'] : '') === $eigen || $host === $eigen);
}

/**
 * Herkunftsprüfung gegen Aufrufe von fremden Websites: Steht ein Origin- oder Referer-Kopf da,
 * muss er zur eigenen Website gehören („null“ aus Sandbox-Rahmen gilt als fremd).
 * Fehlen beide (manche Datenschutz-Einstellungen), wird nichts blockiert.
 */
function masar_herkunft_ok(): bool
{
    $origin = trim((string) ($_SERVER['HTTP_ORIGIN'] ?? ''));
    if ($origin !== '') return masar_eigene_url($origin);
    $referer = trim((string) ($_SERVER['HTTP_REFERER'] ?? ''));
    if ($referer !== '') return masar_eigene_url($referer);
    return true;
}

function masar_https(): bool
{
    $https = strtolower((string) ($_SERVER['HTTPS'] ?? ''));
    return ($https !== '' && $https !== 'off') || (string) ($_SERVER['SERVER_PORT'] ?? '') === '443'
        || strtolower((string) ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '')) === 'https';
}

/**
 * Startet die Sitzung der Anfragen-Übersicht (/admin/anfragen.php, /admin/ki-check.php).
 * Rückgabe true = eine Anmeldung wurde wegen Leerlauf (30 Min.) oder Höchstdauer (12 h) beendet.
 */
function masar_admin_sitzung(): bool
{
    @ini_set('session.use_strict_mode', '1');
    @ini_set('session.use_only_cookies', '1');
    @ini_set('session.use_trans_sid', '0');
    @ini_set('session.gc_maxlifetime', (string) (MASAR_ADMIN_LEERLAUF + 600));
    session_set_cookie_params(['lifetime' => 0, 'path' => '/admin/', 'secure' => masar_https(), 'httponly' => true, 'samesite' => 'Strict']);
    session_name('masar_anf');
    session_start();
    if (empty($_SESSION['ok'])) return false;
    $jetzt = time();
    $zuletzt = (int) ($_SESSION['zuletzt'] ?? 0);
    $seit = (int) ($_SESSION['seit'] ?? 0);
    if ($zuletzt === 0 || $jetzt - $zuletzt > MASAR_ADMIN_LEERLAUF || ($seit > 0 && $jetzt - $seit > MASAR_ADMIN_HOECHSTENS)) {
        $_SESSION = [];
        session_regenerate_id(true);
        return true;
    }
    $_SESSION['zuletzt'] = $jetzt;
    return false;
}
