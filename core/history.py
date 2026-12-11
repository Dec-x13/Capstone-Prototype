"""How much message history the owner has before a window (manuscript Table 4.7).

States, by the number of the owner's messages before the window:

* fewer than `minimum_messages` (50): no baseline and no behavioral risk level; only the content indicators run,
  because they need no history;
* from `minimum_messages` up to `recommended_messages` (provisional 200, set later by Experiment 2): a risk level
  as usual, marked "Limited history";
* `recommended_messages` or more: a risk level as usual.

The baseline is the N messages before the window. With less history than N (but at least the minimum), the
baseline is all of the history before the window. This only chooses which messages form the baseline; the
features, z-scores, detector and cutoffs are unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import cfg

NONE, LIMITED, FULL = "none", "limited", "full"


@dataclass(frozen=True)
class History:
    n_before: int     # owner messages before the window
    minimum: int
    recommended: int

    @property
    def kind(self) -> str:
        if self.n_before < self.minimum:
            return NONE
        return LIMITED if self.n_before < self.recommended else FULL

    @property
    def has_risk_level(self) -> bool:
        return self.kind != NONE

    def headline(self) -> str:
        if self.kind == NONE:
            return f"Not enough history: {self.n_before} of {self.minimum} messages"
        if self.kind == LIMITED:
            return "Limited history"
        return ""

    def explanation(self) -> str:
        if self.kind == NONE:
            return (f"A behavioral risk level needs at least {self.minimum} of the owner's messages before the window "
                    f"(Table 4.7). This window has {self.n_before}.")
        if self.kind == LIMITED:
            return (f"Limited history: {self.n_before} messages before this window, fewer than the recommended "
                    f"{self.recommended}. The level is shown, but the owner's habits are less settled (Table 4.7).")
        return ""


def history_state(n_before: int) -> History:
    return History(int(n_before), int(cfg("history", "minimum_messages")),
                   int(cfg("history", "recommended_messages")))


def baseline_size(n_before: int, n: int) -> int:
    """The baseline actually used: the N messages before the window, or all of them when there are fewer."""
    return min(int(n), int(n_before))


def check_starts(n_total: int, k: int, n: int) -> list[int]:
    """Window starts offered on Check a window, latest last, in steps of k.

    With at least N + k messages: windows with a full N-message baseline (as before). With fewer: windows from the
    start of the timeline, so that owners with little history still see what Table 4.7 says happens."""
    if n_total < k:
        return []
    if n_total - k >= n:
        return list(range(n, n_total - k + 1, k))
    last = n_total - k
    return list(range(last % k, last + 1, k))
