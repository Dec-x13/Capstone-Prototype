"""BehaviorGuard, simple version for everyday users. Run: streamlit run simple_app.py (or run_simple.bat).

Same pipeline and privacy rules as the full app (app.py); this one hides every setting and number and walks the
user through three steps in plain words. Offline only: no network calls, no telemetry.
"""
from __future__ import annotations

import streamlit as st

from ui import simple
from ui.theme import inject

st.set_page_config(page_title="BehaviorGuard", page_icon=":material/shield:", layout="centered",
                   initial_sidebar_state="collapsed")
inject()
st.html(f"<style>{simple.CSS}</style>")

st.title("BehaviorGuard")
st.markdown('<p class="sg-lead">Checks whether your latest Messenger messages still look like the way '
            "<b>you</b> usually write.</p>", unsafe_allow_html=True)

simple.step_open()
if "s_prep" in st.session_state:
    with st.spinner("Comparing your latest messages with your usual habits..."):
        results = simple.latest_results()
    simple.step_habits(results[-1])
    simple.step_check(results)
    simple.example(results)
    st.button("Start over", on_click=simple.start_over, key="s_reset")
simple.footer()
