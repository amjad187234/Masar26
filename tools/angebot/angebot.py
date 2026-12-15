"""Angebote als A4-PDF im Masar-Layout (eine Seite).

Aufruf:
  python3 tools/angebot/angebot.py <angebot.json> [ausgabe-ordner]
  → <nr>.html und <nr>.pdf (Standard-Ordner: tools/angebot/privat/ – nicht im Git)

Kundendaten und Stempel gehören NICHT ins Repository (öffentlich auf GitHub):
  • JSON-Dateien mit Kundendaten in tools/angebot/privat/ ablegen (per .gitignore ausgeschlossen)
  • Stempel als tools/angebot/privat/stempel.png (fehlt er, bleibt das Feld leer)
Beispiel ohne echte Daten: tools/angebot/beispiel.json

Felder (JSON):
  nr, datum, gueltig, titel, untertitel, kunde, ort, masse,
  box_titel, box_text, bild (optional, Pfad relativ zur JSON-Datei),
  positionen: [[Leistung, Beschreibung (Zeilen mit \\n), Netto], …],
  anzahlung: Prozent (Standard 60; 0 = Zahlung komplett nach Lieferung),
  zahlungsziel_tage (Standard 7), hinweise: [..], summe_zusatz (Zeile unter der MwSt.),
  ohne_zahlung: true (Zahlungsblock weglassen), kopf (Überschrift statt „ANGEBOT“, z. B. „RICHTANGEBOT“), b2b: true (Netto groß, Brutto klein), total_titel (optional),

  Zwei Varianten: B2B ("b2b": true) = bisheriges Layout, Anzahlung/Rest wie „anzahlung“ (Standard 60/40).
  B2C (b2b nicht gesetzt, Verbraucher): gleiches Layout, aber „vertragsart“ ("werk" = Gestaltung/Anbringen/Montage, "ware" = Lieferung),
  Pflichtfeld „ausfuehrung“ (Liefer-/Ausführungsfrist, steht vor der Annahme im Angebot), „zahlungsplan“: [[Leistungsabschnitt, Prozent], …] (Summe 100;
  ohne Angabe: 100 % nach Abnahme/Lieferung – keine automatische Vorauszahlung, Abschläge nur nach § 632a BGB), bei Waren „individuell“: true/false.
  Ausgabe: <nr>.pdf = Angebot auf einer A4-Seite (Hinweis: AGB per Link); <nr>_Begleittext.txt = E-Mail-Text (B2C mit gesetzlichen Verbraucherinformationen, Widerrufsbelehrung je Vertragsart, Muster-Widerrufsformular).
  Keine AGB-/Anlage-PDF als Standard; nur auf Wunsch mit --anlage.
Rechnet Netto, 19 % MwSt., Brutto und Anzahlung/Rest selbst (auf Cent gerundet, Rest = Brutto − Anzahlung).
"""
import json, os, re, sys, html, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import widerruf as WID

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HERE, '..', '..'))).rstrip('/') + '/'
PRIVAT = os.path.join(HERE, 'privat')
GEWAEHR_PDF = os.path.join(HERE, 'gewaehrleistung_mitteilung.pdf')
FIRMA = ('Amjad Alblili<br>Bristolstraße 19E · 13349 Berlin<br>'
         '0178 514 3918 · info@masar-werbeagentur.de<br>masar-werbeagentur.de')
HINWEISE = [
    'Vor der Produktion erhalten Sie die Reinzeichnung zur Freigabe.',
    'Montage außerhalb Berlins und Zusatzarbeiten nach Absprache und gesonderter Berechnung.',
    'Fertigung und Montage erfolgen durch qualifizierte Partnerbetriebe, beleuchtete Anlagen durch eingetragene Fachbetriebe. Ihr Vertragspartner bleiben wir.',
    'Es gelten unsere Allgemeinen Geschäftsbedingungen: https://masar-werbeagentur.de/agb.html',
]


def eur(c):
    """Cent → '1.234,56 €'"""
    s = f'{c / 100:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return s + ' €'


