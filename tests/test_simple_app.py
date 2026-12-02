"""Headless tests of the simple app (simple_app.py) on the synthetic sample."""
import html
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from conftest import OWNER_A, USER_A
from core.export_reader import load_owner_messages

APP = str(Path(__file__).resolve().parent.parent / "simple_app.py")
BANNED = ("hacked", "scammer", "proves", "accuracy", "f1 score", "z-score", "percentile", "isolation forest")
SYNTH = "Synthetic sample (for testing only)"
CUTOFF = "Prototype cutoffs, not the validated thresholds of Section 4.2.2."


def new_app():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception
    return at


def click(at, key):
    next(b for b in at.button if b.key == key).click()
    at.run()
    assert not at.exception


def text(at):
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [t.value for t in at.title]
    return html.unescape(" ".join(str(p) for p in parts))


@pytest.fixture(scope="module")
def started():
    at = new_app()
    click(at, "s_start")
    return at


def test_first_screen_is_one_step():
    at = new_app()
    t = text(at)
    assert "Step 1. Open your Messenger download" in t and "Step 2" not in t
    assert SYNTH in t and CUTOFF in t
    assert not at.sidebar.slider and not at.sidebar.select_slider  # no settings for everyday users


def test_wrong_folder_is_explained():
    at = new_app()
    at.radio(key="s_src").set_value("Use my own Facebook download")
    at.run()
    at.text_input(key="s_path").set_value(r"C:\definitely\not\here")
    at.run()
    assert any("doesn't exist" in e.value for e in at.error)


def test_three_steps_after_start(started):
    t = text(started)
    assert "Read" in t and "of your own messages" in t
    assert "Step 2. How you usually message" in t and "You usually message between" in t
    assert "You mostly write in Bi-lish (Bikol and English)" in t
    assert "Step 3. Check your latest messages" in t
    assert "look like you" in t or "look different from how you usually message" in t
    assert "Show all 12 groups" in [e.label for e in started.expander]


def test_plain_wording_only(started):
    t = text(started).lower()
    for w in BANNED:
        assert w not in t, w


def test_no_message_text_is_shown(started):
    df = load_owner_messages(USER_A, OWNER_A).df
    t = text(started)
    longest = sorted(df["text"], key=len)[-30:]
    assert not any(s in t for s in longest)


def test_example_is_labelled_simulated(started):
    click(started, "s_example")
    t = text(started)
    assert "Example (simulated)" in t
    assert "s_example_res" in started.session_state


def test_start_over(started):
    click(started, "s_reset")
    assert "s_prep" not in started.session_state
    assert "Step 2" not in text(started)


@pytest.mark.parametrize("raw,expected", [
    ("messages to 1 new recipient in one window", "Messages to 1 new person in this group"),
    ("more ambiguous (shared) words than usual", "More words that belong to more than one language than usual"),
    ("long paragraphs (usually short bubbles)", "Long paragraphs (usually short messages)"),
    ("messaging at this user's busiest hours (usually more spread out)",
     "Messaging at your busiest hours (usually more spread out)"),
])
def test_reasons_in_everyday_words(raw, expected):
    from ui.simple import plain
    assert plain(raw) == expected


def test_habit_line_reads_naturally():
    at = new_app()
    click(at, "s_start")
    t = text(at)
    assert "You usually message between" in t and " to " not in t.split("You usually message between")[1][:20]
