"""BehaviorGuard: feasibility prototype (behavior-only pipeline, manuscript Section 4.2.3 / Table 4.8).

Runs fully offline. Raw message text lives only in this process's memory (st.session_state) and is
never written to disk, logs or caches. Anything displayed is masked.

    streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from core.config import cfg
from ui import (page_about, page_baseline, page_check, page_content, page_donate, page_home, page_load,
                page_simulate, page_words)
from ui import glossary, guided, qa, simple, startup
from ui.components import (CUTOFF_NOTE, PRESENTER_HIDDEN, SAMPLE_BANNER, SYNTH_LABEL, badge, header, md,
                           pipeline_strip, visible_pages)
from ui.state import CHAT_FILTERS, any_synthetic, init, reset, ss
from ui.theme import inject

st.set_page_config(page_title="BehaviorGuard", page_icon=":material/shield:", layout="wide",
                   initial_sidebar_state="expanded")
init()

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### BehaviorGuard")
    ss.setdefault("presenter_w", ss["presenter"])  # a keyed toggle keeps its state when switched on and off
    ss["presenter"] = st.toggle("Presenter mode", key="presenter_w",
                                help="Larger type and only the Table 4.8 demo (Section 4.2.3): hides advanced "
                                     "controls, Content + behavior, Word lists and Run 20 times. Keeps the labels "
                                     "and disclaimers.")
    presenter = ss["presenter"]
    if not presenter:
        st.markdown("**Settings**")
        ss["k"] = st.select_slider("Window size k (messages)", options=cfg("windows", "k_options"), value=ss["k"])
        n_opts = [x for x in cfg("windows", "n_options") if x >= cfg("history", "minimum_messages")]
        ss["n"] = st.select_slider("Baseline size N (messages)", options=n_opts,
                                   value=ss["n"] if ss["n"] in n_opts else n_opts[0])
        ss["ctx"] = st.toggle("Context-matched baseline when possible", value=ss["ctx"],
                              help=f"Compare only with baseline windows to the same recipient (or the same kind of "
                                   f"chat) when there are at least {cfg('deviation', 'context_min_windows')} of them.")
        ss["chat_filter"] = st.radio("Chats used for user A", CHAT_FILTERS, key="chat_filter_w",
                                     index=CHAT_FILTERS.index(ss["chat_filter"]),
                                     help="Build the baseline and windows from all chats, or one kind only.")
    else:
        st.markdown(f"Window **k = {ss['k']}** · baseline **N = {ss['n']}** · context matching "
                    f"**{'on' if ss['ctx'] else 'off'}** · {ss['chat_filter'].lower()}")
    if any_synthetic():
        md(badge(SYNTH_LABEL, "synth"))
    guided_on = st.toggle("Guided demo", key="guided", on_change=guided.start,
                          help=f"{len(guided.steps(presenter))} steps with Back and Next; each answers one question "
                               "the panel may ask.")
    st.button("Reset", on_click=reset, use_container_width=True)
    startup.sample_button("side_sample")
    if not presenter:
        ss["rehearsed"] = int(st.number_input("Rehearsed window number (this session)", 0, 100000,
                                              int(ss.get("rehearsed") or 0), key="rehearsed_w",
                                              help="Set the window you rehearsed; Check a window can jump to it."))
    startup.panel()
    donate_mode = st.toggle("Donation tool", key="donate_mode",
                            help="For donors after ethics clearance (Section 4.3.2): share messages from a takeover. Used only "
                                 "if the ethics committee approves a waiver and the account owner gives permission.")
    st.caption(CUTOFF_NOTE)

inject(presenter)
glossary.new_page()


def sample_banner() -> None:
    """Presenter mode with the sample loaded: say so on every page (Section 4.2.3 demo uses real exports only)."""
    if presenter and any_synthetic():
        md(f'<div class="bg-sample-banner" role="note"><p>{SAMPLE_BANNER}</p></div>')


if donate_mode:
    header(True)
    sample_banner()
    page_donate.render()
    page_donate.render_second_check()
    st.caption(CUTOFF_NOTE)
    st.stop()

# ----------------------------------------------------------------------------- navigation + header
header(any_synthetic())
sample_banner()
PAGES = visible_pages(presenter)
if presenter and (ss["page"] in PRESENTER_HIDDEN or ss["page"] == "Everyday view"):
    ss["page"] = "Home"  # pages outside Table 4.8 are not shown in presenter mode
if "nav_w" in ss and ss["nav_w"] is not None and ss["nav_w"] not in PAGES:
    ss.pop("nav_w")
if ss["page"] in PAGES or "nav_w" not in ss:
    choice = st.segmented_control("Page", PAGES, default=ss["page"] if ss["page"] in PAGES else None, key="nav_w",
                                  label_visibility="collapsed")
    if choice and choice != ss["page"]:
        ss["page"] = choice
else:  # the everyday view is reached from the last guided step, not from the page buttons
    st.button("Back to the full app", key="back_full", on_click=lambda: ss.update(page="About", nav_w="About"))
page = ss["page"]
pipeline_strip(page)
if ss.get("guided"):
    guided.step_bar()
    page = ss["page"]

if page == "Home":
    page_home.render()
elif page == "Load data":
    page_load.render()
elif page == "Your baseline":
    page_baseline.render()
elif page == "Check a window":
    page_check.render(presenter)
elif page == "Simulate":
    page_simulate.render(presenter)
elif page == "Content + behavior":
    page_content.render()
elif page == "Word lists":
    page_words.render()
elif page == "Everyday view":
    from ui.state import prep as _prep
    if _prep("A") is None:
        st.info("Load user A first (or press Use the sample instead in the sidebar).")
    else:
        simple.render_embedded(_prep("A"))
else:
    page_about.render()
qa.render(page)

st.caption(CUTOFF_NOTE + " A change in behavior is a risk signal worth verifying, not proof.")
