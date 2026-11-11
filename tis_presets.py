"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import tis_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None
    hi: object = None
    options: tuple | None = None     # Auswahlregler: erlaubte Werte; `lo` und `hi` sind dann der erste und der letzte Eintrag


def _choice(url_param, caster, default, options):
    return SettingSpec(url_param, caster, default, options[0], options[-1], tuple(options))


SETTING_SPECS = {
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "cap_slider": SettingSpec("cap", int, C.DEFAULT_CAP, C.CAP_MIN, C.CAP_MAX),
    "reserve_slider": SettingSpec("reserve", int, C.DEFAULT_RESERVE, C.RESERVE_MIN, C.RESERVE_MAX),
    "kind_select": _choice("kind", str, C.DEFAULT_KIND, tuple(C.KINDS)),
    "dens_slider": SettingSpec("dens", int, C.DEFAULT_DENS, C.DENS_MIN, C.DENS_MAX),
    "enemy_slider": SettingSpec("enemy", int, C.DEFAULT_ENEMY, C.ENEMY_MIN, C.ENEMY_MAX),
    "fam_slider": SettingSpec("fam", int, C.DEFAULT_FAM, C.FAM_MIN, C.FAM_MAX),
    "share_slider": SettingSpec("share", int, C.DEFAULT_SHARE, C.SHARE_MIN, C.SHARE_MAX),
    "pen_slider": SettingSpec("pen", int, C.DEFAULT_PEN, C.PEN_MIN, C.PEN_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
# Schlüssel eines Presets (Name im Preset-Wörterbuch) -> Schlüssel im Session State; Werte, die ein Preset nicht nennt, bekommen den Standardwert
PRESET_KEYS = {"n": "n_slider", "cap": "cap_slider", "reserve": "reserve_slider", "kind": "kind_select", "dens": "dens_slider", "enemy": "enemy_slider", "fam": "fam_slider", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def options(state_key):
    return SETTING_SPECS[state_key].options


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt bzw. nur erlaubte Auswahlwerte."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.options is not None:
                if value not in spec.options:
                    continue
            else:
                if spec.lo is not None:
                    value = max(spec.lo, value)
                if spec.hi is not None:
                    value = min(spec.hi, value)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def preset_value(name, state_key):
    """Wert eines Reglers unter einem Preset: der genannte oder der Standardwert."""
    preset = C.PRESETS[name]
    key = next((k for k, v in PRESET_KEYS.items() if v == state_key), None)
    spec = SETTING_SPECS[state_key]
    return preset.get(key, spec.default) if key is not None else spec.default


def apply_preset(name):
    """Alle Regler auf das Preset setzen; was das Preset nicht nennt (auch Ansichtsregel und Zufalls-Seed), bekommt seinen Standardwert."""
    for state_key in SETTING_SPECS:
        st.session_state[state_key] = preset_value(name, state_key)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert)
    mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS, dann hebt auch seine Änderung die
    Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    for name in C.PRESETS:
        if all(st.session_state.get(state_key, spec.default) == preset_value(name, state_key) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
