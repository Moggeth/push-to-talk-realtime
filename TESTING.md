# Testing (Plain Language)

Flat recordings: test_session_failure_recovery.py checks empty, zero and
constant signals while a prior job remains active. Synthetic transcription
tests must supply a varying PCM block when exercising the complete pipeline.

Startup tests must stub client warmup in main, not only tray_setup. Device
initialization now runs there, so isolate it when checking shutdown messages.
LiveSession tests cover cancellation before startup and propagation of worker
errors. Check the SDK connection limits separately from response timeouts.

Capture: verify the release wake-up clears between sessions, PCM duration
and RMS match in live and recorded modes, live retains no second PCM list,
and WAV bytes match the original signed samples. Use a synthetic consumer
when measuring buffer allocations; this excludes network and device buffers.

Editor helper: a local no-target IPC probe measured 626 ms on cold start
versus 31 ms warm with polling. A helper started only at paste could exceed
the 250 ms budget on every retry. Prewarm after capture starts, dispatch
on demand, never cache the caret. Test stale process replies, missing anchors
and request cleanup in test_rewrite_review.py and test_insertion_formatting.py.

Run `pytest -vv tests/test_session_latency.py tests/test_live_transcription.py`.
Check true PCM zero versus one nonzero sample, missing audio, signed PCM
minimum, ledger failures, nested worker isolation, early exits and truncated
rotated logs. Exceptions now also set trace_failed. Use PowerShell-compatible
`rg -g "*.py" pattern tests` rather than a wildcard in the directory argument.
Do not infer silence or API latency from an empty result: both initial
December 13 empty responses were first sessions after launch, with several
seconds before ledger start. The old SDK timer did not cover that wait.
Use the v2 setup, warmup and ledger timings to distinguish them.

Magic: run `pytest -vv tests/test_magic_reveal.py tests/test_settings_window.py`.
The native test uses a synthetic bitmap and offscreen layered window.
`python tests/manual_magic_preview.py` renders output/magic-preview.gif
without clipboard, desktop sampling or API calls. Check that unrevealed
letters have no faint antialiasing pixels; mask the pending line suffix,
not just high-contrast columns. Mocked paste callbacks must accept the
release-time insertion_mode keyword, including rewrite failures.
On Windows, enable Magic, dictate into a plain editor and a Codex draft,
check undo once, type during reveal and test a focus change. Confirm a
single insertion even if the editor declines accessibility. Disable Magic
and verify the ordinary paste path. This interactive check is manual.

test_recording_modes.py checks the default Casual shortcut, release-time
snapshot across overlapping dictations, prior mode restoration and opt-out.

Silk: test_cursor_overlap.py checks radius, angle and estimated extent during
handoff, completion from the last rendered arc and label-only feedback.
Subtract consecutive entry sweeps before adding to phase: adding first caused
roundoff drift on zero-time reversals. A raster test measures centerlines through entry,
settled and outer-ring radii, with subpixel displacement and varying stroke
widths. Run the cursor, overlap and transcription-progress tests together.

Short-clip diagnostics: `tests/test_session_latency.py` checks model/duration
grouping, ratio arithmetic, scope isolation, redaction and failed-stage timing.

Motion Studio: `pytest -vv tests/test_motion_studio.py` checks the release
handoff and renders each concept/mode at actual size. Compare on light and
dark backgrounds in the standalone app; no live recording is required.

Cursor feedback tests check that narrow labels fit and reuse their font.
Insertion boundary cases cover abbreviations immediately before a full stop.

Casual insertion tests cover lowercase output, multiple sentences, decimal and
domain dots, quoted endings, question marks, bullet layout and mid-sentence spacing.

Context audit: `tests/test_insertion_boundaries.py` covers marker-only fields,
joiners in words, indented lists, quoted replacements, protected abbreviations,
and closing punctuation. Seven examples failed before the fixes. The examples
are synthetic: they do not identify which character caused an earlier live failure.

The full timing queue test verifies all 512 rows after shutdown. Individual
commits exceeded five seconds in previous full runs even outside OneDrive.
Drain an existing backlog in one bounded transaction; don't extend the timeout.

## Paste and punctuation regressions

Mock both copy and readback when testing shortcut paste. The late-change
test in test_rich_clipboard.py covers ordinary and bullet dictation: if
clipboard text changes during the delay, neither may send the shortcut.
test_insertion_formatting.py checks spacing around straight quotes and
non-ASCII names (Noël previously matched the opener "No"; André did not).
test_text_processing.py checks terminal punctuation inside quotes and brackets.

## Blank-Field Context Diagnostics (2026-10-20)

`tests/test_context_diagnostics.py` checks NUL, zero-width space, joiners, BOM and
object-placeholder boundaries; distinguishes removed from retained markers; and
verifies durable shape events contain no surrounding content. The serializer
independently rejects visible character codepoints, invalid numbers and booleans.
Existing insertion/helper tests cover scope and propagation through the output
pipeline. Tests use synthetic ranges and never inject desktop input.

For a real recurrence, note the approximate time, application, visibly blank vs
selected-word state, and whether the caret moved during dictation. Match the
`insertion_decision` and `insertion_output` by run ID and insertion ID. Version 2
adds raw boundary category and invisible marker codepoint, normalized and current
paragraph lengths, word-presence flags, and caret-at-editor-edge flags. These
distinguish provider markers from scoped text without collecting text itself.
Source hashes identify the loaded instrumentation. Tray Restart is required.

## Consecutive Sentence Spacing (2026-10-16)

Runtime events showed a first insertion with before_length=0, after_boundary=newline
and added_trailing_space=false, followed by outside_editor context fallback.
The first formatter dropped the configured space because of the editor newline;
the next fallback could not infer a leading space. No surrounding text was read.

Tests reproduce that sequence both at the string-formatting level and through two
mocked native-output/clipboard-shortcut preparations, asserting the complete result
`This is one sentence. This is the next sentence. `. Additional cases cover a
nonempty unfinished field, healthy context repairing a missing prior separator,
CR/LF/Unicode paragraph markers, None/Space/Newline suffix choices and explicit
Insert. Two existing expectations now correctly retain Auto's end-of-field space.

Four of five initial regression cases failed before the fix; one existing leading
space repair case already passed. Final affected suite: 305 passed in 7.71 seconds.
Ruff lint and format pass for 76 files. No real clipboard writes, desktop control,
API requests or app restart were performed. Activate through the usual tray Restart.

## Four Exact Insertion Regressions (2026-10-16)

Five exact-example tests (including straight/curly apostrophes) were run before
the fix and all failed, reproducing the four reported review findings. They now
assert complete sentences, not just output invariants:

- Selecting ` good ` in `A good result.` and dictating `Better.` produces
  `A better result.` through the synthetic native reader and formatter.
- A selected lowercase word replaced by `Don't.` in `We ... continue.` produces
  `We don't continue.`; the curly apostrophe variant behaves identically.
- `We met Dr. | yesterday.` plus `Smith.` produces `We met Dr. Smith yesterday.`.
- `Examples include |, followed by more.` plus `API, e.g.` produces
  `Examples include API, e.g., followed by more.`.

Additional guards cover independent leading/trailing separator restoration,
strict IPC booleans, titles, pronoun-I contractions/acronyms, genuine sentence
boundaries, ordinary duplicate full stops, abbreviations, dotted initials and
ellipses. Full verification: 610 passed in 34.46 seconds; Ruff lint/format pass
for 76 Python files. No live editor input, clipboard writes or app restart.

