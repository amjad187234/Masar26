"""Erzeugt werbeagentur-hamburg.html aus werbeagentur-nrw.html (gleiches Layout, Texte für Hamburg).

Hamburg: Partnerbetriebe vor Ort (keine eigenen Angestellten, keine Adresse/Filiale), NRW-Preise, Leistungen wie NRW
(ohne Foto/Video, Messebau, Express). Genehmigung nach Hamburgischer Bauordnung (HBauO).
Seit 14.12.2026 (Audit Hamburg): echtes Projektfoto im Kopf, Projekt „Store-Eröffnung“ mit Video direkt nach dem Kopf
(Link auf die Projektseite projekt-schaufensterfolie-hamburg.html), Schwerpunkte mit Ankern, Preistabelle aus der
zentralen Preisquelle tools/preise/preisliste.json (Hamburg = NRW), Partner-Hinweis vor dem Kontaktbereich.
Titel und Beschreibung kommen aus tools/seo/snippets.py.

Fehlt ein Text der NRW-Vorlage, bricht das Skript mit einer klaren Meldung ab (nichts wird still übersprungen) –
dann NRW-Vorlage und dieses Skript gemeinsam anpassen. Weicht nur die Anzahl ab, wird alles ersetzt und ein Hinweis gemeldet.
Aufruf: python3 tools/folien/hamburg_page.py
"""
import html, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..')))
sys.path.insert(0, os.path.join(HIER, '..', 'preise'))
sys.path.insert(0, os.path.join(HIER, '..', 'seo'))
import preise as P        # noqa: E402  zentrale Preisquelle
import snippets as SN     # noqa: E402  Titel und Beschreibung

QUELLE = 'werbeagentur-nrw.html'
src = open(os.path.join(ROOT, QUELLE), encoding='utf-8').read()


def fehlt(was):
    raise SystemExit(f'hamburg_page.py: In {QUELLE} fehlt {was}.\n'
                     f'  → Die NRW-Vorlage wurde geändert. {QUELLE} und tools/folien/hamburg_page.py gemeinsam anpassen.')


def ersetze(alt, neu, anzahl=1):
    """alt → neu. Fehlt alt: Abbruch mit Meldung. Andere Anzahl als erwartet: alle ersetzen, Hinweis ausgeben.
    anzahl=None: beliebig oft, aber mindestens einmal."""
    global s
    n = s.count(alt)
    if n == 0:
        fehlt(f'der Text „{alt[:90]}“')
    if anzahl is not None and n != anzahl:
        print(f'Hinweis: {n}× statt {anzahl}× gefunden, alle ersetzt: {alt[:70]}')
    s = s.replace(alt, neu)


def ersetze_re(muster, neu, flags=0, was=''):
    global s
    s, n = re.subn(muster, neu, s, flags=flags)
    if n == 0:
        fehlt(was or f'das Muster „{muster[:80]}“')


def finde(start, ende):
    a = s.find(start)
    if a < 0: fehlt(f'der Abschnittsanfang „{start[:80]}“')
    b = s.find(ende, a + len(start))
    if b < 0: fehlt(f'das Abschnittsende „{ende[:80]}“ (nach „{start[:40]}“)')
    return a, b


def block(start, ende, neu):
    """Ersetzt den Bereich von start (inkl.) bis ende (exkl.)."""
    global s
    a, b = finde(start, ende)
    s = s[:a] + neu + s[b:]


def nimm(start, ende):
    """Schneidet den Bereich von start (inkl.) bis ende (exkl.) heraus und gibt ihn zurück."""
    global s
    a, b = finde(start, ende)
    teil = s[a:b]
    s = s[:a] + s[b:]
    return teil


def vor(anker, neu):
    """Setzt neu direkt vor anker (genau einmal vorhanden)."""
    global s
    n = s.count(anker)
    if n == 0: fehlt(f'der Anker „{anker[:80]}“')
    if n > 1: print(f'Hinweis: Anker {n}× vorhanden, eingesetzt vor dem ersten: {anker[:60]}')
    i = s.index(anker)
    s = s[:i] + neu + s[i:]


def e(t):
    return html.escape(t, quote=True)


# ── Vorlage vorbereiten ──────────────────────────────────────────────────────────────────────────────
# Referenzen-Block der NRW-Seite entfernen – das Hamburger Projekt steht als eigener Abschnitt oben (siehe PROJEKT)
s = re.sub(r'<!-- referenzen:start -->.*?<!-- referenzen:ende -->\n?', '', src, flags=re.S)
# WhatsApp: seit 23.11.2026 überall die Firmennummer (nrw_whatsapp.py) – nur zur Sicherheit, falls die Vorlage sie wieder hat
s = s.replace('wa.me/491782410682', 'wa.me/491785143918')

WA_NRW = 'Hallo%2C%20ich%20habe%20eine%20Anfrage%20f%C3%BCr%20Werbetechnik%20in%20NRW.'
WA_HH = 'Hallo%2C%20ich%20habe%20eine%20Anfrage%20f%C3%BCr%20Werbetechnik%20in%20Hamburg.'
ersetze(WA_NRW, WA_HH, None)

BESCHR = 'Werbeagentur in Hamburg mit Partnerbetrieben vor Ort: Schilder, Leuchtreklame, Fahrzeug- und Schaufensterbeschriftung, Druck, Grafik- und Webdesign.'
ersetze('Werbeagentur in NRW mit Partnerbetrieben vor Ort: Schilder, Leuchtreklame, Fahrzeug- und Schaufensterbeschriftung, Druck, Grafik- und Webdesign.', BESCHR, None)
# Titel und Beschreibung aus tools/seo/snippets.py (dort ist die NRW-Vorlage ebenfalls eingetragen)
HH_T, HH_D = SN.S['werbeagentur-hamburg.html']
ersetze_re(r'<title>.*?</title>', '<title>' + html.escape(HH_T, quote=False) + '</title>', re.S, 'der <title>')
for _n, _a, _w in [('description', 'name', HH_D), ('og:description', 'property', HH_D), ('twitter:description', 'name', HH_D),
                   ('og:title', 'property', HH_T), ('twitter:title', 'name', HH_T)]:
    ersetze_re(rf'(<meta {_a}="{re.escape(_n)}" content=")[^"]*', lambda m, w=_w: m.group(1) + e(w), 0, f'<meta {_a}="{_n}">')
ersetze('https://masar-werbeagentur.de/werbeagentur-nrw.html', 'https://masar-werbeagentur.de/werbeagentur-hamburg.html', None)
ersetze('https://masar-werbeagentur.de/og/werbeagentur-nrw.jpg', 'https://masar-werbeagentur.de/og/werbeagentur-hamburg.jpg', None)
ersetze('content="Werbeagentur NRW – Masar Werbeagentur"', 'content="Werbeagentur Hamburg – Masar Werbeagentur"')

