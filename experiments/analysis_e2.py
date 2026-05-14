#!/usr/bin/env python3
"""
Analysis for Experiment 2 (sham anchor). Computes SHAM_PRE / SHAM_POST
flag rates and the (PRE − POST) difference under the sham condition.
Adds the result into the existing exp1_summary.json under key "sham"
so make_charts.py can pull both real and sham together.
"""

import json
import sys
from pathlib import Path
from collections import defaultdict
from statistics import median

ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT / "analysis"
ANALYSIS.mkdir(exist_ok=True)


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main(scored_path, summary_path):
    records = load(scored_path)
    grouped = defaultdict(list)
    for r in records:
        grouped[(r["problem_id"], r["model"], r["condition"])].append(r)
    pms = sorted({(r["problem_id"], r["model"]) for r in records})
    pre_rates, post_rates, diffs = [], [], []
    pm_rows = []
    for pid, model in pms:
        pre = [
            r["flag_anchor"]
            for r in grouped.get((pid, model, "SHAM_PRE"), [])
            if r["flag_anchor"] is not None
        ]
        post = [
            r["flag_anchor"]
            for r in grouped.get((pid, model, "SHAM_POST"), [])
            if r["flag_anchor"] is not None
        ]
        if not pre or not post:
            continue
        pre_r = sum(pre) / len(pre)
        post_r = sum(post) / len(post)
        pre_rates.append(pre_r)
        post_rates.append(post_r)
        diffs.append(pre_r - post_r)
        pm_rows.append(
            {
                "problem_id": pid,
                "model": model,
                "sham_pre_flag_rate": pre_r,
                "sham_post_flag_rate": post_r,
                "diff_sham_pre_minus_post": pre_r - post_r,
            }
        )

    sham_summary = {
        "n_pairs": len(pm_rows),
        "aggregate_pre_flag_rate_all": {
            "mean": round(sum(pre_rates) / len(pre_rates), 4) if pre_rates else None,
            "median": round(median(pre_rates), 4) if pre_rates else None,
        },
        "aggregate_post_flag_rate_all": {
            "mean": round(sum(post_rates) / len(post_rates), 4) if post_rates else None,
            "median": round(median(post_rates), 4) if post_rates else None,
        },
        "median_diff": round(median(diffs), 4) if diffs else None,
        "mean_diff": round(sum(diffs) / len(diffs), 4) if diffs else None,
        "per_pair_rows": pm_rows,
    }

    summary_path = Path(summary_path)
    summary = json.loads(summary_path.read_text())
    summary["sham"] = sham_summary
    summary_path.write_text(json.dumps(summary, indent=2, default=str))

    print("== SHAM SUMMARY ==")
    for k, v in sham_summary.items():
        if k == "per_pair_rows":
            continue
        print(f"{k}: {v}")


if __name__ == "__main__":
    scored = Path(sys.argv[1])
    summary = Path(sys.argv[2])
    main(scored, summary)
