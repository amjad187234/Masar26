"""Preis-Prüfer: Website gegen die zentrale Preisquelle tools/preise/preisliste.json (nur lesen).

    python3 tools/checks/preise_check.py           Fehler und Hinweise (Hinweise gekürzt)
    python3 tools/checks/preise_check.py --alle    alle Hinweise, bei Sammel-Einträgen jede Fundstelle
    python3 tools/checks/preise_check.py --kurz    Fehler, alle Hinweise „ohne PD-ID“/„neu“/„nicht mehr gefunden“, eine Zeile mit allen
                                                   offenen PD-IDs und die Zusammenfassung (so laufen build_all.py und die GitHub-Prüfung)
    python3 tools/checks/preise_check.py --bestand-schreiben   Bestandsliste tools/checks/preise_bestand.json neu schreiben
                                                   (nur nach Prüfung jeder gemeldeten neuen Preisnennung)

Geprüft in allen öffentlichen HTML-Seiten (sichtbarer Text, Kopf, JSON-LD), in den Skripten und in llms.txt/llms-full.txt/preise.md:
1. Jeder Betrag „ab N €“ oder „N € netto“ (auch mit Cent, z. B. „ab 129,90 € netto“), vor dem ein Leistungswort aus der Preisquelle
   steht (z. B. „Firmenschild ab 149 €“):
   - Wert = aktiver Preis dieser Leistung (Berlin oder NRW/Hamburg) → in Ordnung,
   - Wert = alter, ersetzter Preis (Archiv) direkt hinter dem Leistungswort → immer Fehler,
   - Archivwert der nächstgelegenen Leistung, aber nicht direkt dahinter („Leuchtbuchstaben – ab 199 €“) → „Archivwert in der Nähe“:
     Fehler, außer ein anderer aktiver Preis im Suchfenster erklärt den Betrag (dann Hinweis) oder die Stelle hat eine PD-ID,
   - Wert unbekannt und das Leistungswort steht direkt davor → Fehler (Widerspruch), sonst Hinweis.
   Preisspannen („99–149 € netto“) und Vergleiche („statt ab 149 €“) werden nicht mehr stillschweigend übersprungen.
1b. Preisnennungen OHNE Leistungswort (Tabellenzellen, Paketkarten, umbrochene Texte): jede Nennung muss durch einen PD-Eintrag
   (Textmuster) oder die Bestandsliste tools/checks/preise_bestand.json (Datei + Betrag + Anzahl) erklärt sein – sonst Hinweis
   „neue Preisnennung … ohne PD-ID“ (auch mit --kurz sichtbar).
1c. Zahlen-Preise im JSON-LD der Unterseiten (Offer/PriceSpecification: price, minPrice, lowPrice ohne €-Zeichen): der Betrag muss
   im sichtbaren Text der Seite stehen (sonst Fehler) und läuft wie ein sichtbarer Preis durch 1./1b. (price 0 = kostenlos, ausgenommen).
2. Kopf (Titel, Meta-, OG- und Twitter-Beschreibung): jeder Preis mit „netto“ (PAngV – Privatkunden lesen Snippets als Endpreis).
3. Bruttoangaben „(… € brutto)“ = Netto × 1,19, kaufmännisch gerundet (wie tools/seo/brutto.py).
4. Leistungskatalog der Startseite (JSON-LD hasOfferCatalog) = Preisquelle; Preistabelle in CLAUDE.md = Preisquelle.
5. Preistabelle des Anfrage-Assistenten (assistent.js): Paare Berlin/NRW gegen die Quelle.
6. Belege zum Leistungsumfang (preisliste.json „leistungen_beleg“): jedes Zitat steht noch auf der genannten Seite.

Offene Punkte ohne stille Ausnahmen (seit 14.12.2026, ersetzt die frühere Liste BEKANNT): tools/checks/preise_offen.json.
Jede bekannte Abweichung hat dort eine PD-ID (Entscheidungsunterlage intern/masar-2027/PRICE-DECISIONS-2027.md, nicht im Repository):
   offen     → bei JEDEM Lauf sichtbar: als Hinweis mit PD-ID und (auch mit --kurz) in der Sammelzeile „offen beim Inhaber“.
               Ein offener Eintrag macht aus einem Widerspruch einen Hinweis – der Build bleibt grün, der Punkt bleibt sichtbar.
   geprueft  → kein Widerspruch zur Preisquelle (z. B. Rechenbeispiel aus Listenpreisen); Quelle steht im Eintrag, Sammelzeile mit PD-IDs.
   „fundstellen“ = Befunde der Stichwort-Prüfung (Schlüssel Datei + Ort + Betrag + Leistung + Befundart + bei Assistent-Zeilen
                   das Wertepaar Berlin/NRW + laufende Nummer) – ein neuer Befund anderer Art oder Leistung erbt nie eine PD-ID;
                   ein „geprueft“-Eintrag nimmt nur Befunde der Art „unbekannt“/„spanne“ auf, nie „widerspruch“/„archiv“,
   „zusatz“      = Stellen, die die Stichwort-Prüfung nicht sieht oder früher übersprang (Vergleichspreise „statt … einzeln“,
                   Spannen, data-preis="extern", Preise ohne Leistungswort) – Suche per Textmuster (über Zeilenumbrüche hinweg),
                   dazu Leistungsangaben „unklar“. „anzahl“ = erwartete Fundstellen je Datei: mehr → „neue Fundstelle – prüfen“,
                   weniger → Hinweis; ein Teilmuster ohne Treffer → „Teilmuster k von PD-xx nicht gefunden“.
                   Ein Textmuster-Treffer deckt nur seinen eigenen Textbereich ab, nie andere Beträge derselben Zeile.
Nicht eingetragene Abweichungen: Fehler (direkter Widerspruch) bzw. Hinweis „ohne PD-ID“. Eingetragene Stellen, die nicht mehr
vorkommen, meldet der Prüfer ebenfalls (Eintrag erledigt? Datei und Unterlage nachziehen). Ein Archivwert direkt am Leistungswort
ist nie „offen“ (immer Fehler); ein Archivwert in der Nähe ist ohne PD-ID ein Fehler.
Hinweise „ohne PD-ID“, „neu“, „nicht mehr gefunden“ erscheinen auch mit --kurz (unter GitHub Actions zusätzlich als ::warning).
Exit-Code 1 nur bei Fehlern.
"""
import collections, html, json, os, re, sys
from decimal import Decimal

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(HIER, '..', 'preise'))
import gemeinsam as G   # noqa: E402
import preise as P      # noqa: E402