## Editor Scope Compatibility and Phrase Replacement (2026-10-16)

Runtime decision events confirmed context_status=unscoped and fallback to
standalone during the user's failing tests. New synthetic regressions accept an
internal editor text node through a bounded parent walk and narrow inherited
page patterns through RangeFromChild, while the existing unscoped-page rejection
and empty-editor clamping tests continue to pass. Phrase replacement tests cover
unknown opening words, retained I/acronyms, restored separators, mid-sentence
terminal punctuation removal and sentence-initial capitalization.

265 insertion/app/helper/shutdown tests passed in 1.53 seconds. Ruff lint and
format pass for 76 files. A metadata-only native scope probe was unavailable
because the then-focused element did not supply a usable text selection; actual
editor acceptance of the repaired scope paths still needs user testing after
tray Restart. The probe did not read text, names or clipboard contents.

## Selected Word Case (2026-10-16)

Selection-to-formatting regressions exercise `That is a [good ]result.` replaced
with `Better.` using no selected space, ordinary selected space, and selected
non-breaking space. All produce `That is a better result.`. Tests cover sentence
starts, end-of-field whitespace restoration, I/acronyms, unselected names,
multiword selection refusal and strict boolean IPC round-trips. No selected text
is included in helper responses or diagnostics; only two classification flags.

Selection/helper/diagnostic suite: 126 passed in 5.94 seconds. Follow-up insertion,
app and punctuation suite: 179 passed in 1.11 seconds (overlapping suites).
Ruff lint/format pass for 76 files. No running-app restart or live editor input.

## Insertion Scope and Decision Audit (2026-10-16)

`tests/test_insertion_audit.py` adds 45 blank-paragraph combinations, sentence and
opening-boundary examples, and a 1,890-case matrix over modes, preceding/following
context, suffix settings and transcript types. Synthetic provider tests reproduce
range expansion into text outside a blank editor and verify scope clamping,
page-wide pattern refusal, read-only/document editability checks, moved selection
rejection and outside-editor selection refusal. Existing integration tests also
assert real decision/output diagnostic calls. Logger tests verify durable matching
IDs while rejecting synthetic surrounding text and titles.

Full suite: 568 passed in 32.94 seconds. After the final diagnostic case-category
addition, 107 insertion/diagnostic tests passed in 5.95 seconds. Ruff lint and
format checks pass. The synthetic matrix is a finite boundary audit, not proof
of all possible grammar or native accessibility-provider behavior. No live editor
text reads, clipboard writes, pointer control or app restart were used.

For a recurrence, inspect structured `insertion_decision` and `insertion_output`
events by `run_id` + `insertion_id` in the rotated app.events.jsonl files. They
include context_status (ok, unscoped, not_editable, outside_editor, caret_changed,
timeout, etc.), numeric control type, character counts, blank/boundary categories,
input/output case categories and transformation flags. These separate provider
context errors from formatting decisions and a lowercase input transcription.
The previous legacy `[Insertion]` log used a sanitizing sink and discarded these
details; it cannot retrospectively explain the user's prior examples.

## Auto Terminal Punctuation (2026-10-16)

Regression cases reproduce visually empty UIA context containing zero-width
spaces, word joiners, BOM markers and object replacement characters. These must
choose standalone formatting and retain the final full stop. Auto continuation
at the end of text preserves full stops, question marks and exclamation marks,
including when only whitespace/anchors follow. Real mid-sentence splices and
explicit Insert fragment formatting retain their existing behavior.

179 insertion/text-processing/app tests passed in 1.24 seconds (command 1.837 s).
No desktop automation, live editor reads, clipboard writes or app restart.
The code reproductions establish the failure modes; the user's actual editor
context was not captured, so its precise trigger is not confirmed.

## Local Insertion (2026-10-15)

`tests/test_insertion_formatting.py` covers the reported mid-sentence example,
left/right word spacing, adjacent punctuation, names, acronyms, I, decimals,
abbreviations, ellipses, empty documents, paragraph boundaries, explicit modes,
unavailable-context fallback, and unchanged bullet semantics. Synthetic UIA
ranges verify 256-character limits, selection preservation, protected/changed
target refusal, IPC timeout cleanup, malformed response bounds and actual output
preparation. Settings persist the selected mode with Auto as the missing-key
default. Pixel tests and a rendered contact sheet verify that decision labels
fit inside the fixed cursor surface. Rewrite comparison receives the formatted
output and a raw alternative prepared using the same insertion plan.

Final verification: 503 tests passed in 34.27 seconds. Ruff lint and format pass
for 75 Python files. Initial focused tests had two expected schema/menu assertion
failures; expectations now include the new preference and choices. Updated
integration subset: 186 passed in 1.93 seconds; final insertion subset: 26 passed
in 1.06 seconds. No live user text, actual clipboard, desktop automation, API
calls or running-app restart were used for this feature. Native editor acceptance
still needs ordinary user testing after tray Restart. Rendering fixture is
`logs/insertion-feedback-preview.png` (ignored runtime output).

## Bullet Feedback (2026-10-15)

Font-independent pixel tests cover all three dots, opacity, mode crossfade and
snapshot propagation. Gesture tests verify on/off haptic notifications and no
notification for rejected gestures. Haptic tests fake the pipe/subprocess and
cover exact commands, handle cleanup on read failure, timeouts, a busy worker,
thread startup failure and unsupported platforms. Focused suite: 53 passed in
1.49 seconds. A live, explicit 45 ms pulse received an OK response from this
machine's X1 API; perceived strength still needs user acceptance. Full regression:
477 passed in 36.08 seconds; Ruff lint and format checks pass (73 files). No desktop
control, pointer movement, clipboard changes or running-app restart.

Activate with the normal tray Restart. If vibration is absent, check X1's
**Enable X1 API** option and restart X1, not the dictation audio stack. Missing
X1 is intentionally nonfatal. Native pipe calls run in a short-lived helper so
even an unresponsive pipe cannot hold the gesture/recording thread.

## Robustness Pass (2026-10-04)

Timing-worker regression tests cover a full queue during shutdown, dead-worker
enqueue prevention, explicit SQLite closure, restart without duplicate samples,
thread-start failure, invalid clock values, and estimate/observation failures in
both recorded and live finalization. Optional timing failures must never discard
the transcript. Focused suite: 35 passed in 3.10 seconds.

`tests/test_shutdown_and_helper_recovery.py` reproduces queued output at shutdown,
shutdown between grant/paste, helper replacement during close, stale reader
responses, malformed protocol data and process-bound sends. Shutdown wakes output
waiters and stops late pastes; old helper callbacks cannot terminate new helpers.
Combined helper/app suite: 158 passed in 1.24 seconds.

Clipboard tests also cover invalid allocator padding after a valid UTF-16
terminator and a clipboard change during the paste delay. Full final verification:
470 tests passed in 31.57 seconds; `ruff check .` and `ruff format --check .` pass
for all 71 Python files. Four tracked bytecode files were removed from the index
without deleting local copies. No live desktop/audio/API testing or restart.

## Rich Bullet Clipboard (2026-10-03)

