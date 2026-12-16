"""Barrierefreiheit 2027 (WCAG 2.2 AA) und kleine Leistungs-Korrekturen – seitenweite Nachbearbeitung, idempotent.

Ergänzt tools/seo/a11y.py (main-Landmark, schwebende Elemente, Überschriftenfolge) – das wird hier nicht wiederholt.
Ändert keinen sichtbaren Text (Ausnahme: der Sprunglink „Zum Inhalt springen“, sichtbar erst beim Tab-Fokus, auf
Seiten mit Navigation, aber ohne Sprunglink), keine Preise, keine Ziele von Links (href) und kein JSON-LD.
Inhalte von <script> und <style> werden nicht angefasst.

 1. <style id="a11y-2027"> direkt nach dem Link auf css/viral-ui.css (sonst vor </head>) aus css/a11y-2027.css
    (verdichtet; feste Stelle, damit Generatoren, die Seiten aus Vorlagen erzeugen, im ersten Lauf dasselbe ergeben): Fokusrahmen
    Navy–Weiß–Navy, Sticky-Leiste außerhalb des Bildes nicht fokussierbar, Fokus nicht hinter festen Leisten,
    Kontraste, Bewegung, Zielgrößen. Bewusst kein <link>: ein weiteres render-blockierendes Stylesheet kostete im
    Labortest am Handy bis ~0,3 s LCP; der Block ist ~4 KB roh, ~1,3 KB komprimiert.
 2. Zugänglicher Name beginnt mit dem sichtbaren Text (2.5.3): Telefonlink der Navigation („0178 514 3918 anrufen“
    statt „Jetzt anrufen“), „Entdecken“-Pfeil (aria-label „Scrollen“ entfernt), Logo-Link auf bewerten.html
 3. lang="en" für englische Abschnitte (id="english") ohne eigene Sprachangabe (3.1.2)
 4. Sprunglink auf Seiten mit <nav> vor id="main-content", aber ohne Sprunglink (404.html, 500.html) (2.4.1)
 5. QR-Seiten ohne <main>: role="main" am Inhaltskasten (1.3.1)
 6. decoding="async" für Bilder mit loading="lazy" (Leistung: Dekodieren ohne den Hauptthread zu blockieren)
 7. ?v= der 2027 geänderten Skripte mindestens auf den Stand in SKRIPTE (Browser-Cache der Besucher);
    höhere Versionen bleiben, Generatoren mit älterer Version werden hier nachgezogen.

Aufruf: python3 tools/seo/a11y_2027.py   (nach den Generatoren; Platz in build_all.py: nach „umbruch“)
"""
import os, re

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))).rstrip('/')
# wie build_all.OHNE + interne/private Ordner + eigenständige Kundenseiten (build_all.EIGENSTAENDIG)
OHNE_ORDNER = {'.git', '.claude', 'node_modules', '__pycache__', 'intern', 'tools', 'admin', 'data', 'uploads', 'destadsmuur'}

CSS_DATEI = os.path.join(ROOT, 'css', 'a11y-2027.css')
CSS_BLOCK_RE = re.compile(r'<style id="a11y-2027">.*?</style>\n?', re.S)
CSS_LINK_RE = re.compile(r'<link rel="stylesheet" href="/css/a11y-2027\.css(?:\?v=\d+)?">\n?')   # frühere Testfassung
VIRAL_RE = re.compile(r'<link rel="stylesheet" href="/css/viral-ui\.css[^"]*">\n?')


def css_block():
    css = open(CSS_DATEI, encoding='utf-8').read()
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)          # Kommentare
    css = re.sub(r'\s*([{};,>])\s*', r'\1', css)              # Leerraum um Satzzeichen (nicht um + und - in calc())
    css = re.sub(r'\s+', ' ', css).replace(';}', '}').strip()
    return f'<style id="a11y-2027">{css}</style>\n'

# Skripte mit Änderungen für Barrierefreiheit (Dezember 2026, Schlüssel a11y_perf) → Mindestversion
SKRIPTE = {
    'app.js': 4, 'fertig.js': 4, 'cookie-consent.js': 5, 'assistent.js': 18, 'termin.js': 14, 'status.js': 9,
    'genehmigung.js': 4, 'ki-demo.js': 8, 'konfigurator.js': 4, 'druckcheck.js': 4, 'form-guard.js': 4,
    'fab-offset.js': 3,
}
SKRIPT_RE = re.compile(r'(<script\b[^>]*\bsrc="/(' + '|'.join(re.escape(k) for k in SKRIPTE) + r')\?v=)(\d+)(")')

