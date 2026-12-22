import bisect

HEADING_LEVELS = {
	"title-heading": 1,
	"turn-heading": 2,
}
EDITABLE_IDS = frozenset({"prompt", "q-input", "search-input", "settings-search-input"})
CONTAINER_CONTROL_TYPES = frozenset({50026, 50030, 50032, 50033})


def _clean_text(value):
	return str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _classify(item):
	automation_id = str(item.get("automationId") or "")
	control_type = item.get("controlType")
	focusable = bool(item.get("focusable"))
	if automation_id in HEADING_LEVELS or automation_id.endswith("-heading"):
		return "heading", HEADING_LEVELS.get(automation_id, 2)
	if automation_id in EDITABLE_IDS or (control_type in (50003, 50004) and focusable):
		return "edit", 0
	if control_type == 50005 or automation_id.startswith("link"):
		return "link", 0
	if control_type in (50000, 50031):
		return "button", 0
	if control_type in (50018, 50019) and focusable:
		return "tab", 0
	if control_type == 50020:
		return "text", 0
	if focusable and control_type not in CONTAINER_CONTROL_TYPES:
		return "button", 0
	return None, 0


class DocumentModel:
	def __init__(self, blocks, text):
		self.blocks = blocks
		self.text = text
		self._starts = [block["start"] for block in blocks]

	def block_index_at(self, offset):
		if not self.blocks:
			return None
		max_offset = max(len(self.text) - 1, 0)
		offset = max(0, min(int(offset), max_offset))
		index = bisect.bisect_right(self._starts, offset) - 1
		if index < 0:
			index = 0
		if index >= len(self.blocks):
			index = len(self.blocks) - 1
		return index

	def block_at(self, offset):
		index = self.block_index_at(offset)
		if index is None:
			return None
		return self.blocks[index]

	def find_block_index(self, key, near_index=None):
		matches = [index for index, block in enumerate(self.blocks) if block["key"] == key]
		if not matches:
			return None
		if near_index is None:
			return matches[0]
		return min(matches, key=lambda index: abs(index - near_index))


def build_model(items):
	blocks = []
	parts = []
	offset = 0
	last_text = None
	last_kind = None
	for item in sorted(items, key=lambda value: value.get("order", 0)):
		name = _clean_text(item.get("name"))
		if not name:
			continue
		kind, level = _classify(item)
		if kind is None:
			continue
		if last_text == name and last_kind in ("text", "heading") and kind in ("text", "heading"):
			continue
		automation_id = str(item.get("automationId") or "")
		text_line = name + "\n"
		start = offset
		offset += len(text_line)
		block = {
			"kind": kind,
			"level": level,
			"name": name,
			"text": name,
			"start": start,
			"end": offset,
			"textStart": start,
			"textEnd": start + len(name),
			"automationId": automation_id,
			"controlType": item.get("controlType") or 0,
			"focusable": bool(item.get("focusable")),
			"offscreen": bool(item.get("offscreen")),
			"rect": item.get("rect"),
			"order": item.get("order", 0),
			"element": item.get("element"),
			"key": f"{automation_id}\x00{name}",
		}
		blocks.append(block)
		parts.append(text_line)
		last_text = name
		last_kind = kind
	return DocumentModel(blocks, "".join(parts))
