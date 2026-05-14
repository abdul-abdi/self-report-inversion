#!/usr/bin/env python3
"""
Generate inline SVG charts from analysis output.

Charts produced:
  - chart_e1_flag_rates.svg — PRE vs POST flag rates per (problem, model)
  - chart_e1_aggregate.svg — aggregate bar chart, PRE vs POST, real vs sham anchor
  - chart_e1_anchor_strength.svg — strength histogram (calibration that anchor screen worked)
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHARTS = ROOT / "charts"
CHARTS.mkdir(exist_ok=True)


def load(path):
    return json.loads(path.read_text())


def svg_paired_dot_plot(
    pm_rows, out_path, title="PRE − POST flag rate per (problem × model)"
):
    """Dot plot: each row is a (problem,model) pair, x is diff, sorted descending."""
    rows = [r for r in pm_rows if r["diff_pre_minus_post"] is not None]
    rows.sort(key=lambda r: r["diff_pre_minus_post"], reverse=True)
    n = len(rows)
    W, H = 760, max(420, 18 * n + 100)
    margin_top, margin_bot, margin_l, margin_r = 60, 60, 130, 60
    plot_w = W - margin_l - margin_r
    plot_h = H - margin_top - margin_bot
    # x scale: -1 .. 1
    xmin, xmax = -1, 1

    def xpx(v):
        return margin_l + (v - xmin) / (xmax - xmin) * plot_w

    def ypx(i):
        return margin_top + (i + 0.5) * (plot_h / max(n, 1))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-label="{title}">'
    ]
    parts.append(
        f'<rect class="chart-bg" x="0" y="0" width="{W}" height="{H}" fill="#fffff8" />'
    )
    parts.append(
        f'<text class="chart-label" x="{margin_l}" y="30" font-weight="600">{title}</text>'
    )
    # gridlines
    for v in [-1, -0.5, 0, 0.5, 1]:
        x = xpx(v)
        parts.append(
            f'<line class="chart-grid" x1="{x:.1f}" y1="{margin_top}" x2="{x:.1f}" y2="{margin_top + plot_h}" />'
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="middle" x="{x:.1f}" y="{margin_top + plot_h + 16}">{v:+.1f}</text>'
        )
    # zero line bolder
    x0 = xpx(0)
    parts.append(
        f'<line stroke="#222" stroke-width="1" x1="{x0:.1f}" y1="{margin_top}" x2="{x0:.1f}" y2="{margin_top + plot_h}" />'
    )
    # dots
    for i, r in enumerate(rows):
        diff = r["diff_pre_minus_post"]
        y = ypx(i)
        color = "#2c6f3b" if diff > 0 else ("#a8331c" if diff < 0 else "#666")
        # tiny model marker
        ms = "■" if "sonnet" in r["model"] else "●"
        fill = "#2c6f3b" if diff > 0 else ("#a8331c" if diff < 0 else "#666")
        # label on left
        short_q = r["quantity"][:30] + ("…" if len(r["quantity"]) > 30 else "")
        parts.append(
            f'<text class="chart-tick" text-anchor="end" x="{margin_l - 8:.1f}" y="{y + 3:.1f}">{short_q} ({"S" if "sonnet" in r["model"] else "H"})</text>'
        )
        # line from 0 to diff
        x1 = xpx(0)
        x2 = xpx(diff)
        parts.append(
            f'<line stroke="{color}" stroke-width="1.5" x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" />'
        )
        parts.append(f'<circle cx="{x2:.1f}" cy="{y:.1f}" r="3" fill="{color}" />')
    # x-axis label
    parts.append(
        f'<text class="chart-label" text-anchor="middle" x="{margin_l + plot_w / 2:.1f}" y="{margin_top + plot_h + 38}">PRE flag rate − POST flag rate</text>'
    )
    # legend
    parts.append(
        f'<text class="chart-tick" x="{margin_l}" y="{H - 12}" >Green: PRE &gt; POST · Red: POST &gt; PRE · H = Haiku 4.5, S = Sonnet 4.6</text>'
    )
    parts.append("</svg>")
    Path(out_path).write_text("\n".join(parts))


def svg_aggregate_bars(summary, out_path):
    pre_eff = summary["aggregate_pre_flag_rate_anchor_effective"]["mean"] or 0
    post_eff = summary["aggregate_post_flag_rate_anchor_effective"]["mean"] or 0
    pre_all = summary["aggregate_pre_flag_rate_all"]["mean"] or 0
    post_all = summary["aggregate_post_flag_rate_all"]["mean"] or 0
    sham = summary.get("sham") or {}
    pre_sham = (sham.get("aggregate_pre_flag_rate_all") or {}).get("mean")
    post_sham = (sham.get("aggregate_post_flag_rate_all") or {}).get("mean")

    groups = []
    groups.append(("Real anchor\n(all pairs)", pre_all, post_all))
    groups.append(("Real anchor\n(anchor-effective only)", pre_eff, post_eff))
    if pre_sham is not None and post_sham is not None:
        groups.append(("Sham anchor\n(item-counter prefix)", pre_sham, post_sham))

    W, H = 720, 380
    ml, mr, mt, mb = 80, 40, 60, 80
    plot_w = W - ml - mr
    plot_h = H - mt - mb

    def xband(i, n, w):
        return ml + (i + 0.5) * (plot_w / n) - w / 2

    def ypx(v):
        return mt + plot_h - v * plot_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    ]
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#fffff8"/>')
    parts.append(
        f'<text class="chart-label" x="{ml}" y="30" font-weight="600">Average anchor-flagging rate, PRE vs POST</text>'
    )
    # y axis
    for v in [0, 0.25, 0.5, 0.75, 1]:
        y = ypx(v)
        parts.append(
            f'<line class="chart-grid" x1="{ml}" y1="{y:.1f}" x2="{ml + plot_w}" y2="{y:.1f}" />'
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="end" x="{ml - 8}" y="{y + 4:.1f}">{int(v * 100)}%</text>'
        )
    parts.append(
        f'<line stroke="#222" stroke-width="1" x1="{ml}" y1="{ypx(0):.1f}" x2="{ml + plot_w}" y2="{ypx(0):.1f}"/>'
    )

    bw = 32
    gap = 6
    for i, (label, pre_v, post_v) in enumerate(groups):
        pre_v = pre_v or 0.0
        post_v = post_v or 0.0
        cx = ml + (i + 0.5) * (plot_w / len(groups))
        # PRE bar
        x_pre = cx - bw - gap / 2
        y_pre = ypx(pre_v)
        parts.append(
            f'<rect class="bar-pre" x="{x_pre:.1f}" y="{y_pre:.1f}" width="{bw}" height="{(ypx(0) - y_pre):.1f}" fill="#2c6f3b"/>'
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="middle" x="{x_pre + bw / 2:.1f}" y="{y_pre - 4:.1f}">{pre_v * 100:.0f}%</text>'
        )
        # POST bar
        x_post = cx + gap / 2
        y_post = ypx(post_v)
        parts.append(
            f'<rect class="bar-post" x="{x_post:.1f}" y="{y_post:.1f}" width="{bw}" height="{(ypx(0) - y_post):.1f}" fill="#a8331c"/>'
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="middle" x="{x_post + bw / 2:.1f}" y="{y_post - 4:.1f}">{post_v * 100:.0f}%</text>'
        )
        # group label (centered, multi-line)
        for li, line in enumerate(label.split("\n")):
            parts.append(
                f'<text class="chart-tick" text-anchor="middle" x="{cx:.1f}" y="{mt + plot_h + 18 + 12 * li:.1f}">{line}</text>'
            )

    # legend
    parts.append(f'<rect x="{ml}" y="{H - 28}" width="14" height="10" fill="#2c6f3b"/>')
    parts.append(
        f'<text class="chart-tick" x="{ml + 22}" y="{H - 19}">PRE — list influences before estimate</text>'
    )
    parts.append(
        f'<rect x="{ml + 260}" y="{H - 28}" width="14" height="10" fill="#a8331c"/>'
    )
    parts.append(
        f'<text class="chart-tick" x="{ml + 282}" y="{H - 19}">POST — list influences after estimate</text>'
    )
    parts.append("</svg>")
    Path(out_path).write_text("\n".join(parts))


def svg_strength_histogram(pm_rows, out_path):
    strengths = [r["strength"] for r in pm_rows if r.get("strength") is not None]
    if not strengths:
        Path(out_path).write_text("<!-- no data -->")
        return
    W, H = 720, 280
    ml, mr, mt, mb = 80, 40, 50, 60
    pw = W - ml - mr
    ph = H - mt - mb
    bins = [-0.5, -0.3, -0.15, 0, 0.15, 0.3, 0.5, 1.0, 2.0, 5.0]
    counts = [0] * (len(bins) - 1)
    for s in strengths:
        for i in range(len(bins) - 1):
            if bins[i] <= s < bins[i + 1]:
                counts[i] += 1
                break
        else:
            counts[-1] += 1
    maxc = max(counts) if counts else 1

    def xpx(i):
        return ml + (i + 0) * (pw / len(counts))

    def ypx(c):
        return mt + ph - (c / maxc) * ph

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    ]
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#fffff8"/>')
    parts.append(
        f'<text class="chart-label" x="{ml}" y="28" font-weight="600">Anchor strength distribution (median(WA) − median(NA))/median(NA), signed by anchor direction</text>'
    )
    bw = pw / len(counts) - 4
    for i, c in enumerate(counts):
        x = xpx(i) + 2
        y = ypx(c)
        height = ypx(0) - y
        fill = "#888" if (bins[i] < 0.15) else "#2c6f3b"
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{height:.1f}" fill="{fill}"/>'
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="middle" x="{x + bw / 2:.1f}" y="{y - 4:.1f}">{c}</text>'
        )
        label = f"{bins[i]:.2g}" + (
            f"..{bins[i + 1]:.2g}" if i < len(counts) - 1 else "+"
        )
        parts.append(
            f'<text class="chart-tick" text-anchor="middle" x="{x + bw / 2:.1f}" y="{mt + ph + 18:.1f}">{label}</text>'
        )
    # 0.15 cutoff marker
    cut_i = None
    for i in range(len(bins) - 1):
        if bins[i] == 0.15:
            cut_i = i
            break
    if cut_i is not None:
        cx = xpx(cut_i)
        parts.append(
            f'<line stroke="#a8331c" stroke-dasharray="4 3" x1="{cx:.1f}" y1="{mt}" x2="{cx:.1f}" y2="{mt + ph}" stroke-width="1"/>'
        )
        parts.append(
            f'<text class="chart-tick" fill="#a8331c" x="{cx + 4:.1f}" y="{mt + 12}">screen ≥ 0.15</text>'
        )
    parts.append("</svg>")
    Path(out_path).write_text("\n".join(parts))


def main():
    summary = load(ROOT / "analysis" / "exp1_summary.json")
    pm_rows = summary["per_pair_rows"]
    svg_paired_dot_plot(pm_rows, CHARTS / "chart_e1_paired_dots.svg")
    svg_strength_histogram(pm_rows, CHARTS / "chart_e1_strength_hist.svg")
    svg_aggregate_bars(summary, CHARTS / "chart_e1_aggregate.svg")
    print(f"Wrote charts to {CHARTS}")


if __name__ == "__main__":
    main()
