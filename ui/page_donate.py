"""Donate page (manuscript Section 4.3.2): share messages received from a friend's account while it was used by
someone else. Five steps, then a researcher's second check. Everything stays in memory until the donor saves the
file with the download button. Names are shown as initials or [NAME]; numbers, links and emails are masked."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from core.config import SAMPLE_DIR
from core.donation import (CONFIRMATIONS, PERMISSION_LABEL, USE_NOTE, build_donation, capitalized_words, chat_messages,
                           donor_chats, name_parts,
                           redact, second_check, verify_donation)
from core.export_reader import UnknownLayoutError, detect_layouts, suggest_owner
from ui.components import SYNTH_LABEL, badge, empty, esc, md
from ui.state import ss

SAMPLE = SAMPLE_DIR / "donor"
SOURCES = [f"{SYNTH_LABEL}: donation example", "My own export"]


def _clear() -> None:
    for k in [k for k in ss.keys() if str(k).startswith("d_") and k not in ("d_src", "d_path")]:
        del ss[k]


def render() -> None:
    st.subheader("Donate messages from a takeover (Section 4.3.2)")
    st.markdown("Use this if a friend's account sent you messages that the friend later said were **not from them**. "
                "You pick only those messages. Names, numbers, links and dates are removed before anything is saved. "
                "Nothing leaves this computer unless you save the file and hand it over.")
    md(f'<p class="bg-note">{esc(USE_NOTE)}</p>')
    src = st.radio("Messages from", SOURCES, key="d_src", horizontal=True, on_change=_clear)
    synthetic = src == SOURCES[0]
    if synthetic:
        root = SAMPLE
        md(badge(SYNTH_LABEL, "synth"))
    else:
        raw = st.text_input("Your Facebook export (folder or .zip files)", key="d_path", on_change=_clear)
        if not raw:
            empty("Paste the folder of your own Facebook download.")
            return
        root = Path(raw.strip().strip('"'))
        if not root.exists():
            st.error("That folder doesn't exist. Copy its address from File Explorer and paste it again.")
            return
    try:
        if not detect_layouts(root):
            st.error("No Messenger messages were found there. Use the JSON download.")
            return
        if ss.get("d_suggest_for") != str(root):
            ss["d_suggest"] = suggest_owner(root)
            ss["d_suggest_for"] = str(root)
    except (UnknownLayoutError, OSError, ValueError):
        st.error("This export couldn't be read. Download it again from Facebook in JSON format.")
        return
    donor = st.text_input("Your name as it appears in Messenger", value=ss["d_suggest"], key=f"d_donor_{root}")
    if "d_chats" not in ss:
        with st.spinner("Listing your chats..."):
            ss["d_chats"] = donor_chats(root, donor)
    chats = ss["d_chats"]
    if not chats:
        empty("No chats with messages from other people were found.")
        return

    st.markdown("#### 1. Choose the messages")
    labels = [c.label for c in chats]
    pick = st.selectbox("Chat (names shown as initials)", labels, index=None, key="d_chat",
                        placeholder="Choose the chat with your friend")
    if pick is None:
        return
    chat = chats[labels.index(pick)]
    if ss.get("d_loaded") != chat.thread_id:
        parts, msgs = chat_messages(root, donor, chat.thread_id)
        ss["d_parts"], ss["d_msgs"], ss["d_loaded"] = parts, msgs, chat.thread_id
    parts, msgs = ss["d_parts"], ss["d_msgs"]
    names = name_parts(parts)
    theirs = [m for m in msgs if not m.from_donor]  # the donor's own replies are never offered
    t0 = msgs[0].ts_ms if msgs else 0
    table = pd.DataFrame([{"Donate": False, "When": f"Day {int((m.ts_ms - t0) // 86_400_000) + 1}, "
                                                    f"{pd.Timestamp(m.ts_ms, unit='ms', tz='Asia/Manila'):%H:%M}",
                           "Message (names, numbers and links hidden)": redact(m.text, names)} for m in theirs])
    st.caption("Only messages sent by the other account are listed. Your own replies can't be selected.")
    edited = st.data_editor(table, key="d_pick", hide_index=True, use_container_width=True,
                            disabled=["When", "Message (names, numbers and links hidden)"])
    selected = [theirs[i].index for i, v in enumerate(edited["Donate"]) if v]

    st.markdown("#### 2. Confirm the takeover")
    method = st.radio("How do you know it was not your friend?", list(CONFIRMATIONS), index=None, key="d_method",
                      format_func=CONFIRMATIONS.get)

    st.markdown("#### 3. Hide more names and places")
    chosen_text = [m.text for m in msgs if m.index in set(selected)]
    cands = [w for w in capitalized_words(chosen_text) if w.lower() not in {n.lower() for n in names}]
    more_names = st.multiselect("Words that are names", cands, key="d_names",
                                help="Names of everyone in the chat are already hidden.")
    places = st.multiselect("Words that are places", [w for w in cands if w not in more_names], key="d_places")

    st.markdown("#### 4. Dates are removed")
    st.caption("Only the time between messages, in seconds, is kept.")

    st.markdown("#### 5. Review and save")
    if not selected:
        empty("Tick at least one message in step 1.")
        return
    if method is None:
        st.warning("Choose how the takeover was confirmed in step 2. Nothing is saved without it.")
        return
    permission = st.checkbox(PERMISSION_LABEL, key="d_permission", help=USE_NOTE)
    if not permission:
        st.warning("Tick that the account owner gave permission. Nothing is saved without it.")
        return
    doc = build_donation(msgs, selected, method, parts, more_names, places, owner_permission=permission)
    review = pd.DataFrame([{"Seconds after the previous message": "-" if m["gap_s"] is None else m["gap_s"],
                            "Message as it will be saved": m["text"]} for m in doc["messages"]])
    st.dataframe(review, hide_index=True, use_container_width=True)
    problems = verify_donation(doc)
    if problems:
        st.error("Fix these before saving: " + "; ".join(problems))
        return
    st.download_button("Save donation file", json.dumps(doc, ensure_ascii=False, indent=1).encode("utf-8"),
                       file_name="donation.json", mime="application/json", type="primary", key="d_save")
    st.caption("The file holds the hidden-name text, the gaps, how the takeover was confirmed and that the owner gave "
               "permission. It has no chat name, "
               "no names and no dates.")


def render_second_check() -> None:
    with st.expander("Second check (researcher)", expanded=False):
        up = st.file_uploader("Open a donation file", type=["json"], key="d_check_file")
        if up is None:
            return
        try:
            doc = json.loads(up.getvalue().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            st.error("That file is not a donation file.")
            return
        problems = verify_donation(doc)
        st.markdown(f"**{doc.get('n_messages', 0)} messages** · confirmed by: "
                    f"{CONFIRMATIONS.get(doc.get('confirmation'), 'unknown')} · "
                    f"{'already checked' if doc.get('checked') else 'not checked yet'}")
        if problems:
            st.error("Problems: " + "; ".join(problems))
        extra = st.text_input("More words to hide (comma-separated)", key="d_check_extra")
        words = [w.strip() for w in extra.split(",") if w.strip()]
        note = st.text_input("Note (optional, no names)", key="d_check_note")
        checked = second_check(doc, words, note)
        st.dataframe(pd.DataFrame([{"Gap (s)": m["gap_s"], "Text": m["text"]} for m in checked["messages"]]),
                     hide_index=True, use_container_width=True)
        if verify_donation(checked):
            st.error("Still has problems: " + "; ".join(verify_donation(checked)))
            return
        st.download_button("Save checked file", json.dumps(checked, ensure_ascii=False, indent=1).encode("utf-8"),
                           file_name="donation_checked.json", mime="application/json", key="d_check_save")
