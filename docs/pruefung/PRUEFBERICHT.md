# Prüfbericht: Wortdaten des Grundschulwörterbuchs

Stand: 11.12.2026 · geprüft: alle 5.819 Dateien in `data/import_words/`

## Kurzfassung

- **Technisch** lassen sich alle Dateien einlesen; alle Pflichtfelder sind vorhanden. Es gibt aber systematische Datenfehler, vor allem bei den Fehlschreibungen (richtiges Wort als „Fehler“, andere echte Wörter als „Fehler“, kyrillische Buchstaben).
- **Rechtschreibstrategien:** 2.697 von 5.819 Einträgen (46 %) sind inhaltlich beanstandet oder wegen der neuen Kategorien anzupassen, davon **617 mit hoher Priorität**: Dort steht etwas fachlich Falsches, das Kinder so lernen würden (z. B. „Apfel hat ein doppeltes p“, „gleich mit stummem h“, „breit endet auf d“).
- Die Fehler sind **nicht zufällig**, sondern kommen aus der Erzeugung: Der Gemini-Prompt kennt eure Regeln nur grob, eine Skript-Heuristik setzt „Verlängerungswort“ falsch, und beim Import wird nur geprüft, ob eine Kategorie zur erlaubten Liste gehört, nicht ob sie zum Wort passt.
- Für jeden beanstandeten Eintrag lag ein **Korrekturvorschlag** vor (Kategorien + neuer Strategietext). Die Schule hat alle Vorschläge freigegeben; sie sind **in die JSON-Dateien übernommen und die Datenbank ist neu gebaut** (siehe „Umsetzung“).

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

## Umsetzung (11.12.2026)

1. **Alle 2.697 Vorschläge übernommen** (`apply_strategy_review.py --alle`).
2. **Lemmata korrigiert:** Schneeule → Schneeeule, Schneahase → Schneehase, Fussgängerampel → Fußgängerampel, Einschließen → einschließen; Verweise in anderen Einträgen und in `woerterliste.txt`/`wortlisteneu.md` angepasst. **Achtung:** Bild- und Tondateien heißen nach dem Lemma; auf dem Server müssen `Schneeule.*`, `Schneahase.*` und `Fussgängerampel.*` entsprechend umbenannt werden.
3. **Gelöscht (11 Dateien):**
   - Dubletten: Gesundheit.json, Schmetterling.json, verkaufstand.json, gemse.json, pfluecke.json, gern-haben.json, weh-tun.json, haende-waschen.json. Bei den letzten drei hatte der Import ohnehin nur die zusammengeschriebene Variante behalten, weil beide auf dasselbe Suchwort fallen.
   - Keine Wörter: erkundung-und-tun.json, umgang-mit-energie.json (Inhalt steht in energieverbrauch.json), fuehlsam.json.
4. **Silbentrennungen korrigiert (29):** z. B. Blätt-ter → Blät-ter, Glok-ke → Glo-cke, ängs-tlich → ängst-lich, Mos-chus → Mo-schus, Stern-schnu-ppe → Stern-schnup-pe.
5. **Technische Bereinigung** (`scripts/clean_word_json.py`, 3.163 Dateien):
   - 3.183 Fehlschreibungen entfernt, die das Wort selbst waren, 197, die ein anderes Wort des Wörterbuchs waren, und 288 doppelte;
   - kyrillische Buchstaben umgeschrieben und weiche Trennstriche entfernt;
   - 95 Beziehungen auf sich selbst und 34 doppelte Beziehungen entfernt.
6. **Kürzezeichen in Bausteinen ergänzt** (63 Wörter wie Haltestelle, Kunststoff, zusammen…, Weltall); einzelne Restfehler korrigiert (Büro, aufhören).
7. **Absicherung für neue Wörter:**
   - `word_cleaning.py` bereinigt automatisch in den Generatoren (vor dem Speichern) und beim Import.
   - Der Import bricht ab bei Merkwort-Kategorien ohne den Buchstaben, bei kombiniertem Mitsprechwort, bei kyrillischen oder unsichtbaren Zeichen und bei doppelten Lemmata.
   - Der Generator-Prompt enthält die Schulregeln.
   - Tests: `tests/test_word_cleaning.py`.
8. **Datenbank neu gebaut:** 5.808 Wörter. Alle 15 Tests laufen durch.

