#!/usr/bin/env python3
"""Erzeugt werbeprojekte-filialisten.html – B2B-Seite „Werbeprojekte für Filialisten und Marken“ (Mandat 2027).
Kopf, Navigation, Footer und Kontaktbereich samt Anfrage-Assistent kommen aus schaufensterfolie-store-eroeffnung.html
(läuft in build_all.py vorher), damit alle Nachbearbeitungen greifen (Footer, Partnerhinweis, brutto, marke, umbruch,
entitaet, sitemap_lastmod, datemod_sync).

Zielgruppe: Filialisten, Marken, Franchise, Visual Merchandising, Ladenbau, Facility- und Expansionsmanagement mit mehreren
Standorten. Regeln (CLAUDE.md, intern/masar-2027/UX-UI-REPORT.md Abschnitt 9, COMPETITOR-RESEARCH.md 5.3):
- Geschäftsmodell: Beratung, Gestaltung, Planung, Projektmanagement, Beschaffung und Koordination bei Masar; Fertigung in der
  Partnerwerkstatt (Berlin), Montage durch Partnerbetriebe, beleuchtete Anlagen und Elektro durch eingetragene Fachbetriebe.
  Keine eigenen Teams, keine Niederlassungen außerhalb Berlins, kein „bundesweit“.
- Regionen nur Berlin, Brandenburg, Hamburg, NRW; Dresden nur „betreut aus Berlin“. Messebau, Express und Foto/Video nur Berlin.
- Keine Preise auf der Seite: „Preis nach Angebot je Projekt“ plus Links auf die Leistungsseiten mit den Startpreisen.
- Einzige Markenreferenz: Oscar Jacobson (schriftliche Erlaubnis 23.11.2026, nur Website) – neutrale Sprache, wer foliert hat.
- Keine erfundenen Zahlen (Standorte, Projekte, Zeiten außer den dokumentierten Lieferzeit-Regeln), keine Fotodokumentation,
  keine Wartung, keine „Rechnung je Standort“, keine Partnernamen.
- Nicht in der Navigation: nur Kontextlinks, sitemap.xml und llms.txt.
Idempotent (die Seite wird jedes Mal vollständig aus der Vorlage erzeugt). Aufruf: python3 tools/folien/filialisten_page.py
"""
import html, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..')))
sys.path.insert(0, os.path.join(HIER, '..', 'seo'))
import snippets as SN     # noqa: E402  Titel und Beschreibung

VORLAGE = 'schaufensterfolie-store-eroeffnung.html'
ZIEL = 'werbeprojekte-filialisten.html'
BASIS = 'https://masar-werbeagentur.de'
URL = f'{BASIS}/{ZIEL}'
URL_VORLAGE = f'{BASIS}/{VORLAGE}'
IDENTITY = f'{BASIS}/#identity'
TITEL, DESC = SN.S[ZIEL]
H1 = 'Werbeprojekte für Filialisten und Marken'
H1_ZUSATZ = 'Ein Ansprechpartner für alle Standorte.'
OG_BILD = 'og/werbeprojekte-filialisten.jpg'
OG_ERSATZ = 'og/schaufensterfolie-store-eroeffnung.jpg'   # bis die eigene Karte (og_cards.py add) erzeugt ist
OG_ALT = 'Werbeprojekte für Filialisten – Masar Werbeagentur'   # wie og_cards.py add (tools/og/cards.json)
PROJEKT = '/projekt-schaufensterfolie-hamburg.html'
THEMA = 'Werbeprojekt%20mit%20mehreren%20Standorten'
TERMIN = f'/termin.html?thema={THEMA}'
WA = ('https://wa.me/491785143918?text=Hallo%2C%20wir%20planen%20ein%20Werbeprojekt%20f%C3%BCr%20mehrere%20Standorte%20und%20'
      'm%C3%B6chten%20es%20mit%20Ihnen%20besprechen.')
WA_EN = ('https://wa.me/491785143918?text=Hello%2C%20we%20are%20planning%20signage%20and%20window%20graphics%20for%20several%20'
         'locations%20in%20Germany.')
POSITIONIERUNG = ('Masar Werbeagentur begleitet Unternehmen von der ersten Idee bis zur fertigen Werbelösung. '
                  'Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. '
                  'Die Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe.')
HERO_ALT = 'Schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ auf einer rot folierten Schaufensterscheibe in Hamburg'
FRONT_ALT = ('Rot leuchtende Schaufensterfront bei Nacht: schwarzes Logo „Oscar Jacobson“ und „Opening Soon“ auf beiden Fenstern, '
             'das Symbol auf der Glastür, Oberlichter ebenfalls rot foliert')
PHASEN_ALT = ('Illustration in drei Schritten: vor der Eröffnung Farbfläche mit Logo und Schriftzug, zur Eröffnung nur noch die '
              'Farbfläche, danach freies Glas')

IC = {
    'fenster': '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/>',
    'aktion': '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
    'schild': '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4M8 20h8"/>',
    'licht': '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    'banner': '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/><rect x="6" y="14" width="12" height="8" rx="1"/>',
    'auto': '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>',
    'chat': '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    'kalender': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
}