def cent(v):
    if isinstance(v, str):
        v = v.replace('€', '').replace('.', '').replace(',', '.').strip()
    return round(float(v) * 100)


def e(t):
    return html.escape(str(t), quote=True)


def zeilen(t):
    return '<br>'.join(e(z) for z in str(t).split('\n'))


def bauen(d, aus):
    netto = sum(cent(p[2]) for p in d['positionen'])
    mwst = round(netto * 0.19)
    brutto = netto + mwst
    pz = int(d.get('anzahlung', 60))
    anz = round(brutto * pz / 100)
    rest = brutto - anz
    tage = int(d.get('zahlungsziel_tage', 7))

    rows = ''.join(
        f'<tr><td class="pos">{i:02d}</td><td class="l">{e(p[0])}</td><td>{zeilen(p[1])}</td>'
        f'<td class="r">{eur(cent(p[2]))}</td></tr>\n' for i, p in enumerate(d['positionen'], 1))

    bild = ''
    if d.get('bild'):
        src = os.path.join(os.path.dirname(d['_pfad']), d['bild'])
        ziel = os.path.join(aus, os.path.basename(src))
        if os.path.abspath(src) != os.path.abspath(ziel):
            shutil.copy(src, ziel)
        bild = (f'<img src="{e(os.path.basename(src))}" alt="Visualisierung" '
                'style="width:46mm;height:auto;display:block;border-radius:1mm">')

    stempel = ''
    if os.path.exists(os.path.join(PRIVAT, 'stempel.png')):
        shutil.copy(os.path.join(PRIVAT, 'stempel.png'), os.path.join(aus, 'stempel.png')) \
            if os.path.abspath(aus) != os.path.abspath(PRIVAT) else None
        stempel = '<img src="stempel.png" alt="Firmenstempel Masar Werbeagentur">'

    b2c = not d.get('b2b')
    if not str(d.get('ausfuehrung', '')).strip():
        sys.exit('Angebot: Feld "ausfuehrung" (Liefer-/Ausführungsfrist, z. B. "Montage am 12.01.2027" oder "Lieferung innerhalb von 10 Werktagen nach Freigabe") ist Pflicht und steht vor der Annahme im Angebot.')
    art = d.get('vertragsart', 'werk')
    if b2c:
        # Verbraucher: keine automatische Vorauszahlung. Abschläge nur nach Wert der erbrachten Leistung (§ 632a BGB) und nur wie im Angebot ausgewiesen.
        if art not in WID.ARTEN: sys.exit('B2C-Angebot: "vertragsart" muss "werk" oder "ware" sein')
        if 'anzahlung' in d and int(d['anzahlung']) > 0: print('HINWEIS: "anzahlung" wird bei Verbraucher-Angeboten ignoriert – Abschläge stehen in "zahlungsplan".', file=sys.stderr)
        plan = d.get('zahlungsplan') or [[('Gesamtbetrag nach Abnahme der Leistung' if art == 'werk' else 'Gesamtbetrag nach Lieferung'), 100]]
        if sum(int(x[1]) for x in plan) != 100: sys.exit('B2C-Angebot: "zahlungsplan" muss zusammen 100 % ergeben')
        pay = ''; verteilt = 0
        for k, (was, proz) in enumerate(plan):
            betrag = brutto - verteilt if k == len(plan) - 1 else round(brutto * int(proz) / 100)
            verteilt += betrag
            fael = 'zahlbar innerhalb von %d Tagen nach Rechnung' % tage
            nachw = ' – fällig erst nach Nachweis der erbrachten Leistung' if (art == 'werk' and k < len(plan) - 1) else ''
            pay += f'<tr><td class="k">{int(proz)} %</td><td>{e(was)}{nachw} – {fael}</td><td class="r">{eur(betrag)}</td></tr>\n'
        note = 'Beträge brutto inkl. 19 % MwSt. Keine automatische Vorauszahlung; Abschläge nur nach Leistungsstand (§ 632a BGB). Bankverbindung auf der Rechnung.'
        anz, rest = 0, brutto
    elif pz > 0:
        pay = (f'<tr><td class="k">{pz} % Anzahlung</td><td>bei Auftragsfreigabe, vor Produktionsbeginn</td><td class="r">{eur(anz)}</td></tr>\n'
               f'<tr><td class="k">{100 - pz} % Restzahlung</td><td>nach Montage/Lieferung – zahlbar innerhalb von {tage} Tagen ohne Abzug</td><td class="r">{eur(rest)}</td></tr>')
        note = ('Beide Beträge verstehen sich brutto inkl. 19 % MwSt. Die Bankverbindung finden Sie auf der Anzahlungsrechnung, '
                'die Sie nach Auftragsfreigabe erhalten.')
    else:
        pay = f'<tr><td class="k">Zahlung</td><td>nach Lieferung/Montage – zahlbar innerhalb von {tage} Tagen ohne Abzug</td><td class="r">{eur(brutto)}</td></tr>'
        note = 'Betrag brutto inkl. 19 % MwSt. Die Bankverbindung finden Sie auf der Rechnung.'

    # B2B: Netto steht groß, Brutto klein darunter
    total = (f'<small>{e(d.get("total_titel", "Gesamtpreis netto"))}</small><b>{eur(netto)}</b>'
             f'<small style="display:block;margin-top:1.5mm;opacity:.9">zzgl. 19 % MwSt. · brutto {eur(brutto)}</small>'
             if d.get('b2b') else f'<small>{e(d.get("total_titel", "Gesamtpreis brutto"))}</small><b>{eur(brutto)}</b>')
    hinw = ''.join(f'<li>{e(h)}</li>' for h in d.get('hinweise', HINWEISE))
    # optionale zweite Seite mit Entwürfen: "bilder": [["datei.jpg", "Bildunterschrift"], ...] – ein einzelnes Bild läuft über die volle Breite
    seite2 = ''
    if d.get('bilder'):
        zellen = ''
        for datei, text in d['bilder']:
            src = os.path.join(os.path.dirname(d['_pfad']), datei)
            ziel = os.path.join(aus, os.path.basename(datei))
            if os.path.abspath(src) != os.path.abspath(ziel):
                shutil.copyfile(src, ziel)
            zellen += (f'<figure style="margin:0;display:flex;flex-direction:column;min-height:0">'
                       f'<div style="flex:1;min-height:0;background:#f4f7f7;border-radius:2mm;overflow:hidden;display:flex;align-items:center;justify-content:center">'
                       f'<img src="{e(os.path.basename(datei))}" style="{"width:100%" if len(d["bilder"]) == 1 else "max-width:100%;max-height:100%"};object-fit:contain"></div>'
                       f'<figcaption style="font-weight:600;color:#132e50;padding:1.5mm 0 0;font-size:8.5pt">{e(text)}</figcaption></figure>')
        seite2 = (f'<div class="page" style="display:flex;flex-direction:column;page-break-before:always">'
                  f'<h2 style="margin-top:0">{e(d.get("bilder_titel", "Entwürfe"))} · Angebot {e(d["nr"])}</h2>'
                  f'<div style="{"" if len(d["bilder"]) == 1 else "flex:1;"}min-height:0;display:grid;{"grid-template-columns:1fr" if len(d["bilder"]) == 1 else "grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr"};gap:5mm;margin-top:3mm">{zellen}</div>'
                  f'<p class="note" style="margin-top:3mm">{e(d.get("bilder_hinweis", "Die Abbildungen sind Entwürfe zur Veranschaulichung; Farben und Details können in der Ausführung leicht abweichen."))}</p></div>')
    # optionale erste Seite „Überblick“ mit Bildkarten:
    # "karten": [{"bild": "x.jpg", "fit": "cover|contain", "posten": [["Titel", "Zeile 1\nZeile 2", "450"], ...]}, ...]
    # "karten_extra": [["Titel", "Text", "118" | "Geschenk"], ...]
    seite0 = ''
    if d.get('karten'):
        def preis(v):
            try:
                return eur(cent(v))
            except ValueError:
                return e(v)
        kk = ''
        for k in d['karten']:
            src = os.path.join(os.path.dirname(d['_pfad']), k['bild'])
            ziel = os.path.join(aus, os.path.basename(k['bild']))
            if os.path.abspath(src) != os.path.abspath(ziel):
                shutil.copyfile(src, ziel)
            posten = ''.join(
                f'<div class="kp"><div class="kt"><b>{e(t)}</b><span>{preis(pr)}</span></div>'
                f'<ul>{"".join(f"<li>{e(z)}</li>" for z in str(txt).split(chr(10)))}</ul></div>'
                for t, txt, pr in k['posten'])
            kk += (f'<div class="karte"><div class="kb" style="background:{e(k.get("grund", "#f4f7f7"))}">'
                   f'<img src="{e(os.path.basename(k["bild"]))}" style="object-fit:{e(k.get("fit", "cover"))};object-position:{e(k.get("pos", "center"))}"></div>'
                   f'<div class="kx">{posten}</div></div>')
        ex = ''.join(f'<div class="ke"><b>{e(t)}</b><span>{e(txt)}</span><i>{preis(pr)}</i></div>'
                     for t, txt, pr in d.get('karten_extra', []))
        seite0 = (f'<div class="page seite0"><div class="head"><div class="brand"><b>MASAR</b><span>WERBEAGENTUR BERLIN</span></div>'
                  f'<div class="addr">{FIRMA}</div></div>'
                  f'<div class="title"><h1>{e(d.get("karten_titel", "IHR PAKET"))}</h1><div class="sub">{e(d["titel"])}<br>{e(d.get("untertitel", d["kunde"]))}</div></div>'
                  f'<div class="karten">{kk}</div>'
                  + (f'<h2>{e(d.get("karten_extra_titel", "Außerdem im Paket"))}</h2><div class="kes">{ex}</div>' if ex else '')
                  + f'<div class="kband"><div><small>{e(d.get("karten_band", "Ihr Paketpreis"))}</small><b>{eur(netto)} netto</b></div>'
                    f'<div class="kr">{eur(brutto)} brutto inkl. 19 % MwSt.<br>{e(d.get("karten_band_text", ""))}</div></div>'
                  + f'<p class="note">{e(d.get("karten_hinweis", "Die Abbildungen sind Entwürfe zur Veranschaulichung; Farben und Details können in der Ausführung leicht abweichen. Alle Einzelpreise netto zzgl. 19 % MwSt. – Details, Zahlungsbedingungen und Auftragserteilung auf Seite 2."))}</p></div>')
    seite_v = verbraucher_seite(d, e(d['nr'])) if b2c else agb_anlage(e(d['nr']))
    ausf_row = f'<tr><td class="k">Ausführung / Frist</td><td colspan="3"><b>{e(d["ausfuehrung"])}</b></td></tr>'
    css = open(os.path.join(HERE, 'angebot.css'), encoding='utf-8').read().replace('{ROOT}', ROOT)
    nr = e(d['nr'])
    zahlblock = '' if d.get('ohne_zahlung') else f'<h2>Zahlungsbedingungen</h2>\n<table class="pay">\n{pay}\n</table>\n<p class="note">{note}</p>'
    return f'''<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<title>Angebot {nr} – {e(d['titel'])}</title>
<style>
{css}</style></head><body>{seite0}<div class="page">
<div class="head">
  <div class="brand"><b>MASAR</b><span>WERBEAGENTUR BERLIN</span></div>
  <div class="addr">{FIRMA}</div>
</div>
<div class="title"><h1>{e(d.get('kopf', 'ANGEBOT'))}</h1><div class="sub">{e(d['titel'])}<br>{e(d.get('untertitel', d['kunde']))}</div></div>
<table class="meta">
  <tr><td class="k">Kunde / Objekt</td><td>{e(d['kunde'])}</td><td class="k k2">Angebots-Nr.</td><td>{nr}</td></tr>
  <tr><td class="k">Montageort</td><td>{e(d.get('ort', ''))}</td><td class="k k2">Angebotsdatum</td><td>{e(d['datum'])}</td></tr>
  <tr><td class="k">Maße</td><td>{e(d.get('masse', ''))}</td><td class="k k2">Gültig bis</td><td><b>{e(d['gueltig'])}</b></td></tr>
  {ausf_row}
</table>
<div class="box"><div class="lbl">{e(d.get('box_titel', 'Ihr Projekt'))}</div><div class="txt" style="display:flex;gap:3mm;align-items:center">
  {bild}<span>{e(d.get('box_text', ''))}</span>
</div></div>
<h2>Leistungsumfang</h2>
<table class="items">
  <tr><th>Pos.</th><th>Leistung</th><th>Beschreibung / Maße</th><th class="r">Netto</th></tr>
{rows}</table>
<div class="sum">
  <table>
    <tr class="b"><td>Angebotspreis netto</td><td class="r">{eur(netto)}</td></tr>
    <tr><td>19 % MwSt.</td><td class="r">{eur(mwst)}</td></tr>
    <tr><td>{e(d.get('summe_zusatz', 'inkl. Lieferung und Montage in Berlin'))}</td><td class="r">✓</td></tr>
  </table>
  <div class="total">{total}</div>
</div>
{zahlblock}
<div class="foot">
  <div class="hinw"><b>Hinweise:</b><ul>{hinw}</ul></div>
  <div class="greet2">Mit freundlichen Grüßen<br>Masar Werbeagentur<br><b>Amjad Alblili</b></div>
</div>
<div class="sign2">
  <div class="col">
    <b>Auftragnehmer</b>
    <div class="row">
      <div class="fld"><div class="val">Berlin, {e(d['datum'])}</div><div class="cap">Ort, Datum</div></div>
      <div class="fld st">{stempel}<div class="cap">Unterschrift &amp; Stempel</div></div>
    </div>
  </div>
  <div class="col">
    <b>Auftraggeber – Auftragserteilung</b>
    <div class="hint">Hiermit beauftragen wir das Angebot {nr} zu den oben genannten Bedingungen.<br><b class="alt">Alternativ genügt Ihre Bestätigung per E-Mail oder WhatsApp.</b></div>
    <div class="row">
      <div class="fld"><div class="val"></div><div class="cap">Ort, Datum</div></div>
      <div class="fld"><div class="val"></div><div class="cap">Unterschrift &amp; Stempel</div></div>
    </div>
  </div>
</div>
</div>{seite2}</body></html>
''', (netto, mwst, brutto, anz, rest)


