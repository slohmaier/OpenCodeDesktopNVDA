import re

TEXT_CONTROL_TYPE = 50020
GROUP_CONTROL_TYPE = 50026
BUTTON_CONTROL_TYPE = 50000

REASONING_CONTAINER_PREFIX = "th-msg_"
ASSISTANT_CONTAINER_PATTERN = re.compile(r"^t-msg_[A-Za-z0-9]+-\d+$")
TEXT_BLOCK_PATTERN = re.compile(r"^b\d+$")


def _center_inside(rect, container):
	left, top, width, height = rect
	box_left, box_top, box_width, box_height = container
	center_x = left + width / 2.0
	center_y = top + height / 2.0
	return (
		box_left <= center_x <= box_left + box_width
		and box_top <= center_y <= box_top + box_height
	)


def _visible(item):
	rect = item.get("rect")
	return (
		not item.get("offscreen")
		and rect is not None
		and rect[2] > 0
		and rect[3] > 0
	)


def _collect_text_blocks(items, container, exclude_trigger=False):
	blocks = []
	container_rect = container["rect"]
	for item in items:
		if item.get("controlType") != TEXT_CONTROL_TYPE:
			continue
		if exclude_trigger and item.get("automationId") == "trigger":
			continue
		name = str(item.get("name") or "").strip()
		if not name:
			continue
		if not TEXT_BLOCK_PATTERN.match(str(item.get("automationId") or "")):
			continue
		if not _center_inside(item["rect"], container_rect):
			continue
		blocks.append(item)
	blocks.sort(key=lambda item: item.get("order", 0))
	return blocks


def build_stream_snapshot(items):
	items = sorted(items, key=lambda item: item.get("order", 0))
	status_groups = [
		item
		for item in items
		if str(item.get("automationId") or "").startswith("status")
		and item.get("controlType") == GROUP_CONTROL_TYPE
		and _visible(item)
	]
	status_names = []
	for item in items:
		if item.get("automationId") != "a" or item.get("controlType") != TEXT_CONTROL_TYPE:
			continue
		if not _visible(item):
			continue
		name = str(item.get("name") or "").strip()
		if not name:
			continue
		if not any(_center_inside(item["rect"], group["rect"]) for group in status_groups):
			continue
		if name not in status_names:
			status_names.append(name)
	status = " / ".join(status_names)

	reasoning = []
	for container in items:
		automation_id = str(container.get("automationId") or "")
		if not automation_id.startswith(REASONING_CONTAINER_PREFIX):
			continue
		rect = container.get("rect")
		if rect is None or rect[2] <= 0 or rect[3] <= 0:
			continue
		trigger = None
		for item in items:
			if item.get("automationId") != "trigger" or item.get("controlType") != BUTTON_CONTROL_TYPE:
				continue
			name = str(item.get("name") or "").strip()
			if not name.startswith("Thought"):
				continue
			if _center_inside(item["rect"], rect):
				trigger = item
				break
		blocks = _collect_text_blocks(items, container, exclude_trigger=True)
		text = "\n".join(str(block.get("name") or "").strip() for block in blocks).strip()
		reasoning.append(
			{
				"id": automation_id,
				"triggerName": str(trigger.get("name") or "").strip() if trigger else "",
				"triggerElement": trigger.get("element") if trigger else None,
				"text": text,
				"order": container.get("order", 0),
			},
		)

	assistant = []
	for container in items:
		automation_id = str(container.get("automationId") or "")
		if not ASSISTANT_CONTAINER_PATTERN.match(automation_id):
			continue
		rect = container.get("rect")
		if rect is None or rect[2] <= 0 or rect[3] <= 0:
			continue
		blocks = _collect_text_blocks(items, container)
		text = "\n".join(str(block.get("name") or "").strip() for block in blocks).strip()
		assistant.append(
			{
				"id": automation_id,
				"text": text,
				"order": container.get("order", 0),
			},
		)

	return {"status": status, "statuses": status_names, "reasoning": reasoning, "assistant": assistant}


def _delta(old, new):
	if new == old:
		return ""
	if new.startswith(old):
		return new[len(old) :].strip()
	common = 0
	limit = min(len(old), len(new))
	while common < limit and old[common] == new[common]:
		common += 1
	return new[common:].strip()


