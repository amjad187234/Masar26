"""Widerrufsbelehrungen und Muster-Widerrufsformular für Verbraucher – getrennt nach Vertragsart.

Eine Quelle für Angebot/Begleittext (angebot.py) und AGB § 8 (apply_agb_widerruf.py).
  - WARE : Kaufvertrag / Lieferung von Waren (ohne Anbringen/Montage)
  - WERK : Werk-/Dienstleistungen (Gestaltung, Anbringen, Montage)
  - Hinweis „kein Widerrufsrecht“ für nach Kundenvorgaben gefertigte Waren ohne Montage (§ 312g Abs. 2 Nr. 1 BGB).

ABGLEICH (15.12.2026): Wortlaut Wort für Wort mit den vom Inhaber bereitgestellten Abrufen von
  https://www.gesetze-im-internet.de/bgbeg/art_253anlage_1.html  (Anlage 1 zu Art. 246a § 1 Abs. 2 S. 2 EGBGB, Muster Widerrufsbelehrung,
  BGBl. I 2013, S. 3663–3664, mit Gestaltungshinweisen 1–6) und …/art_253anlage_2.html (Anlage 2, Muster-Widerrufsformular, BGBl. I 2013, S. 3665).
Ausgefüllt wurden nur die vorgesehenen Platzhalter:
  [1] Fristbeginn – WERK: „des Vertragsabschlusses.“ (Hinweis 1 a); WARE: „an dem Sie oder ein von Ihnen benannter Dritter, der nicht der
      Beförderer ist, die Waren in Besitz genommen haben bzw. hat.“ (Hinweis 1 b)
  [2] Name, Anschrift, Telefonnummer, E-Mail-Adresse (Hinweis 2)
  [3] Online-Widerrufsfunktion (Hinweis 3): entfällt – gilt nur, wenn der Unternehmer verpflichtet ist, eine Funktion bereitzustellen; Verträge
      schließt Masar nicht über eine Online-Benutzeroberfläche, sondern per Angebot (E-Mail/PDF). Einschätzung, vom Anwalt zu bestätigen.
  [4] Hinweis 4 (Rückzahlung verweigern, bis Waren zurück) – bei WARE enthalten (Masar bietet keine Abholung durch den Käufer an)
  [5] Hinweis 5 (Waren) – bei WARE: Rücksendung an Masar, „Sie tragen die unmittelbaren Kosten der Rücksendung der Waren.“, Wertverlust-Satz
  [6] Hinweis 6 (Dienstleistungen) – bei WERK: Text mit „Dienstleistungen“, übrige Varianten gestrichen
Nicht amtlicher Zusatz (kein Teil der Muster): Hinweistext zu individuell gefertigten Waren und die Bestätigung des Beginns vor Fristende
(ANKREUZ, § 356 Abs. 4 BGB) – sie stehen getrennt von der Belehrung.
Offen für den Anwalt: ob Verträge über Anbringen/Montage (Werkvertrag) mit dem Muster für Dienstleistungen (Hinweise 1 a und 6) richtig belehrt werden.
"""

KONTAKT = 'Masar Werbeagentur, Amjad Alblili, Bristolstraße 19E, 13349 Berlin, Telefon 0178 514 3918, E-Mail info@masar-werbeagentur.de'
ARTEN = ('ware', 'werk')
AMTLICH_ABGEGLICHEN = True   # 15.12.2026 mit Anlage 1 und 2 (Abrufe des Inhabers) abgeglichen

_H = 'h'; _P = 'p'

_FRIST_WERK = ' des Vertragsabschlusses.'
_FRIST_WARE = ', an dem Sie oder ein von Ihnen benannter Dritter, der nicht der Beförderer ist, die Waren in Besitz genommen haben bzw. hat.'

_AUSUEBEN = (f'Um Ihr Widerrufsrecht auszuüben, müssen Sie uns ({KONTAKT}) mittels einer eindeutigen Erklärung (z. B. ein mit der Post versandter '
             'Brief oder eine E-Mail) über Ihren Entschluss, diesen Vertrag zu widerrufen, informieren. Sie können dafür das beigefügte '
             'Muster-Widerrufsformular verwenden, das jedoch nicht vorgeschrieben ist.')
_WAHRUNG = 'Zur Wahrung der Widerrufsfrist reicht es aus, dass Sie die Mitteilung über die Ausübung des Widerrufsrechts vor Ablauf der Widerrufsfrist absenden.'
_FOLGEN = ('Wenn Sie diesen Vertrag widerrufen, haben wir Ihnen alle Zahlungen, die wir von Ihnen erhalten haben, einschließlich der Lieferkosten '
           '(mit Ausnahme der zusätzlichen Kosten, die sich daraus ergeben, dass Sie eine andere Art der Lieferung als die von uns angebotene, '
           'günstigste Standardlieferung gewählt haben), unverzüglich und spätestens binnen vierzehn Tagen ab dem Tag zurückzuzahlen, an dem die '
           'Mitteilung über Ihren Widerruf dieses Vertrags bei uns eingegangen ist. Für diese Rückzahlung verwenden wir dasselbe Zahlungsmittel, '
           'das Sie bei der ursprünglichen Transaktion eingesetzt haben, es sei denn, mit Ihnen wurde ausdrücklich etwas anderes vereinbart; '
           'in keinem Fall werden Ihnen wegen dieser Rückzahlung Entgelte berechnet.')
_H4 = ('Wir können die Rückzahlung verweigern, bis wir die Waren wieder zurückerhalten haben oder bis Sie den Nachweis erbracht haben, dass Sie '
       'die Waren zurückgesandt haben, je nachdem, welches der frühere Zeitpunkt ist.')
