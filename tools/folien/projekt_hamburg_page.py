#!/usr/bin/env python3
"""Erzeugt projekt-schaufensterfolie-hamburg.html – Projektseite (Fallstudie) zur Schaufensterfolie vor der Store-Eröffnung
von Oscar Jacobson in Hamburg („Opening Soon“). Kopf, Navigation, Footer und Kontaktbereich samt Anfrage-Assistent kommen aus
schaufensterfolie-store-eroeffnung.html (läuft in build_all.py direkt davor), damit alle Nachbearbeitungen greifen.

Regeln (CLAUDE.md, Entwurf intern/masar-2027/OSCAR-JACOBSON-CASE-STUDY-DRAFT.md, Abschnitt 14):
- Erlaubnis des Kunden vom 23.11.2026 gilt für die Website (nicht für Social Media).
- Nur, was Fotos und Video zeigen bzw. was schon belegt auf der Website steht. Keine Adresse, kein Gebäude- oder Centername,
  keine Zahlen (Fläche, Dauer, Termine), kein Auftragswert, keine Partner- oder Lieferantennamen, keine weiteren Arbeiten am Store.
- Wer Plott und Montage ausgeführt hat, ist nicht dokumentiert: neutrale Sprache (Passiv, „umgesetzt“) – weder „wir haben
  foliert“ noch „ein Partner hat geklebt“.
- Marke nur im Text, nicht als Organisation im JSON-LD; kein „im Auftrag von“, kein Review/Rating.
- Nicht in der Navigation: nur Kontextlinks, sitemap.xml und llms.txt.
Idempotent (die Seite wird jedes Mal vollständig aus der Vorlage erzeugt). Aufruf: python3 tools/folien/projekt_hamburg_page.py
"""
import html, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..')))
sys.path.insert(0, os.path.join(HIER, '..', 'preise'))
sys.path.insert(0, os.path.join(HIER, '..', 'seo'))
import preise as P        # noqa: E402  zentrale Preisquelle
import snippets as SN     # noqa: E402  Titel und Beschreibung

VORLAGE = 'schaufensterfolie-store-eroeffnung.html'
ZIEL = 'projekt-schaufensterfolie-hamburg.html'
BASIS = 'https://masar-werbeagentur.de'
URL = f'{BASIS}/{ZIEL}'
URL_VORLAGE = f'{BASIS}/{VORLAGE}'
IDENTITY = f'{BASIS}/#identity'
TITEL, DESC = SN.S[ZIEL]
H1 = 'Schaufensterfolie zur Store-Eröffnung in Hamburg'
H1_ZUSATZ = 'Projekt Oscar Jacobson'
OG_BILD = 'og/projekt-schaufensterfolie-hamburg.jpg'
OG_ERSATZ = 'og/schaufensterfolie-store-eroeffnung.jpg'   # bis die eigene Karte (og_cards.py add) erzeugt ist
VIDEO = 'folienplott-store-hamburg'
THEMA = 'Schaufensterfolie%20zur%20Store-Er%C3%B6ffnung'
WA = ('https://wa.me/491785143918?text=Hallo%2C%20wir%20er%C3%B6ffnen%20einen%20Store%20in%20Hamburg%20und%20m%C3%B6chten%20die%20'
      'Schaufenster%20vorher%20bekleben%20lassen.')
TERMIN = f'/termin.html?region=hamburg&amp;thema={THEMA}'

