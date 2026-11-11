"""Rechnet die vorgerechneten Messreihen der Demo und schreibt `data/tis_results.json` (Rohdaten je Teil in `tools/raw/`).

Aufruf (Repo-Wurzel, Test-venv):  python tools/make_results.py [fairness|tables|seating|merge|all] [--procs 8]

Teile:
  fairness  n = 24, 4 Tische zu 6, Seeds 1 bis 15, je Klasse (familien: Dichte 15 %, Feinde 10 %; zufall: Dichte 80 %, Feinde 40 %): beste bekannte Summe, Fairness-Kurve der App,
            CP-SAT-Maximin (Beweis-Status) und CP-SAT mit Summen-Untergrenze 95 % und 90 %; dazu Stabilität: Suchrauschen und 6 neue Feindschaften am selben Tisch je Instanz.
  tables    Feindpaare und Mindesttischzahl (CP-SAT-Zulässigkeit, Zeitgrenze 5 s): zufällige Einzelpaare und ganze Familienfehden.
  seating   Sitzfolge: zweistufig (erst Tische nach Summe, dann beste Reihenfolge) gegen gemeinsame Optimierung des Nachbarschafts-Ziels, n = 24.
Der Lauf dauert einige Minuten bis eine halbe Stunde (CP-SAT mit festem Zeitlimit; nur bewiesene Werte werden als bewiesen geführt)."""

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tis_algorithm as A  # noqa: E402
import tis_constants as C  # noqa: E402
import tis_exact as X  # noqa: E402
import tis_runs as R  # noqa: E402
import tis_scenario as S  # noqa: E402
import tis_seating as T  # noqa: E402

RAW = ROOT / "tools" / "raw"
OUT = ROOT / "data" / "tis_results.json"
CLASSES = {"familien": dict(kind="familien", dens=15, enemy=10), "zufall": dict(kind="zufall", dens=80, enemy=40)}
SEEDS = range(1, 16)
CP_TIME = 30
PERTURBATIONS = 6


# --- Fairness und Stabilität ------------------------------------------------------------------------------------------------------------------
def fairness_task(args):
    cls, seed = args
    st = R.Settings(n=24, cap=6, reserve=0, share=95, seed=seed, **CLASSES[cls])
    a = R.analyse(st, polish_fair=False)                        # Heuristik allein: die Spalte „app“ misst die Heuristik gegen den CP-SAT-Beweis
    rows = R.frontier_rows(st, a, polish_fair=False)
    rec = {"cls": cls, "seed": seed, "best": a.best, "app": [{"share": r["share"], "minh": r["minh"], "total": r["total"]} for r in rows],
           "sum_minh": a.summe.minh, "sum_total": a.summe.total}
    mm = X.solve_exact(a.W, a.k, st.cap, "maximin", time_limit=CP_TIME)
    rec["exact_maximin"] = {"minh": mm["obj"], "optimal": mm["optimal"], "total": A.total(a.W, mm["tab"])} if mm else None
    for share in (95, 90):
        r = X.solve_exact(a.W, a.k, st.cap, "maximin", min_total=A.share_threshold(a.best, share / 100.0), time_limit=CP_TIME)
        rec[f"exact{share}"] = {"minh": r["obj"], "optimal": r["optimal"], "total": A.total(a.W, r["tab"])} if r else None
    noise = R.noise_for(st, a)
    changes = []
    for q in range(PERTURBATIONS):
        ch = R.change_experiment(st, a, pair_seed=seed * 100 + q, noise=noise, penalties=(0, 3))
        if ch is not None:
            changes.append({"moved": ch["moved"], "loss_keep": ch["loss_keep"], "pen3_moved": ch["rows"][1]["moved"], "pen3_loss": ch["rows"][1]["loss"]})
    rec["noise"] = noise
    rec["changes"] = changes
    return rec


# --- Feindpaare und Mindesttischzahl ------------------------------------------------------------------------------------------------------------
def feasible(n, enemies, k, cap, tl=5.0):
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    x = [[m.NewBoolVar("") for _ in range(k)] for _ in range(n)]
    for i in range(n):
        m.AddExactlyOne(x[i])
    for t in range(k):
        m.Add(sum(x[i][t] for i in range(n)) <= cap)
        for (i, j) in enemies:
            m.AddBoolOr([x[i][t].Not(), x[j][t].Not()])
    m.Add(x[0][0] == 1)
    for i in range(n):
        for t in range(i + 1, k):
            m.Add(x[i][t] == 0)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = tl
    s.parameters.num_workers = 1
    status = s.Solve(m)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return True
    if status == cp_model.INFEASIBLE:
        return False
    return None


