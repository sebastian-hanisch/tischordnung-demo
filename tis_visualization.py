"""Plotly-Figuren (alle Achsen fest, nur das Nötige gezeichnet): Saalplan, Fairness-Kurve, sortiertes Glück, Ring eines Tisches."""

import math

import numpy as np
import plotly.graph_objects as go

import tis_algorithm as A
import tis_constants as C
from tis_scenario import guest_name  # noqa: F401  (die App benutzt V.guest_name)

HAPPY_SCALE = [[0.0, "#c0504d"], [0.5, "#e6e6e6"], [1.0, "#2F6B65"]]
HAPPY_RANGE = (-10, 10)


def _base_layout(fig, height, equal=True):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), showlegend=False, plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False, fixedrange=True), yaxis=dict(visible=False, fixedrange=True, **(dict(scaleanchor="x", scaleratio=1) if equal else {})),
    )
    return fig


def _circle_points(cx, cy, r, count, start=math.pi / 2):
    ang = start + 2 * math.pi * np.arange(count) / max(count, 1)
    return cx + r * np.cos(ang), cy + r * np.sin(ang)


def table_centers(k: int):
    """Mittelpunkte der k Tische auf einem Gitter (Abstand 4,4; bis 4 Tische zwei Spalten, darüber drei, damit die Figur auch auf dem Telefon lesbar bleibt)."""
    cols = 1 if k == 1 else (2 if k <= 4 else 3)
    return [((t % cols) * 4.4, -(t // cols) * 4.4) for t in range(k)]


def _edges(W, members, order_pos):
    fx, fy, ex, ey = [], [], [], []
    for a in range(len(members)):
        for b in range(a + 1, len(members)):
            w = W[members[a], members[b]]
            if w == 0:
                continue
            xs, ys = (fx, fy) if w > 0 else (ex, ey)
            xs += [order_pos[a][0], order_pos[b][0], None]
            ys += [order_pos[a][1], order_pos[b][1], None]
    return fx, fy, ex, ey


def build_hall(W, tab, k, orders=None, marks=None, height_per_row=330):
    """Saalplan: Tische als Kreise, Gäste um den Tisch, Farbe = Glück (−10 bis 10), grüne Linien = Freunde, rote = Feinde am selben Tisch.
    `orders`: {Tisch: [Gäste in Sitzreihenfolge]} (sonst nach Gastnummer); `marks`: Menge von Gästen, die hervorgehoben werden (dicker Rand)."""
    tab = np.asarray(tab)
    h = A.happiness(W, tab)
    centers = table_centers(k)
    fig = go.Figure()
    gx, gy, gcol, gtext, ghover, gline = [], [], [], [], [], []
    fx, fy, ex, ey = [], [], [], []
    for t in range(k):
        members = [int(g) for g in np.flatnonzero(tab == t)]
        if orders and t in orders:
            members = list(orders[t])
        cx, cy = centers[t]
        fig.add_shape(type="circle", x0=cx - 1.0, x1=cx + 1.0, y0=cy - 1.0, y1=cy + 1.0, line=dict(color="rgba(150,150,150,0.8)", width=1), fillcolor=C.COLOR_TABLE, layer="below")
        sx, sy = _circle_points(cx, cy, 1.75, len(members))
        pos = list(zip(sx, sy))
        a, b, c, d = _edges(W, members, pos)
        fx += a
        fy += b
        ex += c
        ey += d
        tab_sum = int(W[np.ix_(members, members)].sum() // 2) if members else 0
        fig.add_annotation(x=cx, y=cy, text=f"Tisch {t + 1}<br>Summe {tab_sum}", showarrow=False, font=dict(size=11))
        for q, g in enumerate(members):
            gx.append(sx[q])
            gy.append(sy[q])
            gcol.append(int(h[g]))
            gtext.append(guest_name(g))
            ghover.append(f"{guest_name(g)}: Glück {int(h[g])}")
            gline.append(3 if marks and g in marks else 1)
    if fx:
        fig.add_trace(go.Scatter(x=fx, y=fy, mode="lines", line=dict(color=C.COLOR_FRIEND, width=1), hoverinfo="skip"))
    if ex:
        fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color=C.COLOR_ENEMY, width=1.5), hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=gx, y=gy, mode="markers+text", text=gtext, textposition="bottom center", textfont=dict(size=10), hovertext=ghover, hoverinfo="text",
        marker=dict(size=18, color=gcol, colorscale=HAPPY_SCALE, cmin=HAPPY_RANGE[0], cmax=HAPPY_RANGE[1], line=dict(width=gline, color="#222"), showscale=False),
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
    ))
    xs_all = [c[0] for c in centers]
    ys_all = [c[1] for c in centers]
    fig.add_trace(go.Scatter(x=[min(xs_all) - 2.4, max(xs_all) + 2.4], y=[min(ys_all) - 2.7, max(ys_all) + 2.3], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    rows = len({c[1] for c in centers})
    return _base_layout(fig, height_per_row * rows + 40)


def build_frontier(rows):
    """Fairness-Kurve: Mindest-Glück (y) über dem Anteil der besten Summe (x, von 100 % nach links fallend); Beschriftung: Gesamt-Glück."""
    xs = [100.0 * r["share"] for r in rows]
    ys = [r["minh"] for r in rows]
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines+markers+text", text=[f"Summe {r['total']}" for r in rows], textposition="top center",
                               line=dict(color=C.COLOR_FAIR, width=2), marker=dict(size=9), hovertemplate="%{x:.0f} % der besten Summe: Mindest-Glück %{y}<extra></extra>"))
    lo, hi = min(ys), max(ys)
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      xaxis=dict(title="Anteil der besten Summe (%)", fixedrange=True, autorange="reversed", dtick=5),
                      yaxis=dict(title="Mindest-Glück", fixedrange=True, range=[lo - 1.5, hi + 2.0], dtick=1, zeroline=True))
    return fig


