"""Navigation 2027: Hauptnavigation (Desktop) und Mobilmenü auf allen Seiten einheitlich.

FREIGABE NÖTIG (CLAUDE.md: „Größere Änderungen an URLs, Navigation oder noindex nur nach Freigabe“).
Vorschlag und Ist-Stand: intern/masar-2027/NAVIGATION-PROPOSAL.md (nicht im Repository).

Desktop: Leistungen ▾ · Regionen ▾ · Filialisten & Marken · Referenzen ▾ · Über uns · Kostenlose Beratung · [Projekt anfragen]
Mobil:   Home · Leistungen ▸ · Regionen ▸ · Filialisten & Marken · Branchen-Angebote · Projekte und Referenzen (ein Link) ·
         Kostenlose Beratung buchen · Über uns · Blog & Tipps (Gruppen als <details>, ohne zusätzliches Skript)

Ersetzt nur die Linkliste <ul class="nav-links"> und die Links im Mobilmenü. Unverändert übernommen werden je Seite:
Logo, Telefon- bzw. WhatsApp-Link (NRW/Hamburg: WhatsApp, CLAUDE.md), Menüknopf, Kontaktzeile im Mobilmenü
(Anrufen bzw. E-Mail | WhatsApp), Anfrage-Knopf unten im Mobilmenü und das Ziel des Knopfs „Projekt anfragen“
(#kontakt, /#kontakt oder #anfrage). Keine URL wird geändert, keine Seite neu angelegt.

Region der Seite (für NRW-Leistungsseiten und den Terminlink /termin.html?region=…): aus dem Terminlink der
unteren Leiste (sticky_termin.py, ?region=nrw|hamburg), sonst aus dem Dateinamen.
Bedienung: app.js (Nav, Untermenue) – unverändert. Seiten ohne Hauptnavigation bleiben unberührt.
Idempotent. Aufruf: python3 tools/seo/navigation.py [--check]
"""
import html, os, re, sys

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))).rstrip('/')
AUSNAHMEN = ('tools/', 'docs/', 'intern/', '.claude/', 'node_modules/', '.git/', 'admin/', 'api/', 'data/', 'inc/', 'uploads/')

# ── Inhalt ────────────────────────────────────────────────────────────────────────────────────────────
# (Text, Berlin-Ziel, NRW-Ziel oder None)
LEISTUNGEN = [
    ('Leuchtreklame', '/leuchtreklame-berlin.html', '/leuchtreklame-nrw.html'),
    ('Schilder', '/schilder-berlin.html', '/schilder-nrw.html'),
    ('Schaufenster & Folien', '/schaufensterbeschriftung-berlin.html', '/schaufensterbeschriftung-nrw.html'),
    ('Fensterfolien', '/fensterfolie-berlin.html', '/fensterfolie-nrw.html'),
    ('Fahrzeugbeschriftung', '/fahrzeugbeschriftung-berlin.html', '/fahrzeugbeschriftung-nrw.html'),
    ('LKW-Beschriftung', '/lkw-beschriftung-berlin.html', '/lkw-beschriftung-nrw.html'),
    ('Außenwerbung', '/aussenwerbung-berlin.html', None),
    ('PVC-Banner', '/pvc-banner-berlin.html', '/pvc-banner-nrw.html'),
    ('Druck & Print', '/print.html', None),
    ('Foliendruck', '/foliendruck-berlin.html', None),
    ('Express-Druck (Berlin)', '/express-druck-berlin.html', None),     # Express nur Berlin (CLAUDE.md)
    ('Messebau (Berlin)', '/messebau-berlin.html', None),               # Messebau nur Berlin (CLAUDE.md)
    ('Messe-Displays & Fotowände', '/messebeschriftung-berlin.html', None),  # dort „Backdrop / Fotowand“
    ('Digital Signage', '/digital-signage-berlin.html', None),
    ('Grafikdesign & Logo', '/grafikdesign-berlin.html', None),
    ('Webdesign', '/webdesign-berlin.html', '/webdesign-nrw.html'),
    ('Website für Handwerker', '/website-handwerker-berlin.html', None),
    ('Social Media', '/digital.html', None),
    ('KI-Lösungen', '/ki-loesungen/', None),
    ('Werbetechnik – Überblick', '/werbetechnik.html', None),
    ('Alle Leistungen →', '/leistungen.html', None),
]
# nur im Mobilmenü zusätzlich (bisher schon dort): die beiden KI-Seiten
LEISTUNGEN_MOBIL_EXTRA = [('KI für Arztpraxen', '/ki-fuer-arztpraxen-berlin.html'),
                          ('KI für Pflegedienste', '/ki-fuer-pflegedienste-berlin.html')]
