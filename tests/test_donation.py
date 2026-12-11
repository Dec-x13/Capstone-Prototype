"""A3: donation mode on the SYNTHETIC donor chat only."""
import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.config import SAMPLE_DIR
from core.donation import (ALLOWED_KEYS, CONFIRMATIONS, build_donation, chat_messages, donor_chats, redact,
                           second_check, verify_donation)

DONOR_DIR = SAMPLE_DIR / "donor"
DONOR = "Dina Donado"
FRIEND = "Felix Kaibigan"
APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(scope="module")
def chat():
    chats = donor_chats(DONOR_DIR, DONOR)
    one = next(c for c in chats if c.kind == "one-to-one")
    parts, msgs = chat_messages(DONOR_DIR, DONOR, one.thread_id)
    return chats, parts, msgs


def theirs_after_day1(msgs):
    t0 = msgs[0].ts_ms
    return [m.index for m in msgs if not m.from_donor and 2 * 86_400_000 < m.ts_ms - t0 < 4 * 86_400_000]


def test_chat_labels_show_initials_not_names(chat):
    chats, _, _ = chat
    assert len(chats) == 2
    for c in chats:
        assert FRIEND not in c.label and "Felix" not in c.label and "F. K." in c.label or "M. H." in c.label


def test_donors_own_replies_cannot_be_selected(chat):
    _, parts, msgs = chat
    own = [m.index for m in msgs if m.from_donor]
    with pytest.raises(ValueError, match="own replies"):
        build_donation(msgs, own[:1], "owner_told_me", parts, owner_permission=True)


def test_nothing_saved_without_confirmation(chat):
    _, parts, msgs = chat
    with pytest.raises(ValueError, match="confirmed"):
        build_donation(msgs, theirs_after_day1(msgs), None, parts, owner_permission=True)


def test_donation_is_redacted_dateless_and_has_only_allowed_fields(chat):
    _, parts, msgs = chat
    doc = build_donation(msgs, theirs_after_day1(msgs), "owner_recovered_account", parts, marked_places=["Naga"],
                         owner_permission=True)
    assert set(doc) <= ALLOWED_KEYS and doc["confirmation"] in CONFIRMATIONS
    blob = json.dumps(doc, ensure_ascii=False)
    for secret in ("Dina", "Felix", "Kaibigan", "Donado", "09171234567", "bit.ly", "2026", "Barkada"):
        assert secret not in blob, secret
    assert "[PHONE]" in blob and "[URL]" in blob
    gaps = [m["gap_s"] for m in doc["messages"]]
    assert gaps[0] is None and gaps[1:] == [40, 55, 205]  # 0:40, 1:35 and 5:00 after the first message
    assert not verify_donation(doc)


def test_second_check_hides_more_and_marks_checked(chat):
    _, parts, msgs = chat
    doc = build_donation(msgs, theirs_after_day1(msgs), "owner_told_me", parts, owner_permission=True)
    checked = second_check(doc, ["GCash"], "ok")
    assert checked["checked"] is True
    assert "GCash" not in json.dumps(checked) and "[REDACTED]" in json.dumps(checked)
    assert not verify_donation(checked)


def test_verify_catches_leftovers():
    bad = {"format": "behaviorguard-donation-1", "confirmation": "owner_told_me", "thread": "x",
           "messages": [{"text": "call 09171234567", "gap_s": None, "ts": 1}]}
    problems = " ".join(verify_donation(bad))
    assert "not allowed" in problems and "number" in problems


def test_redact_names_places_numbers():
    out = redact("Si Felix nasa Naga, 09171234567, https://x.co", names=["Felix"], places=["Naga"])
    assert out == "Si [NAME] nasa [PLACE], [PHONE], [URL]"


def test_cli_verify_prints_no_text(tmp_path, chat, capsys):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "extract"))
    import donate
    _, parts, msgs = chat
    doc = build_donation(msgs, theirs_after_day1(msgs), "owner_told_me", parts, owner_permission=True)
    f = tmp_path / "d.json"
    f.write_text(json.dumps(doc), encoding="utf-8")
    assert donate.main(["verify", str(f)]) == 0
    out = capsys.readouterr().out
    assert "messages: 4" in out and "GCash" not in out and "Emergency" not in out
    assert donate.main(["check", str(f), "--hide", "GCash", "--out", str(tmp_path / "c.json")]) == 0
    assert json.loads((tmp_path / "c.json").read_text(encoding="utf-8"))["checked"] is True


def test_donate_page_in_app():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.toggle(key="donate_mode").set_value(True)
    at.run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Choose the messages" in page
    labels = at.selectbox(key="d_chat").options
    assert all("Felix" not in o for o in labels)
    at.selectbox(key="d_chat").set_value(next(o for o in labels if "one-to-one" in o))
    at.run()
    assert not at.exception
    assert any("Choose how the takeover was confirmed" in w.value for w in at.warning) or \
        "Tick at least one message" in " ".join(m.value for m in at.markdown)


def test_nothing_saved_without_owner_permission(chat):
    """Dec 15 B2: the owner's permission must be ticked; the file records only that it was ticked."""
    _, parts, msgs = chat
    with pytest.raises(ValueError, match="permission"):
        build_donation(msgs, theirs_after_day1(msgs), "owner_told_me", parts)
    doc = build_donation(msgs, theirs_after_day1(msgs), "owner_told_me", parts, owner_permission=True)
    assert doc["owner_permission"] is True
    unticked = {k: v for k, v in doc.items() if k != "owner_permission"}
    assert any("permission" in p for p in verify_donation(unticked))


def test_donate_page_says_when_donations_are_used():
    from core.donation import USE_NOTE
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.toggle(key="donate_mode").set_value(True)
    at.run()
    assert not at.exception
    assert USE_NOTE in " ".join(m.value for m in at.markdown)
    assert "save" not in " ".join(b.label.lower() for b in at.get("download_button"))  # nothing to save yet