def min_k(n, enemies, cap):
    for k in range(math.ceil(n / cap), n + 1):
        r = feasible(n, enemies, k, cap)
        if r is None:
            return None
        if r:
            return k
    return None


def tables_single_task(args):
    n, cap, tight, p, seed = args
    nn = n if tight else n - cap // 2
    rng = np.random.default_rng(seed * 7919 + nn * 13 + int(p * 1000))
    pairs = [(i, j) for i in range(nn) for j in range(i + 1, nn)]
    enemies = [pairs[q] for q in np.flatnonzero(rng.random(len(pairs)) < p)]
    mk = min_k(nn, enemies, cap)
    tested = changed = unknown = 0
    if mk is not None:
        taken = set(enemies)
        non = [pr for pr in pairs if pr not in taken]
        for q in rng.choice(len(non), size=min(20, len(non)), replace=False):
            ok = feasible(nn, enemies + [non[q]], mk, cap)      # eine zusätzliche Feindschaft kann die Mindesttischzahl nur erhöhen: unzulässig bei mk = geändert
            if ok is None:
                unknown += 1
                continue
            tested += 1
            changed += int(not ok)
    return {"n": nn, "cap": cap, "tight": tight, "p": p, "seed": seed, "ceil": math.ceil(nn / cap), "min_k": mk, "edges": len(enemies), "tested": tested, "changed": changed, "unknown": unknown}


def tables_feud_task(args):
    n, cap, tight, q, seed = args
    nn = n if tight else n - cap // 2
    rng = np.random.default_rng(seed * 101 + nn + int(q * 100))
    sizes, tot = [], 0
    while tot < nn:
        sz = int(min(rng.integers(1, cap + 1), nn - tot))
        sizes.append(sz)
        tot += sz
    fam = np.repeat(np.arange(len(sizes)), sizes)
    F = len(sizes)
    fpairs = [(a, b) for a in range(F) for b in range(a + 1, F)]
    feud = [fp for fp in fpairs if rng.random() < q]

    def edges_of(fl):
        keep = set(fl)
        return [(i, j) for i in range(nn) for j in range(i + 1, nn) if fam[i] != fam[j] and (min(fam[i], fam[j]), max(fam[i], fam[j])) in keep]

    mk = min_k(nn, edges_of(feud), cap)
    tested = changed = 0
    if mk is not None:
        taken = set(feud)
        free = [fp for fp in fpairs if fp not in taken]
        for q2 in rng.choice(len(free), size=min(15, len(free)), replace=False):
            ok = feasible(nn, edges_of(feud + [free[q2]]), mk, cap)
            if ok is None:
                continue
            tested += 1
            changed += int(not ok)
    return {"n": nn, "cap": cap, "tight": tight, "q": q, "seed": seed, "families": F, "feuds": len(feud), "ceil": math.ceil(nn / cap), "min_k": mk, "tested": tested, "changed": changed}


# --- Sitzfolge: zweistufig gegen gemeinsam ------------------------------------------------------------------------------------------------------
_cache = {}


def cyc_val(W, members):
    """Größtes Kreisgewicht der Gäste `members`; der Zwischenspeicher gilt nur für die Instanz, die `seating_task` gerade rechnet (Schlüssel: Gästemenge, Speicher je Instanz geleert)."""
    key = tuple(sorted(members))
    v = _cache.get(key)
    if v is None:
        sub = W[np.ix_(key, key)]
        v = T.best_cycle(sub)[0]
        _cache[key] = v
    return v


def joint_value(W, tab, k):
    return sum(cyc_val(W, list(np.flatnonzero(tab == t))) for t in range(k))


def joint_ls(W, tab, k, cap, max_it=200):
    """Bestes Verbessern (Verschieben und Tauschen) auf der Nachbarschaftssumme: Summe der größten Kreisgewichte aller Tische."""
    tab = tab.copy()
    n = len(tab)
    mem = {t: list(np.flatnonzero(tab == t)) for t in range(k)}
    val = {t: cyc_val(W, mem[t]) for t in range(k)}
    for _ in range(max_it):
        best_d, best_mv = 0, None
        for i in range(n):
            s = tab[i]
            for t in range(k):
                if t != s and len(mem[t]) < cap:
                    d = cyc_val(W, [x for x in mem[s] if x != i]) - val[s] + cyc_val(W, mem[t] + [i]) - val[t]
                    if d > best_d:
                        best_d, best_mv = d, ("m", i, t)
        for i in range(n):
            for j in range(i + 1, n):
                s, t = tab[i], tab[j]
                if s != t:
                    d = cyc_val(W, [x for x in mem[s] if x != i] + [j]) - val[s] + cyc_val(W, [x for x in mem[t] if x != j] + [i]) - val[t]
                    if d > best_d:
                        best_d, best_mv = d, ("s", i, j)
        if best_mv is None:
            break
        if best_mv[0] == "m":
            _, i, t = best_mv
            s = tab[i]
            mem[s].remove(i)
            mem[t].append(i)
            tab[i] = t
        else:
            _, i, j = best_mv
            s, t = tab[i], tab[j]
            mem[s].remove(i)
            mem[t].remove(j)
            mem[s].append(j)
            mem[t].append(i)
            tab[i], tab[j] = t, s
        val[s] = cyc_val(W, mem[s])
        val[t] = cyc_val(W, mem[t])
    return tab, sum(val.values())


