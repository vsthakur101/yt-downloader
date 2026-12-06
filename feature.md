# Build a Production-Grade YouTube Downloader CLI

## 1. Role and objective

Act as a senior software architect, Python engineer, CLI application developer and DevOps engineer.

Design and implement a production-ready, cross-platform YouTube downloader CLI named `ytdl`.

The application must be fast, lightweight, secure, modular, maintainable, extensible and user-friendly.

Do not create a basic wrapper script. Build a complete, professional command-line application with interactive and non-interactive modes, persistent storage, intelligent download management and comprehensive error handling.

Only download content where downloading is authorized. Do not bypass DRM or access restrictions.

## 2. Technology stack

- Python 3.12+
- yt-dlp Python API
- yt-dlp-ejs
- Deno or another supported JavaScript runtime
- FFmpeg and FFprobe
- Typer for CLI development
- Rich for terminal UI
- Questionary for interactive menus
- Pydantic for configuration validation
- SQLite for persistent storage
- Platformdirs for OS-specific application directories
- Pytest for testing
- Ruff for linting and formatting
- Mypy for static type checking
- uv for dependency management
- GitHub Actions for CI/CD

Support:

- macOS Apple Silicon
- macOS Intel
- Ubuntu and other Linux distributions
- Windows 10 and 11

## 3. Core download features

### 3.1 Single video download

- Download individual YouTube videos.
- Support standard YouTube URLs.
- Support shortened youtu.be URLs.
- Support YouTube Shorts.
- Support authorized YouTube Music content.
- Accept multiple video URLs.
- Automatically validate and normalize URLs.
- Detect whether a URL represents a video or playlist.
- Display video information before downloading.

### 3.2 Playlist download

- Download entire playlists.
- Download selected videos from playlists.
- Download specific playlist ranges.
- Support non-consecutive video selection.
- Display playlist title, duration and total video count.
- Preserve original playlist ordering.
- Add numerical prefixes to filenames.
- Create dedicated folders for playlists.
- Skip previously downloaded items.
- Resume interrupted playlist downloads.
- Skip unavailable videos without terminating the entire operation.
- Synchronize playlists by downloading newly added videos.
- Export playlist manifests.

### 3.3 Video quality selection

Support the following resolutions when available:

- 144p
- 240p
- 360p
- 480p
- 720p HD
- 1080p Full HD
- 1440p QHD
- 2160p 4K
- 4320p 8K
- Best available quality
- Lowest available quality
- Custom format ID

Additional requirements:

- Support 30 FPS and 60 FPS.
- Support HDR and SDR.
- Display available resolutions dynamically.
- Display available codecs.
- Display estimated file sizes.
- Allow selecting a maximum resolution.
- Automatically merge separate video and audio streams.
- Never upscale videos unnecessarily.
- Offer configurable fallback behavior when requested quality is unavailable.
- Clearly communicate the actual downloaded resolution.

### 3.4 Video format support

Support:

- MP4
- MKV
- WebM
- MOV
- AVI

Support codec preferences:

- H.264
- H.265/HEVC
- AV1
- VP9

Prefer downloading compatible native streams without transcoding. Use FFmpeg for remuxing and conversion only when necessary.

Never mislabel a file extension or silently perform expensive transcoding.

### 3.5 Audio extraction

Allow users to extract audio without unnecessarily downloading the video stream.

Supported audio formats:

- MP3
- AAC
- M4A
- WAV
- FLAC
- OPUS
- OGG

MP3 bitrate options:

- 64 kbps
- 96 kbps
- 128 kbps
- 160 kbps
- 192 kbps
- 256 kbps
- 320 kbps
- Best available source

Additional features:

- Preserve audio metadata.
- Embed album artwork.
- Embed title, artist and album information when available.
- Support playlist-to-audio conversion.
- Support audio normalization as an optional feature.
- Preserve the original audio stream when compatible.
- Support chapter-based audio splitting.

Do not claim that converting a compressed audio stream to FLAC or 320 kbps MP3 improves its original quality.

## 4. Advanced download capabilities

### 4.1 Batch downloading

