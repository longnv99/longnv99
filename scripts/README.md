# Maintaining Snoopy & Bug

The profile uses native GitHub Markdown and relative `picture` sources. Each scene is one self-contained SVG. The browser chooses the size, color scheme and motion preference. A missing media match falls back to morning artwork. The profile has no JavaScript or runtime font requests.

## Updating safely

Run from the repository root with Python 3.10 or newer. The routine generator and its tests use the standard library.

```sh
python -B -m unittest discover -s scripts -p "test_*.py"
python -B scripts/trail.py
```

The second command uses `GITHUB_TOKEN` from the environment. In Actions it is supplied by GitHub. Keep credentials out of arguments and files. Use `--out DIRECTORY` to inspect the live result separately.

For an offline check, supply a test GraphQL response matching `QUERY` in `trail.py` and its inclusive last date. Only the calendar fields are required. The renderer labels test output and blocks fixture writes to the public assets directory.

```sh
python -B scripts/trail.py --fixture test-response.json --end 2024-12-29 --out profile-preview/offline
```

After the owner publishes the workflow, **Snoopy and Bug** runs on request and at 06:17, 09:17, 12:17, 14:17, 18:17 and 22:17 in Vietnam. Runs and image caches can lag. The bot writes only changed desk, activity and calendar SVGs to the default branch. No personal token is needed. Branch protection or an installation restriction can prevent an update. Check the run log and the last successful artwork before retrying.

## Reading the data

- A GitHub GraphQL query retrieves the last twelve months through the current UTC day. Each date is validated against its position and total. A separate signed-out GitHub calendar check excludes days invisible to visitors. Visible counts must match and the color level comes from the public calendar. A changed HTML format, missing date, conflicting count, incomplete response or rate limit stops the refresh before publication.
- The desktop grid starts in the actual first week. Mobile shows the last 13 Sunday-based calendar columns including the current partial week. An oblique projection gives each key a top and a front face. Depth order is independent of animation.
- Public count includes all owned public repositories and is checked against GitHub’s public user endpoint. Stars and language byte totals exclude forks. The three largest languages are ranked across those repositories. Above 100 repositories or 50 languages per repository, extend pagination before refreshing. Incomplete lists are rejected.
- The streak counts consecutive nonzero days ending on the last displayed UTC date, bounded by the calendar. A partial day can change. Automated updates use the GitHub Actions bot identity and never add to Long’s counts in the renderer.

## Changing Bug

- Edit `bug.svg` for the shared vector character, `scene.svg` for the 16-second chase, `mill.svg` for the landscape, and `illustration.py` for the gait, grid, stats and achievements. The walking lane is outside the calendar.
- `behavior()` compares today with the preceding active days. Zero means sleep. The lower, middle and upper thirds select walking, playing and celebrating. A new high earns a crown. Each multiple of seven consecutive active days earns a fish. The desk vignette independently follows `Asia/Ho_Chi_Minh` and describes only Bug’s day. It never implies availability.
- `theme.py` contains shared colors, midnight lighting substitutions and the explicit motion-free fallback. The desk clock selects the same action in both themes.
- `art.py` composes vector lettering, articulated details, lighting and environmental animations over separate morning and midnight WebP illustrations. Run `python -B scripts/art.py` to reuse the embedded artwork. For replacement plates, pass a folder of WebPs named after each base scene, including the poses and their dark counterparts. Keep the same aspect ratios and landmarks, then inspect the masks. Re-run `trail.py` to select the current desk and refresh generated scenes.

## Lettering

The original fonts come from the official Google Fonts collection. The outlines in `type.json` are distributed with the [SIL Open Font License 1.1](OFL.txt). The SVGs contain paths with local coordinates. The letters in the Snoopy wordmark are customized in `art.py`.

| Source | Local input filename | Role |
| --- | --- | --- |
| [Fredoka](https://github.com/google/fonts/tree/main/ofl/fredoka) | fredoka.ttf | Wordmark, 700 |
| [Plus Jakarta Sans](https://github.com/google/fonts/tree/main/ofl/plusjakartasans) | plusjakartasans.ttf | Name, greeting, subtitle and labels, 500–600 |
| [JetBrains Mono](https://github.com/google/fonts/tree/main/ofl/jetbrainsmono) | jetbrainsmono.ttf | Username, CRT, dates and figures, 500–600 |

Only rebuilding the glyph set needs FontTools and uharfbuzz. Download the upright variable TTFs, rename them as above and run `python scripts/build_type.py FONT_DIRECTORY`. Regenerate the art and calendars after changing the glyphs. Keep native Markdown for all links and project descriptions.
