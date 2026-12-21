# -*- coding: UTF-8 -*-
"""Unit tests for virtual navigation target building and indexing."""

import importlib.util
import pathlib

MODULE_PATH = (
	pathlib.Path(__file__).resolve().parents[1]
	/ "addon"
	/ "appModules"
	/ "opencodeDesktopAccessAppModule"
	/ "navigation.py"
)

spec = importlib.util.spec_from_file_location("navigation", MODULE_PATH)
navigation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(navigation)


def item(
	order,
	name,
	rect,
	controlType,
	automationId="",
	focusable=False,
	offscreen=False,
):
	return {
		"order": order,
		"name": name,
		"rect": rect,
		"controlType": controlType,
		"automationId": automationId,
		"focusable": focusable,
		"offscreen": offscreen,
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
	targets = navigation.build_targets(sample_items())
	names = [target["name"] for target in targets]
	assert names == ["Prompt text", "Copy message", "Reply paragraph", "Prompt"]
	assert [target["kind"] for target in targets] == ["text", "control", "text", "control"]


def test_build_targets_works_without_timeline():
	items = sample_items()
	items[1]["automationId"] = "panel"
	targets = navigation.build_targets(items)
	names = [target["name"] for target in targets]
	assert names == [
		"Prompt text",
		"Copy message",
		"Reply paragraph",
		"Hidden",
		"Prompt",
	]


def test_build_targets_keeps_offscreen_controls_for_scrolling():
	items = [
		item(0, "Settings", (12, 67, 1896, 928), 50026),
		item(1, "Search", (249, 259, 309, 24), 50004, "settings-search-input", True),
		item(2, "Show agent", (666, 986, 948, 24), 50020, "", False, False),
		item(3, "Show agent", (1638, 986, 48, 36), 50000, "agent-switch", True, True),
	]
	targets = navigation.build_targets(items)
	assert [target["name"] for target in targets] == ["Search", "Show agent", "Show agent"]
	assert [target["kind"] for target in targets] == ["control", "text", "control"]


def test_build_targets_needs_something_to_navigate():
	assert navigation.build_targets([item(0, "OpenCode", (0, 0, 1920, 1000), 50032)]) == []


def test_build_targets_skips_title_heading():
	items = sample_items()
	items.append(item(9, "Heading", (448, 310, 1044, 1), 50020, "title-heading"))
	targets = navigation.build_targets(items)
	assert "Heading" not in [target["name"] for target in targets]


def test_build_messages_joins_blocks_and_includes_offscreen():
	items = [
		item(0, "Session", (25, 307, 1892, 369), 50033, "scroll-ses_abc", True),
		item(1, "", (438, 300, 1044, 55), 50026, "u-msg_u1"),
		item(2, "user prompt", (872, 310, 591, 31), 50020, "text-msg_u1"),
		item(3, "", (438, 360, 1044, 200), 50026, "t-msg_m1-0"),
		item(4, "First paragraph", (438, 370, 1044, 33), 50020, "b0"),
		item(5, "Second paragraph", (438, 410, 1044, 33), 50020, "b1"),
		item(6, "Ran", (927, 450, 43, 24), 50020, "verb"),
		item(7, "Copy response", (435, 480, 30, 30), 50000, "copy", True),
		item(8, "", (438, -500, 1044, 100), 50026, "t-msg_m2-0", False, True),
		item(9, "Old reply", (438, -490, 1044, 33), 50020, "b0", False, True),
	]
	messages = navigation.build_messages(items)
	assert [message["name"] for message in messages] == [
		"user prompt",
		"First paragraph\nSecond paragraph",
		"Old reply",
	]
	assert [message["automationId"] for message in messages] == [
		"u-msg_u1",
		"t-msg_m1-0",
		"t-msg_m2-0",
	]
	assert messages[1]["focusKey"] == ("t-msg_m1-0", "", 50026)
	assert len(messages[1]["blocks"]) == 2


def test_build_messages_empty_without_containers():
	items = [item(0, "Session", (25, 307, 1892, 369), 50033, "scroll-ses_abc", True)]
	assert navigation.build_messages(items) == []


def test_message_index_for_focus():
	items = [
		item(1, "", (438, 300, 1044, 55), 50026, "u-msg_u1"),
		item(2, "user prompt", (872, 310, 591, 31), 50020, "text-msg_u1"),
		item(3, "", (438, 360, 1044, 200), 50026, "t-msg_m1-0"),
		item(4, "First paragraph", (438, 370, 1044, 33), 50020, "b0"),
		item(5, "Copy response", (435, 480, 30, 30), 50000, "copy", True),
	]
	messages = navigation.build_messages(items)
	block_key = navigation.target_key(items[3])
	assert navigation.message_index_for_focus(items, messages, block_key) == 1
	container_key = navigation.message_focus_key(messages[1])
	assert navigation.message_index_for_focus(items, messages, container_key) == 1
	button_key = navigation.target_key(items[4])
	assert navigation.message_index_for_focus(items, messages, button_key) == 1
	assert navigation.message_index_for_focus(items, messages, ("x", "y", 0)) == -1


def test_build_entry_target_prefers_known_fields():
	prompt = item(1, "Prompt", (420, 844, 1068, 67), 50003, "prompt", True)
	search = item(2, "Search", (249, 259, 309, 24), 50004, "settings-search-input", True)
	assert navigation.build_entry_target([search, prompt])["automationId"] == "prompt"
	assert navigation.build_entry_target([search])["automationId"] == "settings-search-input"
	home_search = item(
		1,
		"Search sessions in admin",
		(690, 148, 1014, 36),
		50004,
		"search-input",
		True,
	)
	assert navigation.build_entry_target([home_search])["automationId"] == "search-input"


def test_build_entry_target_fallback_and_offscreen():
	fallback = item(1, "Other field", (100, 100, 200, 30), 50004, "other", True)
	assert navigation.build_entry_target([fallback])["automationId"] == "other"
	offscreen = item(1, "Prompt", (420, 844, 1068, 67), 50003, "prompt", True, True)
	assert navigation.build_entry_target([offscreen]) is None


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
