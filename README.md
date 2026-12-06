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

# Playlist (parallel, bounded workers)
ytdl playlist "URL" --items "1-5,8" --workers 4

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

ytdl stats

# Config and profiles
ytdl config show / set quality 1080p / reset
ytdl profile list / create mobile
ytdl download "URL" --profile mobile

# Maintenance
ytdl doctor
ytdl update --check

ytdl --version
```

Short, hidden aliases exist for the commands above you'll type most:
`dl`, `pl`, `au`, `ba`, `se`, `doc`, `q` (queue), `h` (history).

Run `ytdl` with no arguments in an interactive terminal to get a
Questionary-driven menu instead of the raw CLI.

### Automation / scripting

- `--json` (global flag, before the subcommand): `info`, `formats` (table
  only today), `stats`, `search`, `history list`, `history search`,
  `queue list`, and `batch`'s final summary emit one JSON document to
  stdout; all progress/confirmation/error text moves to stderr.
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
ultra, maximum, music, podcast, storage-saver, study, archive. Create your
own with `ytdl profile create <name>`.

## Testing

```bash
make check   # ruff + mypy --strict + pytest
make cov     # pytest with coverage report
```

118 tests, all passing; `ruff check` and `mypy --strict` both clean across
59 source files.

Coverage is uneven by design, not oversight: `core/`, `services/`,
`database/`, `config/`, `utils/`, and `models.py` — the actual logic — sit
at 85-100%. The 20+ CLI command modules under `cli/commands/` are thin I/O
wrappers (parse args, call the already-tested core/service layer, print a
Rich table); each is tested for its argument-validation paths (invalid URL,
bad timestamp, unsupported format, bad `--limit-rate`) via
`typer.testing.CliRunner`, but their happy paths are only verified by the
live smoke tests described below, not by the automated suite, because
covering them would mean mocking yt-dlp's network layer call-by-call for
every command with little additional bug-catching power over the core-layer
tests. `cli/interactive.py` (the Questionary menu) and `ui/progress.py`
(Rich live progress bars) are 0% and 22% respectively — both are terminal
I/O that pytest doesn't exercise meaningfully; they were verified manually.

Every phase of this project was additionally verified live, against a real
YouTube video and a real local SQLite DB, not just mocks — this is how the
five real bugs below were actually found:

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

## Known limitations

- Windows and Linux are supported in code and CI (GitHub Actions matrix) but
  were not manually verified on real Windows/Linux hardware from this
  development environment (macOS ARM) — only macOS was live-tested.
- No Homebrew formula, standalone single-file executable, or PyPI release
  yet; `pyproject.toml`'s `[project.scripts]` entry point is the only
  distribution mechanism in place.
- `ytdl update` only detects install method and recommends the upgrade
  command (by design — it never executes anything); it does not check PyPI
  for whether a newer version actually exists.
- SponsorBlock integration, M3U/M3U8 export, livestream recording, audio
  normalization, and chapter-splitting (all mentioned as stretch goals in
  the spec) are not implemented.
- `ytdl formats` has no `--json` output yet (every other listing command
  does).
- CLI happy-path test coverage is light; see **Testing** above.
