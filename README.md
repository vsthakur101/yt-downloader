# ytdl

A production-grade YouTube downloader CLI: Typer for the command surface, Rich
for terminal UI, Questionary for interactive menus, Pydantic v2 for config
validation, SQLite (WAL, thread-local connections) for the queue/history
store, and yt-dlp's Python API — isolated behind a single adapter — for
extraction and download.

`ytdl` only downloads what yt-dlp can already reach under your own YouTube
session/region; it does not bypass DRM, age gates, or access restrictions,
and never auto-reads browser cookies, phones home, or executes remote update
scripts.

## Architecture

```
┌─────────────┐   ┌──────────────────┐   ┌───────────────────────┐
│  cli/app.py │──▶│ cli/commands/*.py │──▶│  core/downloader.py   │
│  (Typer)    │   │  (thin, I/O only) │   │  (orchestration)      │
└─────────────┘   └──────────────────┘   └───────────┬───────────┘
                                                       ▼
                                          ┌─────────────────────────┐
                                          │ adapters/ytdlp_adapter.py│
                                          │ sole yt_dlp import point │
                                          └─────────────────────────┘

┌───────────────────┐   ┌─────────────────────┐   ┌──────────────────┐
│ services/*_service │──▶│ database/connection  │──▶│  SQLite (WAL)    │
│ (thread-local conn) │   │ + repositories/*     │   │  queue + history │
└───────────────────┘   └─────────────────────┘   └──────────────────┘
```

Every layer above `adapters/ytdlp_adapter.py` is yt-dlp-agnostic: no other
module imports `yt_dlp` directly, so the extraction/download backend can be
swapped or mocked without touching CLI or service code. `QueueService` and
`HistoryService` take a `db_path`, not a connection, and open a fresh
thread-local `sqlite3.Connection` per call — `sqlite3.Connection` objects
cannot cross thread boundaries, and both services run jobs through a
`ThreadPoolExecutor`.

### Project layout

```
src/ytdl/
  adapters/ytdlp_adapter.py   # the only module that imports yt_dlp
  core/
    downloader.py             # Downloader: video/audio/playlist/clip/subtitles/thumbnail orchestration
    format_selector.py        # yt-dlp format-selector strings (bv*+ba/b, height caps)
    discovery.py               # search_videos, list_channel_videos
    diagnostics.py             # `doctor` checks (ffmpeg/ffprobe/deno)
    update_check.py            # install-method detection for `update`
    playlist_manager.py        # "1-5,8,12" item-spec parsing
    url_utils.py
  config/
    models.py                  # Pydantic AppConfig (extra="forbid")
    loader.py                  # TOML load/save, YTDL_* env overrides
    profiles.py                # built-in + user-defined download profiles
  database/
    connection.py               # WAL mode, thread-local connections
    migrations.py
    repositories/               # QueueRepository, HistoryRepository
  services/
    queue_service.py            # bounded-concurrency queue runner
    history_service.py
    batch_service.py            # TXT/CSV/JSON URL-list loading
  cli/
    app.py                       # Typer app, command registration, aliases, --json
    output.py                    # global JSON-output-mode flag
    interactive.py                # questionary-driven menu (no args, TTY)
    commands/                     # one thin module per command
  models.py                       # VideoInfo, DownloadResult, QueueJob, HistoryRecord, ...
  utils/
    sanitize.py                   # filesystem-safe filenames (path traversal, reserved names)
    time_spec.py                  # "HH:MM:SS"/"MM:SS"/seconds parsing for `clip`
    vtt.py                        # WebVTT -> transcript text
    network_opts.py               # --proxy / --limit-rate -> yt-dlp opts
tests/unit/                        # pytest, one file per module above
```

## Install

```bash
# From source (recommended during development)
git clone <repo-url> && cd yt-downloader
uv sync
uv run ytdl --help

# As a standalone tool, once published
uv tool install ytdl
pipx install ytdl
pip install ytdl
```

`ytdl update --check` detects which of the above installed it and prints the
exact upgrade command — it never downloads or runs an update script itself.

### System dependencies

- **FFmpeg + FFprobe** (required): audio extraction, clipping, thumbnail
  conversion, format merging.
  - macOS: `brew install ffmpeg`
  - Debian/Ubuntu: `apt install ffmpeg`
  - Windows: `choco install ffmpeg` or https://ffmpeg.org/download.html
- **Deno** (optional): some YouTube signature challenges need a JS runtime.
  https://deno.com
- Run `ytdl doctor` to check what's installed and what's missing.

