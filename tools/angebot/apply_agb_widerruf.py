"""Schreibt AGB § 8 (Widerruf) aus widerruf.py neu: getrennte Belehrungen je Vertragsart. Idempotent.
Aufruf: python3 tools/angebot/apply_agb_widerruf.py"""
import os, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import widerruf as W

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
e = lambda t: html.escape(t, quote=False)
def box(art, titel):
    h = f'<div class="ib">\n      <p><strong>{e(titel)}</strong></p>\n'
    for kind, txt in W.belehrung(art):
        if txt == 'Widerrufsbelehrung': continue
        h += '      <p>' + (f'<strong>{e(txt)}</strong>' if kind == 'h' else e(txt)) + '</p>\n'
    h += f'      <p><strong>{e(W.FORMULAR_UEBERSCHRIFT)}</strong> {e(W.FORMULAR_EINLEITUNG)}</p>\n'
    h += ''.join(f'      <p>{e(z)}</p>\n' for z in W.formular(art))
    return h + '    </div>\n'


NEU = ('<p>Unternehmern steht kein gesetzliches Widerrufsrecht zu. Verbrauchern kann bei Verträgen, die außerhalb von Geschäftsräumen oder ausschließlich über '
       'Fernkommunikationsmittel (z. B. E-Mail, Telefon, WhatsApp, Kontaktformular) geschlossen werden, ein Widerrufsrecht zustehen. Welche Belehrung gilt, hängt von der '
       'Vertragsart ab; Verbraucher erhalten die passende Belehrung mit dem Muster-Widerrufsformular zusammen mit dem Angebot, also vor Vertragsschluss.</p>\n'
       '    <p>Bei Verträgen, bei denen wir Werbemittel für Sie anbringen oder montieren lassen (z. B. Schilder, Schaufenster- oder Fahrzeugbeschriftung), und bei '
       'Gestaltungs- und anderen Dienstleistungen besteht das Widerrufsrecht (Variante B). Bei Verträgen über die Lieferung von Waren, die nach Ihren Vorgaben individuell '
       'gefertigt werden und nicht vorgefertigt sind (z. B. bedruckte Flyer, Banner oder Textilien ohne Montage), besteht es nicht (§ 312g Abs. 2 Nr. 1 BGB). '
       'Für die Lieferung vorgefertigter Waren gilt Variante A.</p>\n    '
       + box('ware', 'Variante A – Widerrufsbelehrung – Lieferung vorgefertigter Waren')
       + '    ' + box('werk', 'Variante B – ' + W.TITEL['werk']))

if __name__ == '__main__':
    p = os.path.join(ROOT, 'agb.html'); s = open(p, encoding='utf-8').read()
    a = s.index('<p>Unternehmern steht kein gesetzliches Widerrufsrecht zu.'); b = s.index('<h3>8.1', a)
    neu = s[:a] + NEU + '    ' + s[b:]
    if neu != s: open(p, 'w', encoding='utf-8').write(neu)
    print('AGB § 8:', 'geändert' if neu != s else 'unverändert')
