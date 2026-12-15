<?php
/**
 * Private Projektkalkulation – reine Rechenfunktionen (ohne Datenbank, ohne Ausgabe) – Masar Werbeagentur
 *
 * Verkaufspreis (netto) = Kosten gesamt / (1 − Zielmarge)
 *   • Zielmarge = Anteil des Gewinns am Netto-Verkaufspreis (Handelsspanne), nicht Aufschlag auf die Kosten.
 *     Synthetisches Beispiel: 50 % Marge = 100 % Aufschlag; 500 € Kosten / 0,5 = 1.000 € netto.
 *   • Alle Beträge in Cent (ganze Zahlen), Prozentwerte in Basispunkten (5000 = 50 %) – keine Rundungsfehler.
 *   • Verkaufspreis wird auf den Cent AUFGERUNDET (sonst läge die Marge knapp unter dem Ziel),
 *     der „glatte“ Vorschlag auf volle Euro ebenfalls aufgerundet.
 *   • Brutto wie tools/seo/brutto.py: netto × 1,19, kaufmännisch auf den Cent gerundet.
 *   • Zielmarge und Warnschwelle stehen NUR in der privaten kontakt-config.php ('kalk_zielmarge_prozent',
 *     'kalk_warnschwelle_prozent') bzw. in der Verwaltung – keine geschäftlichen Werte im Repository.
 *
 * VERTRAULICH: Ergebnisse dieser Funktionen (Kosten, Margen) nur in den angemeldeten Verwaltungsseiten zeigen –
 * nie in öffentliche Seiten, llms.txt, preise.md, JSON-LD, Exporte für die Website oder das Repository.
 * Unit-Tests: php …/verwaltung/test_kalkulation.php (Testordner außerhalb des Repositorys).
 * Alle Namen beginnen mit kalk_ bzw. KALK_.
 */

declare(strict_types=1);

const KALK_POSTEN = [
    'produktion' => 'Externe Produktion (Partnerwerkstatt)',
    'montage'    => 'Externe Montage (Partnerbetrieb)',
    'design'     => 'Gestaltung / Design',
    'projekt'    => 'Projektmanagement',
    'reise'      => 'Fahrt / Reise',
    'lieferung'  => 'Lieferung / Versand',
    'geraet'     => 'Geräte (z. B. Hebebühne, Gerüst)',
    'sonstiges'  => 'Sonstige Kosten',
];
const KALK_MARGE_STANDARD_BP = 0;          // kein Startwert im Code – Zielmarge aus kontakt-config.php oder /admin/kalkulation.php
const KALK_MARGE_MAX_BP      = 9000;       // 90 %
const KALK_RISIKO_MAX_BP     = 10000;      // Risikozuschlag höchstens 100 % der Kosten
const KALK_BETRAG_MAX_CENT   = 1000000000; // 10 Mio. € je Feld
const KALK_MWST_PROZENT      = 19;

/**
 * Betrag aus Formulartext → [Cent|null, Fehler|null]. '' = nicht erfasst (null, kein Fehler).
 * Erlaubt: „650“, „650,50“, „1.234,56“, „1234.56“, „1 234,56 €“. „1.234“ = 1234 € (Tausenderpunkt).
 */
function kalk_betrag($wert): array
{
    if ($wert === null) return [null, null];
    if (is_int($wert)) return $wert < 0 ? [null, 'Betrag darf nicht negativ sein.'] : [$wert * 100, null];
    $s = trim(str_replace(['€', "\u{00A0}", "\u{202F}", ' '], '', (string) $wert));
    if ($s === '') return [null, null];
    if ($s[0] === '-') return [null, 'Betrag darf nicht negativ sein.'];
    if ($s[0] === '+') $s = substr($s, 1);
    if (str_contains($s, ',') && str_contains($s, '.')) {
        if (strrpos($s, ',') < strrpos($s, '.')) return [null, 'Bitte Dezimalkomma verwenden (z. B. 1.234,56).'];
        if (!preg_match('/^\d{1,3}(\.\d{3})+,\d+$/', $s)) return [null, 'Betrag nicht lesbar.'];
        $s = str_replace(['.', ','], ['', '.'], $s);
    } elseif (str_contains($s, ',')) {
        $s = str_replace(',', '.', $s);
    } elseif (preg_match('/^\d{1,3}(\.\d{3})+$/', $s)) {
        $s = str_replace('.', '', $s);   // 1.234 = Tausenderpunkt
    }
    if (!preg_match('/^(\d+)(?:\.(\d+))?$/', $s, $m)) return [null, 'Betrag nicht lesbar.'];
    $nach = $m[2] ?? '';
    if (strlen($nach) > 2) return [null, 'Höchstens zwei Nachkommastellen.'];
    if (strlen($m[1]) > 9) return [null, 'Betrag zu groß.'];
    $cent = (int) $m[1] * 100 + (int) str_pad($nach, 2, '0');
    if ($cent > KALK_BETRAG_MAX_CENT) return [null, 'Betrag zu groß.'];
    return [$cent, null];
}

