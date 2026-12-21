# Tasks

## Done

- 2026-12-21: Created the new public repository
  `https://github.com/slohmaier/RuneOpenCodeDesktopAccess`, updated all
  current repository URLs, rebuilt the 0.2.0 package and committed/pushed the
  renamed add-on there. The old OpenCodeDesktopNVDA repository remains online
  as the history of the 0.1.0 release.

- 2026-12-21: Evaluated the competing NVDA Add-on Store submission OpenCode
  NVDA 2.2.0 (opencodeNvda) and rejected it; both add-ons target the same
  `opencode-desktop` app module, so only one can run. Removed it from the
  installed add-ons again.

- 2026-12-21: Renamed the add-on identity from OpenCodeDesktopNVDA to
  `runeOpenCodeDesktopAccess` / "Rune OpenCode Desktop Access" and bumped the
  version to 0.2.0 to avoid the similar add-on ID check of the Store review.
  Moved the app module to the unique package `runeOpenCodeAppModule` and added
  the global plugin `runeOpenCodeDesktopAccess` that registers the
  `opencode-desktop` executable alias with
  `appModuleHandler.registerExecutableWithAppModule`. The alias takes
  precedence over OpenCode NVDA when both are installed; only one app module
  still runs per process.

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

- 2026-12-21: Renamed add-on 0.2.0 live check with NVDA 2026.3.2 and unpatched
  OpenCode Desktop 2.6.4: OpenCode NVDA 2.2.0 removed and replaced by
  `runeOpenCodeDesktopAccess` 0.2.0. NVDA log shows
  `external:globalPlugins.runeOpenCodeDesktopAccess.GlobalPlugin.__init__` with
  "executable alias registered" and
  `external:appModules.runeOpenCodeAppModule.AppModule.__init__` with "app
  module loaded". 25 unit tests pass; package
  `runeOpenCodeDesktopAccess-0.2.0.nvda-addon` built with `scons`, 17260 bytes,
  SHA256 `1c29fb9b102391045ad138fb2dd64688837983098b4b74499dbf0051aa0bfd7a`;
  flake8 is not installed on the development machine.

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

- Maintainer action: create the GitHub release `v0.2.0` with asset
  `runeOpenCodeDesktopAccess-0.2.0.nvda-addon` in
  `https://github.com/slohmaier/RuneOpenCodeDesktopAccess`, then submit
  `submission/0.2.0.md` through the `nvaccess/addon-datastore` Add-on
  registration issue form and wait for approval and validation. Do not have
  the assistant create the release, submit or contact NV Access.

- Verify the renamed add-on live with both add-ons installed (ours should load
  via the executable alias, OpenCode NVDA should stay inactive) and with ours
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
