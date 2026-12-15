"""Zentrale Preisquelle laden und ausgeben (tools/preise/preisliste.json).

Nur freigegebene, ohnehin veröffentlichte Verkaufspreise (netto). Vorschläge, Kosten und Margen gehören nicht hierher
(öffentliches Repository). Aufbau: „preise“ = nur AKTIVE, öffentlich gezeigte Preise (status „aktiv“), „archiv“ = ersetzte,
nicht mehr gültige Werte (status „archiviert“, gueltig_bis) – Ausgaben lesen nur aktive() / nach_id(), der Prüfer kennt das Archiv,
um Altwerte als Fehler zu melden. „leistungen“ = was der ab-Preis laut Seitentext enthält (Gestaltung, Produktion, Lieferung,
Partner-Montage, Elektroanschluss; Werte wie in inc/preise_admin.php), „leistungen_beleg“ = Fundstelle. Wer liest die Quelle:
  - tools/seo/ki_dateien.py   → Abschnitt „## Preise“ in llms.txt und die Datei preise.md
  - tools/seo/entitaet.py     → Leistungskatalog (hasOfferCatalog) im JSON-LD der Startseite
  - tools/checks/preise_check.py, tools/checks/ki_dateien_check.py → Prüfung der Website gegen die Quelle

    python3 tools/preise/preise.py              Liste anzeigen (Schema-Prüfung, Exit 1 bei Fehlern)
    python3 tools/preise/preise.py --llms       den Abschnitt „## Preise“ für llms.txt ausgeben
    python3 tools/preise/preise.py --leistungen was jeder ab-Preis laut Seitentext enthält (mit Fundstellen)

Brutto wird genau wie in tools/seo/brutto.py berechnet (netto × 1,19, kaufmännisch auf Cent gerundet).
"""
import json, os, sys
from decimal import Decimal, ROUND_HALF_UP

HIER = os.path.dirname(os.path.abspath(__file__))
DATEI = os.path.join(HIER, 'preisliste.json')
BASIS = 'https://masar-werbeagentur.de/'
MONATE = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember']
PREISARTEN = ('ab', 'mindest', 'fest')
AKTIV, ARCHIVIERT = 'aktiv', 'archiviert'
# Leistungsumfang je ab-Preis – Schlüssel und Werte wie PA_LEISTUNGEN / PA_LEISTUNG_WERTE in inc/preise_admin.php
LEISTUNGEN = {'design': 'Gestaltung', 'produktion': 'Produktion', 'lieferung': 'Lieferung', 'montage': 'Partner-Montage', 'elektro': 'Elektroanschluss'}
LEISTUNG_WERTE = {'enthalten': 'enthalten', 'nicht': 'nicht enthalten', 'aufpreis': 'gegen Aufpreis', 'entfaellt': 'entfällt', 'unklar': 'unklar'}


def laden(pfad=DATEI):
    with open(pfad, encoding='utf-8') as f:
        return json.load(f)


def aktive(d):
    """Die aktiven, öffentlich gezeigten Preise (alles unter „preise“ – pruefen() stellt sicher, dass dort nur status „aktiv“ steht)."""
    return [p for p in d.get('preise', []) if p.get('status', AKTIV) == AKTIV]


def archiv(d):
    """Ersetzte, nicht mehr gültige Werte (nie ausgeben – nur zum Erkennen von Altwerten)."""
    return list(d.get('archiv', []))


def leistungen(p):
    """{Schlüssel: Wert} für design, produktion, lieferung, montage, elektro – fehlende Angaben = „unklar“."""
    l = p.get('leistungen') or {}
    return {k: l.get(k, 'unklar') for k in LEISTUNGEN}


