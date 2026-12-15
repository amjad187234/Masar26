<?php
/**
 * Prüfung von Datei-Anhängen aus dem Kontaktformular (kontakt.php) – Masar Werbeagentur
 *
 * Grundsatz: Anhänge werden NICHT gespeichert und nie über die Website ausgeliefert. kontakt.php hängt eine geprüfte
 * Datei nur an die E-Mail an info@ an (Content-Type application/octet-stream, Content-Disposition: attachment).
 * Die temporäre Upload-Datei löscht PHP am Ende der Anfrage selbst.
 *
 * Geprüft wird (alles muss passen, sonst Hinweis „Datei nicht übernommen“ in der Mail):
 *  • Endung aus der Liste MASAR_UPLOAD_TYPEN und Inhalt passend zur Endung (Signatur der ersten Bytes, zusätzlich finfo,
 *    wenn vorhanden) – eine „.jpg“, die in Wahrheit PHP oder HTML ist, wird abgelehnt
 *  • Größe 1 Byte bis 10 MB
 *  • keine ausführbaren Inhalte: Programmdateien (MZ/ELF/Mach-O), PHP-/HTML-/Skript-Text in Bild- und PDF-Dateien (Polyglotte)
 *  • SVG: nur reines SVG ohne Skripte, Ereignis-Attribute (onload= …), javascript:-Links, eingebettete fremde Inhalte
 *    (foreignObject, iframe, embed, object), Animationen (set, animate…), externe Verweise (http…, @import, xml-stylesheet)
 *    und ohne DOCTYPE/ENTITY – sonst abgelehnt. Geprüft wird zweimal: Wortmuster auf dem Rohtext (auch mit Namensraum-
 *    Präfix wie <s:script>) und – wenn XMLReader vorhanden ist – jedes Element nach Name + Namensraum gegen eine
 *    Erlaubt-Liste, Attributwerte und Texte nach dem Auflösen von &#…; und CSS-Escapes (\75 rl). XHTML-/MathML-Inhalte
 *    sind nie erlaubt. Erlaubt: <style> mit Klassen, Verweise auf #id, eingebettete Rasterbilder (data:image/png|jpeg|gif|webp),
 *    Metadaten von Illustrator/Inkscape. Eine erlaubte SVG wird unverändert, nur als Mail-Anhang weitergegeben.
 *  • PDF/AI: abgelehnt, wenn /JavaScript, /JS, /Launch, /SubmitForm oder /ImportData im Dokument steht – auch in der
 *    Schreibweise mit #xx (/J#61vaScript). /OpenAction und /URI allein sind erlaubt (normale Druck-PDFs).
 *    Prüfung nach bestem Wissen: komprimierte Objektströme werden nicht entpackt.
 *  • Bilder/PDF: kein eingebetteter PHP-Code (<?php, <?= … ?>, <? … ?>), HTML oder Skript (Polyglotte)
 *  • ZIP: nur wenn das Inhaltsverzeichnis lesbar ist, nicht verschlüsselt, höchstens 200 Einträge, lokale Dateinamen gleich
 *    dem Inhaltsverzeichnis, keine verschachtelten Archive, nur Dateien mit erlaubter Endung (MASAR_UPLOAD_ZIP_ERLAUBT:
 *    Druckdaten, Bilder, Schriften, Office ohne Makros) und keine gefährliche Endung irgendwo im Namen (exe, php, html, js, …);
 *    Namen mit Leerzeichen/Punkt am Ende, Steuer- oder Richtungszeichen (U+202E) werden abgelehnt – es wird nichts entpackt
 *  • Alle Prüfungen nach bestem Wissen; sie ersetzen keinen Virenscanner beim Öffnen der Anhänge.
 *  • Dateiname: nur A–Z, a–z, 0–9, _ und -, höchstens 60 Zeichen, Punkte im Namen werden zu _ („rechnung.php.jpg“ → „rechnung_php.jpg“)
 */

declare(strict_types=1);

