import threading
import time

import addonHandler

addonHandler.initTranslation()

import api
import appModuleHandler
import config
import controlTypes
import speech
import textInfos
import UIAHandler
import vision
import winUser
from logHandler import log
from NVDAObjects import NVDAObjectTextInfo
from NVDAObjects.UIA import UIA as UIAObject

from . import geometry
from . import navigation

_UIA_CONST = UIAHandler.UIA
NAME_PROPERTY = _UIA_CONST.UIA_NamePropertyId
RECT_PROPERTY = _UIA_CONST.UIA_BoundingRectanglePropertyId
CONTROL_TYPE_PROPERTY = _UIA_CONST.UIA_ControlTypePropertyId
OFFSCREEN_PROPERTY = _UIA_CONST.UIA_IsOffscreenPropertyId
AUTOMATION_ID_PROPERTY = _UIA_CONST.UIA_AutomationIdPropertyId
FOCUSABLE_PROPERTY = _UIA_CONST.UIA_IsKeyboardFocusablePropertyId

CACHE_TTL = 0.25
EMPTY_CACHE_TTL = 0.05
QUERY_TIMEOUT = 0.5

_elementCache = {}
_documentCache = {}
_pointRefreshInFlight = set()
DOCUMENT_CACHE_TTL = 0.4
_firstResolutionLogged = False

_EDITABLE_ENTRY_IDS = frozenset({"prompt", "q-input", "search-input", "settings-search-input"})

_OVERLAY_ROLES = {
	getattr(controlTypes.Role, name)
	for name in ("MENU", "MENUBAR", "MENUITEM", "POPUPMENU", "DIALOG", "ALERT", "ALERTDIALOG")
	if hasattr(controlTypes.Role, name)
}

_EDITABLE_ROLES = {
	getattr(controlTypes.Role, name)
	for name in ("EDITABLETEXT", "PASSWORDEDIT", "COMBOBOX")
	if hasattr(controlTypes.Role, name)
}


def _call(obj, names, *args):
	for name in names:
		method = getattr(obj, name, None)
		if method is not None:
			return method(*args)
	raise AttributeError(names[0])


def _attr(obj, names, default=None):
	for name in names:
		try:
			value = getattr(obj, name)
		except Exception:
			continue
		if value is not None:
			return value
	return default


def _cached_value(element, property_id):
	try:
		return _call(element, ("GetCachedPropertyValue", "getCachedPropertyValue"), property_id)
	except Exception:
		return None


def _is_target_window(window_handle):
	if not window_handle:
		return False
	try:
		return winUser.getClassName(window_handle) == "RuneWindow"
	except Exception:
		return False


def _is_target_object(obj):
	try:
		return _is_target_window(obj.windowHandle)
	except Exception:
		return False


