# KI-Sichtbarkeit Masar – Fallbeispiel

Ziel: Masar Werbeagentur soll in KI-Antworten (ChatGPT, Perplexity, Google AI Overviews/Gemini, Copilot, Claude) erscheinen.
Das Projekt dient zugleich als dokumentiertes Beispiel für eine spätere Leistung „KI-Sichtbarkeit für lokale Betriebe“.
Keine Garantien: Ob eine KI ein Unternehmen nennt, kann niemand zusagen. Gemessen wird nur, was sich beobachten lässt.

## Ausgangslage (Baseline, 27.11.2026)

Messung über eine Websuche (ähnliche Quellen, wie KI-Suchen sie nutzen; **kein** Ergebnis einer KI-Plattform); KI-Chats selbst sind aus dem Container nicht abfragbar.

| Suche | Masar gefunden? | Was stattdessen erscheint |
|---|---|---|
| „Masar Werbeagentur“ Berlin (Markenname) | nein | eine andere Agentur „MASAR / مسار“ aus Bagdad (DesignRush), allgemeine Agentur-Listen |
| Werbeagentur Berlin Wedding Schilder Leuchtreklame Schaufensterbeschriftung | nein | ein Werbetechnik-Betrieb im Wedding, Verzeichnisse (Gelbe Seiten, kennstdueinen, sellwerk, goyellow) |
| Schaufensterfolie Opening Soon Store-Eröffnung Berlin Hamburg | nein | Online-Shops für Folien, eine Druck-/Versandkette, hamburg.de-Branchenbuch |

**Befund:**
1. Selbst der Markenname führt nicht zur Website → Markenwiedererkennung (Entität) fehlt; Verwechslungsgefahr mit „MASAR“ Bagdad.
2. Die Technik der Website ist gut (robots.txt lässt alle KI-Crawler zu, llms.txt mit Preisen, LocalBusiness-Schema mit @id, FAQ-Schema auf vielen Seiten, Sitemap, IndexNow).
3. Es fehlt die **Präsenz außerhalb der Website**: KI-Antworten für lokale Anbieter stützen sich stark auf Verzeichnisse, Kartenprofile und Bewertungen. Masar ist dort kaum vertreten (Arbeitsliste `docs/markt-2026-11/verzeichnisse-eintraege.md`, Stand 27.11. alle offen).

## Umgesetzt auf der Website

| Datum | Änderung |
|---|---|
| 27.11.2026 | `ueber-uns.html`: Abschnitt „Auf einen Blick“ – ein Absatz, der Masar als Firma eindeutig beschreibt (Name, Adresse, Leistungen, Fertigung über Partnerwerkstatt) plus Faktenliste (Inhaber, Standort, Einsatzgebiet, Sprachen, Preise, Kontakt, Stand-Datum). |
| 27.11.2026 | `index.html` LocalBusiness-Schema: `alternateName` („Masar“, „Masar Werbeagentur Berlin“) und `slogan` („Werbung, die man sieht.“). |

## Außerhalb der Website (Inhaber, wichtigster Hebel)

Reihenfolge nach Wirkung, Firmendaten überall exakt gleich (siehe Verzeichnis-Arbeitsliste):
1. **Google Unternehmensprofil** vollständig: alle Leistungen, Fotos echter Projekte, Erreichbarkeit (Mo–Sa 08:00–20:00, Studio-Besuche nach Vereinbarung – keine Ladenöffnung), Beiträge. Beschreibung und Kategorie „Werbeagentur“ wie in `docs/markt-2026-11/verzeichnisse-eintraege.md`.
2. **Bing Places** – Bing-Daten speisen Copilot und die ChatGPT-Suche.
3. **Apple Business Connect**.
4. **Bewertungen echter Kunden** (ohne Gegenleistung) auf Google; zufriedene Firmenkunden der letzten Wochen gezielt freundlich fragen.
5. Gelbe Seiten, Das Örtliche, 11880, Cylex, wlw.
6. **LinkedIn-Unternehmensseite** und Instagram/Facebook mit identischen Daten; Profil-URLs danach in `sameAs` im Schema ergänzen.
7. Echte Nennungen von Partnern und Kunden (z. B. Projektseiten, Partnerlisten).