const MASAR_UPLOAD_MAX = 10 * 1024 * 1024;
const MASAR_UPLOAD_TYPEN = ['jpg', 'jpeg', 'png', 'webp', 'heic', 'gif', 'pdf', 'svg', 'ai', 'eps', 'zip'];
/** Endungen, die in einem ZIP nicht vorkommen dürfen */
const MASAR_UPLOAD_ZIP_VERBOTEN = ['exe', 'com', 'bat', 'cmd', 'scr', 'pif', 'msi', 'msp', 'dll', 'cpl', 'jar', 'js', 'jse', 'mjs', 'vbs', 'vbe', 'wsf', 'wsh',
    'ps1', 'psm1', 'sh', 'bash', 'php', 'phtml', 'php3', 'php4', 'php5', 'php7', 'phar', 'pl', 'py', 'rb', 'cgi', 'asp', 'aspx', 'jsp', 'htm', 'html',
    'xhtml', 'shtml', 'svg', 'svgz', 'hta', 'lnk', 'reg', 'app', 'dmg', 'apk', 'iso', 'zip', 'rar', '7z', 'gz', 'tar', 'docm', 'xlsm', 'pptm', 'htaccess',
    // Review MISS-02: weitere unter Windows gefährliche Endungen
    'url', 'chm', 'msc', 'vhd', 'vhdx', 'img', 'one', 'xll', 'iqy', 'slk', 'sct', 'wsc', 'inf', 'library-ms', 'settingcontent-ms', 'appref-ms',
    'jnlp', 'gadget', 'application', 'xbap', 'cab', 'ws', 'psc1', 'scf', 'mht', 'mhtml', 'xht', 'website', 'dotm', 'xltm', 'potm', 'ppsm', 'xlam', 'ppam'];
/** Nur diese Endungen dürfen in einem ZIP stehen (Druckdaten, Bilder, Schriften, Office ohne Makros, Text) */
const MASAR_UPLOAD_ZIP_ERLAUBT = ['pdf', 'ai', 'eps', 'ps', 'jpg', 'jpeg', 'png', 'gif', 'webp', 'heic', 'heif', 'tif', 'tiff', 'bmp', 'psd', 'psb',
    'indd', 'idml', 'cdr', 'dxf', 'dwg', 'plt', 'afdesign', 'afphoto', 'afpub', 'txt', 'csv', 'docx', 'xlsx', 'pptx', 'odt', 'ods', 'odp',
    'ttf', 'otf', 'woff', 'woff2', 'icc', 'icm'];
/** SVG-Elemente (Namensraum http://www.w3.org/2000/svg), die erlaubt sind – alles andere im SVG-Namensraum wird abgelehnt */
const MASAR_UPLOAD_SVG_ELEMENTE = ['svg', 'g', 'defs', 'symbol', 'use', 'title', 'desc', 'metadata', 'path', 'rect', 'circle', 'ellipse', 'line',
    'polyline', 'polygon', 'text', 'tspan', 'textpath', 'lineargradient', 'radialgradient', 'stop', 'pattern', 'clippath', 'mask', 'marker',
    'image', 'style', 'filter', 'switch', 'view', 'a', 'fegaussianblur', 'feoffset', 'feblend', 'fecolormatrix', 'fecomposite', 'feflood',
    'femerge', 'femergenode', 'femorphology', 'feturbulence', 'fedisplacementmap', 'fecomponenttransfer', 'fefuncr', 'fefuncg', 'fefuncb',
    'fefunca', 'fedropshadow', 'fespecularlighting', 'fediffuselighting', 'fepointlight', 'fespotlight', 'fedistantlight', 'fetile',
    'feconvolvematrix', 'feimage', 'solidcolor', 'hatch', 'hatchpath', 'meshgradient', 'meshrow', 'meshpatch'];

/**
 * Prüft eine hochgeladene Datei. Rückgabe ['ok' => bool, 'name' => sicherer Dateiname, 'grund' => kurzer Grund (bei Ablehnung)].
 * $pfad: temporäre Datei (vorher mit is_uploaded_file geprüft), $name: Dateiname des Besuchers, $groesse: Größe in Byte.
 */
