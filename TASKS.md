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

## Open

- Verify Mouse Echo and Tab navigation with a real NVDA restart on OpenCode
  Desktop 2.6.4 (`opencode-desktop.exe`, `RuneWindow`): message text under the
  mouse, Tab and Shift+Tab order, scrolling to offscreen blocks, menus and
  dialogs left native.
- Tune virtual Tab targets if message action buttons, header controls or the
  composer need different ordering or exclusion.
- Check how the UIA tree differs on 2.6.6 (already probed for ElementFromPoint)
  and on macOS/Linux if the add-on is extended there.
- Add German translations after the English strings are stable.
- Keep the general add-on template in step with LangDetectSpeech and
  NaturalTwoFingerScrolling.
