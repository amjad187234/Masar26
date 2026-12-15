"""Freigegebene Preisversion aus /admin/preise.php in tools/preise/preisliste.json übernehmen.

Ablauf (siehe inc/preise_admin.php): Entwurf in der Verwaltung → Freigabe durch den Inhaber → Export (JSON, Schema
masar-preisexport/1) → dieses Skript im Repository → Seiten/Generatoren + CLAUDE.md-Preistabelle → Pipeline + Prüfer →
Commit/Push → der Inhaber klickt in Hostinger auf „Bereitstellen“. Der Server ändert nie selbst öffentliche Dateien;
so gibt es keinen Konflikt mit der täglichen GitHub-Automation (vorher `git pull`, danach zügig committen).

    python3.13 tools/preise/aus_freigabe.py <export.json>               Vorschau: Unterschied anzeigen, nichts schreiben (Standard)
    python3.13 tools/preise/aus_freigabe.py <export.json> --dry         dasselbe, ausdrücklich
    python3.13 tools/preise/aus_freigabe.py <export.json> --schreiben   nach der Vorschau übernehmen
Optionen:
    --liste PFAD               andere Preisliste (z. B. eine Kopie zum Testen) statt tools/preise/preisliste.json
    --archivwert-bestaetigt    ein Wert entspricht einem früher ersetzten (archivierten) Preis – nur nach ausdrücklicher
                               Entscheidung des Inhabers (z. B. Rücknahme)
    --export-bestaetigt        Export ist älter als EXPORT_MAX_TAGE (7) Tage – nur nachdem in /admin/preise.php geprüft ist,
                               dass diese Version dort noch „Freigegeben (aktuell)“ ist

Lehnt ab (Exit 1): Entwürfe und verworfene Versionen (status ≠ „freigegeben“ im Export), interne Rohdaten
(z. B. die Preis-Matrix-Importdatei), veränderte Dateien (Prüfsumme), ältere oder schon übernommene Freigaben,
archivierte/inaktive Einträge unter „preise“, fehlende Produkte, Produktentfernung (wird von preise.py noch nicht
unterstützt), eigene Preise für Brandenburg/Hamburg (die Pipeline kennt nur „wie Berlin/NRW“), neue Produkte ohne
vorhandene Seite, Werte gleich einem Archivpreis (ohne --archivwert-bestaetigt), Exporte älter als 7 Tage (ohne
--export-bestaetigt) und alles, was preise.pruefen() bemängelt.
Grenze (Review PD-R08): Das Skript sieht nur den Status, der beim Export eingefroren wurde. Eine Version, die in der Verwaltung
inzwischen durch eine neuere Freigabe „ersetzt“ ist, erkennt es nur, wenn die neuere Freigabe schon übernommen ist
(dann „nicht neuer als die übernommene“). Deshalb zeigt die Vorschau Version, #id und Exportzeit – vor --schreiben in
/admin/preise.php prüfen, dass genau diese Version dort noch „Freigegeben (aktuell)“ ist.
In die Preisliste kommen nur öffentliche Angaben (Preise, Einheit, Umfang) – nie die Freigabenotiz, Kosten oder Margen.
"""
import datetime, difflib, hashlib, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import preise  # noqa: E402  (tools/preise/preise.py: pruefen, brutto, euro)

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..'))).rstrip('/')
SCHEMA = 'masar-preisexport/1'
REGIONEN = ('berlin', 'brandenburg', 'nrw', 'hamburg')
LEISTUNG_WERTE = ('unklar', 'enthalten', 'nicht', 'aufpreis', 'entfaellt')
LEISTUNGEN = ('design', 'produktion', 'lieferung', 'montage', 'elektro')
ID = re.compile(r'^[a-z][a-z0-9_]{1,39}$')
SEITE = re.compile(r'^[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*\.html$')
PLATZHALTER = ('[intern', 'validierung ausstehend')   # interne Platzhalter (z. B. Import der Preis-Matrix) – nie öffentlich
EXPORT_MAX_TAGE = 7   # ältere Exporte nur mit --export-bestaetigt (die Version könnte in der Verwaltung inzwischen ersetzt sein)


