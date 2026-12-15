"""Vorschaubilder (poster) von Videos erst laden, wenn das Video in die Nähe des Bildschirms kommt.

Ein poster-Attribut lädt der Browser sofort beim Seitenaufruf – auch bei preload="none" und auch, wenn das Video weit
unten steht. Gemessen (14.12.2026, Labor): Hamburg-Seite 40 KB, Leuchtreklame/Schaufenster/Fahrzeug 60–90 KB Standbild
vor allem anderen. Dieser Schritt macht aus poster="…" ein data-poster="…" (nur Videos mit preload="none") und setzt
ein kleines Skript ans Ende von <body>, das das Vorschaubild 600 px vor dem Sichtbarwerden einsetzt (ohne
IntersectionObserver sofort). Platz für das Video ist über width/height bzw. aspect-ratio reserviert – kein Sprung.
Ausnahme: Videos im ersten Bildschirm bekommen data-poster-sofort und bleiben unverändert.
Idempotent (Marker), Generatoren dürfen weiter poster="…" schreiben. Aufruf: python3 tools/seo/video_poster.py
"""
import os, re

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))).rstrip('/')
OHNE_ORDNER = {'.git', '.claude', 'node_modules', '__pycache__', 'intern', 'tools', 'admin', 'data', 'uploads', 'destadsmuur'}
A, Z = '<!-- poster:start -->', '<!-- poster:ende -->'
SKRIPT = (A + '\n<script>(function(){var vs=document.querySelectorAll("video[data-poster]");if(!vs.length)return;'
          'function setze(v){if(!v.getAttribute("poster"))v.setAttribute("poster",v.getAttribute("data-poster"));}'
          'if(!("IntersectionObserver"in window)){vs.forEach(setze);return;}'
          'var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){setze(e.target);o.unobserve(e.target);}});},{rootMargin:"600px 0px"});'
          'vs.forEach(function(v){o.observe(v);});})();</script>\n' + Z + '\n')
VIDEO = re.compile(r'<video\b[^>]*>')
BLOCK = re.compile(re.escape(A) + r'.*?' + re.escape(Z) + r'\n?', re.S)


def video_tag(m):
    t = m.group(0)
    if 'data-poster-sofort' in t or 'preload="none"' not in t: return t
    return re.sub(r'\sposter="([^"]+)"', r' data-poster="\1"', t, count=1)


def seite(s):
    neu = VIDEO.sub(video_tag, s)
    braucht = bool(re.search(r'<video\b[^>]*\bdata-poster="', neu))
    if BLOCK.search(neu):
        neu = BLOCK.sub(lambda _m: SKRIPT if braucht else '', neu, count=1)
    elif braucht and '</body>' in neu:
        i = neu.rfind('</body>')
        neu = neu[:i] + SKRIPT + neu[i:]
    return neu


def main():
    n = 0
    for d, ds, fs in os.walk(ROOT):
        rel = os.path.relpath(d, ROOT)
        if rel != '.' and rel.split(os.sep)[0] in OHNE_ORDNER: ds[:] = []; continue
        for f in fs:
            if not f.endswith('.html'): continue
            p = os.path.join(d, f)
            s = open(p, encoding='utf-8').read()
            if '<video' not in s and A not in s: continue
            neu = seite(s)
            if neu != s: open(p, 'w', encoding='utf-8').write(neu); n += 1
    print(n, 'Seiten: Video-Vorschaubilder erst bei Annäherung')


if __name__ == '__main__':
    main()
