# AGENTS.md - OpenCode Desktop NVDA

NVDA app-module add-on (add-on ID `OpenCodeDesktopNVDA`) that improves
accessibility of the OpenCode Desktop Rune UI. It must work with the unpatched
OpenCode UI.

## Build and test

```
scons            # package .nvda-addon
scons install    # build and install into %APPDATA%\nvda\addons
scons pot        # regenerate translation template
scons updatePo   # merge template into all .po files
python -m pytest tests -q
flake8 addon/appModules/opencodeDesktopAccessAppModule addon/globalPlugins buildVars.py
```

`xgettext.exe` and `msgfmt.exe` are committed in the repository root because
they are not on PATH on the development machine. The SCons interpreter needs
Python's `markdown` module for the readme HTML.

After installing or changing the add-on, restart NVDA or reload app modules
with NVDA+Control+F3 once the add-on is loaded. On the development machine,
quit the installed NVDA with `nvda_noUIAccess.exe --quit` and start the normal
UI-access copy via `C:\ProgramData\Microsoft\Windows\Start Menu\Programs\NVDA\NVDA.lnk`
(launching through the Start Menu shortcut works without an elevation prompt).
Do not use `sudo` for NVDA; it opens a UAC consent dialog on the secure desktop
and blocks automation.

## Layout

- `addon/appModules/opencode-desktop/__init__.py` - executable-name shim that
  re-exports `AppModule` from `opencodeDesktopAccessAppModule`, so NVDA loads
  our app module even before global plugins register the executable alias.
- `addon/globalPlugins/opencodeDesktopAccess/__init__.py` - global plugin that
  maps the `opencode-desktop` executable to the unique
  `opencodeDesktopAccessAppModule` app module, refreshes a stale base app
  module if one was cached before the alias was registered at startup, and
  unregisters the alias on terminate.
- `addon/appModules/opencodeDesktopAccessAppModule/__init__.py` - app module
  for OpenCode Desktop: overlay class, UIA tree query, Mouse Echo handling and
  virtual Tab navigation scripts.
- `addon/appModules/opencodeDesktopAccessAppModule/geometry.py` - pure
  point-to-rectangle selection and mouse text extraction, no NVDA imports,
  covered by tests.
- `addon/appModules/opencodeDesktopAccessAppModule/navigation.py` - pure target
  building and Tab index helpers for message blocks and controls, covered by
  tests.
- `addon/appModules/opencodeDesktopAccessAppModule/browse_model.py` - pure
  virtual document model built from OpenCode UIA items, covered by tests.
- `addon/appModules/opencodeDesktopAccessAppModule/browse.py` - NVDA
  OpenCodeTextInfo and OpenCodeBrowseModeTreeInterceptor for browse mode,
  quick navigation, focus/input mode and `m`/`Shift+m` message navigation.
- `addon/appModules/opencodeDesktopAccessAppModule/stream_model.py` - pure
  streaming snapshot/tracker (statuses, reasoning blocks, assistant response
  deltas), covered by tests.
- `addon/appModules/opencodeDesktopAccessAppModule/stream.py` - background UIA
  watcher started by the browse interceptor; announces status changes, expands
  new Thought triggers and speaks streamed thought/response deltas when
  OpenCode is foreground.
- `tests/` - pytest unit tests for the pure modules.
- `submission/` - NVDA Add-on Store submission policy and per-release packets
  (form values, release URL, SHA256 checksum).
- `addon/locale/<lang>/LC_MESSAGES/nvda.po` - translations, tracked in git.
- `buildVars.py` - add-on metadata and the list of source files.
- Generated and git-ignored: `.mo`, `.html`, generated `.ini`, `.nvda-addon`,
  `addon/doc/en/`.

## Conventions