def pruefen(d):
    """Schema-Prüfung. Gibt eine Liste von Fehlertexten zurück (leer = in Ordnung)."""
    fehler = []
    for k in ('version', 'stand', 'mwst_prozent', 'regionen', 'einheiten', 'preise'):
        if k not in d: fehler.append(f'Pflichtfeld „{k}“ fehlt')
    gesehen = set()
    for p in d.get('preise', []):
        pid = p.get('id')
        if not pid: fehler.append(f'Eintrag ohne id: {p}'); continue
        if pid in gesehen: fehler.append(f'id doppelt: {pid}')
        gesehen.add(pid)
        for k in ('name', 'status', 'preisart', 'einheit', 'netto', 'seiten', 'freigabe'):
            if k not in p: fehler.append(f'{pid}: Pflichtfeld „{k}“ fehlt')
        if 'status' in p and p['status'] != AKTIV:
            fehler.append(f'{pid}: status „{p["status"]}“ unter „preise“ – dort stehen nur aktive Preise; ersetzte Werte gehören nach „archiv“')
        l = p.get('leistungen')
        if l is not None:
            if not isinstance(l, dict): fehler.append(f'{pid}: „leistungen“ muss ein Objekt sein')
            else:
                for k, v in l.items():
                    if k not in LEISTUNGEN: fehler.append(f'{pid}: unbekannte Leistung „{k}“ (erlaubt: {", ".join(LEISTUNGEN)})')
                    elif v not in LEISTUNG_WERTE: fehler.append(f'{pid}/{k}: unbekannter Wert „{v}“ (erlaubt: {", ".join(LEISTUNG_WERTE)})')
        for k in (p.get('leistungen_beleg') or {}):
            if k not in LEISTUNGEN: fehler.append(f'{pid}: Beleg für unbekannte Leistung „{k}“')
        if p.get('preisart') not in PREISARTEN: fehler.append(f'{pid}: unbekannte Preisart {p.get("preisart")}')
        if p.get('einheit') not in d.get('einheiten', {}): fehler.append(f'{pid}: unbekannte Einheit {p.get("einheit")}')
        netto = p.get('netto', {})
        if not netto: fehler.append(f'{pid}: kein Netto-Preis')
        for r, v in netto.items():
            if r != 'alle' and r not in d.get('regionen', {}): fehler.append(f'{pid}: unbekannte Region {r}')
            if not isinstance(v, int) or v <= 0: fehler.append(f'{pid}/{r}: Preis muss eine ganze Zahl > 0 sein ({v})')
        if 'alle' in netto and len(netto) > 1: fehler.append(f'{pid}: „alle“ und einzelne Regionen gemischt')
    for a in d.get('archiv', []):
        if a.get('id') not in gesehen: fehler.append(f'Archiv: unbekannte id {a.get("id")}')
        if a.get('status', ARCHIVIERT) != ARCHIVIERT: fehler.append(f'Archiv {a.get("id")}: status „{a.get("status")}“ – im Archiv nur „{ARCHIVIERT}“')
        if not a.get('gueltig_bis'): fehler.append(f'Archiv {a.get("id")}: „gueltig_bis“ fehlt')
        for r, v in (a.get('netto') or {}).items():
            if not isinstance(v, int) or v <= 0: fehler.append(f'Archiv {a.get("id")}/{r}: Preis muss eine ganze Zahl > 0 sein ({v})')
    return fehler


def region_basis(d, region):
    """Hamburg → nrw, Brandenburg → berlin (Erbregel aus preisliste.json)."""
    r = d['regionen'].get(region, {})
    return r.get('wie', region)


def netto(p, region, d):
    n = p['netto']
    if 'alle' in n: return n['alle']
    return n.get(region_basis(d, region))


def euro(x):
    """Wie tools/seo/brutto.py: 1.234 oder 1.234,50."""
    x = Decimal(x).quantize(Decimal('0.01'), ROUND_HALF_UP)
    ganz, cent = f'{x:.2f}'.split('.')
    ganz = f'{int(ganz):,}'.replace(',', '.')
    return ganz if cent == '00' else f'{ganz},{cent}'


def brutto(n, d):
    return euro(Decimal(n) * (Decimal(100 + d['mwst_prozent']) / Decimal(100)))


def stand_text(d):
    j, m, _ = d['stand'].split('-')
    return f'{MONATE[int(m) - 1]} {j}'


def stand_datum(d):
    j, m, t = d['stand'].split('-')
    return f'{t}.{m}.{j}'


def nach_id(d):
    """Nur aktive Preise (archivierte Werte sind keine gültigen Preise)."""
    return {p['id']: p for p in aktive(d)}


def _wert(p, region, d, mit_brutto=False):
    """„ab 45 €“, „ab 490 €/Monat“ (llms.txt) bzw. „ab 490 € netto pro Monat (583,10 € brutto)“ (preise.md)."""
    n = netto(p, region, d)
    e = d['einheiten'][p['einheit']]
    vor = 'ab ' if p['preisart'] == 'ab' else ''
    if not mit_brutto:
        return f'{vor}{n} €' + (e['llms'] if e['llms'].startswith('/') else '')
    zusatz = f' {e["text"]}' if e['llms'].startswith('/') else ''
    return f'{vor}{n} € netto{zusatz} ({brutto(n, d)} € brutto)'


