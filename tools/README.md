# Werkzeuge (nur für die Bearbeitung)

Der Ordner wird per `.htaccess` für Besucher gesperrt (`tools/`, `*.md`, `*.py`, `*.mjs`).
Alle Skripte arbeiten standardmäßig im Repository-Wurzelordner. Mit `MASAR_ROOT=/pfad/kopie`
lassen sie sich gefahrlos an einer Kopie testen.

Voraussetzungen: Python 3.13 (+ Pillow, fest mit Hashwert in `tools/requirements.txt`:
`python3.13 -m pip install --require-hashes -r tools/requirements.txt`), `ffprobe` (ffmpeg, Videolängen auf `referenzen.html`),
PHP 8.3 (pdo_sqlite, mbstring), Node mit Playwright (lokal oder global, `npm root -g`), Chromium unter `/opt/pw-browsers/chromium`
oder Playwright-Standard.

## Ein Befehl: bauen und prüfen

```
python3 tools/build_all.py --check   # Probelauf in einer Kopie + zweiter Lauf: muss „Idempotent“ melden
python3 tools/build_all.py           # alles im Repository: Generatoren → OG erhalten → Nachbearbeitung
python3 tools/check_site.py          # Links, Anker, Bilder/Skripte, doppelte IDs, alt, <main>, Sitemap, ?v=, Blöcke
python3 tools/seo/seo_check.py --kurz # SEO-Regeln (siehe unten)
python3 tools/checks/alle.py --kurz  # Prüfer Preise, Aussagen, JSON-LD, KI-Dateien (siehe „Prüfer“) – muss 0 Fehler melden
bash tests/run.sh                    # Anfragesystem: Unit-Tests + Rauchtest der Endpunkte (synthetisch, siehe „Tests und CI“)
node tools/smoke_test.mjs            # Browser-Rauchtest 390/1280 px (startet php -S selbst)
```

In der Cloud-Arbeitsumgebung `python3.13` statt `python3` verwenden (dort hat `python3` ein defektes Pillow).

- `build_all.py` führt alle Generatoren und die Nachbearbeitung in der Reihenfolge unten aus, bricht beim ersten
  Fehler ab und zeigt je Schritt, wie viele Dateien er geändert hat. `--dry` arbeitet nur in einer temporären Kopie
  und listet die Dateien, die sich ändern würden; `--check` macht danach einen zweiten Lauf und meldet Exit 1, wenn
  der noch etwas ändert (so fallen Skripte auf, die Blöcke bei jedem Lauf verschieben), und lässt zum Schluss die Prüfer
  `tools/checks/alle.py` auf der Kopie laufen. `--only post` (nur
  Nachbearbeitung), `--only a11y,marke`, `--skip ki_artikel`, `--list`, `-v`. Der interne Schritt `og` setzt die
  OG-Vorschaubilder (og:image/twitter:image) wieder ein, die die Seiten vor dem Lauf hatten – die Generatoren
  kennen sie nicht. Nicht enthalten: `og_cards.py add` (neue Vorschaubilder), `bannerpreise.py` (einmalig), Angebote.
- Regel für alle Nachbearbeitungs-Skripte: einen vorhandenen Marker-Block **an Ort und Stelle** ersetzen und nur
  neu einsetzen, wenn er fehlt – nie „entfernen und am Ende wieder anhängen“ (sonst wandern Blöcke bei jedem Lauf).
- `check_site.py` ändert nichts und endet mit Exit 1 bei Befunden; `--nur links,ids`, `--max 20`, `--list`.
  `kopfcss` (seit 14.12.2026): kein `<style>` im `<body>` mit Regeln für Kopfzeile, Seitenkopf oder Seitenbreite
  (`.nav-inner`, `.page-hero`, `.hero`, `.container` …) – solche Regeln greifen erst, wenn der Browser beim Laden bis dorthin
  gelesen hat, und der erste Bildschirm springt (so war es auf `leistungen.html`, CLS bis 0,20). Seitenweite Regeln gehören in den `<head>`.
  Ausnahmen: die QR-Landingpages (`qr.html`, `qr/index.html`) haben eine eigene Mini-Fußzeile ohne Claim und ohne `<main>`.
- `smoke_test.mjs` prüft wichtige Seiten auf JS-Fehler, fehlende eigene Dateien, waagerechtes Scrollen (nennt das zu
  breite Element) und ob Assistent, Terminbuchung, Status, KI-Demo und KI-Bausteine aufgebaut werden und auf den ersten
  Klick reagieren. Externe Hosts werden blockiert. `--all` (alle Sitemap-Seiten), `--pages a.html,b.html`,
  `--base http://…` (vorhandener Server), `--shots ordner/` (Bildschirmfotos). PHP-Endpunkte laufen dabei echt –
  `termin.php`/`bewertung.php` können in `data/` Dateien anlegen (per `.gitignore` ausgeschlossen).

## Seitengeneratoren

Kette: `branchen/gen_branchen.py` (Grundgerüst: Kopf, Navigation, Fußzeile aus
`schilder-berlin.html`, Icons, Helfer `esc`, `wa`, `sec`) → `folien/gen_folien.py`
(`build_f`, Folien-Layout) → die Seiten-Generatoren lesen den Code der Vorgänger per `exec`.

