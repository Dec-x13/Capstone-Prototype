"""Simulate page (B4): three columns that make the comparison self-evident.

1. Your own later messages      - natural variation (A's real window at this position)
2. Your own messages from another time, inserted - the self-insertion control (Revised3)
3. Different writer (demo)      - user B's ordinary messages inserted (not a reported takeover)

Columns 2 and 3 use the same insertion code (core.simulate.compare_three). Everything here is labelled Simulated.
"""
from __future__ import annotations

import random

import plotly.graph_objects as go
import streamlit as st

from core.config import cfg
from core.simulate import compare_three, repeat_three, self_insertion_start
from ui.components import LEVEL_SHAPE, badge, empty, md
from ui.glossary import plot_sec, sec
from ui.page_check import result_block
from ui.state import full_window_starts, prep, settings, ss
from ui.theme import RISK_COLORS, colors, show

CONDITIONS = {
    "normal": ("Normal timing", "Uses user A's own times and recipients, so only the writing can differ."),
    "takeover": ("Takeover timing",
                 f"Near-identical messages to {cfg('simulation', 'takeover_min_recipients')} to "
                 f"{cfg('simulation', 'takeover_max_recipients')} people, "
                 f"{cfg('simulation', 'takeover_min_gap_seconds')} to {cfg('simulation', 'takeover_max_gap_seconds')} "
                 "seconds apart, at a random hour. Provisional values (Section 4.1.3)."),
}
COLUMNS = [
    ("Your own later messages", "Natural variation. Expected to stay mostly Low."),
    ("Your own messages from another time, inserted", "Self-insertion control. Inserted exactly like column 3. "
                                                      "Expected to stay mostly Low."),
    ("Different writer (demo)", "User B's ordinary messages inserted into user A's timeline."),
]
HOW_TO_READ = ("If only the third column changes, the system is reacting to a different writer, not to the owner "
               "having an unusual day or to how the test was built.")
HOW_TO_READ_TAKEOVER = ("Takeover timing changes when and to whom messages are sent, on purpose. That alone is unusual, so "
                        "column 2 can change too. Compare columns 2 and 3: the difference is what the different writing "
                        "adds. For the cleanest check, use normal timing.")
RUNS = 20


