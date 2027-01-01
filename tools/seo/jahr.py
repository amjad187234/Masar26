"""Jahreszahl in der Urheberzeile des Footers: „© <Jahr> Masar Werbeagentur …“ auf allen Seiten einheitlich.

Die Footer stehen als fertiges HTML in den Seiten (Generatoren übernehmen sie aus Vorlagenseiten); dieses Werkzeug
setzt die Jahreszahl überall auf JAHR. Zum Jahreswechsel JAHR hier anheben und die Pipeline laufen lassen –
bewusst eine feste Zahl und nicht das Systemdatum, damit `build_all.py --dry` am 1. Januar nicht von selbst
Änderungen meldet. Sonst wird nichts angefasst (keine Jahreszahlen in Texten, Titeln oder Rechtsseiten).
Idempotent. Aufruf: python3 tools/seo/jahr.py   (--dry zeigt nur, was sich ändern würde)
"""
import os, re, sys

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
JAHR = 2027
ZEILE = re.compile(r'©\s*20\d\d(?=\s+Masar Werbeagentur)')
OHNE_ORDNER = {'.git', '.claude', 'node_modules', 'tools', 'docs', 'data', 'intern', 'uploads', 'tests'}


def seiten():
    out = []
    for d, ds, fs in os.walk(ROOT):
        ds[:] = [x for x in ds if x not in OHNE_ORDNER and not x.startswith('.')]
        out += [os.path.join(d, f) for f in fs if f.endswith('.html')]
    return sorted(out)


def main():
    dry = '--dry' in sys.argv
    n = 0
    for pfad in seiten():
        s = open(pfad, encoding='utf-8').read()
        neu = ZEILE.sub(f'© {JAHR}', s)
        if neu == s: continue
        n += 1
        if not dry: open(pfad, 'w', encoding='utf-8').write(neu)
    print(f'{n} Seiten ' + ('würden geändert' if dry else 'geändert'))


if __name__ == '__main__':
    main()
