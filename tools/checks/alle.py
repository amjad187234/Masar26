"""Alle Prüfer in tools/checks/ nacheinander (nur lesen). Exit-Code 1, wenn einer einen Fehler meldet.

    python3 tools/checks/alle.py           Fehler und Hinweise je Prüfer
    python3 tools/checks/alle.py --kurz    nur Fehler und Zusammenfassung

Prüfer: preise_check (Preise gegen tools/preise/preisliste.json, „netto“ in Titeln/Beschreibungen, Brutto),
aussagen_check (keine Handwerks-/Eigenfertigungs-Aussagen), jsonld_check (strukturierte Daten, ein Firmenknoten),
ki_dateien_check (llms.txt, llms-full.txt, preise.md, Erreichbarkeit). Läuft auch in „python3 tools/build_all.py --check“.
"""
import os, subprocess, sys

HIER = os.path.dirname(os.path.abspath(__file__))
PRUEFER = ['preise_check', 'aussagen_check', 'jsonld_check', 'ki_dateien_check']


def main():
    extra = [a for a in sys.argv[1:] if a.startswith('--')]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    ergebnis = []
    for p in PRUEFER:
        print(f'── {p} ' + '─' * (60 - len(p)), flush=True)
        r = subprocess.run([sys.executable, os.path.join(HIER, p + '.py')] + extra, env=env)
        ergebnis.append((p, r.returncode))
        print(flush=True)
    for p, rc in ergebnis: print(f'  {p:18} {"FEHLER" if rc else "ok"}')
    return 1 if any(rc for _, rc in ergebnis) else 0


if __name__ == '__main__':
    sys.exit(main())
