# Implementation prompt for the `ytdl` interactive command guide

Add an interactive command guide to the existing `ytdl` Python CLI. A first-time user should be able to start with a goal such as “save only the audio,” find the right command, understand what inputs it takes and what it will do, and leave with a shell example they can run themselves.

Use `feature.md` as background on the original project. Inspect the live command registrations, command modules, and `--help` output to determine what the CLI currently supports. Scope this change to the guide, its two entry points, documentation, and tests.

## Entry points and navigation

- Register `ytdl guide` as a public Typer command. Give it a description that makes it easy to find in `ytdl --help`. `ytdl guide --help` should display standard Typer help without opening the guide.
- Add **Command guide** to the existing menu that opens when `ytdl` runs without arguments in a terminal. Open the same guide from both entry points. Leaving the guide from the main menu should return to that menu. Leaving a standalone `ytdl guide` session should return to the shell.
- Offer **Browse by task**, **All commands**, and **Exit guide**. Use plain-language tasks such as “Download a video or playlist,” “Save audio only,” “Get captions or a transcript,” and “Manage queued downloads.” Provide a clear **Back** action on nested screens and allow users to explore several commands in one session.

## Command coverage and content

- Include every public command and command group from `src/ytdl/cli/app.py` in **All commands**. Let users open groups such as `queue`, `history`, `config`, and `profile` and browse their public subcommands. Use canonical command names and keep hidden aliases out of the main catalog.
- For each command or subcommand, show its purpose, when to use it, required inputs, the most useful options, and one concrete example with clearly marked placeholders. Include the exact help invocation, such as `ytdl queue add --help`. Call out meaningful side effects such as deleting temporary files, changing configuration, or replacing the history database.
- Explain distinctions where users must choose, especially `download` versus `playlist`, `subtitles` versus `transcript`, and `queue add` versus `queue start`. Introduce common options in context and leave the complete option reference to `--help`.

Example of what a user should see after choosing **Save audio only** and then **Extract from one video**

```text
ytdl audio

Save the audio from a YouTube video, for example as an MP3.
You need a YouTube video URL. Replace VIDEO_URL in the example.

  ytdl audio "VIDEO_URL" --format mp3

For a playlist, use --playlist. Use --items to select specific entries.
Full options are available through ytdl audio --help.

  Back
  Exit guide
```

## Runtime behavior and implementation

- Keep browsing read-only. Present commands as text. Opening the guide or selecting a topic must never invoke a command handler, start a download, run diagnostics, make a network request, or write files, configuration, queue entries, or history. Reach the guide before any downloader initialization associated with the existing action menu, if needed.
- Reuse Typer for routing, Questionary for menu selection, and Rich for rendering. Put the shared guide flow in a focused module separate from operational handlers. Keep command paths and guide content in one place, reuse registered command metadata where practical, and verify coverage against the live Typer command tree so new commands cannot silently go undocumented. Avoid parsing rendered `--help` text at runtime.
- Open interactive prompts only when both stdin and stdout are TTYs, consistent with the existing root menu. Outside a TTY, `ytdl guide` should print a short plain-text overview with `ytdl --help` and command-specific help examples, then exit successfully without reading stdin. Treat `ytdl --json guide` as invalid input using the existing exit code, with a short diagnostic on stderr and empty stdout.
- Handle Exit, EOF, and Ctrl+C without a traceback or a stuck prompt. Exit and EOF close the current guide session. Ctrl+C returns to the caller’s menu when nested and uses the existing interrupted exit code when invoked directly. Keep screens readable on narrow terminals and with color disabled.

## Verification and documentation

- Add a short README section showing `ytdl guide`, the **Command guide** menu entry, and the non-interactive behavior.
- Use Typer’s `CliRunner` and stubbed Questionary responses to exercise both entry points, category and subcommand navigation, Back and Exit, EOF and Ctrl+C, `guide --help`, piped stdin, redirected stdout, and `--json guide`. Check that the guide covers the registered public command paths and that representative displayed examples use valid arguments and flags without invoking handlers.
- Verify that existing CLI help, aliases, normal command invocation, and the no-argument TTY and non-TTY behavior still work. Keep tests offline and independent of real user data. Run `make check` and summarize the implemented flow, files changed, and actual verification results.
