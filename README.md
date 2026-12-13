Push-to-talk Transcription
==========================

The live Windows cursor uses Silk: a tapered ribbon with a bright tip that
stays on the listening ring as it responds to speech. Transcription moves
to the outer ring when you start another recording. Tidy adds a diamond
and trailing dashes; Fun adds three stars. Estimated progress remains a
continuous arc. The insertion label can stay visible after the ring closes.
Use tray **Restart** to load a renderer update.

After an editor context timeout, the next recording starts a fresh helper
once audio is flowing. It still checks focus and reads context only at paste.

Startup now initializes the device list after the single-instance check,
while the API client warms in parallel. For recorded transcription and
rewrites, connection establishment is capped at eight seconds and connection
pool waits at three seconds per attempt. The configured read/write timeout
and retry count still apply. Live failures are signaled as errors, not
empty speech; no second upload is attempted.

**Magic mode** (Windows, off by default): check it in the tray or under
Settings > Feedback. Text is pasted once. A click-through layer briefly
conceals and reveals the inserted glyphs with a shimmer, in under a second.
It does not simulate typing or change undo behavior. A short flash of the
complete text can occur before the editor exposes the range. New input
(including pointer movement) or a foreground change ends the effect.

Magic uses the local rewrite helper. Windows UI Automation must confirm
the exact text before the caret in the same non-password field. Only then
does it sample the on-screen pixels of those text rectangles, in memory,
to locate glyphs and match the background. No images or text are added to
diagnostics. Existing history and transcription settings are unchanged.
The reveal follows visible ink from left to right; touching letters can
appear together. Rich bullets, long or clipped text, unsupported editors,
disabled helpers and slow accessibility responses retain ordinary paste.
Look for rewrite_review events with magic_shown or magic_skipped in the
local app.events.jsonl diagnostics. Turn off Magic to disable pixel sampling.

**Slow short dictations:** run `python latency_report.py` for typical and p95
waits by model and clip length, wait/audio ratios, and the slowest short clips.
The bounded timing database contains successful, nonempty results only. For live
transcription the measured wait is finalization, not total streaming time.
Use `python latency_report.py --recent 20` to include empty results, errors
and aborted attempts from the local rotating app logs. Older traces without
an outcome show empty_or_error; a missing measurement isn't a zero. Recorded
captures without samples, with all zeros, or with a completely constant
signal skip the processing ring and upload. Live still finalizes normally.
Even a one-sample variation is retained; room tone can still trigger upload.

After tray Restart, one content-free `session_latency` diagnostic per finalized
worker records audio length, model, observed stop-to-worker-finish time,
transcription and (recorded only) SDK-call time, archive/rewrite, output queue,
and paste durations where reached. SDK time is **within** engine time and includes
network, provider and SDK retries; it is not server-only time. Pair run ID and
insertion ID with insertion decisions/outcomes. Missing stages were not timed;
this does not measure physical key release or the receiving app's repaint.

In %LOCALAPPDATA%\PushToTalkRealtime\diagnostics\app.events.jsonl, match
`run_id` and `session_id` across `session_stage`, `session_latency` and
`live_stream`. Checkpoints survive incomplete workers. For slow first uses,
compare `client_warmup` in the same run with client setup and client lock
wait (part of setup). WAV encoding, ledger writes, SDK resource loading
and SDK time are separate. Live ready, first delta, commit and final are
offsets from stream worker start; live join is measured after capture.
Audio RMS and peak are fractions of full scale. Active milliseconds count
chunks above the existing mute monitor threshold, not detected speech.
Diagnostics contain no audio samples, transcripts, clipboard text, prompts,
device names or API credentials. History and usage retention are unchanged.

**Motion Studio (local preview):** double-click `Motion Studio.pyw` or run
`python motion_studio.py`. Compare Orbit, Split Halo and Pulse Core simultaneously.
Sequence loops through recording, release, overlapping jobs and completion;
select a state to isolate it. Switch Raw/Tidy/Fun, light backdrop or reduced
motion, slow playback, pause or step a frame. Each column includes a 1x sample.
This is a simulator: no microphone, global hooks, API calls or live settings.
Close its window to stop; it is independent of the production cursor and tray.

Cursor bullet dots have contrasting rims for light and dark backgrounds.
Long insertion feedback labels reuse their fitted font throughout the animation.

Choose **Settings > Recording > Text insertion > Casual** for lowercase pasted
dictation without sentence-ending periods. It uses Auto spacing, retains question
marks and internal dots (such as decimals), and works with bullets. The setting
persists; switch back to Auto for normal casing. Raw history is unchanged.

Auto insertion treats marker-only caret context as blank, but preserves joiners
within words. It recognizes indented list starts and handles quoted mid-sentence
replacements without discarding their quotes.

Insertion diagnostics now include version-2 context shape: raw boundary Unicode
categories, invisible/control marker codepoints, normalized and paragraph lengths,
word-presence flags, and whether the selection touches the focused editor's start
or end. These accompany the existing scope, decision and output events in
`%LOCALAPPDATA%\PushToTalkRealtime\diagnostics\app.events.jsonl` (rotated).
Visible character codepoints, surrounding text, field names and clipboard contents
are not logged. After tray **Restart**, reproduce an issue and note the approximate
time and whether the field was blank or had a selection; those observations let
us compare the visible state with the accessibility provider's reported state.
This instrumentation does not change insertion behavior or automatically fix it.

Hold a hotkey to record from your microphone, transcribe audio, and paste
the transcript into the active window. A second hotkey logs dictations as
timestamped work entries. The app runs from a compact system tray menu with a
task-focused controls with infrequent preferences grouped into submenus.

This repository is standalone. It does not depend on Personal Package Manager,
although external launchers can still start it by pointing at this checkout.

