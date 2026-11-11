"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): n = 1, n = 2, Gleichstand, alle Gewichte null, alle negativ, Tisch = alle Gäste, Grenzen inklusive."""

import numpy as np

import tis_algorithm as A
import tis_constants as C
import tis_evaluation as ev
import tis_runs as R
import tis_scenario as S
import tis_seating as T
from conftest import make_W


def test_single_guest():
    W = np.zeros((1, 1), dtype=np.int64)
    tab = A.local_search(W, np.array([0]), 1, 1)
    assert list(tab) == [0] and A.total(W, tab) == 0 and A.min_happiness(W, tab) == 0
    assert list(A.anneal(W, 1, 1, 50, 1)) == [0]
    assert list(A.anneal(W, 1, 1, 50, 1, lam=1.0, target=0, floor=0)) == [0]
    pool = A.solution_pool(W, 1, 1, 1, starts=2, steps=20)
    assert A.pick(pool, 0.9).tab == (0,)


def test_exactly_two_guests_friends_and_enemies():
    """n = 2, ein Tisch mit zwei Plätzen: Freunde gehören zusammen, Feinde nicht (zwei Tische mit einem Platz)."""
    friends, enemies = make_W(2, [(0, 1, 4)]), make_W(2, [(0, 1, -4)])
    p = A.solution_pool(friends, 1, 2, 1, starts=3, steps=50)
    assert A.pick(p, 1.0).total == 4
    p = A.solution_pool(enemies, 2, 1, 1, starts=3, steps=50)
    assert A.pick(p, 1.0).total == 0 and A.pick(p, 1.0).tab == (0, 1)
    assert T.best_cycle(friends) == (4, [0, 1])


def test_all_weights_zero_every_partition_ties():
    W = np.zeros((6, 6), dtype=np.int64)
    pool = A.solution_pool(W, 2, 3, 1, starts=5, steps=100)
    assert A.best_total(pool) == 0 and A.pick(pool, 0.8).minh == 0
    assert A.share_threshold(0, 0.8) == 0
    assert A.nearest_optimum_distance(pool, pool[0].tab) == 0


def test_all_weights_negative_the_best_is_to_separate_everyone():
    n = 6
    W = -np.ones((n, n), dtype=np.int64) + np.eye(n, dtype=np.int64)
    pool = A.solution_pool(W, n, 1, 1, starts=3, steps=50)                       # ein Gast je Tisch: Summe 0
    assert A.best_total(pool) == 0 and A.pick(pool, 1.0).minh == 0
    crowded = A.solution_pool(W, 2, 3, 1, starts=5, steps=100)                   # zwei Tische zu 3: jedes Paar am Tisch kostet 1, es bleiben 2 · 3 Paare
    assert A.best_total(crowded) == -6


def test_one_table_with_everybody_has_no_choice():
    W = make_W(4, [(0, 1, 2), (2, 3, -1)])
    pool = A.solution_pool(W, 1, 4, 1, starts=3, steps=50)
    assert len(pool) == 1 and pool[0].total == 1 and pool[0].minh == -1


def test_capacity_boundary_is_inclusive():
    """Genau cap Gäste an einem Tisch sind erlaubt, cap + 1 nicht."""
    W = np.zeros((4, 4), dtype=np.int64)
    assert A.check_feasible(W, [0, 0, 1, 1], 2, 2) and not A.check_feasible(W, [0, 0, 0, 1], 2, 2)
    tab = A.random_start(4, 2, 2, np.random.default_rng(0))
    assert np.bincount(tab).max() == 2


def test_share_one_is_the_sum_solution_with_tie_break_for_fairness():
    W = make_W(4, [(0, 1, 3), (2, 3, 3)])
    pool = A.solution_pool(W, 2, 2, 1, starts=5, steps=100)
    assert A.pick(pool, 1.0).total == A.best_total(pool) == 6


def test_table_count_and_instance_edges():
    assert S.table_count(24, 6, 0) == 4 and S.table_count(25, 6, 0) == 5 and S.table_count(12, 12, 2) == 3
    W, labels = S.make_instance("familien", C.N_MIN, 0.05, 0.0, 1, fam=C.FAM_MAX)
    assert W.shape == (C.N_MIN, C.N_MIN) and (W == W.T).all() and (np.diag(W) == 0).all() and W.min() >= 0   # Feindanteil 0: keine negativen Gewichte
    W, _ = S.make_instance("zufall", 12, 0.9, 0.6, 1)
    assert set(np.unique(W)) <= set(range(-5, 6))


def test_settings_at_the_slider_edges_run():
    for st in (R.Settings(n=C.N_MIN, cap=C.CAP_MAX, reserve=0, seed=1), R.Settings(n=C.N_MIN, cap=C.CAP_MIN, reserve=C.RESERVE_MAX, kind="zufall", dens=C.DENS_MAX, enemy=C.ENEMY_MAX, seed=2),
               R.Settings(n=C.N_MIN, kind="zufall", dens=C.DENS_MIN, enemy=C.ENEMY_MIN, share=C.SHARE_MIN, seed=3), R.Settings(share=100, seed=4)):
        a = R.analyse(st)
        assert a.valid and a.fair.total >= a.threshold
        rows = R.frontier_rows(st, a)
        assert [r["share"] for r in rows] == sorted((r["share"] for r in rows), reverse=True)
        ev.verdict_fairness(rows)


def test_change_experiment_without_pairs_at_the_same_table():
    """Jeder Gast an einem eigenen Tisch: keine Feindschaft kann die Aufteilung treffen, das Experiment meldet None."""
    st = R.Settings(n=12, cap=1, reserve=0, seed=1)
    a = R.analyse(st)
    assert R.change_experiment(st, a) is None
