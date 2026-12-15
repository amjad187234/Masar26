<?php
/**
 * Vorlage für die SMTP-Zugangsdaten des Kontaktformulars.
 *
 * SO WIRD SIE BENUTZT
 * 1. Im Hostinger-Dateimanager eine Kopie dieser Datei anlegen und
 *    kontakt-config.php nennen (im selben Ordner wie kontakt.php).
 * 2. Benutzername und Passwort des Postfachs eintragen.
 * 3. Speichern. Mehr ist nicht nötig – kontakt.php erkennt die Datei
 *    automatisch und verschickt ab dann über das Postfach.
 *
 * WICHTIG
 * Die fertige kontakt-config.php gehört NICHT ins Git-Repository und wird
 * dort auch bewusst ignoriert. Sie wird nur direkt auf dem Server angelegt,
 * damit das Passwort nirgendwo sonst auftaucht.
 */

return [
    // SMTP-Server des Postfachs (bei Hostinger üblicherweise smtp.hostinger.com)
    'host'   => 'smtp.hostinger.com',

    // 465 mit 'ssl' oder 587 mit 'tls'
    'port'   => 465,
    'secure' => 'ssl',

    // Vollständige E-Mail-Adresse des Postfachs und dessen Passwort
    'user'   => 'website@masar-werbeagentur.de',
    'pass'   => 'HIER-DAS-POSTFACH-PASSWORT-EINTRAGEN',

    // Absenderadresse; muss zum Postfach oben passen
    'from'   => 'website@masar-werbeagentur.de',

    // ── Anfragen-Übersicht /admin/anfragen.php ──
    // Zeile auf /admin/anfragen.php erzeugen lassen (Einrichtung) und hier einfügen:
    // 'admin_pass_hash' => '$2y$10$…',

    // ── Telegram-Benachrichtigung (optional, ohne personenbezogene Daten) ──
    // Token von @BotFather, Chat-ID über /admin/anfragen.php → Einstellungen → „Chat-ID suchen“
    // 'telegram_token' => '123456789:ABC…',
    // 'telegram_chat'  => '123456789',

    // ── Zeitplan cron.php (Erinnerungs-E-Mail 24 h vor dem Termin, IndexNow, Telegram-Berichte) ──
    // Eigener geheimer Schlüssel, mindestens 24 Zeichen – /admin/anfragen.php → Einstellungen schlägt einen vor
    // und zeigt danach den fertigen Cronjob-Befehl. Ohne cron_key gilt weiter der aus dem Telegram-Token abgeleitete Schlüssel.
    // 'cron_key' => 'HIER-EINEN-LANGEN-ZUFAELLIGEN-SCHLUESSEL-EINTRAGEN',

    // ── Vorschau/Staging – NUR in der Konfiguration einer Vorschau-Kopie, nie auf der Live-Website ──
    // 'vorschau' => true,   // keine E-Mail, kein Telegram, kein IndexNow (alles wird nur unterdrückt, nicht gesendet)

    // ── Private Kalkulation /admin/kalkulation.php – eigene Werte nur hier eintragen, nie ins Repository ──
    // 'kalk_zielmarge_prozent'    => <eigener Wert>,   // Zielmarge in Prozent (Startwert für neue Kalkulationen)
    // 'kalk_warnschwelle_prozent' => <eigener Wert>,   // darunter erscheint ein deutlicher Warnhinweis

    // ── KI-Chatbot-Generator (Versuch) ──
    // Ohne Schlüssel bleibt der Generator auf der Website unsichtbar. Schlüssel aus der Anthropic Console;
    // dort zusätzlich ein monatliches Ausgabenlimit setzen. Prüfung: /admin/ki-check.php
    // 'anthropic_key'       => 'sk-ant-…',
    // 'ki_generator_budget' => 10,                  // Obergrenze je Monat (ca. Euro), danach pausiert der Generator
    // 'ki_generator_model'  => 'claude-haiku-5-5',  // günstigstes Modell (Standard); erlaubt: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5
    // 'ki_generator_aus'    => true,                // Notschalter
];
