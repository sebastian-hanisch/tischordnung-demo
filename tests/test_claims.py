"""Jede Zahl der README (Abschnitt „Befunde“) wird hier mit ihrer Bedingung nachgezählt (DEMO-PLAYBOOK §4 und §11a).

Die Zahlen kommen aus `data/tis_results.json` (von `tools/make_results.py` mit festen Zufalls-Seeds erzeugt; CP-SAT-Werte sind nur als bewiesen gezählt, wenn der Status OPTIMAL war), über dieselben
Auswertungsfunktionen wie die App (`tis_evaluation.summarise_*`). Stichproben-Gegenproben rechnen einzelne Instanzen der Datei neu. Prozent und Mittel als Bänder, nie exakt bei Gleitkomma."""

import json
from pathlib import Path

import pytest

import tis_algorithm as A
import tis_evaluation as ev
import tis_results as RES
import tis_runs as R
import tis_texts as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
DATA = json.loads((ROOT / "data" / "tis_results.json").read_text(encoding="utf-8"))
FAIR = DATA["fairness"]


def in_readme(*snippets):
    for s in snippets:
        assert s in README, s


# --- Fairness ---------------------------------------------------------------------------------------------------------------------------------
def test_instance_set_is_30_instances_with_24_guests():
    assert len(FAIR) == 30 and {r["cls"] for r in FAIR} == {"familien", "zufall"} and sorted({r["seed"] for r in FAIR}) == list(range(1, 16))
    assert [sum(1 for r in FAIR if r["cls"] == c) for c in ("familien", "zufall")] == [15, 15]
    in_readme("**30 Instanzen mit 24 Gästen an 4 Tischen zu je 6**", "Seeds 1 bis 15", "Regler Dichte 15 % und Feindanteil 10 %", "Dichte 80 %, Feindanteil 40 %")


def test_fairness_proofs():
    sm = ev.summarise_fairness(FAIR)
    assert (sm["n"], sm["maximin_proven"], sm["proven95"], sm["proven90"]) == (30, 30, 25, 30)
    in_readme("in **30 von 30** Instanzen", "Summen-Untergrenze von 95 % der besten bekannten Summe in 25 von 30", "bei 90 % in 30 von 30")


def test_sum_solution_can_leave_a_guest_below_zero():
    below = [(r["cls"], r["seed"], r["sum_minh"]) for r in FAIR if r["sum_minh"] < 0]
    assert sorted(below) == [("zufall", 2, -9), ("zufall", 5, -3)]
    assert ev.summarise_fairness(FAIR, "familien")["sum_negative"] == 0 and ev.summarise_fairness(FAIR, "zufall")["sum_negative"] == 2
    in_readme("In **2 von 30** Instanzen", "Seeds 2 und 5", "(−9 und −3)", "in den 15 Familien-Instanzen in keiner")


def test_fairness_gain():
    sm = ev.summarise_fairness(FAIR)
    assert (sm["gain2_95"], sm["proven95"], sm["gain_max_95"]) == (15, 25, 13)
    assert (sm["gain2_90"], sm["proven90"], sm["gain_max_90"]) == (22, 30, 13)
    in_readme("**15 von 25** Instanzen", "größter Anstieg 13", "in 22 von 30 (größter Anstieg 13)", "12 von 21 und 14 von 23")


def test_maximin_without_secondary_goal():
    sm = ev.summarise_fairness(FAIR)
    # Welches von mehreren gleich guten Optima CP-SAT liefert, ist zufällig: die Werte sind Bänder (zwei Messläufe: Mittel 81,5 und 82,4 %, kleinster Wert 63,8 und 66,2 %)
    assert 0.63 < sm["maximin_total_ratio_min"] < 0.67 and 0.95 < sm["maximin_total_ratio_max"] < 0.96 and 0.81 < sm["maximin_total_ratio_mean"] < 0.83
    in_readme("im Mittel rund 82 % der besten Summe", "kleinster Wert 64 bis 66 % je nach Messlauf, größter 96 %")


def test_heuristic_against_proven():
    sm = ev.summarise_fairness(FAIR)
    assert (sm["heur_equal_95"], sm["heur_below_95"], sm["proven95"]) == (16, 9, 25)
    assert (sm["heur_equal_90"], sm["heur_below_90"], sm["proven90"]) == (13, 17, 30)
    in_readme("bei 95 % in 16 von 25, bei 90 % in 13 von 30", "(9 bzw. 17)")


