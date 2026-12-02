"""B8: startup check panel (sidebar, folded) and the one-click sample fallback."""
from __future__ import annotations

import json
import platform
import time
from pathlib import Path

import streamlit as st

from core.config import SAMPLE_DIR
from ui.components import md
from ui.state import load_user, ss

ROOT = Path(__file__).resolve().parent.parent


def _last_tests() -> tuple[bool | None, str]:
    cache = ROOT / ".pytest_cache" / "v" / "cache"
    ids = cache / "nodeids"
    if not ids.exists():
        return None, "no test run found (run: .venv\\Scripts\\python -m pytest)"
    failed = cache / "lastfailed"
    when = time.strftime("%b %d %H:%M", time.localtime(ids.stat().st_mtime))
    try:
        bad = json.loads(failed.read_text(encoding="utf-8")) if failed.exists() else {}
    except (OSError, json.JSONDecodeError):
        bad = {}
    return (not bad), (f"passed ({when})" if not bad else f"{len(bad)} failing ({when})")


def checks() -> list[tuple[str, bool | None, str]]:
    py = platform.python_version()
    headless = bool(st.get_option("server.headless"))
    stats = bool(st.get_option("browser.gatherUsageStats"))
    sample = (SAMPLE_DIR / "user_a").exists() and (SAMPLE_DIR / "user_b").exists()
    tests_ok, tests_txt = _last_tests()
    return [
        ("Python", py.startswith("3.11"), py),
        ("Offline", headless and not stats, "headless, usage stats off, no network calls"
         if headless and not stats else "check .streamlit/config.toml"),
        ("Sample data", sample, "found" if sample else "missing: run data/sample/generate_sample.py"),
        ("Last test run", tests_ok, tests_txt),
    ]


def panel() -> None:
    rows = checks()
    ready = all(ok is not False for _, ok, _ in rows) and rows[3][1] is not None
    with st.expander("Startup check", expanded=False):
        for name, ok, txt in rows:
            mark = "✓" if ok else ("–" if ok is None else "✗")
            st.markdown(f"{mark} **{name}:** {txt}")
        if ready:
            md('<p class="bg-ready">Ready for the demo.</p>')


def use_sample() -> None:
    """Load the synthetic sample as users A and B (one click from any page)."""
    load_user("A", str(SAMPLE_DIR / "user_a"), "Ana Synthetica", True)
    load_user("B", str(SAMPLE_DIR / "user_b"), "Ben Synthetico", True)


def sample_button(key: str, label: str = "Use the sample instead") -> None:
    st.button(label, key=key, on_click=use_sample,
              help="Loads the synthetic sample (for testing only) as users A and B.")
