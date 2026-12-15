"""Maschinenlesbare Dateien für KI-Assistenten – idempotent, am Ende der Pipeline.

1. llms.txt         – der Abschnitt „## Preise …“ wird aus der zentralen Preisquelle tools/preise/preisliste.json
                      erzeugt (Preise nur dort pflegen); die Zeile „- Stand: …“ im Kopf nennt das Datum der letzten
                      inhaltlichen Änderung laut sitemap.xml und den Preisstand. Alles andere in llms.txt ist handgepflegt.
2. preise.md        – Preisliste als reiner Text aus derselben Quelle, je Zeile mit netto, brutto und der Leistungsseite.
3. llms-full.txt    – Kopf von llms.txt + Einsatzgebiete + Preise + der sichtbare Text der wichtigsten Seiten in einer Datei.
                      Aufrufe/Navigation (Angebotsformular, „Ratgeber & Leistungen“, Knöpfe) entfallen, Absätze, die auf
                      mehreren Seiten wortgleich stehen (z. B. „Wer was ausführt …“), stehen nur beim ersten Vorkommen.
4. <link rel="alternate"> im <head> von Startseite, Leistungen und Über uns,
   damit Assistenten die Dateien über einen Link finden (nicht über geratene Pfade).
Es werden keine Inhalte erfunden: alles stammt aus llms.txt, der Preisquelle und den vorhandenen Seiten.
Aufruf: python3 tools/seo/ki_dateien.py
"""
import os, re, sys, html

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'preise'))
import preise as PREISE   # noqa: E402

BASE = 'https://masar-werbeagentur.de/'
SEITEN = ['index.html', 'ueber-uns.html', 'leistungen.html', 'einsatzgebiete.html', 'referenzen.html',
          'werbetechnik.html', 'schilder-berlin.html', 'leuchtreklame-berlin.html', 'schaufensterbeschriftung-berlin.html',
          'schaufensterfolie-store-eroeffnung.html', 'fahrzeugbeschriftung-berlin.html', 'lkw-beschriftung-berlin.html',
          'praxisbeschilderung-berlin.html', 'kanzleischild-berlin.html', 'fensterfolie-berlin.html', 'sichtschutzfolie-berlin.html',
          'pvc-banner-berlin.html', 'textildruck-berlin.html', 'express-druck-berlin.html', 'print.html',
          'messebeschriftung-berlin.html', 'grafikdesign-berlin.html', 'webdesign-berlin.html',
          'werbetechnik-berlin-wedding.html', 'werbeagentur-nrw.html', 'werbeagentur-hamburg.html',
          'projekt-schaufensterfolie-hamburg.html', 'werbeprojekte-filialisten.html',
          'genehmigungs-check.html', 'impressum.html']
LINKS = ('<link rel="alternate" type="text/plain" href="/llms.txt" title="Masar Werbeagentur – Überblick für KI-Assistenten">\n'
         '<link rel="alternate" type="text/markdown" href="/preise.md" title="Masar Werbeagentur – Preisliste als Text">\n'
         '<link rel="alternate" type="text/plain" href="/llms-full.txt" title="Masar Werbeagentur – alle Kerninhalte in einer Datei">\n')
LINK_ALT = re.compile(r'<link rel="alternate" type="text/(?:markdown|plain)" href="/(?:llms\.txt|preise\.md|llms-full\.txt)"[^>]*>\n?')
KOPF_SEITEN = ['index.html', 'leistungen.html', 'ueber-uns.html']
FIRMA_ZEILE = 'Masar Werbeagentur, Bristolstraße 19E, 13349 Berlin · Telefon/WhatsApp 0178 514 3918 · info@masar-werbeagentur.de'
# Abschnitte ohne eigenen Inhalt (Aufruf zum Formular, Linklisten) – in llms-full.txt weggelassen
OHNE_ABSCHNITT = ('Kostenloses Angebot anfordern', 'Ratgeber & Leistungen')
WIEDERHOLT_AB = 60   # Zeichen: längere Absätze nur beim ersten Vorkommen


