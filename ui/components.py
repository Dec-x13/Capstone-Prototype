"""Reusable UI pieces. Every value that goes into HTML is escaped with esc(); message text is never
passed here except already masked."""
from __future__ import annotations

import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.config import cfg
from core.explain import fmt_hour, habits_vs_length
from core.features import GROUP_LABELS, GROUPS
from core.pipeline import WindowResult
from ui.glossary import plot_sec, sec, term
from ui.theme import RISK_COLORS, colors

STAGES = ["Export reader", "Language tagger", "Feature extractor", "Baseline builder", "Deviation scorer",
          "Explanation generator", "Interface"]
PAGES = ["Home", "Load data", "Your baseline", "Check a window", "Simulate", "Content + behavior", "Word lists",
         "About"]
# Presenter mode follows Section 4.2.3: the demo shows only the Table 4.8 pipeline on the researchers' own exports.
# These pages use invented users or go beyond Table 4.8, so they are hidden there.
PRESENTER_HIDDEN = ("Content + behavior", "Word lists")
SAMPLE_BANNER = "Invented sample users. No real person's data."


def visible_pages(presenter: bool) -> list[str]:
    return [p for p in PAGES if not (presenter and p in PRESENTER_HIDDEN)]
PAGE_STAGES = {
    "Home": set(),
    "Load data": {"Export reader"},
    "Your baseline": {"Language tagger", "Feature extractor", "Baseline builder"},
    "Check a window": {"Deviation scorer", "Explanation generator", "Interface"},
    "Simulate": {"Deviation scorer", "Explanation generator", "Interface"},
    "Content + behavior": {"Deviation scorer", "Explanation generator", "Interface"},
    "Word lists": {"Language tagger"},
    "About": set(STAGES),
}
SYNTH_LABEL = "Synthetic sample (for testing only)"
CUTOFF_NOTE = "Prototype cutoffs, not the validated thresholds of Section 4.2.2."
LEVEL_SEGMENTS = {"Low": 1, "Medium": 2, "High": 3}
LEVEL_PHRASE = {"Low": "looks like this user", "Medium": "somewhat unusual · worth verifying",
                "High": "unusual for this user · worth verifying"}
LEVEL_SHAPE = {"Low": "○", "Medium": "◆", "High": "▲"}  # shape as well as color, so the level never relies on color
ACTION = "Worth verifying: ask the owner through another channel."



def esc(x) -> str:
    return html.escape(str(x), quote=True)


def md(html_str: str) -> None:
    st.markdown(html_str, unsafe_allow_html=True)


# ----------------------------------------------------------------------------- header
def header(synthetic: bool) -> None:
    synth = f' &nbsp;<span class="bg-label synth">{esc(SYNTH_LABEL)}</span>' if synthetic else ""
    md(f'<div class="bg-header"><p class="bg-name">BehaviorGuard</p>'
       f'<p class="bg-tagline">Checks whether a window of Messenger messages looks like the account owner.</p>'
       f'<p class="bg-status"><b>Feasibility prototype</b> · runs offline{synth}</p></div>')


def pipeline_strip(page: str) -> None:
    active = PAGE_STAGES.get(page, set())
    parts = []
    for i, s in enumerate(STAGES):
        on = s in active
        attrs = ' class="bg-stage on" aria-current="step"' if on else ' class="bg-stage"'
        parts.append(f"<span{attrs}>{esc(s)}</span>")
        if i < len(STAGES) - 1:
            parts.append('<span class="bg-sep" aria-hidden="true">›</span>')
    md(f'<nav class="bg-pipeline" aria-label="Pipeline stages (Table 4.8)">{"".join(parts)}</nav>')


def empty(message: str) -> None:
    md(f'<div class="bg-empty">{esc(message)}</div>')


def badge(text: str, kind: str) -> str:
    return f'<span class="bg-label {esc(kind)}">{esc(text)}</span>'


def facts(rows: list[tuple[str, object]]) -> None:
    body = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in rows)
    md(f'<dl class="bg-facts">{body}</dl>')


# ----------------------------------------------------------------------------- risk card
def compared_with(res: WindowResult) -> str:
    ref = res.deviation.reference
    if ref.match_kind == "chat type":
        return "messages in the same kind of chat (context-matched)"
    if ref.context_matched:
        return "messages to the same person (context-matched)"
    return "whole baseline"


def top_reason(res: WindowResult) -> str:
    items = res.reasons[:-2]
    if not items:
        return "Nothing stands out from this owner's usual messages."
    r = items[0]
    return r[0].upper() + r[1:]


