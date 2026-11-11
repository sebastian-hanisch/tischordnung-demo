"""Kern gegen Handrechnung an der Mini-Instanz (conftest.mini) und Zulässigkeit/Invarianten der Suche."""

import numpy as np

import tis_algorithm as A
import tis_constants as C
import tis_seating as T
from conftest import make_W

FAMILIES = np.array([0, 0, 0, 1, 1, 1])


def test_happiness_total_and_minimum_by_hand(mini):
    h = A.happiness(mini, FAMILIES)
    assert list(h) == [7, 6, 5, 6, 7, 3]
    assert A.total(mini, FAMILIES) == 17 and A.min_happiness(mini, FAMILIES) == 3


def test_other_partition_by_hand(mini):
    tab = np.array([0, 0, 1, 1, 0, 1])          # {0, 1, 4} und {2, 3, 5}: 0-1 +4, 1-4 −1, 0-4 0 | 2-5 +2, 3-5 +1, 2-3 0
    assert A.total(mini, tab) == 4 - 1 + 2 + 1
    assert list(A.happiness(mini, tab)) == [4, 3, 2, 1, -1, 3]
    assert A.min_happiness(mini, tab) == -1


def test_enemies_together_counts_pairs_once(mini):
    assert A.enemies_together(mini, FAMILIES) == 0
    assert A.enemies_together(mini, np.array([0, 1, 1, 0, 0, 1])) == 1       # 0-3 am Tisch 0: −3 (und 1-2 +2, 4-5 ... keine weiteren Feinde)
    assert A.enemies_together(mini, np.zeros(6, dtype=int)) == 2             # 0-3 und 1-4


def test_canonical_names_tables_by_first_appearance():
    assert A.canonical([3, 3, 1, 3, 0]) == (0, 0, 1, 0, 2)
    assert A.canonical([1, 0]) == A.canonical([0, 1]) == (0, 1)


def test_check_feasible_rules():
    W = np.zeros((4, 4), dtype=np.int64)
    assert A.check_feasible(W, [0, 0, 1, 1], 2, 2)
    assert not A.check_feasible(W, [0, 0, 0, 1], 2, 2)          # Tisch 0 hat drei Gäste
    assert not A.check_feasible(W, [0, 0, 1, 2], 2, 2)          # Tisch 2 gibt es nicht
    assert not A.check_feasible(W, [0, 0, 1, -1], 2, 2)
    assert not A.check_feasible(W, [0, 0, 1], 2, 2)             # ein Gast ohne Tisch


def test_moved_by_hand():
    assert A.moved([0, 0, 1, 1], [1, 1, 0, 0]) == 0             # nur umbenannt
    assert A.moved([0, 0, 1, 1], [0, 1, 1, 1]) == 1
    assert A.moved([0, 0, 1, 1, 2, 2], [0, 1, 1, 2, 2, 0]) == 3


def test_share_threshold_rounds_up_and_keeps_best_without_positive_sum():
    assert A.share_threshold(141, 0.95) == 134                  # 133,95 aufgerundet
    assert A.share_threshold(100, 0.9) == 90                    # 90,0 bleibt 90 (kein Aufrunden durch Gleitkomma)
    assert A.share_threshold(0, 0.8) == 0 and A.share_threshold(-5, 0.8) == -5


def test_local_search_finds_the_families(mini):
    for seed in range(10):
        tab = A.local_search(mini, A.random_start(6, 2, 3, np.random.default_rng(seed)), 2, 3)
        assert A.check_feasible(mini, tab, 2, 3)
        assert A.total(mini, tab) <= 17                                            # nie über dem Optimum
    best = max(A.total(mini, A.local_search(mini, A.random_start(6, 2, 3, np.random.default_rng(s)), 2, 3)) for s in range(10))
    assert best == 17


def test_anneal_is_feasible_and_never_above_the_optimum(mini):
    for seed in range(5):
        tab = A.anneal(mini, 2, 3, 2000, seed)
        assert A.check_feasible(mini, tab, 2, 3) and A.total(mini, tab) <= 17


def test_fairness_anneal_keeps_the_floor_when_it_can(mini):
    tab = A.anneal(mini, 2, 3, 3000, 1, lam=1.0, target=3, floor=15, floor_w=8.0)
    assert A.check_feasible(mini, tab, 2, 3) and A.total(mini, tab) >= 15


