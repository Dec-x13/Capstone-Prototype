"""Home: the problem in 20 seconds (B2). Story labelled as an invented example; no images, emoji or gradients."""
from __future__ import annotations

import streamlit as st

from ui.components import md

STORY = [
    "Juan's account is taken over.",
    "Within minutes, five friends get “Uy, may GCash ka? Send back ko lang mamaya.”",
    "They trust it because it comes from Juan.",
    "Messenger's warnings focus on new contacts, and this comes from an old friend (Section 2.1).",
]
STEPS = [
    ("Learn the owner's normal", "From their own past messages."),
    ("Compare new messages", "With that normal."),
    ("Explain what changed", "In plain words."),
]


def render() -> None:
    with st.container(key="hl_story"):
        md('<section class="bg-home" aria-label="The problem">'
           '<p class="bg-kicker">The problem <span class="bg-label synth">Invented example</span></p>'
           '<ol class="bg-story">' + "".join(f"<li>{s}</li>" for s in STORY) + "</ol></section>")
    md('<p class="bg-idea">Each person chats in their own way. When the account\'s messages stop looking like the '
       "owner, that is worth checking.</p>")
    cards = "".join(f'<li class="bg-card"><span class="bg-card-n" aria-hidden="true">{i}</span>'
                    f'<p class="bg-card-t">{t}</p><p class="bg-card-d">{d}</p></li>'
                    for i, (t, d) in enumerate(STEPS, 1))
    md(f'<ol class="bg-cards" aria-label="How it works">{cards}</ol>')
    md('<p class="bg-offline">Runs offline. Message text never leaves the computer.</p>')