def test_proven_values_never_exceed_what_the_exact_bound_allows():
    """Ein bewiesener Wert bei engerer Untergrenze ist nie größer als der ohne Untergrenze; die App-Heuristik liegt nie über dem bewiesenen Wert."""
    for r in FAIR:
        mm = r["exact_maximin"]
        for pct in (95, 90):
            e = r[f"exact{pct}"]
            if e["optimal"]:
                assert e["minh"] <= mm["minh"]
                heur = next(x for x in r["app"] if abs(x["share"] - pct / 100) < 1e-9)["minh"]
                assert heur <= e["minh"], (r["cls"], r["seed"], pct)
        assert r["exact95"]["minh"] <= r["exact90"]["minh"] or not r["exact95"]["optimal"]


def test_two_stored_instances_are_reproduced_by_the_app():
    """Gegenprobe: zwei Zeilen der Datei werden mit dem Code neu gerechnet (Heuristik allein, ohne CP-SAT)."""
    for cls, kind, dens, enemy, seed in (("familien", "familien", 15, 10, 6), ("zufall", "zufall", 80, 40, 2)):
        row = next(r for r in FAIR if r["cls"] == cls and r["seed"] == seed)
        st = R.Settings(n=24, kind=kind, dens=dens, enemy=enemy, seed=seed, share=95)
        a = R.analyse(st, polish_fair=False)
        assert (a.best, a.summe.minh, a.summe.total) == (row["best"], row["sum_minh"], row["sum_total"])
        assert [(r["share"], r["minh"], r["total"]) for r in R.frontier_rows(st, a, polish_fair=False)] == [(r["share"], r["minh"], r["total"]) for r in row["app"]]


# --- Änderung ---------------------------------------------------------------------------------------------------------------------------------
def test_change_costs():
    sm = ev.summarise_stability(FAIR)
    assert (sm["instances"], sm["changes"]) == (30, 180)
    assert 19.5 < sm["mean_moved_pct"] < 19.7 and sm["median_moved"] == 4 and sm["max_moved"] == 14
    assert 2.9 < sm["mean_loss_keep"] < 3.0 and 7.8 < sm["max_loss_keep"] < 7.9
    assert 0.3 < sm["pen3_mean_moved_pct"] < 0.5 and 2.6 < sm["pen3_mean_loss"] < 2.8
    assert (sm["noise_zero"], sm["above_noise"]) == (29, 148)
    assert sorted({r["noise"] for r in FAIR}) == [0, 8]
    in_readme("**19,6 %**", "180 Änderungen, sechs je Instanz; Median 4 von 24, größter Versatz 14", "im Mittel 2,9 % der neuen Summe (größter Wert 7,8 %)",
              "Umzugsstrafe 3 wechseln im Mittel 0,4 % der Gäste bei 2,7 % Verlust", "(2,9 → 2,7 %)", "in 29 von 30 Instanzen 0, in einer 8 Gäste", "in 148 von 180 Änderungen")


def test_every_stored_change_is_consistent():
    for r in FAIR:
        assert len(r["changes"]) == 6
        for c in r["changes"]:
            assert 0 <= c["moved"] <= 24 and c["loss_keep"] >= 0 and 0 <= c["pen3_moved"] <= 24 and c["pen3_loss"] >= 0


# --- Feindpaare und Tischzahl -----------------------------------------------------------------------------------------------------------------
def test_tables_counts():
    sm = ev.summarise_tables(DATA["tables_single"], DATA["tables_feud"])
    assert (sm["single_instances"], sm["single_solved"], sm["single_at_ceiling"], sm["single_tests"], sm["single_changed"]) == (72, 72, 72, 1440, 0)
    assert (sm["feud_instances"], sm["feud_solved"], sm["feud_above_ceiling"], sm["feud_tests"], sm["feud_changed"]) == (96, 96, 7, 1333, 18)
    assert (sm["feud_tight_tests"], sm["feud_tight_changed"]) == (217, 9)
    in_readme("in **72 von 72** Instanzen", "**0 von 1440**", "7 von 96 Instanzen brauchen mehr Tische, 18 von 1333", "(9 von 217 bei vollen Tischen und Fehde-Anteil 0,5)")


def test_tables_rows_are_plausible():
    for r in DATA["tables_single"] + DATA["tables_feud"]:
        assert r["min_k"] is None or r["min_k"] >= r["ceil"]
        assert r["changed"] <= r["tested"]
    assert all(r["unknown"] == 0 for r in DATA["tables_single"])                      # keine Zeitgrenze erreicht: jede Zählung ist vollständig


