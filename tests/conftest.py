"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_W(n, edges):
    W = np.zeros((n, n), dtype=np.int64)
    for i, j, w in edges:
        W[i, j] = W[j, i] = w
    return W


@pytest.fixture
def mini():
    """6 Gäste, 2 Tische zu je 3. Familie A = {0, 1, 2}: 0-1 +4, 0-2 +3, 1-2 +2. Familie B = {3, 4, 5}: 3-4 +5, 3-5 +1, 4-5 +2.
    Quer: 0-3 −3, 1-4 −1, 2-5 +2. Handrechnung: die Familien an je einen Tisch geben die Summe 9 + 8 = 17; das Glück der Gäste ist 7, 6, 5 | 6, 7, 3, das Mindest-Glück 3 (Gast 5)."""
    return make_W(6, [(0, 1, 4), (0, 2, 3), (1, 2, 2), (3, 4, 5), (3, 5, 1), (4, 5, 2), (0, 3, -3), (1, 4, -1), (2, 5, 2)])


@pytest.fixture
def fast_polish(monkeypatch):
    """App-Tests prüfen Ablauf und Fehlerfreiheit, nicht die Beweiszeit: CP-SAT-Nachbesserung auf 1 Sekunde begrenzen."""
    import tis_constants as C

    monkeypatch.setattr(C, "POLISH_TIME", 1)
