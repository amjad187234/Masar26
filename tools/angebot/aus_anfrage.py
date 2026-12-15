"""Anfrage-Export aus /admin/projekte.php → Angebotsentwurf (JSON im Format von tools/angebot/beispiel.json).

    python3 tools/angebot/aus_anfrage.py <anfrage-export.json> <ausgabe.json> [--nr AN-JJJJ-NNNN] [--datum TT.MM.JJJJ]
                                         [--gueltig-tage 14] [--ueberschreiben]

Danach Positionen, Maße und Texte in der Ausgabedatei ergänzen und wie gewohnt das PDF erzeugen:
    python3 tools/angebot/angebot.py <ausgabe.json>

• Liest nur die angegebene Exportdatei und schreibt nur die angegebene Ausgabedatei – dieses Skript greift von sich aus
  weder auf tools/angebot/privat/ noch auf Stempel, Kundenkartei oder Belegregister zu.
• Die Ausgabe enthält Kundendaten: Sie darf nicht ins öffentliche Repository. Erlaubt sind Pfade außerhalb des
  Repositorys oder im nicht versionierten Ordner tools/angebot/privat/ (dort erwartet angebot.py die Kundendateien).
  Andere Pfade im Repository werden abgelehnt.
• Vorhandene Angebote werden nie überschrieben (nur mit --ueberschreiben, z. B. für einen eben erzeugten Entwurf).
• Nichts wird erfunden: keine Preise, Maße oder Leistungen. Fehlt das Maß, steht „Maß nach Aufmaß“; die einzige
  Position ist ein Platzhalter (Betrag aus dem Projekt, sonst 0) und muss vor dem Versand ersetzt werden.
• Anzahlung immer 60 % (CLAUDE.md); keine Lieferzeit-Zusage (3 Wochen nur bei Schildern/Leuchtreklame – von Hand).
Exit: 0 = geschrieben, 1 = abgelehnt, 2 = Aufruf falsch.
"""
import datetime, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HIER, '..', '..'))
PRIVAT = os.path.join(HIER, 'privat')
SCHEMA = 'masar-anfrage-export/1'
AN = re.compile(r'^AN-\d{4}-\d{4}(-[A-Za-z0-9]{1,6})?$')
VORSILBEN = ('Schnell-Anfrage: ', 'Schnell-Anfrage – ', 'Produkt konfigurieren: ')


class Abgelehnt(Exception):
    pass


def betrag_text(cent):
    """Cent → '1234,56' bzw. '1234' (Format, das angebot.py als Netto-Betrag liest)."""
    if cent is None:
        return '0'
    euro, rest = divmod(int(cent), 100)
    return f'{euro}' if rest == 0 else f'{euro},{rest:02d}'


def ausgabe_ok(pfad):
    """Kundendaten nur außerhalb des Repositorys oder in tools/angebot/privat/ (gitignored)."""
    ziel = os.path.realpath(os.path.abspath(pfad))
    root = os.path.realpath(ROOT)
    if ziel == root or ziel.startswith(root + os.sep):
        privat = os.path.realpath(PRIVAT)
        if not ziel.startswith(privat + os.sep):
            raise Abgelehnt(f'Ausgabe {pfad} liegt im öffentlichen Repository. Kundendaten nur in tools/angebot/privat/ oder außerhalb des Repositorys speichern.')
    if not ziel.endswith('.json'):
        raise Abgelehnt('Die Ausgabedatei muss auf .json enden.')
    return ziel


