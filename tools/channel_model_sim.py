#!/usr/bin/env python3
"""Synthetic Gilbert-Elliott burst-loss & jitter simulator using linkmetrics.

Produces reproducible CSV logs (clearly marked synthetic) compatible with
`scripts/analyze_results.py` and `tools/generate_report.py` so the analysis
pipeline can be exercised and tested on any OS without SITL or root/netem.
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkmetrics import JitterEstimator, LossCounter, Summary  # noqa: E402

PROFILES = {
    "ideal":    dict(delay_ms=1.0,  jitter_ms=0.2,  loss=0.00, ge=None),
    "wifi":     dict(delay_ms=8.0,  jitter_ms=3.0,  loss=0.005, ge=None),
    "degraded": dict(delay_ms=40.0, jitter_ms=12.0, loss=0.02, ge=None),
    "bad":      dict(delay_ms=90.0, jitter_ms=25.0, loss=0.08, ge=None),
    "burst":    dict(delay_ms=30.0, jitter_ms=10.0, loss=0.00, ge=(0.03, 0.25, 0.85)),
    "outage":   dict(delay_ms=25.0, jitter_ms=5.0,  loss=0.00, ge=(0.02, 0.08, 1.00)),
}


def simulate_profile(name: str, count: int = 600, rate_hz: float = 20.0,
                     qos: str = "best_effort_d1", seed: int = 7) -> dict:
    """Run one synthetic link profile and return per-second rows + final stats."""
    cfg = PROFILES[name]
    rng = random.Random(seed)
    lc = LossCounter(bits=16)
    je = JitterEstimator()
    dt = 1.0 / rate_hz
    ge = cfg["ge"]
    in_bad = False

    win_rtt: list[float] = []
    rows: list[dict] = []
    late = 0
    sent = 0

    for seq in range(count):
        sent += 1
        t_send = seq * dt
        dropped = False
        if ge is not None:
            p_gb, p_bg, loss_bad = ge
            in_bad = (rng.random() >= p_bg) if in_bad else (rng.random() < p_gb)
            if in_bad and rng.random() < loss_bad:
                dropped = True
        if not dropped and rng.random() < cfg["loss"]:
            dropped = True

        # RELIABLE QoS models one simple retransmission attempt before giving up
        if dropped and qos.startswith("reliable"):
            if rng.random() < 0.75:
                dropped = False
                rtt_ms = 2.0 * max(0.5, cfg["delay_ms"] + rng.uniform(-cfg["jitter_ms"], cfg["jitter_ms"])) + 15.0
                late += 1
            else:
                rtt_ms = 0.0
        else:
            rtt_ms = 2.0 * max(0.5, cfg["delay_ms"] + rng.uniform(-cfg["jitter_ms"], cfg["jitter_ms"]))

        if not dropped:
            lc.update(seq)
            t_recv = t_send + rtt_ms / 2000.0
            je.update(t_send, t_recv)
            win_rtt.append(rtt_ms)

        if (seq + 1) % int(max(1, rate_hz)) == 0 or seq == count - 1:
            s = Summary.of(win_rtt)
            rows.append({
                "t_s": round(t_send + dt, 2),
                "sent": sent,
                "lost": sent - lc.received,
                "loss_pct": round(100.0 * (sent - lc.received) / max(1, sent), 2),
                "late": late,
                "rtt_p50_ms": round(s.p50, 2) if win_rtt else "",
                "rtt_p95_ms": round(s.p95, 2) if win_rtt else "",
                "rtt_max_ms": round(s.max, 2) if win_rtt else "",
                "jitter_ms": round(je.jitter * 1000.0, 2),
            })
            win_rtt = []

    return {"profile": name, "qos": qos, "rows": rows, "sent": sent,
            "received": lc.received, "lost": sent - lc.received, "late": late}


def write_csv(res: dict, out_dir: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{res['profile']}__{res['qos']}__20hz_64b.csv")
    fields = ["t_s", "sent", "lost", "loss_pct", "late",
              "rtt_p50_ms", "rtt_p95_ms", "rtt_max_ms", "jitter_ms"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(res["rows"])
    return path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="sim_results")
    ap.add_argument("--count", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)

    for idx, prof in enumerate(PROFILES):
        for qos in ("best_effort_d1", "reliable_d10"):
            res = simulate_profile(prof, count=args.count, qos=qos, seed=args.seed + idx)
            p = write_csv(res, args.out)
            last = res["rows"][-1]
            print(f"[SYNTHETIC] {prof:<9} {qos:<15} loss={last['loss_pct']:>5.2f}% "
                  f"rtt_p95={last['rtt_p95_ms']} ms -> {p}")


if __name__ == "__main__":
    main()