OFFEN_DATEI = os.path.join(HIER, 'preise_offen.json')
BESTAND_DATEI = os.path.join(HIER, 'preise_bestand.json')
ARTEN = ('archiv', 'archiv_nah', 'widerspruch', 'unbekannt', 'spanne')
ARTEN_GEPRUEFT = ('unbekannt', 'spanne')   # nur diese Befundarten darf ein „geprueft“-Eintrag aufnehmen
LD_PREIS_FELDER = ('price', 'minPrice', 'lowPrice', 'maxPrice', 'highPrice')
UNTERLAGE = 'intern/masar-2027/PRICE-DECISIONS-2027.md'
UNTERLAGE_SKRIPT = 'intern/masar-2027/preis_entscheidungen/erzeugen.py'
WORT = r'(?<![A-Za-zÄÖÜäöüß-])'
PREIS = re.compile(r'(?<![\d.,])(?P<ab>(?<![A-Za-zÄÖÜäöüß])[Aa]b\s+)?(?P<n>\d{1,3}(?:\.\d{3})*)(?:,(?P<c>\d{2}))?\s?€'
                   r'(?P<e>\s?/\s?(?:m²|Monat|Buchstabe|Stück|Motiv)|\s(?:pro|je)\s(?:m²|Monat|Buchstabe|Leuchtbuchstabe|Stück|Motiv|Banner))?'
                   r'(?P<net>,?\s?(?:netto|Netto))?')
BRUTTO = re.compile(r'\((\d{1,3}(?:\.\d{3})*(?:,\d{2})?)\s?€ brutto\)')
EXTERN = re.compile(r'<span data-preis="extern">.*?</span>', re.S)
LD_BLOCK = re.compile(r'<script type="application/ld\+json"[^>]*>.*?</script>', re.S)
KOPF_FELDER = re.compile(r'<title>(?P<t>.*?)</title>|<meta (?:name|property)="(?P<k>description|og:title|og:description|twitter:title|twitter:description)" content="(?P<v>[^"]*)"', re.S)
PAKET = re.compile(r'\b(?:zahlen|Paket|Pakete|Paketpreis|insgesamt|zusammen|komplett|Set|inklusive|inkl)\b')
ZITAT = re.compile(r'„([^“]+)“')
STATT = re.compile(r'\bstatt (?:ab )?\d{1,3}(?:\.\d{3})* € einzeln')
SPANNE_NETTO = re.compile(r'(?<![\d.,])\d{1,3}(?:\.\d{3})*\s?(?:€\s?)?[–-]\s?\d{1,3}(?:\.\d{3})*\s?€(?:\s?/\s?[A-Za-zäöüß²]+)?,?\s(?:netto|Netto)')
BELEG_DATEI = re.compile(r'([a-z0-9][a-z0-9/_-]*\.(?:html|js|txt|md)):')
NAH = 30          # Zeichen zwischen Leistungswort und Preis, damit der Preis eindeutig zur Leistung gehört
SUCHFENSTER = 70  # so weit vor dem Preis wird nach einem Leistungswort gesucht
# Namen in der Preistabelle von CLAUDE.md → id in preisliste.json
CLAUDE_NAMEN = {'Schilder': 'schilder', 'Tür-/Klingelschild': 'tuerschild', 'Firmenschild': 'firmenschild',
                'Einzelbuchstaben': 'einzelbuchstaben', 'Acrylglasschild': 'acrylglasschild', 'Praxis-/Kanzleischild': 'praxisschild',
                'Leuchtbuchstaben (je Buchstabe)': 'leuchtbuchstaben', 'Schaufensterbeschriftung': 'schaufensterbeschriftung',
                'Milchglas/Sichtschutz': 'sichtschutz', 'Milchglas nach Maß': 'milchglas_mass', 'Aktionsfolie': 'aktionsfolie',
                'Lochfolie (m²)': 'lochfolie', 'Fahrzeug-Teilbeschriftung': 'fahrzeug_teil', 'PVC-Banner (m²)': 'pvc_banner',
                'Mesh-Banner (m²)': 'mesh_banner', 'Blockout-Banner (m²)': 'blockout_banner', 'Banner-Mindestpreis': 'banner_mindest'}


def daten():
    d = P.laden()
    werte, archiv, woerter = {}, {}, []
    for p in P.aktive(d):
        werte[p['id']] = set(p['netto'].values())
        for w in p.get('stichwoerter', []):
            woerter.append((re.compile(WORT + re.escape(w)), p['id'], w))
    for a in P.archiv(d):
        archiv.setdefault(a['id'], set()).update(v for v in a['netto'].values() if v not in werte.get(a['id'], ()))
    return d, werte, archiv, woerter


def offen_laden(pfad=OFFEN_DATEI):
    """tools/checks/preise_offen.json → (Fundstellen-Index, Zusatz-Liste, Fehlerliste)."""
    fehler = []
    try:
        with open(pfad, encoding='utf-8') as f: o = json.load(f)
    except (OSError, ValueError) as e:
        return {}, [], [f'{os.path.relpath(pfad, G.ROOT)} nicht lesbar ({e})']
    idx, gesehen = {}, set()
    for e in o.get('fundstellen', []) + o.get('zusatz', []):
        pd = e.get('pd', '')
        if not re.fullmatch(r'PD-\d{2,3}', pd): fehler.append(f'ungültige PD-ID {pd!r}')
        if pd in gesehen: fehler.append(f'PD-ID doppelt: {pd}')
        gesehen.add(pd)
        if e.get('status') not in ('offen', 'geprueft'): fehler.append(f'{pd}: Status {e.get("status")!r} (erlaubt: offen, geprueft)')
        if e.get('status') == 'geprueft' and not e.get('quelle'): fehler.append(f'{pd}: „geprueft“ ohne Quelle')
    for e in o.get('fundstellen', []):
        if e.get('art') not in ARTEN or 'id' not in e:
            fehler.append(f'{e.get("pd")}: Fundstelle ohne Leistung/Befundart (id, art) – mit {UNTERLAGE_SKRIPT} neu erzeugen'); continue
        if e.get('status') == 'geprueft' and e['art'] not in ARTEN_GEPRUEFT:
            fehler.append(f'{e["pd"]}: „geprueft“ darf keinen Befund der Art „{e["art"]}“ aufnehmen (nur {", ".join(ARTEN_GEPRUEFT)})')
        k = eintrag_schluessel(e)
        if k in idx: fehler.append(f'{e["pd"]}: gleicher Schlüssel wie {idx[k]["pd"]}')
        idx[k] = e
    return idx, o.get('zusatz', []), fehler


