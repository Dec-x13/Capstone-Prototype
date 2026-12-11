"""Donation files (manuscript Section 4.3.2), offline.

Donated messages are used only if the ethics committee approves a waiver and the account owner gives permission.

Donors choose and redact their messages in the app (run_demo.bat, sidebar: Donation tool), which saves donation.json.
This script is for the researcher's side:

    python extract/donate.py verify donation.json
        Prints counts and any problems (fields that are not allowed, visible numbers/links/emails, dates).
        Never prints message text.

    python extract/donate.py check donation.json --hide "Word1,Word2" --note "second check" --out donation_checked.json
        Hides more words, marks the file checked and writes a new file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.donation import CONFIRMATIONS, load_donation, second_check, verify_donation  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify", help="print counts and problems, no text")
    v.add_argument("file")
    c = sub.add_parser("check", help="hide more words and mark the file checked")
    c.add_argument("file")
    c.add_argument("--hide", default="", help="comma-separated words to hide")
    c.add_argument("--note", default="")
    c.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    doc = load_donation(args.file)
    if args.cmd == "verify":
        problems = verify_donation(doc)
        print(f"messages: {len(doc.get('messages', []))}")
        print(f"confirmation: {CONFIRMATIONS.get(doc.get('confirmation'), 'missing or unknown')}")
        print(f"checked: {bool(doc.get('checked'))}")
        print("problems: none" if not problems else "problems:\n  " + "\n  ".join(problems))
        return 0 if not problems else 1
    words = [w.strip() for w in args.hide.split(",") if w.strip()]
    new = second_check(doc, words, args.note)
    problems = verify_donation(new)
    if problems:
        print("not written; problems:\n  " + "\n  ".join(problems))
        return 1
    Path(args.out).write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"written: {args.out} ({len(new['messages'])} messages, checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
