import math

CONTAINER_CONTROL_TYPES = frozenset(
	{
		50026,
		50030,
		50032,
		50033,
	}
)


def _finite(value):
	try:
		return math.isfinite(value)
	except TypeError:
		return False


def normalize_rect(value):
	if value is None:
		return None
	if hasattr(value, "left") and hasattr(value, "top"):
		if hasattr(value, "width") and hasattr(value, "height"):
			result = (float(value.left), float(value.top), float(value.width), float(value.height))
		elif hasattr(value, "right") and hasattr(value, "bottom"):
			result = (
				float(value.left),
				float(value.top),
				float(value.right - value.left),
				float(value.bottom - value.top),
			)
		else:
			return None
		return result if all(_finite(part) for part in result) else None
	try:
		values = list(value)
	except TypeError:
		return None
	if len(values) == 1 and hasattr(values[0], "__iter__"):
		values = list(values[0])
	if len(values) < 4:
		return None
	try:
		result = tuple(float(values[index]) for index in range(4))
	except (TypeError, ValueError):
		return None
	return result if all(_finite(part) for part in result) else None


def parse_rects(values):
	if not values:
		return []
	try:
		values = list(values)
	except TypeError:
		return []
	if len(values) == 1 and hasattr(values[0], "__iter__"):
		values = list(values[0])
	if values and isinstance(values[0], (list, tuple)) and len(values[0]) >= 4:
		rects = []
		for item in values:
			rect = normalize_rect(item)
			if rect:
				rects.append(rect)
		return rects
	rects = []
	for index in range(0, len(values) - 3, 4):
		rect = normalize_rect(values[index : index + 4])
		if rect:
			rects.append(rect)
	return rects


def choose_candidate(items, x, y):
	matches = []
	for order, item in enumerate(items):
		if item.get("offscreen"):
			continue
		if not str(item.get("name") or "").strip():
			continue
		left, top, width, height = item["rect"]
		if x < left or x > left + width or y < top or y > top + height:
			continue
		area = width * height
		is_container = item.get("controlType") in CONTAINER_CONTROL_TYPES
		matches.append((is_container, area, -order, item))
	if not matches:
		return None
	content = [match for match in matches if not match[0]]
	pool = content or matches
	pool.sort(key=lambda match: (match[1], match[2]))
	return pool[0][3]


def _line_texts(text, rects):
	if len(rects) <= 1:
		return [text]
	total_width = sum(max(rect[2], 1.0) for rect in rects)
	total_length = len(text)
	if total_width <= 0 or total_length == 0:
		return [text]
	bounds = [0]
	cumulative = 0.0
	window = max(4, total_length // (len(rects) * 3))
	for rect in rects[:-1]:
		cumulative += max(rect[2], 1.0)
		target = int(round(cumulative / total_width * total_length))
		lower = bounds[-1] + 1
		best = None
		best_distance = None
		search_start = max(lower, target - window)
		search_end = min(total_length - 1, target + window)
		for index in range(search_start, search_end + 1):
			if text[index].isspace():
				distance = abs(index - target)
				if best_distance is None or distance < best_distance:
					best = index
					best_distance = distance
		if best is not None:
			target = best + 1
		target = max(lower, min(target, total_length - 1))
		bounds.append(target)
	bounds.append(total_length)
	return [text[bounds[index] : bounds[index + 1]] for index in range(len(rects))]


def _line_index_for_y(rects, y):
	if not rects:
		return 0
	for index, rect in enumerate(rects):
		if rect[1] <= y <= rect[1] + rect[3]:
			return index
	best_index = 0
	best_distance = None
	for index, rect in enumerate(rects):
		center = rect[1] + rect[3] / 2.0
		distance = abs(center - y)
		if best_distance is None or distance < best_distance:
			best_distance = distance
			best_index = index
	return best_index


def _word_at(line, char_index):
	spans = []
	start = None
	for index, character in enumerate(line):
		if not character.isspace():
			if start is None:
				start = index
		elif start is not None:
			spans.append((start, index))
			start = None
	if start is not None:
		spans.append((start, len(line)))
	if not spans:
		return ""
	if char_index < 0:
		char_index = 0
	if char_index >= len(line):
		char_index = max(0, len(line) - 1)
	for span_start, span_end in spans:
		if span_start <= char_index < span_end:
			return line[span_start:span_end]
	nearest = min(
		spans,
		key=lambda span: min(abs(char_index - span[0]), abs(char_index - span[1])),
	)
	return line[nearest[0] : nearest[1]]


def mouse_text(text, rects, x, y, unit):
	if not text:
		return ""
	if not unit or unit == "paragraph":
		return text.strip()
	line_index = _line_index_for_y(rects, y) if rects else 0
	lines = _line_texts(text, rects)
	if not lines:
		return text.strip()
	if line_index >= len(lines):
		line_index = len(lines) - 1
	line = lines[line_index]
	if not line.strip():
		return ""
	if unit == "line":
		return line.strip()
	if line_index < len(rects):
		rect = rects[line_index]
		fraction = (x - rect[0]) / max(rect[2], 1.0)
	else:
		fraction = 0.5
	fraction = max(0.0, min(1.0, fraction))
	char_index = int(fraction * len(line))
	if char_index >= len(line):
		char_index = len(line) - 1
	if unit == "character":
		character = line[char_index]
		return "" if character.isspace() else character
	if unit == "word":
		return _word_at(line, char_index)
	return line.strip()
