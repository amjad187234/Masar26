"""Aussagen-Prüfer: keine Texte, die Masar als Handwerksbetrieb, Hersteller oder Arbeitgeber eigener Teams vor Ort darstellen
(nur lesen). Geschäftsmodell laut Mandat 2027: Full-Service-Werbeagentur – Beratung, Gestaltung, Planung und
Projektkoordination; Fertigung in einer Partnerwerkstatt, Montage durch Partnerbetriebe, beleuchtete Anlagen und Elektro
durch eingetragene Fachbetriebe; keine eigene Werkstatt, keine Filialen, keine eigenen Teams in NRW/Hamburg.

    python3 tools/checks/aussagen_check.py          Fehler und Hinweise
    python3 tools/checks/aussagen_check.py --kurz   nur Fehler und Zusammenfassung

Geprüft werden alle öffentlichen Dateien (HTML, Skripte, llms.txt, llms-full.txt, preise.md):
1. ALT: die alten Formulierungen aus der Ersetzungstabelle des Wording-Audits (14.12.2026) – wörtlich, dürfen nicht zurückkehren.
2. MUSTER: allgemeine Muster (eigene Teams/Montageteam, „unser Team in NRW“, eigene Werkstatt/Produktion, Selbstbezeichnung als
   Handwerks-/Meister-/Fachbetrieb, „wir montieren“, Schema-Typ PrintShop, Filiale außerhalb Berlins). Verneinungen („kein
   Handwerksbetrieb“, „keine eigene Werkstatt“) und die Ausnahmen in ERLAUBT sind zugelassen.
3. OFFEN: Stellen, die bewusst auf die Entscheidung des Inhabers warten (Hinweis statt Fehler).
Exit-Code 1 bei Fehlern.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemeinsam as G   # noqa: E402

# 1. Alte Formulierungen (Spalte „Alt“ der Ersetzungstabelle, Befund-Nummer zur Rückverfolgung)
ALT = [
    ("A1", "Wir gestalten, fertigen und montieren Ihre Werbung – vom Firmenschild über die Leuchtreklame bis zum beschrifteten Transporter."),
    ("A2", "<li>Montage durch unser Team und eingetragene Partnerbetriebe</li>"),
    ("A3", "<li><b>Fertigung &amp; Montage</b><span>durch unser Team – Sie müssen nichts tun</span></li>"),
    ("A4", "Wir gestalten, unsere Partnerwerkstatt in Berlin druckt und fertigt, und wir montieren vor Ort."),
    ("A5", "Gestaltung, Produktion und Montage aus einer Hand. Einsatzgebiet"),
    ("A6", "über eigene Teams vor Ort (ohne Niederlassung)"),
    ("A7", "mit eigenem Team auch in"),
    ("A8", "Mit eigenem Team auch in"),
    ("A9", "Teams in Berlin, NRW und Hamburg – einheitliche Umsetzung"),
    ("A10", "\"PrintShop\""),
    ("A11", "Gestaltung, Produktion und Montage aus einer Hand; Angebot"),
    ("A12", "✦ Studio in Berlin-Wedding · Montage in Berlin, Brandenburg, NRW &amp; Hamburg"),
    ("B1", "<h1>Ein Team.<em>Alle Gewerke.</em>Eine Nummer.</h1>"),
    ("B2", "Über uns – Ein Team, alle Gewerke | Masar Werbeagentur"),
    ("B3", "Gestalter, Handwerker und Entwickler in einem Team in Berlin-Wedding: Werbetechnik, Druck, Design, Web und KI – ein Ansprechpartner für alles."),
    ("B4", "Ein Team aus Gestaltern, Handwerkern und Entwicklern in Berlin-Wedding:"),
    ("B5", "Gestalter, Handwerker und Entwickler in einem Team. Wir entwerfen Ihre Marke, bauen sie an die Fassade, kleben sie auf den Transporter, bringen sie auf den Bildschirm über der Theke und ins Netz – und Sie sprechen dabei mit derselben Person."),
    ("B6", "Heute sind wir ein Team aus Gestaltern, Handwerkern und Entwicklern in Berlin-Wedding."),
    ("B8", "Wer bei uns unterschreibt, bekommt die Anlage von uns – geplant, genehmigt, gebaut, montiert und abgenommen."),
    ("B9", "Entwurf, Druckdaten und Montage machen wir selbst; Druck, Zuschnitt und Schilder fertigt unsere Partnerwerkstatt in Berlin."),
    ("B10", "Wir gestalten im eigenen Studio, lassen Druck, Plott, Schilder und Folienarbeiten in unserer Partnerwerkstatt fertigen und montieren vor Ort."),
    ("B11", "Folienschnitt und Zuschnitt direkt im Anschluss an den Druck – in derselben Werkstatt."),
    ("B12", "Beschriftungen, Folien und Schilder bringt unser eigenes Team an. Beleuchtete Anlagen werden von unseren Fachbetrieben gesetzt und angeschlossen."),
    ("B13", "Aufmaß und Montage übernehmen wir vor Ort"),
    ("B14", "über Teams vor Ort"),
    ("B15", "<meta property=\"og:image:alt\" content=\"Ein Team, alle Gewerke – Masar Werbeagentur\">"),
    ("C1", "Ihr Design, unser Handwerk – alles aus einer Hand."),
    ("C2", "Ein Werbetechniker <em>im Kiez</em>"),
    ("C3", "Vom Werbetechniker aus Berlin."),
    ("C4", "Masar Werbeagentur ist ein unabhängiger Messebauer und Werbetechnik-Betrieb aus Berlin-Wedding. Wir bauen Stände für Aussteller;"),
    ("C5", "Masar Werbeagentur ist ein unabhängiger Messebauer aus Berlin und kein offizieller Partner"),
    ("C6", "Unser Team baut den Stand in den Aufbauzeiten der Messe auf, prüft Grafik und Licht und baut nach dem letzten Messetag wieder ab."),
    ("C7", "Nach dem letzten Messetag bauen wir den Stand ab."),
    ("C8", "Wir bauen auch für andere Messen und Events in Berlin und Brandenburg."),
    ("C9", "übernehmen Auf- und Abbau"),
    ("C10", "Nach Ihrer Freigabe fertigen wir Wände, Theke, Einbauten und Grafik und bereiten alles für Transport und Aufbau vor."),
    ("C11", "Wir bauen Werbetechnik selbst – deshalb sehen wir jeden Monat, woran es später hängt."),
    ("C12", "Wir gestalten nicht nur, wir produzieren auch:"),
    ("C13", "Wir drucken mit professionellen Großformat-Druckern bis 1.440 dpi."),
    ("C14", "Fachgerechte Installation und Inbetriebnahme durch unser Team."),
    ("C15", "Montage durch unser Team</li>"),
    ("C16", "Erfahrene Montageteams"),
    ("C17", "Professionelle Montage durch geschulte Techniker – sicher, schnell und sauber."),
    ("C18", "Design, Produktion, Genehmigung und professionelle Montage durch erfahrene Monteure. Sie müssen sich um nichts kümmern – wir liefern und montieren Ihre Außenwerbung an Ihrem Berliner Standort."),
    ("C19", "Montage durch Profis"),
    ("C20", "Für Aussteller aus Berlin bedeutet ein Messebauer in der Stadt kurze Wege"),
    ("C21", "Unser Team baut den Stand auf der Messe auf, prüft Grafik und Licht und baut nach dem letzten Messetag wieder ab"),
    ("D1", "Burger Eat: Leuchtkasten mit Speisekarte – von uns gestaltet, gedruckt und montiert"),
    ("D2", "Für Burger Eat haben wir die Speisekarte gestaltet und als zwei Leuchtkästen am Eingang montiert, dazu einen runden Leuchtausleger an der Fassade und laminierte Karten im Format A3."),
    ("D3", "Leuchtkästen, Leuchtbuchstaben und Ausleger – produziert und montiert."),
    ("D4", "'Aus der Werkstatt', 'So entstehen die Arbeiten – bevor sie an die Fassade kommen.'"),
    ("D6", "vor der Montage in der Werkstatt aufgebaut und geprüft."),
    ("D7", "Leuchtbuchstaben in der Werkstatt, Folie auf dem Transporter"),
    ("D8", "Physiotherapiepraxis in Berlin: unser Team bei der Montage"),
    ("D9", "Wir fertigen beleuchtete Hausnummern"),
    ("D10", "Wir fertigen erst nach Bescheid,"),
    ("D11", "Beispiele für Schilder und Fassadenbeschriftungen, die wir gefertigt und montiert haben."),
    ("E1", "B_MONT = 'Montage durch unser Team in Berlin'"),
    ("E3", "Wir liefern nicht nur – wir montieren."),
    ("E4", "Ja. Wir montieren Ihr Schild in ganz Berlin"),
    ("E5", "Wir fertigen unbeleuchtete Schilder nach Maß – zugeschnitten, bedruckt oder graviert, gebohrt und montiert."),
    ("E6", "Unser Team kommt direkt zu Ihnen und bringt die Folie professionell auf – sauber und schnell."),
    ("E7", "Blasen- und faltenfreie Verklebung durch erfahrene Monteure"),
    ("E8", "Blasen- und faltenfreie Verklebung durch unser Montageteam"),
    ("E9", "Wir gestalten, produzieren und montieren die Beschriftung für Fahrerhaus, Kofferaufbau und Plane. Die Montage machen wir bei Ihnen vor Ort in Berlin und Umgebung."),
    ("E10", "Wir produzieren Folie oder Plane und montieren am vereinbarten Tag bei Ihnen."),
    ("E11", "Ja. Wir montieren bei Ihnen vor Ort in Berlin und Umgebung."),
    ("E12", "Ja, in Berlin montieren wir auf Wunsch – an Zaun, Gerüst, Geländer oder Fassade."),
    ("E13", "Nach Freigabe drucken wir; auf Wunsch hängen wir das Banner bei Ihnen auf."),
    ("E14", "Nach Freigabe fertigen und montieren wir – bei Bedarf mit Genehmigung."),
    ("E15", "Wir liefern und montieren direkt vor Ort – in "),
    ("E16", "Wir gestalten, produzieren und stimmen den Montagetermin mit Ihnen ab."),
    ("E17", "Wir prüfen Ihren Standort, gestalten passend zu den örtlichen Regeln und montieren vor Ort."),
    ("E18", "Nach Ihrer Freigabe produzieren wir."),
    ("E19", "Nach Ihrer Freigabe produzieren wir Schild, Folien und Drucksachen."),
    ("E20", "Nach Ihrer Freigabe produzieren wir – rechtzeitig"),
    ("F1", "Team vor Ort in NRW"),
    ("F2", "Team vor Ort in Hamburg"),
    ("F5", "Ihren verbindlichen Festpreis inklusive Montage durch unser Team in NRW"),
    ("F6", "Festpreis-Angebot</strong> inklusive Montage durch unser Team in NRW"),
    ("F7", "auf Wunsch mit Montage durch unser Team in NRW."),
    ("F8", "Alles aus einer Hand – Gestaltung, Produktion und Montage durch unser Team in NRW."),
    ("F9", "Wir fertigen das Schild, unser Team in NRW montiert es am vereinbarten Termin."),
    ("F10", "Unser Team in NRW bringt sie bei Ihnen an"),
    ("F11", "Unser Team in NRW bringt die Schilder bei Ihnen an"),
    ("F12", "unser Team in NRW klebt sie"),
    ("F13", "Wir gestalten und produzieren Folien für Logo, Öffnungszeiten, Sichtschutz und große Motive"),
    ("F14", "Unser Team in NRW montiert bei Ihnen vor Ort"),
    ("F15", "Unser Team montiert bei Ihnen in "),
    ("F16", "Während der Montage: Unser Team verklebt die Folie vor Ort."),
    ("F17", "Unser Team reinigt das Glas und verklebt die Folie blasenfrei"),
    ("F18", "Unser Team reinigt die Scheiben und verklebt die Folie sauber und blasenfrei."),
    ("F49", "Wir gestalten und produzieren die Beschriftung für Fahrerhaus, Kofferaufbau und Plane, unser Team in NRW montiert sie bei Ihnen vor Ort."),
    ("F19", "unser Team in NRW montiert sie bei Ihnen"),
    ("F20", "Unser Team in NRW montiert Sonnenschutz-, Sichtschutz- und Sicherheitsfolie"),
    ("F21", "Unser Team in NRW montiert Fensterfolien in ganz"),
    ("F22", "Vor der Produktion misst unser Team in NRW vor Ort nach."),
    ("F23", "Unser Team in NRW misst vor Ort nach."),
    ("F24", "Unser Team in NRW kommt zum Aufmaß zu Ihnen, die Montage übernimmt ein eingetragener Partnerbetrieb"),
    ("F25", "unser Team in NRW misst bei Ihnen auf, Bau, Montage und Anschluss übernehmen eingetragene Partnerbetriebe."),
    ("F26", "Unser Team in NRW misst bei Ihnen auf, die Montage übernimmt ein eingetragener Partnerbetrieb."),
    ("F27", "Unser Team in NRW ist vor Ort:"),
    ("F28", "ist zusätzlich unser Team in NRW vor Ort."),
    ("F29", "Für Werbetechnik ist unser Team in NRW bei Ihnen vor Ort."),
    ("F30", "Unser Team in NRW misst bei Ihnen auf und montiert – gefertigt wird in unserer Partnerwerkstatt."),
    ("F31", "Unser Team in Hamburg misst bei Ihnen auf und montiert – gefertigt wird in unserer Partnerwerkstatt."),
    ("F32", "mit einem Team, das in NRW unterwegs ist."),
    ("F33", "mit einem Team, das in Hamburg unterwegs ist."),
    ("F34", "Team vor Ort statt Versand"),
    ("F35", "Aufmaß, Montage und Beschriftung übernimmt unser Team in NRW."),
    ("F36", "Aufmaß, Montage und Beschriftung übernimmt unser Team in Hamburg."),
    ("F37", "Aufmaß, Montage und Beschriftung vor Ort übernimmt unser Team in NRW."),
    ("F38", "Aufmaß, Montage und Beschriftung vor Ort übernimmt unser Team in Hamburg."),
    ("F39", "Aufmaß und Montage übernimmt unser Team in NRW –"),
    ("F40", "Aufmaß und Montage übernimmt unser Team in Hamburg –"),
    ("F41", "In NRW arbeitet ein eigenes Team für uns, das Aufmaß, Montage und Beschriftung vor Ort übernimmt."),
    ("F42", "In Hamburg arbeitet ein eigenes Team für uns, das Aufmaß, Montage und Beschriftung vor Ort übernimmt."),
    ("F43", "In NRW arbeitet ein eigenes Team für uns – für Aufmaß, Montage und Beschriftung kommen wir zu Ihnen nach "),
    ("F44", "Zum Aufmaß und zur Montage kommt unser Team zu Ihnen."),
    ("F46", "Unser Team in NRW misst in Düsseldorf auf, produziert und montiert"),
    ("F47", "Unser Montageteam in NRW ist auch in"),
    ("F48", "Unser Team ist in allen sieben Bezirken im Einsatz:"),
    ("F50", "Unser Team in NRW montiert am vereinbarten Tag auf Ihrem Hof oder in Ihrer Halle."),
    ("F51", "Unser Team in NRW kommt für die Montage zu Ihnen."),
    ("F53", "Montage bei Ihnen:</strong> Wir kommen zu Ihnen."),
    ("F54", "Ihren Festpreis inklusive Lieferung oder Montage durch unser Team in NRW"),
    ("F55", "Wir gestalten und drucken, unser Team in NRW hängt das Banner auf Wunsch bei Ihnen auf."),
    ("F56", "Unser Team in NRW montiert vor Ort."),
    ("F57", "Unser Team in NRW montiert auf Wunsch vor Ort."),
    ("F58", "Unser Team in NRW kommt zu Ihnen"),
    ("F59", "Ja, unser Team in NRW übernimmt Aufmaß und Montage."),
    ("F60", "team = {'nrw': 'unser Team in NRW', 'hamburg': 'unser Team in Hamburg', 'berlin': 'unser Team aus Berlin'}"),
    ("F61", "in Berlin und mit unserem Team in NRW und Hamburg"),
    ("F62", "Montage in Berlin und mit unserem Team in NRW"),
    ("F63", "beschriftet Ihr neues Fahrzeug – in Berlin und mit unserem Team in NRW."),
    ("F64", "Aufmaß und Montage macht unser Team vor Ort'"),
    ("F65", "In NRW arbeitet ein eigenes Montageteam vor Ort, deshalb liegen die Startpreise dort leicht über Berlin"),
    ("F66", "In NRW arbeitet ein eigenes Montageteam vor Ort, deshalb liegen unsere Preise dort leicht über Berlin"),
    ("F67", "In Nordrhein-Westfalen arbeitet ein eigenes Montageteam für uns, das Aufmaß, Montage und Beschriftung vor Ort übernimmt."),
    ("F68", "für Werbetechnik, Druck und Design in Nordrhein-Westfalen gibt es ein eigenes Montageteam – ohne Niederlassung."),
    ("F69", "Montageteam, keine Filiale"),
    ("F70", "<em>– mit eigenem Montageteam</em>"),
    ("F71", "<em>– mit eigenem Team vor Ort</em>"),
    ("F72", "Keine Niederlassung, aber ein Team vor Ort."),
    ("F73", "Montageteam NRW"),
    ("F74", "(Montageteam)"),
    ("F75", "eigenes Montageteam vor Ort (Aufmaß, Montage, Beschriftung), keine Niederlassung"),
    ("F76", "alle sieben Bezirke – eigenes Team vor Ort, keine Niederlassung"),
    ("F77", "Ja, mit einem eigenen Montageteam in Nordrhein-Westfalen."),
    ("F78", "Ja, mit einem eigenen Team vor Ort:"),
    ("F79", "Der Sitz ist Berlin-Wedding; vor Ort arbeiten eigene Teams."),
    ("F80", "(Montageteam, keine Niederlassung)"),
    ("F81", "(Team vor Ort, keine Niederlassung)"),
    ("F82", "mit Team vor Ort"),
    ("F83", "mit eigenem Team vor Ort"),
    ("F84", "Ja – im Berliner Umland und in Brandenburg sowie mit eigenem Team in NRW."),
    ("F45R", "REGEX: Unser Team in NRW kommt in (\\w+) zu Ihnen, misst auf und montiert"),
    ("F85", "Wir gestalten und fertigen Schilder"),
    ("F86", "übernimmt das unser Team in NRW ebenfalls."),
    ("F87", "Unser Team in NRW kommt für Aufmaß und Montage zu Ihnen."),
    ("F88", "Aufmaß und Montage durch unser Team vor Ort."),
    ("F89", "unser Team montiert auf Ihrem Hof in NRW"),
    ("F90", "Aufmaß und Montage übernimmt unser Team in NRW."),
    ("G1", "Wir haben eigene Teams in Berlin, in NRW und in Hamburg."),
    ("G2", "Eigene Teams in Berlin, NRW und Hamburg:"),
    ("G3", "Montage durch eigene Teams in Berlin, NRW und Hamburg"),
    ("G4", "Montage durch unsere Teams in Berlin, NRW und Hamburg"),
    ("G5", "In NRW und Hamburg arbeiten eigene Teams vor Ort – ohne eigene Filiale, aber mit Montage bei Ihnen."),
    ("G6", "Teams in NRW &amp; Hamburg"),
    ("G7", "Unser Team reinigt die Klebeflächen, klebt die Fläche von innen und setzt Logo und Schrift von außen"),
    ("G8", "In Berlin sitzen wir selbst, in Hamburg und in NRW arbeiten eigene Teams vor Ort."),
    ("G9", "Montage und Entfernung durch Teams in Berlin, Hamburg und NRW"),
    ("G10", "Wir bekleben Ihre Schaufenster vor der Eröffnung vollflächig, setzen Logo und Schriftzug darauf und nehmen alles wieder ab, wenn der Laden öffnet"),
    ("G11", "install on site and remove the film again after the opening"),
    ("G12", "Our teams install in Berlin, Hamburg and North Rhine-Westphalia."),
    ("G13", "Wo wir montieren"),
    ("G14", "montieren wir sie nach Ihrer Schablone oder Ihrem Vektor-Logo exakt an der vorgegebenen Höhe und mittig auf jeder Scheibe."),
    ("H1", "Masar Werbeagentur plant, gestaltet und koordiniert Ihr Projekt. Arbeiten, für die eine Eintragung in die Handwerksrolle oder eine Elektrofachkraft nötig ist – etwa Bau und Montage beleuchteter Werbeanlagen und elektrische Anschlüsse –, führen eingetragene Partnerbetriebe in unserem Auftrag aus."),
    ("H2", "<strong>Wer was ausführt:</strong> Wir planen, gestalten und koordinieren Ihr Projekt. Arbeiten, für die eine Eintragung in die "),
    ("N1", "Ja. Wir bekleben Fenster in Wohnungen und Häusern genauso wie in Büros, Praxen und Läden"),
    ("N2", "Von innen kleben wir das ganze Jahr über"),
    ("N3", "Von innen kleben wir das ganze Jahr."),
    ("N4", "Breite Scheiben kleben wir deshalb in Bahnen mit feinen, geraden Stößen, die wir symmetrisch setzen."),
    ("N5", "produzieren wir Druck und Folienbeschriftung noch am selben Tag – mit unserer Partnerwerkstatt in Berlin."),
    ("N6", "Druck und Folienbeschriftung</a> produzieren wir im Express"),
    ("N7", "Ja. Druck und Folienbeschriftung produzieren wir im Express"),
    ("N8", "Im Express produzieren wir gegen Aufpreis noch am selben Tag"),
    ("N9", "Beide produzieren wir in Berlin."),
    ("N10", "Nach Druckfreigabe produzieren wir Ihr Material in 48 Stunden"),
    ("N11", "Auf Wunsch fertigen wir die Wand auch mit Ausschnitt"),
    ("N12", "Ja. Wir produzieren Flucht- und Rettungswegschilder"),
    ("N13", "Objektschilder produzieren wir auf Vorrat"),
    ("N14", "geplant, gebaut und auf der Messe aufgebaut"),
    ("N15", "wir bedrucken Folien für jeden Einsatzbereich"),
    ("N16", "Wir bedrucken Firmenkleidung mit Flex oder DTF"),
    ("N17", "Wir bedrucken die Textilien in unserer Partnerwerkstatt"),
    # Review 14.12.2026: eigene Einsätze vor Ort, unbelegte Häufigkeiten, Dresden ohne „betreut aus Berlin“, Messebau außerhalb Berlins
    ("R1", "für einen Aufmaßtermin und die Montage kommen wir zu Ihnen"),
    ("R2", "Wir kommen raus, messen vor Ort auf und bringen alles an einem Anfahrtstag zusammen."),
    ("R3", "und wir sind regelmäßig im Berliner Umland, in Potsdam, in Brandenburg und in Dresden unterwegs."),
    ("R4", "Für Aufmaß und Montage fahren wir zu Ihnen"),
    ("R5", "In Berlin selbst sind wir ohnehin täglich unterwegs"),
    ("R6", "deshalb sehen wir uns die Fläche vorher an, statt nach Fotos zu kalkulieren."),
    ("R7", "Ja, wir arbeiten auch in Dresden und auf der Strecke dorthin."),
    ("R8", "Wo wir <em>regelmäßig unterwegs</em> sind"),
    ("R9", "Ungewöhnlich ist, dass es dieselben Leute sind"),
    ("R10", "von uns geplant, genehmigt und abgenommen"),
    ("R11", "Bei Fassaden und Werbeanlagen sehen wir uns den Standort vorher an, statt nach Fotos zu kalkulieren."),
    ("R12", "entworfen von einem Team, das alle Teile kennt"),
    ("R13", "übernimmt unser Team die Druckdatenaufbereitung"),
    ("R14", "aufgebaut in der Werkstatt unseres Partnerbetriebs"),
    ("R15", "vor der Montage in der Werkstatt unseres Partnerbetriebs aufgebaut und geprüft."),
    ("R16", "in Brandenburg und in Dresden – und mit Partnerbetrieben vor Ort auch in"),
    ("R17", "<h3>Berlin &amp; Brandenburg</h3><p>Studio in Berlin-Wedding, Beratung auch vor Ort."),
    ("R18", "liegen 24 Arbeiten aus Berlin"),
    ("R19", "Messebau bieten wir für Messen und Events in Berlin und Brandenburg an."),
    ("R20", "Wir planen Stände auch für andere Messen und Events in Berlin und Brandenburg."),
    ("R21", "– für Messen in Berlin und Brandenburg."),
    ("R22", "Messebau für Messen in <em>Berlin und Brandenburg</em>"),
    ("R23", "Außerdem arbeiten wir in Potsdam, im Berliner Umland, in Brandenburg und in Dresden."),
]

# 2. Muster (Name, Regex). Vor dem Treffer darf eine Verneinung stehen (VERNEINT), dann ist es erlaubt.
MUSTER = [
    ('eigene Teams', r'\beigene[snm]?\s+(?:Montage-?)?[Tt]eams?\b'),
    ('Montageteam', r'Montage-?[Tt]eams?\b'),
    ('unser Team vor Ort / in NRW/Hamburg', r'\b[Uu]nser(?:e|em)?\s+Team\s+(?:in\s+(?:NRW|Hamburg|Nordrhein-Westfalen)|vor\s+Ort|montiert|klebt|bringt)\b'),
    ('Montage durch unser Team', r'\bdurch\s+unser(?:e|em)?\s+(?:eigenes\s+)?Team\b'),
    ('Team vor Ort', r'\bTeams?\s+vor\s+Ort\b'),
    ('eigene Werkstatt/Produktion', r'\b(?:eigene[nrsm]?|hauseigene[nrsm]?)\s+(?:Werkstatt|Produktion|Fertigung|Druckerei|Monteure|Montageabteilung)\b'),
    ('Selbstbezeichnung Handwerk/Hersteller', r'\b(?:[Ww]ir\s+sind|Masar(?:\s+Werbeagentur)?\s+ist|als)\s+(?:ein(?:e|en)?\s+)?(?:[\w-]+\s+)?'
                                              r'(?:Handwerksbetrieb|Meisterbetrieb|Innungsbetrieb|Fachbetrieb|Elektrofachbetrieb|Druckerei|Hersteller|Werbetechnik-Betrieb|Werbetechniker)\b'),
    ('Ihr Werbetechniker', r'\b(?:Ihr(?:e|en)?|euer)\s+Werbetechniker\b'),
    ('wir montieren / fertigen', r'\b[Ww]ir\s+(?:montieren|fertigen)\b|\b(?:montieren|fertigen)\s+wir\b'),
    ('unsere Werkstatt / Monteure', r'\bunsere[nr]?\s+(?:Werkstatt|Monteure)\b|\bin\s+unserer\s+Werkstatt\b'),
    ('alle Gewerke', r'\balle[n]?\s+Gewerke\b'),
    ('Schema-Typ PrintShop', r'"PrintShop"'),
    ('Filiale außerhalb Berlins', r'\b(?:unsere[rn]?|eine[rn]?\s+eigene[nr]?)\s+(?:Filiale|Niederlassung|Zweigstelle)\s+in\s+(?!Berlin)'),
]
VERNEINT = re.compile(r'\b(?:kein|keine|keinen|keiner|ohne|nicht|weder|statt)\b[^.!?;]{0,25}$', re.I)

# Erlaubte Fundstellen (Datei-Regex, Kontext-Regex, Grund)
ERLAUBT = [
    (r'.*', r'Wir sind eine Werbeagentur und kein Handwerksbetrieb', 'Offenlegung (partner_hinweis.py)'),
    (r'.*', r'ist eine Werbeagentur und kein Handwerksbetrieb', 'Offenlegung (Impressum/llms.txt)'),
]
# Bewusst offen beim Inhaber (Hinweis): (Datei-Regex, Text, Befund)
OFFEN = [
    (r'^(ueber-uns\.html|llms-full\.txt)$', 'Irgendwann die Leiter, weil montiert werden musste.', 'B7 Gründergeschichte – Inhaber entscheidet'),
]


def erlaubt(datei, s, m):
    """Erlaubt, wenn der Treffer innerhalb einer erlaubten Wendung liegt (nicht nur in der Nähe)."""
    a, e = max(0, m.start() - 120), m.end() + 120
    for d, k, _ in ERLAUBT:
        if not re.search(d, datei): continue
        for mm in re.finditer(k, s[a:e]):
            if a + mm.start() <= m.start() and a + mm.end() >= m.end(): return True
    return False


def main():
    a = G.args()
    B = G.Bericht('aussagen_check')
    muster = [(n, re.compile(p)) for n, p in MUSTER]
    for pfad in G.html_seiten() + G.skripte() + G.ki_dateien():
        r = G.rel(pfad); s = G.lies(pfad)
        for bef, text in ALT:
            i = s.find(text)
            while i >= 0:
                B.fehler(f'{r}:{G.zeile(s, i)}', f'alte Formulierung ({bef}): „{text[:90]}“')
                i = s.find(text, i + 1)
        for dm, text, grund in OFFEN:
            if re.search(dm, r) and text in s: B.hinweis(f'{r}:{G.zeile(s, s.find(text))}', f'{grund}: „{text}“')
        for name, rx in muster:
            for m in rx.finditer(s):
                vor = G.klartext(s[max(0, m.start() - 80):m.start()])
                if VERNEINT.search(vor): continue
                if erlaubt(r, s, m): continue
                kontext = G.klartext(s[max(0, m.start() - 80):m.end() + 60]).strip()
                B.fehler(f'{r}:{G.zeile(s, m.start())}', f'{name}: …{kontext[-150:]}')
    return B.ausgeben(a['kurz'])


if __name__ == '__main__':
    sys.exit(main())
