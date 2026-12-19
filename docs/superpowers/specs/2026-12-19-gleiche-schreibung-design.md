# Gleiche Schreibung, verschiedene Wörter (arm/Arm)

## Warum

Das Wörterbuch kann heute pro Schreibung nur einen Eintrag führen. Die Datenbank erzwingt `normalized_lemma UNIQUE`, und die Normalisierung kennt keine Groß- und Kleinschreibung. Dadurch fehlen Wörter, die Kinder brauchen:

- arm (wenig Geld) neben der Arm
- weg (fort) neben der Weg. Das fehlt im Grundwortschatz NRW.
- laut/der Laut, morgen/der Morgen, der Einer (Mathe)/einer
- und andere aus der BildWort-Liste: laden, lokal, orange, oval, paar, perfekt, schaden, kosten, Gold, Silber, fossil, deutsch, verfahren, vergehen, verhalten

Groß- und Kleinschreibung sind ein Lernziel. Dass Kinder beide Wörter nebeneinander sehen, ist deshalb ein Gewinn.

## Ziele

- Zwei Einträge dürfen dieselbe normalisierte Schreibung haben, wenn sich ihr Lemma in Groß- und Kleinschreibung unterscheidet und die Wortart verschieden ist.
- Eine Suche nach „arm“ führt auf eine Auswahl mit beiden Einträgen. Die Auswahl zeigt Wortart, Artikel und Kurzerklärung. Sie springt nicht still auf einen der beiden.
- Jede Wortseite verweist auf das gleich geschriebene andere Wort („Gleiche Schreibung: arm, Adjektiv“).
- Das gilt in der Serverfassung und in der Offline-/PWA-Fassung.

## Was es nicht wird

- Keine Bedeutungs-Varianten mit gleicher Wortart und gleicher Schreibung, also nicht die Bank (Sitz) neben der Bank (Geld). Das bleibt ein Eintrag mit einer Bedeutung.
- Keine Lemmata mit Klammerzusatz wie „arm (wenig Geld)“.
- Ausgeschlossen ist, dass ein vorhandener Link `/word/<lemma>` auf einen anderen Eintrag zeigt als bisher.

## Ansätze

1. **Homographen über die exakte Schreibung (gewählt).** Das Lemma ist schon heute die Identität: `/word/<lemma>`, Beziehungen (`target_lemma`), Wortlisten und `get_word_by_lemma` arbeiten exakt und unterscheiden Groß- und Kleinschreibung. Nur Suche, Import-Duplikatprüfung, Dateinamen und die Datenbank-Einschränkung setzen eine Schreibung mit einem Eintrag gleich. Diese Stellen werden angepasst.
2. **Klammerzusatz im Lemma** („arm (wenig Geld)“). Das braucht keinen Code, macht aber Suche, Lemma-Anzeige und Beziehungen unsauber und widerspricht dem Lernziel. Der Ansatz wurde verworfen.
3. **Ein Eintrag mit mehreren Bedeutungen.** Das passt nicht, weil Wortart, Grammatik und Rechtschreibkategorien verschieden sind. Der Ansatz wurde verworfen.

## Festlegungen

- **Datenbank:** `lemma` bleibt `UNIQUE`, und `normalized_lemma` ist nicht mehr `UNIQUE`, aber weiter indiziert. Eine bestehende Datenbank wird beim App-Start migriert. Dabei wird die Tabelle neu aufgebaut, und die IDs bleiben erhalten.
- **Import** (`import_words.py`):
  - Gleiches exaktes Lemma zweimal ist ein Fehler, wie bisher.
  - Gleiche normalisierte Schreibung mit anderem Lemma ist erlaubt, wenn die Wortart verschieden ist.
  - Bei gleicher Wortart bleibt es ein Fehler.
  - Das Update eines Eintrags sucht über das exakte Lemma.
- **Dateinamen:** Der Eintrag, der zuerst da war, behält `<slug>.json`. Der zweite heißt `<slug>-<wortart>.json` (`arm-adjektiv.json`).
- **Mediendateien:** Für den zweiten Eintrag heißen sie `<lemma>-<Wortart>.webp/.mp3` (`arm-Adjektiv.webp`). So kollidieren sie nicht auf Dateisystemen ohne Groß- und Kleinschreibung. Der Audit akzeptiert beide Muster.
- **Suche (Server):**
  - Gibt es mehrere Treffer für die normalisierte Schreibung, kommt eine Auswahlseite.
  - Bei genau einem Treffer wird wie bisher direkt weitergeleitet.
  - Die Autovervollständigung zeigt alle exakten Treffer.
  - Fehlschreibungen und Formen bleiben bei einem Treffer.
- **Offline:** `search()` im Template leitet bei mehreren exakten Treffern auf die Suchseite statt auf ein Wort. Die Wortseite bekommt denselben Hinweis wie im Web.
- **Inhalte:** Die Gruppe-B-Wörter und „weg“ werden danach als eigene Einträge geschrieben und geprüft. Sie bekommen ihre BildWort-IDs, und „weg“ bekommt `grundwortschatz_nrw`.

## Dem Umsetzer überlassen

Wie die Auswahl- und Hinweisboxen gestaltet sind, entscheidet der Umsetzer im vorhandenen Stil. Er schreibt auch die Testdaten.