/** Prozent aus Formulartext („35“, „35,5“, „35.5 %“) → [Basispunkte|null, Fehler|null] im Bereich 0 … $max_bp. */
function kalk_prozent($wert, int $max_bp = KALK_MARGE_MAX_BP): array
{
    if ($wert === null) return [null, null];
    $s = trim(str_replace(['%', ' ', "\u{00A0}"], '', (string) $wert));
    if ($s === '') return [null, null];
    if ($s[0] === '-') return [null, 'Prozentwert darf nicht negativ sein.'];
    $s = str_replace(',', '.', $s);
    if (!preg_match('/^(\d{1,3})(?:\.(\d{1,2}))?$/', $s, $m)) return [null, 'Prozentwert nicht lesbar (höchstens zwei Nachkommastellen).'];
    $bp = (int) $m[1] * 100 + (int) str_pad($m[2] ?? '', 2, '0');
    if ($bp > $max_bp) return [null, 'Prozentwert muss zwischen 0 und ' . kalk_prozent_text($max_bp) . ' liegen.'];
    return [$bp, null];
}

/** Verkaufspreis netto in Cent = ⌈Kosten / (1 − Marge)⌉. */
function kalk_verkauf_cent(int $kosten_cent, int $marge_bp): int
{
    if ($kosten_cent <= 0) return 0;
    $marge_bp = max(0, min(KALK_MARGE_MAX_BP, $marge_bp));
    $nenner = 10000 - $marge_bp;
    return intdiv($kosten_cent * 10000 + $nenner - 1, $nenner);
}

/** Brutto in Cent: netto × (100 + MwSt) / 100, kaufmännisch gerundet (wie tools/seo/brutto.py). */
function kalk_brutto_cent(int $netto_cent, int $mwst = KALK_MWST_PROZENT): int
{
    $x = $netto_cent * (100 + $mwst);
    return $x >= 0 ? intdiv($x + 50, 100) : -intdiv(-$x + 50, 100);
}

/** Marge in Basispunkten bei gegebenem Preis: (Preis − Kosten) / Preis (gerundet). null bei Preis 0. */
function kalk_marge_bp(int $preis_cent, int $kosten_cent): ?int
{
    if ($preis_cent <= 0) return null;
    return (int) round(($preis_cent - $kosten_cent) * 10000 / $preis_cent);
}

/** „1.234,56 €“ (bzw. „1.234 €“ ohne Cent, wenn $immer_cent = false und der Betrag glatt ist). */
function kalk_euro(int $cent, bool $immer_cent = true): string
{
    $neg = $cent < 0; $cent = abs($cent);
    $ganz = number_format(intdiv($cent, 100), 0, ',', '.');
    $rest = $cent % 100;
    $t = ($immer_cent || $rest !== 0) ? $ganz . ',' . str_pad((string) $rest, 2, '0', STR_PAD_LEFT) : $ganz;
    return ($neg ? '−' : '') . $t . ' €';
}

/** 5000 → „50 %“, 5050 → „50,5 %“, 5025 → „50,25 %“. */
function kalk_prozent_text(int $bp): string
{
    $neg = $bp < 0; $bp = abs($bp);
    $t = (string) intdiv($bp, 100);
    $r = $bp % 100;
    if ($r !== 0) $t .= ',' . rtrim(str_pad((string) $r, 2, '0', STR_PAD_LEFT), '0');
    return ($neg ? '−' : '') . $t . ' %';
}