def _agb_text():
    """AGB (Stand-Datum steht im Text) als Anlage: aus agb.html gelesen, damit Angebot und Website denselben Wortlaut haben."""
    try:
        t = open(os.path.join(ROOT, 'agb.html'), encoding='utf-8').read()
        a = t.index('id="sec-geltung"'); a = t.rfind('<section', 0, a)
        b = t.index('<strong>Stand:</strong>', a); b = t.index('</p>', b) + 4
        seg = t[a:b]
    except (OSError, ValueError):
        return None
    out = []
    for m in re.finditer(r'<(h2|h3|p|li)[^>]*>(.*?)</\1>', seg, re.S):
        txt = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        txt = re.sub(r'\s+', ' ', txt)
        if not txt: continue
        out.append({'h2': '<h4 class="ah2">%s</h4>', 'h3': '<h5 class="ah3">%s</h5>', 'p': '<p>%s</p>', 'li': '<p class="li">• %s</p>'}[m.group(1)] % e(txt))
    return ''.join(out)


def agb_anlage(nr):
    """AGB mit Stand-Datum als Anlage (B2B und B2C): vor der Annahme des Angebots mitgeliefert."""
    agb = _agb_text()
    if not agb: return ''
    return (f'<div class="agbanl" style="page-break-before:always"><h2 style="margin-top:0">Anlage: Allgemeine Geschäftsbedingungen (Stand siehe letzte Zeile) · Angebot {nr}</h2>'
            f'<div class="agbcols">{agb}</div></div>')