def eintrag_schluessel(e):
    """Schlüssel eines Eintrags in preise_offen.json – gleich aufgebaut wie schluessel() für Befunde."""
    return (e['datei'], e['ort'], str(e.get('betrag', e.get('eintrag'))), e.get('id') or '', e['art'], e.get('werte', ''), int(e.get('nr', 1)))


def zahl(m):
    """Betrag eines PREIS-Treffers: ganze Euro als int, mit Cent als Text „129,90“ (nie gleich einem Listenpreis)."""
    n = int(m.group('n').replace('.', ''))
    return f'{n},{m.group("c")}' if m.group('c') and m.group('c') != '00' else n


def leistung_vor(text, pos, woerter):
    """Nächstgelegenes Leistungswort vor pos (im Suchfenster): (id, Wort, Abstand, Zwischentext) oder None."""
    start = max(0, pos - SUCHFENSTER)
    best = None
    for rx, pid, w in woerter:
        for m in rx.finditer(text, start, pos):
            if best is None or m.end() > best[3] or (m.end() == best[3] and len(w) > len(best[1])):
                best = (pid, w, m.start(), m.end())
    if not best: return None
    zwischen = text[best[3]:pos]
    return best[0], best[1], len(zwischen), zwischen


def leistungen_im_fenster(text, pos, woerter):
    """Alle Leistungs-ids mit einem Leistungswort im Suchfenster vor pos."""
    start = max(0, pos - SUCHFENSTER)
    return {pid for rx, pid, w in woerter if rx.search(text, start, pos)}


def pruefe_text(datei, text, zeile0, D, ort):
    """Befunde der Stichwort-Prüfung als Liste von dicts (art: archiv | archiv_nah | widerspruch | unbekannt | spanne)."""
    d, werte, archiv, woerter = D
    out = []
    text = EXTERN.sub(lambda m: ' ' * len(m.group(0)), text)   # extern markierte Beträge: eigene Prüfung (zusatz, PD-ID)
    text = BRUTTO.sub(lambda m: ' ' * len(m.group(0)), text)
    for m in PREIS.finditer(text):
        if not (m.group('ab') or m.group('net')): continue          # nur „ab …“ oder „… netto“ sind Listenpreis-Kandidaten
        n = zahl(m)                                                 # Cent-Beträge: Text „129,90“ – nie ein Listenpreis (Review PD-V05)
        vor = text[max(0, m.start() - 12):m.start()]
        spanne = re.search(r'\d\s*(?:€\s*)?[–-]\s*$', vor) is not None   # Obergrenze einer Spanne „80–150 €“
        l = leistung_vor(text, m.start(), woerter)
        if not l: continue
        pid, wort, abstand, zwischen = l
        if n in werte[pid] and not spanne: continue
        f = {'datei': datei, 'zeile': zeile0 + text.count(chr(10), 0, m.start()), 'ort': ort, 'betrag': n, 'wort': wort, 'id': pid, 'werte': '',
             'kontext': text[max(0, m.start() - 45):m.end()].strip().replace('\n', ' '),
             'soll': '/'.join(str(x) for x in sorted(werte[pid]))}
        # eindeutig nur, wenn das Leistungswort direkt vor dem Preis steht – nicht bei Paketen und Sammelpreisen
        eng = (abstand <= NAH and not re.search(r'[\d.;!?]|\s[–-]\s', zwischen) and not PAKET.search(zwischen)
               # Doppelpunkt nur direkt hinter dem Leistungswort („Lochfolie (pro m²): ab 45 €“), sonst Sammeltext
               and (':' not in zwischen or re.fullmatch(r'\s*(?:\([^)]*\))?\s*:\s*(?:ab\s*)?', zwischen) is not None))
        if spanne: f['art'] = 'spanne'
        elif eng and n in archiv.get(pid, ()): f['art'] = 'archiv'
        elif eng: f['art'] = 'widerspruch'
        elif n in archiv.get(pid, ()):
            # Archivwert der nächstgelegenen Leistung, nicht direkt dahinter (Review PD-R06)
            f['art'] = 'archiv_nah'
            f['erklaert'] = sorted(q for q in leistungen_im_fenster(text, m.start(), woerter) if q != pid and n in werte.get(q, ()))
        else: f['art'] = 'unbekannt'
        out.append(f)
    return out


def pruefe_kopf(B, datei, s, D):
    funde = []
    kopf = s.split('</head>', 1)[0]
    for m in KOPF_FELDER.finditer(kopf):
        feld = m.group('k') or 'title'
        wert = G.klartext(m.group('t') if m.group('t') is not None else m.group('v'))
        if '€' in wert: funde += pruefe_text(datei, wert, G.zeile(s, m.start()), D, feld)
        for p in PREIS.finditer(wert):
            if p.group('net'): continue
            rest = wert[p.end():]
            satz = re.split(r'(?<=[.!?])\s', rest, maxsplit=1)[0]
            # „ab 149 € je Buchstabe netto“, „ab 29 €/m² netto“ oder Sammelangabe am Satzende („…, ab 690 € – netto.“)
            if re.match(r'\s*(?:/\s?\S+|je \S+|pro \S+)?\s*[–-]?\s*netto\b', rest[:25]) or re.search(r'[–(]\s*netto\)?\s*[.!?]?\s*$', satz):
                continue
            B.fehler(f'{datei}:{G.zeile(s, m.start())}', f'{feld}: Preis ohne „netto“ (PAngV): …{wert[max(0, p.start() - 30):p.end() + 10]}')
    return funde