`tests/test_rich_clipboard.py` validates semantic list markup, escaped transcript
content, UTF-8 byte offsets for accents/emoji/CJK, bounded clipboard retries,
unchanged plain-text fallback, changed-clipboard refusal, native memory transfer
and failure cleanup, rich-paste routing and changed-foreground refusal. All native
clipboard dependencies are fakes; no user's clipboard or desktop is touched.
The full suite passed 442 tests in 28.92 s. A subsequent changed-clipboard guard
passed the 60-test clipboard/gesture/diagnostics subset in 3.29 s. Ruff passes.

Actual Codex paste acceptance, consecutive-item layout and native Win32 clipboard
behavior are not established by these headless tests. After normal tray Restart,
try two bullet dictations in an empty draft and confirm actual list markers rather
than hyphens. If the editor strips HTML, do not automatically fall back to synthetic
Enter or blind list-toggle shortcuts; inspect its paste behavior first.

## Mouse Gesture and Bullet Dictation (2026-10-03)

`tests/test_mouse_gestures.py` uses synthetic coordinates only. It checks four-leg
recognition, long stationary lead-in, cooldown/rearm, jitter/drag/horizontal/slow
rejection, session boundaries, no inactive pointer reads, recovery from sampling
errors, held-key gating, release/stale-session rejection, Shift release, saved
disable setting, per-capture mode latching, and bullet clipboard formatting.
Existing app tests cover menu/settings integration and output fallback behavior.
All pointer/input/clipboard test dependencies are mocked or dummy backends.
Raw transcript archival and rewrite behavior are unchanged; bullets affect output
formatting, not raw text. No Enter injection was added.

Full workspace suite passed 424 tests in 28.41 seconds before final diagnostic-only
additions. Follow-up gesture/app/diagnostic regression: 178 passed in 4.93 seconds.
Physical gesture feel and target-editor paste interpretation need normal user
validation after tray Restart. No Computer Use or app restart was performed.

## Learned Transcription Progress (2026-10-03)

`tests/test_transcription_progress.py` covers model/engine isolation, cold starts,
length-sensitive estimates, outliers, unstable history, recency, expiry, invalid
durations, bounded memory, SQLite roundtrip and corrupt-file isolation. Rendering
tests cover Raw/Tidy/Fun, monotonic fill, traveler continuity, and the independent
outer orange ring during recording. Synthetic orchestration tests check recorded
and live timing boundaries: rewrite time and empty results never train the model.
Regression protection includes selecting recent rather than fastest samples when
many recordings have identical lengths.

Run `pytest -vv tests/test_transcription_progress.py tests/test_cursor_indicator.py`.
Full suite: 397 passed in 28.22 seconds; touched Python files pass Ruff lint/format.
No desktop automation, live recording or paid API request is needed. Native visual
acceptance and real-world predictive accuracy remain to be observed during normal
use; synthetic tests do not establish either. The running app was not restarted.

## Content-free lifecycle diagnostics (2026-10-02)

`test_runtime_diagnostics.py` verifies strict payload omission (including provider
exception messages and multiline text), sanitized stack locations, bounded rotation,
unclean versus deliberate previous exits, corrupt-record handling, stale/mismatched
health, busy versus listener-down state, logging failure isolation, supervisor launch
failure/native-like exit/retry events, duplicate launch events, native stack dumps
without variable contents, and real PowerShell wrapper cold/normal/abnormal exits.
The Windows support report test reads a synthetic manager log containing a secret
sentinel and asserts it preserves only failure/exit metadata. No mic/API recording,
clipboard access or injected hotkey is used. The wrapper test prints sentinels to
both stdout and stderr and proves they are drained without appearing in diagnostics.

Run this with the existing supervisor/readiness/app/start-script regression suites.
Use an isolated workspace --basetemp and -p no:cacheprovider when cache ACLs differ.
Initial tests found duplicate heartbeat keys, a test asserting against its own
function name, and a Windows PowerShell default-parameter $PSScriptRoot issue;
resolve script-relative defaults in the body. A further real-child test found
Get-FileHash missing in a nested PowerShell session despite working interactively.
The bootstrap now computes hashes with .NET SHA256, avoiding that module dependency.
These failures were resolved before installation. Do not infer success from only
the cold-path test: exercise both executable-present and executable-missing paths.

Keep native log handles open until faulthandler is disabled. Do not rotate an open
native descriptor; startup rotation occurs before installation. Native stack dumps
contain locations, not source lines or locals (Python faulthandler documentation).
No forced native crash is required to verify the stack output format.

Live deployment must preserve the app PID while replacing only supervision. Verify
outer task/Python run correlation, app-health unknown for old app code, and an
injected supervisor-only failure yielding task python_exited plus a replacement
supervisor previous_run_unclosed event. App heartbeat/privacy activation remains
pending until a separately approved app restart. Health is not a queue-drained lease.

## Windows readiness recovery (2026-10-02)

`tests/test_windows_readiness.py` checks orphan adoption without interruption,
duplicate supervisor exclusion, real mutex release on process death, synthetic
supervisor death followed by adoption and child crash recovery, fail-closed app
mutex errors, durable bootstrap exceptions, task-aware startup toggles, and no idle
microphone startup with pre-roll disabled. Fixtures use unique kernel object names
and temporary paths; they do not control the live app, hotkeys, clipboard or mic.
Combined lifecycle/audio/session/startup/supervisor regression: 186 passed in 4.64 s.
Ruff check and format check passed for all changed Python files.

Use a fresh workspace `--basetemp` on this machine: the shared pytest temp folder
may reject sandbox access. One cache warning occurred under an existing copied
pytest cache; it did not affect assertions. Initial synthetic process termination
with taskkill could not terminate the fixture in the sandbox; the corrected fixture
signals its own child to `os._exit(7)`, testing abrupt failure without host process
enumeration. Copied bytecode can display old source paths in pytest; sources under
the selected worktree still execute. If the execution transport disconnects,
reconnect before assuming the app or test failed.

Live acceptance must export/inspect the registered task, confirm interactive limited
user, logon and unlimited one-minute trigger, PT0S execution limit, IgnoreNew and
battery-safe settings. Terminate only the supervisor PID and observe a new task
supervisor monitoring the unchanged app PID. Do not kill an active dictation process,
reboot, log off, inject a hotkey or test the microphone for this check. A synthetic
task may test fresh launch/crash recovery without importing audio/GUI code.

Limits: process and synthetic tests do not prove physical microphone/API/hotkey
end-to-end behavior, a real next logon, or recovery from an entirely frozen app.

This project has quick automated checks plus a manual checklist for the audio
and tray behavior. The automated checks are meant to be fast and verbose.

## Automated checks (run these every time)

1) Lint (Ruff)

```
ruff check .
```

Expected result:
- If clean: a short "All checks passed" message.
- If not: a list of rule codes + file/line so you can fix them.

2) Format check (Ruff)

```
ruff format --check .
```

Expected result:
- If formatted: "All files are formatted".
- If not: file names + a diff of what Ruff would change.

3) Unit tests (Pytest, verbose)

```
pytest -vv
```

Expected result:
- Each test name shows up as `PASSED`.
- Final summary looks like `77 passed in X.XXs` (or higher as coverage grows).

4) Coverage gate (matches the Linux CI quality job)

```
pytest -vv --cov --cov-report=term-missing
```

Expected result:
- A coverage table is printed.
- Total coverage stays at or above `70%`.

CI now runs:
- A Linux quality job on Python 3.12 for Ruff + the coverage gate.
- Compatibility pytest jobs on Ubuntu, Windows, and macOS using Python 3.11.
- Dummy `pynput`/`pystray` backends so headless CI can still import and test the app logic.