# Was Masar bei Projekten mit mehreren Standorten koordiniert – nur Leistungen, die auf der Website dokumentiert sind
LEISTUNGEN = [
    ('fenster', 'Schaufenster und Store-Eröffnung',
     'Farbige oder blickdichte Folie, Logo und „Opening Soon“ vor der Eröffnung, beim Umbau oder für ein Pop-up – auf Wunsch mit Entfernen in Etappen.',
     '/schaufensterfolie-store-eroeffnung.html', 'Store-Eröffnung'),
    ('aktion', 'Aktions- und Saisonfolien',
     'Sale, Black Friday oder Weihnachten in mehreren Filialen: eine Gestaltung, angepasst an jede Scheibe, und später gegen die nächste Kampagne getauscht.',
     '/schaufenster-weihnachten-black-friday.html', 'Aktionsfolie'),
    ('schild', 'Beschilderung',
     'Firmen-, Tür-, Praxis- und Kanzleischilder sowie Einzelbuchstaben – einheitlich gestaltet und auf jeden Standort abgestimmt.',
     '/schilder-berlin.html', 'Schilder'),
    ('licht', 'Leuchtreklame',
     'Leuchtbuchstaben, Leuchtkästen und Ausleger: Gestaltung, Planung und Genehmigung bei uns – Bau, Montage und elektrischer Anschluss durch eingetragene Fachbetriebe. Auch vorhandene Leuchtkästen nach einer Übernahme neu bekleben.',
     '/leuchtreklame-berlin.html', 'Leuchtreklame'),
    ('banner', 'Banner',
     'PVC-, Mesh- und Blockout-Banner für Bauzaun, Gerüst oder Fassade – zum Beispiel, während ein Standort umgebaut wird.',
     '/pvc-banner-berlin.html', 'PVC-Banner'),
    ('auto', 'Fahrzeugbeschriftung',
     'Firmenwagen und Flotten im gleichen Design – von der Teilbeschriftung bis zur Vollfolierung, ausgeführt von spezialisierten Partnerbetrieben.',
     '/fahrzeugbeschriftung-berlin.html', 'Fahrzeugbeschriftung'),
]

ABLAUF = [
    ('Briefing', 'Sie schildern Ziel, Zeitplan und Standorte. Wir klären den Umfang, Ihre CI-Vorgaben und wer vor Ort Ansprechpartner ist.'),
    ('Standorte aufnehmen', 'Für jeden Standort brauchen wir Fotos und Maße. Fehlen Maße, werden sie vor Ort aufgenommen.'),
    ('Gestaltung je Standort', 'Wir gestalten nach Ihrem Corporate Design und passen Motive und Formate an jede Fassade und jede Scheibe an.'),
    ('Angebot und Freigabe', 'Sie erhalten ein schriftliches Angebot und die Entwürfe. Nach Ihrer Freigabe und der Anzahlung von 60 % geht der Auftrag in die Fertigung.'),
    ('Fertigung', 'Druck, Plott, Schilder und Folien fertigt unsere Partnerwerkstatt in Berlin. Beleuchtete Anlagen bauen eingetragene Fachbetriebe.'),
    ('Montage vor Ort', 'Partnerbetriebe montieren an Ihren Standorten. Die Termine stimmen wir mit Ihnen ab – passend zu Öffnungszeiten, Eröffnung und den Vorgaben von Vermieter oder Center.'),
    ('Abschluss', 'Sie behalten einen Ansprechpartner, bis alle Standorte fertig sind. Den Stand Ihrer Anfrage sehen Sie online mit Ihrer Anfragenummer.'),
]

BEI_UNS = ['Beratung und Konzept', 'Gestaltung und Anpassung an Ihr Corporate Design', 'Planung, Zeitplan und Projektmanagement',
           'Beschaffung von Material und Werbemitteln', 'Klärung der Genehmigung je Region', 'Koordination von Fertigung, Montage und Terminen',
           'Rechnung mit Ihrer Bestell- oder Projektnummer']
BEI_PARTNERN = [('Partnerwerkstatt in Berlin', 'Druck, Plott, Schilder und Folien'),
                ('Qualifizierte Partnerbetriebe', 'Montage an Ihren Standorten'),
                ('In die Handwerksrolle eingetragene Fachbetriebe', 'Bau und Montage beleuchteter Anlagen, elektrische Anschlüsse'),
                ('Spezialisierte Partner', 'Montagen mit Hubarbeitsbühne')]

# Regionen – Genehmigungsregeln wörtlich nach genehmigungs-check.html (Stand November 2026) und den Regionsseiten
REGIONEN = [
    ('Berlin', 'Studio in Berlin-Wedding, Beratung auch vor Ort. Messebau, Express-Druck sowie Foto und Video bieten wir nur hier an.',
     'Bis 1 m² Ansichtsfläche, am eigenen Geschäft bis 2,5 m² verfahrensfrei (§ 61 Abs. 1 BauO Bln); größer: Antrag beim Bezirksamt.',
     '/leistungen.html', 'Leistungen in Berlin'),
    ('Brandenburg', 'Betreut aus Berlin, Montage vor Ort durch Partnerbetriebe.',
     'Vorübergehende Werbung bis 2 Monate verfahrensfrei (§ 61 BbgBO); für dauerhafte Anlagen beim Bauamt der Stadt nachfragen.',
     '/werbetechnik-brandenburg.html', 'Brandenburg und Umland'),
    ('Hamburg', 'Partnerbetriebe vor Ort, keine Niederlassung. Leistungen und Preise wie in NRW.',
     'Bis 1 m² genehmigungsfrei nach Anlage 2 HBauO, sonst meist Baugenehmigung; zuständig ist das Bezirksamt.',
     '/werbeagentur-hamburg.html', 'Werbeagentur Hamburg'),
    ('NRW', 'Partnerbetriebe vor Ort, keine Niederlassung – an Rhein und Ruhr.',
     'Bis 1 m² verfahrensfrei (§ 62 Abs. 1 Nr. 12 BauO NRW); Flächen nebeneinander werden zusammengerechnet, Gestaltungssatzungen der Städte beachten.',
     '/werbeagentur-nrw.html', 'Werbeagentur NRW'),
]

VORBEREITEN = [
    ('Standortliste', 'je Standort', 'Adresse, Ansprechpartner vor Ort, Öffnungszeiten und die Zeiten, in denen gearbeitet werden darf.'),
    ('Fotos', 'innen und außen', 'Fassade, Schaufenster und Eingang – dazu vorhandene Werbung, die ersetzt oder entfernt werden soll.'),
    ('Maße', 'soweit vorhanden', 'Scheiben, Flächen und Schildgrößen. Eine Skizze oder der Ladenbauplan genügt; fehlende Maße werden vor Ort aufgenommen.'),
    ('Corporate Design', 'Logo und Vorgaben', 'Logo als Vektordatei (AI, EPS, SVG oder PDF), Farben, Schriften und Ihre Gestaltungsrichtlinien.'),
    ('Termine', 'je Standort', 'Eröffnung, Umbau oder Kampagnenstart – und bis wann alles hängen muss.'),
    ('Vorgaben vor Ort', 'soweit bekannt', 'Regeln von Vermieter oder Center, Gestaltungssatzungen und Denkmalschutz.'),
]

