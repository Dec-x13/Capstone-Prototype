"""Donation mode (manuscript Section 4.3.2, Revised4): a donor shares messages they RECEIVED from a friend's account
while the account owner said someone else was using it. Same offline program; nothing leaves the computer unless the
donor saves the file and hands it over.

Steps (enforced here, shown by the Donate page):
  1. Choose messages: one chat; only messages sent by the other account can be selected (never the donor's replies).
  2. Confirm the takeover: owner_told_me, owner_posted_warning or owner_recovered_account. No method -> no file.
  3. Redact: thread participants' names and donor-marked names -> [NAME]; donor-marked places -> [PLACE];
     phone, e-wallet and account numbers -> [PHONE] / [NUMBER]; links -> [URL]; emails -> [EMAIL].
  4. Remove dates: only the gaps between the selected messages, in seconds, are kept.
  5. Review and save: text-only JSON with the redacted messages, the gaps and the confirmation method.
     No thread name, donor name, owner name or timestamps.

A researcher then opens the file for a SECOND CHECK (second_check), can redact more, and marks it checked.

Donated messages are used only if the ethics committee approves a waiver and the account owner gives permission
(Revised5). The donor must tick that the owner gave permission; the file records only that it was ticked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .anonymize import mask
from .export_reader import iter_threads, resolve_root

FORMAT = "behaviorguard-donation-1"
USE_NOTE = ("Donated messages are used only if the ethics committee approves a waiver and the account owner gives "
            "permission.")
PERMISSION_LABEL = "The account owner gave permission for this donation."
CONFIRMATIONS = {
    "owner_told_me": "The account owner told me it was not them",
    "owner_posted_warning": "The account owner posted a warning that their account was used by someone else",
    "owner_recovered_account": "The account owner said they recovered their account",
}
ALLOWED_KEYS = {"format", "confirmation", "owner_permission", "messages", "n_messages", "redactions", "checked",
                "second_check"}
MESSAGE_KEYS = {"text", "gap_s"}
_CAP_WORD = re.compile(r"\b[A-ZÑ][a-zñ]{2,}\b")


@dataclass
class ChatInfo:
    thread_id: str          # internal only, never saved
    label: str              # what the donor sees: kind, size, dates and initials only
    kind: str
    n_from_others: int


@dataclass
class ChatMessage:
    index: int
    from_donor: bool
    sender_key: int         # 0 = donor, 1.. = other participants (no names)
    ts_ms: int
    text: str               # memory only


def _initials(name: str) -> str:
    return " ".join(w[0] + "." for w in name.split() if w[:1].isalpha())


def donor_chats(root, donor: str) -> list[ChatInfo]:
    """Chats that contain text from someone other than the donor. Labels show initials, never full names."""
    out = []
    for _, t in iter_threads(resolve_root(root)):
        texts = [m for m in t.messages if m.is_text]
        others = [m for m in texts if m.sender != donor]
        if others:
            kind = "group" if t.is_group else "one-to-one"
            who = ", ".join(_initials(p) for p in t.participants if p != donor)[:24]
            first = min(m.timestamp_ms for m in texts)
            last = max(m.timestamp_ms for m in texts)
            import datetime as _dt
            f = _dt.datetime.fromtimestamp(first / 1000).strftime("%b %Y")
            l_ = _dt.datetime.fromtimestamp(last / 1000).strftime("%b %Y")
            out.append(ChatInfo(t.thread_id, f"{kind} · {who} · {len(others)} messages from them · {f} to {l_}",
                                kind, len(others)))
        t.messages.clear()
    return sorted(out, key=lambda c: -c.n_from_others)


def chat_messages(root, donor: str, thread_id: str) -> tuple[list[str], list[ChatMessage]]:
    """(participant names, text messages oldest first) of one chat. Memory only."""
    for _, t in iter_threads(resolve_root(root)):
        if t.thread_id != thread_id:
            t.messages.clear()
            continue
        others = [p for p in t.participants if p != donor]
        key = {p: i + 1 for i, p in enumerate(others)}
        msgs = sorted((m for m in t.messages if m.is_text), key=lambda m: m.timestamp_ms)
        return list(t.participants), [ChatMessage(i, m.sender == donor, 0 if m.sender == donor else key.get(m.sender, 9),
                                                  m.timestamp_ms, m.content) for i, m in enumerate(msgs)]
    raise LookupError("chat not found")


def capitalized_words(texts) -> list[str]:
    """Capitalized words the donor may want to mark as names or places (not at the start of a message)."""
    seen: dict[str, int] = {}
    for t in texts:
        for m in _CAP_WORD.finditer(t):
            if m.start() > 0:
                seen[m.group(0)] = seen.get(m.group(0), 0) + 1
    return sorted(seen, key=lambda w: (-seen[w], w))


def _word_pattern(words) -> re.Pattern | None:
    words = sorted({w for w in words if w and len(w) > 1}, key=len, reverse=True)
    if not words:
        return None
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)


def redact(text: str, names=(), places=(), extra=()) -> str:
    """Names -> [NAME], places -> [PLACE], extra words -> [REDACTED], then numbers, links and emails (anonymize.mask).
    E-wallet numbers are phone numbers in the Philippines and become [PHONE]; account numbers become [NUMBER]."""
    for words, tag in ((extra, "[REDACTED]"), (names, "[NAME]"), (places, "[PLACE]")):
        pat = _word_pattern(words)
        if pat:
            text = pat.sub(tag, text)
    return mask(text)


def name_parts(participants) -> list[str]:
    parts = []
    for p in participants:
        parts += [w for w in re.findall(r"[^\W\d_]+", p) if len(w) > 1]
    return parts


def build_donation(messages: list[ChatMessage], selected: list[int], confirmation: str | None,
                   participants, marked_names=(), marked_places=(), owner_permission: bool = False) -> dict:
    """The donation document. Raises ValueError if no method is chosen, the owner's permission is not ticked,
    nothing is selected, or a donor's own message is selected."""
    if confirmation not in CONFIRMATIONS:
        raise ValueError("Choose how the takeover was confirmed. Nothing is saved without it.")
    if owner_permission is not True:
        raise ValueError("Tick that the account owner gave permission. Nothing is saved without it.")
    chosen = [m for m in messages if m.index in set(selected)]
    if not chosen:
        raise ValueError("Select at least one message.")
    if any(m.from_donor for m in chosen):
        raise ValueError("Your own replies cannot be donated.")
    chosen.sort(key=lambda m: m.ts_ms)
    names = name_parts(participants) + list(marked_names)
    out, prev = [], None
    for m in chosen:
        gap = None if prev is None else int(round((m.ts_ms - prev) / 1000))
        out.append({"text": redact(m.text, names, marked_places), "gap_s": gap})
        prev = m.ts_ms
    return {"format": FORMAT, "confirmation": confirmation, "owner_permission": True,  # only that it was ticked
            "n_messages": len(out), "messages": out,
            "redactions": {"names": len(set(names)), "places": len(set(marked_places))},
            "checked": False}


