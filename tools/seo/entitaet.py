"""Eine Firma, ein Datensatz: hält die Firmenangaben im JSON-LD auf allen Seiten widerspruchsfrei.

Hintergrund: Suchmaschinen und KI-Suche ordnen Angaben über die @id einer Firma zu. Steht dieselbe
Firma auf jeder Leistungsseite noch einmal mit eigenen (abweichenden) Öffnungszeiten, Gebieten und
Bildern, entstehen Widersprüche. Die vollständigen Angaben stehen deshalb nur auf der Startseite.

1. Startseite (Knoten #identity): Typ, Beschreibung (freigegebene Positionierung) und Erreichbarkeit
   (contactPoint mit hoursAvailable – Telefon/WhatsApp/E-Mail; Studio-Besuche nach Vereinbarung, keine
   Ladenöffnungszeiten) kommen aus FIRMA. WebSite-Knoten (#website) mit Verweis auf die Firma; Inhaber als
   Person mit eigener @id; Leistungskatalog aus der zentralen Preisquelle tools/preise/preisliste.json –
   vorhandene Einträge werden aktualisiert (Preis, Einheit), fehlende ergänzt.
2. Alle übrigen Seiten (auch Unterordner wie angebote/, ki-loesungen/): jeder Knoten mit @id #identity –
   provider, author, publisher, about, mainEntity oder ein eigener Wurzelknoten – wird auf den Verweis gekürzt
   (Typ, @id, Name, URL, Telefon, Adresse; beim publisher zusätzlich das Logo) – abweichende Kopien von
   Öffnungszeiten, Gebiet, Profilen usw. entfallen.
3. Über uns: Inhaber verweist auf dieselbe Person-@id.

Es werden keine neuen Tatsachen erfunden: FIRMA enthält nur Angaben aus CLAUDE.md, llms.txt und dem
Impressum. Offen beim Inhaber (nicht geändert, siehe intern/masar-2027): Kartenpunkt „geo“ (nicht mit dem
Unternehmensprofil abgeglichen), legalName/Steuernummer (Rechtsprüfung), Sprachen des Inhabers (darum ohne
knowsLanguage an der Person; die Beratungssprachen der Firma bleiben).
Idempotent; geänderte Blöcke werden mit Einrückung 2 geschrieben.
Aufruf: python3 tools/seo/entitaet.py   (--dry zeigt nur, was sich ändern würde)
"""
import os, re, sys, json

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'preise'))
import preise as PREISE   # noqa: E402

BASIS = 'https://masar-werbeagentur.de'
IDENTITY, WEBSITE, INHABER = BASIS + '/#identity', BASIS + '/#website', BASIS + '/#inhaber'
KARTE = 'https://maps.app.goo.gl/kZ53GHfQ9HxUvxHg8'   # Google-Unternehmensprofil (Link vom Inhaber, 27.11.2026)
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
BEHALTEN = ('@type', '@id', 'name', 'url', 'telephone', 'address')
BEHALTEN_ZUSATZ = {'publisher': ('logo',), 'mainEntity': ('founder',), None: ('@context',)}
# Ordner ohne öffentliche Seiten bzw. mit eigenständigen Seiten (noindex), die die Pipeline nicht anfasst
OHNE_ORDNER = {'.git', '.claude', 'node_modules', 'tools', 'admin', 'docs', 'data', 'intern', 'uploads', 'api',
               'destadsmuur', 'qr', 'videos', 'og', 'referenzen', 'fonts', 'img', 'images', 'css', 'js'}
TAGE = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
SPRACHEN = ['de', 'ar', 'en', 'tr']   # Beratungssprachen (CLAUDE.md: Deutsch, Englisch, Arabisch, Türkisch)

# Freigegebene Positionierung (Mandat 2027) + belegte Fakten (llms.txt, CLAUDE.md)
BESCHREIBUNG = ('Masar Werbeagentur begleitet Unternehmen von der ersten Idee bis zur fertigen Werbelösung. '
                'Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. '
                'Die Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe. '
                'Studio in Berlin-Wedding (Bristolstraße 19E) – einziger Standort, keine Filialen. '
                'Leistungen: Schilder, Leuchtreklame, Fahrzeug- und Schaufensterbeschriftung, Fensterfolien, PVC-Banner, Druck, '
                'Grafikdesign, Webdesign, Social Media und KI-Lösungen. Einsatzgebiet: Berlin und Brandenburg, Dresden betreut aus Berlin; '
                'Werbetechnik, Druck und Design auch in Nordrhein-Westfalen und Hamburg mit Partnerbetrieben vor Ort (ohne Niederlassung). '
                'Messebau und Expressdruck nur in Berlin.')
