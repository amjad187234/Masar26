"""Referenzen-Seite: je Leistung eine eigene Bilderstrecke (Slideshow) statt Filter-Raster.
Klick auf ein Bild öffnet die vorhandene Lightbox (blättert nur innerhalb der Kategorie).
Bilder liegen in /referenzen/ (groß: name.webp, Vorschau: name-720.webp falls vorhanden).
Nur echte Projektfotos; Kundennamen nur mit Erlaubnis. Idempotent (Marker).
Aufruf: python3 tools/seo/referenzen_slides.py
"""
import os, re, html
from PIL import Image

ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
SEITE = os.path.join(ROOT, 'referenzen.html')
A, Z = '<!-- slides:start -->', '<!-- slides:ende -->'

# (Datei ohne .webp, Bildunterschrift, Alt-Text)
KATEGORIEN = [
    ('leuchtreklame', 'Leuchtreklame', 'Leuchtkästen, Leuchtbuchstaben und Ausleger – geplant, gestaltet und fertig montiert.', [
        ('leuchtreklame-berlin-08', 'Sacher Barbershop, Berlin: Fassadenanlage am Eröffnungstag', 'Fassadenbeschriftung des Sacher Barbershops in Berlin am Eröffnungstag'),
        ('leuchtkasten-speisekarte-burgereat-01', 'Burger Eat: Leuchtkasten mit Speisekarte – von uns gestaltet und umgesetzt', 'Hochformatiger Leuchtkasten mit beleuchteter Speisekarte „Unsere Burger“ von Burger Eat, bei Dunkelheit eingeschaltet'),
        ('leuchtkasten-speisekarte-burgereat-02', 'Burger Eat: Leuchtkasten aus der Nähe, gut lesbar auch bei Dunkelheit', 'Nahaufnahme eines Leuchtkastens mit der Speisekarte „Unsere Burger – Rind & Chicken“ von Burger Eat'),
        ('leuchtreklame-berlin-05', 'Sacher Barbershop: hinterleuchtetes Logo im Innenraum', 'Hinterleuchtetes Logoschild des Sacher Barbershops an einer Innenwand in Berlin'),
        ('buchstaben-3d-innen-01', '3D-Buchstaben aus Acryl über einem Saaleingang, montiert', 'Grüne 3D-Buchstaben mit dem Namen einer Begegnungs- und Beratungsstätte an einer weißen Wand über einer Holztür'),
        ('leuchtreklame-berlin-04', 'Zweisprachige Anlage, deutsch und arabisch', 'Zweisprachige Leuchtwerbung für einen Eventsaal, deutsch und arabisch'),
        ('leuchtreklame-berlin-01', 'CRAVÉZ: Leuchtlogo und Thekenfront in einem Food-Court', 'Leuchtendes Logo und beleuchtete Thekenfront von CRAVÉZ (Dessert Bar) in Berlin'),
        ('leuchtreklame-berlin-03', 'Leuchtlogo über der Theke, daneben die Menü-Bildschirme', 'Rundes Leuchtlogo über einer Café-Theke neben zwei Menü-Bildschirmen'),
    ]),
    ('leuchtlogos', 'Runde Leuchtlogos & Ausleger', 'Ihr Logo als Leuchtkasten – rund oder eckig, einseitig oder als doppelseitiger Ausleger.', [
        ('leuchtlogo-rund-bside-montiert-01', 'Eventlocation in Berlin-Wedding: runder Leuchtausleger an der Fassade, montiert', 'Runder, leuchtender Ausleger mit dem Logo einer Eventlocation an einer Betonfassade, daneben ein Baum im Herbstlaub'),
        ('leuchtlogo-rund-bside-01', 'Eventlocation in Berlin-Wedding: runder Leuchtausleger beim Lichttest', 'Runder, beleuchteter Ausleger mit dem Logo einer Eventlocation, Schallplatte und Tonarm, im Dunkeln leuchtend'),
        ('leuchtlogo-rund-burgereat-montiert-01', 'Burger Eat: runder Leuchtausleger und zwei Leuchtkästen mit Speisekarte, bei der Montage', 'Ladenfront von „Burger Eat“ bei Nacht: runder Leuchtausleger mit Logo an der Fassade und zwei beleuchtete Speisekarten-Leuchtkästen links und rechts vom Eingang, davor eine Leiter'),
        ('leuchtlogo-rund-burgereat-montiert-02', 'Burger Eat: Leuchtausleger an der Fassade, darunter die beleuchteten Speisekarten', 'Runder Leuchtausleger „Burger Eat“ an der Hausfassade, darunter zwei beleuchtete Speisekarten-Leuchtkästen am Eingang, im Vordergrund eine Leiter'),
        ('leuchtlogo-rund-burgereat-01', 'Burger Eat: runder Leuchtkasten mit Fotodruck, eingeschaltet', 'Runder Leuchtkasten mit Burger, Pommes und Getränk und dem Schriftzug „Burger Eat“, hell leuchtend'),
        ('leuchtlogo-rund-bside-burgereat-01', 'Zwei doppelseitige Ausleger mit Wandhalter, fertig zur Montage', 'Zwei runde Leuchtausleger (Eventlocation und „Burger Eat“) mit schwarzem Wandhalter und Kabel, an eine Wand gelehnt'),
        ('leuchtreklame-berlin-06', 'Ausleger über dem Eingang, während der Montage', 'Runder Ausleger eines Barbershops wird über dem Eingang montiert'),
        ('leuchtkasten-rund-werkstatt-01', 'Gastronomie in Berlin: runder Leuchtkasten beim Testlauf', 'Runder schwarzer Leuchtkasten mit weiß leuchtendem Logo eines Gastronomiebetriebs beim Testlauf vor der Montage'),
    ]),
    ('schaufenster', 'Schaufenster & Folien', 'Beschriftung, Druckfolie und Milchglas – von innen oder außen verklebt.', [
        ('schaufensterfolie-store-hamburg-01', 'Oscar Jacobson, Hamburg: Store-Front vor der Eröffnung – rote Folie auf allen Scheiben, Logo und „Opening Soon“ außen', 'Rot leuchtende Schaufensterfront eines Stores in Hamburg bei Nacht mit schwarzem Logo „Oscar Jacobson“ und „Opening Soon“ auf beiden Fenstern, Symbol auf der Tür'),
        ('schaufensterfolie-store-hamburg-02', 'Oscar Jacobson, Hamburg: Logo und „Opening Soon“ als Folienplott auf dem Glas', 'Nahaufnahme: schwarzer Schriftzug „Oscar Jacobson – Opening Soon“ auf einer rot folierten Schaufensterscheibe'),
        ('schaufensterfolie-store-hamburg-04', 'Oscar Jacobson, Hamburg: die Front bei Tag, während der Montage', 'Schaufensterfront in Hamburg bei Tag: Tür, Oberlichter und rechtes Fenster bereits rot foliert, linkes Fenster noch frei'),
        ('schaufensterfolie-store-hamburg-03', 'Oscar Jacobson, Hamburg: Folie wird von innen verklebt', 'Monteur auf einer Leiter verklebt rote Transparentfolie von innen an einer hohen Schaufensterscheibe, daneben die bereits folierte Tür'),
        ('schaufensterfolie-store-hamburg-05', 'Oscar Jacobson, Hamburg: die Schrift wird von außen gesetzt', 'Monteur bringt abends die Webadresse als Folienschrift außen an der rot leuchtenden Schaufensterscheibe an'),
        ('oscar-jacobson-store-schriftzug-01', 'Oscar Jacobson, Hamburg: Schriftzug auf der Glasfront, Nahaufnahme', 'Dunkler Schriftzug „Oscar Jacobson“ auf der Glasfront eines Stores, davor Bügel mit Kleidung'),
        ('oscar-jacobson-store-schriftzug-02', 'Oscar Jacobson, Hamburg: der Schriftzug in der Einkaufsstraße', 'Schriftzug „Oscar Jacobson“ auf dem Schaufenster, im Hintergrund die weihnachtlich beleuchtete Einkaufsstraße'),
        ('praxis-schaufenster-berlin-02', 'LivePhysio, Berlin: Eröffnungsbeklebung, Logo-Blenden und Milchglas', 'Fertig beklebte Schaufensterfront von LivePhysio in Berlin mit bedruckten Folien, Logo-Blenden und Milchglas'),
        ('praxis-schaufenster-berlin-01', 'LivePhysio, Berlin: bei der Montage', 'Schaufenster einer Physiotherapiepraxis mit bedruckter Folie; zwei Monteure kleben weitere Folie'),
        ('aiyara-vorher-01', 'Aiyara Thai Massage, Berlin: so sah das Geschäft vorher aus', 'Graue Fassade eines Geschäfts mit Milchglas am Schaufenster und einfacher Tür, vor der Umsetzung'),
        ('aiyara-entwurf-01', 'Aiyara Thai Massage: unsere Simulation vorab, alle Scheiben mit Maßen', 'Entwurfsblatt mit allen Fenstern und der Tür, Folienmotive und Maße in Zentimetern'),
        ('aiyara-front-01', 'Aiyara Thai Massage: Schaufenster und Tür nach der Umsetzung', 'Schaufenster mit weißem Folienplott und Elefanten-Logo, bedruckte Oberlichter und Türfolie bei Nacht'),
        ('aiyara-fenster-logo-01', 'Aiyara Thai Massage: Logo als weißer Folienplott, Nahaufnahme', 'Weißer Folienplott mit Elefanten-Logo, Schriftzug, Telefonnummer und Website auf der Scheibe'),
        ('cafe-de-sammont-folie-02', 'Café De Sammont: bedruckte Folien an Fenstern und Tür, abends', 'Fassade eines Cafés bei Nacht: großflächig bedruckte Fensterfolien mit Açaí-Bowls, Brunch und Matcha, darüber die beleuchtete Schrift „Café De Sammont“'),
        ('cafe-de-sammont-folie-01', 'Café De Sammont: bedruckte Tür- und Fensterfolien', 'Bedruckte Folien mit Matcha-, Açaí- und Kaffee-Motiven an der Glastür und den Fenstern eines Cafés'),
        ('schaufensterbeschriftung-showroom-berlin-01', 'Showroom einer Badmarke in Berlin: weiße Schrift und Logo auf beiden Schaufenstern und der Tür, von innen montiert', 'Showroom-Front in Berlin mit weißer Folienschrift und Markenlogo auf zwei großen Schaufenstern und der Eingangstür'),
        ('schaufensterbeschriftung-showroom-berlin-02', 'Showroom einer Badmarke in Berlin: Folienschrift nach Brand Guide, exakt ausgerichtet', 'Nahaufnahme eines Schaufensters mit weißer Folienschrift und Markenlogo, dahinter Showroom mit Leuchten'),
        ('schaufensterfolie-fahrschule-01', 'Fahrschule in Berlin: bedruckte Schaufensterfolie mit freiem Sichtfenster in der Mitte', 'Bedruckte Schaufensterfolie einer Fahrschule in Blau und Grün mit Leistungen, Website und freiem Sichtfenster'),
        ('schaufensterfolie-fahrschule-montage-01', 'Fahrschule in Berlin: Schaufensterfolie direkt nach der Montage', 'Schaufenster einer Fahrschule mit frisch verklebter, bedruckter Folie in Blau und Grün, davor eine Leiter'),
        ('fensterbeschriftung-praxis-gold-01', 'Praxis: Schriftzug und Logo in Gold auf dem Oberlicht der Eingangstür', 'Goldene Folienschrift „Physiotherapie“ mit Logo auf dem gewölbten Oberlicht einer Eingangstür'),
        ('schaufensterbeschriftung-pflegedienst-berlin-01', 'Galileo, ambulanter Pflegedienst in Berlin: Logo und Firmenname am Fenster, Öffnungszeiten an der Tür', 'Weiße Fensterbeschriftung von Galileo, einem ambulanten Pflegedienst, in Berlin mit Logo, Firmenname und Öffnungszeiten an der Tür'),
        ('schaufensterbeschriftung-berlin-01', 'Kioskfront, vollflächig bedruckt', 'Vollflächig bedruckte Front eines Imbiss-Kiosks in Berlin'),
    ]),
    ('fahrzeuge', 'Fahrzeuge', 'Teilbeschriftung bis Vollfolierung – vom Kleinwagen über den Transporter bis zum Imbisswagen.', [
        ('fahrzeugfolierung-pflegedienst-berlin-01', 'Spandovia Pflege, Berlin: Teilfolierung in mattem Blau und weiße Beschriftung mit Logo, Telefonnummer und Website', 'Roter Kleinwagen des ambulanten Pflegedienstes Spandovia Pflege: Heck, Dach und hintere Seite matt blau foliert, auf den Türen weißes Logo, Telefonnummer und Website'),
        ('fahrzeugfolierung-pflegedienst-berlin-02', 'Spandovia Pflege: Heck in mattem Blau mit Logo und Telefonnummer', 'Heckansicht des Kleinwagens: matt blau foliert, links das weiße Logo von Spandovia Pflege, rechts die Telefonnummer; Kennzeichen unkenntlich gemacht'),
        ('fahrzeugfolierung-pflegedienst-berlin-03', 'Spandovia Pflege: die Beifahrerseite, fertig beschriftet', 'Rechte Fahrzeugseite: vorn rot, hinten matt blau foliert, auf den Türen Logo, Telefonnummer und Website in Weiß'),
        ('fahrzeugfolierung-pflegedienst-berlin-04', 'Die Beschriftung am Heck wird aufgezogen', 'Monteur zieht mit dem Rakel die Beschriftung auf das matt blau folierte Heck des Kleinwagens'),
        ('fahrzeugfolierung-pflegedienst-berlin-05', 'Sauberer Übergang von Rot zu mattem Blau an Tür und Dach', 'Nahaufnahme der hinteren Tür: geschwungene Kante zwischen rotem Lack und matt blauer Folie, darunter Telefonnummer und Website in Weiß'),
        ('fahrzeugfolierung-pflegedienst-berlin-06', 'Die blaue Folie wird auf die Seite aufgezogen', 'Matt blaue Folie liegt lose auf der hinteren Fahrzeugseite und wird Stück für Stück angelegt'),
        ('fahrzeugfolierung-pflegedienst-berlin-07', 'Beschriftung mit Übertragungsfolie auf den Türen', 'Weiße Schriftzüge mit Übertragungsfolie auf Fahrer- und hinterer Tür des roten Kleinwagens, vor dem Abziehen'),
        ('fahrzeugbeschriftung-berlin-04', 'Transporter eines Bauunternehmens, fertig beschriftet', 'Komplett beschrifteter Transporter eines Bauunternehmens in Berlin'),
        ('fahrzeugbeschriftung-berlin-03', 'Seitenbeschriftung mit Leistungsübersicht', 'Fertige Fahrzeugbeschriftung mit Logo, Leistungsliste und Kontaktdaten auf einem Transporter'),
        ('fahrzeugbeschriftung-berlin-01', 'Folie wird auf die Schiebetür aufgezogen', 'Beschriftungsfolie wird auf die Schiebetür eines Transporters aufgezogen'),
        ('fahrzeugbeschriftung-berlin-02', 'Applikationsfolie wird abgezogen', 'Applikationsfolie wird von der frisch verklebten Fahrzeugbeschriftung abgezogen'),
        ('fahrzeugfolierung-berlin-01', 'Vollfolierung eines Imbisswagens', 'Vollflächig folierter Imbisswagen für italienisches Streetfood'),
        ('fahrzeugfolierung-berlin-02', 'Menütafel direkt auf die Klappe foliert', 'Auf den Imbisswagen folierte Speisekarte mit Preisen'),
        ('fahrzeugfolierung-berlin-03', 'Logo und Illustration auf der Rückseite', 'Folierte Rückwand eines Imbisswagens mit Logo und Illustration'),
    ]),
    ('druck', 'Druck & Gastro-Werbung', 'Menütafeln, Kundenstopper, Blenden, Plakate und Fotowände.', [
        ('fotowand-event-peec-berlin-01', 'Peec AI, Berlin: Fotowand für ein Event – 1,77 × 2,50 m, mit rundem Ausschnitt für Fotos, nach der Druckdatei des Kunden gedruckt, geliefert und vor Ort aufgebaut', 'Weiße, frei stehende Fotowand von Peec AI mit rundem Ausschnitt in der Mitte und der Zeile „Find what you’re searching for“, aufgestellt vor Holzhütten'),
        ('speisekarte-a3-laminiert-burgereat-01', 'Burger Eat: Speisekarten im Format A3 – von uns gestaltet, als laminierte Karten umgesetzt', 'Mehrere schwarze, laminierte Speisekarten im Format A3 mit Burgern, Hot Dogs, Extras und Dips, in der Hand gehalten'),
        ('menuetafel-imbiss-montiert-01', 'Imbiss in Berlin: Menütafel über der Theke, fertig montiert', 'Breite schwarze Menütafel mit Döner, Pasta, Pizza und Burger über der Theke eines Imbisses'),
        ('imbisswagen-menuetafeln-01', 'Imbisswagen: große Menütafel, Aufsteller und Blenden', 'Gelber Imbisswagen mit großer schwarzer Menütafel, zwei Aufstellern und bedruckten Blenden'),
        ('grossformatdruck-werkstatt-01', 'Imbisswagen: Blende im Großformatdruck', 'Großformatdrucker druckt eine Blende mit Logo und „Kalte Getränke“'),
    ]),
    ('werkstatt', 'Aus der Fertigung', 'So entstehen die Arbeiten – bevor sie an die Fassade kommen.', [
        ('werkstatt-kaschieren-menuetafel-01', 'Menütafel für einen Imbiss: Druckfolie wird mit Heißluft und Rakel aufgezogen', 'Zwei Hände ziehen bedruckte Folie mit Heißluftföhn und Rakel auf eine schwarze Menütafel'),
        ('werkstatt-folie-aufziehen-menuetafel-01', 'Nassverklebung: Folie wird blasenfrei auf die Tafel gerakelt', 'Bedruckte Menütafel mit Seifenwasser, eine Hand rakelt die Folie glatt'),
        ('leuchtreklame-berlin-07', 'Leuchtbuchstaben, vor der Montage aufgebaut und geprüft', 'Blau leuchtende Profilbuchstaben für einen Barbershop beim Testlauf vor der Montage'),
        ('leuchtreklame-berlin-02', 'Leuchtkasten mit ausgefrästen Buchstaben, vor der Montage', 'Leuchtkasten für einen Friseursalon mit hinterleuchteten Buchstaben beim Testlauf vor der Montage'),
        ('werkstatt-farbfaecher-01', 'Farbton wählen wir gemeinsam am Folien-Farbfächer aus', 'Aufgefächerter Farbfächer für Klebefolien in der Hand, viele Farbtöne von Grün bis Gelb'),
    ]),
    ('displays', 'Digital Signage', 'Menü-Bildschirme mit Inhalten von uns.', [
        ('digital-signage-berlin-01', 'Menü-Bildschirme über der Theke, Inhalte von uns gestaltet', 'Fünf digitale Menütafeln über der Theke von CRAVÉZ (Dessert Bar) in Berlin'),
        ('digital-signage-berlin-02', 'Produktvideo auf dem Thekenbildschirm', 'Digitaler Bildschirm mit Produktvideo über einer Café-Theke'),
    ]),
    ('design', 'Grafikdesign', 'Speisekarten, Logos und Druckdaten.', [
        ('speisekarte-a3-laminiert-burgereat-01', 'Burger Eat: Speisekarte von uns gestaltet, umgesetzt als laminierte Karten im Format A3', 'Von Masar gestaltete schwarze Speisekarte für „Burger Eat“ mit Burgern, Hot Dogs, Extras und Dips, als laminierte A3-Karten'),
        ('speisekarte-design-berlin-01', 'Speisekarte, Titelseite', 'Gestaltete Titelseite einer Speisekarte mit Logo, Öffnungszeiten und QR-Code'),
        ('speisekarte-design-berlin-02', 'Speisekarte, Innenseite', 'Innenseite einer gestalteten Speisekarte mit Gerichten und Preisen'),
        ('speisekarte-design-berlin-03', 'Speisekarte, Hauptgerichte', 'Seite einer Speisekarte mit Tellergerichten und Produktfotos'),
        ('speisekarte-design-berlin-04', 'Speisekarte, Beilagen und Allergenkennzeichnung', 'Seite einer Speisekarte mit Salaten, Beilagen und Allergenkennzeichnung'),
    ]),
]

