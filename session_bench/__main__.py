"""CLI: python3 -m session_bench extract|finish|status …"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from session_bench.aggregate import aggregate
from session_bench.cards import render_pngs
from session_bench.extract import extract, write_run
from session_bench.history import delta, latest_two, load_history, snapshot
from session_bench.render import write_sheets
from session_bench.submit import write_submit
from session_bench.suggest import write_private_report
from session_bench.tokens import write_tokens


def _run_dir(args) -> Path:
    return Path(args.out).expanduser().resolve()


def cmd_extract(args) -> int:
    home = Path(args.home).expanduser() if args.home else Path.home()
    episodes, manifest = extract(home)
    n = write_run(_run_dir(args), episodes, manifest)
    print(json.dumps({**manifest, "batches": n, "out": str(_run_dir(args))}, indent=2))
    return 0


def cmd_finish(args) -> int:
    run = _run_dir(args)
    rankings = aggregate(run)
    reported = int(args.analysis_tokens) if args.analysis_tokens else None
    tokens = write_tokens(run, reported)
    prev = (load_history() or [None])[-1]
    dlt = delta({"overall": rankings.get("overall"), "n_scored": rankings.get("n_scored_product")}, prev)
    write_private_report(run, rankings, tokens, dlt)
    write_sheets(run, rankings, tokens, dlt)
    pngs = render_pngs(run)
    submit = write_submit(run, rankings, tokens, handle=args.handle)
    snap = snapshot(run, rankings, tokens)
    print(
        json.dumps(
            {
                "sheets": str(run / "sheets.html"),
                "private_report": str(run / "private-report.md"),
                "cards": [str(p) for p in pngs],
                "submit": str(submit),
                "tokens": tokens,
                "snapshot_ts": snap.get("ts"),
                "n_scored": rankings.get("n_scored_product"),
                "delta": dlt,
            },
            indent=2,
        )
    )
    return 0


def cmd_status(args) -> int:
    cur, prev = latest_two()
    print(json.dumps({"latest": cur, "previous": prev, "delta": delta(cur, prev)}, indent=2, default=str))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="session-bench")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="Parse local agent logs into episode digests")
    e.add_argument("-o", "--out", default="./run")
    e.add_argument("--home", default=None)
    e.set_defaults(func=cmd_extract)
    f = sub.add_parser("finish", help="Aggregate, render sheets+PNG, private report, snapshot")
    f.add_argument("-o", "--out", default="./run")
    f.add_argument("--handle", default=None, help="Optional @handle in submit.json")
    f.add_argument("--analysis-tokens", default=os.environ.get("SESSION_BENCH_ANALYSIS_TOKENS"))
    f.set_defaults(func=cmd_finish)
    s = sub.add_parser("status", help="Compare saved snapshots (are you improving?)")
    s.set_defaults(func=cmd_status)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