FIRMA = {
    '@type': ['LocalBusiness', 'ProfessionalService'],
    'description': BESCHREIBUNG,
    # Erreichbarkeit statt Ladenöffnung (SEO-04): Mo–Sa 08–20 Uhr per Telefon/WhatsApp/E-Mail (llms.txt, Kontaktblock
    # der Startseite „Erreichbarkeit“), Besuche „Termin nach Vereinbarung“; Beratungstermine laut termin.html/CLAUDE.md.
    'contactPoint': [
        {'@type': 'ContactPoint', 'contactType': 'customer service', 'telephone': '+49 178 5143918',
         'email': 'info@masar-werbeagentur.de', 'url': 'https://wa.me/491785143918',
         'description': 'Erreichbar per Telefon, WhatsApp und E-Mail. Besuche im Studio in Berlin-Wedding nach Terminvereinbarung.',
         'availableLanguage': SPRACHEN, 'areaServed': ['DE'],
         'hoursAvailable': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': TAGE, 'opens': '08:00', 'closes': '20:00'}]},
        {'@type': 'ContactPoint', 'contactType': 'Kostenlose Beratung (Termin)', 'url': BASIS + '/termin.html',
         'description': 'Kostenlose Beratung per Telefon, WhatsApp-Video oder vor Ort (nur Berlin) – Termin online buchen.',
         'availableLanguage': SPRACHEN,
         'hoursAvailable': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': TAGE[:5], 'opens': '09:00', 'closes': '18:00'},
                            {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Saturday'], 'opens': '10:00', 'closes': '14:00'}]},
    ],
}
ENTFERNEN = ('openingHoursSpecification', 'openingHours')   # keine Ladenöffnungszeiten behaupten (Studio nach Vereinbarung)

PERSON = {'@type': 'Person', '@id': INHABER, 'name': 'Amjad Alblili', 'jobTitle': 'Inhaber, Mediengestalter',
          'worksFor': {'@id': IDENTITY}}

WEBSITE_KNOTEN = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': WEBSITE, 'url': BASIS + '/',
                  'name': 'Masar Werbeagentur', 'alternateName': 'Masar', 'inLanguage': 'de-DE',
                  'publisher': {'@id': IDENTITY}}


def listenpreise():
    """(Name, Seite, Netto-Preis ab Berlin, unitCode, unitText) – aus tools/preise/preisliste.json."""
    return PREISE.katalog(PREISE.laden())


def angebot(name, seite, preis, einheit, einheit_text=None):
    ps = {'@type': 'UnitPriceSpecification' if einheit else 'PriceSpecification', 'minPrice': preis,
          'priceCurrency': 'EUR', 'valueAddedTaxIncluded': False}
    if einheit: ps['unitCode'] = einheit
    if einheit and einheit_text: ps['unitText'] = einheit_text
    return {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': name, 'url': f'{BASIS}/{seite}'},
            'priceSpecification': ps}


def knoten(d):
    if isinstance(d, list): return d
    if isinstance(d, dict) and isinstance(d.get('@graph'), list): return d['@graph']
    return [d]


def _kurz(p, schluessel, aend):
    halten = BEHALTEN + BEHALTEN_ZUSATZ.get(schluessel, ())
    weg = [k for k in p if k not in halten]
    if weg:
        for k in weg: del p[k]
        aend.append(f'{schluessel or "Wurzelknoten"} gekürzt')


def kuerzen(o, aend, schluessel=None, start=False):
    """Jeder Knoten mit @id #identity (außer dem vollständigen Knoten der Startseite): nur die Verweis-Felder behalten."""
    if isinstance(o, list):
        for x in o: kuerzen(x, aend, schluessel, start)
        return
    if not isinstance(o, dict): return
    if o.get('@id') == IDENTITY and not (start and 'hasOfferCatalog' in o):
        _kurz(o, schluessel, aend)
    for k, v in o.items():
        if k == '@graph': kuerzen(v, aend, None, start)
        elif isinstance(v, (dict, list)): kuerzen(v, aend, k, start)


def _basisname(n):
    return n.split(' (')[0]


def startseite(d, aend):
    for o in knoten(d):
        if not isinstance(o, dict) or o.get('@id') != IDENTITY or 'hasOfferCatalog' not in o: continue
        for k, v in FIRMA.items():
            if o.get(k) != v: o[k] = json.loads(json.dumps(v)); aend.append(k)
        for k in ENTFERNEN:
            if k in o: del o[k]; aend.append(f'{k} entfernt')
        if o.get('founder') != {'@id': INHABER} and o.get('founder') != PERSON:
            o['founder'] = dict(PERSON); aend.append('Inhaber mit @id')
        gebiet = o.get('areaServed')
        if isinstance(gebiet, list):
            # Dresden wird bedient (Inhaber, 27.11.2026)
            if not any(x.get('name') == 'Dresden' for x in gebiet):
                gebiet.append({'@type': 'City', 'name': 'Dresden'}); aend.append('Dresden im Gebiet')
            # „Teltow & Kleinmachnow“ sind zwei Orte (E-12)
            for i, x in enumerate(gebiet):
                if x.get('name') == 'Teltow & Kleinmachnow':
                    gebiet[i:i + 1] = [{'@type': 'City', 'name': 'Teltow'}, {'@type': 'City', 'name': 'Kleinmachnow'}]
                    aend.append('Teltow/Kleinmachnow getrennt'); break
        if o.get('hasMap') != KARTE:
            o['hasMap'] = KARTE; aend.append('Kartenprofil')
        if isinstance(o.get('sameAs'), list) and KARTE not in o['sameAs']:
            o['sameAs'].append(KARTE); aend.append('sameAs Kartenprofil')
        liste = o['hasOfferCatalog']['itemListElement']
        vorhanden = {_basisname(a['itemOffered']['name']): a for a in liste}
        for e in listenpreise():
            soll = angebot(*e)
            a = vorhanden.get(_basisname(e[0]))
            if a is None:
                if os.path.exists(os.path.join(ROOT, e[1])): liste.append(soll); aend.append('Katalog + ' + e[0])
            elif a != soll:
                a.clear(); a.update(soll); aend.append('Katalog ' + e[0])
        bekannt = {_basisname(e[0]) for e in listenpreise()}
        for a in liste:
            if _basisname(a['itemOffered']['name']) not in bekannt:
                print(f'  Hinweis: Katalogeintrag ohne Preisquelle: {a["itemOffered"]["name"]}')


def ueber_uns(d, aend):
    for o in knoten(d):
        m = o.get('mainEntity') if isinstance(o, dict) else None
        if isinstance(m, dict) and m.get('@id') == IDENTITY and m.get('founder') != {'@type': 'Person', '@id': INHABER, 'name': 'Amjad Alblili'}:
            m['founder'] = {'@type': 'Person', '@id': INHABER, 'name': 'Amjad Alblili'}; aend.append('Inhaber-Verweis')


def seiten(root=None):
    """Alle öffentlichen HTML-Seiten (rekursiv, ohne Werkzeug-, Daten- und eigenständige Ordner)."""
    root = root or ROOT
    out = []
    for d, ds, fs in os.walk(root):
        ds[:] = sorted(x for x in ds if x not in OHNE_ORDNER and not x.startswith('.'))
        out += [os.path.join(d, f) for f in sorted(fs) if f.endswith('.html')]
    return sorted(out)


def main():
    dry = '--dry' in sys.argv
    n = 0
    for pfad in seiten():
        rel = os.path.relpath(pfad, ROOT)
        alt = open(pfad, encoding='utf-8').read()
        alle = []

        def ersetze(m):
            try: d = json.loads(m.group(2))
            except ValueError: return m.group(0)
            aend = []
            kuerzen(d, aend, start=(rel == 'index.html'))
            if rel == 'index.html': startseite(d, aend)
            if rel == 'ueber-uns.html': ueber_uns(d, aend)
            if not aend: return m.group(0)
            alle.extend(aend)
            return m.group(1) + '\n' + json.dumps(d, ensure_ascii=False, indent=2) + '\n' + m.group(3)

        neu = LD.sub(ersetze, alt)
        if rel == 'index.html' and WEBSITE not in neu:
            m = LD.search(neu)
            block = '\n<script type="application/ld+json">\n' + json.dumps(WEBSITE_KNOTEN, ensure_ascii=False, indent=2) + '\n</script>'
            neu = neu[:m.end()] + block + neu[m.end():]
            alle.append('WebSite-Knoten')
        if neu != alt:
            n += 1
            print(f'  {rel}: {", ".join(sorted(set(alle)))}')
            if not dry: open(pfad, 'w', encoding='utf-8').write(neu)
    print(f'{n} Seiten ' + ('würden geändert' if dry else 'geändert'))


if __name__ == '__main__':
    main()
