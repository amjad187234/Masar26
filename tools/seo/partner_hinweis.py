"""Leistungserbringung offenlegen (Wunsch des Inhabers, 05.11.2026; Geschäftsmodell-Wording 14.12.2026).

Masar Werbeagentur ist eine Full-Service-Werbeagentur und kein Handwerksbetrieb: Beratung, Gestaltung, Planung und
Projektkoordination liegen bei uns. Druck, Plott, Schilder und Folien fertigt eine Partnerwerkstatt in Berlin, die Montage
übernehmen Partnerbetriebe. Bau und Montage beleuchteter Werbeanlagen (Schilder- und Lichtreklamehersteller, Anlage A HwO)
und elektrische Anschlüsse führen in die Handwerksrolle eingetragene Fachbetriebe aus; dazu Montagen mit Hubarbeitsbühne,
Messestandbau und Fahrzeugfolierung (Teil- und Vollfolierung) durch spezialisierte Partner. Der Hinweis auf Partnerbetriebe
soll sich aus der Werbung selbst ergeben (nicht erst aus Vertrag oder Impressum) – deshalb steht er im Footer jeder Seite und
als Kasten auf den Leistungsseiten. Rechtsprechung dazu vor einer Verwendung in Rechtstexten am Volltext prüfen.

Das Skript (idempotent, Marker `partner-hinweis` / `foot-partner`, Fassung VERSION):
1. setzt im Footer aller öffentlichen Seiten eine Zeile mit Link auf impressum.html#leistungserbringung –
   eine vorhandene Zeile (auch eine ältere Fassung) wird durch die aktuelle ersetzt,
2. setzt auf Leuchtreklame-, Messe-, Fahrzeug-, Schilder- und Regionsseiten einen kurzen Hinweis vor das Kontaktformular
   (<section id="kontakt"> oder <div … id="kontakt">) – ein vorhandener Kasten (auch eine ältere Fassung) wird durch den
   aktuellen Text ersetzt; steht er hinter dem Kontaktblock, wird er davor gesetzt (Dezember 2026, Audit H-07),
3. ersetzt auf den Leuchtreklame-Seiten Formulierungen, die eigene Herstellung/Montage beleuchteter Anlagen behaupten
   (dieselben Texte stehen in tools/folien/nrw_pages.py, nrw_staedte.py und tools/seo/referenzen_einbau.py).

Reihenfolge: nach den Generatoren und referenzen_einbau.py, vor a11y.py / marke.py / umbruch.py.
Aufruf: python3 tools/seo/partner_hinweis.py   (--dry zeigt nur, was sich ändern würde)
"""
import os, re, sys, glob

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
AUSNAHMEN = ('admin/', 'tools/', 'node_modules/', 'data/', 'docs/', 'angebote/', 'intern/', 'destadsmuur/')   # destadsmuur: eigenständige Kundenseite (build_all.EIGENSTAENDIG)

VERSION = 4   # Fassung der Texte; vorhandene Footer-Zeilen und Kästen werden immer auf die aktuelle Fassung gebracht

FOOT = ('<p class="foot-partner" style="margin:1.1rem 0 0;font-size:13px;line-height:1.6;color:rgba(255,255,255,.75);max-width:100%">'
        'Masar Werbeagentur ist eine Werbeagentur und kein Handwerksbetrieb: Wir übernehmen Beratung, Gestaltung, Planung und '
        'Projektkoordination. Druck, Plott, Schilder und Folien fertigt unsere Partnerwerkstatt in Berlin, die Montage übernehmen '
        'qualifizierte Partnerbetriebe. Bau und Montage beleuchteter Werbeanlagen sowie elektrische Anschlüsse führen in die '
        'Handwerksrolle eingetragene Fachbetriebe aus. '
        '<a href="/impressum.html#leistungserbringung" style="color:#58d0bd">Mehr zur Leistungserbringung</a></p>')
FOOT_RE = re.compile(r'<p class="foot-partner"[^>]*>.*?</p>', re.S)