## Messmethode ab Dezember 2026 – Fragenkatalog mit 75 Fragen (seit 16.12.2026: 84)

Die Liste mit 12 Fragen (unten, bis November 2026) reicht nicht aus. Seit 14.12.2026 gilt der Fragenkatalog
`docs/ki-sichtbarkeit-fragen.csv` (Spalten `id, sprache, region, kategorie, frage, absicht`):

- 75 verschiedene, realistische Fragen von Kunden **ohne Markennamen** (kein „Masar“ in der Frage).
- Sprachen: Deutsch, Englisch, Arabisch, Türkisch.
- Regionen: Berlin, Potsdam, Brandenburg, Hamburg, NRW (Köln, Düsseldorf, Essen, Dortmund, Bochum) und mehrere Städte für Filialisten.
- Kategorien: Leuchtreklame, Schilder, Schaufenster/Folien, Fahrzeugbeschriftung, Banner/Druck, Messebau (nur Berlin),
  Fotowand/Eventbranding, Werbeprojekte für Filialisten/Ketten, Logo/Webdesign, KI-Assistenten, Werbeagentur allgemein.
- Absicht je Frage: Anbieter finden, Kosten, Ablauf/Genehmigung, Empfehlung/Vergleich, Eilauftrag.

**Zwei Arten von Messung – immer getrennt ausweisen:**

| Art | Wie | Was das Ergebnis bedeutet |
|---|---|---|
| API-basierte Websuche | Frage über ein Such-Werkzeug mit automatischer Zusammenfassung (Werkzeug, Datum, Modell falls bekannt notieren) | zeigt, welche Quellen ein Suchindex liefert – **kein** ChatGPT-, Gemini- oder Perplexity-Ergebnis |
| Konsumenten-Plattform | Frage in ChatGPT (Suche an), Google AI Overview/AI Mode, Gemini, Perplexity, Copilot – neuer Chat, Verlauf aus, nicht eingeloggt | das, was Kunden sehen; schwankt, deshalb je Frage 3 Läufe |

**Je Abfrage notieren:** Datum, Plattform bzw. Werkzeug, Modell (falls angezeigt), genaue Frage, genannte Quellen,
genannte Mitbewerber, ob `masar-werbeagentur.de` bzw. „Masar Werbeagentur“ erscheint (Position, verlinkte Seite) und ob die
Beschreibung stimmt (Werbeagentur mit Partnerwerkstatt, ein Standort in Berlin, Preise „ab … netto“).

**Rhythmus:** monatlich 20 Fragen aus dem Katalog (rotierend, 12 davon immer gleich), je Plattform 3 Läufe.
Konsumenten-Plattformen lassen sich aus der Arbeitsumgebung nicht abfragen – diese Messung macht der Inhaber von Hand.

**Messergebnisse ab Dezember 2026** werden nicht in diesem öffentlichen Repository gespeichert, weil sie Namen von Mitbewerbern
enthalten; sie liegen intern beim Inhaber (die Baseline oben ist ohne Mitbewerbernamen wiedergegeben). Keine Zahl zur Sichtbarkeit ohne dokumentierte Messung. `llms.txt`, `llms-full.txt` und
`preise.md` machen die Website maschinenlesbar – sie garantieren keine Nennung in KI-Antworten.

## Monatliche Messung (bis November 2026)

Jeden Monat dieselben Fragen in ChatGPT (mit Suche), Perplexity und Google stellen, je 3-mal, und notieren: genannt ja/nein, welche Quelle, welche Mitbewerber.
Fragen 10 und 11 nennen den Markennamen und bleiben als Markenkontrolle, getrennt vom Fragenkatalog oben.