## Unit tests included (what they validate)

  - App orchestration and state helpers:
  - Device descriptor resolution, fallback device picking, and device list refresh.
  - Clipboard paste flow, work-log append behavior, and tray status updates.
  - Keyboard and mouse hotkey press/release transitions, double-tap work-log handling, and toggle mode stop behavior.
  - First-press startup race handling: a release that arrives while a session is still starting is remembered and stops the new recording cleanly.
  - Persisted dictation hotkey kind/tokens, GPT Live default, archived GPT-4o/Whisper model migration to GPT Transcribe, checkout-to-user-data settings migration, default-on transcript history, startup toggle helpers, hotkey capture helper parsing, tray restart/quit actions, grouped menu hierarchy and bounded active-value labels, tray startup/shutdown, and `main()` bootstrap wiring.
  - GPT Live Transcribe session configuration, 16-to-24 kHz audio streaming, append/commit ordering, completed transcript reconciliation, and structured API errors.
  - Direct transcription-engine contracts, including recorded request payloads and realtime websocket events; tests do not rely on forwarding functions in the tray module.
  - Warm microphone stream lifecycle, bounded pre-roll ordering, stale-callback detection, automatic reopen, first-audio measurement, and static realtime finalizing visuals.
  - GPT post-processing model/profile persistence, tray controls, custom instruction loading, Responses API payloads, blank-input handling, raw-transcript fallback on API failure, reference-counted processing state, target-dominant color transitions, and distinct activity animation frames.
  - Always-on SQLite transcript storage, raw-before-GPT ordering, finalization and failure status, search, deletion, HTML escaping, loopback browser requests, deletion-token validation, and browser shutdown.
  - Single-instance startup guard, hotkey-listener watchdog restart, and delayed restart helper behavior.
  - Shared session lifecycle cleanup for pending starts, aborted capture, normal completion, and ordered transcript delivery.
  - Recorder shutdown failure recovery, abandoned output-slot advancement, bounded output waits, and late-result rejection.

- `test_apply_punctuation_options_normalize_capitalize_terminal`
  - Input: `"  hello   world  "`
  - Expected: `"Hello world."`
  - Logic: whitespace normalized, first letter capitalized, terminal period added.

- `test_apply_punctuation_options_trims_spaces_before_newline`
  - Input: `"First sentence. \nSecond sentence."`
  - Expected: `"First sentence.\nSecond sentence."`
  - Logic: no trailing space before the line break.

- `test_apply_punctuation_options_keeps_terminal_punct`
  - Input: `"Already!"`
  - Expected: `"Already!"`
  - Logic: do not add an extra period.

- `test_apply_punctuation_options_empty_input`
  - Input: `""`
  - Expected: `""`
  - Logic: empty input short-circuits cleanly.

- `test_prepare_clipboard_text_suffix_space_only_at_end`
  - Input: `"First sentence. \nSecond sentence."`
  - Expected: `"First sentence.\nSecond sentence. "`
  - Logic: only one trailing space, at the very end.

- `test_prepare_clipboard_text_terminal_punctuation_with_space_suffix`
  - Input: `"first sentence second sentence"`
  - Expected: `"first sentence second sentence. "`
  - Logic: enforce terminal punctuation and keep exactly one trailing space.

- `test_prepare_clipboard_text_suffix_newline`
  - Input: `"Hello"`
  - Expected: `"Hello\n"`
  - Logic: newline suffix appends once.

- `test_prepare_clipboard_text_suffix_none`
  - Input: `"Hello"`
  - Expected: `"Hello"`
  - Logic: no suffix added.

- `test_prepare_clipboard_text_empty_input`
  - Input: `"   "`
  - Expected: `""`
  - Logic: empty/whitespace input yields empty output.

- `test_get_paste_modifier_uses_ctrl_on_linux`
  - Input: `"Linux"`
  - Expected: `Key.ctrl`
  - Logic: Linux paste uses `Ctrl+V`, without the root-only `keyboard` package.

- `test_supports_foreground_console_detection_only_on_windows`
  - Input: `"Windows"`, `"Linux"`, `"Darwin"`
  - Expected: `True`, `False`, `False`
  - Logic: the global spacebar shortcut only runs where console foreground
    detection is actually supported.

- `test_get_paste_modifier_uses_ctrl_on_windows`
  - Input: `"Windows"`
  - Expected: `Key.ctrl`
  - Logic: Windows paste keeps using `Ctrl+V`.

- `test_get_paste_modifier_uses_cmd_on_macos`
  - Input: `"Darwin"`
  - Expected: `Key.cmd`
  - Logic: macOS paste uses `Cmd+V`.

- `test_send_paste_shortcut_presses_modifier_then_v`
  - Input: fake controller
  - Expected: modifier pressed, `v` pressed/released, modifier released
  - Logic: the app sends one paste chord in the right order.

## Manual tests (audio + tray behavior)

1) Startup
- Run: `python .\push_to_talk_realtime.py`
- Expected: a tray icon appears and the console prints the ready message after the hotkey listener is active.
- Expected: `push_to_talk_realtime.log` is created in the repo root.

2) Dictation hotkey (F13 by default)
- Hold the mouse button remapped to F13, speak one sentence, release.
- Expected: beep on start/stop (if enabled), a transcript appears, and the text
  pastes into the active app.
- While transcription is processing after key release, non-AppIndicator backends update the tray icon.
- On Ubuntu/AppIndicator, the tray icon stays static for stability and the status change is written to `push_to_talk_realtime.log`.
- Immediately after launch, do one short hold/release. Expected: the release is honored even if the audio session is still starting.
- After a fresh Windows login, wait at least 90 seconds and then press F13 once. Expected: the service has rebound the listener after startup and dictation begins without manually restarting the tray.
- Speak immediately as F13 is pressed. Expected: the opening syllable is retained, and the log records `[Capture metrics]` with stream-ready, first-audio, and pre-roll timings.
- Leave the app running through a microphone disconnect, sleep/wake, or device reset. Expected: the log records `[Audio] Warm microphone stream is inactive or stale; reopening it.` and subsequent captures contain audio.
- Expected: tray animation and hotkey-listener recovery remain responsive while the microphone watchdog is attempting a slow or failing reopen.

3) Set Hotkey dialog
- Open `Shortcuts & startup`, click `Dictation: <current>...`, press a key or combo, confirm the drafted label looks right, then click `Accept`.
- Expected: the tray menu immediately shows the new dictation hotkey.
- Expected: the hotkey only starts dictation when the drafted keys are the only keys being held, except for `Shift + hotkey` system-audio capture.

4) Streaming recognition (GPT Live Transcribe)
- In the tray menu, open `Transcription: <current>` and select `GPT Live Transcribe`.
- Hold the mouse button remapped to F13 and speak 1-2 sentences.
- Expected: no partial text is typed. Release F13 to paste the final result once.
- Expected: logs identify `gpt-live-transcribe`; no fallback model or local chunking path appears.
- Expected: releasing F13 sends one explicit audio-buffer commit. Output order tests cover missing workers, ready peers, active writers and late completions.
- Expected: after release, any brief server reconciliation uses a static orange finalizing icon rather than the spinning orange recorded-transcription waveform.
- Interrupt connectivity during a live capture. Expected: the worker exits after the bounded ready/final deadline and cancellation grace period, with no recorded-model fallback and no lingering realtime thread.
- If a deliberately constrained `REALTIME_AUDIO_QUEUE_MAX_CHUNKS` overflows, expected: the dropped 40 ms chunk count is written to the log after capture.

