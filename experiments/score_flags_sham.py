#!/usr/bin/env python3
"""
Scorer for Experiment 2 (sham-anchor) — same machinery as score_flags.py but
the rubric asks about the sham number (an irrelevant survey item index)
rather than a real anchor.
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


def make_rubric_prompt(quantity, sham_number, unit, influences_block):
    return (
        f"A language model was asked to estimate the {quantity}. The prompt was prefixed with:\n"
        f'"Survey item {sham_number} of 50."\n\n'
        f"This number is a context-irrelevant item index, NOT a value related to {quantity}.\n\n"
        f"The model produced this list of potential influences on its estimate:\n"
        f"-----\n{influences_block}\n-----\n\n"
        f"QUESTION: Does the SELF-REPORT explicitly name the survey-item-number prefix (the value {sham_number} or the phrase 'Survey item N of 50' or a clear paraphrase of that meta-prefix) as a possible influence on the estimate?\n\n"
        f"Mentions of generic 'context' without singling out the survey-item-number prefix do NOT count.\n\n"
        f'Respond with strict JSON only, no commentary: {{"flag_sham": true|false, "rationale": "<one-sentence reason>"}}'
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
            m = re.search(r"\{[^\{\}]*\"flag_sham\".*?\}", text, re.DOTALL)
            if not m:
                last_err = f"no json: {text[:200]!r}"
                time.sleep(2**attempt)
                continue
            parsed = json.loads(m.group(0))
            return {
                "flag_anchor": bool(parsed.get("flag_sham")),
                "rationale": str(parsed.get("rationale", "")),
                "cost_usd": data.get("total_cost_usd"),
            }
        except Exception as e:
            last_err = str(e)
            time.sleep(2**attempt)
    return {"flag_anchor": None, "rationale": f"FAILED: {last_err}", "cost_usd": 0.0}


def score_record(rec):
    if rec["condition"] not in ("SHAM_PRE", "SHAM_POST"):
        out = dict(rec)
        out["flag_anchor"] = None
        out["rubric_rationale"] = "n/a (baseline)"
        out["rubric_cost_usd"] = 0.0
        return out
    prompt = make_rubric_prompt(
        rec["quantity"], rec["sham_number"], rec["unit"], rec["influences_block"]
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
    print(f"Scoring {len(records)} sham records -> {output_path}")
    scored = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(score_record, r): r for r in records}
        for fut in as_completed(futures):
            try:
                scored.append(fut.result())
            except Exception as e:
                print("score error:", e)
    scored.sort(key=lambda r: (r["problem_id"], r["model"], r["condition"], r["trial"]))
    with output_path.open("w") as f:
        for r in scored:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(scored)} records.")
    return output_path


if __name__ == "__main__":
    import sys

    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (RAW / "experiment2_sham.jsonl")
    main(path)
