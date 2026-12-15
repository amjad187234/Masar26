<?php
/**
 * Anfrage-Status für Kunden – zwei Wege, gleiche (begrenzte) Antwort: Status, Leistung, Stadt, Termin, Hinweis (keine Kontaktdaten):
 *  • POST {t}            persönlicher Link aus der Bestätigung (status.html#t=…): 40 Hex-Zeichen, gespeichert ist nur der
 *                        sha256-Hashwert, Vergleich zeitkonstant, gültig bis zur regulären Löschfrist der Anfrage.
 *  • POST {nr, kontakt}  wie bisher (alte Links): Anfragenummer + vollständige Telefonnummer (Schreibweise egal,
 *                        +49/0049/0 gleichwertig) oder vollständige E-Mail-Adresse der Anfrage.
 * Mit aktion = absagen|verschieben (+ text) meldet der Kunde einen Terminwunsch (Termin bleibt, bis wir ihn bearbeiten).
 *
 * Schutz: nur POST von der eigenen Website (Origin/Referer, wenn vorhanden), 20 Abfragen pro Stunde und IP (IPv6: /64).
 * Schlüssel-Weg: höchstens 10 falsche Schlüssel je IP und Stunde. Alter Weg: Fehlversuche je Anfragenummer zählen nur,
 * wenn die Eingabe plausibel ist, und je IP höchstens 5 pro Nummer und Tag – so kann niemand allein die Nummer eines
 * Kunden sperren; erst ab 20 Fehlversuchen von mehreren Anschlüssen ist der alte Weg für diese Nummer 24 h gesperrt
 * (der persönliche Link funktioniert weiter). Der Schlüssel wird nie protokolliert und nie zurückgegeben.
 */

declare(strict_types=1);

require_once __DIR__ . '/inc/anfragen.php';

header('Content-Type: application/json; charset=UTF-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');
header('Referrer-Policy: no-referrer');

const STATUS_JE_IP         = 20;     // Abfragen je Stunde und IP
const STATUS_FEHL_JE_NR    = 20;     // Fehlversuche je Anfragenummer (alle Anschlüsse zusammen) …
const STATUS_FEHL_FENSTER  = 86400;  // … in 24 Stunden
const STATUS_FEHL_NR_JE_IP = 5;      // davon höchstens so viele von einem Anschluss
const STATUS_TOKEN_FEHL_IP = 10;     // falsche persönliche Links je IP und Stunde

function antwort(array $d, int $code = 200): void { http_response_code($code); echo json_encode($d, JSON_UNESCAPED_UNICODE); exit; }

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') antwort(['fehler' => 'Methode'], 405);
if (!masar_herkunft_ok()) antwort(['fehler' => 'Nicht erlaubt.'], 403);

// Begrenzung: 20 Abfragen pro Stunde und IP (Schutz vor Durchprobieren) – vor allen gemeinsamen Zählern
if (masar_grenze('status', masar_ip(), STATUS_JE_IP, 3600)) antwort(['fehler' => 'Zu viele Abfragen. Bitte später erneut versuchen oder anrufen: 0178 514 3918.'], 429);

$d = json_decode((string) file_get_contents('php://input', false, null, 0, 4000), true);
$aktion = is_array($d) && is_string($d['aktion'] ?? null) ? $d['aktion'] : '';
$wunschText = is_array($d) && is_string($d['text'] ?? null) ? mb_substr($d['text'], 0, 500) : '';