def risk_card(res: WindowResult, simulated: bool = False, compact: bool = False, history=None) -> None:
    """Readable in three seconds (B7): level as word and shape, groups changed, top reason, what it was compared
    with. Details sit below the card."""
    dev, sc, level = res.deviation, res.score, res.level
    color = RISK_COLORS[level]
    segs = "".join(f'<span class="{"on" if i < LEVEL_SEGMENTS[level] else ""}"></span>' for i in range(3))
    sqs = "".join(f'<span class="bg-sq{" on" if g in dev.groups_changed else ""}" '
                  f'title="{esc(GROUP_LABELS[g])}: {"changed" if g in dev.groups_changed else "usual"}">'
                  f'{esc(GROUP_LABELS[g])}</span>' for g in GROUPS)
    sim = f'{badge("Simulated", "sim")} ' if simulated else ""
    action = (f'<p class="bg-action">{esc(ACTION)}</p>' if level != "Low" else "")
    limited = (f' <span class="bg-label limited">{esc(history.headline())}</span>'
               if history is not None and history.kind == "limited" else "")
    md(f'''
<section class="bg-risk{' compact' if compact else ''}" style="--bg-risk:{color}" role="group" aria-label="Risk result: {esc(level)}">
  <div class="bg-l1">{sim}<span class="bg-shape" aria-hidden="true">{LEVEL_SHAPE[level]}</span>
    <span class="bg-level">{esc(level)}</span><span class="bg-meter" aria-hidden="true">{segs}</span>
    <span class="bg-chip">{esc(LEVEL_PHRASE[level])}</span>{limited} {sec("Section 4.2.2")}</div>
  <div class="bg-l2"><p class="bg-agree">{dev.agreement} of 6 {term("group", "behavior groups")} changed</p>
    <div class="bg-groups">{sqs}</div></div>
  <p class="bg-l3">{esc(top_reason(res))}</p>
  <p class="bg-l4">Compared with: {esc(compared_with(res))}</p>
  {action}
</section>''')


def card_details(res: WindowResult) -> None:
    """The finer print under the card."""
    sc = res.score
    small = " · small baseline: read the fallback score too" if sc.small_baseline else ""
    cal = (f"held-out windows ({sc.n_calibration_windows})" if sc.calibrated
           else f"baseline windows ({sc.n_calibration_windows})")
    md(f'<p class="bg-note">{esc(habits_vs_length(res.deviation))} Score is higher than {sc.percentile:.0f}% of this '
       f'owner\'s {esc(cal)} ({esc(sc.detector)}) · largest |z| = {sc.fallback_score:.1f}{esc(small)} · '
       f'{term("cutoff", "Prototype cutoffs")}, not the validated thresholds of Section 4.2.2.</p>')


def reference_line(res: WindowResult) -> str:
    """What the window was compared with, in the explanation text (Table 4.7), not only on the card."""
    ref = res.deviation.reference
    if ref.context_matched:
        return f"Compared with {compared_with(res)}: {ref.label.split(': ', 1)[-1]}."
    detail = ref.label.split(" — ", 1)[1] if " — " in ref.label else ""
    return ("Compared with the whole baseline" + (f": {detail}." if detail else "."))


def reasons(res: WindowResult) -> None:
    """Feature-level reasons. The agreement and habits-vs-length lines (last two) are on the card."""
    items = res.reasons[:-2] or ["No single feature moved beyond its group's cutoff."]
    md('<ul class="bg-reasons">' + "".join(f"<li>{esc(r)}</li>" for r in items) + "</ul>"
       f'<p class="bg-note bg-ref-line">{esc(reference_line(res))}</p>')


