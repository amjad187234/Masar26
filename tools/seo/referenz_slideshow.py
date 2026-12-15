"""Referenzen-Seite: automatische Slideshow im Seitenkopf (Inhaber, 15.12.2026) statt des statischen Titelbilds.

Öffentliche Fassung: nur Bilder mit dokumentierter Veröffentlichungsgrundlage
  – Oscar Jacobson, Hamburg (schriftliche Freigabe für die Website, 23.11.2026),
Der Transporter eines Baubetriebs (Kontaktdaten sichtbar) steht bewusst nicht in der Liste: schriftlicher Beleg fehlt (Inhaber, 15.12.2026).
Bilder ohne bestätigte Grundlage (Dessert-Laden „CRAVÉZ“, Burger Eat u. a.) stehen NICHT in dieser Liste. Die private
Vorschau darf zusätzliche Bilder zeigen: `bauen(slides)` ist deshalb eine Funktion, das Vorschau-Paket setzt dort eine
längere Liste ein (Skript liegt privat in intern/, nicht im Repository).

Technik: keine Bibliothek, kein externer Dienst. Markup hier, Verhalten in /referenz-slideshow.js, Stil als <style id="rs-css">.
Erstes Bild eager + fetchpriority, die übrigen per data-src erst bei Bedarf (JS). Quadratischer Rahmen mit festem
Seitenverhältnis (kein CLS). Idempotent (Marker). Aufruf: python3 tools/seo/referenz_slideshow.py
"""
import os, re, html

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
SEITE = 'referenzen.html'
A, Z = '<!-- slideshow:start -->', '<!-- slideshow:ende -->'

# (Datei ohne .webp in /referenzen/, Alt-Text, object-position)
OEFFENTLICH = [
    ('schaufensterfolie-store-hamburg-titel',
     'Schaufenster eines Stores in Hamburg vor der Eröffnung: schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ als Folienplott auf rot foliertem Glas', '50% 50%'),
    ('schaufensterfolie-store-hamburg-04',
     'Store-Front in Hamburg bei Tag: Tür, Oberlichter und Fenster werden mit roter Folie beklebt', '50% 50%'),
    ('schaufensterfolie-store-hamburg-03',
     'Montage an der Eingangstür eines Stores in Hamburg: Monteur auf der Leiter vor der rot beklebten Glasfront', '50% 40%'),
]

CSS = '''<style id="rs-css">
.hero-visual>.rs{position:relative;width:100%;max-width:min(380px,44vh);margin:0 auto;text-align:left}
.rs-fenster{position:relative;width:100%;aspect-ratio:1/1;overflow:hidden;border-radius:var(--r,14px);background:#0e2340;border:1px solid rgba(88,208,189,.22);box-shadow:0 22px 60px rgba(0,0,0,.35)}
.rs-fenster:focus-visible{outline:2px solid #58d0bd!important;outline-offset:4px!important}
.rs-folie{position:absolute;inset:0;margin:0;opacity:0;visibility:hidden;transition:opacity .9s ease,visibility 0s linear .9s}
.rs-folie.rs-an{opacity:1;visibility:visible;transition:opacity .9s ease,visibility 0s}
.rs .rs-folie img{position:absolute;inset:0;width:100%!important;height:100%!important;max-width:none!important;object-fit:cover;display:block;margin:0!important;transform:none!important;border-radius:0!important;border:0!important;box-shadow:none!important;aspect-ratio:auto!important;background:none!important}
.rs-leiste{display:flex;flex-wrap:nowrap;align-items:center;justify-content:center;gap:.4rem;margin:.8rem -24px 0;min-height:44px}
.rs-knopf{flex:none;width:44px;height:44px;padding:0;border-radius:50%;border:1px solid rgba(88,208,189,.6);background:rgba(255,255,255,.08);color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer}
.rs-knopf:hover{background:rgba(88,208,189,.22);border-color:#58d0bd}
.rs-knopf svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round;display:block}
.rs-knopf.rs-pp svg{fill:currentColor;stroke:none}
.rs-pp .rs-i-play{display:none}.rs.rs-pause .rs-pp .rs-i-play{display:block}.rs.rs-pause .rs-pp .rs-i-pause{display:none}
.rs-punkte{display:flex;align-items:center;justify-content:center;gap:0;flex-wrap:nowrap}
.rs-punkt{width:24px;height:24px;padding:0;border:0;background:none;cursor:pointer;display:flex;align-items:center;justify-content:center}
.rs-punkt::before{content:"";width:9px;height:9px;border-radius:50%;background:rgba(255,255,255,.38);transition:background .3s,transform .3s}
.rs-punkt:hover::before{background:rgba(255,255,255,.7)}
.rs-punkt[aria-current="true"]::before{background:#58d0bd;transform:scale(1.35)}
.rs-ruhig .rs-folie,.rs-ruhig .rs-folie.rs-an{transition:none}
.rs-ruhig .rs-pp{display:none}
@media (max-width:900px){.hero-visual>.rs{max-width:340px}}
@media (prefers-reduced-motion:reduce){.rs-folie,.rs-folie.rs-an{transition:none}.rs-pp{display:none}}
</style>'''

