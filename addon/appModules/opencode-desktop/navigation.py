TEXT_CONTROL_TYPE = 50020
MENU_CONTROL_TYPES = frozenset({50009, 50011})
TIMELINE_SCROLL_PREFIX = "scroll-ses_"
EXCLUDED_CONTROL_TYPES = frozenset({50026, 50030, 50032, 50033})


def target_key(item):
	return (
		item.get("automationId") or "",
		item.get("name") or "",
		item.get("controlType") or 0,
	)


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


def has_overlay(items):
	for item in items:
		if item.get("controlType") not in MENU_CONTROL_TYPES:
			continue
		left, top, width, height = item["rect"]
		if width >= 2 and height >= 2:
			return True
	return False


def build_targets(items):
	timeline = None
	for item in items:
		if _is_timeline_scroll(item):
			item_area = item["rect"][2] * item["rect"][3]
			if timeline is None or item_area > timeline["rect"][2] * timeline["rect"][3]:
				timeline = item
	if timeline is None:
		return []
	timeline_rect = timeline["rect"]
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
		is_text_block = (
			control_type == TEXT_CONTROL_TYPE
			and aid != "title-heading"
			and _inside_center(item["rect"], timeline_rect)
		)
		if is_text_block:
			target = dict(item)
			target["kind"] = "text"
			target["order"] = order
			text_targets.append(target)
		elif (
			item.get("focusable")
			and control_type not in EXCLUDED_CONTROL_TYPES
			and not aid.startswith(TIMELINE_SCROLL_PREFIX)
		):
			target = dict(item)
			target["kind"] = "control"
			target["order"] = order
			control_targets.append(target)
	if not text_targets:
		return []
	targets = text_targets + control_targets
	targets.sort(key=lambda target: target["order"])
	return targets


def focus_order(items, key):
	if key is None:
		return None
	for index, item in enumerate(items):
		if target_key(item) == key:
			return item.get("order", index)
	return None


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