function masar_upload_pruefen(string $pfad, string $name, int $groesse): array
{
    $nein = static fn(string $grund): array => ['ok' => false, 'name' => '', 'grund' => $grund];
    if ($groesse <= 0 || !is_file($pfad)) return $nein('leer');
    $echt = (int) @filesize($pfad);
    if ($groesse > MASAR_UPLOAD_MAX || $echt > MASAR_UPLOAD_MAX || $echt <= 0) return $nein('zu groß');
    $endung = strtolower(pathinfo($name, PATHINFO_EXTENSION));
    if (!in_array($endung, MASAR_UPLOAD_TYPEN, true)) return $nein('Dateityp nicht erlaubt');
    $daten = (string) @file_get_contents($pfad);
    if (strlen($daten) !== $echt) return $nein('nicht lesbar');
    $kopf = substr($daten, 0, 64);

    // Programmdateien nie, egal mit welcher Endung
    if (str_starts_with($kopf, 'MZ') || str_starts_with($kopf, "\x7fELF") || in_array(substr($kopf, 0, 4), ["\xcf\xfa\xed\xfe", "\xce\xfa\xed\xfe", "\xca\xfe\xba\xbe"], true)
        || str_starts_with($kopf, '#!')) {
        return $nein('Programmdatei');
    }
    // Inhalt passend zur Endung (Signatur der ersten Bytes)
    $passt = match ($endung) {
        'jpg', 'jpeg' => str_starts_with($kopf, "\xff\xd8\xff"),
        'png' => str_starts_with($kopf, "\x89PNG\r\n\x1a\n"),
        'gif' => str_starts_with($kopf, 'GIF87a') || str_starts_with($kopf, 'GIF89a'),
        'webp' => str_starts_with($kopf, 'RIFF') && substr($kopf, 8, 4) === 'WEBP',
        'heic' => substr($kopf, 4, 4) === 'ftyp' && in_array(substr($kopf, 8, 4), ['heic', 'heix', 'hevc', 'hevx', 'heim', 'heis', 'mif1', 'msf1', 'heif'], true),
        'pdf' => str_contains(substr($daten, 0, 1024), '%PDF-'),
        'ai' => str_contains(substr($daten, 0, 1024), '%PDF-') || str_starts_with($kopf, '%!PS-Adobe'),
        'eps' => str_starts_with($kopf, '%!PS-Adobe') || str_starts_with($kopf, "\xc5\xd0\xd3\xc6"),
        'zip' => str_starts_with($kopf, "PK\x03\x04") || str_starts_with($kopf, "PK\x05\x06"),
        'svg' => masar_upload_svg_text($daten),
        default => false,
    };
    if (!$passt) return $nein('Inhalt passt nicht zur Endung');
    // Zusätzlich finfo (wenn vorhanden): offensichtlich falscher Typ (z. B. text/x-php, text/html) wird abgelehnt
    if (function_exists('finfo_open') && ($fi = @finfo_open(FILEINFO_MIME_TYPE))) {
        $mime = (string) @finfo_file($fi, $pfad);
        @finfo_close($fi);
        if (preg_match('~^(text/x-php|application/x-php|text/html|application/x-(dosexec|executable|sharedlib|mach-binary|sh|shellscript)|text/x-shellscript)~', $mime)) return $nein('Inhalt passt nicht zur Endung');
        $erwartet = ['jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg', 'png' => 'image/png', 'gif' => 'image/gif', 'pdf' => 'application/pdf'];
        if (isset($erwartet[$endung]) && $mime !== '' && $mime !== 'application/octet-stream' && $mime !== $erwartet[$endung]) return $nein('Inhalt passt nicht zur Endung');
    }

    if ($endung === 'svg') {
        if (!masar_upload_svg_sauber($daten)) return $nein('SVG mit Skript oder externen Inhalten');
    } elseif ($endung === 'zip') {
        $z = masar_upload_zip_pruefen($daten);
        if ($z !== '') return $nein($z);
    } else {
        // Polyglotte: Bild-/PDF-Dateien mit eingebettetem PHP, HTML oder Skript.
        /* Kurzformen „<?=“ und „<? “ nur mit druckbarem Text bis zum schließenden Tag (sonst träfe das Muster zufällige Bytes großer Bilder) */
        if (preg_match('~<\?php|<script\b|<html\b|<iframe\b|<body\b~i', $daten)
            || preg_match('~<\?(?:=|[ \t\r\n])[\x20-\x7e\t\r\n]{1,300}?\?>~', $daten)) return $nein('eingebetteter Code');
        if (in_array($endung, ['pdf', 'ai'], true) && masar_upload_pdf_aktiv($daten)) return $nein('PDF mit JavaScript oder Startbefehl');
    }

    $basis = (string) pathinfo($name, PATHINFO_FILENAME);
    $basis = preg_replace('/[^A-Za-z0-9_-]+/', '_', $basis) ?? '';
    $basis = substr(trim($basis, '_-'), 0, 60);
    if ($basis === '') $basis = 'datei';
    return ['ok' => true, 'name' => $basis . '.' . ($endung === 'jpeg' ? 'jpg' : $endung), 'grund' => ''];
}

