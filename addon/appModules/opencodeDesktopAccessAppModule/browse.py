import time

import api
import browseMode
import config
import controlTypes
import locationHelper
import textInfos
import winUser
from browseMode import BrowseModeDocumentTextInfo, BrowseModeDocumentTreeInterceptor, TextInfoQuickNavItem
from logHandler import log
from NVDAObjects.UIA import UIA as UIAObject
from textInfos.offsets import Offsets

from . import _get_document_items
from .browse_model import build_model


def _block_role(block):
	kind = block["kind"]
	if kind == "heading":
		return controlTypes.Role.HEADING
	if kind == "button":
		return controlTypes.Role.BUTTON
	if kind == "link":
		return controlTypes.Role.LINK
	if kind == "edit":
		return controlTypes.Role.EDITABLETEXT
	if kind == "tab":
		return controlTypes.Role.TAB
	return controlTypes.Role.STATICTEXT


class OpenCodeTextInfo(BrowseModeDocumentTextInfo, textInfos.offsets.OffsetsTextInfo):
	detectFormattingAfterCursorMaybeSlow = False

	def _getStoryLength(self):
		return len(self.obj.model.text)

	def _getStoryText(self):
		return self.obj.model.text

	def _getTextRange(self, start, end):
		return self.obj.model.text[start:end]

	def _getCharacterOffsets(self, offset):
		return offset, min(offset + 1, self._getStoryLength())

	def _getWordOffsets(self, offset):
		text = self._getStoryText()
		if not text:
			return 0, 0
		offset = max(0, min(offset, len(text) - 1))
		if text[offset].isspace():
			return offset, offset + 1
		start = offset
		while start > 0 and not text[start - 1].isspace():
			start -= 1
		end = offset
		while end < len(text) and not text[end].isspace():
			end += 1
		return start, end

	def _getLineOffsets(self, offset):
		text = self._getStoryText()
		if not text:
			return 0, 0
		offset = max(0, min(offset, len(text) - 1))
		start = text.rfind("\n", 0, offset) + 1
		end = text.find("\n", offset)
		if end < 0:
			end = len(text)
		else:
			end += 1
		return start, end

	def _getParagraphOffsets(self, offset):
		block = self.obj.model.block_at(offset)
		if block is None:
			return 0, 0
		return block["start"], block["end"]

	def _getCaretOffset(self):
		return self.obj.caretOffset

	def _setCaretOffset(self, offset):
		self.obj.setCaret(offset)

	def _getSelectionOffsets(self):
		return self.obj.selectionStart, self.obj.selectionEnd

	def _setSelectionOffsets(self, start, end):
		self.obj.setSelection(start, end)

	def _getNVDAObjectFromOffset(self, offset):
		block = self.obj.model.block_at(offset)
		if block is None:
			return self.obj.rootNVDAObject
		return self.obj.object_for_block(block)

	def _getOffsetsFromNVDAObject(self, obj):
		if obj is self.obj.rootNVDAObject:
			return 0, self._getStoryLength()
		target_element = getattr(obj, "UIAElement", None)
		if target_element is not None:
			for block in self.obj.model.blocks:
				element = block.get("element")
				if element is not None and element == target_element:
					return block["start"], block["end"]
		automation_id = str(getattr(obj, "UIAAutomationId", "") or "")
		name = str(getattr(obj, "name", "") or "")
		if automation_id or name:
			for block in self.obj.model.blocks:
				if automation_id and block["automationId"] != automation_id:
					continue
				if name and block["name"] != name:
					continue
				return block["start"], block["end"]
		raise LookupError

	def _getBoundingRectFromOffset(self, offset):
		block = self.obj.model.block_at(offset)
		if block is None or not block.get("rect"):
			raise LookupError
		left, top, width, height = block["rect"]
		return locationHelper.RectLTWH(left, top, width, height)

	def _getOffsetFromPoint(self, x, y):
		matches = []
		for block in self.obj.model.blocks:
			rect = block.get("rect")
			if not rect:
				continue
			left, top, width, height = rect
			if width <= 0 or height <= 0:
				continue
			if left <= x <= left + width and top <= y <= top + height:
				matches.append((width * height, block["start"]))
		if not matches:
			raise LookupError
		matches.sort()
		return matches[0][1]

	def _controlFieldForBlock(self, block):
		obj = self.obj.object_for_block(block)
		field = textInfos.ControlField()
		role = _block_role(block)
		field["role"] = role
		field["name"] = block["name"]
		try:
			field["states"] = set(obj.states)
		except Exception:
			field["states"] = set()
		if role == controlTypes.Role.HEADING:
			field["level"] = block["level"] or 1
		return field

	def getTextWithFields(self, formatConfig=None):
		if not formatConfig:
			formatConfig = config.conf["documentFormatting"]
		commands = []
		if self._startOffset >= self._endOffset:
			return commands
		offset = self._startOffset
		while offset < self._endOffset:
			block = self.obj.model.block_at(offset)
			if block is None:
				break
			segmentStart = max(offset, block["start"])
			segmentEnd = min(self._endOffset, block["end"])
			if segmentEnd <= segmentStart:
				break
			field = self._controlFieldForBlock(block)
			commands.append(textInfos.FieldCommand("controlStart", field))
			commands.append(self._getTextRange(segmentStart, segmentEnd))
			endField = textInfos.ControlField()
			endField["role"] = field["role"]
			commands.append(textInfos.FieldCommand("controlEnd", endField))
			offset = segmentEnd
		return commands