def render(presenter: bool) -> None:
    md(f'{badge("Simulated", "sim")} &nbsp;Messages are inserted into user A\'s timeline right after A\'s baseline. '
       f'Nothing here is a real event, and none of it is a reported takeover. {sec("Section 4.1.3")}')
    pa, pb = prep("A"), prep("B")
    if pa is None or pb is None:
        missing = " and ".join(x for x, p in (("user A", pa), ("user B", pb)) if p is None)
        empty(f"Load {missing} on the Load data page to run the simulation.")
        return
    k, n, ctx = settings()
    at_options = [s for s in full_window_starts() if s + k <= len(pa)]
    if not at_options or len(pb) < k:
        empty(f"Not enough messages for N = {n} and k = {k}. Lower N in the sidebar.")
        return

    if not presenter:
        c1, c2 = st.columns(2, gap="large")
        at_no = c1.slider("Position in user A's timeline (window number)", 1, len(at_options),
                          max(1, len(at_options) // 2), key="sim_at")
        b_no = c2.slider("User B's window number", 1, len(pb) // k, max(1, len(pb) // (2 * k)), key="sim_b")
    else:
        at_no, b_no = ss.get("sim_at", max(1, len(at_options) // 2)), ss.get("sim_b", max(1, len(pb) // (2 * k)))
    at, b_start = at_options[at_no - 1], (b_no - 1) * k
    cond = st.radio("Timing condition", list(CONDITIONS), horizontal=True, key="sim_cond",
                    format_func=lambda c: CONDITIONS[c][0], captions=[CONDITIONS[c][1] for c in CONDITIONS])

    b1, b2, b3, _ = st.columns([1, 1, 1, 2])
    run = b1.button("Run simulation", type="primary", use_container_width=True)
    again = b2.button("Run again", use_container_width=True, disabled=cond != "takeover",
                      help="Draws new random recipients, gaps and hour for takeover timing.")
    # Presenter mode follows Section 4.2.3: no performance figures are drawn from the demo, and a count out of 20
    # reads like one, so the repeated run is only offered outside presenter mode.
    many = False if presenter else b3.button(f"Run {RUNS} times", use_container_width=True,
                                             help=f"Repeats the comparison at {RUNS} random positions.")
    if again:
        ss["sim_seed"] = int(ss["sim_seed"]) + 1
    if run or again:
        bar = st.progress(0.0, text="Scoring your own later messages...")
        self_start = self_insertion_start(pa, at, k, n, random.Random(int(ss["sim_seed"])))
        ss["sim3"] = compare_three(pa, pb, at, b_start, self_start, k, n, cond, int(ss["sim_seed"]), ctx)
        bar.progress(1.0, text="Done: three columns scored.")
    if many:
        bar = st.progress(0.0, text=f"Run 1 of {RUNS}: inserting and scoring...")
        ss["sim20"] = (cond, repeat_three(pa, pb, at_options, k, n, cond, RUNS, seed=int(ss["sim_seed"]),
                                          use_context=ctx,
                                          progress=lambda i, m: bar.progress(i / m, text=f"Run {i} of {m} done")))

    md(f'<p class="bg-howto"><b>How to read this:</b> '
       f'{HOW_TO_READ if cond == "normal" else HOW_TO_READ_TAKEOVER}</p>')
    if "sim20" in ss and not presenter:
        repeat_strips(*ss["sim20"])
    if "sim3" not in ss:
        empty("Choose a timing condition and press Run simulation.")
        return
    c = ss["sim3"]
    st.caption(f"{CONDITIONS[c.other_info.condition][0]} · columns 2 and 3 inserted at the same position with the "
               "same timing.")
    cols = st.container(key="hl_compare").columns(3, gap="medium")
    for i, (col, (title, note), (res, sim)) in enumerate(zip(cols, COLUMNS, [(c.own, False), (c.self_inserted, True),
                                                                         (c.other_inserted, True)]), 1):
        with col:
            st.markdown(f"#### {i}. {title}")
            st.caption(note)
            result_block(res, f"sim_col{i}", simulated=sim, presenter=True, compact=True)


def repeat_strips(cond: str, rows: list[tuple[str, str, str]]) -> None:
    c = colors()
    st.markdown(f"**{len(rows)} runs at random positions** · {CONDITIONS[cond][0].lower()} · "
                "Demonstration on two people. Not a performance measure.")
    fig = go.Figure()
    labels = ["Own later", "Self-inserted", "Different writer"]
    for j, lab in enumerate(labels):
        levels = [r[j] for r in rows]
        fig.add_trace(go.Scatter(
            x=list(range(1, len(rows) + 1)), y=[lab] * len(rows), mode="markers",
            marker=dict(size=18, color=[RISK_COLORS[lv] for lv in levels],
                        symbol=["circle-open" if lv == "Low" else ("diamond" if lv == "Medium" else "triangle-up")
                                for lv in levels], line=dict(width=2, color=[RISK_COLORS[lv] for lv in levels])),
            hovertemplate="run %{x}: %{text}<extra></extra>", text=levels, showlegend=False))
    counts = [sum(r[j] != "Low" for r in rows) for j in range(3)]
    fig.update_layout(title="Risk level per run" + plot_sec("Section 4.1.3"),
                      height=250, xaxis=dict(title="run", dtick=1, range=[0.5, len(rows) + 0.5]),
                      yaxis=dict(autorange="reversed"), margin=dict(l=130))
    show(fig, "sim20_strips")
    md('<p class="bg-note">' + " · ".join(f"<b>{lab}</b>: Medium or High {n} of {len(rows)}"
                                          for lab, n in zip(labels, counts))
       + f" · shapes: {LEVEL_SHAPE['Low']} Low, {LEVEL_SHAPE['Medium']} Medium, {LEVEL_SHAPE['High']} High</p>")
