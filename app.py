"""Hochzeits-Tischordnung – Summe oder Fairness? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Verteilt erzeugte Gäste mit Freundschaften und Feindschaften auf Tische (kapazitiertes Clique-Partitioning) und fragt: Was kostet es, den Schlechtestgestellten besser zu stellen,
und was kostet eine Änderung der Gästeliste? Aufbau und Regeln: DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""

import numpy as np
import streamlit as st

import tis_algorithm as A
import tis_constants as C
import tis_evaluation as ev
import tis_runs as R
import tis_seating as T
import tis_texts as TX
import tis_visualization as V
from tis_format import de
from tis_layout import dunkles_design, kopf_css
from tis_presets import (
    SETTING_SPECS,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    options,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from tis_results import load_results, section
from tis_runs import Settings

st.set_page_config(page_title="Hochzeits-Tischordnung – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return R.analyse(settings)


@st.cache_data(show_spinner=False)
def _frontier(settings):
    return R.frontier_rows(settings, _analysis(settings))


@st.cache_data(show_spinner=False)
def _change(settings):
    return R.change_experiment(settings, _analysis(settings), penalties=tuple(sorted(set(C.PENALTIES) | {settings.pen})))


@st.cache_data(show_spinner=False)
def _search(settings):
    return R.search_table(settings, _analysis(settings))


@st.cache_data(show_spinner=False)
def _orders(settings):
    a = _analysis(settings)
    return T.table_orders(a.W, a.summe.tab, a.k)


@st.cache_data(show_spinner=False)
def _exact(settings, objective):
    a = _analysis(settings)
    min_total = a.threshold if objective == "maximin" else None
    return R.exact_run(settings, a, objective, min_total)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in tis_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("💍 Hochzeits-Tischordnung – Summe oder Fairness?")
st.markdown(
    """
Wer die **Gesamt-Summe** aller Beziehungen an den Tischen maximiert, lässt manchmal einen Gast zurück, dessen Tischnachbarn überwiegend Feinde sind. Diese Demo verteilt erzeugte Gäste auf Tische (jedes Paar am selben Tisch zählt sein Gewicht: Freunde plus,
Feinde minus) und fragt: **Was kostet Fairness** (das **Mindest-Glück** des Schlechtestgestellten), und **was kostet eine Änderung** der Gästeliste (wie viele Gäste müssen bei Neuberechnung den Tisch wechseln)? Die Beziehungen sind erzeugt,
keine Hochzeitsdaten; die Suche liefert den besten bekannten Wert, bewiesen wird die Summe nur im Tab Exakt und nur bis 24 Gäste, das Mindest-Glück der Fairness-Lösung bis 24 Gäste mit Beweis-Status.