def _fetch_items(window_handle, min_dimension=2):
	result = {}
	done = threading.Event()

	def worker():
		try:
			handler = UIAHandler.handler
			client = handler.clientObject
			cache = _call(handler.baseCacheRequest, ("Clone", "clone"))
			for property_id in (RECT_PROPERTY, OFFSCREEN_PROPERTY, FOCUSABLE_PROPERTY):
				try:
					_call(cache, ("AddProperty", "addProperty"), property_id)
				except Exception:
					pass
			root = _call(
				client,
				("ElementFromHandleBuildCache", "elementFromHandleBuildCache"),
				window_handle,
				cache,
			)
			if not root:
				result["items"] = []
				return
			condition = _call(client, ("CreateTrueCondition", "createTrueCondition"))
			array = _call(
				root,
				("FindAllBuildCache", "findAllBuildCache"),
				UIAHandler.TreeScope_Subtree,
				condition,
				cache,
			)
			items = []
			count = _attr(array, ("length", "Length"), 0) if array else 0
			for index in range(count):
				try:
					element = _call(array, ("GetElement", "getElement"), index)
					name = str(_cached_value(element, NAME_PROPERTY) or "")
					automatic_id = str(_cached_value(element, AUTOMATION_ID_PROPERTY) or "")
					if not name.strip() and not navigation.is_message_container_id(automatic_id):
						continue
					rect = geometry.normalize_rect(_cached_value(element, RECT_PROPERTY))
					if rect is None:
						continue
					left, top, width, height = rect
					if width < min_dimension or height < min_dimension:
						continue
					control_type = _cached_value(element, CONTROL_TYPE_PROPERTY)
					offscreen = bool(_cached_value(element, OFFSCREEN_PROPERTY))
					focusable = bool(_cached_value(element, FOCUSABLE_PROPERTY))
					items.append(
						{
							"element": element,
							"name": name,
							"rect": rect,
							"controlType": int(control_type) if control_type is not None else 0,
							"automationId": automatic_id,
							"focusable": focusable,
							"offscreen": offscreen,
							"order": index,
						}
					)
				except Exception:
					continue
			result["items"] = items
		except Exception as error:
			result["error"] = repr(error)
		finally:
			done.set()

	UIAHandler.handler.MTAThreadQueue.put_nowait(worker)
	if not done.wait(QUERY_TIMEOUT):
		log.debug("OpenCodeDesktopNVDA: UIA tree query timed out")
		return []
	if result.get("error"):
		log.debugWarning("OpenCodeDesktopNVDA: UIA tree query failed: %s", result["error"])
		return []
	return result.get("items", [])


def _get_items(window_handle, force=False):
	now = time.time()
	cached = _elementCache.get(window_handle)
	if not force and cached is not None and now - cached["time"] < CACHE_TTL:
		return cached["items"]
	items = _fetch_items(window_handle)
	_elementCache[window_handle] = {"time": now, "items": items}
	return items


def _get_document_items(window_handle, force=False):
	now = time.time()
	cached = _documentCache.get(window_handle)
	if not force and cached is not None and now - cached["time"] < DOCUMENT_CACHE_TTL:
		return cached["items"]
	items = _fetch_items(window_handle, min_dimension=1)
	_documentCache[window_handle] = {"time": now, "items": items}
	_elementCache[window_handle] = {
		"time": now,
		"items": [
			item for item in items if item["rect"][2] >= 2 and item["rect"][3] >= 2
		],
	}
	return items


def _refreshPointCacheAsync(window_handle):
	if window_handle in _pointRefreshInFlight:
		return
	_pointRefreshInFlight.add(window_handle)

	def runner():
		try:
			items = _fetch_items(window_handle)
			_elementCache[window_handle] = {"time": time.time(), "items": items}
		except Exception:
			pass
		finally:
			_pointRefreshInFlight.discard(window_handle)

	threading.Thread(
		target=runner,
		name="OpenCodeDesktopNVDA-point-cache",
		daemon=True,
	).start()


def _find_element_at_point(window_handle, x, y):
	if not _is_target_window(window_handle):
		return None
	now = time.time()
	cached = _elementCache.get(window_handle)
	if cached is None or now - cached["time"] >= CACHE_TTL:
		_refreshPointCacheAsync(window_handle)
	items = cached["items"] if cached is not None else []
	candidate = geometry.choose_candidate(items, x, y)
	if candidate is None and (cached is None or now - cached["time"] >= EMPTY_CACHE_TTL):
		_refreshPointCacheAsync(window_handle)
	return candidate["element"] if candidate else None


def _text_pattern(obj):
	try:
		return obj.UIATextPattern
	except Exception:
		return None


_lineRectCache = {}
LINE_RECT_CACHE_TTL = 2.0