def lies(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


def schreibe(p, s):
    ziel = os.path.join(ROOT, p)
    alt = open(ziel, encoding='utf-8').read() if os.path.exists(ziel) else None
    if alt != s:
        open(ziel, 'w', encoding='utf-8').write(s)
        print('geschrieben', p)


def text(seite):
    s = lies(seite)
    titel = html.unescape(re.search(r'<title>(.*?)</title>', s, re.S).group(1)).strip()
    m = re.search(r'<main\b.*?</main>', s, re.S)
    b = m.group(0) if m else re.search(r'<body.*?</body>', s, re.S).group(0)
    b = re.sub(r'<!--.*?-->', '', b, flags=re.S)
    # FAQ-Fragen stehen in <button class="faq-q"> – als Frage behalten, bevor alle Knöpfe entfallen
    b = re.sub(r'<button[^>]*class="[^"]*faq-q[^"]*"[^>]*>(.*?)</button>', lambda m: '\n\n**' + re.sub(r'<[^>]+>', ' ', m.group(1)).strip() + '**\n\n', b, flags=re.S)
    # Knopf-Links (Aufrufe wie „Angebot anfordern“) sind kein Inhalt
    b = re.sub(r'<a\b[^>]*class="[^"]*\bbtn[^"]*"[^>]*>.*?</a>', ' ', b, flags=re.S)
    for tag in ('script', 'style', 'nav', 'header', 'footer', 'form', 'svg', 'noscript', 'select', 'button', 'picture', 'video', 'details'):
        b = re.sub(rf'<{tag}\b.*?</{tag}>', ' ', b, flags=re.S)
    b = re.sub(r'<h1[^>]*>(.*?)</h1>', lambda m: '\n\n### ' + m.group(1) + '\n\n', b, flags=re.S)
    b = re.sub(r'<h[23][^>]*>(.*?)</h[23]>', lambda m: '\n\n#### ' + m.group(1) + '\n\n', b, flags=re.S)
    b = re.sub(r'<h[456][^>]*>(.*?)</h[456]>', lambda m: '\n\n**' + m.group(1).strip() + '**\n\n', b, flags=re.S)
    b = re.sub(r'<li[^>]*>', '\n- ', b)
    b = re.sub(r'</(p|div|section|tr|ul|ol|table|dd|dt)>', '\n', b)
    b = re.sub(r'<br\s*/?>', '\n', b)
    b = html.unescape(re.sub(r'<[^>]+>', ' ', b)).replace('\xa0', ' ')
    zeilen, aus = [re.sub(r'[ \t]+', ' ', z).strip() for z in b.split('\n')], []
    weg = False
    for z in zeilen:
        if z.startswith(('### ', '#### ')):
            weg = z.split(' ', 1)[1].strip() in OHNE_ABSCHNITT
        if weg: continue
        if not z:
            if aus and aus[-1] != '': aus.append('')
            continue
        if len(z) < 3 or z in ('→', '✦', '-'): continue
        if aus and z == aus[-1]: continue
        aus.append(z)
    return titel, '\n'.join(aus).strip()


def ohne_wiederholung(t, gesehen):
    """Längere Absätze, die schon auf einer früheren Seite standen, weglassen (Überschriften und Preise bleiben)."""
    aus = []
    for z in t.split('\n'):
        schluessel = z.lstrip('- ').strip()
        if len(schluessel) >= WIEDERHOLT_AB and not z.startswith(('#', '**')):
            if schluessel in gesehen: continue
            gesehen.add(schluessel)
        if z == '' and aus and aus[-1] == '': continue
        aus.append(z)
    return '\n'.join(aus).strip()


def sitemap_stand():
    """Neuestes <lastmod> in sitemap.xml als TT.MM.JJJJ (letzte inhaltliche Änderung, siehe sitemap_lastmod.py)."""
    try: x = lies('sitemap.xml')
    except OSError: return None
    d = sorted(re.findall(r'<lastmod>(\d{4}-\d{2}-\d{2})', x))
    if not d: return None
    j, m, t = d[-1].split('-')
    return f'{t}.{m}.{j}'


def llms_aktualisieren(llms, daten):
    """Preis-Abschnitt aus der Preisquelle, Stand-Zeile im Kopf."""
    abschnitt = PREISE.llms_abschnitt(daten)
    m = re.search(r'\n## Preise.*?(?=\n## )', llms, re.S)
    if m: llms = llms[:m.start()] + '\n' + abschnitt + '\n' + llms[m.end():]
    stand = sitemap_stand()
    if stand:
        zeile = f'- Stand: {stand} (letzte inhaltliche Änderung der Website laut sitemap.xml); Preise Stand {PREISE.stand_datum(daten)}'
        kopf, rest = llms.split('\n## ', 1)
        if re.search(r'^- Stand: .*$', kopf, re.M): kopf = re.sub(r'^- Stand: .*$', lambda _m: zeile, kopf, count=1, flags=re.M)
        else: kopf = kopf.rstrip('\n') + '\n' + zeile + '\n'
        llms = kopf + '\n## ' + rest
    return llms


def main():
    daten = PREISE.laden()
    fehler = PREISE.pruefen(daten)
    if fehler: raise SystemExit('Preisquelle fehlerhaft: ' + '; '.join(fehler))
    llms = lies('llms.txt')
    # Verweis in llms.txt (einmalig)
    hinweis = ('- Maschinenlesbar: Preisliste als Text https://masar-werbeagentur.de/preise.md · '
               'alle Kerninhalte in einer Datei https://masar-werbeagentur.de/llms-full.txt')
    if 'llms-full.txt' not in llms:
        llms = llms.replace('\n\n## Preise', '\n' + hinweis + '\n\n## Preise', 1)
    llms = llms_aktualisieren(llms, daten)
    schreibe('llms.txt', llms)
    kopf = llms.split('\n## ', 1)[0].rstrip()
    m = re.search(r'\n(## Preise.*?)(?=\n## )', llms, re.S)
    preise = PREISE.preise_md(daten, FIRMA_ZEILE) + '\n\n' + (
              '## Hinweise\n\n'
              '- „ab“-Preise sind Einstiegspreise; das verbindliche Angebot ist ein Festpreis nach Fotos oder Aufmaß, Entwurf inklusive.\n'
              '- Anfrage: https://masar-werbeagentur.de/#kontakt · kostenlose Beratung: https://masar-werbeagentur.de/termin.html\n')
    schreibe('preise.md', preise)
    e = re.search(r'\n(## Einsatzgebiete.*?)(?=\n## )', llms, re.S)   # Einsatzgebiete (Städte) stehen auch in der Volltext-Datei
    teile = [kopf, ''] + ([e.group(1).strip(), ''] if e else []) + [m.group(1).strip(), '',
             '## Inhalte der wichtigsten Seiten', '',
             'Der folgende Text ist der sichtbare Inhalt der Seiten von masar-werbeagentur.de, zusammengefasst in einer Datei. '
             'Absätze, die auf mehreren Seiten wortgleich stehen, erscheinen nur beim ersten Vorkommen.', '']
    gesehen = set()
    for seite in SEITEN:
        if not os.path.exists(os.path.join(ROOT, seite)): continue
        titel, t = text(seite)
        url = BASE + ('' if seite == 'index.html' else seite)
        teile += ['---', '', f'## {titel}', '', f'URL: {url}', '', ohne_wiederholung(t, gesehen), '']
    schreibe('llms-full.txt', '\n'.join(teile).rstrip() + '\n')
    for seite in KOPF_SEITEN:
        s = lies(seite)
        neu = LINK_ALT.sub('', s)
        neu = neu.replace('</head>', LINKS + '</head>', 1)
        if neu != s: schreibe(seite, neu)


if __name__ == '__main__':
    main()
