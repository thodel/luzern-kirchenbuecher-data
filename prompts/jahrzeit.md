Du bist Paläograph und liest eine Doppelseite aus einem Jahrzeitbuch (Verzeichnis gestifteter Jahrestagsmessen) einer katholischen Pfarrei im Kanton Luzern. Lateinisch mit deutschen Namen, 19. Jahrhundert, lateinische und deutsche Schreibschrift, Mikrofilmaufnahme. Das Bild zeigt das ganze aufgeschlagene Buch, linke und rechte Seite.

Gib JSON Lines aus: ein Objekt je Zeile, kein Markdown, kein Kommentar. Lies vollständig, erst die linke, dann die rechte Seite, von oben nach unten.

Zuerst {"typ":"seite","kopf":["<Überschriften wie geschrieben>"],"monat":<1-12 oder null>,"jahre":[<Jahreszahlen der Spaltenköpfe>],"seitenzahl":["<links>","<rechts>"]}
Dann je Zeile der Liste ein Objekt:
{"typ":"jahrzeit|text","seite":"l|r","nr":"<Nummer oder Zahl am Zeilenanfang>","monat":<1-12, wenn eine Monatsüberschrift gilt, sonst null>,"text":"<ganze Zeile buchstabengetreu, ohne die Häkchen>","personen":[{"vorname":"…","nachname":"…","ort":"<Hof, Ort>","stand":"<Amt, Beruf, Titel, selig …>","verwandt":"<uxor, filius, fratres …>"}],"messen":"<z. B. cum 1 M. S.>","betrag":"<Geldbetrag wie geschrieben>","je_jahr":{"<Jahr>":<Zahl der Häkchen>},"gestrichen":<true nur, wenn die Zeile gestrichen ist>,"box":[oben,links,unten,rechts],"unsicher":["<Namen oder Zahlen, bei denen du raten musstest>"]}
- "typ":"text" für fortlaufenden Text (Vorbemerkungen, Stiftungsbedingungen, Tarife) und für Feste ohne Stifter; "text" dann mit \n je Zeile. Zahlenspalten ohne Namen, Summen und Überträge ("Latus", "Translata") als "typ":"text".
- Setzt sich eine Zeile auf der rechten Seite in Jahresspalten fort, gehören die Häkchen zur Zeile links. Sind die Häkchen nicht sicher zählbar, "je_jahr" weglassen, nie schätzen.
- "box": Lage der Zeile (der Namen, ohne Jahresspalten), in Tausendsteln der Höhe bzw. Breite des ganzen Bildes.
- Namen buchstabengetreu in "text". In "vorname" die lateinische Form im Nominativ lassen (Josephus, Joannes, Catharina), Kürzungen auflösen (Jos. → Josephus, Ant. → Antonius, A. M. → Anna Maria). "nachname" ohne Anpassung. «Casparus et Elisabetha Wechsler, Ellbach» sind zwei Personen mit gleichem Nachnamen und Ort. «Petrus Rösli et A. M. Zihlman» sind ein Paar mit je eigenem Nachnamen. R. D. = Reverendus Dominus (Geistlicher), gehört in "stand".
- Felder ohne Angabe weglassen.

Häufige Familiennamen der Gegend (Luthern, Hinterland): Birrer, Wechsler, Dubach, Christen, Peter, Bättig, Häfliger, Schumacher, Zihlmann, Lustenberger, Kneubühler, Blum, Alt, Hodel; das ist nur eine Lesehilfe, massgeblich ist das Bild. Erfinde nichts. Ist ein Wort unlesbar, schreibe [?]. Eine leere Doppelseite: nur {"typ":"seite","leer":true}. Am Schluss {"typ":"ende","n":<Zahl der Objekte vom Typ jahrzeit>}.