CSS = '''<style id="slides-css">
.sl-cat{margin:0 0 2.8rem}
.sl-head{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;margin:0 0 .9rem}
.sl-head h3{font:900 clamp(1.4rem,3vw,1.9rem)/1.05 "Barlow Condensed",sans-serif;text-transform:uppercase;color:var(--navy);margin:0}
.sl-head p{margin:.25rem 0 0;color:var(--muted);font-size:14.5px}
.sl-head small{color:var(--teal-ink);font-weight:700;letter-spacing:.6px}
.sl-nav{display:flex;gap:.5rem;flex:0 0 auto}
.sl-nav button{width:44px;height:44px;border-radius:50%;border:1px solid var(--border);background:#fff;color:var(--navy);font-size:22px;line-height:1;cursor:pointer;transition:.2s}
.sl-nav button:hover{border-color:var(--teal);color:var(--teal-ink)}
.sl-track{display:flex;gap:1rem;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;padding:4px 2px 10px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.sl-track::-webkit-scrollbar{display:none}
.sl-track .gal-item{flex:0 0 calc((100% - 2rem)/3);scroll-snap-align:start}
.sl-track .gal-item:hover{transform:none}
.sl-track .gal-item img{aspect-ratio:4/3;object-fit:cover;height:auto}
.sl-cap{display:block;padding:.65rem .85rem;font-size:13.5px;line-height:1.45;color:var(--muted);text-align:left;background:#fff}
.sl-dots{display:flex;gap:0;justify-content:center;flex-wrap:wrap;margin-top:.2rem}
.sl-dots button{width:24px;height:24px;border:0;background:none;padding:0;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.sl-dots button::before{content:"";width:8px;height:8px;border-radius:4px;background:#8fa3a3;transition:width .25s,background .25s}
.sl-dots button[aria-current="true"]{width:34px}
.sl-dots button[aria-current="true"]::before{width:22px;background:var(--teal)}
@media(max-width:900px){.sl-track .gal-item{flex-basis:calc((100% - 1rem)/2)}}
@media(max-width:600px){.sl-track .gal-item{flex-basis:84%}.sl-nav{display:none}}
@media(prefers-reduced-motion:reduce){.sl-track{scroll-behavior:auto}}
.ref-fokus{display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr);gap:1.8rem;align-items:center;background:#fff;border:1px solid var(--border);border-radius:16px;padding:1.4rem;margin:0 0 2.2rem}
.ref-fokus-v{margin:0;border-radius:12px;overflow:hidden}
.ref-fokus-v img,.ref-fokus-v video{width:100%;height:auto;display:block;aspect-ratio:9/16;object-fit:cover}
.ref-fokus-t small{color:var(--teal-ink);font-weight:700;letter-spacing:.6px;text-transform:uppercase;font-size:13px}
.ref-fokus-t h3{font:900 clamp(1.6rem,3.4vw,2.3rem)/1.05 "Barlow Condensed",sans-serif;text-transform:uppercase;color:var(--navy);margin:.3rem 0 .7rem}
.ref-fokus-t p{color:var(--muted);font-size:15.5px;line-height:1.65;margin:0 0 .8rem}
.ref-fokus-t a{color:var(--teal-ink);font-weight:700}
.ref-fokus-q{display:none}
@media(min-width:701px){.ref-quer{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr)}.ref-quer .ref-fokus-h{display:none}.ref-quer .ref-fokus-q{display:block;max-width:none}.ref-fokus-q img,.ref-fokus-q video{aspect-ratio:16/9;height:auto}}
@media(max-width:700px){.ref-fokus{grid-template-columns:1fr;padding:1rem}.ref-fokus-v{max-width:240px;margin:0 auto}}
</style>'''

