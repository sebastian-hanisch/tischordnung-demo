"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset liefert eine zulässige Aufteilung."""

import tis_constants as C
import tis_presets as P
import tis_runs as R

KEYS = {"n", "cap", "reserve", "kind", "dens", "enemy", "fam", "seed"}


def settings_of(name):
    return R.Settings(**{**{k: v for k, v in C.PRESETS[next(iter(C.PRESETS))].items()}, **C.PRESETS[name]})


def test_every_preset_has_help_and_the_default_preset_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    assert set(C.PRESETS[next(iter(C.PRESETS))]) == KEYS == set(P.PRESET_KEYS)
    assert all(C.PRESET_HELP[name] for name in C.PRESETS)


def test_preset_values_are_inside_the_slider_bounds_or_options():
    for name in C.PRESETS:
        st = settings_of(name)
        assert C.N_MIN <= st.n <= C.N_MAX and st.n % C.N_STEP == 0 and C.CAP_MIN <= st.cap <= C.CAP_MAX and C.RESERVE_MIN <= st.reserve <= C.RESERVE_MAX
        assert st.kind in C.KINDS and C.DENS_MIN <= st.dens <= C.DENS_MAX and C.ENEMY_MIN <= st.enemy <= C.ENEMY_MAX and C.FAM_MIN <= st.fam <= C.FAM_MAX
        assert 0 <= st.seed <= C.SEED_MAX, name


def test_default_preset_equals_the_default_settings():
    assert R.Settings(**C.PRESETS["Familien (Voreinstellung)"]) == R.Settings()


def test_setting_specs_cover_every_preset_key_and_the_other_controls():
    assert set(P.PRESET_KEYS.values()) <= set(P.SETTING_SPECS)
    assert set(P.SETTING_SPECS) - set(P.PRESET_KEYS.values()) == {"share_slider", "pen_slider"}      # Fairness-Anteil und Umzugsstrafe setzt kein Preset


def test_presets_differ_from_the_default_in_what_their_help_says():
    base = settings_of("Familien (Voreinstellung)")
    assert settings_of("Strukturlos dicht").kind == "zufall" and settings_of("Strukturlos dicht").dens == 80 and settings_of("Strukturlos dicht").enemy == 40
    assert settings_of("Viele Feindschaften").enemy == 40 and settings_of("Viele Feindschaften").kind == base.kind
    assert settings_of("Ein Tisch mehr").reserve == 1 and settings_of("Ein Tisch mehr").k == base.k + 1
    big = settings_of("Große Feier (48 Gäste)")
    assert (big.n, big.cap, big.k) == (48, 8, 6)
    thin = settings_of("Dünne Beziehungen")
    assert (thin.kind, thin.dens, thin.enemy) == ("zufall", 10, 30)
    assert len({settings_of(name) for name in C.PRESETS}) == len(C.PRESETS)                           # kein Preset gleicht einem anderen


def test_every_preset_gives_a_feasible_result():
    for name in C.PRESETS:
        a = R.analyse(settings_of(name), polish_fair=False)
        assert a.valid and a.summe.total == a.best and a.fair.total >= a.threshold, name