- Tabs for indentation, maximum line length 110 (see `flake8.ini`).
- All user-facing strings in `_()` with a `Translators:` comment above.
- Base language English; German is maintained as the author's language.
- Update `TASKS.md` and the docs with every change.
- No settings dialog is planned unless a real user need appears; the add-on
  must work out of the box for the unpatched OpenCode Desktop UI.
- Versioning: keep an independent numeric add-on version (2-3 parts, e.g.
  0.1.0; NVDA rejects four-part versions). Do not mirror the OpenCode version
  in the add-on version; list the supported/tested OpenCode Desktop versions
  in the readme, description, changelog and TASKS instead.

## Release and external actions policy

- Repository creation, pushes, GitHub releases, release notes, issues, pull
  requests and any other posting are done personally by the maintainer.
- Never use the GitHub API, `gh`, `git push` or any other external service/API
  for repository, release or issue actions. Create and edit files locally only.
- Never contact NV Access or NVDA maintainers, never open PRs/issues/tickets and
  never send mails for the NVDA Add-on Store or anything else.
- Never submit the add-on to the NVDA Add-on Store and never update store
  listings; submission and store updates are done personally by the maintainer.

## Known constraints

- Target executable is `opencode-desktop.exe` (`opencode-desktop` on macOS/Linux);
  the window class is `RuneWindow`. The app module must not depend on our
  desktop plugin or on any OpenCode patches.
- The app module is named `opencodeDesktopAccessAppModule`, not
  `opencode-desktop`, to avoid the module-name collision with the OpenCode NVDA
  add-on. The global plugin registers the executable alias with
  `appModuleHandler.registerExecutableWithAppModule`; keep both names unique.
- NVDA loads one app module per process. If OpenCode NVDA is installed too, the
  registered alias makes this add-on take precedence; both cannot be active
  together.
- On OpenCode Desktop 2.6.6, NVDA resolves the window under the pointer as an
  IAccessible `Groupbox`, not a UIA object. `RunePointRedirectMixin` is added
  to non-UIA objects in RuneWindow so they also redirect points into the named
  UIA elements; keep this alongside RuneWindowObject.
- The OpenCode prompt is a UIA ComboBox (`prompt`, also `q-input`,
  `search-input`, `settings-search-input`). `RuneWindowObject` adds
  `State.EDITABLE` for these IDs so NVDA's edit-controls-only typing echo
  speaks typed characters.
- Browse mode: `RuneRootObject` exposes `OpenCodeBrowseModeTreeInterceptor`
  through `treeInterceptorClass`; the interceptor builds a virtual document
  from `_get_document_items(..., min_dimension=1)`. Keep app-level gestures
  out of AppModule while the interceptor is active, because AppModule gestures
  override interceptor quick-nav gestures (`e`, Tab, `m`). The interceptor
  owns `kb:m`/`kb:shift+m` and delegates to `AppModule.moveMessage` with
  `windowHandle`/`force=True`. Keep `caretOffset` synchronized when a collapsed
  selection is set (`setSelection`), otherwise Enter activates block 0 (the
  OpenCode menu button). `script_disablePassThrough` leaves input mode and
  forwards Escape to OpenCode after the mode switch. Text blocks must use
  `controlTypes.Role.STATICTEXT` (there is no `Role.TEXT`). Scripts that do not
  pass a gesture through need a docstring; NVDA treats scripts without a
  docstring as intercepted command scripts and can queue following unbound
  gestures into a `gesture.send()` lambda. Bind `ts(browse):2finger_flick*` to
  `ignoreTouchFlick` so NaturalTwoFingerScrolling's synthetic flicks do not hit
  that fallback in browse mode. `_line_rects` caches text-pattern line
  rectangles per window and element name for `LINE_RECT_CACHE_TTL` (2 s) so
  Mouse Echo mouse moves do not repeat UIA queries.
