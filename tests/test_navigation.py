# -*- coding: UTF-8 -*-
"""Unit tests for virtual Tab target building and indexing."""

import importlib.util
import pathlib

MODULE_PATH = (
	pathlib.Path(__file__).resolve().parents[1]
	/ "addon"
	/ "appModules"
	/ "opencode-desktop"
	/ "navigation.py"
)

spec = importlib.util.spec_from_file_location("navigation", MODULE_PATH)
navigation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(navigation)


def item(order, name, rect, controlType, automationId="", focusable=False):
	return {
		"order": order,
		"name": name,
		"rect": rect,
		"controlType": controlType,
		"automationId": automationId,
		"focusable": focusable,
		"element": object(),
	}


def sample_items():
	return [
		item(0, "OpenCode", (0, 0, 1920, 1000), 50032),
		item(1, "Session", (25, 307, 1892, 369), 50033, "scroll-ses_abc", True),
		item(2, "Title - Timeline", (25, -7900, 1892, 8600), 50030, "timeline", True),
		item(3, "Prompt text", (448, 320, 1044, 33), 50020, "text-msg_1"),
		item(4, "Copy message", (900, 360, 100, 30), 50000, "copy-msg_1", True),
		item(5, "Reply paragraph", (448, 420, 1044, 100), 50020, "b0"),
		item(6, "Hidden", (448, 700, 1044, 100), 50020, "b1"),
		item(7, "Prompt", (430, 700, 1080, 100), 50003, "prompt", True),
		item(8, "Timeline document", (25, 307, 1892, 369), 50030, "timeline-area", False),
	]


def test_build_targets_includes_timeline_text_and_controls():
	items = sample_items()
	items[6]["rect"] = (448, 700, 1044, 100)
	items[1]["rect"] = (25, 307, 1892, 369)
	targets = navigation.build_targets(items)
	names = [target["name"] for target in targets]
	assert names == ["Prompt text", "Copy message", "Reply paragraph", "Prompt"]
	assert [target["kind"] for target in targets] == ["text", "control", "text", "control"]


def test_build_targets_needs_timeline():
	items = sample_items()
	items[1]["automationId"] = "panel"
	assert navigation.build_targets(items) == []


def test_build_targets_needs_text_blocks():
	items = [sample_items()[0], sample_items()[1], sample_items()[4]]
	assert navigation.build_targets(items) == []


def test_build_targets_skips_title_heading_and_small_rects():
	items = sample_items()
	items.append(item(9, "Heading", (448, 310, 1044, 1), 50020, "title-heading"))
	targets = navigation.build_targets(items)
	assert "Heading" not in [target["name"] for target in targets]


def test_has_overlay():
	items = sample_items()
	assert not navigation.has_overlay(items)
	items.append(item(9, "Settings", (900, 500, 200, 30), 50011, "menu-item", True))
	assert navigation.has_overlay(items)


def test_next_index_wraps():
	assert navigation.next_index(0, 1, 3) == 1
	assert navigation.next_index(2, 1, 3) == 0
	assert navigation.next_index(0, -1, 3) == 2
	assert navigation.next_index(-1, 1, 3) == 0
	assert navigation.next_index(-1, -1, 3) == 2
	assert navigation.next_index(0, 1, 0) == -1


def test_next_target_order():
	items = sample_items()
	targets = navigation.build_targets(items)
	assert [target["name"] for target in targets] == [
		"Prompt text",
		"Copy message",
		"Reply paragraph",
		"Prompt",
	]
	assert navigation.next_target_order(targets, 1, 1) == 0
	assert navigation.next_target_order(targets, 5, 1) == 3
	assert navigation.next_target_order(targets, 5, -1) == 1
	assert navigation.next_target_order(targets, 8, 1) == 0
	assert navigation.next_target_order(targets, 8, -1) == 3
	assert navigation.next_target_order(targets, None, 1) == 0
	assert navigation.next_target_order(targets, None, -1) == len(targets) - 1


def test_focus_order_matches_target_key():
	items = sample_items()
	key = navigation.target_key(items[5])
	assert navigation.focus_order(items, key) == 5
	assert navigation.focus_order(items, ("missing", "nope", 0)) is None
