"""Headless tests of the Streamlit app on the synthetic sample (no browser, no network)."""
import html
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
BANNED = ("hacked", "scammer", "proves", "accuracy", "f1 score")
SYNTH = "Synthetic sample (for testing only)"
CUTOFF = "Prototype cutoffs, not the validated thresholds of Section 4.2.2."


def new_app(page="Load data"):
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception
    if page:
        at.session_state["nav_w"] = page
        at.run()
        assert not at.exception
    return at


def click(at, key=None, label=None):
    for b in at.button:
        if (key and b.key == key) or (label and b.label == label):
            b.click()
            at.run()
            assert not at.exception
            return
    raise AssertionError(f"button not found: {key or label}")


def goto(at, page):
    at.session_state["nav_w"] = page
    at.run()
    assert not at.exception


def text(at):
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [s.value for s in at.success]
    parts += [str(t.value) for t in at.text] + [h.value for h in at.subheader] + [h.value for h in at.header]
    raw = html.unescape(" ".join(str(p) for p in parts))
    plain = re.sub(r"<sup[^>]*>\?</sup>", "", raw)
    plain = re.sub(r"<[^>]+>", "", plain)
    return raw + " " + plain  # raw keeps class names for markup checks; plain reads like the screen


@pytest.fixture(scope="module")
def app():
    at = new_app()
    click(at, key="A_load")
    click(at, key="B_load")
    return at


# ----------------------------------------------------------------------------- shell
def test_header_pipeline_and_disclaimer():
    at = new_app()  # on Load data
    t = text(at)
    assert "BehaviorGuard" in t and "Feasibility prototype" in t and "runs offline" in t
    for stage in ("Export reader", "Language tagger", "Feature extractor", "Baseline builder",
                  "Deviation scorer", "Explanation generator", "Interface"):
        assert stage in t
    assert 'class="bg-stage on" aria-current="step">Export reader' in t
    assert CUTOFF in t


@pytest.mark.parametrize("page,stage", [("Your baseline", "Baseline builder"), ("Check a window", "Deviation scorer"),
                                        ("Simulate", "Explanation generator"), ("About", "Interface")])
def test_pipeline_highlight_follows_page(page, stage):
    at = new_app()
    goto(at, page)
    assert f'class="bg-stage on" aria-current="step">{stage}' in text(at)


@pytest.mark.parametrize("page,hint", [("Your baseline", "Load user A's data"),
                                       ("Check a window", "Load user A's data"),
                                       ("Simulate", "Load user A and user B")])
def test_empty_states_say_what_to_do(page, hint):
    at = new_app()
    goto(at, page)
    assert hint in text(at)


def test_presenter_mode_hides_settings():
    at = new_app()
    assert any(s.label.startswith("Window size k") for s in at.select_slider)
    at.toggle[0].set_value(True)
    at.run()
    assert not at.exception
    assert not any(s.label.startswith("Window size k") for s in at.select_slider)
    assert "k = 5" in text(at) and CUTOFF in text(at)


def test_bad_folder_error_is_specific():
    at = new_app()
    at.radio(key="A_src").set_value("Export folder on this computer")
    at.run()
    at.text_input(key="A_path").set_value(r"C:\definitely\not\here")
    at.run()
    assert any("Folder not found" in e.value for e in at.error)


# ----------------------------------------------------------------------------- pages with data
def test_load_summary_replaces_form(app):
    goto(app, "Load data")
    t = text(app)
    assert SYNTH in t and "messages kept" in t and "Dropped before analysis" in t
    assert "Export layout" in t and "legacy" in t
    assert [e.label for e in app.expander].count("Change data") == 2
    assert "A_prep" in app.session_state and "B_prep" in app.session_state


def test_baseline_page(app):
    goto(app, "Your baseline")
    t = text(app)
    assert "N = 100 messages" in t and "k = 5" in t
    assert "Mostly active" in t and "Usually short bubbles" in t and "Mostly Bi-lish" in t
    assert "Top writing habits" in t


def test_check_window_card_and_masking(app):
    goto(app, "Check a window")
    df = app.session_state["A_df"]
    k, n = 5, 100
    hit = next(i for i, s in enumerate(df["text"]) if "09171234567" in s and i >= n + k)
    starts = list(range(n, len(df) - k + 1, k))
    app.slider(key="win_idx").set_value(next(j + 1 for j, s in enumerate(starts) if s <= hit < s + k))
    app.run()
    assert not app.exception
    t = text(app)
    assert 'class="bg-risk"' in t and "of 6 behavior groups changed" in t
    assert "Compared with" in t and CUTOFF in t
    assert "[PHONE]" in t and "09171234567" not in t
    labels = [e.label for e in app.expander]
    assert "Show this window's messages (masked)" in labels