| Skript | Erzeugt |
|---|---|
| `folien/lkw_page.py` | LKW-/Fahrzeug-Seite |
| `folien/nrw_pages.py` | NRW-Leistungsseiten (Leuchtreklame, Schilder, Schaufenster, Fensterfolie, Webdesign) |
| `folien/nrw_staedte.py` | Städteseiten Köln, Düsseldorf, Dortmund, Essen, Bochum × 4 Leistungen |
| `folien/banner_pages.py` | `pvc-banner-berlin.html`, `pvc-banner-nrw.html` |
| `folien/umland_pages.py` | früher `werbeagentur-<stadt>.html` (15 Brandenburg + Herne, Mülheim, Bottrop) – seit 27.11.2026 zusammengeführt (301), **nicht mehr in der Pipeline, nicht wieder einhängen** |
| `folien/einsatz_page.py` | `einsatzgebiete.html` |
| `folien/hamburg_page.py` | `werbeagentur-hamburg.html` (aus `werbeagentur-nrw.html`; Projekt Oscar Jacobson oben, Schwerpunkte mit Ankern, Tabelle „Preise in Hamburg“ aus `tools/preise/preisliste.json`, Titel/Beschreibung aus `seo/snippets.py`). Bricht mit klarer Meldung ab, wenn ein NRW-Quelltext fehlt – `werbeagentur-nrw.html` und Generator zusammen ändern |
| `folien/projekt_hamburg_page.py` | `projekt-schaufensterfolie-hamburg.html` – Projektseite Oscar Jacobson (Dezember 2026); Kopf, Navigation, Footer und Kontaktbereich aus `schaufensterfolie-store-eroeffnung.html` (läuft direkt davor). Nur belegter Umfang, neutral, wer ausgeführt hat; nicht in der Navigation |
| `folien/filialisten_page.py` | `werbeprojekte-filialisten.html` – B2B-Seite „Werbeprojekte für Filialisten und Marken“ (Dezember 2026), Vorlage ebenfalls die Store-Seite; Assistent mit `data-start="grossprojekt"`, keine Preise; liest Titel/Beschreibung aus `seo/snippets.py` und bricht ab, wenn sie fehlen; nicht in der Navigation |
| `folien/ki_pages.py` | `ki-fuer-arztpraxen-berlin.html`, `ki-fuer-pflegedienste-berlin.html`, `ki-fuer-handwerker-berlin.html` |
| `folien/textil_page.py` | `textildruck-berlin.html` |
| `branchen/gastro_page.py` | `werbung-gastronomie-berlin.html` (Kopf/Fußzeile aus `werbung-fahrschule-berlin.html`, baut Brutto und Assistent selbst ein) |
| `folien/store_eroeffnung_page.py` | `schaufensterfolie-store-eroeffnung.html` (Opening Soon, mit englischem Abschnitt) aus der Saisonseite; beachtet `MASAR_ROOT` |
| `blog/stadt_ratgeber.py`, `blog/ki_artikel.py` | Stadt-Ratgeber und KI-Ratgeber im Blog (siehe unten) |

Die Generatoren übernehmen Kopf, Navigation und Fußzeile aus `schilder-berlin.html`, aber ohne das offene `<main>` und
ohne die Kopf-Blöcke der Nachbearbeitung (`kopf-klar`, `a11y-fix`, `schnell`, `umbruch`) – die setzt die Kette selbst.
Am einfachsten alles über `build_all.py` laufen lassen.

Aufruf jeweils `python3 tools/folien/<skript>.py`. Danach immer:

1. `python3 tools/add_assistent.py` – baut den Anfrage-Assistenten ein (idempotent, `--dry` zum Prüfen)
   und `python3 tools/sticky_termin.py` – untere Leiste mit Link „Kostenlose Beratung buchen“ (Thema der Seite)
2. Vorschaubilder/Meta: `python3 tools/og/og_cards.py add <seite.html> <bild.webp|-> "<Kategorie>" "<Überschrift>" "<Unterzeile>"`
   (nur Meta-Tags: `og_cards.py meta <seite.html> "<Überschrift>"`)
3. Neue Seiten in `sitemap.xml`, ggf. `llms.txt` und `einsatzgebiete.html` eintragen, IndexNow melden.

Hinweis: Die Generatoren wurden am 15.10.2026 aus dem Verlauf wiederhergestellt und geprüft
(Inhalt identisch mit den Live-Seiten). Seit 05.11.2026 erzeugen sie die Lucide-Symbole der Live-Seiten,
`<style id="hero-mobile">` kommt aus der Vorlage, die OG-Angaben erhält `build_all.py` (Schritt `og`).
Ein kompletter Neuaufbau mit `build_all.py` ändert die Seiten nicht mehr inhaltlich (nur Leerraum/Reihenfolge im Kopf).
Nicht wiederhergestellt: die Datenmodule der älteren Seiten (`branchen/pages.py`,
`folien/folien_pages.py`) – `gen_branchen.py`/`gen_folien.py` dienen nur noch als Bibliothek.

## Angebote

```
python3 tools/angebot/angebot.py tools/angebot/privat/<kunde>.json
```

Erzeugt HTML + A4-PDF im Masar-Layout und rechnet Netto, MwSt., Brutto, Anzahlung/Rest.
Vorlage: `angebot/beispiel.json`. Kundendaten und Stempel (`privat/stempel.png`) nur in
`tools/angebot/privat/` – der Ordner ist in `.gitignore`, das Repository ist öffentlich.

## Blog: Stadt-Ratgeber

`python3 tools/blog/stadt_ratgeber.py` erzeugt `blog/werbeanlage-<stadt>.html` (19 Städte: NRW, Hamburg, Potsdam) mit belegten lokalen Regeln und Quellen; Vorlage ist `blog/aussenwerbung-berlin-ratgeber.html`.
Danach OG-Karten mit `og_cards.py add` erneuern. Die Stadtseiten verlinken per Hinweisbox auf ihren Ratgeber –
nach dem Neu-Erzeugen von `nrw_staedte.py`/`umland_pages.py` die Box wieder einsetzen (bei Hamburg macht das `hamburg_page.py`).

