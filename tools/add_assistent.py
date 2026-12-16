"""Baut den Anfrage-Assistenten (assistent.js) in den Kontaktbereich von Leistungsseiten ein.
Das bisherige Formular bleibt erhalten – eingeklappt unter „Lieber das klassische Formular?“.
Idempotent (Marker data-as-inject). Aufruf: python3 add_assistent.py [--dry]

Dezember 2026: setzt zusätzlich in JEDES klassische Formular (action="/kontakt.php") aller Seiten die freiwillige Frage
„Wie sind Sie auf uns aufmerksam geworden?“ (Auswahlfeld name="quelle_kunde", Werte wie ANF_QUELLEN_KUNDE in
inc/anfragen.php) direkt vor den Datenschutz-Hinweis (p.consent-note) bzw. vor den Absende-Knopf. Idempotent: Formulare,
die das Feld schon haben, bleiben unverändert. Läuft in build_all.py nach den Generatoren – deren Seiten bekommen das
Feld also auch (die Generatoren selbst müssen es nicht kennen). Nur das Feld: python3 add_assistent.py --nur-quelle [--dry]"""
import re, sys, os, html
import os as _os
ROOT = _os.environ.get('MASAR_ROOT', _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..'))).rstrip('/') + '/'
CITY = {'koeln': 'Köln', 'duesseldorf': 'Düsseldorf', 'dortmund': 'Dortmund', 'essen': 'Essen', 'bochum': 'Bochum'}

# Datei → (data-start, nrw?, ort)
M = {
 'schilder-berlin.html': ('schild:0', 0, ''), 'leuchtreklame-berlin.html': ('schild:1', 0, ''),
 'praxisbeschilderung-berlin.html': ('schild:3', 0, ''), 'kanzleischild-berlin.html': ('schild:3', 0, ''),
 'aussenwerbung-berlin.html': ('schild', 0, ''), 'werbetechnik.html': ('', 0, ''),
 'schaufensterbeschriftung-berlin.html': ('schaufenster', 0, ''), 'fahrzeugbeschriftung-berlin.html': ('fahrzeug', 0, ''),
 'lkw-beschriftung-berlin.html': ('fahrzeug:2', 0, ''), 'sonnenschutzfolie-berlin.html': ('fensterfolie:0', 0, ''),
 'sichtschutzfolie-berlin.html': ('fensterfolie:1', 0, ''), 'sicherheitsfolie-berlin.html': ('fensterfolie:2', 0, ''),
 'pvc-banner-berlin.html': ('druck:1', 0, ''), 'foliendruck-berlin.html': ('druck:2', 0, ''), 'print.html': ('druck:0', 0, ''),
 'express-druck-berlin.html': ('druck:4', 0, ''), 'messebeschriftung-berlin.html': ('messe:1', 0, ''),
 'grafikdesign-berlin.html': ('design:0', 0, ''), 'digital-signage-berlin.html': ('design:2', 0, ''),
 'webdesign-berlin.html': ('web:0', 0, ''), 'digital.html': ('web:3', 0, ''),
 'werbung-gastronomie-berlin.html': ('', 0, ''),
 'werbetechnik-potsdam.html': ('', 0, 'Potsdam'), 'werbetechnik-brandenburg.html': ('', 0, ''), 'werbetechnik-berlin-wedding.html': ('', 0, 'Berlin-Wedding'),
 # NRW
 'werbeagentur-nrw.html': ('', 1, ''), 'leuchtreklame-nrw.html': ('schild:1', 1, ''), 'schilder-nrw.html': ('schild:0', 1, ''),
 'schaufensterbeschriftung-nrw.html': ('schaufenster', 1, ''), 'fensterfolie-nrw.html': ('fensterfolie', 1, ''),
 'webdesign-nrw.html': ('web:0', 1, ''), 'fahrzeugbeschriftung-nrw.html': ('fahrzeug', 1, ''), 'lkw-beschriftung-nrw.html': ('fahrzeug:2', 1, ''),
 'pvc-banner-nrw.html': ('druck:1', 1, ''),
}
for k, v in CITY.items():
    M[f'werbeagentur-{k}.html'] = ('', 1, v)
    # fensterfolie-<stadt>.html gibt es seit 24.10.2026 nicht mehr (zusammengeführt zu fensterfolie-nrw.html)
    for svc, st in [('leuchtreklame', 'schild:1'), ('schilder', 'schild:0'), ('schaufensterbeschriftung', 'schaufenster')]:
        M[f'{svc}-{k}.html'] = (st, 1, v)

def inject(f, start, nrw, ort, dry=False):
    p = ROOT + f
    if not os.path.exists(p): return 'fehlt'
    s = open(p, encoding='utf-8').read()
    if 'data-as-inject' in s: return 'schon'
    m = re.search(r'<(?:section|div)[^>]*id="kontakt"[^>]*>', s)
    if not m: return 'kein #kontakt'
    fm = re.search(r'<form[^>]*action="/kontakt\.php".*?</form>', s[m.end():], re.S)
    if not fm: return 'kein Formular'
    fs, fe = m.end() + fm.start(), m.end() + fm.end()
    # Behälter des Formulars (form-wrap / ähnliches) – Assistent davor setzen
    before = s[m.end():fs]
    wrap = None
    for wm in re.finditer(r'<div class="(form-wrap|contact-form|cf-wrap|form-card|cform)[^"]*"[^>]*>', before):
        wrap = wm
    attrs = ' data-assistent data-as-inject="1"' + (f' data-start="{start}"' if start else '') + (' data-region="nrw"' if nrw else '') + (f' data-ort="{html.escape(ort)}"' if ort else '')
    box = f'<div{attrs} style="margin-bottom:1.4rem"></div>\n'
    det_a = '<details class="as-classic" style="margin-top:.4rem"><summary style="cursor:pointer;font-weight:700;color:var(--teal-ink,#177567);padding:.6rem 0">Lieber das klassische Formular?</summary>\n'
    det_b = '\n</details>'
    ins_at = m.end() + wrap.start() if wrap else fs
    s2 = s[:ins_at] + box + s[ins_at:fs] + det_a + s[fs:fe] + det_b + s[fe:]
    if 'assistent.js' not in s2:
        s2 = s2.replace('</body>', '<script src="/assistent.js?v=16" defer></script>\n</body>', 1)
    if not dry: open(p, 'w', encoding='utf-8').write(s2)
    return 'ok' + (' (wrap)' if wrap else ' (direkt)')

# ─── Freiwillige Frage „Wie sind Sie auf uns aufmerksam geworden?“ in klassischen Formularen ───
QUELLEN = [('google', 'Google'), ('chatgpt', 'ChatGPT'), ('gemini', 'Google Gemini / KI-Übersicht'), ('perplexity', 'Perplexity'), ('copilot', 'Microsoft Copilot'), ('claude', 'Claude'), ('ki_andere', 'Andere KI'),
           ('social', 'Instagram / Facebook'), ('empfehlung', 'Persönliche Empfehlung'), ('bestandskunde', 'Bestandskunde'), ('sonstiges', 'Sonstiges'), ('keine_angabe', 'Keine Angabe')]
OHNE_ORDNER = {'.git', '.claude', 'node_modules', '__pycache__', 'intern', 'tools', 'admin', 'data', 'uploads', 'destadsmuur'}
FORM_RE = re.compile(r'<form\b[^>]*action="/kontakt\.php"[^>]*>.*?</form>', re.S)


def quelle_block(klasse, fid, einzug):
    opts = ''.join(f'<option value="{k}">{html.escape(t)}</option>' for k, t in QUELLEN)
    return (f'{einzug}<div class="{klasse} fg-quelle"><label for="{fid}">Wie sind Sie auf uns aufmerksam geworden? <small>(freiwillig)</small></label>'
            f'<select id="{fid}" name="quelle_kunde"><option value="">Bitte wählen (optional)</option>{opts}</select></div>\n')


def quelle_in_form(form, fid):
    if 'name="quelle_kunde"' in form:
        # vorhandene Auswahl auf die aktuelle Liste bringen (16.12.2026: KI-Plattformen einzeln)
        opts = ''.join(f'<option value="{k}">{html.escape(t)}</option>' for k, t in QUELLEN)
        return re.sub(r'(<select id="[^"]*" name="quelle_kunde"><option value="">Bitte wählen \(optional\)</option>).*?(</select>)',
                      lambda m: m.group(1) + opts + m.group(2), form, count=1, flags=re.S)
    klasse = 'mk-fg' if 'class="mk-fg' in form else 'fg'
    m = re.search(r'\n([ \t]*)<p class="consent-note"', form) or re.search(r'\n([ \t]*)<button\b[^>]*type="submit"', form)
    if not m:
        return form
    pos = m.start() + 1
    return form[:pos] + quelle_block(klasse, fid, m.group(1)) + form[pos:]


def quelle_datei(p, dry=False):
    s = open(p, encoding='utf-8').read()
    if 'action="/kontakt.php"' not in s:
        return None
    n = [0]
    def ersetzen(m):
        n[0] += 1
        return quelle_in_form(m.group(0), 'quelle-kunde' + ('' if n[0] == 1 else f'-{n[0]}'))
    s2 = FORM_RE.sub(ersetzen, s)
    if s2 != s and not dry:
        open(p, 'w', encoding='utf-8').write(s2)
    return s2 != s


def quelle_alle(dry=False):
    geaendert = 0
    for d, ds, fs in os.walk(ROOT):
        ds[:] = sorted(x for x in ds if x not in OHNE_ORDNER)
        for f in sorted(fs):
            if f.endswith('.html') and quelle_datei(os.path.join(d, f), dry):
                geaendert += 1
                print('quelle_kunde'.ljust(14), os.path.relpath(os.path.join(d, f), ROOT))
    print(f'Herkunftsfrage in Formularen: {geaendert} Datei(en) ' + ('würden geändert' if dry else 'geändert'))


if __name__ == '__main__':
    dry = '--dry' in sys.argv
    if '--nur-quelle' not in sys.argv:
        for f, (st, n, o) in M.items():
            print(f.ljust(42), inject(f, st, n, o, dry))
    quelle_alle(dry)