TEXT = {
    'licht': ('<strong>So arbeiten wir bei Leuchtreklame:</strong> Wir sind eine Werbeagentur und kein Handwerksbetrieb. '
              'Wir gestalten, planen und koordinieren Ihr Projekt und unterstützen bei der Vorbereitung der Genehmigung. '
              'Gebaut und montiert wird die beleuchtete Anlage von einem in die Handwerksrolle eingetragenen Partnerbetrieb, '
              'den elektrischen Anschluss übernimmt ein eingetragener Elektrofachbetrieb aus unserem Partnernetz. '
              'Ihr Ansprechpartner für das ganze Projekt bleiben wir.'),
    'messe': ('<strong>So arbeiten wir beim Messestand:</strong> Wir sind eine Werbeagentur und kein Messebau- oder Handwerksbetrieb. '
              'Planung, 3D-Entwurf, Grafik und die Koordination von Auf- und Abbau liegen bei uns. '
              'Stand, Bauteile und Druck fertigen qualifizierte Partnerbetriebe und unsere Partnerwerkstatt in Berlin, '
              'Auf- und Abbau führen unsere Messebau-Partner aus, Elektroarbeiten am Stand eingetragene Fachbetriebe. '
              'Ihr Ansprechpartner für das ganze Projekt bleiben wir.'),
    'fahrzeug': ('<strong>So arbeiten wir bei Fahrzeugen:</strong> Wir sind eine Werbeagentur und kein Handwerksbetrieb. '
                 'Gestaltung, Druckdaten und die Steuerung des Projekts liegen bei uns. Die Folien entstehen in unserer Partnerwerkstatt in Berlin; '
                 'Beschriftung und Folierung – Teilbeschriftungen ebenso wie Vollfolierungen – führen spezialisierte Partnerbetriebe '
                 'aus unserem Netzwerk aus. Ihr Ansprechpartner für das ganze Projekt bleiben wir.'),
    # Startseite: kurze Fassung – die ausführliche Zeile steht im Footer jeder Seite (Inhaber, 16.12.2026: Wiederholungen reduzieren)
    'start': ('<strong>Ihr Ansprechpartner:</strong> Von der Idee bis zur Übergabe sprechen Sie mit uns. Gefertigt und montiert wird '
              'von qualifizierten Partnerbetrieben, beleuchtete Anlagen und elektrische Anschlüsse von in die Handwerksrolle '
              'eingetragenen Fachbetrieben.'),
    'allg': ('<strong>Wer was ausführt:</strong> Wir sind eine Werbeagentur und kein Handwerksbetrieb: Wir beraten, gestalten, planen '
             'und koordinieren Ihr Projekt. Druck, Plott, Schilder und Folien fertigt unsere Partnerwerkstatt in Berlin, die Montage '
             'übernehmen qualifizierte Partnerbetriebe. Bau und Montage beleuchteter Anlagen und elektrische Anschlüsse führen in die '
             'Handwerksrolle eingetragene Fachbetriebe aus, Montagen mit Hubarbeitsbühne spezialisierte Partner. '
             'Ihr Ansprechpartner für das ganze Projekt bleiben wir.'),
}
LINK = ' <a href="/impressum.html#leistungserbringung" style="color:#177567;font-weight:600">Mehr dazu</a>'
# vorhandener Kasten – jede Fassung (ohne oder mit Versionsnummer im Marker)
BOX_RE = re.compile(r'<!-- partner-hinweis(?: v\d+)? -->\n<div class="partner-hinweis"[^>]*><p[^>]*>.*?</p></div>\n', re.S)
# Kontaktblock: <section id="kontakt"> (Leistungsseiten) oder <div class="cta-strip" id="kontakt"> (NRW-, Städte-, Brandenburg-Seiten)
KONTAKT_RE = re.compile(r'<(?:section|div)\b[^>]*\bid="kontakt"')