/** Sieht die Datei wie SVG-Text aus (UTF-8/ASCII, ohne Nullbytes, mit <svg)? */
function masar_upload_svg_text(string $d): bool
{
    if (str_contains($d, "\0")) return false;
    if (!preg_match('//u', $d)) return false;   // gültiges UTF-8
    return (bool) preg_match('~^\s*(?:\xEF\xBB\xBF)?\s*(?:<\?xml[^>]*\?>\s*)?(?:<!--.*?-->\s*)*<svg\b~is', $d);
}

/** SVG ohne aktive oder externe Inhalte? (1) Wortmuster auf dem Rohtext, (2) Prüfung jedes Elements mit XMLReader. */
function masar_upload_svg_sauber(string $d): bool
{
    $muster = [
        // Elemente auch mit Namensraum-Präfix (<s:script>, <h:script xmlns:h="…xhtml">) – Review MISS-01
        '~<\s*(?:[\w.-]+:)?script\b~i',
        '~<\s*(?:[\w.-]+:)?(foreignObject|iframe|embed|object|audio|video|meta|base|link|handler|listener|set|animate\w*|discard)\b~i',
        '~\son[a-z]+\s*=~i', '~(java|vb)script\s*:~i', '~data\s*:\s*text/html~i', '~<!DOCTYPE~i', '~<!ENTITY~i',
        // XHTML- und MathML-Namensraum nie (darin liefen Skripte bzw. HTML)
        '~http://www\.w3\.org/1999/xhtml~i', '~http://www\.w3\.org/1998/Math/MathML~i',
        // Verweise nur innerhalb der Datei (#id) oder eingebettete Rasterbilder (data:image/png|jpeg|gif|webp)
        '~(?:xlink:)?href\s*=\s*["\']\s*(?!#|data:image/(?:png|jpe?g|gif|webp);)~i',
        '~url\s*\(\s*["\']?\s*(?!#|data:image/(?:png|jpe?g|gif|webp);)~i', '~@import~i', '~<\?php~i', '~<\?xml-stylesheet~i',
        '~expression\s*\(~i', '~-moz-binding~i', '~behavior\s*:~i',
    ];
    foreach ($muster as $m) if (preg_match($m, $d)) return false;
    if (!class_exists('XMLReader')) return true;   // ohne XMLReader bleibt es bei den Wortmustern
    return masar_upload_svg_baum($d);
}

