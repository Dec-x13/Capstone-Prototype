"""Simple app for everyday users: one page, three steps, plain words, no settings.

It uses the same pipeline as the full app (core/, defaults from config.toml: k = 5, N = 100, context-matched
baseline on) and the same privacy rules: message text stays in memory, nothing is written to disk, and no message
text is shown at all.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.anonymize import RecipientCoder
from core.config import SAMPLE_DIR, cfg
from core.export_reader import UnknownLayoutError, detect_layouts, load_owner_messages, suggest_owner
from core.features import LAUGH_STYLES, prepare_messages
from core.pipeline import WindowResult, evaluate
from core.simulate import simulate
from core.windows import valid_window_starts
from ui.components import CUTOFF_NOTE, SYNTH_LABEL, active_span, esc, md
from ui.theme import RISK_COLORS

ss = st.session_state
CSS = (Path(__file__).resolve().parent / "simple.css").read_text(encoding="utf-8")
RECENT_GROUPS = 12  # latest groups of k messages to check

FRIENDLY = {
    "Low": "Looks like you",
    "Medium": "A little different from usual",
    "High": "Very different from usual",
}
MIX_WORDS = {
    "Bi-lish": "Bi-lish (Bikol and English)", "Tag-col": "Tag-col (Tagalog and Bikol)",
    "Taglish": "Taglish (Tagalog and English)", "Bikol": "Bikol", "Tagalog": "Tagalog", "English": "English",
}
SOURCES = ["Try it with sample data", "Use my own Facebook download"]


def k_n() -> tuple[int, int]:
    return int(cfg("windows", "k_default")), int(cfg("windows", "n_default"))


def start_over() -> None:
    for key in list(ss.keys()):
        del ss[key]


def step(num: int, title: str, lead: str = "") -> None:
    md(f'<div class="sg-step"><span class="sg-num" aria-hidden="true">{num}</span>'
       f'<p class="sg-title">Step {num}. {esc(title)}</p></div>'
       + (f'<p class="sg-lead">{esc(lead)}</p>' if lead else ""))


# ----------------------------------------------------------------------------- step 1: open the download
def step_open() -> None:
    step(1, "Open your Messenger download",
         "This app reads the copy of your messages that Facebook lets you download. Everything stays on this "
         "computer, and other people's messages are ignored.")
    if "s_prep" in ss:
        n = len(ss["s_prep"])
        label = f" &nbsp;<span class=\"bg-label synth\">{esc(SYNTH_LABEL)}</span>" if ss.get("s_synthetic") else ""
        md(f'<p class="sg-lead">✓ Read <b>{n:,}</b> of your own messages.{label}</p>')
        return
    src = st.radio("Where are your messages?", SOURCES, key="s_src", horizontal=True)
    synthetic = src == SOURCES[0]
    if synthetic:
        path = SAMPLE_DIR / "user_a"
        st.caption(f"{SYNTH_LABEL}: an invented person, made for trying the app.")
    else:
        raw = st.text_input("Folder of your Facebook download (or the folder with its .zip files)", key="s_path",
                            placeholder=r"C:\Users\you\Downloads\facebook-download")
        with st.expander("How do I get my download?"):
            st.markdown("On Facebook, open **Accounts Center → Your information and permissions → Download your "
                        "information**. Choose **Messages**, format **JSON**, and wait for Facebook's email. "
                        "Save the .zip files into one folder and paste that folder here. You don't need to unzip them.")
        if not raw:
            return
        path = Path(raw.strip().strip('"'))
        if not path.exists():
            st.error("That folder doesn't exist. Copy the folder's address from File Explorer and paste it again.")
            return
    try:
        if not detect_layouts(path):
            st.error("No Messenger messages were found there. Make sure you picked the JSON download (not HTML) "
                     "and pasted the folder that holds it.")
            return
        if ss.get("s_suggest_for") != str(path):
            with st.spinner("Finding your name in the messages..."):
                ss["s_suggest"] = suggest_owner(path)
            ss["s_suggest_for"] = str(path)
    except (UnknownLayoutError, OSError, ValueError):
        st.error("This download couldn't be read. Download it again from Facebook in JSON format.")
        return
    name = st.text_input("Is this your name as it appears in Messenger?", value=ss["s_suggest"],
                         key=f"s_name_{path}", help="Only messages sent by this name are used.")
    if st.button("Start", type="primary", key="s_start"):
        with st.spinner("Reading your messages. Large downloads take about 15 seconds..."):
            res = load_owner_messages(path, name, RecipientCoder())
        if len(res.df) == 0:
            st.error(f"No messages sent by “{name}” were found. Check the spelling; it must match exactly.")
            return
        k, n = k_n()
        if len(res.df) < n + k:
            st.error(f"Only {len(res.df)} of your messages were found. The app needs at least {n + k}.")
            return
        ss["s_prep"] = prepare_messages(res.df)  # numbers only; the text is dropped with `res`
        ss["s_synthetic"] = synthetic
        st.rerun()


# ----------------------------------------------------------------------------- step 2: usual habits
def render_embedded(prep) -> None:
    """The everyday-user view inside the full app (B9), for user A's loaded timeline."""
    st.html(f"<style>{CSS}</style>")
    k, n = k_n()
    key = ("s_emb", len(prep), k, n)
    if ss.get("s_emb_key") != key:
        starts = list(valid_window_starts(len(prep), k, n))[-RECENT_GROUPS:]
        with st.spinner("Comparing the latest messages with the usual habits..."):
            ss["s_emb"] = [evaluate(prep, s, k, n) for s in starts]
        ss["s_emb_key"] = key
    results = ss["s_emb"]
    if not results:
        st.info("Not enough messages for the everyday view.")
        return
    st.markdown("**What an everyday user would see.** The same pipeline, with every number and setting hidden.")
    step_habits(results[-1])
    step_check(results)
    footer()


