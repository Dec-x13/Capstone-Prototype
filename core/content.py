"""Content indicators and the hybrid view (B5): prototype RULES, not trained models.

The thesis compares behavior-only, content-only and hybrid approaches (research questions 1 and 2) and trains them in
Experiment 1 (Section 4.4). This module only demonstrates the idea:

* content_indicators(texts) -> which of the six Table 4.3 content indicators fired, with counts. Matched text is
  never returned.
* combined_level(behavior_level, cues) -> transparent prototype rule (COMBINED_RULE): higher when a content cue
  appears in a window whose behavior also changed.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from functools import lru_cache

import pandas as pd

from .config import WORDLIST_DIR
from .features import Prepared, prepare_messages
from .pipeline import WindowResult, evaluate
from .simulate import simulate
from .windows import valid_window_starts

INDICATORS = ("financial_request", "urgency", "otp_credential", "link", "new_payment_account", "impersonation_cue")
LEVELS = ("Low", "Medium", "High")
COMBINED_RULE = ("Combined = the behavior level, raised one step when a content cue appears in a window whose behavior "
                 "also changed (Medium or High). A cue alone does not raise a Low window.")
PROTOTYPE_NOTE = "Prototype rule. The study trains and compares the three approaches in Experiment 1 (Section 4.4)."


@lru_cache(maxsize=2)
def load_cues(path: str | None = None) -> dict[str, tuple[str, re.Pattern]]:
    p = WORDLIST_DIR / "content_cues.toml" if path is None else path
    with open(p, "rb") as f:
        raw = tomllib.load(f)
    out = {}
    for key in INDICATORS:
        sec = raw.get(key, {})
        parts = [r"(?<![\w-])" + re.escape(w) + r"(?![\w-])" for w in sec.get("keywords", [])]
        parts += sec.get("patterns", [])
        out[key] = (sec.get("label", key), re.compile("|".join(parts) if parts else r"(?!x)x", re.IGNORECASE))
    return out


def content_indicators(texts) -> dict[str, int]:
    """Number of messages in which each indicator fired. Never returns the matched text."""
    cues = load_cues()
    counts = {k: 0 for k in INDICATORS}
    for t in texts:
        for k, (_, pat) in cues.items():
            if pat.search(t or ""):
                counts[k] += 1
    return counts


def fired(counts: dict[str, int]) -> list[str]:
    labels = load_cues()
    return [labels[k][0] for k in INDICATORS if counts.get(k)]


def combined_level(behavior_level: str, counts: dict[str, int]) -> str:
    if any(counts.values()) and behavior_level != "Low":
        return LEVELS[min(2, LEVELS.index(behavior_level) + 1)]
    return behavior_level


@dataclass
class Cell:
    behavior: str          # "like the owner" or "changed"
    content: str           # "no scam cue" or "scam cue"
    title: str
    note: str
    result: WindowResult
    cues: dict[str, int]

    @property
    def content_only(self) -> str:
        return "Cue found" if any(self.cues.values()) else "No cue"

    @property
    def combined(self) -> str:
        return combined_level(self.result.level, self.cues)


def _window_with(texts: pd.Series, starts: list[int], k: int, want_cue: bool, financial: bool = False) -> int | None:
    for s in reversed(starts):
        c = content_indicators(texts.iloc[s:s + k])
        has = c["financial_request"] > 0 if financial else any(c.values())
        if has == want_cue:
            return s
    return None


def build_cases(prep_a: Prepared, df_a: pd.DataFrame, prep_b: Prepared, df_b: pd.DataFrame, scam_texts: list[str],
                k: int = 5, n: int = 100, seed: int = 7) -> list[Cell]:
    """The four cells of the 2 x 2 panel, built from SYNTHETIC users A and B. Behavior uses the same pipeline as the
    rest of the app; the inserted windows use takeover timing."""
    starts = [s for s in valid_window_starts(len(prep_a), k, n) if s + k <= len(prep_a)]
    a_plain = _window_with(df_a["text"], starts, k, want_cue=False)
    a_money = _window_with(df_a["text"], starts, k, want_cue=True, financial=True)
    at = a_plain
    b_starts = list(range(0, len(prep_b) - k + 1, k))
    b_plain = _window_with(df_b["text"], b_starts, k, want_cue=False)
    scam_df = pd.DataFrame({"ts": pd.date_range("2026-01-01 20:00", periods=len(scam_texts), freq="40s",
                                                tz=df_a["ts"].dt.tz),
                            "recipient_code": "R900", "thread_type": "one-to-one", "text": scam_texts})
    scam_prep = prepare_messages(scam_df)

    normal = evaluate(prep_a, a_plain, k, n)
    owner_money = evaluate(prep_a, a_money, k, n)
    other_plain, _ = simulate(prep_a, prep_b, at, b_plain, k, n, "takeover", seed)
    other_scam, _ = simulate(prep_a, scam_prep, at, 0, k, n, "takeover", seed)
    return [
        Cell("like the owner", "no scam cue", "Normal", "The owner's own ordinary messages.", normal,
             content_indicators(df_a["text"].iloc[a_plain:a_plain + k])),
        Cell("like the owner", "scam cue", "Owner really asking for money",
             "Content alone would raise a false alarm.", owner_money,
             content_indicators(df_a["text"].iloc[a_money:a_money + k])),
        Cell("changed", "no scam cue", "Takeover without scam words", "Content alone would miss it.", other_plain,
             content_indicators(df_b["text"].iloc[b_plain:b_plain + k])),
        Cell("changed", "scam cue", "Both agree", "A different writer asking for money.", other_scam,
             content_indicators(scam_texts[:k])),
    ]