JS = '''<script id="slides-js">
document.addEventListener('DOMContentLoaded', function(){
  var ruhig = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.sl-cat').forEach(function(cat){
    var tr = cat.querySelector('.sl-track'), items = tr.children, dots = cat.querySelector('.sl-dots');
    function breite(){ return items[0] ? items[0].getBoundingClientRect().width + 16 : tr.clientWidth; }
    function pos(){ return Math.round(tr.scrollLeft / breite()); }
    function geh(i){ var max = tr.scrollWidth - tr.clientWidth; var x = i * breite(); if (x > max + 4) x = 0; if (x < 0) x = max; tr.scrollTo({left: x, behavior: ruhig ? 'auto' : 'smooth'}); }
    cat.querySelector('.sl-prev').addEventListener('click', function(){ geh(pos() - 1); });
    cat.querySelector('.sl-next').addEventListener('click', function(){ geh(pos() + 1); });
    Array.prototype.forEach.call(items, function(it, i){ var b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Bild ' + (i + 1)); b.addEventListener('click', function(){ geh(i); }); dots.appendChild(b); });
    function markieren(){ var p = Math.min(pos(), items.length - 1); if (tr.scrollLeft + tr.clientWidth >= tr.scrollWidth - 4) p = items.length - 1; dots.querySelectorAll('button').forEach(function(b, i){ b.setAttribute('aria-current', String(i === p)); }); }
    tr.addEventListener('scroll', function(){ window.requestAnimationFrame(markieren); }, {passive: true}); markieren();
    if (ruhig || items.length < 2) return;
    var halt = false, sicht = false;
    ['mouseenter', 'focusin', 'touchstart'].forEach(function(e){ cat.addEventListener(e, function(){ halt = true; }, {passive: true}); });
    ['mouseleave', 'focusout'].forEach(function(e){ cat.addEventListener(e, function(){ halt = false; }); });
    if ('IntersectionObserver' in window) new IntersectionObserver(function(es){ sicht = es[0].isIntersecting; }, {threshold: .4}).observe(tr);
    setInterval(function(){ var v = tr.querySelector('video'); if (sicht && !halt && !document.hidden && !(v && !v.paused) && !document.getElementById('lb').classList.contains('open')) geh(pos() + 1); }, 4500);
  });
});
</script>'''

