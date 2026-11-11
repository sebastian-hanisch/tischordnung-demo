"""Orakel-Test tischordnung-demo: Kernroutinen gegen ANDERE Rechenwege (DEMO-PLAYBOOK §12).

* Vollaufzählung aller zulässigen Aufteilungen (Tischnamen nach erstem Auftreten, höchstens k Tische, höchstens cap Gäste) für Summe, Mindest-Glück und Mindest-Glück unter Summen-Untergrenze;
* CP-SAT (tis_exact) gegen die Aufzählung; Mengenpartitionierung mit allen zulässigen Tischen (scipy.milp, HiGHS) als dritter, anders gebauter Weg;
* Held-Karp gegen die Aufzählung aller Reihenfolgen; Eigenschaften (Umbenennung der Tische, positives Gewicht senkt das Optimum nie, Planted ohne Querkanten);
* Feindpaar-Zulässigkeit (tools/make_results.py) an einer Clique, deren Größe die Tischzahl übersteigt.
Alle Mini-Instanzen: feste Zufallsstände, zusammen wenige Sekunden."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

import tis_algorithm as A
import tis_runs as R
import tis_seating as T


def rand_W(n, seed, lo=-5, hi=5, density=0.8):
    rng = np.random.default_rng(seed)
    W = np.triu(np.where(rng.random((n, n)) < density, rng.integers(lo, hi + 1, (n, n)), 0), 1)
    return W + W.T


def partitions(n, k, cap):
    """Alle Aufteilungen als Tupel (Tisch je Gast), Tische nach erstem Auftreten benannt, höchstens k Tische mit je höchstens cap Gästen."""
    def rec(i, cur, counts):
        if i == n:
            yield tuple(cur)
            return
        for t in range(min(len(counts) + 1, k)):
            if t < len(counts):
                if counts[t] >= cap:
                    continue
                counts[t] += 1
            else:
                counts.append(1)
            cur.append(t)
            yield from rec(i + 1, cur, counts)
            cur.pop()
            counts[t] -= 1
            if counts[t] == 0:
                counts.pop()
    yield from rec(0, [], [])


def enumerate_optima(W, k, cap, share=None):
    """(beste Summe, bestes Mindest-Glück, bestes Mindest-Glück bei Summe ≥ share · beste Summe) durch Aufzählung."""
    rows = [(A.total(W, np.array(p)), A.min_happiness(W, np.array(p))) for p in partitions(len(W), k, cap)]
    best = max(t for t, _ in rows)
    fair = None
    if share is not None:
        thr = A.share_threshold(best, share)
        fair = max(m for t, m in rows if t >= thr)
    return best, max(m for _, m in rows), fair


def test_partition_enumeration_counts():
    # Mengenpartitionen von 5 Elementen: Bell-Zahl 52; ohne Kapazitätsgrenze und mit k = 5
    assert sum(1 for _ in partitions(5, 5, 5)) == 52
    # 6 Gäste, 2 Tische zu 3: C(6,3) / 2 = 10 Aufteilungen (die Tische sind unbenannt)
    assert sum(1 for _ in partitions(6, 2, 3)) == 10


def test_enumeration_matches_the_hand_calculation(mini):
    assert enumerate_optima(mini, 2, 3) == (17, 3, None)


def test_local_search_pool_never_exceeds_and_mostly_reaches_the_enumerated_optimum():
    reached = 0
    for seed in range(20):
        W = rand_W(8, seed)
        best, _, _ = enumerate_optima(W, 3, 3)
        pool = A.solution_pool(W, 3, 3, seed, starts=20, steps=3000)
        assert A.best_total(pool) <= best, seed
        reached += A.best_total(pool) == best
    assert reached == 20


def test_cpsat_sum_and_maximin_equal_the_enumeration():
    pytest.importorskip("ortools")
    import tis_exact as X

    for seed in range(12):
        W = rand_W(8, 100 + seed)
        best, mm, fair90 = enumerate_optima(W, 3, 3, share=0.9)
        s = X.solve_exact(W, 3, 3, "sum", time_limit=20)
        assert s["optimal"] and s["obj"] == best == A.total(W, s["tab"]), seed
        m = X.solve_exact(W, 3, 3, "maximin", time_limit=20)
        assert m["optimal"] and A.min_happiness(W, m["tab"]) == mm, seed
        f = X.solve_exact(W, 3, 3, "maximin", min_total=A.share_threshold(best, 0.9), time_limit=20)
        assert f["optimal"] and A.min_happiness(W, f["tab"]) == fair90 and A.total(W, f["tab"]) >= A.share_threshold(best, 0.9), seed


def test_polish_proves_the_enumerated_fair_optimum():
    pytest.importorskip("ortools")
    for seed in range(8):
        W = rand_W(8, 200 + seed)
        best, _, fair = enumerate_optima(W, 3, 3, share=0.9)
        pool = A.solution_pool(W, 3, 3, seed, starts=10, steps=2000)
        pool, status = R.polish(W, 3, 3, pool, 0.9, time_limit=20)
        assert status == "bewiesen" and A.pick(pool, 0.9).minh == fair, seed


def test_fair_search_is_a_lower_bound_of_the_enumerated_optimum():
    """Die Heuristik darf das Mindest-Glück nie überschätzen; Zahl der Treffer: gemessen an diesen 15 festen Instanzen."""
    hits = 0
    for seed in range(15):
        W = rand_W(8, 300 + seed)
        best, _, fair = enumerate_optima(W, 3, 3, share=0.9)
        pool = A.solution_pool(W, 3, 3, seed, starts=10, steps=2000)
        pool = pool + A.fair_search(W, 3, 3, pool, 0.9, seed, steps=2000)
        c = A.pick(pool, 0.9)
        assert c.minh <= fair and c.total >= A.share_threshold(A.best_total(pool), 0.9), seed
        hits += c.minh == fair
    assert hits >= 12


def test_set_partitioning_milp_gives_the_same_optimum():
    """Dritter Weg: Mengenpartitionierung mit allen zulässigen Tischen (Teilmengen bis cap Gäste), gelöst mit HiGHS."""
    scipy_opt = pytest.importorskip("scipy.optimize")
    from scipy.sparse import lil_matrix

    for seed in range(6):
        n, k, cap = 9, 3, 4
        W = rand_W(n, 400 + seed)
        subsets = [s for r in range(1, cap + 1) for s in itertools.combinations(range(n), r)]
        value = [int(W[np.ix_(s, s)].sum() // 2) for s in subsets]
        cover = lil_matrix((n + 1, len(subsets)))
        for q, s in enumerate(subsets):
            for g in s:
                cover[g, q] = 1
            cover[n, q] = 1
        lo = np.concatenate([np.ones(n), [0]])
        hi = np.concatenate([np.ones(n), [k]])
        res = scipy_opt.milp(-np.array(value, dtype=float), constraints=scipy_opt.LinearConstraint(cover.tocsr(), lo, hi), integrality=np.ones(len(subsets)), bounds=scipy_opt.Bounds(0, 1))
        assert res.status == 0
        assert round(-res.fun) == enumerate_optima(W, k, cap)[0], seed


def test_held_karp_equals_enumeration_of_all_orders():
    for seed in range(40):
        c = 3 + seed % 5                                           # 3 bis 7 Plätze
        W = rand_W(c, 500 + seed, density=0.9)
        w, order = T.best_cycle(W)
        brute = max(T.cycle_weight(W, (0,) + p) for p in itertools.permutations(range(1, c)))
        assert w == brute == T.cycle_weight(W, order) and sorted(order) == list(range(c)), (seed, c)


def test_value_does_not_depend_on_table_names():
    W = rand_W(10, 7)
    tab = A.local_search(W, A.random_start(10, 3, 4, np.random.default_rng(1)), 3, 4)
    perm = np.array([2, 0, 1])
    renamed = perm[tab]
    assert A.total(W, tab) == A.total(W, renamed) and A.min_happiness(W, tab) == A.min_happiness(W, renamed)
    assert A.moved(tab, renamed) == 0 and A.canonical(tab) == A.canonical(renamed)


def test_moved_equals_the_minimum_over_all_table_renamings():
    rng = np.random.default_rng(11)
    for _ in range(60):
        t0 = rng.integers(0, 3, 9)
        t1 = rng.integers(0, 3, 9)
        brute = min(int((np.array(p)[t0] != t1).sum()) for p in itertools.permutations(range(3)))
        assert A.moved(t0, t1) == brute


def test_adding_a_positive_weight_never_lowers_the_optimum():
    for seed in range(15):
        W = rand_W(7, 600 + seed)
        before = enumerate_optima(W, 3, 3)[0]
        i, j = np.random.default_rng(seed).choice(7, 2, replace=False)
        W2 = W.copy()
        W2[i, j] = W2[j, i] = max(W[i, j], 0) + 3
        assert enumerate_optima(W2, 3, 3)[0] >= before


def test_planted_groups_without_cross_edges_are_returned():
    n, groups = 12, 3
    W = np.zeros((n, n), dtype=np.int64)
    for g in range(groups):
        for i, j in itertools.combinations(range(4 * g, 4 * g + 4), 2):
            W[i, j] = W[j, i] = 3
    pool = A.solution_pool(W, 3, 4, 1, starts=10, steps=2000)
    best = A.pick(pool, 1.0)
    assert best.total == 3 * 6 * 3 and best.tab == tuple([0] * 4 + [1] * 4 + [2] * 4)


def test_hard_enemy_feasibility_of_a_clique_larger_than_the_table_count():
    pytest.importorskip("ortools")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools import make_results as M

    clique = list(itertools.combinations(range(4), 2))             # vier Gäste, alle Paare Feinde
    assert M.feasible(8, clique, 3, 3) is False                    # drei Tische reichen nicht (ω = 4 > k)
    assert M.feasible(8, clique, 4, 3) is True
    assert M.min_k(8, clique, 3) == 4
