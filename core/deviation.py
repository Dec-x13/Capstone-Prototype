"""Deviation of a window from the owner's baseline (manuscript Section 4.2.3).

* Numeric features:  z = (x - mean) / std over the reference baseline windows, std floored (config).
* Character n-gram profile: cosine distance from the baseline profile, then z-scored against the
  baseline windows' own (leave-one-out) distances.
* Entropy: dH = H(window) - mean H(baseline windows of size k). Its z (= dH / std) is used for the
  agreement score and the detector.
* Agreement score: number of the six behaviour groups with at least one |z| above that group's cutoff.
  The cutoffs are calibrated on held-out baseline windows (config [calibration]): each group's cutoff is the |z|
  exceeded by group_change_rate (5%) of them, never below z_threshold (2.0).
* Calibration split: the baseline windows are split by time. z-score references and the detector use the earlier
  windows; the later windows (sharing no message with them) are held out to set the cutoffs.
* Summary scores: mean |z| over topic-independent habits and over length-based features.
* Context-matched baseline: if >= context_min_windows baseline windows share the evaluated window's
  main recipient, mean/std come from those windows only. Otherwise, if the baseline mixes one-to-one and group
  chats and >= context_min_windows windows share the window's chat type, those windows are used. Otherwise the
  whole baseline.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .baseline import Baseline, main_recipient
from .config import cfg
from .features import ENTROPY_FEATURES, FEATURE_NAMES, FEATURES, GROUPS, LENGTH_BASED, TOPIC_INDEPENDENT, Prepared, \
    window_features


@dataclass
class Reference:
    rows: np.ndarray        # boolean mask over baseline windows
    mean: pd.Series
    std: pd.Series
    label: str              # shown in the UI
    context_matched: bool
    match_kind: str = ""    # "recipient", "chat type" or "" (whole baseline)


@dataclass
class Deviation:
    values: dict[str, float]
    z: dict[str, float]
    delta_H: dict[str, float]
    groups_changed: list[str]
    agreement: int
    habits_score: float
    length_score: float
    reference: Reference
    cutoffs: dict[str, float] | None = None  # per-group |z| cutoff used for "changed"

    def cutoff(self, group: str) -> float:
        return (self.cutoffs or {}).get(group, cfg("deviation", "z_threshold"))

    def feature_changed(self, f: str) -> bool:
        z = self.z.get(f, float("nan"))
        return not math.isnan(z) and abs(z) > self.cutoff(FEATURES[f][0])

    @property
    def max_abs_z(self) -> float:
        vals = [abs(v) for v in self.z.values() if not math.isnan(v)]
        return max(vals) if vals else 0.0

    def vector(self) -> np.ndarray:
        return z_vector(self.z)

    def group_scores(self) -> dict[str, float]:
        """Largest |z| per group (for the per-group chart)."""
        out = {}
        for g in GROUPS:
            vals = [abs(self.z[f]) for f, (grp, _) in FEATURES.items() if grp == g and not math.isnan(self.z[f])]
            out[g] = max(vals) if vals else 0.0
        return out


def z_vector(z: dict[str, float]) -> np.ndarray:
    return np.array([0.0 if math.isnan(z[f]) else z[f] for f in FEATURE_NAMES])


def calibration_masks(n_windows: int, k: int) -> tuple[np.ndarray, np.ndarray, bool]:
    """(train, holdout, calibrated). Train = earlier baseline windows, holdout = later ones, with the k - 1 windows
    in between dropped so no message is in both. Too few held-out windows -> both masks cover every window."""
    share = cfg("calibration", "holdout_share")
    n_hold = int(round(n_windows * share))
    n_train = n_windows - n_hold - (k - 1)
    if n_hold < cfg("calibration", "min_holdout_windows") or n_train < cfg("calibration", "min_holdout_windows"):
        every = np.ones(n_windows, dtype=bool)
        return every, every, False
    train = np.zeros(n_windows, dtype=bool)
    hold = np.zeros(n_windows, dtype=bool)
    train[:n_train] = True
    hold[n_windows - n_hold:] = True
    return train, hold, True


def choose_reference(baseline: Baseline, recipient: str | None, within: np.ndarray | None = None,
                     chat_type: str | None = None) -> Reference:
    """Reference windows for z-scores, taken from `within` (the training windows; default: all)."""
    min_w = cfg("deviation", "context_min_windows")
    floor = cfg("deviation", "std_floor")
    mains = np.array(baseline.window_main_recipient)
    mask = np.ones(len(mains), dtype=bool) if within is None else within.copy()
    label = f"Whole baseline ({int(mask.sum())} windows)"
    matched, kind = False, ""
    if recipient is not None and recipient not in baseline.recipients:
        # Table 4.7: a recipient never messaged before has no history of its own. The new-recipient feature counts
        # it, and the whole baseline is the reference.
        label += f" — {recipient} was never messaged in the baseline"
    elif recipient is not None:
        same = (mains == recipient) & mask
        if same.sum() >= min_w:
            mask, matched, kind = same, True, "recipient"
            label = f"Context-matched: {int(same.sum())} baseline windows to {recipient}"
        else:
            types = np.array(baseline.window_main_type) if baseline.window_main_type else None
            same_t = (types == chat_type) & mask if (types is not None and chat_type) else None
            if same_t is not None and min_w <= same_t.sum() < mask.sum():
                mask, matched, kind = same_t, True, "chat type"
                label = f"Context-matched: {int(same_t.sum())} baseline windows of {chat_type} chats"
            else:
                label += (f" — only {int(same.sum())} baseline windows to {recipient} or its kind of chat, and "
                          f"{min_w} are needed to compare with them alone")
    ref = baseline.windows[mask]
    mean = ref.mean(skipna=True)
    std = ref.std(ddof=0, skipna=True).fillna(0.0).clip(lower=floor)
    return Reference(mask, mean, std, label, matched, kind)


def zscores(values: dict[str, float], ref: Reference) -> dict[str, float]:
    out = {}
    for f in FEATURE_NAMES:
        x, m = values.get(f, float("nan")), ref.mean.get(f, float("nan"))
        out[f] = float((x - m) / ref.std[f]) if not (math.isnan(x) or math.isnan(m)) else float("nan")
    return out


def summarize(values: dict[str, float], z: dict[str, float], ref: Reference,
              cutoffs: dict[str, float] | None = None) -> Deviation:
    thr = cfg("deviation", "z_threshold")
    cut = {g: (cutoffs or {}).get(g, thr) for g in GROUPS}
    changed = [g for g in GROUPS
               if any(abs(z[f]) > cut[g] for f, (grp, _) in FEATURES.items() if grp == g and not math.isnan(z[f]))]
    delta_H = {f: values[f] - float(ref.mean[f]) for f in ENTROPY_FEATURES}

    def mean_abs(names):
        v = [abs(z[n]) for n in names if not math.isnan(z[n])]
        return float(np.mean(v)) if v else 0.0

    return Deviation(values, z, delta_H, changed, len(changed), mean_abs(TOPIC_INDEPENDENT), mean_abs(LENGTH_BASED),
                     ref, cut)


def deviation_for_window(win: Prepared, baseline: Baseline, use_context: bool = True,
                         within: np.ndarray | None = None, cutoffs: dict[str, float] | None = None) -> Deviation:
    values = window_features(win, baseline.hour_prob, baseline.recipients, baseline.ngram_profile)
    recipient = main_recipient(win.table["recipient_code"].tolist()) if use_context else None
    chat_type = main_recipient(win.table["thread_type"].tolist()) if use_context else None
    ref = choose_reference(baseline, recipient, within, chat_type)
    return summarize(values, zscores(values, ref), ref, cutoffs)


def baseline_deviation_matrix(baseline: Baseline, ref: Reference, rows: np.ndarray | None = None) -> np.ndarray:
    """Deviation vectors of baseline windows against `ref`: by default the reference windows themselves
    (detector training data); pass `rows` for other windows, e.g. the held-out calibration windows."""
    sel = baseline.windows[ref.rows if rows is None else rows]
    return np.vstack([z_vector(zscores(r.to_dict(), ref)) for _, r in sel.iterrows()])


def group_max_abs(Z: np.ndarray) -> np.ndarray:
    """Largest |z| per behaviour group for each row of Z (rows x 6)."""
    idx = [[i for i, f in enumerate(FEATURE_NAMES) if FEATURES[f][0] == g] for g in GROUPS]
    Z = np.atleast_2d(Z)
    return np.column_stack([np.abs(Z[:, ix]).max(axis=1) for ix in idx])


def group_cutoffs(Z_holdout: np.ndarray) -> dict[str, float]:
    """Per-group |z| cutoff: exceeded by group_change_rate of the held-out windows, floored at z_threshold."""
    rate = cfg("calibration", "group_change_rate")
    floor = cfg("deviation", "z_threshold")
    G = group_max_abs(Z_holdout)
    return {g: float(max(floor, np.quantile(G[:, i], 1 - rate))) for i, g in enumerate(GROUPS)}


def baseline_agreements(baseline: Baseline, ref: Reference, cutoffs: dict[str, float] | None = None) -> np.ndarray:
    rows = baseline.windows[ref.rows]
    return np.array([summarize(r.to_dict(), zscores(r.to_dict(), ref), ref, cutoffs).agreement
                     for _, r in rows.iterrows()])
