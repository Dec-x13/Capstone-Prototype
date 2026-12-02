"""Word-review helpers: unknown-word counting and appending to word lists (on a temporary copy)."""
import shutil
from pathlib import Path

import pytest

from core.config import WORDLIST_DIR
from core.language_tagger import add_words, load_lexicon, tag_token, unknown_word_counts


@pytest.fixture
def wl(tmp_path):
    d = tmp_path / "wordlists"
    shutil.copytree(WORDLIST_DIR, d)
    yield str(d)
    load_lexicon.cache_clear()


def test_unknown_words_counted_letters_only(wl):
    texts = ["blorppp ka man", "blorp talaga 09171234567", "zzqx zzqx zzqx", "HAHAHA hahaha", "abc123 abc123 abc123"]
    counts = dict(unknown_word_counts(texts, min_count=2, wordlist_dir=wl))
    assert counts["blorp"] == 2          # stretched form counted under its short form
    assert counts["zzqx"] == 3
    assert "talaga" not in counts        # already in the Tagalog list
    assert not any(ch.isdigit() for w in counts for ch in w)
    assert not any(w.startswith("haha") for w in counts)


def test_add_words_appends_once_and_retags(wl):
    assert tag_token("blorp", wl) == "other"
    assert add_words("tagalog", ["blorp", "Blorp", "abc1"], wl) == 1
    assert tag_token("blorp", wl) == "tagalog"
    assert add_words("tagalog", ["blorp"], wl) == 0
    assert add_words("bikol", ["blorp"], wl) == 1
    assert tag_token("blorp", wl) == "ambiguous"
    text = (Path(wl) / "tagalog.txt").read_text(encoding="utf-8")
    assert text.count("\nblorp\n") == 1 and "abc1" not in text


def test_add_words_rejects_unknown_language(wl):
    with pytest.raises(ValueError):
        add_words("ilocano", ["x"], wl)


def test_possible_names_are_flagged_and_participant_names_excluded(wl):
    from core.language_tagger import unknown_word_table
    texts = ["kumusta si Blorpina ngayon", "nakita ko si Blorpina kanina", "sabi ni Blorpina zzqx",
             "zzqx zzqx", "Zzqx pala"]  # capital at message start does not count as a name sign
    rows = {r["word"]: r for r in unknown_word_table(texts, min_count=2, wordlist_dir=wl)}
    assert rows["blorpina"]["possible_name"] is True
    assert rows["zzqx"]["possible_name"] is False
    rows2 = {r["word"] for r in unknown_word_table(texts, min_count=2, wordlist_dir=wl,
                                                   exclude=lambda w: w == "blorpina")}
    assert "blorpina" not in rows2


def test_loader_keeps_only_hashed_name_parts():
    from conftest import OWNER_B, USER_B
    from core.export_reader import load_owner_messages, name_hash
    res = load_owner_messages(USER_B, OWNER_B)
    first = OWNER_B.split()[0].lower()
    assert name_hash(first) in res.name_hashes
    assert not any(first in h for h in res.name_hashes)  # hashes, not names
