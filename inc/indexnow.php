<?php
/**
 * IndexNow – geänderte Seiten an Bing & Co. melden (gemeinsame Logik).
 *
 * Genutzt von /indexnow.php (von Hand im Browser) und von cron.php (automatisch,
 * sobald sich sitemap.xml geändert hat). Gemeldet werden nur URLs, deren <lastmod>
 * sich seit der letzten Meldung geändert hat; der Stand liegt in data/indexnow.json.
 * Der Schlüssel ist öffentlich (so verlangt es IndexNow).
 *
 * Seit 14.12.2026 (SEO-08): Nach einer Fehlantwort (z. B. 403/422/429) wird nicht alle 10 Minuten neu gesendet,
 * sondern mit steigender Wartezeit (1 h, 6 h, 24 h); nach einer erfolgreichen Meldung gilt wieder die kurze Pause.
 * Die Vollmeldung (?alle=1 in /indexnow.php) braucht den Cron-Schlüssel.
 */

declare(strict_types=1);

const INDEXNOW_HOST     = 'masar-werbeagentur.de';
const INDEXNOW_KEY      = '016f0c80ae1bc78d09f7ee8a1473682a';
const INDEXNOW_ENDPOINT = 'https://api.indexnow.org/indexnow';
const INDEXNOW_SITEMAP  = __DIR__ . '/../sitemap.xml';
const INDEXNOW_STAND    = __DIR__ . '/../data/indexnow.json';
const INDEXNOW_PAUSE    = 600;
const INDEXNOW_WARTEN   = [3600, 21600, 86400];   // Wartezeit nach dem 1., 2., ab dem 3. Fehler in Folge

/** Pause bis zum nächsten Versuch: 10 Minuten, nach Fehlern in Folge 1 h, 6 h, 24 h. */
function indexnow_pause(array $stand): int
{
    $f = (int) ($stand['fehler'] ?? 0);
    return $f <= 0 ? INDEXNOW_PAUSE : INDEXNOW_WARTEN[min($f, count(INDEXNOW_WARTEN)) - 1];
}

/**
 * @return array{status:string,urls:array<int,string>,code:int,antwort:string,zeit:int,gesamt:int,warten:int,fehler:int}
 * status: fehler_sitemap | aktuell | test | pause | gemeldet | fehler
 */
