# Tasks

## Done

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

## Open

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