/** CSS-Escapes auflösen (\75 → u, \@ → @), damit url( und @import auch in verschleierter Form auffallen. */
function masar_upload_css_klar(string $css): string
{
    $css = preg_replace_callback('~\\\\([0-9A-Fa-f]{1,6})\s?~', static function ($m) {
        $cp = hexdec($m[1]);
        return ($cp > 0 && $cp <= 0x10FFFF) ? mb_chr((int) $cp, 'UTF-8') : '';
    }, $css) ?? '';
    $css = preg_replace('~\\\\(.)~su', '$1', $css) ?? '';
    return preg_replace('~/\*.*?\*/~s', '', $css) ?? '';
}

/** Aktive oder externe Inhalte in einem aufgelösten Attributwert oder Text (Stil-Angaben eingeschlossen)? */
function masar_upload_svg_wert_boese(string $v): bool
{
    $klar = masar_upload_css_klar($v);
    foreach ([$v, $klar] as $t) {
        if (preg_match('~(java|vb)script\s*:|data\s*:\s*text/html|@import|expression\s*\(|-moz-binding|behavior\s*:~i', $t)) return true;
        if (preg_match('~url\s*\(\s*["\']?\s*(?!#|data:image/(?:png|jpe?g|gif|webp);)~i', $t)) return true;
    }
    return false;
}

/** Jedes Element nach Name + Namensraum, jedes Attribut nach Name und aufgelöstem Wert prüfen (ohne Netz, ohne Entity-Ersetzung). */
function masar_upload_svg_baum(string $d): bool
{
    $svg = 'http://www.w3.org/2000/svg';
    $verboten = ['http://www.w3.org/1999/xhtml', 'http://www.w3.org/1998/Math/MathML'];
    $alt = libxml_use_internal_errors(true);
    $r = new XMLReader();
    $ok = true; $wurzel = true;
    try {
        if (!@$r->XML($d, null, LIBXML_NONET | LIBXML_COMPACT)) return false;
        while (true) {
            $weiter = @$r->read();
            if (!$weiter) { if (libxml_get_errors()) $ok = false; break; }
            $typ = $r->nodeType;
            if ($typ === XMLReader::DOC_TYPE) { $ok = false; break; }
            if ($typ === XMLReader::PI) {
                if (strtolower((string) $r->name) !== 'xpacket') { $ok = false; break; }   // Adobe-Metadaten ja, xml-stylesheet nein
                continue;
            }
            if ($typ === XMLReader::TEXT || $typ === XMLReader::CDATA) {
                if (masar_upload_svg_wert_boese((string) $r->value)) { $ok = false; break; }
                continue;
            }
            if ($typ !== XMLReader::ELEMENT) continue;
            $ns = (string) $r->namespaceURI;
            $name = strtolower((string) $r->localName);
            if ($wurzel) { $wurzel = false; if ($ns !== $svg || $name !== 'svg') { $ok = false; break; } }
            if (in_array($ns, $verboten, true)) { $ok = false; break; }
            if (in_array($name, ['script', 'foreignobject', 'iframe', 'embed', 'object', 'set', 'discard', 'handler', 'listener'], true)
                || str_starts_with($name, 'animate')) { $ok = false; break; }
            if ($ns === $svg && !in_array($name, MASAR_UPLOAD_SVG_ELEMENTE, true)) { $ok = false; break; }
            if ($r->hasAttributes) {
                while ($r->moveToNextAttribute()) {
                    $an = strtolower((string) $r->localName);
                    $av = (string) $r->value;
                    if ((string) $r->namespaceURI === 'http://www.w3.org/2000/xmlns/') {
                        if (in_array(trim($av), $verboten, true)) { $ok = false; break 2; }
                        continue;
                    }
                    if (str_starts_with($an, 'on')) { $ok = false; break 2; }
                    if ($an === 'href' && !preg_match('~^\s*(#|data:image/(?:png|jpe?g|gif|webp);)~i', $av)) { $ok = false; break 2; }
                    if (in_array($an, ['attributename', 'begin', 'from', 'to', 'values', 'by'], true) && $ns === $svg && preg_match('~href|^on~i', $av)) { $ok = false; break 2; }
                    if (masar_upload_svg_wert_boese($av)) { $ok = false; break 2; }
                }
                $r->moveToElement();
            }
        }
    } finally {
        $r->close();
        libxml_clear_errors();
        libxml_use_internal_errors($alt);
    }
    return $ok && !$wurzel;
}

