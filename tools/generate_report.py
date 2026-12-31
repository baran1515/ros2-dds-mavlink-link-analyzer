#!/usr/bin/env python3
"""Generate a standalone dark-theme HTML report with inline SVG charts from results/*.csv."""
from __future__ import annotations

import argparse
import csv
import glob
import math
import os


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


def _mean(xs):
    xs = [x for x in xs if not math.isnan(x)]
    return sum(xs) / len(xs) if xs else 0.0


def load_runs(results_dir: str) -> list[dict]:
    runs = []
    for path in sorted(glob.glob(os.path.join(results_dir, "*.csv"))):
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            continue
        name = os.path.basename(path)[:-4]
        parts = (name.split("__") + ["", ""])[:3]
        steady = [r for r in rows if _f(r.get("t_s")) >= 5] or rows
        last = rows[-1]
        runs.append({
            "label": f"{parts[0]} / {parts[1]}",
            "profile": parts[0],
            "qos": parts[1],
            "sent": int(_f(last.get("sent", 0)) or 0),
            "loss_pct": _f(last.get("loss_pct", 0)) or 0.0,
            "rtt_p95": _mean([_f(r.get("rtt_p95_ms")) for r in steady]),
            "jitter_ms": _mean([_f(r.get("jitter_ms")) for r in steady]),
        })
    return runs


def _svg_bars(runs: list[dict], key: str, title: str, unit: str, color: str) -> str:
    w, row_h, pad_l, pad_r, top = 760, 28, 220, 70, 34
    h = top + max(1, len(runs)) * row_h + 16
    vmax = max([r[key] for r in runs] + [1.0])
    bar_max = w - pad_l - pad_r
    bars = []
    for i, r in enumerate(runs):
        y = top + i * row_h
        val = r[key]
        bw = max(2.0, (val / vmax) * bar_max)
        bars.append(
            f'<text x="{pad_l-8}" y="{y+16}" text-anchor="end" fill="#cbd5e1" font-size="11" font-family="monospace">{r["label"]}</text>'
            f'<rect x="{pad_l}" y="{y+4}" width="{bw:.1f}" height="18" rx="4" fill="{color}"/>'
            f'<text x="{pad_l+bw+6:.1f}" y="{y+16}" fill="#f1f5f9" font-size="11" font-family="monospace">{val:.2f} {unit}</text>'
        )
    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
        f'<rect width="{w}" height="{h}" rx="10" fill="#08111f" stroke="#1e293b"/>'
        f'<text x="16" y="22" fill="#e2e8f0" font-size="13" font-weight="bold" font-family="monospace">{title}</text>'
        f'{"".join(bars)}</svg>'
    )


def render_html(runs: list[dict], out_path: str, synthetic: bool = False) -> str:
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    badge = ("Sentetik kanal simülasyonu (channel_model_sim.py)" if synthetic
             else "Deney CSV çıktılarından otomatik oluşturulmuştur")
    rows_html = "".join(
        f"<tr><td>{r['profile']}</td><td>{r['qos']}</td><td>{r['sent']}</td>"
        f"<td>{r['loss_pct']:.2f}%</td><td>{r['rtt_p95']:.1f} ms</td><td>{r['jitter_ms']:.2f} ms</td></tr>"
        for r in runs
    )
    svg_rtt = _svg_bars(runs, "rtt_p95", "RTT p95 Karşılaştırması", "ms", "#38bdf8")
    svg_loss = _svg_bars(runs, "loss_pct", "Paket Kaybı Karşılaştırması", "%", "#f5b041")
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROS 2 / DDS Haberleşme Analiz Raporu</title>
<style>
body{{margin:0;padding:24px;background:#050911;color:#f1f5f9;font-family:system-ui,Segoe UI,sans-serif}}
.wrap{{max-width:960px;margin:auto}}
.note{{padding:10px 14px;border-radius:8px;background:#0a1c2e;border:1px solid #38bdf855;color:#7dd3fc;font-size:13px;margin-bottom:16px}}
svg{{width:100%;height:auto;display:block;margin-bottom:16px}}
table{{width:100%;border-collapse:collapse;background:#08111f;border-radius:10px;overflow:hidden;font-size:13px}}
th,td{{padding:8px 12px;border-bottom:1px solid #1e293b;text-align:left}}
th{{color:#94a3b8;background:#0b1628}}
</style></head>
<body><div class="wrap">
<h1>ROS 2 / DDS &amp; MAVLink Haberleşme Raporu</h1>
<div class="note">{badge}</div>
{svg_rtt}
{svg_loss}
<table><thead><tr><th>Profil</th><th>QoS</th><th>Gönderilen</th><th>Kayıp</th><th>RTT p95</th><th>Jitter</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</div></body></html>
"""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return html


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results_dir", nargs="?", default="results")
    ap.add_argument("--out", default="reports/link_report.html")
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args(argv)
    runs = load_runs(args.results_dir)
    if not runs:
        raise SystemExit(f"no CSV files in {args.results_dir}")
    render_html(runs, args.out, synthetic=args.synthetic)
    print(f"wrote {args.out} ({len(runs)} runs)")


if __name__ == "__main__":
    main()
