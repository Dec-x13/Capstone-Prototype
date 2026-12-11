"""B6: a closed "Questions you may have" expander at the bottom of each page. Short answers, manuscript facts only."""
from __future__ import annotations

import streamlit as st

QA = {
    "Load data": [
        ("Do you read my friends' messages?", "No. They are dropped while each file is read, before anything else "
                                              "happens."),
        ("Does it need internet?", "No. Everything runs on this computer."),
        ("What about encrypted chats?", "They are read from the secure-storage download. Chats that moved to "
                                        "end-to-end encryption are missing from the ordinary download."),
    ],
    "Your baseline": [
        ("Why 100 messages?", "It is the starting value. Research question 3 tests baselines of 50 to 200 messages."),
        ("What if I mostly chat in groups?", "This page shows the one-to-one vs group mix and how many days the "
                                             "baseline covers. You can also use one kind of chat only."),
        ("What about Bikol words it doesn't know?", "This page shows the share of words with a language tag. The "
                                                    "word lists are preliminary and will be expanded."),
    ],
    "Check a window": [
        ("What if I'm just tired or traveling?", "It compares with a context-matched baseline when it can, and "
                                                 "several behavior groups must change before the level is High."),
        ("Is High proof?", "No. It is a reason to verify, for example by asking the owner through another channel."),
        ("What if someone has very few messages?",
         "With fewer than 50 messages before the window there is no baseline and no behavioral risk level; only the "
         "content indicators run. From 50 up to the recommended size, the level is shown with a Limited history tag. "
         "With fewer than 10 earlier windows to the same person or kind of chat, or a person never messaged before, "
         "the whole baseline is used, and the explanation says so (Table 4.7)."),
    ],
    "Simulate": [
        ("Why simulate?", "Real takeovers are rare and private. The study's scenarios are reported, staged and "
                          "imitation takeovers (Section 4.1.3, Table 4.3); this page is a "
                          "demonstration with a different writer."),
        ("Doesn't insertion leave traces?", "See the self-insertion column: the owner's own messages inserted the "
                                            "same way should stay mostly Low."),
    ],
    "About": [
        ("Is this a Messenger plug-in?", "No. It is an offline analysis of an export; integration is out of scope "
                                         "(Section 1.4)."),
        ("How accurate is it?", "Not measured yet. Experiments 1 to 4 will measure it."),
    ],
}


def render(page: str) -> None:
    items = QA.get(page)
    if not items:
        return
    with st.expander("Questions you may have", expanded=False):
        for q, a in items:
            st.markdown(f"**{q}** {a}")