### Shell completions

Typer/Click generate these for you — no extra setup:

```bash
ytdl --install-completion   # bash/zsh/fish/PowerShell, auto-detected
ytdl --show-completion      # print instead of install
```

## Usage

```bash
# Single video
ytdl download "URL" --quality 1080p
ytdl download "URL1" "URL2" --dry-run
ytdl download "URL" --force   # re-download even if this quality/format is already in history
ytdl download "URL" --format mkv   # output container: mp4|mkv|webm|mov|avi

# Playlist (parallel, bounded workers)
ytdl playlist "URL" --items "1-5,8" --workers 4 --format mkv

# Audio only (single video or playlist)
ytdl audio "URL" --format mp3 --bitrate 320k
ytdl audio "URL" --playlist --items "1-10"

# Metadata, formats, subtitles, transcript, thumbnail, clip
ytdl info "URL" --save-json meta.json
ytdl formats "URL"
ytdl subtitles "URL" --lang en,es
ytdl transcript "URL"
ytdl thumbnail "URL" --format png
ytdl clip "URL" --start 00:01:30 --end 00:05:00 --frame-accurate

# Discovery
ytdl search "query" --download "1,3"
ytdl channel "URL" --shorts --limit 20

# Bandwidth control (any download-ish command)
ytdl download "URL" --proxy socks5://127.0.0.1:1080 --limit-rate 5M

# Batch, from a TXT/CSV/JSON file of URLs
ytdl batch urls.txt --retry-file failed.txt

# Persistent queue
ytdl queue add "URL"
ytdl queue start --workers 3
ytdl queue pause JOB_ID / resume / cancel / retry

# History
ytdl history list
ytdl history search "python"
ytdl history export --format csv -o history.csv
ytdl history retry-failed
ytdl history missing             # completed downloads whose file is gone
ytdl history backup backup.db
ytdl history restore backup.db --confirm

ytdl stats

# Config and profiles
ytdl config show / set quality 1080p / reset
ytdl profile list / create mobile / update mobile --quality 720p / export mobile -o mobile.json
ytdl download "URL" --profile mobile   # CLI flags still win over the profile's own values
ytdl audio "URL" --profile podcast

# Maintenance
ytdl doctor                 # add --network to also check youtube.com reachability
ytdl update --check
ytdl clean --output ~/Downloads/YouTube          # preview yt-dlp's leftover .part/.ytdl/.temp files
ytdl clean --output ~/Downloads/YouTube --confirm  # actually delete them

ytdl --version
```

Short, hidden aliases exist for the commands above you'll type most:
`dl`, `pl`, `au`, `ba`, `se`, `doc`, `q` (queue), `h` (history).

Run `uv run ytdl` from the project directory, or `ytdl` if installed, to open
the guided download menu. Use the arrow keys and Enter to choose a single
video, a playlist, or audio extraction (including MP3). Paste the YouTube URL
when prompted. The menu checks available video formats and resolutions and
starts the download after you choose. For playlists with mixed resolutions,
a quality marked “Up to” lets each video use the best resolution at or below
that choice. Press Ctrl+C at a download prompt to return to the menu.

The same menu includes captions, clips, thumbnails, search, batch downloads,
playlist sync, the queue, history, profiles, settings, and maintenance. Pick a
task, enter the required inputs, then select **Run**. You can change optional
settings first or open **Show command help** for the full flag reference. To
download part of a playlist, choose **Batch, sync and advanced downloads**,
then **Download a playlist with advanced options** and set **Items** (for
example, `1-5,8`).

### Automation / scripting

- `--json` (global flag, before the subcommand): `info`, `formats` (table
  only today), `stats`, `search`, `history list`, `history search`,
  `history missing`, `queue list`, and `batch`'s final summary emit one
  JSON document to stdout; all progress/confirmation/error text moves to
  stderr.
- Exit codes are stable and documented in `src/ytdl/exit_codes.py`:
  `0` success, `2` partial success, `3` invalid input, `4` missing
  dependency, `5` download failed, `130` interrupted.
- `YTDL_OUTPUT_DIRECTORY`, `YTDL_DEFAULT_QUALITY`, `YTDL_WORKERS`,
  `YTDL_RETRIES`, `YTDL_AUDIO_FORMAT`, `YTDL_AUDIO_BITRATE` override config
  file values, for cron/CI use without a config file.
- Piped/non-interactive stdin: `ytdl` detects a non-TTY and prints `--help`
  instead of opening the interactive menu, so it's safe in scripts.