def verbraucher_seite(d, nr):
    """Zusatzseiten für Angebote an Verbraucher (b2b nicht gesetzt): Vertrags- und Verbraucherinformationen, die zur Vertragsart passende
    Widerrufsbelehrung samt Muster-Widerrufsformular und die AGB mit Stand-Datum als Anlage – alles vor der Annahme des Angebots.
    ENTWURF zur anwaltlichen Prüfung (Wortlaut-Abgleich siehe widerruf.py)."""
    art = d.get('vertragsart', 'werk')
    indiv = bool(d.get('individuell', False))
    bel = ''
    for kind, txt in WID.belehrung(art, indiv):
        bel += f'<p style="margin:0 0 1.2mm">{("<b>" + e(txt) + "</b>") if kind == "h" else e(txt)}</p>'
    form = ''
    fz = WID.formular(art, indiv)
    if fz:
        form = (f'<p style="margin:2mm 0 1mm"><b>{e(WID.FORMULAR_UEBERSCHRIFT)}</b> {e(WID.FORMULAR_EINLEITUNG)}</p>'
                + ''.join(f'<p style="margin:0 0 1mm">{e(x)}</p>' for x in fz))
    ankreuz = ''
    if art == 'werk':
        ankreuz = (f'<div style="margin:2mm 0;padding:2mm 3mm;border:.3mm solid #132e50;border-radius:1.5mm">'
                   f'<p style="margin:0">☐ {e(WID.ANKREUZ)}</p><p style="margin:2mm 0 0">Ort, Datum, Unterschrift: ________________________________</p></div>')
    titel = WID.TITEL[art] if fz else 'Hinweis zum Widerrufsrecht'
    termin = e(d['ausfuehrung'])
    agb = _agb_text()
    agb_seiten = (f'<div class="agbanl" style="page-break-before:always"><h2 style="margin-top:0">Anlage: Allgemeine Geschäftsbedingungen (Stand siehe letzte Zeile) · Angebot {nr}</h2>'
                  f'<div class="agbcols">{agb}</div></div>') if agb else ''
    mit = '<p><b>Gesetzliche Gewährleistung:</b> Die harmonisierte Mitteilung liegt als separate Datei bei.</p>' if art == 'ware' else ''
    zahl_art = ('Abschlagszahlungen nur nach § 632a BGB in Höhe des Werts der erbrachten Leistungen; Schlusszahlung nach Abnahme' if art == 'werk'
                else 'Zahlung nach Lieferung, soweit im Angebot nichts anderes steht')
    return (f'<div class="page" style="page-break-before:always;font-size:7.4pt;line-height:1.35">'
            f'<h2 style="margin-top:0">Vertrags- und Verbraucherinformationen · Angebot {nr}</h2>'
            f'<p><b>Vertragspartner:</b> {e(WID.KONTAKT)}</p>'
            f'<p><b>Preis:</b> Gesamtpreis einschließlich 19 % Umsatzsteuer: siehe Seite 1 (brutto). Zusätzliche Kosten entstehen nur, wenn sie im Angebot ausgewiesen sind.</p>'
            f'<p><b>Zahlung:</b> {e(zahl_art)}. Zahlung per Überweisung. Die Zahlungstermine stehen auf Seite 1.</p>'
            f'<p><b>Liefer-/Ausführungsfrist:</b> {termin}</p>'
            f'<p><b>Vertragsschluss:</b> Der Vertrag kommt zustande, wenn Sie dieses Angebot innerhalb der Gültigkeit in Textform annehmen. Wir bestätigen den Vertragsinhalt anschließend auf einem dauerhaften Datenträger (PDF per E-Mail).</p>'
            f'<p><b>Mängelrechte:</b> Es gelten die gesetzlichen Mängelrechte. Eine zusätzliche Garantie geben wir nicht.</p>'
            f'<p><b>AGB:</b> Unsere Allgemeinen Geschäftsbedingungen (Stand siehe Anlage) sind diesem Angebot beigefügt. Zur Streitbeilegung: Wir sind nicht bereit und nicht verpflichtet, an einem Verfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>'
            f'{mit}<h2>{e(titel)}</h2>{bel}{ankreuz}{form}</div>{agb_seiten}')

