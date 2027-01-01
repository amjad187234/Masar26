# Masar Werbeagentur – Projektgedächtnis

Website masar-werbeagentur.de: statisches HTML + PHP, Hosting Hostinger.
**Dieses Repository ist seit 01.01.2027 privat** (vorher öffentlich; der Inhaber hat die Sichtbarkeit auf GitHub selbst umgestellt). Die Regel bleibt trotzdem: keine Kundendaten, Angebote mit Namen, Stempel,
Unterschriften, Passwörter oder Tokens committen. `kontakt-config.php` liegt nur auf dem Server.

## Arbeitsweise

- Mit dem Inhaber Arabisch (levantinisch) schreiben; Website-Texte und Kundennachrichten auf Deutsch.
- Kundennachrichten immer als kopierbaren Codeblock (```) ausgeben, ohne Markdown-Formatierung im Text (Inhaber, 03.11.2026).
- Ton der Kundennachrichten (Inhaber, 08.12.2026: „sei mit den Kunden etwas gefühlvoller“): warm und persönlich schreiben – echte Freude, Dank und Anteilnahme zeigen („wir freuen uns sehr“, „das hat uns wirklich gefreut“, „vielen herzlichen Dank“), bei Verspätung oder Fehler ehrlich und herzlich entschuldigen. Weiter kurz und einfach bleiben, nichts erfinden, nicht übertreiben; Angebote, Rechnungen und Website-Texte bleiben sachlich.
- Rechnungen und Angebote (Inhaber, 26.11.2026): In der Grußformel steht „Amjad Alblili“ immer in einer eigenen Zeile unter „Masar Werbeagentur“, nie in derselben Zeile.
- „محاكاة“ / Vorschau für Kunden (Inhaber, 08.12.2026: „immer so“): ein Entwurfsblatt auf einer Seite, quer, heller grauer Grund – Überschrift „<Kunde> · Entwurf nach Ihrer Vorlage“, darunter kurze Zeile zur Ausführung, dann jedes Teil einzeln (nummeriert, mit dunklem Rahmen) und mit Maß (Breite unten, Höhe rechts), Fußzeile mit Hinweisen und „Masar Werbeagentur · Entwurf <Datum>“. Keine mehrseitige Präsentation, keine Fassaden-Montage, solange er nichts anderes sagt. Fehlende Maße als „Maß nach Aufmaß“ kennzeichnen, nicht schätzen.
- Entwicklung auf dem zugewiesenen `claude/…`-Branch, danach zusätzlich nach `main` pushen
  (`git push -u origin <branch> && git push origin HEAD:main`). Der Inhaber klickt in Hostinger
  selbst auf „Bereitstellen“.
  Ausnahme (MASAR 2027, 14.12.2026, Freigabe Deployment offen): Die Umstellung „MASAR 2027“ liegt auf dem Branch
  `claude/masar-2027-transformation` (Worktree `.claude/worktrees/masar-2027`, Basis `5991493` = `main` vom 14.12.2026) und wird
  **nicht nach `main` gepusht, bevor der Inhaber sie freigegeben hat**. Interne Berichte dazu (Changelogs, QA, Rechtsentwürfe) liegen
  in `intern/masar-2027/` (per `.gitignore` nicht im Repository).
- Kein Force-Push, kein Umschreiben der Historie.
- Größere Änderungen an URLs, Navigation oder noindex nur nach Freigabe.
- **Vollmacht für die Website (Inhaber, 10.11.2026):** Preise, neue Seiten/Ratgeber, Rechts- und Leistungstexte darf Claude selbst entscheiden und umsetzen („entscheide du, du hast alle meine Infos“). Grenzen bleiben: nichts erfinden (Zahlen, Bewertungen, Referenzen, Fähigkeiten), Rechtliches mit Quelle prüfen, nur Leistungen nennen, die hier dokumentiert sind; jede Preis-/Leistungsentscheidung im Bericht nennen und hier festhalten. **Kundendateien, Kundenkartei, Belege (Drive, `tools/angebot/privat`, Anfragen-Datenbank) nie anfassen.**
- Nie Zahlen, Fähigkeiten, Bewertungen, Referenzen oder Rechtsaussagen erfinden; Rechtliches mit Quellen prüfen.
- Keine Bank-Zugangsdaten annehmen.
- Bei neuen Seiten immer Bilder einsetzen (auch mobil sichtbar, `<style id="hero-mobile">`) und auf
  einfache Bedienung achten.

## Unternehmen und Leistungsgebiet

- Ein Standort: Bristolstraße 19E, 13349 Berlin · Tel./WhatsApp 0178 514 3918 · info@masar-werbeagentur.de
- Positionierung (MASAR 2027, 14.12.2026, Freigabe Deployment offen; freigegebene Texte, wörtlich verwenden):
  Positionierung „MASAR – Full-Service-Werbeagentur für Design, Werbeprojekte und professionelle Projektkoordination.“
  Headline „Ein Ansprechpartner. Von der Idee bis zur fertigen Werbelösung.“ (H1 der Startseite nach dem Vorspann „Werbeagentur Berlin“
  und H1 von `ueber-uns.html`). Beschreibung „Masar Werbeagentur begleitet Unternehmen von der ersten Idee bis zur fertigen Werbelösung.
  Wir übernehmen Beratung, Gestaltung, Planung und Projektkoordination. Die Fertigung und Montage erfolgen durch qualifizierte
  Partnerbetriebe.“ Masar ist **kein Handwerksbetrieb, Meisterbetrieb oder Hersteller**: keine eigene Werkstatt, keine Maschinen, keine
  eigenen Montageteams, keine Mitarbeiter vor Ort in NRW/Hamburg, keine Filialen oder Adressen außerhalb Berlins. Eigene Leistungen:
  Beratung, Gestaltung/Design, Planung, Projektmanagement, Beschaffung, Koordination von Fertigung und Montage, dazu Logo, Webdesign,
  Social Media, KI-Assistenten (Foto/Video nur Berlin). Ist nicht belegt, wer ausgeführt hat, neutral im Passiv formulieren („umgesetzt“).
  Prüfer: `tools/checks/aussagen_check.py`.
- NRW: Partnerbetriebe vor Ort (laut Auftrag MASAR 2027; Bestätigung des Inhabers offen), **keine Adresse/Filiale in NRW** behaupten. NRW-Seiten zeigen in
  Navigation/Mobilmenü WhatsApp/E-Mail statt Telefon.
- WhatsApp: **seit 23.11.2026 überall die Firmennummer 0178 514 3918** (Inhaber: „setz meine Nummer“) – auch auf allen NRW-Seiten, im Assistenten, in der Terminbuchung, im Konfigurator und im Genehmigungs-Check. Die Nummer des NRW-Teams (0178 2410682, vom 28.10. bis 23.11.2026 auf den NRW-Seiten) steht nicht mehr auf der Website; `tools/seo/nrw_whatsapp.py` entfernt sie, falls ein Generator sie wieder einsetzt. Grund: Der Inhaber sah die WhatsApp-Anfragen aus NRW nicht.
- In NRW alles außer Foto/Video und Messebau (bis 14.12.2026 hieß es „NRW-Team“; seit MASAR 2027 über Partnerbetriebe vor Ort, Bestätigung des Inhabers offen). Messebau und Express nur Berlin.
  Foto, Video und Content Day nur in Berlin (Geschäftsleitung, 15.12.2026). Die frühere Ausnahme Essen (Marketing-Kraft, vom Inhaber am 17.10.2026 genannt) gilt nicht mehr und wird nirgends genannt.
- Hamburg (seit 23.10.2026, vom Inhaber bestätigt): Partnerbetriebe vor Ort (laut Auftrag MASAR 2027; Bestätigung des Inhabers offen; bis 14.12.2026 stand hier „eigenes Team vor Ort“), **keine Adresse/Filiale**; Leistungen und Preise wie NRW
  (ohne Foto/Video, Messebau, Express). Seite `werbeagentur-hamburg.html` (Generator `tools/folien/hamburg_page.py`),
  Assistent `data-region="hamburg"`, Termin `?region=hamburg`, Region „Hamburg“ in den Anfragen. Genehmigung: bis 1 m²
  genehmigungsfrei nach Anlage 2 HBauO, sonst meist Baugenehmigung; zuständig ist das Bezirksamt.
  MASAR 2027 (14.12.2026, Freigabe Deployment offen): Projekt Oscar Jacobson mit Video direkt nach dem Seitenkopf, Schwerpunkte mit Ankern
  (`#schaufenster`, `#filialisten`, `#leuchtreklame`, `#fahrzeuge`, `#werbemontage`, `#folienentfernung`), Tabelle „Preise in Hamburg“ aus
  `tools/preise/preisliste.json` (Hamburg = NRW), Partnerkasten vor dem Kontaktbereich; Titel/Beschreibung in `tools/seo/snippets.py`.
  Der Generator bricht ab, wenn ein NRW-Quelltext fehlt – `werbeagentur-nrw.html` und `hamburg_page.py` zusammen ändern.
- Keine Laternenwerbung anbieten.
- Genehmigung Werbeanlagen NRW: verfahrensfrei bis 1 m² (§ 62 Abs. 1 Nr. 12 BauO NRW, Flächen nebeneinander zusammengerechnet). Essen: Reklameaufsicht, Lindenallee 10, 45127 Essen, Tel. 0201 88-61114; Gestaltungssatzung Innenstadt in Aufstellung (seit 2025).
- Zahlung: Überweisung.
- Angebote (Inhaber, 27.10.2026): Anzahlung **immer 60 %**. Lieferzeit **3 Wochen nach Freigabe und Anzahlung nur bei Schildern/Leuchtreklame (Firmenschilder)** – bei Folien, Druck usw. keine 3 Wochen nennen (Inhaber, 04.11.2026).
- Sprachen der Beratung: Deutsch, Englisch, Arabisch, Türkisch (Türkisch vom Inhaber am 15.10.2026 bestätigt).
- Recht/Arbeitsweise (Inhaber, 05.11.2026): **keine eigene Werkstatt** behaupten – Masar hat ein Studio in Berlin-Wedding, gefertigt
  (Druck, Plott, Schilder, Folien) wird in einer **Partnerwerkstatt** (`tools/seo/partnerwerkstatt.py`); beleuchtete Anlagen bauen und
  montieren eingetragene Partnerbetriebe. Offenlegung auf der Website: `tools/seo/partner_hinweis.py` (MASAR 2027, 14.12.2026: `VERSION = 2`,
  Marker `<!-- partner-hinweis v2 -->`; vorhandene Footer-Zeilen und Kästen werden bei jedem Lauf durch die aktuelle Fassung ersetzt;
  der Kasten steht vor dem Kontaktbereich `<section|div id="kontakt">`). Kunden: **B2B und Privatkunden** (AGB § 1, Widerrufsbelehrung § 8). Zahlung **60 % Anzahlung,
  40 % nach Lieferung/Montage** (7 Tage). **Keine Garantien** – nur gesetzliche Gewährleistung **2 Jahre** (AGB § 11). Inhaber hat
  Ausbildung als Mediengestalter (Abschluss vorhanden).

## Preise (netto, „ab“) – nur mit Freigabe ändern

Seit 05.11.2026 (Privatkunden, PAngV) steht neben jedem Netto-Preis automatisch der Bruttopreis: `tools/seo/brutto.py` (in `build_all.py`).
Preise im Text immer als netto schreiben, das Skript ergänzt „(… € brutto)“. Keine Reichweiten-Zahlen wie „70.000 Blickkontakte“ (ohne Quelle entfernt).
Fremd- und Marktwerte (keine Masar-Preise) stehen in `<span data-preis="extern">…</span>` und bekommen keinen Bruttozusatz.

**Zentrale Preisquelle (MASAR 2027, 14.12.2026, Freigabe Deployment offen):** `tools/preise/preisliste.json` (Lesen/Prüfen mit
`tools/preise/preise.py`). Daraus entstehen der Abschnitt „## Preise“ in `llms.txt`, `preise.md` und der Leistungskatalog
(`hasOfferCatalog`) im JSON-LD der Startseite – `LISTENPREISE` in `entitaet.py` gibt es nicht mehr. Die Tabelle unten bleibt als Übersicht,
muss aber mit der Datei übereinstimmen (`tools/checks/preise_check.py` prüft das). Eine freigegebene Preisänderung also in
`preisliste.json` **und** hier eintragen, dann `build_all.py`. Brandenburg/Potsdam rechnen mit Berliner Preisen, Hamburg mit NRW-Preisen.

Leuchtbuchstaben (149/179 €) und Praxis-/Kanzleischild (290/339 €) seit 07.11.2026 nach Wettbewerbsvergleich gesenkt (Inhaber: „wie die Konkurrenz … mach das Passende“), Werkzeug `tools/seo/preise_2026_11.py` (einmalig), Berichte `docs/markt-2026-11/wettbewerb-*.md`.

Banner seit 03.11.2026 B2B-Preise (Inhaber: alte Preise ohne Gewinn); NRW-Werte im gleichen Abstand nach Marktrecherche. Werkzeug: `tools/seo/bannerpreise.py` (einmalig).

| Leistung | Berlin | NRW |
|---|---|---|
| Schilder | 45 € | 59 € |
| Tür-/Klingelschild | 69 € | 85 € |
| Firmenschild | 149 € | 179 € |
| Einzelbuchstaben | 119 € | 139 € |
| Acrylglasschild | 240 € | 289 € |
| Praxis-/Kanzleischild | 290 € | 339 € |
| Leuchtbuchstaben (je Buchstabe) | 149 € | 179 € |
| Schaufensterbeschriftung | 149 € | 179 € |
| Milchglas/Sichtschutz | 190 € | 229 € |
| Milchglas nach Maß | 240 € | 289 € |
| Aktionsfolie | 190 € | 229 € |
| Lochfolie (m²) | 45 € | 55 € |
| Fahrzeug-Teilbeschriftung | 290 € | 340 € |
| PVC-Banner (m²) | 29 € | 34 € |
| Mesh-Banner (m²) | 34 € | 39 € |
| Blockout-Banner (m²) | 42 € | 48 € |
| Banner-Mindestpreis | 79 € | 89 € |

Überall gleich: Logo ab 490 €, Social Media ab 490 €/Monat, LED-Neon innen ab 249 €.
Textildruck (Seite `textildruck-berlin.html`, Generator `tools/folien/textil_page.py`, 03.11.2026): nur Flex/Flock und DTF, **kein Stick**, Mindestbestellung 5 Stück;
T-Shirt ab 15 €, Polo ab 22 €, Hoodie ab 35 €, Stofftasche ab 8 €, eigene Textilien ab 7 €/Motiv (nach Marktrecherche); Berlin + Versand deutschlandweit.
Der Inhaber hat NRW-Preise und Preise neuer Produkte „nach Marktrecherche“ freigegeben – jede
solche Festlegung im Bericht nennen.

## Aufbau der Website

- Seiten-Generatoren, Vorschaubilder, Angebots-PDF: siehe `tools/README.md`.
- Anfrage-Assistent `assistent.js` (Leistung → Auswahl → Details → Zeit & Ort → Kontakt →
  Zusammenfassung; Versand per WhatsApp oder E-Mail). Attribute: `data-start`, `data-region="nrw"`,
  `data-ort`, Karten öffnen ihn mit `data-as-open`. Altes Formular bleibt in `<details class="as-classic">`.
  Einbau mit `tools/add_assistent.py`.
  MASAR 2027 (14.12.2026, Freigabe Deployment offen): Assistent v3 (`assistent.js?v=15`) mit drei Einstiegen – Schnell-Anfrage,
  Produkt konfigurieren, Großprojekt / mehrere Standorte. `data-start="schnell"`, `"produkt"`, `"grossprojekt"` (Alias `"projekt"`),
  weiter auch die alten Leistungs-Werte; von außen `data-as-open="grossprojekt"` bzw. `"schnell"` (oder wie bisher `"schild:0"`).
  `data-region="nrw"`/`"hamburg"` nur auf Regionsseiten (wählt die Region vor). Großprojekt-Regionen: Berlin, Brandenburg, NRW, Hamburg,
  sonst „andere Region (bitte angeben)“. **Kein Pflicht-Häkchen für den Datenschutz** mehr – stattdessen ein Hinweis
  „… zur Bearbeitung Ihrer Anfrage (Art. 6 Abs. 1 lit. b DSGVO)“ mit Link zur Datenschutzerklärung (auch in Terminbuchung und klassischen
  Formularen). **Telefon ODER E-Mail genügt** (Assistent, `kontakt.php`, klassische Formulare mit Hinweis „Telefon oder E-Mail – eines reicht.“,
  geprüft von `form-guard.js?v=4`). `kontakt-fehler.html` nennt den Grund aus `?grund=angaben|limit|technik`.
- Anfragen-System: `inc/anfragen.php` (SQLite `data/anfragen.sqlite`, Nummern `ANF-JJJJ-NNNN`,
  Löschung nach 6 Monaten), `kontakt.php`, `anfrage-log.php` (WhatsApp-Weg), Übersicht
  `/admin/anfragen.php`. Telegram-Hinweise **ohne personenbezogene Daten**.
  Einrichtung auf dem Server in `kontakt-config.php`: `admin_pass_hash`, `telegram_token`,
  `telegram_chat` (siehe `kontakt-config.sample.php`). Datenschutzerklärung Abschnitt 6 beschreibt das.
  Nummern seit MASAR 2027 mit 4 bis 7 Ziffern (`ANF-JJJJ-NNNN` … `NNNNNNN`, auch in `status.js` und `danke.html`).
- Sicherheit (MASAR 2027, 14.12.2026, Freigabe Deployment offen): `mail.php` ist ein Platzhalter, der immer „410 Gone“ antwortet
  (früher offenes Mail-Relay), und ist zusätzlich in `.htaccess` gesperrt. Der alte Print-Shop-Admin (`admin/login.php`,
  `admin/dashboard.php`, `config.php`, `api/`) ist stillgelegt (404). `inc/schutz.php`: Zähler mit `flock`, IP nur als HMAC mit
  geheimem Salz, Herkunftsprüfung (Origin/Referer – fremde Websites erhalten 403), Admin-Sitzung nur für `/admin/` (HttpOnly,
  SameSite=Strict, Abmeldung nach 30 Min. ohne Aktivität, spätestens nach 12 h). Admin-Login: 5 Versuche je IP in 15 Min. und
  30 je Stunde insgesamt; Passwort mindestens 14 Zeichen. Terminbuchung: höchstens 2 offene Termine je Kontakt und 12 Online-Buchungen
  in 24 h. Status-Abfrage braucht die **vollständige** Telefonnummer oder E-Mail und sperrt nach 10 Fehlversuchen je Nummer in 24 h.
  Telegram zeigt nur bekannte Stadt, PLZ-Bereich oder Region. Anfragen über den WhatsApp-Weg gehen zusätzlich per E-Mail an info@.
  Cronjob mit eigenem `cron_key` in `kontakt-config.php` (ohne ihn gilt weiter der aus dem Telegram-Token abgeleitete Schlüssel).
  Die Grenzwerte warten noch auf die Bestätigung des Inhabers.
- Anfragen haben Stadt + Region (Berlin/Brandenburg/NRW/Sonstige), automatisch aus Ortsangabe, PLZ
  oder Herkunftsseite (`anf_stadt()`), in der Detailansicht korrigierbar. Zeiten in Europe/Berlin.
- Terminbuchung „Kostenlose Beratung“: `termin.html` + `termin.js` + `termin.php`. Arten Telefon,
  WhatsApp-Video, Vor Ort (nur Berlin, 60 Min.); sonst 30 Min.; Mo–Fr 9–18, Sa 10–14; ab morgen,
  21 Tage im Voraus; Feiertage Berlin gesperrt, weitere Sperrtage per `termin_gesperrt` in
  kontakt-config.php. Termin = Anfrage mit Spalte `termin`; Status „Kein Auftrag“ oder Löschen gibt
  die Zeit frei. Footer-Link „Kostenlose Beratung buchen“ auf allen Seiten.
- Telegram-Sekretär `inc/sekretaer.php` (Nachrichten auf Arabisch, ohne Personendaten): neue Anfrage/Termin
  mit Status-Tasten, Erinnerung 30 Min. vor Termin, Kunden-Erinnerungsmail 24 h vorher, „Wie war's?“ nach
  dem Termin, Tagesbericht 8 Uhr, Wochenbericht montags mit Vorschlägen (nur aus eigenen Zahlen).
  Befehle /heute /morgen /termine /offen /bericht /hilfe über Webhook `telegram.php` (Secret-Token +
  Chat-Prüfung). Zeitplan: `cron.php?k=…` per Hostinger-Cronjob alle 5 Min. (Schlüssel in Einstellungen).
- Kundenbindung: „Auf diesem Gerät merken“ (Häkchen, localStorage `masar-kunde`: Kontaktdaten + Anfragenummern)
  in Assistent und Terminbuchung → „Willkommen zurück“ und vorausgefüllte Felder. Anfrage-Status für Kunden:
  `status.html` + `status.js` + `status.php` (Nummer + Telefon/E-Mail, nur Status/Leistung/Ort/Termin,
  20 Abfragen/h je IP); Link in Bestätigungsmails, danke.html (?nr=), Terminbestätigung und Footer.
  Status in der Übersicht aktuell halten – Kunden sehen ihn. Seit 03.11.2026: Feld „Hinweis für den Kunden“ (auf der Status-Seite
  sichtbar), Kunde kann Termine > 2 h vorher auf status.html verschieben/absagen lassen (nur Wunsch:
  Spalte `termin_wunsch`, E-Mail + Telegram, Markierung in der Übersicht; Termin bleibt bis zur Bearbeitung).
  Erinnerungsmail 24 h vorher enthält den Status-Link. Keine zusätzlichen Status-E-Mails an Kunden (Inhaber, 03.11.2026).
- Abschluss-Animation `fertig.js` (auf allen Seiten): Ring 0→100 % gekoppelt an den echten Versand, dann Haken, „Danke!“, Anfragenummer, Farbregen. API `MasarFertig.start().done/fail`; genutzt in Assistent (WhatsApp-Knopf erst danach), Terminbuchung, danke.html und automatisch bei Formularen an /kontakt.php.
- Marke: Markenleitfaden `tools/brand/Masar_Markenleitfaden.pdf` (Navy #132E50, Teal #58D0BD, Teal dunkel #177567 für Teal-Text auf Weiß,
  Grau #D1D3D4, Off-White #F4F7F7, Text #1A2A2A; Barlow Condensed Black für Überschriften, Barlow für Text). Keine Gold-/Lila-Akzente;
  `tools/seo/marke.py` setzt das auf allen Seiten durch (am Ende der Pipeline ausführen). Claim (03.11.2026): **„Werbung, die man sieht.“** (Footer aller Seiten, E-Mail-Signatur).
- Lesbarkeit (03.11.2026, Inhaber): keine sichtbare Brotkrumen-Leiste (nur BreadcrumbList-JSON-LD), keine Silbentrennung/Trennstriche;
  zu lange Überschriften werden per Skript kleiner gesetzt, Bindestrich-Wörter in Überschriften nicht getrennt – `tools/seo/umbruch.py`
  (nach `marke.py` am Ende der Pipeline).
- KI-Leistungen (Inhaber, 03.11.2026): Chat- und WhatsApp-Assistent, Online-Termine mit Erinnerungen, E-Mails/Dokumente vorsortieren,
  dazu Marketing und Entwicklung – **keine Telefon-/Sprach-KI, keine Preise**. Seiten `ki-fuer-arztpraxen-berlin.html` und
  `ki-fuer-pflegedienste-berlin.html` (Generator `tools/folien/ki_pages.py`), Demo `ki-demo.js` (Chat im Hero `data-ki-demo="praxis|pflege"` mit freier Eingabe; Bausteine `data-ki-bausteine` = Online-Termin, Postfach, Unterlagen-Assistent; reine Vorführung),
  Ratgeber `blog/krankmeldung-pflegedienst-digital.html` (`tools/blog/ki_artikel.py`). Seit 27.11.2026 (Vollmacht; Inhaber: „Seiten weiterentwickeln, Leute sollen sie besuchen“; laut Server-Protokoll hatten die KI-Seiten fast keine Besucher): dritte Seite `ki-fuer-handwerker-berlin.html` (Anfrage-Assistent für Handwerksbetriebe und kleine Firmen – entspricht dem eigenen System; Demo `data-ki-demo="handwerk"`, Bausteine `firma`; Bild `ki-handwerk*.webp` = Bildschirmfoto der Demo), Suchbegriff in H1 und Titel der Praxis-/Pflege-Seite, Bildschirmaufnahme des echten Anfrage-Assistenten `videos/anfrage-assistent-demo.mp4` (34 s, Beispielangaben, nichts gesendet) im Abschnitt „Unser eigenes System“ aller KI-Seiten. Nicht in der Navigation (nur Karte auf `/ki-loesungen/`, Kontextlinks, Sitemap, llms.txt). Weiter keine Preise, keine Telefon-KI, keine Kundenreferenz behaupten. Kurzfilm Praxis (29.11.2026, Inhaber: „stell ihn ein“): `videos/ki-arztpraxen-film.mp4` (23 s, hochkant, Sprecher + selbst erzeugte Effekte) im Abschnitt `#film` direkt nach dem Kopf von `ki-fuer-arztpraxen-berlin.html` (`FILM_PRAXIS` in `ki_pages.py`). Website-Fassung **ohne** die Zahl „44 % unzufrieden mit der telefonischen Erreichbarkeit“ – Quelle (GKV-Spitzenverband, Versichertenbefragung 2024, n = 3.512) ist bestätigt, der Satz mit der Zahl selbst wurde noch nicht gesehen; erst nach Beleg einsetzen. Ausbau 29.11.2026 (Vollmacht; Inhaber: „Probleme und Lösungen nennen, allgemeine Hinweise und Tipps, kein Ärger mit Quellen“): Ratgeber `blog/praxis-telefon-entlasten.html` (acht Wege, je Problem → Lösung, **ohne Studienzahlen**; `NEU2` in `tools/blog/ki_artikel.py`, von Hand in Blog-Übersicht, Sitemap und llms.txt eingetragen), Abschnitt `#assistenten` auf der Startseite (drei Karten Problem/Lösung → Praxis, Pflege, Handwerk), Link „Demo-Termin buchen“ (`/termin.html?thema=…`) im Preisabschnitt der drei KI-Seiten, Kontextlink von `praxisbeschilderung-berlin.html`. In KI-Texten weiter keine Zahlen aus Umfragen ohne gesehenen Beleg. Quelldateien der Filme (Handwerker, Praxis) privat in `tools/angebot/privat/marketing/video-ki-*` – Bilder vom Inhaber per KI erzeugt, nicht als eigene Projekte ausgeben.
- **KI-Chatbot-Generator (Versuch, Inhaber 27.11.2026: „bau den Generator, prüf die Hostung, als Versuch“):** Besucher geben ihre Website ein, der Server liest bis zu 4 öffentliche Seiten, ein Assistent antwortet nur daraus. `inc/ki_generator.php` (Logik, Schutz, Grenzen), `ki-generator.php` (Schnittstelle), `ki-generator.js` (Abschnitt `<div data-ki-generator>` auf `/ki-loesungen/` und `ki-fuer-handwerker-berlin.html`), `/admin/ki-check.php` (Hosting-Prüfung, Nutzung, getestete Domains). **Unsichtbar, bis `anthropic_key` in `kontakt-config.php` steht**; `ki_generator_budget` (Standard 10 je Monat), `ki_generator_model` (Standard `claude-haiku-5-5` – wegen der Kosten, Entscheidung beim Inhaber), `ki_generator_aus` als Notschalter. Grenzen: 3 Websites je Besucher/Tag, 40 je Tag, 12 Fragen je Vorführung, 400 Fragen je Tag. Schutz: nur öffentliche IPv4-Ziele auf Port 80/443 mit festgeschriebener IP, Weiterleitungen einzeln geprüft, robots.txt beachtet, Website-Text gilt für das Modell als Material, Ausgabe nur als Text. Rohes cURL statt SDK, weil die Website ohne Composer ausgeliefert wird. Datenschutz Abschnitt 6b (Einwilligung, Übermittlung an Anthropic/USA, Löschung nach 24 h). **Offen vor dem Bewerben:** Live-Test mit Schlüssel (Abruf fremder Seiten und KI-Aufruf waren in der Arbeitsumgebung nicht prüfbar), Auftragsverarbeitung/Drittlandtransfer mit Anthropic vom Inhaber prüfen; die KI-Seiten sagen „KI-Modell in der EU“ – das gilt für Kundenprojekte, nicht für diese Vorführung. Immer: KI-Hinweis (Art. 50 KI-VO, seit 02.08.2026),
  keine medizinische Beratung + Notfall 112/116 117, AV-Vertrag, § 203 StGB, EU-Hosting, WhatsApp nur Business Platform + Einwilligung;
  nicht „rechtssicher“/„zertifiziert“, keine Zeitersparnis-Zahlen. Akquise: keine Kalt-E-Mails (UWG § 7), Briefe per Post mit Art.-14/21-Hinweis.
- Marketing-Skills (Inhaber, 07.11.2026): 53 Skills aus github.com/coreyhaines31/marketingskills (MIT) in `.claude/skills/` (z. B. seo-audit, ai-seo, copywriting, cro, social, ads, local-relevante Ideen). Allgemein/SaaS-lastig – CLAUDE.md-Regeln gehen vor (keine Kalt-E-Mails, keine erfundenen Zahlen/Bewertungen, keine Garantien). `.claude/.htaccess` sperrt den Ordner auf dem Server.
- SEO/KI-Suche: JSON-LD `LocalBusiness` mit `@id https://masar-werbeagentur.de/#identity` in
  `index.html`, `llms.txt`, `sitemap.xml`, IndexNow über `/indexnow.php`, Seite `einsatzgebiete.html`
  (im Footer aller Seiten verlinkt). MASAR 2027 (14.12.2026, Freigabe Deployment offen): Typ nur noch
  `LocalBusiness` + `ProfessionalService` – **`PrintShop` entfernt** (keine eigene Druckerei); Beschreibung = freigegebene Beschreibung.
- Pipeline-Schritte und Prüfer (MASAR 2027, 14.12.2026, Freigabe Deployment offen): neu in `build_all.py` sind `videos_ld`
  (`tools/seo/videos_ld.py`, VideoObject für Projekt- und Erklärvideos mit Vorschaubild) und `a11y_2027` (`tools/seo/a11y_2027.py`,
  direkt nach `umbruch`: setzt `css/a11y-2027.css` als `<style id="a11y-2027">` in alle öffentlichen Seiten, zugängliche Namen,
  `decoding="async"`, Skript-Versionen). **Nach jeder Änderung an einer JS-Datei die Zahl in `SKRIPTE` (a11y_2027.py) um eins erhöhen** und
  Generatoren mit festem `?v=` mitziehen (`check_site.py` verlangt einheitliche Versionen). Prüfer in `tools/checks/` (nur lesen):
  `alle.py` (auch in `build_all.py --check`) mit `preise_check`, `aussagen_check`, `jsonld_check`, `ki_dateien_check` – müssen 0 Fehler melden.
  `partner_hinweis.py` findet den Kontaktbereich auch als `<div id="kontakt">`; `llms-full.txt` enthält auch die zwei neuen Seiten
  (unten); `markt_ratgeber.llms()` trägt neue Ratgeber im Abschnitt „Ratgeber Werbetechnik“ von `llms.txt` ein.

## Getroffene Entscheidungen

- **MASAR 2027 – Entscheidungen der Geschäftsleitung (15.12.2026, Branch `claude/masar-2027-transformation`, nicht bereitgestellt):**
  - **Keine Analyse-Dienste:** Google Analytics ist entfernt (Cookie-Skript Fassung 5, Datenschutz Abschnitt 4/8). Gemessen wird über die Anfragen-Datenbank (`einstieg`/`kanal`/`quelle_kunde`), den Wochenbericht und `tools/seo/ki_logs.py`. Neue Dienste nur mit Freigabe.
  - **Content Day nur in Berlin**, auch auf den NRW-, Hamburg- und Brandenburg-Seiten.
  - **Unbelegte Paket-Ersparnisse entfernt:** „statt … einzeln“ und „günstiger als einzeln“ bei Praxis-Start, Kanzlei-Start und Kanzlei-Auftritt. Die Paketpreise selbst entscheidet der Inhaber.
  - **Kundennamen ohne schriftliche Freigabe** sind durch neutrale Branchenbeschreibungen ersetzt. Ausnahmen: Oscar Jacobson (schriftlich), Burger Eat (laut Inhaber). Fotos mit sichtbaren Logos und die Werbevideos bleiben – das entscheidet der Inhaber.
  - **Zielmarge und Warnschwelle** stehen nur in der privaten `kontakt-config.php` (`kalk_zielmarge_prozent`, `kalk_warnschwelle_prozent`). Im Repository stehen keine geschäftlichen Werte.
  - **Preis-Matrix 2027** gibt es nur als inaktiven Entwurf (intern, Import in `/admin/preise.php`). Einzelbuchstaben 119/139 € und PVC-Banner 29/34 €/m² bleiben, ebenso alle übrigen bestehenden Preise. Jede Änderung wird einzeln vom Inhaber freigegeben.
  - **Zurückgestellt:** Partnerverwaltung und interner KI-Assistent.
  - **Abnahme-Korrekturen (15.12.2026):**
    - „Ihr Vertragspartner bleiben wir“ ist auf Website-Seiten ersetzt durch „Ihr Ansprechpartner …“. Impressum, AGB und Angebote sind unverändert, bis der Anwalt geklärt hat, ob Vertragspartei oder Vermittler.
    - Gewährleistung ohne pauschale Fristangabe, nur „Einzelheiten und Fristen regelt § 11 unserer AGB“.
    - Keine Sätze, nach denen Masar selbst montiert („wir fahren zur Montage“), sondern „koordinieren … durch qualifizierte Partnerbetriebe“.
    - Schalter `'vorschau' => true` in `kontakt-config.php` unterdrückt E-Mail, Telegram und IndexNow. Nur für Staging-Kopien, nie live setzen.
  - **Referenz-Slideshow (Inhaber, 15.12.2026):** Titelbild von `referenzen.html` ist ein automatischer Bildwechsel (alle 5 s, Pause/Start, Vor/Zurück, Pfeiltasten, `prefers-reduced-motion` ohne Autoplay). Generator `tools/seo/referenz_slideshow.py` (Liste `OEFFENTLICH`), Skript `referenz-slideshow.js`. Nur Bilder mit dokumentierter Veröffentlichungsgrundlage in die öffentliche Liste; weitere Bilder erst nach bestätigter Freigabe aufnehmen. Keine Bibliothek, keine externen Dienste.
- **Rechtlicher Abschluss (Inhaber, 15.12.2026, einfach und verhältnismäßig):** Steuernummer und persönliche Steuer-ID stehen nicht auf der Website (weder Footer noch Impressum noch Strukturdaten); keine unbestätigten Kennnummern ergänzen. AGB § 2: Anfragen bleiben unverbindlich, der Vertrag kommt mit Annahme des Angebots in Textform zustande; Masar bleibt Vertragspartner und arbeitet mit Partnerbetrieben. 60/40 gilt für Geschäftskunden; für Verbraucher nennt das Angebot die Zahlungstermine (Entwurf zur Freigabe liegt intern). Mängelrechte nur gesetzlich, keine freiwillige Garantie, keine Fristangabe außerhalb des Gesetzes. Telegram: nur allgemeine Meldungen ohne Anfragenummer und ohne Kundendetails, dazu zusammengefasste Tages-/Wochenzahlen. Verbraucher-Angebote bekommen eine Zusatzseite mit Vertrags- und Widerrufsinformationen (`tools/angebot/angebot.py`, Entwurf zur anwaltlichen Prüfung).
- **Ton der Website und Angebote (Inhaber, 15.12.2026):** persönlich, unkompliziert, kleine und große Aufträge willkommen; „Persönlich. Unkompliziert. Zuverlässig.“, „Ein Ansprechpartner. Von der Idee bis zur fertigen Werbelösung.“; keine Konzernformulierungen, keine unbelegten Aussagen zur Unternehmensgröße. Angebote (B2B und B2C) bestehen aus einer A4-Seite (`<nr>.pdf`) mit dem Hinweis „Es gelten unsere Allgemeinen Geschäftsbedingungen: https://masar-werbeagentur.de/agb.html“; keine AGB-/Anlage-PDF als Standard (nur auf Wunsch `--anlage`). Dazu erzeugt `angebot.py` den E-Mail-Text `<nr>_Begleittext.txt`: bei Verbrauchern mit gesetzlichen Vertragsinformationen, Widerrufsbelehrung je Vertragsart und Muster-Widerrufsformular (vor Vertragsannahme), bei Unternehmern kurz. Die geltende AGB-Fassung wird mit `tools/angebot/agb_stand.py` intern festgehalten (`tools/angebot/agb_staende/`).
- **Claude und Kundendaten (Inhaber, 15.12.2026):** Claude Max nicht mit personenbezogenen Kundendaten verwenden – keine Kundenkartei, Rechnungs- oder Auftragsdaten mit Namen, Kontaktdaten oder Beträgen hier verarbeiten, nur Texte mit Platzhaltern. Das ersetzt die älteren Hinweise unten zu Kundenkartei, Belegen und Kundennachrichten, soweit sie eine Verarbeitung hier voraussetzen; die Datenschutzerklärung sagt, dass keine Kundendaten in KI-Werkzeuge eingegeben werden.
- PVC-Banner-Städteseiten (Köln, Düsseldorf, Dortmund, Essen, Bochum) zu `pvc-banner-nrw.html`
  zusammengeführt (301 in `.htaccess`) – zu ähnlich (Doorway-Risiko). Keine neuen Städteseiten,
  die sich nur im Ortsnamen unterscheiden.
- Fensterfolie-Städteseiten (Köln, Düsseldorf, Dortmund, Essen, Bochum) am 24.10.2026 zu `fensterfolie-nrw.html`
  zusammengeführt (301 in `.htaccess`, 98 % gleicher Text). Die übrigen NRW-Städteseiten haben einen lokalen Abschnitt
  (`tools/seo/stadt_lokal.py`). Online-Preisrechner am 24.10.2026 auf Wunsch des Inhabers wieder entfernt – nicht neu einbauen.
- Umland-Seiten `werbeagentur-*` (15 Brandenburg + Herne, Mülheim, Bottrop) am 27.11.2026 mit Freigabe des Inhabers zusammengeführt: 301 in `.htaccess` auf
  `werbetechnik-brandenburg.html` bzw. `werbeagentur-nrw.html` (83–87 % gleicher Text). Generator `tools/folien/umland_pages.py` ist nicht mehr in der Pipeline –
  nicht wieder einhängen. Die Orte stehen als Text auf den Zielseiten und ohne Link in `einsatzgebiete.html`.
- Dresden wird bedient (Inhaber, 27.11.2026: „lass es“): steht im Firmen-Datensatz (`areaServed`), in `einsatzgebiete.html` und `llms.txt` – betreut aus Berlin, keine Niederlassung.
- Google-Unternehmensprofil (Link vom Inhaber, 27.11.2026): https://maps.app.goo.gl/kZ53GHfQ9HxUvxHg8 – in `hasMap`/`sameAs` der Startseite (Konstante `KARTE` in `tools/seo/entitaet.py`) und in `llms.txt`.
- Team-Audit 10.–11.11.2026 umgesetzt (alle 20 Sofort-Maßnahmen + Teile der Entscheidungen): u. a.
  brutto.py-Reihenfolge, llms.txt-Preistabelle, robots.txt-Sperren, Markenfarben (Druck-Kachel, Instagram-Icon),
  `tools/seo/datemod_sync.py` (JSON-LD dateModified = sitemap lastmod, am Ende der Pipeline nach sitemap_lastmod),
  interne Kontextlinks auf schwach verlinkte Seiten.
- NRW-/Hamburg-Kopf (11.11.2026): Hauptknopf „Projekt anfragen“ führt direkt zum Anfrage-Assistenten (#kontakt) –
  größter Hebel für Anfragen (Team-Audit). Startseite Assistent-Überschrift ehrlich „In wenigen Schritten …“.
- Mehrsprachigkeit sichtbar gemacht (11.11.2026, war nur im Schema): Startseite-Hero und NRW-/Hamburg-Kopf nennen
  „Beratung auf Deutsch, Englisch, Arabisch & Türkisch“ – Alleinstellung ggü. Wettbewerb (Wettbewerbsanalyse `docs/markt-2026-11/`).
- `schilder-berlin.html` für Privatkunden geöffnet (11.11.2026): „Firmenangebot“ → „Kostenloses Angebot“, Meta/Badge
  „für Unternehmen & Privatkunden“ (Tür-/Klingel-/Praxisschilder betreffen auch Private; AGB deckt B2B+Privat).
- Preiskonsistenz (11.11.2026): irreführende Unter-Listenpreise korrigiert – Blog-Fahrzeug „Schriftzug + Logo“ 80 → 290 €
  (Liste Teilbeschriftung), `schaufensterbeschriftung-tipps` „Folien ab 80 €“ → 149 € (Liste Schaufensterbeschriftung).
- Leistungsaussage (19.11.2026, Vollmacht): Neubekleben vorhandener Leuchtschilder/Leuchtkästen nach Geschäftsübernahme (alte Folie entfernen,
  neues Motiv auf lichtdurchlässiger Folie, Beleuchtung bleibt) – als FAQ auf `leuchtreklame-berlin.html`, ohne Preis; wird so bereits angeboten.
- Neue Seite (22.11.2026, Vollmacht; Inhaber: „Leute ansprechen, die so eine Leistung suchen“): `schaufensterfolie-store-eroeffnung.html` –
  Schaufensterfolie vor der Store-Eröffnung („Opening Soon“) für Marken, Filialisten, Visual Merchandising, Ladenbau; mit englischem Abschnitt
  (`#english`). Generator `tools/folien/store_eroeffnung_page.py` (Vorlage Saisonseite, in `build_all.py`). Keine neuen Preise (nur Listenpreise
  Aktionsfolie/Beschriftung), keine Kundennamen. Bilder: seit 23.11.2026 echte Projektfotos **Oscar Jacobson, Hamburg** (Kunde hat die Veröffentlichung auf der Website am 23.11.2026 schriftlich erlaubt,
  Fotos vom Inhaber): `referenzen/schaufensterfolie-store-hamburg-01…05` (+ `-720`), Hero `opening-soon-hamburg-hero*.webp`; die Illustration
  „Eine Front, drei Phasen“ (`opening-soon-phasen*.webp`, `tools/folien/store_eroeffnung_bilder.py`) bleibt als Erklärgrafik. Das Projekt steht auch auf
  `referenzen.html` (Schaufenster & Folien), auf `werbeagentur-hamburg.html` („Aus unserem Projekt in Hamburg“) und als erstes Bild auf den
  Schaufenster-/Fensterfolie-Seiten. Erlaubnis gilt für die Website – für Social Media gesondert fragen.
  Seit 23.11.2026 (Inhaber: „alle sollen das Projekt auf allen Seiten sehen“): Projektvideo `videos/folienplott-store-hamburg.mp4` (14 s, hochkant,
  Abziehen der Übertragungsfolie) im Kasten „Projekt im Fokus“ oben auf `referenzen.html` (`referenzen_slides.py`) und auf der Store-Eröffnungsseite;
  `referenzen_einbau.py` setzt das Projekt als erste Karte in jeden „Aus unserer Arbeit“-Block (Konstante `PROJEKT`, höchstens vier Karten). Nicht in der Navigation (nur
  Kontextlinks, Sitemap, llms.txt).

- Projekt **Burger Eat** auf `referenzen.html` (02.12.2026, Inhaber: „stell sie auf die Website“, Kunde laut Inhaber einverstanden – gilt für die Website, Social Media gesondert fragen): Kasten `#ref-burger-eat` mit Kurzfilm `videos/leuchtkasten-speisekarte-burgereat.mp4` (19 s, hochkant: Druck, Rakel, Heißluft, fertiger Leuchtkasten; `referenzen_slides.py`), am Computer (ab 701 px) die Querformat-Fassung `…-quer.mp4` (16:9, gleicher Schnitt), auf dem Handy die hochkante, Fotos in den Strecken Leuchtreklame, Runde Leuchtlogos, Druck und Grafikdesign. Masar-Leistung dort: Speisekarte gestaltet und Projekt umgesetzt – zwei Leuchtkästen, runder Leuchtausleger (Nasenschild), laminierte A3-Karten (MASAR 2027, 14.12.2026: bis hier „montiert“; wer gedruckt, montiert und angeschlossen hat, ist nicht bestätigt – bis zur Antwort des Inhabers neutral formulieren, nicht „wir haben montiert“). Der große Schriftzug „BURGER EAT“ über dem Eingang ist **nicht** als eigene Arbeit bestätigt.

- Projekt **Peec AI** auf `referenzen.html` (20.12.2026, Inhaber: „ضيفها على الموقع“; die Kundin hat am 18.12.2026 schriftlich zugestimmt, dass Fotos auf der Website gezeigt werden – Social Media gesondert fragen): Foto `referenzen/fotowand-event-peec-berlin-01` (+ `-720`) als erstes Bild der Strecke „Druck & Gastro-Werbung“ (`referenzen_slides.py`). Masar-Leistung: Fotowand 1,77 × 2,50 m mit rundem Ausschnitt nach der Druckdatei des Kunden drucken lassen, liefern und aufbauen. Die Gestaltung stammt vom Kunden – nicht als eigenes Design ausgeben.

- Referenzen ohne Partner-Hinweise (Inhaber, 20.12.2026: „in der Galerie nichts von Partner schreiben“): Streckentexte, Kopf-Abzeichen und Burger-Eat-Videotext auf `referenzen.html` nennen keine Partnerwerkstatt/Partnerbetriebe mehr (`referenzen_slides.py`, `referenzen_einbau.py`, `videos_ld.py`). Weiter **keine eigene Werkstatt** behaupten – neutral formulieren. Der rechtliche Hinweis im Footer aller Seiten bleibt. Peec-AI-Fotowand zusätzlich als 3. Bild in der Slideshow (`referenz_slideshow.py`).

- Projekt **Spandovia Pflege** (ambulanter Pflegedienst, Berlin) auf der Website (21.12.2026, Inhaber: „stell sie auf die Website, Kennzeichen verbergen“): sieben Fotos `referenzen/fahrzeugfolierung-pflegedienst-berlin-01…07` (alle 4:3, Licht angeglichen, **Kennzeichen und Umweltplakette unkenntlich** – auch das fremde Fahrzeug im Hintergrund) in der Strecke „Fahrzeuge“ auf `referenzen.html`, Bild 01 in der Slideshow und als erste Fahrzeug-Karte in `referenzen_einbau.py`. Kunde laut Inhaber mit der Veröffentlichung einverstanden (21.12.2026; gilt für die Website, Social Media gesondert fragen). Gezeigt: Teilfolierung in mattem Blau (Heck, Dach, hintere Seiten) und weiße Beschriftung. Seit 21.12.2026 steht im Kopf von `fahrzeugbeschriftung-berlin.html` statt des Einzelbilds eine Fahrzeug-Slideshow (14 Bilder, `FAHRZEUGE` in `referenz_slideshow.py`, Marker `slideshow-fahrzeuge`); das Werbevideo-Kästchen „Fahrzeuge aus unseren Projekten“ auf dieser Seite ist auf Wunsch des Inhabers entfernt (Eintrag in `werbevideo_einbau.py` gestrichen, nicht wieder einbauen). Neue Fahrzeugfotos immer erst nach Verbergen der Kennzeichen einstellen.

- KI-Sichtbarkeit (27.11.2026, Inhaber: „Masar soll in der KI-Suche erscheinen, als Beispiel für Kunden“): Baseline und monatliche Messliste in `docs/ki-sichtbarkeit.md`. Befund: Markenname findet die Website nicht (Verwechslung mit „MASAR“ Bagdad); Technik gut, es fehlen Verzeichnisse, Kartenprofile und Bewertungen. Umgesetzt: „Auf einen Blick“ auf `ueber-uns.html`, `alternateName`/`slogan` im Schema der Startseite. Keine Garantien zur KI-Nennung zusagen. Maschinenlesbare Dateien (27.11.2026): `preise.md` und `llms-full.txt` aus `tools/seo/ki_dateien.py` (letzter Pipeline-Schritt, Verweise im `<head>` von Startseite/Leistungen/Über uns) – Preise seit 14.12.2026 (MASAR 2027) nur in `tools/preise/preisliste.json` pflegen, der Abschnitt „## Preise“ in `llms.txt` und `preise.md` entstehen daraus. Audit KI-Suche 27.11.2026 (`docs/ki-suche-audit-2026-11.md`): `tools/seo/entitaet.py` (ein Firmen-Datensatz: `#identity`, `#website`, `#inhaber`; Katalog-Preise kommen seit 14.12.2026 aus `preisliste.json`), `tools/seo/vorschau.py` (max-snippet/-image-preview), IndexNow automatisch über `cron.php` (`inc/indexnow.php`), Messung mit `tools/seo/ki_logs.py` aus dem Server-Protokoll. Neue FAQ Startseite „Was kostet eine Werbeagentur in Berlin?“ (nur Listenpreise). Nicht umgesetzt (Versuchsstadium): Markdown per Accept-Header, WebMCP. Neue Profile (Karten-Link, Bing Places, Apple, LinkedIn) nach Anlage in `sameAs` der Startseite eintragen.

- MASAR 2027 (14.12.2026, Freigabe Deployment offen) – Seiten und Rechtstexte auf dem Branch `claude/masar-2027-transformation`:
  - Startseite: H1 „Werbeagentur Berlin“ + freigegebene Headline, Hero-Text = freigegebene Beschreibung, Projektfoto Oscar Jacobson im Hero
    (verlinkt die Projektseite, mobil sichtbar), darunter drei Einstiegskarten (Schnell-Anfrage, Produkt konfigurieren, Großprojekt /
    mehrere Standorte), Vertrauensleiste nur mit belegten Fakten (keine Sterne, keine Zahlen), „Aus unseren Projekten“ (Oscar Jacobson,
    Burger Eat nur mit bestätigtem Umfang), „So arbeiten wir“ in 5 Schritten mit Partnerkasten, Regionen-Block (Berlin & Brandenburg,
    Hamburg, NRW, Dresden betreut aus Berlin). Anker `#messebau`, `#druck`, `#design`, `#web`, `#social` bleiben, neu `#foto-video`.
  - Neue Seite `projekt-schaufensterfolie-hamburg.html` (Generator `tools/folien/projekt_hamburg_page.py`, in `build_all.py` nach
    `store_eroeffnung`): Projektseite Oscar Jacobson, nur belegter Umfang, neutral formuliert, wer foliert hat; ohne Adresse/Gebäudename
    („Kaufmannshaus“ überall entfernt).
  - Neue Seite `werbeprojekte-filialisten.html` (Generator `tools/folien/filialisten_page.py`, nach `projekt_hamburg`): B2B-Seite für
    Filialisten und Marken, Assistent mit `data-start="grossprojekt"`, keine Preise („Preis nach Angebot je Projekt“ + Links auf Startpreise).
  - Beide neuen Seiten sind **nicht in der Navigation** (nur Kontextlinks, `sitemap.xml`, `llms.txt`, `llms-full.txt`); Titel und
    Beschreibung in `tools/seo/snippets.py`.
  - Rechtstexte: 31 von 32 vorbereiteten sachlichen Korrekturen in `impressum.html`/`datenschutz.html` angewendet (Leistungserbringung,
    DDG/DSA, Abschnitt 6 Telefon ODER E-Mail, Telegram, Aufbewahrung, Partnerbetriebe), Footer-Link „Cookie-Einstellungen“
    (`cookie-consent.js?v=4` und Datenschutz-Satz zum Widerruf nur zusammen veröffentlichen). **S7-WA** (WhatsApp nur auf Art. 6 Abs. 1
    lit. b) und **R-11** (Google Drive/KI-Assistent mit Kundendaten) sind vorbereitet, aber **nicht angewendet** – Skripte in
    `intern/masar-2027/LEGAL-DRAFTS/skripte/` (`apply_legal.py`, `apply_generators.py`), erst nach Freigabe. AGB und Widerrufsbelehrung
    unverändert.
- Sprachseiten Englisch/Arabisch/Türkisch: am 16.12.2026 angelegt und am selben Tag auf Wunsch des Inhabers wieder entfernt („ما بدي ياهم“) – nicht neu anlegen ohne ausdrückliche Bitte. Herkunftsfrage „Wie sind Sie auf uns aufmerksam geworden?“ (eine Frage je Formular: Assistent, Termin, klassisches Formular) seit 16.12.2026 mit KI-Plattformen: Google, ChatGPT, Google Gemini / KI-Übersicht, Perplexity, Microsoft Copilot, Claude, Andere KI, Social Media, Empfehlung, Bestandskunde, Sonstiges, keine Angabe (`ANF_QUELLEN_KUNDE` in `inc/anfragen.php`; Listen in `assistent.js`, `termin.js`, `tools/add_assistent.py`, `inc/sekretaer.php` gleich halten). Für den Inhaber: Verzeichnisliste mit Links in `docs/markt-2026-11/verzeichnisse-eintraege.md`, Anleitung `docs/anleitung-search-console-bing.md`.

- Website-Fragebogen für Neukunden (Inhaber, 07.12.2026: „wenn ich danach frage, gib ihn mir“): ausfüllbares PDF, 4 Seiten, mit Logo und Firmenname, **ohne Namen des Inhabers** – im Drive-Hauptordner „Masar_Fragebogen_Website_ausfuellbar_<Datum>.pdf“, Quelle `tools/angebot/privat/vorlagen/fragebogen.py` (im Drive unter „Arbeitsdateien“ als „Masar_Fragebogen_Quellen_<Datum>.zip“). Enthält Optionen, die noch keine dokumentierten Leistungen sind (Online-Shop, Kundenbereich mit Login, Preisrechner, Hosting) – vor dem Bewerben klären.

- Optimierung der Live-Website (Inhaber, 16.12.2026): Logo im Kopf 86 px (Handy 80 px); die dunkelblaue Kontaktleiste am unteren Rand ist auf allen Seiten ausgeblendet (`css/a11y-2027.css`, Regel `#stickyCta`) – nicht wieder einblenden; der WhatsApp-Knopf sitzt unten rechts. Startseite kompakter (weniger Abstand, kürzere Texte), Partnerhinweis dort in Kurzfassung (`'start'` in `tools/seo/partner_hinweis.py`), die ausführliche Zeile bleibt im Footer jeder Seite. Zahlungsangaben in FAQ, Schema und KI-Dateien folgen AGB § 5: Unternehmen 60 % Anzahlung / 40 % nach Lieferung bzw. Montage (7 Tage nach Schlussrechnung); Privatkunden laut Angebot, bei Werkverträgen keine automatische Vorauszahlung.

## Offen

- Offen aus Audit (Freigabe/Entscheidung): Sticky-Leiste – „Angebot anfordern“ überall als Hauptknopf (statt Anruf);
  Keyword in die H1 der Slogan-Seiten (Praxisschild/Kanzleischild); Fahrzeugseite „Ausschließlich für Unternehmen“
  (werden Privatfahrzeuge beklebt?); Navigation NRW-Seiten (Fensterfolie/Schaufenster/Webdesign auf NRW-Seiten zeigen).
- Phase 3: Angebote/Rechnungen aus der Anfragen-Übersicht; Phase 4: automatische Erinnerungen.
- Inhaber: `admin_pass_hash` und Telegram einrichten, E-Mail-Versand testen.
- MASAR 2027 (14.12.2026, Freigabe Deployment offen): Freigabe der ganzen Umstellung vor dem Push nach `main`; Bestätigung, dass in
  NRW/Hamburg unabhängige Partnerbetriebe arbeiten (keine Angestellten); wer bei Burger Eat und Oscar Jacobson gedruckt, foliert,
  montiert und angeschlossen hat; die Sicherheits-Grenzwerte; S7-WA und R-11; nach dem Bereitstellen `cron_key` eintragen und
  `/mail.php` (403/410), `/admin/login.php` (403/404), `/preise.md` (200) prüfen. Einzelfragen in den Berichten unter `intern/masar-2027/`.

Kundennotizen (laufende Aufträge, Angebote) werden **nicht** hier, sondern privat geführt:
**Google Doc „Masar – Kundenkartei (privat)“** im Google Drive des Inhabers (Ordner „MASAR WERBEAGENTUR / Kunden & Belege (privat)“, darin „Masar – Belege (privat)“; seit 09.11.2026). Fragt der Inhaber nach einem
Kunden, zuerst dort nachlesen (Drive-Suche nach dem Titel); nach jedem neuen Angebot, Termin oder jeder Rechnung den Eintrag
dort ergänzen. Lokale Kopie nur in `tools/angebot/privat/KUNDENKARTEI.md` (nicht im Repository).
Seit 04.11.2026 aktuelle Fassung im selben Drive-Ordner: **„Masar – Kundenkartei (privat) – Stand 04.11.2026“** (Kundenkartei + Belegregister);
bei Änderungen eine neue Fassung „Stand <Datum>“ hochladen. Belegregister aller Angebote/Rechnungen (Nr., Datum, netto, brutto, Datei):
`python3 tools/angebot/privat/register.py` → `tools/angebot/privat/KUNDENREGISTER.md`. Fragt der Inhaber nach einem Kunden oder einer
Rechnung: Kundenkartei + Register lesen und alles zusammenfassen (Kontakt, Angebote, Rechnungen, Zahlungsstand, offene Punkte).
PDF-Sicherung aller Angebote/Rechnungen (Stand 04.11.2026) im Drive-Unterordner **„Masar – Belege (privat)“** als Masar_Belege_Teil1–6.zip
(Uploads von hier max. ca. 3 MB je Datei). Achtung: Der Cloud-Container ist flüchtig – privat/ geht verloren, wenn er neu startet; die PDFs müssen zusätzlich beim Inhaber liegen. **Seit 09.11.2026 (Inhaber verärgert über Datenverlust): jedes neue Angebot/jede Rechnung als PDF sofort in den Drive-Ordner „MASAR WERBEAGENTUR / Kunden & Belege (privat)“ hochladen und die Kundenkartei dort ergänzen (Nachtrag-Dokument), nicht erst am Ende.** Stempel muss nach einem Neustart neu vom Inhaber kommen (privat/stempel.png).

Belegablage (Inhaber, 09.11.2026): Vom Inhaber geschickte Belege getrennt im Drive-Ordner „MASAR WERBEAGENTUR / Kunden & Belege (privat)“ ablegen –
**Ausgaben/Eingangsrechnungen** → Unterordner „Ausgaben – Eingangsrechnungen (privat)“, **eigene Kundenrechnungen** → „Kundenrechnungen – Ausgangsrechnungen (privat)“.
Dateiname: `JJJJ-MM-TT_<Lieferant oder Kunde>_<Nr.>_<Betrag brutto>.pdf`. Auf Wunsch „gib mir die Belege“: je Ordner eine ZIP-Datei (Ausgaben.zip, Kundenrechnungen.zip) erzeugen und senden, optional nach Monat/Zeitraum.
**Nie Belege/Dateien im Drive löschen, verschieben in den Papierkorb oder überschreiben – nur auf ausdrücklichen Befehl des Inhabers (09.11.2026).** Korrigierte Fassungen als neue Datei daneben ablegen.

**Dauerhafte Ablage und Wiederherstellung (Inhaber, 16.11.2026: „Rechnungen und Dateien müssen immer vorhanden und verfügbar sein“).**
Das Google Drive ist das Archiv, der Cloud-Rechner nur Arbeitsplatz. Ordner unter „MASAR WERBEAGENTUR / Kunden & Belege (privat)“:
„Angebote (privat)“ (jedes Angebot einzeln), „Kundenrechnungen – Ausgangsrechnungen (privat)“, „Ausgaben – Eingangsrechnungen (privat)“,
„Arbeitsdateien – Quellen und Stempel (privat)“ (JSON/Skripte der Angebote und Rechnungen + `stempel.png`, als ZIP „Masar_Arbeitsdateien_<Datum>.zip“),
dazu im Hauptordner Kundenkartei-Nachträge, Kundendateien und das **„Masar – Belegverzeichnis (privat) – Stand <Datum>“** (Liste aller Belege).
Regeln: (1) Jede neue PDF sofort einzeln im passenden Ordner ablegen, Dateiname `JJJJ-MM-TT_Kunde_Nr_Brutto.pdf`; keine ZIP-Sammlungen für Belege.
(2) Nach jeder neuen oder geänderten Unterlage die Quelldateien als neue ZIP in „Arbeitsdateien“ hochladen (nur Text + Stempel, unter 3 MB) und das Belegverzeichnis
als neue Fassung ablegen. (3) Nach einem Neustart zuerst wiederherstellen: Drive-Tool `download_file_content` speichert Binärdateien direkt auf die Platte
(Pfad steht im Ergebnis) – neueste „Masar_Arbeitsdateien_*.zip“ holen und nach `tools/angebot/privat/` entpacken; einzelne PDFs bei Bedarf genauso holen.
Der Stempel muss also nicht mehr neu vom Inhaber kommen. (4) Uploads sind auf ca. 3 MB je Datei begrenzt – größere Bilder vorher verkleinern.
(5) Weiterhin nie etwas im Drive löschen, verschieben oder überschreiben. Vor dem Schreiben einer Rechnung/Zahl aus der Kundenkartei: mit der PDF abgleichen
(Fehler 16.11.2026: eine nie gestellte Rechnung stand als „vorbereitet“ in der Kartei).
