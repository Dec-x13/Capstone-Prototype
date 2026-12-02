"""One glossary for the whole app (B3). `term()` shows a small "?" tooltip the first time a term appears on a page.
`sec()` is the small grey manuscript reference next to chart and card titles. Only sections the manuscript names for
these parts are used (Table 4.3 features, Table 4.5 pipeline, 4.1.3 scenarios, 4.2.2 thresholds, 4.2.3 pipeline,
4.3.2 donation, 4.4 Experiment 1)."""
from __future__ import annotations

import html

TERMS = {
    "baseline": ("Baseline (N)", "The owner's N messages just before the ones being checked: \"normal\" for them."),
    "window": ("Window (k)", "The k newest messages being checked together."),
    "group": ("Behavior group", "One of six kinds of habit: timing, bubbles, language mix, writing habits, "
                                "recipients, variety."),
    "changed": ("Changed", "Further from the owner's normal than their own messages usually go."),
    "agreement": ("Agreement", "How many of the six groups changed. One alone is common; several at once is unusual."),
    "context": ("Context-matched", "Compared only with past messages to the same person or the same kind of chat."),
    "risk": ("Risk level", "Low, Medium or High: how unusual this window is for this owner. A reason to check, "
                           "not proof."),
    "cutoff": ("Prototype cutoff", "The working line between levels. The study sets the final lines on validation "
                                   "data (Section 4.2.2)."),
}

_seen: set[str] = set()


def new_page() -> None:
    """Call once per page run, so each page shows each tooltip the first time the term appears on it."""
    _seen.clear()


def term(key: str, label: str | None = None) -> str:
    """HTML for a term: with a "?" tooltip on its first appearance on this page, plain text afterwards."""
    name, definition = TERMS[key]
    text = html.escape(label or name)
    if key in _seen:
        return text
    _seen.add(key)
    d = html.escape(definition, quote=True)
    return (f'<span class="bg-term" tabindex="0" title="{d}" aria-label="{text}: {d}">{text}'
            f'<sup class="bg-q" aria-hidden="true">?</sup></span>')


def definition(key: str) -> str:
    return TERMS[key][1]


def sec(ref: str) -> str:
    """Small grey manuscript reference, e.g. sec("Table 4.3")."""
    return f'<span class="bg-sec">{html.escape(ref)}</span>'


def plot_sec(ref: str) -> str:
    """Manuscript reference for a Plotly title (Plotly accepts a small subset of HTML)."""
    return f'  <span style="font-size:13px;color:#7A8597">{html.escape(ref)}</span>'