/**
 * Formulareingaben prüfen und umwandeln.
 * $roh: posten[<schlüssel>] (Text), risiko_art ('prozent'|'betrag'), risiko (Text), marge (Text, leer = $standard_bp),
 *       menge (Text, Standard 1), angebot (Text, optional: geplanter Angebotspreis netto)
 * Rückgabe: ['posten' => [schlüssel => Cent|null], 'risiko_art', 'risiko' (bp oder Cent), 'marge_bp', 'menge_milli', 'angebot_cent', 'fehler' => [..]]
 */
function kalk_eingabe(array $roh, int $standard_bp = KALK_MARGE_STANDARD_BP): array
{
    $e = ['posten' => [], 'risiko_art' => 'prozent', 'risiko' => 0, 'marge_bp' => $standard_bp, 'menge_milli' => 1000, 'angebot_cent' => null, 'fehler' => []];
    $posten = is_array($roh['posten'] ?? null) ? $roh['posten'] : [];
    foreach (KALK_POSTEN as $k => $titel) {
        [$c, $f] = kalk_betrag(isset($posten[$k]) && is_scalar($posten[$k]) ? (string) $posten[$k] : '');
        if ($f !== null) $e['fehler'][] = $titel . ': ' . $f;
        $e['posten'][$k] = $c;
    }
    $e['risiko_art'] = ($roh['risiko_art'] ?? '') === 'betrag' ? 'betrag' : 'prozent';
    $rw = isset($roh['risiko']) && is_scalar($roh['risiko']) ? (string) $roh['risiko'] : '';
    if ($e['risiko_art'] === 'betrag') { [$v, $f] = kalk_betrag($rw); }
    else { [$v, $f] = kalk_prozent($rw, KALK_RISIKO_MAX_BP); }
    if ($f !== null) $e['fehler'][] = 'Risikozuschlag: ' . $f;
    $e['risiko'] = $v ?? 0;
    $mw = isset($roh['marge']) && is_scalar($roh['marge']) ? (string) $roh['marge'] : '';
    [$bp, $f] = kalk_prozent($mw, KALK_MARGE_MAX_BP);
    if ($f !== null) $e['fehler'][] = 'Zielmarge: ' . $f;
    $e['marge_bp'] = $bp ?? $standard_bp;
    // Menge wie Beträge lesen (Review PD-R09): „1.000“ = Tausenderpunkt (tausend), „1,5“ und „1.000,5“ mit Dezimalkomma
    $mg = trim(str_replace(["\u{00A0}", "\u{202F}", ' '], '', isset($roh['menge']) && is_scalar($roh['menge']) ? (string) $roh['menge'] : ''));
    if (str_contains($mg, ',') && str_contains($mg, '.')) {
        $mg = preg_match('/^\d{1,3}(\.\d{3})+,\d+$/', $mg) ? str_replace(['.', ','], ['', '.'], $mg) : 'x';   // sonst unlesbar → Fehler
    } elseif (str_contains($mg, ',')) {
        $mg = str_replace(',', '.', $mg);
    } elseif (preg_match('/^\d{1,3}(\.\d{3})+$/', $mg)) {
        $mg = str_replace('.', '', $mg);
    }
    if ($mg !== '') {
        if (!preg_match('/^(\d{1,6})(?:\.(\d{1,3}))?$/', $mg, $m) || ((int) $m[1] === 0 && (int) ($m[2] ?? 0) === 0)) $e['fehler'][] = 'Menge: bitte eine Zahl größer 0 (höchstens drei Nachkommastellen).';
        else $e['menge_milli'] = (int) $m[1] * 1000 + (int) str_pad($m[2] ?? '', 3, '0');
    }
    [$ac, $f] = kalk_betrag(isset($roh['angebot']) && is_scalar($roh['angebot']) ? (string) $roh['angebot'] : '');
    if ($f !== null) $e['fehler'][] = 'Geplanter Angebotspreis: ' . $f;
    $e['angebot_cent'] = $ac;
    return $e;
}

/**
 * Rechnen. $e = Ergebnis von kalk_eingabe() (oder gespeicherte Eingabe).
 * $listen_euro: aktueller öffentlicher Listenpreis netto (ganze Euro, je Einheit) oder null; $preisart 'ab'|'mindest'|'fest'.
 * $ziel_bp: eingestellte Zielmarge (für die Warnung „Marge unter Ziel“; 0 = nicht festgelegt, keine Zielwarnung).
 * $warn_bp: Warnschwelle aus der privaten Konfiguration (null = keine); darunter erscheint ein deutlicher Hinweis.
 */
