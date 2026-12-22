# OpenCode Desktop NVDA

An NVDA add-on for OpenCode Desktop 2.6.x. It makes the unpatched app usable
with NVDA and Mouse Echo, without changing OpenCode or requiring an OpenCode
plugin.

## Motivation

I built this add-on for two main reasons:

- OpenCode Desktop streams responses continuously as they appear, and I want
  that ongoing stream to be readable with NVDA while it arrives.
- I explore the OpenCode Desktop window by touch, so Mouse Echo needs to work
  properly and read the text under the pointer or finger.

## Features

- Mouse Echo: moving the mouse over message text reads the text under the
  pointer, respecting NVDA's configured Mouse Echo text unit.
- Tab navigation: Tab and Shift+Tab move through messages, text and controls,
  including the session view, the start/home view and the settings page.
- Complete message navigation: `m` reads the next complete message and
  `Shift+m` the previous one as a single unit, including loaded offscreen
  messages.
- Entry field: `e` focuses the entry field of the current view: the message
  prompt in a session, the search field on the start view or the settings
  search field.
- Works out of the box: no settings dialog, no OpenCode patch and no OpenCode
  plugin are needed.
- Menus and dialogs keep native keyboard handling, and `e` / `m` pass through
  as normal typed letters while editing text.

## Usage

Start OpenCode Desktop 2.6.x with NVDA running. Move the mouse over a message
to hear it. Use Tab and Shift+Tab to move through the current view, `m` and
`Shift+m` to jump between complete messages, and `e` to focus the entry field.

## Repository and releases

Repository: https://github.com/slohmaier/OpenCodeDesktopNVDA

Release 0.2.0 is prepared as `OpenCodeDesktopNVDA-0.2.0.nvda-addon`:
https://github.com/slohmaier/OpenCodeDesktopNVDA/releases/tag/v0.2.0

Release 0.1.0 is available as `OpenCodeDesktopNVDA-0.1.0.nvda-addon`:
https://github.com/slohmaier/OpenCodeDesktopNVDA/releases/tag/v0.1.0

## Compatibility

Tested with NVDA 2026.3.2 / 2026.3.3 and unpatched OpenCode Desktop 2.6.4 and
2.6.6. Requires NVDA 2026.3.0 or later. A future OpenCode Desktop UI change
may require an add-on update.

## Building

Requirements: SCons, Python's `markdown` module for the interpreter running
SCons, and the bundled gettext tools (`xgettext.exe`, `msgfmt.exe`).

```
scons            # build the .nvda-addon package
scons install    # build and install into the current user's NVDA
python -m pytest tests -q
```