# --- Sitzfolge --------------------------------------------------------------------------------------------------------------------------------
def test_seating_counts():
    sm = ev.summarise_seating(DATA["seating"])
    assert (sm["n"], sm["worse"]) == (24, 22)
    assert 6.2 < sm["mean_loss"] < 6.4 and sm["min_loss"] == 0.0 and 16.2 <= sm["max_loss"] < 16.3
    in_readme("in **22 von 24** Instanzen schlechter", "im Mittel um 6,3 % (0 bis 16,2 %)")
    assert all(r["joint"] >= r["two_stage"] for r in DATA["seating"])


# --- Texte ------------------------------------------------------------------------------------------------------------------------------------
def test_assumptions_text_is_in_the_readme_verbatim():
    assert T.assumptions_markdown().strip() in README


def test_readme_test_count_matches_the_suite():
    import re
    import subprocess
    import sys

    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True, timeout=600).stdout
    m = re.search(r"(\d+) tests? collected", out)
    assert m, out[-300:]
    assert f"Zahl der Tests: {m.group(1)} " in README


def test_results_file_loads_and_has_all_sections():
    res = RES.load_results()
    assert res and all(RES.section(res, k) for k in ("fairness", "tables_single", "tables_feud", "seating"))
    assert RES.section(None, "fairness") == []


# --- Presets: je Preset die erwartete Aussage ---------------------------------------------------------------------------------------------------
def test_dense_preset_leaves_a_guest_at_minus_nine():
    import tis_constants as C

    st = R.Settings(**{**C.PRESETS["Familien (Voreinstellung)"], **C.PRESETS["Strukturlos dicht"]})
    a = R.analyse(st, polish_fair=False)
    assert A.min_happiness(a.W, a.summe.tab) == -9 and "−9 Punkte" in C.PRESET_HELP["Strukturlos dicht"]


# --- Aussagen der Presets und des Generators --------------------------------------------------------------------------------------------------
def test_family_enemy_share_is_lower_than_the_slider_value():
    """Bei „Familien“ ist der Feindanteil-Regler nur ein Ausgangswert (innen 0,2-fach, zwischen den Familien 1,6-fach): Anteil der Feinde an den Beziehungen über 100 Seeds, n = 24."""
    import numpy as np

    import tis_constants as C
    import tis_scenario as S

    def share(kind, dens, enemy):
        shares = []
        for seed in range(100):
            W, _ = S.make_instance(kind, 24, dens / 100, enemy / 100, seed)
            rel = np.triu(W != 0, 1).sum()
            shares.append(100.0 * np.triu(W < 0, 1).sum() / rel)
        return sum(shares) / len(shares)

    assert 6.0 < share("familien", 15, 10) < 9.0 and 26.0 < share("familien", 15, 40) < 30.0
    assert 9.0 < share("zufall", 80, 10) < 11.0 and 38.0 < share("zufall", 80, 40) < 42.0          # strukturlos: der Regler ist der Sollwert
    assert "etwa 7 %" in C.PRESET_HELP["Familien (Voreinstellung)"] and "etwa 28 %" in C.PRESET_HELP["Viele Feindschaften"]


def test_extra_table_cannot_lower_the_optimum():
    """„Ein Tisch mehr“: jede alte Aufteilung bleibt zulässig, der beste bekannte Wert sinkt nicht (Aufzählung an kleinen Instanzen)."""
    import numpy as np

    from test_oracle_tischordnung import enumerate_optima, rand_W

    for seed in range(8):
        W = rand_W(7, 900 + seed)
        assert enumerate_optima(W, 3, 4)[0] >= enumerate_optima(W, 2, 4)[0]


def test_seating_cache_is_per_instance():
    """Regression (Aussagenprüfer): der Zwischenspeicher der Sitzfolge-Messreihe darf Ergebnisse nicht von einer Instanz auf die nächste übertragen."""
    import sys

    sys.path.insert(0, str(ROOT))
    from tools import make_results as M

    a = M.seating_task(("zufall", 80, 30, 5))
    M._cache.clear()
    b = M.seating_task(("zufall", 80, 30, 5))
    M.seating_task(("familien", 15, 10, 1))                     # eine andere Instanz im selben Prozess dazwischen
    c = M.seating_task(("zufall", 80, 30, 5))
    assert a == b == c