def pruefe_brutto(B, datei, text, zeile0, mwst):
    """text = Klartext einer Zeile: jedes „(… € brutto)“ muss zum Betrag direkt davor passen."""
    for m in BRUTTO.finditer(text):
        davor = text[max(0, m.start() - 160):m.start()]
        netto = list(re.finditer(r'(?<![\d.,])(\d{1,3}(?:\.\d{3})*)(?:,(\d{2}))?\s?€', davor))
        if not netto: continue
        n = netto[-1]
        betrag = Decimal(n.group(1).replace('.', '') + '.' + (n.group(2) or '00'))
        soll = P.euro(betrag * (Decimal(100 + mwst) / Decimal(100)))
        if m.group(1) != soll:
            B.fehler(f'{datei}:{zeile0}', f'Brutto {m.group(1)} € passt nicht zu {n.group(0)} (× 1,{mwst} = {soll} €)')


def pruefe_katalog(B, D):
    d = D[0]
    p = os.path.join(G.ROOT, 'index.html')
    if not os.path.exists(p): return
    s = G.lies(p)
    soll = {name.split(' (')[0]: (preis, code) for name, _, preis, code, _ in P.katalog(d)}
    for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S):
        try: j = json.loads(m.group(1))
        except ValueError: continue
        for o in (j if isinstance(j, list) else [j]):
            kat = o.get('hasOfferCatalog') if isinstance(o, dict) else None
            if not kat: continue
            for e in kat.get('itemListElement', []):
                name = e['itemOffered']['name']; ps = e.get('priceSpecification', {})
                s_ = soll.get(name.split(' (')[0])
                if not s_: B.hinweis('index.html', f'Katalogeintrag ohne Preisquelle: {name}'); continue
                if ps.get('minPrice') != s_[0]: B.fehler('index.html', f'Katalog {name}: {ps.get("minPrice")} € ≠ Preisquelle {s_[0]} €')
                if s_[1] and ps.get('unitCode') != s_[1]: B.fehler('index.html', f'Katalog {name}: unitCode {ps.get("unitCode")} ≠ {s_[1]}')


def pruefe_claude_md(B, D):
    d = D[0]
    p = os.path.join(G.ROOT, 'CLAUDE.md')
    if not os.path.exists(p): return
    ids = P.nach_id(d)
    gesehen = set()
    for m in re.finditer(r'^\| ([^|]+?) \| (\d+) € \| (\d+) € \|$', G.lies(p), re.M):
        pid = CLAUDE_NAMEN.get(m.group(1).strip())
        if not pid: B.hinweis('CLAUDE.md', f'Zeile der Preistabelle ohne Zuordnung: {m.group(1)}'); continue
        gesehen.add(pid)
        if pid not in ids:
            B.fehler('CLAUDE.md', f'Preistabelle {m.group(1)}: kein aktiver Preis „{pid}“ in preisliste.json (archiviert oder entfernt?)'); continue
        q = ids[pid]['netto']
        if (int(m.group(2)), int(m.group(3))) != (q['berlin'], q['nrw']):
            B.fehler('CLAUDE.md', f'Preistabelle {m.group(1)}: {m.group(2)}/{m.group(3)} € ≠ preisliste.json {q["berlin"]}/{q["nrw"]} €')
    fehlt = [pid for pid in CLAUDE_NAMEN.values() if pid not in gesehen]
    if fehlt: B.hinweis('CLAUDE.md', 'Preistabelle ohne: ' + ', '.join(fehlt))


def pruefe_assistent(D):
    """Preistabelle in assistent.js – Befunde wie pruefe_text (ort „assistent“, Schlüssel = Auswahl-Text)."""
    d, werte = D[0], D[1]
    p = os.path.join(G.ROOT, 'assistent.js')
    if not os.path.exists(p): return []
    s = G.lies(p)
    aktiv = P.aktive(d)
    paare = {(q['netto'].get('berlin', q['netto'].get('alle')), q['netto'].get('nrw', q['netto'].get('alle'))) for q in aktiv}
    alle_werte = set().union(*werte.values())
    out = []
    for m in re.finditer(r"\['([^']+)', '[^']*', (\d+|null), '(?:[^'\\]|\\.)*', '[^']*', (\d+|null),", s):
        b = None if m.group(2) == 'null' else int(m.group(2)); n = None if m.group(3) == 'null' else int(m.group(3))
        if b is None and n is None: continue          # „Festpreis nach Fotos“ – zeigt keinen Preis
        if (b, n) in paare: continue
        neu = any(x is not None and x not in alle_werte for x in (b, n))
        out.append({'datei': 'assistent.js', 'zeile': G.zeile(s, m.start()), 'ort': 'assistent', 'eintrag': m.group(1), 'betrag': None,
                    'id': '', 'werte': f'{b}/{n}', 'art': 'unbekannt', 'kontext': f'„{m.group(1)}“: {b}/{n} € – ' + ('Wert nicht in der Preisquelle' if neu else 'Paar Berlin/NRW passt zu keiner Leistung der Preisquelle')})
    return out


def zeilen_text(r, s):
    """Je Zeile: Klartext (HTML) plus Werte von content="…" (Meta-Beschreibungen), damit Muster auch den Kopf sehen."""
    if not r.endswith('.html'): return s.split('\n')
    out = []
    for z in s.split('\n'):
        t = G.klartext(z)
        if 'content="' in z: t += ' ' + ' '.join(html.unescape(v) for v in re.findall(r'content="([^"]*)"', z))
        out.append(t)
    return out


def pruefe_zusatz(zusatz, dateien, belegt):
    """Zusatz-Einträge per Textmuster (über Zeilengrenzen hinweg; Gruppe „b“ = Betrag, bestimmt die Zeile).
    Rückgabe {PD: [(datei, zeile, auszug)]}; belegt = (datei, zeile, betrag) mit Befund der Stichwort-Prüfung – derselbe Betrag
    in derselben Zeile hat dort schon seine PD-ID und wird hier nicht doppelt gezählt."""
    return pruefe_zusatz_genau(zusatz, dateien, belegt)[0]