## Blog: Ratgeber Werbetechnik

`python3 tools/blog/werbetechnik_ratgeber.py` erzeugt 5 Ratgeber (Leuchtreklame Strom & Schaltzeiten, Werbung auf Autoscheiben,
Bauzaunbanner, Arbeitskleidung bedrucken, Logo-Dateien) aus der Vorlage `blog/fotowand-firmenfeier.html` und trägt sie
idempotent in `blog/index.html`, `sitemap.xml` und `llms.txt` ein. Vorschaubilder einmalig mit `og_cards.py add` (Werte im Feld `og`);
danach `blog_kurzbox.py` und `umbruch.py`.

## SEO: Suchergebnis-Snippets

`python3 tools/seo/snippets.py` setzt Titel und Beschreibung (inkl. og/twitter) für die Seiten mit den meisten
Impressionen laut Search Console (Titel ≤ 60 Zeichen, Beschreibung 110–160, nur echte „ab“-Preise).
`--dry` prüft nur die Längen. Nach dem Neu-Erzeugen von Seiten erneut ausführen.
`python3 tools/seo/stadt_lokal.py` fügt den 25 NRW-Städte-Leistungsseiten (schilder/leuchtreklame/schaufensterbeschriftung/
fensterfolie/werbeagentur × Köln, Düsseldorf, Dortmund, Essen, Bochum) einen Abschnitt „Vor Ort in <Stadt>“ mit den belegten
lokalen Regeln, Tipps und FAQ aus `tools/blog/stadt_ratgeber.py` hinzu (idempotent, Marker `<!-- lokal:start -->`).
Nach `nrw_staedte.py` erneut ausführen (die Fensterfolie-Städteseiten gibt es nicht mehr, dafür einen Städte-Abschnitt auf `fensterfolie-nrw.html`).

`python3 tools/seo/referenzen_einbau.py` zeigt drei echte Projektfotos („Aus unserer Arbeit“) auf Leuchtreklame-, Fahrzeug-,
Werbetechnik- und Regionsseiten.
`python3 tools/seo/hero_klar.py` setzt auf 14 Leistungsseiten oben „ab“-Preis + drei Zusagen (und echte Fotos bei Fahrzeug/Leuchtreklame Berlin).
`python3 tools/seo/wissen_abschnitte.py` setzt auf 8 Leistungsseiten (Leuchtreklame Berlin/NRW, Fahrzeugbeschriftung Berlin/NRW,
PVC-Banner Berlin/NRW, Textildruck, Grafikdesign) vor den FAQ einen belegten Wissens-Abschnitt mit Link zum passenden Ratgeber
(Marker `<!-- wissen:start -->`, idempotent) und einen Link-Chip in „Passend dazu“ (auch Schilder Berlin/NRW, LKW Berlin).
Hintergrund: `docs/wettbewerb-2026-11.md`.
Reihenfolge nach dem Neu-Erzeugen (so in `build_all.py`): Generatoren → OG erhalten → `add_assistent.py` → `sticky_termin.py` → `stadt_lokal.py` → `wissen_abschnitte.py` → `referenzen_slides.py` → `referenzen_einbau.py` → `hero_klar.py` → `snippets.py` → `blog_kurzbox.py` → `schnell.py` → `nrw_whatsapp.py` → `partner_hinweis.py` → `navigation.py` (Hauptnavigation und Mobilmenü 2027) → `a11y.py` → `marke.py` (Farben nach Markenleitfaden, Claim) → `umbruch.py` (ohne Brotkrumen-Leiste und Silbentrennung) → `a11y_2027.py` (Barrierefreiheit 2027) → `jahr.py` (Jahreszahl in der Urheberzeile des Footers) → `vorschau.py` → `entitaet.py` → `videos_ld.py` → `sitemap_lastmod.py` → `datemod_sync.py` → `ki_dateien.py` → zum Schluss `seo_check.py` und `checks/alle.py`.
Das ist ein Auszug – die vollständige, maßgebliche Reihenfolge (auch `partnerwerkstatt`, `werbevideo_einbau`, `brutto`, `schrift_fallback` …) zeigt `python3 tools/build_all.py --list`.
`snippets.py` stellt am Ende auch die Vorschaubilder wieder her (`og_cards.py sync`: Seiten, die nach dem Neu-Erzeugen wieder `logo.png`
als og:image haben, bekommen ihr vorhandenes `og/<seite>.jpg`) und ruft `strukturdaten.py` auf (Artikel-JSON-LD mit Vorschaubild statt Logo,
`@id …/#identity` für author/publisher). `schnell.py` ergänzt außerdem `srcset` an Galerie-Bildern („Aus unserer Arbeit“) und entfernt das
Vorladen des Logos (Schriften und Hero-Bild haben Vorrang).

## SEO-Prüfung