// ─── Weg 1: persönlicher Link (Schlüssel) ─────────────────────────────
$t = is_array($d) && is_string($d['t'] ?? null) ? strtolower(trim(mb_substr($d['t'], 0, 80))) : '';
if ($t !== '') {
    if (masar_anzahl('status_t_fehl', masar_ip(), 3600) >= STATUS_TOKEN_FEHL_IP) {
        antwort(['fehler' => 'Zu viele ungültige Links. Bitte später erneut versuchen oder anrufen: 0178 514 3918.'], 429);
    }
    $r = preg_match(ANF_TOKEN_MUSTER, $t) ? anf_kunde_per_token($t) : null;
    if (!$r) {
        masar_buchen('status_t_fehl', masar_ip(), 3600);
        antwort(['fehler' => 'Dieser Link ist abgelaufen oder ungültig. Bitte Anfragenummer und Telefonnummer bzw. E-Mail-Adresse eingeben – oder rufen Sie uns an: 0178 514 3918.', 'link_ungueltig' => true], 404);
    }
    if ($aktion !== '') {
        $e = anf_termin_wunsch_r($r, $aktion, $wunschText);
        if ($e !== 'ok') antwort(['fehler' => 'Das ist online leider nicht mehr möglich. Bitte rufen Sie uns an: 0178 514 3918.'], 409);
        $st = anf_db()->prepare('SELECT * FROM anfragen WHERE id = ?'); $st->execute([(int) $r['id']]); $r = $st->fetch() ?: $r;
    }
    antwort(anf_status_daten($r));
}

// ─── Weg 2: Anfragenummer + Telefon/E-Mail (bisherige Links) ──────────
$nr = is_array($d) && is_string($d['nr'] ?? null) ? strtoupper(trim(mb_substr($d['nr'], 0, 20))) : '';
$kontakt = is_array($d) && is_string($d['kontakt'] ?? null) ? mb_substr($d['kontakt'], 0, 160) : '';
$nr_ok = (bool) preg_match(ANF_NR_MUSTER, $nr);
// Nur plausible Eingaben zählen als Fehlversuch für die Nummer (E-Mail mit @ oder mindestens 6 Ziffern)
$k = trim($kontakt);
$plausibel = $nr_ok && (str_contains($k, '@') ? (bool) filter_var($k, FILTER_VALIDATE_EMAIL) : strlen(preg_replace('/\D/', '', $k) ?? '') >= 6);
$ipNr = $nr . '|' . masar_ip();

if ($nr_ok) {
    // erst der Zähler dieses Anschlusses, dann der gemeinsame Zähler der Nummer
    if (masar_anzahl('status_nr_ip', $ipNr, STATUS_FEHL_FENSTER) >= STATUS_FEHL_NR_JE_IP) {
        antwort(['fehler' => 'Zu viele Fehlversuche für diese Anfragenummer. Bitte nutzen Sie den persönlichen Link aus Ihrer Bestätigungs-E-Mail (falls vorhanden) oder rufen Sie uns an: 0178 514 3918.'], 429);
    }
    // gilt auch für Nummern, die es nicht gibt – so verrät die Sperre nichts
    if (masar_anzahl('status_nr', $nr, STATUS_FEHL_FENSTER) >= STATUS_FEHL_JE_NR) {
        antwort(['fehler' => 'Zu viele Fehlversuche für diese Anfragenummer. Bitte nutzen Sie den persönlichen Link aus Ihrer Bestätigungs-E-Mail (falls vorhanden) oder rufen Sie uns an: 0178 514 3918.'], 429);
    }
}
$fehlversuch = static function () use ($nr, $plausibel, $ipNr): void {
    if (!$plausibel) return;
    masar_buchen('status_nr_ip', $ipNr, STATUS_FEHL_FENSTER);
    masar_buchen('status_nr', $nr, STATUS_FEHL_FENSTER);
};

// Termin verschieben/absagen: {nr, kontakt, aktion: "absagen"|"verschieben", text}
if ($aktion !== '') {
    $e = anf_termin_wunsch($nr, $kontakt, $aktion, $wunschText);
    if ($e === 'nicht_gefunden') { $fehlversuch(); antwort(['fehler' => 'Keine Anfrage gefunden.'], 404); }
    if ($e !== 'ok') antwort(['fehler' => 'Das ist online leider nicht mehr möglich. Bitte rufen Sie uns an: 0178 514 3918.'], 409);
}
$r = anf_status_kunde($nr, $kontakt);
if (!$r) {
    $fehlversuch();
    antwort(['fehler' => 'Keine Anfrage gefunden. Bitte Anfragenummer (z. B. ANF-2026-0012) und die vollständige Telefonnummer oder E-Mail-Adresse aus Ihrer Anfrage prüfen.'], 404);
}
antwort($r);