FAQ = [
    ('Wie läuft ein Projekt mit mehreren Standorten ab?',
     'Nach dem Briefing nehmen wir jeden Standort mit Fotos und Maßen auf, gestalten nach Ihrem Corporate Design und passen die Motive '
     'an jeden Standort an. Sie erhalten ein schriftliches Angebot und die Entwürfe zur Freigabe. Danach fertigt unsere Partnerwerkstatt '
     'in Berlin, und Partnerbetriebe montieren vor Ort – die Termine stimmen wir je Standort mit Ihnen ab.'),
    ('In welchen Regionen setzen Sie Projekte um?',
     'In Berlin, Brandenburg, Hamburg und Nordrhein-Westfalen; Dresden betreuen wir aus Berlin. Unser einziger Standort ist das Studio '
     'in Berlin-Wedding – in Hamburg und NRW arbeiten wir mit Partnerbetrieben vor Ort, Niederlassungen haben wir dort nicht. Messebau, '
     'Express-Druck sowie Foto und Video bieten wir nur in Berlin an.'),
    ('Wer montiert an unseren Standorten?',
     'Qualifizierte Partnerbetriebe vor Ort. Bau und Montage beleuchteter Anlagen und elektrische Anschlüsse übernehmen in die '
     'Handwerksrolle eingetragene Fachbetriebe, Montagen mit Hubarbeitsbühne spezialisierte Partner. Wir planen die Termine, stimmen sie '
     'mit Ihnen ab und bleiben Ihr Ansprechpartner.'),
    ('Wer ist unser Ansprechpartner?',
     'Masar Werbeagentur – für das ganze Projekt, auch wenn qualifizierte Partnerbetriebe Fertigung und Montage ausführen. '
     'Die vertraglichen Einzelheiten regeln unsere AGB (§ 3).'),
    ('Können Sie nach unseren CI-Vorgaben arbeiten?',
     'Ja. Wir arbeiten mit Ihren Logo-Dateien, Farben, Schriften und Gestaltungsrichtlinien und passen die Motive an die Maße jedes '
     'Standorts an. Produziert wird erst, wenn Sie die Entwürfe freigegeben haben.'),
    ('Wie lange dauert die Umsetzung?',
     'Schilder und Leuchtreklame: in der Regel rund 3 Wochen nach Freigabe und Anzahlung. Bei Folien, Druck und Bannern nennen wir den '
     'Liefertermin verbindlich mit dem Angebot. Farbige Transparentfolie ist nicht immer ab Lager lieferbar – fragen Sie deshalb so früh '
     'wie möglich an.'),
    ('Brauchen wir für die Werbung eine Genehmigung?',
     'Das hängt von Bundesland, Größe und Art der Anlage ab. In Berlin, Hamburg und NRW sind Werbeanlagen bis 1 m² Ansichtsfläche '
     'grundsätzlich verfahrens- bzw. genehmigungsfrei, in Berlin am eigenen Geschäft bis 2,5 m². Größere Anlagen, Denkmalschutz oder '
     'örtliche Gestaltungssatzungen erfordern oft einen Antrag – in manchen Innenstädten schon bei kleinen Schildern. Die Prüfung im '
     'Einzelfall übernehmen wir vor dem Angebot.'),
]

EN_TEXT = [
    'Masar Werbeagentur is a full-service advertising agency in Berlin. For retail chains, franchise systems and brands with several '
    'locations we advise, design, plan and coordinate signage, window graphics and promotional campaigns – from the briefing and the '
    'adaptation of your corporate design to each site, to scheduling and handover.',
    'Production and installation are carried out by qualified partner companies: printing, plotting, signs and films in our partner '
    'workshop in Berlin, installation on site by partner companies, illuminated signs and electrical connections by registered '
    'specialist companies. You keep one contact, and we remain your contractual partner.',
    'Regions: Berlin, Brandenburg, Hamburg and North Rhine-Westphalia – our only office is our studio in Berlin. Communication, '
    'quotation and invoice in English, with your PO or project reference.',
]


def e(t):
    return html.escape(t, quote=True)


