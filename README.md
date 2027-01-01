# Kirchenbücher Kanton Luzern: Personen

Tauf-, Ehe-, Sterbe- und Jahrzeitbücher der Luzerner Pfarreien bis 1875, maschinell gelesen und nach Personen erschlossen. Eine Pfarrei
pro Woche, Beginn mit Luthern. Aufbau und Regeln wie bei den Kirchenbüchern von Trub und Kallnach.

**Stand 1.1.2027:** Von Luthern liegen 19 Bände vor (1587–1875, dazu Jahrzeitbücher ab 1502). Gelesen wird zuerst das
Jahrzeitbuch 1850–1867 (FA 29/127.3). Nicht vorhanden: FA 29/126.2 bis 126.4. Noch nichts veröffentlicht.

| Ort | Inhalt |
|---|---|
| `config/pfarreien.json` | Pfarreien und Bände: Signatur, Art, Jahre, Vorlage, Stand |
| `prompts/` | Lesevorlagen je Buchart (bisher `jahrzeit.md`) |
| `scripts/seiten.py` | PDF des Lesesaals → Ausschnitt des aufgeschlagenen Buchs |
| `scripts/read_claude.py` | Lesung; setzt nach Unterbruch fort |
| `readings/<pfarrei>/` | Lesungen und Lage der Ausschnitte |
| `strategie/plan.md` | Wochenablauf, Datenmodell, offene Fragen |

Die Bilder liegen nicht im Repo.
