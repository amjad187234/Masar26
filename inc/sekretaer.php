<?php
/**
 * Telegram-Sekretär – Masar Werbeagentur
 *
 * • Neue Anfrage / neuer Termin: Nachricht mit Status-Tasten
 * • 30 Min. vor jedem Termin: Erinnerung; 24 h vorher: Erinnerungs-E-Mail an den Kunden (falls E-Mail)
 * • Jeden Morgen 8 Uhr: Tagesbericht (Termine, neue Anfragen, was nachgefasst werden muss)
 * • Montags 8 Uhr: Wochenbericht mit Zahlen und Verbesserungsvorschlägen, dazu (Dezember 2026) Anfragen je Region,
 *   je Einstieg und je Angabe „Wie sind Sie auf uns aufmerksam geworden?“ – nur Zahlen
 * • Erinnerungen nur an den Inhaber (im Tagesbericht und bei /heute, /offen): unbeantwortete Anfragen (Schwellen in
 *   kontakt-config.php: 'erinnerung_neu_stunden' 24, 'erinnerung_kontakt_tage' 2, 'erinnerung_angebot_tage' 3),
 *   offene Terminwünsche von Kunden und Fristen aus der Projektverwaltung (Tabelle „projekt“, Spalten frist + status_projekt,
 *   'erinnerung_frist_tage' 7) – nie an Kunden
 * • Befehle: /heute /morgen /termine /offen /bericht /hilfe   (Webhook: /telegram.php)
 *
 * Datenschutz: Telegram-Nachrichten enthalten KEINE Namen, Telefonnummern, E-Mails oder Adressen –
 * nur Anfragenummer, Leistung (ohne Kontaktangaben), bekannte Stadt bzw. PLZ-Bereich/Region
 * (anf_ort_oeffentlich, nie Freitext), Quelle, Zeiten und Zahlen. Details stehen in /admin/anfragen.php.
 * Zeitgesteuerte Aufgaben laufen über /cron.php (Cronjob alle 5 Minuten).
 * Sprache der Nachrichten: Arabisch (für den Inhaber).
 */

declare(strict_types=1);

require_once __DIR__ . '/anfragen.php';

const SEK_ADMIN = 'https://masar-werbeagentur.de/admin/anfragen.php';
const SEK_TAGE  = ['', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'];
const SEK_STATUS_AR = ['neu' => 'جديد', 'kontakt' => 'تواصلنا', 'angebot' => 'انبعت عرض', 'auftrag' => 'صار شغل ✅', 'erledigt' => 'خلص', 'verloren' => 'ما صار شغل'];
const SEK_EINSTIEG_AR = ['schnell' => 'طلب سريع', 'produkt' => 'تجهيز منتج', 'grossprojekt' => 'مشروع كبير', 'konfigurator' => 'الكونفيغوريتر',
                         'genehmigung' => 'فحص الترخيص', 'druckcheck' => 'فحص ملفات الطباعة', 'messestand-3d' => 'ستاند المعرض 3D',
                         'termin' => 'حجز موعد', 'formular' => 'الفورم العادي', '' => 'غير معروف (قديم)'];
const SEK_QUELLE_AR = ['google' => 'Google', 'chatgpt' => 'ChatGPT', 'ki_andere' => 'Gemini/Perplexity/ذكاء اصطناعي تاني', 'social' => 'إنستغرام/فيسبوك',
                       'empfehlung' => 'توصية شخصية', 'bestandskunde' => 'زبون قديم', 'sonstiges' => 'غير شي', 'keine_angabe' => 'ما بدو يقول', '' => 'ما جاوب'];
const SEK_REGION_AR = ['Berlin' => 'برلين', 'Brandenburg' => 'براندنبورغ', 'NRW' => 'NRW', 'Hamburg' => 'هامبورغ', 'Sonstige' => 'غير منطقة'];

/** Schwelle aus kontakt-config.php (ganze Zahl, begrenzt), sonst Standard. */
function sek_schwelle(string $schluessel, int $standard, int $min, int $max): int
{
    $k = anf_konfig();
    return isset($k[$schluessel]) && is_numeric($k[$schluessel]) ? max($min, min($max, (int) $k[$schluessel])) : $standard;
}

function sek_e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function sek_zugang(): array
{
    $k = anf_konfig();
    return [(string) ($k['telegram_token'] ?? ''), (string) ($k['telegram_chat'] ?? '')];
}

/** Bot-API aufrufen (POST JSON). Gibt die dekodierte Antwort zurück oder null. */
function sek_api(string $methode, array $daten): ?array
{
    [$token] = sek_zugang();
    if ($token === '' || !empty(anf_konfig()['vorschau'])) return null;   // Vorschau/Staging: kein Telegram
    $url = 'https://api.telegram.org/bot' . $token . '/' . $methode;
    $body = json_encode($daten, JSON_UNESCAPED_UNICODE);
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $body, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 8,
                                CURLOPT_HTTPHEADER => ['Content-Type: application/json']]);
        $r = curl_exec($ch); curl_close($ch);
    } else {
        $r = @file_get_contents($url, false, stream_context_create(['http' => ['method' => 'POST', 'header' => "Content-Type: application/json\r\n", 'content' => $body, 'timeout' => 8, 'ignore_errors' => true]]));
    }
    $j = is_string($r) ? json_decode($r, true) : null;
    return is_array($j) ? $j : null;
}

