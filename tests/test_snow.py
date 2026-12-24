"""Christmas snowfall on the SVG maps."""

from __future__ import annotations

import re
import subprocess
import sys
import xml.dom.minidom
from datetime import date
from pathlib import Path

import pytest

from footprint import (
    InputError,
    add_snow,
    load_config,
    load_world,
    parse_snow,
    render_maps,
    render_svg,
    resolve_travel,
    snow_enabled,
)

ROOT = Path(__file__).resolve().parents[1]
REDUCED = "@media (prefers-reduced-motion:reduce){#snow{display:none}}"


@pytest.fixture(scope="module")
def world():
    return load_world()


@pytest.fixture(scope="module")
def resolved(world):
    return resolve_travel(load_config(ROOT / "demo" / "travel.yml"), world)


def _svg(world, resolved, theme: str, palette: str, path: Path, snow: str = "auto") -> str:
    render_svg(world, resolved, theme, palette, path, snow)
    return path.read_text(encoding="utf-8")


def test_parse_snow_accepts_the_three_modes_and_rejects_others() -> None:
    assert parse_snow("auto") == "auto"
    assert parse_snow(" ON ") == "on"
    assert parse_snow("off") == "off"
    for bad in ("", "yes", "sometimes"):
        with pytest.raises(InputError, match="snow"):
            parse_snow(bad)


def test_auto_snows_only_on_christmas() -> None:
    assert snow_enabled("auto", "christmas")
    assert not snow_enabled("auto", "default")
    assert not snow_enabled("auto", "halloween")
    assert snow_enabled("on", "default")
    assert not snow_enabled("off", "christmas")


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_auto_adds_snow_to_christmas_svg_only(world, resolved, tmp_path: Path, theme: str) -> None:
    christmas = _svg(world, resolved, theme, "christmas", tmp_path / "c.svg")
    assert 'id="snow"' in christmas
    assert "@keyframes snow-fall" in christmas
    assert REDUCED in christmas
    assert 'clip-path="url(#snow-clip)"' in christmas
    assert "<script" not in christmas
    for palette in ("default", "halloween"):
        plain = _svg(world, resolved, theme, palette, tmp_path / f"{palette}.svg")
        assert 'id="snow"' not in plain
        assert "snow-fall" not in plain
    xml.dom.minidom.parseString(christmas)


def test_snow_on_adds_snow_to_every_palette(world, resolved, tmp_path: Path) -> None:
    for palette in ("default", "halloween", "christmas"):
        text = _svg(world, resolved, "dark", palette, tmp_path / f"{palette}.svg", "on")
        assert 'id="snow"' in text


def test_snow_off_removes_snow_from_christmas(world, resolved, tmp_path: Path) -> None:
    text = _svg(world, resolved, "dark", "christmas", tmp_path / "c.svg", "off")
    assert 'id="snow"' not in text
    assert "snow-clip" not in text


def test_light_theme_uses_a_slate_flake_and_dark_theme_a_near_white_one(
    world, resolved, tmp_path: Path
) -> None:
    dark = _svg(world, resolved, "dark", "christmas", tmp_path / "d.svg")
    light = _svg(world, resolved, "light", "christmas", tmp_path / "l.svg")
    snow_dark = dark[dark.index('id="snow"') :]
    snow_light = light[light.index('id="snow"') :]
    assert 'fill="#f4f7fb"' in snow_dark
    assert 'fill="#9bb6d6"' in snow_light
    assert 'fill="#f4f7fb"' not in snow_light


def test_snow_is_deterministic_and_keeps_the_map(world, resolved, tmp_path: Path) -> None:
    first = _svg(world, resolved, "dark", "christmas", tmp_path / "a.svg")
    second = _svg(world, resolved, "dark", "christmas", tmp_path / "b.svg")
    assert first == second
    plain = _svg(world, resolved, "dark", "christmas", tmp_path / "c.svg", "off")
    stripped = re.sub(r'\n    <clipPath id="snow-clip">.*?</clipPath>', "", first, flags=re.S)
    stripped = stripped[: stripped.index("  <style>#snow")] + "</svg>\n"
    assert stripped == plain
    assert first.count('class="sf"') == 83
    assert "animation-delay:-" in first


def test_add_snow_works_without_an_existing_defs(world, resolved, tmp_path: Path) -> None:
    plain = _svg(world, resolved, "dark", "default", tmp_path / "d.svg")
    snowy = add_snow(plain, "dark")
    xml.dom.minidom.parseString(snowy)
    assert 'id="snow-clip"' in snowy


def test_render_maps_passes_snow_through(world, tmp_path: Path) -> None:
    config = load_config(ROOT / "demo" / "travel.yml")
    render_maps(config, tmp_path / "off", "christmas", date(2026, 12, 25), world=world,
                image_format="svg", snow="off")
    render_maps(config, tmp_path / "auto", "auto", date(2026, 12, 25), world=world,
                image_format="both")
    assert 'id="snow"' not in (tmp_path / "off" / "travel-map.svg").read_text(encoding="utf-8")
    assert 'id="snow"' in (tmp_path / "auto" / "travel-map.svg").read_text(encoding="utf-8")
    assert 'id="snow"' in (tmp_path / "auto" / "travel-map-light.svg").read_text(encoding="utf-8")
    with pytest.raises(InputError, match="snow"):
        render_maps(config, tmp_path / "bad", "christmas", date(2026, 12, 25), world=world,
                    image_format="svg", snow="maybe")


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "travel_footprint.py"), *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


def test_cli_snow_flag(tmp_path: Path) -> None:
    base = ["--config", "demo/travel.yml", "--format", "svg", "--palette", "christmas"]
    ok = _cli(*base, "--out", str(tmp_path / "off"), "--snow", "off")
    assert ok.returncode == 0, ok.stderr
    assert 'id="snow"' not in (tmp_path / "off" / "travel-map.svg").read_text(encoding="utf-8")
    auto = _cli(*base, "--out", str(tmp_path / "auto"))
    assert auto.returncode == 0, auto.stderr
    assert 'id="snow"' in (tmp_path / "auto" / "travel-map.svg").read_text(encoding="utf-8")
    bad = _cli(*base, "--out", str(tmp_path / "bad"), "--snow", "of")
    assert bad.returncode != 0
    assert "snow" in bad.stderr
    assert not (tmp_path / "bad").exists()