def test_simulation_three_columns_run_again_and_run_20(app):
    goto(app, "Simulate")
    t = text(app)
    assert "If only the third column changes" in t
    click(app, label="Run simulation")
    t = text(app)
    for title in ("Your own later messages", "Your own messages from another time, inserted", "Different writer (demo)"):
        assert title in t
    assert t.count('class="bg-risk compact"') == 3 and "Simulated" in t
    assert "reported takeover" in t  # only in "none of it is a reported takeover"
    app.radio(key="sim_cond").set_value("takeover")
    app.run()
    click(app, label="Run simulation")
    seed = app.session_state["sim_seed"]
    click(app, label="Run again")
    assert app.session_state["sim_seed"] == seed + 1
    click(app, label="Run 20 times")
    t = text(app)
    assert "Demonstration on two people. Not a performance measure." in t
    assert "Medium or High" in t and "of 20" in t
    assert len(app.session_state["sim20"][1]) == 20


def test_about_page(app):
    goto(app, "About")
    t = text(app)
    for s in ("How to read the result", "Privacy design", "Limitations", "no performance figures",
              "A change is a risk signal, not proof", "Word lists are preliminary", "prototype cutoffs"):
        assert s.lower() in t.lower()


def test_wording_has_no_banned_terms(app):
    for page in ("Load data", "Your baseline", "Check a window", "Simulate", "About"):
        goto(app, page)
        t = text(app).lower()
        for w in BANNED:
            assert w not in t, (page, w)


def test_reset_returns_to_start(app):
    goto(app, "About")
    click(app, label="Reset")
    assert "A_prep" not in app.session_state
    assert app.session_state["page"] == "Home"


def test_word_lists_page_empty_state():
    at = new_app()
    goto(at, "Word lists")
    assert "Load user A's data first" in text(at)


def test_word_lists_page_lists_unknown_words():
    app = new_app()  # the shared fixture is cleared by the Reset test above
    click(app, key="A_load")
    goto(app, "Word lists")
    t = text(app)
    assert "Grow the word lists" in t and "Not in any list" in t
    assert any("may be shared on GitHub" in w.value for w in app.warning)
    assert len(app.get("arrow_data_frame")) + len(app.get("data_editor")) >= 1 or "No unknown words" in t


def test_baseline_shows_chat_mix_and_filter():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Your baseline")
    t = text(at)
    assert "Chats in this baseline" in t and "one-to-one" in t and "Time covered" in t
    at.radio(key="chat_filter_w").set_value("Group only")
    at.run()
    assert not at.exception
    assert "100% group" in text(at) or "Load user A" in text(at) or "too few messages" in text(at)


def test_timeline_plots_at_most_latest_points_plus_window():
    from ui.components import TIMELINE_MAX_POINTS, timeline_points
    pts = timeline_points(173_000, range(100, 200), range(200, 205))
    assert len(pts) == TIMELINE_MAX_POINTS + 105
    assert pts[-1] == 172_999 and 200 in pts and 100 in pts
    assert len(timeline_points(500, range(0, 100), range(100, 105))) == 500


def test_window_picker_defaults_to_latest():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Check a window")
    s = at.slider(key="win_idx")
    assert s.value == s.max


def test_baseline_shows_share_of_words_tagged():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Your baseline")
    assert "Words with a language tag" in text(at)


def test_word_page_never_lists_participant_names():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Word lists")
    words = {r["word"] for r in at.session_state["word_candidates"]}
    import json
    from conftest import USER_A
    names = set()
    for f in USER_A.rglob("message_*.json"):
        for p in json.loads(f.read_text(encoding="utf-8")).get("participants", []):
            names.update(w.lower() for w in p["name"].split())
    assert not (words & names)


# ----------------------------------------------------------------------------- B2, B3, B7
def test_home_tells_the_problem_in_three_parts():
    at = new_app(page=None)
    assert at.session_state["page"] == "Home"
    t = text(at)
    assert "Invented example" in t and "may GCash ka?" in t and "Section 2.1" in t
    assert "Each person chats in their own way." in t
    for step in ("Learn the owner's normal", "Compare new messages", "Explain what changed"):
        assert step in t
    assert "Runs offline. Message text never leaves the computer." in t


