# Tasks

## Done

- 2026-12-22: Prepared 0.2.0 release metadata: updated manifest description
  and 0.2.0 changelog for browse mode, input mode, streaming, Mouse Echo fixes,
  touch integration and module rename; submission pre-check now records 35
  tests. 35 tests pass. Package `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 30820
  bytes, SHA256
  `3fbcf692fdde833a03d5380d3e74250cbcae573a2fb7db50ecdb7e99ffb3b7c1`.

- 2026-12-22: Updated README with NaturalTwoFingerScrolling touch-scrolling
  integration and compatibility note. 35 tests pass. Package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 30504 bytes, SHA256
  `e3609f28708645c6a0b2cd2f3420a55f2538c35fe1270963908ab290f75b77a7`.

- 2026-12-22: Fixed browse-mode touch exploration crash and synthetic flick
  error: text blocks now use `controlTypes.Role.STATICTEXT` instead of the
  nonexistent `Role.TEXT`; normal interceptor scripts (`nextMessage`,
  `previousMessage`, app-module scripts) have docstrings; synthetic
  `ts(browse):2finger_flick*` gestures are bound to a no-op `ignoreTouchFlick`
  so NaturalTwoFingerScrolling's synthetic flicks no longer trigger a
  `NotImplementedError` lambda. Mouse Echo line-rectangle lookup is cached for
  2 s, and the per-announcement stream info log was removed. 35 tests pass.
  Verified with injected touch: no `Role.TEXT` and no synthetic-flick errors;
  with the matching NaturalTwoFingerScrolling pointer nudge, momentum scrolling
  changes OpenCode's timeline scroll position. Package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 30318 bytes, SHA256
  `bc6b90fa7391443c8645d6a2c0af03ee33755bab0786dbb6e8af9f0e2ec58e42`.

- 2026-12-22: Fixed main-thread stalls affecting NaturalTwoFingerScrolling:
  `_find_element_at_point` now answers from cached UIA items and refreshes the
  point cache asynchronously instead of waiting up to 0.5 s on the NVDA main
  thread; `_get_document_items` primes the point cache. Stream watcher polls
  0.4 s in foreground and 1.5 s in background (still updating baseline).
  Announced primary status changes (Working to Thinking) even when the new
  name appeared before. Added status transition test; 35 tests pass. Package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 29629 bytes, SHA256
  `9c977015dfb32ebc11abcb805e5aa8b6cd0b40d4e05cd86a57e710b320f7202e`.

- 2026-12-22: Tested UIA event handlers for streaming; OpenCode Desktop 2.6.6
  emitted only a shell `UIA_notification` event, so the polling watcher stays.
  Fixed duplicate message reading on replaced containers by continuation
  matching against removed container text, and announce "Thinking" when a new
  reasoning block appears even if the status bar says Working. Added
  regression tests; 34 tests pass. README special-handling audit completed:
  touch exploration path, watcher rationale, Thinking/duplicate handling and
  menu/single-Alt limitation documented. Package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 28848 bytes, SHA256
  `001e2b946caf2cfc09847dda1808259f3c3a1172538a7b0d471783b1856c2521`.

- 2026-12-22: Added streaming watcher (`stream.py`, `stream_model.py`) started
  by the browse interceptor. Polls UIA every 0.4 s, takes a silent baseline,
  announces new individual status labels (Thinking, Working, Waiting for
  shell), auto-expands collapsed Thought triggers once via
  ExpandCollapsePattern, and speaks only appended thought and assistant
  response text by container ID when OpenCode is foreground. Added
  `tests/test_stream_model.py`; 33 tests pass. Live watcher check showed
  `first thought text announced`, `first streamed response text announced`,
  and status announcement. Package `OpenCodeDesktopNVDA-0.2.0.nvda-addon`,
  27968 bytes, SHA256
  `91f9bb22e1dd5b1a3d6926225236c9716729de1b7f5524a9e09382fb6ac90723`.

- 2026-12-22: Fixed browse-mode caret synchronization and input-mode Escape:
  collapsed selection now updates `caretOffset` so `e` + Enter focuses the
  prompt instead of activating the first block (OpenCode menu button);
  `script_disablePassThrough` leaves input mode and forwards Escape to
  OpenCode. Verified focused element after Enter is `prompt`, no OpenCode menu
  opens, and `b` after Escape navigates in browse mode without typing into the
  prompt.

- 2026-12-22: Implemented full browse-mode integration. Added
  `browse_model.py` (pure UIA document model), `browse.py`
  (`OpenCodeTextInfo`, `OpenCodeBrowseModeTreeInterceptor`) and root overlay
  `RuneRootObject` exposing `treeInterceptorClass`. Verified live: interceptor
  created at startup; Escape leaves input mode (`passThrough=False`); `b`/`h`
  quick navigation moves to buttons/headings; `e` moves to the prompt edit
  block; Enter activates the prompt and enters focus mode (`passThrough=True`);
  Escape returns to browse mode; `m` jumps complete messages when no UIA
  overlay menu is open. Removed conflicting AppModule gestures so interceptor
  quick-navigation keys (`e`, Tab, `m`) take effect; `m`/`Shift+m` delegate to
  `moveMessage` with explicit window handle and force flag, and respect open
  menus. Moved input-mode sounds to NVDA's standard focus/browse pass-through
  reporting. Added `tests/test_browse_model.py` (28 tests pass). Package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon`, 23008 bytes, SHA256
  `12deefb4ef7d042726864c69b56f342fb5217351f517c7ed2f9192062dfcd580`.

