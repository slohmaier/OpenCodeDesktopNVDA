# OpenCode Desktop NVDA

An NVDA add-on for OpenCode Desktop 2.6.x. It makes the unpatched app usable
with NVDA, browse mode and Mouse Echo, without changing OpenCode or requiring
an OpenCode plugin.

## Motivation

I built this add-on for two main reasons:

- OpenCode Desktop streams responses continuously as they appear, and I want
  that ongoing stream to be readable with NVDA while it arrives.
- I explore the OpenCode Desktop window by touch, so Mouse Echo needs to work
  properly and read the text under the pointer or finger.

## Features

- Browse mode: OpenCode Desktop is exposed to NVDA as a browseable document.
  Arrow keys read the content, standard NVDA quick-navigation keys work
  (`h` headings, `b` buttons, `e` edit fields, `k` links, `1`-`9` heading
  levels) and `NVDA+F7` lists elements.
- Input mode: moving to the prompt or another edit field and pressing Enter
  switches to NVDA focus mode with NVDA's focus-mode sound; typed characters
  are spoken. Escape leaves input mode and returns to browse mode so
  single-letter navigation such as `b` works again.
- Streaming announcements: while OpenCode Desktop is the foreground window,
  new status labels such as Thinking, Working and Waiting for shell are
  announced as they appear, a new reasoning block announces Thinking even if
  the status bar says Working, new thought blocks are expanded and their
  reasoning text is spoken as it streams, and newly appended assistant
  response text is spoken as it arrives. Replaced UIA containers are treated
  as continuations so the same text is not read twice. Updates are ignored
  while another application is focused and the baseline is updated silently.
- Mouse Echo: moving the mouse or using touch exploration over message text
  reads the text under the pointer, respecting NVDA's configured Mouse Echo
  text unit.
- Touch scrolling integration: works with NaturalTwoFingerScrolling. Two-finger
  scrolling uses UI Automation in OpenCode without moving the pointer or
  triggering Mouse Echo speech, and synthetic two-finger flicks are handled
  silently in browse mode.
- Complete message navigation: `m` reads the next complete message and
  `Shift+m` the previous one as a single unit, including loaded offscreen
  messages.
- Tab navigation: Tab and Shift+Tab use NVDA browse-mode focus navigation
  between focusable controls in session, start/home and settings views.
- Entry field: `e` in browse mode moves to the entry field of the current view:
  the message prompt in a session, the search field on the start view or the
  settings search field. Enter enters input mode there.
- Works out of the box: no settings dialog, no OpenCode patch and no OpenCode
  plugin are needed. Menus and dialogs keep native keyboard handling.

## Usage

Start OpenCode Desktop 2.6.x with NVDA running.

- Browse mode: use arrows to read; `b` buttons, `h` headings, `e` edit fields,
  `k` links, `m` / `Shift+m` complete messages; Enter activates the current
  element or enters the prompt; Escape returns from input mode to browse mode.
- Input mode: type normally in the prompt; Escape returns to browse mode.
- Mouse/touch: move the mouse or explore by touch; text under the pointer is
  read via Mouse Echo.

## Special handling in this add-on

OpenCode Desktop is not a standard Win32 window and its UIA tree has several
gaps that NVDA does not handle by itself. This add-on contains these workarounds:

- Startup loading: a small `opencode-desktop` app-module shim lets NVDA load
  this add-on before global plugins when OpenCode Desktop is already focused at
  NVDA startup. The global plugin also registers an executable alias and
  attaches the app module to an already running OpenCode process.
- Unique app module: the main module is `opencodeDesktopAccessAppModule`,
  registered for `opencode-desktop` by the global plugin
  `opencodeDesktopAccess`. This avoids the module-name collision with the
  separate OpenCode NVDA add-on and makes this add-on take precedence if both
  are installed. NVDA loads one app module per process, so both cannot be
  active at the same time.
- Mouse Echo resolution: OpenCode's UIA `ElementFromPoint` returns unnamed
  overlay groups and TextPattern `RangeFromPoint` returns an empty range. The
  add-on resolves the pointer position against the named UIA elements using
  their bounding rectangles and speaks text through NVDA Mouse Echo. Paragraph
  is exact; line, word and character are estimated from line rectangles.
  Touch exploration uses the same Mouse Echo path, so exploring the window by
  touch reads the text under the finger. Line rectangles are cached per
  element for two seconds so moving the pointer does not repeat UIA
  bounding-rectangle queries on every mouse move.
