"""Referenzen-Seite: automatische Slideshow im Seitenkopf (Inhaber, 15.12.2026) statt des statischen Titelbilds.

Öffentliche Fassung (Inhaber, 15.12.2026: „alle Arbeiten zeigen“, LivePhysio gleich nach Oscar Jacobson; Juwelier entfernt)
  – Oscar Jacobson, Hamburg (schriftliche Freigabe für die Website, 23.11.2026),
Der Transporter eines Baubetriebs (Kontaktdaten sichtbar) steht bewusst nicht in der Liste: schriftlicher Beleg fehlt (Inhaber, 15.12.2026).
Bilder ohne bestätigte Grundlage (CRAVÉZ „CRAVÉZ“, Burger Eat u. a.) stehen NICHT in dieser Liste. Die private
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
AH, ZH = '<!-- slideshow-home:start -->', '<!-- slideshow-home:ende -->'

# (Datei ohne .webp in /referenzen/, Alt-Text, object-position)
OEFFENTLICH = [
    ('schaufensterfolie-store-hamburg-titel', 'Schaufenster eines Stores vor der Eröffnung: schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ als Folienplott auf rot foliertem Glas', '50% 50%'),
    ('praxis-schaufenster-berlin-02', 'Fertig beklebte Schaufensterfront von LivePhysio in Berlin: bedruckte Folien, Logo-Blenden und Milchglas', '50% 50%'),
    ('fotowand-event-peec-berlin-01', 'Weiße, frei stehende Fotowand von Peec AI mit rundem Ausschnitt und der Zeile „Find what you’re searching for“, aufgestellt vor Holzhütten', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-01', 'Roter Kleinwagen von Spandovia Pflege mit matt blau foliertem Heck und weißer Beschriftung: Logo, Telefonnummer und Website', '50% 50%'),
    ('aiyara-vorher-01', 'So sah das Geschäft von Aiyara Thai Massage in Berlin vorher aus: graue Fassade, Milchglas am Schaufenster, einfache Tür', '50% 50%'),
    ('aiyara-entwurf-01', 'Entwurfsblatt für Aiyara Thai Massage: alle Scheiben mit Maßen und Motiven – die Simulation vor der Umsetzung', '50% 50%'),
    ('aiyara-front-01', 'Schaufenster und Tür von Aiyara Thai Massage in Berlin nach der Umsetzung: weißer Folienplott mit Elefanten-Logo, bedruckte Oberlichter und Türfolie', '50% 50%'),
    ('leuchtreklame-berlin-01', 'Leuchtendes Logo und beleuchtete Thekenfront von CRAVÉZ (Dessert Bar) in Berlin', '50% 50%'),
    ('cafe-de-sammont-folie-02', 'Café De Sammont bei Nacht: großflächig bedruckte Fensterfolien mit Brunch-, Açaí- und Matcha-Motiven', '50% 50%'),
    ('leuchtlogo-rund-burgereat-montiert-01', 'Ladenfront von „Burger Eat“ bei Nacht: runder Leuchtausleger mit Logo und beleuchtete Speisekarten', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-04', 'Weißer Transporter mit schwarzer Beschriftung: Firmenlogo, Leistungsliste und Kontaktdaten auf der Seitenwand', '50% 50%'),
    ('leuchtreklame-berlin-08', 'Fassadenbeschriftung des Sacher Barbershops in Berlin am Eröffnungstag', '50% 50%'),
    ('schaufensterbeschriftung-pflegedienst-berlin-01', 'Weiße Fensterbeschriftung von Galileo, einem ambulanten Pflegedienst: Logo und Firmenname am Fenster, Öffnungszeiten an der Tür', '50% 50%'),
    ('buchstaben-3d-innen-01', 'Grüne 3D-Buchstaben aus Acryl über einem Saaleingang, montiert', '50% 50%'),
    ('leuchtlogo-rund-bside-montiert-01', 'Runder, leuchtender Ausleger mit dem Logo einer Eventlocation an einer Betonfassade', '50% 50%'),
    ('fahrzeugfolierung-berlin-01', 'Vollflächig folierter Imbisswagen für italienische Küche', '50% 50%'),
    ('oscar-jacobson-store-schriftzug-02', 'Schriftzug „Oscar Jacobson“ auf dem Schaufenster eines Stores in Hamburg, im Hintergrund die beleuchtete Einkaufsstraße', '50% 50%'),
    ('schaufensterbeschriftung-showroom-berlin-01', 'Showroom einer Badmarke in Berlin: weiße Schrift und Logo auf beiden Schaufenstern und der Tür', '50% 50%'),
    ('aiyara-fenster-logo-01', 'Weißer Folienplott mit Elefanten-Logo, Schriftzug, Telefonnummer und Website auf der Scheibe', '50% 50%'),
    ('leuchtkasten-speisekarte-burgereat-01', 'Hochformatiger Leuchtkasten mit beleuchteter Speisekarte „Unsere Burger“', '50% 50%'),
    ('schaufensterfolie-fahrschule-01', 'Fahrschule in Berlin: bedruckte Schaufensterfolie mit freiem Sichtfenster in der Mitte', '50% 50%'),
    ('digital-signage-berlin-02', 'Menü-Bildschirme und Logo eines Cafés – Inhalte von Masar gestaltet', '50% 50%'),
    ('praxis-schaufenster-berlin-01', 'LivePhysio, Berlin: bei der Montage der Folien am Schaufenster', '50% 50%'),
    ('cafe-de-sammont-folie-01', 'Bedruckte Folien mit Matcha-, Açaí- und Kaffee-Motiven an der Glastür und den Fenstern eines Cafés', '50% 50%'),
    ('leuchtreklame-berlin-05', 'Hinterleuchtetes Logoschild des Sacher Barbershops an einer Innenwand in Berlin', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-03', 'Fertige Fahrzeugbeschriftung mit Leistungsübersicht an der Seitenwand', '50% 50%'),
    ('schaufensterfolie-store-hamburg-04', 'Store-Front bei Tag: Tür, Oberlichter und Fenster werden mit roter Folie beklebt', '50% 50%'),
    ('leuchtlogo-rund-burgereat-montiert-02', 'Runder Leuchtausleger „Burger Eat“ an der Hausfassade, darunter zwei beleuchtete Speisekarten', '50% 50%'),
    ('menuetafel-imbiss-montiert-01', 'Menütafel über der Theke eines Imbisses, fertig montiert', '50% 50%'),
    ('schaufensterfolie-store-hamburg-01', 'Rot leuchtende Schaufensterfront bei Nacht: Logo „Oscar Jacobson“ und „Opening Soon“ auf den Fenstern', '50% 50%'),
    ('leuchtreklame-berlin-07', 'Leuchtbuchstaben, vor der Montage aufgebaut und geprüft', '50% 50%'),
    ('fahrzeugfolierung-berlin-02', 'Auf die Klappe eines Imbisswagens folierte Speisekarte', '50% 50%'),
    ('leuchtlogo-rund-bside-01', 'Runder, beleuchteter Ausleger mit dem Logo einer Eventlocation beim Lichttest', '50% 50%'),
    ('digital-signage-berlin-01', 'Fünf digitale Menütafeln über einer Café-Theke, Inhalte von Masar gestaltet', '50% 50%'),
    ('speisekarte-a3-laminiert-burgereat-01', 'Speisekarten von Burger Eat im Format A3, von Masar gestaltet und als laminierte Karten umgesetzt', '50% 50%'),
    ('schaufensterbeschriftung-berlin-01', 'Vollflächig bedruckte Front eines Kiosks', '50% 50%'),
]

# Bildunterschrift (Titel, Art) für die breite Fassung; „contain“ = Bild ohne Beschnitt (Entwurfsblatt)
INFO = {
    'schaufensterfolie-store-hamburg-titel': ('Oscar Jacobson', 'Schaufensterfolie'),
    'praxis-schaufenster-berlin-02': ('LivePhysio', 'Schaufenster & Folien'),
    'fotowand-event-peec-berlin-01': ('Peec AI', 'Fotowand für ein Event'),
    'fahrzeugfolierung-pflegedienst-berlin-01': ('Spandovia Pflege', 'Fahrzeugfolierung & Beschriftung'),
    'aiyara-vorher-01': ('Aiyara Thai Massage', 'Vorher'),
    'aiyara-entwurf-01': ('Aiyara – vorab simuliert', 'Entwurf · Simulation'),
    'aiyara-front-01': ('Aiyara Thai Massage', 'Nachher · Schaufenster & Folien'),
    'leuchtreklame-berlin-01': ('CRAVÉZ Dessert Bar', 'Leuchtreklame'),
    'cafe-de-sammont-folie-02': ('Café De Sammont', 'Schaufensterfolie'),
    'leuchtlogo-rund-burgereat-montiert-01': ('Burger Eat', 'Leuchtausleger & Leuchtkästen'),
    'fahrzeugbeschriftung-berlin-04': ('Transporter eines Bauunternehmens', 'Fahrzeugbeschriftung'),
    'leuchtreklame-berlin-08': ('Sacher Barbershop', 'Fassadenbeschriftung'),
    'schaufensterbeschriftung-pflegedienst-berlin-01': ('Galileo', 'Fensterbeschriftung'),
    'buchstaben-3d-innen-01': ('3D-Buchstaben', 'Innenbeschriftung'),
    'leuchtlogo-rund-bside-montiert-01': ('Eventlocation in Berlin-Wedding', 'Leuchtausleger'),
    'fahrzeugfolierung-berlin-01': ('Imbisswagen', 'Vollfolierung'),
    'oscar-jacobson-store-schriftzug-02': ('Oscar Jacobson', 'Schriftzug am Store'),
    'schaufensterbeschriftung-showroom-berlin-01': ('Showroom einer Badmarke', 'Schaufensterbeschriftung'),
    'aiyara-fenster-logo-01': ('Aiyara Thai Massage', 'Folienplott · Nahaufnahme'),
    'leuchtkasten-speisekarte-burgereat-01': ('Burger Eat', 'Leuchtkasten mit Speisekarte'),
    'schaufensterfolie-fahrschule-01': ('Fahrschule in Berlin', 'Schaufensterfolie'),
    'digital-signage-berlin-02': ('Café mit Menü-Bildschirmen', 'Digital Signage'),
    'praxis-schaufenster-berlin-01': ('LivePhysio', 'Montage vor Ort'),
    'cafe-de-sammont-folie-01': ('Café De Sammont', 'Tür- und Fensterfolien'),
    'leuchtreklame-berlin-05': ('Sacher Barbershop', 'Hinterleuchtetes Logo'),
    'fahrzeugbeschriftung-berlin-03': ('Transporter eines Bauunternehmens', 'Seitenbeschriftung'),
    'schaufensterfolie-store-hamburg-04': ('Oscar Jacobson', 'Folie bei Tag'),
    'leuchtlogo-rund-burgereat-montiert-02': ('Burger Eat', 'Leuchtausleger an der Fassade'),
    'menuetafel-imbiss-montiert-01': ('Imbiss in Berlin', 'Menütafel'),
    'schaufensterfolie-store-hamburg-01': ('Oscar Jacobson', 'Store-Front bei Nacht'),
    'leuchtreklame-berlin-07': ('Leuchtbuchstaben', 'Vor der Montage'),
    'fahrzeugfolierung-berlin-02': ('Imbisswagen', 'Folierte Menütafel'),
    'leuchtlogo-rund-bside-01': ('Eventlocation in Berlin-Wedding', 'Lichttest'),
    'digital-signage-berlin-01': ('Menü-Bildschirme', 'Digital Signage'),
    'speisekarte-a3-laminiert-burgereat-01': ('Burger Eat', 'Speisekarten gestaltet'),
    'schaufensterbeschriftung-berlin-01': ('Kiosk', 'Vollflächig bedruckt'),
}
CONTAIN = {'aiyara-entwurf-01'}

CSS = '''<style id="rs-css">
.hero-visual>.rs{position:relative;width:100%;max-width:min(380px,44vh);margin:0 auto;text-align:left}
.rs-fenster{position:relative;width:100%;aspect-ratio:1/1;overflow:hidden;border-radius:var(--r,14px);background:#0e2340;border:1px solid rgba(88,208,189,.22);box-shadow:0 22px 60px rgba(0,0,0,.35)}
.rs-fenster:focus-visible{outline:2px solid #58d0bd!important;outline-offset:4px!important}
.rs-folie{position:absolute;inset:0;margin:0;opacity:0;visibility:hidden;transition:opacity .9s ease,visibility 0s linear .9s}
.rs-folie.rs-an{opacity:1;visibility:visible;transition:opacity .9s ease,visibility 0s}
.rs .rs-folie img{position:absolute;inset:0;width:100%!important;height:100%!important;max-width:none!important;object-fit:cover;display:block;margin:0!important;border-radius:0!important;border:0!important;box-shadow:none!important;aspect-ratio:auto!important;background:none!important}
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
.rs-folie img{transform:none}
.rs-breit .rs-fenster{border-radius:22px;box-shadow:0 30px 70px rgba(19,46,80,.28);border:0}
.rs-breit .rs-folie img{transform:scale(1.001);transition:transform 7s ease-out}
.rs-breit .rs-folie.rs-an img{transform:scale(1.08)}
.rs-breit .rs-folie{overflow:hidden;background:#0e2340}
.rs-breit .rs-folie::before{content:"";position:absolute;inset:-28px;background:var(--rs-bg,none) center/cover no-repeat;filter:blur(26px) brightness(.62) saturate(1.2);z-index:0}
.rs-breit .rs-folie img{object-fit:contain!important;z-index:1}
.rs-breit .rs-contain::before{display:none}
.rs-breit .rs-contain img{background:#d9d9d6;transform:none!important}
.rs-cap{position:absolute;left:0;right:0;bottom:0;z-index:2;display:flex;flex-direction:column;align-items:flex-start;gap:.35rem;padding:3.2rem 1.5rem 1.2rem;background:linear-gradient(to top,rgba(8,20,38,.86) 0%,rgba(8,20,38,.45) 55%,rgba(8,20,38,0) 100%);color:#fff;opacity:0;transform:translateY(12px);transition:opacity .6s ease .3s,transform .6s ease .3s;pointer-events:none}
.rs-folie.rs-an .rs-cap{opacity:1;transform:none}
.rs-cap strong{font-family:'Barlow Condensed','Barlow Condensed Fallback',sans-serif;font-weight:800;font-size:clamp(1.3rem,2.6vw,2rem);letter-spacing:.4px;text-transform:uppercase;line-height:1.1}
.rs-tag{display:inline-block;background:#58d0bd;color:#0e2340;font-size:11.5px;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;padding:4px 10px;border-radius:99px}
.rs-viele .rs-punkte{display:none}.rs-viele .rs-zaehler{margin-left:.8rem}
.rs-zaehler{margin-left:.6rem;font-size:13px;font-weight:700;letter-spacing:.5px;color:#5a7070;font-variant-numeric:tabular-nums;min-width:3.6em}
.rs-bar{height:3px;background:rgba(19,46,80,.12);border-radius:3px;margin-top:.9rem;overflow:hidden}
.rs-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#58d0bd,#177567)}
@keyframes rsBar{from{width:0}to{width:100%}}
.hero-visual .rs-zaehler{display:none}
@media (max-width:700px){.rs-cap{padding:2.4rem 1rem .9rem}.rs-breit .rs-zaehler{margin-left:.3rem}}
@media (prefers-reduced-motion:reduce){.rs-breit .rs-folie img,.rs-breit .rs-folie.rs-an img{transform:none;transition:none}.rs-cap{transition:none}.rs-bar i{animation:none!important}}
.rs-ruhig .rs-pp{display:none}
@media (max-width:900px){.hero-visual>.rs{max-width:340px}}
.rs-breit{width:100%;max-width:980px;margin:0 auto}.rs-breit .rs-fenster{aspect-ratio:16/10;background:#0e2340}
@media (max-width:700px){.rs-breit .rs-fenster{aspect-ratio:1/1;background:linear-gradient(160deg,#0e2340,#132e50)}.rs-breit .rs-punkte{display:none}.rs-breit .rs-leiste{margin:.8rem 0 0}}
.rs-breit .rs-knopf{background:rgba(19,46,80,.06);border-color:rgba(19,46,80,.35);color:#132e50}.rs-breit .rs-knopf:hover{background:rgba(88,208,189,.25)}
.rs-breit .rs-punkt::before{background:rgba(19,46,80,.25)}.rs-breit .rs-punkt:hover::before{background:rgba(19,46,80,.5)}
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


def bauen(slides, breit=False):
    """HTML der Slideshow für eine Liste (name, alt, position). Erstes Bild sofort, die übrigen per data-src."""
    n = len(slides)
    figs, punkte = [], []
    for i, (name, alt, pos) in enumerate(slides):
        teile, w, h = maße(name)
        srcset = ', '.join(teile) if teile else f'/referenzen/{name}.webp {w}w'
        sizes = '(max-width: 700px) 100vw, 980px' if breit else '(max-width: 900px) 340px, 380px'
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
        cap = ''
        if breit and name in INFO:
            t, tag = INFO[name]
            cap = f'<figcaption class="rs-cap"><span class="rs-tag">{html.escape(tag)}</span><strong>{html.escape(t)}</strong></figcaption>'
        if name in CONTAIN: cls += ' rs-contain'
        bg = ''
        if breit:
            kl = f'/referenzen/{name}-480.webp' if os.path.exists(os.path.join(ROOT, 'referenzen', f'{name}-480.webp')) else f'/referenzen/{name}.webp'
            bg = f' data-bg="{kl}"' + (f' style="--rs-bg:url({kl})"' if i == 0 else '')
        figs.append(f'<figure class="{cls}" role="group" aria-roledescription="Folie" aria-label="Bild {i + 1} von {n}"{hid}{bg}>{img}{cap}</figure>')
        cur = ' aria-current="true"' if i == 0 else ''
        punkte.append(f'<button type="button" class="rs-punkt" aria-label="Bild {i + 1} von {n} anzeigen"{cur}></button>')
    A_, Z_ = (A, Z) if not breit else (AH, ZH)
    viele = ' rs-viele' if n > 12 else ''
    return (f'{A_}<div class="rs{" rs-breit" if breit else ""}{viele}" data-rs data-intervall="5000" role="region" aria-roledescription="Bildwechsel" aria-label="Ausgewählte Projekte von Masar">'
            f'<div class="rs-fenster" tabindex="0" aria-label="Projektbilder. Pfeiltasten wechseln das Bild, die Leertaste hält den Bildwechsel an." aria-live="off">{"".join(figs)}</div>'
            f'<div class="rs-leiste">'
            f'<button type="button" class="rs-knopf rs-zurueck" aria-label="Voriges Bild">{PFEIL_L}</button>'
            f'<button type="button" class="rs-knopf rs-pp" aria-label="Bildwechsel anhalten" data-an="Bildwechsel anhalten" data-aus="Bildwechsel starten">{PAUSE}{PLAY}</button>'
            f'<button type="button" class="rs-knopf rs-weiter" aria-label="Nächstes Bild">{PFEIL_R}</button>'
            f'<div class="rs-punkte">{"".join(punkte)}</div>'
            f'<span class="rs-zaehler" aria-hidden="true">1 / {n}</span>'
            f'</div>'
            + ('<div class="rs-bar" aria-hidden="true"><i></i></div>' if breit else '')
            + f'</div>{Z_}')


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
        s = s.replace('<script src="/fab-offset.js', '<script src="/referenz-slideshow.js?v=6" defer></script>\n<script src="/fab-offset.js', 1)
    s = re.sub(r'/referenz-slideshow\.js\?v=\d+', '/referenz-slideshow.js?v=6', s)
    return s


def einsetzen_home(s, slides=None):
    """Slideshow-Block auf der Startseite (Marker slideshow-home) erneuern; Stil und Skript wie auf der Referenzseite."""
    if AH not in s: return s
    blk = bauen(slides or OEFFENTLICH, breit=True)
    s = re.sub(re.escape(AH) + r'.*?' + re.escape(ZH), lambda m: blk, s, count=1, flags=re.S)
    if 'id="rs-css"' in s: s = re.sub(r'<style id="rs-css">.*?</style>', lambda m: CSS, s, count=1, flags=re.S)
    else: s = s.replace('</head>', CSS + '\n</head>', 1)
    if '/referenz-slideshow.js' not in s:
        s = s.replace('<script src="/fab-offset.js', '<script src="/referenz-slideshow.js?v=6" defer></script>\n<script src="/fab-offset.js', 1)
    s = re.sub(r'/referenz-slideshow\.js\?v=\d+', '/referenz-slideshow.js?v=6', s)
    return s


# --- Slideshow nur mit Fahrzeugbildern (fahrzeugbeschriftung-berlin.html, Marker slideshow-fahrzeuge) ---
AF, ZF = '<!-- slideshow-fahrzeuge:start -->', '<!-- slideshow-fahrzeuge:ende -->'
FAHRZEUGE = [
    ('fahrzeugfolierung-pflegedienst-berlin-01', 'Roter Kleinwagen von Spandovia Pflege mit matt blau foliertem Heck und weißer Beschriftung: Logo, Telefonnummer und Website', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-02', 'Heck des Kleinwagens in mattem Blau mit weißem Logo von Spandovia Pflege und Telefonnummer, Kennzeichen unkenntlich gemacht', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-03', 'Rechte Fahrzeugseite: vorn rot, hinten matt blau foliert, Logo, Telefonnummer und Website in Weiß auf den Türen', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-05', 'Geschwungener Übergang von rotem Lack zu matt blauer Folie an Tür und Dach, darunter Telefonnummer und Website in Weiß', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-04', 'Weißer Transporter mit schwarzer Beschriftung: Firmenlogo, Leistungsliste und Kontaktdaten auf der Seitenwand', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-03', 'Fertige Fahrzeugbeschriftung mit Leistungsübersicht an der Seitenwand', '50% 50%'),
    ('fahrzeugfolierung-berlin-01', 'Vollflächig folierter Imbisswagen für italienische Küche', '50% 50%'),
    ('fahrzeugfolierung-berlin-03', 'Folierte Rückwand eines Imbisswagens mit Logo und Illustration', '50% 50%'),
    ('fahrzeugfolierung-berlin-02', 'Auf die Klappe eines Imbisswagens folierte Speisekarte', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-06', 'Matt blaue Folie wird auf die hintere Fahrzeugseite aufgezogen', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-04', 'Monteur zieht mit dem Rakel die Beschriftung auf das matt blau folierte Heck', '50% 50%'),
    ('fahrzeugfolierung-pflegedienst-berlin-07', 'Weiße Schriftzüge mit Übertragungsfolie auf den Türen des roten Kleinwagens, vor dem Abziehen', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-01', 'Beschriftungsfolie wird auf die Schiebetür eines Transporters aufgezogen', '50% 50%'),
    ('fahrzeugbeschriftung-berlin-02', 'Applikationsfolie wird von der frisch verklebten Fahrzeugbeschriftung abgezogen', '50% 50%'),
]
INFO_FZ = {
    'fahrzeugfolierung-pflegedienst-berlin-01': ('Spandovia Pflege', 'Teilfolierung & Beschriftung'),
    'fahrzeugfolierung-pflegedienst-berlin-02': ('Spandovia Pflege', 'Heck'),
    'fahrzeugfolierung-pflegedienst-berlin-03': ('Spandovia Pflege', 'Seitenbeschriftung'),
    'fahrzeugfolierung-pflegedienst-berlin-05': ('Spandovia Pflege', 'Sauberer Übergang'),
    'fahrzeugbeschriftung-berlin-04': ('Transporter eines Bauunternehmens', 'Fahrzeugbeschriftung'),
    'fahrzeugbeschriftung-berlin-03': ('Transporter eines Bauunternehmens', 'Seitenbeschriftung'),
    'fahrzeugfolierung-berlin-01': ('Imbisswagen', 'Vollfolierung'),
    'fahrzeugfolierung-berlin-03': ('Imbisswagen', 'Rückwand mit Logo'),
    'fahrzeugfolierung-berlin-02': ('Imbisswagen', 'Folierte Speisekarte'),
    'fahrzeugfolierung-pflegedienst-berlin-06': ('Spandovia Pflege', 'Bei der Arbeit · Folie anlegen'),
    'fahrzeugfolierung-pflegedienst-berlin-04': ('Spandovia Pflege', 'Bei der Arbeit · Beschriftung aufziehen'),
    'fahrzeugfolierung-pflegedienst-berlin-07': ('Spandovia Pflege', 'Bei der Arbeit · Übertragungsfolie'),
    'fahrzeugbeschriftung-berlin-01': ('Transporter', 'Bei der Arbeit · Folie aufziehen'),
    'fahrzeugbeschriftung-berlin-02': ('Transporter', 'Bei der Arbeit · Folie abziehen'),
}


def einsetzen_fahrzeuge(s):
    """Fahrzeug-Slideshow zwischen den Markern slideshow-fahrzeuge erneuern (nur wenn die Seite die Marker hat)."""
    if AF not in s: return s
    vorher = dict(INFO); INFO.update(INFO_FZ)
    try:
        blk = bauen(FAHRZEUGE, breit=True)
    finally:
        INFO.clear(); INFO.update(vorher)
    blk = blk.replace(AH, AF).replace(ZH, ZF).replace('aria-label="Ausgewählte Projekte von Masar"', 'aria-label="Fahrzeugprojekte von Masar"')
    s = re.sub(re.escape(AF) + r'.*?' + re.escape(ZF), lambda m: blk, s, count=1, flags=re.S)
    if 'id="rs-css"' in s: s = re.sub(r'<style id="rs-css">.*?</style>', lambda m: CSS, s, count=1, flags=re.S)
    else: s = s.replace('</head>', CSS + '\n</head>', 1)
    if '/referenz-slideshow.js' not in s:
        s = s.replace('<script src="/fab-offset.js', '<script src="/referenz-slideshow.js?v=6" defer></script>\n<script src="/fab-offset.js', 1)
    s = re.sub(r'/referenz-slideshow\.js\?v=\d+', '/referenz-slideshow.js?v=6', s)
    return s


def main():
    p = os.path.join(ROOT, SEITE)
    s = open(p, encoding='utf-8').read()
    neu = einsetzen(s)
    if neu != s: open(p, 'w', encoding='utf-8').write(neu)
    ph = os.path.join(ROOT, 'index.html')
    if os.path.exists(ph):
        t = open(ph, encoding='utf-8').read(); t2 = einsetzen_home(t)
        if t2 != t: open(ph, 'w', encoding='utf-8').write(t2)
    pf = os.path.join(ROOT, 'fahrzeugbeschriftung-berlin.html')
    if os.path.exists(pf):
        f = open(pf, encoding='utf-8').read(); f2 = einsetzen_fahrzeuge(f)
        if f2 != f: open(pf, 'w', encoding='utf-8').write(f2)
    print('Referenz-Slideshow:', len(OEFFENTLICH), 'Bilder', '(geändert)' if neu != s else '(unverändert)')


if __name__ == '__main__':
    main()
