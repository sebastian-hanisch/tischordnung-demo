"""Texte der App, die die README wörtlich enthält (tests/test_claims.py vergleicht sie): Annahmen, Grenzen und bekannte Probleme sowie die Beschreibung der Verfahren."""

METHOD_DESCRIPTIONS = [
    ("Lokalsuche, Mehrfachstart", "Von einer zufälligen Aufteilung aus wird immer der beste Zug ausgeführt (einen Gast auf einen Tisch mit freiem Platz verschieben oder zwei Gäste tauschen), bis kein Zug die Summe erhöht. 30 Starts, das beste Ergebnis zählt."),
    ("Simulated Annealing auf der Summe", "Zufällige Züge, schlechtere werden mit sinkender Wahrscheinlichkeit angenommen. Ein Lauf mit 40000 Schritten."),
    ("Fairness-Suche", "Simulated Annealing mit Zielwert m für das Mindest-Glück: gezählt wird die Summe der Fehlbeträge unter m, dazu eine Untergrenze für die Gesamt-Summe (die gewählten Prozent der besten bekannten Summe). m steigt, solange ein Lauf gelingt. Heuristik: das gefundene Mindest-Glück ist eine Untergrenze des möglichen."),
    ("Umzugsstrafe", "Neuberechnung nach einer Änderung mit Simulated Annealing von der alten Aufteilung aus; jeder Gast, der den Tisch wechselt, kostet die gewählte Zahl Punkte."),
    ("CP-SAT (exakt)", "Ganzzahliges Modell mit Beweis-Status: OPTIMAL heißt bewiesen, FEASIBLE heißt Zeitgrenze erreicht. Tab 🧮 Exakt, nur bis 24 Gäste."),
    ("Held-Karp (Sitzfolge)", "Exakte Reihenfolge der Gäste an einem runden Tisch: größtes Gewicht über alle Hamiltonkreise, bis 12 Plätze."),
    ("Mengenpartitionierung, Zerlegung", "Nicht in der App: In den Tests prüft eine Mengenpartitionierung mit allen zulässigen Tischen (HiGHS) kleine Instanzen. Eine Dantzig-Wolfe-Zerlegung mit Ryan-Foster-Verzweigung, mit der ein SAS-Blogbeitrag (M. Galati, 2014) eine Instanz mit 70 Gästen und anderer Zielgröße (Summe der größten Unzufriedenheit je Tisch) beweisbar löst, ist nicht umgesetzt."),
]

ASSUMPTIONS_MARKDOWN = """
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
"""


def assumptions_markdown() -> str:
    return ASSUMPTIONS_MARKDOWN


def method_table_markdown() -> str:
    """Tabelle der Verfahren mit kurzer Beschreibung (für den Expander Methodenvergleich)."""
    lines = ["| Verfahren | Beschreibung |", "|---|---|"]
    for name, text in METHOD_DESCRIPTIONS:
        lines.append(f"| {name} | {text} |")
    return "\n".join(lines)
