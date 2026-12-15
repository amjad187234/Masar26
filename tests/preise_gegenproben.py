"""Gegenproben des Preis-Prüfers (tools/checks/preise_check.py) – Review 2, 15.12.2026.

    python3 tests/preise_gegenproben.py <Kopie der Website> <Arbeitsordner>     (über tests/run.sh)

Arbeitet nie im Repository: je Fall eine Kopie der Kopie, eine absichtlich falsche Preisangabe hinein, Prüfer mit --kurz,
Erwartung prüfen (Fehler bzw. auch mit --kurz sichtbarer Hinweis „ohne PD-ID“/„neu“). Ausgangslage: 0 Fehler, 0 ohne PD-ID.
Fälle: neuer Widerspruch erbt keine PD-ID (PD-R01), Textmuster deckt nur seinen Bereich (PD-R03), Paketpreise festgeschrieben
(PD-R04), --kurz zeigt neue Abweichungen (PD-R05), Archivwert in der Nähe (PD-R06), Preise ohne Leistungswort (PD-V01),
Teilmuster über Zeilen (PD-V02), JSON-LD-Zahlenpreise (PD-V03), PD-87 je Seite und Anzahl (PD-V04), Cent-Beträge (PD-V05).
"""
import os, re, shutil, subprocess, sys

if len(sys.argv) < 3:
    print('Aufruf: python3 tests/preise_gegenproben.py <Kopie der Website> <Arbeitsordner>'); sys.exit(2)
WT, SCR = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
if os.path.exists(os.path.join(WT, '.git')):
    print('Nicht im Repository selbst ausführen – tests/run.sh legt eine Kopie an.'); sys.exit(2)
BASIS = WT
os.makedirs(SCR, exist_ok=True)


def basis():
    pass


def kopie(name):
    z = os.path.join(SCR, name)
    if os.path.exists(z): shutil.rmtree(z)
    shutil.copytree(BASIS, z, symlinks=True, ignore=shutil.ignore_patterns('data', '*.sqlite'))
    return z


def aendern(root, datei, alt, neu, n=1):
    p = os.path.join(root, datei)
    s = open(p, encoding='utf-8').read()
    assert s.count(alt) >= 1, (datei, alt[:60])
    s = s.replace(alt, neu, n)
    open(p, 'w', encoding='utf-8').write(s)