function kalk_rechnen(array $e, ?int $listen_euro = null, string $preisart = 'ab', int $ziel_bp = KALK_MARGE_STANDARD_BP, ?int $warn_bp = null): array
{
    $posten = [];
    $zwischen = 0; $fehlend = [];
    foreach (KALK_POSTEN as $k => $titel) {
        $c = $e['posten'][$k] ?? null;
        $posten[$k] = $c;
        if ($c === null) $fehlend[] = $titel; else $zwischen += (int) $c;
    }
    $risiko = ($e['risiko_art'] ?? 'prozent') === 'betrag'
        ? (int) ($e['risiko'] ?? 0)
        : intdiv($zwischen * (int) ($e['risiko'] ?? 0) + 5000, 10000);   // kaufmännisch gerundet
    $kosten = $zwischen + $risiko;
    $marge = max(0, min(KALK_MARGE_MAX_BP, (int) ($e['marge_bp'] ?? KALK_MARGE_STANDARD_BP)));
    $verkauf = kalk_verkauf_cent($kosten, $marge);
    $r = [
        'posten' => $posten, 'zwischensumme_cent' => $zwischen, 'risiko_cent' => $risiko, 'kosten_cent' => $kosten,
        'marge_bp' => $marge, 'verkauf_netto_cent' => $verkauf, 'verkauf_brutto_cent' => kalk_brutto_cent($verkauf),
        'mwst_cent' => kalk_brutto_cent($verkauf) - $verkauf, 'marge_cent' => $verkauf - $kosten,
        'aufschlag_bp' => $kosten > 0 ? (int) round(($verkauf - $kosten) * 10000 / $kosten) : null,
        'glatt_netto_cent' => $verkauf > 0 ? intdiv($verkauf + 99, 100) * 100 : 0,
        'listen_cent' => null, 'listen_marge_bp' => null, 'angebot_cent' => $e['angebot_cent'] ?? null, 'angebot_marge_bp' => null,
        'warnungen' => [],
    ];
    $w = [];
    if ($kosten === 0) $w[] = 'Keine Kosten erfasst – ohne Kosten lässt sich kein Verkaufspreis berechnen.';
    if ($fehlend) $w[] = 'Nicht erfasst (leer gelassen): ' . implode(', ', $fehlend) . '. Wenn eine Kostenart nicht anfällt, bitte 0 eintragen.';
    if ($warn_bp !== null && $warn_bp > 0 && $kosten > 0 && $marge < $warn_bp) $w[] = 'Achtung: Die gewählte Marge (' . kalk_prozent_text($marge) . ') liegt unter der Warnschwelle (' . kalk_prozent_text($warn_bp) . ').';
    if ($ziel_bp > 0 && $marge < $ziel_bp) $w[] = 'Die gewählte Marge (' . kalk_prozent_text($marge) . ') liegt unter der Zielmarge (' . kalk_prozent_text($ziel_bp) . ').';
    if ($listen_euro !== null && $listen_euro > 0) {
        $menge = max(1, (int) ($e['menge_milli'] ?? 1000));
        $listen = intdiv($listen_euro * 100 * $menge + 500, 1000);
        $r['listen_cent'] = $listen;
        $r['listen_marge_bp'] = kalk_marge_bp($listen, $kosten);
        if ($kosten > 0 && $listen < $verkauf) $w[] = 'Der öffentliche Listenpreis (' . kalk_euro($listen) . ' netto' . ($preisart === 'ab' ? ', „ab“-Preis' : '') . ') liegt unter dem kalkulierten Preis (' . kalk_euro($verkauf) . ' netto).';
        if ($kosten > 0 && $warn_bp !== null && $warn_bp > 0 && $r['listen_marge_bp'] !== null && $r['listen_marge_bp'] < $warn_bp) $w[] = 'Achtung: Marge beim Listenpreis (' . kalk_prozent_text($r['listen_marge_bp']) . ') unter der Warnschwelle (' . kalk_prozent_text($warn_bp) . ').';
        if ($kosten > 0 && $ziel_bp > 0 && $r['listen_marge_bp'] !== null && $r['listen_marge_bp'] < $ziel_bp) $w[] = 'Marge beim Listenpreis: ' . kalk_prozent_text($r['listen_marge_bp']) . ' – unter der Zielmarge von ' . kalk_prozent_text($ziel_bp) . '.';
        if ($kosten > 0 && $listen < $kosten) $w[] = 'Zum Listenpreis entsteht ein Verlust von ' . kalk_euro($kosten - $listen) . '.';
    }
    if ($r['angebot_cent'] !== null && $r['angebot_cent'] > 0) {
        $r['angebot_marge_bp'] = kalk_marge_bp((int) $r['angebot_cent'], $kosten);
        if ($kosten > 0 && $r['angebot_cent'] < $verkauf) $w[] = 'Der geplante Angebotspreis (' . kalk_euro((int) $r['angebot_cent']) . ') liegt unter dem kalkulierten Preis (' . kalk_euro($verkauf) . ').';
        if ($kosten > 0 && $warn_bp !== null && $warn_bp > 0 && $r['angebot_marge_bp'] !== null && $r['angebot_marge_bp'] < $warn_bp) $w[] = 'Achtung: Marge beim geplanten Angebotspreis (' . kalk_prozent_text($r['angebot_marge_bp']) . ') unter der Warnschwelle (' . kalk_prozent_text($warn_bp) . ').';
        if ($kosten > 0 && $ziel_bp > 0 && $r['angebot_marge_bp'] !== null && $r['angebot_marge_bp'] < $ziel_bp) $w[] = 'Marge beim geplanten Angebotspreis: ' . kalk_prozent_text($r['angebot_marge_bp']) . ' – unter der Zielmarge von ' . kalk_prozent_text($ziel_bp) . '.';
        if ($kosten > 0 && $r['angebot_cent'] < $kosten) $w[] = 'Zum geplanten Angebotspreis entsteht ein Verlust von ' . kalk_euro($kosten - (int) $r['angebot_cent']) . '.';
    }
    $r['warnungen'] = $w;
    return $r;
}

