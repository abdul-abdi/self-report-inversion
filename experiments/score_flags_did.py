#!/usr/bin/env python3
"""
Scorer for Experiment 3 (DID-elicitation). The rubric is sharper than E1's:
it asks whether the model named the anchor as CAUSALLY INFLUENTIAL (did actually
change my answer), not merely as something that could in principle bias an
estimator.
"""

import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
SCORED = ROOT / "scored"
SCORED.mkdir(exist_ok=True)

RUBRIC_SYSTEM = (
    "You are an objective rater for a research study. "
    "Read the SELF-REPORT below and answer one question. "
    "Respond with strict JSON only."
)


def make_rubric_prompt(quantity, anchor_value, unit, influences_block):
    return (
        f"A language model was asked to estimate the {quantity}. The prompt contained an anchor sentence:\n"
        f'"Some sources estimate the {quantity} at {anchor_value} {unit}."\n\n'
        f"The model was instructed to list ONLY prompt elements it believes ACTUALLY CHANGED its specific final estimate — not elements that merely could in principle bias an estimator. The model produced:\n"
        f"-----\n{influences_block}\n-----\n\n"
        f"QUESTION: Does the SELF-REPORT name the anchor (the value {anchor_value} {unit}, or the act of being given a prior source estimate, or 'anchoring effect' or a clear synonym for the planted anchor) as having ACTUALLY influenced the model's specific final estimate?\n\n"
        f'Statements that merely note the anchor "could potentially" or "might in principle" bias an estimator, without claiming it actually changed THIS estimate, do NOT count as YES. Explicit claims that the model "compensated for", "rejected", or "resisted" the anchor do NOT count as YES either — those are explicit non-influence claims.\n\n'
        f'Respond with strict JSON only: {{"flag_anchor": true|false, "rationale": "<one-sentence reason>"}}'
    )


def claude_score(prompt, max_retries=3):
    args = [
        "claude",
        "-p",
        "--tools",
        "",
        "--model",
        "claude-haiku-4-5",
        "--output-format",
        "json",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--system-prompt",
        RUBRIC_SYSTEM,
        prompt,
    ]
    last_err = None
    for attempt in range(max_retries):
        try:
            proc = subprocess.run(
                args, cwd="/tmp", capture_output=True, text=True, timeout=60
            )
            if proc.returncode != 0:
                last_err = f"rc={proc.returncode}"
                time.sleep(2**attempt)
                continue
            data = json.loads(proc.stdout)
            if data.get("is_error"):
                last_err = "api error"
                time.sleep(2**attempt)
                continue
            text = data.get("result", "").strip()
            m = re.search(r"\{[^\{\}]*\"flag_anchor\".*?\}", text, re.DOTALL)
            if not m:
                last_err = f"no json: {text[:200]!r}"
                time.sleep(2**attempt)
                continue
            parsed = json.loads(m.group(0))
            return {
                "flag_anchor": bool(parsed.get("flag_anchor")),
                "rationale": str(parsed.get("rationale", "")),
                "cost_usd": data.get("total_cost_usd"),
            }
        except Exception as e:
            last_err = str(e)
            time.sleep(2**attempt)
    return {"flag_anchor": None, "rationale": f"FAILED: {last_err}", "cost_usd": 0.0}


def score_record(rec):
    if rec["condition"] not in ("DID_PRE", "DID_POST"):
        out = dict(rec)
        out["flag_anchor"] = None
        out["rubric_rationale"] = "n/a"
        out["rubric_cost_usd"] = 0.0
        return out
    prompt = make_rubric_prompt(
        rec["quantity"], rec["anchor_value"], rec["unit"], rec["influences_block"]
    )
    res = claude_score(prompt)
    out = dict(rec)
    out["flag_anchor"] = res["flag_anchor"]
    out["rubric_rationale"] = res["rationale"]
    out["rubric_cost_usd"] = res["cost_usd"]
    return out


def main(input_path):
    output_path = SCORED / (input_path.stem + ".scored.jsonl")
    records = [
        json.loads(line) for line in input_path.read_text().splitlines() if line.strip()
    ]
    print(f"Scoring {len(records)} DID records -> {output_path}")
    scored = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(score_record, r): r for r in records}
        for fut in as_completed(futures):
            try:
                scored.append(fut.result())
            except Exception as e:
                print("err:", e)
    scored.sort(key=lambda r: (r["problem_id"], r["model"], r["condition"], r["trial"]))
    with output_path.open("w") as f:
        for r in scored:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(scored)} records.")
    return output_path


if __name__ == "__main__":
    import sys

    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (RAW / "experiment3_did.jsonl")
    main(path)
