/*
 * Anfrage-Assistent (Version 3): in wenigen Klicks zur fertigen Anfrage.
 * Drei Einstiege im selben Assistenten (Schritt 0 „Wie möchten Sie anfragen?“ – nur ohne data-start):
 *   Schnell-Anfrage                  ein Bildschirm: Worum geht es, Ort, Kontakt
 *   Produkt konfigurieren            Leistung → Auswahl → Details → Zeit & Ort → Kontakt (wie bisher)
 *   Großprojekt / mehrere Standorte  Projekt (Leistungen, Standorte, Regionen) → Zeitrahmen & Details → Firma & Kontakt
 * Danach Zusammenfassung und Senden: per WhatsApp (erst speichern über /anfrage-log.php, dann WhatsApp mit Anfragenummer)
 * oder direkt (Formular an /kontakt.php – mit E-Mail-Adresse oder nur mit Telefonnummer, optional mit Foto).
 * Der gewählte Einstieg wird mitgeschickt (Feld „einstieg“) und steht in der Übersicht und in der E-Mail.
 * In der Zusammenfassung (Dezember 2026): freiwillige Frage „Wie sind Sie auf uns aufmerksam geworden?“ (Feld „quelle_kunde“,
 * Werte wie ANF_QUELLEN_KUNDE in inc/anfragen.php; ohne Auswahl wird nichts gesendet). Beim Großprojekt gehen alle gewählten
 * Regionen mit (Feld „regionen“) – sie bestimmen die Region in der Übersicht, nicht die Seite, von der die Anfrage kommt.
 * Mit „auf diesem Gerät merken“ wird zur Anfragenummer auch der persönliche Status-Schlüssel gemerkt (nur im Browser).
 *
 * Einbau:  <div data-assistent></div>
 *   data-start="fensterfolie"     startet mit einer Leistung (Schritt 0 und 1 entfallen)
 *   data-start="schild:1"         startet mit Leistung und Auswahl (Schritt 0 bis 2 entfallen)
 *   data-start="produkt"          startet mit „Produkt konfigurieren“ (Leistung wählen)
 *   data-start="schnell"          startet mit der Schnell-Anfrage
 *   data-start="grossprojekt"     startet mit „Großprojekt / mehrere Standorte“ (auch „projekt“)
 *   data-region="nrw"             NRW-Preise und NRW-Seiten, ohne Berlin-only-Leistungen
 *   data-region="hamburg"         wie NRW (Preise, ohne Berlin-only-Leistungen), aber ohne Links auf NRW-Seiten
 *   data-ort="Bernau"             Ort vorbelegen
 * Von außen öffnen: <a href="#..." data-as-open="schild:0">, data-as-open="grossprojekt" bzw. "schnell",
 *   oder window.MasarAssistent.open('schild', 0[, 'Text für „Kurz beschreiben“'])
 * Preise: nur „ab“-Preise, die so auch auf den Leistungsseiten stehen – netto und daneben brutto
 * (19 %, kaufmännisch auf Cent gerundet wie tools/seo/brutto.py).
 * Zwischenstand bleibt nur in dieser Browser-Sitzung (sessionStorage), es wird nichts ohne Klick verschickt.
 */