/** Eingabe für die Speicherung (nur Zahlen, keine Texte) → JSON-taugliches Array. */
function kalk_eingabe_speichern(array $e): array
{
    return ['posten' => $e['posten'], 'risiko_art' => $e['risiko_art'], 'risiko' => (int) $e['risiko'], 'marge_bp' => (int) $e['marge_bp'],
            'menge_milli' => (int) $e['menge_milli'], 'angebot_cent' => $e['angebot_cent'] === null ? null : (int) $e['angebot_cent']];
}

/** Gespeicherte Eingabe wieder lesen (fehlende Felder mit Standardwerten). */
function kalk_eingabe_laden(?array $j, int $standard_bp = KALK_MARGE_STANDARD_BP): array
{
    $e = ['posten' => [], 'risiko_art' => 'prozent', 'risiko' => 0, 'marge_bp' => $standard_bp, 'menge_milli' => 1000, 'angebot_cent' => null, 'fehler' => []];
    if (!$j) return $e;
    foreach (KALK_POSTEN as $k => $_) {
        $v = $j['posten'][$k] ?? null;
        $e['posten'][$k] = is_int($v) && $v >= 0 ? $v : null;
    }
    $e['risiko_art'] = ($j['risiko_art'] ?? '') === 'betrag' ? 'betrag' : 'prozent';
    $e['risiko'] = max(0, (int) ($j['risiko'] ?? 0));
    $e['marge_bp'] = max(0, min(KALK_MARGE_MAX_BP, (int) ($j['marge_bp'] ?? $standard_bp)));
    $e['menge_milli'] = max(1, (int) ($j['menge_milli'] ?? 1000));
    $e['angebot_cent'] = isset($j['angebot_cent']) && is_int($j['angebot_cent']) ? $j['angebot_cent'] : null;
    return $e;
}

/** Cent → Text für ein Eingabefeld („650,00“; null → ''). */
function kalk_feldwert(?int $cent): string
{
    if ($cent === null) return '';
    return intdiv($cent, 100) . ',' . str_pad((string) ($cent % 100), 2, '0', STR_PAD_LEFT);
}