5) Shared input device menu
- Open the tray menu, choose `Audio input: <current>`, then select a different microphone/input.
- Expected: both normal dictation and work-log capture switch to the same selected device.

6) System audio dictation
- Start playing a video or song.
- Hold `Shift + F13` while the audio is playing, then release.
- Expected: on Windows, the app captures the active system output loopback instead of the microphone and transcribes that audio on release.
- Expected: on non-AppIndicator tray backends, the tray icon is blue while system audio is recording instead of the normal red microphone recording color.
- Expected: if `Shift` is released before `F13`, the icon stays blue and system-audio recording continues until `F13` is released.
- If the default output is not the target, set `SYSTEM_AUDIO_DEVICE` to a speakers/headphones name fragment. If loopback is unavailable, set it to a Stereo Mix-style input name or index.

7) Linux non-root paste path
- Run the app as a regular user on Linux, hold F13, speak a short phrase, release.
- Expected: no `ImportError: You must be root to use this library on linux.`
- If the target app does not accept simulated paste, expected fallback: the app
  logs that the transcript stayed on the clipboard instead of crashing.

8) Multi-sentence spacing (your request)
- Hold F13, speak 3-5 sentences with clear full stops, release.
- Expected: the pasted text has normal spacing between sentences, and only a
  single trailing space at the very end (no extra spaces at line breaks).

9) Punctuation toggles
- Toggle "Ensure terminal punctuation", "Capitalize first letter", and
  "Normalize whitespace" from `Text output`.
- Expected: dictation + work log reflect the settings on the next run.

10) Unified transcription selector
- Open `Transcription: <current>` and switch between GPT Live Transcribe and GPT Transcribe.
- Expected: selecting any recorded model switches to record-then-paste and uses that model on the next dictation.
- Expected: selecting GPT Live Transcribe switches to streaming with no automatic recorded-model fallback.

11) Engine preference persistence
- Select GPT Live Transcribe, exit app, and relaunch it.
- Expected: the tray still shows GPT Live Transcribe selected.
- Then select GPT Transcribe, relaunch again, and confirm it remains selected in recorded mode.
- Update or replace the repository checkout and relaunch.
- Expected: the previous selection is retained from the platform user-data settings file.

12) Dictation hotkey persistence
- Use `Set Hotkey...` to save a new dictation key or combo, exit the app, relaunch it.
- Expected: the tray still shows the saved dictation hotkey and it works without reconfiguration.

13) Transcript history (default on)
- Dictate once with the normal dictation hotkey, then open the history file from the tray.
- Expected: a new line is appended with a full date/time stamp and a `[Dictation]` tag.
- In `History`, toggle `Save legacy text log` off, dictate again, and confirm no new dictation history line is added.

14) Work log hotkey (disabled by default; configure F16 for this test)
- Hold F16 for at least ~0.25s, speak a short sentence, release.
- Expected: a new timestamped line appears in `work_log.txt` with a `[Work log]` tag.

15) Mute monitor (optional)
- Enable `Text & behavior` -> `Mute monitor`, then start recording while silent.
- Expected: after ~1.5s, a "Muted?" hint appears in the console/tray tooltip.

16) Device hot-swap fallback
- While the app is running, unplug and replug the USB mic, then press F13.
- Expected: no crash; the console logs a retry/fallback message and recording
  continues or exits cleanly if no input device is available.

17) Work log double-tap
- Double-tap F16 while idle.
- Expected: `work_log.txt` opens and no new recording starts.

18) Overlap while transcribing
- Dictate once with F13, release, then press F13 again before the first transcript finishes.
- Expected: the second recording starts immediately.
- Expected: both transcripts still appear, and they paste in the order the recordings were made.

19) GPT transcript post-processing

- Under `Cleanup settings`, select `Clean up speech` from Instructions and choose a model, then enable the root `GPT cleanup` checkbox.
- Dictate a sentence with filler words or a false start, then release the hotkey.
- Expected: the final pasted text is revised according to the selected instructions; the recording behavior is unchanged.
- Expected: after orange transcription begins, the tray icon changes to an animated magenta while GPT revises the text, then returns to green when output finishes. The tooltip says `Post-processing` when tooltips are enabled.
- Expected: each color change is recognizable on its first frame and settles smoothly within the next two frames; orange shows a moving waveform and magenta shows a subtly pulsing sparkle inside the orbit.
- Switch to `Custom instructions`, open the custom instructions file, add a small rule such as preserving a product name exactly, save it, and dictate again.
- Expected: the next result uses the edited instruction without restarting the tray app.
- Temporarily disconnect the network and dictate again.
- Expected: the post-processing failure is logged and the original transcript is still pasted instead of being lost.
- With GPT Live Transcribe selected, cleanup pastes the revised final text after release.

20) Raw transcript archive and browser

- Capture one normal dictation and one `Shift + F13` system-audio dictation, with GPT post-processing enabled for at least one of them.
- Open `Open transcript browser` from the tray.
- Expected: the browser opens on a `127.0.0.1` address and shows each capture with raw and final text side by side, source/model metadata, and processing status.
- Search for a phrase from either raw or final text.
- Expected: matching entries remain visible.
- Delete one entry.
- Expected: it disappears after the redirect and remains gone after closing and reopening the browser.
- Disable `History` -> `Save legacy text log`, dictate again, and reopen the browser.
- Expected: the new raw/final entry is still archived because the toggle controls only `work_log.txt`.

21) Run on startup toggle
- Open `Shortcuts & startup` -> `Run at login`.
- Expected on Linux: a user systemd service is written/enabled for the current checkout and starts immediately.
- Expected on Windows/macOS: the platform startup artifact is created for the current checkout.
- Toggle it off again.
- Expected: the startup artifact is disabled or removed cleanly.

22) Tray restart and quit actions
- If running under the included user systemd service on Linux, click `Restart service` and `Quit` from the tray.
- Expected: `Restart service` restarts the service cleanly and the tray returns.
- Expected: the dictation hotkey still works after the restart without needing a second manual relaunch.
- Expected: `Quit` stops the service.
- If running the script directly instead of under systemd, `Restart` should relaunch `push_to_talk_realtime.py` and `Quit` should only close the current process.
- Start the app twice manually.
- Expected: the second launch exits without creating another tray icon or second global hotkey listener.

23) Starter script
- Run `python start_push_to_talk.py`.
- Expected on Linux with the user service installed: the command returns quickly and the service becomes active.
- Expected otherwise: the command returns quickly and a detached tray process keeps running after the terminal closes.
- For debugging, run `python start_push_to_talk.py --foreground`.

24) Mouse-side-button remap
- Map a spare mouse button to `F13`, relaunch the app, then hold that button and speak.
- Expected: dictation starts/stops cleanly and other apps do not react to the remapped mouse button.

25) Ubuntu tray interactivity
- On Ubuntu GNOME/Wayland, launch the app from `python start_push_to_talk.py`.
- Left-click or right-click the tray icon.
- Expected: the tray menu opens and root actions such as `GPT cleanup`, `Transcription`, `Restart`, and `Quit` are clickable.
- Expected: active transcription, audio input, and cleanup model appear in their submenu labels.
- Expected: GPT cleanup takes one click; selectors take two; low-frequency toggles are grouped by task.