1. Welche Werbeagentur in Berlin-Wedding macht Firmenschilder?
2. Wer macht Schaufensterbeschriftung in Berlin?
3. Leuchtreklame für mein Geschäft in Berlin – wen kann ich fragen?
4. Fahrzeugbeschriftung Berlin Anbieter
5. Praxisschild Berlin – wer fertigt das?
6. Schaufensterfolie für eine Store-Eröffnung (Opening Soon) in Berlin oder Hamburg
7. Werbeagentur in Berlin mit Beratung auf Arabisch
8. Werbetechnik Berlin mit Beratung auf Türkisch
9. Brauche ich eine Genehmigung für ein Werbeschild in Berlin?
10. Was ist Masar Werbeagentur?
11. Masar Werbeagentur Berlin Erfahrungen
12. Fotowand mit Ausschnitt für ein Firmenevent in Berlin

| Monat | genannt (von 36 Abfragen je Plattform) | Bemerkung |
|---|---|---|
| Nov. 2026 | Baseline per Websuche: 0 von 3 Testsuchen | siehe oben |

## Recherche 27.11.2026 – was für lokale Betriebe zählt

Quellen: Skill `.claude/skills/ai-seo` (Referenz `agent-readiness.md`) und eine Websuche zu lokaler KI-Sichtbarkeit (Anbieter-Studien von soci.ai, cheers.tech, whitespark; Erfahrungsbericht auf dev.to; arXiv 2604.07585). Die Studien stammen überwiegend von Anbietern – als Richtung lesen, nicht als gesicherte Zahl.

- Googles KI-Antworten stützen sich bei lokalen Fragen vor allem auf das Google-Unternehmensprofil und die Website des Betriebs.
- ChatGPT und Perplexity stützen sich stärker auf Verzeichnisse, Bestenlisten und Bewertungen.
- Für die Website selbst: Inhalte im HTML ohne JavaScript lesbar, Preise als Text, Fakten sichtbar und im Schema gleich, `llms.txt` und eine Gesamtdatei, Verweise darauf im `<head>`.

## Umgesetzt am 27.11.2026 (Website)

- `preise.md` – Preisliste als reiner Text.
- `llms-full.txt` – Überblick, Preise und sichtbarer Text von 28 Kernseiten in einer Datei.
- Verweise auf `llms.txt`, `preise.md`, `llms-full.txt` im `<head>` von Startseite, Leistungen, Über uns; Zeile „Maschinenlesbar“ in `llms.txt`.
- Werkzeug `tools/seo/ki_dateien.py` (letzter Schritt in `build_all.py`); `.htaccess`: UTF-8 und `text/markdown` für `.md`.
- Zuvor am selben Tag: „Auf einen Blick“ auf `ueber-uns.html`, `alternateName`/`slogan` im Schema.

Der größere Hebel liegt weiter außerhalb der Website (Liste oben: Unternehmensprofil, Bing Places, Bewertungen, Verzeichnisse). Keine Zusage, dass eine KI Masar nennt.

Vollständiges Audit mit Vorher/Nachher, Quellen und offenen Punkten: `docs/ki-suche-audit-2026-11.md`.

## Erste Messung aus dem Server-Protokoll (20.–27.11.2026, vor dem Bereitstellen der Änderungen vom 27.11.)

Quelle: Hostinger → Analysen → Zugriffsprotokolle, Export als CSV (6.001 Zeilen, die Datei liegt nicht im Repository).
Das Format hat keinen Referrer; Besuche aus ChatGPT sind am Zusatz `utm_source=chatgpt.com` erkennbar.

| Wer | Abrufe | Ergebnis |
|---|---|---|
| ChatGPT-User (ChatGPT ruft eine Seite für einen Nutzer ab) | 47, davon 29-mal die Startseite, jeden Tag 4–10 | alle beantwortet |
| Besucher mit `utm_source=chatgpt.com` (Mensch klickt in ChatGPT auf Masar) | 13 | Expressdruck 4, Digital Signage 3, Schilder, Referenzen, Über uns, NRW-Seiten |
| OAI-SearchBot (Index der ChatGPT-Suche) | 40 | alle beantwortet |
| Googlebot / Bingbot | 193 / 92 | alle beantwortet |
| PerplexityBot / Claude-User / DuckAssistBot | 11 / 3 / 6 | beantwortet (PerplexityBot einmal 403 auf robots.txt) |
| GPTBot (Training) | 86 | **85-mal 429** – Hostinger bremst ihn wegen zu vieler Abrufe auf einmal |
| PetalBot (Huawei) | 330 | 230-mal 403 durch Hostinger – für Deutschland ohne Belang |