PFEIL_L = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M15 5l-7 7 7 7"/></svg>'
PFEIL_R = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M9 5l7 7-7 7"/></svg>'
PAUSE = '<svg class="rs-i-pause" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>'
PLAY = '<svg class="rs-i-play" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>'


def maße(name):
    """Pixelbreite je vorhandener Variante -> ehrliche srcset-Angaben (Platzhalter bei fehlender Datei)."""
    try:
        from PIL import Image
    except Exception:
        return [], 1080, 1080
    teile, voll = [], (1080, 1080)
    for v in ('-480', '-720', ''):
        p = os.path.join(ROOT, 'referenzen', f'{name}{v}.webp')
        if os.path.exists(p):
            with Image.open(p) as b:
                w, h = b.size
            if all(not t.endswith(f' {w}w') for t in teile): teile.append(f'/referenzen/{name}{v}.webp {w}w')
            if v == '': voll = (w, h)
    return teile, voll[0], voll[1]


def bauen(slides):
    """HTML der Slideshow für eine Liste (name, alt, position). Erstes Bild sofort, die übrigen per data-src."""
    n = len(slides)
    figs, punkte = [], []
    for i, (name, alt, pos) in enumerate(slides):
        teile, w, h = maße(name)
        srcset = ', '.join(teile) if teile else f'/referenzen/{name}.webp {w}w'
        sizes = '(max-width: 900px) 340px, 380px'
        a = html.escape(alt, quote=True)
        stil = f' style="object-position:{pos}"' if pos != '50% 50%' else ''
        if i == 0:
            img = (f'<img src="/referenzen/{name}.webp" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" alt="{a}" '
                   f'loading="eager" fetchpriority="high" decoding="async"{stil}>')
        else:
            img = (f'<img data-src="/referenzen/{name}.webp" data-srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" alt="{a}" '
                   f'decoding="async"{stil}>')
        cls = 'rs-folie rs-an' if i == 0 else 'rs-folie'
        hid = '' if i == 0 else ' aria-hidden="true"'
        figs.append(f'<figure class="{cls}" role="group" aria-roledescription="Folie" aria-label="Bild {i + 1} von {n}"{hid}>{img}</figure>')
        cur = ' aria-current="true"' if i == 0 else ''
        punkte.append(f'<button type="button" class="rs-punkt" aria-label="Bild {i + 1} von {n} anzeigen"{cur}></button>')
    return (f'{A}<div class="rs" data-rs data-intervall="5000" role="region" aria-roledescription="Bildwechsel" aria-label="Ausgewählte Projekte von Masar">'
            f'<div class="rs-fenster" tabindex="0" aria-label="Projektbilder. Pfeiltasten wechseln das Bild, die Leertaste hält den Bildwechsel an." aria-live="off">{"".join(figs)}</div>'
            f'<div class="rs-leiste">'
            f'<button type="button" class="rs-knopf rs-zurueck" aria-label="Voriges Bild">{PFEIL_L}</button>'
            f'<button type="button" class="rs-knopf rs-pp" aria-label="Bildwechsel anhalten" data-an="Bildwechsel anhalten" data-aus="Bildwechsel starten">{PAUSE}{PLAY}</button>'
            f'<button type="button" class="rs-knopf rs-weiter" aria-label="Nächstes Bild">{PFEIL_R}</button>'
            f'<div class="rs-punkte">{"".join(punkte)}</div>'
            f'</div></div>{Z}')


def einsetzen(s, slides=None):
    """Slideshow in referenzen.html einsetzen bzw. erneuern. Gibt den neuen Text zurück."""
    blk = bauen(slides or OEFFENTLICH)
    if A in s:
        s = re.sub(re.escape(A) + r'.*?' + re.escape(Z), lambda m: blk, s, count=1, flags=re.S)
    else:
        m = re.search(r'(<div class="hero-visual">\s*)<img class="hero-shot"[^>]*>', s)
        if not m: raise SystemExit('Titelbild in referenzen.html nicht gefunden')
        s = s[:m.start()] + m.group(1) + blk + s[m.end():]
    if 'id="rs-css"' in s:
        s = re.sub(r'<style id="rs-css">.*?</style>', lambda m: CSS, s, count=1, flags=re.S)
    else:
        s = s.replace('</head>', CSS + '\n</head>', 1)
    if '/referenz-slideshow.js' not in s:
        s = s.replace('<script src="/fab-offset.js', '<script src="/referenz-slideshow.js?v=1" defer></script>\n<script src="/fab-offset.js', 1)
    return s


def main():
    p = os.path.join(ROOT, SEITE)
    s = open(p, encoding='utf-8').read()
    neu = einsetzen(s)
    if neu != s: open(p, 'w', encoding='utf-8').write(neu)
    print('Referenz-Slideshow:', len(OEFFENTLICH), 'Bilder', '(geändert)' if neu != s else '(unverändert)')


if __name__ == '__main__':
    main()
