"""Website für Handwerker (Generator: gen_folien.build_f). Entwürfe stammen aus Kundenprojekten, Inhaber 15.12.2026: „ohne Logos“ (Bilder aus den Vorschau-PDFs, Logos entfernt).
Keine Preise (Webdesign-Preise nur auf webdesign-berlin.html), keine Referenz-/Ranking-Aussagen."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'gen_folien.py'), encoding='utf-8').read()
exec(src[:src.index("\nif __name__")])

def fig(k, alt, cap, w=1400, h=777):
    return f'''<figure style="margin:0;background:#fff;border:1px solid var(--border);border-radius:var(--r);overflow:hidden">
        <img src="/handwerker-web-{k}-720.webp" srcset="/handwerker-web-{k}-540.webp 540w, /handwerker-web-{k}-720.webp 720w, /handwerker-web-{k}.webp 1400w" sizes="(max-width:700px) 100vw, 560px" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async" style="width:100%;height:auto;display:block">
        <figcaption style="padding:.9rem 1.1rem;font-size:14.5px;line-height:1.55;color:var(--muted)">{cap}</figcaption></figure>'''

def paar(n, titel, text, altd, alth):
    return ('<h3 style="margin:2rem 0 .3rem;text-align:center">' + titel + '</h3><p class="price-note" style="text-align:center;margin:0 0 1rem">' + text + '</p>'
        '<div class="reveal" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:1.25rem">\n      '
        + fig(n + '-desktop', altd, 'Startseite am Computer') + '\n      ' + fig(n + '-handy', alth, 'Dieselbe Seite am Handy, mit Leistungen und Anfrage-Assistent', 1871, 925) + '\n    </div>')

EXTRA = ('Beispiel-Entwürfe', 'So sieht <em>Ihre Website</em> vorab aus',
 'Zwei Entwürfe, die wir für Handwerksbetriebe vorbereitet haben – am Rechner und am Handy. Logos sind hier bewusst ausgeblendet.',
 paar('bau', 'Bau &amp; Sanierung', 'Leistungen, Ablauf in vier Schritten, Vorher-nachher-Projekte und ein Anfrage-Assistent in fünf Schritten.',
      'Entwurf einer Website für ein Bauunternehmen am Computer, Logo ausgeblendet', 'Entwurf einer Website für ein Bauunternehmen am Handy, Logo ausgeblendet')
 + paar('elektro', 'Elektroinstallation', 'Leistungen auf einen Blick, Foto-Upload und Anfrage direkt auf der Startseite.',
      'Entwurf einer Website für einen Elektrobetrieb am Computer, Logo ausgeblendet', 'Entwurf einer Website für einen Elektrobetrieb am Handy, Logo ausgeblendet')
 + '\n    <p class="price-note" style="text-align:center;margin-top:1.5rem">Entwürfe (Simulationen) – Bilder darin sind KI-Beispielbilder und werden später durch Ihre eigenen Fotos ersetzt. Für Ihren Betrieb erstellen wir den Entwurf mit Ihren Leistungen und Ihrem Logo.</p>')

P = dict(file='website-handwerker-berlin.html', crumb='Website für Handwerker', img='handwerker-web-bau-hero',
 parent=('Webdesign', 'webdesign-berlin.html'), finder_strip=False, tab_ey='Ablauf', hero_mobile=True,
 img_alt='Entwurf: Website eines Bauunternehmens auf Computer und Handy, Logo ausgeblendet',
 title='Website für Handwerker Berlin: Entwurf vorab | Masar',
 desc='Website für Handwerksbetriebe in Berlin: Sie sehen den Entwurf am Rechner und am Handy, bevor wir bauen – mit Anfrage-Assistent, Leistungsseiten und Projektbildern.',
 service_type='Webdesign für Handwerker', schema_name='Website für Handwerker in Berlin',
 badge='Webdesign · Handwerker', h1='Website für <em>Handwerker</em>',
 sub='Kunden suchen den Handwerker am Handy – oft zwischen zwei Terminen. Wir bauen Ihnen eine Website, die Ihre Leistungen klar zeigt und Anfragen leicht macht. Vorher sehen Sie den Entwurf als Simulation, am Rechner und am Handy.',
 trust='Entwurf vorab · mobil · Anfrage-Assistent · Projektbilder',
 usp=['Entwurf vor dem Bau', 'Für Handy optimiert', 'Anfrage mit Foto', 'Ein Ansprechpartner'],
 wa='Hallo, ich habe einen Handwerksbetrieb und interessiere mich für eine neue Website. Können Sie mir einen Entwurf zeigen?',
 angles_ey='Warum eine eigene Website', angles_h2='Gefunden werden. <em>Angefragt werden.</em>',
 angles_sub='Eine gute Handwerker-Website beantwortet in Sekunden: Was macht der Betrieb, wo, und wie komme ich an ein Angebot?',
 angles=[
  ('Leistungen auf einen Blick', 'Besucher erkennen sofort, was Sie anbieten und für welches Gebiet – ohne Suchen und ohne Scrollen.'),
  ('Anfrage mit Foto', 'Kunden beschreiben ihr Anliegen in wenigen Schritten und schicken ein Foto mit. Sie sehen vor dem Rückruf, worum es geht.'),
  ('Eigene Projekte zeigen', 'Vorher-nachher-Bilder Ihrer Arbeiten schaffen Vertrauen – mit Ihren Fotos, nicht mit Katalogbildern.'),
  ('Am Handy gut bedienbar', 'Große Knöpfe, kurze Wege, Anruf und WhatsApp mit einem Tipp.'),
 ],
 tab_h2='So <em>entsteht Ihre Website</em>', tab_sub='Vier Schritte – Sie sehen und entscheiden, bevor etwas live geht.',
 tab_cols=['Schritt', 'Was passiert', 'Was Sie tun'],
 tab_rows=[
  ['1 · Beratung', 'Wir klären Leistungen, Einsatzgebiet und was Kunden bei Ihnen anfragen sollen.', 'Erzählen, Logo und Fotos schicken'],
  ['2 · Entwurf (Simulation)', 'Sie bekommen eine Vorschau der Startseite am Rechner und am Handy.', 'Ansehen, Änderungen nennen'],
  ['3 · Bau', 'Wir bauen die Seiten, den Anfrage-Assistenten, Rechtstexte (Impressum, Datenschutz) und die Technik für Suchmaschinen.', 'Projektfotos und Texte prüfen'],
  ['4 · Freigabe &amp; Livegang', 'Sie testen die fertige Seite, wir schalten sie nach Ihrer Freigabe frei.', 'Freigeben'],
 ],
 tab_note='Wichtig: Wir sichern keine Platzierung bei Google oder in KI-Antworten zu – wir sorgen für eine saubere Grundlage (klare Texte, Leistungsseiten, strukturierte Daten). Rechtstexte lassen wir Sie vor Veröffentlichung prüfen.',
 extra=EXTRA,
 svc_h2='Was Ihre Website <em>enthalten kann</em>', svc_sub='Wir stellen zusammen, was zu Ihrem Betrieb passt.',
 services=[
  ('web', 'Startseite &amp; Leistungsseiten', 'Eine Seite je Leistung, damit Kunden genau das finden, was sie suchen.', '#kontakt'),
  ('stern', 'Projekte &amp; Vorher-nachher', 'Ihre Arbeiten als Galerie – mit Kurzbeschreibung.', '#kontakt'),
  ('karte', 'Anfrage-Assistent', 'Schritt für Schritt zur Anfrage, per WhatsApp oder E-Mail an Sie.', '/ki-fuer-handwerker-berlin.html'),
  ('schutz', 'Rechtstexte', 'Impressum und Datenschutz als Entwurf – von Ihnen zu prüfen.', '#kontakt'),
  ('druck', 'Passende Werbung', 'Fahrzeugbeschriftung, Firmenschild und Textilien im gleichen Auftritt.', '/werbung-handwerker-berlin.html'),
  ('neon', 'Logo &amp; Auftritt', 'Wenn noch kein Logo da ist, entwickeln wir es mit.', '/grafikdesign-berlin.html'),
 ],
 preis_h2='Was kostet <em>eine Website?</em>',
 preis_html='''<p>Den Preis nennen wir Ihnen nach der Beratung schriftlich als Angebot – abhängig von Umfang und gewünschten Funktionen. Orientierung zu unseren Webdesign-Leistungen finden Sie auf der <a href="/webdesign-berlin.html">Webdesign-Seite</a>.</p>
<p>Der Entwurf als Simulation hilft, vor dem Bau gemeinsam zu entscheiden – so gibt es keine Überraschungen.</p>''',
 recht_ey='Gut zu wissen', recht_h2='Ehrlich <em>geplant</em>', recht_sub=None,
 recht_html='''<p><strong>Ihre Inhalte:</strong> Fotos, Texte und Logos kommen von Ihnen oder werden mit Ihnen abgestimmt. Wir verwenden nur Bilder, an denen Rechte bestehen.</p>
<p><strong>Rechtstexte:</strong> Impressum und Datenschutz erstellen wir passend zur Seite; eine rechtliche Prüfung ersetzt das nicht.</p>
<p><strong>Berufsrechtliches:</strong> Pflichtangaben für Ihr Gewerbe (z.&nbsp;B. Handwerkskammer, Meisterbetrieb) setzen wir nur, wenn Sie sie bestätigen.</p>''',
 ablauf=[
  ('Gespräch', 'Per WhatsApp, Telefon oder vor Ort in Berlin.'),
  ('Entwurf', 'Vorschau am Rechner und am Handy.'),
  ('Bau', 'Seiten, Anfrage-Assistent und Technik.'),
  ('Freigabe', 'Sie testen, wir schalten live.'),
 ],
 faq_h2='Website für Handwerker – <em>Fragen &amp; Antworten</em>',
 faq=[
  ('Sehe ich vorher, wie die Website aussieht?', 'Ja. Sie bekommen vor dem Bau eine Simulation der Startseite am Rechner und am Handy und können Änderungen nennen.'),
  ('Kann ich Fotos meiner Baustellen zeigen?', 'Ja, gern. Bitte nur Fotos, bei denen Sie die Rechte haben und bei denen Kunden und Adressen nicht erkennbar sind, sofern nichts anderes vereinbart ist.'),
  ('Brauche ich schon ein Logo?', 'Nein. Wir können Ihr vorhandenes Logo übernehmen oder mit Ihnen ein neues entwickeln.'),
  ('Wird meine Seite bei Google ganz oben stehen?', 'Das können wir nicht zusagen. Wir bauen eine saubere technische und inhaltliche Grundlage; Platzierungen hängen von vielem ab.'),
  ('Arbeiten Sie auch außerhalb von Berlin?', 'Ja, Webdesign geht online – für Betriebe in Berlin, Brandenburg, NRW, Hamburg und darüber hinaus.'),
 ],
 links=[('/webdesign-berlin.html', 'Webdesign Berlin'), ('/werbung-handwerker-berlin.html', 'Werbung für Handwerker'), ('/ki-fuer-handwerker-berlin.html', 'Anfrage-Assistent für Handwerker'),
        ('/fahrzeugbeschriftung-berlin.html', 'Fahrzeugbeschriftung'), ('/referenzen.html', 'Referenzen')],
 form_opts=['Neue Website', 'Website überarbeiten', 'Logo &amp; Auftritt', 'Anfrage-Assistent', 'Weiß ich noch nicht'],
 form_labels=('Was brauchen Sie?', 'Ihr Betrieb &amp; Ihre Wünsche', 'Logo oder Fotos (optional)', 'Gern ein Logo oder Beispielfotos Ihrer Arbeiten.'),
 form_sub='Erzählen Sie kurz von Ihrem Betrieb – wir melden uns mit einem Vorschlag und zeigen Ihnen den Entwurf.',
 subject='Anfrage Website für Handwerker (Website)', msg_ph='z. B. Malerbetrieb in Berlin-Spandau, brauche eine neue Seite mit Leistungen und Anfrage',
 sticky=('Website für Handwerker', 'Entwurf vorab sehen – am Rechner und am Handy'))

if __name__ == '__main__':
    print(build_f(P))