- Download multiple URLs from command-line arguments.
- Import URLs from TXT, CSV and JSON files.
- Remove duplicate URLs automatically.
- Validate batch entries before downloading.
- Display batch progress.
- Export failed downloads for retrying.

### 4.2 Channel downloading

- Download authorized videos from an entire channel.
- Download channel uploads.
- Download only Shorts.
- Download a specified number of recent videos.
- Filter videos by publication date.
- Filter videos by duration.
- Filter videos by title or keywords.
- Exclude videos using regular expressions.
- Synchronize channel downloads incrementally.

### 4.3 Search and download

- Search YouTube by keyword.
- Configure the maximum number of search results.
- Display search results in a terminal table.
- Display title, channel, duration and publication date.
- Allow selecting one or multiple results.
- Preview available formats before downloading.

### 4.4 Parallel downloading

- Support concurrent video downloads.
- Support concurrent fragment downloads.
- Allow configuring worker counts.
- Default to conservative concurrency.
- Implement bounded worker pools.
- Avoid excessive CPU and RAM consumption.
- Implement an optional global bandwidth limit.
- Prevent duplicate concurrent jobs.

### 4.5 Resume and retry

- Resume partially downloaded files.
- Preserve valid temporary download files.
- Retry transient network failures.
- Implement exponential backoff.
- Respect server rate limits.
- Allow configurable retry counts.
- Recover unfinished jobs after application restart.
- Support graceful cancellation using Ctrl+C.
- Allow interrupted jobs to be resumed later.
- Distinguish retryable and permanent failures.

### 4.6 Download queue

Implement a persistent download queue using SQLite.

Job statuses:

- Pending
- Queued
- Downloading
- Paused
- Processing
- Completed
- Failed
- Cancelled
- Skipped

Support adding, removing, prioritizing, cancelling and retrying jobs.

Implement pause through cooperative interruption and resumable downloads. Do not falsely report that a job has been paused while its underlying process is still downloading.

### 4.7 Download speed management

- Configurable bandwidth limits.
- Configurable fragment concurrency.
- Configurable connection timeouts.
- Configurable retry intervals.
- Optional user-configured proxy support for permitted networking purposes.
- Network failure recovery.
- Respect platform access restrictions.

### 4.8 Video and audio clipping

- Download or extract specific time ranges.
- Support start and end timestamps.
- Split content by chapters.
- Extract individual chapters.
- Convert local authorized media files into audio clips.
- Support fast approximate cuts and optional frame-accurate cuts.
- Clearly communicate when full source downloading or transcoding is necessary.

### 4.9 Livestream support

- Download supported, authorized livestreams.
- Record from the current live position.
- Record from the beginning where supported.
- Configure maximum recording duration.
- Gracefully finalize media when recording stops.
- Resume recordings where technically possible.
- Support completed livestream archives.

## 5. Subtitle and transcript management

- Download available subtitles.
- Download automatically generated captions.
- Display available subtitle languages.
- Select multiple languages.
- Prefer manually created subtitles when available.
- Export subtitles as SRT, VTT, ASS or plain text where conversion is supported.
- Embed subtitles into compatible video containers.
- Support subtitle-only downloads.
- Extract transcripts without downloading the video.
- Support transcripts with or without timestamps.
- Preserve original Unicode characters.

## 6. Metadata and thumbnail management

Extract and optionally save:

- Video ID
- Title
- Description
- Channel name
- Channel ID
- Publication date
- Duration
- View count
- Categories
- Tags
- Source URL
- Resolution
- Frame rate
- Video codec
- Audio codec
- Chapters
- Thumbnail URL

Additional requirements:

- Export metadata as JSON.
- Export batch metadata as CSV.
- Download thumbnails independently.
- Convert thumbnails to JPG, PNG or WebP.
- Embed thumbnails and metadata where supported.
- Preserve chapters.
- Optionally save descriptions as TXT files.
- Support M3U playlist exports.
- Support optional SponsorBlock chapter marking for authorized media.

## 7. File management

### 7.1 Custom naming

Support configurable filename templates using fields such as:

- Video title
- Video ID
- Channel
- Playlist name
- Playlist index
- Publication date
- Resolution
- File extension

Default single-video structure:

`Downloads/YouTube/Videos/Title [VideoID].mp4`

Default playlist structure:

