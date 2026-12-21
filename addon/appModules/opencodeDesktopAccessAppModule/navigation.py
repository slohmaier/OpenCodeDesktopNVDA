import re

TEXT_CONTROL_TYPE = 50020
EDIT_CONTROL_TYPE = 50004
MENU_CONTROL_TYPES = frozenset({50009, 50011})
TIMELINE_SCROLL_PREFIX = "scroll-ses_"
EXCLUDED_CONTROL_TYPES = frozenset({50026, 50030, 50032, 50033})
MESSAGE_CONTAINER_PATTERN = re.compile(r"^(?:u-msg_[A-Za-z0-9]+|t-msg_[A-Za-z0-9]+-\d+)$")
MESSAGE_TEXT_PATTERN = re.compile(r"^(?:b\d+|text-msg_[A-Za-z0-9]+)$")
ENTRY_FIELD_IDS = ("prompt", "search-input", "settings-search-input")


def is_message_container_id(automation_id):
	return bool(MESSAGE_CONTAINER_PATTERN.match(automation_id or ""))


def target_key(item):
	return (
		item.get("automationId") or "",
		item.get("name") or "",
		item.get("controlType") or 0,
	)


def message_focus_key(message):
	return message.get("focusKey") or target_key(message)


def _inside_center(rect, container):
	left, top, width, height = rect
	box_left, box_top, box_width, box_height = container
	center_x = left + width / 2.0
	center_y = top + height / 2.0
	return (
		box_left <= center_x <= box_left + box_width
		and box_top <= center_y <= box_top + box_height
	)


def _is_timeline_scroll(item):
	aid = item.get("automationId") or ""
	left, top, width, height = item["rect"]
	return aid.startswith(TIMELINE_SCROLL_PREFIX) and width > 0 and height > 0


def _largest_timeline(items):
	timeline = None
	for item in items:
		if not _is_timeline_scroll(item):
			continue
		item_area = item["rect"][2] * item["rect"][3]
		if timeline is None or item_area > timeline["rect"][2] * timeline["rect"][3]:
			timeline = item
	return timeline


def has_overlay(items):
	for item in items:
		if item.get("offscreen"):
			continue
		if item.get("controlType") not in MENU_CONTROL_TYPES:
			continue
		left, top, width, height = item["rect"]
		if width >= 2 and height >= 2:
			return True
	return False


def build_targets(items):
	timeline = _largest_timeline(items)
	timeline_rect = timeline["rect"] if timeline is not None else None
	text_targets = []
	control_targets = []
	for index, item in enumerate(items):
		name = (item.get("name") or "").strip()
		if not name:
			continue
		left, top, width, height = item["rect"]
		if width < 2 or height < 2:
			continue
		order = item.get("order", index)
		aid = item.get("automationId") or ""
		control_type = item.get("controlType")
		is_text_block = control_type == TEXT_CONTROL_TYPE and aid != "title-heading"
		if is_text_block and (timeline_rect is None or _inside_center(item["rect"], timeline_rect)):
			target = dict(item)
			target["kind"] = "text"
			target["order"] = order
			text_targets.append(target)
			continue
		if (
			item.get("focusable")
			and control_type not in EXCLUDED_CONTROL_TYPES
			and not aid.startswith(TIMELINE_SCROLL_PREFIX)
		):
			target = dict(item)
			target["kind"] = "control"
			target["order"] = order
			control_targets.append(target)
	targets = text_targets + control_targets
	targets.sort(key=lambda target: target["order"])
	return targets


def build_messages(items):
	containers = []
	for index, item in enumerate(items):
		if not is_message_container_id(item.get("automationId")):
			continue
		left, top, width, height = item["rect"]
		if width < 2 or height < 2:
			continue
		containers.append(item)
	containers.sort(key=lambda item: item.get("order", 0))
	messages = []
	for container in containers:
		blocks = _message_blocks(items, container)
		if not blocks:
			continue
		text = "\n".join((block.get("name") or "").strip() for block in blocks).strip()
		if not text:
			continue
		container_rect = container["rect"]
		target = {
			"kind": "message",
			"name": text,
			"blocks": blocks,
			"container": container,
			"element": container["element"],
			"rect": container_rect,
			"order": container.get("order", 0),
			"automationId": container.get("automationId") or "",
			"controlType": container.get("controlType") or 0,
			"focusable": False,
			"offscreen": bool(container.get("offscreen")),
			"focusKey": target_key(container),
		}
		messages.append(target)
	messages.sort(key=lambda message: message["order"])
	return messages


def _message_blocks(items, container):
	container_rect = container["rect"]
	blocks = []
	for index, item in enumerate(items):
		if item is container:
			continue
		if item.get("controlType") != TEXT_CONTROL_TYPE:
			continue
		aid = item.get("automationId") or ""
		if aid == "title-heading" or not MESSAGE_TEXT_PATTERN.match(aid):
			continue
		if not (item.get("name") or "").strip():
			continue
		left, top, width, height = item["rect"]
		if width < 2 or height < 2:
			continue
		if not _inside_center(item["rect"], container_rect):
			continue
		block = dict(item)
		block["order"] = item.get("order", index)
		blocks.append(block)
	blocks.sort(key=lambda block: block["order"])
	return blocks


def build_entry_target(items):
	for wanted in ENTRY_FIELD_IDS:
		for index, item in enumerate(items):
			if (item.get("automationId") or "") != wanted:
				continue
			if item.get("offscreen") or not item.get("focusable"):
				continue
			left, top, width, height = item["rect"]
			if width < 2 or height < 2:
				continue
			target = dict(item)
			target["kind"] = "control"
			target["order"] = item.get("order", index)
			return target
	for index, item in enumerate(items):
		if item.get("controlType") != EDIT_CONTROL_TYPE:
			continue
		if item.get("offscreen") or not item.get("focusable"):
			continue
		if not (item.get("name") or "").strip():
			continue
		left, top, width, height = item["rect"]
		if width < 2 or height < 2:
			continue
		target = dict(item)
		target["kind"] = "control"
		target["order"] = item.get("order", index)
		return target
	return None


def focus_order(items, key):
	if key is None:
		return None
	for index, item in enumerate(items):
		if target_key(item) == key:
			return item.get("order", index)
	return None


def message_index_for_focus(items, messages, key):
	if key is None:
		return -1
	for index, message in enumerate(messages):
		if message_focus_key(message) == key:
			return index
	focus_item = None
	for index, item in enumerate(items):
		if target_key(item) == key:
			focus_item = item
			break
	if focus_item is None:
		return -1
	for index, message in enumerate(messages):
		for block in message.get("blocks", ()):
			if block.get("order") == focus_item.get("order"):
				return index
		container = message.get("container")
		if container and _inside_center(focus_item["rect"], container["rect"]):
			return index
	return -1


def next_target_order(targets, focus_item_order, direction):
	if not targets:
		return -1
	if focus_item_order is None:
		return 0 if direction > 0 else len(targets) - 1
	if direction > 0:
		for index, target in enumerate(targets):
			if target["order"] > focus_item_order:
				return index
		return 0
	for index in range(len(targets) - 1, -1, -1):
		if targets[index]["order"] < focus_item_order:
			return index
	return len(targets) - 1


def next_index(current_index, direction, count):
	if count <= 0:
		return -1
	if current_index < 0 or current_index >= count:
		return 0 if direction > 0 else count - 1
	return (current_index + direction) % count