def pruefe_zusatz_genau(zusatz, dateien, belegt):
    """Wie pruefe_zusatz, zusätzlich
    bereiche = {(datei, zeile): [(von, bis), …]} – Textbereich jedes Treffers je Zeile (deckt nur sich selbst ab, Review PD-R03),
    muster_n = {(PD, k): Zahl der Treffer des k-ten Teilmusters vor dem Abzug „belegt“} (Review PD-V02)."""
    treffer = collections.OrderedDict((e['pd'], []) for e in zusatz)
    bereiche = collections.defaultdict(list)
    muster_n = collections.Counter()
    for r, zeilen in dateien:
        text = '\n'.join(zeilen)
        starts = [0]
        for z in zeilen[:-1]: starts.append(starts[-1] + len(z) + 1)
        for e in zusatz:
            for k, mu in enumerate(e.get('muster', [])):
                if not re.search(mu['datei'], r): continue
                for m in re.finditer(mu['text'], text):
                    muster_n[(e['pd'], k)] += 1
                    # Bereich je Zeile merken (auch für „belegt“-Treffer: der Betrag hat dann schon eine PD-ID)
                    z0 = text.count('\n', 0, m.start()); z1 = text.count('\n', 0, max(m.start(), m.end() - 1))
                    for zi in range(z0, z1 + 1):
                        von = max(m.start(), starts[zi]) - starts[zi]
                        bis = min(m.end(), starts[zi] + len(zeilen[zi])) - starts[zi]
                        bereiche[(r, zi + 1)].append((von, bis))
                    pos = m.start('b') if 'b' in m.re.groupindex else m.start()
                    i = text.count('\n', 0, pos) + 1
                    if 'b' in m.re.groupindex and m.group('b') and (r, i, int(m.group('b').replace('.', ''))) in belegt: continue
                    auszug = re.sub(r'\s+', ' ', text[max(0, m.start() - 40):m.end() + 20]).strip()
                    if (r, i, auszug) not in treffer[e['pd']]: treffer[e['pd']].append((r, i, auszug))
    return treffer, bereiche, muster_n


def ueberlappt(bereiche, r, i, von, bis):
    return any(a < bis and von < b for a, b in bereiche.get((r, i), ()))


def extern_stellen(dateien):
    """Alle Beträge in <span data-preis="extern"> (brutto.py lässt sie ohne Bruttozusatz) – jede braucht eine PD-ID."""
    out = []
    for r, roh in dateien:
        for m in EXTERN.finditer(roh):
            out.append((r, G.zeile(roh, m.start()), re.sub(r'\s+', ' ', G.klartext(roh[max(0, m.start() - 120):m.end()])).strip()))
    return out


def ld_preise(o, name='', out=None):
    """Zahlen-Preise im JSON-LD: [(Name, Feld, Betrag als int oder „N,CC“)] – nur Werte ohne €-Zeichen (Offer, PriceSpecification …)."""
    if out is None: out = []
    if isinstance(o, list):
        for x in o: ld_preise(x, name, out)
        return out
    if not isinstance(o, dict): return out
    eigen = o.get('name') if isinstance(o.get('name'), str) else ''
    if not eigen and isinstance(o.get('itemOffered'), dict) and isinstance(o['itemOffered'].get('name'), str): eigen = o['itemOffered']['name']
    nm = eigen or name
    for feld in LD_PREIS_FELDER:
        v = o.get(feld)
        if isinstance(v, bool) or v is None: continue
        if isinstance(v, (int, float)) or (isinstance(v, str) and re.fullmatch(r'\d+(?:\.\d{1,2})?', v.strip())):
            d = Decimal(str(v).strip())
            if d == 0: continue                      # kostenlose Werkzeuge/Beratung
            out.append((nm, feld, int(d) if d == d.to_integral_value() else f'{int(d)},{int((d - int(d)) * 100):02d}'))
    for k, v in o.items():
        if isinstance(v, (dict, list)): ld_preise(v, nm, out)
    return out


def euro_text(b):
    """Betrag wie auf der Seite: 1290 → „1.290“, „129,90“ bleibt."""
    if isinstance(b, int): return f'{b:,}'.replace(',', '.')
    n, c = str(b).split(','); return f'{int(n):,}'.replace(',', '.') + ',' + c


def pruefe_ld_preise(B, r, s, D):
    """Zahlen-Preise im JSON-LD (Review PD-V03): Betrag muss sichtbar auf der Seite stehen; läuft danach wie ein sichtbarer Preis
    durch die Stichwort-Prüfung (Ort „json-ld-preis“). Rückgabe: (Befunde, Nennungen ohne Leistungswort [(zeile, betrag, kontext)])."""
    funde, ohne = [], []
    if r == 'index.html': return funde, ohne        # Leistungskatalog: eigene Prüfung pruefe_katalog()
    sichtbar = None
    for m in LD_BLOCK.finditer(s):
        roh = re.sub(r'^<script[^>]*>|</script>$', '', m.group(0))
        try: j = json.loads(roh)
        except ValueError: continue
        z = G.zeile(s, m.start())
        for name, feld, b in ld_preise(j):
            if sichtbar is None:
                sichtbar = re.sub(r'\s+', ' ', G.klartext(LD_BLOCK.sub(' ', s.split('</head>', 1)[-1])))
            if not re.search(r'(?<![\d.,])' + re.escape(euro_text(b)) + r'\s?€', sichtbar):
                B.fehler(f'{r}:{z}', f'JSON-LD {feld} {euro_text(b)} („{name[:60]}“) steht nicht als sichtbarer Betrag auf der Seite')
            t = f'{name} ab {euro_text(b)} € netto'
            fs = pruefe_text(r, t, z, D, 'json-ld-preis')
            funde += fs
            if not fs and not leistung_vor(t, t.index(' ab ' + euro_text(b)), D[3]):
                ohne.append((z, b, f'JSON-LD {feld} „{name[:60]}“'))
    return funde, ohne


