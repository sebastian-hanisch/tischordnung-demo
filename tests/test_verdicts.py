"""Verdikte an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §12): jede Schwelle, jeder Zweig und jede Zahl im Text steht hier."""

import tis_evaluation as ev


def rows(m100, m95, m90, m80, t=(100, 96, 92, 85), status="Heuristik"):
    return [{"share": s, "minh": m, "total": tot, "status": status} for s, m, tot in zip((1.0, 0.95, 0.9, 0.8), (m100, m95, m90, m80), t)]


def test_fairness_success_from_two_points_inclusive():
    kind, text = ev.verdict_fairness(rows(3, 5, 5, 6))                        # genau +2
    assert kind == "success"
    assert "96 statt 100" in text and "4,0 % weniger" in text and "von **3** auf **5**" in text


def test_fairness_one_point_is_only_info():
    kind, text = ev.verdict_fairness(rows(3, 4, 6, 7))
    assert kind == "info" and "von 3 auf 4 Punkt mehr" in text and "höchstens 10 % sind es 6" in text and "20 % 7" in text


def test_fairness_later_gain_branches():
    kind, text = ev.verdict_fairness(rows(3, 3, 5, 5))
    assert kind == "info" and "Bis 5 % Verzicht bleibt das Mindest-Glück bei 3" in text and "92 statt 100" in text and "auf 5" in text
    kind, text = ev.verdict_fairness(rows(3, 3, 3, 4))
    assert kind == "info" and "Bis 10 % Verzicht bleibt das Mindest-Glück bei 3" in text and "85 statt 100" in text and "auf 4" in text


def test_fairness_without_any_conflict_is_a_warning():
    kind, text = ev.verdict_fairness(rows(3, 3, 3, 3))
    assert kind == "warning" and "keinen Konflikt" in text and "bei 3" in text


def test_fairness_names_a_guest_below_zero():
    kind, text = ev.verdict_fairness(rows(-9, 2, 2, 2))
    assert kind == "success" and "bei -9 Punkten, also unter null" in text
    assert "unter null" not in ev.verdict_fairness(rows(0, 4, 4, 4))[1]      # Null ist nicht unter null


def test_fairness_status_sentence():
    assert "Heuristik: die Werte unter 100 % sind Untergrenzen" in ev.verdict_fairness(rows(3, 5, 5, 6))[1]
    proven = ev.verdict_fairness(rows(3, 5, 5, 6, status="bewiesen"))[1]
    assert "bei 3 von 3 Anteilen unter 100 % als größtmöglich bewiesen" in proven
    mixed = rows(3, 5, 5, 6)
    mixed[1]["status"] = "bewiesen"
    assert "bei 1 von 3 Anteilen" in ev.verdict_fairness(mixed)[1]


def test_loss_percent():
    assert ev.loss_percent(100, 95) == 5.0 and ev.loss_percent(0, 0) == 0.0 and ev.loss_percent(-4, -6) == 0.0


def test_fair_choice_branches():
    kind, text = ev.verdict_fair_choice(141, 1, 137, 5, 95, "bewiesen")
    assert kind == "success" and "**5** statt 1" in text and "137 statt 141" in text and "2,8 % weniger" in text and "bewiesen größtmöglich" in text
    assert "nicht bewiesen" in ev.verdict_fair_choice(141, 1, 137, 5, 95, "nicht bewiesen")[1]
    assert "Heuristik" in ev.verdict_fair_choice(141, 1, 137, 5, 95)[1]
    kind, text = ev.verdict_fair_choice(150, 6, 150, 6, 90, "bewiesen")
    assert kind == "info" and "kein höheres Mindest-Glück als 6 möglich" in text
    kind, text = ev.verdict_fair_choice(150, 6, 150, 6, 90, "Heuristik")
    assert kind == "info" and "findet die Suche kein höheres Mindest-Glück als 6" in text


def change(moved, noise, rows_):
    return {"n": 24, "moved": moved, "loss_keep": 2.5, "noise": noise, "rows": rows_}


PEN = [{"pen": 0, "moved": 4, "loss": 0.0}, {"pen": 3, "moved": 1, "loss": 1.5}, {"pen": 8, "moved": 0, "loss": 2.5}]


