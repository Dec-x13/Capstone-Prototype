"""A8: only allowed fields reach the dataframe, the prepared features and every output file; distinctive names
never appear on screen. Synthetic, structure-only fixtures."""
import json
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.donation import ALLOWED_KEYS, MESSAGE_KEYS
from core.export_reader import load_owner_messages
from core.features import prepare_messages

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "extract"))
import extract_features  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")
OWNER = "Owen Fixture"
CONTACTS = ["Zebulon Quixotewright", "Philomena Vasquezbright", "Ignatius Throckmorley"]
IP = "203.0.113.77"
SHARE_LINK = "https://example.org/private-share-xyz"
PHOTO_URI = "your_facebook_activity/messages/inbox/x/photos/secret_photo_123.jpg"
SECRETS = [IP, SHARE_LINK, PHOTO_URI, "secret_photo_123"] + CONTACTS + [w for c in CONTACTS for w in c.split()]

DF_COLUMNS = ["ts", "recipient_code", "thread_type", "text"]
EXTRACT_TOP = {"schema", "created_utc", "layouts", "counts", "hashing", "messages", "windows", "k", "baseline_n",
               "owner_salt_note", "note"}


def _write_export(root: Path, n_per_thread: int = 70) -> Path:
    inbox = root / "your_facebook_activity" / "messages" / "inbox"
    t0 = 1_780_000_000_000
    words = ["oo", "sige", "tara", "kain", "na", "ba", "ikaw", "ako", "dai", "maray", "haha", "ok", "ingat", "salamat"]
    for ci, contact in enumerate(CONTACTS):
        folder = inbox / f"thread_{ci}"
        folder.mkdir(parents=True)
        msgs = []
        for i in range(n_per_thread):
            ts = t0 + (ci * n_per_thread + i) * 47_000 + (i % 7) * 3_600_000
            text = " ".join(words[(i + j + ci) % len(words)] for j in range(1 + i % 5))
            m = {"sender_name": OWNER if i % 3 else contact, "timestamp_ms": ts, "content": text,
                 "ip": IP, "is_geoblocked_for_viewer": False,
                 "reactions": [{"reaction": "ð\u009f\u0098\u0082", "actor": contact}]}
            if i % 11 == 0:
                m["share"] = {"link": SHARE_LINK, "share_text": "look"}
            if i % 13 == 0:
                m["photos"] = [{"uri": PHOTO_URI, "creation_timestamp": ts // 1000}]
            msgs.append(m)
        doc = {"participants": [{"name": contact}, {"name": OWNER}], "messages": msgs[::-1], "title": contact,
               "is_still_participant": True, "thread_path": f"inbox/thread_{ci}", "magic_words": []}
        (folder / "message_1.json").write_text(json.dumps(doc), encoding="utf-8")
    return root


@pytest.fixture(scope="module")
def export(tmp_path_factory):
    return _write_export(tmp_path_factory.mktemp("fixture_export"))


def _no_secrets(blob: str, where: str):
    for s in SECRETS:
        assert s not in blob, f"{s!r} leaked into {where}"


def test_dataframe_has_only_allowed_columns_and_no_extra_fields(export):
    res = load_owner_messages(export, OWNER)
    assert list(res.df.columns) == DF_COLUMNS
    assert len(res.df) > 100
    _no_secrets(res.df.to_json(date_format="iso"), "the dataframe")
    prep = prepare_messages(res.df)
    assert "text" not in prep.table.columns
    _no_secrets(prep.table.to_json(date_format="iso"), "the prepared features")
    _no_secrets(repr(res.summary()), "the load summary")


def test_extractor_output_has_only_allowed_fields(export, tmp_path):
    out = extract_features.extract(str(export), OWNER, k=5, n=50)
    assert set(out) <= EXTRACT_TOP, set(out) - EXTRACT_TOP
    for m in out["messages"]:
        assert set(m) == {"ts", "recipient", "thread_type"}
    for w in out["windows"]:
        assert set(w) <= {"first_message", "k", "baseline_n", "features", "hashed_word_counts",
                          "hashed_char_ngram_counts"}
    _no_secrets(json.dumps(out, ensure_ascii=False), "the extractor output")


def test_donation_whitelist_is_tight():
    assert ALLOWED_KEYS == {"format", "confirmation", "owner_permission", "messages", "n_messages", "redactions",
                            "checked", "second_check"}
    assert MESSAGE_KEYS == {"text", "gap_s"}


def test_distinctive_names_never_appear_on_screen(export):
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    at.session_state["nav_w"] = "Load data"
    at.run()
    at.radio(key="A_src").set_value("Export folder on this computer")
    at.run()
    at.text_input(key="A_path").set_value(str(export))
    at.run()
    next(b for b in at.button if b.key == "A_load").click()
    at.run()
    assert not at.exception and "A_prep" in at.session_state

    def rendered():
        parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [e.value for e in at.error]
        parts += [str(t.value) for t in at.text] + [h.value for h in at.subheader] + [s.value for s in at.success]
        parts += [w.value for w in at.warning] + [i.value for i in at.info]
        parts += [e.label for e in at.expander] + [str(d.value) for d in at.dataframe]
        return " ".join(str(p) for p in parts)

    from ui.components import PAGES
    for page in PAGES:
        at.session_state["nav_w"] = page
        at.run()
        assert not at.exception, page
        _no_secrets(rendered(), f"the {page} page")