- 2026-12-22: Diagnosed OpenCode Desktop 2.6.6 + NVDA 2026.3.3 regressions.
  (1) Mouse Echo: NVDA resolves the window under the pointer as
  `NVDAObjects.IAccessible.Groupbox` (IAccessible) with empty name, so the
  UIA-only overlay never ran. Added `RunePointRedirectMixin` for non-UIA
  objects in RuneWindow so `objectFromPointRedirect` redirects points to named
  UIA elements. (2) Typing echo: `event_typedCharacter` reached
  `RuneWindowObject`, but NVDA `speakTypedCharacters=1` (edit controls only)
  skipped it because the prompt ComboBox had no `State.EDITABLE`. Added
  `State.EDITABLE` (and cleared `READONLY`) for `prompt`, `q-input`,
  `search-input`, `settings-search-input` in `RuneWindowObject._get_states`.
  Removed temporary diagnostics after verification.

- 2026-12-22: Added `addon/appModules/opencode-desktop/__init__.py` shim that
  re-exports `AppModule` from `opencodeDesktopAccessAppModule`, so NVDA loads
  the app module through the normal executable-name lookup on startup before
  global plugins register the alias. This avoids the mid-startup
  `reloadAppModules()` path that left existing window/focus objects without
  the Rune overlay (Mouse Echo and typed-character handling dead). Also added
  a one-time diagnostic log for `event_typedCharacter` and avoided re-attaching
  when the correct module is already in `runningTable`.

- 2026-12-21: Fixed Mouse Echo startup race: when OpenCode Desktop is
  running/focused as NVDA starts, the base app module can be cached before the
  global plugin registers the executable alias, or no app module is attached
  yet. The global plugin now checks running `opencode-desktop` processes after
  250 ms, calls `appModuleHandler.reloadAppModules()` when a stale app module
  is cached, or attaches `opencodeDesktopAccessAppModule` to the running
  process if no app module is cached. Verified with OpenCode Desktop focused
  before NVDA start: log showed "refreshing stale app module", app module
  loaded and Mouse Echo resolved text under the pointer.

