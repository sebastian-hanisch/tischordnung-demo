"""Einstellungen der App und die Rechenläufe (pure Funktionen, in der App mit st.cache_data umhüllt; der Schlüssel enthält alle Eingaben einschließlich Zufalls-Seed)."""

from dataclasses import dataclass

import numpy as np

import tis_algorithm as A
import tis_constants as C
import tis_exact as X
import tis_scenario as S


@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    cap: int = C.DEFAULT_CAP
    reserve: int = C.DEFAULT_RESERVE
    kind: str = C.DEFAULT_KIND
    dens: int = C.DEFAULT_DENS
    enemy: int = C.DEFAULT_ENEMY
    fam: int = C.DEFAULT_FAM
    share: int = C.DEFAULT_SHARE
    pen: int = C.DEFAULT_PEN
    seed: int = C.DEFAULT_SEED

    @property
    def k(self) -> int:
        return S.table_count(self.n, self.cap, self.reserve)

    @property
    def instance_seed(self) -> int:
        """Zufalls-Seed der Beziehungsmatrix: Seed · 1000 + n (so entstehen die Instanzen der Vormessung für n = 24 und Seeds 1 bis 15)."""
        return self.seed * 1000 + self.n

    @property
    def run_seed(self) -> int:
        """Zufalls-Seed der Suche."""
        return self.seed


def build(settings: Settings):
    """(W, Familienbezeichnung, Tischzahl) aus den Einstellungen."""
    W, labels = S.make_instance(settings.kind, settings.n, settings.dens / 100.0, settings.enemy / 100.0, settings.instance_seed, fam=settings.fam)
    return W, labels, settings.k


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    W: np.ndarray
    labels: np.ndarray
    k: int
    pool: tuple            # alle gefundenen Kandidaten (Summen-Lösungen und fairere Lösungen)
    summe: A.Candidate     # beste bekannte Summe, bei Gleichstand zugunsten der Fairness
    fair: A.Candidate      # größtes gefundenes Mindest-Glück bei mindestens `share` % der besten Summe
    best: int              # beste bekannte Summe (nicht bewiesen optimal)
    threshold: int         # Mindest-Gesamt-Glück der fairen Lösung
    valid: bool            # beide Lösungen bestehen den Zulässigkeitsprüfer
    fair_status: str       # „bewiesen“ (CP-SAT bewies das Mindest-Glück unter der Summen-Untergrenze), „nicht bewiesen“ (Zeitgrenze) oder „Heuristik“ (über 24 Gäste, ohne CP-SAT)


def polish(W, k, cap, pool, share, time_limit=None):
    """Fairness-Lösung nachbessern (nur bis C.EXACT_N_MAX Gäste): CP-SAT maximiert das Mindest-Glück unter der Summen-Untergrenze, gestartet von der besten gefundenen Lösung.
    Gibt (erweiterte Lösungsmenge, Status) zurück; Status „bewiesen“, „nicht bewiesen“ oder „Heuristik“ (zu viele Gäste oder keine Lösung in der Zeitgrenze)."""
    if len(W) > C.EXACT_N_MAX:
        return pool, "Heuristik"
    thr = A.share_threshold(A.best_total(pool), share)
    start = A.pick(pool, share)
    res = X.solve_exact(W, k, cap, "maximin", min_total=thr, time_limit=time_limit if time_limit is not None else C.POLISH_TIME, hint=np.array(start.tab))
    if res is None:
        return pool, "Heuristik"
    cand = A._candidate(W, res["tab"])
    if cand.total >= thr and A.check_feasible(W, res["tab"], k, cap):
        pool = pool + [cand]
    return pool, "bewiesen" if res["optimal"] else "nicht bewiesen"


def analyse(settings: Settings, polish_fair: bool = True) -> Analysis:
    """Summen-Lösung (Lokalsuche 30 Starts + Simulated Annealing) und Fairness-Lösung (Simulated Annealing mit Zielwert und Summen-Untergrenze, bis 24 Gäste von CP-SAT nachgebessert) auf der Instanz der Einstellungen."""
    W, labels, k = build(settings)
    pool = A.solution_pool(W, k, settings.cap, settings.run_seed)
    share = settings.share / 100.0
    status = "Heuristik"
    if share < 1:
        pool = pool + A.fair_search(W, k, settings.cap, pool, share, settings.run_seed)
        if polish_fair:
            pool, status = polish(W, k, settings.cap, pool, share)
    summe = A.pick(pool, 1.0)
    fair = A.pick(pool, share)
    best = A.best_total(pool)
    valid = A.check_feasible(W, summe.tab, k, settings.cap) and A.check_feasible(W, fair.tab, k, settings.cap)
    return Analysis(settings, W, labels, k, tuple(pool), summe, fair, best, A.share_threshold(best, share), valid, status)


