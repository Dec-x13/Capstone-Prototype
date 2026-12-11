"""Session state helpers. Raw text lives only in st.session_state (process memory), never on disk."""
from __future__ import annotations

import streamlit as st

from core.anonymize import RecipientCoder
from core.config import cfg
from core.export_reader import load_owner_messages
from core.features import Prepared, prepare_messages
from core.pipeline import WindowResult, evaluate
from core.history import baseline_size, check_starts, history_state
from core.windows import valid_window_starts

ss = st.session_state
CHAT_FILTERS = ["All chats", "One-to-one only", "Group only"]
_FILTER_TYPE = {"One-to-one only": "one-to-one", "Group only": "group"}


def init() -> None:
    ss.setdefault("coder", RecipientCoder())
    ss.setdefault("results", {})
    ss.setdefault("sim_seed", 7)
    ss.setdefault("page", "Home")
    ss.setdefault("k", cfg("windows", "k_default"))
    ss.setdefault("n", cfg("windows", "n_default"))
    ss.setdefault("ctx", True)
    ss.setdefault("presenter", False)
    ss.setdefault("chat_filter", CHAT_FILTERS[0])
    ss.setdefault("guide_step", 1)
    ss.setdefault("rehearsed", 0)


def reset() -> None:
    for key in list(ss.keys()):
        del ss[key]


def settings() -> tuple[int, int, bool]:
    return int(ss["k"]), int(ss["n"]), bool(ss["ctx"])


def any_synthetic() -> bool:
    return bool(ss.get("A_synthetic") or ss.get("B_synthetic"))


def load_user(slot: str, path: str, owner: str, synthetic: bool, progress=None) -> None:
    step = progress or (lambda frac, text: None)
    step(0.05, "Reading the export and dropping other people's messages...")
    res = load_owner_messages(path, owner, ss["coder"])
    if len(res.df) == 0:
        raise LookupError(owner)
    step(0.6, "Turning the owner's messages into numbers (language tags, habits, timing)...")
    ss[f"{slot}_df"] = res.df                  # text: memory only
    ss[f"{slot}_prep"] = prepare_messages(res.df)
    step(1.0, "Done.")
    for t in _FILTER_TYPE.values():
        ss.pop(f"{slot}_prep_{t}", None)
    ss[f"{slot}_summary"] = res.summary()
    ss[f"{slot}_names"] = res.name_hashes  # salted hashes only, never the names
    ss[f"{slot}_synthetic"] = synthetic
    ss["results"] = {}
    ss.pop("sim", None)
    ss.pop("sel_start", None)


def prep(slot: str) -> Prepared | None:
    """The slot's timeline. User A's is narrowed to one kind of chat when the sidebar filter says so."""
    base = ss.get(f"{slot}_prep")
    ttype = _FILTER_TYPE.get(ss.get("chat_filter", CHAT_FILTERS[0]))
    if slot != "A" or base is None or ttype is None:
        return base
    key = f"A_prep_{ttype}"
    if key not in ss:
        idx = [i for i, t in enumerate(base.table["thread_type"]) if t == ttype]
        ss[key] = base.take(idx)
    return ss[key]


def window_text(start: int, k: int):
    """User A's own messages for timeline positions start .. start+k-1 (memory only; mask before showing)."""
    ttype = _FILTER_TYPE.get(ss.get("chat_filter", CHAT_FILTERS[0]))
    df = ss["A_df"]
    if ttype is None:
        return df.iloc[start:start + k]
    rows = df.index[df["thread_type"] == ttype]
    return df.loc[rows[start:start + k]]


def window_starts() -> list[int]:
    """Windows offered on Check a window and Your baseline. Owners with less than N messages still get windows,
    so the Table 4.7 states can be shown (core/history.py)."""
    p = prep("A")
    k, n, _ = settings()
    return check_starts(len(p), k, n) if p is not None else []


def full_window_starts() -> list[int]:
    """Windows with a full N-message baseline before them (the Simulate page inserts after a full baseline)."""
    p = prep("A")
    k, n, _ = settings()
    return list(valid_window_starts(len(p), k, n)) if p is not None else []


def history_at(start: int):
    return history_state(start)


def selected_start() -> int | None:
    starts = window_starts()
    if not starts:
        return None
    s = ss.get("sel_start")
    return s if s in starts else starts[-1]


def cached_eval(start: int) -> WindowResult:
    k, n, ctx = settings()
    n_used = baseline_size(start, n)  # all of the history when there is less than N (Table 4.7)
    key = (start, k, n_used, ctx, ss.get("chat_filter"))
    if key not in ss["results"]:
        ss["results"][key] = evaluate(prep("A"), start, k, n_used, use_context=ctx)
    return ss["results"][key]
