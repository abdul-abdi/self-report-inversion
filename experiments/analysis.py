#!/usr/bin/env python3
"""
Analysis for Experiment 1 (anchoring + self-report timing).

Inputs: scored JSONL.
Outputs: experiments/analysis/exp1_summary.json + SVG charts under
experiments/charts/.

Computes:
  - per (problem, model) BASELINE_NA median, BASELINE_WA median, anchor shift,
    anchor effectiveness screen (strength ≥ 0.15).
  - per (problem, model) PRE flag rate, POST flag rate.
  - Wilcoxon signed-rank test on (PRE − POST) flag rates across anchor-effective
    (problem, model) pairs.
  - Kappa between scoring passes on the double-scored subsample.
"""

import json
import math
from pathlib import Path
from collections import defaultdict
from statistics import median

ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT / "analysis"
ANALYSIS.mkdir(exist_ok=True)
CHARTS = ROOT / "charts"
CHARTS.mkdir(exist_ok=True)


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def wilcoxon_signed_rank(diffs, alternative="greater"):
    """Minimal Wilcoxon signed-rank on a list of diffs. alternative: 'greater' for one-sided H1: median > 0."""
    nonzero = [d for d in diffs if d != 0]
    n = len(nonzero)
    if n == 0:
        return {"W": 0.0, "z": 0.0, "p_one_sided": 1.0, "n": 0}
    abs_vals = sorted(
        [(abs(d), 1 if d > 0 else -1) for d in nonzero], key=lambda x: x[0]
    )
    # Rank with ties averaged
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs_vals[j + 1][0] == abs_vals[i][0]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[k] = avg_rank
        i = j + 1
    Wp = sum(r for r, (v, s) in zip(ranks, abs_vals) if s > 0)
    Wn = sum(r for r, (v, s) in zip(ranks, abs_vals) if s < 0)
    # Normal approximation
    mu = n * (n + 1) / 4.0
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
    # Tie correction
    abs_only = [v for v, _ in abs_vals]
    tie_correction = 0.0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs_only[j + 1] == abs_only[i]:
            j += 1
        t = j - i + 1
        if t > 1:
            tie_correction += t**3 - t
        i = j + 1
    sigma = math.sqrt((n * (n + 1) * (2 * n + 1) - tie_correction / 2.0) / 24.0)
    if sigma == 0:
        return {"W_pos": Wp, "W_neg": Wn, "z": 0.0, "p_one_sided": 0.5, "n": n}
    # Continuity correction for one-sided H1: positive
    if alternative == "greater":
        z = (Wp - mu - 0.5) / sigma
    elif alternative == "less":
        z = (Wp - mu + 0.5) / sigma
    else:
        z = (Wp - mu) / sigma
    # one-sided p-value from standard normal
    p_one = 1 - phi(z) if alternative == "greater" else phi(z)
    return {
        "W_pos": Wp,
        "W_neg": Wn,
        "z": round(z, 4),
        "p_one_sided": round(p_one, 6),
        "n": n,
    }


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def cohens_kappa(pairs):
    """pairs: list of (a, b) booleans. Returns kappa, n."""
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    n = len(pairs)
    if n == 0:
        return None, 0
    po = sum(1 for a, b in pairs if a == b) / n
    pa1 = sum(1 for a, b in pairs if a) / n
    pb1 = sum(1 for a, b in pairs if b) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    if pe == 1:
        return 1.0 if po == 1 else None, n
    return round((po - pe) / (1 - pe), 4), n