`python3 tools/seo/seo_check.py` prüft alle öffentlichen Seiten und ändert nichts (`--kurz` nur Zusammenfassung, `--regel og-logo,faq`
nur bestimmte Regeln, Seitennamen als Argument nur diese Seiten). F = Fehler (Exit-Code 1), H = Hinweis. Regeln u. a.: Titel ≤ 60 Zeichen
und eindeutig, Beschreibung 50–160 und eindeutig, genau eine H1, Canonical = eigene URL, hreflang = Canonical, og:image vorhanden/kein Logo/
Maße stimmen, JSON-LD gültig (FAQ-Fragen sichtbar, Brotkrumen-Ziele vorhanden, Artikel mit Bild, VideoObject-Pflichtfelder, Adresse nur
Bristolstraße 19E, Firmen-`@id`), Bilder (alt, width/height, Datei vorhanden, srcset, kein lazy am Hero), interne Links ohne tote Ziele,
verwaiste Seiten, fast gleiche Seiten (`aehnlich`, ≥ 60 % gleicher Haupttext – Doorway-Risiko), Sitemap vollständig/ohne noindex,
lastmod aktuell, robots.txt, llms.txt-Links.
`python3 tools/seo/sitemap_lastmod.py` setzt `<lastmod>` nur, wenn sich der Inhalt einer Seite geändert hat (Hash-Speicher
`tools/seo/inhalt_hashes.json`; Technik-, Farb- oder Fußzeilen-Änderungen zählen nicht). Seit 14.12.2026 zählen außer dem sichtbaren Haupttext
auch FAQ-Fragen und -Antworten (auch Antworten ohne `<p>`), `<title>`, Meta-Beschreibung und der Text der JSON-LD-Blöcke (ohne `dateModified`);
gespeicherte Werte der alten Berechnung bleiben gültig, solange der Haupttext gleich ist. `--dry` zeigt nur an, `--git` berechnet die Startwerte neu.
`python3 tools/seo/partner_hinweis.py` legt offen, wer was ausführt (Inhaber, 05.11.2026): Footer-Zeile auf allen Seiten, Hinweis-Kasten vor dem
Kontaktbereich auf Leuchtreklame-, Messe-, Fahrzeug-, Schilder- und Regionsseiten, und auf Leuchtreklame-Seiten keine eigene Herstellung/Montage
beleuchteter Anlagen (Bau/Montage durch in die Handwerksrolle eingetragene Partnerbetriebe, Anschluss durch eingetragenen Elektrofachbetrieb).
Seit 14.12.2026 `VERSION = 2` (Marker `<!-- partner-hinweis v2 -->`, der alte Marker ohne Fassung wird erkannt): vorhandene Footer-Zeilen und
Kästen werden bei jedem Lauf an Ort und Stelle auf die aktuelle Fassung gebracht. Der Kontaktbereich wird als `<section id="kontakt">` **oder**
`<div id="kontakt">` erkannt; steht ein Kasten dahinter, wird er davor gesetzt (idempotent – Achtung bei neuen Seiten, deren `id="kontakt"` weit
oben steht). Neue Seiten mit Montage-Versprechen hier eintragen (`art_fuer`). Impressum-Abschnitt `#leistungserbringung`, AGB § 3.4.
`python3 tools/seo/partnerwerkstatt.py` ersetzt alte Werkstatt-/Eigenfertigungs-Sätze in Seiten **und** Quellen (`.html .js .txt .py .json .php .md`,
ohne `intern/`, `tools/checks/`, `tools/brand/`, `tools/angebot/privat/`) – Prüfer, die alte Sätze absichtlich zitieren, gehören nach `tools/checks/`.
`python3 tools/seo/navigation.py` (in `build_all.py` direkt vor `a11y`, Dezember 2026, **Freigabe des Inhabers nötig**) setzt auf allen Seiten mit Hauptnavigation dieselbe Linkliste: Leistungen ▾ (auf NRW-Seiten die NRW-Leistungsseiten), Regionen ▾ (Berlin, Potsdam, Brandenburg, Hamburg, NRW, Einsatzgebiete), Filialisten & Marken, Referenzen ▾ (mit den Projekten), Über uns, Kostenlose Beratung, „Projekt anfragen“; im Mobilmenü dieselben Gruppen als `<details>`. Logo, Telefon- bzw. WhatsApp-Link (NRW/Hamburg), Kontaktzeile und Anfrage-Knopf der Seite bleiben unverändert. Menüpunkte nur dort ändern (Listen `LEISTUNGEN`, `REGIONEN`, `REFERENZEN`), nicht in einzelnen Seiten; `--check` meldet Abweichungen.
`python3 tools/seo/a11y.py` sorgt für Barrierefreiheit nach WCAG (axe ohne Befund am 02.11.2026): echtes `<main>`, WhatsApp-Knopf/Sticky-Leiste als Landmark, Überschriftenfolge (Footer h2, Karten h3).
`python3 tools/seo/a11y_2027.py` (in `build_all.py` direkt nach `umbruch`, Dezember 2026) ergänzt WCAG 2.2 AA: setzt `css/a11y-2027.css` verdichtet als `<style id="a11y-2027">` nach dem Link auf `viral-ui.css` in alle öffentlichen Seiten (Fokusrahmen, Sticky-Leiste, Kontraste, Bewegung, Zielgrößen, Formular-Hinweise), korrigiert zugängliche Namen, `lang="en"`, Sprunglink, `decoding="async"` und hebt die `?v=` der geänderten Skripte auf mindestens den Stand in `SKRIPTE`. Nach jeder Änderung an einer dieser JS-Dateien dort die Zahl um eins erhöhen (nie senken) – `check_site.py` verlangt einheitliche Versionen; Generatoren mit festem `?v=` gleich mitziehen.
`python3 tools/seo/blog_kurzbox.py` setzt in jedem Ratgeber nach der Einleitung eine kurze Angebotsbox (Text/Link aus der `.article-cta` des Artikels) – nach neuen Ratgebern ausführen.
`python3 tools/seo/nrw_whatsapp.py` sorgt seit 23.11.2026 dafür, dass überall die Firmennummer 0178 514 3918 steht: Es entfernt die frühere
NRW-Nummer (0178 2410682), falls ein Generator sie wieder einsetzt (auch auf Seiten mit `data-region="nrw"`).
`python3 tools/seo/schnell.py` fügt allen öffentlichen Seiten Speculation Rules (Vorladen interner Links) und weiche Seitenübergänge (View Transitions) hinzu – auch nach neuen Seiten ausführen.