class OpenCodeQuickNavItem(TextInfoQuickNavItem):
	@property
	def obj(self):
		try:
			return self.textInfo.NVDAObjectAtStart
		except Exception:
			return None


def _matchesBlock(block, itemType):
	if itemType == "heading":
		return block["kind"] == "heading"
	if itemType.startswith("heading"):
		level = itemType[len("heading") :]
		return block["kind"] == "heading" and str(block["level"]) == level
	if itemType == "button":
		return block["kind"] == "button"
	if itemType == "link":
		return block["kind"] == "link"
	if itemType == "edit":
		return block["kind"] == "edit"
	if itemType == "formField":
		return block["kind"] in ("edit", "button", "tab")
	if itemType == "focusable":
		return bool(block["focusable"])
	raise NotImplementedError(itemType)


class OpenCodeBrowseModeTreeInterceptor(BrowseModeDocumentTreeInterceptor):
	TextInfo = OpenCodeTextInfo
	__gestures = {
		"kb:m": "nextMessage",
		"kb:shift+m": "previousMessage",
		"ts(browse):2finger_flickUp": "ignoreTouchFlick",
		"ts(browse):2finger_flickDown": "ignoreTouchFlick",
		"ts(browse):2finger_flickLeft": "ignoreTouchFlick",
		"ts(browse):2finger_flickRight": "ignoreTouchFlick",
	}

	def __init__(self, rootNVDAObject):
		self.windowHandle = rootNVDAObject.windowHandle
		self._model = None
		self._lastRefresh = 0.0
		self._objects = {}
		self.caretOffset = 0
		self.selectionStart = 0
		self.selectionEnd = 0
		super().__init__(rootNVDAObject)
		self._refreshDocument(force=True)
		log.info("OpenCodeDesktopNVDA: browse mode interceptor created")
		try:
			rootNVDAObject.appModule.startStreamWatcher(self.windowHandle)
		except Exception:
			log.debugWarning("OpenCodeDesktopNVDA: could not start stream watcher", exc_info=True)

	def _get_isAlive(self):
		try:
			return bool(winUser.isWindow(self.windowHandle) and winUser.getClassName(self.windowHandle) == "RuneWindow")
		except Exception:
			return False

	def terminate(self):
		log.info("OpenCodeDesktopNVDA: browse mode interceptor terminated")
		super().terminate()

	def __contains__(self, obj):
		try:
			if obj is self.rootNVDAObject:
				return True
			return obj.windowHandle == self.windowHandle or winUser.getClassName(obj.windowHandle) == "RuneWindow"
		except Exception:
			return False

	def _refreshDocument(self, force=False):
		now = time.time()
		if not force and self._model is not None and now - self._lastRefresh < 0.5:
			return
		oldModel = self._model
		oldKey = None
		oldIndex = None
		oldRelative = 0
		if oldModel is not None and oldModel.blocks:
			oldIndex = oldModel.block_index_at(self.caretOffset)
			oldBlock = oldModel.blocks[oldIndex]
			oldKey = oldBlock["key"]
			oldRelative = self.caretOffset - oldBlock["start"]
		items = _get_document_items(self.windowHandle, force=force)
		newModel = build_model(items)
		self._model = newModel
		self._lastRefresh = now
		self._objects = {}
		length = len(newModel.text)
		if oldKey is not None:
			newIndex = newModel.find_block_index(oldKey, oldIndex)
			if newIndex is not None:
				block = newModel.blocks[newIndex]
				self.caretOffset = min(block["start"] + oldRelative, max(block["end"] - 1, block["start"]))
			else:
				self.caretOffset = min(self.caretOffset, max(length - 1, 0))
		self.caretOffset = max(0, min(self.caretOffset, max(length - 1, 0)))
		self.selectionStart = max(0, min(self.selectionStart, length))
		self.selectionEnd = max(0, min(self.selectionEnd, length))

	@property
	def model(self):
		if self._model is None:
			self._refreshDocument(force=True)
		return self._model

	def setCaret(self, offset):
		length = len(self.model.text)
		offset = max(0, min(int(offset), max(length - 1, 0)))
		self.caretOffset = offset
		self.selectionStart = offset
		self.selectionEnd = offset

	def setSelection(self, start, end):
		length = len(self.model.text)
		self.selectionStart = max(0, min(int(start), length))
		self.selectionEnd = max(0, min(int(end), length))
		if self.selectionStart == self.selectionEnd:
			self.caretOffset = max(0, min(self.selectionStart, max(length - 1, 0)))

	def object_for_block(self, block):
		key = block["key"]
		obj = self._objects.get(key)
		if obj is not None:
			return obj
		element = block.get("element")
		if element is None:
			return self.rootNVDAObject
		try:
			obj = UIAObject(windowHandle=self.windowHandle, UIAElement=element)
		except Exception:
			log.debugWarning("OpenCodeDesktopNVDA: could not create browse object", exc_info=True)
			obj = self.rootNVDAObject
		self._objects[key] = obj
		return obj

	def _iterNodesByType(self, itemType, direction="next", pos=None):
		self._refreshDocument()
		model = self.model
		startOffset = getattr(pos, "_startOffset", None) if pos is not None else None
		if direction == "up":
			offset = startOffset if startOffset is not None else self.caretOffset
			block = model.block_at(offset)
			if block is not None and _matchesBlock(block, itemType):
				info = self.makeTextInfo(Offsets(block["start"], block["end"]))
				yield OpenCodeQuickNavItem(itemType, self, info)
			return
		if direction not in ("next", "previous"):
			raise ValueError(f"unknown direction: {direction}")
		if startOffset is None:
			startOffset = -1 if direction == "next" else len(model.text) + 1
		blocks = model.blocks if direction == "next" else reversed(model.blocks)
		for block in blocks:
			if not _matchesBlock(block, itemType):
				continue
			if direction == "next" and block["start"] <= startOffset:
				continue
			if direction == "previous" and block["start"] >= startOffset:
				continue
			info = self.makeTextInfo(Offsets(block["start"], block["end"]))
			yield OpenCodeQuickNavItem(itemType, self, info)

	def script_disablePassThrough(self, gesture):
		wasPassThrough = self.passThrough
		super().script_disablePassThrough(gesture)
		if wasPassThrough and not self.passThrough:
			gesture.send()

	script_disablePassThrough.ignoreTreeInterceptorPassThrough = True

	def _appModule(self):
		try:
			return self.rootNVDAObject.appModule
		except Exception:
			return None

	def script_nextMessage(self, gesture):
		"""Moves to the next message in browse mode."""
		appModule = self._appModule()
		if appModule is not None and hasattr(appModule, "moveMessage"):
			appModule.moveMessage(1, gesture, force=True, windowHandle=self.windowHandle)
		else:
			gesture.send()

	def script_previousMessage(self, gesture):
		"""Moves to the previous message in browse mode."""
		appModule = self._appModule()
		if appModule is not None and hasattr(appModule, "moveMessage"):
			appModule.moveMessage(-1, gesture, force=True, windowHandle=self.windowHandle)
		else:
			gesture.send()

	def script_ignoreTouchFlick(self, gesture):
		"""Ignores synthetic two-finger scroll flicks emitted by NaturalTwoFingerScrolling."""
		pass