def _line_rects(obj, pattern):
	now = time.time()
	key = None
	try:
		name = getattr(obj, "name", "") or ""
		key = (getattr(obj, "windowHandle", 0), name)
		cached = _lineRectCache.get(key)
		if cached is not None and now - cached["time"] < LINE_RECT_CACHE_TTL:
			return cached["rects"]
	except Exception:
		key = None
	rects = []
	try:
		document_range = _attr(pattern, ("DocumentRange", "documentRange"))
		if callable(document_range):
			document_range = document_range()
		values = _call(document_range, ("GetBoundingRectangles", "getBoundingRectangles"))
		rects = geometry.parse_rects(values)
	except Exception:
		rects = []
	if not rects:
		try:
			rect = geometry.normalize_rect(_attr(obj, ("location", "Location")))
			if rect:
				rects = [rect]
		except Exception:
			rects = []
	if key is not None:
		if len(_lineRectCache) >= 64:
			_lineRectCache.clear()
		_lineRectCache[key] = {"time": now, "rects": rects}
	return rects


def _text_at_point(obj, pattern, x, y):
	name = getattr(obj, "name", "") or ""
	if not name.strip():
		return ""
	unit = config.conf["mouse"]["mouseTextUnit"]
	rects = _line_rects(obj, pattern)
	return geometry.mouse_text(name, rects, x, y, unit)


def _focus_key(obj):
	try:
		element = obj.UIAElement
		automation_id = _cached_value(element, AUTOMATION_ID_PROPERTY) or ""
		name = _cached_value(element, NAME_PROPERTY) or ""
		control_type = _cached_value(element, CONTROL_TYPE_PROPERTY)
		return (str(automation_id), str(name), int(control_type) if control_type is not None else 0)
	except Exception:
		return None


def _focus_in_overlay(focus):
	obj = focus
	for _ in range(10):
		if obj is None:
			return False
		try:
			if obj.role in _OVERLAY_ROLES:
				return True
		except Exception:
			pass
		try:
			obj = obj.parent
		except Exception:
			return False
	return False


class RuneMessageObject(UIAObject):
	_opencodeMessageText = ""

	def _get_name(self):
		text = getattr(self, "_opencodeMessageText", "")
		if text:
			return text
		return super()._get_name()


def _focus_is_editable(focus):
	try:
		if focus.role in _EDITABLE_ROLES:
			return True
	except Exception:
		pass
	try:
		element = focus.UIAElement
		control_type = _cached_value(element, CONTROL_TYPE_PROPERTY)
		return control_type in (50003, 50004)
	except Exception:
		return False


def _scroll_into_view(obj, target):
	try:
		obj.scrollIntoView()
	except Exception:
		pass
	if target.get("offscreen"):
		for block in target.get("blocks", ())[:1]:
			try:
				block_obj = UIAObject(windowHandle=obj.windowHandle, UIAElement=block["element"])
				block_obj.scrollIntoView()
			except Exception:
				pass


def _focus_target(target, window_handle):
	element = target["element"]
	try:
		obj = UIAObject(windowHandle=window_handle, UIAElement=element)
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: could not create target object", exc_info=True)
		return
	_scroll_into_view(obj, target)
	if target["kind"] == "text":
		try:
			api.setFocusObject(obj)
			api.setNavigatorObject(obj, isFocus=True)
		except Exception:
			log.debugWarning("OpenCodeDesktopNVDA: could not set virtual focus", exc_info=True)
		try:
			speech.cancelSpeech()
			speech.speakText(target["name"].strip())
		except Exception:
			log.exception("OpenCodeDesktopNVDA: could not speak text target")
		return
	try:
		obj.setFocus()
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: UIA setFocus failed", exc_info=True)
		try:
			api.setFocusObject(obj)
			obj.reportFocus()
		except Exception:
			pass


def _focus_message(target, window_handle):
	container = target.get("container") or {}
	element = target["element"]
	try:
		obj = RuneMessageObject(windowHandle=window_handle, UIAElement=element)
		obj._opencodeMessageText = target["name"]
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: could not create message object", exc_info=True)
		return
	_scroll_into_view(obj, target)
	try:
		api.setFocusObject(obj)
		api.setNavigatorObject(obj, isFocus=True)
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: could not set message focus", exc_info=True)
	try:
		speech.cancelSpeech()
		speech.speakText(target["name"])
	except Exception:
		log.exception("OpenCodeDesktopNVDA: could not speak message target")


