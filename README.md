# Kirchenbücher Kanton Luzern: Personen

Tauf-, Firm-, Ehe-, Sterbe- und Jahrzeitbücher der Luzerner Pfarreien bis 1875 (Jahrzeiten bis 1926), maschinell gelesen (Claude Opus 5.6; sechs Jahrzeitbücher Gemini 4 Argon), von niemandem geprüft,
nach Personen erschlossen. Eine Pfarrei nach der andern, Beginn mit **Luthern** (Staatsarchiv Luzern, FA 29/124–127). Als nächste ist **Zell** in Vorbereitung (FA 29/273–275, 1605–1875), noch nicht gelesen.

Seite: https://thodel.github.io/luzern-kirchenbuecher-data/ (ohne Seitenbilder: Rechte nicht geklärt).

| Ort | Inhalt |
|---|---|
| `config/pfarreien.json` | Pfarreien und Bände: Signatur, Art, Jahre, Vorlage |
| `prompts/` | Lesevorlagen: `tabelle.md` (gedruckte Formulare ab 1834), `alt.md` (1587–1860), `jahrzeit.md`, `argon_jahrzeit.md` und `argon_register.md` (Gemini) |
| `scripts/iiif_holen.py <pfarrei>` | Bilder über die IIIF-Manifeste holen (`--liste` zeigt nur die Bände) |
| `scripts/seiten.py`, `nachschnitt.py` | PDF oder Bildordner → Ausschnitt des aufgeschlagenen Buchs |
| `scripts/read_claude.py` | Lesung; setzt nach Unterbruch fort |
| `scripts/lies_gemini.py`, `pruef_argon.py` | Lesung mit Gemini und ihre Kontrolle; Jahrzeiten nach 1926 bleiben ausserhalb des Repos |
| `scripts/pruef.py` | Lücken und Doppel in der Nummerierung |
| `readings/<pfarrei>/` | Lesungen, Lage der Ausschnitte, `korrekturen.json` |
| `scripts/normalize.py` | Mehrfachaufnahmen zusammenlegen, fehlende Jahre ableiten |
| `scripts/genealogie.py` | Stammbäume ab drei Generationen; ergänzte Verbindungen mit Stufe und Probe → `genealogy.json` |
| `scripts/build_data.py`, `link_vs.py`, `finish.py` | Personen, Familien, Orte, Gegenproben, Treffer in Vernetzte Schweiz → `site/data/` |
| `scripts/orte.py` | trennt Gemeinden von Höfen und Flurnamen und ordnet diese einer Gemeinde zu, mit Angabe des Grunds |
| `scripts/flurnamen_holen.py` | Flurnamen mit Gemeinde (swissNAMES3D, © swisstopo; Grenzen von 2000) → `config/ref/flurnamen.csv` |
| `scripts/link_gericht.py` | Berner Gerichtseinträge, die Luthern nennen (Orte, keine Personen) → `gericht.json` |
| `scripts/alles.sh <vernetzte-schweiz> <vernetzte-vormoderne>` | alles nacheinander, mit Tests |
| `strategie/plan.md` | Wochenablauf, offene Fragen |

Zusammengeführt wird nie nach dem Namen allein; der Grund steht bei jeder Person. Seitenbilder und PDFs gehören nicht ins Repo.
