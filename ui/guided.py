"""Guided demo mode (B1): a slim step bar with Back and Next that walks the panel through the questions. Next
switches to the right page and highlights the one thing to look at (a keyed container, outlined with CSS).

Seven steps normally; six in presenter mode, which skips the Content + behavior page (Section 4.2.3)."""
from __future__ import annotations

import streamlit as st

from ui.components import PRESENTER_HIDDEN, esc, md
from ui.state import ss

# (page, question shown on screen, one- or two-sentence answer, keyed container(s) to highlight)
STEPS = [
    ("Home", "What problem does this solve?",
     "A taken-over account messages the owner's friends, who trust it because it is an old contact. The app checks "
     "whether the account's messages still look like the owner.", ["hl_story"]),
    ("Load data", "What data do you take, and what do you throw away?",
     "Only the owner's own sent text messages are kept, and contacts become codes. Everyone else's messages, media, "
     "calls and duplicates are dropped while the export is read, offline.", ["hl_load_A"]),
    ("Your baseline", "What does “normal” look like for this person?",
     "Normal is the owner's N messages just before the ones being checked. The k newest messages are checked "
     "together as one window.", ["hl_profile", "hl_profile_line"]),
    ("Check a window", "Does the owner's own new message look normal?",
     "The card shows the risk level, how many of six behavior groups changed, the top reason and what it was "
     "compared with. For the owner's own messages it should mostly say Low.", ["hl_card_check"]),
    ("Simulate", "What happens when someone else writes?",
     "Three columns: the owner's own later messages, the owner's messages inserted from another time, and a "
     "different writer inserted. With normal timing, only the third should change.", ["hl_compare"]),
    ("Content + behavior", "Why not just look for scam words?",
     "Money requests also appear in honest messages, and a takeover can happen without them. Behavior shows who is "
     "writing; content shows what is asked.", ["hl_hybrid"]),
    ("About", "What does this not claim?",
     "No performance figures: a change is a reason to verify, not proof. The study will measure it later in "
     "Experiments 1 to 4.", ["hl_limits"]),
]


def steps(presenter: bool | None = None) -> list[tuple]:
    """The guided steps for the current mode: presenter mode drops the pages hidden there."""
    if presenter is None:
        presenter = bool(ss.get("presenter"))
    return [s for s in STEPS if not (presenter and s[0] in PRESENTER_HIDDEN)]


def init() -> None:
    ss.setdefault("guide_step", 1)


def _go(step: int) -> None:
    st_list = steps()
    step = max(1, min(len(st_list), step))
    ss["guide_step"] = step
    ss["page"] = st_list[step - 1][0]
    ss["nav_w"] = ss["page"]


def start() -> None:
    _go(int(ss.get("guide_step", 1)))


def step_bar() -> None:
    st_list = steps()
    i = max(1, min(len(st_list), int(ss.get("guide_step", 1))))
    ss["guide_step"] = i
    page, question, answer, targets = st_list[i - 1]
    if ss.get("page") != page:  # the presenter clicked another page: follow it to that page's step
        match = [j for j, s in enumerate(st_list, 1) if s[0] == ss.get("page")]
        if match:
            i = match[0]
            ss["guide_step"] = i
            page, question, answer, targets = st_list[i - 1]
    with st.container(key="guide_bar"):
        md(f'<div class="bg-stepbar" role="region" aria-label="Guided demo">'
           f'<p class="bg-step-n">Step {i} of {len(st_list)} · “{esc(question)}”</p>'
           f'<p class="bg-step-a">{esc(answer)}</p></div>')
        c1, c2, _ = st.columns([1, 1, 6])
        c1.button("Back", key="guide_back", on_click=_go, args=(i - 1,), disabled=i == 1, use_container_width=True)
        c2.button("Next", key="guide_next", on_click=_go, args=(i + 1,), disabled=i == len(st_list),
                  type="primary", use_container_width=True)
    sel = ", ".join(f".st-key-{t}" for t in targets)
    st.html(f"<style>{sel} {{ outline: 4px solid var(--bg-accent); outline-offset: 6px; border-radius: 4px; }}</style>")
    if i == len(st_list) and not ss.get("presenter"):  # the everyday-user app is not part of Table 4.8
        st.button("Show the everyday-user version", key="guide_simple", type="primary",
                  on_click=lambda: ss.update(page="Everyday view"))