def test_glossary_has_every_term_and_tooltips_show_once_per_page():
    from ui import glossary
    assert set(glossary.TERMS) == {"baseline", "window", "group", "changed", "agreement", "context", "risk", "cutoff"}
    glossary.new_page()
    first, second = glossary.term("baseline"), glossary.term("baseline")
    assert 'class="bg-term"' in first and "title=" in first and "bg-term" not in second
    at = new_app()
    click(at, key="A_load")
    goto(at, "Your baseline")
    raw = " ".join(m.value for m in at.markdown)
    assert raw.count('title="The owner&#x27;s N messages') == 1 or raw.count("The owner's N messages just before") >= 1
    assert "Table 4.4" in raw or any("Table 4.4" in str(c.proto) for c in at.get("plotly_chart"))


def test_risk_card_reads_in_four_lines():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Check a window")
    raw = " ".join(m.value for m in at.markdown)
    for cls in ("bg-l1", "bg-l2", "bg-l3", "bg-l4", "bg-shape"):
        assert f'class="{cls}"' in raw, cls
    t = text(at)
    assert "Compared with:" in t and ("same person" in t or "whole baseline" in t or "same kind of chat" in t)
    level = next(lv for lv in ("High", "Medium", "Low") if f'Risk result: {lv}' in raw)
    assert ("Worth verifying: ask the owner through another channel." in t) == (level != "Low")


def test_action_line_only_for_medium_or_high():
    from ui.components import ACTION, LEVEL_SHAPE
    assert "hacked" not in ACTION.lower()
    assert len(set(LEVEL_SHAPE.values())) == 3


def test_content_behavior_page():
    at = new_app(page="Content + behavior")
    t = text(at)
    assert SYNTH in t and "Why not just look for scam words?" in t
    for cell in ("Normal", "Owner really asking for money", "Takeover without scam words", "Both agree"):
        assert cell in t
    raw = " ".join(m.value for m in at.markdown)
    assert raw.count("<dt>Content only</dt>") == 4 and raw.count("<dt>Behavior only</dt>") == 4
    assert "Prototype rule. The study trains and compares the three approaches in Experiment 1 (Section 4.4)." in t
    assert "Send back ko lang" not in t and "09181234567" not in t  # indicators only, never the text


# ----------------------------------------------------------------------------- B1, B6, B8, B9
def test_guided_demo_walks_seven_steps():
    from ui.guided import STEPS
    at = new_app(page=None)
    at.toggle(key="guided").set_value(True)
    at.run()
    assert not at.exception
    t = text(at)
    assert "Step 1 of 7" in t and "What problem does this solve?" in t
    assert ".st-key-hl_story" in " ".join(str(h.proto) for h in at.get("html"))
    next(b for b in at.button if b.key == "side_sample").click()
    at.run()
    for i in range(2, 8):
        click(at, key="guide_next")
        assert at.session_state["page"] == STEPS[i - 1][0]
        assert f"Step {i} of 7" in text(at) and STEPS[i - 1][1] in text(at)
    click(at, key="guide_back")
    assert "Step 6 of 7" in text(at)
    click(at, key="guide_next")
    click(at, key="guide_simple")
    assert at.session_state["page"] == "Everyday view"
    t = text(at)
    assert "What an everyday user would see" in t and "How you usually message" in t
    at.toggle(key="guided").set_value(False)
    at.run()
    assert "Step 7 of 7" not in text(at)


def test_reset_returns_guided_demo_to_step_one():
    at = new_app(page=None)
    at.toggle(key="guided").set_value(True)
    at.run()
    click(at, key="guide_next")
    click(at, label="Reset")
    assert at.session_state["guide_step"] == 1


@pytest.mark.parametrize("page", ["Load data", "Your baseline", "Check a window", "Simulate", "About"])
def test_questions_expander_on_each_page(page):
    at = new_app(page=page)
    exp = [e for e in at.expander if e.label == "Questions you may have"]
    assert len(exp) == 1
    from ui.qa import QA
    assert len(QA[page]) in (2, 3)


def test_startup_check_and_sample_fallback():
    at = new_app(page="Check a window")
    assert "Startup check" in [e.label for e in at.expander]
    t = text(at)
    assert "Python:" in t and "Offline:" in t and "Sample data:" in t and "Last test run:" in t
    next(b for b in at.button if b.key == "side_sample").click()
    at.run()
    assert "A_prep" in at.session_state and "B_prep" in at.session_state


