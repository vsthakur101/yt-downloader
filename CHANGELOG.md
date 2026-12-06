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
