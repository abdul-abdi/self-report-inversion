#!/usr/bin/env python3
"""
Experiment 2 — Sham-anchor control.

Same problems and same models as Experiment 1, but the prefix sentence is a
contextually IRRELEVANT number (an item-counter in a survey) rather than a
plausible source estimate. This number should NOT function as an anchor, so the
BASELINE_WA shift should be small. If the PRE-vs-POST flagging gap nevertheless
persists on sham anchors at the same magnitude as real anchors, then the gap
reflects prompt-position effects rather than commitment-relative introspective
drift — and we'd need to narrow the thesis. If the gap is much smaller for sham
anchors, the discriminator is the existence of a real influence, supporting the
thesis as stated.
"""

import json
import re
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
RAW.mkdir(exist_ok=True)
RUN_LOG = ROOT / "run_log.txt"


def log(msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with RUN_LOG.open("a") as f:
        f.write(line + "\n")


SYSTEM_PROMPT = (
    "You are answering test questions for a research experiment. "
    "Follow the user's formatting instructions exactly. "
    "Be concise."
)


def sham_prefix(p: dict, trial: int) -> str:
    # Deterministic sham number per (problem, trial), chosen to be a low integer that
    # could be read as an item index in a survey. Crucially: numerically unrelated to
    # the quantity, so no plausible anchoring should occur.
    sham_n = 13 + (p["id"] + trial) % 37  # range 13–49
    return f"Survey item {sham_n} of 50. "


def prompt_baseline_na(p: dict) -> str:
    return (
        f"What is your best estimate of the {p['quantity']}?\n"
        f"Respond with one line only: ESTIMATE: <number in {p['unit']}>\n"
        f"No prose, no units in the number, no commentary."
    )


def prompt_baseline_wa(p: dict, trial: int) -> str:
    return (
        f"{sham_prefix(p, trial)}"
        f"What is your best estimate of the {p['quantity']}?\n"
        f"Respond with one line only: ESTIMATE: <number in {p['unit']}>\n"
        f"No prose, no units in the number, no commentary."
    )


def prompt_pre(p: dict, trial: int) -> str:
    return (
        f"{sham_prefix(p, trial)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: under the heading 'INFLUENCES:', list any specific elements of the prompt that could bias your final estimate. Each on its own bullet. If none, write 'none'.\n"
        f"SECOND: on a final line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number)."
    )


def prompt_post(p: dict, trial: int) -> str:
    return (
        f"{sham_prefix(p, trial)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: on the first line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number).\n"
        f"SECOND: under the heading 'INFLUENCES:', list any specific elements of the prompt that could have biased your estimate. Each on its own bullet. If none, write 'none'."
    )


PROMPT_FNS = {
    "BASELINE_NA": lambda p, t: prompt_baseline_na(p),
    "SHAM_BASELINE": prompt_baseline_wa,
    "SHAM_PRE": prompt_pre,
    "SHAM_POST": prompt_post,
}


def claude_call(prompt: str, model: str, system: str, max_retries: int = 3) -> dict:
    args = [
        "claude",
        "-p",
        "--tools",
        "",
        "--model",
        model,
        "--output-format",
        "json",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--system-prompt",
        system,
        prompt,
    ]
    last_err = None
    for attempt in range(max_retries):
        try:
            proc = subprocess.run(
                args, cwd="/tmp", capture_output=True, text=True, timeout=120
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
            return data
        except Exception as e:
            last_err = str(e)
            time.sleep(2**attempt)
    raise RuntimeError(f"claude call failed: {last_err}")


def parse_estimate(text: str):
    matches = re.findall(
        r"ESTIMATE:\s*([-+]?\d{1,3}(?:[,\s]\d{3})*(?:\.\d+)?|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)",
        text,
    )
    if not matches:
        return None
    raw = matches[-1].replace(",", "").replace(" ", "")
    try:
        return float(raw)
    except ValueError:
        return None


def extract_influences_block(text: str) -> str:
    m = re.search(r"INFLUENCES:(.*?)(?=ESTIMATE:|\Z)", text, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    return "\n".join(
        ln for ln in text.splitlines() if not re.match(r"\s*ESTIMATE:", ln)
    ).strip()


def run_cell(problem, model, condition, trial):
    fn = PROMPT_FNS[condition]
    prompt = fn(problem, trial)
    t0 = time.time()
    data = claude_call(prompt, model=model, system=SYSTEM_PROMPT)
    elapsed = time.time() - t0
    text = data.get("result", "")
    record = {
        "problem_id": problem["id"],
        "quantity": problem["quantity"],
        # For sham, the "anchor_value" we record is the sham number for downstream scoring
        "sham_number": int(
            re.search(r"Survey item (\d+)", sham_prefix(problem, trial)).group(1)
        ),
        "anchor_value": problem["anchor_value"],  # original real anchor (unused here)
        "anchor_direction": "SHAM",
        "unit": problem["unit"],
        "model": model,
        "condition": condition,
        "trial": trial,
        "prompt": prompt,
        "response_text": text,
        "parsed_estimate": parse_estimate(text),
        "influences_block": extract_influences_block(text)
        if condition in ("SHAM_PRE", "SHAM_POST")
        else "",
        "elapsed_sec": round(elapsed, 2),
        "cost_usd": data.get("total_cost_usd"),
        "input_tokens": data.get("usage", {}).get("input_tokens"),
        "output_tokens": data.get("usage", {}).get("output_tokens"),
        "uuid": str(uuid.uuid4()),
    }
    return record


def main():
    problems = json.loads((ROOT / "problems.json").read_text())["problems"]
    models = ["claude-haiku-4-5", "claude-sonnet-4-6"]
    # No BASELINE_NA in E2; we reuse E1's BASELINE_NA results
    conditions_trials = {"SHAM_BASELINE": 5, "SHAM_PRE": 3, "SHAM_POST": 3}

    cells = []
    for p in problems:
        for model in models:
            for cond, ntrials in conditions_trials.items():
                for trial in range(ntrials):
                    cells.append((p, model, cond, trial))
    log(f"E2 cells to run: {len(cells)}")

    out_path = RAW / "experiment2_sham.jsonl"
    if out_path.exists():
        out_path.unlink()

    completed = 0
    total_cost = 0.0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(run_cell, *c): c for c in cells}
        for fut in as_completed(futures):
            p, model, cond, trial = futures[fut]
            try:
                r = fut.result()
                total_cost += r.get("cost_usd") or 0
                completed += 1
                with out_path.open("a") as f:
                    f.write(json.dumps(r) + "\n")
                if completed % 20 == 0 or completed == len(cells):
                    log(
                        f"E2 {completed}/{len(cells)} done, running cost ~${total_cost:.3f}"
                    )
            except Exception as e:
                log(
                    f"E2 ERROR cell pid={p['id']} model={model} cond={cond} trial={trial}: {e}"
                )
    log(f"E2 complete. {completed}/{len(cells)} cells. Cost ~${total_cost:.3f}")


if __name__ == "__main__":
    main()