def _redirect_from_point(window_handle, x, y):
	try:
		element = _find_element_at_point(window_handle, x, y)
		if not element:
			return None
		return UIAObject(windowHandle=window_handle, UIAElement=element)
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: redirect failed", exc_info=True)
		return None


class RunePointRedirectMixin:
	def objectFromPointRedirect(self, x, y):
		return _redirect_from_point(self.windowHandle, x, y)


class RuneWindowObject(UIAObject):
	def _get_states(self):
		states = super()._get_states()
		try:
			automation_id = str(_cached_value(self.UIAElement, AUTOMATION_ID_PROPERTY) or "")
		except Exception:
			automation_id = ""
		if automation_id in _EDITABLE_ENTRY_IDS:
			states.add(controlTypes.State.EDITABLE)
			states.discard(controlTypes.State.READONLY)
		return states

	def objectFromPointRedirect(self, x, y):
		return _redirect_from_point(self.windowHandle, x, y)

	def event_mouseMove(self, x, y):
		global _firstResolutionLogged
		try:
			pattern = _text_pattern(self)
			text = _text_at_point(self, pattern, x, y) if pattern else ""
			if not text:
				text = (getattr(self, "name", "") or "").strip()
			if not text:
				return
			report_role = bool(config.conf["mouse"]["reportObjectRoleOnMouseEnter"])
			speech_was_canceled = False
			if not getattr(self, "_mouseEntered", False) and report_role:
				speech.cancelSpeech()
				speech.speakObject(self, reason=controlTypes.OutputReason.MOUSE)
				speech_was_canceled = True
			self._mouseEntered = True
			try:
				vision.handler.handleMouseMove(self, x, y)
			except Exception:
				pass
			if config.conf["reviewCursor"]["followMouse"]:
				try:
					info = NVDAObjectTextInfo(self, textInfos.POSITION_FIRST)
					api.setReviewPosition(info, isCaret=True)
				except Exception:
					pass
			if getattr(self, "_opencodeLastMouseText", None) == text:
				return
			self._opencodeLastMouseText = text
			if not _firstResolutionLogged:
				_firstResolutionLogged = True
				log.info("OpenCodeDesktopNVDA: first mouse text resolved: %s", text[:80])
			if not speech_was_canceled:
				speech.cancelSpeech()
			speech.speakText(text)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: mouse echo failed")


class RuneRootObject(RuneWindowObject):
	def _get_treeInterceptorClass(self):
		from . import browse

		return browse.OpenCodeBrowseModeTreeInterceptor