`Downloads/YouTube/Playlists/PlaylistName/001 - VideoTitle.mp4`

Default audio structure:

`Downloads/YouTube/Audio/Title [VideoID].mp3`

### 7.2 File protection

- Sanitize filenames.
- Support Unicode filenames.
- Handle Windows-reserved filenames.
- Prevent path traversal.
- Handle excessively long filenames.
- Prevent accidental overwriting.
- Implement configurable collision policies.
- Verify available disk space before downloading when size information is available.
- Use atomic finalization where possible.
- Clean temporary files after successful downloads.
- Preserve resumable files after interruptions.
- Provide a safe temporary-file cleanup command with dry-run support.
- Never delete unrelated user files.

## 8. Download history and database

Use SQLite with schema migrations and appropriate indexes.

Store:

- Job ID
- Video ID
- Playlist ID
- Source URL
- Title
- Selected quality
- Actual quality
- Output format
- Output path
- File size
- Download status
- Created timestamp
- Completion timestamp
- Retry count
- Error information

Implement:

- Searchable download history.
- Filtering by status, date and format.
- Retry failed downloads.
- Export history as CSV or JSON.
- Duplicate detection based on video ID and download profile.
- Download archive management.
- Missing-file detection.
- Aggregate download statistics.
- Database backup and restoration.

A previously downloaded 720p video must not prevent the same user from downloading its 1080p or MP3 version.

Use SQLite WAL mode where appropriate and implement thread-safe database access.

## 9. Interactive terminal experience

Running `ytdl` without arguments in an interactive terminal should open a polished menu:

```text
╭─────────────────────────────────────────╮
│               YTDL CLI                  │
│       YouTube Download Manager          │
╰─────────────────────────────────────────╯

  1. Download single video
  2. Download playlist
  3. Extract audio
  4. Batch download
  5. Download channel
  6. Search YouTube
  7. Download subtitles
  8. Download thumbnails
  9. Download queue
 10. Download history
 11. Statistics
 12. Settings
 13. System diagnostics
  0. Exit
```

Interactive requirements:

- Arrow-key navigation.
- Searchable selection menus.
- Multiple-item selection.
- Confirmation dialogs.
- Responsive terminal layouts.
- Colored status indicators.
- Unicode and ASCII fallback modes.
- Light and dark terminal compatibility.
- Accessible no-color mode.
- Keyboard interrupt handling.

Do not launch interactive menus in non-interactive environments.

## 10. Real-time progress dashboard

Implement a Rich-powered terminal dashboard.

Example:

```text
Playlist: Python Masterclass

Total: 25 | Completed: 12 | Active: 3 | Failed: 0

01 Introduction       ████████████████ 100%
02 Python Basics      ███████████░░░░░  72%
03 Data Structures    ██████░░░░░░░░░░  38%
04 Functions          ████░░░░░░░░░░░░  25%

Speed:       12.4 MB/s
Downloaded:  2.8 GB
Remaining:   1.6 GB (estimated)
ETA:         02m 14s
```

Display:

- Current video title
- Download progress
- Download speed
- Downloaded bytes
- Estimated total size
- Estimated completion time
- Active downloads
- Remaining downloads
- Failed downloads
- Merging and conversion status

Do not invent progress percentages, file sizes or completion estimates when the underlying information is unavailable.

## 11. CLI command interface

Implement the following public commands. These are the application's commands, not necessarily native yt-dlp commands.

