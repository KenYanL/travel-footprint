"""Palette names and the UTC holiday switch shared with contrib-tetris."""

from __future__ import annotations

from datetime import date

import pytest

from footprint import PALETTES, THEMES, InputError, parse_badge, parse_format, parse_palette, resolve_palette


def test_palette_strips_and_lowercases() -> None:
    assert parse_palette(" Halloween ") == "halloween"
    assert parse_palette("Christmas") == "christmas"
    assert parse_palette("AUTO") == "auto"
    assert parse_palette("default") == "default"


def test_unknown_palette_names_the_choices() -> None:
    with pytest.raises(InputError, match="neon") as caught:
        parse_palette("neon")
    message = str(caught.value)
    assert "halloween" in message
    assert "christmas" in message
    assert "auto" in message


def test_empty_palette_is_rejected() -> None:
    with pytest.raises(InputError, match="empty"):
        parse_palette("  ")
    with pytest.raises(InputError, match="palette"):
        parse_palette(None)


def test_auto_is_halloween_only_on_october_31() -> None:
    for year in (2024, 2026, 2028):
        assert resolve_palette("auto", date(year, 10, 31)) == "halloween"
        assert resolve_palette("auto", date(year, 10, 30)) == "default"
        assert resolve_palette("auto", date(year, 11, 1)) == "default"
    assert resolve_palette("halloween", date(2026, 11, 1)) == "halloween"
    assert resolve_palette("halloween", date(2026, 12, 25)) == "halloween"


def test_auto_is_christmas_on_december_24_and_25() -> None:
    for year in (2024, 2026, 2028):
        for day in (24, 25):
            assert resolve_palette("auto", date(year, 12, day)) == "christmas"
        assert resolve_palette("auto", date(year, 12, 23)) == "default"
        assert resolve_palette("auto", date(year, 12, 26)) == "default"
        assert resolve_palette("auto", date(year, 12, 27)) == "default"
        assert resolve_palette("auto", date(year, 10, 31)) == "halloween"
    assert resolve_palette("christmas", date(2026, 12, 23)) == "christmas"
    assert resolve_palette("christmas", date(2026, 6, 1)) == "christmas"


def test_dark_palette_values_match_the_contract() -> None:
    assert PALETTES["default"]["dark"] == {"visited": "#3fb950", "dot": "#ffffff"}
    assert PALETTES["halloween"]["dark"] == {"visited": "#c46212", "dot": "#e3d04f"}
    assert PALETTES["christmas"]["dark"] == {
        "visited": "#bc4749",
        "stripe": "#6a994e",
        "dot": "#f2e8cf",
    }
    assert "stripe" not in PALETTES["default"]["dark"]
    assert "stripe" not in PALETTES["halloween"]["dark"]


def test_light_palette_values_are_the_documented_equivalents() -> None:
    assert PALETTES["default"]["light"] == {"visited": "#1a7f37", "dot": "#1f2328"}
    assert PALETTES["halloween"]["light"] == {"visited": "#c46212", "dot": "#1f2328"}
    assert PALETTES["christmas"]["light"] == {
        "visited": "#bc4749",
        "stripe": "#6a994e",
        "dot": "#f2e8cf",
    }


def test_chrome_colors() -> None:
    assert THEMES["dark"]["background"] == "#0d1117"
    assert THEMES["dark"]["land"] == "#30363d"
    assert THEMES["dark"]["edge"] == "#0d1117"
    assert THEMES["light"]["background"] == "#ffffff"
    assert THEMES["light"]["land"] == "#d0d7de"


def test_unknown_palette_suggests_a_close_name() -> None:
    with pytest.raises(InputError, match="chrismas") as caught:
        parse_palette("chrismas")
    message = str(caught.value)
    assert "Did you mean christmas?" in message
    assert "halloween" in message


def test_unrelated_palette_gets_no_suggestion() -> None:
    with pytest.raises(InputError, match="neon") as caught:
        parse_palette("neon")
    assert "Did you mean" not in str(caught.value)


def test_unknown_format_suggests_a_close_name() -> None:
    with pytest.raises(InputError, match="pnng") as caught:
        parse_format("pnng")
    assert "Did you mean png?" in str(caught.value)


def test_unknown_badge_value_suggests_true_or_false() -> None:
    with pytest.raises(InputError, match="flase") as caught:
        parse_badge("flase")
    assert "Did you mean false?" in str(caught.value)