Was `audit_word_json.py` jetzt noch meldet, sind überwiegend Heuristik-Treffer ohne Fehler, z. B. „Handlung“ als Verlängerungswort (Hand → Hände) oder „ver-“ ohne Merkwort mit V. Verbleibende echte Baustellen außerhalb der Rechtschreibstrategien:

- Doppellemmata mit Schrägstrich („Ärztin / der Arzt“) und Pluralwörter: Artikel und Deklination passen nicht zum Schema.
- Wortfamilien mit Gegensätzen („Gesundheit“ → „Krankheit“); diese wurden nicht systematisch geprüft.

## Empfohlenes Vorgehen (ursprünglich)

1. Grenzfälle in der Spalte `hinweis` bestätigen.
2. Tabelle durchsehen – mindestens alle 617 Zeilen „hoch“ – Text bei Bedarf direkt in `strategie_neu` anpassen und in `freigabe` „ja“ eintragen. Die Vorschläge sind maschinell erzeugt und gut, aber nicht unfehlbar.
3. `python3 scripts/apply_strategy_review.py --dry-run`, dann ohne `--dry-run`, dann `python3 scripts/import_words.py --rebuild`.
4. Technische Fehler (Fehlschreibungen, Fremdzeichen, Dubletten, Selbstbeziehungen) automatisch bereinigen – das ist eindeutig und kann ohne Einzelprüfung geschehen.
5. Der Prompt der Generatorskripte enthält jetzt die Regeln aus „Prüfgrundlage“ (erledigt). `audit_word_json.py` vor jedem Import laufen lassen, damit neue Wörter nicht dieselben Fehler bekommen.

## Wortfamilien und Wortfelder (11.12.2026)

### Festlegungen der Schule

- **Wortfeld** = Wörter **gleicher Wortart mit ähnlicher Bedeutung** (gehen → laufen, schlendern). Thematische Sammlungen (Hund → Katze, Haustier) und Oberbegriffe sind kein Wortfeld und wurden entfernt.
- **Synonym** = gleiche Wortart, (fast) gleiche Bedeutung.
- **Wortfamilie** = Wörter mit demselben Wortstamm. Ein Wort der eigenen Familie steht nicht zusätzlich im Wortfeld oder bei den Synonymen.
- **Wortfamilien-Basis** = Wortstamm in Kleinschreibung:
  - Verb-Familien behalten den Verbstamm (`fahr`, `back`, `helf`).
  - Ist das Verb von einem Nomen/Adjektiv abgeleitet, ist das Grundwort die Basis; Nomen auf -e behalten das e (`farbe`, `ecke`, `kette`, `schule`, `traum`, `krumm`).
  - Trennbare Partikeln (vor, zu, weg, zurück, zusammen, fort, weiter) sind keine eigene Basis: vorlesen gehört nur zu `les`. Ausnahme: Nomen von *Weg* (Radweg, Wegweiser) behalten `weg`.
  - Gleich geschriebene Stämme mit verschiedener Bedeutung werden getrennt: `reis`/`reise`, `zeug` (Werkzeug)/`zeuge` (Zeugnis), `wein`/`weinen`, `grau`/`grauen`.

### Ergebnis

5.520 der 5.808 Einträge wurden geändert (hoch 1.520, mittel 3.773, niedrig 227). Gefundene Probleme (ein Eintrag kann mehrere haben):

| Problem | Anzahl |
|---|---:|
| Wortfeld thematisch statt bedeutungsähnlich | 3.477 |
| Basis nicht in Stammform/Kleinschreibung | 3.317 |
| Wortfeld-Ziel falsch | 1.356 |
| Synonym falsch | 1.046 |
| Wortfamilien-Ziel falsch (anderer Stamm) | 482 |
| Basis falsch (anderer Stamm) | 370 |
| Wortfeld-Ziel andere Wortart | 368 |
| Wortfamilie fehlte | 95 |

Zusätzlich wurden 300 Wortfeld-/Synonym-Einträge entfernt, die schon in der Wortfamilie standen (abholen → holen).

Audit vorher → nachher:

| Prüfung | vorher | nachher |
|---|---:|---:|
| Wortfeld-Ziel andere Wortart | 1.353 | 100 |
| Synonym andere Wortart | 143 | 101 |
| Ziel zugleich in Wortfeld und Wortfamilie | 149 | 0 |
| Basis nicht klein | 3.555 | 0 |
| Beziehungen auf nicht vorhandene Wörter | 8.585 | 5.810 |