/** Nachricht an den Inhaber (HTML-Format). $tasten = inline_keyboard */
function sek_senden(string $html, ?array $tasten = null, ?string $chat = null): bool
{
    [, $c] = sek_zugang();
    $chat = $chat ?? $c;
    if ($chat === '') return false;
    $d = ['chat_id' => $chat, 'text' => $html, 'parse_mode' => 'HTML', 'disable_web_page_preview' => true];
    if ($tasten) $d['reply_markup'] = ['inline_keyboard' => $tasten];
    $r = sek_api('sendMessage', $d);
    return !empty($r['ok']);
}

function sek_tasten(string $nr): array
{
    return [
        [['text' => '📞 تواصلنا', 'callback_data' => "st|$nr|kontakt"], ['text' => '📄 انبعت عرض', 'callback_data' => "st|$nr|angebot"]],
        [['text' => '✅ صار شغل', 'callback_data' => "st|$nr|auftrag"], ['text' => '❌ ما صار', 'callback_data' => "st|$nr|verloren"]],
        [['text' => '🔗 افتح الطلب', 'url' => SEK_ADMIN . '?nr=' . rawurlencode($nr)]],
    ];
}

function sek_wann(int $ts): string
{
    return SEK_TAGE[(int) date('N', $ts)] . ' ' . date('d.m.', $ts) . ' الساعة ' . date('H:i', $ts);
}

function sek_alter(int $ts): string
{
    $m = intdiv(max(0, time() - $ts), 60);
    if ($m < 60) return $m . ' دقيقة';
    if ($m < 1440) return intdiv($m, 60) . ' ساعة';
    return intdiv($m, 1440) . ' يوم';
}

/** Ort ohne Freitext (nur bekannte Städte, PLZ-Bereich oder Region) */
function sek_ort(array $r, bool $mitRegion = false): string
{
    return anf_ort_oeffentlich($r, $mitRegion);
}

/** Kurzzeile einer Anfrage ohne personenbezogene Daten */
function sek_zeile(array $r): string
{
    return '<b>' . sek_e((string) $r['nr']) . '</b> · ' . sek_e(anf_leistung_oeffentlich((string) $r['leistung'], 50))
         . ' · 📍 ' . sek_e(sek_ort($r));
}

/** Benachrichtigung bei neuer Anfrage bzw. neuem Termin */
function sek_neue_anfrage(string $nr): bool
{
    $db = anf_db(); if (!$db) return false;
    $st = $db->prepare('SELECT * FROM anfragen WHERE nr = ?'); $st->execute([$nr]); $r = $st->fetch();
    if (!$r) return false;
    $ort = sek_ort($r, true);
    if (!empty($r['termin'])) {
        $t = "📅 <b>موعد استشارة جديد</b>\n"
           . '🗓 ' . sek_e(sek_wann((int) $r['termin'])) . ' (' . (int) $r['termin_dauer'] . " د)\n"
           . '☎️ ' . sek_e((string) $r['termin_art']) . ' · 🗣 ' . sek_e((string) $r['sprache']) . "\n"
           . '📍 ' . sek_e($ort) . "\n"
           . '🔢 ' . sek_e($nr) . "\n\n"
           . '<i>بذكّرك قبل الموعد بنص ساعة.</i>';
    } else {
        $offen = (int) $db->query("SELECT COUNT(*) FROM anfragen WHERE status = 'neu'")->fetchColumn();
        $reg = count(anf_regionen_von($r)) > 1 ? anf_regionen_oeffentlich($r) : '';   // nur Regionen/bekannte Städte, nie Freitext
        $ein = (string) ($r['einstieg'] ?? '');
        $t = "🔔 <b>طلب جديد</b> " . sek_e($nr) . "\n"
           . '🛠 ' . sek_e(anf_leistung_oeffentlich((string) $r['leistung'])) . "\n"
           . '📍 ' . sek_e($ort) . "\n"
           . ($reg !== '' ? '🗺 كل المناطق: ' . sek_e($reg) . "\n" : '')
           . ($ein !== '' && isset(SEK_EINSTIEG_AR[$ein]) ? '🧭 المدخل: ' . sek_e(SEK_EINSTIEG_AR[$ein]) . "\n" : '')
           . '📥 عن طريق: ' . sek_e((string) $r['quelle']) . "\n\n"
           . '<i>' . ($offen > 1 ? "عندك $offen طلبات ما انرد عليها. " : '') . 'يلي بيرد بأول ساعة غالباً بياخد الشغل.</i>';
    }
    return sek_senden($t, sek_tasten($nr));
}