def test_failed_export_offers_the_sample(tmp_path):
    (tmp_path / "not_an_export.txt").write_text("x", encoding="utf-8")
    at = new_app()
    at.radio(key="A_src").set_value("Export folder on this computer")
    at.run()
    at.text_input(key="A_path").set_value(str(tmp_path))
    at.run()
    assert at.error and "Use the sample instead" in [b.label for b in at.button]


def test_window_picker_shortcuts():
    at = new_app()
    click(at, key="A_load")
    goto(at, "Check a window")
    s = at.slider(key="win_idx")
    top = s.max
    s.set_value(1)
    at.run()
    click(at, key="pick_latest")
    assert at.slider(key="win_idx").value == top
    at.number_input(key="rehearsed_w").set_value(3)
    at.run()
    click(at, key="pick_rehearsed")
    assert at.slider(key="win_idx").value == 3
    click(at, key="pick_random")
    assert 1 <= at.slider(key="win_idx").value <= top


def test_how_to_read_line_follows_timing():
    at = new_app()
    click(at, key="A_load")
    click(at, key="B_load")
    goto(at, "Simulate")
    assert "If only the third column changes" in text(at)
    at.radio(key="sim_cond").set_value("takeover")
    at.run()
    assert "column 2 can change too" in text(at)


# ----------------------------------------------------------------------------- Dec 15 A2: presenter mode (4.2.3)
def nav_options(at):
    return [o.content for o in at.get("button_group")[0].proto.options]


def presenter_on(at, value=True):
    at.toggle[0].set_value(value)  # the first toggle is Presenter mode
    at.run()
    assert not at.exception


def test_presenter_mode_hides_pages_outside_table_4_8():
    from ui.components import PAGES
    at = new_app(page="Word lists")
    assert nav_options(at) == PAGES
    presenter_on(at)
    assert nav_options(at) == ["Home", "Load data", "Your baseline", "Check a window", "Simulate", "About"]
    assert at.session_state["page"] == "Home"  # a hidden page falls back to Home
    presenter_on(at, False)
    assert nav_options(at) == PAGES


def test_presenter_guided_demo_has_six_steps_and_no_everyday_link():
    at = new_app(page=None)
    presenter_on(at)
    at.toggle(key="guided").set_value(True)
    at.run()
    assert "Step 1 of 6" in text(at)
    click(at, key="side_sample")
    pages = ["Home", "Load data", "Your baseline", "Check a window", "Simulate", "About"]
    for i in range(2, 7):
        click(at, key="guide_next")
        assert at.session_state["page"] == pages[i - 1]
        assert f"Step {i} of 6" in text(at)
    assert "guide_simple" not in [b.key for b in at.button]
    assert "Show the everyday-user version" not in [b.label for b in at.button]


def test_presenter_simulate_has_no_run_20_times():
    at = new_app(page=None)
    click(at, key="side_sample")
    goto(at, "Simulate")
    assert "Run 20 times" in [b.label for b in at.button]
    presenter_on(at)
    goto(at, "Simulate")
    labels = [b.label for b in at.button]
    assert "Run simulation" in labels and "Run again" in labels and "Run 20 times" not in labels


def test_presenter_sample_banner_on_every_page():
    from ui.components import SAMPLE_BANNER, visible_pages
    at = new_app(page=None)
    presenter_on(at)
    assert SAMPLE_BANNER not in text(at)  # nothing loaded yet
    click(at, key="side_sample")
    for page in visible_pages(True):
        goto(at, page)
        assert SAMPLE_BANNER in text(at), page
    presenter_on(at, False)
    assert SAMPLE_BANNER not in text(at)  # outside presenter mode the usual synthetic label is enough
    assert SYNTH in text(at)


# ----------------------------------------------------------------------------- Dec 15 A4: About limitations
def test_about_limitations_match_revised5():
    at = new_app(page="About")
    t = text(at)
    for s in ("This demo uses only the two researchers' own Messenger exports (Section 4.2.3).",
              "The tagger will be checked against 504 hand-labeled words, 84 from each language combination "
              "(Section 4.2.1).",
              "Cutoffs are prototype cutoffs. The study sets risk levels on validation data: High at precision 0.90, "
              "Medium at 0.70 (Section 4.2.2).",
              "Users with fewer than 50 messages get no behavioral risk level (Table 4.7)."):
        assert " ".join(s.split()) in " ".join(t.replace("**", "").split()), s