def latest_results() -> list[WindowResult]:
    if "s_recent" not in ss:
        k, n = k_n()
        prep = ss["s_prep"]
        starts = list(valid_window_starts(len(prep), k, n))[-RECENT_GROUPS:]
        ss["s_recent"] = [evaluate(prep, s, k, n) for s in starts]
    return ss["s_recent"]


def step_habits(res: WindowResult) -> None:
    k, n = k_n()
    bm = res.baseline.messages
    step(2, "How you usually message",
         f"Learned from your {n} messages before the latest ones "
         f"({bm['ts'].iloc[0]:%b %d} to {bm['ts'].iloc[-1]:%b %d, %Y}).")
    med = float(bm["n_words"].median())
    size = "short messages" if med < 8 else ("medium-length messages" if med < 15 else "long messages")
    laugh = bm["laugh"].value_counts(normalize=True).reindex(LAUGH_STYLES, fill_value=0).drop("none")
    laugh_line = (f"You usually laugh with “{laugh.idxmax()}”" if laugh.max() >= 0.03
                  else "You rarely type laughter like “haha”")
    mix = MIX_WORDS.get(res.baseline_mix, "a mix of languages")
    lines = [f"You usually message between {active_span(bm['hour']).replace(' to ', ' and ')}",
             f"You send {size}, about {med:.0f} words each",
             f"You mostly write in {mix}",
             laugh_line]
    md('<ul class="sg-habits">' + "".join(f"<li>{esc(x)}</li>" for x in lines) + "</ul>")


# ----------------------------------------------------------------------------- step 3: latest messages
def _when(res: WindowResult) -> str:
    ts = res.window.table["ts"]
    a, b = ts.iloc[0], ts.iloc[-1]
    end = f"{b:%I:%M %p}".lstrip("0")
    return f"{a:%a, %b %d} · {a:%I:%M %p}".replace(" 0", " ").lstrip("0") + (f" to {end}" if end else "")