def svg(name, cls='i-svg'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{IC[name]}</svg>'


def abbruch(was):
    raise SystemExit(f'filialisten_page.py: In {VORLAGE} fehlt {was}.\n'
                     f'  → Vorlage (tools/folien/store_eroeffnung_page.py) und dieses Skript gemeinsam anpassen.')


def ersetze(s, alt, neu, mindestens=1):
    n = s.count(alt)
    if n < mindestens: abbruch(f'der Text „{alt[:90]}“')
    return s.replace(alt, neu)


def ersetze_re(s, muster, neu, was, flags=0, count=0):
    s, n = re.subn(muster, neu, s, count=count, flags=flags)
    if not n: abbruch(was)
    return s


def bild_da(pfad):
    if not os.path.exists(os.path.join(ROOT, pfad.lstrip('/'))):
        raise SystemExit(f'filialisten_page.py: Bild fehlt: {pfad}')
    return pfad


def jsonld():
    bl = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{BASIS}/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Leistungen', 'item': f'{BASIS}/leistungen.html'},
        {'@type': 'ListItem', 'position': 3, 'name': H1, 'item': URL}]}
    seite = {'@context': 'https://schema.org', '@type': 'WebPage', '@id': URL + '#webpage', 'url': URL,
             'name': f'{H1} – {H1_ZUSATZ}', 'description': DESC, 'inLanguage': 'de-DE',
             'isPartOf': {'@id': f'{BASIS}/#website'},
             'about': {'@type': 'Service', 'name': 'Werbeprojekte für Filialisten und Marken',
                       'serviceType': 'Planung, Gestaltung und Koordination von Werbetechnik für mehrere Standorte',
                       'description': POSITIONIERUNG + ' Für Filialisten, Franchise-Systeme, Marken, Visual Merchandising und Ladenbau – '
                                      'Schaufensterfolien, Store-Eröffnung, Aktionsfolien, Beschilderung, Leuchtreklame über eingetragene '
                                      'Fachbetriebe, Banner und Fahrzeugbeschriftung.',
                       'audience': {'@type': 'BusinessAudience',
                                    'audienceType': 'Filialisten, Franchise-Systeme, Marken, Visual Merchandising, Ladenbau, Facility- und Expansionsmanagement'},
                       'areaServed': [{'@type': 'City', 'name': 'Berlin'}, {'@type': 'State', 'name': 'Brandenburg'},
                                      {'@type': 'City', 'name': 'Hamburg'}, {'@type': 'State', 'name': 'Nordrhein-Westfalen'}],
                       'availableLanguage': ['de', 'en', 'ar', 'tr'],
                       'provider': {'@id': IDENTITY}},
             'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{BASIS}/opening-soon-hamburg-hero.webp', 'width': 1200, 'height': 1500},
             'datePublished': '2026-12-14', 'dateModified': '2026-12-14',
             'publisher': {'@id': IDENTITY}}
    faq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': f, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for f, a in FAQ]}
    return '\n'.join('<script type="application/ld+json">\n' + json.dumps(x, ensure_ascii=False, indent=2) + '\n</script>' for x in (bl, seite, faq))


def og_block():
    bild = OG_BILD if os.path.exists(os.path.join(ROOT, OG_BILD)) else OG_ERSATZ
    return (f'<meta property="og:image" content="{BASIS}/{bild}">\n<meta property="og:image:width" content="1200">\n'
            f'<meta property="og:image:height" content="630">\n<meta property="og:image:type" content="image/jpeg">\n'
            f'<meta property="og:image:alt" content="{e(OG_ALT)}">\n'), f'{BASIS}/{bild}'


CSS = ('<style id="filialisten">'
       '.fl-hero-cap{max-width:340px;margin:.8rem auto 0;text-align:center;font-size:14px;line-height:1.5}'
       '.fl-hero-cap a{color:#58d0bd;font-weight:700;text-decoration:none}'
       '.fl-karte{display:flex;flex-direction:column}.fl-karte p{flex:1}'
       '.fl-karte a{display:inline-block;margin-top:.9rem;color:var(--teal-ink);font-weight:700;font-size:14.5px}'
       '.fl-ablauf{list-style:none;counter-reset:fl;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;max-width:960px;margin:2.2rem auto 0;padding:0}'
       '.fl-ablauf li{counter-increment:fl;position:relative;background:#fff;border:1px solid var(--border);border-radius:12px;padding:1.1rem 1.2rem 1.1rem 3.8rem;font-size:15.5px;line-height:1.65;color:var(--muted)}'
       '.fl-ablauf li::before{content:counter(fl);position:absolute;left:1.1rem;top:1.05rem;width:2rem;height:2rem;border-radius:50%;background:var(--teal);color:var(--navy);font-weight:900;display:flex;align-items:center;justify-content:center;font-family:"Barlow Condensed","Barlow Condensed Fallback",sans-serif;font-size:1.1rem}'
       '.fl-ablauf li strong{display:block;color:var(--navy);font-size:1.05rem;margin-bottom:.15rem}'
       '.fl-ablauf li:last-child:nth-child(odd){grid-column:1/-1}'
       '.fl-note{max-width:960px;margin:1.4rem auto 0;background:var(--navy);color:rgba(255,255,255,.88);border-radius:var(--r);padding:1.2rem 1.5rem;font-size:15px;line-height:1.7}'
       '.fl-note strong{color:var(--teal)}.fl-note a{color:var(--teal);font-weight:700}'
       '.fl-wer{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.2rem;max-width:960px;margin:2.2rem auto 0}'
       '.fl-wer>div{background:#fff;border:1px solid var(--border);border-top:4px solid var(--teal);border-radius:12px;padding:1.4rem 1.5rem}'
       '.fl-wer h3{font-family:"Barlow Condensed","Barlow Condensed Fallback",sans-serif;font-weight:800;font-size:1.3rem;color:var(--navy);text-transform:uppercase;letter-spacing:.5px;margin:0 0 .8rem}'
       '.fl-wer ul{list-style:none;margin:0;padding:0;display:grid;gap:.55rem}'
       '.fl-wer li{position:relative;padding-left:1.4rem;font-size:15.5px;line-height:1.55;color:var(--text)}'
       '.fl-wer li::before{content:"";position:absolute;left:0;top:.55rem;width:.55rem;height:.55rem;border-radius:50%;background:var(--teal)}'
       '.fl-wer li b{color:var(--navy)}'
       '.fl-wer-fuss{max-width:960px;margin:1.2rem auto 0;text-align:center;font-size:15px;line-height:1.7;color:var(--muted)}'
       '.fl-wer-fuss a{color:var(--teal-ink);font-weight:700}'
       '.fl-regionen{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.2rem;max-width:960px;margin:2.2rem auto 0}'
       '.fl-region{background:#fff;border:1px solid var(--border);border-radius:12px;padding:1.3rem 1.4rem;display:flex;flex-direction:column}'
       '.fl-region h3{font-family:"Barlow Condensed","Barlow Condensed Fallback",sans-serif;font-weight:800;font-size:1.35rem;color:var(--navy);text-transform:uppercase;letter-spacing:.5px;margin:0 0 .4rem}'
       '.fl-region p{font-size:15px;line-height:1.65;color:var(--muted);margin:0 0 .6rem}'
       '.fl-region .fl-gen{flex:1;font-size:14px;background:var(--off);border-radius:8px;padding:.6rem .8rem;color:var(--text)}'
       '.fl-region .fl-gen b{color:var(--navy)}'
       '.fl-region a{color:var(--teal-ink);font-weight:700;font-size:14.5px;margin-top:.3rem}'
       '.fl-preis{max-width:860px;margin:0 auto;background:#fff;border:1px solid var(--border);border-left:4px solid var(--teal);border-radius:12px;padding:1.4rem 1.6rem;font-size:15.5px;line-height:1.75;color:var(--text)}'
       '.fl-preis h3{font-family:"Barlow Condensed","Barlow Condensed Fallback",sans-serif;font-weight:800;font-size:1.4rem;color:var(--navy);text-transform:uppercase;margin:0 0 .4rem}'
       '.fl-preis p{margin:0 0 .6rem}.fl-preis p:last-child{margin:0}.fl-preis a{color:var(--teal-ink);font-weight:700}'
       '.fl-en{max-width:760px;margin:0 auto;background:#fff;border:1px solid var(--border);border-radius:14px;padding:1.6rem 1.8rem;font-size:16px;line-height:1.7;color:var(--text)}'
       '.fl-en p{margin:0 0 .9rem}.fl-en p:last-child{margin:0}.fl-en a{color:var(--teal-ink);font-weight:700}'
       '@media(max-width:800px){.fl-ablauf,.fl-wer,.fl-regionen{grid-template-columns:1fr}.fl-ablauf li:last-child:nth-child(odd){grid-column:auto}}'
       '@media(max-width:600px){.hero h1{font-size:32px;line-height:1.1}.fl-ablauf li{padding:1rem 1rem 1rem 3.4rem}.fl-ablauf li::before{left:.9rem}.fl-en{padding:1.3rem 1.2rem}.fl-preis{padding:1.2rem}}'
       '</style>\n')