- 2026-12-21: Renamed the repository on GitHub to
  `https://github.com/slohmaier/OpenCodeDesktopNVDA` and restored the add-on
  identity to `OpenCodeDesktopNVDA` / "OpenCode Desktop NVDA" at version 0.2.0.
  The app module stays at the unique package `opencodeDesktopAccessAppModule`,
  mapped to `opencode-desktop` by the global plugin `opencodeDesktopAccess`
  via `appModuleHandler.registerExecutableWithAppModule`, so it takes precedence
  over OpenCode NVDA when both are installed; only one app module runs per
  process. The identity had briefly been renamed to
  `runeOpenCodeDesktopAccess` / "Rune OpenCode Desktop Access".

- 2026-12-21: Evaluated the competing NVDA Add-on Store submission OpenCode
  NVDA 2.2.0 (opencodeNvda) and rejected it; both add-ons target OpenCode
  Desktop, and OpenCode NVDA is not yet listed in the Store (submission still
  in review). Removed it from the installed add-ons again.

- 2026-12-21: Repository scaffolded from the LangDetectSpeech and
  NaturalTwoFingerScrolling add-on template, as an app module for
  `opencode-desktop`.
- 2026-12-21: Mouse Echo workaround: Rune UIA ElementFromPoint returns an
  unnamed overlay group and TextPattern RangeFromPoint returns an empty range;
  resolve the cursor point from named UIA elements by bounding rectangles and
  speak message text through NVDA Mouse Echo (paragraph, line, word or
  character unit).
- 2026-12-21: Virtual Tab navigation: Tab and Shift+Tab move through visible
  named controls and timeline message blocks in UIA tree order, with real UIA
  focus for controls and NVDA focus plus speech for message blocks.

## Verified

- 2026-12-22: Browse-mode verification with synthetic keys and NVDA log on
  OpenCode Desktop 2.6.6 / NVDA 2026.3.3: startup interceptor created; Escape
  switched passThrough from True to False; `e` quick navigation found Prompt;
  Enter switched passThrough back to True; Escape returned to False; `b` moved
  to Home button; `h` moved to the document heading; `m` logged
  `first complete message target` after closing the OpenCode application menu
  overlay. AppModule gesture conflicts were removed and verified. Full
  screen-reader listen pass by user still pending.

- 2026-12-22: OpenCode Desktop 2.6.6 + NVDA 2026.3.3 verification after
  Groupbox redirect and editable-state fixes: typed characters reach
  `event_typedCharacter` on `aid=prompt` with `State.EDITABLE` in states;
  Mouse Echo log shows `first mouse text resolved: OpenCodeDesktopNVDA
  appstore comparison`; 25 unit tests pass. Package `OpenCodeDesktopNVDA-0.2.0.nvda-addon`
  rebuilt and installed, 15176 bytes, SHA256
  `2edbcc5768af4ddd7b7794923fd42c74c2df492698dd923a38053d0589c110b9`.

- 2026-12-22: OpenCode Desktop 2.6.6 + NVDA 2026.3.3 cold-start check with
  OpenCode Desktop focused before NVDA start: log shows
  `appModules.opencodeDesktopAccessAppModule.AppModule.__init__` at 07:15:32.447
  before `globalPlugins.opencodeDesktopAccess.GlobalPlugin.__init__` at
  07:15:32.516, and no stale-module refresh. Package rebuilt with the shim.