# Fotos (alle vorhanden, vom Inhaber). Alt-Texte beschreiben nur, was zu sehen ist.
F = 'referenzen/schaufensterfolie-store-hamburg-'
FOTOS = {
    '01': ('Rot leuchtende Schaufensterfront bei Nacht: schwarzes Logo „Oscar Jacobson“ und „Opening Soon“ auf beiden Fenstern, '
           'das Symbol auf der Glastür, Oberlichter ebenfalls rot foliert', 720, 540, 1600),
    '02': ('Nahaufnahme: schwarzer Schriftzug „Oscar Jacobson“ und darunter „Opening Soon“ auf einer rot folierten Schaufensterscheibe, '
           'dahinter der Verkaufsraum', 540, 720, 1200),
    '03': ('Von innen wird auf einer Leiter rote Transparentfolie an eine hohe Schaufensterscheibe geklebt, daneben die bereits '
           'rot folierte Glastür', 720, 540, 1600),
    '04': ('Schaufensterfront bei Tag während der Arbeiten: Tür, Oberlichter und rechtes Fenster rot foliert, linkes Fenster noch frei',
           720, 540, 1600),
    '05': ('Abends wird außen an der rot leuchtenden Schaufensterscheibe Folienschrift angebracht, darüber Logo und „Opening Soon“',
           720, 524, 1600),
}
HERO_ALT = 'Schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ auf einer rot folierten Schaufensterscheibe in Hamburg'
VIDEO_LABEL = 'Video: Die Übertragungsfolie wird vom Schriftzug „Opening Soon“ abgezogen'


def e(t):
    return html.escape(t, quote=True)


def abbruch(was):
    raise SystemExit(f'projekt_hamburg_page.py: In {VORLAGE} fehlt {was}.\n'
                     f'  → Vorlage (tools/folien/store_eroeffnung_page.py) und dieses Skript gemeinsam anpassen.')


def ersetze(s, alt, neu, mindestens=1):
    n = s.count(alt)
    if n < mindestens: abbruch(f'der Text „{alt[:90]}“')
    return s.replace(alt, neu)


def ersetze_re(s, muster, neu, was, flags=0, count=0):
    s, n = re.subn(muster, neu, s, count=count, flags=flags)
    if not n: abbruch(was)
    return s


def foto(nr, sizes, laden='lazy', link=None):
    alt, w, h, gross = FOTOS[nr]
    klein = f'/{F}{nr}-720.webp'
    if not os.path.exists(os.path.join(ROOT, klein.lstrip('/'))):
        raise SystemExit(f'projekt_hamburg_page.py: Bild fehlt: {klein}')
    img = (f'<img src="{klein}" srcset="{klein} {w}w, /{F}{nr}.webp {gross}w" sizes="{sizes}" width="{w}" height="{h}" '
           f'alt="{e(alt)}" loading="{laden}">')
    return f'<a href="/{F}{nr}.webp">{img}</a>' if link else img


def preis(pid):
    pl = P.laden(); p = P.nach_id(pl)[pid]
    return f'ab {P.euro(P.netto(p, "hamburg", pl))} € netto'


def jsonld():
    bl = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{BASIS}/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Referenzen', 'item': f'{BASIS}/referenzen.html'},
        {'@type': 'ListItem', 'position': 3, 'name': 'Projekt: Store-Eröffnung in Hamburg', 'item': URL}]}
    seite = {'@context': 'https://schema.org', '@type': 'WebPage', '@id': URL + '#webpage', 'url': URL,
             'name': f'{H1} – {H1_ZUSATZ}', 'description': DESC, 'inLanguage': 'de-DE',
             'isPartOf': {'@id': f'{BASIS}/#website'},
             'about': {'@type': 'Service', 'name': 'Schaufensterfolie zur Store-Eröffnung',
                       'serviceType': 'Befristete Schaufensterfolierung zur Neueröffnung',
                       'areaServed': {'@type': 'City', 'name': 'Hamburg'}, 'provider': {'@id': IDENTITY}},
             'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{BASIS}/opening-soon-hamburg-hero.webp', 'width': 1200, 'height': 1500},
             'image': [f'{BASIS}/opening-soon-hamburg-hero.webp', f'{BASIS}/{F}01.webp', f'{BASIS}/{F}02.webp'],
             'datePublished': '2026-12-14', 'dateModified': '2026-12-14',
             'publisher': {'@id': IDENTITY}}
    return '\n'.join('<script type="application/ld+json">\n' + json.dumps(x, ensure_ascii=False, indent=2) + '\n</script>' for x in (bl, seite))