def verify_donation(doc: dict) -> list[str]:
    """Problems that block sharing. Empty list = the file has only allowed fields and no obvious identifiers left."""
    problems = []
    if doc.get("format") != FORMAT:
        problems.append("unknown file format")
    extra = set(doc) - ALLOWED_KEYS
    if extra:
        problems.append(f"fields that are not allowed: {sorted(extra)}")
    if doc.get("confirmation") not in CONFIRMATIONS:
        problems.append("missing or unknown confirmation method")
    if doc.get("owner_permission") is not True:
        problems.append("the account owner's permission is not recorded")
    msgs = doc.get("messages") or []
    if not msgs:
        problems.append("no messages")
    for i, m in enumerate(msgs):
        if set(m) - MESSAGE_KEYS:
            problems.append(f"message {i + 1}: fields that are not allowed")
        t = m.get("text", "")
        if mask(t) != t:
            problems.append(f"message {i + 1}: a number, link or email is still visible")
        if re.search(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", t):
            problems.append(f"message {i + 1}: looks like it contains a date")
    return problems


def second_check(doc: dict, extra_words=(), checker_note: str = "") -> dict:
    """Researcher's second check: redact more words and mark the file checked."""
    new = dict(doc)
    new["messages"] = [{"text": redact(m["text"], extra=extra_words), "gap_s": m.get("gap_s")} for m in doc["messages"]]
    new["checked"] = True
    new["second_check"] = {"extra_redactions": len(set(w for w in extra_words if w)), "note": checker_note[:200]}
    return new


def load_donation(path: str | Path) -> dict:
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))