# ── JSON-LD: Einsatzgebiet ───────────────────────────────────────────────────────────────────────────
a, b = finde('"areaServed": [', '],')
b += 2
BEZIRKE = ['Hamburg-Mitte', 'Altona', 'Eimsbüttel', 'Hamburg-Nord', 'Wandsbek', 'Bergedorf', 'Harburg']
area = '"areaServed": [\n    {\n      "@type": "City",\n      "name": "Hamburg"\n    }' + ''.join(
    f',\n    {{\n      "@type": "Place",\n      "name": "{b_}"\n    }}' for b_ in BEZIRKE) + '\n  ],'
s = s[:a] + area + s[b:]
ersetze('"name": "Werbeagentur NRW",\n  "description"', '"name": "Werbeagentur Hamburg",\n  "description"')
ersetze('"name": "Werbeagentur NRW",\n      "item"', '"name": "Werbeagentur Hamburg",\n      "item"')

# ── FAQ (JSON-LD und sichtbar) ───────────────────────────────────────────────────────────────────────
FAQ_ORT_F = 'Wo genau sind Sie in Hamburg tätig?'
FAQ_ORT_A = 'In allen sieben Bezirken: Hamburg-Mitte, Altona, Eimsbüttel, Hamburg-Nord, Wandsbek, Bergedorf und Harburg. Liegt Ihr Standort im Umland, fragen Sie einfach – wir sagen Ihnen ehrlich, wann ein Termin möglich ist.'
FAQ_STO_F = 'Haben Sie einen Standort in Hamburg?'
FAQ_STO_A = 'Unser Firmensitz mit Studio ist in Berlin-Wedding. In Hamburg übernehmen Partnerbetriebe in unserem Auftrag Aufmaß, Montage und Beschriftung vor Ort. Anfragen laufen über dieselbe Nummer, dieselbe E-Mail und dasselbe Formular.'
FAQ_GEN_A = 'Das hängt von Größe, Anbringung und Lage ab. In Hamburg gilt die Hamburgische Bauordnung (HBauO): Werbeanlagen mit einer Ansichtsfläche bis 1 m² brauchen nach Anlage 2 zur HBauO keine Genehmigung, größere in der Regel eine Baugenehmigung. Zusätzlich können Erhaltungsverordnungen und Vorgaben des Bezirks gelten, und Werbeanlagen auf öffentlichem Grund brauchen immer eine Sondernutzungserlaubnis. Kundenstopper auf dem Gehweg sind laut Stadt Hamburg bis auf wenige Ausnahmen grundsätzlich nicht gestattet – die Alternative ist Werbung im Schaufenster. Wir klären das vor dem Angebot und bereiten den Antrag mit Ihnen vor.'
FAQ_NICHT_F = 'Welche Leistungen bieten Sie in Hamburg nicht an?'
FAQ_NICHT_A = 'Foto- und Videoproduktion, Messebau und Express-Druck gibt es nur in Berlin. Für Hamburg übernehmen wir Schilder, Leuchtreklame, Fahrzeug- und Schaufensterbeschriftung, Folien, Banner, Druck, Textildruck, Grafik- und Webdesign.'
_alt = re.findall(r'"text": "(Schwerpunkt sind Düsseldorf.*?)"', s)
if not _alt: fehlt('die FAQ-Antwort „Schwerpunkt sind Düsseldorf …“ (JSON-LD)')
ersetze(_alt[0], FAQ_ORT_A, None)
ersetze('Wo genau sind Sie in NRW tätig?', FAQ_ORT_F, 2)
ersetze('Haben Sie einen Standort in NRW?', FAQ_STO_F, 2)
ersetze('Unser Firmensitz mit Studio ist in Berlin-Wedding. In NRW übernehmen Partnerbetriebe in unserem Auftrag Aufmaß, Montage und Beschriftung vor Ort. Anfragen laufen über dieselbe Nummer, dieselbe E-Mail und dasselbe Formular.', FAQ_STO_A, 2)
gen_alt = 'Das hängt von Größe, Beleuchtung, Anbringung und Lage ab. In NRW sind Werbeanlagen bis 1 m² Ansichtsfläche nach § 62 Abs. 1 Nr. 12 BauO NRW verfahrensfrei; mehrere nebeneinander angebrachte Flächen werden dabei zusammengerechnet. Größere oder auskragende Anlagen brauchen meist eine Genehmigung – und alles, was in den Gehweg ragt, eine Sondernutzungserlaubnis. Wir klären das vor dem Angebot und bereiten den Antrag mit Ihnen vor.'
ersetze(gen_alt, FAQ_GEN_A, 2)
ersetze('Welche Leistungen bieten Sie in NRW nicht an?', FAQ_NICHT_F, 2)
ersetze('Foto- und Videoproduktion, Messebau und Express-Druck gibt es nur in Berlin. Für NRW übernehmen wir Schilder, Leuchtreklame, Fahrzeug- und Schaufensterbeschriftung, Folien, Banner, Druck, Textildruck, Grafik- und Webdesign.', FAQ_NICHT_A, 2)
# Weitere FAQ (07.11.2026): Beratung ohne Büro, Fertigung/Montage
ersetze('Wie läuft die Beratung, wenn Sie in NRW kein Büro haben?', 'Wie läuft die Beratung, wenn Sie in Hamburg kein Büro haben?', 2)
ersetze('Wer fertigt und montiert in NRW?', 'Wer fertigt und montiert in Hamburg?', 2)
ersetze('Aufmaß, Montage und Beschriftung vor Ort übernehmen unsere Partnerbetriebe in NRW.', 'Aufmaß, Montage und Beschriftung vor Ort übernehmen unsere Partnerbetriebe in Hamburg.', 2)

# ── Preise aus der zentralen Quelle (Hamburg = NRW) ──────────────────────────────────────────────────
PL = P.laden()
_fehler = P.pruefen(PL)
if _fehler: raise SystemExit('hamburg_page.py: Preisquelle fehlerhaft: ' + '; '.join(_fehler))
PID = P.nach_id(PL)


def preis(pid, mit_einheit=True):
    """„ab 179 € je Buchstabe netto“ – Format wie auf den übrigen Seiten; brutto.py ergänzt den Bruttopreis."""
    p = PID[pid]
    n = P.netto(p, 'hamburg', PL)
    if not n: raise SystemExit(f'hamburg_page.py: kein Hamburger Preis für „{pid}“ in tools/preise/preisliste.json')
    einh = PL['einheiten'][p['einheit']]['text'] if mit_einheit and p['einheit'] not in ('pauschal', 'banner') else ''
    return ('ab ' if p['preisart'] == 'ab' else '') + f'{P.euro(n)} €' + (f' {einh}' if einh else '') + ' netto'