- 2026-12-21: OpenCodeDesktopNVDA 0.2.0 live check with NVDA 2026.3.2 and
  unpatched OpenCode Desktop 2.6.4: OpenCode NVDA 2.2.0 removed and replaced by
  `OpenCodeDesktopNVDA` 0.2.0. NVDA log shows
  `external:globalPlugins.opencodeDesktopAccess.GlobalPlugin.__init__` with
  "executable alias registered" and
  `external:appModules.opencodeDesktopAccessAppModule.AppModule.__init__` with
  "app module loaded". 25 unit tests pass; package
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon` built with `scons`, 14674 bytes,
  SHA256 `a9e5946196246d278f79b5a211c369e29a1b14e75ecad74e8242a0f5177f733b`;
  flake8 is not installed on the development machine. Startup race fixed and
  verified 2026-12-21: OpenCode Desktop focused before NVDA start; log shows
  "refreshing stale app module", `opencodeDesktopAccessAppModule` loaded and
  Mouse Echo logged `first mouse text resolved: Session` without a manual
  reload.

- 2026-12-21: NVDA 2026.3.2 restarted cleanly (quit with
  `nvda_noUIAccess.exe --quit`, start normal NVDA via the Start Menu shortcut)
  and loaded `OpenCodeDesktopNVDA` as the app module for unpatched OpenCode
  Desktop 2.6.4. Mouse Echo resolved the message text under the pointer
  (`first mouse text resolved` logged); Tab and Shift+Tab logged the first
  text block target (`first Tab target`); repeated Tab, Shift+Tab and mouse
  movement produced no errors or freeze-recovery events. OpenCode desktop
  plugin was uninstalled for the test.

- 2026-12-21: 0.1.0 navigation across views: generalized Tab/Shift+Tab and the
  UIA item query for the session/coding view, start/home view and settings
  page (offscreen controls and text included for scroll-into-view). Added
  `m`/`Shift+m` complete-message navigation (grouped `u-msg_*` / `t-msg_*`
  containers, all blocks joined, offscreen messages included; Tab-target
  fallback in non-message views). Added `e` to focus the view's entry field
  (`prompt`, `search-input`, `settings-search-input`, fallback Edit) with
  pass-through while editing. Verified live in coding, home and settings views:
  `e` focuses the composer prompt, home search and settings search and lets
  typed e/m through; Tab moves from Home to Search sessions and from Settings
  Back to settings search; `m` logs a complete message target in the session
  view; 25 unit tests pass.

- 2026-12-21: Versioning decision: independent numeric add-on version
  (`0.1.0`; NVDA only accepts 2-3 numeric parts), not mirrored from OpenCode.
  Supported/tested OpenCode Desktop versions are listed in readme,
  description and changelog (tested 2.6.4, 2.6.6 UIA probed).

- 2026-12-21: Published GitHub release `v0.1.0` with asset
  `OpenCodeDesktopNVDA-0.1.0.nvda-addon` (SHA256
  `7CA81118658F1DF7F1D8FCE84C57B3B8747341DC26719A909E703C37B2A8E66C`).
  Verified direct download returns HTTP 200 and matching checksum. Prepared
  NVDA Add-on Store registration packet in `submission/0.1.0.md`; not
  submitted, submission is reserved for the maintainer.

## Open

- Real screen-reader listen pass for streaming announcements: confirm Thinking
  and other status labels, auto-expanded thought text and streamed response
  deltas are audible and not too chatty; tune coalescing if needed.

- Maintainer action: create the GitHub release `v0.2.0` with asset
  `OpenCodeDesktopNVDA-0.2.0.nvda-addon` in
  `https://github.com/slohmaier/OpenCodeDesktopNVDA`, then submit
  `submission/0.2.0.md` through the `nvaccess/addon-datastore` Add-on
  registration issue form and wait for approval and validation. Do not have
  the assistant create the release, submit or contact NV Access.

- Verify the 0.2.0 executable alias live with both add-ons installed (ours
  should load via the alias, OpenCode NVDA should stay inactive) and with ours
  alone.

- Real screen-reader pass by the user: listen to Mouse Echo speech, complete
  message reading with `m`/`Shift+m`, `e` entry focus, and Tab / Shift+Tab
  reading order in coding, start and settings views, including offscreen
  blocks and menus/dialogs left native.
- Check independently whether single letters `e`/`m` conflict with any NVDA
  quick-nav or app shortcuts in OpenCode; pass-through while editing is already
  implemented.
- Tune virtual Tab targets if message action buttons, header controls or the
  composer need different ordering or exclusion.
- Check how the UIA tree differs on 2.6.6 (already probed for ElementFromPoint)
  and on macOS/Linux if the add-on is extended there.
- Add German translations after the English strings are stable.
- Keep the general add-on template in step with LangDetectSpeech and
  NaturalTwoFingerScrolling.