def box(art):
    return (f'<!-- partner-hinweis v{VERSION} -->\n<div class="partner-hinweis" role="note" style="max-width:1100px;margin:2rem auto;padding:0 16px;box-sizing:border-box">'
            '<p style="margin:0;background:#f4f7f7;border-left:4px solid #58d0bd;border-radius:10px;padding:1rem 1.2rem;'
            f'font-size:15px;line-height:1.6;color:#1a2a2a">{TEXT[art]}{LINK}</p></div>\n')


def art_fuer(rel):
    n = os.path.basename(rel)
    if rel.startswith('blog/'):
        return None
    if n.startswith('leuchtreklame-') or n in ('aussenwerbung-berlin.html', 'werbetechnik.html'):
        return 'licht'
    if n in ('messebau-berlin.html', 'messestand-berlin-2027.html', 'messebeschriftung-berlin.html'):
        return 'messe'
    if n.startswith(('fahrzeugbeschriftung-', 'lkw-beschriftung-')):
        return 'fahrzeug'
    if rel == 'index.html':
        return 'start'
    if n.startswith(('schilder-', 'werbeagentur-', 'werbetechnik-')) or n in (
            'index.html', 'leistungen.html', 'kanzleischild-berlin.html', 'praxisbeschilderung-berlin.html'):
        return 'allg'
    return None


# Leuchtreklame-Seiten: eigene Herstellung/Montage beleuchteter Anlagen nicht behaupten.
# Schlüssel = Texte, wie sie die Generatoren (nrw_pages.py, nrw_staedte.py) erzeugen – ältere Fassungen bleiben als Schlüssel stehen.
LICHT_ERSETZEN = [
    ('So sehen Arbeiten aus, die wir gebaut und montiert haben.',
     'So sehen Projekte aus, die wir geplant und mit unseren Partnerbetrieben umgesetzt haben.'),
    ('Alles aus einer Hand – Gestaltung, Produktion und Montage durch unser Team in NRW.',
     'Alles aus einer Hand – Gestaltung und Koordination durch uns, Bau, Montage und Anschluss durch eingetragene Partnerbetriebe.'),
    ('Alles aus einer Hand – Gestaltung und Koordination durch uns, Fertigung in unserer Partnerwerkstatt, Montage durch Partnerbetriebe in NRW.',
     'Alles aus einer Hand – Gestaltung und Koordination durch uns, Bau, Montage und Anschluss durch eingetragene Partnerbetriebe.'),
    ('Nach Ihrer Freigabe produzieren wir und montieren am vereinbarten Termin bei Ihnen.',
     'Nach Ihrer Freigabe fertigt ein eingetragener Partnerbetrieb die Anlage und montiert sie am vereinbarten Termin bei Ihnen.'),
    ('Den Anschluss an das Hausnetz übernimmt eine Elektrofachkraft;',
     'Den Anschluss an das Hausnetz übernimmt ein eingetragener Elektrofachbetrieb aus unserem Partnernetz;'),
    ('Ihren verbindlichen Festpreis inklusive Montage durch unser Team in NRW bekommen Sie',
     'Ihren verbindlichen Festpreis inklusive Montage durch eingetragene Partnerbetriebe bekommen Sie'),
    ('Ihren verbindlichen Festpreis inklusive Montage durch unsere Partnerbetriebe in NRW bekommen Sie',
     'Ihren verbindlichen Festpreis inklusive Montage durch eingetragene Partnerbetriebe bekommen Sie'),
    ('Wir gestalten, produzieren und klären vorab, was an Ihrer Fassade erlaubt ist – unser Team in NRW misst auf und montiert bei Ihnen vor Ort.',
     'Wir gestalten, klären vorab, was an Ihrer Fassade erlaubt ist, und koordinieren alles Weitere – Aufmaß, Bau, Montage und Anschluss übernehmen eingetragene Partnerbetriebe vor Ort.'),
    ('Unser Team in NRW kommt für Aufmaß und Montage zu Ihnen.',
     'Aufmaß und Montage übernimmt ein eingetragener Partnerbetrieb vor Ort.'),
    ('Für Aufmaß und Montage kommen unsere Partnerbetriebe in NRW zu Ihnen.',
     'Aufmaß und Montage übernimmt ein eingetragener Partnerbetrieb vor Ort.'),
    ('Unser Team in NRW misst auf und montiert bei Ihnen vor Ort.',
     'Aufmaß und Montage übernimmt ein eingetragener Partnerbetrieb vor Ort.'),
    ('Wir gestalten, unterstützen bei der Vorbereitung der Genehmigung und unser Team in NRW montiert bei Ihnen vor Ort.',
     'Wir gestalten, unterstützen bei der Vorbereitung der Genehmigung und koordinieren Bau und Montage mit eingetragenen Partnerbetrieben vor Ort.'),
    ('Genehmigung geprüft, Montage durch unser Team vor Ort.', 'Genehmigung geprüft, Montage durch eingetragene Partnerbetriebe.'),
    ('Montage und elektrischer Anschluss durch unsere Fachbetriebe,', 'Montage und elektrischer Anschluss durch eingetragene Partnerbetriebe,'),
]
LICHT_RE = [
    (re.compile(r'Ja\. Unser Team in NRW kommt für Aufmaß und Montage zu Ihnen – '),
     'Ja. Aufmaß und Montage übernimmt ein eingetragener Partnerbetrieb vor Ort – '),
    (re.compile(r'Unser Team montiert bei Ihnen in ([A-ZÄÖÜ][\wäöüß-]+)\.'),
     r'Die Montage in \1 übernimmt ein eingetragener Partnerbetrieb.'),
    (re.compile(r'Die Montage übernehmen unsere Partnerbetriebe in ([A-ZÄÖÜ][\wäöüß-]+)\.'),
     r'Die Montage in \1 übernimmt ein eingetragener Partnerbetrieb.'),
]