class AppModule(appModuleHandler.AppModule):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self._tabIndex = -1
		self._tabKey = None
		self._messageIndex = -1
		self._messageKey = None
		self._firstTabLogged = False
		self._firstMessageLogged = False
		self._firstEntryLogged = False
		log.info("OpenCodeDesktopNVDA: app module loaded")
		self._streamWatcher = None

	def startStreamWatcher(self, window_handle):
		if self._streamWatcher is not None:
			return
		try:
			from .stream import StreamWatcher

			self._streamWatcher = StreamWatcher(self, window_handle)
			self._streamWatcher.start()
		except Exception:
			log.exception("OpenCodeDesktopNVDA: could not start stream watcher")

	def terminate(self, *args, **kwargs):
		if self._streamWatcher is not None:
			try:
				self._streamWatcher.stop()
			except Exception:
				pass
			self._streamWatcher = None
		super().terminate(*args, **kwargs)

	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		try:
			if not _is_target_object(obj):
				return
			if isinstance(obj, UIAObject):
				try:
					isRootWindow = obj.role == controlTypes.Role.WINDOW
				except Exception:
					isRootWindow = False
				overlay = RuneRootObject if isRootWindow else RuneWindowObject
				if overlay not in clsList:
					clsList.insert(0, overlay)
			elif RunePointRedirectMixin not in clsList:
				clsList.insert(0, RunePointRedirectMixin)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: overlay selection failed")

	def script_nextTabStop(self, gesture):
		"""Moves to the next tab stop."""
		self.moveTabStop(1, gesture)

	def script_previousTabStop(self, gesture):
		"""Moves to the previous tab stop."""
		self.moveTabStop(-1, gesture)

	def script_nextMessage(self, gesture):
		"""Moves to the next message."""
		self.moveMessage(1, gesture)

	def script_previousMessage(self, gesture):
		"""Moves to the previous message."""
		self.moveMessage(-1, gesture)

	def script_focusEntryField(self, gesture):
		"""Moves focus to the prompt entry field."""
		self.focusEntryField(gesture)

	def moveMessage(self, direction, gesture, force=False, windowHandle=None):
		try:
			focus = api.getFocusObject()
			if windowHandle is None:
				if (
					focus is None
					or not _is_target_object(focus)
					or (not force and _focus_is_editable(focus))
					or _focus_in_overlay(focus)
				):
					gesture.send()
					return
				windowHandle = focus.windowHandle
			elif not _is_target_window(windowHandle):
				gesture.send()
				return
			window_handle = windowHandle
			items = _get_items(window_handle)
			if navigation.has_overlay(items):
				gesture.send()
				return
			messages = navigation.build_messages(items)
			if not messages:
				self.moveTabStop(direction, gesture)
				return
			focus_key = _focus_key(focus) if focus is not None and _is_target_object(focus) else None
			if focus_key is not None and focus_key == self._messageKey and self._messageIndex >= 0:
				next_index = navigation.next_index(self._messageIndex, direction, len(messages))
			else:
				current = navigation.message_index_for_focus(items, messages, focus_key)
				if current >= 0:
					next_index = navigation.next_index(current, direction, len(messages))
				else:
					focus_item_order = navigation.focus_order(items, focus_key)
					next_index = navigation.next_target_order(messages, focus_item_order, direction)
			target = messages[next_index]
			self._messageKey = navigation.message_focus_key(target)
			self._messageIndex = next_index
			if not self._firstMessageLogged:
				self._firstMessageLogged = True
				log.info("OpenCodeDesktopNVDA: first complete message target: %s", target["name"][:80])
			_focus_message(target, window_handle)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: message navigation failed")

	def focusEntryField(self, gesture):
		try:
			focus = api.getFocusObject()
			if (
				focus is None
				or not _is_target_object(focus)
				or _focus_is_editable(focus)
				or _focus_in_overlay(focus)
			):
				gesture.send()
				return
			window_handle = focus.windowHandle
			items = _get_items(window_handle)
			if navigation.has_overlay(items):
				gesture.send()
				return
			target = navigation.build_entry_target(items)
			if target is None:
				return
			if not self._firstEntryLogged:
				self._firstEntryLogged = True
				log.info("OpenCodeDesktopNVDA: entry field target: %s", target["name"])
			_focus_target(target, window_handle)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: entry field focus failed")

	def moveTabStop(self, direction, gesture):
		try:
			focus = api.getFocusObject()
			if focus is None or not _is_target_object(focus) or _focus_in_overlay(focus):
				gesture.send()
				return
			window_handle = focus.windowHandle
			items = _get_items(window_handle)
			if navigation.has_overlay(items):
				gesture.send()
				return
			targets = navigation.build_targets(items)
			if not targets:
				gesture.send()
				return
			focus_key = _focus_key(focus)
			if focus_key is not None and focus_key == self._tabKey and self._tabIndex >= 0:
				next_index = navigation.next_index(self._tabIndex, direction, len(targets))
			else:
				focus_item_order = navigation.focus_order(items, focus_key)
				next_index = navigation.next_target_order(targets, focus_item_order, direction)
			target = targets[next_index]
			self._tabKey = navigation.target_key(target)
			self._tabIndex = next_index
			if not self._firstTabLogged:
				self._firstTabLogged = True
				log.info(
					"OpenCodeDesktopNVDA: first Tab target: %s (%s)",
					target["kind"],
					target["name"][:80],
				)
			_focus_target(target, window_handle)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: tab navigation failed")
			try:
				gesture.send()
			except Exception:
				pass