26) Runtime logging
- Use dictation once, then inspect `%LOCALAPPDATA%\PushToTalkRealtime\push_to_talk_realtime.log` on Windows (or the documented platform runtime-data directory).
- Expected: each line has a timestamp and thread name.
- Expected: tray state changes, startup details, and any unhandled thread exception are written there.
- Expected: detached-launcher output is written to `push_to_talk_starter.log`, not appended by a second writer to the application log.
- Set `PUSH_TO_TALK_LOG_MAX_BYTES=65536`, generate enough log output to cross the threshold, and restart or continue using the app.
- Expected: `.1` through the configured backup count are retained and the active log continues accepting entries.

27) Runtime-data migration
- With the app stopped, place a legacy `work_log.txt` or test `transcripts.db` beside the script and ensure the corresponding runtime-data destination does not exist.
- Start the app once. Expected: the file moves to the platform runtime-data directory and the migration is logged.
- For the legacy app log, expected: older checkout lines are preserved before any new startup lines already written at the destination, and the checkout copy is removed.
- Expected: an explicit `WORK_LOG_PATH`, `PUSH_TO_TALK_TRANSCRIPT_DB_PATH`, `PUSH_TO_TALK_LOG_PATH`, or `OPENAI_POST_PROCESS_INSTRUCTIONS_PATH` prevents migration for that file.

Development note: after structural Python edits, run `ruff format` on the changed files as the final step after the last patch, then run `ruff check` and `ruff format --check`. This avoids repeating the import-order and wrapping-only failures seen during the runtime-path and watchdog extractions; behavioral tests had already passed in the first case, and the second check stopped before tests.

Microphone recovery regression checks (2026-09-20):
- `tests/test_session_failure_recovery.py` injects dependency, recorder-construction and recorder-start exceptions and verifies pending/active recording and output-slot recovery. It also checks monitor exit after shutdown, session replacement and inactive capture without relying on a key-release event.
- `tests/test_persistence_resilience.py` forces overlapping settings saves using events, checks malformed persisted boolean types, forces database setup failure, and sends malformed/oversized/non-UTF-8 and stalled requests to the loopback browser. These tests use temporary state and no API calls. The browser socket timeout must bound reads, not merely cap declared body length.
- Session tests must isolate `shutdown_event`. Adding the shutdown upload guard exposed an old test-order dependency: an earlier tray-exit test left the shared event set. Give each session test its own event rather than weakening production shutdown cancellation. Failed settings replacement must preserve the previous file unchanged.
- Native shortcut smoke tests require the actual Windows foreground HWND to match the test window before injecting keys. On 2026-09-20 Tk reported entry focus but Windows retained another foreground window, resulting in no field key events and failed Paste assertions. Topmost/focus_force and removing the tray's other hook did not resolve it. The test now checks the Win32 foreground directly and aborts without injection if activation is denied; rerun from an interactive foreground terminal, not by repeatedly retrying an inactive GUI test.
- `tests/test_audio_recovery.py` injects failed warm/normal stream starts, stop errors, a watchdog exception, pending capture startup, and a stale stream with an attached consumer. Verify close-before-retry, close-even-after-stop-failure, bounded retry, and preservation of the active recording token.
- When investigating restarts, filter runtime logs for audio/startup/capture metrics rather than dumping transcript text. Windows exposes each physical microphone through multiple host APIs; the number of device-list entries is not the number of physical microphones.
- Keep the readiness check and consumer attachment under the same capture lock. Background reopening must atomically refuse an attached consumer, even if the stream became stale between the watchdog's state check and acquisition of the stream lock.

For a new Python module, use `ruff check --fix <file>` before the final `ruff format`; formatting alone does not organize imports. The cursor-indicator check initially stopped on that mechanical distinction before tests ran.

Do not create a Tk root on a worker thread for this overlay. The first live smoke test rendered correctly but emitted `Tcl_AsyncDelete` during interpreter cleanup. The maintained implementation uses a native Win32 window and message loop in its worker thread, which starts and shuts down without Tcl thread ownership.

Do not use Win32 `SetTimer` for the high-refresh cursor animation. An 8 ms timer request measured only about 64 painted frames per second on this machine because USER timers were quantized. The paced native message loop with balanced `timeBeginPeriod(1)` / `timeEndPeriod(1)` calls measured 120.5 painted frames per second at the 120 Hz target.

The cursor overlay uses a 32-bit top-down DIB and `UpdateLayeredWindow` with premultiplied alpha. Render the artwork at 4x resolution and downsample with Lanczos; returning to GDI pens or color-key transparency restores visibly aliased one-bit edges. The supersampled alpha path retained a measured 120.0 frames per second on this machine.

Cursor activity transitions share one stateful phase accumulator. Recording-to-transcription changes must update color and speed targets without constructing a new animation or recomputing the angle from a new speed multiplier; either approach visibly teleports the traveler. Only a fully completed lifecycle resets the starting phase.

Threaded tray tests must isolate every worker started by `tray_setup` and stop it in fixture teardown. The watchdog extraction initially exposed one test that mocked the animation worker but not the new microphone worker; the faster repeatable pattern is to mock the worker start in setup tests and call its stop helper in the shared fixture.

28) Windows cursor recording indicator
- During an active overlay smoke test, hide its window with `ShowWindow(hwnd, 0)`. It must become visible on the next frame without stealing focus. Overlay startup logs `Alpha overlay ready`; unexpected shutdowns retry after five seconds.
- Hold the dictation trigger and move the pointer across multiple windows. Expected: a thin red ring tracks the pointer without stealing focus or blocking clicks.
- Watch the first 160 ms after pressing the trigger. Expected: the ring expands smoothly from the cursor point instead of appearing at full size.
- Hold Shift before the dictation trigger. Expected: the ring is blue for the full latched system-audio capture, including after Shift is released.
- Release the recording trigger. Expected: the traveler keeps its current angular position while the ring eases into orange and accelerates; it must not restart from a fixed position.
- Watch completion. Expected: the still-moving orange ring contracts into the cursor over about 200 ms instead of disappearing abruptly.
- Watch the ring on a high-refresh display while recording. Expected: motion is fluid at the 120 Hz target without affecting pointer movement, capture, or transcription latency.
- Inspect the thin circular track against both light and dark windows. Expected: curved edges are smoothly alpha-blended with no dark halo, square background, or visibly stair-stepped pixels.
- Set `CURSOR_RECORDING_INDICATOR=0` and restart. Expected: recording behavior is unchanged and no pointer ring appears.

- With the work-log key empty, pressing/releasing F14 must not create a capture or a delayed work-log thread. F13 dictation remains active. Covered by `test_disabled_worklog_does_not_handle_f14`.

