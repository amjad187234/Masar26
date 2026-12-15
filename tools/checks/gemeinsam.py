"""Gemeinsame Hilfen der Prüfer in tools/checks/ (nur lesen, nichts ändern).

Öffentliche Dateien = alles, was der Webserver ausliefert: HTML-Seiten (ohne Werkzeug-, Daten- und Admin-Ordner und ohne
die eigenständige Kundenseite destadsmuur/), die Skripte im Wurzelordner und die KI-Dateien llms.txt, llms-full.txt, preise.md.
Mit MASAR_ROOT=/pfad/kopie prüfen die Skripte eine Kopie (wie alle Werkzeuge).
"""
import html, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..'))).rstrip('/')
OHNE_ORDNER = {'.git', '.claude', 'node_modules', 'tools', 'admin', 'docs', 'data', 'intern', 'uploads', 'api',
               'destadsmuur', 'videos', 'og', 'referenzen', 'fonts', 'img', 'images', 'css'}
KI_DATEIEN = ('llms.txt', 'llms-full.txt', 'preise.md')


def rel(p):
    return os.path.relpath(p, ROOT)


def html_seiten():
    out = []
    for d, ds, fs in os.walk(ROOT):
        ds[:] = sorted(x for x in ds if x not in OHNE_ORDNER and not x.startswith('.'))
        out += [os.path.join(d, f) for f in sorted(fs) if f.endswith('.html')]
    return sorted(out)


def skripte():
    return sorted(os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith('.js'))


def ki_dateien():
    return [os.path.join(ROOT, f) for f in KI_DATEIEN if os.path.exists(os.path.join(ROOT, f))]


def lies(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def zeile(s, pos):
    return s.count('\n', 0, pos) + 1


def klartext(t):
    """Tags weg, Entitäten aufgelöst, Leerraum vereinfacht (eine Zeile)."""
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t).replace('\xa0', ' ').replace(' ', ' ')
    return re.sub(r'[ \t]+', ' ', t)


class Bericht:
    """Sammelt Fehler (F) und Hinweise (H); Ausgabe wie seo_check.py."""

    def __init__(self, name):
        self.name = name; self.f = []; self.h = []

    def fehler(self, wo, text): self.f.append((wo, text))

    def hinweis(self, wo, text): self.h.append((wo, text))

    def ausgeben(self, kurz=False, max_h=60):
        for wo, t in self.f: print(f'F {wo:52} {t}')
        if not kurz:
            for wo, t in self.h[:max_h]: print(f'H {wo:52} {t}')
            if len(self.h) > max_h: print(f'H … und {len(self.h) - max_h} weitere Hinweise (--alle zeigt alle)')
        print(f'{self.name}: {len(self.f)} Fehler, {len(self.h)} Hinweise')
        return 1 if self.f else 0


def args():
    a = sys.argv[1:]
    return {'kurz': '--kurz' in a, 'alle': '--alle' in a}


def htaccess_sperre(pfad, htaccess=None):
    """Prüft, ob eine Sperrregel der .htaccess (RewriteRule … [F] oder <FilesMatch> mit „Require all denied“) den Pfad
    (z. B. „/preise.md“) mit 403 beantworten würde. Rückgabe: die sperrende Regel als Text oder None.
    Berücksichtigt RewriteCond %{REQUEST_URI} !^/…$ direkt vor der Regel (Ausnahmen). Vereinfachte Nachbildung von
    mod_rewrite – reicht für die Ausnahmen, die die Website nutzt."""
    p = htaccess or os.path.join(ROOT, '.htaccess')
    if not os.path.exists(p): return None
    pfad = '/' + pfad.lstrip('/')
    bedingungen = []
    for z in lies(p).split('\n'):
        z = z.strip()
        if z.startswith('RewriteCond '):
            bedingungen.append(z); continue
        if z.startswith('RewriteRule '):
            teile = z.split()
            muster, flags = teile[1], (teile[3] if len(teile) > 3 else '')
            bed, bedingungen = bedingungen, []
            if not re.search(r'\bF\b', flags.strip('[]').replace(',', ' ')): continue
            try:
                if not re.search(muster, pfad.lstrip('/')): continue
            except re.error:
                continue
            ausnahme = False
            for c in bed:
                m = re.match(r'RewriteCond\s+%\{REQUEST_URI\}\s+(!?)(\S+)', c)
                if not m:
                    ausnahme = True   # Bedingung auf User-Agent, Query-String, Host … – gilt nicht für normale Abrufe
                    continue
                try: treffer = re.search(m.group(2), pfad) is not None
                except re.error: continue
                if m.group(1) == '!' and treffer: ausnahme = True
                if m.group(1) == '' and not treffer: ausnahme = True
            if not ausnahme: return z
            continue
    for m in re.finditer(r'<FilesMatch "([^"]+)">(.*?)</FilesMatch>', lies(p), re.S):
        if re.search(r'Require all denied|Deny from all', m.group(2)) and re.search(m.group(1), os.path.basename(pfad)):
            return f'<FilesMatch "{m.group(1)}">'
    return None
