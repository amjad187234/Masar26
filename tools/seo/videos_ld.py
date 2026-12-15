"""VideoObject (JSON-LD) für die Projekt- und Erklärvideos – auf jeder Seite, die das Video zeigt.

Erfasst werden nur Videos mit echtem Vorschaubild (…webp neben der .mp4) aus der festen Liste VIDEOS unten;
gefunden werden sie über <source src="/videos/…mp4"> bzw. <a href="/videos/…mp4" data-video> (Referenzen).
Beschreibungen ehrlich: Bei Projekten steht nur, was belegt ist (CLAUDE.md, sichtbarer Text der Seite) – keine Aussage,
wer montiert hat; der KI-Erklärfilm ist als Erklärfilm mit KI-erzeugten Bildern gekennzeichnet (kein Kundenprojekt).
uploadDate = Tag, an dem das Video auf die Website kam (Git-Historie / CLAUDE.md).

Der Block steht im <head> als <script type="application/ld+json" id="video-ld"> und wird bei jedem Lauf neu geschrieben
(idempotent; Seiten ohne passendes Video verlieren einen alten Block). Aufruf: python3 tools/seo/videos_ld.py [--dry]
"""
import json, os, re, sys

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
BASIS = 'https://masar-werbeagentur.de'
IDENTITY = BASIS + '/#identity'
OHNE_ORDNER = {'.git', '.claude', 'node_modules', 'tools', 'admin', 'docs', 'data', 'intern', 'uploads', 'api',
               'destadsmuur', 'qr', 'videos', 'og', 'referenzen', 'fonts', 'img', 'images', 'css', 'js'}
BLOCK = re.compile(r'\n?<script type="application/ld\+json" id="video-ld">.*?</script>', re.S)

VIDEOS = {
    'folienplott-store-hamburg.mp4': {
        'name': 'Folienplott „Opening Soon“ – Store-Eröffnung Oscar Jacobson, Hamburg',
        'description': 'Store-Eröffnung in Hamburg: Vor der Eröffnung des Stores von Oscar Jacobson wurde die komplette Front foliert – '
                       'rote, lichtdurchlässige Folie auf allen Scheiben, Logo, „Opening Soon“ und Webadresse als Folienplott. '
                       'Im Video wird die Übertragungsfolie abgezogen, die Schrift bleibt auf dem Glas. Ein Projekt der Masar Werbeagentur.',
        'uploadDate': '2026-11-23', 'duration': 'PT14S'},
    'leuchtkasten-speisekarte-burgereat.mp4': {
        'name': 'Vom Druck zum Leuchtkasten – Speisekarte für Burger Eat',
        'description': 'Für Burger Eat hat die Masar Werbeagentur die Speisekarte gestaltet und das Projekt umgesetzt: zwei Leuchtkästen '
                       'am Eingang, ein runder Leuchtausleger an der Fassade und laminierte Karten im Format A3. Im Video: Druck in der '
                       'Partnerwerkstatt, Aufziehen mit dem Rakel, Glätten mit Heißluft und der fertige Leuchtkasten (Hochformat).',
        'uploadDate': '2026-12-02', 'duration': 'PT19S'},
    'leuchtkasten-speisekarte-burgereat-quer.mp4': {
        'name': 'Vom Druck zum Leuchtkasten – Speisekarte für Burger Eat (Querformat)',
        'description': 'Für Burger Eat hat die Masar Werbeagentur die Speisekarte gestaltet und das Projekt umgesetzt: zwei Leuchtkästen '
                       'am Eingang, ein runder Leuchtausleger an der Fassade und laminierte Karten im Format A3. Im Video: Druck in der '
                       'Partnerwerkstatt, Aufziehen mit dem Rakel, Glätten mit Heißluft und der fertige Leuchtkasten (Querformat).',
        'uploadDate': '2026-12-02', 'duration': 'PT19S'},
    'anfrage-assistent-demo.mp4': {
        'name': 'Anfrage-Assistent von masar-werbeagentur.de – Bildschirmaufnahme',
        'description': 'Bildschirmaufnahme des Anfrage-Assistenten auf masar-werbeagentur.de: Eine Anfrage wird mit Beispielangaben '
                       'Schritt für Schritt aufgenommen – Leistung, Auswahl, Details, Zeit und Ort, Kontakt. Es wird nichts gesendet.',
        'uploadDate': '2026-11-27', 'duration': 'PT34S'},
    'ki-arztpraxen-film.mp4': {
        'name': 'Erklärfilm: Digitaler Assistent für Arztpraxen',
        'description': 'Erklärfilm (Bilder mit KI erzeugt, Beispieldaten, kein Kundenprojekt): Das Praxistelefon klingelt, während am '
                       'Tresen jemand wartet. Ein digitaler Assistent nimmt Terminwünsche und Rezeptanfragen schriftlich auf, das '
                       'Praxisteam entscheidet. Keine medizinische Beratung – im Notfall 112.',
        'uploadDate': '2026-11-29', 'duration': 'PT23S'},
}
FUND = re.compile(r'(?:<source\b[^>]*\bsrc|<a\b[^>]*\bhref)="/videos/([a-z0-9-]+\.mp4)"')


def seiten():
    out = []
    for d, ds, fs in os.walk(ROOT):
        ds[:] = [x for x in ds if x not in OHNE_ORDNER and not x.startswith('.')]
        out += [os.path.join(d, f) for f in fs if f.endswith('.html')]
    return sorted(out)


def objekt(datei, info):
    stamm = datei[:-4]
    o = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': info['name'], 'description': info['description'],
         'thumbnailUrl': f'{BASIS}/videos/{stamm}.webp', 'contentUrl': f'{BASIS}/videos/{datei}',
         'uploadDate': info['uploadDate'], 'duration': info['duration'], 'inLanguage': 'de-DE',
         'publisher': {'@id': IDENTITY}}
    return o


def main():
    dry = '--dry' in sys.argv
    n = 0
    for pfad in seiten():
        s = open(pfad, encoding='utf-8').read()
        if '</head>' not in s: continue
        kopf, rumpf = s.split('</head>', 1)
        gefunden = []
        for m in FUND.finditer(rumpf):
            v = m.group(1)
            if v in VIDEOS and v not in gefunden and os.path.exists(os.path.join(ROOT, 'videos', v[:-4] + '.webp')):
                gefunden.append(v)
        ohne = BLOCK.sub('', kopf)
        if gefunden:
            daten = [objekt(v, VIDEOS[v]) for v in gefunden]
            block = ('\n<script type="application/ld+json" id="video-ld">\n'
                     + json.dumps(daten if len(daten) > 1 else daten[0], ensure_ascii=False, indent=2) + '\n</script>')
            kopf_neu = ohne.rstrip('\n') + block + '\n'
        else:
            kopf_neu = ohne
        neu = kopf_neu + '</head>' + rumpf
        if neu != s:
            n += 1
            print(f'  {os.path.relpath(pfad, ROOT)}: {", ".join(gefunden) or "Block entfernt"}')
            if not dry: open(pfad, 'w', encoding='utf-8').write(neu)
    print(f'{n} Seiten mit VideoObject ' + ('würden geändert' if dry else 'geändert'))


if __name__ == '__main__':
    main()