def preisnennungen(dateien, D, bereiche, funde_zeilen):
    """Preisnennungen („ab N €“, „N € netto“) ohne Leistungswort im Suchfenster, ohne Textmuster-Treffer und ohne Befund
    (Review PD-V01) → {(datei, betrag-Text): [(zeile, kontext)]}."""
    woerter = D[3]
    out = collections.defaultdict(list)
    for r, zeilen in dateien:
        for i, z in enumerate(zeilen, 1):
            if '€' not in z: continue
            t = EXTERN.sub(lambda m: ' ' * len(m.group(0)), z)
            t = BRUTTO.sub(lambda m: ' ' * len(m.group(0)), t)
            for m in PREIS.finditer(t):
                if not (m.group('ab') or m.group('net')): continue
                if leistung_vor(t, m.start(), woerter): continue          # Stichwort-Prüfung zuständig
                if ueberlappt(bereiche, r, i, m.start(), m.end()): continue   # Textmuster eines PD-Eintrags
                b = zahl(m)
                if (r, i, b) in funde_zeilen: continue
                out[(r, str(b))].append((i, t[max(0, m.start() - 60):m.end()].strip()))
    return out


def bestand_laden(pfad=BESTAND_DATEI):
    try:
        with open(pfad, encoding='utf-8') as f: o = json.load(f)
    except (OSError, ValueError):
        return None
    return {(e['datei'], str(e['betrag'])): int(e['anzahl']) for e in o.get('nennungen', [])}


def bestand_schreiben(nennungen, pfad=BESTAND_DATEI):
    o = {'_hinweis': ('Bestandsliste der Preisnennungen OHNE Leistungswort (Tabellenzellen, Paketkarten, umbrochene Texte) – gelesen von '
                      'tools/checks/preise_check.py. Nur Seitentexte (öffentlich). Eine neue oder geänderte Nennung meldet der Prüfer als '
                      '„neue Preisnennung … ohne PD-ID“ (auch mit --kurz). Neu schreiben (python3 tools/checks/preise_check.py --bestand-schreiben) '
                      'erst, wenn jede gemeldete Nennung geprüft ist (aktiver Listenpreis, Rechenbeispiel oder PD-Eintrag); offene Preisfragen '
                      'gehören in preise_offen.json, nicht hierher. „kontext“ = erste Fundstelle zum Lesen, nicht Teil des Schlüssels.'),
         'nennungen': [{'datei': d, 'betrag': (int(b) if b.isdigit() else b), 'anzahl': len(v), 'kontext': v[0][1][-90:]}
                       for (d, b), v in sorted(nennungen.items(), key=lambda x: (x[0][0], x[0][1].zfill(12)))]}
    with open(pfad, 'w', encoding='utf-8') as f: f.write(json.dumps(o, ensure_ascii=False, indent=1) + '\n')
    return len(o['nennungen'])


def pruefe_belege(B, D):
    """Jedes Zitat in „leistungen_beleg“ muss noch auf der genannten Seite stehen (sonst ist die Leistungsangabe ungeprüft)."""
    cache = {}
    def text(datei):
        if datei not in cache:
            p = os.path.join(G.ROOT, datei)
            if not os.path.exists(p): cache[datei] = None
            else:
                roh = G.lies(p)
                cache[datei] = re.sub(r'\s+', ' ', G.klartext(roh)) + ' ' + re.sub(r'\s+', ' ', html.unescape(roh))
        return cache[datei]
    for p in P.aktive(D[0]):
        for k, b in (p.get('leistungen_beleg') or {}).items():
            datei = None
            for teil in re.split(r'(„[^“]+“)', b):
                for fm in BELEG_DATEI.finditer(teil): datei = fm.group(1)
                zm = ZITAT.fullmatch(teil)
                if not zm: continue
                t = text(datei) if datei else None
                if t is None: B.hinweis('tools/preise/preisliste.json', f'{p["id"]}/{k}: Beleg-Seite {datei} fehlt'); continue
                if re.sub(r'\s+', ' ', zm.group(1)) not in t:
                    B.hinweis('tools/preise/preisliste.json', f'{p["id"]}/{k}: Zitat steht nicht mehr auf {datei} – Leistungsangabe prüfen: „{zm.group(1)[:80]}“')


LD_OHNE = []   # Zahlen-Preise im JSON-LD ohne Leistungswort (sammeln() füllt die Liste, main() prüft sie gegen den Bestand)


def sammeln(B, D):
    """Alle Befunde der Stichwort-Prüfung (Liste von dicts, in fester Reihenfolge) + Zeilentexte und Rohtexte je Datei."""
    funde, dateien, roh_dateien = [], [], []
    LD_OHNE.clear()
    for pfad in G.html_seiten():
        r = G.rel(pfad); s = G.lies(pfad)
        funde += pruefe_kopf(B, r, s, D)
        ld = [(G.zeile(s, m.start()), G.zeile(s, m.end())) for m in LD_BLOCK.finditer(s)]
        # Zeilenweise: Tags entfernen, Zeilennummern bleiben erhalten
        for i, z in enumerate(s.split('\n'), 1):
            if '€' not in z: continue
            k = G.klartext(z)
            ort = 'json-ld' if any(x <= i <= y for x, y in ld) else 'text'
            funde += pruefe_text(r, k, i, D, ort)
            pruefe_brutto(B, r, k, i, D[0]['mwst_prozent'])
        dateien.append((r, zeilen_text(r, s))); roh_dateien.append((r, s))
        lf, lo = pruefe_ld_preise(B, r, s, D)
        funde += lf
        for z, b, ktx in lo: LD_OHNE.append((r, z, b, ktx))
    for pfad in G.skripte() + G.ki_dateien():
        r = G.rel(pfad); s = G.lies(pfad)
        for i, z in enumerate(s.split('\n'), 1):
            if '€' in z: funde += pruefe_text(r, z, i, D, 'text')
        dateien.append((r, s.split('\n'))); roh_dateien.append((r, s))
    funde += pruefe_assistent(D)
    return funde, dateien, roh_dateien


def schluessel(funde):
    """Schlüssel je Befund (Datei, Ort, Betrag bzw. Assistent-Eintrag, Leistung, Befundart, Wertepaar, laufende Nummer) – wie in
    preise_offen.json. Leistung und Befundart gehören dazu (Review PD-R01): ein neuer Widerspruch mit demselben Betrag auf derselben
    Seite erbt so nie die PD-ID eines bestehenden Eintrags; eine geänderte Assistent-Zeile (anderes Wertepaar) ebenso wenig."""
    zaehler, out = collections.Counter(), []
    for f in funde:
        k0 = (f['datei'], f['ort'], str(f['betrag'] if f.get('betrag') is not None else f.get('eintrag')), f.get('id') or '', f['art'], f.get('werte', ''))
        zaehler[k0] += 1
        out.append(k0 + (zaehler[k0],))
    return out


