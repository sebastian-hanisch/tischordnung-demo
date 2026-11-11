"""Verdikte (reine Funktionen: Zeilen hinein, (Art, Text) heraus) und Zusammenfassungen der vorgerechneten Messreihen.

Jedes Verdikt der App steht hier: die App ruft `getattr(st, Art)(Text)`; `tests/test_verdicts.py` prüft Schwellen und jede Zahl im Text an handgesetzten Zeilen."""

from statistics import mean

import tis_constants as C
from tis_format import de


# --- Kernfrage a: Preis der Fairness ------------------------------------------------------------------------------------------------------------
def _row(rows, share):
    return next(r for r in rows if abs(r["share"] - share) < 1e-9)


def loss_percent(total_sum: int, total_fair: int) -> float:
    """Wie viel Prozent der Summe die faire Lösung gegenüber der Summen-Lösung verliert (bezogen auf die Summen-Lösung); ohne positive Summe 0."""
    return 100.0 * (total_sum - total_fair) / total_sum if total_sum > 0 else 0.0


def _status_suffix(rows: list[dict]) -> str:
    """Satz zum Beweis-Status der Zeilen unter 100 %: wie viele Anteile CP-SAT als größtmöglich bewiesen hat; ohne CP-SAT der Hinweis auf die Heuristik."""
    states = [r.get("status", "Heuristik") for r in rows if r["share"] < 1]
    if all(st == "Heuristik" for st in states):
        return " Heuristik: die Werte unter 100 % sind Untergrenzen des Möglichen."
    proven = sum(1 for st in states if st == "bewiesen")
    return f" CP-SAT hat das Mindest-Glück bei {proven} von {len(states)} Anteilen unter 100 % als größtmöglich bewiesen (bei der jeweiligen Summen-Untergrenze), die übrigen sind Untergrenzen."


def verdict_fairness(rows: list[dict]) -> tuple[str, str]:
    """Verdikt der Fairness-Kurve: was ein Verzicht von höchstens 5 %, 10 % oder 20 % der Summe dem Schlechtestgestellten bringt. `rows`: Zeilen mit share, minh, total (Anteile 1,0, 0,95, 0,9, 0,8)."""
    r0, r95, r90, r80 = (_row(rows, s) for s in (1.0, 0.95, 0.9, 0.8))
    neg = f" Der Schlechtestgestellte steht in der Summen-Lösung bei {r0['minh']} Punkten, also unter null." if r0["minh"] < 0 else ""
    d95 = r95["minh"] - r0["minh"]
    if d95 >= 2:
        return "success", (f"Mit höchstens 5 % weniger Summe ({r95['total']} statt {r0['total']}, {de(loss_percent(r0['total'], r95['total']))} % weniger) steigt das Mindest-Glück von "
                           f"**{r0['minh']}** auf **{r95['minh']}** Punkte.{neg}{_status_suffix(rows)}")
    if d95 == 1:
        return "info", (f"Mit höchstens 5 % weniger Summe ({r95['total']} statt {r0['total']}) steigt das Mindest-Glück nur von {r0['minh']} auf {r95['minh']} Punkt mehr; "
                        f"bei höchstens 10 % sind es {r90['minh']}, bei höchstens 20 % {r80['minh']}.{neg}{_status_suffix(rows)}")
    if r90["minh"] > r0["minh"]:
        return "info", (f"Bis 5 % Verzicht bleibt das Mindest-Glück bei {r0['minh']}; erst bei höchstens 10 % weniger Summe ({r90['total']} statt {r0['total']}) steigt es auf {r90['minh']}.{neg}{_status_suffix(rows)}")
    if r80["minh"] > r0["minh"]:
        return "info", (f"Bis 10 % Verzicht bleibt das Mindest-Glück bei {r0['minh']}; erst bei höchstens 20 % weniger Summe ({r80['total']} statt {r0['total']}) steigt es auf {r80['minh']}.{neg}{_status_suffix(rows)}")
    return "warning", (f"Hier gibt es keinen Konflikt zwischen Summe und Fairness, den die Suche findet: Auch bei höchstens 20 % weniger Summe bleibt das Mindest-Glück bei {r0['minh']}.{neg} "
                       f"{_status_suffix(rows)}")


