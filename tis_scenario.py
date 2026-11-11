"""Szenario: Gäste, Beziehungsmatrix und Tischzahl.

Die Beziehungen sind **erzeugt** (Annahmen, keine Hochzeitsdaten): ganzzahlige Gewichte 1 bis 5 für Freunde und −1 bis −5 für Feinde, symmetrisch, Diagonale 0.
Art „familien“: Gruppen von etwa `fam` Gästen (Familien), innen überwiegend Freunde, außen dünn und mit erhöhtem Feindanteil.
Art „zufall“: strukturlos, jedes Paar hat unabhängig von den anderen mit der Dichte eine Beziehung. Der Generator ist der der Vormessung
(`sitzplatz-planung/messreihe_tischordnung/tisch_lib.make_instance`), damit Zahlen der Vormessung auf denselben Instanzen nachprüfbar bleiben.
"""

import math

import numpy as np

import tis_constants as C

# Vornamen der erzeugten Gäste (keine echten Personen); die Liste ist länger als die größte Gästezahl.
GUEST_NAMES = (
    "Anna", "Ben", "Clara", "David", "Eva", "Felix", "Greta", "Hans", "Ida", "Jonas", "Klara", "Lukas",
    "Mia", "Noah", "Olga", "Paul", "Rita", "Sven", "Tina", "Uwe", "Vera", "Willi", "Xenia", "Yannik",
    "Zoe", "Arne", "Britta", "Carl", "Dora", "Emil", "Frieda", "Gero", "Hanna", "Ingo", "Jana", "Kai",
    "Lena", "Moritz", "Nele", "Oskar", "Petra", "Quirin", "Rosa", "Stefan", "Tamara", "Ulf", "Vanessa", "Wolf",
)


def table_count(n: int, cap: int, reserve: int) -> int:
    """Zahl der Tische: das Aufgerundete n / cap plus die Reserve."""
    return math.ceil(n / cap) + reserve


def make_instance(kind: str, n: int, density: float, enemy_share: float, seed: int, fam: int = C.DEFAULT_FAM, p_in: float = 0.8):
    """Beziehungsmatrix W (n x n, ganzzahlig, symmetrisch) und Familienbezeichnung je Gast (nur bei „familien“, sonst -1).

    density = Anteil der Paare mit Beziehung, enemy_share = Anteil der Feinde an den Beziehungen (Sollwerte)."""
    rng = np.random.default_rng(seed)
    W = np.zeros((n, n), dtype=np.int64)
    iu = np.triu_indices(n, 1)
    m = len(iu[0])
    labels = np.full(n, -1, dtype=np.int64)
    if kind == "zufall":
        has = rng.random(m) < density
        enemy = rng.random(m) < enemy_share
    else:
        g = max(2, n // fam)
        labels = rng.integers(0, g, n)
        same = labels[iu[0]] == labels[iu[1]]
        has = np.where(same, rng.random(m) < p_in, rng.random(m) < density)
        p_enemy_out = min(1.0, enemy_share * 1.6)
        p_enemy_in = enemy_share * 0.2
        enemy = np.where(same, rng.random(m) < p_enemy_in, rng.random(m) < p_enemy_out)
    mag = rng.integers(1, 6, m)
    w = np.where(has, np.where(enemy, -mag, mag), 0)
    W[iu] = w
    W = W + W.T
    return W, labels


def guest_name(i: int) -> str:
    return GUEST_NAMES[i % len(GUEST_NAMES)]
