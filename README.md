# 💍 Hochzeits-Tischordnung – Summe oder Fairness? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-tischordnung-demo.streamlit.app/)**

Fall-Demo im Portfolio von [Sebastian Hanisch](https://sebastianhanisch.net) (Operations Research und Machine Learning), Themenseite [Sitzplätze optimieren](https://sebastianhanisch.net/sitzplaetze-optimieren.html) (zusammen mit [sitzplatz-demo](https://github.com/sebastian-hanisch/sitzplatz-demo) und [boarding-demo](https://github.com/sebastian-hanisch/boarding-demo)).
Nach einer Suche in den READMEs des Portfolios (Stand 2026-11-11) die erste Demo mit **Beziehungsgewichten beider Vorzeichen und Mehrfach-Gruppierung unter Kapazität** (kapazitiertes Clique-Partitioning, Korrelationsclustering mit Tischgröße); die Nachbarn
[bisektion-demo](https://github.com/sebastian-hanisch/bisektion-demo) (nur zwei Teile, keine Abstoßung), [multiway-cut-demo](https://github.com/sebastian-hanisch/multiway-cut-demo) (vorgegebene Terminals, ohne Kapazität)
und [graph-coloring-demo](https://github.com/sebastian-hanisch/graph-coloring-demo) (nur harte Feindpaare, ohne Kapazität und Gewichte) zeigen jeweils einen Teil davon. Vehikel: erzeugte Hochzeitsgäste mit Freundschaften und Feindschaften.

## Kernfrage

Wer die **Gesamt-Summe** aller Beziehungen an den Tischen maximiert (jedes Paar am selben Tisch zählt sein Gewicht), lässt manchmal einen Gast zurück, dessen Tischnachbarn überwiegend Feinde sind. Die Demo fragt: **Was kostet Fairness**
(das **Mindest-Glück**, also das Glück des Schlechtestgestellten, wobei das Glück eines Gastes die Summe seiner Gewichte zu den Tischnachbarn ist), und **was kostet eine Änderung** der Gästeliste
(wie viele Gäste müssen bei Neuberechnung den Tisch wechseln, und was kostet es, die alte Aufteilung zu behalten)? Der Hook ist nicht die Rechenzeit: Bei 24 Gästen liegt eine einfache Suche nahe am besten bekannten Wert, bei 48 Gästen nach der Vormessung im Mittel rund 2 % darunter (Vormessung, nicht in den Tests);
der Konflikt steckt im Ziel und in der Änderung.

## Befunde und Korrekturen gegenüber dem Plan

- **Hook geändert:** „Heuristik gegen Optimum“ wurde in der Vormessung verworfen (in der Vormessung lag die Lokalsuche mit 30 Starts bei 24 Gästen in 43 von 48 Zellen unter 1 % am besten bekannten Wert, bei 48 Gästen im Mittel etwa 2 % darunter; diese Zahlen stehen nicht in den Tests dieser Demo); der Hook ist „Summe oder Fairness, und was kostet eine Änderung?“.
- **Fairness mit CP-SAT nachgebessert:** Die Heuristik allein trifft das bewiesene Mindest-Glück bei einem Teil der Instanzen nicht (Zahlen unten); bis 24 Gäste verbessert CP-SAT (Zeitgrenze 5 s) die gefundene Fairness-Lösung und weist den Beweis-Status aus.
- **Regler „Feinde hart“ entfällt:** Die Kombination aus harten Feinden und Summenziel ist nicht gemessen; harte Feindpaare stehen nur im vorgerechneten Experiment 1.
- **Stabilitätszahlen wurden auf 30 Instanzen ausgeweitet** (Vormessung: 10): Die Größenordnung hielt (Versatz knapp ein Fünftel), der Wertverlust beim Behalten liegt im Mittel bei 2,9 % (größter Wert 7,8 %).
- **Gewinn der Fairness (Anzahl der Instanzen)** fällt je nach Instanzmenge verschieden aus (Vormessung, nicht in den Tests: 4 von 10 Instanzen mit mindestens 2 Punkten bei höchstens 5 % Verzicht; hier 15 von 25 bewiesenen): Die Richtung hielt, die Zahl ist eine Eigenschaft der Instanzmenge, keine Konstante.

## Modell

n Gäste, symmetrische ganzzahlige Beziehungsmatrix W (Freund 1 bis 5, Feind −1 bis −5, sonst 0), höchstens k Tische mit je höchstens C Plätzen. **Glück** eines Gastes = Summe der Gewichte zu den Gästen am selben Tisch; **Gesamt-Glück** = Summe über alle
Paare am selben Tisch. Ziele: **Summe** (Gesamt-Glück maximieren) und **Fairness** (das kleinste Glück maximieren, mit der Summe als Untergrenze: mindestens ein gewählter Anteil der besten bekannten Summe). Formeln: 📐-Expander der App.
Die Beziehungen sind **erzeugt** (Familien von etwa 6 Gästen mit überwiegend Freundschaft innen, oder strukturlos); es sind keine Hochzeitsdaten.

**Annahmen** (die Beziehungen sind erzeugt, keine Hochzeitsdaten)

| Annahme | Wert | Wer setzt an |
|---|---|---|
| Gäste und Tische | n Gäste, höchstens k Tische zu je höchstens C Plätzen; k = ⌈n / C⌉ plus Reserve | Regler |
| Beziehungen | ganzzahlig, Freund 1 bis 5, Feind −1 bis −5, symmetrisch, jedes Paar höchstens eine Beziehung | Modell, fest |
| Familien | Gruppen von etwa der gewählten Größe; innen hat ein Paar mit Wahrscheinlichkeit 0,8 eine Beziehung (überwiegend Freunde), zwischen den Familien mit der gewählten Dichte und erhöhtem Feindanteil | Regler und Modell |
| Glück eines Gastes | Summe der Gewichte zu allen Gästen am selben Tisch; die Gesamt-Summe zählt jedes Paar einmal | Modell, fest |
| Fairness | Mindest-Glück (der Schlechtestgestellte); die Fairness-Lösung behält mindestens den gewählten Anteil der besten bekannten Summe | Regler |
| Neue Feindschaft | Gewicht −5 zwischen zwei Gästen, die in der Summen-Lösung am selben Tisch sitzen | Modell, fest |
| Umzugsstrafe | jeder Gast, der gegenüber der alten Aufteilung den Tisch wechselt, kostet die gewählte Zahl Punkte | Regler |
| Sitzfolge | Nachbarschafts-Ziel: nur Gäste nebeneinander am runden Tisch zählen | Modell, fest |

**Grenzen:** keine echten Gästelisten, keine Sitznähe zum Brautpaar, keine Alters- oder Familienstruktur über die erzeugten Familien hinaus, keine Tischformen, kein Einlesen eigener Listen. Feindschaften sind weich
(Gewicht), nur die Fehde-Experimente behandeln harte Feindpaare. Das gefundene Gesamt-Glück ist der beste bekannte Wert, kein bewiesenes Optimum: die beste bekannte Summe wird nur im Tab Exakt und nur bis 24 Gäste bewiesen (und auch dort nicht immer); das Mindest-Glück der Fairness-Lösung weist die App bis 24 Gäste mit Beweis-Status aus.

**Bekannte Probleme und Unsicherheiten:** Die Fairness-Lösung ist eine Heuristik und liegt bei manchen Instanzen unter dem Wert, den CP-SAT beweist (der Tab Exakt zeigt den Unterschied). Die Fairness-Prozentzahlen hängen davon ab,
wie Gleichstände in der Summe entschieden werden: hier zugunsten des Mindest-Glücks. „Gäste versetzt“ ist eine Obergrenze des nötigen Versatzes, weil es mehrere gleich gute Aufteilungen geben kann und nur die gefundenen verglichen werden (die nächstgelegene zählt).
Die Stabilität ist bei 24 Gästen gemessen; bei 48 Gästen streute die Suche in der Vormessung selbst (Suchrauschen), für Größen dazwischen liegt keine Messung vor: die App zeigt das Suchrauschen bei jeder Änderung mit an. Die vorgerechneten Messreihen (Fairness mit Beweis, Feindpaare und Tischzahl, Sitzfolge) laufen nicht live.

## Methodik

| Verfahren | Beschreibung |
|---|---|
| Lokalsuche, Mehrfachstart | 30 Starts, Verschieben und Tauschen, bestes Verbessern |
| Simulated Annealing | Summe; Fairness-Suche mit Zielwert und Summen-Untergrenze; Umzugsstrafe bei der Neuberechnung |
| CP-SAT | Nachbesserung der Fairness-Lösung und Tab Exakt, mit Beweis-Status |
| Held-Karp | Sitzfolge am runden Tisch, exakt bis 12 Plätze |
| Mengenpartitionierung (HiGHS) | nur in den Tests, als zweiter Rechenweg für kleine Instanzen |

Die Beschreibung der Verfahren steht in der App im Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen kommen aus `data/tis_results.json` (erzeugt von `tools/make_results.py`, Zufalls-Seeds und Zeitgrenze fest, CP-SAT mit Zeitgrenze 30 s je Frage; welches von mehreren gleich guten Optima CP-SAT liefert, ist nicht fest, das betrifft nur das Gesamt-Glück der CP-SAT-Lösung, nicht das Mindest-Glück); `tests/test_claims.py` zählt sie aus der Datei nach und rechnet zwei Instanzen der Fairness-Messreihe neu (nicht Sitzfolge und Tischzahl). Instanzmenge der Fairness- und
Stabilitätsmessung: **30 Instanzen mit 24 Gästen an 4 Tischen zu je 6** (Zufalls-Seeds 1 bis 15, je 15 mit „Familien“ (Regler Dichte 15 % und Feindanteil 10 %; bei Familien sind das im Mittel etwa 7 % Feinde unter den Beziehungen) und „strukturlos“ (Dichte 80 %, Feindanteil 40 %)), ganzzahlige Gewichte −5 bis 5.

| Frage | Befund (Voraussetzung im Satz) | Test |
|---|---|---|
| Ist das Mindest-Glück beweisbar? | CP-SAT beweist das größte Mindest-Glück ohne Nebenziel in **30 von 30** Instanzen (Zeitgrenze 30 s; in der App gelten 5 s bei der Nachbesserung und 20 s im Tab Exakt; dort kann die Zahl der Beweise niedriger sein, nicht in den Tests); unter einer Summen-Untergrenze von 95 % der besten bekannten Summe in 25 von 30, bei 90 % in 30 von 30 (zwei frühere Messläufe bewiesen bei 95 % nur 21 und 23: die Zahl der Beweise hängt an der Rechnerlast und der Zeitgrenze). | `test_fairness_proofs` |
| Lässt die Summen-Lösung Gäste zurück? | In **2 von 30** Instanzen (beide „strukturlos“, Seeds 2 und 5) steht der Schlechtestgestellte der Summen-Lösung der App unter null (−9 und −3); in den 15 Familien-Instanzen in keiner. | `test_sum_solution_can_leave_a_guest_below_zero` |
| Was kostet Fairness? | Bei höchstens 5 % weniger Summe steigt das Mindest-Glück in **15 von 25** Instanzen mit bewiesenem Wert um mindestens 2 Punkte (größter Anstieg 13, ein Ausreißer; sonst höchstens 7); bei höchstens 10 % in 22 von 30 (größter Anstieg 13). Der Nenner 25 zählt nur Instanzen, die CP-SAT beweisen konnte; die schwierigeren fehlen. In den früheren Messläufen waren es 12 von 21 und 14 von 23: rund 60 % der bewiesenen Instanzen. Die Summen-Lösung ist dabei die der App (bei gleicher Summe das größere Mindest-Glück). | `test_fairness_gain` |
| Hängt das am Nebenziel? | Maximiert man das Mindest-Glück ohne Nebenziel, behält die Lösung im Mittel rund 82 % der besten Summe (kleinster Wert 64 bis 66 % je nach Messlauf, größter 96 %; welches von mehreren gleich guten Optima CP-SAT liefert, ist zufällig, die Spanne der Messläufe liegt bei etwa 81 bis 83 % im Mittel); mit einer Summen-Untergrenze von 90 % bleibt sie per Konstruktion darüber. Das Ergebnis hängt also an der Behandlung der Gleichstände und Nebenziele. | `test_maximin_without_secondary_goal` |
| Trifft die Heuristik den bewiesenen Wert? | Heuristik allein (ohne CP-SAT): bei 95 % in 16 von 25, bei 90 % in 13 von 30 bewiesenen Instanzen gleich dem CP-SAT-Wert, sonst darunter (9 bzw. 17). Deshalb verbessert CP-SAT die Fairness-Lösung bis 24 Gäste. | `test_heuristic_against_proven` |
| Was kostet eine Änderung? | Eine neue Feindschaft (−5) zwischen zwei Gästen am selben Tisch versetzt bei Neuberechnung im Mittel **19,6 %** der Gäste (180 Änderungen, sechs je Instanz; Median 4 von 24, größter Versatz 14); die alte Aufteilung zu behalten kostet im Mittel 2,9 % der neuen Summe (größter Wert 7,8 %). | `test_change_costs` |
| Was bringt eine Umzugsstrafe? | Mit Umzugsstrafe 3 wechseln im Mittel 0,4 % der Gäste bei 2,7 % Verlust gegen die beste neue Summe: Bei Summen um 145 Punkten kostet das Behalten im Mittel etwa 4 Punkte, knapp mehr als die Strafe für einen einzigen Wechsler; die Strafe verhindert den Versatz, der Verlust sinkt kaum (2,9 → 2,7 %). | `test_change_costs` |
| Wie weit liegt der Versatz über dem Suchrauschen? | Das Suchrauschen (zwei unabhängige Läufe ohne Änderung) ist in 29 von 30 Instanzen 0, in einer 8 Gäste; der Versatz liegt in 148 von 180 Änderungen darüber. Die Aussage gilt für 24 Gäste, für kleinere Größen gibt es keine Messung; bei 48 Gästen zeigte die Vormessung 13 bis 26 Gäste Suchrauschen in 9 von 10 Instanzen (nicht in den Tests). | `test_change_costs` |
| Ändert ein Feindpaar die Tischzahl? | Einzelne zufällige Feindpaare: in **72 von 72** Instanzen ist die Mindesttischzahl das Aufgerundete n / Plätze, und **0 von 1440** zusätzlichen Feindpaaren ändern sie. Ganze Familienfehden: 7 von 96 Instanzen brauchen mehr Tische, 18 von 1333 zusätzlichen Fehden ändern die Tischzahl (9 von 217 bei vollen Tischen und Fehde-Anteil 0,5). | `test_tables_counts` |
| Ist erst Tische, dann Reihenfolge schlechter? | Zweistufig (Tische nach „am selben Tisch“, dann beste Reihenfolge) ist beim Nachbarschafts-Ziel in **22 von 24** Instanzen schlechter als die gemeinsame Optimierung, im Mittel um 6,3 % (0 bis 16,2 %); die gemeinsame Lösung stammt aus 7 Lokalsuchen, der wahre Verlust ist mindestens so groß. | `test_seating_counts` |

Das Aufrunden bei Familienfehden als Ursache ist eine Deutung, nicht gemessen. Die Zahlen gelten für die erzeugten Instanzen und Einstellungen oben, nicht für echte Gästelisten.

## Ehrliche Grenzen

- **Erzeugte Beziehungen:** Gewichte, Familiengröße, Dichten und Feindanteile sind Annahmen; ob echte Listen dichter oder dünner sind, ist offen.
- **Best bekannt statt bewiesen:** die Summe ist der beste Wert aller Läufe; die Summe wird nur im Tab Exakt und nur bis 24 Gäste, und auch dort nicht immer, bewiesen; das Mindest-Glück der Fairness-Lösung weist die App bis 24 Gäste mit Beweis-Status aus. Spaltengenerierung (Branch-and-Price) ist nicht umgesetzt.
- **Fairness über 24 Gäste ist Heuristik** und liegt bei einem Teil der Instanzen unter dem bewiesenen Wert (Tabelle oben); die Prozentzahlen hängen von der Behandlung der Gleichstände ab.
- **Kleine Messbasis:** 30 Instanzen mit 24 Gästen; die Fairness-Zählung (15 von 25) hängt an der Instanzmenge.
- **Stabilität** ist eine Obergrenze des nötigen Versatzes (nur die gefundenen gleich guten Aufteilungen werden verglichen) und ist bei 24 Gästen gemessen; für kleinere Größen gibt es keine Messung, bei 48 Gästen streute die Suche in der Vormessung selbst.
- **Sitzfolge:** das Nachbarschafts-Ziel ist ein Modell, keine Bewertung echter Hochzeiten.

## Literatur

Die Zahlen dieser Demo stammen aus eigenen Messungen, nicht aus diesen Arbeiten.

- **M. Grötschel, Y. Wakabayashi (1989)**, [„A cutting plane algorithm for a clustering problem“](https://users.ime.usp.br/~yw/papers/PhD/cutting-plane-clustering-mathprog.pdf), *Mathematical Programming* 45, 59–96: Clique-Partitioning als Modell einer Clusteraufgabe und ein Schnittebenenverfahren dafür (ohne Platz- oder Tischgrenze).
- **N. Bansal, A. Blum, S. Chawla**, „Correlation clustering“, *Machine Learning*, gelesen in der [Vorabfassung vom Oktober 2003](https://www.cs.cmu.edu/~shuchi/papers/clusteringfull.pdf): Clustern auf einem vollständigen Graphen, dessen Kanten als ähnlich oder verschieden markiert sind.
- **M. M. Sørensen, A. N. Letchford**, [„CP-Lib: Benchmark instances of the clique partitioning problem“](https://www.lancaster.ac.uk/staff/letchfoa/articles/cp-lib.pdf), Manuskript, angekündigt für *Mathematical Programming Computation*: Definition des Clique-Partitioning und eine Sammlung von Testinstanzen.
- **R. Lewis, F. Carroll (2016)**, [„Creating seating plans: a practical application“](https://rhydlewis.eu/papers/LewisCarroll.pdf), *Journal of the Operational Research Society*, gelesen in der Autorenfassung: Tischplanung mit Gewichten zwischen Gästen; ein kommerzieller Ganzzahllöser lieferte dort in keinem Versuch einen Optimalitätsbeweis (Zeitgrenzen 5 und 600 s, andere Zielgröße als hier).
- **M. Galati (2014)**, [„Do you have an Uncle Louie? Optimal wedding seat assignments“](https://blogs.sas.com/content/operations/2014/11/10/do-you-have-an-uncle-louie-optimal-wedding-seat-assignments/), SAS-Blog (kein Fachaufsatz): 70 Gäste, höchstens 6 je Tisch, minimiert wird die Summe der größten Unzufriedenheit je Tisch; der Standard-Ganzzahllöser hat nach einer Stunde keinen Beweis, eine Dantzig-Wolfe-Zerlegung mit Ryan-Foster-Verzweigung beweist in rund 102 s.

## Tests

- **Kern gegen Handrechnung** an einer Mini-Instanz (6 Gäste, 2 Tische zu 3; Summe 17, Mindest-Glück 3), Invarianten der Suche, Held-Karp (`tests/test_algorithm.py`).
- **Orakel** (`tests/test_oracle_tischordnung.py`): Vollaufzählung aller Aufteilungen (n = 8) gegen Lokalsuche und Simulated Annealing, CP-SAT gegen die Aufzählung (Summe, Maximin und Maximin unter Summen-Untergrenze), Mengenpartitionierung mit HiGHS (n = 9) als dritter Weg,
  Held-Karp gegen alle Reihenfolgen, Umbenennung der Tische, positives Gewicht senkt das Optimum nie, Planted-Fall, Feindpaar-Zulässigkeit einer Clique.
- **Verdikte** als reine Funktionen mit handgesetzten Zeilen (`tests/test_verdicts.py`); **Randfälle** (ein Gast, zwei Gäste, alle Gewichte null oder negativ, ein Tisch für alle, Reglergrenzen; `tests/test_edge_cases.py`).
- **Presets, Experimente, Layout, Oberfläche** (AppTest: jeder Button, jeder Regler am Minimum und Maximum), **Footer**, **Laufzeit-Importe**.
- **Aussagen:** `tests/test_claims.py` zählt jede Zahl der Befunde aus `data/tis_results.json` nach und prüft den Annahmen-Text gegen die App.
- Zahl der Tests: 115 (`pytest tests`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `data/tis_results.json` | vorgerechnete Messreihen (Fairness mit Beweis, Stabilität, Feindpaare und Tischzahl, Sitzfolge) |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tis_algorithm.py` | Kern: Zielgrößen, Lokalsuche, Simulated Annealing, Fairness-Suche, Änderung, Zulässigkeitsprüfer |
| `tis_constants.py` | Regler-Grenzen, feste Annahmen, Rechenbudget, Farben, Presets |
| `tis_evaluation.py` | Verdikte und Zusammenfassungen der Messreihen |
| `tis_exact.py` | CP-SAT (Summe, Maximin) mit Beweis-Status |
| `tis_format.py` | Zahlenformat mit Dezimalkomma |
| `tis_layout.py` | Fester Kopf (Stylesheet) |
| `tis_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `tis_results.py` | Laden der vorgerechneten Messreihen |
| `tis_runs.py` | Einstellungen, Analyse, Nachbesserung mit CP-SAT, Fairness-Kurve, Änderungs-Experiment |
| `tis_scenario.py` | Erzeugte Gäste und Beziehungen, Tischzahl |
| `tis_seating.py` | Sitzfolge am runden Tisch (Held-Karp) |
| `tis_texts.py` | Texte, die die README wörtlich enthält |
| `tis_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `tools/make_results.py` | Rechnet die vorgerechneten Messreihen neu (`python tools/make_results.py all`); Rohdaten je Teil in `tools/raw/` |
| `tests/` | siehe Tests |

## Bewusst nicht umgesetzt

- **Einlesen eigener Gästelisten und PDF-Export der Tischliste:** die Gäste sind erzeugt; eigene Listen wären personenbezogene Daten.
- **Harte Feinde im Hauptmodell, Sitznähe zum Brautpaar, Tischformen, Alters- und Familienstruktur:** nicht gemessen.
- **Spaltengenerierung (Branch-and-Price), Dantzig-Wolfe-Zerlegung und Schnittebenen:** hier nicht umgesetzt (siehe Literatur).
- **Lineare Sitzreihe (Bandbreite):** die Sitzfolge zeigt nur den runden Tisch.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Getestet mit Python 3.12 (CI); lokal 3.14. In der Streamlit Cloud ist die Python-Version dort eingestellt. <!-- lint-ok: dezimalpunkt -->

---

Gebaut mit Streamlit, Plotly, NumPy, SciPy und OR-Tools.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Sitzplätze optimieren](https://sebastianhanisch.net/sitzplaetze-optimieren.html).