def verdict_fair_choice(summe_total: int, summe_minh: int, fair_total: int, fair_minh: int, share: int, status: str = "Heuristik") -> tuple[str, str]:
    """Verdikt unter den Kennzahlen des Saalplans: Summen-Lösung gegen Fairness-Lösung beim eingestellten Anteil (Prozent der besten Summe) und deren Beweis-Status."""
    proof = {"bewiesen": "bewiesen größtmöglich bei dieser Summen-Untergrenze (CP-SAT)", "nicht bewiesen": f"CP-SAT erreichte die Zeitgrenze von {C.POLISH_TIME} Sekunden: nicht bewiesen",
             "Heuristik": "Heuristik: eine Untergrenze des Möglichen"}[status]
    if fair_minh > summe_minh:
        return "success", (f"Fairness-Lösung ({share} % der besten Summe): Mindest-Glück **{fair_minh}** statt {summe_minh}, Gesamt-Glück {fair_total} statt {summe_total} "
                           f"({de(loss_percent(summe_total, fair_total))} % weniger); {proof}.")
    if status == "bewiesen":
        return "info", f"Bei {share} % der besten Summe ist kein höheres Mindest-Glück als {summe_minh} möglich (CP-SAT hat es bewiesen): die Summen-Lösung ist hier schon die faire Wahl."
    return "info", (f"Bei {share} % der besten Summe findet die Suche kein höheres Mindest-Glück als {summe_minh} ({proof}); der Tab Exakt rechnet es bis 24 Gäste nach.")


# --- Kernfrage b: Preis einer Änderung ----------------------------------------------------------------------------------------------------------
def verdict_change(res: dict) -> tuple[str, str]:
    """Verdikt der Änderung: Gäste, die bei Neuberechnung den Tisch wechseln, gegen Wertverlust beim Behalten, mit der Suchrauschen-Kontrolle.
    `res`: n, moved, loss_keep (Prozent), noise, rows (je Umzugsstrafe pen, moved, loss)."""
    n, moved, noise = res["n"], res["moved"], res["noise"]
    base = (f"Eine neue Feindschaft am selben Tisch: die Neuberechnung versetzt {moved} von {n} Gästen ({de(100.0 * moved / n)} %), die alte Aufteilung zu behalten kostet {de(res['loss_keep'])} % der neuen Summe. "
            f"Suchrauschen ohne Änderung: {noise} Gäste.")
    if moved <= noise:
        return "warning", base + " Der Versatz liegt nicht über dem Suchrauschen: bei dieser Größe zeigt die Suche hier keinen Befund."
    pen_rows = [r for r in res["rows"] if r["pen"] > 0]
    cheap = [r for r in pen_rows if r["moved"] < moved]
    if cheap:
        r = cheap[0]
        who = "wechselt niemand" if r["moved"] == 0 else ("wechselt nur 1 Gast" if r["moved"] == 1 else f"wechseln nur {r['moved']} Gäste")
        return "success", base + f" Mit Umzugsstrafe {r['pen']} {who}, der Wertverlust gegen die beste neue Summe beträgt {de(r['loss'])} %."
    return "info", base + " Auch mit Umzugsstrafe sinkt die Zahl der Wechsler in der getesteten Spanne nicht."


# --- Experiment: wie weit reicht die Suche ------------------------------------------------------------------------------------------------------
def verdict_search(rows: list[dict], best: int) -> tuple[str, str]:
    """Verdikt: Lücke der einfachen Verfahren zum besten bekannten Wert (nicht bewiesen). `rows`: name, value, gap (Prozent)."""
    first, last = rows[0], rows[2]
    ann = rows[3]
    return "info", (f"Bester bekannter Wert: {best} (nicht bewiesen optimal). {first['name']} liegt {de(first['gap'])} % darunter, {last['name']} {de(last['gap'])} %, {ann['name']} {de(ann['gap'])} %. "
                    "Lücken zu einem nicht bewiesenen Wert sind Untergrenzen der wahren Lücke.")


# --- Experiment: Feindpaare und Mindesttischzahl ----------------------------------------------------------------------------------------------
def summarise_tables(single: list[dict], feud: list[dict]) -> dict:
    """Zählungen aus den Zeilen der Messreihe: Einzelpaare und Familienfehden. Zeilen mit unbekannter Mindesttischzahl (Zeitgrenze) zählen nicht."""
    s_ok = [r for r in single if r["min_k"] is not None]
    f_ok = [r for r in feud if r["min_k"] is not None]
    return {
        "single_instances": len(single), "single_solved": len(s_ok), "single_at_ceiling": sum(1 for r in s_ok if r["min_k"] == r["ceil"]),
        "single_tests": sum(r["tested"] for r in s_ok), "single_changed": sum(r["changed"] for r in s_ok),
        "feud_instances": len(feud), "feud_solved": len(f_ok), "feud_above_ceiling": sum(1 for r in f_ok if r["min_k"] > r["ceil"]),
        "feud_tests": sum(r["tested"] for r in f_ok), "feud_changed": sum(r["changed"] for r in f_ok),
        "feud_tight_tests": sum(r["tested"] for r in f_ok if r["tight"] and r["q"] >= 0.5), "feud_tight_changed": sum(r["changed"] for r in f_ok if r["tight"] and r["q"] >= 0.5),
    }


