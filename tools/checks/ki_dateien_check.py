"""Prüfer für die KI-Dateien llms.txt, llms-full.txt und preise.md (nur lesen).

    python3 tools/checks/ki_dateien_check.py [--kurz]

1. llms.txt nach llmstxt.org: beginnt mit „# Name“, danach ein Zitat „> …“ (Kurzbeschreibung mit der freigegebenen
   Positionierung), Abschnitte „## …“, „## Optional“ – falls vorhanden – als letzter Abschnitt; Zeile „- Stand: …“ im Kopf.
2. Alle eigenen Links und URLs in llms.txt und preise.md zeigen auf vorhandene Dateien (oder 301-Ziele der .htaccess);
   keine URL mit angehängtem Satzzeichen.
3. Abschnitt „## Preise“ in llms.txt = Ausgabe der Preisquelle (tools/preise/preise.py); preise.md nennt jeden Preis der
   Quelle mit netto und brutto, und die verlinkte Leistungsseite zeigt den Betrag.
4. llms-full.txt beginnt mit dem Kopf von llms.txt (sonst ist sie veraltet – tools/build_all.py ausführen).
5. Die beworbenen Dateien (/llms.txt, /llms-full.txt, /preise.md, /sitemap.xml) werden weder durch die .htaccess (403)
   noch durch robots.txt gesperrt (SEO-01).
Exit-Code 1 bei Fehlern.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'preise'))
import gemeinsam as G   # noqa: E402
import preise as P      # noqa: E402

BASIS = 'https://masar-werbeagentur.de'
BEWORBEN = ('/llms.txt', '/llms-full.txt', '/preise.md', '/sitemap.xml', '/robots.txt')
POSITIONIERUNG = 'MASAR – Full-Service-Werbeagentur für Design, Werbeprojekte und professionelle Projektkoordination.'
URL = re.compile(r'https://masar-werbeagentur\.de(/[^\s)\]<>"]*)?')
VOLL_GROSS = 350_000   # Byte – Hinweis, wenn llms-full.txt größer wird (viele Abrufer kürzen lange Dateien)


def weiterleitungen():
    p = os.path.join(G.ROOT, '.htaccess')
    ziele = set()
    if not os.path.exists(p): return ziele
    for m in re.finditer(r'RewriteRule \^([^\s]+)\$ (/[^\s]+) \[R=30[12]', G.lies(p)):
        pat = m.group(1).replace('\\.', '.')
        alt = re.match(r'(.*)\(([^)]*)\)(.*)', pat)
        if alt:
            for x in alt.group(2).split('|'):
                ziele.add(re.sub(r'\(.*?\)\??|/\?$|\?$', '', alt.group(1) + x + alt.group(3)))
        else: ziele.add(pat)
    return ziele


def vorhanden(pfad, umleit):
    p = pfad.split('#')[0].split('?')[0].lstrip('/')
    if p == '': return True
    if p in umleit: return True
    f = os.path.join(G.ROOT, p)
    if os.path.isdir(f): return os.path.exists(os.path.join(f, 'index.html'))
    return os.path.exists(f)


def pruefe_urls(B, name, text, umleit):
    for i, z in enumerate(text.split('\n'), 1):
        for m in URL.finditer(z):
            u = m.group(0)
            if re.search(r'[.,;:]$', u): B.fehler(f'{name}:{i}', f'URL endet mit Satzzeichen: {u}')
            pfad = (m.group(1) or '/').rstrip('.,;:')
            if not vorhanden(pfad, umleit): B.fehler(f'{name}:{i}', f'Link ins Leere: {u}')
        if z.count('](') > 8: B.hinweis(f'{name}:{i}', f'{z.count("](")} Links in einer Zeile – besser ein Link je Zeile')


def main():
    a = G.args()
    B = G.Bericht('ki_dateien_check')
    umleit = weiterleitungen()
    d = P.laden()
    for f in P.pruefen(d): B.fehler('tools/preise/preisliste.json', f)
    pl = os.path.join(G.ROOT, 'llms.txt')
    if not os.path.exists(pl):
        B.fehler('llms.txt', 'fehlt'); return B.ausgeben(a['kurz'])
    llms = G.lies(pl)
    z = llms.split('\n')
    if not z[0].startswith('# '): B.fehler('llms.txt:1', 'beginnt nicht mit „# Name“')
    erste = next((x for x in z[1:] if x.strip()), '')
    if not erste.startswith('> '): B.fehler('llms.txt', 'nach dem Titel fehlt die Kurzbeschreibung „> …“')
    elif POSITIONIERUNG not in erste: B.fehler('llms.txt', 'Kurzbeschreibung ohne die freigegebene Positionierung')
    kopf = llms.split('\n## ', 1)[0]
    if not re.search(r'^- Stand: ', kopf, re.M): B.fehler('llms.txt', 'Kopf ohne Zeile „- Stand: …“ (tools/seo/ki_dateien.py ausführen)')
    h2 = [x[3:].strip() for x in z if x.startswith('## ')]
    if 'Optional' in h2 and h2[-1] != 'Optional': B.fehler('llms.txt', f'„## Optional“ ist nicht der letzte Abschnitt (danach: {h2[h2.index("Optional") + 1]})')
    m = re.search(r'\n(## Preise.*?)(?=\n## )', llms, re.S)
    if not m: B.fehler('llms.txt', 'Abschnitt „## Preise“ fehlt')
    elif m.group(1).strip() != P.llms_abschnitt(d).strip():
        B.fehler('llms.txt', 'Abschnitt „## Preise“ weicht von der Preisquelle ab (tools/build_all.py ausführen)')
    pruefe_urls(B, 'llms.txt', llms, umleit)
    # preise.md
    pm = os.path.join(G.ROOT, 'preise.md')
    if not os.path.exists(pm): B.fehler('preise.md', 'fehlt')
    else:
        t = G.lies(pm)
        pruefe_urls(B, 'preise.md', t, umleit)
        for p in P.aktive(d):
            for region, n in p['netto'].items():
                b = P.brutto(n, d)
                if not re.search(rf'(?<![\d.,]){n} € netto[^()\n]*\({re.escape(b)} € brutto\)', t):
                    B.fehler('preise.md', f'{p["name"]}: {n} € netto ({b} € brutto) fehlt')
                seite = p['seiten'].get(region) or p['seiten'].get('alle')
                sp = os.path.join(G.ROOT, seite)
                if not os.path.exists(sp): B.fehler('preise.md', f'{p["name"]}: verlinkte Seite fehlt: {seite}'); continue
                st = G.klartext(G.lies(sp))
                if not re.search(rf'(?<![\d.,]){n}\s?€', st): B.hinweis('preise.md', f'{p["name"]} ({region}): {n} € steht nicht auf {seite}')
        if P.stand_datum(d) not in t: B.fehler('preise.md', f'Stand der Preise ({P.stand_datum(d)}) fehlt')
    # llms-full.txt
    pv = os.path.join(G.ROOT, 'llms-full.txt')
    if os.path.exists(pv):
        v = G.lies(pv)
        if not v.startswith(kopf.rstrip()): B.fehler('llms-full.txt', 'beginnt nicht mit dem Kopf von llms.txt – veraltet (tools/build_all.py ausführen)')
        if len(v.encode('utf-8')) > VOLL_GROSS: B.hinweis('llms-full.txt', f'{len(v.encode("utf-8")) // 1000} KB – viele Abrufer kürzen lange Dateien')
    else: B.fehler('llms-full.txt', 'fehlt')
    # Erreichbarkeit (SEO-01)
    robots = G.lies(os.path.join(G.ROOT, 'robots.txt')) if os.path.exists(os.path.join(G.ROOT, 'robots.txt')) else ''
    for pfad in BEWORBEN:
        regel = G.htaccess_sperre(pfad)
        if regel: B.fehler('.htaccess', f'{pfad} wird gesperrt (403) durch: {regel}')
        for mm in re.finditer(r'^Disallow:\s*(\S+)', robots, re.M):
            if pfad.startswith(mm.group(1)) and mm.group(1) != '/': B.fehler('robots.txt', f'{pfad} gesperrt durch Disallow: {mm.group(1)}')
    return B.ausgeben(a['kurz'])


if __name__ == '__main__':
    sys.exit(main())