/** Status setzen (Tasten in Telegram oder Übersicht); erste Reaktion merken */
function sek_status(string $nr, string $status): bool
{
    if (!isset(ANF_STATUS[$status])) return false;
    $db = anf_db(); if (!$db) return false;
    $st = $db->prepare("UPDATE anfragen SET status = ?, geaendert = ?, erste_reaktion = COALESCE(erste_reaktion, CASE WHEN ? <> 'neu' THEN ? END) WHERE nr = ?");
    $st->execute([$status, time(), $status, time(), $nr]);
    return $st->rowCount() > 0;
}

// ─── Berichte ───────────────────────────────────────────────────────────

function sek_termine(int $von, int $bis): array
{
    $db = anf_db(); if (!$db) return [];
    $st = $db->prepare("SELECT * FROM anfragen WHERE termin >= ? AND termin < ? AND status <> 'verloren' ORDER BY termin");
    $st->execute([$von, $bis]); return $st->fetchAll();
}

function sek_termin_liste(array $rows): string
{
    if (!$rows) return "ما في مواعيد.\n";
    $t = '';
    foreach ($rows as $r) $t .= '• <b>' . date('H:i', (int) $r['termin']) . '</b> ' . sek_e((string) $r['termin_art']) . ' · ' . sek_e((string) $r['sprache']) . ' · 📍 ' . sek_e(sek_ort($r)) . ' · ' . sek_e((string) $r['nr']) . "\n";
    return $t;
}

/** Was muss heute erledigt werden? (unbeantwortet, nachfassen) */
function sek_aufgaben(): string
{
    $db = anf_db(); if (!$db) return '';
    $t = '';
    $jetzt = time();
    $neuStd = sek_schwelle('erinnerung_neu_stunden', 24, 1, 336);
    $angTage = sek_schwelle('erinnerung_angebot_tage', 3, 1, 60);
    $konTage = sek_schwelle('erinnerung_kontakt_tage', 2, 1, 60);
    $neu = $db->query("SELECT * FROM anfragen WHERE status = 'neu' AND termin IS NULL ORDER BY erstellt")->fetchAll();
    $alt = array_filter($neu, static fn($r) => $jetzt - (int) $r['erstellt'] > $neuStd * 3600);
    if ($neu) {
        $t .= "\n📥 <b>طلبات ما انرد عليها (" . count($neu) . "):</b>\n";
        foreach (array_slice($neu, 0, 8) as $r) $t .= '• ' . sek_zeile($r) . ' · من ' . sek_alter((int) $r['erstellt']) . ($jetzt - (int) $r['erstellt'] > $neuStd * 3600 ? ' ⚠️' : '') . "\n";
    }
    // Zahlen direkt einsetzen (int): ein gebundener Parameter wäre Text, und SQLite wertet „Zahl < Text“ immer als wahr
    $ang = $db->query("SELECT * FROM anfragen WHERE status = 'angebot' AND geaendert < " . (int) ($jetzt - $angTage * 86400) . ' ORDER BY geaendert')->fetchAll();
    if ($ang) {
        $t .= "\n📄 <b>عروض ناطرة جواب الزبون (أكتر من $angTage أيام بدون رد):</b>\n";
        foreach (array_slice($ang, 0, 8) as $r) $t .= '• ' . sek_zeile($r) . ' · من ' . sek_alter((int) $r['geaendert']) . "\n";
        $t .= "<i>نصيحة: رسالة قصيرة \"هل عندك أسئلة عن العرض؟\" بترجّع كتير زباين.</i>\n";
    }
    $kon = $db->query("SELECT * FROM anfragen WHERE status = 'kontakt' AND termin IS NULL AND geaendert < " . (int) ($jetzt - $konTage * 86400) . ' ORDER BY geaendert')->fetchAll();
    if ($kon) {
        $t .= "\n📞 <b>تواصلت معهم بس ما انبعت عرض لسا (أكتر من $konTage أيام):</b>\n";
        foreach (array_slice($kon, 0, 8) as $r) $t .= '• ' . sek_zeile($r) . "\n";
    }
    // Terminwünsche der Kunden (verschieben/absagen über status.html), die noch nicht bearbeitet sind
    $tw = $db->query("SELECT * FROM anfragen WHERE COALESCE(termin_wunsch, '') <> '' AND status NOT IN ('verloren', 'erledigt') ORDER BY termin_wunsch_zeit")->fetchAll();
    if ($tw) {
        $t .= "\n🔁 <b>زباين طلبو تأجيل أو إلغاء موعد (" . count($tw) . "):</b>\n";
        foreach (array_slice($tw, 0, 8) as $r) $t .= '• <b>' . sek_e((string) $r['nr']) . '</b> · ' . ((string) $r['termin_wunsch'] === 'absagen' ? 'إلغاء' : 'تأجيل')
            . (!empty($r['termin']) ? ' · 🗓 ' . sek_e(sek_wann((int) $r['termin'])) : '') . "\n";
    }
    $t .= sek_fristen();
    if ($alt) $t .= "\n⚠️ <b>" . count($alt) . "</b> طلب عمرو أكتر من $neuStd ساعة بدون رد – هدول أهم شي اليوم.\n";
    return $t;
}