SEATING_CONFIGS = [("familien", 15, 10), ("zufall", 80, 40), ("zufall", 80, 30), ("zufall", 30, 30)]


def seating_task(args):
    kind, dens, enemy, seed = args
    _cache.clear()                                                    # ein Worker rechnet mehrere Instanzen: der Zwischenspeicher darf keine fremde Matrix kennen
    st = R.Settings(n=24, cap=6, reserve=0, kind=kind, dens=dens, enemy=enemy, seed=seed)
    W, _, k = R.build(st)
    pool = A.solution_pool(W, k, 6, seed)
    best_tab = np.array(A.pick(pool, 1.0).tab)
    two_stage = joint_value(W, best_tab, k)
    best_joint = two_stage
    starts = [best_tab] + [A.random_start(24, k, 6, np.random.default_rng(seed * 100 + r)) for r in range(6)]
    for stt in starts:
        _, v = joint_ls(W, stt, k, 6)
        best_joint = max(best_joint, v)
    return {"kind": kind, "dens": dens, "enemy": enemy, "seed": seed, "m1_total": A.total(W, best_tab), "two_stage": int(two_stage), "joint": int(best_joint)}


# --- Ablauf ---------------------------------------------------------------------------------------------------------------------------------------
def run(name, fn, tasks, procs):
    RAW.mkdir(parents=True, exist_ok=True)
    out = []
    t0 = time.time()
    with Pool(procs) as p:
        for i, rec in enumerate(p.imap_unordered(fn, tasks), 1):
            out.append(rec)
            if i % 10 == 0 or i == len(tasks):
                print(f"{name}: {i}/{len(tasks)} ({time.time() - t0:.0f} s)", flush=True)
    (RAW / f"{name}.json").write_text(json.dumps(out), encoding="utf-8")
    return out


def merge():
    def load(name):
        return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))

    fair = sorted(load("fairness"), key=lambda r: (r["cls"], r["seed"]))
    single = sorted(load("tables_single"), key=lambda r: (r["n"], r["cap"], not r["tight"], r["p"], r["seed"]))
    feud = sorted(load("tables_feud"), key=lambda r: (r["n"], r["cap"], not r["tight"], r["q"], r["seed"]))
    seating = sorted(load("seating"), key=lambda r: (r["kind"], r["dens"], r["enemy"], r["seed"]))
    data = {
        "meta": {"fairness": f"n = 24, 4 Tische zu 6, Seeds {SEEDS.start} bis {SEEDS.stop - 1}, Klassen {CLASSES}, CP-SAT {CP_TIME} s, {C.EXACT_WORKERS} Arbeiter",
                 "stability": f"{PERTURBATIONS} neue Feindschaften (−5) zwischen Gästen am selben Tisch je Instanz", "tables": "CP-SAT-Zulässigkeit je 5 s", "seating": "n = 24, 4 Tische zu 6"},
        "fairness": fair, "tables_single": single, "tables_feud": feud, "seating": seating,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("geschrieben:", OUT, f"{OUT.stat().st_size / 1024:.0f} KB")


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 8
    if part in ("fairness", "all"):
        run("fairness", fairness_task, [(c, s) for c in CLASSES for s in SEEDS], procs)
    if part in ("tables", "all"):
        run("tables_single", tables_single_task, [(n, cap, tight, p, s) for (n, cap) in ((24, 6), (48, 8)) for tight in (True, False) for p in (0.06, 0.12, 0.20) for s in range(6)], procs)
        run("tables_feud", tables_feud_task, [(n, cap, tight, q, s) for (n, cap) in ((24, 6), (48, 8)) for tight in (True, False) for q in (0.1, 0.25, 0.5) for s in range(8)], procs)
    if part in ("seating", "all"):
        run("seating", seating_task, [(k, d, e, s) for (k, d, e) in SEATING_CONFIGS for s in range(1, 7)], procs)
    if part in ("merge", "all"):
        merge()


if __name__ == "__main__":
    main()
