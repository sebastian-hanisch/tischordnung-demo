"""Kern der Demo (numpy): Tischordnung als kapazitiertes Clique-Partitioning.

Modell: n Gäste, symmetrische ganzzahlige Beziehungsmatrix W (Diagonale 0), höchstens k Tische mit je höchstens `cap` Plätzen.
Glück eines Gastes = Summe der Gewichte zu den Gästen an seinem Tisch. Ziele: **Summe** (Gesamt-Glück, jedes Paar am selben Tisch einmal gezählt) und
**Fairness** (Mindest-Glück, Maximin). Verfahren: Lokalsuche mit Mehrfachstart (Verschieben und Tauschen) und Annealing auf dem Ziel
Summe + lam · n · Mindest-Glück − pen · (Zahl der Gäste, die gegenüber einer Referenz den Tisch wechseln).
Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b); `check_feasible` ist der unabhängige Zulässigkeitsprüfer.
"""

import math
from dataclasses import dataclass

import numpy as np

import tis_constants as C

NEG = -(10 ** 9)


# --- Zielgrößen ---------------------------------------------------------------------------------------------------------------------------
def happiness(W, tab):
    """Glück je Gast: Summe der Gewichte zu den Gästen am selben Tisch."""
    tab = np.asarray(tab)
    same = tab[:, None] == tab[None, :]
    return (W * same).sum(axis=1)


