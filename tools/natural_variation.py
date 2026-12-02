"""Internal check: how often the owner's OWN ordinary windows are flagged or "changed" (natural variation).

    python tools/natural_variation.py <export> --owner auto [--n 100] [--k 5] [--samples 200]

For each N and k it evaluates a sample of the owner's own windows (each against the N messages before it) and prints
the share that came out Medium or High, High, agreement >= 2, and the share in which each behavior group changed.
Numbers only: no message text, names or recipient codes are printed. This is a sanity check of the prototype
cutoffs, not a result for the paper.
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import cfg  # noqa: E402
from core.export_reader import load_owner_messages, suggest_owner  # noqa: E402
from core.features import GROUPS, prepare_messages  # noqa: E402
from core.pipeline import evaluate  # noqa: E402
from core.windows import valid_window_starts  # noqa: E402


def check(prep, n: int, k: int, samples: int, seed: int = 1) -> dict:
    starts = list(valid_window_starts(len(prep), k, n))
    if not starts:
        return {"windows": 0}
    random.seed(seed)
    picked = sorted(random.sample(starts, min(samples, len(starts))))
    levels, groups, agree2 = Counter(), Counter(), 0
    for s in picked:
        r = evaluate(prep, s, k, n)
        levels[r.level] += 1
        groups.update(r.deviation.groups_changed)
        agree2 += r.deviation.agreement >= 2
    m = len(picked)
    return {"windows": m, "medium_or_high": (levels["Medium"] + levels["High"]) / m, "high": levels["High"] / m,
            "agreement_2plus": agree2 / m, **{f"changed_{g}": groups[g] / m for g in GROUPS}}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export")
    ap.add_argument("--owner", default="auto", help='owner display name, or "auto" for the most frequent sender')
    ap.add_argument("--n", type=int, nargs="*", help="baseline sizes (default: all config options)")
    ap.add_argument("--k", type=int, nargs="*", help="window sizes (default: all config options)")
    ap.add_argument("--samples", type=int, default=200, help="windows checked per (N, k)")
    args = ap.parse_args(argv)

    owner = suggest_owner(args.export) if args.owner == "auto" else args.owner
    t0 = time.perf_counter()
    res = load_owner_messages(args.export, owner)
    prep = prepare_messages(res.df)
    del res
    print(f"owner messages: {len(prep)} (loaded in {time.perf_counter() - t0:.0f} s)")
    ns = args.n or cfg("windows", "n_options")
    ks = args.k or cfg("windows", "k_options")
    cols = ["windows", "medium_or_high", "high", "agreement_2plus"] + [f"changed_{g}" for g in GROUPS]
    print("N\tk\t" + "\t".join(cols))
    for n in ns:
        for k in ks:
            t = time.perf_counter()
            row = check(prep, n, k, args.samples)
            vals = [str(row.get("windows", 0))] + [f"{row[c]:.3f}" if c in row else "-" for c in cols[1:]]
            print(f"{n}\t{k}\t" + "\t".join(vals) + f"\t({time.perf_counter() - t:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
