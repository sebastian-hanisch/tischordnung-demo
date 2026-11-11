"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Alle Beziehungen sind erzeugt (Annahmen, keine Hochzeitsdaten): ganzzahlige Gewichte 1 bis 5 (Freunde) und −1 bis −5 (Feinde)."""

# --- Regler (Grenzen und Standardwerte) --------------------------------------------------------------------------------------------------------
N_MIN, N_MAX, DEFAULT_N = 12, 48, 24            # Gäste; N_STEP = 6 hält die Gästezahl durch die Tischgröße 6 teilbar
N_STEP = 6
CAP_MIN, CAP_MAX, DEFAULT_CAP = 4, 12, 6        # Plätze je Tisch (Held-Karp im Tab Sitzfolge braucht höchstens 12 Plätze)
RESERVE_MIN, RESERVE_MAX, DEFAULT_RESERVE = 0, 2, 0   # zusätzliche Tische über das Aufgerundete n / cap hinaus
KINDS = {"familien": "Familien (viel Freundschaft innen)", "zufall": "strukturlos (zufällige Beziehungen)"}
DEFAULT_KIND = "familien"
DENS_MIN, DENS_MAX, DEFAULT_DENS = 5, 90, 15    # Anteil der Paare mit einer Beziehung in Prozent (bei „familien“: zwischen den Familien)
ENEMY_MIN, ENEMY_MAX, DEFAULT_ENEMY = 0, 60, 10  # Anteil der Feinde an den Beziehungen in Prozent
FAM_MIN, FAM_MAX, DEFAULT_FAM = 3, 10, 6        # ungefähre Familiengröße (Gruppenzahl = n // fam, mindestens 2)
SHARE_MIN, SHARE_MAX, DEFAULT_SHARE = 80, 100, 95   # Fairness-Anteil: so viel Prozent der besten Summe soll die faire Lösung mindestens behalten
PEN_MIN, PEN_MAX, DEFAULT_PEN = 0, 10, 3        # Umzugsstrafe: so viele Punkte kostet jeder Gast, der gegenüber der alten Aufteilung den Tisch wechselt
SEED_MAX, DEFAULT_SEED = 999999, 6

WEIGHT_MAX = 5                                  # Gewichte liegen in −5 bis 5
NEW_ENEMY_WEIGHT = -5                            # Gewicht der neuen Feindschaft im Änderungs-Experiment

# --- Rechenbudget (Komplexität am Slider-Maximum n = 48, 12 Tische: Verschieben/Tauschen je Schritt O(n) mit Affinitätsmatrix, Lokalsuche je Runde O(n²)) -----------------
LS_STARTS = 30                                  # Lokalsuche-Starts je Lösungsmenge
ANNEAL_STEPS = 40000                            # Schritte je Annealing-Lauf
FAIR_STEPS = 20000                              # Schritte je Annealing-Lauf der Fairness-Suche
SHARES = (1.0, 0.95, 0.9, 0.8)                  # Anteile der besten Summe in der Fairness-Kurve (1,0 ohne Fairness-Suche, nur Gleichstände zugunsten der Fairness entschieden)
PENALTIES = (0, 1, 2, 3, 5, 8)                  # Umzugsstrafen in der Änderungs-Tabelle
REOPT_STEPS = 30000                             # Schritte der Neuberechnung mit Umzugsstrafe
NOISE_SEED_OFFSET = 500                         # zweiter, unabhängiger Lauf für die Suchrauschen-Kontrolle
HELD_KARP_MAX = 12                              # größte Tischgröße, für die die Reihenfolge exakt berechnet wird
EXACT_N_MAX = 24                                # größte Gästezahl im Tab „Exakt“ (Maximin ist dort in der Vormessung in 10 von 10 Instanzen bewiesen)
EXACT_TIME = 20                                 # Zeitlimit je CP-SAT-Lauf im Tab Exakt in Sekunden
POLISH_TIME = 5                                 # Zeitlimit je CP-SAT-Nachbesserung der Fairness-Lösung (bis EXACT_N_MAX Gäste) in Sekunden
EXACT_WORKERS = 2

# --- Anzeige ---------------------------------------------------------------------------------------------------------------------------------
COLOR_FRIEND = "#4c9a5a"
COLOR_ENEMY = "#c0504d"
COLOR_TABLE = "rgba(150,150,150,0.35)"
COLOR_LINE = "#4c78a8"
COLOR_SUM = "#4c78a8"
COLOR_FAIR = "#2F6B65"

PRESETS = {
    "Familien (Voreinstellung)": {"n": DEFAULT_N, "cap": DEFAULT_CAP, "reserve": 0, "kind": "familien", "dens": DEFAULT_DENS, "enemy": DEFAULT_ENEMY, "fam": DEFAULT_FAM, "seed": DEFAULT_SEED},
    "Strukturlos dicht": {"kind": "zufall", "dens": 80, "enemy": 40, "seed": 2},
    "Viele Feindschaften": {"enemy": 40},
    "Ein Tisch mehr": {"reserve": 1},
    "Große Feier (48 Gäste)": {"n": 48, "cap": 8},
    "Dünne Beziehungen": {"kind": "zufall", "dens": 10, "enemy": 30},
}
PRESET_HELP = {
    "Familien (Voreinstellung)": "24 Gäste, 4 Tische zu je 6, Familien von etwa 6 Gästen (innen überwiegend Freunde), 15 % der Paare außerhalb der Familien kennen sich, Regler Feindanteil 10 % (bei Familien im Mittel etwa 7 % Feindschaften unter den Beziehungen).",
    "Strukturlos dicht": "Keine Familien: 80 % aller Paare haben eine Beziehung, 40 % davon sind Feindschaften (Zufalls-Seed 2). In der Summen-Lösung dieser Gäste hat der Schlechtestgestellte −9 Punkte.",
    "Viele Feindschaften": "Familien wie in der Voreinstellung, aber der Regler Feindanteil steht auf 40 % (bei Familien im Mittel etwa 28 % Feindschaften unter den Beziehungen).",
    "Ein Tisch mehr": "Fünf statt vier Tische für 24 Gäste: mehr Luft in den Tischen; die Summe kann dadurch nicht sinken.",
    "Große Feier (48 Gäste)": "48 Gäste an 6 Tischen zu je 8. Die Stabilität ist bei 24 Gästen gemessen: bei anderen Größen zeigt die App die Suchrauschen-Kontrolle mit an.",
    "Dünne Beziehungen": "Keine Familien, nur 10 % aller Paare haben eine Beziehung, 30 % davon sind Feindschaften: die Tische lassen sich fast frei besetzen.",
}