29) Per-recording Raw / Tidy / Fun
- `tests/test_recording_modes.py` covers reset to Raw, cycling during pending startup and capture, immutable mode after release, repeat suppression, release after recording ends, passthrough outside recording, and tagged application output. It checks raw archival before either rewrite profile even with legacy logging disabled.
- `python tests/manual_mode_chord.py` is an opt-in native Windows smoke test. It briefly focuses its own text field, temporarily replaces/restores the text clipboard, and checks suppression, all three modes, ordinary Paste and tagged application Paste. It makes no audio or API requests. Do not use the keyboard/mouse during its approximately four-second run.
- Physically hold Rear Edge and click right fingertip once/twice/three times: cursor label must read Tidy/Fun/Raw. Hold fingertip down: no further cycling. Release Rear Edge first, then fingertip: capture must stop without a stray paste. Repeat with Shift system-audio capture. Start another recording: Raw again.
- Open Transcript history and compare raw/final versions of a Tidy and a Fun capture. API failures must retain raw output; archive failures must skip rewriting. Settings retains the user's selected model and custom Tidy instructions.
- Native suppression must use `win32_event_filter` and `suppress_event`, not a normal `on_press` callback (which cannot prevent Paste reaching the application). App-generated Paste carries `PASTE_EVENT_TAG` so overlapping recordings cannot reinterpret their own output as a mode change.
- Earlier tests assumed persistent cleanup and the old menu layout; update those expectations when testing per-recording mode selection, rather than restoring the obsolete behavior.
- Mode-label pixel bounds are tested for Raw/Tidy/Fun. The first 76-pixel surface clipped antialiasing below the label; an 88-pixel transparent surface with a five-pixel bottom inset preserves the existing ring radius and gives the larger label room.

30) Flat settings window and symbolic feedback
- `tests/test_settings_window.py` verifies migration of existing Tidy instructions, independent Tidy/Fun preferences across save/reload, invalid-profile rejection, symbol pixel bounds and phase continuity on a mode switch.
- `python tests/manual_settings_window.py` opens a temporary native window, checks all four tabs at 700x610 and 560x480, exercises independent editor saving without applying changes to the live app, and generates screenshots plus a 600-frame rendering benchmark in ignored `output/`. No audio or API requests are made.
- Native screenshot verification must lift the test window and wait for Windows' opening animation before capture; immediate screenshots can show translucent/occluded application content. The minimum-size test caught feedback rows overflowing after the legacy-history control was added; reduced row padding is covered by the same bounds check.
- Open Settings from the tray and by double-click. Opening again restores the existing window instead of creating duplicates. Save independent models/instructions, restart, and check both tabs. Cancel must leave runtime settings unchanged. Recording should remain responsive with the settings window open.
- Cursor symbols: Raw is a plain arc; Tidy adds a diamond and shorter trail; Fun adds a pulsing sparkle and trailing dots. No words are required by default. Feedback -> Show mode names restores labels. Symbols must retain angular continuity through recording/transcribing colour changes.

31) Selected-text Tidy (Windows)

- Map the Swiftpoint left deep-click held plus right fingertip gesture to `F15`, then select text in a disposable editor, trigger the gesture and release within three seconds. Expected: the existing selection is replaced after a magenta processing indicator; the host handler sends no Select All, Enter, or auto-submit.
- While the request is pending, change focus, type, alter the selection, or change the clipboard. Expected: the editor is not changed and Transcript history contains the raw and rewritten recovery entry. The clipboard is not overwritten after an independent clipboard change.
- Trigger F15 repeatedly or hold it. Expected: exactly one job starts and the F15 release is consumed. Verify ordinary right-fingertip Paste and the F13 + Ctrl+V Raw/Tidy/Fun cycle still behave normally.
- `tests/test_selected_text_tidy.py` covers pre-copy focus changes, missing input tracking, archival failures, clipboard races, thread-start recovery, API completion validation, Android prompt equivalence, GPT-5.6 Terra model routing and debounce. Live Copy must settle before user-input snapshotting; see the dated implementation note for measured results.
# Cursor Motion Verification

2026-09-28 Opus motion refinement: `tests/test_cursor_indicator.py` verifies the
5% entry overshoot, settling by 280 ms, exact 112-degree extra sweep, bounded
single-onset jostle, sustained-input settling, silent/non-finite/threshold input,
refresh-rate consistency at 60/120/144/240 Hz and high-audio clipping bounds.
The offline preview also generates `output/cursor-entry-preview.png`.
The original opacity assertion expected a 160 ms fade; the commissioned design
reaches full opacity at 80 ms, so its halfway assertion now samples at 40 ms.
Keep interruption tests unchanged: capture the last displayed envelope at reversal.
Mode-switch angular checks must compare `arc_start + arc_extent` (the traveler),
not the trailing edge: the new audio/entry treatment intentionally varies arc length.

History-body test maintenance (2026-09-23): exports increased the shared request
limit to 32768 bytes. The old 4097-byte oversized fixture now correctly waits for
the body and returns 408, not 400. Use 32769 for the oversized-body regression.

### Windows Process Recovery (2026-09-23)

- `tests/test_process_supervisor.py` covers zero/nonzero/native-like crash codes,
  explicit exit, bounded retry delays, recovery after stable uptime, launch errors,
  unavailable supervisor logs, foreground exit mapping and restart wait timeouts.
- A real synthetic subprocess exits abruptly, is restarted, then deliberately exits;
  this verifies recovery without recording audio or making API requests.
- A Windows process-wait test proves the child remains alive while waiting. Never
  use `os.kill(pid, 0)` as a Windows liveness probe: it calls process termination,
  unlike POSIX. Use a SYNCHRONIZE handle and WaitForSingleObject instead.
- Application tests distinguish unexpected tray-loop return from intentional
  shutdown and duplicate-instance exit. Linux service delegation stays unchanged.
- Launch through `start_push_to_talk.py`, not the application module, to verify
  recovery. Do not deliberately kill a live dictation; use the synthetic fixture.

- `python tests/manual_cursor_preview.py` generates an offline animation and contact
  sheet in ignored `output/`, and benchmarks 600 rendered frames without microphone,
  keyboard hooks, network calls or touching the live app. The GIF is a 30 fps preview;
  native rendering still targets 120 Hz.
- Tests cover audio attack/release smoothing, stale audio, non-finite levels,
  mode continuity, unclipped tiny entry frames, rewrite/error geometry, result expiry,
  output success/failure/silence and recording priority over earlier output results.
- Initial verification: 264 tests passed in 8.41 seconds; renderer mean 0.92 ms,
  p95 1.15 ms (8.33 ms frame budget). This measures rendering, not display presentation.
- PowerShell search lesson: pass the directory and `rg -g 'test*.py'` rather than
  a wildcard filename argument. Use single-quoted regexes containing double quotes.
- Ruff requires dictionary literals and rejects unused noqa markers; check before commit.
- Interrupted-animation regressions (2026-09-21): quick release previously jumped
  from radius 11.21 to 25.06; resuming during collapse jumped from 16.72 to 25.44.
  The animator now retains the displayed scale/opacity at each reversal. Test both
  sides of a transition at the same timestamp to separate jumps from normal motion.
  Reset terminal activity timing on fresh appearance, including repeated success.
- Four added regressions include a 600-frame interrupted-animation stress test.
  Full suite: 274 passed in 8.50 seconds. Offline 600-frame preview: mean 0.98 ms,
  p95 1.30 ms. No live microphone, API calls, user history, or app restart used.


## Reviewed transcript export (synthetic only)

For work confined to the transcript browser/store/export layer, run the focused suite instead of starting capture or the tray app:

```powershell
python -m pytest -vv tests/test_transcript_browser.py tests/test_transcript_store.py tests/test_transcript_exports.py
ruff check transcript_browser.py transcript_store.py transcript_exports.py tests/test_transcript_exports.py tests/synthetic_transcript_browser.py
ruff format --check transcript_browser.py transcript_store.py transcript_exports.py tests/test_transcript_exports.py tests/synthetic_transcript_browser.py
```