# Mega-Menü „Leistungen“ (Inhaber, 15.12.2026: starke Navigation): Gruppen nach Anzeigetext
MEGA_GRUPPEN = [
    ('Werbetechnik', ['Leuchtreklame', 'Schilder', 'Außenwerbung', 'Werbetechnik – Überblick']),
    ('Folien & Fahrzeuge', ['Schaufenster & Folien', 'Fensterfolien', 'Fahrzeugbeschriftung', 'LKW-Beschriftung']),
    ('Druck & Messe', ['PVC-Banner', 'Druck & Print', 'Foliendruck', 'Express-Druck (Berlin)', 'Messebau (Berlin)', 'Messe-Displays & Fotowände']),
    ('Design & Digital', ['Grafikdesign & Logo', 'Webdesign', 'Website für Handwerker', 'Social Media', 'Digital Signage', 'KI-Lösungen']),
]
REGIONEN = [
    ('Berlin', '/'),
    ('Potsdam', '/werbetechnik-potsdam.html'),
    ('Brandenburg & Umland', '/werbetechnik-brandenburg.html'),
    ('Hamburg', '/werbeagentur-hamburg.html'),
    ('NRW', '/werbeagentur-nrw.html'),
    ('Alle Einsatzgebiete →', '/einsatzgebiete.html'),
]
# nur öffentlich freigegebene Kundennamen (CLAUDE.md: Oscar Jacobson, Burger Eat – Website)
REFERENZEN = [
    ('Alle Referenzen', '/referenzen.html'),
    ('Projekt Oscar Jacobson (Hamburg)', '/projekt-schaufensterfolie-hamburg.html'),
    ('Projekt Burger Eat', '/referenzen.html#ref-burger-eat'),
]
FILIALISTEN = ('Filialisten & Marken', '/werbeprojekte-filialisten.html')
UEBER = ('Über uns', '/ueber-uns.html')
TERMIN = '/termin.html'

# Seiten, die (ohne eigenen Menüeintrag) zu einem Oberpunkt gehören
REGION_SEITEN = re.compile(r'^(werbeagentur-(nrw|hamburg|koeln|duesseldorf|dortmund|essen|bochum)|werbetechnik-(potsdam|brandenburg|berlin-wedding)|einsatzgebiete)\.html$')
REFERENZ_SEITEN = re.compile(r'^(referenzen|projekt-[a-z0-9-]+)\.html$')
NRW_DATEI = re.compile(r'^[a-z0-9-]+-(nrw|koeln|duesseldorf|dortmund|essen|bochum)\.html$')