def og_block():
    bild = OG_BILD if os.path.exists(os.path.join(ROOT, OG_BILD)) else OG_ERSATZ
    alt = e('Store-Eröffnung in Hamburg – Masar Werbeagentur')   # wie og_cards.py add (tools/og/cards.json)
    return (f'<meta property="og:image" content="{BASIS}/{bild}">\n<meta property="og:image:width" content="1200">\n'
            f'<meta property="og:image:height" content="630">\n<meta property="og:image:type" content="image/jpeg">\n'
            f'<meta property="og:image:alt" content="{alt}">\n'), f'{BASIS}/{bild}'


CSS = ('<style id="projekt-hamburg">'
       '.pj-fakten{list-style:none;margin:0 0 1.4rem;padding:0;display:grid;gap:.45rem}'
       '.pj-fakten li{color:rgba(255,255,255,.88);font-size:15px;line-height:1.5}.pj-fakten b{color:#58d0bd;font-weight:700;margin-right:.35rem}'
       '.pj-text{max-width:760px;margin:0 auto;font-size:16.5px;line-height:1.75;color:var(--text)}.pj-text p{margin:0 0 1rem}'
       '.pj-umfang{max-width:760px;margin:1.6rem auto 0;padding:0;list-style:none;display:grid;gap:.7rem}'
       '.pj-umfang li{background:#fff;border:1px solid var(--border);border-left:4px solid var(--teal);border-radius:10px;padding:.85rem 1.1rem;font-size:15.5px;line-height:1.6;color:var(--text)}'
       '.pj-ablauf{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.2rem;margin-top:2.2rem}'
       '.pj-schritt{margin:0;background:#fff;border:1px solid var(--border);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}'
       '.pj-schritt img{display:block;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover}'
       '.pj-schritt figcaption{padding:1rem 1.2rem 1.2rem;color:var(--muted);font-size:15px;line-height:1.65}'
       '.pj-schritt figcaption strong{display:block;color:var(--navy);font-size:1.05rem;margin-bottom:.3rem}'
       '.pj-nr{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:50%;background:var(--teal);color:var(--navy);font-weight:900;font-size:14px;margin-right:.5rem}'
       '.pj-video{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);gap:1.8rem;align-items:center;max-width:860px;margin:2.2rem auto 0;background:#fff;border:1px solid var(--border);border-radius:14px;padding:1.2rem}'
       '.pj-video video{display:block;width:100%;height:auto;aspect-ratio:9/16;object-fit:cover;background:#132e50;border-radius:10px}'
       '.pj-video p{color:var(--muted);font-size:15.5px;line-height:1.7;margin:0 0 .8rem}.pj-video strong{color:var(--navy)}'
       '.pj-ergebnis{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:1.2rem;margin-top:2rem;align-items:start}'
       '.pj-ergebnis figure{margin:0;background:#fff;border:1px solid var(--border);border-radius:14px;overflow:hidden}'
       '.pj-ergebnis img{display:block;width:100%;height:auto}.pj-ergebnis figcaption{padding:.8rem 1rem;color:var(--muted);font-size:14.5px;line-height:1.55}'
       '.pj-hinweis{max-width:760px;margin:1.6rem auto 0;font-size:13.5px;line-height:1.6;color:var(--muted);text-align:center}'
       '.pj-preis{max-width:760px;margin:1.8rem auto 0;background:#fff;border:1px solid var(--border);border-radius:12px;padding:1rem 1.3rem;font-size:15px;line-height:1.7;color:var(--text);text-align:center}'
       '.pj-preis a{color:var(--teal-ink);font-weight:700}'
       '.pj-en{max-width:760px;margin:1.6rem auto 0;font-size:15px;line-height:1.7;color:var(--muted);text-align:center}'
       '@media(max-width:800px){.pj-ablauf,.pj-ergebnis{grid-template-columns:1fr}.pj-video{grid-template-columns:1fr}.pj-video video{max-width:300px;margin:0 auto}}'
       '</style>\n')