## Markenleitfaden
`tools/brand/brand_guide.html` → `Masar_Markenleitfaden.pdf` (2 Seiten: Logo, Farben, Schrift, Sprache, Bildsprache, Anwendung).
Neu erzeugen: `node tools/angebot/pdf.mjs tools/brand/brand_guide.html tools/brand/Masar_Markenleitfaden.pdf`.
`logo_transparent.png` / `logo_negativ.png` (weiß auf Navy) liegen daneben. Claims sind nur Vorschläge, nicht festgelegt.

## Referenzen als Bilderstrecken
`python3 tools/seo/referenzen_slides.py` baut auf `referenzen.html` je Leistung eine Slideshow (Leuchtreklame, Schaufenster & Folien,
Fahrzeuge, Druck & Gastro-Werbung, Aus der Werkstatt, Digital Signage, Grafikdesign) – Bilder, Texte und Reihenfolge stehen in `KATEGORIEN`.
Neue Fotos: farbkorrigiert als `referenzen/<name>.webp` (max. 1600 px) + `<name>-720.webp` ablegen, Eintrag ergänzen, Skript ausführen,
danach `referenzen_einbau.py` (Leistungsseiten) und `a11y.py`. Nur echte, fertige Arbeiten – Visualisierungen/Mockups nicht als Referenz.
Gibt es zusätzlich `<name>-480.webp`, bekommt das Bild ein `srcset` mit der echten Breite. Alle Bilder der Strecken laden „lazy“
(die Strecken liegen weit unter dem ersten Bildschirm).

## Kostenloses Werkzeug: Druckdaten-Check

`python3 tools/folien/druckcheck_page.py` erzeugt `druckdaten-check.html` (Layout wie `build_f`). Die Prüfung macht `/druckcheck.js`
komplett im Browser (keine Übertragung): Format + Beschnitt (TrimBox/BleedBox aus den Seitenobjekten, auch in Objekt-Streams; ohne
TrimBox wird aus der Seitengröße geschätzt, TrimBox = MediaBox zählt als „keine“), Maßstab, effektive Bildauflösung je Bild
(pdf.js-Operatorliste, Bildliste schwächstes zuerst), eingebettete Schriften, Haarlinien < 0,25 pt und Schrift < 6 pt im Endformat
(× Maßstab; Linien/Texte komplett außerhalb des Endformats zählen nicht), Farbraum (RGB/CMYK/PDF-X; Flate + ASCII85),
Sonderfarben/Schneidekontur, Texte zu nah am Schnitt. Vorschau mit Linien und Markierungen, große Ansicht (`<dialog>`, Zoom,
Verschieben, Seiten blättern, Linien ein/aus), Prüfbericht über `window.print()` (Druck-CSS `html.dc-printing #dc-report`); dazu Pixel-Rechner.
Nicht erkennbar: Gesamtfarbauftrag, Überdrucken, weiße Linien auf Weiß, Schriften in Mustern/Type3.
pdf.js 4.10.38 liegt selbst gehostet unter `/js/pdfjs/` (als `.js`, weil `.mjs` per `.htaccess` gesperrt ist; Lizenz in `/lizenzen/`).
Richtwerte stehen doppelt (Tabelle im Generator und `TYP` in `druckcheck.js`) – gleich halten. `tools/seo/druckcheck_links.py` setzt
Hinweis-Kästen auf Druck-Seiten und passenden Ratgebern.

## Kostenloses Werkzeug: Leuchtbuchstaben-Konfigurator

`python3 tools/folien/konfigurator_page.py` erzeugt `leuchtbuchstaben-konfigurator.html`; die Vorschau macht `/konfigurator.js` (Canvas, im Browser).
5 Schildarten (Buchstaben, Leuchtkasten, Firmenschild, Ausleger, Schaufenster), Buchstaben in 3 Ausführungen (frontleuchtend, rückleuchtend/Halo,
unbeleuchtet), 7 Schriften (selbst gehostet in `/fonts/konfig/`, OFL, Lizenz in `/lizenzen/`), Farben, Lichtfarbe, Tag/Nacht, Maße, eigenes
Fassadenfoto (wird nicht hochgeladen), Ansicht aus der Entfernung, Lesbarkeit nach USSC (LI 30 ft/in, ×0,83/×0,67), Genehmigungshinweis je Region.
**Keine Preisberechnung** (Inhaber, 24.10.2026). „Festpreis-Angebot anfordern“ füllt das Formular und hängt die Vorschau als PNG an.
Verlinkt über `tools/seo/druckcheck_links.py` (Marker `konfig-hinweis`).

## Werbevideos

`TMPDIR_VIDEO=<ordner> node tools/video/werbevideos.mjs [name]` rendert 3 Werbevideos (16:9, 15 s, ohne Ton) aus echten Referenzfotos:
Leuchtreklame, Schaufenster, Fahrzeugbeschriftung → `videos/werbung-*.mp4|webm|webp`. Bild für Bild mit Chromium, dann ffmpeg. Keine Preise im Video.
Eingebaut über `tools/seo/werbevideo_einbau.py` (direkt nach dem Seitenkopf, startet stumm beim Sichtbarwerden, bei „weniger Bewegung“ nur mit Bedienelementen).

