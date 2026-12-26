"""Optional IANA timezone for the day ``palette: auto`` follows."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

import travel_footprint.footprint as footprint_module
from footprint import (
    DEFAULT_TIMEZONE,
    InputError,
    load_timezone,
    resolve_palette,
    today_in_timezone,
)
from travel_footprint import main

ROOT = Path(__file__).resolve().parents[1]


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _auto_at(moment: str, tz: str | None = None) -> tuple[str, date]:
    instant = _utc(moment)
    day = today_in_timezone(now=instant) if tz is None else today_in_timezone(tz, now=instant)
    return resolve_palette("auto", day), day


def test_default_timezone_is_utc() -> None:
    assert DEFAULT_TIMEZONE == "UTC"
    for moment in (
        "2026-12-24T03:00:00Z",
        "2026-12-26T03:00:00Z",
        "2026-12-27T03:00:00Z",
        "2027-01-01T03:00:00Z",
    ):
        assert today_in_timezone(now=_utc(moment)) == _utc(moment).date()
        assert today_in_timezone("UTC", now=_utc(moment)) == _utc(moment).date()
    assert _auto_at("2026-12-24T03:00:00Z") == ("christmas", date(2026, 12, 24))


def test_chicago_christmas_eve_starts_at_chicago_midnight() -> None:
    # 2026-12-24 03:00 UTC is 2026-12-23 21:00 CST.
    assert _auto_at("2026-12-24T03:00:00Z", "UTC") == ("christmas", date(2026, 12, 24))
    assert _auto_at("2026-12-24T03:00:00Z", "America/Chicago") == ("default", date(2026, 12, 23))
    assert _auto_at("2026-12-24T05:59:00Z", "America/Chicago") == ("default", date(2026, 12, 23))
    assert _auto_at("2026-12-24T06:00:00Z", "America/Chicago") == ("christmas", date(2026, 12, 24))


def test_chicago_christmas_ends_after_december_25() -> None:
    assert _auto_at("2026-12-26T03:00:00Z", "America/Chicago") == ("christmas", date(2026, 12, 25))
    # Chicago midnight at the start of 26 December is 06:00 UTC.
    assert _auto_at("2026-12-26T05:59:00Z", "America/Chicago") == ("christmas", date(2026, 12, 25))
    assert _auto_at("2026-12-26T06:00:00Z", "America/Chicago") == ("default", date(2026, 12, 26))
    # 2026-12-27 03:00 UTC is 2026-12-26 21:00 CST.
    assert _auto_at("2026-12-27T03:00:00Z", "America/Chicago") == ("default", date(2026, 12, 26))


def test_chicago_daylight_time_boundary() -> None:
    # In July Chicago is UTC-5, so the local day changes at 05:00 UTC.
    assert today_in_timezone("America/Chicago", now=_utc("2026-07-02T04:59:00Z")) == date(2026, 7, 1)
    assert today_in_timezone("America/Chicago", now=_utc("2026-07-02T05:00:00Z")) == date(2026, 7, 2)


def test_naive_now_is_read_as_utc() -> None:
    assert today_in_timezone("America/Chicago", now=datetime(2026, 12, 24, 3, 0)) == date(2026, 12, 23)


def test_timezone_name_is_validated() -> None:
    assert str(load_timezone(" America/Chicago ")) == "America/Chicago"
    for bad in ("Mars/Base", "America/Chcago", "../etc/passwd", "/usr/share/zoneinfo/UTC"):
        with pytest.raises(InputError) as caught:
            load_timezone(bad)
        message = str(caught.value)
        assert "timezone" in message
        assert repr(bad) in message
        assert "America/Chicago" in message
    for empty in ("", "   ", None, 5):
        with pytest.raises(InputError, match="timezone"):
            today_in_timezone(empty)


def _cli(tmp_path: Path, moment: str, *extra: str) -> int:
    with patch.object(footprint_module, "datetime", wraps=datetime) as clock:
        clock.now.return_value = _utc(moment)
        return main(
            [
                "--config",
                str(ROOT / "travel.example.yml"),
                "--out",
                str(tmp_path),
                "--format",
                "svg",
                "--badge",
                "false",
                "--palette",
                "auto",
                *extra,
            ]
        )


@pytest.mark.parametrize(
    ("moment", "extra", "expected"),
    [
        ("2026-12-24T03:00:00Z", [], "christmas"),
        ("2026-12-24T03:00:00Z", ["--timezone", "UTC"], "christmas"),
        ("2026-12-24T03:00:00Z", ["--timezone", "America/Chicago"], "default"),
        ("2026-12-26T03:00:00Z", ["--timezone", "America/Chicago"], "christmas"),
        ("2026-12-26T06:00:00Z", ["--timezone", "America/Chicago"], "default"),
        ("2026-12-26T12:00:00Z", [], "default"),
        ("2026-12-27T03:00:00Z", ["--timezone", "America/Chicago"], "default"),
    ],
)
def test_cli_timezone_changes_the_auto_day(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    moment: str,
    extra: list[str],
    expected: str,
) -> None:
    assert _cli(tmp_path, moment, *extra) == 0
    assert f"palette {expected}" in capsys.readouterr().out


def test_cli_date_is_not_shifted_by_timezone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = _cli(tmp_path, "2026-07-01T12:00:00Z", "--timezone", "America/Chicago", "--date", "2026-12-25")
    assert code == 0
    assert "palette christmas" in capsys.readouterr().out


def test_cli_rejects_invalid_timezone(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for bad in ("Mars/Base", ""):
        out = tmp_path / ("bad-" + (bad or "empty").replace("/", "-"))
        code = main(
            [
                "--config",
                str(ROOT / "travel.example.yml"),
                "--out",
                str(out),
                "--palette",
                "auto",
                "--timezone",
                bad,
            ]
        )
        assert code == 1
        err = capsys.readouterr().err
        assert "timezone (--timezone)" in err
        assert "America/Chicago" in err
        assert "Traceback" not in err
        assert not out.exists()