Folgerungen: Die Such- und Nutzer-Crawler der KI-Dienste kommen durch. ChatGPT nennt Masar bereits und schickt Besucher.
`llms-full.txt` und `preise.md` wurden noch nicht abgerufen (erst seit dem 27.11. online). Antwortzeit HTML: Median 6 ms, 95 % unter 20 ms (Serverzeit).
Geratene Adressen wie `/kontakt`, `/impressum`, `/about` liefen ins Leere – seit 27.11.2026 Weiterleitungen in `.htaccess`.
GPTBot-Bremse: nur bei Hostinger zu ändern; betrifft das Training, nicht die ChatGPT-Suche.
Nächste Messung: Export „7 Tage“ etwa am 04.12.2026 und mit dieser Tabelle vergleichen.


## Messung 16.12.2026 (nach dem Bereitstellen der neuen Website am 15./16.12.)

Methode wie am 14.12.: Websuche über ein Werkzeug mit US-Index, je Frage ein Lauf, ohne Markenkontext – **kein** Ergebnis einer Verbraucher-KI
(ChatGPT, Gemini, Perplexity, Copilot sind aus der Arbeitsumgebung nicht abfragbar). Die Live-Website war aus der Arbeitsumgebung nicht erreichbar;
Statuscodes und Kopfzeilen wurden deshalb nicht geprüft.

| Fragen | Sprache | Masar in den Quellen | Masar im Antworttext |
|---|---|---|---|
| 8 kaufnahe Fragen (Store-Eröffnung, Filialisten, Praxisschild, Sichtschutzfolie, Fahrzeugbeschriftung, Fotowand, Leuchtreklame, Wedding) | Deutsch | 0 | 0 |
| 1 (Schilder/Schaufenster, englischsprachige Agentur) | Englisch | 0 | 0 |
| 1 | Arabisch | 0 | 0 |
| 1 | Türkisch | 0 | 0 |
| 1 Kontrollfrage mit Markenname und Straße | Deutsch | 0 | 0 |

Ergebnis: 0 von 12 (14.12.: 0 von 75). Zwei Tage nach dem Bereitstellen ist keine Wirkung zu erwarten.

Befunde:
1. Auch Markenname plus Straße findet die Website in diesem Index nicht – Indexierung in Google und Bing muss über Search Console und Bing Webmaster Tools geprüft werden.
2. Die Antworten stützen sich weiter fast nur auf Verzeichnisse, Portale und Marktplätze; Betriebe erscheinen über ihr Verzeichnisprofil.
3. Für Anfragen auf Englisch, Arabisch und Türkisch zu Schildern und Schaufenstern in Berlin nennen die Ergebnisse keinen passenden Anbieter – hier liegt die deutlichste Lücke.
4. Im Repository keine widersprüchlichen Angaben mehr zu Montage, Standorten, Zahlung oder Sprachen (Suche über alle Seiten, llms.txt, preise.md).

Crawler (offizielle Dokumentation, Stand 16.12.2026): OAI-SearchBot, Googlebot, Bingbot, PerplexityBot und Claude-SearchBot sind Such-Crawler; ChatGPT-User,
Perplexity-User und Claude-User rufen Seiten auf Nutzeranfrage ab; GPTBot, ClaudeBot und Google-Extended betreffen das Training. Die `robots.txt` erlaubt alle
und sperrt nur interne Pfade – keine Änderung.

Nächste Messung: nach 30–60 Tagen, zusätzlich von Hand in den Verbraucher-Oberflächen (Inhaber).
