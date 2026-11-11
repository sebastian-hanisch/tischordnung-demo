"""Sitzfolge am runden Tisch: größtes Kreisgewicht über alle Reihenfolgen (Hamiltonkreis, Held-Karp, exakt).

Nachbarschafts-Ziel: nur Gäste, die nebeneinander sitzen, zählen (jede Kante des Kreises einmal). Das ist ein anderes Ziel als „am selben Tisch“: ein Feind darf am Tisch sitzen,
wenn er nicht neben dem Gast sitzt. Held-Karp: Zustände (Menge der besuchten Gäste ohne Gast 0, letzter Gast), Rechenzeit wächst mit 2^c · c²; bis 12 Plätze deutlich unter einer Sekunde.
"""

import numpy as np

NEG = -(10 ** 9)


def cycle_weight(Wsub, order) -> int:
    """Summe der Gewichte entlang der Reihenfolge (zyklisch). Zwei Gäste: eine Kante; höchstens ein Gast: 0."""
    order = list(order)
    c = len(order)
    if c <= 1:
        return 0
    if c == 2:
        return int(Wsub[order[0], order[1]])
    return int(sum(Wsub[order[q], order[(q + 1) % c]] for q in range(c)))


def best_cycle(Wsub):
    """Größtes Kreisgewicht und eine zugehörige Reihenfolge (Indizes in Wsub, beginnend mit 0). Exakt per Held-Karp."""
    Wsub = np.asarray(Wsub)
    c = len(Wsub)
    if c == 0:
        return 0, []
    if c == 1:
        return 0, [0]
    if c == 2:
        return int(Wsub[0, 1]), [0, 1]
    m = c - 1                                    # Gäste 1 bis c − 1 als Bits
    size = 1 << m
    dp = np.full((size, m), NEG, dtype=np.int64)
    parent = np.full((size, m), -1, dtype=np.int64)
    for j in range(m):
        dp[1 << j, j] = Wsub[0, j + 1]
    Wr = Wsub[1:, 1:]
    for mask in range(1, size):
        row = dp[mask]
        valid = row > NEG // 2
        if not valid.any():
            continue
        for j in range(m):
            if mask & (1 << j):
                continue
            cand = np.where(valid, row + Wr[:, j], NEG)
            i = int(np.argmax(cand))
            v = int(cand[i])
            m2 = mask | (1 << j)
            if v > dp[m2, j]:
                dp[m2, j] = v
                parent[m2, j] = i
    final = dp[size - 1] + Wsub[1:, 0]
    j = int(np.argmax(final))
    best = int(final[j])
    order = []
    mask = size - 1
    while j != -1:
        order.append(j + 1)
        pj = int(parent[mask, j])
        mask ^= 1 << j
        j = pj
    order.append(0)
    order.reverse()
    return best, order


def table_orders(W, tab, k):
    """Je Tisch: Gäste (Indizes), bestes Kreisgewicht und Reihenfolge (als Gast-Indizes, beginnend beim kleinsten Index)."""
    tab = np.asarray(tab)
    rows = []
    for t in range(k):
        members = [int(g) for g in np.flatnonzero(tab == t)]
        if not members:
            rows.append({"table": t, "guests": [], "cycle": 0, "order": [], "table_sum": 0})
            continue
        sub = W[np.ix_(members, members)]
        w, order = best_cycle(sub)
        rows.append({"table": t, "guests": members, "cycle": int(w), "order": [members[q] for q in order], "table_sum": int(sub.sum() // 2)})
    return rows
