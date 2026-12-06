# Notes for Claude (read before every change)

## Version numbers: every update gets one
- **Before committing an update, run `python3 tools/bump_version.py`** and commit the new `VERSION` together with the change.
  One bump per update (per commit pushed to `develop` or the release branch); never skip or reuse a number.
- The scheme: `0.0.1`, `0.0.2`, ... all the way to **`0.0.100`**, then **`0.1.0`**; `0.1.100` is followed by `0.2.0`, and so
  on. The script handles the rollover; `python3 tools/bump_version.py --check` validates the file.
- Start the commit message with the version: `v0.0.5: Unique sprites for all 100 army leaders`.
- Tell the user the new version number in the reply.
- CI (`.github/workflows/pages.yml`) builds the game with exactly this number (shown in-game as `v0.0.5`) and tags
  published builds `v<version>`.

## Branches
- Work on **`develop`**. Publishing happens by merging into the release branch; only open a PR when asked.

## Tests (all seven run in CI on every push to `develop`; releases to main and PRs from develop only build)
```
godot --headless --path . --script tests/action_tests.gd
godot --headless --path . --script tests/deck_tests.gd
godot --headless --path . res://tests/deck_flow.tscn
BOT_QUICK=1 godot --headless --path . res://tests/deck_battle.tscn
godot --headless --path . res://tests/quick_battle.tscn
godot --headless --path . --script tests/hub_tests.gd
godot --headless --path . res://tests/hub_flow.tscn
```
- `BOT_QUICK=1` fights the bot's waves as quick battles (the same ticks without the 3D presentation; outcomes are
  identical, which `quick_battle.tscn` checks). Drop it to watch the bots on the full 3D battlefield.
- The vertical slice (`?slice=A|B|C`, `scripts/deck/slice.gd`): `quick_battle.tscn` also runs its check;
  `godot --headless --path . res://tests/slice_bench.tscn` is the full benchmark (docs/slice_benchmark.md).

## Generated content
- Data and art come from the scripts in `tools/` (`build_roster.py`, `build_recruits.py`, `gen_deck_art.py`,
  `gen_leaders.py`, `gen_audio.py`, ...). Change the script and regenerate; don't hand-edit the generated JSON or PNGs.
- After generating new images, run `godot --headless --import` so their `.import` files exist, and commit those too.

## Commits
- No model names or IDs in commits, code or docs.