Die restlichen Wortart-Treffer sind überwiegend keine Fehler im Wortfeld. Sie entstehen, weil das Wörterbuch pro Schreibung nur einen Eintrag kennt: Es gibt *Grüßen*, *Anschauen* und *Rennen* als Nomen, aber kein Verb *grüßen*. Dazu kommen Grenzfälle Adjektiv/Adverb (einsam – allein).

Die Liste aller Änderungen steht in `wortfamilien_wortfelder_aenderungen.csv`.

### Technische Absicherung

- `word_cleaning.clean_payload` schreibt Basen klein und entfernt Wortfeld-/Synonym-Ziele, die schon in der Wortfamilie stehen. Das gilt beim Import und bei neu erzeugten Wörtern.
- `audit_word_json.py` prüft zusätzlich `word_field_wortart`, `synonym_wortart`, `wortfeld_und_familie` und `basis_nicht_klein`.
- Die Prompts der Generatoren (Gemini/Claude) und von `enrich_word_family_bases.py` enthalten die Regeln oben.

### Bekannte Grenzen und offene Punkte

- **Homographen in einer Basis:** *fest* (Adjektiv) und *Fest* (Feier) teilen die Basis `fest`.
- **Gebeugte Formen als eigene Einträge:** erledigt, siehe nächster Abschnitt.
- **Nominalisierte Infinitive statt Verben:** Grüßen, Anschauen, Abmelden und Zaubern sind als Nomen bzw. großgeschrieben angelegt.


## Gebeugte Formen entfernt (11.12.2026)

102 Einträge waren nur gebeugte Formen eines Wortes, das schon als Eintrag vorhanden ist. Sie wurden gelöscht. Verweise anderer Wörter auf sie zeigen jetzt auf die Grundform (30 Verweise). Wortfamilien-Verweise der gelöschten Einträge wurden in die Grundform übernommen. `woerterliste.txt` und `wortliste2.md` wurden angepasst. Das Wörterbuch hat jetzt 5.706 Wörter.

- **Plurale (55):** Abgase, Augen, Bausteine, Berge, Blätter, Blumen, Bonbons, Bürsten, Farben, Frauen, Freunde, Früchte, Gefühle, Haare, Handschuhe, Hausaufgaben, Hände, Kakteen, Kartoffeln, Kekse, Kinder, Könige, Laufschuhe, Linien, Lämmer, Länder, Menschen, Metalle, Muskeln, Münzen, Mütter, Nagetiere, Nudeln, Ohren, Pedale, Rinder, Räder, Scheren, Schienen, Schuhe, Sinne, Socken, Sportschuhe, Spuren, Sterne, Süßigkeiten, Teile, Torten, Turnschuhe, Vereinbarungen, Wachen, Wolken, Zwillinge, Zähne
- **Steigerungsformen (6):** älter, größer, besser, härter, riesiger, schlechter
- **Konjugierte Formen und Partizipien (41):**
  - bin, bist, ist, sind, war → sein
  - habe, hat, hatte → haben
  - kann, konnte → können
  - muss → müssen; soll → sollen; wird → werden
  - schaffte → schaffen; Stank → stinken
  - weitere Partizipien: ausgedacht, bedroht, benutzt, bewahrt, entwickelt, erledigt, errichtet, gefährdet, untersagt, verkleinert, vernetzt, versetzt, versteckt, überrascht, verstanden, gebraucht, gefroren, geschützt, gebogen, gebunden, gestorben, getarnt, gesperrt, gefüllt, gerollt, isolierend, zweifelnd

**Bewusst behalten:**
- Wörter mit eigener Bedeutung: Daten, Nachrichten, Werken, Atemwege
- Gleichwertige Nebenformen: Felsen, Samen, Schrecken
- Partizipien, die als Adjektiv gebraucht werden: geboren, geschlossen, verletzt, geborgen, bedacht, besorgt, verboten, vertraut
- Formen ohne Grundform-Eintrag: bebaut, befördert, bevölkert, vergilbt, versteinert, gelungener
- Formen, deren Grundform sich mit einem Nomen die Schreibung teilt: fester (fest/Fest), geladen (laden/Laden). Das Wörterbuch kennt pro Schreibung nur einen Eintrag.