```bash
ytdl --json info "URL" | jq .title
ytdl --json history list | jq '.[] | select(.status=="failed")'
```

## Configuration

TOML config at the OS-appropriate location from `platformdirs`
(`~/.config/ytdl/config.toml` on Linux, `~/Library/Application
Support/ytdl/config.toml` on macOS). `ytdl config show` prints the resolved
path and values; the schema (`src/ytdl/config/models.py`) uses
`extra="forbid"`, so a typo in a hand-edited file or `config set` fails
loudly instead of being silently ignored.

Built-in download profiles (`ytdl profile list`): mobile, standard, hd,
ultra, maximum, music, podcast, storage-saver, study, archive. Create,
update, export (as JSON) or delete your own with `ytdl profile
create/update/export/delete <name>`. Precedence when a profile is applied
via `--profile`: explicit CLI flags > the profile's settings > the config
file's defaults.

`[logging]` controls a structured log written to the OS-appropriate log
directory (`~/Library/Logs/ytdl/ytdl.log` on macOS): `level` (Python
logging level name) and `save_to_file` (false disables file logging
entirely). Sensitive query-string parameters (`token`, `key`, `signature`,
`password`, etc.) are redacted from any URL before it's logged.

## Development setup

```bash
git clone <repo-url> && cd yt-downloader
uv sync --all-extras   # installs the dev dependency group too
make check              # ruff + mypy --strict + pytest, same as CI
```

`src/ytdl/adapters/ytdlp_adapter.py` is the only file allowed to `import
yt_dlp`; everything else goes through `Downloader`. Follow that boundary for
new features — it's what keeps the CLI/service layers mockable in tests.
Config is loaded once per process via `load_config()`; see
`src/ytdl/config/models.py` for the schema (`extra="forbid"`, so a new field
needs a default, not just a read site).

## Testing

```bash
make check   # ruff + mypy --strict + pytest
make cov     # pytest with coverage report
make build   # uv build — sdist + wheel, also run in CI
make audit   # pip-audit against the resolved dependency set
```

176 tests, all passing; `ruff check` and `mypy --strict` both clean across
61 source files. Overall line coverage is 75%, deliberately uneven:
`core/`, `services/`, `database/`, `config/`, `utils/`, and `models.py` —
the actual logic — sit at 85-100% (`adapters/ytdlp_adapter.py` 90%,
`database/connection.py` 100%, `services/history_service.py` 98%,
`ui/progress.py` 98%). The 20+ CLI command modules under `cli/commands/`
are thin I/O wrappers (parse args, call the already-tested core/service
layer, print a Rich table); each is tested for its argument-validation
paths (invalid URL, bad timestamp, unsupported format, bad `--limit-rate`,
duplicate-skip/`--force`) and its `--json` output shape via
`typer.testing.CliRunner`, but their yt-dlp-dependent happy paths are
verified by the live smoke tests described below, not the automated suite —
mocking yt-dlp's network layer call-by-call for every command would add
little bug-catching power over the core-layer tests that already cover the
same logic. `cli/interactive.py` (the Questionary menu) is 0%: it's
terminal I/O that pytest doesn't exercise meaningfully, and was verified
manually instead.

CI (`.github/workflows/ci.yml`) runs lint/typecheck/test/build on an
ubuntu/macos/windows matrix, plus a separate `security-audit` job
(`pip-audit` against the resolved dependency set, matching `make audit`).

Every phase of this project was additionally verified live, against a real
YouTube video and a real local SQLite DB, not just mocks — this is how
these real bugs were actually found and fixed:

