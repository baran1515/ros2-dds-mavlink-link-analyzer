#!/usr/bin/env python3
"""Data-driven DDS QoS advisor reading experiment or synthetic CSV logs."""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_report import load_runs  # noqa: E402


def advise(run: dict) -> dict:
    """Recommend DDS QoS settings based on observed loss, RTT p95, and jitter."""
    loss = run["loss_pct"]
    rtt95 = run["rtt_p95"]
    jit = run["jitter_ms"]

    if loss >= 5.0 or rtt95 >= 220.0:
        reliability = "BEST_EFFORT"
        depth = 1
        reason = "Yüksek kayıp/gecikme altında RELIABLE yeniden iletim kuyruğu tıkayıp eski telemetriyi yığar."
        rate_note = "Telemetri hızını düşürmeyi ve kritik komutları ayrı RELIABLE konuda ayırmayı değerlendir."
    elif loss >= 1.5 or jit >= 25.0:
        reliability = "BEST_EFFORT (telemetri) / RELIABLE (komut)"
        depth = 5
        reason = "Orta düzey kayıp/jitter var; durum akışında tazelik, komut akışında güvenilirlik önceliklenmeli."
        rate_note = "Akış hızını koru, deadline izlemeyi aç."
    else:
        reliability = "RELIABLE"
        depth = 10
        reason = "Düşük kayıp ve kararlı gecikme; RELIABLE profil gereksiz kafa-tıkanıklığı yaratmaz."
        rate_note = "Mevcut yayın hızı sürdürülebilir."

    deadline_ms = max(50, int(round(max(rtt95, 20.0) * 2.5 / 10.0) * 10))
    return {
        "profile": run["profile"],
        "qos_tested": run["qos"],
        "recommended": reliability,
        "depth": depth,
        "deadline_ms": deadline_ms,
        "reason": reason,
        "rate_note": rate_note,
    }


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results_dir", nargs="?", default="results")
    args = ap.parse_args(argv)
    runs = load_runs(args.results_dir)
    if not runs:
        raise SystemExit(f"no CSV files in {args.results_dir}")
    print("| Profil | Test QoS | Kayıp | RTT p95 | Önerilen QoS | Depth | Deadline |")
    print("|---|---|---:|---:|---|---:|---:|")
    for r in runs:
        a = advise(r)
        print(f"| `{r['profile']}` | `{r['qos']}` | {r['loss_pct']:.2f}% | {r['rtt_p95']:.1f} ms | "
              f"**{a['recommended']}** | {a['depth']} | {a['deadline_ms']} ms |")


if __name__ == "__main__":
    main()