# Everyday words for the few research terms in core/explain.py's reasons (the full app keeps the thesis wording).
PLAIN = [
    ("this user's busiest hours", "your busiest hours"), ("this user's usual writing", "your usual writing"),
    ("character patterns", "spelling and typing patterns"),
    ("ambiguous (shared) words", "words that belong to more than one language"),
    ("bubbles per burst", "messages in a row"), ("bubbles", "messages"),
    ("in one window", "in this group"),
    ("new recipients", "new people"), ("new recipient", "new person"),
    ("varied recipients", "varied contacts"), ("fewer recipients", "fewer contacts"),
]


def plain(reason: str) -> str:
    for a, b in PLAIN:
        reason = reason.replace(a, b)
    return reason[0].upper() + reason[1:]


def _reasons(res: WindowResult, top: int = 3) -> list[str]:
    return [plain(r) for r in res.reasons[:-2][:top]]  # drop the two summary lines (agreement, habits/length)


def item(res: WindowResult, title: str | None = None) -> None:
    color = RISK_COLORS[res.level]
    reasons = "" if res.level == "Low" else "<ul>" + "".join(f"<li>{esc(r)}</li>" for r in _reasons(res)) + "</ul>"
    md(f'<div class="sg-item" style="--sg-color:{color}"><p class="sg-when">{esc(title or _when(res))}</p>'
       f'<p class="sg-label">{esc(FRIENDLY[res.level])}<span class="sg-chip">{esc(res.level)}</span></p>'
       f"{reasons}</div>")


def step_check(results: list[WindowResult]) -> None:
    k, _ = k_n()
    step(3, "Check your latest messages",
         f"Your latest {len(results) * k} messages, in groups of {k}, compared with your usual habits.")
    odd = [r for r in results if r.level != "Low"]
    worst = "High" if any(r.level == "High" for r in odd) else ("Medium" if odd else "Low")
    if not odd:
        head, sub = "Your latest messages look like you.", "Nothing stands out from how you usually message."
    else:
        head = (f"{len(odd)} of {len(results)} groups look different from how you usually message.")
        sub = "That is worth a quick look. It is not proof that someone else wrote them."
    md(f'<div class="sg-verdict" style="--sg-color:{RISK_COLORS[worst]}" role="status">'
       f'<p class="sg-head">{esc(head)}</p><p class="sg-sub">{esc(sub)}</p></div>')
    if odd:
        st.markdown("**Groups that look different, newest first**")
        for r in reversed(odd):
            item(r)
        with st.container(border=True):
            st.markdown("**What should I do?**\n\n"
                        "- **If you wrote these:** nothing. Everyone writes differently sometimes, for example in "
                        "a hurry, late at night, or to someone new.\n"
                        "- **If you don't recognize them:** change your Facebook password and check which devices "
                        "are logged in to your account.")
    with st.expander(f"Show all {len(results)} groups"):
        for r in reversed(results):
            item(r)


# ----------------------------------------------------------------------------- example
def example(results: list[WindowResult]) -> None:
    with st.expander("See an example: what if someone else typed on your account?"):
        st.markdown('<span class="bg-label sim">Example (simulated)</span> &nbsp;Messages from an invented '
                    "person are placed after your latest messages, sent quickly to several of your contacts. "
                    "Nothing here really happened.", unsafe_allow_html=True)
        if st.button("Show the example", key="s_example"):
            k, n = k_n()
            other = ss.get("s_other")
            if other is None:
                b = load_owner_messages(SAMPLE_DIR / "user_b", suggest_owner(SAMPLE_DIR / "user_b"), RecipientCoder())
                other = ss["s_other"] = prepare_messages(b.df)
            prep = ss["s_prep"]
            at = results[-1].split.start  # right after the baseline of the latest group
            res, _ = simulate(prep, other, at, len(other) // 2, k, n, "takeover", seed=7)
            ss["s_example_res"] = res
        if "s_example_res" in ss:
            item(ss["s_example_res"], "Example (simulated)")


def footer() -> None:
    md('<p class="sg-foot">Thesis prototype. It estimates how unusual your latest messages are for you, based '
       f"only on your own habits. A change is not proof of anything. {esc(CUTOFF_NOTE)}</p>")
