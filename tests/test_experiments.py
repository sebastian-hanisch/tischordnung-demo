"""Experimente: der Schlüssel eines Experiments neutralisiert nie den Parameter, den es vergleicht (Lehre aus boarding-demo); Form der Ergebnisse."""

import tis_constants as C
import tis_runs as R


def test_change_experiment_reports_the_selected_penalty_row_and_never_neutralises_it():
    st = R.Settings(seed=6, pen=4)                                    # 4 steht nicht in C.PENALTIES
    a = R.analyse(st, polish_fair=False)
    ch = R.change_experiment(st, a, penalties=tuple(sorted(set(C.PENALTIES) | {st.pen})))
    assert [r["pen"] for r in ch["rows"]] == sorted(set(C.PENALTIES) | {4})
    assert next(r for r in ch["rows"] if r["pen"] == 4)["moved"] >= 0
    assert ch["rows"][0]["pen"] == 0 and ch["moved"] == ch["rows"][0]["moved"]
    assert ch["loss_keep"] >= 0 and ch["new_best"] >= ch["keep_total"]


def test_a_higher_penalty_never_increases_the_movers_on_average():
    st = R.Settings(seed=6)
    a = R.analyse(st, polish_fair=False)
    rows = R.change_experiment(st, a, penalties=(0, 1000))["rows"]
    assert rows[1]["moved"] == 0 and rows[0]["moved"] >= rows[1]["moved"]


def test_noise_is_zero_or_a_distance_and_search_table_is_consistent():
    st = R.Settings(seed=6)
    a = R.analyse(st, polish_fair=False)
    assert 0 <= R.noise_for(st, a) <= st.n
    sr = R.search_table(st, a)
    assert len(sr["rows"]) == 4 and sr["best"] >= a.best
    assert all(0.0 <= r["gap"] <= 100.0 and r["value"] <= sr["best"] for r in sr["rows"])
    assert min(r["gap"] for r in sr["rows"]) == 0.0 or sr["best"] == a.best


def test_frontier_rows_have_a_status_and_follow_the_selected_share():
    st = R.Settings(seed=6, share=85)
    a = R.analyse(st, polish_fair=False)
    rows = R.frontier_rows(st, a, polish_fair=False)
    assert {r["share"] for r in rows} == set(C.SHARES) | {0.85}
    assert all(r["status"] == "Heuristik" for r in rows)
    assert all(r["total"] >= r["threshold"] for r in rows)


def test_polish_status_over_the_exact_limit_is_heuristic():
    st = R.Settings(n=30, seed=1)
    a = R.analyse(st)
    assert a.fair_status == "Heuristik"
