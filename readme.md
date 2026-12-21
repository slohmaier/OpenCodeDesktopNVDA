# Rune OpenCode Desktop Access

An NVDA app-module add-on that makes the unpatched OpenCode Desktop 2.6.x Rune
UI usable with a screen reader and Mouse Echo. Tested with OpenCode Desktop
2.6.4; the 2.6.6 UIA layout was probed.

The add-on ID is `runeOpenCodeDesktopAccess`. Version 0.2.0 renamed the add-on
from OpenCode Desktop NVDA / OpenCodeDesktopNVDA to avoid a similar-name
collision with the separate OpenCode NVDA add-on in the NVDA Add-on Store.

OpenCode Desktop 2.6.x is a native Rune window, not a web page. Rune exposes a
UIA tree with the timeline, message text and controls, but two gaps prevent
NVDA from using it comfortably:

- UIA `ElementFromPoint` over message text returns an unnamed overlay group
  (`knobs-layer` in 2.6.4, `overlay-target-popovers` in 2.6.6), and the
  TextPattern `RangeFromPoint` returns an empty range. NVDA Mouse Echo
  therefore gets no message text and stays silent.
- Message text blocks are not keyboard focusable, so Tab never reaches them.

The add-on maps the OpenCode Desktop process (`opencode-desktop`) to a unique
app module (`runeOpenCodeAppModule`) with a small global plugin alias. It
changes nothing in the OpenCode installation and needs no OpenCode plugin.

The separate OpenCode NVDA add-on also targets OpenCode Desktop. NVDA loads
only one app module per process, so both add-ons cannot control OpenCode at the
same time. Because this add-on registers the executable alias, it takes
precedence when both are installed; disable or remove one of them.

## Features

- Mouse Echo: moving the mouse over message text reads the text under the
  pointer. The add-on resolves the cursor point against the named elements of
  the Rune window's UIA tree using their bounding rectangles and speaks the
  text through NVDA Mouse Echo. The configured mouse text unit paragraph,
  line, word or character is respected; paragraph is exact, the finer units
  are estimated from the line rectangles because RangeFromPoint is broken.
- Tab navigation: Tab and Shift+Tab cycle through the visible named controls
  and text blocks in UIA tree order. This works in the session/coding view,
  the start/home view and the settings page. Focusable controls get real UIA
  focus so Enter and Space keep working; text blocks receive NVDA virtual
  focus and are read aloud. Visible scroll item support is used to bring
  blocks and controls into view where Rune allows it. Menus and dialogs keep
  native Tab handling.
- Complete message navigation: `m` moves to the next complete message and
  `Shift+m` to the previous one in the session view. User messages
  (`u-msg_*`) and assistant replies (`t-msg_*`) are read as one unit with all
  their text blocks joined; loaded offscreen messages are included and
  scrolled into view where Rune allows it. In the start and settings views,
  where no conversation messages exist, `m` and `Shift+m` move through the
  same controls and text blocks as Tab.
- Entry field: `e` focuses the current view's entry field: the session
  composer prompt, the start view's session search field, or the settings
  search field. While focus is already in an editable field, `e` and `m` pass
  through as normal typed letters.
- No settings and no OpenCode patch are needed; the app module activates for
  the OpenCode Desktop process.

## Usage

Start OpenCode Desktop 2.6.x with NVDA running. Move the mouse over a message
to hear it. Use Tab and Shift+Tab to move through text blocks and controls,
`m` and `Shift+m` to jump between complete messages (or sections in other
views), and `e` to focus the entry field of the current view.

## Releases

The repository is https://github.com/slohmaier/RuneOpenCodeDesktopAccess.
Release 0.2.0 is prepared for `runeOpenCodeDesktopAccess-0.2.0.nvda-addon` on
GitHub:
https://github.com/slohmaier/RuneOpenCodeDesktopAccess/releases/tag/v0.2.0
The maintainer publishes the release and submits the Add-on Store packet in
`submission/0.2.0.md` personally.

Release 0.1.0 was published as `OpenCodeDesktopNVDA-0.1.0.nvda-addon` in the
former repository:
https://github.com/slohmaier/OpenCodeDesktopNVDA/releases/tag/v0.1.0
It was never submitted to the Store and is superseded by the renamed add-on.

## Building

Requirements:

- SCons
- Python's `markdown` module in the interpreter that runs SCons
- gettext tools (`xgettext`, `msgfmt`); `msgfmt.exe` and `xgettext.exe` are
  bundled in the repository root for Windows

Commands:

```
scons            # build the .nvda-addon package
scons install    # build and install into the current user's NVDA
scons pot        # regenerate the translation template
scons updatePo   # merge the template into existing translations
python -m pytest tests -q
```

## Limitations

- The add-on follows the current Rune UIA tree (2.6.4 and 2.6.6 probed). A
  future OpenCode refactor may need updated UIA names or roles.
- Line, word and character Mouse Echo resolution is approximate because Rune
  does not implement TextPattern RangeFromPoint.
- Virtual Tab and message navigation depend on the UIA tree exposing named
  elements; unnamed elements are skipped. Offscreen controls and text blocks
  are included and scrolled into view where Rune allows it.

## Verification

Checked locally on 2026-12-21 with NVDA 2026.3.2 and unpatched OpenCode
Desktop 2.6.4 before the rename: the app module loaded for `opencode-desktop`;
Mouse Echo resolved message text under the pointer; Tab / Shift+Tab moved
through targets without errors or watchdog freezes; `e` focused the composer
prompt, start view search field and settings search field while typed e/m
passed through; `m` logged a complete message target in the session view and
moved through other views. OpenCode Desktop 2.6.6 has the same Rune UIA
overlay-group issue (probed for ElementFromPoint); full 2.6.6 navigation
verification is still open. Release 0.2.0 was live checked on 2026-12-21 with
NVDA 2026.3.2 and OpenCode Desktop 2.6.4: the global plugin registered the
executable alias and the renamed app module loaded for the running OpenCode
Desktop. Details are recorded in TASKS.md.
