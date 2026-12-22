import ctypes
import threading
import time

import api
import core
import speech
import ui
import UIAHandler
from logHandler import log

from . import (
	_cached_value,
	_call,
	_attr,
	geometry,
	AUTOMATION_ID_PROPERTY,
	CONTROL_TYPE_PROPERTY,
	NAME_PROPERTY,
	OFFSCREEN_PROPERTY,
	RECT_PROPERTY,
)
from .stream_model import StreamTracker, build_stream_snapshot

POLL_INTERVAL = 0.4
BACKGROUND_POLL_INTERVAL = 1.5
QUERY_TIMEOUT = 0.8

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.GetForegroundWindow.restype = ctypes.c_void_p
_user32.GetAncestor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
_user32.GetAncestor.restype = ctypes.c_void_p
_GA_ROOT = 2


def _isWindowForeground(window_handle):
	try:
		foreground = _user32.GetForegroundWindow()
		if not foreground:
			return False
		if foreground == window_handle:
			return True
		return _user32.GetAncestor(foreground, _GA_ROOT) == window_handle
	except Exception:
		return False


def _collect_items(window_handle):
	handler = UIAHandler.handler
	client = handler.clientObject
	cache = _call(handler.baseCacheRequest, ("Clone", "clone"))
	for property_id in (
		NAME_PROPERTY,
		AUTOMATION_ID_PROPERTY,
		CONTROL_TYPE_PROPERTY,
		RECT_PROPERTY,
		OFFSCREEN_PROPERTY,
	):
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
		return []
	condition = _call(client, ("CreateTrueCondition", "createTrueCondition"))
	array = _call(
		root,
		("FindAllBuildCache", "findAllBuildCache"),
		UIAHandler.TreeScope_Subtree,
		condition,
		cache,
	)
	count = _attr(array, ("length", "Length"), 0) if array else 0
	items = []
	for index in range(count):
		try:
			element = _call(array, ("GetElement", "getElement"), index)
			name = str(_cached_value(element, NAME_PROPERTY) or "")
			automation_id = str(_cached_value(element, AUTOMATION_ID_PROPERTY) or "")
			control_type = _cached_value(element, CONTROL_TYPE_PROPERTY)
			rect = geometry.normalize_rect(_cached_value(element, RECT_PROPERTY))
			if rect is None:
				continue
			offscreen = bool(_cached_value(element, OFFSCREEN_PROPERTY))
			items.append(
				{
					"element": element,
					"name": name,
					"automationId": automation_id,
					"controlType": int(control_type) if control_type is not None else 0,
					"rect": rect,
					"offscreen": offscreen,
					"order": index,
				},
			)
		except Exception:
			continue
	return items


def _expand_element(element):
	pattern_id = getattr(UIAHandler, "UIA_ExpandCollapsePatternId", 10005)
	pattern = element.GetCurrentPattern(pattern_id)
	pattern_interface = getattr(UIAHandler, "IUIAutomationExpandCollapsePattern", None)
	if pattern_interface is not None:
		pattern = pattern.QueryInterface(pattern_interface)
	pattern.Expand()


class StreamWatcher:
	def __init__(self, app_module, window_handle):
		self._appModule = app_module
		self._windowHandle = window_handle
		self._tracker = StreamTracker()
		self._stopEvent = threading.Event()
		self._thread = None
		self._firstStatusLogged = False
		self._firstThoughtLogged = False
		self._firstResponseLogged = False
		self._expandErrorLogged = False
		self._queryErrorLogged = False

	def start(self):
		if self._thread is not None and self._thread.is_alive():
			return
		self._thread = threading.Thread(
			target=self._run,
			name="OpenCodeDesktopNVDA-stream",
			daemon=True,
		)
		self._thread.start()
		log.info("OpenCodeDesktopNVDA: stream watcher started")

	def stop(self):
		self._stopEvent.set()
		log.info("OpenCodeDesktopNVDA: stream watcher stopped")

	def _run(self):
		while True:
			foreground = _isWindowForeground(self._windowHandle)
			interval = POLL_INTERVAL if foreground else BACKGROUND_POLL_INTERVAL
			if self._stopEvent.wait(interval):
				return
			self._pollOnce()

	def _pollOnce(self):
		result = {}
		done = threading.Event()

		def worker():
			try:
				items = _collect_items(self._windowHandle)
				snapshot = build_stream_snapshot(items)
				outcome = self._tracker.process(snapshot)
				for container_id in outcome["expand"]:
					entry = next(
						(item for item in snapshot["reasoning"] if item["id"] == container_id),
						None,
					)
					if entry is None:
						continue
					element = entry.get("triggerElement")
					if element is None:
						continue
					try:
						_expand_element(element)
					except Exception:
						if not self._expandErrorLogged:
							self._expandErrorLogged = True
							log.debugWarning("OpenCodeDesktopNVDA: thought expand failed", exc_info=True)
				result["announcements"] = outcome["announcements"]
			except Exception as error:
				result["error"] = repr(error)
			finally:
				done.set()

		try:
			UIAHandler.handler.MTAThreadQueue.put_nowait(worker)
		except Exception:
			return
		if not done.wait(QUERY_TIMEOUT):
			return
		if result.get("error") and not self._queryErrorLogged:
			self._queryErrorLogged = True
			log.debugWarning("OpenCodeDesktopNVDA: stream query failed: %s", result["error"])
		announcements = result.get("announcements")
		if announcements:
			core.callLater(0, self._announce, announcements)

	def _announce(self, announcements):
		try:
			foreground = api.getForegroundObject()
			if foreground is None or foreground.processID != self._appModule.processID:
				return
		except Exception:
			return
		for kind, text in announcements:
			text = (text or "").strip()
			if not text:
				continue
			log.info("OpenCodeDesktopNVDA: stream announce %s: %s", kind, text[:100])
			if kind == "status":
				if not self._firstStatusLogged:
					self._firstStatusLogged = True
					log.info("OpenCodeDesktopNVDA: announcing status: %s", text[:80])
				ui.message(text)
			elif kind == "thought":
				if not self._firstThoughtLogged:
					self._firstThoughtLogged = True
					log.info("OpenCodeDesktopNVDA: first thought text announced: %s", text[:80])
				speech.speakText(text)
			elif kind == "response":
				if not self._firstResponseLogged:
					self._firstResponseLogged = True
					log.info("OpenCodeDesktopNVDA: first streamed response text announced: %s", text[:80])
				speech.speakText(text)