def name(p):
    return 'Mindestpreis je Banner' if p['einheit'] == 'banner' else p['name']


ZEILEN = [p for p in PL['preise'] if not p.get('gruppe')]   # Textildruck (Gruppe) steht auf der eigenen Seite
TABELLE = ''.join(f'<tr><th scope="row">{e(name(p))}</th><td>{preis(p["id"])}</td></tr>' for p in ZEILEN)

# zusätzliche FAQ (Hamburg-Seite, 14.12.2026) – Aussagen aus der Store-Eröffnungsseite und der Preisquelle
FAQ_NEU_PREIS = ('Was kostet Werbetechnik in Hamburg?',
                 f'In Hamburg gelten dieselben Preise wie in NRW, zum Beispiel Schilder {preis("schilder")}, Firmenschild {preis("firmenschild")}, '
                 f'Schaufensterbeschriftung {preis("schaufensterbeschriftung")} und Leuchtbuchstaben {preis("leuchtbuchstaben")}. '
                 'Die vollständige Liste steht oben unter „Preise in Hamburg“. Den Festpreis für Ihr Projekt nennen wir nach Fotos oder Aufmaß.')
FAQ_NEU_FILIAL = ('Arbeiten Sie auch für Filialisten und Marken mit mehreren Standorten?',
                  'Ja. Ein Layout, ein Angebot, ein Ansprechpartner: Wir stimmen uns mit Visual Merchandising, Store-Team und Zentrale ab und '
                  'planen die Montage je Standort – in Hamburg, Berlin und NRW mit Partnerbetrieben vor Ort. Auf Wunsch steht Ihre Bestell- '
                  'oder Projektnummer auf der Rechnung.')
FAQ_NEU_WEG = ('Können Sie alte Folie und Beschriftung entfernen?',
               'Ja, das organisieren wir und berechnen es nach Aufwand. Folienschrift ist schnell ab; vollflächige Folie, aufgeklebte Platten '
               'oder alte Klebebänder brauchen spezielle Reiniger und mehr Zeit. Ein Foto vorab hilft, den Aufwand richtig einzuschätzen.')


def faq_html(f, a):
    return f'      <div class="faq-item"><button class="faq-q">{e(f)} <span class="faq-ic">+</span></button><div class="faq-a">{e(a)}</div></div>\n'


