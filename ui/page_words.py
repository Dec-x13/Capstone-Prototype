"""Word lists: a researcher tool to tag user A's most frequent unknown words and grow the seed word lists.
Shows single words and counts only (letters only, so no numbers), never whole messages."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.features import prepare_messages
from core.export_reader import name_hash
from core.language_tagger import LANGS, add_words, unknown_word_table
from ui.components import empty, facts
from ui.state import ss

CHOICES = ["Skip", "Bikol", "Tagalog", "English"]


def _coverage(prep) -> dict[str, float]:
    t = prep.table
    known = {lang: int(t[f"n_{lang}"].sum()) for lang in LANGS + ("ambiguous",)}
    total = int(t["n_plain_words"].sum()) or 1
    out = {lang.capitalize(): v / total for lang, v in known.items()}
    out["Not in any list"] = max(0.0, 1 - sum(out.values()))
    return out


def _refresh_features() -> None:
    for slot in ("A", "B"):
        if f"{slot}_df" in ss:
            ss[f"{slot}_prep"] = prepare_messages(ss[f"{slot}_df"])
    ss["results"] = {}
    ss.pop("sim", None)
    ss.pop("word_candidates", None)


def render() -> None:
    if "A_df" not in ss:
        empty("Load user A's data first. This page lists the words in user A's messages that are in no word list, "
              "so you can tag them.")
        return
    st.subheader("Grow the word lists")
    st.markdown("The language tagger only knows the words in `wordlists/`. Tag the most frequent unknown words "
                "below, and they are added to the lists. A word saved under two languages becomes *ambiguous*.")
    cov = _coverage(ss["A_prep"])
    facts([(k, f"{v:.0%} of words") for k, v in cov.items()])
    st.warning("Saved words go into the project's `wordlists/*.txt` files, which may be shared on GitHub. "
               "Choose **Skip** for names, places you'd rather not share, and anything private.")

    if "word_candidates" not in ss:
        names = ss.get("A_names", frozenset())
        with st.spinner("Counting unknown words..."):
            ss["word_candidates"] = unknown_word_table(ss["A_df"]["text"], min_count=3,
                                                       exclude=lambda w: name_hash(w) in names)
    skipped = ss.setdefault("words_skipped", set())
    pending = [r for r in ss["word_candidates"] if r["word"] not in skipped]
    if not pending:
        st.success("No unknown words used 3 or more times are left to review.")
        return
    how_many = st.select_slider("Words to review at a time", [20, 40, 80], value=40, key="words_n")
    table = pd.DataFrame([{"Word": r["word"], "Times used": r["count"],
                           "Possible name": "Yes" if r["possible_name"] else "", "Not a name": False,
                           "Language": "Skip"} for r in pending[:how_many]])
    st.caption(f"{len(pending):,} unknown words are used 3 or more times. The most frequent come first. "
               "Names of people in the chats are never listed. Words usually written with a capital letter are "
               "marked **Possible name**: they are saved only if you tick **Not a name**.")
    edited = st.data_editor(
        table, key="words_editor", hide_index=True, use_container_width=True,
        disabled=["Word", "Times used", "Possible name"],
        column_config={"Language": st.column_config.SelectboxColumn("Language", options=CHOICES, required=True),
                       "Not a name": st.column_config.CheckboxColumn("Not a name")},
    )
    if st.button("Save tagged words", type="primary", key="words_save"):
        ok = (edited["Possible name"] != "Yes") | edited["Not a name"]
        held = int(((edited["Language"] != "Skip") & ~ok).sum())
        added = {}
        for lang in LANGS:
            words = edited.loc[(edited["Language"] == lang.capitalize()) & ok, "Word"].tolist()
            if words:
                added[lang] = add_words(lang, words)
        skipped.update(edited.loc[edited["Language"] == "Skip", "Word"].tolist())
        with st.spinner("Re-tagging messages with the new word lists..."):
            _refresh_features()
        total = sum(added.values())
        msg = ", ".join(f"{n} {lang.capitalize()}" for lang, n in added.items() if n) or "none"
        held_msg = f" {held} possible names were not saved because **Not a name** was not ticked." if held else ""
        ss["words_flash"] = (f"Saved {total} words ({msg}).{held_msg} Skipped words are hidden for this session "
                             "only and are not saved.")
        st.rerun()
    if "words_flash" in ss:
        st.success(ss.pop("words_flash"))