Vorschaubilder aller Videos mit `preload="none"` lädt `tools/seo/video_poster.py` (Schritt direkt nach `werbevideo_einbau`, seit
14.12.2026) erst, wenn das Video in die Nähe des Bildschirms kommt: aus `poster="…"` wird `data-poster="…"`, ein kleines Skript am
Ende von `<body>` (Marker `poster`) setzt das Bild 600 px vorher ein. Generatoren schreiben weiter `poster="…"`. Ein Video im ersten
Bildschirm bekommt `data-poster-sofort` und bleibt unverändert. `check_site.py` prüft auch `data-poster`.

## KI-Dateien

`tools/seo/ki_dateien.py` (letzter Schritt in `build_all.py`): schreibt den Abschnitt „## Preise“ in `llms.txt` und erzeugt `preise.md` (Preisliste mit netto und brutto) – beides aus `tools/preise/preisliste.json` –, dazu `llms-full.txt` (llms.txt + sichtbarer Text der wichtigsten Seiten, Liste `SEITEN`; seit 14.12.2026 auch `projekt-schaufensterfolie-hamburg.html` und `werbeprojekte-filialisten.html`) und setzt die Verweise im `<head>` von Startseite, Leistungen und Über uns. Preise **nur in `tools/preise/preisliste.json`** pflegen (siehe „Preise“). Messung und Stand: `docs/ki-sichtbarkeit.md`.
Die Ratgeber-Links in `llms.txt` stehen in den Abschnitten „## Ratgeber Werbetechnik: Kosten, Regeln und Praxis“ und „## Ratgeber KI in Praxis & Pflege“;
`blog/werbetechnik_ratgeber.py` und `blog/markt_ratgeber.py` (`llms()`) tragen neue Ratgeber im Abschnitt „Ratgeber Werbetechnik“ ein, nicht am Dateiende.

Weitere Werkzeuge für Suche und KI-Suche (Bericht `docs/ki-suche-audit-2026-11.md`):

- `tools/seo/entitaet.py` (Pipeline): Firmenangaben im JSON-LD widerspruchsfrei – ein Firmenknoten `#identity` (Typ `LocalBusiness` + `ProfessionalService`, seit 14.12.2026 ohne `PrintShop`; Beschreibung = freigegebene Beschreibung, Konstante `FIRMA`), `WebSite`-Knoten, Inhaber mit @id, Leistungskatalog aus `tools/preise/preisliste.json` (die frühere Liste `LISTENPREISE` gibt es nicht mehr), `provider` nur als Verweis. JSON-LD der Startseite nicht von Hand ändern – die Pipeline überschreibt es.
- `tools/seo/videos_ld.py` (Pipeline, nach `entitaet`): `<script type="application/ld+json" id="video-ld">` mit `VideoObject` auf jeder Seite, die ein Video aus der festen Liste `VIDEOS` zeigt (nur mit echtem Vorschaubild `…webp` neben der `.mp4`; gefunden über `<source src="/videos/…mp4">` oder `<a href="/videos/…mp4" data-video>`). Beschreibungen nur mit belegtem Umfang, ohne Aussage, wer montiert hat; der KI-Erklärfilm ist als solcher gekennzeichnet. Wird bei jedem Lauf neu geschrieben, Seiten ohne Video verlieren einen alten Block. Neue Videos in `VIDEOS` eintragen (mit `uploadDate` = Tag der Veröffentlichung).
- `tools/seo/jahr.py` (Pipeline, seit 01.01.2027): setzt „© <Jahr> Masar Werbeagentur“ im Footer aller Seiten auf die Konstante `JAHR` (feste Zahl, zum Jahreswechsel anheben). Fasst keine anderen Jahreszahlen an.
- `tools/seo/vorschau.py` (Pipeline): Robots-Angabe mit vollen Auszügen und großen Vorschaubildern auf allen indexierbaren Seiten.
- `tools/seo/ki_logs.py access.log`: zählt Crawler-Abrufe und Besuche aus KI-Antworten im Server-Protokoll (Protokoll nicht committen).
- `inc/indexnow.php`: gemeinsame IndexNow-Logik; `cron.php` meldet geänderte Seiten von selbst, `/indexnow.php` bleibt für den Handaufruf.

## Preise: zentrale Preisquelle (`tools/preise/`, seit 14.12.2026)

- `tools/preise/preisliste.json`: alle freigegebenen, ohnehin veröffentlichten Verkaufspreise (netto) mit `id`, `name`, `preisart`
  (`ab`/`mindest`/`fest`), `einheit` (z. B. `buchstabe`, `m2`, `monat`), Werten je Region (Berlin; Brandenburg wie Berlin; NRW; Hamburg wie NRW),
  Seiten, auf denen der Preis steht, und Freigabe-Vermerk; dazu `gruppen`, `bedingungen` und ein `archiv` alter, ersetzter Preise.
  **Keine Vorschläge, Kosten, Einkaufspreise oder Margen** in diese Datei – das Repository ist öffentlich. Werte nur mit Freigabe des Inhabers
  ändern und die Preistabelle in `CLAUDE.md` gleich mitziehen (der Prüfer vergleicht beide).
- `tools/preise/preise.py`: lädt und prüft die Datei (Schema, doppelte ids; Exit 1 bei Fehlern), `--llms` gibt den Abschnitt „## Preise“ für
  `llms.txt` aus. Brutto wie `seo/brutto.py` (netto × 1,19, kaufmännisch auf Cent). Leser: `seo/ki_dateien.py` (llms.txt, `preise.md`),
  `seo/entitaet.py` (Leistungskatalog der Startseite), `folien/hamburg_page.py` (Tabelle „Preise in Hamburg“) und die Prüfer.