_nicht = re.search(r'      <div class="faq-item"><button class="faq-q">' + re.escape(FAQ_NICHT_F) + r' <span class="faq-ic">\+</span></button><div class="faq-a">[^<]*</div></div>\n', s)
if not _nicht: fehlt('die sichtbare FAQ „Welche Leistungen bieten Sie in NRW nicht an?“ in der bekannten Form')
s = s[:_nicht.end()] + faq_html(*FAQ_NEU_FILIAL) + faq_html(*FAQ_NEU_WEG) + s[_nicht.end():]
vor('      <div class="faq-item"><button class="faq-q">Was kostet eine Leuchtreklame? <span class="faq-ic">+</span></button>', faq_html(*FAQ_NEU_PREIS))
_ld = [m for m in re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S) if '"FAQPage"' in m.group(2)]
if not _ld: fehlt('der FAQPage-Block im JSON-LD')
_m = _ld[0]
_faq = json.loads(_m.group(2))
_namen = [q['name'] for q in _faq['mainEntity']]
_pos = _namen.index(FAQ_NICHT_F) + 1 if FAQ_NICHT_F in _namen else len(_namen)
_neu = [{'@type': 'Question', 'name': f, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for f, a in (FAQ_NEU_FILIAL, FAQ_NEU_WEG)]
_faq['mainEntity'][_pos:_pos] = _neu
_faq['mainEntity'].append({'@type': 'Question', 'name': FAQ_NEU_PREIS[0], 'acceptedAnswer': {'@type': 'Answer', 'text': FAQ_NEU_PREIS[1]}})
s = s[:_m.start(2)] + '\n' + json.dumps(_faq, ensure_ascii=False, indent=2) + '\n' + s[_m.end(2):]

# ── Termin-Link und Assistent ────────────────────────────────────────────────────────────────────────
ersetze('/termin.html?region=nrw', '/termin.html?region=hamburg', None)
ersetze('data-region="nrw"', 'data-region="hamburg" data-ort="Hamburg"')

# ── Kopf: echtes Projektfoto aus Hamburg (auch mobil sichtbar) ───────────────────────────────────────
ersetze('<div class="hero-badge">✦ Werbeagentur · Nordrhein-Westfalen</div>', '<div class="hero-badge">✦ Werbeagentur · Hamburg</div>')
ersetze('<h1>Werbeagentur<em>für ganz</em>NRW.</h1>',
        '<h1>Werbeagentur<em>für</em>Hamburg.</h1>\n        <p class="hh-claim">Ein Ansprechpartner. Von der Idee bis zur fertigen Werbelösung.</p>')
ersetze('Düsseldorf, Köln, Dortmund, Essen und die Städte dazwischen: Wir planen und koordinieren, unsere Partnerbetriebe in NRW messen bei Ihnen auf und montieren – gefertigt wird in unserer Partnerwerkstatt. Von der Schaufensterfolie bis zur Leuchtreklame, vom einzelnen Transporter bis zur Website.',
        'Von Altona bis Wandsbek, von Eimsbüttel bis Harburg: Wir beraten, gestalten, planen und koordinieren, unsere Partnerbetriebe in Hamburg messen bei Ihnen auf und montieren – gefertigt wird in unserer Partnerwerkstatt. Von der Schaufensterfolie bis zur Leuchtreklame, vom einzelnen Transporter bis zur Website.')
HERO_ALT = 'Schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ auf einer rot folierten Schaufensterscheibe in Hamburg'
block('<div class="hero-logo-frame">', '      </div>\n    </div>\n  </div>\n</section>',
      '<figure class="hh-hero-fig"><img class="hero-shot-hh" src="/opening-soon-hamburg-hero-720.webp" srcset="/opening-soon-hamburg-hero-360.webp 360w, '
      '/opening-soon-hamburg-hero-540.webp 540w, /opening-soon-hamburg-hero-720.webp 720w, /opening-soon-hamburg-hero.webp 1200w" '
      f'sizes="(max-width: 900px) 340px, 400px" alt="{e(HERO_ALT)}" loading="eager" fetchpriority="high" width="1200" height="1500">\n'
      '        <figcaption><a href="#projekt">Projekt in Hamburg: Schaufensterfolie zur Store-Eröffnung ↓</a></figcaption></figure>\n')
_HM = ('<style id="hero-mobile">.hero-shot-hh{display:block;border-radius:16px;box-shadow:0 22px 60px rgba(0,0,0,.4);width:100%;max-width:400px;height:auto;margin:0 auto}'
       '@media(max-width:900px){.hero-visual{display:block!important;margin-top:1.6rem}.hero-shot-hh{max-width:340px;width:100%;margin:0 auto}}</style>\n')
_CSS = ('<style id="hamburg-seite">'
        '.hh-claim{font-family:"Barlow Condensed","Barlow Condensed Fallback",sans-serif;font-weight:800;font-size:clamp(1.15rem,2.2vw,1.45rem);line-height:1.25;color:#58d0bd;margin:-.4rem 0 1rem;letter-spacing:.3px}'
        '.hh-hero-fig{margin:0 auto;max-width:400px}.hh-hero-fig figcaption{text-align:center;margin-top:.8rem;font-size:14px}'
        '.hh-hero-fig figcaption a{color:#58d0bd;font-weight:700;text-decoration:none}'
        '.hh-pj{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:1.2rem;align-items:start;max-width:900px;margin:0 auto}'
        '.hh-pj figure{margin:0;background:#fff;border:1px solid var(--border);border-radius:12px;overflow:hidden}'
        '.hh-pj img,.hh-pj video{display:block;width:100%;height:auto}.hh-pj video{aspect-ratio:9/16;object-fit:cover;background:#132e50}'
        '.hh-pj figcaption{padding:.65rem .85rem;font-size:13.5px;line-height:1.45;color:var(--muted)}'
        '.hh-links{display:flex;gap:.8rem;flex-wrap:wrap;justify-content:center;margin-top:1.6rem}'
        '.hh-sp{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.1rem}'
        '.hh-sp article{background:#fff;border:1px solid var(--border);border-top:3px solid var(--teal);border-radius:12px;padding:1.3rem 1.4rem;scroll-margin-top:90px}'
        '.hh-sp h3{font-size:1.1rem;color:var(--navy);margin:0 0 .5rem;line-height:1.3}.hh-sp p{font-size:15px;line-height:1.65;color:var(--muted);margin:0 0 .7rem}'
        '.hh-sp a{color:var(--teal-ink);font-weight:700;font-size:14.5px;display:inline-block;padding:4px 0}'   # Zielgröße ≥ 24 px (WCAG 2.5.8), auch bei zwei Links untereinander
        '.hh-pt-wrap{max-width:760px;margin:0 auto;background:#fff;border:1px solid var(--border);border-radius:12px;overflow:hidden}'
        '.hh-pt{width:100%;border-collapse:collapse;font-size:15px}.hh-pt th,.hh-pt td{padding:.65rem 1rem;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}'
        '.hh-pt thead th{background:var(--navy);color:#fff;font-size:13px;letter-spacing:1px;text-transform:uppercase}'
        '.hh-pt tbody th{font-weight:600;color:var(--navy)}.hh-pt td{text-align:right;white-space:nowrap;color:var(--navy);font-weight:600}'
        '.hh-pt tbody tr:last-child th,.hh-pt tbody tr:last-child td{border-bottom:0}.hh-pt td .brutto{font-weight:600;color:var(--navy)}'
        '.hh-pt-note{max-width:760px;margin:1rem auto 1.4rem;font-size:14.5px;line-height:1.7;color:var(--muted);text-align:center}.hh-pt-note a{color:var(--teal-ink);font-weight:700}'
        '@media(max-width:900px){.hh-sp{grid-template-columns:repeat(2,minmax(0,1fr))}}'
        # Handy: Werbetechnik-Karten zum Wischen (wie Druck), Bezirke zweispaltig – kürzere Seite (Audit H-12)
        '@media(max-width:640px){.svc-grid-3.hh-swipe{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;padding:4px 2px 14px;scrollbar-width:none;-webkit-overflow-scrolling:touch}'
        '.svc-grid-3.hh-swipe::-webkit-scrollbar{display:none}.svc-grid-3.hh-swipe>.svc-card{flex:0 0 86%;scroll-snap-align:center;width:auto!important;opacity:1!important;transform:none!important}'
        '.why-grid.hh-bez{grid-template-columns:1fr 1fr!important;gap:.7rem}.hh-bez .why-card{padding:1rem}.hh-bez .why-icon{display:none}}'
        '@media(max-width:600px){.hh-pj,.hh-sp{grid-template-columns:1fr}.hh-pj-v{max-width:250px;width:100%;margin:0 auto!important}'
        '.hh-pt th,.hh-pt td{padding:.6rem .75rem;font-size:14.5px}.hh-pt td{white-space:normal}}'
        '</style>\n')
# vor den Kopf-Blöcken der Nachbearbeitung (schnell/a11y/umbruch) einsetzen, damit die Reihenfolge stabil bleibt
vor('<!-- schnell:start -->' if '<!-- schnell:start -->' in s else '</head>', _HM + _CSS)

# Laufband
ersetze('<span class="hi">Werbeagentur NRW</span>', '<span class="hi">Werbeagentur Hamburg</span>', 2)

# ── Projekt in Hamburg (direkt nach dem Kopf) ────────────────────────────────────────────────────────
PROJEKT_URL = '/projekt-schaufensterfolie-hamburg.html'
PROJEKT = f'''<!-- PROJEKT HAMBURG -->
<section class="section" id="projekt" aria-labelledby="projekt-heading" style="padding:3.5rem 0">
  <div class="container">
    <div class="sec-head center reveal" style="margin-bottom:2rem">
      <span class="eyebrow">Aus unserer Arbeit in Hamburg</span>
      <h2 class="sec-title" id="projekt-heading">Schaufensterfolie zur <em>Store-Eröffnung</em></h2>
      <p class="sec-sub">Vor der Eröffnung des Stores von Oscar Jacobson in Hamburg wurde die komplette Front foliert: rote, lichtdurchlässige Folie von innen auf allen Scheiben, Logo, „Opening Soon“ und Webadresse als Folienplott von außen. Abends leuchtet der ganze Laden in Rot.</p>
    </div>
    <div class="hh-pj">
      <figure class="hh-pj-v"><video controls muted playsinline preload="none" poster="/videos/folienplott-store-hamburg.webp" width="720" height="1280" aria-label="Video: Die Übertragungsfolie wird vom Schriftzug „Opening Soon“ abgezogen"><source src="/videos/folienplott-store-hamburg.mp4" type="video/mp4"></video><figcaption>Video, 14 Sekunden: Die Übertragungsfolie wird abgezogen, die Schrift bleibt auf dem Glas.</figcaption></figure>
      <figure><a href="{PROJEKT_URL}"><img src="/referenzen/schaufensterfolie-store-hamburg-01-720.webp" srcset="/referenzen/schaufensterfolie-store-hamburg-01-720.webp 720w, /referenzen/schaufensterfolie-store-hamburg-01.webp 1600w" sizes="(max-width: 600px) calc(100vw - 48px), 620px" width="720" height="540" alt="Rot leuchtende Schaufensterfront bei Nacht: schwarzes Logo „Oscar Jacobson“ und „Opening Soon“ auf beiden Fenstern, Symbol auf der Tür" loading="lazy"></a><figcaption>Die fertige Front am Abend: rote Fläche, Logo und „Opening Soon“ auf beiden Fenstern.</figcaption></figure>
    </div>
    <div class="hh-links reveal">
      <a href="{PROJEKT_URL}" class="btn btn-navy">Zum Projekt: Ablauf, Fotos, Video →</a>
      <a href="#kontakt" class="btn btn-teal" data-as-open="schaufenster:3" data-betreff="Store-Eröffnung in Hamburg">Ähnliches Projekt anfragen</a>
    </div>
  </div>
</section>

'''
vor('<!-- QUICK NAV -->', PROJEKT)

# ── Abschnitt „Was wir machen“ ───────────────────────────────────────────────────────────────────────
ersetze('<span class="eyebrow">Was wir in NRW machen</span>', '<span class="eyebrow">Was wir in Hamburg machen</span>')
ersetze('mit Partnerbetrieben, die in NRW unterwegs sind.', 'mit Partnerbetrieben, die in Hamburg unterwegs sind.')
# Aufmaß ehrlich und passend zur FAQ („Fotos und ungefähre Maße“) – keine eigenen Leute vor Ort behaupten
ersetze('Aufmaß, Montage und Beschriftung übernehmen unsere Partnerbetriebe in NRW. Sie müssen nichts selbst anbringen: Für das Angebot genügen Fotos und ungefähre Maße, das genaue Aufmaß nehmen unsere Partnerbetriebe vor Ort, wo es nötig ist.',
        'Aufmaß, Montage und Beschriftung übernehmen unsere Partnerbetriebe in Hamburg. Sie müssen nichts selbst anbringen: Für das Angebot genügen Fotos und ungefähre Maße, das genaue Aufmaß nehmen unsere Partnerbetriebe vor Ort, wo es nötig ist.')
ersetze('<div class="why-title">Landesbauordnung NRW im Blick</div><div class="why-desc">In NRW gelten andere Schwellen als in Berlin. Ob Ihr Schild genehmigungsfrei ist, ob der Bebauungsplan etwas vorschreibt oder ob ein Nasenschild eine Sondernutzungserlaubnis braucht, klären wir, bevor Sie ein Angebot unterschreiben.</div>',
        '<div class="why-title">Hamburgische Bauordnung im Blick</div><div class="why-desc">In Hamburg gelten die Hamburgische Bauordnung und die Vorgaben der Bezirke. Ob Ihr Schild genehmigungsfrei ist, ob eine Erhaltungsverordnung gilt oder ob ein Ausleger eine Sondernutzungserlaubnis braucht, klären wir, bevor Sie ein Angebot unterschreiben.</div>')
ersetze('Messebau bieten wir nur in Berlin an, Foto und Video ebenfalls. Für NRW konzentrieren wir uns',
        'Messebau bieten wir nur in Berlin an, Foto und Video ebenfalls. In Hamburg konzentrieren wir uns')

# ── Schwerpunkte in Hamburg (Anker für Suche und Navigation innerhalb der Seite) ─────────────────────
POSITIONIERUNG = ('Masar Werbeagentur begleitet Unternehmen von der ersten Idee bis zur fertigen Werbelösung. '
                  'Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. '
                  'Die Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe.')
SP = [
    ('schaufenster', 'Schaufensterbeschriftung und Schaufensterfolierung',
     'Folienschrift mit Logo und Öffnungszeiten, Milchglas und Sichtschutz, Lochfolie oder vollflächige Farbfolie. Wir gestalten nach Ihren Maßen und Fotos, Partnerbetriebe in Hamburg bringen die Folie an.',
     (PROJEKT_URL, 'Projekt aus Hamburg ansehen →')),
    ('filialisten', 'Store-Eröffnungen und Filialisten',
     '„Opening Soon“ auf der ganzen Front, Abstimmung mit Visual Merchandising, Store-Team und Zentrale, Rechnung mit Ihrer Bestell- oder Projektnummer – ein Layout, ein Angebot, ein Ansprechpartner.',
     ('/schaufensterfolie-store-eroeffnung.html', 'Schaufensterfolie zur Store-Eröffnung →')),
    ('leuchtreklame', 'Leuchtreklame',
     'Leuchtbuchstaben, Leuchtkästen und Ausleger: Wir gestalten, planen und unterstützen bei der Vorbereitung der Genehmigung. Gebaut, montiert und angeschlossen wird die Anlage von eingetragenen Fachbetrieben.',
     ('/genehmigungs-check.html', 'Genehmigungs-Check starten →')),
    ('fahrzeuge', 'Fahrzeugbeschriftung',
     'Firmenwagen und Transporter mit Logo, Leistungen und Kontakt – Teilbeschriftung oder Vollbeschriftung nach Angebot. Gestaltet wird in unserem Studio, angebracht von Partnerbetrieben.',
     ('#werbetechnik', 'Leistungen im Überblick ↓')),
    ('werbemontage', 'Werbemontage, von uns koordiniert',
     'Schilder, Folien und Buchstaben bringen Partnerbetriebe vor Ort an. Termin, Material und Abnahme stimmen wir mit Ihnen ab – Sie haben einen Ansprechpartner und eine Rechnung.',
     ('#preise', 'Preise in Hamburg ↓')),
    ('folienentfernung', 'Alte Beschriftung entfernen',
     'Folienschrift, vollflächige Folie oder Klebereste des Vormieters: Das Entfernen organisieren wir und berechnen es nach Aufwand. Ein Foto vorab hilft bei der Einschätzung.',
     ('#kontakt', 'Fotos schicken und anfragen →')),
]
# zweiter Link je Schwerpunkt (14.12.2026: B2B-Seite für Projekte mit mehreren Standorten)
SP_ZUSATZ = {'filialisten': ('/werbeprojekte-filialisten.html', 'Mehrere Standorte: Werbeprojekte für Filialisten und Marken →')}
SCHWERPUNKTE = ('<!-- SCHWERPUNKTE HAMBURG -->\n<section class="section bg-off" id="schwerpunkte" aria-labelledby="schwerpunkte-heading" style="padding:3.5rem 0">\n'
                '  <div class="container">\n    <div class="sec-head center reveal" style="margin-bottom:2rem">\n'
                '      <span class="eyebrow">Schwerpunkte in Hamburg</span>\n'
                '      <h2 class="sec-title" id="schwerpunkte-heading">Werbetechnik in Hamburg, <em>von uns koordiniert</em></h2>\n'
                f'      <p class="sec-sub">{POSITIONIERUNG} In Hamburg arbeiten wir mit Partnerbetrieben vor Ort; eine Niederlassung haben wir dort nicht.</p>\n'
                '    </div>\n    <div class="hh-sp">\n'
                + ''.join(f'      <article id="{i}"><h3>{e(t)}</h3><p>{e(x)}</p><a href="{h}"{" data-betreff=" + chr(34) + "Folie entfernen in Hamburg" + chr(34) if i == "folienentfernung" else ""}>{e(lt)}</a>'
                          + (f'<br><a href="{SP_ZUSATZ[i][0]}">{e(SP_ZUSATZ[i][1])}</a>' if i in SP_ZUSATZ else '') + '</article>\n'
                          for i, t, x, (h, lt) in SP)
                + '    </div>\n  </div>\n</section>\n\n')
vor('<!-- WERBETECHNIK -->', SCHWERPUNKTE)
# Partner-Hinweis („Wer was ausführt“) direkt unter die Schwerpunkte – vor das Kontaktformular (Audit H-07).
# partner_hinweis.py erneuert den Kasten an dieser Stelle.
_box = re.search(r'<!-- partner-hinweis(?: v\d+)? -->\n<div class="partner-hinweis"[^>]*><p[^>]*>.*?</p></div>\n', s, re.S)
if _box:
    box = _box.group(0); s = s[:_box.start()] + s[_box.end():]
    vor('<!-- WERBETECHNIK -->', box + '\n')
else:
    print('Hinweis: Partner-Hinweis der NRW-Vorlage nicht gefunden – partner_hinweis.py setzt ihn neu')

# ── Leistungskarten: keine NRW-Unterseiten verlinken ─────────────────────────────────────────────────
for alt, thema in [('/leuchtreklame-nrw.html" class="svc-link">Leuchtreklame in NRW →', 'Leuchtreklame in Hamburg'),
                   ('/fahrzeugbeschriftung-nrw.html" class="svc-link">Fahrzeugbeschriftung in NRW →', 'Fahrzeugbeschriftung in Hamburg'),
                   ('/schilder-nrw.html" class="svc-link">Schilder in NRW →', 'Schilder in Hamburg'),
                   ('/schaufensterbeschriftung-nrw.html" class="svc-link">Schaufenster in NRW →', 'Schaufenster in Hamburg'),
                   ('/pvc-banner-nrw.html" class="svc-link">PVC-Banner in NRW →', 'PVC-Banner in Hamburg')]:
    ersetze('<a href="' + alt + '</a>', f'<a href="#kontakt" class="svc-link" data-betreff="{thema}">Angebot anfragen →</a>')
ersetze('Mobile Werbung, die täglich tausende Menschen erreicht.', 'Mobile Werbung, die bei jeder Fahrt durch die Stadt mitwirbt.')
ersetze(' in NRW">', ' in Hamburg">', None)
s = re.sub(r'alt="([^"]*?) NRW([ "–])', r'alt="\1 Hamburg\2', s)
ersetze('für Betriebe in NRW – Aufmaß und Montage vor Ort.', 'für Betriebe in Hamburg – Aufmaß und Montage vor Ort.')
ersetze('Aufmaß und Montage übernehmen unsere Partnerbetriebe in NRW – Firmensitz und Studio sind in Berlin-Wedding.', 'Aufmaß und Montage übernehmen unsere Partnerbetriebe in Hamburg – Firmensitz und Studio sind in Berlin-Wedding.')
ersetze('für Unternehmen in NRW – Design immer inklusive.', 'für Unternehmen in Hamburg – Design immer inklusive.')
ersetze('<p style="margin-top:.9rem;font-size:14.5px;"><a href="/webdesign-nrw.html" style="color:var(--teal-ink);font-weight:700;">Mehr zu Webdesign in NRW →</a></p>', '')

# Werbetechnik-Karten: auf dem Handy zum Wischen
_w = s.find('<section class="section" id="werbetechnik">')
if _w < 0: fehlt('der Abschnitt id="werbetechnik"')
_g = s.find('<div class="svc-grid-3">', _w)
_k = s.find('    <div style="text-align:center;margin-top:2rem;" class="reveal">', _g)
if _g < 0 or _k < 0 or _k > s.find('</section>', _w): fehlt('das Kartenraster im Abschnitt Werbetechnik')
s = s[:_g] + '<div class="svc-grid-3 hh-swipe">' + s[_g + len('<div class="svc-grid-3">'):_k] + '    <p class="swipe-hint" aria-hidden="true">← Wischen für alle Leistungen →</p>\n' + s[_k:]

# ── Preise in Hamburg (statt „Was kostet Ihr Projekt?“ ohne Preise) – direkt nach der Werbetechnik ───
nimm('<!-- PRICE ESTIMATOR — Fahrzeugbeschriftung -->', '<section class="section">\n  <div class="container">\n    <div class="sec-head center reveal">\n      <span class="eyebrow">Passend dazu</span>')
PREISE = f'''<!-- PREISE HAMBURG -->
<section class="section bg-off" id="rechner" aria-labelledby="preise-heading">
  <div class="container">
    <div class="sec-head center reveal" id="preise" style="margin-bottom:2rem;scroll-margin-top:90px">
      <span class="eyebrow">Preise</span>
      <h2 class="sec-title" id="preise-heading">Preise in <em>Hamburg</em></h2>
      <p class="sec-sub">Startpreise netto zzgl. {PL["mwst_prozent"]} % MwSt. In Hamburg gelten dieselben Preise wie in NRW. Den Festpreis für Ihr Projekt erhalten Sie nach Fotos oder Aufmaß – in der Regel innerhalb von 24 Stunden.</p>
    </div>
    <div class="hh-pt-wrap reveal"><table class="hh-pt" aria-labelledby="preise-heading"><thead><tr><th scope="col">Leistung</th><th scope="col" style="text-align:right">Preis</th></tr></thead><tbody>{TABELLE}</tbody></table></div>
    <p class="hh-pt-note">Alte Beschriftung oder Folie entfernen: nach Aufwand, Preis auf Anfrage nach Fotos. Textildruck mit Versand: <a href="/textildruck-berlin.html">Preise und Mindestmenge</a>. Stand der Preise: {P.stand_text(PL)}.</p>
    <div style="text-align:center;">
      <a href="#kontakt" class="btn btn-teal" data-betreff="Angebot in Hamburg">Festpreis-Angebot anfragen</a>
    </div>
  </div>
</section>

'''
vor('<!-- DRUCK & PRINT -->', PREISE)

# ── Genehmigung Hamburg ──────────────────────────────────────────────────────────────────────────────
block('<section class="section bg-off">\n  <div class="container">\n    <div class="sec-head center reveal">\n      <span class="eyebrow">Genehmigung</span>',
      '<section class="section">\n  <div class="container">\n    <div class="sec-head center reveal">\n      <span class="eyebrow">Einsatzgebiet</span>',
      '''<section class="section bg-off">
  <div class="container">
    <div class="sec-head center reveal">
      <span class="eyebrow">Genehmigung</span>
      <h2 class="sec-title">Was die <em>Hamburgische Bauordnung</em> sagt</h2>
      <p class="sec-sub">In Hamburg gilt die Hamburgische Bauordnung (HBauO), nicht die Berliner Bauordnung. Die wichtigsten Punkte für Schilder und Leuchtreklame:</p>
    </div>
    <div class="prozess-grid">
      <div class="prozess-step reveal">
        <div class="prozess-num">1</div>
        <div class="prozess-title">Bis 1 m² ohne Genehmigung</div>
        <div class="prozess-desc">Werbeanlagen mit einer Ansichtsfläche bis 1 m² brauchen nach Anlage 2 zur Hamburgischen Bauordnung keine Baugenehmigung. Für ein kleines Schild am Eingang ist das oft der einfachste Weg.</div>
      </div>
      <div class="prozess-step reveal">
        <div class="prozess-num">2</div>
        <div class="prozess-title">Größer: meist Baugenehmigung</div>
        <div class="prozess-desc">Größere Werbeanlagen auf privaten Grundstücken brauchen in der Regel eine Baugenehmigung. Zeichnung, Maße und technische Angaben für den Antrag bereiten wir mit Ihnen vor.</div>
      </div>
      <div class="prozess-step reveal">
        <div class="prozess-num">3</div>
        <div class="prozess-title">Bezirk und Erhaltungsgebiet</div>
        <div class="prozess-desc">In manchen Straßen gelten städtebauliche Erhaltungsverordnungen oder Vorgaben des Bezirks, die strenger sind als die Bauordnung. Ob das bei Ihnen der Fall ist, prüfen wir vor dem Angebot.</div>
      </div>
      <div class="prozess-step reveal">
        <div class="prozess-num">4</div>
        <div class="prozess-title">Genehmigungsfrei heißt nicht regelfrei</div>
        <div class="prozess-desc">Auch ohne Genehmigung muss jede Werbeanlage die Anforderungen der Bauordnung erfüllen (§ 13 HBauO). Werbeanlagen auf öffentlichem Grund – etwa ein Ausleger über dem Gehweg – brauchen immer eine Sondernutzungserlaubnis.</div>
      </div>
    </div>
    <div class="reveal" style="max-width:760px;margin:2rem auto 0;font-size:15px;line-height:1.75;color:var(--muted);text-align:center;"><p>Zuständig ist das Bezirksamt, in dessen Bezirk Ihr Standort liegt. Diese Übersicht ersetzt keine Prüfung im Einzelfall – die übernehmen wir vor dem Angebot. Mehr dazu im <a href="/blog/werbeanlage-hamburg.html" style="color:var(--teal-ink);font-weight:700">Ratgeber Werbeanlage in Hamburg</a> und im kostenlosen <a href="/genehmigungs-check.html" style="color:var(--teal-ink);font-weight:700">Genehmigungs-Check</a>.</p></div>
  </div>
</section>

''')

# ── Einsatzgebiet: sieben Bezirke statt NRW-Städte ───────────────────────────────────────────────────
PIN = '<div class="why-icon"><svg class="i-svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/></svg></div>'
BEZ = [('Hamburg-Mitte', 'Altstadt, Neustadt, St. Pauli, St. Georg, HafenCity und Hamm.'),
       ('Altona', 'Altona-Altstadt, Ottensen, Bahrenfeld, Blankenese und Lurup.'),
       ('Eimsbüttel', 'Eimsbüttel, Rotherbaum, Harvestehude, Stellingen und Niendorf.'),
       ('Hamburg-Nord', 'Eppendorf, Winterhude, Barmbek, Uhlenhorst und Fuhlsbüttel.'),
       ('Wandsbek', 'Wandsbek, Bramfeld, Rahlstedt, Volksdorf und Poppenbüttel.'),
       ('Bergedorf', 'Bergedorf, Lohbrügge und die Vier- und Marschlande.'),
       ('Harburg', 'Harburg, Heimfeld, Wilhelmsburg-Süd, Neugraben und Hausbruch.')]
karten = ''.join(f'      <div class="why-card reveal">{PIN}<div class="why-title">{n}</div><div class="why-desc">{d}</div></div>\n' for n, d in BEZ)
block('      <h2 class="sec-title">Wo wir in NRW <em>unterwegs sind</em></h2>', '<!-- WHY US -->',
      f'''      <h2 class="sec-title">Wo wir in Hamburg <em>unterwegs sind</em></h2>
      <p class="sec-sub">Unsere Partnerbetriebe sind in allen sieben Bezirken im Einsatz:</p>
    </div>
    <div class="why-grid hh-bez">
{karten}    </div>
    <div class="reveal" style="max-width:760px;margin:2rem auto 0;font-size:15px;line-height:1.75;color:var(--muted);text-align:center;"><p>Ihr Standort liegt im Hamburger Umland? Fragen Sie einfach – wir sagen Ihnen ehrlich, wann ein Termin möglich ist.</p></div>
  </div>
</section>

''')

ersetze('<div class="why-title">Partnerbetriebe vor Ort in NRW</div><div class="why-desc">Aufmaß, Montage und Beschriftung übernehmen unsere Partnerbetriebe in NRW.', '<div class="why-title">Partnerbetriebe vor Ort in Hamburg</div><div class="why-desc">Aufmaß, Montage und Beschriftung übernehmen unsere Partnerbetriebe in Hamburg.')
ersetze('Lieferung und Montage in NRW koordinieren wir, angebracht wird alles von Partnerbetrieben vor Ort. Alles aus einer Hand, kein Aufwand für Sie.',
        'Lieferung und Montage in Hamburg koordinieren wir, angebracht wird alles von Partnerbetrieben vor Ort. Alles aus einer Hand, kein Aufwand für Sie.')
ersetze('Was Betriebe in NRW <em>vorher fragen</em>', 'Was Betriebe in Hamburg <em>vorher fragen</em>')
# data-betreff="… in NRW" (Social Media usw.) ersetzt schon die allgemeine Regel ' in NRW">' oben

# ── Weitere Regionen, Leistungen und Ratgeber für Hamburg ────────────────────────────────────────────
CHIP = 'style="display:inline-flex;align-items:center;gap:.5rem;background:#fff;border:1px solid var(--border);border-radius:999px;padding:11px 20px;font-size:14px;font-weight:600;color:var(--navy);"'
CHIPS = [('/schaufensterfolie-store-eroeffnung.html', 'Schaufensterfolie zur Store-Eröffnung'), (PROJEKT_URL, 'Projekt: Store-Eröffnung in Hamburg'),
         ('/genehmigungs-check.html', 'Genehmigungs-Check'), ('/blog/werbeanlage-hamburg.html', 'Werbeanlage in Hamburg'),
         ('/blog/kundenstopper-erlaubnis.html', 'Kundenstopper: Was ist erlaubt?'), ('/blog/firmenschild-kosten-berlin.html', 'Was kostet ein Firmenschild?'),
         ('/', 'Berlin'), ('/werbeagentur-nrw.html', 'NRW'), ('/einsatzgebiete.html', 'Alle Einsatzgebiete'),
         ('/termin.html?region=hamburg', 'Kostenlose Beratung'), ('/referenzen.html', 'Referenzen')]
block('      <a href="/werbeagentur-duesseldorf.html" ' + CHIP + '>Düsseldorf</a>', '    </div>\n  </div>\n</section>\n\n<!-- CONTACT -->',
      ''.join(f'      <a href="{h}" {CHIP}>{t}</a>\n' for h, t in CHIPS))
ersetze('Weitere Städte und <em>Leistungen</em>', 'Weitere Regionen, Leistungen und <em>Ratgeber</em>')

# ── Kontakt ──────────────────────────────────────────────────────────────────────────────────────────
ersetze('<div class="cta-title reveal">Ihr Projekt in <em>NRW.</em></div>', '<div class="cta-title reveal">Ihr Projekt in <em>Hamburg.</em></div>')
ersetze('value="Werbeagentur NRW – Anfrage"', 'value="Werbeagentur Hamburg – Anfrage"')
ersetze('placeholder="z. B. Schild und Schaufenster in NRW"', 'placeholder="z. B. Schild und Schaufenster in Hamburg"')
ersetze('Zum Beispiel: Neues Ladenlokal in Bochum, Schaufenster und Schild über dem Eingang, dazu zwei Transporter.', 'Zum Beispiel: Neues Ladenlokal in Ottensen, Schaufenster und Schild über dem Eingang, dazu zwei Transporter.')
ersetze('<strong>Partnerbetriebe vor Ort in NRW</strong> · Termin nach Vereinbarung', '<strong>Partnerbetriebe vor Ort in Hamburg</strong> · Termin nach Vereinbarung')
ort_input = '<div class="fg"><label for="betreffInput">'
ersetze(ort_input, '<input type="hidden" name="ort" value="Hamburg">\n          ' + ort_input)

# Ruhrgebiet-Block entfernen
block('<section class="section bg-alt" style="padding:2.4rem 0;">', '</main>', '')

# Fußzeile: Hamburg ergänzen (nur auf dieser Seite)
SEP = '<span aria-hidden="true" style="color:rgba(255,255,255,.35);margin:0 .45rem;">·</span>'
FOOT_NRW = '<a href="/werbeagentur-nrw.html" style="color:#58d0bd;">NRW</a>'
vor(FOOT_NRW, '<a href="/werbeagentur-hamburg.html" style="color:#58d0bd;">Hamburg</a>' + SEP)

# Navigation: setzt seit Dezember 2026 tools/seo/navigation.py (Nachbearbeitung) für alle Seiten – auf dieser Seite
# Region „hamburg“ (Terminlink ?region=hamburg), also ohne NRW-Unterseiten. Die frühere Ersetzung der NRW-Links
# hier entfällt, weil die Vorlage werbeagentur-nrw.html die neue Navigation mit NRW-Leistungsseiten trägt.

vor('<!-- CONTACT -->', '<div class="reveal" style="max-width:760px;width:calc(100% - 32px);margin:2rem auto 2.5rem;padding:1.1rem 1.4rem;border:1px solid var(--border);border-left:3px solid var(--teal);border-radius:10px;background:#fff;font-size:15px;line-height:1.7"><strong style="color:var(--navy)">Ratgeber:</strong> Welche Satzungen gelten in Hamburg, wer genehmigt und was kostet es? <a href="/blog/werbeanlage-hamburg.html" style="color:var(--teal-ink);font-weight:700">Werbeanlage in Hamburg – zum Artikel →</a></div>\n')
ersetze_re(r'/assistent\.js\?v=\d+', '/assistent.js?v=16', 0, 'der Verweis auf /assistent.js?v=…')   # Region hamburg braucht die neue Version

# ── Schlussprüfung ───────────────────────────────────────────────────────────────────────────────────
inhalt = s.split('<footer')[0]
reste = [w for w in ('Düsseldorf', 'Bochum', 'Ruhrgebiet', 'in NRW machen', 'BauO NRW') if w in inhalt]
if reste: raise SystemExit(f'hamburg_page.py: NRW-Text im Inhalt übrig: {reste} – Ersetzungen ergänzen')
for muss in ('data-region="hamburg"', '/termin.html?region=hamburg', 'wa.me/491785143918', 'id="hero-mobile"', 'opening-soon-hamburg-hero', PROJEKT_URL):
    if muss not in s: raise SystemExit(f'hamburg_page.py: „{muss}“ fehlt im Ergebnis')
for verboten in ('Kaufmannshaus', 'Filiale in Hamburg', 'Team in Hamburg', 'wa.me/491782410682'):
    if verboten in s: raise SystemExit(f'hamburg_page.py: „{verboten}“ darf nicht auf der Seite stehen')
open(os.path.join(ROOT, 'werbeagentur-hamburg.html'), 'w', encoding='utf-8').write(s)
print('werbeagentur-hamburg.html geschrieben,', len(s), 'Zeichen,', len(ZEILEN), 'Preise aus der Preisquelle')
