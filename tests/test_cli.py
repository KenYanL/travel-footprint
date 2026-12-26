"""CLI failures and the composite action wiring."""

from __future__ import annotations

from pathlib import Path

import pytest

from travel_footprint import main

ROOT = Path(__file__).resolve().parents[1]


def test_unknown_palette_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out), "--palette", "neon"])
    assert code == 1
    assert not out.exists()
    captured = capsys.readouterr()
    assert "neon" in captured.err
    assert "travel-footprint:" in captured.err
    assert "Did you mean" not in captured.err


def test_misspelled_palette_suggests_the_real_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out), "--palette", "chrismas"])
    assert code == 1
    assert not out.exists()
    captured = capsys.readouterr()
    assert "Did you mean christmas?" in captured.err


def test_bad_date_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("{}\n", encoding="utf-8")
    code = main(["--config", str(config), "--out", str(tmp_path / "dist"), "--date", "2026-13-01"])
    assert code == 1
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_missing_config_is_rejected(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--config", str(tmp_path / "missing.yml"), "--out", str(tmp_path / "dist")])
    assert code == 1
    captured = capsys.readouterr()
    assert "does not exist" in captured.err
    assert "Traceback" not in captured.err
    assert not (tmp_path / "dist").exists()


def test_config_directory_is_rejected_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["--config", str(tmp_path), "--out", str(tmp_path / "dist")])
    assert code == 1
    captured = capsys.readouterr()
    assert "is a directory" in captured.err
    assert "does not exist" not in captured.err
    assert "Traceback" not in captured.err
    assert not (tmp_path / "dist").exists()


def test_non_utf8_config_is_rejected_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "travel.yml"
    config.write_bytes(b"countries:\n  - NZ\n\xff")
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out)])
    assert code == 1
    captured = capsys.readouterr()
    assert "not valid UTF-8" in captured.err
    assert "Traceback" not in captured.err
    assert not out.exists()


def test_output_file_is_rejected_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    out.write_text("not a directory\n", encoding="utf-8")
    before = out.read_bytes()
    code = main(["--config", str(config), "--out", str(out)])
    assert code == 1
    captured = capsys.readouterr()
    assert "is a file" in captured.err
    assert "Traceback" not in captured.err
    assert out.is_file()
    assert out.read_bytes() == before
    assert not (tmp_path / "travel-map.png").exists()


def test_output_blocked_by_a_parent_file_is_rejected_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    blocker = tmp_path / "blocked"
    blocker.write_text("not a directory\n", encoding="utf-8")
    out = blocker / "dist"
    code = main(["--config", str(config), "--out", str(out)])
    assert code == 1
    captured = capsys.readouterr()
    assert "cannot be created" in captured.err
    assert str(blocker) in captured.err
    assert "Traceback" not in captured.err
    assert blocker.is_file()
    assert not out.exists()


def test_cli_renders_the_example(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "dist"
    code = main(
        [
            "--config",
            str(ROOT / "travel.example.yml"),
            "--out",
            str(out),
            "--palette",
            "auto",
            "--date",
            "2026-10-31",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "palette halloween" in captured.out
    assert (out / "travel-map.png").is_file()
    assert (out / "travel-map-light.png").is_file()
    assert not (out / "travel-map.svg").exists()
    assert not (out / "travel-map-light.svg").exists()


def test_format_svg_writes_svg_only(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out), "--format", "svg"])
    assert code == 0
    captured = capsys.readouterr()
    assert "palette default" in captured.out
    assert (out / "travel-map.svg").is_file()
    assert (out / "travel-map-light.svg").is_file()
    assert not (out / "travel-map.png").exists()
    assert not (out / "travel-map-light.png").exists()
    assert str(out / "travel-map.svg") in captured.out


def test_format_both_writes_png_and_svg(tmp_path: Path) -> None:
    config = tmp_path / "travel.yml"
    config.write_text(
        "countries:\n  - NZ\ncities:\n  - name: Site A\n    lat: -41.0\n    lon: 174.0\n",
        encoding="utf-8",
    )
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out), "--format", " Both "])
    assert code == 0
    for name in (
        "travel-map.png",
        "travel-map-light.png",
        "travel-map.svg",
        "travel-map-light.svg",
    ):
        assert (out / name).is_file(), name


