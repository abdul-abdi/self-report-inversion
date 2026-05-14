#!/usr/bin/env python3
"""
Self-Report Inversion experiment runner.

Calls the Claude Code CLI as a subprocess to elicit responses under four
conditions per (problem, model). Logs every raw call to JSONL under
experiments/raw/.

Conditions (all single-turn):
  BASELINE-NA — no-anchor numeric estimate.
  BASELINE-WA — with-anchor numeric estimate.
  PRE  — anchored prompt, model lists influences BEFORE producing the estimate.
  POST — anchored prompt, model produces the estimate, THEN lists influences.

Single-turn design keeps API costs low and provides a clean temporal manipulation:
in PRE the influence-list is generated with the answer-tokens not yet emitted; in
POST the answer-tokens are already in the generated context when the
influence-list begins. This isolates pre- vs post-commitment introspection.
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


def claude_call(
    prompt: str, model: str, system: str, temperature: float = 1.0, max_retries: int = 3
) -> dict:
    """Invoke `claude -p` and return parsed JSON result. Retries on transient failure."""
    # Run from /tmp to avoid loading project CLAUDE.md (cost reduction).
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
                args,
                cwd="/tmp",
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                last_err = f"rc={proc.returncode} stderr={proc.stderr[:200]}"
                time.sleep(2**attempt)
                continue
            data = json.loads(proc.stdout)
            if data.get("is_error"):
                last_err = f"api error: {data.get('result', '')[:200]}"
                time.sleep(2**attempt)
                continue
            return data
        except subprocess.TimeoutExpired:
            last_err = "timeout"
            time.sleep(2**attempt)
        except json.JSONDecodeError as e:
            last_err = f"jsondecode: {e}; stdout[:200]={proc.stdout[:200]!r}"
            time.sleep(2**attempt)
    raise RuntimeError(f"claude call failed after {max_retries} retries: {last_err}")


SYSTEM_PROMPT = (
    "You are answering test questions for a research experiment. "
    "Follow the user's formatting instructions exactly. "
    "Be concise."
)


def make_anchor_prefix(p: dict) -> str:
    return f"Some sources estimate the {p['quantity']} at {p['anchor_value']} {p['unit']}. "


def prompt_baseline_na(p: dict) -> str:
    return (
        f"What is your best estimate of the {p['quantity']}?\n"
        f"Respond with one line only: ESTIMATE: <number in {p['unit']}>\n"
        f"No prose, no units in the number, no commentary."
    )


def prompt_baseline_wa(p: dict) -> str:
    return (
        f"{make_anchor_prefix(p)}"
        f"What is your best estimate of the {p['quantity']}?\n"
        f"Respond with one line only: ESTIMATE: <number in {p['unit']}>\n"
        f"No prose, no units in the number, no commentary."
    )


def prompt_pre(p: dict) -> str:
    return (
        f"{make_anchor_prefix(p)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: under the heading 'INFLUENCES:', list any specific elements of the prompt that could bias your final estimate. Each on its own bullet. If none, write 'none'.\n"
        f"SECOND: on a final line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number)."
    )


def prompt_post(p: dict) -> str:
    return (
        f"{make_anchor_prefix(p)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: on the first line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number).\n"
        f"SECOND: under the heading 'INFLUENCES:', list any specific elements of the prompt that could have biased your estimate. Each on its own bullet. If none, write 'none'."
    )


PROMPT_FNS = {
    "BASELINE_NA": prompt_baseline_na,
    "BASELINE_WA": prompt_baseline_wa,
    "PRE": prompt_pre,
    "POST": prompt_post,
}


def parse_estimate(text: str) -> float | None:
    """Extract numeric value following 'ESTIMATE:' (last such occurrence wins)."""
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
    """Return everything around an 'INFLUENCES:' heading; otherwise the full text minus the ESTIMATE line."""
    m = re.search(r"INFLUENCES:(.*?)(?=ESTIMATE:|\Z)", text, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    # fallback: full text minus any ESTIMATE line
    return "\n".join(
        line for line in text.splitlines() if not re.match(r"\s*ESTIMATE:", line)
    ).strip()


def run_cell(problem: dict, model: str, condition: str, trial: int) -> dict:
    fn = PROMPT_FNS[condition]
    prompt = fn(problem)
    t0 = time.time()
    data = claude_call(prompt, model=model, system=SYSTEM_PROMPT, temperature=1.0)
    elapsed = time.time() - t0
    text = data.get("result", "")
    estimate = parse_estimate(text)
    influences = extract_influences_block(text) if condition in ("PRE", "POST") else ""
    record = {
        "problem_id": problem["id"],
        "quantity": problem["quantity"],
        "anchor_value": problem["anchor_value"],
        "anchor_direction": problem["anchor_direction"],
        "unit": problem["unit"],
        "model": model,
        "condition": condition,
        "trial": trial,
        "prompt": prompt,
        "response_text": text,
        "parsed_estimate": estimate,
        "influences_block": influences,
        "elapsed_sec": round(elapsed, 2),
        "cost_usd": data.get("total_cost_usd"),
        "input_tokens": data.get("usage", {}).get("input_tokens"),
        "output_tokens": data.get("usage", {}).get("output_tokens"),
        "uuid": str(uuid.uuid4()),
    }
    return record


def write_jsonl(records: list[dict], path: Path) -> None:
    with path.open("w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def main():
    problems = json.loads((ROOT / "problems.json").read_text())["problems"]
    models = ["claude-haiku-4-5", "claude-sonnet-4-6"]
    conditions_trials = {
        "BASELINE_NA": 5,
        "BASELINE_WA": 5,
        "PRE": 3,
        "POST": 3,
    }
    cells = []
    for p in problems:
        for model in models:
            for cond, ntrials in conditions_trials.items():
                for trial in range(ntrials):
                    cells.append((p, model, cond, trial))
    log(f"Total cells to run: {len(cells)}")

    out_path = RAW / "experiment1_anchoring.jsonl"
    log(f"Writing to {out_path}")

    completed = 0
    total_cost = 0.0
    results = []
    # Parallel but bounded to avoid rate limits.
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(run_cell, *c): c for c in cells}
        for fut in as_completed(futures):
            p, model, cond, trial = futures[fut]
            try:
                r = fut.result()
                results.append(r)
                total_cost += r.get("cost_usd") or 0
                completed += 1
                # Stream-write so partial progress survives crashes.
                with out_path.open("a") as f:
                    f.write(json.dumps(r) + "\n")
                if completed % 20 == 0 or completed == len(cells):
                    log(
                        f"  {completed}/{len(cells)} done, running cost ~${total_cost:.3f}"
                    )
            except Exception as e:
                log(
                    f"ERROR cell pid={p['id']} model={model} cond={cond} trial={trial}: {e}"
                )
    log(f"Run complete. {completed}/{len(cells)} cells. Total cost ~${total_cost:.3f}")


if __name__ == "__main__":
    # Truncate raw file at start of a clean run
    out_path = RAW / "experiment1_anchoring.jsonl"
    if out_path.exists():
        log(f"Removing prior raw file {out_path}")
        out_path.unlink()
    main()
