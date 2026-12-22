# -*- coding: UTF-8 -*-
"""Unit tests for the browse-mode document model."""

import importlib.util
import pathlib

MODULE_PATH = (
	pathlib.Path(__file__).resolve().parents[1]
	/ "addon"
	/ "appModules"
	/ "opencodeDesktopAccessAppModule"
	/ "browse_model.py"
)

spec = importlib.util.spec_from_file_location("browse_model", MODULE_PATH)
browse_model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(browse_model)


def item(order, name, aid="", control_type=50020, focusable=False, rect=(0, 0, 100, 20)):
	return {
		"order": order,
		"name": name,
		"automationId": aid,
		"controlType": control_type,
		"focusable": focusable,
		"rect": rect,
	}


def test_build_model_classifies_and_offsets():
	items = [
		item(0, "Session title", "title-heading", rect=(10, 10, 200, 1)),
		item(1, "Prompt 1 from the end: hi", "turn-heading", rect=(10, 30, 200, 1)),
		item(2, "hi", "text-msg_abc"),
		item(3, "Copy message (1)", "copy-msg_abc", control_type=50000, focusable=True),
		item(4, "Prompt", "prompt", control_type=50003, focusable=True),
		item(5, "", "rune-frame", control_type=50026),
	]
	model = browse_model.build_model(items)
	assert [block["kind"] for block in model.blocks] == ["heading", "heading", "text", "button", "edit"]
	assert model.blocks[0]["level"] == 1
	assert model.blocks[1]["level"] == 2
	assert model.text.startswith("Session title\nPrompt 1 from the end: hi\nhi\n")
	assert model.block_at(0)["name"] == "Session title"
	assert model.block_at(model.blocks[2]["start"])["name"] == "hi"
	assert model.block_at(model.blocks[4]["start"])["name"] == "Prompt"


def test_build_model_skips_duplicate_adjacent_text():
	items = [
		item(0, "Heading", "turn-heading"),
		item(1, "Heading", "text"),
		item(2, "Body", "b0"),
	]
	model = browse_model.build_model(items)
	assert [block["name"] for block in model.blocks] == ["Heading", "Body"]


def test_find_block_index_prefers_nearest():
	items = [item(0, "A", "b0"), item(1, "B", "b1"), item(2, "A", "b0")]
	model = browse_model.build_model(items)
	assert model.find_block_index("b0\x00A", 1) == 0
	assert model.find_block_index("b0\x00A", 2) == 2