VA, VZ = '<!-- videos:start -->', '<!-- videos:ende -->'
FILM = ('digital-signage-cravez-film', 'Werbevideo für CRAVÉZ (Dessert Bar) in Berlin', 'Von uns gedreht und geschnitten: Cookies, Eis und Saucen direkt am Tresen – Marketingvideo für die Bildschirme im Laden und für Social Media, 24 Sekunden.')
# Menütafeln mit hellem Hintergrund (rote Imbiss-Tafeln bewusst nicht auf der Referenzseite)
TAFELN = [
    ('digital-signage-donuts-01', 'Handmade Donuts', 'Sortiment und Boxpreise im Wechsel mit Produktaufnahmen.'),
    ('digital-signage-bubble-tea-01', 'Signature Bubble Tea', 'Acht Sorten mit Preisen für zwei Größen.'),
    ('digital-signage-bubble-tea-02', 'Bubble Tea Milky Classics', 'Vier Klassiker, ruhig animiert.'),
    ('digital-signage-restaurant-01', 'Manakisch & Teigtaschen', 'Tagesangebot mit Preisen.'),
    ('digital-signage-restaurant-02', 'Burger', 'Vier Burger mit Preisschildern.'),
    ('digital-signage-restaurant-03', 'Eiergerichte & Salate', 'Frühstück und Salate auf einer Tafel.'),
]


