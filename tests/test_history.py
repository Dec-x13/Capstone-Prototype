"""Dec 15 A3: too little history (manuscript Table 4.7), on synthetic users with 30, 80 and 250 messages."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.config import cfg
from core.features import prepare_messages
from core.history import FULL, LIMITED, NONE, baseline_size, check_starts, history_state
from core.pipeline import evaluate

APP = str(Path(__file__).resolve().parent.parent / "app.py")
K, N = 5, 100
TAG = "bg-label limited\">Limited history"  # the tag on the card (the questions expander also names it)


def test_config_values():
    assert cfg("history", "minimum_messages") == 50
    assert cfg("history", "recommended_messages") == 200


@pytest.mark.parametrize("n_before, kind", [(0, NONE), (49, NONE), (50, LIMITED), (199, LIMITED), (200, FULL)])
def test_history_state_boundaries(n_before, kind):
    assert history_state(n_before).kind == kind


def test_headlines_and_baseline_size():
    assert history_state(25).headline() == "Not enough history: 25 of 50 messages"
    assert history_state(75).headline() == "Limited history"
    assert history_state(300).headline() == ""
    assert baseline_size(75, 100) == 75 and baseline_size(300, 100) == 100


def test_check_starts_keep_full_baselines_when_there_is_enough():
    assert check_starts(250, K, N) == list(range(100, 246, 5))  # unchanged numbering for long timelines
    assert check_starts(30, K, N)[-1] == 25 and check_starts(80, K, N)[-1] == 75
    assert check_starts(3, K, N) == []


@pytest.fixture(scope="module")
def users(df_a):
    """Synthetic user A cut to 30, 80 and 250 messages (the earliest ones)."""
    return {m: df_a.iloc[:m].reset_index(drop=True) for m in (30, 80, 250)}


def test_three_states_in_the_pipeline(users):
    for m, kind in ((30, NONE), (80, LIMITED), (250, FULL)):
        prep = prepare_messages(users[m])
        start = check_starts(len(prep), K, N)[-1]
        h = history_state(start)
        assert h.kind == kind, m
        if h.has_risk_level:
            res = evaluate(prep, start, K, baseline_size(start, N))
            assert res.level in ("Low", "Medium", "High")
            assert res.split.n == min(N, start)


def app_with(df):
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.session_state["A_df"] = df
    at.session_state["A_prep"] = prepare_messages(df)
    at.session_state["A_synthetic"] = True
    at.session_state["nav_w"] = "Check a window"
    at.run()
    assert not at.exception
    return at


def screen(at):
    return " ".join(str(m.value) for m in at.markdown)


def test_app_30_messages_has_no_risk_level(users):
    at = app_with(users[30])
    t = screen(at)
    assert "Not enough history: 25 of 50 messages" in t
    assert "Content-only check: no history needed" in t
    assert "bg-level\">Low" not in t and TAG not in t


def test_app_80_messages_is_limited(users):
    at = app_with(users[80])
    t = screen(at)
    assert TAG in t and "fewer than the recommended 200" in t
    assert "Not enough history" not in t
    assert "Compared with the whole baseline" in t or "Compared with messages" in t  # in the explanation text


def test_app_250_messages_is_full(users):
    at = app_with(users[250])
    t = screen(at)  # the latest window has 245 messages before it: a risk level with no tag
    assert TAG not in t and "Not enough history" not in t
    assert "bg-risk" in t
    at.slider(key="win_idx").set_value(1)  # the first window has 100 before it: limited
    at.run()
    assert not at.exception
    assert TAG in screen(at)


def test_baseline_slider_never_below_minimum():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    opts = next(s for s in at.select_slider if s.label.startswith("Baseline size N")).options
    assert min(int(o) for o in opts) >= 50
