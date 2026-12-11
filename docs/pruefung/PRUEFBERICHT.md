# Prüfbericht: Wortdaten des Grundschulwörterbuchs

Stand: 11.12.2026 · geprüft: alle 5.819 Dateien in `data/import_words/`

## Kurzfassung

- **Technisch** lassen sich alle Dateien einlesen; alle Pflichtfelder sind vorhanden. Es gibt aber systematische Datenfehler, vor allem bei den Fehlschreibungen (richtiges Wort als „Fehler“, andere echte Wörter als „Fehler“, kyrillische Buchstaben).
- **Rechtschreibstrategien:** 2.697 von 5.819 Einträgen (46 %) sind inhaltlich beanstandet oder wegen der neuen Kategorien anzupassen, davon **617 mit hoher Priorität**: Dort steht etwas fachlich Falsches, das Kinder so lernen würden (z. B. „Apfel hat ein doppeltes p“, „gleich mit stummem h“, „breit endet auf d“).
- Die Fehler sind **nicht zufällig**, sondern kommen aus der Erzeugung: Der Gemini-Prompt kennt eure Regeln nur grob, eine Skript-Heuristik setzt „Verlängerungswort“ falsch, und beim Import wird nur geprüft, ob eine Kategorie zur erlaubten Liste gehört, nicht ob sie zum Wort passt.
- Für jeden beanstandeten Eintrag liegt ein **Korrekturvorschlag** vor (Kategorien + neuer Strategietext). Noch ist **nichts an den JSON-Dateien geändert**.

## Prüfgrundlage

FRESCH mit den Abweichungen der Schule:

| Kategorie | Regel |
|---|---|
| Mitsprechwort | lautgetreu, kein anderes Phänomen; nicht mit anderen Kategorien kombiniert |
| Verlängerungswort | **nur** b/d/g am Wort- bzw. Bausteinende (Hund → Hunde, König → Könige, Hand|schuh). Nicht bei -ng/-ung, nicht bei p/t/k, nicht bei Doppelkonsonant oder ß am Ende |
| Ableitungswort | ä/äu von a/au, Stammerhalt (fährt → fahren) |
| Wort mit Kürzezeichen | eigene Kategorie (Abweichung von FRESCH): Doppelkonsonant/ck/tz nach kurzem Vokal **innerhalb eines Bausteins**. An der Bausteingrenze (Fahr|rad, ab|biegen, ver|raten) ist es kein Kürzezeichen, sondern ein Bausteinwort |
| Bausteinwort | Zusammensetzungen **und** Wörter mit Vor-/Nachsilben |
| Merkwort mit ie | bewusst als Merkwort geführt (Abweichung), nur bei echtem ie (nicht ei) |
| Merkwort mit Dehnungs-h | Vokal + h vor l/m/n/r; das silbentrennende h (gehen) ist kein Dehnungs-h |
| Merkwort mit ß / V / Qu / doppeltem Vokal | nur, wenn der Buchstabe wirklich im Wort steht (ss ≠ ß, ei ≠ ie, ä/äu ≠ doppelter Vokal) |
| Merkwort mit X | x **und chs, wenn es „ks“ gesprochen wird** (Fuchs, wachsen, sechs); nicht bei ch|s an der Bausteingrenze (Buchstabe, Geruchssinn) |
| Merkwort mit ä | **neue Kategorie:** ä, das sich nicht von einem a-Wort ableiten lässt (Säge, Käfer, Bär, Märchen, spät) |
| silbentrennendes h | gehen, Ruhe: Mitsprechwort, kein Dehnungs-h |
| Grundsatz | alle für Kinder wichtigen Phänomene werden gesetzt; der Text erklärt vor allem das schwierigste |
| Fremdwörter | nur zutreffende Kategorien; Text sagt kindgerecht „Wort aus einer anderen Sprache, merken“ |

## Ergebnis Rechtschreibstrategien

Geprüft wurde jeder Eintrag einzeln (Kategorie und Strategietext). Nach den Entscheidungen zu ä und chs wurden alle 389 Wörter mit ä oder chs ein zweites Mal geprüft (163 Änderungen, davon 105 neu „Merkwort mit ä“ und 32 „Merkwort mit X“ wegen chs). Die Zahlen unten beziehen sich auf die erste Prüfung.

| Priorität | Anzahl | Bedeutung |
|---|---:|---|
| hoch | 612 | fachlich falsch, Kind lernt Falsches |
| mittel | 1.464 | Kategorie falsch oder fehlt, Text weitgehend in Ordnung |
| niedrig | 561 | Stil, Länge, Grenzfall |
| **gesamt** | **2.637** | von 5.819 Einträgen |

| Problemtyp (Mehrfachnennung) | Anzahl |
|---|---:|
| Kategorie falsch gesetzt | 1.424 |
| Strategietext fachlich falsch | 1.012 |
| wichtige Kategorie fehlt | 637 |
| Text erklärt eine andere Strategie als die Kategorie | 290 |
| didaktisch ungeeignet (zu lang, Fachbegriffe, Tippfehler) | 272 |

