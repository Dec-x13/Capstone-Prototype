"""Content + behavior (B5): the "hybrid" in the title. A 2 x 2 panel on SYNTHETIC windows built from users A and B,
with the content-only, behavior-only and combined view in every cell. Prototype rules, not trained models.
Shows which indicators fired, never the matched text."""
from __future__ import annotations

import json

import streamlit as st

from core.anonymize import RecipientCoder
from core.config import SAMPLE_DIR, cfg
from core.content import COMBINED_RULE, PROTOTYPE_NOTE, build_cases, fired, load_cues
from core.export_reader import load_owner_messages, suggest_owner
from core.features import prepare_messages
from ui.components import LEVEL_SHAPE, SYNTH_LABEL, badge, esc, md
from ui.glossary import sec, term
from ui.state import ss
from ui.theme import RISK_COLORS


def _cases():
    if "cb_cases" not in ss:
        coder = RecipientCoder()
        a = load_owner_messages(SAMPLE_DIR / "user_a", suggest_owner(SAMPLE_DIR / "user_a"), coder)
        b = load_owner_messages(SAMPLE_DIR / "user_b", suggest_owner(SAMPLE_DIR / "user_b"), coder)
        scam = json.loads((SAMPLE_DIR / "content_cases.json").read_text(encoding="utf-8"))
        k, n = int(cfg("windows", "k_default")), int(cfg("windows", "n_default"))
        ss["cb_cases"] = build_cases(prepare_messages(a.df), a.df, prepare_messages(b.df), b.df,
                                     scam["different_writer_asking_for_money"], k, n)
    return ss["cb_cases"]


def _level(level: str) -> str:
    return (f'<span class="bg-mini" style="--bg-risk:{RISK_COLORS[level]}">'
            f'<span aria-hidden="true">{LEVEL_SHAPE[level]}</span> {esc(level)}</span>')


def _cell(c) -> None:
    cues = fired(c.cues)
    cue_txt = ("Cue found: " + ", ".join(cues)) if cues else "No cue"
    md(f'''<div class="bg-cell" role="group" aria-label="{esc(c.title)}">
  <p class="bg-cell-t">{esc(c.title)}</p><p class="bg-cell-n">{esc(c.note)}</p>
  <dl class="bg-views">
    <dt>Content only</dt><dd>{esc(cue_txt)}</dd>
    <dt>Behavior only</dt><dd>{_level(c.result.level)} · {c.result.deviation.agreement} of 6 groups changed</dd>
    <dt>Combined</dt><dd>{_level(c.combined)}</dd>
  </dl></div>''')


def render() -> None:
    md(f'<h3 class="bg-h">Content + behavior {sec("Table 4.3 · Section 4.4")}</h3>')
    md(f'{badge(SYNTH_LABEL, "synth")} &nbsp;The four windows below are built from the two invented users, so this '
       "page works with no real data.")
    st.markdown("**Why not just look for scam words?** Content cues such as a money request appear in honest "
                "messages too, and a takeover can happen without them. Behavior shows *who* is writing; content "
                "shows *what* is asked.")
    labels = [lab for lab, _ in load_cues().values()]
    md(f'<p class="bg-note">Content indicators (keyword and pattern rules in Bikol, Tagalog and English, '
       f'<code>wordlists/content_cues.toml</code>): {esc(", ".join(labels))}.</p>')
    with st.spinner("Building the four synthetic windows..."):
        cells = _cases()
    with st.container(key="hl_hybrid"):
        md('<div class="bg-grid2"><span></span><p class="bg-colh">Content: no scam cue</p>'
           '<p class="bg-colh">Content: scam cue</p></div>')
        for row, label in ((0, "Behavior: like the owner"), (2, "Behavior: changed")):
            h, c1, c2 = st.columns([1, 3, 3], gap="small")
            h.markdown(f"**{label}**")
            with c1:
                _cell(cells[row])
            with c2:
                _cell(cells[row + 1])
        md(f'<p class="bg-rule"><b>Combined view:</b> {esc(COMBINED_RULE)}</p>'
           f'<p class="bg-note">{esc(PROTOTYPE_NOTE)} The {term("risk", "risk levels")} use the same '
           f"{term('cutoff', 'prototype cutoffs')}.</p>")