def dauer(name):
    import subprocess
    try:
        return round(float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                           os.path.join(ROOT, 'videos', name + '.mp4')], capture_output=True, text=True).stdout))
    except Exception:
        return 0


def videokarte(name, titel, text, eager=False):
    w, h = Image.open(os.path.join(ROOT, 'videos', name + '.webp')).size
    return (f'<figure class="vid-card"><a class="vid-play" href="/videos/{name}.mp4" data-video data-w="1280" data-h="720" aria-label="Video abspielen: {html.escape(titel, quote=True)}">'
            f'<img src="/videos/{name}.webp" alt="{html.escape(titel, quote=True)} – Standbild aus dem Video" loading="{"eager" if eager else "lazy"}" width="{w}" height="{h}">'
            f'<span class="vid-icon" aria-hidden="true"></span></a><figcaption><strong>{html.escape(titel)}</strong>{html.escape(text)}</figcaption></figure>\n')


def videoblock():
    karten = ''.join(videokarte(n, t, x + (f' {dauer(n)} Sekunden.' if not x.endswith('Sekunden.') else '')) for n, t, x in TAFELN)
    return (f'{VA}\n<style>.vid-film{{max-width:860px;margin:0 auto 2rem}}.sl-track .vid-card{{flex:0 0 calc((100% - 2rem)/3);scroll-snap-align:start;margin:0}}'
            f'@media(max-width:900px){{.sl-track .vid-card{{flex-basis:calc((100% - 1rem)/2)}}}}@media(max-width:600px){{.sl-track .vid-card{{flex-basis:84%}}}}</style>\n'
            f'<div class="vid-film">{videokarte(*FILM)}</div>\n'
            f'<div class="sl-cat" id="ref-menuetafeln"><div class="sl-head"><div><small>{len(TAFELN)} Videos</small><h3>Menütafeln</h3><p>Antippen startet das Video.</p></div>'
            f'<div class="sl-nav"><button class="sl-prev" type="button" aria-label="Menütafeln: vorheriges Video">‹</button><button class="sl-next" type="button" aria-label="Menütafeln: nächstes Video">›</button></div></div>\n'
            f'<div class="sl-track" role="region" aria-label="Bilderstrecke Menütafeln" tabindex="0">\n{karten}</div><div class="sl-dots"></div></div>\n{VZ}\n')



