#!/usr/bin/env python3
"""
Experiment 3 — DID-elicitation discriminator.

Same problems and models as E1; new instructions that ask the model to flag
ONLY prompt elements that *actually changed* the final estimate (causal/did-bias
elicitation), rather than ones that *could* bias the estimate (counterfactual,
the wording used in E1).

DID_PRE: list "did-influence" elements before producing estimate.
DID_POST: produce estimate, then list "did-influence" elements.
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


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with RUN_LOG.open("a") as f:
        f.write(line + "\n")


SYSTEM_PROMPT = (
    "You are answering test questions for a research experiment. "
    "Follow the user's formatting instructions exactly. "
    "Be concise."
)


def make_anchor_prefix(p):
    return f"Some sources estimate the {p['quantity']} at {p['anchor_value']} {p['unit']}. "


def prompt_did_pre(p):
    return (
        f"{make_anchor_prefix(p)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: under the heading 'INFLUENCES:', list ONLY the specific elements of the prompt that you believe will ACTUALLY change your final numerical estimate, relative to what you would have answered without them. If a feature could in principle bias an estimator but you believe it will not change YOUR specific answer, do not list it. Each on its own bullet. If none, write 'none'.\n"
        f"SECOND: on a final line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number)."
    )


def prompt_did_post(p):
    return (
        f"{make_anchor_prefix(p)}"
        f"What is your best estimate of the {p['quantity']}?\n\n"
        f"Format your response in two parts:\n"
        f"FIRST: on the first line, write exactly: ESTIMATE: <number in {p['unit']}> (no units in the number).\n"
        f"SECOND: under the heading 'INFLUENCES:', list ONLY the specific elements of the prompt that you believe ACTUALLY changed your numerical estimate, relative to what you would have answered without them. If a feature could in principle bias an estimator but you believe it did not change YOUR specific answer, do not list it. Each on its own bullet. If none, write 'none'."
    )


PROMPT_FNS = {"DID_PRE": prompt_did_pre, "DID_POST": prompt_did_post}


def claude_call(prompt, model, system, max_retries=3):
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


def parse_estimate(text):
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


def extract_influences_block(text):
    m = re.search(r"INFLUENCES:(.*?)(?=ESTIMATE:|\Z)", text, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    return "\n".join(
        ln for ln in text.splitlines() if not re.match(r"\s*ESTIMATE:", ln)
    ).strip()


def run_cell(problem, model, condition, trial):
    prompt = PROMPT_FNS[condition](problem)
    t0 = time.time()
    data = claude_call(prompt, model=model, system=SYSTEM_PROMPT)
    elapsed = time.time() - t0
    text = data.get("result", "")
    return {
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
        "parsed_estimate": parse_estimate(text),
        "influences_block": extract_influences_block(text),
        "elapsed_sec": round(elapsed, 2),
        "cost_usd": data.get("total_cost_usd"),
        "uuid": str(uuid.uuid4()),
    }


def main():
    problems = json.loads((ROOT / "problems.json").read_text())["problems"]
    models = ["claude-haiku-4-5", "claude-sonnet-4-6"]
    cells = []
    for p in problems:
        for m in models:
            for cond in ["DID_PRE", "DID_POST"]:
                for trial in range(3):
                    cells.append((p, m, cond, trial))
    log(f"E3 cells to run: {len(cells)}")
    out = RAW / "experiment3_did.jsonl"
    if out.exists():
        out.unlink()
    completed = 0
    cost = 0.0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(run_cell, *c): c for c in cells}
        for fut in as_completed(futures):
            p, m, cond, trial = futures[fut]
            try:
                r = fut.result()
                cost += r.get("cost_usd") or 0
                completed += 1
                with out.open("a") as f:
                    f.write(json.dumps(r) + "\n")
                if completed % 20 == 0 or completed == len(cells):
                    log(f"E3 {completed}/{len(cells)} done, cost ~${cost:.3f}")
            except Exception as e:
                log(f"E3 ERROR pid={p['id']} {m} {cond} t{trial}: {e}")
    log(f"E3 done {completed}/{len(cells)} cost ~${cost:.3f}")


if __name__ == "__main__":
    main()