def haupt():
    karten = ''.join(f'''
      <div class="svc-card fl-karte" role="listitem">
        <div class="svc-icon" aria-hidden="true">{svg(i)}</div>
        <h3>{e(t)}</h3>
        <p>{e(p)}</p>
        <a href="{h}">{e(l)} →</a>
      </div>''' for i, t, p, h, l in LEISTUNGEN)
    ablauf = ''.join(f'\n      <li><strong>{e(t)}</strong>{e(p)}</li>' for t, p in ABLAUF)
    bei_uns = ''.join(f'\n          <li>{e(x)}</li>' for x in BEI_UNS)
    bei_partnern = ''.join(f'\n          <li><b>{e(w)}:</b> {e(x)}</li>' for w, x in BEI_PARTNERN)
    regionen = ''.join(f'''
      <div class="fl-region">
        <h3>{e(n)}</h3>
        <p>{e(t)}</p>
        <p class="fl-gen"><b>Genehmigung:</b> {e(g)}</p>
        <a href="{h}">{e(l)} →</a>
      </div>''' for n, t, g, h, l in REGIONEN)
    vorbereiten = ''.join(f'''
      <div class="zeit-card">
        <h3>{e(t)}</h3>
        <div class="zeit-datum">{e(d)}</div>
        <p>{e(p)}</p>
      </div>''' for t, d, p in VORBEREITEN)
    faq_html = ''.join(f'''
      <div class="faq-item">
        <button class="faq-q" aria-expanded="false">{e(f)}</button>
        <div class="faq-a"><p>{e(x)}</p></div>
      </div>''' for f, x in FAQ)
    en = ''.join(f'\n      <p>{e(t)}</p>' for t in EN_TEXT)
    hero = bild_da('/opening-soon-hamburg-hero-720.webp')
    front = bild_da('/referenzen/schaufensterfolie-store-hamburg-01-720.webp')
    phasen = bild_da('/opening-soon-phasen-720.webp')
    return f'''<!-- HERO -->
<section class="hero" aria-labelledby="hero-heading">
  <div class="hero-lines" aria-hidden="true"></div>
  <div class="container">
    <div class="hero-inner hero-split">
      <div>
        <div class="hero-badge">B2B · Berlin · Brandenburg · Hamburg · NRW</div>
        <h1 id="hero-heading">{H1}<span style="position:absolute;left:-9999px"> – </span><em>{H1_ZUSATZ}</em></h1>
        <p class="hero-sub">{POSITIONIERUNG}</p>
        <div class="kopf-preis"><b>Preis nach Angebot je Projekt</b><span>schriftlich, nach Standortliste, Fotos und Maßen</span></div>
        <ul class="kopf-checks">
          <li>Für Filialisten, Franchise-Systeme, Marken, Visual Merchandising und Ladenbau</li>
          <li>Gestaltung nach Ihrem Corporate Design, angepasst an jeden Standort</li>
          <li>Ein Ansprechpartner für Briefing, Freigabe, Termine und Abschluss</li>
          <li>Beratung auf Deutsch, Englisch, Arabisch &amp; Türkisch</li>
        </ul>
        <div class="hero-btns">
          <a href="#kontakt" class="btn btn-teal" data-as-open="grossprojekt">Großprojekt anfragen</a>
          <a href="{TERMIN}" data-termin-link class="btn btn-outline">{svg('kalender', 'i-inline')} Beratung buchen</a>
        </div>
        <div class="hero-trust">
          <a class="hero-trust-txt" href="#english" style="background:rgba(88,208,189,.12);border:1px solid rgba(88,208,189,.3);color:var(--teal);padding:4px 10px;border-radius:4px;font-size:11px;letter-spacing:1px;text-decoration:none">International brands: information in English ↓</a>
        </div>
      </div>
      <div class="hero-visual">
        <a href="{PROJEKT}"><img class="hero-shot" src="{hero}" srcset="/opening-soon-hamburg-hero-360.webp 360w, /opening-soon-hamburg-hero-540.webp 540w, /opening-soon-hamburg-hero-720.webp 720w, /opening-soon-hamburg-hero.webp 1200w" sizes="(max-width:900px) 340px, 360px" width="1200" height="1500" alt="{e(HERO_ALT)}" fetchpriority="high"></a>
        <p class="fl-hero-cap"><a href="{PROJEKT}">Projekt in Hamburg: Store-Eröffnung Oscar Jacobson →</a></p>
      </div>
    </div>
  </div>
</section>

<!-- LEISTUNGEN -->
<section class="section" id="leistungen" aria-labelledby="leistungen-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Was wir koordinieren</span>
      <h2 class="sec-title" id="leistungen-heading">Werbung für <em>mehrere Standorte</em></h2>
      <p class="sec-sub">Von der Schaufensterfolie bis zur Leuchtreklame: Wir planen, gestalten und koordinieren, die Ausführung übernehmen passende Partnerbetriebe. So haben Sie einen Ansprechpartner, auch wenn an vielen Orten gearbeitet wird.</p>
    </div>
    <div class="svc-grid" role="list">{karten}
    </div>
    <figure class="ideen-foto">
      <img src="{phasen}" srcset="/opening-soon-phasen-720.webp 720w, /opening-soon-phasen.webp 1600w" sizes="(max-width:700px) 100vw, 400px" width="720" height="432" alt="{e(PHASEN_ALT)}" loading="lazy">
      <figcaption>
        <strong>Eine Front, drei Phasen</strong>
        So lässt sich eine Eröffnung je Standort planen: vor der Eröffnung Farbfläche, Logo und Schriftzug, am Eröffnungstag nur noch die Farbfläche, danach wieder freies Glas. Illustration mit Beispielmarke.
      </figcaption>
    </figure>
  </div>
</section>

<!-- ABLAUF -->
<section class="section bg-alt" id="ablauf" aria-labelledby="ablauf-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">So läuft es ab</span>
      <h2 class="sec-title" id="ablauf-heading">Ein Projekt, <em>viele Standorte</em></h2>
      <p class="sec-sub">Vom Briefing bis zum letzten Standort – in festen Schritten und mit einem Ansprechpartner.</p>
    </div>
    <ol class="fl-ablauf">{ablauf}
    </ol>
    <p class="fl-note"><strong>Lieferzeit:</strong> Schilder und Leuchtreklame in der Regel rund 3 Wochen nach Freigabe und Anzahlung. Bei Folien, Druck und Bannern nennen wir den Liefertermin verbindlich mit dem Angebot. Den Stand Ihrer Anfrage sehen Sie online unter <a href="/status.html">Anfrage-Status</a>.</p>
  </div>
</section>

<!-- WER WAS MACHT -->
<section class="section" id="partner" aria-labelledby="partner-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Wer was macht</span>
      <h2 class="sec-title" id="partner-heading">Ein Ansprechpartner, <em>klare Aufgaben</em></h2>
      <p class="sec-sub">Wir sind eine Werbeagentur und kein Handwerksbetrieb. Was wir selbst übernehmen und was unsere Partnerbetriebe ausführen:</p>
    </div>
    <div class="fl-wer">
      <div>
        <h3>Bei uns</h3>
        <ul>{bei_uns}
        </ul>
      </div>
      <div>
        <h3>Bei unseren Partnerbetrieben</h3>
        <ul>{bei_partnern}
        </ul>
      </div>
    </div>
    <p class="fl-wer-fuss">Ihr Ansprechpartner für das ganze Projekt bleiben wir (<a href="/agb.html#sec-leistungen">AGB § 3</a>). <a href="/impressum.html#leistungserbringung">Mehr zur Leistungserbringung →</a></p>
  </div>
</section>

<!-- REGIONEN -->
<section class="section bg-alt" id="regionen" aria-labelledby="regionen-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Regionen</span>
      <h2 class="sec-title" id="regionen-heading">Wo wir Projekte <em>umsetzen</em></h2>
      <p class="sec-sub">Unser einziger Standort ist das Studio in Berlin-Wedding. In Hamburg und NRW arbeiten wir mit Partnerbetrieben vor Ort – Niederlassungen haben wir dort nicht. Dresden betreuen wir aus Berlin.</p>
    </div>
    <div class="fl-regionen">{regionen}
    </div>
    <p class="fl-wer-fuss">Regeln Stand November 2026 – maßgeblich ist die Auskunft der zuständigen Behörde. Die Prüfung im Einzelfall übernehmen wir vor dem Angebot. <a href="/genehmigungs-check.html">Kostenloser Genehmigungs-Check →</a></p>
  </div>
</section>

<!-- REFERENZ -->
<section class="section" id="referenz" aria-labelledby="referenz-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Aus unserer Arbeit</span>
      <h2 class="sec-title" id="referenz-heading">Store-Eröffnung <em>in Hamburg</em></h2>
    </div>
    <figure class="ideen-foto ideen-foto--breit">
      <a href="{PROJEKT}" style="display:block"><img src="{front}" srcset="/referenzen/schaufensterfolie-store-hamburg-01-720.webp 720w, /referenzen/schaufensterfolie-store-hamburg-01.webp 1600w" sizes="(max-width:700px) 100vw, 500px" width="720" height="540" alt="{e(FRONT_ALT)}" loading="lazy"></a>
      <figcaption>
        <strong>Oscar Jacobson, Hamburg</strong>
        Vor der Eröffnung eines Stores von Oscar Jacobson wurde die ganze Schaufensterfront foliert – innen eine rote, lichtdurchlässige Fläche, außen Logo, „Opening Soon“ und Webadresse als Folienplott. Masar Werbeagentur hat das Projekt umgesetzt.
        <a href="{PROJEKT}" style="display:block;margin-top:.8rem;color:var(--teal-ink);font-weight:700">Zum Projekt: Ablauf, Fotos, Video →</a>
        <span style="display:block;margin-top:.6rem;font-size:13px">Veröffentlicht mit Erlaubnis unseres Kunden.</span>
      </figcaption>
    </figure>
  </div>
</section>

<!-- VORBEREITEN -->
<section class="section bg-alt" id="vorbereiten" aria-labelledby="vorbereiten-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Checkliste</span>
      <h2 class="sec-title" id="vorbereiten-heading">Was Sie <em>vorbereiten</em></h2>
      <p class="sec-sub">Je vollständiger die Angaben, desto schneller steht das Angebot. Was fehlt, klären wir gemeinsam.</p>
    </div>
    <div class="zeit-grid">{vorbereiten}
    </div>
    <div class="zeit-hinweis">
      <strong>Unterlagen nachreichen:</strong> Standortlisten, Pläne und Fotos schicken Sie nach dem Absenden mit Ihrer Anfragenummer an <a href="mailto:info@masar-werbeagentur.de" style="color:var(--teal);font-weight:700">info@masar-werbeagentur.de</a> – oder Sie hängen sie im klassischen Formular als PDF oder ZIP an. Hilfe zu Logo-Dateien: <a href="/blog/logo-dateien-werbetechnik.html" style="color:var(--teal);font-weight:700">Welche Logo-Datei für Werbetechnik?</a>
    </div>
  </div>
</section>

<!-- PREISE -->
<section class="section" id="preise" aria-labelledby="preise-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Preise</span>
      <h2 class="sec-title" id="preise-heading">Preis nach Angebot <em>je Projekt</em></h2>
    </div>
    <div class="fl-preis">
      <p>Für Projekte mit mehreren Standorten erstellen wir ein schriftliches Angebot nach Standortliste, Fotos und Maßen. Zur Orientierung stehen die Startpreise – netto, mit Bruttopreis daneben – auf den Leistungsseiten: <a href="/schaufensterbeschriftung-berlin.html">Schaufensterbeschriftung</a>, <a href="/schilder-berlin.html">Schilder</a>, <a href="/leuchtreklame-berlin.html">Leuchtreklame</a>, <a href="/fahrzeugbeschriftung-berlin.html">Fahrzeugbeschriftung</a> und <a href="/pvc-banner-berlin.html">PVC-Banner</a>. In Hamburg und NRW gelten eigene Preise: <a href="/werbeagentur-hamburg.html#preise">Preise in Hamburg</a> · <a href="/werbeagentur-nrw.html">Werbeagentur NRW</a>.</p>
      <p>Zahlung per Überweisung: 60 % Anzahlung bei Auftrag, 40 % nach Lieferung bzw. Montage.</p>
    </div>
  </div>
</section>

<!-- ENGLISH -->
<section class="section bg-alt" id="english" aria-labelledby="english-heading" lang="en">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">For international brands</span>
      <h2 class="sec-title" id="english-heading">Advertising projects for <em>retail chains and brands</em></h2>
    </div>
    <div class="fl-en">{en}
      <p><a href="mailto:info@masar-werbeagentur.de?subject=Signage%20project%20for%20several%20locations">info@masar-werbeagentur.de</a> · <a href="{WA_EN}" target="_blank" rel="noopener noreferrer">WhatsApp +49 178 514 3918</a> · <a href="{PROJEKT}" lang="de">Case study: store opening in Hamburg</a></p>
    </div>
  </div>
</section>

<!-- FAQ -->
<section class="section" aria-labelledby="faq-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Häufige Fragen</span>
      <h2 class="sec-title" id="faq-heading">Fragen zu Projekten mit <em>mehreren Standorten</em></h2>
    </div>
    <div class="faq-wrap">{faq_html}
    </div>
  </div>
</section>

<!-- CTA -->
<div class="cta-band">
  <div class="container">
    <h2>Rollout geplant? <em style="color:var(--teal-ink);font-style:normal;">Projekt anfragen</em></h2>
    <p>Nennen Sie Leistungen, Standorte und Zeitrahmen – wir melden uns mit Rückfragen und dem nächsten Schritt.</p>
    <div class="btns">
      <a href="#kontakt" class="btn btn-teal" data-as-open="grossprojekt">Großprojekt anfragen →</a>
      <a href="{TERMIN}" data-termin-link class="btn btn-outline">Kostenlose Beratung buchen</a>
      <a href="{WA}" target="_blank" rel="noopener noreferrer" class="btn btn-outline">WhatsApp schreiben</a>
    </div>
  </div>
</div>

'''