**Suche:** Damit Kinder trotzdem fündig werden, sucht die Suche jetzt auch in den Beugungsformen aller Wörter. Gibt man *Räder*, *ist*, *lief*, *versteckt* oder *am größten* ein, landet man direkt bei *Rad*, *sein*, *laufen*, *verstecken* bzw. *groß*. In der Vorschlagsliste sind solche Treffer mit „Grundform“ markiert.

## Klassenstufe und Grundwortschatz NRW (11.12.2026)

**Grundwortschatz NRW:** Grundlage ist die amtliche Wortliste von QUA-LiS NRW (`wortliste-grundwortschatz-nrw.xlsx`, 533 Wörter, Klasse 1–4).
- Jeder Eintrag bekommt im neuen Feld `grundwortschatz_nrw` die Schreibungen der Liste, die er abdeckt.
- Die Liste enthält bewusst auch gebeugte Formen als Merkwörter. Diese stehen bei der Grundform: sein ← bin, bist, ist, sind; fahren ← fährt.
- 476 Schreibungen sind 445 Einträgen zugeordnet.
- **57 Wörter der Liste fehlen im Wörterbuch** und stehen in `data/grundwortschatz_nrw_fehlend.txt`. Darunter sind häufige Funktionswörter (aber, nicht, für, nach, warum, wer, mein, dein, kein). Gleich geschriebene Wörter wurden bewusst nicht zugeordnet: kriegen (≠ Krieg), wachen (≠ Wache), weg (≠ Weg), gefallen (≠ fallen).

**Klassenstufe:** Die NRW-Liste ordnet keine Klassenstufen zu. Das neue Feld `klassenstufe` („1/2“ oder „3/4“) ist eine Einschätzung des Wörterbuchs:
- Maßstab: Ab wann gehört das Wort typischerweise zum aktiven Wortschatz?
  - 1/2: Lebenswelt jüngerer Kinder, häufige Funktionswörter, konkrete Alltagswörter.
  - 3/4: Sachunterrichts-Fachwörter, abstrakte Begriffe, Fremdwörter.
- Ergebnis: 1.970 Wörter (35 %) Klasse 1/2, 3.736 Wörter Klasse 3/4.
- Die Werte lassen sich im Redaktionsbereich pro Wort ändern.

**Anzeige:**
- Wortseite: Markierungen „Klasse 1/2“ und „Grundwortschatz“.
- Neue Seite `/grundwortschatz` mit Filter nach Klassenstufe.
- Kategorieseiten: Filter nach Klassenstufe.
- API `/api/words`: neue Filter `klassenstufe=1/2` und `grundwortschatz=1`.

### Fehlende NRW-Wörter ergänzt (11.12.2026)

54 Wörter wurden neu angelegt. Sie folgen den Kategorie- und Beziehungsregeln oben und enthalten alle Pflichtfelder, Grammatik und Übersetzungen (en, fr, tr, ar):

aber, also, Amerika, andere, Asien, außerdem, Beispiel, belohnen, besiegen, bevor, bisschen, brummen, danach, davor, dein, dich, doppelt, endlich, erstens, für, gefallen, genug, heraus, herein, hinein, jede, kein, kriegen, letzte, mein, meistens, nach, nämlich, nicht, nirgendwo, paar, schimpfen, schlimm, seit, um, unter, Vampir, verdoppeln, vermissen, verrückt, versprechen (mit „verspricht“), voraus, vorbei, Vorname, wachen, warum, wen, wer, zuerst.

Weitere Festlegungen:
- „welcher“ wurde dem vorhandenen Eintrag *welche* zugeordnet.
- *dich* und *wen* sind eigene Einträge. Für Pronomen kennt die Suche keine Beugungsformen, deshalb würde sonst niemand sie finden.
- Damit sind 532 von 533 Wörtern abgedeckt. Es fehlt nur *weg*: Es hat dieselbe Schreibung wie *Weg*, und das Wörterbuch kann pro Schreibung nur einen Eintrag führen.
- Wie bei den vorhandenen Einträgen gelten ver- und vor- als Baustein, ohne zusätzliches „Merkwort mit V“. *(Überholt am 19.12.2026: ver- und vor- sind jetzt immer „Merkwort mit V“ und „Bausteinwort“, auch in Zusammensetzungen; jedes andere v ist ebenfalls „Merkwort mit V“.)*
- *genug* ist ein Ableitungswort (genügen).

Bild- und Tondateien gibt es für die neuen Wörter noch nicht.