Features
--------
- Auto retains the configured trailing space at the end of a field or final paragraph, including when a rich editor exposes a virtual trailing newline. Consecutive dictations remain separated even if the next caret-context read falls back. Newline suffixes are not duplicated when a newline is already present; explicit Insert and None suffix settings retain their behavior. Insertion diagnostics now include the selected `suffix_mode`.
- Insertion preserves selected leading and trailing separators independently, so replacing ` good ` in `A good result.` yields `A better result.`. Selected-word case inheritance handles straight/curly-apostrophe contractions such as `Don't`, preserving `I`, its contractions and all-cap acronyms. Known titles such as `Dr.` do not create false sentence boundaries, and abbreviation/initial/ellipsis periods are protected from adjacent punctuation cleanup.
- Chromium/Electron insertion scope accepts internal text-node descendants of the focused editor and uses `RangeFromChild` to narrow inherited page patterns to that editor. Arbitrary unscoped page context is still rejected. Replacing a lowercase word mid-sentence also lowercases the opening word of a dictated phrase and removes the phrase's sentence-ending punctuation when joining following text. The diagnostic `context_scope` identifies direct, descendant, child-range or unavailable scope.
- Mid-sentence single-word replacements inherit lowercase from an explicitly selected lowercase word, including double-click selections that consume trailing whitespace. The missing separator is restored when needed. Sentence starts, `I` and all-cap acronyms retain their casing. Ordinary unselected insertions keep the conservative common-word rule; **Standalone** overrides inheritance. Selected words are examined locally (bounded to 257 characters); only lowercase-word/trailing-space booleans leave the helper or enter diagnostics. A title-cased name used to replace a lowercase word follows this explicit inheritance rule too; choose Standalone when its capitalization should be retained.
- Auto insertion now verifies that accessibility text belongs to the focused editable field, clamps reads to that field, and rejects a caret/selection that changes during the read. Unscoped page text or read-only controls use **Auto: unavailable** rather than risking leading spaces/lowercase in a blank field. Paragraph separators, invisible direction markers, opening brackets and list starts are handled locally. Each paste writes content-free `insertion_decision` and `insertion_output` events to `%LOCALAPPDATA%\PushToTalkRealtime\diagnostics\app.events.jsonl` (rotated automatically). These record the mode/reason, context status, input/output case categories, spacing/punctuation changes, control type, timing and paste outcome, with a matching insertion ID and run ID. Surrounding words, field names, titles and clipboard contents are excluded. Activate these guards and diagnostics with the normal tray Restart.
- Auto preserves terminal punctuation in visually blank rich-text fields, ignoring zero-width caret anchors and object placeholders when interpreting context. It also keeps sentence-ending punctuation when continuing unfinished text at the end of a field; only a splice into actual following text removes it. The explicit **Insert** override still treats dictation as a fragment.
- Local text insertion defaults to **Auto**. It reads up to 256 characters on each side of the Windows caret/selection at paste time through the existing isolated accessibility helper. Mid-sentence inserts lower common English opening words, remove sentence-ending punctuation and fit surrounding spaces; sentence starts retain normal formatting. Names/unknown words, acronyms and `I` retain capitalization. This is a conservative heuristic, not a language model. Context is never logged, archived or sent to an API. Raw transcription history is unchanged. Override via **Settings > Recording > Text insertion** or **Text behavior > Text output > Insertion**: Auto / Standalone / Insert. A 2.5-second cursor cue shows `Auto: insert`, `Auto: standalone`, the explicit override, or `Auto: unavailable` (normal standalone formatting because context was unavailable). Bullet mode keeps its existing list formatting. Native accessibility support varies by editor; unsupported platforms/editors, disabled review helper, or a 250 ms context timeout use the visible fallback. Existing punctuation/suffix preferences apply to standalone output; Insert overrides sentence capitalization/terminal punctuation/suffix. With known context, surrounding whitespace and punctuation take precedence over a suffix in the middle of existing text. Activate code changes with the usual tray Restart.
- Bullet feedback uses three antialiased drawn dots, independent of font support. On Windows, a Swiftpoint mouse with the X1 API enabled receives a short pulse when Bullet mode turns on and a longer, softer pulse when it turns off (gesture or tray toggle). In X1 options, enable **Enable X1 API** and restart X1 if needed. Disable that API to opt out. The integration changes no mouse bindings/profiles; missing X1 or stalled requests never block recording. Requests are isolated in a short-lived, hidden helper with a one-second timeout, with no polling or permanent helper. Protocol: [Swiftpoint X1 API](https://support.swiftpoint.com/portal/en/kb/articles/x1-api).
- Optional timing history is isolated from dictation: database/thread failures fall back to in-memory learning or the normal spinner, and a full timing queue cannot lose the shutdown request.
- Shutdown cancels queued output and checks again before paste. Review-helper recovery keeps old process callbacks separate from replacements; optional review/timing failures must not interrupt dictation.
- Bullet dictation: while holding the dictation key/button, shake the pointer vertically up-down-up-down to toggle Bullet mode. A three-dot cue appears beside the recording ring when enabled. On Windows, each capture offers a formatted HTML list item followed by an empty paragraph; a `- Thought` plus newline remains available as the plain-text clipboard fallback. No Enter key is sent. Mode stays on between captures until toggled, and resets off on restart. It works with Raw/Tidy/Fun and either transcription engine. Use the tray's **Bullet mode** checkbox for a non-gesture alternative; **Shortcuts & startup > Shake while holding: toggle bullets** disables recognition (saved across restarts). Start at a fresh line for a new list. Native formatting depends on the target editor accepting HTML paste; Codex acceptance remains to be validated. Bullet-mode rewrite reviews offer Copy raw rather than automatic replacement because rich list structure cannot be verified as a plain-text range.
- Learned transcription progress: the orange cursor ring gradually fills using recent timings for the selected model and similar audio lengths, including the outer ring while another recording is active. It starts as a normal spinner until at least eight relevant successful samples exist. No countdown is shown; an overdue request keeps moving and never falsely completes. Live finalization is learned separately from recorded transcription; GPT cleanup remains indeterminate.
- Windows process recovery: the normal launcher keeps a small supervisor outside the tray app. Unexpected process exits restart automatically, normally after 1-2 seconds; repeated startup failures back off to 60 seconds. Explicit Quit stops both, and Restart returns through the supervised launcher. Existing hotkeys, settings and history are unchanged.
- Cursor overlay recovery: externally hidden windows are restored on the next active frame. An unexpected overlay shutdown retries after five seconds; startup and failures are recorded in the app log.
- Push-to-talk dictation: record and paste on release.
- Transcript history: dictations are saved to `work_log.txt` with date/time stamps by default, so each person can review what they said later.
- Always-on transcript archive: every non-empty dictation and work-log transcript is stored in local SQLite with both the raw speech-to-text result and final output.
- Local transcript browser: inspect, search, filter, compare, delete, and explicitly review selected entries for local text/JSON export from the loopback-only interface opened through the tray.
- Configurable dictation hotkey: set a single key or key combo from the tray menu.
- Shift-modified dictation: hold `Shift` while pressing the dictation hotkey to capture system audio instead of the microphone.
- Work log capture: record and append a timestamped entry to `work_log.txt`.
- Unified transcription selector: GPT Live Transcribe is the default and GPT Transcribe is the recorded backup.
- Optional GPT post-processing: revise finished transcripts before paste or work-log output, with selectable models and instruction profiles.
- Realtime live dictation: GPT Live Transcribe streams server-side transcript deltas while you are still holding the hotkey and commits the turn on release.
- Transcription preferences are saved and restored on next launch.
- GPT post-processing is off by default and falls back to the original transcript if the additional API call fails or returns no text.
- Tray controls expose common toggles and active selections directly, alongside transcript browsing, restart, and quit actions.
- Busy tray feedback: non-AppIndicator backends update the tray icon live; microphone recording is red, system-audio recording is blue, recorded transcription is orange with an animated waveform, GPT Live Transcribe uses a static orange finalizing state after release, and GPT post-processing is magenta with an animated sparkle. State changes switch immediately into a destination-dominant color and settle over two short frames. Ubuntu AppIndicator stays on a static icon for stability and writes status changes to the app log.
- Windows cursor feedback: a small click-through ring expands from the pointer and gently pulses at a 120 Hz target. Its alpha-blended artwork is rendered at 4x resolution and downsampled for smooth edges. It follows the tray colors while recording (red microphone, blue system audio), then preserves the traveler's position while easing into a faster orange transcription orbit. When processing completes, the moving ring contracts back into the pointer. Set `CURSOR_RECORDING_INDICATOR=0` to disable it.
- Single-instance guard: accidental duplicate launches exit before installing a second global hotkey listener.
- Startup hardening: the ready message is logged only after the global hotkey listener starts, and a watchdog restarts the listener if it stops unexpectedly.
- First-press reliability: if the dictation key is released while the audio session is still starting, the release is remembered and applied as soon as recording becomes active.
- Instant-start microphone capture: the selected microphone stays warm with a bounded 400 ms local pre-roll buffer, so speech begun immediately with the trigger is retained. Each capture logs hotkey-to-stream-ready and hotkey-to-first-audio timings.
- Tray menu controls:
  - Select one shared input device for both dictation and work-log capture.
  - Toggle beeps, status tooltip, tap-to-toggle mode, and mute monitor.
  - Punctuation options and paste suffix selection.

Hotkeys
-------
- Dictation: `F13` by default, intended for a mouse button remapped to F13.
- Selected-text Tidy (Windows): map a dedicated mouse gesture to `F15`. For Swiftpoint, nest Right Fingertip below Left Button Deep Click, with F15 down/up. Deep-click still selects all; click Right Fingertip while holding deep-click, then release the buttons within three seconds. The handler copies the selection and uses Android's default uncategorized Tidy prompt, wrapper with GPT-5.6 Terra. It replaces only if the original field, selection, input state and clipboard remain unchanged. It never selects all itself, presses Enter or changes focus. Moving/clicking/typing during processing leaves the result on the clipboard for manual paste. An independently changed clipboard is preserved instead, with recovery in Transcript history. Both versions are archived before replacement. `SELECTED_TEXT_TIDY_MODEL` overrides its model; custom phone settings are not synchronized. See `docs/2026-09-13-selected-text-tidy.md`.
- System audio dictation: hold `Shift + F13` to capture the currently playing system output on Windows; if output loopback is unavailable, it falls back to a Stereo Mix-style input when available.
- System audio source latches at recording start: after starting with `Shift + F13`, releasing `Shift` keeps recording system audio until `F13` is released.
- Work log: disabled by default, leaving F14 available to Radial Launcher. Set `WORKLOG_HOTKEY` or `worklog_hotkey` to opt in with another key; an empty value disables it.
- When configured, hold the work-log key (more than ~0.25s) to record, or double-tap it to open `work_log.txt`.
- `Set Hotkey...` captures the exact drafted key or key combo and asks you to accept it before saving.
- The dictation keyboard hotkey only fires when the drafted keys are the only keys being held, except for the special `Shift + hotkey` system-audio path.
- Recommended Windows setup: map your mouse side button to `F13` in your mouse software. It is usually much less collision-prone than common keyboard keys.
- Override hotkeys with `DICTATION_HOTKEY` / `WORKLOG_HOTKEY`, or set `dictation_hotkey`, `dictation_hotkey_kind`, `dictation_hotkey_tokens`, and `worklog_hotkey` in `settings.json`.

Tray Menu
---------
- Mode: Raw / Tidy / Fun for the current recording. Every new recording starts Raw; mode selection is disabled while idle.
- Transcript history: opens the local browser with raw/final text, date/mode/status filters, delete controls, and a reviewed selected-entry export.
- Settings...: opens one resizable native window, also available through the tray's default action (double-click on Windows). Recording contains the transcription model, microphone, capture behavior and paste suffix. Tidy and Fun each have an independent model and inline instruction editor. Feedback contains symbol labels, sounds, text formatting and optional plain-text history. Shortcuts & startup remains a shallow tray submenu.
- Restart: restarts the systemd user service when managed by systemd, otherwise waits for the current tray instance to exit before relaunching the tracked entry point.
- Quit: exits the tray app, or stops the systemd user service when managed by systemd.

Controls:
- Dictation hotkey: opens a small capture window, shows the drafted key combo, then saves it only after you click `Accept`.
- Transcription:
  - GPT Live Transcribe: default; streams one transcription session while recording and explicitly commits it when the trigger is released.
  - GPT Transcribe: recorded backup used when live dependencies are unavailable.
  - Saved GPT-4o Transcribe, GPT-4o Mini Transcribe, and Whisper selections migrate to GPT Transcribe.
- Windows: hold Rear Edge (F13) and tap Right Fingertip (Paste / Ctrl+V) to toggle **Casual lowercase** for this and subsequent dictations. Tap again to restore the previous insertion setting. The same switch is at the top of the tray menu. Outside recording, paste works normally. To restore the old Raw -> Tidy -> Fun cycle, uncheck the Casual shortcut in Settings > Recording.
- Raw skips GPT. Tidy removes transcription mistakes, filler and repeated thoughts. Fun tidies with restrained exclamation marks and context-appropriate emojis while preserving meaning. Raw has a plain traveler, Tidy a short trail with a diamond, and Fun a pulsing four-point sparkle. Mode changes preserve orbit position; microphone/system-audio colors do not change. Names are optional under Settings -> Feedback.
- Every non-empty raw transcript is committed to `transcripts.db` before rewriting, regardless of the legacy text-log switch. History preserves both versions. If saving fails, rewriting is skipped and raw output is retained. No recorded audio is retained by this archive.
- GPT model and instructions:
  - Model: choose GPT-5.6 Luna (fast), Terra (balanced), or Sol (highest quality).
  - Settings -> Tidy or Fun: edit that mode's model and instructions together, then Save. Cancel changes nothing. Restore default instructions replaces the editor's text without changing the model; it only takes effect after Save.
  - Existing instruction presets/custom-file content populate the initial Tidy editor. After saving, each mode's model and text live independently in the existing settings file; editing the old custom file no longer changes a saved profile. Settings capture a profile at recording start, so editing another window cannot alter a recording already underway.
  - Model choices, rewrite instructions, feedback preferences, paste suffix and microphone selection survive restart. If a saved microphone is absent, capture uses the existing default-device fallback. Explicit device environment overrides still take priority.
  - Streaming recognition continues during capture, but output waits for release so late mode changes cannot leave duplicate text. The old persistent cleanup switch no longer controls recording mode.
- Text output:
  - Suffix: None / Space / Newline (affects pasted dictation only).
  - Ensure terminal punctuation (adds "." if missing; enabled by default).
  - Capitalize first letter.
  - Normalize whitespace.
- Shortcuts & startup -> Run at login: installs or removes the platform startup hook for the current checkout.
- History -> Save legacy text log: on by default; when enabled, each final dictation is appended to `work_log.txt`.
  This controls only the legacy text file; the raw/final SQLite archive remains always on.
- Refresh devices appears at the bottom of the Audio input submenu.

Setup
-----
Install dependencies from `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
```

Ubuntu install commands (including system packages needed by audio/tray/clipboard libs):

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip python3-tk python3-gi portaudio19-dev libportaudio2 libasound2-dev gir1.2-ayatanaappindicator3-0.1 python3-xlib xclip
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a `.env` file in the same folder:

```ini
OPENAI_API_KEY=your_key_here
```

Run:

```powershell
python .\start_push_to_talk.py
```

By default, `start_push_to_talk.py` starts the already-installed user service
on Linux when available; otherwise it detaches a background tray process and
returns immediately so you do not have to keep a terminal open.

For debugging, run the same script with `--foreground`.

Run on startup
--------------
The easiest path is the tray menu: open `Shortcuts & startup` -> `Run at login`.

That toggle writes the right startup hook for the current platform:
- Linux: a user systemd service in `~/.config/systemd/user/`
- Windows: a startup script in the user Startup folder
- macOS: a LaunchAgent plist in `~/Library/LaunchAgents/`

If you prefer the manual Linux route, the included service file is still here as
an example:

```bash
mkdir -p ~/.config/systemd/user
cp push-to-talk-realtime.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now push-to-talk-realtime.service
```

The Linux service reads `~/.config/push-to-talk-realtime.env` for variables such
as `OPENAI_API_KEY`.

Logging
-------
The app writes timestamped runtime logs to the platform runtime-data directory.
On Windows this is `%LOCALAPPDATA%\PushToTalkRealtime\push_to_talk_realtime.log`.
The log rotates at 5 MiB and retains three backups by default. Detached-launcher
output uses the separate `push_to_talk_starter.log`, so it cannot contend with
the application log. Override either location with `PUSH_TO_TALK_LOG_PATH` or
`PUSH_TO_TALK_LAUNCHER_LOG_PATH`.

On Ubuntu/AppIndicator, the tray backend now favors stability over live icon
animation. Status changes still show up in the log file, which makes it easier
to diagnose hotkey/listener/tray issues when the desktop shell is flaky.

Troubleshooting
---------------
- If the tray icon and hotkey are both absent, run `python .\start_push_to_talk.py`.
  A startup-manager launch may retain `..` in its command line, so diagnostics
  should search all Python command lines for `push_to_talk_realtime.py` rather
  than comparing only against the resolved checkout path.
- If a long-running microphone session produces `first-audio=0 ms` and
  `pre-roll=0 ms`, the warm PortAudio stream has stopped delivering callbacks.
  The app now checks that stream once per second and automatically reopens it;
  the next press also uses the normal recorder if recovery has not completed.
- The current process, selected engine, listener startup, stream recovery, and
  capture timing can be checked in `push_to_talk_realtime.log`.
- Failed microphone starts close their partial stream before retrying. Closing
  still runs if stopping a disconnected stream fails. The microphone watchdog
  logs unexpected recovery exceptions and retries with bounded backoff; it does
  not reopen a stream attached to a recording. Successful pre-roll startup logs
  both the requested and opened device indexes.
- Multiple connected microphones are supported, but `System default input`
  leaves input selection to the audio backend. Selecting a named microphone in
  Settings makes the intended source explicit. Repeated device changes or a
  driver call that never returns may still need a restart; recovery threads do
  not forcibly interrupt native driver calls.

Development
-----------
Basic checks (see `TESTING.md` for the full, plain-language plan):

```powershell
ruff check .
ruff format --check .
pytest -vv
```

Coverage gate used by CI:

```powershell
pytest -vv --cov --cov-report=term-missing
```

Architecture
------------
- `push_to_talk_realtime.py` owns application state, device selection, hotkeys,
  the warm microphone stream, and the capture-session lifecycle. A session now
  moves through explicit activation, recording, transcription, and ordered
  output phases, with shared cleanup for abort and normal completion paths.
- `transcription_engines.py` owns recorded WAV requests and the GPT Live
  Transcribe websocket protocol. It has no tray, hotkey, or application-state
  dependencies, so API contract changes can be tested independently.
- `tray_visuals.py` is the pure icon renderer and color-transition helper.
- `text_processing.py`, `transcript_store.py`, and `transcript_browser.py` own
  final text rules and local transcript persistence/browsing respectively.
- `platform_input.py` and `startup_integration.py` isolate platform-specific
  paste/focus and startup behavior.

Keep latency-sensitive warm microphone ownership in the main application unless
an extraction preserves its single stream, bounded pre-roll, and first-audio
metrics as one tested unit.

GitHub Actions now runs:
- A Linux quality job on Python 3.12 with Ruff plus a 70% coverage gate.
- Compatibility test jobs on Ubuntu, Windows, and macOS using Python 3.11.

The test suite is headless-safe in CI by forcing dummy `pynput` and `pystray`
backends, so the regression checks do not depend on a live tray session or
audio hardware.

Configuration
-------------
Environment variables:

- `OPENAI_API_KEY` (required): OpenAI API key with speech-to-text access.
- `OPENAI_TRANSCRIBE_MODEL` (optional): recorded-transcription model, default `gpt-transcribe`.
- `OPENAI_TRANSCRIBE_PROMPT` (optional): punctuation/style hint for recorded transcription.
- `RECORDED_TRANSCRIPTION_TIMEOUT_S` (optional): maximum recorded transcription request time, default `120` seconds.
- `POST_PROCESS_TIMEOUT_S` (optional): maximum GPT cleanup request time, default `45` seconds.
- `OPENAI_MAX_RETRIES` (optional): SDK retries for recorded transcription and cleanup, default `1`.
- `OUTPUT_TURN_WAIT_TIMEOUT_S` (optional): maximum time a completed session waits behind an earlier result before failing open, default `90` seconds.
- `OPENAI_WHISPER_MODEL` / `OPENAI_WHISPER_PROMPT` are still accepted as legacy aliases.
- `TRANSCRIPTION_ENGINE` (optional): `live` (default) or `recorded`. Legacy realtime values migrate to recorded mode.
- `OPENAI_LIVE_TRANSCRIBE_LANGUAGES` (optional): comma-separated language hints such as `en,fr`.
- `OPENAI_LIVE_TRANSCRIBE_PROMPT` (optional): contextual vocabulary or names for live transcription.
- `OPENAI_LIVE_TRANSCRIBE_DELAY` (optional): live model latency preference, default `low`.
- `OPENAI_REALTIME_WS_URL` (optional): websocket URL for realtime transcription, default `wss://api.openai.com/v1/realtime?intent=transcription`.
- `REALTIME_AUDIO_QUEUE_MAX_CHUNKS` (optional): bounded number of 40 ms chunks awaiting realtime upload, default `512`; overflow is counted and logged after capture.
- `CURSOR_RECORDING_INDICATOR` (optional): `1` (default) shows the Windows recording ring around the pointer; set `0` to disable it.
- `OPENAI_POST_PROCESS_MODEL` (optional): initial GPT post-processing model, default `gpt-5.6-luna`; tray selections are persisted in `settings.json`.
- `OPENAI_POST_PROCESS_INSTRUCTIONS_PATH` (optional): custom instruction file path, default `post_process_instructions.txt` in the platform runtime-data directory.
- GPT Live streams audio while recording and pastes once after release. There is no partial typing or automatic backspacing. Overlapping results wait in capture order. On timeout only missing results are skipped; an active paste cannot be preempted.
- `PUSH_TO_TALK_SETTINGS_PATH` (optional): override the platform user-data path used for persisted tray settings.
- `PUSH_TO_TALK_TRANSCRIPT_DB_PATH` (optional): override the always-on SQLite archive path (`transcripts.db` in the platform runtime-data directory by default).
- `PUSH_TO_TALK_LOG_PATH` (optional): override the application log path.
- `PUSH_TO_TALK_LAUNCHER_LOG_PATH` (optional): override detached-launcher output, which is separate from the application log.
- `PUSH_TO_TALK_LOG_MAX_BYTES` (optional): rotate the application log at this size, default 5 MiB.
- `PUSH_TO_TALK_LOG_BACKUP_COUNT` (optional): number of rotated application logs to retain, default `3`.
- `DICTATION_HOTKEY` (optional): single-key trigger for dictation, default `F13`.
- `WORKLOG_HOTKEY` (optional): single-key trigger for work log capture, disabled by default (empty string).
- `PUSH_TO_TALK_SERVICE_NAME` (optional): service name used by the tray `Restart` / `Quit` actions, default `push-to-talk-realtime.service`.
- `DICTATION_DEVICE` (optional): device index or name fragment for the shared microphone input.
- `WORKLOG_DEVICE` (optional): legacy alias for the shared microphone input when `DICTATION_DEVICE` is unset.
- `SYSTEM_AUDIO_DEVICE` (optional): output device name fragment used by `Shift + DICTATION_HOTKEY` on Windows loopback, or an input device index/name fragment for Stereo Mix fallback; if unset, the app uses the default Windows output loopback first.
- `WORK_LOG_PATH` (optional): custom path for `work_log.txt`; the default is in the platform runtime-data directory.
- `PUSH_TO_TALK_HELPER_PYTHON` (optional): override the interpreter used for the hotkey capture helper on Linux.
- `STEREO_MIX_SEARCH` (optional): name fragment for Stereo Mix device search.
- `MUTE_RMS_THRESHOLD` (optional): RMS threshold for mute monitor, default `0.01`.
- `MUTE_WARNING_AFTER_S` (optional): seconds before mute warning, default `1.5`.
- `MICROPHONE_PRE_ROLL_ENABLED` (optional): `1` (default) keeps the selected microphone stream warm; set to `0` to use open-on-press capture.
- `MICROPHONE_PRE_ROLL_MS` (optional): local audio retained immediately before the trigger, default `400` ms.

Device selection
----------------
Use the tray menu to switch input devices on the fly. For scripted setup, set
`DICTATION_DEVICE` to a device index or a partial name match
(case-insensitive). `WORKLOG_DEVICE` is kept as a compatibility alias if
`DICTATION_DEVICE` is unset. On Windows, `Shift + DICTATION_HOTKEY` captures the
default output device through WASAPI loopback. Set `SYSTEM_AUDIO_DEVICE` to a
headphones/speakers name fragment to target a specific output, or to a Stereo
Mix-style input name/index if loopback is unavailable. The input-device submenu
also includes `Refresh devices`. If a selected device
disappears (for example, USB unplug/replug), the app retries and falls back to
another available input instead of crashing. Reselect the desired device after
it reconnects.

Notes and tips
--------------
- Settings and mutable runtime data are stored outside the checkout so pulls, OneDrive synchronization, and application updates do not interfere with them. On Windows the default directory is `%LOCALAPPDATA%\PushToTalkRealtime`; macOS uses `~/Library/Application Support/PushToTalkRealtime`; Linux settings use `${XDG_CONFIG_HOME:-~/.config}/push-to-talk-realtime` and runtime data uses `${XDG_STATE_HOME:-~/.local/state}/push-to-talk-realtime`.
- The first exclusive startup migrates checkout-local `settings.json`, `push_to_talk_realtime.log`, `transcripts.db` (including SQLite sidecars), `work_log.txt`, and `post_process_instructions.txt` when their destination paths do not already exist. Explicit path overrides are never migrated.
- Startup settings can emit a few new log lines before exclusive migration begins. If a legacy checkout log still exists, migration atomically places its older content before those startup lines instead of skipping or duplicating it.
- Paste uses the standard shortcut for your platform: `Ctrl+V` on Windows/Linux
  and `Cmd+V` on macOS.
- On Windows, record-then-paste remembers the focused control when dictation
  starts. For standard edit controls it inserts the final transcript into that
  remembered control even if another app is foreground later. If the remembered
  target cannot accept direct insertion and the foreground window has changed,
  the transcript stays on the clipboard instead of sending `Ctrl+V` to the wrong
  app.
- If you bind a mouse button through Logitech/G Hub, Razer Synapse, X-Mouse, or similar software, prefer `F13`-`F24`; those keys are usually unused by other apps.
- System audio capture on Windows uses output loopback when possible, so Bluetooth headphones and other non-Realtek outputs can be captured directly. If loopback is unavailable, use a loopback-capable input such as `Stereo Mix`; if yours uses a different name, set `SYSTEM_AUDIO_DEVICE`.
- On Linux, paste injection does not require the root-only `keyboard` package.
  Before sending the paste shortcut, normal and bullet dictation check that
  the clipboard text still matches the prepared output. If you copied something
  else, the app skips the shortcut (`clipboard_changed`) and leaves your copy
  alone. Recover the transcript from History.
- On Ubuntu GNOME/Wayland, tray clicks and menus rely on the AppIndicator path.
  Keep `python3-gi` and `gir1.2-ayatanaappindicator3-0.1` installed; otherwise
  the fallback Xorg tray backend can show an icon but not a working menu.
- The `Set Hotkey...` dialog uses `tkinter` where available and falls back to GTK on Linux when launched through the system `python3` interpreter.
- If a target app blocks simulated paste, trigger paste manually from the
  clipboard or try running the console with elevated permissions on Windows.
- `work_log.txt` is a plain text history file in the runtime-data directory. Dictations are tagged as `[Dictation]` and manual work-log captures are tagged as `[Work log]`.
- `transcripts.db` is the authoritative local archive for new captures. The raw transcript is committed before GPT post-processing begins, then the same row receives the final text and processing status. Existing `work_log.txt` rows are not retroactively imported.
- The transcript browser binds only to `127.0.0.1`, loads no external assets, escapes transcript content, validates loopback Host and same-origin request headers, and requires a per-server token for deletion/export requests. Export previews use a separate server-only signing secret. It stops when the tray app exits.
- Deleting an entry in the browser removes it from `transcripts.db`; it does not rewrite older lines already appended to `work_log.txt`.
- Punctuation options affect both dictation and work log text content.
- GPT post-processing runs before local punctuation options. It uses the Responses API with response storage disabled and sends only the transcript plus the selected instructions.
- A post-processing error is logged and the untouched transcript continues through the normal punctuation, history, work-log, and paste paths.
- Paste suffix options affect dictation paste only.
- Tray icon color: green when idle, red for microphone recording, blue for system-audio recording, orange while transcribing, and magenta while GPT post-processing. Non-AppIndicator backends use a crisp comet ring plus an animated waveform for transcription and sparkle for GPT work; color changes settle over two target-dominant frames without delaying the state change.
- The warm microphone pre-roll remains local and is discarded continuously while idle. Only the bounded audio immediately preceding an actual trigger is included in that recording. If the warm stream cannot open, the app logs the failure and retains the previous open-on-press fallback.
- The warm microphone stream is considered stale after two seconds without an audio callback and is reopened automatically while idle. Recovery runs on a dedicated watchdog with bounded retry backoff, so a slow device open cannot stall tray animation or hotkey-listener checks.
- While an earlier transcript is still processing, you can start a new recording; completed dictations are pasted in the order the recordings started.
- Failed or aborted sessions release their output slot immediately. If an earlier API request remains stalled beyond the configured output wait, newer completed dictation proceeds and any late older result is discarded instead of pasting out of order.
- Capture release and shutdown wake the recorder directly. Live mode keeps a bounded queue and running audio statistics, not a second full recording. Recorded mode still retains the full PCM until upload. Neither path enables idle microphone capture.
- Settings saves serialize snapshot creation and atomic file replacement, so simultaneous changes cannot race over the temporary file. Invalid non-boolean settings do not silently enable features. The local history browser rejects malformed/oversized request bodies and times out stalled clients; failed database initialization closes its connection.
- Realtime recognition streams during capture; delivery waits for the rewrite choice at release.
- GPT Live Transcribe has no fallback model or local chunking path. A failed live session is logged instead of silently changing transcription engines. Realtime shutdown allows the configured ready and final-response deadlines, then explicitly cancels the worker; queue overflow is reported rather than silently ignored.
- If realtime dependencies are missing, GPT Live Transcribe selection logs an install hint and stays on recorded mode.

### Releasing a conflicting shortcut

Hotkeys are loaded at startup. Changing the default alone does not replace a saved `worklog_hotkey`: set it to an empty string in the active settings file and restart the tray app. Check `WORKLOG_HOTKEY` overrides too. Normal F13 dictation remains available.
# Cursor Feedback

The opening now blooms quickly, overshoots gently, then settles in 280 ms with a
short extra traveler sweep. Speech onsets give it a small damped radial/angular
nudge and sub-pixel sideways movement. Sustained audio does not keep shaking it;
silence settles the movement. The ring keeps the same colors and 120 Hz target.

The thin cursor ring reacts gently to captured audio without opening another microphone.
Raw, Tidy and Fun blend between their arc, diamond and sparkle shapes. Releasing the
button keeps the traveler in place while the ring tightens and accelerates in orange.
GPT rewriting uses magenta with a second inner arc. Successful output gives a short
green expansion before retracting; output errors show a brief stationary warning.
Silence simply retracts, and a new recording takes priority over previous results.
Quick releases retract from the ring's current size; starting again during collapse
smoothly reverses it instead of flashing a full-size ring.
The overlay remains click-through, targets 120 Hz while visible, and idles at 30 Hz.

### Unexpected exits on Windows

Start with `python start_push_to_talk.py` to enable process recovery. Without the
Windows readiness task described below, the tray's
Quit action deliberately stops recovery too; Restart waits for the old process
without forcibly terminating it. `--foreground` remains an unsupervised debug mode.
Launching `push_to_talk_realtime.py` directly also bypasses recovery.

Diagnostics live in `%LOCALAPPDATA%\PushToTalkRealtime`:
- `push_to_talk_supervisor.log`: timestamps, child PIDs, exit codes, lifetimes and retries.
- `push_to_talk_starter.log`: child console output and native Python crash traces.
- `push_to_talk_supervisor_bootstrap.log`: supervisor startup errors and fallback diagnostics.
- `push_to_talk_realtime.log`: application activity and intentional Quit/Restart requests.

Supervisor logs rotate; child console output rotates between launches. Supervision
detects exits, not a frozen live process, and cannot recover audio still held in
memory at the moment of a crash.

#### Privacy-safe diagnostics (2026-10-02)

`./support_report.ps1` (also `./windows_readiness_status.ps1`) emits a metadata-only
JSON report. Redirect it to a file when support needs a snapshot. It includes task
state/result, app/supervisor PIDs, structured lifecycle events, health freshness,
selected Windows event IDs/times/codes, and recognized manager failure/exit metadata.
It excludes raw Windows event messages, command lines, environment values,
legacy app output, transcript databases, clipboard contents and audio. Application
events for Python are candidates correlated by PID/time, not proof of a PTT crash.
Task Scheduler Operational history remains in its existing enabled/disabled state.

New diagnostics live under `%LOCALAPPDATA%\PushToTalkRealtime\diagnostics`:

- `{launcher,supervisor,app,task}.events.jsonl`: UTC and elapsed timestamps, PIDs,
  run/task IDs, source hashes, Python version, launch source, duplicate rejection,
  exceptions (type/errno/stack locations only), exits, retries and adoption decisions.
  Each file rotates at 4 MiB with four archives (about 20 MiB per component).
- `{app,supervisor}.health.json`: atomic current-state snapshots approximately every
  five seconds; an event heartbeat is retained about every 30 seconds and on state
  changes. Old snapshots are marked stale after 20 seconds, not called healthy.
- `native-stacks.log`: Python fault-handler stack locations, without source lines,
  locals or exception messages; 2 MiB startup rotation with two archives. A fatal
  stack record can exceed the threshold before the next startup rotates it.

The outer hidden `readiness_task.ps1` records missing files, failure stages and
Python exits even if the Python launcher cannot import. It drains raw child output
to a null sink. Structured exception records deliberately omit exception messages,
because provider errors can contain user content. The app's legacy log sink now
keeps only fixed categories and redirects investigation to structured events.
Historical logs/backups are preserved and can still contain old transcript text;
do not bundle them with support reports. Intended transcript history/work-log output
is separate and unchanged.

Health reports capture/pending-start flags, active transcription/postprocessing
counts, setup completion and listener-thread liveness. It explicitly marks
audio-queue knowledge unavailable. `reported_ready` is not a physical hotkey,
microphone or API test or a safe-to-restart lease. Progress comes from the tray
worker, not proof that every GUI/provider thread responds. Stale health is
diagnostic only: no hang auto-kill.

An unclosed previous run records its last PID/run ID/timestamp and an **unknown**
disappearance. It does not invent whether Windows termination, power loss, a native
fault or a user action caused it. Quit/Restart requests and orderly exits have
separate events. Disk/permission failures increment a diagnostic-write counter;
missing logs can still limit diagnosis.

App privacy filtering, readiness health and native stacks require an updated app
start. Restarting only the supervisor does not retrofit these into a running app.
Obtain approval before interrupting an app whose capture/queue state cannot be
established. Keep F13 settings and no-idle-capture mode.

#### Windows always-ready installation

Run `./install_windows_readiness.ps1` in PowerShell from this checkout (optionally
pass `-Python` with the absolute pythonw.exe path). It installs the current user's
`PushToTalkRealtime Readiness` task with an interactive, limited token. No password,
elevation, execution-policy change, or microphone test is required. The task starts
at sign-in and retries every minute indefinitely, ignores overlapping starts, has
no execution time limit, and runs on battery without stopping on a power change.
Sleep/sign-out suspend availability; recovery resumes with the interactive desktop.

The task runs `start_push_to_talk.py --supervise --ptt-only`. The Windows launcher
defaults idle microphone pre-roll off; `--ptt-only` overrides inherited pre-roll.
F13, model choices and saved settings are retained. The microphone opens only when
the user requests capture, with a possible small first-press device-open delay.

Separate session-local mutexes protect the supervisor and app. Mutex errors fail
closed. A replacement supervisor monitors an existing app without interrupting it,
then launches a replacement about a second after it exits. Child crash retry delays
are bounded at 1–60 seconds. Supervisor loss recovers at the next one-minute task
trigger, subject to Windows scheduling.

Use one startup owner: in Personal Package Manager, turn off autostart and crash
restart for only `push_to_talk`; set its manual entry to `start_push_to_talk.py`
with args `["--supervise", "--ptt-only"]`. Leave other packages unchanged.
Do not launch `push_to_talk_realtime.py` directly: it bypasses supervision and can
enable idle pre-roll. A manager configuration reload may be needed for manual starts.

Run `./windows_readiness_status.ps1` for task/PID and lifecycle diagnostics without
dumping transcript text. `push_to_talk_supervisor_bootstrap.log` retains windowless
launcher exceptions. Process presence does not establish API/device availability.

With the task enabled, **Quit is temporary**: the service returns. The tray's Run
at login switch disables future task starts without interrupting the running app.
To pause fully, disable the task, stop only the `--supervise` process (never its
child/process tree), then Quit. Re-enable/start the task to resume. An older running
app gets the task-aware tray switch after its next normal restart.

The installer saves previous task XML under
`%LOCALAPPDATA%\PushToTalkRealtime\startup-backups`. Rollback: disable/remove the
new task, stop only its supervisor, restore backed-up source and the previous
push_to_talk manager entry, then restart when idle. Preserve settings/databases.
The 2026-10-02 repair's task workspace contains originals in `evidence-before`;
those private logs must not be published.

Incident evidence on 2026-10-02: the manager bypassed supervision and suppressed
retries after a duplicate-instance clean exit. The detached supervisor lacked
external recovery. Its final disappearance left no crash/exit record; the exact
cause remains unknown. Absence alone does not establish a native crash.


## Reviewed local transcript handoff

Open **Transcript history** from the tray. The existing browser now supports:

1. Filter by text, inclusive **From date / Through date**, stored capture mode, and processing status. Dates use the calendar date recorded on each entry; offsets are preserved and no conversion to the current timezone is applied. Search treats `%` and `_` literally. Results show the displayed count and total matches; at most 500 are displayed, so narrow filters to reach older records.
2. Check individual entries and choose **Review selected export**. No entries are selected automatically. Applying filters, refreshing or using **Return to history** clears the selection; selection is local to the current page rather than a hidden basket spanning filters.
3. Review the exact selected count, date span and raw/final text. A privacy acknowledgement is required before **Download text** or **Download JSON**. These local files contain only the selected entries, in preview order. They include IDs, recorded timestamps, capture mode, audio-source label, processing status, raw text and final text. Internal rewrite instructions, model/profile metadata and provider-error details are omitted from the download.

Raw and final text are separate fields. Missing final text stays empty in JSON and is explicitly marked in text; raw text is never silently substituted. JSON uses the versioned `push-to-talk-transcript-handoff.v1` envelope with entry count, date range, export timestamp and selection fingerprint. The plain-text file is intended for reading; JSON preserves arbitrary multiline text and field boundaries precisely. Neither format executes formula-like text.

**Privacy:** raw/final transcripts may contain private information. Nothing is automatically redacted. Downloading does not send transcripts to a provider or change recording, archive retention, work-log output or paste behavior. A downloaded file is a separate copy: deleting an archive entry does not remove that file. Review it before sharing. There is no automatic sending, cloud sync or export retention service.

The server binds each preview to the selected IDs and complete current rows. If a selected entry is finalized, edited or deleted before download, the export fails as a whole; open a fresh preview. Stale forms from an earlier browser-server run are rejected. Previously saved archive entries remain available after reopening the browser, but selection and acknowledgement must be made again. No temporary export files or preview copies are retained by the server. Preview/download diagnostics emit timestamped count/format events through the existing app logger without transcript text.

This flow uses server-rendered forms and works without JavaScript. It requires the local transcript-browser server; a downloaded HTML page is not a separate archive application. Verification instructions and the safe synthetic-only launcher are in `TESTING.md`; implementation timings and review findings are in `docs/2026-09-23-transcript-export.md`.
# Usage and Cost

Tidy, Fun and selected-text Tidy now default to GPT-6.1 Sol. Existing rewrite
profiles migrate once, preserving instructions, transcription model and shortcuts.
Later model choices are retained; explicit model environment overrides remain
available. Sol uses low reasoning (none is unsupported). Published Standard
pricing per million tokens is $2 input, $0.10 cached input, $10 output:
[official model details](https://developers.openai.com/api/docs/models/gpt-6.1-sol).

The monthly Codex follow-up is scheduled for the first day at 09:00
Australia/Sydney, reporting the previous calendar month. It needs this computer
and the Codex app available to read the local ledger; it is not an OpenAI billing
portal integration. Manage it as **Monthly push-to-talk spend** in Codex.

The tray's **Usage & cost** opens a content-free monthly report. Tracking starts
with this version; previous usage is not reconstructed. The independent SQLite
ledger lives beside the runtime log as `usage.db` (override with
`PUSH_TO_TALK_USAGE_DB_PATH`). Deleting transcript history does not delete usage.
Run `python usage_tracking.py --month YYYY-MM` to inspect another calendar month.

Published rates checked 2026-10-03: GPT Transcribe US$0.0045/minute, GPT Live
Transcribe US$0.017/minute. Successful transcription requests use submitted audio
duration (or the recorded API's reported duration). Tidy/Fun and selected-text
rewrites use reported input, cached-input and output tokens at saved model rates.
Sources: [pricing](https://developers.openai.com/api/docs/pricing),
[Transcribe](https://developers.openai.com/api/docs/models/gpt-transcribe),
[Live Transcribe](https://developers.openai.com/api/docs/models/gpt-live-transcribe).

These are USD estimates, not invoices: tax, currency conversion, credits and
SDK/provider retries are excluded. Failed, cancelled, crashed, unsupported-model
and missing-token requests remain explicitly unpriced, never silently free.
Reports include a hypothetical live-to-recorded-model comparison. Price snapshots
are saved per request; updating rates does not rewrite previous estimates.
Ledger errors are logged and do not prevent dictation. No transcript, prompt,
audio or API key is stored in the usage ledger.

## Overlapping Capture Feedback

Recording retains the red inner cursor ring (blue for system audio). Previous
jobs occupy a separate outer orange orbit; rewriting turns that orbit magenta.
Small trailing pips indicate additional queued jobs. Each successful delivered
job closes into a green ring, expands with eight short ticks, then fades over
560 ms while recording continues unchanged. Failed jobs use an amber fracture,
not the green completion. Silent/discarded results fade quietly.

The native cursor surface is 96 x 96, supersampled at 4x and targeting 120 Hz.
The existing tray colors, capture shortcuts, output ordering and clipboard
behavior are unchanged. Use tray **Restart** after updating to load the changes;
finish any active recording/transcription first.

## Rewrite Comparison

After a successful Tidy/Fun rewrite, the processed version is still preferred
and pasted automatically. A non-activating comparison popup shows Processed and
Raw together. It lasts six seconds (five fully visible, one fading); hovering
holds it open, leaving starts a one-second fade, and re-entering restores opacity.
Use raw switches the inserted text back; Use processed switches it forward again.
Raw and processed remain available in Transcript history after the popup closes.
Selected-text Tidy also shows the comparison after successful replacement.

Replacement is conservative: Windows UI Automation must verify the exact field,
unchanged surrounding text, inserted text and caret. Unsupported editors, moved
focus/caret, further edits and clipboard-only delivery
use Copy raw instead. The popup never blindly sends Undo or deletes a character
count. It never sends Enter. Existing capture, paste ordering and archive behavior
remain unchanged. Some editors, including Electron apps with accessibility
disabled, may only support copying; physical Codex-editor acceptance is pending.

The optional UI lives in a separate helper process, started only for rewrites.
Accessibility capture waits at most 250 ms; a stalled helper is stopped and
can recover independently of recording. A shared Windows output mutex serializes
regular dictation output with popup replacements. No transcript is placed on
the command line or in popup logs/temp files; IPC is in-memory and bounded.
`comtypes` is the lightweight Windows-only UI Automation dependency. Set
`PUSH_TO_TALK_REWRITE_REVIEW=0` before launch to disable the popup without disabling
rewrites. Helper health events are in `diagnostics/app.events.jsonl` under
`rewrite_review`; they contain only allowlisted state metadata, not text.

Load the update with tray Restart when convenient. The running app is deliberately
not restarted during implementation or verification.


### Silent scheduled recovery (2026-10-03)

Task Scheduler starts `pythonw.exe readiness_task.pyw --python <pythonw.exe>`.
That windowless bootstrap runs the existing `readiness_task.ps1` with
`CREATE_NO_WINDOW` and `STARTUPINFO/SW_HIDE`, preserving lifecycle logs and exit
codes. Do not schedule PowerShell directly: `-WindowStyle Hidden` is processed
after Windows Terminal may already have appeared. The previous native window
trace captured exactly that visible Terminal startup while the package manager's
five-second scan children remained hidden.

Reinstall with `install_windows_readiness.ps1`; its task action uses the windowless
bootstrap. To update an existing installation without resetting triggers, change
only its action with `Set-ScheduledTask`, after exporting its XML. Existing app
and supervisor processes need not restart. Inspect `windows_readiness_status.ps1`
and `%LOCALAPPDATA%/PushToTalkRealtime/diagnostics/task.events.jsonl`; bootstrap
launch errors are metadata-only in `windowless-task-error.jsonl`. Disabling or
restoring the scheduled task follows the existing recovery instructions above.