SKIP = '<a href="#main-content" class="skip-link">Zum Inhalt springen</a>'
BLOCK_RE = re.compile(r'(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)', re.S | re.I)


def ausserhalb(s, fn):
    """fn nur auf HTML außerhalb von <script>/<style> anwenden."""
    teile = BLOCK_RE.split(s)
    return ''.join(t if i % 2 else fn(t) for i, t in enumerate(teile))


def text(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def tel_name(m):
    """<a … class="nav-phone" aria-label="Jetzt anrufen">…0178 514 3918</a> → aria-label beginnt mit der Nummer."""
    sichtbar = text(m.group(3))
    if not sichtbar: return m.group(0)
    return f'{m.group(1)}aria-label="{sichtbar} anrufen"{m.group(2)}{m.group(3)}</a>'


def html_teil(t):
    # 2) Name = sichtbarer Text
    t = re.sub(r'(<a\b[^>]*\bclass="nav-phone"[^>]*?)aria-label="Jetzt anrufen"([^>]*>)(.*?)</a>', tel_name, t, flags=re.S)
    t = re.sub(r'(<a\b[^>]*?)\s+aria-label="Scrollen"([^>]*>)(?=(?:(?!</a>).)*Entdecken)', r'\1\2', t, flags=re.S)
    t = re.sub(r'<a href="/" aria-label="Zur Startseite">(\s*<img\b[^>]*\balt="Masar Werbeagentur")',
               r'<a href="/" aria-label="Masar Werbeagentur – Startseite">\1', t)
    # 3) Englische Abschnitte
    t = re.sub(r'<(section|div|article)\b(?![^>]*\blang=)([^>]*\bid="english"[^>]*)>', r'<\1\2 lang="en">', t)
    # 6) Bilder unterhalb des ersten Bildschirms
    t = re.sub(r'<img\b(?![^>]*\bdecoding=)([^>]*\bloading="lazy")', r'<img\1 decoding="async"', t)
    return t


def fix(s, block):
    if '</head>' not in s or '<body' not in s: return s
    # 1) CSS-Block: immer an derselben Stelle (nach viral-ui.css, sonst vor </head>). Die Regeln, die
    #    Seiten-CSS überstimmen müssen, tragen !important – die Reihenfolge im <head> spielt dafür keine Rolle.
    s = CSS_BLOCK_RE.sub('', CSS_LINK_RE.sub('', s))
    kopf = s.find('</head>')
    m = VIRAL_RE.search(s, 0, kopf)
    i = m.end() if m else kopf
    if m and not m.group(0).endswith('\n'): block = '\n' + block
    s = s[:i] + block + s[i:]
    s = ausserhalb(s, html_teil)
    # 4) Sprunglink
    nav, haupt = re.search(r'<nav\b', s), s.find('id="main-content"')
    if 'class="skip-link"' not in s and haupt > 0 and nav and nav.start() < haupt:   # nur, wenn eine Navigation davor steht
        s = re.sub(r'(<body\b[^>]*>)', lambda m: m.group(1) + '\n' + SKIP, s, count=1)
    # 5) Landmark auf QR-Seiten
    if '<main' not in s and 'role="main"' not in s:
        s = re.sub(r'<div class="card">', '<div class="card" role="main">', s, count=1)
    # 7) Skript-Versionen
    s = SKRIPT_RE.sub(lambda m: m.group(1) + str(max(int(m.group(3)), SKRIPTE[m.group(2)])) + m.group(4), s)
    return s


def seiten(root):
    for d, ds, fs in os.walk(root):
        rel = os.path.relpath(d, root)
        ds[:] = [x for x in ds if x not in OHNE_ORDNER and not (rel == '.' and x.startswith('.')) and
                 os.path.normpath(os.path.join(rel, x)) != os.path.join('tools', 'angebot', 'privat')]
        for f in fs:
            if f.endswith('.html'): yield os.path.join(d, f)


def main():
    n = gesamt = 0
    block = css_block()
    for p in seiten(ROOT):
        gesamt += 1
        with open(p, encoding='utf-8') as fh: s = fh.read()
        t = fix(s, block)
        if t != s:
            with open(p, 'w', encoding='utf-8') as fh: fh.write(t)
            n += 1
    print(f'{n} von {gesamt} Seiten angepasst (Barrierefreiheit 2027)')


if __name__ == '__main__':
    main()