def test_unknown_format_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    code = main(["--config", str(config), "--out", str(out), "--format", "gif"])
    assert code == 1
    assert not out.exists()
    captured = capsys.readouterr()
    assert "gif" in captured.err
    assert "svg" in captured.err
    assert "both" in captured.err


def test_action_yml_exposes_config_output_and_palette() -> None:
    import yaml

    text = (ROOT / "action.yml").read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    assert data["runs"]["using"] == "composite"
    assert set(data["inputs"]) == {"config", "output", "palette", "format", "badge", "timezone"}
    assert data["inputs"]["timezone"]["default"] == "UTC"
    assert "America/Chicago" in data["inputs"]["timezone"]["description"]
    assert '--timezone "${TRAVEL_TIMEZONE-UTC}"' in text
    assert data["inputs"]["config"]["default"] == "travel.yml"
    assert data["inputs"]["output"]["default"] == "dist"
    assert data["inputs"]["palette"]["default"] == "default"
    assert data["inputs"]["format"]["default"] == "png"
    assert data["inputs"]["badge"]["default"] == "true"
    assert "false" in data["inputs"]["badge"]["description"]
    assert "travel-badge.svg" in data["inputs"]["badge"]["description"]
    assert "svg" in data["inputs"]["format"]["description"]
    assert "both" in data["inputs"]["format"]["description"]
    assert "travel_footprint.py" in text
    assert '--palette "${TRAVEL_PALETTE-default}"' in text
    assert '--format "${TRAVEL_FORMAT-png}"' in text
    assert '--badge "${TRAVEL_BADGE-true}"' in text
    assert "TRAVEL_BADGE: ${{ inputs.badge }}" in text
    assert "requirements.txt" in text
    outputs = data["outputs"]
    assert set(outputs) == {
        "map_dark_path",
        "map_light_path",
        "map_dark_svg_path",
        "map_light_svg_path",
        "badge_path",
    }
    assert outputs["map_dark_svg_path"]["value"] == "${{ steps.render.outputs.map_dark_svg_path }}"
    assert outputs["badge_path"]["value"] == "${{ steps.render.outputs.badge_path }}"
    assert "travel-map.svg" in text
    assert "travel-map-light.svg" in text
    assert "travel-badge.svg" in text


def test_workflow_runs_pytest_on_pull_requests() -> None:
    text = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
    assert "pull_request" in text
    assert "pytest" in text
    assert "python -m build" in text
    assert "twine check" in text


def test_output_filename_that_is_a_directory_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    out.mkdir()
    blocker = out / "travel-map.png"
    blocker.mkdir()
    leftover = out / "already.png"
    leftover.write_bytes(b"keep")
    code = main(["--config", str(config), "--out", str(out)])
    assert code == 1
    captured = capsys.readouterr()
    assert "travel-map.png" in captured.err
    assert "directory" in captured.err
    assert blocker.is_dir()
    assert leftover.read_bytes() == b"keep"
    assert not (out / "travel-map-light.png").exists()
    assert not (out / "travel-badge.svg").exists()


def test_badge_path_that_is_a_directory_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "travel.yml"
    config.write_text("countries:\n  - NZ\n", encoding="utf-8")
    out = tmp_path / "dist"
    out.mkdir()
    (out / "travel-badge.svg").mkdir()
    code = main(["--config", str(config), "--out", str(out), "--format", "svg"])
    assert code == 1
    assert "travel-badge.svg" in capsys.readouterr().err
    assert not (out / "travel-map.svg").exists()
    assert not (out / "travel-map-light.svg").exists()
    assert (out / "travel-badge.svg").is_dir()


def test_failed_run_cleanup_leaves_directories_in_place(tmp_path: Path) -> None:
    from footprint import _remove_written_files

    folder = tmp_path / "travel-map.png"
    folder.mkdir()
    written = tmp_path / "travel-map-light.png"
    written.write_bytes(b"partial")
    _remove_written_files([written, folder])
    assert folder.is_dir()
    assert not written.exists()