/** PDF/AI: Aktionen mit Skript oder Programmstart – Namen vorher normalisieren (/J#61vaScript → /JavaScript). */
function masar_upload_pdf_aktiv(string $d): bool
{
    $klar = preg_replace_callback('~/[^\s/\[\]()<>{}%]*#[0-9A-Fa-f]{2}[^\s/\[\]()<>{}%]*~', static fn($m) =>
        preg_replace_callback('~#([0-9A-Fa-f]{2})~', static fn($x) => chr((int) hexdec($x[1])), $m[0]) ?? $m[0], $d) ?? $d;
    return (bool) preg_match('~/(JavaScript|JS|Launch|SubmitForm|ImportData)(?![A-Za-z0-9_.#-])~', $klar);
}

/** ZIP-Inhaltsverzeichnis lesen (ohne zu entpacken). '' = in Ordnung, sonst Grund. */
function masar_upload_zip_pruefen(string $d): string
{
    $len = strlen($d);
    // Ende des Inhaltsverzeichnisses (EOCD) in den letzten 64 KB + 22 Byte suchen
    $start = max(0, $len - 65557);
    $pos = strrpos(substr($d, $start), "PK\x05\x06");
    if ($pos === false) return 'ZIP nicht lesbar';
    $pos += $start;
    if ($pos + 22 > $len) return 'ZIP nicht lesbar';
    $e = unpack('vdisk/vcddisk/ventries_disk/ventries/Vcdsize/Vcdoffset/vcomment', substr($d, $pos + 4, 18));
    if (!$e || $e['entries'] === 0xFFFF || $e['cdoffset'] === 0xFFFFFFFF) return 'ZIP64 nicht unterstützt';
    if ($e['entries'] > 200) return 'ZIP mit zu vielen Dateien';
    $p = (int) $e['cdoffset'];
    if ($p + (int) $e['cdsize'] > $pos) return 'ZIP nicht lesbar';
    $bekannt = [];
    for ($i = 0; $i < $e['entries']; $i++) {
        if ($p + 46 > $len || substr($d, $p, 4) !== "PK\x01\x02") return 'ZIP nicht lesbar';
        $h = unpack('vmade/vneed/vflags/vmethod/vtime/vdate/Vcrc/Vcsize/Vusize/vnlen/velen/vclen/vdisk/vintern/Vextern/Vlokal', substr($d, $p + 4, 42));
        $nameZ = substr($d, $p + 46, (int) $h['nlen']);
        if ((int) $h['flags'] & 1) return 'ZIP verschlüsselt';
        $g = masar_upload_zip_name($nameZ);
        if ($g !== '') return $g;
        // Lokaler Dateikopf muss denselben Namen tragen wie das Inhaltsverzeichnis (Review SEC2-05)
        $lp = (int) $h['lokal'];
        if ($lp + 30 > $len || substr($d, $lp, 4) !== "PK\x03\x04") return 'ZIP nicht lesbar';
        $lh = unpack('vneed/vflags/vmethod/vtime/vdate/Vcrc/Vcsize/Vusize/vnlen/velen', substr($d, $lp + 4, 26));
        if (substr($d, $lp + 30, (int) $lh['nlen']) !== $nameZ) return 'ZIP mit abweichenden Dateinamen';
        if ((int) $lh['flags'] & 1) return 'ZIP verschlüsselt';
        // Bereich dieses Eintrags (Kopf + Daten): darin liegende „PK“-Folgen gehören zum Inhalt (z. B. eine DOCX-Datei)
        $bekannt[] = [$lp, $lp + 30 + (int) $lh['nlen'] + (int) $lh['elen'] + (int) $h['csize']];
        $p += 46 + (int) $h['nlen'] + (int) $h['elen'] + (int) $h['clen'];
    }
    // Versteckte Einträge: lokale Köpfe außerhalb aller bekannten Einträge (Lücken im Archiv) mit unzulässigem Namen
    $bekannt[] = [(int) $e['cdoffset'], $pos + 22];
    $o = 0;
    while (($o = strpos($d, "PK\x03\x04", $o)) !== false && $o + 30 <= $len) {
        $drin = 0;
        foreach ($bekannt as [$von, $bis]) if ($o >= $von && $o < $bis) { $drin = max($bis, $o + 4); break; }
        if ($drin) { $o = $drin; continue; }   // Inhalt eines bekannten Eintrags: dahinter weitersuchen
        {
            $nl = unpack('v', substr($d, $o + 26, 2))[1] ?? 0;
            if ($nl > 0 && $nl <= 512 && $o + 30 + $nl <= $len) {
                $nm = substr($d, $o + 30, (int) $nl);
                if (preg_match('//u', $nm) && masar_upload_zip_name($nm) !== '') return 'ZIP mit verstecktem Eintrag';
            }
        }
        $o += 4;
    }
    return '';
}