```bash
# Interactive mode
ytdl

# Single video
ytdl download "VIDEO_URL"

# Specific quality
ytdl download "VIDEO_URL" --quality 1080p

# 4K video
ytdl download "VIDEO_URL" --quality 2160p

# Best available quality
ytdl download "VIDEO_URL" --quality best

# Specific format
ytdl download "VIDEO_URL" --format mp4

# Multiple videos
ytdl download "URL1" "URL2" "URL3"

# List available formats
ytdl formats "VIDEO_URL"

# Display video information
ytdl info "VIDEO_URL"

# Playlist
ytdl playlist "PLAYLIST_URL"

# Playlist with selected quality
ytdl playlist "PLAYLIST_URL" --quality 720p

# Selected playlist items
ytdl playlist "PLAYLIST_URL" --items "1-5,8,12"

# Parallel playlist downloads
ytdl playlist "PLAYLIST_URL" --workers 3

# MP3 extraction
ytdl audio "VIDEO_URL" --format mp3

# MP3 bitrate
ytdl audio "VIDEO_URL" --bitrate 320k

# Playlist to MP3
ytdl audio "PLAYLIST_URL" --playlist --bitrate 192k

# Batch download
ytdl batch urls.txt --quality 1080p

# Channel download
ytdl channel "CHANNEL_URL" --limit 10

# Search
ytdl search "Python tutorial" --limit 10

# Subtitles
ytdl subtitles "VIDEO_URL" --lang en,hi --format srt

# Transcript
ytdl transcript "VIDEO_URL" --lang en

# Thumbnail
ytdl thumbnail "VIDEO_URL" --format png

# Clip
ytdl clip "VIDEO_URL" --start 00:01:30 --end 00:05:00

# Synchronize playlist
ytdl sync "PLAYLIST_URL"

# Custom output directory
ytdl download "VIDEO_URL" --output ~/Downloads

# Bandwidth limit
ytdl download "VIDEO_URL" --limit-rate 5M

# Download preview
ytdl download "VIDEO_URL" --dry-run

# Download queue
ytdl queue list
ytdl queue add "VIDEO_URL"
ytdl queue start
ytdl queue pause JOB_ID
ytdl queue resume JOB_ID
ytdl queue cancel JOB_ID
ytdl queue retry JOB_ID

# History
ytdl history list
ytdl history search "Python"
ytdl history export --format csv
ytdl history retry-failed

# Statistics
ytdl stats

# Configuration
ytdl config show
ytdl config set quality 1080p
ytdl config reset

# Download profiles
ytdl profile list
ytdl profile create mobile
ytdl download "VIDEO_URL" --profile mobile

# Maintenance
ytdl clean --dry-run
ytdl clean --confirm
ytdl doctor
ytdl update --check

# Application information
ytdl --version
ytdl --help
```

Provide short aliases for frequently used commands.

## 12. Download profiles

Implement reusable, user-configurable presets.

Built-in presets:

| Profile | Configuration |
|---|---|
| mobile | 480p, MP4 |
| standard | 720p, MP4 |
| hd | 1080p, MP4 |
| ultra | 2160p, compatible container |
| maximum | Best available quality |
| music | MP3, 320 kbps target |
| podcast | MP3, 128 kbps target |
| storage-saver | 360p, efficient codec |
| study | 720p, subtitles and metadata |
| archive | Best native streams, metadata and subtitles |

Allow users to create, update, export and delete their own profiles.

## 13. Configuration management

Use a TOML configuration file stored in an OS-appropriate application configuration directory.

Example configuration:

```toml
[general]
output_directory = "~/Downloads/YouTube"
default_quality = "1080p"
default_format = "mp4"
interactive = true

[download]
workers = 3
fragment_workers = 4
retries = 5
resume = true
skip_existing = true
bandwidth_limit = ""

[audio]
format = "mp3"
bitrate = "320k"
embed_thumbnail = true

[subtitles]
enabled = false
languages = ["en", "hi"]
format = "srt"
embed = false

[metadata]
enabled = true
save_json = false
embed_chapters = true

[logging]
level = "INFO"
save_to_file = true

[privacy]
telemetry = false
```

Configuration precedence:

1. Explicit CLI arguments
2. Selected profile
3. Environment variables
4. Configuration file
5. Application defaults

Validate configuration values and reject unknown or invalid settings with helpful error messages.

## 14. Software architecture

Follow clean architecture principles and separation of concerns.

Suggested project structure:

