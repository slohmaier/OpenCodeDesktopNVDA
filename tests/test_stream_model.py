# -*- coding: UTF-8 -*-
"""Unit tests for streaming status, thought and response tracking."""

import importlib.util
import pathlib

MODULE_PATH = (
	pathlib.Path(__file__).resolve().parents[1]
	/ "addon"
	/ "appModules"
	/ "opencodeDesktopAccessAppModule"
	/ "stream_model.py"
)

spec = importlib.util.spec_from_file_location("stream_model", MODULE_PATH)
stream_model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stream_model)


def item(order, name, aid="", ct=50020, rect=(0, 0, 100, 20), offscreen=False):
	return {
		"order": order,
		"name": name,
		"automationId": aid,
		"controlType": ct,
		"rect": rect,
		"offscreen": offscreen,
	}


def status_items(text):
	return [
		item(0, "", "status", ct=50026, rect=(0, 0, 500, 40)),
		item(1, text, "a", rect=(10, 5, 100, 20)),
	]


def reasoning_items(container_id, trigger_name="Thought 8s", blocks=()):
	items = [
		item(10, "", container_id, ct=50026, rect=(0, 100, 500, 200)),
		item(11, trigger_name, "trigger", ct=50000, rect=(0, 100, 500, 40)),
	]
	for index, text in enumerate(blocks):
		items.append(item(12 + index, text, f"b{index}", rect=(0, 150 + index * 30, 500, 30)))
	return items


def assistant_items(container_id, blocks=(), top=400, order=30):
	items = [item(order, "", container_id, ct=50026, rect=(0, top, 500, 200))]
	for index, text in enumerate(blocks):
		items.append(item(order + 1 + index, text, f"b{index}", rect=(0, top + index * 30, 500, 30)))
	return items


def snapshot(items):
	return stream_model.build_stream_snapshot(items)


def test_baseline_does_not_announce_history():
	tracker = stream_model.StreamTracker()
	items = (
		status_items("")
		+ reasoning_items("th-msg_a-0", blocks=("Old thought",))
		+ assistant_items("t-msg_a-0", blocks=("Old answer",))
	)
	outcome = tracker.process(snapshot(items))
	assert outcome["announcements"] == []
	assert outcome["expand"] == []


def test_new_status_announced_once():
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot(status_items("")))
	outcome = tracker.process(snapshot(status_items("Thinking")))
	assert outcome["announcements"] == [("status", "Thinking")]
	outcome = tracker.process(snapshot(status_items("Thinking")))
	assert outcome["announcements"] == []


def test_multiple_statuses_announce_only_new_names():
	items = status_items("Thinking")
	items.append(item(2, "Waiting for shell", "a", rect=(10, 25, 150, 20)))
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot(status_items("Thinking")))
	outcome = tracker.process(snapshot(items))
	assert outcome["announcements"] == [("status", "Waiting for shell")]


def test_primary_status_change_from_working_to_thinking_announced():
	working = status_items("Working")
	working.append(item(2, "Waiting for shell", "a", rect=(10, 25, 150, 20)))
	thinking = status_items("Thinking")
	thinking.append(item(2, "Waiting for shell", "a", rect=(10, 25, 150, 20)))
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot(working))
	outcome = tracker.process(snapshot(thinking))
	assert outcome["announcements"] == [("status", "Thinking")]
	outcome = tracker.process(snapshot(working))
	assert outcome["announcements"] == [("status", "Working")]


def test_new_collapsed_thought_requests_expand_then_speaks_delta():
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot([]))
	outcome = tracker.process(snapshot(reasoning_items("th-msg_a-0", blocks=())))
	assert outcome["announcements"] == [("status", "Thinking")]
	assert outcome["expand"] == ["th-msg_a-0"]
	outcome = tracker.process(snapshot(reasoning_items("th-msg_a-0", blocks=("We need",))))
	assert outcome["announcements"] == [("thought", "We need")]
	outcome = tracker.process(
		snapshot(reasoning_items("th-msg_a-0", blocks=("We need", "to check the log"))),
	)
	assert outcome["announcements"] == [("thought", "to check the log")]
	assert outcome["expand"] == []


def test_assistant_streaming_announces_only_new_text():
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot(assistant_items("t-msg_old-0", blocks=("Previous answer",))))
	outcome = tracker.process(
		snapshot(
			assistant_items("t-msg_old-0", blocks=("Previous answer",))
			+ assistant_items("t-msg_new-0", blocks=("Hello",), top=700, order=60),
		),
	)
	assert outcome["announcements"] == [("response", "Hello")]
	outcome = tracker.process(
		snapshot(
			assistant_items("t-msg_old-0", blocks=("Previous answer",))
			+ assistant_items("t-msg_new-0", blocks=("Hello world",), top=700, order=60),
		),
	)
	assert outcome["announcements"] == [("response", "world")]


def test_replaced_container_does_not_repeat_text():
	tracker = stream_model.StreamTracker()
	tracker.process(snapshot(assistant_items("t-msg_a-0", blocks=("Hello",), top=400, order=30)))
	outcome = tracker.process(
		snapshot(assistant_items("t-msg_b-0", blocks=("Hello world",), top=400, order=30)),
	)
	assert outcome["announcements"] == [("response", "world")]
	outcome = tracker.process(
		snapshot(assistant_items("t-msg_c-0", blocks=("Hello world",), top=400, order=30)),
	)
	assert outcome["announcements"] == []
