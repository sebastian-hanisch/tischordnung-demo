"""Vorgerechnete Messreihen (`data/tis_results.json`, erzeugt von `tools/make_results.py`): Fairness mit Beweis (CP-SAT), Stabilität, Feindpaare und Tischzahl, Sitzfolge."""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "tis_results.json"


def load_results() -> dict | None:
    """Die vorgerechneten Messreihen oder None, wenn die Datei fehlt oder nicht lesbar ist (die App zeigt dann einen Hinweis, keinen Fehler)."""
    try:
        return json.loads(DATA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def section(results: dict | None, name: str) -> list:
    """Eine Messreihe als Liste von Zeilen; leer ohne Datei."""
    if not results:
        return []
    return list(results.get(name, []))