Häufigste Kategorie-Korrekturen in den Vorschlägen:

| entfernt | Anzahl | ergänzt | Anzahl |
|---|---:|---|---:|
| Ableitungswort | 525 | Bausteinwort | 746 |
| Verlängerungswort | 450 | Mitsprechwort | 478 |
| Merkwort mit ie | 151 | Verlängerungswort | 162 |
| Wort mit Kürzezeichen | 128 | Merkwort mit Dehnungs-h | 80 |
| Merkwort mit doppeltem Vokal | 125 | Wort mit Kürzezeichen | 64 |
| Merkwort mit Dehnungs-h | 111 | Merkwort mit ie | 47 |
| Merkwort mit V | 109 | Ableitungswort | 44 |

### Typische Fehlermuster

1. **„Verlängerungswort“ viel zu oft.** Systematisch bei allen -ung- und -ng-Wörtern (Zeitung, Ring, lang, jung – 291 Fälle), außerdem bei Auslaut t/k/f/s (alt, Luft, Haus, krank) und Doppelkonsonant (Ball, Fluss). Umgekehrt fehlt es bei echten Fällen in Zusammensetzungen (Landkarte, Laubfrosch, Standort) und bei -ig (farbig, traurig), oder es ist gesetzt, aber der Text verlängert gar nicht.
2. **„Verlängern“ statt „Ableiten“.** kalt → Kälte, warm → Wärme, Blatt → Blätter werden als Verlängern erklärt.
3. **„Ableitungswort“ als Sammelkategorie.** Bei bloßen Nachsilben (-ung, -heit, -lich, -er, -chen) steht Ableitungswort statt Bausteinwort; bei Vorsilben er-/ent-/ver- fehlt Bausteinwort durchgängig.
4. **Merkwort-Kategorien ohne den Buchstaben.**
   - „ie“ bei ei-Wörtern (allein, Bein, gleich, Zeichen, Polizei)
   - „doppelter Vokal“ bei ä/ö/ü/au/eu/ai/ou (Bär, Kapitän, Hai, Couch)
   - „V“ bei Fremdwörtern ohne v (Balkon, Clown, Chat, Hobby, Yoga)
   - „ß“ bei s/ss (Gas, Fluss, Tschüss)
   - „X“ bei Wörtern ohne x (Akzeptanz, Charakter)
5. **Silbentrennendes h als Dehnungs-h** (gehen, sehen, stehen, Ruhe, Mühe), teils mit erfundenem h (gleich, aufhängen, behutsam).
6. **Falsche Lautbeschreibungen.**
   - vertauschte Vokallänge (Biber „kurzes i“, Mut „kurz“, halten „lang“)
   - erfundene Doppelkonsonanten (Apfel „pp“, Mütze „tt“, Tinte „nn“, Gipfel „pp“)
   - „Du hörst zwei t“ bei Kürzezeichen-Wörtern
   - „Am Ende hörst du ein d“ bei Hund-Wörtern
   - Unsinnsbegriffe wie „Dehnungs-ei“, „weiches t“
7. **Falsche Herleitungen und Silbentrennungen** (leuchten ← Licht, Frieden ← froh, „Gefähren“; Blätt-ter, Mü-ll, ängs-tlich, Zuk-ker).
8. **Fremdwörter als „schreib, wie du es hörst“** (Computer, online, Bonbon, Produktion).

### Fehler an Lemmata (Redaktion)

- Falsch geschrieben: „Schneeule“ (→ Schneeeule), „Fussgängerampel“ (→ Fußgängerampel), „Verkaufstand“ (→ Verkaufsstand, Dublette), „Gemse“ (veraltet → Gämse).
- Verben großgeschrieben: „Verneinen“, „Einschließen“.
- Doppellemmata mit Schrägstrich („Ärztin / der Arzt“, „Erdöl / das Öl“) neben Einzeleinträgen – Silben, Artikel und Suche passen dazu nicht.
- Kein Wort: „Erkundung und Tun“, „Umgang mit Energie:“ (Text gehört zu „Energieverbrauch“), „fühlsam“.
- In einem Text steht eine Selbstkorrektur des Sprachmodells („funken“: „doppeltes n – warte, nein“).

## Ergebnis technische Prüfung

Skript: `scripts/audit_word_json.py` (vollständige Liste in `technischer_pruefbericht.json`).