```text
ytdl/
├── pyproject.toml
├── uv.lock
├── README.md
├── LICENSE
├── CHANGELOG.md
├── Makefile
├── .gitignore
├── .github/
│   └── workflows/
├── docs/
├── src/
│   └── ytdl/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli/
│       │   ├── app.py
│       │   └── commands/
│       ├── core/
│       │   ├── downloader.py
│       │   ├── extractor.py
│       │   ├── format_selector.py
│       │   ├── audio_processor.py
│       │   └── playlist_manager.py
│       ├── services/
│       │   ├── queue_service.py
│       │   ├── history_service.py
│       │   ├── metadata_service.py
│       │   ├── subtitle_service.py
│       │   ├── search_service.py
│       │   └── sync_service.py
│       ├── adapters/
│       │   ├── ytdlp_adapter.py
│       │   └── ffmpeg_adapter.py
│       ├── database/
│       │   ├── connection.py
│       │   ├── migrations/
│       │   └── repositories/
│       ├── models/
│       ├── config/
│       ├── ui/
│       │   ├── menus.py
│       │   ├── progress.py
│       │   └── tables.py
│       ├── utils/
│       └── exceptions/
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

Architectural requirements:

- Dependency injection.
- Type annotations.
- Interface-based adapters.
- Single responsibility principle.
- Explicit domain models.
- Centralized exception handling.
- Structured logging.
- Testable business logic.
- No global mutable application state.
- Separate UI from download operations.
- Isolate third-party dependencies behind adapters.
- Use documented yt-dlp APIs and progress hooks.
- Avoid parsing human-readable yt-dlp terminal output.
- Avoid unnecessary abstraction and overengineering.

## 15. Security and privacy

- Do not collect telemetry.
- Do not upload download history to external services.
- Do not require a user account.
- Validate URLs and supported domains.
- Prevent command injection.
- Never use shell=True with user-provided inputs.
- Prevent unsafe file operations.
- Redact credentials and sensitive URL parameters from logs.
- Never automatically read browser cookies.
- Do not bypass DRM, paywalls or access restrictions.
- Use trusted dependency sources.
- Use dependency lockfiles.
- Provide optional dependency vulnerability scanning.
- Never execute arbitrary remote update scripts.
- Document platform terms and copyright responsibilities.

## 16. Performance requirements

- Minimize application startup time.
- Minimize memory consumption.
- Avoid loading entire media files into RAM.
- Stream media directly to disk.
- Avoid loading extremely large playlists into memory unnecessarily.
- Implement lazy metadata retrieval.
- Use bounded concurrency.
- Avoid busy-waiting.
- Prefer stream copying over transcoding.
- Use optional hardware acceleration for conversion only when supported.
- Ensure database queries remain efficient with thousands of records.
- Release resources on cancellation and termination.

The application should remain responsive while downloading large playlists.

## 17. Error handling

Handle the following scenarios gracefully:

- Invalid URLs.
- Unavailable videos.
- Deleted or private videos.
- Restricted content.
- Unsupported formats.
- Unavailable resolution.
- Missing FFmpeg or FFprobe.
- Missing JavaScript runtime or EJS components.
- Network disconnection.
- HTTP 403, 404, 429 and server errors.
- Rate limiting.
- Insufficient disk space.
- File permission errors.
- Database corruption.
- Failed audio conversion.
- Failed video merging.
- Interrupted downloads.
- Corrupted output files.

Provide meaningful error messages and actionable troubleshooting instructions.

Never silently suppress failures.

Define stable exit codes for success, partial success, invalid input, missing dependencies, download failures and interrupted operations.

## 18. System diagnostics

Implement `ytdl doctor`.

Check:

- Operating system and architecture
- Python version
- Application version
- yt-dlp version
- yt-dlp-ejs availability
- FFmpeg version
- FFprobe version
- Supported JavaScript runtime
- Available disk space
- Configuration validity
- Database health
- Output directory permissions
- Network connectivity, optionally

Example:

```text
YTDL System Diagnostics

[PASS] Python
[PASS] yt-dlp
[PASS] FFmpeg
[PASS] FFprobe
[PASS] JavaScript runtime
[PASS] EJS components
[PASS] Database
[PASS] Output directory
[PASS] Disk space

