"""„Aus unserer Arbeit“: drei echte Projektfotos je Leistungsseite (Vertrauenssignal, wie bei den Marktführern).
Nur Fotos und Bildunterschriften aus referenzen.html. Idempotent (Marker), erzeugt 480-px-Vorschaubilder.
Aufruf: python3 tools/seo/referenzen_einbau.py
"""
import os, re
from PIL import Image

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
A, Z = '<!-- referenzen:start -->', '<!-- referenzen:ende -->'
LR = [('leuchtlogo-rund-bside-montiert-01', 'Runder Leuchtausleger an der Fassade, montiert'), ('leuchtreklame-berlin-08', 'Leuchtreklame, montiert am Eröffnungstag'), ('leuchtreklame-berlin-08', 'Fassadenschrift über einem Ladengeschäft'), ('leuchtkasten-rund-werkstatt-01', 'Runder Leuchtkasten beim Testlauf vor der Montage')]
FZ = [('fahrzeugfolierung-pflegedienst-berlin-01', 'Pflegedienst-Fahrzeug: Teilfolierung in mattem Blau mit Beschriftung'), ('fahrzeugbeschriftung-berlin-04', 'Transporter mit Seitenbeschriftung, fertig'), ('fahrzeugfolierung-berlin-01', 'Vollfolierung eines Imbisswagens')]
SF = [('schaufensterfolie-store-hamburg-01', 'Store-Front vor der Eröffnung: Oscar Jacobson, Hamburg'), ('schaufensterbeschriftung-showroom-berlin-02', 'Folienschrift für den Showroom einer Badmarke'), ('schaufensterfolie-fahrschule-01', 'Bedruckte Schaufensterfolie mit freiem Sichtfenster')]
DR = [('grossformatdruck-werkstatt-01', 'Großformatdruck'), ('imbisswagen-menuetafeln-01', 'Menütafel, Aufsteller und Blenden für einen Imbisswagen'), ('menuetafel-imbiss-montiert-01', 'Menütafel über der Theke eines Imbisses')]
MIX = [('leuchtreklame-berlin-08', 'Leuchtreklame am Eröffnungstag'), ('fahrzeugbeschriftung-berlin-04', 'Transporter mit Seitenbeschriftung'), ('schaufensterbeschriftung-showroom-berlin-02', 'Schaufensterbeschriftung für den Showroom einer Badmarke')]
SEITEN = {
    'leuchtreklame-berlin.html': ('Leuchtreklame aus unseren Projekten', LR),
    'aussenwerbung-berlin.html': ('Außenwerbung aus unseren Projekten', LR),
    'fahrzeugbeschriftung-berlin.html': ('Fahrzeugbeschriftung aus unseren Projekten', FZ),
    'lkw-beschriftung-berlin.html': ('Fahrzeuge aus unseren Projekten', FZ),
    'werbetechnik.html': ('Werbetechnik aus unseren Projekten', MIX),
    'schaufensterbeschriftung-berlin.html': ('Schaufenster aus unseren Projekten', SF),
    'fensterfolie-berlin.html': ('Fensterfolie aus unseren Projekten', SF),
    'print.html': ('Druck aus unseren Projekten', DR),
    'pvc-banner-berlin.html': ('Großformatdruck aus unseren Projekten', DR),
    # Überschriften ohne „in Berlin“: die erste Karte ist immer das Hamburger Projekt (Audit H-08)
    'werbeagentur-nrw.html': ('Beispiele aus unseren Projekten in Berlin und Hamburg', MIX),
    # werbeagentur-hamburg.html: Projekt steht dort als eigener Abschnitt direkt nach dem Kopf (tools/folien/hamburg_page.py)
    'leuchtreklame-nrw.html': ('Leuchtreklame aus unseren Projekten', LR),
    'fahrzeugbeschriftung-nrw.html': ('Fahrzeuge aus unseren Projekten', FZ),
}


def vorschau(name):
    src = os.path.join(ROOT, 'referenzen', name + '.webp'); dst = os.path.join(ROOT, 'referenzen', name + '-480.webp')
    if not os.path.exists(dst):
        im = Image.open(src).convert('RGB'); im.thumbnail((480, 480)); im.save(dst, quality=80, method=6)
    w, h = Image.open(dst).size
    return f'/referenzen/{name}-480.webp', w, h


PROJEKT = ('schaufensterfolie-store-hamburg-01', 'Projekt im Fokus: Schaufensterfolie zur Store-Eröffnung, Hamburg')   # auf jeder Seite an erster Stelle (Inhaber, 23.11.2026)
PROJEKT_LINK = '/projekt-schaufensterfolie-hamburg.html'   # Projektseite (Fallstudie); alle anderen Karten führen zu /referenzen.html


def block(titel, bilder):
    karten = ''
    bilder = [PROJEKT] + [b for b in bilder if b[0] != PROJEKT[0]][:3]   # Projekt immer zuerst, höchstens vier Karten
    for name, cap in bilder:
        url, w, h = vorschau(name)
        ziel = PROJEKT_LINK if name == PROJEKT[0] else '/referenzen.html'
        karten += (f'<figure style="margin:0;background:#fff;border:1px solid var(--border,#e0eaea);border-radius:12px;overflow:hidden">'
                   f'<a href="{ziel}" style="display:block"><img src="{url}" width="{w}" height="{h}" alt="{cap}" loading="lazy" style="width:100%;aspect-ratio:4/3;object-fit:cover;display:block"></a>'
                   f'<figcaption style="padding:.7rem .9rem;font-size:14px;color:var(--muted,#5a7070);line-height:1.5">{cap}</figcaption></figure>')
    return (f'{A}\n<section class="section" id="arbeiten" style="padding:3rem 0">\n  <div class="container">\n'
            f'    <div class="sec-head reveal" style="margin-bottom:1.2rem;text-align:center"><span class="eyebrow">Aus unserer Arbeit</span>'
            f'<h2 class="sec-title" style="font-size:clamp(1.5rem,3vw,2.2rem);">{titel}</h2></div>\n'
            f'    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem;max-width:1000px;margin:0 auto">{karten}</div>\n'
            f'    <p style="text-align:center;margin-top:1.2rem"><a href="/referenzen.html" style="color:var(--teal-ink,#177567);font-weight:700">Alle Referenzen ansehen →</a></p>\n'
            f'  </div>\n</section>\n{Z}\n')


def main():
    n = 0
    for f, (titel, bilder) in SEITEN.items():
        p = os.path.join(ROOT, f)
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read()
        blk = block(titel, bilder)
        s, k = re.subn(re.escape(A) + r'.*?' + re.escape(Z) + r'\n?', lambda m: blk, s, count=1, flags=re.S)
        if k:   # vorhandenen Block an seiner Stelle erneuern (nichts verschieben)
            open(p, 'w', encoding='utf-8').write(s); n += 1; continue
        for anker in ['<!-- lokal:start -->', '<!-- CONTACT -->']:
            if anker in s:
                i = s.index(anker); break
        else:
            m = re.search(r'<(section|div)[^>]*id="kontakt"', s)
            if not m: print('kein Anker:', f); continue
            i = m.start()
        s = s[:i] + blk + s[i:]
        open(p, 'w', encoding='utf-8').write(s); n += 1
    print(n, 'Seiten mit Referenzen')


if __name__ == '__main__':
    main()