- yt-dlp's own console progress bar leaking through the Rich progress bar
  (`noprogress` wasn't set).
- `sqlite3.ProgrammingError` across `ThreadPoolExecutor` workers sharing one
  `sqlite3.Connection`.
- Glob pattern matching failing on video IDs containing `[`/`]` (glob
  metacharacters) — fixed with `glob.escape()`.
- `"worst"`/`"best"` format selectors failing outright on videos with no
  pre-merged stream — fixed with `"bv*+ba/b"`.
- Thumbnail conversion silently no-opping under `skip_download=True`, because
  yt-dlp only runs `before_dl`-stage postprocessors in that mode.
- `config.download.retries` and `config.download.bandwidth_limit` were
  defined but never read by the adapter — retries were hardcoded to 5 and
  bandwidth limiting didn't exist until both were wired through.
- `HistoryService.is_duplicate()` existed but nothing called it: re-running
  `download`/`audio` on an already-downloaded video silently re-downloaded
  it. Now skipped by default (`--force` to override), per
  `config.download.skip_existing`.
- `PlaylistProgress`'s Live display left the cursor mid-line on exit,
  running its last footer line into the next `console.print` — fixed with
  a trailing blank line in the footer.
- `general.default_format` and `[logging]` were both defined in the config
  schema but never read anywhere — output container was hardcoded to mp4
  everywhere, and no log file was ever written despite the config section
  existing. Both are now wired through.
- Download profiles could be created, listed and deleted, but nothing ever
  applied one: `--profile` on `download`/`audio` was documented in this
  README before it existed. Fixed, along with the missing `profile
  update`/`profile export` subcommands.
- A `CliRunner`-driven test now runs the full app, including the root
  callback that configures logging — without `tests/conftest.py`
  redirecting `LOG_DIR` per test, every `pytest` run was silently writing
  log files into the real `~/Library/Logs/ytdl/` outside the project.

## Security considerations

- Never bypasses DRM, age gates, or region/access restrictions — it only
  reaches what yt-dlp and your own YouTube session already can.
- No automatic cookie reading from your browser, no telemetry, no account
  requirement.
- No `shell=True`, `os.system`, or `eval`/`exec` anywhere (checked by a
  manual grep pass each phase; worth re-checking after any change that
  shells out).
- `ytdl update` never downloads or executes a script — it only detects the
  install method and prints the command for *you* to run.
- `clean` only ever deletes files with yt-dlp's own temp extensions
  (`.part`/`.ytdl`/`.temp`) under the directory you point it at, and
  previews by default; `history restore` previews by default and requires
  `--confirm` to overwrite the live database.
- Dependencies are scanned for known CVEs in CI (`security-audit` job /
  `make audit`).

## Contributing

- Match the existing style: strict typing (no bare `Any` without reason),
  `ruff` clean, early returns over nesting, no comments beyond a one-line
  "why" for genuinely non-obvious logic.
- Keep the adapter boundary: new yt-dlp options/calls go in
  `ytdlp_adapter.py`, not in `core/downloader.py` or a CLI command.
- Add a test for any new branch in `core/`, `services/`, or `utils/`; CLI
  commands only need their argument-validation paths covered (see
  **Testing**).
- Run `make check` before opening a PR; it's exactly what CI runs (plus
  `make build`/`make audit`, which are cheap to run locally too).
- If you touch config (`config/models.py`), remember `extra="forbid"`: a
  new field needs a default so existing config files keep loading.

## Known limitations

- Windows and Linux are supported in code and CI (GitHub Actions matrix) but
  were not manually verified on real Windows/Linux hardware from this
  development environment (macOS ARM) — only macOS was live-tested.
- No Homebrew formula or PyPI release yet; `make build` produces a
  sdist/wheel locally and in CI, but nothing publishes it.
- `ytdl update` only detects install method and recommends the upgrade
  command (by design — it never executes anything); it does not check PyPI
  for whether a newer version actually exists.
- SponsorBlock integration, M3U/M3U8 export, livestream recording, audio
  normalization, and chapter-splitting/extraction (all mentioned as stretch
  goals in the spec) are not implemented.
- `ytdl formats` has no `--json` output yet (every other listing command
  does).
- Configurable filename templates (spec section 7.1) aren't implemented —
  output paths (`Videos/%(title)s [%(id)s].%(ext)s` etc.) are fixed, not
  user-configurable.
- Disk-space checking happens on the first downloaded byte, not strictly
  before the connection opens (see `_with_disk_space_check` in
  `ytdlp_adapter.py`) — it needs `total_bytes` from yt-dlp's first progress
  callback, which arrives a moment after the request starts, and aborts
  immediately once it does.
- `--network` must be passed explicitly for `doctor` to check YouTube
  reachability; it's opt-in so a normal `doctor` run never blocks on the
  network.
- CLI happy-path test coverage is light outside argument validation and
  `--json` shape checks; see **Testing** above.
- "Export batch metadata as CSV" (spec section 6) isn't implemented for
  actual video metadata — `history export --format csv` exports download
  *history* rows (title/status/path), not full per-video metadata
  (description, tags, codecs, chapters, etc.); `info --save-json` only
  covers one video at a time.
- `profile update`/`profile create` cover `quality`, `format`,
  `audio_format`, and `bitrate`; a profile's `subtitles` field (used by the
  `study`/`archive` built-ins) can only be set by hand-editing the config
  file's `[profiles.<name>]` table — `download`/`audio` don't read it
  either, since subtitle embedding isn't exposed as a profile setting.