def bearbeiten(rel, s):
    neu = s
    art = art_fuer(rel)
    if art == 'licht' and os.path.basename(rel).startswith(('leuchtreklame-', 'aussenwerbung-')):
        for alt, ers in LICHT_ERSETZEN:
            neu = neu.replace(alt, ers)
        for muster, ers in LICHT_RE:
            neu = muster.sub(ers, neu)
    if art:
        b, k = BOX_RE.search(neu), KONTAKT_RE.search(neu)
        if b and k and b.start() > k.start():
            # Kasten steht hinter dem Kontaktblock (ältere Fassung fand <div class="cta-strip" id="kontakt"> nicht und setzte
            # ihn vor </main>) → einmal vor den Kontaktblock verschieben (Audit H-07); danach wird er dort erneuert.
            neu = neu[:b.start()] + neu[b.end():]
            k = KONTAKT_RE.search(neu)
            neu = neu[:k.start()] + box(art) + neu[k.start():]
        elif b:
            neu = BOX_RE.sub(lambda _m: box(art), neu, count=1)
        elif 'partner-hinweis' not in neu:
            pos = k.start() if k else neu.find('</main>')
            if pos > 0:
                neu = neu[:pos] + box(art) + neu[pos:]
    if FOOT_RE.search(neu):
        neu = FOOT_RE.sub(lambda _m: FOOT, neu, count=1)
    elif '<div class="foot-bottom">' in neu:
        neu = neu.replace('<div class="foot-bottom">', FOOT + '\n    <div class="foot-bottom">', 1)
    return neu


def main():
    dry = '--dry' in sys.argv
    n = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith(AUSNAHMEN):
            continue
        s = open(p, encoding='utf-8').read()
        neu = bearbeiten(rel, s)
        if neu != s:
            n += 1
            if dry:
                print('würde ändern:', rel)
            else:
                open(p, 'w', encoding='utf-8').write(neu)
    print(n, 'Seiten', 'würden geändert' if dry else 'geändert')


if __name__ == '__main__':
    main()