def main():
    s = open(os.path.join(ROOT, VORLAGE), encoding='utf-8').read()
    kopf_ende = s.find('</head>')
    if kopf_ende < 0: abbruch('</head>')
    kopf, rumpf = s[:kopf_ende], s[kopf_ende:]

    # ── Kopf ──
    kopf = ersetze_re(kopf, r'<title>.*?</title>', '<title>' + html.escape(TITEL, quote=False) + '</title>', '<title>', re.S, 1)
    for n, a, w in [('description', 'name', DESC), ('og:title', 'property', TITEL), ('og:description', 'property', DESC),
                    ('twitter:title', 'name', TITEL), ('twitter:description', 'name', DESC)]:
        kopf = ersetze_re(kopf, rf'(<meta {a}="{re.escape(n)}" content=")[^"]*', lambda m, w=w: m.group(1) + e(w), f'<meta {a}="{n}">', 0, 1)
    kopf = ersetze(kopf, URL_VORLAGE, URL)   # og:url, canonical, hreflang
    og, og_url = og_block()
    kopf = ersetze_re(kopf, r'(?:<meta property="og:image[^>]*>\n?)+', lambda m: og, 'og:image', 0, 1)
    kopf = ersetze_re(kopf, r'<meta name="twitter:image" content="[^"]*">', f'<meta name="twitter:image" content="{og_url}">', 'twitter:image', 0, 1)
    # JSON-LD der Vorlage (Breadcrumb, Service, FAQ) durch eigene Blöcke ersetzen; kein Video auf dieser Seite
    bloecke = list(re.finditer(r'<script type="application/ld\+json">.*?</script>\n?', kopf, re.S))
    if not bloecke: abbruch('JSON-LD im Kopf')
    erster = bloecke[0].start()
    for m in reversed(bloecke): kopf = kopf[:m.start()] + kopf[m.end():]
    kopf = kopf[:erster] + jsonld() + '\n' + kopf[erster:]
    kopf = re.sub(r'\n?<script type="application/ld\+json" id="video-ld">.*?</script>', '', kopf, flags=re.S)
    anker = '<!-- schnell:start -->' if '<!-- schnell:start -->' in kopf else None
    kopf = kopf.replace(anker, CSS + anker, 1) if anker else kopf + CSS
    if 'id="hero-mobile"' not in kopf: abbruch('<style id="hero-mobile"> (Kopfbild auch mobil)')

    # ── Rumpf ──
    a = rumpf.find('<!-- HERO -->'); b = rumpf.find('<!-- KONTAKT -->')
    if a < 0 or b < 0 or b < a: abbruch('die Marker <!-- HERO --> / <!-- KONTAKT -->')
    rumpf = rumpf[:a] + haupt() + rumpf[b:]
    rumpf = re.sub(r'<!-- ratgeber-hinweis -->.*?<!-- /ratgeber-hinweis -->\n?', '', rumpf, flags=re.S)   # Links stehen im Inhalt
    # Untere Leiste: Termin mit Thema, „Angebot anfordern“ öffnet den Einstieg Großprojekt
    rumpf = ersetze_re(rumpf, r'(data-termin-link data-btn href=")/termin\.html\?[^"]*(")', lambda m: m.group(1) + TERMIN + m.group(2), 'der Termin-Link der unteren Leiste')
    rumpf = ersetze(rumpf, 'class="scta-btn secondary" data-as-open="schaufenster:3"', 'class="scta-btn secondary" data-as-open="grossprojekt"')
    # WhatsApp-Vorbelegungen der Vorlage (Leiste, Navigation) auf das Projekt mit mehreren Standorten
    rumpf = re.sub(r'https://wa\.me/491785143918\?text=Hallo%2C%20wir%20er%C3%B6ffnen%20einen%20Store%20und[^"]*', WA, rumpf)
    rumpf = re.sub(r'https://wa\.me/491785143918\?text=Hallo%2C%20ich%20interessiere%20mich%20f%C3%BCr%20Schaufensterbeschriftung[^"]*', WA, rumpf)
    # Kontaktbereich: Assistent mit Einstieg Großprojekt, Formular mit passendem Betreff
    rumpf = ersetze(rumpf, '<h2 class="sec-title" id="kontakt-heading">Projekt <em>anfragen</em></h2>',
                    '<h2 class="sec-title" id="kontakt-heading">Großprojekt <em>anfragen</em></h2>')
    rumpf = ersetze(rumpf, 'Wählen Sie „Aktion / Eröffnung“ und nennen Sie Ort, Eröffnungstermin und Anzahl der Scheiben. Maße und Fotos helfen uns beim Angebot.',
                    'Nennen Sie Leistungen, Zahl der Standorte, Regionen und Ihren Zeitrahmen. Standortliste, Fotos und Pläne können Sie nachreichen.')
    rumpf = ersetze_re(rumpf, r'<div data-assistent data-as-inject="1" data-start="schaufenster"',
                       '<div data-assistent data-as-inject="1" data-start="grossprojekt"', 'der Anfrage-Assistent (data-start="schaufenster")', 0, 1)
    rumpf = ersetze_re(rumpf, r'(<input type="hidden" name="_subject" value=")[^"]*(">)',
                       lambda m: m.group(1) + 'Neue Anfrage – Werbeprojekt mit mehreren Standorten (Filialisten und Marken)' + m.group(2),
                       'das Feld _subject im Formular', 0, 1)
    rumpf = ersetze_re(rumpf, r'(<textarea id="beschreibung" name="beschreibung" placeholder=")[^"]*(")',
                       lambda m: m.group(1) + 'z. B. 6 Filialen in Berlin und Hamburg, neue Schaufensterfolie und Türschilder, Umsetzung bis …' + m.group(2),
                       'das Feld „Was benötigen Sie?“ im Formular', 0, 1)
    rumpf = ersetze(rumpf, 'Optional. Fotos der Schaufenster oder Ihr Logo helfen uns beim Angebot.',
                    'Optional. Standortliste (PDF oder ZIP), Fotos der Standorte oder Ihr Logo helfen uns beim Angebot.')
    s = kopf + rumpf

    # ── Schlussprüfung ──
    for muss in ('data-start="grossprojekt"', 'data-as-open="grossprojekt"', 'wa.me/491785143918', 'id="kontakt"', 'id="english"',
                 '<link rel="canonical" href="' + URL + '">', '/projekt-schaufensterfolie-hamburg.html'):
        if muss not in s: raise SystemExit(f'filialisten_page.py: „{muss}“ fehlt im Ergebnis')
    hauptteil = haupt()
    if re.search(r'\d\s?€', hauptteil): raise SystemExit('filialisten_page.py: keine Euro-Beträge auf dieser Seite (Preis nach Angebot)')
    for verboten in ('bundesweit', 'deutschlandweit', 'Kaufmannshaus', 'im Auftrag von Oscar', 'für Oscar Jacobson', 'unser Team', 'Unser Team',
                     'eigene Teams', 'Montageteam', 'Werkstatt in ', 'Monteure', 'Niederlassung in', 'Fotodokumentation', 'Wartung',
                     'je Standort eine Rechnung', '"Review"', 'aggregateRating', 'Burger'):
        if verboten in hauptteil: raise SystemExit(f'filialisten_page.py: „{verboten}“ darf nicht auf der Seite stehen')
    open(os.path.join(ROOT, ZIEL), 'w', encoding='utf-8').write(s)
    print(ZIEL, len(s), 'Zeichen,', len(FAQ), 'FAQ')


if __name__ == '__main__':
    main()