class Abgelehnt(Exception):
    pass


def pruefsumme(preise_, archivieren):
    """Gleiche Berechnung wie pa_pruefsumme() in inc/preise_admin.php (kompaktes JSON, Unicode unverändert)."""
    roh = json.dumps({'preise': preise_, 'archivieren': archivieren}, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(roh.encode('utf-8')).hexdigest()


def aufloesen(p):
    n = p.get('netto') or {}
    if not p.get('regional') or 'alle' in n:
        v = n.get('alle')
        return {r: v for r in REGIONEN}
    out = {}
    for r in REGIONEN:
        v, tiefe = n.get(r), 0
        while isinstance(v, str) and v.startswith('wie:') and tiefe < 3:
            v, tiefe = n.get(v[4:]), tiefe + 1
        out[r] = v
    return out


def iso_zeit(s):
    try:
        return datetime.datetime.fromisoformat(str(s))
    except ValueError:
        raise Abgelehnt(f'Zeitangabe ungültig: {s!r}')


def export_alter(x, export_ok, jetzt=None):
    """Exportzeit prüfen: Hinweise (Liste) oder Abgelehnt, wenn älter als EXPORT_MAX_TAGE und nicht bestätigt."""
    ea = x.get('exportiert_am')
    if not ea:
        return ['Export ohne Exportzeit (exportiert_am) – in /admin/preise.php prüfen, dass die Version noch „Freigegeben (aktuell)“ ist.']
    t = iso_zeit(ea)
    if jetzt is None:
        jetzt = datetime.datetime.now(t.tzinfo) if t.tzinfo else datetime.datetime.now()
    tage = (jetzt - t).total_seconds() / 86400
    if tage > EXPORT_MAX_TAGE and not export_ok:
        raise Abgelehnt(f'Export vom {ea} ist älter als {EXPORT_MAX_TAGE} Tage. In der Verwaltung könnte die Version inzwischen ersetzt sein – '
                        'in /admin/preise.php prüfen (Status „Freigegeben (aktuell)“), neu exportieren oder mit --export-bestaetigt übernehmen.')
    return [f'Export {tage:.1f} Tage alt – mit --export-bestaetigt übernommen.'] if tage > EXPORT_MAX_TAGE else []


def export_pruefen(x, liste, archivwert_ok, export_ok=False):
    """Gibt (Hinweise) zurück oder wirft Abgelehnt."""
    hinweise = []
    if x.get('schema') != SCHEMA:
        raise Abgelehnt(f'Kein Export einer freigegebenen Version (Schema {x.get("schema")!r}, erwartet {SCHEMA}). '
                        'Entwürfe und Importdateien (z. B. die interne Preis-Matrix) lassen sich nicht übernehmen.')
    if x.get('status') != 'freigegeben':
        raise Abgelehnt(f'Version ist nicht freigegeben (Status {x.get("status")!r}). Ersetzte, verworfene oder inaktive Versionen werden nicht übernommen.')
    hinweise += export_alter(x, export_ok)
    for k in ('inaktiv', 'nur_intern'):
        if x.get(k):
            raise Abgelehnt(f'Datei ist als „{k}“ markiert – nicht übernehmbar.')
    if not isinstance(x.get('preise'), list) or not isinstance(x.get('archivieren', []), list):
        raise Abgelehnt('„preise“/„archivieren“ fehlen oder sind keine Listen.')
    if pruefsumme(x['preise'], x.get('archivieren', [])) != x.get('pruefsumme'):
        raise Abgelehnt('Prüfsumme stimmt nicht – die Datei wurde nach dem Export verändert. Bitte neu exportieren.')
    if not re.match(r'^\d{4}-\d{2}-V\d{1,3}$', str(x.get('version', ''))):
        raise Abgelehnt(f'Versionsbezeichnung ungültig: {x.get("version")!r}')
    try:
        datetime.date.fromisoformat(str(x.get('stand')))
    except ValueError:
        raise Abgelehnt(f'Stand ungültig: {x.get("stand")!r}')
    fa = iso_zeit(x.get('freigegeben_am'))
    bisher = liste.get('freigabe_admin') or {}
    if bisher:
        if bisher.get('version_id') == x.get('version_id') and bisher.get('pruefsumme') == x.get('pruefsumme'):
            raise Abgelehnt(f'Diese Freigabe ({x.get("version")}) ist schon übernommen.')
        # gleiche Sekunde möglich: dann entscheidet die fortlaufende Versionsnummer der Verwaltung
        if (iso_zeit(bisher.get('freigegeben_am')), int(bisher.get('version_id') or 0)) >= (fa, int(x.get('version_id') or 0)):
            raise Abgelehnt(f'Die Freigabe {x.get("version")} ({x.get("freigegeben_am")}) ist nicht neuer als die übernommene '
                            f'{bisher.get("version")} ({bisher.get("freigegeben_am")}). Eine ältere Version ist archiviert – '
                            'für eine Rücknahme in der Verwaltung „Als neuen Entwurf übernehmen“ und neu freigeben.')
    if str(x.get('version')) == str(liste.get('version')):
        raise Abgelehnt(f'Die Preisliste hat schon die Version {liste.get("version")}.')
    if x.get('intern_vorschlag'):
        hinweise.append('Diese Version stammt aus einem internen Vorschlag (z. B. Preis-Matrix der Geschäftsleitung) und wurde in der Verwaltung freigegeben.')
    einheiten = liste.get('einheiten', {})
    ids = set()
    for p in x['preise']:
        pid = p.get('id', '')
        if not ID.match(str(pid)):
            raise Abgelehnt(f'Kennung ungültig: {pid!r}')
        if pid in ids:
            raise Abgelehnt(f'Kennung doppelt: {pid}')
        ids.add(pid)
        if p.get('status') != 'aktiv':
            raise Abgelehnt(f'{pid}: Status {p.get("status")!r} unter „preise“ – archivierte oder inaktive Preise werden nie als aktiv übernommen.')
        if p.get('preisart') not in preise.PREISARTEN:
            raise Abgelehnt(f'{pid}: Preisart {p.get("preisart")!r} unbekannt.')
        if p.get('einheit') not in einheiten:
            raise Abgelehnt(f'{pid}: Einheit {p.get("einheit")!r} gibt es in der Preisliste nicht.')
        w = aufloesen(p)
        if w != p.get('netto_aufgeloest'):
            raise Abgelehnt(f'{pid}: aufgelöste Regionalpreise passen nicht zu „netto“.')
        for r, v in w.items():
            if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
                raise Abgelehnt(f'{pid}/{r}: Preis muss eine ganze Zahl > 0 sein ({v!r}).')
        if p.get('regional'):
            for r in ('brandenburg', 'hamburg'):
                basis = liste['regionen'].get(r, {}).get('wie', r)
                if w[r] != w[basis]:
                    raise Abgelehnt(f'{pid}: eigener Preis für {r} ({w[r]} €, {basis} {w[basis]} €). Die Website-Pipeline kennt heute nur '
                                    f'„{r} wie {basis}“ (tools/preise/preise.py, Assistent, Generatoren). Erst diese erweitern, dann übernehmen.')
        for k, v in (p.get('leistungen') or {}).items():
            if k not in LEISTUNGEN or v not in LEISTUNG_WERTE:
                raise Abgelehnt(f'{pid}: Leistungsangabe {k}={v!r} unbekannt.')
        for k in ('mindestmenge', 'mindestauftrag'):
            v = p.get(k)
            if v is not None and (not isinstance(v, int) or isinstance(v, bool) or v <= 0):
                raise Abgelehnt(f'{pid}: {k} muss leer oder eine ganze Zahl > 0 sein.')
        text = (str(p.get('name', '')) + ' ' + str(p.get('spezifikation') or '')).lower()
        if any(x in text for x in PLATZHALTER):
            raise Abgelehnt(f'{pid}: Name/Spezifikation enthält einen internen Platzhalter („[INTERN …]“/„Validierung ausstehend“) – nicht öffentlich übernehmbar.')
        for s in (p.get('seiten') or {}).values():
            if not SEITE.match(str(s)) or '..' in str(s):
                raise Abgelehnt(f'{pid}: Seite {s!r} ungültig.')
    arch_ids = set()
    for p in x.get('archivieren', []):
        pid = p.get('id', '')
        if pid in ids:
            raise Abgelehnt(f'{pid}: steht unter „preise“ und „archivieren“.')
        arch_ids.add(pid)
    bekannt = {p['id'] for p in liste['preise']}
    fehlt = sorted(bekannt - ids - arch_ids)
    if fehlt:
        raise Abgelehnt('Export unvollständig – diese Produkte der Preisliste fehlen: ' + ', '.join(fehlt))
    weg = sorted(bekannt & arch_ids)
    if weg:
        raise Abgelehnt('Produkte entfernen/archivieren (' + ', '.join(weg) + ') unterstützt die Preisquelle noch nicht '
                        '(preise.py erlaubt Archivwerte nur für vorhandene Produkte, Seiten zeigen den Preis weiter). '
                        'Erst Seiten/Generatoren anpassen und die Preisquelle erweitern.')
    if arch_ids - bekannt:
        hinweise.append('Im Entwurf archiviert, aber nicht in der Preisliste (wird ignoriert): ' + ', '.join(sorted(arch_ids - bekannt)))
    archiv = {}
    for a in liste.get('archiv', []):
        archiv.setdefault(a.get('id'), []).append(a.get('netto', {}))
    jetzt = {p['id']: {r: preise.netto(p, r, liste) for r in REGIONEN} for p in liste['preise']}
    unklar = []
    for p in x['preise']:
        w = aufloesen(p)
        bisher_w = jetzt.get(p['id'], {})
        for an in archiv.get(p['id'], []):
            # nur Werte, die sich gegenüber der heutigen Liste ändern und dabei einen früher ersetzten Preis wieder aufnehmen
            treffer = [r for r in ('berlin', 'nrw') if an.get(r) == w[r] != bisher_w.get(r)] + (['alle'] if an.get('alle') is not None and an.get('alle') == w['berlin'] != bisher_w.get('berlin') else [])
            if treffer and not archivwert_ok:
                raise Abgelehnt(f'{p["id"]}: Wert entspricht einem archivierten (früher ersetzten) Preis ({", ".join(treffer)}). '
                                'Nur mit --archivwert-bestaetigt nach ausdrücklicher Entscheidung des Inhabers.')
            if treffer:
                hinweise.append(f'{p["id"]}: Archivwert bewusst wieder aktiv (--archivwert-bestaetigt).')
        offen = [k for k, v in (p.get('leistungen') or {}).items() if v == 'unklar']
        if offen:
            unklar.append(p['id'] + ('' if len(offen) == len(LEISTUNGEN) else f' ({", ".join(offen)})'))
    if unklar:
        hinweise.append(f'Leistungsumfang (Gestaltung, Produktion, Lieferung, Montage, Elektro) noch ganz oder teilweise unklar bei {len(unklar)} Produkt(en): ' + ', '.join(unklar) + '.')
    return hinweise


def netto_neu(p):
    w = aufloesen(p)
    if not p.get('regional'):
        return {'alle': w['berlin']}
    return {'berlin': w['berlin'], 'nrw': w['nrw']}


def uebernehmen(x, liste):
    """Neue Preisliste (dict) + Änderungsliste. Erhält Felder, die die Verwaltung nicht kennt (katalog, stichwoerter, gruppe …)."""
    stand = x['stand']
    j, m, t = stand.split('-')
    datum = f'{t}.{m}.{j}'
    gueltig_bis = (datetime.date.fromisoformat(stand) - datetime.timedelta(days=1)).isoformat()
    vermerk = f'Inhaber {datum} (Admin-Freigabe {x["version"]}, #{x["version_id"]})'
    alt = {p['id']: p for p in liste['preise']}
    gruppen = liste.get('gruppen', {})
    neu_preise, aenderungen, neue_archiv = [], [], []
    for p in x['preise']:
        pid = p['id']
        a = alt.get(pid)
        e = dict(a) if a else {'id': pid}
        e['status'] = preise.AKTIV          # unter „preise“ stehen nur aktive Preise (preise.pruefen)
        e['name'] = p['name']
        e['preisart'] = p['preisart']
        e['einheit'] = p['einheit']
        nn = netto_neu(p)
        preis_geaendert = a is None or a.get('netto') != nn or a.get('preisart') != p['preisart'] or a.get('einheit') != p['einheit']
        e['netto'] = nn
        seiten = {k: v for k, v in (p.get('seiten') or {}).items() if v}
        if seiten:
            e['seiten'] = seiten
        if a is None:
            if not seiten:
                raise Abgelehnt(f'{pid}: neues Produkt ohne Seite – die Preisliste braucht die Seite, auf der der Preis steht.')
            for s in seiten.values():
                if not os.path.isfile(os.path.join(ROOT, s)):
                    raise Abgelehnt(f'{pid}: Seite {s} gibt es im Repository nicht.')
            e['katalog'] = None
            e['stichwoerter'] = [p['name']]
        gmm = gruppen.get(e.get('gruppe'), {}).get('mindestmenge') if e.get('gruppe') else None
        mm = p.get('mindestmenge')
        if mm is not None and not (gmm == mm and 'mindestmenge' not in e):
            e['mindestmenge'] = mm
        elif mm is None:
            e.pop('mindestmenge', None)
        if p.get('mindestauftrag') is not None:
            e['mindestauftrag'] = p['mindestauftrag']
        else:
            e.pop('mindestauftrag', None)
        if (p.get('spezifikation') or '').strip():
            e['spezifikation'] = p['spezifikation'].strip()
        else:
            e.pop('spezifikation', None)
        lst = {k: v for k, v in (p.get('leistungen') or {}).items() if k in LEISTUNGEN}
        alt_l = (a or {}).get('leistungen') or {}
        if any(v != 'unklar' for v in lst.values()):
            e['leistungen'] = lst
        else:
            e.pop('leistungen', None)
        # Fundstelle je Leistungsangabe: geänderte Angaben stammen jetzt aus der Freigabe, nicht mehr aus dem Seitentext
        beleg = dict(e.get('leistungen_beleg') or {})
        for k in LEISTUNGEN:
            if alt_l.get(k, 'unklar') != lst.get(k, 'unklar'):
                beleg[k] = f'{vermerk} – in der Verwaltung gesetzt'
        if beleg:
            e['leistungen_beleg'] = beleg
        if preis_geaendert:
            e['freigabe'] = vermerk
            if a is not None and a.get('netto') != nn:
                neue_archiv.append({'id': pid, 'status': preise.ARCHIVIERT, 'netto': a['netto'], 'gueltig_bis': gueltig_bis,
                                    'quelle': f'Admin-Freigabe {x["version"]} (ersetzt am {datum})'})
        if a is None or e != a:
            aenderungen.append((pid, a, e))
        neu_preise.append(e)
    d = dict(liste)
    d['version'] = x['version']
    d['stand'] = stand
    d['freigabe_admin'] = {'version_id': x['version_id'], 'version': x['version'], 'freigegeben_am': x['freigegeben_am'], 'pruefsumme': x['pruefsumme']}
    d['preise'] = neu_preise
    d['archiv'] = neue_archiv + list(liste.get('archiv', []))
    return d, aenderungen, neue_archiv


# ─── Schreiben mit möglichst kleinem Unterschied (Handformatierung der Datei bleibt) ──────────────────────

def _j(v):
    return json.dumps(v, ensure_ascii=False, separators=(', ', ': '))


def eintrag_text(e):
    zeilen = [['id', 'status', 'name', 'gruppe', 'preisart', 'einheit', 'netto'], ['seiten'], ['katalog', 'stichwoerter'],
              ['leistungen'], ['leistungen_beleg'], ['freigabe']]
    bekannt = {k for z in zeilen for k in z}
    zeilen[-1] += [k for k in e if k not in bekannt]
    teile = []
    for z in zeilen:
        if z == ['leistungen_beleg'] and isinstance(e.get('leistungen_beleg'), dict):   # wie in der Datei: eine Fundstelle je Zeile
            teile.append('"leistungen_beleg": {' + ',\n       '.join(f'{_j(k)}: {_j(v)}' for k, v in e['leistungen_beleg'].items()) + '}')
            continue
        t = ', '.join(f'{_j(k)}: {_j(e[k])}' for k in z if k in e)
        if t:
            teile.append(t)
    return '{' + ',\n     '.join(teile) + '}'


def _feld_spanne(roh, schluessel):
    """Spanne [Anfang, Ende) der Elemente des Arrays "schluessel" auf oberster Ebene + Liste der Element-Spannen."""
    m = re.search(r'^  "' + re.escape(schluessel) + r'": \[', roh, re.M)
    if not m:
        return None
    dec = json.JSONDecoder()
    i = m.end()
    spannen = []
    while True:
        while roh[i] in ' \n\r\t,':
            i += 1
        if roh[i] == ']':
            return m.end(), i, spannen
        _, ende = dec.raw_decode(roh, i)
        spannen.append((i, ende))
        i = ende


def text_bauen(roh, alt, neu):
    """Neuer Dateitext; unveränderte Einträge behalten ihren Originaltext."""
    out = roh
    for schluessel in ('archiv', 'preise'):   # hinten zuerst, damit Positionen davor gültig bleiben
        sp = _feld_spanne(out, schluessel)
        if sp is None:
            return None
        anf, ende, spannen = sp
        original = {}
        for (a, b) in spannen:
            obj = json.loads(out[a:b])
            original.setdefault(json.dumps(obj, sort_keys=True, ensure_ascii=False), out[a:b])
        texte = []
        for e in neu[schluessel]:
            k = json.dumps(e, sort_keys=True, ensure_ascii=False)
            texte.append(original.get(k) or (eintrag_text(e) if schluessel == 'preise' else '{' + ', '.join(f'{_j(x)}: {_j(y)}' for x, y in e.items()) + '}'))
        out = out[:anf] + '\n    ' + ',\n    '.join(texte) + '\n  ' + out[ende:]
    for k in ('version', 'stand'):
        out, n = re.subn(r'^(  "' + k + r'": )"[^"]*"', lambda m: m.group(1) + _j(neu[k]), out, count=1, flags=re.M)
        if n != 1:
            return None
    fa = '  "freigabe_admin": ' + _j(neu['freigabe_admin']) + ','
    if re.search(r'^  "freigabe_admin": .*,$', out, re.M):
        out = re.sub(r'^  "freigabe_admin": .*,$', lambda m: fa, out, count=1, flags=re.M)
    else:
        out = re.sub(r'^(  "stand": .*,)$', lambda m: m.group(1) + '\n' + fa, out, count=1, flags=re.M)
    try:
        if json.loads(out) != neu:
            return None
    except ValueError:
        return None
    return out


def wert_text(netto, d):
    if not netto:
        return '–'
    if 'alle' in netto:
        return f'{netto["alle"]} € überall ({preise.brutto(netto["alle"], d)} € brutto)'
    return f'Berlin {netto["berlin"]} € ({preise.brutto(netto["berlin"], d)} € brutto) / NRW {netto["nrw"]} € ({preise.brutto(netto["nrw"], d)} € brutto)'


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    flags = {a for a in argv if a.startswith('--')}
    liste_pfad = preise.DATEI
    if '--liste' in argv:
        i = argv.index('--liste')
        if i + 1 >= len(argv):
            print(__doc__); return 2
        liste_pfad = argv[i + 1]
        args = [a for a in args if a != liste_pfad]
    unbekannt = flags - {'--dry', '--schreiben', '--liste', '--archivwert-bestaetigt', '--export-bestaetigt'}
    if len(args) != 1 or unbekannt or ('--dry' in flags and '--schreiben' in flags):
        print(__doc__); return 2
    schreiben = '--schreiben' in flags
    try:
        with open(args[0], encoding='utf-8') as f:
            x = json.load(f)
    except (OSError, ValueError) as e:
        print(f'ABGELEHNT: Exportdatei nicht lesbar ({e}).'); return 1
    with open(liste_pfad, encoding='utf-8') as f:
        roh = f.read()
    liste = json.loads(roh)
    try:
        hinweise = export_pruefen(x, liste, '--archivwert-bestaetigt' in flags, '--export-bestaetigt' in flags)
        neu, aenderungen, neue_archiv = uebernehmen(x, liste)
    except Abgelehnt as e:
        print(f'ABGELEHNT: {e}')
        return 1
    fehler = preise.pruefen(neu)
    if fehler:
        print('ABGELEHNT: Die neue Preisliste wäre ungültig:')
        for f_ in fehler:
            print('  -', f_)
        return 1

    print(f'Export: Version {x["version"]} (#{x["version_id"]}), freigegeben {x["freigegeben_am"]}, exportiert {x.get("exportiert_am", "–")}, Stand {x["stand"]}, Prüfsumme ok')
    print(f'PRÜFEN: In /admin/preise.php muss Version {x["version"]} (#{x["version_id"]}) noch „Freigegeben (aktuell)“ sein – '
          'eine dort inzwischen ersetzte Version erkennt dieses Skript nicht (Status im Export eingefroren).')
    print(f'Preisliste: {os.path.relpath(liste_pfad)} – bisher {liste.get("version")} (Stand {liste.get("stand")})')
    if not aenderungen:
        print('\nKeine Preisänderung. (Nur Version/Stand würden aktualisiert.)')
    else:
        print(f'\n{len(aenderungen)} Produkt(e) geändert oder neu:')
        for pid, a, e in aenderungen:
            if a is None:
                print(f'  NEU      {pid:24} {e["name"]}: {wert_text(e["netto"], neu)} · Seiten {", ".join(e["seiten"].values())}')
                continue
            if a.get('netto') != e['netto']:
                print(f'  PREIS    {pid:24} {wert_text(a["netto"], liste)}  →  {wert_text(e["netto"], neu)}')
            for k in ('name', 'preisart', 'einheit', 'mindestmenge', 'mindestauftrag', 'spezifikation', 'leistungen', 'seiten'):
                if a.get(k) != e.get(k):
                    print(f'  {k.upper()[:8]:8} {pid:24} {a.get(k)!r}  →  {e.get(k)!r}')
    if neue_archiv:
        print(f'\n{len(neue_archiv)} bisherige(r) Wert(e) ins Archiv (gültig bis {neue_archiv[0]["gueltig_bis"]}).')
    for h in hinweise:
        print('HINWEIS:', h)
    text = text_bauen(roh, liste, neu)
    vereinfacht = text is None
    if vereinfacht:
        text = json.dumps(neu, ensure_ascii=False, indent=2) + '\n'
        print('HINWEIS: Handformatierung ließ sich nicht erhalten – die Datei würde einheitlich formatiert.')
    diff = list(difflib.unified_diff(roh.splitlines(True), text.splitlines(True), 'preisliste.json (bisher)', 'preisliste.json (neu)', n=1))
    print(f'\nUnterschied der Datei ({sum(1 for z in diff if z[:1] in "+-" and z[:3] not in ("+++", "---"))} Zeilen):')
    sys.stdout.write(''.join(diff[:200]))
    if len(diff) > 200:
        print(f'… ({len(diff) - 200} weitere Zeilen)')
    seiten = sorted({s for _, _, e in aenderungen for s in e.get('seiten', {}).values()})
    print('\nDanach (Reihenfolge):')
    print('  1. Seiten/Generatoren mit den geänderten Preisen anpassen' + (f' (u. a. {", ".join(seiten)})' if seiten else '') + ' und die Preistabelle in CLAUDE.md nachziehen (preise_check vergleicht sie).')
    print('  2. python3.13 tools/build_all.py, dann tools/check_site.py, tools/seo/seo_check.py --kurz, tools/checks/alle.py --kurz (0 Fehler).')
    print('  3. Commit auf dem claude/…-Branch, Push auch nach main (CLAUDE.md); vorher `git pull`, weil die tägliche Automation main ändert.')
    print('  4. Der Inhaber klickt in Hostinger auf „Bereitstellen“.')
    if not schreiben:
        print('\nVORSCHAU – nichts geschrieben. Übernehmen mit --schreiben.')
        return 0
    with open(liste_pfad, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f'\nGESCHRIEBEN: {os.path.relpath(liste_pfad)} (Version {x["version"]}).')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