def main():
    a = G.args()
    schreiben = '--bestand-schreiben' in sys.argv[1:]
    B = G.Bericht('preise_check')
    sichtbar = []   # Hinweise, die auch mit --kurz erscheinen (Review PD-R05): ohne PD-ID, neu, nicht mehr gefunden, Teilmuster
    def wichtig(wo, t):
        B.hinweis(wo, t); sichtbar.append((wo, t))
    D = daten()
    for x in P.pruefen(D[0]): B.fehler('tools/preise/preisliste.json', x)
    idx, zusatz, ofehler = offen_laden()
    for x in ofehler: B.fehler('tools/checks/preise_offen.json', x)
    funde, dateien, roh_dateien = sammeln(B, D)
    rel_offen = os.path.relpath(OFFEN_DATEI, G.ROOT)

    # Befunde den PD-IDs zuordnen (Schlüssel: Datei, Ort, Betrag bzw. Assistent-Eintrag, Leistung, Befundart, Wertepaar, laufende Nummer)
    benutzt = set()
    offen_ids, geprueft = collections.OrderedDict(), collections.OrderedDict()
    for f, k in zip(funde, schluessel(funde)):
        e = idx.get(k)
        wo = f'{f["datei"]}:{f["zeile"]}'
        if f['art'] == 'archiv':     # alter, ersetzter Preis direkt am Leistungswort – nie offen, immer Fehler
            B.fehler(wo, f'alter (ersetzter) Preis: „{f["wort"]}“ {f["betrag"]} € – aktiv {f["soll"]} € netto: …{f["kontext"]}'); continue
        if e is None:
            if f['art'] == 'widerspruch':
                B.fehler(wo, f'Widerspruch zum aktiven Preis: „{f["wort"]}“ {f["betrag"]} € – aktiv {f["soll"]} € netto: …{f["kontext"]}')
            elif f['art'] == 'archiv_nah':
                if f.get('erklaert'):
                    f['ohne'] = (f'Archivwert in der Nähe: {f["betrag"]} € ist ein ersetzter Preis von „{f["wort"]}“ (aktiv {f["soll"]} €), '
                                 f'passt aber zum aktiven Preis von {", ".join(f["erklaert"])} im Suchfenster')
                else:
                    B.fehler(wo, f'Archivwert in der Nähe: {f["betrag"]} € ist ein ersetzter Preis von „{f["wort"]}“ – aktiv {f["soll"]} € netto: …{f["kontext"]}')
            elif f['art'] == 'spanne':
                f['ohne'] = f'Preisspanne bis {f["betrag"]} € nahe „{f["wort"]}“ (aktiv {f["soll"]} €)'
            elif f.get('ort') == 'assistent':
                f['ohne'] = f['kontext']
            else:
                f['ohne'] = f'unbekannter Betrag {f["betrag"]} € nahe „{f["wort"]}“'
            if 'ohne' in f:
                wichtig(wo, f'ohne PD-ID – prüfen, in {rel_offen} und {UNTERLAGE} aufnehmen: {f["ohne"]} – …{f["kontext"]}')
            continue
        benutzt.add(e['pd'])
        if e['status'] == 'geprueft':
            geprueft.setdefault(e['pd'], e); continue
        offen_ids[e['pd']] = e
        B.hinweis(wo, f'{e["pd"]} offen ({e.get("befund", "–")}, Inhaber entscheidet): {e["kurz"]} – …{f["kontext"]}')
    for k, e in idx.items():
        if e['pd'] not in benutzt:
            wichtig(f'{e["datei"]}', f'{e["pd"]} ({e["status"]}): Fundstelle nicht mehr gefunden ({e["ort"]}, {k[2]}, {k[4]}, Nr. {k[6]}) – erledigt? '
                                     f'{rel_offen} und {UNTERLAGE} nachziehen')

    # Zusatz-Einträge: Textmuster, data-preis="extern", Leistungsangaben „unklar“
    belegt = {(f['datei'], f['zeile'], f['betrag']) for f in funde if f.get('betrag') is not None}
    mit_muster = [e for e in zusatz if e.get('muster')]
    treffer, bereiche, muster_n = pruefe_zusatz_genau(mit_muster, dateien, belegt)
    extern_pd = {}
    for e in zusatz:
        for st in e.get('extern', []): extern_pd[st] = e['pd']
    for r, z, auszug in extern_stellen(roh_dateien):
        pd = next((pd for st, pd in extern_pd.items() if st in auszug), None)
        if pd: treffer.setdefault(pd, []).append((r, z, auszug))
        else: wichtig(f'{r}:{z}', f'data-preis="extern" ohne PD-ID (Betrag ohne Prüfung und ohne Bruttozusatz) – eintragen: …{auszug[-120:]}')
    for e in zusatz:
        pd = e['pd']
        if e.get('art') == 'leistungen':
            feld = e['feld']
            ps = [p['id'] for p in P.aktive(D[0]) if P.leistungen(p).get(feld) == 'unklar']
            if not ps:
                wichtig('tools/preise/preisliste.json', f'{pd} ({e["status"]}): keine Leistungsangabe „{feld}“ mehr „unklar“ – erledigt? Eintrag schließen'); continue
            if e['status'] == 'offen': offen_ids[pd] = e
            else: geprueft.setdefault(pd, e); continue
            B.hinweis('tools/preise/preisliste.json', f'{pd} offen ({e.get("befund", "–")}, Inhaber entscheidet): {e["kurz"]} – „unklar“ bei {len(ps)} von '
                                                    f'{len(P.aktive(D[0]))} aktiven Preisen: {", ".join(ps)} (python3 tools/preise/preise.py --leistungen)')
            continue
        t = treffer.get(pd, [])
        if not t:
            wichtig('–', f'{pd} ({e["status"]}): Textmuster nicht mehr gefunden – erledigt? {rel_offen} und {UNTERLAGE} nachziehen'); continue
        # Teilmuster ohne Treffer (Review PD-V02) und Fundstellen je Datei gegen die erwartete Anzahl (Review PD-V04)
        for k, mu in enumerate(e.get('muster', [])):
            if not muster_n.get((pd, k)):
                wichtig('–', f'Teilmuster {k} von {pd} nicht gefunden ({mu["text"][:70]}) – Text geändert? {rel_offen} und {UNTERLAGE} nachziehen')
        if isinstance(e.get('anzahl'), dict):
            ist = collections.Counter(x[0] for x in t)
            for d_, n_ in sorted(ist.items()):
                soll = int(e['anzahl'].get(d_, 0))
                if n_ > soll:
                    erste = next(x for x in t if x[0] == d_)
                    wichtig(f'{d_}:{erste[1]}', f'{pd}: neue Fundstelle – prüfen ({n_} statt {soll} in dieser Datei; Summe/Betrag hier richtig?): …{erste[2][:120]}')
            for d_, soll in sorted(e['anzahl'].items()):
                if ist.get(d_, 0) < int(soll):
                    wichtig(d_, f'{pd}: {ist.get(d_, 0)} statt {soll} Fundstelle(n) in dieser Datei – erledigt? {rel_offen} nachziehen')
        if e['status'] == 'geprueft':
            geprueft.setdefault(pd, e); continue
        offen_ids[pd] = e
        kopf = f'{pd} offen ({e.get("befund", "–")}, Inhaber entscheidet): {e["kurz"]}'
        if e.get('ausgabe') == 'summe' and not a['alle']:
            n_dat = len({x[0] for x in t})
            B.hinweis(f'{t[0][0]}:{t[0][1]}', f'{kopf} – {len(t)} Fundstelle(n) in {n_dat} Datei(en), erste: …{t[0][2][:110]} (--alle zeigt alle)')
        else:
            for r, z, auszug in t: B.hinweis(f'{r}:{z}', f'{kopf} – …{auszug[:140]}')
    # Früher stillschweigend übergangen: Vergleichspreise „statt … einzeln“ und Spannen mit „netto“ – jede Stelle braucht eine PD-ID.
    # Ein Textmuster-Treffer deckt nur seinen eigenen Bereich ab, nicht die ganze Zeile (Review PD-R03).
    for r, zeilen in dateien:
        for i, z in enumerate(zeilen, 1):
            if '€' not in z: continue
            for rx, art in ((STATT, 'Vergleichspreis'), (SPANNE_NETTO, 'Preisspanne mit „netto“')):
                for m in rx.finditer(z):
                    if ueberlappt(bereiche, r, i, m.start(), m.end()): continue
                    wichtig(f'{r}:{i}', f'{art} ohne PD-ID – prüfen und in {rel_offen} aufnehmen: …{z[max(0, m.start() - 70):m.end()].strip()}')
    if geprueft:
        B.hinweis('tools/checks/preise_offen.json', 'geprüft, kein Widerspruch zur Preisquelle (Quelle je Eintrag): ' + ', '.join(geprueft))

    # Preisnennungen ohne Leistungswort gegen die Bestandsliste (Review PD-V01, PD-V03)
    funde_zeilen = {(f['datei'], f['zeile'], f['betrag']) for f in funde if f.get('betrag') is not None}
    nennungen = preisnennungen(dateien, D, bereiche, funde_zeilen)
    for r, z, b, ktx in LD_OHNE: nennungen[(r, str(b))].append((z, ktx))
    if schreiben:
        n = bestand_schreiben(nennungen)
        print(f'{os.path.relpath(BESTAND_DATEI, G.ROOT)} geschrieben: {n} Einträge, {sum(len(v) for v in nennungen.values())} Nennungen')
    bestand = bestand_laden()
    if bestand is None:
        B.fehler(os.path.relpath(BESTAND_DATEI, G.ROOT), 'Bestandsliste fehlt oder ist nicht lesbar (python3 tools/checks/preise_check.py --bestand-schreiben)')
        bestand = {}
    neu_n = 0
    for (r, b), v in sorted(nennungen.items()):
        soll = bestand.get((r, b), 0)
        if len(v) > soll:
            neu_n += len(v) - soll
            z, ktx = v[soll] if soll < len(v) else v[-1]
            wichtig(f'{r}:{z}', f'neue Preisnennung ohne Leistungswort, ohne PD-ID ({len(v)}× {b} € statt {soll}×) – prüfen: Listenpreis? sonst in {rel_offen} '
                                f'eintragen, danach --bestand-schreiben: …{ktx[-110:]}')
    for (r, b), soll in sorted(bestand.items()):
        ist = len(nennungen.get((r, b), []))
        if ist < soll:
            wichtig(r, f'Bestandsliste: {b} € {soll}× eingetragen, {ist}× gefunden – geändert? prüfen und --bestand-schreiben')

    pruefe_katalog(B, D)
    pruefe_claude_md(B, D)
    pruefe_belege(B, D)

    # Ausgabe: offene PD-IDs immer sichtbar – auch mit --kurz (dann als eine Sammelzeile vor der Zusammenfassung)
    for wo, t in B.f: print(f'F {wo:52} {t}')
    if not a['kurz']:
        max_h = 10 ** 6 if a['alle'] else 120
        for wo, t in B.h[:max_h]: print(f'H {wo:52} {t}')
        if len(B.h) > max_h: print(f'H … und {len(B.h) - max_h} weitere Hinweise (--alle zeigt alle)')
    else:
        for wo, t in sichtbar: print(f'H {wo:52} {t}')
    if os.environ.get('GITHUB_ACTIONS'):
        for wo, t in sichtbar:
            print(f'::warning title=Preise ohne PD-ID::{wo} {t[:300]}'.replace('\n', ' '))
    ids = sorted(offen_ids, key=lambda x: int(x[3:]))
    if ids:
        print(f'H offen beim Inhaber ({len(ids)} PD-IDs, Unterlage {UNTERLAGE}): ' + ', '.join(ids))
    print(f'{B.name}: {len(B.f)} Fehler, {len(B.h)} Hinweise ({len(ids)} offene PD-IDs, {len(geprueft)} geprüft, '
          f'{len(sichtbar)} ohne PD-ID/neu/nicht gefunden)')
    return 1 if B.f else 0


if __name__ == '__main__':
    sys.exit(main())