def haupt():
    regionen = [
        ('/schaufensterfolie-store-eroeffnung.html', 'Store-Eröffnung', 'Schaufensterfolie „Opening Soon“ in Berlin, Hamburg und NRW', 'Leistung ansehen →'),
        ('/werbeagentur-hamburg.html#schaufenster', 'Werbeagentur Hamburg', 'Schaufenster, Schilder, Leuchtreklame und Preise in Hamburg', 'Zur Hamburg-Seite →'),
        ('/schaufensterbeschriftung-berlin.html', 'Schaufensterbeschriftung', 'Leistung und Beispiele (Berlin)', 'Mehr erfahren →'),
        ('/genehmigungs-check.html', 'Genehmigungs-Check', 'Kostenlos prüfen, ob Ihre Werbeanlage eine Genehmigung braucht', 'Check starten →'),
        ('/blog/werbeanlage-hamburg.html', 'Ratgeber Hamburg', 'Werbeanlage in Hamburg: Bauordnung, Bezirksamt, Sondernutzung', 'Artikel lesen →'),
        ('/blog/ladeneroeffnung-werbung-checkliste.html', 'Ratgeber Eröffnung', 'Ladeneröffnung: Werbe-Checkliste mit Fristen', 'Artikel lesen →'),
    ]
    karten = ''.join(f'''
      <a class="region-card" href="{h}"><strong>{e(t)}</strong><span>{e(x)}</span><em>{e(l)}</em></a>''' for h, t, x, l in regionen)
    return f'''<!-- HERO -->
<section class="hero" aria-labelledby="hero-heading">
  <div class="hero-lines" aria-hidden="true"></div>
  <div class="container">
    <div class="hero-inner hero-split">
      <div>
        <div class="hero-badge" aria-hidden="true">Referenz · Hamburg · Store-Eröffnung</div>
        <h1 id="hero-heading">{H1}<span style="position:absolute;left:-9999px"> – </span><em>{H1_ZUSATZ}</em></h1>
        <p class="hero-sub">Vor der Eröffnung eines Stores von Oscar Jacobson in Hamburg wurde die ganze Schaufensterfront foliert – innen eine rote, lichtdurchlässige Fläche, außen Logo, „Opening Soon“ und Webadresse als Folienplott. Masar Werbeagentur hat das Projekt umgesetzt.</p>
        <ul class="pj-fakten">
          <li><b>Ort</b>Hamburg</li>
          <li><b>Anlass</b>Store-Eröffnung, Phase „Opening Soon“</li>
          <li><b>Innen</b>rote, lichtdurchlässige Folie auf allen Scheiben</li>
          <li><b>Außen</b>Logo, „Opening Soon“ und Webadresse als Folienplott</li>
        </ul>
        <div class="hero-btns">
          <a href="#kontakt" class="btn btn-teal" data-as-open="schaufenster:3">Ähnliches Projekt anfragen</a>
          <a href="{WA}" target="_blank" rel="noopener noreferrer" class="btn btn-outline"><svg class="i-inline" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg> Maße &amp; Fotos per WhatsApp</a>
        </div>
      </div>
      <div class="hero-visual">
        <img class="hero-shot" src="/opening-soon-hamburg-hero-720.webp" srcset="/opening-soon-hamburg-hero-360.webp 360w, /opening-soon-hamburg-hero-540.webp 540w, /opening-soon-hamburg-hero-720.webp 720w, /opening-soon-hamburg-hero.webp 1200w" sizes="(max-width:900px) 340px, 360px" width="1200" height="1500" alt="{e(HERO_ALT)}" fetchpriority="high">
      </div>
    </div>
  </div>
</section>

<!-- AUSGANGSLAGE -->
<section class="section" aria-labelledby="ausgangslage-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Ausgangslage</span>
      <h2 class="sec-title" id="ausgangslage-heading">Die Front wirbt, <em>bevor der Laden öffnet</em></h2>
    </div>
    <div class="pj-text">
      <p>Zwischen Schlüsselübergabe und Eröffnung liegen oft Wochen. In dieser Zeit ist das Schaufenster die größte Werbefläche eines Stores. Beim Store von Oscar Jacobson in Hamburg wurde dafür die ganze Front genutzt: eine rote Fläche auf allen Scheiben, dazu Logo und „Opening Soon“.</p>
    </div>
  </div>
</section>

<!-- UMFANG -->
<section class="section bg-alt" aria-labelledby="umfang-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Umfang</span>
      <h2 class="sec-title" id="umfang-heading">Was an der Front <em>umgesetzt wurde</em></h2>
    </div>
    <ul class="pj-umfang">
      <li><strong>Farbfläche innen:</strong> rote, lichtdurchlässige Folie von innen auf allen Scheiben – Fenster, Tür und Oberlichter.</li>
      <li><strong>Logo und „Opening Soon“ außen:</strong> schwarzer Folienplott auf beiden Fenstern, dazu das Symbol der Marke auf der Tür.</li>
      <li><strong>Webadresse:</strong> als Folienschrift von außen auf der Scheibe.</li>
      <li><strong>Wirkung am Abend:</strong> Die Farbfläche liegt innen, die Schrift außen auf dem Glas. Brennt innen Licht, leuchtet der ganze Laden in Rot.</li>
    </ul>
  </div>
</section>

<!-- ABLAUF -->
<section class="section" aria-labelledby="ablauf-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Ablauf</span>
      <h2 class="sec-title" id="ablauf-heading">So kam die Folie <em>auf das Glas</em></h2>
      <p class="sec-sub">Die Schritte, wie sie die Aufnahmen vom Projekt zeigen.</p>
    </div>
    <div class="pj-ablauf">
      <figure class="pj-schritt">{foto('03', '(max-width:800px) calc(100vw - 48px), 360px')}
        <figcaption><strong><span class="pj-nr" aria-hidden="true">1</span>Farbfläche von innen</strong>Auf der Leiter wird die rote Transparentfolie von innen auf die hohen Scheiben geklebt, neben der bereits folierten Tür.</figcaption></figure>
      <figure class="pj-schritt">{foto('04', '(max-width:800px) calc(100vw - 48px), 360px')}
        <figcaption><strong><span class="pj-nr" aria-hidden="true">2</span>Zwischenstand bei Tag</strong>Tür, Oberlichter und rechtes Fenster sind rot foliert, das linke Fenster ist noch frei.</figcaption></figure>
      <figure class="pj-schritt">{foto('05', '(max-width:800px) calc(100vw - 48px), 360px')}
        <figcaption><strong><span class="pj-nr" aria-hidden="true">3</span>Schrift von außen</strong>Am Abend wird die Webadresse als Folienschrift außen auf die Scheibe gesetzt. Logo und „Opening Soon“ stehen bereits.</figcaption></figure>
    </div>
    <div class="pj-video">
      <video controls muted playsinline preload="none" poster="/videos/{VIDEO}.webp" width="720" height="1280" aria-label="{e(VIDEO_LABEL)}"><source src="/videos/{VIDEO}.mp4" type="video/mp4"></video>
      <div>
        <span class="eyebrow" style="margin-bottom:.6rem">Video · 14 Sekunden</span>
        <p><strong><span class="pj-nr" aria-hidden="true">4</span>Übertragungsfolie abziehen</strong></p>
        <p>Beim Schriftzug „Opening Soon“ wird die Übertragungsfolie abgezogen – die Buchstaben bleiben auf dem Glas stehen.</p>
      </div>
    </div>
  </div>
</section>

<!-- ERGEBNIS -->
<section class="section bg-alt" aria-labelledby="ergebnis-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Ergebnis</span>
      <h2 class="sec-title" id="ergebnis-heading">Eine Front, <em>die die Eröffnung ankündigt</em></h2>
    </div>
    <div class="pj-text">
      <p>Logo und „Opening Soon“ auf beiden Fenstern, das Symbol auf der Tür, dahinter eine rote Fläche, die abends von innen leuchtet.</p>
    </div>
    <div class="pj-ergebnis">
      <figure>{foto('01', '(max-width:800px) calc(100vw - 48px), 640px')}<figcaption>Die fertige Front am Abend.</figcaption></figure>
      <figure>{foto('02', '(max-width:800px) calc(100vw - 48px), 420px')}<figcaption>Logo und „Opening Soon“ als schwarzer Folienplott auf dem rot folierten Glas.</figcaption></figure>
    </div>
    <p class="pj-hinweis">Veröffentlicht mit Erlaubnis unseres Kunden. „Oscar Jacobson“ ist eine Marke ihrer Inhaberin und wird hier nur genannt, um das Projekt zu beschreiben. <a href="/referenzen.html#ref-oscar-jacobson-hamburg" style="color:var(--teal-ink);font-weight:700">Alle Referenzen ansehen →</a></p>
  </div>
</section>

<!-- PASSENDE LEISTUNGEN -->
<section class="section" aria-labelledby="leistungen-heading">
  <div class="container">
    <div class="sec-head">
      <span class="eyebrow">Passende Leistungen</span>
      <h2 class="sec-title" id="leistungen-heading">Das könnte zu <em>Ihrem Projekt passen</em></h2>
    </div>
    <div class="region-row">{karten}
    </div>
    <p class="pj-preis"><strong>Preise in Hamburg (netto):</strong> Aktionsfolie {preis("aktionsfolie")}, Schaufensterbeschriftung {preis("schaufensterbeschriftung")} – für eine ganze Front erhalten Sie nach Maßen und Fotos ein festes Angebot. <a href="/werbeagentur-hamburg.html#preise">Alle Preise in Hamburg →</a></p>
  </div>
</section>

<!-- CTA -->
<div class="cta-band">
  <div class="container">
    <h2>Store-Eröffnung in Hamburg <em style="color:var(--teal-ink);font-style:normal;">geplant?</em></h2>
    <p>Schicken Sie uns die Maße der Scheiben, Fotos von innen und außen und Ihr Layout. Sie erhalten ein festes Angebot – in der Regel innerhalb von 24 Stunden. Planung und Koordination übernehmen wir, Fertigung und Montage qualifizierte Partnerbetriebe.</p>
    <div class="btns">
      <a href="#kontakt" class="btn btn-teal" data-as-open="schaufenster:3">Anfrage-Assistent starten →</a>
      <a href="{WA}" target="_blank" rel="noopener noreferrer" class="btn btn-outline">Maße &amp; Fotos per WhatsApp</a>
      <a href="{TERMIN}" class="btn btn-outline">Kostenlose Beratung buchen</a>
    </div>
    <p style="margin:1.4rem 0 0;font-size:15px">Mehrere Stores oder Standorte geplant? <a href="/werbeprojekte-filialisten.html" style="color:var(--teal-ink);font-weight:700">So koordinieren wir Werbeprojekte für Filialisten und Marken →</a></p>
    <p class="pj-en" lang="en">Opening a store in Hamburg? We plan and coordinate window film and “Opening Soon” lettering for your shop front; production and installation are carried out by qualified partner companies. Quotation and invoice in English.</p>
  </div>
</div>

'''