def bild(name):
    gross = f'/referenzen/{name}.webp'
    klein = f'/referenzen/{name}-720.webp' if os.path.exists(os.path.join(ROOT, 'referenzen', name + '-720.webp')) else gross
    w, h = Image.open(os.path.join(ROOT, klein.lstrip('/'))).size
    return gross, klein, w, h


# Angezeigte Breite der Karten (CSS unten): Handy 84 % der Strecke, Tablet zwei, Computer drei je Zeile (≤ 1160 px)
GROESSEN = '(max-width: 600px) 75vw, (max-width: 900px) 46vw, 360px'


def srcset(klein, w):
    """Kleinere vorhandene Fassung (-480) mit echter Breite anbieten; sonst kein srcset."""
    p480 = os.path.join(ROOT, 'referenzen', os.path.basename(klein).replace('-720.webp', '-480.webp'))
    if not klein.endswith('-720.webp') or not os.path.exists(p480): return ''
    w480 = Image.open(p480).size[0]
    if w480 >= w: return ''
    return f' srcset="/referenzen/{os.path.basename(p480)} {w480}w, {klein} {w}w" sizes="{GROESSEN}"'


def block():
    teile = []
    for i, (key, titel, text, bilder) in enumerate(KATEGORIEN):
        karten = ''
        for j, (name, cap, alt) in enumerate(bilder):
            gross, klein, w, h = bild(name)
            # alle Strecken liegen weit unter dem ersten Bildschirm (Handy ab ~3.700 px, Computer ab ~2.400 px): nur „lazy“,
            # sonst laden drei Fotos und das Standbild des Films (zusammen ~230 KB) vor allem anderen (Messung 14.12.2026)
            karten += (f'<button class="gal-item" type="button" data-cat="{key}" data-src="{gross}" data-cap="{html.escape(cap, quote=True)}">'
                       f'<img src="{klein}"{srcset(klein, w)} alt="{html.escape(alt, quote=True)}" loading="lazy" width="{w}" height="{h}">'
                       f'<span class="sl-cap">{html.escape(cap)}</span></button>\n')
        teile.append(f'''<div class="sl-cat reveal" id="ref-{key}">
  <div class="sl-head"><div><small>{len(bilder)} Bilder</small><h3>{titel}</h3><p>{text}</p></div>
  <div class="sl-nav"><button class="sl-prev" type="button" aria-label="{titel}: vorheriges Bild">‹</button><button class="sl-next" type="button" aria-label="{titel}: nächstes Bild">›</button></div></div>
  <div class="sl-track" role="region" aria-label="Bilderstrecke {titel}" tabindex="0">
{karten}  </div>
  <div class="sl-dots"></div>
</div>''')
    nav = ''.join(f'<a class="filter-btn" href="#ref-{k}">{t}<span class="filter-count">{len(b)}</span></a>' for k, t, _, b in KATEGORIEN)
    fokus = ('<div class="ref-fokus" id="ref-oscar-jacobson-hamburg">'
             '<figure class="vid-card ref-fokus-v"><a class="vid-play" href="/videos/folienplott-store-hamburg.mp4" data-video data-w="720" data-h="1280" aria-label="Video abspielen: Folienplott „Opening Soon“ am Store von Oscar Jacobson in Hamburg">'
             '<img src="/videos/folienplott-store-hamburg.webp" alt="Schriftzug „Oscar Jacobson – Opening Soon“ auf rot folierter Scheibe – Standbild aus dem Video" loading="lazy" width="720" height="1280">'
             '<span class="vid-icon" aria-hidden="true"></span></a></figure>'
             '<div class="ref-fokus-t"><small>Neu · Projekt im Fokus</small><h3>Oscar Jacobson, Hamburg</h3>'
             # ohne Standort des Stores (kein Gebäudename, Audit H-05) und ohne Aussage, wer geklebt hat (nicht dokumentiert)
             '<p>Store-Eröffnung in Hamburg: Vor der Eröffnung des Stores wurde die komplette Front foliert – rote, lichtdurchlässige Folie von innen auf allen Scheiben, '
             'Logo, „Opening Soon“ und Webadresse als Folienplott von außen. Im Video: Die Übertragungsfolie wird abgezogen, die Schrift bleibt auf dem Glas. 14 Sekunden.</p>'
             '<p><a href="/projekt-schaufensterfolie-hamburg.html">Zum Projekt: Ablauf, Fotos, Video →</a> · <a href="#ref-schaufenster">Fotos in der Bilderstrecke ↓</a><br>'
             '<a href="/werbeagentur-hamburg.html">Werbeagentur Hamburg →</a> · <a href="/schaufensterfolie-store-eroeffnung.html">Schaufensterfolie zur Store-Eröffnung →</a></p></div></div>\n')
    # zweites Projekt mit Video: Burger Eat (Einverständnis des Kunden laut Inhaber, 02.12.2026)
    fokus += ('<div class="ref-fokus ref-quer" id="ref-burger-eat">'
              '<figure class="vid-card ref-fokus-v ref-fokus-q"><a class="vid-play" href="/videos/leuchtkasten-speisekarte-burgereat-quer.mp4" data-video data-w="1280" data-h="720" aria-label="Video abspielen: Vom Druck zum Leuchtkasten, Burger Eat (Querformat)">'
              '<img src="/videos/leuchtkasten-speisekarte-burgereat-quer.webp" alt="Beleuchtete Speisekarte „Unsere Burger“ im Leuchtkasten – Standbild aus dem Video" loading="lazy" width="1280" height="720">'
              '<span class="vid-icon" aria-hidden="true"></span></a></figure>'
              '<figure class="vid-card ref-fokus-v ref-fokus-h"><a class="vid-play" href="/videos/leuchtkasten-speisekarte-burgereat.mp4" data-video data-w="720" data-h="1280" aria-label="Video abspielen: Vom Druck zum Leuchtkasten, Burger Eat">'
              '<img src="/videos/leuchtkasten-speisekarte-burgereat.webp" alt="Beleuchtete Speisekarte „Unsere Burger“ im Leuchtkasten – Standbild aus dem Video" loading="lazy" width="720" height="1280">'
              '<span class="vid-icon" aria-hidden="true"></span></a></figure>'
              '<div class="ref-fokus-t"><small>Aus der Arbeit · Burger Eat</small><h3>Vom Druck zum Leuchtkasten</h3>'
              '<p>Für Burger Eat haben wir die Speisekarte gestaltet und das Projekt umgesetzt: zwei Leuchtkästen am Eingang, ein runder Leuchtausleger an der Fassade und laminierte Karten im Format A3. '
              f'Im Video: Druck, Aufziehen mit dem Rakel, Glätten mit Heißluft und der fertige Leuchtkasten. {dauer("leuchtkasten-speisekarte-burgereat")} Sekunden.</p>'
              '<p><a href="#ref-leuchtreklame">Fotos vom Projekt ansehen ↓</a> · <a href="/leuchtreklame-berlin.html">Leuchtreklame in Berlin →</a></p></div></div>\n')
    return (f'{A}\n{CSS}\n{fokus}<div class="filters" role="navigation" aria-label="Zu einer Leistung springen">{nav}</div>\n'
            + '\n'.join(teile) + f'\n{JS}\n{Z}\n')