def frontier_rows(settings: Settings, a: Analysis, polish_fair: bool = True):
    """Fairness-Kurve über die Anteile C.SHARES (und den eingestellten Anteil) auf der Lösungsmenge der Analyse; bis 24 Gäste wird jeder Anteil unter 100 % von CP-SAT nachgebessert.
    Jede Zeile hat zusätzlich den Status des Mindest-Glücks („bewiesen“, „nicht bewiesen“, „Heuristik“)."""
    shares = tuple(sorted(set(C.SHARES) | {settings.share / 100.0}, reverse=True))
    pool = list(a.pool)
    status = {}
    for sh in shares:                                           # vom engsten zum lockersten Anteil; Lösungen gelten auch für lockerere
        if sh < 1:
            pool = pool + A.fair_search(a.W, a.k, settings.cap, pool, sh, settings.run_seed)
            if polish_fair:
                pool, status[sh] = polish(a.W, a.k, settings.cap, pool, sh)
            else:
                status[sh] = "Heuristik"
    best = A.best_total(pool)
    rows = []
    for sh in shares:
        c = A.pick(pool, sh)
        rows.append({"share": sh, "threshold": A.share_threshold(best, sh), "minh": c.minh, "total": c.total, "tab": c.tab, "status": status.get(sh, "Heuristik")})
    return rows


def noise_for(settings: Settings, a: Analysis) -> int:
    """Suchrauschen: Abstand der besten Lösungen zweier unabhängiger Läufe auf der ungestörten Instanz (Tischnamen frei)."""
    pool_b = A.solution_pool(a.W, a.k, settings.cap, settings.run_seed + C.NOISE_SEED_OFFSET)
    return A.noise_distance(list(a.pool), pool_b)


def change_experiment(settings: Settings, a: Analysis, pair_seed: int | None = None, noise: int | None = None, penalties=C.PENALTIES):
    """Eine Feindschaft (−5) zwischen zwei Gästen, die in der Summen-Lösung am selben Tisch sitzen, die Neuberechnung und die Wirkung der Umzugsstrafe.

    Rückgabe: Paar, neue beste Summe, Gäste, die bei Neuberechnung (nächstes gefundenes Optimum) den Tisch wechseln, Wertverlust beim Behalten der alten Aufteilung in Prozent der neuen
    besten Summe, Suchrauschen (Abstand zweier unabhängiger Läufe auf der ungestörten Instanz) und je Umzugsstrafe (Gäste, die wechseln, Wertverlust in Prozent)."""
    pair_seed = settings.run_seed + 7 if pair_seed is None else pair_seed
    ref = np.array(a.summe.tab)
    pair = A.random_pair_at_same_table(ref, pair_seed)
    if pair is None:
        return None
    W2 = A.add_enemy_pair(a.W, *pair)
    k, cap = a.k, settings.cap
    keep = A.total(W2, ref)
    pool2 = A.solution_pool(W2, k, cap, pair_seed + 4) + [A._candidate(W2, ref)]      # die alte Aufteilung ist selbst ein Kandidat: bleibt sie die beste, wechselt niemand
    penalised = {pen: A.reoptimise_with_penalty(W2, k, cap, ref, pen, pair_seed + 6) for pen in penalties if pen > 0}
    pool2 = pool2 + list(penalised.values())                                         # auch die Läufe mit Umzugsstrafe suchen die beste neue Summe mit
    best2 = A.best_total(pool2)
    if noise is None:
        noise = noise_for(settings, a)
    rows = []
    for pen in penalties:
        if pen == 0:
            rows.append({"pen": 0, "moved": A.nearest_optimum_distance(pool2, ref), "loss": 0.0})
        else:
            c = penalised[pen]
            rows.append({"pen": pen, "moved": A.moved(ref, c.tab), "loss": 100.0 * (best2 - c.total) / best2 if best2 > 0 else 0.0})
    return {
        "pair": pair, "n": settings.n, "new_best": best2, "keep_total": keep, "moved": rows[0]["moved"],
        "loss_keep": 100.0 * (best2 - keep) / best2 if best2 > 0 else 0.0, "noise": noise, "rows": rows,
    }


def search_table(settings: Settings, a: Analysis):
    """Wie weit reicht die Suche? Wert und Lücke zum besten bekannten Wert für Lokalsuche mit 1, 10 und 30 Starts und für Simulated Annealing."""
    W, k, cap = a.W, a.k, settings.cap
    n = len(W)
    rng = np.random.default_rng(settings.run_seed + 3)
    local = [A.total(W, A.local_search(W, A.random_start(n, k, cap, rng), k, cap)) for _ in range(C.LS_STARTS)]
    anneal_val = A.total(W, A.anneal(W, k, cap, C.ANNEAL_STEPS, settings.run_seed + 4))
    best = max(a.best, max(local), anneal_val)
    rows = [
        {"name": "Lokalsuche, 1 Start", "value": local[0]},
        {"name": "Lokalsuche, 10 Starts", "value": max(local[:10])},
        {"name": f"Lokalsuche, {C.LS_STARTS} Starts", "value": max(local)},
        {"name": f"Simulated Annealing, {C.ANNEAL_STEPS} Schritte", "value": anneal_val},
    ]
    for r in rows:
        r["gap"] = 100.0 * (best - r["value"]) / best if best > 0 else 0.0
    return {"rows": rows, "best": best}


def exact_run(settings: Settings, a: Analysis, objective: str, min_total: int | None):
    """CP-SAT (nur Tab Exakt): „sum“ oder „maximin“ mit Summen-Untergrenze; das Ergebnis trägt zusätzlich das Gesamt-Glück der gefundenen Aufteilung."""
    import tis_exact as X   # lazy: OR-Tools erst im Tab Exakt laden

    res = X.solve_exact(a.W, a.k, settings.cap, objective, min_total=min_total)
    if res is None:
        return None
    res = dict(res)
    res["total"] = A.total(a.W, res["tab"])
    return res