CSS = ('<style id="nav-2027">'
       '.nav-links>li>a{white-space:nowrap}'
       '.nav-links .subnav.nav-1sp{columns:1;min-width:240px}'
       # erstes Untermenü („Leistungen“, breit) linksbündig: zentriert ragte es bei 1051–1100 px links aus dem Fenster
       '.nav-links li.nav-l>.subnav{left:0;transform:none}'
       '.nav-links li.nav-l:hover>.subnav,.nav-links li.nav-l:focus-within>.subnav{animation-name:navSubL}'
       '@keyframes navSubL{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}'
       '.nav-links .subnav a[aria-current="page"]{background:var(--off);color:var(--teal-ink)}'
       '.nav-links li.nav-l>.subnav.mega{display:none;grid-template-columns:repeat(4,minmax(165px,1fr));gap:.3rem 1.3rem;min-width:min(900px,94vw);padding:1.2rem 1.3rem 1rem;columns:auto}'
       '.nav-links li.nav-l:hover>.subnav.mega,.nav-links li.nav-l:focus-within>.subnav.mega{display:grid}'
       '.mega-col ul{list-style:none;margin:0;padding:0}.mega-h{font-size:11.5px;font-weight:800;letter-spacing:1.4px;text-transform:uppercase;color:var(--teal-ink);padding:0 12px .45rem;margin-bottom:.3rem;border-bottom:2px solid rgba(88,208,189,.5)}'
       '.mega-all{grid-column:1/-1;margin-top:.5rem;text-align:center;background:var(--navy);color:#fff!important;border-radius:8px;padding:10px 14px;font-weight:700}.mega-all:hover{background:var(--teal-ink)!important}'
       '@media (min-width:1051px) and (max-width:1180px){.nav-links{gap:.65rem!important}.nav-links>li>a{font-size:13.5px!important;letter-spacing:0!important}}'
       '.mob-nav details{border-bottom:1px solid var(--border)}'
       '.mob-nav summary{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:44px;padding:1rem 1.5rem;'
       'color:var(--navy);font-size:17px;font-weight:600;cursor:pointer;list-style:none}'
       '.mob-nav summary::-webkit-details-marker{display:none}'
       '.mob-nav summary::after{content:"▾";font-size:.9em;opacity:.6;transition:transform .2s}'
       '.mob-nav details[open]>summary::after{transform:rotate(180deg)}'
       '.mob-nav details>a{display:flex;align-items:center;min-height:44px;padding:.6rem 1.5rem .6rem 2.4rem;font-size:15.5px;font-weight:500;border-bottom:0}'
       '.mob-nav details>a:last-child{margin-bottom:.6rem}'
       '.mob-nav a[aria-current="page"]{color:var(--teal-ink)}'
       '@media (prefers-reduced-motion:reduce){.mob-nav summary::after{transition:none}}'
       '</style>\n')
CSS_RE = re.compile(r'<style id="nav-2027">.*?</style>\n?', re.S)


def e(t):
    return html.escape(t, quote=False)


def attr(v):
    """Attributwert zurück in Text – nur &amp;/&quot;. Kein html.unescape: das machte aus „&region=“ ein „®ion=“."""
    return v.replace('&quot;', '"').replace('&amp;', '&')


# ── Seite einordnen ───────────────────────────────────────────────────────────────────────────────────
def region(rel, s):
    m = re.search(r'data-termin-link data-btn href="([^"]*)"', s)
    if m and 'region=hamburg' in m.group(1): return 'hamburg'
    if m and 'region=nrw' in m.group(1): return 'nrw'
    if '/' not in rel and NRW_DATEI.match(rel): return 'nrw'
    if rel in ('werbeagentur-hamburg.html', 'projekt-schaufensterfolie-hamburg.html'): return 'hamburg'
    return 'berlin'


def eigene_url(rel):
    if rel == 'index.html': return '/'
    if rel.endswith('/index.html'): return '/' + rel[:-len('index.html')]
    return '/' + rel


def leistungen(reg):
    return [(t, (nrw if reg == 'nrw' and nrw else b)) for t, b, nrw in LEISTUNGEN]


def termin_link(reg):
    # Nur die Region, kein Thema der Seite: Generatoren kopieren Seiten samt Navigation als Vorlage und
    # prüfen, dass kein Text der Vorlage übrig bleibt (z. B. gastro_page.py: „Fahrschul“ außerhalb von <main>).
    return TERMIN + {'nrw': '?region=nrw', 'hamburg': '?region=hamburg'}.get(reg, '')