Kurz und ohne Formeln erklärt der Expander **💬 In einfachen Worten** gleich darunter, worum es geht. Weiter unten: die **Kernfrage**, drei **🔬 Experimente** und die Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**,
**📐 Mathematische Formulierung** und **🚧 Wo die Annahmen enden**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/tischordnung-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Hier werden erzeugte Hochzeitsgäste auf Tische verteilt. Zwischen je zwei Gästen gibt es eine Beziehung: Freunde zählen plus, Feinde minus, und wer am selben Tisch sitzt, bringt seinen Punktwert ein. Wer die Summe aller Beziehungen so groß wie möglich macht, lässt manchmal einen Gast zurück, dessen Tischnachbarn überwiegend Feinde sind. Das Programm zeigt, was es kostet, den Schlechtestgestellten besser zu setzen, und was es kostet, wenn sich die Gästeliste ändert: Wie viele Gäste müssen bei einer Neuberechnung den Tisch wechseln? Alle Beziehungen sind erzeugt, es sind keine Hochzeitsdaten. Die Summe ist der beste gefundene Wert, nicht bewiesen; bewiesen wird nur in einem eigenen Tab und nur bei kleiner Gästezahl. Die Aussagen gelten für die erzeugten Gästelisten, nicht für echte.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/tischordnung-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Gäste und Tische**")
    n = st.slider("Gäste", *bounds("n_slider"), step=C.N_STEP, key="n_slider", help="Zahl der Gäste. Die Stabilität ist bei 24 Gästen gemessen; bei anderen Größen zeigt die App das Suchrauschen bei jeder Änderung mit an.")
    cap = st.slider("Plätze je Tisch", *bounds("cap_slider"), key="cap_slider", help="Höchstzahl der Gäste an einem Tisch.")
    reserve = st.slider("Zusätzliche Tische", *bounds("reserve_slider"), key="reserve_slider",
                        help="Tische über das Aufgerundete Gäste / Plätze hinaus; mehr Luft macht es leichter, Feinde zu trennen.")
    st.markdown("**Beziehungen** (erzeugt)")
    kind = st.selectbox("Art der Beziehungen", options("kind_select"), key="kind_select", format_func=C.KINDS.get,
                        help="Familien: Gruppen mit viel Freundschaft innen. Strukturlos: jedes Paar hat unabhängig von den anderen mit der Dichte eine Beziehung.")
    dens = st.slider("Dichte (%)", *bounds("dens_slider"), key="dens_slider",
                     help="Anteil der Paare mit einer Beziehung (bei Familien: zwischen den Familien; innerhalb einer Familie haben 80 % der Paare eine).")
    enemy = st.slider("Feindanteil (%)", *bounds("enemy_slider"), key="enemy_slider", help="Anteil der Feinde an den Beziehungen. Strukturlos: Sollwert. Familien: nur Ausgangswert (innen 0,2-fach, zwischen den Familien 1,6-fach); bei 10 % sind im Mittel etwa 7 % der Beziehungen Feindschaften.")
    families = kind == "familien"
    fam = st.slider("Familiengröße (ungefähr)", *bounds("fam_slider"), key="fam_slider", disabled=not families, help="Wirkt nur bei Familien: Zahl der Familien = Gäste / Größe, mindestens 2.")
    st.markdown("**Fairness und Änderung**")
    share = st.slider("Fairness-Anteil der besten Summe (%)", *bounds("share_slider"), key="share_slider",
                      help="Die Fairness-Lösung behält mindestens so viel Prozent der besten bekannten Summe und hebt dabei das Mindest-Glück. 100 %: nur Gleichstände der Summe werden zugunsten der Fairness entschieden.")
    pen = st.slider("Umzugsstrafe (Punkte je Wechsler)", *bounds("pen_slider"), key="pen_slider",
                    help="Bei der Neuberechnung nach einer Änderung kostet jeder Gast, der den Tisch wechselt, so viele Punkte. 0: keine Strafe.")
    st.markdown("**Ansicht**")
    seed = st.number_input("Zufalls-Seed der Gäste", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Gäste generieren", width="stretch", on_click=randomize_seed)

sync_query_params({k: st.session_state[k] for k in SETTING_SPECS})

settings = Settings(n=int(n), cap=int(cap), reserve=int(reserve), kind=kind, dens=int(dens), enemy=int(enemy), fam=int(fam), share=int(share), pen=int(pen), seed=int(seed))
with st.spinner("Rechne die Tischordnung..."):
    a = _analysis(settings)
if not a.valid:
    st.error("Die berechnete Aufteilung verletzt die Regeln (ein Gast ohne Tisch oder ein Tisch über der Platzzahl). Bitte die Einstellungen ändern und melden.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
share_f = settings.share / 100.0
st.caption(f"{settings.n} Gäste, {a.k} Tische zu höchstens {settings.cap} Plätzen. Beste bekannte Summe: **{a.best}** (nicht bewiesen optimal). Die Fairness-Lösung behält mindestens {settings.share} % davon "
           f"(also mindestens {a.threshold}).")
h_sum, h_fair = A.happiness(a.W, a.summe.tab), A.happiness(a.W, a.fair.tab)
m1, m2, m3, m4 = st.columns(4)
# Delta immer als „Fairness-Lösung minus Summen-Lösung“ (Vorzeichen-Falle, DEMO-PLAYBOOK §2): höher ist bei beiden Größen besser, also die Standardfarbe.
m1.metric("Gesamt-Glück (Summen-Lösung)", f"{a.summe.total}", delta="Referenz", delta_color="off")
m2.metric("Mindest-Glück (Summen-Lösung)", f"{a.summe.minh}", delta=f"{int((h_sum < 0).sum())} Gäste unter null", delta_color="off")
m3.metric("Gesamt-Glück (Fairness-Lösung)", f"{a.fair.total}", delta=f"{a.fair.total - a.summe.total:+d} gegen Summe")
m4.metric("Mindest-Glück (Fairness-Lösung)", f"{a.fair.minh}", delta=f"{a.fair.minh - a.summe.minh:+d} gegen Summe")
kind_v, text_v = ev.verdict_fair_choice(a.summe.total, a.summe.minh, a.fair.total, a.fair.minh, settings.share, a.fair_status)
getattr(st, kind_v)(text_v)
view = st.radio("Saalplan zeigt", ("summe", "fair"), horizontal=True, key="view_radio", format_func=lambda v: "Summen-Lösung" if v == "summe" else "Fairness-Lösung")
shown = a.summe if view == "summe" else a.fair
worst = {int(np.argmin(A.happiness(a.W, shown.tab)))}
st.plotly_chart(V.build_hall(a.W, shown.tab, a.k, marks=worst), width="stretch", key="hall_chart")
st.caption(f"Saalplan der {'Summen' if view == 'summe' else 'Fairness'}-Lösung: Farbe = Glück des Gastes (rot −10 und darunter, grau 0, grün 10 und darüber), grüne Linien = Freunde, rote Linien = Feinde am selben Tisch; "
           f"der dick umrandete Gast ist der Schlechtestgestellte (Glück {int(A.min_happiness(a.W, shown.tab))}). Feinde am selben Tisch: {A.enemies_together(a.W, shown.tab)}.")
st.plotly_chart(V.build_sorted_happiness(h_sum, h_fair), width="stretch", key="sorted_chart")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Summe oder Fairness – und was kostet eine Änderung?")
st.markdown("**a) Preis der Fairness.** Wie viel Gesamt-Glück muss man abgeben, damit der Schlechtestgestellte besser sitzt?")
if st.button("Fairness-Kurve berechnen", key="frontier_start"):
    st.session_state["frontier_done"] = settings
if st.session_state.get("frontier_done") == settings:
    with st.spinner("Suche faire Aufteilungen (einige Sekunden)..."):
        rows = _frontier(settings)
    st.plotly_chart(V.build_frontier(rows), width="stretch", key="frontier_chart")
    kind_f, text_f = ev.verdict_fairness(rows)
    getattr(st, kind_f)(text_f)
    st.caption("Je Anteil das größte gefundene Mindest-Glück bei mindestens diesem Anteil der besten bekannten Summe (bis 24 Gäste von CP-SAT nachgebessert, mit Beweis-Status, darüber Heuristik und Untergrenze des Möglichen). Anteile unter 100 % haben jeweils eine eigene Suche; 100 %: bei gleicher Summe zählt das größere Mindest-Glück. Die Kurve nutzt zusätzliche Suchläufe: ihr Gesamt-Glück bei 100 % kann vom Saalplan oben abweichen, wenn dort ein besserer Wert fehlt.")

st.markdown("**b) Preis einer Änderung.** Zwei Gäste, die in der Summen-Lösung am selben Tisch sitzen, werden plötzlich Feinde (Gewicht −5). Wie viele Gäste müssen bei Neuberechnung den Tisch wechseln, und was kostet es, die alte Aufteilung zu behalten?")
if st.button("Änderung durchrechnen", key="change_start"):
    st.session_state["change_done"] = settings
if st.session_state.get("change_done") == settings:
    with st.spinner("Rechne die Neuberechnung (einige Sekunden)..."):
        ch = _change(settings)
    if ch is None:
        st.info("An keinem Tisch sitzen zwei Gäste zusammen: es gibt keine Feindschaft, die die Aufteilung treffen könnte.")
    else:
        i, j = ch["pair"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Gäste, die wechseln müssen", f"{ch['moved']}", delta=f"von {ch['n']} ({de(100.0 * ch['moved'] / ch['n'])} %)", delta_color="off")
        c2.metric("Alte Aufteilung behalten kostet", f"{de(ch['loss_keep'])} %", delta=f"{ch['keep_total']} statt {ch['new_best']}", delta_color="off")
        c3.metric("Suchrauschen ohne Änderung", f"{ch['noise']} Gäste", delta="zwei unabhängige Läufe", delta_color="off")
        mine = next(r for r in ch["rows"] if r["pen"] == settings.pen)
        st.caption(f"Die neue Feindschaft liegt zwischen {V.guest_name(i)} und {V.guest_name(j)}. Mit Ihrer Umzugsstrafe ({settings.pen}) wechseln {mine['moved']} Gäste bei {de(mine['loss'])} % Verlust gegen die beste neue Summe.")
        st.dataframe(
            [{"Umzugsstrafe": r["pen"], "Gäste, die wechseln": r["moved"], "Verlust gegen die beste neue Summe": r["loss"]} for r in ch["rows"]], hide_index=True, width="stretch",
            column_config={"Verlust gegen die beste neue Summe": st.column_config.NumberColumn(format="%.1f %%", help="Prozent der besten neuen Summe")},
        )
        kind_c, text_c = ev.verdict_change(ch)
        getattr(st, kind_c)(text_c)
        if settings.n > 24:
            st.caption("Bei mehr als 24 Gästen streut die Suche selbst (Suchrauschen): vergleichen Sie den Versatz mit dem Suchrauschen oben, nicht mit null.")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
results = load_results()
st.subheader("🔬 Experiment 1: Ändert ein Feindpaar die Zahl der Tische? (vorgerechnet)")
st.markdown("Harte Feinde (nie an einen Tisch) und Plätze je Tisch: ändert ein einzelnes zusätzliches Feindpaar die kleinste mögliche Tischzahl, und was ändert eine ganze Familienfehde?")
single, feud_rows = section(results, "tables_single"), section(results, "tables_feud")
if single and feud_rows:
    sm = ev.summarise_tables(single, feud_rows)
    st.dataframe(
        [{"Fall": "Zufällige Einzelpaare", "Instanzen (gelöst)": sm["single_solved"], "Zusätzliche Feindpaare getestet": sm["single_tests"], "… davon ändern die Tischzahl": sm["single_changed"]},
         {"Fall": "Ganze Familienfehden", "Instanzen (gelöst)": sm["feud_solved"], "Zusätzliche Feindpaare getestet": sm["feud_tests"], "… davon ändern die Tischzahl": sm["feud_changed"]}],
        hide_index=True, width="stretch",
    )
    kind_t, text_t = ev.verdict_tables(sm)
    getattr(st, kind_t)(text_t)
    st.caption("Vorgerechnet (`tools/make_results.py`): n = 24 mit 6 Plätzen und n = 48 mit 8 Plätzen, volle und nicht ganz volle Tische, Zeitgrenze 5 s je Zulässigkeitsfrage; unabhängig von den Reglern oben. "
               "Dass Familienfehden die Tischzahl treiben, ist Aufrunden (Bin Packing): eine Deutung, nicht gemessen.")
else:
    st.info("Die vorgerechnete Messreihe (data/tis_results.json) fehlt oder ist nicht lesbar.")

st.subheader("🔬 Experiment 2: Wie weit reicht die Suche?")
st.markdown("Wie nah liegen einfache Verfahren am besten bekannten Wert der Summe? Gerechnet wird auf der Instanz der Einstellungen.")
if st.button("Experiment rechnen", key="search_start"):
    st.session_state["search_done"] = settings
if st.session_state.get("search_done") == settings:
    with st.spinner("Rechne das Experiment..."):
        sr = _search(settings)
    st.dataframe(
        [{"Verfahren": r["name"], "Gesamt-Glück": r["value"], "Lücke zum besten bekannten Wert": r["gap"]} for r in sr["rows"]], hide_index=True, width="stretch",
        column_config={"Lücke zum besten bekannten Wert": st.column_config.NumberColumn(format="%.1f %%", help="Prozent des besten bekannten Werts")},
    )
    kind_s, text_s = ev.verdict_search(sr["rows"], sr["best"])
    getattr(st, kind_s)(text_s)

st.subheader("🔬 Experiment 3: Sitzfolge am runden Tisch")
st.markdown("Bisher zählte „am selben Tisch“. Sitzen die Gäste im Kreis und zählen nur die Nachbarn, ist die beste Reihenfolge ein größter Hamiltonkreis: bis 12 Plätze exakt zu berechnen (Held-Karp).")
if settings.cap > C.HELD_KARP_MAX:
    st.info(f"Die exakte Reihenfolge rechnet bis {C.HELD_KARP_MAX} Plätze je Tisch.")
else:
    if st.button("Reihenfolge je Tisch berechnen", key="seat_start"):
        st.session_state["seat_done"] = settings
    if st.session_state.get("seat_done") == settings:
        with st.spinner("Rechne die besten Reihenfolgen (Held-Karp)..."):
            orders = _orders(settings)
        used = [o for o in orders if o["guests"]]
        labels = [f"Tisch {o['table'] + 1} ({len(o['guests'])} Gäste)" for o in used]
        pick_t = st.selectbox("Tisch", range(len(used)), format_func=lambda q: labels[q], key="seat_table")
        o = used[pick_t]
        st.plotly_chart(V.build_ring(a.W, o["order"]), width="stretch", key="ring_chart")
        st.caption(f"Beste Reihenfolge an diesem Tisch (Summen-Lösung): Kreisgewicht {o['cycle']} (nur Nachbarn), Tisch-Summe {o['table_sum']} (alle Paare am Tisch).")
        st.dataframe([{"Tisch": f"Tisch {r['table'] + 1}", "Gäste": len(r["guests"]), "Tisch-Summe": r["table_sum"], "Kreisgewicht": r["cycle"]} for r in orders if r["guests"]], hide_index=True, width="stretch")
seat_rows = section(results, "seating")
if seat_rows:
    ssm = ev.summarise_seating(seat_rows)
    kind_q, text_q = ev.verdict_seating(ssm)
    getattr(st, kind_q)(text_q)
    st.caption("Vorgerechnet (`tools/make_results.py`): 24 Instanzen mit 24 Gästen an 4 Tischen zu 6, vier Beziehungs-Einstellungen mit je 6 Seeds; die gemeinsame Lösung stammt aus 7 Lokalsuchen und ist eine Untergrenze, der wahre Verlust ist mindestens so groß.")

st.markdown("---")

# --- Expander ------------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_methods, tab_exact = st.tabs(["Verfahren im Überblick", "🧮 Exakt (OR-Tools)"])
    with tab_methods:
        st.markdown(TX.method_table_markdown())
        st.caption("Alle Verfahren laufen auf derselben Instanz. Verglichen werden Gesamt-Glück und Mindest-Glück; Zeiten hängen vom Rechner ab und werden nicht verglichen.")
    with tab_exact:
        # Der Tab ist selbstständig: eigener Button, Spinner und Ergebnis, gegen das aktuelle Szenario geprüft (DEMO-PLAYBOOK §2).
        if settings.n > C.EXACT_N_MAX:
            st.info(f"Der exakte Weg ist auf höchstens {C.EXACT_N_MAX} Gäste begrenzt: darüber beweist CP-SAT in der Zeitgrenze meist nichts mehr.")
        else:
            st.markdown(f"CP-SAT löst das Modell mit Beweis-Status (Zeitgrenze {C.EXACT_TIME} Sekunden, {C.EXACT_WORKERS} Arbeiter). Das **Mindest-Glück** unter der Summen-Untergrenze der Fairness-Lösung ist hier meist beweisbar; "
                        "die **Summe** selbst nicht immer (dann zeigt der Status FEASIBLE statt OPTIMAL).")
            c_a, c_b = st.columns(2)
            if c_a.button("Mindest-Glück beweisen (Fairness)", key="exact_fair_start"):
                st.session_state["exact_done"] = ("maximin", settings)
            if c_b.button("Summe beweisen", key="exact_sum_start"):
                st.session_state["exact_done"] = ("sum", settings)
            done = st.session_state.get("exact_done")
            if done is not None and done[1] == settings:
                with st.spinner(f"CP-SAT rechnet (höchstens {C.EXACT_TIME} Sekunden)..."):
                    res = _exact(settings, done[0])
                if done[0] == "maximin":
                    kind_e, text_e = ev.verdict_exact(a.fair.minh, res, settings.share)
                    getattr(st, kind_e)(text_e)
                    if res is not None:
                        st.caption(f"Gesamt-Glück der CP-SAT-Lösung: {res['total']} (Untergrenze {a.threshold}).")
                else:
                    kind_e, text_e = ev.verdict_exact_sum(a.best, res)
                    getattr(st, kind_e)(text_e)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/tischordnung-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ Gäste, höchstens $k$ Tische mit je höchstens $C$ Plätzen und ein symmetrisches Beziehungsgewicht $W_{ij}$ für jedes Gästepaar. Gesucht ist eine Zuordnung der Gäste zu den Tischen: für die Summe die mit dem größten $F$, für die Fairness die mit dem größten kleinsten Glück $\min_i h_i$ bei einer Summe von mindestens $s \cdot F^{*}$, nach einer Änderung die mit dem größten $F(x)$ abzüglich der Umzugsstrafe.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Gäste |
| $i, j$ | Gäste, $i, j = 1,\dots,n$ |
| $k$ | Zahl der Tische |
| $t$ | Tisch, $t = 1,\dots,k$ |
| $C$ | Platzzahl je Tisch |
| $W_{ij}$ | Beziehungsgewicht zwischen den Gästen $i$ und $j$, $W_{ij} = W_{ji} \in \{-5,\dots,5\}$: positiv Freunde, negativ Feinde, 0 keine Beziehung |
| $x_{it}$ | 1, wenn Gast $i$ an Tisch $t$ sitzt, sonst 0 |
| $y_{ij}$ | 1, wenn die Gäste $i$ und $j$ am selben Tisch sitzen, sonst 0 |
| $F$ | Gesamt-Glück (Summe): jedes Paar am selben Tisch zählt sein Gewicht einmal |
| $h_i$ | Glück von Gast $i$: Summe seiner Gewichte zu den Gästen am selben Tisch |
| $z$ | Hilfsgröße: eine untere Schranke aller $h_i$; maximiert wird sie zum Mindest-Glück $\min_i h_i$ |
| $s$ | Fairness-Anteil: die Fairness-Lösung behält mindestens diesen Anteil der besten bekannten Summe |
| $F^{*}$ | beste bekannte Summe (nicht bewiesen optimal) |
| $a, b$ | die beiden Gäste, die plötzlich Feinde werden: $W_{ab} \leftarrow -5$ |
| $p$ | Umzugsstrafe in Punkten je Gast, der den Tisch wechselt |
| $x, x^{0}$ | neue Aufteilung und alte Aufteilung vor der Änderung |
| $\text{Tisch}_x(i)$ | Tisch von Gast $i$ in der Aufteilung $x$ |
| $S$ | Menge von Gästen in der Sitzfolge am runden Tisch (Held-Karp) |
| $D(S, j)$ | größtes Gewicht eines Weges von Gast 0 über alle Gäste der Menge $S$, der bei Gast $j$ endet |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/tischordnung-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Modell.** Gäste $i = 1,\\dots,n$, Tische $t = 1,\\dots,k$ mit Platzzahl $C$, Beziehungsgewicht $W_{ij} = W_{ji} \\in \\{-5,\\dots,5\\}$, $x_{it} = 1$, wenn Gast $i$ an Tisch $t$ sitzt.")
    st.latex(r"\sum_{t} x_{it} = 1 \;\; \forall i, \qquad \sum_{i} x_{it} \le C \;\; \forall t, \qquad y_{ij} = \sum_{t} x_{it}\, x_{jt}")
    st.latex(r"F = \sum_{i<j} W_{ij}\, y_{ij}, \qquad h_i = \sum_{j \ne i} W_{ij}\, y_{ij}")
    st.markdown("**Summe:** $\\max F$. **Fairness (Maximin):** das kleinste Glück $\\min_i h_i$ maximieren, mit der Summe als Untergrenze:")
    st.latex(r"\max z \quad \text{u. d. N.} \quad z \le h_i \;\; \forall i, \qquad F \ge s \cdot F^{*}")
    st.markdown("$F^{*}$ ist die beste bekannte Summe, $s$ der Fairness-Anteil (0,8 bis 1). **Änderung:** neue Feindschaft $W_{ab} \\leftarrow -5$; Neuberechnung mit Umzugsstrafe $p$ und alter Aufteilung $x^{0}$:")
    st.latex(r"\max_x \; F(x) - p \cdot \bigl|\{ i : \text{Tisch}_x(i) \ne \text{Tisch}_{x^{0}}(i) \}\bigr|")
    st.markdown("**Sitzfolge (Held-Karp):** $D(S, j)$ = größtes Gewicht eines Weges von Gast 0 über alle Gäste der Menge $S$, der bei $j$ endet; das Kreisgewicht schließt zurück zu Gast 0:")
    st.latex(r"D(S, j) = \max_{i \in S \setminus \{j\}} \bigl( D(S \setminus \{j\}, i) + W_{ij} \bigr), \qquad \text{Kreisgewicht} = \max_{j} \bigl( D(\text{alle}, j) + W_{j0} \bigr)")
    st.markdown("Die Verfahren der Demo und eine Mengenpartitionierung mit allen zulässigen Tischen als zweiter Rechenweg stehen in `tests/test_oracle_tischordnung.py`.")

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(
        "- **Erzeugte Beziehungen:** die Gewichte (−5 bis 5), die Familien und die Feindanteile sind Annahmen. Ob echte Gästelisten dichter oder dünner sind, ist offen.\n"
        "- **Best bekannt statt bewiesen:** die Summe ist der beste Wert aller Läufe. Die Summe wird nur im Tab Exakt und nur bis 24 Gäste bewiesen (und auch dort nicht immer), das Mindest-Glück der Fairness-Lösung bis 24 Gäste mit Beweis-Status; mit einem Standard-Ganzzahlmodell kann der Beweis ausbleiben (im [SAS-Blog von M. Galati, 2014](https://blogs.sas.com/content/operations/2014/11/10/do-you-have-an-uncle-louie-optimal-wedding-seat-assignments/), mit 70 Gästen und anderer Zielgröße, nach einer Stunde kein Beweis, mit einer Dantzig-Wolfe-Zerlegung nach rund 102 s).\n"
        "- **Fairness ist eine Heuristik:** sie kann unter dem Wert liegen, den CP-SAT beweist; die Prozentzahlen hängen von der Behandlung der Gleichstände ab.\n"
        "- **Stabilität:** der Versatz ist eine Obergrenze des nötigen (es kann mehrere gleich gute Aufteilungen geben), und er ist bei 24 Gästen gemessen; bei 48 Gästen streute die Suche in der Vormessung selbst, für Größen dazwischen gibt es keine Messung.\n"
        "- **Tischzahl:** Bei den zufälligen Instanzen von Experiment 1 änderte ein einzelnes zusätzliches Feindpaar sie nie, eine Familienfehde in einem kleinen Teil der Fälle (Zahlen dort); als Aufrunden gedeutet, nicht gemessen. Allgemein kann auch ein einzelnes Paar die Tischzahl ändern (zwei Gäste, ein Tisch mit zwei Plätzen).\n"
        "- **Sitzfolge:** das Nachbarschafts-Ziel ist ein Modell; Hochzeiten werden nicht so bewertet. Der Verlust der zweistufigen Lösung hängt an diesem Ziel."
    )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(TX.assumptions_markdown())

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Sitzplätze optimieren](https://sebastianhanisch.net/sitzplaetze-optimieren.html)."
)