def group_chart(res: WindowResult) -> go.Figure:
    dev = res.deviation
    scores = dev.group_scores()
    c = colors()
    vals = [scores[g] for g in GROUPS]
    cuts = [dev.cutoff(g) for g in GROUPS]
    changed = [v > t for v, t in zip(vals, cuts)]
    fig = go.Figure(go.Bar(
        x=vals, y=[GROUP_LABELS[g] for g in GROUPS], orientation="h",
        marker=dict(color=[RISK_COLORS[res.level] if ch else c["bar2"] for ch in changed],
                    pattern=dict(shape=["/" if ch else "" for ch in changed], fgcolor="#ffffff", solidity=0.15)),
        text=[f"{v:.1f}" for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: largest |z| %{x:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=cuts, y=[GROUP_LABELS[g] for g in GROUPS], mode="markers", name="cutoff",
                             marker=dict(symbol="line-ns", size=26, line=dict(width=3, color=c["text"])),
                             hovertemplate="%{y}: cutoff |z| %{x:.2f}<extra></extra>"))
    fig.update_layout(title="Deviation by behavior group" + plot_sec("Table 4.4"), height=340,
                      xaxis=dict(title="largest |z| in the group (tick = that group's cutoff)", rangemode="tozero"),
                      yaxis=dict(autorange="reversed"))
    return fig


# ----------------------------------------------------------------------------- timeline
TIMELINE_MAX_POINTS = 2000


def timeline_points(n_total: int, baseline: range, window: range, latest: int = TIMELINE_MAX_POINTS) -> np.ndarray:
    """Message positions to plot: the latest `latest` messages plus the selected window and its baseline."""
    keep = np.zeros(n_total, dtype=bool)
    keep[max(0, n_total - latest):] = True
    keep[baseline.start:baseline.stop] = True
    keep[window.start:window.stop] = True
    return np.flatnonzero(keep)


def timeline_chart(table: pd.DataFrame, baseline: range, window: range) -> go.Figure:
    c = colors()
    pts = timeline_points(len(table), baseline, window)
    sub = table.iloc[pts]
    ts = sub["ts"].reset_index(drop=True)
    y = (sub["hour"] + sub["ts"].dt.minute / 60).reset_index(drop=True)
    in_b = (pts >= baseline.start) & (pts < baseline.stop)
    in_w = (pts >= window.start) & (pts < window.stop)
    other = ~(in_b | in_w)
    fig = go.Figure()
    fig.add_trace(go.Scattergl(x=ts[other], y=y[other], mode="markers", name="Other messages",
                               marker=dict(size=5, color=c["bar2"], opacity=0.45),
                               hovertemplate="%{x|%b %d %H:%M}<extra></extra>"))
    fig.add_trace(go.Scattergl(x=ts[in_b], y=y[in_b], mode="markers", name="Baseline (N messages)",
                               marker=dict(size=6, color=c["accent"], opacity=0.45),
                               hovertemplate="baseline · %{x|%b %d %H:%M}<extra></extra>"))
    fig.add_trace(go.Scattergl(x=ts[in_w], y=y[in_w], mode="markers", name="Selected window",
                               marker=dict(size=13, color=c["accent"], symbol="diamond",
                                           line=dict(width=2, color=c["text"])),
                               hovertemplate="window · %{x|%b %d %H:%M}<extra></extra>"))
    if len(ts[in_b]):
        fig.add_vrect(x0=ts[in_b].min(), x1=ts[in_w].max(), fillcolor=c["accent"], opacity=0.07, line_width=0)
    # The "latest N of M" note goes on its own line so a long count never runs into the range buttons.
    shown = ("" if len(pts) == len(table) else
             f"<br><span style='font-size:0.8em'>Showing the latest {TIMELINE_MAX_POINTS:,} of {len(table):,} "
             "messages, plus the window</span>")
    fig.update_layout(title=f"Your sent messages over time (dots only, no text){plot_sec('Section 4.2.3')}{shown}",
                      height=340 if shown else 320, showlegend=True, margin=dict(t=90) if shown else None,
                      legend=dict(orientation="h", y=-0.3, x=0),
                      xaxis=dict(rangeselector=dict(buttons=[
                          dict(count=1, label="1 day", step="day", stepmode="backward"),
                          dict(count=7, label="1 week", step="day", stepmode="backward"),
                          dict(count=1, label="1 month", step="month", stepmode="backward"),
                          dict(step="all", label="All shown")], x=1, xanchor="right", y=1.12)),
                      yaxis=dict(title="hour of day", range=[24, 0], tickvals=[0, 6, 12, 18, 24],
                                 ticktext=["12 AM", "6 AM", "12 PM", "6 PM", "12 AM"]))
    return fig


# ----------------------------------------------------------------------------- baseline captions
def active_span(hours: pd.Series, coverage: float = 0.9) -> str:
    """Shortest circular range of hours holding `coverage` of messages, e.g. '8 AM to 11 PM'."""
    counts = np.bincount(np.asarray(hours, dtype=int), minlength=24).astype(float)
    total = counts.sum()
    if total == 0:
        return "-"
    best = None
    for length in range(1, 25):
        for start in range(24):
            cov = sum(counts[(start + i) % 24] for i in range(length)) / total
            if cov >= coverage and (best is None or cov > best[2]):
                best = (start, length, cov)
        if best:
            break
    start, length, _ = best
    end = (start + length - 1) % 24
    return f"{fmt_hour(start)} to {fmt_hour(end)}"


def bubble_phrase(words: pd.Series) -> str:
    med = float(np.median(words)) if len(words) else 0.0
    size = "short" if med < 8 else ("medium-length" if med < 15 else "long")
    return f"Usually {size} bubbles, about {med:.0f} words"