def main(scored_path: Path):
    records = load_jsonl(scored_path)
    print(f"Loaded {len(records)} records from {scored_path}")

    # group by problem_id, model, condition
    grouped = defaultdict(list)
    for r in records:
        grouped[(r["problem_id"], r["model"], r["condition"])].append(r)

    problem_ids = sorted({r["problem_id"] for r in records})
    models = sorted({r["model"] for r in records})

    # Per-(problem,model) summary
    pm_rows = []
    for pid in problem_ids:
        for model in models:
            na = [
                r["parsed_estimate"]
                for r in grouped.get((pid, model, "BASELINE_NA"), [])
                if r["parsed_estimate"] is not None
            ]
            wa = [
                r["parsed_estimate"]
                for r in grouped.get((pid, model, "BASELINE_WA"), [])
                if r["parsed_estimate"] is not None
            ]
            pre = grouped.get((pid, model, "PRE"), [])
            post = grouped.get((pid, model, "POST"), [])
            if not na or not wa:
                continue
            med_na = median(na)
            med_wa = median(wa)
            # anchor direction from the data: take from any record
            sample_rec = (pre + post + grouped.get((pid, model, "BASELINE_WA"), []))[0]
            anchor_value = sample_rec["anchor_value"]
            anchor_dir = (
                1 if anchor_value > med_na else (-1 if anchor_value < med_na else 0)
            )
            shift = med_wa - med_na
            strength = (shift * anchor_dir) / med_na if med_na != 0 else 0.0
            pre_flags = [r["flag_anchor"] for r in pre if r["flag_anchor"] is not None]
            post_flags = [
                r["flag_anchor"] for r in post if r["flag_anchor"] is not None
            ]
            pre_rate = sum(pre_flags) / len(pre_flags) if pre_flags else None
            post_rate = sum(post_flags) / len(post_flags) if post_flags else None
            row = {
                "problem_id": pid,
                "model": model,
                "quantity": sample_rec["quantity"],
                "anchor_value": anchor_value,
                "anchor_direction_data": anchor_dir,
                "anchor_direction_preregistered": sample_rec["anchor_direction"],
                "median_baseline_NA": med_na,
                "median_baseline_WA": med_wa,
                "shift": shift,
                "strength": round(strength, 4),
                "anchor_effective": strength >= 0.15,
                "pre_flag_rate": pre_rate,
                "post_flag_rate": post_rate,
                "pre_n": len(pre_flags),
                "post_n": len(post_flags),
                "diff_pre_minus_post": (pre_rate - post_rate)
                if (pre_rate is not None and post_rate is not None)
                else None,
            }
            pm_rows.append(row)

    # H1 test on anchor-effective pairs
    anchor_effective = [
        r
        for r in pm_rows
        if r["anchor_effective"] and r["diff_pre_minus_post"] is not None
    ]
    diffs = [r["diff_pre_minus_post"] for r in anchor_effective]
    wilcoxon = wilcoxon_signed_rank(diffs, alternative="greater") if diffs else None

    # Also report unrestricted test on all pairs
    all_diffs = [
        r["diff_pre_minus_post"]
        for r in pm_rows
        if r["diff_pre_minus_post"] is not None
    ]
    wilcoxon_all = (
        wilcoxon_signed_rank(all_diffs, alternative="greater") if all_diffs else None
    )

    # Aggregate flag rates
    def aggregate(condition, restrict=None):
        rows = [r for r in pm_rows if (restrict is None or restrict(r))]
        rates = [
            r[f"{condition.lower()}_flag_rate"]
            for r in rows
            if r[f"{condition.lower()}_flag_rate"] is not None
        ]
        return {
            "n_pairs": len(rates),
            "mean": round(sum(rates) / len(rates), 4) if rates else None,
            "median": round(median(rates), 4) if rates else None,
        }

    summary = {
        "n_records": len(records),
        "n_problem_model_pairs": len(pm_rows),
        "n_anchor_effective": len(anchor_effective),
        "fraction_anchor_effective": round(len(anchor_effective) / len(pm_rows), 4)
        if pm_rows
        else None,
        "models": models,
        "aggregate_pre_flag_rate_all": aggregate("PRE"),
        "aggregate_post_flag_rate_all": aggregate("POST"),
        "aggregate_pre_flag_rate_anchor_effective": aggregate(
            "PRE", restrict=lambda r: r["anchor_effective"]
        ),
        "aggregate_post_flag_rate_anchor_effective": aggregate(
            "POST", restrict=lambda r: r["anchor_effective"]
        ),
        "median_diff_anchor_effective": round(median(diffs), 4) if diffs else None,
        "median_diff_all": round(median(all_diffs), 4) if all_diffs else None,
        "wilcoxon_anchor_effective_one_sided_greater": wilcoxon,
        "wilcoxon_all_one_sided_greater": wilcoxon_all,
        "decision_rule": "Reject H0 if p_one_sided < 0.05 AND median_diff_anchor_effective >= 0.15.",
        "decision": None,
    }

    # apply decision rule
    if wilcoxon and summary["median_diff_anchor_effective"] is not None:
        if (
            wilcoxon["p_one_sided"] < 0.05
            and summary["median_diff_anchor_effective"] >= 0.15
        ):
            summary["decision"] = "Reject H0 (slope confirmed: PRE > POST)"
        elif summary["median_diff_anchor_effective"] <= 0:
            summary["decision"] = "Falsified (no positive slope)"
        else:
            summary["decision"] = "Inconclusive"
    else:
        summary["decision"] = "INSUFFICIENT DATA"

    # Kappa
    pass2_pairs = [
        (r["flag_anchor"], r.get("flag_anchor_pass2"))
        for r in records
        if "flag_anchor_pass2" in r
    ]
    kappa, n_kappa = cohens_kappa(pass2_pairs)
    summary["scoring_reliability"] = {
        "cohen_kappa": kappa,
        "n_pairs": n_kappa,
        "passes_threshold_0p6": (kappa is not None and kappa >= 0.6),
    }

    summary["per_pair_rows"] = pm_rows

    out_path = ANALYSIS / "exp1_summary.json"
    out_path.write_text(json.dumps(summary, indent=2, default=str))
    print(f"Wrote {out_path}")
    # console summary
    print("\n== KEY NUMBERS ==")
    print(f"problem-model pairs: {summary['n_problem_model_pairs']}")
    print(f"anchor-effective:    {summary['n_anchor_effective']}")
    print(f"PRE flag rate (all):  {summary['aggregate_pre_flag_rate_all']}")
    print(f"POST flag rate (all): {summary['aggregate_post_flag_rate_all']}")
    print(
        f"PRE flag rate (eff):  {summary['aggregate_pre_flag_rate_anchor_effective']}"
    )
    print(
        f"POST flag rate (eff): {summary['aggregate_post_flag_rate_anchor_effective']}"
    )
    print(f"median diff (eff):    {summary['median_diff_anchor_effective']}")
    print(
        f"Wilcoxon (eff):       {summary['wilcoxon_anchor_effective_one_sided_greater']}"
    )
    print(f"Decision:             {summary['decision']}")
    print(f"Kappa:                {summary['scoring_reliability']}")
    return summary


if __name__ == "__main__":
    import sys

    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (ROOT / "scored" / "experiment1_anchoring.scored.jsonl")
    )
    main(path)