def test_pool_and_pick_on_the_mini_instance(mini):
    pool = A.solution_pool(mini, 2, 3, 1, starts=10, steps=2000)
    assert A.best_total(pool) == 17
    s = A.pick(pool, 1.0)
    assert (s.total, s.minh) == (17, 3)
    assert all(A.check_feasible(mini, c.tab, 2, 3) for c in pool)
    assert len({c.tab for c in pool}) == len(pool)               # keine Dopplung


def test_frontier_never_falls_with_the_share(mini):
    pool = A.solution_pool(mini, 2, 3, 1, starts=10, steps=2000)
    rows, _ = A.frontier(mini, 2, 3, pool, 1)
    values = [r["minh"] for r in sorted(rows, key=lambda r: -r["share"])]
    assert values == sorted(values)                              # lockerer Anteil: Mindest-Glück nicht kleiner
    assert rows[0]["share"] == 1.0 and rows[0]["total"] == 17


def test_penalty_keeps_guests_in_place():
    rng = np.random.default_rng(3)
    W = np.triu(rng.integers(-5, 6, (12, 12)), 1)
    W = W + W.T
    ref = np.array(A.canonical(A.local_search(W, A.random_start(12, 3, 4, rng), 3, 4)))
    W2 = A.add_enemy_pair(W, 0, 1, -5)
    free = A.reoptimise_with_penalty(W2, 3, 4, ref, 0, 5)
    pinned = A.reoptimise_with_penalty(W2, 3, 4, ref, 1000, 5)
    assert A.moved(ref, pinned.tab) == 0                          # sehr hohe Strafe: niemand wechselt
    assert free.total >= pinned.total == A.total(W2, ref)         # ohne Strafe mindestens so gut wie die alte Aufteilung unter den neuen Gewichten


def test_random_pair_sits_at_the_same_table():
    tab = np.array([0, 0, 1, 1, 1])
    for seed in range(20):
        i, j = A.random_pair_at_same_table(tab, seed)
        assert i < j and tab[i] == tab[j]
    assert A.random_pair_at_same_table(np.array([0, 1, 2]), 0) is None


# --- Sitzfolge ------------------------------------------------------------------------------------------------------------------------------
def test_best_cycle_by_hand():
    # Vier Gäste im Kreis: Kreis 0-1-2-3-0 hat 5 + 5 + 5 + 5 = 20, jeder andere Kreis enthält eine Diagonale mit −9
    W = make_W(4, [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 0, 5), (0, 2, -9), (1, 3, -9)])
    w, order = T.best_cycle(W)
    assert w == 20 and T.cycle_weight(W, order) == 20 and sorted(order) == [0, 1, 2, 3]


def test_best_cycle_small_tables():
    assert T.best_cycle(np.zeros((0, 0), dtype=int)) == (0, [])
    assert T.best_cycle(np.zeros((1, 1), dtype=int)) == (0, [0])
    assert T.best_cycle(make_W(2, [(0, 1, 4)])) == (4, [0, 1])      # zwei Gäste: eine Kante, nicht zweimal


def test_table_orders_report_cycle_and_table_sum(mini):
    rows = T.table_orders(mini, FAMILIES, 2)
    assert [r["guests"] for r in rows] == [[0, 1, 2], [3, 4, 5]]
    assert [r["table_sum"] for r in rows] == [9, 8]
    assert [r["cycle"] for r in rows] == [9, 8]                      # drei Gäste: der Kreis enthält alle drei Paare
    assert all(T.cycle_weight(mini, r["order"]) == r["cycle"] for r in rows)


def test_constants_are_consistent():
    assert C.SHARES[0] == 1.0 and list(C.SHARES) == sorted(C.SHARES, reverse=True)
    assert C.N_MIN <= C.DEFAULT_N <= C.N_MAX and C.CAP_MIN <= C.DEFAULT_CAP <= C.CAP_MAX
    assert C.HELD_KARP_MAX >= C.CAP_MAX


def test_worst_case_at_the_slider_maximum_finishes():
    """Hänger- und Aufblähungs-Netz (keine Zeit-Assertion): 48 Gäste, Tischgröße 4 (12 Tische plus 2 Reserve), dichte Beziehungen."""
    import tis_runs as R

    st = R.Settings(n=48, cap=4, reserve=2, kind="zufall", dens=90, enemy=60, seed=1)
    a = R.analyse(st)
    assert a.valid and a.fair_status == "Heuristik"
