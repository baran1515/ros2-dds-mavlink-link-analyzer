#!/usr/bin/env python3
"""Compare two CSV result directories (baseline vs tuned) as a Markdown delta table."""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_report import load_runs  # noqa: E402


def compare_dirs(base_dir: str, tuned_dir: str) -> list[dict]:
    base_map = {(r["profile"], r["qos"]): r for r in load_runs(base_dir)}
    tuned_map = {(r["profile"], r["qos"]): r for r in load_runs(tuned_dir)}
    out = []
    for key in sorted(set(base_map) & set(tuned_map)):
        b, t = base_map[key], tuned_map[key]
        out.append({
            "profile": key[0],
            "qos": key[1],
            "base_loss": b["loss_pct"],
            "tuned_loss": t["loss_pct"],
            "loss_delta": t["loss_pct"] - b["loss_pct"],
            "base_rtt95": b["rtt_p95"],
            "tuned_rtt95": t["rtt_p95"],
            "rtt95_delta": t["rtt_p95"] - b["rtt_p95"],
        })
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("baseline_dir")
    ap.add_argument("tuned_dir")
    args = ap.parse_args(argv)
    rows = compare_dirs(args.baseline_dir, args.tuned_dir)
    if not rows:
        raise SystemExit("no matching profile/qos runs between directories")
    print("| Profil | QoS | Kayip (Baz -> Yeni) | dKayip | RTT p95 (Baz -> Yeni) | dRTT |")
    print("|---|---|---:|---:|---:|---:|")
    for r in rows:
        print(f"| `{r['profile']}` | `{r['qos']}` | {r['base_loss']:.2f}% -> {r['tuned_loss']:.2f}% | "
              f"{r['loss_delta']:+.2f}% | {r['base_rtt95']:.1f} -> {r['tuned_rtt95']:.1f} ms | {r['rtt95_delta']:+.1f} ms |")


if __name__ == "__main__":
    main()