- Window under pointer without UIA: on OpenCode Desktop 2.6.6 NVDA resolves the
  window under the pointer as an IAccessible `Groupbox`. A point-redirect
  overlay redirects such objects into the named UIA tree elements so Mouse
  Echo still works for both mouse and touch exploration.
- Typing echo: the OpenCode prompt and search fields are UIA ComboBox controls.
  The add-on reports them with `State.EDITABLE` so NVDA's edit-controls-only
  typing echo speaks typed characters.
- Browse mode document: the add-on builds a virtual document from the OpenCode
  UIA tree (headings, message text, buttons, links, edit fields, including
  loaded offscreen messages), maps text offsets back to the UIA elements, and
  preserves the caret when the document refreshes. The custom tree interceptor
  supplies NVDA's standard quick-navigation keys and focus-mode switching.
  Text blocks use NVDA's static-text role so touch exploration and field
  rendering do not fail. Normal interceptor scripts have docstrings so NVDA
  does not treat them as pass-through scripts; synthetic two-finger scroll
  flicks from NaturalTwoFingerScrolling are bound to a no-op in browse mode so
  they do not fall into NVDA's pass-through fallback error.
- Input-mode handling: the prompt and search fields report editable state and
  are exposed as edit-field blocks in the document. Enter activates the block
  at the virtual caret (not the first control), switches to focus mode with
  NVDA's mode-change sound, and Escape returns to browse mode and forwards
  Escape to OpenCode so the application's own Escape handling also runs.
- Complete messages in browse mode: `m` and `Shift+m` use the add-on's message
  grouping directly instead of relying on the focused object, so they work
  while browsing.
- Streaming watcher: OpenCode Desktop's UIA provider does not emit name,
  text-change or live-region events for streaming content, so a background UIA
  watcher polls the OpenCode tree while the app is running. It tracks visible
  status texts inside the status container and announces each new label such
  as Thinking, Working or Waiting for shell, including changes of the primary
  status such as Working to Thinking. When a new reasoning block appears, it
  announces Thinking even if the status bar says Working, expands
  the collapsed "Thought" trigger via UIA ExpandCollapsePattern so the
  reasoning text becomes available, and speaks the thought text as it grows.
  It also diffs assistant response blocks by container ID and speaks only the
  appended text. When OpenCode replaces a container ID, the new text is matched
  against the removed container's text and treated as a continuation, so a
  message is not read twice. The first snapshot after startup is a silent
  baseline, so existing history is not replayed; updates are also skipped
  while OpenCode is not in the foreground and the baseline is updated silently.
  Polling slows down while OpenCode is in the background. The point lookup used
  by Mouse Echo and other add-ons never blocks the NVDA main thread: it answers
  from the cached UIA element list immediately and refreshes that cache
  asynchronously, so scrolling add-ons such as NaturalTwoFingerScrolling are
  not stalled.
- Native overlays: when menus, dialogs or popups are open, the add-on falls
  back to native handling and does not hijack Tab or point navigation. The
  OpenCode application menu is a custom top-left "OpenCode menu" button, not a
  standard Win32 menu bar; a single Alt does not open it in OpenCode Desktop
  and NVDA cannot bind lone modifier gestures as scripts. Reach it with
  browse-mode button navigation (`b`) or the app's own shortcuts.

## Repository and releases

Repository: https://github.com/slohmaier/OpenCodeDesktopNVDA

Release 0.2.0 is prepared as `OpenCodeDesktopNVDA-0.2.0.nvda-addon`:
https://github.com/slohmaier/OpenCodeDesktopNVDA/releases/tag/v0.2.0

Release 0.1.0 is available as `OpenCodeDesktopNVDA-0.1.0.nvda-addon`:
https://github.com/slohmaier/OpenCodeDesktopNVDA/releases/tag/v0.1.0

## Compatibility

Tested with NVDA 2026.3.2 / 2026.3.3 and unpatched OpenCode Desktop 2.6.4 and
2.6.6, together with NaturalTwoFingerScrolling 0.5.0. Requires NVDA 2026.3.0
or later. A future OpenCode Desktop UI change may require an add-on update.

## Building

Requirements: SCons, Python's `markdown` module for the interpreter running
SCons, and the bundled gettext tools (`xgettext.exe`, `msgfmt.exe`).

```
scons            # build the .nvda-addon package
scons install    # build and install into the current user's NVDA
python -m pytest tests -q
```