_H5A = ('Sie haben die Waren unverzüglich und in jedem Fall spätestens binnen vierzehn Tagen ab dem Tag, an dem Sie uns über den Widerruf dieses '
        'Vertrags unterrichten, an Masar Werbeagentur, Bristolstraße 19E, 13349 Berlin, uns zurückzusenden oder zu übergeben. Die Frist ist gewahrt, '
        'wenn Sie die Waren vor Ablauf der Frist von vierzehn Tagen absenden.')
_H5B = 'Sie tragen die unmittelbaren Kosten der Rücksendung der Waren.'
_H5C = ('Sie müssen für einen etwaigen Wertverlust der Waren nur aufkommen, wenn dieser Wertverlust auf einen zur Prüfung der Beschaffenheit, '
        'Eigenschaften und Funktionsweise der Waren nicht notwendigen Umgang mit ihnen zurückzuführen ist.')
_H6 = ('Haben Sie verlangt, dass die Dienstleistungen während der Widerrufsfrist beginnen sollen, so haben Sie uns einen angemessenen Betrag zu '
       'zahlen, der dem Anteil der bis zu dem Zeitpunkt, zu dem Sie uns von der Ausübung des Widerrufsrechts hinsichtlich dieses Vertrags '
       'unterrichten, bereits erbrachten Dienstleistungen im Vergleich zum Gesamtumfang der im Vertrag vorgesehenen Dienstleistungen entspricht.')

WERK = [(_H, 'Widerrufsbelehrung'), (_H, 'Widerrufsrecht'),
        (_P, 'Sie haben das Recht, binnen vierzehn Tagen ohne Angabe von Gründen diesen Vertrag zu widerrufen.'),
        (_P, 'Die Widerrufsfrist beträgt vierzehn Tage ab dem Tag' + _FRIST_WERK),
        (_P, _AUSUEBEN), (_P, _WAHRUNG),
        (_H, 'Folgen des Widerrufs'), (_P, _FOLGEN), (_P, _H6)]

WARE = [(_H, 'Widerrufsbelehrung'), (_H, 'Widerrufsrecht'),
        (_P, 'Sie haben das Recht, binnen vierzehn Tagen ohne Angabe von Gründen diesen Vertrag zu widerrufen.'),
        (_P, 'Die Widerrufsfrist beträgt vierzehn Tage ab dem Tag' + _FRIST_WARE),
        (_P, _AUSUEBEN), (_P, _WAHRUNG),
        (_H, 'Folgen des Widerrufs'), (_P, _FOLGEN + ' ' + _H4), (_P, _H5A), (_P, _H5B), (_P, _H5C)]

KEIN_WIDERRUF = ('Kein Widerrufsrecht: Bei diesem Vertrag über die Lieferung von Waren, die nach Ihren Vorgaben individuell gefertigt werden und '
                 'nicht vorgefertigt sind (z. B. bedruckte oder beschriftete Produkte), besteht kein Widerrufsrecht (§ 312g Abs. 2 Nr. 1 BGB). '
                 'Das gilt nicht, wenn wir die Waren für Sie anbringen oder montieren lassen; dann schließen wir einen Werkvertrag.')

TITEL = {
    'ware': 'Widerrufsbelehrung – Lieferung von Waren',
    'werk': 'Widerrufsbelehrung – Werk- und Dienstleistungen (Gestaltung, Anbringen, Montage)',
}

# Muster-Widerrufsformular (Anlage 2): ein Wortlaut für alle Vertragsarten, „Unzutreffendes streichen“
FORMULAR_UEBERSCHRIFT = 'Muster-Widerrufsformular'
FORMULAR_EINLEITUNG = '(Wenn Sie den Vertrag widerrufen wollen, dann füllen Sie bitte dieses Formular aus und senden Sie es zurück.)'
FORMULAR = [
    'An: ' + KONTAKT,
    'Hiermit widerrufe(n) ich/wir (*) den von mir/uns (*) abgeschlossenen Vertrag über den Kauf der folgenden Waren (*)/die Erbringung der folgenden Dienstleistung (*)',
    'Bestellt am (*)/erhalten am (*)',
    'Name des/der Verbraucher(s)',
    'Anschrift des/der Verbraucher(s)',
    'Unterschrift des/der Verbraucher(s) (nur bei Mitteilung auf Papier)',
    'Datum',
    '(*) Unzutreffendes streichen.',
]

# nicht amtlich: Bestätigung des Beginns vor Ablauf der Widerrufsfrist (§ 356 Abs. 4 BGB), steht außerhalb der Belehrung
ANKREUZ = ('Ich verlange ausdrücklich, dass Masar Werbeagentur vor Ende der Widerrufsfrist mit der Ausführung beginnt. Mir ist bekannt, dass ich bei einem '
           'Widerruf einen angemessenen Betrag für die bis dahin erbrachten Leistungen zahlen muss und dass mein Widerrufsrecht erlischt, '
           'wenn der Vertrag vollständig erfüllt ist.')


def belehrung(art, individuell=False):
    """Liste (Art, Text); Art 'h' = Überschrift, 'p' = Absatz. Für individuell gefertigte Waren nur der Hinweis ohne Widerrufsrecht."""
    if art == 'ware' and individuell:
        return [(_P, KEIN_WIDERRUF)]
    return {'ware': WARE, 'werk': WERK}[art]


def formular(art, individuell=False):
    """Zeilen des Muster-Widerrufsformulars (leer, wenn kein Widerrufsrecht besteht)."""
    return [] if (art == 'ware' and individuell) else FORMULAR