def kurz(s, n):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def umwandeln(x, nr=None, datum=None, gueltig_tage=14):
    if x.get('schema') != SCHEMA:
        raise Abgelehnt(f'Kein Anfrage-Export (Schema {x.get("schema")!r}, erwartet {SCHEMA}).')
    a = x.get('anfrage') or {}
    p = x.get('projekt') or {}
    if not re.match(r'^ANF-\d{4}-\d{4,7}$', str(a.get('nr', ''))):
        raise Abgelehnt('Anfragenummer fehlt oder ist ungültig.')
    nr = nr or p.get('angebot_nr') or ''
    if not AN.match(nr):
        raise Abgelehnt('Angebotsnummer fehlt oder hat nicht das Format AN-JJJJ-NNNN – in der Projektansicht eintragen oder mit --nr angeben.')
    heute = datetime.date.today()
    if datum:
        try:
            heute = datetime.datetime.strptime(datum, '%d.%m.%Y').date()
        except ValueError:
            raise Abgelehnt('--datum bitte als TT.MM.JJJJ.')
    gueltig = heute + datetime.timedelta(days=gueltig_tage)
    leistung = str(a.get('leistung') or 'Ihr Projekt')
    for v in VORSILBEN:
        if leistung.startswith(v):
            leistung = leistung[len(v):]
    titel = kurz(leistung, 70) or 'Ihr Projekt'
    firma = kurz(a.get('firma'), 80)
    name = kurz(a.get('name'), 80)
    kunde = firma or name or 'Kunde (bitte ergänzen)'
    ort = kurz(a.get('ort') or a.get('stadt') or '', 80)
    betrag = p.get('betrag_netto_cent')
    d = {
        'nr': nr,
        'datum': heute.strftime('%d.%m.%Y'),
        'gueltig': gueltig.strftime('%d.%m.%Y'),
        'titel': titel,
        'untertitel': kunde,
        'kunde': kunde + (f' · {name}' if firma and name else ''),
        'ort': ort,
        'masse': 'Maß nach Aufmaß',
        'box_titel': 'Ihr Projekt',
        'box_text': f'Ihre Anfrage {a["nr"]} vom {a.get("datum", "")}: {kurz(leistung, 140)}',
        'positionen': [[titel, 'Leistungsumfang, Maße und Material bitte ergänzen', betrag_text(betrag)]],
        'anzahlung': 60,
        'summe_zusatz': 'Umfang laut Positionen',
        'b2b': bool(firma),
        '_entwurf': {
            'hinweis': 'Entwurf aus tools/angebot/aus_anfrage.py – vor dem Versand Positionen, Preise, Maße und Texte prüfen; diesen Block dann löschen.',
            'anfrage_nr': a['nr'],
            'region': a.get('region', ''),
            'frist': p.get('frist'),
            'zusammenfassung': str(a.get('zusammenfassung') or '')[:4000],
        },
    }
    warn = []
    if betrag is None:
        warn.append('Kein Projektbetrag eingetragen – Position steht auf 0 €.')
    if not ort:
        warn.append('Kein Ort angegeben – Montageort ergänzen.')
    warn.append('Positionen, Maße und Leistungsumfang ergänzen; „Maß nach Aufmaß“ ersetzen, sobald gemessen.')
    warn.append('Darstellung: ' + ('b2b = true (Firma angegeben: Netto groß, Brutto klein)' if firma else 'b2b = false (keine Firma: Brutto groß)') + ' – bei Bedarf ändern.')
    return d, warn


def main(argv):
    args, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in ('--nr', '--datum', '--gueltig-tage'):
            if i + 1 >= len(argv):
                print(__doc__); return 2
            opts[a] = argv[i + 1]; i += 2; continue
        if a == '--ueberschreiben':
            opts[a] = True; i += 1; continue
        if a.startswith('--'):
            print(__doc__); return 2
        args.append(a); i += 1
    if len(args) != 2:
        print(__doc__); return 2
    try:
        ziel = ausgabe_ok(args[1])
        if os.path.exists(ziel) and not opts.get('--ueberschreiben'):
            raise Abgelehnt(f'{args[1]} gibt es schon – vorhandene Angebote werden nicht überschrieben (bewusst: --ueberschreiben).')
        try:
            tage = int(opts.get('--gueltig-tage', 14))
        except ValueError:
            raise Abgelehnt('--gueltig-tage bitte als ganze Zahl.')
        if not 1 <= tage <= 90:
            raise Abgelehnt('--gueltig-tage zwischen 1 und 90.')
        try:
            with open(args[0], encoding='utf-8') as f:
                x = json.load(f)
        except (OSError, ValueError) as e:
            raise Abgelehnt(f'Exportdatei nicht lesbar ({e}).')
        d, warn = umwandeln(x, opts.get('--nr'), opts.get('--datum'), tage)
    except Abgelehnt as e:
        print(f'ABGELEHNT: {e}')
        return 1
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'Angebotsentwurf {d["nr"]} geschrieben: {args[1]}')
    for w in warn:
        print('HINWEIS:', w)
    print(f'PDF danach: python3 tools/angebot/angebot.py {args[1]}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
