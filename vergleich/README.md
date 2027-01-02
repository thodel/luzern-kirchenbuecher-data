# Test: gemini-4-argon an Taufbüchern (2. Januar 2027)

20 Aufnahmen (11 Zell, 4 Luthern, 5 Seiten Kallnach), eine Zeile je Taufe (`prompts/kurz.md`), 25 Lesungen (fünf Aufnahmen in zwei Auflösungen), 0.88 $ nach den Preisen von Drittseiten (4 $/20 $ je Million Tokens).
Es gibt keine geprüfte Abschrift. Die Zahlen sind Übereinstimmungen; «am Bild» ist das Urteil von Claude an verkleinerten Aufnahmen, keine Korrektur durch eine Fachperson.

| Vergleich der Nachnamen | ähnlich |
|---|---|
| Luthern, argon gegen Claude, gleiche Seite (4 Aufnahmen, normale Auflösung) | 421/430 (98 %) |
| Kallnach 1815 und 1862–70, argon gegen Claude | 61/63 (97 %) |
| Kallnach 1665, 1715, 1765, argon gegen Claude | 74/94 (79 %) |
| Luthern 124.4 S. 90 gegen das gedruckte Taufbuch: Claude / argon | 103/103 / 99/103 |
| Zell 274.2 S. 64 gegen 274.4 S. 9, argon gegen argon, normal / höchste Auflösung | 26/34 / 31/38 |
| Zell 274.2 S. 70 gegen 274.4 S. 25–26, argon gegen argon | 62/76 (82 %) |

Am Bild (Zell, ungefähr): 274.2 (1834, höchste Auflösung) 1–2 von rund 75 Nachnamen falsch; 274.4 (1834) rund 8 von 38; 273.2 (1675) rund 6 von 76; 273.1 (1622/23) rund 16 von 135.
Im gedruckten Taufbuch 274.4 liest argon das G dieser Hand als B (Greber → Breber/Buber, Gasser → Basser, Gettnau → Bettnau).
Kallnach 1665 und 1765: 10 abweichende Nachnamen liessen sich am Bild entscheiden, alle zugunsten der Claude-Lesung; der Rest ist offen.
Die Zahl der Einträge stimmte auf allen Seiten, für die es eine Claude-Lesung gibt. Auf 273.1 S. 8 steht für April 1623 zweimal der 1. statt des 10.

`AUFLOESUNG=ultra_high scripts/lies_gemini.py …` liest besser als die normale Auflösung (rund 1,3 Rappen mehr je Aufnahme). Auswertung: `scripts/vergleich_leser.py <kallnach-repo> -v`.

## Nachtest mit Namenliste (Taufbuch Zell 274.4)

Liste der häufigsten Familiennamen von Luthern im Prompt (`prompts/namen_zell.txt`), zwei Aufnahmen (S. 9 und 10), höchste Auflösung. Am Bild geprüft: ohne Liste rund 9 falsche Nachnamen, mit Liste rund 10.
Die Liste behebt regelmässige Fehler (Gettnau, Kneubühler, Steiner), zieht aber unklare Namen auf Namen der Liste: richtig gelesenes Koller wird zweimal Heller, Gasser wird Birrer, Künzli wird Stöckli. Solche Fehler fallen nicht auf. **Darum: argon ohne Namenliste verwenden.**
Vier Lesungen mit `res` = `ungueltig_vornamenliste` sind ungültig (die Liste enthielt versehentlich Vornamen). S. 25 und 26 wurden mit Liste nicht gelesen (Kostengrenze). Kosten des Nachtests: 0.34 $, davon 0.15 $ für die ungültigen Lesungen.