- `tools/seo/brutto.py`: Beträge in `<span data-preis="extern">…</span>` (Marktwerte, Gebühren, Fremdpreise – keine Masar-Preise)
  bekommen **keinen** Bruttozusatz; so markieren statt den Betrag umzuschreiben.
- Aufbau von `preisliste.json` (seit 14.12.2026): unter `preise` stehen nur **aktive** Preise (`status: "aktiv"`), unter `archiv` die
  ersetzten Werte (`status: "archiviert"`, `gueltig_bis`, `quelle`) – ein Archivwert auf einer Seite ist ein Fehler im Prüfer. Je Preis
  `leistungen` (Gestaltung, Produktion, Lieferung, Partner-Montage, Elektroanschluss: enthalten · nicht · aufpreis · entfaellt · unklar)
  mit `leistungen_beleg` (wörtliches Zitat + Seite; der Prüfer kontrolliert, dass das Zitat noch dort steht).
  `python3.13 tools/preise/preise.py --leistungen` zeigt die Übersicht.
- **Freigabeweg für Preisänderungen:** `/admin/preise.php` (Entwurf → Freigabe durch den Inhaber → Export als JSON, Schema
  `masar-preisexport/1`) → `python3.13 tools/preise/aus_freigabe.py <export.json>` (Vorschau, Standard bzw. `--dry`) →
  `--schreiben` → Seiten/Generatoren und `CLAUDE.md`-Tabelle → Pipeline + Prüfer → Commit. **`/admin/preise.php` schreibt nie eine
  öffentliche Datei**; der Server ändert nichts im Repository (kein Konflikt mit der täglichen Automation). `aus_freigabe.py` lehnt
  Entwürfe, veränderte Dateien (Prüfsumme), ältere oder schon übernommene Freigaben, Archivwerte (ohne `--archivwert-bestaetigt`) und
  Exporte älter als 7 Tage (ohne `--export-bestaetigt`) ab. Eine in der Verwaltung inzwischen **ersetzte** Version erkennt es nur, wenn
  die neuere Freigabe schon übernommen ist – die Vorschau nennt deshalb Version, #id und Exportzeit zum Abgleich in `/admin/preise.php`.
- Offene Preisfragen: `tools/checks/preise_offen.json` (PD-IDs, öffentlich, nur neutrale Kurztexte) wird **nicht von Hand** gepflegt,
  sondern mit `intern/masar-2027/preis_entscheidungen/erzeugen.py` (intern, nicht im Repository) zusammen mit der
  Entscheidungsunterlage `intern/masar-2027/PRICE-DECISIONS-2027.md/.csv` erzeugt. Punkt entschieden → Seite ändern (nach Freigabe),
  Eintrag in `erzeugen.py` schließen, neu erzeugen, Prüfer laufen lassen.

## Prüfer (`tools/checks/`, seit 14.12.2026)

Alle nur lesend, mit `MASAR_ROOT` auch an einer Kopie, Exit 1 bei Fehlern, `--kurz` nur Fehler + Zusammenfassung. Hinweise (H) sind bekannte,
beim Inhaber offene Punkte und kein Grund zum Abbruch.

