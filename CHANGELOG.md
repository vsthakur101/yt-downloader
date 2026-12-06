# Changelog

All notable changes to this project are documented here. Format loosely
follows [Keep a Changelog](https://keepachangelog.com/).

## [0.1.0] - Unreleased

### Phase 1 — Foundation / MVP
- Typer CLI skeleton, `YtdlpAdapter` (sole `yt_dlp` import point), `Downloader`
  core (`get_info`, `download_video`).
- `download`, `info`, `formats`, `doctor` commands.
- Fixed: yt-dlp's own console progress bar leaking through Rich's progress
  display (`noprogress: True`).

### Phase 2 — Download management
- Pydantic config (`extra="forbid"`), TOML load/save, `YTDL_*` env overrides.
- SQLite queue + history (WAL mode), `QueueService`/`HistoryService`,
  bounded-concurrency queue runner.
- `playlist`, `audio`, `batch`, `stats` commands; `queue`/`history`/`config`
  sub-apps.
- Fixed: `sqlite3.ProgrammingError` from sharing one connection across
  `ThreadPoolExecutor` workers — both services now take a `db_path` and open
  a thread-local connection per call.
- Fixed: `DeprecationWarning` from sqlite3's default datetime adapter.

### Phase 3 — Advanced media features
- Subtitles, transcript (WebVTT parsing), thumbnail (with format
  conversion), clip (time-range download, optional frame-accurate re-encode).
- Search and channel discovery (`core/discovery.py`), playlist `sync`
  (skip already-downloaded items).
- `subtitles`, `transcript`, `thumbnail`, `clip`, `search`, `channel`, `sync`
  commands; download profiles (`profile` sub-app).
- Fixed: glob pattern matching broke on video IDs containing `[`/`]`
  (`glob.escape()`).
- Fixed: bare `"best"`/`"worst"` format selectors failed on videos with no
  pre-merged stream — switched to `"bv*+ba/b"`.
- Fixed: thumbnail format conversion silently no-opped under
  `skip_download=True` — yt-dlp only runs `before_dl`-stage postprocessors in
  that mode; moved the conversion postprocessor to that stage.

### Phase 4 — Production readiness
- Security pass: confirmed no `shell=True`/`os.system`/`eval`/`exec`, no
  automatic cookie reading, no telemetry.
- `--proxy` / `--limit-rate` wired into `download`, `playlist`, `audio`,
  `batch` (closing a gap: `bandwidth_limit` config existed but was never
  connected to yt-dlp's `ratelimit` option).
- `audio --playlist` actually implemented (`download_playlist_audio`) —
  previously advertised in the docstring but not implemented.
- `update --check`: detects install method (pipx / uv tool / Homebrew /
  source checkout / pip) and prints the matching upgrade command; never
  executes anything itself.
- Short hidden command aliases (`dl`, `pl`, `au`, `ba`, `se`, `doc`, `q`, `h`).
- Global `--json` output mode: `info`, `stats`, `search`, `history list`,
  `history search`, `queue list`, and `batch`'s summary emit structured JSON
  to stdout with logs on stderr.
- CLI-level tests (`typer.testing.CliRunner`) for argument validation across
  all URL/timestamp/format-taking commands.
- GitHub Actions CI (ubuntu/macos/windows matrix: ruff, mypy --strict,
  pytest with coverage).
- README, LICENSE (MIT), Makefile.

### Phase 4.1 — Second completeness/security pass
- Fixed: `config.download.retries` was defined but never read by the
  adapter (`retries`/`fragment_retries` were hardcoded to 5) — now wired
  through `YtdlpAdapter.download()`.
- Fixed: `HistoryService.is_duplicate()` existed but was never called —
  `download`/`audio` now skip a video already downloaded at the same
  quality/format (per `config.download.skip_existing`), with `--force` to
  override.
- `ytdl clean [--confirm] [--dry-run]`: removes yt-dlp's own leftover
  `.part`/`.ytdl`/`.temp` files under an output directory; previews by
  default.
- `doctor` now also checks: application version, `yt-dlp-ejs` availability,
  disk space, config validity, database health, output-directory
  permissions, and (opt-in via `--network`) YouTube reachability.
- Pre-download disk-space check: aborts a download on its first reported
  byte if the destination volume clearly can't hold the file.
- `history backup`/`history restore --confirm` (sqlite3's online backup
  API) and `history missing` (completed downloads whose file is gone).
- `PlaylistProgress`: an aggregate Total/Completed/Active/Failed header and
  Speed/Downloaded/Remaining footer around the existing per-item bars, for
  `playlist`, `sync`, and `audio --playlist`.
- CI: added a `security-audit` job (`pip-audit` against the resolved
  dependency set) and a package-build step (`uv build`); `make audit` and
  `make build` mirror both locally.
- README: added Development setup, Security considerations, and
  Contributing sections; updated coverage numbers.
- 37 new tests (160 total): `ytdlp_adapter.py`, `history_service.py`,
  `diagnostics.py`, `connection.py` (backup/restore), `clean.py`,
  `update_check.py`, and `PlaylistProgress` previously had none.

### Phase 4.2 — Third completeness pass: logging, profiles, containers
- Fixed: `[logging]` config existed but nothing in the codebase ever wrote
  a log. `core/logging_setup.py` now configures a file-backed `ytdl`
  logger from it, with sensitive URL query parameters (`token`, `key`,
  `signature`, etc.) redacted before logging; `YtdlpAdapter` logs every
  extraction/download attempt and outcome.
- Fixed: download profiles could be created/listed/deleted but never
  applied — `--profile` on `download`/`audio` was documented in the README
  before it existed. Added `profile update`/`profile export` (the spec
  calls for create/update/export/delete); precedence is CLI flag >
  profile > config file default.
- Fixed: `general.default_format` was defined but never read —
  `merge_output_format` was hardcoded to `mp4` in every video download
  path even though the `archive` built-in profile specifies `mkv`.
  `download`/`playlist`/`clip` now take `--format mp4|mkv|webm|mov|avi`.
  `profile create`/`update --format` sets the same field.
  `history`/duplicate-detection records now use the actual container.
- Fixed (test hygiene): once logging was wired into the root CLI callback,
  every `CliRunner`-driven CLI test started writing real log files into
  `~/Library/Logs/ytdl/` outside the project. `tests/conftest.py` adds an
  autouse fixture redirecting `LOG_DIR` to a per-test tmp directory.
- 16 new tests (176 total): `test_logging_setup.py` (new), profile
  update/export in `test_profiles.py`, and CLI-level `--profile`/`--format`
  precedence and validation tests in `test_cli.py`.
