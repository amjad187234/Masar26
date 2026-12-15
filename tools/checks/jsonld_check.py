"""JSON-LD-Prüfer (nur lesen): strukturierte Daten aller öffentlichen Seiten.

    python3 tools/checks/jsonld_check.py [--kurz]

1. Jeder <script type="application/ld+json">-Block ist gültiges JSON mit @context auf oberster Ebene.
2. Genau ein vollständiger Firmenknoten @id …/#identity (auf der Startseite, mit hasOfferCatalog); auf allen anderen Seiten
   nur Verweise (Typ, @id, Name, URL, Telefon, Adresse; publisher zusätzlich logo, mainEntity zusätzlich founder).
3. Firmenknoten: Typ LocalBusiness/ProfessionalService ohne „PrintShop“ und ohne Handwerks-Typen; Pflichtfelder name,
   description (beginnt mit der freigegebenen Beschreibung), url, telephone, email, address (Bristolstraße 19E, 13349 Berlin),
   contactPoint mit hoursAvailable; keine openingHoursSpecification/openingHours (Studio nach Terminvereinbarung).
4. Keine Adresse außer Bristolstraße 19E, 13349 Berlin; keine Bewertungen (aggregateRating/review) ohne sichtbare Bewertungen.
5. VideoObject: name, description, thumbnailUrl, contentUrl, uploadDate; Vorschaubild und Video liegen als Datei vor.
6. FAQPage: jede Frage mit Antworttext.
Exit-Code 1 bei Fehlern.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'seo'))
import gemeinsam as G   # noqa: E402

BASIS = 'https://masar-werbeagentur.de'
IDENTITY = BASIS + '/#identity'
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
VERBOTENE_TYPEN = {'PrintShop', 'HomeAndConstructionBusiness', 'Electrician', 'GeneralContractor', 'HousePainter', 'Plumber',
                   'RoofingContractor', 'Locksmith', 'AutoBodyShop', 'AutoRepair', 'HVACBusiness'}
BEHALTEN = {'@type', '@id', 'name', 'url', 'telephone', 'address', '@context'}
ZUSATZ = {'publisher': {'logo'}, 'mainEntity': {'founder'}}
BESCHREIBUNG = ('Masar Werbeagentur begleitet Unternehmen von der ersten Idee bis zur fertigen Werbelösung. '
                'Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. '
                'Die Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe.')


def typen(o):
    t = o.get('@type', [])
    return t if isinstance(t, list) else [t]


def knoten(o, schluessel=None):
    """(Objekt, Schlüssel unter dem es steht) für alle Objekte, auch verschachtelt."""
    if isinstance(o, list):
        for x in o: yield from knoten(x, schluessel)
    elif isinstance(o, dict):
        yield o, schluessel
        for k, v in o.items():
            if isinstance(v, (dict, list)): yield from knoten(v, None if k == '@graph' else k)


def lokal(url):
    if not isinstance(url, str) or not url.startswith(BASIS + '/'): return None
    return os.path.join(G.ROOT, url[len(BASIS) + 1:])


def main():
    a = G.args()
    B = G.Bericht('jsonld_check')
    voll = []
    for pfad in G.html_seiten():
        r = G.rel(pfad); s = G.lies(pfad)
        for m in LD.finditer(s):
            wo = f'{r}:{G.zeile(s, m.start())}'
            try: d = json.loads(m.group(1))
            except ValueError as e:
                B.fehler(wo, f'ungültiges JSON: {e}'); continue
            for top in (d if isinstance(d, list) else [d]):
                if isinstance(top, dict) and '@context' not in top: B.fehler(wo, 'oberster Knoten ohne @context')
            for o, k in knoten(d):
                ty = typen(o)
                schlecht = VERBOTENE_TYPEN & set(ty)
                if schlecht and (o.get('@id') == IDENTITY or str(o.get('name', '')).startswith('Masar')):
                    B.fehler(wo, f'Firmenknoten mit Typ {sorted(schlecht)} – Masar ist eine Werbeagentur (kein Druck-/Handwerksbetrieb)')
                if o.get('@id') == IDENTITY:
                    if 'hasOfferCatalog' in o: voll.append((r, wo, o))
                    else:
                        zu_viel = set(o) - BEHALTEN - ZUSATZ.get(k, set())
                        if zu_viel: B.fehler(wo, f'Kopie des Firmenknotens ({k or "Wurzel"}) mit {sorted(zu_viel)} – nur Verweis erlaubt (entitaet.py)')
                    for f in ('openingHoursSpecification', 'openingHours'):
                        if f in o: B.fehler(wo, f'{f} am Firmenknoten – Erreichbarkeit gehört in contactPoint.hoursAvailable (keine Ladenöffnung)')
                adr = o.get('address')
                if isinstance(adr, dict) and adr.get('streetAddress') and ('Bristolstraße 19E' not in adr.get('streetAddress', '') or adr.get('postalCode') != '13349'):
                    B.fehler(wo, f'Adresse ≠ Bristolstraße 19E, 13349 Berlin (einziger Standort): {adr}')
                for f in ('aggregateRating', 'review'):
                    if f in o: B.fehler(wo, f'{f} im JSON-LD – nur mit echten, sichtbaren Bewertungen')
                if 'VideoObject' in ty:
                    for f in ('name', 'description', 'thumbnailUrl', 'contentUrl', 'uploadDate'):
                        if not o.get(f): B.fehler(wo, f'VideoObject ohne {f}')
                    for f in ('thumbnailUrl', 'contentUrl'):
                        lp = lokal(o.get(f))
                        if lp and not os.path.exists(lp): B.fehler(wo, f'VideoObject {f} fehlt als Datei: {o.get(f)}')
                    if not re.match(r'^\d{4}-\d{2}-\d{2}', str(o.get('uploadDate', ''))): B.fehler(wo, 'VideoObject uploadDate kein Datum')
                if 'FAQPage' in ty:
                    for q in o.get('mainEntity', []):
                        if not (isinstance(q, dict) and q.get('name') and (q.get('acceptedAnswer') or {}).get('text')):
                            B.fehler(wo, f'FAQ-Frage ohne Antworttext: {str(q)[:80]}')
    if len(voll) != 1:
        B.fehler('*', f'{len(voll)} vollständige Firmenknoten #identity (erwartet: genau einer auf index.html): {[v[0] for v in voll]}')
    for r, wo, o in voll:
        if r != 'index.html': B.fehler(wo, 'vollständiger Firmenknoten außerhalb der Startseite')
        ty = set(typen(o))
        if not {'LocalBusiness', 'ProfessionalService'} <= ty: B.fehler(wo, f'Firmentyp {sorted(ty)} – erwartet LocalBusiness + ProfessionalService')
        for f in ('name', 'description', 'url', 'telephone', 'email', 'address', 'contactPoint', 'areaServed', 'founder'):
            if not o.get(f): B.fehler(wo, f'Firmenknoten ohne {f}')
        if not str(o.get('description', '')).startswith(BESCHREIBUNG):
            B.fehler(wo, 'description beginnt nicht mit der freigegebenen Beschreibung (Positionierung 2027)')
        cps = o.get('contactPoint') or []
        if not any(isinstance(c, dict) and c.get('hoursAvailable') for c in (cps if isinstance(cps, list) else [cps])):
            B.fehler(wo, 'contactPoint ohne hoursAvailable (Erreichbarkeit Telefon/WhatsApp/E-Mail)')
        if 'geo' in o: B.hinweis(wo, 'geo-Punkt nicht mit dem Google-Unternehmensprofil abgeglichen (Inhaber, E-10)')
        if 'taxID' in o: B.hinweis(wo, 'taxID (Steuernummer) öffentlich – Entscheidung Inhaber/Steuerberater (SEO-16)')
        if 'legalName' in o: B.hinweis(wo, f'legalName „{o["legalName"]}“ – Rechtsprüfung offen (E-07)')
    return B.ausgeben(a['kurz'])


if __name__ == '__main__':
    sys.exit(main())