System is ready.
```

Provide precise installation or repair instructions for missing dependencies.

## 19. Installation and distribution

Support installation through:

- pip
- pipx
- uv tool install
- Local source installation
- Standalone executable releases

Provide platform-specific installation instructions for FFmpeg and JavaScript runtime dependencies.

Use the `pyproject.toml` console script entry point to expose the `ytdl` command globally.

Provide:

- Bash completions
- Zsh completions
- Fish completions
- PowerShell completions

Prepare a Homebrew formula for macOS distribution as an optional release deliverable.

The update command must detect the installation method and use or recommend the appropriate trusted package manager.

## 20. Automation and scripting support

- Non-interactive mode.
- JSON output mode.
- Quiet mode.
- Verbose mode.
- Debug mode.
- No-color mode.
- Dry-run mode.
- Standard input URL support.
- Environment variable configuration.
- Shell completion.
- Cron-compatible execution.
- Documented exit codes.
- Machine-readable batch summaries.

In JSON mode, output valid structured data to stdout and send progress messages and logs to stderr.

## 21. Testing requirements

Implement comprehensive tests for:

- URL validation.
- Format selection.
- Quality fallback.
- Audio conversion configuration.
- Playlist range parsing.
- Filename sanitization.
- Configuration precedence.
- Download profile management.
- Database migrations.
- Duplicate detection.
- Queue operations.
- Retry logic.
- Cancellation.
- Disk space validation.
- Path traversal protection.
- CLI command parsing.
- JSON output.
- Error handling.
- Cross-platform compatibility.

Mock network operations for deterministic unit tests.

Use local, generated or explicitly authorized media fixtures for integration tests.

Target at least 90% coverage of core business logic.

Do not claim a test passed unless it was actually executed successfully.

## 22. CI/CD requirements

Create GitHub Actions workflows for:

- Unit tests
- Integration tests
- Linting
- Formatting validation
- Static type checking
- Dependency security auditing
- Cross-platform build testing
- Package building
- Release automation
- Release checksum generation

Run compatibility checks on macOS, Ubuntu and Windows.

## 23. Documentation requirements

Create a comprehensive README containing:

- Project overview
- Features
- Architecture diagram
- Installation instructions
- Quick-start guide
- CLI command reference
- Configuration reference
- Download profiles
- Examples
- Troubleshooting
- Development setup
- Testing instructions
- Security considerations
- Known limitations
- Contributing guidelines
- License information

## 24. Implementation strategy

Implement the application in phases.

**Phase 1: Foundation and MVP**

- Project scaffolding
- Dependency management
- CLI framework
- yt-dlp integration
- Single video downloading
- Playlist downloading
- Quality selection
- MP3 extraction
- Progress bars
- Basic error handling
- System diagnostics

**Phase 2: Download management**

- SQLite database
- History
- Persistent queue
- Concurrent downloads
- Retry and resume
- Batch downloads
- Configuration
- Download profiles

**Phase 3: Advanced media features**

- Subtitle extraction
- Transcript extraction
- Metadata
- Thumbnails
- Channel synchronization
- Search
- Clipping
- Chapters
- Livestream support

**Phase 4: Production readiness**

- Comprehensive tests
- Security review
- Performance optimization
- Cross-platform testing
- Documentation
- CI/CD
- Distribution

## 25. Definition of done

The project is complete when:

- The application can be installed globally.
- All core commands work.
- Interactive and non-interactive modes work.
- Available resolutions are detected dynamically.
- Single videos and playlists download successfully when authorized.
- MP3 conversion works.
- Interrupted downloads can be resumed.
- Failed jobs can be retried.
- Download history persists across restarts.
- Configuration persists across restarts.
- Missing dependencies are detected.
- Errors produce actionable messages.
- Tests execute successfully.
- Documentation is complete.
- No unfinished placeholders exist in implemented features.

## 26. Final instructions to the coding agent

Before implementation, inspect the existing repository and verify current dependency documentation.

Create an implementation plan and architecture. Then proceed with implementation without waiting for unnecessary approvals.

Write actual working source files, not pseudocode.

Run tests, linting and type checking after completing each phase. Fix identified defects before proceeding.

Do not invent APIs, dependency capabilities or test results.

Prefer simple, reliable and maintainable implementations over unnecessary complexity.

Do not mark unfinished functionality as implemented.

At completion, provide:

1. Final project structure.
2. Architecture explanation.
3. Implemented feature checklist.
4. Installation commands.
5. Usage examples.
6. Test and coverage results.
7. Known limitations.
8. Recommended future improvements.

Build this application to the standard of a professional, open-source CLI utility suitable for everyday use.