def total(W, tab) -> int:
    """Gesamt-Glück: Summe der Gewichte aller Paare am selben Tisch (jedes Paar einmal)."""
    return int(happiness(W, tab).sum() // 2)


def min_happiness(W, tab) -> int:
    """Mindest-Glück: das Glück des Schlechtestgestellten."""
    return int(happiness(W, tab).min())


def enemies_together(W, tab) -> int:
    """Zahl der Feindpaare (Gewicht < 0), die am selben Tisch sitzen."""
    tab = np.asarray(tab)
    same = np.triu(tab[:, None] == tab[None, :], 1)
    return int(((W < 0) & same).sum())


def canonical(tab) -> tuple:
    """Tischnamen nach der Reihenfolge des ersten Auftretens umbenennen: gleiche Aufteilungen bekommen dieselbe Folge."""
    mapping = {}
    out = []
    for t in tab:
        out.append(mapping.setdefault(int(t), len(mapping)))
    return tuple(out)


def check_feasible(W, tab, k: int, cap: int) -> bool:
    """Jeder Gast hat genau einen Tisch aus 0 bis k − 1, kein Tisch hat mehr als cap Gäste."""
    tab = np.asarray(tab)
    if tab.shape != (len(W),) or len(W) == 0:
        return len(W) == 0 and tab.shape == (0,)
    if tab.min() < 0 or tab.max() >= k:
        return False
    return bool(np.bincount(tab, minlength=k).max() <= cap)


def moved(t0, t1) -> int:
    """Zahl der Gäste, die den Tisch wechseln müssen, wenn die Tischnamen frei umbenannt werden dürfen (beste Zuordnung der Tische, Hungarian)."""
    from scipy.optimize import linear_sum_assignment

    t0 = np.asarray(t0)
    t1 = np.asarray(t1)
    k0, k1 = int(t0.max()) + 1, int(t1.max()) + 1
    M = np.zeros((k0, k1), dtype=np.int64)
    np.add.at(M, (t0, t1), 1)
    r, c = linear_sum_assignment(-M)
    return int(len(t0) - M[r, c].sum())


# --- Suche --------------------------------------------------------------------------------------------------------------------------------
def affinity(W, tab, k):
    """A[i, t] = Summe der Gewichte von Gast i zu allen Gästen an Tisch t."""
    A = np.zeros((len(tab), k), dtype=np.int64)
    for t in range(k):
        A[:, t] = W[:, tab == t].sum(axis=1)
    return A


def random_start(n, k, cap, rng):
    """Zufällige zulässige Aufteilung: Gäste in zufälliger Reihenfolge an einen zufälligen Tisch mit freiem Platz."""
    tab = np.empty(n, dtype=np.int64)
    cnt = np.zeros(k, dtype=np.int64)
    for g in rng.permutation(n):
        t = rng.choice(np.flatnonzero(cnt < cap))
        tab[g] = t
        cnt[t] += 1
    return tab


def local_search(W, tab, k, cap, max_iter=10000):
    """Bestes Verbessern: Gast auf einen Tisch mit freiem Platz verschieben oder zwei Gäste tauschen, bis kein Zug das Gesamt-Glück erhöht."""
    n = len(tab)
    tab = np.array(tab, dtype=np.int64)
    A = affinity(W, tab, k)
    cnt = np.bincount(tab, minlength=k)
    idx = np.arange(n)
    for _ in range(max_iter):
        cur = A[idx, tab]
        D = A - cur[:, None]
        D[idx, tab] = NEG
        D[:, cnt >= cap] = NEG
        best_move = D.max()
        M = A[:, tab] - cur[:, None]
        S = M + M.T - 2 * W
        S[tab[:, None] == tab[None, :]] = NEG
        best_swap = S.max()
        if max(best_move, best_swap) <= 0:
            break
        if best_move >= best_swap:
            i, t = np.unravel_index(np.argmax(D), D.shape)
            s = tab[i]
            A[:, s] -= W[:, i]
            A[:, t] += W[:, i]
            cnt[s] -= 1
            cnt[t] += 1
            tab[i] = t
        else:
            i, j = np.unravel_index(np.argmax(S), S.shape)
            s, t = tab[i], tab[j]
            A[:, s] += W[:, j] - W[:, i]
            A[:, t] += W[:, i] - W[:, j]
            tab[i], tab[j] = t, s
    return tab


def anneal(W, k, cap, steps, seed, lam=0.0, start=None, ref=None, pen=0, t_scale=1.0, floor=None, target=None, floor_w=None):
    """Annealing mit Verschieben und Tauschen auf dem Ziel F = term(Summe) + lam · Fairness-Term − pen · #(Tisch ≠ ref).

    * lam = 0, pen = 0: reine Summe.
    * lam > 0, `target` = None: Fairness-Term n · Mindest-Glück (Summe als Nebenziel). Mit `target` = m: Fairness-Term Σ_i min(Glück_i, m), also der Wert, bei dem
      jeder Gast unter m zählt (die Summe der Fehlbeträge hat Gefälle für alle Gäste, nicht nur für den Schlechtestgestellten).
    * `floor`: Mindest-Gesamt-Glück; darunter zählt jeder fehlende Punkt der Summe mit dem Gewicht `floor_w` (Standard lam · n), die Nebenbedingung wird fast hart.
    * `ref` (Referenz-Aufteilung, gleiche Tischnamen) mit pen > 0: jeder Gast, der gegenüber ref den Tisch wechselt, kostet pen Punkte (Umzugsstrafe).
    Temperatur geometrisch von T0 auf 0,05; T0 = t_scale · max(1, 6 · Mittel(|W|)) · (1 + lam). Gibt die Aufteilung mit dem besten F zurück, mit `floor` den besten Stand, der die Untergrenze hält (sonst den mit dem besten F)."""
    rng = np.random.default_rng(seed)
    n = len(W)
    tab = np.array(start, dtype=np.int64) if start is not None else random_start(n, k, cap, rng)
    idx = np.arange(n)
    A = affinity(W, tab, k)
    cnt = np.bincount(tab, minlength=k)
    use_h = lam > 0
    use_ref = ref is not None and pen > 0
    ref = np.asarray(ref) if ref is not None else None
    h = A[idx, tab].copy()
    tot = int(h.sum() // 2)
    dist = int((tab != ref).sum()) if use_ref else 0
    fw = floor_w if floor_w is not None else lam * n

    def term(tt):
        return tt if floor is None or tt >= floor else floor + fw * (tt - floor)

    def fair(hh):
        if not use_h:
            return 0.0
        return lam * (n * hh.min() if target is None else np.minimum(hh, target).sum())

    fcur = fair(h)
    cur = term(tot) + fcur - pen * dist
    best, best_tab = cur, tab.copy()
    best_ok, ok_tab = (cur, tab.copy()) if floor is not None and tot >= floor else (-math.inf, None)   # bester Stand, der die Summen-Untergrenze hält
    t0 = max(1.0, float(np.abs(W).mean() * 6)) * (1 + lam) * t_scale
    alpha = (0.05 / t0) ** (1.0 / steps)
    T = t0
    us = rng.random(steps)
    ii = rng.integers(0, n, steps)
    jj = rng.integers(0, n, steps)
    tt = rng.integers(0, k, steps)
    ur = rng.random(steps)
    for s in range(steps):
        i = ii[s]
        si = tab[i]
        if us[s] < 0.5:
            t = tt[s]
            if t == si or cnt[t] >= cap:
                T *= alpha
                continue
            d_tot = int(A[i, t] - A[i, si])
            h2 = None
            new_f = fcur
            if use_h:
                col = W[:, i]
                h2 = h - col * (tab == si) + col * (tab == t)
                h2[i] = A[i, t]
                new_f = fair(h2)
            d_dist = (int(t != ref[i]) - int(si != ref[i])) if use_ref else 0
            new = term(tot + d_tot) + new_f - pen * (dist + d_dist)
            if new >= cur or ur[s] < math.exp((new - cur) / T):
                A[:, si] -= W[:, i]
                A[:, t] += W[:, i]
                cnt[si] -= 1
                cnt[t] += 1
                tab[i] = t
                tot += d_tot
                fcur = new_f
                dist += d_dist
                if use_h:
                    h = h2
                cur = new
        else:
            j = jj[s]
            sj = tab[j]
            if sj == si:
                T *= alpha
                continue
            d_tot = int(A[i, sj] - A[i, si] + A[j, si] - A[j, sj] - 2 * W[i, j])
            h2 = None
            new_f = fcur
            if use_h:
                h2 = h + (W[:, j] - W[:, i]) * (tab == si) + (W[:, i] - W[:, j]) * (tab == sj)
                h2[i] = A[i, sj] - W[i, j]
                h2[j] = A[j, si] - W[j, i]
                new_f = fair(h2)
            d_dist = 0
            if use_ref:
                d_dist = int(sj != ref[i]) - int(si != ref[i]) + int(si != ref[j]) - int(sj != ref[j])
            new = term(tot + d_tot) + new_f - pen * (dist + d_dist)
            if new >= cur or ur[s] < math.exp((new - cur) / T):
                A[:, si] += W[:, j] - W[:, i]
                A[:, sj] += W[:, i] - W[:, j]
                tab[i], tab[j] = sj, si
                tot += d_tot
                fcur = new_f
                dist += d_dist
                if use_h:
                    h = h2
                cur = new
        if cur > best:
            best, best_tab = cur, tab.copy()
        if floor is not None and tot >= floor and cur > best_ok:
            best_ok, ok_tab = cur, tab.copy()
        T *= alpha
    return ok_tab if ok_tab is not None else best_tab


# --- Lösungsmenge, Fairness-Kurve ---------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Candidate:
    total: int
    minh: int
    tab: tuple


def _candidate(W, tab) -> Candidate:
    h = happiness(W, tab)
    return Candidate(int(h.sum() // 2), int(h.min()), canonical(tab))


def solution_pool(W, k, cap, seed, starts=C.LS_STARTS, steps=C.ANNEAL_STEPS):
    """Summen-Lösungen: `starts` Lokalsuchen von Zufallsstarts und ein Annealing-Lauf auf der Summe. Gibt alle gefundenen verschiedenen Aufteilungen zurück."""
    rng = np.random.default_rng(seed)
    n = len(W)
    found = {}
    for _ in range(starts):
        cand = _candidate(W, local_search(W, random_start(n, k, cap, rng), k, cap))
        found[cand.tab] = cand
    cand = _candidate(W, anneal(W, k, cap, steps, seed * 100))
    found[cand.tab] = cand
    return list(found.values())


def best_total(pool) -> int:
    """Beste bekannte Summe der Lösungsmenge (nicht bewiesen optimal)."""
    return max(c.total for c in pool)


def share_threshold(best: int, share: float) -> int:
    """Mindest-Gesamt-Glück einer Lösung, die `share` der besten Summe behalten soll (aufgerundet; bei best ≤ 0 keine Lockerung)."""
    if best <= 0:
        return best
    return math.ceil(round(share * best, 9))


def pick(pool, share: float) -> Candidate:
    """Lösung mit dem größten Mindest-Glück unter denen, die mindestens `share` der besten Summe behalten; bei Gleichstand die mit der größeren Summe.
    share = 1: Summen-Lösung, bei gleicher Summe zugunsten der Fairness entschieden."""
    thr = share_threshold(best_total(pool), share)
    ok = [c for c in pool if c.total >= thr]
    return max(ok, key=lambda c: (c.minh, c.total, c.tab))


def fair_search(W, k, cap, pool, share, seed, steps=C.FAIR_STEPS):
    """Sucht Aufteilungen mit größerem Mindest-Glück als alle bisher gefundenen, die mindestens `share` der besten Summe behalten, und gibt sie als neue Kandidaten zurück.

    Zielwert m steigt Schritt für Schritt ab dem besten bisherigen Mindest-Glück + 1: Annealing auf der Summe der Fehlbeträge unter m (Gewicht 1) mit Summen-Untergrenze
    (Gewicht 8 je fehlendem Summenpunkt), gestartet von den (höchstens drei) besten Kandidaten, die die Untergrenze halten, zwei Seeds je Zielwert;
    schlägt kein Lauf fehl, steigt m, sonst endet die Suche. Heuristik: ein gefundenes Mindest-Glück ist eine Untergrenze des möglichen."""
    thr = share_threshold(best_total(pool), share)
    bases = sorted((c for c in pool if c.total >= thr), key=lambda c: (-c.minh, -c.total, c.tab))[:3]
    best = bases[0].minh
    new = []
    m = best + 1
    while True:
        found = False
        for tr in range(2):
            for bi, base in enumerate(bases):
                t = anneal(W, k, cap, steps, seed * 13 + m * 5 + tr * 3 + bi, lam=1.0, start=base.tab, t_scale=0.6, floor=thr, target=m, floor_w=8.0)
                cand = _candidate(W, t)
                if cand.total >= thr and cand.minh >= m:
                    new.append(cand)
                    best = cand.minh
                    found = True
                    break
            if found:
                break
        if not found:
            return new
        m = best + 1


def frontier(W, k, cap, pool, seed, shares=C.SHARES):
    """Fairness-Kurve: das beste gefundene Mindest-Glück je Anteil der besten Summe. Die Anteile werden vom engsten zum lockersten gerechnet,
    jede gefundene Lösung gilt auch für die lockereren Anteile (die Kurve fällt nie mit dem Anteil); Anteil 1,0 bekommt keine eigene Suche. Gibt (Zeilen, erweiterte Lösungsmenge) zurück."""
    pool = list(pool)
    for sh in sorted(shares, reverse=True):
        if sh < 1:
            pool += fair_search(W, k, cap, pool, sh, seed)
    rows = []
    best = best_total(pool)
    for sh in shares:
        c = pick(pool, sh)
        rows.append({"share": sh, "threshold": share_threshold(best, sh), "minh": c.minh, "total": c.total, "tab": c.tab})
    return rows, pool


# --- Änderung ------------------------------------------------------------------------------------------------------------------------------
def nearest_optimum_distance(pool, ref) -> int:
    """Kleinste Zahl von Gästen, die gegenüber `ref` den Tisch wechseln müssten, unter allen gefundenen Lösungen mit der besten Summe der Menge."""
    best = best_total(pool)
    return min(moved(ref, c.tab) for c in pool if c.total == best)


def noise_distance(pool_a, pool_b) -> int:
    """Suchrauschen: kleinster Abstand zwischen den besten Lösungen zweier unabhängiger Läufe auf derselben Instanz (Tischnamen frei)."""
    ba, bb = best_total(pool_a), best_total(pool_b)
    return min(moved(a.tab, b.tab) for a in pool_a if a.total == ba for b in pool_b if b.total == bb)


def add_enemy_pair(W, i, j, weight=C.NEW_ENEMY_WEIGHT):
    """Kopie von W mit dem Paargewicht weight (Feind: −5) zwischen i und j."""
    W2 = W.copy()
    W2[i, j] = W2[j, i] = weight
    return W2


def random_pair_at_same_table(tab, seed):
    """Ein zufälliges Paar (i, j), i < j, das am selben Tisch sitzt (gleichverteilt unter allen solchen Paaren); None, wenn niemand mit einem anderen Gast am Tisch sitzt.
    Daran wird in der App „plötzlich verfeindet“ gezeigt: eine Feindschaft, die die Aufteilung trifft."""
    tab = np.asarray(tab)
    ii, jj = np.nonzero(np.triu(tab[:, None] == tab[None, :], 1))
    if len(ii) == 0:
        return None
    q = int(np.random.default_rng(seed).integers(len(ii)))
    return int(ii[q]), int(jj[q])


def reoptimise_with_penalty(W2, k, cap, ref, pen, seed, steps=C.REOPT_STEPS):
    """Neuberechnung nach einer Änderung mit Umzugsstrafe: Annealing von der alten Aufteilung `ref` aus auf Summe − pen · Zahl der Wechsler."""
    t = anneal(W2, k, cap, steps, seed, start=ref, ref=ref, pen=pen, t_scale=0.4)
    return _candidate(W2, t)