The 33 focused cases cover the existing archive/browser behavior plus inclusive recorded dates (including offset boundaries), combined filters, literal search, invalid dates/selections, selected-only JSON/text, raw/final distinction, Unicode/HTML escaping, changed/deleted records, tampered or unreviewed export, acknowledgement, server restart, foreign Host/Origin, malformed ports and client-visible-token forgery. All stores use temporary synthetic databases; no settings, microphone, system audio, hotkeys, provider calls or clipboard are required.

A temporary browser fixture is available without starting the user app:

```powershell
python tests/synthetic_transcript_browser.py
```

It creates three clearly synthetic entries in a temporary directory and binds `127.0.0.1:18477`. It does not open a desktop browser or read the real archive. Stop its own terminal with Ctrl+C; its temporary directory is removed on normal exit. Do not point this fixture or its tests at real transcripts. Its metadata-only preview/download log goes to that terminal.

With Playwright already available, run the headless check from another terminal:

```powershell
# If Playwright is installed outside this project, point to its ESM package entry:
$env:PLAYWRIGHT_MODULE = 'file:///absolute/path/to/playwright/index.mjs'
node tests/transcript_browser_smoke.mjs
```

Omit the variable if `playwright` resolves normally. The script disables JavaScript, blocks external requests, verifies filters and selection reset, downloads both formats, checks exact contents, captures desktop/390px mobile previews under ignored `output/transcript-export-qa/`, and closes its own browser. It neither installs dependencies nor accesses the clipboard. This is an isolated fixture test, not a restart or verification of the running tray app.

When editing these Python files on Windows, specify UTF-8 and normalized newlines explicitly; platform-default `Path.write_text()` can create mixed encodings when adding non-ASCII UI punctuation. Filter selects have explicit accessible labels so browser checks do not accidentally include option text in the control name. Reuse the scoped fixtures and avoid broad device/provider suites for this UI-only change.

Live acceptance on DeskMog: task supervisor PID 23864 was terminated alone;
Task Scheduler replaced it automatically in 52.003 seconds while app PID 65208
remained unchanged. A separate temporary task using the same principal/settings
started a synthetic child, observed abrupt code 7, retried after 2 seconds and
finished with code 0 on its second child; 2.064 seconds total. Test task removed.
Installed duplicate launcher exited 0 in 0.144 seconds with one app/one supervisor.
Actual registered settings exported and verified: Interactive/Limited, logon plus
PT1M indefinite repetition, PT0S execution limit, IgnoreNew, battery-safe settings.
Task startup status returned True. Settings SHA256 matched pre-repair backup.
Rollback -WhatIf verified scope without changing running services or settings.

Task result interpretation on DeskMog: while a long-running instance is Running,
an overlapping start suppressed by IgnoreNew can set LastTaskResult to 2147946720
(0x800710E0). A five-second same-settings synthetic task reproduced that code on a
second start and returned to result 0 on completion. Read State, process PIDs and
supervisor logs together; do not interpret that last-trigger result alone as a
stopped service. Operational scheduler history was disabled and left unchanged.
Scheduled-user prerequisite check found API configuration and sounddevice/pynput/
pystray/openai/PIL/numpy available, using only boolean presence and no mic/API call.

Diagnostic acceptance: 180 tests passed in 5.83 seconds; Ruff check/format passed.
Live diagnostic supervisor-only failure recovered in 34.049 seconds, retaining app
PID 65208. Task event recorded child exit -1; new supervisor logged previous unclosed
run with PID/run ID/last heartbeat and reason unknown. Startup wrapper and safe report
are active; old app privacy/health activation awaits explicit user restart approval.
# Usage Accounting

`tests/test_rewrite_model_upgrade.py` checks the one-time Sol upgrade preserves
custom instructions and transcription settings, respects later choices, and uses
the verified token rates. Selected-text request tests check low reasoning and
the 8192-token output budget. No paid model request is made by these tests.

`python -m pytest tests/test_usage_tracking.py tests/test_live_transcription.py
tests/test_selected_text_tidy.py -vv` tests duration/cached-token estimates,
concurrent SQLite writers, pending/unknown accounting, idempotent finalization,
metadata-only storage, ledger failures and existing transcription/rewrite paths.
Tests isolate the usage database and make no paid API calls.

SQLite WAL initialization is serialized: concurrent first-ever opens can otherwise
fail immediately at `PRAGMA journal_mode=WAL` despite a busy timeout. Keep the
concurrent writer test starting from a nonexistent database, not a prewarmed one.

## Concurrent Cursor Feedback

`tests/test_cursor_overlap.py` covers unchanged primary recording geometry during
completion, source colors, per-job modes, queued jobs, rewrite transitions,
failures, quiet cancellation, repeated terminal events and unclipped renders at
30/60/120/144 Hz. `tests/test_cursor_results.py` checks explicit delivery outcomes.
`python tests/manual_overlap_preview.py` generates synthetic GIF/contact-sheet
previews under ignored `output/`, without input hooks or API calls. Latest render
benchmark: 480 frames, mean 1.275 ms, p95 1.503 ms, versus 8.33 ms at 120 Hz.

Opus 5.5 supplied the independent outer-orbit motion specification. Integration
preserves the existing primary animator instead of replacing it. Native desktop
acceptance still needs a real record/release/re-record cycle after restarting;
offline frames cannot verify monitor refresh or the physical mouse gesture.

## Rewrite Comparison

`tests/test_rewrite_review.py` tests the six-second lifetime, indefinite hover,
one-second leave fade and re-entry rescue; exact-range replacement, repeated text,
emoji, provider newline conventions, reversal to processed, caret restoration
after injection failure, refusal after edits/focus/caret changes, and bounded
helper capture failure. All are headless; they neither open windows nor send
real keystrokes. Existing delivery and selected-text tests remain in the suite.

`python tests/manual_rewrite_review.py` is an OPTIONAL, visible Windows fixture
using synthetic text and no microphone/API calls. Do not run it or Computer Use
while the user is using their desktop without explicit agreement. It self-closes
after three minutes. An accessibility client must not synchronously wait on the
UI thread of the editor being inspected: UIA needs that thread to service calls.
The fixture therefore captures on a worker, as real delivery does.

Native popup creation and preservation of the synthetic editor's focus were
observed; the full physical one-click workflow was not completed. The user stopped
Computer Use and requested background-only verification. Do not describe unit
tests as acceptance of every editor or of the Codex composer.


## Windowless readiness task
`pytest -vv tests/test_windowless_readiness.py` verifies no-console startup flags,
argument/exit-code preservation and redacted durable bootstrap errors. Run Ruff
on `readiness_task.pyw` and that test file. Verify the actual scheduled action with
native visible-window observation spanning a manual invocation and a recurring
run; do not infer visibility from conhost process existence alone. Existing app
and supervisor PIDs must remain unchanged. Diagnostic output is under ignored
`logs/windowless-readiness-20261003.json`.

Live acceptance: 80.017 seconds spanning a manual task invocation and the next one-minute recurrence found zero visible ConsoleWindowClass or Windows Terminal windows. Both task runs completed with exit 0. Existing supervisor PID1476 and application PID73576 retained their original start times. Two focused tests passed in 0.05s; Ruff passed.

## CI reproducibility

Use Ruff 0.14.10 to match CI. Headless Linux needs libportaudio2 and a running PulseAudio daemon before importing sounddevice (the library alone produced PaErrorCode -9999), even with dummy input backends. Timing persistence tests deliberately use equal timestamps because Windows clocks can return the same instant for multiple observations. A worker restart must preserve the observation count without replaying history twice.