def main():
    s = open(os.path.join(ROOT, VORLAGE), encoding='utf-8').read()
    kopf_ende = s.find('</head>')
    if kopf_ende < 0: abbruch('</head>')
    kopf, rumpf = s[:kopf_ende], s[kopf_ende:]

    # ── Kopf ──
    kopf = ersetze_re(kopf, r'<title>.*?</title>', '<title>' + html.escape(TITEL, quote=False) + '</title>', '<title>', re.S, 1)
    for n, a, w in [('description', 'name', DESC), ('og:title', 'property', TITEL), ('og:description', 'property', DESC),
                    ('twitter:title', 'name', TITEL), ('twitter:description', 'name', DESC)]:
        kopf = ersetze_re(kopf, rf'(<meta {a}="{re.escape(n)}" content=")[^"]*', lambda m, w=w: m.group(1) + e(w), f'<meta {a}="{n}">', 0, 1)
    kopf = ersetze(kopf, URL_VORLAGE, URL)   # og:url, canonical, hreflang
    og, og_url = og_block()
    kopf = ersetze_re(kopf, r'(?:<meta property="og:image[^>]*>\n?)+', lambda m: og, 'og:image', 0, 1)
    kopf = ersetze_re(kopf, r'<meta name="twitter:image" content="[^"]*">', f'<meta name="twitter:image" content="{og_url}">', 'twitter:image', 0, 1)
    # JSON-LD der Vorlage (Breadcrumb, Service, FAQ) durch eigene Blöcke ersetzen; VideoObject setzt videos_ld.py
    bloecke = list(re.finditer(r'<script type="application/ld\+json">.*?</script>\n?', kopf, re.S))
    if not bloecke: abbruch('JSON-LD im Kopf')
    erster = bloecke[0].start()
    for m in reversed(bloecke): kopf = kopf[:m.start()] + kopf[m.end():]
    kopf = kopf[:erster] + jsonld() + '\n' + kopf[erster:]
    kopf = re.sub(r'\n?<script type="application/ld\+json" id="video-ld">.*?</script>', '', kopf, flags=re.S)
    anker = '<!-- schnell:start -->' if '<!-- schnell:start -->' in kopf else None
    if anker: kopf = kopf.replace(anker, CSS + anker, 1)
    else: kopf = kopf + CSS
    if 'id="hero-mobile"' not in kopf: abbruch('<style id="hero-mobile"> (Kopfbild auch mobil)')

    # ── Rumpf ──
    a = rumpf.find('<!-- HERO -->'); b = rumpf.find('<!-- KONTAKT -->')
    if a < 0 or b < 0 or b < a: abbruch('die Marker <!-- HERO --> / <!-- KONTAKT -->')
    rumpf = rumpf[:a] + haupt() + rumpf[b:]
    rumpf = re.sub(r'<!-- ratgeber-hinweis -->.*?<!-- /ratgeber-hinweis -->\n?', '', rumpf, flags=re.S)   # Links stehen in „Passende Leistungen“
    # Untere Leiste und WhatsApp-Texte: Hamburg
    rumpf = ersetze_re(rumpf, r'(data-termin-link data-btn href=")/termin\.html\?[^"]*(")', lambda m: m.group(1) + TERMIN + m.group(2), 'der Termin-Link der unteren Leiste')
    rumpf = re.sub(r'https://wa\.me/491785143918\?text=Hallo%2C%20wir%20er%C3%B6ffnen%20einen%20Store%20und[^"]*', WA, rumpf)
    # Kontaktbereich: Assistent und Formular mit Region Hamburg
    rumpf = ersetze_re(rumpf, r'<div data-assistent data-as-inject="1" data-start="schaufenster"',
                       '<div data-assistent data-as-inject="1" data-start="schaufenster" data-region="hamburg" data-ort="Hamburg"', 'der Anfrage-Assistent (data-start="schaufenster")', 0, 1)
    rumpf = ersetze_re(rumpf, r'(<input type="hidden" name="_subject" value=")[^"]*(">)',
                       lambda m: m.group(1) + 'Neue Anfrage – Schaufensterfolie Hamburg (Projektseite)' + m.group(2) + '\n        <input type="hidden" name="ort" value="Hamburg">',
                       'das Feld _subject im Formular', 0, 1)
    s = kopf + rumpf

    # ── Schlussprüfung ──
    for muss in ('data-region="hamburg"', 'region=hamburg', 'wa.me/491785143918', f'/videos/{VIDEO}.mp4', f'poster="/videos/{VIDEO}.webp"',
                 'id="kontakt"', '<link rel="canonical" href="' + URL + '">'):
        if muss not in s: raise SystemExit(f'projekt_hamburg_page.py: „{muss}“ fehlt im Ergebnis')
    hauptteil = haupt()
    for verboten in ('Kaufmannshaus', 'im Auftrag von Oscar', 'für Oscar Jacobson', 'unser Team', 'Unser Team', 'wir haben foliert',
                     'Wir haben die komplette Front', 'Werkstatt', 'Monteur', '"Review"', 'aggregateRating', 'Black Friday', 'Weihnacht'):
        if verboten in hauptteil: raise SystemExit(f'projekt_hamburg_page.py: „{verboten}“ darf nicht auf der Projektseite stehen')
    open(os.path.join(ROOT, ZIEL), 'w', encoding='utf-8').write(s)
    print(ZIEL, len(s), 'Zeichen')


if __name__ == '__main__':
    main()