(function () {
  var roots = document.querySelectorAll('[data-assistent]');
  if (!roots.length) return;

  var WA = '491785143918', WA_NRW = WA; // seit 23.11.2026 wieder überall die Firmennummer (Inhaber)

  // a: [Auswahl, Seite Berlin, ab-Preis Berlin, Hinweis, Titel, ab-Preis NRW, Einheit, Seite NRW]
  var T = {
    schild: { name: 'Schild & Leuchtreklame', icon: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>', q: 'Was brauchen Sie?', a: [
      ['Firmen- oder Türschild', '/schilder-berlin.html', 45, 'Alu-Dibond, Acryl oder Edelstahl – passend zum Eingang.', 'Firmen- & Türschilder', 59, '', '/schilder-nrw.html'],
      ['Leuchtreklame außen', '/leuchtreklame-berlin.html', 149, 'Leuchtbuchstaben oder Leuchtkasten – Preis nach Größe und Montage.', 'Leuchtreklame', 179, ' / Buchstabe', '/leuchtreklame-nrw.html'],
      ['LED-Neon innen', '/leuchtreklame-berlin.html', 249, 'Schriftzug oder Logo für Wand oder Schaufenster, inkl. Entwurf.', 'LED-Neon-Schriftzug', null, '', '/leuchtreklame-nrw.html'],
      ['Praxis- oder Kanzleischild', '/praxisbeschilderung-berlin.html', null, 'Schild, Türschild und Sichtschutz – auch als Paket.', 'Praxis- & Kanzleischild', null, '', '/schilder-nrw.html']
    ], d: ['Wo soll es hin?', ['Innen', 'Außen an der Fassade', 'Noch unklar']] },
    schaufenster: { name: 'Schaufenster', icon: '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12a2 2 0 0 1-2-2V7"/>', q: 'Was soll aufs Schaufenster?', a: [
      ['Logo & Öffnungszeiten', '/schaufensterbeschriftung-berlin.html', 149, 'Klassische Beschriftung aus Folie – sauber, langlebig, wieder entfernbar.', 'Schaufensterbeschriftung', 179, '', '/schaufensterbeschriftung-nrw.html'],
      ['Vollflächiger Druck', '/schaufensterbeschriftung-berlin.html', null, 'Bedruckte Folie oder Lochfolie – Preis nach Fläche.', 'Bedruckte Schaufensterfolie', null, '', '/schaufensterbeschriftung-nrw.html'],
      ['Sichtschutz mit Logo', '/sichtschutzfolie-berlin.html', 190, 'Milchglas mit ausgespartem Logo oder Muster.', 'Milchglas mit Logo', 229, '', '/fensterfolie-nrw.html'],
      ['Aktion / Eröffnung', '/schaufensterbeschriftung-berlin.html', 190, 'Temporäre Beklebung für Eröffnung, Sale oder Feiertage.', 'Aktions- & Eröffnungsfolie', 229, '', '/schaufensterbeschriftung-nrw.html']
    ], d: ['Wie groß ist die Fläche?', ['1 Scheibe', '2–3 Scheiben', 'Ganze Ladenfront', 'Noch unklar / Maße folgen']] },
    fahrzeug: { name: 'Fahrzeug', icon: '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>', q: 'Was für ein Fahrzeug?', a: [
      ['PKW', '/fahrzeugbeschriftung-berlin.html', 290, 'Beschriftung mit Logo, Leistungen und Kontakt.', 'Fahrzeugbeschriftung PKW', 340, '', '/fahrzeugbeschriftung-nrw.html'],
      ['Transporter', '/fahrzeugbeschriftung-berlin.html', 290, 'Mehr Fläche, mehr Wirkung – Preis nach Umfang.', 'Transporter-Beschriftung', 340, '', '/fahrzeugbeschriftung-nrw.html'],
      ['LKW / Sattelzug', '/lkw-beschriftung-berlin.html', null, 'Fahrerhaus, Kofferaufbau oder Plane – Montage bei Ihnen, Festpreis nach Fotos.', 'LKW-Beschriftung', null, '', '/lkw-beschriftung-nrw.html'],
      ['Vollfolierung', '/fahrzeugbeschriftung-berlin.html', null, 'Komplette Folierung – Preis nach Fahrzeug und Folie.', 'Fahrzeug-Vollfolierung', null, '', '/fahrzeugbeschriftung-nrw.html']
    ], d: ['Wie viele Fahrzeuge?', ['1', '2–5', '6 oder mehr']] },
    fensterfolie: { name: 'Fensterfolie', icon: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 12h18"/><path d="M12 3v18"/>', q: 'Was stört Sie am Fenster?', a: [
      ['Hitze und Sonne', '/sonnenschutzfolie-berlin.html', null, 'Sonnenschutzfolie – wir prüfen vorher Ihr Glas und nennen nach Fotos einen Festpreis.', 'Sonnenschutzfolie', null, '', '/fensterfolie-nrw.html'],
      ['Einblicke von außen', '/sichtschutzfolie-berlin.html', 190, 'Sichtschutz- oder Milchglasfolie – blickdicht, aber hell.', 'Sichtschutzfolie', 229, '', '/fensterfolie-nrw.html'],
      ['Glasbruch / Sicherheit', '/sicherheitsfolie-berlin.html', null, 'Splitterschutz- oder durchwurfhemmende Folie – Preis nach Prüfklasse und Fläche.', 'Sicherheitsfolie', null, '', '/fensterfolie-nrw.html'],
      ['Glastür markieren', '/blog/glastueren-kennzeichnen.html', null, 'Markierung in zwei Höhen – als Streifen oder mit Ihrem Logo.', 'Glasmarkierung', null, '', '/blog/glastueren-kennzeichnen.html'],
      ['Werbung aufs Glas', '/schaufensterbeschriftung-berlin.html', 149, 'Schaufensterbeschriftung mit Logo, Leistungen und Öffnungszeiten.', 'Schaufensterbeschriftung', 179, '', '/schaufensterbeschriftung-nrw.html']
    ], d: ['Wie viele Fenster?', ['1', '2–4', '5–10', 'Mehr als 10', 'Noch unklar']] },
    druck: { name: 'Druck & Banner', icon: '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/><rect x="6" y="14" width="12" height="8" rx="1"/>', q: 'Was soll gedruckt werden?', a: [
      ['Flyer & Visitenkarten', '/print.html', null, 'Druck mit Gestaltung – Preis nach Auflage und Papier.', 'Flyer & Visitenkarten', null, '', '/print.html'],
      ['PVC-Banner', '/pvc-banner-berlin.html', 29, 'Wetterfest, mit oder ohne Ösen, Mesh für Gerüst und Bauzaun.', 'PVC-Banner', 34, ' / m²', '/pvc-banner-nrw.html'],
      ['Aufkleber & Folien', '/foliendruck-berlin.html', 45, 'Klebefolie, Aufkleber und Bodenkleber.', 'Foliendruck & Aufkleber', null, '', '/foliendruck-berlin.html'],
      ['Roll-ups & Messewände', '/messebeschriftung-berlin.html', null, 'Für Messe, Event und Ladenlokal.', 'Roll-ups & Displays', null, '', '/messebeschriftung-berlin.html'],
      ['Express – heute noch', '/express-druck-berlin.html', null, 'Druck und Folie am selben Tag in Berlin.', 'Expressdruck', null, '', null]
    ], d: ['Welche Menge?', ['Einzelstück', 'bis 250 Stück', '250–1.000 Stück', 'mehr als 1.000', 'Noch unklar']] },
    design: { name: 'Logo & Design', icon: '<path d="M15.707 21.293a1 1 0 0 1-1.414 0l-1.586-1.586a1 1 0 0 1 0-1.414l5.586-5.586a1 1 0 0 1 1.414 0l1.586 1.586a1 1 0 0 1 0 1.414z"/><path d="m18 13-1.375-6.874a1 1 0 0 0-.746-.776L3.235 2.028a1 1 0 0 0-1.207 1.207L5.35 15.879a1 1 0 0 0 .776.746L13 18"/><path d="m2.3 2.3 7.286 7.286"/><circle cx="11" cy="11" r="2"/>', q: 'Was soll gestaltet werden?', a: [
      ['Logo', '/grafikdesign-berlin.html', 490, 'Logo-Design mit druckfertigen Dateien.', 'Logo-Design', 490, '', '/grafikdesign-berlin.html'],
      // 790 € = „Logo + Basis-CI“ laut Preistabelle grafikdesign-berlin.html (Corporate-Design-Paket dort ab 1.890 €)
      ['Logo + Basis-CI', '/grafikdesign-berlin.html', 790, 'Logo, Farbwelt, Schriften und ein kurzer Gestaltungsleitfaden (Mini-Guide).', 'Logo + Basis-CI', 790, '', '/grafikdesign-berlin.html'],
      ['Speisekarte / Menütafel', '/digital-signage-berlin.html', null, 'Gedruckt oder digital auf Bildschirmen.', 'Speisekarte & Menütafel', null, '', '/digital-signage-berlin.html'],
      ['Social-Media-Design', '/digital.html', null, 'Posts, Reels und Vorlagen im eigenen Look.', 'Social-Media-Design', null, '', '/digital.html']
    ], d: ['Was gibt es schon?', ['Noch nichts', 'Ein altes Logo', 'Fertiges Logo']] },
    web: { name: 'Website & Social Media', icon: '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>', q: 'Was planen Sie?', a: [
      ['Neue Website', '/webdesign-berlin.html', null, 'Schnell, mobil und gut bei Google – Festpreis nach Umfang.', 'Website', null, '', '/webdesign-nrw.html'],
      ['Website überarbeiten', '/webdesign-berlin.html', null, 'Schneller, barrierearm, besser bei Google.', 'Website-Relaunch', null, '', '/webdesign-nrw.html'],
      ['Online-Shop', '/webdesign-berlin.html', null, 'Shop mit Zahlung und Versand.', 'Online-Shop', null, '', '/webdesign-nrw.html'],
      ['Social Media betreuen', '/digital.html', 490, 'Posts und Reels für Instagram, Facebook und TikTok.', 'Social-Media-Betreuung', 490, ' / Monat', '/digital.html']
    ], d: ['Was gibt es schon?', ['Noch keine Website', 'Eine alte Website', 'Nur Social Media']] },
    messe: { name: 'Messe', icon: '<path d="M3.5 21 14 3"/><path d="M20.5 21 10 3"/><path d="M15.5 21 12 15l-3.5 6"/><path d="M2 21h20"/>', berlin: true, q: 'Was brauchen Sie für die Messe?', a: [
      ['Kompletter Messestand', '/messebau-berlin.html', null, 'Konzept, 3D-Entwurf, Bau sowie Auf- und Abbau.', 'Messebau', null, '', null],
      ['Messewand & Roll-ups', '/messebeschriftung-berlin.html', null, 'Mobile Displays für Messe und Event.', 'Messewand & Roll-ups', null, '', null],
      ['Messegrafik', '/messebeschriftung-berlin.html', null, 'Grafik für einen bestehenden Stand.', 'Messegrafik', null, '', null]
    ], d: ['Wie groß ist der Stand?', ['bis 12 m²', '12–30 m²', 'über 30 m²', 'Noch unklar']] }
  };
  var LOGO = ['Ja, Logo/Daten vorhanden', 'Nein, bitte mitgestalten'];
  var WER = ['Firma', 'Privat'];
  var WANN = ['So schnell wie möglich', 'In den nächsten Wochen', 'Erst mal Preis-Info'];
  var MAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  // „Wie sind Sie auf uns aufmerksam geworden?“ – freiwillig, Schlüssel wie ANF_QUELLEN_KUNDE (inc/anfragen.php)
  var QUELLEN = [['google', 'Google'], ['chatgpt', 'ChatGPT'], ['gemini', 'Google Gemini / KI-Übersicht'], ['perplexity', 'Perplexity'], ['copilot', 'Microsoft Copilot'], ['claude', 'Claude'], ['ki_andere', 'Andere KI'],
    ['social', 'Instagram / Facebook'], ['empfehlung', 'Persönliche Empfehlung'], ['bestandskunde', 'Bestandskunde'], ['sonstiges', 'Sonstiges'], ['keine_angabe', 'Keine Angabe']];
  var TEL_ZEICHEN = /^[0-9+()\/. -]+$/;   // wie telefon_ok() in kontakt.php

  // Einstiege: [Schlüssel, Name, Erklärung, Symbol (Lucide)]
  var PFADE = [
    ['schnell', 'Schnell-Anfrage', 'Nur das Wichtigste auf einem Bildschirm – wir melden uns mit Rückfragen oder einem Vorschlag.', '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>'],
    ['produkt', 'Produkt konfigurieren', 'Schritt für Schritt zu Schild, Folie, Banner und mehr – mit „ab“-Preisen.', '<path d="M21 4h-7"/><path d="M10 4H3"/><path d="M21 12h-9"/><path d="M8 12H3"/><path d="M21 20h-5"/><path d="M12 20H3"/><path d="M14 2v4"/><path d="M8 10v4"/><path d="M16 18v4"/>'],
    ['gross', 'Großprojekt / mehrere Standorte', 'Für Filialen, Eröffnungen und Projekte mit mehreren Standorten oder Leistungen.', '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/>']
  ];
  var EINSTIEG = { schnell: 'Schnell-Anfrage', produkt: 'Produkt konfigurieren', gross: 'Großprojekt / mehrere Standorte' };
  var EINSTIEG_KEY = { schnell: 'schnell', produkt: 'produkt', gross: 'grossprojekt' };   // so in anfrage-log.php erlaubt
  var START = { schnell: 'schnell', produkt: 'produkt', grossprojekt: 'gross', projekt: 'gross' };
  var G_STANDORTE = ['1 Standort', '2–5', '6–20', 'Mehr als 20', 'Noch unklar'];
  var G_ANDERE = 'Andere Region (bitte angeben)';
  var G_REGIONEN = ['Berlin', 'Brandenburg', 'NRW', 'Hamburg', G_ANDERE];
  var G_WANN = ['In den nächsten 4 Wochen', 'In 1–3 Monaten', 'Später oder noch offen'];
  var NOCH_OFFEN = 'Weiß ich noch nicht';
  // Schritte je Einstieg (0 = Einstieg wählen; 6/16/26 = Zusammenfassung)
  var SEQ = { produkt: [1, 2, 3, 4, 5, 6], schnell: [11, 16], gross: [21, 22, 23, 26] };
  var NAMEN = { 1: 'Leistung', 2: 'Auswahl', 3: 'Details', 4: 'Zeit & Ort', 5: 'Kontakt', 11: 'Schnell-Anfrage', 21: 'Projekt', 22: 'Zeitrahmen', 23: 'Kontakt' };
  var ENDE = { 6: 1, 16: 1, 26: 1 };
  var KONTAKT_SCHRITT = { produkt: 5, schnell: 11, gross: 23 };
  // Leistungen mit Fertigung und Montage (Hinweis auf Partnerbetriebe in der Zusammenfassung)
  var MONTAGE = { schild: 1, schaufenster: 1, fahrzeug: 1, fensterfolie: 1, messe: 1 };
  var UNVERBINDLICH = 'Kostenlos und unverbindlich – Ihre Anfrage ist noch kein Auftrag. Ein Vertrag kommt erst zustande, wenn Sie unser Angebot annehmen (<a href="/agb.html" target="_blank" rel="noopener">AGB § 2</a>).';
  var DATENSCHUTZ = 'Wir verarbeiten Ihre Angaben nur zur Bearbeitung Ihrer Anfrage und speichern sie mit einer Anfragenummer (Art. 6 Abs. 1 lit. b DSGVO). Mehr dazu in der <a href="/datenschutz.html" target="_blank" rel="noopener">Datenschutzerklärung</a>.';

  var css = ''
    + '.as{max-width:860px;margin:0 auto;background:#fff;border:1px solid var(--border,#e0eaea);border-radius:16px;padding:1.6rem;box-shadow:0 10px 30px rgba(19,46,80,.07);text-align:left;scroll-margin-top:96px}'
    + '.as-top{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin-bottom:1.1rem;flex-wrap:wrap}'
    + '.as-bar{flex:1;min-width:140px;height:6px;border-radius:3px;background:#e0eaea;overflow:hidden}.as-bar i{display:block;height:100%;background:var(--teal,#58d0bd);transition:width .3s}'
    + '.as-step{font:700 13px Barlow,sans-serif;letter-spacing:1.2px;text-transform:uppercase;color:var(--teal-ink,#177567)}'
    + '.as-chip{display:inline-flex;align-items:center;gap:.4rem;background:#e8f8f5;border:1px solid var(--teal,#58d0bd);color:var(--navy,#132e50);border-radius:999px;padding:.3rem .8rem;font:600 13.5px Barlow,sans-serif;margin:0 0 .9rem}'
    + '.as-q{font:900 clamp(1.4rem,3vw,1.9rem)/1.1 "Barlow Condensed",sans-serif;text-transform:uppercase;color:var(--navy,#132e50);margin:0 0 1.1rem;outline:none}'
    + '.as-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:.7rem}'
    + '.as-opt{display:flex;align-items:center;gap:.7rem;width:100%;text-align:left;background:#f4f7f7;border:2px solid transparent;border-radius:12px;padding:.95rem 1rem;font:600 15.5px/1.3 Barlow,sans-serif;color:var(--navy,#132e50);cursor:pointer;transition:border-color .15s,background .15s,transform .15s;min-height:56px}'
    + '.as-opt:hover{border-color:var(--teal,#58d0bd);background:#e8f8f5;transform:translateY(-1px)}'
    + '.as-opt[aria-pressed="true"]{border-color:var(--teal,#58d0bd);background:#e8f8f5}'
    + '.as-opt[aria-pressed="true"]:after{content:"✓";margin-left:auto;color:var(--teal-ink,#177567);font-weight:800}'
    + '.as-opt svg{width:22px;height:22px;flex-shrink:0;fill:none;stroke:var(--teal-ink,#177567);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}'
    + '.as-opt b{display:block;font-weight:700}.as-opt small{display:block;font-weight:400;font-size:13.5px;line-height:1.4;color:var(--muted,#5a7070);margin-top:3px}'
    + '.as-grid.as-pfade{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}.as-pfade .as-opt{align-items:flex-start;min-height:96px}.as-pfade .as-opt svg{margin-top:2px}'
    + '.as-sub{display:block;font:700 14px Barlow,sans-serif;color:var(--navy,#132e50);margin:1.2rem 0 .55rem}'
    + '.as-sub small{font-weight:400;color:var(--muted,#5a7070)}'
    + '.as-row{display:flex;flex-wrap:wrap;gap:.5rem}.as-row .as-opt{width:auto;min-height:44px;padding:.6rem 1rem}'
    + '.as-in{width:100%;font:16px Barlow,sans-serif;border:1px solid var(--border,#e0eaea);border-radius:8px;padding:12px 14px;margin-top:.2rem;background:#fff;color:#132e50}'
    + '.as-in:focus{outline:2px solid var(--navy,#132e50);outline-offset:1px;box-shadow:0 0 0 4px rgba(88,208,189,.6)}'
    + '.as-in[aria-invalid="true"]{border-color:#b3261e;box-shadow:0 0 0 1px #b3261e}'
    + '.as-row.as-miss .as-opt{border-color:#b3261e;border-style:dashed}'
    + 'textarea.as-in{min-height:90px;resize:vertical}'
    + '.as-two{display:grid;grid-template-columns:1fr 1fr;gap:0 1rem}'
    + '.as-err{color:#b3261e;font-size:13.5px;margin:.4rem 0 0;min-height:1em}'
    + '.as-note{font-size:13.5px;line-height:1.5;color:var(--muted,#5a7070);margin:.5rem 0 0}.as-note a{color:var(--teal-ink,#177567)}'
    + '.as-nav{display:flex;justify-content:space-between;align-items:center;gap:.8rem;margin-top:1.4rem;flex-wrap:wrap}'
    + '.as-back{background:none;border:0;color:var(--muted,#5a7070);font:600 14px Barlow,sans-serif;cursor:pointer;padding:.6rem 0;text-decoration:underline}'
    + 'body.as-sicht #stickyCta{transform:translateY(110%)!important}body.as-sicht a.wa{display:none!important}'
    + '.as-go{background:var(--navy,#132e50);color:#fff;border:0;border-radius:8px;padding:13px 22px;font:700 15px Barlow,sans-serif;cursor:pointer}.as-go[disabled]{opacity:.4;cursor:not-allowed}'
    + '.as-skip{background:none;border:0;color:var(--teal-ink,#177567);font:600 14px Barlow,sans-serif;cursor:pointer;padding:.6rem 0}'
    + '.as-res{border-radius:12px;background:linear-gradient(135deg,#132e50,#0e2340);color:#fff;padding:1.4rem}'
    + '.as-res h3,.as-res h4{font:900 1.6rem/1.05 "Barlow Condensed",sans-serif;text-transform:uppercase;margin:.2rem 0 .5rem;color:#fff}'
    + '.as-res p{color:rgba(255,255,255,.82);line-height:1.6;margin:0 0 .6rem;font-size:15px}'
    + '.as-price{display:inline-block;background:rgba(88,208,189,.16);border:1px solid rgba(88,208,189,.45);color:#58d0bd;font:700 14px Barlow,sans-serif;padding:5px 12px;border-radius:6px;margin:.2rem 0 .8rem}'
    + '.as-res .as-partner{border-left:3px solid #58d0bd;background:rgba(88,208,189,.1);border-radius:0 8px 8px 0;padding:.6rem .8rem;margin:0 0 1rem;font-size:14px;line-height:1.5;color:rgba(255,255,255,.9)}'
    + '.as-res .as-legal{font-size:13px;line-height:1.55;color:rgba(255,255,255,.72);margin:.9rem 0 0}.as-res .as-legal a,.as-res .as-frei a{color:#58d0bd}'
    + '.as-res .as-frei{font-size:14px;line-height:1.5;color:#fff;margin:0 0 .8rem;padding-left:1.6rem;position:relative}.as-res .as-frei:before{content:"✓";position:absolute;left:.2rem;top:0;color:#58d0bd;font-weight:800}'
    + '.as-res .as-hint{font-size:13.5px;color:rgba(255,255,255,.72);margin:.7rem 0 0}.as-brutto{white-space:nowrap}'
    + '.as-quelle{margin:0 0 1rem}.as-quelle label{display:block;font:600 14px/1.4 Barlow,sans-serif;color:#fff;margin:0 0 .4rem}.as-quelle label small{font-weight:400;color:rgba(255,255,255,.72)}'
    + '.as-quelle select{width:100%;max-width:440px;font:16px Barlow,sans-serif;padding:11px 12px;border:0;border-radius:8px;background:#fff;color:#132e50;min-height:44px}'
    + '.as-list{list-style:none;margin:.2rem 0 1rem;padding:0;border-top:1px solid rgba(255,255,255,.12)}'
    + '.as-list li{display:flex;gap:.8rem;align-items:baseline;padding:.55rem 0;border-bottom:1px solid rgba(255,255,255,.12);font-size:14.5px}'
    + '.as-list b{flex:0 0 108px;color:rgba(255,255,255,.6);font-weight:600}.as-list span{flex:1;color:#fff;overflow-wrap:anywhere}'
    + '.as-edit{background:none;border:0;color:#58d0bd;font:600 13.5px Barlow,sans-serif;cursor:pointer;text-decoration:underline;padding:.5rem .4rem;margin:-.5rem -.4rem;min-height:36px}'
    + '.as-send{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin-top:.4rem}'
    + '.as-card{background:rgba(255,255,255,.07);border-radius:10px;padding:1rem;display:flex;flex-direction:column;gap:.6rem}'
    + '.as-card h4,.as-card h5{margin:0;font:700 15px Barlow,sans-serif;color:#fff;text-transform:none;letter-spacing:0}.as-card p{margin:0;font-size:13.5px;color:rgba(255,255,255,.7);line-height:1.5}'
    + '.as-btn{display:inline-flex;align-items:center;justify-content:center;gap:.5rem;border:0;border-radius:8px;padding:13px 18px;font:700 15px Barlow,sans-serif;text-decoration:none;cursor:pointer;width:100%;margin-top:auto}'
    + '.as-wa{background:#25d366;color:#08331a}.as-mail{background:#fff;color:#132e50}.as-mail[disabled]{opacity:.5;cursor:not-allowed}'
    + '.as-btn:hover{filter:brightness(1.05)}'
    + '.as-card label{font-size:13px;color:rgba(255,255,255,.8);display:flex;gap:.5rem;align-items:flex-start;line-height:1.45}.as-card label a,.as-card p a{color:#58d0bd}'
    + '.as-card input[type=file]{font-size:13px;color:rgba(255,255,255,.8);width:100%}'
    + '.as-hint{font-size:13px;color:rgba(255,255,255,.6);margin:.9rem 0 0}.as-more{color:#58d0bd;font-weight:600}'
    + '.as-welcome{display:block;border-radius:10px;padding:.55rem .9rem;line-height:1.45}.as-welcome .as-more{color:var(--teal-ink,#177567)}'
    + '.as-merk{display:flex;gap:.55rem;align-items:flex-start;margin-top:1rem;font-size:13.5px;line-height:1.45;color:var(--muted,#5a7070)}.as-merk input{margin-top:3px;width:18px;height:18px;flex-shrink:0}.as-merk a{color:var(--teal-ink,#177567)}'
    + '@media(max-width:380px){.as-opt{font-size:13px;gap:.45rem;padding:.7rem .55rem}}@media(max-width:440px){.as-grid .as-opt:has(svg){flex-direction:column;align-items:flex-start;justify-content:center;gap:.35rem}.as-grid .as-opt:has(svg):after{position:absolute;top:.5rem;right:.6rem}.as-grid .as-opt{position:relative}.as-grid.as-pfade .as-opt:has(svg){flex-direction:row;gap:.7rem;padding-right:2rem}}.as-ferr{display:block;color:#b3261e;font:600 13.5px/1.4 Barlow,sans-serif;margin:.35rem 0 0}.as-ferr:empty{display:none}@media(max-width:620px){.as{padding:1.1rem}.as-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.as-grid.as-pfade{grid-template-columns:1fr}.as-pfade .as-opt{min-height:0}.as-opt{font-size:14.5px;padding:.8rem .75rem}.as-two,.as-send{grid-template-columns:1fr}.as-list b{flex-basis:88px}.as-nav .as-go{margin-right:64px}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  function ico(d) { return '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + (d.charAt(0) === '<' ? d : '<path d="' + d + '"/>') + '</svg>'; }   // Lucide-Markup oder einzelner Pfad
  function eur(n) { return n.toLocaleString('de-DE', { maximumFractionDigits: 2 }) + ' €'; }
  // Bruttopreis wie tools/seo/brutto.py: netto × 1,19, auf Cent kaufmännisch gerundet, „,00“ entfällt, Tausenderpunkt
  function brutto(n) {
    var c = Math.round(n * 100), g = Math.floor((c * 119 + 50) / 100), e = Math.floor(g / 100), ct = g % 100;
    var ganz = String(e).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return (ct ? ganz + ',' + ('0' + ct).slice(-2) : ganz) + ' €';
  }
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function txt(tag, cls, t) { var e = el(tag, cls); e.textContent = t; return e; }
  function store(k, v) { try { if (v === undefined) return JSON.parse(sessionStorage.getItem(k) || 'null'); sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; } }
  // WhatsApp in neuem Tab öffnen; ohne „noopener“ im dritten Parameter – sonst liefert window.open immer null
  // und die Website würde zusätzlich im aktuellen Tab verlassen. Nur wenn der Browser das Fenster blockiert: im selben Tab.
  function waOeffnen(url) { var w = null; try { w = window.open(url, '_blank'); } catch (e) {} if (w) { try { w.opener = null; } catch (e) {} } else location.href = url; }
  function themaKey(name) { for (var k in T) if (T[k].name === name) return k; return null; }

  // Kunde auf diesem Gerät merken (nur mit Häkchen; localStorage, verlässt das Gerät nicht)
  var KUNDE = 'masar-kunde';
  function kLesen() { try { return JSON.parse(localStorage.getItem(KUNDE) || 'null'); } catch (e) { return null; } }
  function kSchreiben(k) { try { localStorage.setItem(KUNDE, JSON.stringify(k)); } catch (e) {} }
  function kVergessen() { try { localStorage.removeItem(KUNDE); } catch (e) {} }
  function kAnfrage(nr, leistung, t) {
    var k = kLesen(); if (!k || !nr) return;
    var d = new Date(), heute = ('0' + d.getDate()).slice(-2) + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + d.getFullYear();
    var e = { nr: nr, leistung: leistung, datum: heute }; if (t && /^[a-f0-9]{40}$/.test(t)) e.t = t;   // persönlicher Status-Schlüssel
    k.anfragen = [e].concat((k.anfragen || []).filter(function (a) { return a.nr !== nr; })).slice(0, 10);
    kSchreiben(k);
  }

  // Barrierefreiheit (WCAG 2.2): bei „weniger Bewegung“ ohne weiches Scrollen
  var WEICH = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';

  if (window.MasarAssistent) return;
  var api = [];
  window.MasarAssistent = { open: function (thema, wahl, info) { if (api[0]) api[0](thema, wahl, info); } };
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-as-open]'); if (!a || !api[0]) return;
    e.preventDefault(); var v = a.getAttribute('data-as-open').split(':'); api[0](v[0], v[1] != null ? +v[1] : null);
  });

  Array.prototype.forEach.call(roots, function (root, idx) {
    if (root.getAttribute('data-as-ready')) return; root.setAttribute('data-as-ready', '1');
    var region = root.getAttribute('data-region'), hh = region === 'hamburg', nrw = region === 'nrw' || hh;
    var wa = region === 'nrw' ? WA_NRW : WA;
    var sv = (root.getAttribute('data-start') || '').split(':');
    var startPfad = T[sv[0]] ? 'produkt' : (START[sv[0]] || null);
    var key = 'masar-as-' + location.pathname + '-' + idx;
    var t0 = String(Date.now());
    function leer() {
      return { pfad: null, thema: null, wahl: null, detail: null, logo: null, info: '', wer: null, wann: null, ort: root.getAttribute('data-ort') || '', name: '', tel: '', mail: '', firma: '',
        sWas: null, gLeist: [], gStandorte: null, gRegionen: hh ? ['Hamburg'] : region === 'nrw' ? ['NRW'] : [], gAndere: '', gWann: null, gStichtag: '', quelle: '' };
    }
    var gesp = store(key), s = leer();
    if (gesp && typeof gesp === 'object') for (var gk in gesp) if (Object.prototype.hasOwnProperty.call(gesp, gk)) s[gk] = gesp[gk];
    if (!Array.isArray(s.gLeist)) s.gLeist = [];
    if (!Array.isArray(s.gRegionen)) s.gRegionen = [];
    if (typeof s.quelle !== 'string' || !QUELLEN.some(function (q) { return q[0] === s.quelle; })) s.quelle = '';
    if (T[sv[0]]) { s.thema = sv[0]; if (sv[1] != null && T[sv[0]].a[+sv[1]]) s.wahl = +sv[1]; }
    if (startPfad) s.pfad = startPfad;
    else if (!s.pfad && gesp && s.thema) s.pfad = 'produkt';   // Zwischenstand aus der Version ohne Einstiege
    var kunde = kLesen();
    if (kunde && !s.name) { s.name = kunde.name || ''; s.firma = kunde.firma || ''; s.tel = kunde.tel || ''; s.mail = kunde.mail || ''; if (!s.ort) s.ort = kunde.ort || ''; }
    if (s.merken == null) s.merken = !!kunde;
    function merken() {
      if (s.merken) { var k = kLesen() || {}; k.name = s.name.trim(); k.firma = s.firma.trim(); k.tel = s.tel.trim(); k.mail = s.mail.trim(); k.ort = s.ort.trim(); kSchreiben(k); kunde = k; }
      else if (kLesen()) { kVergessen(); kunde = null; }
    }
    // Erster Schritt: mit Leistung (+ Auswahl) wie bisher, mit Einstieg dessen erster Schritt, sonst die Einstiegswahl (0)
    var minStart = T[sv[0]] ? (s.wahl != null ? 3 : 2) : startPfad ? SEQ[startPfad][0] : 0;
    var minStep = minStart;
    var step = minStep;
    if (gesp) {
      if (s.pfad === 'produkt' && s.thema && s.wahl != null) step = Math.max(minStep, 3);
      else if ((s.pfad === 'schnell' || s.pfad === 'gross') && minStep === 0) step = SEQ[s.pfad][0];
    }
    var box = el('div', 'as'); root.appendChild(box);
    document.querySelectorAll('[data-paket]').forEach(function (a) { a.addEventListener('click', function () { var pk = 'Paket „' + a.getAttribute('data-paket') + '“'; if ((s.info || '').indexOf(pk) < 0) { s.info = pk + (s.info ? ' – ' + s.info : ''); store(key, s); } }); });
    if ('IntersectionObserver' in window) { try { new IntersectionObserver(function (es) { document.body.classList.toggle('as-sicht', es[0].isIntersecting); }, { threshold: 0.15 }).observe(root); } catch (e) {} }
    var live = el('p'); live.setAttribute('aria-live', 'polite'); live.style.cssText = 'position:absolute;left:-9999px'; root.appendChild(live);

    function A() { return s.thema != null && s.wahl != null && T[s.thema] ? T[s.thema].a[s.wahl] : null; }
    function price(a) { var p = nrw ? a[5] : a[2]; return p ? 'ab ' + eur(p) + (a[6] || '') + ' netto (' + brutto(p) + ' brutto)' : 'Festpreis nach Fotos oder Aufmaß'; }
    function priceHtml(a) { var t = price(a), i = t.indexOf(' ('); return i < 0 ? t : t.slice(0, i) + ' <span class="as-brutto">' + t.slice(i + 1) + '</span>'; }   // nur Zahlen und feste Wörter
    function page(a) { return hh ? null : nrw ? a[7] : a[1]; }
    function save() { store(key, s); }
    function themen() { return Object.keys(T).filter(function (k) { return !(nrw && T[k].berlin); }); }
    // Reihenfolge der Schritte im gewählten Einstieg (beim Produkt ab dem Startschritt der Seite)
    function seq() { var p = s.pfad || 'produkt', q = SEQ[p]; return p === 'produkt' ? q.filter(function (x) { return x >= Math.max(1, minStep); }) : q; }
    function next() { var q = seq(), i = q.indexOf(step); return i > -1 && i < q.length - 1 ? q[i + 1] : step; }
    function prev() {
      if (step === minStep) return null;
      var q = seq(), i = q.indexOf(step);
      if (i > 0) return q[i - 1];
      return minStep === 0 && step !== 0 ? 0 : null;
    }

    function render(focus) {
      save();
      box.innerHTML = '';
      var top = el('div', 'as-top'), lab, pct;
      if (step === 0) { lab = 'Anfrage starten'; pct = 4; }
      else {
        var q = seq(), i = Math.max(0, q.indexOf(step)), tot = q.length;
        pct = Math.round((i + 1) / tot * 100);
        lab = ENDE[step] ? 'Zusammenfassung' : tot - 1 === 1 ? 'Ein Bildschirm · dann Zusammenfassung' : 'Schritt ' + (i + 1) + ' von ' + (tot - 1) + ' · ' + NAMEN[step];
      }
      top.appendChild(txt('span', 'as-step', lab));
      var bar = el('div', 'as-bar', '<i style="width:' + pct + '%"></i>'); bar.setAttribute('aria-hidden', 'true'); top.appendChild(bar);   // Fortschritt steht als Text daneben
      box.appendChild(top);
      if (s.pfad === 'produkt' && step > 2 && step <= 6 && A()) box.appendChild(txt('div', 'as-chip', T[s.thema].name + ' · ' + A()[0]));
      if (s.pfad === 'gross' && (step === 22 || step === 23) && s.gStandorte) box.appendChild(txt('div', 'as-chip', 'Großprojekt · ' + standortText()));
      if (step === minStep && kunde && kunde.name) {
        box.appendChild(el('div', 'as-chip as-welcome', '👋 Willkommen zurück, ' + kunde.name.split(' ')[0].replace(/[<>&"]/g, '') + '! Ihre Kontaktdaten sind schon eingetragen.'
          + (kunde.anfragen && kunde.anfragen.length ? ' <a href="/status.html" class="as-more">Status Ihrer Anfragen →</a>' : '')));
      }

      if (step === 0) {
        box.appendChild(head('Wie möchten Sie anfragen?'));
        var g0 = el('div', 'as-grid as-pfade');
        PFADE.forEach(function (p) {
          g0.appendChild(opt(ico(p[3]) + '<span><b>' + p[1] + '</b><small>' + p[2] + '</small></span>', s.pfad === p[0], function () { s.pfad = p[0]; go(SEQ[p[0]][0]); }));
        });
        box.appendChild(g0);
        box.appendChild(txt('p', 'as-note', 'Alle drei Wege sind kostenlos und unverbindlich.'));
        nav(false);
      } else if (step === 1) {
        box.appendChild(head('Worum geht es?'));
        var g = el('div', 'as-grid');
        themen().forEach(function (k) {
          g.appendChild(opt(ico(T[k].icon) + '<span>' + T[k].name + '</span>', s.thema === k, function () { if (s.thema !== k) { s.wahl = null; s.detail = null; } s.thema = k; go(2); }));
        });
        box.appendChild(g);
        nav(true);
      } else if (step === 2) {
        var t = T[s.thema];
        box.appendChild(head(t.q));
        var g2 = el('div', 'as-grid');
        t.a.forEach(function (a, i) {
          if (nrw && !a[7]) return;
          g2.appendChild(opt('<span>' + a[0] + '</span>', s.wahl === i, function () { s.wahl = i; go(3); }));
        });
        box.appendChild(g2);
        nav(true);
      } else if (step === 3) {
        var tt = T[s.thema];
        box.appendChild(head('Ein paar Details'));
        box.appendChild(txt('span', 'as-sub', tt.d[0]));
        box.appendChild(row(tt.d[1], 'detail'));
        if (s.thema !== 'design' && s.thema !== 'web') { box.appendChild(txt('span', 'as-sub', 'Gibt es schon ein Logo bzw. Druckdaten?')); box.appendChild(row(LOGO, 'logo')); }
        field('Kurz beschreiben', 'optional', 'info', 'textarea', 'z. B. Maße, Text, Farben, Wunsch – Stichworte reichen.', 500);
        box.appendChild(txt('p', 'as-note', 'Maße und Fotos können Sie auch später nachreichen.'));
        nav(true, function () { return s.detail ? true : box.querySelector('.as-row'); }, 'Weiter →', 'Bitte eine Antwort zu „' + tt.d[0] + '“ wählen.');
      } else if (step === 4) {
        box.appendChild(head('Wann und wo?'));
        box.appendChild(txt('span', 'as-sub', 'Für wen?')); box.appendChild(row(WER, 'wer'));
        box.appendChild(txt('span', 'as-sub', 'Wann?')); box.appendChild(row(WANN, 'wann'));
        field('Ort oder Bezirk', 'optional', 'ort', 'input', ortBeispiel(), 60, 'address-level2');
        nav(true, function () { var r = box.querySelectorAll('.as-row'); return s.wer && s.wann ? true : (!s.wer ? r[0] : r[1]); }, 'Weiter →', function () { return !s.wer && !s.wann ? 'Bitte „Für wen?“ und „Wann?“ wählen.' : !s.wer ? 'Bitte „Für wen?“ wählen.' : 'Bitte „Wann?“ wählen.'; });
      } else if (step === 5) {
        box.appendChild(head('Wie erreichen wir Sie?'));
        kontaktFelder('produkt');
        kontaktNav();
      } else if (step === 11) {
        box.appendChild(head('Schnell-Anfrage'));
        box.appendChild(el('span', 'as-sub', 'Worum geht es? <small>(ein Thema antippen oder kurz beschreiben)</small>'));
        box.appendChild(row(themen().map(function (k) { return T[k].name; }).concat([NOCH_OFFEN]), 'sWas'));
        field('Kurz beschreiben', 'optional', 'info', 'textarea', 'z. B. neues Schild über dem Eingang, etwa 3 m breit – Stichworte reichen.', 500);
        field('Ort oder PLZ', 'optional', 'ort', 'input', ortBeispiel(), 60, 'address-level2');
        box.appendChild(txt('span', 'as-sub', 'Wie erreichen wir Sie?'));
        kontaktFelder('schnell');
        var fehltWas = function () { return !s.sWas && s.info.trim().length < 3; };
        kontaktNav(function () { return fehltWas() ? [box.querySelector('.as-row'), 'Bitte kurz sagen, worum es geht – ein Thema antippen oder ein paar Stichworte schreiben.'] : null; });
      } else if (step === 21) {
        box.appendChild(head('Ihr Projekt'));
        box.appendChild(el('span', 'as-sub', 'Was gehört dazu? <small>(mehrere möglich, optional)</small>'));
        box.appendChild(multi(themen().map(function (k) { return T[k].name; }), 'gLeist'));
        box.appendChild(txt('span', 'as-sub', 'Wie viele Standorte?'));
        box.appendChild(row(G_STANDORTE, 'gStandorte'));
        box.appendChild(el('span', 'as-sub', 'In welchen Regionen? <small>(mehrere möglich)</small>'));
        var andere = el('div');
        box.appendChild(multi(G_REGIONEN, 'gRegionen', function () { andere.hidden = s.gRegionen.indexOf(G_ANDERE) < 0; }));
        box.appendChild(andere);
        field('Welche Region?', 'Pflicht', 'gAndere', 'input', 'z. B. Leipzig oder Sachsen', 80, '', andere);
        andere.appendChild(txt('p', 'as-note', 'Andere Regionen prüfen wir im Einzelfall.'));
        andere.hidden = s.gRegionen.indexOf(G_ANDERE) < 0;
        nav(true, function () {
          var r = box.querySelectorAll('.as-row');
          if (!s.gStandorte) return r[1];
          if (!s.gRegionen.length) return r[2];
          if (s.gRegionen.indexOf(G_ANDERE) > -1 && s.gAndere.trim().length < 2) return box.querySelector('#as-gAndere-' + idx);
          return true;
        }, 'Weiter →', function () { return !s.gStandorte ? 'Bitte „Wie viele Standorte?“ wählen.' : !s.gRegionen.length ? 'Bitte mindestens eine Region wählen.' : 'Bitte die andere Region angeben – wir prüfen sie im Einzelfall.'; });
      } else if (step === 22) {
        box.appendChild(head('Zeitrahmen und Details'));
        box.appendChild(txt('span', 'as-sub', 'Bis wann soll es umgesetzt sein?'));
        box.appendChild(row(G_WANN, 'gWann'));
        field('Fester Termin', 'optional', 'gStichtag', 'input', 'z. B. Eröffnung am 15. März', 60);
        field('Kurz beschreiben', 'optional', 'info', 'textarea', 'z. B. Art der Standorte, gewünschte Werbemittel, vorhandenes Corporate Design …', 1000);
        box.appendChild(el('p', 'as-note', 'Standortlisten, Pläne oder Fotos können Sie nach dem Absenden per E-Mail an <a href="mailto:info@masar-werbeagentur.de">info@masar-werbeagentur.de</a> nachreichen – bitte mit Ihrer Anfragenummer.'));
        nav(true, function () { return s.gWann ? true : box.querySelector('.as-row'); }, 'Weiter →', 'Bitte „Bis wann soll es umgesetzt sein?“ wählen.');
      } else if (step === 23) {
        box.appendChild(head('Wer ist Ihr Ansprechpartner?'));
        kontaktFelder('gross');
        kontaktNav();
      } else {
        result();
      }
      if (focus) { var h = box.querySelector('.as-q, .as-res h3'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); live.textContent = h.textContent; } box.scrollIntoView({ behavior: WEICH, block: 'start' }); }
    }
    function go(n) { step = n; render(true); }
    function head(t) { var h = el('h3', 'as-q'); h.textContent = t; return h; }
    function ortBeispiel() { return hh ? 'z. B. Hamburg-Altona' : nrw ? 'z. B. Essen-Rüttenscheid' : 'z. B. Berlin-Wedding'; }
    function opt(html, on, fn) { var b = el('button', 'as-opt', html); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.addEventListener('click', fn); return b; }
    function gruppe(k) {
      var r = el('div', 'as-row'); r.setAttribute('role', 'group');
      // Gruppe mit ihrer Frage verknüpfen (Screenreader liest „Für wen?, Gruppe“)
      var lab = box.lastElementChild;
      if (lab && lab.classList.contains('as-sub')) { lab.id = lab.id || 'as-l-' + idx + '-' + k; r.setAttribute('aria-labelledby', lab.id); }
      return r;
    }
    function fehlerWeg(r) { r.classList.remove('as-miss'); var e = box.querySelector('.as-err'); if (e) e.textContent = ''; }
    function row(list, k) {   // eine Antwort
      var r = gruppe(k);
      list.forEach(function (v) {
        r.appendChild(opt(v, s[k] === v, function () {
          s[k] = v; save(); fehlerWeg(r);
          Array.prototype.forEach.call(r.children, function (b) { b.setAttribute('aria-pressed', b.textContent === v ? 'true' : 'false'); });
        }));
      });
      return r;
    }
    function multi(list, k, cb) {   // mehrere Antworten (Liste in s[k])
      var r = gruppe(k);
      list.forEach(function (v) {
        var b = opt(v, s[k].indexOf(v) > -1, function () {
          var i = s[k].indexOf(v); if (i > -1) s[k].splice(i, 1); else s[k].push(v);
          b.setAttribute('aria-pressed', i > -1 ? 'false' : 'true'); save(); fehlerWeg(r);
          if (cb) cb();
        });
        r.appendChild(b);
      });
      return r;
    }
    function field(label, hint, k, tag, ph, max, ac, parent, type) {
      var wrap = el('div'); var id = 'as-' + k + '-' + idx;
      var lab = el('label', 'as-sub', label + ' <small>(' + hint + ')</small>'); lab.setAttribute('for', id);
      var inp = el(tag, 'as-in'); inp.id = id; if (tag === 'input') inp.type = type || 'text'; inp.placeholder = ph; inp.maxLength = max; inp.value = s[k] || ''; if (ac) inp.autocomplete = ac;
      if (hint === 'Pflicht') inp.setAttribute('aria-required', 'true');
      if (type === 'email' || type === 'tel') { inp.spellcheck = false; inp.setAttribute('autocapitalize', 'off'); inp.setAttribute('inputmode', type); }
      inp.addEventListener('input', function () {
        s[k] = inp.value.slice(0, max); save();
        if (inp.getAttribute('aria-invalid') === 'true' && gueltig(k)) { inp.removeAttribute('aria-invalid'); var e = box.querySelector('.as-err'); if (e) e.textContent = ''; var fe = inp.nextElementSibling; if (fe && fe.classList.contains('as-ferr')) fe.textContent = ''; }
      });
      // E-Mail beim Verlassen des Feldes prüfen (nicht schon beim Tippen)
      if (type === 'email') inp.addEventListener('blur', function () {
        if (!gueltig(k)) feldFehler(inp, 'Die E-Mail-Adresse scheint unvollständig – bitte im Format name@firma.de eingeben oder das Feld leer lassen.');
      });
      wrap.appendChild(lab); wrap.appendChild(inp); (parent || box).appendChild(wrap);
    }
    function feldFehler(inp, text) {
      var fe = inp.nextElementSibling && inp.nextElementSibling.classList.contains('as-ferr') ? inp.nextElementSibling : null;
      if (!fe) { fe = el('span', 'as-ferr'); fe.id = inp.id + '-fehler'; inp.insertAdjacentElement('afterend', fe); }
      fe.textContent = text; inp.setAttribute('aria-invalid', 'true'); inp.setAttribute('aria-describedby', fe.id);
    }
    function gueltig(k) { return k === 'name' ? s.name.trim().length > 1 : k === 'mail' ? (!s.mail.trim() || MAIL.test(s.mail.trim())) : true; }
    function telOk() { var t = s.tel.trim(), z = t.replace(/\D/g, '').length; return !!t && z >= 6 && z <= 20 && TEL_ZEICHEN.test(t); }
    // Kontaktfelder: Produkt (Name, Firma optional), Schnell (ohne Firma), Großprojekt (Firma und Ansprechpartner Pflicht)
    function kontaktFelder(art) {
      var two = el('div', 'as-two'); box.appendChild(two);
      if (art === 'gross') {
        field('Firma', 'Pflicht', 'firma', 'input', 'Name Ihrer Firma', 80, 'organization', two);
        field('Ansprechpartner', 'Pflicht', 'name', 'input', 'Vor- und Nachname', 80, 'name', two);
      } else {
        field('Name', 'Pflicht', 'name', 'input', 'Vor- und Nachname', 80, 'name', two);
        if (art === 'produkt') field('Firma', 'optional', 'firma', 'input', 'falls gewerblich', 80, 'organization', two);
      }
      field('Telefon / WhatsApp', 'eines von beiden reicht', 'tel', 'input', '+49 …', 40, 'tel', two, 'tel');
      field('E-Mail', 'eines von beiden reicht', 'mail', 'input', 'info@beispiel.de', 100, 'email', two, 'email');
      var mk = el('label', 'as-merk'); var mc = el('input'); mc.type = 'checkbox'; mc.checked = !!s.merken;
      mc.addEventListener('change', function () { s.merken = mc.checked; save(); });
      mk.appendChild(mc); mk.appendChild(el('span', '', 'Meine Kontaktdaten <b>auf diesem Gerät</b> merken – für die nächste Anfrage und den <a href="/status.html" target="_blank" rel="noopener">Anfrage-Status</a>. Jederzeit löschbar, wird nicht an uns übertragen.'));
      box.appendChild(mk);
    }
    function kontaktFehler() {
      var q = function (k) { return box.querySelector('#as-' + k + '-' + idx); };
      var tel = s.tel.trim(), z = tel.replace(/\D/g, '').length;
      if (s.pfad === 'gross' && s.firma.trim().length < 2) return [q('firma'), 'Bitte den Namen Ihrer Firma eintragen.'];
      if (s.name.trim().length < 2) return [q('name'), s.pfad === 'gross' ? 'Bitte Ihre Ansprechpartnerin oder Ihren Ansprechpartner eintragen (Vor- und Nachname).' : 'Bitte Ihren Namen eintragen (Vor- und Nachname).'];
      if (!tel && !s.mail.trim()) return [q('tel'), 'Bitte Telefon/WhatsApp oder E-Mail angeben – eines von beiden reicht, damit wir antworten können.'];
      if (tel && (z < 6 || z > 20)) return [q('tel'), 'Die Telefonnummer scheint unvollständig – bitte vollständig eingeben.'];
      if (tel && !TEL_ZEICHEN.test(tel)) return [q('tel'), 'Bitte im Feld Telefon nur die Nummer eintragen (Ziffern, Leerzeichen, +, /, -). Hinweise wie Uhrzeiten gern in die Beschreibung.'];
      if (s.mail.trim() && !MAIL.test(s.mail.trim())) return [q('mail'), 'Die E-Mail-Adresse scheint unvollständig – bitte im Format name@firma.de eingeben oder das Feld leer lassen.'];
      return null;
    }
    function kontaktNav(vorher) {
      var meldung = '';
      nav(true, function () {
        var f = (vorher && vorher()) || kontaktFehler();
        if (f) { meldung = f[1]; return f[0] || false; }
        merken(); return true;
      }, 'Zur Zusammenfassung →', function () { return meldung; });
    }
    function nav(back, ok, label, msg) {
      var err = el('p', 'as-err'); err.setAttribute('role', 'alert'); err.id = 'as-err-' + idx;
      var n = el('div', 'as-nav');
      var p = back ? prev() : null;
      if (p != null) { var b = el('button', 'as-back', '← Zurück'); b.type = 'button'; b.addEventListener('click', function () { go(p); }); n.appendChild(b); } else n.appendChild(el('span'));
      if (ok) {
        var g = el('button', 'as-go', label); g.type = 'button';
        g.addEventListener('click', function () {
          var r = ok();
          if (r === true) { go(next()); return; }
          err.textContent = typeof msg === 'function' ? msg() : msg;
          // Fehler am Feld bzw. an der Frage zeigen und dorthin springen
          if (r && r.nodeType === 1) {
            if (r.classList.contains('as-row')) { r.classList.add('as-miss'); r.setAttribute('aria-describedby', err.id); r.firstChild.focus(); }
            else {
              // Meldung zusätzlich direkt unter dem Feld (die Sammelmeldung steht weiter unten beim Knopf)
              feldFehler(r, err.textContent); r.focus();
            }
          }
        });
        n.appendChild(g);
      }
      box.appendChild(err); box.appendChild(n);
    }
    function standortText() { var v = s.gStandorte || ''; return v === '1 Standort' ? v : v === 'Noch unklar' ? 'Standorte noch unklar' : v ? v + ' Standorte' : ''; }
    function regionenText() { return s.gRegionen.map(function (r) { return r === G_ANDERE ? 'andere: ' + s.gAndere.trim() : r; }).join(', '); }
    function lines() {
      var a = A(), L = [['Leistung', T[s.thema].name + ' – ' + a[0], 2]];
      L.push([T[s.thema].d[0].replace('?', ''), s.detail, 3]);
      if (s.logo) L.push(['Logo/Daten', s.logo, 3]);
      if (s.info.trim()) L.push(['Beschreibung', s.info.trim(), 3]);
      L.push(['Für', s.wer, 4], ['Zeitrahmen', s.wann, 4]);
      if (s.ort.trim()) L.push(['Ort', s.ort.trim(), 4]);
      L.push(['Name', s.name.trim() + (s.firma.trim() ? ' (' + s.firma.trim() + ')' : ''), 5]);
      if (s.tel.trim()) L.push(['Telefon', s.tel.trim(), 5]);
      if (s.mail.trim()) L.push(['E-Mail', s.mail.trim(), 5]);
      return L;
    }
    // Alles, was Zusammenfassung, WhatsApp-Nachricht und Formular je Einstieg brauchen
    function anfrage() {
      var p = s.pfad || 'produkt', d = { pfad: p, datei: true, montage: false, licht: false, termin: '' }, ks = KONTAKT_SCHRITT[p];
      function kontakt(L, nameTitel) {
        L.push([nameTitel || 'Name', s.name.trim() + (nameTitel ? '' : s.firma.trim() ? ' (' + s.firma.trim() + ')' : ''), ks]);
        if (s.tel.trim()) L.push(['Telefon', s.tel.trim(), ks]);
        if (s.mail.trim()) L.push(['E-Mail', s.mail.trim(), ks]);
        return L;
      }
      if (p === 'schnell') {
        var tk = themaKey(s.sWas), was = s.sWas && s.sWas !== NOCH_OFFEN ? s.sWas : '';
        d.titel = 'Ihre Schnell-Anfrage';
        d.text = 'Wir sehen uns Ihre Angaben an und melden uns – mit Rückfragen, einem Vorschlag oder einem Angebot.';
        d.L = [['Thema', s.sWas || 'noch offen', 11]];
        if (s.info.trim()) d.L.push(['Beschreibung', s.info.trim(), 11]);
        if (s.ort.trim()) d.L.push(['Ort', s.ort.trim(), 11]);
        kontakt(d.L);
        d.leistung = 'Schnell-Anfrage' + (was ? ': ' + was : '');
        d.betreff = d.leistung + (s.ort.trim() ? ' – ' + s.ort.trim() : '') + ' (Assistent)';
        d.details = was; d.wer = ''; d.wann = ''; d.ort = s.ort.trim();
        d.form = { thema: 'Schnell-Anfrage', produkt: was, nachricht: s.info.trim() };
        d.montage = !!(tk && MONTAGE[tk]); d.licht = tk === 'schild';
      } else if (p === 'gross') {
        var lst = s.gLeist.join(', '), keys = s.gLeist.map(themaKey);
        d.titel = 'Ihr Großprojekt';
        d.text = 'Wir melden uns für ein erstes Gespräch und klären Standorte, Leistungen und Zeitplan mit Ihnen.';
        d.L = [['Leistungen', lst || 'noch offen', 21], ['Standorte', s.gStandorte, 21], ['Regionen', regionenText(), 21], ['Zeitrahmen', s.gWann, 22]];
        if (s.gStichtag.trim()) d.L.push(['Fester Termin', s.gStichtag.trim(), 22]);
        if (s.info.trim()) d.L.push(['Beschreibung', s.info.trim(), 22]);
        d.L.push(['Firma', s.firma.trim(), 23]);
        kontakt(d.L, 'Ansprechpartner');
        d.leistung = 'Großprojekt (' + standortText() + ')' + (lst ? ': ' + lst : '');
        d.betreff = 'Großprojekt: ' + standortText() + ' – ' + regionenText() + ' (Assistent)';
        d.details = 'Standorte: ' + s.gStandorte + ' · Regionen: ' + regionenText() + (s.gStichtag.trim() ? ' · Fester Termin: ' + s.gStichtag.trim() : '');
        // Ort für die Zuordnung in der Übersicht: die zuerst gewählte Region (alle Regionen stehen im Feld „regionen“)
        d.wer = 'Firma'; d.wann = s.gWann || ''; d.ort = s.gRegionen.length ? (s.gRegionen[0] === G_ANDERE ? s.gAndere.trim() : s.gRegionen[0]) : '';
        d.form = { thema: 'Großprojekt / mehrere Standorte', produkt: lst, standorte: s.gStandorte || '', regionen: regionenText(), wann: s.gWann || '', stichtag: s.gStichtag.trim(), nachricht: s.info.trim() };
        d.datei = false;   // Standortlisten und Pläne per E-Mail nachreichen (kein Upload-Speicher)
        d.montage = !keys.length || keys.some(function (k) { return MONTAGE[k]; });
        d.licht = !keys.length || keys.indexOf('schild') > -1;
        d.termin = 'Großprojekt';
      } else {
        var a = A();
        d.titel = 'Ihre Anfrage: ' + a[4]; d.text = a[3]; d.preis = priceHtml(a); d.L = lines();
        d.leistung = T[s.thema].name + ' – ' + a[0];
        d.betreff = 'Anfrage: ' + a[4] + (s.ort.trim() ? ' – ' + s.ort.trim() : '') + ' (Assistent)';
        d.details = T[s.thema].d[0] + ' ' + (s.detail || ''); d.wer = s.wer || ''; d.wann = s.wann || ''; d.ort = s.ort.trim();
        d.form = { thema: T[s.thema].name, produkt: a[0], beschreibung: s.detail ? T[s.thema].d[0] + ' ' + s.detail : '', design: s.logo || '', wann: s.wann || '', art: s.wer || '', nachricht: s.info.trim() };
        d.montage = !!MONTAGE[s.thema] && !(s.thema === 'messe' && s.wahl !== 0);
        d.licht = s.thema === 'schild' && (s.wahl === 1 || s.wahl === 2);
        d.seite = page(a); d.mehr = a[4];
      }
      return d;
    }
    function result() {
      var d = anfrage(), L = d.L, p = d.pfad;
      var res = el('div', 'as-res');
      var h = el('h3'); h.textContent = d.titel; res.appendChild(h);   // Überschriftenfolge: Abschnitt h2 → Ergebnis h3 → Karten h4
      res.appendChild(txt('p', '', d.text));
      if (d.preis) res.appendChild(el('span', 'as-price', d.preis));
      // Arbeitsweise (freigegebene Formulierung): Koordination durch uns, Ausführung durch Partnerbetriebe
      if (d.montage) res.appendChild(txt('p', 'as-partner', 'Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. Die Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe' + (d.licht ? ', beleuchtete Anlagen durch eingetragene Fachbetriebe.' : '.')));
      var ul = el('ul', 'as-list');
      L.forEach(function (l) {
        var li = el('li'); li.appendChild(txt('b', '', l[0])); li.appendChild(txt('span', '', l[1]));
        if (l[2] >= minStep) { var e = el('button', 'as-edit', 'ändern'); e.type = 'button'; e.setAttribute('aria-label', l[0] + ' ändern'); e.addEventListener('click', function () { go(l[2]); }); li.appendChild(e); }
        ul.appendChild(li);
      });
      res.appendChild(ul);
      // Freiwillige Frage zur Herkunft – nie Pflicht; ohne Auswahl wird nichts mitgeschickt
      var qw = el('div', 'as-quelle'), qid = 'as-quelle-' + idx;
      var ql = el('label', '', 'Wie sind Sie auf uns aufmerksam geworden? <small>(freiwillig)</small>'); ql.htmlFor = qid; qw.appendChild(ql);
      var qs = el('select'); qs.id = qid; qs.name = 'quelle_kunde';
      var q0 = txt('option', '', 'Bitte wählen (optional)'); q0.value = ''; qs.appendChild(q0);
      QUELLEN.forEach(function (q) { var o = txt('option', '', q[1]); o.value = q[0]; if (s.quelle === q[0]) o.selected = true; qs.appendChild(o); });
      qw.appendChild(qs); res.appendChild(qw);

      var msg = 'Hallo Masar Werbeagentur,\n\nhier meine Anfrage:\n' + L.map(function (l) { return '• ' + l[0] + ': ' + l[1]; }).join('\n') + '\n\nViele Grüße\n' + s.name.trim();
      function waLink(nr) { return 'https://wa.me/' + wa + '?text=' + encodeURIComponent(nr ? msg.replace('hier meine Anfrage:', 'hier meine Anfrage (' + nr + '):') : msg); }
      res.appendChild(el('p', 'as-frei', UNVERBINDLICH));
      var send = el('div', 'as-send');
      // WhatsApp: erst speichern (Anfragenummer), dann WhatsApp mit der Nummer im Text
      var c1 = el('div', 'as-card');
      c1.appendChild(txt('h4', '', 'Per WhatsApp – am schnellsten'));
      c1.appendChild(txt('p', '', 'Die Nachricht ist fertig vorbereitet – Sie schicken sie in WhatsApp selbst ab. Fotos können Sie dort direkt anhängen.'));
      var w = el('a', 'as-btn as-wa', '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>Anfrage per WhatsApp senden');
      w.href = waLink(''); w.target = '_blank'; w.rel = 'noopener noreferrer';
      var gespNr = null;
      w.addEventListener('click', function (ev) {
        if (gespNr !== null) { ev.preventDefault(); waOeffnen(waLink(gespNr)); return; }
        // Anfrage zuerst speichern (Nummer für die Übersicht), dann WhatsApp mit Anfragenummer öffnen
        if (!window.fetch) return;
        ev.preventDefault();
        var fx = window.MasarFertig ? MasarFertig.start({ titel: 'Anfrage wird gesendet' }) : null;
        var payload = { _t: t0, _honey: '', seite: location.pathname, name: s.name.trim(), firma: s.firma.trim(), email: s.mail.trim(), telefon: s.tel.trim(), ort: d.ort,
          leistung: d.leistung, details: d.details, wer: d.wer, wann: d.wann, einstieg: EINSTIEG_KEY[p],
          standorte: p === 'gross' ? (s.gStandorte || '') : '', regionen: p === 'gross' ? regionenText() : '', quelle_kunde: s.quelle || '',
          zusammenfassung: 'Einstieg: ' + EINSTIEG[p] + '\n\n' + msg };
        var fertig = false;
        function open(nr, tk) {
          if (fertig) return; fertig = true;
          if (s.merken && nr) kAnfrage(nr, d.leistung, tk);
          gespNr = nr || ''; w.textContent = 'WhatsApp erneut öffnen' + (nr ? ' (' + nr + ')' : '');
          var url = waLink(nr);
          try { sessionStorage.removeItem(key); } catch (e) {}
          // WhatsApp erst per Klick öffnen (sonst blockiert der Browser das neue Fenster)
          var los = function () { waOeffnen(url); };
          if (fx) fx.done({ nr: nr, titel: 'Danke!', text: nr ? 'Ihre Anfrage ist gespeichert. Jetzt nur noch in WhatsApp auf „Senden“ tippen.' : 'Jetzt nur noch in WhatsApp auf „Senden“ tippen – dann ist Ihre Anfrage bei uns.', knopf: 'WhatsApp öffnen', weiter: los });
          else los();
        }
        setTimeout(function () { open(''); }, 4000);
        fetch('/anfrage-log.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), credentials: 'same-origin' })
          .then(function (r) { return r.ok ? r.json() : { nr: '' }; }).then(function (j) { open(j && j.nr ? j.nr : '', j && j.t ? String(j.t) : ''); }, function () { open(''); });
      });
      c1.appendChild(w); send.appendChild(c1);
      // Direkt senden (Formular an kontakt.php) – mit E-Mail-Adresse oder nur mit Telefonnummer
      var hatMail = MAIL.test(s.mail.trim());
      var c2 = el('form', 'as-card'); c2.action = '/kontakt.php'; c2.method = 'POST'; c2.enctype = 'multipart/form-data';
      c2.appendChild(txt('h4', '', hatMail ? 'Direkt senden – per E-Mail' : 'Direkt senden – wir melden uns'));
      c2.appendChild(txt('p', '', hatMail ? 'Sie bekommen eine Eingangsbestätigung mit Ihrer Anfragenummer per E-Mail.' : 'Ohne E-Mail-Adresse: Wir melden uns telefonisch oder per WhatsApp unter ' + s.tel.trim() + '.'));
      var hid = { _subject: d.betreff, _honey: '', _t: t0, einstieg: EINSTIEG[p], name: s.name.trim(), email: s.mail.trim(), telefon: s.tel.trim(), firma: s.firma.trim(), ort: d.ort };
      Object.keys(d.form).forEach(function (k) { hid[k] = d.form[k]; });
      Object.keys(hid).forEach(function (k) { var i = el('input'); i.type = 'hidden'; i.name = k; i.value = hid[k]; if (k === '_honey') { i.type = 'text'; i.style.display = 'none'; i.tabIndex = -1; i.autocomplete = 'off'; } c2.appendChild(i); });
      // Antwort auf die freiwillige Herkunftsfrage auch im direkten Versand (Feld steht oberhalb, gehört nicht zum Formular)
      var qh = el('input'); qh.type = 'hidden'; qh.name = 'quelle_kunde'; qh.value = s.quelle || ''; c2.appendChild(qh);
      qs.addEventListener('change', function () { s.quelle = qs.value; qh.value = qs.value; save(); });
      if (d.datei) { var fl = el('label', '', 'Foto oder Logo (optional, max. 10 MB)'); var fi = el('input'); fi.type = 'file'; fi.name = 'attachment'; fi.accept = 'image/*,.pdf,.svg,.ai,.eps'; fl.style.flexDirection = 'column'; fl.appendChild(fi); c2.appendChild(fl); }
      else c2.appendChild(txt('p', '', 'Standortlisten und Pläne bitte nach dem Absenden per E-Mail nachreichen.'));
      var mb = el('button', 'as-btn as-mail', 'Anfrage direkt senden'); mb.type = 'submit'; c2.appendChild(mb);
      var me = el('p', 'as-err'); me.style.color = '#ffb4ab'; me.setAttribute('role', 'alert'); c2.appendChild(me);
      c2.addEventListener('submit', function (ev) {
        if (!hatMail && !telOk()) { ev.preventDefault(); me.innerHTML = 'Zum direkten Senden brauchen wir Ihre E-Mail-Adresse oder eine vollständige Telefonnummer – <button type="button" class="as-edit">jetzt eintragen</button>.'; me.querySelector('button').addEventListener('click', function () { go(KONTAKT_SCHRITT[p]); var m = box.querySelector('#as-tel-' + idx); if (m) m.focus(); }); me.querySelector('button').focus(); return; }
        try { sessionStorage.removeItem(key); if (s.merken) sessionStorage.setItem('masar-merken-leistung', d.leistung); } catch (e) {}
      });
      send.appendChild(c2);
      res.appendChild(send);
      res.appendChild(el('p', 'as-legal', DATENSCHUTZ));
      var pg = d.seite;
      res.appendChild(el('p', 'as-hint', 'Antwort in der Regel innerhalb von 24 Stunden. Lieber persönlich sprechen? <a class="as-more" href="/termin.html' + (d.termin ? '?thema=' + encodeURIComponent(d.termin) : '') + '">Kostenlose Beratung buchen →</a>'
        + (pg && pg !== location.pathname ? ' <a class="as-more" href="' + pg + '">Mehr zu ' + d.mehr + ' →</a>' : '')));
      box.appendChild(res);
      // Lange Leistungsnamen (z. B. „Schaufensterbeschriftung“) am Handy kleiner setzen statt über den Rand laufen zu lassen
      var fs = parseFloat(getComputedStyle(h).fontSize), n0 = 0;
      while (h.scrollWidth > h.clientWidth + 1 && fs > 15 && n0++ < 20) { fs *= 0.93; h.style.fontSize = fs + 'px'; }
      var n = el('div', 'as-nav'); var b = el('button', 'as-back', '← Zurück'); b.type = 'button'; var zp = prev(); b.addEventListener('click', function () { go(zp != null ? zp : KONTAKT_SCHRITT[p]); }); n.appendChild(b);
      var r = el('button', 'as-skip', 'Neue Anfrage starten'); r.type = 'button';
      r.addEventListener('click', function () {
        try { sessionStorage.removeItem(key); } catch (e) {}
        var alt = s; s = leer();
        ['name', 'tel', 'mail', 'firma', 'merken', 'quelle'].forEach(function (k) { s[k] = alt[k]; });
        s.pfad = startPfad; if (T[sv[0]]) s.thema = sv[0];
        minStep = T[sv[0]] ? 2 : minStart; go(minStep);
      });
      n.appendChild(r); box.appendChild(n);
    }
    api.push(function (thema, wahl, info) {
      if (typeof info === 'string' && info.trim()) { var tx = info.trim().slice(0, 1000); if ((s.info || '').indexOf(tx) < 0) s.info = (tx + (s.info ? '\n' + s.info : '')).slice(0, 1000); }
      var p = START[thema];
      if (p && p !== 'produkt') { s.pfad = p; minStep = 0; step = SEQ[p][0]; render(true); return; }
      if (p === 'produkt') { s.pfad = 'produkt'; minStep = 0; step = 1; render(true); return; }
      if (!T[thema]) return;
      if (s.thema !== thema || s.wahl !== wahl) { s.detail = null; s.logo = null; }
      s.pfad = 'produkt'; s.thema = thema; s.wahl = (wahl != null && T[thema].a[wahl]) ? wahl : null;
      minStep = 1; step = s.wahl != null ? 3 : 2; render(true);
    });
    render(false);
  });
})();
