# Anleitung: Google Search Console und Bing Webmaster Tools

Stand 16.12.2026. Beide Dienste sind kostenlos. Sie zeigen, mit welchen Suchbegriffen die Website gefunden wird,
welche Seiten im Index sind und ob es Fehler gibt. Bing ist zusätzlich wichtig, weil Copilot und die ChatGPT-Suche
Bing-Daten nutzen. Dauer: zusammen etwa 20 Minuten, einmalig.

Die Website ist dafür schon vorbereitet: `sitemap.xml`, `robots.txt` und IndexNow sind vorhanden. Es fehlt nur die
Bestätigung, dass die Domain Ihnen gehört – das kann nur der Inhaber.

## Teil 1 – Google Search Console

1. https://search.google.com/search-console öffnen und mit dem Google-Konto anmelden, das auch das
   Google-Unternehmensprofil verwaltet.
2. „Property hinzufügen“ → linke Variante **„Domain“** wählen → `masar-werbeagentur.de` eintragen (ohne https, ohne www) → „Weiter“.
3. Google zeigt einen **TXT-Eintrag** (beginnt mit `google-site-verification=`). Auf „Kopieren“ klicken. Das Fenster offen lassen.
4. In einem neuen Tab Hostinger öffnen: hPanel → **Domains** → `masar-werbeagentur.de` → **DNS / Nameserver** → „DNS-Einträge verwalten“.
5. Neuen Eintrag anlegen: Typ **TXT**, Name **@**, Inhalt = der kopierte Text, TTL unverändert → „Eintrag hinzufügen“.
   Vorhandene Einträge nicht ändern und nicht löschen.
6. Zurück zu Google → „Bestätigen“. Klappt es nicht sofort: 10–30 Minuten warten und erneut klicken (selten bis zu einem Tag).
7. Links im Menü **„Sitemaps“** → `sitemap.xml` eintragen → „Senden“. Status soll „Erfolgreich“ zeigen.
8. Oben im Suchfeld **„URL-Prüfung“** nacheinander diese Adressen eingeben und jeweils „Indexierung beantragen“ klicken:
   - `https://masar-werbeagentur.de/`
   - `https://masar-werbeagentur.de/advertising-agency-berlin.html`
   - `https://masar-werbeagentur.de/werbeagentur-berlin-arabisch.html`
   - `https://masar-werbeagentur.de/reklam-ajansi-berlin.html`
   - `https://masar-werbeagentur.de/website-handwerker-berlin.html`

Danach einmal im Monat ansehen: **Leistung** (Suchanfragen, Klicks, Länder) und **Seiten** (was nicht indexiert ist und warum).
Die ersten Zahlen erscheinen nach zwei bis drei Tagen.

## Teil 2 – Bing Webmaster Tools

1. https://www.bing.com/webmasters öffnen und anmelden (Microsoft-, Google- oder Facebook-Konto).
2. **„Import from Google Search Console“** wählen, mit demselben Google-Konto bestätigen, `masar-werbeagentur.de` anhaken → „Importieren“.
   Damit sind Bestätigung und Sitemap übernommen – kein weiterer DNS-Eintrag nötig.
3. Falls der Import nicht angeboten wird: „Website manuell hinzufügen“ → `https://masar-werbeagentur.de` → Methode **CNAME/DNS** wählen
   und den angezeigten Eintrag wie in Teil 1, Schritt 4–5 bei Hostinger anlegen.
4. Menü **„Sitemaps“** prüfen: `https://masar-werbeagentur.de/sitemap.xml` soll dort stehen, sonst „Sitemap übermitteln“.
5. Menü **„IndexNow“**: Hier erscheinen die Meldungen, die die Website selbst sendet (über `cron.php`). Nichts einzustellen – nur ansehen, ob Einträge ankommen.

## Was danach zu melden ist

Bitte kurz Bescheid geben, sobald beide Zugänge stehen. Dann lassen sich aus den Zahlen (Suchanfragen, Länder, Sprachen)
die nächsten Schritte ableiten – zum Beispiel, ob die englische, arabische und türkische Seite gefunden werden.

## Sicherheit

- Keine Passwörter weitergeben; die Bestätigung läuft nur über den DNS-Eintrag.
- Der TXT-Eintrag ist kein Geheimnis und darf dauerhaft stehen bleiben. Wird er gelöscht, verliert Google die Bestätigung.
- Niemandem „Inhaber“-Rechte in der Search Console geben, den Sie nicht kennen. E-Mails, die für die Eintragung Geld verlangen, sind nicht von Google oder Microsoft.
