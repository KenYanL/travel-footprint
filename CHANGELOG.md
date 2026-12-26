# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Optional `--timezone` option and `timezone` action input (default `UTC`). `palette: auto` picks the holiday from today's date in that IANA timezone, for example `America/Chicago`, so the holiday changes at local midnight instead of midnight UTC. `--date` is still used as written. An unknown or empty timezone name fails with a message that names `--timezone`.

### Changed

- `palette: auto` now uses the Christmas map on 24-25 December instead of 24-26 December. 26 December is the green map again.

- Christmas snowfall on the SVG maps. With the new `--snow` option left at `auto`, `travel-map.svg` and `travel-map-light.svg` get a pure CSS snowfall when the palette is `christmas` (including `auto` on 24-25 December). `--snow on` adds it to every SVG map and `--snow off` never adds it. Flakes are `#f4f7fb` on the dark map and `#9bb6d6` on the light map. The snow is seeded, so repeated runs match, and it is hidden under `prefers-reduced-motion: reduce`. PNG maps and the badge are unchanged.

### Fixed

- `--out` under a parent path that is a file now fails with an `InputError` that names both paths, before the map data is loaded and without a traceback. An `--out` that is itself a file already failed this way; that case is now tested too.
- If `travel-map.png`, `travel-map-light.png`, the SVG copies, or `travel-badge.svg` already exists as a directory inside `--out`, the run now fails with a message naming that path and writes none of the output files. Cleaning up a failed run also leaves those directories in place instead of raising `IsADirectoryError`.
- A misspelled `--palette`, `--format`, or `--badge` value now gets a suggestion when one is close. `--palette chrismas` fails with "Did you mean christmas?", and `--format pnng` suggests `png`. An unrelated typo such as `--palette neon` keeps the plain list of supported values.

## [1.0.0] - 2026-11-17

### Added

- Marketplace publishing prep. The action `description` is 120 characters, under the GitHub Marketplace limit of 125. The MIT LICENSE copyright uses KenYanL.

- A config path that is a directory, not valid UTF-8, or otherwise unreadable now fails with a `ConfigError` that names the path. A directory is no longer described as missing. These errors do not raise the underlying OS or decode exception.
- A city listed twice under `cities` with the same name and coordinates now fails with a message naming the repeated entry. Names match ignoring case and punctuation, and coordinates match to four decimal places. Cities that share a name at different coordinates, such as two Portlands, are still allowed.
- A `planned_states` entry now fails when the United States is listed under `countries`. The whole country already counts as visited, so the message names the planned state and suggests moving visited states to `us_states`.
- A planned city that is also listed under `cities` now fails with a message naming both entries. Names match ignoring case and punctuation, the same rule `planned_states` already follows for `us_states`.
- A misspelled config key now gets a suggestion. `contries:` fails with "Did you mean 'countries' for 'contries'?", and a city key such as `lattitude` suggests `latitude`. Matching ignores case. Keys with no close match keep the plain list of supported keys.
- Packaging for the CLI. `pyproject.toml` builds `travel-footprint` 1.0.0 with a `travel-footprint` console script and the Natural Earth files inside the package. CI runs `python -m build` and checks that the sdist and wheel exist. The package is not published on PyPI until that upload is approved.
- `planned` and `planned_states`. Planned cities use the same shape as `cities`, and planned US states accept a name or USPS code. They are drawn in the palette accent and are not counted as visited. In SVG they pulse with SMIL on a 1.8s loop: a planned state fades between opacity 0.25 and 0.6 with a dashed outline, and a planned city shows an expanding ring plus a dot. PNG keeps that fill and dot static. Configs that omit the keys are unchanged. Planned places are left out of the stats badge.
- Stats badge `travel-badge.svg`, written next to the map. It is on by default. `--badge false`, or the action input `badge: false`, skips it. The badge is a self-contained SVG with no network request. It shows countries visited, that count as a percent of the countries the map can draw, and US states. China provinces and Japan prefectures are included when those units are drawn. Colors follow the active palette: default green `#3fb950`, Halloween orange `#c46212` with yellow `#e3d04f`, and Christmas red `#bc4749` with green `#6a994e` and cream `#f2e8cf`. The map files are unchanged. Planned states and planned cities are not included in these counts.
- SVG output. `--format svg` writes `travel-map.svg` and `travel-map-light.svg`. `--format both` writes those beside the PNGs. The default stays `png`, so existing runs still write only the two PNGs. The action input is `format`, with `map_dark_svg_path` and `map_light_svg_path` set when an SVG is written. Christmas stripes are an SVG pattern: visited regions stay `#bc4749` with `#6a994e` 8px diagonal bands and `#f2e8cf` dots. Default and Halloween stay solid fills.
- Reusable composite action and `travel_footprint.py` CLI that render a Pacific-centred world map from a YAML file of countries, US states, and cities. Writes `travel-map.png` (dark) and `travel-map-light.png` (light).
- `china_provinces` and `japan_prefectures`. A listed province, autonomous region, municipality, or prefecture is filled on its own; the rest of that country stays plain land. Names accept the Natural Earth English name or an ISO 3166-2 code. An unknown name fails with a suggestion when one is close. Listing `China` or `Japan` under `countries` still fills that country entirely, and the subdivision list is not drawn on top.
- Japanese prefectures from a public-domain Natural Earth 1:10m admin-1 extract in `data/`. The vendored 1:50m admin-1 file has Chinese provinces and US states, and it does not include Japan.
- Palettes `default`, `halloween`, `christmas`, and `auto`. `auto` uses Halloween on 31 October (UTC), Christmas on 24, 25, and 26 December (UTC), and the green map every other day.
- Vendored Natural Earth 1:50m admin-0 and admin-1 extracts, with a download cache and sha256 check when the files are absent.
- Pytest coverage for config validation, palette dates, and a smoke render. The CI workflow runs those tests on pull requests.
- Fictional README demo in `demo/`, rebuilt by `scripts/make_demo.py` from a fixed seed.

### Changed

- Listing US states paints only those states. The rest of the United States stays the plain land color, including Alaska and every state that was not listed. The lighter whole-country tint is gone. A country listed under `countries` still fills entirely.
- Christmas visited regions use diagonal stripes: red `#bc4749` with green `#6a994e`, 8 pixels per band at the output resolution, clipped to the visited shapes. City dots stay `#f2e8cf`. Default and Halloween stay solid fills.
- The fictional demo is a larger seeded sample, spread across every continent, and it skips disputed territories plus a fixed list of sensitive countries.

[Unreleased]: https://github.com/KenYanL/travel-footprint/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/KenYanL/travel-footprint/releases/tag/v1.0.0