def bereich(rel, url, reg):
    """Welcher Oberpunkt ist aktiv? 'leistungen' | 'regionen' | 'filialisten' | 'referenzen' | 'ueber' | 'termin' | None"""
    if url in ('/', ) or rel == 'index.html': return None
    if url == FILIALISTEN[1]: return 'filialisten'
    if url == UEBER[1]: return 'ueber'
    if url == TERMIN: return 'termin'
    if REFERENZ_SEITEN.match(rel): return 'referenzen'
    if REGION_SEITEN.match(rel): return 'regionen'
    alle = {u for _, u in leistungen('berlin')} | {u for _, u in leistungen('nrw')} | {u for _, u in LEISTUNGEN_MOBIL_EXTRA}
    if url in alle: return 'leistungen'
    if '/' not in rel and re.match(r'^(leuchtreklame|schilder|schaufensterbeschriftung|fensterfolie|fahrzeugbeschriftung|lkw-beschriftung|pvc-banner|webdesign)-[a-z-]+\.html$', rel):
        return 'leistungen'   # Stadtseiten NRW einer Leistung
    return None


def a(text, href, url, extra='', markieren=True):
    cur = ' aria-current="page"' if markieren and href.split('#')[0] == url and '#' not in href else ''
    return f'<a href="{html.escape(href)}"{extra}{cur}>{e(text)}</a>'


# ── Desktop ───────────────────────────────────────────────────────────────────────────────────────────
def desktop(url, reg, akt, cta_href, termin):
    def top(key, text, href, sub=None, spalten=2, li_klasse='has-sub'):
        cls = ' class="active"' if akt == key else ''
        # Oberpunkt mit Untermenü: „aktuelle Seite“ trägt der passende Eintrag im Untermenü (nur ein aria-current)
        cur = ' aria-current="page"' if href == url and not sub else ''
        kopf = f'<a href="{html.escape(href)}"{cls}{cur}>{e(text)}</a>'
        if not sub:
            return f'      <li>{kopf}</li>\n'
        klasse = 'subnav' if spalten == 2 else 'subnav nav-1sp'
        zeilen = ''.join(f'          <li>{a(t, h, url)}</li>\n' for t, h in sub)
        return f'      <li class="{li_klasse}">{kopf}\n        <ul class="{klasse}">\n{zeilen}        </ul>\n      </li>\n'
    def mega():
        cls = ' class="active"' if akt == 'leistungen' else ''
        lst = dict(leistungen(reg))
        spalten = ''
        for titel, namen in MEGA_GRUPPEN:
            zeilen = ''.join(f'<li>{a(n, lst[n], url)}</li>' for n in namen if n in lst)
            spalten += f'<div class="mega-col"><div class="mega-h">{e(titel)}</div><ul role="list">{zeilen}</ul></div>'
        return (f'      <li class="has-sub nav-l"><a href="/leistungen.html"{cls}>Leistungen</a>\n'
                f'        <div class="subnav mega">{spalten}<a class="mega-all" href="/leistungen.html">Alle Leistungen ansehen →</a></div>\n      </li>\n')
    return ('<ul class="nav-links" role="list">\n'
            + mega()
            + top('regionen', 'Regionen', '/einsatzgebiete.html', REGIONEN)
            + top('filialisten', *FILIALISTEN)
            + top('referenzen', 'Referenzen', '/referenzen.html')
            + top('ueber', *UEBER)
            + top('termin', 'Kostenlose Beratung', termin)
            + f'      <li><a href="{html.escape(cta_href)}" class="nav-cta">Projekt anfragen</a></li>\n'
            + '    </ul>')


# ── Mobil ─────────────────────────────────────────────────────────────────────────────────────────────
def mobil(url, reg, akt, termin, zeile, cta):
    def gruppe(key, titel, eintraege):
        offen = ' open' if akt == key else ''
        # „Berlin“ zeigt auf die Startseite – „aktuelle Seite“ trägt dort schon „Home“
        links = ''.join(f'    {a(t, h, url, markieren=(h != "/"))}\n' for t, h in eintraege)
        return f'  <details{offen}><summary>{e(titel)}</summary>\n{links}  </details>\n'
    lst = leistungen(reg)
    ki = lst.index(next(x for x in lst if x[1] == '/ki-loesungen/')) + 1
    lst = lst[:ki] + LEISTUNGEN_MOBIL_EXTRA + lst[ki:]
    return ('<nav class="mob-nav" id="mobNav" aria-label="Mobile Navigation">\n'
            + f'  {a("Home", "/", url)}\n'
            + gruppe('leistungen', 'Leistungen', lst)
            + gruppe('regionen', 'Regionen', REGIONEN)
            + f'  {a(*FILIALISTEN, url)}\n'
            + f'  {a("Branchen-Angebote", "/angebote/", url)}\n'
            + f'  {a("Projekte und Referenzen", "/referenzen.html", url)}\n'
            + f'  {a("Kostenlose Beratung buchen", termin, url)}\n'
            + f'  {a(*UEBER, url)}\n'
            + f'  {a("Blog & Tipps", "/blog/", url)}\n'
            + (f'  {zeile.strip()}\n' if zeile else '')
            + f'  {cta.strip()}\n'
            + '</nav>')


