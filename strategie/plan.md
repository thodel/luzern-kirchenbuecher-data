# Plan: Kirchenbücher Kanton Luzern

## Grundsätze
- Ein Repo und eine Seite für den ganzen Kanton, die Pfarrei ist ein Filter. Wer in Luthern getauft wird, heiratet oft in Willisau oder
  Ufhusen; getrennte Seiten würden diese Personen zerschneiden.
- Zusammengeführt wird nur mit Beleg, nie nach dem Namen allein, über Pfarreigrenzen hinweg nur mit genanntem Herkunftsort.
- Ein Leben muss möglich bleiben (Regel `possible` aus Kallnach): Alter der Mutter, Zeitspanne der Geburten, keine doppelte Trauung.
- Keine geprüfte Abschrift, also keine Fehlerquote. Geprüft wird, wo zwei Bücher dasselbe sagen.

## Was in Luzern anders ist
- Katholisch: lateinische Einträge, lateinische Vornamen (Joannes, Josephus, Anna Maria). Zum Vergleich braucht es eine Tabelle
  lateinisch–deutsch; im Text bleibt die Form der Quelle.
- Taufpaten sind meist zwei. Jahrzeit- und Bruderschaftsbücher kommen dazu. Firmbücher nur, wo vorhanden.
- Die Filme sind Graustufenaufnahmen der Genealogical Society of Utah (1975) mit viel Rand: `seiten.py` schneidet das Buch aus.

## Woche für Woche
1. Bilder der Pfarrei holen, nach `~/Downloads/luzern/<pfarrei>/`: entweder PDFs aus dem Digitalen Lesesaal oder
   `python3 scripts/iiif_holen.py <pfarrei>` mit den Manifesten in `config/pfarreien.json`. Tobias startet das Skript selbst; er hat am
   1.1.2027 festgehalten, dass der Abruf über die Manifeste den Vorgaben des Archivs entspricht. Die robots.txt schliesst
   selbsttätige Abrufe durch Claude aus. Das Skript fragt einzeln ab, mit Pause, und hält an, wenn der Server ablehnt.
2. Deckblätter lesen, `config/pfarreien.json` ergänzen, Seiten schneiden, Übersicht ansehen.
3. Zwei bis vier Probeseiten je Buch und Hand, Vorlage anpassen, Aufwand schätzen.
4. Lesen, mit Halt bei 90 % des Wochenkontingents. Reihenfolge: Ehen, Taufen, Sterbefälle, Jahrzeiten.
5. Daten bauen, Tests, Ansicht prüfen, zur Freigabe vorlegen. Erst nach dem Ja veröffentlichen, ohne Seitenbilder.
6. Verknüpfen mit Vernetzte Schweiz.

## Reihenfolge
| Woche | Pfarrei | Stand |
|---|---|---|
| 1.1.2027 | Luthern | 1781–1875 gelesen, dazu Jahrzeitbuch 1850–1867; 1587–1780 und sechs Jahrzeitbücher offen |
| 4.1.2027 | Zell | geplant, sobald Luthern gelesen ist; FA 29/273–275, Kern 273.1–275.6 (1611–1875), siehe `config/pfarreien.json`; PDFs nötig |

## Offen
- Veröffentlichung der Bilder und der Lesungen mit dem Staatsarchiv Luzern klären.
- Reihenfolge nach Zell: Liste aller Pfarreien in `config/alle_pfarreien.json`. Junge Pfarreien mit ihrer Mutterpfarrei planen (Hinweise dort). Nahe liegen die Nachbarn, weil Ehen und Paten dorthin führen.
- Umfang: Eine Pfarrei mit vollständigen Büchern braucht schätzungsweise so viel wie Kallnach (rund 1800 Halbseiten). Das ist ein
  grosser Teil eines Wochenkontingents, grosse Pfarreien brauchen mehr als eine Woche.
