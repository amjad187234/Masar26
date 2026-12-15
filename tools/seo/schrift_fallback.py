"""Ausweichschriften mit angepassten Maßen gegen Layout-Sprünge beim Laden der Webfonts (CLS).
Bis Barlow/Barlow Condensed geladen sind, zeigt der Browser Arial mit size-adjust/ascent-override – Zeilen und
Umbrüche bleiben fast gleich. Werte berechnet mit fontTools (Breite eines deutschen Mustertextes, hhea-Metriken)
gegen Liberation Sans (metrisch gleich Arial): Barlow 400 → 94,4 %, Barlow Condensed 900 → 76,9 % (05.11.2026).
Seit 14.12.2026 (Messung im Browser, Chromium 158: Breite deutscher Texte Webfont / Liberation Sans bzw. Liberation Sans Bold):
- Barlow 400 → 96,3 % (gemessen an 80 echten Absätzen der Website: Barlow ist dort 2 % breiter als Arial bei 94,4 %;
  der alte Wert stammte aus einem kurzen Mustertext mit vielen Versalien).
- Barlow 600–900 eigene Ausweichschrift Arial Bold 91 % (vorher erzeugte der Browser ein künstlich fettes Arial – breiter
  als SemiBold; die Plakette im Seitenkopf der Startseite brach am Computer in zwei Zeilen und sprang beim Laden, CLS 0,015).
  91 % = gewichtet nach Gebrauch (fette Barlow-Texte zu 84 % in gemischter Schreibung, 16 % Versalien).
- Barlow Condensed wird zu 96 % in Versalien gesetzt (Überschriften, text-transform:uppercase; gezählt auf 9 Seiten).
  Arial-Versalien sind breiter als Barlow-Versalien: mit 76,9 % (Mustertext in gemischter Schreibung) waren Überschriften
  in der Ausweichschrift ~9 % breiter und brachen öfter um (z. B. H1 Leuchtreklame am Computer 4 statt 3 Zeilen).
  Jetzt 800–900 → 70 %, 100–799 (600/700) → 68 % (auf Versalien abgestimmt).
ascent/descent wie bisher aus den Barlow-Metriken (Oberlänge 1,0 em, Unterlänge 0,2 em) geteilt durch size-adjust.
Prüfung (20 Seiten × Handy/Computer, Lage aller Elemente im ersten Bildschirm mit Ausweichschrift vs. Webfont): mittlere
Verschiebung 6,2 → 4,3 px, Seitenansichten mit ≥ 2 px 14 → 9 von 40. Umbrüche an der Zeilengrenze bleiben (zwei
verschiedene Schriften passen nie genau) – Rest siehe intern/masar-2027/PERFORMANCE-MEASUREMENTS-14.12.2026.md.
1. @font-face 'Barlow Fallback' und 'Barlow Condensed Fallback' in fonts.css (Marker).
2. In allen HTML/CSS-Dateien die Fallback-Familie direkt hinter 'Barlow' bzw. 'Barlow Condensed' einsetzen. Idempotent.
Aufruf: python3 tools/seo/schrift_fallback.py
"""
import os, re
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))).rstrip('/')
OHNE = ('.git', '.claude', 'node_modules', 'tools', 'admin', 'data', 'uploads')
A, Z = '/* fallback:start */', '/* fallback:ende */'
FACES = (A + "\n@font-face{font-family:'Barlow Fallback';src:local('Arial'),local('ArialMT'),local('Liberation Sans'),local('Helvetica');"
         "size-adjust:96.3%;ascent-override:103.8%;descent-override:20.8%;line-gap-override:0%}\n"
         "@font-face{font-family:'Barlow Fallback';src:local('Arial Bold'),local('Arial-BoldMT'),local('Liberation Sans Bold'),local('Helvetica Bold');"
         "font-weight:600 900;size-adjust:91%;ascent-override:109.9%;descent-override:22%;line-gap-override:0%}\n"
         "@font-face{font-family:'Barlow Condensed Fallback';src:local('Arial Bold'),local('Arial-BoldMT'),local('Liberation Sans Bold'),local('Arial');"
         "font-weight:100 799;size-adjust:68%;ascent-override:147.1%;descent-override:29.4%;line-gap-override:0%}\n"
         "@font-face{font-family:'Barlow Condensed Fallback';src:local('Arial Bold'),local('Arial-BoldMT'),local('Liberation Sans Bold'),local('Arial');"
         "font-weight:800 900;size-adjust:70%;ascent-override:142.9%;descent-override:28.6%;line-gap-override:0%}\n" + Z)
FB = {'barlow': "'Barlow Fallback'", 'barlow condensed': "'Barlow Condensed Fallback'"}


def liste(v):
    """Fallback hinter Barlow/Barlow Condensed in einer font-family-Liste einsetzen (einzelne Namen = @font-face, bleiben)."""
    teile = [t for t in v.split(',')]
    namen = [t.strip().strip('\'"').lower() for t in teile]
    if len(teile) < 2: return v
    out = []
    for i, t in enumerate(teile):
        out.append(t)
        n = namen[i]
        if n in FB:
            nxt = namen[i + 1] if i + 1 < len(namen) else ''
            if nxt != n + ' fallback': out.append(FB[n])
    return ','.join(out)


def css(s):
    return re.sub(r"(font-family\s*:\s*)([^;}<>]*)", lambda m: m.group(1) + liste(m.group(2)), s)


def html(s):
    s = re.sub(r'(<style\b[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + css(m.group(2)) + m.group(3), s, flags=re.S)
    return re.sub(r'(style=")([^"]*)(")', lambda m: m.group(1) + css(m.group(2)) + m.group(3), s)


def main():
    n = 0
    f = os.path.join(ROOT, 'fonts.css'); s = open(f, encoding='utf-8').read()
    neu = re.sub(re.escape(A) + r'.*?' + re.escape(Z), lambda m: FACES, s, flags=re.S) if A in s else s.rstrip('\n') + '\n\n' + FACES + '\n'
    if neu != s: open(f, 'w', encoding='utf-8').write(neu); n += 1
    for d, ds, fs in os.walk(ROOT):
        rel = os.path.relpath(d, ROOT)
        if rel != '.' and rel.split(os.sep)[0] in OHNE: ds[:] = []; continue
        for name in fs:
            if not name.endswith(('.html', '.css')) or name == 'fonts.css': continue
            p = os.path.join(d, name); s = open(p, encoding='utf-8').read()
            neu = css(s) if name.endswith('.css') else html(s)
            if neu != s: open(p, 'w', encoding='utf-8').write(neu); n += 1
    print(n, 'Dateien mit Ausweichschrift')


if __name__ == '__main__':
    main()