def llms_abschnitt(d):
    """Der Abschnitt „## Preise …“ für llms.txt (ohne abschließende Leerzeile)."""
    z = [f'## Preise (netto, ab) – Stand {stand_text(d)}', '',
         f'Alle Preise netto zzgl. {d["mwst_prozent"]} % MwSt. (für Privatkunden weist die Website zusätzlich den Bruttopreis aus). '
         'Format: Berlin / NRW (Hamburg wie NRW).', '']
    gleich, gruppen = [], {}
    for p in aktive(d):
        if p.get('gruppe'): gruppen.setdefault(p['gruppe'], []).append(p); continue
        if 'alle' in p['netto']: gleich.append(p); continue
        e = d['einheiten'][p['einheit']]
        name = p['name'] + (f' ({e["llms"]})' if e['llms'] and not e['llms'].startswith('/') else '')
        vor = 'ab ' if p['preisart'] == 'ab' else ''
        z.append(f'- {name}: {vor}{p["netto"]["berlin"]} € / {p["netto"]["nrw"]} €')
    if gleich:
        z.append('- Überall gleich: ' + ', '.join(f'{p["name"]} {_wert(p, "berlin", d)}' for p in gleich))
    for g, ps in gruppen.items():
        info = d['gruppen'][g]
        z.append(f'- {info["titel"]} ({info["zusatz"]}): ' + ', '.join(f'{p["name"]} {_wert(p, "berlin", d)}' for p in ps))
    z += [f'- {b}' for b in d.get('bedingungen', [])]
    return '\n'.join(z)


def _seite(p, region):
    s = p['seiten']
    return BASIS + (s.get('alle') or s.get(region) or s.get('berlin'))


def preise_md(d, kopf):
    """Inhalt von preise.md. kopf = Firmenzeile (Name, Adresse, Telefon, E-Mail)."""
    z = ['# Preise – Masar Werbeagentur', '', kopf,
         f'Stand der Preise: {stand_datum(d)} · Aktuelle Fassung: {BASIS}preise.md · Jede Zeile nennt die Leistungsseite, auf der der Preis steht.', '',
         f'## Preise (netto, ab) – Stand {stand_text(d)}', '',
         f'Alle Preise netto zzgl. {d["mwst_prozent"]} % MwSt.; in Klammern der Bruttopreis inkl. {d["mwst_prozent"]} % MwSt. '
         'Format: Berlin / NRW (Hamburg wie NRW).', '']
    gruppen = {}
    for p in aktive(d):
        if p.get('gruppe'): gruppen.setdefault(p['gruppe'], []).append(p); continue
        e = d['einheiten'][p['einheit']]
        name = p['name'] + (f' ({e["text"]})' if e['text'] and p['einheit'] != 'banner' and not e['llms'].startswith('/') else '')
        if 'alle' in p['netto']:
            z.append(f'- {name}: {_wert(p, "berlin", d, True)} (überall gleich) – {_seite(p, "alle")}')
            continue
        seiten = [_seite(p, 'berlin')]
        if _seite(p, 'nrw') not in seiten: seiten.append(_seite(p, 'nrw'))
        z.append(f'- {name}: {_wert(p, "berlin", d, True)} / {_wert(p, "nrw", d, True)} – ' + ' · '.join(seiten))
    for g, ps in gruppen.items():
        info = d['gruppen'][g]
        z.append(f'- {info["titel"]} ({info["zusatz"]}): ' + ', '.join(f'{p["name"]} {_wert(p, "berlin", d, True)}' for p in ps)
                 + f' – {_seite(ps[0], "alle")}')
    z += [f'- {b}' for b in d.get('bedingungen', [])]
    return '\n'.join(z)


def katalog(d):
    """[(Katalogname, Seite, Netto Berlin, unitCode, unitText)] für den Leistungskatalog der Startseite."""
    out = []
    for p in aktive(d):
        if not p.get('katalog'): continue
        e = d['einheiten'][p['einheit']]
        seite = p['seiten'].get('alle') or p['seiten'].get('berlin')
        out.append((p['katalog'], seite, netto(p, 'berlin', d), e.get('unit_code'), e.get('unit_text')))
    return out


def main():
    d = laden()
    f = pruefen(d)
    for x in f: print('FEHLER', x)
    if '--llms' in sys.argv:
        print(llms_abschnitt(d)); return 1 if f else 0
    if '--leistungen' in sys.argv:
        print('Was der ab-Preis laut Seitentext enthält (Bestandsaufnahme, keine Zusage; „unklar“ = Seiten schweigen oder widersprechen sich):')
        for p in aktive(d):
            l = leistungen(p); b = p.get('leistungen_beleg') or {}
            print(f'\n{p["id"]} – {p["name"]}')
            for k, name in LEISTUNGEN.items():
                print(f'  {name:17} {LEISTUNG_WERTE[l[k]]:16} {b.get(k, "")}')
        return 1 if f else 0
    print(f'Preisliste {d["version"]} (Stand {stand_datum(d)}): {len(aktive(d))} aktive Preise, {len(archiv(d))} Archivwerte (ersetzt, nicht gültig)')
    for p in aktive(d):
        n = p['netto']
        werte = f'{n["alle"]} € überall' if 'alle' in n else f'{n["berlin"]} € Berlin / {n["nrw"]} € NRW'
        print(f'  {p["id"]:24} {p["preisart"]:7} {werte:28} {p["einheit"]}')
    return 1 if f else 0


if __name__ == '__main__':
    sys.exit(main())