| Befund | Anzahl | Bewertung |
|---|---:|---|
| Fehlschreibungsliste enthält das richtige Wort selbst | 2.329 | **Fehler** – Kinder sehen das richtige Wort als „Fehler“ |
| Fehlschreibung ist ein anderes echtes Wort (den/denn, Ende/Ente, bis/Biss, drucken/drücken) | 208 | **Fehler** – Suche kann zum falschen Wort führen |
| Fehlschreibung unterscheidet sich nur in Groß-/Kleinschreibung oder ae/ss | 781 | wirkungslos (Suche normalisiert) |
| kyrillische Doppelgänger, weiche Trennstriche, unsichtbare Zeichen | 232 | **Fehler** (z. B. „Abbiегung“, „Glет-scher“) |
| Beziehung zeigt auf das Wort selbst | 95 | Fehler |
| Beziehung doppelt | 34 | Fehler |
| Silben ergeben nicht das Lemma | 48 | meist Doppellemmata, teils falsche Trennung |
| Artikel kein der/die/das bzw. passt nicht zur Deklination | 40 / 45 | Doppellemmata, Pluralwörter, Ländernamen |
| Lemma doppelt (Gesundheit.json/gesundheit.json, Schmetterling.json/schmetterling.json) | 2 | Dubletten |
| Übersetzungen unvollständig (Stank) | 1 | Fehler |
| keine Fehlschreibungen (Dunst) | 1 | Lücke |

Weitere inhaltliche Auffälligkeiten aus Stichproben außerhalb der Strategien (nicht vollständig geprüft): Wortfamilien vermischen Gegensätze („Gesundheit“ → „Krankheit“ als Wortfamilie), unpassende Pluralformen („Gesundheiten“).

## Ursachen in der Erzeugung

1. `apply_spelling_heuristics()` in `generate_words_with_gemini.py` / `generate_words_with_claude.py` setzte „Verlängerungswort“ bei jedem Wort auf b/d/g – auch bei -ng. **Behoben** (-ng ausgenommen).
2. Der Prompt beschrieb die Kategorien nur mit Stichworten (**inzwischen um die Schulregeln ergänzt**); Bausteingrenzen, silbentrennendes h, „nur b/d/g“, ei ≠ ie usw. fehlen. Das Modell schreibt den Strategietext frei und ohne Kontrolle.
3. `import_words.py` prüft nur, ob die Kategorie in der erlaubten Liste steht.
4. Fehlschreibungen werden ungefiltert übernommen (richtiges Wort, Homoglyphen).

## Entscheidungen der Schule (11.12.2026)

| Fall | Entscheidung | umgesetzt |
|---|---|---|
| silbentrennendes h (sehen, Ruhe) | Mitsprechwort | in den Vorschlägen, Prompt, Prüfskript |
| ä ohne verwandtes a-Wort (Säge, Käfer) | Merkwort → neue Kategorie **„Merkwort mit ä“** | Import, App (Merkwort-Symbol), Generatoren, Prüfskript, README, Vorschläge |
| chs für „ks“ (Fuchs, Wachs) | Merkwort → **„Merkwort mit X“** gilt auch für chs | Generatoren, Prüfskript, Vorschläge |

Noch zu bestätigen (in der Tabelle in der Spalte `hinweis` markiert):

- **Grenzfälle ä (13):** nähen/Nähmaschine als Ableitungswort (← Naht); Mädchen, Gefäß, ansässig, Gaststätte, täuschen als Merkwort mit ä, weil die Herleitung für Kinder nicht erkennbar ist; Gämse als Ableitungswort (← Gams); Krähe/krähen/mähen nur „Merkwort mit ä“, das h wird im Text über das Schwingen erklärt.
- **Fremdwörter mit ä (26):** -tät (Aktivität), Prä- (Präsent), Archäologe, Chamäleon, Hyäne, Känguru, Kapitän, Sekretär, Ägypten – vorgeschlagen ist „Merkwort mit ä“.

## Dateien

| Datei | Inhalt |
|---|---|
| `rechtschreibstrategien_vorschlaege.csv` | Prüftabelle (Excel/LibreOffice, Semikolon): alt/neu nebeneinander, sortiert nach Priorität, Spalte `hinweis` für Grenzfälle, Spalte `freigabe` zum Abhaken |
| `rechtschreibstrategien_vorschlaege.jsonl` | dieselben Vorschläge maschinenlesbar |
| `technischer_pruefbericht.txt` / `.json` | Ergebnis von `scripts/audit_word_json.py` |
| `../../scripts/audit_word_json.py` | Prüfskript, jederzeit erneut ausführbar |
| `../../scripts/apply_strategy_review.py` | übernimmt freigegebene Zeilen in die JSON-Dateien |

## Empfohlenes Vorgehen

1. Grenzfälle in der Spalte `hinweis` bestätigen.
2. Tabelle durchsehen – mindestens alle 617 Zeilen „hoch“ – Text bei Bedarf direkt in `strategie_neu` anpassen und in `freigabe` „ja“ eintragen. Die Vorschläge sind maschinell erzeugt und gut, aber nicht unfehlbar.
3. `python3 scripts/apply_strategy_review.py --dry-run`, dann ohne `--dry-run`, dann `python3 scripts/import_words.py --rebuild`.
4. Technische Fehler (Fehlschreibungen, Fremdzeichen, Dubletten, Selbstbeziehungen) automatisch bereinigen – das ist eindeutig und kann ohne Einzelprüfung geschehen.
5. Der Prompt der Generatorskripte enthält jetzt die Regeln aus „Prüfgrundlage“ (erledigt). `audit_word_json.py` vor jedem Import laufen lassen, damit neue Wörter nicht dieselben Fehler bekommen.