class StreamTracker:
	def __init__(self):
		self.initialized = False
		self.statuses = []
		self.reasoning = {}
		self.assistant = {}
		self.expandRequested = set()
		self.thinkingAnnounced = set()

	def process(self, snapshot):
		announcements = []
		expand = []
		status = snapshot.get("status") or ""
		statuses = snapshot.get("statuses")
		if statuses is None:
			statuses = [part.strip() for part in status.split(" / ") if part.strip()]
		reasoning_list = snapshot.get("reasoning") or []
		assistant_list = snapshot.get("assistant") or []
		if not self.initialized:
			self.initialized = True
			self.statuses = list(statuses)
			for entry in reasoning_list:
				self.reasoning[entry["id"]] = entry.get("text") or ""
			for entry in assistant_list:
				self.assistant[entry["id"]] = entry.get("text") or ""
			if status and reasoning_list:
				latest = reasoning_list[-1]
				if (
					latest.get("triggerName")
					and not (latest.get("text") or "")
					and latest["id"] not in self.expandRequested
				):
					self.expandRequested.add(latest["id"])
					expand.append(latest["id"])
			return {"announcements": announcements, "expand": expand}

		previousStatuses = list(self.statuses)
		newStatusNames = [name for name in statuses if name not in previousStatuses]
		for name in newStatusNames:
			announcements.append(("status", name))
		if (
			statuses
			and previousStatuses
			and statuses[0] != previousStatuses[0]
			and statuses[0] not in newStatusNames
		):
			announcements.append(("status", statuses[0]))
		self.statuses = list(statuses)

		seen_reasoning = set()
		removed_reasoning_texts = [
			text
			for old_id, text in self.reasoning.items()
			if old_id not in {entry["id"] for entry in reasoning_list} and text
		]
		for entry in reasoning_list:
			entry_id = entry["id"]
			seen_reasoning.add(entry_id)
			text = entry.get("text") or ""
			if entry_id not in self.reasoning:
				continuation = None
				for old_text in removed_reasoning_texts:
					if old_text and text.startswith(old_text):
						continuation = old_text
						break
				if continuation is None and text:
					if any(text == old_text for old_text in self.reasoning.values()):
						continuation = text
				if continuation is not None:
					delta = _delta(continuation, text)
					self.reasoning[entry_id] = text
					if delta:
						announcements.append(("thought", delta))
				else:
					self.reasoning[entry_id] = text
					if entry_id not in self.thinkingAnnounced:
						self.thinkingAnnounced.add(entry_id)
						if "Thinking" not in statuses:
							announcements.append(("status", "Thinking"))
					if text:
						announcements.append(("thought", text))
					elif entry.get("triggerName") and entry_id not in self.expandRequested:
						self.expandRequested.add(entry_id)
						expand.append(entry_id)
				continue
			old = self.reasoning[entry_id]
			if text != old:
				delta = _delta(old, text)
				self.reasoning[entry_id] = text
				if delta:
					announcements.append(("thought", delta))
			elif (
				not text
				and entry.get("triggerName")
				and entry_id not in self.expandRequested
			):
				self.expandRequested.add(entry_id)
				expand.append(entry_id)
		for old_id in list(self.reasoning):
			if old_id not in seen_reasoning:
				del self.reasoning[old_id]

		seen_assistant = set()
		removed_assistant_texts = [
			text
			for old_id, text in self.assistant.items()
			if old_id not in {entry["id"] for entry in assistant_list} and text
		]
		for entry in assistant_list:
			entry_id = entry["id"]
			seen_assistant.add(entry_id)
			text = entry.get("text") or ""
			if entry_id not in self.assistant:
				continuation = None
				for old_text in removed_assistant_texts:
					if old_text and text.startswith(old_text):
						continuation = old_text
						break
				if continuation is None and text:
					if any(text == old_text for old_text in self.assistant.values()):
						continuation = text
				if continuation is not None:
					delta = _delta(continuation, text)
					self.assistant[entry_id] = text
					if delta:
						announcements.append(("response", delta))
				else:
					self.assistant[entry_id] = text
					if text:
						announcements.append(("response", text))
				continue
			old = self.assistant[entry_id]
			if text != old:
				delta = _delta(old, text)
				self.assistant[entry_id] = text
				if delta:
					announcements.append(("response", delta))
		for old_id in list(self.assistant):
			if old_id not in seen_assistant:
				del self.assistant[old_id]
		return {"announcements": announcements, "expand": expand}
