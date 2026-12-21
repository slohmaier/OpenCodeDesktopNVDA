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

## Open

- Real screen-reader pass by the user: listen to Mouse Echo speech and Tab /
  Shift+Tab reading order in OpenCode Desktop, including offscreen blocks and
  menus/dialogs left native.
- Tune virtual Tab targets if message action buttons, header controls or the
  composer need different ordering or exclusion.
- Check how the UIA tree differs on 2.6.6 (already probed for ElementFromPoint)
  and on macOS/Linux if the add-on is extended there.
- Add German translations after the English strings are stable.
- Keep the general add-on template in step with LangDetectSpeech and
  NaturalTwoFingerScrolling.