function indexnow_melden(bool $alle = false, bool $test = false): array
{
    $erg = ['status' => 'fehler_sitemap', 'urls' => [], 'code' => 0, 'antwort' => '', 'zeit' => 0, 'gesamt' => 0, 'warten' => 0, 'fehler' => 0];
    if (function_exists('anf_konfig') && !empty(anf_konfig()['vorschau'])) { $erg['status'] = 'vorschau'; return $erg; }   // Vorschau/Staging: kein IndexNow
    $xml = @simplexml_load_file(INDEXNOW_SITEMAP);
    if ($xml === false) { return $erg; }
    $aktuell = [];
    foreach ($xml->url as $u) {
        $loc = trim((string) $u->loc);
        if ($loc !== '' && parse_url($loc, PHP_URL_HOST) === INDEXNOW_HOST) { $aktuell[$loc] = trim((string) $u->lastmod); }
    }
    $stand = ['zeit' => 0, 'urls' => [], 'sitemap' => 0, 'fehler' => 0];
    if (is_readable(INDEXNOW_STAND)) {
        $d = json_decode((string) file_get_contents(INDEXNOW_STAND), true);
        if (is_array($d)) { $stand = array_merge($stand, $d); }
    }
    $neu = [];
    foreach ($aktuell as $loc => $lastmod) {
        if ($alle || !isset($stand['urls'][$loc]) || $stand['urls'][$loc] !== $lastmod) { $neu[] = $loc; }
    }
    $erg['urls'] = $neu; $erg['zeit'] = (int) $stand['zeit']; $erg['gesamt'] = count($aktuell); $erg['fehler'] = (int) $stand['fehler'];
    if (!$neu)  { $erg['status'] = 'aktuell'; indexnow_stand_sitemap($stand); return $erg; }
    if ($test)  { $erg['status'] = 'test'; return $erg; }
    $pause = indexnow_pause($stand);
    if (time() - (int) $stand['zeit'] < $pause) { $erg['status'] = 'pause'; $erg['warten'] = $pause - (time() - (int) $stand['zeit']); return $erg; }

    // max. 10.000 URLs pro Anfrage laut IndexNow
    $body = json_encode([
        'host'        => INDEXNOW_HOST,
        'key'         => INDEXNOW_KEY,
        'keyLocation' => 'https://' . INDEXNOW_HOST . '/' . INDEXNOW_KEY . '.txt',
        'urlList'     => array_values(array_slice($neu, 0, 10000)),
    ], JSON_UNESCAPED_SLASHES);

    $code = 0; $antwort = '';
    if (function_exists('curl_init')) {
        $ch = curl_init(INDEXNOW_ENDPOINT);
        curl_setopt_array($ch, [
            CURLOPT_POST => true,
            CURLOPT_POSTFIELDS => $body,
            CURLOPT_HTTPHEADER => ['Content-Type: application/json; charset=utf-8'],
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => 20,
        ]);
        $antwort = (string) curl_exec($ch);
        $code = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);
    } else {
        $ctx = stream_context_create(['http' => ['method' => 'POST', 'header' => "Content-Type: application/json; charset=utf-8\r\n", 'content' => $body, 'timeout' => 20, 'ignore_errors' => true]]);
        $antwort = (string) @file_get_contents(INDEXNOW_ENDPOINT, false, $ctx);
        if (isset($http_response_header[0]) && preg_match('/\s(\d{3})\s/', $http_response_header[0], $m)) { $code = (int) $m[1]; }
    }
    $erg['code'] = $code; $erg['antwort'] = $antwort;

    // Stand immer mit Zeit schreiben; Fehler in Folge zählen (steigende Wartezeit statt Dauerversuch alle 10 Minuten)
    $stand['zeit'] = time();
    if ($code === 200 || $code === 202) {   // 202 = angenommen, Schlüssel wird noch geprüft
        foreach ($neu as $loc) { $stand['urls'][$loc] = $aktuell[$loc]; }
        $stand['fehler'] = 0;
        $erg['status'] = 'gemeldet';
        indexnow_stand_sitemap($stand);
    } else {
        $stand['fehler'] = (int) ($stand['fehler'] ?? 0) + 1;
        $erg['status'] = 'fehler'; $erg['fehler'] = $stand['fehler']; $erg['warten'] = indexnow_pause($stand);
        @file_put_contents(INDEXNOW_STAND, json_encode($stand, JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT), LOCK_EX);
    }
    return $erg;
}

/** Merkt sich, für welchen Stand der sitemap.xml zuletzt alles gemeldet war. */
function indexnow_stand_sitemap(array $stand): void
{
    $stand['sitemap'] = (int) @filemtime(INDEXNOW_SITEMAP);
    @file_put_contents(INDEXNOW_STAND, json_encode($stand, JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT), LOCK_EX);
}

/**
 * Für cron.php: meldet nur, wenn sitemap.xml seit der letzten vollständigen Meldung neu ist.
 * Kostet im Normalfall einen Dateizugriff. Gibt eine kurze Logzeile zurück oder ''.
 */
function indexnow_auto(): string
{
    $m = (int) @filemtime(INDEXNOW_SITEMAP);
    if ($m === 0) { return ''; }
    if (is_readable(INDEXNOW_STAND)) {
        $d = json_decode((string) file_get_contents(INDEXNOW_STAND), true);
        if (is_array($d) && (int) ($d['sitemap'] ?? 0) === $m) { return ''; }
    }
    $e = indexnow_melden();
    if ($e['status'] === 'gemeldet') { return 'IndexNow: ' . count($e['urls']) . ' URL(s) gemeldet'; }
    if ($e['status'] === 'fehler')   { return 'IndexNow: Fehler ' . $e['code'] . ' (nächster Versuch in ' . (int) round($e['warten'] / 3600) . ' h)'; }
    return '';
}
