# -*- coding: UTF-8 -*-

# Build customizations
# Change this file instead of sconstruct or manifest files, whenever possible.


def _(arg):
	return arg


addon_info = {
	# add-on Name/identifier, internal for NVDA
	"addon_name": "OpenCodeDesktopNVDA",
	# Translators: Summary for this add-on
	"addon_summary": _("OpenCode Desktop NVDA"),
	# Translators: Long description to be shown for this add-on on add-on information from add-ons manager
	"addon_description": _(
		"""Accessibility improvements for the OpenCode Desktop 2.6.x Rune UI.
Fixes NVDA Mouse Echo over message text, adds Tab and Shift+Tab navigation in session, start/home and settings views, m and Shift+m for complete message and section navigation, and e to focus the entry field of the current view."""
	),
	# Translators: Changelog shown for this add-on in the add-on store.
	"addon_changelog": _(
		"""0.2.0: App module moved to the unique module name opencodeDesktopAccessAppModule and mapped to opencode-desktop by a small global plugin, so this add-on takes precedence when both it and OpenCode NVDA are installed. An opencode-desktop shim lets NVDA load the app module before global plugins when OpenCode Desktop is already focused at startup; the global plugin also refreshes a stale app module and attaches to running processes.
0.1.0: Initial release. Mouse Echo over message text; Tab and Shift+Tab navigation in session, start/home and settings views; m and Shift+m for complete messages; e to focus the entry field. Tested with OpenCode Desktop 2.6.4 (2.6.6 UIA probed)."""
	),
	"addon_version": "0.2.0",
	"addon_author": "Stefan Lohmaier <stefan@slohmaier.de>",
	"addon_url": "https://github.com/slohmaier/OpenCodeDesktopNVDA",
	"addon_docFileName": "readme.html",
	"addon_minimumNVDAVersion": "2026.3.0",
	"addon_lastTestedNVDAVersion": "2026.3.3",
	"addon_updateChannel": None,
}

pythonSources = [
	"addon/appModules/opencode-desktop/*.py",
	"addon/appModules/opencodeDesktopAccessAppModule/*.py",
	"addon/globalPlugins/opencodeDesktopAccess/*.py",
]

i18nSources = pythonSources + ["buildVars.py"]

excludedFiles = [
	"appModules/opencode-desktop/__pycache__",
	"appModules/opencodeDesktopAccessAppModule/__pycache__",
	"globalPlugins/opencodeDesktopAccess/__pycache__",
]

baseLanguage = "en"

markdownExtensions = []