def anlage_html(d):
    """Separate PDF-Anlage zum Angebot: B2C = Vertrags-/Verbraucherinformationen + Widerrufsunterlagen + AGB; B2B = AGB.
    Wird zusammen mit dem Angebot vor Vertragsschluss bereitgestellt (Datei <nr>_Anlage.pdf)."""
    nr = e(d['nr'])
    css = open(os.path.join(HERE, 'angebot.css'), encoding='utf-8').read().replace('{ROOT}', ROOT)
    body = verbraucher_seite(d, nr) if not d.get('b2b') else agb_anlage(nr)
    return f'<!doctype html>\n<html lang="de"><head><meta charset="utf-8"><title>Anlage zum Angebot {nr}</title><style>\n{css}</style></head><body>{body}</body></html>\n'


def begleittext(d):
    """E-Mail-Text zum Angebot (Datei <nr>_Begleittext.txt): persönlich und kurz. Bei Verbrauchern enthält er die gesetzlich nötigen
    Informationen, die zur Vertragsart passende Widerrufsbelehrung und das Muster-Widerrufsformular (Entwurf, Wortlaut-Abgleich siehe widerruf.py).
    Die AGB werden nur verlinkt (kein Standard-Anhang)."""
    nr = d['nr']; b2c = not d.get('b2b'); art = d.get('vertragsart', 'werk')
    t = []
    if b2c and not WID.AMTLICH_ABGEGLICHEN:
        t = ['### ENTWURF – NICHT VERSENDEN: Widerrufsbelehrung und Muster-Widerrufsformular sind noch nicht mit den amtlichen Anlagen 1 und 2 zum EGBGB abgeglichen (siehe widerruf.py). Diese Zeile erst nach dem Abgleich entfernen. ###', '']
        print('WARNUNG: B2C-Begleittext enthält nicht amtlich abgeglichene Widerrufstexte (Entwurf).', file=sys.stderr)
    t += [f'Betreff: Ihr Angebot {nr} – Masar Werbeagentur', '', 'Guten Tag,', '',
         f'vielen Dank für Ihre Anfrage. Im Anhang finden Sie unser Angebot {nr}.', '',
         f'Ausführung/Frist: {d["ausfuehrung"]}', '',
         'Unsere Allgemeinen Geschäftsbedingungen (Stand siehe Seitenende) finden Sie hier: https://masar-werbeagentur.de/agb.html – '
         'Sie können die Seite speichern oder ausdrucken. Wenn Sie lieber eine Datei möchten, schicken wir sie Ihnen gern.', '']
    if not b2c:
        t += ['Bei Fragen erreichen Sie mich direkt unter 0178 514 3918.', '', 'Freundliche Grüße', 'Amjad Alblili', 'Masar Werbeagentur']
        return '\n'.join(t) + '\n'
    indiv = bool(d.get('individuell', False))
    t += ['WICHTIGE INFORMATIONEN ZUM VERTRAG (vor Ihrer Entscheidung)', '',
          f'Vertragspartner: {WID.KONTAKT}',
          'Preis: Gesamtpreis einschließlich 19 % Umsatzsteuer siehe Angebot (brutto). Zusätzliche Kosten entstehen nur, wenn sie im Angebot stehen.',
          'Zahlung: ' + ('Abschlagszahlungen nur nach § 632a BGB in Höhe des Werts der erbrachten und nachgewiesenen Leistungen; Schlusszahlung nach Abnahme.' if art == 'werk' else 'Zahlung nach Lieferung, soweit im Angebot nichts anderes steht.') + ' Zahlung per Überweisung.',
          f'Liefer-/Ausführungsfrist: {d["ausfuehrung"]}',
          'Vertragsschluss: Der Vertrag kommt zustande, wenn Sie das Angebot innerhalb der Gültigkeit in Textform (z. B. per E-Mail) annehmen. Wir bestätigen Ihnen den Vertragsinhalt danach schriftlich per E-Mail.',
          'Mängelrechte: Es gelten die gesetzlichen Mängelrechte. Eine zusätzliche Garantie geben wir nicht.',
          'Streitbeilegung: Wir sind nicht bereit und nicht verpflichtet, an einem Verfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.', '']
    if art == 'ware':
        if not os.path.exists(GEWAEHR_PDF):
            sys.exit('B2C-Warenangebot: tools/angebot/gewaehrleistung_mitteilung.pdf (harmonisierte Mitteilung, DVO (EU) 2025/1960 Anhang I) fehlt.')
        t += ['GESETZLICHE GEWÄHRLEISTUNG', 'Im Anhang finden Sie die harmonisierte Mitteilung über das gesetzliche Gewährleistungsrecht (Datei „Gesetzliche-Gewaehrleistung.pdf“, A4, farbig). Bitte lesen Sie sie vor Ihrer Entscheidung.', '']
    fz = WID.formular(art, indiv)
    if not fz: t += ['HINWEIS ZUM WIDERRUFSRECHT', '']
    for kind, txt in WID.belehrung(art, indiv):
        t.append(txt); t.append('')
    if fz:
        if art == 'werk':
            t += ['Wenn wir vor Ablauf der Widerrufsfrist beginnen sollen, bestätigen Sie das bitte in Ihrer Annahme-E-Mail: „' + WID.ANKREUZ + '“', '']
        t += [WID.FORMULAR_UEBERSCHRIFT, WID.FORMULAR_EINLEITUNG, ''] + fz + ['']
    t += ['Bei Fragen erreichen Sie mich direkt unter 0178 514 3918.', '', 'Freundliche Grüße', 'Amjad Alblili', 'Masar Werbeagentur']
    return '\n'.join(t) + '\n'


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    p = [x for x in sys.argv[1:] if not x.startswith('--')][0]
    d = json.load(open(p, encoding='utf-8'))
    d['_pfad'] = os.path.abspath(p)
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    aus = args[1] if len(args) > 1 else PRIVAT
    os.makedirs(aus, exist_ok=True)
    h, (netto, mwst, brutto, anz, rest) = bauen(d, aus)
    f = os.path.join(aus, d['nr'] + '.html')
    open(f, 'w', encoding='utf-8').write(h)
    subprocess.run(['node', os.path.join(HERE, 'pdf.mjs'), f, f[:-5] + '.pdf'], check=True)
    open(os.path.join(aus, d['nr'] + '_Begleittext.txt'), 'w', encoding='utf-8').write(begleittext(d))
    if not d.get('b2b') and d.get('vertragsart', 'werk') == 'ware':
        shutil.copyfile(GEWAEHR_PDF, os.path.join(aus, 'Gesetzliche-Gewaehrleistung.pdf'))   # unverändert, A4, farbig, Anhang zur E-Mail
    if '--anlage' in sys.argv:   # nur auf ausdrücklichen Wunsch, nicht Standard
        fa = os.path.join(aus, d['nr'] + '_Anlage.html')
        open(fa, 'w', encoding='utf-8').write(anlage_html(d))
        subprocess.run(['node', os.path.join(HERE, 'pdf.mjs'), fa, fa[:-5] + '.pdf'], check=True)
    print(f'{f[:-5]}.pdf  netto {eur(netto)} · MwSt {eur(mwst)} · brutto {eur(brutto)} · Anzahlung {eur(anz)} · Rest {eur(rest)}')