- Streaming: UIA event handlers were tested with temporary diagnostics
  (`event_nameChange`, `event_textChange`, `event_valueChange`,
  `event_stateChange`, `event_liveRegionChange`, notifications); OpenCode
  2.6.6 emitted only a shell `UIA_notification`, not streaming or thought
  events, so the polling watcher is required. `stream.py` polls every 0.4 s on
  `UIAHandler.handler.MTAThreadQueue`.
  First snapshot is a silent baseline; it expands the latest collapsed
  reasoning trigger only when a status is active. New thought triggers are
  expanded once via `UIA_ExpandCollapsePatternId` (10005). Thought containers
  are `th-msg_*` with `trigger` button names starting "Thought"; assistant
  containers match `^t-msg_[A-Za-z0-9]+-\d+$`; text blocks match `^b\d+$`.
  Statuses are visible `aid=a` text items inside `status*` groups, announced
  individually when newly appearing; a change of the first/primary status
  (for example Working to Thinking) is announced even if that name appeared
  earlier. A new reasoning container announces Thinking if the status list
  does not already include it. When a container ID
  is replaced, text that starts with the removed container's text is treated
  as a continuation and only the delta is spoken, preventing duplicate
  message reading. Speech runs on the main thread only when the foreground
  process is the OpenCode process. Polling uses 0.4 s in foreground and 1.5 s
  in background (state still updates silently). Point lookup
  (`_find_element_at_point`) must never block the main thread: it answers from
  `_elementCache` immediately and refreshes via `_refreshPointCacheAsync` on a
  daemon thread; `_get_document_items` primes `_elementCache` from the browse
  document. Other add-ons such as NaturalTwoFingerScrolling call
  `objectFromPoint` for their scroll indicator.
- Menus/popups: UIA menus are visible while the OpenCode application menu is
  open (`popup-menu`, `popup-item-app-menu-*`); existing `has_overlay` keeps
  message navigation native then and browse mode inherits NVDA focus mode.
  The menu is reachable through the "OpenCode menu" `app-menu` button via
  browse button quick-nav (`b`); single Alt is not bindable as an NVDA script
  gesture (modifier-only gestures are ignored by NVDA).
- Rune's UIA provider returns generic unnamed groups such as `knobs-layer`
  (2.6.4) or `overlay-target-popovers` (2.6.6) from UIA `ElementFromPoint`,
  even though named Text elements exist in the UIA tree with valid bounding
  rectangles. NVDA Mouse Echo therefore receives an unnamed group.
- Rune's UIA TextPattern supports `DocumentRange.GetText` and
  `GetBoundingRectangles`, but `RangeFromPoint` returns an empty range.
  Mouse Echo text must be derived from the element name and line rectangles.
- Message text elements are not keyboard focusable (`IsKeyboardFocusable`
  false). Tab navigation is virtual: Tab/Shift+Tab move through named controls
  and visible/offscreen text blocks in UIA tree order, using real UIA focus
  for focusable controls and `api.setFocusObject` plus speech for text blocks.
  Menus and dialogs keep native Tab handling.
- Complete messages are grouped from `u-msg_<id>` (user) and
  `t-msg_<id>-<n>` (assistant) containers; `m`/`Shift+m` read all text blocks
  of a message joined with newlines, including offscreen messages. When no
  message containers exist (start/home, settings), `m`/`Shift+m` fall back to
  the Tab target list.
- `e` focuses the entry field of the active view: `prompt` in a session,
  `search-input` on the start/home view, `settings-search-input` on settings,
  with a fallback to the first visible Edit control. While focus is in an
  editable field (Edit, ComboBox or editable roles), single letters `e` and
  `m` pass through to typing; Tab still uses virtual navigation.
- Views audited live on 2.6.4: session/coding view (`timeline` and
  `scroll-ses_*`), start/home view (`home`, `search-input`, session rows),
  settings (`settings-page`, `settings-search-input`, `settings-nav-*`).
- The contract is the unpatched Rune UIA tree; changes in a future OpenCode
  version may require updating the UIA names or roles after probing again.
