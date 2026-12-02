"""The natural-variation check runs on the synthetic sample and prints numbers only."""
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import natural_variation as nv  # noqa: E402

from conftest import OWNER_A, USER_A  # noqa: E402
from core.export_reader import load_owner_messages  # noqa: E402


def test_check_returns_shares(prep_a):
    row = nv.check(prep_a, 100, 5, samples=10)
    assert row["windows"] == 10
    for key, v in row.items():
        if key != "windows":
            assert 0.0 <= v <= 1.0


def test_cli_prints_no_text():
    buf = io.StringIO()
    with redirect_stdout(buf):
        nv.main([str(USER_A), "--owner", "auto", "--n", "100", "--k", "5", "--samples", "5"])
    out = buf.getvalue()
    texts = load_owner_messages(USER_A, OWNER_A).df["text"]
    assert not any(t in out for t in texts if len(t) > 8)
    assert OWNER_A not in out
