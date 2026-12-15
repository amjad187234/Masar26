"""Hält die geltende AGB-Fassung intern fest (Text + Prüfsumme) – für den Nachweis, welche Fassung vor Vertragsannahme zugänglich war.
Aufruf: python3 tools/angebot/agb_stand.py   → tools/angebot/agb_staende/AGB_<Stand>_<hash>.txt und VERZEICHNIS.md (idempotent).
Die AGB selbst sind öffentlich (agb.html); es stehen keine Kundendaten darin."""
import os, re, sys, html, hashlib, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import angebot
txt = angebot._agb_text()
if not txt: sys.exit('agb.html nicht lesbar')
klar = re.sub(r'<h4[^>]*>', '\n\n', txt); klar = re.sub(r'<h5[^>]*>', '\n', klar); klar = re.sub(r'</(h4|h5|p)>', '\n', klar)
klar = html.unescape(re.sub(r'<[^>]+>', '', klar)).strip()
m = re.search(r'Stand:\s*([^\n]+)', klar); stand = (m.group(1).strip() if m else 'unbekannt')
h = hashlib.sha256(klar.encode('utf-8')).hexdigest()
d = os.path.join(HERE, 'agb_staende'); os.makedirs(d, exist_ok=True)
name = f'AGB_{re.sub(r"[^0-9A-Za-zäöüÄÖÜ]+", "-", stand)}_{h[:8]}.txt'
f = os.path.join(d, name)
if not os.path.exists(f):
    open(f, 'w', encoding='utf-8').write(klar + '\n')
    v = os.path.join(d, 'VERZEICHNIS.md')
    kopf = '# Geltende AGB-Fassungen (intern)\n\nJede Zeile: Stand laut AGB, Datei, SHA-256 des Textes, Datum der Aufnahme. Quelle: https://masar-werbeagentur.de/agb.html\n\n| Stand | Datei | SHA-256 | aufgenommen |\n|---|---|---|---|\n'
    zeilen = open(v, encoding='utf-8').read() if os.path.exists(v) else kopf
    open(v, 'w', encoding='utf-8').write(zeilen + f'| {stand} | {name} | {h} | {datetime.date.today().isoformat()} |\n')
    print('aufgenommen:', name)
else:
    print('schon vorhanden:', name)