def lauf(root):
    r = subprocess.run([sys.executable, os.path.join(root, 'tools', 'checks', 'preise_check.py'), '--kurz'], cwd=root,
                       env=dict(os.environ, MASAR_ROOT=root, PYTHONDONTWRITEBYTECODE='1'), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


ergebnisse = []


def fall(fid, name, erwartet, vorbereiten):
    root = kopie(name)
    vorbereiten(root)
    rc, out = lauf(root)
    shutil.rmtree(root, ignore_errors=True)
    ok = all(re.search(e, out, re.M) for e in erwartet)
    zeilen = [z for z in out.splitlines() if any(re.search(e, z, re.M) for e in erwartet)]
    ergebnisse.append((fid, ok, rc, zeilen[:4], out.splitlines()[-1]))


basis()
_null = kopie('null')
rc0, out0 = lauf(_null)
shutil.rmtree(_null, ignore_errors=True)
ergebnisse.append(('Ausgangslage', rc0 == 0 and '0 Fehler' in out0 and '0 ohne PD-ID' in out0, rc0, [], out0.splitlines()[-1]))

B = '<body>'
fall('PD-R01a', 'r01a', [r'^F praxisbeschilderung-berlin\.html:\d+ +Widerspruch zum aktiven Preis: „Praxisschild“ 69 €'],
     lambda r: aendern(r, 'praxisbeschilderung-berlin.html', B, B + '\n<p>Neu: Praxisschild ab 69 € netto.</p>'))
fall('PD-R01b', 'r01b', [r'^F blog/kanzleischild-regeln\.html:\d+ +Widerspruch zum aktiven Preis: „Firmenschild“ 749 €'],
     lambda r: aendern(r, 'blog/kanzleischild-regeln.html', B, B + '\n<p>Firmenschild ab 749 € netto.</p>'))
fall('PD-R01c', 'r01c', [r'^H assistent\.js:\d+ +ohne PD-ID .*Logo \+ Basis-CI.*890/890'],
     lambda r: aendern(r, 'assistent.js', "['Logo + Basis-CI', '/grafikdesign-berlin.html', 790, 'Logo, Farbwelt, Schriften und ein kurzer Gestaltungsleitfaden (Mini-Guide).', 'Logo + Basis-CI', 790,",
                       "['Logo + Basis-CI', '/grafikdesign-berlin.html', 890, 'Logo, Farbwelt, Schriften und ein kurzer Gestaltungsleitfaden (Mini-Guide).', 'Logo + Basis-CI', 890,"))
fall('PD-R03', 'r03', [r'^H werbung-pflegedienst-berlin\.html:\d+ +Vergleichspreis ohne PD-ID.*statt 999 € einzeln', r'^H werbung-pflegedienst-berlin\.html:\d+ +Preisspanne mit „netto“ ohne PD-ID'],
     lambda r: aendern(r, 'werbung-pflegedienst-berlin.html', '>statt 870 € einzeln</p>', '>statt 870 € einzeln, Montage 80–150 € netto, sonst statt 999 € einzeln</p>'))
fall('PD-R04', 'r04', [r'Teilmuster 1 von PD-77 nicht gefunden', r'neue Preisnennung ohne Leistungswort.*1390'],
     lambda r: aendern(r, 'werbung-kosmetikstudio-berlin.html', 'ab 1.290 € <span class="brutto">(1.535,10&nbsp;€ brutto)</span>', 'ab 1.390 € <span class="brutto">(1.654,10&nbsp;€ brutto)</span>'))
fall('PD-R05', 'r05', [r'^H blog/fahrzeugbeschriftung-kosten-berlin\.html:\d+ +neue Preisnennung', r'[1-9]\d* ohne PD-ID/neu/nicht gefunden'],
     lambda r: aendern(r, 'blog/fahrzeugbeschriftung-kosten-berlin.html', '<td class="price" data-label="Ab-Preis">ab 290 € netto <span class="brutto">(345,10&nbsp;€ brutto)</span></td>',
                       '<td class="price" data-label="Ab-Preis">ab 250 € netto <span class="brutto">(297,50&nbsp;€ brutto)</span></td>'))
def r06(r):
    aendern(r, 'leuchtreklame-berlin.html', B, B + '\n<p>Leuchtbuchstaben – ab 199 € netto je Buchstabe.</p>\n<p>Praxisschild: Paket ab 390 € netto.</p>')
fall('PD-R06', 'r06', [r'^F leuchtreklame-berlin\.html:\d+ +Archivwert in der Nähe: 199 €', r'^F leuchtreklame-berlin\.html:\d+ +Archivwert in der Nähe: 390 €'], r06)
def v01(r):
    aendern(r, 'werbung-kosmetikstudio-berlin.html', '<td class="pcell" data-label="Preis">ab 390 € netto', '<td class="pcell" data-label="Preis">ab 590 € netto')
    aendern(r, 'schilder-berlin.html', B, B + '\n<p>Unser neues Rundum-Sorglos-Angebot für Ihr Geschäft: ab 999 € netto.</p>')
fall('PD-V01', 'v01', [r'neue Preisnennung ohne Leistungswort.*\(1× 999 €', r'werbung-kosmetikstudio-berlin\.html.*(neue Preisnennung.*590|Teilmuster 4 von PD-78)'], v01)
fall('PD-V03', 'v03', [r'^F werbung-kosmetikstudio-berlin\.html:\d+ +JSON-LD minPrice 990', r'neue Preisnennung.*990'],
     lambda r: aendern(r, 'werbung-kosmetikstudio-berlin.html', '"minPrice": 1290,', '"minPrice": 990,'))
fall('PD-V04', 'v04', [r'^H schilder-berlin\.html:\d+ +Vergleichspreis ohne PD-ID.*statt 588 € einzeln'],
     lambda r: aendern(r, 'schilder-berlin.html', B, B + '\n<p>Neues Paket: statt 588 € einzeln</p>'))
def v04b(r):   # zusätzliche gleiche Summe auf einer Seite, für die PD-87 gilt → „neue Fundstelle – prüfen“
    aendern(r, 'werbung-kosmetikstudio-berlin.html', B, B + '\n<p>Noch ein Paket: statt 588 € einzeln</p>')
fall('PD-V04b', 'v04b', [r'PD-87: neue Fundstelle – prüfen \(5 statt 4'], v04b)
def v05(r):
    aendern(r, 'schilder-berlin.html', B, B + '\n<p>Firmenschild ab 129,90 € netto.</p>\n<p>Leuchtbuchstaben ab 199,50 € netto je Buchstabe.</p>')
fall('PD-V05', 'v05', [r'^F schilder-berlin\.html:\d+ +Widerspruch zum aktiven Preis: „Firmenschild“ 129,90 €', r'^F schilder-berlin\.html:\d+ +Widerspruch zum aktiven Preis: „Leuchtbuchstaben“ 199,50 €'], v05)
def v02(r):   # Teilmuster über Zeilen: Social-Media-Vorlagen-Tabelle trifft jetzt; Text der Beschriftung geändert → Teilmuster meldet sich
    aendern(r, 'blog/aussenwerbung-berlin-ratgeber.html', '<strong>Digitaldruckfolie Fassade</strong>', '<strong>Digitaldruck an der Fassade</strong>')
fall('PD-V02', 'v02', [r'Teilmuster 4 von PD-81 nicht gefunden'], v02)

ok_alle = True
for fid, ok, rc, z, letzte in ergebnisse:
    ok_alle &= ok
    print(f'  {"ok    " if ok else "FEHLER"} {fid:12} {letzte}')
    if not ok:
        for x in z: print('         ', x[:200])
        if os.environ.get('GITHUB_ACTIONS'): print(f'::error title=Preis-Gegenprobe::{fid}')
print(f"\n{sum(1 for x in ergebnisse if x[1])} bestanden, {sum(1 for x in ergebnisse if not x[1])} fehlgeschlagen")
sys.exit(0 if ok_alle else 1)