def build_sorted_happiness(h_sum, h_fair):
    """Das Glück aller Gäste, der Reihe nach sortiert (der Schlechtestgestellte links), für Summen- und Fairness-Lösung."""
    n = len(h_sum)
    xs = list(range(1, n + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=sorted(int(v) for v in h_sum), mode="lines+markers", name="Summen-Lösung", line=dict(color=C.COLOR_SUM, width=2), marker=dict(size=6)))
    fig.add_trace(go.Scatter(x=xs, y=sorted(int(v) for v in h_fair), mode="lines+markers", name="Fairness-Lösung", line=dict(color=C.COLOR_FAIR, width=2, dash="dot"), marker=dict(size=6)))
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=1.15),
                      xaxis=dict(title="Gäste, nach Glück sortiert (der Schlechtestgestellte links)", fixedrange=True, dtick=max(1, n // 12)), yaxis=dict(title="Glück", fixedrange=True, zeroline=True))
    return fig


def build_ring(W, order):
    """Ein Tisch als Ring: die Gäste in der Reihenfolge `order`, nur die Nachbarkanten (Gewicht an der Kante)."""
    c = len(order)
    sx, sy = _circle_points(0, 0, 2.0, c)
    fig = go.Figure()
    fig.add_shape(type="circle", x0=-1.2, x1=1.2, y0=-1.2, y1=1.2, line=dict(color="rgba(150,150,150,0.8)", width=1), fillcolor=C.COLOR_TABLE, layer="below")
    for q in range(c):
        a, b = order[q], order[(q + 1) % c]
        if c == 2 and q == 1:
            break
        w = int(W[a, b])
        qb = (q + 1) % c
        col = C.COLOR_FRIEND if w > 0 else (C.COLOR_ENEMY if w < 0 else "rgba(150,150,150,0.6)")
        fig.add_trace(go.Scatter(x=[sx[q], sx[qb]], y=[sy[q], sy[qb]], mode="lines", line=dict(color=col, width=2), hoverinfo="skip"))
        fig.add_annotation(x=(sx[q] + sx[qb]) / 2, y=(sy[q] + sy[qb]) / 2, text=f"{w:+d}", showarrow=False, bgcolor="rgba(255,255,255,0.88)", font=dict(size=10, color="#222"))
    fig.add_trace(go.Scatter(x=sx, y=sy, mode="markers+text", text=[guest_name(g) for g in order], textposition="top center", textfont=dict(size=11), marker=dict(size=14, color="#4c78a8"),
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[-3.0, 3.0], y=[-3.0, 3.2], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    return _base_layout(fig, 420)