/** Name eines ZIP-Eintrags prüfen. '' = in Ordnung, sonst Grund. */
function masar_upload_zip_name(string $nameZ): string
{
    if ($nameZ === '' || str_contains($nameZ, '..') || str_starts_with($nameZ, '/') || str_starts_with($nameZ, '\\') || preg_match('~^[A-Za-z]:~', $nameZ)) return 'ZIP mit unsicherem Pfad';
    // Steuerzeichen und Richtungszeichen (U+202E „rechts nach links“ macht aus „rechnung‮fdp.exe“ scheinbar eine PDF)
    if (preg_match('~[\x00-\x1f\x7f]~', $nameZ) || preg_match('~\x{200E}|\x{200F}|[\x{202A}-\x{202E}]|[\x{2066}-\x{2069}]~u', $nameZ)) return 'ZIP mit unzulässigem Dateinamen';
    if (!preg_match('//u', $nameZ) && preg_match('~\xE2\x80[\x8E\x8F\xAA-\xAE]|\xE2\x81[\xA6-\xA9]~', $nameZ)) return 'ZIP mit unzulässigem Dateinamen';
    $ordner = str_ends_with(str_replace('\\', '/', $nameZ), '/');
    $teile = array_values(array_filter(explode('/', str_replace('\\', '/', $nameZ)), 'strlen'));
    foreach ($teile as $t) {
        // Windows entfernt Leerzeichen/Punkte am Ende beim Speichern („evil.exe “ → „evil.exe“) – Review MISS-02
        if (rtrim($t, " .") !== $t) return 'ZIP mit unzulässigem Dateinamen';
    }
    if ($ordner) return '';
    $letzter = strtolower((string) end($teile));
    if ($letzter === '.htaccess' || $letzter === 'htaccess') return 'ZIP enthält htaccess-Datei';
    foreach (explode('.', $letzter) as $k => $teil) {
        if ($k > 0 && in_array(trim($teil), MASAR_UPLOAD_ZIP_VERBOTEN, true)) return 'ZIP enthält ' . trim($teil) . '-Datei';
    }
    // Mac-Begleitdateien („__MACOSX/…/._name“, „.DS_Store“) und „Thumbs.db“ sind keine Programme
    if (($teile[0] ?? '') === '__MACOSX' && str_starts_with($letzter, '._')) return '';
    if ($letzter === '.ds_store' || $letzter === 'thumbs.db') return '';
    $endung = str_contains($letzter, '.') ? substr($letzter, strrpos($letzter, '.') + 1) : '';
    if (!in_array($endung, MASAR_UPLOAD_ZIP_ERLAUBT, true)) return 'ZIP enthält ' . ($endung !== '' ? $endung . '-Datei' : 'Datei ohne Endung');
    return '';
}