def verdict_tables(sm: dict) -> tuple[str, str]:
    """Verdikt: Einzelpaare ändern die Mindesttischzahl nicht, Familienfehden können es."""
    return "info", (f"Einzelne Feindpaare: in {sm['single_at_ceiling']} von {sm['single_solved']} gelösten Instanzen ist die Mindesttischzahl das Aufgerundete n / Plätze, und {sm['single_changed']} von "
                    f"{sm['single_tests']} zusätzlichen Feindpaaren ändern sie. Ganze Familienfehden: {sm['feud_above_ceiling']} von {sm['feud_solved']} Instanzen brauchen mehr Tische, und "
                    f"{sm['feud_changed']} von {sm['feud_tests']} zusätzlichen Fehden ändern die Tischzahl.")


# --- Tab Sitzfolge: zweistufig gegen gemeinsam --------------------------------------------------------------------------------------------------
def summarise_seating(rows: list[dict]) -> dict:
    """Zusammenfassung zweistufig (erst Tische nach Tisch-Summe, dann beste Reihenfolge) gegen gemeinsame Optimierung des Nachbarschafts-Ziels."""
    worse = [r for r in rows if r["two_stage"] < r["joint"]]
    losses = [100.0 * (r["joint"] - r["two_stage"]) / r["joint"] for r in rows if r["joint"] > 0]
    return {"n": len(rows), "worse": len(worse), "mean_loss": mean(losses) if losses else 0.0, "max_loss": max(losses) if losses else 0.0, "min_loss": min(losses) if losses else 0.0}


def verdict_seating(sm: dict) -> tuple[str, str]:
    return "info", (f"Zweistufig (erst die Tische nach „am selben Tisch“, dann die beste Reihenfolge) ist in {sm['worse']} von {sm['n']} Instanzen schlechter als die gemeinsame Optimierung "
                    f"des Nachbarschafts-Ziels, im Mittel um {de(sm['mean_loss'])} % ({de(sm['min_loss'])} bis {de(sm['max_loss'])} %). Das gilt für dieses Nachbarschafts-Ziel, nicht für jede Bewertung.")


# --- Tab Exakt ------------------------------------------------------------------------------------------------------------------------------------
def verdict_exact(found_minh: int, exact: dict | None, share: int) -> tuple[str, str]:
    """Verdikt des Tabs Exakt: gefundenes Mindest-Glück der Heuristik gegen CP-SAT bei derselben Summen-Untergrenze. `exact`: obj, optimal oder None (kein Ergebnis in der Zeitgrenze)."""
    if exact is None:
        return "warning", f"CP-SAT fand in {C.EXACT_TIME} Sekunden keine Lösung mit mindestens {share} % der besten Summe. Der gefundene Wert der Heuristik ({found_minh}) bleibt unbewiesen."
    status = "bewiesen optimal" if exact["optimal"] else f"bester gefundener Wert nach {C.EXACT_TIME} Sekunden, nicht bewiesen"
    if exact["obj"] > found_minh:
        return "warning", f"CP-SAT findet ein Mindest-Glück von {exact['obj']} ({status}), die Heuristik nur {found_minh}: die Heuristik lässt hier etwas liegen."
    if exact["obj"] == found_minh:
        return "success", f"Mindest-Glück {exact['obj']} ({status}): die Heuristik trifft den Wert von CP-SAT."
    return "info", f"Die Heuristik findet {found_minh}, CP-SAT nur {exact['obj']} ({status}): der Wert von CP-SAT ist hier eine Untergrenze."