# ── Einbau ────────────────────────────────────────────────────────────────────────────────────────────
def ul_bereich(s, start):
    """Ende (exklusiv) des <ul …> ab start, verschachtelte <ul> mitgezählt."""
    tiefe, i = 0, start
    for m in re.finditer(r'<ul\b|</ul>', s[start:]):
        tiefe += 1 if m.group(0) == '<ul' else -1
        if tiefe == 0:
            return start + m.end()
    raise ValueError('ul ohne Ende')


def bearbeite(rel, s):
    nav = re.search(r'<nav aria-label="Hauptnavigation">.*?</nav>', s, re.S)
    if not nav: return s
    url, reg = eigene_url(rel), region(rel, s)
    akt, termin = bereich(rel, url, reg), termin_link(reg)
    # Desktop: nur die Linkliste ersetzen
    ul = re.search(r'<ul class="nav-links"[^>]*>', s[nav.start():nav.end()])
    if not ul: return s
    u0 = nav.start() + ul.start()
    u1 = ul_bereich(s, u0)
    alt = s[u0:u1]
    cta = re.search(r'<a\b[^>]*\bclass="nav-cta"[^>]*>', alt)
    cta_href = attr(re.search(r'href="([^"]*)"', cta.group(0)).group(1)) if cta else '/#kontakt'
    s = s[:u0] + desktop(url, reg, akt, cta_href, termin) + s[u1:]
    # Mobil: Links neu, Kontaktzeile und Anfrage-Knopf der Seite bleiben
    mob = re.search(r'<nav class="mob-nav" id="mobNav"[^>]*>.*?</nav>', s, re.S)
    if mob:
        b = mob.group(0)
        zeile = re.search(r'<div class="mob-contact-row">.*?</div>', b, re.S)
        knopf = re.search(r'<a\b[^>]*\bclass="mob-cta"[^>]*>.*?</a>', b, re.S)
        if knopf:
            s = s[:mob.start()] + mobil(url, reg, akt, termin, zeile.group(0) if zeile else '', knopf.group(0)) + s[mob.end():]
    # Stilblock: vorhandenen an seiner Stelle ersetzen, sonst vor </head> (keine Verschiebungen zwischen Läufen)
    if CSS_RE.search(s):
        s = CSS_RE.sub(lambda m: CSS, s, count=1)
    else:
        s = s.replace('</head>', CSS + '</head>', 1)
    return s


def seiten(root):
    for dp, dn, fn in os.walk(root):
        rel = os.path.relpath(dp, root)
        rel = '' if rel == '.' else rel + '/'
        if rel.startswith(AUSNAHMEN):
            dn[:] = []
            continue
        dn.sort()
        for f in sorted(fn):
            if f.endswith('.html'):
                yield rel + f


def main():
    pruefen = '--check' in sys.argv
    n = gesamt = 0
    for rel in seiten(ROOT):
        p = os.path.join(ROOT, rel)
        s = open(p, encoding='utf-8').read()
        if '<nav aria-label="Hauptnavigation">' not in s: continue
        gesamt += 1
        neu = bearbeite(rel, s)
        if neu != s:
            n += 1
            if not pruefen:
                open(p, 'w', encoding='utf-8').write(neu)
    print(f'{n} von {gesamt} Seiten mit Navigation {"würden geändert" if pruefen else "angepasst"} (Navigation 2027)')
    if pruefen and n: sys.exit(1)


if __name__ == '__main__':
    main()
