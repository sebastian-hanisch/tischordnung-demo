"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

import pytest
from streamlit.testing.v1 import AppTest

pytestmark = pytest.mark.usefixtures("fast_polish")

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_exact_tab_buttons_show_a_verdict(monkeypatch):
    """Tab Exakt: beide Knöpfe laufen mit kurzer Zeitgrenze ohne Fehler und zeigen ein Verdikt mit Beweis-Status."""
    import tis_constants as C

    monkeypatch.setattr(C, "EXACT_TIME", 4)
    at = _fresh_app()
    at.button(key="exact_fair_start").click().run(timeout=TIMEOUT)
    assert not at.exception and any("CP-SAT" in m.value or "Mindest-Glück" in m.value for m in list(at.success) + list(at.warning) + list(at.info))
    at.button(key="exact_sum_start").click().run(timeout=TIMEOUT)
    assert not at.exception and any(("Bewiesen" in m.value or "Nicht bewiesen" in m.value or "CP-SAT" in m.value) for m in list(at.success) + list(at.warning) + list(at.info))