def verdict_exact_sum(best_known: int, exact: dict | None) -> tuple[str, str]:
    """Verdikt des Tabs Exakt für die Summe: CP-SAT gegen den besten bekannten Wert der Heuristik. `exact`: obj, bound, optimal oder None."""
    if exact is None:
        return "warning", f"CP-SAT fand in {C.EXACT_TIME} Sekunden keine Lösung. Der beste bekannte Wert der Heuristik ({best_known}) bleibt unbewiesen."
    if exact["optimal"]:
        if exact["obj"] == best_known:
            return "success", f"Bewiesen: die Summe {exact['obj']} ist optimal, die Heuristik hat sie gefunden."
        if exact["obj"] > best_known:
            return "warning", f"Bewiesen optimal ist {exact['obj']}, die Heuristik fand nur {best_known}."
        return "info", f"CP-SAT beweist {exact['obj']} als optimal, die Heuristik fand {best_known}: der Beweis gilt für das Modell im Tab; prüfen Sie die Einstellungen."
    return "info", (f"Nicht bewiesen: CP-SAT fand {exact['obj']} bei einer Schranke von {exact['bound']:.0f} nach {C.EXACT_TIME} Sekunden; der beste bekannte Wert der Heuristik ist {best_known}. "
                    "Ohne Beweis bleibt der beste bekannte Wert eine Untergrenze des Möglichen.")


# --- Vorgerechnete Fairness- und Stabilitätsmessreihe (n = 24) ----------------------------------------------------------------------------------
def _share_row(row: dict, share: float) -> dict:
    return next(r for r in row["app"] if abs(r["share"] - share) < 1e-9)


def summarise_fairness(rows: list[dict], cls: str | None = None) -> dict:
    """Zählungen über die vorgerechneten Instanzen (n = 24): CP-SAT-Beweise und der Gewinn des Mindest-Glücks gegenüber der Summen-Lösung der App.
    Der Gewinn bei Anteil s (95 oder 90 %) zählt nur Instanzen, in denen CP-SAT den Wert als größtmöglich bewiesen hat (`exactNN.optimal`)."""
    R = [r for r in rows if cls is None or r["cls"] == cls]
    out = {"n": len(R), "maximin_proven": sum(1 for r in R if r["exact_maximin"] and r["exact_maximin"]["optimal"]),
           "sum_negative": sum(1 for r in R if r["sum_minh"] < 0)}
    ratios = [r["exact_maximin"]["total"] / r["best"] for r in R if r["exact_maximin"] and r["best"] > 0]
    out["maximin_total_ratio_min"], out["maximin_total_ratio_max"], out["maximin_total_ratio_mean"] = min(ratios), max(ratios), sum(ratios) / len(ratios)
    for pct in (95, 90):
        proven = [r for r in R if r[f"exact{pct}"] and r[f"exact{pct}"]["optimal"]]
        gains = [r[f"exact{pct}"]["minh"] - r["sum_minh"] for r in proven]
        heur = [_share_row(r, pct / 100.0)["minh"] for r in proven]
        out[f"proven{pct}"] = len(proven)
        out[f"gain2_{pct}"] = sum(1 for g in gains if g >= 2)
        out[f"gain_max_{pct}"] = max(gains) if gains else 0
        out[f"heur_equal_{pct}"] = sum(1 for h, r in zip(heur, proven) if h == r[f"exact{pct}"]["minh"])
        out[f"heur_below_{pct}"] = sum(1 for h, r in zip(heur, proven) if h < r[f"exact{pct}"]["minh"])
    return out


def summarise_stability(rows: list[dict], cls: str | None = None, n_guests: int = 24) -> dict:
    """Zählungen über die vorgerechneten Änderungen (je Instanz mehrere neue Feindschaften am selben Tisch)."""
    R = [r for r in rows if cls is None or r["cls"] == cls]
    ch = [(c, r["noise"]) for r in R for c in r["changes"]]
    moved = sorted(c["moved"] for c, _ in ch)
    return {
        "instances": len(R), "changes": len(ch), "mean_moved_pct": 100.0 * mean(moved) / n_guests, "median_moved": moved[len(moved) // 2] if len(moved) % 2 else (moved[len(moved) // 2 - 1] + moved[len(moved) // 2]) / 2,
        "max_moved": moved[-1], "mean_loss_keep": mean(c["loss_keep"] for c, _ in ch), "max_loss_keep": max(c["loss_keep"] for c, _ in ch),
        "pen3_mean_moved_pct": 100.0 * mean(c["pen3_moved"] for c, _ in ch) / n_guests, "pen3_mean_loss": mean(c["pen3_loss"] for c, _ in ch),
        "noise_zero": sum(1 for r in R if r["noise"] == 0), "above_noise": sum(1 for c, nz in ch if c["moved"] > nz),
    }