| Skript | Prüft |
|---|---|
| `checks/alle.py` | führt die vier Prüfer nacheinander aus (auch am Ende von `build_all.py --check`) |
| `checks/preise_check.py` | Preise in Seiten, Kopf, JSON-LD (auch Zahlen-Preise in Offer/PriceSpecification), Skripten und KI-Dateien gegen `preisliste.json`: Archivpreis am Leistungswort oder Widerspruch = Fehler, Archivwert in der Nähe ohne PD-ID = Fehler, Cent-Beträge wie ganze; bekannte Abweichungen mit PD-ID aus `checks/preise_offen.json` (Schlüssel mit Leistung und Befundart, Textmuster mit erwarteter Anzahl je Datei) als Hinweis; Preisnennungen ohne Leistungswort gegen die Bestandsliste `checks/preise_bestand.json` (neu schreiben mit `--bestand-schreiben`, erst nach Prüfung jeder gemeldeten Nennung); „netto“ hinter jedem Preis in Titel/Beschreibungen, Brutto = Netto × 1,19, Leistungskatalog und `CLAUDE.md`-Tabelle = Quelle, Preispaare im Assistenten, Belege der Leistungsangaben. Mit `--kurz` erscheinen zusätzlich alle Hinweise „ohne PD-ID“/„neu“/„nicht mehr gefunden“ (unter GitHub Actions als `::warning`); `--alle` zeigt alle Hinweise |
| `checks/aussagen_check.py` | keine Aussagen als Handwerks-/Meisterbetrieb, Hersteller oder Arbeitgeber eigener Teams vor Ort, keine eigene Werkstatt/Produktion, kein „wir montieren“, kein Schema-Typ `PrintShop`, keine Filiale außerhalb Berlins; Verneinungen und Liste `ERLAUBT` sind zugelassen, Liste `OFFEN` = wartet auf den Inhaber |
| `checks/jsonld_check.py` | jeder JSON-LD-Block gültig; genau ein vollständiger Firmenknoten `#identity` (Startseite), sonst nur Verweise; Typ ohne `PrintShop`, Adresse nur Bristolstraße 19E, keine Bewertungen ohne sichtbare Bewertungen, VideoObject-Pflichtfelder mit vorhandenen Dateien, FAQ mit Antwort |
| `checks/ki_dateien_check.py` | `llms.txt` nach llmstxt.org (Kopf, Zitat, Abschnitte, „## Optional“ zuletzt), alle Links vorhanden, „## Preise“ = Ausgabe der Preisquelle, `preise.md` mit netto/brutto, `llms-full.txt` aktuell, KI-Dateien nicht durch `.htaccess`/`robots.txt` gesperrt |
| `checks/gemeinsam.py` | gemeinsame Hilfen: was „öffentlich“ ist (HTML ohne `tools/`, `data/`, `admin/`, `destadsmuur/`; Skripte im Wurzelordner; KI-Dateien) |

Neue Prüfer, die alte Formulierungen absichtlich zitieren, gehören in diesen Ordner (`partnerwerkstatt.py` lässt ihn aus).

## Tests und CI (`tests/`, `.github/workflows/site-checks.yml`, seit 14.12.2026)

`bash tests/run.sh` legt eine Kopie der Website ohne Bilder/Videos in einem temporären Ordner an, schreibt dort eine **synthetische**
`kontakt-config.php` (kein SMTP-Zugang, kein Telegram-Token, kein KI-Schlüssel) und führt aus:
- `tests/php/unit.php` – Region/Stadt (`anf_stadt`, `anf_zuordnung`), erlaubte Werte für Einstieg und Herkunft, Status-Schlüssel (nur
  Hashwert gespeichert, Ablauf, Link mit `#`), Aufbewahrung (ohne Auftrag nach 6 Monaten weg; Auftrag, Angebotsnummer, Zahlung bleiben;
  unerwartete Projekttabelle → nichts gelöscht; Frist ab letzter Projektänderung), Kalkulationsformel und Mengen in deutscher Schreibweise
  (`inc/kalkulation.php`), Upload-Prüfung (`inc/upload.php`, auch Umgehungen: SVG mit Namensraum-Präfix/Entities/CSS-Escapes, PDF mit
  `#xx`, PHP-Kurztags, ZIP mit abweichenden oder unzulässigen Namen), Berliner Bezirke ohne „Berlin“.
- `tests/preise_gegenproben.py` – absichtlich falsche Preisangaben in Kopien: der Preis-Prüfer muss jede melden (Fehler bzw. mit
  `--kurz` sichtbarer Hinweis).
- `tests/smoke.sh` – `php -S` mit `sendmail_path` auf eine Datei und totem Proxy für ausgehende Verbindungen: `anfrage-log.php`,
  `status.php`, `kontakt.php` (Honigtopf, fremde Herkunft, Anhang mit PHP-Inhalt, Pflichtangaben), keine PHP-Warnungen.
- `tests/browser/verwaltung.js` (nur wenn Playwright installiert ist, sonst übersprungen) – echte Formular-Klicks in der Verwaltung
  mit synthetischem Testpasswort: Rücksprung nach der Anmeldung, Origin-Kopf der eigenen Seite, Zielmarge/Preisentwurf ohne 403.
Läuft nie im Repository selbst (die Tests legen eine SQLite-Datenbank an) und räumt am Ende auf.

`.github/workflows/site-checks.yml` (eigener Commit, Freigabe des Inhabers) führt bei Pull Requests und Pushes dieselben Schritte aus wie
oben: `build_all.py --dry` (muss „0 Dateien würden sich ändern“ melden), `--check`, `check_site.py`, `seo_check.py --kurz`,
`checks/alle.py --kurz`, `php -l` und `node --check` für alle versionierten Dateien, `bash tests/run.sh`. Hinweise der Prüfer erscheinen
als gelbe Warnung, Fehler lassen den Lauf scheitern. Rechte nur `contents: read`, keine Geheimnisse; Aktionen auf den vollen
Commit-Hash festgelegt (Tag als Kommentar). Bei neuen Versionen der Aktionen: `git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>`
(bei annotierten Tags den Eintrag mit `^{}` nehmen) und Hash und Kommentar gemeinsam ändern.

## Server: `inc/schutz.php` (seit 14.12.2026)

Gemeinsame Schutzfunktionen für `kontakt.php`, `anfrage-log.php`, `termin.php`, `status.php`, `bewertung.php` und `/admin/`: Mengenbegrenzung in
Dateien mit `flock`, IP-Adressen nur als HMAC mit geheimem Salz, Herkunftsprüfung (Origin/Referer einer fremden Website → 403; ohne beide Header
erlaubt), Admin-Sitzung (Cookie nur für `/admin/`, HttpOnly, SameSite=Strict, Abmeldung nach 30 Minuten ohne Aktivität, spätestens nach 12 Stunden),
keine Fehlerausgabe an Besucher. Grenzwerte stehen als Konstanten in den jeweiligen Endpunkten. `mail.php` ist nur noch ein Platzhalter („410 Gone“),
der alte Print-Shop-Admin (`admin/login.php`, `admin/dashboard.php`, `config.php`, `api/`) ist stillgelegt.

## KI-Chatbot-Generator (Versuch)

`inc/ki_generator.php`, `ki-generator.php`, `ki-generator.js`, `/admin/ki-check.php`. Einrichtung in `kontakt-config.php` (siehe `kontakt-config.sample.php`): `anthropic_key`, optional `ki_generator_budget`, `ki_generator_model`, `ki_generator_aus`. Ohne Schlüssel bleibt der Abschnitt unsichtbar. Nach dem Eintragen `/admin/ki-check.php` öffnen und den Verbindungstest ausführen.

