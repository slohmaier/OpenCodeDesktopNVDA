# -*- coding: UTF-8 -*-
"""Unit tests for point selection and Mouse Echo text extraction."""

import importlib.util
import pathlib

MODULE_PATH = (
	pathlib.Path(__file__).resolve().parents[1]
	/ "addon"
	/ "appModules"
	/ "opencodeDesktopAccessAppModule"
	/ "geometry.py"
)

spec = importlib.util.spec_from_file_location("geometry", MODULE_PATH)
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def test_normalize_rect():
	assert geometry.normalize_rect((1, 2, 30, 40)) == (1.0, 2.0, 30.0, 40.0)
	assert geometry.normalize_rect([[1, 2, 30, 40]]) == (1.0, 2.0, 30.0, 40.0)
	assert geometry.normalize_rect((float("inf"), 0, 10, 10)) is None
	assert geometry.normalize_rect((0, 0, float("nan"), 10)) is None
	assert geometry.normalize_rect(None) is None


def test_parse_rects():
	assert geometry.parse_rects([0, 0, 100, 20, 0, 20, 100, 20]) == [
		(0.0, 0.0, 100.0, 20.0),
		(0.0, 20.0, 100.0, 20.0),
	]
	assert geometry.parse_rects([[0, 0, 100, 20], [0, 20, 100, 20]]) == [
		(0.0, 0.0, 100.0, 20.0),
		(0.0, 20.0, 100.0, 20.0),
	]


def test_choose_candidate_prefers_named_content_over_container():
	items = [
		{"name": "", "rect": (13, 240, 1916, 600), "controlType": 50033},
		{"name": "Session", "rect": (25, 307, 1892, 369), "controlType": 50033},
		{"name": "Message paragraph", "rect": (448, 299, 1044, 100), "controlType": 50020},
	]
	assert geometry.choose_candidate(items, 970, 350)["name"] == "Message paragraph"


def test_choose_candidate_falls_back_to_container():
	items = [{"name": "Prompt", "rect": (430, 676, 1080, 133), "controlType": 50033}]
	assert geometry.choose_candidate(items, 900, 750)["name"] == "Prompt"


def test_choose_candidate_outside_returns_none():
	items = [{"name": "Message", "rect": (0, 0, 100, 100), "controlType": 50020}]
	assert geometry.choose_candidate(items, 200, 200) is None


def test_choose_candidate_smallest_area_wins():
	items = [
		{"name": "Wide", "rect": (0, 0, 500, 100), "controlType": 50020},
		{"name": "Button", "rect": (40, 40, 50, 30), "controlType": 50000},
	]
	assert geometry.choose_candidate(items, 60, 50)["name"] == "Button"


def test_choose_candidate_skips_offscreen_and_unnamed():
	items = [
		{"name": "Offscreen text", "rect": (0, 0, 100, 100), "controlType": 50020, "offscreen": True},
		{"name": "", "rect": (0, 0, 100, 100), "controlType": 50020},
		{"name": "Visible button", "rect": (0, 0, 100, 100), "controlType": 50000},
	]
	assert geometry.choose_candidate(items, 50, 50)["name"] == "Visible button"


RECTS = [(0.0, 0.0, 100.0, 20.0), (0.0, 20.0, 100.0, 20.0)]
TEXT = "Hello world this is a test"


def test_mouse_text_paragraph():
	assert geometry.mouse_text("  Full paragraph text  ", RECTS, 50, 5, "paragraph") == "Full paragraph text"


def test_mouse_text_line():
	assert geometry.mouse_text(TEXT, RECTS, 50, 5, "line") == "Hello world"
	assert geometry.mouse_text(TEXT, RECTS, 50, 25, "line") == "this is a test"


def test_mouse_text_word_and_character():
	assert geometry.mouse_text(TEXT, RECTS, 50, 5, "word") == "world"
	assert geometry.mouse_text(TEXT, RECTS, 40, 25, "word") == "is"
	assert geometry.mouse_text(TEXT, RECTS, 5, 5, "character") == "H"


def test_mouse_text_no_rects_fallback():
	assert geometry.mouse_text("Just text", [], 0, 0, "line") == "Just text"
	assert geometry.mouse_text("Just text", [], 0, 0, "word") == "Just"