/**
 * Fristen aus der Projektverwaltung (Tabelle „projekt“: frist = Unix-Zeit, status_projekt, anfrage_id → anfragen.id oder .nr),
 * nur wenn es die Tabelle mit diesen Spalten gibt. Überfällige und in den nächsten 'erinnerung_frist_tage' (7) Tagen.
 * Ausgabe ohne Personendaten: Anfragenummer, Datum, Status des Projekts (gekürzt, ohne Kontaktangaben).
 */
function sek_fristen(): string
{
    $db = anf_db(); if (!$db) return '';
    try {
        if (!$db->query("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'projekt'")->fetchColumn()) return '';
        $sp = array_column($db->query('PRAGMA table_info(projekt)')->fetchAll(), 'name');
        if (!in_array('anfrage_id', $sp, true)) return '';
        $status = in_array('status_projekt', $sp, true) ? 'p.status_projekt' : "''";
        $tage = sek_schwelle('erinnerung_frist_tage', 7, 1, 60);
        $bis = (int) (time() + $tage * 86400);
        $rows = !in_array('frist', $sp, true) ? [] : $db->query("SELECT p.frist AS frist, $status AS sp, a.nr AS nr FROM projekt p LEFT JOIN anfragen a ON (p.anfrage_id = a.id OR p.anfrage_id = a.nr)
                            WHERE p.frist IS NOT NULL AND CAST(p.frist AS INTEGER) > 0 AND CAST(p.frist AS INTEGER) < $bis
                            AND LOWER(COALESCE($status, '')) NOT IN ('erledigt', 'abgeschlossen', 'fertig', 'storniert', 'bezahlt', 'archiviert')
                            ORDER BY CAST(p.frist AS INTEGER) LIMIT 20")->fetchAll();
    } catch (Throwable $e) { error_log('Sekretär Fristen: ' . $e->getMessage()); return ''; }
    $t = '';
    if ($rows) {
        $t .= "\n⏳ <b>مواعيد نهائية للمشاريع (لـ $tage أيام):</b>\n";
        foreach (array_slice($rows, 0, 8) as $r) {
            $f = (int) $r['frist'];
            $t .= '• ' . ($r['nr'] ? '<b>' . sek_e((string) $r['nr']) . '</b> · ' : '') . sek_e(SEK_TAGE[(int) date('N', $f)] . ' ' . date('d.m.', $f))
                . ($f < time() ? ' ⚠️ فات' : '') . ((string) $r['sp'] !== '' ? ' · ' . sek_e(anf_leistung_oeffentlich((string) $r['sp'], 30)) : '') . "\n";
        }
    }
    // „Wartet auf Kunde“ (Projektverwaltung): ausstehende Antworten der Kunden
    if (in_array('warte_auf_kunde', $sp, true)) {
        try {
            $seit = in_array('warte_seit', $sp, true) ? 'p.warte_seit' : 'NULL';
            $warte = $db->query("SELECT a.nr AS nr, $seit AS seit FROM projekt p LEFT JOIN anfragen a ON (p.anfrage_id = a.id OR p.anfrage_id = a.nr)
                                 WHERE p.warte_auf_kunde = 1 AND LOWER(COALESCE($status, '')) NOT IN ('abgeschlossen', 'storniert') ORDER BY $seit LIMIT 20")->fetchAll();
        } catch (Throwable $e) { $warte = []; }
        if ($warte) {
            $t .= "\n⏸ <b>مشاريع ناطرة رد الزبون (" . count($warte) . "):</b>\n";
            foreach (array_slice($warte, 0, 8) as $r) $t .= '• ' . ($r['nr'] ? '<b>' . sek_e((string) $r['nr']) . '</b>' : 'مشروع') . (!empty($r['seit']) ? ' · من ' . sek_alter((int) $r['seit']) : '') . "\n";
        }
    }
    return $t;
}

function sek_tagesbericht(): string
{
    $heute = strtotime('today');
    $db = anf_db();
    $gestern = $db ? (int) $db->query('SELECT COUNT(*) FROM anfragen WHERE erstellt >= ' . ($heute - 86400) . ' AND erstellt < ' . $heute)->fetchColumn() : 0;
    $t = "☀️ <b>صباح الخير! تقرير " . SEK_TAGE[(int) date('N')] . ' ' . date('d.m.Y') . "</b>\n\n"
       . "📅 <b>مواعيد اليوم:</b>\n" . sek_termin_liste(sek_termine($heute, $heute + 86400))
       . "\n🆕 طلبات مبارح: <b>$gestern</b>\n"
       . sek_aufgaben();
    $morgen = sek_termine($heute + 86400, $heute + 2 * 86400);
    if ($morgen) $t .= "\n🔜 بكرا عندك <b>" . count($morgen) . "</b> موعد.\n";
    return $t;
}

function sek_zaehlen(int $von, int $bis): array
{
    $db = anf_db(); if (!$db) return [];
    $st = $db->prepare('SELECT * FROM anfragen WHERE erstellt >= ? AND erstellt < ?'); $st->execute([$von, $bis]);
    return $st->fetchAll();
}

function sek_top(array $rows, string $feld, int $n = 5): string
{
    $z = [];
    foreach ($rows as $r) { $k = trim((string) ($r[$feld] ?? '')); if ($k === '') $k = '–'; $z[$k] = ($z[$k] ?? 0) + 1; }
    arsort($z);
    $t = [];
    foreach (array_slice($z, 0, $n, true) as $k => $v) $t[] = sek_e(anf_kurz((string) $k, 40)) . ' <b>' . $v . '</b>';
    return $t ? implode(' · ', $t) : '–';
}

function sek_wochenbericht(bool $bisJetzt = false): string
{
    // Montags-Bericht: die 7 vollen Tage bis heute 0 Uhr; auf Befehl: die letzten 7 Tage bis jetzt
    $bis = $bisJetzt ? time() : strtotime('today');
    $von = $bis - 7 * 86400;
    $w = sek_zaehlen($von, $bis); $vw = sek_zaehlen($von - 7 * 86400, $von);
    // Für die Ranglisten nur Angaben ohne Freitext (Ort: bekannte Städte/Region, Leistung ohne Kontaktangaben)
    $wo = array_map(static fn($r) => ['stadt' => sek_ort($r), 'leistung' => anf_leistung_oeffentlich((string) $r['leistung'], 40)] + $r, $w);
    $n = count($w); $nv = count($vw);
    $auftrag = count(array_filter($w, static fn($r) => in_array($r['status'], ['auftrag', 'erledigt'], true)));
    $termine = count(array_filter($w, static fn($r) => !empty($r['termin'])));
    $reak = array_values(array_filter(array_map(static fn($r) => !empty($r['erste_reaktion']) ? (int) $r['erste_reaktion'] - (int) $r['erstellt'] : null, $w), static fn($x) => $x !== null));
    $offen = count(array_filter($w, static fn($r) => $r['status'] === 'neu' && empty($r['termin'])));
    $diff = $nv > 0 ? (int) round(($n - $nv) / $nv * 100) : null;

    $t = "📊 <b>تقرير الأسبوع</b> (" . date('d.m.', $von) . ' – ' . date('d.m.', $bis - 1) . ")\n\n"
       . "📥 الطلبات: <b>$n</b>" . ($diff !== null ? ' (' . ($diff >= 0 ? '+' : '') . $diff . '% عن الأسبوع يلي قبلو)' : '') . "\n"
       . "📅 مواعيد استشارة: <b>$termine</b>\n"
       . "✅ صارو شغل: <b>$auftrag</b>" . ($n ? ' (' . round($auftrag / $n * 100) . '%)' : '') . "\n";
    if ($reak) { sort($reak); $med = $reak[intdiv(count($reak), 2)]; $t .= '⏱ سرعة الرد (الوسط): <b>' . sek_dauer($med) . "</b>\n"; }
    $t .= "\n🗺 <b>المناطق:</b> " . sek_top($w, 'region') . "\n"
        . '🏙 <b>المدن:</b> ' . sek_top($wo, 'stadt') . "\n"
        . '🛠 <b>الخدمات:</b> ' . sek_top($wo, 'leistung', 4) . "\n"
        . '📲 <b>من وين إجو:</b> ' . sek_top($w, 'quelle') . "\n";
    // Dezember 2026: je Region (alle gewählten Regionen eines Großprojekts zählen), je Einstieg, je Angabe des Kunden – nur Zahlen
    $t .= "\n🗺 <b>الطلبات حسب المنطقة:</b> " . sek_zahlen($w, static fn($r) => anf_regionen_von($r), SEK_REGION_AR) . "\n"
        . '🧭 <b>حسب المدخل:</b> ' . sek_zahlen($w, static fn($r) => [isset(SEK_EINSTIEG_AR[(string) ($r['einstieg'] ?? '')]) ? (string) ($r['einstieg'] ?? '') : ''], SEK_EINSTIEG_AR) . "\n"
        . '📣 <b>كيف عرفو فينا (حسب الزبون):</b> ' . sek_zahlen($w, static fn($r) => [isset(SEK_QUELLE_AR[(string) ($r['quelle_kunde'] ?? '')]) ? (string) ($r['quelle_kunde'] ?? '') : ''], SEK_QUELLE_AR) . "\n";

    // Vorschläge – nur aus den eigenen Zahlen abgeleitet
    $tipps = [];
    if ($offen > 0) $tipps[] = "في <b>$offen</b> طلب من هالأسبوع لسا حالتو \"جديد\". رد عليهم أو غيّر حالتهم، هيك التقارير بتصير أدق.";
    if ($reak && $med > 4 * 3600) $tipps[] = 'سرعة الرد أكتر من 4 ساعات. الزبون يلي بيستنى كتير بيطلب من غيرك – جرّب ترد خلال ساعة ولو برسالة قصيرة.';
    if ($reak && $med <= 3600) $tipps[] = 'سرعة الرد ممتازة (أقل من ساعة) 👏 كمّل هيك.';
    $ang = count(array_filter($w, static fn($r) => $r['status'] === 'angebot'));
    if ($ang >= 2) $tipps[] = "في <b>$ang</b> عروض ناطرة جواب. اتصل أو ابعت رسالة متابعة بعد 3 أيام من العرض.";
    $nrw = count(array_filter($w, static fn($r) => ($r['region'] ?? '') === 'NRW'));
    if ($n >= 4 && $nrw / $n >= 0.4) $tipps[] = "حوالي " . round($nrw / $n * 100) . "% من الطلبات من NRW. صور شغل حقيقي من NRW بتقوّي صفحات المدن هناك كتير.";
    if ($n > 0 && $termine === 0) $tipps[] = 'ولا حدا حجز استشارة هالأسبوع. انشر رابط masar-werbeagentur.de/termin.html بالإنستغرام والفيسبوك وبتوقيع الإيميل.';
    if ($n === 0) $tipps[] = 'ما إجا ولا طلب هالأسبوع. شوف Google Search Console، وانشر شغل جديد عالسوشيال ميديا.';
    $sonst = count(array_filter($w, static fn($r) => ($r['region'] ?? '') === 'Sonstige'));
    if ($sonst >= 2) $tipps[] = "$sonst طلبات بدون مدينة واضحة. صحّح المدينة بصفحة الطلب، هيك بتعرف من وين بيجيك الشغل.";
    $t .= "\n💡 <b>اقتراحات لتحسين الشغل:</b>\n" . ($tipps ? '• ' . implode("\n• ", $tipps) : '• كل شي ماشي منيح هالأسبوع.') . "\n";
    $t .= "\n📅 <b>مواعيد الأسبوع الجاي:</b> " . count(sek_termine(strtotime('today'), strtotime('today') + 7 * 86400)) . "\n";
    return $t;
}

/** Zählt Anfragen je Schlüssel ($je liefert die Schlüssel einer Anfrage) und zeigt sie mit arabischen Namen – nur Zahlen. */
function sek_zahlen(array $rows, callable $je, array $namen): string
{
    $z = [];
    foreach ($rows as $r) foreach (array_unique($je($r)) as $k) $z[$k] = ($z[$k] ?? 0) + 1;
    if (!$z) return '–';
    arsort($z);
    $t = [];
    foreach ($z as $k => $n) $t[] = sek_e($namen[$k] ?? (string) $k) . ' <b>' . $n . '</b>';
    return implode(' · ', $t);
}

function sek_dauer(int $s): string
{
    if ($s < 3600) return max(1, intdiv($s, 60)) . ' دقيقة';
    if ($s < 86400) return round($s / 3600, 1) . ' ساعة';
    return round($s / 86400, 1) . ' يوم';
}

function sek_hilfe(): string
{
    return "🤖 <b>أنا سكرتيرك بمصار.</b> شو بعمل:\n"
         . "• ببعتلك كل طلب أو موعد جديد، وتحتو أزرار لتغيّر حالتو.\n"
         . "• بذكّرك قبل كل موعد بنص ساعة، وببعت للزبون إيميل تذكير قبل يوم.\n"
         . "• كل يوم الساعة 8 الصبح ببعتلك تقرير اليوم، وفيه تذكير بالطلبات يلي ما انرد عليها، بالعروض يلي ناطرة جواب، بطلبات تأجيل المواعيد وبالمواعيد النهائية للمشاريع.\n"
         . "• كل يوم اثنين ببعتلك تقرير الأسبوع مع اقتراحات، وعدد الطلبات حسب المنطقة والمدخل وكيف عرفو فينا.\n\n"
         . "<b>الأوامر:</b>\n"
         . "/heute – مواعيد ومهام اليوم\n/morgen – مواعيد بكرا\n/termine – مواعيد 7 أيام\n/offen – الطلبات المفتوحة\n/bericht – تقرير الأسبوع هلأ\n/hilfe – هالرسالة\n\n"
         . "<i>ما ببعت أسماء ولا أرقام زباين هون (حماية البيانات). التفاصيل بصفحة الطلبات.</i>";
}

function sek_befehl(string $cmd): string
{
    $heute = strtotime('today');
    switch ($cmd) {
        case '/heute':   return "📅 <b>اليوم " . SEK_TAGE[(int) date('N')] . ' ' . date('d.m.') . "</b>\n" . sek_termin_liste(sek_termine($heute, $heute + 86400)) . sek_aufgaben();
        case '/morgen':  $m = $heute + 86400; return "📅 <b>بكرا " . SEK_TAGE[(int) date('N', $m)] . ' ' . date('d.m.', $m) . "</b>\n" . sek_termin_liste(sek_termine($m, $m + 86400));
        case '/termine':
            $rows = sek_termine(time(), $heute + 8 * 86400); if (!$rows) return '📅 ما في مواعيد بالأيام الـ 7 الجاية.';
            $t = "📅 <b>المواعيد الجاية:</b>\n";
            foreach ($rows as $r) $t .= '• ' . sek_e(sek_wann((int) $r['termin'])) . ' · ' . sek_e((string) $r['termin_art']) . ' · ' . sek_e((string) $r['sprache']) . ' · 📍 ' . sek_e(sek_ort($r)) . "\n";
            return $t;
        case '/offen':   $a = sek_aufgaben(); return $a !== '' ? '📋 <b>الشغل المفتوح</b>' . $a : '🎉 ما في شي مفتوح. كل الطلبات انرد عليها.';
        case '/bericht': return sek_wochenbericht(true);
        default:         return sek_hilfe();
    }
}

// ─── Zeitgesteuerte Aufgaben (cron.php) ────────────────────────────────

/** Führt $tun genau einmal pro Schlüssel aus – vermerkt wird erst, wenn es geklappt hat (sonst neuer Versuch beim nächsten Lauf). */
function sek_einmal(string $schluessel, callable $tun): bool
{
    $db = anf_db(); if (!$db) return false;
    $db->exec('CREATE TABLE IF NOT EXISTS sek_log (schluessel TEXT PRIMARY KEY, zeit INTEGER)');
    $db->exec("DELETE FROM sek_log WHERE zeit < " . (time() - 60 * 86400) . " AND schluessel <> 'cron:letzter'");
    $st = $db->prepare('SELECT 1 FROM sek_log WHERE schluessel = ?'); $st->execute([$schluessel]);
    if ($st->fetchColumn()) return false;
    if (!$tun()) return false;
    $db->prepare('INSERT OR IGNORE INTO sek_log (schluessel, zeit) VALUES (?, ?)')->execute([$schluessel, time()]);
    return true;
}

function sek_cron(): array
{
    $log = [];
    $db = anf_db(); if (!$db) return ['keine Datenbank'];
    [$token, $chat] = sek_zugang();
    $tg = $token !== '' && $chat !== '';
    $jetzt = time();

    // 1) Erinnerung 30 Min. vor dem Termin
    foreach (sek_termine($jetzt, $jetzt + 35 * 60) as $r) {
        if ($tg && sek_einmal('erinnerung:' . $r['nr'], static fn() => sek_senden("⏰ <b>بعد " . max(1, intdiv((int) $r['termin'] - $jetzt, 60)) . " دقيقة عندك موعد</b>\n"
                . '🗓 ' . date('H:i', (int) $r['termin']) . ' · ' . sek_e((string) $r['termin_art']) . ' · 🗣 ' . sek_e((string) $r['sprache']) . "\n📍 " . sek_e(sek_ort($r)) . "\n"
                . "<i>الرقم والتفاصيل بصفحة الطلب.</i>", [[['text' => '🔗 افتح الموعد', 'url' => SEK_ADMIN . '?nr=' . rawurlencode((string) $r['nr'])]]]))) {
            $log[] = 'Erinnerung ' . $r['nr'];
        }
    }

    // 2) Erinnerungs-E-Mail an den Kunden ~24 h vorher (nur wenn mit Vorlauf gebucht)
    foreach (sek_termine($jetzt + 2 * 3600, $jetzt + 24 * 3600) as $r) {
        if ((string) $r['email'] === '' || (int) $r['termin'] - (int) $r['erstellt'] < 26 * 3600) continue;
        $wann = anf_termin_text((int) $r['termin']);
        // Adresse ist nicht bestätigt: kein Freitext aus der Buchung, Name nur kurz und nur aus Buchstaben (anf_anrede_name)
        $anrede = anf_anrede_name((string) $r['name']);
        $art = in_array((string) $r['termin_art'], ANF_TERMIN_ARTEN, true) ? (string) $r['termin_art'] : 'Beratung';
        $spr = in_array((string) $r['sprache'], ANF_SPRACHEN, true) ? ' · ' . $r['sprache'] : '';
        if (sek_einmal('kundenmail:' . $r['nr'], static fn() => anf_mail((string) $r['email'], "Erinnerung: Ihre Beratung am {$wann} – Masar Werbeagentur",
                'Guten Tag' . ($anrede !== '' ? ' ' . $anrede : '') . ",\n\nwir freuen uns auf Ihre kostenlose Beratung:\n\n  {$wann}\n  " . $art . $spr . "\n  Terminnummer: " . $r['nr'] . "\n\n"
                . "Falls etwas dazwischenkommt, können Sie den Termin hier verschieben oder absagen: " . anf_status_link((string) $r['nr']) . "\n"
                . "Oder antworten Sie einfach auf diese E-Mail bzw. schreiben Sie uns per WhatsApp: https://wa.me/491785143918\n\n"
                , '', true))) {
            $log[] = 'Kundenmail ' . $r['nr'];
        }
    }

    // 3) Nach dem Termin: „Wie war's?“ mit Status-Tasten (1 Stunde nach Ende, solange Status noch „neu“)
    // Zahlen direkt einsetzen (int): ein gebundener Parameter wäre Text, und SQLite wertet „Zahl < Text“ immer als wahr
    $st = $db->query("SELECT * FROM anfragen WHERE termin IS NOT NULL AND status = 'neu' AND termin + 60 * COALESCE(termin_dauer, 30) + 3600 < " . (int) $jetzt . " AND termin > " . (int) ($jetzt - 2 * 86400));
    foreach ($st->fetchAll() as $r) {
        if ($tg && sek_einmal('nachher:' . $r['nr'], static fn() => sek_senden("📝 <b>كيف كان الموعد؟</b>\n" . sek_e(sek_wann((int) $r['termin'])) . ' · ' . sek_e((string) $r['termin_art']) . ' · 📍 ' . sek_e(sek_ort($r)) . ' · ' . sek_e((string) $r['nr'])
                . "\n\n<i>اختار شو صار، هيك بيضل التقرير مزبوط وبذكّرك تتابع.</i>", sek_tasten((string) $r['nr'])))) {
            $log[] = 'Nachfrage ' . $r['nr'];
        }
    }

    // 4) Tagesbericht ab 8 Uhr, montags zusätzlich Wochenbericht
    if ($tg && (int) date('G') >= 8 && (int) date('G') < 12) {
        if (sek_einmal('tag:' . date('Y-m-d'), static fn() => sek_senden(sek_tagesbericht()))) $log[] = 'Tagesbericht';
        if (date('N') === '1' && sek_einmal('woche:' . date('o-W'), static fn() => sek_senden(sek_wochenbericht()))) $log[] = 'Wochenbericht';
    }

    $db->exec('CREATE TABLE IF NOT EXISTS sek_log (schluessel TEXT PRIMARY KEY, zeit INTEGER)');
    $db->prepare('INSERT OR REPLACE INTO sek_log (schluessel, zeit) VALUES (?, ?)')->execute(['cron:letzter', $jetzt]);
    return $log;
}

function sek_letzter_cron(): int
{
    $db = anf_db(); if (!$db) return 0;
    try { return (int) $db->query("SELECT zeit FROM sek_log WHERE schluessel = 'cron:letzter'")->fetchColumn(); } catch (Throwable $e) { return 0; }
}

/** Geheimnis für Webhook und Cron – aus dem Bot-Token abgeleitet, steht nirgends im Klartext. */
function sek_geheim(string $zweck): string
{
    [$token] = sek_zugang();
    return $token === '' ? '' : substr(hash_hmac('sha256', 'masar-' . $zweck, $token), 0, 32);
}

/** Eigener Cron-Schlüssel aus kontakt-config.php ('cron_key', mind. 24 Zeichen) – unabhängig von Telegram. */
function sek_cron_key(): string
{
    $k = trim((string) (anf_konfig()['cron_key'] ?? ''));
    return strlen($k) >= 24 ? $k : '';
}

/** Schlüssel für den Cronjob-Befehl: eigener 'cron_key', sonst der aus dem Bot-Token abgeleitete (bisheriger Weg). */
function sek_cron_schluessel(): string
{
    $k = sek_cron_key();
    return $k !== '' ? $k : sek_geheim('cron');
}

/** Prüft den Schlüssel von cron.php: eigener 'cron_key' oder – damit bestehende Cronjobs weiterlaufen – der abgeleitete. */
function sek_cron_schluessel_ok(string $k): bool
{
    if ($k === '') return false;
    foreach ([sek_cron_key(), sek_geheim('cron')] as $gut) {
        if ($gut !== '' && hash_equals($gut, $k)) return true;
    }
    return false;
}