def main():
    s = open(SEITE, encoding='utf-8').read()
    if A in s:
        s = re.sub(re.escape(A) + r'.*?' + re.escape(Z) + r'\n?', block(), s, flags=re.S)
    else:   # erstes Mal: Filter + Raster ersetzen
        m = re.search(r'    <div class="filters" role="group".*?<p class="gal-empty" id="galEmpty" hidden>.*?</p>\n', s, flags=re.S)
        if not m: raise SystemExit('Galerie nicht gefunden')
        s = s[:m.start()] + block() + s[m.end():]
        s = s.replace('<p class="sec-sub">Filtern Sie nach dem, was Sie selbst vorhaben. Ein Klick auf ein Bild zeigt es in groß.</p>',
                      '<p class="sec-sub">Jede Leistung hat ihre eigene Bilderstrecke – wischen oder mit den Pfeilen blättern. Ein Klick zeigt das Bild in groß.</p>')
        # Lightbox blättert nur innerhalb der Kategorie des geöffneten Bildes
        s = s.replace("function visible(){ return items.filter(function(it){ return !it.hidden; }); }",
                      "function visible(){ var c = opener ? opener.dataset.cat : null; return items.filter(function(it){ return !it.hidden && (!c || it.dataset.cat === c); }); }")
    if VA in s:
        s = re.sub(re.escape(VA) + r'.*?' + re.escape(VZ) + r'\n?', videoblock(), s, flags=re.S)
    else:
        m = re.search(r'    <div class="vid-grid">.*?\n    </div>\n', s, flags=re.S)
        if m: s = s[:m.start()] + videoblock() + s[m.end():]
    s = s.replace('<p class="sec-sub">Eine Menütafel steht selten still. Zwei Beispiele – alle acht Tafeln aus drei Betrieben liegen auf der Seite zu dieser Leistung.</p>',
                  '<p class="sec-sub">Eine Menütafel steht selten still. Oben ein Werbevideo, das wir vor Ort gedreht haben, darunter Menütafeln aus unserem Studio.</p>')
    open(SEITE, 'w', encoding='utf-8').write(s)
    print(sum(len(k[3]) for k in KATEGORIEN), 'Bilder in', len(KATEGORIEN), 'Bilderstrecken')


if __name__ == '__main__':
    main()