def test_change_success_names_the_first_cheaper_penalty():
    kind, text = ev.verdict_change(change(4, 0, PEN))
    assert kind == "success"
    assert "versetzt 4 von 24 Gästen (16,7 %)" in text and "kostet 2,5 % der neuen Summe" in text and "Suchrauschen ohne Änderung: 0 Gäste" in text
    assert "Umzugsstrafe 3 wechselt nur 1 Gast," in text and "1,5 %" in text
    nobody = [{"pen": 0, "moved": 4, "loss": 0.0}, {"pen": 1, "moved": 0, "loss": 2.9}]
    assert "Umzugsstrafe 1 wechselt niemand," in ev.verdict_change(change(4, 0, nobody))[1]
    many = [{"pen": 0, "moved": 6, "loss": 0.0}, {"pen": 2, "moved": 3, "loss": 1.0}]
    assert "Umzugsstrafe 2 wechseln nur 3 Gäste," in ev.verdict_change(change(6, 0, many))[1]


def test_change_inside_the_search_noise_is_a_warning_inclusive():
    kind, text = ev.verdict_change(change(4, 4, PEN))                          # genau gleich: kein Befund
    assert kind == "warning" and "nicht über dem Suchrauschen" in text
    assert ev.verdict_change(change(5, 4, PEN))[0] == "success"


def test_change_without_a_cheaper_penalty_is_info():
    flat = [{"pen": 0, "moved": 4, "loss": 0.0}, {"pen": 3, "moved": 4, "loss": 0.0}]
    kind, text = ev.verdict_change(change(4, 0, flat))
    assert kind == "info" and "sinkt die Zahl der Wechsler" in text


def test_search_verdict_names_values():
    rs = [{"name": "A", "gap": 4.0}, {"name": "B", "gap": 2.0}, {"name": "C", "gap": 0.5}, {"name": "D", "gap": 0.0}]
    kind, text = ev.verdict_search(rs, 150)
    assert kind == "info" and "150" in text and "A liegt 4,0 %" in text and "C 0,5 %" in text and "D 0,0 %" in text


def test_tables_summary_and_verdict():
    single = [{"min_k": 4, "ceil": 4, "tested": 20, "changed": 0}, {"min_k": 5, "ceil": 4, "tested": 20, "changed": 2}, {"min_k": None, "ceil": 4, "tested": 0, "changed": 0}]
    feud = [{"min_k": 5, "ceil": 4, "tested": 15, "changed": 3, "tight": True, "q": 0.5}, {"min_k": 4, "ceil": 4, "tested": 15, "changed": 0, "tight": False, "q": 0.1}]
    sm = ev.summarise_tables(single, feud)
    assert sm["single_instances"] == 3 and sm["single_solved"] == 2 and sm["single_at_ceiling"] == 1 and sm["single_tests"] == 40 and sm["single_changed"] == 2
    assert sm["feud_solved"] == 2 and sm["feud_above_ceiling"] == 1 and sm["feud_tests"] == 30 and sm["feud_changed"] == 3
    assert sm["feud_tight_tests"] == 15 and sm["feud_tight_changed"] == 3
    text = ev.verdict_tables(sm)[1]
    assert "in 1 von 2 gelösten Instanzen" in text and "2 von 40 zusätzlichen Feindpaaren" in text and "1 von 2 Instanzen brauchen mehr Tische" in text and "3 von 30 zusätzlichen Fehden" in text


def test_seating_summary_and_verdict():
    rs = [{"two_stage": 90, "joint": 100}, {"two_stage": 100, "joint": 100}, {"two_stage": 80, "joint": 100}]
    sm = ev.summarise_seating(rs)
    assert sm["n"] == 3 and sm["worse"] == 2 and sm["max_loss"] == 20.0 and sm["min_loss"] == 0.0 and abs(sm["mean_loss"] - 10.0) < 1e-9
    text = ev.verdict_seating(sm)[1]
    assert "in 2 von 3 Instanzen schlechter" in text and "im Mittel um 10,0 %" in text and "(0,0 bis 20,0 %)" in text


def test_exact_verdicts():
    assert ev.verdict_exact(5, {"obj": 5, "optimal": True}, 95)[0] == "success"
    kind, text = ev.verdict_exact(5, {"obj": 7, "optimal": True}, 95)
    assert kind == "warning" and "von 7" in text and "nur 5" in text
    kind, text = ev.verdict_exact(6, {"obj": 5, "optimal": False}, 95)
    assert kind == "info" and "nicht bewiesen" in text
    assert ev.verdict_exact(5, None, 95)[0] == "warning"
    assert ev.verdict_exact_sum(150, {"obj": 150, "bound": 150.0, "optimal": True})[0] == "success"
    assert ev.verdict_exact_sum(150, {"obj": 152, "bound": 152.0, "optimal": True})[0] == "warning"
    kind, text = ev.verdict_exact_sum(150, {"obj": 149, "bound": 190.4, "optimal": False})
    assert kind == "info" and "Schranke von 190" in text and "149" in text and "150" in text
    assert ev.verdict_exact_sum(150, None)[0] == "warning"
