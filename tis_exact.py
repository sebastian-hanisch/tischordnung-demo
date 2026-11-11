"""Exakter Weg (OR-Tools CP-SAT), nur für den Tab „Exakt“ und die Tests: Summe und Fairness (Maximin) mit Beweis-Status.

Ein Tischzuordnungs-Modell mit Binärvariablen x[i][t] (Gast i an Tisch t) und Paarvariablen y[i][j] (am selben Tisch). Symmetriebrechung: Gast 0 an Tisch 0, Gast i nur an
Tisch ≤ i. Der Status wird ausgewiesen: OPTIMAL heißt bewiesen, FEASIBLE heißt Zeitgrenze erreicht (der Wert ist dann nur eine Untergrenze)."""

import numpy as np

import tis_constants as C


def solve_exact(W, k, cap, objective="sum", min_total=None, time_limit=C.EXACT_TIME, workers=C.EXACT_WORKERS, hint=None):
    """CP-SAT. objective: „sum“ (Gesamt-Glück maximieren) oder „maximin“ (Mindest-Glück maximieren, optional mit Gesamt-Glück ≥ min_total).
    `hint`: Aufteilung als Startvorschlag (muss die Tischnamen 0 bis k − 1 verwenden). Gibt {obj, bound, optimal, tab} zurück oder None, wenn keine Lösung gefunden wurde (Zeitgrenze ohne Lösung oder unzulässig)."""
    from ortools.sat.python import cp_model

    n = len(W)
    m = cp_model.CpModel()
    x = [[m.NewBoolVar(f"x{i}_{t}") for t in range(k)] for i in range(n)]
    for i in range(n):
        m.AddExactlyOne(x[i])
    for t in range(k):
        m.Add(sum(x[i][t] for i in range(n)) <= cap)
    m.Add(x[0][0] == 1)
    for i in range(n):
        for t in range(i + 1, k):
            m.Add(x[i][t] == 0)
    y = {}
    for i in range(n):
        for j in range(i + 1, n):
            w = int(W[i, j])
            if w == 0:
                continue
            v = m.NewBoolVar(f"y{i}_{j}")
            y[(i, j)] = v
            for t in range(k):
                if w > 0:
                    m.AddBoolOr([v.Not(), x[i][t].Not(), x[j][t]])
                    m.AddBoolOr([v.Not(), x[j][t].Not(), x[i][t]])
                else:
                    m.AddBoolOr([x[i][t].Not(), x[j][t].Not(), v])
    tot = sum(int(W[i, j]) * v for (i, j), v in y.items())
    if objective == "sum":
        m.Maximize(tot)
    else:
        z = m.NewIntVar(-10 ** 5, 10 ** 5, "z")
        for i in range(n):
            m.Add(z <= sum(int(W[min(i, j), max(i, j)]) * y[(min(i, j), max(i, j))] for j in range(n) if j != i and (min(i, j), max(i, j)) in y))
        m.Maximize(z)
        if min_total is not None:
            m.Add(tot >= int(min_total))
    if hint is not None:
        for i in range(n):
            for t in range(k):
                m.AddHint(x[i][t], 1 if int(hint[i]) == t else 0)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = time_limit
    s.parameters.num_workers = workers
    s.parameters.random_seed = 1
    status = s.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    tab = np.array([[s.Value(x[i][t]) for t in range(k)].index(1) for i in range(n)], dtype=np.int64)
    return {"obj": int(round(s.ObjectiveValue())), "bound": float(s.BestObjectiveBound()), "optimal": status == cp_model.OPTIMAL, "tab": tab}
